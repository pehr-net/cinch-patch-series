"""Which patches pr.py takes for an item: `python3 -m unittest test_pr` from this checkout."""
import io
import json
import fcntl
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pr


class OpenRequests(unittest.TestCase):
    """`merge` prints how an item stands against upstream's open pull requests, and goes on whatever it finds."""

    def asked(self, n):
        with mock.patch.object(pr, 'conf', SimpleNamespace(PR={'fork': '/fork'}), create=True), \
                mock.patch.object(pr.subprocess, 'run', return_value=SimpleNamespace(returncode=1)) as run:
            pr.open_requests(n)
        return [c.args[0][1:] for c in run.call_args_list]

    def test_a_patch_is_asked_about_and_a_documentation_item_is_not(self):
        self.assertEqual(self.asked('0076'), [[str(pr.REPO / 'upstream_conflicts.py'), '--repo', '/fork', '--fetch', '--ours', '0076']])
        self.assertEqual(self.asked('d0004'), [])


class ItemPatches(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.saved, pr.REPO = pr.REPO, self.repo

    def tearDown(self):
        pr.REPO = self.saved
        self.tmp.cleanup()

    def touch(self, rel):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('')
        return path

    def test_main_form_replaces_the_pin_forms(self):
        self.touch('stage3/0052-pin.patch')
        self.touch('compiler/0052-seed.patch')
        main = self.touch('main/0052-main.patch')
        patches, tests = pr.item('0052')
        self.assertEqual(patches, [main])
        self.assertEqual(tests, self.repo / 'tests' / '0052')

    def test_without_a_main_form_the_pair_is_taken(self):
        stage3 = self.touch('stage3/0053-pin.patch')
        compiler = self.touch('compiler/0053-seed.patch')
        self.touch('main/0052-other.patch')
        patches, _ = pr.item('0053')
        self.assertEqual(sorted(patches), sorted([stage3, compiler]))

    def test_no_patch_at_all_is_refused(self):
        with self.assertRaises(SystemExit):
            pr.item('0099')


class Runner(unittest.TestCase):
    def test_without_the_runner_named_check_and_take_stop_saying_which_variable(self):
        saved = os.environ.pop(pr.RUNNER, None)
        try:
            with self.assertRaises(SystemExit) as stop:
                pr.runner()
            self.assertIn('CINCH_SERIES_RUNNER', str(stop.exception))
        finally:
            if saved is not None:
                os.environ[pr.RUNNER] = saved


class Seed(unittest.TestCase):
    def test_the_seed_is_in_the_tree_stage3_chooses_at_the_pin(self):
        asked = []
        stage3 = SimpleNamespace(TREE='/w/cinch-stage3-lane',
                                 plain_tree=lambda stack, rev: asked.append((stack, rev)) or '/w/cinch-stage3')
        self.assertEqual(pr.seed(stage3, 'alpha', 'abc'), '/w/cinch-stage3/build/bootstrap/stage3/cinch')
        self.assertEqual(asked, [('alpha', 'abc')])

    def test_a_runner_without_the_choice_seeds_from_the_lanes_own_tree(self):
        stage3 = SimpleNamespace(TREE='/w/cinch-stage3-lane')
        self.assertEqual(pr.seed(stage3, 'alpha', 'abc'), '/w/cinch-stage3-lane/build/bootstrap/stage3/cinch')


class BaseCompiler(unittest.TestCase):
    """Which plain Stage 3 at the item's base a check seeds from, when there is one."""
    BASE = 'a' * 40

    def pick(self, given=None, runner=None, code=0, head=BASE):
        ssh = mock.Mock(return_value=SimpleNamespace(returncode=code, stdout=head + '\n'))
        with mock.patch.object(pr, 'hosts', SimpleNamespace(ssh=ssh), create=True):
            return pr.base_compiler(runner or SimpleNamespace(), 'm', self.BASE, given)

    def test_the_tree_named_is_used_when_it_stands_at_the_base(self):
        self.assertEqual(self.pick('/c/tree/'), '/c/tree')

    def test_a_tree_elsewhere_unbuilt_or_oddly_named_is_refused(self):
        for kw in ({'given': '/c/tree', 'head': 'b' * 40}, {'given': '/c/tree', 'code': 1}, {'given': 'c/tree'},
                   {'given': '/c/tree; id'}):
            with self.assertRaises(SystemExit):
                self.pick(**kw)

    def test_with_none_named_the_runner_may_choose_and_a_plain_one_gives_none(self):
        self.assertIsNone(self.pick())
        self.assertEqual(self.pick(runner=SimpleNamespace(base_compiler=lambda stack, base: f'/r/{base[:3]}')), '/r/aaa')

    def test_the_named_tree_comes_before_the_runners(self):
        self.assertEqual(self.pick('/c/tree', SimpleNamespace(base_compiler=lambda *_: '/r')), '/c/tree')

    def test_a_base_without_its_own_compiler_is_refused(self):
        bare = SimpleNamespace(plain_tree=lambda stack, rev: f'/pin/{rev[:3]}')
        none = SimpleNamespace(base_compiler=lambda *_: None, plain_tree=bare.plain_tree)
        for runner in (bare, none):
            with self.assertRaises(SystemExit) as e:
                pr.seed_tree(runner, 'm', self.BASE, None, 'b' * 40)
            self.assertIn(f'no plain compiler of the base {self.BASE} on m', str(e.exception))
            self.assertEqual(pr.seed_tree(runner, 'm', self.BASE, None, self.BASE)[0], None)
            self.assertEqual(pr.seed_tree(runner, 'm', self.BASE, None, 'a' * 9)[0], None)   # a pin given short
            self.assertIn('/pin/bbb/', pr.seed_tree(runner, 'm', self.BASE, None, 'b' * 40, docs=True)[1])
        own = SimpleNamespace(base_compiler=lambda stack, base: f'/r/{base[:3]}')
        self.assertEqual(pr.seed_tree(own, 'm', self.BASE, None, 'b' * 40), ('/r/aaa', '/r/aaa/build/bootstrap/stage3/cinch'))

    def test_a_check_records_what_it_used_beside_the_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = pr.CHECK[pr.CHECK.index("printf '{{\"item\""):].format(BUNDLES=tmp, SEED='/c/tree/cinch')
            subprocess.run(['bash', '-c', f'N=0071 BASE={self.BASE} PIN=p; g() {{ echo "$2" | tr -d "^{{}}"; }}; G=g\n{script}'], check=True)
            got = json.loads(Path(tmp, '0071.json').read_text())
        self.assertEqual((got['item'], got['base'], got['compiler']), ('0071', self.BASE, '/c/tree/cinch'))
        self.assertEqual((got['commit'], got['compiler_commit']), ('pr/0071', 'pcommit'))


class Forget(unittest.TestCase):
    """The script that removes one record of a base, run here."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.own = Path(self.tmp.name) / 'pr-base-suites' / ('a' * 40 + '-own')
        self.own.mkdir(parents=True)
        for name in ('seed-corpus.failed', 'stage3@aaaaaaaaa-corpus.failed'):
            (self.own / name).write_text('a/one.cinch\n')

    def tearDown(self):
        self.tmp.cleanup()

    def forget(self, record):
        script = 'set -eu\n' + pr.FORGET.format(WORK=self.tmp.name, BASE='a' * 40, RECORD=record)
        return subprocess.run(['bash', '-c', script], capture_output=True, text=True, check=False)

    def test_the_record_named_goes_and_no_other(self):
        done = self.forget('seed-corpus.failed')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertRegex(done.stdout, r'which listed 1:\na/one.cinch')
        self.assertEqual([p.name for p in self.own.glob('*.failed')], ['stage3@aaaaaaaaa-corpus.failed'])

    def test_a_record_being_made_or_not_there_is_refused(self):
        with (self.own / 'seed-corpus.failed.lock').open('w') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            self.assertEqual(self.forget('seed-corpus.failed').returncode, 1)
        self.assertTrue((self.own / 'seed-corpus.failed').exists())
        self.assertIn('it has:', self.forget('seed-ffi.fails').stdout)

    def test_only_a_record_of_a_full_commit_can_be_named(self):
        for record, base in [('../x', 'a' * 40), ('wide', 'a' * 40), ('seed-corpus.failed.lock', 'a' * 40), ('seed-corpus.failed', 'aaaa')]:
            with self.subTest(record), self.assertRaises(SystemExit):
                pr.forget('vm', record, base)


class CheckLine(unittest.TestCase):
    """The line a check runs on the VM: the item into its inbox, then the unit, which takes the
    lane's lock (the runner's GUARD, tested there) and only then moves the inbox into INPUT."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.saved = getattr(pr, 'INPUT', None), getattr(pr, 'LANE_LOCK', None), getattr(pr, 'sandbox', None)
        pr.INPUT = str(self.root / 'pr-input-lane')
        pr.LANE_LOCK = str(self.root / 'pr-lane-lane.lock')
        pr.sandbox = SimpleNamespace(BUILD=['build'])
        self.calls = []

    def tearDown(self):
        pr.INPUT, pr.LANE_LOCK, pr.sandbox = self.saved
        self.tmp.cleanup()

    def unit(self, properties, script, **kw):
        self.calls.append((properties, script, kw))
        return f'echo unit; {script}'

    def test_a_check_seeding_from_the_base_asset_holds_its_lock_shared(self):
        pr.check_line(self.unit, '/w/in', 'check 0071', 'echo gates', reads=['/w/base-stage3/abc.lock'])
        _, _, kw = self.calls[0]
        self.assertEqual(kw['lock'], [(pr.LANE_LOCK, 'x', 'check 0071'), ('/w/base-stage3/abc.lock', 's', 'check 0071')])
        self.assertNotIn('slot', kw)

    def test_what_runs_a_whole_corpus_takes_a_build_slot(self):
        got = {(p, n): pr.takes_slot(p, n) for p in ('both', 'build', 'test', 'wide', 'merge') for n in ('0071', 'd02')}
        self.assertEqual([k for k, v in got.items() if not v], [('test', 'd02'), ('merge', '0071'), ('merge', 'd02')])

    def test_a_short_phase_runs_without_a_build_slot(self):
        pr.check_line(self.unit, '/w/in', 'check 0071', 'echo gates', slot=False)
        self.assertIs(self.calls[0][2]['slot'], False)

    def test_the_unit_takes_the_lanes_lock_exclusive_naming_the_check(self):
        pr.check_line(self.unit, '/w/pr-input-in-1-lane', 'check 0049 from here', 'echo gates')
        properties, script, kw = self.calls[0]
        self.assertEqual(properties, ['build'])
        self.assertEqual(kw, {'owned': True, 'lock': (pr.LANE_LOCK, 'x', 'check 0049 from here')})
        self.assertTrue(script.startswith(f'rm -rf {pr.INPUT} && mv /w/pr-input-in-1-lane {pr.INPUT}\n'))
        self.assertTrue(script.endswith('echo gates'))

    @unittest.skipIf(os.geteuid() == 0, 'root opens any file')
    def test_a_lock_file_the_unit_cannot_open_beside_the_input_is_not_in_its_way(self):
        old = Path(f'{pr.INPUT}.lock')
        old.write_text('')
        old.chmod(0)
        pr.check_line(self.unit, '/w/pr-input-in-1-lane', 'check', 'echo gates')
        path = self.calls[0][2]['lock'][0]
        take = 'exec {fd}>>"$1" && flock -n -x "$fd" && echo held'
        done = subprocess.run(['bash', '-c', take, 'guard', path], capture_output=True, text=True, check=False)
        self.assertEqual((done.returncode, done.stdout), (0, 'held\n'), done.stderr)
        refused = subprocess.run(['bash', '-c', take, 'guard', str(old)], capture_output=True, text=True, check=False)
        self.assertNotEqual(refused.returncode, 0)

    def test_the_unit_moves_the_inbox_into_the_lanes_input(self):
        inbox = self.root / 'pr-input-in-1-lane'
        (inbox / 'patches').mkdir(parents=True)
        Path(pr.INPUT, 'old').mkdir(parents=True)
        pr.check_line(self.unit, str(inbox), 'check', f'ls {pr.INPUT}')
        script = self.calls[0][1]
        done = subprocess.run(['bash', '-c', 'set -e\n' + script], capture_output=True, text=True, check=False)
        self.assertEqual((done.returncode, done.stdout.split()), (0, ['patches']), done.stderr)
        self.assertFalse(inbox.exists())

    def test_a_failed_send_removes_the_inbox_and_stops_before_the_unit(self):
        inbox = self.root / 'pr-input-in-1-lane'
        line = pr.check_line(self.unit, str(inbox), 'check', 'echo ran')
        line = line.replace('sudo -u cinch ', '')
        done = subprocess.run(['bash', '-c', line], input=b'not a tar', capture_output=True, check=False)
        self.assertEqual(done.returncode, 1)
        self.assertIn(b'could not send the item', done.stdout)
        self.assertNotIn(b'unit', done.stdout)
        self.assertFalse(inbox.exists())


