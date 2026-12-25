# Bisect: two silent wrong answers in Stage 3

When did frictions 118 and 120 ([friction.md](friction.md)) enter upstream's main? Both give a wrong value
with no error. Patch 0086 repairs friction 118, and patch 0087 friction 120.

The bisect follows main's own line, the merges and commits upstream put there, and no side branch.
`bisect_tables.py` writes the tables from git, GitHub's release list and `bisect.json`; add a result there.

- **Good and bad come only from a run** whose control gave its right answer. "Won't build" is neither.
- **Expected comes only from reading:** bad where the source holds the rule at fault
  (`let-result-escapes` for friction 118, `proof-case-alias` for friction 120), good where it does not.

<!-- bisect_tables.py: begin -->
Main's official line is `git rev-list --first-parent --reverse 970e0380b215898a9df1d48ad3dcf0a7a15a99ac`, read on 2026-12-24: 6,459 commits, 195 of them merges. A position counts from 1, the oldest.

**Table 1. Every upstream tag.**

| Position | Tag | Commit | Commit time (UTC) | Published (UTC) | [friction 118](friction.md): an inner let takes over an outer name | [friction 120](friction.md): a pattern that reuses the matched name |
| --- | --- | --- | --- | --- | --- | --- |
| 5415 | nightly-20261122-809792303790-45016316411 | 809792303790 | 2026-11-22T11:14:01Z | 2026-11-22T11:31:43Z | not run, expected bad | not run, expected good |
| 5470 | nightly-20261123-d8fc8500242e-45160508435 | d8fc8500242e | 2026-11-23T06:41:28Z | 2026-11-23T10:58:15Z | not run, expected bad | not run, expected good |
| 5477 | nightly-20261124-7cced570b3b3-45474955907 | 7cced570b3b3 | 2026-11-24T19:53:19Z | 2026-11-25T11:28:55Z | not run, expected bad | not run, expected good |
| 5663 | nightly-20261129-c5785c16c372-46259761927 | c5785c16c372 | 2026-11-29T10:33:33Z | 2026-11-30T11:54:03Z | not run, expected bad | not run, expected good |
| 6384 | nightly-20261217-127ad2be0df2-50121640426 | 127ad2be0df2 | 2026-12-17T18:04:54Z | 2026-12-17T18:22:14Z | not run, expected bad | not run, expected bad |
| 6390 | nightly-20261217-ea2e625b4249-50175536997 | ea2e625b4249 | 2026-12-17T22:23:19Z | 2026-12-18T00:41:37Z | not run, expected bad | not run, expected bad |
| 6392 | nightly-20261218-2165d5c15061-50253923066 | 2165d5c15061 | 2026-12-18T07:12:52Z | 2026-12-18T09:37:20Z | not run, expected bad | not run, expected bad |
| 6393 | nightly-20261218-98e0e5a5f39f-50274554631 | 98e0e5a5f39f | 2026-12-18T10:17:54Z | 2026-12-18T10:36:53Z | not run, expected bad | not run, expected bad |
| 6400 | nightly-20261219-2b438d11fc70-50551929362 | 2b438d11fc70 | 2026-12-19T23:08:52Z | 2026-12-20T00:51:52Z | not run, expected bad | not run, expected bad |
| 6425 | nightly-20261221-65ea4eeaa34b-50750516552 | 65ea4eeaa34b | 2026-12-21T07:20:27Z | 2026-12-21T08:09:54Z | not run, expected bad | not run, expected bad |
| 6435 | nightly-20261222-e5cec2255531-51054249989 | e5cec2255531 | 2026-12-22T12:11:57Z | 2026-12-22T12:31:29Z | not run, expected bad | not run, expected bad |
| 6447 | nightly-20261224-7a2ca7d54f6e-51543038534 | 7a2ca7d54f6e | 2026-12-24T08:02:59Z | 2026-12-24T09:23:35Z | not run, expected bad | not run, expected bad |

**Table 2. Untagged points.**

| Position | Commit | Commit time (UTC) | What it is | [friction 118](friction.md): an inner let takes over an outer name | [friction 120](friction.md): a pattern that reuses the matched name |
| --- | --- | --- | --- | --- | --- |
| 216 | 62176023896c | 2026-11-01T16:42:30Z | moves a `let` outward, bound under its source name (the rule of friction 118) | not run, expected bad | not run, expected good |
| 346 | ac827155896e | 2026-11-03T13:59:15Z | the first record of matching Stage 2 and Stage 3 | not run, expected bad | not run, expected good |
| 5722 | 8ee1443b34ab | 2026-12-03T08:59:11Z | the merge before friction 120's suspect | **bad** | **good** |
| 5725 | bdda395ce07f | 2026-12-03T14:18:57Z | friction 120's suspect: brings in 1984b0ba7, which adds `proof-case-alias` | **won't build** | **won't build** |
| 5726 | 7acf6a73ab10 | 2026-12-03T16:10:54Z | the next commit: pins a newer seed and library for that merge | **won't build** | **won't build** |
| 6445 | 078988572f93 | 2026-12-24T01:12:40Z | the ports' pin | not run, expected bad | not run, expected bad |
| 6450 | dd48b48474aa | 2026-12-24T14:55:45Z | the first version run | **bad** | **bad** |
| 6452 | c8348fcceca7 | 2026-12-24T17:28:20Z | the newest version run so far | **bad** | **bad** |

