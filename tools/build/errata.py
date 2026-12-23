"""The errata plugins, generated from the errata log.

DEC-0431: core stays a translation, and every fix of a vanilla
mistake is a row of the layer's `errata` log (tools/layout.py). This
module reads the log, proves each row on its record in the layer's Spanish
plugins (`plan`), then writes a separate plugin per layer
(tools/layout.py#Tree.errata_plugin, DEC-0534, `erratas`): core's, which
loads right after core's plugins, and one for each mod layer whose overlay
defines a record core's carries, right after that overlay. No copied
record is kept in git: the plugins are rebuilt on every build.

How the engine merges it (references/openmw f4bec414):

- An INFO of a later plugin replaces the whole record
  (components/esm3/infoorder.hpp#InfoOrder::insertInfo), so the generated
  record is the full record of the last core plugin that defines it, with
  only the logged fields changed. Its prev_id stays core's, so the engine
  leaves the line where core put it; next_id is ignored by ordering.
  The English master's prev_id would not do: core re-chains the lines
  it split, so the engine would move the line.
- An INFO is read under the DIAL record before it
  (apps/openmw/mwworld/esmstore.cpp#ESMStore::load), so each topic's DIAL
  comes first. Reloading a known DIAL keeps its infos, but replaces its
  type and deleted state, so the copy is the DIAL's last definition.
- A line split by player sex (DEC-0388) is two records, the male line
  and its twin `<id>F` right after it. A row names the male line and covers
  both; the twin follows its male line in the file.
- The engine reads a filter's slot from its SCVR rule's first byte and tests
  every filter of a line, whatever their order
  (components/esm3/dialoguecondition.cpp#DialogueCondition::load,
  apps/openmw/mwdialogue/filter.cpp#Filter::testSelectStructs). So a row
  whose was is null may add a filter at the end of the list (`EMPTY`).
- A journal entry's quest flag is the INFO's QSTN, QSTF or QSTR
  subrecord, which tes3conv writes as `quest_state` and leaves out when
  the entry has none (components/esm3/loadinfo.cpp#DialInfo::load). So a
  row whose was is null on `quest_state` adds the flag and one whose now
  is null removes it (`KEYS`).
- An Npc, Creature or Spell of a later plugin replaces the whole record
  too, so the generated record is core's whole record with the logged
  fields changed; only the fields of tools/build/objects.py may change
  (DEC-0475(1)), a flag bit row sets or clears one bit, and an append row
  adds one whole spell effect after core's last. Object records come
  before the topics; their order is free.
- A CELL of a later plugin merges into the earlier one: its name and
  DATA replace the earlier ones, and each reference replaces the one of
  its RefNum, the file that owns it and its index there
  (apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load,
  components/esm3/loadcell.cpp#adjustRefNum). So a Cell row (DEC-0626)
  carries the cell's name and DATA as its last definition holds them
  (`cell_head`) and the one reference whole, with only the logged field
  changed. The reference is judged as a record of its own, keyed by its
  cell and RefNum (`ref_key`); its `mast_index` is written for the
  errata's own masters (`placed`). Cells come after the objects.
- A string in a script ends only at `"`
  (components/compiler/scanner.cpp#Scanner::scanName), so a `"` string the
  master closes with `'` swallows the code after it. A `script_text` row
  may fix only such delimiters (`delimiter_fix`); core holds the script in
  Spanish, so the build replays the fix on core's script (`replay_fix`).

Each record an errata carries starts from its last definition on the
errata's chain (`errata`), so it keeps a mod's other changes and its
prev_id. A record's rows are judged there together with its twin's, never
one by one (`judge`): the record takes its whole fix, or yields whole,
listed, where a mod changed any part of it its own way. Filters are
matched by what they test, never by list position. Each topic's DIAL is
its own last definition. Core's errata judges every row on core's chain
alone; a mod layer's on its English chain: core, then each mod ancestor's
records and its own, each on its English mod (`on_english`,
plan/261126-1044/D10), re-carrying each record of core's errata its own
records define (`mod_errata`), so the place of
core's errata never matters to the mod's records. Each header masters
only its layer's chain (`errata_header`), a mod ancestor's English mod
and overlay included, so no install is refused for a mod the player does
not use (plan/261111-1730/I3). The same judgment on
the whole set (`errata` with every mod layer) is what the erratas must
leave in game, which the `load-order` check replays
(tools/checks/load_order.py#errata_replays).

The build plans the whole log on core first and fails on any problem; it
then reads each mod layer's shipped overlay, which its build wrote, on
the pinned English mod, so it runs after the mod builds and fails when
one is missing. The `errata-base` check (tools/checks/errata_base.py)
proves what it wrote against those plugins. The build checks no tie and
reads no English master's dump. The `errata` check
(tools/checks/errata.py) proves the whole log on core: it passes the dumps, so the plan also checks each
added filter's tie (`Ties`, DEC-0472), and compares the rows with the
English masters.

The log's `pfp` column records how each row relates to Patch for
Purists (TOOL-0556): the build also judges the log on core and PfP alone
(`against_pfp`) and reports each row whose column says otherwise; the
`pfp` command lists them, and with --write rewrites the column.

Usage: python3 -m tools.build.errata build [--layer <id>]
       python3 -m tools.build.errata pfp [--write] [--layer <id>]
"""
from __future__ import annotations

import argparse
import copy
import itertools
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Iterator

from tools.build import objects
from tools.build.objects import MISSING, Missing, get_at, set_at  # noqa: F401 (re-exported)
from tools.layout import Layer, Tree, tree
from tools.tree import align
from tools.tree import english as english_dumps
from tools.tree.fold import engine_fold
from tools.tree.split import safe_name, strip_private

Record = dict[str, Any]
Step = str | int

COLUMNS: tuple[str, ...] = ('type', 'id', 'topic', 'field', 'was', 'now', 'wrong', 'evidence',
                           'lead', 'pfp')
# Where a row came from: '' for a slip the project found itself, `pfp` for
# a lead of Patch for Purists (tools/pfp/leads.py).
LEADS: frozenset[str] = frozenset({'', 'pfp'})
# How a row relates to Patch for Purists' own fix (TOOL-0556): the row's
# fate when the log is judged on core and PfP alone (`against_pfp`). ''
# is a row not judged yet, which the build reports as stale.
SAME, DIFFERS, OURS = 'same', 'differs', 'ours'
PFP_VALUES: frozenset[str] = frozenset({'', SAME, DIFFERS, OURS})
# The plugin of the mod layer the `pfp` column compares with, in lower case.
PFP_PLUGIN = 'patch for purists.esm'
DIALOGUE = 'DialogueInfo'
# The record types the generator can copy; another type needs its own
# placement rules first. The object types take only the fields
# tools/build/objects.py#LEAVES and #BITS list.
# A Cell row changes one reference of an interior (DEC-0626, `ref_field`).
CELL = 'Cell'
TYPES: frozenset[str] = frozenset({DIALOGUE, CELL}) | objects.TYPES
# The fields of a reference a Cell row may set: the key that opens it.
REF_FIELDS: frozenset[str] = frozenset({'key'})
# Fields no row may change: the record's identity and place, its flags and
# its text (DEC-0431(6): a wrong English line is a translation matter).
# `script_text` holds strings too, so a row on it may fix only delimiters
# (`delimiter_fix`).
FORBIDDEN: frozenset[str] = frozenset({'type', 'id', 'prev_id', 'next_id', 'flags', 'text'})
FIELD = re.compile(r'[A-Za-z_]\w*(?:\[\d+\]|\.[A-Za-z_]\w*)*')
STEP = re.compile(r'([A-Za-z_]\w*)|\[(\d+)\]')
AUTHOR = 'danneu'
# The project's Nexus Mods page, as core's plugin headers give it.
PAGE = 'https://www.nexusmods.com/morrowind/mods/60800'


def description(layer: str | None) -> str:
    """A layer's errata's header description (plan/261111-1730/D6): what
    it is and where it loads, under its name for players
    (plan/261111-1730/D8)."""
    layout = tree()
    item = layout.layer(layer)
    where = '' if item.mod is None else f' en los registros de {Path(item.mod).stem}'
    return (f'Correcciones extra de {layout.layer().release}: corrige errores del juego '
            f'original{where}. Va justo después de {layout.content(item.id)[-1]}. {PAGE}')


class ErrataError(ValueError):
    """A log the generator cannot read."""


@dataclass(frozen=True)
class Row:
    line: int
    type: str
    id: str
    topic: str
    field: str
    path: tuple[Step, ...]
    was: Any
    now: Any
    wrong: str
    evidence: str
    lead: str = ''
    pfp: str = ''

    def where(self) -> str:
        return f'line {self.line} {self.type} {self.id} {self.field}'


def parse_field(text: str) -> tuple[Step, ...]:
    """`filters[0].value.data` -> ('filters', 0, 'value', 'data')."""
    if not FIELD.fullmatch(text):
        raise ErrataError(f'{text!r} is not a field path such as filters[0].value.data')
    return tuple(int(m.group(2)) if m.group(2) is not None else m.group(1)
                 for m in STEP.finditer(text))


def field_text(path: tuple[Step, ...]) -> str:
    out = ''
    for step in path:
        out += f'[{step}]' if isinstance(step, int) else ('.' if out else '') + step
    return out


# The slots a line's filters may use (SCVR index '0' to '5').
SLOTS = 6
# The top-level fields a row may add (was null) or remove (now null), with
# the values each may hold: tes3conv leaves the key out when the record has
# no such subrecord, and writes no null. Only the quest flag: the speaker
# fields are written as "" when unset, so a leaf row changes them.
KEYS: dict[str, frozenset[str]] = {'quest_state': frozenset({'Name', 'Finished', 'Restart'})}
FILTER_KEYS: frozenset[str] = frozenset({'index', 'filter_type', 'function', 'comparison', 'id',
                                         'value'})


def key_field(row: 'Row') -> str:
    """The `KEYS` field the row names as a whole, or ""."""
    return str(row.path[0]) if len(row.path) == 1 and row.path[0] in KEYS else ''


def adds_key(row: 'Row') -> bool:
    """Whether the row adds a `KEYS` field the record lacks: was is null."""
    return row.was is None and bool(key_field(row))


def removes_key(row: 'Row') -> bool:
    """Whether the row removes a `KEYS` field: now is null."""
    return row.now is None and bool(key_field(row))


def key_problem(row: 'Row') -> str:
    """Why a row on a `KEYS` field holds a value the field cannot take, or ""."""
    allowed = KEYS[key_field(row)]
    for name, value in (('was', row.was), ('now', row.now)):
        if value is not None and value not in allowed:
            return (f'{name} {json.dumps(value)} is not null or one of '
                    f'{", ".join(sorted(allowed))}')
    return ''


def is_empty_slot(row: 'Row') -> bool:
    """Whether the row fills an empty filter slot (EMPTY): was is null on
    any field of a line but a `KEYS` one, where a null was adds the field.
    An object row with a null was appends an item (objects.py#ITEMS)."""
    return row.type == DIALOGUE and row.was is None and not adds_key(row)


def filter_key(item: Any) -> tuple[str, str, str]:
    """What a filter tests: its type, function and variable."""
    if not isinstance(item, dict):
        return ('', '', '')
    return (str(item.get('filter_type') or ''), str(item.get('function') or ''),
            engine_fold(str(item.get('id') or '')))


def empty_slot_problem(row: 'Row', records: list[Record]) -> str:
    """Why `row` may not fill an empty filter slot of `records` (the line
    and its twin as core holds them), or "".

    EMPTY: the field is `filters[N]` where N is the number of filters the
    line has, so the filter is added at the end; now is a whole filter whose
    index is a slot (0 to SLOTS - 1) no filter of the line or its twin uses.
    That the game's data ties the new filter to the corrected line is
    checked once every row applies (`tie_problem`).

    N counts core's filters, so a later split or unsplit of a bounded line
    makes the check fail until the row is renumbered.

    Rejected: renumbering PcSex to put the bound before it (an unlogged
    change to a field); letting a row name any list position or slot (it can
    collide with PcSex on a split line); allowing any new filter (a row could
    then add a design condition instead of fixing a slip, DEC-0433, so the
    filter must be tied to the line, DEC-0472)."""
    if len(row.path) != 2 or row.path[0] != 'filters' or not isinstance(row.path[1], int):
        return ('a null was fills an empty filter slot, named filters[N], or adds '
                + ', '.join(sorted(KEYS)))
    now = row.now
    if not isinstance(now, dict) or set(now) != FILTER_KEYS:
        return f'now must be a whole filter ({", ".join(sorted(FILTER_KEYS))})'
    slot = now.get('index')
    if not isinstance(slot, int) or isinstance(slot, bool) or not 0 <= slot < SLOTS:
        return f'the new filter\'s index {slot!r} is not a slot from 0 to {SLOTS - 1}'
    for rec in records:
        filters = rec.get('filters') or []
        if row.path[1] != len(filters):
            return (f'{rec.get("id")} has {len(filters)} filters; an empty-slot row adds '
                    f'filters[{len(filters)}]')
        if any(f.get('index') == slot for f in filters):
            return f'{rec.get("id")} already uses slot {slot}'
    return ''


