"""Generate a mod layer's plugin: the English mod rebased onto its parent.

Plan D1, D2 and D6: the build writes one plugin under the English mod's own
file name. Every record is the pinned source's record (tools/mods/source.py)
with its visible strings from the text table (tools/mods/table.py) and its
ids mapped through the parent's renames (tools/mods/renames.py); nothing is
stored, so a later parent edit reaches the plugin on the next build, and no
non-text field can drift from the mod. The rules, per record class:

  INFO        under the parent's topic (`Maps.topic`), with the parent's
              paired id (`Maps.info`); prev_id and next_id are the lines
              around it in the parent's merged order, after a check that the
              mod keeps the English order. Cell values cover what their
              English covers (`Maps.cell`). A line the parent splits by
              player or speaker sex is an error until a mod needs it.
  Dialogue    the parent's record for the mapped id; a topic the parent
              does not carry is an error.
  Script      the mod's text, each visible literal from the table, each
              hidden topic or cell id through the renames; the engine
              compiles the text, so header and bytecode stay the mod's.
  object      an align.FIELDS type the parent carries: the mod's record
              with each text field from the table.
  Header      the mod's, with the author and the description ours, and the
              masters: the mod's, then each parent plugin a record comes
              from, in load order, so the engine refuses a wrong order.

Any other class, a missed lookup, a missing or stale row and a row the
source does not need all stop the build with the record named: nothing
falls back to English or to a guess (plan I4).

Usage: python3 -m tools.mods.generate build --layer ID
"""
from __future__ import annotations

import argparse
import copy
from collections.abc import Callable
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import sys
from typing import Any

from tools.checks import cell_refs
from tools.checks.check_esm_reverts import ADDTOPIC, line_ids
from tools.layout import Tree, tree
from tools.mods import merge, source as mod_source, table
from tools.mods.renames import MapError, Maps, fold, parent_size
from tools.tree import align
from tools.tree.literals import script_literals, sub_script_literals

Record = dict[str, Any]
Key = tuple[str, ...]

# The header's author: the mod's author, then the translator (owner, Q6).
AUTHOR_SUFFIX = ' (traducción: danneu)'
# The header fields' sizes in the plugin's Windows-1252 bytes
# (components/esm3/loadtes3.hpp#ESM::Header, the HEDR subrecord).
AUTHOR_BYTES = 32
DESCRIPTION_BYTES = 256
ENCODING = 'cp1252'


class GenerateError(ValueError):
    """Why the plugin cannot be generated, one line per record."""


# --- keys ------------------------------------------------------------------------

def mapped_key(maps: Maps, rec: Record, dial: Record | None) -> Key:
    """The key a source record lands on in the merged store: what the
    plugin emits for it and what the engine replaces. `dial` is the
    source's Dialogue an INFO follows."""
    kind = str(rec.get('type'))
    if kind in ('Header', 'TES3'):
        return ('Header',)
    if kind == 'Dialogue':
        return ('Dialogue', fold(maps.topic(str(rec['id']), str(rec.get('dialogue_type')))))
    if kind == 'DialogueInfo':
        if dial is None:
            raise MapError(f'INFO {rec.get("id")} has no dialogue before it')
        topic, rid = maps.info(str(dial['id']), str(rec['id']),
                               str(dial.get('dialogue_type')))
        return ('DialogueInfo', fold(topic), fold(rid))
    flat = merge.flat_key(rec)
    if flat is None:
        raise MapError(f'{kind} records are not supported in a mod layer')
    return flat


def emitted_key(rec: Record, dial: Record | None) -> Key:
    """The key of a record the plugin holds (already mapped)."""
    kind = str(rec.get('type'))
    if kind in ('Header', 'TES3'):
        return ('Header',)
    if kind == 'Dialogue':
        return ('Dialogue', fold(rec.get('id')))
    if kind == 'DialogueInfo':
        return ('DialogueInfo', fold(dial.get('id') if dial else ''), fold(rec.get('id')))
    return merge.flat_key(rec) or (kind, fold(rec.get('id')))


