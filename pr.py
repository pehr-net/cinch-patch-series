#!/usr/bin/env python3
"""Make a pull-request branch of one of our upstream items, check it with upstream's own
gates on the VM, and bring it to the push-only copy of the fork on the workstation.

    python3 pr.py check N [--lib]   # branch pr/N from upstream main, then its gates
    python3 pr.py merge N           # its first gate alone: merged with the newest upstream main
    python3 pr.py take N            # the checked branch into conf.PR['fork'], unpushed
    python3 pr.py check dN          # documentation patch N (docs/N-*.patch)
    python3 pr.py check N --branch fork/pr/N   # a branch as the fork holds it

An item is everything numbered N: `main/N-*.patch` where the item has a form rebased onto
upstream main (the pin's forms stay in stage3/ and compiler/ for the series build), else
`stage3/N-*.patch` and `compiler/N-*.patch` (a pair, one change to each compiler), each
committed with its own message, then
`tests/N/`, laid out as upstream's tree (`seed/tests/cinch/<suite>/<case>.cinch`),
committed with the message in its `MESSAGE` file. A documentation item, `dN`, is
`docs/N-*.patch` alone, and its only gate is that it applies and passes
`git diff --check`. Authorship and trailer: the runner's conf.PR.

Runs from this checkout, with the scripts and settings of the private runner whose checkout
CINCH_SERIES_RUNNER names: its infra/ holds hosts.py, sandbox.py, stage3.py and conf.py.

check runs in the build sandbox, with no network: it clones upstream main from the --watch
clone into work/cinch-pr-LANE (working state, replaced by the lane's next check; one check per lane at a time), commits the item on
branch pr/N, merges that with the newest upstream main fetched and runs upstream's quick CI steps
on the merge (MERGE_GATE), and runs the gates upstream's AGENTS.md asks of a lane: `tooling/bootstrap.sh
--seed-stage3 SEED check` (stages 2 and 3 from an earlier Stage 3, their fixed point, smokes
and the interface self-check). SEED is plain main's Stage 3 from the runner's `infra/stage3.py build`: the lane's
own work/cinch-stage3-LANE when it holds a whole Stage 3, else the main lane's work/cinch-stage3
when that is whole at the pin, read only (stage3.py's plain_tree; the check prints which), standing in for upstream's cached N-1: a cold check never passes here to
cache one, since on main `afc1a8f94` its stage 0 smoke fails on Linux. Then every
case of the corpus, the item's and every other, through `cargo test --test cinch_corpus` on the
seed and again on the
Stage 3 it built through `tooling/run-stage-targets.sh --stage 3`, the runner AGENTS.md names,
which wraps the compiler with its library object and runtime and sends a fixture of several
modules through `module_build` as a program's build does, with a base artifact built from
the tree (`tooling/build_base_artifact.sh`, as AGENTS.md has a lane do) when the item changes
`packages/stdlib` or `seed/runtime`, read by the bootstrap gate's Stage 3 and by every Stage 3
gate, so Stage 3 sees the item's library rather than main's; the same for every
`seed/tests/*.rs` it adds or changes; the corpus and a suite each pass when the item fails no test that
plain upstream passes, on the seed and on Stage 3 alike (SUITES_GATE; the tests failing on both
are named; a corpus case marked `-- expect-broken:`, whose failure upstream's test does not report, counts as
failing unless the run lists it as passing); every test the item adds, corpus case or #[test], must fail on plain upstream on
at least one compiler unless it says why it passes there, and the check prints where each fails
(NEW_TESTS_GATE); an item that changes `tools/cinch-bootstrap` runs that crate's `cargo test --lib`;
the series' refusal corpus, `refuse/`, goes through the same Stage 3 runner, every case but
those whose `-- needs:` line names another item, so a refusal a build should make and does not
fails the check;
--lib adds the seed's `cargo test --lib`, and each --seed-test NAME one of the seed's existing test files, both in release, since a debug test
binary carries the whole compiler unoptimised and runs for most of an hour.
Each gate prints its wall time. On success the branch is written as a git bundle to
target/pr-bundles/N.bundle (the product, a few kilobytes). However the check ends, the tree's
build outputs are removed (working state, several gigabytes), after a check that ends with the
shared build cache over its cap, and unused by any other build, has swept it with upstream's `cache
gc` (the runner's sandbox.CACHE_SWEEP); and it refuses to start with less than 12 GB
free.
A check's unit holds its lane's lock (work/pr-lane-LANE.lock) from before it touches the
lane's input until the bundle is written; a second check in the same lane refuses at once,
naming the holder, and exits 75. The item reaches the VM in an inbox of the run's own
(work/pr-input-in-RUN-LANE), moved into the lane's input once the lock is held. Gate logs are
the lane's own, in target/pr-logs-LANE. The check runs as the lane's own unit, which writes to
a log its client follows (target/unit-logs-LANE), so a cut ssh session leaves it running; the
runner's infra/stop.py lists and stops it, and the lock ends with it.
The commits a check makes carry the committer date of the item's last series commit (its
patches and tests), so rechecking an unchanged item on the same upstream base gives the same
hash; an item with uncommitted changes gets the check's own clock, and the check says so.

--base REV puts the item on another revision of the watch clone than its main; the check names
the full commit it used. --compiler TREE (or CINCH_SERIES_COMPILER) names a tree on the machine,
plain upstream at exactly that commit, whose built Stage 3 is the SEED, so the seed stands at the
item's own base and base results on Stage 3 come from it; the check holds TREE.lock shared while
it runs. Without one the runner's stage3.base_compiler(stack, base) may give such a tree;
otherwise the SEED is the plain Stage 3 at the pin, as above, and the base must be the pin: the
check refuses to start on another base without that base's own compiler (NOT_THE_BASES). The check writes what it used, item
commit, base, compiler and the compiler's commit, to target/pr-bundles/N.json beside the bundle.
--phase build stops after bootstrap-check, compiles the test binaries the remaining gates run (the
seed's corpus and suite tests, those --lib and --seed-test name, the bootstrap crate's when the
item changes it, and the Stage 3 runner) and keeps the tree, recording its base and base artifact
in TREE/.pr-built. --phase test runs the remaining gates on that tree, on the same base or not
at all, in a unit and a build slot of its own (a documentation item takes none),
writes the bundle and removes the tree. So many items can
build side by side and be tested as each is ready, each in a lane of its own; --jobs N sets the
build's cargo and bootstrap jobs (default 3).

A check that ends, passed or failed, removes its tree, the base's and what both built; its logs,
bundle and base results stay. --keep leaves them all, to look into a failure; the lane's next
check removes them.

--branch REF checks a branch someone else wrote, as it stands: REF names a ref of the fork's
push-only copy (`fork/pr/0014` after `git fetch fork`), its commits from main shipped as a
bundle and checked on upstream main, authorship untouched. The gates and the bundle are the
same; take then brings back those commits.

take copies that bundle here and fetches it into conf.PR['fork'] as branch pr/N. Nothing
is pushed: pushing makes it public, a decision taken item by item."""
import argparse
import io
import os
import re
import secrets
import shlex
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import wide

REPO = Path(__file__).resolve().parent
# The runner checkout whose infra/ supplies the scripts a check runs through (hosts, sandbox,
# stage3) and their settings (conf, with PR: authorship, trailer and the fork's push-only copy).
RUNNER = 'CINCH_SERIES_RUNNER'


def runner():
    """Import the runner's modules from $CINCH_SERIES_RUNNER/infra into this module, and the
    places on the VM that follow from its sandbox. Only check and take need them, so the item
    logic and its tests run without a runner."""
    global conf, hosts, sandbox, stage3, TREE, INPUT, LANE_LOCK, BUNDLES, LOGS  # noqa: PLW0603
    root = os.environ.get(RUNNER)
    if not root:
        sys.exit(f'{RUNNER}: set it to the runner checkout whose infra/ holds hosts.py, sandbox.py, stage3.py and conf.py')
    sys.path.insert(0, str(Path(root).expanduser().resolve() / 'infra'))
    import conf  # noqa: PLC0415
    import hosts  # noqa: PLC0415
    import sandbox  # noqa: PLC0415
    import stage3  # noqa: PLC0415
    # One tree, input and bundle folder per lane (the runner checkout pr.py runs through), so
    # checks from different lanes on one machine never share files. Two checks from one lane still do.
    TREE = f'{sandbox.WORK}/cinch-pr{sandbox.LANE}'
    INPUT = f'{sandbox.WORK}/pr-input{sandbox.LANE}'
    LANE_LOCK = f'{sandbox.WORK}/pr-lane{sandbox.LANE}.lock'
    BUNDLES = f'{sandbox.TARGET}/pr-bundles{sandbox.LANE}'
    LOGS = f'{sandbox.TARGET}/pr-logs{sandbox.LANE}'


def apart(n):
    """Give the merge step of item `n` a tree, input, lock and logs of its own, so it runs beside a
    check of the same lane and never replaces a tree the lane keeps."""
    global TREE, INPUT, LANE_LOCK, LOGS  # noqa: PLW0603
    TREE, INPUT, LOGS = (f'{x}-merge-{n}' for x in (TREE, INPUT, LOGS))
    LANE_LOCK = LANE_LOCK.removesuffix('.lock') + f'-merge-{n}.lock'


def newest_main():
    """The newest upstream main the fork's copy here has fetched, as a commit, or '' without one."""
    fork = os.path.expanduser(conf.PR['fork'])
    got = subprocess.run(['git', '-C', fork, 'rev-parse', '--verify', '-q', 'refs/remotes/upstream/main^{commit}'],
                         capture_output=True, text=True, check=False)
    return got.stdout.strip()


# A check's own unit holds its lane's lock (the runner's sandbox.unit `lock`, LANE_LOCK) from
# before it touches the lane's input or tree until its bundle is written, so a second check in
# the same lane can never replace the first one's. The second refuses at once, naming the holder,
# rather than wait an hour unseen; BUSY is its exit status. The item reaches the VM in an inbox
# of the run's own, which the unit moves into INPUT once it holds the lock. The unit writes to a
# log its client follows, so a cut ssh session leaves it running, still holding the lock. The unit
# runs as cinch and creates the lock itself. A pr-input-LANE.lock beside INPUT is no lock of
# pr.py's (it may be root's and closed to cinch); the runner's sweep removes it.
BUSY = 75


