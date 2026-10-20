"""Run the required checks sequentially and retain source-bound evidence.

Some of the counts a run records cannot be zero yet: the `variety` rows
that no longer excuse a hit, the `topics` heuristic warnings, the live
Spanish topics the pairing leaves unplaced and the `twins` same-speaker
drift groups. They are not gates, so nothing stopped them from rising. `ratchet.tsv` at the root
(check, metric, value, note) is the baseline for exactly the metrics it
lists: a run above its value fails, and a run below it fails too, with
`lower it`, so the file always states the truth and an improvement is a
visible diff. `checks.py --ratchet` writes the last run's values back into
the file, keeping the notes.
"""
import argparse
import copy
from dataclasses import dataclass
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from collections.abc import Callable
from typing import Any, TypeAlias

JsonObject: TypeAlias = dict[str, Any]
BlobReader: TypeAlias = Callable[[str, str], bytes | None]

# The shared modules sit one level up until the tools package removes this
# insert (plan/261020-0900, C3).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import keeps  # noqa: E402  (the one reader for the tree's TSV files, TOOLING 181)
from repo import ROOT  # noqa: E402
COMMANDS: dict[str, list[str]] = {
    # Alignment is shared by every table-backed checker. Keep it in the
    # receipt as an ordinary check, then call dependency-free leaf recipes;
    # the public `just lint`, `just links`, etc. still align themselves for
    # standalone use.
    'align': ['just', 'align'],
    'lint': ['just', '_lint', '--json'],
    # Every cell a filter or script names must still exist at runtime
    # (English masters from `align`, then the Spanish plugins).
    'cell-refs': ['python3', 'scripts/cell_refs.py',
                  '--en', 'tmp/en/Morrowind.json', 'tmp/en/Tribunal.json',
                  'tmp/en/Bloodmoon.json',
                  '--src', 'src/Espanol - Morrowind', 'src/Espanol - Tribunal',
                  'src/Espanol - Bloodmoon'],
    # Every Spanish cell filter and GetPCCell/ShowMap literal covers the
    # cells its English covers (value level, no record ids; TOOLING 241).
    'cell-parity': ['python3', 'scripts/cell_parity.py',
                    '--en', 'tmp/en/Morrowind.json', 'tmp/en/Tribunal.json',
                    'tmp/en/Bloodmoon.json',
                    '--src', 'src/Espanol - Morrowind', 'src/Espanol - Tribunal',
                    'src/Espanol - Bloodmoon'],
    'typecheck': ['just', '_typecheck'],
    'build': ['just', 'build'],
    'spell': ['nix', 'develop', '-c', 'just', 'spell'],
    'variety': ['just', 'variety'],
    # The declared hyperlink manifest (linkmap/README.md, TOOLING 301): every
    # link of every spoken line declared in linkmap/links.tsv, and every topic
    # the English makes learnable still learnable in Spanish. It is the link
    # gate: `topic-graph` is no longer run here (TOOLING 323), because every
    # missing or stray link it reports is also a linkmap problem
    # (linkmap/tests/test_linkmap.py#TopicGraphSubsumedTest). `just
    # topic-graph` stays as a diagnostic.
    'linkmap': ['python3', 'linkmap/linkmap.py', 'check'],
    'linkmap-learnable': ['python3', 'linkmap/linkmap.py', 'learnable'],
    'topics': ['just', '_topics'],
    'coverage': ['just', '_coverage'],
    'esm-reverts': ['just', '_esm-reverts', '--json'],
    # Every DELETED interior deletes each vanilla reference of its cell, by
    # RefNum (DECISIONS 203); a gate, no ratchet row.
    'cell-stubs': ['just', '_cell-stubs', '--json'],
    'dupes': ['just', '_dupes'],
    # One speaker saying one English line two ways (scripts/twin_drift.py);
    # ratcheted in ratchet.tsv at 0, deliberate groups in twins-keep.tsv.
    'twins': ['python3', 'scripts/twin_drift.py', 'tmp/aligned.tsv',
              'src/Espanol - Morrowind', 'src/Espanol - Tribunal',
              'src/Espanol - Bloodmoon'],
    # Every DECISIONS and TOOLING entry is cited in DIGEST.md, and every
    # cite names a real entry (scripts/digest_check.py).
    'digest': ['just', '_digest', '--json'],
}

