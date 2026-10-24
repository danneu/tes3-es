"""`just voice-clone`: auto-sample, clone and audition a bank (plan/261023-0940/D7, I5).
The API, the audio tools and the sample build are stubbed."""
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import test_voice_twins
from tools.voice import baseline, tones
from tools.voice.ui import audio, catalog, server, store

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
        for entry in files:
            entry["english"] = f"English of {entry['path']}."
        self.files = files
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

    def test_the_sample_is_the_longest_neutral_lines_that_fit(self) -> None:
        with mock.patch.object(server, "MAX_SAMPLE_SECONDS", 8.0):
            picked = baseline.pick_sample(self.state, baseline.bank_entries(self.state, "d/m"))
        # Hlo_DM002 (5 s), then DM003 (4 s) would pass 8 s, so DM001 (3 s);
        # the twin and the aggressive, pain and fear lines are left out.
        self.assertEqual([entry["path"] for entry in picked],
                         ["d/m/Hlo_DM002.mp3", "d/m/Hlo_DM001.mp3"])

    def test_the_sample_takes_a_repeated_english_line_once(self) -> None:
        # Hlo_DM003 says the same as the longer Hlo_DM002, give or take case and spaces.
        self.files[1]["english"] = "Your actions bring a price on your head."
        self.files[2]["english"] = " your actions bring a price on your head. "
        picked = baseline.pick_sample(self.state, baseline.bank_entries(self.state, "d/m"))
        self.assertEqual([entry["path"] for entry in picked],
                         ["d/m/Hlo_DM002.mp3", "d/m/Hlo_DM001.mp3"])

    def test_the_sample_leaves_out_a_line_that_repeats_a_picked_phrase(self) -> None:
        # Hlo_DM003 shares "you should find a healer" with the longer Hlo_DM002;
        # Hlo_DM001 shares only "you should", which is not the same speech.
        self.files[1]["english"] = "You're ill. You should find a healer, before you infect others."
        self.files[2]["english"] = "Where did you get those wounds? You should find a healer."
        self.files[0]["english"] = "You should leave."
        picked = baseline.pick_sample(self.state, baseline.bank_entries(self.state, "d/m"))
        self.assertEqual([entry["path"] for entry in picked],
                         ["d/m/Hlo_DM002.mp3", "d/m/Hlo_DM001.mp3"])

    def test_a_sample_of_another_tone_takes_that_tones_lines(self) -> None:
        entries = baseline.bank_entries(self.state, "d/m")
        picked = baseline.pick_sample(self.state, entries, "aggressive")
        self.assertEqual([entry["path"] for entry in picked], ["d/m/Atk_DM001.mp3"])

    def test_the_sample_leaves_out_grunts(self) -> None:
        # A Spanish line that reads as its English is a grunt candidate.
        self.files[3]["english"] = self.files[3]["spanish"]
        with self.assertRaisesRegex(baseline.BaselineError, "no aggressive"):
            baseline.pick_sample(self.state, baseline.bank_entries(self.state, "d/m"),
                                 "aggressive")

    def test_a_clone_saves_the_tones_and_auditions_one_line_each(self) -> None:
        takes = baseline.clone(self.state, "d/m")
        saved = self.state.store.voice_for("d/m") or {}
        self.assertEqual(saved["voice_id"], "V1")
        self.assertEqual(saved["voice_name"], "Dark Elf, male (auto, neutral)")
        self.assertEqual(saved["tones"], {name: {"direction": direction} for name, direction
                                          in tones.DEFAULT_DIRECTIONS.items() if direction})
        # Pain lines are grunt candidates, which keep their English: no pain take.
        self.assertEqual([(take.tone, take.path) for take in takes], [
            ("neutral", "d/m/Hlo_DM002.mp3"), ("aggressive", "d/m/Atk_DM001.mp3"),
            ("fear", "d/m/Fle_DM001.mp3")])

    def test_a_tone_clone_gives_that_tone_its_own_voice(self) -> None:
        self.state.store.set_voice("d/m", {"voice_id": "BASE", "voice_name": "base",
                                           "tones": {"aggressive": {"direction": "[gruff]"}}})
        takes = baseline.clone(self.state, "d/m", tone="aggressive")
        saved = self.state.store.voice_for("d/m") or {}
        self.assertEqual(saved["voice_id"], "BASE")
        self.assertEqual(saved["tones"]["aggressive"], {
            "direction": "gruff", "voice_id": "V1",
            "voice_name": "Dark Elf, male (auto, aggressive)"})
        self.assertEqual([(take.tone, take.path) for take in takes],
                         [("aggressive", "d/m/Atk_DM001.mp3")])

    def test_a_tone_clone_needs_a_base_voice_and_no_voice_of_its_own(self) -> None:
        with self.assertRaisesRegex(baseline.BaselineError, "no voice yet"):
            baseline.clone(self.state, "d/m", tone="fear")
        self.state.store.set_voice("d/m", {"voice_id": "BASE",
                                           "tones": {"fear": {"voice_id": "FEAR"}}})
        with self.assertRaisesRegex(baseline.BaselineError, "already has its own voice"):
            baseline.clone(self.state, "d/m", tone="fear")
        self.state.client.add_voice.assert_not_called()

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

    def test_a_voice_left_by_an_interrupted_clone_stops_a_second_clone(self) -> None:
        self.state.client.voices.return_value = [
            {"voice_id": "ORPHAN", "name": "Dark Elf, male (auto, neutral)"}]
        with self.assertRaisesRegex(baseline.BaselineError, "ORPHAN"):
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



