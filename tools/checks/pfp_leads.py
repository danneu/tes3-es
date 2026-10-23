"""The Patch for Purists lead table against the corrections log.

For the layer's `pfp-leads` table (tools/pfp/leads.py) this check reports,
one line each:

  read     the table or the log cannot be read: a malformed row (columns,
           verdict, reason, fingerprint) or a lead listed twice;
  unled    a corrections row with lead pfp whose type and id no `log` row
           of the table maps to (its core_id, else its id);
  unlogged a `log` row of the table with no lead-pfp corrections row;
  own      an `own` row whose id has a lead-pfp corrections row.

It reads the two tables only, never PfP's ESM, so it runs anywhere.
Summary: `pfp-leads: N problems, L leads`. Exit 1 on any problem.

Usage: python3 -m tools.checks.pfp_leads [--layer <id>]
"""
from __future__ import annotations

import argparse
import sys

from tools.build import corrections as gen
from tools.layout import tree
from tools.pfp.leads import Entry, parse_table


def check(entries: list[Entry], rows: list[gen.Row]) -> list[str]:
    """The problems between parsed table rows and the log's rows."""
    out: list[str] = []
    pfp = [row for row in rows if row.lead == 'pfp']
    # A lead and a row match by type and id: an Npc may share an INFO's id.
    pfp_ids = {(row.type, row.id) for row in pfp}
    logged = {(e.type, e.target) for e in entries if e.verdict == 'log'}
    for row in pfp:
        if (row.type, row.id) not in logged:
            out.append(f'unled corrections {row.where()}: no log row of the table maps to it')
    for entry in entries:
        if entry.verdict == 'log' and (entry.type, entry.target) not in pfp_ids:
            out.append(f'unlogged {entry.where()}: no corrections row on {entry.target} '
                       'has lead pfp')
        if entry.verdict == 'own' and (entry.type, entry.target) in pfp_ids:
            out.append(f'own {entry.where()}: {entry.target} has a corrections row with '
                       'lead pfp')
    return out


def run(layer: str | None) -> tuple[list[str], int]:
    """(problems, leads) for the layer."""
    layout = tree()
    place = layout.place(layer, 'pfp-leads')
    problems: list[str] = []
    entries: list[Entry] = []
    if place.is_file():
        entries, bad = parse_table(place.read_text(encoding='utf-8'), place.name)
        problems += [f'read {why}' for why in bad]
    rows: list[gen.Row] = []
    if layout.has(layer, 'corrections'):
        try:
            rows = gen.read(layout.path(layer, 'corrections'))
        except gen.CorrectionsError as error:
            problems.append(f'read {error}')
    return problems + check(entries, rows), len(entries)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    problems, leads = run(tree().layer(args.layer).id)
    for problem in problems:
        print(f'pfp-leads: {problem}')
    print(f'pfp-leads: {len(problems)} problems, {leads} leads')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
