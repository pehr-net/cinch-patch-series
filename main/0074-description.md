runtime-ir: tag a non-negative I64 as an immediate Nat in place on 64-bit targets

A bound written in the library's own form, `from-i64 j <= from-i64 n - 4` under `0 <= j && 4
<= n`, is the guard `data/bytes`' `-at` accesses ask a caller for. Stage 3 emits `from-i64` as
a call to the runtime's `cinch_nat_from_i64`, which the optimiser cannot see into. So in every
pass of a loop the guard keeps two calls, then a Nat subtraction and a Nat comparison, each with
its tag tests. In a loop that sums the u32s of a buffer, that is 33 of the loop's 54
instructions.

On a 64-bit target the runtime makes every non-negative `I64` an immediate `Nat`
(`NAT_IMMEDIATE_MAX` is `2^63 - 1`). For those, `cinch_nat_from_i64` returns `(x << 1) | 1`;
for a negative `x` it raises. This change makes the `natFromI64` worker emit
`nat-from-i64-fast`, the helper the bytes workers use for a length. That helper tags in place
and calls the same runtime entry otherwise. Its inline bound was `2^62 - 1`; on a 64-bit
target it is now `NAT_IMMEDIATE_MAX`, so the test is `x >= 0`, which a guard's `0 <= j`
decides. The conversion therefore decides exactly what the call decided, and needs no fact
about the program to be exact. With the words visible, the facts in the guard fold the tag
tests, the subtraction and the comparison down to `I64` compares. A 32-bit target keeps the
call and the narrower bound.

Two cases in `seed/tests/cinch/nat_from_i64/` show the behaviour:
- the guard decides the bound exactly at its edges: lengths 3, 4 and 9, and offsets next to
  `2^63 - 1`. `from-i64` keeps the value across the range, at `2^62 - 1`, `2^62` and
  `2^63 - 1`: compared with a `Nat` literal, converted back with `to-i64`, and in a subtraction;
- the same guard without `0 <= j` is refused, since `from-i64`'s precondition has no
  evidence. A negative value reaches the conversion only in a program that was refused.

Measured with each loop over a 4 MB buffer, built at `--opt 2` on `078988572` (callgrind,
x86-64). The figures are instructions per pass of the hot loop, the loop's own counter
included:

| loop | before | after |
| --- | --- | --- |
| u32 sum, `load-le32-at` under the guard | 54 | 27 |
| u16 sum, two byte reads under the guard | 56 | 30 |
| u32 store, `store-le32-at` under the guard | 58 | 30 |
| gather: a u32 index, then a u32 read and store, each guarded | 153 | 59 |
| u16 sum, two `get-u8-at` with plain I64 bounds | 31 | 31 |

A whole program shows the same. An inflate that decodes the raw, zlib and gzip forms of
Silesia's `dickens`, with its table, copy and refill guards in this form, built the same way:
3,370 million instructions before, 1,634 million after (52% fewer). Of these, its decode loop
went from 1,856 million to 1,057 million. Its output is unchanged.

The widened bound is what does it. Routing the worker through `nat-from-i64-fast` with its
old `2^62 - 1` bound removes the call, but it leaves a branch to it that the guard's `0 <= j`
cannot decide. So the Nat words stay opaque, and the guard keeps its Nat arithmetic: the u32
sum is 53 instructions a pass, the gather 134 and the store 55, and the inflate runs 2,762
million.

Checked on main `078988572` (x86-64 Linux):
- `tooling/bootstrap.sh --seed-stage3 check`;
- both cases through `cargo test --test cinch_corpus` on the seed;
- both cases on Stage 3 through `tooling/run-stage-targets.sh --stage 3`.
