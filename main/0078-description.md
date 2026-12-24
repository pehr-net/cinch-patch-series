runtime-ir: tag a Bytes access's header load, so a payload store does not alias it

Every `Bytes` access loads the object's header word to check its kind, and a store also checks
that the buffer may be written in place. Stage 3 emits that load with no TBAA tag, while the
payload store carries `cinch.bytes`. LLVM must then assume that a store could change the header, so
a loop of stores into one buffer repeats the header load, the kind test and the load of the data
pointer on every pass. A loop of loads over the same buffer hoists all three.

The header load now carries `cinch.rc` (`!10`), the tag on Stage 3's other tagged header-word
accesses: the reference count's loads and stores, and the header store of a fresh object. The
payload accesses are `cinch.bytes` (`!5`), and nothing stores a header under that tag, so the two
cannot alias. Atomic read-modify-writes and calls into the runtime carry no tag and still alias
everything.

In a program that is not concurrent the load is plain, and the check over a buffer the loop does
not change leaves the loop. In a concurrent program, and in the seed, the load is atomic and
monotonic, which LLVM does not hoist. The seed's load gets the block-header tag its length and
data-pointer loads already carry, so both compilers describe the access alike.

Test: `seed/tests/bytes_header_tbaa.rs` reads the IR of `store-le64-at`'s wrapper. The header load
and the payload store must both be tagged, with different tags, and the header load's must be one
that the module's other header-word loads carry, where any are tagged.

Measured on `078988572` with "tag a non-negative I64 as an immediate Nat in place on 64-bit
targets" applied, without and with this change, each built with its own `cinch-project` driver at
`--opt 2`, on an x86-64 Linux VM under callgrind. Each program makes 1000 passes over a 64 KB
buffer, 8 bytes at a time (whole run, instructions):

| loop | before | after |
| --- | --- | --- |
| `store-le64-at` under its guard | 98,757,589 (12 a store) | 57,802,589 (7 a store) |
| `load-le64-at` under its guard | 49,570,541 | 49,570,541 |

An inflate built on the same two trees does not change: 6,314,914,275 instructions on Silesia's
`dickens` with and without it.

Checked on main `dd48b4847` (x86-64 Linux):
- `tooling/bootstrap.sh --seed-stage3 check`;
- `bytes_header_tbaa` through `cargo test` on the seed, and on Stage 3 through
  `tooling/run-stage-targets.sh --stage 3`;
- the test alone, without the change: it fails on the seed built from `dd48b4847`, and on a Stage 3
  built from `078988572`.