# --- ties: what lets a row add a filter (DEC-0472) ---------------------------------

# A result script setting or testing a journal: `Journal X 10`,
# `SetJournalIndex "X" 10`, `GetJournalIndex X >= 10`.
JOURNAL_USE = re.compile(r'\b(?:Journal|SetJournalIndex|GetJournalIndex)\s*,?\s*'
                         r'(?:"([^"]+)"|([^\s,"]+))', re.IGNORECASE)


def names(text: str, name: str) -> bool:
    """Whether `text` holds `name` as a whole word, ignoring case."""
    return bool(name) and re.search(rf'(?<!\w){re.escape(name)}(?!\w)', text,
                                    re.IGNORECASE) is not None


def journals(rec: Record) -> set[str]:
    """The journal ids a line tests in a filter or uses in its script, lower case."""
    out = {engine_fold(str(f.get('id') or '')) for f in rec.get('filters') or []
           if isinstance(f, dict) and f.get('filter_type') == 'Journal'}
    out |= {engine_fold(m.group(1) or m.group(2))
            for m in JOURNAL_USE.finditer(str(rec.get('script_text') or ''))}
    return out - {''}


@dataclass
class Ties:
    """The game data that may tie a new filter to its line (DEC-0472).

    Built lazily, so a log whose added filters are all caps reads nothing
    more: core's dialogue across the layer's plugins (the topic and quest
    rules) is read on the first row a cap does not tie, the English masters
    (the name rule) on the first row nothing in core ties. Core holds the
    text in Spanish, so the name rule reads the English line and the Npc
    names from the masters."""
    dirs: list[Path]
    dumps: list[Path]
    _topics: dict[str, dict[str, Record]] | None = None
    _speakers: dict[str, set[str]] | None = None
    _english: tuple[dict[str, str], dict[str, str]] | None = None

    def topics(self) -> dict[str, dict[str, Record]]:
        """Core's live lines by topic (lower case) and id, the last plugin's
        definition of each."""
        if self._topics is None:
            self._topics = {}
            for directory in self.dirs:
                for path in dialogue_files(directory):
                    name = ''
                    for rec in json.loads(path.read_text(encoding='utf-8')):
                        if rec.get('type') == 'Dialogue':
                            name = engine_fold(str(rec.get('id') or ''))
                        elif rec.get('type') == 'DialogueInfo':
                            lines = self._topics.setdefault(name, {})
                            lines.pop(str(rec.get('id')), None)
                            if not align.deleted(rec):
                                lines[str(rec.get('id'))] = rec
        return self._topics

    def speakers(self) -> dict[str, set[str]]:
        """The journal ids each speaker's lines test or use, by speaker id
        (lower case)."""
        if self._speakers is None:
            self._speakers = {}
            for lines in self.topics().values():
                for rec in lines.values():
                    speaker = engine_fold(str(rec.get('speaker_id') or ''))
                    if speaker:
                        self._speakers.setdefault(speaker, set()).update(journals(rec))
        return self._speakers

    def masters_text(self) -> tuple[dict[str, str], dict[str, str]]:
        """(the English name of each Npc by id, the English text of each
        line by id), lower-case ids, the last master's record; empty without
        the dumps (`just align` writes them)."""
        if self._english is None:
            npcs: dict[str, str] = {}
            texts: dict[str, str] = {}
            for dump in self.dumps:
                if not dump.is_file():
                    continue
                for rec in english_dumps.load(dump):
                    if rec.get('type') == 'Npc' and rec.get('name'):
                        npcs[engine_fold(str(rec.get('id')))] = str(rec['name'])
                    elif rec.get('type') == 'DialogueInfo' and not align.deleted(rec):
                        texts[str(rec.get('id'))] = str(rec.get('text') or '')
            self._english = npcs, texts
        return self._english


def cap_tie(row: 'Row', record: Record) -> bool:
    """The line already tests what the new filter tests: a cap bounds it
    (DEC-0433)."""
    added = filter_key(row.now)
    return any(filter_key(f) == added
               for n, f in enumerate(record.get('filters') or []) if n != row.path[1])


def script_tie(variable: str, record: Record) -> bool:
    """The line's own result script names the variable."""
    return names(str(record.get('script_text') or ''), variable)


# The speaker fields a line tests its speaker with; a filter on the same
# id (NotId, NotFaction, NotClass, NotRace, NotCell) tests the same thing.
SPEAKER_FIELDS: tuple[str, ...] = ('speaker_id', 'speaker_race', 'speaker_class',
                                   'speaker_faction', 'speaker_cell')


def tests_variable(rec: Record, variable: str) -> bool:
    """Whether the line tests `variable` (lower case) in any way: a filter
    on it, whatever its type, or a speaker field naming it."""
    return (any(isinstance(f, dict) and engine_fold(str(f.get('id') or '')) == variable
                for f in rec.get('filters') or [])
            or any(engine_fold(str(rec.get(k) or '')) == variable for k in SPEAKER_FIELDS))


def tests_function(rec: Record, kind: str, function: str) -> bool:
    """Whether the line has a filter of type `kind` on `function`."""
    return any(isinstance(f, dict) and (f.get('filter_type'), f.get('function')) == (kind, function)
               for f in rec.get('filters') or [])


def topic_tie(added: Record, own: set[str], topic: str, ties: Ties) -> bool:
    """Another live line of the topic tests what the `added` filter tests:
    its variable in any way (`tests_variable`), or, for a filter with no
    variable (a Function such as PcVampire), the same type and function."""
    variable = engine_fold(str(added.get('id') or ''))
    kind, function = str(added.get('filter_type') or ''), str(added.get('function') or '')
    return any(tests_variable(rec, variable) if variable else tests_function(rec, kind, function)
               for iid, rec in ties.topics().get(engine_fold(topic), {}).items() if iid not in own)


def quest_tie(kind: str, variable: str, record: Record, ties: Ties) -> bool:
    """For a journal: a line of the same speaker sets or tests it."""
    speaker = engine_fold(str(record.get('speaker_id') or ''))
    return (kind == 'Journal' and bool(speaker)
            and engine_fold(variable) in ties.speakers().get(speaker, set()))


def name_tie(variable: str, iid: str, ties: Ties) -> bool:
    """For an Npc's id: the line's English text holds the Npc's English name."""
    npcs, texts = ties.masters_text()
    name = npcs.get(engine_fold(variable), '')
    return bool(name) and names(texts.get(iid, ''), name)


def tie_problem(row: 'Row', record: Record, topic: str, ties: Ties) -> str:
    """Why the filter `row` added to the corrected `record` (a line of
    `topic`) is not tied to the line by the game's data, or "".

    DEC-0472: a row may add a filter only when the data ties it to the line,
    so the row fixes a slip instead of adding a design condition (DEC-0433).
    Any one of these ties it: the line tests the same filter (a cap); its
    own result script names the filter's variable; another line of the
    topic tests the variable in any way: a filter on it of any type (Local
    or NotLocal NoLore, Dead or NotId of one NPC) or a speaker field naming
    it (a speaker_faction for NotFaction, a speaker_id for NotId or Dead);
    for a journal, a line of the same speaker sets or tests it; for an
    Npc's id, the line's English text holds the Npc's name. A filter with no
    variable (a Function such as PcVampire or Choice) is tied by a cap or by
    another line of the topic testing the same function; the script, quest
    and name rules read a variable, so they never tie it.

    Rejected: reporting the tie of a passing row (only a failure is
    news); reading the English text from core, which holds it in Spanish;
    matching the filter type too in the topic rule (it misses a sibling
    testing the same NPC, faction or local another way); a function tie
    through the speaker's other topics (a speaker's lines test PcSex,
    Choice or PcLevel everywhere, so it would tie nearly any
    function)."""
    if cap_tie(row, record):
        return ''
    kind, variable = str(row.now.get('filter_type') or ''), str(row.now.get('id') or '')
    own = {row.id, align.twin_id(row.id)}
    if topic_tie(row.now, own, topic, ties):
        return ''
    if variable and (script_tie(variable, record)
                     or quest_tie(kind, variable, record, ties)
                     or name_tie(variable, row.id, ties)):
        return ''
    added = '/'.join(str(row.now.get(k)) for k in ('filter_type', 'function', 'id')
                     if row.now.get(k))
    return (f'the new filter {added}: no tie found to the line (cap, script, topic, quest or '
            'name, DEC-0472)')


# --- script delimiter fixes --------------------------------------------------------

# The one script field a row may change, and only its string delimiters
# (`delimiter_fix`): core holds it in Spanish, so the fix is replayed there.
SCRIPT_FIELD: tuple[Step, ...] = ('script_text',)


def literals(line: str) -> list[tuple[int, int]]:
    """Each string literal of one script line as the engine scans it, as
    (opening quote, closing quote) indexes: a string opens at a `"` outside
    a comment and ends only at the next `"`
    (references/openmw f4bec414,
    components/compiler/scanner.cpp#Scanner::scanName). An unclosed string
    ends at the line's end, len(line)."""
    out: list[tuple[int, int]] = []
    start = -1
    for pos, char in enumerate(line):
        if start < 0:
            if char == ';':
                break
            if char == '"':
                start = pos
        elif char == '"':
            out.append((start, pos))
            start = -1
    if start >= 0:
        out.append((start, len(line)))
    return out


def skeleton(line: str) -> str:
    """The line's code: each string emptied, the comment dropped."""
    out, last = '', 0
    spans = literals(line)
    for start, end in spans:
        out += line[last:start + 1] + '"'
        last = end + 1
    rest = line[last:] if not spans or spans[-1][1] < len(line) else ''
    return out + rest.split(';', 1)[0]


@dataclass(frozen=True)
class Fix:
    """One `'` that closes a `"` string in the master's script."""
    line: int  # the script line
    literal: int  # the engine's literal of that line that swallows the `'`
    swallowed: str  # that literal from the `'` to its end: the code it ate


def delimiter_fix(was: Any, now: Any) -> tuple[list[Fix], str]:
    """The fixes that turn `was` into `now`, or why `now` is not a
    delimiter fix of `was`.

    A delimiter fix changes only `'` into `"`, each at a place where `was`
    has the `'` inside one engine literal and `now` closes the string
    opened by that literal's `"` with it. Every other character is kept,
    so each string of `now` holds exactly the words `was` meant it to hold:
    the fix changes no text (DEC-0431(6)).

    Rejected: a free-form script row, which could change text or code;
    matching the Spanish by its words, which differ from the English."""
    if not isinstance(was, str) or not isinstance(now, str):
        return [], 'a script_text row holds strings'
    old_lines, new_lines = was.split('\n'), now.split('\n')
    if len(was) != len(now) or [len(x) for x in old_lines] != [len(x) for x in new_lines]:
        return [], 'now must differ from was only in string delimiters (\' to ")'
    fixes: list[Fix] = []
    for number, (old, new) in enumerate(zip(old_lines, new_lines)):
        changed = [p for p, (a, b) in enumerate(zip(old, new)) if a != b]
        if any(old[p] != "'" or new[p] != '"' for p in changed):
            return [], 'now must differ from was only in string delimiters (\' to ")'
        if not changed:
            continue
        old_spans, new_spans = literals(old), literals(new)
        for pos in changed:
            inside = [n for n, (s, e) in enumerate(old_spans) if s < pos < e]
            closes = [(s, e) for s, e in new_spans if e == pos]
            if not inside or not closes or closes[0][0] != old_spans[inside[0]][0]:
                return [], (f'script line {number + 1}: the \' at {pos + 1} does not close the '
                            'string its " opens')
            start, end = old_spans[inside[0]]
            if any(pos < p <= end for p in changed):
                return [], f'script line {number + 1}: two fixes in one engine string'
            fixes.append(Fix(number, inside[0], old[pos:end + 1]))
        if any(e == len(new) for _s, e in new_spans):
            return [], f'script line {number + 1}: now leaves a string unclosed'
    return fixes, ''


