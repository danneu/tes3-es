"""The `load-order` check: a mod layer's plugin, merged as OpenMW merges it.

Plan D7, I1, I3, I7, G3-G5. Replays a release's content order through the
engine's merge (tools/mods/merge.py): the English masters, the English mod
(right after them, as a player who installed it first has it), the
parent's content, then the layer's plugin as it ships, on the English mod
(tools/mods/overlay.py, plan/261111-1152/D1). The final state must hold:

  - no refused file, no INFO with no dialogue, no INFO after a DELETED DIAL;
  - no live topic whose English id the parent erases (a renamed topic);
  - every record the source defines live from the layer's plugin, by
    mapped key, with the plugin's text, and every INFO it deletes gone (a
    draft's refused records aside, tools/mods/generate.py#read_refused); a
    record the plugin leaves to the English mod may be live from it, with
    the build's values, unless it is dialogue (`left_to`,
    plan/261113-0850/D6);
  - each topic the plugin touches in its target order: the mod's merged
    English order mapped onto the parent, per Spanish topic, with the new,
    moved and deleted lines (tools/mods/topic_order.py#target); a topic
    with no placed line keeps the parent's order;
  - cells (tools/mods/merge.py#load_cells, plan G7, I3): every cell the
    source writes is live under the name the last English plugin gives
    it (DEC-0634): the English mod's, else the parent's, every path grid live
    from the plugin, or gone where the mod empties it (`grid_states`), and
    every reference the plugin writes live from it where it writes it (or
    gone, where it deletes one); and no RefNum the plugin writes is live in
    two cells, as the engine's reference registry holds one object per
    RefNum (plan AR2). A cell or
    path grid the plugin leaves out is read from the English mod in its
    place. Only the cells the plugin can change are modeled.

A mod layer that loads after others (tools/layout.py#Tree.loads_after,
plan D7 and I6) is replayed a second time after them, each English mod
after the masters and each plugin as it ships (a draft's from its placed
records, as below), with its mod ancestors' plugins in their places among
theirs (plan/261126-1044/D2), in installed order (`combined`): no refused
file, no topic the parent
erases live again, every record of each layer live from the last layer
that emits it, or its English mod as above (or gone, where that one
deletes it), and every topic holding each layer's own lines that are live
(the lines its plugin writes) in the order the English game leaves the
lines its English mod writes last (`english_orders`): a line an earlier
mod moved carries a later mod's line placed after it along, in English
too. Where a line of one layer stands among the lines
of another is not compared: a plugin sets each line it writes right after
its `prev_id` (tools/mods/overlay.py), so a vanilla line one mod restates
may stand before lines another mod put after the same neighbour, where the
English game leaves it after them. Its cells are left to the replay of
each layer alone.

Then every place of the English mods (plan/261111-1152/PO1, I1): the
layer alone, and the set of `combined`, are replayed with each English mod
anywhere after its masters and before its overlay (`places`, the orders of
plan/261111-1152/E13), and each order's merged state must equal the
declared order's (`differences`), which the checks above prove. Only what
the English mods' place can change and a file of ours writes is compared
(`Scope`, plan/261113-0850/D6): a key only English files write ends as the
English game leaves it in that order. Each order
loads only that (`trimmed`); orders that share their first files load them
once (`walk`), and each topic is compared once per sequence of the files
that write it (`by_topic`), the prefixes those sequences share merged once
(`topic_states`). Mods that write nothing in common are not varied together
(`together`), so the orders do not multiply with every mod layer.

Last, the erratas are replayed in their places (`errata_replays`,
plan/261111-1730/PO1, PO5): each per-layer errata, with the English mods
anywhere, must leave what the log judged on the same plugins leaves, and
a core errata moved after the overlay must change nothing the layer's
errata settles. From the last layer of a set, the whole set is merged once
more and no NPC may answer two Spanish ids of one English topic
(`set_answers`, DEC-0176).

A layer that leaves records to a later layer of its set
(tools/mods/shadow.py) is replayed alone on its English mod without them,
since no player loads it so; where that later layer is in the replay too,
the English mod is the whole file (`played`), and the later layer's checks
prove which copy is live. The two English mods then keep their order in
every place tried (`left_ahead`): the layer that leaves records has no
Spanish for them, so an order that loads its mod last would show them in
English and is not supported (plan/261113-1846/D5).

A draft is replayed with its placed plugin (tools/mods/generate.py#read_placed),
which holds the INFOs refused only for a string too, so their place is
proven before P5 translates them. The plugin's header masters list the
parent plugins it needs and the English mod, so a plugin loaded without
them or before them is refused (plan E3). Prints one line per problem, then
`load-order: N problems, F files`.

Usage: python3 -m tools.checks.load_order --layer ID
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Collection
from dataclasses import dataclass, field
import itertools
import json
import sys
from typing import Any, Callable

from tools.layout import Layer, Tree, tree
from tools.mods import generate, merge, overlay, source as mod_source, split_topics, topic_order
from tools.mods.renames import MapError, Maps

Record = dict[str, Any]
Key = tuple[str, ...]


def live_file(state: merge.State, key: Key) -> tuple[Record, str] | None:
    """The live record of a mapped key and the file that wrote it."""
    if key[0] == 'Dialogue':
        found = state.topics.get(key[1])
        return (found.record, found.file) if found is not None else None
    if key[0] == 'DialogueInfo':
        found = state.topics.get(key[1])
        line = found.order.lines.get(key[2]) if found is not None else None
        return (line.record, line.file) if line is not None and not line.deleted else None
    return state.flat.get((key[0], key[1]))


WORLD = ('Cell', 'PathGrid')
DIALOGUE = ('Dialogue', 'DialogueInfo')


def left_to(found: tuple[Record, str], key: Key, english: frozenset[str],
            want: Record | None) -> bool:
    """Whether a record live from an English mod (`english`, folded) is one
    the plugin may leave to it (plan/261113-0850/D2, D6): not dialogue,
    which always ships, and live with the build's values `want`."""
    return (merge.fold(found[1]) in english and key[0] not in DIALOGUE
            and want is not None and found[0] == want)


