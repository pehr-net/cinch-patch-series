# What Cinch's proofs rest on

A proof in Cinch says that a program, as compiled, cannot fault: every byte access is in
range, every Nat subtraction is non-negative, every recursion ends. This page names what that
claim rests on, how each piece is checked today, and where the checks fall short. It reads
upstream Cinch at e5cec2255 with the Cinch Patch Series, and it states the base in the form
CompCert, seL4 and F\* use (section d), so a reader who knows them can compare.

## a. The claim

Upstream states the model in `design/safety-and-verification.md`:

- a1. **No faults.** An undeclared abort (division by zero, an index out of range, Nat
  underflow) is eliminated, by type-level evidence, a typed failure (`Option`, `Result`), or a
  total machine operation (`wrapping-*`, `saturating-*`).
- a2. **A compiler-bug trap is unreachable.** The runtime's own checks exit 71 with
  `compiler bug: ...`; a well-typed program never reaches one if the compiler and runtime are
  correct.
- a3. **Exhaustion is an outcome, not a fault.** Heap, stack and threads exit 73.
- a4. **What is assumed is listed.** Foreign code and unproved laws go into the build's
  `assumptions.declared`, and progress is that list shrinking.

So the theorem Cinch aims at reads, in CompCert's form: if Stage 3 accepts a program and its
manifest's assumptions hold, then running it never exits 71 and never has undefined
behaviour. The rest of this page is what "Stage 3 accepts" depends on.

## b. The trust base, piece by piece

| Piece | What it is | How it is checked today | Trusted? |
|---|---|---|---|
| b1. Obligation generation | The elaborator (`compiler/cinch/infer/`) decides which facts a program must prove: one per guarded call, Nat subtraction, byte access, measure step | Upstream's refusal tests (section c), on the seed by default and on Stage 3 only when run through `run-stage-targets.sh --stage 3` | Yes, wholly. A missing obligation is invisible to every checker below it |
| b2. Search | omega and Fourier-Motzkin (`proof.cinch`), `simp`, `grind` (e-matching, simplex), `bv_decide`'s bit-blaster | Not needed: search output is never evidence until a checker passes it | No |
| b3. Arithmetic checker | `check-proof` (`proof.cinch`) rereads every citation against the actual hypotheses and goal | Unit tests in the seed (`omega.rs`, `tactic_omega.rs`: forged certificates refused); none in Stage 3 | Yes. Upstream calls it "the compiled certificate-check tier, not a reflected soundness theorem" |
| b4. Bit-vector checker | `check-goal` (`bit-vector-proof.cinch`) re-derives a reduced ordered BDD from the goal and compares it with the certificate | Seed tests (`net_formal_proofs.rs`, `header_machine_proof.rs`); no forged-certificate test in Stage 3 | Yes, compiled tier |
| b5. LRAT kernel | `tools/cinch-lrat-kernel`, about 200 lines of Rust, `forbid(unsafe_code)`, no dependencies; checks SAT certificates for `prim` bodies (`prim-verify/sat.cinch`) | A written soundness proof (`design/lrat-kernel-soundness.md`) and a fuzz test of 1,000 forged proofs | Yes, but small and argued: the one piece built to be trusted |
| b6. Core re-check | `typing.cinch` re-types the Core output; `core/verify.cinch` checks its structure | Seed's `core_output.rs` invariants | Partly: it re-checks types, not obligations (b1's FixedArray gap passes it) |
| b7. The compilers themselves | The seed (Rust, built by rustc) builds Stage 3; b1, b3 and b4 are Stage 3 code compiled by it | The bootstrap ladder: seed, Stage 1 to 3, each building the next | Yes: every compiled checker trusts the compiler that compiled it |
| b8. Passes after erasure | Lowering to runtime IR (`runtime-ir/`), the LLVM text, LLVM's optimiser, the linker | Gold and the ports' test suites, by running programs; translation validation only for `prim` bodies (`llvm-sem@21.1`, b5) | Yes, wholly |
| b9. The runtime | `seed/runtime` (cinchruntime, Rust): allocation, reference counts, bytes, Nat, argv; it re-checks every byte and Nat bound and exits 71 | Its Rust tests; that a check exists is read from the code | Yes. Its checks turn a missed obligation into exit 71 rather than undefined behaviour, where it has them |
| b10. The standard library's declared bounds | Each runtime intrinsic is declared in the stdlib with a precondition (`bytes/load-le32-at: (0 <= i, i + 4 <= bytes/len-i64 b) => ...`) and the runtime is trusted to need no more | Section b2 below | Yes |
| b11. Foreign code and assumed `prim` bodies | `foreign import` with `#[trust-contract]`; a `prim` with an LLVM body and no `justify verify` is tier "assumed" | Recorded in the manifest (`assumptions`, the tier field); the JPL profile forbids `#[trust-contract]` | Declared, by design |

### b1. The pieces nobody checks a proof of

