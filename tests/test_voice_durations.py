"""Work the voice server keeps off a click's path: clip lengths measured
ahead, and the progress bar redrawn on a thread of its own."""
from pathlib import Path
import threading
import unittest
from unittest import mock

from tools.voice.ui import catalog, server

GUARD = 10.0  # seconds; a hang guard, never reached by a passing run


class CoalescedTests(unittest.TestCase):
    def test_asks_during_a_run_add_one_run_not_one_each(self) -> None:
        started = [threading.Event(), threading.Event()]
        gate = threading.Event()
        runs: list[int] = []

        def run() -> None:
            runs.append(len(runs))
            started[min(len(runs), 2) - 1].set()
            if len(runs) == 1:
                gate.wait(GUARD)

        worker = server.Coalesced(run)
        worker.request()
        self.assertTrue(started[0].wait(GUARD), "first run never started")
        for _ in range(5):
            worker.request()
        gate.set()
        self.assertTrue(started[1].wait(GUARD), "second run never started")
        self.assertEqual(len(runs), 2)
        self.assertFalse(worker._wanted.is_set())


class DurationSourcesTests(unittest.TestCase):
    def test_a_voiced_line_measures_both_clips_and_an_unvoiced_line_only_english(self) -> None:
        # Intent: the Spanish clips are measured up front with the English
        # ones. Why it exists: they were probed one at a time while the bank's
        # JSON was built, so a bank's first open took seconds.
        entries = [
            {"key": "n/m/hlo_1", "path": "n/m/Hlo_1.mp3"},
            {"key": "n/m/hlo_1f", "path": "n/m/Hlo_1F.mp3", "english_path": "n/m/Hlo_1.mp3"},
        ]
        vo, es = Path("/vo"), Path("/es")
        english = lambda entry: (entry["key"], vo / catalog.english_path(entry))  # noqa: E731
        bundle = mock.MagicMock()
        bundle.clip_path = lambda path: es / path
        self.assertEqual(
            server.duration_sources(entries, {"n/m/hlo_1.mp3"}, english, bundle),
            [("n/m/hlo_1", vo / "n/m/Hlo_1.mp3"),
             ("es:n/m/hlo_1", es / "n/m/Hlo_1.mp3"),
             ("n/m/hlo_1f", vo / "n/m/Hlo_1.mp3")],
        )


if __name__ == "__main__":
    unittest.main()
