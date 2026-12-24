# Egg cartons and reuse: would either cut Stage 3's cost per object?

A design study, nothing built. The question: would an "egg carton" allocator (aligned cartons of
8 to 64 cells, one header per carton, a free that rounds the pointer down and clears a bit) cut
Stage 3's cost per object, with or without Perceus-style reuse, and does the proof system
tolerate each? The model is `slab-reuse.py` beside this note; every number it uses is one row of
its `COST` table, marked measured or estimated.

Sources: seed/runtime and compiler/cinch in the fork at the pinned library provider 00f57ec7a
and at e5cec2255 (0050's re-pin); the release_graph probe (callgrind on cincha, 2026-12-23);
the proofs pilot's recon and p2; held/0044.

## a. What Stage 3 has today

- a1. **The small heap is already a carton allocator, with big cartons.** `seed/runtime/src/small.rs`:
  - 64 classes of 8 to 512 bytes;
  - each served from 64 KiB pages aligned to their size, so a free finds its page by rounding
    the pointer down;
  - a 128-byte page header holding the class, the owning heap, a use count, a free list and a
    bump pointer;
  - a free by the owning thread is a push onto the page's free list (no lock, no atomic), and
    a free from another thread is one compare-and-swap onto the owner's remote list.

  The proposal differs in two things only: the carton size (1 to 2 KiB against 64 KiB), and a
  bitmap in place of the free list.
- a2. **Where a free's instructions go is not the data structure.** At 00f57ec7a every free
  goes through `dispose`, about 85 to 90 (the probe, r2):
  - `drop_box_payload` out of line, about 15;
  - `free_in` about 70: the hooks check, the owner range, `count_freed`, `discharge`'s credit,
    the owner-thread test, the push.

  The push itself is three or four of those. e5cec2255's `dispose_fast` (`rc.rs` 1076) routes
  a shaped block straight to `try_free_small_fast`, which still pays `owns`, `count_freed` and
  `discharge` around the same push. Estimated 25 to 40.
- a3. **The walk is the larger half and no allocator touches it.** `release_graph` costs about 100
  per freed block (r3): visit, slot read, child header, count decrement, leaf test, park and
  resume.
- a4. **Stage 3 already does Perceus reset/reuse.** `compiler/cinch/runtime-ir/match.cinch`:
  - `reset-reuse-arm`, `rebuild-case-cell`, and `expression-with-reuse` ("Full Perceus
    reset/reuse across let, if, proof wrappers, and cross-constructor same-size cells").
    They are gated on `reclaim`, which is on unless `--no-reclaim`.
  - Where uniqueness isn't known, the rebuild emits `cinch.typed.rc.unique`, then reuses the
    cell on a hit and allocates on a miss.
  - Where the type is declared unique (`data %1` or `%aff`, read through
    `writer-type-is-non-nullary-unique` in `runtime-ir/ownership.cinch`), `is-uniq` drops the
    test and stores into the cell directly. Planning is `ownership.cinch`'s reset/reuse, with
    branch-sunk, frame-limited reuse (Lorenzen and Leijen, ICFP 2022).
  - `tail.cinch`'s `trmc-emit-reuse-or-alloc` does the same inside tail-recursion-modulo-cons
    loops.
  - `#[alloc("in-place")]` (`infer/fip.cinch`) lets a program demand it and be refused where
    it can't be had.
- a5. **The probe's shapes give reuse nothing to take.** Reuse fires where a `case` takes a unique
  cell apart and an allocation of the same size follows. Lists and trees built and then dropped
  whole have no such pair, so in the probe every free went through `dispose` and reuse never
  fired. The release_graph session's reuse probe (relgraph-probe.md in the hub's notes) tests
  the shapes where it should: three list passes (a hand-written reverse, a non-tail map, the
  library's reverse), each 100 times over 10 rounds of a 1,000-cell list, plus a 100,000-step
  record rebuild.
  - Without reuse they would allocate 3.4 M cells. They allocated 1.3 M, of which 300,000 are
    the first builds.
  - So reuse fires on most shapes and one shape misses it. [Which shape, and the hit and miss
    cost, go here when the per-shape split reports.]

## b. The model: instructions per object, allocation plus release

`python3 held/slab-reuse.py`; the middle of each range. Column a and the walk are
measured; columns b to e also rest on estimated rows (the fast free, the bitmap and refill, the
reuse hit), each marked in `COST`, until release_graph's 0050 and reuse figures replace them:

| shape | a today | b 0050 | c carton | d reuse | e both |
|---|---|---|---|---|---|
| list built and dropped whole | 208 | 154 | 152 | 154 | 152 |
| list mapped, input unique | 208 | 154 | 152 | 6 | 6 |
| tree built and dropped | 171 | 116 | 114 | 116 | 114 |
| tree path-copied update | 208 | 154 | 152 | 21 | 21 |
| step records, threaded | 177 | 122 | 121 | 28 | 28 |
| long-lived among short-lived | 190 | 135 | 133 | 109 | 108 |

- b1. **0050 takes about 55 off every object, whatever the shape.** It is the measured split
  less the estimated fast path. The release_graph session expects 110 to 130 per block on its
  probe, which agrees.
- b2. **A carton bitmap is worth about 2 per object.**
  - A bitmap clear costs what a free-list push costs.
  - A find-first-set costs a little more than a pop.
  - A 1 KiB carton runs out every 30 to 60 allocations rather than every 2,000 to 4,000, so
    the refill slow path is paid more often.
  - The accounting around both stays.

  The model's spread (refill 60 to 120, bitmap 20 to 30) can't make this more than about 10
  either way.
- b3. **Reuse is worth 100 to 150 per object where it fires, and nothing where it doesn't.** A
  hit replaces an allocation, a free and a walk visit with a test and a header store. The
  question is coverage: which share of a port's objects are rebuilt from a unique cell of the
  same size. The flatbuffers verifier's records (p2, h3: rc, allocation and freeing are 75% of
  a verification) are the best candidate the ports have.
- b4. **The walk stays at about 100 per block on every shape reuse doesn't cover.** After 0050 it
  is two thirds of what is left.

## c. Memory: what a carton costs

`python3 held/slab-reuse.py`, second table (32-byte header: owner, bitmap, class and counts, a
list link):

| object | best carton | cells | overhead | one live cell pins |
|---|---|---|---|---|
| 16 B | 1 KiB | 62 | 3.1% | 1,008 B |
| 24 B | 1 KiB | 41 | 3.9% | 1,000 B |
| 32 B | 2 KiB | 63 | 1.6% | 2,016 B |
| today, any | 64 KiB page | 1,022 to 4,088 | 0.2% | about 64 KiB |

- c1. A carton must be a power of two to be found by rounding down, and one bitmap word holds 64
  cells. So the best carton per class is the largest power of two that fills to at most 64
  cells: 1 KiB for 16 and 24 bytes, 2 KiB for 32. One size past that, the bitmap caps the
  cells and half the carton is waste (2 KiB of 16-byte cells: 50%).
- c2. The carton's gain is pinning. One long-lived cell holds 1 to 2 KiB away from other classes
  rather than 64 KiB. It matters only when a class's demand falls and its pages stay scattered
  with survivors. A page with room is reused by its own class meanwhile, so steady churn wastes
  nothing either way.
- c3. The price is a header twenty times as dense (3 to 4% against 0.2%) and a refill every carton.
  If pinning shows up in a port's peak memory, the cheaper move is a smaller page (16 KiB keeps
  0.8% overhead and quarters the pin) rather than a different data structure.

