# Upstream's open pull requests against our patches

Read on 2026-12-25 against upstream main `970e0380b`, on the day its train started again with
these nine. The merges and line counts were run with git alone. The columns "In meaning", "Made
needless" and "What changes for it" are from reading the code; nothing was built.

- a. All nine merge together, within upstream's line limits, and ten of the unsent patches asked about still apply on them.
- b. #383 now carries the maintainer's own split of `core/reduce`: it makes 0081 needless. It
  makes room for 0009, and nearly for 0013.
- c. #371, already merged, makes 0049 needless and half of 0068.
- d. None of the nine makes any other patch of ours unnecessary or wrong.

## Our unsent patches, once the nine land

| Patch | Applies once the nine land | Made needless | What changes for it | Owner |
| --- | --- | --- | --- | --- |
| 0002 | Clean (`trustbase/0002-on-970e`, `f588cdc7b` on devops) | No | That branch is the current form, to be rebased once more on the next base, so not final. Not to be used: `pr/0002` on the GitHub fork (`efb263c92`, a known fault) and `stage3/0002` (old) | trust base |
| 0056 | Clean (`pr/0056-v5`) | No | None for this. Two of its tests are being corrected for reasons of its own | combined |
| 0080 | Clean (`pr/0080`) | No | None. #377 also edits `resolve.cinch`, and the two merge | combined |
| 0076 | Clean (`unbox/0076`, `ef54ebe`: both its seed and Stage 3 patches) | No | None. #388 and #391 share `check_decls.rs`, in other functions. Not compiled yet in this form. Not to be used: the older `pr/0076` | effects |
| 0083 | Clean (`unbox/effects-audit2`, `d55157b`), before or after 0076 | No | None. #372 adds no `prim` for it to refuse. Not compiled yet in this form | effects |
| 0074 | Clean (`pr/0074`) | No | None | byte access |
| 0063 | Clean by itself | No | None for the nine. After our own 0062 it conflicts, in `runtime-ir/alloc`, `runtime-ir/post-pass`, `learn/20` and `tests/ffi.rs`: whichever is second is redone | export routes |
| 0064 | Clean on its 0062 (`main/0064-0`, or `main/0062`) | No | None. It needs 0062 first; by itself it does not apply to main either. Those are the forms on `exports/results`; series main's older 0062 no longer applies | export routes |
| 0082 | Clean (`pr/0082`) | No | None | trust base |
| 0084 | Clean | No | None. #383 edits `infer/expr.cinch` too, in another function | DEFLATE proofs |
| 0049 | Conflicts with main already, not with the nine | **Yes, by #371** | Withdraw, probe pending: its owner first shows on plain Stage 3 that a pair comes back without an allocation. Main's `cpr-term-ctor` reads a tuple of two or three fields as `#tuple`, `cpr-plan` sizes it, and the tail caller folds any product. Left over: a tuple with a 128-bit field, and a leaf behind a `let` or `case` on something that is not a word, which main does not plan | effects |
| 0068 | Conflicts with main already, not with the nine | Half | Redo smaller, once a probe shows on plain Stage 3 that a self-recursive function still allocates its pair. #371 lends the worker's borrowed parameters (`cpr-borrow-mask`), so that half goes. A leaf that calls the function itself still gives no plan on main, so a self-recursive function still allocates its pair: keep the neutral self call and `cpr-tail-call`. The stack-allocated argument part is also not on main; whether it is worth keeping needs a measurement | effects |
| 0081 | Conflicts with #383 | **Yes, by #383** | Drop when #383 lands | trust base |
| 0009, 0013 | Clean (the `stage3/` forms; `pr/0009` and `pr/0013` are older and conflict) | No | #383 leaves `core/reduce.cinch` 29 lines under its limit. 0009 adds 27 and fits; 0013 comes to 4190 of 4180, 10 over, so it moves something out first, and so do the two together. On main today both are over | prover friction |
| 9077 | Not tried here | No | Over the limit with 0013 under it: 4199 of 4180 lines on #383, by its owner's count. Its merge gate, passed on 0081's split, is to be repeated on #383's | prover friction |

0086 and 0087 are the DEFLATE proofs session's to report.

## Theirs

