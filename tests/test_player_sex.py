"""The player-sex pair gate: a split passes, and each planted defect fails it."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tools.checks import player_sex
from tools.tree import align

Record = dict[str, Any]
PLUGIN = "Morrowind (es)"


def info(iid: str, text: str, prev: str = "", nxt: str = "", kind: str = "Greeting",
         **over: Any) -> Record:
    rec: Record = {"type": "DialogueInfo", "flags": "", "id": iid, "prev_id": prev, "next_id": nxt,
                   "data": {"dialogue_type": kind, "disposition": 0, "speaker_rank": -1,
                            "speaker_sex": "Any", "player_rank": -1},
                   "speaker_id": "ra'virr", "speaker_race": "", "speaker_class": "",
                   "speaker_faction": "", "speaker_cell": "", "player_faction": "",
                   "sound_path": "", "text": text,
                   "filters": [{"index": 0, "filter_type": "Function", "function": "PcLevel",
                                "comparison": "Less", "id": "", "value": {"type": "Integer", "data": 5}}],
                   "script_text": 'Choice "Sí, soy digno." 1'}
    rec.update(over)
    return rec


class PairGateTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.dir = Path(temporary.name) / PLUGIN
        (self.dir / "31_Dialogue").mkdir(parents=True)
        self.file = self.dir / "31_Dialogue" / "0001_Greeting_1.json"
        self.write([{"type": "Dialogue", "flags": "", "id": "Greeting 1", "dialogue_type": "Greeting"},
                    info("10", "Bienvenido, forastero.", nxt="20"),
                    info("20", "Hola.", prev="10")])
        self.table = player_sex.Table(str(Path(temporary.name) / "pairs.tsv"), list(player_sex.HEAD), [])
        rows = [[PLUGIN, "10", "", "Bienvenida, @forastera#.", "DECISIONS 388"]]
        index = self.index()
        changed = player_sex.split(self.table, index, rows)
        for path in changed:
            player_sex.write_json(path, index.files[path])

    def write(self, records: list[Record]) -> None:
        self.file.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")

    def records(self) -> list[Record]:
        return json.loads(self.file.read_text(encoding="utf-8"))

    def index(self) -> player_sex.Index:
        return player_sex.index_dirs([self.dir])

    def problems(self) -> list[tuple[str, str]]:
        return [(p.kind, p.detail) for p in player_sex.check(self.table, self.index())]

    def edit(self, iid: str, **over: Any) -> None:
        records = self.records()
        for rec in records:
            if rec.get("id") == iid:
                rec.update(over)
        self.write(records)

    def kinds(self) -> list[str]:
        return [kind for kind, _ in self.problems()]

    def test_split_makes_the_p2_shape_and_passes(self) -> None:
        records = self.records()
        male, twin, after = records[1:]
        self.assertEqual([r["id"] for r in records[1:]], ["10", "10F", "20"])
        self.assertEqual((align.pc_sex(male), align.pc_sex(twin)), (0, 1))
        self.assertEqual((male["next_id"], twin["prev_id"], twin["next_id"], after["prev_id"]),
                         ("10F", "10", "20", "10F"))
        self.assertEqual(twin["text"], "Bienvenida, @forastera#.")
        self.assertEqual(self.problems(), [])

    def test_a_male_edit_the_twin_did_not_follow_fails(self) -> None:
        self.edit("10", text="Bienvenido, forastero. Pasa.")
        self.assertEqual(self.problems(),
                         [("changed", "the male line changed alone; make the twin follow, then sync")])

    def test_a_female_edit_alone_fails_and_names_the_female(self) -> None:
        self.edit("10F", text="Bienvenida, @forastera#. Pasa.")
        self.assertIn("female twin changed alone", self.problems()[0][1])

    def test_sync_accepts_a_reviewed_change(self) -> None:
        self.edit("10", text="Bienvenido, forastero. Pasa.")
        self.edit("10F", text="Bienvenida, @forastera#. Pasa.")
        self.assertEqual(self.kinds(), ["changed"])
        self.assertEqual(player_sex.sync(self.table, self.index(), set()), [])
        self.assertEqual(self.problems(), [])

    def test_sync_refuses_a_broken_pair(self) -> None:
        self.edit("10F", speaker_id="fargoth")
        refused = player_sex.sync(self.table, self.index(), set())
        self.assertEqual([p.kind for p in refused], ["fields"])

    def test_a_male_filter_change_fails(self) -> None:
        records = self.records()
        records[1]["filters"][0]["value"]["data"] = 9
        self.write(records)
        self.assertIn("filters", self.kinds())
        self.assertIn("changed", self.kinds())

    def test_wrong_pc_sex_values_fail(self) -> None:
        records = self.records()
        records[2]["filters"][-1]["value"]["data"] = 0
        self.write(records)
        self.assertIn("filters", self.kinds())

    def test_a_seventh_filter_slot_fails(self) -> None:
        records = self.records()
        for rec in records[1:3]:
            extra = [dict(rec["filters"][0], index=n) for n in range(6)]
            rec["filters"] = extra + [dict(rec["filters"][-1], index=6)]
        self.write(records)
        self.assertIn("filters", self.kinds())

    def test_a_different_result_script_fails(self) -> None:
        self.edit("10F", script_text='Choice "Sí, soy digna." 1\r\nGoodbye')
        self.assertIn("fields", self.kinds())

    def test_a_choice_label_may_differ(self) -> None:
        self.edit("10F", script_text='Choice "Sí, soy digna." 1')
        self.assertEqual(self.kinds(), ["changed"])

    def test_a_broken_chain_fails(self) -> None:
        self.edit("20", prev_id="10")
        self.assertEqual(self.kinds(), ["order"])

    def test_a_missing_twin_fails(self) -> None:
        records = self.records()
        del records[2]
        records[1]["next_id"] = "20"
        records[2]["prev_id"] = "10"
        self.write(records)
        self.assertEqual(self.kinds(), ["twin"])

    def test_an_orphaned_twin_fails(self) -> None:
        self.table.rows.clear()
        self.assertEqual(self.kinds(), ["unlisted"])

    def test_a_row_without_its_line_fails(self) -> None:
        self.table.rows.append(player_sex.PairRow(PLUGIN, "99", "", "x", "y", "n"))
        self.assertEqual(self.kinds(), ["missing"])

    def test_a_journal_line_cannot_be_split(self) -> None:
        records = self.records()
        records[0]["dialogue_type"] = "Journal"
        self.write(records)
        self.assertIn("kind", self.kinds())

    def test_the_table_round_trips(self) -> None:
        player_sex.write_table(self.table)
        again = player_sex.read_table(self.table.path)
        self.assertEqual([r.fields() for r in again.rows], [r.fields() for r in self.table.rows])
        self.assertEqual(again.rows[0].dialogue, "")

    def test_split_refuses_a_line_already_split(self) -> None:
        with self.assertRaises(ValueError):
            player_sex.split(self.table, self.index(), [[PLUGIN, "10", "", "x"]])


class UnsplitTests(unittest.TestCase):
    """`unsplit` is the inverse of `split`: the male line comes back byte for byte."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.dir = self.root / PLUGIN
        (self.dir / "31_Dialogue").mkdir(parents=True)
        self.file = self.dir / "31_Dialogue" / "0001_Greeting_1.json"
        self.original: list[Record] = [
            {"type": "Dialogue", "flags": "", "id": "Greeting 1", "dialogue_type": "Greeting"},
            info("10", "Bienvenido, forastero.", nxt="20"),
            info("20", "Hola, amigo.", prev="10", nxt="30", filters=[]),
            info("30", "Adiós.", prev="20")]
        self.file.write_text(json.dumps(self.original, ensure_ascii=False), encoding="utf-8")
        self.table = player_sex.Table(str(self.root / "pairs.tsv"), list(player_sex.HEAD), [])
        index = self.index()
        self.save(index, player_sex.split(self.table, index, [
            [PLUGIN, "10", "", "Bienvenida, @forastera#."], [PLUGIN, "20", "", "Hola, amiga."]]))

    def index(self) -> player_sex.Index:
        return player_sex.index_dirs([self.dir])

    @staticmethod
    def save(index: player_sex.Index, paths: list[str]) -> None:
        for path in paths:
            player_sex.write_json(path, index.files[path])

    def records(self) -> list[Record]:
        return json.loads(self.file.read_text(encoding="utf-8"))

    def undo(self, *ids: str) -> list[player_sex.Undone]:
        index = self.index()
        paths, undone = player_sex.unsplit(self.table, index, list(ids))
        self.save(index, paths)
        return undone

    def test_undoing_every_pair_restores_the_file_byte_for_byte(self) -> None:
        undone = self.undo("10", "20F")
        self.assertEqual(json.dumps(self.records()), json.dumps(self.original))
        self.assertEqual(self.table.rows, [])
        self.assertEqual([u.forms for u in undone], [["forastera"], []])

    def test_undoing_one_pair_leaves_its_neighbour_split_and_valid(self) -> None:
        self.undo("20")
        records = self.records()
        self.assertEqual([r["id"] for r in records[1:]], ["10", "10F", "20", "30"])
        self.assertEqual(json.dumps(records[3]),
                         json.dumps(dict(self.original[2], prev_id="10F")))
        self.assertEqual([r.male_id for r in self.table.rows], ["10"])
        self.assertEqual(player_sex.check(self.table, self.index()), [])
        self.undo("10")
        self.assertEqual(json.dumps(self.records()), json.dumps(self.original))

    def test_an_unknown_id_refuses_the_whole_list(self) -> None:
        index = self.index()
        with self.assertRaises(ValueError):
            player_sex.unsplit(self.table, index, ["10", "99"])
        self.assertEqual(len(self.table.rows), 2)
        self.assertEqual(index.files[str(self.file)], self.records())

    def test_a_broken_pair_is_refused(self) -> None:
        records = self.records()
        records[3]["prev_id"] = "10"   # 20 no longer points at the twin 10F
        self.file.write_text(json.dumps(records), encoding="utf-8")
        with self.assertRaises(ValueError):
            player_sex.unsplit(self.table, self.index(), ["10"])

    def test_sync_reports_an_id_no_row_names(self) -> None:
        refused = player_sex.sync(self.table, self.index(), {"10", "99"})
        self.assertEqual([(p.kind, p.where) for p in refused], [("missing", "99")])

    def test_an_ids_file_skips_comments_and_blanks(self) -> None:
        path = self.root / "ids.txt"
        path.write_text("10\n\n# undone by hand\n20F  # a twin id\n", encoding="utf-8")
        self.assertEqual(player_sex.read_ids(str(path)), ["10", "20F"])


