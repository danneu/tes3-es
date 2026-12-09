"""The dry-run slot cap (tools/edit/slots.py) and where batch takes a slot."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

from tools.edit import batch, slots

# A child that takes one slot of the folder its argument names, says so and
# holds it until it is killed.
HOLDER = """
import sys, time
from pathlib import Path
from tools.edit import slots
with slots.held(Path(sys.argv[1]), 1, lambda _text: None):
    print('held', flush=True)
    time.sleep(600)
"""


class CapTests(unittest.TestCase):
    def test_default(self) -> None:
        self.assertEqual(slots.cap({}), slots.DEFAULT)

    def test_override(self) -> None:
        self.assertEqual(slots.cap({slots.ENV: '5'}), 5)

    def test_bad_override(self) -> None:
        for raw in ('0', '-1', 'many'):
            with self.assertRaises(ValueError):
                slots.cap({slots.ENV: raw})


class HeldTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.where = Path(temp.name) / 'locks'

    def test_cap_holds_across_threads(self) -> None:
        # flock locks an open file, not a process: two threads' own opens
        # conflict as two processes' would.
        cap, workers = 2, 6
        lock = threading.Lock()
        running = peak = 0
        notes: list[str] = []

        def work() -> None:
            nonlocal running, peak
            with slots.held(self.where, cap, notes.append, poll=0.01):
                with lock:
                    running += 1
                    peak = max(peak, running)
                time.sleep(0.05)
                with lock:
                    running -= 1

        threads = [threading.Thread(target=work) for _ in range(workers)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(peak, cap)
        self.assertTrue(notes)
        self.assertTrue(all(n == 'batch: waiting for a dry-run slot (2 in use)'
                            for n in notes))

    def test_freed_when_block_ends(self) -> None:
        with slots.held(self.where, 1, self.fail) as number:
            self.assertEqual(number, 0)
        with slots.held(self.where, 1, self.fail) as number:
            self.assertEqual(number, 0)

    def test_freed_when_holder_is_killed(self) -> None:
        root = Path(__file__).resolve().parent.parent
        child = subprocess.Popen([sys.executable, '-c', HOLDER, str(self.where)],
                                 cwd=root, stdout=subprocess.PIPE, text=True,
                                 env={**os.environ, 'PYTHONPATH': str(root)})
        self.addCleanup(child.wait)
        self.addCleanup(child.kill)
        assert child.stdout is not None
        self.assertEqual(child.stdout.readline().strip(), 'held')
        notes: list[str] = []
        timer = threading.Timer(0.2, lambda: os.kill(child.pid, signal.SIGKILL))
        timer.start()
        self.addCleanup(timer.cancel)
        with slots.held(self.where, 1, notes.append, poll=0.01) as number:
            self.assertEqual(number, 0)
        self.assertEqual(notes, ['batch: waiting for a dry-run slot (1 in use)'])
        child.stdout.close()


class BatchSlotTests(unittest.TestCase):
    """Only a command-line `apply --dry-run` takes a slot."""

    @contextmanager
    def watched(self) -> Iterator[list[int]]:
        taken: list[int] = []

        @contextmanager
        def fake(_where: Path, cap: int, _note: object) -> Iterator[int]:
            taken.append(cap)
            yield 0

        with mock.patch.object(slots, 'held', fake), \
                mock.patch.object(batch, 'main', return_value=0) as main:
            yield taken
        self.assertTrue(main.called)

    def test_dry_run_takes_one(self) -> None:
        with mock.patch.dict(os.environ, {slots.ENV: '4'}), self.watched() as taken:
            self.assertEqual(batch.cli(['apply', 'b.json', '--layer', 'x', '--dry-run']), 0)
        self.assertEqual(taken, [4])

    def test_others_take_none(self) -> None:
        for argv in (['apply', 'b.json', '--layer', 'x'],
                     ['apply-each', 'b.json', '--dry-run'],
                     ['extract', 'r.tsv', 'o.json']):
            with self.subTest(argv=argv), self.watched() as taken:
                batch.cli(argv)
            self.assertEqual(taken, [])

    def test_bad_cap_refuses(self) -> None:
        with mock.patch.dict(os.environ, {slots.ENV: '0'}), \
                mock.patch.object(batch, 'main') as main, \
                mock.patch('sys.stderr'):
            self.assertEqual(batch.cli(['apply', 'b.json', '--dry-run']), 2)
        main.assert_not_called()

    def test_finish_path_takes_none(self) -> None:
        # `apply-each` calls `main` in-process for each file; `main` itself
        # never takes a slot.
        with mock.patch.object(slots, 'held') as held, \
                mock.patch.object(batch, 'apply', return_value=0) as apply, \
                mock.patch('sys.stdout'), mock.patch('sys.stderr'):
            self.assertEqual(batch.main(['apply-each', 'a.json', 'b.json', '--dry-run']), 0)
        self.assertEqual(apply.call_count, 2)
        held.assert_not_called()


if __name__ == '__main__':
    unittest.main()