def world_problems(files: list[merge.File], plugin: str, keys: list[tuple[Key, bool]],
                   english: frozenset[str] = frozenset()) -> list[str]:
    """The cell problems of the module docstring. `english` are the
    English mods (folded): what the parent gives a cell is read without
    them, and a cell or path grid the plugin leaves out is theirs to write.
    A refused plugin writes nothing, which `load` reports."""
    loaded, _problems = merge.loadable(files)
    at = next((n for n, item in enumerate(loaded) if merge.fold(item.name) == merge.fold(plugin)),
              None)
    if at is None:
        return []
    mine = loaded[at]
    # Each cell the layer means live, with the file that writes it: the
    # plugin's, else the last English mod's (plan/261113-0850/D6).
    owned: dict[str, list[tuple[Record, merge.File]]] = {}
    for item in [item for item in loaded[:at] if merge.fold(item.name) in english] + [mine]:
        records: dict[str, list[tuple[Record, merge.File]]] = {}
        for rec in item.records:
            if rec.get('type') == 'Cell':
                records.setdefault(merge.cell_key(rec), []).append((rec, item))
        owned.update(records)
    # Only the cells the plugin can change are modeled: its own and every
    # cell that can place one of its RefNums.
    nums: set[merge.RefNum] = set()
    written = set(owned)
    number = {id(item): merge.ref_nums(item) for item in loaded[:at + 1]}
    for rec, item in (pair for pairs in owned.values() for pair in pairs):
        nums.update(map(number[id(item)], rec.get('references') or []))
    watch = {key[1] for key, _gone in keys if key[0] == 'Cell'} | written
    watch |= merge.holding(loaded, nums)
    cells = merge.Cells(watch=frozenset(watch))
    for item in loaded[:at]:
        cells.load(item)
    parent = cells
    if any(merge.fold(item.name) in english for item in loaded[:at]):
        parent = merge.Cells(watch=frozenset(watch))
        for item in loaded[:at]:
            if merge.fold(item.name) not in english:
                parent.load(item)
    # The name the last English plugin gives each cell (DEC-0634): the
    # English mod's own where it writes the cell, which may name one its
    # masters leave unnamed (TOOL-0784), else the parent's.
    names = {key[1]: parent.name(key[1]) for key, _gone in keys if key[0] == 'Cell'}
    for item in loaded[:at]:
        if merge.fold(item.name) in english:
            for rec in item.records:
                if rec.get('type') == 'Cell' and merge.cell_key(rec) in names:
                    names[merge.cell_key(rec)] = str(rec.get('name') or '')
    cells.load(mine)
    # The path grids the plugin writes; any other may be live from an English mod.
    grids = {merge.grid_key(rec, cells.interiors) for rec in mine.records
             if rec.get('type') == 'PathGrid'}
    for item in loaded[at + 1:]:
        cells.load(item)
    out: list[str] = []
    for key, gone in keys:
        if key[0] == 'Cell' and not gone:
            now = cells.name(key[1])
            if now is None:
                out.append(f'{generate.show_key(key)} is not live')
            elif names[key[1]] is not None and now != names[key[1]]:
                out.append(f'{generate.show_key(key)} is named {now!r}; the last English '
                           f'plugin names it {names[key[1]]!r}')
        elif key[0] == 'PathGrid':
            grid = cells.grids.get(key[1])
            if gone:
                if grid is not None:
                    out.append(f'{generate.show_key(key)} is live from {grid[1]}; the mod '
                               'erases it')
            elif grid is None:
                out.append(f'{generate.show_key(key)} is not live')
            elif merge.fold(grid[1]) != merge.fold(plugin) and (
                    key[1] in grids or merge.fold(grid[1]) not in english):
                out.append(f'{generate.show_key(key)} is live from {grid[1]}, not {plugin}')
    live: dict[str, dict[merge.RefNum, merge.Ref]] = {}
    for home, rec, item in ((home, rec, item) for home, pairs in owned.items()
                            for rec, item in pairs):
        for ref in rec.get('references') or []:
            num = number[id(item)](ref)
            moved = ref.get('moved_cell')
            where = f'ext:{int(moved[0])},{int(moved[1])}' if moved and home.startswith(
                'ext:') else home
            if where not in live:
                live[where] = cells.cells[where].live() if where in cells.cells else {}
            found = live[where].get(num)
            shown = f'reference {num[0]}#{num[1]} {ref.get("id")} in Cell:{where}'
            if ref.get('deleted'):
                if found is not None:
                    out.append(f'{shown} is live from {found.file}; {item.name} deletes it')
            elif found is None:
                out.append(f'{shown} is not live')
            elif found.record is not ref:
                out.append(f'{shown} is live from {found.file}, not {item.name}')
    # The cells where an English mod itself writes each RefNum: one it
    # writes in two cells is live in both in the English game too, and the
    # plugin, which places no reference (tools/mods/overlay.py), cannot
    # change that (TOOL-0784).
    theirs: dict[merge.RefNum, set[str]] = {}
    for home, rec, item in ((home, rec, item) for home, pairs in owned.items()
                            for rec, item in pairs):
        if merge.fold(item.name) not in english:
            continue
        for ref in rec.get('references') or []:
            if ref.get('deleted'):
                continue
            # A moved reference lands in its target, as `merge.Cells` places it.
            moved = ref.get('moved_cell')
            at = f'ext:{int(moved[0])},{int(moved[1])}' if moved and home.startswith(
                'ext:') else home
            theirs.setdefault(number[id(item)](ref), set()).add(at)
    for num, where in sorted(cells.shared().items()):
        if num not in nums or set(where) <= theirs.get(num, set()):
            continue
        out.append(f'reference {num[0]}#{num[1]} is live in {len(where)} cells: '
                   + ', '.join(sorted(where)))
    return out


def grid_states(masters: list[merge.File], mod: merge.File,
                grids: list[Record]) -> list[tuple[Key, bool]]:
    """The key of each of the English mod's path grids `grids`, and whether
    the mod erases it, as the engine reads the mod after its `masters`
    (tools/mods/merge.py#Cells): a 0,0 grid is an interior's only when a
    loaded interior has its name, and an exterior's is often named by its
    region; a grid with no points or connections is erased as a DELETED one
    is (TOOL-0917)."""
    # No cell is modeled, only the interiors' names and the mod's grids.
    after = merge.Cells(watch=frozenset(), interiors={
        merge.cell_key(rec) for item in masters for rec in item.records
        if rec.get('type') == 'Cell'})
    after.load(mod)
    keys = [merge.grid_key(rec, after.interiors) for rec in grids]
    return [(('PathGrid', key), key not in after.grids) for key in keys]


def check(files: list[merge.File], plugin: str, keys: list[tuple[Key, bool]],
          erased: set[str], parent: merge.State, built: dict[Key, Record],
          targets: dict[str, list[str]] | None = None,
          english: frozenset[str] = frozenset()) -> list[str]:
    """Every problem of the merged state of `files` for the plugin named
    `plugin` (see the module docstring). `keys` are the source's records'
    mapped keys, each with whether the source deletes it, `erased` the
    English topic ids the parent erases, `parent` the state without the
    plugin or the English mod, `built` the plugin's records by key, whose
    text the live ones must carry, `targets` each touched topic's target
    order (folded topic -> ids), a touched topic without one keeping the
    parent's order, and `english` the English mods among `files`
    (folded)."""
    state = merge.load(files)
    out = list(state.problems)
    for topic in sorted(erased & set(state.topics)):
        live = state.topics[topic]
        out.append(f'the topic {live.record.get("id")!r}, which the parent erases, is live '
                   f'again from {live.file}')
    targets = targets or {}
    touched: set[str] = set(targets)
    for key, gone in keys:
        if key[0] == 'Header' or key[0] in WORLD:
            continue
        # A topic the plugin deletes has no order left to hold.
        if key[0] == 'DialogueInfo' or (key[0] == 'Dialogue' and not gone):
            touched.add(key[1])
        found = live_file(state, key)
        if gone:
            if found is not None:
                out.append(f'{generate.show_key(key)} is live from {found[1]}; {plugin} '
                           'deletes it')
        elif found is None:
            out.append(f'{generate.show_key(key)} is not live')
        elif merge.fold(found[1]) != merge.fold(plugin):
            if not left_to(found, key, english, built.get(key)):
                out.append(f'{generate.show_key(key)} is live from {found[1]}, not {plugin}')
        elif key[0] != 'Dialogue' and key in built and found[0] != built[key]:
            out.append(f'{generate.show_key(key)} is live with other values than {plugin} holds')
    for topic in sorted(touched):
        now = [merge.fold(line.record.get('id')) for line in state.order(topic)]
        want = ([merge.fold(rid) for rid in targets[topic]] if topic in targets else
                [merge.fold(line.record.get('id')) for line in parent.order(topic)])
        if now != want:
            moved = [rid for rid in now if rid not in want] or [
                rid for rid in want if rid not in now] or [
                f'{rid} at {n}' for n, (rid, other) in enumerate(zip(now, want))
                if rid != other][:1]
            out.append(f'the topic {topic!r} is not in its target order '
                       + ('(the parent\'s)' if topic not in targets else
                          "(the mod's English order mapped to the parent)") + ': '
                       + ', '.join(moved[:5]))
    if any(key[0] in WORLD for key, _gone in keys):
        out += world_problems(files, plugin, keys, english)
    return out


@dataclass(frozen=True)
class Placed:
    """One content order the replay loads: where it puts each English mod,
    and its files."""
    label: str
    files: list[merge.File]


