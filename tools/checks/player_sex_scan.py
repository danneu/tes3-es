#!/usr/bin/env python3
"""The lines a player-sex split pass works on: the verdict table's twins.

Usage:
    python3 -m tools.checks.player_sex_scan [--layer <id>] [--out <tsv>]
            [--topics <topic>[,<topic>...]] [--report <tsv>]
            [--unreviewed-out <jsonl>]

DEC-0388 splits a Topic, Greeting, Persuasion or Voice line that
genders the player into a male line and a female twin. The layer's
`player-sex-reviewed` table (tools/checks/player_sex_review.py) holds one
verdict per spoken line a reader judged: twin (it genders the player) or
none, hashed on the line's text and Choice labels. This scan reads no
Spanish for itself; it sorts every spoken line of a split kind into
exactly one class (`classify`), in this order:
  split        the line tests PcSex: a split male line or its twin; the
               pair table guards it (tools/checks/player_sex.py);
  male only    a `SameSex` filter and the speaker's known sex give it to a
               male player (`fixed_player_sex`);
  vanilla pair its English is the unfiltered half of a vanilla pair split
               by PcSex: a female-player line under exactly its conditions,
               speaker sex and disposition included, comes before it in the
               topic (`sex_paired`);
  candidate    a current twin verdict on an unsplit line: the work left;
  female only  a current twin verdict on a line a `SameSex` filter gives to
               a female player: not split, its Spanish feminine in place.
               The verdict is the record that a reader judged that text,
               and its hash sends an edited line back to review; the
               summary lists those ids;
  none         a current none verdict;
  full slots   a current full-slots verdict: the line stays one line, every
               filter slot taken, its published clip speaking for it
               (DEC-0390(4));
  unreviewed   anything else: no row, a row whose hash is for another
               text (a twin row too), or a none row with no note on a line
               that addresses the player as some split twin makes
               feminine ("Amigo de Sangre", `doubted_address`): the note
               is the ruling that the address is no one's or not hers
               (`player_sex_review none --note`). The scan prints their count ("N
               unreviewed lines"), names them as plugin|id|topic (the first
               few, `unreviewed_lines`) and how to judge them, and
               `--unreviewed-out` writes them as JSON Lines, the next
               sweep's input. The scan still exits 0 for them, since a sweep
               runs it to list them, but the check set fails on any
               (tools/checks/runner.py#metrics; RUN-A385).
No other rule lets a line through: the regex rules that once found
candidates and excused false hits are retired (RUN-A389), so a line
genders the player only by its verdict.

The scan exits 1 on a table row that names no line (on a scan of every
topic; a row whose line is split stays); on a full-slots row whose line,
as built, tests PcSex, leaves a filter slot index free, or plays no
published clip that says its text (`review.full_slots_problem`), checked
before a split line is passed by, so a slot that frees later fails the
row; and on a female twin whose
Choice labels still equal its male line's though the male line's twin
verdict is about them: its shape is "choice label", or a piece of its
words occurs in a label (`twin_labels_unchanged`). `split` copies the male
line's result script, so a label nobody reworded keeps "Soy el
Nerevarine" (RUN-A379).

The output is a TSV whose first three columns name the line as `split`
reads them:
  plugin      the plugin directory
  male_id     the line
  dialogue    its topic, only for an INFO id reused in two topics
  topic       the topic it sits in
  kind        Topic, Greeting, Persuasion or Voice
  filters     how many filter slots it uses; 6 leaves no room for PcSex
  sound       "voiced" when it has a sound file
  clip        "es" when that sound file has a Spanish clip
              (the layer's voice provenance): its text waits for the clip
  speaker_sex "pair" when the line is a half of a speaker-sex pair
              (DEC-0274; aligned.tsv matches the copy `sex-copy`),
              which a split turns into a chain of four (DEC-0390(3))
  protected   the record lists that name the line (spell-nofix,
              variety-keep): `split` refuses it unless the owner approves
              it with `--allow-protected <id>` (DEC-0003)
  words, shape, why, source
              the twin verdict: what changes for a female player, the
              kind of reference, the reader's reason and who judged it
  choices     the Choice labels of the result script, " | "-separated
  english     the aligned English
  spanish     the current Spanish
The list is written under tmp/, never tracked: it shrinks as pairs land,
so a committed copy would go stale.
`--topics` keeps only the lines of those topics (case-insensitive).
`--report` also writes the twins' ids (`<male_id>F`, `<male_id>F@<topic>`
for an INFO id reused in two topics, which batch-extract reads as that
topic's line only) as a batch-extract report (type, id, field, category
player_sex.REPORT_CATEGORY, match, snippet), for after the split: a text
row unless the verdict's shape is "choice label", and a script_text row
when it is or a piece of the words occurs in a label (`report_rows`). The
match is the verdict, so each batch item's flags carry its words, shape
and why.

Needs `just align` (the English dumps and the aligned table). Prints the
counts by kind, voiced, clip, full filters and speaker-sex pairs, the
classes, and the protected lines.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Set as AbstractSet
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.layout import Tree, tree
from tools.checks import player_sex, player_sex_review as review
from tools.tree import align, markers
from tools.voice.voice_stale import clip_key
from tools.tree.english import load as load_english

Record = dict[str, Any]

SPLIT_KINDS: frozenset[str] = frozenset({"Topic", "Greeting", "Persuasion", "Voice"})
MAX_FILTERS = 6
CHOICE_RE = re.compile(r'"([^"]*)"')

# The classes of `classify`, one per spoken line of a split kind.
SPLIT = 'already tests PcSex'
MALE_ONLY = 'male player only (SameSex)'
VANILLA_PAIR = 'English half of a vanilla PcSex pair'
CANDIDATE = 'candidate (current twin verdict)'
FEMALE_ONLY = 'female player only (SameSex), feminine in place'
NONE = 'current none verdict'
FULL_SLOTS = 'current full-slots verdict'
UNREVIEWED = 'unreviewed'
CLASSES: tuple[str, ...] = (SPLIT, MALE_ONLY, VANILLA_PAIR, CANDIDATE, FEMALE_ONLY, NONE,
                            FULL_SLOTS, UNREVIEWED)


def choices(script: str) -> list[str]:
    """The Choice labels of a result script."""
    if not re.search(r'(?i)\bchoice\b', script):
        return []
    return CHOICE_RE.findall(script)


# --- what decides a line ------------------------------------------------------

def tests_pc_sex(rec: Record) -> bool:
    return any(f.get('function') == align.PC_SEX for f in rec.get('filters') or [])


def for_female_player(rec: Record) -> bool:
    """Whether a line fires for a female player only: `PcSex Equal 1`, as a
    female twin tests it (align.PC_SEX)."""
    return any(f.get('function') == align.PC_SEX and f.get('comparison') == 'Equal'
               and (f.get('value') or {}).get('data') == 1 for f in rec.get('filters') or [])


SAME_SEX = 'SameSex'


def fixed_player_sex(rec: Record, female_npcs: AbstractSet[str],
                     npcs: AbstractSet[str]) -> int | None:
    """The player sex a line fires for, 0 male or 1 female, when a `SameSex`
    filter and the speaker's known sex fix it; None otherwise.

    The speaker's sex is the line's speaker_sex condition, or the FEMALE
    flag of its speaker NPC (`npcs` and `female_npcs`, lowercased ids).
    """
    same = None
    for f in rec.get('filters') or []:
        value = f.get('value') or {}
        if f.get('function') != SAME_SEX or value.get('type') != 'Integer':
            continue
        if f.get('comparison') == 'Equal':
            same = value.get('data') == 1
        elif f.get('comparison') == 'NotEqual':
            same = value.get('data') != 1
    if same is None:
        return None
    sex = str((rec.get('data') or {}).get('speaker_sex') or '')
    speaker = str(rec.get('speaker_id') or '').lower()
    if sex in align.SEXES:
        female = sex == 'Female'
    elif speaker in npcs:
        female = speaker in female_npcs
    else:
        return None
    return int(female == same)


def classify(rec: Record, fixed: int | None, paired: bool, row: review.Row | None,
             current_hash: str, doubted: bool = False) -> str:
    """The one class of CLASSES a spoken line of a split kind falls in; the
    module docstring gives the order. `fixed` is `fixed_player_sex`,
    `paired` whether its English is a vanilla pair's unfiltered half, `row`
    its verdict row, `current_hash` the line's `review_hash` now, and
    `doubted` whether it addresses the player as a split twin does
    (`doubted_address`): such a none verdict counts only with a note."""
    if tests_pc_sex(rec):
        return SPLIT
    if fixed == 0:
        return MALE_ONLY
    if paired:
        return VANILLA_PAIR
    if row is None or row.hash != current_hash:
        return UNREVIEWED
    if row.verdict == review.TWIN:
        return FEMALE_ONLY if fixed == 1 else CANDIDATE
    if row.verdict == review.FULL_SLOTS:
        return FULL_SLOTS
    if doubted and not row.note.strip():
        return UNREVIEWED
    return NONE


# --- addresses a split twin makes feminine -----------------------------------

ADDRESS_WORD = r"[^\W\d_][\w'-]*"
ADDRESS_PHRASE = rf"{ADDRESS_WORD}(?:\s+{ADDRESS_WORD}){{0,2}}"
# A form of address, loosely: up to three words set off by a comma at the end
# of a sentence ("¿Qué puedo hacer por ti, Amigo de Sangre?"), or opening the
# line or a "¡"/"¿" clause ("¡Amigo, ven!", "Estás perdido, ..."). A phrase
# matters only when a split twin changes it (`twin_addresses`), so a clause
# that is no address costs nothing. Not before a semicolon or a colon, which
# end list items ("rango dos, novicio;").
ADDRESS_END = re.compile(rf",\s*({ADDRESS_PHRASE})\s*[.!?…]")
ADDRESS_START = re.compile(rf"[¡¿]\s*({ADDRESS_PHRASE})\s*,")
ADDRESS_OPENING = re.compile(rf"\s*({ADDRESS_PHRASE})\s*,")
# A masculine ending and its feminine: "amigo" -> "amiga", "señor" ->
# "señora", "campeón" -> "campeona", "bretón" -> "bretona", "francés" -> "francesa".
FEMININE_ENDINGS: tuple[tuple[str, str], ...] = (
    ('o', 'a'), ('or', 'ora'), ('ón', 'ona'), ('és', 'esa'), ('án', 'ana'))
TEXT_WORDS = re.compile(r"[^\W\d_]+")


def addresses(text: str) -> set[str]:
    """The forms of address of a text, lowercased, words single-spaced."""
    if ',' not in text:
        return set()
    shown = markers.shown(text) if '@' in text else text
    found = [m.group(1) for m in ADDRESS_END.finditer(shown)]
    opening = ADDRESS_OPENING.match(shown)
    found += [opening.group(1)] if opening else []
    if '¡' in shown or '¿' in shown:
        found += [m.group(1) for m in ADDRESS_START.finditer(shown)]
    return {' '.join(TEXT_WORDS.findall(a.lower())) for a in found} - {''}


def made_feminine(word: str, twin_words: set[str]) -> bool:
    """Whether a twin writes the feminine of `word` and not `word` itself."""
    return word not in twin_words and any(
        word.endswith(male) and word[:-len(male)] + female in twin_words
        for male, female in FEMININE_ENDINGS)


def twin_addresses(male: str, twin: str) -> set[str]:
    """The forms of address of a split male line that its twin makes
    feminine: an address of the male line the twin lacks, one of whose
    words the twin writes only in the feminine ("amigo de sangre")."""
    twin_words = set(TEXT_WORDS.findall(markers.shown(twin).lower()))
    return {a for a in addresses(male) - addresses(twin)
            if any(made_feminine(w, twin_words) for w in a.split())}


def doubted_address(text: str, feminized: set[str]) -> list[str]:
    """The forms of address of a line that some split twin makes feminine:
    a none verdict on it contradicts that split unless its note says why
    (RUN-A380's audit marked Lord Irarak's "¿Qué puedo hacer por ti, Amigo
    de Sangre?" none though Greeting 2 splits the same address)."""
    return sorted(addresses(text) & feminized)


def twin_labels_unchanged(male: Record, twin: Record, row: review.Row | None) -> bool:
    """Whether a female twin's Choice labels still equal its male line's
    though the male line's twin verdict is about them: its shape is
    CHOICE_SHAPE or a piece of its words occurs in a label.

    A twin split before the verdict table whose male line has no twin row
    gets no Choice-label check."""
    if row is None or row.verdict != review.TWIN:
        return False
    labels = choices(str(male.get('script_text') or ''))
    if not labels or choices(str(twin.get('script_text') or '')) != labels:
        return False
    return row.shape == review.CHOICE_SHAPE or review.names_any(row.words, labels)


def read_npcs(dirs: list[Path]) -> tuple[set[str], set[str]]:
    """(every NPC id, the female ones), lowercased, from the plugin dirs."""
    npcs: set[str] = set()
    female: set[str] = set()
    for directory in dirs:
        for path in sorted(directory.glob('*_Npc.json')):
            for rec in align.read_json(str(path)):
                if rec.get('type') == 'Npc':
                    iid = str(rec.get('id') or '').lower()
                    npcs.add(iid)
                    female.discard(iid)
                    if 'FEMALE' in str(rec.get('npc_flags') or ''):
                        female.add(iid)
    return npcs, female


def conditions(rec: Record, drop_sex: bool) -> str:
    """When an English line fires, with or without its PcSex filter."""
    kept = [f for f in rec.get('filters') or []
            if not (drop_sex and f.get('function') == align.PC_SEX)]
    keyed = sorted(str((f.get('filter_type'), f.get('function'), f.get('comparison'),
                        f.get('id'), json.dumps(f.get('value'), sort_keys=True)))
                   for f in kept)
    data = rec.get('data') or {}
    return json.dumps([[rec.get(k, '') for k in align.SIG_FIELDS],
                       data.get('speaker_rank'), data.get('player_rank'), keyed])


@dataclass
class English:
    """The English DialogueInfos by id, and the halves of vanilla sex pairs."""
    by_id: dict[str, list[tuple[str, Record]]]
    paired: set[tuple[str, str]]

    def is_paired(self, iid: str, aligned_en: str) -> bool:
        """Whether the English of `iid` is a half of a vanilla PcSex pair."""
        found = self.by_id.get(iid, [])
        match = next(((t, r) for t, r in found
                      if aligned_en and str(r.get('text') or '').strip() == aligned_en.strip()),
                     found[-1] if found else None)
        return match is not None and (match[0], iid) in self.paired


def read_english(masters: list[Path]) -> English:
    by_id: dict[str, list[tuple[str, Record]]] = defaultdict(list)
    by_topic: dict[str, list[Record]] = defaultdict(list)
    for path in masters:
        topic = ''
        for rec in load_english(path):
            if rec.get('type') == 'Dialogue':
                topic = str(rec.get('id') or '').lower()
            elif rec.get('type') == 'DialogueInfo':
                by_id[str(rec.get('id'))].append((topic, rec))
                by_topic[topic].append(rec)
    paired: set[tuple[str, str]] = set()
    for topic, recs in by_topic.items():
        paired.update((topic, str(r.get('id'))) for r in sex_paired(recs))
    return English(dict(by_id), paired)


def fires_when(rec: Record, drop_sex: bool) -> str:
    """Every condition of an English line, its speaker's sex and the
    disposition it needs included (`conditions` leaves those out)."""
    data = rec.get('data') or {}
    return json.dumps([conditions(rec, drop_sex), data.get('speaker_sex'),
                       data.get('disposition')])


def sex_paired(recs: list[Record]) -> list[Record]:
    """The lines of one English topic, in file order, that are a half of a
    vanilla PcSex pair: each line that tests PcSex, and each line after a
    female-player line that fires under exactly its other conditions. The
    engine takes the first line that fires, so a woman hears the earlier
    line and only a man reaches the later one. A female line at another
    disposition or for the other speaker sex covers nobody: "What is it,
    lass?" at 50 does not keep a woman from the Nord's "Get out of here,
    before you get hurt!" at 0 (RUN-A386).

    A check keyed on shared recordings (an unsplit line on a split line's
    clip) was rejected: it catches only lines whose clip happens to carry a
    split line."""
    out: list[Record] = []
    female: set[str] = set()
    for r in recs:
        if tests_pc_sex(r):
            out.append(r)
            if for_female_player(r):
                female.add(fires_when(r, True))
        elif female and fires_when(r, False) in female:
            out.append(r)
    return out


def read_aligned(path: Path) -> tuple[dict[tuple[str, str], str], set[tuple[str, str]]]:
    """(lowercased id, lowercased Spanish topic) -> the English text, and the
    keys aligned as speaker-sex copies (`align.MATCH_SEX_COPY`)."""
    out: dict[tuple[str, str], str] = {}
    sex_copies: set[tuple[str, str]] = set()
    csv.field_size_limit(sys.maxsize)
    with path.open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream, delimiter='\t', quoting=csv.QUOTE_NONE):
            if row['type'] == 'DialogueInfo' and row['field'] == 'text':
                key = (row['id'].lower(), (row.get('topic') or '').lower())
                out[key] = row['en']
                if row.get('match') == align.MATCH_SEX_COPY:
                    sex_copies.add(key)
    return out, sex_copies


