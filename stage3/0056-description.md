Resolve a constructor's proof field in an imported scheme, and report its errors at the import

A module can export a type whose constructor carries a bound as an erased proof field:

```cinch
data Window (n: Nat)
  | Window: (p: Nat) -> (h: p + 4 <= n) -> Window n
```

Inside the module this works well: matching `Window p h` brings `p + 4 <= n` into scope, so a
read of 4 bytes at `p` needs no test. Another module that imports `Window` cannot use it. Stage 3
refuses the importing module with

```
1:34: resolved scheme needs dictionary, effect or dependent elaboration
```

and the position is a column of the imported scheme's text, not a line of the importer. The seed builds
the same two modules.

The resolver qualifies each type in an imported scheme, and a proposition written as a type
(`p + 4 <= n`) had no case there. This change sends it to the predicate qualifier, which already
admits the operators a checked predicate may use, so a scheme is read back as its exporter wrote
it. Separately, a diagnostic raised while qualifying an imported scheme is now reported at the
importer's span, naming the import, instead of at an offset into the scheme text.

With the change, the importing module builds and its reads are proved from the matched field.
A reader that goes 4 bytes past the field is still refused, now at its own line, where the
seed refuses it too.

Tests: `seed/tests/imported_proof_fields.rs`, with a two-module fixture under
`seed/tests/cinch/imported_proof_fields/`: one test reads through the imported field and runs to
exit 0; one reads past it and expects a refusal at the reader's line. Both pass on the seed and,
through `tooling/run-stage-targets.sh --stage 3`, on Stage 3.

Checked on `078988572`: `tooling/bootstrap.sh --seed-stage3 check` (its stages, fixed point, smokes
and interface self-check), and `imported_proof_fields` on the seed and on Stage 3.

A question for review: is placing an imported scheme's diagnostics at the import the location
you would want, or would you rather keep the scheme's own position and add the import as a note?
