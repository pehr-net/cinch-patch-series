# Draft issue: whole-module imports after the qualified library names

A draft for upstream, not sent; Pehr decides whether and when it goes, item by item. The text
between the rules is the issue as it would be posted. The figures under "Sources" stay here.

An earlier version asked for an import form that opens no bare names. That form already exists:
`import X as x`, with no selection list, is qualified-only on both compilers and in the
reference, and never meets the duplicate-name rule (probe in
held/0073-evidence-whole-module-imports.md, r1). So there is no language change to ask for. What
is left is a question about intent, and a small disagreement between the two compilers, which
would go as a separate issue or as a one-cause fix.

---

**Title:** Whole-module imports plus `hiding`, or `import X as x`: which does the library intend?

Since #349 and #352 gave the library short names under a module qualifier (`bytes/len`,
`string/concat`), two modules imported whole often export the same short name, and D145
refuses that at the import. There are two ways out, and the library now uses both:

```cinch
import data/bytes hiding (set)   -- whole, minus the clash
import data/bytes as bytes       -- qualified only
```

`design/coding-style.md` (section 2) asks callers to import qualified, `import data/hash-map as
hash-map`, and the reference offers `import b as b` as a way out of a clash. But the library's
own move to the short names went the other way: at 078988572, `packages/stdlib` has 1,083
`hiding` imports in 346 files, against 6 at e5cec2255. A hiding list hides a median of 2 names so
that the file can use a median of 1 name of that module bare, and its contents depend on what the
file's other whole imports export, so a module that adds a name can break files that never
mention it.

Is whole-import-plus-`hiding` the intended style for library code, or a step on the way to the
qualified style the guide describes? We are converting downstream code and would like to follow
whichever you mean.

---

**Title (separate, smaller):** Under `import X as Y`, the seed refuses `X`'s full path as a qualifier and Stage 3 accepts it

```cinch
import data/bytes as bytes

main: Int
main = if data/bytes/len-i64 (data/bytes/new 3) == 3 then 0 else 1
```

At 078988572 the seed (stage0) says "unknown name data/bytes/len-i64"; Stage 3 builds it and it
exits 0. The reference describes `import mod as m` as "for qualified access only (`m/a`)", which
reads as the seed's behaviour. The seed's `view_matches_qual` matches the target path only when
the import is not alias-only; Stage 3's `qualified-imports` adds both the alias and the path.
Which one is intended?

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