def speaker_sex_pair(records: list[Record], pos: int, topic: str,
                     sex_copies: set[tuple[str, str]]) -> bool:
    """True when the line at `pos` is a half of a speaker-sex pair
    (DEC-0274): it, or the line right after it, is aligned as a
    speaker-sex copy and copies the line before it by place and filters
    (`align.speaker_sex_copy_of`). Place and filters alone are not enough:
    two vanilla lines that differ only by speaker sex, each with its own
    English, match them too, and are no copy (Regression, RUN-A376:
    5856306951826118985 and four more were held as pairs).

    Not `align.COPY_MATCHES`: it holds `player-sex-copy` too, so a female
    twin would count as a speaker-sex pair."""
    rec = records[pos]
    prev = records[pos - 1] if pos else None
    nxt = records[pos + 1] if pos + 1 < len(records) else None

    def copied(copy: Record, of: Record | None) -> bool:
        return ((str(copy.get('id') or '').lower(), topic.lower()) in sex_copies
                and align.speaker_sex_copy_of(copy, of) is not None)
    return copied(rec, prev) or (nxt is not None and copied(nxt, rec))


def read_clips(path: Path) -> set[str]:
    """The lowercased clip keys that have a Spanish clip."""
    if not path.is_file():
        return set()
    with path.open(encoding='utf-8') as stream:
        data: dict[str, dict[str, object]] = json.load(stream)
    return {key.lower() for key, entry in data.items() if 'text' in entry}


