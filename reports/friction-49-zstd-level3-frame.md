Status: draft, 2026-12-23. Not yet re-run on upstream main; the standalone reproduction
below is being reduced (see "Before sending").

---

# text/zstd: level 3 writes a frame libzstd rejects as corrupt

`zstd-compress-level 3` in `packages/stdlib/text/zstd.cinch` produces, for some inputs over
128 KiB, a frame that libzstd refuses. `text/zstd`'s own decoder accepts the same frame and
returns the input, so a round trip inside Cinch passes while the data cannot be read by
any other zstd implementation.

## Reproduction

Input: bytes OFFSET to OFFSET+290791 of `xml` from the Silesia corpus
(<https://sun.aei.polsl.pl/~sdeor/corpus/silesia.zip>), 290,792 bytes.

```cinch
CINCH PROGRAM: read the input file, write zstd-compress-level 3 of it to out.zst
```

```sh
cinch build repro.cinch && ./repro input.bin out.zst
zstd -t out.zst
python3 -c "import compression.zstd as z; z.decompress(open('out.zst','rb').read())"
```

## What happens

- `zstd -t out.zst` (libzstd 1.5.7): `Decoding error (36) : Data corruption detected`.
- Python 3.14 `compression.zstd` (libzstd 1.5.7): `ZstdError: ... Data corruption detected`.
- `zstd-decompress` from `text/zstd` returns the original 290,792 bytes.

## What was expected

A frame every conforming decoder accepts (RFC 8878).

## Observations

- The frame (`zstd -lv`): one single-segment frame, window equal to the content size,
  XXH64 checksum, 39,484 bytes compressed.
- The first half of the same input (145,396 bytes) round-trips through libzstd, and level 1
  passes on the whole 5.3 MB file. The threshold sits near the 128 KiB block size, so the
  fault is likely in state carried across blocks (repeat offsets or entropy tables), or in a
  block exceeding Block_Maximum_Size.

## Environment

Cinch at `e5cec2255` (self-hosted compiler, `--opt 2`), x86_64 Linux; libzstd 1.5.7.

## Before sending (not part of the issue)

- Exact OFFSET within `xml`, and the reproduction program written out in full: asked of the
  compression port (its `triage/zstd-frame.cinch` reduced to what this needs).
- Re-run on upstream main of the sending day, with the stock compiler (no patches of ours),
  and say so in the Environment line.
