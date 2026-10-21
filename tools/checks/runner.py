"""Run the required checks of a layer sequentially and retain source-bound evidence.

Usage: python3 -m tools.checks.runner [--layer ID] [--out DIR | --status DIR |
       --ratchet [RECEIPT]] [--staged]

`just check [layer]` runs it; `--staged` is the pre-commit hook's mode, which
selects the checks the staged paths can affect and runs the unit tests when
code or tests are staged (plan/261020-0900/I4). Every path comes from
tools/layout.py: the commands, the receipt basis, the receipts under the
layer's tmp folder, the ratchet file and the classification of a staged path.

Some of the counts a run records cannot be zero yet: the `variety` rows
that no longer excuse a hit, the `topics` heuristic warnings, the live
Spanish topics the pairing leaves unplaced and the `twins` same-speaker
drift groups. They are not gates, so nothing stopped them from rising. The
layer's ratchet file (check, metric, value, note) is the baseline for
exactly the metrics it lists: a run above its value fails, and a run below
it fails too, with `lower it`, so the file always states the truth and an
improvement is a visible diff. `--ratchet` writes the last run's values back
into the file, keeping the notes.
"""
import argparse
import copy
from dataclasses import dataclass
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from collections.abc import Callable
from typing import Any, TypeAlias

from tools.layout import UNCHECKED as UNCHECKED_PARTS, Tree, tree
from tools.tree import keeps  # the one reader for the tree's TSV files, TOOLING 181

JsonObject: TypeAlias = dict[str, Any]
BlobReader: TypeAlias = Callable[[str, str], bytes | None]


def commands_for(layer: str) -> dict[str, list[str]]:
    """The check set of one layer, in run order."""
    return {
        # Alignment is shared by every table-backed checker. Keep it in the
        # receipt as an ordinary check, then call dependency-free leaf recipes;
        # the public `just lint`, `just links`, etc. still align themselves for
        # standalone use.
        'align': ['just', 'align', layer],
        'lint': ['just', '_lint', layer, '--json'],
        # Every cell a filter or script names must still exist at runtime
        # (English masters from `align`, then the Spanish plugins).
        'cell-refs': ['python3', '-m', 'tools.checks.cell_refs', '--layer', layer],
        # Every Spanish cell filter and GetPCCell/ShowMap literal covers the
        # cells its English covers (value level, no record ids; TOOLING 241).
        'cell-parity': ['python3', '-m', 'tools.checks.cell_parity', '--layer', layer],
        'typecheck': ['just', '_typecheck', layer],
        'build': ['just', 'build', layer],
        'spell': ['nix', 'develop', '-c', 'just', 'spell', layer],
        'variety': ['just', 'variety', layer],
        # Every character the default font draws is in the shipped font's
        # cmap and .omwfont Codes (tools/checks/glyphs.py, TOOLING 374).
        'glyphs': ['python3', '-m', 'tools.checks.glyphs', '--layer', layer],
        # The written form of the text: marks, spaces, quotes, capitals the
        # logs lower, numbers, and the placeholders and book tags the
        # English has (tools/checks/typography.py#RULES lists them all);
        # exceptions in the layer's typography-keep file. Reads the aligned
        # table `align` wrote.
        'typography': ['python3', '-m', 'tools.checks.typography', '--layer', layer],
        # The engine UI strings against OpenMW's pinned English l10n: key
        # parity and order, YAML, ICU placeholders (tools/checks/
        # l10n_check.py, TOOLING 146). Errors gate; warnings are recorded.
        'l10n': ['python3', '-m', 'tools.checks.l10n_check', '--layer', layer],
        # The declared hyperlink manifest (docs: docs/links.md, TOOLING
        # 301): every link of every spoken line declared, and every topic the
        # English makes learnable still learnable in Spanish. It is the link
        # gate: `topic-graph` is no longer run here (TOOLING 323), because
        # every missing or stray link it reports is also a linkmap problem
        # (tests/test_linkmap.py#TopicGraphSubsumedTest). `just topic-graph`
        # stays as a diagnostic.
        'linkmap': ['python3', '-m', 'tools.links.linkmap', 'check', '--layer', layer],
        'linkmap-learnable': ['python3', '-m', 'tools.links.linkmap', 'learnable',
                              '--layer', layer],
        'topics': ['just', '_topics', layer],
        'coverage': ['just', '_coverage', layer],
        'esm-reverts': ['just', '_esm-reverts', layer, '--json'],
        # Every DELETED interior deletes each vanilla reference of its cell, by
        # RefNum (DECISIONS 203); a gate, no ratchet row.
        'cell-stubs': ['just', '_cell-stubs', layer, '--json'],
        'dupes': ['just', '_dupes', layer],
        # One speaker saying one English line two ways (tools/checks/twin_drift.py);
        # ratcheted at 0, deliberate groups in the layer's twins keep file.
        'twins': ['python3', '-m', 'tools.checks.twin_drift', '--layer', layer],
        # Every line split by player sex has its twin in place, with the
        # right filters, and neither half changed since the pair was
        # accepted (tools/checks/player_sex.py, DECISIONS 388).
        'player-sex': ['python3', '-m', 'tools.checks.player_sex', 'check', '--layer', layer],
        # Every `@form#` explicit link sits in a female twin's spoken line and
        # has a phrase-forms row naming a live topic; no row goes unused
        # (tools/links/phrase_forms.py, DECISIONS 388(2)).
        'phrase-forms': ['python3', '-m', 'tools.links.phrase_forms', 'check', '--layer', layer],
        # Every DECISIONS and TOOLING entry is cited in the digest, and every
        # cite names a real entry (tools/checks/digest_check.py).
        'digest': ['just', '_digest', '--json'],
        # No live doc cites a repository path git does not track
        # (tools/checks/doc_paths.py, plan/261020-0900/I5).
        'doc-paths': ['just', '_doc-paths'],
    }


