Stage 3: copy an export's `Bytes` parameter in from C's pointer and length

A `foreign export` with a `Bytes` parameter is refused: "Bytes has no C representation at the
foreign boundary". So a Cinch library that takes a byte string from C, Rust or Python has to
take a `RawPtr U8` and a length and read through it with an `[IO]` prim. Even a pure function's
export is then effectful, and C's pointer reaches Cinch code, where nothing bounds the read
but the code's own care.

This patch passes an export's `Bytes` parameter as two C parameters, `const uint8_t *` and
`int64_t`. The export's bridge copies them into a fresh `Bytes` with the runtime's
`cinch_bytes_from_data` and hands that to the export's worker, which owns and consumes it,
as it does any argument. C keeps its buffer, and no C pointer reaches Cinch code, so the
export can stay pure and its proofs cover exactly the bytes copied. The parameter is
classified as a pointer whose role is `copied`, in both compilers, so their contracts agree.
An import's `Bytes` argument keeps the refusal.

The copy is also the boundary check. `cinch_bytes_from_data` faults on a negative length, or
on a null pointer with a positive length, through the runtime's checked fault (exit 71),
before any Cinch code runs. A null pointer with length 0 is the empty byte string. The fault's
message is the runtime's own ("null or wrong-kind word or corrupt generated data"), written for
a compiler bug rather than a caller's mistake; a message of its own is left for review.

The copy costs one allocation and one `memcpy` per call. Its cost on a large input is
recorded below once measured, as the baseline for a later zero-copy form.

`String` parameters are not part of this patch. They are Patch Series 0072, deferred: a
`String` also needs its bytes checked as UTF-8 and wrapped at the export's entry (the README's
deferred patches give both routes' costs). Meanwhile an exports module takes `Bytes` and calls
`from-bytes` itself.

The seed half is `compiler/0062-seed-an-export-copies-bytes-parameters-in.patch`.

Built: Stage 3 with 0036 to 0039 and 0062 to 0064 builds itself through stage 3 on
`078988572` (chatg, 2026-12-24; stages 1 to 3 in 428 s, 179 s and 163 s). The seed half's tests
pass on the same base.

Still to run, because the routes stop before `routes/exports`: `routes/calls.cinch` imports
cinch-arrow, whose `arrow/buf` `078988572` refuses at line 491 (an `I64` index in a proof
contract read as `Int`), which the combined run is fixing:
- a. cinch-bindings' routes/exports, from Python and from Rust under `CINCH_LEAK_CHECK=1`:
  `echo` (a byte string in and out, with 0064, including 20 calls of 1 MiB) and `pick` (two
  byte strings in, one released inside the export), each ending with `leaked=0`;
- b. the copy's cost: `echo` on 1 MiB against the same call through a lent `RawPtr U8`.

Questions for review:

- Should a bad length have its own fault message, rather than the runtime's corrupt-value one?
- `int64_t` is the length on every target, including wasm32, where `size_t` is 32 bits. Is a
  fixed width right for a boundary type, or should it follow the target's `size_t`?
