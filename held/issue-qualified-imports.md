# Draft issue: whole-module imports after the qualified library names

A draft for upstream, not sent; Pehr decides whether and when it goes.

**Correction before any use (2026-12-24):** option a already exists. `import X as x` with no
selection list opens no bare names (compiler/cinch/resolve/scope.cinch, `bare-imports`:
"Qualified-only aliases add no bare names"), and crypto/ml-dsa uses it beside its hiding
lists. Arrow cleared every clash with it. The Sources line below saying an alias still opens
the names bare is wrong; the issue, if it goes at all, would ask only about option b or about
which form upstream means programs to use. The text between the rules
is the issue as it would be posted. The figures under "Sources" stay here.

---

**Title:** Whole-module imports and the duplicate-name refusal after the qualified names

Since #349 and #352 gave the library short names under a module qualifier (`bytes/len`,
`string/concat`), two modules imported whole often export the same short name. Under D108 and
D145 that is a compile error at the import, even where the file uses each name only qualified,
or not at all:

```cinch
import data/bytes
import data/bytes-builder
import data/nat
import data/string

lent-bytes p len = if len < 0 then bytes/new 0
  else bytes-builder/finish (push-lent p (nat/from-i64 len) 0 (bytes-builder/with-capacity len))
```

```
the name `len` is imported from both data/bytes and data/bytes-builder: rename one ... or leave one out (`import data/bytes-builder hiding (len)`)
the name `compare` is imported from both data/bytes and data/string: ...
the name `from-i64` is imported from both data/nat and data/string: ...
```

D423's `hiding` is the remedy, and it works. But the library now needs it widely itself: at
078988572, 346 files under packages/stdlib carry 1,083 `hiding` imports, 555 of them on
`data/string`, against 6 at e5cec2255. Two downstream codebases moved to the new names within
a day of their landing, and both met the refusal on the first build. One file needed eleven names
hidden across four pairs of modules (`data/bytes` with `data/bytes-builder`, and `data/string`
with `data/bytes`, `data/bytes-builder` and `data/nat`); the other stopped on five at its first
file.

D423 says two modules imported whole that export one name must not force a selection list. It
looks as though, with qualified names everywhere, they now force a hiding list instead, whose
contents depend on what the other imports happen to export. Would you take either of these?

- a. An import form that opens none of a module's names bare, so the file reaches them only
  under the qualifier.
- b. Ambiguity reported where a bare name is used and two imports supply it, rather than at
  the imports.

Or is `hiding` the intended steady state? We'd follow either way, and would like to know which
before converting more code.

---

## Sources

- D108, D144, D145 and D423: compiler/CONFORMANCE.md and specifications/surface-grammar-local-
  amendments.md section 11, at 078988572. `import X as Y` renames the qualifier and still
  opens the names bare; crypto/ml-dsa pairs it with `hiding` on the same module.
- `hiding` counts: `git grep -c '^import [a-z0-9/-]+ hiding'` over `*.cinch` under
  packages/stdlib, at 078988572 and at e5cec2255.
- The first codebase is cinch-postgres's kernels (chatg, 2026-12-24): eleven names, fixed with
  two `hiding` lists, then 13 of 13 pgrx tests and the demo pass. The second is cinch-arrow's
  integration driver at its first module. Recorded in friction.md, entry 88.
- Upstream's own examples of the same lists: packages/stdlib/crypto/ml-dsa.cinch,
  compiler/cinch/parse/retired.cinch.
