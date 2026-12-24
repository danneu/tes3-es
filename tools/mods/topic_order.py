"""The order a mod layer's plugin gives each topic it touches (plan G3-G5).

Plan G3, G4 and G5 of docs/plans/20261023-pfp-replacement-layer.md. A mod
adds, moves and deletes lines in the English order of a topic; the plugin
must leave the parent's Spanish topic in the same order, with the parent's
ids. Both the generator (tools/mods/generate.py) and the `load-order` check
(tools/checks/load_order.py) ask this module, so they cannot disagree:

  english   the mod's merged English order of one topic: the masters' order
            (`Maps.english_state`) with the mod's placed INFOs inserted in
            file order, as the engine inserts them (tools/mods/merge.py);
  target    that order mapped onto the parent, per Spanish topic: each
            English line becomes the parent's id under the Spanish topic
            that holds it (`Maps.info`; a topic the parent renames per
            master splits by master, G4), a new line keeps the mod's id,
            a DELETED one goes, and every parent line with no English line
            of this topic (a sex twin or copy the parent added, or a line of
            another English topic the parent merged in) stays after the
            parent line before it. The lines of a topic the layer folds
            into the parent's (`Maps.folds`) all go before the lines the
            topic holds: the mod's topic stands in for the old one, whose
            lines, where the mod leaves them on, would answer first and
            hide its own. So a line the parent splits by sex keeps
            its copies right after it, and a DELETED one, or one the layer
            keeps whole (tools/mods/overrides.py), deletes them. A line the
            layer splits itself by player or speaker sex
            (tools/mods/generate.py#own_split_spec), or as the parent
            splits its donors (tools/mods/generate.py#donor_split), has its
            twin or Female copy right after it, and a parent line it
            splits by speaker sex (`Maps.speaker_split_lines`) its Female
            copy.

A placed INFO is one the plugin carries for its order: emitted, or refused
only for a string (its place is proven while P5 translates it, see
tools/mods/generate.py#Generated.placed). An INFO refused for anything else
stays where the parent has it, as the engine leaves it.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from tools.mods import merge, overlay, overrides
from tools.mods.renames import Maps, fold
from tools.mods.source import record_key
from tools.tree import align

Record = dict[str, Any]


@dataclass(frozen=True)
class Placed:
    """One placed source INFO: the mod's record and the Spanish topic and
    the parent's id it lands on."""
    record: Record
    topic: str
    id: str


def english(maps: Maps, topic: str, placed: list[Record]) -> list[merge.Line]:
    """The mod's merged English order of `topic`: the masters' with the
    placed INFOs inserted in file order, the DELETED ones gone."""
    known = maps.english_state.topics.get(fold(topic))
    order = known.order.copy() if known is not None else merge.InfoOrder()
    for rec in placed:
        order.insert(rec, 'mod')
    return order.final()


