"""Every reason the tree records about one record, read once and indexed by id.

A judgment keeps its reason where it was made (DEC-0447), so one record's
reasons sit in several files:

  * the errata log of each layer that has one (layout part `errata`): a
    row's `wrong` and `evidence`, its `lead`, and its `pfp`: how it
    relates to Patch for Purists' own fix (TOOL-0556);
  * the Patch for Purists verdicts (part `pfp-leads`): a row's verdict,
    reason and note, matched on the core INFO it maps to (`Entry.target`);
  * the keep files (`KEEPS`): each row's note;
  * the entries of docs/DECISIONS.md and docs/TOOLING.md that the record's
    note and those rows cite (`Logs`).

`Reasons.load` reads each file once; `Reasons.of` then answers for one
record. tools/edit/ctx.py prints the result, `batch.py extract` bundles it
into each item, and tools/checks/reasons.py fails a row whose reason is
empty. `KEEPS` is the registry of how each keep file names a record; a
keep part of tools/layout.py that is missing from it fails a unit test, so
a new keep file is read here too.
"""
from __future__ import annotations

import json
import re
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.build import errata
from tools.layout import Tree, keep_parts
from tools.pfp import leads
from tools.tree import align
from tools.checks.cites import ENTRY_TOKEN, HEADING, LOGS

# How long a cited entry's Rule or Rejected line may run before it is cut,
# unless the caller asks for it whole.
CITE_TRIM = 300
WIDTH = 100


@dataclass(frozen=True)
class KeepShape:
    """How a keep file names the record a row is about.

    `records` are the columns that may name one: a bare id, `Type:id`,
    `Type id` or a clash row's `DialogueInfo:<topic>:<id>`. `type_column`
    and `topic_column`, when set, narrow a row to that record type and
    Spanish topic; `rtype` is the type a file's bare ids always are.
    `twins`: a row on a male line covers its female twin too, as a record
    list's does (tools/tree/align.py#listed_key). A record list (`Type:id # reason`) is column 0 and its
    reason the text after `#`."""
    records: tuple[int, ...]
    type_column: int | None = None
    topic_column: int | None = None
    rtype: str | None = None
    twins: bool = False


INFO = 'DialogueInfo'
# Each keep part (tools/layout.py#PARTS) -> how its rows name a record, or
# None for a file whose rows judge no record: a word, a word pair, a
# pattern or a check's count. The column numbers follow each file's header.
KEEPS: dict[str, KeepShape | None] = {
    'audience-keep': KeepShape((0,), topic_column=1, rtype=INFO),
    'speaker-sex-keep': KeepShape((0,), topic_column=1, rtype=INFO),
    # `Type:id` names the record; a book's row has no topic (`-`).
    'named-sex-keep': KeepShape((0,)),
    # A `record` row names its text as `Type:id`; a `sense` row (`-`) none.
    'name-mentions-keep': KeepShape((1,)),
    'link-keep': KeepShape((0,), topic_column=1, rtype=INFO),
    'voice-text-keep': KeepShape((0,), rtype=INFO),
    'dupes-keep': KeepShape((2,), topic_column=1, rtype=INFO),
    'coverage-keep': KeepShape((2,), type_column=1),
    'esm-drift-keep': KeepShape((1,), type_column=0),
    'errata-keep': KeepShape((1,), type_column=0, topic_column=2),
    'said-keep': KeepShape((1,), topic_column=0, rtype=INFO),
    'typography-keep': KeepShape((1,)),
    'format-reviewed': KeepShape((0,)),
    'clash-keep': KeepShape((1,)),
    'unseen-keep': KeepShape((0,), rtype='Script'),
    'hold-keep': KeepShape((0,), rtype='Script'),
    # `who` is a speaker id or a Spanish topic id: the row shows on that
    # Npc or Dialogue record, not on each line of the group.
    'twins-keep': KeepShape((1,)),
    'variety-keep': KeepShape((0,), twins=True),
    'spell-nofix': KeepShape((0,), twins=True),
    'spell-skip': KeepShape((0,), twins=True),
    'spell-allow': None,
    'variety-lexicon': None,
    'calque-lexicon': None,
    'twins-sex-words': None,
    'ratchet': None,
    # A layer's dead markers and with-spoken findings by identity, recorded by
    # `linkmap check --baseline`
    # (tools/links/linkmap.py#baseline_report): no row gives a reason.
    'links-baseline': None,
    # A row names a cell by its English name, and the cell's Spanish is a
    # table row, never a record (DEC-0634).
    'cell-parts-keep': None,
    'cell-names-kept': None,
    # A row names a group of English names under one Spanish name.
    'shared-names-keep': None,
    # A row names a topic id the registry dropped: no record carries it.
    'shipped-topics-keep': None,
}
# The column that holds a keep row's reason, by header name.
NOTE = 'note'
# A record type before an id: `Type:id` (any capitalized word) or `Type id`
# (a type align.py or the engine knows, so a two-word NPC id is not read as one).
TYPED = re.compile(r'([A-Z][A-Za-z]+)(:|\s)(.+)')
SPACE_TYPES = frozenset(align.FIELDS) | {'Script', 'Cell', 'Dialogue', 'Enchanting', 'Static',
                                         'LevelledItem', 'LevelledCreature', 'Sound',
                                         'GlobalVariable', 'StartScript'}


