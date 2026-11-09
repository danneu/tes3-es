"""The character a line speaks as: its own pick, its video row's, or its
group's default (plan/261109-1221/D3), and what selects by character (plan/261109-1221/PO8).
The API and the audio tools are stubbed, as in test_voice_baseline."""
import dataclasses
import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import test_voice_baseline
from tools.voice import baseline, characters, tones
from tools.voice.ui import audio, catalog, server, store

class TableTests(unittest.TestCase):
    """The `voice-tones` table round-trips with its `character` column."""

    KNOWN = characters.Table({1: {"name": "Imperial, male", "voice_id": "IM"},
                              2: {"name": "Nobody"}})

    def setUp(self) -> None:
        self.table = Path(self.enterContext(tempfile.TemporaryDirectory())) / "tones.tsv"

    def test_an_old_table_reads_and_keeps_its_form_until_a_row_names_a_character(self) -> None:
        self.table.write_text("path\ttone\tdirection\nd/m/Hlo_DM001.mp3\tfear\tslow\n",
                              encoding="utf-8")
        self.assertEqual(tones.read_overrides(self.table),
                         {"d/m/hlo_dm001.mp3": tones.Override("fear", "slow", "")})
        tones.set_override(self.table, "d/m/Hlo_DM002.mp3", direction="gruff")
        self.assertEqual(self.table.read_text(encoding="utf-8").splitlines()[0],
                         "path\ttone\tdirection")
        tones.set_override(self.table, "d/m/Hlo_DM002.mp3", character="1", known=self.KNOWN)
        self.assertEqual(self.table.read_text(encoding="utf-8").splitlines(), [
            "path\ttone\tdirection\tcharacter",
            "d/m/Hlo_DM001.mp3\tfear\tslow\t",
            "d/m/Hlo_DM002.mp3\t\tgruff\t1",
        ])

    def test_clearing_all_three_columns_drops_the_row(self) -> None:
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", tone="fear", direction="slow",
                           character="1", known=self.KNOWN)
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", tone="", direction="")
        self.assertIn("d/m/hlo_dm001.mp3", tones.read_overrides(self.table))
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", character="")
        self.assertEqual(tones.read_overrides(self.table), {})
        self.assertEqual(self.table.read_text(encoding="utf-8"), "path\ttone\tdirection\n")

    def test_a_character_with_nothing_to_speak_with_is_refused_and_the_row_kept(self) -> None:
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", character="1", known=self.KNOWN)
        for character in ("2", "9", "i/m"):
            with self.subTest(character=character), self.assertRaises(ValueError):
                tones.set_override(self.table, "d/m/Hlo_DM001.mp3", character=character,
                                   known=self.KNOWN)
        self.assertEqual(tones.read_overrides(self.table)["d/m/hlo_dm001.mp3"].character, "1")


