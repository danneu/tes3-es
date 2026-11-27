"""A mod layer's re-pin, judged against the outgoing English (plan/261126-1044/D12).

`python3 -m tools.mods.source pin` lands here when the layer already has a
pin. A fingerprint cannot give back the words it was taken from, so before
the new pin is written `compare` reads every visible string
(tools/mods/store.py#strings) of the outgoing source and of the new file,
and sorts the differences:

  changed  one record's field whose English differs, or a script's one
           literal the new file replaces with one other; where more than
           one is gone or new, each is added or removed;
  added    a string only the new file has;
  removed  a string only the outgoing file has.

Each changed or removed string carries the Spanish the outgoing build gives
it and the short reason why (tools/mods/strings.py#REASONS), from a fresh
generator run on the outgoing pin, so the Spanish is the store's as it
stands. A string's outgoing English that a removed or changed record
leaves, and an added or changed record now says, in the same field of a
record of the same type, is a move candidate (`Entry`); it is `unique`
only when one record of each file says it. A shared string alone cannot
identify a move, so nothing is carried: `batch extract` shows the
candidate on the new side's item (`Evidence.item`), a unique one with
the source's Spanish and outgoing record, and a writer who has read both
records' context may reuse that Spanish. An ambiguous candidate shows
no Spanish, so no record acquires another's by its English alone.

The report is `report_path`, under `tmp/` and out of git, since it holds
the mod's English (tools/mods/source.py). A re-pin never deletes one, and
`evidence` walks the chain of reports back from the current pin, so a
string keeps the evidence of the re-pin that last changed it until its own
Spanish translates it again (a string that takes its parent's Spanish keeps
it, as nothing of its own ever translates it). A stale own field takes the
English its Spanish translates, by its fingerprint, from any report; a
string changed again before anyone translated it takes the Spanish of the
last outgoing English that had one.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from typing import Any

from tools.layout import Tree
from tools.mods import store as mod_store
from tools.mods.source import FINGERPRINT, Pin, Record, fingerprint

CHANGED = 'changed'
ADDED = 'added'
REMOVED = 'removed'
Place = tuple[str, str]           # (pin record key, field)


@dataclass(frozen=True)
class Entry:
    """One string a re-pin adds, removes or changes. `spanish` and `status`
    are the outgoing build's for the outgoing string. `moved_from` are the
    removed or changed records whose outgoing English is this entry's new
    English, in the same field of a record of the same type; `moved_to`
    the added or changed records whose new English is this entry's
    outgoing English. A move is `unique` when its English is on one such
    record of the outgoing file and one of the new, unchanged ones counted;
    `context` is a move source's outgoing record without its text
    (tools/mods/batch.py#context_of)."""
    change: str
    record: str
    field: str
    english_old: str | None
    english_new: str | None
    spanish: str | None = None
    status: str | None = None
    moved_from: tuple[str, ...] = ()
    moved_to: tuple[str, ...] = ()
    unique_from: bool = False
    unique_to: bool = False
    context: dict[str, Any] | None = None


def record_type(record: str) -> str:
    return record.split(':', 1)[0]


def places(records: list[Record]) -> dict[Place, list[str]]:
    """Each record's field -> its English, in file order; a script's
    literal field holds its distinct literals in their order."""
    out: dict[Place, list[str]] = {}
    for found in mod_store.strings(records):
        out.setdefault((found.record, found.field), []).append(found.english)
    return out


Spanish = dict[tuple[str, str, str], tuple[str, str]]


def outgoing_spanish(resolved: list[Any]) -> Spanish:
    """(pin record key, field, English) -> (Spanish, short reason) of the
    outgoing build's strings (`generate.Resolved`); a line's own row comes
    before its sex copies'."""
    from tools.mods import strings as mod_strings
    out: Spanish = {}
    for item in sorted(resolved, key=lambda r: bool(r.where.twin_of)):
        out.setdefault((item.where.record, item.field, item.english),
                       (item.spanish, mod_strings.REASONS.get(item.status, item.status)))
    return out


def compare(old: list[Record], new: list[Record], spanish: Spanish) -> list[Entry]:
    """The strings that differ between the outgoing records and the new
    ones, outgoing order first, with the outgoing Spanish and the move
    candidates."""
    before, after = places(old), places(new)
    found: list[Entry] = []

    def said(record: str, name: str, english: str) -> tuple[str | None, str | None]:
        hit = spanish.get((record, name, english))
        return (hit[0], hit[1]) if hit else (None, None)

    for place in list(before) + [p for p in after if p not in before]:
        record, name = place
        was, now = before.get(place, []), after.get(place, [])
        gone = [text for text in was if text not in now]
        come = [text for text in now if text not in was]
        if len(gone) == 1 and len(come) == 1:
            found.append(Entry(CHANGED, record, name, gone[0], come[0], *said(record, name, gone[0])))
            continue
        found += [Entry(REMOVED, record, name, text, None, *said(record, name, text))
                  for text in gone]
        found += [Entry(ADDED, record, name, None, text) for text in come]
    return with_moves(found, before, after, old)


Said = tuple[str, str, str]       # (record type, field, English)


def occurrences(found: dict[Place, list[str]]) -> dict[Said, int]:
    """How many records of a file say each English in each field."""
    out: dict[Said, int] = {}
    for (record, name), texts in found.items():
        for text in texts:
            out[(record_type(record), name, text)] = out.get((record_type(record), name, text), 0) + 1
    return out


def with_moves(entries: list[Entry], before: dict[Place, list[str]],
               after: dict[Place, list[str]], old: list[Record]) -> list[Entry]:
    """Each entry with its move candidates, and each move source with its
    outgoing record's context."""
    from tools.mods.batch import context_of
    from tools.mods.source import keyed

    def said(entry: Entry, text: str | None) -> Said:
        return (record_type(entry.record), entry.field, str(text))
    targets: dict[Said, list[str]] = {}     # added or changed to the English
    sources: dict[Said, list[str]] = {}     # removed or changed from it
    for entry in entries:
        if entry.english_new is not None:
            targets.setdefault(said(entry, entry.english_new), []).append(entry.record)
        if entry.english_old is not None:
            sources.setdefault(said(entry, entry.english_old), []).append(entry.record)
    was, now = occurrences(before), occurrences(after)
    records = dict(keyed(old))
    out: list[Entry] = []
    for entry in entries:
        moved_from: tuple[str, ...] = ()
        moved_to: tuple[str, ...] = ()
        if entry.english_new is not None:
            key = said(entry, entry.english_new)
            moved_from = tuple(r for r in sources.get(key, []) if r != entry.record)
        if entry.english_old is not None:
            key = said(entry, entry.english_old)
            moved_to = tuple(r for r in targets.get(key, []) if r != entry.record)

        def unique(text: str | None) -> bool:
            key = said(entry, text)
            return was.get(key, 0) == 1 and now.get(key, 0) == 1
        out.append(Entry(**{
            **asdict(entry), 'moved_from': moved_from, 'moved_to': moved_to,
            'unique_from': bool(moved_from) and unique(entry.english_new),
            'unique_to': bool(moved_to) and unique(entry.english_old),
            'context': context_of(records.get(entry.record)) if moved_to else None}))
    return out


# --- the report -----------------------------------------------------------------------

def report_dir(layout: Tree, layer: str) -> Path:
    return layout.tmp(layer) / 'repin'


def report_path(layout: Tree, layer: str, old: Pin, new: Pin) -> Path:
    """The report of a re-pin from `old` to `new`, named by both sha256s."""
    return report_dir(layout, layer) / f'{old.sha256[:FINGERPRINT]}-{new.sha256[:FINGERPRINT]}.json'


def side(pin: Pin) -> dict[str, str]:
    return {'file': pin.file, 'version': pin.version, 'sha256': pin.sha256}


def write_report(path: Path, layer: str, old: Pin, new: Pin, entries: list[Entry]) -> None:
    data = {'layer': layer, 'from': side(old), 'to': side(new),
            'strings': [{**asdict(e), 'moved_from': list(e.moved_from),
                         'moved_to': list(e.moved_to)} for e in entries]}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


def counts(entries: list[Entry]) -> str:
    moved = [e for e in entries if e.moved_from]
    unique = sum(1 for e in moved if e.unique_from)
    return (f'{sum(e.change == CHANGED for e in entries)} changed, '
            f'{sum(e.change == ADDED for e in entries)} added, '
            f'{sum(e.change == REMOVED for e in entries)} removed; move candidates: '
            f'{unique} unique, {len(moved) - unique} ambiguous')


def lines(entries: list[Entry]) -> list[str]:
    """The report as text: a changed string's outgoing English, Spanish and
    new English, a removed one's outgoing English and Spanish, and each
    added or removed string's moves."""
    out: list[str] = []
    for e in entries:
        head = f'{e.change} {e.record} {e.field}'
        for word, moves, unique in (('moved from', e.moved_from, e.unique_from),
                                    ('moved to', e.moved_to, e.unique_to)):
            if moves:
                head += f'; {word} ' + ', '.join(moves) + ('' if unique else ' (ambiguous)')
        out.append(head)
        if e.change == ADDED:
            out.append(f'  now {e.english_new!r}')
        if e.change == REMOVED:
            out += [f'  was {e.english_old!r}',
                    f'  es  {e.spanish!r} ({e.status})' if e.status else '  es  (none)']
        if e.change == CHANGED:
            out += [f'  was {e.english_old!r}',
                    f'  es  {e.spanish!r} ({e.status})' if e.status else '  es  (none)',
                    f'  now {e.english_new!r}']
    return out


# --- the evidence a batch item carries ----------------------------------------------

Found = tuple[str, Entry]        # (the outgoing version, the entry)


@dataclass
class Evidence:
    """What the re-pin reports say of a layer's strings. `current` and
    `sources` walk the chain of reports back from the current pin (each
    report's `from` is the one before's `to`), newest first: an entry by
    (record, field, new English), and a removed or changed one by (record,
    field, outgoing English). `translated` holds every report's changed
    strings by (record, field, the outgoing English's fingerprint), so a
    stale own string finds its English when the chain is broken."""
    current: dict[tuple[str, str, str], Found] = field(default_factory=dict)
    sources: dict[tuple[str, str, str], Found] = field(default_factory=dict)
    translated: dict[tuple[str, str, str], Found] = field(default_factory=dict)

    def item(self, record: str, name: str, english: str, own: mod_store.Own | None,
             reviewed: bool) -> dict[str, Any] | None:
        """The `repin` object of a batch item for this string, or None for
        one with no evidence or one its own Spanish already translates
        (`reviewed`): `from` the outgoing version; `en_old`, `es_old` and
        `status_old` of a changed one; and `moved_from` of one a move may
        have brought: the candidate records, `unique`, and only for a
        unique one the source's Spanish, its reason and its outgoing
        record's context."""
        if reviewed:
            return None
        out: dict[str, Any] = {}
        hit = self.current.get((record, name, english))
        old = (self.translated.get((record, name, own.english))
               if own is not None and not name.endswith(mod_store.LITERAL) else None)
        if old is not None:
            # The fingerprint names the very English its Spanish translates.
            out = {'from': old[0], 'en_old': old[1].english_old, 'es_old': own.spanish,
                   'status_old': 'own'} if own is not None else {}
        elif hit is not None and hit[1].change == CHANGED:
            version, entry = hit
            # A string changed again before anyone translated it: the
            # Spanish is that of the last outgoing English that had one.
            seen = {entry.english_old}
            while not entry.spanish:
                back = self.current.get((record, name, str(entry.english_old)))
                if back is None or back[1].change != CHANGED or back[1].english_old in seen:
                    break
                version, entry = back
                seen.add(entry.english_old)
            out = {'from': version, 'en_old': entry.english_old, 'es_old': entry.spanish,
                   'status_old': entry.status}
        if hit is not None and hit[1].moved_from:
            entry = hit[1]
            moved: dict[str, Any] = {'records': list(entry.moved_from),
                                     'unique': entry.unique_from}
            gone = self.sources.get((entry.moved_from[0], name, english))
            if entry.unique_from and gone is not None:
                moved.update(es=gone[1].spanish, status=gone[1].status,
                             context=gone[1].context)
            out.setdefault('from', hit[0])
            out['moved_from'] = moved
        return out or None


def entries_of(data: dict[str, Any]) -> list[Entry]:
    return [Entry(**{**row, 'moved_from': tuple(row.get('moved_from') or ()),
                     'moved_to': tuple(row.get('moved_to') or ())})
            for row in data.get('strings') or []]


def evidence(layout: Tree, layer: str, pin: Pin) -> Evidence:
    """The layer's re-pin reports, read; a layer never re-pinned has none."""
    found = Evidence()
    home = report_dir(layout, layer)
    reports: list[dict[str, Any]] = []
    for path in sorted(home.glob('*.json')) if home.is_dir() else []:
        try:
            reports.append(json.loads(path.read_text(encoding='utf-8')))
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f'{path}: not a re-pin report ({error})') from error
    by_to = {str((data.get('to') or {}).get('sha256')): data for data in reports}
    chain: list[dict[str, Any]] = []
    sha = pin.sha256
    while sha in by_to and by_to[sha] not in chain:
        chain.append(by_to[sha])
        sha = str((by_to[sha].get('from') or {}).get('sha256'))
    for data in chain + [d for d in reports if d not in chain]:
        version = str((data.get('from') or {}).get('version', ''))
        linked = data in chain
        for entry in entries_of(data):
            if entry.change == CHANGED and entry.english_old is not None:
                found.translated.setdefault(
                    (entry.record, entry.field, fingerprint(entry.english_old)), (version, entry))
            if not linked:
                continue
            if entry.english_new is not None:
                found.current.setdefault((entry.record, entry.field, entry.english_new),
                                         (version, entry))
            if entry.english_old is not None:
                found.sources.setdefault((entry.record, entry.field, entry.english_old),
                                         (version, entry))
    return found