@dataclass(frozen=True)
class KeepRow:
    """One row of a keep file: where it is, its cells and its reason."""
    layer: str
    part: str
    file: str          # repository-relative
    line: int
    cells: tuple[str, ...]
    note: str

    def where(self) -> str:
        return f'{self.file}:{self.line}'


def read_keep(path: Path, rel: str, layer: str,
              part: str) -> tuple[list[KeepRow], list[str]]:
    """A keep file's rows, and its problem when a table's reasons cannot be
    read. A record list (`.txt`) is `key # reason`; a table's header is the
    first line naming a `note` column, with or without `#`."""
    rows: list[KeepRow] = []
    text = path.read_text(encoding='utf-8')
    if path.suffix == '.txt':
        for number, line in enumerate(text.split('\n'), 1):
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            key, _hash, reason = line.partition('#')
            rows.append(KeepRow(layer, part, rel, number, (key.strip(),), reason.strip()))
        return rows, []
    header: list[str] | None = None
    unread = 0
    for number, line in enumerate(text.split('\n'), 1):
        if not line.strip():
            continue
        comment = line.lstrip().startswith('#')
        cells = [cell.strip() for cell in line.lstrip().lstrip('#').split('\t')]
        if header is None:
            if NOTE in cells:
                header = cells
            elif not comment:
                unread += 1
            continue
        if comment:
            continue
        at = header.index(NOTE)
        note = cells[at] if at < len(cells) else ''
        rows.append(KeepRow(layer, part, rel, number, tuple(cells), note))
    if unread:
        return rows, [f'{rel}: {unread} rows before any header naming a `{NOTE}` column']
    return rows, []


def named(cell: str) -> tuple[str | None, str | None, str]:
    """(type, topic, id) a key cell names; type and topic None when unsaid."""
    m = TYPED.fullmatch(cell)
    if m is None or (m.group(2) != ':' and m.group(1) not in SPACE_TYPES):
        return None, None, cell
    rtype, rest = m.group(1), m.group(3)
    if rtype == 'DialogueInfo' and ':' in rest:
        topic, _colon, rid = rest.rpartition(':')
        return rtype, topic, rid
    return rtype, None, rest


@dataclass(frozen=True)
class KeepHit:
    rtype: str | None
    topic: str | None
    row: KeepRow


@dataclass(frozen=True)
class Entry:
    """A live entry of docs/DECISIONS.md or docs/TOOLING.md."""
    token: str          # DEC-0475
    title: str
    rule: str
    rejected: str