@unittest.skipUnless(shutil.which('git'), 'needs git')
class ItemDate(unittest.TestCase):
    """item_date on a throwaway series checkout, and the commits a check makes with it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        self.saved, pr.REPO = pr.REPO, self.repo
        self.git(['init', '-q'])

    def tearDown(self):
        pr.REPO = self.saved
        self.tmp.cleanup()

    def git(self, words, date=None):
        env = {**os.environ, 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't',
               'GIT_COMMITTER_EMAIL': 't@t', **({'GIT_AUTHOR_DATE': date, 'GIT_COMMITTER_DATE': date} if date else {})}
        return subprocess.run(['git', '-C', str(self.repo), *words], capture_output=True, text=True, check=True,
                              env=env).stdout.strip()

    def commit(self, rel, text, date):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self.git(['add', '-A'])
        self.git(['commit', '-q', '-m', rel], date=date)

    def test_the_date_is_the_items_last_commit_and_ignores_other_files(self):
        self.commit('stage3/0099-x.patch', 'a', '2026-12-20T10:00:00-06:00')
        self.commit('tests/0099/case.cinch', 'b', '2026-12-21T10:00:00-06:00')
        self.commit('friction.md', 'c', '2026-12-22T10:00:00-06:00')
        patches, tests = pr.item('0099')
        self.assertEqual(pr.item_date(patches, tests), '2026-12-21T10:00:00-06:00')

    def test_a_change_to_the_item_moves_the_date(self):
        self.commit('main/0099-x.patch', 'a', '2026-12-20T10:00:00-06:00')
        self.commit('main/0099-x.patch', 'a2', '2026-12-23T10:00:00-06:00')
        self.assertEqual(pr.item_date(*pr.item('0099')), '2026-12-23T10:00:00-06:00')

    def test_an_uncommitted_item_has_no_fixed_date(self):
        self.commit('stage3/0099-x.patch', 'a', '2026-12-20T10:00:00-06:00')
        (self.repo / 'stage3/0099-x.patch').write_text('edited')
        self.assertEqual(pr.item_date(*pr.item('0099')), '')
        (self.repo / 'stage3/0098-y.patch').write_text('new')
        self.assertEqual(pr.item_date(*pr.item('0098')), '')

    def test_two_checks_with_the_fixed_date_make_the_same_commit(self):
        line = next(x for x in pr.CHECK.splitlines() if 'GIT_AUTHOR_DATE' in x)
        hashes = []
        for name in ('one', 'two'):
            work = self.repo / name
            script = (f'set -e\nDATE=2026-12-21T10:00:00-06:00\n{line}\nexport GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t '
                      f'GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t\ngit init -q {work}\ncd {work}\necho x > f\n'
                      'git add f\ngit commit -q -m item\nsleep 1\ngit rev-parse HEAD\n')
            hashes.append(subprocess.run(['bash', '-c', script], capture_output=True, text=True, check=True).stdout.strip())
        self.assertEqual(hashes[0], hashes[1])


# A stand-in for cargo: prints the result lines in $FAKE_ITEM, or in $FAKE_BASE for the base's
# worktree, and counts the base's runs in $FAKE_CALLS.
FAKE_CARGO = """#!/bin/sh
case "$*" in
  *-base/seed/Cargo.toml*) echo base >> "$FAKE_CALLS"; cat "$FAKE_BASE" ;;
  *) cat "$FAKE_ITEM" ;;
esac
grep -q FAILED "$FAKE_ITEM" && exit 101
exit 0
"""

# A stand-in for run-stage-targets.sh: writes OUT/SUITE.log from $FAKE_ITEM, or from $FAKE_BASE
# when run in the base's worktree, where it also records its arguments in $FAKE_CALLS.
FAKE_RUNNER = """#!/bin/sh
out=; for a in "$@"; do [ "$prev" = --out ] && out=$a; prev=$a; done
for t in "$@"; do :; done
mkdir -p "$out"
case "$PWD" in
  *-base) echo "base $*" >> "$FAKE_CALLS"; cp "$FAKE_BASE" "$out/$t.log" ;;
  *) cp "$FAKE_ITEM" "$out/$t.log" ;;
esac
"""


def corpus(total, *failing):
    """cinch_corpus' full run as cargo prints it: ok, or its one test failing with each failing case
    listed as `suite/case.cinch: outcome`."""
    if not failing:
        return 'test corpus_cases_hold_under_the_selected_frontend ... ok\ntest result: ok. 1 passed\n'
    cases = '\n'.join(f'{c}: exit 1: expected exit 0' for c in failing)
    return ('test corpus_cases_hold_under_the_selected_frontend ... FAILED\n\nfailures:\n\n'
            '---- corpus_cases_hold_under_the_selected_frontend stdout ----\n\nthread \'main\' panicked at '
            f'seed/tests/cinch_corpus.rs:180:5:\n{len(failing)} of {total} corpus cases failed:\n{cases}\n\n'
            'test result: FAILED. 1 passed; 1 failed\n')


def marked_corpus(*repaired):
    """A passing run of a corpus that holds marked cases, listing those that pass, as cargo prints it."""
    said = '\nThese cases pass now, so you can remove their `-- expect-broken: seed` line and its comment:\n' \
        + '\n'.join(repaired) + '\n' if repaired else ''
    return f'running 1 test\n{said}test corpus_cases_hold_under_the_selected_frontend ... ok\n\ntest result: ok. 1 passed; 0 failed\n'


def results(**tests):
    """cargo test's lines for `tests` (name=True for ok), with its summary line."""
    lines = [f'test {name} ... {"ok" if ok else "FAILED"}' for name, ok in tests.items()]
    return '\n'.join([*lines, 'test result: summary', ''])


