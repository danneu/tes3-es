"""Behavioral coverage for the voice catalog's pure functions."""

from pathlib import Path
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock
import uuid

from tools.voice import voice_progress
from tools.voice.ui import audio, catalog, eleven, server, store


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

    def test_only_a_whole_labelled_subtitle_loses_its_label(self) -> None:
        self.assertEqual(catalog.spoken_text("Larienna: 'Adiós, amigo mío.'"), "Adiós, amigo mío.")
        self.assertEqual(catalog.spoken_text("Nota: dos 'puntos' aquí"), "Nota: dos 'puntos' aquí")
        self.assertEqual(catalog.spoken_text("Muere como un perro."), "Muere como un perro.")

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

    def test_a_vampire_line_borrows_the_race_bank_its_name_codes(self) -> None:
        def voice(path: str, group: str = "v") -> str:
            return catalog.voice_group({"path": path, "group": group})
        self.assertEqual(voice("v/CrAtk_vDF005.mp3"), "d/f")
        self.assertEqual(voice("v\\Hit_vHM001.mp3"), "h/m")
        self.assertEqual(voice("v/CrAtk_NF002.mp3"), "n/f")
        self.assertEqual(voice("d/m/Hit_DM001.mp3", "d/m"), "d/m")
        self.assertEqual(voice("Misc/slpr/Slpr_01.mp3", "Misc/slpr/slpr"), "Misc/slpr/slpr")

    def test_a_vampire_line_whose_name_codes_no_bank_is_refused(self) -> None:
        for name in ("v/hit1.mp3", "v/CrAtk_vXF001.mp3", "v/CrAtk_vF001.mp3"):
            with self.subTest(name), self.assertRaisesRegex(ValueError, "codes none"):
                catalog.voice_group({"path": name, "group": "v"})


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

    def test_a_dialogue_line_wins_over_a_say_subtitle(self) -> None:
        sources = catalog.sources_from_records(
            [
                {"type": "Script", "id": "s", "text": 'Say "Vo\\D\\M\\Flw_DM003.mp3" "Thank you."\n'},
                self.info("1", "Vo\\d\\m\\Flw_DM003.mp3", "Careful with that, friend!"),
            ],
            "Morrowind",
        )
        index = catalog.index_sources(sources)
        self.assertEqual(catalog.first_text(index["d/m/flw_dm003"]), "Careful with that, friend!")

    def test_a_mods_other_words_for_a_clip_are_listed_once(self) -> None:
        # A mod that rewrites a vanilla subtitle often writes what the actor
        # says (PfP's "Curse this weather." on Hlo_OM074, which core had
        # voiced from "I hate this weather.").
        vanilla = catalog.sources_from_records(
            [self.info("1", "vo\\o\\m\\Hlo_OM074.mp3", "I hate this weather.")], "Morrowind")
        mod = catalog.sources_from_records(
            [self.info("1", "vo\\o\\m\\Hlo_OM074.mp3", "Curse this weather."),
             self.info("2", "Vo\\o\\m\\Hlo_OM074.mp3", "Curse this weather."),
             self.info("3", "vo\\o\\m\\Hlo_OM074.mp3", "I hate this weather!")], "pfp")
        self.assertEqual(catalog.mod_english(vanilla, mod),
                         [{"layer": "pfp", "text": "Curse this weather."}])

    def test_a_mods_spelling_fix_is_not_listed(self) -> None:
        vanilla = catalog.sources_from_records(
            [self.info("1", "vo\\o\\m\\Hlo_OM096.mp3", "How may I help you, Cyrodil?")],
            "Morrowind")
        mod = catalog.sources_from_records(
            [self.info("1", "vo\\o\\m\\Hlo_OM096.mp3", "How may I help you, Cyrodiil?")], "pfp")
        self.assertEqual(catalog.mod_english(vanilla, mod), [])

    def test_topic_comes_from_the_src_file_name(self) -> None:
        self.assertEqual(catalog.topic_from_filename("0839_Idle.json"), "Idle")
        self.assertEqual(catalog.topic_from_filename("05_Script.json"), "Script")