def places(base: list[merge.File], middle: list[merge.File],
           mods: list[tuple[merge.File, str]],
           free: frozenset[int] | None = None,
           ahead: Collection[tuple[int, int]] = ()) -> list[Placed]:
    """Every order of plan/261111-1152/E13: `base` (the English masters),
    then `middle` (the parent's plugins and the overlays, in load order),
    with each English mod of `mods` (each with its overlay's name) in any
    place before its overlay, and in each order where two share a place.
    The first is the declared one: each English mod right after `base`, in
    the order of `mods`. A place before one of the English mod's own
    masters is left out: the engine would refuse the mod there. With
    `free` (indexes into `mods`), only those mods leave the declared place
    and change their order among themselves (`together`). Of each pair of
    `ahead` (indexes too), the first English mod loads before the second
    in every order (`left_ahead`)."""
    # Each name folded once; an order is judged by first places, as
    # `list.index` finds them.
    folded = {id(item): merge.fold(item.name)
              for item in [*base, *middle, *(mod for mod, _plugin in mods)]}
    names = [folded[id(item)] for item in middle]
    latest = [names.index(merge.fold(plugin)) for _mod, plugin in mods]
    needs = [(folded[id(mod)], [merge.fold(master) for master in mod.masters])
             for mod, _plugin in mods]
    # A mod that supplies a master must be in the same gap or an earlier
    # one. Leave ties and duplicate names to the full order check.
    counts = Counter(folded[id(item)] for item in base + middle)
    counts.update(name for name, _ in needs)
    unique = {name: i for i, (name, _) in enumerate(needs) if counts[name] == 1}
    edges = [(unique[master], i) for i, (_, masters) in enumerate(needs)
             for master in masters if master in unique] + list(ahead)
    loose = frozenset(range(len(mods))) if free is None else free

    def ways_of(members: list[int]) -> list[tuple[int, ...]]:
        """The members of one place, the loose ones in each order among
        the slots they hold."""
        slots = [n for n in members if n in loose]
        found: list[tuple[int, ...]] = []
        for perm in itertools.permutations(slots):
            turn = iter(perm)
            found.append(tuple(next(turn) if n in loose else n for n in members))
        return found

    out: list[Placed] = []
    for gaps in itertools.product(*(range(n + 1) if i in loose else range(1)
                                    for i, n in enumerate(latest))):
        if any(gaps[parent] > gaps[child] for parent, child in edges):
            continue
        groups: dict[int, list[int]] = {}
        for n, gap in enumerate(gaps):
            groups.setdefault(gap, []).append(n)
        keys = sorted(groups)
        for ways in itertools.product(*(ways_of(groups[k]) for k in keys)):
            turn = [n for members in ways for n in members]
            if any(turn.index(one) > turn.index(other) for one, other in ahead):
                continue
            at = dict(zip(keys, ways))
            files = list(base)
            said: list[str] = []
            for gap in range(len(middle) + 1):
                for n in at.get(gap, ()):
                    english = mods[n][0]
                    said.append(f'{english.name} after {files[-1].name if files else "nothing"}')
                    files.append(english)
                if gap < len(middle):
                    files.append(middle[gap])
            first: dict[str, int] = {}
            for n, item in enumerate(files):
                first.setdefault(folded[id(item)], n)
            end = len(files)
            if all(first.get(master, end) < first[name]
                   for name, masters in needs for master in masters):
                out.append(Placed(', '.join(said), files))
    return out


def carries(item: merge.File) -> bool:
    """Whether the file's first INFO can join a topic an earlier file set:
    no live DIAL and no record that resets the current topic comes before
    it (tools/mods/merge.py#Merge.load; a deleted record resets nothing)."""
    for rec in item.records:
        if rec.get('type') in ('Header', 'TES3') or merge.deleted(rec):
            continue
        return rec.get('type') == 'DialogueInfo'
    return False


def written(item: merge.File, known: frozenset[str] = frozenset()
            ) -> tuple[set[tuple[str, str]], set[merge.RefNum]]:
    """What an English mod can change: each topic and flat record it
    writes, each cell it writes, and each path grid, under both cells it
    can land in (tools/mods/merge.py#grid_key); and the RefNums of its
    references, each cell that can place one being changed too
    (`together`). An interior it is the first to define (none of `known`,
    those of the files before every mod) decides where another file's grid
    of that name lands, so it counts as that grid."""
    out: set[tuple[str, str]] = set()
    nums: set[merge.RefNum] = set()
    number = merge.ref_nums(item)
    for rec in item.records:
        kind = rec.get('type')
        if kind == 'Dialogue':
            out.add(('topic', merge.fold(rec.get('id'))))
        elif kind == 'Cell':
            key = merge.cell_key(rec)
            out.add(('cell', key))
            if key.startswith('int:') and key not in known:
                out.add(('grid', key))
            nums.update(map(number, rec.get('references') or []))
        else:
            if kind == 'PathGrid':
                out.add(('grid', 'int:' + merge.fold(rec.get('cell'))))
                out.add(('grid', merge.grid_key(rec, set())))
            flat = merge.flat_key(rec)
            if flat is not None:
                out.add(('flat', f'{flat[0]}:{flat[1]}'))
    return out, nums


def together(mods: list[merge.File], files: list[merge.File], where: Scope | None = None,
             base: list[merge.File] | None = None) -> list[frozenset[int]]:
    """The sets of English mods (indexes into `mods`) whose places must be
    replayed together, `files` being every file of the orders and `base`
    those that load before every mod. A record's, topic's, cell's or path
    grid's end state depends only on the order of the files that write it,
    so two mods that write nothing in common (`written`) reach the same
    state wherever the other sits, and only the mods that share one are
    varied together: the orders grow with the largest such set, not with
    the number of mods. With `where`, only what a view of it compares
    counts (`seen`), so a mod that writes none of it is in no set and stays
    in its declared place. That holds while no file's first INFO joins a
    topic of the file before it (`carries`); when one can, every mod is
    varied with every other."""
    everyone = frozenset(range(len(mods)))
    if any(carries(item) for item in files):
        return [everyone]
    known = frozenset(merge.cell_key(rec) for item in base or [] for rec in item.records
                      if rec.get('type') == 'Cell')
    writers: dict[tuple[str, str], set[int]] = {}
    found = [written(item, known) for item in mods]
    # One scan of `files` finds the cells holding every mod's RefNums.
    held = merge.holders(files, [nums for _marks, nums in found])
    for n, ((marks, _nums), cells) in enumerate(zip(found, held)):
        for mark in marks | {('cell', key) for key in cells}:
            if where is None or seen(mark, where):
                writers.setdefault(mark, set()).add(n)
    sets = {frozenset(found) for found in writers.values()}
    return sorted((one for one in sets if not any(one < other for other in sets)),
                  key=sorted)


def seen(mark: tuple[str, str], where: Scope) -> bool:
    """Whether a view of `where` (`view`) can show a change to what `mark`
    names (`written`)."""
    kind, key = mark
    if kind == 'topic':
        return key in where.topics
    if kind == 'flat':
        head, _colon, rest = key.partition(':')
        return (head, rest) in where.flat
    if kind == 'grid':
        return key in where.grids
    return key in where.watch


def every_place(base: list[merge.File], middle: list[merge.File],
                mods: list[tuple[merge.File, str]], where: Scope | None = None,
                ahead: Collection[tuple[int, int]] = ()) -> list[Placed]:
    """The orders of `places` for each set of `together`, the declared
    order first and each order once."""
    files = base + [mod for mod, _plugin in mods] + middle
    out: dict[str, Placed] = {}
    sets = together([mod for mod, _plugin in mods], files, where, base)
    for free in [frozenset[int]()] + sets:
        for order in places(base, middle, mods, free, ahead):
            out.setdefault(order.label, order)
    return list(out.values())


@dataclass(frozen=True)
class Scope:
    """What the replay compares: what can differ between the orders
    `places` gives and a file of ours writes (plan/261113-0850/D6), at the
    engine's grain. What can differ is each key an English mod writes (its
    topics, flat records and cells) and each cell that can place a
    reference of its RefNums: every other key meets the same records in the
    same order wherever the English mods sit. A key only English files
    write ends as the English game leaves it in that order, so it is not
    compared. `watch` are the cells modeled, `heads` those whose header is
    compared, `refs` the references compared, by RefNum, and `grids` the
    path grids compared, under each cell key they can land in."""
    topics: frozenset[str]
    flat: frozenset[tuple[str, str]]
    watch: frozenset[str]
    heads: frozenset[str]
    refs: frozenset[merge.RefNum]
    grids: frozenset[str]


@dataclass
class Writes:
    """What some files write, as `Scope` reads it: topics, flat records,
    cells, references by RefNum, and path grids under both cell keys they
    can land in (tools/mods/merge.py#grid_key)."""
    topics: set[str] = field(default_factory=set)
    flat: set[tuple[str, str]] = field(default_factory=set)
    cells: set[str] = field(default_factory=set)
    nums: set[merge.RefNum] = field(default_factory=set)
    grids: set[str] = field(default_factory=set)


