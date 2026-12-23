"""A mod layer's own Spanish: sparse tes3conv records under its `plugins` part.

Plan D2 of docs/plans/20261023-pfp-replacement-layer.md. A mod layer's
plugin takes each visible string from core (its parent) unless the layer
owns it; what it owns lives here, one JSON file per record type
(`<Type>.json`), as a list of records in tes3conv's shape cut down to:

  identity   the fields that name the record the plugin emits: `type` and
             `id` (`effect_id`, `skill_id` where tes3conv uses them), core's
             ids and topics after the renames, the mod's own id for a record
             core lacks. `Dialogue.json` holds each Dialogue record (`id`,
             `dialogue_type`) followed by its INFOs (`id`), as tes3conv
             orders them; the header is the record `{"type": "Header"}`.
  fields     the text fields the layer owns, named and shaped as tes3conv
             has them (`name`, `text`, `value` of a GameSetting, an owned
             item of `rank_names` with the others null).
  _english   field -> the fingerprint of the mod's English that the field
             translates (tools/mods/source.py#fingerprint). A field whose
             English moved on a re-pin is stale. A copy core makes to split
             a line by sex (a female twin, a speaker-sex copy) has no English
             of its own: its record goes by its own id, and its fingerprint
             is the mod's English of the line it copies
             (tools/mods/generate.py#Generator.info).
  literals   field (`text` of a Script, `script_text` of an INFO) -> {the
             mod's English literal: our Spanish literal}. The script itself
             stays the mod's, so nothing of its code is copied here; the
             English literal is its own key, so a literal the mod no longer
             has names nothing.
  _note      why the Spanish is what it is, when that is not obvious.

The generator (tools/mods/generate.py#Texts) resolves each visible string:
an own entry whose English matches; else core's partner while its English
equals the mod's; else, when the two differ only in format (`format_only`),
core's partner once the layer's format-reviewed keep file lists the
string; else the string is refused. `mod-coverage` reports a stale entry, an
entry that names nothing, and a review row that names nothing.

Usage: python3 -m tools.mods.store normalize --layer ID   (rewrites the
files in the store's canonical order and form)
"""
from __future__ import annotations

import argparse
from collections.abc import Iterator
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import sys
from typing import Any

from tools.layout import Tree, tree
from tools.mods.merge import flat_key, fold
from tools.mods.source import fingerprint, keyed
from tools.tree import align, keeps
from tools.tree.literals import script_literals

Record = dict[str, Any]
Key = tuple[str, ...]

ENGLISH = '_english'
LITERALS = 'literals'
NOTE = '_note'
# The field of a script's and a result script's visible literals, and the
# suffix a literal string's field carries (`text:literal`).
LITERAL_FIELDS: dict[str, str] = {'Script': 'text', 'DialogueInfo': 'script_text'}
LITERAL = ':literal'
# The fields that name a record, by type; any other type is named by `id`.
IDENTITY: dict[str, tuple[str, ...]] = {
    'Header': ('type',), 'Dialogue': ('type', 'id', 'dialogue_type'),
    'MagicEffect': ('type', 'effect_id'), 'Skill': ('type', 'skill_id')}
# The columns of the format-reviewed keep file (tools/tree/keeps.py).
REVIEWED_COLUMNS: tuple[str, ...] = ('record', 'field', 'english', 'note')


class StoreError(ValueError):
    """The store cannot be read."""


# --- strings ---------------------------------------------------------------------

@dataclass(frozen=True)
class String:
    """One visible string of a source record: `record` is its pin key
    (tools/mods/source.py#record_key), `field` an align field name or
    `<field>:literal` for one distinct visible literal of a script."""
    record: str
    field: str
    english: str


def text_fields(rec: Record) -> list[tuple[str, str]]:
    """(field, text) of a record's visible text fields, empty ones included:
    the header's description and align's fields."""
    kind = str(rec.get('type'))
    out: list[tuple[str, str]] = []
    if kind in ('Header', 'TES3'):
        out.append(('description', str(rec.get('description') or '')))
    out += [(name, str(text or '')) for name, text in align.texts(rec)]
    return out


