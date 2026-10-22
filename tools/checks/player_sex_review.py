#!/usr/bin/env python3
"""The player-sex verdict table: one row per spoken line a sweep judged.

The layer's `player-sex-reviewed` table (tools/layout.py names its place)
records, for each Topic, Greeting, Persuasion or Voice line a reader judged,
whether it genders the player and so needs a female twin:

    plugin   the plugin directory
    id       the INFO id
    topic    the topic it sits in; it decides only for an INFO id the plugin
             uses in two topics (as the pair table's `dialogue` column)
    type     Topic, Greeting, Persuasion or Voice
    hash     `review_hash` of what the reader judged: the Spanish text and
             its result script's Choice labels
    verdict  twin (it genders the player; split it) or none (it does not)
    source   who judged it: audit, critic, grep (the A380 sweep and its
             checks), scan (a line the scan's rules flagged, read by a run),
             keep (a player-sex-keep ruling)
    words    twin rows: the words that change for a female player
    shape    twin rows: what kind of reference it is ("address noun",
             "third person", "copula+adj")
    note     why; required on a twin row

`tools/checks/player_sex_scan.py` reads it. A twin row whose line is still
unsplit is a candidate with the rule `audit`, whatever its hash: a writer
reads the whole line when it splits it. A line with no row, or whose row's
hash no longer matches, is unreviewed (unless the scan already lists it,
it is split or kept): the next sweep reads it, and `--unreviewed-out`
writes those lines in the sweep's input format (`sweep_item`). A row that
names no live line of the layer is stale and fails the scan; a row whose
line has been split stays, harmless. A line already split needs no row:
the pair table's male hash already guards it.
"""

from __future__ import annotations

import os
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tools.checks import player_sex
from tools.tree import align

Record = dict[str, Any]

COLUMNS: tuple[str, ...] = ('plugin', 'id', 'topic', 'type', 'hash', 'verdict', 'source',
                            'words', 'shape', 'note')
TWIN, NONE = 'twin', 'none'
VERDICTS: tuple[str, ...] = (TWIN, NONE)
REQUIRED: tuple[str, ...] = ('plugin', 'id', 'topic', 'type', 'hash', 'verdict', 'source')
# Required on a twin row as well.
TWIN_REQUIRED: tuple[str, ...] = ('words', 'shape', 'note')
# The shape of a twin row whose words are in a Choice label, not the text.
CHOICE_SHAPE = 'choice label'


def review_hash(text: str, labels: list[str]) -> str:
    """What a sweep judged of a line: its Spanish text and Choice labels.
    Not the pair table's male hash, which also covers the filters and the
    prev_id: a split next door moves a line's prev_id, and its verdict
    still holds."""
    return player_sex.digest([text, labels])


@dataclass(slots=True, eq=False)
class Row:
    plugin: str
    id: str
    topic: str
    type: str
    hash: str
    verdict: str
    source: str
    words: str
    shape: str
    note: str
    line: int = 0

    def fields(self) -> list[str]:
        return [self.plugin, self.id, self.topic, self.type, self.hash, self.verdict,
                self.source, self.words, self.shape, self.note]

    def stale_line(self, check: str) -> str:
        return (f"{check}: stale player-sex-reviewed:{self.line} {self.plugin} {self.id} "
                f"({self.topic}): names no line")


HEAD: list[str] = [
    "# One row per spoken line a player-sex sweep judged (STATUS A380),",
    "# read by tools/checks/player_sex_scan.py; the columns are explained in",
    "# tools/checks/player_sex_review.py. verdict twin: the line genders the",
    "# player and wants a female twin; none: it does not. A row whose hash no",
    "# longer matches the line is unreviewed again.",
    "# " + "\t".join(COLUMNS),
]


class Reviewed:
    """The table's rows, looked up by (plugin, id) and, for an INFO id the
    plugin uses in two topics, by topic."""

    def __init__(self, path: str, rows: list[Row]) -> None:
        self.path = path
        self.rows = rows
        self.by_id: dict[tuple[str, str], list[Row]] = defaultdict(list)
        for row in rows:
            self.by_id[(row.plugin.lower(), row.id.lower())].append(row)
        self.used: set[int] = set()

    def find(self, plugin: str, iid: str, topic: str, reused: bool) -> Row | None:
        """The row of a line, marked used; `reused` when the plugin has the
        id in two topics, so the topic decides."""
        found = self.by_id.get((plugin.lower(), iid.lower()), [])
        if reused or len(found) > 1:
            found = [r for r in found if r.topic.lower() == topic.lower()]
        if not found:
            return None
        self.used.add(id(found[0]))
        return found[0]

    def stale(self) -> list[Row]:
        return [row for row in self.rows if id(row) not in self.used]


