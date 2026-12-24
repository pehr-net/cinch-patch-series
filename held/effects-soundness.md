# What Cinch's effect types prove

A port that claims `effects/pure-core` says its core reaches no network, no filesystem, no
clock, no environment and no entropy, and that the claim is checked rather than promised. This
page asks whether Cinch's types can carry that claim: how effects are typed on the two
compilers, every way found for an effect to leave the types, what authority the standard
library hands out without a handle, and how other systems state the same property. It reads
upstream Cinch at e5cec2255 with the Cinch Patch Series (checked against main 078988572 where
noted), in the form of `held/trust-base.md`. Every behaviour marked *built* was compiled, and
where it says so run, on Stage 3 (chatg, 2026-12-23) and checked by the seed
(`cinch check`); the cases are in the refusal corpus form (`-- expect:`).

## a. The claim, and the four keys

- a1. `effects/pure-core`: the functions a port names have no effect row: their types prove
  they perform no I/O.
- a2. `effects/capability-only`: every I/O the port performs goes through a value it was
  handed (a socket, a file, a directory), not through a name or a path it chose.
- a3. `effects/foreign-listed`: every foreign symbol the port reaches is in its build
  manifest's `assumptions.foreign`, with the effect row it was declared with.
- a4. `effects/bounded-writes`: a write the port performs is to a resource it was handed,
  within the bound it was handed.

a1 is what types can prove today, once the holes in section c are closed. a2 and a4 are not
expressible in the standard library as it stands (section d). a3 is a manifest property:
it holds for `foreign import ccall` of an external symbol and fails for runtime intrinsics
(section c, c2).

## b. How effects are typed

- b1. **One row form on both compilers.** A row is written `[E] T`, for `Unit -> [E] T` at the
  Core level; labels are kernel labels (`#kernel.ForeignIO` for `IO`, `MVar`, `STM`,
  `Channel`, `Blocking` and the rest) or user `effect` declarations, with an optional region
  (`IO r`). Inference unifies rows on application and on every arrow, closures included, and a
  function's signature must state the row its body has. Stage 3 does this in
  `compiler/cinch/infer/`, the seed in `check_decls.rs`.
- b2. **The two agree on every ordinary case built.** An effectful closure stored in a pure
  record field, a row-polymorphic callback applied in a pure caller, an imported `[IO]`
  function called from a pure function, and a `foreign import` whose result arrow omits its
  effect are each refused by both compilers; the imported function declared `[IO]` at its
  caller is accepted by both.
- b3. **Where they differ.** Stage 3 refuses a label like `[Foreign Lib]` crossing a module
  boundary ("resolved effect label has an unknown identity or region"): it fails closed, which
  is a usability gap, not a hole. The seed refuses a polymorphic or non-kernel label in a
  `prim`'s `uses` entry ("monomorphic and unconstrained"), which Stage 3 accepts.
- b4. **The rule for foreign code.** A `foreign import ccall` of an external symbol must name
  an accounted label on its result arrow (Stage 3 `foreign.cinch` `arrow-envelope-error`, the
  seed `check_decls.rs`, "a foreign import must declare its effects"). So C reached by name
  cannot be called from a pure type.

## c. The escapes

