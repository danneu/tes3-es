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
  object      an align.FIELDS type: the mod's record with each text field
              from the table or the parent's partner (`Texts`).
  flat        any other record a later file replaces whole
              (`merge.flat_key`) with no visible text: the mod's record,
              unchanged (plan G1 of docs/plans/20261023-pfp-replacement-layer.md).
  Header      the mod's, with the author and the description ours, and the
              masters: the mod's, then each parent plugin a record comes
              from, in load order, so the engine refuses a wrong order.

A visible string takes its table row's Spanish, or with no row the parent
partner's Spanish while the partner's English equals the mod's (`Texts`).

Any other class, a missed lookup, a string with neither, a stale row and a
row the source does not need all stop the build with the record named:
nothing falls back to English or to a guess (plan I4). A draft layer
(tools/layout.py#Layer.draft) instead emits every record it can and refuses
the rest, each with a named reason (`Refusal`), in a report beside the
built JSON (`refusal_report`): nothing is dropped silently (plan I1).

Usage: python3 -m tools.mods.generate build --layer ID
"""
from __future__ import annotations

import argparse
from collections import Counter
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
from tools.mods.renames import LITERALS, MapError, Maps, fold, parent_size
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


# Refusal reasons the generator gives in more than one place; the rest are
# written where they are raised (renames.py gives the lookups' own).
NEW_STRING = 'own Spanish needed: no core partner'
CHANGED_STRING = "own Spanish needed: English differs from core's"
STALE_ROW = 'stale core row'
UNSUPPORTED = 'kind not supported'


@dataclass(frozen=True)
class Refusal:
    """A source record a draft build does not emit, and why: `reason` is
    the class the report counts, `detail` the message."""
    record: str      # the pin key (tools/mods/source.py#record_key)
    reason: str
    detail: str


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
        raise MapError(f'{kind} records are not supported in a mod layer',
                       f'{UNSUPPORTED}: {kind}')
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
    """The Spanish of each visible string: our own row's, else the parent
    partner's, which holds only while the partner's English equals the
    source's. A `core` row asks for the partner's explicitly; a string with
    no row takes it implicitly, so a row is needed only for our own Spanish.
    A `partner` raises a MapError with the reason NEW_STRING when the parent
    has no text for the string."""

    def __init__(self, rows: list[table.Row]) -> None:
        self.rows = {row.key: row for row in rows}
        self.used: set[tuple[str, str, str]] = set()

    def spanish(self, string: table.String, partner: Partner | None) -> str:
        row = self.rows.get(string.key)
        if row is not None:
            self.used.add(row.key)
            if row.spanish != table.CORE:
                return row.spanish
        missing = (f'{string.field}: no row of the text table for {string.english!r} '
                   f'(english {string.key[2]})')
        if partner is None:
            if row is not None:
                raise MapError(f'{string.field}: a `core` row (line {row.line}) but the parent '
                               'has no partner for it', STALE_ROW)
            raise MapError(f'{missing} and the parent has no partner', NEW_STRING)
        try:
            english, spanish = partner()
        except MapError as error:
            if error.reason != NEW_STRING:
                raise
            raise MapError(f'{missing}: {error}', NEW_STRING) from error
        if english != string.english:
            if row is not None:
                raise MapError(f'{string.field}: stale `core` row (line {row.line}): the parent '
                               f"partner's English is {english!r}", STALE_ROW)
            raise MapError(f"{missing}, and the parent partner's English is {english!r}",
                           CHANGED_STRING)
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
        raise MapError(f'{len(en)} English literals against {len(es)} Spanish', LITERALS)
    out: dict[str, str] = {}
    for a, b in zip(en, es):
        if out.setdefault(a, b) != b:
            raise MapError(f'the literal {a!r} has two Spanish forms', LITERALS)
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
                               'quote it in the source first', 'bare id in a script')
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
                raise MapError(f'the parent has no literal {english!r}', NEW_STRING)
            return english, found[english]
        return texts.spanish(string, core if partner is not None else None)
    return hidden_ids(maps, sub_script_literals(text, literal))


# --- the generator -----------------------------------------------------------------

@dataclass
class Generated:
    """The plugin's records, header first, the parent files they come from,
    and the source records a draft build refused (empty otherwise)."""
    records: list[Record]
    sources: set[str] = field(default_factory=set)
    refused: list[Refusal] = field(default_factory=list)


class Generator:
    def __init__(self, layout: Tree, layer: str, maps: Maps | None = None,
                 source: mod_source.Source | None = None,
                 rows: list[table.Row] | None = None) -> None:
        self.layout = layout
        self.layer = layout.layer(layer)
        self.maps = maps or Maps(layout, self.layer.id)
        self.source = source or mod_source.load(layout, self.layer.id)
        self.texts = Texts(rows if rows is not None
                           else table.layer_rows(layout, self.layer.id))
        self.sources: set[str] = set()

    def run(self) -> Generated:
        """The plugin; a refusal stops a layer that is not a draft
        (GenerateError, one line per record), and a draft's header error
        always does."""
        refused: list[Refusal] = []
        body: list[Record] = []
        head: Record | None = None
        # The refused dialogue the INFOs that follow it belong to: an INFO
        # emitted after it would join the topic before it.
        lost: str | None = None
        for rec, dial in with_dialogue(self.source.records):
            topic = str(dial.get('id')) if dial is not None else ''
            key = mod_source.record_key(rec, topic)
            kind = rec.get('type')
            # A refused record names no parent plugin as a master.
            sources = set(self.sources)
            try:
                if kind in ('Header', 'TES3'):
                    head = rec
                elif kind == 'Dialogue':
                    lost = None
                    body.append(self.dialogue(rec))
                elif kind == 'DialogueInfo':
                    if dial is None:
                        raise MapError('no dialogue before it', 'INFO with no dialogue')
                    line = self.info(rec, dial, key)
                    if lost is not None:
                        raise MapError(f'its dialogue {lost} is refused', 'dialogue refused')
                    body.append(line)
                elif kind == 'Script':
                    body.append(self.script(rec, key))
                else:
                    body.append(self.flat(rec, key))
            except MapError as error:
                self.sources = sources
                refused.append(Refusal(key, error.reason or str(error), str(error)))
                if kind == 'Dialogue':
                    lost = key
        errors: list[str] = []
        try:
            if head is None:
                raise MapError('the source has no header')
            header = self.header(head, len(body), refused if self.layer.draft else None)
        except MapError as error:
            errors.append(f'Header: {error}')
            header = {}
        gone = {item.record for item in refused}
        for row in self.texts.unused():
            if row.record not in gone:
                errors.append(f'{row.record}: line {row.line} of the text table names a '
                              f'string the source lacks ({row.field}, english {row.english})')
        if not self.layer.draft:
            errors = [f'{item.record}: {item.detail}' for item in refused] + errors
        if errors:
            raise GenerateError('\n'.join(errors))
        return Generated([header] + body, self.sources, refused)

    # -- classes ---------------------------------------------------------------

    def dialogue(self, rec: Record) -> Record:
        if merge.deleted(rec):
            raise MapError('a DELETED dialogue is not supported in a mod layer',
                           'DELETED dialogue')
        mapped = self.maps.topic(str(rec['id']), str(rec.get('dialogue_type')))
        found = self.maps.parent_state.topics.get(fold(mapped))
        if found is None:
            raise MapError(f'the parent carries no topic {mapped!r}; a mod layer that adds '
                           'a topic needs a rename map of its own', 'new topic')
        if found.record.get('dialogue_type') != rec.get('dialogue_type'):
            raise MapError(f'the parent\'s {mapped!r} is a {found.record.get("dialogue_type")}',
                           'dialogue type differs')
        self.sources.add(found.file)
        return copy.deepcopy(found.record)

    def info(self, rec: Record, dial: Record, key: str) -> Record:
        maps = self.maps
        if merge.deleted(rec):
            raise MapError('a DELETED INFO is not supported in a mod layer', 'DELETED INFO')
        kind = str(dial.get('dialogue_type'))
        topic, rid = maps.info(str(dial['id']), str(rec['id']), kind)
        order, places = maps.parent_order(topic)
        at = places.get(fold(rid))
        if at is None:
            raise MapError(f'the parent has no line {rid} under {topic!r}', 'new INFO')
        line = order[at]
        before = order[at - 1].record if at > 0 else None
        after = order[at + 1].record if at + 1 < len(order) else None
        if align.pc_sex(line.record) is not None or (
                after is not None and align.sex_copy_of(after, line.record, before) is not None):
            raise MapError(f'the parent splits its line {rid} by player or speaker sex; '
                           'not supported until a mod needs it',
                           'core splits the line by player or speaker sex')
        # The mod reorders nothing: the parent line before this one, skipping
        # the lines the parent added, is the one the mod names.
        back = at - 1
        while back >= 0 and maps.english_of(topic, str(order[back].record['id'])) is None:
            back -= 1
        expected = maps.english_of(topic, str(order[back].record['id'])) if back >= 0 else None
        if fold(expected[1] if expected else '') != fold(rec.get('prev_id')):
            raise MapError(f'its prev_id {rec.get("prev_id")!r} is not the English line before '
                           f'it ({expected[1] if expected else "none"!r}); a mod that reorders '
                           'lines is not supported', 'prev_id differs')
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
                    raise MapError('the parent line has no English partner', NEW_STRING)
                spanish = str(line.record.get('text') or '')
                if '@' in spanish and '#' in spanish:
                    raise MapError('the parent line holds an explicit link marker; '
                                   'not supported until a mod needs it',
                                   'explicit link marker in core')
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
                    raise MapError('the parent line has no English partner', NEW_STRING)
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

    def flat(self, rec: Record, key: str) -> Record:
        """A record a later file replaces whole: an object with its text
        fields translated, or any other kind with no visible text as the
        mod has it (plan G1)."""
        kind = str(rec.get('type'))
        flat = merge.flat_key(rec)
        if flat is None:
            raise MapError(f'{kind} records are not supported in a mod layer',
                           f'{UNSUPPORTED}: {kind}')
        if merge.deleted(rec):
            raise MapError('a DELETED record is not supported in a mod layer',
                           'DELETED record')
        if kind in align.FIELDS:
            return self.object(rec, key)
        if table.record_strings(rec, key):
            raise MapError(f'{kind} records with visible text are not supported',
                           f'{UNSUPPORTED}: {kind}')
        carried = self.maps.parent_state.flat.get(flat)
        if carried is not None:
            self.sources.add(carried[1])
        return copy.deepcopy(rec)

    def object(self, rec: Record, key: str) -> Record:
        """The mod's object with each text field from the table or the
        parent's partner; an object the masters lack has no partner, so its
        text needs our own rows."""
        flat = merge.flat_key(rec)
        assert flat is not None
        carried = self.maps.parent_state.flat.get(flat)
        english = self.maps.english_state.flat.get(flat)
        if carried is not None:
            self.sources.add(carried[1])
        out = copy.deepcopy(rec)
        for name, text in align.texts(rec):
            if not text:
                continue
            partner: Partner | None = None
            if carried is not None and english is not None:
                def partner(name: str = name) -> tuple[str, str]:
                    assert english is not None and carried is not None
                    return get_field(english[0], name), get_field(carried[0], name)
            set_field(out, name, self.texts.spanish(table.String(key, name, text), partner))
        return out

    def header(self, rec: Record, count: int, refused: list[Refusal] | None = None) -> Record:
        """The plugin's header. With `refused` (a draft build), a description
        that needs our own Spanish is left empty, and an author or description
        the header cannot hold is the mod's author or empty, each refused
        there."""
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
        english = str(rec.get('description') or '')
        try:
            description = (self.texts.spanish(table.String('Header', 'description', english),
                                              None) if english else '')
        except MapError as error:
            if refused is None:
                raise
            refused.append(Refusal('Header', error.reason, f'description: {error}'))
            description = ''
        fallback = {'author': str(rec.get('author') or ''), 'description': ''}
        fields = {'author': author, 'description': description}
        for label, limit in (('author', AUTHOR_BYTES), ('description', DESCRIPTION_BYTES)):
            try:
                size = len(fields[label].encode(ENCODING))
            except UnicodeEncodeError as error:
                problem = MapError(f'the {label} has a character Windows-1252 lacks: {error}',
                                   f'header {label} does not fit')
            else:
                if size <= limit:
                    continue
                problem = MapError(f'the {label} is {size} bytes; the header holds {limit}',
                                   f'header {label} does not fit')
            if refused is None:
                raise problem
            refused.append(Refusal('Header', problem.reason, f'{label}: {problem}'))
            fields[label] = fallback[label]
        author, description = fields['author'], fields['description']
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


# --- the refusal report ------------------------------------------------------------

REPORT_COLUMNS: tuple[str, ...] = ('record', 'reason', 'detail')


def refusal_report(layout: Tree, layer: str) -> Path:
    """A draft build's refusals, beside the built JSON: `#` lines with the
    count of each reason, then one `record<TAB>reason<TAB>detail` line per
    refused record. A build that is not a draft writes none."""
    return built_json(layout, layer).with_suffix('.refused.tsv')


def one_line(text: str) -> str:
    """A reason or detail as the report holds it: no tab or line break."""
    return ' '.join(text.split())


def report_text(plugin: str, total: int, refused: list[Refusal]) -> str:
    counts = Counter(one_line(item.reason) for item in refused)
    lines = [f'# The source records of {plugin} the draft build refuses '
             '(tools/mods/generate.py): '
             f'{len(refused)} of {total}.', '#', '# reason\trecords']
    lines += [f'# {reason}\t{count}' for reason, count in counts.most_common()]
    lines += ['#', '# ' + '\t'.join(REPORT_COLUMNS)]
    lines += ['\t'.join((item.record, one_line(item.reason), one_line(item.detail)))
              for item in refused]
    return '\n'.join(lines) + '\n'


def read_refused(layout: Tree, layer: str) -> dict[str, str]:
    """Pin key -> reason of each record the last build refused; none for a
    layer that is not a draft, whose build refuses nothing."""
    if not layout.layer(layer).draft:
        return {}
    path = refusal_report(layout, layer)
    if not path.is_file():
        raise GenerateError(f'{path.relative_to(layout.root)} is missing; run the build first')
    out: dict[str, str] = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            record, reason, _detail = line.split('\t', 2)
            out[record] = reason
    return out


def emitted_source(layout: Tree, layer: str,
                   records: list[Record]) -> list[tuple[Record, Record | None]]:
    """`with_dialogue` over the source records the last build emitted: all
    of them, or a draft's less the refused ones (`read_refused`)."""
    refused = set(read_refused(layout, layer)) - {'Header'}  # a header refusal is a field's
    return [(rec, dial) for rec, dial in with_dialogue(records)
            if mod_source.record_key(rec, str((dial or {}).get('id', ''))) not in refused]


def build(layout: Tree, layer: str) -> int:
    """Write the layer's plugin to its out folder with tes3conv, and a
    draft's refusal report."""
    name = layout.layer(layer).id
    plugin = layout.layer(name).mod
    if plugin is None:
        print(f'generate: layer {name} is no mod layer', file=sys.stderr)
        return 1
    report = refusal_report(layout, name)
    report.unlink(missing_ok=True)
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
    if layout.layer(name).draft:
        total = sum(1 for rec in mod_source.load(layout, name).records
                    if rec.get('type') not in ('Header', 'TES3'))
        report.write_text(report_text(plugin, total, made.refused), encoding='utf-8')
        print(f'build: draft, {len(made.refused)} refusals; '
              f'see {report.relative_to(layout.root)}')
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