class VoiceSettingsTests(unittest.TestCase):
    def test_neutral_speed_is_not_sent(self) -> None:
        prepared = eleven.voice_settings(dict(store.DEFAULT_SETTINGS), "eleven_multilingual_v2")
        self.assertNotIn("speed", prepared)
        self.assertEqual(prepared["stability"], 0.5)
        self.assertTrue(prepared["use_speaker_boost"])

    def test_a_changed_speed_is_sent(self) -> None:
        prepared = eleven.voice_settings({**store.DEFAULT_SETTINGS, "speed": 0.9},
                                         "eleven_multilingual_v2")
        self.assertEqual(prepared["speed"], 0.9)

    def test_v4_gets_only_stability_and_similarity(self) -> None:
        settings = {**store.DEFAULT_SETTINGS, "speed": 0.9, "style": 0.3}
        for model in ("eleven_v4", "eleven_v4_turbo"):
            self.assertEqual(eleven.voice_settings(settings, model),
                             {"stability": 0.5, "similarity_boost": 0.75})
            self.assertEqual(eleven.applied_settings(settings, model),
                             {"stability": 0.5, "similarity_boost": 0.75})


class DirectedTextTests(unittest.TestCase):
    """A direction leads the line as audio tags, only on models that read them."""

    def test_no_direction_sends_the_line_unchanged(self) -> None:
        self.assertEqual(eleven.directed_text("  ", "Esstúpido.", "eleven_multilingual_v2"),
                         "Esstúpido.")

    def test_bracketed_tags_lead_the_line(self) -> None:
        self.assertEqual(eleven.directed_text("[furious] [shouting]", "¡Muere!", "eleven_v4"),
                         "[furious] [shouting] ¡Muere!")

    def test_a_bare_direction_becomes_one_tag(self) -> None:
        self.assertEqual(eleven.directed_text(" sneering ", "Esstúpido.", "eleven_v4"),
                         "[sneering] Esstúpido.")

    def test_a_model_that_speaks_tags_refuses_a_direction(self) -> None:
        with self.assertRaises(ValueError):
            eleven.directed_text("[sneering]", "Esstúpido.", "eleven_multilingual_v2")


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.store = store.Store(self.root)
        self.addCleanup(self.temporary.cleanup)

    def test_voice_configs_round_trip_with_defaults_filled_in(self) -> None:
        written = self.store.set_group_voice("d/m", {"voice_id": "v1", "voice_name": "Someone"})
        self.assertEqual(written["model_id"], eleven.DEFAULT_MODEL)
        self.assertEqual(written["settings"], store.DEFAULT_SETTINGS)
        self.assertNotIn("note", written)
        self.store.set_group_voice("Misc/chargen cap", {"voice_id": "v2", "note": "by hand"})
        self.assertEqual(sorted(self.store.characters().groups), ["Misc/chargen cap", "d/m"])
        self.assertEqual(self.store.group_character("d/m"), {**written, "name": "d/m"})
        self.assertIsNone(self.store.group_character("a/f"))

    def test_provenance_reads_see_other_writers_and_hand_out_copies(self) -> None:
        path = "b/m/Hlo_BM001.mp3"
        self.store.set_provenance(path, {"tool": "elevenlabs", "review": "auto"})
        mine = self.store.provenance_for(path) or {}
        mine["review"] = "approved"
        self.store.provenance()[path]["review"] = "approved"
        self.assertEqual((self.store.provenance_for(path) or {})["review"], "auto")
        # Another process (the fill, voice-drop) writes the same file.
        store.Store(self.root).set_provenance(path, {"tool": "elevenlabs", "review": "approved"})
        self.assertEqual((self.store.provenance_for(path) or {})["review"], "approved")

    def test_training_audio_is_fetched_once_and_ids_are_checked(self) -> None:
        fetched: list[str] = []

        def fetch(voice_id: str) -> bytes:
            fetched.append(voice_id)
            return b"mp3"

        first = self.store.training_audio("wpSB3l133nxlFgRqjb9C", fetch)
        again = self.store.training_audio("wpSB3l133nxlFgRqjb9C", fetch)
        self.assertEqual((first, first.read_bytes(), fetched), (again, b"mp3", ["wpSB3l133nxlFgRqjb9C"]))
        with self.assertRaises(ValueError):
            self.store.training_audio("../voices", fetch)

    def test_candidate_ids_are_unique_and_in_creation_order(self) -> None:
        path = "b/m/Hlo_BM001.mp3"
        self.assertEqual(self.store.candidate_ids(path), [])
        first = store.uuid7()
        self.store.write_candidate(path, first, b"audio", {"tool": "elevenlabs"})
        second = store.uuid7()
        self.store.write_candidate(path, second, b"audio", {"tool": "elevenlabs"})
        self.assertEqual(self.store.candidate_ids(path), [first, second])
        self.assertTrue(self.store.delete_candidate(path, first))
        self.assertEqual(self.store.candidate_ids(path), [second])
        third = store.uuid7()
        self.assertNotIn(third, (first, second))
        self.store.write_candidate(path, third, b"audio", {"tool": "elevenlabs"})
        self.assertEqual(self.store.candidate_ids(path), [second, third])

    def test_a_malformed_candidate_id_is_refused(self) -> None:
        for bad in ("1", "", "../../etc/passwd", "not-a-uuid", store.uuid7().upper()):
            with self.assertRaises(ValueError):
                self.store.candidate_files("b/m/Hlo_BM001.mp3", bad)

    def test_deleting_a_candidate_removes_its_three_files(self) -> None:
        path = "b/m/Hlo_BM001.mp3"
        one = store.uuid7()
        raw, normalized, meta = self.store.candidate_files(path, one)
        self.store.write_candidate(path, one, b"audio", {"tool": "elevenlabs"})
        normalized.write_bytes(b"normalized")
        self.assertTrue(all(target.is_file() for target in (raw, normalized, meta)))
        self.assertTrue(self.store.delete_candidate(path, one))
        self.assertFalse(any(target.exists() for target in (raw, normalized, meta)))
        self.assertFalse(self.store.delete_candidate(path, one))

    def test_promotion_copies_the_normalized_take_and_records_provenance(self) -> None:
        path = "b/m/Hlo_BM001.mp3"
        spanish_root = self.root / "data" / "Sound" / "Vo"
        one = store.uuid7()
        self.store.write_candidate(path, one, b"raw", {"tool": "elevenlabs", "candidate": one})
        _raw, normalized, _meta = self.store.candidate_files(path, one)
        normalized.write_bytes(b"normalized")

        destination = self.store.promote(path, one, spanish_root / path)
        self.assertEqual(destination, spanish_root / path)
        self.assertEqual(destination.read_bytes(), b"normalized")

        self.store.set_provenance(path, {"tool": "elevenlabs", "candidate": one, "promoted": "now"})
        self.assertEqual(self.store.candidates(path)[0]["promoted"], True)
        self.assertEqual(self.store.candidates(path)[0]["candidate"], one)
        self.store.drop_provenance(path)
        self.assertIsNone(self.store.provenance_for(path))
        self.assertEqual(self.store.candidates(path)[0]["promoted"], False)

    def test_promoting_a_candidate_without_audio_fails(self) -> None:
        one = store.uuid7()
        self.store.write_candidate("b/m/Hlo_BM001.mp3", one, b"raw", {"tool": "elevenlabs"})
        with self.assertRaises(FileNotFoundError):
            self.store.promote("b/m/Hlo_BM001.mp3", one, self.root / "data")

    def test_numbered_candidates_migrate_to_ids_and_provenance_follows(self) -> None:
        path = "b/m/Atk_BM003.mp3"
        directory = self.store.candidate_dir(path)
        directory.mkdir(parents=True, exist_ok=True)
        for number in (3, 4):
            (directory / f"{number}.raw.mp3").write_bytes(b"raw")
            (directory / f"{number}.mp3").write_bytes(b"normalized")
            store.write_json(directory / f"{number}.json", {"tool": "elevenlabs",
                                                            "candidate": number})
        other = self.store.candidate_dir("b/m/Hlo_BM001.mp3")
        other.mkdir(parents=True, exist_ok=True)
        store.write_json(other / "1.json", {"tool": "elevenlabs", "candidate": 1})
        self.store.set_provenance(path, {"tool": "elevenlabs", "candidate": 3,
                                         "promoted": "now"})
        self.store.set_provenance("b/m/Other.mp3", {"tool": "elevenlabs", "candidate": 9})

        renamed = self.store.migrate_candidates()
        self.assertEqual([item["number"] for item in renamed], [3, 4, 1])
        ids = self.store.candidate_ids(path)
        self.assertEqual(len(ids), 2)
        self.assertEqual(ids, [renamed[0]["id"], renamed[1]["id"]])
        raw, normalized, meta = self.store.candidate_files(path, ids[0])
        self.assertTrue(all(target.is_file() for target in (raw, normalized, meta)))
        self.assertEqual(store.read_json(meta, {})["candidate"], ids[0])

        entry = self.store.provenance_for(path)
        assert entry is not None
        self.assertEqual(entry["candidate"], renamed[0]["id"])
        untouched = self.store.provenance_for("b/m/Other.mp3")
        assert untouched is not None
        self.assertEqual(untouched["candidate"], 9)
        self.assertEqual(self.store.migrate_candidates(), [])

    def test_json_files_are_sorted_and_newline_terminated(self) -> None:
        target = self.root / "voice" / "provenance.json"
        store.write_json(target, {"b": 2, "a": 1})
        self.assertEqual(target.read_text(encoding="utf-8"), '{\n  "a": 1,\n  "b": 2\n}\n')
        self.assertEqual(store.read_json(target, {}), {"a": 1, "b": 2})
        self.assertEqual(store.read_json(self.root / "absent.json", {"x": 1}), {"x": 1})