def clean(text: str) -> str:
    return re.sub(r'[\t\r\n]+', ' ', text or '')


COLUMNS: tuple[str, ...] = (
    'plugin', 'male_id', 'dialogue', 'topic', 'kind', 'filters', 'sound', 'clip',
    'speaker_sex', 'protected', 'words', 'shape', 'why', 'source', 'choices', 'english',
    'spanish')


@dataclass
class Candidate:
    plugin: str
    male_id: str
    dialogue: str
    topic: str
    kind: str
    filters: int
    sound: str
    clip: str
    speaker_sex: str
    verdict: review.Row
    choices: list[str]
    english: str
    spanish: str
    protected: str = ''

    def row(self) -> list[str]:
        v = self.verdict
        return [self.plugin, self.male_id, self.dialogue, self.topic, self.kind,
                str(self.filters), self.sound, self.clip, self.speaker_sex, self.protected,
                v.words, v.shape, v.note, v.source, ' | '.join(self.choices),
                clean(self.english), clean(self.spanish)]


# The layer's lists of records no script rewrites, as `split` reads them
# (tools/checks/variety.py#protected_lists).
PROTECTED_LISTS: tuple[str, ...] = ('spell-nofix', 'variety-keep')


def read_list(path: Path) -> set[str]:
    """The lower-cased `Type:id` keys of a record list, as
    tools/checks/variety.py#read_skip reads it (not imported: it would load
    the spelling module into every scan)."""
    if not path.is_file():
        return set()
    with path.open(encoding='utf-8') as stream:
        return {line.split('#', 1)[0].strip().lower() for line in stream} - {''}