class LineChoiceTests(unittest.TestCase):
    """A line's pick through generation, fill and the views, on
    test_voice_baseline's vampire fixture: v/CrAtk_vDF001 speaks as d/f's
    character, v/CrAtk_NM002 as n/m's, d/f/Atk_DF001 is d/f's own, and a
    Misc group is added."""

    setUp = test_voice_baseline.VampireFillTests.setUp
    use = test_voice_baseline.VampireFillTests.use

    def char(self, group: str) -> int:
        return self.bundle.store.characters().groups[group]

    def add_misc(self, default: int | None) -> dict[str, Any]:
        entry = {"path": "Misc/dock1.mp3", "key": "misc/dock1", "group": "Misc/dock",
                 "english": "Name?", "spanish": "¿Nombre?", "sources": []}
        self.fixture.cache.put(entry["key"], duration=2.0, loudness=-20.0)
        (self.state.vo_root / "Misc").mkdir(exist_ok=True)
        (self.state.vo_root / "Misc" / "dock1.mp3").write_bytes(b"")
        self.use(catalog.Catalog(
            groups=[*self.built.groups, {"key": "Misc/dock", "label": "Misc/dock",
                                         "kind": "misc"}],
            files=[*self.built.files, entry]))
        if default is not None:
            self.bundle.store.set_default("Misc/dock", default)
        return entry

    def voice_sent(self) -> str:
        return str(self.state.client.text_to_speech.call_args.args[0])

    def test_generate_speaks_as_the_lines_pick_where_its_group_has_none(self) -> None:
        self.add_misc(None)
        with self.assertRaisesRegex(server.ApiError, "Misc/dock has no character"):
            self.state.generate("Misc/dock1.mp3")
        self.state.set_line_character("Misc/dock1.mp3", str(self.char("n/m")))
        meta = self.state.generate("Misc/dock1.mp3")
        self.assertEqual((self.voice_sent(), meta["voice_name"]), ("NM", "Nord"))

    def test_generate_speaks_as_the_groups_default(self) -> None:
        self.add_misc(self.char("n/m"))
        self.state.generate("Misc/dock1.mp3")
        self.assertEqual(self.voice_sent(), "NM")

    def test_a_vampire_line_with_a_pick_keeps_the_effect(self) -> None:
        # plan/261109-1221/D8: the vampire effect is the line's own group's.
        self.state.set_line_character("v/CrAtk_vDF001.mp3", str(self.char("n/m")))
        self.state.generate("v/CrAtk_vDF001.mp3")
        self.assertEqual(self.voice_sent(), "NM")
        self.vampirize.assert_called_once()
        take = self.bundle.store.candidates("v/CrAtk_vDF001.mp3")[0]
        self.assertEqual(take["voice_name"], "Nord")
        self.assertIn("TOOL-0593", take["note"])

    def test_a_fill_of_a_group_takes_each_lines_pick(self) -> None:
        # n/m has no voice, but its only line here picks d/f's character.
        self.bundle.store.set_group_voice("n/m", {"voice_id": ""})
        with self.assertRaisesRegex(baseline.BaselineError, "n/m"):
            baseline.fill(self.state, ["v"])
        self.state.set_line_character("v/CrAtk_NM002.mp3", str(self.char("d/f")))
        report = baseline.fill(self.state, ["v"])
        self.assertEqual(report.filled, {"v": 2})
        sent = {call.args[1]: call.args[0]
                for call in self.state.client.text_to_speech.call_args_list}
        self.assertEqual(sent, {"¡Muere!": "DF", "¡Que no escape!": "DF"})

    def test_one_bad_row_fails_alone(self) -> None:
        # plan/261109-1221/I2: a hand-edited row names a character with no voice.
        nobody = self.bundle.store.create_character("Nobody")
        tones.write_rows(self.bundle.tones_path, {"v/cratk_vdf001.mp3": (
            "v/CrAtk_vDF001.mp3", tones.Override(character=str(nobody)))})
        handler = object.__new__(server.Handler)
        handler.state = self.state
        view = {item["path"]: item for item in handler.group_json("v")["files"]}
        self.assertIn("Nobody", view["v/CrAtk_vDF001.mp3"]["voice_error"])
        self.assertEqual(view["v/CrAtk_NM002.mp3"]["character"], self.char("n/m"))
        self.state.generate("v/CrAtk_NM002.mp3")
        self.assertEqual(
            {item["path"] for item in self.state.review_queue()}, {"v/CrAtk_NM002.mp3"})
        with self.assertRaisesRegex(server.ApiError, "v/CrAtk_vDF001.mp3.*Nobody"):
            self.state.generate("v/CrAtk_vDF001.mp3")
        report = baseline.fill(self.state, ["v"])
        self.assertEqual([path for path, _why in report.failed], ["v/CrAtk_vDF001.mp3"])
        # Setting an invalid pick is refused and keeps the saved one (plan/261109-1221/PO4).
        self.state.set_line_character("v/CrAtk_NM002.mp3", str(self.char("d/f")))
        for bad in (str(nobody), "99", "d/f"):
            with self.subTest(bad=bad), self.assertRaises(server.ApiError):
                self.state.set_line_character("v/CrAtk_NM002.mp3", bad)
        self.assertEqual(self.state.line_tone(self.state._by_path["v/CrAtk_NM002.mp3"]).chosen,
                         str(self.char("d/f")))

    def test_a_pick_is_a_reference_and_old_takes_and_clips_stay(self) -> None:
        # plan/261109-1221/PO3, plan/261109-1221/I4: re-clone the picked
        # character, then clear the pick.
        path = "d/f/Atk_DF001.mp3"
        self.state.set_line_character(path, str(self.char("n/m")))
        first = self.state.generate(path)
        self.state.promote(path, first["candidate"])
        made = dict(self.bundle.store.provenance_for(path) or {})
        self.bundle.store.set_group_voice("n/m", {"voice_id": "NM2", "voice_name": "Nord 2"})
        self.state.generate(path)
        self.assertEqual(self.voice_sent(), "NM2")
        self.state.set_line_character(path, "")
        self.state.generate(path)
        self.assertEqual(self.voice_sent(), "DF")
        self.assertEqual(self.bundle.store.provenance_for(path), made)
        self.assertEqual(made["voice_id"], "NM")
        kept = [take for take in self.bundle.store.candidates(path)
                if take["candidate"] == first["candidate"]]
        self.assertEqual([take["voice_id"] for take in kept], ["NM"])

    def test_a_borrowing_bank_has_no_group_default(self) -> None:
        # Its lines speak as the race bank their file names code (TOOL-0593).
        with self.assertRaisesRegex(server.ApiError, "TOOL-0593"):
            self.state.set_default("v", str(self.char("n/m")))

    def test_the_views_name_each_lines_character(self) -> None:
        handler = object.__new__(server.Handler)
        handler.state = self.state
        view = handler.group_json("d/f")
        self.assertEqual(view["character"]["id"], self.char("d/f"))
        [line] = view["files"]
        self.assertEqual((line["character"], line["character_name"], line["character_choice"]),
                         (self.char("d/f"), "d/f", None))
        names = [item["name"] for item in self.state.characters_json()]
        self.assertEqual(names, ["d/f", "n/m"])