def record_strings(rec: Record, key: str) -> list[String]:
    """The visible strings of one record, each distinct literal once; an
    empty string shows nothing and needs no Spanish."""
    kind = str(rec.get('type'))
    if 'DELETED' in str(rec.get('flags', '')):
        return []
    out = [String(key, name, text) for name, text in text_fields(rec) if text]
    if kind in LITERAL_FIELDS:
        name = LITERAL_FIELDS[kind]
        for literal in dict.fromkeys(script_literals(str(rec.get(name) or ''))):
            if literal:
                out.append(String(key, name + LITERAL, literal))
    return out


def strings(records: list[Record]) -> list[String]:
    """Every visible string of a source, in record order."""
    return [s for key, rec in keyed(records) for s in record_strings(rec, key)]


# Letters and digits; everything else separates words. An apostrophe is
# dropped first, so "dont" and "don't" are one word.
WORD = re.compile(r'[^\W_]+')
APOSTROPHES = re.compile("['’]")


def words(text: str) -> list[str]:
    """The words of a text for `format_only`: maximal runs of letters and
    digits after dropping apostrophes, case-folded."""
    return [word.casefold() for word in WORD.findall(APOSTROPHES.sub('', text))]


def format_only(a: str, b: str) -> bool:
    """Whether two different texts differ only in whitespace, punctuation
    and case (plan D3): the same `words` in the same order. A case change
    that matters ("temple" to "Temple") is the format review's to catch."""
    return a != b and words(a) == words(b)


def kind_of(rtype: str, name: str) -> str:
    """The class of a string for counts and batch selection: `literal` (a
    script's or result script's), `name`, `description`, `book` (a Book's
    text), `setting` (a GameSetting), `rank` (a Faction rank name), `line`
    (an INFO's text), else the field name."""
    if name.endswith(LITERAL):
        return 'literal'
    base = re.sub(r'\[\d+\]$', '', name)
    if rtype == 'Book' and base == 'text':
        return 'book'
    if rtype == 'GameSetting':
        return 'setting'
    if base == 'rank_names':
        return 'rank'
    if rtype == 'DialogueInfo' and base == 'text':
        return 'line'
    return base


# --- fields ----------------------------------------------------------------------

INDEXED = re.compile(r'(\w+)\[(\d+)\]')


def get_field(rec: Record, name: str) -> str:
    """A text field as align names it: `name` or `rank_names[3]`; a null or
    missing one is empty."""
    found = INDEXED.fullmatch(name)
    if found:
        items = rec.get(found.group(1)) or []
        index = int(found.group(2))
        item = items[index] if index < len(items) else None
        return str(item) if item is not None else ''
    value = rec.get(name)
    if isinstance(value, dict):  # a GameSetting's value
        return str(value.get('data') or '')
    return str(value) if value is not None else ''


def set_field(rec: Record, name: str, text: str, like: Record | None = None) -> None:
    """Set a text field; `like` is the record whose shape a missing field
    takes (a GameSetting's value type, a rank list's length)."""
    found = INDEXED.fullmatch(name)
    if found:
        items = rec.setdefault(found.group(1), [])
        index = int(found.group(2))
        while len(items) <= index:
            items.append(None)
        items[index] = text
    elif isinstance(rec.get(name), dict) or isinstance((like or {}).get(name), dict):
        value = rec.get(name) or {'type': ((like or {}).get(name) or {}).get('type', 'String')}
        value['data'] = text
        rec[name] = value
    else:
        rec[name] = text


# --- the store --------------------------------------------------------------------

@dataclass(frozen=True)
class Own:
    """One owned field or literal: `english` is the fingerprint of the
    mod's English for a field, the English literal itself for a literal."""
    key: Key
    field: str
    english: str
    spanish: str
    where: str       # the file and record, for messages


def store_key(rec: Record, topic: str) -> Key:
    """The key of a store record, as tools/mods/generate.py#emitted_key
    keys what the plugin emits."""
    kind = str(rec.get('type'))
    if kind == 'Header':
        return ('Header',)
    if kind == 'Dialogue':
        return ('Dialogue', fold(rec.get('id')))
    if kind == 'DialogueInfo':
        return ('DialogueInfo', fold(topic), fold(rec.get('id')))
    found = flat_key(rec)
    if found is None:
        raise StoreError(f'a {kind} record cannot be in a store')
    return found