def target(maps: Maps, topic: str, kind: str, placed: list[Placed],
           base: dict[str, list[str]] | None = None) -> dict[str, list[str]]:
    """Folded Spanish topic -> the parent ids in the order the plugin must
    leave it (see the module docstring), for each Spanish topic the English
    `topic` maps to or a placed INFO lands on. `base` is each Spanish
    topic's order before this English topic's lines are placed (default:
    the parent's), so the lines of another English topic the parent merged
    into the same Spanish topic keep the places an earlier call gave them."""
    lines = english(maps, topic, [item.record for item in placed])
    where = {fold(item.record.get('id')): item for item in placed}

    def declared(item: Placed) -> Record:
        """The mod's record with the filters the layer declares for it."""
        return maps.declared(record_key(item.record, topic), item.record)
    # A DELETED line takes the parent's sex copies of it along (Maps.copies).
    gone = {(fold(item.topic), fold(rid)) for item in placed if merge.deleted(item.record)
            for rid in [item.id] + [str(rec.get('id'))
                                    for rec, _of in maps.copies(item.topic, item.id)]}
    # A line the layer keeps whole (tools/mods/overrides.py), or its donors
    # keep whole (generate.py#donor_whole), deletes its copies.
    from tools.mods.generate import donor_split, donor_whole, own_split_spec  # noqa: E402
    gone |= {(fold(item.topic), fold(rec.get('id'))) for item in placed
             if maps.unsplit(topic, item.record) is not None
             or donor_whole(maps, declared(item), item.topic, item.id)
             for rec, _of in maps.copies(item.topic, item.id)}
    # A line the layer splits itself (tools/mods/overrides.py; its copy id
    # is the spec's, generate.py#own_split_spec), or splits as the parent
    # splits its donors (generate.py#donor_split), takes its copy right
    # after it.
    split: dict[tuple[str, str], str] = {}
    for item in placed:
        if merge.deleted(item.record):
            continue
        spec = own_split_spec(maps, topic, item.record)
        if spec is not None:
            split[(fold(item.topic), fold(item.id))] = spec.copy_id(item.id)
        elif donor_split(maps, declared(item), topic, item.topic, item.id):
            split[(fold(item.topic), fold(item.id))] = align.twin_id(item.id)
    # A parent line the layer splits by speaker sex (tools/mods/overrides.py
    # `speaker-split`) takes its Female copy right after it.
    splits = set(maps.speaker_split_lines)
    copy_ids = {(name, fold(overrides.speaker_copy_id(pid))) for name, pid in splits}
    spanish: dict[str, list[str]] = {fold(s): [] for s in maps.topics_of(topic, kind)}
    for item in placed:
        spanish.setdefault(fold(item.topic), [])
    seq: dict[str, list[str]] = {name: [] for name in spanish}
    for line in lines:
        rid = str(line.record.get('id'))
        item = where.get(fold(rid))
        name, pid = (item.topic, item.id) if item is not None else maps.info(topic, rid, kind)
        seq.setdefault(fold(name), []).append(pid)
    out: dict[str, list[str]] = {}
    for name, mine in seq.items():
        ours = {fold(pid) for pid in mine}
        # Each parent line this English topic does not order, by the line of
        # it before it (None: before the first).
        follow: dict[str | None, list[str]] = {}
        anchor: str | None = None
        if base is not None and name in base:
            before = base[name]
        else:
            before = [str(line.record.get('id')) for line in maps.parent_order(name)[0]]
        for pid in before:
            if (name, fold(pid)) in gone or (name, fold(pid)) in copy_ids:
                continue
            if fold(pid) in ours:
                anchor = fold(pid)
            else:
                follow.setdefault(anchor, []).append(pid)
        others = follow.get(None, [])
        folded = kind == 'Topic' and maps.folds.get(fold(topic)) == name
        result = [] if folded else list(others)
        for pid in mine:
            result.append(pid)
            if (name, fold(pid)) in split:
                result.append(split[(name, fold(pid))])
            result += follow.get(fold(pid), [])
        if folded:
            result += others
        out[name] = [rid for pid in result for rid in [pid] + (
            [overrides.speaker_copy_id(pid)] if (name, fold(pid)) in splits else [])]
    return out


def targets(maps: Maps, groups: list[tuple[str, str, list[Placed]]]) -> dict[str, list[str]]:
    """`target` over each (English topic, dialogue type, placed INFOs) of
    the source in file order, each starting from the orders the ones before
    it left: folded Spanish topic -> its target order."""
    out: dict[str, list[str]] = {}
    for topic, kind, placed in groups:
        if placed:
            out.update(target(maps, topic, kind, placed, out))
    return out


def neighbours(order: list[str]) -> dict[str, tuple[str, str]]:
    """Folded id -> (prev_id, next_id) of each line of one target order."""
    return {fold(rid): (order[n - 1] if n else '', order[n + 1] if n + 1 < len(order) else '')
            for n, rid in enumerate(order)}


def replay(maps: Maps, topic: str, records: list[Record]) -> list[str]:
    """The ids, folded, the engine leaves in the parent's Spanish `topic`
    after the plugin's INFOs `records` (in plugin order) load onto it, each
    written as the shipped plugin writes it (tools/mods/overlay.py#restated)."""
    known = maps.parent_state.topics.get(fold(topic))
    order = known.order.copy() if known is not None else merge.InfoOrder()
    for rec in overlay.restated(records):
        order.insert(rec, 'plugin')
    return [fold(line.record.get('id')) for line in order.final()]