class Uuid7Tests(unittest.TestCase):
    def test_the_string_carries_the_version_and_variant_bits(self) -> None:
        text = store.uuid7()
        self.assertRegex(text, r"^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")
        self.assertEqual(len(text), 36)
        value = uuid.UUID(text)
        self.assertEqual(value.version, 7)
        self.assertEqual(value.variant, uuid.RFC_4122)
        self.assertTrue(store.is_candidate_id(text))

    def test_the_timestamp_is_the_unix_millisecond_stamp(self) -> None:
        millis = 0x018F_1234_5678
        value = uuid.UUID(store.uuid7_from_millis(millis))
        self.assertEqual(value.int >> 80, millis)

    def test_ids_sort_in_creation_order(self) -> None:
        clock = [1_700_000_000.000, 1_700_000_000.001, 1_700_000_000.002, 1_700_000_000.002]
        with mock.patch.object(store, "_UUID7", None), \
                mock.patch.object(store.time, "time", side_effect=clock):
            made = [store.uuid7() for _ in clock]
        self.assertEqual(made, sorted(made))
        self.assertEqual(len(set(made)), len(made))

    def test_only_a_well_formed_id_is_accepted(self) -> None:
        self.assertFalse(store.is_candidate_id("1"))
        self.assertFalse(store.is_candidate_id(str(uuid.uuid4())))
        self.assertFalse(store.is_candidate_id(store.uuid7() + "x"))


class SkipTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.store = store.Store(self.root)
        self.spanish_root = self.root / "data" / "Sound" / "Vo"
        self.addCleanup(self.temporary.cleanup)

    def test_marking_a_file_records_the_reason_and_can_be_undone(self) -> None:
        path = "ww/WolfHowl.mp3"
        entry = self.store.mark_skip(path, "", self.spanish_root / path)
        self.assertEqual(entry["tool"], "none")
        self.assertEqual(entry["reason"], store.DEFAULT_SKIP_REASON)
        self.assertTrue(entry["marked"])
        self.assertTrue(self.store.is_skipped(path))
        self.assertEqual(self.store.skip_reason(path), store.DEFAULT_SKIP_REASON)
        self.assertEqual(self.store.skipped_paths(), {path})

        self.store.mark_skip(path, "werewolf howl", self.spanish_root / path)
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
            self.store.mark_skip(path, "grunt", target)
        self.assertFalse(self.store.is_skipped(path))

    def test_promotion_replaces_a_mark(self) -> None:
        path = "b/m/Hlo_BM001.mp3"
        self.store.mark_skip(path, "grunt", self.spanish_root / path)
        one = store.uuid7()
        self.store.write_candidate(path, one, b"raw", {"tool": "elevenlabs", "candidate": one})
        _raw, normalized, _meta = self.store.candidate_files(path, one)
        normalized.write_bytes(b"normalized")
        self.store.promote(path, one, self.spanish_root)
        self.store.set_provenance(path, {"tool": "elevenlabs", "candidate": one,
                                         "promoted": "now"})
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

    def test_a_relative_readme_links_an_absolute_image_from_its_own_folder(self) -> None:
        # The recipe passes no readme (README.md, relative) and the layout
        # places the image by an absolute path.
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)
        original = sys.argv
        sys.argv = ["voice_progress.py", str(self.english), str(self.spanish), "README.md",
                    "--svg", str(self.svg.resolve())]
        try:
            voice_progress.main()
        finally:
            sys.argv = original
        self.assertIn(self.svg.relative_to(self.root).as_posix(),
                      self.readme.read_text(encoding="utf-8"))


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


