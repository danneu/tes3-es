"""The base-game corrections log against the English masters and core.

DEC-0431(5). For the layer's `corrections` log (tools/layout.py) this
check reports, one line each:

  read       the log cannot be read (columns, JSON values, field paths);
  duplicate, type, field, same, missing, twin, core
             a row the generator cannot apply (tools/build/corrections.py#plan):
             two rows on one field, a type it cannot copy, a field that is
             text or the record's identity, was equal to now, no live core
             line, a row naming a female twin, or a core value (male line or
             twin) other than was, which DEC-0348(3) keeps;
  script     a script_text row that is not a delimiter fix
             (tools/build/corrections.py#delimiter_fix); a core script
             without the master's mis-closed string is a core problem
             (tools/build/corrections.py#replay_fix);
  empty      a row whose was is null and that does not fill an empty filter
             slot as tools/build/corrections.py#empty_slot_problem defines
             it, or adds a filter the game's data does not tie to the line
             (tools/build/corrections.py#tie_problem, DEC-0472);
  english    the English master's value is not was, or the record is not in
             the masters (the last master that defines the record decides);
             for an empty-slot row, the master has a filter at that place or
             in that slot;
  slot       a row inside `filters[N]` whose slot tests another variable or
             function in core than in the English, so the row would change
             a different filter;
  diff       the generated plugin differs from core's record in a field no
             row logs, a split line's twin is not generated with it, or a
             DIAL differs from core's;
  unused     a row the plan did not apply.
Summary: `corrections: N problems, R rows, L lines`. Exit 1 on any problem.

It reads the English dumps `just align` writes, through the parse cache
(tools/tree/english.py), and the core files that name a logged id.

Usage: python3 -m tools.checks.corrections [--layer <id>]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from tools.build import corrections as gen
from tools.build.corrections import Problem, Record, Row
from tools.layout import tree
from tools.tree import align, english


def english_records(dumps: list[Path], ids: set[str]) -> dict[str, list[Record]]:
    """The live English DialogueInfo of each id in the last master that
    defines it (a master's own copies, if the id sits in two topics)."""
    found: dict[str, list[Record]] = {}
    for dump in dumps:
        here: dict[str, list[Record]] = {}
        topic: Record = {}
        for rec in english.load(dump):
            kind = rec.get('type')
            if kind == 'Dialogue':
                topic = rec
            elif kind == 'DialogueInfo' and rec.get('id') in ids:
                here.setdefault(rec['id'], []).append(dict(rec, _topic=topic.get('id')))
        for iid, recs in here.items():
            found[iid] = [r for r in recs if not align.deleted(r)]
    return found


def slot_key(rec: Record, slot: int) -> tuple[Any, ...] | None:
    filters = rec.get('filters') or []
    if slot >= len(filters):
        return None
    item = filters[slot]
    return tuple(item.get(k) for k in ('index', 'filter_type', 'function', 'id'))


def check_english(rows: list[Row], made: gen.Plan, found: dict[str, list[Record]]
                  ) -> list[Problem]:
    out: list[Problem] = []
    cores = {row.line: o.source for o in made.overrides for row in o.rows
             if o.source.get('id') == row.id}
    for row in rows:
        recs = found.get(row.id) or []
        if len(recs) != 1:
            out.append(Problem('english', row.where(),
                               'not in the English masters' if not recs else
                               'the id sits in ' + ', '.join(str(r['_topic']) for r in recs)))
            continue
        value = gen.get_at(recs[0], row.path)
        if gen.is_empty_slot(row):
            slot = row.now.get('index') if isinstance(row.now, dict) else None
            if value is not gen.MISSING or any(f.get('index') == slot
                                               for f in recs[0].get('filters') or []):
                out.append(Problem('english', row.where(),
                                   f'the master has a filter at {row.field} or in slot {slot}'))
        elif value != row.was:
            out.append(Problem('english', row.where(),
                               f'the master holds {json.dumps(value) if value is not gen.MISSING else "nothing"}, '
                               f'not the was {json.dumps(row.was)}'))
        core = cores.get(row.line)
        if row.path[0] == 'filters' and len(row.path) > 1 and isinstance(row.path[1], int) \
                and core is not None and not gen.is_empty_slot(row):
            slot = row.path[1]
            if slot_key(core, slot) != slot_key(recs[0], slot):
                out.append(Problem('slot', row.where(),
                                   f'filters[{slot}] is {slot_key(core, slot)} in core but '
                                   f'{slot_key(recs[0], slot)} in the English'))
    return out


def check_plugin(records: list[Record], made: gen.Plan) -> list[Problem]:
    """The generated records differ from core only in the logged fields,
    and a split line comes with its twin."""
    out: list[Problem] = []
    by_key = {(str(o.hit.topic.get('id')).lower(), str(o.source.get('id'))): o
              for o in made.overrides}
    topics = {str(o.hit.topic.get('id')).lower(): gen.strip_private(o.hit.topic)
              for o in made.overrides}
    ids = {str(r.get('id')) for r in records if r.get('type') == 'DialogueInfo'}
    current = ''
    for rec in records[1:]:
        where = f'{rec.get("type")} {rec.get("id")}'
        if rec.get('type') == 'Dialogue':
            current = str(rec.get('id')).lower()
            if rec != topics.get(current):
                out.append(Problem('diff', where, "the DIAL differs from core's"))
            continue
        made_by = by_key.get((current, str(rec.get('id'))))
        if made_by is None:
            out.append(Problem('diff', where, 'a record no row made'))
            continue
        allowed = [row.path for row in made_by.rows]
        for path in gen.differences(made_by.source, rec):
            if not any(path[:len(p)] == p for p in allowed):
                out.append(Problem('diff', where, f'{gen.field_text(path)} changed, no row logs it'))
        if align.pc_sex(made_by.source) == 0 and align.twin_id(str(rec.get('id'))) not in ids:
            out.append(Problem('diff', where, 'a split line generated without its twin'))
    return out


def run(layer: str | None) -> tuple[list[Problem], int, int]:
    """(problems, rows, generated lines) for the layer."""
    layout = tree()
    if layout.corrections_plugin(layer) is None:
        return [], 0, 0
    dumps = [layout.english(m) for m in layout.masters(layer)]
    missing = [str(d) for d in dumps if not d.is_file()]
    if missing:
        raise SystemExit(f'corrections: no English dump {", ".join(missing)}; run `just align`')
    try:
        records, made = gen.generate(layer, dumps)
    except gen.CorrectionsError as error:
        return [Problem('read', str(layout.place(layer, 'corrections')), str(error))], 0, 0
    rows = gen.read(layout.path(layer, 'corrections'))
    problems = list(made.problems)
    problems += check_english(rows, made, english_records(dumps, {r.id for r in rows}))
    problems += check_plugin(records, made)
    problems += [Problem('unused', row.where(), 'the plan did not apply it')
                 for row in rows if row.line not in made.used
                 and not any(p.where == row.where() for p in made.problems)]
    lines = sum(1 for r in records if r.get('type') == 'DialogueInfo')
    return problems, len(rows), lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    problems, rows, lines = run(tree().layer(args.layer).id)
    for problem in problems:
        print(problem.line())
    print(f'corrections: {len(problems)} problems, {rows} rows, {lines} lines')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
