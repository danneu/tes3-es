"""The voice a line speaks with: a line's own pick of a group's voice, and a
group's `voice_from` (plan/261106-1602). The API and the audio tools are
stubbed, as in test_voice_baseline."""
import dataclasses
import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import test_voice_baseline
from tools.layout import tree
from tools.voice import baseline, tones
from tools.voice.ui import audio, catalog, server, store

VOICES: dict[str, dict[str, Any]] = {
    "d/m": {"voice_id": "DM", "voice_name": "Dunmer", "model_id": "eleven_v4",
            "tones": {"fear": {"voice_id": "DM-FEAR"}}},
    "i/m": {"voice_id": "IM", "voice_name": "Imperial", "model_id": "eleven_v4"},
    "Misc/dock": {"voice_from": "i/m", "note": "the officer"},
    "Misc/none": {"note": "no voice yet"},
}


class ResolveTests(unittest.TestCase):
    def test_a_rows_voice_speaks_with_that_groups_voice_for_the_lines_tone(self) -> None:
        # PO1: the named group's voice for the line's own tone and direction.
        overrides = {"i/m/fle_im001.mp3": tones.Override("", "trembling", "d/m")}
        line = tones.resolve("i/m/Fle_IM001.mp3", "i/m", VOICES, overrides)
        self.assertEqual((line.group, line.chosen, line.error), ("d/m", "d/m", ""))
        self.assertEqual((line.name, line.voice["voice_id"], line.direction),
                         ("fear", "DM-FEAR", "trembling"))
        plain = tones.resolve("i/m/Fle_IM002.mp3", "i/m", VOICES, overrides)
        self.assertEqual((plain.group, plain.chosen, plain.voice["voice_id"]), ("i/m", "", "IM"))

    def test_a_voice_from_group_speaks_with_its_targets_voice_and_tones(self) -> None:
        # PO3: the target's voice and its tones map.
        line = tones.resolve("Misc/dock1.mp3", "Misc/dock", VOICES, {})
        self.assertEqual((line.group, line.voice["voice_id"]), ("i/m", "IM"))
        voices = {**VOICES, "Misc/dock": {"voice_from": "d/m"}}
        afraid = tones.resolve("Misc/Fle_dock1.mp3", "Misc/dock", voices, {})
        self.assertEqual(afraid.voice["voice_id"], "DM-FEAR")
        # An override to a voice_from group follows it once (D4).
        overrides = {"d/m/hlo_dm001.mp3": tones.Override(voice="Misc/dock")}
        self.assertEqual(tones.resolve("d/m/Hlo_DM001.mp3", "d/m", VOICES, overrides).group,
                         "i/m")

    def test_a_chain_or_a_loop_is_refused_at_read(self) -> None:
        # PO3, I2: voice_from is one hop.
        chained = {**VOICES, "Misc/second": {"voice_from": "Misc/dock"}}
        looped = {**VOICES, "Misc/a": {"voice_from": "Misc/b"}, "Misc/b": {"voice_from": "Misc/a"}}
        for voices, key in ((chained, "Misc/second"), (looped, "Misc/a")):
            with self.subTest(key=key):
                line = tones.resolve(f"{key}1.mp3", key, voices, {})
                self.assertIn("one hop", line.error)
                self.assertEqual(line.voice, {})
                with self.assertRaisesRegex(ValueError, "one hop"):
                    tones.check_voices(voices)

    def test_a_line_with_no_voice_resolves_with_its_reason(self) -> None:
        # I3: an error, not an exception, so a view lists the line.
        overrides = {"d/m/hlo_dm001.mp3": tones.Override(voice="Misc/none")}
        line = tones.resolve("d/m/Hlo_DM001.mp3", "d/m", VOICES, overrides)
        self.assertEqual(line.voice, {})
        self.assertIn("d/m/Hlo_DM001.mp3", line.error)
        self.assertIn("Misc/none", line.error)
        orphan = tones.resolve("v/CrAtk_X.mp3", "", VOICES, {}, missing="codes none")
        self.assertEqual((orphan.group, orphan.error), ("", "codes none"))

    def test_the_committed_voices_hold_no_chain(self) -> None:
        voices = store.read_json(tree().path("core", "voices"), {}).get("groups") or {}
        tones.check_voices(voices)


