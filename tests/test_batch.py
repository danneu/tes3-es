"""Behavioral coverage for the core reviewed-batch identity boundary."""

import contextlib
from collections.abc import Mapping, Sequence
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import batch


class BatchIdentityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "core"
        self.source.mkdir()
        self.lexicon = self.root / "lexicon.tsv"
        self.lexicon.write_text("pattern\tnote\treplacement\n", encoding="utf-8")
        self.skip = self.root / "skip.txt"
        self.skip.write_text("", encoding="utf-8")
        self.report = self.root / "report.tsv"
        self.report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                               "DialogueInfo\treused\ttext\tprose\t\t\n",
                               encoding="utf-8")
        self.aligned = self.root / "aligned.tsv"
        self.output = self.root / "batch.json"

    def write_records(self, name: str, records: Sequence[Mapping[str, object]]) -> Path:
        path = self.source / name
        path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        return path

    def write_alignment(self, rows: Sequence[Sequence[str]], provenance: bool = False) -> None:
        header = "type\tid\tfield\ten\tes\tmatch\ttopic"
        if provenance:
            header += "\tlayer\tscope\ten_sources\tes_sources"
        self.aligned.write_text(header + "\n" + "\n".join("\t".join(row) for row in rows)
                                + "\n", encoding="utf-8")

    def run_batch(self, *arguments: str | Path) -> tuple[int, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = batch.main(list(map(str, arguments)))
        return result, stdout.getvalue() + stderr.getvalue()

    def extract(self) -> tuple[int, str]:
        return self.run_batch("extract", self.report, self.output, self.source,
                              "--aligned", self.aligned, "--lexicon", self.lexicon,
                              "--skip", self.skip)

    def apply(self, items: Sequence[Mapping[str, object]], *options: str) -> tuple[int, str]:
        self.output.write_text(json.dumps(items), encoding="utf-8")
        return self.run_batch("apply", self.output, self.source,
                              "--lexicon", self.lexicon, *options)

    @staticmethod
    def dialogue(topic: str, text: str, **extra: str) -> list[dict[str, str]]:
        return [{"type": "Dialogue", "id": topic, "dialogue_type": "Topic"},
                {"type": "DialogueInfo", "id": "reused", "text": text, **extra}]

    def test_extraction_keeps_same_id_twins_separate_by_topic(self) -> None:
        self.write_records("topics.json", self.dialogue("First", "Primero.")
                           + self.dialogue("Second", "Segundo."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "Same English.", "Primero.", "id", "first"],
            ["DialogueInfo", "reused", "text", "Same English.", "Segundo.", "id", "second"],
        ])
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        items = json.loads(self.output.read_text())
        self.assertEqual(len(items), 2)
        by_topic = {item["meta"]["topic"]: item for item in items}
        self.assertEqual(by_topic["First"]["en"], "Same English.")
        self.assertEqual(by_topic["First"]["twins"],
                         [{"id": "reused", "topic": "second", "es": "Segundo."}])
        self.assertEqual(by_topic["Second"]["twins"],
                         [{"id": "reused", "topic": "first", "es": "Primero."}])

    def test_application_changes_only_selected_topic_in_every_copy(self) -> None:
        records = self.dialogue("First", "Primero.", _note="Keep this note")
        first = self.write_records("topics.json", records + self.dialogue("Second", "Segundo."))
        second = self.write_records("copy.json", records)
        item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                "es_new": "Nuevo.", "meta": {"topic": "first", "layer": "core", "scope": "core"}}
        before = first.read_bytes(), second.read_bytes()
        result, output = self.apply([item], "--dry-run")
        self.assertEqual(result, 0, output)
        self.assertEqual((first.read_bytes(), second.read_bytes()), before)
        result, output = self.apply([item])
        self.assertEqual(result, 0, output)
        self.assertEqual([r["text"] for r in json.loads(first.read_text()) if r["type"] == "DialogueInfo"],
                         ["Nuevo.", "Segundo."])
        self.assertEqual(json.loads(second.read_text())[1]["text"], "Nuevo.")
        self.assertEqual(json.loads(first.read_text())[1]["_note"], "Keep this note")

    def test_ambiguous_target_refuses_entire_batch_even_with_force(self) -> None:
        path = self.write_records("topics.json", self.dialogue("First", "Primero.")
                                  + self.dialogue("Second", "Segundo."))
        before = path.read_bytes()
        base = {"type": "DialogueInfo", "id": "reused", "field": "text", "es_new": "Nuevo."}
        result, output = self.apply([{**base, "meta": {"topic": "First"}}, base], "--force")
        self.assertEqual(result, 1, output)
        self.assertIn("meta.topic", output)
        self.assertEqual(path.read_bytes(), before)

    def test_conflicting_english_copies_are_not_arbitrarily_selected(self) -> None:
        self.write_records("topic.json", self.dialogue("First", "Primero."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "One.", "Primero.", "id", "first"],
            ["DialogueInfo", "reused", "text", "Another.", "Primero.", "id", "first"],
        ])
        result, output = self.extract()
        self.assertEqual(result, 1, output)
        self.assertIn("conflicting English", output)
        self.assertFalse(self.output.exists())

    def test_core_provenance_keeps_disagreeing_spanish_copies_visible(self) -> None:
        first = self.write_records("first.json", self.dialogue("First", "Uno."))
        second = self.write_records("second.json", self.dialogue("First", "Dos."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "Same English.", text, "id", "first",
             "core", "core", '["master.json"]', json.dumps([str(path)])]
            for text, path in (("Uno.", first), ("Dos.", second))
        ], provenance=True)
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        items = json.loads(self.output.read_text())
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["en"], "Same English.")
        self.assertEqual(items[0]["meta"]["copies"], 2)
        self.assertTrue(items[0]["meta"]["copies_disagree"])
        self.assertEqual(set(items[0]["meta"]["copy_texts"]), {"Uno.", "Dos."})

    def test_matching_first_copy_does_not_skip_changes_to_other_copies(self) -> None:
        first = self.write_records("first.json", self.dialogue("First", "Nuevo."))
        second = self.write_records("second.json", self.dialogue("First", "Anterior."))
        item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                "es_new": "Nuevo.", "meta": {"topic": "first"}}
        result, output = self.apply([item])
        self.assertEqual(result, 0, output)
        self.assertEqual(json.loads(first.read_text())[1]["text"], "Nuevo.")
        self.assertEqual(json.loads(second.read_text())[1]["text"], "Nuevo.")

    def test_matching_copy_does_not_bypass_checks_on_copy_that_changes(self) -> None:
        first = self.write_records("first.json", self.dialogue("First", "Nuevo."))
        second = self.write_records("second.json", self.dialogue("First", "Anterior %PCName."))
        before = first.read_bytes(), second.read_bytes()
        item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                "es_new": "Nuevo.", "meta": {"topic": "first"}}
        result, output = self.apply([item])
        self.assertEqual(result, 1, output)
        self.assertIn("placeholders changed", output)
        self.assertEqual((first.read_bytes(), second.read_bytes()), before)

    def test_missing_topic_alignment_never_borrows_another_topic(self) -> None:
        self.write_records("topic.json", self.dialogue("First", "Primero."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "Wrong topic.", "Segundo.", "id", "second"],
        ])
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        self.assertEqual(json.loads(self.output.read_text())[0]["en"], "")

    def test_non_core_alignment_and_items_fail_closed(self) -> None:
        path = self.write_records("topic.json", self.dialogue("First", "Primero."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "One.", "Primero.", "id", "first",
             "core", "core", '["master.json"]', '["core/topic.json"]'],
            ["DialogueInfo", "reused", "text", "Two.", "Primero.", "id", "first",
             "mod", "core", '["mod.json"]', '["mod/topic.json"]'],
        ], provenance=True)
        result, output = self.extract()
        self.assertEqual(result, 1, output)
        self.assertFalse(self.output.exists())
        before = path.read_bytes()
        for meta in ({"layer": "mod"}, {"scope": "mod"}):
            result, output = self.apply([{"type": "DialogueInfo", "id": "reused", "field": "text",
                                         "es_new": "Nuevo.", "meta": {"topic": "first", **meta}}],
                                        "--force")
            self.assertEqual(result, 1, output)
            self.assertIn("only core batches", output)
            self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