def replay_fix(fixes: list[Fix], now: str, core: Any) -> tuple[str, str]:
    """Core's script with the fixes applied, or why core lacks the master's
    error: each fixed line of core must have, in the same engine literal,
    the same swallowed code ending it, and the repaired line must have the
    code of `now`'s line with only its strings' words different."""
    if not isinstance(core, str):
        return '', 'core holds no script'
    lines, wanted = core.split('\n'), now.split('\n')
    if len(lines) != len(wanted):
        return '', f'core\'s script has {len(lines)} lines, the master\'s {len(wanted)}'
    for fix in fixes:
        line = lines[fix.line]
        spans = literals(line)
        if fix.literal >= len(spans):
            return '', f'script line {fix.line + 1}: core has no string {fix.literal + 1}'
        _start, end = spans[fix.literal]
        pos = end + 1 - len(fix.swallowed)
        if line[pos:end + 1] != fix.swallowed or pos <= spans[fix.literal][0]:
            return '', (f'script line {fix.line + 1}: core\'s string {fix.literal + 1} does not '
                        f'end in the master\'s mis-closed {fix.swallowed!r}')
        lines[fix.line] = line[:pos] + '"' + line[pos + 1:]
    for number in {fix.line for fix in fixes}:
        if skeleton(lines[number]) != skeleton(wanted[number]):
            return '', (f'script line {number + 1}: core\'s repaired code '
                        f'{skeleton(lines[number])!r} is not the master\'s '
                        f'{skeleton(wanted[number])!r}')
    return '\n'.join(lines), ''


def differences(a: Any, b: Any, prefix: tuple[Step, ...] = ()) -> list[tuple[Step, ...]]:
    """The paths where `a` and `b` differ, as deep as both are containers."""
    if isinstance(a, dict) and isinstance(b, dict):
        out: list[tuple[Step, ...]] = []
        for key in list(a) + [k for k in b if k not in a]:
            out += differences(a.get(key, MISSING), b.get(key, MISSING), prefix + (key,))
        return out
    if isinstance(a, list) and isinstance(b, list):
        common = min(len(a), len(b))
        return ([p for i, (x, y) in enumerate(zip(a, b)) for p in differences(x, y, prefix + (i,))]
                + [prefix + (i,) for i in range(common, max(len(a), len(b)))])
    return [] if a == b else [prefix]


def read(path: Path) -> list[Row]:
    """The log's rows; a malformed line is an error naming it."""
    rows: list[Row] = []
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        cells = line.split('\t')
        if len(cells) != len(COLUMNS):
            raise ErrataError(f'{path} line {number}: {len(cells)} columns, '
                                   f'not {len(COLUMNS)} ({", ".join(COLUMNS)})')
        values = dict(zip(COLUMNS, cells))
        for name in ('type', 'id', 'field', 'was', 'now', 'wrong', 'evidence'):
            if not values[name].strip():
                raise ErrataError(f'{path} line {number}: empty {name}')
        parsed: dict[str, Any] = {}
        for name in ('was', 'now'):
            try:
                parsed[name] = json.loads(values[name])
            except ValueError as error:
                raise ErrataError(f'{path} line {number}: {name} {values[name]!r} '
                                       f'is not JSON ({error})') from error
        if values['lead'] not in LEADS:
            raise ErrataError(f'{path} line {number}: lead {values["lead"]!r} is not '
                                   'empty or pfp')
        if values['pfp'] not in PFP_VALUES:
            raise ErrataError(f'{path} line {number}: pfp {values["pfp"]!r} is not empty, '
                              f'{SAME}, {DIFFERS} or {OURS}')
        try:
            steps = parse_field(values['field'])
        except ErrataError as error:
            raise ErrataError(f'{path} line {number}: {error}') from error
        rows.append(Row(number, values['type'], values['id'], values['topic'], values['field'],
                        steps, parsed['was'], parsed['now'], values['wrong'],
                        values['evidence'], values['lead'], values['pfp']))
    return rows


# --- cell references (DEC-0626) ----------------------------------------------------

def ref_field(row: 'Row') -> str:
    """The reference field a Cell row names, `references[<refr_index>].<field>`
    with a field of `REF_FIELDS`, or ""."""
    if row.type != CELL or len(row.path) != 3 or row.path[0] != 'references' \
            or not isinstance(row.path[1], int) or row.path[2] not in REF_FIELDS:
        return ''
    return str(row.path[2])


def own_path(row: 'Row') -> tuple[Step, ...]:
    """The row's path inside the record the build carries: for a Cell row
    the field of its reference, else the row's own."""
    return (ref_field(row),) if ref_field(row) else row.path


def gone(rec: Record) -> bool:
    """Whether a record or a reference is a delete."""
    return align.deleted(rec) or bool(rec.get('deleted'))


def is_interior(rec: Record) -> bool:
    return 'IS_INTERIOR' in str((rec.get('data') or {}).get('flags', ''))


def cell_head(rec: Record) -> Record:
    """What an errata writes of a cell beside its references: its name and
    DATA, which a later record always replaces
    (apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load). Every other field
    is left out, so the cell keeps the earlier files' (tools/mods/merge.py)."""
    return {k: copy.deepcopy(rec[k]) for k in ('type', 'flags', 'name', 'data') if k in rec}


def bare(ref: Record) -> Record:
    """A reference without its `mast_index`, which counts the masters of
    the file that holds it: the reference's key names its owner instead
    (`ref_key`), and `placed` writes the index for the file it goes to."""
    return {k: v for k, v in ref.items() if k != 'mast_index'}


def placed(ref: Record, owner: str, masters: list[str]) -> Record:
    """`ref` as a file with the header `masters` writes it: its
    `mast_index` names `owner` (a folded file name) there."""
    names = [m.lower() for m in masters]
    if owner not in names:
        raise ErrataError(f'reference {ref.get("refr_index")} {ref.get("id")}: its file {owner} '
                          f'is no master of the errata ({", ".join(masters)})')
    return {'mast_index': names.index(owner) + 1, **ref}


# --- core ----------------------------------------------------------------------

@dataclass
class Hit:
    """One live DialogueInfo of a core plugin directory, where it sits."""
    plugin: int  # the plugin's place in the layer's load order
    directory: Path
    records: list[Record]
    pos: int
    topic: Record

    @property
    def rec(self) -> Record:
        return self.records[self.pos]

    def twin(self) -> Record | None:
        """The female twin when the line is split by player sex (DEC-0388)."""
        following = self.records[self.pos + 1] if self.pos + 1 < len(self.records) else None
        return following if align.is_split_male(self.rec, following) else None


def dialogue_files(directory: Path) -> list[Path]:
    return [path for group in sorted(directory.iterdir())
            if group.is_dir() and group.name.endswith('_Dialogue')
            for path in sorted(group.glob('*.json'))]


# An `"id": "..."` pair as tes3conv and the split files write it.
ID_PAIR = re.compile(r'"id": ("(?:[^"\\]|\\.)*")')


def find(dirs: list[Path], ids: set[str]) -> dict[str, list[Hit]]:
    """Every live core DialogueInfo whose id is one of `ids`, by id, in load
    order. A file is parsed only when its text names one of the ids: one
    scan collects the file's ids, so the cost does not grow with the log."""
    needles = {json.dumps(i, ensure_ascii=False) for i in ids}
    found: dict[str, list[Hit]] = {i: [] for i in ids}
    for plugin, directory in enumerate(dirs):
        for path in dialogue_files(directory):
            text = path.read_text(encoding='utf-8')
            if needles.isdisjoint(ID_PAIR.findall(text)):
                continue
            records: list[Record] = json.loads(text)
            topic: Record = {}
            for pos, rec in enumerate(records):
                if rec.get('type') == 'Dialogue':
                    topic = rec
                elif (rec.get('type') == 'DialogueInfo' and rec.get('id') in found
                      and not align.deleted(rec)):
                    found[rec['id']].append(Hit(plugin, directory, records, pos, topic))
    return found


def object_files(directory: Path, kind: str) -> list[Path]:
    """A core plugin's files of one record type (`NN_<type>.json`)."""
    return [path for path in sorted(directory.glob('*.json'))
            if path.stem.partition('_')[2] == kind]


def find_objects(dirs: list[Path], keys: set[tuple[str, str]]) -> dict[tuple[str, str], list[Hit]]:
    """Every live core record of `keys` (type, id; the id as core spells
    it), in load order."""
    found: dict[tuple[str, str], list[Hit]] = {k: [] for k in keys}
    for kind in sorted({k for k, _i in keys}):
        needles = {json.dumps(i, ensure_ascii=False) for k, i in keys if k == kind}
        for plugin, directory in enumerate(dirs):
            for path in object_files(directory, kind):
                text = path.read_text(encoding='utf-8')
                if needles.isdisjoint(ID_PAIR.findall(text)):
                    continue
                records: list[Record] = json.loads(text)
                for pos, rec in enumerate(records):
                    key = (str(rec.get('type')), str(rec.get('id')))
                    if key in found and not align.deleted(rec):
                        found[key].append(Hit(plugin, directory, records, pos, {}))
    return found


def cell_files(directory: Path) -> list[Path]:
    return [path for group in sorted(directory.iterdir())
            if group.is_dir() and group.name.endswith('_Cell')
            for path in sorted(group.glob('*.json'))]


def plugin_masters(directory: Path) -> list[str]:
    """The masters a core plugin's header names, in order."""
    head = json.loads((directory / '00_Header.json').read_text(encoding='utf-8'))[0]
    return [str(m[0]) for m in head.get('masters') or []]


@dataclass
class CellHit:
    """One live interior a Cell row may name: its record, and the file each
    of its references belongs to (`owners`, by position). `plugin` and
    `directory` are the core plugin the errata overrides it through: the
    one that holds it, or for a master's interior the core plugin of that
    master (`master_cells`)."""
    plugin: int
    directory: Path
    cell: Record
    owners: list[str]


def ref_owners(rec: Record, masters: list[str], own: str) -> list[str]:
    """The file each reference of a cell belongs to, by position: the
    master its `mast_index` names, or `own` for 0."""
    return [masters[i - 1] if 0 < i <= len(masters) else own
            for i in (int(ref.get('mast_index') or 0) for ref in rec.get('references') or [])]


def find_cells(dirs: list[Path], names: set[str]) -> dict[str, list[CellHit]]:
    """Every live interior named one of `names`, by name, in load order, as
    its last definition on core's chain spells it: core's interiors, and
    for a name no core plugin defines, live or deleted, the masters'
    (`master_cells`). Only the core files whose label
    (tools/tree/split.py#safe_name) could hold one are read."""
    found: dict[str, list[CellHit]] = {n: [] for n in names}
    defined: set[str] = set()
    labels = {safe_name(n).lower() for n in names}
    for plugin, directory in enumerate(dirs if names else []):
        masters: list[str] | None = None
        for path in cell_files(directory):
            if path.stem.partition('_')[2].lower() not in labels:
                continue
            for rec in json.loads(path.read_text(encoding='utf-8')):
                if rec.get('type') != CELL or rec.get('name') not in found \
                        or not is_interior(rec):
                    continue
                defined.add(str(rec['name']))
                if align.deleted(rec):
                    continue
                if masters is None:
                    masters = plugin_masters(directory)
                owners = ref_owners(rec, masters, f'{directory.name}.esp')
                found[str(rec['name'])].append(CellHit(plugin, directory, rec, owners))
    master_cells(dirs, names - defined, found)
    return found


def master_cells(dirs: list[Path], names: set[str], found: dict[str, list[CellHit]]) -> None:
    """Add to `found` each live interior of `names` in the English dumps of
    the core plugins' masters, in load order. A hit's plugin is the core
    plugin whose declared master the dump is, so the errata masters that
    plugin as for core's own interiors (`header`); its references belong
    to the files the dump's `mast_index` names. A dump `just align` has not
    written is skipped: the row then finds nothing."""
    if not names:
        return
    layout = tree()
    for plugin, directory in enumerate(dirs):
        master = layout.plugin_master(directory)
        dump = layout.english(master)
        if not dump.is_file():
            continue
        records: list[Record] = english_dumps.load(dump)
        head = records[0] if records and records[0].get('type') == 'Header' else {}
        masters = [str(m[0]) for m in head.get('masters') or []]
        for rec in records:
            if rec.get('type') != CELL or rec.get('name') not in names \
                    or not is_interior(rec) or align.deleted(rec):
                continue
            owners = ref_owners(rec, masters, f'{master}.esm')
            found[str(rec['name'])].append(CellHit(plugin, directory, rec, owners))


@dataclass(frozen=True)
class Problem:
    kind: str
    where: str
    detail: str

    def line(self) -> str:
        return f'errata: {self.kind} {self.where} -- {self.detail}'


@dataclass
class Override:
    """One generated record: core's record with the rows' fields changed."""
    hit: Hit
    source: Record  # core's record, editor notes stripped
    record: Record
    rows: list[Row] = field(default_factory=list)
    # For a reference (a Cell row's record, `bare`): its key (`ref_key`).
    # Its hit's records are its cell's references, its topic the cell's
    # head (`cell_head`).
    key: 'Key | None' = None


