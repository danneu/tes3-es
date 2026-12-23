"""Dialogue as the player sees it after a mod loads over its parents."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tools.layout import Tree
from tools.mods import generate, merge, overlay
from tools.mods.renames import Maps

Record = dict[str, Any]


@dataclass
class Live:
    """The merged store and live dialogue of a mod layer. The load-order
    check verifies that loading the build in the English mod's place gives
    the shipped result (tools/checks/load_order.py#problems).

    For each topic the plugin writes, `records` holds its Dialogue and
    live lines in engine order, with prev_id and next_id set to their
    neighbours. The text checks use `ours` to identify lines the plugin
    wrote by Python id. The verdict tables use `placed`, which includes
    draft lines still waiting for Spanish."""
    plugin: str
    records: list[Record]
    ours: set[int]
    placed: set[int] = field(default_factory=set)
    state: merge.State = field(default_factory=merge.State)


def live_dialogue(layout: Tree, layer: str, maps: Maps | None = None) -> Live:
    """A draft is merged with its placed plugin, as the load-order check proves its
    order, so a line placed after one that waits for its Spanish sits where
    it will; only the lines the built plugin holds are `ours`. `maps` is
    the layer's, when the caller has loaded them."""
    maps = maps or Maps(layout, layer, world=False)
    name = layout.layer(layer).mod
    assert name is not None
    built = {generate.emitted_key(rec, dial)
             for rec, dial in generate.with_dialogue(
                 generate.read_built(layout, layer, world=False))}
    placed = generate.read_placed(layout, layer, world=False)
    state = merge.load(maps.english_files + maps.parent_files + [overlay.build_file(name, placed)])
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