def show_key(key: Key) -> str:
    return ':'.join(key)


@dataclass
class Store:
    """A mod layer's own records, read and checked."""
    home: Path
    records: list[tuple[Path, str, Record]] = field(default_factory=list)  # path, topic, rec
    fields: dict[tuple[Key, str], Own] = field(default_factory=dict)
    literals: dict[tuple[Key, str], dict[str, Own]] = field(default_factory=dict)
    notes: dict[Key, str] = field(default_factory=dict)

    def field(self, key: Key, name: str) -> Own | None:
        return self.fields.get((key, name))

    def literal(self, key: Key, name: str, english: str) -> Own | None:
        return self.literals.get((key, name), {}).get(english)

    def owner(self, key: Key, name: str, english: str) -> Own | None:
        """The entry whose Spanish translates `english` in the string
        `name` of `key`, a field or a `<field>:literal`; a stale one is none."""
        if name.endswith(LITERAL):
            return self.literal(key, name.removesuffix(LITERAL), english)
        found = self.field(key, name)
        return found if found is not None and found.english == fingerprint(english) else None

    def owned(self) -> Iterator[Own]:
        yield from self.fields.values()
        for found in self.literals.values():
            yield from found.values()


def drop(rec: Record, own: Own) -> None:
    """Take the owned string `own` out of its store record `rec`."""
    if own.field.endswith(LITERAL):
        # A record has one literal field (LITERAL_FIELDS).
        pairs = rec[LITERALS][own.field.removesuffix(LITERAL)]
        pairs.pop(own.english)
        if not pairs:
            rec.pop(LITERALS)
        return
    found = INDEXED.fullmatch(own.field)
    if found:
        items = rec[found.group(1)]
        items[int(found.group(2))] = None
        if not any(items):
            rec.pop(found.group(1))
    else:
        rec.pop(own.field)
    rec[ENGLISH].pop(own.field)
    if not rec[ENGLISH]:
        rec.pop(ENGLISH)


def check_record(rec: Record, where: str) -> None:
    """A store record holds its identity, the fields `_english` names and
    the literals, nothing else; every owned string is nonempty."""
    kind = str(rec.get('type'))
    identity = IDENTITY.get(kind, ('type', 'id'))
    for name in identity:
        if not isinstance(rec.get(name), str) or not rec[name]:
            raise StoreError(f'{where}: needs a nonempty {name}')
    if kind == 'Dialogue':
        if set(rec) != set(identity):
            raise StoreError(f'{where}: a Dialogue record holds only {", ".join(identity)}')
        return
    english = rec.get(ENGLISH, {})
    literals = rec.get(LITERALS, {})
    if not isinstance(english, dict) or not isinstance(literals, dict):
        raise StoreError(f'{where}: {ENGLISH} and {LITERALS} are objects')
    if not english and not literals:
        raise StoreError(f'{where}: owns nothing (no {ENGLISH} and no {LITERALS})')
    allowed = set(align.FIELDS.get(kind, ('', []))[1]) | (
        {'description'} if kind == 'Header' else set())
    owned_bases: set[str] = set()
    for name, digest in english.items():
        base = INDEXED.sub(r'\1', name)
        if base not in allowed:
            raise StoreError(f'{where}: {name} is no text field of a {kind}')
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{16}', digest):
            raise StoreError(f'{where}: {ENGLISH}.{name} must be a 16-digit fingerprint')
        if not get_field(rec, name):
            raise StoreError(f'{where}: {name} is listed in {ENGLISH} but empty')
        owned_bases.add(base)
    for name, pairs in literals.items():
        if LITERAL_FIELDS.get(kind) != name:
            raise StoreError(f'{where}: a {kind} has no literals in {name}')
        if not isinstance(pairs, dict) or not pairs or not all(
                isinstance(a, str) and a and isinstance(b, str) and b for a, b in pairs.items()):
            raise StoreError(f'{where}: {LITERALS}.{name} maps nonempty English literals '
                             'to nonempty Spanish')
    note = rec.get(NOTE)
    if note is not None and (not isinstance(note, str) or not note.strip()):
        raise StoreError(f'{where}: {NOTE} must be nonempty text')
    extra = set(rec) - set(identity) - {ENGLISH, LITERALS, NOTE} - owned_bases
    if extra:
        raise StoreError(f'{where}: unowned keys {sorted(extra)}; a store record holds its '
                         f'identity, the fields {ENGLISH} names, {LITERALS} and {NOTE}')
    for base in owned_bases:
        value = rec.get(base)
        if isinstance(value, list):
            unlisted = [f'{base}[{n}]' for n, item in enumerate(value)
                        if item is not None and f'{base}[{n}]' not in english]
            if unlisted:
                raise StoreError(f'{where}: {", ".join(unlisted)} not listed in {ENGLISH}')