def read(path: str) -> Reviewed:
    """The table; a missing file has no rows. Two rows for one line, a bad
    verdict and a missing field are errors."""
    rows: list[Row] = []
    if not path or not os.path.exists(path):
        return Reviewed(path, rows)
    header = False
    seen: dict[tuple[str, str, str], int] = {}
    with open(path, encoding='utf-8') as stream:
        for number, raw in enumerate(stream, 1):
            body = raw.rstrip('\n')
            if not body.strip():
                continue
            if body.lstrip().startswith('#'):
                named = tuple(p.strip() for p in body.lstrip().lstrip('#').split('\t'))
                header = header or named == COLUMNS
                continue
            parts = [p.strip() for p in body.split('\t')]
            if len(parts) != len(COLUMNS):
                raise ValueError(f"{path}:{number}: need " + "<TAB>".join(COLUMNS))
            values = dict(zip(COLUMNS, parts))
            if values['verdict'] not in VERDICTS:
                raise ValueError(f"{path}:{number}: verdict must be twin or none")
            needed = REQUIRED + (TWIN_REQUIRED if values['verdict'] == TWIN else ())
            for name in needed:
                if not values[name]:
                    raise ValueError(f"{path}:{number}: {name} is required")
            key = (values['plugin'].lower(), values['id'].lower(), values['topic'].lower())
            if key in seen:
                raise ValueError(f"{path}:{number}: duplicate row, already at line {seen[key]}")
            seen[key] = number
            rows.append(Row(*parts, line=number))
    if not header:
        raise ValueError(f"{path}: no `# " + "<TAB>".join(COLUMNS) + "` header line")
    return Reviewed(path, rows)


def write(path: str, rows: list[Row]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text('\n'.join(HEAD + ['\t'.join(r.fields()) for r in rows]) + '\n',
                          encoding='utf-8')


# --- the next sweep's input -----------------------------------------------------

# The English words that may concern the player, and a vocative shape in the
# Spanish: the sweep's readers start from these (tmp/audit/ps/build_audit.py
# of STATUS A380 wrote the same fields).
EN_WORDS: tuple[str, ...] = (
    'you', 'your', 'yours', 'yourself', 'he', 'him', 'his', 'himself', 'outlander',
    'stranger', 'friend', 'sera', 'muthsera', 'serjo', 'sir', 'lad', 'nerevarine',
    'incarnate', 'hero')
EN_RE = re.compile(r'(?i)(?<![\w%])(?:' + '|'.join(EN_WORDS) + r')(?!\w)'
                   r'|%pc(?:name|race|class|rank)(?!\w)')
WORD = r"[^\W\d_][\w'-]*"
PHRASE = rf"{WORD}(?:\s+{WORD}){{0,2}}"
VOC_AFTER = re.compile(rf",\s*(?:%PCName|{PHRASE})\s*[.!?;:…]", re.IGNORECASE)
VOC_BEFORE = re.compile(rf"(?:^|[.!?;:¡¿…]\s*|[¡¿])\s*(?:%PCName|{PHRASE})\s*,", re.IGNORECASE)


def vocative(text: str) -> list[str]:
    hits = [m.group(0).strip() for m in VOC_AFTER.finditer(text)]
    hits += [m.group(0).strip() for m in VOC_BEFORE.finditer(text)]
    return hits


def read_npc_info(dirs: list[Path]) -> dict[str, tuple[str, str]]:
    """Lowercased NPC id -> (race, "Female" or "Male")."""
    out: dict[str, tuple[str, str]] = {}
    for directory in dirs:
        for path in sorted(directory.glob('*_Npc.json')):
            for rec in align.read_json(str(path)):
                if rec.get('type') == 'Npc':
                    sex = 'Female' if 'FEMALE' in str(rec.get('npc_flags') or '') else 'Male'
                    out[str(rec.get('id') or '').lower()] = (str(rec.get('race') or ''), sex)
    return out


def sweep_item(plugin: str, rec: Record, topic: str, kind: str, english: str,
               labels: list[str], npc_info: dict[str, tuple[str, str]],
               notes: list[str]) -> dict[str, Any]:
    """One line as a sweep reads it, in the audit slices' format."""
    speaker = str(rec.get('speaker_id') or '')
    race, sex = npc_info.get(speaker.lower(), ('', ''))
    cond_sex = str((rec.get('data') or {}).get('speaker_sex') or '')
    text = str(rec.get('text') or '')
    return {
        'plugin': plugin, 'id': str(rec.get('id') or ''), 'type': kind, 'topic': topic,
        'speaker_id': speaker,
        'speaker_race': str(rec.get('speaker_race') or '') or race,
        'speaker_sex': cond_sex if cond_sex in ('Male', 'Female') else sex,
        'speaker_class': str(rec.get('speaker_class') or ''),
        'speaker_faction': str(rec.get('speaker_faction') or ''),
        'english': english, 'spanish': text, 'choices': labels,
        'why': {'en_words': sorted({m.group(0).lower() for m in EN_RE.finditer(english)}),
                'vocative': vocative(text), 'choices': bool(labels)},
        'notes': notes,
        'hash': review_hash(text, labels),
    }
