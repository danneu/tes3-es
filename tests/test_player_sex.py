"""The player-sex pair gate: a split passes, and each planted defect fails it."""
import contextlib
import copy
import io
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
        self.table.rows.append(player_sex.PairRow(PLUGIN, "99", "", "x", "y", "accepted", "n"))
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

    def test_split_makes_a_draft_and_sync_accepts_it(self) -> None:
        self.assertEqual(self.table.rows[0].state, "draft")
        self.assertEqual(player_sex.sync(self.table, self.index(), set()), [])
        self.assertEqual(self.table.rows[0].state, "accepted")

    def test_an_identical_draft_passes_until_its_sync(self) -> None:
        # Intent: a run commits draft twins that still say what the male line
        # says (ps-p3 had 256); the gate holds them only once accepted.
        self.edit("10F", text="Bienvenido, forastero.")
        player_sex.sync(self.table, self.index(), set())  # refused: stays a draft
        self.assertEqual(self.table.rows[0].state, "draft")
        refused = player_sex.sync(self.table, self.index(), {"10"})
        self.assertEqual([p.kind for p in refused], ["identical"])
        self.assertEqual(self.kinds(), ["changed"])

    def test_an_accepted_identical_twin_fails_unless_the_note_says_why(self) -> None:
        self.edit("10F", text="Bienvenido, forastero.")
        row = self.table.rows[0]
        row.state = "accepted"
        self.assertIn("identical", self.kinds())
        row.note = "identical: the line names no one"
        self.assertNotIn("identical", self.kinds())
        self.assertEqual(player_sex.sync(self.table, self.index(), set()), [])
        self.assertEqual(self.problems(), [])

    def test_a_choice_label_alone_makes_the_halves_differ(self) -> None:
        self.edit("10F", text="Bienvenido, forastero.", script_text='Choice "Sí, soy digna." 1')
        self.assertEqual(player_sex.sync(self.table, self.index(), set()), [])

    def test_an_identical_note_on_halves_that_differ_is_stale(self) -> None:
        row = self.table.rows[0]
        row.note = "identical: once"
        refused = player_sex.sync(self.table, self.index(), set())
        self.assertEqual([p.kind for p in refused], ["identical"])
        row.state = "accepted"
        self.assertIn("identical", self.kinds())

    def test_a_dry_run_sync_writes_nothing(self) -> None:
        # Regression (ps-p3 prep): `sync --dry-run` wrote the table anyway.
        player_sex.write_table(self.table)
        before = Path(self.table.path).read_bytes()
        table = player_sex.read_table(self.table.path)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(player_sex.run_sync(table, self.index(), [], dry_run=True), 0)
            self.assertEqual(Path(self.table.path).read_bytes(), before)
            self.assertEqual(player_sex.run_sync(table, self.index(), [], dry_run=False), 0)
        self.assertIn("\taccepted\t", Path(self.table.path).read_text(encoding="utf-8"))

    def test_split_refuses_a_line_already_split(self) -> None:
        with self.assertRaises(ValueError):
            player_sex.split(self.table, self.index(), [[PLUGIN, "10", "", "x"]])

    def test_split_refuses_a_protected_line_unless_the_owner_allowed_its_id(self) -> None:
        rows = [[PLUGIN, "20", "", "Hola, amiga."]]
        protected = {"dialogueinfo:20"}
        with self.assertRaisesRegex(ValueError, "--allow-protected 20"):
            player_sex.split(self.table, self.index(), rows, protected)
        with self.assertRaisesRegex(ValueError, "no row splits a protected line"):
            player_sex.split(self.table, self.index(), rows, protected, ["20", "30"])
        with self.assertRaisesRegex(ValueError, "no row splits a protected line"):
            player_sex.split(self.table, self.index(), rows, set(), ["20"])
        self.assertEqual(len(self.table.rows), 1)  # a refusal adds no row
        index = self.index()
        self.assertEqual(player_sex.split(self.table, index, rows, protected, ["20"]),
                         [str(self.file)])
        self.assertEqual([r["id"] for r in index.files[str(self.file)][1:]],
                         ["10", "10F", "20", "20F"])

    def test_split_takes_the_twins_choice_labels_from_the_script_column(self) -> None:
        # Regression (STATUS A364): Beauchamp's "No soy una mensajera" went in
        # by a batch-apply, since split took text only.
        rows = [[PLUGIN, "20", "", "Hola.", "", "Hola.", "", 'Choice "Sí, soy digna." 1']]
        index = self.index()
        player_sex.split(self.table, index, rows)
        twin = index.files[str(self.file)][4]
        self.assertEqual((twin["id"], twin["script_text"]), ("20F", 'Choice "Sí, soy digna." 1'))
        self.assertEqual(index.files[str(self.file)][3]["script_text"], 'Choice "Sí, soy digno." 1')

    def test_an_empty_script_column_copies_the_male_script(self) -> None:
        index = self.index()
        player_sex.split(self.table, index, [[PLUGIN, "20", "", "Hola, amiga.", "", "", "", ""]])
        self.assertEqual(index.files[str(self.file)][4]["script_text"], 'Choice "Sí, soy digno." 1')

    def test_a_script_that_differs_beyond_its_literals_is_refused(self) -> None:
        rows = [[PLUGIN, "20", "", "Hola.", "", "", "", 'Choice "Sí, soy digna." 2']]
        with self.assertRaisesRegex(ValueError, "beyond its shown literals"):
            player_sex.split(self.table, self.index(), rows)
        self.assertEqual(len(self.table.rows), 1)

    def test_split_refuses_a_twin_that_agrees_with_the_race(self) -> None:
        # Regression (STATUS A363): the draft's "¡Asqueroso %PCRace!" was split,
        # failed the gate's race rule, and was undone and split again.
        rows = [[PLUGIN, "20", "", "Hola, amiga.", ""],
                [PLUGIN, "10F", "", "¡Asqueroso %PCRace!", ""]]
        with self.assertRaisesRegex(ValueError, r'"Asqueroso %PCRace".*398\(1\).*race:'):
            player_sex.split(self.table, self.index(), rows)
        # Every row is checked first: the good row before it was not split.
        self.assertEqual(len(self.table.rows), 1)
        self.assertEqual([r["id"] for r in self.records()[1:]], ["10", "10F", "20"])

    def test_allow_protected_is_refused_outside_split(self) -> None:
        for command in ("check", "sync", "draft", "unsplit"):
            with self.subTest(command=command), self.assertRaises(SystemExit), \
                    contextlib.redirect_stderr(io.StringIO()):
                player_sex.main([command, "--allow-protected", "20"])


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
        records[2]["prev_id"] = "30"   # the twin 10F no longer follows 10
        self.file.write_text(json.dumps(records), encoding="utf-8")
        with self.assertRaises(ValueError):
            player_sex.unsplit(self.table, self.index(), ["10"])

    def test_sync_reports_an_id_no_row_names(self) -> None:
        refused = player_sex.sync(self.table, self.index(), {"10", "99"})
        self.assertEqual([(p.kind, p.where) for p in refused], [("missing", "99")])

    def test_an_id_two_rows_name_takes_its_topic(self) -> None:
        # Regression (ps-p3 prep): `unsplit` refused 19449303251641231983,
        # an INFO id Bethesda reused in two topics, and gave no way to choose.
        other = self.root / PLUGIN / "31_Dialogue" / "0002_Greeting_2.json"
        other.write_text(json.dumps([
            {"type": "Dialogue", "flags": "", "id": "Greeting 2", "dialogue_type": "Greeting"},
            info("10", "Hola, forastero.")], ensure_ascii=False), encoding="utf-8")
        self.table.rows[0].dialogue = "Greeting 1"
        index = self.index()
        self.save(index, player_sex.split(self.table, index,
                                          [[PLUGIN, "10", "Greeting 2", "Hola, forastera."]]))
        with self.assertRaisesRegex(ValueError, "2 rows name it; name its topic"):
            player_sex.unsplit(self.table, self.index(), ["10"])
        self.assertEqual([r.male_id for r in player_sex.select(self.table, "20@Greeting 1")],
                         ["20"])  # an id in one topic has no dialogue column
        undone = self.undo("10F@greeting 2")
        self.assertEqual([(u.row.male_id, u.topic) for u in undone], [("10", "Greeting 2")])
        self.assertEqual([(r.male_id, r.dialogue) for r in self.table.rows],
                         [("10", "Greeting 1"), ("20", "")])
        self.assertEqual(player_sex.check(self.table, self.index()), [])

    def test_an_ids_file_skips_comments_and_blanks(self) -> None:
        path = self.root / "ids.txt"
        path.write_text("10\n\n# undone by hand\n20F  # a twin id\n", encoding="utf-8")
        self.assertEqual(player_sex.read_ids(str(path)), ["10", "20F"])


