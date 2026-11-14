"""The errata log against the English masters and core.

DEC-0431(5). For the layer's `errata` log (tools/layout.py) this
check reports, one line each:

  read       the log cannot be read (columns, JSON values, field paths);
  duplicate, type, field, same, missing, twin, core
             a row the generator cannot apply (tools/build/errata.py#plan):
             two rows on one field, a type it cannot copy, a field that is
             text or the record's identity, a KEYS value the field cannot
             take or a null now on any other field, was equal to now, no live core line, a row naming a
             female twin, or a core value (male line or twin) other than was,
             which DEC-0348(3) keeps, or a KEYS field a null was would add;
  script     a script_text row that is not a delimiter fix
             (tools/build/errata.py#delimiter_fix); a core script
             without the master's mis-closed string is a core problem
             (tools/build/errata.py#replay_fix);
  empty      a row whose was is null and that neither adds a field of
             tools/build/errata.py#KEYS nor fills an empty filter slot
             as tools/build/errata.py#empty_slot_problem defines it, or
             adds a filter the game's data does not tie to the line
             (tools/build/errata.py#tie_problem, DEC-0472);
  english    the English master's value is not was, or the record is not in
             the masters (the last master that defines the record decides;
             an id it holds in two topics must pass in each, `check_english`);
             for an empty-slot row, the master has a filter at that place or
             in that slot; for a row adding a KEYS field, the master has it;
             for an append row, its index is not the master's item count;
  ref        an Npc, Creature or Spell record that, as all its rows leave
             it, names an id the masters lack, which the engine would clear
             without a word, a head or hair of another race or sex once a
             row changes the sex or a part, a rank its faction lacks, an
             enum value or effect argument no master uses that way
             (tools/build/objects.py#ref_problems), reported once per record;
  inert      an object row the engine ignores, so it fixes nothing
             (DEC-0475(2), tools/build/objects.py#inert);
  slot       a row inside `filters[N]` whose slot tests another variable
             (ignoring case) or function in core than in the English, so the
             row would change a different filter;
  diff       the generated plugin differs from core's record in a field no
             row logs, a logged field does not hold its row's now, a flag
             bit row's flags string changed in another bit, a split line's
             twin is not generated with it, or a DIAL differs from core's;
  cell       a cell value a row writes (`cell_values`) that starts no name
             a cell can go by in game (`CellNames`), in the masters or the
             layer's chain: the engine would match no cell, as with a
             Spanish name left after DEC-0634;
  unused     a row the plan did not apply.
A Cell row (DEC-0626) takes `missing` and `core` from the plan too; its
`english` is a master's reference of the same object at the same place
that holds another value than was, or no such reference; its `ref` a key
that is no MiscItem of the masters; its `inert` a key on a reference with
neither lock nor trap.
Summary: `errata: N problems, R rows, L lines`. Exit 1 on any problem.

It proves the whole log on core: a row the errata yields to a mod layer
(tools/build/errata.py#judge, DEC-0534) passes the same checks, and is
not unused.

An object row (Npc, Creature, Spell; DEC-0475) passes the same checks as
a dialogue row against the last master that defines its id, plus `ref`
and `inert`.

It reads the English dumps `just align` writes, through the parse cache
(tools/tree/english.py), align's id pairs (<aligned>.ids.tsv,
tools/tree/align.py#IdPair) and the core files that name a logged id.

Usage: python3 -m tools.checks.errata [--layer <id>]
"""
from __future__ import annotations

import argparse
import bisect
import json
import sys
from pathlib import Path
from typing import Any

from tools.build import errata as gen
from tools.build import objects
from tools.build.errata import Problem, Record, Row
from tools.tree.fold import engine_fold
from tools.checks.check_esm_reverts import CELL_FILTERS
from tools.layout import tree
from tools.tree import align, english


# The GameSetting whose value an exterior with neither name nor region
# goes by.
DEFAULT_CELL = 'sdefaultcellname'