def writes(files: list[merge.File]) -> Writes:
    out = Writes()
    for item in files:
        number = merge.ref_nums(item)
        for rec in item.records:
            kind = rec.get('type')
            if kind == 'Dialogue':
                out.topics.add(merge.fold(rec.get('id')))
            elif kind == 'Cell':
                out.cells.add(merge.cell_key(rec))
                out.nums.update(map(number, rec.get('references') or []))
            elif kind == 'PathGrid':
                out.grids.add('int:' + merge.fold(rec.get('cell')))
                out.grids.add(merge.grid_key(rec, set()))
            else:
                key = merge.flat_key(rec)
                if key is not None:
                    out.flat.add(key)
    return out


def scope(english: list[merge.File], files: list[merge.File],
          ours: list[merge.File]) -> Scope:
    """The scope of the English mods `english` over all the files of the
    orders, `files`, of which `ours` are the files of ours a pass loads
    (core's plugins, the overlays, the erratas; plan/261113-0850/D9)."""
    theirs, mine = writes(english), writes(ours)
    held_theirs, held_mine = merge.holders(files, [theirs.nums, mine.nums])
    watch = (theirs.cells | held_theirs) & (mine.cells | held_mine)
    return Scope(frozenset(theirs.topics & mine.topics), frozenset(theirs.flat & mine.flat),
                 frozenset(watch), frozenset(mine.cells & watch), frozenset(mine.nums),
                 frozenset(mine.grids))


LINKS = ('prev_id', 'next_id')


def same(a: Record | None, b: Record | None, skip: tuple[str, ...] = ()) -> bool:
    """Whether two live records are equal, the fields `skip` aside."""
    if a is b:
        return True
    if a is None or b is None:
        return False
    if not skip:
        return a == b
    return ({k: v for k, v in a.items() if k not in skip}
            == {k: v for k, v in b.items() if k not in skip})


@dataclass
class View:
    """What an order's merged state holds within a `Scope`, read once: the
    load's problems, each live topic's record with its live lines and their
    records, each live flat record, each watched cell's header with its
    live references, each path grid, and each RefNum live in two cells."""
    problems: list[str]
    topics: dict[str, tuple[Record, list[Record], list[merge.Line]]]
    flat: dict[tuple[str, str], tuple[Record, str]]
    cells: dict[str, tuple[Record, str, dict[merge.RefNum, merge.Ref]]]
    grids: dict[str, tuple[Record, str]]
    shared: dict[merge.RefNum, list[str]]


def view(merging: merge.Merge, where: Scope) -> View:
    """The view of a merge, which stays as it is when the merge goes on."""
    state = merging.done()
    topics: dict[str, tuple[Record, list[Record], list[merge.Line]]] = {}
    for key in where.topics:
        topic = state.topics.get(key)
        if topic is not None:
            lines = topic.order.final()
            topics[key] = (topic.record, [line.record for line in lines], lines)
    flat = {key: state.flat[key] for key in where.flat if key in state.flat}
    world = merging.cells or merge.Cells()
    refs = where.refs
    # A header or reference outside the scope reads as None or absent, the
    # same in every order.
    cells = {key: (cell.record if key in where.heads else None, cell.file,
                   {num: ref for num, ref in cell.live().items() if num in refs})
             for key, cell in world.cells.items() if key in where.watch}
    grids = {key: grid for key, grid in world.grids.items() if key in where.grids}
    shared = {num: keys for num, keys in world.shared().items() if num in refs}
    return View(list(state.problems), topics, flat, cells, grids, shared)


def heard(lines: list[Record]) -> tuple[list[str], dict[str, list[tuple[str, int]]]]:
    """What each speaker can hear of a topic's order. A line that names a
    speaker id is only ever said by that one NPC, so two such lines of
    different speakers never compete and their order shows nowhere. The
    result is the order of the lines that name no speaker, and for each
    speaker id its lines in order, each with the number of unnamed lines
    before it. Two orders with equal results give every NPC the same
    line."""
    unnamed: list[str] = []
    named: dict[str, list[tuple[str, int]]] = {}
    for rec in lines:
        rid = merge.fold(rec.get('id'))
        speaker = merge.fold(rec.get('speaker_id') or '')
        if speaker:
            named.setdefault(speaker, []).append((rid, len(unnamed)))
        else:
            unnamed.append(rid)
    return unnamed, named


def differences(want: View, got: View) -> list[str]:
    """Where the view `got` differs from the declared order's, `want`: a
    problem the declared order lacks, a topic, its record, its live lines'
    order as its speakers hear it (`heard`) or one line's values (links
    aside), a flat record, a watched
    cell's header or live references, a path grid, or a RefNum live in two
    cells."""
    out = problem_differences(want, got)
    for key in sorted(set(want.topics) | set(got.topics)):
        out += topic_differences(key, want.topics.get(key), got.topics.get(key))
    return out + world_differences(want, got)


def problem_differences(want: View, got: View) -> list[str]:
    """The problems of `got` the declared order's view lacks."""
    known = set(want.problems)
    return [problem for problem in got.problems if problem not in known]


TopicView = tuple[Record, list[Record], list[merge.Line]]


def topic_differences(key: str, a: TopicView | None, b: TopicView | None) -> list[str]:
    """Where one topic of an order (`b`) differs from the declared order's
    (`a`), as `differences` says it; None is a topic that is not live."""
    if a is None and b is None:
        return []
    if a is None or b is None:
        return [f'the topic {key!r} is ' + ('live' if b is not None else 'not live')
                + '; the declared order ' + ('holds it' if a is not None else 'erases it')]
    out: list[str] = []
    if not same(a[0], b[0]):
        out.append(f'the topic {key!r} is live with other values')
    if a[1] == b[1]:
        return out
    ids_a = [merge.fold(rec.get('id')) for rec in a[1]]
    ids_b = [merge.fold(rec.get('id')) for rec in b[1]]
    if ids_a != ids_b and heard(a[1]) == heard(b[1]):
        theirs = dict(zip(ids_a, a[2]))
        for rid, y in zip(ids_b, b[2]):
            if not same(theirs[rid].record, y.record, LINKS):
                out.append(f'DialogueInfo:{key}:{rid} is live from {y.file} with other '
                           'values')
        return out
    if ids_a != ids_b:
        at = next((n for n, (x, y) in enumerate(zip(ids_a, ids_b)) if x != y),
                  min(len(ids_a), len(ids_b)))
        here = ids_b[at] if at < len(ids_b) else '(end)'
        there = ids_a[at] if at < len(ids_a) else '(end)'
        out.append(f'the topic {key!r} holds its lines in another order: line {at + 1} '
                   f'is {here}, the declared order\'s {there}')
        return out
    for rid, x, y in zip(ids_b, a[2], b[2]):
        if not same(x.record, y.record, LINKS):
            out.append(f'DialogueInfo:{key}:{rid} is live from {y.file} with other values')
    return out


def world_differences(want: View, got: View) -> list[str]:
    """Where the flat records, watched cells, path grids and RefNums of
    `got` differ from the declared order's, as `differences` says it."""
    out: list[str] = []
    changed: dict[tuple[str, str], str] = {}
    for flat in want.flat.keys() | got.flat.keys():
        c, d = want.flat.get(flat), got.flat.get(flat)
        if not same(c[0] if c else None, d[0] if d else None):
            changed[flat] = (f'{flat[0]}:{flat[1]} is ' + (f'live from {d[1]}' if d else 'not live')
                             + (f"; the declared order's is from {c[1]}" if c else
                                '; the declared order erases it'))
    out.extend(changed[key] for key in sorted(changed))
    for key in sorted(set(want.cells) | set(got.cells)):
        e, f = want.cells.get(key), got.cells.get(key)
        if e is not None and f is not None and same(e[0], f[0]) and e[2] == f[2]:
            continue
        if not same(e[0] if e else None, f[0] if f else None):
            out.append(f'Cell:{key} has another header' + (f', from {f[1]}' if f else ''))
        live_e = e[2] if e else {}
        live_f = f[2] if f else {}
        for num in sorted(set(live_e) | set(live_f)):
            g, h = live_e.get(num), live_f.get(num)
            # The RefNum names the owner; its index counts each file's own masters.
            if not same(g.record if g else None, h.record if h else None, ('mast_index',)):
                out.append(f'reference {num[0]}#{num[1]} in Cell:{key} is '
                           + (f'live from {h.file}' if h else 'not live')
                           + (f'; the declared order\'s is from {g.file}' if g else
                              '; the declared order has none'))
    for key in sorted(set(want.grids) | set(got.grids)):
        i, j = want.grids.get(key), got.grids.get(key)
        if not same(i[0] if i else None, j[0] if j else None):
            out.append(f'PathGrid:{key} is ' + (f'live from {j[1]}' if j else 'not live')
                       + (f'; the declared order\'s is from {i[1]}' if i else
                          '; the declared order has none'))
    for num in sorted(set(got.shared) - set(want.shared)):
        out.append(f'reference {num[0]}#{num[1]} is live in {len(got.shared[num])} cells: '
                   + ', '.join(sorted(got.shared[num])))
    return out


