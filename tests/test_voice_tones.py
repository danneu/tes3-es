"""A line's tone: prefix rule, per-line override, and the bank's tone voices
(plan/261023-0940/D1-D3, I4, I6)."""
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import test_voice_twins
from tools.checks import characters as characters_check
from tools.voice import characters, tones
from tools.voice.ui import catalog, eleven, server, store

BANK: dict[str, Any] = {
    "voice_id": "base", "voice_name": "Base", "model_id": "eleven_v4",
    "settings": dict(store.DEFAULT_SETTINGS),
    "tones": {
        "fear": {"voice_id": "afraid", "voice_name": "Afraid", "settings": {"stability": 0.2}},
    },
}


class PrefixRuleTests(unittest.TestCase):
    def test_the_file_prefix_names_the_tone(self) -> None:
        self.assertEqual(tones.prefix_tone("d/m/Atk_DM001.mp3"), "aggressive")
        self.assertEqual(tones.prefix_tone("d/m/CrAtk_DM001.mp3"), "aggressive")
        self.assertEqual(tones.prefix_tone("d/m/int_DM001.mp3"), "aggressive")
        self.assertEqual(tones.prefix_tone("d/m/bFle_DM001.mp3"), "fear")
        self.assertEqual(tones.prefix_tone("d/m/Hit_DM001.mp3"), "pain")
        self.assertEqual(tones.prefix_tone("d/m/Hlo_DM001.mp3"), "neutral")

    def test_an_unmapped_or_missing_prefix_is_neutral(self) -> None:
        self.assertEqual(tones.prefix_tone("d/m/uni_DM001.mp3"), "neutral")
        self.assertEqual(tones.prefix_tone("Misc/moan.mp3"), "neutral")

    def test_a_twin_path_keeps_its_male_lines_tone(self) -> None:
        self.assertEqual(tones.prefix_tone("a/f/Atk_AF001F.mp3"), "aggressive")


def bank_table(config: dict[str, Any]) -> characters.Table:
    """A table whose character 1, d/m's default, has `config`."""
    return characters.Table({1: {"name": "Dark Elf, male", **config}}, {"d/m": 1})


class ResolveTests(unittest.TestCase):
    def test_a_tone_lays_its_voice_and_settings_over_the_base(self) -> None:
        fear = tones.resolve("d/m/Fle_DM001.mp3", "d/m", bank_table(BANK), {})
        self.assertEqual((fear.name, fear.source), ("fear", "rule"))
        self.assertEqual(fear.voice["voice_id"], "afraid")
        self.assertEqual(fear.voice["model_id"], "eleven_v4")
        self.assertEqual(fear.voice["settings"]["stability"], 0.2)
        self.assertEqual(fear.voice["settings"]["similarity_boost"], 0.75)
        self.assertEqual(fear.direction, "")

    def test_a_tone_sends_no_direction_of_its_own(self) -> None:
        # TOOL-0527: an old `direction` key on a tone is not a fallback.
        bank = {"voice_id": "base", "tones": {"aggressive": {"direction": "angry"}}}
        self.assertEqual(tones.resolve("d/m/Atk_DM001.mp3", "d/m", bank_table(bank), {}).direction, "")

    def test_a_tone_the_bank_leaves_out_speaks_plainly_with_the_base_voice(self) -> None:
        pain = tones.resolve("d/m/Hit_DM001.mp3", "d/m", bank_table(BANK), {})
        self.assertEqual(pain.voice["voice_id"], "base")
        self.assertEqual(pain.direction, "")
        bare = tones.resolve("d/m/Atk_DM001.mp3", "d/m", bank_table({"voice_id": "base"}), {})
        self.assertEqual((bare.name, bare.direction), ("aggressive", ""))

    def test_an_override_beats_the_prefix_rule(self) -> None:
        overrides = {"d/m/hlo_dm001.mp3": tones.Override("aggressive", "")}
        line = tones.resolve("d/m/Hlo_DM001.mp3", "d/m", bank_table(BANK), overrides)
        self.assertEqual((line.name, line.source, line.direction),
                         ("aggressive", "override", ""))

    def test_a_line_keeps_its_own_direction(self) -> None:
        overrides = {"d/m/atk_dm001.mp3": tones.Override("", "sneering")}
        line = tones.resolve("d/m/Atk_DM001.mp3", "d/m", bank_table(BANK), overrides)
        self.assertEqual((line.name, line.source, line.direction),
                         ("aggressive", "rule", "sneering"))