def home(layout: Tree, layer: str) -> Path:
    """Where a mod layer's store lives: its `plugins` part."""
    if layout.layer(layer).mod is None:
        raise StoreError(f'layer {layer} is no mod layer')
    return layout.place(layer, 'plugins')


def file_for(kind: str) -> str:
    return f'{"Dialogue" if kind in ("Dialogue", "DialogueInfo") else kind}.json'


def read(layout: Tree, layer: str) -> Store:
    """The layer's store; an absent folder is an empty store. A bad record,
    a record in the wrong file or a key twice is an error."""
    found = Store(home(layout, layer))
    if not found.home.is_dir():
        return found
    seen: dict[Key, str] = {}
    for path in sorted(found.home.glob('*.json')):
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError) as error:
            raise StoreError(f'{path.name}: {error}') from error
        if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
            raise StoreError(f'{path.name}: not a list of records')
        topic = ''
        for number, rec in enumerate(data):
            kind = str(rec.get('type'))
            where = f'{path.name} record {number + 1} ({kind} {rec.get("id", "")})'.rstrip()
            if file_for(kind) != path.name:
                raise StoreError(f'{where}: belongs in {file_for(kind)}')
            check_record(rec, where)
            if kind == 'Dialogue':
                topic = str(rec['id'])
                found.records.append((path, topic, rec))
                continue
            if kind == 'DialogueInfo' and not topic:
                raise StoreError(f'{where}: no Dialogue record before it')
            key = store_key(rec, topic)
            if key in seen:
                raise StoreError(f'{where}: {show_key(key)} again (first at {seen[key]})')
            seen[key] = where
            found.records.append((path, topic, rec))
            for name, digest in (rec.get(ENGLISH) or {}).items():
                found.fields[(key, name)] = Own(key, name, digest, get_field(rec, name), where)
            for name, pairs in (rec.get(LITERALS) or {}).items():
                found.literals[(key, name)] = {
                    english: Own(key, name + LITERAL, english, spanish, where)
                    for english, spanish in pairs.items()}
            if rec.get(NOTE):
                found.notes[key] = str(rec[NOTE])
    return found


# --- writing ------------------------------------------------------------------------

def order(records: list[tuple[str, Record]]) -> list[Record]:
    """One file's records in the store's order: by id, the INFOs under their
    Dialogue record, topics by id. `records` are (topic, record) pairs."""
    flat = [rec for topic, rec in records if rec.get('type') not in ('Dialogue', 'DialogueInfo')]
    flat.sort(key=lambda r: fold(r.get('id') or r.get('effect_id') or r.get('skill_id') or ''))
    topics: dict[str, Record] = {}
    lines: dict[str, list[Record]] = {}
    for topic, rec in records:
        if rec.get('type') == 'Dialogue':
            topics.setdefault(fold(rec['id']), rec)
        elif rec.get('type') == 'DialogueInfo':
            lines.setdefault(fold(topic), []).append(rec)
    out = list(flat)
    for name in sorted(set(topics) | set(lines)):
        if name not in topics:
            raise StoreError(f'INFOs under {name!r} with no Dialogue record')
        if lines.get(name):
            out.append(topics[name])
            out += sorted(lines[name], key=lambda r: fold(r.get('id')))
    return out


