# Proof sets for Cinch ports: what complete means

A proof set is a port's proofs taken together: which properties are proved, of which code, against
which specification, under which assumptions. It is also a form of testing. A test checks the
inputs it names; a proof checks every input, so a set is judged, like a test suite, by what it
leaves out. Below: what comparable systems prove and how they state coverage (a), what that cost
(b), a template per kind of port (c), and what the Cinch prover lacks for each (d). The kit's
`prove` step reports coverage against these templates.

## a. What comprehensive proof sets cover

| System | Kind | Proves | States coverage as |
|---|---|---|---|
| EverParse (USENIX Security 2019) [1] | TLS, Bitcoin formats | memory safety; parse then serialize is the identity; non-malleability (one encoding per message) | every format in the description, generated whole |
| EverParse3D (PLDI 2022) [2] | Hyper-V's message validators | memory safety, arithmetic safety, functional correctness (valid accepted, invalid rejected), double-fetch freedom (each byte read once) | nearly 100 formats over 4 protocols; actions only memory-safe and double-fetch free |
| EverCBOR (CCS 2025) [3] | CBOR, COSE | parser and serializer correctness; non-malleability of deterministic CBOR | the deterministic fragment, named |
| HACL\* and EverCrypt [4][5] | cryptographic primitives | memory safety; functional correctness against a spec written from the standard; secret independence (no branch or address depends on a secret) | per primitive; 124K verified lines of spec, code and proof in EverCrypt; trusts its spec and tools |
| libcrux (hax to F\*) [6][7] | ML-KEM, ML-DSA in Rust | panic freedom; functional correctness against a spec; secret independence by a secret integer type | per module, "only the verified modules"; binaries not claimed side-channel free |
| Fiat-Crypto [8] | field arithmetic | generated code equals the mathematical operation | per backend: which stages of the generator are proved, which only tested |
| Liquid Haskell, bytestring and text [9][10] | a byte library | memory safety of every access (offset + length within the buffer), termination, functional properties of the API | the exposed API |
| Verus [11] | systems code in Rust | functional correctness against a spec, memory safety, termination | per case study |
| seL4 [12][13] | a kernel | refinement to an abstract spec, down to the binary; integrity; confidentiality (storage channels, not timing) | one theorem, with its assumptions listed: hardware, boot code, cache and TLB management, hand-written assembly |
| CompCert [14] | a compiler | semantic preservation: if the source does not go wrong, the target's behaviours are among the source's | one theorem; unverified passes named |

- a1. **Seven properties recur:**
  - memory safety (every access in bounds);
  - panic and fault freedom (no trap is reachable);
  - termination;
  - functional correctness against an independent spec;
  - round-trip (serialize then parse gives the value back, and the other way where one encoding exists);
  - non-malleability (one value, one encoding);
  - secret independence.

  Double-fetch freedom is a parser's own addition.
- a2. **Coverage is a statement, not a percentage.** Each system names what is proved, of which
  code, and against which spec, then lists the rest:
  - seL4's assumptions and its timing-channel exclusion;
  - EverParse3D's unverified actions;
  - libcrux's "only the verified modules";
  - Fiat-Crypto's table of proved and tested stages.

  Nobody reports "N% proved".
- a3. **The spec is where sets fail.** libcrux's 2026 advisories include a wrong multiplication
  specification under axiomatised AVX2 proofs, and a hint-decoding panic outside the
  verified modules [15][16]. A separate paper shows exploits that pass tests and extract to F\*
  without a warning, because the translation from Rust diverges [17]. EverCrypt says the same of
  itself: its guarantees rest on its specs and tools [5]. A set therefore names its spec and its
  trusted translation, and a deliberately false spec or bound must be refused.
- a4. **Cinch states its own model** (fork, `design/safety-and-verification.md`): no faults, where an
  undeclared abort is eliminated by type-level evidence, a typed failure or a total machine
  operation. A compiler-bug trap (exit 71) is unreachable from a well-typed program. Foreign code
  is a declared trust boundary in `assumptions.declared`, and progress is measured by that list
  shrinking. Nothing on proofs in Cinch is published outside the repository.

## b. What it cost

- b1. seL4's functional correctness: 11 person-years (Heiser) to about 25 (NICTA), the difference
  being reusable frameworks; integrity added under 10 person-months [12][13].
- b2. Verus: 6.1K lines of code carried 31K lines of proof over its case studies, about 5 to 1 [11].
- b3. EverParse generates the code and its proofs from a format description, so a new format
  costs the description, not proofs. That is the model for our parser ports: prove the
  combinators once.
- b4. No effort figure was found for HACL\*, libcrux or Liquid Haskell's bytestring.

## c. Templates

Each line is one property with a stable key, `kind/property`. A port's claim names the key,
and the kit counts coverage by key ("parser: 3 of 9 (2 stale)"). A key never changes meaning:
a revised property gets a new key and the old one is marked retired here, never reused. The
number beside it is only for reading. A complete set proves each property for the code it names,
or lists it as excluded with the reason.

