Stage 3: lambda-set specialization raises the checker's alias of a partial call

**Where the problem comes from.** When an argument of a call checks to a `let` that keeps
witnesses, such as a bounds-checked load, the checker
(`apply-ordinary-scoped-argument`, `infer/record.cinch`) binds the function part of the call
first, as `#argument-function`, and applies it inside the lets. A dependent view that cannot
name its callee directly does the same as `#dependent-function` (`materialize-dependent-view`,
`infer/singleton.cinch`). Runtime lowering fuses such an alias back into one saturated call
(`fuse-scoped-call`, `runtime-ir/alloc.cinch`), but lambda-set specialization runs first, and its
prefix fusion (`fuse-prefix`, `lambda-set/prefix.cinch`) took only an imported partial
(role `external`) applied at the head of the call after it. Every other application was
devirtualized into a direct call that reads the captured arguments back out of the alias's
closure (`#closure-env`). So the closure was still allocated, and runtime lowering could no
longer fuse it.

A self tail call whose argument nests a load meets both limits:

    direct b j acc fuel = ... direct b (wrapping-add-i64 j 4)
      (wrapping-add-i64 acc (u32-to-i64 (bytes/load-le32-at b j))) (fuel - 1)

The checker binds `direct b (wrapping-add-i64 j 4)`, a function of this program, and
`wrapping-add-i64 acc`, applied inside an argument of that call. Each pass allocated the first
prefix and built and applied a closure for the second (`alloc.ctor`, `__apply`, the `.app`
wrapper of `wrapping-add-i64`).

The patch lets prefix fusion raise a partial call of a function of this program when the
checker bound it (`#argument-function`, `#dependent-function`), and find its one application
inside a strict argument of a call (`saturate-argument`) or under an evidence wrapper
(`CRequire`, `CProved`, `CRefine`, `CDischarge`, `CForget`, `CCast`). The other limits stay: the
alias is used exactly once, never under an alternative, lambda or handler, and the prefix
arguments are still evaluated where the alias was bound.

**How far it reaches.** Any loop that writes a bounds-checked access inside a call's argument,
the natural spelling, rather than binding it with `let` first. On `078988572`, callgrind,
`--opt 2`, cincha, 2026-12-24, over 1,048,576 passes:

| program | before | after |
| --- | --- | --- |
| `tests/friction/41/direct.cinch` (the load nested in the tail call) | 678,767,322 (56.6 M in `.app`) | 63,252,485 |
| `tests/friction/41/let_bound.cinch` (the load bound first) | 63,252,506 | 63,252,506 |

On the earlier pin (`e5cec2255`, the series' Stage 3, `--opt 2` with ThinLTO) eight spellings
of the loop were measured. Each nested form, whether the load comes first or last in the
argument, under `I64` or `Nat` fuel, or the call goes to another function, went from 405 M to
905 M instructions to 8.7 M to 24.5 M. That is the cost of the let-bound form. No closure,
allocation or `.app` call remains in any of them. Loops already written in the let-bound form
compile to the same module IR as before.

**The search for similar cases.** Two binders make such aliases, and the patch takes both. A
partial call that some other construct binds, a local function a program writes itself, is
not raised: there the program asked for a closure. One related case stays open, a proved self
call bound as `#dependent-function` whose prefix is the function itself. Cinch Patch Series
0061 (`fold_loops/a_proved_self_call_is_a_loop.cinch`) shows it, and it is a separate change at
the checker: that test exits 73 (stack exhausted) on `078988572` with and without 0041.

**Tests that show the problem.** `tests/friction/41/direct.cinch` against `let_bound.cinch`,
the counts above.

**Tests that mark the edge.** `seed/tests/cinch/partial_prefix/a_partial_call_nested_in_a_tail_call_argument.cinch`
(`run 0`): the nested loop and the let-bound loop give the same sum, 19800, over a buffer the
program fills. It exits 0 at `--opt 0` and `--opt 2`. The limits that stay (one use, no
alternative, lambda or handler) are those `fuse-prefix` already had, and the existing
`partial_prefix` cases cover them.

**Gates.** `python3 pr.py check 0041` on `078988572` (cincha, 2026-12-24): bootstrap-check (the
Stage 3 fixed point), corpus-seed and corpus-stage3 pass. With 0042 and the series on the
earlier pin, Stage 3 built itself through stage 3 and cinch-arrow's gold files passed, 91 of 91.

Part of #89.
