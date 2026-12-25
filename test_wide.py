"""wide.py: a suite's log read, and an item's results judged against the base's."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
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


class Judge(unittest.TestCase):
    def new(self, item, base):
        return wide.new_failures(wide.read_log(item), base and wide.read_log(base))

    def test_a_case_the_item_breaks_shows_in_a_test_already_failing(self):
        self.assertEqual(self.new(log('a/x.cinch', 'b/y.cinch'), log('a/x.cinch')), ['corpus::b/y.cinch'])

    def test_what_fails_on_both_is_not_the_item_s(self):
        self.assertEqual(self.new(log('a/x.cinch'), log('a/x.cinch', 'b/y.cinch')), [])

    def test_what_a_suite_can_show_is_what_passes_on_the_base(self):
        def got(ran=True, passed=0, failed=(), cases=()):
            return {'ran': ran, 'passed': passed, 'failed': list(failed), 'cases': list(cases)}
        self.assertEqual(wide.weight('s', got(), got(passed=2, failed=['a'])), (2, '2 of 3 pass on the base'))
        self.assertEqual(wide.weight('s', got(), got(failed=['a', 'b'])), (0, 'says nothing: 0 of 2 pass on the base'))
        self.assertEqual(wide.weight('s', got(), got())[0], 0)
        self.assertEqual(wide.weight('s', got(passed=4), got(ran=False))[0], 0)
        self.assertEqual(wide.weight('s', got(passed=2, failed=['a']), None)[0], 3)
        self.assertEqual(wide.weight('s', got(), got(failed=['a'], cases=['a::x.cinch', 'a::y.cinch']))[0], 1)

    def test_a_suite_only_the_item_cannot_run_fails(self):
        self.assertEqual(self.new('', log('a/x.cinch')), ['(did not run)'])
        self.assertEqual(self.new('', 'aborted'), [])

    def test_a_suite_the_item_adds_must_pass(self):
        self.assertEqual(self.new(log('a/x.cinch'), None), ['corpus'])


class Ends(unittest.TestCase):
    def test_what_runs_past_its_limit_goes_with_all_it_started(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'late'
            self.assertFalse(wide.ends(['bash', '-c', f'(sleep 1.5; touch {f}) & sleep 9'], 0.5))
            time.sleep(1.6)
            self.assertFalse(f.exists())
        self.assertTrue(wide.ends(['true'], 9))


@unittest.skipUnless(shutil.which('cargo') and shutil.which('git'), 'needs cargo and git')
class Seed(unittest.TestCase):
    """The seed side end to end on a toy crate: a base made once, then an item that breaks a suite it
    does not touch."""

    def test_what_the_item_names_goes_first_and_the_corpus_is_left_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'seed/tests').mkdir(parents=True)
            for name, text in (('a', ''), ('b', 'nominal'), ('c', 'nominal unify'), ('d', 'nominally'), ('cinch_corpus', '')):
                (Path(tmp) / f'seed/tests/{name}.rs').write_text(text)
            self.assertEqual(wide.ordered(wide.suites_of(tmp), ['d'], ['nominal', 'unify'], tmp),
                             ['d', 'c', 'b', 'a'])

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
            # Named suites alone: the item's judged, the base's kept and the rest left for later.
            shutil.rmtree(top / 'results')
            some = subprocess.run([*line, '--suite', 'holds'], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(some.returncode, 1, some.stdout + some.stderr)
            self.assertIn('seed holds: failing with the item, not on the base: one', some.stdout)
            self.assertNotIn('known', some.stdout)
            self.assertIn('seed holds: 1 of 1 pass on the base', some.stdout)
            self.assertIn('seed: judged by 1 tests in 1 of 1 suites', some.stdout)
            silent = subprocess.run([*line, '--suite', 'known'], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(silent.returncode, wide.NOTHING, silent.stdout + silent.stderr)
            self.assertIn('seed known: says nothing: 0 of 1 pass on the base', silent.stdout)
            self.assertFalse((top / 'results/seed/results.json').exists())
            self.assertEqual(sorted(json.loads((top / 'results/seed/partial.json').read_text())['suites']), ['holds', 'known'])
            wrong = subprocess.run([*line, '--suite', 'cinch_corpus'], env=env, capture_output=True, text=True, check=False)
            self.assertIn('no such suite here: cinch_corpus', wrong.stderr)
            subprocess.run(line[:line.index('--item')], env=env, capture_output=True, text=True, check=True)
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