def canonical(rec: Record) -> Record:
    """A record with its keys in a fixed order: identity, owned fields,
    `_english`, `literals`, `_note`; `_english` and `literals` sorted."""
    kind = str(rec.get('type'))
    identity = IDENTITY.get(kind, ('type', 'id'))
    out: Record = {name: rec[name] for name in identity if name in rec}
    rest = [name for name in rec if name not in identity and name not in (ENGLISH, LITERALS, NOTE)]
    for name in sorted(rest):
        out[name] = rec[name]
    if rec.get(ENGLISH):
        out[ENGLISH] = dict(sorted(rec[ENGLISH].items()))
    if rec.get(LITERALS):
        out[LITERALS] = {name: dict(sorted(pairs.items()))
                         for name, pairs in sorted(rec[LITERALS].items())}
    if rec.get(NOTE):
        out[NOTE] = rec[NOTE]
    return out


def dumps(records: list[tuple[str, Record]]) -> str:
    """One store file's text, its records in canonical order."""
    return text_of([canonical(rec) for rec in order(records)])


def text_of(ordered: list[Record]) -> str:
    return json.dumps(ordered, indent=2, ensure_ascii=False) + '\n'


def write_file(path: Path, records: list[tuple[str, Record]]) -> None:
    """Write one store file in canonical order; no record removes it."""
    ordered = [canonical(rec) for rec in order(records)]
    if not any(rec.get('type') != 'Dialogue' for rec in ordered):
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text_of(ordered), encoding='utf-8')


def by_file(found: Store) -> dict[Path, list[tuple[str, Record]]]:
    """The store's records by file, with the Dialogue record each INFO's topic needs."""
    out: dict[Path, list[tuple[str, Record]]] = {}
    for path, topic, rec in found.records:
        out.setdefault(path, []).append((topic, rec))
    return out


def topic_record(topic: str, dialogue_type: str) -> Record:
    return {'type': 'Dialogue', 'id': topic, 'dialogue_type': dialogue_type}


def unordered(found: Store, layer: str) -> list[str]:
    """The store's files whose text is not the canonical text of their
    records (`dumps`): a writer that bypassed `write_file`, or a hand edit."""
    return [f'{path.name} is not in canonical order; run python3 -m tools.mods.store '
            f'normalize --layer {layer}'
            for path, records in by_file(found).items()
            if path.read_text(encoding='utf-8') != dumps(records)]


def normalize(layout: Tree, layer: str) -> int:
    found = read(layout, layer)
    files = by_file(found)
    for path, records in files.items():
        write_file(path, records)
    print(f'store: {len(found.records)} records in {len(files)} files')
    return 0


# --- the format-reviewed keep file ---------------------------------------------------

def reviewed(layout: Tree, layer: str) -> keeps.Keeps:
    """The layer's format-only strings an Opus review cleared to take core's
    Spanish (plan D3): record (the emitted key), field, the fingerprint of
    the mod's English, and the reason. A missing file clears nothing."""
    try:
        return keeps.read(str(layout.place(layer, 'format-reviewed')), REVIEWED_COLUMNS)
    except ValueError as error:
        raise StoreError(str(error)) from error


def review_key(key: Key, name: str, english: str) -> keeps.Key:
    return (fold(show_key(key)), fold(name), fold(fingerprint(english)))


def drop_reviews(layout: Tree, layer: str, keys: set[keeps.Key],
                 dry_run: bool = False) -> list[keeps.Row]:
    """Delete the format-reviewed rows of `keys` (`review_key`, exact rows
    only): a batch gave those strings own Spanish, so the rows clear
    nothing and the build would refuse them as stale. Returns the rows."""
    found = reviewed(layout, layer)
    gone = [found.rows[key] for key in sorted(keys) if key in found.rows]
    if gone and not dry_run:
        path = Path(found.path)
        lines = path.read_text(encoding='utf-8').split('\n')
        drop = {row.line for row in gone}
        path.write_text('\n'.join(line for n, line in enumerate(lines, 1) if n not in drop),
                        encoding='utf-8')
    return gone


# --- own texts, for the text gates -----------------------------------------------

@dataclass(frozen=True)
class OwnText:
    """One owned Spanish string, as the text gates read it."""
    location: str    # `Type:id`, as tools/checks/spell.py#location names a record
    key: Key
    field: str       # `name`, `rank_names[2]`, `text:literal`
    spanish: str
    english: str     # the fingerprint, or the English literal
    # The English itself, where no strings-report row holds it: a row of
    # the layer's `names` table (tools/mods/names.py).
    english_text: str | None = None


