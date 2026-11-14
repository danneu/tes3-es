"""What a voiced line's recording says, where its record says otherwise.

A layer's `said` table (tools/layout.py) names, per DialogueInfo, the
English its actor speaks when the record's text is something else: a typo
of the transcript, a shorter subtitle, a cry spelled another way. That
English is what the line translates (DEC-0538), so `tools/tree/align.py`
writes it into the aligned table's `said` column, the translation checks
read it (`tools/tree/aligned.py#said_english`), and a mod layer's build
matches the parent's Spanish to the mod's English through it
(`tools/mods/generate.py#Generator.half`). The master's text stays in `en`
for every structural use.

Columns: topic, id, english, source, note. The topic is the line's topic
as the aligned table names it; a player-sex twin `<id>F` takes its line's
row. `source` is a comma list of what shows the recording's words:
`pfp` (Patch for Purists transcribes it), `comment` (the record's script
comment quotes the wav), `ear` (the owner listened). Lines starting with
`#` are comments.

A mod's own rewrites of voiced lines are found here too (`rewrites`), so
the `said` check can require a verdict on each (tools/checks/said.py).
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tools.layout import Tree
from tools.mods import merge
from tools.tree.fold import engine_fold

Key = tuple[str, str]  # (topic by the engine's fold, info id)
SOURCES: frozenset[str] = frozenset({'pfp', 'comment', 'ear'})
COLUMNS: tuple[str, ...] = ('topic', 'id', 'english', 'source', 'note')
KEEP_COLUMNS: tuple[str, ...] = ('topic', 'id', 'english', 'note')


@dataclass(frozen=True)
class Said:
    """One row: the line `id` under `topic` speaks `english`."""
    topic: str
    id: str
    english: str
    sources: tuple[str, ...]
    note: str
    where: str

    @property
    def key(self) -> Key:
        return (engine_fold(self.topic), self.id)


def flat(text: str) -> str:
    """A text with its runs of whitespace as one space, for comparing."""
    return ' '.join(text.split())


def table(text: str, name: str, columns: tuple[str, ...]) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """The data rows of a tab-separated table under `columns`, each with
    where it sits, and its malformed lines. `#` lines are comments."""
    rows: list[tuple[str, list[str]]] = []
    problems: list[str] = []
    header_seen = False
    for number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.startswith('#'):
            continue
        cells, where = raw.split('\t'), f'{name}:{number}'
        if header_seen and columns[-1] == 'note' and len(cells) == len(columns) - 1:
            cells.append('')  # an empty note whose tab an editor trimmed
        if not header_seen:
            header_seen = True
            if tuple(cells) != columns:
                problems.append(f'{where}: the header is not ' + ' '.join(columns))
        elif len(cells) != len(columns):
            problems.append(f'{where}: {len(cells)} columns, not {len(columns)}')
        elif not all(cells[:3]):
            problems.append(f'{where}: topic, id and english are required')
        else:
            rows.append((where, cells))
    return rows, problems


def keyed(found: Iterable[Said], problems: list[str]) -> dict[Key, Said]:
    """The rows by key; a key listed twice is a problem."""
    out: dict[Key, Said] = {}
    for row in found:
        if row.key in out:
            problems.append(f'{row.where}: {row.topic} {row.id} is listed twice')
        else:
            out[row.key] = row
    return out


def parse(text: str, name: str) -> tuple[dict[Key, Said], list[str]]:
    """The rows of one `said` table by key, and what is wrong with the rest."""
    cells, problems = table(text, name, COLUMNS)
    found: list[Said] = []
    for where, (topic, rid, english, source, note) in cells:
        sources = tuple(part.strip() for part in source.split(','))
        unknown = [part for part in sources if part not in SOURCES]
        if unknown:
            problems.append(f'{where}: unknown source {", ".join(unknown)} '
                            f'(known: {", ".join(sorted(SOURCES))})')
            continue
        found.append(Said(topic, rid, english, sources, note, where))
    return keyed(found, problems), problems


def read(layout: Tree, layer: str | None) -> tuple[dict[Key, Said], list[str]]:
    """Every row along the layer's ancestry, parents first."""
    return from_texts(layout, [(path, path.read_text(encoding='utf-8'))
                               for path in tables(layout, layer)])


