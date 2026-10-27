"""The errata against the set it is built on (DEC-0534).

The build starts each record from its last definition in the set and
changes only the fields of the rows it applies
(tools/build/corrections.py#errata). This check proves what the build
wrote, from the errata's JSON, core's plugins and each mod layer's
generated plugin, so a build that changed more cannot ship. It reports,
one line each:

  diff     a record that differs from its base (the last definition of
           it, a mod layer's when one defines it, else core's) in a field
           no row on it logs, or a logged field that differs and does not
           hold its row's now (a script, the base's with the row's fix
           replayed); a filter the record adds that no empty-slot row on
           it adds, adds twice, or puts in a slot another filter uses;
  idle     a record equal to its base: no row applies on it;
  stray    a record no row is on;
  dial     a DIAL that differs from the topic's last definition in what
           tes3conv writes (`dial_fields`);
  read     the errata's JSON or a mod layer's plugin cannot be read.
Summary: `corrections-base: N problems, R records, D dials`. Exit 1 on any
problem.

It runs after the corrections build (tools/checks/runner.py#after_of),
which runs after the mod builds, so it reads the plugins this run wrote.

Usage: python3 -m tools.checks.corrections_base [--layer <id>]
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import sys
from typing import Any

from tools.build import corrections as gen
from tools.layout import tree
from tools.tree.split import strip_private

Record = dict[str, Any]


@dataclass(frozen=True)
class Found:
    kind: str
    where: str
    detail: str

    def line(self) -> str:
        return f'corrections-base: {self.kind} {self.where} -- {self.detail}'


@dataclass
class Result:
    problems: list[Found]
    records: int
    dials: int


def dial_fields(rec: Record) -> Record:
    """What of a DIAL reaches the game. tes3conv writes a Dialogue as its
    type, id, flags and dialogue_type: a round trip of the built pfp-es
    plugin drops the editor notes and the `text` some DIALs carry, so
    they are left out; any other field counts, so a field tes3conv starts
    writing shows as a difference."""
    return {k: v for k, v in strip_private(rec).items() if k != 'text'}


def allowed(rows: list[gen.Row], base: Record) -> list[tuple[gen.Step, ...]]:
    """The paths the rows on a record may change: each row's field, the
    whole `KEYS` field a row adds or removes, and for an empty-slot row
    the filters after the base's, where the build appends them."""
    out: list[tuple[gen.Step, ...]] = []
    for row in rows:
        if gen.is_empty_slot(row):
            out += [('filters', n) for n in range(len(base.get('filters') or []), gen.SLOTS)]
        elif gen.key_field(row):
            out.append((gen.key_field(row),))
        elif row.type in gen.objects.TYPES and gen.objects.bit_of(row.type, row.path):
            out.append(gen.objects.bit_of(row.type, row.path)[0])  # type: ignore[index]
        else:
            out.append(row.path)
    return out


def test(item: Any) -> str:
    """What a filter tests, whatever its slot: the build may move an
    added filter to a free slot (tools/build/corrections.py#judge)."""
    if not isinstance(item, dict):
        return json.dumps(item)
    return json.dumps([gen.filter_key(item), item.get('comparison'), item.get('value')],
                      sort_keys=True)


def record_problems(rec: Record, base: Record, rows: list[gen.Row]) -> list[str]:
    """How the errata's `rec` differs from its `base` beyond `rows`."""
    out: list[str] = []
    base = strip_private(base)
    if rec == base:
        return ['idle']
    paths = allowed(rows, base)
    for path in gen.differences(base, rec):
        if not any(path[:len(p)] == p for p in paths):
            out.append(f'{gen.field_text(path)} changed, no row logs it')
    added = (rec.get('filters') or [])[len(base.get('filters') or []):]
    nows = [test(r.now) for r in rows if gen.is_empty_slot(r)]
    used = [f.get('index') for f in base.get('filters') or [] if isinstance(f, dict)]
    for item in added:
        shown = json.dumps(item, ensure_ascii=False)
        if test(item) not in nows:
            out.append(f'adds {shown}, which no row adds, or adds it twice')
        else:
            nows.remove(test(item))
        index = item.get('index') if isinstance(item, dict) else None
        if index in used:
            out.append(f'adds {shown} in slot {index}, which another filter uses')
        used.append(index)
    for row in rows:
        if gen.is_empty_slot(row):
            continue
        if row.path == gen.SCRIPT_FIELD:
            fixes, _why = gen.delimiter_fix(row.was, row.now)
            fixed, why = gen.replay_fix(fixes, row.now, base.get('script_text'))
            if rec.get('script_text') != base.get('script_text') and (
                    why or rec.get('script_text') != fixed):
                out.append(f'{row.field} is not the base\'s script with the row\'s fix')
            continue
        if gen.key_field(row):
            field = gen.key_field(row)
            held, before = rec.get(field), base.get(field)
            if held != before and held != row.now:
                out.append(f'{row.field} holds {held!r}, not the now {row.now!r}')
            continue
        held = (gen.objects.read(row.type, rec, row.path) if row.type in gen.objects.TYPES
                else gen.get_at(rec, row.path))
        before = (gen.objects.read(row.type, base, row.path) if row.type in gen.objects.TYPES
                  else gen.get_at(base, row.path))
        if not gen.same(held, before) and not gen.same(held, row.now):
            out.append(f'{row.field} holds {held!r}, not the now {row.now!r}')
    return out


