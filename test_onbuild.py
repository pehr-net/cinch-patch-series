"""onbuild.sh with a stand-in for the programs' runner: what it records, and what it says changed."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
A, B, C = 'tests/friction/118/smallest.cinch', 'tests/friction/120/smallest.cinch', 'tests/friction/09/lib/box.cinch'


class OnBuild(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.at = 0

    def run_on(self, base, lines, patch_set='plain'):
        runner = self.root / 'runner.sh'
        runner.write_text("cat <<'END'\n" + '\n'.join(lines) + '\nEND\nexit 1\n')
        done = subprocess.run(['bash', HERE / 'onbuild.sh', 'stage3', patch_set, base, self.root / 'records', 'c0ffee'],
                              env={**{k: v for k, v in os.environ.items() if k != "CINCH_SERIES_ITEMS"}, "ONBUILD_RUNNER": str(runner)}, capture_output=True, text=True, check=True)
        self.assertEqual(done.stderr, '')
        record = self.root / 'records' / patch_set / f'{base}.txt'
        if record.exists():
            self.at += 1
            os.utime(record, (self.at, self.at))
        return done.stdout

    def test_says_what_changed_since_the_last_build(self):
        first = self.run_on('a' * 40, [f'ok    {A}', f'await {B}: exit 3, wanted 2, needs 0087', f'ok    {C}', '      a log line'])
        self.assertIn('2 of 3 do what they state', first)
        self.assertIn('the first record', first)
        second = self.run_on('b' * 40, [f'FAIL  {A}: exit 9, wanted 100', '      ok not a program', f'ok    {B}', f'ok    {C}'])
        self.assertIn('since aaaaaaaaa: 1 now hold, 1 no longer do', second)
        self.assertIn(f'NOW HOLDS  {B}', second)
        self.assertIn(f'NO LONGER  {A}', second)
        self.assertNotIn(C, second)
        self.assertIn('no change', self.run_on('c' * 40, [f'FAIL  {A}: refused', f'ok    {B}', f'ok    {C}']))

    def test_the_record_says_what_ran(self):
        self.run_on('a' * 40, [f'ok    {A}'])
        head, line = (self.root / 'records/plain' / f'{"a" * 40}.txt').read_text().splitlines()
        self.assertRegex(head, rf'^# compiler {"a" * 40}, set plain, items none, runner c0ffee, 20\d\d-')
        self.assertRegex(line, rf'^ok {A} [0-9a-f]{{12}}$')

    def test_another_set_is_not_compared(self):
        self.run_on('a' * 40, [f'ok    {A}'])
        self.assertIn('the first record', self.run_on('a' * 40, [f'FAIL  {A}: refused', f'ok    {B}'], '0057'))

    def test_a_program_whose_text_changed_is_not_compared(self):
        self.run_on('a' * 40, [f'ok    {A}', f'ok    {B}'])
        record = self.root / 'records/plain' / f'{"a" * 40}.txt'
        record.write_text(''.join(f'{" ".join(line.split()[:2])} 000000000000\n' for line in record.read_text().splitlines()[1:]))
        self.assertIn('no change', self.run_on('b' * 40, [f'FAIL  {A}: refused', f'ok    {B}']))

    def test_a_run_where_nothing_held_is_not_recorded(self):
        self.assertIn('not recorded', self.run_on('a' * 40, [f'FAIL  {A}: refused']))
        self.assertFalse((self.root / 'records/plain' / f'{"a" * 40}.txt').exists())


if __name__ == '__main__':
    unittest.main()