class CellNames:
    """Every name a cell can go by in game, in lower case: what OpenMW's
    getCellName returns (references/openmw/apps/openmw/mwworld/worldimp.cpp
    #World::getCellName), an interior's or a named exterior's name, a
    Region's name (its id when it has none) for an unnamed exterior, and
    the value of `sDefaultCellname`. A speaker cell and a cell filter match
    a prefix of it, ignoring case
    (references/openmw/apps/openmw/mwdialogue/filter.cpp#Filter::testPlayer,
    #Filter::getSelectStructBoolean)."""

    def __init__(self) -> None:
        self.names: set[str] = set()
        self.ordered: list[str] = []

    def add(self, rec: Record) -> None:
        """Take the name `rec` gives a cell, if any."""
        kind = rec.get('type')
        if align.deleted(rec):
            return
        if kind == gen.CELL:
            name = rec.get('name')
        elif kind == 'Region':
            name = rec.get('name') or rec.get('id')
        elif kind == 'GameSetting' and str(rec.get('id') or '').lower() == DEFAULT_CELL:
            name = (rec.get('value') or {}).get('data')
        else:
            return
        if name:
            self.names.add(str(name).lower())
            self.ordered = []

    def matches(self, value: str) -> bool:
        """Whether `value` starts some name, ignoring case."""
        if not self.ordered:
            self.ordered = sorted(self.names)
        value = value.lower()
        at = bisect.bisect_left(self.ordered, value)
        return at < len(self.ordered) and self.ordered[at].startswith(value)


def chain_cells(dirs: list[Path], names: CellNames) -> None:
    """Add to `names` what the chain's plugins name: their cells
    (tools/build/errata.py#cell_files), Regions and `sDefaultCellname`."""
    for directory in dirs:
        paths = gen.cell_files(directory) + sorted(directory.glob('*_Region.json')) \
            + sorted(directory.glob('*_GameSetting.json'))
        for path in paths:
            for rec in json.loads(path.read_text(encoding='utf-8')):
                names.add(rec)


def cell_values(made: gen.Plan) -> list[tuple[Row, str, str]]:
    """(row, slot, value) for each cell value a row writes on a line, as
    the plan leaves the line: a `speaker_cell` row's now, and the id of a
    Cell or NotCell filter whose whole, `filter_type` or `id` a row sets.
    Once per row: a split line's twin takes the same value."""
    out: list[tuple[Row, str, str]] = []
    seen: set[int] = set()
    for override in made.overrides:
        if override.source.get('type') != gen.DIALOGUE:
            continue
        for row in override.rows:
            path = row.path
            if row.line in seen:
                continue
            if path == ('speaker_cell',):
                slot, value = row.field, override.record.get('speaker_cell')
            elif path[0] == 'filters' and len(path) > 1 and isinstance(path[1], int) \
                    and (len(path) == 2 or path[2] in ('filter_type', 'id')):
                filters = override.record.get('filters') or []
                item = filters[path[1]] if path[1] < len(filters) else {}
                if item.get('filter_type') not in CELL_FILTERS:
                    continue
                slot, value = f'filters[{path[1]}].id', item.get('id')
            else:
                continue
            seen.add(row.line)
            if value:
                out.append((row, slot, str(value)))
    return out


def check_cells(values: list[tuple[Row, str, str]], names: CellNames) -> list[Problem]:
    """Each cell value a row writes (`cell_values`) starts a name in
    `names`, else the engine matches no cell with it."""
    return [Problem('cell', row.where(), f'{slot} {value!r} starts no cell, region or '
                    'sDefaultCellname name of the masters or the chain')
            for row, slot, value in values if not names.matches(value)]


