Keep a module's library roots to its own definitions

Stage 3 refuses to build this program, which the seed builds and runs to exit 7:

```cinch
-- fixture/sub.cinch
import data/core
import data/machine
export sub-of
sub-of: I64 -> I64 -> I64
sub-of a b = wrapping-sub-i64 a b

-- fixture/seven.cinch
import data/core
import data/machine
import fixture/sub
export seven
proof same: (a: I64) -> wrapping-sub-i64 (sub-of a 3) 0 == sub-of a 3
same a = by bv_decide
seven: Int
seven = 7

-- Main.cinch
import fixture/seven
main: Int
main = seven
```

Through `tooling/run-stage-targets.sh --stage 3` at `078988572`, the build stops at the
object pass with "bootstrap.object: source and provider symbols collide".

`fixture/seven`'s proof names `sub-of`, so after checking `fixture/seven` holds that body.
`library-default-definitions` (compiler/cinch/runtime-ir.cinch) takes a definition as a root
when its module has no export context, and `fixture/sub` has none in `fixture/seven`'s
compile, so `fixture/seven` publishes `sub-of` as one of its own units. `fixture/sub`'s object
already provides it, and the object pass refuses the duplicate. The proof does not have to
unfold `sub-of` (`x - 0 == x` needs nothing of it); naming it is enough. A proof over a
primitive alone, or a runtime call of `sub-of`, already builds.

design/interface-checking.md keeps such a body logical: "A retained logical unit is erased
after proof checking and supplies neither runtime templates nor runtime call summaries".

This branch changes one line: a module with no export context passes the filter only when
the contexts are empty. When they name this compile's modules, a definition of any other
module is not a root, and its own module's object provides it. With no contexts nothing
changes. There is no seed change.

The test is that program, as a corpus case in `seed/tests/cinch/staged_proof_imports`
(`-- expect: run 7`, with the two fixture modules beside it).

Checked on this branch, on x86-64 Linux: `tooling/bootstrap.sh check -j 3` passes, and the
case runs to exit 7 on the seed (`cargo test --test cinch_corpus`) and on Stage 3
(`tooling/run-stage-targets.sh --stage 3`). On the base it fails on Stage 3 with the
refusal above.

---

For readers of this series, not part of the pull request:

a. **The form carried here has a fault.** An instance method with a condition of its own (`apply-op: (y <= x) => ...`),
   exported from a module, is refused with "bootstrap.object: conditional method has no compiled object unit". Stage 3
   without 0002 builds it. The repaired form, 5a8862a3f, keeps such a method a root of its home module and has that
   program among its tests. It replaces this one in the same change as 0086 and 0087. Until then, a module that
   exports such a method needs a compiler without 0002. No port has an instance (every branch, 2026-12-24).
b. **It does not let two opposite proofs be joined** (friction 118). 134 programs gave no false claim on dd48b4847 with
   0002, 0003, 0009, 0013 and 0015, nor on plain dd48b4847 (2026-12-24, --opt 0, this form of 0002). A library module
   whose proof names an imported function now builds, so a false fact about that function can stand in a library
   module too; a proof imported from another module is still refused wherever it is cited, true or false.
c. **Not tested:** passing an equation through an imported proof that takes a proof as its argument. A library module
   with such a proof builds on neither compiler ("definition needs dictionary or unsupported runtime lowering").

Part of #305.
