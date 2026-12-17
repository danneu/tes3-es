"""Each layer's errata against the chain it is built on (DEC-0534).

The build judges each record whole and carries it only with its whole
fix (tools/build/errata.py#judge). This check proves what the build
wrote, from the log, core's plugins, each mod layer's shipped overlay
and each errata's JSON, without the build's judgment (TOOL-0535). Core's
errata is judged on core alone; a mod layer's on core and its English
chain, each mod ancestor's overlay and then its own on its English mod, as
the build reads it (tools/build/errata.py#on_english, plan/261111-1730/D7,
plan/261126-1044/D10). It splits each
record's rows into parts as the build's units are defined (`parts`) and finds each part's state on each
base itself (`state`). It reports, one line each:

  diff     a carried record that differs from its base in a field no row
           is on, in a flags bit no row logs, or in a filter no row is
           on; whose part is not in the fixed state (a script, the base's
           with the fix replayed); whose added filter is outside the slots
           or in a used one; that is carried twice; or whose record or
           twin has a part a mod holds another way, so the build must
           yield it; in a mod layer's errata, a record carried for the
           mod's sake (yielded or already fixed) that is not its base;
  missing  a record (or one half of a split line) the build must carry:
           every part of every half in core's state, on the way to the
           fix or fixed, and one of its own not yet fixed; a record the
           errata keep lets yield for want of filter slots is not; in a
           mod layer's errata, every half of each group with a half the
           overlay defines and core's errata carries
           (plan/261111-1730/D4, `in_scope`);
  idle     a carried record whose base already holds every part fixed;
  stray    a record no row is on, or one outside a mod layer's scope;
  dial     a DIAL that differs from the topic's last definition in what
           tes3conv writes (`dial_fields`);
  cell     a cell whose name and DATA are not its last definition's, or
           that holds another field (tools/build/errata.py#cell_head);
  header   masters other than its layer's chain
           (plan/261111-1730/D2, D3; `masters`);
  read     an errata's JSON, or a mod layer's overlay or English mod,
           cannot be read.
Summary: `errata-base: N problems, R records, D dials`, over every
errata. Exit 1 on any problem.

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
from tools.tree.fold import engine_fold
from tools.layout import Layer, tree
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
    return gen.get_at(rec, gen.own_path(row))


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
    if gen.gone(base):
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
        elif not any(path[:len(gen.own_path(r))] == gen.own_path(r) for r in fields):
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
    kind, topic, iid = key
    if kind == gen.CELL:
        return f'reference {iid} {rec.get("id")} in {topic}'
    return f'{kind} {rec.get("id")}' + (f' in {topic}' if kind == gen.DIALOGUE else '')


Group = list[tuple[gen.Key, gen.Override, gen.Last]]


def in_scope(group: Group, own: str, wanted: set[gen.Key]) -> bool:
    """Whether a mod layer's errata carries the group (plan/261111-1730/D4):
    a half whose base is the layer's own overlay (`own`), not core's or a
    mod ancestor's (plan/261126-1044/D10), is judged against a record
    core's errata carries (`wanted`): a twin only a mod splits, against
    its male line."""
    return any(last.layer == own and gen.own_key(override) in wanted
               for _key, override, last in group)


def check(plugin: list[Record], made: gen.Plan, mods: gen.ModPlugins,
          core_dials: dict[str, gen.Last], layer: str = '',
          keep: dict[tuple[str, str, str], str] | None = None,
          wanted: set[gen.Key] | None = None) -> Result:
    """The problems of an errata against the log and its bases. With
    `wanted`, the keys core's errata carries, it is a mod layer's errata on
    `mods`, its English chain, the layer's own overlay last: it carries
    exactly the groups `in_scope`, each half the build yields or already
    holds fixed as its base, unchanged."""
    theirs = gen.mod_records(made, mods)
    own = mods[-1][0] if mods else layer
    keep = keep or {}
    carried: dict[gen.Key, Record] = {}
    problems: list[Found] = []
    for key, rec in gen.keyed(plugin):
        if key in carried:
            problems.append(Found('diff', where_of(key, rec), 'carried twice'))
        carried[key] = rec
    seen: set[gen.Key] = set()
    for group in halves(made, theirs, layer):
        if wanted is not None and not in_scope(group, own, wanted):
            continue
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
            if wanted is not None and rec is None:
                problems.append(Found('missing', where, 'the overlay defines a half of its '
                                      'group that core\'s errata carries, but this errata does '
                                      'not carry it'))
                continue
            if wanted is not None and (conflict or not any(s == CORE for _p, s in states)):
                assert rec is not None
                if strip_private(rec) != base:
                    problems.append(Found('diff', where, 'carried for the mod\'s sake (yielded '
                                          'or already fixed), but not as its base'))
                continue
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
            problems.append(Found('stray', where_of(key, rec), 'no row is on it' if wanted is None
                                  else 'no row is on it, or the overlay defines none of its '
                                       'group that core\'s errata carries'))
    dials = {**core_dials, **{k: v for k, v in gen.mod_dials(mods).items() if k in core_dials}}
    for rec in plugin:
        if rec.get('type') != 'Dialogue':
            continue
        name = engine_fold(str(rec.get('id')))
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
    heads = {o.key[1]: gen.Last(layer, o.hit.topic) for o in made.overrides if o.key is not None}
    heads.update({k: v for k, v in gen.mod_cells(mods).items() if k in heads})
    for rec in plugin:
        if rec.get('type') != gen.CELL:
            continue
        head = heads.get('int:' + str(rec.get('name') or '').lower())
        mine = {k: v for k, v in rec.items() if k != 'references'}
        if head is None:
            problems.append(Found('cell', f'Cell {rec.get("name")}', 'no row is on a reference '
                                  'of it'))
        elif mine != strip_private(head.record):
            problems.append(Found('cell', f'Cell {rec.get("name")}', f'{last_of(head)} defines '
                                  'it last with another name or DATA, or the errata writes '
                                  f'another field: {json.dumps(mine, ensure_ascii=False)}'))
    return Result(problems, len(carried), sum(1 for r in plugin if r.get('type') == 'Dialogue'))


def last_of(last: gen.Last) -> str:
    return last.layer or 'core'


def masters(layer: str) -> list[str]:
    """The masters a layer's errata names, from the layers' declarations
    alone, not from the build's header code (plan/261111-1730/PO4): the
    root's English masters and plugins (plan/261111-1730/D2), then for a
    mod layer core's errata and each English mod and overlay of its chain,
    a mod ancestor's first (plan/261111-1730/D3, plan/261126-1044/D10)."""
    layout = tree()
    root = layout.layer().id
    names = [f'{m}.esm' for m in layout.masters(root)] + layout.content(root)
    if layout.layer(layer).mod is not None:
        names.append(f'{layout.errata_plugin(root)}.esp')
        for item in chain(layer):
            names += [str(item.mod), str(item.overlay)]
    return names