@dataclass
class Plan:
    overrides: list[Override] = field(default_factory=list)
    problems: list[Problem] = field(default_factory=list)
    used: set[int] = field(default_factory=set)  # the lines of the rows applied

    def records(self, masters: list[str] | None = None) -> list[Record]:
        """The plugin's records after its header: the object records, each
        cell with its references, then each topic's DIAL and its lines, in
        load order and file order. `masters` are the header's, which place
        each reference (`placed`)."""
        things = sorted((o for o in self.overrides
                         if o.key is None and o.source.get('type') != DIALOGUE),
                        key=lambda o: (o.hit.plugin, str(o.source.get('type')), o.hit.pos))
        ordered = sorted((o for o in self.overrides if o.source.get('type') == DIALOGUE),
                         key=lambda o: (o.hit.plugin, str(o.hit.topic.get('id')), o.hit.pos))
        out: list[Record] = [o.record for o in things]
        out += cell_records([(o.key, o.hit.topic, o.record, (o.hit.plugin, o.hit.pos))
                             for o in self.overrides if o.key is not None], masters)
        topics: dict[str, int] = {}
        groups: list[list[Record]] = []
        for item in ordered:
            name = engine_fold(str(item.hit.topic.get('id') or ''))
            if name not in topics:
                topics[name] = len(groups)
                groups.append([strip_private(item.hit.topic)])
            else:
                # The DIAL of the last plugin that supplies a line.
                groups[topics[name]][0] = strip_private(item.hit.topic)
            groups[topics[name]].append(item.record)
        for group in groups:
            out.extend(group)
        return out

    def sources(self) -> list[Path]:
        """The core plugin directories the records come from, in load order."""
        seen = {o.hit.plugin: o.hit.directory for o in self.overrides}
        return [seen[k] for k in sorted(seen)]


def cell_records(refs: list[tuple['Key', Record, Record, tuple[int, int]]],
                 masters: list[str] | None) -> list[Record]:
    """The Cell records of some carried references, each given as its key,
    its cell's head, the reference and its place: one record per cell, in
    the order of its first reference, its references in place order."""
    if refs and masters is None:
        raise ErrataError('a reference needs the masters of the file it goes to')
    cells: dict[str, Record] = {}
    for key, head, ref, _place in sorted(refs, key=lambda item: item[3]):
        cell = cells.setdefault(key[1], dict(strip_private(head), references=[]))
        cell['references'].append(placed(strip_private(ref), ref_owner(key), masters or []))
    return list(cells.values())


def choose(row: Row, hits: list[Hit]) -> tuple[Hit | None, str]:
    """The row's core line: the last plugin's definition, or why there is none."""
    if row.topic:
        wanted = engine_fold(row.topic)
        hits = [h for h in hits if engine_fold(str(h.topic.get('id') or '')) == wanted]
    if not hits:
        return None, 'no live line with this id' + (f' in {row.topic}' if row.topic else '') \
            + ' in core'
    last = [h for h in hits if h.plugin == hits[-1].plugin]
    if len(last) > 1:
        topics = ', '.join(sorted({str(h.topic.get('id')) for h in last}))
        return None, f'the id sits in {topics}; name the topic in the topic column'
    return last[0], ''


def same(a: Any, b: Any) -> bool:
    """Equal as JSON: 1 is not true."""
    if isinstance(a, Missing) or isinstance(b, Missing):
        return a is b
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def plan_object(row: Row, hits: list[Hit], by_record: dict[tuple[int, int, int], 'Override'],
                out: Plan) -> None:
    """Apply one Npc, Creature or Spell row to a copy of core's record
    (DEC-0475(1)), or add the problem that stops it."""
    def problem(kind: str, detail: str) -> None:
        out.problems.append(Problem(kind, row.where(), detail))
    if not objects.allowed(row.type, row.path):
        problem('field', f'a row may not change {row.field} of a {row.type} (DEC-0475(1)); it '
                         f'may change {objects.fields_text(row.type)}')
        return
    if row.topic:
        problem('field', 'an object row leaves the topic column empty')
        return
    why = objects.value_problem(row.type, row.path, row.was, row.now)
    if why:
        problem('field', why)
        return
    if same(row.was, row.now):
        problem('same', 'was and now are equal')
        return
    if not hits:
        problem('missing', f'no live {row.type} with this id in core (as core spells it)')
        return
    hit = hits[-1]
    index = (hit.plugin, id(hit.records), hit.pos)
    if objects.item_of(row.type, row.path) is not None:
        # Against core's record: one append per list, which the build can
        # judge on a base alone (`held`).
        why = objects.append_problem(row.type, hit.rec, row.path)
        if why:
            problem('core', why)
            return
    else:
        held = objects.read(row.type, hit.rec, row.path)
        if held is MISSING:
            problem('field', f'{row.id} has no {row.field}')
            return
        if not same(held, row.was):
            problem('core', f'{row.id} holds {json.dumps(held)}, not the was '
                            f'{json.dumps(row.was)} (core keeps the master, DEC-0348(3))')
            return
    bit = objects.bit_of(row.type, row.path)
    if bit is not None:
        why = objects.flag_problem(get_at(hit.rec, bit[0]), objects.BITS[row.type][bit[0]][1])
        if why:
            problem('core', f'{row.id} {objects.path_text(bit[0])}: {why}')
            return
    if index not in by_record:
        source = strip_private(hit.rec)
        by_record[index] = Override(hit, source, copy.deepcopy(source))
        out.overrides.append(by_record[index])
    override = by_record[index]
    objects.write(row.type, override.record, row.path, row.now)
    override.rows.append(row)
    out.used.add(row.line)


def plan_ref(row: Row, hits: list[CellHit], by_record: dict[tuple[int, int, int], 'Override'],
             out: Plan) -> None:
    """Apply one Cell row to a copy of core's reference (DEC-0626), or add
    the problem that stops it. The row names an interior as its last
    definition on core's chain spells it (`find_cells`) and one of its
    references by `refr_index`; the reference is the last definition of
    it there."""
    def problem(kind: str, detail: str) -> None:
        out.problems.append(Problem(kind, row.where(), detail))
    name = ref_field(row)
    if not name:
        problem('field', 'a Cell row names references[<refr_index>].<field>, with a field of '
                         f'{", ".join(sorted(REF_FIELDS))} (DEC-0626)')
        return
    if row.topic:
        problem('field', 'a Cell row leaves the topic column empty')
        return
    if not isinstance(row.now, str) or not row.now \
            or not (row.was is None or isinstance(row.was, str) and row.was):
        problem('field', 'a Cell row holds null or an id in was and an id in now')
        return
    if same(row.was, row.now):
        problem('same', 'was and now are equal')
        return
    if not hits:
        problem('missing', 'no live interior of this name in core, nor in its masters where '
                           'core defines none (as the last definition spells it)')
        return
    index = int(row.path[1])
    found = [(hit, pos, ref) for hit in hits
             for pos, ref in enumerate(hit.cell.get('references') or [])
             if ref.get('refr_index') == index]
    owners = {hit.owners[pos].lower() for hit, pos, _ref in found}
    if not found:
        problem('missing', f'{row.id} has no reference with refr_index {index} in core')
        return
    if len(owners) > 1 or sum(1 for hit, _p, _r in found if hit is found[-1][0]) > 1:
        problem('missing', f'{row.id} has more than one reference with refr_index {index}: '
                           'the row cannot tell them apart')
        return
    hit, pos, ref = found[-1]
    if gone(ref):
        problem('missing', f'core deletes reference {index} of {row.id}')
        return
    held = ref.get(name, MISSING)
    if held is MISSING and row.was is not None or held is not MISSING and not same(held, row.was):
        shown = json.dumps(held) if held is not MISSING else 'nothing'
        problem('core', f'reference {index} {ref.get("id")} holds {shown} as {name}, not the was '
                        f'{json.dumps(row.was)} (core keeps the master, DEC-0348(3))')
        return
    references = hit.cell['references']
    at = (hit.plugin, id(references), pos)
    if at not in by_record:
        source = bare(strip_private(ref))
        by_record[at] = Override(
            Hit(hit.plugin, hit.directory, references, pos, cell_head(hits[-1].cell)),
            source, copy.deepcopy(source),
            key=ref_key('int:' + str(hit.cell.get('name')), hit.owners[pos], index))
        out.overrides.append(by_record[at])
    override = by_record[at]
    override.record[name] = row.now
    override.rows.append(row)
    out.used.add(row.line)


def plan(rows: list[Row], dirs: list[Path], dumps: list[Path] | None = None) -> Plan:
    """Apply the rows to copies of core's records; every row that cannot
    apply is a problem, and the plan holds only the rows that can. `dumps`
    are the English masters' dumps, read only for a tie (`Ties`); without
    them (the build) no tie is checked."""
    out = Plan()
    ties = Ties(dirs, dumps) if dumps is not None else None
    hits = find(dirs, {row.id for row in rows if row.type == DIALOGUE})
    things = find_objects(dirs, {(row.type, row.id) for row in rows if row.type in objects.TYPES})
    cells = find_cells(dirs, {row.id for row in rows if row.type == CELL})
    by_record: dict[tuple[int, int, int], Override] = {}
    seen: dict[tuple[Any, ...], int] = {}
    for row in rows:
        def problem(kind: str, detail: str, row: Row = row) -> None:
            out.problems.append(Problem(kind, row.where(), detail))
        # The record the row resolves to, so two spellings of one record
        # (a blank topic and its topic) are one; the field as parsed.
        found = (choose(row, hits[row.id])[0] if row.type == DIALOGUE
                 else (things.get((row.type, row.id)) or [None])[-1])
        key = ((row.type, found.plugin, id(found.records), found.pos) if found is not None
               else (row.type, row.id, engine_fold(row.topic)), field_text(row.path))
        if row.type == CELL:
            key = ((row.type, row.id), field_text(row.path))
        if key in seen:
            problem('duplicate', f'line {seen[key]} logs the same field')
            continue
        seen[key] = row.line
        if row.type not in TYPES:
            problem('type', f'the generator copies only {", ".join(sorted(TYPES))}')
            continue
        if row.type in objects.TYPES:
            plan_object(row, things[(row.type, row.id)], by_record, out)
            continue
        if row.type == CELL:
            plan_ref(row, cells[row.id], by_record, out)
            continue
        if str(row.path[0]) in FORBIDDEN:
            problem('field', f'{row.path[0]} is not a field an errata row may change '
                             '(DEC-0431(6))')
            continue
        if row.was == row.now:
            problem('same', 'was and now are equal')
            continue
        if key_field(row) and key_problem(row):
            problem('field', key_problem(row))
            continue
        if row.now is None and not key_field(row):
            # tes3conv refuses a null filter or field, and dropping a filter
            # would shift the list positions other rows name.
            problem('field', 'a null now removes only ' + ', '.join(sorted(KEYS))
                    + '; no row removes a filter or another field')
            continue
        hit, why = choose(row, hits[row.id])
        if hit is None:
            problem('missing', why)
            continue
        rec = hit.rec
        if align.pc_sex(rec) == 1 and row.id.endswith(align.TWIN_SUFFIX):
            problem('twin', 'a female twin; name its male line, whose row covers it')
            continue
        targets = [(hit.pos, rec)]
        twin = hit.twin()
        if twin is not None:
            targets.append((hit.pos + 1, twin))
        broken = False
        # What each target gets: now, or for a script row core's own
        # script with the same delimiters fixed.
        values: dict[int, Any] = {pos: row.now for pos, _target in targets}
        if row.path == SCRIPT_FIELD:
            fixes, why = delimiter_fix(row.was, row.now)
            if why:
                problem('script', why)
                continue
            for pos, target in targets:
                fixed, why = replay_fix(fixes, row.now, get_at(target, row.path))
                if why:
                    problem('core', f'{target.get("id")}: {why}')
                    broken = True
                values[pos] = fixed
            if broken:
                continue
        elif is_empty_slot(row):
            # The line as the rows before this one left it.
            current = [by_record[(hit.plugin, id(hit.records), pos)].record
                       if (hit.plugin, id(hit.records), pos) in by_record else target
                       for pos, target in targets]
            why = empty_slot_problem(row, current)
            if why:
                problem('empty', why)
                continue
        for _pos, target in targets:
            if not adds_key(row) or row.path[0] not in target:
                continue
            problem('core', f'{target.get("id")} holds {row.field} '
                            f'{json.dumps(target[row.path[0]])}; a null was adds it')
            broken = True
        for _pos, target in ([] if row.was is None or row.path == SCRIPT_FIELD else targets):
            now = get_at(target, row.path)
            if now is MISSING:
                problem('field', f'{target.get("id")} has no {row.field}')
                broken = True
            elif now != row.was:
                problem('core', f'{target.get("id")} holds {json.dumps(now)}, not the was '
                                f'{json.dumps(row.was)} (core keeps the master, DEC-0348(3))')
                broken = True
        if broken:
            continue
        for pos, target in targets:
            index = (hit.plugin, id(hit.records), pos)
            if index not in by_record:
                source = strip_private(target)
                twin_hit = Hit(hit.plugin, hit.directory, hit.records, pos, hit.topic)
                by_record[index] = Override(twin_hit, source, copy.deepcopy(source))
                out.overrides.append(by_record[index])
            override = by_record[index]
            if removes_key(row):
                del override.record[row.path[0]]
            else:
                set_at(override.record, row.path, values[pos])
            override.rows.append(row)
        out.used.add(row.line)
    for override in out.overrides:
        for row in override.rows:
            # Once for a line and its twin: a refused row leaves `used`.
            if ties is None or not is_empty_slot(row) or row.line not in out.used:
                continue
            why = tie_problem(row, override.record, str(override.hit.topic.get('id') or ''), ties)
            if why:
                out.problems.append(Problem('empty', row.where(), why))
                out.used.discard(row.line)
    return out