def show_key(key: Key) -> str:
    return ':'.join(key)


def with_dialogue(records: list[Record]) -> list[tuple[Record, Record | None]]:
    """Each record with the Dialogue it follows (None outside dialogue)."""
    out: list[tuple[Record, Record | None]] = []
    dial: Record | None = None
    for rec in records:
        if rec.get('type') == 'Dialogue':
            dial = rec
        elif rec.get('type') != 'DialogueInfo':
            dial = None
        out.append((rec, dial))
    return out


# --- texts -------------------------------------------------------------------------

Partner = Callable[[], tuple[str, str]]


class Texts:
    """The Spanish of each visible string, from the table: our own text, or
    the parent partner's for a `core` row, which holds only while the
    partner's English equals the source's."""

    def __init__(self, rows: list[table.Row]) -> None:
        self.rows = {row.key: row for row in rows}
        self.used: set[tuple[str, str, str]] = set()

    def spanish(self, string: table.String, partner: Partner | None) -> str:
        row = self.rows.get(string.key)
        if row is None:
            raise MapError(f'{string.field}: no row of the text table for {string.english!r} '
                           f'(english {string.key[2]})')
        self.used.add(row.key)
        if row.spanish != table.CORE:
            return row.spanish
        if partner is None:
            raise MapError(f'{string.field}: a `core` row (line {row.line}) but the parent '
                           'has no partner for it')
        english, spanish = partner()
        if english != string.english:
            raise MapError(f'{string.field}: stale `core` row (line {row.line}): the parent '
                           f"partner's English is {english!r}")
        return spanish

    def unused(self) -> list[table.Row]:
        return [row for key, row in self.rows.items() if key not in self.used]


def get_field(rec: Record, name: str) -> str:
    """A text field as align names it: `name` or `rank_names[3]`."""
    found = re.fullmatch(r'(\w+)\[(\d+)\]', name)
    if found:
        items = rec.get(found.group(1)) or []
        index = int(found.group(2))
        return str(items[index]) if index < len(items) else ''
    value = rec.get(name)
    if isinstance(value, dict):  # a GameSetting's value
        return str(value.get('data') or '')
    return str(value or '')


def set_field(rec: Record, name: str, text: str) -> None:
    found = re.fullmatch(r'(\w+)\[(\d+)\]', name)
    if found:
        rec[found.group(1)][int(found.group(2))] = text
    elif isinstance(rec.get(name), dict):
        rec[name]['data'] = text
    else:
        rec[name] = text


def literal_pairs(english: str, spanish: str) -> dict[str, str]:
    """English visible literal -> Spanish, by position, for two versions of
    one script; a count mismatch or two Spanish forms is an error."""
    en, es = script_literals(english), script_literals(spanish)
    if len(en) != len(es):
        raise MapError(f'{len(en)} English literals against {len(es)} Spanish')
    out: dict[str, str] = {}
    for a, b in zip(en, es):
        if out.setdefault(a, b) != b:
            raise MapError(f'the literal {a!r} has two Spanish forms')
    return out


# --- scripts -----------------------------------------------------------------------

def hidden_ids(maps: Maps, text: str) -> str:
    """A script with each hidden topic and cell id through the renames
    (TOOL-0478's classes): an AddTopic id to the parent's topic, an exact
    cell argument to the paired cell, a GetPCCell or ShowMap literal to the
    value that covers the same cells. Only a quoted value is rewritten; a
    bare one that would change is an error."""
    lines = text.split('\n')
    for number, line in enumerate(lines):
        if '"' not in line and not ADDTOPIC.search(line):
            continue
        code = cell_refs.code_part(line)
        changes: dict[str, str] = {}
        for role, value in line_ids(code):
            if role == 'topic':
                changes[value] = maps.topic(value)
        for value, _line, exact, _multiword, func in cell_refs.script_refs(code):
            changes[value] = maps.exact_cell(value) if exact else maps.cell(value,
                                                                           func == 'showmap')
        for old, new in changes.items():
            if new == old:
                continue
            if f'"{old}"' not in code:
                raise MapError(f'line {number + 1}: the bare id {old} would become {new!r}; '
                               'quote it in the source first')
            code = code.replace(f'"{old}"', f'"{new}"')
        lines[number] = code + line[len(cell_refs.code_part(line)):]
    return '\n'.join(lines)


