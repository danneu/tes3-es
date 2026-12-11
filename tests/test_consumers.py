"""Consumer behavior when aligned fields have topics and source copies."""

import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from fixture_layers import Declared, build, checkout, write
from tools import layout
from tools.tree import aligned
from tools.edit import ctx
from tools.edit import en
from tools.links import topic_collisions
from tools.terms import typecheck


class ConsumersTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.tsv = self.root / "aligned.tsv"
        # The topic collision checks' registry: the test's own, empty. The
        # default is the repository's.
        self.registry = self.root / "topics.tsv"
        self.registry.write_text("", encoding="utf-8")

    def layers(self) -> layout.Tree:
        """A fixture tree for a command that reads its layers' tables, keep
        files and term stores: the real tree's are no input of a test."""
        tree = build(self.root / "checkout", Declared("core", masters=["Main"],
                                                      plugins=[("spanish", "Main")]),
                     decisions="# Decisions\n")
        write(tree.place("core", "terms"),
              json.dumps({"version": 1, "terms": [], "legacy_notes": []}))
        write(tree.english("Main"), "[]")
        return tree

    def table(self, rows: list[dict[str, str]]) -> None:
        header = "type id field en es match topic layer scope en_sources es_sources".split()
        lines = ["\t".join(header)]
        for changes in rows:
            row = dict(zip(header, ["DialogueInfo", "same", "text", "English", "Spanish",
                                    "id", "topic", "core", "core", "[]", "[]"]))
            row.update(changes)
            lines.append("\t".join(row[key] for key in header))
        self.tsv.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def test_en_exposes_every_conflicting_copy_and_scope(self) -> None:
        self.table([{"es": "First", "es_sources": '["first.json"]'},
                    {"es": "Second", "layer": "mod", "scope": "mod",
                     "es_sources": '["second.json"]'}])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            en.main(["en", str(self.tsv), "same"])
        for expected in ("First", "Second", "first.json", "second.json", "scope: mod"):
            self.assertIn(expected, output.getvalue())

    def test_legacy_core_input_still_reads(self) -> None:
        self.tsv.write_text("type\tid\tfield\ten\tes\nBook\tx\tname\tBook\tLibro\n")
        row = next(aligned.read_aligned(self.tsv, core_only=True))
        self.assertEqual(row["scope"], "core")

    def test_legacy_checkers_refuse_mod_rows(self) -> None:
        self.table([{"layer": "mod", "scope": "core"}])
        for reader in (typecheck.read_aligned, topic_collisions.read_english):
            with self.subTest(reader=reader.__module__):
                with self.assertRaisesRegex(ValueError, "non-core"):
                    list(reader(self.tsv))

    def test_ctx_english_is_selected_by_topic_and_source(self) -> None:
        self.table([{"en": "One", "topic": "first", "es_sources": '["one.json"]'},
                    {"en": "Two", "topic": "second"},
                    {"en": "Three", "topic": "first", "es_sources": '["three.json"]'}])
        lookup = ctx.english_lookup(ctx.read_aligned(self.tsv))
        self.assertEqual(lookup("same", "first", "one.json"), "One")
        self.assertEqual(lookup("same", "second"), "Two")
        self.assertEqual(lookup("same", "missing"), "")
        self.assertIn("ambiguous", lookup("same", "first"))

    @unittest.skipUnless(shutil.which('just'), 'just is required for the ctx recipe fixture')
    def test_ctx_recipe_preserves_quoted_ids_and_source_paths(self) -> None:
        # The recipe runs in a copy of the checkout around a fixture tree;
        # its default table is there, so it aligns nothing.
        tree = self.layers()
        repo = checkout(tree.root)
        default = tree.aligned("core")
        default.parent.mkdir(parents=True, exist_ok=True)
        default.write_text("", encoding="utf-8")
        plugin = self.root / 'plugin with spaces'
        plugin.mkdir()
        identifiers: list[str] = ['a spaced id', "reader's copy"]
        records: list[dict[str, str]] = [
            {'type': 'Book', 'id': identifier, 'name': 'Libro'} for identifier in identifiers]
        source = plugin / 'books.json'
        source.write_text(json.dumps(records))
        self.table([{'type': 'Book', 'id': identifier, 'field': 'name', 'topic': '',
                     'en': 'Book', 'es': 'Libro', 'es_sources': json.dumps([str(source)])}
                    for identifier in identifiers])
        for identifier in identifiers:
            with self.subTest(identifier=identifier):
                result = subprocess.run(
                    ['just', '--justfile', str(repo / 'justfile'),
                     'ctx', 'Book', identifier, '--full', '--no-twins', '--src', str(plugin),
                     '--aligned', str(self.tsv)],
                    cwd=repo, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('== Book:' + identifier, result.stdout)
                self.assertIn('en: Book', result.stdout)
                self.assertIn('es: Libro', result.stdout)

    def test_ctx_prints_each_copy_with_its_own_english(self) -> None:
        plugin = self.root / "plugin"
        plugin.mkdir()
        sources = []
        for name, spanish in (("first", "Uno"), ("second", "Dos")):
            path = plugin / (name + ".json")
            path.write_text(json.dumps([{"type": "Book", "id": "same", "name": spanish}]))
            sources.append(path)
        self.table([{"type": "Book", "field": "name", "topic": "", "en": "One",
                     "es": "Uno", "es_sources": json.dumps([str(sources[0])])},
                    {"type": "Book", "field": "name", "topic": "", "en": "Two",
                     "es": "Dos", "es_sources": json.dumps([str(sources[1])])}])
        english = self.root / "english.json"  # no master: the real dumps are never read
        english.write_text("[]")
        output = io.StringIO()
        with contextlib.redirect_stdout(output), layout.override(self.layers()):
            ctx.main(["Book", "same", "--aligned", str(self.tsv), "--no-twins", "--src", str(plugin),
                      "--english", str(english)])
        text = output.getvalue()
        self.assertLess(text.index("en: One"), text.index("es: Uno"))
        self.assertLess(text.index("es: Uno"), text.index("en: Two"))
        self.assertIn("scope: core", text)

    def test_ctx_finds_the_english_of_a_table_aligned_in_a_check_tree(self) -> None:
        # A table a check run wrote before TOOL-0797 names its sources in
        # that run's copy of the tree; ctx matches them to this tree's file.
        tree = self.layers()
        plugin = tree.root / "spanish"
        plugin.mkdir(exist_ok=True)
        path = plugin / "books.json"
        path.write_text(json.dumps([{"type": "Book", "id": "same", "name": "Uno"}]))
        elsewhere = f"/old/checkout/{layout.SNAPSHOTS}/core/{path.relative_to(tree.root)}"
        self.table([{"type": "Book", "field": "name", "topic": "", "en": "One",
                     "es": "Uno", "es_sources": json.dumps([elsewhere])}])
        english = self.root / "english.json"  # no master: the real dumps are never read
        english.write_text("[]")
        output = io.StringIO()
        with contextlib.redirect_stdout(output), layout.override(tree):
            ctx.main(["Book", "same", "--aligned", str(self.tsv), "--no-twins", "--src",
                      str(plugin), "--english", str(english)])
        self.assertIn("en: One", output.getvalue())
        self.assertNotIn("no English", output.getvalue())

    def test_ctx_prints_several_records_as_their_own_calls(self) -> None:
        plugin = self.root / "plugin"
        plugin.mkdir()
        (plugin / "books.json").write_text(json.dumps(
            [{"type": "Book", "id": one, "name": "Libro " + one} for one in ("a", "b")]))
        self.table([])
        english = self.root / "english.json"  # no master: the real dumps are never read
        english.write_text("[]")
        tree = self.layers()

        def shown(*what: str) -> tuple[int, str, str]:
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                    layout.override(tree):
                code = ctx.main([*what, "--aligned", str(self.tsv), "--no-twins",
                                 "--src", str(plugin), "--english", str(english)])
            return code, out.getvalue(), err.getvalue()
        a, b = shown("Book", "a")[1], shown("book", "B")[1]
        self.assertEqual(shown("Book", "b", "Book", "a"), (0, b + a, ""))
        self.assertEqual(shown("Book", "a", "Npc", "b", "Book", "b"),
                         (1, a + b, "ctx: no record matching Npc b in the plugins\n"
                          "ctx: read as the pairs Book a, Npc b, Book b; "
                          "quote an id that has spaces\n"))
        # An unquoted `Book "a spaced id"`.
        self.assertEqual(shown("Book", "a", "spaced", "id"),
                         (1, a, "ctx: no record matching spaced id in the plugins\n"
                          "ctx: read as the pairs Book a, spaced id; "
                          "quote an id that has spaces\n"))
        self.assertNotIn("read as", shown("Book", "none")[2])

    def test_ctx_candidates_label_layers_and_english_sources(self) -> None:
        sidecar = self.root / "aligned.candidates.tsv"
        sidecar.write_text(
            'topic\tid\tspeaker\ten\tlayer\ten_sources\n'
            'topic\tsame\tactor\tFirst\tcore\t["core.json"]\n'
            'topic\tsame\tactor\tSecond\tmod\t["mod.json"]\n')
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            ctx.candidates({"topic": "topic", "speaker": "actor"}, str(self.tsv))
        for expected in ("First", "Second", "layer: core", "layer: mod",
                         "en sources: core.json", "en sources: mod.json"):
            self.assertIn(expected, output.getvalue())

    def test_reused_id_remains_a_twin_in_another_topic(self) -> None:
        self.table([{"topic": "first"}, {"topic": "second"}])
        output = io.StringIO()
        previous = ctx.TWIN_CACHE
        ctx.TWIN_CACHE = str(self.root / "twins.json")
        self.addCleanup(setattr, ctx, "TWIN_CACHE", previous)
        with contextlib.redirect_stdout(output):
            ctx.show_twins("same", "English", "Spanish",
                           ctx.twin_index(str(self.tsv), ctx.read_aligned(self.tsv)),
                           "first")
        self.assertIn("same topic: second", output.getvalue())
        self.assertNotIn("topic: first", output.getvalue())

    def test_a_line_differing_only_in_format_is_a_format_twin(self) -> None:
        self.table([{"topic": "first", "en": "Hello, friend."},
                    {"topic": "second", "id": "other", "en": "Hello friend!", "es": "¡Hola!"},
                    {"topic": "third", "id": "third", "en": "Hello, friend."},
                    {"topic": "fourth", "id": "far", "en": "Goodbye, friend."}])
        output = io.StringIO()
        previous = ctx.TWIN_CACHE
        ctx.TWIN_CACHE = str(self.root / "twins.json")
        self.addCleanup(setattr, ctx, "TWIN_CACHE", previous)
        with contextlib.redirect_stdout(output):
            ctx.show_twins("same", "Hello, friend.", "Spanish",
                           ctx.twin_index(str(self.tsv), ctx.read_aligned(self.tsv)),
                           "first")
        text = output.getvalue()
        self.assertIn("twins: 1 other entries with the same English\n"
                      "  third topic: third layer: core scope: core  SAME\n", text)
        self.assertIn("format twins: 1 other entries whose English differs only in format\n"
                      "  other topic: second layer: core scope: core\n"
                      "    en: Hello friend!\n    es: ¡Hola!\n", text)
        self.assertNotIn("far", text)

    def test_topic_collisions_do_not_fall_back_to_another_topic(self) -> None:
        self.table([{"topic": "one", "en": "One"}, {"topic": "two", "en": "Two"}])
        by_topic, by_id = topic_collisions.read_english(self.tsv)
        self.assertEqual(by_topic[("same", "two")], "Two")
        self.assertNotIn("same", by_id)

    def test_topic_collisions_keep_all_english_origins_of_a_merged_topic(self) -> None:
        plugin = self.root / "plugin"
        plugin.mkdir()
        english = self.root / "english.json"
        english_records: list[dict[str, str]] = []
        for index, origin in enumerate(("Empire", "Imperial province", "EMPIRE")):
            rid = f"response{index}"
            english_records.extend([
                {"type": "Dialogue", "id": origin, "dialogue_type": "Topic"},
                {"type": "DialogueInfo", "id": rid, "text": f"{origin} response"}])
            (plugin / f"topic{index}.json").write_text(json.dumps([
                {"type": "Dialogue", "id": "imperio", "dialogue_type": "Topic"},
                {"type": "DialogueInfo", "id": rid, "text": "respuesta"}]))
        english.write_text(json.dumps(english_records))
        (plugin / "greeting.json").write_text(json.dumps([
            {"type": "Dialogue", "id": "Greeting", "dialogue_type": "Greeting"},
            *[{"type": "DialogueInfo", "id": rid, "text": "imperio"}
              for rid in ("first", "second", "accidental")]]))
        self.table([
            {"id": "first", "topic": "Greeting", "en": "The Empire", "es": "imperio"},
            {"id": "second", "topic": "Greeting", "en": "Imperial province", "es": "imperio"},
            {"id": "accidental", "topic": "Greeting", "en": "Travel now", "es": "imperio"}])
        topics = topic_collisions.scan_src([str(plugin)])[2]
        self.assertEqual(topic_collisions.english_ids([str(english)], topics)["imperio"],
                         ["Empire", "Imperial province"])
        report = self.root / "collisions.tsv"
        # A registry that pairs both English topics with "imperio".
        registry = self.registry
        registry.write_text("Morrowind\tTopic\tEmpire\timperio\t\n"
                            "Morrowind\tTopic\tImperial province\timperio\t\n", encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            result = topic_collisions.check(str(self.tsv), [str(plugin)], [str(english)],
                                           str(report), registry=str(registry))
        self.assertEqual(result, (1, 1))
        text = report.read_text()
        self.assertIn("Empire; Imperial province", text)
        self.assertIn("accidental", text)
        self.assertNotIn("\tfirst\t", text)
        self.assertNotIn("\tsecond\t", text)

    def test_topic_collisions_report_a_prefix_only_engine_link(self) -> None:
        """A topic id linked only as the prefix of a longer word is still
        reported: the engine (keywordsearch.cpp:36-64) checks nothing after
        a match, so "sanador" links inside "sanadora" the same as on its
        own. The old whole-word regex missed this case entirely."""
        plugin = self.root / "plugin"
        plugin.mkdir()
        english = self.root / "english.json"
        english.write_text(json.dumps([
            {"type": "Dialogue", "id": "sanador", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "resp", "text": "Healer response"}]))
        (plugin / "topic.json").write_text(json.dumps([
            {"type": "Dialogue", "id": "sanador", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "resp", "text": "respuesta"},
            {"type": "Dialogue", "id": "Greeting", "dialogue_type": "Greeting"},
            {"type": "DialogueInfo", "id": "g1", "text": "Ella es sanadora"}]))
        self.table([{"id": "g1", "topic": "Greeting", "en": "She helps travelers"}])
        report = self.root / "collisions.tsv"
        with contextlib.redirect_stderr(io.StringIO()):
            result = topic_collisions.check(str(self.tsv), [str(plugin)], [str(english)],
                                           str(report), registry=str(self.registry))
        self.assertEqual(result, (1, 1))
        self.assertIn("\tg1\t", report.read_text())

    def collide(self, topic_records: list[dict[str, str]],
                lines: list[dict[str, str]], en: dict[str, str]) -> str:
        """Run the check on one topic and a Greeting; return the report."""
        plugin = self.root / "plugin"
        plugin.mkdir()
        english = self.root / "english.json"
        english.write_text(json.dumps([
            {"type": "Dialogue", "id": topic_records[0]["id"], "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "resp", "text": "response"}]))
        (plugin / "topic.json").write_text(json.dumps([
            *topic_records,
            {"type": "Dialogue", "id": "Greeting", "dialogue_type": "Greeting"},
            *lines]))
        self.table([{"id": iid, "topic": "Greeting", "en": text}
                    for iid, text in en.items()])
        report = self.root / "collisions.tsv"
        with contextlib.redirect_stderr(io.StringIO()):
            topic_collisions.check(str(self.tsv), [str(plugin)], [str(english)],
                                   str(report), registry=str(self.registry))
        return report.read_text()

    def test_topic_collisions_check_ids_that_are_not_words(self) -> None:
        """`guar` is no Spanish word, but it prefixes "guarida"."""
        text = self.collide(
            [{"type": "Dialogue", "id": "guar", "dialogue_type": "Topic"},
             {"type": "DialogueInfo", "id": "resp", "text": "respuesta"}],
            [{"type": "DialogueInfo", "id": "g1", "text": "la guarida del lord"}],
            {"g1": "the lord's lair"})
        self.assertIn("\tg1\t", text)

    def test_topic_collisions_honour_the_cell_filter_by_prefix(self) -> None:
        """A cell filter matches as a prefix of the cell name
        (filter.cpp:196-203), so a line in another cell cannot link a topic
        answered only in the camp, and a line in a sub-cell can."""
        text = self.collide(
            [{"type": "Dialogue", "id": "guar", "dialogue_type": "Topic"},
             {"type": "DialogueInfo", "id": "resp", "text": "respuesta",
              "speaker_cell": "Campamento Urshilaku"}],
            [{"type": "DialogueInfo", "id": "far", "text": "la guarida",
              "speaker_cell": "Balmora"},
             {"type": "DialogueInfo", "id": "near", "text": "la guarida",
              "speaker_cell": "Campamento Urshilaku, Yurta"},
             {"type": "DialogueInfo", "id": "any", "text": "la guarida"}],
            {"far": "lair", "near": "lair", "any": "lair"})
        self.assertNotIn("\tfar\t", text)
        self.assertIn("\tnear\t", text)
        self.assertIn("\tany\t", text)

    def test_topic_collisions_require_a_leading_separator_not_trailing(self) -> None:
        """A match needs a separator (space, "(", ...) before it, per
        keywordsearch.cpp's `wordSeparators`; a keyword preceded by a
        letter or a comma is not a match, since neither is in that set."""
        plugin = self.root / "plugin"
        plugin.mkdir()
        english = self.root / "english.json"
        english.write_text(json.dumps([
            {"type": "Dialogue", "id": "guardia", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "resp", "text": "Guard response"}]))
        (plugin / "topic.json").write_text(json.dumps([
            {"type": "Dialogue", "id": "guardia", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "resp", "text": "respuesta"},
            {"type": "Dialogue", "id": "Greeting", "dialogue_type": "Greeting"},
            {"type": "DialogueInfo", "id": "letter", "text": "elguardia dice hola"},
            {"type": "DialogueInfo", "id": "comma", "text": "hola,guardia dice hola"},
            {"type": "DialogueInfo", "id": "space", "text": "hola guardia dice hola"},
            {"type": "DialogueInfo", "id": "paren", "text": "hola (guardia) dice hola"}]))
        self.table([
            {"id": "letter", "topic": "Greeting", "en": "First line"},
            {"id": "comma", "topic": "Greeting", "en": "Second line"},
            {"id": "space", "topic": "Greeting", "en": "Third line"},
            {"id": "paren", "topic": "Greeting", "en": "Fourth line"}])
        report = self.root / "collisions.tsv"
        with contextlib.redirect_stderr(io.StringIO()):
            topic_collisions.check(str(self.tsv), [str(plugin)], [str(english)],
                                   str(report), registry=str(self.registry))
        text = report.read_text()
        self.assertNotIn("\tletter\t", text)
        self.assertNotIn("\tcomma\t", text)
        self.assertIn("\tspace\t", text)
        self.assertIn("\tparen\t", text)

    def test_topic_collisions_skip_voice_lines(self) -> None:
        """A Voice line (Hello, Idle...) is only a subtitle message box
        (dialoguemanagerimp.cpp:655-656), so it links nothing; the same
        text in a Greeting does."""
        plugin = self.root / "plugin"
        plugin.mkdir()
        english = self.root / "english.json"
        english.write_text(json.dumps([
            {"type": "Dialogue", "id": "guar", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "resp", "text": "response"}]))
        (plugin / "topic.json").write_text(json.dumps([
            {"type": "Dialogue", "id": "guar", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "resp", "text": "respuesta"},
            {"type": "Dialogue", "id": "Hello", "dialogue_type": "Voice"},
            {"type": "DialogueInfo", "id": "bark", "text": "la guarida"},
            {"type": "Dialogue", "id": "Greeting", "dialogue_type": "Greeting"},
            {"type": "DialogueInfo", "id": "greet", "text": "la guarida"}]))
        self.table([{"id": "bark", "topic": "Hello", "en": "lair"},
                    {"id": "greet", "topic": "Greeting", "en": "lair"}])
        report = self.root / "collisions.tsv"
        with contextlib.redirect_stderr(io.StringIO()):
            topic_collisions.check(str(self.tsv), [str(plugin)], [str(english)],
                                   str(report), registry=str(self.registry))
        text = report.read_text()
        self.assertNotIn("\tbark\t", text)
        self.assertIn("\tgreet\t", text)

if __name__ == "__main__":
    unittest.main()