class FillTests(unittest.TestCase):
    """`just voice-fill` on a plugin with a male line, its female twin and a
    second line; the API, ffmpeg and the progress refresh are stubbed."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        records = test_voice_twins.pair() + [
            test_voice_twins.info("2", "¿Qué quieres?", "1F", None,
                                  sound="Vo\\n\\m\\Hlo_2.mp3")]
        self.fixture = test_voice_twins.Fixture(self.root, records)
        vo = self.root / "vo"
        (vo / "n" / "m").mkdir(parents=True)
        for name in ("Hlo_1.mp3", "Hlo_2.mp3"):
            (vo / "n" / "m" / name).write_bytes(b"")
        built = catalog.build(vo, [], [("Morrowind", self.fixture.plugin)])
        state = object.__new__(server.State)
        state.store = self.fixture.store
        state.store.set_voice("n/m", {"voice_id": "V1", "voice_name": "Nord"})
        state.tones_path = self.root / "tones.tsv"
        state.spanish_root = self.fixture.audio
        state.vo_root = vo
        state.plugin_dirs = [self.fixture.plugin]
        state.audio_cache = self.fixture.cache
        for entry in built.files:
            self.fixture.cache.put(entry["key"], duration=2.0, loudness=-20.0)
        state.client = mock.MagicMock()
        state.client.has_key = True
        state.client.subscription.return_value = {"character_count": 0,
                                                  "character_limit": 1000}
        state.client.text_to_speech.return_value = b"mp3"
        state._catalog = built
        state._by_path = built.by_path()
        state._by_folded = {path.casefold(): path for path in state._by_path}
        state._catalog_lock = mock.MagicMock()
        state.run_voice_progress = mock.MagicMock()
        self.state = state
        self.enterContext(mock.patch.object(audio, "normalize",
                                            side_effect=lambda raw, out, target:
                                            out.write_bytes(raw.read_bytes())))
        self.enterContext(mock.patch.object(audio, "probe_duration", return_value=2.4))
        self.silence = self.enterContext(mock.patch.object(audio, "silence_profile",
                                                           return_value=(0.0, -20.0)))
        self.enterContext(mock.patch("builtins.print"))

    def sent(self) -> list[str]:
        return [str(call.args[1]) for call in self.state.client.text_to_speech.call_args_list]

    def test_a_fill_voices_every_line_male_lines_first_and_moves_the_twin(self) -> None:
        # The queue puts the twin last; the pool may send its takes in any order.
        queued = baseline.unfilled(self.state, baseline.bank_entries(self.state, "n/m"),
                                   baseline.Report())
        self.assertEqual(queued[-1]["spanish"], "¡Fuera, forastera!")
        report = baseline.fill(self.state, ["n/m"])
        self.assertEqual(report.filled, {"n/m": 3})
        self.assertIn("¡Fuera, forastera!", self.sent())
        made = self.state.store.provenance()
        self.assertEqual({made[path]["review"] for path in made}, {"auto"})
        self.assertEqual(made["n/m/Hlo_1.mp3"]["checks"]["ratio"], 1.2)
        self.assertTrue((self.fixture.audio / "n/m/Hlo_1F.mp3").is_file())
        self.assertEqual(self.fixture.records()[2]["sound_path"], test_voice_twins.OWN)
        self.state.run_voice_progress.assert_called_once()

    def test_an_entry_without_its_file_is_generated_again(self) -> None:
        # A run killed after the entry, before the file (D14).
        self.state.store.set_provenance("n/m/Hlo_2.mp3", {"tool": "elevenlabs",
                                                          "review": "auto", "text": "x"})
        baseline.fill(self.state, ["n/m"])
        self.assertTrue((self.fixture.audio / "n/m/Hlo_2.mp3").is_file())
        self.assertEqual(self.state.store.provenance()["n/m/Hlo_2.mp3"]["text"],
                         "¿Qué quieres?")

    def test_a_rerun_with_nothing_to_generate_finishes_the_twin_moves(self) -> None:
        # A run killed after its clips, before the twin moves (D9, I3).
        with mock.patch.object(baseline, "move_bank_twins", return_value=0):
            baseline.fill(self.state, ["n/m"])
        self.assertEqual(self.fixture.records()[2]["sound_path"], test_voice_twins.MALE)
        calls = len(self.sent())
        baseline.fill(self.state, ["n/m"])
        self.assertEqual(len(self.sent()), calls)
        self.assertEqual(self.fixture.records()[2]["sound_path"], test_voice_twins.OWN)

    def test_a_fill_never_overwrites_a_clip_a_mark_or_a_voice(self) -> None:
        self.fixture.clip("n/m/Hlo_1.mp3", "¡Fuera, forastero!")
        self.state.store.mark_skip("n/m/Hlo_2.mp3", "grunt", self.fixture.audio)
        before = self.state.store.provenance()
        voice = self.state.store.voice_for("n/m")
        baseline.fill(self.state, ["n/m"])
        self.assertEqual(self.sent(), ["¡Fuera, forastera!"])
        after = self.state.store.provenance()
        self.assertEqual({path: after[path] for path in before}, before)
        self.assertEqual((self.fixture.audio / "n/m/Hlo_1.mp3").read_bytes(), b"mp3")
        self.assertFalse((self.fixture.audio / "n/m/Hlo_2.mp3").exists())
        self.assertEqual(self.state.store.voice_for("n/m"), voice)

    def test_a_trial_fills_only_its_limit_spread_over_the_bank(self) -> None:
        report = baseline.fill(self.state, ["n/m"], limit=2)
        self.assertEqual(report.filled, {"n/m": 2})
        self.assertEqual(len(self.sent()), 2)
        self.assertEqual(baseline.spread(list(range(10)), 3), [0, 3, 6])
        self.assertEqual(baseline.spread([1, 2], 5), [1, 2])

    def line(self, path: str) -> dict[str, Any]:
        return next(entry for entry in self.state._catalog.files if entry["path"] == path)

    def test_a_fill_marks_a_grunt_for_review_and_spends_nothing_on_it(self) -> None:
        self.line("n/m/Hlo_2.mp3").update(english="Grrr.", spanish="Grrrr.")
        report = baseline.fill(self.state, ["n/m"])
        self.assertNotIn("Grrrr.", self.sent())
        self.assertEqual(report.marked, {"n/m": 1})
        self.assertEqual(report.filled, {"n/m": 2})
        mark = self.state.store.provenance()["n/m/Hlo_2.mp3"]
        self.assertEqual((mark["tool"], mark["reason"], mark["review"]),
                         ("none", store.GRUNT_SKIP_REASON, "auto"))
        self.assertFalse((self.fixture.audio / "n/m/Hlo_2.mp3").exists())

    def test_a_fill_marks_a_line_no_text_describes(self) -> None:
        self.line("n/m/Hlo_2.mp3").update(english="", spanish="")
        baseline.fill(self.state, ["n/m"])
        self.assertEqual(self.state.store.skip_reason("n/m/Hlo_2.mp3"),
                         store.NO_TEXT_SKIP_REASON)

    def test_a_dry_run_marks_nothing(self) -> None:
        self.line("n/m/Hlo_2.mp3").update(english="Grrr.", spanish="Grrrr.")
        report = baseline.fill(self.state, ["n/m"], dry_run=True)
        self.assertEqual(self.state.store.provenance(), {})
        self.assertEqual(report.marked, {})

    def test_a_grunt_with_a_clip_is_not_marked(self) -> None:
        # A mark the owner turned down left a clip (server.State.voice_mark).
        self.line("n/m/Hlo_2.mp3").update(english="Grrr.", spanish="Grrrr.")
        self.fixture.clip("n/m/Hlo_2.mp3", "Grrrr.")
        baseline.fill(self.state, ["n/m"])
        self.assertFalse(self.state.store.is_skipped("n/m/Hlo_2.mp3"))

    def test_the_run_stops_before_the_floor_when_the_counter_has_not_moved(self) -> None:
        # 1000 credits, 10% kept: 900 to spend. The counter never moves, so
        # only the run's own count can stop it.
        self.state.client.subscription.return_value = {"character_count": 870,
                                                       "character_limit": 1000}
        report = baseline.fill(self.state, ["n/m"])
        self.assertEqual(self.sent(), ["¡Fuera, forastero!"])
        self.assertEqual(report.stopped, "the next line would cross the credit floor")

    def test_a_take_with_a_long_pause_is_a_suspect(self) -> None:
        self.silence.return_value = (1.8, -20.0)
        baseline.fill(self.state, ["n/m"])
        self.assertEqual(self.state.store.provenance()["n/m/Hlo_2.mp3"]["suspect"],
                         ["a 1.8 s pause"])

    def test_a_bank_without_a_voice_stops_before_spending(self) -> None:
        self.state.store.set_voice("n/m", {"voice_id": ""})
        with self.assertRaises(baseline.BaselineError):
            baseline.fill(self.state, ["n/m"])
        self.state.client.text_to_speech.assert_not_called()


class SuspectTests(unittest.TestCase):
    def test_a_ratio_far_from_the_norm_is_suspect_on_longer_lines_only(self) -> None:
        self.assertEqual(baseline.suspicions({"ratio": 3.1, "english": 2.0}, 1.2),
                         ["length ratio 3.1 against the bank's 1.20"])
        self.assertEqual(baseline.suspicions({"ratio": 3.1, "english": 0.5}, 1.2), [])
        self.assertEqual(baseline.suspicions({"ratio": 1.5, "english": 2.0}, 1.2), [])

    def test_a_near_silent_take_is_suspect(self) -> None:
        self.assertEqual(baseline.suspicions({"mean_volume": -55.0}, 1.2),
                         ["near silent (-55.0 dB)"])


if __name__ == "__main__":
    unittest.main()
