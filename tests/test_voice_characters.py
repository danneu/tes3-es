"""Characters own the voices (plan/261109-1221): the table, borrowing, the
refusals, the check and the migration from the group table."""
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tools.checks import characters as check
from tools.layout import tree
from tools.voice import characters, migrate_characters, tones
from tools.voice.ui import store

# 1 owns a voice with a tone of its own; 2 borrows it with its own model,
# settings and effect; 3 has no voice.
TABLE = characters.Table({
    1: {"name": "Dark Elf, male", "voice_id": "DM", "voice_name": "Dunmer",
        "model_id": "eleven_v4", "settings": {"stability": 0.4},
        "tones": {"fear": {"voice_id": "DM-FEAR", "voice_name": "Dunmer afraid"}},
        "effect": {"gain": 0.5}, "tags": ["gruff"]},
    2: {"name": "Dagoth Ur", "voice_from": 1, "model_id": "eleven_v3",
        "settings": {"stability": 0.9}, "effect": {"gain": 2.0}, "tags": ["booming"]},
    3: {"name": "Nobody"},
}, {"d/m": 1, "Misc/dagoth": 2, "Misc/none": 3})


class BorrowTests(unittest.TestCase):
    def test_a_borrower_takes_the_lenders_ids_and_keeps_the_rest(self) -> None:
        # plan/261109-1221/PO2, plan/261109-1221/D4: base and per-tone
        # voice IDs from the lender; model, settings, effect and tags its own.
        for tone, wanted in (("neutral", "DM"), ("fear", "DM-FEAR")):
            with self.subTest(tone=tone):
                line = tones.resolve(f"Misc/{tone}.mp3", "Misc/dagoth", TABLE,
                                     {f"misc/{tone}.mp3": tones.Override(tone=tone)})
                self.assertEqual((line.character, line.voice["voice_id"]), (2, wanted))
                self.assertEqual((line.voice["model_id"], line.voice["settings"]),
                                 ("eleven_v3", {"stability": 0.9}))
                self.assertEqual((line.effect, line.tags), ({"gain": 2.0}, ("booming",)))

    def test_a_row_beats_a_video_row_and_the_group_default(self) -> None:
        # plan/261109-1221/PO2, plan/261109-1221/D3.
        rows = {"d/m/hlo_dm001.mp3": tones.Override(character="2")}
        self.assertEqual(tones.resolve("d/m/Hlo_DM001.mp3", "d/m", TABLE, rows, given="1")
                         .character, 2)
        self.assertEqual(tones.resolve("d/m/Hlo_DM002.mp3", "d/m", TABLE, rows, given="2")
                         .character, 2)
        self.assertEqual(tones.resolve("d/m/Hlo_DM002.mp3", "d/m", TABLE, rows).character, 1)

    def test_a_line_with_no_voice_resolves_with_its_reason(self) -> None:
        # plan/261109-1221/I2: an error, not an exception, so a view lists the line.
        for group, given, reason in (("Misc/none", "", "Nobody (3) has no voice"),
                                     ("Misc/other", "", "Misc/other has no character"),
                                     ("d/m", "9", "no character 9"),
                                     ("d/m", "x", "no character id")):
            with self.subTest(group=group, given=given):
                line = tones.resolve("Misc/x1.mp3", group, TABLE, {}, given=given)
                self.assertEqual(line.voice, {})
                self.assertIn("Misc/x1.mp3", line.error)
                self.assertIn(reason, line.error)
        orphan = tones.resolve("v/CrAtk_X.mp3", "", TABLE, {}, missing="codes none")
        self.assertEqual((orphan.character, orphan.error), (None, "v/CrAtk_X.mp3: codes none"))

    def test_keeping_the_voice_changes_nothing_a_take_is_made_from(self) -> None:
        # plan/261109-1221/PO9, D12: every tone's voice ID and name, model
        # and settings are what borrowing gave; tags and effect stay.
        table = characters.from_json(json.loads(json.dumps(TABLE.as_json())))
        table.characters[2]["tones"] = {"angry": {"voice_id": "OWN-ANGRY", "model_id": "m2"}}
        before = {tone: characters.voice(table, 2, tone) for tone in tones.TONES}
        kept = characters.keep_voice(table, 2)
        self.assertNotIn("voice_from", kept)
        self.assertEqual({tone: characters.voice(table, 2, tone) for tone in tones.TONES}, before)
        self.assertEqual((kept["effect"], kept["tags"]), ({"gain": 2.0}, ["booming"]))
        table.characters[1]["voice_id"] = "DM2"  # a re-clone of the lender
        self.assertEqual(characters.voice(table, 2, "neutral")["voice_id"], "DM")

    def test_a_chain_or_a_loop_is_refused_at_read(self) -> None:
        # plan/261109-1221/PO4, plan/261109-1221/I3: borrowing is one hop.
        chained = characters.Table({**TABLE.characters, 4: {"name": "Chain", "voice_from": 2}},
                                   {"Misc/chain": 4})
        looped = characters.Table({5: {"name": "A", "voice_from": 6},
                                   6: {"name": "B", "voice_from": 5}}, {"Misc/a": 5})
        for table, group in ((chained, "Misc/chain"), (looped, "Misc/a")):
            with self.subTest(group=group):
                line = tones.resolve(f"{group}1.mp3", group, table, {})
                self.assertIn("one hop", line.error)
                self.assertTrue(any("one hop" in p for p in characters.problems(table)))

    def test_the_check_names_every_broken_reference(self) -> None:
        # plan/261109-1221/PO6.
        data = {"characters": {"1": {"name": "A", "voice_from": 7}, "x": {"name": "B"},
                               "2": {}},
                "groups": {"d/m": 9, "d/f": "nope"}}
        found = characters.problems(characters.from_json(data), data)
        for part in ("'x' is no character id", "group d/f", "group d/m names character 9",
                     "borrows the voice of character 7", "character 2 has no name"):
            with self.subTest(part=part):
                self.assertTrue(any(part in line for line in found), found)
        rows = {"a": ("d/m/A.mp3", tones.Override(character="3")),
                "b": ("d/m/B.mp3", tones.Override(character="1"))}
        self.assertEqual(len(check.row_problems(rows, TABLE)), 1)

    def test_the_committed_table_has_no_broken_reference(self) -> None:
        path = tree().path("core", "characters")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(characters.problems(characters.from_json(data), data), [])

    def test_a_slug_is_lowercase_ascii(self) -> None:
        self.assertEqual(characters.slug("Almalexia (final fight)"), "almalexia-final-fight")
        self.assertEqual(characters.slug("Señor Ébano"), "senor-ebano")