class CrossPluginChainTests(unittest.TestCase):
    """The chain is the prev_id links, which may name a line of another plugin.

    Regression (STATUS A341): `split` took the next record of the file for the
    male line's partner and rewrote the prev_id of Greeting 9's
    688666531463814199, which names the Tribunal line 86952829776707818, and
    `unsplit` did not restore it. The engine places an info after its prev_id
    (components/esm3/infoorder.hpp#InfoOrder::insertInfo), so only lines whose
    prev_id is the male line follow it.
    """

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.dirs = [self.root / PLUGIN, self.root / "Tribunal (es)"]
        head = {"type": "Dialogue", "flags": "", "id": "Greeting 9", "dialogue_type": "Greeting"}
        self.original = {
            PLUGIN: [head, info("10", "Hola, forastero.", nxt="30"),
                     info("30", "Hola.", prev="77", nxt="40"),
                     info("40", "Adiós.", prev="30")],
            "Tribunal (es)": [head, info("77", "Mournhold.", nxt="30"),
                              info("55", "Sí.", prev="10")]}
        for name, records in self.original.items():
            (self.root / name / "22_Dialogue").mkdir(parents=True)
            self.file(name).write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        self.table = player_sex.Table(str(self.root / "pairs.tsv"), list(player_sex.HEAD), [])

    def file(self, name: str) -> Path:
        return self.root / name / "22_Dialogue" / "0001_Greeting_9.json"

    def records(self, name: str) -> list[Record]:
        return json.loads(self.file(name).read_text(encoding="utf-8"))

    def run_and_save(self, step: Any, *args: Any) -> Any:
        index = player_sex.index_dirs(self.dirs)
        result = step(self.table, index, *args)
        paths = result[0] if isinstance(result, tuple) else result
        for path in paths:
            player_sex.write_json(path, index.files[path])
        return result

    def test_split_leaves_a_link_to_another_plugin_and_unsplit_restores_the_file(self) -> None:
        self.run_and_save(player_sex.split, [[PLUGIN, "10", "", "Hola, forastera."]])
        records = self.records(PLUGIN)
        self.assertEqual([(r["id"], r["prev_id"], r["next_id"]) for r in records[1:]],
                         [("10", "", "10F"), ("10F", "10", "30"), ("30", "77", "40"),
                          ("40", "30", "")])
        self.assertEqual(player_sex.check(self.table, player_sex.index_dirs(self.dirs)), [])
        self.run_and_save(player_sex.unsplit, ["10"])
        for name, records in self.original.items():
            self.assertEqual(json.dumps(self.records(name)), json.dumps(records), name)

    def lead(self, name: str, iid: str, prev: str) -> None:
        records = self.records(name)
        for rec in records:
            if rec.get("id") == iid:
                rec["prev_id"] = prev
        self.file(name).write_text(json.dumps(records), encoding="utf-8")

    def test_split_moves_every_line_the_male_line_leads_and_no_other(self) -> None:
        self.lead(PLUGIN, "40", "10")     # 40 follows 10 through its prev_id, not by place
        self.lead("Tribunal (es)", "55", "77")
        self.run_and_save(player_sex.split, [[PLUGIN, "10", "", "Hola, forastera."]])
        self.assertEqual({r["id"]: r["prev_id"] for r in self.records(PLUGIN)[1:]},
                         {"10": "", "10F": "10", "30": "77", "40": "10F"})

    def test_a_line_left_between_the_halves_fails_the_gate(self) -> None:
        self.run_and_save(player_sex.split, [[PLUGIN, "10", "", "Hola, forastera."]])
        records = self.records(PLUGIN)
        records[4]["prev_id"] = "10"
        self.file(PLUGIN).write_text(json.dumps(records), encoding="utf-8")
        problems = player_sex.check(self.table, player_sex.index_dirs(self.dirs))
        self.assertEqual([p.kind for p in problems], ["order"])
        self.assertIn("40", problems[0].detail)

    def test_a_later_plugin_that_would_reorder_the_pair_refuses_the_split(self) -> None:
        # The engine loads every Spanish plugin after the masters. A later
        # plugin's override of the male line drops its PcSex slot; and when
        # a later line X keeps prev_id the male line, a line R the split
        # moves after the twin would jump ahead of X, out of the English order.
        cases = {"redefines the male line": ("Tribunal (es)", "55", "10", info("10", "Hola.")),
                 "also follows the male line": (PLUGIN, "40", "10", None),
                 "redefines 40": ("Tribunal (es)", "55", "77", info("40", "Adiós.", prev="10"))}
        for name, (where, iid, prev, extra) in cases.items():
            with self.subTest(name):
                self.setUp()
                self.lead(PLUGIN, "40", "10")
                self.lead(where, iid, prev)
                if extra is not None:
                    records = self.records("Tribunal (es)") + [extra]
                    self.file("Tribunal (es)").write_text(json.dumps(records), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, name):
                    player_sex.split(self.table, player_sex.index_dirs(self.dirs),
                                     [[PLUGIN, "10", "", "Hola, forastera."]])