def with_cache(template, sandbox_, stage3_):
    """`template` with the runner's cache take and sweep in place of @TAKE@ and @SWEEP@."""
    sweep = sandbox_.CACHE_SWEEP.replace('{GC}', '(cd {TREE} && tooling/bootstrap.sh cache gc --max-gb $cap | tail -n 1)')
    return template.replace('@TAKE@', sandbox_.CACHE_TAKE).replace('@SWEEP@', sweep)


def sent(inbox):
    """Shell text that writes the item, a tar on stdin, into `inbox`, or removes it and stops."""
    q = shlex.quote(inbox)
    return (f'install -d -o cinch -g cinch {q} && sudo -u cinch tar -xz --no-same-owner -C {q} '
            f'|| {{ rm -rf {q}; echo "could not send the item"; exit 1; }}')


def takes_slot(phase, n):
    """Whether a phase waits for a build slot. A code item's test phase runs the whole corpus on both
    compilers, as much work as a build; the merge onto main and a documentation item (dNN) are short."""
    return phase != 'merge' and not (phase == 'test' and n.startswith('d'))


def open_requests(n):
    """How item `n` stands against upstream's open pull requests, printed from here before the gate.
    It decides nothing: which of the two lands first is upstream's choice."""
    if n.startswith('d'):
        return   # upstream_conflicts.py reads compiler patches only
    subprocess.run([sys.executable, str(REPO / 'upstream_conflicts.py'), '--repo', os.path.expanduser(conf.PR['fork']),
                    '--fetch', '--ours', n], check=False)
    print(flush=True)


def check_line(unit, inbox, holder, script, reads=(), slot=None):
    """The line a check runs as root on the VM: the item into `inbox`, then the lane's own unit
    (`unit`, the runner's sandbox.unit), which takes the lane's lock exclusive and only then
    replaces INPUT with the inbox. `reads` are lock files the unit holds shared to its end (the base
    asset it seeds from); `slot` False runs it without a build slot (takes_slot)."""
    take = f'rm -rf {INPUT} && mv {shlex.quote(inbox)} {INPUT}\n'
    lane = (LANE_LOCK, 'x', holder)
    lock = [lane, *((path, 's', holder) for path in reads)] if reads else lane
    kw = {} if slot is None else {'slot': slot}
    return sent(inbox) + '\n' + unit(sandbox.BUILD, take + script, owned=True, lock=lock, **kw)


def resolve(stage3, stack, rev):
    """`rev` of the VM's watch clone as a full commit hash, or exit naming the VM."""
    got = hosts.ssh(stack, f'sudo -u cinch git -c safe.directory=* -C {stage3.WATCH} rev-parse --verify -q '
                           + shlex.quote(f'{rev}^{{commit}}'), capture_output=True, text=True)
    full = got.stdout.strip()
    if got.returncode or not re.fullmatch(r'[0-9a-f]{40}', full):
        sys.exit(f'{stack}: the watch clone has no commit {rev}; run the runner\'s upstream.py --watch --stack {stack}')
    return full


def base_compiler(stage3, stack, base, given=None):
    """The tree on the machine whose Stage 3 is plain upstream at `base`, or None to seed as before:
    `given` (--compiler, $CINCH_SERIES_COMPILER), which must be an absolute path to a tree standing at
    exactly `base` and holding a Stage 3, else the runner's stage3.base_compiler(stack, base) where
    it has one."""
    if not given:
        choose = getattr(stage3, 'base_compiler', None)
        return choose(stack, base) if choose else None
    if not re.fullmatch(r'/[\w./@+-]+', given):
        sys.exit(f'--compiler {given}: an absolute path of plain characters')
    tree = given.rstrip('/')
    got = hosts.ssh(stack, f'sudo -u cinch test -x {tree}/build/bootstrap/stage3/cinch && '
                           f'sudo -u cinch git -c safe.directory=* -C {tree} rev-parse HEAD', capture_output=True, text=True)
    if got.returncode:
        sys.exit(f'--compiler {tree}: no Cinch tree with a built Stage 3 on {stack}')
    if got.stdout.strip() != base:
        sys.exit(f'--compiler {tree} stands at {got.stdout.strip()}, not at the base {base}: base results come from it, '
                 'so it must be plain upstream at the item\'s own base')
    return tree


NOT_THE_BASES = """no plain compiler of the base {base} on {stack}, and the pin's is of {pin}.
What fails on the base is judged with the base's own compiler: another commit's lacks what the base's
tests came with, so its failures would excuse the item's. Have the runner make the base's plain
Stage 3, or name a tree of it with --compiler."""


def seed_tree(stage3, stack, base, given, pin, docs=False):
    """(the base's own compiler tree or None, the SEED): the base's own, else the pin's where the pin
    is the base, or for a documentation item, which runs no compiler. Anything else ends the check."""
    own = base_compiler(stage3, stack, base, given)
    if own:
        return own, f'{own}/build/bootstrap/stage3/cinch'
    if not base.startswith(pin) and not docs:
        sys.exit(NOT_THE_BASES.format(base=base, stack=stack, pin=pin))
    return None, seed(stage3, stack, pin)


def seed(stage3, stack, rev):
    """The SEED compiler for a check: the plain Stage 3 tree stage3.py chooses for this lane at
    `rev` (the lane's own, or the main lane's read only), or the lane's own tree with a runner
    whose stage3.py has no choice to make."""
    choose = getattr(stage3, 'plain_tree', None)
    tree = choose(stack, rev) if choose else stage3.TREE
    return f'{tree}/build/bootstrap/stage3/cinch'


# Near variants of an upstream test that failed once with "Text file busy" (tests/flaky/text_file_busy.rs,
# which says when and why). It reports and never fails a check: what it measures is upstream's test and
# the machine, not the item. text-file-busy.txt, beside the bundles, keeps a line for each run with every
# variant's count, so a change in the rate shows, and one for each time a merge step failed that way.
FLAKY_REPORT = """flaky_report() {{
  local seen=$(dirname {BUNDLES})/text-file-busy.txt d n
  d=$(mktemp -d) || return 0
  if rustc --edition 2021 -O -o $d/t {INPUT}/text_file_busy.rs > $d/log 2>&1 && TMPDIR=$d timeout 120 $d/t > $d/log 2>&1
  then cat $d/log; else echo "text-file-busy: a variant that must hold failed, or did not run (this fails no check):"; tail -n 15 $d/log; fi
  echo "run $(date '+%Y-%m-%d %H:%M') $N$(sed -n 's/^text-file-busy \\([a-z-]*\\): \\([0-9]*\\) of \\([0-9]*\\) .*/ \\1 \\2\\/\\3/p' $d/log | tr -d '\\n')" >> $seen || true
  rm -rf $d
}}
"""


