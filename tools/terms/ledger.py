"""The root layer's legacy term ledger, as provenance, not a freeze.

The ledger is the checked-in archive of the legacy term files and the
migration report. Its archive bytes match the report's hashes and lines,
every old row has a disposition, every term the ledger names still exists,
a glossary row's term keeps the row's English form, a glossary, reserved or
fix row's term keeps the row's original note, and the report's historical
totals do not change. A migrated `.legacy` term changes like any other
term (DEC-0159), so nothing here compares its Spanish forms, exceptions,
reservations or replacements with the ledger.

The `lint` check of the root layer runs `problems` on the live term store
(tools/terms/glossary.py#check). It was a unit test that read the real
tree; a check on real data belongs in the check set (TOOL-0523, TOOL-0790).

Rejected: comparing the Spanish forms, which froze every legacy rendering
and held back reviewed renames.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from tools.layout import Tree

# The legacy source files the migration consumed (tools/terms' old
# migrate_terms.FILES).
FILES: tuple[str, ...] = ('glossary.tsv', 'prose-ok.tsv', 'reserved.tsv', 'glossary-fix.tsv')
# The migrated inventory is history: these totals never change.
TOTALS: dict[str, int] = {'terms': 306, 'exceptions': 288, 'active_replacements': 21,
                          'inactive_replacements': 2}
# The column of each source's row that holds its original note, which the
# row's term keeps in `legacy_notes`.
NOTE_COLUMN: dict[str, int] = {'glossary.tsv': 3, 'reserved.tsv': 4, 'glossary-fix.tsv': 3}


def problems(report: Mapping[str, Any], archives: Mapping[str, bytes],
             definitions: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """One line per way the ledger (`report` and the archived file bytes by
    name) and the live terms (each term id's definition) disagree."""
    out: list[str] = []
    sources = report.get('sources', {})
    ledger: list[Mapping[str, Any]] = report.get('ledger', [])
    for name in FILES:
        data = archives.get(name)
        if data is None:
            out.append(f'{name}: not archived')
            continue
        if hashlib.sha256(data).hexdigest() != sources.get(name, {}).get('sha256'):
            out.append(f'{name}: its bytes do not match the report\'s hash')
        entries = [row for row in ledger if row.get('source') == name]
        if [row.get('raw') for row in entries] != data.decode('utf-8').splitlines():
            out.append(f'{name}: its lines are not the report\'s ledger rows')
        for row in entries:
            if not row.get('disposition'):
                out.append(f'{name}: {row.get("raw")!r} has no disposition')
            for identifier in row.get('term_ids', []):
                if identifier not in definitions:
                    out.append(f'{name}: {row.get("raw")!r} names {identifier}, no live term')
    for row in ledger:
        if row.get('kind') != 'row':
            continue
        if not row.get('term_ids'):
            out.append(f'{row.get("source")}: {row.get("raw")!r} names no term')
            continue
        definition = definitions.get(row['term_ids'][0])
        if definition is None:
            continue  # reported above
        columns = str(row['raw']).split('\t')
        source = row['source']
        if source in NOTE_COLUMN and columns[NOTE_COLUMN[source]] not in definition.get(
                'legacy_notes', []):
            out.append(f'{source}: {row["term_ids"][0]} lost the row\'s note')
        if source == 'glossary.tsv' and columns[0] not in definition.get(
                'matching', {}).get('forward_english_forms', []):
            out.append(f'{source}: {row["term_ids"][0]} lost the English form {columns[0]!r}')
    migrated = {identifier for row in ledger for identifier in row.get('term_ids', [])}
    if len(migrated) != TOTALS['terms']:
        out.append(f'the ledger names {len(migrated)} terms, not {TOTALS["terms"]}')
    for name, total in TOTALS.items():
        if report.get('totals', {}).get(name) != total:
            out.append(f'the report\'s {name} total is not {total}')
    if report.get('blockers'):
        out.append('the report lists blockers')
    return out


def check(layout: Tree, definitions: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """`problems` of the root layer's ledger against the live terms; none
    when the layer keeps no ledger folder."""
    report_path = layout.place(layout.root_id, 'migration-report')
    folder = layout.place(layout.root_id, 'term-ledger')
    if not report_path.is_file():
        # A tree that never had a ledger (a fixture); one whose archive
        # stays without its report has lost it.
        return ['legacy ledger: the migration report is missing'] if folder.is_dir() else []
    report = json.loads(report_path.read_text(encoding='utf-8'))
    archives = {name: (folder / name).read_bytes() for name in FILES
                if (folder / name).is_file()}
    return [f'legacy ledger: {line}' for line in problems(report, archives, definitions)]
