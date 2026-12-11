"""The record-note gate, the note editor and the notes in `just ctx` and batches."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import unittest.mock
from collections.abc import Sequence
from typing import Any

from tools.checks import notes as gate
from tools.edit import batch
from tools.edit import notes as editor
from tools.tree import english, notes, shared

Record = dict[str, Any]


def info(rid: str, prev: str, text: str, sex: str = "Male", pc: int | None = None) -> Record:
    filters = [] if pc is None else [{"index": 5, "filter_type": "Function", "function": "PcSex",
                                      "comparison": "Equal", "id": "",
                                      "value": {"type": "Integer", "data": pc}}]
    return {"type": "DialogueInfo", "id": rid, "prev_id": prev,
            "data": {"dialogue_type": "Topic", "speaker_sex": sex}, "speaker_id": "",
            "text": text, "filters": filters, "script_text": "", "sound_path": ""}


def four_way() -> list[Record]:
    """A line split both ways: Mm, MmF (player-sex twin), Fm (speaker-sex
    copy), FmF (its twin), as tools/tree/align.py#sex_copy_of chains them."""
    return [{"type": "Dialogue", "id": "Tema", "dialogue_type": "Topic"},
            info("m", "", "Hola, amigo.", "Male", 0),
            info("mF", "m", "Hola, amiga.", "Male", 1),
            info("f", "mF", "Hola, amigo.", "Female", 0),
            info("fF", "f", "Hola, amiga.", "Female", 1)]


class NoteGateTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "plugin"
        self.src.mkdir()
        self.aligned = self.root / "aligned.tsv"
        self.rows: list[list[str]] = []

    def write(self, name: str, records: list[Record]) -> Path:
        path = self.src / name
        notes.write_records(str(path), records)
        return path

    def align(self, *rows: tuple[str, str, str, str, str]) -> None:
        """Rows of (type, id, topic, en, match), field "text" or "name"."""
        lines = ["type\tid\tfield\ten\tes\tmatch\ttopic"]
        for rtype, rid, topic, en, match in rows:
            field = "text" if rtype == "DialogueInfo" else "name"
            lines.append("\t".join([rtype, rid, field, en, "", match, topic]))
        self.aligned.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def align_four_way(self) -> None:
        self.align(("DialogueInfo", "m", "tema", "Hello, friend.", "id"),
                   ("DialogueInfo", "mF", "tema", "Hello, friend.", "player-sex-copy"),
                   ("DialogueInfo", "f", "tema", "Hello, friend.", "sex-copy"),
                   ("DialogueInfo", "fF", "tema", "Hello, friend.", "sex-copy"))

    def check(self, reasons: gate.Reasons | None = None,
              dumps: list[str] | None = None) -> list[str]:
        problems, _count = gate.check([str(self.src)], str(self.aligned), reasons or {}, dumps)
        return problems

    def edit(self, mode: str, rtype: str, rid: str, topic: str | None = None,
             text: str | None = None) -> None:
        editor.edit([str(self.src)], str(self.aligned), rtype, rid, topic, mode, text)

    def records(self, name: str) -> list[Record]:
        return notes.read_records(str(self.src / name))

    def test_a_pinned_note_passes_and_an_edit_to_any_chain_member_makes_it_stale(self) -> None:
        self.align_four_way()
        for pos in range(1, 5):
            with self.subTest(member=four_way()[pos]["id"]):
                self.write("tema.json", four_way())
                self.edit("set", "DialogueInfo", "m", text="A reason.")
                self.assertEqual(self.check(), [])
                records = self.records("tema.json")
                records[pos]["text"] += " Otra cosa."
                self.write("tema.json", records)
                problems = self.check()
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("stale", problems[0])

    def test_a_marker_is_no_edit_to_the_words_a_pin_holds(self) -> None:
        # A marker shows as its name (tools/tree/markers.py), so adding one
        # leaves the note current; the words still pin it.
        self.align_four_way()
        self.write("tema.json", four_way())
        self.edit("set", "DialogueInfo", "m", text="A reason.")
        records = self.records("tema.json")
        records[1]["text"] = "Hola, @amigo#."
        records[2]["text"] = "Hola, @amiga\x7f#."
        self.write("tema.json", records)
        self.assertEqual(self.check(), [])
        records[1]["text"] = "Hola, @amigos#."
        self.write("tema.json", records)
        self.assertIn("stale", " ".join(self.check()))

    def test_a_note_on_a_copy_fails_and_the_editor_refuses_it(self) -> None:
        self.align_four_way()
        for copy in ("mF", "f", "fF"):
            with self.subTest(copy=copy):
                records = four_way()
                records[[r["id"] for r in records].index(copy)][notes.NOTE] = "A reason."
                self.write("tema.json", records)
                problems = self.check()
                self.assertEqual(len(problems), 1, problems)
                self.assertIn("not owner: the line copies m", problems[0])
                with self.assertRaisesRegex(editor.NoteError, "which owns it"):
                    self.edit("pin", "DialogueInfo", copy)

    def test_unpinned_orphan_and_long_notes_fail(self) -> None:
        self.align(("Book", "a", "", "A", "id"), ("Book", "b", "", "B", "id"),
                   ("Book", "c", "", "C", "id"))
        self.write("books.json", [
            {"type": "Book", "id": "a", "name": "A", "_note": "No pin."},
            {"type": "Book", "id": "b", "name": "B", "_note_pin": "0123456789ab"},
            {"type": "Book", "id": "c", "name": "C", "_note": "x" * (notes.LIMIT + 1),
             "_note_pin": "0123456789ab"}])
        kinds = [line.split(": ")[3] for line in self.check()]
        self.assertEqual(kinds, ["unpinned", "orphan pin", "long"])

    def test_a_note_that_repeats_a_keep_reason_fails(self) -> None:
        self.align(("Book", "a", "", "A", "id"), ("Book", "b", "", "B", "id"))
        self.write("books.json", [{"type": "Book", "id": "a", "name": "A"},
                                  {"type": "Book", "id": "b", "name": "B"}])
        self.edit("set", "Book", "a", text="Deliberate misspelling, an illiterate letter.")
        self.edit("set", "Book", "b", text='Deliberate misspelling: the English has "I emagine".')
        reason = gate.folded("deliberate misspelling in an illiterate letter")
        problems = self.check({"a": [("spell-nofix", reason)], "b": [("spell-nofix", reason)]})
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("Book:a: keep repeat", problems[0])

    def test_a_script_literal_edit_makes_the_note_stale(self) -> None:
        # Review of C4: the pin hashed only align.texts(), so a note on a
        # Choice label or a MessageBox outlived an edit to it.
        self.align(("DialogueInfo", "c", "tema", "Pick one.", "id"))
        dump = self.root / "English.json"
        dump.write_text(json.dumps([
            {"type": "Dialogue", "id": "Topic"},
            {"type": "DialogueInfo", "id": "c", "script_text": 'Choice "Ebony." 1'},
            {"type": "Script", "id": "msg", "text": 'MessageBox "Hello."'}], indent=2),
            encoding="utf-8")  # laid out as tes3conv writes it (notes.dump_records)
        line = dict(info("c", "", "Elige."), script_text='Choice "Ébano." 1')
        script = {"type": "Script", "id": "msg", "text": 'MessageBox "Hola."'}
        for name, records, pos, edited in (
                ("tema.json", [{"type": "Dialogue", "id": "Tema"}, line], 1,
                 'Choice "Ébano negro." 1'),
                ("scripts.json", [script], 0, 'MessageBox "Buenas."')):
            with self.subTest(record=records[pos]["id"]):
                self.write(name, records)
                rtype, rid = records[pos]["type"], records[pos]["id"]
                editor.edit([str(self.src)], str(self.aligned), rtype, rid, None, "set",
                            "A reason.", [str(dump)])
                checks = (lambda: self.check(dumps=[str(dump)]),  # noqa: E731
                          lambda: self.check_forked([str(dump)]))  # noqa: E731
                for check in checks:
                    self.assertEqual(check(), [])
                stored = self.records(name)
                field = "script_text" if rtype == "DialogueInfo" else "text"
                stored[pos][field] = edited
                self.write(name, stored)
                for check in checks:
                    problems = check()
                    self.assertEqual(len(problems), 1, problems)
                    self.assertIn("stale", problems[0])
                (self.src / name).unlink()

    def check_forked(self, dumps: list[str]) -> list[str]:
        """`check` as a forked check runs it, the plugins and the dumps
        parsed already (tools/tree/shared.py)."""
        with unittest.mock.patch.dict(shared._PLUGINS, clear=True), \
                unittest.mock.patch.dict(shared._ENGLISH, clear=True), \
                unittest.mock.patch.object(shared, "_TAKEN", set()):
            shared.preload_plugins([str(path) for path in sorted(self.src.glob("*.json"))])
            shared.preload_english(dumps, english.parse)
            self.assertTrue(shared.stored())
            return self.check(dumps=dumps)

    def test_an_info_id_reused_in_two_topics_keeps_its_note_apart(self) -> None:
        self.align(("DialogueInfo", "r", "uno", "One.", "id"),
                   ("DialogueInfo", "r", "dos", "Two.", "id"))
        self.write("topics.json", [
            {"type": "Dialogue", "id": "Uno"}, info("r", "", "Uno."),
            {"type": "Dialogue", "id": "Dos"}, info("r", "", "Dos.")])
        with self.assertRaisesRegex(editor.NoteError, "2 topics"):
            self.edit("set", "DialogueInfo", "r", text="A reason.")
        self.edit("set", "DialogueInfo", "r", "Uno", text="A reason.")
        records = self.records("topics.json")
        self.assertEqual([notes.NOTE in r for r in records], [False, True, False, False])
        records[3]["text"] = "Otro."
        self.write("topics.json", records)
        self.assertEqual(self.check(), [])
        records[1]["text"] = "Otro."
        self.write("topics.json", records)
        self.assertIn("stale", self.check()[0])
        self.edit("pin", "DialogueInfo", "r", "uno")
        self.assertEqual(self.check(), [])
        self.edit("drop", "DialogueInfo", "r", "uno")
        self.assertFalse(any(notes.PIN in r for r in self.records("topics.json")))