# The suites an item adds or changes, on the seed and on Stage 3, judged against plain upstream:
# a suite file may already fail tests on the base revision, and an item that touches it reruns the
# whole file. A suite passes when the item fails no test the base passes; a test the base lacks
# (one the item adds, or every test of a suite it adds) must pass, and a suite that does not run
# fails. Base results are kept per base revision in {WORK}/pr-base-suites/BASE-own/KIND-SUITE.fails
# (KIND seed, or stage3@COMMIT for the compiler that made it; a cache: the failing test names, one per line, written whole by rename),
# built only when the item's run has a failure, from a worktree of the base beside the check's
# tree with a target directory of its own, TREE-base-target. cargo takes two checkouts in one
# target directory for one package and serves either's build to both, so a base run sharing the
# item's would test the item. On the seed by cargo test, on Stage 3 by the base's own
# run-stage-targets.sh with the plain Stage 3 SEED as its compiler. Base revisions untouched for
# 14 days are removed. The tests failing on both are reported by name. Each suite's whole output
# is kept in {LOGS}/suite-KIND-SUITE.log, the Stage 3 one copied out of the build tree the check
# removes, so a failing test's own lines can be read after the check ends; a check replaces the
# logs of the suites it runs. A corpus case a test lists as failing counts beside the test, by its
# SUITE/CASE.cinch, so a case newly broken shows behind one the base fails.
SUITES_GATE = """BASES={WORK}/pr-base-suites
# rec KIND: the kind as a base record's name carries it. A Stage 3 record names the commit of the
# compiler that made it: another commit's compiler lacks what the base's own tests came with, so its
# failures are not the base's.
rec() {{
  if [ "$1" = stage3 ]; then echo "stage3@$($G rev-parse "$PIN^{{commit}}" | cut -c1-9)"; else echo $1; fi
}}
# Every grep of a log takes it as text (-a): a test may print any byte, and grep names nothing in a
# file it takes for binary.
failed_cases() {{
  grep -aoE '^[^/ :]+/[^ :]+[.]cinch: ' "$1" | sed 's/: $//' | LC_ALL=C sort -u
}}
# marked KIND REV: the corpus cases that REV of the item's clone marks `-- expect-broken: KIND`, known bugs
# whose failure upstream's corpus test does not report.
marked() {{
  $G grep -hlE "^[[:space:]]*--[[:space:]]*expect-broken:[[:space:]]*$1[[:space:]]*\\$" $2 -- 'seed/tests/cinch/*/*.cinch' \
    | sed 's|.*seed/tests/cinch/||' | LC_ALL=C sort -u
}}
# repaired LOG: the marked cases that passed, which the corpus test lists under a line of its own.
repaired() {{
  awk '/^These cases pass now, so you can remove/ {{ p = 1; next }}
    p && !/^[^\\/ :]+\\/[^ :]+[.]cinch$/ {{ p = 0 }} p' "$1" | LC_ALL=C sort -u
}}
# corpus_failing KIND LOG REV: every case that failed in LOG, a run of REV: those named, and the marked
# ones not listed as passing.
corpus_failing() {{
  {{ failed_cases $2; LC_ALL=C comm -23 <(marked $1 $3) <(repaired $2); }} | LC_ALL=C sort -u
}}
# one_case TREE: sets CASE_ENV and CASE_TEST, by which TREE's corpus test runs a single case.
one_case() {{
  if grep -q '"CINCH_CORPUS_CASE"' $1/seed/tests/cinch_corpus.rs; then CASE_ENV=CINCH_CORPUS_CASE CASE_TEST=one_corpus_case
  else CASE_ENV=CORPUS_CASE CASE_TEST=corpus_cases_hold_under_the_selected_frontend; fi
}}
# case_ran LOG: whether the run of a single case ran a test, since a filter that names none succeeds.
case_ran() {{
  [ -f $1 ] && grep -aqE '^test result: .* ([1-9][0-9]* passed|[1-9][0-9]* failed)' $1
}}
failed_tests() {{
  {{ grep -aE '^test .+ \\.\\.\\. FAILED$' "$1" | sed -E 's/^test (.+) \\.\\.\\. FAILED$/\\1/' || true
    failed_cases "$1"; }} | LC_ALL=C sort -u
}}
# unnamed LOG: says so, and holds, when the run counts more failures than it names: tests, or the
# corpus test's cases, or that test fails counting none.
unnamed() {{
  local said counted
  counted=$(sed -nE 's/^test result: FAILED[.] .* ([0-9]+) failed.*/\\1/p' $1 | awk '{{ n += $1 }} END {{ print n + 0 }}')
  if [ "$(grep -acE '^test .+ \\.\\.\\. FAILED$' $1)" -lt $counted ]; then
    tail -n 40 $1; echo "the run counts $counted failing tests and does not name them all"; return 0
  fi
  said=$(sed -nE 's/^([0-9]+) of [0-9]+ corpus cases failed.*/\\1/p' $1 | head -n 1)
  if [ "$(failed_cases $1 | wc -l)" -lt "${{said:-0}}" ] \\
    || {{ [ -z "$said" ] && grep -aqE '^( +|test )corpus_cases_hold_under_the_selected_frontend( [.]{{3}} FAILED)?$' $1; }}; then
    tail -n 40 $1; echo "the corpus failed otherwise than by the cases it lists"
  else return 1; fi
}}
ran() {{
  [ -f "$1" ] && grep -aq '^test result: ' "$1"
}}
# once FILE: holds when a base result FILE is there, else takes its lock, waiting for another check
# that is making it, and looks again; the caller then makes it, in a subshell whose end frees the lock.
once() {{
  local lock
  [ -f $1 ] && return 0
  mkdir -p $(dirname $1)
  exec {{lock}}>>$1.lock
  flock -n $lock || {{ echo "waiting for another check making $1" >&2; flock $lock; }}
  [ -f $1 ]
}}
# own FILE: a new file beside FILE, N, of this check's alone, since every unit's shell may have one
# process id; the base's run is logged to N.log and the record written to N.
own() {{
  local n
  n=$(mktemp $1.XXXXXX) && chmod 644 $n && echo $n
}}
# keep N FILE: the record N becomes FILE and its log goes. A run that counts failures it does not name
# makes no record, and its log is left.
keep() {{
  if [ -f $1.log ] && unnamed $1.log; then
    echo "so no record is made of the base: $1.log"; rm -f $1; return 1
  fi
  mv $1 $2 && rm -f $1.log
}}
# base_tree: the base's worktree, holding a copy of the pinned library its compiler was built with.
# Upstream keeps that library under a key of all its inputs and uses one only when its files match
# their recorded hashes, so a copy that does not fit is passed over and built as before.
base_tree() {{
  local d to
  [ -d {TREE}-base ] && return 0
  $G worktree add -q --detach {TREE}-base $BASE || return 1
  for d in $(dirname $(dirname {SEED}))/library-provider/*; do
    [ -f $d/provider.json ] || continue
    to={TREE}-base/build/bootstrap/library-provider/$(basename $d)
    mkdir -p $to && cp -r $d/. $to/ && rm -f $to/.build.lock || rm -rf $to
  done
}}
base_run_seed() {{
  CARGO_TARGET_DIR={TREE}-base-target cargo test --offline --manifest-path {TREE}-base/seed/Cargo.toml --test $1 > $2 2>&1 || true
}}
base_run_stage3() {{
  out={TREE}-base/build/stage-targets
  rm -rf $out
  (cd {TREE}-base && tooling/run-stage-targets.sh --allow-dirty --stage 3 --out $out --jobs 3 --compiler {SEED} --cargo-target {TREE}-base-target $1) > $2.runner 2>&1 || true
  if [ -f $out/$1.log ]; then cp $out/$1.log $2; else cp $2.runner $2; fi
  rm -f $2.runner
}}
base_failed() (
  f=$BASES/$BASE-own/$(rec $1)-$2.fails
  once $f && return 0
  find $BASES -mindepth 1 -maxdepth 1 -mtime +14 -exec rm -rf {{}} + 2>/dev/null || true
  if ! $G cat-file -e "$BASE:seed/tests/$2.rs" 2>/dev/null; then
    n=$(own $f) && keep $n $f; return
  fi
  base_tree
  n=$(own $f)
  base_run_$1 $2 $n.log
  if ! ran $n.log; then
    echo "suite $2 did not run on the base ($1); last lines:"; tail -n 20 $n.log; rm -f $n $n.log; return 1
  fi
  failed_tests $n.log > $n && keep $n $f
)
judge() {{
  if ! ran $3; then
    [ -f $3 ] && tail -n 40 $3; echo "suite $2 did not run ($1)"; return 1
  fi
  if unnamed $3; then return 1; fi
  failed_tests $3 > $3.failed
  if [ -s $3.failed ]; then
    base_failed $1 $2 || return 1
    both=$(LC_ALL=C comm -12 $3.failed $BASES/$BASE-own/$(rec $1)-$2.fails | tr '\\n' ' ')
    new=$(LC_ALL=C comm -23 $3.failed $BASES/$BASE-own/$(rec $1)-$2.fails | tr '\\n' ' ')
    [ -z "$both" ] || echo "suite $2 ($1): failing on the base too: $both"
    if [ -n "$new" ]; then echo "suite $2 ($1): failing with the item, not on the base: $new"; return 1; fi
  fi
  echo "suite $2 ($1): $(grep -ac '^test .* \\.\\.\\. ok$' $3) passed"
}}
# The whole corpus is judged as a suite is, by case: cinch_corpus' full run fails once, listing
# each failing case as `suite/case.cinch: outcome`, and the cases failing with the item that
# plain upstream passes fail the gate. The base's failing cases are kept in
# BASES/BASE-own/KIND-corpus.failed, so the base's full runs are paid once per base revision. A
# run that fails without naming as many cases as it counts, or by another test, fails the gate. A
# case marked `-- expect-broken:` counts as failing unless the run lists it as passing, on either
# side, so an item can neither break one unseen nor hide a failure behind a new mark: only a case
# the item itself adds may come marked. A base's mark the item removes must come with a pass.
# one_corpus_case does not count, since the Stage 3 runner runs it (--include-ignored) without the
# case it needs.
base_corpus_failed() (
  f=$BASES/$BASE-own/$(rec $1)-corpus.failed
  once $f && return 0
  find $BASES -mindepth 1 -maxdepth 1 -mtime +14 -exec rm -rf {{}} + 2>/dev/null || true
  base_tree
  n=$(own $f)
  base_run_$1 cinch_corpus $n.log
  if ! ran $n.log; then
    echo "the corpus did not run on the base ($1); last lines:"; tail -n 20 $n.log; rm -f $n $n.log; return 1
  fi
  corpus_failing $1 $n.log $BASE > $n && keep $n $f
)
judge_corpus() {{
  local c other both all new="" own="" lost pass
  if ! ran $2; then
    [ -f $2 ] && tail -n 40 $2; echo "the corpus did not run ($1)"; return 1
  fi
  corpus_failing $1 $2 HEAD > $2.failed
  if unnamed $2; then return 1; fi
  other=$(failed_tests $2 | LC_ALL=C comm -23 - $2.failed | grep -vxE 'corpus_cases_hold_under_the_selected_frontend|one_corpus_case' | tr '\\n' ' ' || true)
  [ -z "$other" ] || {{ tail -n 40 $2; echo "corpus ($1): failing outside the corpus: $other"; return 1; }}
  if [ -s $2.failed ]; then
    base_corpus_failed $1 || return 1
    both=$(LC_ALL=C comm -12 $2.failed $BASES/$BASE-own/$(rec $1)-corpus.failed | wc -l)
    all=$(LC_ALL=C comm -23 $2.failed $BASES/$BASE-own/$(rec $1)-corpus.failed)
    for c in $all; do
      if ! failed_cases $2 | grep -qxF "$c" && ! $G cat-file -e $BASE:seed/tests/cinch/$c 2>/dev/null; then own="$own$c "
      else new="$new$c "; fi
    done
    [ -z "$own" ] || echo "corpus ($1): the item's own cases, marked broken: $own"
    lost=$(LC_ALL=C comm -12 <(failed_cases $2) <(marked $1 $BASE) | tr '\n' ' ')
    if [ -n "$lost" ]; then echo "corpus ($1): still failing, though the item removes the mark: $lost"; return 1; fi
    [ "$both" = 0 ] || echo "corpus ($1): $both cases failing on the base too ($BASES/$BASE-own/$(rec $1)-corpus.failed)"
    if [ -n "$new" ]; then echo "corpus ($1): failing with the item, not on the base: $new"; return 1; fi
  fi
  pass=$(repaired $2 | tr '\n' ' ')
  [ -z "$pass" ] || echo "corpus ($1): marked broken, and passing with the item: $pass"
  echo "corpus ($1): $(grep -aoE '[0-9]+ of [0-9]+ corpus cases failed' $2 | head -n 1 || true)$([ -n "$(failed_cases $2)" ] || echo 'every case held')$(marked $1 HEAD | grep -c . | sed -n '/^0/!s/.*/, & known bugs marked/p')"
}}
suites() {{
  for t in $SUITES; do
    rm -f {LOGS}/suite-seed-$t.log*
    cargo test --offline --manifest-path seed/Cargo.toml --test $t > {LOGS}/suite-seed-$t.log 2>&1 || true
    judge seed $t {LOGS}/suite-seed-$t.log || return 1
  done
}}
suites3() {{
  rm -rf $STO
  tooling/run-stage-targets.sh --stage 3 --out $STO --jobs 3 ${{LIBART:+--library-artifact $LIBART}} $SUITES || true
  for t in $SUITES; do
    rm -f {LOGS}/suite-stage3-$t.log*
    [ ! -f $STO/$t.log ] || cp $STO/$t.log {LOGS}/suite-stage3-$t.log
    judge stage3 $t {LOGS}/suite-stage3-$t.log || return 1
  done
}}
"""
# Every test an item adds must fail on plain upstream on at least one compiler, or it proves
# nothing about the item; the check prints, for each, where it fails. The new tests are the
# corpus cases it adds ($CASES) and the #[test] fns its diff of a seed/tests/*.rs adds (NEW_RUST,
# read from the `+fn` lines under a `#[test]`). The base worktree gets the item's tests and only
# them, every file it adds or changes under seed/tests/, and runs them as the suites gate runs a
# base: a case through cinch_corpus on the seed and through the base's run-stage-targets.sh with
# the plain Stage 3 SEED; a suite by base_run_seed and base_run_stage3. A suite that does not
# compile on the base fails there, all its new tests with it; one that does not run otherwise
# fails the gate. A test that passes on the base by design says why, and is then let through
# with the reason printed: `-- passes on base: REASON` in a case, `// passes on base: REASON` on
# a comment line above its fn or its #[test] (a refusal that holds today, new library surface
# the base already covers). Results are kept beside the suites gate's, per base revision, in
# BASES/BASE/new-KIND-HASH (a cache: `fail` or `pass` for a case keyed by its file's hash; the
# failing test names, or `unbuilt`, for a suite keyed by the hash of the item's whole seed/tests
# diff), so a rerun of the same tests on the same base costs nothing.
# A crate's own tests are new tests too: a tests/*.rs the item adds or changes in any crate but
# the seed's (CRATES from crate_tests, CRATE:TEST, CRATE the directory holding its Cargo.toml,
# seed/runtime the usual one). cargo builds such a crate once, and both compilers link the same
# build of it, so each runs on the seed side only: `cargo test --release` through the crate's
# own manifest (the runtime is a standalone package), on the base with the item's tests copied in
# and with the item, where its tests must pass. Its base results are cached as a suite's, keyed by
# the hash of the item's diff of that crate's tests/.
NEW_TESTS_GATE = """crate_tests() {{
  local f crate
  for f in $($G diff --name-only $BASE -- '*/tests/*.rs'); do
    case $f in seed/tests/*) continue;; esac
    crate=${{f%/tests/*}}
    [ "$crate/tests/$(basename $f)" = "$f" ] && [ -f $crate/Cargo.toml ] && [ -f $f ] || continue
    echo "$crate:$(basename $f .rs)"
  done
}}
new_rust() {{
  $G diff -U3 $BASE -- $1 | awk '
    /^(\\+\\+\\+|---|@@)/ {{ t = 0; r = ""; next }}
    {{ add = substr($0, 1, 1) == "+"; s = substr($0, 2) }}
    s ~ /^[ \\t]*\\/\\/[ \\t]*passes on base:/ {{ r = s; sub(/^[ \\t]*\\/\\/[ \\t]*passes on base:[ \\t]*/, "", r); next }}
    s ~ /^[ \\t]*#\\[test\\]/ {{ t = 1; next }}
    s ~ /^[ \\t]*(#\\[|\\/\\/)/ {{ next }}
    s ~ /^[ \\t]*(pub[ \\t]+)?(async[ \\t]+)?fn[ \\t]+[A-Za-z_]/ {{
      if (t && add) {{ n = s; sub(/^[ \\t]*(pub[ \\t]+)?(async[ \\t]+)?fn[ \\t]+/, "", n); sub(/[^A-Za-z0-9_].*/, "", n); print n "\\t" r }}
      t = 0; r = ""; next }}
    {{ t = 0; r = "" }}'
}}
base_with_tests() {{
  local f
  base_tree
  $G -C {TREE}-base reset -q --hard && $G -C {TREE}-base clean -fdq -- seed/tests $CRATE_DIRS
  for f in $($G diff --name-only --diff-filter=AM $BASE -- seed/tests $CRATE_DIRS); do
    mkdir -p {TREE}-base/$(dirname $f) && cp $f {TREE}-base/$f
  done
}}
case_on_base() (
  local f out v n CASE_ENV CASE_TEST
  f=$BASES/$BASE-own/new-$(rec $1)-$(sha256sum $2 | cut -c1-16)
  if ! once $f; then
    n=$(own $f) out={TREE}-base/build/stage-targets
    one_case {TREE}-base
    if [ "$1" = seed ]; then
      env CARGO_TARGET_DIR={TREE}-base-target $CASE_ENV={TREE}-base/$2 cargo test --offline \\
        --manifest-path {TREE}-base/seed/Cargo.toml --test cinch_corpus -- --exact $CASE_TEST --include-ignored \\
        --nocapture --test-threads=1 > $n.log 2>&1 && v=pass || v=fail
    else
      rm -rf $out
      (cd {TREE}-base && env $CASE_ENV={TREE}-base/$2 tooling/run-stage-targets.sh --allow-dirty --stage 3 \\
        --out $out --jobs 3 --compiler {SEED} --cargo-target {TREE}-base-target --filter $CASE_TEST cinch_corpus) \\
        > $n.log 2>&1 && v=pass || v=fail
      [ -f $out/cinch_corpus.log ] && cat $out/cinch_corpus.log >> $n.log
    fi
    if ! case_ran $n.log && ! grep -aq 'could not compile' $n.log; then
      echo "case $2 did not run on the base ($1); last lines:"; tail -n 20 $n.log; rm -f $n $n.log; return 1
    fi
    echo $v > $n && mv $n $f && rm -f $n.log
  fi
  cat $f
)
suite_on_base() (
  local f n
  f=$BASES/$BASE-own/new-$(rec $1)-$2-$($G diff $BASE -- seed/tests | sha256sum | cut -c1-16)
  if ! once $f; then
    n=$(own $f)
    base_run_$1 $2 $n.log
    if ran $n.log; then failed_tests $n.log > $n
    elif grep -aq 'could not compile' $n.log; then echo unbuilt > $n
    else echo "suite $2 did not run on the base ($1); last lines:"; tail -n 20 $n.log; rm -f $n $n.log; return 1; fi
    keep $n $f || return 1
  fi
)
crate_on_base() (
  local f n
  f=$BASES/$BASE-own/new-crate-$(echo $1 | tr / _)-$2-$($G diff $BASE -- $1/tests | sha256sum | cut -c1-16)
  if ! once $f; then
    n=$(own $f)
    CARGO_TARGET_DIR={TREE}-base-target/crates cargo test --offline --release \
      --manifest-path {TREE}-base/$1/Cargo.toml --test $2 > $n.log 2>&1 || true
    if ran $n.log; then failed_tests $n.log > $n
    elif grep -aq 'could not compile' $n.log; then echo unbuilt > $n
    else echo "crate test $1/tests/$2.rs did not run on the base; last lines:"; tail -n 20 $n.log; rm -f $n $n.log; return 1; fi
    keep $n $f >&2 || return 1
  fi
  cat $f
)
crate_with_item() {{
  local log={LOGS}/crate-$(echo $1 | tr / _)-$2.log
  CARGO_TARGET_DIR={TREE}/seed/target/crates cargo test --offline --release --manifest-path $1/Cargo.toml \
    --test $2 > $log 2>&1 || true
  if ! ran $log; then tail -n 20 $log; echo "crate test $1/tests/$2.rs did not run with the item"; return 1; fi
  if unnamed $log; then echo "crate test $1/tests/$2.rs, with the item"; return 1; fi
  if [ -n "$(failed_tests $log)" ]; then
    echo "crate test $1/tests/$2.rs: failing with the item: $(failed_tests $log | tr '\n' ' ')"; return 1
  fi
}}
# verdict NAME SEED STAGE3 REASON: SEED and STAGE3 are fail or pass on the base, STAGE3 `-` for
# a crate cargo builds once for both compilers.
verdict() {{
  local where="" both="on both compilers"
  [ "$3" = - ] && both="on the seed, the one build of this crate both compilers link"
  [ "$2" = fail ] && where="seed"
  [ "$3" = fail ] && where="${{where:+$where and }}stage3"
  if [ -n "$where" ]; then echo "new test $1: fails on the base on $where"; return 0; fi
  if [ -n "$4" ]; then echo "new test $1: passes on the base ${{both% compilers}}, as it says: $4"; return 0; fi
  echo "new test $1: passes on the base $both, so it does not test the item"; return 1
}}
new_tests() {{
  local bad=0 c on_seed on_stage3 suite names key name reason k r v_seed v_stage3 ct crate tname failed
  CRATE_DIRS=$(for ct in $CRATES; do echo ${{ct%%:*}}/tests; done | sort -u)
  base_with_tests
  for c in $CASES; do
    on_seed=$(case_on_base seed $c) || return 1
    on_stage3=$(case_on_base stage3 $c) || return 1
    verdict $c $on_seed $on_stage3 "$(grep -m1 '^-- passes on base:' $c | sed 's/^-- passes on base:[ ]*//')" || bad=1
  done
  for suite in $SUITES; do
    names=$(new_rust seed/tests/$suite.rs)
    [ -n "$names" ] || continue
    suite_on_base seed $suite || return 1
    suite_on_base stage3 $suite || return 1
    key=$($G diff $BASE -- seed/tests | sha256sum | cut -c1-16)
    while IFS="$(printf '\\t')" read -r name reason; do
      for k in seed stage3; do
        r=$BASES/$BASE-own/new-$(rec $k)-$suite-$key
        if grep -qx unbuilt $r || grep -qE "(^|::)$name\\$" $r; then eval v_$k=fail; else eval v_$k=pass; fi
      done
      verdict $suite::$name $v_seed $v_stage3 "$reason" || bad=1
    done <<EOF_NAMES
$names
EOF_NAMES
  done
  for ct in $CRATES; do
    crate=${{ct%%:*}} tname=${{ct#*:}}
    names=$(new_rust $crate/tests/$tname.rs)
    [ -n "$names" ] || continue
    crate_with_item $crate $tname || bad=1
    failed=$(crate_on_base $crate $tname) || return 1
    while IFS="$(printf '\t')" read -r name reason; do
      if [ "$failed" = unbuilt ] || printf '%s\n' "$failed" | grep -qE "(^|::)$name\\$"; then v_seed=fail; else v_seed=pass; fi
      verdict $crate/$tname::$name $v_seed - "$reason" || bad=1
    done <<EOF_NAMES
$names
EOF_NAMES
  done
  $G -C {TREE}-base reset -q --hard && $G -C {TREE}-base clean -fdq -- seed/tests $CRATE_DIRS
  return $bad
}}
"""
# What upstream's builds test is GitHub's merge of the branch with the main of that moment, not the
# item on its base, and their quick steps come first: the same merge, in a tree of its own, through
# their own ci/run.sh, then the tests of the tool crates that need no built compiler (the other half
# of their `native` step). A conflict fails it; so does a step upstream main fails by itself, which
# is then named as such.
#
# Two of its lines are what upstream's integration train and a reader before posting ask. The train
# leaves out a branch that changes a main-only file, by the list its own script on main holds, so that
# fails here. And the item's last whole check on this VM, from its bundle, is set against main as it is
# now: how far main has moved since, and which files both sides changed. That only informs.
MERGE_GATE = """main_only() {{ # the main-only file item $2 changes since main $1, by the train's own list
  local list f changed
  list=$($G show $1:tooling/integration-train.sh | sed -n '/^MAIN_ONLY_FILES=(/,/^)/p' | sed -n 's/^ *"\\(.*\\)" *$/\\1/p')
  [ -n "$list" ] || {{ echo "no MAIN_ONLY_FILES in main's tooling/integration-train.sh: look at how the train refuses them now"; return 0; }}
  changed=$($G diff --name-only $1...$2)
  for f in $list; do ! printf '%s\\n' "$changed" | grep -Fxq "$f" || {{ echo "MAIN-ONLY $f: the integration train leaves out a branch that changes it"; return 0; }}; done
  return 1
}}
last_check() {{ # what item $2's last whole check stood on, against main $1
  local b was tip n both
  b=$(ls -t $(dirname {BUNDLES})/pr-bundles*/$N.bundle 2>/dev/null | head -n 1)
  [ -n "$b" ] || {{ echo "last whole check: none on this VM"; return; }}
  was=$(LC_ALL=C sed -n '/^$/q; s/^-\\([0-9a-f]\\{{40\\}}\\).*/\\1/p' "$b" | head -n 1)
  tip=$(LC_ALL=C sed -n '/^$/q; s/^\\([0-9a-f]\\{{40\\}}\\) .*/\\1/p' "$b" | head -n 1)
  $G fetch -q "$b" "pr/$N" 2>/dev/null || {{ echo "last whole check: $b, which could not be read here"; return; }}
  n=$($G rev-list --count $was..$1)
  echo "last whole check on this VM: $(date -r "$b" '+%Y-%m-%d %H:%M'), commit $($G rev-parse --short $tip) on main $($G rev-parse --short $was)"
  if [ "$($G diff $was $tip | $G patch-id --stable | cut -d' ' -f1)" = "$($G diff $1...$2 | $G patch-id --stable | cut -d' ' -f1)" ]
  then echo "  the same change as this one"; else echo "  STALE: a different change from this one"; fi
  [ "$n" != 0 ] || {{ echo "  main has not moved since"; return; }}
  both=$(comm -12 <($G diff --name-only $was $1 | sort) <($G diff --name-only $1...$2 | sort))
  echo "  main has moved $n commits since; files both changed: $([ -n "$both" ] && echo $both || echo none)"
}}
carry() {{ # our own repair of a test that races (main/0091, held), so that the race fails no item; upstream's train runs without it
  if $G apply --index {INPUT}/0091.patch 2>/dev/null && $G commit -q -m "ours: 0091"; then echo "with our 0091 in the test tree"
  else $G reset -q --hard; echo "without our 0091: it no longer applies, or is here already"; fi
}}
merged() (
  rm -rf {TREE}-merge
  $G clone -q --shared --no-checkout {WATCH} {TREE}-merge && cd {TREE}-merge || exit 1
  main=$($G -C {WATCH} rev-parse --verify "$BASE_MAIN^{{commit}}") || exit 1
  if [ -n "$NEWEST" ]; then
    $G cat-file -e "$NEWEST^{{commit}}" 2>/dev/null || {{ echo "this VM lacks upstream main $NEWEST, which the workstation has: run the runner's upstream.py --watch"; exit 1; }}
    ! $G merge-base --is-ancestor $main $NEWEST || main=$NEWEST
  fi
  echo "merged with upstream main $($G log -1 --date=iso --format='%h of %cd' $main)"
  $G checkout -q --detach $main && $G fetch -q {TREE} pr/$N || exit 1
  item=$($G rev-parse FETCH_HEAD)
  last_check $main $item
  ! main_only $main $item || exit 1
  $G merge -q --no-ff -m "merge pr/$N" $item || {{ echo "CONFLICT with upstream main in:"; $G diff --name-only --diff-filter=U; exit 1; }}
  carry
  export CARGO_NET_OFFLINE=true CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0
  rm -f {LOGS}/merge-*.log
  one() {{ # one: step $1, passing or naming what failed, and whether main alone fails it too
    local s=$(date +%s)
    if merge_step $1 > {LOGS}/merge-$1.log 2>&1; then echo "ok $1 ($(( $(date +%s) - s )) s)"; return 0; fi
    echo "FAILED $1 ($(( $(date +%s) - s )) s), {LOGS}/merge-$1.log:"; tail -n 15 {LOGS}/merge-$1.log
    ! grep -aq "Text file busy" {LOGS}/merge-$1.log || {{ # the log is kept, since a rerun writes over it
      echo "recurred $(date '+%Y-%m-%d %H:%M') $N $1" >> $(dirname {BUNDLES})/text-file-busy.txt
      cp {LOGS}/merge-$1.log $(dirname {BUNDLES})/text-file-busy-$(date +%Y%m%d-%H%M%S).log; }}
    return 1
  }}
  merge_step() {{
    case $1 in
      layout|diagnostics) bash ci/run.sh $1 ;;
      cinch-tooling) cargo test --offline --manifest-path tools/$1/Cargo.toml -j 2 --lib --bins ;;
      *) cargo test --offline --manifest-path tools/$1/Cargo.toml -j 2 ;;
    esac
  }}
  all() {{ local bad=0 t; for t in "$@"; do one $t || {{ bad=1; echo $t >> {TREE}-merge/.failed; }}; done; return $bad; }}
  all layout cinch-tooling cinch-gates-bench & p=$!
  all diagnostics cinch-stdlib-bench cinch-malleable cinch-unicode-tools cinch-base32-bench & q=$!
  bad=0; wait $p || bad=1; wait $q || bad=1
  if [ $bad = 1 ]; then
    failed=$(cat .failed); $G checkout -q --detach $main || exit 1; carry
    for t in $failed; do
      if merge_step $t > {LOGS}/merge-$t-main.log 2>&1; then echo "$t passes on upstream main alone"
      else echo "$t FAILS on upstream main alone too, {LOGS}/merge-$t-main.log"; fi
    done
  fi
  exit $bad
)
"""

