A branch on a call's word result is evidence for a precondition

```cinch
data Box = { count: I64 }

len: Box -> I64
len b = b.count

get: (0 <= i, i < len b) => (b: Box) -> (i: I64) -> I64
get b i = i

f: Box -> I64
f b = if 2 < len b then get b 2 else 0
```

Stage 3 refuses `f`, "function precondition is not established", though the branch states the
bound. The seed accepts it. The precondition holds `len b` as an opaque application, `fn:len b`; the
branch's reading of the same call has a case only for a refined result type, so the comparison gives
no fact. A precondition over a call can then be stated and never met by a guard.

This change adds `call-reading`: where a call has no refinement to read, it becomes the same `fn:`
application the predicate builds, read by the same function. It asks for a pure call of a defined
global value whose result is a machine word or an integer, and each argument must read as an index at
its own type. `global-call`, which recognises the call, is in `core/contract-ops`.

The reading is the call's identity and never its body, so it says nothing about what `len` computes:
two calls agree only when the function and its arguments do. No strictness check is needed, since
the branch runs only after the call returned. Type arguments at the use, such as a region, do not
enter the application, as they do not in the predicate.

A precondition that calls a function quantified over a region cannot be declared today; that is a
change of its own, and this one does not need it.

Tests: `seed/tests/cinch/guarded_call_facts/`, six cases. Accepted: `if 2 < len b` before `get b 2`,
and both bounds before `get b i`. Refused: no guard, a smaller index, a guard on another box, and the
call in the else branch.