class Logs:
    """The live entries of both logs, by token."""

    def __init__(self, texts: dict[str, str]) -> None:
        self.entries: dict[str, Entry] = {}
        for text in texts.values():
            heads = list(HEADING.finditer(text))
            for i, head in enumerate(heads):
                end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
                body = text[head.end():end]
                title = body.split('\n', 1)[0].strip()
                token = f'{head.group(1)}-{head.group(2)}'
                self.entries[token] = Entry(token, title, paragraph(body, 'Rule:'),
                                            paragraph(body, 'Rejected:'))

    @classmethod
    def load(cls, layout: Tree) -> Logs:
        return cls({kind: layout.doc(name).read_text(encoding='utf-8')
                    for kind, name in LOGS.items()})


def paragraph(body: str, label: str) -> str:
    """The text after `label` at a line start, up to the next blank line."""
    m = re.search(r'^' + re.escape(label) + r'[ \t]*(.*?)(?:\n\s*\n|\Z)', body, re.M | re.S)
    return ' '.join(m.group(1).split()) if m else ''


@dataclass(frozen=True)
class Cite:
    """A cited entry: its token, the sub-items cited, and the entry or None
    when no live entry has that number (a dead cite)."""
    token: str
    items: tuple[str, ...]
    entry: Entry | None


def cites_in(texts: list[str], logs: Logs) -> list[Cite]:
    """Each DEC-/TOOL- entry the texts cite, once, in order of first cite."""
    found: dict[str, list[str]] = {}
    for text in texts:
        for m in ENTRY_TOKEN.finditer(text):
            sub = re.fullmatch(r'(\d{4})(?:\((\d{1,2}(?:[-–]\d{1,2})?)\))?', m.group(2))
            if sub is None:
                continue  # a placeholder or a malformed token: `cites` judges those
            items = found.setdefault(f'{m.group(1)}-{sub.group(1)}', [])
            if sub.group(2) and sub.group(2) not in items:
                items.append(sub.group(2))
    return [Cite(token, tuple(items), logs.entries.get(token)) for token, items in found.items()]


def numbered_items(rule: str) -> dict[int, str]:
    """A rule's items `(1) ...`, `(2) ...`, found in order: each item ends
    where the next number starts after a space, so another entry's
    sub-item inside it (`DEC-0433(3) and (4) hold`) never splits it. Empty
    when the rule does not start its items at (1)."""
    starts: list[tuple[int, int]] = []   # (number, where its text starts)
    at = 0
    while True:
        n = len(starts) + 1
        m = re.compile(r'(?:^|(?<=\s))\(' + str(n) + r'\) ').search(rule, at)
        if m is None:
            break
        starts.append((n, m.start()))
        at = m.end()
    items: dict[int, str] = {}
    for i, (n, start) in enumerate(starts):
        end = starts[i + 1][1] if i + 1 < len(starts) else len(rule)
        items[n] = rule[start:end].strip()
    return items


def rule_items(rule: str, items: tuple[str, ...]) -> str:
    """The numbered items of a rule that a cite names; the whole rule when
    it names none, or any it names is not one of the rule's items."""
    if not items:
        return rule
    numbered = numbered_items(rule)
    wanted: list[str] = []
    for item in items:
        low, _dash, high = item.replace('–', '-').partition('-')
        for n in range(int(low), int(high or low) + 1):
            if n not in numbered:
                return rule
            if numbered[n] not in wanted:
                wanted.append(numbered[n])
    return ' '.join(wanted)


@dataclass
class Found:
    """One record's reasons outside its own note."""
    errata: list[errata.Row] = field(default_factory=list)
    errata_files: list[str] = field(default_factory=list)   # the file of each row
    leads: list[leads.Entry] = field(default_factory=list)
    keeps: list[KeepRow] = field(default_factory=list)

    def texts(self) -> list[str]:
        """Every reason text these rows give, for their cites."""
        out = [t for row in self.errata for t in (row.wrong, row.evidence)]
        out += [entry.note for entry in self.leads]
        out += [row.note for row in self.keeps]
        return out

    def __bool__(self) -> bool:
        return bool(self.errata or self.leads or self.keeps)


