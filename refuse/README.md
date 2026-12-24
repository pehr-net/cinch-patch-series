# The refusal corpus

Programs Stage 3 must refuse, with the controls it must accept, run on every Stage 3 the
series builds, as gold is. What the corpus is for and what its first run found:
[held/trust-base.md](../held/trust-base.md), section c.

Each case is a standalone entry in upstream's corpus form (`seed/tests/cinch_corpus.rs`), so
it can move into upstream's `seed/tests/cinch/<suite>/` unchanged. Its first line states the
outcome:

- `-- expect: refuse "needle" ...`: the build fails, and its output holds every needle;
- `-- expect: check`: the build succeeds;
- `-- expect: run N`: the build succeeds and the program exits N.

| Directory | What it holds |
|---|---|
| `fixed_array/` | FixedArray indices (friction 70) |
| `foreign_contract/` | refined foreign results and `#[trust-contract]` (friction 71) |
| `false_lemma/` | false `bv_decide` and omega lemmas, a growing measure |
| `byte_bounds/` | byte accesses with a false bound (held/0044's false probe) |

`run-refuse.sh STAGE3 DIR...` builds every case under the directories with that Stage 3 and
prints one line a case and a tally; it exits 1 when any case does not do what it states. It
runs inside the kit's build sandbox, where `CINCH_PROJECT` and `PORT_CACHE` are set. The
series' own `tests/*/seed/tests/cinch/` cases are passed to it too, so a patch's refusals keep
running after the patch lands.
