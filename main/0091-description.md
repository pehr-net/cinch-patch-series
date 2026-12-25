# 0091: filter_tests writes its fake cargo from a child process

**State: held on Pehr's word, 2026-12-25; not to be sent.** We keep it for our own runs: `pr.py`'s merge
step carries it, so that the race fails nobody's item. Written on `970e0380b`; it changes one test file
and no compiler, so it owes no build.

**Symptom.** `unmatched_filter_is_not_passing_evidence` failed once in `ci/run.sh diagnostics`, on
2026-12-25 with pull request 383 merged onto that main: "run cargo test fixture: Text file busy (os
error 26)". The same tree passed minutes later. The rerun overwrote the full log. The failure has
nothing to do with 383.

**Cause.** The test writes a script named `cargo` and starts it, while the file's other tests start
programs from other threads. A child forked in that moment holds a copy of the script's open file until
its exec, though the file is close-on-exec, and Linux refuses to start a file that is open for writing.

**Measured on one VM, Linux 7.0.** The unchanged test binary failed 42 of 1,500 runs, each time with
this error; with the change, 0 of 1,500. `tests/flaky/text_file_busy.rs` tells the causes apart, in
four rounds:

| The script is | Refused starts in a round |
| --- | --- |
| written and started with nothing else running | 0 of 400 |
| one of many, written and started on eight threads | 0 to 7 of 800 |
| written and started beside threads that only start programs | 6 to 11 of 400 |
| the same, closed and renamed into place before it is started | 4 to 15 of 400 |
| the same, written by a shell | 0 of 400 |

Renaming does not help: the open file stays with the child under any name.

**Change.** A shell writes the script, so the test process never has it open.

**Reviewed** from the diff by a reader who had not written it: the race is gone, and the script's bytes
and mode are as before. Two findings, both on the wording, are taken.

**Open pull requests, 2026-12-25.** None of the nine touches this file or repairs this. 393 hardens the
train against lost macOS runners and changes only workflows and the train's scripts.

**The same pattern elsewhere upstream,** read and not seen to fail, so left out of the patch. Each writes
a program and starts it, or has it started, in a file with other tests that start programs:

- a. `seed/tests/bootstrap_external_frontend.rs`, `fixture` (11 tests);
- b. `seed/tests/bootstrap_pipeline.rs`, the fake `clang` (3 tests);
- c. `seed/tests/prim_verify_diff.rs`, the mock `cvc5` (13 tests);
- d. `seed/tests/staging.rs`, `schema_tool` (32 tests);
- e. `tools/cinch-bootstrap/tests/bootstrap_tests.rs`, `write_fake_clang` and other places (27 tests,
  some of them one at a time under a lock). It runs in the same CI step as `filter_tests`.

`tools/cinch-llvm-daemon/src/lib.rs` does it too, but has only one test. The Stage 3 runner uses one
test thread, so there the `seed/tests` files are exposed only to children a test itself leaves running.