class OverrideTableTests(unittest.TestCase):
    def setUp(self) -> None:
        self.table = Path(self.enterContext(tempfile.TemporaryDirectory())) / "tones.tsv"

    def test_a_missing_table_overrides_nothing(self) -> None:
        self.assertEqual(tones.read_overrides(self.table), {})

    def test_columns_are_set_apart_and_an_empty_row_is_dropped(self) -> None:
        tones.set_override(self.table, "d/m/Hlo_DM002.mp3", tone="fear")
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", direction="[whispering]")
        tones.set_override(self.table, "d/m/Hlo_DM001.mp3", tone="pain")
        self.assertEqual(tones.read_overrides(self.table), {
            "d/m/hlo_dm001.mp3": tones.Override("pain", "whispering"),
            "d/m/hlo_dm002.mp3": tones.Override("fear", ""),
        })
        self.assertEqual(self.table.read_text(encoding="utf-8").splitlines(), [
            "path\ttone\tdirection",
            "d/m/Hlo_DM001.mp3\tpain\twhispering",
            "d/m/Hlo_DM002.mp3\tfear\t",
        ])
        tones.set_override(self.table, "d/m/Hlo_DM002.mp3", tone="")
        self.assertNotIn("d/m/hlo_dm002.mp3", tones.read_overrides(self.table))

    def test_a_write_normalizes_every_row(self) -> None:
        self.table.write_text("path\ttone\tdirection\nd/m/Hlo_DM001.mp3\t\tgruff, slow\n",
                              encoding="utf-8")
        tones.set_override(self.table, "d/m/Hlo_DM002.mp3", direction="[angry]")
        self.assertEqual(self.table.read_text(encoding="utf-8").splitlines()[1],
                         "d/m/Hlo_DM001.mp3\t\tgruff,slow")

    def test_an_unknown_tone_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            tones.set_override(self.table, "d/m/Hlo_DM001.mp3", tone="sad")
        self.table.write_text("path\ttone\tdirection\nd/m/Hlo_DM001.mp3\tsad\t\n",
                              encoding="utf-8")
        with self.assertRaises(ValueError):
            tones.read_overrides(self.table)


class StoreToneTests(unittest.TestCase):
    def test_saving_the_base_voice_keeps_the_banks_tones(self) -> None:
        voices = store.Store(Path(self.enterContext(tempfile.TemporaryDirectory())))
        voices.set_group_voice("d/m", BANK)
        saved = voices.set_group_voice("d/m", {"voice_id": "new", "voice_name": "New"})
        self.assertEqual(saved["tones"], BANK["tones"])
        # A tone keeps only voice fields; a direction is a line's (TOOL-0527).
        cleared = voices.set_group_voice("d/m", {"voice_id": "new",
                                           "tones": {"aggressive": {"direction": "angry"}}})
        self.assertNotIn("tones", cleared)
        with self.assertRaises(ValueError):
            voices.set_group_voice("d/m", {"voice_id": "new", "tones": {"sad": {}}})

    def test_a_banks_tags_survive_a_save_without_them_and_store_plain(self) -> None:
        voices = store.Store(Path(self.enterContext(tempfile.TemporaryDirectory())))
        saved = voices.set_group_voice("h/f", {"voice_id": "v", "tags": ["[taunting]", " sharply ",
                                                                   "taunting", ""]})
        self.assertEqual(saved["tags"], ["taunting", "sharply"])
        self.assertEqual(voices.set_group_voice("h/f", {"voice_id": "v2"})["tags"],
                         ["taunting", "sharply"])
        self.assertNotIn("tags", voices.set_group_voice("h/f", {"voice_id": "v2", "tags": []}))

    def test_setting_tags_keeps_the_rest_of_the_bank(self) -> None:
        voices = store.Store(Path(self.enterContext(tempfile.TemporaryDirectory())))
        voices.set_group_voice("d/m", {**BANK, "tags": ["snob"]})
        cid = voices.characters().groups["d/m"]
        self.assertEqual(voices.set_tags(cid, ["snob", "[deadpan]", "snob"]), ["snob", "deadpan"])
        bank = voices.group_character("d/m") or {}
        self.assertEqual((bank["tags"], bank["tones"]), (["snob", "deadpan"], BANK["tones"]))
        self.assertEqual(voices.set_tags(cid, []), [])
        self.assertNotIn("tags", voices.group_character("d/m") or {})
        with self.assertRaises(ValueError):
            voices.set_tags(cid + 1, ["snob"])


class BracketTests(unittest.TestCase):
    def test_a_model_that_speaks_tags_refuses_brackets_in_the_line(self) -> None:
        with self.assertRaises(ValueError):
            eleven.directed_text("", "[Gran bostezo.] Qué sueño.", "eleven_multilingual_v2")
        self.assertEqual(eleven.directed_text("", "[Gran bostezo.] Qué sueño.", "eleven_v4"),
                         "[Gran bostezo.] Qué sueño.")