# --- the plugin ------------------------------------------------------------------

def header(sources: list[Path], count: int, order: list[str], out: Path) -> Record:
    """The plugin's header: the English masters of the core plugins the
    records come from, then those plugins with the size of their built file
    (0 before it is built; the engine compares names only,
    components/esm3/esmreader.cpp#ESMReader::resolveParentFileIndices)."""
    english: dict[str, Any] = {}
    base: Record = {}
    rank = {f'{m}.esm'.lower(): n for n, m in enumerate(order)}
    for directory in sources:
        head = json.loads((directory / '00_Header.json').read_text(encoding='utf-8'))[0]
        base = base or head
        # A core plugin also masters the core plugins before it (`headers`).
        for name, size in head.get('masters') or []:
            if name.lower() in rank:
                english.setdefault(name, size)
    masters: list[list[Any]] = [[name, english[name]]
                                for name in sorted(english, key=lambda n: rank.get(n.lower(), 99))]
    for directory in sources:
        built = out / f'{directory.name}.esp'
        masters.append([built.name, built.stat().st_size if built.is_file() else 0])
    return {'type': 'Header', 'flags': '', 'version': base.get('version', 1.3),
            'file_type': 'Esp', 'author': AUTHOR, 'description': description(None),
            'num_objects': count, 'masters': masters}


def plugin_records(made: Plan, layer: str | None) -> list[Record]:
    """The plugin of a plan: its header, then its records."""
    layout = tree()
    head = header(made.sources(), 0, layout.masters(layer), layout.out(layer))
    body = made.records([str(m[0]) for m in head['masters']])
    head['num_objects'] = len(body)
    return [head] + body


def generate(layer: str | None,
             dumps: list[Path] | None = None) -> tuple[list[Record], Plan]:
    """The whole log's records, header first, and the plan they come from;
    with the English `dumps`, the plan also checks ties (`plan`). The
    `errata` check proves this whole plan; `erratas` judges it."""
    layout = tree()
    rows = read(layout.path(layer, 'errata'))
    made = plan(rows, layout.plugin_dirs(layer), dumps)
    return plugin_records(made, layer), made


# --- judging the log on a chain of plugins (DEC-0534) --------------------------------

# A record's identity (DEC-0045): its type, its topic in lower case for a
# DialogueInfo ('' for an object) and its id in lower case. The engine
# matches ids and topic names ignoring case.
Key = tuple[str, str, str]


def key_of(kind: str, topic: str, iid: str) -> Key:
    return (kind, engine_fold(topic) if kind == DIALOGUE else '', engine_fold(iid))


def ref_key(cell: str, owner: str, index: int) -> Key:
    """A reference's identity: `Cell`, its cell's key (`int:<name>`, lower
    case) and its RefNum, the file that owns it and its index there
    (components/esm3/loadcell.cpp#adjustRefNum)."""
    return (CELL, cell.lower(), f'{owner.lower()}#{index}')


def ref_owner(key: Key) -> str:
    """The file (lower case) that owns the reference of a `ref_key`."""
    return key[2].rpartition('#')[0]


def keyed(records: list[Record]) -> Iterator[tuple[Key, Record]]:
    """A plugin's records of the types the generator copies, in order, each
    with its key; a DialogueInfo takes the topic of the DIAL before it.
    An interior's references that belong to a master of the plugin come as
    records too (`ref_key`, each `bare`), which needs the plugin's header:
    a row is never on a reference the plugin itself adds."""
    topic = ''
    masters: list[str] = []
    for rec in records:
        kind = str(rec.get('type'))
        if kind == 'Header':
            masters = [str(m[0]) for m in rec.get('masters') or []]
        elif kind == 'Dialogue':
            topic = str(rec.get('id') or '')
        elif kind == CELL:
            if not masters or not is_interior(rec):
                continue
            cell = 'int:' + str(rec.get('name') or '')
            for ref in rec.get('references') or []:
                index = int(ref.get('mast_index') or 0)
                if 0 < index <= len(masters):
                    key = ref_key(cell, masters[index - 1], int(ref.get('refr_index') or 0))
                    yield key, bare(ref)
        elif kind in TYPES:
            yield key_of(kind, topic, str(rec.get('id'))), rec


# Each mod layer below a layer, in load order, with the records of its
# generated plugin.
ModPlugins = list[tuple[str, list[Record]]]


def mod_plugins(layer: str | None, seen_from: str | None = None,
                kinds: frozenset[str] | None = None) -> ModPlugins:
    """The generated plugin of each mod layer of `layer`'s errata set, in
    load order (tools/layout.py#Tree.errata_set), as its build last wrote
    it: a layer outside the bundle's set is no input of core's errata
    (plan/261126-1044/D13), and a set's head reads its set's
    (plan/261126-1044/FU9). With `seen_from`, a mod layer, those it may
    load with (tools/layout.py#Tree.installed) instead, and a `seen_from`
    that is a draft is its placed plugin
    (tools/mods/generate.py#Generated.placed): the built one lacks every
    line still to translate. With `kinds`, only the records of those types
    are read. A missing
    plugin is an error: without it, a row would start from an earlier
    plugin's record and undo the mod's (DEC-0534(1))."""
    # Here, not at the top: the `errata` check imports this module and
    # never reads a mod plugin, and the import costs a tenth of a second.
    from tools.mods.generate import built_json, placed_json
    layout = tree()
    mods = layout.installed(seen_from) if seen_from else layout.errata_set(layer)
    paths = {item.id: (placed_json if item.draft and item.id == seen_from
                       else built_json)(layout, item.id) for item in mods}
    missing = [(name, path) for name, path in paths.items() if not path.is_file()]
    if missing:
        raise ErrataError('; '.join(
            f'{path.relative_to(layout.root)} is missing: run `just build {name}` (a fresh '
            f'clone first needs `just mod-fetch {name} <download>`)' for name, path in missing))
    if kinds is not None:
        from tools.mods.source import read_kinds
        return [(name, read_kinds(path, kinds)) for name, path in paths.items()]
    return [(name, json.loads(path.read_text(encoding='utf-8'))) for name, path in paths.items()]


@dataclass(frozen=True)
class Last:
    """The last definition of a record or DIAL in the set's load order."""
    layer: str  # the layer whose plugin defines it
    record: Record
    position: int = 0


def mod_records(made: Plan, mods: ModPlugins) -> dict[Key, Last]:
    """The last definition and position of each record the log can judge.
    A mod can split a line that core keeps whole. A delete still wins."""
    if not mods:
        return {}
    wanted = {own_key(o) for o in made.overrides}
    wanted.update(twin_key(o) for o in made.overrides if o.source.get('type') == DIALOGUE)
    out: dict[Key, Last] = {}
    for name, records in mods:
        for position, (key, rec) in enumerate(keyed(records)):
            if key in wanted:
                out[key] = Last(name, rec, position)
    return out


def mod_cells(mods: ModPlugins) -> dict[str, Last]:
    """The last mod definition of each interior's head (`cell_head`), by
    its cell key in lower case."""
    out: dict[str, Last] = {}
    for name, records in mods:
        for rec in records:
            if rec.get('type') == CELL and is_interior(rec):
                out['int:' + str(rec.get('name') or '').lower()] = Last(name, cell_head(rec))
    return out


def mod_dials(mods: ModPlugins) -> dict[str, Last]:
    """The last mod definition of each DIAL, by its id in lower case."""
    out: dict[str, Last] = {}
    for name, records in mods:
        for rec in records:
            if rec.get('type') == 'Dialogue':
                out[engine_fold(str(rec.get('id')))] = Last(name, rec)
    return out


def core_dials(dirs: list[Path], layer: str, topics: set[str]) -> dict[str, Last]:
    """The last core plugin's DIAL of each topic of `topics` (lower case).
    Only the files whose label (tools/tree/split.py#safe_name) could hold
    one are read."""
    labels = {safe_name(t).lower() for t in topics}
    out: dict[str, Last] = {}
    for directory in dirs:
        for path in dialogue_files(directory):
            if path.stem.partition('_')[2].lower() not in labels:
                continue
            for rec in json.loads(path.read_text(encoding='utf-8')):
                name = engine_fold(str(rec.get('id') or ''))
                if rec.get('type') == 'Dialogue' and name in topics:
                    out[name] = Last(layer, strip_private(rec))
    return out


def slot_key(rec: Record, slot: int) -> tuple[Any, ...] | None:
    """What filter `slot` of `rec` tests: its slot, type, function and
    variable, the variable in lower case as the engine compares it."""
    filters = rec.get('filters') or []
    if slot >= len(filters):
        return None
    item = filters[slot]
    return (item.get('index'), item.get('filter_type'), item.get('function'),
            engine_fold(str(item.get('id') or '')))


APPLIED, NOOP, YIELDED, FINISHED = 'applied', 'no-op', 'yielded', 'finished'
FilterKey = tuple[str, str, str]


@dataclass(frozen=True)
class Unit:
    """One part of a record's fix, judged whole (DEC-0534(2)): the filters
    that test one of `keys` (`filter_key`), or the one other field its row
    names. A filter unit holds every filter row whose filter tests one of
    `keys` before or after the rows, so a row that moves a filter to
    another variable joins both."""
    rows: tuple[Row, ...]
    keys: frozenset[FilterKey] = frozenset()

    def name(self) -> str:
        if not self.keys:
            return self.rows[0].field
        return 'its filters on ' + ', '.join(sorted(k[2] or k[1] for k in self.keys))


def is_filter_row(row: Row) -> bool:
    """Whether the row changes or adds a filter of a line."""
    return (row.type == DIALOGUE and len(row.path) > 1 and row.path[0] == 'filters'
            and isinstance(row.path[1], int))


def units(made: Override) -> list[Unit]:
    """The units of the rows on core's record `made`."""
    before = made.source.get('filters') or []
    after = made.record.get('filters') or []
    out: list[Unit] = []
    groups: list[tuple[set[FilterKey], list[Row]]] = []
    for row in made.rows:
        if not is_filter_row(row):
            out.append(Unit((row,)))
            continue
        slot = int(row.path[1])
        keys = {filter_key(f) for f in before[slot:slot + 1] + after[slot:slot + 1]}
        joined = [g for g in groups if g[0] & keys]
        for group in joined:
            groups.remove(group)
            keys |= group[0]
        groups.append((keys, sorted([r for g in joined for r in g[1]] + [row],
                                    key=lambda r: r.line)))
    return out + [Unit(tuple(rows), frozenset(keys)) for keys, rows in groups]


def filter_tests(filters: list[Any], keys: frozenset[FilterKey]) -> list[str]:
    """What the `filters` on `keys` test: each one's variable, comparison
    and value, slot and list order ignored, as the engine ignores them
    (components/esm3/dialoguecondition.cpp#DialogueCondition::load)."""
    return sorted(json.dumps([list(filter_key(f)), f.get('comparison'), f.get('value')],
                             sort_keys=True)
                  for f in filters if isinstance(f, dict) and filter_key(f) in keys)


def partly(unit: Unit, made: Override, done: tuple[Row, ...]) -> dict[int, Record] | None:
    """The unit's filters of core's record with only the rows `done`
    applied, by their position in core's fixed record; None when a row of
    `done` edits a filter a row left out adds."""
    filters = {n: copy.deepcopy(f) for n, f in enumerate(made.source.get('filters') or [])}
    for row in done:
        slot = int(row.path[1])
        if is_empty_slot(row) or len(row.path) == 2:
            filters[slot] = copy.deepcopy(row.now)
        elif slot not in filters:
            return None
        else:
            set_at(filters[slot], row.path[2:], row.now)
    return {n: f for n, f in filters.items() if filter_key(f) in unit.keys}


