Status: held, 2026-12-24. Pehr's decision: no upstream issue. The fix is `stage3/0057`, carried
in our compiler fork as branch `pr/0057`; this note is the write-up behind it. A pull request
upstream is Pehr's decision, made only once this note is complete and re-run on that day's
upstream main.

---

# Stage 3 accepts a FixedArray index it has not proved below the length

`FixedArray n a` is a stack value of `n` POD elements. Its four accessors, `fixedArrayGet`,
`fixedArraySet`, `fixedArrayRef` and `fixedArrayMut`, take a `Usize` index and compile to an
address computation with no run-time check. The language's answer to that is a proof: the
checker must show `i < n` before it accepts the access. The Rust seed does this for every index.
Stage 3, the self-hosted compiler, does it only when the index is a literal. Any other index is
checked to be a `Usize` and nothing more, so a program can read and write past the array, and
Stage 3 builds it without a word.

## a. Origin

a1. FixedArray, `withLocal` and the value ABI arrived in both compilers in one commit:
`66089ed2f` (2026-11-26, "feat: native target-width Ptr, repr(value) POD structs, FixedArray,
multi-word value ABI/FFI, and withLocal").

a2. In that commit the seed's `check_fixed_array_index` (seed/src/check_terms.rs) evaluates a
literal index directly and sends every other index to `discharge_oblig` as the obligation
`i < n`, refusing with "cannot prove `FixedArray` index bounds (`i < n`)" when the facts in
scope do not discharge it.

a3. Stage 3's counterpart, `check-fixed-array-index` in compiler/Cinch.Infer.cinch, has the
literal arm (refusing "fixedArray index K out of bounds for length N") and then
`other -> check ... idx-expr (primitive-type "Usize") st`. Stage 3 never had the obligation; it
was not lost later. The port matched the seed's literal case and stopped there.

a4. The function has moved unchanged through every refactor since: `6a1e6e067` (2026-12-06,
the Infer split into submodules), `29ac4849b` (2026-12-09, the migration to the new syntax and
module paths, which is where `compiler/cinch/infer/expr.cinch` begins), `da0573ea5`
(2026-12-16, the infer/expr split), and upstream pull request #358 (merged 2026-12-24 as
`c64a11ac4`, "Fix compiler ownership, bounds, incremental emission and effect handling"), whose
bounds work is in the proof machinery and ownership, not this path. Upstream main `078988572`
(2026-12-24) still has the `other -> check ...` arm at infer/expr.cinch line 212.

a5. Upstream's tests could not see it. The one FixedArray refusal test,
seed/tests/unboxed_ptr.rs `fixed_array_rejects_out_of_bounds_and_counted_elements`, uses a
literal index, which both compilers refuse; and no refusal test runs against Stage 3 in CI
(friction 73).

## b. Extent

b1. All four accessors. `infer-fixed-array-get`, `infer-fixed-array-set` and
`infer-fixed-array-borrow` (which serves both `fixedArrayRef` and `fixedArrayMut`) each call
`check-fixed-array-index`, so each accepts an unproved index. The refusal corpus has a case for
each (section d).

b2. Every build profile and optimisation level. The check is in the type checker, before any
profile choice; the lowering (runtime-ir/prim.cinch, `val-fixed-get`, `val-fixed-set`,
`val-fixed-ref`, `val-fixed-mut`) is `mul i64 index, stride` then
`getelementptr inbounds i8, ptr base, i64 offset`, then a load, a store or the address itself,
with no compare in any mode. Nothing in the runtime knows the array's length.

b3. At `--opt 0` the access is a plain out-of-range stack read or write. At `--opt 2` it is
worse in kind: a `getelementptr inbounds` that leaves its object is poison in LLVM's semantics,
so the optimiser may assume it does not happen, and what the program does is whatever follows
from that assumption.

b4. The memory touched is the caller's stack frame: the array is a `withLocal` or a by-value
local, so an index past the end reaches neighbouring locals, spilled registers and saved
state. The no-faults model (design/safety-and-verification.md) promises that a checked program
exits only by returning, by exhaustion (73), or by a compiler-bug trap (71); an unproved index
breaks that promise without either trap firing reliably.

b5. Scope in practice: no FixedArray access exists in upstream's packages, compiler, library,
examples or tools at our pin, nor in any of our ports; the only uses are six seed corpus files,
whose indices the seed already proves. The hole is in the language's guarantee, which any new
program meets, rather than in shipped code today.

## c. The search for similar holes

What was checked, and what it found:

c1. Every obligation the seed discharges through `discharge_oblig` (ten call sites in
check.rs and check_terms.rs): evidence freshness, index obligations on refined calls,
proposition calls, saved numeric results, conjunct discharge, the FixedArray index, float
predicates and value uses with capabilities. For each, the Stage 3 counterpart was found and
read. The FixedArray index was the only one where Stage 3 keeps the literal case and drops the
symbolic one.

c2. Every place Stage 3 matches `ELitInt` (infer/decision.cinch, infer/expr.cinch,
infer/record.cinch, infer/singleton.cinch). The others are literal typing, refinement
introduction, handler-call spines and index terms for dependent types, none a bound standing in
for a proof.

c3. Every `getelementptr inbounds` Stage 3 emits with a non-constant offset (runtime-ir/array,
plan, prim, llvm, post-pass). The array and bytes accessors take their index through a
precondition the checker proves (or, for the runtime intrinsics, re-check it in the runtime and
trap 71: held/trust-base.md, b2); the rest are fixed header offsets.

c4. SIMD lanes (packages/stdlib/prim/simd-ext.cinch): every `extractelement` and
`insertelement` lane is a constant in the prim body.