CHECK = """set -e
G="git -c safe.directory=*"
# The shared build cache's sweep (the runner's sandbox.CACHE_SWEEP), run as the check ends,
# however it ends, before its tree's build outputs go.
sweep_cache() {{
@SWEEP@
}}
# PHASE both checks in one unit; build stops after bootstrap-check with its tree kept (KEEP=1,
# its state in BUILT), and test runs the remaining gates on that tree, in a unit and a build slot of
# its own, and removes it. A check run with --keep starts at KEEP=1.
BUILT={TREE}/.pr-built
trap '[ "$PHASE" = merge ] && rm -rf {TREE} {TREE}-merge {INPUT}; [ "$PHASE" = merge ] || sweep_cache || true; rm -rf {TREE}-merge; [ "$KEEP" = 1 ] || {{ cd /; rm -rf {TREE} {TREE}-base {TREE}-base-target; }}' EXIT
BASE=$($G -C {WATCH} rev-parse --verify "$BASE_REV^{{commit}}")
if [ "$PHASE" = wide ]; then KEEP=1; fi
if [ "$PHASE" = test ] || [ "$PHASE" = wide ]; then
  cd {TREE}
  [ -f $BUILT ] && [ "$(sed -n 1p $BUILT)" = "$BASE" ] \
    || {{ echo "FAIL tree: {TREE} holds no build of $N on $($G log -1 --format=%h $BASE): run --phase build first"; exit 1; }}
  echo "base $($G log -1 --format='%h %cs' $BASE), built tree {TREE}"
else
rm -rf {TREE} {TREE}-base {TREE}-base-target
$G clone -q --shared --no-checkout {WATCH} {TREE}
cd {TREE}
$G checkout -q -b pr/$N $BASE
echo "base $($G log -1 --format='%h %cs' $BASE)"
export GIT_AUTHOR_NAME="$AUTHOR" GIT_AUTHOR_EMAIL="$EMAIL" GIT_COMMITTER_NAME="$AUTHOR" GIT_COMMITTER_EMAIL="$EMAIL"
[ -z "$DATE" ] || export GIT_AUTHOR_DATE="$DATE" GIT_COMMITTER_DATE="$DATE"
if [ -f {INPUT}/branch.bundle ]; then
  $G fetch -q {INPUT}/branch.bundle "+$BRANCH:refs/heads/given"
  [ "$PHASE" != merge ] || BASE=$($G merge-base $BASE given)
  $G merge-base --is-ancestor $BASE given || {{ echo "FAIL base: the branch is not on upstream main $($G log -1 --format=%h $BASE)"; exit 1; }}
  $G reset -q --hard given
  $G log --reverse --format='commit %h %an: %s' $BASE..HEAD
fi
for p in {INPUT}/patches/*.patch; do
  [ -f "$p" ] || continue
  $G apply "$p"
  $G add -A
  $G commit -q -F {INPUT}/messages/$(basename $p .patch).txt
  echo "commit $($G log -1 --format='%h %s')"
done
if [ -d {INPUT}/tests/tree ]; then
  cp -r {INPUT}/tests/tree/. .
  $G add -A
  $G commit -q -F {INPUT}/tests/MESSAGE.txt
  echo "commit $($G log -1 --format='%h %s')"
fi
fi
mkdir -p {LOGS}
# A corpus program that never ends is ended by caselimit.py and counts as a failing case; each
# gate says which it lost that way.
rm -f {LOGS}/hung.log
python3 {INPUT}/caselimit.py {LOGS}/hung.log > /dev/null 2>&1 &
hung() {{ [ ! -s {LOGS}/hung.log ] || {{ cat {LOGS}/hung.log; rm -f {LOGS}/hung.log; }}; }}
carried() {{ [ "$1" != merge ] || sed -n '/^with our 0091/{{s/^/, /p;q}}' {LOGS}/$1.log; }}
gate() {{
  name=$1; shift
  s=$(date +%s)
  # A result says so when what it tested is not the item exactly as it is sent (carry).
  if "$@" > {LOGS}/$name.log 2>&1; then echo "PASS $name ($(( $(date +%s) - s )) s)$(carried $name)"
  else hung; echo "FAIL $name ($(( $(date +%s) - s )) s)$(carried $name); last lines of {LOGS}/$name.log:"; tail -n 25 {LOGS}/$name.log; exit 1; fi
  hung
}}
""" + MERGE_GATE + """if [ "$PHASE" != test ] && [ "$PHASE" != wide ]; then
  gate merge merged
  cat {LOGS}/merge.log
fi
if [ "$PHASE" = merge ]; then exit 0; fi
CASES=$($G diff --name-only --diff-filter=A $BASE -- 'seed/tests/cinch/*.cinch' | xargs -r grep -l '^-- expect:' || true)
SUITES=$($G diff --name-only $BASE -- 'seed/tests/*.rs' | xargs -r -n1 basename | sed 's/[.]rs$//')
export CINCH_SHARED_CACHE={CACHE} CINCH_HEAP_LIMIT=2G CINCH_CARGO_JOBS=$JOBS CARGO_NET_OFFLINE=true
# The seed's test builds carry the whole compiler: without debug info and incremental state
# they take a fraction of the disk.
export CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0
# The shared build cache is a cache: upstream's own gc keeps it under its cap, whole entries,
# least recently used first, active pins kept. The check holds it shared until it ends
# (the runner's sandbox.CACHE_TAKE), so no sweep evicts an entry it may read, and sweeps it as
# it ends when it is over its cap and no other build uses it.
@TAKE@
free=$(df --output=avail -BG {WORK} | tail -1 | tr -dc 0-9)
[ "$PHASE" = test ] || [ "$PHASE" = wide ] || [ "${{free:-0}}" -ge 12 ] || {{ echo "FAIL disk: {WORK} has ${{free:-no}} GB free, a check needs 12"; exit 1; }}
if [ "$DOCS" = 1 ]; then
  gate diff-check $G diff --check $BASE
else
# A change to the standard library or the runtime reaches a Stage 3 only through a base
# artifact built from this tree, which its build and its tests both read, as AGENTS.md has a
# lane do (the pinned library provider is main's). The builder compiles the base with the
# seed, which it builds in release into seed/target, and prints the receipt as its last line.
LIBART=
if [ "$PHASE" = test ] || [ "$PHASE" = wide ]; then
  LIBART=$(sed -n 2p $BUILT)
else
if ! $G diff --quiet $BASE -- packages/stdlib seed/runtime; then
  rm -rf {TREE}/build/pr-base-artifact
  gate base-artifact tooling/build_base_artifact.sh --output {TREE}/build/pr-base-artifact \\
    --cargo-target {TREE}/seed/target
  LIBART=$(tail -n 1 {LOGS}/base-artifact.log)
fi
gate bootstrap-check tooling/bootstrap.sh --seed-stage3 {SEED} ${{LIBART:+--library-artifact $LIBART}} check -j $JOBS
fi
prebuild() {{
  cargo test --no-run --offline --manifest-path seed/Cargo.toml --test cinch_corpus
  for t in $SUITES; do cargo test --no-run --offline --manifest-path seed/Cargo.toml --test $t; done
  [ "$LIB" = 1 ] && cargo test --no-run --offline --release --manifest-path seed/Cargo.toml --lib
  for t in $SEEDTESTS; do cargo test --no-run --offline --release --manifest-path seed/Cargo.toml --test $t; done
  $G diff --quiet $BASE -- tools/cinch-bootstrap || cargo test --no-run --offline --manifest-path tools/cinch-bootstrap/Cargo.toml --lib
  cargo build --release --offline --quiet --manifest-path tools/cinch-bootstrap/Cargo.toml -j $JOBS
}}
if [ "$PHASE" = build ]; then
  # What the test phase runs, compiled now while the build holds its slot: the seed's corpus and
  # suite test binaries, the item's crate tests, and the Stage 3 runner's own binary.
  gate test-binaries prebuild
  printf '%s\\n%s\\n' "$BASE" "$LIBART" > $BUILT
  KEEP=1
  echo "built: {TREE} kept for --phase test"
  exit 0
fi
# The wide gate (wide.py): every seed/tests suite on the seed and on Stage 3, both at once, judged
# against the base's results, kept in {WORK}/pr-base-suites/BASE-own/wide for every item.
wide_side() {{
  python3 {INPUT}/wide.py $1 --base $BASE --results {WORK}/pr-base-suites/$BASE-own/wide --watch {WATCH} \\
    --compiler {SEED} --compiler-commit "$($G rev-parse "$PIN^{{commit}}")" --item {TREE} --library "$LIBART" \\
    --logs {LOGS} --jobs $JOBS $FIRST
}}
wide() {{
  local bad=0 told=0 s p r pids=""
  for s in $SIDES; do wide_side $s 2>&1 & pids="$pids $!"; done
  for p in $pids; do
    r=0; wait $p || r=$?
    case $r in 0) told=1;; {NOTHING}) ;; *) bad=1;; esac
  done
  [ $bad = 0 ] || return 1
  [ $told = 1 ] || return {NOTHING}
}}
if [ "$PHASE" = wide ]; then
  # Unbuffered by a gate, so each failure is seen as it lands.
  r=0; wide || r=$?
  if [ $r = {NOTHING} ]; then echo "NO VERDICT wide: no test in it passes on the base, so none could show a fault"; exit {NOTHING}; fi
  [ $r = 0 ] || {{ echo "FAIL wide"; exit 1; }}
  if [ "$PART" = 1 ]; then echo "PASS wide, in part ($SIDES;$FIRST): the whole wide run is still owed"; else echo "PASS wide"; fi
  exit 0
fi
# Every corpus case, the item's and the rest, on each compiler: an item that changes how every
# program is emitted or linked is held to the whole corpus, judged against the base's failures.
corpus() {{
  rm -f {LOGS}/corpus-seed-all.log*
  cargo test --offline --manifest-path seed/Cargo.toml --test cinch_corpus > {LOGS}/corpus-seed-all.log 2>&1 || true
  judge_corpus seed {LOGS}/corpus-seed-all.log
}}
""" + SUITES_GATE + NEW_TESTS_GATE + FLAKY_REPORT + """CRATES=$(crate_tests)
flaky_report || true
gate corpus-seed corpus
grep -ah "^corpus " {LOGS}/corpus-seed.log || true
[ -z "$SUITES" ] || gate suites-seed suites
[ -z "$SUITES" ] || grep -ah "failing on the base too" {LOGS}/suites-seed.log || true
STO={TREE}/build/stage-targets
corpus3() {{
  rm -rf $STO {LOGS}/corpus-stage3-all.log*
  tooling/run-stage-targets.sh --stage 3 --out $STO --jobs 3 ${{LIBART:+--library-artifact $LIBART}} cinch_corpus || true
  [ ! -f $STO/cinch_corpus.log ] || cp $STO/cinch_corpus.log {LOGS}/corpus-stage3-all.log
  judge_corpus stage3 {LOGS}/corpus-stage3-all.log
}}
gate corpus-stage3 corpus3
grep -ah "^corpus " {LOGS}/corpus-stage3.log || true
# The series' refusal corpus (refuse/): each case this item's build can be held to, through
# the same runner, measuring the item's commit with the one copied case beside it. A case naming
# another item on its `-- needs:` line waits for that item.
refuse3() {{
  local CASE_ENV CASE_TEST
  one_case .
  d=seed/tests/cinch/series_refuse
  for c in $(find {INPUT}/refuse -name '*.cinch' | sort); do
    needs=$(grep -m1 '^-- needs:' $c | sed 's/^-- needs://')
    other=""; for k in $needs; do [ "$k" = "$N" ] || other="$other $k"; done
    [ -z "$other" ] || {{ echo "case $c awaits$other"; continue; }}
    rm -rf $d $STO; mkdir -p $d; cp $c $d/
    env $CASE_ENV={TREE}/$d/$(basename $c) tooling/run-stage-targets.sh --allow-dirty --stage 3 --out $STO --jobs 3 ${{LIBART:+--library-artifact $LIBART}} --filter $CASE_TEST cinch_corpus \
      && case_ran $STO/cinch_corpus.log || {{ tail -n 40 $STO/cinch_corpus.log; rm -rf $d; echo "case $c failed"; return 1; }}
    echo "case $c held"
  done
  rm -rf $d
}}
[ -d {INPUT}/refuse ] && gate refuse-stage3 refuse3
[ -z "$SUITES" ] || gate suites-stage3 suites3
[ -z "$SUITES" ] || grep -ah "failing on the base too" {LOGS}/suites-stage3.log || true
[ -z "$CASES$SUITES$CRATES" ] || gate new-tests-fail-on-base new_tests
[ -z "$CASES$SUITES$CRATES" ] || grep -h "^new test \\|^crate test " {LOGS}/new-tests-fail-on-base.log || true
[ "$LIB" = 1 ] && gate seed-lib cargo test --offline --release --manifest-path seed/Cargo.toml --lib
for t in $SEEDTESTS; do gate seed-test-$t cargo test --offline --release --manifest-path seed/Cargo.toml --test $t --no-fail-fast; done
$G diff --quiet $BASE -- tools/cinch-bootstrap || gate crate-lib cargo test --offline --manifest-path tools/cinch-bootstrap/Cargo.toml --lib
# An item that changes a compiler can break a suite it never touches.
if $G diff --quiet $BASE -- compiler seed/src; then :
elif [ "$WIDE" = 0 ]; then echo "wide run owed: this item changes a compiler, so it needs --wide, alone or combined with others, before it is posted"; fi
[ "$WIDE" = 0 ] || {{ gate wide wide; cat {LOGS}/wide.log; }}
fi
mkdir -p {BUNDLES}
$G bundle create -q {BUNDLES}/$N.bundle $BASE..pr/$N
echo "bundle {BUNDLES}/$N.bundle, $(stat -c %s {BUNDLES}/$N.bundle) bytes, $($G rev-list --count $BASE..pr/$N) commits"
# What the check used, beside the bundle, so a result names its compiler after the log is gone.
printf '{{"item": "%s", "commit": "%s", "base": "%s", "compiler": "%s", "compiler_commit": "%s"}}\\n' \\
  "$N" "$($G rev-parse pr/$N)" "$BASE" "{SEED}" "$($G rev-parse "$PIN^{{commit}}")" > {BUNDLES}/$N.json
"""


