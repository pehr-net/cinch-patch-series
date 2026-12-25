# 0011: who gains from it

Read at upstream's 970e0380b; nothing was run for this. **A user of `cinch build` pays the cost today,
and 0011 does not help them.** It helps only a program built through the `cinch-bootstrap` crate, which
is how our own driver builds.

a. **`cinch build` at `-O2` pays.** `-O2` is `--release`, which turns the front end's inlining on
   (`effective-inlining`, pipeline/cli.cinch), but `inline-plan` (runtime-ir/post-pass.cinch) is
   made from the program's own definitions. `link-object-client-tuned` (pipeline.cinch) then hands clang
   the program's IR and the library as a finished object. So each `wrapping-add-i64` and its like
   stays a call. No setting gives clang the library's code.
b. **`CINCH_SCALAR_IMPORTS=1` is not for that user either.** Only the bootstrap reads it, for building the
   compiler itself (bootstrap.rs, Stages 2 and 3).
c. **Why it is experimental is not written down.** 1f5110689 has one line of message. tooling/README.md
   calls it experimental, needs a clang that takes `-mlink-builtin-bitcode`, and says how to compare
   cold builds, which reads as a build time not yet settled. That last part is our reading.
d. **Upstream has an open plan nearby**: its issue 161, "Generalize demand-driven importing", loads the
   bodies of imported functions where that pays, in the normal Stage 3 pipeline. It would cover
   this case and more. So the way to raise it is a question there, with the count, before any patch.
e. **The smallest patch that would help the user**, if the answer is yes: the library build writes the scalar
   bitcode beside `library.o` and records its hash in `base-objects.json`; `link-object-client-tuned`
   checks the hash and adds `-Xclang -mlink-builtin-bitcode`. The selection of scalars, now Rust in the
   bootstrap crate, would move to where the library is built.

**Still to count**, last in the queue: a scalar loop built by `cinch build --release`, and how many of
its instructions are calls into the library's scalars.

## Mistakes it could make

| Mistake | What rules it out |
| --- | --- |
| It inlines code that is not the library's | refused unless `library.ll` has the hash the interface package records; a unit test gives it another library's IR |
| `library.ll` and `library.o` differ in meaning | nothing here: both come from one build, and the hash covers the IR alone. Upstream's own import has the same gap |
| It imports a function that is more than arithmetic on its arguments | upstream's `scalar_definitions` takes only integer functions with a fixed list of instructions, no memory and at most one call to another such function; its unit test |
| An object built with other scalars is taken from the cache | the bitcode's digest is part of the key; upstream's unit test |
| The inlined code behaves otherwise than the call | not proved. It relies on clang. The ports' conformance suites, with it and without it, are the evidence |