def chain(layer: str) -> list[Layer]:
    """A mod layer's English chain: each mod ancestor, then the layer."""
    return [item for item in tree().ancestry(layer) if item.mod is not None]


def check_errata(plugin: list[Record], made: gen.Plan, mods: gen.ModPlugins, layer: str,
                 keep: dict[tuple[str, str, str], str],
                 wanted: set[gen.Key] | None = None) -> Result:
    """`check` on one errata, with the DIALs of core's plugins (`layer`
    is the root layer's id) its topics name."""
    topics = {engine_fold(str(r.get('id'))) for r in plugin if r.get('type') == 'Dialogue'}
    dials = gen.core_dials(tree().plugin_dirs(layer), layer, topics)
    return check(plugin, made, mods, dials, layer, keep, wanted)


def run(layer: str | None) -> Result:
    """Every errata of the layer's errata set (tools/layout.py#Tree.errata_set):
    core's on core alone, then each mod layer's on its English chain, each
    mod ancestor's overlay then its own (`check` with `wanted`), whether or
    not the build wrote one: a mod layer with groups in scope must have one.
    A set head's run judges its set's alone; core's run judges core's
    (plan/261126-1044/FU9)."""
    layout = tree()
    root = layout.translation(layer)
    if layout.errata_plugin(root) is None:
        return Result([], 0, 0)
    path = gen.plugin_json(root)
    if not path.is_file():
        return Result([Found('read', str(path.relative_to(layout.root)),
                             'missing: the errata build writes it')], 0, 0)
    try:
        made = gen.plan(gen.read(layout.path(root, 'errata')), layout.plugin_dirs(root))
        keep = gen.read_keep(layout.place(root, 'errata-keep'))
    except gen.ErrataError as error:
        return Result([Found('read', 'errata', str(error))], 0, 0)
    core = json.loads(path.read_text(encoding='utf-8'))
    wanted = {key for key, _rec in gen.keyed(core)}
    out = Result([], 0, 0)
    jobs: list[tuple[str, list[Record], gen.ModPlugins, set[gen.Key] | None]] = \
        [(root, core, [], None)] if layout.layer(layer).id == root else []
    loaded: dict[str, list[Record]] = {}
    for item in layout.errata_set(layer):
        if item.mod is None:
            continue
        try:
            loaded[item.id] = gen.on_english(item.id)
        except gen.ErrataError as error:
            out.problems.append(Found('read', item.id, str(error)))
            continue
        # A mod ancestor comes first in that order; one that could not be
        # read is already a problem.
        if any(a.id not in loaded for a in chain(item.id)):
            continue
        mine = gen.plugin_json(item.id)
        plugin = json.loads(mine.read_text(encoding='utf-8')) if mine.is_file() else []
        jobs.append((item.id, plugin, [(a.id, loaded[a.id]) for a in chain(item.id)], wanted))
    for name, plugin, mods, scope in jobs:
        stem = layout.errata_plugin(name)
        found = check_errata(plugin, made, mods, root, keep, scope)
        heads = [r for r in plugin if r.get('type') == 'Header']
        names = [str(m[0]) for m in (heads[0].get('masters') or [])] if heads else []
        if plugin and names != masters(name):
            found.problems.append(Found('header', 'masters', f'{names}, not {masters(name)}'))
        out.problems += [Found(p.kind, f'{stem}: {p.where}', p.detail) for p in found.problems]
        out.records += found.records
        out.dials += found.dials
    return out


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
