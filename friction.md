# Friction log

What made getting started with Cinch less predictable than its materials promised, each
with a specific change. It is about Cinch, not any one port: every port and the bindings add
to it, and items are cited by number, so a number is never reused or moved. This log is about the compiler users install, the self-hosted
Stage 3 (`compiler/`, built by upstream's bootstrap ladder; the private runner's `infra/stage3.py`). The items
found with the Rust seed are parked in [friction-rust-seed.md](friction-rust-seed.md);
the documentation, website and standard-library ones are carried here, since they hold
whichever compiler runs, each with its seed-log number. The seed log's compiler items join
this one only once they reproduce on Stage 3.

**Numbers taken.** A number is taken when the hub gives it, before its entry is written; ask
the hub for the next one rather than taking a gap.

- a. 57 to 59: held items.
- b. 60: committed (a redeclared intrinsic).
- c. 61: inflate's grow leak (compression).
- d. 62 to 64: the verifier's (the UTF-8 validator not exported, `decreases` refusing an
  `i + w` step, `nat/to-i64` evidence).
- e. 65: a refinement alias indexed by `Nat` (the FlatBuffers proof session); not a defect.
- f. 66: table invariants as refinements (DEFLATE).
- g. 67: SIMD lanes (ML-DSA).
- h. 68 and 69: `cinch pkg` (Stage 3's cinch-project does not search `vendor/`; the seed
  expects compiled package objects).
- i. 70 to 79: the trust-base session's block; 70 to 75 written (the trust base,
  held/trust-base.md, and 75 from 70's tests).
- j. 80: reserved.
- k. 81: a redeclared runtime intrinsic does I/O with no effect in any type (the effects
  audit).
- l. 82 and 83: the cinch-ports kit's effects check (the interface it reads).
- m. 84: a fact a tail-recursive loop proves cannot leave it (FlatBuffers).
- n. 85: a `case decide` in one match arm breaks the arms after it (FlatBuffers).
- o. 86: upstream's codemod outside upstream's tree (cinch-parquet).
- p. 87: a `prim`'s row does not cover its `uses` rows (the effects audit).
- q. 88: two imports exporting one short name, refused at the import line (cinch-postgres).
- r. 89: no tactic proves a three-term wrapping-add identity (compression's checksum lemmas).
- s. 90: under `import X as Y`, the seed refuses X's full path as a qualifier and Stage 3
  accepts it (workspace imports).
- t. 91: an imported indexed type alias (`InRange`) is unknown to Stage 3 (workspace imports).
- u. 94: a store into a Bytes in a loop re-checks the object's header each pass (compression's
  inflate).
- v. 98: a type and a constructor cannot share a name (ML-DSA).
- w. The rest from 95: free; the hub gives the next.

1. **`process/args` documents a call shape its type refuses.** Its doc comment in
    `packages/stdlib/effect/process.cinch` and the generated library page say "call it
    as `process/args ()`", but its type is `[IO] Result process/Error (List String)`, a
    value. `process/args ()` fails with ``cannot apply a value of type [IO] Result
    process/Error (List String)``. *Change:* a one-line fix to the doc comment.
    (Seed log item 15.)
    *On 078988572, 2026-12-23:* fixed by our patch (docs/0008), open upstream. tests/friction/01 is refused: "expected (->), found Result"; the doc comment still gives `process/args ()`.
2. **`string/substring-index` does not say which argument is the needle.** Its type
    is `String -> String -> Option Nat`, with no doc comment. We passed the haystack first,
    and every gold case failed because the driver could not parse its own command line.
    *Change:* name the parameters in the signature, `(needle: String) -> (text: String)
    -> ...`, which Cinch's syntax allows, or add a doc comment; a check over the
    standard library could require one for every function whose parameters share a type.

**Linking Rust**
    (Seed log item 16.)
    *On 078988572, 2026-12-23:* fixed by our patch (docs/0009), open upstream. Not probed by a case; the signature still names no needle.
3. **How to bound an `I64` position for a multi-byte load is not written down, and the
    obvious forms fail.** `bytes/load-le32-at` demands `0 <= i, i + 4 <= bytes/len-i64 b`.
    Branch facts in `I64` (`i <= wrapping-sub-i64 (bytes/len-i64 b) 4`, three spellings
    tried) do not discharge it, and `case decide (i + 4 <= bytes/len-i64 b)` is refused:
    "runtime arithmetic needs an actual checked mathematical implementation before it can
    appear in a dependent type or refinement fact". The form that works is the standard
    library's own, found only by reading `data/bytes`: `if 0 <= i && 4 <= n then (if
    nat/from-i64 i <= n - 4 then ... bytes/load-le32-at b i ...)` with `n = bytes/len b`.
    The refusal and the forms that fail were seen on the seed and are to be rechecked on
    Stage 3; the missing page holds whichever compiler runs. *Change:* show that form in
    reference 06 beside the branch-fact rules, and have the refusal suggest it.
    (Seed log item 30.)
    *On 078988572, 2026-12-23:* open. tests/friction/03 is refused: "no evidence for `(i + 4) <= (data/bytes.len b)`"; reference/06 shows no bound form. stage3/0013 makes the case compile.
4. **The website's install gives a different compiler from the one the docs describe.**
    https://cinch.systems/downloads/ installs "the latest checked Stage 3 nightly" (the
    self-hosted compiler) with `curl ... install.sh | sh`. The documentation says its
    chapters track the Rust compiler in `seed/`, and reference 16
    (https://cinch.systems/reference/16-support-and-roadmap/) lists features that exist only
    there (`cinch cxx`, `build --shared`, the REPL, `cinch watch`, `cinch pkg`, the JIT), some
    of which the homepage advertises. Building from source is given two ways that differ:
    `tooling/bootstrap.sh check` on the downloads page, `cargo build --manifest-path
    seed/Cargo.toml` in tutorial 01, which also assumes a checkout that install.sh does not
    make. The install's SHA-256 is served from the same host as the binary, so it catches a
    bad download, not a bad host. The cost is real: following tutorial 01, this project
    built and measured the seed for its first weeks, and patched it, before finding that
    users get Stage 3 with an optimiser of its own. *Here:* we build Stage 3 from source
    with upstream's ladder on the VM (the private runner's `infra/stage3.py`). *Change:* say on the downloads
    page and in tutorial 01 which compiler users get and which chapters do not apply to
    it; one build-from-source route; a signature from a key published elsewhere.
    (Seed log item 36.)
    *Upstream issues:* [iand675/cinch#387](https://github.com/iand675/cinch/issues/387) (open, related): the nightly lacks the library and runtime files; [iand675/cinch#347](https://github.com/iand675/cinch/issues/347) (closed, related): chapter 1's commands against the installed compiler's.
    *On 078988572, 2026-12-23:* open, partly fixed upstream: one build route, and the docs say they track the current compiler. No chapter list and no signed checksum.
5. **Counts, versions and syntax disagree between pages.** The homepage says 22 tutorial
    and 29 reference chapters; the documentation index says 24 and 31, and its navigation
    lists 25 and 33. Clang is required at 20 (downloads), 19 or later (reference 19, for
    WebAssembly) and at no stated version (tutorial 01). The homepage writes a refinement as
    `refine (pct :: Int) with ...`, reference 06 as `{ x: T | P }`. The homepage says "no
    libc needed" on Linux and macOS; the downloads page says the macOS binaries use system
    libraries. *Change:* generate the counts and the clang version from one source; one
    refinement syntax on the homepage, the reference's.
    (Seed log item 37.)
    *Upstream issues:* [iand675/cinch#336](https://github.com/iand675/cinch/issues/336) (closed, related): another such disagreement.
    *On 078988572, 2026-12-23:* open. Counts, the clang version, the refinement syntax and the libc claim still disagree between pages.
6. **What the proof system can do is stated three ways.** Reference 06 lists "broader proof
    automation ... a tactic surface" as Coming soon; reference 16 and tutorial 25 document a
    tactic surface as current. Tutorial 25 shows `&&` in proof statements, which our pin
    refuses over machine-integer prims (item 32). `bv_decide`'s 64-bit multiplication limit
    (item 31) is stated nowhere. *Change:* one status per feature, and the limits of each
    tactic beside its description.
    (Seed log item 38.)
    *On 078988572, 2026-12-23:* open. reference/06 still says "coming soon" where reference/16 says current; the `bv_decide` limit is unstated.
7. **No page says what type a position should have.** Reference 05
    (https://cinch.systems/reference/05-numbers-and-primitives/) lists `Usize` for "sizes,
    indices, pointer offsets", while `bytes/get` takes `Nat` and tutorial 13 uses `Fin n` or a
    refined `Nat`. Reference 05 says `Nat` is a tagged immediate, but no page prices it
    against `I64` (item 29: 0.16 against 0.07 s on our reader) or shows how to bound an
    `I64` position for a multi-byte load (item 30). *Change:* a short section in reference
    05 on choosing a position type, with the cost and the bound idiom for each.
    (Seed log item 39.)
    *On 078988572, 2026-12-23:* open. reference/05 is unchanged; no page says what type a position should have.
8. **No page says what a machine needs to build Stage 3.** `tooling/README.md` gives
    `CINCH_HEAP_LIMIT=2G tooling/bootstrap.sh check -j 2` as an example and nothing else:
    no minimum memory, cores or time. On our VM (4 cores, 7.9 GB, `-j 3`) a cold build of
    main `d7a1b47e4` took 36 minutes, and its peak was 6.9 GB, in stage 0, the cargo
    build of the Rust seed, within 1 GB of the machine; the self-hosted stages peaked at
    3.2, 2.0 and 1.9 GB. *Change:* state a minimum (8 GB is the floor these figures
    suggest, 12 GB comfortable) and the time to expect, beside the build command.
    *On 078988572, 2026-12-23:* open. tooling/README.md gives the build command with no memory, cores or time.
9. **A precondition that calls a region-polymorphic function is refused as ill-sorted.**
    Five lines reproduce it:

    ```
    data Box (s: Region) = { count: I64 }
    len: forall {s: Region}. Box s -> I64
    len b = b.count
    get: forall {s: Region}. (0 <= i, i < len b) => (b: Box s) -> (i: I64) -> I64
    get b i = i
    ```

    Stage 3 reports "type mismatch: expected Int, found I64" at `len b`, then "ill-sorted
    proof predicate"; the seed accepts it. With `Box` not indexed by a region, or with the
    bound a plain `I64` argument, Stage 3 accepts it too, so the region instantiation
    inside a proof predicate is what goes wrong: the call's result seems to be read at the
    default `Int` sort. Every proved view in `arrow/buf.cinch` has this shape (the bound is
    `int-slots-len rd` on an `IntSlots s`), so none of them checks on Stage 3.
    It is six gaps in a row, found one at a time on main `f62aebdfa`:
    a. A call's `I64` result is converted at the predicate's `Int` sort and refused (this
       message), because the signature reader declines an arrow under `forall`.
    b. Converted some other way, the call meets solver arithmetic with no reading for an
       applied function, and
    c. the scheme closure check, which admits a global inside an index only for `Bisim`.
       The plain arrow avoids both by becoming an opaque application, `fn:len b`.
       *Patch:* `stage3/0003` gives the quantified signature the same form, which
       settles a to c: the declaration checks.
    d. Independent of regions: `if 2 < len b then get b 2` is refused whenever `len`
       returns `I64`, though the seed accepts it. The guard's reader admits a call only
       through a strictness check that needs the function's retained source, which type
       inference does not have, and whose scheme must equal the use's, which a region
       instantiation never does. *Patch:* `stage3/0009` reads a pure call to a
       defined value as the precondition's `fn:` application (a branch runs only after
       the call returned, and the reading is identity, never the body).
    e. A module exporting such a function is refused at export ("missing defining
       nominal contract: fn:lib/box.len"), on stock Stage 3 too, region or not: the
       exporter takes the `fn:` head for a type. `held/0010` skips it.
    f. With e passed, every module that imports the signature is refused: "resolved
       predicate needs checked mathematical operands", at a column of the imported
       signature, pinned to line 1 of the importer's file. A predicate may call only a
       *measure*, which an interface exports with its body for the client to unfold;
       an opaque `I64` call has no such body. Accepting it needs an interface entry for
       a function referenced by identity alone, through export, the loader's validation
       and the predicate qualifier: a format decision for upstream, not a small patch.
       Not done. Arrow no longer meets it: its proved reads stay in `arrow/buf`, and
       other modules read through checked readers (friction 15).
    The unproven-precondition message names the obligation and the call's position, but
    not whose precondition it is or where it is declared.
    *Change:* instantiate the region before sorting the predicate; until then the
    reduction above is the report.
    *On 078988572, 2026-12-23:* open. tests/friction/09: a is refused "ill-formed function proof contract", d "no evidence for `2 < (fn:Main.len b)`", e "missing defining nominal contract". stage3/0003 and 0009 answer a to d, held/0010 e.
10. **The documented project layout cannot be built by the compiler users install.**
    Reference 01 and learn 08 say an import resolves to a file beside the entry, then
    `vendor/`, then the standard library, and upstream's own packages are laid out that
    way under a `package.toml`. Stage 3, which install.sh gives, resolves an import only
    from the one `--interfaces` package on its command line: a sibling module is "missing
    source module or checked interface", with or without `package.toml`, which it reads
    only for compile-time rules. A module's interfaces can be emitted on their own, but
    not joined with the standard library's into one package; upstream does that join in
    its Rust bootstrap tool, for the compiler's modules only, and `cinch pkg` is
    seed-only. So a user of the nightly can build single-file programs only. Stage 3's
    `test` and `bench` runners, which the site never shows, have the same limit.
    Upstream's own tests do run multi-module programs on Stage 3, through the Rust
    `cinch-bootstrap` crate (`module_build` with `pack_interfaces`), which ships no
    command for it. *Change:* say so on the downloads page; give Stage 3 the lookup the
    docs describe, or expose that crate's project build as a command.
    *Upstream issues:* [iand675/cinch#347](https://github.com/iand675/cinch/issues/347) (closed, related): closed by #359, whose bundle function in learn/08 builds a program of several files from one input.
    *On 078988572, 2026-12-24:* open (bare Stage 3, cincha). tests/friction/cli/check.sh: the build exits 4, and its `prog.ll.diagnostics` says "missing source module or checked interface: lib" at `import lib`, with or without `package.toml`; the same command builds and runs a single-file program (exit 7, its value). The runtime archive is the one `base-objects.json` names (`runtime_archive`). reference/01 still describes the lookup beside the entry.
11. **A module's object refusal names no symbol.** Stage 3 refused a FlatBuffers module
    with "bootstrap.object: source and provider symbols collide", for any of three
    different causes, with no symbol, definition or line. *Patch:* `stage3/0001`,
    which names the cause, the symbol and the definition it came from.
    *On 078988572, 2026-12-23:* fixed by our patch (stage3/0001), open upstream. The object pass says "source and provider symbols collide" and names no symbol.
12. **A library module whose proof mentions an imported function cannot be built.**
    The proof brings the imported body into the module so it can be unfolded, and Stage 3
    then publishes that function as the module's own, which the object pass refuses
    ("unit lib/a.sub-of is already provided by the library object", with 0001). The seed
    builds the same program. This stopped every cinch-flatbuffers program, whose reader
    proves facts about the builder's `abs-of`. *Patch:* `stage3/0002`, with an
    eight-line reproducer.
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): the seed builds the program and Stage 3 refuses it, a gap that list is for; [iand675/cinch#43](https://github.com/iand675/cinch/issues/43) (open, related): imported names in proofs, for two proofs of upstream's own; not run with 0002.
    *On 078988572, 2026-12-23:* fixed by our patch (stage3/0002), open upstream. tests/friction/12 is refused at the object pass with the collision of 11.
13. **A reserved word used as a name is never called reserved.** `own`, `proof` and the
    rest of the reference's keyword table (`reference/02-lexical-structure.md`, "Identifiers
    and keywords") cannot name a binding or a signature method, which is a reasonable rule;
    the trouble is that no message says so. As a top-level name, Stage 3 gives the line and
    the declaration ("the parser cannot model this declaration: own: Int -> Int"); as a
    method, only the line, with a message about elaboration ("source signature member needs
    checked default or declaration elaboration"). The seed gives line, column and token
    ("expected a name, found Own"), and for `proof` blames a modifier ("modifiers on
    signature methods are not supported"). Neither names the word as reserved, so the
    reader goes looking for a syntax error that is not there. A record field named `own`
    is accepted, as are contextual keywords (`table`) as method names, so the rule is not
    uniform either. The table itself is easy to find; the error does not point to it.
    Our own patch 0003 hit it: a binder named `own` stopped stage 1 at 1632:6.
    cinch-protobuf hit it too: a binding named `own` cost a build.
    *Alternatives:* a parser diagnostic "`own` is a reserved keyword and cannot name a
    binding (reference/02, Identifiers and keywords)" at the token's line and column, in
    both the seed's and Stage 3's parsers; until then, the reference's keyword section
    could quote the messages each compiler gives, so a search for the message finds it.
    The table also disagrees with the lexer both compilers share: the lexer reserves `try`
    and `catch`, which the table omits, and reads `to` and `target` as names, which it
    lists. And the retired forms make more words unusable at a declaration's start
    (`record`, `when`, `using`, `contract` and others), with `target` alone refused as
    the retired `target rewrite`. *Patch:* `stage3/0004` names the word at its
    line and column, with the reference's anchor; `0006` makes `target` alone a name;
    docs `0003` sets the table to what the lexer reads and lists the retired words, and
    docs `0010` explains early, in learn 03, why keywords are reserved.
    *Upstream issues:* [iand675/cinch#301](https://github.com/iand675/cinch/issues/301) (open, related): asks for one documented split of reserved and contextual words.
    *On 078988572, 2026-12-23:* fixed by our patch (stage3/0004, 0006; docs/0003, 0010), open upstream. tests/friction/13: `own` gives "cannot model this declaration", a method named `own` "needs checked default", and `target` alone "`target rewrite` is retired".
14. **A Stage 3 diagnostic gives the phase where the file name goes.** The seed writes
    `cinch: main.cinch: 3:3: ...`; Stage 3 writes `bootstrap.check:6:14: type mismatch ...`.
    In a multi-module build, upstream's build crate prefixes a library module's errors
    with the module (`lib/bump:`) and an entry's with "the entry did not compile", so
    the position can always be found, but no line reads `lib/bump.cinch:6:14`, the form
    editors and terminals make into a link. Two later phases lose the position: the
    object pass's refusal (friction 11) has none, and the closure refusal is pinned at
    `1:1`. An exact `path:line:col` matters most to an AI agent working the code: with it,
    the agent opens one line; without it, it searches a large tree for a short string,
    which costs time and can land on the wrong match (a module name such as `lib/bump`
    can be a file or a directory, and `bootstrap.check` is not a place at all). The same
    holds for a message that refers to documentation: patch 0004 names the reference
    file and its anchor, not a section to look for. *Alternative:* put the source path
    in the diagnostic's first field, as the seed does, and carry the declaration's span
    into the closure and object refusals. *Patch:* `stage3/0007` (a single file)
    and `0008` (modules, through the crate): every positioned line ends with
    `(in file:line:col)`, and our driver names the real entry file.
    *On 078988572, 2026-12-23:* fixed upstream in part (commit to find): every message ends "(in path:line:col)" (compiler/cinch/report.cinch). The object pass still gives no position.

15. **A precondition crosses a module boundary only over a built-in measure.** Upstream's
    packages state 878 preconditions and none calls a function of their own: the bounds are
    `bytes/len`, `bytes/len-i64`, `string/length` and arguments. On Stage 3 at `f62aebdfa`
    every other form we tried stops somewhere: an `I64` length is opaque, refused at export
    and then at import (friction 9, e and f); a `Nat` measure that projects a field, or
    matches on one, is refused at export ("source nominal projection requires a local
    proof context"); a region-quantified measure is refused at its own declaration
    ("function precondition has no checked argument scope"). The `I64` twin upstream pairs
    with a measure (`bytes/len-i64: (b: Bytes) -> { r: I64 | 0 <= r && r == bytes/len b }`)
    is a trusted foreign import; written in Cinch, neither compiler proves the equality,
    as neither unfolds a measure's body, and the seed does not carry a field's refinement
    through a projection. The seed accepts the measure forms across modules. Nothing in
    the docs says any of this. *Here:* `arrow/buf` keeps its proved reads (`int-slot-at`
    and the rest) to itself and exports checked readers (`int-slot-of` and the rest, `None`
    out of range or null) and the kernel (`sum-int-view`), which proves its reads where
    they are defined. *Alternatives:* a reference paragraph on what an exported contract
    may mention; an interface entry for a function by identity (friction 9, f).
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): the seed accepts the measure forms; [iand675/cinch#302](https://github.com/iand675/cinch/issues/302) (open, related): an exported scheme that cannot be read back.
    *On 078988572, 2026-12-23:* open. tests/friction/15: a is refused "source nominal projection requires a local proof context", b "function precondition has no checked argument scope".
16. **A `let`-bound lambda that converts its result does not compile on Stage 3.**
    `let g = \k -> u8-to-i64 (h8 k) in g at` is refused with "typed core contains an
    unresolved scheme or error term: ... a clause body is not scoped", at `1:1`; the same
    lambda returning the `U8`, converted at its use, compiles, as do lambdas passed as
    arguments. The seed accepts it; `--check` accepts it too, and only a full build
    refuses it. *Here:* `be32` in `arrow/endian` converts at each use.
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): the seed accepts it.
    *On 078988572, 2026-12-23:* open. tests/friction/16 is refused at 1:1: "a clause body is not scoped".
17. **The `Foreign` effect has three forms, and none works across modules on Stage 3.**
    Learn chapter 20 names a boundary, `[Foreign Clock, IO]`, and says a foreign import
    needs one of `IO`, `Global`, `Blocking`, `Fail`, `Reentrant` or `ThreadAffine`;
    upstream's packages write a bare `[Foreign, IO]` (119 of 800 imports) and never a
    name. On Stage 3 the bare form is refused in a single file, upstream's own OpenGL line
    included ("global declaration environment is not closed: a global scheme is
    ill-formed", at `1:1`); a named boundary compiles but cannot be imported ("resolved
    effect label has an unknown identity or region"); and a boundary named like a type,
    as ours was (`Foreign Codec`), is read as that type and refused as "a region identity
    cannot be used as a value type". The seed accepted our named form. *Here:*
    `arrow/compress` declares `[IO]`, the standard library's form for a foreign import that
    names no boundary (`effect/clock`). `[IO r]`, which both compilers also accept, upstream
    calls legacy, and it left upstream's compiler on 2026-12-21 (`df9366bb9`); Arrow and
    FlatBuffers write `[IO]` throughout.
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): the seed accepts the named form.
    *On 078988572, 2026-12-23:* open. tests/friction/17: a bare `[Foreign, IO]` gives "a global scheme is ill-formed"; the named boundary imported gives "cannot parse imported scheme".
18. **A comparison passed as a value once failed in lowering.** `opt-eq eq-i64 ...` in
    `arrow/integration` was refused by Stage 3's runtime lowering ("foreign call must
    supply every checked ABI argument: ... eq-i64"); wrapped as `(\x y -> eq-i64 x y)` it
    compiles. The same call in a small library module compiles either way, so this is
    recorded, not reduced.
    *On 078988572, 2026-12-23:* not probed: the entry was never reduced to a case.
19. **A branch fact on a field is not evidence** (seed log 11), on Stage 3 too: under
    `if b.count < 0 then ... else`, the obligation `0 <= b.count` stays open. Binding the
    field to a local first works.
    Met again as a measure: `#[decreases(n - br.bc)]` on a bit reader's record is refused
    ("could not prove ... decreases"), and the same loop over the fields as parameters
    (`#[decreases(n - bc)]`) is proved. A call in a measure (`bytes/len-i64 src - at`) is
    refused as an invalid measure; the guard-derived measure covers that case.
    cinch-compression's parser proof set, Stage 3 with the series.
    *On 078988572, 2026-12-23:* open. tests/friction/19 is refused: "no evidence for `0 <= #dependent-argument`" under the field's branch. docs/0005 documents the workaround. The measure form was not probed.
