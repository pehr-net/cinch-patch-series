//! Near variants of one upstream test that failed once, to tell its possible causes apart.
//!
//! The failure: 2026-12-25 00:03 CST, on the VM chatg, in upstream's `ci/run.sh diagnostics` on
//! upstream main 970e0380b with pull request 383 merged. The test
//! `unmatched_filter_is_not_passing_evidence` (tools/cinch-bootstrap/tests/filter_tests.rs) stopped
//! with "run cargo test fixture: Text file busy (os error 26)". The same tree passed minutes later.
//! The full log was overwritten by that second run; the lines quoted here are what was kept.
//!
//! What the test does: it writes a small script named `cargo`, makes it executable and starts it,
//! while the file's other tests, on other threads, start programs of their own. Linux refuses to
//! start a file that any process holds open for writing.
//!
//! The cause, found the same day: a child that another thread forks while the script is being written
//! holds a copy of the open file until its exec. Upstream's own test, unchanged on 970e0380b, failed 42 of 1,500
//! runs, all this way; with the script written by a shell, 0 of 1,500 (main/0091, the fix, which we
//! keep for our own runs and do not send).
//!
//! It runs on every compiler build of ours and stays on (Pehr, 2026-12-25). It may go if the failure
//! never comes back. At the rate measured, about 3 runs in 100, 105 clean runs of upstream's own test
//! in a row leave a 4% chance that it was luck. Runs that carry 0091 do not count toward that.
//!
//! The variants, one after another, each a few hundred starts:
//!   alone     write and start, nothing else running. A failure here means the machine or the
//!             file system, not threads.
//!   copies    eight threads, each writing and starting a script of its own, as many copies of the
//!             upstream test at once would.
//!   beside    one thread writes and starts; three others only start programs and write nothing.
//!             A failure here means a child of theirs still held the script open.
//!   renamed   as `beside`, with the script written under another name, closed, and renamed into
//!             place. Failures here as in `beside` mean the open file is the cause, not a script
//!             seen half written.
//!   by-child  as `beside`, with the script written by a shell started for it, so this process never
//!             has it open. The remedy: it must not fail.
//!
//! Run: rustc --edition 2021 -O -o text_file_busy text_file_busy.rs && ./text_file_busy
//! Prints a count for each and exits 1 when `alone` or `by-child` failed, or anything failed
//! otherwise than by "Text file busy". Failures in the three between are the race itself, counted
//! and expected.
use std::fs;
use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread;
use std::time::Instant;

const TEXT_FILE_BUSY: i32 = 26;
const SCRIPT: &str = "#!/bin/sh\nexit 0\n";

#[derive(Clone, Copy, PartialEq)]
enum Way {
    Written,
    Renamed,
    ByChild,
}

/// A fresh directory holding the script `cargo`, as upstream's test makes it.
fn script(root: &Path, name: &str, way: Way) -> PathBuf {
    let bin = root.join(name);
    fs::create_dir_all(&bin).unwrap();
    let cargo = bin.join("cargo");
    match way {
        Way::Written => {
            fs::write(&cargo, SCRIPT).unwrap();
            fs::set_permissions(&cargo, fs::Permissions::from_mode(0o755)).unwrap();
        }
        Way::Renamed => {
            let draft = bin.join("draft");
            fs::write(&draft, SCRIPT).unwrap();
            fs::set_permissions(&draft, fs::Permissions::from_mode(0o755)).unwrap();
            fs::rename(&draft, &cargo).unwrap();
        }
        Way::ByChild => {
            let made = Command::new("/bin/sh")
                .args(["-c", "printf %s \"$2\" > \"$1\" && chmod 755 \"$1\"", "sh"])
                .arg(&cargo)
                .arg(SCRIPT)
                .status()
                .unwrap();
            assert!(made.success());
        }
    }
    bin
}

/// Writes and starts `rounds` scripts; the count that were refused as busy.
fn starts(root: &Path, who: usize, rounds: usize, way: Way) -> usize {
    let mut busy = 0;
    for round in 0..rounds {
        let bin = script(root, &format!("{who}-{round}"), way);
        // By name through PATH in a cleared environment, as cinch-bootstrap's run_in_slot does.
        match Command::new("cargo").env_clear().env("PATH", &bin).status() {
            Ok(status) => assert!(status.success()),
            Err(e) if e.raw_os_error() == Some(TEXT_FILE_BUSY) => busy += 1,
            Err(e) => panic!("start {}: {e}", bin.display()),
        }
        fs::remove_dir_all(&bin).unwrap();
    }
    busy
}

/// `starts` on one thread while three others start a program that is already there.
fn beside(root: &Path, rounds: usize, way: Way) -> usize {
    let done = AtomicBool::new(false);
    thread::scope(|scope| {
        for _ in 0..3 {
            scope.spawn(|| {
                while !done.load(Ordering::Relaxed) {
                    Command::new("/bin/true").stdout(Stdio::null()).status().unwrap();
                }
            });
        }
        let counted = scope.spawn(|| starts(root, 0, rounds, way)).join();
        done.store(true, Ordering::Relaxed);
        counted.unwrap()
    })
}

fn main() {
    let root = std::env::temp_dir().join(format!("text-file-busy-{}", std::process::id()));
    fs::create_dir_all(&root).unwrap();
    let mut failed = false;
    let mut variant = |name: &str, total: usize, must_hold: bool, run: &dyn Fn(&Path) -> usize| {
        let begun = Instant::now();
        let busy = run(&root);
        let verdict = match (must_hold, busy) {
            (true, 0) => "ok",
            (true, _) => "FAILED",
            (false, 0) => "no race seen",
            (false, _) => "the race",
        };
        println!("text-file-busy {name}: {busy} of {total} starts refused, {verdict} ({} ms)", begun.elapsed().as_millis());
        failed |= must_hold && busy > 0;
    };
    variant("alone", 400, true, &|r| starts(r, 0, 400, Way::Written));
    variant("copies", 800, false, &|r| {
        thread::scope(|scope| {
            let threads: Vec<_> = (0..8).map(|who| scope.spawn(move || starts(r, who, 100, Way::Written))).collect();
            threads.into_iter().map(|t| t.join().unwrap()).sum()
        })
    });
    variant("beside", 400, false, &|r| beside(r, 400, Way::Written));
    variant("renamed", 400, false, &|r| beside(r, 400, Way::Renamed));
    variant("by-child", 400, true, &|r| beside(r, 400, Way::ByChild));
    fs::remove_dir_all(&root).unwrap();
    std::process::exit(failed as i32);
}
