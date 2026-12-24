Stage 3: pass `Bool` across the foreign boundary as C's `bool`

A `Bool` parameter or result of a `foreign export` or `foreign import` is refused: "Bool has no
C representation at the foreign boundary". A prim already carries `Bool` as one unsigned byte,
but a library called from C, Rust or Python has to spell a yes-or-no as an integer and compare
it by hand on both sides.

This patch classifies `Bool` as a one-byte unsigned scalar, as a prim's is, which C spells
`bool` (`i8 zeroext`). A C `bool` is 0 or 1, by the C standard and the SysV x86-64 and AArch64
ABIs, but a caller that declares the byte as an integer (ctypes `c_uint8`, Rust `u8`, C
`uint8_t`) can pass any value, and Cinch compares `Bool` words, so a true of 2 would be
neither `True` nor `False` to Cinch. A byte
coming in from C, as an export's argument or an import's result, is therefore made 0 or 1 where
it becomes a word (`foreign-boundary-word`). A `Bool` going out is already 0 or 1. Prims keep
their own conversion; only the foreign boundary normalises.

This change stands alone on `078988572` as `main/0063`, the form sent upstream. The series'
forms apply on 0062, which adds beside the same lines of the seed's `codegen.rs` and
`tests/ffi.rs`. If 0062 lands first, rebasing over it is mechanical: each conflict is two
additions side by side, resolved by keeping both.

The seed half is `compiler/0063-seed-bool-crosses-the-foreign-boundary-as-c-bool.patch`.

Built: Stage 3 with 0036 to 0039 and 0062 to 0064 builds itself through stage 3 on
`078988572` (chatg, 2026-12-24; stages 1 to 3 in 428 s, 179 s and 163 s). The seed half's tests
pass on the same base.

Checked with `infra/stage3.py exports` on the same tree (chatg, 2026-12-24): cinch-bindings'
`routes/exports` built by cinch-project and called from Rust and from Python under
`CINCH_LEAK_CHECK=1`. Both sides end `cinch-leak: live=0 immortal=0 leaked=0`, and they agree on
33 answers, Python alone checking 16 more. It covers:
- a. `both` and `flip` from Python (as `bool`, refusing an `int` with `TypeError`) and from Rust
  (as `bool`).

Checked alone on `078988572` with `pr.py check 0063`, as `main/0063` (commit `957ff65df`, both
compilers' halves in one; chatg, 2026-12-24): bootstrap-check 17402 s (under other checks' load),
suites-seed 186 s, suites-stage3 158 s, all passing. `seed/tests/ffi.rs`'s failures, on the seed and on Stage 3, are all upstream's own at this base. The branch is the bundle
`target/pr-bundles-exports/0063.bundle` on chatg, one commit, not pushed anywhere.

Question for review: should C code that hands Cinch a byte other than 0 or 1 be told (a checked
fault), rather than having it read as true, as C reads it?