@unittest.skipUnless(shutil.which('git') and shutil.which('comm'), 'needs git and comm')
class SuitesAgainstTheBase(unittest.TestCase):
    """SUITES_GATE run locally: a throwaway tree stands in for the check's, stubs for cargo and the
    Stage 3 runner."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.tree, self.logs, self.work, self.bin = root / 'tree', root / 'logs', root / 'work', root / 'bin'
        for d in (self.logs, self.work, self.bin, self.tree / 'seed/tests'):
            d.mkdir(parents=True)
        (self.tree / 'seed/tests/ffi.rs').write_text('')
        (self.tree / 'seed/Cargo.toml').write_text('')
        runner = self.tree / 'tooling/run-stage-targets.sh'
        runner.parent.mkdir()
        runner.write_text(FAKE_RUNNER)
        runner.chmod(0o755)
        git = ['git', '-C', str(self.tree), '-c', 'user.name=t', '-c', 'user.email=t@t']
        subprocess.run(['git', 'init', '-q', str(self.tree)], check=True)
        subprocess.run([*git, 'add', '-A'], check=True)
        subprocess.run([*git, 'commit', '-q', '-m', 'base'], check=True)
        self.base = subprocess.run([*git, 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
        cargo = self.bin / 'cargo'
        cargo.write_text(FAKE_CARGO)
        cargo.chmod(0o755)
        self.calls = root / 'calls'
        self.calls.write_text('')

    def tearDown(self):
        self.tmp.cleanup()

    def run_suites(self, suites, item, base='', step='suites', seed='/plain/stage3/cinch'):
        (self.logs / 'item.txt').write_text(item, errors='surrogateescape')
        (self.logs / 'base.txt').write_text(base, errors='surrogateescape')
        funcs = pr.SUITES_GATE.format(TREE=self.tree, LOGS=self.logs, WORK=self.work, SEED=seed)
        script = (f'G="git -C {self.tree}"\nBASE={self.base}\nSUITES="{suites}"\nSTO={self.tree}/build/stage-targets\n'
                  f'cd {self.tree}\n{funcs}{step}\n')
        env = {**os.environ, 'PATH': f'{self.bin}:{os.environ["PATH"]}', 'FAKE_ITEM': str(self.logs / 'item.txt'),
               'FAKE_BASE': str(self.logs / 'base.txt'), 'FAKE_CALLS': str(self.calls)}
        return subprocess.run(['bash', '-c', script], capture_output=True, text=True, env=env, check=False)

    def base_runs(self):
        return len(self.calls.read_text().splitlines())

    def test_tests_failing_on_the_base_too_pass_and_are_named(self):
        done = self.run_suites('ffi', results(a=False, b=False, c=True), results(a=False, b=False, c=True))
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('suite ffi (seed): failing on the base too: a b', done.stdout)

    def test_a_test_the_base_passes_fails_the_suite_by_name(self):
        done = self.run_suites('ffi', results(a=False, c=False), results(a=False, c=True))
        self.assertEqual(done.returncode, 1)
        self.assertIn('failing with the item, not on the base: c', done.stdout)

    def test_a_test_the_item_adds_must_pass(self):
        done = self.run_suites('ffi', results(a=False, added=False), results(a=False))
        self.assertEqual(done.returncode, 1)
        self.assertIn('not on the base: added', done.stdout)

    def test_a_suite_the_base_lacks_must_pass_whole_and_builds_no_base(self):
        (self.tree / 'seed/tests/fresh.rs').write_text('')
        done = self.run_suites('fresh', results(x=True, y=False))
        self.assertEqual(done.returncode, 1)
        self.assertIn('not on the base: y', done.stdout)
        self.assertEqual(self.base_runs(), 0)

    def test_a_base_result_another_check_is_making_is_waited_for_not_made_twice(self):
        own = self.work / 'pr-base-suites' / f'{self.base}-own'
        own.mkdir(parents=True)
        other = subprocess.Popen(['flock', '-x', f'{own}/seed-ffi.fails.lock', 'sh', '-c',
                                  f'echo up; sleep 1; echo a > {own}/seed-ffi.fails'], stdout=subprocess.PIPE)
        other.stdout.readline()
        done = self.run_suites('ffi', results(a=False, b=True), results(a=True, b=True))
        other.communicate()
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('failing on the base too: a', done.stdout)
        self.assertIn('waiting for another check', done.stderr)
        self.assertEqual(self.base_runs(), 0)

    def test_a_stage3_record_names_the_compiler_that_made_it(self):
        """A record another commit's compiler made is not read as the base's own."""
        done = self.run_suites('', '', step='PIN=$BASE; rec seed; rec stage3; PIN=$BASE~0; rec stage3')
        self.assertEqual(done.stdout.split(), ['seed', f'stage3@{self.base[:9]}', f'stage3@{self.base[:9]}'])
        own = [x for x in pr.SUITES_GATE.splitlines() + pr.NEW_TESTS_GATE.splitlines() if '$BASE-own/' in x and 'crate' not in x]
        self.assertEqual([x for x in own if '$(rec ' not in x], [])

    def test_the_base_tree_gets_a_copy_of_its_compilers_library(self):
        boot = self.tree.parent / 'plain' / 'bootstrap'
        for name, whole in (('key', True), ('half', False)):
            (boot / 'library-provider' / name).mkdir(parents=True)
            (boot / 'library-provider' / name / '.build.lock').write_text('')
            if whole:
                (boot / 'library-provider' / name / 'provider.json').write_text('{}')
        self.assertEqual(self.run_suites('', '', step='base_tree', seed=boot / 'stage3' / 'cinch').returncode, 0)
        got = self.tree.parent / 'tree-base' / 'build/bootstrap/library-provider'
        self.assertEqual([str(p.relative_to(got)) for p in got.rglob('*')], ['key', 'key/provider.json'])

    def test_the_base_runs_once_per_revision(self):
        self.run_suites('ffi', results(a=False), results(a=False))
        done = self.run_suites('ffi', results(a=False), results(a=True))
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.base_runs(), 1)

    def judge_corpus(self, kind, item, base=''):
        log = self.logs / f'corpus-{kind}-all.log'
        log.write_text(item, errors='surrogateescape')
        return self.run_suites('', item, base, step=f'judge_corpus {kind} {log}')

    def test_corpus_cases_failing_on_the_base_too_pass_and_are_counted(self):
        done = self.judge_corpus('seed', corpus(4000, 'a/one.cinch', 'b/two.cinch'),
                                 corpus(4000, 'a/one.cinch', 'b/two.cinch', 'c/three.cinch'))
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('corpus (seed): 2 cases failing on the base too', done.stdout)
        self.assertIn('corpus (seed): 2 of 4000 corpus cases failed', done.stdout)

    def test_a_corpus_case_the_base_passes_fails_the_gate_by_name(self):
        done = self.judge_corpus('stage3', corpus(4000, 'a/one.cinch', 'linking/all_programs.cinch'),
                                 corpus(4000, 'a/one.cinch'))
        self.assertEqual(done.returncode, 1)
        self.assertIn('corpus (stage3): failing with the item, not on the base: linking/all_programs.cinch',
                      done.stdout)
        self.assertRegex(self.calls.read_text(), r'--compiler /plain/stage3/cinch .* cinch_corpus\n')

    def mark(self, *cases, on='seed', text='-- expect: check\n'):
        """Writes `cases`, marked as known bugs of `on`, and commits them; the commit."""
        for case in cases:
            path = self.tree / 'seed/tests/cinch' / case
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + (f'-- expect-broken: {on}\n' if on else ''))
        git = ['git', '-C', str(self.tree), '-c', 'user.name=t', '-c', 'user.email=t@t']
        subprocess.run([*git, 'add', 'seed/tests/cinch'], check=True)
        subprocess.run([*git, 'commit', '-q', '-m', 'marks'], check=True)
        return subprocess.run([*git, 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()

    def test_known_bugs_the_base_marks_do_not_fail_the_item(self):
        self.base = self.mark('a/one.cinch', 'a/two.cinch')
        done = self.judge_corpus('seed', marked_corpus(), marked_corpus())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('2 cases failing on the base too', done.stdout)
        self.assertIn('every case held, 2 known bugs marked', done.stdout)
        [record] = (self.work / 'pr-base-suites').glob('*/seed-corpus.failed')
        self.assertEqual(record.read_text(), 'a/one.cinch\na/two.cinch\n')

    def test_a_case_newly_failing_shows_beside_the_marked_ones(self):
        self.base = self.mark('a/one.cinch')
        done = self.judge_corpus('seed', corpus(4000, 'b/new.cinch'), marked_corpus())
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn('failing with the item, not on the base: b/new.cinch', done.stdout)

    def test_an_item_that_breaks_a_marked_case_the_base_passes_fails(self):
        self.base = self.mark('a/one.cinch', 'a/two.cinch')
        done = self.judge_corpus('seed', marked_corpus(), marked_corpus('a/two.cinch'))
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn('not on the base: a/two.cinch', done.stdout)

    def test_a_new_mark_hides_no_failure_except_on_the_items_own_case(self):
        self.base = self.mark('a/one.cinch', on='')
        self.mark('a/one.cinch', 'a/own.cinch')
        done = self.judge_corpus('seed', marked_corpus(), corpus(4000))
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn('not on the base: a/one.cinch \n', done.stdout)
        self.assertIn("the item's own cases, marked broken: a/own.cinch", done.stdout)

    def test_an_item_that_repairs_a_marked_case_passes_and_says_so(self):
        self.base = self.mark('a/one.cinch', 'a/two.cinch')
        done = self.judge_corpus('seed', marked_corpus('a/one.cinch'), marked_corpus())
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('marked broken, and passing with the item: a/one.cinch', done.stdout)

    def test_a_mark_removed_without_a_repair_fails(self):
        self.base = self.mark('a/one.cinch')
        self.mark('a/one.cinch', on='')
        done = self.judge_corpus('seed', corpus(4000, 'a/one.cinch'), marked_corpus())
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn('though the item removes the mark: a/one.cinch', done.stdout)

    def test_a_mark_for_one_compiler_says_nothing_of_the_other(self):
        self.base = self.mark('a/one.cinch', on='seed')
        done = self.judge_corpus('stage3', marked_corpus(), marked_corpus())
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.base_runs(), 0)

    def test_a_whole_corpus_that_holds_needs_no_base(self):
        done = self.judge_corpus('seed', corpus(4000))
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('corpus (seed): every case held', done.stdout)
        self.assertEqual(self.base_runs(), 0)

    def test_the_base_corpus_runs_once_per_revision(self):
        self.judge_corpus('seed', corpus(4000, 'a/one.cinch'), corpus(4000, 'a/one.cinch'))
        done = self.judge_corpus('seed', corpus(4000, 'a/one.cinch'), corpus(4000))
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.base_runs(), 1)

    def test_a_failure_the_listed_cases_do_not_account_for_fails(self):
        one = corpus(4000, 'a/one.cinch')
        for log in ('test corpus_cases_hold_under_the_selected_frontend ... FAILED\ntest result: FAILED. 0 passed; 1 failed\n',
                    one.replace('1 of 4000', '2 of 4000'),
                    'test expectation_directives_parse ... FAILED\n' + one):
            with self.subTest(log=log):
                done = self.judge_corpus('seed', log, one)
                self.assertEqual(done.returncode, 1, done.stdout)
                self.assertRegex(done.stdout, 'otherwise than by the cases it lists|failing outside the corpus: expectation')

    def test_the_ignored_case_test_the_stage3_runner_includes_does_not_count(self):
        log = corpus(4000).replace('test result: ok. 1 passed', 'test one_corpus_case ... FAILED\n\nfailures:\n'
                                   '    one_corpus_case\n\ntest result: FAILED. 1 passed; 1 failed')
        done = self.judge_corpus('stage3', log)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('every case held', done.stdout)

    def base_records(self):
        return sorted(p.name for p in (self.work / 'pr-base-suites').glob('*/*') if not p.name.endswith('.lock'))

    def test_a_log_with_bytes_that_are_no_text_is_read_as_text(self):
        """A test may print a NUL or any other byte, for which grep calls the log binary and names nothing."""
        for odd in ('\0', '\udcff\udcfe'):
            with self.subTest(odd):
                both = odd + '\n' + corpus(9, 'a/one.cinch', 'b/two.cinch')
                done = self.judge_corpus('seed', both, both)
                self.assertEqual(done.returncode, 0, done.stdout)
                self.assertIn('2 cases failing on the base too', done.stdout)
                done = self.run_suites('ffi', odd + '\n' + results(a=False), odd + '\n' + results(a=True))
                self.assertEqual(done.returncode, 1, done.stdout)
                self.assertIn('not on the base: a', done.stdout)
                shutil.rmtree(self.work / 'pr-base-suites')

    def test_no_record_is_made_of_a_base_run_that_does_not_name_its_failures(self):
        mute = '31 of 4000 corpus cases failed:\ntest corpus_cases_hold ... FAILED\ntest result: FAILED. 0 passed; 1 failed\n'
        done = self.judge_corpus('seed', corpus(4000, 'a/one.cinch'), mute)
        self.assertEqual(done.returncode, 1)
        self.assertIn('no record is made of the base', done.stdout)
        [log] = self.base_records()
        self.assertRegex(log, r'^seed-corpus[.]failed[.]\w+[.]log$')
        self.assertEqual((self.work / 'pr-base-suites' / f'{self.base}-own' / log).read_text(), mute)

    def test_a_suite_that_counts_a_failure_it_does_not_name_fails_and_makes_no_record(self):
        mute = 'test a ... noise\nFAILED\ntest result: FAILED. 0 passed; 1 failed; 0 ignored\n'
        done = self.run_suites('ffi', mute)
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn('counts 1 failing tests and does not name them all', done.stdout)
        done = self.run_suites('ffi', results(a=False), mute)
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertEqual([x for x in self.base_records() if x.endswith('.fails')], [])

    def test_two_checks_never_share_a_file(self):
        """Every unit's shell may have the process id 1, so no name rests on it."""
        gates = pr.SUITES_GATE + pr.NEW_TESTS_GATE
        self.assertNotIn('$' * 2, gates)
        got = self.run_suites('', '', step=f'own {self.work}/x; own {self.work}/x').stdout.split()
        self.assertEqual(len(set(got)), 2)

    def test_a_corpus_that_did_not_run_fails(self):
        done = self.judge_corpus('seed', 'error: could not compile `cinch`\n')
        self.assertEqual(done.returncode, 1)
        self.assertIn('the corpus did not run (seed)', done.stdout)

    def test_a_corpus_case_the_base_passes_shows_in_any_suite(self):
        for step in ('suites', 'suites3'):
            two, one = corpus(9, 'lattice/a.cinch', 'lattice/b.cinch'), corpus(9, 'lattice/a.cinch')
            done = self.run_suites('ffi', two, one, step=step)
            self.assertEqual(done.returncode, 1, done.stdout)
            self.assertIn('failing with the item, not on the base: lattice/b.cinch', done.stdout)
            self.assertEqual(self.run_suites('ffi', one, one, step=step).returncode, 0)

    def test_a_suite_that_passes_whole_needs_no_base(self):
        done = self.run_suites('ffi', results(a=True, b=True))
        self.assertEqual(done.returncode, 0)
        self.assertIn('suite ffi (seed): 2 passed', done.stdout)
        self.assertEqual(self.base_runs(), 0)

    def test_a_suite_that_does_not_build_fails(self):
        done = self.run_suites('ffi', 'error[E0425]: cannot find value\n')
        self.assertEqual(done.returncode, 1)
        self.assertIn('suite ffi did not run (seed)', done.stdout)


    def test_stage3_tests_failing_on_the_base_too_pass_and_are_named(self):
        done = self.run_suites('ffi', results(a=False, b=True), results(a=False, b=True), step='suites3')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('suite ffi (stage3): failing on the base too: a', done.stdout)
        self.assertIn('--compiler /plain/stage3/cinch', self.calls.read_text())

    def test_stage3_a_test_the_base_passes_fails_the_suite(self):
        done = self.run_suites('ffi', results(a=False, b=False), results(a=False, b=True), step='suites3')
        self.assertEqual(done.returncode, 1)
        self.assertIn('suite ffi (stage3): failing with the item, not on the base: b', done.stdout)

    def test_stage3_and_seed_base_results_are_kept_apart(self):
        self.run_suites('ffi', results(a=False), results(a=False))
        done = self.run_suites('ffi', results(a=False), results(a=True), step='suites3')
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertEqual(self.base_runs(), 2)

    def test_each_suites_whole_output_is_kept_in_the_logs(self):
        item = results(a=False, b=True) + 'thread b panicked: expected exit 71, got 1\n'
        self.run_suites('ffi', item, results(a=False, b=True), step='suites3')
        self.run_suites('ffi', item, results(a=False, b=True))
        for kind in ('seed', 'stage3'):
            self.assertIn('expected exit 71, got 1', (self.logs / f'suite-{kind}-ffi.log').read_text())

    def test_stage3_keeps_its_log_after_the_build_tree_goes(self):
        self.run_suites('ffi', results(a=True), step='suites3')
        shutil.rmtree(self.tree / 'build')
        self.assertIn('test a ... ok', (self.logs / 'suite-stage3-ffi.log').read_text())

    def test_a_suite_that_leaves_no_log_shows_none_from_an_earlier_check(self):
        self.run_suites('ffi', results(a=True, stale=True), step='suites3')
        (self.tree / 'tooling/run-stage-targets.sh').write_text('#!/bin/sh\necho refusing\nexit 2\n')
        done = self.run_suites('ffi', results(a=True), step='suites3')
        self.assertEqual(done.returncode, 1)
        self.assertNotIn('stale', done.stdout)
        self.assertFalse((self.logs / 'suite-stage3-ffi.log').exists())

    def test_stage3_a_suite_with_no_log_fails(self):
        (self.tree / 'tooling/run-stage-targets.sh').write_text('#!/bin/sh\necho refusing\nexit 2\n')
        done = self.run_suites('ffi', results(a=True), step='suites3')
        self.assertEqual(done.returncode, 1)
        self.assertIn('suite ffi did not run (stage3)', done.stdout)