def english_records(dumps: list[Path], ids: set[str],
                    index: objects.Masters | None = None,
                    cells: CellNames | None = None) -> dict[str, list[Record]]:
    """The live English DialogueInfo of each id in the last master that
    defines it (a master's own copies, if the id sits in two topics). With
    `index`, the same pass indexes the masters' records for object rows;
    with `cells`, it gathers the names a cell goes by (`CellNames`)."""
    found: dict[str, list[Record]] = {}
    for dump in dumps:
        here: dict[str, list[Record]] = {}
        topic: Record = {}
        for rec in english.load(dump):
            kind = rec.get('type')
            if cells is not None and kind in (gen.CELL, 'Region', 'GameSetting'):
                cells.add(rec)
            if kind == 'Dialogue':
                topic = rec
            elif kind == 'DialogueInfo':
                if rec.get('id') in ids:
                    here.setdefault(rec['id'], []).append(dict(rec, _topic=topic.get('id')))
            elif index is not None and kind in objects.INDEXED:
                index.add(rec, dump.stem)
        for iid, recs in here.items():
            found[iid] = [r for r in recs if not align.deleted(r)]
    return found


def english_problems(row: Row, rec: Record, core: Record | None) -> list[tuple[str, str]]:
    """(kind, detail) for each way the English record `rec` disagrees with
    the row: it must hold was; for an empty-slot row, have neither a
    filter at that place nor one in that slot; for a row adding a `KEYS`
    field, lack the field; and for a row inside a filter, test in that
    slot what `core` tests."""
    out: list[tuple[str, str]] = []
    value = gen.get_at(rec, row.path)
    if gen.is_empty_slot(row):
        slot = row.now.get('index') if isinstance(row.now, dict) else None
        if value is not gen.MISSING or any(f.get('index') == slot
                                           for f in rec.get('filters') or []):
            out.append(('english', f'the master has a filter at {row.field} or in slot {slot}'))
    elif gen.adds_key(row):
        if value is not gen.MISSING:
            out.append(('english', f'the master holds {row.field} {json.dumps(value)}; '
                                   'a null was adds it'))
    elif value != row.was:
        held = json.dumps(value) if value is not gen.MISSING else 'nothing'
        out.append(('english', f'the master holds {held}, not the was {json.dumps(row.was)}'))
    if row.path[0] == 'filters' and len(row.path) > 1 and isinstance(row.path[1], int) \
            and core is not None and not gen.is_empty_slot(row):
        slot = row.path[1]
        if gen.slot_key(core, slot) != gen.slot_key(rec, slot):
            out.append(('slot', f'filters[{slot}] is {gen.slot_key(core, slot)} in core but '
                                f'{gen.slot_key(rec, slot)} in the English'))
    return out


def english_of(row: Row, topic: str, found: dict[str, list[Record]],
               pairs: list[align.IdPair]) -> list[Record]:
    """The English records of the row's line: those of its id, or, when the
    masters lack the id because core regenerated it, the record align's
    fallback paired the core line with (`IdPair`) in core's topic `topic`
    (the row's topic column, else the plan's line; empty: any)."""
    if found.get(row.id):
        return found[row.id]
    out: list[Record] = []
    for pair in pairs:
        if pair['id'] == row.id and (
                not topic or engine_fold(pair['topic']) == engine_fold(topic)):
            out += [r for r in found.get(pair['en_id']) or []
                    if engine_fold(str(r['_topic'])) == engine_fold(pair['en_topic'])
                    and r not in out]
    return out


def check_english(rows: list[Row], made: gen.Plan, found: dict[str, list[Record]],
                  pairs: list[align.IdPair] | None = None) -> list[Problem]:
    """Each row against its English record (`english_problems`).

    Bethesda reused a few ids in two topics, and the last master may hold
    both copies; then every copy must pass. The row's topic column names
    core's Spanish topic, and which English copy pairs with it is the topic
    pairing `just align` computes and does not save, so checking every copy
    needs no pairing and is stricter: a row passes only when was is the
    master's value whichever copy is the line's.

    Rejected: picking the copy through the topic pairing (rebuilding it
    costs seconds per run, and it can only pass rows this rule passes or
    fails on a copy that differs, which then needs a look anyway)."""
    out: list[Problem] = []
    cores = {row.line: o.source for o in made.overrides for row in o.rows
             if o.source.get('id') == row.id}
    topics = {row.line: str(o.hit.topic.get('id') or '') for o in made.overrides
              for row in o.rows}
    for row in rows:
        if row.type in objects.TYPES or row.type == gen.CELL:
            continue
        recs = english_of(row, row.topic or topics.get(row.line, ''), found, pairs or [])
        if not recs:
            out.append(Problem('english', row.where(), 'not in the English masters'))
            continue
        seen: set[tuple[str, str]] = set()
        for rec in recs:
            for kind, detail in english_problems(row, rec, cores.get(row.line)):
                if len(recs) > 1:
                    detail += f' (in {rec["_topic"]})'
                if (kind, detail) not in seen:
                    seen.add((kind, detail))
                    out.append(Problem(kind, row.where(), detail))
    return out


