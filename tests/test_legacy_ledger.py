"""Checks the root layer's legacy term ledger as provenance, not a freeze.

It reads only the checked-in archive, the migration report and the current
term Store. The archive bytes match the report's hashes and lines, every
old row has a disposition, every term the ledger names still exists, a
glossary row's term keeps the row's English form, a glossary, reserved or
fix row's term keeps the row's original note, and the report's historical
totals do not change. A migrated `.legacy` term changes like any other
term (DEC-0159), so the test never compares its Spanish forms, exceptions,
reservations or replacements with the ledger. Rejected: comparing them,
which froze every legacy rendering and held back reviewed renames.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any
import unittest

from tools.layout import tree
from tools.terms.term_store import Store

# Mirrors migrate_terms.FILES: the legacy source files the migration
# consumed, each mapped to its column count.
FILES = {"glossary.tsv": 4, "prose-ok.tsv": 5,
         "reserved.tsv": 5, "glossary-fix.tsv": 4}


class LegacyLedgerTests(unittest.TestCase):
    def test_checked_in_archive_and_current_store_account_for_all_legacy_rows(self) -> None:
        """The archive is provenance, not a freeze.

        Every old row must still be hashed, listed with a disposition and
        represented by a live term that keeps the row's English and its
        original note. The Spanish forms, exceptions, reservations and
        replacements of a migrated term are current terminology and change
        like any other term's (DEC-0159).
        """
        layout = tree()
        report: dict[str, Any] = json.loads(
            layout.path(layout.root_id, "migration-report").read_text())
        store = Store.load(layout)
        resolved = store.resolve()
        for filename in FILES:
            archive = layout.path(layout.root_id, "term-ledger") / filename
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