# Stand-ins for the new-tests gate's base runs. cargo, in the base's worktree: a corpus case
# fails when its file name is in $FAKE_SEED_FAIL; a suite prints $FAKE_SEED_SUITE. The runner,
# committed in the base: a case fails when named in $FAKE_S3_FAIL; a suite's log is $FAKE_S3_SUITE.
# Each base run appends a line to $FAKE_CALLS.
NEW_CARGO = """#!/bin/sh
CASE=one_corpus_case GIVEN=$CINCH_CORPUS_CASE
grep -q '"CINCH_CORPUS_CASE"' "$FAKE_CORPUS_RS" || { CASE=corpus_cases_hold_under_the_selected_frontend GIVEN=$CORPUS_CASE; }
case " $* " in *" $CASE "*) RAN=1;; *) RAN=0;; esac
echo "seed $*" >> "$FAKE_CALLS"
case "$*" in
  *cinch_corpus*)
    case " $FAKE_SEED_FAIL " in *" $(basename "$GIVEN") "*)
      echo "test $CASE ... FAILED"; echo "test result: FAILED. 0 passed; 1 failed"; exit 101;; esac
    echo "test $CASE ... ok"; echo "test result: ok. $RAN passed; 0 failed"; exit 0;;
  *runtime/Cargo.toml*)
    case "$*" in *-base/*) out="$FAKE_CRATE_BASE";; *) out="$FAKE_CRATE_ITEM";; esac
    cat "$out"; grep -q FAILED "$out" && exit 101; exit 0;;
  *) cat "$FAKE_SEED_SUITE"; grep -q FAILED "$FAKE_SEED_SUITE" && exit 101; exit 0;;
esac
"""
NEW_RUNNER = """#!/bin/sh
CASE=one_corpus_case GIVEN=$CINCH_CORPUS_CASE
grep -q '"CINCH_CORPUS_CASE"' "$FAKE_CORPUS_RS" || { CASE=corpus_cases_hold_under_the_selected_frontend GIVEN=$CORPUS_CASE; }
case " $* " in *" $CASE "*) RAN=1;; *) RAN=0;; esac
echo "stage3 $*" >> "$FAKE_CALLS"
case " $* " in *" --allow-dirty "*) ;; *)
  [ -z "$(git status --porcelain)" ] || { echo "refusing to measure a dirty tree"; exit 2; };; esac
out=; for a in "$@"; do [ "$prev" = --out ] && out=$a; prev=$a; done
for t in "$@"; do :; done
mkdir -p "$out"
if [ "$t" = cinch_corpus ]; then
  case " $FAKE_S3_FAIL " in *" $(basename "$GIVEN") "*)
    printf 'test one ... FAILED\\ntest result: FAILED. 0 passed; 1 failed\\n' > "$out/cinch_corpus.log"; exit 1;; esac
  printf "test one ... ok\\ntest result: ok. $RAN passed; 0 failed\\n" > "$out/cinch_corpus.log"; exit 0
fi
cp "$FAKE_S3_SUITE" "$out/$t.log"
"""
BASE_SUITE = """#[test]
fn old_one() {
    assert!(true);
}
"""
ITEM_SUITE = """#[test]
fn old_one() {
    assert!(1 == 1);
}

fn helper() -> u8 {
    0
}

#[test]
fn reads_attributes() {
    helper();
}

// passes on base: the refusal holds today; kept so it keeps holding
#[test]
fn refuses_unsized() {}

#[test]
#[ignore]
pub fn slow_one() {}
"""


