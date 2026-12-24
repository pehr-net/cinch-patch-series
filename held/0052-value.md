# 0052-value: compare a runtime intrinsic's value refinements at its declaration

A design item held out of 0052, nothing built. 0052 makes a redeclared byte access, `natSub` or
`natToI64` state its library guard exactly. It compares parameters, required guards and result,
but reads a value parameter's own refinement as its carrier, as upstream does for every
intrinsic. So `bytes/set`'s 0 to 255 value range is still unchecked when the symbol is declared
again, and the runtime's test traps a value above 255 (exit 71, "byte-buffer index, range or byte
value out of range"). 0052's test `set_redeclared_with_a_wider_value_is_trapped_at_run_time`
pins that.

Sources: upstream `078988572`; `compiler/cinch/infer/alloc.cinch`
(`register-other-monomorphic-intrinsic`), `compiler/cinch/body-contract.cinch`
(`body-types-equal`), `compiler/cinch/infer/context.cinch` (where a Nat compared with an Int bound
becomes `UIndexPromote`), `packages/stdlib/algebra/arithmetic.cinch` (`InRange`); a diagnostic
Stage 3 build on cincha, 2026-12-24, whose refusal printed both normalized schemes.

## a. Why the exact comparison cannot hold it

The library declares `set: (i < len b) => (b: Bytes) -> (i: Nat) -> InRange 0 255 Nat -> Unit`,
and `type InRange (lo: Int) (hi: Int) a = { x: a | lo <= x && x <= hi }`. The bounds are Int, so
the Nat value is promoted for each comparison. The diagnostic printed, for the import of
`bytes/set` into `cinch/nominal`:

    declared ((b :: Bytes) ->{} ((i :: Nat) ->{} (refine (x :: Nat) with ((0 <= integer-index x) && (integer-index x <= 255)) -> required (i < bytes-length-index b) => Unit)))
    expected ((b :: Bytes) ->{} ((i :: Nat) ->{} (refine (x :: Nat) with ((0 <= x) && (x <= 255)) -> required (i < bytes-length-index b) => Unit)))

The guard matches. The value refinement differs only by the promotion, and `body-types-equal`
compares structure, so they never match. The row cannot name `InRange` instead: the kernel
contract text is parsed in each importing module, and one that does not import
algebra/arithmetic (`cinch/total-rules`, which imports only `get` and `len` from data/bytes)
reports "unknown type InRange".

## b. Routes, none tried

- b1. A row spelling that promotes as `InRange` does, if source can type a bound as Int inside a
  Nat refinement. None was found in the stdlib or compiler; finding one takes a probe.
- b2. Compare value refinements by meaning rather than structure: prove each implies the other
  in the parameter's scope, as `byte-read-result-contract` (`compiler/cinch/core/bytes.cinch`)
  proves bytesGet's result range from facts.
- b3. Normalize `UIndexPromote` of a Nat compared with an integer literal to the plain Nat
  comparison before the structural compare. It touches normalization everywhere, so it is the
  widest.
- b4. Move the range into the guard: `set: (i < len b, v <= 255) => (b: Bytes) -> (i: Nat) ->
  (v: Nat) -> Unit`, which 0052's exact comparison would then hold like any other guard. It
  changes data/bytes' signature, so it is upstream's call.

0052's maintainer question asks how upstream would like value refinements compared; the answer
picks among these.

## c. The seed

The seed's check compares obligations (the `=>` guards) only, so it leaves the value range alone
in the same way, and the two compilers agree.

## d. Where the two compilers differ on `nat/to-i64`

Stage 3 compares `natToI64`'s whole result, `{ x: I64 | x == n }`, exactly. The seed only asks that a redeclaration promise some result (`promised.is_some()`), so a declaration promising a different but true result, for example `{ x: I64 | 0 <= x }`, is accepted by the seed and refused by Stage 3. Nothing unsound follows: the seed accepts no declaration whose result is false, and Stage 3 is the stricter of the two. It matters only when a maintainer asks how far the two compilers agree.
