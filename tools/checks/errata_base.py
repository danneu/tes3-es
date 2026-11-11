"""The errata against the set it is built on (DEC-0534).

The build judges each record whole and carries it only with its whole
fix (tools/build/errata.py#judge). This check proves what the build
wrote, from the log, core's plugins, each mod layer's generated plugin
and the errata's JSON, without the build's judgment (TOOL-0535). It
splits each record's rows into parts as the build's units are defined
(`parts`) and finds each part's state on each base itself (`state`).
It reports, one line each:

  diff     a carried record that differs from its base in a field no row
           is on, in a flags bit no row logs, or in a filter no row is
           on; whose part is not in the fixed state (a script, the base's
           with the fix replayed); whose added filter is outside the slots
           or in a used one; that is carried twice; or whose record or
           twin has a part a mod holds another way, so the build must
           yield it;
  missing  a record (or one half of a split line) the build must carry:
           every part of every half in core's state, on the way to the
           fix or fixed, and one of its own not yet fixed; a record the
           errata keep lets yield for want of filter slots is not;
  idle     a carried record whose base already holds every part fixed;
  stray    a record no row is on;
  dial     a DIAL that differs from the topic's last definition in what
           tes3conv writes (`dial_fields`);
  read     the errata's JSON or a mod layer's plugin cannot be read.
Summary: `errata-base: N problems, R records, D dials`. Exit 1 on any
problem.

It runs after the errata build (tools/checks/runner.py#after_of),
which runs after the mod builds, so it reads the plugins this run wrote.

Usage: python3 -m tools.checks.errata_base [--layer <id>]
"""
from __future__ import annotations

import argparse
import copy
from dataclasses import dataclass
import itertools
import json
import sys
from typing import Any

from tools.build import errata as gen
from tools.layout import tree
from tools.tree import align
from tools.tree.split import strip_private

Record = dict[str, Any]
FilterKey = tuple[str, str, str]
CORE, FIXED, OTHER = 'core', 'fixed', 'other'


@dataclass(frozen=True)
class Found:
    kind: str
    where: str
    detail: str

    def line(self) -> str:
        return f'errata-base: {self.kind} {self.where} -- {self.detail}'


@dataclass
class Result:
    problems: list[Found]
    records: int
    dials: int


def dial_fields(rec: Record) -> Record:
    """What of a DIAL reaches the game. tes3conv writes a Dialogue as its
    type, id, flags and dialogue_type: a round trip of the built
    patch-for-purists-es plugin drops the editor notes and the `text` some
    DIALs carry, so they are left out; any other field counts, so a field
    tes3conv starts writing shows as a difference."""
    return {k: v for k, v in strip_private(rec).items() if k != 'text'}


@dataclass(frozen=True)
class Part:
    """Rows of one record that land together: the filter rows whose
    filters test one of `keys` before or after the rows, or one row on
    another field."""
    rows: tuple[gen.Row, ...]
    keys: frozenset[FilterKey] = frozenset()


def is_filter(row: gen.Row) -> bool:
    return len(row.path) > 1 and row.path[0] == 'filters' and isinstance(row.path[1], int)


def parts(override: gen.Override) -> list[Part]:
    """The parts of the rows on core's record. A filter row names the
    filter at its position in core's record before and after the rows;
    filter rows whose variables meet are one part."""
    before = override.source.get('filters') or []
    after = override.record.get('filters') or []
    out: list[Part] = []
    named: dict[int, set[FilterKey]] = {}
    for row in override.rows:
        if is_filter(row):
            slot = int(row.path[1])
            named[row.line] = {gen.filter_key(f) for f in before[slot:slot + 1] + after[slot:slot + 1]}
        else:
            out.append(Part((row,)))
    left = list(named)
    while left:
        group = {left.pop(0)}
        keys = set().union(*(named[line] for line in group))
        while more := [line for line in left if named[line] & keys]:
            for line in more:
                left.remove(line)
                group.add(line)
                keys |= named[line]
        out.append(Part(tuple(r for r in override.rows if r.line in group), frozenset(keys)))
    return out


def tests(rec: Record, keys: frozenset[FilterKey]) -> list[str]:
    """What `rec`'s filters on `keys` test, slot and order ignored."""
    return sorted(json.dumps([list(gen.filter_key(f)), f.get('comparison'), f.get('value')],
                             sort_keys=True)
                  for f in rec.get('filters') or []
                  if isinstance(f, dict) and gen.filter_key(f) in keys)


def value(part: Part, rec: Record) -> Any:
    """What `rec` holds of a part that is not a script."""
    if part.keys:
        return tests(rec, part.keys)
    row = part.rows[0]
    if row.type in gen.objects.TYPES:
        return gen.objects.read(row.type, rec, row.path)
    return gen.get_at(rec, row.path)