Three pieces carry the claim with nothing behind them but tests: obligation generation (b1),
the passes after erasure (b8), and the compilers (b7). The trust tiers upstream records
(`kernel-cert`, `compiled-cert`, `smt-verified`, `assumed`) describe b3 to b5 and b11 only:
a "kernel-cert" result is as sound as the obligation it discharged was complete.

### b2. The declared bounds, audited

Every intrinsic whose declaration carries a precondition, against what the runtime does when
it is violated. Read from the code at e5cec2255; the two holes marked were also built and run
on chatg's Stage 3 (2026-12-23).

| Built-in | Runtime | Violated | Redeclared without the bound |
|---|---|---|---|
| bytes/get, bytes/set, bytes/get-u8, bytes/set-u8, and the `-at` forms | inline worker (`runtime-ir/array.cinch`), `cinch_bytes_get/set` | exit 71 | refused for `bytesGet` only; compiles for the rest (friction 60) |
| load and store le32, le64, u128, Nat and `-at` forms | inline: `idx >= 0` and `idx + w <= len`, else exit 71 | exit 71 | compiles (friction 60; 0052 refuses it) |
| bytes/copy-range | `cinch_bytes_copy`, checked adds | exit 71 | refused (exact guard required) |
| nat/sub | inline, underflow to the slow path, `cinch_nat_sub` | exit 71 | compiles |
| nat/from-i64 | `cinch_nat_from_i64` | exit 71 | refused |
| nat/to-i64 | `cinch_nat_to_i64` | exit 71 | compiles |
| nat and int div and rem by `NonZero` | inline, `cinch_nat_div`, `cinch_int_div` | exit 71 | not redeclarable |
| int/to-i64, int-to-i128, nat-to-u128, nat/from-int | `abi.rs` conversions | exit 71 | not redeclarable |
| raw-arg | `cinch_argv_get` | exit 71 | not redeclarable |
| **fixedArrayGet, Set, Ref, Mut** | `mul` then `getelementptr inbounds` and a load or store on a stack array (`runtime-ir/prim.cinch`) | **undefined behaviour** | n/a: no declaration; the elaborator checks literal indices only |
| raw-div, raw-rem (signed and unsigned, every width) by `{ r \| r /= 0 }` | LLVM `udiv`, `sdiv` | **undefined behaviour** if the refinement is false | n/a; reachable through b2-h2 |

- b2-h1. **A FixedArray index is never bounded by Stage 3.** The seed proves `i < n` for any
  index (`check_fixed_array_index`, `seed/src/check_terms.rs`); Stage 3 checks a literal
  index and otherwise only its type (`check-fixed-array-index`, `infer/expr.cinch`), Core
  re-typing ignores it, and lowering emits no test. Built and run: `pick i` with `i = 4` on a
  four-element array compiles and reads past the array; this run happened to hit the
  runtime's exit 71 ("null or wrong-kind word or corrupt generated data"), which a write
  would not. This is the only memory-unsafe path the audit found, and the seed and Stage 3
  disagree on it.
- b2-h2. **A `cinch_` symbol skips the trust-contract rule.** A foreign import with a
  refined result must carry `#[trust-contract]`, which the manifest records and the JPL
  profile forbids; `foreign.cinch` exempts any symbol beginning `cinch_`. Built: importing
  `cinch_int_cmp` as returning `{ r: U64 | r /= 0 }` compiles, and the same import from `labs`
  is refused. Passed to `raw-div-u64`, the false refinement is an LLVM division by zero.
- b2-h3. **An unjustified LLVM `prim` body compiles without `unsafe`.** Only `asm` needs
  `unsafe`; a `prim` whose LLVM body divides, with no `justify verify`, is tier "assumed".
  That is recorded, not refused, and no build option denies it outside the JPL profile (read,
  not built). Whether this is a hole or the intended declared boundary is a question for
  upstream's design: it belongs in `assumptions.declared` either way.
- b2-h4. **Friction 60, scoped.** Redeclaring an intrinsic without its bound compiles for
  every bytes intrinsic but `bytesGet` and `bytesCopy`, and for `natSub` and `natToI64`;
  only `bytesGet`, `bytesCopy` and `natFromI64` must state their exact guard. The runtime
  re-checks all of them, so the effect is a reachable exit 71, not memory unsafety: a broken
  promise of a2, not of memory safety. 0052 closes the bytes half.
- b2-h5. **Friction 81, from the effects audit (held/effects-soundness.md).** The same
  declaration path keeps an intrinsic's type and drops its effect row: a module may declare
  any OS-reaching `cinch.runtime.*` intrinsic under its canonical pure contract and do I/O
  from `main: Int`, on both compilers, and the manifest lists it as an intrinsic, not an
  import. Guards (b2-h4), bounds (b2-h1) and effects are three obligations the declaration
  path has dropped; the effects session holds the patch (0066).

The runtime's own checks are what keep b2-h4 from being worse: everywhere the runtime
re-checks, a missed obligation costs a compiler-bug exit. The two holes that reach undefined
behaviour are the two places with no runtime check behind the proof.