# The base's side of the wide gate alone, so items find it made.
WIDE_BASE = """set -e
export CINCH_SHARED_CACHE={CACHE} CINCH_HEAP_LIMIT=2G CINCH_CARGO_JOBS=$JOBS CARGO_NET_OFFLINE=true
export CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0
@TAKE@
python3 {INPUT}/wide.py $SIDE --base $BASE_REV --results {WORK}/pr-base-suites/$BASE_REV-own/wide --watch {WATCH} \\
  --compiler {SEED} --compiler-commit "$(git -c safe.directory=* -C {WATCH} rev-parse "$PIN^{{commit}}")" --jobs $JOBS $FIRST
"""


def with_wide(payload=None):
    """`payload`, a tar of the item (none for the base alone), with the scripts a check runs beside the item."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as out:
        if payload:
            with tarfile.open(fileobj=io.BytesIO(payload)) as tar:
                for info in tar:
                    out.addfile(info, tar.extractfile(info) if info.isfile() else None)
        for name in ('wide.py', 'caselimit.py'):
            out.add(REPO / name, name)
        out.add(REPO / 'tests/flaky/text_file_busy.rs', 'text_file_busy.rs')
        out.add(next((REPO / 'main').glob('0091-*.patch')), '0091.patch')
    return buf.getvalue()


def with_trailer(text):
    """`text` without the agent co-author lines a patch file may carry, and with conf.PR's
    trailer added when it is not empty: joined to its trailer block when it ends in one (git
    reads only the last paragraph as trailers), else as a paragraph of its own."""
    text = re.sub(r'(?m)^Co-Authored-By: Claude[^\n]*\n?', '', text).strip()
    if not conf.PR['trailer']:
        return text + '\n'
    last = text.rsplit('\n\n', 1)[-1].splitlines()
    joined = all(re.match(r'[A-Za-z-]+: ', line) for line in last) and '\n\n' in text
    return f"{text}{chr(10) if joined else chr(10) * 2}{conf.PR['trailer']}\n"


def message(patch):
    """A patch file's commit message: its subject without `[PATCH]`, then its body, up to
    the diff; the trailer from conf.PR at the end."""
    lines, out, subject_done = patch.read_text().splitlines(), [], False
    for line in lines:
        if line == '---' or line.startswith(('diff --git', '--- a/')):
            break
        if out and len(out) == 1 and line.startswith(' ') and not subject_done:
            out[0] += line
            continue
        subject_done = bool(out)
        if line.startswith('Subject:'):
            subject = line.removeprefix('Subject:').strip()
            out = [subject.split(']', 1)[1].strip() if subject.startswith('[PATCH') else subject]
        elif out:
            out.append(line)
    text = '\n'.join(out).strip()
    if 'DRAFT' in text:
        sys.exit(f'{patch.name} is still a draft')
    return with_trailer(text)


def item(n):
    if n.startswith('d'):
        patches = sorted((REPO / 'docs').glob(f'{n[1:]}-*.patch'))
        if not patches:
            sys.exit(f'no patch numbered {n[1:]} in docs')
        return patches, REPO / 'tests' / n
    patches = sorted((REPO / 'main').glob(f'{n}-*.patch'))
    if not patches:
        patches = sorted([*(REPO / 'stage3').glob(f'{n}-*.patch'), *(REPO / 'compiler').glob(f'{n}-*.patch')])
    tests = REPO / 'tests' / n
    if not patches:
        sys.exit(f'no patch numbered {n} in main, stage3 or compiler')
    return patches, tests


def item_date(patches, tests):
    """The date a check gives the commits it makes: the committer date of the last series commit
    touching the item's patches or tests, so a recheck of an unchanged item on the same upstream
    base makes the same commits, and the hash approved is the hash checked, whichever check it
    came from. An item with uncommitted changes gets no fixed date (the check's own clock), since
    its hash will not be reproduced."""
    paths = [str(p.relative_to(REPO)) for p in patches] + ([str(tests.relative_to(REPO))] if tests.is_dir() else [])
    git = ['git', '-C', str(REPO)]
    dirty = subprocess.run([*git, 'status', '--porcelain', '--', *paths], capture_output=True, text=True, check=True).stdout
    if dirty.strip():
        return ''
    return subprocess.run([*git, 'log', '-1', '--format=%cI', '--', *paths],
                          capture_output=True, text=True, check=True).stdout.strip()


def pack(patches, tests):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as tar:
        for i, p in enumerate(patches):
            stem = f'{i:02}-{p.parent.name}-{p.stem}'
            tar.add(p, f'patches/{stem}.patch')
            data = message(p).encode()
            info = tarfile.TarInfo(f'messages/{stem}.txt')
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        tar.add(REPO / 'refuse', 'refuse', filter=lambda t: t if t.isdir() or t.name.endswith('.cinch') else None)
        if tests.is_dir():
            tar.add(tests, 'tests/tree', filter=lambda t: None if t.name.endswith('MESSAGE') else t)
            data = with_trailer((tests / 'MESSAGE').read_text()).encode()
            info = tarfile.TarInfo('tests/MESSAGE.txt')
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


# A reason line, read by the new-tests gate from the item's own files and no part of a pull request.
REASON = re.compile(rb'^[ \t]*(--|//)[ \t]*passes on base:.*\n?', re.M)


def without_reasons(repo, checked, base):
    """`checked`, a commit of `repo` above `base`, with the reason lines left out of every file the
    item adds or changes, in commits otherwise the same; the new tip. Exits unless the two trees
    differ by those lines alone."""
    def git(*args, data=None, env=None):
        return subprocess.run(['git', '-C', str(repo), *args], input=data, env={**os.environ, **(env or {})},
                              capture_output=True, check=True).stdout
    def text(*args, **kw):
        return git(*args, **kw).decode().strip()
    def files(a, b):
        return [f.decode() for f in git('diff', '--name-only', '-z', '--no-renames', '--diff-filter=AM', a, b).split(b'\0') if f]
    tip, left_out = base, False
    with tempfile.TemporaryDirectory() as tmp:
        index = {'GIT_INDEX_FILE': f'{tmp}/index'}
        for commit in text('rev-list', '--reverse', f'{base}..{checked}').split():
            git('read-tree', commit, env=index)
            for path in files(base, commit):
                body = git('cat-file', 'blob', f'{commit}:{path}')
                if REASON.search(body):
                    left_out = True
                    mode = text('ls-tree', commit, '--', path).split()[0]
                    blob = text('hash-object', '-w', '--stdin', data=REASON.sub(b'', body))
                    git('update-index', '--cacheinfo', f'{mode},{blob},{path}', env=index)
            who = text('log', '-1', '--format=%an%n%ae%n%aI%n%cn%n%ce%n%cI', commit).split('\n')
            keys = [f'GIT_{r}_{k}' for r in ('AUTHOR', 'COMMITTER') for k in ('NAME', 'EMAIL', 'DATE')]
            tip = text('commit-tree', text('write-tree', env=index), '-p', tip, data=git('log', '-1', '--format=%B', commit).rstrip(b'\n') + b'\n',
                       env=dict(zip(keys, who, strict=True)))
    # With nothing to leave out, the branch is the checked commit itself.
    tip = tip if left_out else checked
    only_reasons_differ(repo, checked, tip)
    return tip


def only_reasons_differ(repo, checked, taken):
    """Prints the lines `checked` has and `taken` has not, each a reason line, or exits at any other
    difference."""
    diff = subprocess.run(['git', '-C', str(repo), 'diff', '--no-renames', '-U0', checked, taken], capture_output=True, check=True).stdout
    gone, other = [], []
    for line in diff.split(b'\n'):
        if not line or line.startswith((b'diff --git ', b'index ', b'--- a/', b'+++ b/', b'@@ ')):
            continue
        (gone if line[:1] == b'-' and REASON.fullmatch(line[1:]) else other).append(line.decode(errors='replace'))
    if other:
        sys.exit('the branch would differ from what was checked by more than its reason lines:\n  ' + '\n  '.join(other[:20]))
    print(f'left out {len(gone)} reason lines, and nothing else differs from the checked tree' if gone
          else 'the same tree as checked: no reason line in it')
    for line in gone:
        print('  ' + line)


# One record of a base, made wrong: said, then removed under the lock its maker takes, so the next check
# that wants it makes it again.
FORGET = """cd {WORK}/pr-base-suites/{BASE}-own
[ -f {RECORD} ] || {{ echo "{BASE}-own has no record {RECORD}; it has:"; ls; exit 1; }}
exec 7>>{RECORD}.lock
flock -n 7 || {{ echo "{RECORD}: a check is making or reading it; wait for that to end"; exit 1; }}
echo "removed {RECORD} of $(date -r {RECORD} '+%Y-%m-%d %H:%M'), which listed $(wc -l < {RECORD}):"; head -n 5 {RECORD}
rm -f {RECORD}
"""


def forget(stack, record, base):
    """Removes the record `record` of the base `base`, a full commit; a status."""
    if not re.fullmatch(r'(seed|stage3|new)[\w@.-]*', record) or record.endswith('.lock'):
        sys.exit(f'{record}: not the name of a base record, such as seed-corpus.failed')
    if not re.fullmatch(r'[0-9a-f]{40}', base):
        sys.exit('forget takes --base with the full commit whose record is wrong')
    script = 'set -eu\n' + FORGET.format(WORK=sandbox.WORK, BASE=base, RECORD=record)
    line = sandbox.unit(sandbox.BUILD, script, owned=True, slot=False)
    return hosts.ssh(stack, 'sudo bash -c ' + shlex.quote(line)).returncode


def main():
    runner()
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('step', choices=('check', 'merge', 'take', 'base', 'forget'),
                    help='check writes work/cinch-pr-LANE and a bundle on the VM; merge runs its first gate alone, in a '
                         'minute or two, keeping nothing: the item merged with the newest upstream main fetched, through '
                         "upstream's own quick steps, after how it stands against upstream's open pull requests; take fetches it here; base makes the "
                         "wide gate's results of plain upstream on one side, once per base revision; forget removes one record of plain upstream on the VM, named "
                         "as its file, that was made wrong (--base, the full commit)")
    ap.add_argument('n', help='the item number, as in the patch file names (0013); for base, seed or stage3; '
                    'for forget, the record')
    ap.add_argument('--lib', action='store_true', help="check: also run the seed's cargo test --lib, in release")
    ap.add_argument('--branch', metavar='REF',
                    help="check: the fork copy's REF as it stands, in place of the item's patches")
    ap.add_argument('--seed-test', action='append', default=[], metavar='NAME',
                    help="check: also run the seed's existing test file seed/tests/NAME.rs, in release (repeatable)")
    ap.add_argument('--base', default='origin/main', metavar='REV',
                    help="check: the upstream revision of the VM's watch clone the item goes on (default its main)")
    ap.add_argument('--compiler', metavar='TREE', default=os.environ.get('CINCH_SERIES_COMPILER'),
                    help='check: a Cinch tree on the machine, at exactly the base, whose built Stage 3 seeds the check and '
                         'gives the base results; TREE.lock is held shared meanwhile (default $CINCH_SERIES_COMPILER, else '
                         'the runner chooses)')
    ap.add_argument('--phase', choices=('both', 'build', 'test', 'wide'), default='both',
                    help='check: build stops after bootstrap-check and keeps the tree (takes a build slot); test runs '
                         'the remaining gates on that kept tree in a slot of its own and removes it; both does all in one unit; wide runs every upstream suite '
                         'on the kept tree, seed and Stage 3 at once (--jobs each), and keeps it')
    ap.add_argument('--wide', action='store_true',
                    help='check: also run every upstream suite with the item applied (hours); without it, an item that '
                         'changes a compiler is reported as owing that run')
    ap.add_argument('--first', action='append', default=[], metavar='SUITE',
                    help='the wide run and base: run this suite early (repeatable)')
    ap.add_argument('--suite', action='append', default=[], metavar='SUITE',
                    help="--phase wide and base: run only this suite (repeatable); evidence, not the wide run an item owes")
    ap.add_argument('--side', choices=('seed', 'stage3'),
                    help='--phase wide: run only this side; evidence, as with --suite')
    ap.add_argument('--keep', action='store_true',
                    help="check: leave its trees and what they built when it ends, to look into a failure")
    ap.add_argument('--jobs', type=int, default=3, metavar='N', help='check: cargo and bootstrap jobs of the build (default 3)')
    hosts.add_argument(ap)
    args = ap.parse_args()
    if args.step == 'base' and args.n not in ('seed', 'stage3'):
        sys.exit('base takes a side: seed or stage3')
    if args.side and args.phase != 'wide' or args.suite and args.phase != 'wide' and args.step != 'base':
        sys.exit('--side and --suite are for --phase wide on a kept tree' + (' (base takes its side by name)' if args.step == 'base' else ''))
    if args.step == 'forget':
        return forget(hosts.pick(args.stack), args.n, args.base)
    n = args.n if args.step == 'base' else 'd' + args.n[1:].zfill(4) if args.n.startswith('d') else args.n.zfill(4)
    stack = hosts.pick(args.stack)
    if args.step == 'merge':
        apart(n)
        open_requests(n)
        args.phase = 'merge'
    elif args.phase != 'both' and n.startswith('d'):
        sys.exit('a docs item builds nothing: check it whole, without --phase')
    if args.step == 'take':
        fork = os.path.expanduser(conf.PR['fork'])
        local = Path(fork) / f'pr-{n}.bundle'
        with local.open('wb') as out:
            if hosts.ssh(stack, f'cd /tmp; sudo -u cinch cat {BUNDLES}/{n}.bundle', stdout=out).returncode:
                sys.exit(f'no bundle for {n} on {stack}: run check first')
        git = ['git', '-C', fork]
        subprocess.run([*git, 'bundle', 'verify', '-q', str(local)], check=True)
        # The bundle's own line says what it stands on, whatever this copy's main is.
        base = re.search(rb'^-([0-9a-f]{40})', local.read_bytes(), re.M).group(1).decode()
        subprocess.run([*git, 'fetch', '-q', str(local), f'+pr/{n}:refs/checked/{n}'], check=True)
        local.unlink()
        checked = subprocess.run([*git, 'rev-parse', f'refs/checked/{n}'], capture_output=True, text=True, check=True).stdout.strip()
        taken = without_reasons(fork, checked, base)
        subprocess.run([*git, 'update-ref', f'refs/heads/pr/{n}', taken], check=True)
        subprocess.run([*git, 'log', '--format=%h %an <%ae> %s', f'{base}..pr/{n}'], check=True)
        print(f'checked {checked} (refs/checked/{n}), taken {taken}')
        print(f'pr/{n} is in {fork}, not pushed')
        return
    if args.step == 'base':
        payload, branch, date = None, '', ''
    elif args.branch:
        fork = os.path.expanduser(conf.PR['fork'])
        ref = subprocess.run(['git', '-C', fork, 'rev-parse', '--symbolic-full-name', args.branch],
                             capture_output=True, text=True, check=True).stdout.strip()
        bundle = subprocess.run(['git', '-C', fork, 'bundle', 'create', '-q', '-', ref, '^main'],
                                capture_output=True, check=True).stdout
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode='w:gz') as tar:
            info = tarfile.TarInfo('branch.bundle')
            info.size = len(bundle)
            tar.addfile(info, io.BytesIO(bundle))
        payload, branch = buf.getvalue(), ref
        date = ''
        print('branch:', args.branch, ref)
    else:
        patches, tests = item(n)
        print('item:', ', '.join(f'{p.parent.name}/{p.name}' for p in patches), '+ tests' if tests.is_dir() else '(no tests)')
        payload, branch = pack(patches, tests), ''
        date = item_date(patches, tests)
        print('date:', date or "none fixed: the item has uncommitted changes, so this check's commits will not be reproduced")
    inbox = f'{sandbox.WORK}/pr-input-in-{os.getpid()}{secrets.token_hex(2)}{sandbox.LANE}'
    author, email = conf.PR['author']
    base = resolve(stage3, stack, args.base)
    own, compiler = None, ''
    print('base:', base)
    if args.step != 'merge':
        own, compiler = seed_tree(stage3, stack, base, args.compiler, conf.CINCH['commit'], docs=n.startswith('d'))
        print('seed:', compiler, '(at the base)' if own else '(at the pin)')
    script = with_cache(WIDE_BASE if args.step == 'base' else CHECK, sandbox, stage3).format(
                          CACHE_GB=stage3.CACHE_GB, TREE=TREE, WATCH=stage3.WATCH, INPUT=INPUT, CACHE=stage3.CACHE, LOGS=LOGS,
                          BUNDLES=BUNDLES, WORK=sandbox.WORK, SEED=compiler, NOTHING=wide.NOTHING)
    head = (f'N={n}\nSEEDTESTS={shlex.quote(" ".join(args.seed_test))}\nLIB={int(args.lib)}\nDOCS={int(n.startswith("d"))}\nAUTHOR={shlex.quote(author)}\nEMAIL={shlex.quote(email)}\nBRANCH={shlex.quote(branch)}\nDATE={shlex.quote(date)}\nPIN={shlex.quote(base if own else conf.CINCH['commit'])}\n'
            f'BASE_MAIN=origin/main\nNEWEST={newest_main()}\nBASE_REV={base}\nPHASE={args.phase}\nJOBS={args.jobs}\nWIDE={int(args.wide)}\nKEEP={int(args.keep)}\nFIRST={shlex.quote(' '.join([f'--first {f}' for f in args.first] + [f'--suite {s}' for s in args.suite]))}\nSIDES={shlex.quote(args.side or 'seed stage3')}\nPART={int(bool(args.side or args.suite))}\nSIDE={shlex.quote(args.n)}\n')
    holder = (f'pr.py {args.step} {n} from {socket.gethostname()}:{REPO}, pid {os.getpid()}, '
              f'since {time.strftime("%Y-%m-%d %H:%M:%S %Z")}')
    line = check_line(sandbox.unit, inbox, holder, head + script, reads=[f'{own}.lock'] if own else [],
                      slot=None if takes_slot(args.phase, n) else False)
    payload = with_wide(payload)
    code = hosts.ssh(stack, 'sudo bash -c ' + shlex.quote(line), input=payload).returncode
    if code == BUSY:
        hosts.ssh(stack, f'sudo rm -rf {shlex.quote(inbox)}')
    sys.exit(code)


if __name__ == '__main__':
    sys.exit(main())
