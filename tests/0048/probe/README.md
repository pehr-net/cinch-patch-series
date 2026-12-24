# Probes for 0048

Measured in cinch-protobuf's tree through the porting kit's `--sh` (they import
`protobuf/wire` for `nat-of`), built at `--opt 2` and counted with callgrind:

- `p3get_n.cinch`: the loop alone, with no lookup (16 instructions an iteration).
- `p3get_i.cinch`, `p3get_r.cinch`: 1,000,000 lookups in an `Array I64` and in an
  array of records, each in a self-recursive loop.
- `p3lib.cinch`: data/array's own walks (`foldl`, `foldr`, `all`, `any`, `find`,
  `map`, `to-list`), each over 1,000,000 elements.
- `plain.patch`: cinch-protobuf's field walk written with `array/get` on the
  fields array, in place of the list the shipped code walks (`Message.mlist`).
