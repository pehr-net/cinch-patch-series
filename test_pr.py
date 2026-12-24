"""Which patches pr.py takes for an item: `python3 -m unittest test_pr` from this checkout."""
import os
import shutil
import signal
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

import pr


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


@unittest.skipUnless(shutil.which('flock'), 'needs flock')
class Lock(unittest.TestCase):
    """GUARD run locally: the lock is a file in a temporary directory, the item an echo."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lock = str(Path(self.tmp.name) / 'pr-input-lane.lock')

    def tearDown(self):
        self.tmp.cleanup()

    def run_guard(self, holder, run):
        line = pr.guarded(self.lock, holder, 'cat > /dev/null', run)
        return subprocess.run(['bash', '-c', line], input='item', capture_output=True, text=True, check=False)

    def test_a_check_in_a_free_lane_runs_and_names_itself(self):
        done = self.run_guard('check 0049 from here', 'echo ran')
        self.assertEqual((done.returncode, done.stdout.strip()), (0, 'ran'))
        self.assertEqual(Path(self.lock + '.holder').read_text().strip(), 'check 0049 from here')

    def test_a_second_check_in_the_same_lane_refuses_naming_the_first(self):
        first = subprocess.Popen(['bash', '-c', pr.guarded(self.lock, "check 0056 from there", 'cat > /dev/null', 'sleep 30')],
                                 stdin=subprocess.PIPE, text=True, start_new_session=True)
        first.stdin.close()
        try:
            for _ in range(100):
                if Path(self.lock + '.holder').exists():
                    break
                time.sleep(0.05)
            second = self.run_guard('check 0061 from elsewhere', 'echo ran')
            self.assertEqual(second.returncode, pr.BUSY)
            self.assertIn('check 0056 from there', second.stdout)
            self.assertNotIn('ran', second.stdout)
            self.assertEqual(Path(self.lock + '.holder').read_text().strip(), 'check 0056 from there')
        finally:
            os.killpg(first.pid, signal.SIGKILL)
            first.wait()

    def test_the_lock_ends_with_the_check(self):
        self.run_guard('check 0049', 'true')
        again = self.run_guard('check 0066', 'echo ran')
        self.assertEqual((again.returncode, again.stdout.strip()), (0, 'ran'))

    def test_a_failed_send_stops_before_the_run(self):
        line = pr.guarded(self.lock, 'check 0049', 'false', 'echo ran')
        done = subprocess.run(['bash', '-c', line], capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 1)
        self.assertNotIn('ran', done.stdout)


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


if __name__ == '__main__':
    unittest.main()
