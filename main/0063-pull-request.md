# Pass Bool across the foreign boundary as C's bool

A `Bool` parameter or result of a `foreign export` or `foreign import`
was refused: "Bool has no C representation at the foreign boundary",
though a prim already carries `Bool` as one unsigned byte. A library
called from C, Rust or Python then has to spell a yes-or-no as an
integer and compare it by hand on both sides.

Classify `Bool` as a one-byte unsigned scalar, as a prim's is, which C
spells `bool` (`i8 zeroext`), in both compilers. A C `bool` is 0 or 1,
but a caller that declares the byte as an integer (ctypes `c_uint8`,
Rust `u8`, C `uint8_t`) can pass any value, and Cinch compares `Bool`
words, so a byte coming in from C (an export's argument, an import's
result) is made 0 or 1 where it becomes a word: `foreign-boundary-word`
in Stage 3, `c_boundary_word` in the seed. A `Bool` going out is
already 0 or 1. learn/20 says how it crosses.

Tests (seed/tests/ffi.rs): `foreign_export_takes_and_returns_bool`
hands the exports a true of 2 and 3 from C through `uint8_t`, and
`foreign_import_bool_is_normalised` has an import return 4 and passes
True and False out.

`seed/tests/ffi.rs` has 10 tests failing at this base, unchanged by this patch.

## Questions for review

- a. Should a byte other than 0 or 1 from C be made `True`, as here, or be a checked fault? A C `bool` cannot carry one; only a caller declaring the byte as an integer can.
