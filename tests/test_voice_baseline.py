"""`just voice-clone`: auto-sample, clone and audition a bank (plan/261023-0940/D7, I5).
The API, the audio tools and the sample build are stubbed."""
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tools.voice import baseline, tones
from tools.voice.ui import catalog, server, store

DURATIONS: dict[str, float] = {
    "d/m/hlo_dm001": 3.0, "d/m/hlo_dm002": 5.0, "d/m/hlo_dm003": 4.0,
    "d/m/atk_dm001": 9.0, "d/m/hit_dm001": 1.0, "d/m/fle_dm001": 2.0,
}


def line(path: str, spanish: str, twin_of: str | None = None) -> dict[str, Any]:
    entry: dict[str, Any] = {"path": path, "key": path[:-4].lower(), "group": "d/m",
                             "english": "English.", "spanish": spanish, "sources": []}
    if twin_of:
        entry.update(twin_of=twin_of, english_path=twin_of, key=twin_of[:-4].lower())
    return entry


class CloneTests(unittest.TestCase):
    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        files = [line("d/m/Hlo_DM001.mp3", "Hola."), line("d/m/Hlo_DM002.mp3", "Buenos días."),
                 line("d/m/Hlo_DM003.mp3", "¿Qué quieres?"), line("d/m/Atk_DM001.mp3", "¡Muere!"),
                 line("d/m/Hit_DM001.mp3", "¡Ay!"), line("d/m/Fle_DM001.mp3", "¡Socorro!"),
                 line("d/m/Hlo_DM001F.mp3", "Hola.", twin_of="d/m/Hlo_DM001.mp3")]
        state = object.__new__(server.State)
        state.vo_root = root / "vo"
        for entry in files:
            english = state.vo_root / catalog.english_path(entry)
            english.parent.mkdir(parents=True, exist_ok=True)
            english.write_bytes(b"mp3")
        state.store = store.Store(root / "work", root / "voices.json", root / "provenance.json")
        state.tones_path = root / "tones.tsv"
        state.audio_cache = mock.MagicMock()
        state.audio_cache.duration.side_effect = lambda key, path: DURATIONS[key]
        state.client = mock.MagicMock()
        state.client.has_key = True
        state.client.subscription.return_value = {"voice_limit": 30, "voice_slots_used": 29}
        state.client.add_voice.return_value = {"voice_id": "V1", "requires_verification": False}
        state.client.voices.return_value = []
        state._catalog = catalog.Catalog(files=files, groups=[
            {"key": "d/m", "label": "Dark Elf, male", "kind": "bank"},
            {"key": "Misc/x", "label": "Misc/x", "kind": "misc"}])
        state._by_path = {entry["path"]: entry for entry in files}
        state._by_folded = {path.casefold(): path for path in state._by_path}
        state._catalog_lock = mock.MagicMock()
        state.build_sample = mock.MagicMock(return_value={"sample": store.uuid7()})
        state.store.write_sample("d/m", state.build_sample.return_value["sample"],
                                 {}).write_bytes(b"mp3")
        state.generate = mock.MagicMock(side_effect=lambda path: {"candidate": f"c-{path}"})
        self.state = state
        self.enterContext(mock.patch("builtins.print"))

    def test_the_sample_is_the_longest_calm_lines_that_fit(self) -> None:
        with mock.patch.object(server, "MAX_SAMPLE_SECONDS", 8.0):
            picked = baseline.pick_sample(self.state, baseline.bank_entries(self.state, "d/m"))
        # Hlo_DM002 (5 s), then DM003 (4 s) would pass 8 s, so DM001 (3 s);
        # the twin and the aggressive, pain and fear lines are left out.
        self.assertEqual([entry["path"] for entry in picked],
                         ["d/m/Hlo_DM002.mp3", "d/m/Hlo_DM001.mp3"])

    def test_a_clone_saves_the_tones_and_auditions_one_line_each(self) -> None:
        takes = baseline.clone(self.state, "d/m")
        saved = self.state.store.voice_for("d/m") or {}
        self.assertEqual(saved["voice_id"], "V1")
        self.assertEqual(saved["voice_name"], "Dark Elf, male (auto, calm)")
        self.assertEqual(saved["tones"], {name: {"direction": direction} for name, direction
                                          in tones.DEFAULT_DIRECTIONS.items() if direction})
        self.assertEqual([(take.tone, take.path) for take in takes], [
            ("calm", "d/m/Hlo_DM002.mp3"), ("aggressive", "d/m/Atk_DM001.mp3"),
            ("fear", "d/m/Fle_DM001.mp3"), ("pain", "d/m/Hit_DM001.mp3")])

    def test_a_dry_run_clones_nothing(self) -> None:
        self.assertEqual(baseline.clone(self.state, "d/m", dry_run=True), [])
        self.state.client.add_voice.assert_not_called()
        self.assertIsNone(self.state.store.voice_for("d/m"))

    def test_a_full_account_stops_before_cloning(self) -> None:
        self.state.client.subscription.return_value = {"voice_limit": 30, "voice_slots_used": 30}
        with self.assertRaises(baseline.BaselineError):
            baseline.clone(self.state, "d/m")
        self.state.client.add_voice.assert_not_called()
        self.assertIsNone(self.state.store.voice_for("d/m"))

    def test_a_bank_with_a_voice_or_a_misc_group_is_refused(self) -> None:
        self.state.store.set_voice("d/m", {"voice_id": "OLD"})
        with self.assertRaises(baseline.BaselineError):
            baseline.clone(self.state, "d/m")
        with self.assertRaises(baseline.BaselineError):
            baseline.clone(self.state, "Misc/x")
        self.assertEqual((self.state.store.voice_for("d/m") or {})["voice_id"], "OLD")
        self.state.client.add_voice.assert_not_called()


if __name__ == "__main__":
    unittest.main()
