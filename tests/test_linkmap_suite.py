"""Collect linkmap/tests into the repo's test run.

`python3 -m unittest discover -s tests` only walks tests/; the hyperlink
manifest keeps its own tests beside its code (linkmap/README.md), and this
load_tests hook adds them to the same run.
"""

import unittest
from pathlib import Path
from support import ROOT  # noqa: E402,F401  (puts the tools on sys.path)

LINKMAP_TESTS = ROOT / 'linkmap' / 'tests'


def load_tests(loader: unittest.TestLoader, standard_tests: unittest.TestSuite,
               pattern: str | None) -> unittest.TestSuite:
    for path in sorted(LINKMAP_TESTS.glob('test_*.py')):
        standard_tests.addTests(_load(loader, path))
    return standard_tests


def _load(loader: unittest.TestLoader, path: Path) -> unittest.TestSuite:
    import importlib.util
    spec = importlib.util.spec_from_file_location(f'linkmap_tests.{path.stem}', path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return loader.loadTestsFromModule(module)
