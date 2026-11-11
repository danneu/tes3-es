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
    draft's refused records aside, tools/mods/generate.py#read_refused);
  - each topic the plugin touches in its target order: the mod's merged
    English order mapped onto the parent, per Spanish topic, with the new,
    moved and deleted lines (tools/mods/topic_order.py#target); a topic
    with no placed line keeps the parent's order;
  - cells (tools/mods/merge.py#load_cells, plan G7, I3): every cell the
    source writes is live under the parent's name, every path grid live
    from the plugin, and every reference the plugin writes live from it
    where it writes it (or gone, where it deletes one); no English interior
    the parent renames holds a reference the parent, read without the
    English mod, leaves out of it; and
    no RefNum the plugin writes is live in two cells, as the engine's
    reference registry holds one object per RefNum (plan AR2). Only the
    cells the plugin can change are modeled.

A mod layer that loads after others (tools/layout.py#Tree.loads_after,
plan D7 and I6) is replayed a second time after them, each English mod
after the masters and each plugin as it ships (a draft's from its placed
records, as below), in tree order (`combined`): no refused file, no topic the parent
erases live again, every record of each layer live from the last layer
that emits it (or gone, where that one deletes it), and every touched topic
holding each layer's target order among its own lines that are live. Its
cells are left to the replay of each layer alone.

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
from dataclasses import dataclass, field
import sys
from typing import Any

from tools.checks.check_esm_reverts import header_masters
from tools.layout import Tree, tree
from tools.mods import generate, merge, overlay, source as mod_source, topic_order
from tools.mods.renames import MapError, Maps

Record = dict[str, Any]
Key = tuple[str, ...]


def plugin_file(name: str, records: list[Record]) -> merge.File:
    """A built plugin as a content file: its header masters and records."""
    return merge.File(name, header_masters(records),
                      [r for r in records if r.get('type') not in ('Header', 'TES3')])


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


def world_problems(files: list[merge.File], plugin: str, keys: list[tuple[Key, bool]],
                   renamed: set[str], english: frozenset[str] = frozenset()) -> list[str]:
    """The cell problems of the module docstring. `renamed` are the cell
    keys of the English interiors the parent renames, and `english` the
    English mods (folded): what the parent gives a cell is read without
    them. A refused plugin writes nothing, which `load` reports."""
    loaded, _problems = merge.loadable(files)
    at = next((n for n, item in enumerate(loaded) if merge.fold(item.name) == merge.fold(plugin)),
              None)
    if at is None:
        return []
    mine = loaded[at]
    # Only the cells the plugin can change are modeled: its own, the
    # renamed interiors, and every cell that can place one of its RefNums.
    # An interior gains references only from a record of its own (a moved
    # reference goes only to an exterior), so only the renamed interiors
    # the plugin writes can gain one.
    nums: set[merge.RefNum] = set()
    written: set[str] = set()
    for rec in mine.records:
        if rec.get('type') == 'Cell':
            written.add(merge.cell_key(rec))
            nums.update(merge.ref_num(ref, mine.name, mine.masters)
                        for ref in rec.get('references') or [])
    renamed = renamed & written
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
    names = {key[1]: parent.name(key[1]) for key, _gone in keys if key[0] == 'Cell'}
    before = {key: set(parent.cells[key].live()) if key in parent.cells else set()
              for key in renamed}
    for item in loaded[at:]:
        cells.load(item)
    out: list[str] = []
    for key, gone in keys:
        if key[0] == 'Cell' and not gone:
            now = cells.name(key[1])
            if now is None:
                out.append(f'{generate.show_key(key)} is not live')
            elif names[key[1]] is not None and now != names[key[1]]:
                out.append(f'{generate.show_key(key)} is named {now!r}; the parent names it '
                           f'{names[key[1]]!r}')
        elif key[0] == 'PathGrid' and not gone:
            grid = cells.grids.get(key[1])
            if grid is None:
                out.append(f'{generate.show_key(key)} is not live')
            elif merge.fold(grid[1]) != merge.fold(plugin):
                out.append(f'{generate.show_key(key)} is live from {grid[1]}, not {plugin}')
    live: dict[str, dict[merge.RefNum, merge.Ref]] = {}
    for rec in mine.records:
        if rec.get('type') != 'Cell':
            continue
        home = merge.cell_key(rec)
        for ref in rec.get('references') or []:
            num = merge.ref_num(ref, mine.name, mine.masters)
            moved = ref.get('moved_cell')
            where = f'ext:{int(moved[0])},{int(moved[1])}' if moved and home.startswith(
                'ext:') else home
            if where not in live:
                live[where] = cells.cells[where].live() if where in cells.cells else {}
            found = live[where].get(num)
            shown = f'reference {num[0]}#{num[1]} {ref.get("id")} in Cell:{where}'
            if ref.get('deleted'):
                if found is not None:
                    out.append(f'{shown} is live from {found.file}; {plugin} deletes it')
            elif found is None:
                out.append(f'{shown} is not live')
            elif found.record is not ref:
                out.append(f'{shown} is live from {found.file}, not {plugin}')
    for key in sorted(renamed):
        now = set(cells.cells[key].live()) if key in cells.cells else set()
        added = now - before[key]
        if added:
            out.append(f'the English interior {key[4:]!r}, which the parent renames, holds '
                       f'{len(added)} references the parent leaves out of it')
    for num, where in sorted(cells.shared().items()):
        if num not in nums:
            continue
        out.append(f'reference {num[0]}#{num[1]} is live in {len(where)} cells: '
                   + ', '.join(sorted(where)))
    return out


def check(files: list[merge.File], plugin: str, keys: list[tuple[Key, bool]],
          erased: set[str], parent: merge.State, built: dict[Key, Record],
          targets: dict[str, list[str]] | None = None,
          renamed: set[str] | None = None,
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
        if key[0] in ('Dialogue', 'DialogueInfo'):
            touched.add(key[1])
        found = live_file(state, key)
        if gone:
            if found is not None:
                out.append(f'{generate.show_key(key)} is live from {found[1]}; {plugin} '
                           'deletes it')
        elif found is None:
            out.append(f'{generate.show_key(key)} is not live')
        elif merge.fold(found[1]) != merge.fold(plugin):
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
    if renamed is not None or any(key[0] in WORLD for key, _gone in keys):
        out += world_problems(files, plugin, keys, renamed or set(), english)
    return out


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


@dataclass
class Live:
    """The dialogue the engine holds once the release order loads a mod
    layer's plugin (`live_dialogue`), read from its build's records alone
    in the English mod's place, which `problems` proves gives the shipped
    plugin's end state: `records`, each topic the
    plugin writes as its Dialogue record and then its live lines in the
    merged order, each line's prev_id and next_id set to its neighbours
    there (the engine keeps only the order), and the Python ids of the
    lines the plugin wrote (`ours`) and of those a draft places too, which
    wait for their Spanish (`placed`, a superset). The text checks of a mod
    layer read it, so they judge what the player sees, whatever the
    plugin's chain; the verdict tables name the placed lines. `state` is
    the whole merged store, every topic included."""
    plugin: str
    records: list[Record]
    ours: set[int]
    placed: set[int] = field(default_factory=set)
    state: merge.State = field(default_factory=merge.State)


def live_dialogue(layout: Tree, layer: str, maps: Maps | None = None) -> Live:
    """A draft is merged with its placed plugin, as `problems` proves its
    order, so a line placed after one that waits for its Spanish sits where
    it will; only the lines the built plugin holds are `ours`. `maps` is
    the layer's, when the caller has loaded them."""
    maps = maps or Maps(layout, layer)
    name = layout.layer(layer).mod
    assert name is not None
    built = {generate.emitted_key(rec, dial)
             for rec, dial in generate.with_dialogue(generate.read_built(layout, layer))}
    placed = generate.read_placed(layout, layer)
    state = merge.load(maps.english_files + maps.parent_files + [plugin_file(name, placed)])
    out = Live(name, [], set(), state=state)
    seen: set[str] = set()
    for rec in placed:
        if rec.get('type') != 'Dialogue' or merge.fold(rec.get('id')) in seen:
            continue
        seen.add(merge.fold(rec.get('id')))
        topic = state.topics.get(merge.fold(rec.get('id')))
        if topic is None:
            continue
        out.records.append(topic.record)
        lines = topic.order.final()
        for n, line in enumerate(lines):
            here = dict(line.record, prev_id=str(lines[n - 1].record.get('id')) if n else '',
                        next_id=str(lines[n + 1].record.get('id')) if n + 1 < len(lines)
                        else '')
            out.records.append(here)
            if merge.fold(line.file) == merge.fold(name):
                out.placed.add(id(here))
                if generate.emitted_key(here, topic.record) in built:
                    out.ours.add(id(here))
    return out


def combined(layout: Tree, layer: str, maps: Maps | None = None) -> list[str]:
    """The problems of the layer's plugin loaded after the mod layers it
    loads after (see the module docstring), each prefixed with the order;
    none for a layer that loads after none. Every layer's build must be
    current: the check set runs it first (tools/checks/runner.py#after_of)."""
    chain = layout.loads_after(layer) + [layout.layer(layer)]
    if len(chain) < 2:
        return []
    maps = maps or Maps(layout, layer)
    shown = ' + '.join([str(maps.parent)] + [item.id for item in chain])
    english: list[merge.File] = []
    plugins: list[merge.File] = []
    keys: dict[Key, tuple[str, bool]] = {}
    targets: list[dict[str, list[str]]] = []
    out: list[str] = []
    for item in chain:
        assert item.overlay is not None
        mine = maps if item.id == layout.layer(layer).id else maps.sibling(item.id)
        source = mod_source.load(layout, item.id)
        mod, size = overlay.english_file(layout, item.id, source)
        english.append(mod)
        plugins.append(plugin_file(item.overlay, overlay.records(
            generate.read_placed(layout, item.id), mod, size,
            mine.english_files + mine.parent_files)))
        for rec, dial in generate.emitted_source(layout, item.id, source.records):
            for key, gone in generate.mapped_states(mine, rec, dial):
                if key[0] != 'Header' and key[0] not in WORLD:
                    keys[key] = (item.overlay, gone)  # a later layer's record wins
        found, missed = target_orders(mine, source.records,
                                      generate.read_refused(layout, item.id))
        out += missed
        targets.append(found)
    state = merge.load(maps.english_files + english + maps.parent_files + plugins)
    out += list(state.problems)
    for topic in sorted(maps.erased_topics & set(state.topics)):
        out.append(f'the topic {state.topics[topic].record.get("id")!r}, which the parent '
                   f'erases, is live again from {state.topics[topic].file}')
    for key, (plugin, gone) in keys.items():
        found_live = live_file(state, key)
        if gone:
            if found_live is not None:
                out.append(f'{generate.show_key(key)} is live from {found_live[1]}; {plugin} '
                           'deletes it')
        elif found_live is None:
            out.append(f'{generate.show_key(key)} is not live')
        elif merge.fold(found_live[1]) != merge.fold(plugin):
            out.append(f'{generate.show_key(key)} is live from {found_live[1]}, not {plugin}')
    for item, target in zip(chain, targets):
        for topic, order in sorted(target.items()):
            now = [merge.fold(line.record.get('id')) for line in state.order(topic)]
            wanted = {merge.fold(rid) for rid in order}
            held = [rid for rid in now if rid in wanted]
            live = set(now)
            want = [merge.fold(rid) for rid in order if merge.fold(rid) in live]
            if held != want:
                moved = [f'{rid} at {n}' for n, (rid, other) in enumerate(zip(held, want))
                         if rid != other][:3]
                out.append(f'the topic {topic!r} does not hold {item.id}\'s target order among '
                           'its lines: ' + ', '.join(moved))
    return [f'{shown}: {line}' for line in out]


def problems(layout: Tree, layer: str) -> tuple[list[str], int]:
    maps = Maps(layout, layer)
    name = layout.layer(layer).overlay
    assert name is not None
    source = mod_source.load(layout, layer)
    built = generate.read_built(layout, layer)
    placed = generate.read_placed(layout, layer)
    keys = [state for rec, dial in generate.emitted_source(layout, layer, source.records)
            for state in generate.mapped_states(maps, rec, dial)]
    targets, found = target_orders(maps, source.records,
                                   generate.read_refused(layout, layer))
    by_key = {generate.emitted_key(rec, dial): rec
              for rec, dial in generate.with_dialogue(built)}
    mod, size = overlay.english_file(layout, layer, source)
    shipped = overlay.records(placed, mod, size, maps.english_files + maps.parent_files)
    files = (maps.english_files + [mod] + maps.parent_files + [plugin_file(name, shipped)])
    renamed = {'int:' + english for english in maps.world.clones}
    return (found + check(files, name, keys, maps.erased_topics, maps.parent_state, by_key,
                          targets, renamed, frozenset({merge.fold(mod.name)}))
            + combined(layout, layer, maps), len(files))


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
