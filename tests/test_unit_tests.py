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

    def run_tests(self, jobs: int = 2) -> subprocess.CompletedProcess[str]:
        env = {k: v for k, v in os.environ.items() if not k.startswith('TES3ES_')}
        return subprocess.run([sys.executable, '-m', 'tools.checks.unit_tests', '--jobs',
                               str(jobs), '--start', str(self.start), '--times',
                               str(self.times)],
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

    def test_a_module_that_ran_long_is_split_and_each_test_runs_once(self) -> None:
        # Each test leaves a file named after itself and its process.
        marks = self.root / 'marks'
        marks.mkdir()
        self.write('test_long.py', 'import os, unittest\nfrom pathlib import Path\n'
                   'class T(unittest.TestCase):\n' + ''.join(
                       f'    def test_{n}(self):\n'
                       f'        Path({str(marks)!r}, f"{n}-{{os.getpid()}}").touch()\n'
                       for n in range(6)) + '    def test_fails(self):\n        self.fail()\n')
        self.write('test_short.py', PASSING)
        self.times.write_text(json.dumps({'test_long.py': unit_tests.SPLIT * 2.5,
                                          'test_short.py': 0.1}))
        done = self.run_tests(jobs=4)
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn('Ran 9 tests in 2 modules', done.stderr)
        self.assertIn('failures=1', done.stderr)
        self.assertIn('(4 processes)', done.stderr)
        found = sorted(path.name.split('-') for path in marks.iterdir())
        self.assertEqual([name for name, _pid in found], [str(n) for n in range(6)])
        # One part runs every third test of the module's order (test_0 ..
        # test_5, then test_fails, by name).
        one = unit_tests.run_module(str(self.start), 'test_long.py', 1, 3)
        self.assertEqual((one.run, one.failures), (2, 0))
        last = unit_tests.run_module(str(self.start), 'test_long.py', 0, 3)
        self.assertEqual((last.run, last.failures), (3, 1))

    def test_a_part_that_crashes_fails_its_module(self) -> None:
        self.write('test_bad.py', EXITING + '    def test_other(self):\n        pass\n')
        self.times.write_text(json.dumps({'test_bad.py': unit_tests.SPLIT * 1.5}))
        done = self.run_tests()
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn('modules not run=1', done.stderr)

    def test_parts_grow_with_the_last_time_up_to_the_jobs(self) -> None:
        self.assertEqual(unit_tests.parts(None, 8), 1)
        self.assertEqual(unit_tests.parts(unit_tests.SPLIT, 8), 1)
        self.assertEqual(unit_tests.parts(unit_tests.SPLIT * 2.5, 8), 3)
        self.assertEqual(unit_tests.parts(unit_tests.SPLIT * 100, 8), 8)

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
