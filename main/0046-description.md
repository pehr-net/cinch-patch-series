stdlib/data/bytes: load-le16-at and store-le16-at

The `-at` accesses come in 32, 64 and 128 bits, but there is no 16-bit pair. So a program
reads a little-endian `U16` (a FlatBuffers vtable entry, a length prefix, a symbol in a
packed table) as two `get-u8-at` calls, each with its own bound check, and joins the halves
itself; `packages/postgres` has its own `read-u16-le` for this reason.

This adds `load-le16-at` and `store-le16-at` to `data/bytes`. Both take the obligation of
the wider accesses, `(0 <= i, i + 2 <= len-i64 b)`. No runtime access has this width, so both
are written in Cinch, as two byte accesses under one test of both indices (`let j =
wrapping-add-i64 i 1 in if 0 <= j && i < len-i64 b && j < len-i64 b`). Without that test,
neither compiler discharges `get-u8-at`'s obligations from the precondition: the seed asks
for a branch fact at `i`, and Stage 3 at `i + 1`. The precondition makes the test true, so it
folds away once the function is inlined behind a caller's own bound.

Two cases in `seed/tests/cinch/bytes_le16/` show the behaviour:
- a read at an even offset, an odd offset and the last one of a four-byte buffer takes the
  byte at `i` as the low half;
- a write puts its two halves at `i` and `i + 1`, leaves the bytes on either side unchanged,
  and reads back.

Measured with the two reads written this way in a loop that sums the u16 fields of a 4 MB
buffer, at `--opt 2` (callgrind, x86-64): 26 instructions a field, against 32 for two
separately guarded `get-u8-at` reads. 13 of each are the loop's own counter. This was
measured on `e5cec2255`.

CHECKS

A question for review: should this be a runtime access of its own, like `bytesLoadLe32At`?
That would make it one 16-bit load, about three instructions fewer than the two byte loads
the compiler emits here. It would also add a primitive in both compilers for a width that
plain Cinch already covers.