class GateTree:
    """NEW_TESTS_GATE run locally on a two-commit tree: the base, and an item that adds a corpus
    case and #[test] fns, with stand-ins for cargo and the base's Stage 3 runner."""

    CORPUS_RS = 'const CASE_ENV: &str = "CINCH_CORPUS_CASE";\n'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.tree, self.logs, self.work, self.bin = root / 'tree', root / 'logs', root / 'work', root / 'bin'
        for d in (self.logs, self.work, self.bin, self.tree / 'seed/tests/cinch', self.tree / 'tooling'):
            d.mkdir(parents=True)
        (self.tree / 'seed/Cargo.toml').write_text('')
        (self.tree / 'seed/tests/ffi.rs').write_text(BASE_SUITE)
        (self.tree / 'seed/tests/cinch/.keep').write_text('')
        (self.tree / 'seed/tests/cinch_corpus.rs').write_text(self.CORPUS_RS)
        runner = self.tree / 'tooling/run-stage-targets.sh'
        runner.write_text(NEW_RUNNER)
        runner.chmod(0o755)
        self.git('init', '-q')
        self.commit('base')
        self.base = self.git('rev-parse', 'HEAD')
        (self.tree / 'seed/tests/ffi.rs').write_text(ITEM_SUITE)
        (self.tree / 'seed/tests/cinch/attrs.cinch').write_text('-- expect: exit 0\nmain: Int\nmain = 0\n')
        self.commit('item')
        cargo = self.bin / 'cargo'
        cargo.write_text(NEW_CARGO)
        cargo.chmod(0o755)
        self.calls = root / 'calls'
        self.calls.write_text('')
        self.seed_suite, self.s3_suite = root / 'seed-suite', root / 's3-suite'

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.tree), '-c', 'user.name=t', '-c', 'user.email=t@t', *args],
                              capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, message):
        self.git('add', '-A')
        self.git('commit', '-q', '-m', message)

    def run_gate(self, seed_fail='', s3_fail='', seed_suite='', s3_suite='', step='new_tests', crate_base='',
                 crate_item=''):
        self.seed_suite.write_text(seed_suite)
        self.s3_suite.write_text(s3_suite)
        crate_base_f, crate_item_f = self.seed_suite.with_name('crate-base'), self.seed_suite.with_name('crate-item')
        crate_base_f.write_text(crate_base)
        crate_item_f.write_text(crate_item)
        funcs = (pr.SUITES_GATE + pr.NEW_TESTS_GATE).format(TREE=self.tree, LOGS=self.logs, WORK=self.work,
                                                            SEED='/plain/stage3/cinch')
        script = (f'G="git -c safe.directory=* -C {self.tree}"\nBASE={self.base}\ncd {self.tree}\n'
                  "CASES=$($G diff --name-only --diff-filter=A $BASE -- 'seed/tests/cinch/*.cinch' "
                  "| xargs -r grep -l '^-- expect:' || true)\n"
                  "SUITES=$($G diff --name-only $BASE -- 'seed/tests/*.rs' | xargs -r -n1 basename | sed 's/[.]rs$//')\n"
                  f'{funcs}CRATES=$(crate_tests)\n{step}\n')
        env = {**os.environ, 'PATH': f'{self.bin}:{os.environ["PATH"]}', 'FAKE_CALLS': str(self.calls),
               'FAKE_CORPUS_RS': str(self.tree / 'seed/tests/cinch_corpus.rs'), 'FAKE_SEED_FAIL': seed_fail, 'FAKE_S3_FAIL': s3_fail, 'FAKE_SEED_SUITE': str(self.seed_suite),
               'FAKE_S3_SUITE': str(self.s3_suite), 'FAKE_CRATE_BASE': str(crate_base_f),
               'FAKE_CRATE_ITEM': str(crate_item_f)}
        return subprocess.run(['bash', '-c', script], capture_output=True, text=True, env=env, check=False)

    def base_runs(self):
        return len(self.calls.read_text().splitlines())


@unittest.skipUnless(shutil.which('git') and shutil.which('sha256sum'), 'needs git and sha256sum')
class NewTestsFailOnTheBase(GateTree, unittest.TestCase):
    """The new-tests gate over corpus cases and the seed's suites."""

    def test_the_new_rust_tests_are_the_added_fns_under_a_test_attribute_with_their_reasons(self):
        done = self.run_gate(step='new_rust seed/tests/ffi.rs')
        self.assertEqual(done.stdout.splitlines(), ['reads_attributes\t',
                                                    'refuses_unsized\tthe refusal holds today; kept so it keeps holding',
                                                    'slow_one\t'])

    def test_each_new_test_failing_on_one_compiler_passes_and_says_where(self):
        done = self.run_gate(s3_fail='attrs.cinch', seed_suite=results(reads_attributes=False, slow_one=False),
                             s3_suite=results(slow_one=True))
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('new test seed/tests/cinch/attrs.cinch: fails on the base on stage3', done.stdout)
        self.assertIn('new test ffi::reads_attributes: fails on the base on seed', done.stdout)
        self.assertIn('new test ffi::refuses_unsized: passes on the base on both, as it says: the refusal holds today',
                      done.stdout)
        self.assertIn('--compiler /plain/stage3/cinch', self.calls.read_text())

    def test_a_new_test_passing_on_both_fails_the_gate_by_name(self):
        done = self.run_gate(seed_fail='attrs.cinch', seed_suite=results(reads_attributes=False),
                             s3_suite=results(reads_attributes=True))
        self.assertEqual(done.returncode, 1)
        self.assertIn('new test ffi::slow_one: passes on the base on both compilers, so it does not test the item',
                      done.stdout)
        self.assertNotIn('reads_attributes: passes', done.stdout)

    def test_a_new_case_passing_on_both_fails_unless_it_says_why(self):
        suites = {'seed_suite': results(reads_attributes=False, slow_one=False), 's3_suite': results()}
        done = self.run_gate(**suites)
        self.assertEqual(done.returncode, 1)
        self.assertIn('new test seed/tests/cinch/attrs.cinch: passes on the base on both compilers', done.stdout)
        (self.tree / 'seed/tests/cinch/attrs.cinch').write_text(
            '-- expect: exit 0\n-- passes on base: new surface the base already covers\nmain: Int\nmain = 0\n')
        self.commit('reason')
        done = self.run_gate(**suites)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('as it says: new surface the base already covers', done.stdout)

    def test_a_suite_that_does_not_build_on_the_base_fails_there(self):
        done = self.run_gate(seed_fail='attrs.cinch', seed_suite='error: could not compile `seed`\n',
                             s3_suite=results())
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('new test ffi::slow_one: fails on the base on seed', done.stdout)

    def test_a_base_run_that_does_not_run_fails_the_gate(self):
        done = self.run_gate(seed_fail='attrs.cinch', seed_suite='killed\n', s3_suite=results())
        self.assertEqual(done.returncode, 1)
        self.assertIn('suite ffi did not run on the base (seed)', done.stdout)

    def test_the_base_results_are_kept_and_the_base_gets_back_its_own_tests(self):
        kw = {'s3_fail': 'attrs.cinch', 'seed_suite': results(reads_attributes=False, slow_one=False),
              's3_suite': results()}
        self.run_gate(**kw)
        first = self.base_runs()
        done = self.run_gate(**kw)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(self.base_runs(), first)
        base = Path(f'{self.tree}-base')
        self.assertEqual((base / 'seed/tests/ffi.rs').read_text(), BASE_SUITE)
        self.assertFalse((base / 'seed/tests/cinch/attrs.cinch').exists())

    def test_the_gate_leaves_the_callers_variables_alone(self):
        done = self.run_gate(s3_fail='attrs.cinch', seed_suite=results(reads_attributes=False, slow_one=False),
                             s3_suite=results(), step='name=mine; s=7; new_tests; echo "after: $name $s"')
        self.assertIn('after: mine 7', done.stdout)

    def test_the_gate_runs_in_the_check_after_the_suites(self):
        text = pr.CHECK
        self.assertLess(text.index('gate suites-stage3 suites3'), text.index('gate new-tests-fail-on-base new_tests'))


