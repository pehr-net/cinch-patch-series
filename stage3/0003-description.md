A precondition may call a function over quantified parameters

A precondition may call a word-valued function, and the call becomes an opaque application that
the solver compares as a term:

```cinch
data Box = { count: I64 }

len: Box -> I64
get: (0 <= i, i < len b) => (b: Box) -> (i: I64) -> I64
```

checks, with the obligation `i < (fn:len b)`. Give the same function a quantifier and Stage 3
refuses the declaration:

```cinch
data Box (s: Region) = { count: I64 }

len: forall {s: Region}. Box s -> I64
get: forall {s: Region}. (0 <= i, i < len b) => (b: Box s) -> (i: I64) -> I64
```

```
type mismatch: expected Int, found I64
ill-sorted proof predicate
```

This reproduces on `078988572`. The signature reader behind the plain case,
`lookup-bv-index-sig`, reads only a plain arrow whose parameters are words or records of words,
so it declines `len`'s quantified type, and the call
falls through to a general index read at the predicate's `Int` sort, where `len`'s `I64` result does
not fit. The seed accepts the declaration. A region-indexed view, the way a buffer is given a
lifetime, cannot then state a bound in terms of its own length.

This change adds `lookup-forall-bv-result`, which reads such a signature past its quantifiers
(`forall {s: Region}.`) and gives the function's arity and the carrier of the word it returns. When
the call has that many arguments, `convert-predicate-index` builds the same `fn:` application the
plain case builds, with each argument read as an index at its own type. The quantifiers do not
appear in the application. A function the predicate binds locally, a bisimulation function, a call
with too few or too many arguments, and an argument that does not read as an index all keep today's
reading (`predicate-call-fallback`). A function that returns no word is not read by the new path.

Nothing in the repository changes behaviour: no declaration in the tree calls a quantified function
in a precondition, since Stage 3 refuses one today.

Tests: `seed/tests/cinch/quantified_precondition_calls/`, two cases: the quantified declaration
above and the plain one before it, both checking on the seed and on Stage 3. On plain `078988572`
the quantified one checks on the seed and is refused on Stage 3; the plain one checks on both.

Checked on `078988572`: `tooling/bootstrap.sh --seed-stage3 auto check` as AGENTS.md gives it, with
plain `078988572`'s Stage 3 named as the seed in place of `auto` (its stages, fixed point, smokes and
interface self-check), and the two cases on the seed and on Stage 3, all passing.

Questions for review:

- The application's head names the function alone, so `len b` reads the same term whatever region
  `b` lives in. That matches erasure, since a region-polymorphic function computes the same word at
  every region. Would you rather the head carried the instantiation?
- A partial application, or a call whose arguments do not read as indices, keeps today's reading
  and so is still refused. Is there a case of that shape you want covered?