**Table 3. The runs behind each good and bad.**

| Commit | Fault | Program | It gave | Right answer | Control gave | Control should give | Date | Compiler | Library |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dd48b48474aa | friction 118 | tests/friction/118/smallest.cinch | 9 | 100 | 100 | 100 | 2026-12-24 | Stage 3 built from this commit, no patches | its own |
| dd48b48474aa | friction 120 | tests/friction/120/smallest.cinch | 3 | 2 | 2 | 2 | 2026-12-24 | Stage 3 built from this commit, no patches | its own |
| bdda395ce07f | friction 118 | tests/friction/118/smallest.cinch | won't build | 100 |  | 100 | 2026-12-24 | Stage 1 is refused by the seed this commit pins: `Cinch.Structural.StructuralPattern` "occurs nested inside another type constructor" |  |
| bdda395ce07f | friction 120 | tests/friction/120/smallest.cinch | won't build | 2 |  | 2 | 2026-12-24 | Stage 1 is refused by the seed this commit pins: `Cinch.Structural.StructuralPattern` "occurs nested inside another type constructor" |  |
| c8348fcceca7 | friction 118 | an earlier copy with other variable names (bisect.md at 6539432) | 9 | 100 | 100 | 100 | 2026-12-24 | Stage 3 built from this commit, no patches | its own |
| c8348fcceca7 | friction 120 | an earlier copy with other variable names (bisect.md at 6539432) | 3 | 2 | 2 | 2 | 2026-12-24 | Stage 3 built from this commit, no patches | its own |
| 8ee1443b34ab | friction 118 | tests/friction/118/smallest_old.cinch | 9 | 100 | 100 | 100 | 2026-12-24 | Stage 3 built from this commit, no patches | its own |
| 8ee1443b34ab | friction 120 | tests/friction/120/smallest_old.cinch | 2 | 2 | 2 | 2 | 2026-12-24 | Stage 3 built from this commit, no patches | its own |
| 7acf6a73ab10 | friction 118 | tests/friction/118/smallest_old.cinch | won't build | 100 |  | 100 | 2026-12-24 | Stage 0 stops: its runtime library defines `PollFd` twice on Linux (seed/runtime src/sys/mod.rs) |  |
| 7acf6a73ab10 | friction 120 | tests/friction/120/smallest_old.cinch | won't build | 2 |  | 2 | 2026-12-24 | Stage 0 stops: its runtime library defines `PollFd` twice on Linux (seed/runtime src/sys/mod.rs) |  |

**Table 4. The seed compiler on the same programs.** These rows decide no good or bad above.

| Commit | Fault | Program | It gave | Right answer | Control gave | Control should give | Date |
| --- | --- | --- | --- | --- | --- | --- | --- |
| dd48b48474aa | friction 118 | tests/friction/118/smallest.cinch | 100 | 100 | 100 | 100 | 2026-12-24 |
| dd48b48474aa | friction 120 | tests/friction/120/smallest.cinch | 2 | 2 | 2 | 2 | 2026-12-24 |

**Bounds, from runs alone.**

- **friction 118:** newest good none, oldest bad 5722; 115 merges could have brought it in.
- **friction 120:** newest good 5722, oldest bad 6450; 71 merges could have brought it in.
<!-- bisect_tables.py: end -->

## Where it ended, 2026-12-24

No further builds are planned: the repairs go on the current head whatever a bisect says.

- **friction 118:** no good version found; wrong in every version run, the oldest `8ee1443b3` (2026-12-03). By
  reading, its rule (a moved `let` keeps its source name) is on the line from `621760238` (2026-11-01), before the
  first record of matching Stage 2 and Stage 3.
- **friction 120:** right at `8ee1443b3` (2026-12-03) and wrong at `dd48b4847` (2026-12-24), both run. By reading, it
  came in with the merge `bdda395ce`, three commits after the good one, which brings in `1984b0ba7` and its
  `proof-case-alias`. No run shows that: neither `bdda395ce` nor `7acf6a73a`, the commit after it, builds.
- **What the runs do not separate:** `8ee1443b3` takes only the older syntax and `dd48b4847` ran today's, so the two
  ran different spellings of one program. No version run takes both.

## The programs

Each program's answer is its exit code. A result counts only when the control gives its answer too; any other
exit, or a refusal, is recorded as what it said and is neither good nor bad.

| Fault | Program | Right | With the fault | Control | Gives |
| --- | --- | --- | --- | --- | --- |
| friction 118 | [smallest.cinch](tests/friction/118/smallest.cinch) | 100 | 9 | [smallest_control.cinch](tests/friction/118/smallest_control.cinch) | 100 |
| friction 120 | [smallest.cinch](tests/friction/120/smallest.cinch) | 2 | 3 | [smallest_control.cinch](tests/friction/120/smallest_control.cinch) | 2 |

Versions before `29ac4849b` (2026-12-14) run the `_old` copy beside each, the same program in the older syntax.