@unittest.skipUnless(shutil.which('git'), 'needs git')
class LibraryArtifact(unittest.TestCase):
    """CHECK's base-artifact step and the bootstrap gate after it, run on a throwaway repository
    with a stub `gate` and a stub builder; the Stage 3 gates read from the script's text."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.repo, self.logs = root / 'tree', root / 'logs'
        self.logs.mkdir()
        self.git = ['git', '-C', str(self.repo), '-c', 'user.name=t', '-c', 'user.email=t@t']
        subprocess.run(['git', 'init', '-q', str(self.repo)], check=True)
        builder = self.repo / 'tooling/build_base_artifact.sh'
        builder.parent.mkdir()
        builder.write_text('#!/bin/sh\necho building\necho "$2/provider.json"\n')
        builder.chmod(0o755)
        subprocess.run([*self.git, 'add', '-A'], check=True)
        subprocess.run([*self.git, 'commit', '-q', '-m', 'base'], check=True)
        self.base = subprocess.run([*self.git, 'rev-parse', 'HEAD'], capture_output=True, text=True,
                                   check=True).stdout.strip()
        lines = pr.CHECK.splitlines()
        start = next(i for i, x in enumerate(lines) if x == 'LIBART=')
        end = next(i for i, x in enumerate(lines) if x.startswith('gate bootstrap-check'))
        # The build phase's closing `fi` follows the gate.
        self.step = '\n'.join(lines[start:end + 2]).replace('{{', '{').replace('}}', '}')

    def tearDown(self):
        self.tmp.cleanup()

    def run_item(self, path):
        f = self.repo / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text('changed\n')
        subprocess.run([*self.git, 'add', '-A'], check=True)
        subprocess.run([*self.git, 'commit', '-q', '-m', 'item'], check=True)
        step = self.step.replace('{TREE}', str(self.repo)).replace('{LOGS}', str(self.logs)).replace(
            '{SEED}', '/plain/stage3/cinch')
        gate = ('gate() { name=$1; shift; echo "gate $name $*"; '
                'if [ $name = base-artifact ]; then "$@" > ' + str(self.logs) + '/$name.log; fi; }\n')
        script = f'G="git -C {self.repo}"\nBASE={self.base}\nPHASE=both\nJOBS=3\ncd {self.repo}\n{gate}{step}\n'
        return subprocess.run(['bash', '-c', script], capture_output=True, text=True, check=True).stdout

    def test_a_library_item_builds_the_artifact_and_bootstrap_reads_it(self):
        out = self.run_item('packages/stdlib/data/bytes.cinch')
        receipt = f'{self.repo}/build/pr-base-artifact/provider.json'
        self.assertIn('gate base-artifact', out)
        self.assertIn(f'--seed-stage3 /plain/stage3/cinch --library-artifact {receipt} check', out)

    def test_a_runtime_item_builds_the_artifact(self):
        self.assertIn('--library-artifact', self.run_item('seed/runtime/src/small.rs'))

    def test_a_compiler_item_builds_none_and_bootstrap_reads_the_pin(self):
        out = self.run_item('compiler/cinch/runtime-ir/array.cinch')
        self.assertNotIn('base-artifact', out)
        self.assertIn('--seed-stage3 /plain/stage3/cinch check', out)

    def test_every_stage3_gate_of_the_item_reads_the_artifact_and_the_base_run_does_not(self):
        for text in (pr.CHECK, pr.SUITES_GATE):
            for line in text.splitlines():
                if 'run-stage-targets.sh --stage 3' not in line:
                    continue
                if '{TREE}-base' in line:
                    self.assertNotIn('LIBART', line)
                else:
                    self.assertIn('${{LIBART:+--library-artifact $LIBART}}', line)


class MergeGate(unittest.TestCase):
    """The merge gate on a throwaway repository: an item on an old base, a main that moved on, and
    upstream's ci/run.sh standing in for every quick step (cargo is a stub that passes)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'logs').mkdir()
        (self.root / 'bin').mkdir()
        cargo = self.root / 'bin' / 'cargo'
        cargo.write_text('#!/bin/sh\nexit 0\n')
        cargo.chmod(0o755)
        self.watch = self.root / 'watch'
        self.watch.mkdir()
        self.git(self.watch, 'init', '-q', '-b', 'main')
        # The layout step refuses a compiler file over four lines.
        self.commit(self.watch, {'ci/run.sh': '[ $1 != layout ] || [ $(wc -l < f) -le 4 ] || { echo "f: too long"; exit 1; }\n',
                                 'f': 'a\nb\nc\n', 'g': 'g\n', 'pins/a.lock': '1\n',
                                 'tooling/integration-train.sh': 'MAIN_ONLY_FILES=(\n  "pins/b.lock"\n  "pins/a.lock"\n)\n'})
        self.git(self.root, 'clone', '-q', str(self.watch), 'item')
        self.item = self.root / 'item'
        self.git(self.item, 'checkout', '-q', '-b', 'pr/0001')

    def git(self, where, *args):
        return subprocess.run(['git', '-C', str(where), '-c', 'user.name=t', '-c', 'user.email=t@t', *args],
                              check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, where, files):
        for name, text in files.items():
            (where / name).parent.mkdir(exist_ok=True)
            (where / name).write_text(text)
        self.git(where, 'add', '-A')
        self.git(where, 'commit', '-q', '-m', 'c')
        return self.git(where, 'rev-parse', 'HEAD')

    def run_gate(self, newest=''):
        script = (f'G=git; N=0001; BASE_MAIN=main; NEWEST={newest}\n'
                  + pr.MERGE_GATE.format(TREE=self.item, WATCH=self.watch, LOGS=self.root / 'logs', BUNDLES=self.root / 'pr-bundles-lane', INPUT=self.root) + 'merged\n')
        env = {**os.environ, 'PATH': f'{self.root / "bin"}:{os.environ["PATH"]}', 'GIT_COMMITTER_NAME': 't',
               'GIT_COMMITTER_EMAIL': 't@t', 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t'}
        return subprocess.run(['bash', '-c', script], capture_output=True, text=True, env=env, check=False)

    def test_a_file_too_long_only_once_merged_fails_and_main_alone_passes(self):
        self.commit(self.item, {'f': '1\na\nb\nc\n'})
        self.assertEqual(self.run_gate().returncode, 0)
        self.commit(self.watch, {'f': 'a\nb\nc\nd\n'})
        done = self.run_gate()
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn('FAILED layout', done.stdout)
        self.assertIn('f: too long', done.stdout)
        self.assertIn('layout passes on upstream main alone', done.stdout)

    def test_a_step_main_fails_by_itself_is_named_so(self):
        self.commit(self.item, {'g': 'h\n'})
        self.commit(self.watch, {'f': 'a\nb\nc\nd\ne\n'})
        done = self.run_gate()
        self.assertEqual(done.returncode, 1)
        self.assertIn('layout FAILS on upstream main alone too', done.stdout)

    def test_a_conflict_fails_and_names_the_file(self):
        self.commit(self.item, {'f': 'x\n'})
        self.commit(self.watch, {'f': 'y\n'})
        done = self.run_gate()
        self.assertEqual(done.returncode, 1)
        self.assertIn('CONFLICT with upstream main in:\nf', done.stdout)

    def test_a_newer_main_the_vm_lacks_fails_and_one_it_holds_is_used(self):
        self.commit(self.item, {'g': 'h\n'})
        done = self.run_gate('1' * 40)
        self.assertEqual(done.returncode, 1)
        self.assertIn('lacks upstream main', done.stdout)
        self.git(self.watch, 'checkout', '-q', '-b', 'later')
        newer = self.commit(self.watch, {'f': 'later\n'})
        self.assertIn(newer[:7], self.run_gate(newer).stdout)

    def test_a_main_only_file_fails_by_the_trains_own_list(self):
        self.commit(self.item, {'pins/a.lock': '2\n'})
        done = self.run_gate()
        self.assertEqual(done.returncode, 1)
        self.assertIn('MAIN-ONLY pins/a.lock', done.stdout)

    def test_a_train_without_the_list_fails_rather_than_pass_everything(self):
        self.commit(self.watch, {'tooling/integration-train.sh': 'other\n'})
        self.commit(self.item, {'g': 'h\n'})
        done = self.run_gate()
        self.assertEqual(done.returncode, 1)
        self.assertIn('no MAIN_ONLY_FILES', done.stdout)

    def test_the_last_whole_check_is_set_against_main_as_it_is_now(self):
        self.commit(self.item, {'f': '1\na\nb\nc\n'})
        self.assertIn('last whole check: none on this VM', self.run_gate().stdout)
        (self.root / 'pr-bundles-other').mkdir()
        self.git(self.item, 'bundle', 'create', '-q', str(self.root / 'pr-bundles-other' / '0001.bundle'), 'main..pr/0001')
        done = self.run_gate()
        self.assertIn('the same change as this one\n  main has not moved since', done.stdout)
        self.commit(self.watch, {'f': 'a\nb\nc2\n', 'g': 'i\n'})
        done = self.run_gate()
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('main has moved 1 commits since; files both changed: f\n', done.stdout)
        self.commit(self.item, {'g2': 'x\n'})
        self.assertIn('STALE: a different change', self.run_gate().stdout)

    def test_the_check_runs_it_before_it_builds_and_the_merge_step_stops_there(self):
        order = [pr.CHECK.index(x) for x in ('gate merge merged', 'if [ "$PHASE" = merge ]; then exit 0', '@TAKE@', 'gate bootstrap-check')]
        self.assertEqual(order, sorted(order))


class FlakyReport(unittest.TestCase):
    """The text-file-busy report keeps each run's counts, and never fails a check, whether its
    program runs or not."""

    def report(self, program):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'text_file_busy.rs').write_text('')
            bin_ = root / 'bin'
            bin_.mkdir()
            (bin_ / 'rustc').write_text('#!/bin/sh\nfor o; do last=$out; out=$o; [ "$last" != -o ] || t=$o; done\n'
                                        f"cat > $t <<'END'\n#!/bin/sh\n{program}\nEND\nchmod 755 $t\n")
            (bin_ / 'rustc').chmod(0o755)
            script = 'set -e\nN=0001\n' + pr.FLAKY_REPORT.format(BUNDLES=root / 'pr-bundles', INPUT=root) + 'flaky_report || true\necho after\n'
            done = subprocess.run(['bash', '-c', script], capture_output=True, text=True,
                                  env={**os.environ, 'PATH': f'{bin_}:{os.environ["PATH"]}'})
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn('after', done.stdout)
            return done.stdout, (root / 'text-file-busy.txt').read_text()

    def test_keeps_each_variants_count(self):
        _, kept = self.report('echo "text-file-busy alone: 0 of 100 starts refused, held (9 ms)"\n'
                              'echo "text-file-busy by-child: 2 of 100 starts refused, held (9 ms)"')
        self.assertRegex(kept, r'^run \S+ \S+ 0001 alone 0/100 by-child 2/100\n$')

    def test_a_failing_variant_fails_no_check(self):
        out, kept = self.report('exit 1')
        self.assertIn('must hold failed', out)
        self.assertRegex(kept, r'^run \S+ \S+ 0001\n$')