class PlaceTests(unittest.TestCase):
    """A split moves the lines its male line leads; their pairs and places.

    Regressions of the run ps-p4 (STATUS A358): `split` repointed the prev_id
    of 21 accepted male lines onto a new twin and left their hashes stale;
    and it split 2047130459593218715 in "Trebonius", though our file holds
    145448221388318435, whose prev_id it is, before it. The engine reads a
    plugin's infos in file order (components/esm3/loaddial.cpp#Dialogue::readInfo)
    and puts an info whose prev_id it has not read yet at the end of the
    topic (components/esm3/infoorder.hpp#InfoOrder::insertInfo).
    """

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.dir = Path(temporary.name) / PLUGIN
        (self.dir / "31_Dialogue").mkdir(parents=True)
        self.file = self.dir / "31_Dialogue" / "0001_Greeting_1.json"
        self.head: Record = {"type": "Dialogue", "flags": "", "id": "Greeting 1",
                             "dialogue_type": "Greeting"}
        self.table = player_sex.Table(str(Path(temporary.name) / "pairs.tsv"),
                                      list(player_sex.HEAD), [])

    def write(self, records: list[Record]) -> None:
        self.file.write_text(json.dumps([self.head] + records, ensure_ascii=False),
                             encoding="utf-8")

    def records(self) -> list[Record]:
        return json.loads(self.file.read_text(encoding="utf-8"))

    def step(self, action: Any, *args: Any) -> None:
        index = player_sex.index_dirs([self.dir])
        result = action(self.table, index, *args)
        for path in result[0] if isinstance(result, tuple) else result:
            player_sex.write_json(path, index.files[path])

    def problems(self) -> list[tuple[str, str]]:
        return [(p.kind, p.detail)
                for p in player_sex.check(self.table, player_sex.index_dirs([self.dir]))]

    def accepted_neighbour(self) -> None:
        """10, then 20 split and accepted, with prev_id 10."""
        self.write([info("10", "Hola, forastero.", nxt="20"),
                    info("20", "Bienvenido.", prev="10")])
        self.step(player_sex.split, [[PLUGIN, "20", "", "Bienvenida."]])
        self.assertEqual(player_sex.sync(self.table, player_sex.index_dirs([self.dir]), []), [])

    def test_split_keeps_an_accepted_neighbour_whose_place_alone_moved(self) -> None:
        self.accepted_neighbour()
        self.step(player_sex.split, [[PLUGIN, "10", "", "Hola, forastera."]])
        self.assertEqual({r["id"]: r["prev_id"] for r in self.records()[1:]},
                         {"10": "", "10F": "10", "20": "10F", "20F": "20"})
        self.assertEqual(self.problems(), [])
        self.assertEqual([r.state for r in self.table.rows], ["accepted", "draft"])
        self.step(player_sex.unsplit, ["10"])
        self.assertEqual(self.problems(), [])

    def test_split_leaves_a_neighbour_with_an_unsynced_edit_stale(self) -> None:
        self.accepted_neighbour()
        records = self.records()[1:]
        records[0]["text"] = "Hola, forastero. Pasa."
        records[1]["text"] = "Bienvenido. Pasa."   # 20 edited, its twin not
        self.write(records)
        self.step(player_sex.split, [[PLUGIN, "10", "", "Hola, forastera."]])
        self.assertEqual(self.problems(), [
            ("changed", "the male line changed alone; make the twin follow, then sync")])

    def test_one_split_call_refreshes_a_draft_it_made_earlier(self) -> None:
        self.write([info("10", "Hola, forastero.", nxt="20"),
                    info("20", "Bienvenido.", prev="10")])
        self.step(player_sex.split, [[PLUGIN, "20", "", "Bienvenida."],
                                     [PLUGIN, "10", "", "Hola, forastera."]])
        self.assertEqual(self.problems(), [])

    def test_split_refuses_a_line_the_file_holds_before_its_prev_id(self) -> None:
        # The shape of "Trebonius": 145448221388318435 before 2047130459593218715.
        self.write([info("30", "Me da igual.", prev="10", nxt="10"),
                    info("10", "Eres el nuevo archimago.", nxt="20"),
                    info("20", "¿Tareas?", prev="30")])
        before = self.file.read_bytes()
        with self.assertRaisesRegex(ValueError, "30 names the male line as its prev_id but "
                                                "sits before it in the file"):
            self.step(player_sex.split, [[PLUGIN, "10", "", "Eres la nueva archimaga."]])
        self.assertEqual(self.file.read_bytes(), before)
        self.assertEqual(self.table.rows, [])

    def test_the_gate_flags_a_line_before_the_twin_it_follows(self) -> None:
        self.write([info("10", "Hola, forastero.", nxt="30"),
                    info("30", "Me da igual.", prev="10")])
        self.step(player_sex.split, [[PLUGIN, "10", "", "Hola, forastera."]])
        self.assertEqual(self.problems(), [])
        head, male, twin, follower = self.records()
        self.file.write_text(json.dumps([head, follower, male, twin]), encoding="utf-8")
        self.assertEqual(self.problems(), [
            ("order", "30 names the twin as its prev_id but sits before it in the file, "
                      "so the engine moves it to the end of the topic")])