class TermReasonTests(unittest.TestCase):
    def test_a_term_the_english_matches_brings_its_reasons(self) -> None:
        from tools.terms import glossary
        found = {t["id"]: t for t in glossary.term_reasons("A Beaker", "name", "core")}
        self.assertIn("beaker.legacy", found)
        self.assertEqual(found["beaker.legacy"]["preferred"], "Probeta")
        self.assertTrue(found["beaker.legacy"]["rationale"])
        self.assertEqual(glossary.term_reasons("Zzyzx qwv", "name", "core"), [])

    def test_a_fixture_trees_terms_never_answer_for_the_checkout(self) -> None:
        """Intent: `loaded_scope` caches each tree's terms apart.
        Why it exists: it cached by layer name alone, so a test that read
        the terms of a fixture tree (`layout.override`, as test_consumers'
        ctx runs do) left that tree's empty core for every later test of
        the same unit-test worker, and this class failed by the luck of
        which worker ran it. Scenario: a fixture's empty core first, then
        the checkout's, in one process."""
        from fixture_layers import Declared, build, write
        from tools import layout
        from tools.terms import glossary
        with tempfile.TemporaryDirectory() as temp:
            fixture = build(Path(temp), Declared("core", masters=["Main"],
                                                 plugins=[("spanish", "Main")]),
                            decisions="# Decisions\n")
            write(fixture.place("core", "terms"),
                  json.dumps({"version": 1, "terms": [], "legacy_notes": []}))
            with layout.override(fixture):
                self.assertEqual(glossary.term_reasons("A Beaker", "name", "core"), [])
        found = {t["id"] for t in glossary.term_reasons("A Beaker", "name", "core")}
        self.assertIn("beaker.legacy", found)