@dataclass(frozen=True)
class Held:
    """How a base holds a unit in core's state or on the way to the fix:
    the unit's rows it already holds (all of them: the fixed state), and
    for a script the base's script with the fix replayed."""
    done: tuple[Row, ...]
    script: Any = None


def held(unit: Unit, made: Override, base: Record) -> Held | None:
    """How `base` holds the unit, or None for another state: a mod's own.

    A filter unit is held when the base's filters on its variables test
    what core's do with some of the unit's rows applied: none (core's
    state), all (the fixed state), or some, the rest still to apply. A
    script is in core's state when the fix replays on it, and fixed when
    its code already reads as the master's fixed one. Any other field is
    held when it holds the row's was or now. A deleted base holds nothing."""
    if gone(base):
        return None
    row = unit.rows[0]
    if unit.keys:
        theirs = filter_tests(base.get('filters') or [], unit.keys)
        for size in range(len(unit.rows) + 1):
            for done in itertools.combinations(unit.rows, size):
                filters = partly(unit, made, done)
                if filters is not None and filter_tests(list(filters.values()),
                                                        unit.keys) == theirs:
                    return Held(done)
        return None
    if row.path == SCRIPT_FIELD:
        fixes, _why = delimiter_fix(row.was, row.now)
        script = base.get('script_text')
        fixed, why = replay_fix(fixes, row.now, script)
        if not why:
            return Held((), fixed)
        lines, wanted = str(script or '').split('\n'), row.now.split('\n')
        if isinstance(script, str) and len(lines) == len(wanted) and all(
                skeleton(lines[f.line]) == skeleton(wanted[f.line]) for f in fixes):
            return Held((row,))
        return None
    if row.type in objects.TYPES and objects.item_of(row.type, row.path) is not None:
        # An append: core's state only when the item is the base's next
        # one, so the fix appends it; the base's own item there is the
        # fixed state or another.
        if not objects.append_problem(row.type, base, row.path):
            return Held(())
        return Held((row,)) if same(get_at(base, row.path), row.now) else None
    value = (objects.read(row.type, base, row.path) if row.type in objects.TYPES
             else base.get(key_field(row), MISSING) if key_field(row)
             else get_at(base, own_path(row)))
    if value is not MISSING and same(value, row.was) or value is MISSING and row.was is None:
        return Held(())
    if value is not MISSING and same(value, row.now) or value is MISSING and row.now is None:
        return Held((row,))
    return None


def shown(unit: Unit, rec: Record) -> str:
    """What `rec` holds of the unit, for the report."""
    if gone(rec):
        return 'the base deletes the record'
    if unit.keys:
        tests = [f'{f.get("id") or f.get("function")} {f.get("comparison")} '
                 f'{json.dumps((f.get("value") or {}).get("data"), ensure_ascii=False)}'
                 for f in rec.get('filters') or []
                 if isinstance(f, dict) and filter_key(f) in unit.keys]
        return f'{unit.name()} test {", ".join(tests) or "nothing"}'
    row = unit.rows[0]
    if row.path == SCRIPT_FIELD:
        return f'{unit.name()} is another script'
    value = (objects.read(row.type, rec, row.path) if row.type in objects.TYPES
             else get_at(rec, own_path(row)))
    return f'{unit.name()} holds ' + (json.dumps(value, ensure_ascii=False)
                                      if value is not MISSING else 'nothing')


def extra(unit: Unit, made: Override, done: Held) -> list[int]:
    """The positions in core's fixed record of the unit's filters the base
    lacks: the build adds them in free slots."""
    have = partly(unit, made, done.done) or {}
    return [n for n, f in enumerate(made.record.get('filters') or [])
            if filter_key(f) in unit.keys and n not in have]


def fix(unit: Unit, made: Override, record: Record, done: Held, free: list[int]) -> None:
    """Give `record` the unit's fixed state. A filter is found by what it
    tests, never by its list position: each of the base's filters of the
    unit takes the fixed version of the filter it equals (core's with the
    rows `done` applied), keeping its own slot, and each filter it lacks
    takes its own slot when free, else the lowest of `free` (the caller
    checked there are enough)."""
    row = unit.rows[0]
    if not unit.keys:
        if row.type in objects.TYPES:
            objects.write(row.type, record, row.path, row.now)
        elif removes_key(row):
            del record[row.path[0]]
        elif row.path == SCRIPT_FIELD:
            record['script_text'] = done.script
        elif ref_field(row):
            record[ref_field(row)] = copy.deepcopy(row.now)
        else:
            set_at(record, row.path, row.now)
        return
    after = made.record.get('filters') or []
    have = partly(unit, made, done.done) or {}
    for item in record.get('filters') or []:
        if not isinstance(item, dict) or filter_key(item) not in unit.keys:
            continue
        n = next(n for n, f in have.items()
                 if filter_tests([f], unit.keys) == filter_tests([item], unit.keys))
        del have[n]
        item.update({k: copy.deepcopy(v) for k, v in after[n].items() if k != 'index'})
    for n in extra(unit, made, done):
        slot = after[n].get('index') if after[n].get('index') in free else free[0]
        free.remove(slot)
        record.setdefault('filters', []).append(dict(copy.deepcopy(after[n]), index=slot))


@dataclass
class Fixed:
    """One record of the errata: its base with the applied rows."""
    made: Override  # core's record and the rows on it
    base: Last
    record: Record
    applied: list[Row] = field(default_factory=list)
    # A mod layer's errata places its lines by the overlay's order, not
    # core's (`mod_errata`); None takes core's.
    rank: tuple[int, int] | None = None

    def topic(self) -> str:
        return str(self.made.hit.topic.get('id') or '')

    def key(self) -> Key:
        """The record's identity; a twin only a mod splits shares its male
        line's `made`, so the record names it."""
        if self.made.key is not None:
            return self.made.key
        return key_of(str(self.record.get('type')), self.topic(), str(self.record.get('id')))

    def place(self) -> tuple[int, int]:
        return self.rank if self.rank is not None else (self.made.hit.plugin, self.made.hit.pos)


@dataclass
class Errata:
    fixed: list[Fixed]  # every record a row is on, applied or not
    dials: dict[str, Last]  # the DIAL of each topic the errata carries a line of
    applied: set[int]  # the lines of the rows applied on some record
    noop: set[int]  # the lines of the rows every record already holds
    yielded: set[int]  # the lines of the rows yielded to a mod's version
    listed: list[Problem]  # each yielded record, for the report
    problems: list[Problem]
    rows: list[Row] = field(default_factory=list)  # the whole log
    # Each record whose base held part of a fix and took the rest, for the
    # report: a mod may have left the rest out on purpose.
    finished: list[Problem] = field(default_factory=list)
    # Each row's `pfp` value by line, the log judged on core and PfP alone
    # (`against_pfp`); a row that judgment cannot judge is missing. None
    # when no PfP layer is below the log's layer.
    pfp: dict[int, str] | None = None
    # The keep rows a record yielded by (`judge`).
    kept: set[tuple[str, str, str]] = field(default_factory=set)
    # A mod layer's errata carries every record it judges, a yielded or
    # no-op one unchanged (`mod_errata`); any other only those it fixes.
    whole: bool = False
    # The head of each cell the errata carries a reference of (`cell_head`).
    cells: dict[str, Last] = field(default_factory=dict)

    def carried(self) -> list[Fixed]:
        """The records the errata carries: those with an applied row, or
        every judged one for a mod layer's (`whole`)."""
        return [f for f in self.fixed if f.applied or self.whole]

    def records(self, masters: list[str] | None = None) -> list[Record]:
        """The plugin's records after its header: the object records, each
        cell with its references, then each topic's DIAL and its lines, in
        core's load order and file order, or a mod layer's lines in the
        overlay's (`Fixed.rank`). `masters` are the header's, which place
        each reference (`placed`)."""
        carried = self.carried()
        things = sorted((f for f in carried
                         if f.made.key is None and f.made.source.get('type') != DIALOGUE),
                        key=lambda f: (f.made.hit.plugin, str(f.made.source.get('type')),
                                       f.made.hit.pos))
        lines = sorted((f for f in carried if f.made.source.get('type') == DIALOGUE),
                       key=lambda f: (engine_fold(f.topic()), f.place()))
        out: list[Record] = [strip_private(f.record) for f in things]
        out += cell_records([(f.made.key, self.cells[f.made.key[1]].record, f.record,
                              (f.made.hit.plugin, f.made.hit.pos))
                             for f in carried if f.made.key is not None], masters)
        current = None
        for item in lines:
            if engine_fold(item.topic()) != current:
                current = engine_fold(item.topic())
                out.append(strip_private(self.dials[current].record))
            out.append(strip_private(item.record))
        return out


def own_key(override: Override) -> Key:
    """The identity of the record an override changes."""
    if override.key is not None:
        return override.key
    return key_of(str(override.source.get('type')), str(override.hit.topic.get('id') or ''),
                  str(override.source.get('id')))


def twin_key(override: Override) -> Key:
    topic = str(override.hit.topic.get('id') or '')
    return key_of(DIALOGUE, topic, align.twin_id(str(override.source.get('id'))))


def mod_twin(override: Override, records: dict[Key, Last]) -> Key | None:
    """The female twin a mod layer splits off a line core keeps whole, when
    it does: the line's rows are judged on that twin too, or a fix would
    reach male players only. A twin core splits is an override of its own."""
    if override.source.get('type') != DIALOGUE or override.hit.twin() is not None:
        return None
    male = records.get(own_key(override))
    key = twin_key(override)
    twin = records.get(key)
    if male is None or twin is None or align.pc_sex(male.record) != 0 \
            or align.pc_sex(twin.record) != 1:
        return None
    return key


# One record the log is on, as halves: core's record of each half and the
# half's base, its last definition in the set.
Halves = list[tuple[Override, Last]]


def halves(made: Plan, records: dict[Key, Last], layer: str) -> list[Halves]:
    """Each record the log is on with its twin: a line core splits is two
    overrides, male and twin; a twin only a mod splits is judged against
    its male line's core record (`mod_twin`)."""
    place = {(o.hit.plugin, id(o.hit.records), o.hit.pos): o for o in made.overrides}
    twins: set[int] = set()
    out: list[Halves] = []
    for override in made.overrides:
        if id(override) in twins:
            continue
        group = [override]
        if override.source.get('type') == DIALOGUE and override.hit.twin() is not None:
            twin = place.get((override.hit.plugin, id(override.hit.records), override.hit.pos + 1))
            if twin is not None:
                twins.add(id(twin))
                group.append(twin)
        found: Halves = [(o, records.get(own_key(o)) or Last(layer, o.source)) for o in group]
        key = mod_twin(override, records)
        if key is not None:
            found.append((override, records[key]))
        out.append(found)
    return out


def line_list(rows: list[Row] | tuple[Row, ...]) -> str:
    """The log lines of some rows, for a report line."""
    lines = sorted({r.line for r in rows})
    return f'line{"s" if len(lines) > 1 else ""} {", ".join(map(str, lines))}'


def where(rows: list[Row] | tuple[Row, ...]) -> str:
    """The rows of one record, for a report line."""
    return f'{line_list(rows)} {rows[0].type} {rows[0].id}'


def keep_key(kind: str, iid: str, topic: str) -> tuple[str, str, str]:
    return (kind, iid, engine_fold(topic))


def read_keep(path: Path) -> dict[tuple[str, str, str], str]:
    """The records the owner let yield for want of filter slots (DEC-0534(2)):
    (type, id and topic as the log names the record) -> note."""
    out: dict[tuple[str, str, str], str] = {}
    if not path.is_file():
        return out
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        cells = line.split('\t')
        if len(cells) != 4 or not cells[0].strip() or not cells[1].strip() or not cells[3].strip():
            raise ErrataError(f'{path} line {number}: not type, id, topic and note')
        out[keep_key(cells[0], cells[1], cells[2])] = cells[3]
    return out