class Carry(unittest.TestCase):
    """The merge tree carries our repair of the racing test where it applies, and goes on without it
    where it does not."""

    def carry(self, content):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            git = 'git -c user.name=t -c user.email=t@t'
            text = pr.MERGE_GATE
            body = text[text.index('carry() {{'):text.index('merged() (')].format(INPUT=root)
            script = f"""set -e
cd {root}; git init -q r; cd r; G="{git}"
echo one > f; $G add f; $G commit -q -m a; echo two > f; $G diff > ../0091.patch; $G checkout -q f
echo {content} > f; $G commit -q -a -m b || true
{body}
carry; cat f; $G status --porcelain"""
            return subprocess.run(['bash', '-c', script], capture_output=True, text=True, check=True).stdout.splitlines()

    def test_applies(self):
        self.assertEqual(self.carry('one')[-2:], ['with our 0091 in the test tree', 'two'])

    def test_the_result_line_says_so(self):
        body = pr.CHECK[pr.CHECK.index('carried() {{'):]
        with tempfile.TemporaryDirectory() as d:
            script = 'hung() { :; }\n' + body[:body.index('\n}}\n') + 4].format(LOGS=d) + (
                'gate merge echo with our 0091 in the test tree\ngate merge echo without our 0091\ngate corpus echo with our 0091')
            out = subprocess.run(['bash', '-c', script], capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertRegex(out[0], r'^PASS merge \(\d+ s\), with our 0091 in the test tree$')
        self.assertRegex(out[1], r'^PASS merge \(\d+ s\)$')
        self.assertRegex(out[2], r'^PASS corpus \(\d+ s\)$')

    def test_goes_on_where_it_does_not_apply(self):
        self.assertEqual(self.carry('three')[-1], 'three')


class CacheWiring(unittest.TestCase):
    """Where a check takes the shared cache and sweeps it. The take and the sweep are the
    runner's (sandbox.CACHE_TAKE, CACHE_SWEEP, tested there under real flock); stand-ins here
    show where they run."""

    SANDBOX = SimpleNamespace(CACHE_TAKE='echo "take {CACHE}"',
                              CACHE_SWEEP='echo "sweep {CACHE} cap {CACHE_GB}"; {GC}')
    STAGE3 = SimpleNamespace(CACHE_GB=6)

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.tree = self.root / 'cinch-pr-lane'
        (self.tree / 'tooling').mkdir(parents=True)
        (self.tree / 'build').mkdir()
        gc = self.tree / 'tooling' / 'bootstrap.sh'
        gc.write_text(f'#!/bin/sh\n[ -d {self.tree}/build ] && echo "gc ran, build outputs still there"\n')
        gc.chmod(0o755)

    def tearDown(self):
        shutil.rmtree(self.root)

    def rendered(self):
        return pr.with_cache(pr.CHECK, self.SANDBOX, self.STAGE3)

    def end(self, body, keep=0, phase='both'):
        """A check whose gates are `body`, run from its tree, beside what must outlive it."""
        for name in ('cinch-pr-lane-base', 'cinch-pr-lane-base-target', 'cinch-pr-lane2', 'logs'):
            (self.root / name).mkdir()
        head = f'PHASE={phase}\nKEEP={keep}\n' + self.rendered().split('BASE=', 1)[0]
        script = head.format(TREE=self.tree, INPUT=self.root / 'input', CACHE=self.root / 'cache', CACHE_GB=6)
        done = subprocess.run(['bash', '-c', f'{script}cd {self.tree}\n{body}\n'], capture_output=True, text=True, check=False)
        return done, sorted(p.name for p in self.root.iterdir())

    def test_a_failed_check_still_sweeps_before_its_trees_go(self):
        done, left = self.end('false')
        self.assertEqual((done.returncode, done.stderr), (1, ''))
        self.assertIn(f'sweep {self.root}/cache cap 6', done.stdout)
        self.assertIn('gc ran, build outputs still there', done.stdout)
        self.assertEqual(left, ['cinch-pr-lane2', 'logs'])

    def test_a_passed_check_leaves_no_tree(self):
        done, left = self.end('true')
        self.assertEqual((done.returncode, left), (0, ['cinch-pr-lane2', 'logs']))

    def test_a_kept_check_and_a_finished_build_phase_leave_their_trees(self):
        every = ['cinch-pr-lane', 'cinch-pr-lane-base', 'cinch-pr-lane-base-target', 'cinch-pr-lane2', 'logs']
        self.assertEqual(self.end('false', keep=1)[1], every)
        for name in every[1:]:
            (self.root / name).rmdir()
        self.assertEqual(self.end('KEEP=1', phase='build')[1], every)

    def test_the_cache_is_taken_before_the_disk_check_and_the_gates(self):
        text = self.rendered()
        self.assertLess(text.index('echo "take {CACHE}"'), text.index('free=$(df'))
        self.assertNotIn('@TAKE@', text)
        self.assertNotIn('@SWEEP@', text)
        self.assertNotRegex(pr.CHECK, r'exec 9>[^&]')


class Trailer(unittest.TestCase):
    """with_trailer: an agent co-author line in a patch file never reaches a commit, and
    conf.PR's trailer, when it is not empty, ends the message."""

    def setUp(self):
        self.saved = getattr(pr, 'conf', None)

    def tearDown(self):
        pr.conf = self.saved

    def test_an_empty_trailer_adds_nothing_and_drops_an_agent_line(self):
        pr.conf = SimpleNamespace(PR={'trailer': ''})
        text = 'Subject\n\nBody.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n'
        self.assertEqual(pr.with_trailer(text), 'Subject\n\nBody.\n')

    def test_a_trailer_joins_the_last_trailer_block(self):
        pr.conf = SimpleNamespace(PR={'trailer': 'Signed-off-by: A <a@a>'})
        text = 'Subject\n\nBody.\n\nReviewed-by: B <b@b>\nCo-Authored-By: Claude X <noreply@anthropic.com>\n'
        self.assertEqual(pr.with_trailer(text),
                         'Subject\n\nBody.\n\nReviewed-by: B <b@b>\nSigned-off-by: A <a@a>\n')


CRATE_TEST = """// passes on base: the plain free already runs it
#[test]
fn plain_free_reclaims() {}

#[test]
fn fast_free_runs_the_reclaimer() {}
"""


@unittest.skipUnless(shutil.which('git') and shutil.which('sha256sum'), 'needs git and sha256sum')
class NewTestsThroughTheNewHook(NewTestsFailOnTheBase):
    """The same gate on a base whose corpus test runs one case by CORPUS_CASE, through its main test."""
    CORPUS_RS = 'const CASE_ENV: &str = "CORPUS_CASE";\n'

    def test_a_single_case_run_that_ran_no_test_is_no_pass(self):
        gate = pr.NEW_TESTS_GATE
        try:
            pr.NEW_TESTS_GATE = gate.replace('one_case {TREE}-base', 'CASE_ENV=CINCH_CORPUS_CASE CASE_TEST=one_corpus_case')
            done = self.run_gate()
        finally:
            pr.NEW_TESTS_GATE = gate
        self.assertEqual(done.returncode, 1)
        self.assertIn('did not run on the base (seed)', done.stdout)


class NewCrateTestsFailOnTheBase(GateTree, unittest.TestCase):
    """The new-tests gate over a crate's own tests: the item also adds seed/runtime/tests/*.rs
    to the runtime crate (and test files the discovery must pass over)."""

    def setUp(self):
        super().setUp()
        for d in ('seed/runtime/tests/common', 'tools/nocrate/tests'):
            (self.tree / d).mkdir(parents=True)
        (self.tree / 'seed/runtime/Cargo.toml').write_text('[package]\nname = "cinchruntime"\n[workspace]\n')
        self.commit('runtime crate on the base')
        self.base = self.git('rev-parse', 'HEAD')
        (self.tree / 'seed/runtime/tests/finalized_fast_free.rs').write_text(CRATE_TEST)
        (self.tree / 'seed/runtime/tests/common/mod.rs').write_text('pub fn shared() {}\n')
        (self.tree / 'tools/nocrate/tests/loose.rs').write_text('#[test]\nfn loose() {}\n')
        (self.tree / 'seed/tests/ffi.rs').write_text(BASE_SUITE)
        (self.tree / 'seed/tests/cinch/attrs.cinch').unlink()
        self.commit('item: a runtime test')

    def test_a_crate_test_is_found_and_files_outside_a_crate_s_tests_are_not(self):
        done = self.run_gate(step='echo "$CRATES"')
        self.assertEqual(done.stdout.split(), ['seed/runtime:finalized_fast_free'])

    def test_a_crate_test_failing_on_the_base_says_seed(self):
        done = self.run_gate(crate_base=results(plain_free_reclaims=True, fast_free_runs_the_reclaimer=False),
                             crate_item=results(plain_free_reclaims=True, fast_free_runs_the_reclaimer=True))
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('new test seed/runtime/finalized_fast_free::fast_free_runs_the_reclaimer: fails on the base on '
                      'seed', done.stdout)
        self.assertIn('new test seed/runtime/finalized_fast_free::plain_free_reclaims: passes on the base on the seed, '
                      'the one build of this crate both compilers link, as it says: the plain free already runs it',
                      done.stdout)
        calls = self.calls.read_text()
        self.assertIn('--release --manifest-path', calls)
        self.assertIn('-base/seed/runtime/Cargo.toml --test finalized_fast_free', calls)
        self.assertNotIn('stage3', calls)

    def test_a_crate_test_passing_on_the_base_fails_the_gate(self):
        done = self.run_gate(crate_base=results(plain_free_reclaims=True, fast_free_runs_the_reclaimer=True),
                             crate_item=results(plain_free_reclaims=True, fast_free_runs_the_reclaimer=True))
        self.assertEqual(done.returncode, 1)
        self.assertIn('fast_free_runs_the_reclaimer: passes on the base on the seed, the one build of this crate both '
                      'compilers link, so it does not test the item', done.stdout)

    def test_a_crate_test_failing_with_the_item_fails_the_gate(self):
        done = self.run_gate(crate_base=results(fast_free_runs_the_reclaimer=False),
                             crate_item=results(fast_free_runs_the_reclaimer=False))
        self.assertEqual(done.returncode, 1)
        self.assertIn('crate test seed/runtime/tests/finalized_fast_free.rs: failing with the item: '
                      'fast_free_runs_the_reclaimer', done.stdout)

    def test_the_item_s_crate_test_reaches_the_base_and_leaves_with_it(self):
        self.run_gate(crate_base=results(fast_free_runs_the_reclaimer=False),
                      crate_item=results(fast_free_runs_the_reclaimer=True))
        self.assertFalse((Path(f'{self.tree}-base') / 'seed/runtime/tests/finalized_fast_free.rs').exists())


class Phases(unittest.TestCase):
    """CHECK's opening: the test phase runs on a tree the build phase kept, on the same base, or
    refuses; the build phase records what the test phase reads."""

    def opening(self):
        lines = pr.CHECK.splitlines()
        start = next(i for i, x in enumerate(lines) if x.startswith('if [ "$PHASE" = test ] || [ "$PHASE" = wide ]; then'))
        end = next(i for i in range(start, len(lines)) if lines[i] == 'else')
        return '\n'.join(lines[start:end]).replace('{{', '{').replace('}}', '}') + '\nfi\n'

    def run_test_phase(self, built):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            if built is not None:
                (tree / '.pr-built').write_text(built)
            script = (f'G=git\nN=0071\nBASE=abc\nBUILT={tree}/.pr-built\nPHASE=test\n'
                      + self.opening().replace('{TREE}', str(tree)).replace('$G log -1 --format=%h $BASE', 'echo abc')
                      .replace("$G log -1 --format='%h %cs' $BASE", 'echo abc'))
            return subprocess.run(['bash', '-c', script], capture_output=True, text=True, check=False)

    def test_a_tree_with_no_build_is_refused(self):
        done = self.run_test_phase(None)
        self.assertEqual(done.returncode, 1)
        self.assertIn('run --phase build first', done.stdout)

    def test_a_tree_built_on_another_base_is_refused(self):
        self.assertEqual(self.run_test_phase('other\n\n').returncode, 1)

    def test_a_tree_built_on_the_base_is_tested(self):
        done = self.run_test_phase('abc\n/w/provider.json\n')
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn('built tree', done.stdout)

    def test_the_build_phase_keeps_its_tree_and_records_base_and_artifact(self):
        self.assertIn("printf '%s\\n%s\\n' \"$BASE\" \"$LIBART\" > $BUILT\n  KEEP=1", pr.CHECK)
        self.assertIn('[ "$KEEP" = 1 ] || {{ cd /; rm -rf {TREE} ', pr.CHECK)
        self.assertIn('LIBART=$(sed -n 2p $BUILT)', pr.CHECK)


class TheWideGate(unittest.TestCase):
    """CHECK's wide phase, rendered as a check renders it, its sides replaced by ones that exit as told."""

    def ends(self, **sides):
        # A plain `wait` on each side, so the text is the shell's own; every other name is left as a word.
        class Names(dict):
            def __missing__(self, key):
                return key
        text = pr.CHECK.format_map(Names(NOTHING=pr.wide.NOTHING))
        start = text.index('\nwide() {')
        end = text.index('\nfi\n', text.index('if [ "$PHASE" = wide ]; then', start)) + 4
        script = ('set -e\nPHASE=wide PART=0 FIRST=\n' + f'SIDES="{" ".join(sides)}"\n'
                  + 'wide_side() { case $1 in ' + ' '.join(f'{s}) return {n};;' for s, n in sides.items()) + ' esac; }\n'
                  + text[start:end])
        done = subprocess.run(['bash', '-c', script], capture_output=True, text=True, check=False)
        return done.returncode, done.stdout.strip().split(':')[0], done.stderr

    def test_a_run_that_judged_nothing_is_no_pass(self):
        self.assertEqual(self.ends(seed=0, stage3=0), (0, 'PASS wide', ''))
        self.assertEqual(self.ends(seed=pr.wide.NOTHING, stage3=0), (0, 'PASS wide', ''))
        self.assertEqual(self.ends(seed=pr.wide.NOTHING, stage3=pr.wide.NOTHING), (pr.wide.NOTHING, 'NO VERDICT wide', ''))
        self.assertEqual(self.ends(seed=1, stage3=pr.wide.NOTHING), (1, 'FAIL wide', ''))
        self.assertEqual(self.ends(seed=0, stage3=1), (1, 'FAIL wide', ''))


class TheBaseBuildsApart(unittest.TestCase):
    """A base run never shares the item's cargo target directory."""

    def test_no_run_of_the_base_names_the_item_s_target(self):
        for line in (pr.SUITES_GATE + pr.NEW_TESTS_GATE).replace('\\\n', ' ').splitlines():
            if '{TREE}-base/' in line and 'cargo test' in line or '--compiler {SEED}' in line:
                self.assertIn('{TREE}-base-target', line)
                self.assertNotIn('{TREE}/seed/target', line)

    @unittest.skipUnless(shutil.which('cargo') and shutil.which('git'), 'needs cargo and git')
    def test_the_base_fails_a_test_the_item_s_build_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree, log = Path(tmp) / 'tree', Path(tmp) / 'log'
            for top, value in ((tree, 2), (Path(f'{tree}-base'), 1)):
                for name, text in (('Cargo.toml', '[package]\nname = "c"\nversion = "0.1.0"\nedition = "2021"\n[workspace]\n'),
                                   ('src/lib.rs', f'pub fn v() -> i32 {{ {value} }}\n'),
                                   ('tests/t.rs', '#[test]\nfn fixed() { assert_eq!(c::v(), 2); }\n')):
                    f = top / 'seed' / name
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(text)
            env = {k: v for k, v in os.environ.items() if k != 'CARGO_TARGET_DIR'}
            item = ['cargo', 'test', '--offline', '--manifest-path', f'{tree}/seed/Cargo.toml', '--test', 't']
            subprocess.run(item, env=env, capture_output=True, check=True)
            funcs = pr.SUITES_GATE.format(TREE=tree, LOGS=tmp, WORK=tmp, SEED='/none')
            subprocess.run(['bash', '-c', f'{funcs}base_run_seed t {log}; failed_tests {log} > {log}.failed'],
                           env=env, capture_output=True, check=True)
            self.assertEqual(Path(f'{log}.failed').read_text().split(), ['fixed'], log.read_text())
            subprocess.run(item, env=env, capture_output=True, check=True)


@unittest.skipUnless(shutil.which('git'), 'needs git')
class Take(unittest.TestCase):
    """The branch take makes: the checked commits without the reason lines."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git('init', '-q')
        self.base = self.commit('base', {'src.rs': 'fn a() {}\n', 'old.cinch': '-- passes on base: upstream\'s own\nmain = 0\n'})

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), '-c', 'user.name=t', '-c', 'user.email=t@t', *args],
                              capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, message, files):
        for name, text in files.items():
            (self.repo / name).write_text(text)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def take(self, checked):
        out = io.StringIO()
        with mock.patch('sys.stdout', out):
            return pr.without_reasons(self.repo, checked, self.base), out.getvalue()

    def test_only_the_reason_lines_go_and_the_commits_stay_as_they_were(self):
        self.commit('fix\n\nwhy', {'src.rs': 'fn a() { b() }\n'})
        checked = self.commit('tests', {
            'x.cinch': '-- expect: run 0\n-- passes on base: the control\n-- What it holds.\nmain = 0\n',
            't.rs': '    // passes on base: same\n    #[test]\n    fn t() { /* passes on base: no */ }\n'})
        taken, said = self.take(checked)
        self.assertEqual(self.git('show', f'{taken}:x.cinch'), '-- expect: run 0\n-- What it holds.\nmain = 0')
        self.assertIn('passes on base: no', self.git('show', f'{taken}:t.rs'))
        self.assertIn('upstream\'s own', self.git('show', f'{taken}:old.cinch'))
        form = '--format=%an %ae %aI %cI%n%B'
        self.assertEqual(self.git('log', form, f'{self.base}..{taken}'), self.git('log', form, f'{self.base}..{checked}'))
        self.assertIn('left out 2 reason lines', said)

    def test_an_item_without_them_is_taken_as_checked(self):
        # A message git commit-tree would not write back byte for byte.
        self.commit('one', {'src.rs': 'fn a() { c() }\n'})
        self.git('commit', '-q', '--amend', '--cleanup=verbatim', '-m', 'fix\n\n\n')
        checked = self.git('rev-parse', 'HEAD')
        taken, said = self.take(checked)
        self.assertEqual(taken, checked)
        self.assertIn('the same tree as checked', said)

    def test_any_other_difference_is_refused(self):
        checked = self.commit('fix', {'x.cinch': '-- passes on base: r\nmain = 0\n'})
        other = self.commit('more', {'x.cinch': 'main = 1\n'})
        with self.assertRaises(SystemExit) as e:
            pr.only_reasons_differ(self.repo, checked, other)
        self.assertIn('main = 1', str(e.exception))


if __name__ == '__main__':
    unittest.main()
