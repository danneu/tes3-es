"""Patch for Purists leads, tracked across PfP versions.

A lead is a vanilla record whose logic PfP changes:

- a DialogueInfo: any field but the text, the result script, the flags,
  the line's order and its sound (`SKIP`);
- an Npc, Creature or Spell (DEC-0475): only the fields an errata row
  may change, tools/build/objects.py#LEAVES and #BITS, one diff per flag
  bit. Stats, AI values, autocalc, meshes, inventories and the rest are
  tuning or wait (DEC-0475(1)), so they are left out by design: a later
  PfP version that changes only them asks nothing. A change the engine
  ignores (tools/build/objects.py#inert: services of an autocalc NPC, the
  cost of an autocalc spell, a creature sound the engine already borrows)
  is no lead either. A review item still lists PfP's other changes to the
  record, for context.

The layer's `pfp-leads` table (tools/layout.py) keeps our verdict on each
lead and the fingerprint of PfP's change when we judged it, so a new PfP
version shows only what moved:

  diff    compares the current leads with the table: new (no row), changed
          (another fingerprint), dropped (PfP no longer changes the record)
          and unchanged. A changed or dropped lead whose verdict is log or
          own names its errata rows, which need a second look. With
          --chunks it writes review chunks of the new and changed dialogue
          leads, with --object-chunks those of the object leads.
  import  writes the table rows of a review's verified items, appends the
          rows of each `log` item to the errata log with lead `pfp` and
          an empty `pfp` column for `just errata-pfp --write` to fill
          (TOOL-0556), and marks `own` every lead the log already fixes
          on its own.

PfP is never evidence of logic (DEC-0433); a lead only says where to look.
Its transcriptions of voiced lines are the `said` check's (tools/checks/said.py). The
check tools/checks/pfp_leads.py ties the table to the log without the ESM.

Usage:
  python3 -m tools.pfp.leads diff --esm <esm|json> [--version X] [--chunks DIR]
      [--object-chunks DIR]
  python3 -m tools.pfp.leads import --esm <esm|json> --version X <verified.json ...>
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

from tools.build import errata as gen
from tools.build import objects
from tools.layout import tree

Record = dict[str, Any]
Diff = tuple[str, Any, Any]  # (path, vanilla value, PfP value)
Key = tuple[str, str, str]  # (type, topic lowercased, id)

TYPE = 'DialogueInfo'
# Every type a lead may be.
LEAD_TYPES: frozenset[str] = frozenset({TYPE}) | objects.TYPES
# The top-level fields whose change is no lead: text, the result script
# (strings; a delimiter slip is found from the masters alone), flags, the
# line's place in its topic and its sound file.
SKIP: frozenset[str] = frozenset({'text', 'name', 'description', 'script_text', 'flags',
                                  'prev_id', 'next_id', 'sound_path'})
# The fields a review item shows of each record.
SHOWN: tuple[str, ...] = ('filters', 'speaker_id', 'speaker_race', 'speaker_class',
                          'speaker_faction', 'speaker_cell', 'player_faction', 'data',
                          'quest_state', 'sound_path', 'script_text')
CHUNK = 25
OBJECT_CHUNK = 15
# The fields an object item shows of the vanilla record, for context.
CONTEXT: dict[str, tuple[str, ...]] = {
    'Npc': ('race', 'class', 'faction', 'data.rank', 'npc_flags', 'flags', 'script', 'head',
            'ai_data.services', 'mesh'),
    'Creature': ('mesh', 'sound', 'data.creature_type', 'data.soul', 'blood_type', 'script',
                 'creature_flags', 'flags'),
    'Spell': ('data.spell_type', 'data.flags', 'data.cost', 'effects'),
}
# The fields of an object record whose change is text, not logic.
TEXT: frozenset[str] = frozenset({'name', 'description', 'text', 'script_text'})
# How many of PfP's other changes an item lists.
OTHERS = 12
COLUMNS: tuple[str, ...] = ('version', 'type', 'topic', 'id', 'core_id', 'fingerprint',
                            'verdict', 'reason', 'note')
REASONS: dict[str, tuple[str, ...]] = {
    'log': ('',),
    'own': ('',),
    'owner': ('unreachable', 'pattern'),
    'out': ('design', 'tuning', 'text', 'pfp-only', 'no-evidence', 'not-a-bug', 'other'),
}
FINGERPRINT = re.compile(r'[0-9a-f]{12}')
FIELD_PATH = gen.FIELD
OWN_NOTE = 'the errata log fixed it before PfP was mined'


class LeadsError(ValueError):
    """A table, a review file or an import that cannot be used."""


# --- leads ---------------------------------------------------------------------

def leaves(a: Any, b: Any, path: str, out: list[Diff]) -> None:
    """The leaf differences of `a` and `b`; lists of other lengths (or long
    ones) differ as a whole."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            leaves(a.get(k), b.get(k), f'{path}.{k}' if path else k, out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b) and len(a) < 64:
        for i, (x, y) in enumerate(zip(a, b)):
            leaves(x, y, f'{path}[{i}]', out)
    elif a != b:
        out.append((path, a, b))