c5. Siblings found by the same audit, each its own item: friction 71 (a `cinch_` runtime symbol
skips the `#[trust-contract]` rule for a refined result, `stage3/0058`); friction 60 (the
runtime intrinsics' parameter guards erased in Stage 3 for all but three, re-checked at run
time); and friction 81, from the effects audit beside this one (held/effects-soundness.md): a
module can redeclare a runtime intrinsic under its pure contract and do I/O with no effect in
any type. 81 is the same shape as 60 and this item: the declaration path keeps the type and
drops an obligation the seed's model expects (here an effect row, there a guard or a bound).

## d. Tests that show the problem

In `refuse/fixed_array/`, each marked `-- needs: 0057`. On Stage 3 at our pin without 0057,
each one compiles:

| Case | Form |
| --- | --- |
| `index_without_a_bound_is_refused` | `fixedArrayGet a i`, `i` unconstrained |
| `write_without_a_bound_is_refused` | `fixedArraySet buf i v` |
| `borrow_without_a_bound_is_refused` | `fixedArrayRef buf i` |
| `mutable_borrow_without_a_bound_is_refused` | `fixedArrayMut buf i`, written with `refSet` |
| `index_one_past_the_branch_is_refused` | read under `if i <= 4` on a length-4 array |

What they do at run time, built by bare Stage 3 at `dd48b4847` on x86-64; `--opt 0` and
`--opt 2` give the same exit codes. Two programs read and write index `i`, the argument count, of a four-word
array, so no optimiser can fold the index; the read exits 0 if it gets 7, the write if the four
words still sum to 0 (programs: the pull-request description):

| `i` | read | write |
| --- | --- | --- |
| 3 (in range) | 7, exit 0 | sum 9, exit 3 |
| 4 | not 7, exit 3; valgrind: conditional jump on an uninitialised value | sum 0, exit 0; valgrind silent |
| 16 | not 7, exit 3; valgrind: the same at `--opt 0`, silent at `--opt 2` | sum 0, exit 0; valgrind silent |

With 0057 both are refused at the index. The seed refuses both. An index under
`if i < 4` is accepted by Stage 3 with 0057, and by the seed when it is a `Nat`; the seed
refuses a `Usize` one. That is not particular to FixedArray: with a function that requires
`(i < 4) =>` called under `if i < 4`, plain upstream's seed accepts `i` as `Nat`, `U64` or
`I64` (exit 0) and refuses `Usize` (exit 1, "no evidence for `i < 4` is in scope here"). The
seed's refusal of `Usize` branch facts is a separate finding, not part of 0057.

## e. Tests that mark the edge of the working zone

These hold with and without 0057 on the seed, and with 0057 on Stage 3:

| Case | Expectation |
| --- | --- |
| `literal_index_checks` | literals 0 and 3 (n-1) accepted, run 0 |
| `literal_index_at_the_length_is_refused` | literal 4 (n) refused, "out of bounds for length 4"; Stage 3 refused this before 0057 too |
| `index_bounded_by_a_branch_checks` | read and write under `if i < 4`, run 0 |
| `index_bounded_by_a_precondition_checks` | `(i < 4) =>` on the function, called with 3 (n-1), run 0 |
| `borrows_bounded_by_a_branch_check` | `fixedArrayRef` and `fixedArrayMut` under `if i < 4`, at 3 and 4, run 0 |

So the working zone is: a literal below the length; a symbolic index under a branch or a
precondition that states `i < n`; and nothing else. `i <= n - 1` style facts are read by the
same prover as every other bound, so they are accepted where the prover derives `i < n`.

## f. The fix

`stage3/0057-every-fixed-array-index-is-proved.patch`, against our pin, upstream main
`078988572` (2026-12-24):

f1. core/reduce.cinch: `operation-goal` gains `#index-below`, the goal `index < bound`.

f2. core/bytes.cinch: `scoped-prove-index`, the obligation through `scoped-prove-operation`,
the same route as subtraction and division bounds.

f3. infer/expr.cinch: the non-literal arm of `check-fixed-array-index` checks the index, then
proves it below the length from the facts in scope, and refuses with the seed's message,
"cannot prove `FixedArray` index bounds (`i < n`)".

No seed half: the seed already refuses. The patch was first written against `e5cec2255`; the
move to `078988572` changed only the spelling of signatures (`List` became `list/List` with
upstream's qualified names, #349 and #352). Upstream's rename map names nothing else the
patch uses.

## g. What it was checked against

`pr.py check 0057` on cincha, 2026-12-24, commits `e6211b990` and `d54f6de3c` on `dd48b4847`
(the branch is `d0f86679d`, the same tree without the three `passes on base` comment lines):

| Gate | Result |
| --- | --- |
| bootstrap-check (`tooling/bootstrap.sh check -j 3`, seeded with the pin's Stage 3) | pass, 3152 s |
| corpus-seed (the eight cases, `cargo test --test cinch_corpus`) | 8 held, 238 s |
| corpus-stage3 (the same, `tooling/run-stage-targets.sh --stage 3`) | 8 held, 138 s |
| refuse-stage3 (refuse/ on Stage 3) | pass, 61 s |
| new-tests-fail-on-base | pass, 1080 s: five fail on the base on Stage 3; three pass on both by design, each saying why |

The five that fail on the base are the unbounded get, set, borrow and mutable borrow, and the
index one past the branch. The three that pass on the base are the literal index below the
length, the literal index at the length, and the index under a precondition.

Wall times vary with load on the VM: one earlier corpus-stage3 run took 5253 s behind other
builds. With the series at `e5cec2255`, Stage 3 with 0057 also built and Arrow's gold files
passed, 91 of 91.

## Before sending

g1. Re-run sections d and e on that day's upstream main, rebased.
g2. Pehr's decision.
