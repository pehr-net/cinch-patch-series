Stage 3: treat a self call through the checker's argument alias as a self call

**Where the problem comes from.** When an argument of a call opens witness lets (a
bounds-checked load, `fuel - 1` on a `Nat`), the checker binds the function part of the call
as `#argument-function` and applies that local inside the lets. A later argument with lets of
its own binds the applied local again, giving a chain. Runtime lowering fuses each alias back
into one call (`fuse-scoped-arity`, also used by `plan-tail-groups`), so a definition calling
itself this way in tail position becomes a `self.loop` over its parameter slots.

Borrow inference (`compiler/cinch/borrow.cinch`) never saw that call as a self call:
`is-self-call` wants the definition's own name at the head of a saturated application. So the
rule "a borrowed parameter given a fresh value in a self loop becomes owned" never ran. In the
loop's borrowed worker (`#b`) the fresh value goes into a borrowed slot. Depending on the
shape, nothing drops it (a leak) or the loop drops it before the next pass reads it (a
use-after-free, seen as exit 71 "null or wrong-kind word" or exit 139).

The patch adds `is-aliased-self-call` and `alias-tail-application`. At an
`#argument-function` let whose right-hand side is a partial call of the definition itself, it
follows the let's body through lets, evidence wrappers and chained aliases to the application
in tail position, joins the bound prefix to its arguments, and runs the existing
`check-self-tail-args`. About 50 lines, borrow.cinch only. `#dependent-function` is left out:
no case here reaches it.

**How far it reaches.** Any self loop called through a borrowed worker (in practice, called
from another module, where the definition is a singleton tail group) whose self call has an
argument with witness lets and passes a fresh value for a parameter that is otherwise only
read. Inflate's `run-codes` in cinch-compression is the found case.

Measured on `078988572`, cincha, 2026-12-24, `CINCH_LEAK_CHECK=1`, `--opt 2`:

| program | before | after |
| --- | --- | --- |
| deflate/leak.cinch hint-1m (20 streams, output growing 3 times each) | 120 leaked | 0 |
| deflate/leak.cinch hint-4m | 40 leaked | 0 |
| the run-codes loop alone in another module (v10) | 240 leaked | 0 |
| the corpus case below | exit 139 | exit 0, 0 leaked |
| its `grow-bound` loop alone (only `fuel - 1` aliased) | 200 leaked | 0 |
| its `grow-last` loop alone (chained alias) | 200 leaked | 0 |
| its `grow-loop` loop alone | exit 71 | 0 |

**The search for similar cases, and the edge.** Four diagnostic builds isolated the cause:

| build | hint-1m / hint-4m / v10 |
| --- | --- |
| self-tail check outside tail position too | 120 / 40 / 240 |
| `in-tail` passed through unknown nodes | 120 / 40 / not run |
| `is-self-call` also taking a `CQualifiedUse` | 120 / 40 / 240 |
| a self alias makes every parameter owned | 0 / 0 / 0 |

A first form without chains fixed hint-1m and `grow-bound` but not `grow-last` or `grow-loop`.
A form with chains and both binders fixed all of them, and so did chains with
`#argument-function` alone, the form kept. Nothing over-corrects: under the patch, the
callgrind counts of four borrowed loops whose self calls are aliased but whose parameters pass
on unchanged match plain to within 50 instructions (678.77 M, 63.25 M, 101.00 M, 436.36 M).
0041's `nested#b` worker IR is also unchanged. #358 and 0041+0042 leave the leak as it was.

**Tests that show the problem.** `seed/tests/cinch/borrow_inference/a_record_rebuilt_in_an_aliased_self_call_is_owned.cinch`
(`run 0`, modules `fixture/regrow.cinch`). The corpus runs it under `CINCH_LEAK_CHECK` and
`CINCH_RC_DEBUG`. It exits 139 on `078988572` and 0 with the patch, at opt 0 and opt 2.

**Tests that mark the edge.** The same case's `walk`, which passes its record on unchanged and
is called first, while the caller still holds the record.

**Gates.** `python3 pr.py check 0075` on `078988572` (cincha, lane rcfix): see the series log.
