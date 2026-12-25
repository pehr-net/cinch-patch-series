"""wide.py: a suite's log read, and an item's results judged against the base's."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import wide

CASES = '''running 2 tests
test parses ... ok
test corpus ... FAILED

failures:

---- corpus stdout ----

thread 'corpus' panicked at seed/tests/cinch_corpus.rs:180:5:
{n} of 4000 corpus cases failed:
{cases}

failures:
    corpus

test result: FAILED. 1 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out
'''


def log(*cases, n=None):
    return CASES.format(n=len(cases) if n is None else n, cases='\n'.join(f'{c}: exit 1' for c in cases))


class ReadLog(unittest.TestCase):
    def test_cases_are_named_under_their_test(self):
        got = wide.read_log(log('a/x.cinch', 'b/y.cinch'))
        self.assertEqual(got, {'ran': True, 'passed': 1, 'failed': ['corpus'],
                               'cases': ['corpus::a/x.cinch', 'corpus::b/y.cinch']})

    def test_a_count_over_the_named_cases_shows(self):
        self.assertIn('corpus::(cases not named)', wide.read_log(log('a/x.cinch', n=2))['cases'])

    def test_a_failure_whose_line_the_test_s_output_split_is_read_from_the_list(self):
        got = wide.read_log('test t ... some output\nFAILED\n\nfailures:\n\nfailures:\n    t\n\ntest result: FAILED. 0 passed; 1 failed; 0\n')
        self.assertEqual(got['failed'], ['t'])

    def test_a_suite_that_died_did_not_run(self):
        self.assertFalse(wide.read_log('test t ... \nerror: test failed (signal: 6, SIGABRT)\n')['ran'])

    def test_the_case_test_without_its_case_does_not_count(self):
        self.assertEqual(wide.read_log('test one_corpus_case ... FAILED\nfailures:\n    one_corpus_case\n\n'
                                       'test result: FAILED. 0 passed; 1 failed; 0\n')['failed'], [])


class Judge(unittest.TestCase):
    def new(self, item, base):
        return wide.new_failures(wide.read_log(item), base and wide.read_log(base))

    def test_a_case_the_item_breaks_shows_in_a_test_already_failing(self):
        self.assertEqual(self.new(log('a/x.cinch', 'b/y.cinch'), log('a/x.cinch')), ['corpus::b/y.cinch'])

    def test_what_fails_on_both_is_not_the_item_s(self):
        self.assertEqual(self.new(log('a/x.cinch'), log('a/x.cinch', 'b/y.cinch')), [])

    def test_a_suite_only_the_item_cannot_run_fails(self):
        self.assertEqual(self.new('', log('a/x.cinch')), ['(did not run)'])
        self.assertEqual(self.new('', 'aborted'), [])

    def test_a_suite_the_item_adds_must_pass(self):
        self.assertEqual(self.new(log('a/x.cinch'), None), ['corpus'])


class Marked(unittest.TestCase):
    """Cases marked `-- expect-broken:`, whose failure the corpus test does not report."""

    def test_only_the_marked_cases_not_listed_as_passing_are_silent(self):
        text = 'x\nThese cases pass now, so you can remove their mark:\na/one.cinch\nok\na/three.cinch\n'
        self.assertEqual(wide.silent(text, ['a/one.cinch', 'a/two.cinch', 'a/three.cinch']), ['a/three.cinch', 'a/two.cinch'])
        self.assertEqual(wide.silent('', ['a/one.cinch']), ['a/one.cinch'])

    def test_a_marked_case_only_the_item_fails_is_new(self):
        ran = {'ran': True, 'passed': 1, 'failed': [], 'cases': []}
        item = {**ran, 'silent': ['a/one.cinch', 'a/two.cinch']}
        self.assertEqual(wide.new_failures(item, {**ran, 'silent': ['a/one.cinch']}), ['a/two.cinch (marked broken)'])
        self.assertEqual(wide.new_failures(item, {**ran, 'silent': [], 'failed': ['t'], 'cases': ['t::a/one.cinch', 't::a/two.cinch']}), [])

    def test_marks_are_read_by_side_and_an_item_s_own_cases_left_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            git = ['git', '-C', tmp, '-c', 'user.name=t', '-c', 'user.email=t@t']
            subprocess.run([*git, 'init', '-q'], check=True)
            cases = Path(tmp) / 'seed/tests/cinch/a'
            cases.mkdir(parents=True)
            for name, side in (('one', 'seed'), ('two', 'stage3'), ('own', 'seed')):
                (cases / f'{name}.cinch').write_text(f'-- expect: check\n-- expect-broken: {side}\n')
                subprocess.run([*git, 'add', '.'], check=True)
                subprocess.run([*git, 'commit', '-q', '-m', name], check=True)
            self.assertEqual(wide.marked(tmp, 'seed'), {'a/one.cinch', 'a/own.cinch'})
            self.assertEqual(wide.marked(tmp, 'seed', 'HEAD~1'), {'a/one.cinch'})
            self.assertEqual(wide.marked(tmp, 'stage3', 'HEAD'), {'a/two.cinch'})


@unittest.skipUnless(shutil.which('cargo') and shutil.which('git'), 'needs cargo and git')
class Seed(unittest.TestCase):
    """The seed side end to end on a toy crate: a base made once, then an item that breaks a suite it
    does not touch."""

    def test_the_corpus_goes_first_then_what_the_item_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'seed/tests').mkdir(parents=True)
            for name, text in (('a', ''), ('b', 'nominal'), ('c', 'nominal unify'), ('d', 'nominally'), ('cinch_corpus', '')):
                (Path(tmp) / f'seed/tests/{name}.rs').write_text(text)
            self.assertEqual(wide.ordered(wide.suites_of(tmp), ['d'], ['nominal', 'unify'], tmp),
                             ['cinch_corpus', 'd', 'c', 'b', 'a'])

    def test_an_item_that_breaks_an_untouched_suite_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            top = Path(tmp)
            env = {k: v for k, v in os.environ.items() if k != 'CARGO_TARGET_DIR'}
            git = ['git', '-c', 'user.name=t', '-c', 'user.email=t@t']

            def write(tree, value):
                for name, text in (('Cargo.toml', '[package]\nname = "c"\nversion = "0.1.0"\nedition = "2021"\n[workspace]\n'),
                                   ('src/lib.rs', f'pub fn v() -> i32 {{ {value} }}\n'),
                                   ('tests/holds.rs', '#[test]\nfn one() { assert_eq!(c::v(), 1); }\n'),
                                   ('tests/known.rs', '#[test]\nfn bad() { panic!(); }\n')):
                    f = tree / 'seed' / name
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_text(text)
            write(top / 'watch', 1)
            subprocess.run([*git, 'init', '-q', top / 'watch'], check=True)
            for args in (['add', '-A'], ['commit', '-qm', 'base']):
                subprocess.run([*git, '-C', top / 'watch', *args], check=True)
            base = wide.git('-C', str(top / 'watch'), 'rev-parse', 'HEAD')
            subprocess.run(['git', 'clone', '-q', top / 'watch', top / 'item'], check=True)
            line = [sys.executable, wide.__file__, 'seed', '--base', base, '--results', top / 'results', '--watch', top / 'watch',
                    '--item', top / 'item', '--logs', top / 'logs', '--jobs', '2']
            same = subprocess.run(line, env=env, capture_output=True, text=True, check=False)
            self.assertEqual(same.returncode, 0, same.stdout + same.stderr)
            self.assertEqual(json.loads((top / 'results/seed/results.json').read_text())['suites']['known']['failed'], ['bad'])
            write(top / 'item', 2)
            broken = subprocess.run(line, env=env, capture_output=True, text=True, check=False)
            self.assertEqual(broken.returncode, 1, broken.stdout + broken.stderr)
            self.assertIn('seed holds: failing with the item, not on the base: one', broken.stdout)
            self.assertIn('seed holds: fails, to be run again alone: one', broken.stdout)
            self.assertNotIn(f'base {base[:9]}', broken.stdout)
            self.assertEqual(list((top / 'item/build').glob('wide-target*')), [])
            # A base run stopped part way goes on from what it has.
            results = top / 'results/seed/results.json'
            (results.parent / 'partial.json').write_text(json.dumps({'of': base, 'suites': {'known': json.loads(results.read_text())['suites']['known']}}))
            results.unlink()
            again = subprocess.run(line[:line.index('--item')], env=env, capture_output=True, text=True, check=False)
            self.assertIn('2 of 2 suites', again.stdout)
            self.assertEqual(sorted(json.loads(results.read_text())['suites']), ['holds', 'known'])
            # What another commit left is not taken for this one's.
            (results.parent / 'partial.json').write_text(json.dumps({'of': '0' * 40, 'suites': {'known': {'stale': 1}}}))
            results.unlink()
            subprocess.run(line[:line.index('--item')], env=env, capture_output=True, text=True, check=False)
            self.assertNotIn('stale', results.read_text())


if __name__ == '__main__':
    unittest.main()