class DeleteOtherCandidatesTests(unittest.TestCase):
    """delete_other_candidates keeps only the promoted candidate."""

    def test_keeps_promoted_only(self) -> None:
        import tempfile
        from tools.voice.ui import store as store_mod

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "voice").mkdir()
            (root / "voice" / "provenance.json").write_text("{}\n", encoding="utf-8")
            (root / "voice" / "characters.json").write_text('{"groups": {}}\n', encoding="utf-8")
            st = store_mod.Store(root)
            path = "b/m/Hlo_BM001.mp3"
            ids = [store_mod.uuid7() for _ in range(3)]
            for cid in ids:
                st.write_candidate(path, cid, b"raw", {"text": "x"})
                _raw, normalized, _meta = st.candidate_files(path, cid)
                normalized.write_bytes(b"norm")
            st.set_provenance(path, {"tool": "elevenlabs", "candidate": ids[1]})
            self.assertEqual(st.delete_other_candidates(path), 2)
            self.assertEqual(st.candidate_ids(path), [ids[1]])
            self.assertEqual(st.delete_other_candidates(path), 0)


class MultipartTests(unittest.TestCase):
    """The hand-built multipart/form-data body for voice cloning."""

    def test_exact_crlf_framing_and_part_headers(self) -> None:
        body = eleven.multipart_body(
            [("name", "Breton male clone"), ("labels", '{"project": "tes3-es"}')],
            [("files", "b_m-sample.mp3", "audio/mpeg", b"\x00\xff\r\nID3")],
            "BOUND",
        )
        self.assertEqual(
            body,
            b"--BOUND\r\n"
            b'Content-Disposition: form-data; name="name"\r\n'
            b"\r\n"
            b"Breton male clone\r\n"
            b"--BOUND\r\n"
            b'Content-Disposition: form-data; name="labels"\r\n'
            b"\r\n"
            b'{"project": "tes3-es"}\r\n'
            b"--BOUND\r\n"
            b'Content-Disposition: form-data; name="files"; filename="b_m-sample.mp3"\r\n'
            b"Content-Type: audio/mpeg\r\n"
            b"\r\n"
            b"\x00\xff\r\nID3\r\n"
            b"--BOUND--\r\n",
        )

    def test_a_boundary_is_random_and_ascii(self) -> None:
        first = eleven.new_boundary()
        second = eleven.new_boundary()
        self.assertNotEqual(first, second)
        self.assertTrue(first.isascii())
        self.assertNotIn('"', first)

    def test_add_voice_sends_the_documented_fields_in_order(self) -> None:
        client = eleven.ElevenClient("k")
        seen: dict[str, object] = {}

        def fake_send(
            method: str, path: str, data: bytes | None, content_type: str | None
        ) -> tuple[bytes, str]:
            seen.update(
                {"method": method, "path": path, "data": data, "content_type": content_type}
            )
            return b'{"voice_id": "V1", "requires_verification": true}', "application/json"

        with mock.patch.object(client, "_send", fake_send):
            answer = client.add_voice(
                name="Breton male clone",
                sample_name="b_m.mp3",
                sample=b"AUDIO",
                description="cloned from three lines",
                labels={"project": "tes3-es", "group": "b/m"},
                remove_background_noise=True,
            )
        self.assertEqual(answer, {"voice_id": "V1", "requires_verification": True})
        self.assertEqual(seen["method"], "POST")
        self.assertEqual(seen["path"], "/v1/voices/add")
        content_type = str(seen["content_type"])
        self.assertTrue(content_type.startswith("multipart/form-data; boundary="))
        boundary = content_type.split("boundary=", 1)[1]
        data = bytes(seen["data"])  # type: ignore[arg-type]
        names = re.findall(rb'(?<!file)name="([^"]+)"', data)
        self.assertEqual(
            names, [b"name", b"description", b"labels", b"remove_background_noise", b"files"]
        )
        self.assertIn(b'{"group": "b/m", "project": "tes3-es"}', data)
        self.assertIn(b"\r\n\r\ntrue\r\n", data)
        self.assertIn(b"AUDIO", data)
        self.assertTrue(data.endswith(("--" + boundary + "--\r\n").encode("ascii")))

    def test_text_to_speech_sends_the_language_code(self) -> None:
        client = eleven.ElevenClient("k")
        bodies: list[dict[str, object]] = []
        paths: list[str] = []

        def fake_send(
            method: str, path: str, data: bytes | None, content_type: str | None
        ) -> tuple[bytes, str]:
            paths.append(path)
            bodies.append(json.loads(data or b"{}"))
            return b"MP3", "audio/mpeg"

        with mock.patch.object(client, "_send", fake_send):
            client.text_to_speech("V1", "¿Y bien?", "eleven_v4", {}, 7, "es")
            client.text_to_speech("V1", "¿Y bien?", "eleven_multilingual_v2", {}, 7, None)
        self.assertTrue(paths[0].endswith("?output_format=mp3_44100_128"))
        self.assertEqual(bodies[0]["language_code"], "es")
        self.assertNotIn("language_code", bodies[1])

    def test_multilingual_v2_detects_the_language_itself(self) -> None:
        self.assertEqual(eleven.language_code("eleven_v4"), "es")
        self.assertIsNone(eleven.language_code("eleven_multilingual_v2"))

    def test_each_call_logs_method_url_and_body_but_never_the_key(self) -> None:
        client = eleven.ElevenClient("SECRET")
        lines: list[str] = []
        client.log = lines.append
        with mock.patch.object(eleven.urllib.request, "urlopen", side_effect=OSError):
            with self.assertRaises(OSError):
                client.text_to_speech("V1", "¿Qué?", "eleven_v4", {}, 7, "es")
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith(
            "elevenlabs POST https://api.elevenlabs.io/v1/text-to-speech/V1?output_format="))
        self.assertIn('"text": "¿Qué?"', lines[0])
        self.assertIn('"language_code": "es"', lines[0])
        self.assertNotIn("SECRET", lines[0])

    def test_a_multipart_call_logs_only_its_type_and_size(self) -> None:
        self.assertEqual(
            eleven.request_line("POST", "https://x/v1/voices/add", b"12345",
                                "multipart/form-data; boundary=b"),
            "elevenlabs POST https://x/v1/voices/add <multipart/form-data, 5 bytes>")

    def test_a_response_without_a_voice_id_is_an_error(self) -> None:
        client = eleven.ElevenClient("k")
        with mock.patch.object(
            client, "_send", lambda *a: (b'{"detail": "nope"}', "application/json")
        ):
            with self.assertRaises(eleven.ElevenError):
                client.add_voice("n", "s.mp3", b"a")