def script_text(texts: Texts, maps: Maps, key: str, field_name: str, text: str,
                partner: Callable[[], dict[str, str]] | None) -> str:
    """A script's or result script's text with its visible literals from the
    table and its hidden ids through the renames."""
    def literal(english: str) -> str:
        if not english:
            return english
        string = table.String(key, field_name + table.LITERAL, english)

        def core() -> tuple[str, str]:
            assert partner is not None
            found = partner()
            if english not in found:
                raise MapError(f'{field_name}: the parent has no literal {english!r}')
            return english, found[english]
        return texts.spanish(string, core if partner is not None else None)
    return hidden_ids(maps, sub_script_literals(text, literal))


# --- the generator -----------------------------------------------------------------

@dataclass
class Generated:
    """The plugin's records, header first, and the parent files they come from."""
    records: list[Record]
    sources: set[str] = field(default_factory=set)


class Generator:
    def __init__(self, layout: Tree, layer: str, maps: Maps | None = None,
                 source: mod_source.Source | None = None,
                 rows: list[table.Row] | None = None) -> None:
        self.layout = layout
        self.layer = layout.layer(layer)
        self.maps = maps or Maps(layout, self.layer.id)
        self.source = source or mod_source.load(layout, self.layer.id)
        self.texts = Texts(rows if rows is not None
                           else table.read(layout.path(self.layer.id, 'mod-text')))
        self.sources: set[str] = set()

    def run(self) -> Generated:
        errors: list[str] = []
        body: list[Record] = []
        head: Record | None = None
        for rec, dial in with_dialogue(self.source.records):
            topic = str(dial.get('id')) if dial is not None else ''
            key = mod_source.record_key(rec, topic)
            try:
                kind = rec.get('type')
                if kind in ('Header', 'TES3'):
                    head = rec
                elif kind == 'Dialogue':
                    body.append(self.dialogue(rec))
                elif kind == 'DialogueInfo':
                    if dial is None:
                        raise MapError('no dialogue before it')
                    body.append(self.info(rec, dial, key))
                elif kind == 'Script':
                    body.append(self.script(rec, key))
                elif kind in align.FIELDS:
                    body.append(self.object(rec, key))
                else:
                    raise MapError(f'{kind} records are not supported in a mod layer')
            except MapError as error:
                errors.append(f'{key}: {error}')
        try:
            if head is None:
                raise MapError('the source has no header')
            header = self.header(head, len(body))
        except MapError as error:
            errors.append(f'Header: {error}')
            header = {}
        for row in self.texts.unused():
            errors.append(f'{row.record}: line {row.line} of the text table names a string '
                          f'the source lacks ({row.field}, english {row.english})')
        if errors:
            raise GenerateError('\n'.join(errors))
        return Generated([header] + body, self.sources)

    # -- classes ---------------------------------------------------------------

    def dialogue(self, rec: Record) -> Record:
        if 'DELETED' in str(rec.get('flags', '')):
            raise MapError('a DELETED dialogue is not supported in a mod layer')
        mapped = self.maps.topic(str(rec['id']), str(rec.get('dialogue_type')))
        found = self.maps.parent_state.topics.get(fold(mapped))
        if found is None:
            raise MapError(f'the parent carries no topic {mapped!r}; a mod layer that adds '
                           'a topic needs a rename map of its own')
        if found.record.get('dialogue_type') != rec.get('dialogue_type'):
            raise MapError(f'the parent\'s {mapped!r} is a {found.record.get("dialogue_type")}')
        self.sources.add(found.file)
        return copy.deepcopy(found.record)

    def info(self, rec: Record, dial: Record, key: str) -> Record:
        maps = self.maps
        if 'DELETED' in str(rec.get('flags', '')):
            raise MapError('a DELETED INFO is not supported in a mod layer')
        kind = str(dial.get('dialogue_type'))
        topic, rid = maps.info(str(dial['id']), str(rec['id']), kind)
        order = maps.parent_state.order(topic)
        ids = [fold(line.record.get('id')) for line in order]
        if fold(rid) not in ids:
            raise MapError(f'the parent has no line {rid} under {topic!r}')
        at = ids.index(fold(rid))
        line = order[at]
        before = order[at - 1].record if at > 0 else None
        after = order[at + 1].record if at + 1 < len(order) else None
        if align.pc_sex(line.record) is not None or (
                after is not None and align.sex_copy_of(after, line.record, before) is not None):
            raise MapError(f'the parent splits its line {rid} by player or speaker sex; '
                           'not supported until a mod needs it')
        # The mod reorders nothing: the parent line before this one, skipping
        # the lines the parent added, is the one the mod names.
        back = at - 1
        while back >= 0 and maps.english_of(topic, str(order[back].record['id'])) is None:
            back -= 1
        expected = maps.english_of(topic, str(order[back].record['id'])) if back >= 0 else None
        if fold(expected[1] if expected else '') != fold(rec.get('prev_id')):
            raise MapError(f'its prev_id {rec.get("prev_id")!r} is not the English line before '
                           f'it ({expected[1] if expected else "none"!r}); a mod that reorders '
                           'lines is not supported')
        english = maps.english_of(topic, rid)
        en_line = (maps.english_state.topics[fold(english[0])].order.lines.get(fold(english[1]))
                   if english is not None and fold(english[0]) in maps.english_state.topics
                   else None)
        self.sources.add(line.file)
        out = copy.deepcopy(rec)
        out['id'] = str(line.record['id'])
        out['prev_id'] = str(before['id']) if before is not None else ''
        out['next_id'] = str(after['id']) if after is not None else ''
        if rec.get('text'):
            def partner() -> tuple[str, str]:
                if en_line is None:
                    raise MapError('the parent line has no English partner')
                spanish = str(line.record.get('text') or '')
                if '@' in spanish and '#' in spanish:
                    raise MapError('the parent line holds an explicit link marker; '
                                   'not supported until a mod needs it')
                return str(en_line.record.get('text') or ''), spanish
            out['text'] = self.texts.spanish(table.String(key, 'text', str(rec['text'])),
                                             partner)
        if out.get('speaker_cell'):
            out['speaker_cell'] = maps.cell(str(out['speaker_cell']))
        for item in out.get('filters') or []:
            if item.get('filter_type') in ('Cell', 'NotCell') and item.get('id'):
                item['id'] = maps.cell(str(item['id']))
        if rec.get('script_text'):
            def literals() -> dict[str, str]:
                if en_line is None:
                    raise MapError('the parent line has no English partner')
                return literal_pairs(str(en_line.record.get('script_text') or ''),
                                     str(line.record.get('script_text') or ''))
            out['script_text'] = script_text(self.texts, maps, key, 'script_text',
                                             str(rec['script_text']), literals)
        return out

    def script(self, rec: Record, key: str) -> Record:
        flat = merge.flat_key(rec)
        assert flat is not None
        carried = self.maps.parent_state.flat.get(flat)
        if carried is not None:
            self.sources.add(carried[1])
        out = copy.deepcopy(rec)
        out['text'] = script_text(
            self.texts, self.maps, key, 'text', str(rec.get('text') or ''),
            (lambda: self.maps.literals(str(rec['id']))) if carried is not None else None)
        return out

    def object(self, rec: Record, key: str) -> Record:
        flat = merge.flat_key(rec)
        carried = self.maps.parent_state.flat.get(flat) if flat is not None else None
        english = self.maps.english_state.flat.get(flat) if flat is not None else None
        if carried is None or english is None:
            raise MapError('a mod layer replaces only an object its parent translates; '
                           'a new object is not supported until a mod needs it')
        self.sources.add(carried[1])
        out = copy.deepcopy(rec)
        for name, text in align.texts(rec):
            if not text:
                continue
            def partner(name: str = name) -> tuple[str, str]:
                assert english is not None and carried is not None
                return get_field(english[0], name), get_field(carried[0], name)
            set_field(out, name, self.texts.spanish(table.String(key, name, text), partner))
        return out

    def header(self, rec: Record, count: int) -> Record:
        masters: list[list[Any]] = [list(m) for m in rec.get('masters') or []]
        known = {f'{m}.esm'.lower() for m in self.maps.masters}
        strange = [m[0] for m in masters if str(m[0]).lower() not in known]
        if strange:
            raise MapError(f'masters {strange} are not the parent\'s English masters')
        for item in self.layout.ancestry(self.maps.parent):
            for name in self.layout.content(item.id):
                if name in self.sources:
                    masters.append([name, parent_size(self.layout, item.id, name)])
        author = str(rec.get('author') or '') + AUTHOR_SUFFIX
        description = self.texts.spanish(
            table.String('Header', 'description', str(rec.get('description') or '')), None)
        for label, text, limit in (('author', author, AUTHOR_BYTES),
                                   ('description', description, DESCRIPTION_BYTES)):
            try:
                size = len(text.encode(ENCODING))
            except UnicodeEncodeError as error:
                raise MapError(f'the {label} has a character Windows-1252 lacks: {error}') from error
            if size > limit:
                raise MapError(f'the {label} is {size} bytes; the header holds {limit}')
        return {'type': 'Header', 'flags': rec.get('flags', ''), 'version': rec.get('version'),
                'file_type': rec.get('file_type', 'Esp'), 'author': author,
                'description': description, 'num_objects': count, 'masters': masters}


