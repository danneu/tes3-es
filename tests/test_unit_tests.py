"""The parallel unit-test runner (tools/checks/unit_tests.py): every
module runs, and anything short of every module passing fails."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.checks import unit_tests
from tools.repo import ROOT

PASSING = '''import unittest
class T(unittest.TestCase):
    def test_one(self):
        pass
    def test_two(self):
        pass
'''
FAILING = '''import unittest
class T(unittest.TestCase):
    def test_fails(self):
        self.assertEqual(1, 2)
'''
BROKEN_IMPORT = 'import no_such_module_anywhere\n'
# Ends its worker process outright, as a crash would.
EXITING = '''import os, unittest
class T(unittest.TestCase):
    def test_exit(self):
        os._exit(0)
'''


class UnitTestRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.start = self.root / 'tests'
        self.start.mkdir()
        self.times = self.root / 'times.json'

    def write(self, name: str, source: str) -> None:
        (self.start / name).write_text(source)

    def run_tests(self, jobs: int = 2, split: tuple[str, ...] = ()
                  ) -> subprocess.CompletedProcess[str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith('TES3ES_')}
        return subprocess.run([sys.executable, '-m', 'tools.checks.unit_tests', '--jobs',
                               str(jobs), '--start', str(self.start), '--times',
                               str(self.times), *(arg for name in split
                                                  for arg in ('--split', name))],
                              cwd=ROOT, env=env, capture_output=True, text=True)

    def test_every_module_runs_and_its_time_is_kept(self) -> None:
        for name in ('test_a.py', 'test_b.py', 'test_c.py'):
            self.write(name, PASSING)
        self.write('helper.py', 'raise SystemExit("not a test module")\n')
        done = self.run_tests()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('Ran 6 tests in 3 modules', done.stderr)
        self.assertEqual(sorted(json.loads(self.times.read_text())),
                         ['test_a.py', 'test_b.py', 'test_c.py'])
        # A module that is gone leaves the times.
        (self.start / 'test_c.py').unlink()
        self.assertEqual(self.run_tests().returncode, 0)
        self.assertEqual(sorted(json.loads(self.times.read_text())), ['test_a.py', 'test_b.py'])

    def test_failures_errors_and_crashes_fail_the_run(self) -> None:
        for bad, word in ((FAILING, 'failures=1'), (BROKEN_IMPORT, 'errors=1'),
                          (EXITING, 'modules not run')):
            with self.subTest(word=word):
                for path in self.start.glob('*.py'):
                    path.unlink()
                self.write('test_good.py', PASSING)
                self.write('test_bad.py', bad)
                done = self.run_tests()
                self.assertEqual(done.returncode, 1, done.stderr)
                self.assertIn('FAILED', done.stderr)
                self.assertIn(word, done.stderr)

    def test_a_split_module_runs_each_test_once_whatever_its_times(self) -> None:
        # Each test leaves a file named after itself and the tests its
        # process holds.
        name = 'test_long_here.py'
        only = frozenset({name})
        marks = self.root / 'marks'
        marks.mkdir()
        self.write(name, 'import unittest\nfrom pathlib import Path\n'
                   'class T(unittest.TestCase):\n' + ''.join(
                       f'    def test_{n}(self):\n'
                       f'        Path({str(marks)!r}, "{n}").touch()\n'
                       for n in range(9)) + '    def test_fails(self):\n        self.fail()\n')
        self.write('test_short.py', PASSING)
        self.assertEqual(unit_tests.parts(self.start, name, only), 3)
        self.assertEqual(unit_tests.parts(self.start, name), 1)
        self.assertEqual(unit_tests.parts(self.start, 'test_short.py', only), 1)
        for times in ({}, {name: 0.01}, {name: 500.0}):
            for path in marks.iterdir():
                path.unlink()
            self.times.write_text(json.dumps(times))
            done = self.run_tests(jobs=4, split=(name,))
            self.assertEqual(done.returncode, 1, done.stderr)
            self.assertIn('Ran 12 tests in 2 modules', done.stderr)
            self.assertIn('failures=1', done.stderr)
            self.assertEqual(sorted(path.name for path in marks.iterdir()),
                             [str(n) for n in range(9)])
        self.assertIn('(4 processes)', done.stderr)

    def test_a_part_that_crashes_fails_its_module(self) -> None:
        self.write('test_bad.py', EXITING + ''.join(
            f'    def test_other_{n}(self):\n        pass\n' for n in range(6)))
        done = self.run_tests(split=('test_bad.py',))
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn('modules not run=1', done.stderr)

    def test_every_split_module_exists_and_parts_stop_at_the_most(self) -> None:
        for name in unit_tests.SPLIT:
            self.assertTrue((ROOT / 'tests' / name).is_file(), name)
        self.write('test_many.py', 'class T:\n' + '    def test_x(self): pass\n' * 200)
        self.assertEqual(unit_tests.parts(self.start, 'test_many.py', frozenset({'test_many.py'})),
                         unit_tests.MOST_PARTS)

    def test_no_modules_fails(self) -> None:
        self.assertEqual(self.run_tests().returncode, 1)

    def test_order_is_longest_first(self) -> None:
        for name, size in (('test_a.py', 10), ('test_b.py', 30), ('test_c.py', 20),
                           ('test_new.py', 1)):
            self.write(name, '#' * size)
        times = {'test_a.py': 5.0, 'test_b.py': 0.5, 'test_c.py': 0.5}
        self.assertEqual(unit_tests.ordered(unit_tests.modules(self.start), self.start, times),
                         ['test_new.py', 'test_a.py', 'test_b.py', 'test_c.py'])

    def test_the_runner_runs_every_test_module_of_the_repository(self) -> None:
        self.assertEqual(unit_tests.modules(ROOT / 'tests'),
                         sorted(path.name for path in (ROOT / 'tests').glob('test*.py')))
        self.assertIn('test_unit_tests.py', unit_tests.modules(ROOT / 'tests'))


if __name__ == '__main__':
    unittest.main()