class VideoLineTests(unittest.TestCase):
    """A video's spoken lines in voice-ui (plan/261107-1250/D4, D5, PO4), on
    test_voice_baseline's fixture with a video part beside it: line 1 of
    mw_cavern.bik speaks as n/m's character (2), line 2 as d/f's (1)."""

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
            "video\tline\tstart\tenglish\tspanish\tenglish_source\tcharacter\tnote\n"
            f"mw_cavern.bik\t1\t0\tNerevar reborn.\t{first}\towner\t2\t\n"
            "mw_cavern.bik\t2\t20.5\tGo.\tVe.\towner\t1\t\n", encoding="utf-8")

    def reload(self) -> None:
        self.use(catalog.build(self.root / "vo", [], [("Morrowind", self.fixture.plugin)],
                               videos=self.part))

    def voice_sent(self) -> str:
        return str(self.state.client.text_to_speech.call_args.args[0])

    def test_the_catalog_lists_each_line_with_its_character_and_bounds(self) -> None:
        first = self.state.entry("Video/mw_cavern/1.mp3")
        self.assertEqual((first["group"], first["character"], first["spanish"]),
                         ("Video/mw_cavern", "2", "Nerevar renacido."))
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

    def test_a_tones_override_wins_over_the_rows_character(self) -> None:
        self.state.set_line_character("Video/mw_cavern/1.mp3", "1")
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
    """A clone auditions only lines that speak as the cloned character
    (plan/261109-1221/D10)."""

    setUp = test_voice_baseline.CloneTests.setUp

    def test_a_line_that_picks_another_character_is_not_auditioned(self) -> None:
        self.bundle.store.set_group_voice("Misc/x", {"voice_id": "X", "voice_name": "X"})
        tones.set_override(self.bundle.tones_path, "d/m/Hlo_DM002.mp3",
                           character=str(self.bundle.store.characters().groups["Misc/x"]),
                           known=self.bundle.store.characters())
        takes = baseline.clone(self.state, "d/m")
        neutral = [take.path for take in takes if take.tone == "neutral"]
        self.assertEqual(len(neutral), 1)
        self.assertNotEqual(neutral[0], "d/m/Hlo_DM002.mp3")
        cid = self.bundle.store.characters().groups["d/m"]
        for take in takes:
            tone = self.state.line_tone(self.state._by_path[take.path])
            self.assertEqual((tone.character, tone.voice["voice_id"]), (cid, "V1"))


