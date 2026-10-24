"""How OpenMW merges a content list into one record store (plan E2, E3).

A model of `apps/openmw/mwworld/esmstore.cpp#ESMStore::load` over
tes3conv records, so the generator and the `load-order` check read the
order and the live records the engine ends with (OpenMW f4bec41 in
references/openmw):

- A content file whose master is missing or loads later is refused
  (`apps/openmw/mwworld/esmloader.cpp#EsmLoader::load`), and a content
  name listed twice aborts start-up (`apps/openmw/main.cpp`); names match
  case-insensitively.
- A flat record of a later file replaces the earlier one whole; a DELETED
  one erases it (`eraseStatic`).
- A DIAL sets the current topic, which carries across files; reloading a
  known DIAL keeps its infos. A DELETED DIAL erases the topic with its
  infos and does not reset the current topic, so an INFO after it attaches
  to the topic before it. Any other record but a DELETED one resets it,
  and an INFO with no current topic is dropped ("info record without
  dialog").
- An INFO joins its topic as `components/esm3/infoorder.hpp#InfoOrder::insertInfo`
  does: a known id with the same prev_id is replaced in place; any other
  INFO is moved or inserted after its prev_id (first when prev_id is empty,
  last when no line has that id). DELETED INFOs leave at the end
  (`removeDeleted`). Ids compare case-insensitively.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

Record = dict[str, Any]


def fold(value: Any) -> str:
    return str(value or '').lower()


def deleted(rec: Record) -> bool:
    return 'DELETED' in str(rec.get('flags', '')) or bool(rec.get('deleted'))


def flat_key(rec: Record) -> tuple[str, str] | None:
    """The store key of a record that a later file replaces whole, or None
    for the header, dialogue and the world records (cells, path grids and
    land merge by other rules no mod layer needs yet)."""
    kind = str(rec.get('type'))
    if kind in ('Header', 'TES3', 'Dialogue', 'DialogueInfo', 'Cell', 'PathGrid', 'Landscape'):
        return None
    rid = rec.get('id')
    if kind == 'Skill':
        rid = rec.get('skill_id')
    elif kind == 'MagicEffect':
        rid = rec.get('effect_id')
    return (kind, fold(rid)) if rid is not None else None


@dataclass(frozen=True)
class File:
    """One content file: its name, its header's masters and its records
    without the header, in file order."""
    name: str
    masters: list[str]
    records: list[Record]


@dataclass
class Line:
    record: Record
    file: str
    deleted: bool


class InfoOrder:
    """One topic's infos, ordered as `InfoOrder::insertInfo` orders them,
    as a doubly linked list keyed by folded id."""

    def __init__(self) -> None:
        self.lines: dict[str, Line] = {}
        self.prev: dict[str | None, str | None] = {None: None}
        self.next: dict[str | None, str | None] = {None: None}

    def _unlink(self, key: str) -> None:
        before, after = self.prev.pop(key), self.next.pop(key)
        self.next[before] = after
        self.prev[after] = before

    def _link_before(self, key: str, after: str | None) -> None:
        before = self.prev[after]
        self.next[before], self.prev[key] = key, before
        self.next[key], self.prev[after] = after, key

    def copy(self) -> InfoOrder:
        """An order to insert into that leaves this one as it is; the lines'
        records are shared."""
        out = InfoOrder()
        out.lines, out.prev, out.next = dict(self.lines), dict(self.prev), dict(self.next)
        return out

    def insert(self, rec: Record, file: str) -> None:
        key = fold(rec.get('id'))
        prev = fold(rec.get('prev_id'))
        line = Line(rec, file, deleted(rec))
        known = self.lines.get(key)
        if known is not None and fold(known.record.get('prev_id')) == prev:
            self.lines[key] = line
            return
        # `before` is the line the INFO goes in front of; None is the end.
        if not prev:
            before = self.next[None]
        elif prev in self.lines:
            before = self.next[prev]
        else:
            before = None
        self.lines[key] = line
        if known is None:
            self._link_before(key, before)
        elif before != key and before != self.next[key]:
            self._unlink(key)
            self._link_before(key, before)

    def final(self) -> list[Line]:
        """The live lines in order, the DELETED ones gone."""
        out: list[Line] = []
        key = self.next[None]
        while key is not None:
            if not self.lines[key].deleted:
                out.append(self.lines[key])
            key = self.next[key]
        return out


@dataclass
class Topic:
    record: Record
    file: str
    order: InfoOrder = field(default_factory=InfoOrder)


@dataclass
class State:
    """The store after a content list: live flat records and topics by
    folded key, each with the file that last wrote it, and what the engine
    refuses or drops on the way."""
    flat: dict[tuple[str, str], tuple[Record, str]] = field(default_factory=dict)
    topics: dict[str, Topic] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)

    def order(self, topic: str) -> list[Line]:
        found = self.topics.get(fold(topic))
        return found.order.final() if found is not None else []


def load(files: list[File]) -> State:
    """Merge the content files in order (see the module docstring)."""
    state = State()
    seen: list[str] = []
    current: Topic | None = None
    # The DELETED DIAL the current topic has outlived, if any record since
    # then has left it standing: an INFO now attaches to the wrong topic.
    erased: tuple[str, str] | None = None
    for content in files:
        if fold(content.name) in seen:
            state.problems.append(f'{content.name} is listed twice; OpenMW aborts start-up')
            continue
        missing = [m for m in content.masters if fold(m) not in seen]
        if missing:
            state.problems.append(f'{content.name} is refused: its master '
                                  f'{", ".join(missing)} is missing or loads later')
            continue
        seen.append(fold(content.name))
        for rec in content.records:
            kind = rec.get('type')
            if kind in ('Header', 'TES3'):
                continue
            if kind == 'DialogueInfo':
                if current is None:
                    state.problems.append(f'{content.name}: INFO {rec.get("id")} has no '
                                          'dialogue before it and is dropped')
                    continue
                if erased is not None:
                    state.problems.append(
                        f'{content.name}: INFO {rec.get("id")} follows the DELETED DIAL '
                        f'{erased[1]!r} of {erased[0]} and attaches to '
                        f'{current.record.get("id")!r}')
                current.order.insert(rec, content.name)
                continue
            if kind == 'Dialogue':
                key = fold(rec.get('id'))
                if deleted(rec):
                    state.topics.pop(key, None)
                    erased = (content.name, str(rec.get('id')))
                    continue
                found = state.topics.get(key)
                if found is None:
                    found = state.topics[key] = Topic(rec, content.name)
                else:
                    found.record = dict(found.record, **{k: v for k, v in rec.items()
                                                         if k != 'id'})
                    found.file = content.name
                current, erased = found, None
                continue
            flat = flat_key(rec)
            if deleted(rec):
                if flat is not None:
                    state.flat.pop(flat, None)
                continue
            if flat is not None:
                state.flat[flat] = (rec, content.name)
            current, erased = None, None
    return state