### c1. Format parser or validator, and serializer (FlatBuffers, Protocol Buffers, Parquet, Arrow IPC)

- c1.1 `parser/bounds` **Memory safety:** every byte access in bounds. Cinch's byte intrinsics require this to
  compile, so it holds for any port that builds, given friction 60's fix (d2).
- c1.2 `parser/no-fault` **Fault freedom:** no trap reachable from any input. Every partial operation has evidence
  or a typed failure: division, `Nat` subtraction, array indexing, conversions.
- c1.3 `parser/terminates` **Termination** on every input, including cyclic or self-referencing offsets (a
  `#[decreases]` measure on depth or remaining bytes).
- c1.4 `parser/verify-implies-safe-read` **Verify implies safe read:** every reader access on a buffer the validator accepted is in
  bounds without a further check. This is the FlatBuffers proof underway.
- c1.5 `parser/validator-matches-spec` **Validator correctness:** accepts exactly the buffers the format spec admits, against a
  spec written apart from the code.
- c1.6 `parser/round-trip` **Round-trip:** parse after serialize is the identity; serialize after parse is the
  identity where the format has one encoding.
- c1.7 `parser/non-malleable` **Non-malleability**, where the format claims it (deterministic encodings only; FlatBuffers
  and Protocol Buffers do not).
- c1.8 `parser/single-fetch` **Double-fetch freedom**, for a buffer another party can change during the read (shared
  memory, a mapped file).
- c1.9 `parser/bounded-resources` **Resource bound:** allocation and recursion depth bounded by the input's size.

Coverage counts: byte-access call sites, every one proved once c1.1 holds; partial operations
with evidence against with a typed failure; and functions with a `#[decreases]` measure against
`#[diverges]`.

### c2. Cryptography (ML-DSA, SLH-DSA)

- c2.1 `crypto/bounds-no-fault` **Memory safety and fault freedom**, as c1.1 and c1.2.
- c2.2 `crypto/matches-standard` **Functional correctness** against a spec transcribed from the standard (FIPS 204, FIPS
  205), kept apart from the implementation and reviewed against the text.
- c2.3 `crypto/secret-independence` **Secret independence:** no branch, index or variable-time operation depends on a secret.
  Stated per function, by which values are secret.
- c2.4 `crypto/arithmetic-range` **Arithmetic range:** every intermediate stays within its machine type, or wraps only
  where the spec reduces modulo the same power of two. The NTT and the reductions are where
  libcrux's bugs sat.
- c2.5 `crypto/terminates` **Termination**, including rejection-sampling loops, which terminate only with
  probability 1. Those are stated as an exclusion with a bound on iterations, or declared
  `#[diverges]`.
- c2.6 `crypto/spec-passes-kat` **The spec's own tests:** the standard's known-answer tests run against the spec, so a
  wrong spec is caught (a3).

Coverage: functions with a stated secret set; arithmetic sites with a range proof against those
that use a wrapping operation by declaration; and spec functions with a known-answer test.

### c3. Columnar compute kernel (Parquet decoding and gather, Arrow compute, compression)

- c3.1 `kernel/bounds` **Memory safety:** every gather, scatter and slice index in bounds, proved once per buffer
  or loop where possible rather than per element.
- c3.2 `kernel/no-overflow` **Fault freedom and arithmetic range:** offsets, run lengths and bit widths taken from the
  data never overflow, and are checked once.
- c3.3 `kernel/matches-reference` **Functional correctness** against a scalar reference: the kernel equals the obvious
  element-by-element loop.
- c3.4 `kernel/bounded-output` **Termination and output size:** the output length follows from the input's, so a
  decompressor's output is bounded (no decompression bomb).
- c3.5 `kernel/round-trip` **Round-trip**, for encoders: decode after encode is the identity.

Coverage: index sites proved by one precondition against by a per-element guard; kernels with a
reference equivalence.

## d. What the Cinch prover needs, by template

