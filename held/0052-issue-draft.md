# 0052: held, and the issue to ask first (draft, not sent)

The change is held. It refuses a module's own declaration of a byte access or of `nat/sub` or
`nat/to-i64` without the library's guard, and upstream's test fixtures declare the byte accesses that
way. No rule that takes each signature as the whole contract keeps them compiling unchanged. In
`bootstrap_codegen_parity/parity.cinch`:

```cinch
foreign import ccall "cinch.runtime.bytesLoadU128At" bytes-load-u128-at: Bytes -> I64 -> U128

xml-scan16 bs i =
  let chunk = bytes-load-u128-at bs i in
```

Neither the import nor `xml-scan16` bounds `i`. A rule at the declaration refuses the import; one
that accepts the import and asks each call for the bound refuses `xml-scan16`. Accepting both is
today's behaviour. (Inferring the missing bound for `xml-scan16` and proving it at its one call would
accept this file, but would put a precondition on callers that the signature does not show, so it is
not proposed.) The same import with no guard is in `bootstrap_byte_observations`,
`bootstrap_runtime_ir`, `primitive_length_identity`, `source_byte_proof_epochs` and eight fixtures
under `cinch_stage4`.

### What the suites showed

Run on cincha, 2026-12-24, 0052 on `dd48b4847`, the same on both compilers unless said:

- a. `bootstrap_codegen_parity` fails by 0052's own refusal, three times, on `parity.cinch`'s imports.
  Plain `dd48b4847`'s run of this suite was cut off, so we have no plain result to set beside it.
- b. `primitive_length_identity`, `same_spelled_ordinary_reader_cannot_supply_immutable_facts`: plain
  `dd48b4847` passes it on the seed. The program is still refused, but by 0052's message, and the test
  asks for a message with "obligation" or "NonZero".
- c. No evidence either way from `bootstrap_runtime_ir`, `native_core_loop` and
  `source_byte_proof_epochs`: every test that fails with 0052 fails on plain `dd48b4847` too, on the
  seed, for reasons of their own.
- d. No evidence from `bootstrap_byte_observations` either: it stops at an unknown name in
  the compiler's test program before it reaches its fixture.

The item's own nine cases pass on both compilers. Five of them fail on plain `dd48b4847` on both, and
four pass there for the reasons they state.

So two suites are seen to break. For the others, that their fixtures declare the accesses unguarded
is from reading only. The kit's plain Stage 3 results were not ready.

A failed test in the runtime still stops the program, so what is at stake is the promise that a
program that checks never reaches that trap, not memory safety. For the byte accesses the reviewer
read this in the code: both compilers test the index against the length inline, with no flag that
skips the test (`bytes_access_word` in seed/src/codegen.rs, `bytes-access-worker-ex` in
compiler/cinch/runtime-ir/array.cinch).

## If upstream wants the change: what the review found first

- a. The seed asks only that a `natToI64` declaration promise a true result (`promised.is_some()`),
  so `{ x: I64 | x <= n }` checks there and Stage 3 refuses it. Compare the predicate in the seed,
  and test that case. The description must not say both compilers accept the same declarations.
- b. The library guards other words this change leaves out: `natToU128`, `intToNat`, `intToI64`,
  `intToI128`, `processArg`, and the four divisions through `NonZero`. The seed erases those guards
  the same way. On Stage 3, by reading: of the last three branches of
  `register-other-monomorphic-intrinsic`, only the exact one compares guards.
  `checked-runtime-builtin-scheme` skips a `=>` guard (`runtime-telescope`), and the last branch
  erases it. Which branch each word takes, and what it does at run time, is not tested. Include
  them, or say why not.
- c. `bytesGet` has its own comparison on Stage 3 and no test: add one refused without its guard and
  one accepted with it.
- d. The description and the Stage 3 commit message both say only `data/bytes` and `data/nat`
  declare these symbols. Correct both.

## Issue text

Title: Should a module be able to declare a byte intrinsic without its bound?

`data/bytes` declares each access with the bound its runtime word relies on, so a program compiles
only where the bound is proved. A module can declare the same symbol itself without the bound:

```cinch
foreign import ccall "cinch.runtime.bytesLoadLe32At" raw-load-le32-at: Bytes -> I64 -> U32

main: Int
main = let b = new 16 in
  if eq-i64 (u32-to-i64 (raw-load-le32-at b 1048576)) 7 then 3 else 0
```

On `dd48b4847` this checks on the seed and on Stage 3, and at run time it stops with "compiler bug:
byte-buffer index, range or byte value out of range" (exit 71). `nat/sub` and `nat/to-i64` behave the
same way. `bytes/copy-range` and `nat/from-i64` do not: `exact-runtime-intrinsic` makes a
declaration of those match the library's guard.

Several test fixtures declare the accesses with no bound, `bootstrap_codegen_parity/parity.cinch`
for one, so this may be intended as the raw form. If it is not, I have a change that gives twenty
symbols the rule `bytes/copy-range` has, on both compilers: the byte accesses, `natSub` and
`natToI64`. With it, `bootstrap_codegen_parity` fails on both compilers, because `parity.cinch`'s
imports are refused, and `primitive_length_identity`'s
`same_spelled_ordinary_reader_cannot_supply_immutable_facts` still sees its program refused, but with a
different message from the one it asks for. Those fixtures would need their bounds stated. The change
does not cover the other words the library guards (`natToU128`, `intToNat`, `intToI64`, `intToI128`,
`processArg`, and the divisions through `NonZero`), and on `natToI64` the seed still accepts a weaker true result, such as
`{ x: I64 | x <= n }`, that Stage 3 refuses.

If the raw form is intended, a module's interface could say so: an unguarded declaration of a guarded
symbol could add an entry to `assumptions.declared`, as `#[trust-contract]` does for a foreign
import. The fixtures would compile unchanged, and a reader could see what a checked program rests on.
