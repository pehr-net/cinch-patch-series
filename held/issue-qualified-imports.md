# Draft issue: whole-module imports after the qualified library names

A draft for upstream, not sent; Pehr decides whether and when it goes, item by item. The text
between the rules is the issue as it would be posted. The figures under "Sources" stay here.

An earlier version asked for an import form that opens no bare names. That form already exists:
`import X as x`, with no selection list, is qualified-only on both compilers and in the
reference, and never meets the duplicate-name rule (probe in
held/0073-evidence-whole-module-imports.md, r1). So the issue, if it goes at all, asks only
whether a clash could be reported where an ambiguous bare name is used rather than at the
imports. The seed and Stage 3 disagreement on the full path under an alias is friction 90, not
part of this issue.

---

**Title:** Report a duplicate imported name where it is used bare, not at the import line?

Since #349 and #352 gave the library short names under a module qualifier (`bytes/len`,
`string/concat`), two modules imported whole often export the same short name, and D108 and
D145 refuse that at the import, whether or not the file ever uses the name bare:

```cinch
import data/bytes
import data/bytes-builder

main: Int
main = if bytes/len-i64 (bytes/new 3) == 3 then 0 else 1
```

```
the name `len` is imported from both data/bytes and data/bytes-builder: rename one ... or leave one out (`import data/bytes-builder hiding (len)`)
```

`import data/bytes as bytes` avoids it, and so does `hiding`. The library chose `hiding`: at
078988572, `packages/stdlib` has 1,083 `hiding` imports in 346 files, against 6 at e5cec2255. A
hiding list there hides a median of 2 names so that the file can use a median of 1 name of
that module bare. Its contents depend on what the file's other whole imports export, so a
module that adds a name breaks files that never mention it, at their import lines.

Rust and Haskell both accept two glob or whole imports of one name and refuse only an
ambiguous use. Would you take that rule here, with the refusal naming both sources and both
remedies at the use? Or is the eager rule deliberate (the reference: "import order never
shadows an earlier import")? We'd follow either way.

---

## Sources

- D108, D144, D145 and D423: compiler/CONFORMANCE.md and specifications/surface-grammar-local-
  amendments.md section 11, at 078988572. D144's "a rename is the name everywhere" is about a
  selected member (`import X (a as b)`), not the module alias.
- The qualified-only alias: reference/07-modules-and-packages.md, "Import forms"; seed
  `ImportView.alias_only` (seed/src/check.rs); Stage 3 `bare-imports` in
  compiler/cinch/resolve/scope.cinch ("Qualified-only aliases add no bare names").
- The probe, both compilers on 078988572, chatg, 2026-12-24: the evidence note, r1.
- `hiding` counts: `git grep -E -c '^import [a-z0-9/-]+ hiding'` over `*.cinch` under
  packages/stdlib, at 078988572 and at e5cec2255. By module: `data/string` 232, `data/option`
  217, `data/result` 209. (An earlier figure of 555 for `data/string` did not reproduce.)
- Medians of names hidden and used: the evidence note, r3b.
- Downstream: cinch-postgres's kernels met eleven clashes (friction.md, entry 88), and
  cinch-arrow cleared all of its own in 13 files with `as`.
