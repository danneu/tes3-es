"""Grunt candidates: text equality proposes, the owner marks (plan/261023-0940/D4)."""
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tools.voice.ui import catalog, server, store


def line(path: str, english: str, spanish: str) -> dict[str, Any]:
    return {"path": path, "key": path[:-4].lower(), "group": "h/f", "english": english,
            "spanish": spanish, "sources": []}


class GruntCandidateTests(unittest.TestCase):
    def test_spanish_that_reads_as_the_english_is_proposed(self) -> None:
        self.assertTrue(catalog.grunt_candidate(line("h/f/Hit_HF001.mp3", "Arrgh.", "¡Arrgh!")))
        # A word, not a grunt: proposed all the same; the owner tells them apart.
        self.assertTrue(catalog.grunt_candidate(line("h/f/Fle_HF005.mp3", "No!", "¡No!")))

    def test_a_translated_or_empty_line_is_not(self) -> None:
        self.assertFalse(catalog.grunt_candidate(line("h/f/Fle_HF001.mp3", "Help!", "¡Socorro!")))
        self.assertFalse(catalog.grunt_candidate(line("h/f/Hit_HF002.mp3", "", "")))


class ServerFlagTests(unittest.TestCase):
    """The flag marks nothing, and a mark or a clip clears it."""

    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.entry = line("h/f/Fle_HF005.mp3", "No!", "¡No!")
        state = object.__new__(server.State)
        state.store = store.Store(root / "work", root / "voices.json", root / "provenance.json")
        state.tones_path = root / "tones.tsv"
        state.spanish_root = root / "es"
        state.run_voice_progress = mock.MagicMock()
        state.audio_cache = mock.MagicMock()
        state.vo_root = root / "vo"
        state._catalog = catalog.Catalog(files=[self.entry], groups=[])
        state._by_path = {self.entry["path"]: self.entry}
        state._by_folded = {self.entry["path"].casefold(): self.entry["path"]}
        state._catalog_lock = mock.MagicMock()
        self.state = state

    def flag(self) -> bool:
        return bool(self.state.file_json(self.entry, with_duration=False)["grunt_candidate"])

    def test_a_candidate_stays_unmarked_until_the_owner_marks_it(self) -> None:
        self.assertTrue(self.flag())
        self.assertEqual(self.state.store.provenance(), {})
        self.state.mark_skip(self.entry["path"], store.GRUNT_SKIP_REASON)
        self.assertFalse(self.flag())
        self.assertEqual(self.state.store.skip_reason(self.entry["path"]),
                         store.GRUNT_SKIP_REASON)

    def test_a_voiced_line_is_no_candidate(self) -> None:
        clip = self.state.spanish_root / self.entry["path"]
        clip.parent.mkdir(parents=True)
        clip.write_bytes(b"mp3")
        self.assertFalse(self.flag())


if __name__ == "__main__":
    unittest.main()
