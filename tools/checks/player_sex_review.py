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
             checks), scan (a line the retired regex rules flagged, read by
             a run), keep (a ruling of the retired player-sex-keep list),
             editor (a ruling), or the name a later sweep gives `import`
    words    twin rows: the words that change for a female player, pieces
             separated by commas or semicolons; "(xN)" after a piece and
             any other parenthesis are asides (`pieces`)
    shape    twin rows: what kind of reference it is ("address noun",
             "third person", "copula+adj")
    note     why; required on a twin row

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

`none` and `twin` record a one-off ruling, a row per line named, with
plugin, id, topic, type and hash taken from the line as it stands
(`locate`, `line_items`), so nobody types or slices a row by hand (STATUS
A385: four hand-typed rows of A382 named the wrong topic of a reused id):

    python3 -m tools.checks.player_sex_review none --ids <line>... \
        [--ids-file <path>] --source <name> --note <text> [--layer <id>]
    python3 -m tools.checks.player_sex_review twin --ids <line>... \
        [--ids-file <path>] --words <words> --shape <shape> --source <name> \
        --note <why> [--layer <id>]

A line is `<id>`, `<id>@<topic>` or `plugin|id|topic`; an id the plugin
uses in two topics needs its topic. A twin id that names no line names
its male line, so the unsplit list of a run (`tmp/runs/<run>.unsplit.txt`)
serves as is after `player_sex unsplit`. `twin` buckets its shape as
`import` does (`shape_bucket`) and gives every line it names the same
words, shape and note. Every command replaces a line's old row, and only
that line's (`merge`), then prints the lines the scan still finds
unreviewed, which the check set requires to be none.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Collection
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


# --- importing a sweep's verdicts -----------------------------------------------

def one_line(text: str) -> str:
    """A field the table can hold: no tab, no line break."""
    return re.sub(r'\s+', ' ', text or '').strip()


def shape_bucket(shape: str) -> str:
    """A reader's free shape as one of the table's shapes; a Choice label
    becomes CHOICE_SHAPE, which the scan routes to the labels (the A380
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
          reused: Collection[tuple[str, str]] = frozenset()) -> tuple[list[Row], Counter[str]]:
    """The table with a row per slice line: `twin` with the twins entry's
    words, shape and why where one names the line, `none` (with `note`)
    otherwise. A line's old row goes, matched as `Reviewed.find` matches:
    by plugin and id, and by topic only where the table or the slices hold
    the id twice or the plugin uses it in two topics (`reused`, lowercased
    (plugin, id) pairs, `reused_ids`): one row of such an id belongs to its
    other topic's line, not to a renamed topic (STATUS A385). A twins entry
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
                           NONE, source, '', '', one_line(note)))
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

    def matches(want: str) -> list[player_sex.Located]:
        return [place for name in index.plugins
                if not plugin or name.lower() == plugin.lower()
                for place in index.infos.get((name, want.lower()), [])
                if topic is None or place.topic.lower() == topic.lower()]
    found = matches(iid)
    suffix = align.TWIN_SUFFIX
    if not found and iid.lower().endswith(suffix.lower()):
        found = matches(iid[:-len(suffix)])
    if not found:
        raise ValueError(f"{spec}: names no line")
    if len(found) > 1:
        where = '; '.join(sorted(f"{f.plugin}|{f.rec.get('id')}|{f.topic}" for f in found))
        raise ValueError(f"{spec}: names {len(found)} lines ({where}); give the topic as "
                         "<id>@<topic>, or plugin|id|topic")
    place = found[0]
    kind = str((place.rec.get('data') or {}).get('dialogue_type') or '')
    if kind not in player_sex.SPLIT_KINDS:
        raise ValueError(f"{spec}: a {kind or 'kindless'} line, which no sweep reads")
    if any(f.get('function') == align.PC_SEX for f in place.rec.get('filters') or []):
        raise ValueError(f"{spec}: split by player sex; the pair table guards it, so it "
                         "needs no row")
    return place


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
                      'hash': review_hash(text, labels)})
    return items


def report_unreviewed(layer: str) -> None:
    """Print what the scan still finds unreviewed after a write, so a line
    the write missed shows at once (STATUS A385), and the rows that name no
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0], allow_abbrev=False)
    commands = parser.add_subparsers(dest='command', required=True)
    one = commands.add_parser('none', allow_abbrev=False,
                              help='record a one-off ruling: these lines do not gender the '
                                   'player')
    two = commands.add_parser('twin', allow_abbrev=False,
                              help='record a one-off ruling: these lines gender the player and '
                                   'want a twin')
    for sub in (one, two):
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
    args = parser.parse_args(argv)
    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    path = str(layout.place(layer, 'player-sex-reviewed'))
    try:
        index = player_sex.layer_index(layer)
        if args.command in ('none', 'twin'):
            specs = list(args.ids) + (player_sex.read_ids(args.ids_file) if args.ids_file
                                      else [])
            if not specs:
                raise ValueError("no line given (--ids or --ids-file)")
            if not one_line(args.note):
                raise ValueError("no note")
            lines = line_items(index, specs)
            twins: list[dict[str, Any]] = []
            if args.command == 'twin':
                twins = [{'plugin': item['plugin'], 'id': item['id'], 'topic': item['topic'],
                          'words': args.words, 'shape': args.shape, 'why': args.note}
                         for item in lines]
            rows, counts = merge(read(path).rows, lines, twins, args.source,
                                 args.note if args.command == 'none' else '',
                                 reused_ids(index))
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
    write(path, rows)
    print(f"player-sex-review: {what}: "
          f"{counts[TWIN]} twin, {counts[NONE]} none; {counts['replaced']} replace a row, "
          f"{counts['added']} are new; {len(rows)} rows -> {path}")
    report_unreviewed(layer)
    return 0


if __name__ == '__main__':
    sys.exit(main())
