Run a finalized block's reclaimer when the small heap frees it on the fast path

The last reference to a `Managed` value should run its reclaimer. When that reference is
dropped on the thread that made the value, the reclaimer does not run:

```cinch
import data/bytes as bytes
import data/machine (eq-u8)
import foreign/managed

-- The reclaimer sets a byte that the program reads after the value is gone.
mark: Bytes -> Unit
mark flag = if 0 < bytes/len-i64 flag then bytes/set-u8-at flag 0 1 else ()

#[inline(never)]
use-once: Bytes -> Int
use-once flag =
  let m = new (7: Int) (\x -> mark flag) in
  with-managed m (\r -> copyOut r)

main: Int
main =
  let flag = bytes/new 1 in
  let v = use-once flag in
  if v == 7 && 0 < bytes/len-i64 flag then (if eq-u8 (bytes/get-u8-at flag 0) 1 then 1 else 0) else 9
```

It should exit 1, and exits 0. The reclaimer closure and the payload are also left live, so a
program that wraps a file or a foreign handle this way never releases it.

`dispose` runs the reclaimer (`finalize_block`) before it frees a finalized block. Two paths try
the small heap's fast free first: `dispose_fast` in rc.rs, and `cinch_free` in abi.rs. Both take
it for any shaped kind whose shape has not escaped. `cinch_finalized_new` allocates its block
shaped, so a finalized block qualifies, and its memory goes back to the page before `dispose`
sees it. With the fast free off (`CINCH_RC_DEBUG=1`, or an allocator hook installed) the
reclaimer runs.

This branch adds `KIND_FINALIZED` to what those two conditions leave to `dispose`. Every other
kind keeps the fast free.

The test is `seed/runtime/tests/finalized_fast_free.rs`. It drops a finalized block as a root, as
a constructor's field and through `cinch_free`, and checks that the reclaimer ran each time and
that no block is left live. It is a file of its own, as `small_heap.rs` is, because a hook that
another test installs turns the fast free off for the whole process. That is also why the existing
`published_finalizer_and_payload_survive_concurrent_last_drops` passes in a full
`cargo test --lib`; run alone at `078988572`, it fails its reclaimer count.

The program above is not added as a corpus case, because a program links the runtime of the
pinned library provider, which predates this change. To see it here, build a base artifact from
this tree with `tooling/build_base_artifact.sh` and pass its receipt as `--library-artifact` to
`tooling/bootstrap.sh build --stage 3` and to `tooling/run-stage-targets.sh`.

Checked at `078988572` on x86-64 Linux: `tooling/bootstrap.sh check` passes with a base artifact
built from this tree; the new test fails without the change and passes with it; and the program,
on Stage 3 with a base artifact built as above, exits 0 without the change and 1 with it.
