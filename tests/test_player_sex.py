"""The player-sex pair gate: a split passes, and each planted defect fails it."""
import contextlib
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


class PairFixture(unittest.TestCase):
    """A plugin with Greeting 1 lines 10 and 20, and 10 split."""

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


class PairGateTests(PairFixture):
    def test_split_makes_the_p2_shape_and_passes(self) -> None:
        records = self.records()
        male, twin, after = records[1:]
        self.assertEqual([r["id"] for r in records[1:]], ["10", "10F", "20"])
        self.assertEqual((align.pc_sex(male), align.pc_sex(twin)), (0, 1))
        self.assertEqual((male["next_id"], twin["prev_id"], twin["next_id"], after["prev_id"]),
                         ("10F", "10", "20", "10F"))
        self.assertEqual(twin["text"], "Bienvenida, @forastera#.")
        self.assertEqual(self.problems(), [])

    def test_the_twin_does_not_copy_the_male_lines_note(self) -> None:
        # The notes check refuses a twin that shows its male line's note
        # ("not owner"), so a split that copied it failed at once.
        self.edit("20", _note="Why it reads so.")
        index = self.index()
        changed = player_sex.split(self.table, index, [[PLUGIN, "20", "", "Hola.", "n"]])
        for path in changed:
            player_sex.write_json(path, index.files[path])
        by_id = {r["id"]: r for r in self.records()[1:]}
        self.assertEqual(by_id["20"]["_note"], "Why it reads so.")
        self.assertNotIn("_note", by_id["20F"])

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

    def test_sync_drafts_takes_only_drafts_and_skips_other_ids(self) -> None:
        """`run finish --apply` names every line a run edited: an accepted
        pair it moved must still fail as `changed`, and an unsplit line or
        an id no row names is no error."""
        self.assertEqual(player_sex.sync(self.table, self.index(), {"10F", "20", "99"},
                                         drafts=True), [])
        self.assertEqual(self.table.rows[0].state, "accepted")
        self.edit("10", text="Bienvenido, forastero. Pasa.")
        self.edit("10F", text="Bienvenida, @forastera#. Pasa.")
        self.assertEqual(player_sex.sync(self.table, self.index(), {"10"}, drafts=True), [])
        self.assertEqual(self.kinds(), ["changed"])
        # No id at all: every draft, as plain sync takes every row.
        self.table.rows[0].state = "draft"
        self.assertEqual(player_sex.sync(self.table, self.index(), set(), drafts=True), [])
        self.assertEqual(self.kinds(), [])

    def test_sync_drafts_accepts_a_pair_the_run_edited_whole(self) -> None:
        """Regression (RUN-A415): a run that edits both halves of an accepted
        pair names both ids, and `run finish --apply` must accept the pair;
        `--drafts` skipped it, leaving 103 pairs "both halves changed"."""
        player_sex.sync(self.table, self.index(), set())
        self.edit("10", text="Bienvenido, forastero. Pasa.")
        self.edit("10F", text="Bienvenida, @forastera#. Pasa.")
        self.assertEqual(player_sex.sync(self.table, self.index(), {"10", "10F@Greeting 1"},
                                         drafts=True), [])
        self.assertEqual(self.kinds(), [])
        # Both named but only the male line moved: the twin did not follow,
        # so the gate still reports it.
        self.edit("10", text="Bienvenido, forastero. Entra.")
        self.assertEqual(player_sex.sync(self.table, self.index(), {"10", "10F"},
                                         drafts=True), [])
        self.assertEqual(self.kinds(), ["changed"])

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

    def test_an_empty_text_starts_the_twin_as_the_male_text(self) -> None:
        # STATUS A389: with `draft` retired, the scan's first three columns
        # are a `split` input; the writers then change the twin.
        index = self.index()
        player_sex.split(self.table, index, [[PLUGIN, "20", ""]])
        male, twin = index.files[str(self.file)][3:5]
        self.assertEqual((twin["id"], twin["text"]), ("20F", male["text"]))

    def test_an_abbreviated_option_is_refused(self) -> None:
        # STATUS A388: `--ids` was read as `--ids-file` and crashed `sync`.
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            player_sex.main(["sync", "--ids", "x.txt"])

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
        with self.assertRaisesRegex(ValueError, r'"Asqueroso %PCRace".*398\(1\)'):
            player_sex.split(self.table, self.index(), rows)
        # Every row is checked first: the good row before it was not split.
        self.assertEqual(len(self.table.rows), 1)
        self.assertEqual([r["id"] for r in self.records()[1:]], ["10", "10F", "20"])

    def test_allow_protected_is_refused_outside_split(self) -> None:
        for command in ("check", "sync", "unsplit"):
            with self.subTest(command=command), self.assertRaises(SystemExit), \
                    contextlib.redirect_stderr(io.StringIO()):
                player_sex.main([command, "--allow-protected", "20"])


