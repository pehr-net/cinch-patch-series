# 0052: held, and the issue to ask first (draft, not sent)

The change is held. It refuses a module's own declaration of a byte access or of `nat/sub` or
`nat/to-i64` without the library's guard, and upstream's test fixtures declare the byte accesses that
way. No sound rule keeps them compiling unchanged. In `bootstrap_codegen_parity/parity.cinch`:

```cinch
foreign import ccall "cinch.runtime.bytesLoadU128At" bytes-load-u128-at: Bytes -> I64 -> U128

xml-scan16 bs i =
  let chunk = bytes-load-u128-at bs i in
```

Neither the import nor `xml-scan16` bounds `i`. A rule at the declaration refuses the import; one
that accepts the import and asks each call for the bound refuses `xml-scan16`. Accepting both is
today's behaviour. The same import with no guard is in `bootstrap_byte_observations`,
`bootstrap_runtime_ir`, `primitive_length_identity`, `source_byte_proof_epochs` and eight fixtures
under `cinch_stage4`.

A failed test in the runtime still stops the program, so what is at stake is the promise that a
program that checks never reaches that trap, not memory safety.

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
for one, so this may be intended as the raw form. If it is not, I have a change that gives the other
twenty symbols the rule `bytes/copy-range` has, on both compilers; those fixtures would then need
their bounds stated.
