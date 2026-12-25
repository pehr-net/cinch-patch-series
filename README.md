# Changes offered to Cinch: the Cinch Patch Series

The Cinch Patch Series, one of our three Cinch projects (the fork's `pehr/projects` branch has the table):
patches against Cinch at commit `e5cec2255531`, the pin in the private runner's `infra/conf.py`, from what the
ports and the bindings taught us. Each item goes upstream only when Pehr decides to send it,
and the reason it would be valued upstream is written beside it, because a finished patch is
not by itself a reason. One has been sent and merged: 0014, as iand675/cinch#351. One is posted
and open: 0071, as iand675/cinch#389.

The commands named `infra/...` below are the private runner's: the maintainers' tooling that
builds Cinch with these patches on their own machines. `pr.py` runs here, with the runner's
checkout named by `CINCH_SERIES_RUNNER`.
The [friction log](friction.md), what using Cinch taught us item by item, is the series' input.

What `pr.py` asks of a runner, so that you can write one for your own machines:

- r1. **The modules** its docstring names, in `infra/` of the checkout `CINCH_SERIES_RUNNER` names:
  how to reach a machine, the sandbox a build runs in, and where a plain Stage 3 stands.
- r2. **The base**: `--base REV`, a revision of the machine's clone of Cinch. The check prints the
  full commit it used.
- r3. **The compiler**: `--compiler TREE`, or `CINCH_SERIES_COMPILER`, a Cinch tree on the machine at
  exactly the base, unpatched, with its Stage 3 built. It seeds the check and gives the results
  on plain upstream that the item is judged against. A tree at another commit is refused.
  `TREE.lock` is held shared while the check runs, so whatever manages the tree can tell it is in
  use. A runner may choose instead, by a function `base_compiler(machine, base)` in its
  `stage3.py`.
- r4. **The phases**: `--phase build` needs a machine's build capacity (`--jobs N` of it) and keeps
  the tree; `--phase test` runs the remaining gates on that tree and removes it. Together they are
  the whole check, so a runner can build several items at once and test each as it is ready. A
  check that ends leaves its logs, bundle and base results (one made wrong goes with `pr.py forget RECORD --base COMMIT`); `--keep` leaves its trees too.
- r6. **The wide gate** (`wide.py`): every upstream `seed/tests` suite with the item applied, on the
  seed and on Stage 3, judged against plain upstream test by test. The corpus suite is left to the test phase, which judges
  every case, so a combined branch needs that phase too. An item
  that changes `compiler/` or `seed/src` can break a suite it never touches, so its check says a
  wide run is owed, and it needs one before it is posted: `--wide` in a whole check, or `--phase
  wide` on a kept tree, whose item may be a branch combining several. `pr.py base seed` and `pr.py
  base stage3` make upstream's own results, once per base revision, for every item to read; both
  sides run on one machine, since a result may depend on it. It is hours of work: `--jobs N` is for
  each side, failures print as they land, and `--first SUITE` puts a suite early.
  For early evidence, `--phase wide --side stage3 --suite A --suite B` runs only what it names, on
  the item and, where not yet kept, on the base; it says that the whole run is still owed. Each named
  suite's line counts the tests that pass on the base, the only ones that can show a fault in the
  item; one with none `says nothing`, and a run of nothing else ends `NO VERDICT`, never PASS.
- r5. **The record**: a check that passes leaves `N.bundle`, the branch, and `N.json`: the item, its
  commit, the base, the compiler and the commit that compiler was built from.
- r7. **Taking a branch**: `pr.py take N` leaves the `passes on base: REASON` comment lines, which the
  gates read, out of the commits it makes as `pr/N`. It lists them, and refuses if anything else
  would differ from the tree that was checked, which stays as `refs/checked/N`.
- r8. **Upstream's builds test a merge**, the branch with the main of that moment, so a check's
  first gate is that merge too: with the newest upstream main fetched, through their own quick steps
  (`ci/run.sh layout diagnostics`) and the tests of the tool crates that need no built compiler. A
  conflict fails it, and so does a change to a main-only file, since upstream's integration train
  leaves such a branch out (the list is read from its script). It also shows the item's last whole
  check on that machine: whether it was of the same change, how far main has moved since, and which
  files both changed. `pr.py merge N` (`--branch pr/N` for a taken branch, `--base REV` for the
  revision an item's patches stand on) runs that gate alone in a minute or two, beside any running
  check: before a long check starts, and again just before the branch is posted, since main moves.
  Not covered here: the ladder from upstream's pinned stage 0 (a check starts from a built Stage 3),
  the Stage 3 language server and model command tests, `cinch-tooling`'s test of parallel builds, the
  packaging step, arm64 and macOS, and the website's steps.

**The compiler patches are parked** (Pehr, 2026-12-20) in `parked-seed/`. Each changes the
Rust seed (`seed/`, Stage 0), which bootstraps Cinch; the compiler users install is Stage
3, written in Cinch (`compiler/`), with an optimiser of its own. Every speed figure below
was measured on the seed. Performance work starts again from an evaluation on Stage 3
(cinch-arrow's docs/stage3-evaluation.md); a parked patch returns only
where Stage 3 shows the same gap, then changed where Stage 3 has it.
`parked-seed/compiler/0008-*` and `0009-*` (a literal reaching a callback through a join
point; no literal clone of a parameter the recursion changes) were built and measured on
main only and never entered the table below. `infra/upstream.py` applies `compiler/`,
which holds only the seed half of a checker change our code needs ("Seed halves" below), and
the documentation patches.

- **A compiler patch states which compiler it changes, and is measured on Stage 3.** A
  speed gap is real for users only where the compiler they install has it.

**Every item is held** (Pehr, 2026-12-20). Where a branch upstream already does the same
work, we expect that branch to land, and offer nothing that would compete with it.

## Rules for a compiler patch

- **Our code compiles on both compilers, the Rust seed and Stage 3** (Pehr, 2026-12-21). A
  form one of them refuses is not written in our code until both accept it, so a checker
  patch that admits a new form comes as a pair, one change to each compiler, each proved
  on the same accept and refuse cases. The seed half lives in `compiler/` (applied by
  `infra/upstream.py`), the Stage 3 half in `stage3/`, and each row names its partner.
- **A speed patch must not leave the more strongly stated form behind.** Cinch's point is
  code whose properties the checker proves, so a patch that speeds up code in its cheapest
  form (wrapping `I64` positions) and not the same code stated more strongly (exact `Nat`
  positions, bounds as evidence) widens the price of stating it, and a production team then
  picks the cheap form. Every speed patch is measured on both forms of one workload, and
  the series is extended until the strong form is within noise of the cheap one, or the gap
  is named with its cause as the next item. The workload is cinch-flatbuffers' reader
  bench: `python3 infra/run.py --bench --stage3` there times the shipped reader on `I64`
  positions against one on `Nat` positions, 2M table reads each; both are proved in bounds.
- **Speed is Stage 3's** (Pehr, 2026-12-22). Stage 3 is the compiler users install, and
  its behaviour and speed are where Cinch succeeds or fails; nobody needs the Rust seed to
  be faster. A patch's speed is measured on Stage 3, and the seed's own speed is not a
  question we pursue. The seed still has to accept and refuse what Stage 3 does.
- **A speed patch's evidence names each logic mistake it could make** (Pehr, 2026-12-25), and
  for each one the proof that rules it out, or the test where no proof can reach. It ends with
  what stays uncovered. A port's proofs are about its source: they cannot see a compiler patch
  that turns right source into wrong code. So a patch that changes the code Cinch emits carries
  its own argument that the new code means what the old did, and the ports' conformance suites
  run with it and without it, on the same inputs, with the same answers.
- **A speed gap that can be closed without weakening a proof is closed in the compiler,
  not in every program.** Where today's compiler is fast only when the author restructures
  code by hand (a branch per width so constant-argument clones fire, `if` in place of
  `case decide`), and a compiler change can give the plainly written form the same speed
  with the same proofs, that change is a patch here. A workaround a library documents is
  paid again by every developer who writes the next loop; a patch is paid once. The hand
  form stays only until the patch lands, and the patch is measured against it.
- **A design change stays out of the series** (Pehr, 2026-12-23). The series is small,
  diagnosable fixes, each for a problem a maintainer can reproduce in a few lines. A change
  to how Cinch compiles or runs everything (self tail calls made jumps, faults in a call
  made errors rather than aborts) is a design question upstream will have views on, and
  beside the small fixes it would have the series judged by its riskiest member. Such a
  change, if written, takes its own `00xx` number under `held/`, is marked there as not for
  the series, and is built only in a lane of its own (`infra/stage3.py --only ... --subset
  NAME` in the private runner), so the main lane, and everything measured or tested on it, keeps
  the series alone. It reaches no `pr/` branch of the fork. What goes upstream first is the
  problem, as a few-line reproduction, not the patch, and only when Pehr sends it. A small,
  local fix met on the same road (friction 36's lent pointer) joins the series on its own
  merits. The first case is PL/Cinch: cinch-postgres' "What PL/Cinch proper still needs".
- **Every compiler we build runs the programs whose answers we know** (Pehr, 2026-12-25).
  `onbuild.sh` runs the friction log's cases on it and prints what changed since the last build of
  the same patch set: a fault that is gone, whose patch may go, and a program that used to be right
  and no longer is. It reports and fails nobody's build. So a program in `tests/friction` states its
  right answer in an `-- expect:` line, and names the item that repairs it in a `-- needs:` line.
- **Fetch upstream every few hours while working on a patch** (`python3 infra/upstream.py
  --watch`). Main merges dozens of compiler changes a day; a patch is checked against
  today's main, and against any branch doing the same work, before it is called ours to
  offer.

## How an item reaches upstream

Each item goes as its own pull request, and only when Pehr decides to send that item.

**A working branch may be public before it is a pull request.** Pehr's rule: "Our
preliminary working forks can be public but shouldn't become a PR until we have all the
details in our patch-set repo." So a `pr/NNNN` branch may be pushed to the fork once
`publish_check` passes, and none becomes a pull request or an issue upstream until this
repository holds its whole write-up: where the problem comes from, how far it reaches, the
search for similar cases, tests that show the problem, and tests that mark the edge of what
the change makes work. Sending each one stays Pehr's decision, item by item.

- **The fork** is `github.com/pehr-net/cinch`, made with upstream's `main` only. A pull
  request's branch is pushed there and opened against `iand675/cinch` `main`.
- **Branches are built and tested in the VM** and carried to wasilla as a git bundle, then
  pushed from `~/src/cinch-fork.git`, a bare copy that is never checked out and has hooks
  off. The GitHub token stays on wasilla, never in the VM, where Cinch code runs.
- **Upstream's form, from its `AGENTS.md`.** A checker feature is done only when the
  self-hosted compiler matches the seed, which is our own pairing rule. Tests are Cinch
  files under `seed/tests/cinch/<suite>/<case>.cinch` carrying a `-- expect:` comment
  (`check`, `refuse "needle"` or `run N`), loaded with `common::cinch_corpus::source`, and
  run through `common::source_frontend` so the same case passes on the seed and, through
  `tooling/run-stage-targets.sh --stage 3`, on Stage 3. Our accept and refuse cases become
  those files. The gates a lane keeps are the Stage 3 fixed point
  (`tooling/bootstrap.sh --seed-stage3 auto check`), `cargo test --lib`, smokes and leak
  checks. Upstream's lanes are `lane/<name>` branches landed by its integration train; a
  pull request from a fork waits for a maintainer to board it.
- **Every pull request is prepared for `train:ready`** (Pehr, 2026-12-24). Upstream lands work
  only through its integration train (`tooling/integration-train.sh`), which takes the pull
  requests a maintainer has labelled `train:ready`. We cannot set the label, so each pull
  request is one a maintainer can label without asking us anything. Before it is posted, and
  again before it leaves draft:
  - it targets `main`, and merges cleanly with upstream's newest `main`, fetched that hour;
  - upstream's quick steps (`layout`, `diagnostics`) pass on that merge, since the merge is
    what upstream builds: `python3 pr.py merge N`. A compiler file at its line ceiling
    (`tools/cinch-tooling/src/layout.rs`) is split first, in a commit of its own, never
    raised;
  - it is checked against upstream's other open pull requests, `python3 upstream_conflicts.py
    --repo CLONE --fetch`, and any printed as `unread` is read first (`reports/upstream-prs.md`);
  - it changes none of the files the train keeps for `main` (`MAIN_ONLY_FILES` in that
    script: the stage 0 and library provider locks and the telemetry baseline). A fix that
    needs a pin to move leaves that part to upstream and says so;
  - the full check has passed on the code as sent.

  Once posted, upstream's own compiler builds on it have to go green. If one fails for a
  reason of ours, the pull request goes back to draft until the fix has passed a full check.
  `train:conflict` or `train:failed` on it is ours to fix the same day. We never ask for the
  label.
- **A branch holds one improvement and nothing else:** its commits and the cases that show
  it. Each message stands on its own: it names no repository of ours, and every claim in it
  is one a maintainer can see from the branch, a test case or a reproducer in the message.
  The friction log stays in our README and is not sent; a documentation fix found there
  reaches upstream as a docs branch like any other.

## Deferred patches

A number the hub has given to an item nobody has started, with what is known of its cost.

- a. **0072, `String` as an export parameter.** Deferred (2026-12-24). Meanwhile an exports
  module takes `Bytes` and calls `from-bytes` itself, so the UTF-8 check is Cinch code the
  proofs cover, and the loader and the macro pass a Python `str` or a Rust `&str` as its
  UTF-8 bytes (cinch-ports docs/callable.md). 0062 copies `Bytes` in; a `String` also needs
  the bytes validated and wrapped in a `StrBuf` block at the export's entry. Two routes, as
  measured on `078988572`:
  - The stdlib's own `utf8-valid-from` from the bridge, about 100 to 150 lines over both
    compilers. The bridges run in post-pass, so the validator must be an export root when an
    export takes a `String`; it is `#[multiversion]`, so the bridge picks its dispatch symbol
    (`$mv_base`, `$mv_hw_N`); it consumes its `Bytes`, so the bridge dups first and passes
    `Nat` 0 in `Nat`'s word encoding; the `StrBuf` block is allocated with `String`'s checked
    descriptor (Stage 3's `request-shape` and `allocate`, the seed's `string_block_word`); and
    the seed's export entry has no path yet to call any worker but the export's own.
    `from-bytes` instead avoids the dispatch but returns `Option String`, so the bridge reads
    `Option`'s niche layout.
  - A runtime C operation (`cinch_utf8_valid`), about 40 lines: a Rust function, one entry in
    the runtime C ABI manifest both compilers share, and a declaration in each. Not taken,
    because it grows that ABI and puts the check outside Cinch code.

## Stage 3 compiler (`stage3/`)

Patches to the self-hosted compiler (`compiler/`) and its build crate
(`tools/cinch-bootstrap`), against main `afc1a8f94` (2026-12-21), built with
`python3 infra/stage3.py build --patched` (applies `stage3/*.patch` in order, in
`work/cinch-stage3-up`, and stops at one that does not apply) and used with
`infra/stage3.py program --patched` (whose driver links the patched crate).

**Each patch is one change for one reason, and stands alone.** No two touch the same
function; two share a file (0009 and 0013 both edit `core/reduce.cinch`, in different
functions). Each applies by itself to main and in order (`git apply --check`, 2026-12-21). Where one
patch's evidence needs another's, the row says so: 0009's region case needs 0003, its plain
case does not. Built alone to Stage 1 (`infra/stage3.py build --only N --stages 1`,
2026-12-21): with 0009 only, a plain `Box`'s guarded `get` is accepted and its unguarded
and off-by-one calls refused, while a region `Box`'s `get` cannot be declared; with 0003
only, the region `get` is declared and every guarded call, plain or region, is refused. With 0013 only, `i <= wrapping-sub-i64 n 4` under `0 <= i` and the bounded `wrapping-add-i64` guard are accepted before a word load, and the open sum, the off-by-one, the wrapping subtraction and the missing lower bound refused; with 0012 only, all of them are refused. A patch that does two things is split, and a fix found while writing one is
its own patch. No upstream branch touches these spots (0001 and 0002
checked 2026-12-20 over the 80 most recent). The number 0005 is unused (its first form is in
`superseded/`). `held/0010` is the export half of friction 9's fifth gap, not applied: alone
it moves the refusal from the exporting module to every module that imports it. `held/0058-*`
(a Stage 3 half and a seed half) removes the `cinch_` symbol's exemption from the rule that a refined
foreign result needs `#[trust-contract]` (friction 71): upstream's own test asserts the exemption, so it
is held, and if it goes it starts as a question to upstream rather than a patch. Arrow needs none of it: with 0001 to 0013, `main.cinch` runs and the
integration driver passes the gold files, 91 of 91 (2026-12-21). With 0015 added, the
patched series builds itself through stage 3 and the driver Stage 3 builds passes the gold
files, 91 of 91 (`infra/stage3.py gold --patched`, chatg, 2026-12-23). 0037 to 0039
change `cinch pkg`, not the compiler: 0038 and 0039 share `pkg/install.cinch` and 0039
applies only on 0038, whose `git-checkout` it calls for a git source's identity (rebased onto
`078988572`, the pin, on 2026-12-24). The seed already does all three,
so none has a seed half.

**A number names one change, across every directory.** `compiler/0004` and `stage3/0004` are
one fix made in each compiler, `tests/0004` is `compiler/0004`'s test, and so on, so a new
change takes the next number unused in all of this repository, whichever compiler it is for.
0015 is the first Stage 3 change with no seed half. The rule covers the fork's branches too,
whoever writes them: a revision of a patch is a different patch and takes its own number
(0017 to 0035 revise earlier ones, below), and a documentation branch keeps its `d` with a
number from the same sequence.

**Patch numbers taken.** As with friction.md's ledger, a number is taken when the hub gives
it, before its patch is written; ask the hub for the next one rather than taking a gap, and
add the line here when it is given. Each line names the change and the workspace writing it.

- a. 0041: the rc session's (P2), with 0042 and 0051.
- b. 0042: borrow inference reads a bytes store as a load (the rc session, workspace rcfix).
- c. 0043: ML-DSA's helpers are branch-free (workspace mldsa).
- d. 0044: held, a proved byte access goes without its range test (the proofs pilot).
- e. 0045 to 0047: the bytes access codegen (workspace bytecg).
- f. 0048: a case on `array-get` builds no `Option` (workspace p3).
- g. 0049: a tuple of two or three words is returned in registers (workspace unbox).
- h. 0050: the library provider with the stage runtime, re-pinned to `e5cec2255` (workspace relgraph).
- i. 0051: the rc session's (P2).
- j. 0052: a guarded runtime intrinsic's declaration states its precondition (the byte accesses, `nat/sub`, `nat/to-i64`), friction 60 (workspace prover). Held: upstream's own fixtures declare the accesses unguarded (`held/0052-issue-draft.md`).
- k. 0053: a wrapping step bound by `let` or passed to a precondition keeps its exact value (workspace prover).
- l. 0054: the count of obligations discharged and refused, for the kit's prove step (workspace prover).
- m. 0055: ML-DSA's scalar core, proved (cinch-ml-dsa's proof set).
- n. 0056: an imported dependent scheme resolves, so a handle carrying its bound crosses a module, friction 15 (workspace prover).
- o. 0057: the `FixedArray` index hole, friction 70 (the trust-base session).
- p. 0058: the `cinch_` prefix exemption, friction 71 (the trust-base session).
- q. 0059: a measure that projects a field is exported, friction 15 (workspace prover).
- r. 0060: an interface entry for a function by identity, friction 15 and 9 f (workspace prover).
- s. 0061: a proved call goes direct (the Parquet session).
- t. 0062 to 0065: the export routes.
- u. 0066: effects of a redeclared intrinsic (the effects session).
- v. 0067: method resolution and inlining (the ML-DSA session).
- w. 0068: a self tail call in CPR (the effects session).
- x. 0069: `Nat` as machine words.
- y. 0070: `release_graph`'s walk; held, since real programs gain under 0.2%
  (held/0070-batched-release-walk.md).
- z. 0073: an import form opening no bare names; dropped, since `import X as x` already is one
  (workspace imports, held/0073-evidence-whole-module-imports.md).

- za. 0071: a finalized block's reclaimer on the fast free (the relgraph session). Posted
  2026-12-24 as iand675/cinch#389, at `cda0f3456`.
- zb. 0072: `String` as an export parameter, deferred (the export routes).
- zc. 0074 to 0079: taken; 0080: the line of an imported declaration in its errors (0056's sister).
- zg. 0084: a `case` on a call with a computed argument, friction 110 (workspace deflate-proofs).
- zi. 0086: a moved `let` is bound under a hidden name, friction 118 (workspace deflate-proofs).
- zj. 0089: an export called from a C thread (upstream issue 379). 0090: `CINCH_HEAP_LIMIT=0` (upstream issue
  354).
- zk. 0091: `filter_tests` writes its fake cargo from a child process (workspace trustbase). Held on Pehr's word, 2026-12-25: for our own runs, not to be sent.

0092 is the next free number.

The `crates` and `pypi` routes (cinch-bindings' project/README.md, "Calling Rust and Python") need no patch
and have none: a foreign import's symbol is any string and Stage 3 emits it as written, so
the driver builds the bridge the symbols name. What a route-gated Stage 3 option could add,
if one is wanted, is in cinch-bindings' docs/cross-language.md, "The crates and pypi routes".

| Patch | Friction | What it changes | Evidence | Why upstream would want it |
| --- | --- | --- | --- | --- |
| `stage3/0001-*` | 11 | When a module's generated units cannot be indexed, the refusal names the cause (a unit the library object already provides, a unit emitted twice, a unit with no symbol), the symbol, and the unit row's text fields; before, all three said only "source and provider symbols collide" | The FlatBuffers build went from that sentence to "unit flatbuffers/build.abs-of is already provided by the library object", which led to the reproducer behind 0002 in one run. One new function beside the check; the three call sites print it; no signature changes | A refusal that names nothing cannot be acted on by the person who hits it, and this one fires on ordinary user code (0002) |
| `stage3/0002-*` | 12 | A module's default library roots exclude definitions of other modules when the compile knows its own (the export contexts name them); with no contexts nothing changes | Eight-line reproducer in the patch (a library module's proof mentions an imported function): refused on Stage 3, exit 7 on the seed and on Stage 3 with 0002. It unblocked cinch-flatbuffers' whole suite. Four lines changed. **Known fault in the form carried here:** an instance method with a condition of its own (`apply-op: (y <= x) => ...`), exported from a module, is refused with "conditional method has no compiled object unit", where Stage 3 without 0002 builds it. No port has an instance. The repaired form (5a8862a3f) replaces this one together with 0086 and 0087 | Any library module that proves something about an imported function cannot be built on Stage 3: the proved style the docs teach fails exactly where code is split into modules Part of [iand675/cinch#305](https://github.com/iand675/cinch/issues/305). |
| `stage3/0003-*` | 9 | A precondition may call a word-valued function whose signature has quantifiers (`forall {s: Region}.`): `lookup-forall-bv-result` reads the signature past them, and the predicate builds the same `fn:` application it builds for a plain arrow, each argument at its own type. A local or bisimulation function keeps its reading | The friction 9 declaration now checks, and its obligation reads `2 < (fn:len b)` as the plain one does; before, "type mismatch: expected Int, found I64" and "ill-sorted proof predicate". Two earlier attempts (converting at the call's type; teaching the solver an applied index) are gone: the closure check rejected their form | Region-indexed views are how safe buffer code is written; every proved view in a region refused its own declaration At `078988572`, Arrow's buffer views (twelve contracts, `arrow/buf.cinch` 491 onward) are still refused without it, with the same two messages Next form: branch `next/0003` in the fork's local copy, on the module split of upstream's 383 (`038b6a057`): with a refused case added, a call that proves no bound; `stage3/0003-description.md`. Not built. |
| `stage3/0004-*` | 13 | A declaration that fails to parse and uses a reserved keyword as a name (a keyword token followed by `:` or `=`: a signature, a method, a parameter, a `let` binder) is refused at the keyword, naming it and the reference anchor; a signature member the parser could not model reports the parser's text, not an elaboration message | `own`, `proof` as methods, `own` at top level, `let own` (3:12), the parameter `spec` (2:5) each say "`own` is a reserved keyword and cannot be used as a name (every reserved word: reference/02-lexical-structure.md#identifiers-and-keywords)"; before, a declaration's slice or "source signature member needs checked default or declaration elaboration". Only declarations that already fail to parse are touched | The reader looks for a syntax error that is not there, and the reserved set holds ordinary words (`own`, `proof`, `spec`, `try`) Related to [iand675/cinch#301](https://github.com/iand675/cinch/issues/301). |
| `stage3/0006-*` | 13 | The retired-form refusal for `target` needs the `rewrite` its message names, as `implicit instance` beside it does | A function named `target` compiles; `target rewrite foo: Int` still gets "`target rewrite` is retired". Before, the function got that message | `target` is not reserved; the refusal named a form the program did not use Part of [iand675/cinch#301](https://github.com/iand675/cinch/issues/301). |
| `stage3/0007-*` | 14 | Every compile of a source file (`run-source`) appends `(in file:line:col)` to each `rung:line:col:` line of its refusal, with the path as given; the rung and the rest of the line are unchanged | `bootstrap.check:3:12: type mismatch: expected Int, found Bool (in single.cinch:3:12)`. One function in the CLI module, one wrapper in the program | An exact `path:line:col` opens in an editor or terminal and lets an agent act without searching a tree; it is the form a labelled bundle already gets |
| `stage3/0008-*` | 14 | `cinch-bootstrap` labels each module's diagnostics with the module's file in the program, replacing the build copy's path; the entry's lines name `Main.cinch` | `lib/bump: ... found Bool (in lib/bump.cinch:6:14)`; a crate test covers it (`diagnostics_name_the_module_file`). Our driver maps `Main.cinch` to the real entry file | Without it, a multi-module build's error names a module, or for the entry nothing, and never a file |
| `stage3/0011-*` | 21 | `Base::import_scalars` gives a program built through `run_pass` from a stage directory the provider's scalar implementations at each call site, as `with_scalar_imports` (since 1f5110689, `CINCH_SCALAR_IMPORTS=1`) gives upstream's own optimised build; the `library.ll` beside the base object is refused unless its hash is the one the interface package records | Arrow's bench at -O2 on Stage 3: the proved column sum over 32M int64 slots 0.31 s to 0.02 s (16.0 ms, 0.5 ns a slot; pyarrow 0.4), the view kernel 9.3 to 0.8 ns a slot; `prim/machine` calls left in the executable 344 to 3; every sum unchanged, gold 91/91. A crate unit test (`a_base_imports_scalars_only_from_the_ir_its_interfaces_record`): another library's IR refused before clang runs, the recorded IR without a scalar implementation a no-op, with one the bitcode; `cargo test --lib` 49/49 on `e5cec2255`. One public method and a split of `Imports::build`; nothing changes for a caller that does not opt in | A program built the way upstream's own tests build one pays an external call for every `wrapping-add-i64` into the prebuilt library: on Stage 3 that, not the proof, was most of a proved loop's cost Related to [iand675/cinch#161](https://github.com/iand675/cinch/issues/161). |
| `stage3/0013-*` | 23 | `wrapping-add-i64` and `wrapping-sub-i64` of the base library by an integer literal read as the exact sum and difference where the facts in force prove that value lies in `I64`'s range, through the checker's own prover; elsewhere they are not read, as before | Accepted, each refused before: `0 <= i && i <= wrapping-sub-i64 n 4` before `bytes/load-le32-at b i` (with or without `4 <= n`), and `wrapping-add-i64 i 4 <= n` under `i < 2^31`. Refused: the open sum that can wrap, an off-by-one, a subtraction that wraps, the bound without `0 <= i`. cinch-flatbuffers' reader bench with its `u32` load on the `I64` bound: 2.21G to 1.68G instructions (24%), 0.06 s to 0.05 s; gold 91/91, FlatBuffers 51/51 | The guard a reader of `bytes/load-le32-at`'s signature writes first is refused, and the form that passes routes an `I64` through `Nat` on every load Next form: branch `next/0013` in the fork's local copy, on the module split of upstream's 383 (`038b6a057`): both halves, `reduce.cinch` at 4167 lines of 4180; `stage3/0013-description.md`. Not built. |
| `stage3/0015-*` | 32 | A value of a linear (`%1`) type is updated in place and freed without a count test only where the compiler proved it unique (a fresh allocation, a consumed parameter); the type alone no longer counts as proof, so elsewhere the reuse path tests the count at run time, as it does for every other type. Two clauses removed, in `ownership.cinch` (`term-is-unique-alloc`) and `runtime-ir/match.cinch` (`case-value-mode-u`) | The 30-line reproducer in the patch (a `%1` record threaded through `#[noinline]` helpers) prints 112 on the seed; on Stage 3 it prints 112 by luck and under `CINCH_RC_DEBUG=1` stops with "reference count operation on a freed or corrupt block" (exit 71); cinch-flatbuffers' linear builder segfaulted in `alloc.ctor` the same way. With 0014: 112 under both, no unconditional `cinch_free` of a parameter in the IR; Stage 3 builds itself through stage 3; Arrow's `main.cinch` exits 0 at `--opt 0` and `--opt 2`, RC debug included; FlatBuffers 51/51; its build and read benches unchanged (0.74 to 0.77 s, 0.025 s). The case in `tests/0015` (`perceus_reuse_elision/linear_argument_held_by_its_caller_is_not_freed`, `run 0`) needs no debug mode: the freed cell goes to the records built next, so the value still held reads their fields, and plain Stage 3 exits 1 (`corpus-stage3` fails on main without 0015, through `tooling/run-stage-targets.sh --stage 3`); with 0015 and on the seed it exits 0 (`pr.py check 0015`: bootstrap check 466 s, corpus on the seed 185 s, on Stage 3 127 s, girdwood, 2026-12-23) | Safe code frees memory its caller still holds: a use after free behind a type the language presents as its strongest ownership guarantee Related to [iand675/cinch#340](https://github.com/iand675/cinch/issues/340). |
| `stage3/0036-*` | none | A program with foreign exports and no `main`, a library its caller loads, carries the module constructor the seed emits for every program (`reclaim_init`): `__cinch_reclaim_init`, in `llvm.global_ctors`, calling `cinch_reclaim_enable`. Before, only a program's generated `main` called it, so a library never told the runtime it counts references. One function in `runtime-ir/plan.cinch` (`library-entry`), called in the export-only branch of `runtime-ir.cinch` | With the series and 0036, Stage 3 builds itself through stage 3 (stage 3 in 185 s), and `infra/stage3.py routes` and `package --patched` pass (chatg, 2026-12-23); `libroute_exports.so`'s `.init_array` holds `__cinch_reclaim_init`, and the driver, finding it in the entry's `main.ll`, links no constructor of its own. Without 0036 that library's `.init_array` has no Cinch entry at all, so the runtime never reclaims task bodies or results. Upstream's corpus cannot hold the test: every `run` case has a `main`, and the seed's own library tests assert on objects, not programs; a test in `tools/cinch-bootstrap/tests` building an export-only program is the open question before posting. Rebased onto `078988572` (2026-12-24) in upstream's new library names; with 0062 to 0064 after it, Stage 3 builds itself through stage 3 there (chatg, stage 3 in 163 s) | The runtime's documentation already says "the code generator's global constructor calls it"; Stage 3 is the code generator that did not, so every Stage 3 library leaks what the seed's reclaims |
| `stage3/0009-*` | 9 | A branch on a call's word result is evidence for a precondition: the guard reads `len b` as the same `fn:` application the precondition holds, through the same reader, for a pure call to a defined value | Plain and region `Box`: `if 2 < len b` and `if 0 <= i && i < len b` before `get b i` accepted; unguarded, `get b 3` under `2 < len b`, a guard on another box, another function, the wrong direction or the else branch refused. Before, every guard over an `I64`-returning call was refused, which the seed accepts | Without it a precondition over a call can be stated and never met, except by `decide` Next form: branch `next/0009` in the fork's local copy, on the module split of upstream's 383 (`038b6a057`): `reduce.cinch` at 4163 lines of 4180, and `next/0009-on-0013` with both at 4178; `stage3/0009-description.md`. Not built. |
| `stage3/0040-*` | none | The standard library's `crypto/ml-dsa` exports the FIPS 204 interfaces it ran inside but did not offer: `mldsa-sign-internal` and `mldsa-verify-internal` over a caller-framed M' (Algorithms 7 and 8), `mldsa-sign-mu` and `mldsa-verify-mu` from a 64-byte message representative, `mldsa-message-representative`, and HashML-DSA (`mldsa-hash-sign-with`, `-deterministic`, `mldsa-hash-verify`) over a digest PH(M) the caller computes with one of the twelve `PreHash` functions, refused at the wrong length. Signing and verifying each run one path from mu; the rejection loop and every kernel are unchanged. A library change, shared by both compilers, so it has no seed half; HashML-DSA takes the digest because the seed cannot build `text/sha512` ("passed an `I128`/`U128` value", design/wide-scalars.md phase 1), so importing it would have broken every ML-DSA program on the seed. The new names break no program that imports the module whole and does not use them, even one with its own type or constructor `PreHash`; a program that names the new type bare beside its own constructor `PreHash` is refused, selected or not, and writes `ml-dsa/PreHash` instead (friction 98) | Every ML-DSA case of NIST's ACVP-Server v1.1.0.44 (keyGen, sigGen, sigGen-tr1, sigVer; three parameter sets; pure, pre-hash, internal and external-mu; deterministic and hedged): 1335 of 1335 on Stage 3 built with the whole series and 0040, where the exported pure interface answers 390 and those 390 pass without the patch (cinch-ml-dsa's `conformance` step, chatg, 2026-12-23); its 23 refusal cases (wrong-length mu and digest among them) and 15 round trips pass on the same compiler. The case in `tests/0040` (`lib_mldsa/internal_mu_and_prehash_interfaces_agree`, `run 0`) exits 0 on the seed and on Stage 3. Those runs were of the `e5cec2255` form; this one is the same change written against `078988572`, with upstream's qualified names (#352) and `bool/not`, and applies to it alone (`git apply --check`); its runs on `078988572` are pending | A program cannot sign a pre-hashed message, sign from a mu an HSM or a streaming hash produced, or be validated against ACVP's internal, external-mu and pre-hash groups, though the code that does each is already in the module; hybrid signatures and certificate authorities need the pre-hash and external-mu forms |
| `stage3/0048-*` | none | `case array/get a i of None -> n; Some x -> s` is lowered without the `Option`: a bounds test picks the arm, and the Some arm binds `x` to the element `cinch_array_get` returns, counted once, with a local array borrowed. Before, every lookup allocated a `Some` box in the array/get worker, which the case then freed through the slow release path (and, for a counted element, `release_graph`). Done where the case yields a value (`fuse-array-case`, prim.cinch) and in tail position (`tail-result`, tail.cinch), where a self-recursive loop's case is lowered; only for an element held in one word; every other use of `array/get` keeps the worker. Stage 3 only: it changes code generation, not what is accepted | Per lookup at `--opt 2`, the loop's own 16 instructions taken off (`tests/0048/probe`): `Array I64` 279 to 81, an array of records 428 to 131; no allocation or release left. cinch-protobuf's encode with its field walk written plainly over the fields array (`probe/plain.patch`): 1,438,924 to 1,295,191 instructions a call, against 1,198,807 for the hand-kept list it ships (`Message.mlist`), so 60% of the price of the plain form is gone; the rest is the element's dup and drop and the runtime calls for the bounds test and the read. The shipped form unchanged (1,198,812 to 1,198,807). Tests 13/13 and conformance 2866 passed, 0 failed, for both forms. On `078988572` with 0048 alone: `pr.py check` passes (bootstrap-check, the case through corpus-seed and corpus-stage3); Stage 3 builds itself through stage 3; the case exits 0, under `CINCH_RC_DEBUG=1` too (chatg, 2026-12-24). Gold waits for cinch-arrow on `078988572`'s names. data/array's own walks are unchanged, since the base library is compiled by the seed (the library provider), not by Stage 3. Applies to `078988572` alone (`git apply --check`); the rest of the series is not yet on that pin | Reading an array is what the `Option` result is for, and the plainly written lookup cost four times what the read does, so code that wants speed walks a list built beside the array, as cinch-protobuf did; the price falls on every lookup a program writes |
| `stage3/0049-*` | 56 | A tuple of two or three words, and a record of one constructor, comes back from a function in registers: the CPR scan (`cpr-term-ctor`) reads a tuple leaf as the product `#tuple`, `tuple-cpr-plan` sizes it from its fields' classes (three words, four for a wide field), and the tail fold reads tuple patterns through `fold-alternatives`, so `name#cpr` returns `{i64, ...}` and the caller binds the fields without an allocation. The narrow pair path (`pair-return`) keeps two `i64` words. Two files: `runtime-ir/array.cinch`, `runtime-ir/tail.cinch`. Its pin form and its main form are one patch since the pin moved to `078988572` | cincha, instructions per probe under callgrind, before and after: a pair returned in tail position 424.3M to 42.3M, not in tail position 428.3M to 48.3M; a triple 436.3M to 50.3M; a record 410.3M to 42.3M; a pair of heap values 772.3M to 118.3M; a call that borrows at its call site 440.3M to 126.3M (the 25 instructions a call that remain are the frame borrow the CPR plan gives up, `def-frame-borrow-unsafe`); a floor without a product 38.3M either way. A self-recursive pair (501.0M) is unchanged: 0068. ML-DSA sign and keygen identical, its total 14,578,250 to 14,571,397. Gold 91/91 with the series on `e5cec2255`. The case in `tests/0049` exits 0 on the seed and on Stage 3. `pr.py check 0049` on `078988572` stopped at its disk gate (cincha, 7 GB free of the 12 a check needs, 2026-12-24) and is still owed | Every function that returns two or three things, the shape a parser's step, a division with remainder or a search result takes, allocates its result on Stage 3 and frees it in the caller; this makes it free Related to [iand675/cinch#128](https://github.com/iand675/cinch/issues/128). |
| `main/0066-*` | 81 | **Waits for upstream's next stage0 bump, and is not in `stage3/`.** The lane's Stage 3 is built by today's stage0, which refuses the compiler's own `[IO]` declarations, so the whole change lives only in `main/0066` (with `compiler/0066`, its seed half) until stage0 moves; the porting kit's effects check refuses a port that declares a runtime intrinsic meanwhile. The 64 platform intrinsics that reach the operating system (environment, files, sockets, processes, terminals, signals, entropy) carry `[IO]` in their canonical contracts (`builtin.cinch` `platform-intrinsic`), so a `foreign import` of one under a pure type, which today compiles anywhere and does I/O from a pure function, is refused: "runtime intrinsic S reaches the operating system and must be declared with [IO]" (`infer/alloc.cinch` `register-other-monomorphic-intrinsic`, `last-arrow-pure`). The standard library's, the Postgres package's and the compiler's own declarations, the ten definitions that called one under a pure type, and three `Effect.*` headers move to the row. `main/0066` is the whole change with its seed half (`compiler/0066`) and upstream's 13 fixtures, the form `pr.py` checks, since the two halves edit the same library files. It cannot bootstrap before stage0 moves: stage 1 is compiled by the pinned stage0 seed, which compares an intrinsic declaration exactly with the old pure contract and refuses the compiler's own `[IO]` declarations (built on `078988572`, cincha, 2026-12-24: stage 1 stopped at `bench-runner.cinch`, `fsMkdir`). When a stage0 bump lands: rebase, build, `pr.py check 0066`, and return it to `stage3/` | Before the change, on both compilers: all 64 intrinsics redeclare pure from a user module (`cinch check`), and on Stage 3 a `main: Int` reads `PATH`, opens `/etc/hostname` and draws random bytes (chatg, `e5cec2255` with the series, 2026-12-23). The cases in `tests/0066`: five pure redeclarations, one per family, refused with the shared words, the environment read declared `[IO]` running under an `[IO]` `main`, and `bytesEq` still declared pure. Every form applies to `078988572` (`patch --dry-run`) | A module that declares a runtime intrinsic itself is typed as pure while it reads the environment, opens files or connects sockets, so an effect row cannot be relied on for a dependency; the standard library's wrappers already say `[IO]`, and this makes the boundary say it too |
| `stage3/0076-*` | 87 | A `prim` whose own type omits an effect label that one of its `uses` entries declares is refused at the declaration: "prim `ticks` calls `clock_ticks` through `uses` with effect `IO`, which its own type does not declare" (`foreign.cinch`, `primitive-plan`, before the body is planned). Labels are read from every arrow of each type. | Check at `dd48b4847`, 2026-12-24 (`pr.py check`, chatg): every gate passes, and `a_prim_declares_the_effects_of_its_uses` fails on plain upstream on both compilers; the tests `a_prim_declares_the_effects_of_its_uses` (refused) and `_2` (the prim declares `[IO]`, compiles); 14 `prim` suite cases fail on plain upstream too. Applies after the whole series. | Today a pure signature over an `[IO]` `uses` entry compiles, and the manifest records the prim without its callees, so the effect is visible nowhere. Every `uses` entry upstream writes carries an empty row, so nothing upstream changes. |
| `stage3/0068-*`, `main/0068-*` | 56 | A definition whose leaves build a product or call the definition itself returns the product in registers: the CPR scan treats a saturated self call, read through any proof it carries, as neutral (the product is the one the other leaves build; one whose leaves all call itself has none), and in the CPR worker such a leaf calls the worker itself and returns its aggregate (`cpr-tail-call`), which LLVM's tail call elimination makes a loop. The CPR worker also borrows the parameters its definition's borrow mode lends, as the `#b` worker does (`cpr-lent-mask`), each call passing them lent, so a caller no longer duplicates an argument it keeps for the worker to release; and a stack-allocated (frame) argument may reach such a parameter (`frame-args-lent`; `def-frame-borrow-unsafe` no longer counts a `#cpr` plan, only `#cprww`, which unpacks and owns). Five files: `runtime-ir/array.cinch`, `match.cinch`, `tail.cinch`, `post-pass.cinch`, `ownership.cinch` (the frame rule's comment). Applies after 0049, whose tuple plan it extends to recursion and to lent arguments | Built with 0049 on `078988572` to the fixed point (cincha, 2026-12-24: stage 1 740 s, stage 2 303 s, stage 3 172 s), the compiler's own recursive tuple functions included. The self-recursive pair probe, under callgrind: 449.0M on plain main, 113.0M with 0049 and 0068; 0049 alone left it unchanged (501.0M either way, on `e5cec2255`). The IR has `walk#cpr` calling itself where the boxed worker allocated a tuple a step. The case in `tests/0068` exits 0 on main and on 0049 with 0068. Those runs were of the recursion half alone; the borrowing half's build and probes (a lent list argument, and a self call carrying a proof) are pending. Gold could not run: cinch-arrow's sources do not yet compile on `078988572` (imports collide under the new library names); `pr.py check 0068` is owed, as 0049's is (cincha's disk) | A recursive search, a state machine that steps to its next state, or a loop written as a tail call returns its pair through the heap on every step today; this is the same saving as 0049 for the form recursion takes Related to [iand675/cinch#128](https://github.com/iand675/cinch/issues/128). |
| `stage3/0043-*` | none | `crypto/ml-dsa`'s modular helpers (`add-q`, `sub-q`, `from-signed-q`, `center-q`, `abs-q`, `abs-i64`) and MakeHint's per-coefficient hint compute a sign mask with an arithmetic shift and select with `bit-and`, rather than branching on values derived from the private key, in the named machine operations (`wrapping-add-i64`, `bit-and-i64` and the like) that inline, not handler or `Bits` operators that are calls. Stacks on 0040 and applies to `078988572` alone | On `e90a92023` with the series and 0040: secret-dependent conditional jumps in the signing program 30 to 0 at `--opt 2`, and 0 at `--opt 0` (cinch-ml-dsa's `disasm` step read by `ct/branches.py`); known-answer digests of keys and of deterministic and hedged signatures identical with and without it for all three parameter sets; the helpers checked against their branching forms over every input in range; ACVP 1335 of 1335; signing instructions 14,578,250 to 14,498,046 (-0.55%, callgrind, ML-DSA-44), against +26% when written with handler and `Bits` operators. The case in `tests/0043` (`lib_mldsa/known_answers_survive_branch_free_helpers`) pins those digests. `pr.py check` passes all six gates on `078988572` (cincha, 2026-12-24). On plain `dd48b4847` with 0040 (chatg, 2026-12-24) the branches are still there without it: secret-dependent conditional jumps 24 to 0 at `--opt 2` and 6 to 0 at `--opt 0` by the same pattern check, which is not a proof; digests identical; the whole signing program (key, sign, verify) 15,098,390 to 15,592,511 instructions (+3.3%), since there the named operations it uses are calls into `prim/machine`, about 400,000 of the 494,000 added | A signer leaks, through timing and branch prediction, bits of the values these helpers see: the reductions of secret coefficients and the hint computed from the secret-dependent r0, which side-channel attacks on lattice signatures have recovered keys from |
| `stage3/0052-*` | 60 | **Held** (`held/0052-issue-draft.md`): it breaks two of upstream's suites, whose fixtures declare the accesses with no bound. A redeclared byte or Nat intrinsic must state the precondition the base library gives it: a module that declared `cinch.runtime.bytesLoadLe32At` (or any of the eighteen byte accesses, `natSub`, `natToI64`) with no bound or a weaker one was checked by shape with its guards erased, on both compilers, and its calls reached the runtime's compiler-bug trap (exit 71). Stage 3 takes upstream's own route, as `natFromI64` and `bytesCopy` do: each guard is written into its row in `fast-bytes-intrinsic` or `numeric-intrinsic-contract`, `exact-runtime-intrinsic` names the twenty, and the exact comparison reads both schemes normalized with a value parameter's own refinement read as its carrier (`runtime-guard-contract`); `bytesGet` keeps `byte-read-contract` and also compares its guard (`byte-read-guard-shape`); `kernel-canonical-type` and the canonical kinds resolve `len-i64`. The seed's intrinsic arm in `check_decls.rs` compares the scheme's `obligs` with `guarded_runtime_contract`, which mirrors those rows, and refuses with Stage 3's message. Left as upstream has it: `bytes/set`'s 0 to 255 value range, since `InRange`'s Int bounds normalize to a promoted refinement a Nat row cannot equal (held/0052-value.md). Origin: friction 60 | `pr.py check 0052` on main `078988572` (cincha, 2026-12-24): bootstrap check 491 s; `guarded_intrinsic_declarations` (`tests/0052`, nine cases) on the seed 214 s and on Stage 3 177 s, and the refusals on Stage 3 56 s; on plain upstream the five refusals fail on both compilers and the four others pass, each with its reason (1264 s): the load with no bound, with a weaker bound, `nat/sub` without `b <= a`, `nat/to-i64` without its range and `nat/to-i64` without its exact result are refused; the load and `nat/sub` with their exact precondition, and `nat/sub` with its parameters renamed, run to exit 0; `bytes/set` declared without its value range compiles and its stored 300 exits 71. Without the patch, on main, the four weakened declarations build and exit 0 (Stage 3), and the seed accepts them. Reworked after an independent review from a separate table to upstream's route; that form passes too and stays as `pr/0052-checked`. Branch `pr/0052` in the fork's local copy, titles in upstream's style; description in `stage3/0052-description.md` | A program can no longer skip a byte access's bound by declaring the runtime word itself: the bound every call through `data/bytes` must prove holds for every declaration of the same word |
| `stage3/0056-*` | 15 | A constructor's proof field crosses a module boundary: the resolver that re-reads an imported scheme reads a proposition standing as a type (`TInfix`, as in `Window: (p: Nat) -> (h: p + 4 <= n) -> Window n`) with the predicate qualifier, which admits the checker's operators and refuses the rest, where it reached the last arm, "resolved scheme needs dictionary, effect or dependent elaboration". A refusal inside an imported scheme is placed at the importer's span and names the scheme, where it was printed at an offset into the interface text (line 1, column 34). Two hunks: `nominal.cinch` (`qualify`) and `contracts.cinch` (`external-type`, `imported-scheme-errors`). Origin: the FlatBuffers proof's handle, a position whose bound rides in the value, usable in its own module only | `pr.py check 0056` on main `078988572` (chatg, 2026-12-24): bootstrap check 66 s; `imported_proof_fields` (`tests/0056`, a two-module fixture) on the seed 89 s and on Stage 3 80 s: a read through the imported field runs to exit 0, a read 4 bytes past it is refused at the reader's line (the seed: "9:29: `h` is evidence of `(p + 4) <= ...`, not of `((p + 4) + 4) <= ...`"). Without the patch Stage 3 refuses both at 1:34 in the resolver. Extent, from probes on the pin: a field with no type index and one with a plain index cross too; a type indexed by `bytes/len` with no proof field fails later and separately ("a clause body is not scoped"), not this item; a measure that projects a field (export refusal) and a function named in a contract (no interface entry) are 0059 and 0060. Branch `pr/0056` in the fork's local copy, titles in upstream's style; description in `stage3/0056-description.md` | A library can hand out a value that carries its own proof of safety, the pattern the language's proof fields exist for, and its users read through it with no test; today that works only inside the defining module Part of [iand675/cinch#305](https://github.com/iand675/cinch/issues/305). Related to [iand675/cinch#302](https://github.com/iand675/cinch/issues/302). |
| `stage3/0057-*` | 70 | A FixedArray index that is not a literal is proved below the length before `fixedArrayGet`, `fixedArraySet`, `fixedArrayRef` or `fixedArrayMut` accepts it: `operation-goal` gains `#index-below` and `scoped-prove-index` proves it from the facts in scope, as subtraction and division bounds are proved; a literal is checked as before. No seed half: the seed has proved `i < n` since `66089ed2f` | On Stage 3 at `078988572` without it, a read at index 4 of a four-word array returns another stack word (valgrind: a branch on an uninitialised value) and a write at 4 or 16 lands outside the array with nothing reporting it, at `--opt 0` and `--opt 2`; with it both programs are refused at the index. `tests/0057`: eight cases, each holding on the seed and on Stage 3. Stage 3 with 0057 also accepts a `Usize` index under a branch (`if i < 4`), which the seed refuses; the tests hold only the forms both accept. Description: `stage3/0057-description.md`; write-up `reports/friction-70-fixed-array-index.md` | Safe code reads and writes past a stack array on the compiler upstream ships, and the two compilers disagree on a program the seed refuses |
| `stage3/0037-*` | 44 | `cinch pkg` reads the `[[dependencies]]` array form of package.toml beside the `[dependencies]` table, each row as the seed reads it (`source` registry, path or git, with `path`, or `url` and `rev`); a row missing what its source needs is refused in the seed's words. One function group in `pkg/manifest.cinch` and three lines in `parse-package-manifest` | The reproduction in the patch (a path dependency in the array form) installs nothing on Stage 3 ("installed 0 package(s)", exit 0) and installs and locks it with 0037. `tooling/tests/test_stage3_pkg_dependencies.rs`, upstream's Stage 3 CLI test layout: 2 of 3 cases fail without 0037 (the table form already passes), 3 of 3 pass with it. Stage 3 builds itself through stage 3 with 0037 to 0039 on main `e90a92023` (cincha, 2026-12-23). Rebased onto `078988572` (2026-12-24) in upstream's new library names; with 0062 to 0064 after it, Stage 3 builds itself through stage 3 there (chatg, stage 3 in 163 s) | Reference 29 documents both forms and the seed reads both; Stage 3, the `cinch pkg` users install, drops the documented one without a word Part of [iand675/cinch#309](https://github.com/iand675/cinch/issues/309). |
| `stage3/0038-*` | 45 | A git dependency is installed from a clean checkout at `<store>/git-packages/<sha256(url\nrev)[:32]>/`, the key reference 29 and the seed give, used without fetching when present, refused when it has local changes, and otherwise cloned beside the key and renamed into place; the store is found as the seed's `store_root` finds it. Before, every git source was cloned into a fresh `mktemp` directory and deleted | The patch's reproduction (a second install with the remote gone) fails on Stage 3 ("failed to clone git package") and installs with 0038. `test_stage3_pkg_git_cache.rs`: 0 of 3 without, 3 of 3 with. cinch-arrow's manifest, its dependency on cinch-flatbuffers v0.1.0 in the array form (proved at 3e429a8, which the history rewrite of cinch-flatbuffers made 6c542b5, the same tree), installs in the build sandbox with no network from an entry the private runner's `infra/gitcache.py` seeded (`pkgcache/work` 027944a). Rebased onto `078988572` (2026-12-24) in upstream's new library names; with 0062 to 0064 after it, Stage 3 builds itself through stage 3 there (chatg, stage 3 in 163 s) | Reference 29 and upstream's design/package-management.md both say git checkouts are cached in the store; without the cache no build without network can use a git dependency Part of [iand675/cinch#309](https://github.com/iand675/cinch/issues/309). |
| `stage3/0039-*` | 46 | `pkg install --locked` checks the lock before writing anything, as the seed's `check_lock` does: each dependency package.toml declares needs a lock entry naming the same source (compared before a git source is fetched), and a path or git source the content identity the lock records; then it installs. Before, it parsed `.cinchlock`, printed "locked lockfile OK" and installed nothing. Applies on 0038, whose `git-checkout` gives a git source's files | The patch's reproduction (a path dependency edited after locking) passes on Stage 3 (exit 0) and is refused with 0039 ("--locked: path dependency is dirty: ...", exit 2). `test_stage3_pkg_locked.rs`: 0 of 6 without, 6 of 6 with. Arrow on flatbuffers, offline: `--locked` installs and leaves the lock byte for byte; refused when package.toml names another rev or adds a dependency, and when the seeded checkout is edited or committed to. A vendored file edited after install is refused by `cinch pkg verify` and rewritten by `--locked` from the checked source, as the seed does. Rebased onto `078988572` (2026-12-24) in upstream's new library names; with 0062 to 0064 after it, Stage 3 builds itself through stage 3 there (chatg, stage 3 in 163 s) | Reference 29 says `--locked` "refuses any lockfile modification" and the design says it "refuses drift"; on Stage 3 it refused nothing, so a CI step that relies on it checks nothing Part of [iand675/cinch#309](https://github.com/iand675/cinch/issues/309). |
| `stage3/0062-*`, `main/0062-*` | none | An export's `Bytes` parameter crosses as C's pointer and length (`const uint8_t *`, `int64_t`): the export's bridge copies them into a fresh `Bytes` with the runtime's `cinch_bytes_from_data` and hands it to the worker, which consumes it. A negative length, or a null pointer with a positive length, is the runtime's checked fault (exit 71) before any Cinch code runs. Classified `ptr`, role `copied`, as the seed half does. An import's `Bytes` argument keeps the refusal. `main/0062` is the change as one commit with both halves, the form sent upstream, with `main/0062-pull-request.md` its body. Each of 0062 to 0064 adds its sentence to `learn/20-foreign-code-and-targets.md` | Stage 3 with 0036 to 0039 and 0062 to 0064 builds itself through stage 3 on `078988572` (chatg, 2026-12-24); the seed half's two tests pass there. cinch-bindings' `routes/exports` (`echo`, `pick`, 20 calls of 1 MiB) passes from Rust and Python under `CINCH_LEAK_CHECK=1`, `leaked=0` on both, their 33 answers agreeing (`infra/stage3.py exports`, chatg). Preliminary, chatg busy: the copy costs 17.0 µs per MiB, 18.6 µs against 1.6 µs for the same bytes lent (median of 15 rounds of 200 calls through ctypes, one warm 1 MiB buffer) | Without it a library taking a byte string from C, Rust or Python takes a raw pointer and reads it with an `[IO]` prim, so even a pure function's export is effectful and nothing bounds the read; the copy keeps C pointers out of Cinch code |
| `stage3/0063-*`, `main/0063-*` | none | `Bool` crosses the foreign boundary as C's `bool` (`i8 zeroext`), as a prim already carries it; a byte coming in from C, an export's argument or an import's result, is made 0 or 1 where it becomes a word (`foreign-boundary-word`): a C `bool` is 0 or 1, but a caller declaring the byte as an integer (ctypes `c_uint8`, Rust `u8`) can pass any value. The series' forms apply on 0062, whose lines they share in the seed's `codegen.rs` and `tests/ffi.rs`; `main/0063` is the change alone on `078988572` as one commit with both halves, the form `pr.py check` takes and the one sent upstream, with `main/0063-pull-request.md` its body | Builds as 0062's row says; the seed half's two tests pass on `078988572`, handing the boundary a true of 2 and 4 from C. `routes/exports` `both` and `flip` pass from Python (refusing an `int`) and Rust in 0062's run | A yes-or-no across the boundary is spelled today as an integer compared by hand on both sides |
| `stage3/0064-*`, `main/0064-*` | none | An export's `Bytes` result reaches C as an owned handle (class `ptr`, role `owned`): the caller reads it with `cinch_bytes_len` and `cinch_bytes_data` and releases it with `cinch_drop`. No lowering changes; the bridge already narrows a word result and checks it is not null. An import's `Bytes` result and a `String` result keep the refusal. The series' forms apply on 0062, whose lines they share in `foreign.cinch` and the seed's `tests/ffi.rs`; `main/0064` is the change alone on `078988572` as one commit with both halves, the form `pr.py check` takes and the one sent upstream, with `main/0064-pull-request.md` its body. It also corrects `cinch_bytes_data`'s doc comment, which said words are never freed | Builds as 0062's row says; the seed half's tests pass on `078988572`. `routes/exports` `reversed` (50 calls of 100 KB from Python and Rust) passes in 0062's run; the two refused cases wait on cinch-arrow's migration, which the other routes import | Without it a library cannot return a byte string; each byte-producing export takes a buffer and its capacity and runs twice when it was too small |
| `stage3/0041-*` | 41 | Lambda-set specialization's prefix fusion (`lambda-set/prefix.cinch`) also raises a partial call of a function of the same program when the checker bound it as `#argument-function` or `#dependent-function`, and finds that alias's one application inside a strict argument of a call or under an evidence wrapper (`CProved`, `CRefine`, `CDischarge`, `CForget`, `CCast`, `CRequire`). Before, it took only an imported partial applied at the head of the next call; every other application was devirtualized into a call that reads the captured arguments out of the alias's closure (`#closure-env`), so the closure was built anyway and runtime lowering could not fuse it. The cause was found by marking each unfused alias in the module IR with a temporary diagnostic | The probe's `direct` (friction 41's loop) went from 877,997,779 to 22,359,014 instructions (callgrind, opt 2, ThinLTO, cincha); its eight nested variants (the load first or last, `Nat` or `I64` fuel, the call to another function) all now cost what the let-bound form costs, 8.7 M to 24.5 M, from 405 M to 905 M. Every other loop in the probe has byte-identical module IR; four of them run 1,048,576 instructions more (one a pass), because the whole program is one function after inlining and LLVM allocates it differently, and the same loops in a separate probe count the same as before. cinch-parquet's reader (2.357 G) and cinch-flatbuffers' `bench-i64` and `bench-nat` (833.46 M, 8,580.46 M) are unchanged: neither has the shape. With the series, 0041 and 0042, Stage 3 builds itself through stage 3 and Arrow's gold passes, 91 of 91 (`infra/stage3.py gold --patched`, cincha, 2026-12-24). The case in `tests/0041` (`partial_prefix/a_partial_call_nested_in_a_tail_call_argument`, `run 0`) exits 0, in the pin's spelling, on the patched Stage 3 at opt 0 and opt 2; it is committed in main's spelling (`bytes/new`, `len-i64`, main's two-step bound), which exits 0 on main `078988572`'s Stage 3. The patch applies to the pin. Main's rename wave changed `prefix.cinch`'s spellings (`length-nat`, `hash-map/lookup`); `stage3/0041-*` is now that main form, against `078988572`, and the pin form is retired. It is what upstream's gates ran: `pr.py check 0041` on main `078988572`, bootstrap-check (1548 s), corpus-seed and corpus-stage3 pass (cincha, 2026-12-24) | A proof that only bounds a load should not cost a closure: the bounds-checked load is how proved buffer code reads, and nesting it in a call's argument, the natural spelling, made a loop 41 times slower than binding it first Part of [iand675/cinch#89](https://github.com/iand675/cinch/issues/89). |
| `stage3/0042-*` | 43 | Borrow inference (`borrow.cinch`, `readonly-builtin`) counts the `Bytes` writes (`bytesSet`, `bytesSetU8`, `bytesSetU8At`, `bytesStoreLe32`, `bytesStoreLe32At`, `bytesStoreLe64`, `bytesStoreLe64At`, `bytesStoreU128`, `bytesStoreU128At`, and both buffers of `bytesCopy`) among the builtins that consume no argument, as it already counted the reads. Code generation already lowers every one of them through a borrow of the buffer (`builtin-borrow-mask`) and writes in place with no copy, so the owned parameter it inferred bought nothing but a count up before each call and one down after | The probe's imported store helper's copy loop went from 71,642,775 instructions (12.58 M in `rc.dup.obj`) to 37,039,769, with no reference-count calls, the same as the helper defined in the calling module (callgrind, opt 2, ThinLTO, cincha). cinch-parquet's reader, one read of `none.parquet`, at 905a762 with its store helpers: 3,453,931,176 to 2,356,796,788 (`rc.drop.obj` 386 M to 6.1 M), the same answer, 5900604; at a502218, its stores inlined by hand: 2,502,042,523 to 2,358,900,240. cinch-flatbuffers' readers store nothing and do not move (`bench-i64` 833.46 M, `bench-nat` 8,580.46 M, before and after). Gold as in 0041's row, with both. The case in `tests/0042` (`borrow_inference/store_through_a_borrowed_buffer_reaches_its_caller`, `run 0`) exits 0, in the pin's spelling, on the patched Stage 3 at opt 0 and opt 2, and in main's spelling, as committed, on main's Stage 3. Applies to the pin and to main `078988572` unchanged, and upstream's gates pass there: `pr.py check 0042`, bootstrap-check (670 s), corpus-seed and corpus-stage3 (cincha, 2026-12-24) | A library cannot offer a small write helper without charging every caller a reference-count pair per call; parquet's reader had inlined its stores by hand to avoid it |
| `main/0091-*` | none | **Held on Pehr's word, 2026-12-25: not to be sent.** For our own runs, which `pr.py`'s merge step carries it in. One upstream test file, `tools/cinch-bootstrap/tests/filter_tests.rs`: a shell writes the script the test then starts, so the test process never has it open for writing | The unchanged test failed 42 of 1,500 runs with "Text file busy", with the change 0 of 1,500 (Linux 7.0). `main/0091-description.md` has the variants that tell the causes apart, and the other upstream tests written the same way | It fails upstream's own CI step at random, for changes that have nothing to do with it |
| `main/0078-*` | 94 | A `Bytes` access's kind check loads the object's header with the header's TBAA tag (`!10`, `cinch.rc`, as every other header access in Stage 3; the seed's `tbaa_hdr`), where it had none. The payload store is tagged `cinch.bytes` (`!5`), so it no longer may alias the header, and in a loop of stores into one buffer the header load, the kind test and the data pointer's reload leave the loop, as they already do in a loop of loads. One line in `runtime-ir/array.cinch` (`bytes-access-worker-ex`) and its seed counterpart in `bytes_access_word` | bytecg, 2026-12-24. Friction 94's store loop, {0074} against {0074, 0078} on `078988572`, cincha: 12 instructions a store to 7 (98,757,589 to 57,802,589), its load loop unchanged at 49,570,541. DEFLATE's inflate on the same two trees does not change (dickens 6,314,914,275 on both); on {0011, 0041, 0042, 0074} with and without 0078 it is not measured. `pr.py check --stack girdwood` passed on `dd48b4847`: bootstrap-check, suites-seed, refuse-stage3, suites-stage3, new-tests-fail-on-base; the new test fails on the base on the seed (`dd48b4847`) and on Stage 3 (the pin's, `078988572`). Taken as `pr/0078` (0755abeb2, 335c9525e). The IR test `seed/tests/bytes_header_tbaa.rs` requires the store wrapper's header load and payload store to carry distinct tags, and the header load's to be one the module's other header loads carry, where any are tagged | A store loop into one buffer re-checks a header it cannot change on every pass; in an inflate that is about 4% of the decoder, in its literal and match-copy stores |

`superseded/0012` lowered the runtime word `cinch.runtime.natFromI64` through upstream's
`nat-from-i64-fast`, whose inline path stops at 2^62 - 1, `Int`'s immediate maximum. A `Nat`
immediate holds every non-negative `I64` (the runtime's `NAT_IMMEDIATE_MAX`, 2^63 - 1), so the
branch to `cinch_nat_from_i64` it left behind was one no guard's `0 <= j` could decide, and a
guard's `Nat` arithmetic stayed opaque. `stage3/0074` makes the same lowering with the bound at
2^63 - 1 on a 64-bit target and supersedes it: in one build, r32 54 / 53 / 27, gather 153 /
134 / 59 and DEFLATE's dickens 3,370 M / 2,762 M / 1,634 M instructions, plain against 0012
alone against 0074 alone.

`superseded/0050` moved Stage 3's library-provider pin from `00f57ec7a` (2026-12-18) to
`afc1a8f94`, whose `seed/runtime` is the stage revision's byte for byte. A Stage 3 program links
the provider's runtime, not the tree's, so on `e5cec2255` and `e90a92023` every program ran a
runtime without `54af62faa`'s dispose fast path, `a0d48bfbd`'s disposal out of the scan loop,
`28b1e787c`'s small-block free, `d5e048dbf`'s one-bit count skip, `e5c66edda` and `21e5bfaae`.
It was never offered: main `d3653e9fb` (2026-12-23) re-pins the provider at `ca54f9440`, which
holds all six, and its `seed/runtime` is main's at `078988572`. The pin was `afc1a8f94` rather
than `e5cec2255` because profile training refused `e5cec2255`'s `text/lex.cinch` (line 2218, its
SIMD scanner's bound not established); unpatched Stage 3 refuses it the same way. What it
measured, callgrind on cincha, 2026-12-23, so the figures for the runtime main now links:
- **A probe that builds and drops message-shaped lists and trees** (1.88 M blocks freed):
  release_graph 190 to 162 instructions a freed block, the program 519.6 M to 467.9 M (-10%),
  `drop_box_payload` 1.88 M calls to none.
- **cinch-protobuf, per call:** a decoded read 1,676,396 to 1,564,051 instructions (-6.7%), a
  view read 978,995 to 964,848 (-1.4%), encode 844,543 to 838,983 (-0.7%); release_graph
  still 19.8% of the run.
- **Arrow's gold files:** 91 of 91, as before.

## The least of the series that runs Arrow: 0002, 0003, 0009 and 0013

Stage 3 at the pin, `078988572`, with no patches does not build cinch-arrow. With `stage3/0002`,
`0003`, `0009` and `0013` it builds all of it, cinch-flatbuffers 0.1.1 included, and its 91 gold
files pass. 0003 and 0009 are Arrow's own; 0002 and 0013 are for the cinch-flatbuffers modules
Arrow ships:

- **0003**: bare Stage 3 stops at Arrow's buffer views (`arrow/buf.cinch` 491 onward) with
  0003's two messages, "type mismatch: expected Int, found I64" and "ill-sorted proof
  predicate".
- **0013**: cinch-flatbuffers' `u32` load (`flatbuffers/build.cinch` line 129) states its bound
  as `i <= wrapping-sub-i64 n 4`, which only 0013 reads as exact.
- **0002**: with 0003, 0009 and 0013, `flatbuffers/read` is refused with "source and provider
  symbols collide"; 0001's message names the unit, `flatbuffers/build.abs-of`, already provided
  by the library object, which `read.cinch`'s proof at line 212 names. That is 0002's case.

At `078988572` (cincha, 2026-12-24), cinch-arrow `25c13fc` with cinch-flatbuffers `0bc0018`
(0.1.1): gold 91/91 with 0001, 0002, 0003, 0009 and 0013 (0001 changes only a message), and
91/91 with the whole series. The rest of this section is the same question at the previous pin,
`e5cec2255`, where cinch-flatbuffers 0.1.0 needed neither 0002 nor 0013.

At `e5cec2255` with no patches Stage 3 did not build cinch-arrow either. With `stage3/0003`
and `stage3/0009` alone it built all of it, and its gold files passed. Nothing else in `stage3/`
was needed there for Arrow to build and give the right answers. The rest of the series is still
offered, for other ports (0002, 0006, 0013, 0015 came from cinch-flatbuffers), for messages
(0001, 0004, 0007, 0008) or for speed (0011, 0036, 0041, 0042, 0074). What leaving the speed patches out
costs is cinch-arrow's "Stage 3, needed only" column, beside the whole series, in its README.

- **0003 is needed.** Without it the build stops at `arrow/buf.cinch` line 480, the
  declaration of `int-slot-at`, whose precondition calls `int-slots-len`, a function over a
  region: "type mismatch: expected Int, found I64" and "ill-sorted proof predicate"
  ([friction 9](friction.md)). Bare Stage 3 stops at the same place.
- **0009 is needed.** Without it the build stops at `arrow/buf.cinch` line 626: "function
  precondition is not established at this call because the obligation
  `i < (fn:arrow/buf.int-slots-len rd)` needs `Dec` evidence or a branch fact". The branch
  that states the bound is there; only 0009 reads a guard on a call as that evidence.

What "builds and passes" means here: `infra/stage3.py build --only 0003,0009 --subset needed`
in the private runner, then on that tree `gold` (91 passed, 0 failed), `gold --rc-debug` (the same
under the runtime's reference-count checker, `CINCH_RC_DEBUG=1`, which stops a program that
touches a freed block), `main.cinch` run to exit 0, and `bench.cinch`, `compare.cinch` (with
its Rust and Python imports) and `cinch-arrow.cinch` as a Python wheel each built. cincha,
2026-12-23.

Every build tried, each at `e5cec2255` with `--only` naming the set, then `gold` on it (cincha
or chatg, 2026-12-23; a build takes 9 to 20 minutes, gold under one):

| patches | outcome |
| --- | --- |
| none (bare Stage 3) | builds; Arrow refused at `arrow/buf.cinch:480` (0003's message) |
| 0003, 0006, 0009, 0013, 0015 | gold 91/91; 91/91 under the reference-count checker |
| the same without 0003 | Arrow refused at `arrow/buf.cinch:480` |
| without 0006 | gold 91/91 |
| without 0009 | Arrow refused at `arrow/buf.cinch:626` (0009's message) |
| without 0013 | gold 91/91 |
| without 0015 | gold 91/91; 91/91 under the reference-count checker |
| 0003, 0009 | gold 91/91, also under the checker; `main` runs, `bench`, `compare` and the wheel build |

Why the others were not needed for Arrow at `e5cec2255`, checked rather than assumed:

- **0006** admits a function named `target`; no Arrow module defines one.
- **0013** reads a wrapping step as exact in a guard; every Arrow program builds without it,
  so none of Arrow's guards relies on that reading.
- **0015** stops a `%1` value being freed while its caller holds it. Arrow does use `%1`
  values (`BytesBuilder %1` in `arrow/endian.cinch` and `cinch-arrow.cinch`), so this was the
  one to doubt: without 0015, gold under the reference-count checker still passes, so no
  block Arrow's gold run frees is still in use. FlatBuffers' linear builder does fault
  without it (the row above), which is why it stays in the series.
- **0001, 0004, 0007, 0008** change what a refusal says, not what is accepted; **0011,
  0036, 0041, 0042, 0074** change speed (0036 a loaded library's reclamation). None is in the set that passes.

## Where each item stands, 2026-12-20

Checked against main `f73e3d019` and every upstream branch with commits not on main
(`python3 infra/upstream.py --watch`; the branch scan and builds in
[cinch-upstream.md](cinch-upstream.md)). Which upstream issues touch
an item is in [issues.md](issues.md).

| Item | On main | Branch doing the same work | Ours to offer? |
| --- | --- | --- | --- |
| 20 and 29, compiler 0006 (the standard library is linked as an object the optimiser cannot see into) | Main `ac57ce2aa` (fetched 2026-12-20 11:50) still links it at every level; 0006 is unchanged there | `lane/research-20261218-aegraph` copies imported prims as local `alwaysinline` copies, which covers prims only, not wrappers of one prim or functions returning a boxed value | Yes: smaller than aegraph's and covers more. 0001, 0002 and 0005 are superseded by it (`superseded/`) |
| 18, compiler 0003 (`twice` miscompiled at -O2) | Still exits 1 | None; aegraph still exits 1 | Yes, unchanged on main |
| 21, compiler 0004 (closure crash with `--interface-optimisations`) | Still crashes the bench | aegraph on main runs the bench without crashing, but keeps the skip that causes it, so it may only hide the bug | Wait: re-test once aegraph lands; a smaller reproducer would settle it. Rebased as `main/0004-*` |
| 35, compiler 0007 (`case decide` tests a static `Yes` or `No` at run time) | Main `ef24169a4` (fetched 2026-12-20 14:50) has no such rule; 0007 applies unchanged | None found in the branch list | Yes |
| 25 (a type named `Task` is linear) | Still compares the bare name | None | Yes; no patch yet |
| 13, docs 0001 (`#[diverges]` on a foreign import) | Withdrawn: Stage 3 accepts it, as main's reference 23 now says; only the seed refuses | None | No |
| docs 0002 to 0009 | Apply unchanged; the three examples they add run on main; the `<=` termination rule is unchanged | None (branches touching the same words change only test fixtures or add a warning) | Yes |
| 22, 23, 24 (three diagnostics) | Same messages on main | None | Yes; no patch yet |

## Compiler

| Patch | Item | What it changes | Evidence | Why upstream would want it |
| --- | --- | --- | --- | --- |
| `compiler/0003-*` | 18 | A callee the module does not define is taken as the worst case when inferring a caller's `memory`, `speculatable`, `willreturn` and `nofree` | A 9-line program exits 1 at `--opt-level` 1 to 3 and 0 at 0: `twice.j` is marked `memory(none) speculatable` though it calls `string/concat`, and LLVM merges two calls, freeing one string twice | A wrong answer, then a use-after-free, only in optimised builds. Stands alone on the pinned source |
| `compiler/0004-*` | 21 | Closure-set lowering keeps out every closure created in a body its scan skips, a specialised clone of an imported unfolding among them | With `--interface-optimisations`, the bench's `sum` mode exited 71 ("reference count operation on a freed or corrupt block") and `slots` segfaulted, pinned compiler included; with 0004 every mode agrees with pyarrow and all 91 gold cases pass. The clone `data/list.foldr@OR.sp37.sp128` was traced after each pass: the rewrite turned the `array-sum` closure it passes to itself into the tag `0` | Memory corruption from a documented flag on ordinary higher-order code. Stands alone on the pinned source |
| `compiler/0062-*` | `stage3/0062` | `foreign_contract` gives an export's `Bytes` parameter class `Ptr`, role `copied`; codegen passes `ptr` and `i64` and copies them in with `cinch_bytes_from_data` | On `078988572` with 0062 to 0064's seed halves (chatg, 2026-12-24), `foreign_export_copies_bytes_in` and `foreign_export_refuses_a_negative_bytes_length` pass; the 10 FFI tests that fail are upstream's: the bare pin fails the same 10 of its 15 (each description names them) | As for its pair |
| `compiler/0063-*` | `stage3/0063` | `Ty::Bool` is `Scalar(U8)` at the foreign boundary; `c_boundary_word` makes an incoming byte 0 or 1 | `foreign_export_takes_and_returns_bool` and `foreign_import_bool_is_normalised` pass on the same run; the 10 FFI tests that fail are upstream's: the bare pin fails the same 10 of its 15 (each description names them) | As for its pair |
| `compiler/0064-*` | `stage3/0064` | `foreign_contract` admits an export's `Bytes` result as class `Ptr`, role `owned`; codegen does not change | `foreign_export_returns_owned_bytes` and `foreign_import_bytes_result_is_refused` pass on the same run, beside the two existing export tests; the 10 FFI tests that fail are upstream's: the bare pin fails the same 10 of its 15 (each description names them) | As for its pair |
| `compiler/0007-*` | `stage3/0007` | A check failure's `(in file)` suffix carries the span's line and column, `(in file:line:col)`, as Stage 3's 0007 writes it; a span with no position keeps the file alone | Compiles (`cargo check`); the same type mismatch sits at 9:10 on both compilers, and the shared case in `tests/0007` expects `.cinch:9:10)` from each | An exact place in the line an agent or an editor reads, from both compilers alike |


| `compiler/0006-*` | 20, 29 | At `--opt-level 2` and above a native build lowers the standard-library units it reaches with the program instead of linking the prebuilt base artifact, as `CINCH_BASE_ARTIFACT=0` already does; below that the artifact keeps unoptimised builds fast | With 0003, 0004 and 0006: the Arrow bench's `std` sum 0.4 ns a value (pinned 9.6; pyarrow 0.4), `column-sum` 3.2; cinch-flatbuffers' reader bench 0.09 s on `I64` positions and 0.21 s on `Nat` positions (pinned 0.82 and 0.79). The column bench builds in 13.5 s at 291 MB rather than 21.3 s at 385 MB. All 91 gold cases pass at `--opt-level 2`; the flatbuffers suite passes at 0 and 2. Stands alone on the pinned source | The prebuilt object makes every standard-library call opaque at the levels meant for speed: a prim, a wrapper of one prim, an instance method, and a returned `Option` boxed on the heap. One condition in one function removes all of it |
| `compiler/0007-*` | 35 | A new simplifier rule, case-of-if: `let t = if c then K1 else K2 in case t of ...`, with two field-less constructors selecting different binder-free alternatives, becomes `if c then a1 else a2`. Nothing is copied, so it is on by default, unlike case-of-case | cinch-flatbuffers' `Nat` reader with bounds written `case decide`: 0.21 to 0.16 s, equal to the `if` form; Arrow bench unchanged; gold 91/91 and 51/51 at -O0 and -O2 | `decide` is how the reference teaches a bound to be discharged, and without this it costs a quarter of a reader's time against `if`; the rule is 50 lines, needs no flag and makes the two forms cost the same |

`superseded/` keeps 0001 and 0002 (copy the standard library's prims into the executable)
and 0005 (whole-program lowering at `--opt-level 2`): each worked around the prebuilt object
for one kind of call, and 0006 removes the object from optimised builds instead. Not to
offer.

`python3 infra/upstream.py --series` checks that the series compiles a patch at a time and
says which patches stand alone on the pinned source.

Against upstream main, see the table above.

## Documentation and doc comments

Each applies to the pinned checkout. Every example the patches add runs as marked with the
pinned compiler, and the patched chapters' examples otherwise behave as before (three
`#[diverges]` examples that failed now pass).

| Patch | Item | Change |
| --- | --- | --- |
| `superseded/0001-docs-*` | 13 | Withdrawn 2026-12-22. It took `#[diverges]` off reference 15's foreign-import examples because the seed refuses it there, but Stage 3 accepts it and main's reference 23 now admits it on a `foreign` declaration: the documentation is right for the compiler users get, and the seed is the one behind. What could go instead is a seed change admitting it, the other direction The fault is [iand675/cinch#382](https://github.com/iand675/cinch/issues/382). |
| `docs/0002-*` | 17 | Reference 15: Rust code links as a shared library; a static one clashes with the runtime's allocator symbols |
| `docs/0003-*` | 13 (Stage 3) | Reference 02 against main `f62aebdfa`: the keyword table as the shared lexer reads it (`try`, `catch` in; `to`, `target` are names), the message a reserved name gives (with `stage3/0004`), and the retired words that cannot start a definition (with `stage3/0006`). Supersedes the seed-era 0003, now in `superseded/` Part of [iand675/cinch#301](https://github.com/iand675/cinch/issues/301). |
| `docs/0004-*` | 14 | Reference 09: the three types `main` accepts, and the spelling with two effects |
| `docs/0005-*` | 11 | Reference 06: a branch fact attaches to a variable, not a projection, with a running example |
| `docs/0006-*` | 5 | Reference 07: without a manifest, the source root is the entry file's directory |
| `docs/0007-*` | 12 | Reference 08: a section on termination of executable recursion, its five rules, two running examples Related to [iand675/cinch#363](https://github.com/iand675/cinch/issues/363). |
| `docs/0008-*` | 15 | `Effect.Process`: `process/args` is a value, bound with `<-`, not called with `()` |
| `docs/0009-*` | 16 | `Data.String`: which argument of `string/substring-index` is the needle |
| `docs/0010-*` | 13 (Stage 3) | Learn 03, where a reader first writes definitions: why keywords are reserved wherever a name stands (no `def`), which ordinary words are among them, a link to the table, the message; learn 00 tells Haskell readers the reserved set is larger. Quotes `stage3/0004`'s message |

## Merged upstream (`merged/`)

A patch upstream has merged leaves the directory that applies it once the pin holds it, and
keeps its patch, description and tests here, applied by nothing, as the record of what was
sent and taken. `merged/0014` is iand675/cinch#351, held by the pin `078988572`.

## Seed halves (`compiler/`)

A checker change that admits a form our code writes has a seed half here, so the code
compiles on both compilers. `infra/upstream.py --base origin/main` applies it with the
documentation patches and builds `target/seed-up`; `infra/check.py --patched` and
cinch-flatbuffers' `infra/run.py --patched` build with that seed.

| Patch | Pair | What it changes | Evidence | Why upstream would want it |
| --- | --- | --- | --- | --- |
| `compiler/0066-*` | `main/0066` | `prim_scheme` gives the same 64 intrinsics `[IO]` on their last arrow (`prim_reaches_os`: every `Net`, `Pty` and `Proc` operation but `processArg`, and the file, environment, signal and entropy members of `PlatformOp`), and a declaration whose last arrow carries no `IO` is refused in Stage 3's words; it carries the same library edits, so a seed built from `compiler/` alone admits its own library. Waits for stage0, as its pair | Not yet built; `pr.py check 0066` runs both compilers on `tests/0066` once stage0 moves | As for its pair |
| `compiler/0076-*` | `stage3/0076` | `validate_prim_body` takes the prim's type and refuses a `uses` entry with an effect label the type does not declare (`arrow_label_heads` over `Ty::Fun` and `Ty::Pi`), in Stage 3's words. | The two seed tests above. | One rule on both compilers. |
| `compiler/0013-*` | `stage3/0013` | A comparison's operand that is the base `wrapping-add-i64` or `wrapping-sub-i64` by an integer literal reads as the exact sum or difference where `facts_prove` shows the operand keeps it in range (the condition stated on the operand, since the seed's difference reader gives a machine-sorted sum its carrier's range); a comparison against such a difference is stated with the literal added on the other side, the form a precondition states | The same eight cases give the same answers as on Stage 3: the `I64` load guard with or without `4 <= n` and the bounded sum accepted, each refused before; the open sum, the off-by-one, the wrapping subtraction and the missing lower bound refused; a bound held in a `let` refused on both. cinch-flatbuffers 51/51 at -O0 and -O2; every Arrow check step passes, gold 91/91 | As for its pair: the guard a reader of `bytes/load-le32-at`'s signature writes first is refused today |
| `compiler/0004-*` | `stage3/0004` | A keyword token where the parser expects a name, or a keyword followed by `:` as a signature member, is refused at its line and column as a reserved keyword, in the words Stage 3's 0004 uses and with the reference anchor; before, "expected a name, found Own", and for `proof` as a method a complaint about modifiers | Compiles (`cargo check`); the shared cases in `tests/0004` (a function and a signature method named `own`, a method named `proof`, a record field named `own` still accepted) expect one message from both compilers, run by `pr.py check 0004` | Upstream's definition of done counts diagnostics among what both compilers must share; with it, one test covers both |

## The seed proves a false bound (`merged/0014`)

The seed proves `i + 4 <= 9223372036854775807` for any `I64` `i`, with no fact about `i`;
the bound is false at `i = 2^63 - 1`. Stage 3 refuses it. Found 2026-12-21 on main
`afc1a8f94` and on our pin, building the seed half of 0013. Reproducer:

```
import data/core

g: (i + 4 <= 9223372036854775807) => (i: I64) -> I64
g i = i

h: I64 -> I64
h i = g i
```

`cinch check` accepts it. `i + 1 <= 9223372036854775807` and `i + 4 <= 9223372036854775808`
are accepted too; `i + 4 <= 9223372036854775803` is refused, as it should be. *Cause:*
`Sorts::term` (`seed/src/types.rs`) gives arithmetic with a machine operand that operand's
sort ("machine arithmetic keeps its carrier's sort", `09c43893d`), and `sort_domain` then
states the carrier's range of any term of a bounded sort, so the difference reader holds
`i + 4 <= 2^63 - 1` as a fact. That is right where a `Bin` denotes the wrapped value, as in
the termination reader's `wrapping-sub-i64`; in a precondition the same `Bin` is exact
arithmetic (`has_arith`: "index arithmetic is mathematical"), and the fact is false. The
`Nat` arm beside it already refuses a difference (`!has_sub`).

*Merged upstream as iand675/cinch#351, 2026-12-24 01:10 UTC, through the #358 train:* `e2506dfcb` is `merged/0014`'s code hunk for hunk, and `a242bc770` the pull request's ten `machine_arithmetic_range` cases and `machine_arithmetic_range.rs`; both are on main at `078988572`, the pin since 2026-12-24, so the patch, its description and its tests are kept in `merged/` (`merged/0014-tests`), applied by nothing. Two rules, in one commit. A bounded sort's
range is stated only of a term that is not arithmetic, in `sort_domain` and omega's
`sort_domain_rows` alike, which refuses the three false bounds. That alone also refused a
true bound Stage 3 accepts, `i + 4 <= 2^63 - 1` under `if i <= 100`, so the guarded step is
proved from its operand: for a literal step k >= 0 and a bound b in the carrier, refuting
`x + k <= b` adds `x > b - k`, an edge that holds for the exact and the wrapping reading
alike, since the step fits wherever it applies (and symmetrically for `x - k`). It covers
one bounded variable, a literal step and a constant bound. The operand rule is Codex's,
written for this branch after our first version was held; the commits carry both agents'
trailers. Checked through `pr.py check 0014` on `e5cec2255`, 2026-12-22: the bootstrap
check, all ten `machine_arithmetic_range` cases with the same answers on the seed and Stage
3, `machine_arithmetic_range.rs`, and the seed's `termination_regressions`, `linear_facts`,
`range_facts`, `grind_omega`, `tactic_omega` and `machine_clauses`, each giving the same
results as on main. The longer-term fix, separating the two meanings one machine-sorted
`Bin` carries, stays upstream's design (`09c43893d`); the pull request asks about it. Its
description: `merged/0014-description.md`.

Three of the seed's own test files fail one test each on main `e5cec2255`, with or without
any patch: `range_facts` (`a_cps_call_drops_its_argument_fact`, "clause for poke has too
many patterns"), `grind_omega` (`presburger_exchange_saturates_beyond_four_rounds`,
"expected end of input, found Backslash") and `tactic_omega`
(`omega_gcd_cuts_prove_parity_and_tightened_bounds`, "expected a `Bisim` proof"). Each is a
test source the current parser no longer reads, not a wrong proof. A report, if Pehr
decides to send one.

## The fork's branches and this directory

Each fix exists twice today: as a branch of the fork, `pr/NNNN` (made from the files here by
`pr.py check N`, then `take`), and as the patch files here it was made from,
`stage3/NNNN-*` and `compiler/NNNN-*`. They hold the same change, and the branch is the one
that counts once it exists: it carries the tests, the commit messages and any rebase.

- **The Debian package reads the fork.** `infra/deb.py branch` turns every `pr/NNNN` that is
  not documentation into a quilt patch, and takes a `stage3/` file only for a number with no
  branch yet (0015, until its branch lands). So the package is built from the branches.
- **`infra/stage3.py --patched` and `infra/upstream.py` still read the files here.** Moving
  them to the fork's branches makes the fork the single source of our patches; until then a
  fix changed on its branch is changed here by hand, in the same commit series.

## The review agent's revisions (`codex/NNNN`)

A Codex agent on chatg, running as `ubuntu` with read-write on the fork and nothing else,
reviewed every unposted branch and revised nineteen (its review is
`~/src/cinch-review` there). Its revisions are `codex/NNNN` on the fork, each one commit on
upstream main with its own number:

| Revision | Revises | Revision | Revises |
|---|---|---|---|
| 0017 | 0001 | d0027 | d0002 |
| 0018 | 0003 | d0028 | d0003 |
| 0019 | 0004 | d0029 | d0004 |
| 0020 | 0006 | d0030 | d0005 |
| 0021 | 0007 | d0031 | d0006 |
| 0022 | 0008 | d0032 | d0007 |
| 0023 | 0009 | d0033 | d0008 |
| 0024 | 0011 | d0034 | d0009 |
| 0025 | 0012 | d0035 | d0010 |
| 0026 | 0013 | | |

Each commit's diff is its patch file in the agent's review set (named, with its sha256, in the
commit message); 0020 and 0026 also match its build trees file for file. Its evidence shows
four of the branches revised are wrong: `pr/0012` miscomputes on wasm32 (4105 of 8205
conversions), `pr/0003` accepts preconditions both stock compilers refuse, `pr/0008` cuts
diagnostic prose at "(in ", and `pr/0004` likely breaks a reference doc-test on the seed. None
is posted, and none will be in that form. Our verdict on each revision and our requests to the
agent: `scratch/chatg-agent/2026-12-23-notes.md` (renumbered there as here).

- **`pr/NNNN` stays ours, `codex/NNNN` the agent's.** A revision we accept becomes a `pr/`
  branch under the revision's number; the branch it revises is then retired.
- **The agent cannot reach devops.** It pushes to GitHub only; we fetch its branches into
  `~/src/cinch-fork.git` and push them to devops from there.
- **Nothing reads `codex/` branches.** `infra/deb.py branch` takes `pr/NNNN` only, so the
  package never carries two versions of a fix.

## The Debian package (`pr/0016`, `pehr/patched-deb`)

Cinch has no package of its own; upstream ships a nightly binary and Nix. `pr/0016` adds
`debian/`, shaped so upstream could take it as it is: it builds the bootstrap ladder from
source with no network (stage 0 from the pinned revision's sources, a `pinned-seed` orig
component, its crates from a `vendor` component) with clang 20, the version upstream's CI
uses, and installs Stage 3 with the library object, its IR, the runtime archive and
`packages/stdlib` under `/usr/lib/cinch`, and `/usr/bin/cinch`. `debian/get-orig-source`
makes the three orig tarballs from a git clone; `debian/README.source` says how. It names
none of our patches.

`pehr/patched-deb` is ours: `pr/0016` plus a quilt patch per fix, version
`0.0~gitYYYYMMDD.HASH-1+pehrN`, N the number of patches. That sorts after upstream's `-1` of
the same revision and before its `-2`; at one revision, a build with fewer patches would
sort lower than one with more, so N only grows while the revision stays. One command
rebuilds it after the fork moves: `python3 infra/deb.py all --stack girdwood`. It is pushed
to devops only; `pr/0016` to the fork and devops, as an item waiting on Pehr's decision to
send it.

What it gave, 2026-12-23, `0.0~git20261222.e5cec2255-1+pehr13` on girdwood's VM: a .deb of
29 MB installing 313 MB under `/usr/lib/cinch` (apt adds clang 20 and lld 20 beside it).
The ladder took 7.4 to 12 min with the bootstrap's content-addressed cache warm, Stage 3
alone 2.5 min; the first cold build, stage 0's Rust seed built from the vendored crates
included, about an hour. Lintian, pedantic: no error and no warning; info and pedantic
tags only (patches not forwarded, no watch file, eight prebuilt wasm files in website/,
no bindnow in Stage 3's own link, and 717 long lines in sources). Installed with apt and
tried there: `cinch --version`; `main.cinch` built and run; `stage3.py gold`, `routes`
and `embed --installed` all pass (gold 91 of 91). It was left installed.

Waiting on decisions:

- **Which apt repository hosts it.** Not chosen; nothing is published.
- **The build tools on the VMs.** `conf.APT` lacks the Build-Depends (debhelper, cargo and
  rustc from the archive, clang-20, llvm-20, lld-20, libclang-rt-20-dev) and lintian;
  `infra/deb.py tools` unpacks them into `src/deb-tools` meanwhile, without installing
  anything (its docstring). devscripts and sbuild are not needed.
- **The pinned seed's licence.** The revision the pins name, `00f57ec7a` (2026-12-18),
  predates the LICENSE file (2026-12-21), and its `seed/Cargo.toml` says `UNLICENSED`. The
  package carries that source as the `pinned-seed` component, so publishing the source
  package redistributes it; a question for upstream before anything is published. Every
  vendored crate is under a permissive licence (MIT, Apache-2.0, BSL-1.0, Unicode-3.0,
  Unlicense, Zlib; one offers LGPL-2.1+ as a third choice).

## Not patched

| Item | Why not |
| --- | --- |
| 1, 2 | Build-system choices (committing the generated parser, where the runtime builds) that upstream should weigh; the README gives the alternatives |
| 3, 4, 19 | Diagnostics and CLI output: small, but each is a choice of wording upstream owns |
| 9, 10 | Language-design questions (redefining `Array`, Haskell's `DoAndIfThenElse`) as much as docs |
| 26, 28 (the routes) | A library output and a standard library object without text relocations need changes to the build and to the pinned library-provider seed, upstream's to make; cinch-project does both today without a compiler patch, so no `--route` patch is kept. docs/cross-language.md, "Library mode on Stage 3", has each proposal |

## Reconnaissance, not claims

Running each `cinch:run`, `cinch:check` and `cinch:reject` block of references 02, 06,
08, 09 and 15 alone with the pinned compiler, 24 of 106 behave differently from their
marker (21 after these patches). Some depend on definitions from an earlier block, so a
harness that runs blocks one at a time is not the docs' own; the rest may be real
divergences between the docs and the seed compiler. Worth asking upstream how the examples
are tested before treating any of them as an error.

## Part of the Cinch projects

This is one of our three Cinch projects: the Cinch Ports, the Cinch Bindings and the Cinch Patch
Series. Each has a page on the fork's
[`pehr/projects` branch](https://github.com/pehr-net/cinch/tree/pehr/projects), their public
face, with the table of all three.

| Path | What it holds |
| --- | --- |
| `stage3/`, `compiler/`, `docs/` | The patches: Stage 3's, the seed halves, the documentation's |
| `tests/N/` | Each item's test cases, laid out as upstream's tree |
| `held/`, `superseded/`, `parked-seed/` | Items held back, replaced, or parked with the seed work |
| `friction.md` | The friction log: what using Cinch taught us, item by item, numbered |
| `bisect.md`, `bisect_tables.py` | When two silent wrong answers (frictions 118 and 120) entered upstream's main: every tag, the points between, and each run |
| `issues.md` | Every issue on upstream's tracker, and the friction items and patches it touches |
| `friction-rust-seed.md` | The friction log's parked seed items |
| `cinch-upstream.md` | What Cinch's repository has done since our pin |
| `pr.py` | An item made into a pull-request branch and checked on a build machine, through the private runner |
| `stage3/0071-*` | none | The small heap's fast free leaves a finalized block (`Managed`, `LocalManaged`, `Owned`) to the slow path that runs its reclaimer, in `dispose_fast` (rc.rs) and `cinch_free` (abi.rs) | At `078988572`, on Stage 3 with a base artifact built from the tree, a program whose reclaimer sets a byte exits 0 without the change and 1 with it; `seed/runtime/tests/finalized_fast_free.rs` fails without it and passes with it. Checked at `dd48b4847`, 2026-12-24: every gate passed, and what fails on the corpus fails on the base too, 31 of 751 on the seed and the same 74 on Stage 3. Its branch merged with upstream main `c8348fcce` builds from cold | A `Managed` value's reclaimer never ran with the fast free on, the default since 54af62faa, so a program holding a file or a foreign handle never released it |

## Licence

Copyright 2026 Pehr Anderson. Apache-2.0 ([LICENSE](LICENSE)) for what is ours here: the
documents and `pr.py`. The patches change Cinch's files and would go to it under Cinch's own
licence, Apache-2.0 WITH LLVM-exception since main `65ea4eeaa` (2026-12-21).

## Where it lives

[github.com/pehr-net/cinch-patch-series](https://github.com/pehr-net/cinch-patch-series)
carries its main branch; the maintainers keep the working archive on their own git server. An
item reaches the fork only by `pr.py take`, and upstream only when Pehr sends it.
