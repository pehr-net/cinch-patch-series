Run a finalized block's reclaimer when the small heap frees it on the fast path

Dropping the last reference to a `Managed` value should run its reclaimer. With the small heap's
fast free on, which is the default, it does not. The reclaimer closure and the payload are also
left live, so a program that wraps a file or a foreign handle this way never releases it.

The runtime has to run the reclaimer (`finalize_block`) before it frees a finalized block. Two
paths try the small heap's fast free first: `dispose_fast` in rc.rs, and `cinch_free` in abi.rs.
Both take it for any shaped kind whose shape has not escaped. `cinch_finalized_new` allocates its
block shaped, so a finalized block qualifies, and its memory goes back to the page with the
reclaimer not run, whichever thread drops the last reference. Both fast paths came with
54af62faa. With the fast free off (`CINCH_RC_DEBUG=1`, or an allocator hook installed) the
reclaimer runs.

With this branch neither path fast-frees a finalized block. `dispose_fast` hands it to `dispose`,
and `cinch_free` goes on to its own slow path; each already runs the reclaimer first. Every other
kind keeps the fast free.

The test is `seed/runtime/tests/finalized_fast_free.rs`. It drops a finalized block as a root, as
a constructor's field and through `cinch_free`, and checks that the reclaimer ran each time and
that no block is left live. It is a file of its own, as `small_heap.rs` is, because a hook that
another test installs turns the fast free off for the whole process. The existing
`published_finalizer_and_payload_survive_concurrent_last_drops` shows it too when run alone
(`cargo test --lib published_finalizer`): it fails its reclaimer count without this change and
passes with it.

There is no corpus case, because a program links the runtime of the pinned library provider,
which predates this change.

Checked at `dd48b4847` on x86-64 Linux: `tooling/bootstrap.sh check` passes with a base artifact
built from this tree, and the new test fails without the change and passes with it.
