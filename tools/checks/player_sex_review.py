#!/usr/bin/env python3
"""The player-sex verdict table: one row per spoken line a sweep judged.

The layer's `player-sex-reviewed` table (tools/layout.py names its place)
records, for each Topic, Greeting, Persuasion or Voice line a reader judged,
whether it genders the player and so needs a female twin:

    plugin   the plugin directory
    id       the INFO id
    topic    the topic it sits in, always the line's own (`Reviewed.find`):
             a row left under a renamed topic is stale, so
             `tools/edit/rename_topic.py` moves it
    type     Topic, Greeting, Persuasion or Voice
    hash     `review_hash` of what the reader judged: the Spanish text and
             its result script's Choice labels
    verdict  twin (it genders the player; split it), none (it does not), or
             full-slots (it genders the player but stays one line: every
             filter slot is taken and its published clip speaks for it,
             DEC-0390(4); `full_slots_problem` says when that holds)
    source   who judged it: audit, critic, grep (the RUN-A380 sweep and its
             checks), scan (a line the retired regex rules flagged, read by
             a run), keep (a ruling of the retired player-sex-keep list),
             editor (a ruling), or the name a later sweep gives `import`
    words    twin rows: the words that change for a female player, pieces
             separated by commas or semicolons; "(xN)" after a piece and
             any other parenthesis are asides (`pieces`)
    shape    twin rows: what kind of reference it is ("address noun",
             "third person", "copula+adj")
    note     why; required on a twin or full-slots row

`tools/checks/player_sex_scan.py` reads it, and it is the scan's only
source: a current twin row on an unsplit line is a candidate, and a line
with no row, or whose row's hash no longer matches (a twin row's too), is
unreviewed unless it is split, given to a male player by `SameSex` or the
English half of a vanilla pair (`player_sex_scan.classify`): the next
sweep reads it, and `--unreviewed-out` writes those lines in the sweep's
input format (`sweep_item`). A row that names no live line of the layer is
stale and fails the scan; a row whose line has been split stays, harmless.
A line already split needs no row: the pair table's male hash already
guards it.

`import` records a sweep's verdicts: every line of its slices (the
`--unreviewed-out` format, hash included) becomes a row, `twin` if the
twins file lists it and `none` otherwise, replacing the row the line
already had:

    python3 -m tools.checks.player_sex_review import --slices '<glob>' \
        --twins <twins.json> --source <name> [--note <text>] [--layer <id>]

A none row's note is `--note`, never a slice field: the slices are the
scan's output, and a reader's note there would mix with the scan's own.

`none`, `twin` and `full-slots` record a one-off ruling, a row per line
named, with
plugin, id, topic, type and hash taken from the line as it stands
(`locate`, `line_items`), so nobody types or slices a row by hand (RUN-A385:
four hand-typed rows of RUN-A382 named the wrong topic of a reused id):

    python3 -m tools.checks.player_sex_review none --ids <line>... \
        [--ids-file <path>] --source <name> --note <text> [--layer <id>]
    python3 -m tools.checks.player_sex_review twin --ids <line>... \
        [--ids-file <path>] --words <words> --shape <shape> --source <name> \
        --note <why> [--layer <id>]
    python3 -m tools.checks.player_sex_review full-slots --ids <line>... \
        [--ids-file <path>] --source <name> --note <why> [--layer <id>]

`full-slots` refuses a line the verdict does not hold for
(`full_slots_problem`), and the scan fails such a row later, so a slot
that frees or a clip that changes asks again.

A line is `<id>`, `<id>@<topic>` or `plugin|id|topic`; an id the plugin
uses in two topics needs its topic. A twin id that names no line names
its male line, so the unsplit list of a run (`tmp/runs/<run>.unsplit.txt`)
serves as is after `player_sex unsplit`. `twin` buckets its shape as
`import` does (`shape_bucket`) and gives every line it names the same
words, shape and note. Every command replaces a line's old row, and only
that line's (`merge`), then prints the lines the scan still finds
unreviewed, which the check set requires to be none.

`run` records the verdicts a batch run's verifiers gave on the spoken
lines the run edits (`.claude/workflows/translate-batches.js`), from the
list `just run finish` writes (`read_run`). `finish` runs it with
`--dry-run` before apply and for real after it:

    python3 -m tools.checks.player_sex_review run \
        --file tmp/runs/<run>.player-sex.json --source <run> [--dry-run] [--layer <id>]

It writes a row for every plugin copy of each line, hashed on the line as
the run leaves it, except where the line's row is still current
(`run_plan`); then it names the twin verdicts, now scan candidates, and
the run's lines the scan still finds unreviewed, with how to judge them
(`report_run`).

Every command but a dry run first makes a mod layer's build current
(`current_build`), as the scan does, so a row is hashed on the text the
scan compares: an edit to the store needs no `just build` before its
verdict.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Collection
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tools.checks import player_sex
from tools.tree import align, markers
from tools.voice.ui.catalog import normalize_voice_text
from tools.voice.voice_stale import clip_key, recorded_texts

Record = dict[str, Any]

COLUMNS: tuple[str, ...] = ('plugin', 'id', 'topic', 'type', 'hash', 'verdict', 'source',
                            'words', 'shape', 'note')
TWIN, NONE, FULL_SLOTS = 'twin', 'none', 'full-slots'
VERDICTS: tuple[str, ...] = (TWIN, NONE, FULL_SLOTS)
# The verdicts a batch run's verifier may give (`verdict_problem`):
# `full-slots` is a ruling on the line's slots and clip, which `full-slots`
# checks as it writes.
RUN_VERDICTS: tuple[str, ...] = (TWIN, NONE)
REQUIRED: tuple[str, ...] = ('plugin', 'id', 'topic', 'type', 'hash', 'verdict', 'source')
# Required on a twin row as well, and on a full-slots row its note.
TWIN_REQUIRED: tuple[str, ...] = ('words', 'shape', 'note')
FULL_SLOTS_REQUIRED: tuple[str, ...] = ('note',)
# The shape of a twin row whose words are in a Choice label, not the text.
CHOICE_SHAPE = 'choice label'
# A reader's aside in a twin row's words: "(x2)", "(address)".
ASIDE = re.compile(r'\([^)]*\)')


def pieces(words: str) -> list[str]:
    """The pieces of a twin row's words that change for a female player:
    split at commas and semicolons, asides dropped."""
    return [p for p in (ASIDE.sub('', raw).strip() for raw in re.split(r'[,;]', words)) if p]


def names_any(words: str, texts: list[str]) -> bool:
    """Whether a piece of `words` occurs in one of `texts`, case folded."""
    low = [t.casefold() for t in texts]
    return any(p.casefold() in t for p in pieces(words) for t in low)


def review_hash(text: str, labels: list[str], kind: object) -> str:
    """What a sweep judged of a line of dialogue type `kind`: its Spanish
    text as the game shows it and its Choice labels. In the window a marker
    shows as its name (tools/tree/markers.py#shown_as), so one added or
    moved leaves the words and the verdict as they were (TOOL-0804); a
    Voice subtitle shows the marks, so there they count. Not the pair
    table's male hash, which also covers the filters and the prev_id: a
    split next door moves a line's prev_id, and its verdict still holds."""
    return player_sex.digest([markers.shown_as(text, kind), labels])


def published_texts(layer: str) -> dict[str, tuple[str, str]]:
    """The Spanish clips a layer shares with its parent, as
    tools/voice/voice_stale.py#recorded_texts keys them: the voice
    provenance of each ancestor, the nearer one winning. The layer's own
    clips are left out, so a root layer has none: DEC-0390(4) excuses only a
    mod line on its parent's clip."""
    from tools.layout import tree
    layout = tree()
    out: dict[str, tuple[str, str]] = {}
    for item in layout.ancestry(layer)[:-1]:
        path = layout.place(item.id, 'voice-provenance')
        if path.is_file():
            with path.open(encoding='utf-8') as stream:
                out |= recorded_texts(json.load(stream))
    return out


def current_build(layer: str, note: Callable[[str], None] = print) -> list[str]:
    """Make a mod layer's build current before its lines are hashed or
    scanned, and return the layers rebuilt. The verdict tools and the scan
    read a mod layer's lines from its build (player_sex.py#layer_index,
    player_sex_scan.py#mod_scan), and only the build says how a line and
    its Choice labels read in the game, so an edit to the store counts
    once the build has it. The stale records of the layer and its mod
    ancestors are rebuilt (tools/voice/rebuild.py#rebuild). A root layer's
    lines are its plugin JSON, always current. The staleness test takes no
    lock, so a scan the check set runs on its fresh build never waits for
    another layer's rebuild."""
    from tools.layout import tree
    from tools.voice import rebuild
    layout = tree()
    if layout.layer(layer).mod is None or not rebuild.stale(layout, [layer]):
        return []
    try:
        return rebuild.rebuild(layout, [layer], note=note)
    except rebuild.RebuildError as error:
        raise ValueError(str(error)) from error


def full_slots_problem(rec: Record, published: dict[str, tuple[str, str]]) -> str:
    """Why a `full-slots` verdict does not hold for a line as built, or "":
    it holds when the line's filters take every slot index (`align.free_slot`;
    six filters with a slot doubled leave one free), none of them tests
    PcSex, and the published clip on its sound path (`published`, as
    `published_texts` keys it) says its text (DEC-0390(4))."""
    filters = rec.get('filters') or []
    if any(f.get('function') == align.PC_SEX for f in filters):
        return 'it tests PcSex'
    free = align.free_slot(filters)
    if free is not None:
        return f'filter slot {free} is free, so the line can be split'
    sound = str(rec.get('sound_path') or '')
    found = published.get(clip_key(sound).lower()) if sound else None
    if found is None:
        return f'no published clip on {sound!r}' if sound else 'it plays no sound'
    if normalize_voice_text(str(rec.get('text') or '')) != normalize_voice_text(found[0]):
        return f'its clip says {found[0]!r}'
    return ''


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
    "# One row per spoken line a player-sex sweep judged (RUN-A380),",
    "# read by tools/checks/player_sex_scan.py; the columns are explained in",
    "# tools/checks/player_sex_review.py. verdict twin: the line genders the",
    "# player and wants a female twin; none: it does not; full-slots: it stays",
    "# one line, every filter slot taken and its published clip speaking for",
    "# it (DEC-0390(4)). A row whose hash no longer matches the line is",
    "# unreviewed again.",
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
        """The row of a line, marked used. Its topic must be the line's,
        even for an id the plugin uses once (`reused` is kept for the
        callers): a row left under a renamed topic names no line, so it is
        stale and the line is unreviewed until `rename_topic.py` moves it."""
        found = [r for r in self.by_id.get((plugin.lower(), iid.lower()), [])
                 if r.topic.lower() == topic.lower()]
        if not found:
            return None
        self.used.add(id(found[0]))
        return found[0]

    def find_current(self, plugin: str, iid: str, topic: str, current: str) -> Row | None:
        """The row `find` gives when its hash is `current`, marked used;
        else None, and no row is marked, so a row for another text stays
        stale."""
        row = next((r for r in self.by_id.get((plugin.lower(), iid.lower()), [])
                    if r.topic.lower() == topic.lower()), None)
        if row is None or row.hash != current:
            return None
        self.used.add(id(row))
        return row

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
                raise ValueError(f"{path}:{number}: verdict must be "
                                 + ', '.join(VERDICTS[:-1]) + f" or {VERDICTS[-1]}")
            needed = REQUIRED + {TWIN: TWIN_REQUIRED, FULL_SLOTS: FULL_SLOTS_REQUIRED}.get(
                values['verdict'], ())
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


def renamed_topic(path: str, plugins: set[str], old: str, new: str, column: int,
                  dry_run: bool = False, ids: set[str] | None = None) -> int:
    """Rename the topic `old` to `new` in one column of a table whose
    first column is the plugin directory, on the rows of `plugins`; how
    many rows changed. `tools/edit/rename_topic.py` runs it on this table
    (`topic`) and on the pair table (`dialogue`,
    tools/checks/player_sex.py), so a renamed topic's verdicts and pairs
    move with it. `ids`, when given, limits it to the rows whose second
    column (the line's id) is one of them: the lines of one of two topics
    that share `old`. Every other line stays as written."""
    if not path or not os.path.exists(path):
        return 0
    wanted = {plugin.lower() for plugin in plugins}
    lines = Path(path).read_text(encoding='utf-8').split('\n')
    changed = 0
    for n, body in enumerate(lines):
        if not body.strip() or body.lstrip().startswith('#'):
            continue
        parts = body.split('\t')
        if (len(parts) > column and parts[0].strip().lower() in wanted
                and parts[column].strip().lower() == old.lower()
                and (ids is None or parts[1].strip() in ids)):
            parts[column] = new
            lines[n] = '\t'.join(parts)
            changed += 1
    if changed and not dry_run:
        Path(path).write_text('\n'.join(lines), encoding='utf-8')
    return changed


def write(path: str, rows: list[Row]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text('\n'.join(HEAD + ['\t'.join(r.fields()) for r in rows]) + '\n',
                          encoding='utf-8')


# --- the next sweep's input -----------------------------------------------------

# The English words that may concern the player, and a vocative shape in the
# Spanish: the sweep's readers start from these (tmp/audit/ps/build_audit.py
# of RUN-A380 wrote the same fields).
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
        'hash': review_hash(text, labels, kind),
    }


# --- importing a sweep's verdicts -----------------------------------------------

def one_line(text: str) -> str:
    """A field the table can hold: no tab, no line break."""
    return re.sub(r'\s+', ' ', text or '').strip()


def shape_bucket(shape: str) -> str:
    """A reader's free shape as one of the table's shapes; a Choice label
    becomes CHOICE_SHAPE, which the scan routes to the labels (the RUN-A380
    seed, docs/evidence/A380/20261022-reviewed-seed/seed.py, bucketed so)."""
    s = shape.lower()
    for key, name in (('choice', CHOICE_SHAPE), ('plural', 'plural incl. player'),
                      ('pair', 'plural incl. player'), ('tú y yo', 'plural incl. player'),
                      ('relative', 'relative'), ('bless', 'blessing'),
                      ('%pcrace', 'pcrace'), ('third person', 'third person'),
                      ('title', 'title'), ('address', 'address'),
                      ('comparison', 'comparison or group'), ('como', 'comparison or group'),
                      ('uno de', 'comparison or group'), ('partitive', 'comparison or group'),
                      ('membership', 'comparison or group'), ('solo', 'solo'),
                      ('participle', 'participle'), ('adj', 'predicate adj'),
                      ('noun', 'predicate noun'), ('predicat', 'predicate noun')):
        if key in s:
            return name
    return 'other'


def order_key(row: Row) -> tuple[str, str, str, int, str]:
    """The table's order: plugin, type, topic, then the id as a number."""
    return (row.plugin, row.type, row.topic.lower(), int(row.id) if row.id.isdigit() else 0,
            row.id)


def read_slices(paths: list[str]) -> list[dict[str, Any]]:
    """The slice lines, each once; a line in two slices must carry one hash."""
    out: dict[tuple[str, str, str], dict[str, Any]] = {}
    for path in paths:
        with open(path, encoding='utf-8') as stream:
            for number, raw in enumerate(stream, 1):
                if not raw.strip():
                    continue
                item = json.loads(raw)
                for name in ('plugin', 'id', 'topic', 'type', 'hash'):
                    if not str(item.get(name) or ''):
                        raise ValueError(f"{path}:{number}: no {name}")
                key = (item['plugin'].lower(), item['id'].lower(), item['topic'].lower())
                if key in out and out[key]['hash'] != item['hash']:
                    raise ValueError(f"{path}:{number}: {item['id']} ({item['topic']}) is in "
                                     "another slice with another hash")
                out[key] = item
    return list(out.values())


def merge(rows: list[Row], slices: list[dict[str, Any]], twins: list[dict[str, Any]],
          source: str, note: str = '',
          reused: Collection[tuple[str, str]] = frozenset(),
          other: str = NONE) -> tuple[list[Row], Counter[str]]:
    """The table with a row per slice line: `twin` with the twins entry's
    words, shape and why where one names the line, `other` (`none` unless
    given, with `note`) otherwise. A line's old row goes, matched as `Reviewed.find` matches:
    by plugin and id, and by topic only where the table or the slices hold
    the id twice or the plugin uses it in two topics (`reused`, lowercased
    (plugin, id) pairs, `reused_ids`): one row of such an id belongs to its
    other topic's line, not to a renamed topic (RUN-A385). A twins entry
    that names no slice line, or two, or that lacks words, shape or why, is
    an error and nothing is merged."""
    by_line: dict[tuple[str, str, str], dict[str, Any]] = {}
    for item in slices:
        by_line[(item['plugin'].lower(), item['id'].lower(), item['topic'].lower())] = item
    chosen: dict[tuple[str, str, str], dict[str, Any]] = {}
    for entry in twins:
        iid, topic = str(entry.get('id') or ''), str(entry.get('topic') or '')
        plugin = str(entry.get('plugin') or '')
        for name in ('words', 'shape', 'why'):
            if not one_line(str(entry.get(name) or '')):
                raise ValueError(f"twin {iid} ({topic}): no {name}")
        found = [k for k in by_line if k[1] == iid.lower() and k[2] == topic.lower()
                 and (not plugin or k[0] == plugin.lower())]
        if not found:
            raise ValueError(f"twin {iid} ({topic}) is not in the slices")
        if len(found) > 1:
            raise ValueError(f"twin {iid} ({topic}) names a line in two plugins; give its plugin")
        if found[0] in chosen:
            raise ValueError(f"twin {iid} ({topic}) is listed twice")
        chosen[found[0]] = entry
    if not source:
        raise ValueError("no source")

    table: dict[tuple[str, str], list[Row]] = defaultdict(list)
    for old in rows:
        table[(old.plugin.lower(), old.id.lower())].append(old)
    slice_ids = Counter((k[0], k[1]) for k in by_line)
    replaced: set[int] = set()
    counts: Counter[str] = Counter()
    for key in by_line:
        pid = (key[0], key[1])
        olds = table.get(pid, [])
        if len(olds) > 1 or slice_ids[pid] > 1 or pid in reused:
            olds = [r for r in olds if r.topic.lower() == key[2]]
        replaced.update(id(r) for r in olds)
        counts['replaced' if olds else 'added'] += 1
    kept = [r for r in rows if id(r) not in replaced]
    new: list[Row] = []
    for key, item in by_line.items():
        entry = chosen.get(key)
        if entry is not None:
            new.append(Row(item['plugin'], item['id'], item['topic'], item['type'], item['hash'],
                           TWIN, source, one_line(str(entry['words'])),
                           shape_bucket(str(entry['shape'])), one_line(str(entry['why']))))
        else:
            new.append(Row(item['plugin'], item['id'], item['topic'], item['type'], item['hash'],
                           other, source, '', '', one_line(note)))
        counts[new[-1].verdict] += 1
    return sorted(kept + new, key=order_key), counts


# --- one-off rulings ------------------------------------------------------------

def reused_ids(index: player_sex.Index) -> set[tuple[str, str]]:
    """The lowercased (plugin, id) of each INFO id a plugin uses in two
    topics, as the scan counts them."""
    return {(plugin.lower(), iid) for (plugin, iid), places in index.infos.items()
            if len({p.topic.lower() for p in places}) > 1}


def parse_spec(spec: str) -> tuple[str, str, str | None]:
    """(plugin or "", id, topic or None) of a line as `none` takes it:
    `plugin|id|topic`, `id@topic` or a bare id."""
    if '|' in spec:
        parts = [p.strip() for p in spec.split('|')]
        if len(parts) != 3 or not parts[1]:
            raise ValueError(f"{spec}: write plugin|id|topic")
        return parts[0], parts[1], parts[2] or None
    iid, at, topic = spec.partition('@')
    if not iid.strip():
        raise ValueError(f"{spec}: no id")
    return '', iid.strip(), topic.strip() if at else None


def locate(index: player_sex.Index, spec: str) -> player_sex.Located:
    """The one spoken line `spec` names (`parse_spec`). A twin id that names
    no line names its male line, so the ids `unsplit` read name the lines
    it restored. Refused: an id that names no line, an id in two topics or
    plugins with no topic or plugin to choose, a line of a kind no sweep
    reads, and a line split by player sex, which the pair table guards."""
    plugin, iid, topic = parse_spec(spec)
    found = matches(index, plugin, iid, topic)
    suffix = align.TWIN_SUFFIX
    if not found and iid.lower().endswith(suffix.lower()):
        found = matches(index, plugin, iid[:-len(suffix)], topic)
    if not found:
        raise ValueError(f"{spec}: names no line")
    if len(found) > 1:
        where = '; '.join(sorted(line_spec(f) for f in found))
        raise ValueError(f"{spec}: names {len(found)} lines ({where}); give the topic as "
                         "<id>@<topic>, or plugin|id|topic")
    place = found[0]
    why = needs_no_row(place)
    if why:
        raise ValueError(f"{spec}: {why}")
    return place


def matches(index: player_sex.Index, plugin: str, iid: str,
            topic: str | None) -> list[player_sex.Located]:
    """The live lines of an id, in every plugin unless `plugin` names one,
    in every topic unless `topic` names one."""
    return [place for name in index.plugins
            if not plugin or name.lower() == plugin.lower()
            for place in index.infos.get((name, iid.lower()), [])
            if topic is None or place.topic.lower() == topic.lower()]


def line_spec(place: player_sex.Located) -> str:
    """A line as `plugin|id|topic`, the spec that names only it."""
    return f"{place.plugin}|{place.rec.get('id')}|{place.topic}"


def needs_no_row(place: player_sex.Located) -> str:
    """Why a line takes no verdict row, or "": a line of a kind no sweep
    reads, or a line split by player sex, which the pair table guards."""
    kind = str((place.rec.get('data') or {}).get('dialogue_type') or '')
    if kind not in player_sex.SPLIT_KINDS:
        return f"a {kind or 'kindless'} line, which no sweep reads"
    if any(f.get('function') == align.PC_SEX for f in place.rec.get('filters') or []):
        return "split by player sex; the pair table guards it, so it needs no row"
    return ''


def line_items(index: player_sex.Index, specs: list[str]) -> list[dict[str, Any]]:
    """The lines `specs` name (`locate`), as `merge` reads slice lines; a
    line two specs name is refused."""
    from tools.checks.player_sex_scan import choices
    items: list[dict[str, Any]] = []
    seen: dict[tuple[str, str, str], str] = {}
    for spec in specs:
        place = locate(index, spec)
        rec = place.rec
        key = (place.plugin.lower(), str(rec.get('id') or '').lower(), place.topic.lower())
        if key in seen:
            raise ValueError(f"{spec}: names the line {seen[key]} names too")
        seen[key] = spec
        text = str(rec.get('text') or '')
        labels = choices(str(rec.get('script_text') or ''))
        items.append({'plugin': place.plugin, 'id': str(rec.get('id') or ''),
                      'topic': place.topic,
                      'type': str((rec.get('data') or {}).get('dialogue_type') or ''),
                      'hash': review_hash(text, labels,
                                          (rec.get('data') or {}).get('dialogue_type'))})
    return items


def full_slots_refusals(index: player_sex.Index, specs: list[str],
                        published: dict[str, tuple[str, str]]) -> list[str]:
    """`spec: why` for each line `specs` names that a `full-slots` verdict
    does not hold for (`full_slots_problem`)."""
    out: list[str] = []
    for spec in specs:
        why = full_slots_problem(locate(index, spec).rec, published)
        if why:
            out.append(f"{spec}: {why}")
    return out


# --- a batch run's verdicts -----------------------------------------------------

# The DialogueInfo fields a batch item may edit that `review_hash` reads.
HASHED_FIELDS: tuple[str, ...] = ('text', 'script_text')
RUN_NOTE = "a run's verifier judged the line as the run left it"
JUDGE_HINT = ("  judge each: `python3 -m tools.checks.player_sex_review none --ids '<line>' "
              "--source <name> --note <why>`, or `... twin --ids '<line>' --words <words> "
              "--shape <shape> --source <name> --note <why>` for a line that genders the "
              "player; many at once with the saved workflow "
              ".claude/workflows/sweep-player-sex.js")


@dataclass
class RunPlan:
    """What a run's verdicts write: the lines and twins entries `merge`
    takes, the lines whose row is still current, the current rows a verdict
    disagrees with, and the lines that lack a verdict, each with why."""
    lines: list[dict[str, Any]]
    twins: list[dict[str, Any]]
    current: int
    disagree: list[str]
    unjudged: list[tuple[str, str]]
    new_twins: int = 0


def read_run(path: str) -> list[dict[str, Any]]:
    """The edited lines `just run finish` lists (tools/runs/run_loop.py#verdict_lines):
    {id, topic, edits: {field: text}, player_sex: {verdict, words?, shape?,
    why?} or null, dropped?: why a verdict was set aside}."""
    with open(path, encoding='utf-8') as stream:
        data = json.load(stream)
    if not isinstance(data, list):
        raise ValueError(f"{path}: not a JSON list")
    for number, entry in enumerate(data, 1):
        edits = entry.get('edits') if isinstance(entry, dict) else None
        if not isinstance(edits, dict) or not str(entry.get('id') or ''):
            raise ValueError(f"{path}: entry {number} needs an id and its edits")
        if set(edits) - set(HASHED_FIELDS):
            raise ValueError(f"{path}: entry {number} edits a field other than "
                             + ' or '.join(HASHED_FIELDS))
    return data


def verdict_problem(verdict: Any) -> str:
    """Why a verdict cannot become a row, or ""."""
    if not isinstance(verdict, dict):
        return 'no verdict'
    if verdict.get('verdict') not in RUN_VERDICTS:
        return f"verdict {verdict.get('verdict')!r} is neither twin nor none"
    if verdict['verdict'] == TWIN:
        lacking = [n for n in ('words', 'shape', 'why') if not one_line(str(verdict.get(n) or ''))]
        if lacking:
            return 'a twin verdict without ' + ', '.join(lacking)
    return ''


def run_plan(index: player_sex.Index, reviewed: Reviewed, entries: list[dict[str, Any]],
             applied: bool) -> RunPlan:
    """The rows a run's verdicts make. Each entry's line is found in every
    plugin that holds it, as `batch apply` writes every copy; a line of a
    kind no sweep reads or split by player sex takes no row (`needs_no_row`).
    The hash is the line's `review_hash` with the run's edits: as it stands
    when `applied` (a field that differs from the run's text is reported,
    not judged), with the edits laid over it otherwise. A line whose row
    already matches that hash keeps it, so an unchanged line keeps a
    sweep's verdict.

    Before the apply, a twin id that names no line while its male line
    exists is the female half of a split the apply makes: a mod layer
    emits a `split` row's halves only once the twin has text
    (tools/mods/generate.py#Generator.own_split). That half tests PcSex,
    so it takes no row (`needs_no_row`); it is counted, not refused.
    After the apply the rebuilt build holds it."""
    from tools.checks.player_sex_scan import choices
    reused = reused_ids(index)
    plan = RunPlan([], [], 0, [], [])
    seen: set[tuple[str, str, str]] = set()
    suffix = align.TWIN_SUFFIX
    for entry in entries:
        iid, topic = str(entry['id']), str(entry.get('topic') or '') or None
        edits: dict[str, str] = {k: str(v) for k, v in entry['edits'].items()}
        places = matches(index, '', iid, topic)
        if not places and not applied and iid.lower().endswith(suffix.lower()) \
                and matches(index, '', iid[:-len(suffix)], topic):
            plan.new_twins += 1
            continue
        if not places:
            raise ValueError(f"{iid} ({topic or 'no topic'}): names no line")
        if topic is None and len({(p.plugin, p.topic.lower()) for p in places}) > len(
                {p.plugin for p in places}):
            raise ValueError(f"{iid}: the id is in two topics; the entry needs its topic")
        verdict = entry.get('player_sex')
        problem = verdict_problem(verdict)
        if problem == 'no verdict' and entry.get('dropped'):
            problem = str(entry['dropped'])
        for place in places:
            if needs_no_row(place):
                continue
            rec, spec = place.rec, line_spec(place)
            key = (place.plugin.lower(), iid.lower(), place.topic.lower())
            if key in seen:
                raise ValueError(f"{spec}: listed twice")
            seen.add(key)
            if applied:
                differ = [f for f, text in edits.items() if str(rec.get(f) or '') != text]
                if differ:
                    plan.unjudged.append((spec, f"its {', '.join(differ)} is not the run's "
                                                "text; was the batch applied?"))
                    continue
            text = edits.get('text', str(rec.get('text') or ''))
            labels = choices(edits.get('script_text', str(rec.get('script_text') or '')))
            new_hash = review_hash(text, labels,
                                   (rec.get('data') or {}).get('dialogue_type'))
            row = reviewed.find(place.plugin, iid, place.topic,
                                (place.plugin.lower(), iid.lower()) in reused)
            if row is not None and row.hash == new_hash:
                plan.current += 1
                if not problem and verdict['verdict'] != row.verdict:
                    plan.disagree.append(f"{spec}: keeps its {row.verdict} row "
                                         f"(source {row.source}); the verifier said "
                                         f"{verdict['verdict']}")
                continue
            if problem:
                plan.unjudged.append((spec, problem))
                continue
            plan.lines.append({'plugin': place.plugin, 'id': str(rec.get('id') or ''),
                               'topic': place.topic, 'hash': new_hash,
                               'type': str((rec.get('data') or {}).get('dialogue_type') or '')})
            if verdict['verdict'] == TWIN:
                plan.twins.append({'plugin': place.plugin, 'id': str(rec.get('id') or ''),
                                   'topic': place.topic, 'words': verdict['words'],
                                   'shape': verdict['shape'], 'why': verdict['why']})
    return plan


def report_run(plan: RunPlan, layer: str, applied: bool) -> None:
    """What a run's verdicts leave: the twin verdicts, now scan candidates;
    the current rows a verdict disagrees with; and the run's lines that
    lack a verdict, with how to judge them. After the write the scan
    decides which lines still want one (a `SameSex` or vanilla-pair line
    needs none) and names any other unreviewed line of the layer."""
    from tools.checks import player_sex_scan as scan
    if plan.new_twins:
        print(f"player-sex-review: {plan.new_twins} female twins the apply makes; each "
              "tests PcSex, so it takes no row")
    if plan.twins:
        print(f"player-sex-review: {len(plan.twins)} twin verdicts; "
              + ('' if applied else 'once applied, ')
              + "the scan lists their lines as candidates for a later player-sex run "
              "(`python3 -m tools.checks.player_sex_scan`)")
    for line in plan.disagree:
        print(f"player-sex-review: {line}")
    unjudged = plan.unjudged
    found: scan.Scan | None = None
    if applied:
        try:
            found = scan.scan(layer, set())
        except OSError as error:
            print(f"player-sex-review: cannot list the unreviewed lines ({error}); run "
                  "`just align`, then `python3 -m tools.checks.player_sex_scan`")
        if found is not None:
            left = {f"{u.plugin}|{u.rec.get('id')}|{u.topic}".lower() for u in found.unreviewed}
            unjudged = [(spec, why) for spec, why in unjudged if spec.lower() in left]
    if unjudged:
        print(f"player-sex-review: {len(unjudged)} edited lines lack a verdict"
              + ('' if applied else ' (a SameSex line or vanilla-pair half among them '
                 'needs none)') + ':')
        for spec, why in unjudged:
            print(f"  {spec}: {why}")
        print(JUDGE_HINT)
    if found is not None:
        print(f"player-sex-review: {len(found.unreviewed)} lines still unreviewed")
        for line in scan.unreviewed_lines(found.unreviewed):
            print(line)
        for stale in found.stale_reviewed:
            print(stale.stale_line('player-sex-review'))
        for line in found.full_slots:
            print(f"player-sex-review: a full-slots verdict does not hold: {line}")


def report_unreviewed(layer: str) -> None:
    """Print what the scan still finds unreviewed after a write, so a line
    the write missed shows at once (RUN-A385), and the rows that name no
    line."""
    from tools.checks import player_sex_scan as scan
    try:
        found = scan.scan(layer, set())
    except OSError as error:
        print(f"player-sex-review: cannot list the unreviewed lines ({error}); run "
              "`just align`, then `python3 -m tools.checks.player_sex_scan`")
        return
    print(f"player-sex-review: {len(found.unreviewed)} lines still unreviewed")
    for line in scan.unreviewed_lines(found.unreviewed):
        print(line)
    for stale in found.stale_reviewed:
        print(stale.stale_line('player-sex-review'))
    for line in found.full_slots:
        print(f"player-sex-review: a full-slots verdict does not hold: {line}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0], allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    one = commands.add_parser('none', allow_abbrev=False,
                              help='record a one-off ruling: these lines do not gender the '
                                   'player')
    two = commands.add_parser('twin', allow_abbrev=False,
                              help='record a one-off ruling: these lines gender the player and '
                                   'want a twin')
    full = commands.add_parser('full-slots', allow_abbrev=False,
                               help='record a one-off ruling: these lines stay one line, '
                                    'every filter slot taken, and their published clip '
                                    'speaks for them (DEC-0390(4))')
    for sub in (one, two, full):
        sub.add_argument('--ids', nargs='+', default=[],
                         help='the lines: <id>, <id>@<topic> or plugin|id|topic')
        sub.add_argument('--ids-file', help='also the lines of this file, one per line ("#" '
                                            'comments skipped), as `unsplit` reads them')
        sub.add_argument('--source', required=True, help="the rows' source (editor, a sweep)")
        sub.add_argument('--layer', default='', help='the layer (default: the root layer)')
    one.add_argument('--note', required=True, help='why the lines need no twin')
    two.add_argument('--words', required=True,
                     help='the words that change for a female player, pieces separated by '
                          'commas or semicolons')
    two.add_argument('--shape', required=True,
                     help='the kind of reference ("address", "choice label", ...); bucketed '
                          'as `import` buckets it')
    two.add_argument('--note', required=True, help='why the lines want a twin')
    full.add_argument('--note', required=True, help='why the lines keep their clip\'s words')
    imp = commands.add_parser('import', allow_abbrev=False,
                              help="record a sweep's verdicts in the table")
    imp.add_argument('--slices', required=True,
                     help="a glob of the sweep's JSONL slices (`player_sex_scan "
                          "--unreviewed-out` format)")
    imp.add_argument('--twins', required=True,
                     help='a JSON list of {id, plugin?, topic, words, shape, why}, the '
                          'lines confirmed to need a twin')
    imp.add_argument('--source', required=True, help="the rows' source, the sweep's name")
    imp.add_argument('--note', default='', help="the none rows' note")
    imp.add_argument('--layer', default='', help='the layer (default: the root layer)')
    run = commands.add_parser('run', allow_abbrev=False,
                              help="record a batch run's verdicts on the lines it edited")
    run.add_argument('--file', required=True,
                     help='tmp/runs/<run>.player-sex.json, which `just run finish` writes')
    run.add_argument('--source', required=True, help="the rows' source, the run's name")
    run.add_argument('--layer', default='', help='the layer (default: the root layer)')
    run.add_argument('--dry-run', action='store_true',
                     help="lay the run's edits over the lines, write nothing and say what "
                          "would be written")
    args = parser.parse_args(argv)
    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    path = str(layout.place(layer, 'player-sex-reviewed'))
    try:
        if not (args.command == 'run' and args.dry_run):
            # Hash each line as the scan will read it: from a current build.
            current_build(layer)
        index = player_sex.layer_index(layer)
        if args.command == 'run':
            reviewed = read(path)
            plan = run_plan(index, reviewed, read_run(args.file), not args.dry_run)
            rows, counts = merge(reviewed.rows, plan.lines, plan.twins, args.source,
                                 RUN_NOTE, reused_ids(index))
            what = f"{len(plan.lines)} lines of the run ({plan.current} keep a current row)"
        elif args.command in ('none', 'twin', FULL_SLOTS):
            specs = list(args.ids) + (player_sex.read_ids(args.ids_file) if args.ids_file
                                      else [])
            if not specs:
                raise ValueError("no line given (--ids or --ids-file)")
            if not one_line(args.note):
                raise ValueError("no note")
            lines = line_items(index, specs)
            if args.command == FULL_SLOTS:
                refused = full_slots_refusals(index, specs, published_texts(layer))
                if refused:
                    raise ValueError('the verdict does not hold: ' + '; '.join(refused))
            twins: list[dict[str, Any]] = []
            if args.command == 'twin':
                twins = [{'plugin': item['plugin'], 'id': item['id'], 'topic': item['topic'],
                          'words': args.words, 'shape': args.shape, 'why': args.note}
                         for item in lines]
            rows, counts = merge(read(path).rows, lines, twins, args.source,
                                 args.note if args.command != 'twin' else '',
                                 reused_ids(index),
                                 FULL_SLOTS if args.command == FULL_SLOTS else NONE)
            what = f"{len(lines)} lines"
        else:
            paths = sorted(glob.glob(args.slices))
            if not paths:
                raise ValueError(f"no slice matches {args.slices}")
            lines = read_slices(paths)
            with open(args.twins, encoding='utf-8') as stream:
                twins = json.load(stream)
            if not isinstance(twins, list):
                raise ValueError(f"{args.twins}: not a JSON list")
            rows, counts = merge(read(path).rows, lines, twins, args.source, args.note,
                                 reused_ids(index))
            what = f"{len(lines)} lines from {len(paths)} slices"
    except (OSError, ValueError) as error:
        print(f"player-sex-review: {error}; nothing written", file=sys.stderr)
        return 1
    dry = args.command == 'run' and args.dry_run
    if not dry:
        write(path, rows)
    print(f"player-sex-review: {what}: "
          f"{counts[TWIN]} twin, {counts[NONE]} none"
          + (f", {counts[FULL_SLOTS]} full-slots" if counts[FULL_SLOTS] else '')
          + f"; {counts['replaced']} replace a row, "
          f"{counts['added']} are new; {len(rows)} rows "
          + ("(dry run, nothing written)" if dry else f"-> {path}"))
    if args.command == 'run':
        report_run(plan, layer, not dry)
    else:
        report_unreviewed(layer)
    return 0


if __name__ == '__main__':
    sys.exit(main())