class CharacterSelectionTests(unittest.TestCase):
    """plan/261109-1221/PO8: clone, fill and audition select by character. Character 3 is
    Misc/dock's default and speaks video line 2; Misc/dock2 picks n/m's
    character instead. (The mod layer half is
    test_mod_clips.ModVoiceUiTests.test_fill_by_character_takes_every_layers_lines.)"""

    use = test_voice_baseline.VampireFillTests.use
    write_lines = VideoLineTests.write_lines
    reload = VideoLineTests.reload

    def setUp(self) -> None:
        VideoLineTests.setUp(self)  # type: ignore[arg-type]
        self.officer = self.bundle.store.create_character("Officer")
        self.bundle.store.set_default("Misc/dock", self.officer)
        (self.part / "videos.tsv").write_text(
            (self.part / "videos.tsv").read_text(encoding="utf-8").replace(
                "\towner\t1\t", f"\towner\t{self.officer}\t"), encoding="utf-8")
        files = [{"path": f"Misc/dock{n}.mp3", "key": f"misc/dock{n}", "group": "Misc/dock",
                  "english": f"State your name, number {n}.",
                  "spanish": f"Di tu nombre, número {n}.", "sources": []}
                 for n in (1, 2)]
        (self.state.vo_root / "Misc").mkdir(exist_ok=True)
        for entry in files:
            self.fixture.cache.put(entry["key"], duration=2.0, loudness=-20.0)
            (self.state.vo_root / entry["path"]).write_bytes(b"")
        self.reload()
        built = self.state._catalog
        self.use(catalog.Catalog(
            groups=[*built.groups, {"key": "Misc/dock", "label": "Misc/dock", "kind": "misc"}],
            files=[entry for entry in built.files if entry["group"] != "Misc/dock"] + files))
        self.state.set_line_character("Misc/dock2.mp3", "2")

    def test_a_characters_lines_span_its_groups_and_videos(self) -> None:
        self.assertEqual(
            {entry["path"] for entry in baseline.character_entries(self.state, self.officer)},
            {"Misc/dock1.mp3", "Video/mw_cavern/2.mp3"})

    def test_a_clone_samples_only_the_characters_lines(self) -> None:
        picked = mock.MagicMock(side_effect=lambda _state, entries, _tone: [])
        with mock.patch.object(baseline, "pick_sample", picked):
            baseline.clone(self.state, str(self.officer), dry_run=True)
        self.assertEqual({entry["path"] for entry in picked.call_args.args[1]},
                         {"Misc/dock1.mp3", "Video/mw_cavern/2.mp3"})

    def handler(self) -> server.Handler:
        handler = object.__new__(server.Handler)
        handler.state = self.state
        return handler

    def test_the_api_lists_a_characters_lines_and_counts(self) -> None:
        # plan/261109-1221/PO5: one character's page holds its lines across
        # groups and videos, and gives the slug a stale link is sent to.
        key = server.character_bank(self.officer)
        page = self.handler().group_json(key)
        self.assertEqual({line["path"] for line in page["files"]},
                         {"Misc/dock1.mp3", "Video/mw_cavern/2.mp3"})
        self.assertEqual((page["label"], page["kind"], page["character"]["slug"]),
                         ("Officer", "character", "officer"))
        listed = {item["id"]: item for item in self.handler().characters_json(True)}
        self.assertEqual(listed[self.officer]["counts"]["files"], 2)
        self.assertEqual(listed[2]["counts"]["files"],
                         len(self.state.bank_entries(server.character_bank(2))))
        with self.assertRaisesRegex(server.ApiError, "no character 99"):
            self.handler().group_json(server.character_bank(99))

    def test_a_reclone_keeps_the_old_voice_for_the_borrowers_named(self) -> None:
        # plan/261109-1221/D12: Guard keeps the officer's old voice, Clerk
        # follows the new one; a character that borrows nothing is refused.
        store_ = self.bundle.store
        store_.set_voice(self.officer, {"voice_id": "OFF", "voice_name": "Officer"})
        guard, clerk = store_.create_character("Guard"), store_.create_character("Clerk")
        store_.set_voice_from(guard, self.officer)
        store_.set_voice_from(clerk, self.officer)
        key = server.character_bank(self.officer)
        mp3 = store_.write_sample(key, store.uuid7(), {"paths": ["Misc/dock1.mp3"]})
        mp3.write_bytes(b"mp3")
        sample = mp3.stem
        self.state.client.add_voice.return_value = {"voice_id": "OFF2",
                                                    "requires_verification": False}
        self.state.client.voices.return_value = []
        with self.assertRaisesRegex(server.ApiError, "does not borrow"):
            self.state.create_voice(key, sample, "Officer 2", keep=[2])
        self.state.client.add_voice.assert_not_called()
        # A repeated id keeps once: the second pass must not find Guard
        # detached and fail after the clone.
        made = self.state.create_voice(key, sample, "Officer 2", keep=[guard, guard])
        self.assertEqual(made["character"]["borrowers"], [clerk])
        table = store_.characters()
        self.assertEqual((characters.voice(table, guard, "neutral")["voice_id"],
                          characters.voice(table, clerk, "neutral")["voice_id"]),
                         ("OFF", made["voice_id"]))

    def test_a_characters_sample_refuses_a_line_that_speaks_as_another(self) -> None:
        # Misc/dock2 is in Misc/dock but picks n/m's character, as a line
        # just moved off the officer's page would.
        key = server.character_bank(self.officer)
        with self.assertRaisesRegex(server.ApiError, "not lines of .*Misc/dock2.mp3"):
            self.state.build_sample(key, ["Misc/dock1.mp3", "Misc/dock2.mp3"])
        self.assertEqual(list(self.bundle.store.samples(key)), [])

    def test_a_fill_takes_all_of_them(self) -> None:
        self.bundle.store.set_voice(self.officer, {"voice_id": "OFF", "voice_name": "Officer"})
        report = baseline.fill(self.state, [str(self.officer)])
        self.assertEqual(report.filled, {str(self.officer): 2})
        sent = {call.args[1]: call.args[0]
                for call in self.state.client.text_to_speech.call_args_list}
        self.assertEqual(sent, {"Di tu nombre, número 1.": "OFF", "Ve.": "OFF"})


if __name__ == "__main__":
    unittest.main()
