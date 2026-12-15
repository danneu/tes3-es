"""The phrase-forms table: its .top file, and its gate going red on each defect."""
import contextlib
import io
import json
import tempfile
import unittest
from unittest import mock
from pathlib import Path
from typing import Any

from fixture_layers import Declared, build, write

from tools import layout
from tools.build.companions import companion_bytes
from tools.links import linkmap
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
    """One rule for every topic (plan
    docs/plans/impl/261210-2200-core-markup-links.md, C1): a marker belongs
    in a text the engine parses, and takes a row only for a form other than
    its id in some A to Z case."""
    LIVE = {"forastero", "mi amigo", "bebida"}

    def problems(self, rows: list[pf.Row], records: list[Record]) -> list[str]:
        found, stale = pf.check(rows, records, self.LIVE)
        return [p.kind for p in found] + ["stale"] * len(stale)

    def test_a_mapped_marker_passes_in_any_spoken_line(self) -> None:
        for iid in ("10F", "10"):
            with self.subTest(iid):
                self.assertEqual(self.problems([row("forastera", "forastero")],
                                               [line(iid, "Bienvenida, @forastera#.")]), [])

    def test_its_id_in_any_a_to_z_case_needs_no_row(self) -> None:
        records = [line("10", "Una @bebida#."), line("11", "@Forastero# fresco.", "Topic"),
                   line("12", "@BEBIDA# fresca.", "Persuasion")]
        self.assertEqual(self.problems([], records), [])
        self.assertEqual(self.problems([], [line("10", "Dos @bebidas#.")]), ["unmapped"])

    def test_a_case_form_takes_a_row(self) -> None:
        # DEC-0639: the engine folds A to Z only, so "Órdenes" names no topic.
        live = {"órdenes"}
        found, stale = pf.check([], [line("10", "@Órdenes# del capitán.")], live)
        self.assertEqual([p.kind for p in found], ["unmapped"])
        found, stale = pf.check([row("Órdenes", "órdenes")],
                                [line("10", "@Órdenes# del capitán.")], live)
        self.assertEqual((found, stale), ([], []))

    def test_a_pseudo_asterisk_marker_looks_up_its_variant_key(self) -> None:
        # OpenMW reads each trailing DEL byte as "*" for the lookup, so
        # `@recompensa\x7f#` takes the row "recompensa*", not "recompensa".
        live = {"recompensa", "premio"}
        text = "Tu @recompensa\x7f#."
        found, stale = pf.check([pf.Row("recompensa*", "premio", "n", "t", 1)],
                                [line("10", text)], live)
        self.assertEqual((found, stale), ([], []))
        found, _stale = pf.check([], [line("10", text)], live)
        self.assertEqual([p.kind for p in found], ["unmapped"])
        self.assertEqual(pf.used_forms([line("10", text)]), {"recompensa*": "DialogueInfo 10"})

    def test_a_journal_entry_may_carry_any_topics_marker_but_not_its_quest_name(self) -> None:
        self.assertEqual(self.problems([row("forastera", "forastero")],
                                       [line("10", "Una @forastera# me habló.", "Journal")]), [])
        self.assertEqual(self.problems([], [line("10", "Compré una @bebida#.", "Journal")]), [])
        name = dict(line("10", "La @bebida#", "Journal"), quest_state="Name")
        self.assertEqual(self.problems([], [name]), ["misplaced"])

    def test_a_row_must_spell_its_topic_as_the_engine_folds_it(self) -> None:
        found, _stale = pf.check([row("mandatos", "Órdenes")],
                                 [line("10F", "@mandatos#")], {"órdenes"})
        self.assertEqual([p.kind for p in found], ["dead"])

    def test_each_planted_defect_fails(self) -> None:
        good = row("forastera", "forastero")
        cases: dict[str, tuple[list[pf.Row], list[Record], list[str]]] = {
            "voice line": ([good], [line("10F", "¡@forastera#!", "Voice")], ["misplaced", "stale"]),
            "book": ([good], [{"type": "Book", "id": "b", "text": "@forastera#"}],
                     ["misplaced", "stale"]),
            "result script": ([good], [line("10F", "Hola.", script='Choice "@forastera#" 1')],
                              ["misplaced", "stale"]),
            "message box": ([], [line("10", "Hola.", "Topic",
                                      script='MessageBox "Te da una @bebida#."')], ["misplaced"]),
            "script": ([], [{"type": "Script", "id": "s",
                             "text": 'Begin s\nMessageBox "Una @bebida#."\nEnd'}], ["misplaced"]),
            "no row": ([], [line("10F", "@forastera#")], ["unmapped"]),
            "dead topic": ([row("forastera", "extranjero")], [line("10F", "@forastera#")], ["dead"]),
            "unused row": ([good, row("amiga", "mi amigo")], [line("10F", "@forastera#")], ["stale"]),
            "bad row": ([row("forastera", "forastero"), row("ő", "forastero")],
                        [line("10F", "@forastera#"), line("11F", "@ő#")], ["bad-row"]),
        }
        for name, (rows, records, want) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.problems(rows, records), want)


