"""The `said` table against the lines it names and the mods that rewrite them.

For a translation layer it reports, one line each, from its aligned table
and its ancestry's `said` rows (tools/tree/said.py):

  read     a malformed row, or a line listed twice;
  orphan   a row naming no DialogueInfo of the aligned table;
  same     a row whose English is the master's text, which says nothing.

For a mod layer it compares the pinned mod with the English masters and
finds each rewrite: a voiced line the mod keeps on the master's recording
with other words (`said.rewrites`). The mod ships no sound of its own, so
the recording is the master's; core translates what it says (DEC-0538):

  open     a rewrite neither followed nor kept: the parent's `said` table
           gives the line no English, or other English than the mod's,
           and the layer's `said-keep` has no row for the mod's text.
           Counted apart, as `open`, which the root layer's ratchet holds
           (tools/checks/runner.py#metrics) until a batch judges them;
  unmatched  a rewrite whose topic and id name no line of the parent's
           aligned table, the key a `said` row takes;
  stale    a `said-keep` row naming no current rewrite of that text, or
           a parent row sourced from this layer whose line the mod no
           longer rewrites to the row's English.

A new version of the mod thus shows only what it rewrote anew. The
rewrites, each with its verdict, are written to
`tmp/<layer>/said-rewrites.tsv` for the batch that judges them.

Summary: `said: N problems, M rows` (a translation layer) or
`said: N problems, O open, M rewrites` (a mod layer). Exit 1 on any
problem; open rewrites alone exit 0.

Usage: python3 -m tools.checks.said [--layer <id>]
"""
from __future__ import annotations

import argparse
import sys

from tools.layout import Tree, tree
from tools.mods import source as mod_source
from tools.tree import said
from tools.tree.aligned import AlignedRow, read_aligned
from tools.tree.english import load as load_english

REPORT_COLUMNS = ('topic', 'id', 'sound', 'verdict', 'master', 'mod')


def line_english(rows: list[AlignedRow]) -> dict[said.Key, str]:
    """The master's text of each aligned DialogueInfo line, by `said` key."""
    lines: dict[said.Key, str] = {}
    for row in rows:
        if row['type'] == 'DialogueInfo' and row['field'] == 'text':
            lines.setdefault(said.line_key(row['topic'], row['id'], row['match']), row['en'])
    return lines


def core_problems(rows: list[AlignedRow], table: dict[said.Key, said.Said]) -> list[str]:
    """The orphan and same problems of a translation layer's rows."""
    lines = line_english(rows)
    out: list[str] = []
    for key, item in table.items():
        if key not in lines:
            out.append(f'orphan {item.where}: no line {item.id} under {item.topic}')
        elif said.flat(item.english) == said.flat(lines[key]):
            out.append(f'same {item.where}: the master already says {item.english!r}; '
                       'delete the row')
    return out


def verdicts(found: list[said.Rewrite], table: dict[said.Key, said.Said],
             kept: dict[said.Key, said.Said], layer: str, lines: set[said.Key]
             ) -> tuple[list[str], list[str], list[str]]:
    """(problems, open rewrites, verdict per rewrite) of a mod layer's
    rewrites; `lines` are the parent's aligned line keys."""
    problems: list[str] = []
    opened: list[str] = []
    marks: list[str] = []
    current = {item.key: item for item in found}
    for item in found:
        if item.key not in lines:
            # The table keys a line as the parent's aligned table does; a
            # rewrite keyed by the mod's English names (a renamed topic, a
            # regenerated id) needs mapping through tools/mods/renames.py.
            marks.append('unmatched')
            problems.append(f'unmatched {item.topic} {item.id}: no parent line has this '
                            'topic and id, so no said row can follow it')
            continue
        row, keep = table.get(item.key), kept.get(item.key)
        if row is not None and row.english == item.mod:
            marks.append('said')
        elif keep is not None and keep.english == item.mod:
            marks.append('kept')
        else:
            marks.append('open')
            core = f'core\'s said row has {row.english!r}' if row is not None else 'core has no said row'
            opened.append(f'open {item.topic} {item.id} ({item.sound}): the mod says '
                            f'{item.mod!r} over the master\'s {item.master!r}, and {core}: '
                            f'add a said row with its words, or a said-keep row saying why not')
    for key, keep in kept.items():
        if key not in current or current[key].mod != keep.english:
            problems.append(f'stale {keep.where}: the mod no longer says {keep.english!r} '
                            f'on {keep.topic} {keep.id}')
    for key, row in table.items():
        if layer in row.sources and (key not in current or current[key].mod != row.english):
            problems.append(f'stale {row.where}: its source {layer} no longer says '
                            f'{row.english!r} on {row.topic} {row.id}; check the row\'s other '
                            'evidence, or drop the source')
    return problems, opened, marks


def masters_infos(layout: Tree, layer: str) -> dict[said.Key, dict]:
    """The English masters' DialogueInfo records the layer loads over."""
    records: list[dict] = []
    for master in layout.masters(layer):
        records += load_english(layout.english(master))
    return said.infos(records)


def write_report(layout: Tree, layer: str, found: list[said.Rewrite], marks: list[str]) -> None:
    path = layout.tmp(layer) / 'said-rewrites.tsv'
    path.parent.mkdir(parents=True, exist_ok=True)

    def cell(text: str) -> str:
        return text.replace('\\', '\\\\').replace('\t', '\\t').replace('\n', '\\n').replace('\r', '\\r')
    lines = ['\t'.join(REPORT_COLUMNS)] + [
        '\t'.join(cell(value) for value in (item.topic, item.id, item.sound, mark,
                                             item.master, item.mod))
        for item, mark in zip(found, marks)]
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def run(layout: Tree, layer: str) -> tuple[list[str], list[str] | None, int, str]:
    """(problems, open rewrites (None for a translation layer), count, what
    is counted) for the layer."""
    item = layout.layer(layer)
    table, bad = said.read(layout, item.id)
    problems = [f'read {why}' for why in bad]
    if item.mod is None:
        rows = list(read_aligned(layout.aligned(item.id)))
        return problems + core_problems(rows, table), None, len(table), 'rows'
    kept, bad = said.keep_rows(layout.place(item.id, 'said-keep'))
    problems += [f'read {why}' for why in bad]
    try:
        records = mod_source.load(layout, item.id, world=False).records
    except mod_source.SourceError as error:
        return problems + [f'read {error}'], [], 0, 'rewrites'
    found = said.rewrites(masters_infos(layout, item.id), records)
    assert item.parent is not None
    # The master lines are keyed by the translation layer's alignment, the
    # parent itself or a mod parent's own (plan/261126-1044/D2).
    lines = set(line_english(list(read_aligned(layout.aligned(
        layout.translation(item.parent))))))
    more, opened, marks = verdicts(found, table, kept, item.id, lines)
    write_report(layout, item.id, found, marks)
    return problems + more, opened, len(found), 'rewrites'


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    layout = tree()
    problems, opened, count, what = run(layout, layout.layer(args.layer).id)
    for line in problems + (opened or []):
        print(f'said: {line}')
    held = '' if opened is None else f'{len(opened)} open, '
    print(f'said: {len(problems)} problems, {held}{count} {what}')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
