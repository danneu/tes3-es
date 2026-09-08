"""Behavioral audit of the frozen legacy migration, without game-data writes."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from migrate_terms import FILES, fold, inventory, migrate
from term_store import Store

REPO = Path(__file__).resolve().parents[1]


class MigrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.legacy = self.root / "legacy"
        self.legacy.mkdir()
        for name in FILES:
            (self.legacy / name).write_text("# Fixture provenance note.\n", encoding="utf-8")
        self.aligned = self.root / "aligned.tsv"
        self.rows: list[dict[str, str]] = []

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write_rows(self) -> None:
        fields = ["type", "id", "field", "en", "es", "topic"]
        with self.aligned.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fields, delimiter="\t")
            writer.writeheader()
            writer.writerows(self.rows)

    def seed(self, english: str = "Hide", spanish: str = "Ocultarse",
             variants: str = "Piel|Pieles", note: str = "Spell and animal-skin noun.") -> None:
        (self.legacy / "glossary.tsv").write_text(
            f"# Original note\n{english}\t{spanish}\t{variants}\t{note}\n", encoding="utf-8")
        self.write_rows()

    def test_every_line_form_and_note_is_reconciled_and_inputs_unchanged(self) -> None:
        self.seed()
        before = {p: p.read_bytes() for p in [*self.legacy.iterdir(), self.aligned]}
        collection, report = migrate(self.legacy, self.aligned)
        self.assertEqual(len(report["ledger"]), len(inventory(self.legacy)))
        self.assertEqual(report["ledger"][1]["accepted_forms"], ["Ocultarse", "Piel", "Pieles"])
        term = collection["terms"][0]
        self.assertIn("Spell and animal-skin noun.", term["legacy_notes"])
        self.assertTrue(any("sense separation" in note for note in term["limitations"]))
        self.assertTrue(any("# Original note" in note for note in collection["legacy_notes"]))
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_stale_allowance_still_gets_exact_topic(self) -> None:
        self.rows = [{"type": "DialogueInfo", "id": "1", "field": "text",
                      "en": "No trigger now", "es": "Sin motivo", "topic": "unique"}]
        self.seed()
        (self.legacy / "prose-ok.tsv").write_text(
            "DialogueInfo\t1\ttext\tHide\tordinary verb\n", encoding="utf-8")
        collection, report = migrate(self.legacy, self.aligned)
        self.assertEqual(collection["terms"][0]["exceptions"][0]["topic"], "unique")
        self.assertEqual(report["totals"]["exceptions"], 1)

    def test_ambiguous_topics_block_migration_without_broadening(self) -> None:
        self.rows = [{"type": "DialogueInfo", "id": "1", "field": "text",
                      "en": "Hide", "es": "Esconder", "topic": topic} for topic in ("a", "b")]
        self.seed()
        (self.legacy / "prose-ok.tsv").write_text(
            "DialogueInfo\t1\ttext\tHide\tordinary verb\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "migration blocker.*ambiguous"):
            migrate(self.legacy, self.aligned)

    def test_documented_belt_reason_narrows_to_one_actual_item(self) -> None:
        self.rows = [{"type": "DialogueInfo", "id": "1", "field": "text",
                      "en": "With this Belt", "es": spanish, "topic": topic}
                     for spanish, topic in (("Con este cinto", "belt"), ("Con estos zapatos", "boots"))]
        self.seed("Belt", "Cinturón", "Cinto|Cintos")
        (self.legacy / "prose-ok.tsv").write_text(
            "DialogueInfo\t1\ttext\tBelt\tthe English line is reused for the Sanguine ring and boots\n", encoding="utf-8")
        collection, _ = migrate(self.legacy, self.aligned)
        self.assertEqual([rule["topic"] for rule in collection["terms"][0]["exceptions"]], ["boots"])

    def test_deferred_book_work_is_not_an_accepted_alternative(self) -> None:
        self.seed("Heartwight", "Espectro del Corazón", "Espectros del Corazón")
        (self.legacy / "prose-ok.tsv").write_text(
            "Book\tx\ttext\tHeartwight\tthe book pass will revisit\n", encoding="utf-8")
        collection, _ = migrate(self.legacy, self.aligned)
        term = collection["terms"][0]
        self.assertEqual(term["exceptions"][0]["status"], "deferred")
        self.assertEqual(term["spanish"]["alternatives"], [])

    def test_unsupported_replacement_blocks_and_superseded_map_is_inactive(self) -> None:
        self.seed("Tower Shield", "Escudo torre", "Escudo de torre")
        (self.legacy / "glossary-fix.tsv").write_text(
            "Tower Shield\tEscudo Torre\tEscudo-Torre\tUpstream hyphen\n", encoding="utf-8")
        collection, _ = migrate(self.legacy, self.aligned)
        term = collection["terms"][0]
        self.assertEqual(term["replacements"], [])
        self.assertEqual(term["retired_replacements"][0]["decision_refs"], [50])
        self.seed("Unknown", "Forma", "")
        (self.legacy / "glossary-fix.tsv").write_text(
            "Unknown\tViejo\tUnsupported\tNo approval\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unsupported replacement"):
            migrate(self.legacy, self.aligned)

    def test_checked_in_inventory_and_current_store_account_for_all_legacy_rows(self) -> None:
        report: dict[str, Any] = json.loads((REPO / "terms/migration-report.json").read_text())
        store = Store.load(REPO / "terms")
        resolved = store.resolve()
        for filename in FILES:
            archive = REPO / "terms/legacy" / filename
            self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), report["sources"][filename]["sha256"])
            original = archive.read_text().splitlines()
            entries = [row for row in report["ledger"] if row["source"] == filename]
            self.assertEqual([row["raw"] for row in entries], original)
            for row in entries:
                self.assertTrue(row["disposition"])
                for identifier in row["term_ids"]:
                    self.assertIn(identifier, resolved)
        for row in report["ledger"]:
            if row["kind"] != "row":
                continue
            definition = resolved[row["term_ids"][0]].definition
            columns = row["raw"].split("\t")
            if row["source"] == "glossary.tsv":
                self.assertEqual({fold(form) for form in row["accepted_forms"]},
                                 {fold(form) for form in definition["matching"]["forward_spanish_forms"]})
                self.assertIn(columns[3], definition["legacy_notes"])
                self.assertIn(columns[0], definition["matching"]["forward_english_forms"])
            elif row["source"] == "prose-ok.tsv":
                typ, rid, field, english, reason = columns
                direction = ("forward" if any(fold(english) == fold(form) for form in
                             definition["matching"]["forward_english_forms"]) else "reverse")
                expected = {"term_id": definition["id"], "direction": direction,
                            "scope": "core", "type": typ, "id": rid,
                            "field": field, "topic": row["topic"],
                            "reason": reason, "status": row["status"]}
                self.assertIn(expected, definition["exceptions"])
            elif row["source"] == "reserved.tsv":
                spanish, es_variants, english, en_variants, reason = columns
                self.assertIn({"spanish_forms": [spanish, *es_variants.split("|")],
                               "required_english_forms": [english, *en_variants.split("|")],
                               "reason": reason}, definition["reservations"])
                self.assertIn(reason, definition["legacy_notes"])
            elif row["source"] == "glossary-fix.tsv":
                _english, old, new, note = columns
                replacements = [*definition["replacements"], *definition["retired_replacements"]]
                self.assertTrue(any(rule["old"] == old and rule["new"] == new
                                    and note in rule["reason"] for rule in replacements))
                self.assertIn(note, definition["legacy_notes"])
        # Freeze the migrated inventory, while allowing new terminology to be
        # added after migration. Every legacy ID was checked above against the
        # current store; additions must not change the historical totals.
        migrated_ids = {identifier for row in report["ledger"]
                        for identifier in row.get("term_ids", [])}
        self.assertEqual(len(migrated_ids), 306)
        self.assertEqual(report["totals"]["terms"], 306)
        self.assertEqual(report["totals"]["exceptions"], 288)
        self.assertEqual(report["totals"]["active_replacements"], 21)
        self.assertEqual(report["totals"]["inactive_replacements"], 2)
        # Current definitions may also gain reviewed exceptions or rules.
        # The field-level assertions above require every legacy rule to remain
        # represented; live collection sizes are not migration invariants.
        self.assertTrue(any("sense separation" in note for note in resolved["bolt.legacy"].definition["limitations"]))
        self.assertEqual(report["blockers"], [])

    def test_same_accepted_form_cannot_be_an_active_retirement(self) -> None:
        self.seed("Resist Fire", "Resistir el fuego", "Resistir fuego")
        (self.legacy / "glossary-fix.tsv").write_text(
            "Resist Fire\tResistir Fuego\tResistir el Fuego\tOld article rule\n", encoding="utf-8")
        collection, _ = migrate(self.legacy, self.aligned)
        self.assertEqual(collection["terms"][0]["replacements"], [])
        self.assertEqual(len(collection["terms"][0]["retired_replacements"]), 1)

    def test_aliases_cannot_merge_different_legacy_acceptance(self) -> None:
        self.seed("Helm", "Casco", "Cascos")
        with (self.legacy / "glossary.tsv").open("a", encoding="utf-8") as stream:
            stream.write("Helmet\tYelmo\t\tSame term, different policy\n")
        with self.assertRaisesRegex(ValueError, "different legacy acceptance"):
            migrate(self.legacy, self.aligned)


if __name__ == "__main__":
    unittest.main()