class ResolutionTest(unittest.TestCase):
    """The marker-resolution gate (the plan's I3, PO4): every marker opens
    the topic its own game gives it in every supported load order."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.tree = build(root, Declared("core", masters=["Morrowind"],
                                         plugins=[("Morrowind (es)", "Morrowind")]),
                          Declared("pfp", parent="core", mod="PfP.esp"),
                          Declared("td", parent="core", mod="TD.esm"),
                          Declared("tr", parent="td", mod="TR.esm"))
        self.enterContext(layout.override(self.tree))

    def table(self, layer: str, *rows: str) -> None:
        write(self.tree.place(layer, "phrase-forms"),
              "# phrase\ttopic\tnote\n" + "".join(f"{r}\tn\n" for r in rows))

    def found(self, layer: str, *forms: str) -> list[str]:
        return [f"{p.kind} {p.where}" for p in
                pf.resolution_problems(layer, {form: f"line {form}" for form in forms})]

    def test_the_orders_are_each_game_and_each_install(self) -> None:
        self.assertEqual(pf.orders(self.tree), [
            ("core",), ("core", "pfp"), ("core", "td"), ("core", "td", "tr"),
            ("core", "pfp", "td", "tr")])

    def test_a_direct_marker_another_layers_row_maps_away_fails(self) -> None:
        # Core's @plan# opens "plan" in core's game, but with PfP loaded
        # PfP's row maps the form first.
        self.table("pfp", "plan\totro plan")
        self.assertEqual(self.found("core", "plan"), ["misresolved line plan"])
        self.assertEqual(self.found("tr", "plan"), ["misresolved line plan"])
        self.assertEqual(self.found("pfp", "plan"), [])

    def test_identical_repeated_rows_pass_and_a_conflicting_one_fails(self) -> None:
        self.table("pfp", "forastera\tforastero")
        self.table("tr", "forastera\tforastero")
        self.assertEqual(self.found("tr", "forastera"), [])
        self.assertEqual(self.found("pfp", "forastera"), [])
        self.table("tr", "forastera\textranjero")
        self.assertEqual(self.found("tr", "forastera"),
                         ["misresolved line forastera",
                          "conflict phrase-forms.tsv:2"])
        self.assertEqual(self.found("pfp"), ["conflict phrase-forms.tsv:2"])
        self.assertEqual(self.found("core"), [])


    def test_a_variant_key_is_gated_like_a_plain_form(self) -> None:
        self.table("tr", "recompensa*\tpremio")
        used = pf.used_forms([line("10", "Tu @recompensa\x7f#.")])
        self.assertEqual(pf.resolution_problems("tr", used), [])
        # With PfP installed before TR, PfP's row for the key wins.
        self.table("pfp", "recompensa*\tbotín")
        self.assertEqual([p.kind for p in pf.resolution_problems("tr", used)],
                         ["misresolved", "conflict"])

    def test_a_marker_for_an_absent_topic_still_opens_one_id_in_every_order(self) -> None:
        # B+: core's @Bal Ur# names PfP's topic; with core alone no row
        # maps it, so it shows plain. A row that maps it elsewhere in an
        # order with PfP still fails.
        self.assertEqual(self.found("core", "bal ur"), [])
        self.table("td", "bal ur\tbalur")
        self.assertEqual(self.found("core", "bal ur"), ["misresolved line bal ur"])


class ConditionalTest(unittest.TestCase):
    """B+ (the plan's I3): a marker may name nothing in the layer's game only
    for a topic a layer loaded above declares the line links, in an order
    that defines the topic."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.tree = build(root, Declared("core", masters=["Morrowind"],
                                         plugins=[("Morrowind (es)", "Morrowind")]),
                          Declared("pfp", parent="core", mod="PfP.esp"),
                          Declared("td", parent="core", mod="TD.esm"),
                          Declared("tr", parent="td", mod="TR.esm"))
        self.enterContext(layout.override(self.tree))
        self.topics = {"core": set(), "pfp": {"bal ur"}, "td": set(), "tr": {"guar de carga"}}
        self.real_defined = pf.defined_topics
        self.enterContext(mock.patch.object(
            pf, "defined_topics", lambda layer, _layout: self.topics[layer]))

    def links(self, layer: str, *rows: str) -> None:
        write(self.tree.place(layer, "links"),
              "# kind\tid\tdialogue\ttopic\tcount\tnote\n"
              + "".join(f"{r}\t\tn\n" for r in rows))

    def test_a_child_link_row_to_a_topic_it_defines_counts(self) -> None:
        self.links("pfp", "link\t10\t\tBal Ur", "link\t11\t\tBal Urr", "en-drop\t12\t\tBal Ur")
        self.links("tr", "link\t20\t\tguar de carga", "link\t21\t\tbebida")

        def found(layer: str, live: set[str]) -> set[tuple[str, str]]:
            return {(r.id, r.topic) for r in pf.conditional_targets(layer, live)}
        self.assertEqual(found("core", {"bebida"}),
                         {("10", "Bal Ur"), ("20", "guar de carga")})
        # TR's game reads core's lines too, and PfP loads with it in the
        # install; the rows of a layer's own game are never conditional.
        self.assertEqual(found("tr", {"bebida", "guar de carga"}), {("10", "Bal Ur")})
        self.assertEqual(found("pfp", {"bebida", "bal ur"}), {("20", "guar de carga")})

    def test_a_male_lines_row_excuses_the_copies_its_game_gives_it_and_no_other_line(
            self) -> None:
        """A twin, or any copy, reads the rows of the line the game's owners
        name (linkmap.py#line_owners), as `linkmap check` reads them; a line
        that only looks like a twin by its id gets none."""
        self.links("tr", "link\t30\t\tguar de carga")
        rows = pf.conditional_targets("core", set())
        declared = pf.Declared(rows, {("30f", "t"): "30", ("30w", "t"): "30"})
        records = [{"type": "Dialogue", "id": "t"},
                   *(line(iid, "Un @guar de carga#.", "Topic") for iid in ("30F", "30W", "31F"))]
        found, _stale = pf.check([], records, set(), declared)
        self.assertEqual([(p.kind, p.where) for p in found], [("unmapped", "DialogueInfo 31F")])
        found, _stale = pf.check([], records[:2], set(), pf.Declared(rows, {}))
        self.assertEqual([p.kind for p in found], ["unmapped"])

    def test_a_row_naming_a_dialogue_declares_only_that_copy_of_a_reused_id(self) -> None:
        """G7: linkmap applies a row with a `dialogue` only to the line of
        that topic (linkmap.py#Manifest.for_line), as core's reused id
        292531804432634565 has a TR row for one of its two dialogues."""
        self.links("tr", "link\t70\tunirte\tguar de carga", "link\t71\t\tguar de carga")
        declared = pf.Declared(pf.conditional_targets("core", set()), {})
        records = [{"type": "Dialogue", "id": "Unirte"},
                   line("70", "Un @guar de carga#.", "Topic"),
                   line("71", "Un @guar de carga#.", "Topic"),
                   {"type": "Dialogue", "id": "otro"},
                   line("70", "Un @guar de carga#.", "Topic"),
                   line("71", "Un @guar de carga#.", "Topic")]
        found, _stale = pf.check([], records, set(), declared)
        # Only the other dialogue's copy of 70 is unmapped; 71's row names
        # no dialogue, so it declares every copy.
        self.assertEqual([(p.kind, p.where) for p in found], [("unmapped", "DialogueInfo 70")])
        self.assertTrue(declared.topics("70", "UNIRTE"))
        self.assertFalse(declared.topics("70", "otro"))
        self.assertEqual(declared.topics("71", "otro"), {"guar de carga"})
        # A caller that does not know the dialogue gets every row of the id.
        self.assertEqual(declared.topics("70", None), {"guar de carga"})

    def test_a_row_of_the_game_with_a_layer_declares_its_line(self) -> None:
        """TOOL-0885: PfP's line 40 marks TR's "bebida", which links only
        with TR loaded (owner, 2026-12-15). TR's `+pfp:40` row declares it
        for the gate, which judges every supported order; and linkmap's own
        games hand the marker to the game that applies the row
        (`linkmap.declared_elsewhere`)."""
        self.links("tr", "link\t+pfp:40\t\tbebida", "link\t41\t\tbebida")
        self.topics["tr"] = {"bebida"}
        declared = pf.Declared(pf.conditional_targets("pfp", set()), {})
        found, _stale = pf.check([], [{"type": "Dialogue", "id": "t"},
                                      line("40", "Un @bebida#.", "Topic")], set(), declared)
        self.assertEqual(found, [])
        self.assertEqual(declared.topics("40", "t"), {"bebida"})
        self.assertEqual(linkmap.declared_elsewhere("pfp"),
                         {("40", "", "bebida"), ("41", "", "bebida")})
        # TR's own game reads its plain row, so only the scoped one is
        # another game's there.
        self.assertEqual(linkmap.declared_elsewhere("tr"), {("40", "", "bebida")})
        # A row's dialogue goes with it (Codex's review of 8ff83249).
        self.links("tr", "link\t+pfp:40\tUnirte\tbebida")
        self.assertEqual(linkmap.declared_elsewhere("tr"), {("40", "unirte", "bebida")})
        # TR's own line 50 marks PfP's "Bal Ur" under TR's own `+pfp:` row.
        self.links("tr", "link\t+pfp:50\t\tBal Ur", "link\t51\t\tBal Ur")
        self.assertEqual({(r.id, r.topic) for r in pf.conditional_targets("tr", set())},
                         {("+pfp:50", "Bal Ur")})

    def test_a_row_of_the_game_with_a_layer_needs_an_order_that_loads_it(self) -> None:
        """Codex's review of 8ff83249: a `+pfp:` row declares its line only
        in an order that loads PfP. Here no supported order loads PfP with
        TR, so TR's row excuses nothing, though core's game with TR defines
        its topic."""
        self.links("tr", "link\t+pfp:40\t\tguar de carga")
        orders = [("core",), ("core", "pfp"), ("core", "td"), ("core", "td", "tr")]
        with mock.patch.object(pf, "orders", lambda _layout: orders):
            self.assertEqual(pf.conditional_targets("core", set()), [])
        self.assertEqual([r.id for r in pf.conditional_targets("core", set())], ["+pfp:40"])

    def test_the_gate_excuses_only_that_line_and_that_topic(self) -> None:
        declared = pf.Declared([linkmap.Row("link", "10", "", "Bal Ur", "", "")], {})
        live = {"bebida"}
        ok, _stale = pf.check([], [line("10", "Las ruinas de @Bal Ur#.", "Topic")],
                              live, declared)
        self.assertEqual(ok, [])
        for name, record in {
                "other line": line("11", "Las ruinas de @Bal Ur#.", "Topic"),
                "typo": line("10", "Las ruinas de @Bal Urr#.", "Topic")}.items():
            with self.subTest(name):
                found, _stale = pf.check([], [record], live, declared)
                self.assertEqual([p.kind for p in found], ["unmapped"])
        # An alias row for the topic is not dead; one for a typo is.
        found, stale = pf.check([row("Bal Ur\x7f", "bal ur")], [], live, declared)
        self.assertEqual(([p.kind for p in found], len(stale)), ([], 1))
        found, _stale = pf.check([row("balur", "bal urr")], [], live, declared)
        self.assertEqual([p.kind for p in found], ["dead"])
        # An alias marker is held to its line as a direct one is.
        alias = [row("ruinas", "bal ur")]
        ok, _stale = pf.check(alias, [line("10", "Las @ruinas#.", "Topic")], live, declared)
        self.assertEqual(ok, [])
        found, _stale = pf.check(alias, [line("11", "Las @ruinas#.", "Topic")],
                                 live, declared)
        self.assertEqual([p.kind for p in found], ["unmapped"])

    def test_a_topic_the_layer_deletes_is_not_defined(self) -> None:
        self.enterContext(mock.patch.object(pf, "defined_topics", self.real_defined))
        plugin = self.tree.plugin_dirs("core")[0]
        write(plugin / "10_Dialogue" / "a.json", json.dumps([
            {"type": "Dialogue", "id": "Bal Ur", "dialogue_type": "Topic"},
            {"type": "Dialogue", "id": "Vas", "dialogue_type": "Topic", "flags": "DELETED"}]))
        self.assertEqual(pf.defined_topics("core", self.tree), {"bal ur"})
        # A later file's deletion removes it, as the store does.
        write(plugin / "11_Dialogue" / "b.json", json.dumps([
            {"type": "Dialogue", "id": "Bal Ur", "dialogue_type": "Topic", "flags": "DELETED"}]))
        self.assertEqual(pf.defined_topics("core", self.tree), set())
        # So does a later header of another type.
        write(plugin / "11_Dialogue" / "b.json", json.dumps([
            {"type": "Dialogue", "id": "Bal Ur", "dialogue_type": "Journal"}]))
        self.assertEqual(pf.defined_topics("core", self.tree), set())


