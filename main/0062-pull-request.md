# Copy an export's Bytes parameter in from C's pointer and length

A `foreign export` with a `Bytes` parameter was refused: "Bytes has no C
representation at the foreign boundary". A library called from C, Rust
or Python then has to take its input as a `RawPtr U8` and a length and
read it through an `[IO]` prim, so even a pure function's export is
effectful and C's pointer reaches Cinch code.

An export's `Bytes` parameter now crosses as C's pointer and length
(`const uint8_t *`, `int64_t`). The export's bridge copies them into a
fresh `Bytes` with the runtime's `cinch_bytes_from_data`, which faults
on a negative length or a null pointer with a positive length, and
hands it to the export's worker, which owns and consumes it. C keeps its
buffer; the parameter is classified as a pointer whose role is
`copied`, in both compilers. An import's `Bytes` arguments keep the
refusal. learn/20 says what a C caller passes.

Tests (seed/tests/ffi.rs): `foreign_export_copies_bytes_in` calls three
exports from C, including two byte strings around a word and an empty
one with a null pointer, and checks C's buffer is unchanged afterwards;
`foreign_export_refuses_a_negative_bytes_length` expects the fault.

`seed/tests/ffi.rs` has 10 tests failing at this base, unchanged by this patch.

## Questions for review

- a. Should the length be `int64_t` on every target, or follow the target's `size_t` (32 bits on wasm32)?
- b. Should a bad length get its own fault message, rather than the runtime's corrupt-value one ("null or wrong-kind word or corrupt generated data")?
- c. The parameter is one `ForeignParameter` of class `ptr` that stands for two C parameters, told apart by its `copied` role. A consumer that switches on class and has not been taught that role would render it as one pointer; a class of its own would make such a consumer refuse it instead, at the cost of a new `AbiClass` in the seed. Is the role enough, or would you rather have the class?
