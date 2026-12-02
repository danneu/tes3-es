"""The phrase-forms table: its .top file, and its gate going red on each defect."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fixture_layers import Declared, build, write

from tools import layout
from tools.build.companions import companion_bytes
from tools.links import phrase_forms as pf
from tools.tree import markers

Record = dict[str, Any]
SMOKE = Path(__file__).resolve().parent.parent / "docs/evidence/243/20261016-smoke/data"


def row(phrase: str, topic: str) -> pf.Row:
    return pf.Row(phrase, topic, "n", "phrase-forms.tsv", 1)


def line(iid: str, text: str, kind: str = "Greeting", script: str = "") -> Record:
    return {"type": "DialogueInfo", "id": iid, "text": text, "script_text": script,
            "data": {"dialogue_type": kind}}


class TopFileTest(unittest.TestCase):
    def test_the_bytes_match_the_file_the_smoke_test_proved_in_game(self) -> None:
        data = companion_bytes([("forastera", "forastero"),
                                ("pequeña sugerencia", "pequeño consejo")])
        self.assertEqual(data, (SMOKE / "Espanol - Morrowind.top").read_bytes())

    def test_build_writes_one_top_per_plugin_and_removes_them_when_empty(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tree = build(root, Declared("core", masters=["Morrowind", "Tribunal"],
                                        plugins=[("Morrowind (es)", "Morrowind"),
                                                 ("Tribunal (es)", "Tribunal")]))
            table = write(tree.place("core", "phrase-forms"),
                          "# phrase\ttopic\tnote\nforastera\tforastero\tn\n")
            out = root / "out"
            with layout.override(tree):
                written = pf.build("core", out)
                self.assertEqual(sorted(p.name for p in written),
                                 ["Morrowind (es).top", "Tribunal (es).top"])
                self.assertEqual((out / "Tribunal (es).top").read_bytes(), b"forastera\tforastero\r\n")
                table.write_text("# phrase\ttopic\tnote\n", encoding="utf-8")
                self.assertEqual(pf.build("core", out), [])
                self.assertEqual(list(out.glob("*.top")), [])


    def test_a_mod_layer_ships_its_own_rows_beside_its_overlay(self) -> None:
        # DEC-0720: a markup topic's form needs a row the game loads; the
        # parent's `.top` already loads its own rows.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tree = build(root, Declared("core", masters=["Morrowind"],
                                        plugins=[("Morrowind (es)", "Morrowind")]),
                         Declared("tr", parent="core", mod="TR.esm"))
            write(tree.place("core", "phrase-forms"),
                  "# phrase\ttopic\tnote\nforastera\tforastero\tn\n")
            table = write(tree.place("tr", "phrase-forms"),
                          "# phrase\ttopic\tnote\nbebidas\tbebida\tplural\n")
            out = root / "out"
            self.assertEqual([p.name for p in pf.write_own("tr", out, tree)], ["TR (es).top"])
            self.assertEqual((out / "TR (es).top").read_bytes(), b"bebidas\tbebida\r\n")
            table.write_text("# phrase\ttopic\tnote\n", encoding="utf-8")
            self.assertEqual(pf.write_own("tr", out, tree), [])
            self.assertFalse((out / "TR (es).top").exists())


class ReadTest(unittest.TestCase):
    def read(self, body: str) -> list[pf.Row]:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False, encoding="utf-8") as f:
            f.write("# phrase\ttopic\tnote\n" + body)
        self.addCleanup(Path(f.name).unlink)
        return pf.read(f.name)

    def test_case_tells_phrases_apart_and_a_repeat_is_an_error(self) -> None:
        rows = self.read("forastera\tforastero\tn\nForastera\tforastero\tn\n")
        self.assertEqual([r.phrase for r in rows], ["forastera", "Forastera"])
        with self.assertRaises(ValueError):
            self.read("forastera\tforastero\tn\nforastera\tforastero\tn\n")


class GateTest(unittest.TestCase):
    LIVE = {"forastero", "mi amigo"}

    def problems(self, rows: list[pf.Row], records: list[Record]) -> list[str]:
        found, stale = pf.check(rows, records, self.LIVE)
        return [p.kind for p in found] + ["stale"] * len(stale)

    def test_a_mapped_marker_in_a_female_twin_passes(self) -> None:
        self.assertEqual(self.problems([row("forastera", "forastero")],
                                       [line("10F", "Bienvenida, @forastera#.")]), [])

    def test_a_marker_in_a_line_that_tests_pcsex_1_passes(self) -> None:
        # A vanilla female-only line has no twin, but only she hears it.
        her = dict(line("10", "¿Andas perdida, @forastera#?"),
                   filters=[{"function": "PcSex", "comparison": "Equal", "value": {"data": 1}}])
        him = dict(her, filters=[{"function": "PcSex", "comparison": "Equal", "value": {"data": 0}}])
        self.assertEqual(self.problems([row("forastera", "forastero")], [her]), [])
        self.assertEqual(self.problems([row("forastera", "forastero")], [him]), ["not-twin"])

    def test_a_case_form_may_sit_in_a_line_anyone_hears(self) -> None:
        # DEC-0639: a capital the engine does not fold breaks the link for
        # every player, so the mark that restores it is not hers alone.
        live = {"órdenes", "forastero"}
        rows = [row("Órdenes", "órdenes")]
        found, stale = pf.check(rows, [line("10", "@Órdenes# del capitán.")], live)
        self.assertEqual((found, stale), ([], []))
        # A capital the engine folds needs no mark, so it earns no exception.
        found, _stale = pf.check([row("Forastero", "forastero")],
                                 [line("10", "@Forastero#, hola.")], live)
        self.assertEqual([p.kind for p in found], ["not-twin"])

    def test_a_row_must_spell_its_topic_as_the_engine_folds_it(self) -> None:
        found, _stale = pf.check([row("mandatos", "Órdenes")],
                                 [line("10F", "@mandatos#")], {"órdenes"})
        self.assertEqual([p.kind for p in found], ["dead"])

    def test_each_planted_defect_fails(self) -> None:
        good = row("forastera", "forastero")
        cases: dict[str, tuple[list[pf.Row], list[Record], list[str]]] = {
            "voice line": ([good], [line("10F", "¡@forastera#!", "Voice")], ["misplaced", "stale"]),
            "journal": ([good], [line("10F", "@forastera#", "Journal")], ["misplaced", "stale"]),
            "book": ([good], [{"type": "Book", "id": "b", "text": "@forastera#"}],
                     ["misplaced", "stale"]),
            "result script": ([good], [line("10F", "Hola.", script='Choice "@forastera#" 1')],
                              ["misplaced", "stale"]),
            "not a twin": ([good], [line("10", "Bienvenida, @forastera#.")], ["not-twin"]),
            "no row": ([], [line("10F", "@forastera#")], ["unmapped"]),
            "dead topic": ([row("forastera", "extranjero")], [line("10F", "@forastera#")], ["dead"]),
            "unused row": ([good, row("amiga", "mi amigo")], [line("10F", "@forastera#")], ["stale"]),
            "bad row": ([row("forastera", "forastero"), row("ő", "forastero")],
                        [line("10F", "@forastera#"), line("11F", "@ő#")], ["bad-row"]),
        }
        for name, (rows, records, want) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.problems(rows, records), want)


class MarkupTopicTest(unittest.TestCase):
    """A mod layer's topic links only by markup (DEC-0720): its marker
    belongs in any line the engine parses, and nowhere the marks show."""
    LIVE = {"bebida", "forastero"}
    MARKUP = {"bebida"}

    def problems(self, rows: list[pf.Row], records: list[Record]) -> list[str]:
        found, stale = pf.check(rows, records, self.LIVE, self.MARKUP)
        return [p.kind for p in found] + ["stale"] * len(stale)

    def test_its_id_in_any_a_to_z_case_needs_no_row_in_a_line_anyone_hears(self) -> None:
        records = [line("10", "Una @bebida#."), line("11", "@Bebida# fresca.", "Topic"),
                   line("12", "@Bebida# fresca.", "Persuasion")]
        self.assertEqual(self.problems([], records), [])

    def test_another_form_takes_a_row(self) -> None:
        self.assertEqual(self.problems([], [line("10", "Dos @bebidas#.")]),
                         ["not-twin", "unmapped"])
        self.assertEqual(self.problems([row("bebidas", "bebida")],
                                       [line("10", "Dos @bebidas#.")]), [])

    def test_a_journal_entry_may_carry_it_but_not_a_core_topics(self) -> None:
        self.assertEqual(self.problems([], [line("10", "Compré una @bebida#.", "Journal")]), [])
        self.assertEqual(self.problems([row("forastera", "forastero")],
                                       [line("10F", "@forastera#", "Journal")]),
                         ["misplaced", "stale"])
        name = dict(line("10", "La @bebida#", "Journal"), quest_state="Name")
        self.assertEqual(self.problems([], [name]), ["misplaced"])

    def test_a_voice_line_a_script_and_a_result_script_message_box_never_do(self) -> None:
        cases = {
            "voice line": line("10", "¡Una @bebida#!", "Voice"),
            "message box": line("10", "Hola.", "Topic",
                                script='MessageBox "Te da una @bebida#."'),
            "choice": line("10", "Hola.", "Topic", script='Choice "Una @bebida#" 1'),
            "script": {"type": "Script", "id": "s",
                       "text": 'Begin s\nMessageBox "Una @bebida#."\nEnd'},
            "book": {"type": "Book", "id": "b", "text": "Una @bebida#."},
        }
        for name, record in cases.items():
            with self.subTest(name):
                self.assertEqual(self.problems([], [record]), ["misplaced"])


class MainTest(unittest.TestCase):
    def test_main_reads_each_plugin_file_once_for_both_passes(self) -> None:
        # The topics and the marked lines come from one read of the tree.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tree = build(root, Declared("core", masters=["Morrowind"],
                                        plugins=[("Morrowind (es)", "Morrowind")]))
            write(tree.place("core", "phrase-forms"),
                  "# phrase\ttopic\tnote\nforastera\tforastero\tn\namiga\tamigo\tn\n")
            plugin = tree.plugin_dirs("core")[0]
            dialogue = [{"type": "Dialogue", "id": "forastero", "dialogue_type": "Topic"},
                        {"type": "Dialogue", "id": "Greeting 1", "dialogue_type": "Greeting"},
                        line("10F", "Bienvenida, @forastera#.")]
            write(plugin / "10_Dialogue" / "a.json", json.dumps(dialogue))
            write(plugin / "01_Book.json",
                  json.dumps([{"type": "Book", "id": "b", "text": "@forastera#"}]))
            out = io.StringIO()
            with layout.override(tree), contextlib.redirect_stdout(out):
                code = pf.main(["check"])
        self.assertEqual(code, 1)
        self.assertEqual(out.getvalue().splitlines(), [
            "phrase-forms: dead phrase-forms.tsv:3 -- amiga -> amigo: no live Spanish topic",
            "phrase-forms: misplaced Book b -- @forastera# where the engine shows the marks",
            "phrase-forms: stale phrase-forms.tsv:3 amiga -> amigo n",
            "phrase-forms: 2 problems, 1 stale (1 kept)"])


class MarkerTest(unittest.TestCase):
    def test_markers_parse_as_the_engine_does(self) -> None:
        text = "Hola, @forastera#. Un # suelto y una @ suelta."
        self.assertEqual(markers.explicit(text), [(6, 17, "forastera")])
        self.assertEqual(markers.shown(text), "Hola, forastera. Un # suelto y una @ suelta.")
        self.assertEqual(list(markers.segments("a@b#c")), [(0, "a"), (4, "c")])
        self.assertEqual(markers.standard_form("Forastera", {"Forastera": "forastero"}), "forastero")
        self.assertEqual(markers.standard_form("forastera", {"Forastera": "forastero"}), "forastera")


if __name__ == "__main__":
    unittest.main()