class TableTests(unittest.TestCase):
    """PO2: the `voice-tones` table round-trips with its `voice` column."""

    def setUp(self) -> None:
        self.table = Path(self.enterContext(tempfile.TemporaryDirectory())) / "tones.tsv"

    def test_an_old_table_reads_and_keeps_its_form_until_a_row_names_a_voice(self) -> None:
        self.table.write_text("path\ttone\tdirection\nd/m/Hlo_DM001.mp3\tfear\tslow\n",
                              encoding="utf-8")
        self.assertEqual(tones.read_overrides(self.table),
                         {"d/m/hlo_dm001.mp3": tones.Override("fear", "slow", "")})
        tones.set_override(self.table, "d/m/Hlo_DM002.mp3", direction="gruff")
        self.assertEqual(self.table.read_text(encoding="utf-8").splitlines()[0],
                         "path\ttone\tdirection")
        tones.set_override(self.table, "d/m/Hlo_DM002.mp3", voice="i/m", voices=VOICES)
        self.assertEqual(self.table.read_text(encoding="utf-8").splitlines(), [
            "path\ttone\tdirection\tvoice",
            "d/m/Hlo_DM001.mp3\tfear\tslow\t",
            "d/m/Hlo_DM002.mp3\t\tgruff\ti/m",
        ])
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", tone="pain")
        self.assertEqual(tones.read_overrides(self.table), {
            "d/m/hlo_dm001.mp3": tones.Override("pain", "slow", ""),
            "d/m/hlo_dm002.mp3": tones.Override("", "gruff", "i/m"),
        })

    def test_clearing_all_three_columns_drops_the_row(self) -> None:
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", tone="fear", direction="slow",
                           voice="i/m", voices=VOICES)
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", tone="", direction="")
        self.assertIn("d/m/hlo_dm001.mp3", tones.read_overrides(self.table))
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", voice="")
        self.assertEqual(tones.read_overrides(self.table), {})
        self.assertEqual(self.table.read_text(encoding="utf-8"), "path\ttone\tdirection\n")

    def test_a_voice_with_nothing_to_speak_with_is_refused_and_the_row_kept(self) -> None:
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", voice="i/m", voices=VOICES)
        for voice in ("Misc/none", "Misc/unknown"):
            with self.subTest(voice=voice), self.assertRaises(ValueError):
                tones.set_override(self.table, "d/m/Hlo_DM001.mp3", voice=voice, voices=VOICES)
        self.assertEqual(tones.read_overrides(self.table)["d/m/hlo_dm001.mp3"].voice, "i/m")


class VoiceFromStoreTests(unittest.TestCase):
    """PO3 at set time, and going back to a group's own voice."""

    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.store = store.Store(root)
        self.store.set_voice("i/m", {"voice_id": "IM", "voice_name": "Imperial"})
        self.store.set_voice("Misc/dock", {"voice_id": "OLD", "voice_name": "Old",
                                           "note": "the officer"})

    def test_a_group_takes_a_voice_and_gives_it_back(self) -> None:
        saved = self.store.set_voice_from("Misc/dock", "i/m")
        self.assertEqual((saved["voice_from"], saved["note"]), ("i/m", "the officer"))
        self.assertEqual(tones.speaking_group("Misc/dock", self.store.voices())[0], "i/m")
        own = self.store.set_voice_from("Misc/dock", "")
        self.assertNotIn("voice_from", own)
        self.assertEqual(own["voice_id"], "OLD")

    def test_a_chain_a_loop_or_a_target_with_no_voice_is_refused(self) -> None:
        self.store.set_voice_from("Misc/dock", "i/m")
        before = self.store.voices()
        for key, target in (("Misc/other", "Misc/dock"),  # dock borrows already
                            ("i/m", "Misc/dock"),  # i/m lends to dock
                            ("Misc/dock", "Misc/dock"),
                            ("Misc/dock", "n/f")):
            with self.subTest(key=key, target=target), self.assertRaises(ValueError):
                self.store.set_voice_from(key, target)
        self.assertEqual(self.store.voices(), before)

    def test_saving_a_voice_makes_it_the_groups_own(self) -> None:
        self.store.set_voice_from("Misc/dock", "i/m")
        self.assertNotIn("voice_from", self.store.set_voice("Misc/dock", {"voice_id": "NEW"}))