def tables(layout: Tree, layer: str | None) -> list[Path]:
    """The `said` tables along the layer's ancestry, parents first."""
    return [layout.place(item.id, 'said') for item in layout.ancestry(layer)
            if layout.has(item.id, 'said')]


def from_texts(layout: Tree, texts: list[tuple[Path, str]]) -> tuple[dict[Key, Said], list[str]]:
    """`read` of the tables' contents the caller read (`tables`), in order."""
    rows: dict[Key, Said] = {}
    problems: list[str] = []
    for path, text in texts:
        found, bad = parse(text, str(path.relative_to(layout.root)))
        rows.update(found)
        problems += bad
    return rows, problems


def line_key(topic: str, rid: str, match: str) -> Key:
    """The row key an aligned DialogueInfo row takes: a player-sex twin
    speaks over its line's recording, so it takes its line's row. A twin's
    suffix is `F` or `f`: the aligned table keeps each plugin's spelling."""
    if match == 'player-sex-copy' and rid[-1:] in ('F', 'f'):
        rid = rid[:-1]
    return (engine_fold(topic), rid)


def apply(rows: Iterable[dict[str, Any]], table: dict[Key, Said]) -> None:
    """Set the `said` field of each aligned DialogueInfo text row the table
    names; every other row's is empty."""
    for row in rows:
        found = None
        if row['type'] == 'DialogueInfo' and row['field'] == 'text':
            found = table.get(line_key(row['topic'], row['id'], row.get('match', '')))
        row['said'] = found.english if found is not None else ''


@dataclass(frozen=True)
class Rewrite:
    """A voiced line whose mod record keeps the master's recording but gives
    it other words."""
    topic: str
    id: str
    sound: str
    master: str
    mod: str

    @property
    def key(self) -> Key:
        return (engine_fold(self.topic), self.id)


def infos(records: Iterable[dict[str, Any]]) -> dict[Key, dict[str, Any]]:
    """Each DialogueInfo by key, the last definition winning."""
    out: dict[Key, dict[str, Any]] = {}
    topic = ''
    for rec in records:
        if rec.get('type') == 'Dialogue':
            topic = str(rec.get('id') or '')
        elif rec.get('type') == 'DialogueInfo':
            out[(engine_fold(topic), str(rec.get('id') or ''))] = rec
    return out


def sound(rec: dict[str, Any]) -> str:
    return str(rec.get('sound_path') or '').replace('/', '\\').lower()


def rewrites(masters: dict[Key, dict[str, Any]],
             mod: Iterable[dict[str, Any]]) -> list[Rewrite]:
    """The mod's DialogueInfo records that play the same recording as the
    master's record of their key with other text. A deleted record, a new
    one and one on another recording are no rewrite: they are the mod's
    logic, which its layer keeps."""
    out: list[Rewrite] = []
    topic = ''
    for rec in mod:
        if rec.get('type') == 'Dialogue':
            topic = str(rec.get('id') or '')
            continue
        if rec.get('type') != 'DialogueInfo' or merge.deleted(rec):
            continue
        rid = str(rec.get('id') or '')
        master = masters.get((engine_fold(topic), rid))
        if master is None or not sound(rec) or sound(rec) != sound(master):
            continue
        before, after = str(master.get('text') or ''), str(rec.get('text') or '')
        if flat(before) != flat(after):
            out.append(Rewrite(topic, rid, sound(rec), before, after))
    return out


def parse_keep(text: str, name: str) -> tuple[dict[Key, Said], list[str]]:
    """A mod layer's `said-keep` rows (topic, id, english, note): rewrites
    its parent does not follow, `english` being the mod's text and `note`,
    required, why."""
    cells, problems = table(text, name, KEEP_COLUMNS)
    found: list[Said] = []
    for where, (topic, rid, english, note) in cells:
        if not note.strip():
            problems.append(f'{where}: a kept rewrite needs a note saying why')
            continue
        found.append(Said(topic, rid, english, (), note, where))
    return keyed(found, problems), problems


def keep_rows(path: Path) -> tuple[dict[Key, Said], list[str]]:
    """`parse_keep` of the file at `path`; none when it does not exist."""
    if not path.is_file():
        return {}, []
    return parse_keep(path.read_text(encoding='utf-8'), path.name)