# The location of a `names` row's text: `names:<kind>:<English name>`.
NAMES_LOCATION = 'names'


def own_texts(layout: Tree, layer: str, found: Store | None = None) -> list[OwnText]:
    """Every string the layer's store owns, and each row of its `names`
    table once but one that keeps a name no player sees in English (plan
    I5: core's text gates read them as they read core's records). `found`
    is the store already read, if the caller has it."""
    from tools.mods import names  # it imports the generator's maps
    found = read(layout, layer) if found is None else found
    shown: dict[Key, str] = {}
    for _path, topic, rec in found.records:
        if rec.get('type') != 'Dialogue':
            rid = rec.get('id') or rec.get('effect_id') or rec.get('skill_id') or ''
            shown[store_key(rec, topic)] = f'{rec["type"]}:{rid}' if rid else str(rec['type'])
    out = [OwnText(shown[own.key], own.key, own.field, own.spanish, own.english)
           for own in found.owned()]
    try:
        rows = names.read(layout, layer).rows
    except names.NamesError as error:
        raise StoreError(str(error)) from error
    for row in rows:
        if row.unseen:
            continue  # it keeps the English: no Spanish of ours to judge
        out.append(OwnText(f'{NAMES_LOCATION}:{row.kind}:{row.english}',
                           (NAMES_LOCATION, row.kind, row.english), names.FIELD, row.spanish,
                           fingerprint(row.english), row.english))
    return out


def own_english(layout: Tree, layer: str,
                own: list[OwnText] | None = None) -> list[tuple[OwnText, str | None]]:
    """Each of `own_texts` (or of `own`, some of them) with the English it
    translates: a `names` row's own, else its source string's from the last
    build's strings report (None where the report holds no such string,
    which the build reports). The text gates that judge Spanish against
    English read this one join."""
    from tools.mods import generate  # it imports this module
    own = own_texts(layout, layer) if own is None else own
    if not own:
        return []
    wanted = {fold(show_key(item.key)) for item in own}
    english: dict[tuple[str, str], str] = {}
    for row in generate.read_strings(layout, layer):
        key = fold(row['key'])
        if key not in wanted:
            continue
        name = row['field']
        mark = row['english'] if name.endswith(LITERAL) else fingerprint(row['english'])
        english[(key, f'{name}\t{mark}')] = row['english']
    return [(item, item.english_text if item.english_text is not None else
             english.get((fold(show_key(item.key)), f'{item.field}\t{item.english}')))
            for item in own]


class Shown:
    """An owned string as the game draws it, for the text gates that read
    what the player reads. A dialogue line reads by
    tools/tree/markers.py#shown_as: its markers by their names, but a Voice
    subtitle and a quest name draw their marks. The store keeps no quest
    state, so the last build names the quest names
    (tools/mods/generate.py#quest_name_keys), read only when a journal line
    holds a marker. Any other string reads as stored. `found` is the
    store already read, if the caller has it (`own_texts` takes it too)."""

    def __init__(self, layout: Tree, layer: str, found: Store | None = None) -> None:
        self.layout, self.layer = layout, layer
        found = read(layout, layer) if found is None else found
        self.kinds = {fold(str(rec.get('id') or '')): str(rec.get('dialogue_type') or '')
                      for _path, _topic, rec in found.records
                      if rec.get('type') == 'Dialogue'}
        self.names: set[Key] | None = None

    def __call__(self, item: OwnText) -> str:
        from tools.mods import generate  # it imports this module
        from tools.tree import markers
        if item.key[0] != 'DialogueInfo' or item.field != 'text':
            return item.spanish
        kind = self.kinds.get(item.key[1])
        state = None
        if kind == 'Journal' and markers.MARKER.search(item.spanish):
            if self.names is None:
                self.names = generate.quest_name_keys(self.layout, self.layer)
            state = 'Name' if item.key in self.names else None
        return markers.shown_as(item.spanish, kind, state)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('command', choices=('normalize',))
    parser.add_argument('--layer', required=True)
    args = parser.parse_args(argv)
    layout = tree()
    try:
        return normalize(layout, layout.layer(args.layer).id)
    except StoreError as error:
        print(f'store: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
