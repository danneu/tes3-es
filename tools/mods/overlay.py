"""A mod layer's shipped plugin: its build's records as an overlay on the English mod.

plan/261111-1152/D1-D3. The build (tools/mods/generate.py) writes the
records that give the Spanish end state over the masters and the parent
alone; the checks that read them replay them so, in the English mod's
place and under its name (tools/layout.py#Layer.mod). The shipped plugin
instead loads on top of the English mod, under its own name
(tools/layout.py#overlay_name), wherever the English mod sits after its
own masters. So it must also undo what the English mod writes and the
build does not restate. The rule needs only the two plugins' own records
and the parent's (plan/261111-1152/D2, plan/261113-0850/D2): the plugin
writes every record the English mod writes, live or as a delete, save the
lines of a topic it deletes, the world records (`WORLD`) and each record it
would only restate, which it leaves to the English mod. `records` makes the
shipped records from the build's:

  masters  the build's, then the English mod with its size, so the engine
           refuses the plugin without it or before it (plan/261111-1152/I4);
  topics   a DELETED dialogue for each topic the mod writes whose id the
           build does not write (one core or the layer renames);
  world    no layer changes a cell, path grid, land or region (DEC-0634,
           TOOL-0635), so the build writes each as the mod has it, and the
           plugin writes none: a restated cell would undo what a plugin
           loaded between the two changed (DEC-0626). A world record the
           build writes otherwise than the mod, or that only one of them
           writes, is an error (`same_world`). So the plugin places no
           reference, and a save's RefNums stay the English mod's;
  flat     a record the build writes as the mod does, under the same store
           key, is left out for the same reason (`restates`), unless a core
           plugin writes that key (`core_keys`): the English mod may load
           before core, and only our plugin then puts the mod's record back;
  lines    each INFO twice: first with a prev_id no plugin holds
           (`NOWHERE`), then as built. OpenMW keeps a known line in place
           when its prev_id is unchanged
           (components/esm3/infoorder.hpp#InfoOrder::insertInfo), so a line
           the English mod already placed would stay where the mod put it;
           the first copy moves it, and the second puts it in its place
           (plan/261111-1152/E7). Each topic's lines go in the order of
           their prev_id chain (`chained`), so each second copy follows a
           line already in its place.

Dialogue is outside the flat rule: every topic and line ships, each line
twice (plan/261113-0850/F7).

`uncovered` is the rule as a check, stated over store keys rather than
records: each key the English mod writes that the shipped records do not,
unless it is a world key the build holds as the mod does or a flat key the
build holds as the mod does and no core plugin writes; each world record
they hold; and each flat record they hold that the mod writes alike and no
core plugin writes (plan/261111-1152/PO1, plan/261113-0850/D5).

`on_english` is the other way round: what the store holds of the two once
the shipped plugin loads on the English mod, which the errata reads
(plan/261113-0850/D4).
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


# The record types no layer changes (DEC-0634, TOOL-0635), which the
# shipped plugin leaves to the English mod (plan/261113-0850/D2). Land and
# its textures go together: a Landscape's texture indices count its own
# file's LandscapeTexture records (TOOL-0624).
WORLD = ('Cell', 'PathGrid', 'Landscape', 'LandscapeTexture', 'Region')


def world_key(rec: Record) -> Key | None:
    """A world record's store key (tools/mods/merge.py), or None for any
    other record."""
    kind = rec.get('type')
    if kind == 'Cell':
        return (kind, merge.cell_key(rec))
    if kind == 'PathGrid':
        return (kind, merge.grid_key(rec))
    return merge.flat_key(rec) if kind in WORLD else None


def as_written(rec: Record, item: merge.File) -> Any:
    """A world record as its file writes it into the store: a Cell's
    references by RefNum, each without its `mast_index`, which counts the
    file's own masters (`tools/mods/merge.py#ref_num`)."""
    if rec.get('type') != 'Cell':
        return rec
    number = merge.ref_nums(item)
    refs = sorted(((number(ref), {k: v for k, v in ref.items() if k != 'mast_index'})
                   for ref in rec.get('references') or []), key=lambda pair: pair[0])
    return ({k: v for k, v in rec.items() if k != 'references'}, refs)