# A record that only resets the engine's current topic, as any record but a
# DIAL, an INFO or a delete does; merge.flat_key gives it no key.
RESET: Record = {'type': 'Reset'}


def trimmed(item: merge.File, where: Scope) -> merge.File:
    """The file without what cannot change a view (`view`) of `where`, so
    each order loads faster; every order loses the same records, so the
    differences stay the same:
      - the INFOs after a live DIAL of a topic outside `where`, in the
        same file with no other record between, which join that topic in
        every order (an INFO elsewhere may join a topic the earlier files
        set, so it stays);
      - each flat record outside `where`, a run of them that resets the
        current topic kept as one `RESET`;
      - each reference of a cell outside `where` that moves to no watched
        cell, the cell itself kept: an interior places path grids, and any
        cell resets the current topic.
    DIALs and path grids stay."""
    out: list[Record] = []
    drop = False
    reset = False
    for rec in item.records:
        kind = rec.get('type')
        if kind in ('Header', 'TES3'):
            out.append(rec)
            continue
        if kind == 'DialogueInfo':
            if not drop:
                if reset:
                    out.append(RESET)
                    reset = False
                out.append(rec)
            continue
        flat = merge.flat_key(rec)
        if flat is not None and flat not in where.flat:
            if not merge.deleted(rec):
                reset, drop = True, False
            continue
        if reset:
            out.append(RESET)
            reset = False
        if kind == 'Dialogue':
            drop = not merge.deleted(rec) and merge.fold(rec.get('id')) not in where.topics
        else:
            drop = False
        if kind == 'Cell' and merge.cell_key(rec) not in where.watch:
            rec = dict(rec, references=[
                ref for ref in rec.get('references') or ()
                if ref.get('moved_cell') is not None and 'IS_INTERIOR' not in str(
                    (rec.get('data') or {}).get('flags', ''))
                and f'ext:{int(ref["moved_cell"][0])},{int(ref["moved_cell"][1])}'
                in where.watch])
        out.append(rec)
    if reset:
        out.append(RESET)
    return merge.File(item.name, item.masters, out)


# The differences of one order shown before the rest are counted.
SHOWN = 10


def replay(orders: list[Placed], where: Scope) -> list[str]:
    """The differences of the orders from the first (`differences`), each
    once, prefixed with the first order that shows it (`Told`). Orders that
    start with the same files load them once (`walk`). Past `SHOWN` lines an
    order's rest is one line. When each file's dialogue reads alone (`split`), each topic is
    merged and compared once per sequence of the files that write it
    (`by_topic`), not once per order (TOOL-0734)."""
    lean: dict[int, merge.File] = {}
    for item in [item for order in orders for item in order.files]:
        if id(item) not in lean:
            lean[id(item)] = trimmed(item, where)
    orders = [Placed(order.label, [lean[id(item)] for item in order.files])
              for order in orders]
    parts: dict[int, Parts] = {}
    for item in lean.values():
        found = split(item)
        if found is None:
            return whole(orders, where)
        parts[id(item)] = found
    return by_topic(orders, where, parts)


def head_of(orders: list[Placed], where: Scope) -> tuple[merge.Merge, int, merge.Merge]:
    """The merge of the files every order starts with, their count, and
    the first order's merge."""
    shared = 0
    while all(len(order.files) > shared and order.files[shared] is orders[0].files[shared]
              for order in orders):
        shared += 1
    head = merge.Merge(cells=merge.Cells(watch=where.watch))
    for item in orders[0].files[:shared]:
        head.add(item)
    declared = head.copy()
    for item in orders[0].files[shared:]:
        declared.add(item)
    return head, shared, declared


class Told:
    """The difference lines of a replay as it prints them: each once, under
    the first order that shows it, with how many more orders do. A set of
    mod layers has tens of thousands of orders, and one fault shows in most."""

    def __init__(self) -> None:
        self.first: dict[str, str] = {}
        self.count: Counter[str] = Counter()

    def add(self, label: str, lines: list[str]) -> None:
        """An order's lines; past `SHOWN` its rest is one line."""
        said = lines[:SHOWN]
        if len(lines) > SHOWN:
            said.append(f'and {len(lines) - SHOWN} more differences')
        for line in dict.fromkeys(said):
            self.first.setdefault(line, label)
            self.count[line] += 1

    def lines(self) -> list[str]:
        out: list[str] = []
        for line, label in self.first.items():
            more = self.count[line] - 1
            tail = f' (and in {more} more order{"s" if more > 1 else ""})' if more else ''
            out.append(f'{label}: {line}{tail}')
        return out


def whole(orders: list[Placed], where: Scope) -> list[str]:
    """`replay` of trimmed orders, each merged whole."""
    head, shared, declared = head_of(orders, where)
    first = view(declared, where)
    out = Told()

    def visit(order: Placed, merging: merge.Merge) -> None:
        out.add(order.label, differences(first, view(merging, where)))

    if len(orders) > 1:
        walk(head, orders[1:], shared, visit)
    return out.lines()


@dataclass
class Parts:
    """One trimmed file as `by_topic` reads it (`split`): the problems its
    INFOs raise wherever it loads, each topic's records in it (its DIALs
    and the INFOs that join them), the last record of each flat key, and
    the file with only its cells and path grids."""
    problems: list[str]
    topics: dict[str, list[Record]]
    flat: dict[tuple[str, str], tuple[Record, str]]
    world: merge.File


def split(item: merge.File) -> Parts | None:
    """The file's parts, or None when its dialogue does not read alone:
    its first INFO can join a topic of a file before it (`carries`), or an
    INFO follows a DELETED DIAL, whose problem names a topic record an
    earlier file may have set. Otherwise every INFO joins a topic of its
    own file, as tools/mods/merge.py#Merge.load joins it, whatever loads
    before."""
    if carries(item):
        return None
    problems: list[str] = []
    topics: dict[str, list[Record]] = {}
    flat: dict[tuple[str, str], tuple[Record, str]] = {}
    world: list[Record] = []
    current: str | None = None
    erased = False
    for rec in item.records:
        kind = rec.get('type')
        if kind in ('Header', 'TES3'):
            continue
        if kind == 'DialogueInfo':
            if current is None:
                problems.append(f'{item.name}: INFO {rec.get("id")} has no '
                                'dialogue before it and is dropped')
                continue
            if erased:
                return None
            topics[current].append(rec)
            continue
        if kind == 'Dialogue':
            key = merge.fold(rec.get('id'))
            topics.setdefault(key, []).append(rec)
            if merge.deleted(rec):
                erased = True
            else:
                current, erased = key, False
            continue
        if kind in ('Cell', 'PathGrid'):
            world.append(rec)
        key = merge.flat_key(rec)
        if key is not None:
            flat[key] = (rec, item.name)
        if not merge.deleted(rec):
            current, erased = None, False
    return Parts(problems, topics, flat, merge.File(item.name, item.masters, world))


# A topic and the files that write it, by object id, in load order.
Memo = tuple[str, tuple[int, ...]]