class Reasons:
    """The errata rows, pfp-leads rows and keep rows of the whole tree,
    indexed by lowercased record id; the logs are read on the first cite."""

    def __init__(self, layout: Tree) -> None:
        self.layout = layout
        self.errata: dict[str, list[tuple[errata.Row, str]]] = {}
        self.leads: dict[str, list[leads.Entry]] = {}
        self.keeps: dict[str, list[KeepHit]] = {}
        self.problems: list[str] = []
        self._logs: Logs | None = None
        root = layout.root
        for layer in layout.ordered():
            if layout.has(layer.id, 'errata'):
                path = layout.place(layer.id, 'errata')
                if path.is_file():
                    try:
                        for row in errata.read(path):
                            self.errata.setdefault(row.id.lower(), []).append(
                                (row, str(path.relative_to(root))))
                    except errata.ErrataError as error:
                        self.problems.append(str(error))
            if layout.has(layer.id, 'pfp-leads'):
                path = layout.place(layer.id, 'pfp-leads')
                if path.is_file():
                    entries, problems = leads.parse_table(path.read_text(encoding='utf-8'),
                                                          str(path.relative_to(root)))
                    self.problems += problems
                    for entry in entries:
                        self.leads.setdefault(entry.target.lower(), []).append(entry)
            for part in keep_parts():
                shape = KEEPS.get(part)
                if shape is None or not layout.has(layer.id, part):
                    continue
                path = layout.place(layer.id, part)
                if not path.is_file():
                    continue
                rows, problems = read_keep(path, str(path.relative_to(root)), layer.id, part)
                self.problems += problems
                for row in rows:
                    self.index_keep(shape, row)

    def index_keep(self, shape: KeepShape, row: KeepRow) -> None:
        for column in shape.records:
            if column >= len(row.cells) or not row.cells[column]:
                continue
            rtype, topic, rid = named(row.cells[column])
            rtype = rtype or shape.rtype
            if shape.type_column is not None and shape.type_column < len(row.cells):
                rtype = row.cells[shape.type_column] or rtype
            if shape.topic_column is not None and shape.topic_column < len(row.cells):
                topic = row.cells[shape.topic_column] or topic
            self.keeps.setdefault(rid.lower(), []).append(KeepHit(rtype, topic, row))

    @property
    def logs(self) -> Logs:
        if self._logs is None:
            self._logs = Logs.load(self.layout)
        return self._logs

    def of(self, rtype: str, rid: str, topic: str | None = None,
           male: str | None = None) -> Found:
        """The reasons that name the record. `male` is the male line of a
        female twin: an errata row, a lead or a record list's row names the
        male line and covers its twin."""
        found = Found()
        ids = [rid.lower()] + ([male.lower()] if male else [])

        def same_topic(theirs: str | None) -> bool:
            return not theirs or not topic or theirs.lower() == topic.lower()

        for key in ids:
            for row, path in self.errata.get(key, []):
                if row.type == rtype and same_topic(row.topic):
                    found.errata.append(row)
                    found.errata_files.append(path)
            found.leads += [entry for entry in self.leads.get(key, []) if entry.type == rtype]
        for key in ids:
            for hit in self.keeps.get(key, []):
                shape = KEEPS[hit.row.part]
                if key != ids[0] and not (shape is not None and shape.twins):
                    continue
                if ((hit.rtype is None or hit.rtype.lower() == rtype.lower())
                        and same_topic(hit.topic) and hit.row not in found.keeps):
                    found.keeps.append(hit.row)
        return found

    def cites(self, texts: list[str]) -> list[Cite]:
        return cites_in(texts, self.logs) if any('DEC-' in t or 'TOOL-' in t for t in texts) else []