def script_state(row: gen.Row, script: Any) -> tuple[str, Any]:
    """(CORE, the script with the row's fix replayed) when the fix replays
    on `script`; (FIXED, `script`) when its code already reads as the
    master's fixed one; else (OTHER, None)."""
    fixes, _why = gen.delimiter_fix(row.was, row.now)
    fixed, why = gen.replay_fix(fixes, row.now, script)
    if not why:
        return CORE, fixed
    lines, wanted = str(script or '').split('\n'), str(row.now).split('\n')
    if isinstance(script, str) and len(lines) == len(wanted) and all(
            gen.skeleton(lines[f.line]) == gen.skeleton(wanted[f.line]) for f in fixes):
        return FIXED, script
    return OTHER, None


def is_script(part: Part) -> bool:
    return not part.keys and part.rows[0].path == gen.SCRIPT_FIELD


def on_the_way(part: Part, override: gen.Override, base: Record) -> bool:
    """Whether the base's filters of a filter part test what core's do with
    some, not all, of the part's rows applied: a mod made part of the fix
    our way and nothing else, so the build applies the rest."""
    theirs = tests(base, part.keys)
    for size in range(1, len(part.rows)):
        for done in itertools.combinations(part.rows, size):
            filters = dict(enumerate(copy.deepcopy(override.source.get('filters') or [])))
            for row in done:
                slot = int(row.path[1])
                if row.was is None or len(row.path) == 2:
                    filters[slot] = copy.deepcopy(row.now)
                elif slot in filters:
                    gen.set_at(filters[slot], row.path[2:], row.now)
                else:
                    break
            else:
                if tests({'filters': list(filters.values())}, part.keys) == theirs:
                    return True
    return False


def state(part: Part, override: gen.Override, base: Record) -> str:
    """The part on `base`: as core holds it before the rows or with some
    of a filter part's rows applied (CORE: the build applies the rest), as
    the rows leave it (FIXED), or neither (OTHER); a deleted base is OTHER."""
    if align.deleted(base):
        return OTHER
    if is_script(part):
        return script_state(part.rows[0], base.get('script_text'))[0]
    held = value(part, base)
    row = part.rows[0]
    if not part.keys and row.type in gen.objects.TYPES \
            and gen.objects.item_of(row.type, row.path) is not None:
        # An append is in core's state only when its item is the base's
        # next one.
        if not gen.objects.append_problem(row.type, base, row.path):
            return CORE
        return FIXED if gen.same(held, row.now) else OTHER
    if gen.same(held, value(part, override.source)):
        return CORE
    if gen.same(held, value(part, override.record)):
        return FIXED
    if part.keys and on_the_way(part, override, base):
        return CORE
    return OTHER


def adds(part: Part, override: gen.Override, base: Record) -> int:
    """How many filters the fix adds to `base` for a filter part."""
    return len(tests(override.record, part.keys)) - len(tests(base, part.keys))


def record_problems(rec: Record, base: Record, override: gen.Override) -> list[str]:
    """How the carried `rec` breaks the invariants against its `base`."""
    out: list[str] = []
    found = parts(override)
    keys: frozenset[FilterKey] = frozenset().union(*(p.keys for p in found))
    fields = [p.rows[0] for p in found if not p.keys]

    def others(r: Record) -> list[str]:
        return sorted(json.dumps(f, sort_keys=True) for f in r.get('filters') or []
                      if gen.filter_key(f) not in keys)
    if others(base) != others(rec):
        out.append('a filter no row is on changed')
    bits: dict[tuple[gen.Step, ...], set[str]] = {}
    for row in fields:
        bit = gen.objects.bit_of(row.type, row.path) if row.type in gen.objects.TYPES else None
        if bit is not None:
            bits.setdefault(bit[0], set()).add(bit[1])
    for path in gen.differences({**base, 'filters': None}, {**rec, 'filters': None}):
        flags = next((p for p in bits if path[:len(p)] == p), None)
        if flags is not None:
            changed = (set(gen.objects.tokens(gen.get_at(base, flags)))
                       ^ set(gen.objects.tokens(gen.get_at(rec, flags)))) - bits[flags]
            if changed:
                out.append(f'{gen.field_text(flags)} changed in {", ".join(sorted(changed))}, '
                           'no row logs it')
        elif not any(path[:len(r.path)] == r.path for r in fields):
            out.append(f'{gen.field_text(path)} changed, no row logs it')
    for part in found:
        if is_script(part):
            if rec.get('script_text') != script_state(part.rows[0], base.get('script_text'))[1]:
                out.append(f'{part.rows[0].field} is not the base\'s script with the row\'s fix')
        elif not gen.same(value(part, rec), value(part, override.record)):
            held = value(part, rec)
            shown = json.dumps(held, ensure_ascii=False) if held is not gen.MISSING else 'nothing'
            out.append(f'{", ".join(r.field for r in part.rows)} hold {shown}, not the fix')
    used = [f.get('index') for f in rec.get('filters') or [] if isinstance(f, dict)]
    theirs = [json.dumps(f, sort_keys=True) for f in base.get('filters') or []]
    for item in rec.get('filters') or []:
        if json.dumps(item, sort_keys=True) in theirs:
            continue
        index = item.get('index') if isinstance(item, dict) else None
        shown = json.dumps(item, ensure_ascii=False)
        if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < gen.SLOTS:
            out.append(f'{shown} is in slot {index!r}, not one of 0 to {gen.SLOTS - 1}')
        elif used.count(index) > 1:
            out.append(f'{shown} is in slot {index}, which another filter uses')
    return out


