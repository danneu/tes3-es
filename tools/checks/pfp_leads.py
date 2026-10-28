"""The Patch for Purists lead table against the errata log.

For the layer's `pfp-leads` table (tools/pfp/leads.py) this check reports,
one line each:

  read     the table or the log cannot be read: a malformed row (columns,
           verdict, reason, fingerprint) or a lead listed twice;
  unled    an errata row with lead pfp whose type and id no `log` row
           of the table maps to (its core_id, else its id);
  unlogged a `log` row of the table with no lead-pfp errata row;
  own      an `own` row whose id has a lead-pfp errata row;
  quote    a row whose note quotes Spanish its line no longer says.

A note cites core's Spanish as evidence ("core's Spanish '¿Qué
ordenas?' names neither sex"), and an edit to the line would leave the
evidence false unseen (TOOL-0551). A Spanish quote is a single-quoted
span (its quotes start and end a word, so an English apostrophe opens
nothing) that holds a character only Spanish uses (á, ñ, ¿...) or
follows the word "Spanish". It must appear in the current text of the
INFO the row maps to, or be its Spanish topic id; a trailing or leading
"..." marks an excerpt. Only the topic files of rows that quote are read.

It reads the two tables, the topic registry and those files, never
PfP's ESM, so it runs anywhere.
Summary: `pfp-leads: N problems, L leads`. Exit 1 on any problem.

Usage: python3 -m tools.checks.pfp_leads [--layer <id>]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

from tools.build import errata as gen
from tools.layout import tree
from tools.pfp.leads import TYPE, Entry, parse_table
from tools.tree import align
from tools.tree.split import safe_name

# A single-quoted span of a note: the opening quote starts a word and the
# closing one ends it, so an apostrophe ("core's", "you're") opens nothing.
QUOTE = re.compile(r"(?<![\w'])'([^'\t]+?)'(?!\w)")
# A character only the notes' Spanish uses.
SPANISH = re.compile(r'[áéíóúüñÁÉÍÓÚÜÑ¿¡]')
# The word that introduces a quote of the line's Spanish.
NAMED = re.compile(r'Spanish \(?$')
ELLIPSIS = ('...', '…')


def check(entries: list[Entry], rows: list[gen.Row]) -> list[str]:
    """The problems between parsed table rows and the log's rows."""
    out: list[str] = []
    pfp = [row for row in rows if row.lead == 'pfp']
    # A lead and a row match by type and id: an Npc may share an INFO's id.
    pfp_ids = {(row.type, row.id) for row in pfp}
    logged = {(e.type, e.target) for e in entries if e.verdict == 'log'}
    for row in pfp:
        if (row.type, row.id) not in logged:
            out.append(f'unled errata {row.where()}: no log row of the table maps to it')
    for entry in entries:
        if entry.verdict == 'log' and (entry.type, entry.target) not in pfp_ids:
            out.append(f'unlogged {entry.where()}: no errata row on {entry.target} '
                       'has lead pfp')
        if entry.verdict == 'own' and (entry.type, entry.target) in pfp_ids:
            out.append(f'own {entry.where()}: {entry.target} has an errata row with '
                       'lead pfp')
    return out


def spanish_quotes(note: str) -> list[str]:
    """The quotes of a note that cite Spanish."""
    return [m.group(1) for m in QUOTE.finditer(note)
            if SPANISH.search(m.group(1)) or NAMED.search(note[:m.start()])]


def cited(quote: str) -> str:
    """The words a quote cites, an excerpt's ellipsis dropped."""
    for mark in ELLIPSIS:
        quote = quote.removeprefix(mark).removesuffix(mark)
    return quote.strip()


def stale_quotes(entries: list[Entry], topics: dict[str, str],
                 lines: dict[tuple[str, str], str]) -> list[str]:
    """The problems of rows whose Spanish quotes their line no longer
    says. `topics` maps an English Topic id (lower case) to its Spanish
    one; `lines` holds each line's text by Spanish topic and id, lower
    case."""
    out: list[str] = []
    for entry in entries:
        if entry.type != TYPE:
            continue
        topic = topics.get(entry.topic.lower(), entry.topic)
        text = lines.get((topic.lower(), entry.target.lower()))
        for quote in spanish_quotes(entry.note):
            words = cited(quote)
            if words.lower() == topic.lower() or (text is not None and words in text):
                continue
            now = 'no line' if text is None else f'"{text}"'
            out.append(f"quote {entry.where()}: '{quote}' is not in its line's Spanish ({now})")
    return out


def quoted_lines(layer: str, entries: list[Entry]) -> tuple[dict[str, str],
                                                            dict[tuple[str, str], str]]:
    """The registry's Topic renames and the current text of each line a
    row with a Spanish quote maps to, reading only those topics' files."""
    from tools.links.topics import read_registry
    layout = tree()
    registry = read_registry(layout.place(layer, 'topics'))
    topics = {row.topic_en.lower(): row.topic_es for row in registry.rows
              if row.kind == 'Topic' and row.topic_en and row.topic_es}
    wanted = {(topics.get(e.topic.lower(), e.topic).lower(), e.target.lower())
              for e in entries if e.type == TYPE and spanish_quotes(e.note)}
    labels = {safe_name(t).lower() for t, _i in wanted}
    lines: dict[tuple[str, str], str] = {}
    for directory in layout.plugin_dirs(layer) if wanted else []:
        for path in gen.dialogue_files(directory):
            if path.stem.partition('_')[2].lower() in labels:
                read_lines(path, wanted, lines)
    return topics, lines


def read_lines(path: Path, wanted: set[tuple[str, str]],
               lines: dict[tuple[str, str], str]) -> None:
    """Lay the live `wanted` lines of one dialogue file over `lines`."""
    topic = ''
    for rec in json.loads(path.read_text(encoding='utf-8')):
        if rec.get('type') == 'Dialogue':
            topic = str(rec.get('id') or '').lower()
        elif rec.get('type') == TYPE and not align.deleted(rec):
            key = (topic, str(rec.get('id') or '').lower())
            if key in wanted:
                lines[key] = str(rec.get('text') or '')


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
    if layout.has(layer, 'errata'):
        try:
            rows = gen.read(layout.path(layer, 'errata'))
        except gen.ErrataError as error:
            problems.append(f'read {error}')
    quotes = stale_quotes(entries, *quoted_lines(layout.layer(layer).id, entries))
    return problems + check(entries, rows) + quotes, len(entries)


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