class MarkupTopicTest(unittest.TestCase):
    """A marker never belongs where the engine shows the marks, whatever
    layer its topic is from."""

    def test_a_voice_line_a_script_and_a_result_script_message_box_never_do(self) -> None:
        cases = {
            "voice line": line("10", "¡Una @bebida#!", "Voice"),
            "choice": line("10", "Hola.", "Topic", script='Choice "Una @bebida#" 1'),
            "book": {"type": "Book", "id": "b", "text": "Una @bebida#."},
        }
        for name, record in cases.items():
            with self.subTest(name):
                found, _stale = pf.check([], [record], {"bebida"})
                self.assertEqual([p.kind for p in found], ["misplaced"])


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

    def test_pseudo_asterisks_are_hidden_and_read_as_stars(self) -> None:
        text = "Un @premio\x7f\x7f# y @a\x7fb#."
        self.assertEqual(markers.shown(text), "Un premio y a\x7fb.")
        self.assertEqual(markers.name("premio\x7f\x7f"), "premio")
        self.assertEqual(markers.lookup_key("premio\x7f\x7f"), "premio**")
        self.assertEqual(markers.lookup_key("\x7f"), "*")
        self.assertEqual(markers.standard_form("premio\x7f", {"premio*": "botín"}), "botín")
        self.assertEqual(markers.standard_form("premio\x7f", {"premio": "botín"}), "premio*")


if __name__ == "__main__":
    unittest.main()