def topic_states(key: str, runs: list[tuple[merge.File, ...]], parts: dict[int, Parts]
                 ) -> dict[tuple[int, ...], TopicView | None]:
    """The end state of the topic `key` after each sequence of `runs`, the
    files that write it in load order (by object id): its records of each
    file (`Parts.topics`) merged in turn, or None when it is not live. The
    sequences form a trie: a prefix they share, mostly the English
    masters', is merged once, and the merge branches (`Merge.copy`) where
    they part, so no file of one sequence reaches another's state. The trie
    is walked depth first on an explicit stack, so the merges held at once
    are those of one path and a sequence's length is no recursion limit;
    `by_topic` asks for one topic at a time (TOOL-0793). No closure refers
    to itself: the check runs with the cyclic collector off (TOOL-0405), so
    a cycle would keep every topic's states to the end."""
    out: dict[tuple[int, ...], TopicView | None] = {}
    # (the merge to go on from, the sequences that share this node, its
    # depth, whether it is the parent's last branch, which goes on with the
    # parent's merge itself; the others copy it). Each branch's subtree is
    # done before the next branch pops, so the last one changes the
    # parent's merge only after every other has copied it.
    unique = list({tuple(id(item) for item in run): run for run in runs}.values())
    stack: list[tuple[merge.Merge, list[tuple[merge.File, ...]], int, bool]] = [
        (merge.Merge(), unique, 0, True)]
    while stack:
        parent, group, depth, last = stack.pop()
        merging = parent if last else parent.copy()
        if depth:
            item = group[0][depth - 1]
            merging.load(merge.File(item.name, [], parts[id(item)].topics[key]))
        rest: dict[int, list[tuple[merge.File, ...]]] = {}
        for run in group:
            if len(run) > depth:
                rest.setdefault(id(run[depth]), []).append(run)
                continue
            # A sequence that ends here is read before a longer one goes on
            # with this merge.
            found = merging.state.topics.get(key)
            if found is None:
                out[tuple(id(item) for item in run)] = None
            else:
                lines = found.order.final()
                out[tuple(id(item) for item in run)] = (
                    found.record, [line.record for line in lines], lines)
        branches = list(rest.values())
        for n in range(len(branches) - 1, -1, -1):
            stack.append((merging, branches[n], depth + 1, n == len(branches) - 1))
    return out


def by_topic(orders: list[Placed], where: Scope, parts: dict[int, Parts]) -> list[str]:
    """`replay` when every file's dialogue reads alone (`split`). A topic's
    end state is then its records merged in the order of the files that
    write it, so it is merged, and compared with the declared order's,
    once per such sequence (`topic_states`, one topic at a time); a flat
    record is the last of its key. The cells and path grids are walked as
    `whole` walks them, with only those records."""
    world = {id(item): parts[id(item)].world for order in orders for item in order.files}
    walked = [Placed(order.label, [world[id(item)] for item in order.files])
              for order in orders]
    lean = {id(cells): order for cells, order in zip(walked, orders)}
    topics = sorted(where.topics)
    # Each file's topics of the scope.
    scoped = {key: [name for name in found.topics if name in where.topics]
              for key, found in parts.items()}

    def writers_of(loaded: list[merge.File]) -> dict[str, tuple[merge.File, ...]]:
        """The files that write each topic of the scope, in load order."""
        writers: dict[str, list[merge.File]] = {key: [] for key in topics}
        for item in loaded:
            for key in scoped[id(item)]:
                writers[key].append(item)
        return {key: tuple(found) for key, found in writers.items()}

    def view_of(loaded: list[merge.File], refused: list[str], merging: merge.Merge) -> View:
        """The view with no topics of an order that loads `loaded` and
        refuses the rest (`merge.loadable`)."""
        problems = refused + [p for item in loaded for p in parts[id(item)].problems]
        flat: dict[tuple[str, str], tuple[Record, str]] = {}
        # Trimming already limited each file to the keys in scope.
        # Keep deletions until the last writer has won.
        for item in loaded:
            flat.update(parts[id(item)].flat)
        flat = {key: entry for key, entry in flat.items() if not merge.deleted(entry[0])}
        world_view = view(merging, where)
        return View(problems, {}, flat, world_view.cells, world_view.grids, world_view.shared)

    # The declared order's writers of each topic, and each topic's distinct
    # writer sequences of the orders after it; an order's own map is
    # dropped once read, so none is held per order.
    loaded, refused = merge.loadable(orders[0].files)
    declared_writers = writers_of(loaded)
    runs: dict[str, dict[tuple[int, ...], tuple[merge.File, ...]]] = {
        key: {} for key in topics}
    for order in orders[1:]:
        for key, run in writers_of(merge.loadable(order.files)[0]).items():
            runs[key].setdefault(tuple(id(item) for item in run), run)
    head, shared, declared = head_of(walked, where)
    first = view_of(loaded, refused, declared)
    # Each topic's differences per sequence, merged one topic at a time;
    # only the differences are kept, not each sequence's state, which is
    # dropped before the next topic merges.
    compared: dict[Memo, list[str]] = {}
    for key in topics:
        mine_run = declared_writers[key]
        later = runs.pop(key)
        states = topic_states(key, [mine_run, *later.values()], parts)
        mine = states[tuple(id(item) for item in mine_run)]
        for ids in later:
            compared[(key, ids)] = topic_differences(key, mine, states[ids])
        del states, mine
    out = Told()

    def visit(cells: Placed, merging: merge.Merge) -> None:
        loaded, refused = merge.loadable(lean[id(cells)].files)
        got = view_of(loaded, refused, merging)
        lines = problem_differences(first, got)
        found = writers_of(loaded)
        for key in topics:
            lines += compared[(key, tuple(id(item) for item in found[key]))]
        out.add(cells.label, lines + world_differences(first, got))

    if len(walked) > 1:
        walk(head, walked[1:], shared, visit)
    return out.lines()


def walk(merging: merge.Merge, orders: list[Placed], depth: int,
         visit: Callable[[Placed, merge.Merge], None]) -> None:
    """Hand `visit` each order of `orders`, which share their first `depth`
    files (loaded into `merging`), merged: a file the orders share loads
    once, and the merge branches (`Merge.copy`) where they part. `visit`
    may go on with the merge it is handed."""
    if all(len(order.files) == depth for order in orders):
        for n, order in enumerate(orders):
            visit(order, merging if n == len(orders) - 1 else merging.copy())
        return
    groups: dict[int, list[Placed]] = {}
    for order in orders:
        groups.setdefault(id(order.files[depth]), []).append(order)
    parts = list(groups.values())
    for n, part in enumerate(parts):
        branch = merging if n == len(parts) - 1 else merging.copy()
        branch.add(part[0].files[depth])
        walk(branch, part, depth + 1, visit)


def left_ahead(chain: list[Layer]) -> list[tuple[int, int]]:
    """The pairs of the chain (by index) whose first layer leaves records
    to the second (`[mod] leaves_to`): their English mods are replayed in
    that order alone. The layer has no Spanish for the records it leaves,
    so an order that shows its mod's copies is not supported
    (plan/261113-1846/D5)."""
    at = {item.id: n for n, item in enumerate(chain)}
    return [(n, at[item.leaves_to]) for n, item in enumerate(chain) if item.leaves_to in at]


def played(layout: Tree, layer: str, others: Collection[str],
           mod: merge.File | None = None) -> merge.File:
    """The layer's English mod as a replay with the mod layers `others`
    loads it: the whole file when the layer it leaves records to is among
    them, whose own copies then follow, else `mod`, the file less those
    records (read when not given)."""
    if layout.layer(layer).leaves_to in others:
        return overlay.english_file(layout, layer, whole=True)[0]
    return mod or overlay.english_file(layout, layer)[0]


def target_orders(maps: Maps, records: list[Record], refused: dict[str, str]
                  ) -> tuple[dict[str, list[str]], list[str]]:
    """Each touched Spanish topic's target order (folded topic -> ids) over
    the source's placed INFOs: those the build emits or refuses only for a
    string (tools/mods/topic_order.py), and the problems of the topics it
    cannot map."""
    problems: list[str] = []
    groups: list[tuple[str, str, list[topic_order.Placed]]] = []
    for rec, dial in generate.with_dialogue(records):
        if rec.get('type') == 'Dialogue':
            groups.append((str(rec['id']), str(rec.get('dialogue_type')), []))
            continue
        if rec.get('type') != 'DialogueInfo' or dial is None or not groups:
            continue
        reason = refused.get(mod_source.record_key(rec, str(dial.get('id'))))
        if reason is not None and reason not in generate.STRING_REASONS:
            continue
        try:
            if generate.spare(maps, rec, dial):
                continue
            topic, rid = maps.info(str(dial['id']), str(rec['id']),
                                   str(dial.get('dialogue_type')))
        except MapError as error:
            problems.append(f'DialogueInfo:{dial.get("id")}:{rec.get("id")}: {error}')
            continue
        groups[-1][2].append(topic_order.Placed(rec, topic, rid))
    try:
        return topic_order.targets(maps, groups), problems
    except MapError as error:
        return {}, problems + [f'no target order: {error}']