class RaceAgreementTests(unittest.TestCase):
    """DECISIONS 398(1): nothing agrees across %PCRace in a female twin."""

    def test_an_article_or_adjective_on_the_race_is_found(self) -> None:
        self.assertEqual(player_sex.race_agreement("eres una %PCRace de recursos"),
                         ["una %PCRace"])
        self.assertEqual(player_sex.race_agreement("Pareces un %PCRace listo."),
                         ["un %PCRace", "%PCRace listo"])
        self.assertEqual(player_sex.race_agreement("¡Maldita %PCRace!"), ["Maldita %PCRace"])

    def test_the_race_as_a_form_of_address_is_fine(self) -> None:
        for text in ("Es obvio que tienes recursos, %PCRace.", "me crees tonta, %PCRace",
                     "para %PCRace como tú", "%PCRace, lista ya", "la gente %PCRace que viene"):
            self.assertEqual(player_sex.race_agreement(text), [], text)

    def test_the_gate_reports_it_on_the_twin_only(self) -> None:
        gate = PairGateTests("test_split_makes_the_p2_shape_and_passes")
        gate.setUp()
        self.addCleanup(gate.doCleanups)
        gate.edit("10", text="Pareces un %PCRace listo.")
        gate.edit("10F", text="Pareces una %PCRace lista.")
        self.assertEqual(sorted({kind for kind in gate.kinds()}), ["changed", "race"])
        gate.edit("10F", text="Pareces capaz, %PCRace.")
        self.assertNotIn("race", gate.kinds())


