"""A mod layer's shipped plugin: its build's records as an overlay on the English mod.

plan/261111-1152/D1-D3. The build (tools/mods/generate.py) writes the
records that give the Spanish end state over the masters and the parent
alone; the checks that read them replay them so, in the English mod's
place and under its name (tools/layout.py#Layer.mod). The shipped plugin
instead loads on top of the English mod, under its own name
(tools/layout.py#overlay_name), wherever the English mod sits after its
own masters. So it must also undo what the English mod writes and the
build does not restate. The rule needs only the two plugins' own records
(plan/261111-1152/D2): the plugin writes every record the English mod
writes, live or as a delete, save the lines of a topic it deletes.
`records` makes the shipped records from the build's:

  masters  the build's, then the English mod with its size, so the engine
           refuses the plugin without it or before it (plan/261111-1152/I4);
  RefNums  each reference the build owns keeps the English mod's RefNum
           (plan/261111-1152/D3): the build owns only the references the
           mod adds;
  topics   a DELETED dialogue for each topic the mod writes whose id the
           build does not write (one core or the layer renames);
  cells    for each cell the mod writes under a key the build does not
           write (an interior core renames or erases, or one the mod adds
           and the layer renames, tools/mods/cells.py#read_own), the
           parent's own record of it, or the mod's for one the layer
           renames, references left out, then a delete of each
           reference the mod writes there, under the English record's
           object id: the engine drops a delete whose object it cannot find
           (plan/261111-1152/E14,
           apps/openmw/mwworld/cellstore.cpp#CellStore::loadRef);
  grids    for each path grid the mod writes under a key the build does
           not write, the parent's grid there, else a delete of the mod's;
  lines    each INFO twice: first with a prev_id no plugin holds
           (`NOWHERE`), then as built. OpenMW keeps a known line in place
           when its prev_id is unchanged
           (components/esm3/infoorder.hpp#InfoOrder::insertInfo), so a line
           the English mod already placed would stay where the mod put it;
           the first copy moves it, and the second puts it in its place
           (plan/261111-1152/E7). Each topic's lines go in the order of
           their prev_id chain (`chained`), so each second copy follows a
           line already in its place.

`uncovered` is the rule as a check: what the English mod writes that the
shipped records do not, and each reference delete whose object is not the
English reference's (plan/261111-1152/PO1, plan/261111-1152/PO3).
"""
from __future__ import annotations

from typing import Any

from tools.checks.check_esm_reverts import header_masters
from tools.layout import Tree
from tools.mods import merge, source as mod_source

Record = dict[str, Any]
Key = tuple[Any, ...]

# The prev_id of each line's first copy: no plugin holds an INFO of this id.
NOWHERE = '__tes3-es overlay__'


class OverlayError(ValueError):
    """The build's records and the English mod cannot make an overlay."""


def english_file(layout: Tree, layer: str,
                 source: mod_source.Source | None = None) -> tuple[merge.File, int]:
    """The layer's pinned English mod as a content file, and its size."""
    item = layout.layer(layer)
    source = source or mod_source.load(layout, item.id)
    if merge.fold(source.pin.file) != merge.fold(item.mod):
        raise OverlayError(f'layer {item.id} names the mod {item.mod}, its pin {source.pin.file}')
    return merge.File(source.pin.file, header_masters(source.records),
                      [r for r in source.records if r.get('type') not in ('Header', 'TES3')]
                      ), source.pin.size


def records(built: list[Record], english: merge.File, size: int,
            base: list[merge.File], renamed: frozenset[str] = frozenset()) -> list[Record]:
    """The shipped plugin's records, header first (module doc), from the
    build's `built` and the English mod. `base` is the English masters and
    the parent's plugins in load order, which hold each cell's own record.
    `renamed` are the keys of the interiors the mod adds and the layer
    renames (tools/mods/cells.py#World.own_keys)."""
    if not built or built[0].get('type') != 'Header':
        raise OverlayError('the built records start with no header')
    head = built[0]
    masters = [list(m) for m in head.get('masters') or []] + [[english.name, size]]
    places = {merge.fold(m[0]): n + 1 for n, m in enumerate(masters)}
    if len(places) != len(masters):
        raise OverlayError(f'the build already names {english.name} as a master')
    mine = places[merge.fold(english.name)]

    def english_index(ref: Record) -> int:
        """The overlay's mast_index of an English reference's RefNum."""
        index = int(ref.get('mast_index') or 0)
        owner = english.masters[index - 1] if 0 < index <= len(english.masters) else english.name
        if merge.fold(owner) not in places:
            raise OverlayError(f'the build names no master {owner}, which owns the English '
                               f'reference {ref.get("refr_index")} {ref.get("id")}')
        return places[merge.fold(owner)]

    body = built[1:]
    topics = {merge.fold(r.get('id')) for r in body if r.get('type') == 'Dialogue'}
    cells = {merge.cell_key(r) for r in body if r.get('type') == 'Cell'}
    out: list[Record] = []
    seen: set[str] = set()
    for rec in english.records:
        if rec.get('type') != 'Dialogue':
            continue
        key = merge.fold(rec.get('id'))
        if key not in topics and key not in seen:
            seen.add(key)
            out.append({'type': 'Dialogue', 'flags': 'DELETED', 'id': rec.get('id'),
                        'dialogue_type': rec.get('dialogue_type')})
    grids = {merge.grid_key(r) for r in body if r.get('type') == 'PathGrid'}
    lost = [r for r in english.records if r.get('type') == 'Cell' and merge.cell_key(r) not in cells]
    lost_grids = [r for r in english.records
                  if r.get('type') == 'PathGrid' and merge.grid_key(r) not in grids]
    if lost or lost_grids:
        parent = merge.load_cells(base, watch=frozenset(merge.cell_key(r) for r in lost))
        for rec in lost:
            key = merge.cell_key(rec)
            if key in parent.cells:
                held = parent.cells[key].record
            elif key in renamed:
                held = rec
            else:
                raise OverlayError(f'the mod writes the cell {key[4:]!r}, which neither the build '
                                   'nor the parent writes')
            fields = {k: v for k, v in held.items() if k != 'references'}
            out.append(dict(fields, references=[
                dict(ref, mast_index=english_index(ref), deleted=True)
                for ref in rec.get('references') or []]))
        # A grid lands in an interior the English mod itself adds too.
        interiors = parent.interiors | {
            merge.cell_key(r) for r in english.records
            if r.get('type') == 'Cell' and merge.cell_key(r).startswith('int:')}
        for rec in lost_grids:
            found = parent.grids.get(merge.grid_key(rec, interiors))
            out.append(found[0] if found is not None else dict(rec, flags='DELETED'))
    for rec in chained(body):
        if rec.get('type') == 'Cell' and rec.get('references'):
            rec = dict(rec, references=[
                ref if int(ref.get('mast_index') or 0) else dict(ref, mast_index=mine)
                for ref in rec['references']])
        elif rec.get('type') == 'DialogueInfo':
            out.append(dict(rec, prev_id=NOWHERE))
        out.append(rec)
    return [dict(head, masters=masters, num_objects=len(out))] + out