def top(path: str) -> str:
    return path.split('.')[0].split('[')[0]


def logic_diffs(vanilla: Record, pfp: Record) -> list[Diff]:
    """PfP's logic changes to one record, sorted by path."""
    out: list[Diff] = []
    leaves(vanilla, pfp, '', out)
    return sorted((d for d in out if top(d[0]) not in SKIP), key=lambda d: d[0])


def fingerprint(diffs: list[Diff]) -> str:
    """The first 12 hex digits of the sha256 of the diffs as canonical JSON."""
    canon = json.dumps(sorted([list(d) for d in diffs], key=lambda d: d[0]), sort_keys=True,
                       separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(canon.encode('utf-8')).hexdigest()[:12]


@dataclass(frozen=True)
class Lead:
    topic: str  # the English topic; "" for an object
    id: str  # the master's id
    diffs: tuple[Diff, ...]
    vanilla: Record = field(compare=False, repr=False)
    pfp: Record = field(compare=False, repr=False)
    type: str = TYPE
    master: str = field(default='', compare=False)
    # Ids PfP brings in that no master holds (DEC-0477(3)).
    unknown: tuple[str, ...] = field(default=(), compare=False)

    @property
    def key(self) -> Key:
        return (self.type, self.topic.lower(), self.id)

    def label(self) -> str:
        return f'{self.topic}|{self.id}' if self.type == TYPE else f'{self.type} {self.id}'

    @property
    def fingerprint(self) -> str:
        return fingerprint(list(self.diffs))


def infos(records: list[Record]) -> list[tuple[tuple[str, str], Record]]:
    """Each DialogueInfo of a dump with its English topic, in file order."""
    out: list[tuple[tuple[str, str], Record]] = []
    topic = ''
    for rec in records:
        if rec.get('type') == 'Dialogue':
            topic = str(rec.get('id') or '')
        elif rec.get('type') == TYPE:
            out.append(((topic, str(rec.get('id'))), rec))
    return out


def plain(value: Any) -> Any:
    return None if isinstance(value, objects.Missing) else value


def object_diffs(kind: str, vanilla: Record, pfp: Record,
                 masters: objects.Masters) -> list[Diff]:
    """PfP's changes to the fields a row may change on an object record
    (tools/build/objects.py#LEAVES, one diff per flag bit of #BITS),
    sorted by path, without those the engine ignores (#inert). An effects
    list of another length is one diff the reviewer sees: a row may append
    one effect (#ITEMS) but never removes one."""
    out: list[Diff] = []
    for path in objects.LEAVES[kind]:
        if objects.INDEX not in path:
            a, b = objects.get_at(vanilla, path), objects.get_at(pfp, path)
            if a != b:
                out.append((objects.path_text(path), plain(a), plain(b)))
            continue
        a_list, b_list = vanilla.get(path[0]) or [], pfp.get(path[0]) or []
        if len(a_list) != len(b_list):
            if (str(path[0]), a_list, b_list) not in out:
                out.append((str(path[0]), a_list, b_list))
            continue
        for n, (x, y) in enumerate(zip(a_list, b_list)):
            if x.get(path[2]) != y.get(path[2]):
                out.append((f'{path[0]}[{n}].{path[2]}', x.get(path[2]), y.get(path[2])))
    for flags_path, (bits, _order) in objects.BITS.get(kind, {}).items():
        before = objects.tokens(objects.get_at(vanilla, flags_path))
        after = objects.tokens(objects.get_at(pfp, flags_path))
        for name in bits:
            if (name in before) != (name in after):
                out.append((f'{objects.path_text(flags_path)}.{name}', name in before,
                            name in after))
    kept: list[Diff] = []
    for diff in out:
        path = gen.parse_field(diff[0])
        if diff[0] == 'effects':
            kept.append(diff)
            continue
        changed = json.loads(json.dumps(vanilla))
        objects.write(kind, changed, path, diff[2])
        if not objects.inert(kind, vanilla, changed, path, masters):
            kept.append(diff)
    return sorted(kept, key=lambda d: d[0])


def unknown_ids(kind: str, diffs: list[Diff], masters: objects.Masters) -> tuple[str, ...]:
    """The ids PfP's diffs bring in that no master holds."""
    out: list[str] = []
    for path, _a, b in diffs:
        target = objects.REFS.get((kind, objects.pattern(gen.parse_field(path))))
        if target and isinstance(b, str) and b and not masters.has(target, b):
            out.append(f'{path} {b} (no {target} of the masters)')
    return tuple(out)


def object_leads(masters: objects.Masters, pfp: list[Record]) -> list[Lead]:
    """The object leads, by type and in load order."""
    order = {key: n for n, key in enumerate(masters.records)}
    leads: list[Lead] = []
    for rec in pfp:
        kind = str(rec.get('type'))
        if kind not in objects.TYPES:
            continue
        key = (kind, str(rec.get('id') or '').lower())
        base = masters.records.get(key)
        if base is None:
            continue
        diffs = object_diffs(kind, base, rec, masters)
        if diffs:
            leads.append(Lead('', str(base.get('id')), tuple(diffs), base, rec, kind,
                              masters.master.get(key, ''), unknown_ids(kind, diffs, masters)))
    leads.sort(key=lambda lead: (lead.type, order[(lead.type, lead.id.lower())]))
    return leads


def compute(masters: list[list[Record]], pfp: list[Record],
            names: list[str] | None = None) -> tuple[list[Lead], int]:
    """The leads, dialogue in game order then objects, and how many PfP
    INFOs are new records. A later master's copy of a record replaces an
    earlier one's. `names` names the masters for the items."""
    vanilla: dict[tuple[str, str], Record] = {}
    order: dict[tuple[str, str], int] = {}
    for records in masters:
        for key, rec in infos(records):
            vanilla[key] = rec
            order.setdefault(key, len(order))
    leads: list[Lead] = []
    new = 0
    for key, rec in infos(pfp):
        base = vanilla.get(key)
        if base is None:
            new += 1
            continue
        diffs = logic_diffs(base, rec)
        if diffs:
            leads.append(Lead(key[0], key[1], tuple(diffs), base, rec))
    leads.sort(key=lambda lead: order[(lead.topic, lead.id)])
    index = objects.build(list(zip(names or [''] * len(masters), masters)))
    return leads + object_leads(index, pfp), new


# --- the table -------------------------------------------------------------------

@dataclass(frozen=True)
class Entry:
    version: str
    type: str
    topic: str
    id: str
    core_id: str
    fingerprint: str
    verdict: str
    reason: str
    note: str
    line: int = field(default=0, compare=False)

    @property
    def key(self) -> Key:
        return (self.type, self.topic.lower(), self.id)

    @property
    def target(self) -> str:
        """The id of the core INFO the lead maps to."""
        return self.core_id or self.id

    def where(self) -> str:
        return f'line {self.line} {self.type} {self.topic}|{self.id}'

    def label(self) -> str:
        return f'{self.topic}|{self.id}' if self.type == TYPE else f'{self.type} {self.id}'

    def cells(self) -> list[str]:
        return [self.version, self.type, self.topic, self.id, self.core_id, self.fingerprint,
                self.verdict, self.reason, self.note]


def entry_problems(entry: Entry) -> list[str]:
    """Why one row is malformed, if it is."""
    out: list[str] = []
    for name in ('version', 'type', 'id', 'verdict'):
        if not getattr(entry, name):
            out.append(f'empty {name}')
    if entry.type and entry.type not in LEAD_TYPES:
        out.append(f'type {entry.type!r} is not {", ".join(sorted(LEAD_TYPES))}')
    if entry.type == TYPE and not entry.topic:
        out.append('an INFO row names its English topic')
    if entry.type in objects.TYPES and (entry.topic or entry.core_id):
        out.append('an object row leaves topic and core_id empty (ids are never renamed)')
    if not FINGERPRINT.fullmatch(entry.fingerprint):
        out.append(f'fingerprint {entry.fingerprint!r} is not 12 hex digits')
    if entry.verdict and entry.verdict not in REASONS:
        out.append(f'verdict {entry.verdict!r} is not {", ".join(REASONS)}')
    elif entry.verdict and entry.reason not in REASONS[entry.verdict]:
        allowed = [r for r in REASONS[entry.verdict] if r] or ['empty']
        out.append(f'reason {entry.reason!r} for {entry.verdict} is not {" or ".join(allowed)}')
    if entry.reason == 'other' and not entry.note:
        out.append('reason other needs a note')
    if entry.core_id == entry.id:
        out.append('core_id repeats id; leave it empty')
    return out


def parse_table(text: str, name: str = 'pfp-leads') -> tuple[list[Entry], list[str]]:
    """The table's rows and its problems: a malformed row, a key twice."""
    entries: list[Entry] = []
    problems: list[str] = []
    seen: dict[Key, int] = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        cells = line.split('\t')
        if len(cells) != len(COLUMNS):
            problems.append(f'{name} line {number}: {len(cells)} columns, not {len(COLUMNS)} '
                            f'({", ".join(COLUMNS)})')
            continue
        entry = Entry(*cells, line=number)
        problems += [f'{name} {entry.where()}: {why}' for why in entry_problems(entry)]
        if entry.key in seen:
            problems.append(f'{name} {entry.where()}: duplicate of line {seen[entry.key]}')
            continue
        seen[entry.key] = number
        entries.append(entry)
    return entries, problems


def read_table(path: Path) -> list[Entry]:
    """The table's rows; any problem is an error. A missing table is empty."""
    if not path.is_file():
        return []
    entries, problems = parse_table(path.read_text(encoding='utf-8'), str(path))
    if problems:
        raise LeadsError('\n'.join(problems))
    return entries


def render_table(entries: list[Entry], old: str) -> str:
    """The table's text: `old`'s comment header, then the rows."""
    head = [line for line in old.splitlines() if line.startswith('#')]
    if not head:
        head = ['# ' + '\t'.join(COLUMNS)]
    return '\n'.join(head + ['\t'.join(e.cells()) for e in entries]) + '\n'


# --- comparison -------------------------------------------------------------------

@dataclass
class Comparison:
    new: list[Lead] = field(default_factory=list)
    changed: list[tuple[Lead, Entry]] = field(default_factory=list)
    dropped: list[Entry] = field(default_factory=list)
    unchanged: list[tuple[Lead, Entry]] = field(default_factory=list)


def compare(leads: list[Lead], entries: list[Entry]) -> Comparison:
    """Sort the current leads and the table rows into the four buckets."""
    by_key = {e.key: e for e in entries}
    out = Comparison()
    current: set[Key] = set()
    for lead in leads:
        current.add(lead.key)
        entry = by_key.get(lead.key)
        if entry is None:
            out.new.append(lead)
        elif entry.fingerprint != lead.fingerprint:
            out.changed.append((lead, entry))
        else:
            out.unchanged.append((lead, entry))
    out.dropped = [e for e in entries if e.type in LEAD_TYPES and e.key not in current]
    return out


def second_look(entry: Entry, rows: list[gen.Row]) -> list[gen.Row]:
    """The errata rows of a log or own lead."""
    if entry.verdict not in ('log', 'own'):
        return []
    return [row for row in rows if (row.type, row.id) == (entry.type, entry.target)]


# --- import ---------------------------------------------------------------------

def one_line(text: Any) -> str:
    return ' '.join(str(text or '').split())


def reason_of(item: Record) -> str:
    """The table reason of a verified item."""
    verdict = item.get('verdict')
    if verdict == 'out':
        return str(item.get('reason') or '').strip().lower()
    if verdict == 'owner':
        words = re.findall(r'[a-z]+', str(item.get('owner_why') or item.get('reason') or '').lower())
        return words[0] if words else ''
    return ''


@dataclass
class Imported:
    entries: list[Entry]
    rows: list[str]  # new errata lines, lead pfp
    kept: int  # rows the log already holds as they are
    own: int  # leads newly marked own
    errors: list[str]


def import_items(items: list[Record], version: str, leads: list[Lead], entries: list[Entry],
                 log: list[gen.Row], core_topics: dict[str, list[str]]) -> Imported:
    """The table and the errata rows after importing verified items.

    `core_topics` holds, for an id the log must name, the Spanish topics
    core holds it in; when there are two, each row must name one of them
    as its `topic`, for the log's topic column. A row whose (id, topic, field) the log holds is
    refused, unless it is the same pfp row (a re-import)."""
    by_lead = {lead.key: lead for lead in leads}
    table = {e.key: e for e in entries}
    order = [e.key for e in entries]
    errors: list[str] = []
    rows: list[str] = []
    kept = 0
    taken: dict[tuple[str, str, str, str], gen.Row | None] = {
        (r.type, r.id, r.topic.lower(), r.field): r for r in log}
    imported: set[Key] = set()
    for item in items:
        kind = str(item.get('type') or TYPE)
        topic, iid = str(item.get('topic') or ''), str(item.get('id') or '')
        where = f'{topic}|{iid}' if kind == TYPE else f'{kind} {iid}'
        key: Key = (kind, topic.lower() if kind == TYPE else '', iid)
        lead = by_lead.get(key)
        if lead is None:
            errors.append(f'{where}: not a lead of this PfP')
            continue
        if key in imported:
            errors.append(f'{where}: two verified items')
            continue
        imported.add(key)
        verdict = str(item.get('verdict') or '')
        core_id = str(item.get('core_id') or '')
        entry = Entry(version, kind, lead.topic, iid, '' if core_id == iid else core_id,
                      lead.fingerprint, verdict, reason_of(item),
                      one_line('; '.join(str(x) for x in (item.get('group'), item.get('note'))
                                         if x)))
        errors += [f'{where}: {why}' for why in entry_problems(entry)]
        if key not in table:
            order.append(key)
        table[key] = entry
        if verdict != 'log':
            continue
        if not item.get('rows'):
            errors.append(f'{where}: a log item without rows')
        topics = core_topics.get(entry.target, []) if kind == TYPE else []
        for row in item.get('rows') or []:
            row_topic = ''
            if len(topics) > 1:
                row_topic = str(row.get('topic') or '')
                if row_topic not in topics:
                    errors.append(f'{where}: {entry.target} sits in core topics '
                                  f'{", ".join(topics)}; each row names one as its topic')
                    continue
            cells = [kind, entry.target, row_topic, str(row.get('field') or ''),
                     json.dumps(row.get('was'), ensure_ascii=False),
                     json.dumps(row.get('now'), ensure_ascii=False),
                     one_line(row.get('wrong')), one_line(row.get('evidence')), 'pfp', '']
            label = f'{where} {cells[3]}'
            if not all(cells[3:8]):
                errors.append(f'{label}: a row needs field, wrong and evidence')
                continue
            try:
                gen.parse_field(cells[3])
            except gen.ErrataError as error:
                errors.append(f'{label}: {error}')
                continue
            slot = (kind, cells[1], row_topic.lower(), cells[3])
            if slot in taken:
                old = taken[slot]
                if old is not None and old.lead == 'pfp' and old.was == row.get('was') \
                        and old.now == row.get('now'):
                    kept += 1
                else:
                    errors.append(f'{label}: the log already has a row on this field'
                                  + (f' (line {old.line})' if old is not None else ''))
                continue
            taken[slot] = None
            rows.append('\t'.join(cells))
    own = 0
    found = {(r.type, r.id) for r in log if r.lead != 'pfp'}
    for lead in leads:
        if lead.key in table or (lead.type, lead.id) not in found:
            continue
        table[lead.key] = Entry(version, lead.type, lead.topic, lead.id, '', lead.fingerprint,
                                'own', '', OWN_NOTE)
        order.append(lead.key)
        own += 1
    return Imported([table[k] for k in order], rows, kept, own, errors)


# --- inputs ---------------------------------------------------------------------

def load_pfp(path: Path) -> list[Record]:
    """PfP's records: a tes3conv dump, or the ESM dumped once into tmp/pfp,
    named by the ESM's hash."""
    if path.suffix.lower() == '.json':
        records: list[Record] = json.loads(path.read_text(encoding='utf-8'))
        return records
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    dump = tree().root / 'tmp' / 'pfp' / f'{path.stem}-{digest}.json'
    if not dump.is_file():
        dump.parent.mkdir(parents=True, exist_ok=True)
        part = dump.with_suffix('.part.json')
        part.unlink(missing_ok=True)
        subprocess.run([os.environ.get('TES3CONV', 'tes3conv'), str(path), str(part)], check=True)
        part.rename(dump)
    records = json.loads(dump.read_text(encoding='utf-8'))
    return records


def current_leads(esm: Path, layer: str | None) -> tuple[list[Lead], int]:
    from tools.tree import english
    layout = tree()
    dumps = [layout.english(m) for m in layout.masters(layer)]
    missing = [str(d) for d in dumps if not d.is_file()]
    if missing:
        raise LeadsError(f'no English dump {", ".join(missing)}; run `just align`')
    return compute([english.load(d) for d in dumps], load_pfp(esm), layout.masters(layer))


def log_rows(layer: str | None) -> list[gen.Row]:
    layout = tree()
    return gen.read(layout.path(layer, 'errata')) if layout.has(layer, 'errata') else []


def core_places(layer: str | None, ids: set[str]) -> dict[str, list[tuple[str, str]]]:
    """Each id's live core INFOs as (Spanish topic, plugin), in load order."""
    found = gen.find(tree().plugin_dirs(layer), ids)
    return {i: [(str(h.topic.get('id')), h.directory.name) for h in hits]
            for i, hits in found.items()}


def twins(layer: str | None) -> set[str]:
    layout = tree()
    if not layout.has(layer, 'player-sex-pairs'):
        return set()
    return {line.split('\t')[1]
            for line in layout.path(layer, 'player-sex-pairs').read_text(encoding='utf-8')
            .splitlines() if line.strip() and not line.startswith('#')}


def shown(rec: Record) -> Record:
    out = {k: rec.get(k) for k in SHOWN if rec.get(k) not in (None, '', [], {})}
    out['filters'] = rec.get('filters', [])
    return out


def item(lead: Lead, places: list[tuple[str, str]], split: set[str]) -> Record:
    """One review item, in the format of the mining brief
    (docs/briefs/20261023-pfp-mining-brief.md)."""
    return {
        'topic': lead.topic, 'id': lead.id,
        'english': lead.vanilla.get('text', ''),
        'pfp_text_changed': lead.vanilla.get('text') != lead.pfp.get('text'),
        'core': [{'topic': t, 'plugin': p} for t, p in places],
        'split_by_player_sex': lead.id in split,
        'changed_fields': [d[0] for d in lead.diffs],
        'vanilla': shown(lead.vanilla), 'pfp': shown(lead.pfp),
    }


def short(value: Any, width: int = 160) -> Any:
    """`value`, or its JSON cut to `width` characters when longer."""
    text = json.dumps(value, ensure_ascii=False)
    return value if len(text) <= width else text[:width - 3] + '...'


# A record flag only the editor reads (references/openmw f4bec414: only
# apps/opencs and apps/esmtool read it), so its change is noise.
EDITOR_FLAGS: frozenset[str] = frozenset({'BLOCKED'})


def others(lead: Lead) -> list[Diff]:
    """PfP's other changes to an object record: every leaf change outside
    the lead's fields, text and editor-only flags. A list that changed
    as a whole (an inventory, a spell list) is one diff, of the items
    only vanilla has and those only PfP has."""
    covered = {d[0] for d in lead.diffs}
    bits = {objects.path_text(p): set(b) for p, (b, _o) in objects.BITS.get(lead.type, {}).items()}
    out: list[Diff] = []
    raw: list[Diff] = []
    leaves(lead.vanilla, lead.pfp, '', raw)
    for path, a, b in raw:
        if top(path) in TEXT or path in covered \
                or any(path.startswith(c + '.') or path.startswith(c + '[') for c in covered):
            continue
        if isinstance(a, str) and isinstance(b, str) and (path in bits or path == 'flags'):
            ignored = bits.get(path, set()) | (EDITOR_FLAGS if path == 'flags' else set())
            a = ' | '.join(t for t in objects.tokens(a) if t not in ignored)
            b = ' | '.join(t for t in objects.tokens(b) if t not in ignored)
            if set(a.split(' | ')) == set(b.split(' | ')):
                continue
        elif FIELD_PATH.fullmatch(path) and objects.allowed(lead.type, gen.parse_field(path)):
            continue  # a change the engine ignores (`object_diffs`)
        if isinstance(a, list) and isinstance(b, list):
            a, b = [x for x in a if x not in b], [x for x in b if x not in a]
            path += ' (only in each)'
        out.append((path, a, b))
    return sorted(out, key=lambda d: d[0])


def object_item(lead: Lead, core: tuple[str, str] | None) -> Record:
    """One object review item, in the format of the objects brief
    (docs/briefs/20261023-pfp-objects-brief.md)."""
    rest = others(lead)
    return {
        'type': lead.type, 'id': lead.id, 'master': lead.master,
        'english_name': lead.vanilla.get('name', ''),
        'core_name': core[0] if core else None, 'core_plugin': core[1] if core else None,
        'changed': [{'field': p, 'vanilla': a, 'pfp': b} for p, a, b in lead.diffs],
        'unknown_ids': list(lead.unknown),
        'record': {k: plain(objects.get_at(lead.vanilla, gen.parse_field(k)))
                   for k in CONTEXT[lead.type]},
        'other_pfp_changes': [{'field': p, 'vanilla': short(a), 'pfp': short(b)}
                              for p, a, b in rest[:OTHERS]],
        'other_pfp_changes_left_out': max(0, len(rest) - OTHERS),
    }


def save_chunks(out: Path, prefix: str, items: list[Record], size: int) -> int:
    """Write `items` as chunks of `size`; the chunk count."""
    out.mkdir(parents=True, exist_ok=True)
    count = 0
    for start in range(0, len(items), size):
        (out / f'{prefix}.{count:03d}.json').write_text(
            json.dumps(items[start:start + size], ensure_ascii=False, indent=1),
            encoding='utf-8')
        count += 1
    return count


def write_chunks(out: Path, leads: list[Lead], layer: str | None) -> int:
    """Write review chunks of dialogue `leads`, CHUNK items each; the chunk
    count."""
    places = core_places(layer, {lead.id for lead in leads})
    split = twins(layer)
    return save_chunks(out, 'pfp', [item(lead, places.get(lead.id, []), split)
                                     for lead in leads], CHUNK)


def write_object_chunks(out: Path, leads: list[Lead], layer: str | None) -> int:
    """Write review chunks of object `leads`, OBJECT_CHUNK items each,
    with core's Spanish name of each record; the chunk count."""
    found = gen.find_objects(tree().plugin_dirs(layer), {(lead.type, lead.id) for lead in leads})
    items: list[Record] = []
    for lead in leads:
        hits = found.get((lead.type, lead.id)) or []
        core = (str(hits[-1].rec.get('name') or ''), hits[-1].directory.name) if hits else None
        items.append(object_item(lead, core))
    return save_chunks(out, 'objects', items, OBJECT_CHUNK)


# --- commands -------------------------------------------------------------------

def diff(esm: Path, version: str, chunks: Path | None, layer: str | None,
         object_chunks: Path | None = None) -> int:
    layout = tree()
    leads, new_records = current_leads(esm, layer)
    entries = read_table(layout.place(layer, 'pfp-leads'))
    rows = log_rows(layer)
    result = compare(leads, entries)
    label = f'PfP {version}' if version else 'PfP'
    counts = ', '.join(f'{sum(1 for lead in leads if lead.type == kind)} {kind}'
                       for kind in sorted({lead.type for lead in leads}))
    print(f'pfp-leads: {label}: {len(leads)} leads ({counts}; {new_records} new INFOs skipped); '
          f'{len(result.new)} new, {len(result.changed)} changed, {len(result.dropped)} dropped, '
          f'{len(result.unchanged)} unchanged')

    def look(entry: Entry) -> None:
        for row in second_look(entry, rows):
            print(f'    second look: errata {row.where()}')

    if result.new:
        print('new:')
        for lead in result.new:
            print(f'  {lead.label()} {lead.fingerprint}')
    if result.changed:
        print('changed:')
        for lead, entry in result.changed:
            print(f'  {lead.label()} {entry.fingerprint} -> {lead.fingerprint} '
                  f'({entry.verdict} at {entry.version})')
            look(entry)
    if result.dropped:
        print('dropped:')
        for entry in result.dropped:
            print(f'  {entry.label()} ({entry.verdict} at {entry.version})')
            look(entry)
    # A new lead the log fixes on its own is not reviewed: import marks it own.
    found = {(r.type, r.id) for r in rows if r.lead != 'pfp'}
    review = [lead for lead in result.new if (lead.type, lead.id) not in found] \
        + [lead for lead, _entry in result.changed]
    for out, kinds, write in ((chunks, {TYPE}, write_chunks),
                              (object_chunks, objects.TYPES, write_object_chunks)):
        if out is None:
            continue
        picked = [lead for lead in review if lead.type in kinds]
        count = write(out, picked, layer)
        by_type = ', '.join(f'{sum(1 for lead in picked if lead.type == kind)} {kind}'
                            for kind in sorted({lead.type for lead in picked}))
        print(f'pfp-leads: {len(picked)} items ({by_type or "none"}) in {count} chunks -> {out}')
    return 0


def run_import(esm: Path, version: str, files: list[Path], layer: str | None) -> int:
    layout = tree()
    leads, _new = current_leads(esm, layer)
    place = layout.place(layer, 'pfp-leads')
    entries = read_table(place)
    log_path = layout.path(layer, 'errata')
    rows = gen.read(log_path)
    items: list[Record] = []
    for path in files:
        items += json.loads(path.read_text(encoding='utf-8'))
    targets = {str(i.get('core_id') or i.get('id')) for i in items
               if i.get('verdict') == 'log' and str(i.get('type') or TYPE) == TYPE}
    places = core_places(layer, targets)
    core_topics = {i: sorted({t for t, _p in p}) for i, p in places.items()}
    for target in sorted(targets):
        if not places.get(target):
            print(f'pfp-leads: warning: {target} is no live core INFO', file=sys.stderr)
    done = import_items(items, version, leads, entries, rows, core_topics)
    for error in done.errors:
        print(f'pfp-leads: {error}', file=sys.stderr)
    if done.errors:
        print(f'pfp-leads: {len(done.errors)} errors; nothing written', file=sys.stderr)
        return 1
    old = place.read_text(encoding='utf-8') if place.is_file() else ''
    place.write_text(render_table(done.entries, old), encoding='utf-8')
    if done.rows:
        text = log_path.read_text(encoding='utf-8')
        sep = '' if text.endswith('\n') else '\n'
        log_path.write_text(text + sep + ''.join(r + '\n' for r in done.rows), encoding='utf-8')
    print(f'pfp-leads: {len(items)} items -> {len(done.entries)} table rows; '
          f'{len(done.rows)} errata rows added, {done.kept} already logged, '
          f'{done.own} marked own')
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    d = sub.add_parser('diff', help='compare the current leads with the table')
    d.add_argument('--esm', type=Path, required=True, help='the PfP ESM or its tes3conv dump')
    d.add_argument('--version', default='', help='the PfP version, for the report')
    d.add_argument('--chunks', type=Path,
                   help='write review chunks of new and changed dialogue leads')
    d.add_argument('--object-chunks', type=Path,
                   help='write review chunks of new and changed Npc, Creature and Spell leads')
    i = sub.add_parser('import', help='import verified review items')
    i.add_argument('--esm', type=Path, required=True, help='the PfP ESM or its tes3conv dump')
    i.add_argument('--version', required=True, help='the PfP version the items judged')
    i.add_argument('files', type=Path, nargs='+', help='verified review files')
    for p in (d, i):
        p.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    layer = tree().layer(args.layer).id
    try:
        if args.command == 'diff':
            return diff(args.esm, args.version, args.chunks, layer, args.object_chunks)
        return run_import(args.esm, args.version, args.files, layer)
    except (LeadsError, gen.ErrataError) as error:
        print(f'pfp-leads: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
