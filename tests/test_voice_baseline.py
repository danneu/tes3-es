"""`just voice-clone`: auto-sample, clone and audition a bank (plan/261023-0940/D7, I5).
The API, the audio tools and the sample build are stubbed."""
import shutil
import subprocess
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
        state = test_voice_twins.bare_state()
        state.vo_root = root / "vo"
        for entry in files:
            english = state.vo_root / catalog.english_path(entry)
            english.parent.mkdir(parents=True, exist_ok=True)
            english.write_bytes(b"mp3")
        self.bundle = test_voice_twins.bundle(root)
        self.bundle.audio_cache.duration.side_effect = lambda key, path: DURATIONS[key]
        state.bundles = {"core": self.bundle}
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
        self.bundle.store.write_sample("d/m", state.build_sample.return_value["sample"],
                                       {}).write_bytes(b"mp3")
        state.generate = mock.MagicMock(side_effect=lambda path: {"candidate": f"c-{path}"})
        self.state = state
        self.enterContext(mock.patch("builtins.print"))

    def test_the_sample_is_the_longest_neutral_lines_that_fit(self) -> None:
        with mock.patch.object(server, "MAX_SAMPLE_SECONDS", 8.0):
            picked = baseline.pick_sample(self.state, baseline.fill_entries(self.state, "d/m"))
        # Hlo_DM002 (5 s), then DM003 (4 s) would pass 8 s, so DM001 (3 s);
        # the twin and the aggressive, pain and fear lines are left out.
        self.assertEqual([entry["path"] for entry in picked],
                         ["d/m/Hlo_DM002.mp3", "d/m/Hlo_DM001.mp3"])

    def test_the_sample_takes_a_repeated_english_line_once(self) -> None:
        # Hlo_DM003 says the same as the longer Hlo_DM002, give or take case and spaces.
        self.files[1]["english"] = "Your actions bring a price on your head."
        self.files[2]["english"] = " your actions bring a price on your head. "
        picked = baseline.pick_sample(self.state, baseline.fill_entries(self.state, "d/m"))
        self.assertEqual([entry["path"] for entry in picked],
                         ["d/m/Hlo_DM002.mp3", "d/m/Hlo_DM001.mp3"])

    def test_the_sample_leaves_out_a_line_that_repeats_a_picked_phrase(self) -> None:
        # Hlo_DM003 shares "you should find a healer" with the longer Hlo_DM002;
        # Hlo_DM001 shares only "you should", which is not the same speech.
        self.files[1]["english"] = "You're ill. You should find a healer, before you infect others."
        self.files[2]["english"] = "Where did you get those wounds? You should find a healer."
        self.files[0]["english"] = "You should leave."
        picked = baseline.pick_sample(self.state, baseline.fill_entries(self.state, "d/m"))
        self.assertEqual([entry["path"] for entry in picked],
                         ["d/m/Hlo_DM002.mp3", "d/m/Hlo_DM001.mp3"])

    def test_a_sample_of_another_tone_takes_that_tones_lines(self) -> None:
        entries = baseline.fill_entries(self.state, "d/m")
        picked = baseline.pick_sample(self.state, entries, "aggressive")
        self.assertEqual([entry["path"] for entry in picked], ["d/m/Atk_DM001.mp3"])

    def test_the_sample_leaves_out_grunts(self) -> None:
        # A Spanish line that reads as its English is a grunt candidate.
        self.files[3]["english"] = self.files[3]["spanish"]
        with self.assertRaisesRegex(baseline.BaselineError, "no aggressive"):
            baseline.pick_sample(self.state, baseline.fill_entries(self.state, "d/m"),
                                 "aggressive")

    def test_a_clone_saves_the_tones_and_auditions_one_line_each(self) -> None:
        takes = baseline.clone(self.state, "d/m")
        saved = self.bundle.store.group_character("d/m") or {}
        self.assertEqual(saved["voice_id"], "V1")
        self.assertEqual(saved["voice_name"], "Dark Elf, male (auto, neutral)")
        # A tone has no direction to seed (TOOL-0527).
        self.assertNotIn("tones", saved)
        # Pain lines are grunt candidates, which keep their English: no pain take.
        self.assertEqual([(take.tone, take.path) for take in takes], [
            ("neutral", "d/m/Hlo_DM002.mp3"), ("aggressive", "d/m/Atk_DM001.mp3"),
            ("fear", "d/m/Fle_DM001.mp3")])

    def test_a_tone_clone_gives_that_tone_its_own_voice(self) -> None:
        self.bundle.store.set_group_voice("d/m", {"voice_id": "BASE", "voice_name": "base",
                                           "tones": {"aggressive": {"direction": "[gruff]"}}},
                                          "Dark Elf, male")
        takes = baseline.clone(self.state, "d/m", tone="aggressive")
        saved = self.bundle.store.group_character("d/m") or {}
        self.assertEqual(saved["voice_id"], "BASE")
        self.assertEqual(saved["tones"]["aggressive"], {
            "voice_id": "V1", "voice_name": "Dark Elf, male (auto, aggressive)"})
        self.assertEqual([(take.tone, take.path) for take in takes],
                         [("aggressive", "d/m/Atk_DM001.mp3")])

    def test_a_tone_clone_needs_a_base_voice_and_no_voice_of_its_own(self) -> None:
        with self.assertRaisesRegex(baseline.BaselineError, "no voice yet"):
            baseline.clone(self.state, "d/m", tone="fear")
        self.bundle.store.set_group_voice("d/m", {"voice_id": "BASE",
                                           "tones": {"fear": {"voice_id": "FEAR"}}})
        with self.assertRaisesRegex(baseline.BaselineError, "already has its own voice"):
            baseline.clone(self.state, "d/m", tone="fear")
        self.state.client.add_voice.assert_not_called()

    def test_a_dry_run_clones_nothing(self) -> None:
        self.assertEqual(baseline.clone(self.state, "d/m", dry_run=True), [])
        self.state.client.add_voice.assert_not_called()
        self.assertIsNone(self.bundle.store.group_character("d/m"))

    def test_a_full_account_stops_before_cloning(self) -> None:
        self.state.client.subscription.return_value = {"voice_limit": 30, "voice_slots_used": 30}
        with self.assertRaises(baseline.BaselineError):
            baseline.clone(self.state, "d/m")
        self.state.client.add_voice.assert_not_called()
        self.assertIsNone(self.bundle.store.group_character("d/m"))

    def test_a_voice_left_by_an_interrupted_clone_stops_a_second_clone(self) -> None:
        self.state.client.voices.return_value = [
            {"voice_id": "ORPHAN", "name": "Dark Elf, male (auto, neutral)"}]
        with self.assertRaisesRegex(baseline.BaselineError, "ORPHAN"):
            baseline.clone(self.state, "d/m")
        self.state.client.add_voice.assert_not_called()
        self.assertIsNone(self.bundle.store.group_character("d/m"))

    def test_a_bank_with_a_voice_or_a_misc_group_is_refused(self) -> None:
        self.bundle.store.set_group_voice("d/m", {"voice_id": "OLD"})
        with self.assertRaises(baseline.BaselineError):
            baseline.clone(self.state, "d/m")
        with self.assertRaises(baseline.BaselineError):
            baseline.clone(self.state, "Misc/x")
        self.assertEqual((self.bundle.store.group_character("d/m") or {})["voice_id"], "OLD")
        self.state.client.add_voice.assert_not_called()