20. **`+` on `I64` reports a missing instance** (seed log 23), on Stage 3 too: "dictionary
    instance resolution failed: no instance for Add I64". `wrapping-add-i64` is the form
    that compiles.
    *On 078988572, 2026-12-23:* open. tests/friction/20 is refused "no instance for Add I64", and the message names no wrapping instance.

21. **A program built of modules calls the standard library's primitives out of line.**
    Stage 3 compiles one module at a time, and each call into the prebuilt library object,
    `wrapping-add-i64` included, stays an external call: Arrow's proved column sum ran at
    9.3 ns a slot against pyarrow's 0.4, with 344 calls into `prim/machine` in the
    executable. Upstream gives its own optimised build the library's scalar implementations
    as bitcode at each call site (`CINCH_SCALAR_IMPORTS=1`, since `1f5110689`), but only
    through a constructor a program's build cannot reach. *Patch:* `stage3/0011`,
    `Base::import_scalars`; `cinch-project` uses it at `--opt` 1 or more. With it the same
    sum runs at 0.5 ns a slot. Calls between a program's own modules are friction 22.
    *Upstream issues:* [iand675/cinch#161](https://github.com/iand675/cinch/issues/161) (open, related): imported bodies loaded where they pay.
    *On 078988572, 2026-12-23:* fixed by our patch (stage3/0011), open upstream. Not probed by a case.
22. **Calls between a program's own modules stay out of line, and plain ThinLTO keeps most
    of them.** Upstream builds nothing with link-time optimisation, and its program build
    (the `cinch-bootstrap` crate) takes clang and link flags but chooses none, so a reader
    split across modules pays a call for every accessor: cinch-flatbuffers' reader bench,
    whose loads are in `flatbuffers/build` and whose accessors are in `flatbuffers/read`,
    ran in 0.17 s against the Rust `flatbuffers` crate's 0.03. ThinLTO at LLVM's default
    limits took it to 0.13 s: a module exports a small wrapper (`load-scalar.lent`) that
    forwards to a private body with its cold paths, and the body is over the default
    import limit (100 instructions), so each load stayed a call with seven saved
    registers. With the import limit and inline threshold at 2000 it runs in 0.06 s, the
    same build time (3.5 s) and a binary 0.5% larger; the import limit alone gives 0.08.
    *Here:* `cinch-project` links with ThinLTO at `--opt` 2 or more, those limits, lld and
    `-no-pie` (the library object is not position-independent); `--no-lto` measures
    without. Every result is the same: Arrow's gold files 91/91, FlatBuffers 51/51.
    *Change:* the crate could offer the same as its program build's default at `-O2`.
    *Upstream issues:* [iand675/cinch#161](https://github.com/iand675/cinch/issues/161) (open, related): the same.
    *On 078988572, 2026-12-23:* open. Not probed by a case; no link-time optimisation flag in the bootstrap's object build.
23. **An `I64` bound written with a wrapping step is not read as arithmetic.** A word load
    states its precondition in `I64` (`i + 4 <= bytes/len-i64 b`), but `+` and `-` on
    `I64` have no instance (friction 20) and the checker does not read the
    `wrapping-add-i64` and `wrapping-sub-i64` that compile, so the plain guard
    `if 0 <= i && i <= wrapping-sub-i64 n 4` is refused. The standard library's own form
    goes through `Nat` (`nat/from-i64 i <= n - 4`), and pays a tag, a conversion and a
    `Nat` compare on every load. *Patch:* `stage3/0013` reads a wrapping step as
    exact where the facts prove its value stays in range, and nowhere else.
    `compiler/0013` is its seed half, with the same answers, so the bound
    compiles on both compilers. cinch-flatbuffers' `u32` load takes the `I64` bound with
    them: 24% fewer instructions in its Stage 3 reader bench, 0.06 s to 0.05 s (Rust 0.03).
    *On 078988572, 2026-12-23:* fixed by our patch (stage3/0013, compiler/0013), open upstream. tests/friction/23: the three cases that should compile are refused "no evidence for `(i + 4) <= (data/bytes.len b)`"; the four that should be refused are.

24. **A foreign import is not a value.** Passing one to a function
    (`foreign-sum raw-arrow-rs-sum path`, with `foreign-sum` applying it) stops Stage 3 with
    "foreign call must supply every checked ABI argument ... actual []": a foreign import is
    called only where it is named, with every argument. The message names the import and
    the arguments it expected, but not the rule, and the language guide does not say a
    foreign import is not first-class. *Workaround:* one wrapper per import
    (`compare.cinch`). *Alternative:* the guide's foreign-import section states it, and the
    message says "a foreign import cannot be passed as a value; wrap it in a function".
    *On 078988572, 2026-12-23:* open. tests/friction/24 is refused "effect row type mismatch: expected {}, found {(Foreign ?3)}", which does not say a foreign import is not a value.

25. **`cinch_` is reserved for foreign export symbols, and nothing says so.** Exporting
    `cinch_arrow_sum` stops Stage 3 with "reserved foreign export symbol", naming no rule;
    `compiler/cinch/foreign.cinch` reserves `llvm.`, `cinch.` and `cinch_`, all but
    `cinch_export_`. Neither reference/15's foreign-export section nor learn/20 mentions
    it. *Workaround:* `cmp_cinch_arrow_sum`. *Alternative:* the reference lists the
    reserved prefixes, and the message names them and the `cinch_export_` escape.
    *On 078988572, 2026-12-23:* open. tests/friction/25 is refused "reserved foreign export symbol", naming no escape.
26. **CONFORMANCE.md D65 says an export program "may be linked as a library", and nothing
    links one.** Stage 3's CLI and the bootstrap crate's pass link executables only, no
    document says what a C caller must set up, and the runtime's `cinch_reclaim_enable`
    says "the code generator's global constructor calls it" while Stage 3 calls it from
    the generated `main`, which a library lacks. Nor can the output be a shared library
    by ordinary means: symbol names carry `@`, which ELF linkers read as versions, and
    the standard library object's apply stubs hold absolute pointers in `.text` (item 28).
    *Workaround:* `cinch-project --lib` (cinch-bindings' project/README.md).
    *Alternative:* a library output in the build, its caller's rule in reference/15, and
    the four changes cinch-bindings' docs/cross-language.md ("Library mode on Stage 3") proposes.
    *Upstream issues:* [iand675/cinch#379](https://github.com/iand675/cinch/issues/379) (open, related): a program with a `main` whose C code calls an export on another thread; a library with no `main` is not exposed.
    *On 078988572, 2026-12-23:* open. CONFORMANCE.md D65 and runtime-ir/plan.cinch are unchanged. stage3/0036 enables reclamation on load.
27. **`cinch build --shared` is documented as the way to build a library, and the compiler
    users install has no such option.** reference/01's command table and reference/15
    ("produces a shared library without requiring `main`") state it without a qualifier,
    as does examples/cxx/exports/README.md; only reference/16's support table says "Rust
    seed only ... the self-hosted driver does not implement these yet". *Workaround:*
    `cinch-project --lib` and `--route`. *Alternative:* the same qualifier beside the
    option in reference/01 and reference/15, until Stage 3 has it.
    *Upstream issues:* [iand675/cinch#306](https://github.com/iand675/cinch/issues/306) (open, same request): its task 3 asks for the option this entry lacks.
    *On 078988572, 2026-12-24:* open (bare Stage 3, cincha). tests/friction/cli/check.sh: `build --shared` exits 1 with no message; `-C shared` is accepted and dropped, the build ending "runtime entry has no main definition" (exit 5), as it does with no option. At the pin, reference/01's option table (`--shared` / `-C shared`) and reference/15 still state it without a qualifier, as do reference/32 (`cinch watch build --shared`) and examples/cxx/exports/README.md; reference/16 alone says "Rust seed only".
28. **The standard library object makes every library carry text relocations, and no
    option builds it without them.** The object Stage 3 links is the pinned
    library-provider seed's (`compiler/pins/library-provider.lock.json`); each of its
    10,415 apply stubs has prefix data in code holding the absolute address of its
    tail-call twin, an `R_X86_64_64` in `.text`. A shared library then needs `-z notext`,
    loads only where text relocations are allowed, and a static one cannot link into a
    position-independent executable (Rust's default) without the same flag. The seed's
    codegen drops the prefix for `--shared` (`tail_apply`), but `emit-object`, which
    builds the provider's object, refuses `--shared`. *Workaround:* cinch-project links a
    copy compiled from the object's own `library.ll` with the prefix words zero, which
    every reader treats as "no twin" (cinch-bindings' project/README.md, "Library mode"). *Alternative:*
    the provider also emits a position-independent object without the prefix (or with a
    stub-relative offset), for a library build to link.
    *On 078988572, 2026-12-23:* open. tests/friction/cli/check.sh counts 10,423 `R_X86_64_64` relocations in the `.rela.text` sections of library.o.
29. **reference/15 admits `Bytes` and `#[repr(transparent)]` records at the foreign boundary,
    and Stage 3 refuses both.** Its table of admitted types lists `Bytes` and the three
    layout attributes; `foreign import ccall "f" f: Bytes -> [IO] I64` stops with "Bytes has
    no C representation at the foreign boundary", a `String` the same, and a
    `#[repr(transparent)]` record of one `I64` "has no C representation" too.
    `compiler/cinch/foreign.cinch` (`parameter-for`) admits machine scalars, `Unit`,
    recorded aggregates, `opaque type`s and the pointer types, and refuses `Bytes`, `String`
    and `Int` by name. *Here:* the routes pass text as an `opaque type` view made from
    `bytes-data` and `bytes/len-i64` (cinch-bindings' project/README.md, "Calling Rust and Python"). *Alternative:* the table
    says what Stage 3 admits, or Stage 3 admits `Bytes` as a pointer and a length, kept alive
    for the call (cinch-bindings' docs/cross-language.md).
    *On 078988572, 2026-12-23:* open. tests/friction/29 is refused "Bytes has no C representation at the foreign boundary"; reference/15 still admits it.
30. **An `opaque type` handle must not be null, and that is found only at run time.** A
    foreign import returning an `opaque type` that returns NULL stops the process with
    "cinchruntime: a foreign boundary contract was violated: null pointer where the binding
    requires non-null", naming neither the import nor the type. reference/04 and 15 describe
    opaque types as values from across the boundary and do not say they are non-null.
    *Here:* a failed route call returns an empty handle, never null. *Alternative:* the
    reference states it, the message names the import, and a nullable opaque handle has a
    form (`MaybeNull`, as `RawPtr` has).
    *On 078988572, 2026-12-23:* probe to finish. The check's handle program is refused for its `let` ("a `let` or `where` binding must be pure") before it reaches the null handle.
31. **`with-alive` and `keep-alive` cannot be imported on Stage 3.** `foreign/managed` exports
    both, and its comment gives `with-alive buf (c-call (bytes-data buf))` as the way to keep
    bytes alive across a foreign call; a Stage 3 program importing them gets "`foreign/managed`
    has no member `keep-alive`" and "unknown name with-alive". Not reduced further. *Here:*
    the bytes are used again after the call (`release-alive` in `route/held` takes their
    length), as compare.cinch already did.
    *On 078988572, 2026-12-23:* not reproduced. tests/friction/31 imports and calls `keep-alive`, builds and runs. The library pin's move to ca54f9440 is the likely cause.

32. **A linear (`%1`) value is freed while its caller still holds it.** Stage 3 takes a
    `%1` type as proof that a value's count is one, updates it in place and frees it with no
    count test; but a caller retains what it passes and releases it when its let chain ends,
    so the count is two. reference/10 presents `%1` as the strongest ownership guarantee and
    the in-place update as safe. Found building cinch-flatbuffers' builder as a `%1` record,
    which segfaulted in `alloc.ctor`; `CINCH_RC_DEBUG=1` names it ("reference count
    operation on a freed or corrupt block"). *Change:* stage3/0015, which keeps the
    run-time count test unless uniqueness was proved; its message carries a 30-line
    reproducer. *Here:* the builder is a record of mutable buffers rather than a `%1` value.
    *Upstream issues:* [iand675/cinch#340](https://github.com/iand675/cinch/issues/340) (closed, related): the same wrong reading of `%1`, in the allocation bound; its repair (#358) leaves this one; [iand675/cinch#328](https://github.com/iand675/cinch/issues/328) (closed, related): where 340 began.
    *On 078988572, 2026-12-23:* fixed by our patch (stage3/0015), open upstream. tests/friction/32 exits 1 where 0 is wanted: the cell is freed while held.
33. **A dead binding is released at the end of its let chain, not where reference/10 says.**
    reference/10 (Automatic reference-counted reclamation) says "a dead binding releases at
    the start of its path"; on Stage 3 a caller retains an argument before each call and
    releases its own reference after the last `let`, so a value threaded through a chain of
    calls (`let b1 = f b0 in let b2 = g b1 in ...`) is retained and released once per call and
    is never unique inside the callee. In cinch-flatbuffers' builder those calls, which are
    out of line, are 41% of the instructions. *Change:* move a binding's last use into the
    call that consumes it, as the reference describes, or say in the reference what is done.
    *Upstream issues:* [iand675/cinch#339](https://github.com/iand675/cinch/issues/339) (closed, same fault): the same fault in a nested call, better described there, with the code Stage 3 emits.
    *On 078988572, 2026-12-23:* open. Not probed at run time; reference/10 still says a binding releases at the start of its path.
34. **`copyOut` cannot read a `Bytes` field through a borrow.** reference/10 gives `copyOut`
    as the way to read out of a `Ref`, for a `Copy` value; a `Bytes` field of a borrowed record
    is refused ("requires structural Copy evidence for Bytes"), and the reference names no
    other way to pass that field on borrowed. *Change:* a borrowed read of a field that is
    itself a heap value, or a line in the reference saying to match the record instead.
    *On 078988572, 2026-12-23:* open. tests/friction/34 is refused "copyOut requires structural Copy evidence for Bytes".
35. **A record nested in a `%1` record is re-allocated when it is bound.** Stage 3 stores a
    nested record's fields flat inside its owner, so `case b of B { cold = c, .. }` builds a
    new record for `c`, an allocation the source does not show. *Change:* say so in the
    reference, beside the in-place update it promises, or bind the nested record by reference.
    *On 078988572, 2026-12-23:* not probed: no case.
36. **A `RawPtr` parameter of a recursive function can reach LLVM as an `i64`.** In
    `sum-from p k i acc = ... sum-from p (k - 1) (wrapping-add-i64 i 1) (wrapping-add-i64 acc
    (u8-to-i64 (lent-u8 p i)))`, Stage 3 at `--opt 2` builds a closure for the call's
    arguments and stores `p`, a `ptr`, with `store i64`, which clang refuses ("'%arg0' defined
    with type 'ptr' but expected 'i64'"); binding the accumulated argument with `let` first
    compiles (routes/exports/route-exports.cinch). The same shape with a `BytesBuilder` in
    place of `acc` (cinch-arrow.cinch's `push-lent`) compiles. *Change:* store a pointer
    argument as a pointer, or widen it with `ptrtoint`, wherever a closure captures it.
    *On 078988572, 2026-12-23:* probe to finish. tests/friction/36 needs `RawPtr`'s parameter, an effect row on its import, and the entry's shape (the load nested in the recursive call).
37. **A name with a digit after a hyphen is refused as an undeclarable declaration.**
    `t-300: I64` and `t-300 = 300` give "the parser cannot model this declaration: t-300:
    I64", and the next symptom is a use of it: "unknown name t". The identifier rule in
    reference/02 forbids a hyphen followed by a digit, since `t-300` reads as `t - 300`, but
    neither message says so (seed log 33 found the same on the seed). Met in
    cinch-protobuf, and in cinch-parquet as `gather-32`. *Change:* name the rule in the message: "an identifier cannot have a
    digit after a hyphen (reference/02); `t-300` reads as `t - 300`".
    *On 078988572, 2026-12-23:* open. tests/friction/37 is refused "the parser cannot model this declaration: t-300: I64", naming no identifier rule.
38. **A `case` inside a `let` gets one of two layout messages, neither naming the binding.**
    With a `case` as a `let` binding's value and its alternatives at the binding's column,
    Stage 3 says "layout block must indent farther than its enclosing block at column 7",
    and the column is the binding's pattern, which the message does not say (seed log 24
    found the same on the seed). When the same `case` is an `if`'s `else` branch, the
    message is "`in` has no matching implicit `let` block", and it stays with the `case`
    in parentheses or the `in` on its own line. Indenting the alternatives past the binding,
    or moving the `case` into a helper, builds. Met in cinch-protobuf's message.cinch.
    *Change:* name the token the enclosing block starts at, and in the second form say that
    the `case` alternatives closed the `let` block.
    *On 078988572, 2026-12-23:* open. tests/friction/38 is refused, and its message does not name the binding.
39. **The installed compiler resolves the standard library from a pinned, older library,
    not from the tree's `packages/stdlib`.** At upstream `e5cec2255`, `import data/string`
    and a call to `string/from-bytes-range` give "unknown name string/from-bytes-range (name
    is not in scope ...)", though `packages/stdlib/data/string.cinch` in the same tree
    exports it. Stage 3 resolves against the library `compiler/pins/library-provider.lock.json`
    names, `00f57ec7a` (2026-12-18), and the function arrived four days later in
    `327c1f4ba`. So the source a reader sees, and the library pages built from it, list
    functions the compiler built from that tree cannot find. Met in cinch-protobuf, which
    copies the bytes and calls `string/from-bytes`. *Change:* say in the not-in-scope
    message that the name exists in the tree's source but not in the pinned library, and
    give the pin; or move the library pin with each stdlib addition.
    *On 078988572, 2026-12-23:* not reproduced. tests/friction/39 imports `text/pretty` and builds. A name not in scope still names no pin.
40. **A computed shift amount must be a `U32`, and the mismatch does not say how to get
    one.** `f x s = wrapping-shr-i64 x s`, with `s: I64`, gives "type mismatch: expected U32,
    found I64". A literal amount builds, because it takes the type `U32`. With the amount in a
    variable the fix is `wrapping-shr-i64 x (wrapping-i64-to-u32 s)`, and nothing points to
    `wrapping-i64-to-u32`. Met in cinch-parquet's RLE bit-unpacking. *Change:* when a `U32` is
    expected and an `I64` found, name the conversion, as the `nat/to-i64` message already
    does for its case.
    *On 078988572, 2026-12-23:* open. tests/friction/40 is refused "expected U32, found I64" and names no conversion.
41. **A bounds-checked load written inside a tail call's argument applies the primitive as a
    closure, allocating on every pass.** A loop over a 4 MB buffer, `direct b (wrapping-add-i64
    j 4) (wrapping-add-i64 acc (u32-to-i64 (bytes/load-le32-at b j))) (fuel - 1)` under an
    `if` that proves the bounds, takes 878 M instructions at `--opt 2` with ThinLTO. The same
    loop with the load bound first, `let w = u32-to-i64 (bytes/load-le32-at b j) in ...`, takes
    21 M, 41 times fewer (callgrind, one run each). The slow form's profile is the runtime's
    allocator and release (`rc::release_graph`, `rc::release`, `block::allocate_block`,
    `cinch_drop_slow`) around `prim/machine.wrapping-add-i64.app`: the primitive is applied as
    a closure value, with its argument built on the heap, rather than called. A one-line
    `Bytes -> I64 -> I64` helper doing the same load makes no reference-count calls, whether
    local or imported. In cinch-parquet's reader about 860 M of 3.45 G instructions per read
    are still reference-count pairs, from call shapes not yet reduced. Probe: cinch-parquet
    `scratch/friction/rc.cinch`, 30 lines. The same shape as item 36, which fails to compile
    where this one runs slowly: a recursive call whose argument nests a load. *Change:* lower
    a saturated primitive in a tail call's arguments to a direct call, as the let-bound form
    already is. *Patch:* `stage3/0041`. The cause was not the tail call. The load's witness
    lets make the checker bind `direct b (wrapping-add-i64 j 4)` and `wrapping-add-i64 acc` as
    `#argument-function` aliases. Lambda-set specialization then turned each application into
    a direct call reading the captured arguments out of the alias's closure, so both closures
    were built every pass. Its prefix fusion only took an imported partial applied at the head
    of the next call. With 0041 it also takes the checker's alias of a function of the same
    program, and finds the one application inside a strict argument. The probe's `direct`
    went from 878.0 M to 22.4 M; every nested form (the load first, last, under `I64` or
    `Nat` fuel, in a call to another function) costs what the let-bound form costs.
    *Upstream issues:* [iand675/cinch#89](https://github.com/iand675/cinch/issues/89) (open, related): one argument spine split by lets, made one call; [iand675/cinch#90](https://github.com/iand675/cinch/issues/90) (closed, related): its repair (pull request 298) covers an imported partial application only.
    *On 078988572, 2026-12-23:* open, smaller. tests/friction/41 at --opt 2: direct 678,774,954 instructions against let_bound 63,260,130, 10.7 times (41 times at e5cec2255).
    `stage3/0041` is now in main's spellings and passes upstream's gates on 078988572
    (`pr.py check 0041`, cincha, 2026-12-24); its count on main is not yet measured.
42. **The standard library's decompressors are many times slower than the Rust crates'.**
    Decompressing every page of cinch-parquet's bench file (about 40 MB out) with Cinch's
    `Text.*` codecs, against the `parquet` crate 60.2.0 in the same process, median time
    ratios on chatg: gzip 374, LZ4 (raw) 11.6, Snappy 8.4, Zstandard 6.5
    (`bench/results/2026-12-23T1404-chatg.json`, case `pages:CODEC`, preliminary). `Text.Zstd`
    also has no compressor. A port that reads compressed data inherits these ratios whatever
    its own code does. *Change:* the inflate loop first, since gzip is the outlier and Parquet's
    common default. Addressed by the cinch-compression port, not by a patch to the stdlib
    (Pehr, 2026-12-23: compression friction is answered by a mature port).
    *On 078988572, 2026-12-23:* superseded by the cinch-compression port (Pehr, 2026-12-23). Not probed.
43. **A function that stores into a `Bytes` argument is passed it owned across a module
    boundary.** A `Bytes -> I64 -> I64 -> Unit` store helper imported from another module costs
    one reference-count increment and one decrement per call: copying 1,048,576 words through
    it takes 71.6 M instructions, against 37.0 M, with no reference-count calls, when the same
    helper is defined in the calling module (callgrind, `--opt 2`, ThinLTO). Load helpers get a
    borrowing entry (`u8-at.lent` in the profile) and store helpers do not. So a library cannot
    offer small write helpers without charging every caller in another module. Probe:
    cinch-parquet `scratch/friction/`, "Item 41's shape found" in its evidence note. In
    cinch-parquet's reader, other reference-count pairs remain whose shape is not yet found
    (`rle.unpack-bits` makes about 6.9 M with no imported call in its loop). *Change:* give a
    function that only writes through its `Bytes` argument, and does not keep it, a borrowing
    entry, as loads already have.
    The module IR shows the same within one module: a call to any function that stores into a
    `Bytes` argument dups the buffer before the call and the callee drops it; a same-module
    helper escapes only when Stage 3 inlines it before inserting reference counting. In
    cinch-parquet's `rle` eights-u8 that was eight pairs per group of eight values; writing
    every hot store as the primitive with its own bound took one read from 3.454 G to 2.502 G
    instructions (a502218). The inline form is refused for a constant index (`set-le64 st 0
    ...`) and for a field projection used twice as the destination (`acc.aoffs`), which keep
    the helpers. The hand-inlined form stays only until this is patched. *Patch:*
    `stage3/0042`. Borrow inference's list of builtins that consume no argument named the
    `Bytes` reads and none of the writes, though code generation already lowers every write
    through a borrow of the buffer. With the writes listed, the imported store helper's copy
    loop went from 71.6 M to 37.0 M, with no reference-count calls. cinch-parquet's reader at
    905a762, with its helpers, went from 3.454 G to 2.357 G per read (the same answer), below
    the hand-inlined a502218's 2.502 G, which 0042 takes to 2.359 G. So the helpers can come
    back.
    *On 078988572, 2026-12-23:* not reproduced. tests/friction/43 at --opt 2: imported 101,008,861 instructions against local 101,008,857.
    *On 078988572, 2026-12-24:* reproduced in both forms. On main's plain Stage 3, local and
    imported each run 100,998,469 instructions, 12,582,912 of them in `rc.dup.obj`, one dup a
    call: on main the helper defined in the calling module pays the dup too, so the two forms
    agree. Main's `readonly-builtin` still lists no `Bytes` write. `stage3/0042` applies to main
    unchanged and passes upstream's gates there (`pr.py check 0042`, cincha); its count on main
    is not yet measured.

44. **`cinch pkg` ignores the documented `[[dependencies]]` array form without a word.**
    Upstream's reference 29 documents `[[dependencies]]`, but Stage 3's manifest parser (pinned
    e5cec22) reads only the table form `[dependencies]` with inline entries. A manifest in the
    documented form makes `pkg install` print "installed 0 package(s)" and exit 0. Met by
    cinch-arrow depending on cinch-flatbuffers. *Change:* read both forms, or refuse the one it
    does not read. *Patch:* `stage3/0037` reads each `[[dependencies]]` row as the seed reads it
    (`source` registry, path or git) and refuses a row missing what its source needs, in the
    seed's words; reference 29 and the seed already give both forms.
    *Upstream issues:* [iand675/cinch#309](https://github.com/iand675/cinch/issues/309) (open, related): the umbrella for the self-hosted `cinch pkg`; it does not name this fault.
    *On 078988572, 2026-12-23:* fixed by our patch (stage3/0037), open upstream. tests/friction/pkg/check.sh: exit 0, "installed 0 package(s)", nothing vendored.
45. **A git dependency cannot be installed offline.** `cinch pkg` clones every git source
    into a fresh `mktemp /tmp/cinch-pkg-git-*`; there is no cache in the package store to
    seed, so a build with no network (our sandboxes) cannot resolve a git dependency at all.
    *Change:* consult a store cache of git sources before cloning, so a vendored or seeded
    copy at the pinned revision is used. *Patch:* `stage3/0038` keeps the checkout at
    `<store>/git-packages/<sha256(url\nrev)[:32]>/`, the key reference 29 and the seed give, and
    installs from a clean one there without fetching. A lookup in a documented layout, so it
    joins the series rather than `held/`. The private runner's `infra/gitcache.py` (branch
    `pkgcache/work`) seeds that entry from the workstation's checkout.
    *Upstream issues:* [iand675/cinch#309](https://github.com/iand675/cinch/issues/309) (open, related): the umbrella for the self-hosted `cinch pkg`; it does not name this fault.
    *On 078988572, 2026-12-23:* fixed by our patch (stage3/0038), open upstream. tests/friction/pkg/check.sh: with the remote gone, "failed to clone git package".
46. **`pkg install --locked` checks nothing but the lock's syntax.** It parses `.cinchlock`
    and prints "locked lockfile OK (N package(s))", without comparing the lock with
    `package.toml` or with the installed content, so it refuses no drift. *Change:* compare
    the lock's package ids with the manifest and the store, and refuse a mismatch. *Patch:*
    `stage3/0039` (on 0038), the seed's `check_lock`: before anything is written, each declared
    dependency needs a lock entry naming the same source, and a path or git source the identity
    the lock records. A vendored copy that differs from the lock is not refused by `--locked`,
    which rewrites `vendor/` from the checked source, as the seed does; `cinch pkg verify`
    refuses it.
    *Upstream issues:* [iand675/cinch#309](https://github.com/iand675/cinch/issues/309) (open, related): the umbrella for the self-hosted `cinch pkg`; it does not name this fault.
    *On 078988572, 2026-12-23:* fixed by our patch (stage3/0039), open upstream. tests/friction/pkg/check.sh: a lock naming greet is accepted for a manifest naming other.

47. **A continuation a program writes cannot take a `Held`.** cinch-bindings' route/held
    offers `with-bytes x (\\v -> ...)`, and it compiles; a program's own `upb-with: Bytes ->
    (Held -> [IO] Int) -> [IO] Int`, called with a lambda, is refused on Stage 3 with "lambda
    parameters need known runtime representations", and with a named partial application in
    its place, "function parameters need known closure representations". So a user cannot
    write the acquire, use and release helper the library itself uses, and a benchmark
    rebuilds upb's message class inside every timed call. Met by cinch-protobuf's compare
    through the pypi route. *Change:* give `Held`, an opaque word, the known representation as
    a lambda or closure parameter that it has inside route/held.
    *On 078988572, 2026-12-23:* not reproduced. tests/friction/47, with `opaque type Held: Type`, builds and runs.
48. **"polymorphic or aggregate let needs runtime lowering" on a `Held` bound from a program's
    own function.** `cls <- class-from set`, with `class-from: Bytes -> [IO] Held`, refused at
    the `CLet` fall-through in `compiler/cinch/runtime-ir/expr.cinch`, in the entry file and in
    a module. Ten reduced probes of the same shape compile; not yet reduced. Met by
    cinch-protobuf's compare. Met again by cinch-slh-dsa's compare: a do-bind of a `Held`
    (`rk <- with-bytes ... rs-call ...`) fails the same way unless the entry module also calls
    route/py's `py-item`, a lead toward the shape that decides it.
    *On 078988572, 2026-12-23:* not probed: the entry was never reduced to a case.

49. **The standard library's zstd compressor writes frames other decoders reject.** At
    `zstd/compress-level 3`, the first 290,792 bytes of Silesia's xml compress to a
    single-segment frame (window equal to content size, XXH64 checksum, 39,484 bytes) that
    libzstd 1.5.7 refuses ("Decoding error (36): Data corruption detected", `zstd -t` and
    Python's `compression.zstd` alike), while `text/zstd`'s own decoder gives the input back.
    Half that input passes, and level 1 passes on the whole file, which points at the 128 KiB
    block boundary or state carried across blocks (repeat offsets, or a block over
    Block_Maximum_Size). A correctness fault: data written by Cinch cannot be read by anyone
    else. Reproduction: cinch-compression `python3 infra/run.py --zstd-reduce xml 3`
    (`triage/zstd-frame.cinch`, `triage/zstd_reduce.py`).
    *On 078988572, 2026-12-24:* open. `text/zstd` compressing all of Silesia's xml at level 3 writes a frame `zstd -t` refuses (cinch-compression triage/repro-zstd.cinch, bare Stage 3).
50. **The standard library's zlib inflater exhausts the stack on large input.** `text/zlib`'s
    inflate, which `text/gzip`'s gzip/decode also uses, exits "cinch: exhausted: stack" on
    Silesia's dickens (10,192,446 bytes, a zlib level-6 stream from Python); `text/flate`'s
    flate/decompress decodes the same data as raw DEFLATE correctly, and xml (5.3 MB) decodes.
    So the list-walking inflater, already about 35 times slower than `text/flate`'s, has a
    size ceiling between 5 and 10 MB, which a large gzip Parquet page reaches. Stage 3 at
    e5cec2255 with the series, `--opt 2`. Met by cinch-compression's triage.
    Addressed by the cinch-compression port, not by a patch to the stdlib; reported
    upstream as a problem only if Pehr sends it (`reports/`).
    Addressed by the cinch-compression port, not by a patch to the stdlib; reported
    upstream as a problem only if Pehr sends it (`reports/`).
    *On 078988572, 2026-12-24:* superseded by the cinch-compression port; the stdlib's failure still reproduces: inflating dickens (zlib level 6) ends "cinch: exhausted: stack", exit 73 (triage/repro-zlib.cinch, bare Stage 3).

52. **`cinch pkg` resolves a path dependency against the working directory, not the manifest.**
    Reference 29 says a path source's "Directory resolved relative to the declaring manifest",
    and the seed does so (`resolve_dependency_dir` on the manifest's directory); Stage 3 hands
    the path to `install-local-dir` as written, so it is read against wherever `cinch pkg` runs.
    With `app/package.toml` declaring `"acme/greet" = { path = "../greet" }` and `greet/` beside
    `app/`, `cinch pkg install --project app` run from their parent refuses with "path package
    ../greet has no package.toml manifest"; run from `app/` it installs. Stage 3 with 0037 to
    0039 on main e90a92023, cincha, 2026-12-23. Does not touch cinch-arrow's dependency on
    cinch-flatbuffers, a git source, so no patch is proposed for now.
    *Upstream issues:* [iand675/cinch#309](https://github.com/iand675/cinch/issues/309) (open, related): the umbrella for the self-hosted `cinch pkg`; it does not name this fault.
    *On 078988572, 2026-12-23:* open. tests/friction/pkg/check.sh: "path package ../greet has no package.toml manifest".
53. **`cinch pkg install` installs a project's own dependencies and none of theirs.** Reference
    29's `cinch pkg` "resolves closures", and the seed's `plan_packages` walks each package's own
    dependencies; Stage 3 installs only the entries of the project's manifest. With `app` on
    `{ path = "../mid" }` and `mid` on `{ path = "../leaf" }`, `cinch pkg install` in `app/` prints
    "installed acme/mid 0.1.0" and vendors `mid` alone; `leaf` is neither vendored nor locked, and
    a build importing `mid` cannot find `leaf`'s modules. Same build and date as 52.
    cinch-flatbuffers declares no dependencies, so cinch-arrow does not meet it; no patch for now.
    *Upstream issues:* [iand675/cinch#309](https://github.com/iand675/cinch/issues/309) (open, related): the umbrella for the self-hosted `cinch pkg`; it does not name this fault.
    *On 078988572, 2026-12-23:* open. tests/friction/pkg/check.sh: the middle package is vendored, the leaf is not.
54. **A registry dependency is reported installed and nothing is written.** Stage 3's
    `install-registry` fetches the release's metadata and prints "installed NAME VERSION" with an
    identity, but downloads no bundle and writes neither `vendor/` nor `.cinchlock`, where the
    seed downloads the release and vendors it. With `"acme/greet" = "0.1.0"` and a registry on
    loopback serving `/api/v1/packages/acme/greet/0.1.0` (`python3 -m http.server` over one
    metadata file, `CINCH_REGISTRY=http://127.0.0.1:8787`), `cinch pkg install` prints
    "installed acme/greet 0.1.0", exits 0, and leaves no `vendor/` and no lock. Same build and
    date as 52. cinch-arrow has no registry dependency; no patch for now.
    *Upstream issues:* [iand675/cinch#309](https://github.com/iand675/cinch/issues/309) (open, related): the umbrella for the self-hosted `cinch pkg`; it does not name this fault.
    *On 078988572, 2026-12-23:* open. tests/friction/pkg/check.sh: exit 0 and "installed acme/greet 0.1.0", with no vendor/ and no lock.

55. **No growable array a decoder can build cheaply: `data/array-list` allocates per element.**
    A decoder that wants a slot per field pushes values as they arrive. `data/array-list` offers
    an amortised push and an O(1) get, but on Stage 3 each push and each get allocates and
    releases (`cinch_alloc_ctor_8`, `rc::release`), so it costs more than a list consed and
    reversed. Reduced, 200 values 10,000 times, callgrind on chatg:

    ```
    push-n xs k v = if k == 0 then xs else push-n (arraylist-push xs v) (k - 1) (wrapping-add-i64 v 1)
    sum-al xs i k acc = if k == 0 then acc else case arraylist-get xs i of
      None -> acc
      Some x -> sum-al xs (wrapping-add-u64 i 1) (k - 1) (wrapping-add-i64 acc x)
    -- against: reverse (cons-n Nil 200 0), summed by a case over the list
    ```

    The array side takes 849 M instructions (push 187 M, release 215 M, ctor.8 106 M,
    get 84 M); the list side 466 M, of which `release_graph` freeing the cells is 312 M. So
    cinch-protobuf keeps a message as one list of hits in arrival order and scans it per field,
    which is most of its encoder's 30x gap to prost. Stage 3 at e5cec2255 with the series,
    `--opt 2`. *Change:* push and get on a unique `ArrayList` of a word-sized element without a
    box or an `Option` cell, as the module's own table describes a unique push and set ("0 allocs", "0 RC traffic"); then a per-field
    index is cheaper than the scans.
    *On 078988572, 2026-12-23:* open. tests/friction/55 at --opt 2: array_list 652,545,731 instructions against list 412,275,015, 1.58 times.
56. **Returning two values allocates, so a decoder keeps its position in a heap cell.** A
    varint reader that returns the value and the next position as `(I64, I64)` allocates a
    16-byte cell per call and releases it at the caller's `let (v, q) = ...`. The way out,
    an 8-byte `Bytes` cursor read and written around each varint (cinch-protobuf's
    `protobuf/wire`), avoids the allocation and is still faster. Reduced, 1,000 varints 2,000
    times, callgrind on chatg:

    ```
    varint-pair: Bytes -> I64 -> (I64, I64)       -- 516 M: alloc.ctor.16 42 M, release 208 M
    sum-pair b p acc k = if k == 0 then acc else
      let (v, q) = varint-pair b p in sum-pair b q (wrapping-add-i64 acc v) (k - 1)
    varint-cell: Bytes -> Bytes -> I64            -- 395 M: no allocation
    ```

    The cell version still pays a load and a store of the position per varint, which a
    register would not. Same build as 55. *Change:* return a pair of words unboxed (in two
    registers, or by `sret` into the caller's frame) where the caller destructures it at once.

    Met again by cinch-flatbuffers' verifier (fbverify/work ef2707d), where it shaped the walk:
    a check cannot return the bytes looked at and the position it found without a cell, so
    each returns one word, the size after it or a code below 0 naming the test that failed;
    the caller recomputes the position after the check passes and rebuilds the error from
    the code. It costs nothing at run time (162,555 to 8,482 instructions a verification
    with the per-step records gone), but it is an encoding that a two-word return would make
    unnecessary.
    *Upstream issues:* [iand675/cinch#128](https://github.com/iand675/cinch/issues/128) (open, related): a product written into the caller's storage; pull request 371 now returns pairs in registers.
    *On 078988572, 2026-12-23:* open. tests/friction/56 at --opt 2: pair 364,391,579 instructions against cell 283,065,606, 1.29 times.
60. **A byte intrinsic declared again without its bound compiles, and its calls need no proof.**
    `data/bytes` declares each byte access with its bound as a precondition
    (`bytes/load-le32-at: (0 <= i, i + 4 <= bytes/len-i64 b) => ...`), so a program that
    uses it compiles only where every call's bound is proved. A module may declare the same
    intrinsic symbol itself, and the declaration is checked against its contract with the
    parameter guards erased (`register-other-monomorphic-intrinsic`, the
    `erase-intrinsic-param-guards` arm; only `bytesGet`, `bytesCopy` and `natFromI64` must
    state their exact guard). So this compiles, and nothing proves its read:

    ```
    foreign import ccall "cinch.runtime.bytesLoadLe32At" raw-load-le32-at: Bytes -> I64 -> U32
    main = let b = bytes/new 16 in
      if eq-i64 (u32-to-i64 (raw-load-le32-at b 1048576)) 7 then 3 else 0
    ```

    Run, the access's own range test stops it (exit 71, `cinchruntime: compiler bug:
    byte-buffer index, range or byte value out of range (every index and range carries
    evidence that it is inside the buffer ...)`): the runtime reports as a compiler bug an
    access the checker let through unproved. A program that checks clean may therefore rest
    on no precondition at some byte access, and the run-time test is all that holds it. Stage
    3 at e5cec2255 with the series, `--opt 2`, on cincha (cinch-flatbuffers'
    `bench/gather-unproved.cinch`). The proofs pilot's held/0044, which lowers byte accesses
    without that test, refuses such a declaration in its own build.
    *On 078988572, 2026-12-23:* open. tests/friction/60 compiles where a refusal naming the intrinsic's bound is wanted.

61. **A buffer replaced part way through a decoder's loop is never freed.** cinch-compression's
    inflate grows its output when it fills: `run-codes` builds `grow st.out op 258 limit` (a
    new `Bytes`, the old one copied in) and recurses with a rebuilt `St { br, out, op }`; the
    block loop continues with the `St` it returns, and `inflate-at` copies the final buffer
    out. Every growth loses exactly two objects, the replaced buffer among them. Twenty calls
    in one process, CINCH_LEAK_CHECK=1 (cinch-compression `run.py leak`):

    ```
    Silesia xml.deflate, 5,345,280 bytes out    runtime 00f57ec7a   runtime e5cec2255
      no growth (exact size given)              0 leaked, 14 MB     0 leaked, 14 MB
      three growths a call (1 MB start)         120 leaked, 237 MB  120 leaked, 237 MB
    generated text, 5,988,890 bytes out (00f57ec7a, after the proof set's measures)
      one growth a call                         40 leaked
      three growths a call                      120 leaked, 250 MB
    ```

    The same on both runtimes, so it is the compiler's ownership lowering. Ten reductions of
    the shape free everything: a record carried down a recursion with its `Bytes` swapped;
    a case on a call given the buffer that grows on one arm, the call let-bound or not; a
    nested reader record, a `Result` around the state and a non-tail block loop; a grow
    function returning its argument or a copy; the loop writing into the lent buffer; the
    block loop's let-bound conditional rebuilding the state from `st.out` in each branch
    (`deflate/leak.cinch`, modes `carry` to `blocks-shape`). What inflate has beyond them is
    not known, so the case is inflate itself: cinch-compression comp/work 0b77a33,
    `run.py leak -- FILE.deflate hint-1m,inflate-hint STAGE3...`. Stage 3 at afc1a8f94 with
    the series, `--opt 2`, cincha and chatg, 2026-12-23. A caller that knows the output size
    passes it and nothing grows (`zlib-decompress-sized`, gzip's ISIZE); conformance runs in
    batches of 32 MB. *Change:* release the replaced value where the rebuilt record drops
    its last use; the rc session owns borrow inference and stores.
    *On 078988572, 2026-12-24:* fixed upstream by #358 (c64a11ac4). Silesia's xml, 20 calls, bare Stage 3 (cinch-compression comp/new-base 602c5c5): growth from 1 MiB peaks at 29 MB with 0 leaked (237 MB and 120 leaked on the old pin), hint-1m at 9 MB with 0 leaked (250 MB and 120), exact-size at 14 MB with 0 leaked.
62. **The stdlib's range UTF-8 validator is not exported.** `data/bytes/utf8`'s `invalid-from
    bs end at` validates a range in place, with 16-byte SIMD ASCII blocks, but the module
    exports only `utf8/valid` (a whole `Bytes`) and `utf8/first-invalid` (from 0), and
    `data/string` only `utf8-valid-from` (to the end). So a string inside a larger buffer, as
    every FlatBuffers string is, is copied out before it is validated
    (`string/from-bytes-range`, one allocation a string; cinch-flatbuffers' verifier copied
    each one), or validated by the port's own scalar loop, which the verifier now does
    (`utf8-valid-range`, Unicode table 3-7). Met by cinch-flatbuffers' verifier rewrite,
    Stage 3 at e5cec2255 with the series. *Change:* export `utf8-valid-between: Bytes -> Nat
    -> Nat -> Bool` over `invalid-from`.
    *On 078988572, 2026-12-23:* open. `invalid-from` is still private in data/bytes/utf8.cinch.
63. **`#[decreases(end - i)]` refuses a step of `wrapping-add-i64 i w` for a small positive `w`.**
    A UTF-8 validator advances by the sequence's width, 1 to 4:

    ```
    #[decreases(end - i)]
    utf8-valid-range: Bytes -> I64 -> I64 -> Bool
    utf8-valid-range b i end = if i < end then
        let w = utf8-width b i end in
        if w <= 0 then False else utf8-valid-range b (wrapping-add-i64 i w) end
      else True
    ```

    The seed refuses it: "the recursive argument ... is a truncating step whose exactness
    (`i + w <= 9223372036854775807`) is not proved in this branch". `i < end` gives that
    exactness for a step of 1 only, and nothing states `w <= 4` across the call. The way out
    is a second measure, a `Nat` count of the bytes left; the stdlib's own validator
    (`invalid-from-tail`) takes `#[diverges]` instead. Met by cinch-flatbuffers' verifier
    rewrite, the seed with the series. *Change:* let a branch fact `w <= end - i` (or a
    result refinement on `utf8-width`) discharge the exactness, or document the `Nat`
    measure as the form for a variable step.
    *On 078988572, 2026-12-23:* open. tests/friction/63 is refused "could not prove `#[decreases(end - i)]` decreases".
64. **`nat/to-i64` needs evidence that a `Nat` fits, for a value that always does.** A schema's
    table index, a `Nat`, carried in an `I64` word of the verifier's loop, is refused on Stage
    3 without `t <= 9223372036854775807` in scope ("function precondition is not established
    at this call"). A guard supplies it (`if t <= 9223372036854775807 then nat/to-i64 t else
    ...`), and its else branch is unreachable for any list a program can build. Met by
    cinch-flatbuffers' verifier rewrite, Stage 3 at e5cec2255 with the series. *Change:* a
    total `nat-to-i64-saturating` in the stdlib, or a refinement that a `Nat` obtained from
    a list index or length is below 2^63.
    *On 078988572, 2026-12-23:* open. tests/friction/64 is refused "no evidence for `(data/list.length-nat xs) <= 9223372036854775807`".
65. **A refinement alias indexed by `Nat` was reported as not checking; the probes misused it.**
    `type In4 (n: Nat) = { p: Nat | p + 4 <= n }`, in the shape of reference 06's `InRange`,
    was applied like a constructor to a value and its evidence (`In4 p w`), which the reference
    never shows: a value takes a refinement type from the facts in force where it is returned
    (`if p + 4 <= n then Some p else None` at `Option (In4 n)`). Written that way, the alias
    over an `Int` index, over a `Nat` index (`type T (n: Nat) = { x: Nat | x < n }`) and the
    reader's own `In4` all check and build. cinch-flatbuffers' `proofs/probes`, Stage 3 at
    078988572, chatg, 2026-12-24.
    *On 078988572, 2026-12-24:* not a defect. Kept as the number the FlatBuffers session was
    given; the reader may name its bounds with an alias rather than restating each one.
66. **A decode table's invariants cannot be stated, so a Huffman decoder's loop has no measure.**
    DEFLATE's inflate decodes with packed lookup tables in a `Bytes` (libdeflate's layout):
    each entry holds a code length, extra bits, a kind and a value. `build` writes them, and
    by construction every entry the decode loop shifts by has a length of 1 to 15 and every
    match a length of at least 3. The loop (`codes` in cinch-compression's
    `deflate/inflate.cinch`) makes progress only because of those facts: each step either
    consumes at least one input bit or produces at least one output byte, so
    `(on - op) + (sn + 10 - ip)` falls. The checker reads none of it. An entry comes out of a
    `Bytes` read as a bare `I64`, its fields come out by shifts and masks, which do not
    linearize, and no type can say "every entry of this table has a length of at least 1".
    So `codes`, and `run-codes` around it, keep `#[diverges]`, and parser/terminates for
    DEFLATE is partial. A per-step check or fuel counter would close it in the hot loop, at
    a cost the port does not accept. Met by cinch-compression's parser proof set, Stage 3
    at e5cec2255 with the series, chatg, 2026-12-23. *Change:* a way to state a table's invariant once, where it
    is built, and have the loop read it: a refined table type (`Table { e | 1 <= len e }`)
    whose reads return the refinement, or a result refinement on the entry accessors
    (`e-len: (e: Entry) -> { n: I64 | 1 <= n && n <= 15 }`) backed by a constructor that
    checks it. Every Huffman-style format (DEFLATE, Brotli, JPEG, Zstandard's FSE and
    Huffman tables) meets the same wall. The cause is the one in 84: no refinement quantifies
    over what a `Bytes` holds, so a property of a buffer's contents can be neither read where
    a loop relies on it (here) nor stated where a loop establishes it (84).
    *On 078988572, 2026-12-24:* open; design question. Not probed by a case: the cause is a missing form, not a refusal. reference/06 and 08 quantify over types, regions, indices and propositions, never over what a `Bytes` holds.
68. **Stage 3's driver finds no module in `vendor/`.** After `cinch pkg install` vendors
    cinch-flatbuffers 0.1.0 into `vendor/pehr-net/cinch-flatbuffers/0.1.0/` (its manifest naming
    `flatbuffers/error.cinch` and three more), a program at the tree root importing
    `flatbuffers/error` and built with `cinch-project --root .` stops with "missing source
    module or checked interface: flatbuffers/error", the same as with no `vendor/` at all.
    Reference 29 has `cinch pkg` install into `vendor/` for a build to use, and the seed's
    project loader scans `vendor/*/package.toml` (`scan_vendor_manifests`). Stage 3 with 0037 to
    0039 on main e90a92023, cincha, 2026-12-23. cinch-arrow meets it: its steps copy the
    vendored `.cinch` files to the tree's root after `pkg install --locked`. *Change:* the
    driver (or Stage 3's project resolution) adds each locked package's `source_dir` to the
    module search.
    *Upstream issues:* [iand675/cinch#309](https://github.com/iand675/cinch/issues/309) (open, related): the umbrella for the self-hosted `cinch pkg`; it does not name this fault.
    *On 078988572, 2026-12-23:* open. tests/friction/pkg/check.sh: "missing source module or checked interface: greet".
69. **The seed refuses a `.cinchlock` Stage 3 wrote, once `vendor/` is there.** With the same
    tree as 68, the seed with the series (`cinch check probe.cinch`, `cinch run`) stops with
    "pehr-net/cinch-flatbuffers: installed package disagrees with .cinchlock". The seed treats
    a vendored package as a compiled one: its lock row must name an `object` (`package.o` in
    the package's directory) besides `version` and `source_dir` (`seed/src/driver.rs`, where
    it reads `.cinchlock` for each vendored package). Stage 3's `pkg install` vendors source
    and writes no `object`, so the two compilers do not share one install. Set aside
    `vendor/`, the lock is not read and the module is simply missing. Same date and machine as
    68. cinch-arrow sets `vendor/` aside after copying its modules out. *Change:* one install
    model for both: the seed accepting a source-only vendored package, or Stage 3 writing the
    object the seed expects.
    *Upstream issues:* [iand675/cinch#309](https://github.com/iand675/cinch/issues/309) (open, related): the umbrella for the self-hosted `cinch pkg`; it does not name this fault.
    *On 078988572, 2026-12-23:* open. tests/friction/pkg/check.sh: "installed package disagrees with .cinchlock".

70. **Stage 3 bounds a FixedArray index only when it is a literal.** `fixedArrayGet a i`,
    and the set, ref and mut forms, check a literal index against the length and any other
    index only for its type (`check-fixed-array-index`, `compiler/cinch/infer/expr.cinch`);
    Core re-typing ignores the index and lowering emits `getelementptr inbounds` with no test.
    The seed proves `i < n` for every index (`check_fixed_array_index`,
    `seed/src/check_terms.rs`). On chatg, Stage 3 at e5cec2255 with the series, 2026-12-23,
    index 4 of a four-element `fixedArrayRepeat` compiles and reads past the stack array; the
    run happened to stop at exit 71, which a write would not. Memory unsafe, and the two
    compilers disagree. Unchanged on upstream main 078988572 (2026-12-24, after #358): read at
    index 4 returns another stack word, which valgrind reports as uninitialised, and a write at
    index 4 or 16 lands outside the array with nothing reporting it. Stage 3 never had the
    obligation: FixedArray came to both compilers in `66089ed2f` (2026-11-26) with the seed's
    proof and Stage 3's literal check. Case: `refuse/fixed_array/`; write-up
    `reports/friction-70-fixed-array-index.md`. *Change:* Stage 3 proves `i < n` as the seed
    does (patch 0057, which also accepts a branch fact the seed does not read).
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): Stage 3 accepts what the seed refuses.
    *On 078988572, 2026-12-24:* open; 0057 written against it, with its tests in `tests/0057`.
71. **A `cinch_` symbol skips the rule that a refined foreign result needs
    `#[trust-contract]`.** `compiler/cinch/foreign.cinch` exempts any symbol beginning
    `cinch_`, so neither the manifest nor the JPL profile sees the assumption. Importing
    `cinch_int_cmp` as returning `{ r: U64 | r /= 0 }` compiles; the same import from `labs` is
    refused. Passed to `raw-div-u64`, the false refinement is an LLVM division by zero. Same
    machine and date as 70. Case: `refuse/foreign_contract/`. *Change:* the exemption goes, or
    is limited to the runtime's own declarations (patch 0058).
    *On 078988572, 2026-12-23:* open. [refuse/foreign_contract/runtime_prefix_refined_result_is_refused.cinch](refuse/foreign_contract/runtime_prefix_refined_result_is_refused.cinch) compiles; the plain-symbol control is refused.
72. **An LLVM `prim` body with no `justify verify` compiles as "assumed", without `unsafe`.**
    Only `asm` needs `unsafe`; a body that divides is recorded with tier "assumed" and refused
    nowhere outside the JPL profile (read in `foreign.cinch`, not built). *Change:* a question
    for upstream's design: whether an assumed body is listed in `assumptions.declared`, and
    whether a profile below JPL can deny it.
    *Upstream issues:* [iand675/cinch#304](https://github.com/iand675/cinch/issues/304) (open, related): asks for a report that names every trust boundary.
    *On 078988572, 2026-12-23:* open; design question. The checks in compiler/cinch/foreign.cinch are unchanged, and assumed bodies are listed under `assumptions.primitives`.
73. **No refusal test runs on Stage 3 in CI.** Upstream's roughly 1,700 refusals (some 1,480
    inside `seed/tests/*.rs`, 200 `-- expect: refuse` files) run only by hand, on the seed
    unless `run-stage-targets.sh --stage 3` is used; the workflows build the ladder and test
    `tools/`. 70 survives that way: the seed refuses it and nothing asks Stage 3. *Change:* the
    corpus on Stage 3 in CI; the series runs `refuse/` on every Stage 3 it builds.
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): its acceptance asks for the whole test matrix on Stage 3; [iand675/cinch#308](https://github.com/iand675/cinch/issues/308) (open, related): asks for the suite to run in CI on the self-hosted compiler; pull request 360 is a first step.
    *On 078988572, 2026-12-23:* open. ci/run.sh runs one smoke refusal, not the corpus.
74. **Stage 3's proof checkers have no forged-certificate tests.** The LRAT kernel and the
    seed's omega and Alethe checkers are tested against forged evidence; Stage 3's
    `check-proof` (`proof.cinch`) and `check-goal` (`bit-vector-proof.cinch`) are not.
    *Change:* the same forged-certificate tests, run against Stage 3.
    *On 078988572, 2026-12-23:* open, partly present upstream: `check-proof` and `check-equality` have forged-certificate tests; `check-goal` and the CI wiring do not.
75. **Stage 3 refuses any `fixedArrayRef` or `fixedArrayMut` on a `withLocal` buffer.**
    `withLocal (fixedArrayRepeat 4 (5: U64)) (\buf -> copyOut (fixedArrayRef buf i))`, guarded
    or not, and the `fixedArrayMut` form written through `let m = ...; refSet m 9`, stop at
    "independent Core typing disagrees with the declaration or term" on Stage 3, at e5cec2255
    with the series and at 078988572 bare (chatg, 2026-12-23 and 24). Get and set on the same
    buffer compile, and upstream has no test that borrows an element. *Change:* Stage 3's Core
    re-typing gives the two element borrows the type inference gives them; offered apart from
    0057. Case: `refuse/fixed_array/borrows_bounded_by_a_branch_check` (`-- needs: friction-75`).
81. **A redeclared runtime intrinsic does I/O with no effect in any type.** A `foreign
    import` of a `cinch.runtime.*` symbol is matched against the intrinsic's canonical contract
    rather than by the rule that a foreign import declares its effects, any module may declare
    one, and the contracts of the 64 intrinsics that reach the operating system (environment,
    files, sockets, processes, terminals, signals, entropy) were pure. Built on both compilers:
    all 64 redeclare pure, and on Stage 3 `main: Int` reads `PATH`, opens `/etc/hostname` and
    draws random bytes. The manifest lists a declared intrinsic as `kind: "intrinsic"`, not in
    `assumptions.foreign`. *Change:* patch 0066, `[IO]` on the 64 contracts and one refusal
    in both compilers' words; held/effects-soundness.md, section c2.
    *Upstream issues:* [iand675/cinch#304](https://github.com/iand675/cinch/issues/304) (open, related): the same; this effect is in no list.
    *On 078988572, 2026-12-24:* open; built on both compilers. 0066 is written in main form and
    waits for upstream's next stage0 bump, since the pinned stage0 seed refuses the compiler's
    own `[IO]` declarations at stage 1.
82. **Stage 3's command line has no `iface dump`, which the reference documents.** Chapter 18
    and chapter 01's table give `cinch iface dump --json build/main.cpk` for reading a
    `.cpk` interface as JSON, but Stage 3's `cinch` answers "invalid arguments" and its help
    lists no such command; the seed's help sends interface tooling to Stage 3. The interface
    can be read with `tools/cinch-bootstrap`'s `inspect-package FILE module NAME`, a build
    tool, so anything that checks a package's exported effects or foreign symbols depends on
    the bootstrap tree rather than the compiler users install. *Change:* `cinch iface dump
    --json` in Stage 3, printing what `inspect-package` prints.
    *Upstream issues:* [iand675/cinch#309](https://github.com/iand675/cinch/issues/309) (open, related): the umbrella for the command line; it does not name `iface dump`.
    *On 078988572, 2026-12-23:* open. Not probed by a case; the command line lists no `iface`.
83. **A function that writes into a `Bytes` it is given looks pure in its interface.** A
    `Bytes` is a reference-counted handle, and `bytes/set` writes through it, so
    `fill: Bytes -> Bytes` may change its argument in place while its scheme says nothing of
    it; only foreign imports record a parameter's `role`. Whether a library writes only into
    buffers its caller lent it cannot be read from its interface, so the kit's
    effects/bounded-writes key reports "unanswered". *Change:* the interface records, per
    export, which `Bytes` parameters it may write (a `mutates` list beside the scheme, or a
    borrow mode in the type), as foreign parameters already record a role.
    *On 078988572, 2026-12-23:* not probed; design question.
84. **A fact a tail-recursive loop proves cannot leave it.** cinch-flatbuffers' `verify`
    walks a buffer in one tail-recursive loop (`run`, `#[decreases(fuel)]`), checking each
    table, vtable, string and vector it reaches against the buffer's length. Inside the loop
    each check is a branch fact. When the loop returns `Ok`, every object reachable from the
    root has been checked, but nothing can say so: the result is `Unit`, a refinement on it
    can mention only the arguments, and no type states "every object reachable from this
    root lies inside `b`", a fact over the buffer's contents rather than over one value. So
    the reader that follows `verify` (`flatbuffers/view`) checks each object again on entry
    to get the extent its proved loads need, and parser/verify-implies-safe-read is partial:
    that those re-checks never fail on a verified buffer is tested (every one-byte mutation
    of the example that verifies), not proved. Met by cinch-flatbuffers' verified reader,
    Stage 3 at e5cec2255 with the series, chatg, 2026-12-23. The cause is the one in 66: no
    refinement quantifies over what a `Bytes` holds, so a property of a buffer's structure
    can be neither stated where a loop establishes it (here) nor read where a loop relies on
    it (66). *Change:* a refinement that can quantify over positions in a `Bytes` (`forall
    p in reachable b r. extent-ok b p`), or a proof-carrying result type a loop builds as it
    checks, which the caller holds as evidence. A validator in any format that a reader
    follows (FlatBuffers, Cap'n Proto, protobuf's lazy views) meets the same wall.
    *On 078988572, 2026-12-23:* not probed; design question, as 66.
85. **A `case decide` in one match arm breaks the arms after it.** In a function that matches
    on an ordinary data type, an arm whose body is `case decide (p + k <= bytes/len b) of
    Yes _ -> ...; No _ -> ...` makes the arms after it fail to check: a complete `Option`
    match in the next arm is reported as "non-exhaustive patterns: a scrutinee value is not
    covered by an unguarded row", and a binder there gets an internal type ("type mismatch:
    expected Nat, found $gadt_174"). Moving each `decide` into a function of its own clears
    it, and the error moves to the next arm that still holds one. Met by cinch-flatbuffers'
    `flatbuffers/view` (`field-value`, a match on `FieldType`), Stage 3 at e5cec2255 with
    the series, chatg, 2026-12-23; a nine-line candidate for the smallest program is with
    the prover session to confirm on 078988572. *Change:* scope the evidence a `decide`
    arm introduces to that arm, so later arms elaborate as if it were not there.
    *Status:* fixed upstream, 078988572. The prover session's three versions of the
    program (dl0 to dl2) check and build on plain 078988572 (Stage 3, chatg), the later
    arm's binder no longer coming out as `$gadt_N`; the FlatBuffers session's own candidate
    (`decide-leak.cinch`) builds there too.

86. **Upstream's codemod renames only inside upstream's own tree, and leaves a program the build
    refuses.** #352's `cinch fix codemod tooling/codemod/renames.json` is how a program moves to
    the qualified library names, but run on a port's tree at `078988572` it fails three ways
    (chatg, 2026-12-24, the gather probe and a test case):
    - a. It checks each rename against the module that declares it under `--root`, and on the
      new tree no module declares an old name, so every op fails "module not found" (12,960 of
      them for one file). The library as it stood before #352 has to be put under the root.
    - b. With that library under the root (`e90a92023`, #352's first parent), the whole manifest
      is still refused on six ops, and nothing is written: three destination collisions in
      `category/traversable` (`sequence-a` to `sequence`, `map-m` to `traverse`, `for-m` to
      `for`) and three on `meta/codemod`, a module #352 itself adds. The manifest grew over many
      commits of `lane/names`, merges among them, and matches no single earlier tree.
    - c. Cut to the ops on modules the files import, it runs (58 of 13,147 ops, 15,155 edits
      across 581 files, 38 s, 2.8 GB), and writes the new names unqualified under the file's
      existing whole imports (`len idx`, `new 1024`, `load-le32-at dv j`). Modules that now share
      a name (`len`, `new`, `concat`) are left for the build, which refused the probe (exit 4;
      its diagnostics were not kept, so the ambiguity is the likely cause, not a shown one).

    Reproduction, in the kit's build sandbox (`run.py --sh`), where `tar` cannot make
    directories ("Function not implemented"), so the old library comes out by `git checkout`:
    ```
    T=/var/lib/cinch-arrow/work/cinch-stage3-combined; U=/var/lib/cinch-arrow/src/cinch-upstream
    stage=$T/build/bootstrap/stage3
    mkdir -p root/packages/mine/app && cp FILES root/packages/mine/app/
    GIT_INDEX_FILE=$PWD/old.idx git -c safe.directory='*' -C $U --work-tree=$PWD/root checkout e90a92023 -- packages
    python3 -I subset.py $T/tooling/codemod/renames.json root/rules.json root/packages/mine
    (cd root && $stage/cinch fix codemod rules.json --root . --write)
    ```
    `subset.py`, the manifest cut to the modules the files import, each op as upstream wrote it:
    ```python
    """Upstream's renames.json cut to the ops on modules that the .cinch files under the given
    directories import, every op kept as upstream wrote it."""
    import json, re, sys, pathlib
    rules, out, dirs = sys.argv[1], sys.argv[2], sys.argv[3:]
    mods = set()
    for d in dirs:
        for f in pathlib.Path(d).rglob('*.cinch'):
            mods |= set(re.findall(r'^import\s+([a-z0-9/-]+)', f.read_text(), re.M))
    doc = json.load(open(rules))
    ops = [o for o in doc['operations'] if o.get('module') in mods]
    json.dump({**doc, 'operations': ops}, open(out, 'w'), indent=2)
    print(f'subset: {len(ops)} of {len(doc["operations"])} ops, modules {sorted(mods & {o["module"] for o in ops})}')
    ```
    No `package.toml` is needed beside the files. Without step c's cut, step b refuses; without
    the old library, step a does. Every port therefore applies `renames.json` by hand, in the
    spelling upstream's code uses (`bytes/len-i64`, the module's last segment then the new name),
    and checks with a build and `portkit/oldnames.py --code`. *Change:* the codemod run against
    the new library from a manifest of old names (or from the interfaces), and qualifying or
    adding `hiding` where its renames meet, so a program it writes builds.

87. **A `prim`'s effect row is not checked to cover its `uses` rows.** A `prim` with a trusted
    body may call foreign functions named in its `uses` clause, each with a closed explicit row,
    but nothing compares those rows with the prim's own: `} uses (time: I64 -> [IO] I64)` under
    a pure signature compiles on both compilers, and on Stage 3 the pure function reads the
    monotonic clock (2026-12-23). The manifest records the prim in `assumptions.primitives`
    without its callees, so their effects appear nowhere. *Change:* a prim's row includes every
    label of its `uses` entries, on both compilers (Stage 3 `foreign.cinch` `contained-ir`, the
    seed's `uses` check); held/effects-soundness.md, section c3.
    *Upstream issues:* [iand675/cinch#304](https://github.com/iand675/cinch/issues/304) (open, related): the same; these callees are in no list.
    *On 078988572, 2026-12-24:* open. Rerun on cincha: the pure `prim` over the `[IO]` `uses`
    entry still compiles.
    *Patch:* `stage3/0076` with its seed half `compiler/0076` refuses it on both compilers.

88. **Two imported modules that export one short name are refused at the import line, used or
    not.** At `078988572` `data/bytes` and `data/bytes-builder` both export `len` and `new`, and
    `data/string` exports names that `data/bytes`, `data/bytes/build`, `data/bytes-builder` and
    `data/nat` export too (`compare`, `concat`, `find-byte-from`, `from-i64`, `get-u8-at`,
    `load-le64-at`, `Sink` and more). A file importing both unqualified fails "the name `len` is
    imported from both data/bytes and data/bytes-builder", once per name, though it calls every
    one qualified (`bytes/len`) or not at all (cinch-postgres's kernels, chatg, 2026-12-24).
    Every port migrated to plain imports meets it, since the migration turns an import list of
    old names into a plain import of the module (entry 86): cinch-postgres's kernels did, and
    Arrow's gold stopped on `data/string` beside `data/bytes`, `data/bytes/build` and `data/nat`.
    *Workaround:* import a module the file reaches only through its qualifier as an alias,
    `import data/string as string`, which opens no bare names (Stage 3's resolve/scope.cinch:
    "Qualified-only aliases add no bare names"), so `string/concat` still resolves and nothing
    clashes; Arrow needed no other change. Where some of a module's names are wanted bare,
    `import data/string hiding (compare, concat, ...)` on the second import, as upstream's own
    modules do (`crypto/ml-dsa` pairs the two, `compiler/cinch/ownership`,
    `compiler/cinch/parse/retired`); a hidden name is gone under the qualifier too. *Change:*
    none needed now the alias form is known; a clash reported at an ambiguous bare use rather
    than at the imports would spare the files that never use the name bare.

89. **No tactic proves a three-term identity of wrapping additions.** At `078988572`
    `bv_decide` proves `wrapping-add-i64 (wrapping-add-i64 a b) c == wrapping-add-i64 a
    (wrapping-add-i64 b c)` but not the same law over three additions, `a + ((b0 + b1) + b2) ==
    ((a + b0) + b1) + b2` in wrapping I64; it reports "could not produce an independently
    checked certificate for this actual Core goal: disproved: actual Core projection succeeded;
    the checked bitvector certificate was not derived", for a goal that holds. `ring` and
    `grind` refuse it too, since neither reads `wrapping-add-i64` as ring addition modulo 2^64.
    It stops cinch-compression's checksum lemmas (deflate:kernel/matches-reference): Adler-32's
    eight-byte step against eight byte steps, both sums, and mod-base's folds modulo 65521
    (`x == fold16 x + (x >> 16) * 65521` for `x >= 0`; three folds and a subtraction landing
    below 65521 for `x < 2^48`), all refused by all three tactics; the CRC-32 table step against
    eight bit steps, a single XOR-and-shift identity, is proved (chatg, 2026-12-24).
    *Workaround:* none in the language found; the lemmas stay in the proof set as stated
    assumptions, labelled so, and conformance tests them on every zlib and gzip stream.
    *Change:* `ring` over `wrapping-add-i64` and `wrapping-mul-i64` as the ring Z/2^64, or a
    `bv_decide` whose certificate covers a few dozen additions.
    *On 078988572, 2026-12-24:* also refuses Adler-32's lane form, a 64-bit multiply by a
    constant of four 16-bit lanes, whole (cinch-compression 8c607d3).

90. **Under `import X as Y`, the seed refuses X's full path as a qualifier, and Stage 3
    accepts it.** With `import data/bytes as bytes`, writing `data/bytes/len-i64 (data/bytes/new
    3)`: at `078988572` the seed (stage0 of the bootstrap) says "cinch: 4:11: unknown name
    data/bytes/len-i64", and Stage 3 builds it, and the program exits 0 (chatg, 2026-12-24,
    held/0073-evidence-whole-module-imports.md, r1). The seed matches the target path only for
    an import that is not alias-only (`view_matches_qual` in seed/src/check.rs); Stage 3's
    `qualified-imports` (compiler/cinch/resolve/scope.cinch) adds both the alias and the path.
    The reference says `import mod as m` is "for qualified access only (`m/a`)", which reads as
    the seed's behaviour. So code that one compiler accepts, the other refuses. *Change:* one
    rule on both compilers, after upstream says which is meant.

91. **Stage 3 does not know the library's `InRange` alias: it is an unknown type.** At `078988572`, this program is refused by Stage 3 with "bootstrap.check:3:15:
    unknown type i.algebra$2farithmetic$2eInRange (unknown type constructor or unbound type
    variable: ...)" and run to exit 0 by the seed (stage0), chatg, 2026-12-24:

    ```cinch
    import algebra/arithmetic

    three: Int -> InRange 0 6 I64
    three x = 3

    main: Int
    main = if three 0 == 3 then 0 else 1
    ```

    Written qualified (`import algebra/arithmetic as arithmetic`, `arithmetic/InRange`) it is
    refused the same way. The same alias declared in the program (`type Within (lo: Int) (hi:
    Int) a = { x: a | lo <= x && x <= hi }`) builds on both. So every library module that
    states a result with `InRange` cannot be compiled from source by Stage 3:
    `data/time/weekday` (reached through `text/time/duration`) stops at its line 72.

    How far it reaches, on cincha, 2026-12-24 (each case run to exit 0 by the seed):
    - a. An alias exported by a module of the program resolves. `type Count = U32` and the
      same `Within` as above, exported from `units/count` and imported plainly, both build
      and run on Stage 3.
    - b. The library's plain alias resolves. A program naming `data/sql/kernel`'s
      `TxKernelPod = U32`, bare or qualified, passes the check. It then stops at
      "bootstrap.object: source and provider symbols collide" while compiling
      `data/sql/kernel`, and a program that imports the module without naming the alias
      stops there too. That is a separate fault, not this one: entry 12's,
      which `stage3/0002` fixes: the module's `by bv_decide` proofs name `gt-u8`, `ne-u8` and
      `ge-u64`, functions it imports from `data/machine`. On a Stage 3 with 0002 (chatg's
      `-up`, 2026-12-24), the collision is gone, and the program stops at a third fault while
      compiling `data/sql/kernel`: "packed module layer must contain only its own contract",
      not yet reduced.
    - c. The library's `NonZero a` (the same module, no `Int` parameters) resolves as a type.
      `three: Int -> NonZero I64` is refused later, at `==`, with "no instance for Eq refine
      (r :: I64) with NonZero integer-index r". `Within` from the program passes the same
      comparison, so this is a second difference from the seed, not yet reduced.

    So the unknown type is the library alias with `Int` parameters. `InRange` is the only
    one in the library. *Change:* Stage 3 resolves an imported type alias with value
    parameters as it resolves one declared in the program.
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): the seed accepts it; [iand675/cinch#302](https://github.com/iand675/cinch/issues/302) (open, related): names `InRange` as a type whose printed form loses its contract.

93. **`export module X` re-exports only the names of X its own module imported.** At
    `078988572`, module `p/m` has `import p/x (foo)` and `export module p/x`, and `p/x` exports
    `foo`, `baz` and a type `Kind` with constructors `Ka` and `Kb`. A program's `import p/m (foo,
    bar)` builds and runs on both compilers. Its `import p/m (baz, bar)` is refused by the seed
    (stage0) with "`p/m` has no member `baz` to import (as `baz`)" and by Stage 3 with the same
    words at bootstrap.resolve:2:1; `import p/m (Kind, Kb, bar)` the same way, for `Kind` on the
    seed and `Kb` on Stage 3. With `import p/x` whole in `p/m`, all of them build and run
    (cincha, 2026-12-24). The reference says `export module a` "Re-exports the entire exported
    surface of `a`" (reference/07-modules-and-packages.md), and learn/08-modules.md "the imported
    module `other`'s public names"; both compilers re-export what is in scope instead. A port that
    selects its imports (cinch-ports README, n10) meets it at every facade: cinch-slh-dsa's
    `slh-dsa/dsa` re-exports `slh-dsa/params`, so a caller selects the parameter sets from
    `slh-dsa/params`. *Change:* `export module X` re-exports X's whole surface, as the reference
    says, or the reference says it re-exports what its module imported.
94. **A store into a `Bytes` in a loop re-checks the object's header and reloads its data
    pointer on every pass.** At `078988572` + 0011, 0074, 0041 and 0042, a loop of
    `store-le64-at b i v` over one `Bytes` compiles to ten instructions a store where the store
    and the loop's bound and counter take five: each pass loads the object's header
    (`-0x8(b)`), masks it with `0xf800000000`, compares it with `0x4000000000` and branches to
    `cinch_bytes_set`'s slow path, then reloads the data pointer (`0x8(b)`) before storing. `b`
    and its header do not change in the loop, but both loads stay in it, presumably because
    nothing tells LLVM the data store cannot alias the header. tests/friction/94: store.cinch's
    8,192,000 stores take 82.3 M instructions at `--opt 2`, 10.1 a store; load.cinch, the same
    loop loading each word and mixing it in by a multiply, takes 49.6 M, 6.1 a load (cincha,
    2026-12-24). It costs cinch-compression's inflate about 14 M instructions a dickens inflate
    (2.35 M stores: literals and match-copy words), about 4% of the decoder.
    *Workaround:* none in the language; a program cannot hoist the check.
    *Change:* check the header once before the loop, or mark the payload as not aliasing the
    object (TBAA or `noalias` on the data pointer), so LLVM hoists both loads.

96. **Latent: two of Stage 3's in-place `Nat` taggings have no word-size gate.** `inline-known-unary`
    "NatFromI64" (`runtime-ir/ownership.cinch:805`, through `inline-nat-from-i64`) writes
    `(x << 1) | 1` for any non-negative `I64` on every target, and `array.cinch`'s
    `nat-from-i64-fast` writes it up to `2^62 - 1` (and for every value with `small-only`). On a
    32-bit target the runtime's `NAT_IMMEDIATE_MAX` is `2^31 - 1` (`abi.rs:356`), so a value above
    it would become a word the runtime does not read as that `Nat`. No reproducer at
    `078988572`: Stage 3 cannot build a 32-bit program there, since `--target
    wasm32-unknown-unknown emit object` stops at "runtime object target mismatch" with a
    bootstrap build's native base objects, and upstream's wasm cases run the Rust driver's
    codegen (`seed/tests/wasm_target.rs`). It becomes a wrong answer once Stage 3 has wasm32 base
    objects (cincha, 2026-12-24). *Change:* gate both sites on `program-word-bits` as 0074 gates
    its own `natFromI64` worker, or bound them at `2^31 - 1` on 32-bit; with a 32-bit case
    converting values above `2^30` and `2^31` once a reproducer can be built.

98. **A type and another type's constructor cannot share a name, and a program's own
    constructor captures an imported type of that name.** Stage 3 looks both up as one name. At
    `078988572` this program is refused with "bootstrap.check:1:1: ambiguous Source declaration
    owner: m.Main.Hash", printed twice, at line 1 whatever line the clash is on:

    ```
    data Hash
      | Sha: Hash
    data Mode
      | Hash: Int -> Mode
    pick: Hash -> Int
    pick h = 0
    main: Int
    main = pick Sha
    ```

    With the constructor renamed `Hashed` it exits 0. A constructor may have its own type's name
    (`data Box | Box: Int -> Box` runs). When the type is imported, nothing reports the clash: the
    program's constructor takes the name, and the type's bare use is refused with "promoted
    constructor requires arguments: PreHash", which names neither the import nor the
    constructor's declaration. The guide's chapter 8 says "Import order never silently shadows a
    name". Run with 0040, whose `crypto/ml-dsa` exports a type `PreHash`, beside a program's own
    constructor `PreHash`:

    | The program | Result |
    |---|---|
    | imports the whole module and never names the type | exits 0 |
    | imports the whole module and names the type bare | refused |
    | selects the type and names it bare | refused |
    | imports the module `as ml-dsa` and writes `ml-dsa/PreHash` | exits 0 |

    So importing by selection does not prevent it; naming the type only qualified does. Stage 3
    built with 0040 and 0043, which change only the library, on chatg, 2026-12-24
    (tests/friction/98); the Rust seed was not tried. cinch-ml-dsa met it when 0040 named the
    type `PreHash`.
    *Workaround:* rename the constructor, or leave the type out of the selection and qualify it.
    *Change:* keep types and constructors apart, so that a name in a type position is a type
    where one is in scope and a promoted constructor otherwise. Failing that, report the clash at
    the constructor's declaration, naming the type and, when it is imported, its import.

99. **A selection also binds its names under the module's last segment, so it can collide
    with another module's alias.** At `078988572`, with modules `m/x` (exporting `f` and `h`) and
    `n/x` (exporting `f` and `g`), this program is refused by Stage 3 with "bootstrap.resolve:2:1:
    ambiguous qualified import: x/f", though it never writes `x/f`:

    ```
    import m/x as x
    import n/x (f)

    main: Int
    main = if f 1 == 11 && x/h 1 == 3 then 0 else 1
    ```

    Both seeds (stage0 and the Rust seed) run it and exit 0. The cause shows in a program with
    only `import n/x (g)`: it may write `x/g`, a qualified name no import spells, and it builds
    and runs on both compilers. With `m/x` under an alias that is not `x`, the first program
    builds and runs on Stage 3. The same results come from Stage 3 bare and with the series, on
    chatg, 2026-12-24 (tests/friction/99). A port meets it when it aliases `data/bytes` as `bytes`
    and selects from a module of its own whose last segment is also `bytes`: cinch-parquet's
    `parquet/rle` and `parquet/assemble`, which select `set-u8`, a name both modules export.
    *Workaround:* give the aliased module an alias no other import's last segment takes.
    *Change:* a selection binds only the names it lists, bare, and an alias is the only way to
    get a qualifier. Failing that, the import rule says it plainly: a module imported by selection
    also lends its last segment as a qualifier, so no alias may reuse another imported module's
    last segment, and Stage 3 reports the clash at the alias, naming both modules.

110. **A `case` on a call with a computed argument is refused when the call's result type names its
    parameter.** With

    ```
    cap: (n: I64) -> Option { r: I64 | r <= n }
    cap n = Some n
    ```

    `case cap (wrapping-sub-i64 n 1) of ...` is refused by plain Stage 3 at `dd48b4847` (cinchb,
    2026-12-24) with "typed core contains an unresolved scheme or error term: m.Main.f: a clause
    body is not scoped", at `1:1`, with no line of the program. `let k = wrapping-sub-i64 n 1 in
    case cap k of ...` builds, and so does `let v = cap (wrapping-sub-i64 n 1) in case v of ...`.
    The seed at `078988572` accepts and runs all three (chatg, the same day). The two compilers were
    at different commits, so the seed is still to be run at `dd48b4847`. The programs are in
    tests/friction/110.

    *Cause*, read in the source; the third program was written to test it, and builds as it
    predicts. The elaborator binds a computed argument to a hidden `let`
    (`materialize-dependent-view`, `infer/singleton.cinch`), so the call's type names a variable
    bound inside the call. A `let`, a `do` step and a binding group each test for that
    (`let-result-escapes`) and move the hidden `let` outward. The three `ECase` rules in
    `infer/expr.cinch` do not, so the patterns' types name it out of scope. By reading, upstream
    `c8348fcce` has the same three rules. Entry 16 gives the same message for a `let`-bound lambda;
    whether one fault causes both was not examined.

    *Here:* cinch-compression's `deflate/gzip`, passing what is left of its output limit to an
    inflate whose result says it stays within that limit.
    *Workaround:* bind the argument with `let`.
    *Change:* `main/0084`, written and not built.
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): the seed accepts all three programs.
116. **A function whose result type names its parameter cannot be called on its own result.** With
    110's `cap`,

    ```
    f n = case cap n of
      Some a -> (case cap a of
        Some b -> b
        None -> 0)
      None -> 0
    ```

    is refused by plain Stage 3 at `dd48b4847` (cinchb, 2026-12-24) with "independent Core typing
    disagrees with the declaration or term: m.Main.f", at `1:1`. Calling a second function there,
    `lid: (m: I64) -> Option { s: I64 | s <= m }`, builds: the same form with other names. The seed at
    `078988572` accepts and runs both (chatg, the same day). The two compilers were at different
    commits, so the seed is still to be run at `dd48b4847`. The programs are in tests/friction/116.

    *Cause:* not 110's. Were a hidden binding left inside the call, `lid a` would be refused too, and
    by 110's message: that test (`typing-definition-contracts-closed`, `typing.cinch`) comes first and
    passes here. What the refused program has and its control has not is one declaration used twice,
    the second inside the first's pattern, so both types carry the same binders. That points to a
    clash of binder identities in the second check of the elaborated term
    (`definition-structure-closed`). Which comparison fails was not found by reading.

    *Here:* met while looking for the smallest form of 110. No port needs it yet.
    *Workaround:* give the second call a function of its own.
    *Change:* accept the call; until then, name its line.
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): the seed accepts both programs.
117. **A proof cannot be applied to a computed argument.** For a proved `assoc x y z`,

    ```
    use x y z t = assoc x y (wrapping-add-i64 z t)
    ```

    is refused by plain Stage 3 at `dd48b4847` (cinchb, 2026-12-24) with "type mismatch: expected
    fn:prim/machine.wrapping-add-i64 z t, found ((prim/machine.wrapping-add-i64 z) t)", at the
    argument. `by simp [assoc]` proves the same statement. The seed at `078988572` accepts both
    (chatg, the same day). The two compilers were at different commits, so the seed is still to be
    run at `dd48b4847`. The programs are in tests/friction/117.

    *Cause*, by reading: not 110's, as nothing is out of scope. One call is spelled in two ways that
    the comparison does not equate. A statement's call becomes the head `fn:prim/machine...` applied
    to its arguments (`infer/promoted.cinch`, where `lookup-bv-index-sig` knows the name). An
    argument's call is read back from its elaborated term, one application at a time under the plain
    name (`actual-bisim-index-in`, `core/reduce.cinch`, has that form; that this call reaches it was
    not confirmed).

    *Here:* cinch-compression's Adler-32 lemmas, which carry a fact proved for any value to an
    expression of a word's bytes.
    *Workaround:* `by simp [lemma]`, if the lemma's own proof is a tactic. Otherwise take the
    equality as a hypothesis of a helper lemma, and rewrite with it.
    *Change:* compare the two spellings as equal, or spell both one way.
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): the seed accepts both programs.
119. **The seed refuses a range proof over `I64` that Stage 3 accepts.** The guard rules out overflow
    by comparing in `Nat`:

    ```
    cut: (0 <= pos, 0 <= len, pos + len <= n) => (n: I64) -> (pos: I64) -> (len: I64) -> I64
    cut n pos len = pos

    slice: I64 -> I64 -> I64 -> I64
    slice n pos len =
      if 0 <= pos && 0 <= len && len <= n && nat/from-i64 pos <= nat/from-i64 n - nat/from-i64 len
        then cut n pos len else -1
    ```

    Plain Stage 3 at `dd48b4847` builds and runs it. The seed at `078988572`, with cinch-patch-series'
    seed patches, refuses the call: "the obligation `(pos + len) <= n` needs `Dec` evidence or a
    branch fact at this use ... no evidence for `(pos + len) <= n` is in scope here" (both cincha,
    2026-12-24). At `dd48b4847`, with the same patches, the seed refuses the same guard in cinch-arrow's
    `buf-slice`, by the same message. The program is tests/friction/seed/119.cinch.

    *Cause:* not looked for. In programs cut from arrow/buf the seed also refused `nat/from-i64 pos + nat/from-i64 len
    <= nat/from-i64 n`, `checked-add-i64` with a test of its result, and `case decide (pos + len <= n)`,
    the form the message suggests, for which it gives entry 3's refusal.

    *Here:* cinch-arrow's `buf-slice` and `view-cut`, so the port builds on Stage 3 only.
    *Workaround:* none found that keeps the proof on the seed.
    *Change:* the seed carries `Nat` comparisons of `nat/from-i64` to the `I64` obligation, as Stage 3
    does; or the reference says which of the two decides what a program may prove.

118. **A `let` inside a value takes over an outer variable of its name, and the answer is silently
    wrong.** With

    ```
    cap: (n: I64) -> Option { r: I64 | r <= n }
    cap n = Some n

    f: I64 -> I64 -> I64
    f m n =
      let v = (let n = wrapping-sub-i64 m 1 in cap n)
      in n
    ```

    `f 10 100` is 9 from plain Stage 3 at `dd48b4847` (cincha, 2026-12-24), and 100 from the seed at
    `078988572`. No error is reported. Renaming the inner variable, or a result type that does not
    name the argument, gives 100 on both. The two compilers were at different commits, so the seed
    is still to be run at `dd48b4847`.

    *Forms.* Wrong: a `let`, a `let` whose value is checked against a refined type, a `do` step
    (`v <- ...`), a second line of a `let` group, a `let` two deep, and a `where`. Refused instead: a case
    pattern, a tuple pattern, a lambda's variable, a nested `do`, a `do` step with a `let` line, a tuple
    holding the value, and a `case` on it. Right: a `let` line of a `do`. Not tried: a `where` inside the
    value itself.

    *What the checker accepts.* It reads the same variable as the compiled program, so in the module
    that defines the function a false statement passes and its true counterpart is refused: a result
    or an argument bounded by 9 where the source passes `n`, and `f m n == wrapping-sub-i64 m 1` by
    `bv_decide`. A module that imports `f` reads the source's meaning: there `f m n == n` is proved, the
    other is refused, and `f 10 100` is 100, though a wrapper beside `f` still gives 9. So one function
    has two contradictory proved facts, one in each module. They were not joined into one false
    statement: citing an imported lemma about an I64 function is refused, honest or not ("ill-sorted
    proof predicate"). The seed refuses the false bound and the false equation.

    *Memory.* No fault seen. A false bound relied on by another module, for a load with no other guard,
    held of the compiled value each time: the value was the wrong one, within the bound.

    *Cause.* A `let` whose variable the value's type mentions is moved outward, to keep the type in
    scope. `check-refined-binding`, `infer-let-binding` and `bind-do-value` (`infer/expr.cinch`) bind it
    there under its source name, and names are looked up by name.

    *Here:* nowhere. A text search of every version of every `.cinch` file on every branch of our ports
    (2026-12-24) found no function with the form. It does not see names a macro makes, nor Cinch text
    held in other files.
    *Workaround:* give the inner variable a name of its own.
    *Change:* item 0086, which binds the moved `let` under a hidden name. The programs are in
    tests/friction/118.
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): Stage 3 accepts a false bound that the seed refuses.

120. **A pattern variable with the scrutinee's name means the scrutinee, and the answer is silently
    wrong.** With

    ```
    rest: List I64 -> List I64
    rest xs = case xs of
      x : xs -> xs
      [] -> []
    ```

    `rest [1, 2, 3]` has three elements from plain Stage 3 at `dd48b4847` (cincha, 2026-12-24), and two
    from the seed at `078988572`. No error is reported. Naming the tail `ws` gives two on both. The
    compilers were at different commits, so the seed is still to be run at `dd48b4847`.

    *Forms.* Wrong: a list pattern, also under a guard. Refused, where the seed accepts:
    `case p of (p, q) -> p` ("type mismatch: expected Int, found (Int, Int)"), and recursion on the
    reused name ("not proved terminating"), so it does not loop. Right: `Some n` on `n`, and a plain
    variable pattern, where both readings are one value. Open: whether a false bound or equation is
    accepted this way.

    *Cause*, by reading: `proof-case-alias` (`infer/singleton.cinch`) gives a `case` on a local its
    refined value by a new binding under the local's name, in front of the pattern's variables, and
    names are looked up by name.

    *Here:* nowhere in our ports, by the search of friction 118, which has the same blind spots.
    *Workaround:* give the pattern variable a name of its own.
    *Change:* item 0087, which binds the refined value under a hidden name where the pattern has
    taken the local's; not built yet. The programs are in tests/friction/120.

114. **`bv_decide` reads no class operator, and its refusal names nothing.** A goal whose function
    uses `+`, `>=`, `>>` or `&` is refused even on `I64`, where the instance is a known constant:
    "bv_decide could not produce an independently checked certificate for this actual Core goal:
    actual Core/primitive projection declined". Each of these was compared with its named primitive:

    | The function | Against | Result |
    |---|---|---|
    | `with (add = WrappingAddI64) in a + b` | `wrapping-add-i64 a b` | refused |
    | `a >= b` | `ge-i64 a b` | refused |
    | `a >> 13` | `wrapping-shr-i64 a 13` | refused |
    | `a & b` | `bit-and-i64 a b` | refused |

    Functions on the named primitives are proved. No other proof was found that links the two
    forms: on `crypto/ml-dsa`'s `add-q`, `by simp`, `by grind`, `by decide` and the term `Refl`
    fail too. The same message comes when a call has already been reduced to a constructor:
    `adrs-of (addr-for-tree l t)`, where `addr-for-tree` only builds a record (cinch-slh-dsa,
    `for-tree` in proofs/slh-dsa-address.cinch). Plain dd48b4847, on cinchb, 2026-12-24
    (tests/friction/114). This is the seed log's 34, on Stage 3.
    The standard library is written with the operators, so a private function copied from it word
    for word cannot be the subject of a `bv_decide` lemma. cinch-ml-dsa proves the named form and
    compares the two by running every input (proofs/ranges.cinch), which only a small domain allows.
    *Workaround:* write what is to be proved with the named primitives; take a record as an
    argument before stating the goal about it.
    *Change:* unfold an instance that is a known constant before projecting. Failing that, name
    the term that could not be read.

## To recheck on Stage 3

What the seed's parser and checker accepted or reported, which Stage 3 decides with its
own. Each joins the log above when it reproduces there, and is dropped when it does not:

- Seed log 9: A user type named `Array` gives an error about exports.
- Seed log 10: An `else` at its `if`'s column inside a `do` or `case` block starts a new statement.
- Seed log 12: The termination rules are learnt by compiling.
- Seed log 13: `#[diverges]` is refused on a foreign import, though the docs use it there.
- Seed log 14: `main` with two effects needs the form one tutorial page shows.
- Seed log 19: A second definition of a name is reported as an arity error.
- Seed log 22: A keyword used as a parameter name is reported as a missing `=`.
- Seed log 25: A type of your own named `Task` is linear.
- Seed log 26: `%` is refused inside a proof over naturals.
- Seed log 27: `bv_decide` refuses an equation whose sides come from different widths.
- Seed log 28: Whether an imported module's `bv_decide` proof checks depends on the rest of the program.
- Seed log 31: No law over an index times a stride can be proved on `I64`.
- Seed log 32: `&&` is refused in a proof's statement, with a carrier message.
- Seed log 41: Two parse errors that name the wrong thing.

Not carried, as they concern the seed's own build, command line, code generation or
speed: seed log items 1, 2, 3, 4, 5, 17, 18, 20, 21, 29, 35 and 40.
    *Upstream issues:* [iand675/cinch#305](https://github.com/iand675/cinch/issues/305) (open, related): Stage 3 gives a wrong value where the seed gives the right one.
