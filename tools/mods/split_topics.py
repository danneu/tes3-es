"""A mod layer's destinations for the topics its parent renames per master.

Plan/261126-1044/D3. The parent may give one English topic a Spanish id
per master (DEC-0176): core's "business" is "negocio" from Morrowind and
"asuntos" from Tribunal. A mod line the parent already holds under one of
those ids keeps it (tools/mods/renames.py#Maps.info). Every other use of
such a topic needs a destination the layer records, never the first
registry row: a line the parent lacks under the topic, and an AddTopic of
the topic in a Script or a line's result. A row of the `split-topics`
part (tools/layout.py) is:

    topic    the English topic id;
    record   `*`, the destination of every use of the topic in the layer,
             or a source record's pin key (tools/mods/source.py#record_key),
             a line or a script, whose uses take this row instead;
    spanish  the destination, one of the parent's Spanish ids of the topic;
    note     the English evidence: whose lines they are, and which half's
             speakers they match.

The generator asks for the destination at each use and refuses a use no
row covers (`UNRECORDED`). `problems` holds the table to the source: each
row names a topic the parent splits and one of its ids, no key twice, no
record row that repeats its topic's `*` row, and no row that no use needs.
`answer_problems` holds the split itself to DEC-0176 once the layer's
records load: no NPC answers two of a topic's Spanish ids.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from tools.checks.check_esm_reverts import script_ids
from tools.layout import Tree
from tools.mods import merge
from tools.mods.source import record_key
from tools.tree import keeps

if TYPE_CHECKING:
    from tools.mods.renames import Maps

Record = dict[str, Any]

COLUMNS: tuple[str, ...] = ('topic', 'record', 'spanish', 'note')
# The record column of a topic's row for every use the layer makes of it.
ALL = '*'
# The refusal of a use no row covers (tools/mods/generate.py#Refusal).
UNRECORDED = 'split topic with no recorded destination'
NOT_A_HALF = "recorded destination not one of the topic's Spanish ids"
fold = merge.fold


class SplitTopicError(ValueError):
    """A split-topics file that cannot be read; `Maps.split_topics` raises
    it as a MapError, which every reader of the maps handles."""


@dataclass(frozen=True)
class Row:
    topic: str       # the English topic, as the file spells it
    record: str      # `*` or a pin key, as the file spells it
    spanish: str
    note: str
    where: str       # file:line


@dataclass(frozen=True)
class Use:
    """One place the source needs a destination: a line under the English
    `topic`, or an AddTopic of it, in the source record of pin key `record`."""
    topic: str
    record: str
    kind: str        # `line` or `AddTopic`


class Table:
    """One layer's rows, by (folded topic, folded record); a key the file
    gives twice keeps its first row and is listed in `twice`."""

    def __init__(self, rows: list[Row]) -> None:
        self.rows = rows
        self.by_key: dict[tuple[str, str], Row] = {}
        self.twice: list[str] = []
        for row in rows:
            key = (fold(row.topic), fold(row.record))
            first = self.by_key.setdefault(key, row)
            if first is not row:
                self.twice.append(f'{row.where}: {row.topic} {row.record}: a second row '
                                  f'(the first is {first.where})')

    def row(self, topic: str, record: str) -> Row | None:
        """The row a use of `topic` in the record `record` takes: the
        record's own, else the topic's `*` row, else None."""
        return (self.by_key.get((fold(topic), fold(record)))
                or self.by_key.get((fold(topic), ALL)))


def read(layout: Tree, layer: str) -> Table:
    """The layer's rows; a missing file has none. Every field is required,
    the note last (tools/tree/keeps.py)."""
    path = layout.place(layer, 'split-topics')
    try:
        found = keeps.read(str(path), COLUMNS, wildcard=('record',))
    except ValueError as error:
        raise SplitTopicError(str(error)) from error
    rows = []
    for row in found.rows.values():
        topic, record, spanish = row.values
        rows.append(Row(topic, record, spanish, row.note, row.where()))
    return Table(rows)


def with_dialogue(records: list[Record]) -> Iterator[tuple[Record, Record | None]]:
    """Each record with the Dialogue an INFO follows (None before the first)."""
    dial: Record | None = None
    for rec in records:
        if rec.get('type') == 'Dialogue':
            dial = rec
        yield rec, dial


def uses(maps: Maps, records: list[Record]) -> list[Use]:
    """Every use the source `records` makes of a topic the parent renames
    per master, as the generator meets them: each line `Maps.info` cannot
    place by the parent's own lines (`Maps.needs_destination`), and each
    AddTopic of such a topic in a Script's text or a line's result."""
    out: list[Use] = []

    def calls(key: str, text: str) -> None:
        for role, value in script_ids(text):
            if role == 'topic' and len(maps.topics_of(value)) > 1:
                out.append(Use(value, key, 'AddTopic'))

    for rec, dial in with_dialogue(records):
        kind = rec.get('type')
        if kind == 'Script':
            calls(record_key(rec, ''), str(rec.get('text') or ''))
        elif kind == 'DialogueInfo' and dial is not None:
            topic = str(dial.get('id'))
            key = record_key(rec, topic)
            if maps.needs_destination(topic, str(rec.get('id')),
                                      str(dial.get('dialogue_type'))):
                out.append(Use(topic, key, 'line'))
            calls(key, str(rec.get('script_text') or ''))
    return out


def problems(maps: Maps, records: list[Record]) -> list[str]:
    """Each fault of the layer's table against the source `records`: a
    file that does not read, a key given twice, a row whose topic the
    parent does not rename per master or whose Spanish id is not one of
    the parent's for it, a record row that repeats its topic's `*` row,
    and a row no use needs."""
    from tools.mods.renames import MapError  # it imports this module
    try:
        table = maps.split_topics
    except MapError as error:
        return [str(error)]
    out = list(table.twice)
    # A row whose topic is no split gets that one message, not a stale one too.
    judged: set[int] = set()
    for row in table.rows:
        halves = maps.topics_of(row.topic)
        if len(halves) < 2:
            out.append(f'{row.where}: the parent does not rename {row.topic!r} per master, so '
                       'it needs no destination')
            judged.add(id(row))
            continue
        if fold(row.spanish) not in {fold(name) for name in halves}:
            out.append(f'{row.where}: {row.spanish!r} is not one of the parent\'s ids of '
                       f'{row.topic!r} ({", ".join(halves)})')
        default = table.by_key.get((fold(row.topic), ALL))
        if row.record != ALL and default is not None and \
                fold(default.spanish) == fold(row.spanish):
            out.append(f'{row.where}: {row.record} takes {row.spanish!r}, as the topic\'s '
                       f'`{ALL}` row ({default.where}) gives every use already')
    try:
        found = uses(maps, records)
    except MapError as error:
        return out + [str(error)]
    needed = {id(row) for use in found
              if (row := table.row(use.topic, use.record)) is not None} | judged
    out += [f'{row.where}: {row.topic} {row.record}: no use needs it: the source has no line '
            'the parent lacks under the topic and no AddTopic of it'
            + ('' if row.record == ALL else ' in that record')
            for row in table.rows if id(row) not in needed]
    return out


# --- DEC-0176 -----------------------------------------------------------------

# The filter kinds the speaker test of `answer_problems` reads besides a
# line's speaker cell (`placements`); a Local and every function filter
# count as passing, so it errs toward finding a speaker who answers both.
SPEAKER_FILTERS: frozenset[str] = frozenset({'NotId', 'NotFaction', 'NotClass', 'NotRace'})
# Where the NPCs of some ids are placed (`placements`).
Places = Callable[[set[str]], dict[str, set[str]]]


def answer_problems(maps: Maps, records: list[Record]) -> list[str]:
    """One line for each NPC who answers two Spanish ids of one English
    topic the parent renames per master (DEC-0176), on the parent's merged
    state with the layer's plugin `records` loaded after it: its NPCs and
    each line it writes, live or DELETED, replace the parent's of the same
    id. An NPC answers a topic when it passes a live line's speaker id,
    sex, race, class, faction and rank and its Not- filters of those
    (tools/checks/speaker_sex.py#passes), and its speaker cell where the
    NPC is placed (`placements`): in the English files, the parent's and
    the layer's records. A Local or any other filter never rules one out."""
    splits = split_ids(maps)
    if not splits:
        return []
    halves = {fold(name) for names in splits.values() for name in names}
    mine: dict[str, dict[str, Record]] = defaultdict(dict)
    people = npc_records(maps.parent_state)
    for rec, dial in with_dialogue(records):
        if rec.get('type') == 'Npc':
            people[fold(rec.get('id'))] = rec
        elif rec.get('type') == 'DialogueInfo' and dial is not None and \
                fold(dial.get('id')) in halves:
            mine[fold(dial.get('id'))][fold(rec.get('id'))] = rec

    def lines_of(name: str) -> dict[str, Record]:
        lines = {fold(line.record.get('id')): line.record
                 for line in maps.parent_state.order(name)}
        lines.update(mine.get(fold(name), {}))
        return lines

    def places(ids: set[str]) -> dict[str, set[str]]:
        files = [content.records for content in maps.english_files + maps.parent_files]
        return placements(files + [records], ids)

    return collisions(splits, people, lines_of, places)


def set_answer_problems(maps: Maps, state: merge.State,
                        files: list[merge.File]) -> list[str]:
    """`answer_problems` on a whole set's merged `state` (plan/261126-1044/D3,
    tools/checks/load_order.py#set_answers): layers that each pass alone
    may together let one NPC answer two Spanish ids of a split topic. The
    splits are those `maps`' ancestry renames per master; `files` are the
    content files of `state`, which place its NPCs."""
    splits = split_ids(maps)
    if not splits:
        return []
    return collisions(splits, npc_records(state), lambda name: {
        fold(line.record.get('id')): line.record for line in state.order(name)},
        lambda ids: placements([content.records for content in files], ids))


def placements(files: Iterable[list[Record]], ids: set[str]) -> dict[str, set[str]]:
    """Each of the folded NPC `ids` some cell of `files` holds a reference
    to, with those cells' names as a speaker cell test reads them (folded):
    a cell's name, or an unnamed exterior's region
    (tools/checks/speaker_sex.py#place). Every cell that ever holds the NPC
    counts, so it errs toward a speaker who answers."""
    out: dict[str, set[str]] = defaultdict(set)
    for records in files:
        for rec in records:
            if rec.get('type') != 'Cell':
                continue
            name = fold(rec.get('name') or rec.get('region'))
            for ref in rec.get('references') or ():
                nid = fold(ref.get('id'))
                if nid in ids:
                    out[nid].add(name)
    return dict(out)


def split_ids(maps: Maps) -> dict[str, list[str]]:
    """Each English topic the parent renames per master, with its Spanish ids."""
    return {english: maps.topics_of(english) for english in maps.topic_rows
            if len(maps.topics_of(english)) > 1}


def npc_records(state: merge.State) -> dict[str, Record]:
    """Each live or deleted NPC of a merged state, by folded id."""
    return {nid: rec for (kind, nid), (rec, _file) in state.flat.items() if kind == 'Npc'}


def collisions(splits: dict[str, list[str]], people: dict[str, Record],
               lines_of: Callable[[str], dict[str, Record]], places: Places) -> list[str]:
    """The DEC-0176 test of `answer_problems`: `people` by folded id, each
    Spanish id's lines (`lines_of`) by folded id, DELETED ones too, and
    where some NPCs are placed (`places`, `placements`). A line with a
    speaker cell takes an NPC placed in a cell whose name starts with it,
    case aside, as the engine reads it (references/openmw
    apps/openmw/mwdialogue/filter.cpp#Filter::testPlayer, which tests the
    player's cell, where the NPC stands to talk), or one placed nowhere.
    Only an NPC that answers another id is placed, so a set with no such
    line reads no cell."""
    from tools.checks.speaker_sex import Npc, passes  # it imports the mod tools
    npcs: dict[str, Npc] = {}
    by_faction: dict[str, list[str]] = defaultdict(list)
    for nid, rec in people.items():
        if merge.deleted(rec):
            continue
        npc = Npc('FEMALE' in str(rec.get('npc_flags') or ''), str(rec.get('race') or '').lower(),
                  str(rec.get('class') or '').lower(), str(rec.get('faction') or '').lower(),
                  int((rec.get('data') or {}).get('rank') or 0), '')
        npcs[nid] = npc
        by_faction[npc.faction].append(nid)

    def answerers(name: str) -> tuple[dict[str, str], dict[str, list[tuple[str, str]]]]:
        """NPC id -> the id of the first live line of `name` with no
        speaker cell it answers, and NPC id -> each (line id, folded
        speaker cell) of the lines with one it answers before that."""
        out: dict[str, str] = {}
        celled: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for rec in lines_of(name).values():
            if merge.deleted(rec):
                continue
            speaker = fold(rec.get('speaker_id') or '')
            faction = str(rec.get('speaker_faction') or '').lower()
            sex = str((rec.get('data') or {}).get('speaker_sex') or 'Any')
            cell = fold(rec.get('speaker_cell'))
            loose = dict(rec, speaker_cell='', filters=[
                f for f in rec.get('filters') or [] if f.get('filter_type') in SPEAKER_FILTERS])
            for nid in ([speaker] if speaker else by_faction.get(faction, []) if faction
                        else list(npcs)):
                npc = npcs.get(nid)
                if npc is None or nid in out or sex == 'Male' and npc.female or \
                        sex == 'Female' and not npc.female:
                    continue
                if passes(loose, nid, npc, {}):
                    if cell:
                        celled[nid].append((str(rec.get('id')), cell))
                    else:
                        out[nid] = str(rec.get('id'))
        return out, celled

    found = {name: answerers(name) for names in splits.values() for name in names}
    # The NPCs that answer two ids, one of them only through a speaker cell.
    reached: dict[str, int] = defaultdict(int)
    for plain, celled in found.values():
        for nid in set(plain) | set(celled):
            reached[nid] += 1
    unsure = {nid for plain, celled in found.values() for nid in celled
              if nid not in plain and reached[nid] > 1}
    placed = places(unsure) if unsure else {}

    def answered(name: str) -> dict[str, str]:
        """NPC id -> the id of the first line of `name` it answers."""
        plain, celled = found[name]
        out = dict(plain)
        for nid, lines in celled.items():
            if nid in out or reached[nid] < 2:
                continue
            cells = placed.get(nid)
            rid = next((rid for rid, cell in lines
                        if cells is None or any(c.startswith(cell) for c in cells)), None)
            if rid is not None:
                out[nid] = rid
        return out

    out: list[str] = []
    for english, names in sorted(splits.items()):
        answers = [(name, answered(name)) for name in names]
        for n, (first, theirs) in enumerate(answers):
            for second, others in answers[n + 1:]:
                out += [f'Dialogue:{first} and Dialogue:{second}: the NPC {nid} answers both '
                        f'Spanish ids of the English topic {english!r} (DEC-0176), through '
                        f'{theirs[nid]} and {others[nid]}'
                        for nid in sorted(set(theirs) & set(others))]
    return out