def judge(group: Halves, out: Errata, keep: dict[tuple[str, str, str], str],
          kept: set[tuple[str, str, str]]) -> None:
    """Judge one record and its twin whole (DEC-0534(2)) into `out`. Each
    unit (`units`) of each half's base is held in core's state, the fixed
    state or on the way to it (`held`), or in another state. Any unit in
    another state yields every row on every half, listed. Otherwise each
    half takes the fixed state in each unit it does not hold fixed, and is
    not carried when it has none; a row every half holds is a no-op. A
    base whose flags the build cannot read fails the rows, and so do too
    few free slots for the filters a half adds, unless the owner let the
    record yield (`keep`)."""
    rows = group[0][0].rows
    judged: list[tuple[Override, Last, Record, list[tuple[Unit, Held | None]]]] = []
    failing: list[Problem] = []
    for made, base in group:
        rec = strip_private(base.record)
        judged.append((made, base, rec, [(u, held(u, made, rec)) for u in units(made)]))
        for row in made.rows:
            bit = objects.bit_of(row.type, row.path) if row.type in objects.TYPES else None
            if bit is not None and objects.flag_problem(get_at(rec, bit[0]),
                                                        objects.BITS[row.type][bit[0]][1]):
                failing.append(Problem('base', row.where(), f'{rec.get("id")} in {base.layer}: '
                                       f'{objects.path_text(bit[0])} holds '
                                       f'{get_at(rec, bit[0])!r}'))
    if failing:
        out.problems += failing
        return
    why = [f'{rec.get("id")} in {base.layer}: {shown(u, rec)}'
           for _made, base, rec, states in judged for u, h in states if h is None]
    # Each half that lacks the free slots for the filters it adds: its
    # record, base, free slots, the filters it adds and their rows.
    short: list[tuple[Record, Last, int, int, list[Row]]] = []
    for made, base, rec, states in judged:
        used = {f.get('index') for f in rec.get('filters') or [] if isinstance(f, dict)}
        free = sum(1 for slot in range(SLOTS) if slot not in used)
        adds = [(u, extra(u, made, h)) for u, h in states if h is not None and u.keys]
        need = sum(len(n) for _u, n in adds)
        if not why and need > free:
            short.append((rec, base, free, need, [r for u, n in adds if n for r in u.rows]))
    key = keep_key(rows[0].type, rows[0].id, rows[0].topic)
    if short and key in keep:
        kept.add(key)
        why = [f'{rec.get("id")} in {base.layer}: {free} free filter slots, the fix adds '
               f'{need}; kept: {keep[key]}' for rec, base, free, need, _rows in short]
    elif short:
        out.problems += [Problem('slots', r.where(), f'{rec.get("id")} in {base.layer}: {free} '
                                 f'free filter slots, the fix adds {need}')
                         for rec, base, free, need, adds_rows in short for r in adds_rows]
        return
    if why:
        out.listed.append(Problem(YIELDED, where(rows), '; '.join(dict.fromkeys(why))))
        out.yielded.update(r.line for r in rows)
        out.fixed += [Fixed(made, base, rec) for made, base, rec, _states in judged]
        return
    holds: dict[int, bool] = {r.line: True for r in rows}
    finished: list[str] = []
    for made, base, rec, states in judged:
        record = copy.deepcopy(rec)
        used = {f.get('index') for f in record.get('filters') or [] if isinstance(f, dict)}
        free = [slot for slot in range(SLOTS) if slot not in used]
        applied: list[Row] = []
        for unit, done in states:
            assert done is not None
            if len(done.done) == len(unit.rows):
                continue
            fix(unit, made, record, done, free)
            todo = [r for r in unit.rows if r not in done.done]
            if done.done:
                finished.append(f'{rec.get("id")} in {base.layer} holds {line_list(done.done)}, '
                                f'the errata adds {line_list(todo)}')
            applied += todo
            for row in todo:
                holds[row.line] = False
        out.fixed.append(Fixed(made, base, record, applied))
    if finished:
        out.finished.append(Problem(FINISHED, where(rows), '; '.join(finished)))
    out.applied.update(line for line, fixed in holds.items() if not fixed)
    out.noop.update(line for line, fixed in holds.items() if fixed)


def errata(made: Plan, mods: ModPlugins, dirs: list[Path], layer: str,
           keep: dict[tuple[str, str, str], str] | None = None, dials: bool = True,
           stale: bool = True) -> Errata:
    """The log on core and `mods` (DEC-0534): each record a row is on starts
    from its last definition there, a mod layer's when one defines it, else
    core's, and is judged whole with its twin (`judge`). With every mod
    layer it is the whole set's judgment, which the erratas must leave in
    game (plan/261111-1730/I1). A `keep` row that
    lets no record yield is a problem: it went stale. Without `stale` the
    caller judges that across erratas (`erratas`). Without `dials` the
    carried topics' DIALs are not read: the result only judges."""
    records = mod_records(made, mods)
    out = Errata([], {}, set(), set(), set(), [], [])
    keep = keep or {}
    for group in halves(made, records, layer):
        judge(group, out, keep, out.kept)
    if stale:
        out.problems += stale_keep(keep, out.kept)
    if dials:
        add_dials(out, mods, dirs, layer)
    return out


def stale_keep(keep: dict[tuple[str, str, str], str],
               kept: set[tuple[str, str, str]]) -> list[Problem]:
    """A problem for each `keep` row no record yielded by."""
    return [Problem('keep', f'{kind} {iid}' + (f' in {topic}' if topic else ''),
                    'the errata keep lets this record yield for want of slots, '
                    'but it does not lack them: delete the row')
            for kind, iid, topic in sorted(set(keep) - kept)]


def add_dials(out: Errata, mods: ModPlugins, dirs: list[Path], layer: str) -> None:
    """The DIAL of each topic `out` carries a line of, and the head of
    each cell it carries a reference of: the last of `mods` that defines
    it, else core's."""
    topics = {engine_fold(f.topic()) for f in out.carried()
              if f.made.source.get('type') == DIALOGUE}
    out.dials = core_dials(dirs, layer, topics)
    out.dials.update({k: v for k, v in mod_dials(mods).items() if k in topics})
    # Each carried reference's cell: the last mod's head of it, else core's.
    out.cells = {f.made.key[1]: Last(layer, f.made.hit.topic)
                 for f in out.carried() if f.made.key is not None}
    out.cells.update({k: v for k, v in mod_cells(mods).items() if k in out.cells})


# --- the `pfp` column: each row against Patch for Purists alone (TOOL-0556) ----------

def pfp_layer(layer: str | None) -> str | None:
    """The mod layer below `layer` that ships Patch for Purists (its
    plugin is PFP_PLUGIN), or None."""
    for item in tree().below(layer):
        if item.mod is not None and str(item.mod).lower() == PFP_PLUGIN:
            return item.id
    return None


def against_pfp(made: Plan, mods: ModPlugins, dirs: list[Path], layer: str,
                keep: dict[tuple[str, str, str], str], name: str) -> dict[int, str]:
    """Each row's `pfp` value by line: the log judged as the build judges
    it (`errata`), on core and the PfP layer `name` alone. A row PfP
    already holds is SAME (a no-op), one on a record PfP changed its own
    way is DIFFERS (yielded, a slot yield the keep allows included), one
    PfP leaves at the master's value is OURS (applied). A row that judgment
    cannot judge (too few slots on PfP's record) is missing. Its keep
    problems are dropped: the keep serves the whole set, not PfP alone.

    Rejected: judging on the whole set (Expansion Delay or another later
    mod would decide a row, and the column would no longer say how it
    relates to PfP); reusing the set's judgment when no other mod's base
    shows (a mod's twin can change which halves exist without becoming
    any half's base, and this judgment costs a quarter of a second)."""
    alone = errata(made, [m for m in mods if m[0] == name], dirs, layer, keep, dials=False)
    out = {line: OURS for line in alone.applied}
    out.update({line: SAME for line in alone.noop})
    out.update({line: DIFFERS for line in alone.yielded})
    return out


def pfp_stale(result: Errata) -> list[str]:
    """One report line per row whose `pfp` column differs from what PfP
    alone judges (`against_pfp`), an empty one included."""
    if result.pfp is None:
        return []
    out: list[str] = []
    for row in result.rows:
        value = result.pfp.get(row.line)
        if value is None:
            out.append(f'errata: pfp line {row.line} {row.type} {row.id}: PfP alone cannot '
                       'judge it (too few filter slots on its record)')
        elif value != row.pfp:
            out.append(f'errata: pfp line {row.line} {row.type} {row.id}: the column says '
                       f'{row.pfp or "nothing"}, PfP alone judges {value}')
    return out


def pfp_summary(result: Errata) -> str:
    """The `pfp` column's summary line, which the runner reads
    (tools/checks/runner.py#metrics)."""
    if result.pfp is None:
        return 'errata: pfp: 0 stale; no Patch for Purists layer to judge against'
    values = [result.pfp.get(row.line, '') for row in result.rows]
    return (f'errata: pfp: {len(pfp_stale(result))} stale; '
            + ', '.join(f'{values.count(v)} {v}' for v in (SAME, DIFFERS, OURS)))


def write_pfp(path: Path, values: dict[int, str]) -> int:
    """Rewrite the `pfp` cell, the last, of each row of the log at `path`
    whose line is in `values`; every other byte stays. Returns the number
    of cells changed."""
    lines = path.read_text(encoding='utf-8').split('\n')
    changed = 0
    for number, value in values.items():
        cells = lines[number - 1].split('\t')
        if len(cells) != len(COLUMNS):
            raise ErrataError(f'{path} line {number}: {len(cells)} columns, not {len(COLUMNS)}')
        if cells[-1] != value:
            cells[-1] = value
            lines[number - 1] = '\t'.join(cells)
            changed += 1
    path.write_text('\n'.join(lines), encoding='utf-8')
    return changed


# --- the plugin of an errata ---------------------------------------------------------

def sized(path: Path) -> list[Any]:
    """A master entry: the file's name and the size of its built file, 0
    before it is built (the engine compares names only,
    components/esm3/esmreader.cpp#ESMReader::resolveParentFileIndices)."""
    return [path.name, path.stat().st_size if path.is_file() else 0]


def errata_header(layer: str | None, count: int, after: list[list[Any]],
                  owner: str | None = None) -> Record:
    """An errata's header: the English masters core's plugins master, in
    load order, then core's plugins, then the masters `after`; its
    description is the errata of layer `owner`'s (`description`), core's
    when None."""
    layout = tree()
    rank = {f'{m}.esm'.lower(): n for n, m in enumerate(layout.masters(layer))}
    english: dict[str, Any] = {}
    base: Record = {}
    for directory in layout.plugin_dirs(layer):
        head = json.loads((directory / '00_Header.json').read_text(encoding='utf-8'))[0]
        base = base or head
        for name, size in head.get('masters') or []:
            if name.lower() in rank:
                english.setdefault(name, size)
    masters: list[list[Any]] = [[name, english[name]]
                                for name in sorted(english, key=lambda n: rank[n.lower()])]
    masters += [sized(layout.out(layer) / f'{d.name}.esp') for d in layout.plugin_dirs(layer)]
    return {'type': 'Header', 'flags': '', 'version': base.get('version', 1.3),
            'file_type': 'Esp', 'author': AUTHOR,
            'description': description(owner if owner is not None else layer),
            'num_objects': count, 'masters': masters + after}


def with_header(head: Record, result: 'Errata') -> list[Record]:
    """An errata's records under its header `head`, whose masters place
    its references and whose count the records set."""
    body = result.records([str(m[0]) for m in head['masters']])
    head['num_objects'] = len(body)
    return [head] + body


class Refused(ErrataError):
    """A log the plan refuses a row of: nothing is built from it."""

    def __init__(self, problems: list[Problem]) -> None:
        super().__init__(f'{len(problems)} problems')
        self.problems = problems


# --- an errata per layer, each on its own chain (plan/261111-1730) -------------------

def mod_errata(made: Plan, chain: ModPlugins, core: Errata, dirs: list[Path],
               layer: str, keep: dict[tuple[str, str, str], str]) -> Errata:
    """A mod layer's errata (plan/261111-1730/D4): the log judged on core
    and the layer's English chain alone, `chain` being each mod ancestor's
    records and then the layer's own overlay, each on its English mod
    (`on_english`, plan/261126-1044/D10),
    carrying each record `core`'s errata carries and the overlay defines,
    with the other half of its split line, whichever layer defines it. A
    group is judged whole as on the set (`judge`): it takes the fix, or
    yields and is carried unchanged, a delete as a delete. So wherever
    core's errata loads, this errata leaves the overlay's records as a
    build on the set would. Each line takes the place of its last
    definition in the overlay, a half the overlay lacks its partner's, so a
    line moved by a misplaced core errata goes back where the overlay put
    it: the overlay may give a twin its male line's `prev_id` and write the
    twin first, and only that order lands the pair as the overlay does.

    Rejected: carrying only the records a row changes (a misplaced core
    errata would then undo the mod's other changes, plan/261111-1730/RI5);
    core's order for the lines (a line placed before its `prev_id` lands
    elsewhere when core's errata moved that one,
    components/esm3/infoorder.hpp#InfoOrder::insertInfo)."""
    name = chain[-1][0]
    # Each half's base is its last definition on the chain: a half only an
    # ancestor defines starts from the ancestor's record, not core's.
    defined = mod_records(made, chain)
    wanted = {f.key() for f in core.carried()}
    out = Errata([], {}, set(), set(), set(), [], [], whole=True)
    for group in halves(made, defined, layer):
        # In scope by the core record each half is judged against: a twin
        # an ancestor split off is judged against its male line, which is
        # what core's errata carries.
        if not any(own_key(half) in wanted for half, base in group if base.layer == name):
            continue
        start = len(out.fixed)
        judge(group, out, keep, out.kept)
        for half, fixed in enumerate(out.fixed[start:]):
            last = defined.get(fixed.key())
            position = last.position if last and last.layer == name else min(
                base.position for _, base in group if base.layer == name)
            fixed.rank = (position, half)
    add_dials(out, chain, dirs, layer)
    return out


