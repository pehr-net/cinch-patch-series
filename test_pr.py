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


if __name__ == '__main__':
    unittest.main()