def check(plugin: list[Record], made: gen.Plan, mods: gen.ModPlugins,
          core_dials: dict[str, gen.Last]) -> Result:
    """The problems of the errata's records against their bases."""
    theirs = gen.mod_records(mods)
    rows: dict[gen.Key, list[gen.Row]] = {}
    cores: dict[gen.Key, Record] = {}
    for override in made.overrides:
        key = gen.own_key(override)
        rows[key], cores[key] = override.rows, override.source
        twin = gen.mod_twin(override, theirs)
        if twin is not None:
            rows[twin] = override.rows
    dials = {**core_dials, **{k: v for k, v in gen.mod_dials(mods).items() if k in core_dials}}
    problems: list[Found] = []
    records = 0
    for key, rec in gen.keyed(plugin):
        records += 1
        kind, topic, iid = key
        where = f'{kind} {rec.get("id")}' + (f' in {topic}' if kind == gen.DIALOGUE else '')
        if key not in rows:
            problems.append(Found('stray', where, 'no row is on it'))
            continue
        base = theirs[key].record if key in theirs else cores[key]
        for why in record_problems(rec, base, rows[key]):
            problems.append(Found('idle', where, 'equal to its base') if why == 'idle'
                            else Found('diff', where, why))
    for rec in plugin:
        if rec.get('type') != 'Dialogue':
            continue
        name = str(rec.get('id')).lower()
        last = dials.get(name)
        if last is None:
            problems.append(Found('dial', f'Dialogue {rec.get("id")}', 'no plugin of the set '
                                  'defines it'))
            continue
        ours, wanted = dial_fields(rec), dial_fields(last.record)
        differ = sorted(k for k in ours.keys() | wanted.keys() if ours.get(k) != wanted.get(k))
        if differ:
            problems.append(Found('dial', f'Dialogue {rec.get("id")}', f'{last.layer} defines '
                                  f'it last with another {", ".join(differ)}: '
                                  f'{json.dumps(wanted, ensure_ascii=False)}'))
    return Result(problems, records, sum(1 for r in plugin if r.get('type') == 'Dialogue'))


def run(layer: str | None) -> Result:
    layout = tree()
    if layout.corrections_plugin(layer) is None:
        return Result([], 0, 0)
    path = gen.plugin_json(layer)
    if not path.is_file():
        return Result([Found('read', str(path.relative_to(layout.root)),
                             'missing: the corrections build writes it')], 0, 0)
    try:
        mods = gen.mod_plugins(layer)
        made = gen.plan(gen.read(layout.path(layer, 'corrections')), layout.plugin_dirs(layer))
    except gen.CorrectionsError as error:
        return Result([Found('read', 'corrections', str(error))], 0, 0)
    plugin = json.loads(path.read_text(encoding='utf-8'))
    topics = {str(r.get('id')).lower() for r in plugin if r.get('type') == 'Dialogue'}
    dials = gen.core_dials(layout.plugin_dirs(layer), layout.layer(layer).id, topics)
    return check(plugin, made, mods, dials)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    result = run(tree().layer(args.layer).id)
    for problem in result.problems:
        print(problem.line())
    print(f'corrections-base: {len(result.problems)} problems, {result.records} records, '
          f'{result.dials} dials')
    return 1 if result.problems else 0


if __name__ == '__main__':
    sys.exit(main())