class DraftTests(unittest.TestCase):
    SWAPS = [("bienvenido", "bienvenida"), ("forastero", "@forastera#"),
             ("señor", "señora"), ("mi amigo", "@mi amiga#"), ("amigo", "amiga")]

    def swaps(self) -> list[player_sex.Swap]:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False, encoding="utf-8") as f:
            f.write("# masculine\tfeminine\tnote\n"
                    + "".join(f"{m}\t{w}\tn\n" for m, w in self.SWAPS))
        self.addCleanup(Path(f.name).unlink)
        return player_sex.read_words([Path(f.name)])

    def test_a_draft_swaps_whole_words_and_keeps_the_capital(self) -> None:
        text, used = player_sex.draft("Bienvenido, forastero. Forastero, mi amigo, señores no.",
                                      self.swaps(), linked=True)
        self.assertEqual(text, "Bienvenida, @forastera#. @Forastera#, @mi amiga#, señores no.")
        self.assertIn("mi amigo>@mi amiga#", used)
        self.assertNotIn("amigo>amiga", used)

    def test_a_voice_draft_carries_no_marks(self) -> None:
        text, _ = player_sex.draft("¡Forastero!", self.swaps(), linked=False)
        self.assertEqual(text, "¡Forastera!")


if __name__ == "__main__":
    unittest.main()