class FillTests(unittest.TestCase):
    """`just voice-fill` on a plugin with a male line, its female twin and a
    second line (TOOL-0528); the API, ffmpeg and the progress refresh are
    stubbed."""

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
        state = test_voice_twins.bare_state()
        self.bundle = test_voice_twins.bundle(
            self.root, store=self.fixture.store, spanish_root=self.fixture.audio,
            audio_cache=self.fixture.cache, plugins=[("Morrowind", self.fixture.plugin)])
        self.bundle.store.set_group_voice("n/m", {"voice_id": "V1", "voice_name": "Nord"})
        state.bundles = {"core": self.bundle}
        state.vo_root = vo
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

    def takes(self, path: str) -> list[dict[str, Any]]:
        return self.bundle.store.candidates(path)

    def test_a_fill_makes_one_take_per_line_and_publishes_none(self) -> None:
        report = baseline.fill(self.state, ["n/m"])
        self.assertEqual(report.filled, {"n/m": 3})
        self.assertIn("¡Fuera, forastera!", self.sent())
        self.assertEqual(self.bundle.store.provenance(), {})
        self.assertFalse(self.fixture.audio.exists())
        self.assertEqual(self.takes("n/m/Hlo_1.mp3")[0]["checks"]["ratio"], 1.2)
        # The twin keeps playing the male clip until the owner uses its take.
        self.assertEqual(self.fixture.records()[2]["sound_path"], test_voice_twins.MALE)
        self.assertEqual(len(self.state.review_queue()), 3)
        self.state.run_voice_progress.assert_not_called()

    def test_a_fill_sends_a_lines_saved_hints_and_notes_those_it_cannot_place(self) -> None:
        tones_path = self.bundle.tones_path
        tones.set_override(tones_path, "n/m/Hlo_2.mp3", hinted="¿Qué [slow] quieres?")
        tones.set_override(tones_path, "n/m/Hlo_1.mp3", hinted="Lejos [yell] de aquí.")
        baseline.fill(self.state, ["n/m"])
        self.assertIn("¿Qué [slow] quieres?", self.sent())
        self.assertIn("¡Fuera, forastero!", self.sent())
        self.assertEqual(self.takes("n/m/Hlo_1.mp3")[0]["hints_left_out"], ["[yell]"])
        self.assertNotIn("hints_left_out", self.takes("n/m/Hlo_2.mp3")[0])

    def test_using_a_twins_take_moves_the_twin_onto_it(self) -> None:
        baseline.fill(self.state, ["n/m"])
        take = self.takes("n/m/Hlo_1F.mp3")[0]
        self.state.promote("n/m/Hlo_1F.mp3", take["candidate"])
        self.assertTrue((self.fixture.audio / "n/m/Hlo_1F.mp3").is_file())
        self.assertEqual(self.fixture.records()[2]["sound_path"], test_voice_twins.OWN)

    def test_a_rerun_skips_the_lines_that_wait_for_review(self) -> None:
        baseline.fill(self.state, ["n/m"])
        calls = len(self.sent())
        self.assertEqual(baseline.fill(self.state, ["n/m"]).filled, {"n/m": 0})
        self.assertEqual(len(self.sent()), calls)

    def test_a_take_a_kill_cut_off_is_made_again(self) -> None:
        # The metadata is written before the audio, the duration after it.
        self.bundle.store.write_candidate("n/m/Hlo_2.mp3", store.uuid7(), b"raw", {"text": "x"})
        baseline.fill(self.state, ["n/m"])
        self.assertIn("¿Qué quieres?", self.sent())

    def test_a_take_of_an_old_text_is_made_again(self) -> None:
        self.bundle.store.write_candidate("n/m/Hlo_2.mp3", store.uuid7(), b"raw",
                                          {"text": "¿Qué querías?", "source_text": "¿Qué querías?",
                                           "duration": 2.0})
        baseline.fill(self.state, ["n/m"])
        self.assertIn("¿Qué quieres?", self.sent())

    def test_a_fill_never_overwrites_a_clip_a_mark_or_a_voice(self) -> None:
        self.fixture.clip("n/m/Hlo_1.mp3", "¡Fuera, forastero!")
        self.bundle.store.mark_skip("n/m/Hlo_2.mp3", "grunt",
                                   self.fixture.audio / "n/m/Hlo_2.mp3")
        before = self.bundle.store.provenance()
        voice = self.bundle.store.group_character("n/m")
        baseline.fill(self.state, ["n/m"])
        self.assertEqual(self.sent(), ["¡Fuera, forastera!"])
        self.assertEqual(self.bundle.store.provenance(), before)
        self.assertEqual((self.fixture.audio / "n/m/Hlo_1.mp3").read_bytes(), b"mp3")
        self.assertFalse((self.fixture.audio / "n/m/Hlo_2.mp3").exists())
        self.assertEqual(self.bundle.store.group_character("n/m"), voice)

    def test_a_trial_takes_at_most_its_limit_spread_over_the_bank(self) -> None:
        report = baseline.fill(self.state, ["n/m"], limit=2)
        self.assertEqual(report.filled, {"n/m": 2})
        self.assertEqual(len(self.sent()), 2)
        self.assertEqual(baseline.spread(list(range(10)), 3), [0, 3, 6])
        self.assertEqual(baseline.spread([1, 2], 5), [1, 2])

    def test_a_tone_takes_only_its_own_lines(self) -> None:
        tones.set_override(self.bundle.tones_path, "n/m/Hlo_2.mp3", tone="fear")
        report = baseline.fill(self.state, ["n/m"], tone="fear")
        self.assertEqual((report.filled, self.sent()), ({"n/m": 1}, ["¿Qué quieres?"]))

    def test_a_direction_is_sent_and_saved_as_each_lines_own(self) -> None:
        baseline.fill(self.state, ["n/m"], directions=["[slow, gruff]"])
        self.assertEqual(sorted(self.sent()), ["[slow, gruff] ¡Fuera, forastera!",
                                               "[slow, gruff] ¡Fuera, forastero!",
                                               "[slow, gruff] ¿Qué quieres?"])
        saved = tones.read_overrides(self.bundle.tones_path)
        self.assertEqual({row.direction for row in saved.values()}, {"slow,gruff"})
        self.assertEqual(len(saved), 3)

    def test_each_direction_makes_its_own_take_and_the_last_is_saved(self) -> None:
        report = baseline.fill(self.state, ["n/m"], directions=["", "cold,snob"])
        self.assertEqual(report.filled, {"n/m": 3})
        self.assertEqual(sorted(self.sent()), ["[cold, snob] ¡Fuera, forastera!",
                                               "[cold, snob] ¡Fuera, forastero!",
                                               "[cold, snob] ¿Qué quieres?",
                                               "¡Fuera, forastera!", "¡Fuera, forastero!",
                                               "¿Qué quieres?"])
        self.assertEqual(len(self.takes("n/m/Hlo_2.mp3")), 2)
        saved = tones.read_overrides(self.bundle.tones_path)
        self.assertEqual({row.direction for row in saved.values()}, {"cold,snob"})

    def line(self, path: str) -> dict[str, Any]:
        return next(entry for entry in self.state._catalog.files if entry["path"] == path)

    def test_a_fill_marks_a_grunt_for_review_and_spends_nothing_on_it(self) -> None:
        self.line("n/m/Hlo_2.mp3").update(english="Grrr.", spanish="Grrrr.")
        report = baseline.fill(self.state, ["n/m"])
        self.assertNotIn("Grrrr.", self.sent())
        self.assertEqual(report.marked, {"n/m": 1})
        self.assertEqual(report.filled, {"n/m": 2})
        mark = self.bundle.store.provenance()["n/m/Hlo_2.mp3"]
        self.assertEqual((mark["tool"], mark["reason"], mark["review"]),
                         ("none", store.GRUNT_SKIP_REASON, "auto"))
        self.assertFalse((self.fixture.audio / "n/m/Hlo_2.mp3").exists())
        self.state.run_voice_progress.assert_called_once()

    def test_a_fill_marks_a_line_no_text_describes(self) -> None:
        self.line("n/m/Hlo_2.mp3").update(english="", spanish="")
        baseline.fill(self.state, ["n/m"])
        self.assertEqual(self.bundle.store.skip_reason("n/m/Hlo_2.mp3"),
                         store.NO_TEXT_SKIP_REASON)

    def test_a_dry_run_marks_nothing(self) -> None:
        self.line("n/m/Hlo_2.mp3").update(english="Grrr.", spanish="Grrrr.")
        report = baseline.fill(self.state, ["n/m"], dry_run=True)
        self.assertEqual(self.bundle.store.provenance(), {})
        self.assertEqual(report.marked, {})
        self.assertEqual(report.filled, {"n/m": 2})
        self.state.client.text_to_speech.assert_not_called()

    def test_a_grunt_with_a_clip_or_a_take_is_not_marked(self) -> None:
        # A mark the owner turned down left a take, then a clip
        # (server.State.voice_mark).
        self.line("n/m/Hlo_2.mp3").update(english="Grrr.", spanish="Grrrr.")
        self.line("n/m/Hlo_1.mp3").update(english="Hmph.", spanish="Hmph.")
        self.fixture.clip("n/m/Hlo_2.mp3", "Grrrr.")
        self.bundle.store.write_candidate("n/m/Hlo_1.mp3", store.uuid7(), b"raw", {"text": "x"})
        baseline.fill(self.state, ["n/m"])
        self.assertFalse(self.bundle.store.is_skipped("n/m/Hlo_2.mp3"))
        self.assertFalse(self.bundle.store.is_skipped("n/m/Hlo_1.mp3"))

    def test_the_run_stops_before_the_floor_when_the_counter_has_not_moved(self) -> None:
        # 1000 credits, 10% kept: 900 to spend. The counter never moves, so
        # only the run's own count can stop it.
        self.state.client.subscription.return_value = {"character_count": 870,
                                                       "character_limit": 1000}
        report = baseline.fill(self.state, ["n/m"])
        self.assertEqual(len(self.sent()), 1)
        self.assertEqual(report.stopped, "the next line would cross the credit floor")

    def test_a_take_with_a_long_pause_is_a_suspect_in_review(self) -> None:
        self.silence.return_value = (1.8, -20.0)
        baseline.fill(self.state, ["n/m"])
        self.assertEqual(self.takes("n/m/Hlo_2.mp3")[0]["suspect"], ["a 1.8 s pause"])
        self.assertEqual(self.state.review_queue()[0]["suspect"], ["a 1.8 s pause"])

    def test_a_bank_without_a_voice_stops_before_spending(self) -> None:
        self.bundle.store.set_group_voice("n/m", {"voice_id": ""})
        with self.assertRaises(baseline.BaselineError):
            baseline.fill(self.state, ["n/m"])
        self.state.client.text_to_speech.assert_not_called()