STRUCTURAL_CHECKS: tuple[str, ...] = ('topics', 'dupes', 'esm-reverts', 'cell-stubs',
                                       'linkmap', 'linkmap-learnable', 'digest')
LINKMAP_CHECKS: tuple[str, ...] = ('linkmap', 'linkmap-learnable')
DIGEST_INPUTS: tuple[str, ...] = ('DECISIONS.md', 'TOOLING.md', 'DIGEST.md')
DIALOGUE_PATH = re.compile(r'^src/[^/]+/\d+_Dialogue/.*\.json$')
SCRIPT_PATH = re.compile(r'^src/[^/]+/\d+_Script\.json$')
SRC_TYPE_PATH = re.compile(r'^src/[^/]+/\d+_[^/]+\.json$')
CELL_PATH = re.compile(r'^src/[^/]+/\d+_Cell/.*\.json$')
HEADER_PATH = re.compile(r'^src/[^/]+/00_Header\.json$')
SOURCE_KEYS: tuple[str, ...] = ('version', 'id', 'parent', 'en', 'es')


def git_blob(root: Path, side: str, path: str) -> bytes | None:
    """Read one path from HEAD or the index; a missing blob returns None."""
    revision = f':{path}' if side == 'index' else f'HEAD:{path}'
    result = subprocess.run(['git', 'show', revision], cwd=root,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return result.stdout if result.returncode == 0 else None


def staged_paths(root: Path) -> list[str]:
    """The paths in the index relative to HEAD."""
    result = subprocess.run(['git', 'diff', '--cached', '--name-only', '-z'],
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


def source_shape(blob: bytes | None) -> tuple[Any, ...] | None:
    """The collection fields that choose the English and Spanish sources."""
    value = json_value(blob)
    if not isinstance(value, dict):
        return None
    return tuple(value.get(key) for key in SOURCE_KEYS)


def affects_structure(check: str, paths: list[str], read_blob: BlobReader) -> bool:
    """Whether staged paths can change the invariant guarded by `check`."""
    for path in paths:
        if path == 'justfile' or path.startswith(('scripts/', 'tests/')):
            return True
        if path == 'topics.tsv' or (check == 'topics' and path == RATCHET):
            return True
        if check == 'dupes' and path == 'dupes-keep.tsv':
            return True
        # Any dialogue text can gain or lose a link, and a script's AddTopic
        # teaches a topic, so the manifest checks run on every such change.
        if check in LINKMAP_CHECKS and (path.startswith('linkmap/')
                                        or DIALOGUE_PATH.match(path)
                                        or SCRIPT_PATH.match(path)):
            return True
        # Every non-text value is compared with the masters (TOOLING 212 as
        # amended): records, cells, the keep file, and dialogue whose shape
        # outside the text changed.
        if check == 'esm-reverts' and (path == 'esm-drift-keep.tsv' or CELL_PATH.match(path)
                                       or (SRC_TYPE_PATH.match(path) and not DIALOGUE_PATH.match(path))):
            return True
        if check == 'cell-stubs' and (CELL_PATH.match(path) or HEADER_PATH.match(path)):
            return True
        if check == 'digest' and path in DIGEST_INPUTS:
            return True
        if path.startswith('terms/') and path.endswith('/collection.json'):
            before = source_shape(read_blob('head', path))
            after = source_shape(read_blob('index', path))
            if before is None or after is None or before != after:
                return True
        if check in ('topics', 'dupes', 'esm-reverts') and DIALOGUE_PATH.match(path):
            shape = 'topics' if check == 'esm-reverts' else check
            before = dialogue_shape(read_blob('head', path), shape)
            after = dialogue_shape(read_blob('index', path), shape)
            if before is None or after is None or before != after:
                return True
    return False


def staged_commands(root: Path) -> tuple[dict[str, list[str]], JsonObject]:
    """Select checks from staged content, failing safe to structural checks."""
    paths = staged_paths(root)
    reader: BlobReader = lambda side, path: git_blob(root, side, path)
    skipped = [name for name in STRUCTURAL_CHECKS
               if not affects_structure(name, paths, reader)]
    commands = {name: command for name, command in COMMANDS.items()
                if name not in skipped}
    selection: JsonObject = {'mode': 'staged', 'paths': paths,
                             'checks': list(commands), 'skipped': skipped}
    return commands, selection


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def basis(root: Path) -> dict[str, str]:
    paths: set[Path] = set()
    for directory, pattern in [('src', '*.json'), ('terms', '*.json'),
                               ('scripts', '*.py'), ('scripts', '*.sh')]:
        paths.update((root / directory).rglob(pattern))
    for pattern in ('*.txt', '*.tsv', 'flake.*', 'justfile', *DIGEST_INPUTS):
        paths.update(root.glob(pattern))
    # The hyperlink manifest and its code: linkmap is the link gate
    # (TOOLING 323), so a links.tsv edit must make a saved receipt stale.
    for pattern in ('*.tsv', '*.py'):
        paths.update((root / 'linkmap').glob(pattern))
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
        # `stale` is recorded, not required: variety-keep.txt is also the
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
    if name == 'cell-parity':
        found = re.search(r'^cell-parity: (\d+) problems, (\d+) stale \(\d+ kept\)$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('cell-parity summary line not found')
        problems, stale = int(found.group(1)), int(found.group(2))
        return {'problems': problems, 'stale': stale}, problems == 0 and stale == 0
    if name == 'topics':
        found = re.search(r'^topics: (\d+) problems \(rows \d+\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('topics summary line not found')
        problems = int(found.group(1))
        # Heuristic warnings are diagnostic, not problems (TOOLING 175);
        # recorded so ratchet.tsv can hold them down.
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
        # The group count is held by ratchet.tsv (at 0 since the sweep,
        # DECISIONS 258); a stale row of twins-keep.tsv fails here, as in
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
        return ({'groups': int(found.group(1)), 'stale': stale,
                 'speakerless': int(loose.group(1)), 'voice': int(loose.group(2))},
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
    if name in ('align', 'build'):
        return {}, True  # just uses bash -euo pipefail; every recipe command must succeed.
    patterns = {
        'typecheck': ('kind_mismatches', r'^typecheck: (\d+) kind mismatches$'),
        'spell': ('unknown_words', r'^spell: (\d+) unknown words, \d+ occurrences, \d+ accent-only -> .+$'),
    }
    key, pattern = patterns[name]
    count = one_count(pattern, stdout + '\n' + stderr)
    return {key: count}, count == 0


RATCHET = 'ratchet.tsv'
RATCHET_COLUMNS: tuple[str, ...] = ('check', 'metric', 'value', 'note')


@dataclass(frozen=True)
class Baseline:
    """One ratchet row: the metric it names and the value it allows."""
    check: str
    metric: str
    value: int
    row: keeps.Row


def read_ratchet(root: Path) -> list[Baseline]:
    """The ratchet rows, in file order. A missing file ratchets nothing."""
    read = keeps.read(str(root / RATCHET), RATCHET_COLUMNS)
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


def ratchet(root: Path, receipt: JsonObject,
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
    for baseline in read_ratchet(root):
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


def rewrite(root: Path, receipt: JsonObject) -> list[str]:
    """Write the run's values into ratchet.tsv, keeping comments and notes."""
    if receipt.get('selection', {}).get('mode') == 'staged':
        raise ValueError('cannot ratchet from a staged subset; run the full check set')
    path = root / RATCHET
    read_ratchet(root)  # the format is validated before the file is touched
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


def newest(root: Path) -> Path:
    """The receipt directory of the last run under tmp/checks."""
    directories = [p for p in (root / 'tmp/checks').glob('*')
                   if (p / 'receipt.json').is_file()]
    if not directories:
        raise ValueError('no receipt under tmp/checks; run the checks first')
    return max(directories, key=lambda p: (p / 'receipt.json').stat().st_mtime)


def execute(root: Path, out: Path, commands: dict[str, list[str]] | None = None,
            selection: JsonObject | None = None) -> JsonObject:
    """New directory only. Failures retain logs; an interrupted receipt never passes."""
    active = commands if commands is not None else COMMANDS
    selected = selection or {'mode': 'full', 'checks': list(active), 'skipped': []}
    out.mkdir(parents=True, exist_ok=False)
    receipt: JsonObject = {'version': 1, 'root': str(root), 'status': 'running',
               'started': datetime.now(timezone.utc).isoformat(),
               'basis': basis(root), 'selection': selected,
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
            receipt['ratchet'] = ratchet(root, receipt, only=only)
        except (OSError, ValueError) as error:
            receipt['ratchet'] = {'rows': [], 'problems': [f'ratchet: {error}'],
                                  'passed': False}
        for problem in receipt['ratchet']['problems']:
            print(problem, flush=True)
        after = basis(root)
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


def inspect(root: Path, out: Path) -> JsonObject:
    receipt = json.loads((out / 'receipt.json').read_text())
    if receipt['version'] != 1 or receipt['root'] != str(root):
        raise ValueError('unsupported receipt version or different checkout')
    checks = receipt['checks']
    selection = receipt.get('selection', {'mode': 'full', 'checks': list(COMMANDS),
                                           'skipped': []})
    expected = selection.get('checks', [])
    valid_selection = (selection.get('mode') in ('full', 'staged')
                       and expected == [name for name in COMMANDS if name in expected]
                       and set(expected) | set(selection.get('skipped', [])) == set(COMMANDS)
                       and not set(expected) & set(selection.get('skipped', [])))
    complete = (valid_selection and [r['name'] for r in checks] == expected
                and all(r['command'] == COMMANDS[r['name']] and r['passed']
                        and r['exit_code'] == 0 and r['status'] == 'passed' for r in checks))
    current = basis(root)
    stale = sorted(p for p in receipt['basis'].keys() | current.keys()
                   if receipt['basis'].get(p) != current.get(p))
    damaged: list[str] = []
    for row in checks:
        for filename, expected in row.get('logs', {}).items():
            path = out / filename
            if not path.exists() or sha(path) != expected:
                damaged.append(filename)
    return {'passed': bool(receipt['passed'] and receipt['status'] == 'passed'
                           and complete and not stale and not damaged),
            'recorded_status': receipt['status'], 'stale_inputs': stale,
            'changed_logs': damaged, 'checks': checks}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--out', type=Path, help='new receipt directory')
    options.add_argument('--status', type=Path, help='inspect existing receipt without running checks')
    options.add_argument('--ratchet', nargs='?', const='', metavar='RECEIPT',
                         help='write the values of a receipt (default: the last '
                         'run under tmp/checks) into ratchet.tsv')
    parser.add_argument('--staged', action='store_true',
                        help='skip structural checks unaffected by staged content')
    args = parser.parse_args()
    try:
        if args.status:
            if args.staged:
                raise ValueError('--staged cannot be combined with --status')
            result = inspect(ROOT, args.status.resolve())
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.ratchet is not None:
            if args.staged:
                raise ValueError('--staged cannot be combined with --ratchet')
            directory = Path(args.ratchet).resolve() if args.ratchet else newest(ROOT)
            receipt = json.loads((directory / 'receipt.json').read_text())
            changed = rewrite(ROOT, receipt)
            print(f"ratchet: {len(changed)} values rewritten from "
                  f"{directory / 'receipt.json'}")
            for line in changed:
                print(f'  {line}')
            result = {'passed': True}
        else:
            directory = args.out or ROOT / 'tmp/checks' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
            commands, selection = (staged_commands(ROOT) if args.staged
                                   else (COMMANDS, None))
            if selection and selection['skipped']:
                print('Checks: staged content skips ' + ', '.join(selection['skipped']))
            lock_path = ROOT / 'tmp/pass6-checks.lock'
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            with lock_path.open('a') as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise ValueError('another checks runner is active')
                result = execute(ROOT, directory.resolve(), commands, selection)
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
