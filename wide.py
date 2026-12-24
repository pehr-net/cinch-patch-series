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

RESULTS/SIDE/results.json: {commit, compiler, seconds, suites: {SUITE: {ran, passed, failed, cases}}},
with each suite's whole output in RESULTS/SIDE/SUITE.log."""
import argparse
import concurrent.futures
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

# One suite may not hold a worker for ever.
SUITE_S = 45 * 60
# The Stage 3 runner includes ignored tests, and this one needs a case only its parent test gives.
NEEDS_A_PARENT = 'one_corpus_case'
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
    failed.discard(NEEDS_A_PARENT)
    named = {f'{t}::{c}' for t, cs in cases.items() for c in cs}
    named |= {f'{t}::(cases not named)' for t, n in counted.items() if n > len(cases.get(t, ()))}
    return {'ran': bool(summary), 'passed': sum(int(p) for p, _ in summary),
            'failed': sorted(failed), 'cases': sorted(c for c in named if not c.startswith(NEEDS_A_PARENT))}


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
    return sorted(p.stem for p in (Path(tree) / 'seed/tests').glob('*.rs'))


def git(*args):
    return subprocess.run(['git', '-c', 'safe.directory=*', *args], check=True, capture_output=True, text=True).stdout.strip()


def held(path):
    """`path` locked exclusively, waiting for whoever holds it; the file, whose close lets go."""
    path.parent.mkdir(parents=True, exist_ok=True)
    f = path.open('a')
    fcntl.flock(f, fcntl.LOCK_EX)
    return f


def build(tree, target, jobs):
    """Every suite's test binary, built from seed/ so that its .cargo/config.toml applies, once for
    both sides. A suite that does not compile is left for its own run to report."""
    with held(Path(f'{target}.wide-lock')):
        done = subprocess.run(['cargo', 'test', '--offline', '--no-run', '--keep-going', '--test', '*', '-j', str(jobs),
                               '--target-dir', str(target)], cwd=f'{tree}/seed', env=cargo_env(),
                              capture_output=True, text=True, check=False)
    if done.returncode:
        print('some suites did not build:', *re.findall(r'^error: could not compile .*', done.stderr, re.M)[:20], sep='\n  ', flush=True)


def run_seed(suites, tree, target, logs, jobs, **_):
    def one(suite):
        tmp = logs / 'tmp' / suite
        tmp.mkdir(parents=True, exist_ok=True)
        with (logs / f'{suite}.log').open('w') as out:
            try:
                subprocess.run(['cargo', 'test', '--offline', '--target-dir', str(target), '--test', suite], cwd=f'{tree}/seed',
                               env=cargo_env(TMPDIR=str(tmp)), stdout=out, stderr=subprocess.STDOUT,
                               timeout=SUITE_S, check=False)
            except subprocess.TimeoutExpired:
                out.write(f'\nstopped after {SUITE_S} s\n')
        shutil.rmtree(tmp, ignore_errors=True)
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        list(pool.map(one, suites))


def run_stage3(suites, tree, target, logs, jobs, compiler='', library=''):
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
    """{suite: result} of `suites`, their logs in `logs`."""
    logs.mkdir(parents=True, exist_ok=True)
    (run_seed if side == 'seed' else run_stage3)(suites, tree, target, logs, jobs, **kw)
    shutil.rmtree(logs / 'tmp', ignore_errors=True)
    return {s: read_log((logs / f'{s}.log').read_text(errors='replace') if (logs / f'{s}.log').exists() else '') for s in suites}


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
            start, tree, target = time.time(), top / 'tree', top / 'target'
            with held(top / 'tree.lock'):
                if not tree.exists():
                    git('clone', '-q', '--shared', '--no-checkout', args.watch, str(tree) + '.new')
                    git('-C', str(tree) + '.new', 'checkout', '-q', '--detach', args.base)
                    Path(str(tree) + '.new').rename(tree)
            build(tree, target, args.jobs)
            suites = suites_of(tree)
            print(f'base {args.base[:9]} {args.side}: {len(suites)} suites built, {time.time() - start:.0f} s', flush=True)
            got = run(args.side, suites, folder, tree, target, args.jobs, **({'compiler': args.compiler} if args.side == 'stage3' else {}))
            record(folder, commit=args.base, compiler=args.compiler if args.side == 'stage3' else 'seed',
                   seconds=round(time.time() - start), suites=got)
            describe(f'base {args.base[:9]} {args.side}', got, time.time() - start)
            with held(top / 'tree.lock'):
                if all((top / s / 'results.json').exists() for s in ('seed', 'stage3')):
                    shutil.rmtree(tree, ignore_errors=True)
                    shutil.rmtree(target, ignore_errors=True)
    return json.loads(whole.read_text())['suites']


def describe(who, got, seconds):
    print(f'{who}: {len(got)} suites, {sum(r["passed"] for r in got.values())} tests passed, '
          f'{sum(len(r["failed"]) for r in got.values())} failed in {sum(bool(r["failed"]) for r in got.values())} suites, '
          f'{sum(len(r["cases"]) for r in got.values())} corpus cases among them, '
          f'{sum(not r["ran"] for r in got.values())} suites did not run, {seconds:.0f} s', flush=True)


def item(args, base):
    start, logs = time.time(), Path(args.logs) / f'wide-{args.side}'
    shutil.rmtree(logs, ignore_errors=True)
    target = Path(args.item) / 'seed/target'
    build(args.item, target, args.jobs)
    kw = {'library': args.library} if args.side == 'stage3' else {}
    got = run(args.side, suites_of(args.item), logs, args.item, target, args.jobs, **kw)
    first = {s: new for s, r in got.items() if (new := new_failures(r, base.get(s)))}
    if first:
        # Alone, one at a time, so load is not what they fail by.
        again = run(args.side, sorted(first), logs / 'again', args.item, target, 1, **kw)
        for s, new in sorted(first.items()):
            still = new_failures(again[s], base.get(s))
            for name in sorted(set(new) - set(still)):
                print(f'{args.side} {s}: {name} failed once and passed alone')
            first[s] = still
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
    return 1 if bad else 0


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
    args = ap.parse_args()
    base = base_results(args)
    sys.exit(item(args, base) if args.item else 0)


if __name__ == '__main__':
    main()