def protected_by(iid: str, lists: dict[str, set[str]]) -> str:
    """The record lists that name a line, comma-separated: `split` refuses
    it without the owner's `--allow-protected`. A twin counts under its
    male line's row (align.listed_key)."""
    key = f'dialogueinfo:{iid}'.lower()
    return ', '.join(name for name, listed in lists.items()
                     if align.listed_key(key, listed) is not None)


@dataclass
class Unreviewed:
    """A spoken line no verdict covers, as the next sweep reads it."""
    plugin: str
    topic: str
    kind: str
    rec: Record
    english: str
    labels: list[str]
    notes: list[str]


@dataclass
class Scan:
    """What one scan found: the candidates, how many lines fell in each
    class of CLASSES, the ids of the twin-verdict lines that fire for a
    female player only, the female twins whose Choice labels its male
    line's verdict wants changed but which equal the male line's, the
    full-slots rows that do not hold (`check_full_slots`), the lines no
    current verdict covers, and, only on a scan of every topic, the
    reviewed table's rows naming no line and its rows that repeat a donor
    layer's, each with that one (`ModTables.repeated`).
    """
    candidates: list[Candidate]
    classes: Counter[str]
    female_only: list[str] = field(default_factory=list)
    twin_choices: list[str] = field(default_factory=list)
    full_slots: list[str] = field(default_factory=list)
    unreviewed: list[Unreviewed] = field(default_factory=list)
    stale_reviewed: list[review.Row] = field(default_factory=list)
    repeated: list[tuple[review.Row, review.Row]] = field(default_factory=list)