def english_orders(files: list[merge.File], mods: list[merge.File], layer_maps: list[Maps],
                   refused: list[dict[str, str]],
                   problems: list[str]) -> list[dict[tuple[str, str], list[str]]]:
    """For each English mod of `mods` (with its layer's maps in
    `layer_maps`), the order the English game (`files`: the English masters,
    then the mods in load order) leaves the lines that mod writes last,
    mapped to the parent's ids: (folded Spanish topic, folded English
    topic) -> ids. A line an earlier mod moved stays where that mod put it,
    so a later mod's line placed after it follows it there, as in the
    English game (TOOL-0785). Each English topic is kept apart, so two
    merged into one Spanish topic are not ordered against each other. A
    line its layer's build refuses for more than a string (`refused`, by
    folded source key, as `target_orders` reads it) is left out, as the engine
    leaves it where the parent has it; any other line its layer cannot map
    is added to `problems`."""
    state = merge.load(files)
    out: list[dict[tuple[str, str], list[str]]] = [{} for _mod in mods]
    owner = {merge.fold(mod.name): n for n, mod in enumerate(mods)}
    for key, topic in state.topics.items():
        tid, kind = str(topic.record.get('id')), str(topic.record.get('dialogue_type'))
        for line in topic.order.final():
            at = owner.get(merge.fold(line.file))
            if at is None:
                continue
            reason = refused[at].get(merge.fold(mod_source.record_key(line.record, tid)))
            if reason is not None and reason not in generate.STRING_REASONS:
                continue
            try:
                name, pid = layer_maps[at].info(tid, str(line.record.get('id')), kind)
            except MapError as error:
                problems.append(f'DialogueInfo:{tid}:{line.record.get("id")}: {error}')
                continue
            out[at].setdefault((merge.fold(name), key), []).append(merge.fold(pid))
    return out


def combined(layout: Tree, layer: str, maps: Maps | None = None) -> list[str]:
    """The problems of the layer's plugin loaded after the mod layers it
    loads after (see the module docstring), each prefixed with the order;
    none for a layer that loads after none. Every layer's build must be
    current: the check set runs it first (tools/checks/runner.py#after_of)."""
    name = layout.layer(layer).id
    earlier = {item.id for item in layout.loads_after(name)}
    if not earlier:
        return []
    # The layers it loads after and its mod ancestors, in the order the
    # player loads them, then itself: an ancestor's plugin sits between
    # them as its place says (plan/261126-1044/D2).
    wanted = earlier | {item.id for item in layout.ancestry(name) if item.mod is not None}
    chain = [item for item in layout.installed(name) if item.id in wanted and item.id != name]
    chain.append(layout.layer(name))
    maps = maps or Maps(layout, name)
    root = layout.layer().id
    shown = ' + '.join([root] + [item.id for item in chain])
    # The files of the chain are placed below; the maps' hold the ancestors'.
    names = {merge.fold(str(n)) for item in chain for n in (item.mod, item.overlay)}
    base = [f for f in maps.english_files if merge.fold(f.name) not in names]
    spanish = [f for f in maps.parent_files if merge.fold(f.name) not in names]
    english: list[merge.File] = []
    plugins: list[merge.File] = []
    # Each key: the overlay that writes it last, its English mod, and
    # whether it deletes it; and the record that layer's build holds there.
    keys: dict[Key, tuple[str, str, bool]] = {}
    values: dict[Key, Record] = {}
    # Each layer's maps and its build's refusals, in chain order.
    layer_maps: list[Maps] = []
    refused: list[dict[str, str]] = []
    # The lines each layer's plugin writes, by folded topic.
    wrote: list[dict[str, set[str]]] = []
    out: list[str] = []
    # One loaded maps per parent, as tools/checks/layer_clash.py#clashes keeps.
    kin: dict[str | None, Maps] = {maps.parent: maps}
    ids = {item.id for item in chain}
    for item in chain:
        assert item.overlay is not None
        wrote.append({})
        if item.id == name:
            mine = maps
        else:
            mine = kin[item.parent].sibling(item.id) if item.parent in kin \
                else Maps(layout, item.id)
            kin.setdefault(item.parent, mine)
        source = mod_source.load(layout, item.id)
        mod, size = overlay.english_file(layout, item.id, source)
        english.append(played(layout, item.id, ids, mod))
        placed = generate.read_placed(layout, item.id)
        plugins.append(merge.plugin_file(item.overlay, overlay.records(
            placed, mod, size, overlay.core_keys(mine.parent_files))))
        held = {generate.emitted_key(rec, dial): rec
                for rec, dial in generate.with_dialogue(placed)}
        # The source's keys, then the parent lines the layer splits by speaker sex.
        states = [state for rec, dial in generate.emitted_source(layout, item.id, source.records)
                  for state in generate.mapped_states(mine, rec, dial)]
        states += [(key, False) for key, _row in generate.speaker_split_keys(mine)]
        for key, gone in states:
            if key[0] != 'Header' and key[0] not in WORLD:
                keys[key] = (item.overlay, mod.name, gone)  # a later layer's record wins
                if key in held:
                    values[key] = held[key]
                else:
                    values.pop(key, None)
            if key[0] == 'DialogueInfo':
                wrote[-1].setdefault(key[1], set()).add(key[2])
        layer_maps.append(mine)
        refused.append({merge.fold(key): reason for key, reason
                        in generate.read_refused(layout, item.id).items()})
    state = merge.load(base + english + spanish + plugins)
    out += list(state.problems)
    for topic in sorted(maps.erased_topics & set(state.topics)):
        out.append(f'the topic {state.topics[topic].record.get("id")!r}, which the parent '
                   f'erases, is live again from {state.topics[topic].file}')
    for key, (plugin, mod_name, gone) in keys.items():
        found_live = live_file(state, key)
        if gone:
            if found_live is not None:
                out.append(f'{generate.show_key(key)} is live from {found_live[1]}; {plugin} '
                           'deletes it')
        elif found_live is None:
            out.append(f'{generate.show_key(key)} is not live')
        elif merge.fold(found_live[1]) != merge.fold(plugin) and not left_to(
                found_live, key, frozenset({merge.fold(mod_name)}), values.get(key)):
            out.append(f'{generate.show_key(key)} is live from {found_live[1]}, not {plugin}')
    for item, target, own in zip(chain, english_orders(base + english, english, layer_maps,
                                                       refused, out), wrote):
        for (topic, _english), order in sorted(target.items()):
            now = [merge.fold(line.record.get('id')) for line in state.order(topic)]
            wanted = {merge.fold(rid) for rid in order} & own.get(topic, set())
            held = [rid for rid in now if rid in wanted]
            live = set(now)
            want = [merge.fold(rid) for rid in order
                    if merge.fold(rid) in live and merge.fold(rid) in wanted]
            if held != want:
                moved = [f'{rid} at {n}' for n, (rid, other) in enumerate(zip(held, want))
                         if rid != other][:3]
                out.append(f'the topic {topic!r} does not hold the English order of '
                           f'{item.id}\'s lines: ' + ', '.join(moved))
    orders = every_place(base, spanish + plugins,
                         [(mod, str(item.overlay)) for mod, item in zip(english, chain)],
                         ahead=left_ahead(chain))
    out += replay(orders, scope(english, base + english + spanish + plugins, spanish + plugins))
    return [f'{shown}: {line}' for line in out]


def errata_file(layout: Tree, layer: str) -> merge.File | None:
    """A layer's errata as the build wrote it (tools/build/errata.py#plugin_json),
    or None when it wrote none. The errata build must be current: the check
    set runs it first (tools/checks/runner.py#after_of)."""
    from tools.build import errata as gen
    path = gen.plugin_json(layer)
    if not path.is_file():
        return None
    return merge.plugin_file(path.stem + '.esp', json.loads(path.read_text(encoding='utf-8')))