| Path | Stage 3 | Seed | Friction, item |
|---|---|---|---|
| c1. A `foreign import` omitting its effect | refused, built | refused, built | none needed |
| c2. A runtime intrinsic (`cinch.runtime.*`) redeclared under its pure contract | **admitted, built and run**: `main: Int` reads `PATH`, opens `/etc/hostname`, draws different random bytes from one pure function | **admitted, built** | 81, patch 0066 |
| c3. A `prim` whose row is pure, calling an effectful foreign function through `uses` | **admitted, built and run**: a pure function reads the monotonic clock through `uses (time: I64 -> [IO] I64)` | **admitted, built** with the `[IO]` entry (a `[Foreign Lib]` entry it refuses as not monomorphic) | 87 |
| c4. A handler that discharges `IO` (the unsafePerformIO path) | refused, built: "handler needs its actual checked effect declaration"; the kernel label cannot be spelled in source | refused, built | none |
| c5. The `cinch_` prefix (friction 71) | not an effect escape: a `cinch_*` symbol is an ordinary external and needs its row (the stdlib's clock is declared `[IO]`) | same | 71 is about refined results |
| c6. An assumed `prim` body (friction 72) | read from the code: the LLVM text of an assumed body is not checked against the prim's row, so it may call anything the linker resolves; not built | same | 72 |
| c7. A closure or higher-order call hiding an effect | refused, built | refused, built | none |
| c8. An effect lost across export and import (friction 15) | refused for `[IO]`, built; fails closed for a non-kernel label (b3) | refused, built | 15 for the label case |

### c2. Runtime intrinsics

A `foreign import` of a `cinch.runtime.*` symbol does not go through b4's rule: it is matched
against the intrinsic's canonical contract (Stage 3 `builtin.cinch` `platform-intrinsic`,
registered by `infer/alloc.cinch` `register-other-monomorphic-intrinsic`; the seed
`core.rs` `PrimOp::sig` through `check_decls.rs` `prim_scheme`), and nothing restricts which
module may declare one. The contracts were pure by design: the stdlib's `Effect.Net`,
`Effect.Pty` and `Effect.Process` headers said the units are "pure at the boundary" and the
wrappers are "where the `IO` discipline lives". Every one of the 64 platform intrinsics that
reach the operating system can be redeclared from a user module on both compilers, built:

- environment: `envGet envList envSet envUnset`;
- files and directories: `fsCanonicalize fsChdir fsChmod fsFileClose fsFileFlush fsFileRead
  fsFileReadAt fsFileSeek fsFileTruncate fsFileWrite fsGetwd fsMkdir fsOpen fsReadlink
  fsRemove fsStatExt fsSymlink fsTempDir`;
- sockets: `netClose netListenerAddr netListenerClose netRead netReadUntil netResolve
  netSetReadTimeout netSetWriteTimeout netTcpAccept netTcpConnect netTcpConnectTimeout
  netTcpConnectUntil netTcpListen netUdpAddr netUdpBind netUdpClose netUdpRecvFrom netUdpSend
  netUdpSendTo netUnixConnect netUnixDgramSend netUnixListen netWrite netWriteUntil`;
- processes and terminals: `processArgCount processClose processCloseStdin processKill
  processPid processRead processSpawn processWait processWriteStdin ptyClose ptyOpen ptyRead
  ptyResize ptySpawn ptyWait ptyWrite`;
- `randomBytes`, `signalSend`.

The device and array-plan intrinsics are outside the platform table and reach no file,
socket, clock, environment or entropy; `processArg` reads the runtime's own argument vector.
The clock is reached only through `cinch_clock_*` externals, which b4 already covers. A
declared intrinsic also lands in the manifest as `kind: "intrinsic"`, not `"import"`, so a3
does not list it.

