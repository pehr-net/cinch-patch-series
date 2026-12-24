# Return an export's Bytes result to C as an owned handle

A `foreign export` whose result is `Bytes` was refused: "Bytes has no C
representation at the foreign boundary". A library called from Rust or
Python then cannot return a byte string at all, and every byte-producing
export has to take a caller's buffer and its capacity instead.

Classify an export's `Bytes` result as a pointer whose role is `owned`,
in both compilers: the value's own handle, which the C caller now owns.
The caller reads it with `cinch_bytes_len` and `cinch_bytes_data` and
releases it with `cinch_drop`. The export bridge already narrows a word
result to `ptr` and checks it is not null, so no lowering changes.

A C caller declares the export as returning `void *` and hands that to
the runtime's accessors, which take the handle as an `int64_t` word, as
`(int64_t)(intptr_t)`. On a 64-bit target the two are the same bits; on
wasm32 the pointer is 32 bits and the word 64, so the cast widens it.
The comment on `cinch_bytes_data` said words are never freed; it now
says the owner keeps the word alive until `cinch_drop`. learn/20 says
how the result crosses.

An import's `Bytes` result, and `Bytes` as any parameter, keep the
refusal. A `String` result is not admitted here: a `String` is a
constructor around private bytes, so an export returns `string/to-bytes`
of it.

Tests (seed/tests/ffi.rs): `foreign_export_returns_owned_bytes` has C
call two exports, read 3 bytes and 0 bytes through the runtime and drop
both; `foreign_import_bytes_result_is_refused` keeps an import's `Bytes`
result refused.

`seed/tests/ffi.rs` has 10 tests failing at this base, unchanged by this patch.

## Questions for review

- a. Is the runtime's `Bytes` handle the right thing to give a C caller, or should the boundary copy into a C-allocated buffer, so the caller needs no Cinch runtime function?
- b. Should a `String` result cross the same way (its bytes), rather than being refused?
