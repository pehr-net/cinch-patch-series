A wrapping I64 step reads as exact where the facts keep it in range

`bytes/load-le32-at` states its precondition in `I64` terms, `i + 4 <= len-i64 b`, and the guard a
reader writes first is refused by both compilers:

```cinch
if 0 <= i && i <= wrapping-sub-i64 n 4 then load-le32-at b i else ...
```

Branch facts read `+` and `-` on `I64`, which have no `Add` instance to compile with, but not the
`wrapping-` steps that do compile, so the guard says nothing about `n - 4`. The standard library
goes through `Nat` instead (`nat/from-i64 i <= n - 4`), which costs a conversion and a `Nat` compare
on every load. In a loop of `load-le32-at` reads, moving the bound from `Nat` to `I64` took 24% fewer
instructions (2.21G to 1.68G).

With this change `wrapping-add-i64 a k` and `wrapping-sub-i64 a k`, for an integer literal `k`, read
as `a + k` and `a - k` where the facts in force prove that value lies between -2^63 and 2^63 - 1.
There the machine step and the exact one agree. Elsewhere the call is read as today. Only the base
library's two functions are read, by their identity, so a module's own function of the same name is
not trusted. A bound held in a `let` is not read through.

- Stage 3: `wrapping-step` in `core/contract-ops` recognises the call, and `wrapping-step-reading`
  in `core/reduce` proves its range through the prover and hypotheses already in use there.
- Seed: a comparison's operands are read the same way. The range is asked of the operand
  (`a <= 2^63 - 1 - k`), because the difference reader gives a machine-sorted sum its carrier's
  range, which would make a condition on the sum hold for every value.

Tests: `seed/tests/cinch/wrapping_step_bounds/`, seven cases. Accepted: the guard above, with and
without `4 <= n`, and `wrapping-add-i64 i 4 <= n` under a bound on `i`. Refused: that sum with no
bound on `i`, since it can wrap; a step one too small; a step that wraps; and no `0 <= i`.