def on_english(name: str) -> list[Record]:
    """A mod layer's records as the engine holds them on its English mod,
    under its shipped plugin's header (tools/mods/overlay.py#on_english):
    the plugin its build wrote (tools/mods/generate.py#shipped_json) and
    each English record it leaves standing. So a record the plugin leaves
    to the English mod is still the layer's (plan/261113-0850/D4)."""
    from tools.mods import overlay
    from tools.mods.generate import GenerateError, read_shipped
    from tools.mods.source import SourceError
    layout = tree()
    try:
        shipped = read_shipped(layout, name)
    except GenerateError as error:
        raise ErrataError(f'{error} (`just build {name}`)') from error
    try:
        return overlay.on_english(shipped, overlay.english_file(layout, name)[0])
    except (SourceError, overlay.OverlayError) as error:
        raise ErrataError(f'{name}: {error}') from error


def erratas(layer: str | None) -> tuple[dict[str, tuple[list[Record], Errata]], list[Problem]]:
    """Each layer's errata, header first, by layer, and the keep rows no
    errata used: core's carries every row on core's chain
    (plan/261111-1730/D2); each mod layer of the run's errata set
    (tools/layout.py#Tree.errata_set) that defines a record
    core's carries has its own (plan/261111-1730/D3 and D4), which reads
    its own overlay on its English mod (`on_english`) after each mod
    ancestor's, its English chain (plan/261126-1044/D10), and no other
    mod's (plan/261111-1730/I7). A log the plan refuses any row of is an error.
    Core's result also holds the `pfp` column's judgment (`against_pfp`),
    on the records PfP's errata reads. `layer` is a translation layer, whose
    log it is, or the head of a set outside the bundle's, which reads its
    translation layer's log (tools/layout.py#Tree.translation), makes the
    bundle's erratas too (`errata_layers`) and judges no keep row stale:
    core's run sees every row the bundle's erratas use
    (plan/261126-1044/FU9)."""
    layout = tree()
    base = layout.translation(layer)
    rows = read(layout.path(base, 'errata'))
    dirs, root = layout.plugin_dirs(base), base
    made = plan(rows, dirs)
    if made.problems:
        raise Refused(made.problems)
    keep = read_keep(layout.place(base, 'errata-keep'))
    core = errata(made, [], dirs, root, keep, stale=False)
    core.rows = rows
    out = {root: (with_header(errata_header(base, 0, []), core), core)}
    stem = layout.errata_plugin(base)
    pfp = pfp_layer(base) if layout.layer(layer).id == base else None
    loaded: dict[str, list[Record]] = {}
    for item in errata_layers(layout, layer):
        if item.mod is None:
            continue
        loaded[item.id] = records = on_english(item.id)
        if item.id == pfp:
            core.pfp = against_pfp(made, [(item.id, records)], dirs, root, keep, item.id)
        # The layer's English chain: each mod ancestor, then the layer
        # (plan/261126-1044/D10); a mod parent comes first in that order.
        chain = [(a.id, loaded[a.id]) for a in layout.ancestry(item.id) if a.mod is not None]
        result = mod_errata(made, chain, core, dirs, root, keep)
        if not result.fixed and not result.problems:
            continue  # plan/261111-1730/D1: nothing to carry, no errata
        result.rows = rows
        after = [sized(layout.out(base) / f'{stem}.esp')]
        for name, mine in chain:
            # Each English mod with the size its overlay names it by.
            mod = str(layout.layer(name).mod)
            after += [list(next((m for m in mine[0].get('masters') or []
                                 if str(m[0]).lower() == mod.lower()), [mod, 0])),
                      sized(layout.out(name) / str(layout.layer(name).overlay))]
        out[item.id] = (with_header(errata_header(base, 0, after, item.id), result), result)
    if layout.layer(layer).id != base:
        return out, []
    kept: set[tuple[str, str, str]] = set()
    for _records, result in out.values():
        kept |= result.kept
    return out, stale_keep(keep, kept)


def errata_layers(layout: Tree, layer: str | None) -> list[Layer]:
    """The mod layers whose erratas a build of `layer` makes: its errata
    set (tools/layout.py#Tree.errata_set), and for the head of a set
    outside the bundle's, first the bundle's layers its install holds
    (tools/layout.py#Tree.left_out), whose erratas its run's `load-order`
    replays in the whole install (plan/261126-1044/FU9)."""
    base = layout.translation(layer)
    gone = layout.left_out(layer)
    shared = [] if layout.layer(layer).id == base else [
        item for item in layout.below(base) if item.id not in gone]
    return shared + layout.errata_set(layer)


def report(result: Errata) -> list[str]:
    """The build's report: each yielded record, each record that took the
    rest of a fix its base held part of, each failing row, each row whose
    `pfp` column is stale and that column's summary, the rows by lead, and
    last the summary the runner reads (tools/checks/runner.py#metrics)."""
    rows = result.rows
    failing = {p.where for p in result.problems}

    def counts(lead: str | None) -> str:
        mine = [r for r in rows if lead is None or r.lead == lead]
        return (f'{sum(1 for r in mine if r.line in result.applied)} applied, '
                f'{sum(1 for r in mine if r.line in result.noop)} no-op, '
                f'{sum(1 for r in mine if r.line in result.yielded)} yielded, '
                f'{sum(1 for r in mine if r.where() in failing)} failing')
    out = [p.line() for p in result.listed + result.finished + result.problems]
    out += pfp_stale(result)
    out.append(pfp_summary(result))
    out.append('errata: ' + '; '.join(f'lead {lead or "own"}: {counts(lead)}'
                                           for lead in sorted(LEADS)))
    out.append(f'errata: {counts(None)}, {len(rows)} rows')
    return out


def plugin_json(layer: str | None) -> Path:
    """A layer's errata as tes3conv JSON, which the build converts and the
    checks read (tools/checks/errata_base.py, tools/checks/load_order.py)."""
    layout = tree()
    return layout.tmp(layer) / f'{layout.errata_plugin(layer)}.json'


def mod_report(name: str, result: Errata) -> list[str]:
    """A mod layer's errata's report, under its plugin's stem `name`: each
    record it yielded or finished, each failing row, then its counts. The counts' line does not start with
    a number, so the runner reads only core's summary
    (tools/checks/runner.py#metrics)."""
    out = [f'errata: {name}: {p.line().removeprefix("errata: ")}'
           for p in result.listed + result.finished + result.problems]
    out.append(f'errata: {name}: {len(result.applied)} applied, {len(result.noop)} no-op, '
               f'{len(result.yielded)} yielded rows on {len(result.carried())} records')
    return out


def build(layer: str | None) -> int:
    """Write the errata of each layer of `layer`'s errata set (`erratas`,
    tools/layout.py#Tree.errata_set) to that layer's out folder with
    tes3conv, core's first. It is built whenever the layer keeps a log;
    each layer's zip ships its own (plan/261111-1730/D5). The head of a set
    outside the bundle's builds its set's (plan/261126-1044/FU9), core's,
    which they master, and the bundle's, which its `load-order` replays;
    those core's run owns are rewritten only when they change, or deleted
    when they carry nothing, since a rewrite would make its stored results
    stale."""
    layout = tree()
    item = layout.layer(layer)
    base = layout.translation(item.id)
    if item.id != base and layout.head(item.id) != item.id:
        print(f'errata: layer {item.id} heads no set; its errata is built by the run of '
              f'{layout.head(item.id)}', file=sys.stderr)
        return 1
    names = [base] + [other.id for other in errata_layers(layout, item.id)]
    # The erratas this run owns; core's run owns the rest.
    own = set(names) if item.id == base else {o.id for o in layout.errata_set(item.id)}
    # No plugin of an earlier build outlives a failed one, nor its JSON,
    # which the checks read; nor the errata of a layer that now carries
    # nothing (tools/layout.py#Tree.errata_files). tes3conv would also
    # keep a numbered backup of an output it overwrites.
    for name in names:
        stem = layout.errata_plugin(name)
        if stem is not None and name in own:
            (layout.out(name) / f'{stem}.esp').unlink(missing_ok=True)
            plugin_json(name).unlink(missing_ok=True)
    if layout.errata_plugin(base) is None:
        print(f'errata: layer {base} keeps no errata log')
        print('errata: pfp: 0 stale; no log')
        print('errata: 0 applied, 0 no-op, 0 yielded, 0 failing, 0 rows')
        return 0
    try:
        out, stale = erratas(layer)
    except ErrataError as error:
        for problem in error.problems if isinstance(error, Refused) else []:
            print(problem.line(), file=sys.stderr)
        print(f'errata: {error}; nothing built', file=sys.stderr)
        return 1
    root = base
    core = out[root][1]
    core.problems += stale
    for line in report(core):
        print(line)
    for name, (_records, result) in out.items():
        if name != root:
            for line in mod_report(str(layout.errata_plugin(name)), result):
                print(line)
    if pfp_stale(core):
        # The plugins are still built: the column only records the overlap,
        # and the `errata-build` check gates it (TOOL-0556).
        print('errata: the pfp column is stale; `just errata-pfp --write` rewrites it',
              file=sys.stderr)
    if any(result.problems for _records, result in out.values()):
        print('errata: a row cannot be judged on its base; nothing built',
              file=sys.stderr)
        return 1
    sizes: dict[str, int] = {}
    for name, (records, result) in out.items():
        # A mod layer's errata masters core's at the size just written.
        records[0]['masters'] = [[m, sizes.get(str(m).lower(), size)]
                                 for m, size in records[0]['masters']]
        source, target = plugin_json(name), layout.out(name) / f'{layout.errata_plugin(name)}.esp'
        target.parent.mkdir(parents=True, exist_ok=True)
        source.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(records, indent=2, ensure_ascii=False) + '\n'
        # A head's run leaves core's run's files alone while they hold this text.
        if not (name not in own and target.is_file() and source.is_file()
                and source.read_text(encoding='utf-8') == text):
            source.write_text(text, encoding='utf-8')
            target.unlink(missing_ok=True)
            subprocess.run([os.environ.get('TES3CONV', 'tes3conv'), str(source), str(target)],
                           check=True)
        sizes[target.name.lower()] = target.stat().st_size
        infos = sum(1 for r in records if r.get('type') == DIALOGUE)
        things = sum(1 for r in records[1:] if r.get('type') in objects.TYPES)
        print(f'build: {target.name} ({infos} lines and {things} objects, '
              f'{len(result.applied)} rows applied)')
    for name in set(names) - own - set(out):
        # A bundle layer's errata that now carries nothing, as core's run
        # would leave it.
        stem = layout.errata_plugin(name)
        if stem is not None:
            (layout.out(name) / f'{stem}.esp').unlink(missing_ok=True)
            plugin_json(name).unlink(missing_ok=True)
    return 0


def pfp_column(layer: str | None, write: bool) -> int:
    """Judge the log as the build does and list each row whose `pfp`
    column is stale; with `write`, rewrite the column (`write_pfp`). No
    plugin is written."""
    layout = tree()
    try:
        out, _stale = erratas(layer)
        result = out[layout.layer(layer).id][1]
    except ErrataError as error:
        for problem in error.problems if isinstance(error, Refused) else []:
            print(problem.line(), file=sys.stderr)
        print(f'errata: {error}', file=sys.stderr)
        return 1
    if result.pfp is None:
        print(pfp_summary(result), file=sys.stderr)
        return 1
    stale = pfp_stale(result)
    if write:
        changed = write_pfp(layout.path(layer, 'errata'), result.pfp)
        unjudged = [line for line in stale if 'cannot judge' in line]
        for line in unjudged:
            print(line, file=sys.stderr)
        print(f'errata: pfp: {changed} cells rewritten, {len(unjudged)} rows not judged')
        return 1 if unjudged else 0
    for line in stale:
        print(line)
    print(pfp_summary(result))
    return 1 if stale else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('command', choices=('build', 'pfp'),
                        help='build the errata, or check the log\'s pfp column (TOOL-0556)')
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    parser.add_argument('--write', action='store_true',
                        help='pfp: rewrite the column from the judgment')
    args = parser.parse_args(argv)
    layer = tree().layer(args.layer).id
    if args.command == 'pfp':
        return pfp_column(layer, args.write)
    return build(layer)


if __name__ == '__main__':
    sys.exit(main())