class StoreTests(unittest.TestCase):
    """plan/261109-1221/PO3 and plan/261109-1221/PO4 at set time; a refused
    change leaves the table as it was."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.store = store.Store(self.root)
        self.im = self.store.set_group_voice("i/m", {"voice_id": "IM"}, "Imperial, male")
        self.imperial = self.store.characters().groups["i/m"]
        self.store.set_group_voice("Misc/dock", {"voice_id": "OLD", "note": "the officer"},
                                   "Officer")
        self.officer = self.store.characters().groups["Misc/dock"]

    def test_a_character_borrows_a_voice_and_gives_it_back(self) -> None:
        saved = self.store.set_voice_from(self.officer, self.imperial)
        self.assertEqual((saved["voice_from"], saved["note"]), (self.imperial, "the officer"))
        line = tones.resolve("Misc/dock1.mp3", "Misc/dock", self.store.characters(), {})
        self.assertEqual(line.voice["voice_id"], "IM")
        own = self.store.set_voice_from(self.officer, None)
        self.assertNotIn("voice_from", own)
        self.assertEqual(own["voice_id"], "OLD")

    def test_a_reclone_of_the_lender_reaches_its_borrower(self) -> None:
        # plan/261109-1221/PO3: a re-clone of the lender is the borrower's next voice.
        self.store.set_voice_from(self.officer, self.imperial)
        self.store.set_voice(self.imperial, {"voice_id": "IM2"})
        line = tones.resolve("Misc/dock1.mp3", "Misc/dock", self.store.characters(), {})
        self.assertEqual(line.voice["voice_id"], "IM2")

    def test_refusals_leave_the_table_unchanged(self) -> None:
        self.store.set_voice_from(self.officer, self.imperial)
        nobody = self.store.create_character("Nobody")
        before = self.store.characters_path.read_bytes()
        for change in (lambda: self.store.set_voice_from(nobody, self.officer),  # chain
                       lambda: self.store.set_voice_from(self.imperial, self.officer),  # loop
                       lambda: self.store.set_voice_from(self.officer, self.officer),
                       lambda: self.store.set_voice_from(self.imperial, nobody),  # no voice
                       lambda: self.store.set_voice_from(nobody, 99),
                       lambda: self.store.set_default("d/m", 99),
                       lambda: self.store.set_tags(99, ["x"]),
                       lambda: self.store.set_voice(99, {"voice_id": "X"}),
                       lambda: self.store.create_character("  "),
                       lambda: self.store.rename(99, "X"),
                       lambda: self.store.rename(self.officer, "  "),
                       lambda: self.store.keep_voice(self.imperial),  # borrows nothing
                       lambda: self.store.keep_voice(99)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                change()
        self.assertEqual(self.store.characters_path.read_bytes(), before)

    def test_saving_a_voice_makes_it_the_characters_own(self) -> None:
        self.store.set_voice_from(self.officer, self.imperial)
        saved = self.store.set_voice(self.officer, {"voice_id": "NEW"})
        self.assertNotIn("voice_from", saved)
        self.assertEqual(saved["name"], "Officer")

    def test_a_rename_keeps_the_id(self) -> None:
        # plan/261109-1221/I6.
        self.assertEqual(self.store.rename(self.officer, "  Harbor   officer "), "Harbor officer")
        table = self.store.characters()
        self.assertEqual((table.name(self.officer), table.groups["Misc/dock"]),
                         ("Harbor officer", self.officer))

    def test_a_kept_borrower_keeps_the_old_voice_through_a_reclone(self) -> None:
        # plan/261109-1221/PO9: the kept borrower stays on the old voice,
        # the other follows the re-clone.
        guard = self.store.create_character("Guard")
        self.store.set_voice_from(self.officer, self.imperial)
        self.store.set_voice_from(guard, self.imperial)
        self.store.keep_voice(self.officer)
        self.store.set_voice(self.imperial, {"voice_id": "IM2"})
        table = self.store.characters()
        self.assertEqual(characters.borrowers(table, self.imperial), [guard])
        self.assertEqual(characters.voice(table, self.officer, "neutral")["voice_id"], "IM")
        self.assertEqual(characters.voice(table, guard, "neutral")["voice_id"], "IM2")

    def test_keeping_a_voice_from_a_lender_with_none_is_refused(self) -> None:
        # plan/261109-1221/PO9; only a hand edit leaves a lender voiceless.
        guard = self.store.create_character("Guard")
        self.store.set_voice_from(guard, self.imperial)
        data = json.loads(self.store.characters_path.read_text(encoding="utf-8"))
        del data["characters"][str(self.imperial)]["voice_id"]
        self.store.characters_path.write_text(json.dumps(data), encoding="utf-8")
        before = self.store.characters_path.read_bytes()
        with self.assertRaisesRegex(ValueError, "has no voice"):
            self.store.keep_voice(guard)
        self.assertEqual(self.store.characters_path.read_bytes(), before)

    def test_a_new_id_follows_the_highest(self) -> None:
        # plan/261109-1221/D2: ids are never reused.
        self.assertEqual(self.store.create_character("Next"), self.officer + 1)

    def test_a_mod_layer_may_not_write(self) -> None:
        # plan/261109-1221/PO4, plan/261109-1221/D11.
        mod = store.Store(self.root / "mod", self.root / "mod.json",
                          inherited_characters=[self.store.characters_path])
        self.assertEqual(mod.characters().groups["i/m"], self.imperial)
        with self.assertRaisesRegex(ValueError, "characters are core's"):
            mod.set_tags(self.imperial, ["x"])
        self.assertFalse((self.root / "mod.json").exists())


class MigrationTests(unittest.TestCase):
    """plan/261109-1221/PO1: the move from the group table changes no take."""

    OLD: dict[str, dict[str, Any]] = {
        # a bank lender with nondefault settings, a tone of its own and an effect
        "o/m": {"voice_id": "OM", "voice_name": "Orc, male (auto, neutral)",
                "model_id": "eleven_v4", "settings": {"stability": 0.3},
                "tones": {"aggressive": {"voice_id": "OM-ANGRY", "settings": {"style": 0.4}}},
                "effect": {"gain": 0.8}},
        # a copied ID with its own effect: it borrows only when every tone agrees
        "Misc/dagoth": {"voice_id": "OM", "voice_name": "Dagoth Ur (Orc male)",
                        "model_id": "eleven_v3", "effect": {"gain": 1.5},
                        "tones": {"aggressive": {"voice_id": "OM-ANGRY"}}},
        "Misc/copy": {"voice_id": "OM", "voice_name": "Copy", "model_id": "eleven_v4"},
        "i/m": {"voice_id": "IM", "voice_name": "Imperial", "model_id": "eleven_v4"},
        # two Misc entries with one voice: the one with no effect lends
        "Misc/end": {"voice_id": "AL", "voice_name": "Almalexia", "effect": {"gain": 2.0}},
        "Misc/greet": {"voice_id": "AL", "voice_name": "Almalexia"},
        # entries that differ in their notes alone share a character
        "Misc/birth": {"voice_id": "SO", "voice_name": "Socucius", "note": "birth"},
        "Misc/class": {"voice_id": "SO", "voice_name": "Socucius", "note": "class"},
        # a voice_from group takes its lender's whole voice, effect included
        "Misc/raven": {"voice_from": "o/m"},
    }
    ROWS = [("i/m/Hlo_IM001.mp3", "i/m", "Misc/dagoth"),  # a line override
            ("v/CrAtk_vOM001.mp3", "o/m", ""),  # a vampire line speaks as its coded bank
            ("Video/mw_end/1.mp3", "", "Misc/raven")]  # a video row

    def test_every_group_and_row_speaks_as_before(self) -> None:
        table = migrate_characters.migrate(self.OLD)
        self.assertEqual(migrate_characters.compare(self.OLD, table, self.ROWS), [])
        self.assertEqual(characters.problems(table), [])

    def test_the_characters_borrow_merge_and_name_as_the_plan_says(self) -> None:
        table = migrate_characters.migrate(self.OLD)
        by_group = {key: table.characters[cid] for key, cid in table.groups.items()}
        self.assertEqual(by_group["o/m"]["name"], "Orc, male")
        self.assertEqual(by_group["Misc/dagoth"]["name"], "Dagoth Ur")
        self.assertEqual(by_group["Misc/dagoth"]["voice_from"], table.groups["o/m"])
        # o/m's aggressive tone has its own voice, which the copy never had,
        # so borrowing would change it: it keeps its ID.
        self.assertNotIn("voice_from", by_group["Misc/copy"])
        self.assertEqual(by_group["Misc/end"]["voice_from"], table.groups["Misc/greet"])
        self.assertEqual(table.groups["Misc/birth"], table.groups["Misc/class"])
        self.assertEqual(table.groups["Misc/raven"], table.groups["o/m"])
        # A change of what a take is made from is found.
        broken = migrate_characters.migrate(self.OLD)
        broken.characters[broken.groups["Misc/dagoth"]]["effect"] = {}
        self.assertTrue(migrate_characters.compare(self.OLD, broken, self.ROWS))


if __name__ == "__main__":
    unittest.main()
