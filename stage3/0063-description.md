Stage 3: pass `Bool` across the foreign boundary as C's `bool`

A `Bool` parameter or result of a `foreign export` or `foreign import` is refused: "Bool has no
C representation at the foreign boundary". A prim already carries `Bool` as one unsigned byte,
but a library called from C, Rust or Python has to spell a yes-or-no as an integer and compare
it by hand on both sides.

This patch classifies `Bool` as a one-byte unsigned scalar, as a prim's is, which C spells
`bool` (`i8 zeroext`). C promises only that a byte it hands over is zero or not, while Cinch
compares `Bool` words, so a true of 2 would be neither `True` nor `False` to Cinch. A byte
coming in from C, as an export's argument or an import's result, is therefore made 0 or 1 where
it becomes a word (`foreign-boundary-word`). A `Bool` going out is already 0 or 1. Prims keep
their own conversion; only the foreign boundary normalises.

The seed half is `compiler/0063-seed-bool-crosses-the-foreign-boundary-as-c-bool.patch`.

Built: Stage 3 with 0036 to 0039 and 0062 to 0064 builds itself through stage 3 on
`078988572` (chatg, 2026-12-24; stages 1 to 3 in 428 s, 179 s and 163 s). The seed half's tests
pass on the same base.

Still to run, because the routes stop before `routes/exports`: `routes/calls.cinch` imports
cinch-arrow, whose `arrow/buf` `078988572` refuses at line 491 (an `I64` index in a proof
contract read as `Int`), which the combined run is fixing:
- a. cinch-bindings' routes/exports: `both` and `flip` from Python (as `bool`, refusing an
  `int`) and from Rust (as `bool`);

Question for review: should C code that hands Cinch a byte other than 0 or 1 be told (a checked
fault), rather than having it read as true, as C reads it?