STRUCTURAL_CHECKS: tuple[str, ...] = ('topics', 'dupes', 'esm-reverts', 'cell-stubs',
                                       'linkmap', 'linkmap-learnable', 'digest')
LINKMAP_CHECKS: tuple[str, ...] = ('linkmap', 'linkmap-learnable')
# The checks a commit that stages only docs runs: a log runs both, any
# other live doc only the doc-path gate.
LOG_CHECKS: tuple[str, ...] = ('digest', 'doc-paths')
DOC_CHECKS: tuple[str, ...] = ('doc-paths',)
# The doc names (tools/layout.py) the digest gate reads.
DIGEST_DOCS: tuple[str, ...] = ('decisions', 'tooling', 'digest')
# Code: any change can change what every check reports, and runs the tests.
CODE_PREFIXES: tuple[str, ...] = ('tools/', 'scripts/', 'tests/')
# Inside a plugin directory, the record files tes3conv's split writes.
DIALOGUE_PATH = re.compile(r'^\d+_Dialogue/.*\.json$')
SCRIPT_PATH = re.compile(r'^\d+_Script\.json$')
TYPE_PATH = re.compile(r'^\d+_[^/]+\.json$')
CELL_PATH = re.compile(r'^\d+_Cell/.*\.json$')
HEADER_PATH = re.compile(r'^00_Header\.json$')


