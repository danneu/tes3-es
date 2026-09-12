"""Guards the terms/legacy ledger against edits (TOOLING 160).

Standalone from the migration script: this only reads the checked-in
archive, the migration report and the current term Store, so it survives
scripts/migrate_terms.py being retired once its one-time migration is done.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from term_store import Store

REPO = Path(__file__).resolve().parents[1]

# Mirrors migrate_terms.FILES: the legacy source files the migration
# consumed, each mapped to its column count.
FILES = {"glossary.tsv": 4, "prose-ok.tsv": 5,
         "reserved.tsv": 5, "glossary-fix.tsv": 4}


class LegacyLedgerTests(unittest.TestCase):
    def test_checked_in_archive_and_current_store_account_for_all_legacy_rows(self) -> None:
        """The archive is provenance, not a freeze (TOOLING 160).

        Every old row must still be hashed, listed with a disposition and
        represented by a live term that keeps the row's English and its
        original note. The Spanish forms, exceptions, reservations and
        replacements of a migrated term are current terminology and change
        under the normal rule, a decision reference per change.
        """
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
                self.assertIn(columns[3], definition["legacy_notes"])
                self.assertIn(columns[0], definition["matching"]["forward_english_forms"])
            elif row["source"] == "reserved.tsv":
                self.assertIn(columns[4], definition["legacy_notes"])
            elif row["source"] == "glossary-fix.tsv":
                self.assertIn(columns[3], definition["legacy_notes"])
        # The migrated inventory is history: additions after migration must
        # not change the historical totals recorded by the report.
        migrated_ids = {identifier for row in report["ledger"]
                        for identifier in row.get("term_ids", [])}
        self.assertEqual(len(migrated_ids), 306)
        self.assertEqual(report["totals"]["terms"], 306)
        self.assertEqual(report["totals"]["exceptions"], 288)
        self.assertEqual(report["totals"]["active_replacements"], 21)
        self.assertEqual(report["totals"]["inactive_replacements"], 2)
        self.assertEqual(report["blockers"], [])


if __name__ == "__main__":
    unittest.main()