def chained(records: list[Record]) -> list[Record]:
    """The records with each topic's INFOs in the order of their prev_id
    chain: a line whose prev_id names a later line of the same topic waits
    until that line is out; the others keep their order. Each line's second
    copy then goes after a line already in its place."""
    out: list[Record] = []
    group: list[Record] = []

    def flush() -> None:
        pending = {merge.fold(rec.get('id')) for rec in group}
        waiters: dict[str, list[Record]] = {}
        held = 0

        def emit(first: Record) -> None:
            nonlocal held
            stack = [first]
            while stack:
                rec = stack.pop()
                out.append(rec)
                pending.discard(merge.fold(rec.get('id')))
                later = waiters.pop(merge.fold(rec.get('id')), [])
                held -= len(later)
                stack.extend(reversed(later))

        for rec in group:
            prev = merge.fold(rec.get('prev_id'))
            if prev in pending:
                waiters.setdefault(prev, []).append(rec)
                held += 1
            else:
                emit(rec)
        if held:
            raise OverlayError('the lines ' + ', '.join(
                str(r.get('id')) for rest in waiters.values() for r in rest)
                + ' name each other as prev_id')
        group.clear()

    for rec in records:
        if rec.get('type') == 'DialogueInfo':
            group.append(rec)
            continue
        flush()
        out.append(rec)
    flush()
    return out


def store_keys(item: merge.File) -> dict[Key, Record]:
    """Every store key a content file writes, live or as a delete, with
    the record that writes it last: a topic, a line under its topic, a
    cell, a reference in its cell by RefNum, a path grid, a flat record."""
    out: dict[Key, Record] = {}
    topic = ''
    for rec in item.records:
        kind = rec.get('type')
        if kind == 'Dialogue':
            topic = merge.fold(rec.get('id'))
            out[('Dialogue', topic)] = rec
        elif kind == 'DialogueInfo':
            out[('DialogueInfo', topic, merge.fold(rec.get('id')))] = rec
        elif kind == 'Cell':
            cell = merge.cell_key(rec)
            out[('Cell', cell)] = rec
            for ref in rec.get('references') or []:
                out[('Reference', cell, *merge.ref_num(ref, item.name, item.masters))] = ref
        elif kind == 'PathGrid':
            out[('PathGrid', merge.grid_key(rec))] = rec
        elif kind not in ('Header', 'TES3'):
            flat = merge.flat_key(rec)
            out[flat if flat is not None else (str(kind), str(rec.get('id', rec.get('grid'))))] = rec
    return out


def show(key: Key) -> str:
    return ':'.join(str(part) for part in key)


def uncovered(shipped: list[Record], name: str, english: merge.File) -> list[str]:
    """Where the shipped records `shipped` of the plugin `name` break the
    rule of plan/261111-1152/D2 against the English mod (module doc): each
    store key the mod writes that they do not, a line of a topic they
    delete aside, and each reference they delete under another object than
    the mod's."""
    plugin = merge.File(name, header_masters(shipped),
                        [r for r in shipped if r.get('type') not in ('Header', 'TES3')])
    theirs = store_keys(english)
    ours = store_keys(plugin)
    dropped = {key[1] for key, rec in ours.items()
               if key[0] == 'Dialogue' and merge.deleted(rec)}
    out: list[str] = []
    for key, rec in theirs.items():
        if key[0] == 'DialogueInfo' and key[1] in dropped:
            continue
        mine = ours.get(key)
        if mine is None:
            out.append(f'{show(key)}: {english.name} writes it, {name} does not')
        elif key[0] == 'Reference' and mine.get('deleted') and \
                merge.fold(mine.get('id')) != merge.fold(rec.get('id')):
            out.append(f'{show(key)}: {name} deletes {mine.get("id")!r}, {english.name} places '
                       f'{rec.get("id")!r}; the engine drops a delete of another object')
    return out