def check_objects(rows: list[Row], made: gen.Plan, masters: objects.Masters) -> list[Problem]:
    """Each object row against the last master defining its id (was is the
    master's value; an append's index is the master's item count), and the
    record all its rows make against the masters (`ref`, judged once per
    record, so a sex row and a head row are judged together) and the
    engine (`inert`)."""
    out: list[Problem] = []
    made_by = {row.line: o for o in made.overrides for row in o.rows
               if o.source.get('type') in objects.TYPES}
    for row in rows:
        # A row the plan refuses for its field or values says nothing of
        # the master.
        if row.type not in objects.TYPES or not objects.allowed(row.type, row.path) \
                or objects.value_problem(row.type, row.path, row.was, row.now):
            continue
        rec = masters.record(row.type, row.id)
        if rec is None:
            out.append(Problem('english', row.where(), 'not in the English masters'))
            continue
        if objects.item_of(row.type, row.path) is not None:
            why = objects.append_problem(row.type, rec, row.path)
            if why:
                out.append(Problem('english', row.where(), f'in the master, {why}'))
        else:
            held = objects.read(row.type, rec, row.path)
            if not gen.same(held, row.was):
                shown = json.dumps(held) if held is not gen.MISSING else 'nothing'
                out.append(Problem('english', row.where(),
                                   f'the master holds {shown}, not the was {json.dumps(row.was)}'))
        override = made_by.get(row.line)
        if override is None:
            continue
        why = objects.inert(row.type, override.source, override.record, row.path, masters)
        if why:
            out.append(Problem('inert', row.where(), why))
    for override in made.overrides:
        kind = str(override.source.get('type'))
        if kind not in objects.TYPES or not override.rows:
            continue
        out += [Problem('ref', gen.where(override.rows), why)
                for why in objects.ref_problems(kind, override.record,
                                                [r.path for r in override.rows], masters)]
    return out


Place = tuple[str, tuple[float, ...], tuple[float, ...]]


def place_of(ref: Record) -> Place:
    """What a renamed cell's reference keeps of its English one: its
    object, position and rotation."""
    return (str(ref.get('id') or '').lower(), tuple(ref.get('translation') or ()),
            tuple(ref.get('rotation') or ()))


def english_refs(dumps: list[Path], wanted: set[Place]) -> dict[Place, list[Record]]:
    """The masters' live interior references at each place of `wanted`."""
    found: dict[Place, list[Record]] = {}
    ids = {place[0] for place in wanted}
    for dump in dumps if wanted else []:
        for rec in english.load(dump):
            if rec.get('type') != gen.CELL or not gen.is_interior(rec):
                continue
            for ref in rec.get('references') or ():
                if str(ref.get('id') or '').lower() in ids and not ref.get('deleted') \
                        and place_of(ref) in wanted:
                    found.setdefault(place_of(ref), []).append(ref)
    return found


