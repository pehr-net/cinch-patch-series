# 0084: a call is matched in the scope of its computed argument

**State:** written on `c8348fcce`, not built. It changes `compiler/`, so it owes a wide run. The commit
message is the pull request's text.

**Cause.** Friction 110. A computed argument is bound by a hidden `let`, and the call's type names it.
`let`, `do` steps and binding groups move that `let` outward before they use the value; the three
`case` rules in `infer/expr.cinch` did not.

**Change.** The three rules had one body between them. It becomes `check-case-value`, which first
enters such a `let` as `bind-do-value` does. It binds the `let` under a hidden name, as
`apply-monotype-argument` does, since a scrutinee may hold a `let` the program wrote, whose name must
not reach the alternatives. `infer/expr.cinch` grows by three lines, to 2,003, under its ceiling of
2,130. The lint baseline gains the new function's parameter count, as its neighbours have.

**Edges.** Two cases in `seed/tests/cinch/refinement_call_arguments`. The first matches a computed argument where
a type is inferred, where it is expected, and where it is expected refined: one for each rule. The
seed at `078988572` accepts friction 110's three programs. The second has a
scrutinee that binds a name the alternatives also use for the parameter. Neither case has been run.

**What the build has to show.** Both new cases pass on both compilers. The three programs in
tests/friction/110 run. `infer-raw` now makes its result type before it looks at the scrutinee's,
which should change no result.

**Read twice before any build**, by readers who had not written it. The first found no build error, and
the captured name above, now repaired. The second read the repair for a program it would make compute
a wrong value, or accept wrongly, and found none. Left open by reading: whether both compilers prove
`r <= 100` in the first case's last function, and whether a value the `let` owns is released later than
before.

**Still refused**, not accepted wrongly: alternatives whose inferred result type names the `let`'s
variable (`Some r -> Some r` where no type is expected), and a `case` whose scrutinee is itself such a
`case`. The two tests do not cover nested `let`s, literal alternatives or writes in the scrutinee.

**Not here.** Two other refusals met with it, each with another cause: a function called on its own
result (friction 116), and a proof applied to a computed argument (friction 117).

**Value.** A correct program is refused with no line of its own to look at.