class ArticleAgreementTests(unittest.TestCase):
    """A twin that made a noun feminine but kept its masculine determiner
    (STATUS A384: "a un asesina tan vil")."""

    def test_a_masculine_determiner_before_a_feminine_word_is_found(self) -> None:
        cases = {("a un asesino tan vil", "a un asesina tan vil"): ["un asesina"],
                 ("Eres el campeón.", "Eres el campeona."): ["el campeona"],
                 ("Hola, @mi amigo#.", "Hola, @mi amiga#."): [],
                 ("Saludos a nuestro señor.", "Saludos a nuestro señora."): ["nuestro señora"],
                 ("Eres un @forastero#.", "Eres un @forastera#."): ["un forastera"],
                 ("Los jefes y yo.", "Los jefas y yo."): ["Los jefas"]}
        for (male, twin), want in cases.items():
            with self.subTest(twin=twin):
                self.assertEqual(player_sex.article_agreement(male, twin), want)

    def test_an_agreeing_or_unrelated_word_passes(self) -> None:
        for male, twin in (
                ("a un asesino tan vil", "a una asesina tan vil"),
                # A stressed a- noun keeps "el": "el ama", the feminine of "el amo".
                ("Saluda al amo.", "Saluda al ama."),
                # Punctuation between: no article.
                ("un día de estos, amigo.", "un día de estos, amiga."),
                ("Es nuestro, forastero.", "Es nuestro, @forastera#."),
                # The determiner changed with the noun, or the noun did not change.
                ("Es el mismo libro.", "Es el mismo libro."),
                ("estés del todo curado", "estés del todo curada")):
            with self.subTest(twin=twin):
                self.assertEqual(player_sex.article_agreement(male, twin), [])

    def test_the_gate_reports_it(self) -> None:
        gate = PairGateTests("test_split_makes_the_p2_shape_and_passes")
        gate.setUp()
        self.addCleanup(gate.doCleanups)
        gate.edit("10", text="Bienvenido, un forastero.")
        gate.edit("10F", text="Bienvenida, un @forastera#.")
        self.assertIn("article", gate.kinds())
        gate.edit("10F", text="Bienvenida, una @forastera#.")
        self.assertNotIn("article", gate.kinds())


