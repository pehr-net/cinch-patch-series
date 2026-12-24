"""Which patches pr.py takes for an item: `python3 -m unittest test_pr` from this checkout."""
import os
import tempfile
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


if __name__ == '__main__':
    unittest.main()
