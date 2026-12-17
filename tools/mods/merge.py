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

`Merge` is the same merge one file at a time, which can branch, so the
orders `load-order` replays load the files they share once.

Cells and path grids are a separate pass (`load_cells`), which only the
`load-order` check needs, over the same refusals:

- A CELL merges into the earlier one of its key: an interior's name, an
  exterior's grid (`apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load`).
  Its name and DATA, and the fields the record holds, replace the earlier
  ones. A DELETED cell is merged like any other: `Store<ESM::Cell>` keeps
  no `eraseStatic`, so the engine never erases one
  (`apps/openmw/mwworld/esmstore.cpp#ESMStore::load`), and its references
  still count.
- A reference is keyed by its RefNum: its file (the master its
  `mast_index` names, or the file itself for 0 or an index past its
  masters) and its `refr_index`
  (`components/esm3/loadcell.cpp#adjustRefNum`). A later file's reference
  replaces the earlier one, a DELETED one included, and a live one brings
  a deleted one back (`apps/openmw/mwworld/cellstore.cpp#CellStore::loadRef`).
- An exterior's moved reference (MVRF, tes3conv `moved_cell`) leaves its
  cell for the target grid, whatever file wrote it there before
  (`Store<ESM::Cell>::handleMovedCellRefs`); an interior's is skipped
  (`ESM::Cell::getNextRef` in `LoadOnlyNotMoved` mode).
- A PGRD is an interior's when its grid is 0,0 and an interior of its
  cell name is loaded, else the exterior's of its grid; a later one
  replaces it whole, and a DELETED or empty one erases it
  (`Store<ESM::Pathgrid>::load`).
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Callable

from tools.tree.fold import engine_fold

Record = dict[str, Any]


def fold(value: Any) -> str:
    """An id, a plugin name or a cell name as the engine compares it
    (tools/tree/fold.py#engine_fold); a missing one is the empty name."""
    return engine_fold(str(value or ''))


def deleted(rec: Record) -> bool:
    return 'DELETED' in str(rec.get('flags', '')) or bool(rec.get('deleted'))


def flat_key(rec: Record) -> tuple[str, str] | None:
    """The store key of a record that a later file replaces whole, or None
    for the header, dialogue, cells and path grids, which merge by
    `load_cells`. Land is keyed by its grid: a later file's replaces it
    whole (`apps/openmw/mwworld/store.cpp#Store<ESM::Land>::load`), and
    its texture indices count the same file's LandscapeTexture records,
    so a file that restates land restates those too."""
    kind = str(rec.get('type'))
    if kind in ('Header', 'TES3', 'Dialogue', 'DialogueInfo', 'Cell', 'PathGrid'):
        return None
    if kind == 'Landscape':
        grid = rec.get('grid') or ['', '']
        return (kind, f'{grid[0]},{grid[1]}')
    rid = rec.get('id')
    if kind == 'Skill':
        rid = rec.get('skill_id')
    elif kind == 'MagicEffect':
        rid = rec.get('effect_id')
    return (kind, fold(rid)) if rid is not None else None


def refusal(content: File, seen: set[str]) -> str | None:
    """Why the engine refuses a content file after the files `seen` (folded
    names): a name listed twice, or a master missing or loading later."""
    if fold(content.name) in seen:
        return f'{content.name} is listed twice; OpenMW aborts start-up'
    missing = [m for m in content.masters if fold(m) not in seen]
    if missing:
        return (f'{content.name} is refused: its master '
                f'{", ".join(missing)} is missing or loads later')
    return None


def loadable(files: list[File]) -> tuple[list[File], list[str]]:
    """The content files the engine loads, in order, and why it refuses the
    others (`refusal`)."""
    out: list[File] = []
    problems: list[str] = []
    seen: set[str] = set()
    for content in files:
        why = refusal(content, seen)
        if why is not None:
            problems.append(why)
            continue
        seen.add(fold(content.name))
        out.append(content)
    return out, problems


@dataclass(frozen=True)
class File:
    """One content file: its name, its header's masters and its records
    without the header, in file order."""
    name: str
    masters: list[str]
    records: list[Record]


