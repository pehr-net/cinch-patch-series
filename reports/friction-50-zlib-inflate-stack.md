Status: draft, 2026-12-23. Not yet re-run on upstream main; the standalone reproduction
below is being reduced (see "Before sending").

---

# text/zlib: inflate exhausts the stack on input between 5 and 10 MB

`packages/stdlib/text/zlib.cinch`'s inflate, which `text/gzip`'s gzip-decode also uses,
exits with `cinch: exhausted: stack` on a zlib stream of about 10 MB. `text/flate`'s
`flate-decompress` decodes the same DEFLATE data correctly.

## Reproduction

```sh
python3 -c "import zlib; open('big.zz','wb').write(zlib.compress(open('dickens','rb').read(), 6))"
```

(`dickens` from the Silesia corpus, 10,192,446 bytes; any text of that size should do,
see "Before sending".)

```cinch
CINCH PROGRAM: read big.zz, zlib-decompress it, print the length
```

## What happens

The program exits with status 73 and `cinch: exhausted: stack`. A 5.3 MB input (Silesia's
`xml`) decodes. Decoding the same stream's DEFLATE body with `text/flate`'s
`flate-decompress` returns all 10,192,446 bytes.

## What was expected

The decompressed bytes, as `text/flate` returns them, with stack use independent of the
input's size.

## Observations

`text/zlib` decodes with its own inflater rather than `text/flate`'s; besides the stack
ceiling it is about 35 times slower than `text/flate` on the same data. Routing zlib and gzip
framing through `text/flate`'s decoder would remove both.

## Environment

Cinch at `e5cec2255` (self-hosted compiler, `--opt 2`), x86_64 Linux.

## Before sending (not part of the issue)

- The size at which it starts, and whether a generated input (repeated text) reproduces it,
  so the report needs no corpus: asked of the compression port.
- The reproduction program written out in full.
- Re-run on upstream main of the sending day, with the stock compiler, and say so above.
- Whether to keep the "Routing ... through text/flate" sentence: it suggests a fix, which a
  maintainer may welcome or not.
