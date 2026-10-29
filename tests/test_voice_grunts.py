"""Grunt candidates: text equality proposes, the owner marks (plan/261023-0940/D4)."""
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tools.voice import pronounce
from tools.voice.ui import catalog, server, store


def line(path: str, english: str, spanish: str) -> dict[str, Any]:
    return {"path": path, "key": path[:-4].lower(), "group": "h/f", "english": english,
            "spanish": spanish, "sources": []}


class GruntCandidateTests(unittest.TestCase):
    def test_spanish_that_reads_as_the_english_is_proposed(self) -> None:
        self.assertTrue(catalog.grunt_candidate(line("h/f/Hit_HF001.mp3", "Arrgh.", "¡Arrgh!")))
        # A word, not a grunt: proposed all the same; the owner tells them apart.
        self.assertTrue(catalog.grunt_candidate(line("h/f/Fle_HF005.mp3", "No!", "¡No!")))

    def test_a_laugh_respelled_in_spanish_is_proposed(self) -> None:
        self.assertTrue(catalog.grunt_candidate(line("b/f/Atk_BF001.mp3", "Ha-ha!", "¡Ja, ja!")))
        self.assertTrue(catalog.grunt_candidate(line("v/CrAtk_vRF004.mp3", "Harragh!",
                                                     "¡Jarragh!")))

    def test_every_pain_line_is_proposed_even_when_its_text_names_the_sound(self) -> None:
        self.assertTrue(catalog.grunt_candidate(line("h/f/Hit_HF003.mp3", "Grunt.", "Gruñido.")))

    def test_an_english_line_that_names_a_sound_is_proposed(self) -> None:
        # The Spanish names the sound too, so it never reads as the English.
        self.assertTrue(catalog.grunt_candidate(line("h/f/Idl_HF007.mp3", "Humm.", "Canturreo.")))
        self.assertTrue(catalog.grunt_candidate(line("h/f/Idl_HF006.mp3", "Whistle", "Silbido.")))
        # A one-word line that says a word is not.
        self.assertFalse(catalog.grunt_candidate(line("h/f/Idl_HF009.mp3", "Strange.", "Qué raro.")))

    def test_a_bracketed_stage_direction_is_proposed(self) -> None:
        # DEC-0538(3) brackets a direction; ElevenLabs drops bracketed text
        # as audio tags, so a take of it sends nothing.
        self.assertTrue(catalog.grunt_candidate(line("o/m/Idl_OM007.mp3", "Clearing throat.",
                                                     "[Se aclara la garganta]")))
        # Words around a bracket are speech.
        self.assertFalse(catalog.grunt_candidate(line("o/m/Idl_OM008.mp3", "Hmm. Strange.",
                                                      "[Suspira] Qué raro.")))

    def test_a_translated_or_empty_line_is_not(self) -> None:
        self.assertFalse(catalog.grunt_candidate(line("h/f/Fle_HF001.mp3", "Help!", "¡Socorro!")))
        self.assertFalse(catalog.grunt_candidate(line("h/f/Hit_HF002.mp3", "", "")))


class ServerFlagTests(unittest.TestCase):
    """The flag marks nothing, and a mark or a clip clears it."""

    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.entry = line("h/f/Fle_HF005.mp3", "No!", "¡No!")
        self.groan = line("h/f/Hit_HF003.mp3", "Groan.", "Gemido.")
        self.words = line("h/f/Fle_HF001.mp3", "Help!", "¡Socorro!")
        files = [self.entry, self.groan, self.words]
        state = object.__new__(server.State)
        state.store = store.Store(root / "work", root / "voices.json", root / "provenance.json")
        state.tones_path = root / "tones.tsv"
        state.pronunciations = pronounce.Table(root / "pronunciations.tsv")
        state.spanish_root = root / "es"
        state.run_voice_progress = mock.MagicMock()
        state.audio_cache = mock.MagicMock()
        state.vo_root = root / "vo"
        state._catalog = catalog.Catalog(files=files, groups=[])
        state._by_path = {entry["path"]: entry for entry in files}
        state._by_folded = {entry["path"].casefold(): entry["path"] for entry in files}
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

    def test_the_bank_click_marks_every_candidate_and_no_other_line(self) -> None:
        clip = self.state.spanish_root / self.entry["path"]
        clip.parent.mkdir(parents=True)
        clip.write_bytes(b"mp3")
        self.assertEqual(self.state.skip_group("h/f", None, grunts=True), 1)
        self.assertEqual(self.state.store.skip_reason(self.groan["path"]),
                         store.GRUNT_SKIP_REASON)
        # A voiced candidate keeps its clip; a translated line is no candidate.
        self.assertIsNone(self.state.store.skip_reason(self.entry["path"]))
        self.assertIsNone(self.state.store.skip_reason(self.words["path"]))

    def test_a_line_names_the_voice_its_tone_speaks_with(self) -> None:
        # Voice-ui checks a take against this voice, not the bank's base voice.
        self.state.store.set_voice("h/f", {"voice_id": "BASE",
                                           "tones": {"fear": {"voice_id": "FEAR"}}})
        shown = self.state.file_json(self.entry, with_duration=False)
        self.assertEqual(shown["tone_voice_id"], "FEAR")
        shown = self.state.file_json(self.groan, with_duration=False)
        self.assertEqual(shown["tone_voice_id"], "BASE")

    def test_a_voiced_line_is_no_candidate(self) -> None:
        clip = self.state.spanish_root / self.entry["path"]
        clip.parent.mkdir(parents=True)
        clip.write_bytes(b"mp3")
        self.assertFalse(self.flag())


if __name__ == "__main__":
    unittest.main()