def git_blob(root: Path, side: str, path: str) -> bytes | None:
    """Read one path from HEAD or the index; a missing blob returns None."""
    revision = f':{path}' if side == 'index' else f'HEAD:{path}'
    result = subprocess.run(['git', 'show', revision], cwd=root,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return result.stdout if result.returncode == 0 else None


def staged_paths(root: Path) -> list[str]:
    """The paths in the index relative to HEAD (every path on a first commit)."""
    head = subprocess.run(['git', 'rev-parse', '--verify', '-q', 'HEAD'], cwd=root,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    against = [] if head.returncode == 0 else [subprocess.run(
        ['git', 'hash-object', '-t', 'tree', '/dev/null'], cwd=root,
        stdout=subprocess.PIPE, text=True, check=True).stdout.strip()]
    result = subprocess.run(['git', 'diff', '--cached', '--name-only', '-z', *against],
                            cwd=root, stdout=subprocess.PIPE, check=True)
    return [p.decode('utf-8') for p in result.stdout.split(b'\0') if p]


def json_value(blob: bytes | None) -> Any | None:
    """Decode a JSON blob, returning None when it is absent or malformed."""
    if blob is None:
        return None
    try:
        return json.loads(blob)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def dialogue_shape(blob: bytes | None, check: str) -> Any | None:
    """Dialogue JSON with only changes irrelevant to `check` erased."""
    value = json_value(blob)
    if not isinstance(value, list):
        return None
    shaped = copy.deepcopy(value)
    for record in shaped:
        if not isinstance(record, dict) or record.get('type') != 'DialogueInfo':
            continue
        if 'text' not in record:
            continue
        if check == 'topics':
            record['text'] = ('prose',)
        elif check == 'dupes':
            text_value = str(record.get('text') or '').strip()
            sound_value = str(record.get('sound_path') or '').strip()
            record['text'] = ('speaks', bool(text_value or sound_value))
    return shaped


def kind(layout: Tree, path: str) -> str:
    """What a staged path is to the checks: 'code', 'data' (a part a check
    reads, or a layer declaration), 'log' (a doc the digest gate reads),
    'doc' (any other Markdown file, which the doc-path gate reads) or
    'none'."""
    if path == 'justfile' or path.startswith(CODE_PREFIXES):
        return 'code'
    if any(path == layout.doc(name).relative_to(layout.root).as_posix()
           for name in DIGEST_DOCS):
        return 'log'
    owner = layout.owner(path)
    if owner is not None and owner[1] not in UNCHECKED_PARTS:
        return 'data'
    if path.endswith('.md'):
        return 'doc'
    return 'none'


def plugin_file(owner: tuple[str, str, str] | None) -> str:
    """The path inside its plugin directory of a plugin file, else ""."""
    if owner is None or owner[1] != 'plugins' or '/' not in owner[2]:
        return ''
    return owner[2].split('/', 1)[1]


def affects_structure(check: str, paths: list[str], read_blob: BlobReader,
                      layout: Tree) -> bool:
    """Whether staged paths can change the invariant guarded by `check`."""
    for path in paths:
        what = kind(layout, path)
        if what == 'code':
            return True
        if what == 'log':
            if check == 'digest':
                return True
            continue
        owner = layout.owner(path)
        if owner is None:
            continue
        part, inside = owner[1], plugin_file(owner)
        # A layer declaration chooses the masters and plugins every check reads.
        if part == 'declaration':
            return True
        if part == 'topics' or (check == 'topics' and part == 'ratchet'):
            return True
        if check == 'dupes' and part == 'dupes-keep':
            return True
        # Any dialogue text can gain or lose a link, and a script's AddTopic
        # teaches a topic, so the manifest checks run on every such change.
        # The phrase forms say which topic an explicit link opens.
        if check in LINKMAP_CHECKS and (part in ('links', 'phrase-forms')
                                        or DIALOGUE_PATH.match(inside)
                                        or SCRIPT_PATH.match(inside)):
            return True
        # Every non-text value is compared with the masters (TOOLING 212 as
        # amended): records, cells, the keep file, and dialogue whose shape
        # outside the text changed.
        if check == 'esm-reverts' and (part == 'esm-drift-keep' or CELL_PATH.match(inside)
                                       or (TYPE_PATH.match(inside)
                                           and not DIALOGUE_PATH.match(inside))):
            return True
        if check == 'cell-stubs' and (CELL_PATH.match(inside) or HEADER_PATH.match(inside)):
            return True
        if check in ('topics', 'dupes', 'esm-reverts') and DIALOGUE_PATH.match(inside):
            shape = 'topics' if check == 'esm-reverts' else check
            before = dialogue_shape(read_blob('head', path), shape)
            after = dialogue_shape(read_blob('index', path), shape)
            if before is None or after is None or before != after:
                return True
    return False


def select(layout: Tree, layer: str, paths: list[str], read_blob: BlobReader
           ) -> tuple[dict[str, list[str]], JsonObject, bool]:
    """(commands, selection, run the unit tests) for staged paths.

    The one place that decides what a commit runs (plan/261020-0900/I4):
    code or data runs every check (structural checks only when the paths
    can affect them) and code or tests run the unit tests; a commit that
    stages only docs runs the doc-path gate, and the digest gate too when
    a log is among them; anything else runs nothing.
    """
    kinds = {kind(layout, path) for path in paths}
    every = commands_for(layer)
    if kinds & {'code', 'data'}:
        skipped = [name for name in STRUCTURAL_CHECKS
                   if not affects_structure(name, paths, read_blob, layout)]
    elif 'log' in kinds:
        skipped = [name for name in every if name not in LOG_CHECKS]
    elif 'doc' in kinds:
        skipped = [name for name in every if name not in DOC_CHECKS]
    else:
        skipped = list(every)
    commands = {name: command for name, command in every.items() if name not in skipped}
    selection: JsonObject = {'mode': 'staged', 'paths': paths,
                             'checks': list(commands), 'skipped': skipped}
    return commands, selection, 'code' in kinds


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def basis(layout: Tree, layer: str) -> dict[str, str]:
    """Every file a run of the layer's checks depends on, hashed: the layer's
    inputs as the layout lists them, the code, and the docs the digest gate
    reads. A receipt whose basis changed is stale."""
    root = layout.root
    paths: set[Path] = set(layout.inputs(layer))
    for directory, pattern in [('tools', '*.py'), ('tools', '*.sh'), ('scripts', '*.sh')]:
        paths.update((root / directory).rglob(pattern))
    paths.update(root.glob('flake.*'))
    paths.add(root / 'justfile')
    paths.update(layout.doc(name) for name in DIGEST_DOCS)
    # The doc-path gate reads every Markdown file.
    paths.update(root.glob('*.md'))
    paths.update(layout.doc('docs').rglob('*.md'))
    return {str(p.relative_to(root)): sha(p) for p in sorted(paths) if p.is_file()}


def save(path: Path, value: JsonObject) -> None:
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)


def one_count(pattern: str, text: str) -> int:
    matches = re.findall(pattern, text, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError('missing or ambiguous checker summary')
    return int(matches[0])


def metrics(name: str, stdout: str, stderr: str) -> tuple[dict[str, int], bool]:
    if name == 'lint':
        report = json.loads(stdout)
        findings = report['findings']
        if not isinstance(findings, list):
            raise ValueError('invalid lint findings')
        names = prose = 0
        for finding in findings:
            status, field = finding['status'], finding['row']['field']
            if status not in ('allowed', 'divergence', 'non-enforcement'):
                raise ValueError('unknown lint finding status')
            if status != 'allowed':
                if field == 'name' or field.startswith('rank_names'):
                    names += 1
                else:
                    prose += 1
        # The stale count comes from the summary line on stderr, as it does
        # for every other exception file: a term exception that excuses
        # nothing is a decision that no longer describes the tree.
        stale = one_count(r'^check: \d+ divergences, \d+ reserved-word misuses, '
                          r'\d+ allowed by term exceptions, '
                          r'\d+ allowed by sense rules, (\d+) stale, '
                          r'\d+ non-enforcement$', stdout + '\n' + stderr)
        # Prose findings are a gate like the name rows since L02 closed the
        # last of them; the ratchet row that held them down is gone.
        return ({'name_issues': names, 'prose_issues': prose, 'stale': stale},
                names == 0 and prose == 0 and stale == 0)
    if name == 'linkmap':
        found = re.search(r'^linkmap: (\d+) unreachable, (\d+) undeclared, '
                          r'(\d+) new-accident, (\d+) not-carried, (\d+) unnoted, '
                          r'(\d+) stale \(\d+ rows\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('linkmap summary line not found')
        keys = ('unreachable', 'undeclared', 'new_accident', 'not_carried',
                'unnoted', 'stale')
        counts = {key: int(found.group(n)) for n, key in enumerate(keys, 1)}
        return counts, not any(counts.values())
    if name == 'linkmap-learnable':
        found = re.search(r'^linkmap-learnable: (\d+) ok, (\d+) accident-only, '
                          r'(\d+) unpaired, (\d+) lost, (\d+) dead-addtopic '
                          r'\(\d+ English-learnable topics\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('linkmap-learnable summary line not found')
        counts = {key: int(found.group(n)) for n, key in
                  enumerate(('ok', 'accident_only', 'unpaired', 'lost',
                             'dead_addtopic'), 1)}
        # accident-only is a warning (a topic taught only through links no
        # row calls intentional); it is recorded, not required.
        return counts, (counts['unpaired'] == 0 and counts['lost'] == 0
                        and counts['dead_addtopic'] == 0)
    if name == 'variety':
        found = re.search(r'^variety: (\d+) hits in \d+ records '
                          r'\(\d+ records skipped\), (\d+) stale \(\d+ kept\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('variety summary line not found')
        hits, stale = int(found.group(1)), int(found.group(2))
        # `stale` is recorded, not required: the `variety-keep` list is also the
        # tree's registry of records no script may rewrite, so a row with no
        # peninsular usage left is a question for the owner, not a failure.
        return {'hits': hits, 'stale': stale}, hits == 0
    if name == 'cell-refs':
        found = re.search(r'^cell-refs: (\d+) problems, (\d+) stale \(\d+ kept\)$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('cell-refs summary line not found')
        problems, stale = int(found.group(1)), int(found.group(2))
        return {'problems': problems, 'stale': stale}, problems == 0 and stale == 0
    if name in ('cell-parity', 'typography', 'phrase-forms'):
        found = re.search(rf'^{name}: (\d+) problems, (\d+) stale \(\d+ kept\)$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError(f'{name} summary line not found')
        problems, stale = int(found.group(1)), int(found.group(2))
        return {'problems': problems, 'stale': stale}, problems == 0 and stale == 0
    if name == 'topics':
        found = re.search(r'^topics: (\d+) problems \(rows \d+\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('topics summary line not found')
        problems = int(found.group(1))
        # Heuristic warnings are diagnostic, not problems (TOOLING 175);
        # recorded so the ratchet can hold them down.
        warned = one_count(r'^topics: (\d+) heuristic warnings$',
                           stdout + '\n' + stderr)
        return {'problems': problems, 'warnings': warned}, problems == 0
    if name == 'coverage':
        found = re.search(r'^coverage: (\d+) en-only, (\d+) es-only, (\d+) stale '
                          r'\(\d+ kept\) -> .+$', stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('coverage summary line not found')
        en_only, es_only, stale = (int(found.group(n)) for n in (1, 2, 3))
        return ({'en_only': en_only, 'es_only': es_only, 'stale': stale},
                en_only == 0 and es_only == 0 and stale == 0)
    if name == 'dupes':
        found = re.search(r'^dupes: (\d+) line, (\d+) topic, (\d+) stale '
                          r'\(\d+ kept\) -> .+$', stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('dupes summary line not found')
        lines, topics, stale = (int(found.group(n)) for n in (1, 2, 3))
        return ({'lines': lines, 'topics': topics, 'stale': stale},
                lines == 0 and topics == 0 and stale == 0)
    if name == 'twins':
        # The group count is held by the ratchet (at 0 since the sweep,
        # DECISIONS 258); a stale row of the `twins-keep` file fails here, as in
        # every exception file.
        found = re.search(r'^twin-drift: (\d+) groups, \d+ records, (\d+) stale '
                          r'\(\d+ kept\) -> .+$', stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('twin-drift summary line not found')
        stale = int(found.group(2))
        # Lines with no speaker id, per topic and English (TOOLING 261): the
        # spoken-topic count is ratcheted, the Voice-topic count is recorded
        # for the Voice pass and has no ratchet row.
        loose = re.search(r'^twin-drift speakerless: (\d+) spoken groups, \d+ records; '
                          r'(\d+) Voice groups, \d+ records \(not ratcheted\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if loose is None:
            raise ValueError('twin-drift speakerless summary line not found')
        # Script literals grouped by their English string
        # (tools/checks/twin_drift.py#literal_groups): ratcheted at 0 like the
        # speaker groups.
        literal = re.search(r'^twin-drift literals: (\d+) groups, \d+ records -> .+$',
                            stdout + '\n' + stderr, re.MULTILINE)
        if literal is None:
            raise ValueError('twin-drift literals summary line not found')
        return ({'groups': int(found.group(1)), 'stale': stale,
                 'speakerless': int(loose.group(1)), 'voice': int(loose.group(2)),
                 'literals': int(literal.group(1))},
                stale == 0)
    if name == 'esm-reverts':
        report = json.loads(stdout)
        counts = {key: report[key] for key in ('reverts', 'drift', 'stale')}
        if not all(isinstance(value, int) for value in counts.values()):
            raise ValueError('invalid esm-reverts counts')
        return counts, counts['drift'] == 0 and counts['stale'] == 0
    if name == 'cell-stubs':
        report = json.loads(stdout)
        counts = {key: report[key] for key in ('missing', 'orphan')}
        if not all(isinstance(value, int) for value in counts.values()):
            raise ValueError('invalid cell-stubs counts')
        return counts, not any(counts.values())
    if name == 'digest':
        report = json.loads(stdout)
        counts = {key: report[key] for key in ('missing', 'unknown')}
        if not all(isinstance(value, int) for value in counts.values()):
            raise ValueError('invalid digest counts')
        return counts, not any(counts.values())
    if name == 'doc-paths':
        count = one_count(r'^doc-paths: (\d+) problems$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'player-sex':
        found = re.search(r'^player-sex: (\d+) problems, (\d+) pairs$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('player-sex summary line not found')
        problems, pairs = int(found.group(1)), int(found.group(2))
        return {'problems': problems, 'pairs': pairs}, problems == 0
    if name == 'glyphs':
        count = one_count(r'^glyphs: (\d+) problems$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'l10n':
        text = stdout + '\n' + stderr
        if re.search(r'^l10n: (?:layer \S+ has no l10n assets|no es\.yaml files found), '
                     r'nothing to check$', text, re.MULTILINE):
            return {'errors': 0, 'warnings': 0}, True
        found = re.findall(r'^l10n: (\d+) errors, (\d+) warnings in \d+ file\(s\)$',
                           text, re.MULTILINE)
        if len(found) != 1:
            raise ValueError('missing or ambiguous l10n summary')
        errors, warnings = (int(n) for n in found[0])
        # Warnings (a value equal to the English, a GameSetting mismatch) are
        # often deliberate (TOOLING 146): recorded, not required.
        return {'errors': errors, 'warnings': warnings}, errors == 0
    if name in ('align', 'build'):
        return {}, True  # just uses bash -euo pipefail; every recipe command must succeed.
    patterns = {
        'typecheck': ('kind_mismatches', r'^typecheck: (\d+) kind mismatches$'),
        'spell': ('unknown_words', r'^spell: (\d+) unknown words, \d+ occurrences, \d+ accent-only -> .+$'),
    }
    key, pattern = patterns[name]
    count = one_count(pattern, stdout + '\n' + stderr)
    return {key: count}, count == 0


RATCHET_COLUMNS: tuple[str, ...] = ('check', 'metric', 'value', 'note')


@dataclass(frozen=True)
class Baseline:
    """One ratchet row: the metric it names and the value it allows."""
    check: str
    metric: str
    value: int
    row: keeps.Row


def read_ratchet(path: Path) -> list[Baseline]:
    """The ratchet rows, in file order. A missing file ratchets nothing."""
    read = keeps.read(str(path), RATCHET_COLUMNS)
    rows: list[Baseline] = []
    seen: dict[tuple[str, str], keeps.Row] = {}
    for row in read.rows.values():
        check, metric, value = row.values
        if not value.isdigit():
            raise ValueError(f'{row.where()}: value must be a count')
        if (check, metric) in seen:
            raise ValueError(f'{row.where()}: {check}.{metric} already at '
                             f'line {seen[(check, metric)].line}')
        seen[(check, metric)] = row
        rows.append(Baseline(check, metric, int(value), row))
    return rows


def produced(receipt: JsonObject) -> dict[tuple[str, str], int]:
    """Every metric the run recorded, keyed by check and metric name."""
    return {(row['name'], metric): value
            for row in receipt['checks']
            for metric, value in row.get('metrics', {}).items()}


def ratchet(path: Path, receipt: JsonObject,
            only: set[str] | None = None) -> JsonObject:
    """Compare the run against every ratchet row.

    Above the baseline is a regression; below it is a baseline that no
    longer states the truth, and both fail. A row naming a metric the run
    did not produce is stale, on the terms every exception file of the tree
    keeps. A metric with no row is simply not ratcheted.
    """
    now = produced(receipt)
    rows: list[JsonObject] = []
    problems: list[str] = []
    for baseline in read_ratchet(path):
        if only is not None and baseline.check not in only:
            continue
        value = now.get((baseline.check, baseline.metric))
        rows.append({'check': baseline.check, 'metric': baseline.metric,
                     'baseline': baseline.value, 'value': value})
        name = f'{baseline.check}.{baseline.metric}'
        if value is None:
            problems.append(baseline.row.stale_line('ratchet'))
        elif value > baseline.value:
            problems.append(f'ratchet: {name} {value} > {baseline.value}')
        elif value < baseline.value:
            problems.append(f'ratchet: {name} {value} < {baseline.value}, lower it')
    return {'rows': rows, 'problems': problems, 'passed': not problems}


def rewrite(path: Path, receipt: JsonObject) -> list[str]:
    """Write the run's values into the ratchet file, keeping comments and notes."""
    if receipt.get('selection', {}).get('mode') == 'staged':
        raise ValueError('cannot ratchet from a staged subset; run the full check set')
    read_ratchet(path)  # the format is validated before the file is touched
    now = produced(receipt)
    changed: list[str] = []
    lines: list[str] = []
    for number, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith('#'):
            lines.append(raw)
            continue
        check, metric, value, note = (p.strip() for p in raw.split('\t'))
        current = now.get((check, metric))
        if current is None:
            raise ValueError(f'{path.name}:{number}: {check}.{metric} '
                             'was not produced by this run')
        if str(current) != value:
            changed.append(f'{check}.{metric} {value} -> {current}')
        lines.append('\t'.join([check, metric, str(current), note]))
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return changed


def receipts(layout: Tree, layer: str) -> Path:
    """Where the layer's check receipts go."""
    return layout.tmp(layer) / 'checks'


def newest(layout: Tree, layer: str) -> Path:
    """The receipt directory of the layer's last run."""
    base = receipts(layout, layer)
    directories = [p for p in base.glob('*') if (p / 'receipt.json').is_file()]
    if not directories:
        raise ValueError(f'no receipt under {base}; run the checks first')
    return max(directories, key=lambda p: (p / 'receipt.json').stat().st_mtime)


def execute(layout: Tree, layer: str, out: Path,
            commands: dict[str, list[str]] | None = None,
            selection: JsonObject | None = None) -> JsonObject:
    """New directory only. Failures retain logs; an interrupted receipt never passes."""
    root = layout.root
    active = commands if commands is not None else commands_for(layer)
    selected = selection or {'mode': 'full', 'checks': list(active), 'skipped': []}
    out.mkdir(parents=True, exist_ok=False)
    receipt: JsonObject = {'version': 1, 'root': str(root), 'layer': layer,
               'status': 'running',
               'started': datetime.now(timezone.utc).isoformat(),
               'basis': basis(layout, layer), 'selection': selected,
               'checks': [], 'passed': False}
    save(out / 'receipt.json', receipt)
    try:
        for name, command in active.items():
            row: JsonObject = {'name': name, 'command': command, 'status': 'running',
                   'exit_code': None, 'passed': False}
            receipt['checks'].append(row)
            save(out / 'receipt.json', receipt)
            print(f'Checking {name}...', flush=True)
            stdout_path, stderr_path = out / f'{name}.stdout.log', out / f'{name}.stderr.log'
            try:
                with stdout_path.open('wb') as stdout, stderr_path.open('wb') as stderr:
                    result = subprocess.run(command, cwd=root, stdout=stdout, stderr=stderr)
                row['exit_code'] = result.returncode
                if result.returncode != 0:
                    row['error'] = f'command exited {result.returncode}'
                else:
                    row['metrics'], row['passed'] = metrics(
                        name, stdout_path.read_text(), stderr_path.read_text())
                    if not row['passed']:
                        row['error'] = 'required threshold exceeded'
            except (OSError, ValueError, KeyError, TypeError) as error:
                row['error'] = str(error)
            row['status'] = 'passed' if row['passed'] else 'failed'
            row['logs'] = {p.name: sha(p) for p in (stdout_path, stderr_path) if p.exists()}
            save(out / 'receipt.json', receipt)
            print(f"{name}: {row['status']} {row.get('metrics', row.get('error', ''))}", flush=True)
        try:
            only = set(active) if selected['mode'] == 'staged' else None
            receipt['ratchet'] = ratchet(layout.place(layer, 'ratchet'), receipt, only=only)
        except (OSError, ValueError) as error:
            receipt['ratchet'] = {'rows': [], 'problems': [f'ratchet: {error}'],
                                  'passed': False}
        for problem in receipt['ratchet']['problems']:
            print(problem, flush=True)
        after = basis(layout, layer)
        receipt['changed_inputs'] = sorted(p for p in receipt['basis'].keys() | after.keys()
                                          if receipt['basis'].get(p) != after.get(p))
        receipt['passed'] = (all(r['passed'] for r in receipt['checks'])
                             and receipt['ratchet']['passed']
                             and not receipt['changed_inputs'])
        receipt['status'] = 'passed' if receipt['passed'] else 'failed'
    except BaseException:
        receipt['status'] = 'interrupted'
        save(out / 'receipt.json', receipt)
        raise
    receipt['finished'] = datetime.now(timezone.utc).isoformat()
    save(out / 'receipt.json', receipt)
    return receipt


def inspect(layout: Tree, out: Path,
            commands: dict[str, list[str]] | None = None) -> JsonObject:
    """Whether a saved receipt still stands: complete, passed, its logs intact
    and its basis unchanged. `commands` is the check set it must have run
    (default: its layer's)."""
    receipt = json.loads((out / 'receipt.json').read_text())
    if receipt['version'] != 1 or receipt['root'] != str(layout.root):
        raise ValueError('unsupported receipt version or different checkout')
    layer = receipt.get('layer') or layout.root_id
    every = commands if commands is not None else commands_for(layer)
    checks = receipt['checks']
    selection = receipt.get('selection', {'mode': 'full', 'checks': list(every),
                                           'skipped': []})
    expected = selection.get('checks', [])
    valid_selection = (selection.get('mode') in ('full', 'staged')
                       and expected == [name for name in every if name in expected]
                       and set(expected) | set(selection.get('skipped', [])) == set(every)
                       and not set(expected) & set(selection.get('skipped', [])))
    complete = (valid_selection and [r['name'] for r in checks] == expected
                and all(r['command'] == every[r['name']] and r['passed']
                        and r['exit_code'] == 0 and r['status'] == 'passed' for r in checks))
    current = basis(layout, layer)
    stale = sorted(p for p in receipt['basis'].keys() | current.keys()
                   if receipt['basis'].get(p) != current.get(p))
    damaged: list[str] = []
    for row in checks:
        for filename, expected_sha in row.get('logs', {}).items():
            path = out / filename
            if not path.exists() or sha(path) != expected_sha:
                damaged.append(filename)
    return {'passed': bool(receipt['passed'] and receipt['status'] == 'passed'
                           and complete and not stale and not damaged),
            'recorded_status': receipt['status'], 'stale_inputs': stale,
            'changed_logs': damaged, 'checks': checks}


def unit_tests(root: Path) -> int:
    """The unit tests, as the hook runs them before the checks.

    Without the GIT_* variables git sets for a hook: a test that runs git in
    a throwaway repository would otherwise write to this repository's index
    through GIT_INDEX_FILE."""
    print('Checks: python3 -m unittest discover -s tests', flush=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    return subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests'],
                          cwd=root, env=env).returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--layer', help='the layer to check (default: the root layer)')
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--out', type=Path, help='new receipt directory')
    options.add_argument('--status', type=Path, help='inspect existing receipt without running checks')
    options.add_argument('--ratchet', nargs='?', const='', metavar='RECEIPT',
                         help="write the values of a receipt (default: the layer's "
                         "last run) into the layer's ratchet file")
    parser.add_argument('--staged', action='store_true',
                        help='run only what the staged paths can affect, and the '
                        'unit tests when code or tests are staged')
    args = parser.parse_args(argv)
    try:
        layout = tree()
        layer = layout.layer(args.layer).id
        if args.status:
            if args.staged:
                raise ValueError('--staged cannot be combined with --status')
            result = inspect(layout, args.status.resolve())
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.ratchet is not None:
            if args.staged:
                raise ValueError('--staged cannot be combined with --ratchet')
            directory = Path(args.ratchet).resolve() if args.ratchet else newest(layout, layer)
            receipt = json.loads((directory / 'receipt.json').read_text())
            changed = rewrite(layout.path(layer, 'ratchet'), receipt)
            print(f"ratchet: {len(changed)} values rewritten from "
                  f"{directory / 'receipt.json'}")
            for line in changed:
                print(f'  {line}')
            result = {'passed': True}
        else:
            directory = args.out or receipts(layout, layer) / datetime.now(
                timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
            commands: dict[str, list[str]] = commands_for(layer)
            selection: JsonObject | None = None
            if args.staged:
                reader: BlobReader = lambda side, path: git_blob(layout.root, side, path)
                commands, selection, tests = select(
                    layout, layer, staged_paths(layout.root), reader)
                if tests and unit_tests(layout.root) != 0:
                    print('checks: the unit tests failed', file=sys.stderr)
                    return 1
                if not commands:
                    print('Checks: nothing the checks read is staged; skipping the check set')
                    return 0
                if selection['skipped']:
                    print('Checks: staged content skips ' + ', '.join(selection['skipped']))
            lock_path = layout.tmp(layer) / 'checks.lock'
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            with lock_path.open('a') as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise ValueError('another checks runner is active')
                result = execute(layout, layer, directory.resolve(), commands, selection)
            print(f"Checks {result['status']}; receipt: {directory / 'receipt.json'}")
            if result.get('changed_inputs'):
                print('Inputs changed during checks: ' + ', '.join(result['changed_inputs']))
        return 0 if result['passed'] else 1
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'checks: {error}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('checks: interrupted; partial logs retained', file=sys.stderr)
        return 130


if __name__ == '__main__':
    sys.exit(main())
