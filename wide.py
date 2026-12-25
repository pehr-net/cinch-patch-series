#!/usr/bin/env python3
"""Every upstream suite with an item applied, judged against plain upstream (pr.py's wide gate).

Runs on the machine that holds the trees, sent there by pr.py. One SIDE at a time: `seed` runs each
seed/tests suite through cargo with the Rust seed as compiler, `stage3` through upstream's
run-stage-targets.sh with the tree's Stage 3. The base's results are made once per base revision and
side, by whichever run needs them first while the others wait, and are read by every item after.

A test fails the item when it fails with the item and not on the base. A test that reports corpus
cases (`suite/case.cinch: outcome` lines) is compared case by case, so a case the item breaks shows
although the test already failed. Each suite with something new runs once more alone, and only what
fails again counts: suites run several at a time, and some fail under load.

What the base already fails can show nothing about the item. A suite with no test that passes on the
base, and no corpus case to compare, says nothing, and is named so. The last line totals the tests that
could tell. A run where none could exits 3, which is no verdict.

Suites go in chunks: each chunk's test binaries, which carry the whole compiler, are built, run and
removed, so the disk holds one chunk. The suites that name what the item changes go first, and each
chunk prints its rate and what fails anew. A stopped base run resumes.

The corpus suite is not run here: pr.py's test phase holds an item to it on both sides, with lists of
its own. `--suite` runs only the suites it names; the base's results for them are kept, and a later
whole run of the base goes on from them.

RESULTS/SIDE/results.json: {commit, compiler, seconds, suites: {SUITE: {ran, passed, failed, cases}}},
with each suite's whole output in RESULTS/SIDE/SUITE.log."""
import argparse
import concurrent.futures
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import threading
import sys
import time
from pathlib import Path

# One suite may not hold a worker for ever.
SUITE_S = 45 * 60
CHUNK = 40
# pr.py's corpus gates run this one.
CORPUS = 'cinch_corpus'
# The exit status of a run that judged nothing.
NOTHING = 3
CASE = re.compile(r'^((?!/)[^\s:]+\.cinch): ')


def read_log(text):
    """One suite's outcome from its log: whether it ran to its summary, how many tests passed, the
    failing tests, and TEST::CASE for each corpus case a failing test names. A test that counts more
    failing cases than it names also gets TEST::(cases not named)."""
    summary = re.findall(r'^test result: \w+\. (\d+) passed; (\d+) failed', text, re.M)
    failed = set(re.findall(r'^test (\S+) (?:- should panic )?\.\.\. FAILED$', text, re.M))
    cases, current, counted = {}, None, {}
    listing = False
    for line in text.splitlines():
        if m := re.match(r'---- (\S+)(?: - should panic)? stdout ----$', line):
            current, listing = m.group(1), False
        elif line == 'failures:':
            current, listing = None, True
        elif line.startswith('test result: '):
            current, listing = None, False
        elif listing and (m := re.match(r'    (\S+)(?: - should panic)?$', line)):
            failed.add(m.group(1))
        elif current and (m := CASE.match(line)):
            cases.setdefault(current, set()).add(m.group(1))
        elif current and (m := re.match(r'(\d+) of \d+ corpus cases failed', line)):
            counted[current] = int(m.group(1))
    named = {f'{t}::{c}' for t, cs in cases.items() for c in cs}
    named |= {f'{t}::(cases not named)' for t, n in counted.items() if n > len(cases.get(t, ()))}
    return {'ran': bool(summary), 'passed': sum(int(p) for p, _ in summary),
            'failed': sorted(failed), 'cases': sorted(named)}


def new_failures(item, base):
    """What fails in suite result `item` and not in `base` (None when the base lacks the suite)."""
    if not item['ran']:
        return ['(did not run)'] if base is None or base['ran'] else []
    if base is None:
        return item['failed']
    if not base['ran']:
        return []
    return sorted(set(item['failed']) - set(base['failed'])) + sorted(
        c for c in set(item['cases']) - set(base['cases']) if c.split('::')[0] in base['failed'])


def cargo_env(**more):
    """The environment cargo gets, with what run-stage-targets.sh sets, so both sides find one build
    fresh rather than each compiling every suite."""
    return {**os.environ, **{f'CARGO_PROFILE_{p}_CODEGEN_UNITS': '1' for p in ('DEV', 'TEST', 'RELEASE')}, **more}


def suites_of(tree):
    return sorted(p.stem for p in (Path(tree) / 'seed/tests').glob('*.rs') if p.stem != CORPUS)


def chosen(suites, only):
    return [s for s in suites if s in only] if only else suites


