# Upstream's open pull requests against our patches

Read on 2026-12-24 (US Central; GitHub's dates are UTC) against upstream main `970e0380b`. The merges and line counts
were run, by `upstream_conflicts.py`. The column "In meaning" is from reading the code; nothing
was built and none of their code was run.

- a. No patch or `pr/` branch of ours that applies to main conflicts with any of the nine, alone or on all of them together.
  Patches written on another item apply to no base by themselves and were compared by file name only.
- b. None of the nine makes one of our live patches unnecessary or wrong.
- c. 0086 shares a file with #383 only, in other functions, and they merge.
- d. #383, ours, is too long for upstream's layout check on main as it stands: 0081 goes first.
- e. All of theirs merge together, and each merges on our stacked candidates.
- f. Two candidates do not stack as they are: 0064 (`learn/20-foreign-code-and-targets.md`) and
  0066 (`compiler/cinch/infer/alloc.cinch`). The conflicts are with our own items, not theirs.

## Theirs

| PR | Head | Updated | By | Title | Shares files with | In meaning | Ours | New test |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| #372 | `44a950bd2` | 2026-12-24 | sjakobi | Fix `nub` and add `ord-nub` and `hash-nub` | None | None. No patch or branch of ours calls `nub` or changes `data/list` or `data/set` | Keep all | None. It lists new objects in `compiler/pins/current-library-object-roots.json`; its own text says Stage 3's tests wait for the library pin to move |
| #377 | `8ef01f365` | 2026-12-24 | sjakobi, draft | WIP: Stage 3: check or refuse temporal contracts | 0004, in `parse/decl.cinch`: different functions | Helps 0004. On main 0004 takes that file to 2055 lines of 2035 allowed; #377 takes 47 out, and both together fit. 0080 reads a declaration's line from its own tokens, and #377 moves a property's tokens after its machine but keeps their positions | Keep all; 0004 waits for #377 or splits the file first | It repairs cases in `machine_clauses` that fail on Stage 3 today, so our lists of known base failures get shorter when it lands |
| #388 | `26e888074` | 2026-12-24 | Loufe | Accept `#[diverges]` on foreign declarations in the seed | Withdrawn docs 0001; the seed patches share `check_decls.rs`, none the function | Fixes what our seed log 13 records (`#[diverges]` refused on a foreign import). 0066 and 0083 do not refuse its new test, which reads the clock through a plain foreign import: 0066 judges `cinch.runtime.*` names, 0083 `prim` bodies | Drop docs 0001 for good (already withdrawn) and close seed log 13 when it lands | None |
| #391 | `e06295049` | 2026-12-25 | benswift | Seed: don't free shared values in functions with linear variables (Stage 3 is OK) | 0062 to 0066, 0076, 0083, held 0058 share `check_decls.rs`, none the function | The nearest to ours, and a different fault. #391: the seed's list of linear variables goes stale when inlining renumbers them. 0015: Stage 3 takes a `%1` type alone as proof of a count of one. The title's "Stage 3 is OK" is about its own program; both clauses 0015 removes are still on main at 970e0380b. 0071, 0075 and 0042 touch neither | Keep all, 0015 included | Run #391's new test on Stage 3 with 0015, and 0015's program on the seed with #391 |
| #392 | `117aeb6f8` | 2026-12-25 | Loufe | Preserve linear field obligations on temporary record projections | 0013, in `seed/src/check_terms.rs`: different functions | No shared rule with 0086, 0087, 0056, 0080 or 0015. It looks for binders named `#record-field:`; ours add `#let-witness:` and `#case-scrutinee:`. It turns the linear-field check on for every program not certified free of linear fields, so it reads our compiler patches and ports more strictly | Keep all | One Stage 3 build of our stack with #392, once it lands. 0080 projects from computed records in six places; none of those types has a linear field, by reading |
| #393 | `bd90c85e5` | 2026-12-25 | iand675 | ci(train): harden integration train and PR builds against hosted macOS runner drops | None | Changes when we are built on macOS, not whether we merge. Runs there: 0071 (#389), 0080, 0081, 0008, 0011 and 0057 on 0081. Linux only: 0086, 0087, 0002, 0056, 0075 (#390), 0076, 0052, 0074, 0078. The list of files the train refuses is unchanged, so `pr.py merge` still reads it right | Keep all | None |

## Ours

| PR | Head | Updated | By | Title | Shares files with | In meaning | Ours | New test |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| #383 | `d0f86679d` | 2026-12-24 | pehr-net, draft | Prove every FixedArray index is below the array's length | 0052 near one export list; 0081, 0009, 0013 in `core/reduce.cinch`; 0086 and 0084 in `infer/expr.cinch`, other functions | Too long on main: `core/reduce.cinch` becomes 4394 lines of 4390 allowed, so upstream's `layout` step refuses the merge. 0081 first gives the room; `pr/0057-on-0081` is that branch | Post 0081 first, then move #383 onto it | None new |
| #389 | `cda0f3456` | 2026-12-25 | pehr-net | Run a finalized block's reclaimer when the small heap frees it on the fast path | 0064 in `abi.rs`, held 0070 in `release_graph` | None with #383, #390 or 0086. If 0070 is taken up, its batched walk must keep #389's rule that a finalized block leaves the fast path | Keep | A finalized field in 0070's own tests, if it is revived |
| #390 | `4989366ab` | 2026-12-25 | pehr-net | Treat a self call through the checker's argument alias as a self call | 0042 in `borrow.cinch`, another function | None with #383, #389 or 0086. #390 finds `#argument-function` in the compiled term, where 0086 keeps the source name | Keep | None |

## Checking again

Before each post, and when a pull request is opened or moves:

```bash
python3 upstream_conflicts.py --repo ~/src/cinch-fork.git --fetch
```

About 35 seconds. It exits 1 on a conflict, on a pull request that takes a file past its line
limit (so it does today, for #383), and on one whose head is not the one in
`upstream-prs.json`, which it prints as `unread`: read it, then
correct its entry there and its row here. `--only N` and `--ours NNNN` narrow it.