def same_world(built: merge.File, english: merge.File) -> None:
    """Refuse a world record the build writes otherwise than the English
    mod, or that only one of them writes: the shipped plugin leaves every
    one to the mod (module doc), so the build's would be lost."""
    def written(item: merge.File) -> dict[Key, list[Record]]:
        out: dict[Key, list[Record]] = {}
        for rec in item.records:
            key = world_key(rec)
            if key is not None:
                out.setdefault(key, []).append(rec)
        return out

    ours, theirs = written(built), written(english)
    for key in sorted(ours.keys() | theirs.keys(), key=show):
        if key not in ours:
            raise OverlayError(f'the mod writes {show(key)}, which the build does not')
        if key not in theirs:
            raise OverlayError(f'the build writes {show(key)}, which the mod does not; no '
                               'layer adds a cell, path grid, land or region')
        if [as_written(rec, built) for rec in ours[key]] != [
                as_written(rec, english) for rec in theirs[key]]:
            raise OverlayError(f'the build writes {show(key)} otherwise than the mod; no layer '
                               'changes a cell, path grid, land or region (DEC-0634)')


def core_keys(files: list[merge.File]) -> frozenset[Key]:
    """The flat store keys (`tools/mods/merge.py#flat_key`) the core plugins
    `files` write, live or as a delete. A record under one of them ships
    even when it equals the English mod's (plan/261113-0850/D2, F4)."""
    return frozenset(key for item in files for rec in item.records
                     if (key := merge.flat_key(rec)) is not None)


def flat_records(item: merge.File) -> dict[Key, Record]:
    """Each flat record (not dialogue, not world) a file writes, by store
    key, the last one where it writes a key twice."""
    return {key: rec for rec in item.records
            if rec.get('type') not in WORLD and (key := merge.flat_key(rec)) is not None}


def restates(rec: Record, english: dict[Key, Record], core: frozenset[Key]) -> bool:
    """Whether the shipped plugin leaves the built flat record `rec` to the
    English mod, whose flat records are `english`: the mod writes its key
    alike and no core plugin writes it (plan/261113-0850/D2)."""
    key = merge.flat_key(rec)
    return key is not None and key not in core and english.get(key) == rec


def english_file(layout: Tree, layer: str,
                 source: mod_source.Source | None = None,
                 world: bool = True) -> tuple[merge.File, int]:
    """The layer's pinned English mod as a content file, and its size;
    `world` as tools/mods/source.py#load takes it."""
    item = layout.layer(layer)
    source = source or mod_source.load(layout, item.id, world)
    if merge.fold(source.pin.file) != merge.fold(item.mod):
        raise OverlayError(f'layer {item.id} names the mod {item.mod}, its pin {source.pin.file}')
    return merge.File(source.pin.file, header_masters(source.records),
                      [r for r in source.records if r.get('type') not in ('Header', 'TES3')]
                      ), source.pin.size


def records(built: list[Record], english: merge.File, size: int,
            core: frozenset[Key]) -> list[Record]:
    """The shipped plugin's records, header first (module doc), from the
    build's `built`, the English mod and the flat keys the core plugins
    write (`core_keys`)."""
    if not built or built[0].get('type') != 'Header':
        raise OverlayError('the built records start with no header')
    head = built[0]
    masters = [list(m) for m in head.get('masters') or []] + [[english.name, size]]
    places = {merge.fold(m[0]): n + 1 for n, m in enumerate(masters)}
    if len(places) != len(masters):
        raise OverlayError(f'the build already names {english.name} as a master')
    body = built[1:]
    # The build replays the mod in its place and under its name, so a
    # reference it owns is the mod's.
    same_world(merge.File(english.name, [str(m[0]) for m in head.get('masters') or []], body),
               english)
    topics = {merge.fold(r.get('id')) for r in body if r.get('type') == 'Dialogue'}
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
    theirs = flat_records(english)
    for rec in chained(body):
        kind = rec.get('type')
        if kind in WORLD:
            continue
        if kind == 'DialogueInfo':
            out.append(dict(rec, prev_id=NOWHERE))
        elif kind != 'Dialogue' and restates(rec, theirs, core):
            continue
        out.append(rec)
    return [dict(head, masters=masters, num_objects=len(out))] + out