def errata_replays(layout: Tree, layer: str, maps: Maps) -> list[str]:
    """The erratas in their places (plan/261111-1730/PO1, PO5), for the mod
    layer's English chain (its mod ancestors, then itself;
    plan/261126-1044/D10) and, from the last layer of its set
    (`last_of_set`), for the whole installed order
    (tools/layout.py#Tree.installed): each English mod anywhere after its
    masters and before its overlay, core's errata right after core's
    plugins and each mod layer's right after its overlay, must leave the
    end state that the log judged on exactly those plugins
    (tools/build/errata.py#errata) leaves loaded after them, within what an
    errata writes (`Scope`). Then core's errata after the layer's overlay,
    with the layer's errata last, must leave the state of its right place
    (plan/261111-1730/I4). Core alone needs no replay: its errata is that judgment itself.
    Nothing is replayed when the root layer keeps no errata log."""
    from tools.build import errata as gen
    root = layout.layer().id
    if layout.errata_plugin(root) is None:
        return []
    core = errata_file(layout, root)
    if core is None:
        return [f'{gen.plugin_json(root).relative_to(layout.root)} is missing; build the errata']
    made = gen.plan(gen.read(layout.path(root, 'errata')), layout.plugin_dirs(root))
    keep = gen.read_keep(layout.place(root, 'errata-keep'))
    # What the layer may load with (tools/layout.py#Tree.installed): the
    # last layer of each set replays it whole, the bundle's layers that load
    # after it included (plan/261126-1044/D13, D14).
    mods = layout.installed(layer)
    # The layer's own English chain: each mod ancestor, then the layer
    # (plan/261126-1044/D10).
    own = [item for item in layout.ancestry(layer) if item.mod is not None]
    chains = [own]
    if len(mods) > len(own) and last_of_set(layout, layer):
        chains.append(mods)
    out: list[str] = []
    for chain in chains:
        # Core's files alone: the maps also hold each mod ancestor's, which
        # the chain places itself, core's errata between.
        names = {merge.fold(name) for item in chain for name in (item.mod, item.overlay)}
        base = [f for f in maps.english_files if merge.fold(f.name) not in names]
        spanish = [f for f in maps.parent_files if merge.fold(f.name) not in names]
        english: list[merge.File] = []
        overlays: list[merge.File] = []
        middle = spanish + [core]
        erratas = [core]
        judged_on: gen.ModPlugins = []
        ids = {item.id for item in chain}
        for item in chain:
            assert item.overlay is not None
            english.append(played(layout, item.id, ids))
            # The log is judged on what the layer holds in the game: a record
            # its plugin leaves to the English mod is still its own (TOOL-0917).
            judged_on.append((item.id, gen.on_english(item.id)))
            overlays.append(merge.plugin_file(str(item.overlay),
                                              generate.read_shipped(layout, item.id)))
            middle.append(overlays[-1])
            mine = errata_file(layout, item.id)
            if mine is not None:
                middle.append(mine)
                erratas.append(mine)
        judged = gen.errata(made, judged_on, layout.plugin_dirs(root), root, keep)
        behind = [f.name for f in base + spanish + overlays]
        whole = merge.File('the log judged on these plugins', behind, judged.records(behind))
        declared = Placed('the log judged on these plugins', base + english
                          + spanish + overlays + [whole])
        # Every file this pass loads but the English ones is ours (D9).
        where = scope(erratas + [whole], declared.files + middle,
                      spanish + overlays + erratas + [whole])
        orders = every_place(base, middle, [
            (mod, str(item.overlay)) for mod, item in zip(english, chain)], where,
            left_ahead(chain))
        shown = ' + '.join([root] + [item.id for item in chain])
        out += [f'errata, {shown}: {line}' for line in replay([declared] + orders, where)]
        mine = errata_file(layout, chain[-1].id)
        if chain is own and mine is not None:
            # Core's errata moved after the layer's overlay, the layer's
            # errata still last. A mod ancestor's errata masters core's, so
            # it moves with it.
            before = middle[len(spanish) + 1:-1]
            moving = [core] + [f for f in before if any(f is e for e in erratas)]
            right = base + english + spanish + [core] + before + [mine]
            moved = base + english + spanish + overlays + moving + [mine]
            out += [f'errata, {shown}: {line}' for line in replay(
                [Placed('core\'s errata in its place', right),
                 Placed(f'{core.name} after {overlays[-1].name}', moved)],
                scope(moving, right, spanish + [core] + before + [mine]))]
    return out


def last_of_set(layout: Tree, layer: str) -> bool:
    """Whether the mod layer is the last of its set its install loads
    (tools/layout.py#Tree.installed), whose run judges the set whole
    (`errata_replays`, `set_answers`)."""
    name = layout.layer(layer).id
    top = layout.head(name)
    return [item.id for item in layout.installed(name) if layout.head(item.id) == top][-1] == name


def set_answers(layout: Tree, layer: str, maps: Maps) -> list[str]:
    """DEC-0176 on the whole set (plan/261126-1044/D3), from its last layer:
    every layer it may load with, in load order (tools/layout.py#Tree.installed),
    each English mod after the masters and each plugin as it ships (a
    draft's from its placed records), and no NPC of the merged state
    answers two Spanish ids of one English topic the chain renames per
    master (tools/mods/split_topics.py#set_answer_problems). Each build
    holds its own chain to it; layers that each pass alone may not."""
    mods = layout.installed(layer)
    own = [item for item in layout.ancestry(layer) if item.mod is not None]
    if len(mods) <= len(own) or not last_of_set(layout, layer):
        return []
    names = {merge.fold(str(n)) for item in mods for n in (item.mod, item.overlay)}
    base = [f for f in maps.english_files if merge.fold(f.name) not in names]
    spanish = [f for f in maps.parent_files if merge.fold(f.name) not in names]
    english: list[merge.File] = []
    plugins: list[merge.File] = []
    core = overlay.core_keys(spanish)
    ids = {item.id for item in mods}
    for item in mods:
        assert item.overlay is not None
        mod, size = overlay.english_file(layout, item.id)
        english.append(played(layout, item.id, ids, mod))
        # Its parent's files are core's and each mod ancestor's plugin,
        # which load before it here.
        ancestors = {a.overlay for a in layout.ancestry(item.id)[:-1] if a.overlay}
        keys = core | overlay.core_keys([p for p in plugins if p.name in ancestors])
        plugins.append(merge.plugin_file(item.overlay, overlay.records(
            generate.read_placed(layout, item.id), mod, size, keys)))
    files = base + english + spanish + plugins
    state = merge.load(files)
    shown = ' + '.join([layout.layer().id] + [item.id for item in mods])
    return [f'set, {shown}: {line}'
            for line in split_topics.set_answer_problems(maps, state, files)]


@mod_source.held()
def problems(layout: Tree, layer: str) -> tuple[list[str], int]:
    maps = Maps(layout, layer)
    name = layout.layer(layer).overlay
    assert name is not None
    source = mod_source.load(layout, layer)
    built = generate.read_built(layout, layer)
    placed = generate.read_placed(layout, layer)
    mod, size = overlay.english_file(layout, layer, source)
    emitted = generate.emitted_source(layout, layer, source.records)
    keys = [state for rec, dial in emitted if rec.get('type') != 'PathGrid'
            for state in generate.mapped_states(maps, rec, dial)]
    keys += grid_states(maps.english_files, mod, [
        rec for rec, _dial in emitted if rec.get('type') == 'PathGrid'])
    keys += [(key, False) for key, _row in generate.speaker_split_keys(maps)]
    targets, found = target_orders(maps, source.records,
                                   generate.read_refused(layout, layer))
    by_key = {generate.emitted_key(rec, dial): rec
              for rec, dial in generate.with_dialogue(built)}
    shipped = overlay.records(placed, mod, size, overlay.core_keys(maps.parent_files))
    plugin = merge.plugin_file(name, shipped)
    files = (maps.english_files + [mod] + maps.parent_files + [plugin])
    orders = places(maps.english_files, maps.parent_files + [plugin], [(mod, name)])
    return (found + check(files, name, keys, maps.erased_topics, maps.parent_state, by_key,
                          targets, frozenset({merge.fold(mod.name)}))
            + replay(orders, scope([mod], files, maps.parent_files + [plugin]))
            + combined(layout, layer, maps)
            + errata_replays(layout, layer, maps)
            + set_answers(layout, layer, maps), len(files))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', required=True)
    args = parser.parse_args(argv)
    layout = tree()
    try:
        found, count = problems(layout, layout.layer(args.layer).id)
    except (mod_source.SourceError, generate.GenerateError, MapError, OSError,
            ValueError) as error:
        found, count = [str(error)], 0
    for line in found:
        print(f'load-order: {line}')
    print(f'load-order: {len(found)} problems, {count} files')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