## c. How the checker is tested

- c1. **Upstream has a large refusal corpus, mostly inside Rust.** About 1,700 refusals: some
  1,480 assertions in 203 `seed/tests/*.rs` files, and 200 self-describing
  `seed/tests/cinch/<suite>/<case>.cinch` files whose first line is `-- expect: refuse
  "needle" ...`, run by `cargo test --test cinch_corpus`. By area, roughly: termination 168,
  bounds and refinements 137, ownership 121, intrinsics and foreign 159, effects 52, omega 11,
  `bv_decide` about 30 (Rust only).
- c2. **No CI runs it,** on either compiler. The GitHub workflows build the ladder and test
  the `tools/` crates; the refusals run only when someone runs `run-stage-targets.sh` or
  `cargo test` by hand. A refusal that only the seed is asked to make is how b2-h1 survives.
- c3. **Nothing tests the checker against a mutated checker.** `cinch mutate` mutates user
  programs; no test mutates the checker and requires a known-false program still be refused.
- c4. **Forged certificates** are tested for the LRAT kernel and the seed's omega and Alethe
  checkers, not for Stage 3's `check-proof` or `check-goal`.

### c5. The series' refusal corpus

`refuse/` in this repository, run on every Stage 3 we build, as gold is. Each case is a
standalone entry in upstream's `-- expect:` form, so a case can move into upstream's
`seed/tests/cinch/` unchanged. `refuse/run-refuse.sh STAGE3 DIR...` builds each with that
Stage 3 and checks the build fails with every needle (`refuse`), succeeds (`check`), or the
program exits N (`run`). It is given `refuse/` and the series' own `tests/*/seed/tests/cinch/`
directories, so a patch's refusal tests keep running after the patch lands.

First run, chatg, 2026-12-23, Stage 3 at e5cec2255 with the series: 42 of 50 as stated.

| Case | Result | Meaning |
|---|---|---|
| the series' tests for 0003, 0004, 0006, 0007, 0009, 0012 to 0015 | 32 as stated | |
| 0052's two refusals | compiled | friction 60; 0052 is not in the build yet |
| 0053's three positive cases | refused | expected: 0053 is not in the build yet |
| `fixed_array/index_without_a_bound_is_refused` | **compiled** | b2-h1 |
| `foreign_contract/runtime_prefix_refined_result_is_refused` | **compiled** | b2-h2 (its control, from `labs`, is refused) |
| `false_lemma/*`: a `bv_decide` lemma missing its hypothesis, `n + 1 <= n` by omega, a measure that grows | refused | |
| `byte_bounds/gather_bound_one_word_loose_is_refused` (held/0044's false probe) | refused | |

The FlatBuffers proof's false programs join as that proof lands; held/0044's
`gather-unproved` belongs here once a build refuses it by default.

## d. How others state their trust base

Read from held/proof-sets.md's sources [5][12][13][14].

- d1. **CompCert** states one theorem, semantic preservation, and then lists what it does not
  cover: the Coq kernel and extraction to OCaml, the OCaml compiler, the formal semantics of
  C and of the assembly as written, and the unverified passes at both ends (preprocessing and
  part of parsing before, assembling and linking after).
- d2. **seL4** states refinement down to the binary, then its assumptions: the hardware, the
  boot code, hand-written assembly, cache and TLB management, and the Isabelle/HOL kernel;
  the compiler is removed from the base by translation validation of the binary.
- d3. **F\* (HACL\*, EverCrypt)** trusts the F\* type checker, the Z3 solver it calls
  without certificates, any `assume` it states, the extraction to C (KaRaMeL), and the C
  compiler; EverCrypt says its guarantees rest on its specs and tools.

All three name a theorem, then list the base as pieces, each with whether it is proved,
validated, or assumed. Section b is in that form. What Cinch adds, and the others do not
need, is b1 and b10: in a language whose checker generates its own obligations from
declarations, the generator and the declarations are themselves in the base.

## e. Gaps, for the prover-patch session

Friction numbers from the block 70 to 79 the hub assigned.

- e1. **Friction 70.** b2-h1, FixedArray index unbounded in Stage 3 (memory unsafe; the seed refuses).
- e2. **Friction 71.** b2-h2, the `cinch_` prefix exempts refined foreign results from `#[trust-contract]`.
- e3. **Friction 72.** b2-h3, an assumed LLVM `prim` body is not refused or listed outside the JPL profile
  (a question for upstream's design before a patch).
- e4. **Friction 73.** c2, no refusal test runs on Stage 3 in CI; the series' `refuse/` runs on our builds.
- e5. **Friction 74.** c4, no forged-certificate test for Stage 3's `check-proof` and `check-goal`.
- e6. **Friction 75.** Found by 70's tests: Stage 3 refuses any `fixedArrayRef` or
  `fixedArrayMut` on a `withLocal` buffer ("independent Core typing disagrees"), which masks
  the borrow forms of b2-h1 on Stage 3 today. Offered apart from 0057.