Read from the proofs pilot (notes in the hub's folder), the series' friction log, and the fork's
`reference/06`.

| Need | Templates | State today | Work |
|---|---|---|---|
| Wrapping `I64` steps in a precondition's arguments | c1, c3 | refused ("argument index needs checked pure total reification"); 0013 covers guards only | w1 |
| `wrapping-mul-i64` by a literal | c1, c3 (sizes, strides) | not read | w1 |
| A product of two runtime values in a bound (`i * s` for a runtime stride `s`) | c1.1, c3.1 (a table of runtime-sized elements) | refused: `(i * s) + 4 <= bytes-len b` needs evidence even under `i < n`, `4 <= s`, `n * s <= bytes-len b`, since a product of two variables is outside omega's linear fragment; with a literal stride (`i * 4`) the same read is proved (g2, Stage 3 at e5cec2255 with the series, girdwood) | a nonlinear lemma the program states, or a monotonicity rule for products of bounded values; upstream design question |
| A byte intrinsic's bound unbypassable | all | a redeclaration without the bound compiles (friction 60) | w2 |
| Facts across module boundaries over non-built-in measures | c1.4, c1.5 | friction 15 | w3 candidate |
| Branch facts on record fields | c1.4 (the verifier threads state in records) | friction 19 | w3 candidate |
| Properties over an unbounded walk of a buffer (an inductive invariant) | c1.4, c1.5, c1.6 | no Sigma elimination; the refinements suite fails 15 cases | w3, with the FlatBuffers proof |
| A spec language separate from the code: `spec` functions, ghost state | c1.5, c2.2, c3.3 | present (`spec`, `erased`) | none known |
| A table's invariants: a refined table whose reads return the refinement, or a result refinement on an entry accessor backed by a checked constructor | c1.3, c1.9 (inflate's Huffman tables; Brotli, JPEG, Zstandard's FSE and Huffman tables alike) | an entry read from a Bytes is a bare I64 and its fields come out by shift and mask, outside the linear fragment, so the decode loop has no measure and keeps `#[diverges]`; DEFLATE's parser/terminates is partial (friction 66) | upstream design question; a per-step check or fuel in the hot loop is refused on speed |
| A measure over a record field, or with a call in it | c1.3 | `#[decreases(n - br.bc)]` refused where the same loop over parameters is proved; `bytes-len-i64 src - at` refused as invalid, the guard-derived measure covers it (friction 19, DEFLATE's note) | w3 candidate, with friction 19 |
| Ranges through SIMD lanes: a lane carrying the range its scalar operation would | c2.4 (crypto/ml-dsa's 4-wide NTT butterflies and pointwise multiply) | no refinement or measure on a lane; cinch-ml-dsa claims c2.4 partial, the SIMD paths tested (friction 67) | per-lane refinements, or a lane-wise lift of a scalar fact; upstream design question |
| Secret independence: a secret type that refuses branches and indexing | c2.3 | absent | upstream design question |
| Termination measures | all | present (`#[decreases]`) | none |
| A count of obligations discharged and refused | the kit's coverage | not printed | a small compiler patch, ask first |

- d1. Fix first, in order:
  - w2, since memory safety (c1.1, c3.1) is only a claim while a redeclaration can drop the bound;
  - w1, which every parser and kernel meets as soon as positions are `I64`;
  - then the record-field and cross-module facts the FlatBuffers proof will hit (w3).
- d2. Secret independence (c2.3) has no mechanism in Cinch. Until it does, a crypto port's set
  lists it as excluded, as libcrux lists its binaries [6].

## Sources

1. Delignat-Lavaud et al., EverParse, USENIX Security 2019. https://usenix.org/conference/usenixsecurity19/presentation/delignat-lavaud
2. Swamy, Ramananandro et al., Hardening Attack Surfaces with Formally Proven Binary Format Parsers, PLDI 2022. https://www.microsoft.com/en-us/research/uploads/prod/2020/02/EverParse3D.pdf ; 3D docs https://project-everest.github.io/everparse/3d.html
3. Secure Parsing and Serializing with Separation Logic Applied to CBOR, CDDL, and COSE, CCS 2025. https://www.microsoft.com/en-us/research/wp-content/uploads/2025/10/evercbor.pdf
4. HACL\*. https://github.com/hacl-star/hacl-star
5. EverCrypt. https://www.microsoft.com/en-us/research/uploads/prod/2019/10/evercrypt.pdf
6. libcrux README and Cryspen, Verifying Libcrux's ML-KEM. https://cryspen.com/post/ml-kem-verification/
7. Cryspen, The strengths and limits of formal verification. https://cryspen.com/post/strengths-and-limitations/
8. Erbsen et al., Simple High-Level Code For Cryptographic Arithmetic, S&P 2019; fiat-crypto README. https://github.com/mit-plv/fiat-crypto
9. Vazou, Seidel, Jhala, LiquidHaskell: Experience with Refinement Types in the Real World, Haskell Symposium 2014. https://goto.ucsd.edu/~rjhala/papers/real_world_liquid.html
10. Vazou et al., SMT-Based Verification For Lazy Languages. https://arxiv.org/pdf/1401.6227
11. Lattuada et al., Verus: A Practical Foundation for Systems Verification, SOSP 2024. https://www.microsoft.com/en-us/research/publication/verus-a-practical-foundation-for-systems-verification/
12. Klein et al., seL4: Comprehensive Formal Verification of an OS Microkernel, TOCS. https://courses.cs.washington.edu/courses/cse551/17wi/readings/sel4-tocs.pdf
13. seL4 proof FAQ. https://sel4.systems/Info/FAQ/proof.html
14. Leroy, Formal Verification of a Realistic Compiler, CACM 2009. https://xavierleroy.org/publi/compcert-CACM.pdf
15. RUSTSEC-2026-0126 and GHSA-xrf2-5r3p-5wgj (libcrux-ml-dsa). https://osv.dev/vulnerability/RUSTSEC-2026-0126
16. Kobeissi, ePrint 2026/192. https://eprint.iacr.org/2026/192
17. ePrint 2026/670. https://eprint.iacr.org/2026/670