def header_master_sizes(recs: Iterable[Record]) -> list[tuple[str, int]]:
    """(name, size) of each master the first header of `recs` lists: the
    size is the master's file size the plugin was saved against."""
    for rec in recs:
        if rec.get("type") in ("Header", "TES3"):
            return [(str(name), int(size)) for name, size in (rec.get("masters") or [])]
    return []


def header_masters(recs: list[Record]) -> list[str]:
    return [name for name, _size in header_master_sizes(recs)]


def plugin_file(name: str, records: list[Record]) -> File:
    """A built plugin as a content file: its header masters and records."""
    return File(name, header_masters(records),
                [r for r in records if r.get('type') not in ('Header', 'TES3')])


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
    merging = Merge()
    for content in files:
        merging.add(content)
    return merging.done()


@dataclass
class Merge:
    """A content list merged so far: the store, and the cells when `cells`
    is given, after each file `add` was handed. `copy` branches it, so the
    orders that share their first files load them once."""
    state: State = field(default_factory=State)
    cells: Cells | None = None
    # The folded names loaded, and why the others were refused.
    seen: set[str] = field(default_factory=set)
    refused: list[str] = field(default_factory=list)
    # The topic an INFO joins; it carries across files.
    current: Topic | None = None
    # The DELETED DIAL the current topic has outlived, if any record since
    # then has left it standing: an INFO now attaches to the wrong topic.
    erased: tuple[str, str] | None = None
    # The topics this merge made since it last branched, by id (the objects
    # held, so no id is reused): only these it changes in place. Any other
    # topic a branch shares, and `own` copies it before a change.
    owned: dict[int, Topic] = field(default_factory=dict)

    def own(self, topic: Topic) -> Topic:
        """The topic, or a copy of it this merge may change, put in the
        store's place when the store holds the shared one."""
        if id(topic) in self.owned:
            return topic
        mine = Topic(topic.record, topic.file, topic.order.copy())
        self.owned[id(mine)] = mine
        key = fold(topic.record.get('id'))
        if self.state.topics.get(key) is topic:
            self.state.topics[key] = mine
        return mine

    def add(self, content: File) -> None:
        """Load one more content file, unless the engine refuses it."""
        why = refusal(content, self.seen)
        if why is not None:
            self.refused.append(why)
            return
        self.seen.add(fold(content.name))
        self.load(content)
        if self.cells is not None:
            self.cells.load(content)

    def done(self) -> State:
        """The store, its problems the refusals and then the drops."""
        return State(self.state.flat, self.state.topics, self.refused + self.state.problems)

    def copy(self) -> Merge:
        """A merge to add to that leaves this one as it is; the records are
        shared, and the topics until either merge changes one (`own`)."""
        self.owned = {}
        state = State(dict(self.state.flat), dict(self.state.topics), list(self.state.problems))
        return Merge(state, self.cells.copy() if self.cells is not None else None,
                     set(self.seen), list(self.refused), self.current, self.erased, {})

    def load(self, content: File) -> None:
        state = self.state
        owned = self.owned
        current, erased = self.current, self.erased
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
                if id(current) not in owned:
                    current = self.own(current)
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
                    owned[id(found)] = found
                else:
                    found = self.own(found)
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
        self.current, self.erased = current, erased


# --- cells ---------------------------------------------------------------------

# A reference's RefNum: its content file (folded) and its index there.
RefNum = tuple[str, int]


def cell_key(rec: Record) -> str:
    """A cell's store key: `int:<name>` (folded) for an interior, `ext:x,y`
    for an exterior."""
    data = rec.get('data') or {}
    if 'IS_INTERIOR' in str(data.get('flags', '')):
        return 'int:' + fold(rec.get('name'))
    grid = data.get('grid') or [0, 0]
    return f'ext:{int(grid[0])},{int(grid[1])}'


def grid_key(rec: Record, interiors: set[str] | None = None) -> str:
    """A path grid's cell key, as `Store<ESM::Pathgrid>::load` finds it: an
    interior's by name when its grid is 0,0 and `interiors` holds that
    cell key, else the exterior's of its grid. Without `interiors` (a
    record read alone) a 0,0 grid is taken as an interior's."""
    grid = (rec.get('data') or {}).get('grid') or [0, 0]
    inner = 'int:' + fold(rec.get('cell'))
    if int(grid[0]) == 0 and int(grid[1]) == 0 and (interiors is None or inner in interiors):
        return inner
    return f'ext:{int(grid[0])},{int(grid[1])}'