def scan(layer: str, topics: set[str]) -> Scan:
    """Sort every spoken line of a split kind into its class (`classify`);
    a mod layer's are the lines its plugin writes (`mod_scan`)."""
    layout = tree()
    if layout.layer(layer).mod is not None:
        return mod_scan(layer, topics)
    lists = {name: read_list(layout.place(layer, name)) for name in PROTECTED_LISTS
             if layout.has(layer, name)}
    ancestry = [d for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
    npcs, female_npcs = read_npcs(ancestry)
    english = read_english([layout.english(m) for m in layout.layer(layer).masters])
    aligned, sex_copies = read_aligned(layout.aligned(layer))
    clips = read_clips(layout.place(layer, 'voice-provenance'))
    published = review.published_texts(layer)
    reviewed = review.read(str(layout.place(layer, 'player-sex-reviewed')))
    found = Scan([], Counter())
    plugins: list[tuple[str, list[tuple[str, list[Record], int]], Counter[str]]] = []
    feminized: set[str] = set()
    for directory in layout.plugin_dirs(layer):
        lines: list[tuple[str, list[Record], int]] = []
        seen: Counter[str] = Counter()
        for path in sorted(directory.glob('*_Dialogue/*.json')):
            records: list[Record] = align.read_json(str(path))
            topic = ''
            for pos, rec in enumerate(records):
                if rec.get('type') == 'Dialogue':
                    topic = str(rec.get('id') or '')
                elif rec.get('type') == 'DialogueInfo' and not align.deleted(rec):
                    lines.append((topic, records, pos))
                    seen[str(rec.get('id') or '').lower()] += 1
                    iid = str(rec.get('id') or '')
                    if pos and for_female_player(rec) and iid.endswith(align.TWIN_SUFFIX) \
                            and records[pos - 1].get('id') == iid[:-len(align.TWIN_SUFFIX)]:
                        feminized |= twin_addresses(str(records[pos - 1].get('text') or ''),
                                                    str(rec.get('text') or ''))
        plugins.append((directory.name, lines, seen))
    for plugin, lines, seen in plugins:
        for topic, records, pos in lines:
            rec = records[pos]
            kind = str((rec.get('data') or {}).get('dialogue_type') or '')
            if kind not in SPLIT_KINDS or (topics and topic.lower() not in topics):
                continue
            text = str(rec.get('text') or '')
            labels = choices(str(rec.get('script_text') or ''))
            iid = str(rec.get('id') or '')
            reused = seen[iid.lower()] > 1
            # Looked up for every line, a split one too, so the rows of
            # split lines are used and only a row naming no line is stale.
            row = reviewed.find(plugin, iid, topic, reused)
            check_full_slots(found, plugin, topic, rec, row, published)
            if tests_pc_sex(rec):
                found.classes[SPLIT] += 1
                stem = iid[:-len(align.TWIN_SUFFIX)]
                male = records[pos - 1] if pos else {}
                if (for_female_player(rec) and iid.endswith(align.TWIN_SUFFIX)
                        and str(male.get('id') or '') == stem):
                    male_row = reviewed.find(plugin, stem, topic, seen[stem.lower()] > 1)
                    if twin_labels_unchanged(male, rec, male_row):
                        found.twin_choices.append(f'{plugin} {iid}: ' + ' | '.join(labels))
                continue
            fixed = fixed_player_sex(rec, female_npcs, npcs)
            en = aligned.get((iid.lower(), topic.lower()), '')
            paired = fixed != 0 and english.is_paired(iid, en)
            current = review.review_hash(text, labels, kind)
            # Only an unnoted none verdict can be doubted; the rest skip the regexes.
            doubted = (doubted_address(text, feminized)
                       if row is not None and row.verdict == review.NONE
                       and not row.note.strip() else [])
            cls = classify(rec, fixed, paired, row, current, bool(doubted))
            found.classes[cls] += 1
            if cls == UNREVIEWED:
                notes = ['SameSex fixes player sex: female'] if fixed == 1 else []
                if row is not None and row.hash != current:
                    notes.append(f'its {row.verdict} verdict was for another text')
                elif row is not None:
                    notes.append('its none verdict has no note, but a split twin makes '
                                 'its address feminine: ' + '; '.join(doubted))
                found.unreviewed.append(Unreviewed(plugin, topic, kind, rec, en, labels, notes))
            elif cls == FEMALE_ONLY:
                found.female_only.append(f'{plugin} {iid}')
            elif cls == CANDIDATE:
                assert row is not None
                sound = str(rec.get('sound_path') or '')
                found.candidates.append(Candidate(
                    plugin, iid, topic if reused else '', topic, kind,
                    len(rec.get('filters') or []), 'voiced' if sound else '',
                    'es' if sound and clip_key(sound).lower() in clips else '',
                    'pair' if speaker_sex_pair(records, pos, topic, sex_copies) else '',
                    row, labels, en, text, protected_by(iid, lists)))
    if not topics:
        found.stale_reviewed = reviewed.stale()
    return found


def mod_scan(layer: str, topics: set[str]) -> Scan:
    """A mod layer's scan: the spoken lines its plugin writes, as the
    engine holds them after core (tools/mods/dialogue.py#live_dialogue),
    each sorted as `scan` sorts core's. A line's verdict is the layer's own
    row (its plugin's file name as `plugin`), else a row of the parent's
    table for the same id and topic whose hash is the line's: a line that
    keeps core's text and Choice labels keeps core's verdict; else such a
    row of a donor layer's own table (tools/layout.py#Layer.donors), so a
    line that takes a donor layer's Spanish needs no copy of its row, and
    a copy is refused (`ModTables.repeated`). A line that
    takes its donors' Spanish (tools/mods/generate.py#clip_donors, named in
    the strings report) takes the verdict its donors' rows give
    (`donor_verdict`), each half its donors' half's, but for a line kept
    whole over split donors, whose verdict is its own `full-slots` row
    (DEC-0390(4)). When the donors give none (a donor in a layer with no
    table), its own row judges it if that row's hash is current: the hash
    covers the donors' text the line plays. Only the layer's rows can be
    stale. The English is the mod's: the masters with the mod merged over
    them, so a pair the mod makes or keeps counts."""
    from tools.mods.dialogue import live_dialogue  # noqa: E402
    from tools.mods import merge, source as mod_source  # noqa: E402
    from tools.mods.renames import Maps  # noqa: E402
    layout = tree()
    name = layout.layer(layer).id
    parent = layout.layer(name).parent
    assert parent is not None
    maps = Maps(layout, name, world=False)
    live = live_dialogue(layout, name, maps)
    # Every ancestor's lists and verdicts, a mod parent's and its own
    # parent's alike (plan/261126-1044/D2). A mod ancestor's rows name its
    # lines by its English mod's file, as this layer's own rows do
    # (tools/mods/dialogue.py#live_dialogue).
    ancestors = layout.ancestry(parent)
    lists = {item: set().union(*(read_list(layout.place(a.id, item)) for a in ancestors
                                 if layout.has(a.id, item)))
             for item in PROTECTED_LISTS if any(layout.has(a.id, item) for a in ancestors)}
    tables = mod_tables(layout, name)
    own, core, core_plugins = tables.own, tables.ancestors, tables.plugins
    dirs = [d for item in layout.ancestry(parent) for d in layout.plugin_dirs(item.id)]
    npcs, female_npcs = read_npcs(dirs)
    from tools.mods import generate  # noqa: E402
    # The NPCs a mod ancestor's build holds, then the layer's own, each
    # over the ones before.
    built = [rec for a in [*ancestors, layout.layer(name)] if a.mod is not None
             for rec in generate.read_built(layout, a.id, world=False)]
    for rec in built:
        if rec.get('type') == 'Npc':
            iid = str(rec.get('id') or '').lower()
            npcs.add(iid)
            female_npcs.discard(iid)
            if 'FEMALE' in str(rec.get('npc_flags') or ''):
                female_npcs.add(iid)
    source = mod_source.load(layout, name, world=False)
    english = merge.load(maps.english_files + [merge.File(
        str(layout.layer(name).mod), [], [r for r in source.records
                                          if r.get('type') not in ('Header', 'TES3')])])
    paired: set[str] = set()
    english_text: dict[str, str] = {}
    for found_topic in english.topics.values():
        recs = [line.record for line in found_topic.order.final()]
        paired.update(str(r.get('id') or '').lower() for r in sex_paired(recs))
        english_text.update((str(r.get('id') or '').lower(), str(r.get('text') or ''))
                            for r in recs)
    feminized: set[str] = set()
    for records in [item.records for item in maps.parent_files] + [live.records]:
        for pos, rec in enumerate(records):
            iid = str(rec.get('id') or '')
            if pos and rec.get('type') == 'DialogueInfo' and for_female_player(rec) \
                    and iid.endswith(align.TWIN_SUFFIX) \
                    and records[pos - 1].get('id') == iid[:-len(align.TWIN_SUFFIX)]:
                feminized |= twin_addresses(str(records[pos - 1].get('text') or ''),
                                            str(rec.get('text') or ''))
    published = review.published_texts(name)
    donors: dict[tuple[str, str], list[tuple[str, str, str]]] = {
        (str(row['topic']).lower(), str(row['id']).lower()): [
            (str(topic), str(rid), str(file)) for (topic, rid), file in zip(
                row['donors'], row.get('donor_files') or [''] * len(row['donors']))]
        for row in generate.read_strings(layout, name)
        if row.get('donors') and row['type'] == 'DialogueInfo' and row['field'] == 'text'}
    found = Scan([], Counter())
    plugin = live.plugin
    seen: Counter[str] = Counter(str(r.get('id') or '').lower() for r in live.records
                                 if id(r) in live.ours)
    topic = ''
    for pos, rec in enumerate(live.records):
        if rec.get('type') == 'Dialogue':
            topic = str(rec.get('id') or '')
            continue
        kind = str((rec.get('data') or {}).get('dialogue_type') or '')
        if id(rec) not in live.ours or kind not in SPLIT_KINDS \
                or (topics and topic.lower() not in topics):
            continue
        text = str(rec.get('text') or '')
        labels = choices(str(rec.get('script_text') or ''))
        iid = str(rec.get('id') or '')
        reused = seen[iid.lower()] > 1
        current = review.review_hash(text, labels, kind)
        gave = donors.get((topic.lower(), iid.lower()))
        if gave is not None and any(r.verdict == review.FULL_SLOTS and r.topic.lower()
                                    == topic.lower() for r in own.by_id.get(
                                        (plugin.lower(), iid.lower()), [])):
            # Kept whole over donors the parent splits: no donor's verdict
            # fits, so the line's own full-slots row is its verdict.
            row = own.find(plugin, iid, topic, reused)
        elif gave is not None:
            # The donors' verdict, else the line's own row for the text it
            # plays (its donors'), as for donors in a layer with no table.
            row = (donor_verdict(core, core_plugins, gave, current)
                   or own.find_current(plugin, iid, topic, current)
                   or tables.donated(iid, topic, current))
        elif (row := own.find(plugin, iid, topic, reused)) is None or row.hash != current:
            inherited = next((r for p in core_plugins
                              if (r := core.find(p, iid, topic, reused)) is not None
                              and r.hash == current), None)
            row = inherited or tables.donated(iid, topic, current) or row
        check_full_slots(found, plugin, topic, rec, row, published)
        if tests_pc_sex(rec):
            found.classes[SPLIT] += 1
            continue
        fixed = fixed_player_sex(rec, female_npcs, npcs)
        back = maps.english_of(topic, iid)
        en_id = (back[1] if back is not None else iid).lower()
        en = english_text.get(en_id, '')
        is_paired = fixed != 0 and en_id in paired
        doubted = (doubted_address(text, feminized)
                   if row is not None and row.verdict == review.NONE
                   and not row.note.strip() else [])
        cls = classify(rec, fixed, is_paired, row, current, bool(doubted))
        found.classes[cls] += 1
        if cls == UNREVIEWED:
            notes = ['SameSex fixes player sex: female'] if fixed == 1 else []
            if row is not None and row.hash != current:
                notes.append(f'its {row.verdict} verdict was for another text')
            elif row is not None:
                notes.append('its none verdict has no note, but a split twin makes '
                             'its address feminine: ' + '; '.join(doubted))
            found.unreviewed.append(Unreviewed(plugin, topic, kind, rec, en, labels, notes))
        elif cls == FEMALE_ONLY:
            found.female_only.append(f'{plugin} {iid}')
        elif cls == CANDIDATE:
            assert row is not None
            sound = str(rec.get('sound_path') or '')
            clip = maps.spanish_clip(sound) if sound else None
            found.candidates.append(Candidate(
                plugin, iid, topic if reused else '', topic, kind,
                len(rec.get('filters') or []), 'voiced' if sound else '',
                'es' if clip else '', '', row, labels, en, text, protected_by(iid, lists)))
    if not topics:
        found.stale_reviewed = own.stale()
        found.repeated = tables.repeated()
    return found


@dataclass(frozen=True)
class ModTables:
    """A mod layer's verdicts: its own table, every ancestor's rows as one
    table (`ancestors`), and the plugin names those rows use (`plugins`):
    a mod ancestor's rows name its English mod's file, as the layer's own
    rows do (tools/mods/dialogue.py#live_dialogue). `donors` holds each
    donor layer's own table (tools/layout.py#Layer.donors), in the order
    asked, with the plugin name its rows use."""
    own: review.Reviewed
    ancestors: review.Reviewed
    plugins: list[str]
    donors: tuple[tuple[str, review.Reviewed], ...] = ()

    def current(self, plugin: str, iid: str, topic: str, current: str) -> review.Row | None:
        """The row that judges a line no donor gives its text, as
        `mod_scan` reads it, but only for the line's `review_hash`
        (`current`): the layer's own, else an ancestor's, else a donor
        layer's."""
        return (self.own.find_current(plugin, iid, topic, current)
                or self.inherited(iid, topic, current) or self.donated(iid, topic, current))

    def inherited(self, iid: str, topic: str, current: str) -> review.Row | None:
        return next((r for p in self.plugins if (r := self.ancestors.find_current(
            p, iid, topic, current)) is not None), None)

    def donated(self, iid: str, topic: str, current: str) -> review.Row | None:
        """The first donor layer's row for the same line, by id and topic,
        and the same shown text and Choice labels (`current`). A full-slots
        row rules on its own layer's filters and clip, so none is taken."""
        return next((r for p, table in self.donors if (r := table.find_current(
            p, iid, topic, current)) is not None and r.verdict != review.FULL_SLOTS), None)

    def repeated(self) -> list[tuple[review.Row, review.Row]]:
        """Each own row that a donor's row makes needless, with it: the
        line would take the same verdict without it. A row whose note the
        donor's lacks stays, since a note can clear a doubt (`mod_scan`)."""
        out: list[tuple[review.Row, review.Row]] = []
        for row in self.own.rows:
            given = self.donated(row.id, row.topic, row.hash)
            if given is not None and self.inherited(row.id, row.topic, row.hash) is None \
                    and (row.verdict, row.words, row.shape) \
                    == (given.verdict, given.words, given.shape) \
                    and (given.note.strip() or not row.note.strip()):
                out.append((row, given))
        return out


def mod_tables(layout: Tree, layer: str) -> ModTables:
    """The verdict tables of mod layer `layer` (`ModTables`)."""
    parent = layout.layer(layer).parent
    assert parent is not None
    ancestors = layout.ancestry(parent)
    tables = [review.read(str(layout.place(a.id, 'player-sex-reviewed'))) for a in ancestors]
    return ModTables(
        review.read(str(layout.place(layer, 'player-sex-reviewed'))),
        review.Reviewed(tables[-1].path, [row for table in tables for row in table.rows]),
        [part for a in ancestors
         for part in [d.name for d in layout.plugin_dirs(a.id)] + ([a.mod] if a.mod else [])],
        tuple((str(layout.layer(donor).mod),
               review.read(str(layout.place(donor, 'player-sex-reviewed'))))
              for donor in layout.layer(layer).donors))


def donor_verdict(core: review.Reviewed, plugins: list[str],
                  donors: list[tuple[str, str, str]], current: str) -> review.Row | None:
    """The verdict an inherited line takes from its donors, each a
    (Spanish topic, parent id, the content file its live record wins from)
    of `core`'s plugins (`plugins`, by directory name, which is the file's
    stem): the row of the winning plugin, never an earlier one's of the
    same id, and none when the file names no plugin. The donors'
    row when every donor has one for the line's `review_hash` (`current`:
    its text, which is theirs, and its own Choice labels, which stay the
    mod's) and all of them give the same verdict; else None, so the line is
    unreviewed. The scan still checks a full-slots row on the line itself
    (`check_full_slots`)."""
    rows: list[review.Row] = []
    for topic, rid, file in donors:
        stem = file.rsplit('.', 1)[0] if file.lower().endswith(('.esp', '.esm')) else file
        won = next((p for p in plugins if p.lower() == stem.lower()), None)
        row = core.find(won, rid, topic, False) if won is not None else None
        if row is None or row.hash != current:
            return None
        rows.append(row)
    verdicts = {(r.verdict, r.words, r.shape) for r in rows}
    return rows[0] if rows and len(verdicts) == 1 else None


def check_full_slots(found: Scan, plugin: str, topic: str, rec: Record,
                     row: review.Row | None, published: dict[str, tuple[str, str]]) -> None:
    """Note in `found` a full-slots row that does not hold for its line as
    built (`review.full_slots_problem`), whatever its hash: the row is the
    ruling, and a stale hash only asks for it again."""
    if row is None or row.verdict != review.FULL_SLOTS:
        return
    why = review.full_slots_problem(rec, published)
    if why:
        found.full_slots.append(f"{plugin}|{rec.get('id')}|{topic}: {why}")


def verdict_match(row: review.Row) -> str:
    """A twin verdict as a report's match: its words, shape and why."""
    return f'verdict:{row.words} [{row.shape}] why: {row.note}'


def report_rows(cands: list[Candidate]) -> list[list[str]]:
    """The twins' batch-extract report, on the twin's id, with its topic for
    an INFO id reused in two topics: a text row unless the verdict's shape
    is CHOICE_SHAPE, and a script_text row when it is or a piece of its
    words occurs in a Choice label (review.names_any)."""
    rows: list[list[str]] = []
    category = player_sex.REPORT_CATEGORY
    for c in cands:
        twin = align.twin_id(c.male_id) + (f'@{c.topic}' if c.dialogue else '')
        v = c.verdict
        match = verdict_match(v)
        if v.shape != review.CHOICE_SHAPE:
            rows.append(['DialogueInfo', twin, 'text', category, match, clean(c.spanish)[:120]])
        if c.choices and (v.shape == review.CHOICE_SHAPE or review.names_any(v.words, c.choices)):
            rows.append(['DialogueInfo', twin, 'script_text', category, match,
                         ' | '.join(c.choices)[:120]])
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0], allow_abbrev=False)
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    parser.add_argument('--out', type=Path, help='the TSV (default: the layer tmp folder, '
                                                 'player-sex-candidates.tsv)')
    parser.add_argument('--topics', default='', help='only these topics, comma-separated')
    parser.add_argument('--report', type=Path, help="also write the twins' batch-extract report")
    parser.add_argument('--unreviewed-out', type=Path,
                        help='also write the unreviewed lines as JSON Lines, the next '
                             "sweep's input (tools/checks/player_sex_review.py#sweep_item)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    topics = {t.strip().lower() for t in args.topics.split(',') if t.strip()}
    try:
        # Read the lines as the verdict tools hash them: from a current build.
        review.current_build(layer, note=lambda text: print(text, file=sys.stderr))
    except ValueError as error:
        print(f"player-sex-scan: {error}", file=sys.stderr)
        return 1
    found = scan(layer, topics)
    cands = found.candidates
    out = args.out or layout.tmp(layer) / 'player-sex-candidates.tsv'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('# ' + '\t'.join(COLUMNS) + '\n'
                   + ''.join('\t'.join(c.row()) + '\n' for c in cands), encoding='utf-8')
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text('type\tid\tfield\tcategory\tmatch\tsnippet\n'
                               + ''.join('\t'.join(r) + '\n' for r in report_rows(cands)),
                               encoding='utf-8')
    if args.unreviewed_out:
        write_unreviewed(args.unreviewed_out, found.unreviewed, layer)
    kinds = Counter(c.kind for c in cands)
    print(f"player-sex-scan: {len(cands)} candidates in "
          f"{len({(c.plugin, c.topic.lower()) for c in cands})} topics -> {out}")
    print('  by kind: ' + ', '.join(f'{k} {n}' for k, n in kinds.most_common()))
    print('  by plugin: ' + ', '.join(f'{k} {n}' for k, n in
                                      Counter(c.plugin for c in cands).most_common()))
    print(f"  voiced {sum(1 for c in cands if c.sound)}, Spanish clip "
          f"{sum(1 for c in cands if c.clip)}, six filters "
          f"{sum(1 for c in cands if c.filters >= MAX_FILTERS)}, speaker-sex pair "
          f"{sum(1 for c in cands if c.speaker_sex)}, Choice label "
          f"{sum(1 for c in cands if c.verdict.shape == review.CHOICE_SHAPE)}")
    print('  classes: ' + (', '.join(f'{k} {found.classes[k]}' for k in CLASSES
                                     if found.classes[k]) or 'none'))
    if found.female_only:
        print('  female player only, feminine in place: ' + ', '.join(found.female_only))
    protected = [c for c in cands if c.protected]
    if protected:
        print('  protected (split needs --allow-protected): '
              + ', '.join(f'{c.male_id} ({c.protected})' for c in protected))
    for line in found.twin_choices:
        print("player-sex-scan: a female twin's Choice labels equal its male line's, "
              f"though its verdict is about them: {line}")
    for line in found.full_slots:
        print(f"player-sex-scan: a full-slots verdict does not hold: {line}")
    print(f"player-sex-scan: {len(found.unreviewed)} unreviewed lines ("
          + ', '.join(f'{k} {n}' for k, n in
                      Counter(u.kind for u in found.unreviewed).most_common())
          + ')' + (f' -> {args.unreviewed_out}' if args.unreviewed_out else ''))
    for line in unreviewed_lines(found.unreviewed):
        print(line)
    for stale in found.stale_reviewed:
        print(stale.stale_line('player-sex-scan'))
    for row, given in found.repeated:
        print(f'player-sex-scan: player-sex-reviewed:{row.line} {row.plugin} {row.id} '
              f"({row.topic}) repeats the donor's row {given.plugin}:{given.line}: delete it "
              f'with `python3 -m tools.mods.generate prune --layer {layer}`')
    return 1 if found.twin_choices or found.full_slots or found.stale_reviewed \
        or found.repeated else 0


# How many unreviewed lines `unreviewed_lines` names one by one.
SHOWN_UNREVIEWED = 20
SWEEP_HINT = ("  judge them: many with the saved workflow .claude/workflows/sweep-player-sex.js; "
              "a one-off with `python3 -m tools.checks.player_sex_review none --ids "
              "'<id>@<topic>' --source <name> --note <why>`, or `... twin --ids '<id>@<topic>' "
              "--words <words> --shape <shape> --source <name> --note <why>` for a line that "
              "genders the player")


def in_order(lines: list[Unreviewed]) -> list[Unreviewed]:
    """The unreviewed lines by kind, topic and file order."""
    order = {'Topic': 0, 'Greeting': 1, 'Persuasion': 2, 'Voice': 3}
    return [u for _, u in sorted(enumerate(lines), key=lambda p: (
        order.get(p[1].kind, 9), p[1].topic.lower(), p[0]))]


def unreviewed_lines(lines: list[Unreviewed]) -> list[str]:
    """What to print about the unreviewed lines: each line's plugin, id and
    topic, the first SHOWN_UNREVIEWED of them, and how to judge them. The
    check set fails on any (tools/checks/runner.py#metrics, RUN-A385)."""
    if not lines:
        return []
    ordered = in_order(lines)
    out = [f"player-sex-scan: unreviewed {u.plugin}|{u.rec.get('id')}|{u.topic} ({u.kind})"
           for u in ordered[:SHOWN_UNREVIEWED]]
    if len(ordered) > SHOWN_UNREVIEWED:
        out.append(f"  ... and {len(ordered) - SHOWN_UNREVIEWED} more (--unreviewed-out "
                   "writes them all)")
    return out + [SWEEP_HINT]


def write_unreviewed(path: Path, lines: list[Unreviewed], layer: str) -> None:
    """The unreviewed lines as JSON Lines in the sweep's input format,
    sorted by kind, topic and file order."""
    layout = tree()
    ancestry = [d for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
    npc_info = review.read_npc_info(ancestry)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as out:
        for u in in_order(lines):
            item = review.sweep_item(u.plugin, u.rec, u.topic, u.kind, u.english, u.labels,
                                     npc_info, u.notes)
            out.write(json.dumps(item, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    sys.exit(main())
