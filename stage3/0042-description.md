Stage 3: borrow a `Bytes` buffer that a function only writes

**Where the problem comes from.** Borrow inference (`compiler/cinch/borrow.cinch`) starts every
counted parameter borrowed and makes it owned at an owned use. A call to a runtime builtin is an
owned use of each argument unless the builtin is named in `readonly-builtin`. That list named the
`Bytes` reads (`bytesLen`, `bytesGetU8At`, the `bytesLoad*` family, `bytesCompare`, `bytesEq`,
`bytesData`) and none of the writes. So a function that only stores into its `Bytes` parameter
was inferred to own it. Every caller counted the buffer up before the call and the callee
counted it down after.

Code generation already treats the writes as borrows: `builtin-borrow-mask`
(`runtime-ir/ownership.cinch`) lowers every `fast-bytes-intrinsic` store, `bytesSet` and both
buffers of `bytesCopy` through a borrow of the buffer, and the write changes it in place, whoever
else holds it. So the owned parameter bought nothing, and the pair of count operations was the
whole difference. The patch adds the writes to `readonly-builtin`, with a comment that says why
they belong there.

The seed's `prim_consumes` (`seed/src/codegen.rs`) already lets these writes fall to its
non-consuming default, so the change brings Stage 3 into line with the seed.

**How far it reaches.** Any helper that writes into a buffer it is given: a store of a
little-endian word, a byte, a copy between buffers, and a cursor kept as an eight-byte buffer
(a common way to return a position beside a value). Measured on `078988572`, callgrind,
`--opt 2`, cincha, 2026-12-24:

| program | before | after |
| --- | --- | --- |
| 1,048,576 stores through a helper defined beside the loop | 101,001,197 (12.6 M in `rc.dup.obj`) | 70,592,493, no count operation |
| the same helper imported from another module | 101,001,233 | 70,592,529, no count operation |
| a protocol-buffer view reader, 400 reads of 1,000 fields, its cursor an eight-byte buffer | 436,363,283 (60 M in `rc.dup.obj` and `rc.drop.obj`) | 353,061,469, no count operation |

The first two are the friction item's probes (cinch-patch-series `tests/friction/43`). The third
is cinch-protobuf's own `protobuf/wire` and `protobuf/view` modules over a generated buffer. On
the earlier pin (`e5cec2255`, with the rest of the series), a columnar reader whose decoders
store through small helpers went from 3.454 G instructions to 2.357 G for one read of a file,
below the 2.502 G of the same reader with its stores inlined by hand.

**The search for similar cases.** After this change `readonly-builtin` names every builtin
`builtin-borrow-mask` lowers through a borrow: the loads and stores `fast-bytes-intrinsic` knows,
`bytesLen`, `bytesGet`, `bytesCopy`, `bytesCompare`, `bytesEq`, `natToI64` and the `Nat` externs.
Before it, the stores were the only ones missing. The other non-consuming entries already in the
list (array reads, `mvar` reads, the atomics, channel and select operations) have no write the
lowering borrows that the list leaves out.

**Tests that show the problem.** `seed/tests/bytes_store_borrow.rs`, in the patch's one
commit, emits the Stage 3 IR of the edge case below and asserts that the store helper is a
borrowed worker (`Main.put#b`) with no count operation on its buffer, and that the copy loop
calling it (`Main.copy#b`) has none on its destination. On `078988572` the helper is `Main.put`,
which drops `%arg0`, and the loop dups and drops `%arg1` on every pass, so the test fails there.
The figures above come from `tests/friction/43/local.cinch` and `imported.cinch` in this
repository.

**Tests that mark the edge.** `seed/tests/cinch/borrow_inference/store_through_a_borrowed_buffer_reaches_its_caller.cinch`
(`run 0`): a buffer stored into through a borrowed parameter is changed in place for every holder
of it. That covers the caller, a tuple that holds the same buffer, and a copy loop through a helper
that writes a word and one that writes a byte. A function that stores into its buffer and
also returns it, keeps it in a constructor or captures it still owns it, because those uses
are owned whatever the list says.

**Gates.** `python3 pr.py check 0042` on `078988572` (cincha, 2026-12-24): bootstrap-check
(the Stage 3 fixed point), corpus-seed and corpus-stage3 pass. The patch applies unchanged to
`078988572` and to the earlier pins.