def check_refs(made: gen.Plan, dumps: list[Path], masters: objects.Masters) -> list[Problem]:
    """Each Cell row against the masters: the master's reference of the
    same object at the same place holds was; now is a MiscItem of the
    masters; and the reference is locked or trapped, or a key does nothing
    (apps/openmw/mwclass/door.cpp#Door::activate)."""
    out: list[Problem] = []
    refs = [o for o in made.overrides if o.key is not None]
    found = english_refs(dumps, {place_of(o.source) for o in refs})
    for override in refs:
        theirs = found.get(place_of(override.source)) or []
        for row in override.rows:
            name = gen.ref_field(row)
            if not theirs:
                out.append(Problem('english', row.where(), 'no reference of this object at '
                                   'this place in the English masters'))
            for ref in theirs:
                if not gen.same(ref.get(name), row.was):
                    out.append(Problem('english', row.where(), f'the master holds '
                                       f'{json.dumps(ref.get(name))}, not the was '
                                       f'{json.dumps(row.was)}'))
            if name == 'key' and not masters.has('MiscItem', str(row.now)):
                out.append(Problem('ref', row.where(), f'key {row.now!r} is no MiscItem of '
                                   'the masters'))
            if name == 'key' and not override.source.get('lock_level') \
                    and not override.source.get('trap'):
                out.append(Problem('inert', row.where(), 'the reference has neither lock nor '
                                   'trap, so a key does nothing'))
    return out


def ref_plugin_problems(records: list[Record], made: gen.Plan) -> list[Problem]:
    """The generated cells differ from core's references only in the logged
    fields, each of which holds its row's now, and each cell is core's
    head."""
    out: list[Problem] = []
    by_key = {o.key: o for o in made.overrides if o.key is not None}
    heads = {o.key[1]: gen.strip_private(o.hit.topic) for o in by_key.values()}
    for rec in records:
        if rec.get('type') == gen.CELL \
                and {k: v for k, v in rec.items() if k != 'references'} != heads.get(
                    'int:' + str(rec.get('name') or '').lower()):
            out.append(Problem('diff', f'Cell {rec.get("name")}', "the cell differs from core's "
                               'name and DATA'))
    seen: set[gen.Key] = set()
    for key, ref in gen.keyed(records):
        if key[0] != gen.CELL:
            continue
        where = f'Cell {key[1]} reference {key[2]}'
        made_by = by_key.get(key)
        if made_by is None:
            out.append(Problem('diff', where, 'a reference no row made'))
            continue
        seen.add(key)
        allowed = [gen.own_path(row) for row in made_by.rows]
        for path in gen.differences(made_by.source, ref):
            if path not in allowed:
                out.append(Problem('diff', where, f'{gen.field_text(path)} changed, no row '
                                   'logs it'))
        for row in made_by.rows:
            if ref.get(gen.ref_field(row)) != row.now:
                out.append(Problem('diff', where, f'{row.field} holds '
                                   f'{ref.get(gen.ref_field(row))!r}, not the now {row.now!r}'))
    out += [Problem('diff', f'Cell {key[1]} reference {key[2]}', 'a row is on it, but the '
                    'plugin lacks it') for key in by_key if key not in seen]
    return out


def object_problems(rec: Record, made_by: gen.Override) -> list[str]:
    """How a generated object record differs from core's beyond its rows."""
    out: list[str] = []
    kind = str(rec.get('type'))
    flags: dict[tuple[gen.Step, ...], str] = {}
    allowed: list[tuple[gen.Step, ...]] = []
    for row in made_by.rows:
        bit = objects.bit_of(kind, row.path)
        if bit is None:
            allowed.append(row.path)
            continue
        allowed.append(bit[0])
        start = flags.get(bit[0], str(gen.get_at(made_by.source, bit[0])))
        flags[bit[0]] = objects.with_bit(start, bit[1], bool(row.now),
                                         objects.BITS[kind][bit[0]][1])
    for path in gen.differences(made_by.source, rec):
        if not any(path[:len(p)] == p for p in allowed):
            out.append(f'{gen.field_text(path)} changed, no row logs it')
    for path, want in flags.items():
        if set(objects.tokens(gen.get_at(rec, path))) != set(objects.tokens(want)):
            out.append(f'{gen.field_text(path)} holds {gen.get_at(rec, path)!r}, not '
                       f'{want!r}: a bit no row logs changed')
    for row in made_by.rows:
        held = objects.read(kind, rec, row.path)
        if not gen.same(held, row.now):
            out.append(f'{row.field} holds {held!r}, not the now {row.now!r}')
    return out