class DraftTests(unittest.TestCase):
    SWAPS =[("bienvenido", "bienvenida"), ("forastero", "@forastera#"),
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

    def test_a_draft_names_the_scan_hits_it_left(self) -> None:
        # Intent: the twins of 223464930179589062 kept "hijo mío" because the
        # table had no row; the writer and the table owner must see that.
        index = PairGateTests("test_split_makes_the_p2_shape_and_passes")
        index.setUp()
        self.addCleanup(index.doCleanups)
        index.edit("20", text="No estás bien, hijo mío.")
        rows = player_sex.draft_rows([[PLUGIN, "20", ""]], index.index(), self.swaps())
        self.assertIn("left:voc:hijo mío", rows[0][6])

    def test_the_layer_table_drafts_the_vocative_hijo_mio(self) -> None:
        from tools.layout import tree
        swaps = player_sex.read_words([tree().place("core", "player-sex-words")])
        text, _ = player_sex.draft("No estás bien, hijo mío. Tu hijo no.", swaps, linked=True)
        self.assertEqual(text, "No estás bien, hija mía. Tu hijo no.")

    def test_a_determiner_agrees_with_the_swapped_noun(self) -> None:
        # Regression (STATUS A363): "como a un hermana" (1122911765647629599).
        swaps = self.swaps() + player_sex.read_words([self.table_of([("hermano", "hermana")])])
        text, _ = player_sex.draft("Te recibiré como a un hermano. Un amigo, el amigo, "
                                   "del forastero, al señor.", swaps, linked=False)
        self.assertEqual(text, "Te recibiré como a una hermana. Una amiga, la amiga, "
                               "de la forastera, a la señora.")
        # Through an adjective that agrees, or an invariable "gran".
        text, _ = player_sex.draft("Eres un buen amigo, un gran amigo y el buen hermano "
                                   "del gran forastero.", swaps, linked=False)
        self.assertEqual(text, "Eres una buena amiga, una gran amiga y la buena hermana "
                               "de la gran forastera.")

    def test_words_that_are_not_the_player_stay(self) -> None:
        # Regression (STATUS A358, A363): the reverted swaps of ps-p4 and ps-p5.
        swaps = self.swaps() + player_sex.read_words(
            [self.table_of([("cansado", "cansada"), ("hermano", "hermana")])])
        for text in ("Con un señor daedra de aliado, ¿cómo podrías perder?",
                     "Te veo, %PCName, y mi señor te ve.",
                     "Lo haría yo mismo, pero estoy demasiado cansado para eso.",
                     "Es mi buen amigo Caius.",
                     "Saluda a tu hermano y a su amigo."):
            self.assertEqual(player_sex.draft(text, swaps, linked=False)[0], text, text)
        self.assertEqual(player_sex.draft("Sí, señor. Gracias, señor %PCName. Pareces cansado.",
                                          swaps, linked=False)[0],
                         "Sí, señora. Gracias, señora %PCName. Pareces cansada.")

    def test_a_draft_flags_an_agreement_with_the_race(self) -> None:
        index = PairGateTests("test_split_makes_the_p2_shape_and_passes")
        index.setUp()
        self.addCleanup(index.doCleanups)
        index.edit("20", text="¡Asqueroso %PCRace! ¡Esa nota es de Ahnia!")
        rows = player_sex.draft_rows([[PLUGIN, "20", ""]], index.index(), self.swaps())
        self.assertIn("race:Asqueroso %PCRace", rows[0][6])
        self.assertEqual(len(rows[0]), len(player_sex.SPLIT_COLUMNS))

    def table_of(self, pairs: list[tuple[str, str]]) -> Path:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False, encoding="utf-8") as f:
            f.write("# masculine\tfeminine\tnote\n" + "".join(f"{m}\t{w}\tn\n" for m, w in pairs))
        self.addCleanup(Path(f.name).unlink)
        return Path(f.name)

    def test_a_voice_draft_carries_no_marks(self) -> None:
        text, _ = player_sex.draft("¡Forastero!", self.swaps(), linked=False)
        self.assertEqual(text, "¡Forastera!")

    def test_an_adjective_after_a_swapped_noun_agrees(self) -> None:
        # Regression (STATUS A366): Peakstar's 1561421557898423058 drafted
        # "la Encarnada profetizado".
        swaps = self.swaps() + player_sex.read_words(
            [self.table_of([("el Encarnado", "la Encarnada"), ("hermano", "hermana")])])
        text, _ = player_sex.draft("ERES Nerevar Renacido, el Encarnado profetizado. "
                                   "Amigo mío, hermano querido, forasteros perdidos.",
                                   swaps, linked=False)
        self.assertEqual(text, "ERES Nerevar Renacido, la Encarnada profetizada. "
                               "Amiga mía, hermana querida, forasteros perdidos.")
        # A STOP word, a fixed noun, a gerund, a name or punctuation stays.
        for male, female in (("Un forastero como tú.", "Una forastera como tú."),
                             ("Amigo, todo va bien.", "Amiga, todo va bien."),
                             ("Hola, amigo Caius.", "Hola, amigo Caius."),
                             ("Eres un amigo cuando quieres.", "Eres una amiga cuando quieres."),
                             ("Mi amigo llorando.", "Mi amiga llorando."),
                             ("Un amigo peligro.", "Una amiga peligro.")):
            self.assertEqual(player_sex.draft(male, swaps, linked=False)[0], female, male)

    def test_the_layer_table_drafts_the_words_of_run_ps_p6(self) -> None:
        # Regression (STATUS A367): the writers made these by hand.
        from tools.layout import tree
        swaps = player_sex.read_words([tree().place("core", "player-sex-words")])
        for male, female in (
                ("Saludos, ciudadano. ¡Ladrón! Hola, viajero.",
                 "Saludos, ciudadana. ¡Ladrona! Hola, viajera."),
                ("Estás casi muerto, malherido, enfermo e impuro. ¿Sigues vivo?",
                 "Estás casi muerta, malherida, enferma e impura. ¿Sigues viva?"),
                ("Bendice y sé bendecido. Sé que Hrothmund te ha bendecido.",
                 "Bendice y sé bendecida. Sé que Hrothmund te ha bendecido."),
                ("Eres un candidato digno.", "Eres una candidata digna."),
                ("Pareces ridículo. ¡Es ridículo, te lo digo!",
                 "Pareces ridícula. ¡Es ridículo, te lo digo!"),
                ("Todo ser vivo es sagrado.", "Todo ser vivo es sagrado."),
                ("Estás listo para partir. Estás infectado.",
                 "Estás @lista para partir#. Estás @infectada#.")):
            self.assertEqual(player_sex.draft(male, swaps, linked=True)[0], female, male)

    def test_the_layer_table_drafts_race_and_status_addresses_only(self) -> None:
        # STATUS A373: a race or status noun genders the player only as an
        # address; before another word it is someone else ("un orco me atacó").
        from tools.layout import tree
        swaps = player_sex.read_words([tree().place("core", "player-sex-words")])
        for male, female in (
                ("¿Qué pasa, orco?", "¿Qué pasa, orca?"),
                ("¡Sangra, guardia rojo!", "¡Sangra, guardia roja!"),
                ("Saludos, ciudadano %PCName.", "Saludos, ciudadana %PCName."),
                ("¿Amo? Vete, vampiro.", "¿Ama? Vete, vampira."),
                ("Un orco me atacó, bretón.", "Un orco me atacó, bretona."),
                ("Mi amo te espera, peregrino.", "Mi amo te espera, peregrina.")):
            self.assertEqual(player_sex.draft(male, swaps, linked=False)[0], female, male)

    def test_the_speakers_state_and_no_after_an_address_are_not_flagged(self) -> None:
        # Regression (STATUS A373): "unchanged:ocupado", "unchanged:no".
        for male, female, rule in (
                ("Ahora no, orco, estoy ocupado.", "Ahora no, orca, estoy ocupado.", "orco>orca"),
                ("Hablaré contigo, vampiro, pero no te serviré.",
                 "Hablaré contigo, vampira, pero no te serviré.", "vampiro>vampira")):
            self.assertEqual(player_sex.unchanged_words(male, female, [rule], []), [], male)

    def test_a_draft_names_a_flagged_word_it_let_through(self) -> None:
        swaps = self.swaps()
        # A word in apposition to a swapped address, which no scan rule takes.
        self.assertEqual(player_sex.unchanged_words(
            "Bienvenido, argoniano, habla.", "Bienvenida, argoniano, habla.",
            ["bienvenido>bienvenida"], []), ["unchanged:argoniano"])
        self.assertEqual(player_sex.unchanged_words(
            "Bienvenido, guardia rojo.", "Bienvenida, guardia rojo.",
            ["bienvenido>bienvenida"], []), ["unchanged:rojo"])
        # Not a word a left: hit names already, nor a STOP word or "favor".
        proposal, used = player_sex.draft("Se te ve indispuesto, amigo.", swaps, linked=False)
        left = player_sex.left_hits(proposal)
        self.assertEqual(left, ["left:cop2:Se te ve indispuesto"])
        self.assertEqual(player_sex.unchanged_words("Se te ve indispuesto, amigo.", proposal,
                                                    used, left), [])
        self.assertEqual(player_sex.unchanged_words(
            "Bienvenido, por favor, todo bien.", "Bienvenida, por favor, todo bien.",
            ["bienvenido>bienvenida"], []), [])
        # A scan word the draft kept though its hit no longer matches.
        self.assertEqual(player_sex.unchanged_words(
            "Eres muy listo.", "Eres muy simpática y listo.", [], []), ["unchanged:listo"])

    def test_a_phrase_address_is_judged_by_its_gendered_word(self) -> None:
        # "nieve" never changes; "muñeco" is the word that agrees (DECISIONS 418).
        self.assertEqual(player_sex.unchanged_words(
            "Eres torpe, muñeco de nieve.", "Eres torpe, muñeca de nieve.",
            ["muñeco de nieve>muñeca de nieve"], []), [])
        self.assertEqual(player_sex.unchanged_words(
            "Eres torpe, muñeco de nieve.", "Eres torpe, muñeco de nieve.", [], []),
            ["unchanged:muñeco"])
        self.assertEqual(player_sex.head_word("maldito orco"), "orco")
        self.assertEqual(player_sex.head_word("buen hombre"), "hombre")
        self.assertEqual(player_sex.head_word("mi señor"), "señor")

    def test_the_layer_table_drafts_the_prophecy_title_and_the_third_person(self) -> None:
        # STATUS A378: "la Nerevarine" (DECISIONS 390(1)) and the player as
        # an outlander in the third person (393(2)).
        from tools.layout import tree
        swaps = player_sex.read_words([tree().place("core", "player-sex-words")])
        for male, female in (
                ("Si eres el Nerevarine, ¿por qué no lo demuestras?",
                 "Si eres la Nerevarine, ¿por qué no lo demuestras?"),
                ("¿Y tú eres el Nerevarine anunciado?", "¿Y tú eres la Nerevarine anunciada?"),
                ("Te ha declarado el Encarnado.", "Te ha declarado la Encarnada."),
                ("Siente curiosidad por este forastero que afirma ser el Nerevarine.",
                 "Siente curiosidad por esta @forastera# que afirma ser la Nerevarine."),
                ("Oigo rumores, invitado de honor. Oigo que el Forastero reclama ser "
                 "nombrado \"Nerevarine\".",
                 "Oigo rumores, invitada de honor. Oigo que la @Forastera# reclama ser "
                 "nombrada \"Nerevarine\"."),
                ("Busca cumplir las profecías y ser nombrado Nerevarine.",
                 "Busca cumplir las profecías y ser nombrada Nerevarine.")):
            self.assertEqual(player_sex.draft(male, swaps, linked=True)[0], female, male)

    def test_a_prophecy_title_is_judged_by_its_article(self) -> None:
        # "Nerevarine" never changes; "el" is the word that agrees (STATUS A378).
        self.assertEqual(player_sex.unchanged_words(
            "Eres el Nerevarine.", "Eres la Nerevarine.",
            ["el Nerevarine>la Nerevarine"], []), [])
        self.assertEqual(player_sex.unchanged_words(
            "Te acepten como el Nerevarine.", "Te acepten como la Nerevarine.",
            ["el Nerevarine>la Nerevarine"], []), [])

    def test_the_layer_table_drafts_the_relative_and_the_blessing(self) -> None:
        # STATUS A379: "eres la que", "Bendita seas", "Tú, bendecida".
        from tools.layout import tree
        swaps = player_sex.read_words([tree().place("core", "player-sex-words")])
        for male, female in (
                ("¿Eres el que bajó de ese barco?", "¿Eres la que bajó de ese barco?"),
                ("Eres al que llaman el Nerevarine.", "Eres a la que llaman la Nerevarine."),
                ("Bendito seas, y benditos todos tus empeños.",
                 "Bendita seas, y benditos todos tus empeños."),
                ("Tú, bendecido por Azura, debes ir. Airan, bendecido por Azura, no.",
                 "Tú, bendecida por Azura, debes ir. Airan, bendecido por Azura, no."),
                ("Quizá no seas lo bastante devoto para ser el %NextPCRank.",
                 "Quizá no seas lo bastante devota para ser el %NextPCRank.")):
            self.assertEqual(player_sex.draft(male, swaps, linked=False)[0], female, male)
        self.assertEqual(player_sex.unchanged_words(
            "¿Eres el que bajó?", "¿Eres la que bajó?", ["eres el que>eres la que"], []), [])

    def test_a_race_hit_is_named_by_race_not_unchanged(self) -> None:
        # STATUS A379: the twin rewords "un %PCRace" (DECISIONS 398(1)); the
        # rules column says `race:` and `left:`, not "unchanged:PCRace".
        male = "Creo que eres un %PCRace decente."
        proposal, used = player_sex.draft(male, [], linked=False)
        left = player_sex.left_hits(proposal)
        self.assertEqual(left, ["left:pcrace:eres un %PCRace"])
        self.assertEqual(player_sex.unchanged_words(male, proposal, used, left), [])
        self.assertEqual(player_sex.race_agreement(proposal), ["un %PCRace"])


if __name__ == "__main__":
    unittest.main()