class LineChoiceTests(unittest.TestCase):
    """A line's pick through generation, fill and the views (PO4, PO5, PO7,
    PO8), on test_voice_baseline's vampire fixture: v/CrAtk_vDF001 borrows
    d/f, v/CrAtk_NM002 borrows n/m, d/f/Atk_DF001 is d/f's own, and a Misc
    group with no voice of its own is added."""

    setUp = test_voice_baseline.VampireFillTests.setUp
    use = test_voice_baseline.VampireFillTests.use

    def add_misc(self, voice: dict[str, Any]) -> dict[str, Any]:
        entry = {"path": "Misc/dock1.mp3", "key": "misc/dock1", "group": "Misc/dock",
                 "english": "Name?", "spanish": "¿Nombre?", "sources": []}
        self.fixture.cache.put(entry["key"], duration=2.0, loudness=-20.0)
        (self.state.vo_root / "Misc").mkdir(exist_ok=True)
        (self.state.vo_root / "Misc" / "dock1.mp3").write_bytes(b"")
        self.use(catalog.Catalog(
            groups=[*self.built.groups, {"key": "Misc/dock", "label": "Misc/dock",
                                         "kind": "misc"}],
            files=[*self.built.files, entry]))
        groups = json.loads(self.bundle.store.voices_path.read_text(encoding="utf-8"))
        groups["groups"]["Misc/dock"] = voice
        store.write_json(self.bundle.store.voices_path, groups)
        return entry

    def voice_sent(self) -> str:
        return str(self.state.client.text_to_speech.call_args.args[0])

    def test_generate_speaks_with_the_lines_pick_where_its_group_has_none(self) -> None:
        # PO4: the Misc group has no voice; the line's pick speaks.
        self.add_misc({"note": "no voice"})
        with self.assertRaisesRegex(server.ApiError, "Misc/dock"):
            self.state.generate("Misc/dock1.mp3")
        self.state.set_line_voice("Misc/dock1.mp3", "n/m")
        meta = self.state.generate("Misc/dock1.mp3")
        self.assertEqual((self.voice_sent(), meta["voice_name"]), ("NM", "Nord"))

    def test_generate_speaks_with_a_voice_from_groups_target(self) -> None:
        # PO4: a group with only voice_from.
        self.add_misc({"voice_from": "n/m"})
        self.state.generate("Misc/dock1.mp3")
        self.assertEqual(self.voice_sent(), "NM")

    def test_a_vampire_line_with_a_pick_keeps_the_effect(self) -> None:
        # PO4, D5: the effect is the line's own group's.
        self.state.set_line_voice("v/CrAtk_vDF001.mp3", "n/m")
        self.state.generate("v/CrAtk_vDF001.mp3")
        self.assertEqual(self.voice_sent(), "NM")
        self.vampirize.assert_called_once()
        take = self.bundle.store.candidates("v/CrAtk_vDF001.mp3")[0]
        self.assertEqual(take["voice_name"], "Nord")
        self.assertIn("TOOL-0593", take["note"])

    def test_a_fill_takes_the_pick_and_counts_the_line_by_its_own_bank(self) -> None:
        # PO5: n/m has no voice, but its only line here picks d/f's.
        self.bundle.store.set_voice("n/m", {"voice_id": ""})
        with self.assertRaisesRegex(baseline.BaselineError, "n/m"):
            baseline.fill(self.state, ["v"])
        self.state.set_line_voice("v/CrAtk_NM002.mp3", "d/f")
        report = baseline.fill(self.state, ["v"])
        self.assertEqual(report.filled, {"v": 2})
        sent = {call.args[1]: call.args[0]
                for call in self.state.client.text_to_speech.call_args_list}
        self.assertEqual(sent, {"¡Muere!": "DF", "¡Que no escape!": "DF"})

    def test_one_bad_row_fails_alone(self) -> None:
        # PO7: a hand-edited row names a group with no voice.
        tones.set_override(self.bundle.tones_path, "v/CrAtk_vDF001.mp3", voice="i/m",
                           voices={"i/m": {"voice_id": "IM"}})
        handler = object.__new__(server.Handler)
        handler.state = self.state
        view = {item["path"]: item for item in handler.group_json("v")["files"]}
        self.assertIn("i/m", view["v/CrAtk_vDF001.mp3"]["voice_error"])
        self.assertEqual(view["v/CrAtk_NM002.mp3"]["voice_group"], "n/m")
        self.state.generate("v/CrAtk_NM002.mp3")
        self.assertEqual(
            {item["path"] for item in self.state.review_queue()}, {"v/CrAtk_NM002.mp3"})
        with self.assertRaisesRegex(server.ApiError, "v/CrAtk_vDF001.mp3.*i/m"):
            self.state.generate("v/CrAtk_vDF001.mp3")
        report = baseline.fill(self.state, ["v"])
        self.assertEqual([path for path, _why in report.failed], ["v/CrAtk_vDF001.mp3"])
        # Setting an invalid pick is refused and keeps the saved one.
        self.state.set_line_voice("v/CrAtk_NM002.mp3", "d/f")
        with self.assertRaises(server.ApiError):
            self.state.set_line_voice("v/CrAtk_NM002.mp3", "i/m")
        self.assertEqual(self.state.line_tone(self.state._by_path["v/CrAtk_NM002.mp3"]).chosen,
                         "d/f")

    def test_a_pick_is_a_reference_and_old_takes_and_clips_stay(self) -> None:
        # PO8: replace the picked group's voice, then clear the pick.
        path = "d/f/Atk_DF001.mp3"
        self.state.set_line_voice(path, "n/m")
        first = self.state.generate(path)
        self.state.promote(path, first["candidate"])
        made = dict(self.bundle.store.provenance_for(path) or {})
        self.bundle.store.set_voice("n/m", {"voice_id": "NM2", "voice_name": "Nord 2"})
        self.state.generate(path)
        self.assertEqual(self.voice_sent(), "NM2")
        self.state.set_line_voice(path, "")
        self.state.generate(path)
        self.assertEqual(self.voice_sent(), "DF")
        self.assertEqual(self.bundle.store.provenance_for(path), made)
        self.assertEqual(made["voice_id"], "NM")
        kept = [take for take in self.bundle.store.candidates(path)
                if take["candidate"] == first["candidate"]]
        self.assertEqual([take["voice_id"] for take in kept], ["NM"])

    def test_a_borrowing_bank_has_no_group_default(self) -> None:
        # D9: its default is its file names'.
        with self.assertRaisesRegex(server.ApiError, "TOOL-0593"):
            self.state.set_voice_from("v", "n/m")