Patch 0066 (`main/0066` with its seed half `compiler/0066`; kept out of `stage3/` until stage0 moves) gives the 64 contracts `[IO]`,
refuses a declaration that drops it in the same words on both compilers ("runtime intrinsic S
reaches the operating system and must be declared with [IO]"), and moves the stdlib, the
Postgres package, the compiler's own declarations and upstream's fixtures to `[IO]`. It does
not bootstrap on its own: stage 1 is compiled by the pinned stage0 seed, which compares an
intrinsic's declaration exactly with the old pure contract and so refuses the compiler's own
`[IO]` declarations (built on 078988572: `bench-runner.cinch`, `fsMkdir`). So whatever closes
c2 accepts the compiler's pure declarations until stage0 moves: either a first step in which
both compilers accept `[IO]` as well as pure, with the refusal following a stage0 bump, or an
exemption by package, which needs a package identity a user module cannot claim. Until one
is in the lane, the porting kit's effects check refuses any port whose interface declares a
`cinch.runtime.*` or `cinch.prim.*` symbol.

### c3. `uses` rows

A `prim` with a trusted body may call foreign functions named in its `uses` clause, each with
a closed explicit row (Stage 3 `foreign.cinch` `contained-ir`). Nothing checks that the
prim's own row covers its uses' rows, so `[IO]` in a `uses` entry disappears at the prim's
type. The manifest records the prim's identity in `assumptions.primitives` without its
callees. Patch 0076 (`stage3/0076` with its seed half `compiler/0076`), in the same family as
0066, refuses a prim whose own type omits any effect label of its `uses` entries, on both
compilers.

### c4. Handlers

`handle e with IO` in a pure function is refused on both compilers: `IO` is a kernel label
with no `effect` declaration, and a handler needs one. The kernel's own name for it
(`#kernel.ForeignIO`) is not a token either parser accepts. No stdlib function runs an `[IO]`
computation from a pure type. So Cinch has no `unsafePerformIO`; c2 and c3 were the paths
that played its part.

## d. Ambient authority

- d1. **Every I/O authority is one label.** The design proposes finer authorities
  (`design/surface-syntax-v2-proposal.md`: `[Fs r]`, `[Net r]`, `[Clock r]`, narrowed
  top-down from `main` and mocked by a handler in tests), and the kernel knows those labels,
  but no standard-library module uses them: environment, files, sockets, processes, the clock
  and entropy are all `[IO]`. A type can prove "no I/O"; it cannot prove "no network but
  files".
- d2. **Authority is reached by name.** `effect/env`'s `get: String -> [IO] ...`, `now: [IO] Timestamp`,
  file opens by `Path`, TCP connects by host and port: any `[IO]` function may reach any of
  them. Sockets, files and children are handles once opened, but nothing hands out the right
  to open one. So a2 and a4 cannot be claimed by types today; they would need either the
  finer labels of d1, used by the stdlib, or capability values (a directory handle that opens
  only beneath itself, as WASI and Capsicum give).

## e. How others state it

| System | What is proved | How an escape is closed | Cinch's nearest |
|---|---|---|---|
| Safe Haskell | A `Safe` module cannot use `unsafePerformIO`, `unsafeCoerce` or FFI imports without `IO`; trust is per package (`-fpackage-trust`) | The unsafe operations live in modules a Safe module cannot import | c2 is Cinch's `unsafePerformIO`: a reserved name any module may declare. 0066 closes it by contract rather than by module, since Cinch has no trusted-package flag |
| Koka | Row-typed effects, inferred; `io` is a combination of finer labels (`fsys`, `net`, `ndet`, `ui`) and the stdlib uses them | Externals declare their effect; the type is the contract | Cinch has Koka's rows and the finer labels in its design, but one label in its stdlib (d1) |
| WASI, Capsicum | No ambient authority: a module gets file-descriptor capabilities from its host and opens paths only beneath a handed directory | The ambient calls do not exist in the module's world | d2: Cinch opens by path from any `[IO]` context |
| Go's capslock | Not a type property: a call-graph analysis that reports which packages reach which capability classes (network, files, exec, unsafe) | A report reviewed per dependency update | What the kit's effects check is, until types say more: a listing of reached intrinsics and externals |
| Rust's cackle | A per-crate allowlist of APIs (`std::net`, `std::fs`, `std::process`) checked at link time over the object files | The build fails on a crate using an API it was not granted | The manifest's `assumptions.foreign` plus 0066 would give the same per-symbol listing, including intrinsics |

## f. Gaps, in order

- f1. Runtime intrinsics redeclared pure (c2): friction 81, patch 0066.
- f2. A `prim`'s row not covering its `uses` (c3): friction 87, and a fix in 0066's
  family.
- f3. Assumed `prim` bodies are unchecked against their rows (c6, friction 72); a verified
  body's row is checked only as far as its translation validation reads calls.
- f4. One `IO` label (d1) and authority by name (d2): a design question for upstream, not a
  series item.
- f5. A non-kernel label across modules fails closed on Stage 3 (b3, friction 15).
