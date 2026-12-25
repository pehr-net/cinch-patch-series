# 0070, the batched release walk: held

`release_graph` counts and credits every block it frees. 0070 adds these up over the walk and
settles them in one batch, or whenever the freed bytes pass CREDIT, so that another thread
checking the heap cap never sees the heap much fuller than it is. It works; it is held because
the programs we have gain almost nothing.

Instructions under callgrind on chatg, 2026-12-24, base 078988572 with 0002, 0003, 0009, 0013,
0036 to 0039 and 0062 to 0064:

| Program | Without 0070 | With 0070 | Change |
| --- | --- | --- | --- |
| Release probe, whole program | 467,618,442 | 448,101,011 | 4.2% fewer |
| Release probe, `release_graph` | 304,529,200 | 285,011,800 | 6.4% fewer |
| cinch-protobuf d31b17d, profile step | 1,220,627,095 | 1,218,598,005 | 0.17% fewer |
| the same, `release_graph` | 133,477,875 | 131,448,816 | 1.5% fewer |
| cinch-arrow e54baa8, int64 column sum | 2,553,752,951 | 2,553,755,995 | none (3,044 more) |

- a1. **Why the probe gains and Protocol Buffers does not.** The probe drops large graphs whole
  and spends 65% of its instructions in the walk; Protocol Buffers spends 11% there, and the walk
  itself gains less. That its graphs are smaller, so that a batch saves less, is the likely reason
  and was not measured.
- a2. **What the CREDIT bound costs.** Before it, the probe gained 6.0% in all and 9.2% in the
  walk. The bound is what keeps the heap cap right across threads, so it stays.
- a3. **How the two sides were made.** One compiler, the runtime alone exchanged: with 0070, and
  the provider of 078988572. Their sources differ in heap.rs, rc.rs and small.rs of
  seed/runtime/src, 0070's own files.

Not measured: time, and programs with several threads. Take it up again for a program that spends
most of its time dropping large graphs. Its pins (0070b alone on 078988572, 0070c on the Arrow set) name the
commit 0070 makes on that base, so another base needs a new pin.