| PR | Head | Updated | By | Title | Shares files with | In meaning | Ours | New test |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| #372 | `1c17325f8` | 2026-12-25 | sjakobi | Fix `list/nub` and add `Category.Filterable` + strategy-dispatched `Data.Distinct` `nub` | 0066, in `repl/runtime.cinch`: other lines | None. Now a larger change: a `Data.Distinct` module and a `Filterable` class. No patch or branch of ours calls `nub` or changes a file of it but 0066's one. It adds no `prim` and no foreign import, so 0063, 0076 and 0083 have nothing new to judge | Keep all | None. It lists new objects in `compiler/pins/current-library-object-roots.json`; its own text says Stage 3's tests wait for the library pin to move |
| #377 | `d7d7caac5` | 2026-12-25 | sjakobi | Stage 3: check or refuse temporal contracts | 0004, in `parse/decl.cinch`: other functions; 0080, in `resolve.cinch`: an import line two lists away and another function | Refuses attributes it does not know. Every attribute our patches add and our ports use is on its list, by a search of the names. Helps 0004, which is over the line limit on main without it. 0080 places the errors of name resolution; #377's own errors are found earlier, in the module being compiled, and need no placing | Keep all; 0004 waits for #377 or splits the file first | It repairs cases in `machine_clauses` that fail on Stage 3 today, so our lists of known base failures get shorter when it lands |
| #388 | `26e888074` | 2026-12-25 | Loufe | Accept `#[diverges]` on foreign declarations in the seed | Withdrawn docs 0001; the seed patches share `check_decls.rs`, none the function | Fixes what our seed log 13 records (`#[diverges]` refused on a foreign import). 0066 and 0083 do not refuse its new test, which reads the clock through a plain foreign import: 0066 judges `cinch.runtime.*` names, 0083 `prim` bodies | Drop docs 0001 for good (already withdrawn) and close seed log 13 when it lands | None |
| #391 | `e06295049` | 2026-12-25 | benswift | Seed: don't free shared values in functions with linear variables (Stage 3 is OK) | 0062 to 0066, 0076, 0083, held 0058 share `check_decls.rs`, none the function | The nearest to ours, and a different fault. #391: the seed's list of linear variables goes stale when inlining renumbers them. 0015: Stage 3 takes a `%1` type alone as proof of a count of one. The title's "Stage 3 is OK" is about its own program; both clauses 0015 removes are still on main at 970e0380b. 0071, 0075 and 0042 touch neither | Keep all, 0015 included | Run #391's new test on Stage 3 with 0015, and 0015's program on the seed with #391 |
| #392 | `117aeb6f8` | 2026-12-25 | Loufe | Preserve linear field obligations on temporary record projections | 0013, in `seed/src/check_terms.rs`: different functions | No shared rule with 0086, 0087, 0056, 0080 or 0015. It looks for binders named `#record-field:`; ours add `#let-witness:` and `#case-scrutinee:`. It turns the linear-field check on for every program not certified free of linear fields, so it reads our compiler patches and ports more strictly | Keep all | One Stage 3 build of our stack with #392, once it lands. 0080 projects from computed records in six places; none of those types has a linear field, by reading |
| #393 | `a469b7937` | 2026-12-25 | iand675 | ci(train): harden integration train and PR builds against hosted macOS runner drops | None | Changes when we are built on macOS, not whether we merge. Runs there: 0071 (#389), 0064, 0080, 0008, 0011 and now #383, for `tools/cinch-tooling`. Linux only: 0086, 0087, 0002, 0056, 0075 (#390), 0076, 0052, 0074, 0078. The list of files the train refuses is unchanged, so `pr.py merge` still reads it right | Keep all | None |

## Ours that are open

| PR | Head | Updated | By | Title | Shares files with | In meaning | Ours | New test |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| #383 | `038b6a057` | 2026-12-25 | pehr-net | Prove every FixedArray index is below the array's length | 0052 near one export list; 0081, 0009, 0013 in `core/reduce.cinch`; 0086 and 0084 in `infer/expr.cinch`, other functions | The maintainer added a commit, `038b6a057`, that moves grind's ground search to `cinch/core/grind/solve`, the split 0081 makes. The line limit is met (4151 of 4180). 0081 and `pr/0057-on-0081` now conflict with it. 0009 fits on it; 0013 is 10 lines over | Drop 0081 when #383 lands; 0013 needs 10 lines moved out | None new |
| #389 | `cda0f3456` | 2026-12-25 | pehr-net | Run a finalized block's reclaimer when the small heap frees it on the fast path | 0064 in `abi.rs`, held 0070 in `release_graph` | None with #383, #390 or 0086. If 0070 is taken up, its batched walk must keep #389's rule that a finalized block leaves the fast path | Keep | A finalized field in 0070's own tests, if it is revived |
| #390 | `4989366ab` | 2026-12-25 | pehr-net | Treat a self call through the checker's argument alias as a self call | 0042 in `borrow.cinch`, another function | None with #383, #389 or 0086. #390 finds `#argument-function` in the compiled term, where 0086 keeps the source name | Keep | None |

## Checking again

Before each post, and when a pull request is opened or moves:

```bash
python3 upstream_conflicts.py --repo ~/src/cinch-fork.git --fetch
```

About 35 seconds. It exits 1 on a conflict, on a pull request that takes a file past its line
limit, and on one whose head is not the one in
`upstream-prs.json`, which it prints as `unread`: read it, then
correct its entry there and its row here. `--only N` and `--ours NNNN` narrow it.
