"""Run the unit tests in several processes, a test module or a part of one each.

Usage: python3 -m tools.checks.unit_tests [--jobs N] [--start DIR] [--times FILE]
           [--split MODULE]...

`python3 -m unittest discover -s tests` ran every module in one process,
and the longest single job of the check set was this one. Here worker
processes take the test modules longest first (by the time each took in
the last run, `TIMES`, else by file size) and each loads its module as
`discover` would (`run_module`). A module named in `SPLIT` is dealt out
to several processes (`parts`), each running its share of the tests in
their usual order, so no one module sets the length of the whole run; a
test of such a module must pass without the tests around it. Which tests
share a process depends only on the module's source, never on a timing
or on the machine, so a test that leans on another fails every time. A
module not in `SPLIT` that ran longer than `SLOW` is named at the end of
the run. The output is unittest's: each module's report as it ends,
then one summary. The exit code is 0 only when every module the start
directory holds was loaded and passed.

Not done: one process per module (an interpreter start each), fixed
groups of modules (one slow module holds its group back), or
pytest-xdist (a dependency for what the standard library does). A test
writes only under its own temporary folder: tests run beside each other
and beside the checks, so a write to the real tmp/ races. A test reads
fixtures, or a real file the suite's reuse key names
(tools/checks/cache.py#layer_files): `just check-quick` reuses the last
passing run while that key holds (TOOL-0790), so a test that reads any
other real file can pass a commit it should fail.
"""
from __future__ import annotations

import argparse
from concurrent.futures import FIRST_COMPLETED, Future, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from dataclasses import dataclass
import io
import json
import multiprocessing
import os
from pathlib import Path
import re
import sys
import time
import unittest

from tools.build import lock
from tools.repo import ROOT

# Each module's last run time, for the order: a cache, never an input to
# the result.
TIMES = ROOT / 'tmp' / 'unit-test-times.json'
PATTERN = 'test*.py'
# The modules dealt out to several processes: each ran long as a whole.
SPLIT = frozenset({
    'test_align_cache.py', 'test_batch_links.py', 'test_build_record.py', 'test_check_cache.py',
    'test_check_rebuild.py', 'test_checks.py', 'test_mod_clips.py', 'test_mod_layer.py',
    'test_video_build.py',
})
# A split module's tests per part, and the most parts it takes.
PER_PART = 4
MOST_PARTS = 8
# A whole module that took longer is named as one to add to `SPLIT`.
SLOW = 10.0


@dataclass(frozen=True)
class Outcome:
    """One module's run, as its worker reports it."""
    module: str
    run: int
    failures: int
    errors: int
    skipped: int
    seconds: float
    report: str


def tests_of(suite: unittest.TestSuite) -> list[unittest.TestCase]:
    """The suite's tests in the order it would run them."""
    out: list[unittest.TestCase] = []
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            out.extend(tests_of(item))
        else:
            out.append(item)
    return out