def on_english(shipped: list[Record], english: merge.File) -> list[Record]:
    """The shipped plugin's records on its English mod, as one record list
    under the plugin's header: each English record the plugin leaves
    standing, then the plugin's own, so the last definition of each key
    is the one that loads, a delete included (tools/mods/merge.py). A
    DELETED dialogue of the plugin erases the English topic with its lines,
    as the engine does, so none comes back. Each English reference's
    `mast_index` is rewritten against the plugin's masters, so the one
    header names every reference's file.

    Rejected: the store `merge.load` returns (it keeps no delete, and the
    errata carries a delete as a delete)."""
    if not shipped or shipped[0].get('type') != 'Header':
        raise OverlayError('the shipped records start with no header')
    head, body = shipped[0], shipped[1:]
    places = {merge.fold(m[0]): n + 1 for n, m in enumerate(head.get('masters') or [])}
    owners = [places.get(merge.fold(m)) for m in english.masters]
    mine = places.get(merge.fold(english.name))
    if mine is None:
        raise OverlayError(f'the plugin does not master {english.name}')

    def placed(ref: Record) -> Record:
        index = int(ref.get('mast_index') or 0)
        place = owners[index - 1] if 0 < index <= len(owners) else mine
        if place is None:
            raise OverlayError(f'reference {ref.get("refr_index")} {ref.get("id")}: the plugin '
                               f'does not master {english.masters[index - 1]}')
        return ref if place == index else dict(ref, mast_index=place)

    erased = {merge.fold(r.get('id')) for r in body
              if r.get('type') == 'Dialogue' and merge.deleted(r)}
    out: list[Record] = [head]
    topic = ''
    for rec in english.records:
        kind = rec.get('type')
        if kind == 'Dialogue':
            topic = merge.fold(rec.get('id'))
        if kind in ('Dialogue', 'DialogueInfo') and topic in erased:
            continue
        if kind == 'Cell' and rec.get('references'):
            rec = dict(rec, references=[placed(ref) for ref in rec['references']])
        out.append(rec)
    return out + body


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
    number = merge.ref_nums(item)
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
                out[('Reference', cell, *number(ref))] = ref
        elif kind == 'PathGrid':
            out[('PathGrid', merge.grid_key(rec))] = rec
        elif kind not in ('Header', 'TES3'):
            flat = merge.flat_key(rec)
            out[flat if flat is not None else (str(kind), str(rec.get('id', rec.get('grid'))))] = rec
    return out


def show(key: Key) -> str:
    return ':'.join(str(part) for part in key)


def unplaced(key: Key, rec: Record) -> Any:
    """A store key's record as the key holds it: a cell's header without its
    references, which have keys of their own; a reference without its
    `mast_index`, which its key already reads."""
    if key[0] == 'Cell':
        return {k: v for k, v in rec.items() if k != 'references'}
    if key[0] == 'Reference':
        return {k: v for k, v in rec.items() if k != 'mast_index'}
    return rec


def uncovered(shipped: list[Record], name: str, english: merge.File,
              built: list[Record], core: frozenset[Key]) -> list[str]:
    """Where the shipped records `shipped` of the plugin `name` break the
    rule of plan/261111-1152/D2 and plan/261113-0850/D2 against the English
    mod, the build's records `built` and the flat keys the core plugins
    write `core` (module doc): each store key the mod writes that they do
    not, a line of a topic they delete aside, a world key the build holds as
    the mod does aside (a cell, a reference in it, a path grid, land or
    region), and a flat key the build holds as the mod does and core does
    not write aside; each world record they hold; and each flat record they
    hold as the mod writes it under a key core does not write. With no
    reference shipped, plan/261111-1152/PO3's delete of another object
    cannot occur."""
    plugin = merge.File(name, header_masters(shipped),
                        [r for r in shipped if r.get('type') not in ('Header', 'TES3')])
    # The build replays the mod under its name (module doc).
    build = merge.File(english.name, header_masters(built),
                       [r for r in built if r.get('type') not in ('Header', 'TES3')])
    theirs = store_keys(english)
    ours = store_keys(plugin)
    held = store_keys(build)
    dropped = {key[1] for key, rec in ours.items()
               if key[0] == 'Dialogue' and merge.deleted(rec)}
    out = [f'{show(key)}: {name} writes it; a mod plugin leaves every cell, path grid, land '
           'and region to its English mod' for key in ours if key[0] in WORLD]
    dialogue = ('Dialogue', 'DialogueInfo')
    out += [f'{show(key)}: {name} writes it as {english.name} does, and no core plugin writes '
            'it; a mod plugin leaves such a record to its English mod'
            for key, rec in ours.items()
            if key[0] not in (*WORLD, *dialogue, 'Reference') and key not in core
            and key in theirs and theirs[key] == rec]
    for key, rec in theirs.items():
        if key[0] == 'DialogueInfo' and key[1] in dropped:
            continue
        if key in ours:
            continue
        if key[0] in dialogue:
            out.append(f'{show(key)}: {english.name} writes it, {name} does not')
        elif key not in held:
            out.append(f'{show(key)}: {english.name} writes it, and neither {name} nor the '
                       'build does')
        # Shared records already match. The store keys above still resolve
        # each reference against its own file's masters.
        elif held[key] is not rec and unplaced(key, held[key]) != unplaced(key, rec):
            out.append(f'{show(key)}: {english.name} writes it, {name} does not, and the build '
                       'holds it otherwise')
        elif key[0] not in WORLD and key in core:
            out.append(f'{show(key)}: {english.name} writes it, {name} does not, and a core '
                       'plugin writes it')
    return out
