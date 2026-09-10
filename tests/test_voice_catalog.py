"""Behavioral coverage for the voice catalog's pure functions."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import voice_progress
from voice_ui import catalog, eleven, server, store


class NormalizationTests(unittest.TestCase):
    def test_the_three_sound_path_shapes_share_one_key(self) -> None:
        shapes = [
            "Vo\\d\\m\\Hlo_DM085.mp3",
            "vo\\d\\m\\Hlo_DM085.mp3",
            "Vo/d/m/Hlo_DM085.mp3",
            "d/m/Hlo_DM085.mp3",
        ]
        keys = {catalog.join_key(shape) for shape in shapes}
        self.assertEqual(keys, {"d/m/hlo_dm085"})

    def test_wav_say_paths_match_the_shipped_mp3(self) -> None:
        self.assertEqual(
            catalog.join_key("vo\\Misc\\CharGenBoat1.wav"),
            catalog.join_key("Misc/chargenboat1.mp3"),
        )

    def test_normalization_keeps_the_extension(self) -> None:
        self.assertEqual(
            catalog.normalize_sound_path("Vo\\Misc\\CharGen Cap1.mp3"),
            "misc/chargen cap1.mp3",
        )


class GroupTests(unittest.TestCase):
    def test_bank_groups_are_race_and_sex(self) -> None:
        self.assertEqual(catalog.group_for("d/m/Hlo_DM085.mp3"), ("d/m", "Dark Elf, male"))
        self.assertEqual(catalog.group_for("a/f/Idl_AF001.mp3"), ("a/f", "Argonian, female"))

    def test_special_banks_have_their_own_labels(self) -> None:
        self.assertEqual(catalog.group_for("ord/Hlo_ord001.mp3"), ("ord", "Ordinator"))
        self.assertEqual(catalog.group_for("v/hit1.mp3"), ("v", "Vampire (grunts)"))
        self.assertEqual(catalog.group_for("ww/scrm.mp3"), ("ww", "Werewolf (noises)"))

    def test_misc_groups_strip_the_trailing_index(self) -> None:
        self.assertEqual(
            catalog.group_for("Misc/CharGen Cap1.mp3"), ("Misc/chargen cap", "Misc/CharGen Cap")
        )
        self.assertEqual(
            catalog.group_for("Misc/CharGen Cap2.mp3"), ("Misc/chargen cap", "Misc/CharGen Cap")
        )
        self.assertEqual(
            catalog.group_for("Misc/chargenname4.mp3"), ("Misc/chargenname", "Misc/chargenname")
        )
        self.assertEqual(
            catalog.group_for("Misc/CharGen QA10.mp3"), ("Misc/chargen qa", "Misc/CharGen QA")
        )

    def test_misc_subdirectories_are_part_of_the_key(self) -> None:
        self.assertEqual(
            catalog.group_for("Misc/slpr/Slpr_01.mp3"), ("Misc/slpr/slpr", "Misc/slpr/Slpr")
        )

    def test_a_stem_that_is_only_digits_survives(self) -> None:
        self.assertEqual(catalog.group_for("Misc/01.mp3"), ("Misc/01", "Misc/01"))

    def test_group_kind_separates_banks_from_misc(self) -> None:
        self.assertEqual(catalog.group_kind("d/m"), "bank")
        self.assertEqual(catalog.group_kind("ord"), "bank")
        self.assertEqual(catalog.group_kind("Misc/chargen cap"), "misc")


class SayLineTests(unittest.TestCase):
    def test_the_comma_after_say_is_optional(self) -> None:
        text = (
            '\tSay "Vo\\Misc\\bill_assantus.wav", "Thank you."\r\n'
            '"Larienna Macrina"->Say "Vo\\Misc\\bill_fg_nchurdamz01.wav"  "Show yourself!"\r\n'
        )
        self.assertEqual(
            catalog.parse_say_lines(text),
            [
                ("Vo\\Misc\\bill_assantus.wav", "Thank you."),
                ("Vo\\Misc\\bill_fg_nchurdamz01.wav", "Show yourself!"),
            ],
        )

    def test_commented_lines_are_skipped(self) -> None:
        text = '\t;\t\tSay "Vo\\Misc\\bill_intruderalert.wav", "Intruder Alert!"\n'
        self.assertEqual(catalog.parse_say_lines(text), [])

    def test_say_is_case_insensitive(self) -> None:
        text = '\t\tsay, "vo\\o\\f\\Flw_OF003.mp3", "Gracias."\n'
        self.assertEqual(catalog.parse_say_lines(text), [("vo\\o\\f\\Flw_OF003.mp3", "Gracias.")])

    def test_a_say_without_text_still_names_the_file(self) -> None:
        self.assertEqual(
            catalog.parse_say_lines('Say "vo\\Misc\\A2-6_cave_open.mp3"'),
            [("vo\\Misc\\A2-6_cave_open.mp3", "")],
        )


class RecordTests(unittest.TestCase):
    def info(self, record_id: str, sound: str, text: str) -> dict[str, object]:
        return {
            "type": "DialogueInfo",
            "id": record_id,
            "sound_path": sound,
            "text": text,
            "speaker_id": "Fargoth",
        }

    def test_voiced_dialogue_carries_its_topic(self) -> None:
        records = [
            {"type": "Dialogue", "id": "Greeting 1"},
            self.info("1", "Vo\\d\\m\\Hlo_DM085.mp3", "Hello there."),
            {"type": "DialogueInfo", "id": "2", "sound_path": "", "text": "silent"},
        ]
        sources = catalog.sources_from_records(records, "Morrowind")
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0].topic, "Greeting 1")
        self.assertEqual(sources[0].key, "d/m/hlo_dm085")
        self.assertEqual(sources[0].kind, "info")

    def test_a_later_plugin_overrides_the_same_record_id(self) -> None:
        morrowind = catalog.sources_from_records(
            [self.info("1", "Vo\\d\\m\\Hlo_DM085.mp3", "old")], "Morrowind"
        )
        bloodmoon = catalog.sources_from_records(
            [self.info("1", "Vo\\d\\m\\Hlo_DM085.mp3", "new")], "Bloodmoon"
        )
        resolved = catalog.resolve_sources(
            [("Morrowind", morrowind), ("Tribunal", []), ("Bloodmoon", bloodmoon)]
        )
        self.assertEqual([source.text for source in resolved], ["new"])
        self.assertEqual([source.plugin for source in resolved], ["Bloodmoon"])

    def test_records_only_in_an_earlier_plugin_survive(self) -> None:
        morrowind = catalog.sources_from_records(
            [self.info("1", "Vo\\d\\m\\A.mp3", "kept")], "Morrowind"
        )
        tribunal = catalog.sources_from_records(
            [self.info("2", "Vo\\d\\m\\B.mp3", "added")], "Tribunal"
        )
        resolved = catalog.resolve_sources([("Morrowind", morrowind), ("Tribunal", tribunal)])
        self.assertEqual([source.text for source in resolved], ["kept", "added"])

    def test_a_script_overriding_replaces_all_of_its_say_lines(self) -> None:
        first = catalog.sources_from_records(
            [
                {
                    "type": "Script",
                    "id": "chargen",
                    "text": 'Say "vo\\Misc\\a.wav", "one"\nSay "vo\\Misc\\b.wav", "two"\n',
                }
            ],
            "Morrowind",
        )
        second = catalog.sources_from_records(
            [{"type": "Script", "id": "chargen", "text": 'Say "vo\\Misc\\a.wav", "uno"\n'}],
            "Tribunal",
        )
        resolved = catalog.resolve_sources([("Morrowind", first), ("Tribunal", second)])
        self.assertEqual([source.text for source in resolved], ["uno"])

    def test_indexing_and_first_text_pick_the_first_non_empty_line(self) -> None:
        sources = catalog.sources_from_records(
            [
                {"type": "Script", "id": "s", "text": 'Say "vo\\Misc\\a.wav"\n'},
                self.info("1", "Vo\\Misc\\a.mp3", "spoken"),
            ],
            "Morrowind",
        )
        index = catalog.index_sources(sources)
        self.assertEqual(sorted(index), ["misc/a"])
        self.assertEqual(catalog.first_text(index["misc/a"]), "spoken")
        self.assertIsNone(catalog.first_text([]))

    def test_topic_comes_from_the_src_file_name(self) -> None:
        self.assertEqual(catalog.topic_from_filename("0839_Idle.json"), "Idle")
        self.assertEqual(catalog.topic_from_filename("05_Script.json"), "Script")


class VoiceSettingsTests(unittest.TestCase):
    def test_neutral_speed_is_not_sent(self) -> None:
        prepared = eleven.voice_settings(dict(store.DEFAULT_SETTINGS))
        self.assertNotIn("speed", prepared)
        self.assertEqual(prepared["stability"], 0.5)
        self.assertTrue(prepared["use_speaker_boost"])

    def test_a_changed_speed_is_sent(self) -> None:
        prepared = eleven.voice_settings({**store.DEFAULT_SETTINGS, "speed": 0.9})
        self.assertEqual(prepared["speed"], 0.9)


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.store = store.Store(self.root)
        self.addCleanup(self.temporary.cleanup)

    def test_voice_configs_round_trip_with_defaults_filled_in(self) -> None:
        written = self.store.set_voice("d/m", {"voice_id": "v1", "voice_name": "Someone"})
        self.assertEqual(written["model_id"], "eleven_multilingual_v2")
        self.assertEqual(written["settings"], store.DEFAULT_SETTINGS)
        self.assertNotIn("note", written)
        self.store.set_voice("Misc/chargen cap", {"voice_id": "v2", "note": "by hand"})
        self.assertEqual(sorted(self.store.voices()), ["Misc/chargen cap", "d/m"])
        self.assertEqual(self.store.voice_for("d/m"), written)
        self.assertIsNone(self.store.voice_for("a/f"))

    def test_candidate_numbers_are_never_reused(self) -> None:
        path = "b/m/Hlo_BM001.mp3"
        self.assertEqual(self.store.next_candidate(path), 1)
        self.store.write_candidate(path, 1, b"audio", {"tool": "elevenlabs"})
        self.assertEqual(self.store.next_candidate(path), 2)
        self.store.write_candidate(path, 2, b"audio", {"tool": "elevenlabs"})
        self.assertTrue(self.store.delete_candidate(path, 1))
        self.assertEqual(self.store.candidate_numbers(path), [2])
        self.assertEqual(self.store.next_candidate(path), 3)

    def test_deleting_a_candidate_removes_its_three_files(self) -> None:
        path = "b/m/Hlo_BM001.mp3"
        raw, normalized, meta = self.store.candidate_files(path, 1)
        self.store.write_candidate(path, 1, b"audio", {"tool": "elevenlabs"})
        normalized.write_bytes(b"normalized")
        self.assertTrue(all(target.is_file() for target in (raw, normalized, meta)))
        self.assertTrue(self.store.delete_candidate(path, 1))
        self.assertFalse(any(target.exists() for target in (raw, normalized, meta)))
        self.assertFalse(self.store.delete_candidate(path, 1))

    def test_promotion_copies_the_normalized_take_and_records_provenance(self) -> None:
        path = "b/m/Hlo_BM001.mp3"
        spanish_root = self.root / "data" / "Sound" / "Vo"
        self.store.write_candidate(path, 1, b"raw", {"tool": "elevenlabs", "candidate": 1})
        _raw, normalized, _meta = self.store.candidate_files(path, 1)
        normalized.write_bytes(b"normalized")

        destination = self.store.promote(path, 1, spanish_root)
        self.assertEqual(destination, spanish_root / path)
        self.assertEqual(destination.read_bytes(), b"normalized")

        self.store.set_provenance(path, {"tool": "elevenlabs", "candidate": 1, "promoted": "now"})
        self.assertEqual(self.store.candidates(path)[0]["promoted"], True)
        self.store.drop_provenance(path)
        self.assertIsNone(self.store.provenance_for(path))
        self.assertEqual(self.store.candidates(path)[0]["promoted"], False)

    def test_promoting_a_candidate_without_audio_fails(self) -> None:
        self.store.write_candidate("b/m/Hlo_BM001.mp3", 1, b"raw", {"tool": "elevenlabs"})
        with self.assertRaises(FileNotFoundError):
            self.store.promote("b/m/Hlo_BM001.mp3", 1, self.root / "data")

    def test_json_files_are_sorted_and_newline_terminated(self) -> None:
        target = self.root / "voice" / "provenance.json"
        store.write_json(target, {"b": 2, "a": 1})
        self.assertEqual(target.read_text(encoding="utf-8"), '{\n  "a": 1,\n  "b": 2\n}\n')
        self.assertEqual(store.read_json(target, {}), {"a": 1, "b": 2})
        self.assertEqual(store.read_json(self.root / "absent.json", {"x": 1}), {"x": 1})


class SkipTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.store = store.Store(self.root)
        self.spanish_root = self.root / "data" / "Sound" / "Vo"
        self.addCleanup(self.temporary.cleanup)

    def test_marking_a_file_records_the_reason_and_can_be_undone(self) -> None:
        path = "ww/WolfHowl.mp3"
        entry = self.store.mark_skip(path, "", self.spanish_root)
        self.assertEqual(entry["tool"], "none")
        self.assertEqual(entry["reason"], store.DEFAULT_SKIP_REASON)
        self.assertTrue(entry["marked"])
        self.assertTrue(self.store.is_skipped(path))
        self.assertEqual(self.store.skip_reason(path), store.DEFAULT_SKIP_REASON)
        self.assertEqual(self.store.skipped_paths(), {path})

        self.store.mark_skip(path, "werewolf howl", self.spanish_root)
        self.assertEqual(self.store.skip_reason(path), "werewolf howl")

        self.assertTrue(self.store.unmark_skip(path))
        self.assertFalse(self.store.is_skipped(path))
        self.assertIsNone(self.store.skip_reason(path))
        self.assertIsNone(self.store.provenance_for(path))
        self.assertFalse(self.store.unmark_skip(path))

    def test_marking_a_file_with_spanish_audio_is_refused(self) -> None:
        path = "v/hit1.mp3"
        target = self.spanish_root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"audio")
        with self.assertRaises(store.SkipConflict):
            self.store.mark_skip(path, "grunt", self.spanish_root)
        self.assertFalse(self.store.is_skipped(path))

    def test_promotion_replaces_a_mark(self) -> None:
        path = "b/m/Hlo_BM001.mp3"
        self.store.mark_skip(path, "grunt", self.spanish_root)
        self.store.write_candidate(path, 1, b"raw", {"tool": "elevenlabs", "candidate": 1})
        _raw, normalized, _meta = self.store.candidate_files(path, 1)
        normalized.write_bytes(b"normalized")
        self.store.promote(path, 1, self.spanish_root)
        self.store.set_provenance(path, {"tool": "elevenlabs", "candidate": 1, "promoted": "now"})
        self.assertFalse(self.store.is_skipped(path))
        self.assertEqual(self.store.skipped_paths(), set())
        entry = self.store.provenance_for(path)
        assert entry is not None
        self.assertEqual(entry["tool"], "elevenlabs")
        self.assertNotIn("reason", entry)

    def test_a_manual_entry_is_not_a_mark(self) -> None:
        self.store.set_provenance("Misc/CharGen Birth.mp3", {"tool": "manual"})
        self.assertFalse(self.store.is_skipped("Misc/CharGen Birth.mp3"))
        self.assertEqual(self.store.skipped_paths(), set())


class VoiceProgressTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.addCleanup(self.temporary.cleanup)
        self.english = self.root / "en"
        self.spanish = self.root / "es"
        for name in ("a/f/one.mp3", "a/f/two.mp3", "ww/howl.mp3", "ww/scrm.mp3"):
            target = self.english / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"")
        done = self.spanish / "a/f/one.mp3"
        done.parent.mkdir(parents=True, exist_ok=True)
        done.write_bytes(b"")
        self.readme = self.root / "README.md"
        self.readme.write_text(
            f"head\n{voice_progress.START}\nold\n{voice_progress.END}\ntail\n", encoding="utf-8"
        )
        self.svg = self.root / "docs" / "voice-progress.svg"

    def run_main(self, extra: list[str]) -> str:
        argv = [
            "voice_progress.py",
            str(self.english),
            str(self.spanish),
            str(self.readme),
            "--svg",
            str(self.svg),
        ] + extra
        original = sys.argv
        sys.argv = argv
        try:
            voice_progress.main()
        finally:
            sys.argv = original
        return self.svg.read_text(encoding="utf-8")

    def test_without_provenance_only_real_audio_counts(self) -> None:
        self.assertIn("1 / 4", self.run_main([]))

    def test_files_marked_as_needing_no_translation_count_as_ported(self) -> None:
        provenance = self.root / "provenance.json"
        store.write_json(
            provenance,
            {
                "ww/howl.mp3": {"tool": "none", "reason": "no speech"},
                "ww/scrm.mp3": {"tool": "none", "reason": "scream"},
                "a/f/two.mp3": {"tool": "manual"},
            },
        )
        self.assertIn("3 / 4", self.run_main(["--provenance", str(provenance)]))

    def test_a_missing_provenance_file_is_not_an_error(self) -> None:
        self.assertIn("1 / 4", self.run_main(["--provenance", str(self.root / "absent.json")]))


class RangeTests(unittest.TestCase):
    def test_ranges_are_clamped_to_the_file(self) -> None:
        self.assertEqual(server.parse_range("bytes=0-99", 1000), (0, 99))
        self.assertEqual(server.parse_range("bytes=500-", 1000), (500, 999))
        self.assertEqual(server.parse_range("bytes=0-5000", 1000), (0, 999))
        self.assertEqual(server.parse_range("bytes=-100", 1000), (900, 999))

    def test_unusable_ranges_are_ignored(self) -> None:
        self.assertIsNone(server.parse_range("", 1000))
        self.assertIsNone(server.parse_range("items=0-1", 1000))
        self.assertIsNone(server.parse_range("bytes=2000-", 1000))
        self.assertIsNone(server.parse_range("bytes=abc", 1000))


if __name__ == "__main__":
    unittest.main()