class GenerateTests(unittest.TestCase):
    """State.generate takes the line's tone; the API and the audio tools are stubbed."""

    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        entry = {"path": "d/m/Atk_DM001.mp3", "key": "d/m/atk_dm001", "group": "d/m",
                 "english": "Die!", "spanish": "¡Muere!", "sources": []}
        state = object.__new__(server.State)
        self.bundle = test_voice_twins.bundle(root)
        self.bundle.store.set_group_voice("d/m", BANK)
        self.bundle.audio_cache.loudness.return_value = -20.0
        state.bundles = {"core": self.bundle}
        state.vo_root = root / "vo"
        state.client = mock.MagicMock()
        state.client.text_to_speech.return_value = b"mp3"
        state._catalog = catalog.Catalog(files=[entry], groups=[])
        state._by_path = {entry["path"]: entry}
        state._by_folded = {entry["path"].casefold(): entry["path"]}
        state._catalog_lock = mock.MagicMock()
        self.state = state
        self.enterContext(mock.patch.object(server.audio, "normalize"))
        self.enterContext(mock.patch.object(server.audio, "probe_duration", return_value=1.0))

    def sent(self) -> str:
        return str(self.state.client.text_to_speech.call_args.args[1])

    def test_a_line_with_no_direction_is_sent_with_no_tags(self) -> None:
        meta = self.state.generate("d/m/Atk_DM001.mp3")
        self.assertEqual(self.sent(), "¡Muere!")
        self.assertEqual(meta["tone"], "aggressive")
        self.assertNotIn("direction", meta)
        self.assertEqual(tones.read_overrides(self.bundle.tones_path), {})

    def test_a_typed_direction_is_saved_for_the_next_take(self) -> None:
        self.state.generate("d/m/Atk_DM001.mp3", direction="[sneering]")
        self.state.generate("d/m/Atk_DM001.mp3")
        self.assertEqual(self.sent(), "[sneering] ¡Muere!")
        self.state.generate("d/m/Atk_DM001.mp3", direction="")
        self.assertEqual(self.sent(), "¡Muere!")
        self.assertEqual(tones.read_overrides(self.bundle.tones_path), {})

    def test_an_overridden_tone_picks_its_voice(self) -> None:
        tones.set_override(self.bundle.tones_path, "d/m/Atk_DM001.mp3", tone="fear")
        self.state.generate("d/m/Atk_DM001.mp3")
        self.assertEqual(self.state.client.text_to_speech.call_args.args[0], "afraid")
        self.assertEqual(self.sent(), "¡Muere!")


class PlainDirectionTests(unittest.TestCase):
    """The owner never types brackets; the send adds them (eleven.directed_text)."""

    def test_brackets_come_off_and_tags_join_with_commas(self) -> None:
        self.assertEqual(tones.plain_direction("[slow, angry]"), "slow,angry")
        self.assertEqual(tones.plain_direction("[slow][angry]"), "slow,angry")
        self.assertEqual(tones.plain_direction(" slow,  angry "), "slow,angry")
        self.assertEqual(tones.plain_direction("gruff, very  slowly,,"), "gruff,very slowly")
        self.assertEqual(tones.plain_direction(""), "")

    def test_the_check_names_a_hand_edited_direction(self) -> None:
        # Every write normalizes the table; the `characters` check catches
        # a hand edit (tools/checks/characters.py#direction_problems).
        with tempfile.TemporaryDirectory() as temp:
            table = Path(temp) / "tones.tsv"
            self.assertEqual(characters_check.direction_problems(table), [])
            table.write_text("path\ttone\tdirection\n"
                             "d/m/A.mp3\t\tslow,angry\nd/m/B.mp3\t\t[slow] [angry]\n"
                             "d/m/C.mp3\tfear\t\n", encoding="utf-8")
            self.assertEqual(characters_check.direction_problems(table),
                             ["characters: voice-tones d/m/B.mp3 has the direction "
                              "'[slow] [angry]', written 'slow,angry'"])

    def test_a_plain_direction_is_sent_as_one_tag(self) -> None:
        self.assertEqual(eleven.directed_text("slow, angry", "¡Fuera!", "eleven_v4"),
                         "[slow, angry] ¡Fuera!")

    def test_the_table_form_is_sent_in_the_documented_form(self) -> None:
        # The table stores "slow,angry"; ElevenLabs documents "[a, b]".
        self.assertEqual(eleven.directed_text("slow,angry", "¡Fuera!", "eleven_v4"),
                         "[slow, angry] ¡Fuera!")


if __name__ == "__main__":
    unittest.main()