def check_plugin(records: list[Record], made: gen.Plan) -> list[Problem]:
    """The generated records differ from core only in the logged fields,
    each logged field holds its row's now (a removed `KEYS` field is
    absent), and a split line comes with its twin.

    A split line is a male line whose twin follows it in core
    (tools/tree/align.py#is_split_male), not any line testing PcSex 0: a
    master's own PcSex 0 line has no twin to bring."""
    out: list[Problem] = []
    by_key = {(engine_fold(str(o.hit.topic.get('id'))), str(o.source.get('id'))): o
              for o in made.overrides if o.key is None}
    topics = {engine_fold(str(o.hit.topic.get('id'))): gen.strip_private(o.hit.topic)
              for o in made.overrides if o.key is None}
    things = {(str(o.source.get('type')), str(o.source.get('id'))): o for o in made.overrides
              if o.source.get('type') in objects.TYPES}
    ids = {str(r.get('id')) for r in records if r.get('type') == 'DialogueInfo'}
    current = ''
    out += ref_plugin_problems(records, made)
    for rec in records[1:]:
        where = f'{rec.get("type")} {rec.get("id")}'
        if rec.get('type') == gen.CELL:
            continue
        if rec.get('type') in objects.TYPES:
            thing = things.get((str(rec.get('type')), str(rec.get('id'))))
            if thing is None:
                out.append(Problem('diff', where, 'a record no row made'))
                continue
            out += [Problem('diff', where, why) for why in object_problems(rec, thing)]
            continue
        if rec.get('type') == 'Dialogue':
            current = engine_fold(str(rec.get('id')))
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
        for row in made_by.rows:
            held = gen.get_at(rec, row.path)
            want = gen.MISSING if gen.removes_key(row) else row.now
            if row.path != gen.SCRIPT_FIELD and held != want:
                out.append(Problem('diff', where, f'{row.field} holds '
                                   f'{held!r}, not the now {want!r}'))
        if made_by.hit.twin() is not None and align.twin_id(str(rec.get('id'))) not in ids:
            out.append(Problem('diff', where, 'a split line generated without its twin'))
    return out


def run(layer: str | None) -> tuple[list[Problem], int, int]:
    """(problems, rows, generated lines) for the layer."""
    layout = tree()
    if layout.errata_plugin(layer) is None:
        return [], 0, 0
    dumps = [layout.english(m) for m in layout.masters(layer)]
    ids = Path(align.id_pairs_path(str(layout.aligned(layer))))
    missing = [str(d) for d in dumps + [ids] if not d.is_file()]
    if missing:
        raise SystemExit(f'errata: no {", ".join(missing)}; run `just align`')
    try:
        records, made = gen.generate(layer, dumps)
    except gen.ErrataError as error:
        return [Problem('read', str(layout.place(layer, 'errata')), str(error))], 0, 0
    rows = gen.read(layout.path(layer, 'errata'))
    logged = {r.id for r in rows if r.type == gen.DIALOGUE}
    pairs = [p for p in align.read_id_pairs(ids) if p['id'] in logged]
    # The masters' object index costs a pass over every record: only for
    # a log with object rows.
    index = (objects.Masters() if any(r.type in objects.TYPES or r.type == gen.CELL
                                      for r in rows) else None)
    # The cell names cost a look at each master record: only for a log
    # that writes a cell value.
    values = cell_values(made)
    cells = CellNames() if values else None
    problems = list(made.problems)
    problems += check_english(rows, made,
                              english_records(dumps, logged | {p['en_id'] for p in pairs}, index,
                                              cells),
                              pairs)
    if cells is not None:
        chain_cells(layout.plugin_dirs(layer), cells)
        problems += check_cells(values, cells)
    if index is not None:
        problems += check_objects(rows, made, index)
        problems += check_refs(made, dumps, index)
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
    print(f'errata: {len(problems)} problems, {rows} rows, {lines} lines')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