class SlotTests(PairFixture):
    """Each filter of a split line has its own slot (TOOLING 435's follow-up):
    `split` puts PcSex in the highest free slot, the gate fails a shared
    slot, and `reslot` repairs one. The male line 10 has one filter, in
    slot 0."""

    def plant(self, slot: int, sync: bool = True) -> None:
        """Move both halves' PcSex to `slot`; with `sync`, record the male
        hash as if the pair had been accepted so."""
        records = self.records()
        for rec in records[1:3]:
            rec["filters"][-1]["index"] = slot
        self.write(records)
        if sync:
            male = self.index().find(PLUGIN, "10")[0]
            self.table.rows[0].male = player_sex.male_hash(male.rec, male.topic)

    def reslot(self, *ids: str, protected: frozenset[str] = frozenset(),
               allowed: tuple[str, ...] = ()) -> tuple[list[str], list[player_sex.PairRow]]:
        index = self.index()
        paths, moved = player_sex.reslot(self.table, index, list(ids), protected, allowed)
        for path in paths:
            player_sex.write_json(path, index.files[path])
        return paths, moved

    def slots(self) -> list[list[int]]:
        return [[f["index"] for f in rec["filters"]] for rec in self.records()[1:3]]

    def test_split_takes_the_highest_free_slot(self) -> None:
        self.assertEqual(self.slots(), [[0, 5], [0, 5]])

    def test_split_skips_a_slot_a_filter_uses_past_its_place(self) -> None:
        # Regression: core's 14229176771973728820 kept its clothing filter in
        # slot 1, and split gave PcSex slot len(filters) == 1 as well.
        records = self.records()
        records[3]["filters"] = [dict(records[3]["filters"][0], index=1)]
        self.write(records)
        index = self.index()
        player_sex.split(self.table, index, [[PLUGIN, "20", ""]])
        male, twin = index.files[str(self.file)][3:5]
        self.assertEqual([[f["index"] for f in r["filters"]] for r in (male, twin)],
                         [[1, 5], [1, 5]])

    def test_free_slot_and_shared_slots(self) -> None:
        def at(*slots: int) -> list[Record]:
            return [{"index": s} for s in slots]
        self.assertEqual(align.free_slot(at(0, 1, 5)), 4)
        self.assertIsNone(align.free_slot(at(0, 1, 2, 3, 4, 5)))
        self.assertEqual(align.shared_slots(at(1, 2, 1, 2, 3)), [1, 2])
        self.assertEqual(align.shared_slots(at(0, 1)), [])

    def test_a_shared_slot_fails_the_gate(self) -> None:
        self.plant(0)
        self.assertEqual(self.kinds(), ["slot"])

    def test_halves_with_pc_sex_in_different_slots_fail(self) -> None:
        records = self.records()
        records[2]["filters"][-1]["index"] = 4
        self.write(records)
        self.assertEqual(self.problems(),
                         [("filters", "the halves' PcSex filters sit in different slots")])

    def test_reslot_moves_a_shared_slot_and_keeps_the_row_current(self) -> None:
        self.plant(0)
        state = self.table.rows[0].state
        paths, moved = self.reslot()
        self.assertEqual((paths, [r.male_id for r in moved]), ([str(self.file)], ["10"]))
        self.assertEqual(self.slots(), [[0, 5], [0, 5]])
        self.assertEqual(self.table.rows[0].state, state)
        self.assertEqual(self.problems(), [])

    def test_reslot_leaves_a_stale_row_stale(self) -> None:
        self.plant(0)
        self.edit("10", text="Bienvenido, forastero. Pasa.")
        self.reslot("10")
        self.assertEqual(self.kinds(), ["changed"])

    def test_reslot_leaves_a_sound_pair_alone(self) -> None:
        before = self.file.read_bytes()
        self.assertEqual(self.reslot(), ([], []))
        self.assertEqual(self.file.read_bytes(), before)

    def test_reslot_refuses_what_moving_pc_sex_cannot_fix(self) -> None:
        records = self.records()
        for rec in records[1:3]:
            rec["filters"] = [rec["filters"][0], dict(rec["filters"][0]),
                              dict(rec["filters"][-1], index=0)]
        self.write(records)
        with self.assertRaisesRegex(ValueError, "other than PcSex share a slot"):
            self.reslot()
        with self.assertRaisesRegex(ValueError, "no row names"):
            self.reslot("99")

    def test_reslot_refuses_a_protected_line_unless_the_owner_allowed_its_id(self) -> None:
        self.plant(0)
        protected = frozenset({"dialogueinfo:10"})
        with self.assertRaisesRegex(ValueError, "--allow-protected 10"):
            self.reslot(protected=protected)
        self.assertEqual(self.slots(), [[0, 0], [0, 0]])
        self.reslot(protected=protected, allowed=("10",))
        self.assertEqual(self.slots(), [[0, 5], [0, 5]])

    def test_reslot_refuses_a_permission_nothing_uses(self) -> None:
        """As `split` and `batch-apply`: a stale --allow-protected must not
        linger in a command (TOOL-0412)."""
        self.plant(0)
        protected = frozenset({"dialogueinfo:10"})
        for allowed in (("10", "20"), ("10",)):
            with self.subTest(allowed=allowed), \
                    self.assertRaisesRegex(ValueError, "--allow-protected "):
                # 20 is no pair; 10 is listed but not protected here.
                self.reslot(protected=protected if len(allowed) > 1 else frozenset(),
                            allowed=allowed)
        self.assertEqual(self.slots(), [[0, 0], [0, 0]])
        # A sound pair moves nothing, so its permission is unused too.
        self.reslot(protected=protected, allowed=("10",))
        with self.assertRaisesRegex(ValueError, "--allow-protected 10"):
            self.reslot(protected=protected, allowed=("10",))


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