def git(*args):
    return subprocess.run(['git', '-c', 'safe.directory=*', *args], check=True, capture_output=True, text=True).stdout.strip()


def held(path):
    """`path` locked exclusively, waiting for whoever holds it; the file, whose close lets go."""
    path.parent.mkdir(parents=True, exist_ok=True)
    f = path.open('a')
    fcntl.flock(f, fcntl.LOCK_EX)
    return f


def build(suites, tree, target, jobs):
    """The test binaries of `suites`, built from seed/ so that its .cargo/config.toml applies; their
    paths. A suite that does not compile is left for its own run to report."""
    done = subprocess.run(['cargo', 'test', '--offline', '--no-run', '--keep-going', '--message-format', 'json', '-j', str(jobs),
                           '--target-dir', str(target), *(a for s in suites for a in ('--test', s))], cwd=f'{tree}/seed',
                          env=cargo_env(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=False)
    found = [json.loads(line) for line in done.stdout.splitlines() if line.startswith('{')]
    return [Path(m['executable']) for m in found if m.get('executable') and 'test' in m.get('target', {}).get('kind', [])]


def ends(line, limit, **kw):
    """Runs `line`; whether it ended within `limit` seconds. One that did not is killed with every process
    it started: cargo's test binary outlives cargo."""
    with subprocess.Popen(line, start_new_session=True, **kw) as p:
        try:
            p.wait(limit)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            return False
    return True


def run_seed(suites, tree, target, logs, jobs, ended=lambda suite: None, **_):
    def one(suite):
        tmp = logs / 'tmp' / suite
        tmp.mkdir(parents=True, exist_ok=True)
        with (logs / f'{suite}.log').open('w') as out:
            if not ends(['cargo', 'test', '--offline', '--target-dir', str(target), '--test', suite], SUITE_S,
                        cwd=f'{tree}/seed', env=cargo_env(TMPDIR=str(tmp)), stdout=out, stderr=subprocess.STDOUT):
                out.write(f'\nstopped after {SUITE_S} s\n')
        shutil.rmtree(tmp, ignore_errors=True)
        ended(suite)
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        list(pool.map(one, suites))


def run_stage3(suites, tree, target, logs, jobs, compiler='', library='', **_):
    out = logs / 'tmp'
    line = ['tooling/run-stage-targets.sh', '--allow-dirty', '--stage', '3', '--out', str(out), '--jobs', str(jobs),
            '--cargo-target', str(target), *(['--compiler', compiler] if compiler else []),
            *(['--library-artifact', library] if library else []), *suites]
    with (logs / 'runner.txt').open('w') as f:
        subprocess.run(line, cwd=tree, stdout=f, stderr=subprocess.STDOUT, check=False)
    for suite in suites:
        if (out / f'{suite}.log').exists():
            shutil.copy(out / f'{suite}.log', logs / f'{suite}.log')
    shutil.rmtree(out, ignore_errors=True)


def run(side, suites, logs, tree, target, jobs, **kw):
    """{suite: result} of `suites`, one chunk of them, their logs in `logs`; their binaries removed."""
    logs.mkdir(parents=True, exist_ok=True)
    made = build(suites, tree, target, jobs)
    (run_seed if side == 'seed' else run_stage3)(suites, tree, target, logs, jobs, **kw)
    for exe in made:
        exe.unlink(missing_ok=True)
    shutil.rmtree(logs / 'tmp', ignore_errors=True)
    return {s: result(logs, s) for s in suites}


def weight(suite, item, base):
    """(tests of `suite` that could show a fault, the words for its line). `base` is None when the item adds the suite."""
    if base is None:
        n = item['passed'] + len(item['failed'])
        return n, f'{n} tests, new with the item'
    if not base['ran']:
        return 0, 'says nothing: it did not run on the base'
    n = base['passed']
    count = f'{n} of {n + len(base["failed"])} pass on the base'
    if n:
        return n, count
    if base['cases']:
        return len({c.split('::')[0] for c in base['cases']}), f'{count}; compared by corpus case'
    return 0, f'says nothing: {count}'


def result(logs, suite):
    log = logs / f'{suite}.log'
    return read_log(log.read_text(errors='replace') if log.exists() else '')


def ordered(suites, first=(), words=(), tree=None):
    """`suites` with `first` first, then those whose source names one of `words`, by
    how many it names, then the rest."""
    lead = [s for s in first if s in suites]
    def names(suite):
        text = (Path(tree) / f'seed/tests/{suite}.rs').read_text(errors='replace') if words else ''
        return sum(bool(re.search(rf'\b{re.escape(w)}\b', text)) for w in words)
    return [*dict.fromkeys(lead), *sorted((s for s in suites if s not in lead), key=lambda s: (-names(s), s))]


def run_all(side, suites, logs, tree, target, jobs, base=None, **kw):
    """`suites` chunk by chunk, resuming from logs/partial.json when it is of the same commit; each chunk's rate and, against `base`,
    what fails anew, printed as it ends. The first chunk is small, so there is an early rate. partial.json
    is left for the caller, who removes it once the results are whole."""
    logs.mkdir(parents=True, exist_ok=True)
    partial, of = logs / 'partial.json', git('-C', tree, 'rev-parse', 'HEAD')
    kept = json.loads(partial.read_text()) if partial.exists() else {}
    got = kept['suites'] if kept.get('of') == of else {}
    lock = threading.Lock()

    def save(new):
        with lock:
            got.update(new)
            (logs / 'partial.new').write_text(json.dumps({'of': of, 'suites': got}))
            (logs / 'partial.new').replace(partial)
    todo = [s for s in suites if s not in got]
    start, done = time.time(), 0
    while todo:
        n = CHUNK if done else CHUNK // 4
        chunk, todo = todo[:n], todo[n:]
        new = run(side, chunk, logs, tree, target, jobs,
                  ended=lambda s: save({s: result(logs, s)}), **kw)
        save(new)
        done += len(chunk)
        spent = time.time() - start
        print(f'{time.strftime("%H:%M")} {side}: {len(suites) - len(todo)} of {len(suites)} suites, {spent / done:.1f} s each, '
              f'about {spent / done * len(todo) / 60:.0f} min left', flush=True)
        for s, r in new.items() if base is not None else ():
            if bad := new_failures(r, base.get(s)):
                print(f'  {side} {s}: fails, to be run again alone: {" ".join(bad)}', flush=True)
    return got


def touched(tree, base):
    """The module names of what the item changes in the compilers, the library and the runtime."""
    files = git('-C', tree, 'diff', '--name-only', base, '--', 'compiler', 'seed/src', 'seed/runtime/src', 'packages').splitlines()
    return sorted({w for f in files for w in (Path(f).stem, Path(f).stem.replace('-', '_')) if w not in ('mod', 'lib', 'main')})


def record(folder, **what):
    tmp = folder / 'results.json.new'
    tmp.write_text(json.dumps(what, indent=1) + '\n')
    tmp.rename(folder / 'results.json')


def base_results(args):
    """The base's results for this side, made here unless whole already. The base's tree is removed
    once both sides are."""
    top = Path(args.results)
    folder, whole = top / args.side, top / args.side / 'results.json'
    with held(top / f'{args.side}.lock'):
        if not whole.exists():
            if args.side == 'stage3' and args.compiler_commit != args.base:
                sys.exit(f'the Stage 3 base results need a plain Stage 3 at the base {args.base[:9]}; '
                         f'{args.compiler} is at {args.compiler_commit[:9]}')
            start, tree, target = time.time(), top / 'tree', top / f'target-{args.side}'
            with held(top / 'tree.lock'):
                if not tree.exists():
                    git('clone', '-q', '--shared', '--no-checkout', args.watch, str(tree) + '.new')
                    git('-C', str(tree) + '.new', 'checkout', '-q', '--detach', args.base)
                    Path(str(tree) + '.new').rename(tree)
            suites = ordered(chosen(suites_of(tree), args.suite), args.first)
            print(f'base {args.base[:9]} {args.side}: {len(suites)} suites', flush=True)
            got = run_all(args.side, suites, folder, tree, target, args.jobs,
                          **({'compiler': args.compiler} if args.side == 'stage3' else {}))
            shutil.rmtree(target, ignore_errors=True)
            if args.suite:
                describe(f'base {args.base[:9]} {args.side}, the suites named', {s: got[s] for s in suites}, time.time() - start)
                return got
            record(folder, commit=args.base, compiler=args.compiler if args.side == 'stage3' else 'seed',
                   seconds=round(time.time() - start), suites=got)
            (folder / 'partial.json').unlink(missing_ok=True)
            describe(f'base {args.base[:9]} {args.side}', got, time.time() - start)
            with held(top / 'tree.lock'):
                if all((top / s / 'results.json').exists() for s in ('seed', 'stage3')):
                    shutil.rmtree(tree, ignore_errors=True)
    return json.loads(whole.read_text())['suites']


def describe(who, got, seconds):
    print(f'{who}: {len(got)} suites, {sum(r["passed"] for r in got.values())} tests passed, '
          f'{sum(len(r["failed"]) for r in got.values())} failed in {sum(bool(r["failed"]) for r in got.values())} suites, '
          f'{sum(len(r["cases"]) for r in got.values())} corpus cases among them, '
          f'{sum(not r["ran"] for r in got.values())} suites did not run, {seconds:.0f} s', flush=True)


def item(args, base):
    start, logs = time.time(), Path(args.logs) / f'wide-{args.side}'
    shutil.rmtree(logs, ignore_errors=True)
    # A directory for each side, since each removes the binaries it has run.
    target = Path(args.item) / f'build/wide-target-{args.side}'
    kw = {'library': args.library} if args.side == 'stage3' else {}
    suites = ordered(chosen(suites_of(args.item), args.suite), args.first, touched(args.item, args.base), args.item)
    got = run_all(args.side, suites, logs, args.item, target, args.jobs, base, **kw)
    first = {s: new for s, r in got.items() if (new := new_failures(r, base.get(s)))}
    if first:
        # Alone, one at a time, so load is not what they fail by.
        again = run(args.side, sorted(first), logs / 'again', args.item, target, 1, **kw)
        for s, new in sorted(first.items()):
            still = new_failures(again[s], base.get(s))
            for name in sorted(set(new) - set(still)):
                print(f'{args.side} {s}: {name} failed once and passed alone')
            first[s] = still
    shutil.rmtree(target, ignore_errors=True)
    record(logs, commit=git('-C', args.item, 'rev-parse', 'HEAD'), seconds=round(time.time() - start), suites=got)
    describe(f'item {args.side}', got, time.time() - start)
    for s, r in sorted(got.items()):
        if s in base and not base[s]['ran']:
            print(f'{args.side} {s}: did not run on the base, so not judged; with the item it '
                  + (f'fails {len(r["failed"])} tests' if r['ran'] else 'does not run either'))
    bad = {s: new for s, new in first.items() if new}
    for s, new in sorted(bad.items()):
        print(f'{args.side} {s}: failing with the item, not on the base: {" ".join(new)}')
    print(f'{args.side}: {"no failure" if not bad else f"{sum(map(len, bad.values()))} failures"} the base does not have')
    weights = {s: weight(s, r, base.get(s)) for s, r in got.items()}
    for s, (n, words) in sorted(weights.items()):
        # A whole run has hundreds of suites: only those that say nothing are named.
        if args.suite or not n:
            print(f'{args.side} {s}: {words}')
    total, silent = sum(n for n, _ in weights.values()), sum(not n for n, _ in weights.values())
    print(f'{args.side}: judged by {total} tests in {len(weights) - silent} of {len(weights)} suites'
          + (f'; {silent} say nothing' if silent else ''))
    return 1 if bad else 0 if total else NOTHING


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n', maxsplit=1)[0])
    ap.add_argument('side', choices=('seed', 'stage3'))
    ap.add_argument('--base', required=True, metavar='FULLHASH')
    ap.add_argument('--results', required=True, metavar='DIR', help="the base's results, kept per base revision")
    ap.add_argument('--watch', required=True, metavar='CLONE', help='the clone holding the base revision')
    ap.add_argument('--compiler', default='', help="stage3: the plain Stage 3 the base's suites run on")
    ap.add_argument('--compiler-commit', default='', metavar='FULLHASH', help='the revision --compiler was built from')
    ap.add_argument('--item', default='', metavar='TREE', help="the item's built tree; without it only the base's results are made")
    ap.add_argument('--library', default='', metavar='ARTIFACT', help="stage3: the item's own base artifact, when it has one")
    ap.add_argument('--logs', default='', metavar='DIR', help="where the item's logs go, under wide-SIDE")
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--first', action='append', default=[], metavar='SUITE', help='run this suite early (repeatable)')
    ap.add_argument('--suite', action='append', default=[], metavar='SUITE', help='run only this suite (repeatable)')
    args = ap.parse_args()
    if args.suite:
        there = git('-C', args.watch, 'ls-tree', '--name-only', args.base, 'seed/tests/').splitlines()
        there = {Path(f).stem for f in there if f.endswith('.rs')} - {CORPUS} | set(suites_of(args.item) if args.item else ())
        if wrong := sorted(set(args.suite) - there):
            sys.exit(f'no such suite here: {" ".join(wrong)}' + (f' ({CORPUS} is the test phase\'s)' if CORPUS in wrong else ''))
    base = base_results(args)
    sys.exit(item(args, base) if args.item else 0)


if __name__ == '__main__':
    main()
