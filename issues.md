# Upstream's issues, and what of ours they touch

All 276 issues on iand675/cinch's tracker, 234 open and 42 closed, read with their comments on 2026-12-24.
Friction numbers are [friction.md](friction.md)'s; "seed log" is [friction-rust-seed.md](friction-rust-seed.md). Patch numbers are the README's.

- a. **Same fault:** the issue and our item have one cause. **Same request:** both ask for one change.
- b. **Related:** the same part of Cinch, or an umbrella our item falls under. Closing the issue would not by
  itself close our item.
- c. **No item:** a report we read closely and have nothing for.
- d. Each match was checked by reading: our entry, our patch, or upstream's code at `970e0380b`. A match that
  rests on a run says so.

## Issues that match, and reports that do not

| Issue | Title | State | Friction | Patches | How sure | Why |
| --- | --- | --- | --- | --- | --- | --- |
| [382](https://github.com/iand675/cinch/issues/382) | The Rust seed rejects `#[diverges]` on `foreign import` | open | seed log 13 | superseded/0001 | same fault | The seed refuses `#[diverges]` on a foreign import, and Stage 3 accepts it. The issue is the better account: it adds that neither compiler enforces the attribute there. Upstream's pull request 388 repairs it. |
| [339](https://github.com/iand675/cinch/issues/339) | Stage 3 copies a list that is used once instead of reusing it in place | closed | 33 | none | same fault | A caller keeps its reference across a call that could take it, so the callee copies. The issue has the nested call, `total (inc xs)`, with the emitted code, and describes the cause better; friction 33 has a chain of lets. Pull requests 358 and 367 both changed this; the chain has not been run since. |
| [306](https://github.com/iand675/cinch/issues/306) | Make Stage 3 default check/build/run start from prechecked base.cpk interfaces in ~1s | open | 27 | none | same request | Its task 3 asks for `--shared` in the self-hosted driver, which is what friction 27 lacks. The reference still states the option without a qualifier. |
| [387](https://github.com/iand675/cinch/issues/387) | Food for thought: a ready-to-run toolchain download | open | 4 | none | related | The nightly lacks the library and runtime files, so `build` and `run` still need a source build: another cost of the gap friction 4 describes. |
| [380](https://github.com/iand675/cinch/issues/380) | A `prim` can't call a `foreign export` from the same program | open | none | 0062, 0063, 0064 | related | Same declarations, another fault. The three patches do not touch `primitive-uses`, so the refusal stays with them applied. No program of ours has a prim that calls its own export. |
| [379](https://github.com/iand675/cinch/issues/379) | Calling an allocating `foreign export` from a C thread corrupts the heap | open | 26 | none | related | Read against the runtime at 970e0380b. Only `cinch_run_main` claims the heap this takes, and a library with no `main` never calls it, so an export of such a library is not exposed. A program with a `main` that lets C call back on another thread is. |
| [363](https://github.com/iand675/cinch/issues/363) | What do the names in `#[decreases]` refer to? | open | seed log 12 | docs/0007 | related | docs/0007 documents measures and does not say which clause's names they use. If upstream takes the issue's first option, names from the signature only, the section's `count` example must name its parameters there. |
| [347](https://github.com/iand675/cinch/issues/347) | cinch build / run CLI help and docs mismatch (01-first-program) | closed | 4, 10 | none | related | A reader follows chapter 1 with the installed compiler and the commands differ. Closed by #359, whose bundle function in learn/08 is a way to build a program of several files, which friction 10 says the nightly cannot. |
| [340](https://github.com/iand675/cinch/issues/340) | `bounded(0)` is accepted for an in-place call on a `%1` argument that the caller still holds | closed | 32 | 0015 | related | The same wrong reading of `%1`, as proof that the caller holds no other reference. The issue is about the allocation bound and is closed by #358; friction 32 is the freed cell, which fails still on 078988572, after #358. |
| [336](https://github.com/iand675/cinch/issues/336) | "Learn the language" homepage inconsistency with current tutorial | closed | 5 | none | related | Another disagreement between the home page and the tutorial, now closed; not one friction 5 lists. |
| [328](https://github.com/iand675/cinch/issues/328) | Allocation bounds treat an in-place call as allocation-free even when its argument is shared | closed | 32 | 0015 | related | The issue 340 follows on from: the bound took any in-place call as free. Closed. |
| [309](https://github.com/iand675/cinch/issues/309) | Port user-facing CLI workflows (pkg, doc, repl, watch) and ergonomic driver flags from Rust seed to Cinch | open | 44, 45, 46, 52, 53, 54, 68, 69, 82 | 0037, 0038, 0039 | related | Asks for `cinch pkg` in the self-hosted compiler, `install [--locked]` included. Stage 3 has the command, and these are where it differs from the seed. None is named there, nor is `iface dump` (82). |
| [308](https://github.com/iand675/cinch/issues/308) | Extract seed/runtime/ and seed/tests/ to top-level workspace directories decoupled from the Rust seed | open | 73 | none | related | Asks for the test suite to run in CI against the self-hosted compiler, the change friction 73 wants. Pull request 360 is upstream's first step. |
| [305](https://github.com/iand675/cinch/issues/305) | Close remaining Stage 3 soundness and frontend acceptance gaps before freezing the Rust seed | open | 12, 15, 16, 17, 70, 73, 91, 110, 116, 117, 118, 120 | 0002, 0056, 0057, 0084, 0086, 0087 | related | The maintainer's list of what must match before the seed is frozen: Stage 3 no looser (70, 118, 120) and no narrower (12, 15, 16, 17, 91, 110, 116, 117) than the seed. It names none of ours. |
| [304](https://github.com/iand675/cinch/issues/304) | Account for specification TCB footprint and epistemic precision in verification manifests and audit reports | open | 72, 81, 87 | none | related | Asks for an audit report naming every external trust boundary. These three are assumptions the manifest leaves out or files elsewhere. |
| [302](https://github.com/iand675/cinch/issues/302) | Verify Pollack-consistency and AST/type parse-print round-tripping across interfaces and proof receipts | open | 15, 91 | 0056 | related | Asks that every exported scheme survive being printed and read back. 0056 repairs one that does not. The issue quotes `InRange` as a type whose printed form loses its contract; whether that is friction 91's cause was not checked. |
| [301](https://github.com/iand675/cinch/issues/301) | Add metamorphic parser invariance and boundary control-pair tests for attributes and contextual keywords | open | 13 | 0004, 0006, docs/0003 | related | Asks for one documented split of reserved and contextual words, and for a contextual word to work wherever a name does. docs/0003 corrects part of that table, and 0006 repairs one violation (`target`). 0004 only improves the message. |
| [161](https://github.com/iand675/cinch/issues/161) | [CT-093] Generalize demand-driven importing | open | 21, 22 | 0011 | related | Loads imported bodies where they pay. 0011 gives a program the library's scalar bodies, one part of that. |
| [128](https://github.com/iand675/cinch/issues/128) | [CT-060] Generalize destination passing | open | 56 | 0049, 0068 | related | Wants a product written into the caller's storage; our patches return it in registers. Pull request 371, merged 2026-12-25, returns pairs and triples in registers too, so both patches need a fresh look on 970e0380b. |
| [90](https://github.com/iand675/cinch/issues/90) | [CT-022] Generalize partial application fusion | closed | 41 | 0041 | related | Closed by pull request 298, which fuses an imported partial application. 0041 extends that to a function of the same program. |
| [89](https://github.com/iand675/cinch/issues/89) | [CT-021] Verify and regression-test saturated call recovery | open | 41 | 0041 | related | Its case, one argument spine split by lets and collected into one saturated call, is the shape 0041 repairs for the checker's own aliases. |
| [43](https://github.com/iand675/cinch/issues/43) | Check the full fold worker induction proofs with the self-hosted compiler | open | 12 | 0002 | related, not checked | Asks how a proof survives an import, and mentions a lemma that has to be defined locally. Friction 12 is one way an imported name in a proof fails; nobody has run the issue's two proofs with 0002. |
| [381](https://github.com/iand675/cinch/issues/381) | `terminal-ui` splits text into the wrong graphemes | open | none | none | no item | Grapheme splitting in `terminal-ui`. Our Unicode tables, which are being built, are what it needs. |
| [378](https://github.com/iand675/cinch/issues/378) | Values shared through arrays, `MVar`s and channels are freed too early | open | none | none | no item | Values freed too early when the runtime marks them shared and the compiler thinks the program is not concurrent. Friction 32 is also an early free, by another cause. |
| [373](https://github.com/iand675/cinch/issues/373) | Projecting a field from a temporary record silently drops linear siblings | open | none | none | no item | Dropped linear fields. Pull request 392 is open for it. |
| [368](https://github.com/iand675/cinch/issues/368) | Stage 3 doesn't specialise functions with a region parameter | open | none | none | no item | Region parameters and specialisation. Pull request 370 is merged for it. |
| [354](https://github.com/iand675/cinch/issues/354) | runtime: CINCH_HEAP_LIMIT=0 disables heap cap instead of clamping to HEAP_LIMIT_MAX | open | none | none | no item | `CINCH_HEAP_LIMIT=0`; the code is unchanged at 970e0380b. |
| [353](https://github.com/iand675/cinch/issues/353) | runtime: atomic RC overflow wraps RC_MIN into RC_FRAME (concurrent UAF) | open | none | none | no item | The atomic count has no overflow guard; the code is unchanged at 970e0380b. |
| [350](https://github.com/iand675/cinch/issues/350) | Introducing a let binding after an effect makes a tail-recursive loop grow the stack | closed | none | none | no item | Stack growth in an effectful loop, repaired. Friction 50 is the library's list-walking inflater. |
| [342](https://github.com/iand675/cinch/issues/342) | Stage 3 evaluates `(\|\|) False False` to `True` | closed | none | none | no item | Prefix `(\|\|)`, a wrong answer, repaired. Friction 18 is a refusal of a comparison passed as a value. |
| [294](https://github.com/iand675/cinch/issues/294) | Checking a tiny program takes 10 seconds with the full bootstrap interface package | open | none | none | no item | The time to check a small program. Friction 8 is the cost of building the compiler. |
| [63](https://github.com/iand675/cinch/issues/63) | Stage 3 rejects a guarded corec scan accepted and executed by the seed | open | none | none | no item | A guarded `corec` refused. No port uses codata. |

## The line each pull request would carry

Upstream's merged pull requests open with "Fixes #N." or "Closes #N." where they close the issue, and say
"Related to #N" otherwise. No patch of ours closes a whole issue. "Part of #N" is the maintainer's own wording in
the issues that split a larger one.

| Patch | Line |
| --- | --- |
| stage3/0002 | Part of #305. |
| stage3/0004 | Related to #301. |
| stage3/0006 | Part of #301. |
| stage3/0011 | Related to #161. |
| stage3/0015 | Related to #340. |
| stage3/0037 | Part of #309. |
| stage3/0038 | Part of #309. |
| stage3/0039 | Part of #309. |
| stage3/0041 | Part of #89. |
| stage3/0049 | Related to #128. |
| stage3/0068 | Related to #128. |
| stage3/0056 | Part of #305. Related to #302. |
| docs/0003 | Part of #301. |
| docs/0007 | Related to #363. |
| main/0084 | Part of #305. |

The line is here and in the README row, not in the `stage3/` patch files: a shared compiler is named by the
bytes of its patches, so a changed message would build every one again. It goes in when the pull request is made. Items with a description file, and 0084 and the docs patches, already carry it.

## Read, with nothing of ours to link

**Compiler tech tree** (one plan for an optimisation each; 211 issues). Some name a part of the compiler one of
our patches changes, but none describes a fault we logged.

| Issue | Title | State |
| --- | --- | --- |
| [69](https://github.com/iand675/cinch/issues/69) | [CT-001] Verify and regression-test lambda-set analysis | closed |
| [70](https://github.com/iand675/cinch/issues/70) | [CT-002] Verify and regression-test singleton devirtualization | open |
| [71](https://github.com/iand675/cinch/issues/71) | [CT-003] Verify and regression-test factory-site specialization | open |
| [72](https://github.com/iand675/cinch/issues/72) | [CT-004] Generalize selective context-sensitive CFA | open |
| [73](https://github.com/iand675/cinch/issues/73) | [CT-005] Investigate pushdown control-flow analysis | open |
| [74](https://github.com/iand675/cinch/issues/74) | [CT-006] Investigate abstract garbage collection | open |
| [75](https://github.com/iand675/cinch/issues/75) | [CT-007] Investigate abstract cardinality | open |
| [76](https://github.com/iand675/cinch/issues/76) | [CT-008] Generalize path-sensitive lambda sets | open |
| [77](https://github.com/iand675/cinch/issues/77) | [CT-009] Investigate relational closure correlations | closed |
| [78](https://github.com/iand675/cinch/issues/78) | [CT-010] Investigate demand-driven CFA | open |
| [79](https://github.com/iand675/cinch/issues/79) | [CT-011] Verify and regression-test environment trimming | open |
| [80](https://github.com/iand675/cinch/issues/80) | [CT-012] Generalize field-sensitive capture | open |
| [81](https://github.com/iand675/cinch/issues/81) | [CT-013] Verify and regression-test duplicate capture elimination | open |
| [82](https://github.com/iand675/cinch/issues/82) | [CT-014] Verify and regression-test constant capture elimination | open |
| [83](https://github.com/iand675/cinch/issues/83) | [CT-015] Verify and regression-test environment flattening | open |
| [84](https://github.com/iand675/cinch/issues/84) | [CT-016] Investigate environment splitting | open |
| [85](https://github.com/iand675/cinch/issues/85) | [CT-017] Generalize environment sharing | open |
| [86](https://github.com/iand675/cinch/issues/86) | [CT-018] Generalize recursive group environments | open |
| [87](https://github.com/iand675/cinch/issues/87) | [CT-019] Investigate capture rematerialization | open |
| [88](https://github.com/iand675/cinch/issues/88) | [CT-020] Generalize unboxed heterogeneous captures | open |
| [91](https://github.com/iand675/cinch/issues/91) | [CT-023] Generalize higher-order uncurrying | closed |
| [92](https://github.com/iand675/cinch/issues/92) | [CT-024] Investigate higher-order arity raising | closed |
| [93](https://github.com/iand675/cinch/issues/93) | [CT-025] Investigate Call Arity | open |
| [94](https://github.com/iand675/cinch/issues/94) | [CT-026] Generalize effect-aware eta expansion | open |
| [95](https://github.com/iand675/cinch/issues/95) | [CT-027] Generalize oversaturation splitting | open |
| [96](https://github.com/iand675/cinch/issues/96) | [CT-028] Generalize multiple entry points | open |
| [97](https://github.com/iand675/cinch/issues/97) | [CT-029] Investigate in-place partial application extension | open |
| [98](https://github.com/iand675/cinch/issues/98) | [CT-030] Generalize arity-specific indirect calls | closed |
| [99](https://github.com/iand675/cinch/issues/99) | [CT-031] Generalize local escape analysis | closed |
| [100](https://github.com/iand675/cinch/issues/100) | [CT-032] Generalize interprocedural escape summaries | closed |
| [101](https://github.com/iand675/cinch/issues/101) | [CT-033] Investigate partial escape analysis | closed |
| [102](https://github.com/iand675/cinch/issues/102) | [CT-034] Generalize scalar replacement | closed |
| [103](https://github.com/iand675/cinch/issues/103) | [CT-035] Investigate virtual closure graphs | open |
| [104](https://github.com/iand675/cinch/issues/104) | [CT-036] Generalize allocation sinking | open |
| [105](https://github.com/iand675/cinch/issues/105) | [CT-037] Investigate binding extent analysis | open |
| [106](https://github.com/iand675/cinch/issues/106) | [CT-038] Investigate region allocation | closed |
| [107](https://github.com/iand675/cinch/issues/107) | [CT-039] Investigate caller-allocated environments | closed |
| [108](https://github.com/iand675/cinch/issues/108) | [CT-040] Generalize tail-transfer-safe frame placement | closed |
| [109](https://github.com/iand675/cinch/issues/109) | [CT-041] Verify and regression-test local beta reduction | open |
| [110](https://github.com/iand675/cinch/issues/110) | [CT-042] Investigate Super-beta inlining | open |
| [111](https://github.com/iand675/cinch/issues/111) | [CT-043] Generalize selective lambda lifting | open |
| [112](https://github.com/iand675/cinch/issues/112) | [CT-044] Investigate late lambda lifting | open |
| [113](https://github.com/iand675/cinch/issues/113) | [CT-045] Investigate lambda dropping | open |
| [114](https://github.com/iand675/cinch/issues/114) | [CT-046] Investigate speculative inlining with rollback | open |
| [115](https://github.com/iand675/cinch/issues/115) | [CT-047] Generalize contextual inlining | open |
| [116](https://github.com/iand675/cinch/issues/116) | [CT-048] Generalize recursive inlining | open |
| [117](https://github.com/iand675/cinch/issues/117) | [CT-049] Generalize factory inlining | open |
| [118](https://github.com/iand675/cinch/issues/118) | [CT-050] Investigate environment-aware cost model | open |
| [119](https://github.com/iand675/cinch/issues/119) | [CT-051] Generalize basic contification | open |
| [120](https://github.com/iand675/cinch/issues/120) | [CT-052] Verify and regression-test multi-target contification | open |
| [121](https://github.com/iand675/cinch/issues/121) | [CT-053] Investigate dominator-based contification | open |
| [122](https://github.com/iand675/cinch/issues/122) | [CT-054] Generalize mutual contification | open |
| [123](https://github.com/iand675/cinch/issues/123) | [CT-055] Investigate return-point specialization | open |
| [124](https://github.com/iand675/cinch/issues/124) | [CT-056] Verify and regression-test join points | open |
| [125](https://github.com/iand675/cinch/issues/125) | [CT-057] Generalize continuation variable elimination | open |
| [126](https://github.com/iand675/cinch/issues/126) | [CT-058] Generalize continuation stack compression | open |
| [127](https://github.com/iand675/cinch/issues/127) | [CT-059] Generalize tail recursion modulo cons | open |
| [129](https://github.com/iand675/cinch/issues/129) | [CT-061] Generalize static argument transformation | open |
| [130](https://github.com/iand675/cinch/issues/130) | [CT-062] Generalize constructor specialization | open |
| [131](https://github.com/iand675/cinch/issues/131) | [CT-063] Generalize closure-shape specialization | closed |
| [132](https://github.com/iand675/cinch/issues/132) | [CT-064] Generalize polyvariant specialization | closed |
| [133](https://github.com/iand675/cinch/issues/133) | [CT-065] Generalize binding-time analysis | open |
| [134](https://github.com/iand675/cinch/issues/134) | [CT-066] Verify and regression-test online partial evaluation | open |
| [135](https://github.com/iand675/cinch/issues/135) | [CT-067] Investigate homeomorphic embedding | closed |
| [136](https://github.com/iand675/cinch/issues/136) | [CT-068] Investigate anti-unification | open |
| [137](https://github.com/iand675/cinch/issues/137) | [CT-069] Generalize driving and folding | open |
| [138](https://github.com/iand675/cinch/issues/138) | [CT-070] Investigate worker equivalence merging | open |
| [139](https://github.com/iand675/cinch/issues/139) | [CT-071] Generalize borrowed invocation | open |
| [140](https://github.com/iand675/cinch/issues/140) | [CT-072] Generalize borrowed capture fields | open |
| [141](https://github.com/iand675/cinch/issues/141) | [CT-073] Generalize capture moves | open |
| [142](https://github.com/iand675/cinch/issues/142) | [CT-074] Investigate destructive invocation | open |
| [143](https://github.com/iand675/cinch/issues/143) | [CT-075] Generalize closure-to-closure reuse | open |
| [144](https://github.com/iand675/cinch/issues/144) | [CT-076] Investigate constructor-to-closure reuse | open |
| [145](https://github.com/iand675/cinch/issues/145) | [CT-077] Investigate closure-to-constructor reuse | open |
| [146](https://github.com/iand675/cinch/issues/146) | [CT-078] Generalize drop specialization | open |
| [147](https://github.com/iand675/cinch/issues/147) | [CT-079] Generalize cross-iteration RC elimination | open |
| [148](https://github.com/iand675/cinch/issues/148) | [CT-080] Generalize thread-local reference counting | open |
| [149](https://github.com/iand675/cinch/issues/149) | [CT-081] Verify and regression-test known-handler specialization | open |
| [150](https://github.com/iand675/cinch/issues/150) | [CT-082] Generalize handler scalar replacement | open |
| [151](https://github.com/iand675/cinch/issues/151) | [CT-083] Generalize selective CPS | open |
| [152](https://github.com/iand675/cinch/issues/152) | [CT-084] Generalize tail resumption elimination | open |
| [153](https://github.com/iand675/cinch/issues/153) | [CT-085] Generalize abortive operations | open |
| [154](https://github.com/iand675/cinch/issues/154) | [CT-086] Investigate handler fusion | open |
| [155](https://github.com/iand675/cinch/issues/155) | [CT-087] Generalize prompt lookup elimination | open |
| [156](https://github.com/iand675/cinch/issues/156) | [CT-088] Investigate delayed continuation capture | open |
| [157](https://github.com/iand675/cinch/issues/157) | [CT-089] Investigate one-shot segment transfer | open |
| [158](https://github.com/iand675/cinch/issues/158) | [CT-090] Investigate multi-shot continuation sharing | open |
| [159](https://github.com/iand675/cinch/issues/159) | [CT-091] Generalize symbolic .cpk summaries | closed |
| [160](https://github.com/iand675/cinch/issues/160) | [CT-092] Investigate lambda splitting | open |
| [162](https://github.com/iand675/cinch/issues/162) | [CT-094] Investigate persistent specialization cache | open |
| [163](https://github.com/iand675/cinch/issues/163) | [CT-095] Investigate representation-polymorphic callback ABI | open |
| [164](https://github.com/iand675/cinch/issues/164) | [CT-096] Investigate inline small closures | open |
| [165](https://github.com/iand675/cinch/issues/165) | [CT-097] Investigate profile-guided indirect promotion | open |
| [166](https://github.com/iand675/cinch/issues/166) | [CT-098] Investigate polymorphic inline caches | open |
| [167](https://github.com/iand675/cinch/issues/167) | [CT-099] Generalize loop-invariant dispatch | closed |
| [168](https://github.com/iand675/cinch/issues/168) | [CT-100] Investigate global representation choice | open |
| [169](https://github.com/iand675/cinch/issues/169) | [CT-101] Investigate subtype-guided deforestation | open |
| [170](https://github.com/iand675/cinch/issues/170) | [CT-102] Investigate producer-consumer constraints | open |
| [171](https://github.com/iand675/cinch/issues/171) | [CT-103] Generalize recursive datatype elimination | open |
| [172](https://github.com/iand675/cinch/issues/172) | [CT-104] Investigate selective deforestation | open |
| [173](https://github.com/iand675/cinch/issues/173) | [CT-105] Investigate multiple-result deforestation | open |
| [174](https://github.com/iand675/cinch/issues/174) | [CT-106] Investigate constructor-use partitioning | open |
| [175](https://github.com/iand675/cinch/issues/175) | [CT-107] Generalize higher-order producer fusion | open |
| [176](https://github.com/iand675/cinch/issues/176) | [CT-108] Generalize codata deforestation | closed |
| [177](https://github.com/iand675/cinch/issues/177) | [CT-109] Generalize compiler-generated deforestation | open |
| [178](https://github.com/iand675/cinch/issues/178) | [CT-110] Investigate effectful deforestation | closed |
| [179](https://github.com/iand675/cinch/issues/179) | [CT-111] Generalize synchronized product | open |
| [180](https://github.com/iand675/cinch/issues/180) | [CT-112] Investigate process network fusion | open |
| [181](https://github.com/iand675/cinch/issues/181) | [CT-113] Investigate multi-consumer fusion | open |
| [182](https://github.com/iand675/cinch/issues/182) | [CT-114] Investigate demand-driven scheduling | open |
| [183](https://github.com/iand675/cinch/issues/183) | [CT-115] Generalize channel elimination | open |
| [184](https://github.com/iand675/cinch/issues/184) | [CT-116] Investigate bounded buffer inference | open |
| [185](https://github.com/iand675/cinch/issues/185) | [CT-117] Investigate network partitioning | open |
| [186](https://github.com/iand675/cinch/issues/186) | [CT-118] Investigate rate-aware fusion | open |
| [187](https://github.com/iand675/cinch/issues/187) | [CT-119] Investigate push or pull selection | open |
| [188](https://github.com/iand675/cinch/issues/188) | [CT-120] Investigate replicate or share | open |
| [189](https://github.com/iand675/cinch/issues/189) | [CT-121] Generalize DFA jump threading | open |
| [190](https://github.com/iand675/cinch/issues/190) | [CT-122] Generalize epsilon transition elimination | open |
| [191](https://github.com/iand675/cinch/issues/191) | [CT-123] Generalize unreachable state removal | open |
| [192](https://github.com/iand675/cinch/issues/192) | [CT-124] Investigate bisimulation minimization | open |
| [193](https://github.com/iand675/cinch/issues/193) | [CT-125] Investigate symbolic transducers | open |
| [194](https://github.com/iand675/cinch/issues/194) | [CT-126] Investigate symbolic reachability | open |
| [195](https://github.com/iand675/cinch/issues/195) | [CT-127] Generalize state register liveness | open |
| [196](https://github.com/iand675/cinch/issues/196) | [CT-128] Investigate cross-state register allocation | open |
| [197](https://github.com/iand675/cinch/issues/197) | [CT-129] Generalize predicate factoring | open |
| [198](https://github.com/iand675/cinch/issues/198) | [CT-130] Generalize state-specific representations | open |
| [199](https://github.com/iand675/cinch/issues/199) | [CT-131] Investigate static basic block versioning | open |
| [200](https://github.com/iand675/cinch/issues/200) | [CT-132] Investigate interprocedural block versioning | open |
| [201](https://github.com/iand675/cinch/issues/201) | [CT-133] Investigate return continuation versioning | open |
| [202](https://github.com/iand675/cinch/issues/202) | [CT-134] Generalize call-site splitting | open |
| [203](https://github.com/iand675/cinch/issues/203) | [CT-135] Generalize correlated value propagation | open |
| [204](https://github.com/iand675/cinch/issues/204) | [CT-136] Investigate loop-header versioning | closed |
| [205](https://github.com/iand675/cinch/issues/205) | [CT-137] Generalize partial inlining | open |
| [206](https://github.com/iand675/cinch/issues/206) | [CT-138] Generalize selective tail duplication | open |
| [207](https://github.com/iand675/cinch/issues/207) | [CT-139] Investigate control-height reduction | open |
| [208](https://github.com/iand675/cinch/issues/208) | [CT-140] Investigate adaptive version merging | open |
| [209](https://github.com/iand675/cinch/issues/209) | [CT-141] Investigate single-capture substitution | open |
| [210](https://github.com/iand675/cinch/issues/210) | [CT-142] Investigate headerless environments | open |
| [211](https://github.com/iand675/cinch/issues/211) | [CT-143] Investigate packed capture pairs | open |
| [212](https://github.com/iand675/cinch/issues/212) | [CT-144] Generalize shared recursive entries | open |
| [213](https://github.com/iand675/cinch/issues/213) | [CT-145] Investigate captured object as environment | open |
| [214](https://github.com/iand675/cinch/issues/214) | [CT-146] Generalize zero-sized environments | open |
| [215](https://github.com/iand675/cinch/issues/215) | [CT-147] Investigate arity pointer tags | open |
| [216](https://github.com/iand675/cinch/issues/216) | [CT-148] Investigate relative code addressing | open |
| [217](https://github.com/iand675/cinch/issues/217) | [CT-149] Investigate representation-specific calling conventions | open |
| [218](https://github.com/iand675/cinch/issues/218) | [CT-150] Generalize unboxed closure alternatives | open |
| [219](https://github.com/iand675/cinch/issues/219) | [CT-151] Investigate stack-top register caching | open |
| [220](https://github.com/iand675/cinch/issues/220) | [CT-152] Investigate multiple resume entries | open |
| [221](https://github.com/iand675/cinch/issues/221) | [CT-153] Investigate superinstructions | open |
| [222](https://github.com/iand675/cinch/issues/222) | [CT-154] Investigate dispatch replication | open |
| [223](https://github.com/iand675/cinch/issues/223) | [CT-155] Investigate direct threading | open |
| [224](https://github.com/iand675/cinch/issues/224) | [CT-156] Investigate frame interference coloring | open |
| [225](https://github.com/iand675/cinch/issues/225) | [CT-157] Generalize suspension-specific layouts | open |
| [226](https://github.com/iand675/cinch/issues/226) | [CT-158] Investigate frame coalescing | open |
| [227](https://github.com/iand675/cinch/issues/227) | [CT-159] Investigate segmented continuation stacks | open |
| [228](https://github.com/iand675/cinch/issues/228) | [CT-160] Investigate depth-sensitive specialization | open |
| [229](https://github.com/iand675/cinch/issues/229) | [CT-161] Generalize tail recursion modulo context | open |
| [230](https://github.com/iand675/cinch/issues/230) | [CT-162] Investigate continuation monoid discovery | open |
| [231](https://github.com/iand675/cinch/issues/231) | [CT-163] Investigate endomorphism specialization | open |
| [232](https://github.com/iand675/cinch/issues/232) | [CT-164] Investigate difference lists | open |
| [233](https://github.com/iand675/cinch/issues/233) | [CT-165] Investigate affine continuation compression | open |
| [234](https://github.com/iand675/cinch/issues/234) | [CT-166] Investigate boolean continuation collapse | open |
| [235](https://github.com/iand675/cinch/issues/235) | [CT-167] Investigate idempotent continuation collapse | open |
| [236](https://github.com/iand675/cinch/issues/236) | [CT-168] Investigate absorbing elements | open |
| [237](https://github.com/iand675/cinch/issues/237) | [CT-169] Investigate refunctionalization | open |
| [238](https://github.com/iand675/cinch/issues/238) | [CT-170] Generalize proof-directed accumulators | open |
| [239](https://github.com/iand675/cinch/issues/239) | [CT-171] Investigate tree traversal fusion | open |
| [240](https://github.com/iand675/cinch/issues/240) | [CT-172] Generalize visitor specialization | closed |
| [241](https://github.com/iand675/cinch/issues/241) | [CT-173] Investigate product of analyses | open |
| [242](https://github.com/iand675/cinch/issues/242) | [CT-174] Investigate map and fold fusion | open |
| [243](https://github.com/iand675/cinch/issues/243) | [CT-175] Investigate attribute scheduling | open |
| [244](https://github.com/iand675/cinch/issues/244) | [CT-176] Generalize unchanged subtree reuse | open |
| [245](https://github.com/iand675/cinch/issues/245) | [CT-177] Investigate sparse subtree skipping | open |
| [246](https://github.com/iand675/cinch/issues/246) | [CT-178] Investigate packed tree traversal | open |
| [247](https://github.com/iand675/cinch/issues/247) | [CT-179] Investigate zipper elimination | open |
| [248](https://github.com/iand675/cinch/issues/248) | [CT-180] Generalize visitor environment elimination | open |
| [249](https://github.com/iand675/cinch/issues/249) | [CT-181] Generalize control-flow linearity | closed |
| [250](https://github.com/iand675/cinch/issues/250) | [CT-182] Generalize capture-set inference | open |
| [251](https://github.com/iand675/cinch/issues/251) | [CT-183] Investigate second-class function inference | open |
| [252](https://github.com/iand675/cinch/issues/252) | [CT-184] Generalize capability passing | open |
| [253](https://github.com/iand675/cinch/issues/253) | [CT-185] Generalize non-suspending effect classification | closed |
| [254](https://github.com/iand675/cinch/issues/254) | [CT-186] Generalize effect-row residualization | open |
| [255](https://github.com/iand675/cinch/issues/255) | [CT-187] Generalize handler state privatization | open |
| [256](https://github.com/iand675/cinch/issues/256) | [CT-188] Investigate effect commutativity | open |
| [257](https://github.com/iand675/cinch/issues/257) | [CT-189] Investigate handler interchange | open |
| [258](https://github.com/iand675/cinch/issues/258) | [CT-190] Generalize capture-free resumption specialization | open |
| [259](https://github.com/iand675/cinch/issues/259) | [CT-191] Investigate binder-aware equality saturation | open |
| [260](https://github.com/iand675/cinch/issues/260) | [CT-192] Investigate sketch-guided equality saturation | open |
| [261](https://github.com/iand675/cinch/issues/261) | [CT-193] Generalize proof-directed worker/wrapper | open |
| [262](https://github.com/iand675/cinch/issues/262) | [CT-194] Generalize relational translation validation | closed |
| [263](https://github.com/iand675/cinch/issues/263) | [CT-195] Investigate stuttering simulation | open |
| [264](https://github.com/iand675/cinch/issues/264) | [CT-196] Investigate automatic amortized resource analysis | open |
| [265](https://github.com/iand675/cinch/issues/265) | [CT-197] Generalize path-sensitive allocation contracts | closed |
| [266](https://github.com/iand675/cinch/issues/266) | [CT-198] Generalize generated-code inspection tests | closed |
| [267](https://github.com/iand675/cinch/issues/267) | [CT-199] Generalize missed optimization diagnostics | closed |
| [268](https://github.com/iand675/cinch/issues/268) | [CT-200] Investigate proof-producing specialization search | open |
| [269](https://github.com/iand675/cinch/issues/269) | [CT-201] Investigate uniform return devirtualization | open |
| [270](https://github.com/iand675/cinch/issues/270) | [CT-202] Investigate virtual constant propagation | open |
| [271](https://github.com/iand675/cinch/issues/271) | [CT-203] Investigate unique boolean return | open |
| [272](https://github.com/iand675/cinch/issues/272) | [CT-204] Investigate LLVM !callees metadata | open |
| [273](https://github.com/iand675/cinch/issues/273) | [CT-205] Investigate LLVM !callback metadata | open |
| [274](https://github.com/iand675/cinch/issues/274) | [CT-206] Generalize argument promotion | open |
| [275](https://github.com/iand675/cinch/issues/275) | [CT-207] Investigate Go-style shape sharing | open |
| [276](https://github.com/iand675/cinch/issues/276) | [CT-208] Investigate polymorphization | open |
| [277](https://github.com/iand675/cinch/issues/277) | [CT-209] Investigate memory profile contexts | open |
| [278](https://github.com/iand675/cinch/issues/278) | [CT-210] Generalize cold outlining | open |
| [279](https://github.com/iand675/cinch/issues/279) | [CT-211] Generalize decision-tree discriminants | open |
| [280](https://github.com/iand675/cinch/issues/280) | [CT-212] Investigate consumer-selected stream bundles | open |
| [281](https://github.com/iand675/cinch/issues/281) | [CT-213] Investigate SIMD chunk execution | open |
| [282](https://github.com/iand675/cinch/issues/282) | [CT-214] Investigate parallel continuation execution | open |
| [283](https://github.com/iand675/cinch/issues/283) | [CT-215] Investigate FP²-style resource guarantees | open |

**Others** (33 issues).

| Issue | Title | State |
| --- | --- | --- |
| [41](https://github.com/iand675/cinch/issues/41) | Generalize accumulator loop lowering to user-defined Semigroups with checked associativity proofs | open |
| [42](https://github.com/iand675/cinch/issues/42) | Eliminate the Rust seed’s remaining overhead for combined effectful folds | open |
| [44](https://github.com/iand675/cinch/issues/44) | Investigate stack-safe lowering for branching structural recursion | open |
| [47](https://github.com/iand675/cinch/issues/47) | Design effect-polymorphic Cinch streams and fuse Machines workloads to handwritten loops | open |
| [48](https://github.com/iand675/cinch/issues/48) | Propagate closure and handler identity across higher-order calls and CPK boundaries | open |
| [49](https://github.com/iand675/cinch/issues/49) | Analyze continuation escape, multiplicity and lifetime across calls | open |
| [50](https://github.com/iand675/cinch/issues/50) | Fuse resumable producers and known consumers into a single loop | open |
| [51](https://github.com/iand675/cinch/issues/51) | Use checked algebraic laws to compress pending handler frames into an accumulator | open |
| [52](https://github.com/iand675/cinch/issues/52) | Store varying continuation payloads in an unboxed stack when replay is unavoidable | open |
| [53](https://github.com/iand675/cinch/issues/53) | Measure residual direct-resumption overhead against handwritten loops | open |
| [54](https://github.com/iand675/cinch/issues/54) | Check handler-loop recognition and ownership transfers against the emitted worker | open |
| [56](https://github.com/iand675/cinch/issues/56) | Fuse Machines Step and Plan pipelines through recursive suspension and EOF | open |
| [57](https://github.com/iand675/cinch/issues/57) | Fuse Tee and Wye with typed demand and asymmetric input exhaustion | open |
| [58](https://github.com/iand675/cinch/issues/58) | Lower Mealy, Moore and their effectful variants to explicit state loops | open |
| [59](https://github.com/iand675/cinch/issues/59) | Fuse Stack lookahead and bidirectional Pipe request/response loops | open |
| [60](https://github.com/iand675/cinch/issues/60) | Fuse grouping, partitioning and buffered or nested Machines pipelines | open |
| [61](https://github.com/iand675/cinch/issues/61) | Fuse fixed and dynamic Machines fanout while preserving branch scheduling | open |
| [62](https://github.com/iand675/cinch/issues/62) | Compose effect-polymorphic Cinch streams with scoped state, environment and recovery | open |
| [65](https://github.com/iand675/cinch/issues/65) | When should I use this? | closed |
| [285](https://github.com/iand675/cinch/issues/285) | nightly-20261218-98e0e5a5f39f-50274554631 (Linux x86-64) exits 1 silently on --help, version, and bare invocation (WSL2) | closed |
| [291](https://github.com/iand675/cinch/issues/291) | Stage 3 allows a linear token to be consumed twice after a failed guard | closed |
| [292](https://github.com/iand675/cinch/issues/292) | An unused function hides a dropped linear field in the Rust seed | closed |
| [293](https://github.com/iand675/cinch/issues/293) | Stage 3 reports a returned nested linear field as unused | closed |
| [300](https://github.com/iand675/cinch/issues/300) | Investigate declarative parameterized grammar checking, FIRST/FOLLOW conflict auditing, and 3-way parser parity | open |
| [303](https://github.com/iand675/cinch/issues/303) | Investigate specification perturbation, boundary witnesses, and machine environment-receptiveness checks | open |
| [307](https://github.com/iand675/cinch/issues/307) | Freeze seed/src/ against new features and cut bootstrap/base-provider over to N-1 Stage 3 | open |
| [310](https://github.com/iand675/cinch/issues/310) | Finish self-hosted LSP parity and decide disposition of seed-only hotpatch, cxx, and jit commands | open |
| [311](https://github.com/iand675/cinch/issues/311) | Archive seed/src/ out of the active tree and lock down cold-bootstrap provenance | open |
| [325](https://github.com/iand675/cinch/issues/325) | Community & Licensing | closed |
| [348](https://github.com/iand675/cinch/issues/348) | Tail-resumptive handler catches its own `ask` instead of forwarding it to the outer handler | closed |
| [384](https://github.com/iand675/cinch/issues/384) | Stage 3: lower `run-mut` as an erased region intrinsic instead of an opaque C FFI call | open |
| [385](https://github.com/iand675/cinch/issues/385) | Stage 3: unbox single-field constructors wrapping Rank-2 polymorphic values | open |
| [386](https://github.com/iand675/cinch/issues/386) | Stage 3: specialize immediate representation-slot projections from Rank-2 poly-bundles | open |