def trimmed(text: str, full: bool, limit: int = CITE_TRIM) -> str:
    if full or len(text) <= limit:
        return text
    cut = text[:limit].rsplit(' ', 1)[0]
    return cut + ' ... [--full for all]'


def wrap(label: str, text: str, indent: str = '    ') -> list[str]:
    """`label text` wrapped to WIDTH, continuation lines indented past the label."""
    return textwrap.wrap(f'{label}{text}', WIDTH, initial_indent=indent,
                         subsequent_indent=indent + '  ', break_long_words=False,
                         break_on_hyphens=False) or [indent + label.rstrip()]


def lines(found: Found, cites: list[Cite], full: bool = False) -> list[str]:
    """The labelled sections of `found` and `cites`, as ctx prints them."""
    out: list[str] = []
    if found.errata:
        out.append('errata:')
        for row, path in zip(found.errata, found.errata_files):
            where = f'{path}:{row.line}' + (f'  topic {row.topic}' if row.topic else '')
            out.append(f'  {row.field}: {errata_value(row.was)} -> {errata_value(row.now)}'
                       f'  ({where}{"  lead " + row.lead if row.lead else ""}'
                       f'  {PFP_SHOWN.get(row.pfp, "PfP: not judged yet")})')
            out += wrap('wrong: ', row.wrong)
            out += wrap('evidence: ', row.evidence)
    if found.leads:
        out.append('pfp-lead:')
        for entry in found.leads:
            verdict = entry.verdict + (f' ({entry.reason})' if entry.reason else '')
            label = entry.label() + (f' -> {entry.core_id}' if entry.core_id else '')
            out.append(f'  PfP {entry.version} {label}: {verdict}')
            out += wrap('note: ', entry.note)
    if found.keeps:
        out.append('keep:')
        for row in found.keeps:
            out.append(f'  {row.where()}')
            out += wrap('', row.note)
    if cites:
        out.append('cites:')
        for cite in cites:
            shown = cite.token + (f'({",".join(cite.items)})' if cite.items else '')
            if cite.entry is None:
                out.append(f'  {shown}: dead, no live entry has this number')
                continue
            out.append(f'  {shown}. {cite.entry.title}')
            if cite.entry.rule:
                out += wrap('Rule: ', trimmed(rule_items(cite.entry.rule, cite.items), full))
            if cite.entry.rejected:
                out += wrap('Rejected: ', trimmed(cite.entry.rejected, full))
    return out


# How ctx shows an errata row's `pfp` column (tools/build/errata.py#against_pfp).
PFP_SHOWN: dict[str, str] = {
    errata.SAME: 'PfP: same fix',
    errata.DIFFERS: 'PfP: its own fix, ours yields',
    errata.OURS: 'PfP: no fix, ours applies',
}


def errata_value(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def bundle(found: Found, cites: list[Cite]) -> dict[str, Any]:
    """The same reasons as JSON, for a batch item (`batch.py extract`)."""
    out: dict[str, Any] = {}
    if found.errata:
        out['errata'] = [{'field': row.field, 'was': row.was, 'now': row.now,
                          'wrong': row.wrong, 'evidence': row.evidence, 'lead': row.lead,
                          'pfp': row.pfp}
                         for row in found.errata]
    if found.leads:
        out['pfp_leads'] = [{'version': e.version, 'verdict': e.verdict, 'reason': e.reason,
                             'note': e.note} for e in found.leads]
    if found.keeps:
        out['keeps'] = [{'file': row.where(), 'note': row.note} for row in found.keeps]
    if cites:
        out['cites'] = [{'token': c.token, 'items': list(c.items),
                         'title': c.entry.title if c.entry else None,
                         'rule': trimmed(rule_items(c.entry.rule, c.items), False)
                         if c.entry else None} for c in cites]
    return out