class SampleLimitTests(unittest.TestCase):
    """A voice sample must stay inside the instant-cloning limits."""

    def test_an_empty_selection_is_refused(self) -> None:
        with self.assertRaises(server.ApiError) as caught:
            server.check_sample_limits(0, 0.0)
        self.assertEqual(caught.exception.status, 400)

    def test_at_most_twenty_five_files(self) -> None:
        server.check_sample_limits(25, 10.0)
        with self.assertRaises(server.ApiError) as caught:
            server.check_sample_limits(26, 10.0)
        self.assertIn("25 files", str(caught.exception))

    def test_at_most_ten_minutes(self) -> None:
        server.check_sample_limits(3, 600.0)
        with self.assertRaises(server.ApiError) as caught:
            server.check_sample_limits(3, 600.5)
        self.assertIn("10 minutes", str(caught.exception))


class VoiceSampleAudioTests(unittest.TestCase):
    """Voice samples decode every selected file as a separate ffmpeg input."""

    def test_each_source_and_gap_is_an_independent_filter_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sources = [root / "one.mp3", root / "two.mp3", root / "three.mp3"]
            destination = root / "sample.mp3"
            seen: list[str] = []

            def fake_run(command: list[str], what: str) -> None:
                del what
                seen.extend(command)
                destination.write_bytes(b"sample")

            with mock.patch.object(audio, "make_silence") as make_silence:
                with mock.patch.object(audio, "_run", fake_run):
                    audio.concat_with_gaps(sources, destination)

            make_silence.assert_called_once()
            self.assertEqual(seen.count("-i"), 5)
            complex_filter = seen[seen.index("-filter_complex") + 1]
            self.assertIn("[0:a]aresample=44100", complex_filter)
            self.assertIn("[4:a]aresample=44100", complex_filter)
            self.assertIn("concat=n=5:v=0:a=1[out]", complex_filter)


