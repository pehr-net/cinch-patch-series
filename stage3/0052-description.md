Check a redeclared byte or Nat intrinsic against the precondition the library gives it

`data/bytes` declares each byte access with the bound its runtime word relies on, for example

```cinch
foreign import ccall "cinch.runtime.bytesLoadLe32At" load-le32-at:
  (0 <= i, i + 4 <= len-i64 b) => (b: Bytes) -> (i: I64) -> U32
```

so a program compiles only where each read's bound is proved, and the runtime's own range test
is a backstop that a well-typed program never reaches: when it fails, the runtime stops with
"compiler bug: byte-buffer index, range or byte value out of range" (exit 71). That design works
for every call through `data/bytes`. A module can also declare the same symbol itself, and
Stage 3 checks that declaration against the intrinsic's kernel shape with its guards erased, so
this compiles and runs into the backstop:

```cinch
foreign import ccall "cinch.runtime.bytesLoadLe32At" raw-load-le32-at: Bytes -> I64 -> U32

main: Int
main = let b = new 16 in
  if eq-i64 (u32-to-i64 (raw-load-le32-at b 1048576)) 7 then 3 else 0
```

This reproduces on `078988572`, on Stage 3 and on the seed alike: the declaration above, one with a
weaker bound (no `0 <= i`), and redeclarations of `nat/sub` without `b <= a` and `nat/to-i64`
without its range are all accepted, and on Stage 3 they build, exit 0. The seed compares an
intrinsic's declaration by its shape with parameter refinements erased, as Stage 3 does.
`nat/sub` and `nat/to-i64` then behave the same way at run time ("natural subtraction below zero",
"value does not fit in i64").

Stage 3 already closes this for `bytes/copy-range` and `nat/from-i64`: their kernel contract states
the guard, and `exact-runtime-intrinsic` makes a declaration match that contract whole. This change
puts the other twenty on the same footing. Their rows in `fast-bytes-intrinsic` and
`numeric-intrinsic-contract` state the guard `data/bytes` and `data/nat` declare, and
`exact-runtime-intrinsic` names them: every fast byte operation but `lenI64`, which has no guard, plus
`natSub` and `natToI64`. A declaration without the guard, or with a weaker one, is refused with the
existing message, "runtime intrinsic requires its complete canonical guard and result contract".
The comparison reads both schemes normalized and compares parameters, guards and result exactly.
The guards must be written as `data/bytes` and `data/nat` write them, in the same order.
`bytesGet` keeps its byte-read check, which accepts any result refinement the kernel bounds prove,
and also compares its parameters and guard. `kernel-canonical-type`
resolves `len-i64`, as it already resolves `len`, and the contract may observe either. The backends
read a fast byte operation's name, not its scheme, so code generation does not change.

The seed gets the same rule, so both compilers accept and refuse the same declarations. It compares
the declaration's obligations, which it already reads by argument position (argument names do not
matter), with the precondition for its symbol, and refuses one that differs with Stage 3's message;
it also refuses a `natToI64` that drops the result relation `data/nat` gives it, as Stage 3's result
comparison does.
Its table, `guarded_runtime_contract` in `check_decls.rs`, mirrors the guards in Stage 3's rows and
says so. Only `data/bytes` and `data/nat` declare these symbols, and they already state these guards,
so nothing in the repository changes behaviour.

One range is left as it is today: `bytes/set`'s 0 to 255 value. A value parameter's own refinement
is read as its carrier, as it already is for every intrinsic but `bytes/copy-range` and
`nat/from-i64`, which this change brings into line; their rows refine no parameter, so nothing they
accepted changes. So a redeclaration without the range
still compiles, and the runtime's test traps a value above 255. The library writes the value as
`InRange 0 255 Nat`, whose bounds are Int. It normalizes to a promoted refinement
(`0 <= integer-index x`) that a Nat row cannot equal, and a module that imports `bytes/set` may not
have `algebra/arithmetic` in scope to name `InRange` in the row. The seed leaves it alone in the
same way.

Tests: `seed/tests/cinch/guarded_intrinsic_declarations/`, nine cases. The access with no bound, with
a weaker bound (no `0 <= i`), `nat/sub` without `b <= a`, `nat/to-i64` without its range and
`nat/to-i64` without its result relation are refused; the access and `nat/sub` with their exact
precondition run to exit 0, and so does `nat/sub` with its parameters renamed; and `bytes/set`
declared without its value range compiles and its stored 300 exits 71 at run time, which pins the
range left above. Each holds on the seed and on Stage 3.

Checked on `078988572`: `tooling/bootstrap.sh --seed-stage3 auto check` as AGENTS.md gives it, with
plain `078988572`'s Stage 3 named as the seed in place of `auto` (its stages, fixed point, smokes and
interface self-check), and the nine cases on the seed and on Stage 3, all passing.

Questions for review:

- How would you like a value parameter's refinement compared at a declaration? Matching
  `InRange 0 255 Nat` structurally fails on the Int promotion; proving each refinement implies the
  other, as `byte-read-result-contract` does for `bytesGet`'s result, would hold it. This change
  leaves it out.
- The seed states these twenty guards a second time, in its own table. For `natSub` and
  `natToI64`, a precondition column in `runtime_builtins!` (`seed/runtime/abi_source_manifest.rs`),
  which both compilers read, could hold them once, though `natFromI64` takes its guard from its
  contract row today. Would you rather have that column?
