# 0073 evidence: what whole-module imports cost, at 078988572

Held, for Pehr and the hub. Nothing here goes upstream. It informs two decisions:

- a. whether 0073 (an import form that opens none of a module's names bare) is needed as a
  language change; and
- b. what our ports' explicit-import convention should ask for (the kit session's check).

## The dataset

- d1. Upstream Cinch at `078988572` (main, 2026-12-24) and at `e5cec2255` (2026-12-22), read as
  text from the fork's bare copy. Counted: every `*.cinch` under `packages/stdlib` (527 files
  that import a library module), and separately the self-hosted compiler under `compiler/`.
- d2. Both compilers at `078988572`, run on chatg: the seed (stage0 of a plain Stage 3 build)
  and the Stage 3 it builds, through `cinch-project` as a program build. Each case is a file of
  two to five lines; the tables below give each one's imports and uses.
- d3. The census script reads text only: a module's surface is its `export` lines (`export
  module M` adds M's surface), or its top-level names when it has none. A "bare use" is a token
  spelled like a surface name and not written `q/name`, so a local binder of the same spelling
  counts too: bare use is an upper bound. Operator use is not counted at all, so an import
  kept for an operator or an instance shows as unused.

## r1. What the two compilers already do with `import X as Y`

Both compilers already have the qualified-only import, spelled `as`. `import X as Y` with no
selection list puts none of X's names in scope bare, and never takes part in the duplicate-name
rule. This is upstream's documented behaviour (reference/07-modules-and-packages.md, "Import
forms": `import mod as m` "for qualified access only"; `import b as b` is offered as a way out of
a clash) and the code's: the seed's `ImportView.alias_only` (seed/src/check.rs) and Stage 3's
`View` flag in compiler/cinch/resolve/scope.cinch ("Qualified-only aliases add no bare names").
Both have been there since at least 2026-11-20.

Probe, chatg, 2026-12-24, on work/cinch-stage3-combined at `078988572`. The seed is that tree's
stage0; Stage 3 is the tree's own, building and running each case. Each compiler ran
separately:

| case | seed | Stage 3 |
| --- | --- | --- |
| q1. plain `import data/bytes`, then `bytes/len-i64` | exit 0 | exit 0 |
| q2. `import data/bytes as bytes`, then bare `new` | unknown name new | unknown name new |
| q3. `as bytes` and `as bytes-builder` together | exit 0 | exit 0 |
| q4. plain imports of both | "the name `new` is imported from both data/bytes and data/bytes-builder" | the same, for `len` |
| `as bytes` beside a plain `import data/bytes-builder` | exit 0 | exit 0 |
| `as path` with a local named `path`, and without | exit 0 | exit 0 |
| after `as bytes`, the full path `data/bytes/len-i64` | unknown name | exit 0 |

The last row is the one disagreement between the compilers: Stage 3 keeps the full module path
as a qualifier beside the alias, and the seed does not (`view_matches_qual`).

So the clashes in friction 88 come from plain whole imports in files that use the names only
qualified. Their fix is `import data/bytes as bytes`, which needs no change to the language.
CONFORMANCE D144 ("a rename is the name everywhere") is about renaming a selected member
(`import X (a as b)`), not about the module alias. Reading it as the alias's rule is how our
draft issue and the 0073 brief came to believe `as` opens names bare.

A stale compiler caused the conflicting reports: chatg's `target/seed-up` (2026-12-23 21:00)
refuses every new-library qualified name, under plain imports and `as` alike ("unknown name
bytes/len-i64"), so it resolves against the library before the rename.

## r2. The `hiding` count

At `078988572`, `packages/stdlib` has 1,083 `import M hiding (...)` lines in 346 files; at
`e5cec2255` it had 6 in 5 files. Across the whole tree: 4,857 in 1,656 files, against 55 in
54. Method: `git grep -E -c '^import [a-z0-9/-]+ hiding'` over `*.cinch` at each commit. The
modules most often hidden from: `data/string` 232, `data/option` 217, `data/result` 209,
`data/bytes` 126, `data/nat` 107. (The draft issue's figure of 555 on `data/string` does not
reproduce with this method; 232 does.)

## r3. Names opened against names used, in the standard library

Over 3,327 whole-module imports (plain or `hiding`) in `packages/stdlib`:

| per import | median | mean | 90th percentile |
| --- | --- | --- | --- |
| names opened bare | 28 | 134 | 973 |
| names used bare (upper bound) | 1 | 4.4 | 10 |
| names used under the qualifier | 0 | 0.2 | 1 |
| share of opened names used bare | 6% | 10% | 33% |

- r3a. Per file (503 files with at least one whole import, a median 6 of them each), the whole
  imports open a median 1,152 names bare, 90th percentile 1,494, for a median 21 used bare.
  `data/machine` alone opens 975 and is imported whole by 337 files.
- r3b. A `hiding` list hides a median 2 names (mean 4.9, 90th percentile 14) so that the file
  can use a median 1 name of that module bare (mean 2.8). The selection list that would replace
  it is about as long as the hiding list, and depends only on the file itself; the hiding list
  depends on what every other whole-imported module exports, so a library that adds a name can
  break a file that never mentions it.
- r3c. 685 whole imports use no surface name bare; they are the candidates for `as`, or are
  kept for an operator or instance (d3).
- r3d. The library already writes the qualified-only form: 902 `import M as m` lines, which use
  a median 1 name under the qualifier. 315 file and module pairs import the same module twice,
  once whole for bare names and once `as` for qualified ones (`crypto/ml-dsa` with `data/bytes`
  and `data/nat`).
- r3e. The compiler tree is far more explicit: 2,588 selections and 1,099 `as` imports against
  484 whole imports, 63 of them with `hiding`.

## r4. Compile cost of a whole-module import on Stage 3

Probe, chatg, 2026-12-24: the same bare Stage 3 at `078988572`. Each file was built five times
by `cinch-project --opt 0`, each time with an empty compile cache. The figures are the wall
time and the compiler's peak resident memory. The machine was busy (other lanes' builds), so
the times are preliminary and only good to about a second.

| file | wall, median (min) | peak memory, median |
| --- | --- | --- |
| no import, `main = 0` | 4.76 s (4.23) | 1,080 MB |
| `import data/machine` (975 names, whole) | 5.27 s (4.29) | 1,080 MB |
| `import data/machine as machine` | 4.59 s (3.82) | 1,080 MB |

- r4a. Opening 975 names bare costs nothing measurable over the alias form, and nothing over no
  import at all: the memory is the same to the megabyte, and the times overlap. Both forms load
  the same interface. The reference says "every unconditional import loads the target module",
  and the selection, the alias and `hiding` only decide which names enter scope.
- r4b. What does cost is a library module that is not already in the prebuilt library object.
  It is compiled from source on the first build, whichever import form names it. A file
  importing twelve large modules whole, and the same twelve `as`, both took about 12.5 s and
  1,100 MB. Both then stopped at the same place, a refusal inside one of the modules pulled
  in: `data/time/weekday` (reached through `text/time/duration`), "bootstrap.check:72:27:
  unknown type i.algebra$2farithmetic$2eInRange". That is a separate matter, reported to the
  hub; it does not bear on the import form.

So nothing in compile time or memory argues for either form. The case for qualified imports
rests on namespaces alone.

## What this means for the two decisions

- a. **0073 is not a language change.** The qualified-only import exists, spelled `import X as
  x`, on both compilers and in the reference (r1). It has no compile-time cost against a whole
  import, and no saving either (r4). 0073 is dropped (the hub, 2026-12-24). What is left
  upstream is friction 90, a seed and Stage 3 disagreement over the full path under an alias,
  and the held question in held/issue-qualified-imports.md: whether a duplicate name could be
  refused where it is used bare rather than at the import line.
- b. **For our ports' convention:** each module a file reaches through its qualifier is
  imported `as` its short name. The few names a file wants bare come from a selection list
  (`import data/core (Ok, Err)`), never from a whole import. r3 says what that costs: a
  selection list is about as long as the `hiding` list it replaces (median 1 name used against
  2 hidden), it depends only on the file itself, and no other library's new export can break
  it. The one thing a check should not demand is the full path under an alias
  (`data/bytes/len`), since the seed refuses it (friction 90).