class CatalogCacheTests(unittest.TestCase):
    """The cached catalog follows a mod layer's built records, whose mtime
    is their build's start, not their write (plan/261104-1610/D4)."""

    def test_records_written_after_the_cache_but_stamped_before_it_are_newer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = root / "voice-catalog.json"
            catalog.write_json(cache, {})
            built = root / "ed.json"
            built.write_text("[]")
            self.assertTrue(catalog.is_stale(cache, [], [], extra=[built]))
            # The records' ctime still shows the write.
            stamp = cache.stat().st_mtime_ns - 1_000_000_000
            os.utime(built, ns=(stamp, stamp))
            self.assertTrue(catalog.is_stale(cache, [], [], extra=[built]))
            catalog.write_json(cache, {})
            self.assertFalse(catalog.is_stale(cache, [], [], extra=[built]))


class VoiceMismatchTests(unittest.TestCase):
    """A promoted file is mismatched when its voice is not the group's voice."""

    def test_a_file_without_spanish_audio_never_mismatches(self) -> None:
        self.assertFalse(server.voice_mismatch(False, "A", "B"))
        self.assertFalse(server.voice_mismatch(False, None, "B"))

    def test_the_same_voice_matches(self) -> None:
        self.assertFalse(server.voice_mismatch(True, "A", "A"))

    def test_a_different_voice_mismatches(self) -> None:
        self.assertTrue(server.voice_mismatch(True, "A", "B"))

    def test_one_known_and_one_missing_mismatches(self) -> None:
        self.assertTrue(server.voice_mismatch(True, None, "B"))
        self.assertTrue(server.voice_mismatch(True, "A", None))
        self.assertTrue(server.voice_mismatch(True, "", "B"))

    def test_both_unknown_is_not_a_mismatch(self) -> None:
        self.assertFalse(server.voice_mismatch(True, None, None))
        self.assertFalse(server.voice_mismatch(True, "", None))


