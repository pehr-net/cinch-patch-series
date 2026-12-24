runtime-ir: tag a non-negative I64 as an immediate Nat in place on 64-bit targets

A bound written in the library's own form, `from-i64 j <= from-i64 n - 4` under `0 <= j && 4
<= n`, is the guard `data/bytes`' `-at` accesses ask a caller for. A direct `data/nat.from-i64`
application is already inlined by `inline-known-unary`, but the guard reaches the conversion
through the runtime intrinsic's worker, which Stage 3 emits as a call to `cinch_nat_from_i64`.
The optimiser cannot see into that call. So in every pass of a loop the guard keeps two calls,
then a Nat subtraction and a Nat comparison, each with its tag tests.

On a 64-bit target the runtime makes every non-negative `I64` an immediate `Nat`
(`NAT_IMMEDIATE_MAX` is `2^63 - 1`). For those, `cinch_nat_from_i64` returns `(x << 1) | 1`;
for a negative `x` it raises. This change makes the `natFromI64` worker emit
`nat-from-i64-fast`, the helper the bytes workers use for a length, as the seed's
`nat_from_i64_word` already does. That helper tags in place and calls the same runtime entry
otherwise. Its inline bound was `2^62 - 1`; on a 64-bit target it is now `NAT_IMMEDIATE_MAX`,
so the test is `x >= 0`, which a guard's `0 <= j` decides. That is exact: the word is unsigned
and read back with `lshr`, so a value at or above `2^62` round-trips and the shift needs no wrap
flag. The conversion therefore decides exactly what the call decided, and needs no fact about
the program to be exact. With the words visible, the facts in the guard fold the tag tests, the
subtraction and the comparison down to `I64` compares. A 32-bit target is unchanged.

Tests:
- `attributes.rs`, `nat_from_i64_wrapper_tags_in_place`: the `natFromI64` wrapper's IR carries
  the `2^63 - 1` test, the shift and the tag. On `078988572` Stage 3's wrapper is a bare call, so
  it fails there;
- `seed/tests/cinch/nat_from_i64/`: the guard decides the bound exactly at its edges (lengths 3,
  4 and 9, and offsets next to `2^63 - 1`), and `from-i64` keeps the value at `2^62 - 1`, `2^62`
  and `2^63 - 1`: compared with a `Nat` literal, converted back with `to-i64`, and in a
  subtraction;
- the same guard without `0 <= j` is refused, since `from-i64`'s precondition has no evidence.
  A negative value reaches the conversion only in a program that was refused.

Measured on `078988572` against the same tree without this change, each built with its own
`cinch-project` driver at `--opt 2`, on an x86-64 Linux VM under callgrind. A small probe runs
each loop over a 4 MB buffer; the figures are instructions per pass of the hot loop, the loop's
own counter included:

| loop | before | after |
| --- | --- | --- |
| u32 sum, `load-le32-at` under the guard | 55 | 27 |
| u16 sum, two byte reads under the guard | 61 | 37 |
| u32 store, `store-le32-at` under the guard | 58 | 30 |
| gather: a u32 index, then a u32 read and store, each guarded | 153 | 59 |
| u16 sum, two `get-u8-at` with plain I64 bounds | 33 | 31 |
| u16 sum, one plain I64 guard for both bytes | 31 | 34 |

The last row has no conversion in it. Its two builds run the same instructions bar three
register moves: the loop shares a function with the others, whose shorter loops change its
register allocation.

A whole program shows the same. An inflate with its table, copy and refill guards in this form
decodes the raw, zlib and gzip forms of Silesia files, three callgrind runs each, identical
every time (whole run):

| input | before | after | fewer |
| --- | --- | --- | --- |
| `dickens` | 7,863,835,175 | 6,314,914,275 | 19.7% |
| `xml` | 2,323,142,305 | 1,781,486,799 | 23.3% |
| `x-ray` | 10,532,340,494 | 8,640,857,750 | 18.0% |

Its output is unchanged.

The widened bound is what does it. Routing the worker through `nat-from-i64-fast` with its old
`2^62 - 1` bound removes the call from the fast path, but it leaves a branch to it that the
guard's `0 <= j` cannot decide, so the Nat words stay opaque and the guard keeps its Nat
arithmetic.

Checked on main `078988572` (x86-64 Linux):
- `tooling/bootstrap.sh --seed-stage3 check`;
- the three tests through `cargo test` on the seed;
- the same on Stage 3 through `tooling/run-stage-targets.sh --stage 3`;
- the tests alone on `078988572`, without the change: `nat_from_i64_wrapper_tags_in_place`
  fails on Stage 3 (`tests/attributes.rs:456`), where the wrapper's body is
  `%v0 = call i64 @cinch_nat_from_i64(i64 %arg0)` and nothing else, and passes on the seed,
  whose `nat_from_i64_word` already tags in place below `2^63 - 1`. The corpus cases pass there
  on both: they hold the conversion exact, which it was before.
