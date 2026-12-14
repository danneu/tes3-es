"""TOOL-0863: one lock on a checkout's built files (tools/build/lock.py),
held by every build, `just clean` and a whole check run; a holder's own
steps take no lock of their own."""
from __future__ import annotations

import fcntl
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
from typing import TextIO
import unittest
from unittest import mock

from fixture_layers import Declared, build, checkout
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
        os.environ.pop(lock.STEP, None)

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
        self.assertEqual(heard, ['waiting for another build or check run to finish'])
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
        for env in (rebuild.step_env({}, 1, None), rebuild.child_env(1)):
            self.assertEqual((env[lock.HELD], env[lock.STEP]), ('1', '1'))

    def test_holding_marks_this_process_and_puts_it_back(self) -> None:
        # A check run marks every child it starts with `HELD` alone: its
        # checks are no build's steps (tools/build/record.py#building).
        with lock.holding(self.tree, print):
            self.assertEqual(os.environ.get(lock.HELD), '1')
            self.assertNotIn(lock.STEP, os.environ)
            with self.path.open('a') as handle, self.assertRaises(BlockingIOError):
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.assertNotIn(lock.HELD, os.environ)
        self.other_holder()

    def test_a_builder_under_a_holder_does_not_wait(self) -> None:
        # No deadlock: a job of a run that holds the lock starts a builder,
        # which finds the mark and takes no lock of its own.
        checkout(self.root)
        with lock.holding(self.tree, print):
            done = subprocess.run(
                [sys.executable, '-m', 'tools.build.lock', sys.executable, '-c',
                 f'import os, sys; sys.exit(0 if os.environ.get({lock.STEP!r}) else 5)'],
                cwd=self.root, stderr=subprocess.PIPE, text=True, timeout=60, check=False)
        self.assertEqual((done.returncode, done.stderr), (0, ''))

    @unittest.skipUnless(shutil.which('just'), 'just is required to run the recipe')
    def test_just_clean_waits_for_the_holder(self) -> None:
        checkout(self.root)
        built = self.tree.out('core') / 'core.esp'
        built.parent.mkdir(parents=True)
        built.write_text('built')
        handle = self.other_holder()
        env = {k: v for k, v in os.environ.items() if k not in (lock.HELD, lock.STEP)}
        clean = subprocess.Popen(['just', 'clean'], cwd=self.root, env=env,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        try:
            assert clean.stderr is not None
            # The line comes as it starts to wait; the files are still there.
            self.assertEqual(clean.stderr.readline().strip(),
                             'waiting for another build or check run to finish')
            self.assertTrue(built.is_file())
            self.assertIsNone(clean.poll())
            fcntl.flock(handle, fcntl.LOCK_UN)
            self.assertEqual(clean.wait(60), 0)
        finally:
            if clean.poll() is None:
                clean.kill()
                clean.wait()
            assert clean.stderr is not None
            clean.stderr.close()
        self.assertFalse(built.exists())
        # The lock file outlives the clean, so the next holder locks the
        # same file as a waiter still holding it.
        self.assertTrue(self.path.is_file())


if __name__ == '__main__':
    unittest.main()
