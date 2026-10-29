"""Every judgment the tree records says why (TOOL-0555).

Usage: python3 -m tools.checks.reasons

Reads every layer's errata log, pfp-leads table and keep files, the same
files `just ctx` shows (tools/tree/reasons.py), and fails, one line each:

  * an errata-log row with an empty `wrong` or `evidence`;
  * a pfp-leads row with an empty note;
  * a keep row with an empty note: a table's `note` column, a record
    list's text after `#`. A keep table whose header names no `note`
    column fails too, since its reasons cannot be read.

The word list `spell-allow` is left out (`WORD_LISTS`): a row there accepts
a word, not a judgment on a record, and the file predates the rule.
A DEC- or TOOL- cite in these files that names no live entry is the
`cites` check's. Prints `reasons: N problems, R rows` last; exits 1 on any
problem.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tools.build import errata
from tools.layout import Tree, keep_parts, tree
from tools.pfp import leads
from tools.tree import reasons

# Keep parts whose rows accept a word rather than judge a record.
WORD_LISTS: frozenset[str] = frozenset({'spell-allow'})


def errata_problems(path: Path, rel: str) -> tuple[list[str], int]:
    """The rows of one errata log with an empty `wrong` or `evidence`, and
    the row count. A malformed row is the `errata` check's."""
    problems: list[str] = []
    count = 0
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        count += 1
        cells = dict(zip(errata.COLUMNS, line.split('\t')))
        for name in ('wrong', 'evidence'):
            if not cells.get(name, '').strip():
                problems.append(f'reasons: {rel}:{number}: {cells.get("type", "")} '
                                f'{cells.get("id", "")} {cells.get("field", "")}: empty {name}')
    return problems, count


def lead_problems(path: Path, rel: str) -> tuple[list[str], int]:
    """The pfp-leads rows with an empty note, and the row count."""
    entries, _problems = leads.parse_table(path.read_text(encoding='utf-8'), rel)
    return ([f'reasons: {rel}:{e.line}: {e.label()}: empty note' for e in entries
             if not e.note.strip()], len(entries))


def keep_problems(path: Path, rel: str, layer: str, part: str) -> tuple[list[str], int]:
    """The rows of one keep file with an empty note, and the row count."""
    rows, problems = reasons.read_keep(path, rel, layer, part)
    out = [f'reasons: {problem}' for problem in problems]
    out += [f'reasons: {row.where()}: {" ".join(row.cells[:2])}: empty note'
            for row in rows if not row.note]
    return out, len(rows)


def check(layout: Tree) -> tuple[list[str], int]:
    """(one line per problem, the number of rows read)."""
    problems: list[str] = []
    count = 0
    for layer in layout.ordered():
        for part in ('errata', 'pfp-leads', *keep_parts()):
            if part in WORD_LISTS or not layout.has(layer.id, part):
                continue
            path = layout.place(layer.id, part)
            if not path.is_file():
                continue
            rel = str(path.relative_to(layout.root))
            if part == 'errata':
                found, rows = errata_problems(path, rel)
            elif part == 'pfp-leads':
                found, rows = lead_problems(path, rel)
            else:
                found, rows = keep_problems(path, rel, layer.id, part)
            problems += found
            count += rows
    return problems, count


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    problems, count = check(tree())
    for problem in problems:
        print(problem)
    print(f'reasons: {len(problems)} problems, {count} rows')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
