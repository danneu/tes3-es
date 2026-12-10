"""TOOL-XXXX: one build at a time writes a checkout's built files
(tools/build/lock.py); a holder's own steps take no lock of their own."""
from __future__ import annotations

import fcntl
import os
from pathlib import Path
import sys
import tempfile
import threading
from typing import TextIO
import unittest
from unittest import mock

from fixture_layers import Declared, build
from tools.build import lock
from tools.layout import TMP, Tree
from tools.voice import rebuild

# A command that fails (exit 3) unless the build lock is free to take,
# and exits 4 unless it runs as the lock's holder.
PROBE = ('import fcntl, os, sys\n'
         'sys.exit(4) if os.environ.get(sys.argv[2]) != "1" else None\n'
         'h = open(sys.argv[1], "a")\n'
         'try:\n'
         '    fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)\n'
         'except BlockingIOError:\n'
         '    sys.exit(3)\n')


class LockTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.tree: Tree = build(self.root, Declared('core'))
        self.path = self.root / TMP / lock.LOCK
        self.path.parent.mkdir(parents=True, exist_ok=True)
        environ = mock.patch.dict(os.environ)
        environ.start()
        self.addCleanup(environ.stop)
        os.environ.pop(lock.HELD, None)

    def other_holder(self) -> TextIO:
        """Hold the lock through a handle of its own, as another process."""
        handle = self.path.open('a')
        self.addCleanup(handle.close)
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return handle

    def test_a_second_builder_waits_for_the_first(self) -> None:
        handle = self.other_holder()
        heard: list[str] = []
        entered = threading.Event()

        def second() -> None:
            with lock.held(self.tree, heard.append):
                entered.set()
        thread = threading.Thread(target=second)
        thread.start()
        self.assertFalse(entered.wait(0.3))
        self.assertEqual(heard, ['waiting for another build to finish'])
        fcntl.flock(handle, fcntl.LOCK_UN)
        thread.join(10)
        self.assertTrue(entered.is_set())

    def test_a_holders_step_takes_no_lock(self) -> None:
        self.other_holder()
        os.environ[lock.HELD] = '1'
        heard: list[str] = []
        with lock.held(self.tree, heard.append):
            pass
        self.assertEqual(heard, [])

    def test_run_holds_the_lock_and_marks_its_command(self) -> None:
        probe = [sys.executable, '-c', PROBE, str(self.path), lock.HELD]
        # The command runs as the holder, and no other process can take
        # the lock while it runs.
        self.assertEqual(lock.run(self.tree, probe), 3)
        self.assertEqual(lock.run(self.tree, [sys.executable, '-c', 'raise SystemExit(5)']), 5)
        # Free again once the command ended.
        handle = self.other_holder()
        fcntl.flock(handle, fcntl.LOCK_UN)

    def test_every_rebuild_step_runs_as_the_holder(self) -> None:
        self.assertEqual(rebuild.step_env({}, 1, None)[lock.HELD], '1')
        self.assertEqual(rebuild.child_env(1)[lock.HELD], '1')


if __name__ == '__main__':
    unittest.main()