## d. Proofs

- d1. **An allocator change is invisible to the prover.** Proofs, `%0` parameters, `erased` fields
  and `spec` code are erased before codegen (pilot, b1). Nothing in either compiler reads
  evidence when lowering (b2). No proposition names an address, a page or a carton.
  `#[alloc("in-place")]` and `no-alloc` count allocations; they don't name an allocator.
  Confirmed.
- d2. **Reuse rewrites only a cell nothing else refers to.** The token comes from the last
  reference: either `rc.unique` was true, or the type is declared unique
  (`data %1`, `%aff`), which the type checker holds to. A fact is attached to a binder, and the binder that gave up its cell is dead at the
  reuse, so no fact about the old cell can be used afterwards. A borrowed reference doesn't hold
  a count, but its lender keeps the cell alive across the borrow, so the lender's count stops
  reuse during it. This is Perceus's own argument, and Stage 3's lowering follows it. Confirmed
  from the source; not proved.
- d3. **f2's case: can a trusted bound rest on a cell that reuse rewrites?** Not as Stage 3 is
  built, for three reasons:
  - Reuse takes only constructor cells of uniform word layout (`match-reset-cell`,
    `rebuild-case-cell`), never a `KIND_BYTES` block.
  - `bytes.rs` fixes a buffer's length when it is made; only release clears it, "which is what
    lets the compiler keep facts over `bytes/len b` across writes to `b`".
  - A freed buffer's memory is already handed to the next allocation of its class by today's
    free list, in every program. The prover can't see that, because no live binder names it.

  Two rules would keep it so:
  - Any future reuse of a byte buffer must keep the length, or give the result a fresh binder
    with no carried facts.
  - Under held/0044 the range test that would have trapped a reference-count bug becomes an
    out-of-bounds access. 0044 already rests on the counts being right, and reuse adds nothing
    to that, but it is one more reason 0044 stays held and behind its flag.
