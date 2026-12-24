# 0045: read a Bytes parameter's checks once per loop, not once per access

A design item, nothing built. It folds in 0047, whose number stays unused. The question: in a
self tail call loop that passes a Bytes parameter on unchanged, can Stage 3 read that buffer's
null test, kind test, length and data pointer once before the loop, rather than at every
access? Today it reads them at every access, and that is about a third of what Parquet's
gather costs per value.

Sources: `compiler/cinch/runtime-ir/array.cinch` (`bytes-access-worker-ex`) and the seed's
`codegen.rs` in the fork at e5cec2255; upstream f6a7b5257 and 734fe72bf; a probe of four loops
built by Stage 3 at `--opt 2` with ThinLTO and counted by callgrind on cincha, 2026-12-23, with
each variant's IR edited on its way into clang so the link and runtime were the driver's own.

## a. What a byte access costs today

- a1. **Every access re-reads the buffer.** The worker emits, per access:
  - a null test of the handle;
  - for a store, a header load, shift, mask and kind compare (writable buffers only);
  - the length load;
  - a sign test, an add and a bound compare;
  - the data pointer load, then the access itself;
  - a cold slow path.
- a2. **LLVM cannot hoist any of it out of the loop,** for two reasons:
  - Every loop's Nat fuel `k - 1` calls `cinch_nat_sub` and drops a boxed fuel. Both calls
    return into the loop and may write memory.
  - Most of these loads sit behind a guard or a null test. Hoisting such a load means
    running it before LLVM knows the address is valid, and nothing tells LLVM that it is.
- a3. **Instructions per pass of the hot loop,** callgrind, x86-64:

  | loop | as emitted | with `!invariant.load` on the length and data pointer |
  | --- | --- | --- |
  | u32 read | 23 | 22 |
  | two-byte u16 read | 32 | 32 |
  | Parquet's gather (2 reads, 1 store) | 49 | 47 |
  | u32 store | 27 | 27 |

  Tagging the store's header load like every other header access (`!tbaa !10`) moved nothing.
  Neither did declaring the runtime's slow calls as touching no memory the program can see.

## b. Why not metadata

- b1. **`!invariant.load` is unsound here.** Upstream removed it from both loads in both
  compilers on 2026-11-25 (f6a7b5257, 734fe72bf). The runtime sets the length to 0 at release
  and reuses the block, while LLVM reads the mark as holding for the whole program.
- b2. **It would not buy much even if it were sound.** Only one length, the gather's index
  buffer, leaves the loop (a3). What blocks the rest is a2, and a mark addresses neither cause.

## c. The proposal

- c1. **Read the checks in the loop's entry block.** In a self tail call loop where a Bytes
  parameter is passed unchanged to the recursive call, Stage 3 reads that buffer's null test,
  length and data pointer in the entry block, ahead of `self.loop:`. A buffer the loop stores
  to also gets its kind test there. The loop's accesses then use those values.
- c2. **Why it is sound.** The loop holds the handle throughout, so the buffer cannot be
  released inside it. A buffer's kind, length and data pointer change only at release.
- c3. **Expected gain, from reading the machine code, not measured:** Parquet's gather from
  49 to about 32 instructions per value, and the u32 read from 23 to 20.
- c4. **It belongs in its own lane, not the series.** It changes how Stage 3 lowers self tail
  call loops and the bytes workers. held/0044 changes the same worker at the `br i1 valid`
  line, so the two need to be built together.
- c5. **Upstream would see the problem first, as a short reproduction:** the u32 read loop or
  the store loop, with its counts.

## d. Not this item

- d1. **The Nat fuel itself costs 8 instructions per pass in every loop.** Its tag is tested
  twice, and it calls the slow `cinch_nat_sub` and drops a boxed value. A candidate for
  whoever owns the Nat and reference-count code generation.

## e. Measured at 078988572

Callgrind instructions per pass of each loop's hot block, from the same probe in the new names,
built by the plain Stage 3 at `078988572` on x86-64 (cincha, 2026-12-24). The reads use the
guard the pin's own code uses, `4 <= n && from-i64 j <= from-i64 n - 4`. Variant "no kind
test" sets every store's kind test to true in the module's IR on its way into clang, which is
what the loop would pay if c1 hoisted that test.

| loop | plain | metadata (b) | no kind test |
| --- | --- | --- | --- |
| r32, u32 read | 54 | 54 | 56 |
| r16, two u8 reads | 31 | 31 to 33 | 31 |
| r16g, guarded u8 reads | 26 | 26 to 27 | 26 |
| r16p, u16 read, pin guard | 56 | 56 | 58 |
| gather | 153 | 153 | 146 |
| fill, u32 store | 58 | 58 | 52 |

- e1. **The metadata changes nothing at the pin.** `!invariant.load` on the length and data
  pointer, a memory attribute on `cinch_nat_sub`, `cinch_drop_slow` and `cinch_nat_from_i64`,
  and a noreturn mark on the cold slow paths each give the counts of the plain column.
- e2. **What c1 can still buy is small.** Hoisting the kind test saves 6 instructions a store:
  fill 58 to 52, the gather 153 to 146. A read has no kind test. In r32's machine code the
  buffer's length is loaded twice and the data pointer once per pass, so hoisting those saves
  at most 3 more, of 54.
- e3. **The guard is where the time goes.** In r32, 33 of the 54 instructions are the guard:
  two calls to `cinch_nat_from_i64`, a boxed `n - 4` and a Nat compare, each with its tag
  tests. The Nat fuel takes 9 more. c1 does not touch either.
- e4. **It stands alone.** c1 acts on every Bytes access in a self tail call loop and needs no
  other item. It does not need 0046: the probe's u16 loops define their own reads.
- e5. **So it stays held.** Its yield at the pin (10 percent on a store loop, about 5 on a read
  loop) does not pay for a change to how Stage 3 lowers loops. The guard's Nat comparison is
  the larger cost and has its own items: a guard Stage 3 can lower to I64, and held/0069 for
  the fuel.