def parts(start: Path, name: str, split: frozenset[str] = SPLIT) -> int:
    """How many processes share a module: one, or for a module of `split`
    a count from its source alone (its `def test_` lines)."""
    if name not in split:
        return 1
    try:
        tests = len(re.findall(r'^\s+def test_', (start / name).read_text(encoding='utf-8'),
                               re.M))
    except OSError:
        return 1
    return max(1, min(MOST_PARTS, -(-tests // PER_PART)))


def run_module(start: str, name: str, part: int = 0, count: int = 1) -> Outcome:
    """Load one test module as `discover -s start` would and run it, or,
    of `count` parts, the tests at `part`, `part + count`, ... of its
    order. A class's and the module's fixtures run in each part."""
    began = time.perf_counter()
    stream = io.StringIO()
    suite = unittest.TestLoader().discover(start, pattern=name)
    if count > 1:
        suite = unittest.TestSuite(tests_of(suite)[part::count])
    # `python3 -m unittest` shows warnings unless told otherwise.
    warnings = None if sys.warnoptions else 'default'
    result = unittest.TextTestRunner(stream=stream, verbosity=1,
                                     warnings=warnings).run(suite)
    return Outcome(name, result.testsRun, len(result.failures) + len(result.unexpectedSuccesses),
                   len(result.errors), len(result.skipped), time.perf_counter() - began,
                   stream.getvalue())


def modules(start: Path) -> list[str]:
    """The test files `discover` would load from the start directory."""
    return sorted(path.name for path in start.glob(PATTERN) if path.is_file())


def ordered(names: list[str], start: Path, times: dict[str, float]) -> list[str]:
    """Longest first: by the last run's time, a module never timed first
    of all, then by file size."""
    def weight(name: str) -> tuple[float, int]:
        return (times.get(name, float('inf')), (start / name).stat().st_size)
    return sorted(names, key=weight, reverse=True)


def read_times(path: Path) -> dict[str, float]:
    try:
        found = json.loads(path.read_text())
        return {str(k): float(v) for k, v in found.items()}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def write_times(path: Path, times: dict[str, float]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(f'{path.name}.{os.getpid()}')
        part.write_text(json.dumps(times, indent=0, sort_keys=True) + '\n')
        os.replace(part, path)
    except OSError:
        pass  # only the next run's order suffers


def jobs_default() -> int:
    """All cores but one. In a `just check-quick` that reuses most checks
    the tests run nearly alone and use them all; in a full `just check` they
    share the cores with the checks, and the system's scheduler splits them
    (TOOL-0523)."""
    return max(1, (os.cpu_count() or 2) - 1)


def run(start: Path, jobs: int, times_path: Path = TIMES,
        split: frozenset[str] = SPLIT) -> int:
    began = time.perf_counter()
    names = modules(start)
    if not names:
        print(f'no test modules in {start}', file=sys.stderr)
        return 1
    times = read_times(times_path)
    pending = ordered(names, start, times)
    outcomes: dict[str, Outcome] = {}
    broken: list[str] = []
    context = multiprocessing.get_context('spawn')
    shares = {name: parts(start, name, split) for name in names}
    workers = min(jobs, sum(shares.values()))
    left = dict(shares)
    with ProcessPoolExecutor(max_workers=workers, mp_context=context) as pool:
        running: dict[Future[Outcome], str] = {
            pool.submit(run_module, str(start), name, part, shares[name]): name
            for name in pending for part in range(shares[name])}
        while running:
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                name = running.pop(future)
                try:
                    outcome = future.result()
                except BrokenProcessPool as error:
                    broken.append(f'{name}: a worker process died ({error})')
                    continue
                except Exception as error:  # the module's run raised past unittest
                    broken.append(f'{name}: {type(error).__name__}: {error}')
                    continue
                left[name] -= 1
                before = outcomes.get(name)
                if before is not None:
                    outcome = Outcome(name, before.run + outcome.run,
                                      before.failures + outcome.failures,
                                      before.errors + outcome.errors,
                                      before.skipped + outcome.skipped,
                                      before.seconds + outcome.seconds, outcome.report)
                outcomes[name] = outcome
                sys.stderr.write(f'{name}\n{outcome.report}')
                sys.stderr.flush()
    outcomes = {name: outcome for name, outcome in outcomes.items() if not left[name]}
    measured = {**times, **{name: o.seconds for name, o in outcomes.items()}}
    write_times(times_path, {name: seconds for name, seconds in measured.items()
                             if name in names})
    total = sum(o.run for o in outcomes.values())
    failures = sum(o.failures for o in outcomes.values())
    errors = sum(o.errors for o in outcomes.values())
    skipped = sum(o.skipped for o in outcomes.values())
    for line in broken:
        print(line, file=sys.stderr)
    for name, outcome in sorted(outcomes.items()):
        if shares[name] == 1 and outcome.seconds > SLOW:
            print(f'{name} took {outcome.seconds:.0f}s as one process; add it to SPLIT in '
                  'tools/checks/unit_tests.py if its tests can run apart', file=sys.stderr)
    print('-' * 70, file=sys.stderr)
    print(f'Ran {total} tests in {len(outcomes)} modules in '
          f'{time.perf_counter() - began:.3f}s ({workers} processes)',
          file=sys.stderr)
    passed = not broken and not failures and not errors and len(outcomes) == len(names)
    details = [f'{label}={count}' for label, count in
               (('failures', failures), ('errors', errors), ('skipped', skipped)) if count]
    if broken:
        details.append(f'modules not run={len(names) - len(outcomes)}')
    print(('OK' if passed else 'FAILED') + (f" ({', '.join(details)})" if details else ''),
          file=sys.stderr)
    return 0 if passed else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--jobs', type=int, default=jobs_default())
    parser.add_argument('--start', type=Path, default=Path('tests'))
    parser.add_argument('--times', type=Path, default=TIMES)
    parser.add_argument('--split', action='append', metavar='MODULE',
                        help='a module to split, in place of the built-in list')
    args = parser.parse_args(argv)
    split = SPLIT if args.split is None else frozenset(args.split)
    # A check run marks its jobs as under its build lock (tools/build/lock.py).
    # The tests build only fixture trees, each with a lock of its own, so
    # they run unmarked, or a test of the lock would find it held.
    for name in (lock.HELD, lock.STEP):
        os.environ.pop(name, None)
    return run(args.start, max(1, args.jobs), args.times, split)


if __name__ == '__main__':
    sys.exit(main())