- d4. **Could a proof of uniqueness remove reuse's run-time test?** Stage 3 removes it today
  for a type declared unique (`data %1`, `%aff`) without the prover: `is-uniq` drops the test
  there, and proof evidence is unwrapped before the reuse lowering and never informs it. A proof-driven path would need evidence to reach codegen, which nothing
  does today. It would carry 0044's trust problem (sound only where the prover is). The test is
  3 or 4 instructions, so declaring the hot types unique where they are is the cheaper route to
  the same thing.

## e. Recommendation: reuse, not cartons

- e1. **Take 0050.** It is the largest single cut (about 55 per object on every shape) and needs no
  design.
- e2. **Don't build cartons.** The small heap already is one. A bitmap buys about 2 instructions
  per object, and smaller cartons cost header density and refills for a pinning gain no port has
  shown.
- e3. **Spend the effort on reuse coverage; the reuse itself already exists.** Find where the
  ports' hot objects miss it, and why:
  - not unique;
  - a size mismatch;
  - a shape the lowering refuses (guarded arms, view proxies, wide or value types, the
    conditions on `expression-with-reuse`'s `CCase`);
  - a record that is threaded through a `Result` rather than rebuilt.

  The flatbuffers verifier's step records are the first case. Port-side, its i4 already points
  the same way (state as arguments, not a `Result` of records).
- e4. **Then look at the walk.** It is about 100 per block on every shape reuse doesn't cover, so
  it is what bounds lists and trees dropped whole.
- e5. **A small allocator lever worth one measurement:** the per-object accounting.
  - `alloc_block_fast_small` makes four `Tally` adds and a `charge`.
  - The fast free makes `count_freed` and a `discharge`.

  With stats and the leak check off, counting per page at refill could take perhaps 10 off
  allocation and 5 off a free. That is an estimate; the callgrind split of `alloc.ctor` would
  settle it.

## f. What would change the recommendation

- f1. **Cartons:**
  - a port whose peak memory is dominated by pages pinned by a few survivors (c2): a smaller
    page first, cartons only if that fails;
  - or 0050's measured fast free coming out far above 40 with the push as the cause.
- f2. **Reuse:** the release_graph reuse probes showing the hit costs far more than 5 to 8, or that
  the ports' hot records almost never qualify. Then e3 becomes a compiler change, a wider reuse
  rule, rather than finding misses.
- f3. **The proof questions:** any reuse of a `KIND_BYTES` block at another length, or evidence
  reaching codegen (0044 leaving held). Either reopens d3.

## g. Open

- g1. The release_graph session's reuse-probe figures (hit cost, miss cost, coverage on its four
  probes) and 0050's measured per-free cost. Each replaces an estimated row in `COST`.
- g2. How much of the ports' allocation is shaped for reuse at all. A count of `rc.unique` hits and
  misses per port, from the existing build, would answer it without new code.