class RenamedTopicTests(unittest.TestCase):
    """In a renamed topic a later plugin's line that follows the male line
    is pointed at the twin.

    Regression (STATUS A409): `split` refused 307481458477726961@Ascenso
    because Tribunal (es)'s 26392230222764727173 follows it. No English
    master holds "Ascenso" (topics.tsv renames "Advancement"), so the engine
    reads every line of it as new and puts a line whose prev_id is the male
    line right after it, between the halves
    (components/esm3/infoorder.hpp#InfoOrder::insertInfo).
    """

    TOPIC = "Ascenso"

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.dirs = [self.root / PLUGIN, self.root / "Tribunal (es)"]
        head = {"type": "Dialogue", "flags": "", "id": self.TOPIC, "dialogue_type": "Topic"}
        self.original = {
            PLUGIN: [head, info("10", "Eres el gran maestro.", nxt="40", kind="Topic"),
                     info("40", "Cuando concluyan nuestros asuntos.", prev="10", kind="Topic")],
            "Tribunal (es)": [head, info("55", "Cuando concluyan.", prev="10", nxt="66",
                                         kind="Topic"),
                              info("66", "Sí, sin duda.", prev="55", nxt="40", kind="Topic")]}
        self.save(self.original)
        self.table = player_sex.Table(str(self.root / "pairs.tsv"), list(player_sex.HEAD), [])

    def save(self, plugins: dict[str, list[Record]]) -> None:
        for name, records in plugins.items():
            self.file(name).parent.mkdir(parents=True, exist_ok=True)
            self.file(name).write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")

    def file(self, name: str) -> Path:
        return self.root / name / "31_Dialogue" / "0001_Ascenso.json"

    def records(self, name: str) -> list[Record]:
        return json.loads(self.file(name).read_text(encoding="utf-8"))

    def index(self, renamed: bool = True) -> player_sex.Index:
        index = player_sex.index_dirs(self.dirs)
        if renamed:
            index.renamed = {self.TOPIC.lower()}
        return index

    def run_and_save(self, step: Any, *args: Any) -> Any:
        index = self.index()
        result = step(self.table, index, *args)
        paths = result[0] if isinstance(result, tuple) else result
        for path in paths:
            player_sex.write_json(path, index.files[path])
        return result

    def merged(self) -> list[str]:
        """The engine's order of the topic, the plugins read in load order
        into a topic no master holds."""
        from tools.checks.check_esm_reverts import Order
        order = Order()
        for name in (PLUGIN, "Tribunal (es)"):
            for rec in self.records(name)[1:]:
                order.insert(rec)
        return [r["id"] for r in order.final()]

    def chain(self, name: str) -> list[tuple[str, str]]:
        return [(r["id"], r["prev_id"]) for r in self.records(name)[1:]]

    def test_the_renamed_topic_registry_names_the_ids_no_english_topic_has(self) -> None:
        path = self.root / "topics.tsv"
        path.write_text("Morrowind\tTopic\tAdvancement\tAscenso\t\n"
                        "Morrowind\tTopic\tVivec\tVivec\t\n"
                        "Morrowind\tTopic\t\tnuevo\ta Spanish topic of its own\n",
                        encoding="utf-8")
        self.assertEqual(player_sex.renamed_topics(path), {"ascenso", "nuevo"})

    def test_split_points_the_later_line_at_the_twin_and_unsplit_points_it_back(self) -> None:
        self.assertEqual(self.merged(), ["10", "55", "66", "40"])
        changed = self.run_and_save(player_sex.split, [[PLUGIN, "10", "", "Eres la gran maestra."]])
        self.assertEqual(len(changed), 2)
        self.assertEqual(self.chain(PLUGIN), [("10", ""), ("10F", "10"), ("40", "10F")])
        self.assertEqual(self.chain("Tribunal (es)"), [("55", "10F"), ("66", "55")])
        self.assertEqual(self.merged(), ["10", "10F", "55", "66", "40"])
        self.assertEqual(player_sex.check(self.table, self.index()), [])
        self.run_and_save(player_sex.unsplit, ["10"])
        for name, records in self.original.items():
            self.assertEqual(json.dumps(self.records(name), ensure_ascii=False),
                             json.dumps(records, ensure_ascii=False), name)

    def test_a_male_line_followed_only_by_a_later_line_keeps_its_twin_next(self) -> None:
        # The gap the refusal hid: with no follower in its own file, the old
        # split left 55 at the male line, and the engine put it between the halves.
        self.original[PLUGIN] = self.original[PLUGIN][:2]
        self.save(self.original)
        self.run_and_save(player_sex.split, [[PLUGIN, "10", "", "Eres la gran maestra."]])
        self.assertEqual(self.merged(), ["10", "10F", "55", "66"])
        self.assertEqual(player_sex.check(self.table, self.index()), [])

    def test_a_later_line_left_at_the_male_line_fails_the_gate(self) -> None:
        self.run_and_save(player_sex.split, [[PLUGIN, "10", "", "Eres la gran maestra."]])
        records = self.records("Tribunal (es)")
        records[1]["prev_id"] = "10"
        self.save({"Tribunal (es)": records})
        self.assertEqual(self.merged()[:2], ["10", "55"])
        problems = player_sex.check(self.table, self.index())
        self.assertEqual([p.kind for p in problems], ["order"])
        self.assertIn("55 follows the male line in a renamed topic", problems[0].detail)

    def test_a_later_line_naming_the_twin_fails_the_gate_in_a_topic_a_master_holds(self) -> None:
        self.original["Tribunal (es)"][1]["prev_id"] = "40"
        self.save(self.original)
        index = self.index(renamed=False)
        for path in player_sex.split(self.table, index,
                                     [[PLUGIN, "10", "", "Eres la gran maestra."]]):
            player_sex.write_json(path, index.files[path])
        records = self.records("Tribunal (es)")
        records[1]["prev_id"] = "10F"
        self.save({"Tribunal (es)": records})
        problems = player_sex.check(self.table, self.index(renamed=False))
        self.assertEqual([p.kind for p in problems], ["order"])
        self.assertIn("only a renamed topic", problems[0].detail)

    def test_a_later_redefinition_of_an_own_follower_still_refuses_the_split(self) -> None:
        records = self.records("Tribunal (es)") + [
            info("40", "Cuando concluyan.", prev="10", kind="Topic")]
        self.save({"Tribunal (es)": records})
        with self.assertRaisesRegex(ValueError, "redefines 40"):
            player_sex.split(self.table, self.index(),
                             [[PLUGIN, "10", "", "Eres la gran maestra."]])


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
        records[1]["text"] = "Bienvenido, pasa."   # 20 edited, its twin not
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

    def test_the_race_named_after_raza_is_fine(self) -> None:
        # "raza" ends in -a but names the race, so it agrees with nothing
        # (TR 2873727469782519940F).
        self.assertEqual(player_sex.race_agreement(
            "¡Te dije que arrestaras a esta mujer de raza %PCRace!"), [])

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
                # A determiner word after another is a pronoun, not a noun.
                ("Un día de estos los vamos a matar a todos.",
                 "Un día de estos las vamos a matar a todas."),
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