def ref_num(ref: Record, file: str, masters: list[str]) -> RefNum:
    """A reference's RefNum in the file that holds it
    (`components/esm3/loadcell.cpp#adjustRefNum`)."""
    index = int(ref.get('mast_index') or 0)
    owner = masters[index - 1] if 0 < index <= len(masters) else file
    return (fold(owner), int(ref.get('refr_index') or 0))


def ref_nums(content: File) -> Callable[[Record], RefNum]:
    """`ref_num` for the references of one file, its name and masters
    folded once: a master holds hundreds of thousands of references."""
    own = fold(content.name)
    owners = [fold(m) for m in content.masters]
    count = len(owners)

    def num(ref: Record) -> RefNum:
        index = int(ref.get('mast_index') or 0)
        return (owners[index - 1] if 0 < index <= count else own,
                int(ref.get('refr_index') or 0))
    return num


@dataclass(slots=True)
class Ref:
    record: Record
    file: str
    deleted: bool


@dataclass
class Cell:
    """One cell after a content list: its fields as the last record set
    them (without references), the file that wrote them, its references by
    RefNum, the RefNums an exterior moved away (target grid) and the moved
    references it holds from other cells."""
    record: Record
    file: str
    refs: dict[RefNum, Ref] = field(default_factory=dict)
    moved: dict[RefNum, str] = field(default_factory=dict)
    leased: dict[RefNum, Ref] = field(default_factory=dict)

    def live(self) -> dict[RefNum, Ref]:
        """The references the engine places in the cell."""
        out = {num: ref for num, ref in self.refs.items()
               if num not in self.moved and not ref.deleted}
        for num, ref in self.leased.items():
            if ref.deleted:
                out.pop(num, None)
            else:
                out[num] = ref
        return out


@dataclass
class Cells:
    """The cells and path grids after a content list, by cell key, and what
    the engine refuses on the way."""
    cells: dict[str, Cell] = field(default_factory=dict)
    grids: dict[str, tuple[Record, str]] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)
    # The cell keys to model; None models every cell. A cell left out is
    # absent, but a reference it moves into a watched cell still arrives.
    watch: frozenset[str] | None = None
    # Every interior's key, watched or not, which places a path grid.
    interiors: set[str] = field(default_factory=set)

    def copy(self) -> Cells:
        """Cells to load into that leave these as they are; the records are
        shared."""
        return Cells({key: Cell(cell.record, cell.file, dict(cell.refs), dict(cell.moved),
                                dict(cell.leased)) for key, cell in self.cells.items()},
                     dict(self.grids), list(self.problems), self.watch, set(self.interiors))

    def name(self, key: str) -> str | None:
        found = self.cells.get(key)
        return str(found.record.get('name') or '') if found is not None else None

    def load(self, content: File) -> None:
        """Merge one content file the engine loads into the cells."""
        for rec in content.records:
            kind = rec.get('type')
            if kind == 'Cell':
                self.load_cell(rec, content)
            elif kind == 'PathGrid':
                key = grid_key(rec, self.interiors)
                if deleted(rec) or not rec.get('points') or not rec.get('connections'):
                    self.grids.pop(key, None)
                else:
                    self.grids[key] = (rec, content.name)

    def load_cell(self, rec: Record, content: File) -> None:
        key = cell_key(rec)
        if key.startswith('int:'):
            self.interiors.add(key)
        if self.watch is not None and key not in self.watch:
            if key.startswith('ext:'):
                self.load_moved(rec, content)
            return
        fields = {k: v for k, v in rec.items() if k != 'references'}
        cell = self.cells.get(key)
        if cell is None:
            cell = self.cells[key] = Cell(fields, content.name)
        else:
            cell.record = dict(cell.record, **fields)
            cell.file = content.name
        exterior = key.startswith('ext:')
        # ref_num, inlined: a master holds hundreds of thousands of references.
        name = content.name
        own = fold(name)
        owners = [fold(m) for m in content.masters]
        count = len(owners)
        refs = cell.refs
        for ref in rec.get('references') or []:
            index = ref.get('mast_index') or 0
            num = (owners[index - 1] if 0 < index <= count else own,
                   int(ref.get('refr_index') or 0))
            line = Ref(ref, name, bool(ref.get('deleted')))
            target = ref.get('moved_cell')
            if target is None:
                refs[num] = line
                continue
            if not exterior:
                continue
            to = f'ext:{int(target[0])},{int(target[1])}'
            before = cell.moved.get(num)
            if before is not None and before != to and before in self.cells:
                self.cells[before].leased.pop(num, None)
            cell.moved[num] = to
            self.lease(to, target, num, line)

    def lease(self, to: str, target: list[int], num: RefNum, line: Ref) -> None:
        """Hand a moved reference to the cell of its target grid."""
        if self.watch is not None and to not in self.watch:
            return
        there = self.cells.get(to)
        if there is None:
            there = self.cells[to] = Cell({'type': 'Cell', 'name': '',
                                           'data': {'flags': '', 'grid': list(target)}},
                                          line.file)
        there.leased[num] = line

    def load_moved(self, rec: Record, content: File) -> None:
        """The moved references of an exterior left out of `watch`."""
        for ref in rec.get('references') or []:
            target = ref.get('moved_cell')
            if target is not None:
                to = f'ext:{int(target[0])},{int(target[1])}'
                self.lease(to, target, ref_num(ref, content.name, content.masters),
                           Ref(ref, content.name, bool(ref.get('deleted'))))

    def shared(self) -> dict[RefNum, list[str]]:
        """Each RefNum live in more than one cell, with those cells: the
        engine's reference registry holds one object per RefNum
        (`apps/openmw/mwworld/ptrregistry.hpp#PtrRegistry`)."""
        first: dict[RefNum, str] = {}
        out: dict[RefNum, list[str]] = {}
        for key, cell in self.cells.items():
            moved, leased = cell.moved, cell.leased
            nums = [num for num, ref in cell.refs.items()
                    if not ref.deleted and num not in moved and num not in leased]
            nums += [num for num, ref in leased.items() if not ref.deleted]
            for num in nums:
                there = first.setdefault(num, key)
                if there != key:
                    out.setdefault(num, [there]).append(key)
        return out


