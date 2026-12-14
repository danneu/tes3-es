"""Shared runner fixtures: an interruptible job and a one-layer tree with one fake
traced check (tests/test_check_cache.py, tests/test_check_cache_review.py)."""
import contextlib
import io
import os
from pathlib import Path
import select
import sys
import tempfile
import unittest
from typing import Any, Iterator, TypeAlias
from unittest.mock import patch

from fixture_layers import Declared, build, write
from tools.checks import runner
from tools.repo import ROOT

JsonObject: TypeAlias = dict[str, Any]

# A job that tells the test when it can interrupt the runner. The sleep
# bounds the damage if the runner fails to stop the child.
SLEEPER = """
import os, sys, time
with open(sys.argv[1], 'w') as ready:
    ready.write(str(os.getpid()))
time.sleep(60)
"""


@contextlib.contextmanager
def interrupt_job(pipe: Path) -> Iterator[list[int]]:
    """Interrupt the pool once its child is alive, without a second job
    whose scheduling could depend on the very job it must interrupt."""
    os.mkfifo(pipe)
    pids: list[int] = []
    with open(pipe, 'r+b', buffering=0) as ready:
        def interrupt(*args: Any, **kwargs: Any) -> None:
            if not select.select([ready], [], [], 10)[0]:
                raise AssertionError('child did not send its pid')
            pid = int(ready.read(32))
            os.kill(pid, 0)
            pids.append(pid)
            raise KeyboardInterrupt

        with patch.object(runner, 'wait', interrupt):
            yield pids


# A fake `typecheck`: imports `tools` (which starts the recorder), a module
# of the fixture, reads every plugin file it lists, a keep file, an
# optional keep file it only probes, and one environment variable.
CHECK = '''
import os, pathlib, sys
import tools
import fixturemod
for path in sorted(pathlib.Path(sys.argv[1]).glob("*.json")):
    path.read_text()
pathlib.Path("rules/check-keep.tsv").read_text()
optional = pathlib.Path("rules/optional-keep.tsv")
if optional.exists():
    optional.read_text()
os.environ.get("FIXTURE_SETTING")
pathlib.Path("tmp/report.tsv").write_text("report\\n")
print(f"typecheck: {fixturemod.COUNT} kind mismatches")
'''


class CacheFixture(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        self.plugin = self.tree.plugin_dirs('core')[0]
        write(self.plugin / 'dialogue.json', '[]')
        write(self.root / 'rules' / 'check-keep.tsv', 'id\tnote\n')
        write(self.root / 'fixturemod.py', 'COUNT = 0\n')
        (self.root / 'tmp').mkdir(exist_ok=True)
        # The fixture is no git checkout: the tree is a constant, and there
        # is no outside input.
        for name, value in (('worktree_tree', 'tree'), ('fingerprint', {})):
            patcher = patch.object(runner, name, lambda *_a, v=value: v)
            patcher.start()
            self.addCleanup(patcher.stop)
        # No bytecode folders: a first run creating one changes a directory
        # the import system searched, which stores nothing.
        env = patch.dict(os.environ, {'PYTHONPATH': str(ROOT), 'FIXTURE_SETTING': 'a',
                                      'PYTHONDONTWRITEBYTECODE': '1'})
        env.start()
        self.addCleanup(env.stop)
        self.runs = 0

    def commands(self, script: str = CHECK) -> dict[str, list[str]]:
        return {'typecheck': [sys.executable, '-c', script, str(self.plugin)]}

    def run_checks(self, reuse: bool = True, script: str = CHECK) -> JsonObject:
        self.runs += 1
        out = self.root / 'receipts' / f'run{self.runs}'
        with contextlib.redirect_stdout(io.StringIO()):
            return runner.execute(self.tree, 'core', out, self.commands(script), reuse=reuse)

    def row(self, receipt: JsonObject) -> JsonObject:
        return receipt['checks'][0]

    def assert_misses(self, change: Any, reason: str) -> None:
        """A first run saves an entry, a second reuses it; after `change`,
        the third runs the check again and says why."""
        first = self.run_checks()
        self.assertTrue(first['passed'])
        self.assertEqual(self.row(first)['stored'], True)
        second = self.row(self.run_checks())
        self.assertEqual((second['reused_from'], second['cache']), ('run1', 'hit'))
        change()
        third = self.row(self.run_checks())
        self.assertIsNone(third['reused_from'])
        self.assertIn(reason, third['cache'])
        self.assertEqual(third['stored'], True)
