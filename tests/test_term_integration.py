"""Public command integration: one store drives alignment and casing."""

import contextlib
import copy
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from typing import Any

from fixture_layers import Declared, build, checkout, write
from tools import layout
from tools.tree import align
from tools.edit import sentence_case
from tools.terms.term_store import Store


class TermIntegrationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.tree = build(self.root, Declared("core", masters=["Main"],
                                              plugins=[("spanish", "Main")]),
                          decisions="# Decisions\n\n## DEC-0018. A fixture decision\n")
        self.collection = self.tree.place("core", "terms")
        self.collection.parent.mkdir(parents=True)
        self.source = self.tree.plugin_dirs("core")[0]
        self.source.mkdir(parents=True)
        self.spanish = self.source / "items.json"
        self.english = self.tree.english("Main")
        self.english.parent.mkdir(parents=True)
        self.spanish.write_text(json.dumps([
            {"type": "Weapon", "id": "same", "name": "Espada Dorada", "_note": "keep"}
        ]), encoding="utf-8")
        self.english.write_text(json.dumps([
            {"type": "Weapon", "id": "same", "name": "Golden Sword"}
        ]), encoding="utf-8")
        # Raw JSON fixtures deliberately exercise the public validation boundary.
        term: dict[str, Any] = {
            "id": "golden-sword", "english": {"canonical": "Golden Sword",
                "aliases": [], "inflections": [], "sense": "An item."},
            "spanish": {"preferred": "Espada Dorada", "inflections": [],
                "alternatives": [], "unclassified": []},
            "matching": {"policy": "legacy-v1", "forward_english_forms": ["Golden Sword"],
                "forward_spanish_forms": ["Espada Dorada"]},
            "rationale": "Fixture choice.", "rejected": [{"form": "Hoja Dorada", "reason": "Fixture rejection."}],
            "decision_refs": [], "provenance": "missing",
            "reservations": [], "replacements": [{"old": "Sable", "new": "Espada Dorada",
                "reason": "Fixture rule.", "decision_refs": []}],
            "retired_replacements": [], "exceptions": [], "legacy_notes": ["Historical Casing"],
            "limitations": ["Fixture has no supporting historical decision."],
        }
        self.document: dict[str, Any] = {"version": 1, "terms": [term], "legacy_notes": []}
        self.write_store()

    def write_store(self) -> None:
        self.collection.write_text(json.dumps(self.document, ensure_ascii=False), encoding="utf-8")

    def test_alignment_reads_the_layer_declarations(self) -> None:
        output = self.root / "aligned.tsv"
        before = self.spanish.read_bytes()
        with contextlib.redirect_stderr(io.StringIO()):
            align.main(["align", str(output)], self.tree)
        from tools.tree.aligned import read_aligned
        with layout.override(self.tree):  # the table's sources are in this tree
            rows = list(read_aligned(output))
        self.assertEqual([(row["en"], row["es"], row["scope"]) for row in rows],
                         [("Golden Sword", "Espada Dorada", "core")])
        self.assertEqual(rows[0]["es_sources"], [str(self.spanish)])
        self.assertEqual(before, self.spanish.read_bytes())

    def test_casing_updates_current_forms_without_rewriting_history(self) -> None:
        before = self.collection.read_bytes()
        with contextlib.redirect_stdout(io.StringIO()), layout.override(self.tree):
            self.assertEqual(sentence_case.fix_terms(set(), set(), [], False, False), 1)
        self.assertEqual(before, self.collection.read_bytes())
        with contextlib.redirect_stdout(io.StringIO()), layout.override(self.tree):
            sentence_case.fix_terms(set(), set(), [], False, True)
        result = Store.load(self.tree).resolve()["golden-sword"].definition
        self.assertEqual(result["spanish"]["preferred"], "Espada dorada")
        self.assertEqual(result["matching"]["forward_spanish_forms"], ["Espada dorada"])
        self.assertEqual(result["replacements"][0]["new"], "Espada dorada")
        self.assertEqual(result["legacy_notes"], ["Historical Casing"])
        self.assertEqual(result["rejected"][0]["form"], "Hoja Dorada")
        self.assertEqual(json.loads(self.spanish.read_text())[0]["name"], "Espada Dorada")

    def test_mixed_corpus_alignment_and_lint_agree_on_field_scope(self) -> None:
        self.spanish.write_text(json.dumps([
            {"type": "Book", "id": "same", "name": "Wrong", "text": "Wrong"}
        ]), encoding="utf-8")
        self.english.write_text(json.dumps([
            {"type": "Book", "id": "same", "name": "Golden Sword", "text": "Golden Sword"},
            {"type": "Book", "id": "new", "name": "Golden Sword"}
        ]), encoding="utf-8")
        layout.write_layer(self.root, "mod", "core", [], [("child-spanish", "Main")])
        self.tree = layout.Tree(self.root)
        child_sources = self.tree.plugin_dirs("mod")[0]
        child_sources.mkdir(parents=True)
        child_source = child_sources / "books.json"
        child_source.write_text(json.dumps([
            {"type": "Book", "id": "same", "name": "Wrong", "text": "Different", "weight": 20},
            {"type": "Book", "id": "new", "name": "Different"}
        ]), encoding="utf-8")
        child = copy.deepcopy(self.document)
        definition = child["terms"][0]
        definition["spanish"]["preferred"] = "Hoja"
        definition["matching"]["forward_spanish_forms"] = ["Hoja"]
        definition["replacements"] = []
        definition["override"] = {"reason": "Fixture local choice.", "decision_refs": ["DEC-0018"]}
        path = self.tree.place("mod", "terms")
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(child), encoding="utf-8")
        before = (self.spanish.read_bytes(), child_source.read_bytes())
        output = self.root / "aligned.tsv"
        with contextlib.redirect_stderr(io.StringIO()):
            align.main(["align", str(output), "--layer", "mod"], self.tree)
        from tools.tree.aligned import read_aligned
        from tools.terms import glossary
        with layout.override(self.tree):  # the table's sources are in this tree
            report = glossary.analyze(Store.load(self.tree), list(read_aligned(output)))
        choices = {(item.row["layer"], item.row["id"], item.row["field"]):
                   (item.row["scope"], item.expected) for item in report.findings}
        self.assertEqual(choices, {
            ("core", "same", "name"): ("core", "Espada Dorada"),
            ("core", "same", "text"): ("core", "Espada Dorada"),
            ("mod", "same", "name"): ("core", "Espada Dorada"),
            ("mod", "same", "text"): ("mod", "Hoja"),
            ("mod", "new", "name"): ("mod", "Hoja"),
        })
        self.assertEqual(before, (self.spanish.read_bytes(), child_source.read_bytes()))

    def test_invalid_store_does_not_write_casing(self) -> None:
        self.document["terms"][0]["matching"]["policy"] = "context-regex"
        self.write_store()
        before = self.collection.read_bytes()
        with self.assertRaises(ValueError), layout.override(self.tree):
            sentence_case.fix_terms(set(), set(), [], False, True)
        self.assertEqual(before, self.collection.read_bytes())

    def test_an_invalid_layer_declaration_does_not_write_alignment(self) -> None:
        layout.write_layer(self.root, "mod", "missing", [], [])
        output = self.root / "aligned.tsv"
        output.write_text("keep previous output", encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(ValueError):
            align.main(["align", str(output)], layout.Tree(self.root))
        self.assertEqual(output.read_text(), "keep previous output")

    def test_casing_cli_respects_both_protected_record_lists(self) -> None:
        # The fixture's own lists, one record each; a third record no list
        # names shows the command would rewrite the others.
        write(self.tree.place("core", "spell-nofix"), "Book:nofix # deliberate\n")
        write(self.tree.place("core", "variety-keep"), "Book:kept # peninsular\n")
        write(self.tree.place("core", "proper-nouns"), "")  # no word is a name
        write(self.tree.place("core", "case-exceptions"), "")
        self.spanish.write_text(json.dumps([
            {"type": "Book", "id": identity, "name": "Espada Dorada", "_note": "keep"}
            for identity in ("nofix", "kept")]), encoding="utf-8")
        free = write(self.source / "free.json", json.dumps([
            {"type": "Book", "id": "free", "name": "Espada Dorada"}]))
        before = self.spanish.read_bytes()
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()), layout.override(self.tree):
            sentence_case.main(["sentence_case", "--apply", str(self.source)])
        self.assertEqual(before, self.spanish.read_bytes())
        self.assertEqual(json.loads(free.read_text(encoding="utf-8"))[0]["name"],
                         "Espada dorada")

    @unittest.skipUnless(shutil.which("just"), "just is required for the recipe integration test")
    def test_just_term_preserves_multiword_and_literal_shell_characters(self) -> None:
        # The recipe runs in a copy of the checkout around the fixture tree,
        # so the store it reads is the fixture's.
        checkout(self.root)
        for query, expected_status in (("Golden Sword", 0), ("literal; false", 1)):
            result = subprocess.run(["just", "term", query, "--json"], cwd=self.root,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, expected_status, result.stderr)
            payload = json.loads(result.stdout)
            if expected_status == 0:
                self.assertEqual(payload[0]["definition"]["english"]["canonical"], query)
            else:
                self.assertEqual(payload, [])


if __name__ == "__main__":
    unittest.main()