def halves(made: gen.Plan, theirs: dict[gen.Key, gen.Last],
           layer: str) -> list[list[tuple[gen.Key, gen.Override, gen.Last]]]:
    """Each record the log is on with its twin, as (key, core's record,
    the base) per half. Core's overrides of one split line share their
    rows; a twin only a mod splits takes its male line's core record."""
    groups: dict[tuple[int, ...], list[tuple[gen.Key, gen.Override, gen.Last]]] = {}
    for override in made.overrides:
        key = gen.own_key(override)
        group = groups.setdefault(tuple(r.line for r in override.rows), [])
        group.append((key, override, theirs.get(key) or gen.Last(layer, override.source)))
        twin = gen.mod_twin(override, theirs)
        if twin is not None:
            group.append((twin, override, theirs[twin]))
    return list(groups.values())


def where_of(key: gen.Key, rec: Record) -> str:
    kind, topic, _iid = key
    return f'{kind} {rec.get("id")}' + (f' in {topic}' if kind == gen.DIALOGUE else '')


def check(plugin: list[Record], made: gen.Plan, mods: gen.ModPlugins,
          core_dials: dict[str, gen.Last], layer: str = '',
          keep: dict[tuple[str, str, str], str] | None = None) -> Result:
    """The problems of the errata against the log and its bases."""
    theirs = gen.mod_records(mods)
    keep = keep or {}
    carried: dict[gen.Key, Record] = {}
    problems: list[Found] = []
    for key, rec in gen.keyed(plugin):
        if key in carried:
            problems.append(Found('diff', where_of(key, rec), 'carried twice'))
        carried[key] = rec
    seen: set[gen.Key] = set()
    for group in halves(made, theirs, layer):
        judged = []
        for key, override, last in group:
            base = strip_private(last.record)
            judged.append((key, override, base, [(p, state(p, override, base))
                                                 for p in parts(override)]))
        conflict = [f'{base.get("id")} holds {", ".join(r.field for r in p.rows)} another way'
                    for _k, _o, base, states in judged for p, s in states if s == OTHER]
        row = group[0][1].rows[0]
        if not conflict and gen.keep_key(row.type, row.id, row.topic) in keep:
            for _k, override, base, states in judged:
                used = {f.get('index') for f in base.get('filters') or [] if isinstance(f, dict)}
                if sum(adds(p, override, base) for p, s in states if s == CORE and p.keys) \
                        > sum(1 for slot in range(gen.SLOTS) if slot not in used):
                    conflict.append(f'{base.get("id")} lacks the filter slots, and the errata '
                                    'keep lets it yield')
        for key, override, base, states in judged:
            seen.add(key)
            rec = carried.get(key)
            where = where_of(key, base)
            if conflict:
                if rec is not None:
                    problems.append(Found('diff', where, 'carried, but '
                                          + '; '.join(dict.fromkeys(conflict))))
                continue
            needed = any(s == CORE for _p, s in states)
            if rec is None:
                if needed:
                    problems.append(Found('missing', where, 'a part of its base is in core\'s '
                                          'state, but the errata does not carry it'))
                continue
            if not needed:
                problems.append(Found('idle', where, 'its base already holds every part fixed'))
                continue
            for why in record_problems(rec, base, override):
                problems.append(Found('diff', where, why))
    for key, rec in carried.items():
        if key not in seen:
            problems.append(Found('stray', where_of(key, rec), 'no row is on it'))
    dials = {**core_dials, **{k: v for k, v in gen.mod_dials(mods).items() if k in core_dials}}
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
    return Result(problems, len(carried), sum(1 for r in plugin if r.get('type') == 'Dialogue'))


def run(layer: str | None) -> Result:
    layout = tree()
    if layout.errata_plugin(layer) is None:
        return Result([], 0, 0)
    path = gen.plugin_json(layer)
    if not path.is_file():
        return Result([Found('read', str(path.relative_to(layout.root)),
                             'missing: the errata build writes it')], 0, 0)
    try:
        mods = gen.mod_plugins(layer)
        made = gen.plan(gen.read(layout.path(layer, 'errata')), layout.plugin_dirs(layer))
        keep = gen.read_keep(layout.place(layer, 'errata-keep'))
    except gen.ErrataError as error:
        return Result([Found('read', 'errata', str(error))], 0, 0)
    plugin = json.loads(path.read_text(encoding='utf-8'))
    topics = {str(r.get('id')).lower() for r in plugin if r.get('type') == 'Dialogue'}
    dials = gen.core_dials(layout.plugin_dirs(layer), layout.layer(layer).id, topics)
    return check(plugin, made, mods, dials, layout.layer(layer).id, keep)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    result = run(tree().layer(args.layer).id)
    for problem in result.problems:
        print(problem.line())
    print(f'errata-base: {len(result.problems)} problems, {result.records} records, '
          f'{result.dials} dials')
    return 1 if result.problems else 0


if __name__ == '__main__':
    sys.exit(main())
