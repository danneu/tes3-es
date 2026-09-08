"""Consumer behavior when aligned fields have topics and source copies."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import aligned
import ctx
import en
import glossary
import leismo
import topic_collisions
import typecheck


class ConsumersTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.tsv = self.root / "aligned.tsv"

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
        for reader in (glossary.read_aligned, typecheck.read_aligned,
                       leismo.read_aligned, topic_collisions.read_english):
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
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            ctx.main([str(self.tsv), "Book", "same", "--no-twins", "--src", str(plugin)])
        text = output.getvalue()
        self.assertLess(text.index("en: One"), text.index("es: Uno"))
        self.assertLess(text.index("es: Uno"), text.index("en: Two"))
        self.assertIn("scope: core", text)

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
            ctx.show_twins("same", "English", "Spanish", ctx.read_aligned(self.tsv),
                           None, str(self.tsv), "first")
        self.assertIn("same topic: second", output.getvalue())
        self.assertNotIn("topic: first", output.getvalue())

    def test_leismo_uses_the_exact_topic_and_copy(self) -> None:
        self.table([{"en": "him", "topic": "one", "es_sources": '["one.json"]'},
                    {"en": "her", "topic": "two"},
                    {"en": "them", "topic": "one", "es_sources": '["other.json"]'}])
        rows = leismo.read_aligned(self.tsv)
        self.assertEqual(leismo.english_for(rows, "DialogueInfo", "same", "text",
                                            "one", "one.json"), "him")
        self.assertEqual(leismo.english_for(rows, "DialogueInfo", "same", "text", "two"), "her")
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            leismo.english_for(rows, "DialogueInfo", "same", "text", "one")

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
        with patch.object(topic_collisions.spell, "hunspell", return_value=set()), \
                contextlib.redirect_stderr(io.StringIO()):
            result = topic_collisions.check(str(self.tsv), [str(plugin)], [str(english)],
                                           str(report), str(self.root / "none.tsv"))
        self.assertEqual(result, (1, 1))
        text = report.read_text()
        self.assertIn("Empire; Imperial province", text)
        self.assertIn("accidental", text)
        self.assertNotIn("\tfirst\t", text)
        self.assertNotIn("\tsecond\t", text)

    def test_glossary_fix_conflicts_fail_before_writes(self) -> None:
        terms = self.root / "glossary.tsv"
        terms.write_text("Ring\tAnillo\t\tdecision\n")
        plugin = self.root / "plugin"
        plugin.mkdir()
        source = plugin / "names.json"
        original = '[{"type":"Clothing","id":"same","name":"Wrong"}]'
        source.write_text(original)
        self.table([{"type": "Clothing", "field": "name", "en": "Ring", "es": "Wrong"},
                    {"type": "Clothing", "field": "name", "en": "Ring", "es": "Other"}])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            glossary.fix(str(terms), str(self.tsv), [str(plugin)])
        self.assertEqual(source.read_text(), original)

    def test_glossary_fix_reaches_identical_copies_only_in_named_sources(self) -> None:
        terms = self.root / "glossary.tsv"
        terms.write_text("Ring\tAnillo\t\tdecision\n")
        plugin = self.root / "plugin"
        plugin.mkdir()
        paths = [plugin / f"{name}.json" for name in ("one", "two", "other")]
        for path in paths:
            path.write_text('[{"type":"Clothing","id":"same","name":"Wrong","_note":"keep"}]')
        self.table([{"type": "Clothing", "field": "name", "en": "Ring", "es": "Wrong",
                     "es_sources": json.dumps([str(path)])} for path in paths[:2]])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            glossary.fix(str(terms), str(self.tsv), [str(plugin)], dry=True)
            self.assertEqual(json.loads(paths[0].read_text())[0]["name"], "Wrong")
            glossary.fix(str(terms), str(self.tsv), [str(plugin)])
        self.assertEqual([json.loads(path.read_text())[0]["name"] for path in paths],
                         ["Anillo", "Anillo", "Wrong"])
        self.assertEqual(json.loads(paths[0].read_text())[0]["_note"], "keep")


if __name__ == "__main__":
    unittest.main()