def holding(files: list[File], nums: set[RefNum]) -> set[str]:
    """The keys of every cell a record of `files` gives one of `nums`, and
    the targets it moves them to: all the cells that can place them."""
    return holders(files, [nums])[0]


def holders(files: list[File], groups: list[set[RefNum]]) -> list[set[str]]:
    """Find each group's cells in one scan. A reference number belongs to
    its file or one of its masters. Compare only the groups that name
    that owner, and count a moved reference at both ends."""
    out: list[set[str]] = [set() for _nums in groups]
    by_owner: dict[str, list[tuple[set[int], set[str]]]] = {}
    for nums, found in zip(groups, out):
        indexes: dict[str, set[int]] = defaultdict(set)
        for owner, num in nums:
            indexes[owner].add(num)
        for owner, wanted in indexes.items():
            by_owner.setdefault(owner, []).append((wanted, found))
    for content in files:
        own = by_owner.get(fold(content.name), [])
        masters = [by_owner.get(fold(m), []) for m in content.masters]
        if not own and not any(masters):
            continue
        count = len(masters)
        for rec in content.records:
            if rec.get('type') != 'Cell':
                continue
            key = None
            for ref in rec.get('references') or ():
                index = ref.get('mast_index') or 0
                matches = masters[index - 1] if 0 < index <= count else own
                num = int(ref.get('refr_index') or 0)
                for wanted, found in matches:
                    if num not in wanted:
                        continue
                    if key is None:
                        key = cell_key(rec)
                    found.add(key)
                    target = ref.get('moved_cell')
                    if target is not None:
                        found.add(f'ext:{int(target[0])},{int(target[1])}')
    return out


def load_cells(files: list[File], watch: frozenset[str] | None = None) -> Cells:
    """Merge the content files' cells and path grids in order (see the
    module docstring), only the cells of `watch` when given."""
    loaded, problems = loadable(files)
    out = Cells(problems=problems, watch=watch)
    for content in loaded:
        out.load(content)
    return out
