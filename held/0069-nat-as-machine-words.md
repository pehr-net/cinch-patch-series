# 0069: `Nat` as machine words, the evidence so far

Not designed yet; this note holds the measurements that put the cost of a `Nat` on the list.
Sources: one probe built by Stage 3 (the fork at e5cec2255 with the series) at `--opt 2` with
ThinLTO, counted with callgrind on cincha, 2026-12-23. The same probe measured held/0045.

## a. A `Nat` counter costs as much as a byte access

The loop, a u32 read over a 4 MB buffer, with a `Nat` counter as the termination measure:

```
r32: Bytes -> I64 -> I64 -> Nat -> I64
r32 b j acc k =
  if k == 0 then acc
    else
      let w = le32-at b j in
      r32 b (wrapping-add-i64 j 4) (wrapping-add-i64 acc w) (k - 1)
```

It runs 23 instructions a pass (1,048,576 passes, 24,117,248 instructions in the loop):

- a1. **The access is 10:** a sign test, the length load, the bound compare, the data
  pointer load and the load itself.
- a2. **The counter's `k - 1` is 8:** `cmp $3; jb; mov; and $1; je; lea -2; test $1; je`. The
  tag is tested twice, the small-integer path subtracts, and the boxed path calls
  `cinch_nat_sub` (cold) and drops the boxed value through `cinch.typed.rc.drop.leaf`.
- a3. **The loop itself is the other 5.**

The same 8 instructions appear in every loop the probe measured: a two-byte u16 read (32 a
pass), Parquet's gather (49) and a u32 store (27).

## b. It also stops LLVM hoisting loads out of loops

`cinch_nat_sub` and the drop are calls that return into the loop and may write memory. So
LLVM cannot move any load across them, and a buffer's length and data pointer are reloaded on
every pass (held/0045, a2). A counter held as a machine word would remove those calls from the
loop entirely, and with them one of the two reasons held/0045 gives.

## c. What would settle the design

- c1. The same probe with the counter as an `I64` and the termination measure proved some
  other way, if the language allows it today: how much of the 8, and of held/0045's reloads,
  goes away.
- c2. How often a `Nat` exceeds 2^62 in a loop counter in practice. If never, the boxed path
  is a cold call that the counter's range could prove unreachable.
