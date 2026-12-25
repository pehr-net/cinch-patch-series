"""caselimit.py: a program that never ends is ended and named; nothing else is touched."""
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

import caselimit


class CaseLimit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tree = Path(tmp.name)
        self.report = self.tree / 'hung.log'
        case = self.tree / 'seed/tests/cinch/bool/thunk.cinch'
        case.parent.mkdir(parents=True)
        case.write_text('spin')
        (case.parent / 'other.cinch').write_text('other')

    def start(self, name, source='spin'):
        at = self.tree / 'build/stage-targets/fixture' / name
        at.mkdir(parents=True)
        (at / 'Main.cinch').write_text(f'-- source: Main.cinch\n{source}\n\n')   # as the runner writes it
        exe = at / name
        shutil.copy(shutil.which('bash'), exe)
        p = subprocess.Popen([exe, '-c', 'while :; do :; done'])
        self.addCleanup(p.wait)
        self.addCleanup(p.kill)
        time.sleep(0.2)
        return p

    def test_a_program_past_the_limit_is_ended_and_its_case_named(self):
        p = self.start('program')
        caselimit.sweep(0.1, self.report, [p.pid])
        self.assertEqual(p.wait(timeout=5), -9)
        self.assertRegex(self.report.read_text(), r'^HUNG bool/thunk.cinch: ended after \d+ s, \d+ s of CPU\n$')

    def test_a_program_within_the_limit_and_a_compiler_are_left(self):
        young, compiler = self.start('program'), self.start('cinch')
        caselimit.sweep(60, self.report, [young.pid])
        caselimit.sweep(0.1, self.report, [compiler.pid, 2 ** 22 + 1])
        self.assertEqual((young.poll(), compiler.poll(), self.report.exists()), (None, None, False))

    def test_only_its_own_units_processes_are_looked_at(self):
        root = self.tree / 'v'
        (root / 'proc/self').mkdir(parents=True)
        (root / 'proc/self/cgroup').write_text('0::/lift.slice/mine.service\n')
        (root / 'cg/lift.slice/mine.service').mkdir(parents=True)
        (root / 'cg/lift.slice/mine.service/cgroup.procs').write_text('12\n34\n')
        self.assertEqual(caselimit.unit_pids(root / 'proc', root / 'cg'), [12, 34])

    def test_a_command_name_with_spaces_does_not_shift_the_times(self):
        stat = '7 (a (b) c) S ' + ' '.join(['0'] * 10) + ' 300 100 0 0 0 0 0 0 5000 0'
        self.assertEqual(caselimit.times(stat, 100.0, 100), (50.0, 4.0))


if __name__ == '__main__':
    unittest.main()