class VampireFillTests(unittest.TestCase):
    """`just voice-fill v`: the vampire bank has no voice of its own, so each
    line speaks with the race bank its file name codes (TOOL-0593)."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        records = [
            {"type": "Dialogue", "id": "Attack", "dialogue_type": "Voice"},
            test_voice_twins.info("1", "¡Muere!", "", None, sound="Vo\\v\\CrAtk_vDF001.mp3",
                                  nxt="2"),
            test_voice_twins.info("2", "¡Que no escape!", "1", None,
                                  sound="Vo\\v\\CrAtk_NM002.mp3", nxt="3"),
            test_voice_twins.info("3", "Gruñido.", "2", None, sound="Vo\\v\\Hit_vDF001.mp3",
                                  nxt="4"),
            test_voice_twins.info("4", "¡A las armas!", "3", None,
                                  sound="Vo\\d\\f\\Atk_DF001.mp3")]
        self.fixture = test_voice_twins.Fixture(self.root, records)
        vo = self.root / "vo"
        (vo / "v").mkdir(parents=True)
        for name in ("CrAtk_vDF001.mp3", "CrAtk_NM002.mp3", "Hit_vDF001.mp3"):
            (vo / "v" / name).write_bytes(b"")
        (vo / "d" / "f").mkdir(parents=True)
        (vo / "d" / "f" / "Atk_DF001.mp3").write_bytes(b"")
        self.built = catalog.build(vo, [], [("Morrowind", self.fixture.plugin)])
        state = test_voice_twins.bare_state()
        self.bundle = test_voice_twins.bundle(
            self.root, store=self.fixture.store, spanish_root=self.fixture.audio,
            audio_cache=self.fixture.cache, plugins=[("Morrowind", self.fixture.plugin)])
        self.bundle.store.set_group_voice("d/f", {"voice_id": "DF", "voice_name": "Dunmer"})
        self.bundle.store.set_group_voice("n/m", {"voice_id": "NM", "voice_name": "Nord"})
        state.bundles = {"core": self.bundle}
        state.vo_root = vo
        for entry in self.built.files:
            self.fixture.cache.put(entry["key"], duration=2.0, loudness=-20.0)
        state.client = mock.MagicMock()
        state.client.has_key = True
        state.client.subscription.return_value = {"character_count": 0,
                                                  "character_limit": 1000}
        state.client.text_to_speech.return_value = b"mp3"
        state._catalog_lock = mock.MagicMock()
        state.run_voice_progress = mock.MagicMock()
        self.state = state
        self.use(self.built)
        self.normalize = self.enterContext(mock.patch.object(
            audio, "normalize",
            side_effect=lambda raw, out, target: out.write_bytes(raw.read_bytes())))
        self.vampirize = self.enterContext(mock.patch.object(
            audio, "apply_effect", side_effect=lambda raw, out, **effect:
            out.write_bytes(b"vampire " + raw.read_bytes())))
        self.enterContext(mock.patch.object(audio, "probe_duration", return_value=2.4))
        self.enterContext(mock.patch.object(audio, "silence_profile",
                                            return_value=(0.0, -20.0)))
        self.enterContext(mock.patch("builtins.print"))

    def use(self, built: catalog.Catalog) -> None:
        self.state._catalog = built
        self.state._by_path = built.by_path()
        self.state._by_folded = {path.casefold(): path for path in self.state._by_path}

    def test_a_fill_marks_the_grunts_and_takes_the_words_with_borrowed_voices(self) -> None:
        report = baseline.fill(self.state, ["v"], directions=["hissing, menacing"])
        self.assertEqual((report.marked, report.filled), ({"v": 1}, {"v": 2}))
        sent = {call.args[1]: call.args[0]
                for call in self.state.client.text_to_speech.call_args_list}
        self.assertEqual(sent, {"[hissing, menacing] ¡Muere!": "DF",
                                "[hissing, menacing] ¡Que no escape!": "NM"})
        self.assertEqual(self.bundle.store.skip_reason("v/Hit_vDF001.mp3"),
                         store.GRUNT_SKIP_REASON)
        take = self.bundle.store.candidates("v/CrAtk_NM002.mp3")[0]
        self.assertEqual((take["voice_id"], take["tone"], take["direction"]),
                         ("NM", "aggressive", "hissing,menacing"))
        shown = self.state.file_json(self.state._by_path["v/CrAtk_vDF001.mp3"])
        self.assertEqual(shown["tone_voice_id"], "DF")

    def test_a_line_whose_borrowed_bank_has_no_voice_stops_before_spending(self) -> None:
        self.bundle.store.set_group_voice("n/m", {"voice_id": ""})
        with self.assertRaisesRegex(baseline.BaselineError, r"n/m \(\d+\) has no voice"):
            baseline.fill(self.state, ["v"])
        self.state.client.text_to_speech.assert_not_called()

    def test_a_line_whose_name_codes_no_bank_is_refused(self) -> None:
        entry = self.state._by_path["v/CrAtk_NM002.mp3"]
        odd = {**entry, "path": "v/CrAtk_X.mp3"}
        self.use(catalog.Catalog(groups=self.built.groups, files=[*self.built.files, odd]))
        with self.assertRaisesRegex(baseline.BaselineError, "codes none"):
            baseline.fill(self.state, ["v"])
        with self.assertRaisesRegex(server.ApiError, "codes none"):
            self.state.generate("v/CrAtk_X.mp3")
        self.assertIsNone(self.state.file_json(odd)["tone_voice_id"])
        self.state.client.text_to_speech.assert_not_called()

    def test_a_vampire_take_goes_through_the_effect(self) -> None:
        meta = self.state.generate("v/CrAtk_vDF001.mp3")
        raw, normalized, _meta = self.bundle.store.candidate_files("v/CrAtk_vDF001.mp3",
                                                                   meta["candidate"])
        self.vampirize.assert_called_once()
        self.assertEqual(self.vampirize.call_args.args[0], raw)
        self.assertEqual(self.vampirize.call_args.kwargs, catalog.BORROWED_EFFECT)
        self.assertEqual((raw.read_bytes(), normalized.read_bytes()), (b"mp3", b"vampire mp3"))
        self.assertIn("TOOL-0593", self.bundle.store.candidates("v/CrAtk_vDF001.mp3")[0]["note"])

    def test_a_race_bank_take_skips_the_effect(self) -> None:
        meta = self.state.generate("d/f/Atk_DF001.mp3")
        _raw, normalized, _meta = self.bundle.store.candidate_files("d/f/Atk_DF001.mp3",
                                                                    meta["candidate"])
        self.vampirize.assert_not_called()
        self.assertEqual(normalized.read_bytes(), b"mp3")
        self.assertNotIn("note", self.bundle.store.candidates("d/f/Atk_DF001.mp3")[0])

    def test_the_vampire_bank_is_not_cloned(self) -> None:
        with self.assertRaisesRegex(baseline.BaselineError, "clone that bank instead"):
            baseline.clone(self.state, "v")
        self.assertIsNone(self.bundle.store.group_character("v"))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class VampirizeTests(unittest.TestCase):
    def test_the_effect_keeps_the_clip_length(self) -> None:
        work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        tone, effected = work / "tone.wav", work / "effect.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                        "sine=frequency=220:sample_rate=22050:duration=1.5", str(tone)],
                       check=True)
        audio.apply_effect(tone, effected, **catalog.BORROWED_EFFECT)
        before, after = audio.probe_duration(tone), audio.probe_duration(effected)
        assert before is not None and after is not None
        self.assertAlmostEqual(after, before, delta=0.005)
        rate = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate",
                               "-of", "csv=p=0", str(effected)],
                              capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(rate, "22050")


class SuspectTests(unittest.TestCase):
    def test_a_ratio_far_from_the_norm_is_suspect_on_longer_lines_only(self) -> None:
        self.assertEqual(baseline.suspicions({"ratio": 3.1, "english": 2.0}, 1.2),
                         ["length ratio 3.1 against the usual 1.20"])
        self.assertEqual(baseline.suspicions({"ratio": 3.1, "english": 0.5}, 1.2), [])
        self.assertEqual(baseline.suspicions({"ratio": 1.5, "english": 2.0}, 1.2), [])

    def test_a_near_silent_take_is_suspect(self) -> None:
        self.assertEqual(baseline.suspicions({"mean_volume": -55.0}, 1.2),
                         ["near silent (-55.0 dB)"])


if __name__ == "__main__":
    unittest.main()