def generate(layout: Tree, layer: str) -> Generated:
    try:
        return Generator(layout, layer).run()
    except (MapError, table.TableError, mod_source.SourceError) as error:
        raise GenerateError(str(error)) from error


def built_json(layout: Tree, layer: str) -> Path:
    """The generated plugin's tes3conv JSON, which the checks read."""
    plugin = layout.layer(layer).mod
    assert plugin is not None
    return layout.tmp(layer) / f'{Path(plugin).stem}.json'


def read_built(layout: Tree, layer: str) -> list[Record]:
    path = built_json(layout, layer)
    if not path.is_file():
        raise GenerateError(f'{path.relative_to(layout.root)} is missing; run the build first')
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, list):
        raise GenerateError(f'{path}: not a record list')
    return data


def build(layout: Tree, layer: str) -> int:
    """Write the layer's plugin to its out folder with tes3conv."""
    name = layout.layer(layer).id
    plugin = layout.layer(name).mod
    if plugin is None:
        print(f'generate: layer {name} is no mod layer', file=sys.stderr)
        return 1
    try:
        made = generate(layout, name)
    except GenerateError as error:
        for line in str(error).splitlines():
            print(f'generate: {line}', file=sys.stderr)
        print(f'generate: nothing built', file=sys.stderr)
        return 1
    source = built_json(layout, name)
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(json.dumps(made.records, indent=2, ensure_ascii=False) + '\n',
                      encoding='utf-8')
    target = layout.out(name) / plugin
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    mod_source.tes3conv(source, target)
    print(f'build: {plugin} ({len(made.records) - 1} records, masters '
          + ', '.join(str(m[0]) for m in made.records[0]['masters']) + ')')
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('command', choices=('build',))
    parser.add_argument('--layer', required=True, help='the mod layer')
    args = parser.parse_args(argv)
    layout = tree()
    return build(layout, layout.layer(args.layer).id)


if __name__ == '__main__':
    sys.exit(main())
