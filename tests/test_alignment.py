"""Behavioral coverage for source provenance and field scope in alignment."""

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from support import ROOT  # noqa: E402,F401  (puts the tools on sys.path)


ALIGN = ROOT / "scripts" / "align.py"


class AlignmentTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.output = self.root / "aligned.tsv"
        self.candidates = self.root / "aligned.candidates.tsv"
        self.manifest = self.root / "layers.json"
        self.layers: list[dict[str, Any]] = []
        self.sources: list[Path] = []

    def write_json(self, relative: str, records: list[dict[str, Any]]) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        self.sources.append(path)
        return path

    def layer(self, name: str, parent: str | None, spanish: list[dict[str, Any]],
              english: list[dict[str, Any]] | None = None) -> Path:
        source = self.write_json(f"{name}/records.json", spanish)
        masters = []
        if english is not None:
            master = self.write_json(f"{name}.json", english)
            masters.append(master.name)
        layer = {"id": name, "parent": parent, "en": masters, "es": [name]}
        self.layers.append(layer)
        return source

    def run_alignment(self, legacy: bool = False) -> subprocess.CompletedProcess[str]:
        self.manifest.write_text(json.dumps({"version": 1, "layers": self.layers}),
                                 encoding="utf-8")
        before = {path: path.read_bytes() for path in self.sources}
        if legacy:
            arguments = ["--en", str(self.root / self.layers[0]["en"][0]),
                         "--es", str(self.root / self.layers[0]["es"][0])]
        else:
            arguments = ["--layers", str(self.manifest)]
        result = subprocess.run([sys.executable, str(ALIGN), str(self.output), *arguments],
                                capture_output=True, text=True)
        self.assertEqual({path: path.read_bytes() for path in self.sources}, before)
        return result

    def rows(self, legacy: bool = False) -> list[dict[str, Any]]:
        result = self.run_alignment(legacy)
        self.assertEqual(result.returncode, 0, result.stderr)
        with self.output.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            self.assertIsNotNone(reader.fieldnames)
            self.assertEqual((reader.fieldnames or [])[:7],
                             ["type", "id", "field", "en", "es", "match", "topic"])
            rows = list(reader)
        for row in rows:
            row["en_sources"] = json.loads(row["en_sources"])
            row["es_sources"] = json.loads(row["es_sources"])
        return rows

    def assert_rejected(self, diagnostic: str) -> None:
        self.output.write_text("existing aligned data\n", encoding="utf-8")
        self.candidates.write_text("existing candidates\n", encoding="utf-8")
        result = self.run_alignment()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(diagnostic, result.stderr)
        self.assertEqual(self.output.read_text(), "existing aligned data\n")
        self.assertEqual(self.candidates.read_text(), "existing candidates\n")

    @staticmethod
    def book(name: str = "Libro", text: str = "Texto", **extra: Any) -> dict[str, Any]:
        return {"type": "Book", "id": "book", "name": name, "text": text, **extra}

    @staticmethod
    def dialogue(topic: str, text: str, entry: str = "reused",
                 speaker: str = "speaker") -> list[dict[str, Any]]:
        return [{"type": "Dialogue", "id": topic, "dialogue_type": "Topic"},
                {"type": "DialogueInfo", "id": entry, "text": text,
                 "speaker_id": speaker}]

    def test_legacy_core_defaults_preserve_text_and_exact_source_paths(self) -> None:
        spanish = self.book(text="Line one\nLine two\t\\literal", _note="Keep me")
        source = self.layer("core", None, [spanish], [self.book("Book", "Text")])
        rows = self.rows(legacy=True)
        self.assertEqual(len(rows), 2)
        by_field = {r["field"]: r for r in rows}
        self.assertEqual(by_field["text"]["es"], "Line one\\nLine two\\t\\\\literal")
        for row in rows:
            self.assertEqual((row["layer"], row["scope"]), ("core", "core"))
            self.assertEqual(row["es_sources"], [str(source)])
            self.assertEqual(row["en_sources"], [str(self.root / "core.json")])

    def test_each_field_inherits_independently_and_unrelated_fields_do_not_change_scope(self) -> None:
        self.layer("core", None, [self.book(), {"type": "Book", "id": "partial", "name": "Titulo"}],
                   [self.book("Book", "Text"), {"type": "Book", "id": "partial",
                                               "name": "Title", "text": "New field"}])
        self.layer("child", "core", [self.book(text="Otro texto", weight=20),
                                    {"type": "Book", "id": "partial", "name": "Titulo",
                                     "text": "Campo nuevo"},
                                    {"type": "Book", "id": "new", "name": "Nuevo"}],
                   [{"type": "Book", "id": "new", "name": "New"}])
        scopes = {(r["id"], r["field"]): r["scope"] for r in self.rows()
                  if r["layer"] == "child"}
        self.assertEqual(scopes, {("book", "name"): "core", ("book", "text"): "child",
                                  ("partial", "name"): "core", ("partial", "text"): "child",
                                  ("new", "name"): "child"})

    def test_grandchild_uses_resolved_parent_scope_and_siblings_remain_independent(self) -> None:
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        self.layer("child", "core", [self.book(text="Otro texto")])
        self.layer("grandchild", "child", [self.book(text="Otro texto", weight=30)])
        self.layer("sibling", "core", [self.book(text="Otro texto")])
        self.layers.reverse()  # Declaration order is not ancestry.
        scopes = {(r["layer"], r["field"]): r["scope"] for r in self.rows()}
        self.assertEqual(scopes[("grandchild", "name")], "core")
        self.assertEqual(scopes[("grandchild", "text")], "child")
        self.assertEqual(scopes[("sibling", "text")], "sibling")
        self.assertEqual(scopes[("core", "text")], "core")

    def test_omitted_parent_record_still_resolves_for_grandchild(self) -> None:
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        self.layer("child", "core", [])
        self.layer("grandchild", "child", [self.book()])
        rows = [r for r in self.rows() if r["layer"] == "grandchild"]
        self.assertEqual(len(rows), 2)
        self.assertEqual({r["scope"] for r in rows}, {"core"})

    def test_reused_dialogue_ids_keep_topic_english_and_scope_separate(self) -> None:
        english = self.dialogue("First", "First English", speaker="one")
        english += self.dialogue("Second", "Second English", speaker="two")
        spanish = self.dialogue("First", "Primero", speaker="one")
        spanish += self.dialogue("Second", "Segundo", speaker="two")
        self.layer("core", None, spanish, english)
        self.layer("child", "core", self.dialogue("First", "Primero", speaker="one")
                   + self.dialogue("Second", "Cambiado", speaker="two"))
        rows = {(r["layer"], r["topic"]): r for r in self.rows()}
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[("child", "First")]["en"], "First English")
        self.assertEqual(rows[("child", "Second")]["en"], "Second English")
        self.assertEqual(rows[("child", "First")]["scope"], "core")
        self.assertEqual(rows[("child", "Second")]["scope"], "child")

    def test_regenerated_ids_fallback_stays_within_each_topic(self) -> None:
        english = self.dialogue("First", "First English", entry="original", speaker="one")
        english += self.dialogue("Second", "Second English", entry="original", speaker="two")
        spanish = self.dialogue("First", "Primero", speaker="one")
        spanish += self.dialogue("Second", "Segundo", speaker="two")
        self.layer("core", None, spanish, english)
        rows = {r["topic"]: r for r in self.rows()}
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows["First"]["en"], "First English")
        self.assertEqual(rows["Second"]["en"], "Second English")
        self.assertEqual({r["match"] for r in rows.values()}, {"topic+filters"})

    def test_child_english_override_uses_child_text_and_source_for_dialogue(self) -> None:
        self.layer("core", None, self.dialogue("First", "Primero"),
                   self.dialogue("First", "First English"))
        self.layer("child", "core", self.dialogue("First", "Cambiado"),
                   self.dialogue("First", "Updated English"))
        rows = {r["layer"]: r for r in self.rows()}
        self.assertEqual(rows["core"]["en"], "First English")
        self.assertEqual(rows["child"]["en"], "Updated English")
        self.assertEqual(rows["child"]["en_sources"], [str(self.root / "child.json")])

    def test_unclaimed_candidates_keep_english_from_their_own_topic(self) -> None:
        english = self.dialogue("First", "First anchor", entry="anchor-one")
        english += self.dialogue("First", "First unclaimed", speaker="unmatched")[1:]
        english += self.dialogue("Second", "Second anchor", entry="anchor-two")
        english += self.dialogue("Second", "Second unclaimed", speaker="unmatched")[1:]
        spanish = self.dialogue("First", "Primero", entry="anchor-one")
        spanish += self.dialogue("First", "Sin pareja", entry="new-one", speaker="different")[1:]
        spanish += self.dialogue("Second", "Segundo", entry="anchor-two")
        spanish += self.dialogue("Second", "Sin pareja", entry="new-two", speaker="different")[1:]
        self.layer("core", None, spanish, english)
        self.rows()
        with self.candidates.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        self.assertEqual({r["topic"].lower(): r["en"] for r in rows},
                         {"first": "First unclaimed", "second": "Second unclaimed"})

    @staticmethod
    def info(entry: str, text: str, sex: str, prev: str = "", nxt: str = "",
             **extra: Any) -> dict[str, Any]:
        return {"type": "DialogueInfo", "id": entry, "prev_id": prev, "next_id": nxt,
                "text": text, "speaker_id": "", "speaker_class": "Priest",
                "data": {"dialogue_type": "Topic", "speaker_sex": sex},
                "filters": [{"function": "VariableCompare", "id": "NoLore"}],
                "script_text": "", **extra}

    def sex_copy_layer(self, female: dict[str, Any]) -> None:
        topic = {"type": "Dialogue", "id": "my trade", "dialogue_type": "Topic"}
        english = [topic, self.info("orig", "I am a priest.", "Any", nxt="next"),
                   self.info("next", "I am a monk.", "Any", prev="orig")]
        spanish = [dict(topic, id="mi oficio"),
                   self.info("orig", "Soy sacerdote.", "Male", nxt="copy"), female,
                   self.info("next", "Soy monje.", "Any", prev="copy")]
        self.layer("core", None, spanish, english)

    def coverage_ids(self) -> set[str]:
        path = self.root / "aligned.coverage.tsv"
        with path.open(encoding="utf-8", newline="") as stream:
            return {r["id"] for r in csv.DictReader(stream, delimiter="\t")}

    def test_a_female_copy_translates_the_english_of_its_male_sibling(self) -> None:
        self.sex_copy_layer(self.info("copy", "Soy sacerdotisa.", "Female",
                                      prev="orig", nxt="next"))
        rows = {r["id"]: r for r in self.rows()}
        self.assertEqual(rows["copy"]["en"], "I am a priest.")
        self.assertEqual(rows["copy"]["match"], "sex-copy")
        self.assertEqual(rows["orig"]["match"], "id")
        self.assertEqual(self.coverage_ids(), set())

    def test_a_copy_that_differs_in_more_than_sex_or_place_has_no_english(self) -> None:
        cases = {
            "other filters": self.info("copy", "Soy sacerdotisa.", "Female", prev="orig",
                                       filters=[]),
            "other result": self.info("copy", "Soy sacerdotisa.", "Female", prev="orig",
                                      script_text="Journal x 10"),
            "same sex": self.info("copy", "Soy sacerdote.", "Male", prev="orig"),
            "no sex": self.info("copy", "Soy sacerdotisa.", "Any", prev="orig"),
            "not next in chain": self.info("copy", "Soy sacerdotisa.", "Female", prev="next"),
            "unchained": self.info("copy", "Soy sacerdotisa.", "Female"),
        }
        for name, female in cases.items():
            with self.subTest(name):
                self.layers, self.sources = [], []
                self.sex_copy_layer(female)
                ids = {r["id"] for r in self.rows()}
                self.assertNotIn("copy", ids)
                self.assertEqual(self.coverage_ids(), {"copy"})

    def test_conflicting_copies_survive_with_all_exact_source_locations(self) -> None:
        first = self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        same = self.write_json("copy/same.json", [self.book()])
        other = self.write_json("copy/other.json", [self.book(name="Otro libro")])
        self.layers[0]["es"].append("copy")
        rows = self.rows()
        names = {r["es"]: r for r in rows if r["field"] == "name"}
        self.assertEqual(set(names), {"Libro", "Otro libro"})
        self.assertEqual(set(names["Libro"]["es_sources"]), {str(first), str(same)})
        self.assertEqual(names["Otro libro"]["es_sources"], [str(other)])
        text_row = next(r for r in rows if r["field"] == "text")
        self.assertEqual(set(text_row["es_sources"]), {str(first), str(same), str(other)})

    def test_ambiguous_parent_field_fails_even_when_child_matches_one_copy(self) -> None:
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        self.write_json("core/conflict.json", [self.book(name="Otro libro")])
        self.layer("child", "core", [self.book()])
        self.assert_rejected("ambiguous parent field")

    def test_identical_parent_copies_are_unambiguous(self) -> None:
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        self.write_json("core/copy.json", [self.book()])
        self.layer("child", "core", [self.book()])
        rows = [r for r in self.rows() if r["layer"] == "child"]
        self.assertEqual(len(rows), 2)
        self.assertEqual({r["scope"] for r in rows}, {"core"})

    def test_invalid_parent_declarations_fail_without_replacing_outputs(self) -> None:
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        self.layer("child", "core", [])
        self.layer("grandchild", "child", [])
        original = json.loads(json.dumps(self.layers))
        for invalid, expected in [("missing", "missing parent"),
                                  (None, "only core"),
                                  ("grandchild", "cycle")]:
            with self.subTest(parent=invalid):
                self.layers = json.loads(json.dumps(original))
                self.layers[1]["parent"] = invalid
                self.assert_rejected(expected)
        self.layers = original
        del self.layers[1]["parent"]
        self.assert_rejected("parent explicitly")

    def test_missing_and_ambiguously_owned_inputs_are_rejected(self) -> None:
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        self.layer("child", "core", [])
        original = json.loads(json.dumps(self.layers))
        for side, paths, diagnostic in [("en", ["missing.json"], "missing en input"),
                                        ("es", ["missing"], "missing es input"),
                                        ("en", ["core.json"], "ambiguous source"),
                                        ("es", ["core"], "ambiguous source")]:
            with self.subTest(side=side, paths=paths):
                self.layers = json.loads(json.dumps(original))
                self.layers[1][side] = paths
                self.assert_rejected(diagnostic)
        self.layers = original
        nested = self.write_json("core/nested/other.json", [self.book()])
        self.layers[1]["es"] = [str(nested.parent)]
        self.assert_rejected("ambiguous source")


if __name__ == "__main__":
    unittest.main()
