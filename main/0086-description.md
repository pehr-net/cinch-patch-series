# 0086: a moved let is bound under a hidden name

**State:** written on `c8348fcce`, not built. It changes `compiler/`, so it owes a wide run. The commit
message is the pull request's text.

**Cause.** Friction 118. When a value's type names a variable that a `let` binds inside the value, the
elaborator moves that `let` outward so the type stays in scope. The rules for `let`, for `let` where a
refined type is expected, and for a `do` step bound it there under its source name. Names are looked
up by name, so what followed the value could mean the inner variable.

**Effect.** A wrong value with no error. The checker reads the same variable as the compiled program, so
it also accepts a refined result, a refined argument and an equation (by `bv_decide`) that hold of the
inner variable and are false of the source, and refuses their true counterparts. No compiled value
was seen to break its proved bound, and no load to leave its buffer.

**Change.** The three rules in `infer/expr.cinch` bind the `let` under a hidden name, as binding groups
(`#group-witness:`), call arguments (`#argument-let:`) and applications (`#application-let:`) already do.
The term keeps the source name. The file grows by two lines, to 2,002, under its ceiling of 2,130.

**Edges.** Two cases in `seed/tests/cinch/refinement_call_arguments`: seven functions that must return
their own parameter, two of them controls, with one more in `do`; and a bound that must be refused. At
`dd48b4847` plain Stage 3 fails both, and the seed at `078988572` passes both (cincha, 2026-12-24).

**What changes for a reader.** A goal or a counterexample that names a moved `let` shows the hidden name,
as it does for a binding group today.

**Read before any build** by a reader who had not written it: no build error found, and no other place
where a moved `let`'s name reaches source text.

**Not here.** A `case` on such a value is refused rather than wrong (friction 110, item 0084, which goes
on top of this one).