def say(text: str) -> Record:
    return {"text": text}


class DivergenceTests(unittest.TestCase):
    """TOOL-0828: a twin rewords no more than her sex asks."""

    def drift(self, male: str, twin: str,
              rows: player_sex.SexWordRows = ()) -> list[str]:
        return player_sex.divergence(say(male), say(twin), rows)

    def test_the_three_tr_twins_fail_before_and_pass_after(self) -> None:
        male = "¿Qué? ¡Te dije que arrestaras a este %PCRace!"
        self.assertTrue(self.drift(male, "¿Qué? ¡Te dije que arrestaras a esta mujer! "
                                         "Sí, a ti, %PCRace."))
        self.assertEqual(self.drift(male, "¿Qué? ¡Te dije que arrestaras a esta mujer de raza "
                                          "%PCRace!"), [])
        male = "Sí, es un lagarto como tú. Se llama Lagarto-Tremendamente-Veloz."
        self.assertTrue(self.drift(male, "Sí, es un lagarto, como tú eres una lagarta. "
                                         "Se llama Lagarto-Tremendamente-Veloz."))
        self.assertEqual(self.drift(male, "Sí, es un lagarto, como tú una lagarta. "
                                          "Se llama Lagarto-Tremendamente-Veloz."), [])
        self.assertTrue(self.drift("Vaya, pero si es otro ejemplar de esa raza de mestizos "
                                   "medio lelos.", "Vaya, pero si es otra de esas mestizas "
                                                   "medio lelas."))

    def test_gender_swaps_and_markers_count_nothing(self) -> None:
        self.assertEqual(self.drift("Bienvenido al templo, @forastero#. Eres un buen amigo.",
                                    "Bienvenida a la templo, @forastera#. Eres una buena "
                                    "amiga."), [])

    def test_a_tag_may_move_but_not_go(self) -> None:
        self.assertEqual(self.drift("Hola, %PCName. Pasa.", "Pasa, %PCName. Hola."), [])
        found = self.drift("Hola, %PCName. Pasa.", "Hola. Pasa.")
        self.assertEqual(found, ["its tags are none, the male line's %pcname"])
        self.assertTrue(self.drift("Hola, %PCName.", "Hola, %PCName, %PCName."))

    def test_the_rewording_around_a_rank_tag_passes(self) -> None:
        self.assertEqual(self.drift("No tengo tareas para un %PCRank.",
                                    "No tengo tareas para alguien con el rango de %PCRank."), [])
        self.assertEqual(self.drift("Eres el primer %PCRank que lo logra.",
                                    "Eres la primera con el rango de %PCRank que lo logra."), [])
        # Past the cap the words count.
        self.assertTrue(self.drift("Eres un %PCRank.",
                                   "Eres sin duda alguna la mejor de todas con el rango de "
                                   "%PCRank."))

    def test_the_tag_allowance_holds_once_around_a_tag(self) -> None:
        # Codex review: each part of a long rewording took its own allowance.
        self.assertTrue(self.drift("Hola %PCRank.", "Hola uno dos tres cuatro cinco seis %PCRank "
                                                    "siete ocho nueve diez once doce."))

    def test_every_player_tag_counts(self) -> None:
        # Codex review: %PCCrimeLevel and %PCNextRank were plain words.
        self.assertTrue(self.drift("Debes %PCCrimeLevel monedas, amigo.", "Debes monedas, amiga."))
        self.assertTrue(self.drift("Eres %PCNextRank.", "Eres una más."))

    def test_a_tag_allowance_stops_at_its_sentence(self) -> None:
        self.assertTrue(self.drift("Hola, %PCRace. Eres amigo.",
                                   "Hola, %PCRace. Ahora me debes dinero, amiga."))

    def test_a_sex_words_row_applies_at_every_place(self) -> None:
        rows = [(tuple(player_sex.drift_words("sin armas y desprotegido")),
                 tuple(player_sex.drift_words("sin armas y con el cuerpo desprotegido")))]
        self.assertEqual(self.drift(
            "Lucho sin armas y desprotegido, y entreno sin armas y desprotegido.",
            "Lucho sin armas y con el cuerpo desprotegido, y entreno sin armas y con el cuerpo "
            "desprotegido.", rows), [])

    def test_a_word_added_beside_a_gendered_one_counts_once(self) -> None:
        self.assertEqual(self.drift("Bienvenido, amigo.", "Bienvenida, querida amiga."), [])
        self.assertEqual(player_sex.gendered_matches(["bienvenido", "amigo"],
                                                     ["bienvenida", "querida", "amiga"]), 2)

    def test_a_new_sentence_fails(self) -> None:
        self.assertEqual(self.drift("Ven aquí.", "Ven aquí, amiga."), [])
        self.assertEqual(self.drift("Ven aquí.", "Ven aquí... ¡Ya!"),
                         ["it has 2 sentence ends, the male line 1"])

    def test_a_sex_words_row_counts_nothing(self) -> None:
        male, twin = "Yo soy mi propio armero en el campo.", "De las labores de armero me " \
                                                             "encargo yo misma en el campo."
        self.assertTrue(self.drift(male, twin))
        rows = [(tuple(player_sex.drift_words("soy mi propio armero")),
                 tuple(player_sex.drift_words("de las labores de armero me encargo yo misma")))]
        self.assertEqual(self.drift(male, twin, rows), [])
        self.assertTrue(self.drift(male, twin.replace("en el campo", "en la ciudad del sur"),
                                   rows))

    def test_a_donor_split_carries_its_donor_rows_excuse(self) -> None:
        rows = [player_sex.PairRow(PLUGIN, "34", "", "", "", "accepted", "reworded: why"),
                player_sex.PairRow(PLUGIN, "56", "", "", "", "accepted", "DEC-0388")]
        self.assertEqual(player_sex.donor_excuse("Torre:56, Torre:34", rows), "reworded: why")
        self.assertEqual(player_sex.donor_excuse("Torre:56", rows), "")