class VideoLineTests(unittest.TestCase):
    """A video's spoken lines in voice-ui (plan/261107-1250/D4, D5, PO4), on
    test_voice_baseline's fixture with a video part beside it: line 1 of
    mw_cavern.bik speaks with n/m, line 2 with d/f."""

    use = test_voice_baseline.VampireFillTests.use

    def setUp(self) -> None:
        test_voice_baseline.VampireFillTests.setUp(self)  # type: ignore[arg-type]
        self.part = self.root / "part"
        self.part.mkdir()
        self.write_lines("Nerevar renacido.")
        self.bundle = dataclasses.replace(self.bundle, video_part=self.part)
        self.state.bundles = {"core": self.bundle}
        self.state.layout = mock.MagicMock()
        self.state.layout.tmp.return_value = self.root / "tmp"
        self.cut = self.enterContext(mock.patch.object(
            audio, "cut", side_effect=lambda source, start, end, out: (
                out.parent.mkdir(parents=True, exist_ok=True), out.write_bytes(b"en"))))
        self.reload()

    def write_lines(self, first: str) -> None:
        (self.part / "videos.tsv").write_text(
            "video\tline\tstart\tenglish\tspanish\tenglish_source\tvoice\tnote\n"
            f"mw_cavern.bik\t1\t0\tNerevar reborn.\t{first}\towner\tn/m\t\n"
            "mw_cavern.bik\t2\t20.5\tGo.\tVe.\towner\td/f\t\n", encoding="utf-8")

    def reload(self) -> None:
        self.use(catalog.build(self.root / "vo", [], [("Morrowind", self.fixture.plugin)],
                               videos=self.part))

    def voice_sent(self) -> str:
        return str(self.state.client.text_to_speech.call_args.args[0])

    def test_the_catalog_lists_each_line_with_its_voice_and_bounds(self) -> None:
        first = self.state.entry("Video/mw_cavern/1.mp3")
        self.assertEqual((first["group"], first["voice"], first["spanish"]),
                         ("Video/mw_cavern", "n/m", "Nerevar renacido."))
        self.assertEqual(first["video"], {"file": "mw_cavern.bik", "line": "1", "start": 0.0,
                                          "end": 20.5})
        self.assertIsNone(self.state.entry("Video/mw_cavern/2.mp3")["video"]["end"])
        self.assertIn({"key": "Video/mw_cavern", "label": "Video/mw_cavern", "kind": "misc"},
                      self.state._catalog.groups)

    def test_its_english_is_the_sound_track_cut_to_the_line(self) -> None:
        entry = self.state.entry("Video/mw_cavern/1.mp3")
        key, path = self.state.english_audio(entry)
        self.assertEqual((key, path.name), (f"{entry['key']}@0-20.5", "1@0-20.5.mp3"))
        self.assertEqual(self.cut.call_args.args[1:3], (0.0, 20.5))
        self.assertEqual(self.cut.call_args.args[0].name, "mw_cavern.bik")

    def test_generate_speaks_the_rows_spanish_with_its_voice_at_its_englishs_loudness(
            self) -> None:
        # As any line's: the build, not the take, sets the video's voice level.
        key, _path = self.state.english_audio(self.state.entry("Video/mw_cavern/1.mp3"))
        self.fixture.cache.put(key, loudness=-17.5)
        meta = self.state.generate("Video/mw_cavern/1.mp3")
        self.assertEqual((self.voice_sent(), meta["text"]), ("NM", "Nerevar renacido."))
        self.assertEqual(self.normalize.call_args.args[2], -17.5)

    def test_a_tones_override_wins_over_the_rows_voice(self) -> None:
        self.state.set_line_voice("Video/mw_cavern/1.mp3", "d/f")
        self.state.generate("Video/mw_cavern/1.mp3")
        self.assertEqual(self.voice_sent(), "DF")

    def test_a_table_edit_reaches_the_next_generate(self) -> None:
        cache = self.root / "catalog.json"
        catalog.load(cache, self.root / "vo", [], [("Morrowind", self.fixture.plugin)],
                     videos=self.part)
        self.write_lines("Nerevar, renacido.")
        os.utime(self.part / "videos.tsv", ns=(2**62, 2**62))
        self.assertTrue(catalog.is_stale(cache, [], [("Morrowind", self.fixture.plugin)],
                                         videos=self.part))
        self.use(catalog.load(cache, self.root / "vo", [], [("Morrowind", self.fixture.plugin)],
                              videos=self.part))
        self.assertEqual(self.state.generate("Video/mw_cavern/1.mp3")["text"],
                         "Nerevar, renacido.")

    def test_promote_writes_into_the_video_part_and_remove_takes_it_back(self) -> None:
        path = "Video/mw_cavern/1.mp3"
        take = self.state.generate(path)
        self.state.promote(path, take["candidate"])
        clip = self.part / "mw_cavern" / "1.mp3"
        self.assertTrue(clip.is_file())
        self.assertFalse((self.fixture.audio / path).exists())
        self.assertEqual(self.bundle.store.provenance_for(path)["candidate"], take["candidate"])
        self.assertEqual(self.bundle.spanish_paths(), {path.casefold()})
        self.state.remove_spanish(path)
        self.assertFalse(clip.exists())
        self.assertIsNone(self.bundle.store.provenance_for(path))

    def test_a_take_past_its_slot_is_refused_at_promote(self) -> None:
        # Takes are 2.4 s; line 2 starts at 20.5 and runs to the video's end.
        lengths = {"mw_cavern.bik": 22.0}
        self.enterContext(mock.patch.object(
            audio, "probe_duration", side_effect=lambda path: lengths.get(path.name, 2.4)))
        path = "Video/mw_cavern/2.mp3"
        take = self.state.generate(path)
        with self.assertRaisesRegex(server.ApiError, r"ends at 22\.90 s, past the video's end"):
            self.state.promote(path, take["candidate"])
        self.assertFalse((self.part / "mw_cavern" / "2.mp3").exists())
        lengths["mw_cavern.bik"] = 22.9
        self.state.promote(path, take["candidate"])
        self.assertTrue((self.part / "mw_cavern" / "2.mp3").is_file())

    def test_a_video_line_takes_no_no_speech_mark(self) -> None:
        with self.assertRaisesRegex(server.ApiError, "videos.tsv"):
            self.state.mark_skip("Video/mw_cavern/1.mp3", None)
        self.assertIsNone(baseline.nonspeech_reason(self.state.entry("Video/mw_cavern/1.mp3")))


class CloneAuditionTests(unittest.TestCase):
    """PO9: a clone auditions only lines that speak with the cloned voice."""

    setUp = test_voice_baseline.CloneTests.setUp

    def test_a_line_that_picks_another_voice_is_not_auditioned(self) -> None:
        self.bundle.store.set_voice("Misc/x", {"voice_id": "X", "voice_name": "X"})
        tones.set_override(self.bundle.tones_path, "d/m/Hlo_DM002.mp3", voice="Misc/x",
                           voices=self.bundle.store.voices())
        takes = baseline.clone(self.state, "d/m")
        neutral = [take.path for take in takes if take.tone == "neutral"]
        self.assertEqual(len(neutral), 1)
        self.assertNotEqual(neutral[0], "d/m/Hlo_DM002.mp3")
        for take in takes:
            tone = self.state.line_tone(self.state._by_path[take.path])
            self.assertEqual((tone.group, tone.voice["voice_id"]), ("d/m", "V1"))


if __name__ == "__main__":
    unittest.main()
