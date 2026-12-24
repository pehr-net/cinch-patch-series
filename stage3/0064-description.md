Stage 3: return an export's `Bytes` result to C as an owned handle

A `foreign export` whose result is `Bytes` is refused: "Bytes has no C representation at the
foreign boundary". So a Cinch library called from C, Rust or Python cannot return a byte string
at all. Every byte-producing export has to take a buffer and its capacity from the caller, and be
called again when the buffer was too small, which runs the whole function twice.

This patch classifies an export's `Bytes` result as a pointer whose role is `owned`: the value's
own handle, which the C caller then owns. The caller reads the bytes with `cinch_bytes_len` and
`cinch_bytes_data`, and releases the handle with `cinch_drop`. The export bridge already narrows
a word result to `ptr` and checks that it is not null, so no lowering changes. An import's
`Bytes` result keeps the refusal; an export's `Bytes` parameter is 0062's. A `String` result is still
refused: a `String` is a constructor around private bytes, so an export returns
`string/to-bytes` of it.

This change stands alone on `078988572` as `main/0064`, the form sent upstream. The series'
forms apply on 0062, whose `argument-for` sits beside this patch's `result-for` in
`foreign.cinch`, and whose tests sit beside these in the seed's `tests/ffi.rs`. If 0062 lands
first, rebasing over it is mechanical: each conflict is two additions side by side, resolved
by keeping both.

The seed half is `compiler/0064-seed-an-export-returns-bytes-as-an-owned-handle.patch`, which
admits the same result in `check_decls.rs`.

Built: Stage 3 with 0036 to 0039 and 0062 to 0064 builds itself through stage 3 on
`078988572` (chatg, 2026-12-24; stages 1 to 3 in 428 s, 179 s and 163 s). The seed half's tests
pass on the same base.

Checked with `infra/stage3.py exports` on the same tree (chatg, 2026-12-24): cinch-bindings'
`routes/exports` built by cinch-project and called from Rust and from Python under
`CINCH_LEAK_CHECK=1`. Both sides end `cinch-leak: live=0 immortal=0 leaked=0`, and they agree on
33 answers, Python alone checking 16 more. It covers:
- a. `reversed` returning `Bytes`, called from Python (as `bytes`) and from Rust (as `Vec<u8>`),
  including 50 calls of 100 KB each.

Still to run: cinch-bindings' routes/refused, a `String` export result and a `Bytes` import
result, each refused with this message. The routes step reaches them only after
`routes/calls.cinch`, which imports cinch-arrow, whose `arrow/buf` `078988572` refuses at line
491 (an `I64` index in a proof contract read as `Int`); the combined run is fixing it.

Two questions for review:

- Is the runtime's `Bytes` handle the right thing to give a C caller, or should the boundary
  copy into a C-allocated buffer, so the caller needs no Cinch runtime function?
- Should a `String` result cross the same way (its backing bytes, copied), rather than being
  refused?