class RewordedGateTests(PairFixture):
    def drifted(self) -> player_sex.PairRow:
        self.edit("10F", text="Bienvenida, @forastera#, a esta casa tan humilde y tan nuestra.")
        row = self.table.rows[0]
        row.state = "accepted"
        return row

    def test_an_accepted_twin_that_rewords_fails_unless_the_note_says_why(self) -> None:
        row = self.drifted()
        self.assertIn("reworded", self.kinds())
        row.note = "reworded: the speaker shows her the house"
        self.assertNotIn("reworded", self.kinds())

    def test_a_reworded_note_on_a_twin_that_follows_is_stale(self) -> None:
        row = self.table.rows[0]
        row.state = "accepted"
        row.note = "reworded: once"
        self.assertEqual([d for k, d in self.problems() if k == "reworded"],
                         ['the note starts "reworded:" but the twin follows its male line; '
                          "drop the excuse"])

    def test_sync_refuses_a_twin_that_rewords(self) -> None:
        self.edit("10F", text="Bienvenida, @forastera#, a esta casa tan humilde y tan nuestra.")
        refused = player_sex.sync(self.table, self.index(), set())
        self.assertEqual([p.kind for p in refused], ["reworded"])
        self.assertEqual(self.table.rows[0].state, "draft")

    def test_a_draft_is_exempt(self) -> None:
        self.edit("10F", text="Bienvenida, @forastera#, a esta casa tan humilde y tan nuestra.")
        self.assertNotIn("reworded", self.kinds())


class DonorFoldTests(unittest.TestCase):
    def test_donor_lines_key_as_the_mod_maps_do(self) -> None:
        # mod_unsplit looks a line up by its Maps key (tools/mods/merge.py#fold),
        # which leaves "É" alone; a `str.lower` key missed it (TOOL-0640).
        rows = [{"type": "DialogueInfo", "field": "text", "topic": "Torre de Ébano",
                 "id": "12A", "donors": [["Torre de Ébano", "34"]]}]
        self.assertEqual(player_sex.donor_lines(rows),
                         {("torre de Ébano", "12a"): [("Torre de Ébano", "34")]})


if __name__ == "__main__":
    unittest.main()
