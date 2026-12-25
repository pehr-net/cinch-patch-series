# 0084: a call is matched in the scope of its computed argument

**State:** written on `c8348fcce`, not built. It changes `compiler/`, so it owes a wide run. The commit
message is the pull request's text.

**Cause.** Friction 110. A computed argument is bound by a hidden `let`, and the call's type names it.
`let`, `do` steps and binding groups move that `let` outward before they use the value; the three
`case` rules in `infer/expr.cinch` did not.

**Change.** The three rules had one body between them. It becomes `check-case-value`, which first
enters such a `let` as `bind-do-value` does. `infer/expr.cinch` grows by two lines, to 2,002, under its
ceiling of 2,130.

**Edges.** One case in `seed/tests/cinch/refinement_call_arguments` matches a computed argument where
a type is inferred, where it is expected, and where it is expected refined: one for each rule. The
seed at `078988572` accepts friction 110's three programs; the new case has not been run.

**What the build has to show.** The new case passes on both compilers. The three programs in
tests/friction/110 run. `infer-raw` now makes its result type before it looks at the scrutinee's,
which should change no result.

**Not here.** Two other refusals met with it, each with another cause: a function called on its own
result (friction 116), and a proof applied to a computed argument (friction 117).

**Value.** A correct program is refused with no line of its own to look at.