class VoiceStaleTests(unittest.TestCase):
    """Promoted audio is stale only when its underlying words changed."""

    def test_changed_dialogue_is_stale(self) -> None:
        self.assertTrue(server.voice_stale(True, "Lo único que pido", "Todo lo que pido"))

    def test_synthesis_punctuation_and_emphasis_are_ignored(self) -> None:
        self.assertFalse(server.voice_stale(True, "¡Muere, dunmer!", "Mueree... duunmer!"))

    def test_audio_or_generation_text_must_exist(self) -> None:
        self.assertFalse(server.voice_stale(False, "Texto nuevo", "Texto viejo"))
        self.assertFalse(server.voice_stale(True, "Texto nuevo", None))

    def test_pronunciation_override_can_have_a_matching_source_text(self) -> None:
        self.assertFalse(server.voice_stale(True, "dunmer", "dunmer"))
        self.assertTrue(server.voice_stale(True, "dunmer", "doon-mer"))


class SampleStoreTests(unittest.TestCase):
    """Sample ids are validated everywhere they become a file name."""

    def store(self, root: Path) -> "store.Store":
        (root / "voice").mkdir(exist_ok=True)
        return store.Store(root)

    def test_a_malformed_sample_id_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            st = self.store(Path(tmp))
            for bad in ["", "1", "../../etc/passwd", "not-a-uuid", str(uuid.uuid4())]:
                with self.assertRaises(ValueError):
                    st.sample_files("b/m", bad)

    def test_samples_are_listed_newest_first(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            st = self.store(Path(tmp))
            ids = [store.uuid7() for _ in range(3)]
            for index, sample_id in enumerate(ids):
                mp3 = st.write_sample("b/m", sample_id, {"paths": ["p%d" % index]})
                mp3.write_bytes(b"audio")
            listed = [item["sample"] for item in st.samples("b/m")]
            self.assertEqual(listed, list(reversed(ids)))
            self.assertTrue(all(item["exists"] for item in st.samples("b/m")))
            self.assertTrue(st.delete_sample("b/m", ids[0]))
            self.assertEqual(len(st.samples("b/m")), 2)

    def test_the_group_key_becomes_one_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            st = self.store(Path(tmp))
            self.assertEqual(st.sample_dir("Misc/chargen qa").name, "Misc_chargen qa")
            self.assertEqual(st.sample_dir("Misc/chargen qa").parent, st.sample_root)


class SampleAudioRouteTests(unittest.TestCase):
    """/audio/sample/<key>/<id> refuses an id that is not a uuid7."""

    class FakeHandler:
        def __init__(self, state: object) -> None:
            self.state = state
            self.path = "/audio/sample/b%2Fm/whatever"
            self.sent: list[Path] = []

        def send_file(self, path: Path, content_type: str) -> None:
            self.sent.append(path)

        def known_group(self, key: str) -> dict[str, str]:
            return {"key": key}

    def run_route(self, tmp: Path, sample_id: str) -> "SampleAudioRouteTests.FakeHandler":
        (tmp / "voice").mkdir(exist_ok=True)
        state = mock.Mock()
        state.core.return_value.store = store.Store(tmp)
        handler = self.FakeHandler(state)
        server.Handler.route_audio(handler, ["sample", "b", "m", sample_id])
        return handler

    def test_a_bad_id_is_a_400(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(server.ApiError) as caught:
                self.run_route(Path(tmp), "1")
            self.assertEqual(caught.exception.status, 400)

    def test_a_good_id_reaches_the_file_sender(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sample_id = store.uuid7()
            handler = self.run_route(Path(tmp), sample_id)
            self.assertEqual(len(handler.sent), 1)
            self.assertEqual(handler.sent[0].name, sample_id + ".mp3")
