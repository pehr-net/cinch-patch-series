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
`nat/sub` and `nat/to-i64` then behave the same way at run time ("natural subtraction below zero", "value does
not fit in i64"). On Stage 3, `nat/from-i64` and `bytes/copy-range` already require their exact
guard, and the other guarded runtime words cannot be declared outside the library, so this change
follows the rule those two already use.

Registration now compares a declaration of any of these twenty symbols (the eighteen byte
accesses, `natSub`, `natToI64`) with the precondition the library declares, and refuses one that
differs, naming the symbol and the precondition it must state. A declaration that states it
checks as before, and its calls need the precondition proved. The kernel contracts in
`builtin.cinch` keep the shapes other code reads; the preconditions sit in a table beside the
check in `register-intrinsic`. `kernel-canonical-type` also resolves `len-i64`, as it already
resolves `len`.

The seed gets the same rule, so both compilers accept and refuse the same declarations. It compares
the declaration's obligations, which the seed already reads positionally (argument names do not
matter), with the precondition for its symbol, and refuses one that differs with Stage 3's message.
Its table, `guarded_runtime_contract` in `check_decls.rs`, mirrors Stage 3's twenty symbols and
preconditions and says so. Only `data/bytes` and `data/nat` declare these symbols, so nothing in the
repository changes behaviour.

Tests: `seed/tests/cinch/guarded_intrinsic_declarations/`, six cases: the access with no bound,
with a weaker bound (no `0 <= i`), `nat/sub` without `b <= a` and `nat/to-i64` without its range
are refused; the access and `nat/sub` with their exact precondition check and run. Each holds on
the seed and on Stage 3.

Checked on `078988572`: `tooling/bootstrap.sh --seed-stage3 check` (its stages, fixed point, smokes
and interface self-check), and the six cases on the seed and on Stage 3, all passing.

Questions for review: the twenty preconditions are now stated twice, once per compiler, beside
each check. Would you rather derive both from one source, or keep them in the kernel contracts in
`builtin.cinch` (and the seed's `prim_scheme`) themselves? The tables sit beside the checks only to
leave the shapes other code reads unchanged.
