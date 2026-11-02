"""The voice UI's directory cache: listings and candidates stay true to the
disk, however the files change (tools/voice/ui/dircache.py)."""
import os
import tempfile
import time
import unittest
from pathlib import Path

from tools.voice.ui import dircache, store

TAKE = "01900000-0000-7000-8000-000000000001"
LATER = "01900000-0000-7000-8000-000000000002"


def age(directory: Path) -> None:
    """Move a directory's mtime past the racy window, so its listing is cached."""
    old = time.time_ns() - 2 * dircache.RACY_NS
    os.utime(directory, ns=(old, old))


class DirCacheCase(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.store = store.Store(self.root / "work")
        self.path = "h/m/Hlo_HM001.mp3"
        self.directory = self.store.candidate_dir(self.path)

    def write_take(self, candidate_id: str, text: str) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
        store.write_json(self.directory / f"{candidate_id}.json",
                         {"text": text, "suspect": []})
        (self.directory / f"{candidate_id}.mp3").write_bytes(b"mp3")

    def test_a_cached_directory_shows_takes_written_outside_the_server(self) -> None:
        self.write_take(TAKE, "Hola.")
        age(self.directory)
        self.assertEqual(["Hola."], [c["text"] for c in self.store.candidates(self.path)])
        self.write_take(LATER, "Buenas.")
        self.assertEqual(["Hola.", "Buenas."],
                         [c["text"] for c in self.store.candidates(self.path)])
        store.write_json(self.directory / f"{TAKE}.json", {"text": "Adiós."})
        self.assertEqual(["Adiós.", "Buenas."],
                         [c["text"] for c in self.store.candidates(self.path)])

    def test_a_directory_changed_within_the_racy_window_is_read_again(self) -> None:
        # Intent: two changes a coarse clock stamps alike are both seen.
        # Scenario: a take lands, is listed, then a second lands with the
        # directory's mtime unchanged.
        self.write_take(TAKE, "Hola.")
        stamp = self.directory.stat().st_mtime_ns
        self.assertEqual([TAKE], self.store.candidate_ids(self.path))
        self.write_take(LATER, "Buenas.")
        os.utime(self.directory, ns=(stamp, stamp))
        self.assertEqual([TAKE, LATER], self.store.candidate_ids(self.path))

    def test_changing_a_returned_candidate_leaves_the_cache_alone(self) -> None:
        self.write_take(TAKE, "Hola.")
        age(self.directory)
        first = self.store.candidates(self.path)
        first[0]["unheard"] = True
        first[0]["suspect"].append("a 1.8 s pause")
        again = self.store.candidates(self.path)[0]
        self.assertNotIn("unheard", again)
        self.assertEqual([], again["suspect"])


if __name__ == "__main__":
    unittest.main()