class NoteBatchTests(unittest.TestCase):
    """The batch round trip: a note shown on extract, `rationale` on apply."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "core"
        self.src.mkdir()
        self.aligned = self.root / "aligned.tsv"
        self.aligned.write_text(
            "type\tid\tfield\ten\tes\tmatch\ttopic\n"
            "DialogueInfo\tm\ttext\tHello, friend.\tHola, amigo.\tid\ttema\n"
            "DialogueInfo\tmF\ttext\tHello, friend.\tHola, amiga.\tplayer-sex-copy\ttema\n",
            encoding="utf-8")
        self.lexicon = self.root / "lexicon.tsv"
        self.lexicon.write_text("pattern\tnote\treplacement\n", encoding="utf-8")
        self.skip = self.root / "skip.txt"
        self.skip.write_text("", encoding="utf-8")
        self.map = self.root / "links.tsv"
        self.map.write_text("", encoding="utf-8")
        self.path = self.src / "tema.json"
        records = four_way()[:3]
        for rec in records[1:]:
            rec["data"]["dialogue_type"] = "Voice"  # no links to declare
        notes.write_records(str(self.path), records)
        editor.edit([str(self.src)], str(self.aligned), "DialogueInfo", "m", None, "set",
                    "A reason.")

    def run_batch(self, *arguments: str | Path) -> tuple[int, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            # No master: the real English dumps are never read.
            english = self.root / "english.json"
            english.write_text("[]", encoding="utf-8")
            result = batch.main([*map(str, arguments), "--english", str(english)])
        return result, stdout.getvalue() + stderr.getvalue()

    def apply(self, *items: dict[str, Any], dirs: Sequence[Path] = ()) -> tuple[int, str]:
        out = self.root / "batch.json"
        out.write_text(json.dumps([dict(i, type="DialogueInfo", field="text",
                                        meta={"topic": "Tema"}) for i in items]),
                       encoding="utf-8")
        return self.run_batch("apply", out, *(dirs or (self.src,)), "--aligned", self.aligned,
                              "--lexicon", self.lexicon, "--skip", self.skip,
                              "--map", self.map)

    def owner(self) -> Record:
        return notes.read_records(str(self.path))[1]

    def gate(self) -> list[str]:
        return gate.check([str(self.src)], str(self.aligned), {})[0]

    def test_extract_shows_the_owners_note_on_a_twin(self) -> None:
        report = self.root / "report.tsv"
        report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                          "DialogueInfo\tmF\ttext\tprose\t\t\n", encoding="utf-8")
        out = self.root / "out.json"
        result, output = self.run_batch(
            "extract", report, out, self.src, "--aligned", self.aligned, "--lexicon",
            self.lexicon, "--skip", self.skip, "--pairs", self.root / "pairs.tsv",
            "--map", self.map, "--no-context")
        self.assertEqual(result, 0, output)
        item, = json.loads(out.read_text())
        self.assertEqual(item["record_note"], {"owner": "m", "note": "A reason."})

    def test_extract_bundles_the_reasons_of_a_twins_male_line(self) -> None:
        from tools.tree import reasons
        report = self.root / "report.tsv"
        report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                          "DialogueInfo\tmF\ttext\tprose\t\t\n", encoding="utf-8")
        row = reasons.KeepRow("core", "audience-keep", "keep.tsv", 3, ("m",), "Kept (DEC-0001).")
        asked: list[tuple[Any, ...]] = []

        class Index:
            def __init__(self, _layout: Any) -> None:
                pass

            def of(self, *key: Any) -> reasons.Found:
                asked.append(key)
                return reasons.Found(keeps=[row])

            def cites(self, texts: list[str]) -> list[reasons.Cite]:
                return [reasons.Cite("DEC-0001", (), None)] if any("DEC-" in t for t in texts) else []
        with unittest.mock.patch.object(batch.record_reasons, "Reasons", Index):
            result, output = self.run_batch(
                "extract", report, self.root / "out.json", self.src, "--aligned",
                self.aligned, "--lexicon", self.lexicon, "--skip", self.skip,
                "--pairs", self.root / "pairs.tsv", "--map", self.map, "--no-context")
        self.assertEqual(result, 0, output)
        self.assertEqual(asked, [("DialogueInfo", "mF", "Tema", "m")])
        item, = json.loads((self.root / "out.json").read_text())
        self.assertEqual(item["reasons"], {
            "keeps": [{"file": "keep.tsv:3", "note": "Kept (DEC-0001)."}],
            "cites": [{"token": "DEC-0001", "items": [], "title": None, "rule": None}]})

    def test_extract_reads_the_aligned_table_for_notes_once(self) -> None:
        # Review of C4: each extracted line of a noted file re-read the
        # whole table (80 s for 500 lines of the Thirsk greetings).
        report = self.root / "report.tsv"
        report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                          "DialogueInfo\tm\ttext\tprose\t\t\n"
                          "DialogueInfo\tmF\ttext\tprose\t\t\n", encoding="utf-8")
        reads: list[set[str]] = []
        real = notes.English.read

        def counted(path: Any, ids: set[str], dumps: Any = ()) -> notes.English:
            reads.append(ids)
            return real(path, ids, dumps)
        with unittest.mock.patch.object(notes.English, "read", staticmethod(counted)):
            result, output = self.run_batch(
                "extract", report, self.root / "out.json", self.src, "--aligned",
                self.aligned, "--lexicon", self.lexicon, "--skip", self.skip,
                "--pairs", self.root / "pairs.tsv", "--map", self.map, "--no-context")
        self.assertEqual(result, 0, output)
        self.assertEqual(len(reads), 1)
        items = json.loads((self.root / "out.json").read_text())
        self.assertEqual([i["record_note"]["owner"] for i in items], ["m", "m"])

    def test_a_changed_line_with_a_note_and_no_rationale_is_refused(self) -> None:
        before = self.path.read_bytes()
        result, output = self.apply({"id": "mF", "es_new": "Hola, querida.",
                                     "note": "keeps nothing"})
        self.assertEqual(result, 1, output)
        self.assertIn("return \"rationale\"", output)
        self.assertEqual(self.path.read_bytes(), before)

    def test_a_rationale_on_a_twin_rewrites_the_owners_note_and_pin(self) -> None:
        result, output = self.apply({"id": "mF", "es_new": "Hola, querida.",
                                     "note": "keeps the warmth", "rationale": "New reason."})
        self.assertEqual(result, 0, output)
        records = notes.read_records(str(self.path))
        self.assertEqual(records[1][notes.NOTE], "New reason.")
        self.assertNotIn(notes.NOTE, records[2])
        self.assertFalse(any("keeps the warmth" in json.dumps(r) for r in records))
        self.assertEqual(self.gate(), [])

    def test_an_empty_rationale_drops_the_note(self) -> None:
        result, output = self.apply({"id": "m", "es_new": "Hola, compa.", "rationale": ""})
        self.assertEqual(result, 0, output)
        self.assertFalse({notes.NOTE, notes.PIN} & set(self.owner()))

    def test_an_untouched_note_keeps_its_pin_and_control_notes_still_work(self) -> None:
        pin = self.owner()[notes.PIN]
        # "keeps archaic register:" still excuses a variety hit; the note
        # stays unwritten.
        self.lexicon.write_text("pattern\tnote\treplacement\nvale\tvale\tbueno\n",
                                encoding="utf-8")
        result, output = self.apply({"id": "m", "es_new": "Hola, amigo.", "note": "keeps"},
                                    {"id": "mF", "es_new": "Hola, amiga. Vale.",
                                     "note": "keeps archaic register: vale",
                                     "rationale": "A reason."})
        self.assertEqual(result, 0, output)
        self.assertNotEqual(self.owner()[notes.PIN], pin)
        self.assertEqual(self.gate(), [])
        result, output = self.apply({"id": "m", "es_new": "Hola, amigo.", "note": "keeps"})
        self.assertEqual(result, 0, output)
        self.assertEqual(self.gate(), [])

    def test_a_rationale_on_a_record_with_a_later_plugins_copy_lands_once(self) -> None:
        # Review of C4: apply wrote a rationale to every plugin copy, so
        # the Bloodmoon copies of the sWerewolf lines gained notes.
        later = self.root / "Bloodmoon (es)"
        later.mkdir()
        copy = later / "tema.json"
        records = notes.read_records(str(self.path))
        for rec in records:
            rec.pop(notes.NOTE, None)
            rec.pop(notes.PIN, None)
        notes.write_records(str(copy), records)
        sources = json.dumps(sorted([str(self.path), str(copy)]))
        self.aligned.write_text(
            "type\tid\tfield\ten\tes\tmatch\ttopic\tes_sources\n"
            f"DialogueInfo\tm\ttext\tHello, friend.\tHola, amigo.\tid\ttema\t{sources}\n"
            "DialogueInfo\tmF\ttext\tHello, friend.\tHola, amiga.\tplayer-sex-copy\ttema"
            f"\t{sources}\n", encoding="utf-8")
        result, output = self.apply({"id": "mF", "es_new": "Hola, querida.",
                                     "rationale": "New reason."}, dirs=(self.src, later))
        self.assertEqual(result, 0, output)
        self.assertEqual(self.owner()[notes.NOTE], "New reason.")
        copied = notes.read_records(str(copy))
        self.assertEqual(copied[2]["text"], "Hola, querida.")
        self.assertFalse(any({notes.NOTE, notes.PIN} & set(rec) for rec in copied))
        dirs = [str(self.src), str(later)]
        self.assertEqual(gate.check(dirs, str(self.aligned), {})[0], [])
        # The gate's rule is the same: a note on the later copy is refused.
        copied[1][notes.NOTE] = "Misplaced."
        notes.write_records(str(copy), copied)
        problem, = gate.check(dirs, str(self.aligned), {})[0]
        self.assertIn("not owner: the record copies the one in", problem)

    def test_a_rationale_over_the_cap_is_refused(self) -> None:
        result, output = self.apply({"id": "m", "es_new": "Hola, compa.",
                                     "rationale": "x" * (notes.LIMIT + 1)})
        self.assertEqual(result, 1, output)
        self.assertIn("characters, over", output)


if __name__ == "__main__":
    unittest.main()
