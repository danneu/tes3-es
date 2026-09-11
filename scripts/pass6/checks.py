"""Run the required checks sequentially and retain source-bound evidence."""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, TypeAlias

JsonObject: TypeAlias = dict[str, Any]

ROOT = Path(__file__).resolve().parents[2]
COMMANDS: dict[str, list[str]] = {
    'lint': ['just', 'lint', '--json'],
    'typecheck': ['just', 'typecheck'],
    'build': ['just', 'build'],
    'spell': ['nix', 'develop', '-c', 'just', 'spell'],
    'variety': ['just', 'variety'],
    'links': ['just', 'links'],
    'topic-graph': ['just', 'topic-graph'],
    'topics': ['just', 'topics'],
    'coverage': ['just', 'coverage'],
    'dupes': ['just', 'dupes'],
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def basis(root: Path) -> dict[str, str]:
    paths: set[Path] = set()
    for directory, pattern in [('src', '*.json'), ('terms', '*.json'),
                               ('scripts', '*.py'), ('scripts', '*.sh')]:
        paths.update((root / directory).rglob(pattern))
    for pattern in ('*.txt', '*.tsv', 'flake.*', 'justfile'):
        paths.update(root.glob(pattern))
    converter = root / 'tools/bin/tes3conv'
    if converter.exists():
        paths.add(converter)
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
                          r'\d+ allowed by term exceptions, (\d+) stale, '
                          r'\d+ non-enforcement$', stdout + '\n' + stderr)
        return ({'name_issues': names, 'prose_issues': prose, 'stale': stale},
                names == 0 and stale == 0)
    if name == 'topic-graph':
        found = re.search(r'^topic-graph: (\d+) missing, (\d+) stray, (\d+) stale '
                          r'\(\d+ kept\) -> .+$', stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('topic-graph summary line not found')
        missing, stray, stale = (int(found.group(n)) for n in (1, 2, 3))
        return ({'missing': missing, 'stray': stray, 'stale': stale},
                missing == 0 and stray == 0 and stale == 0)
    if name == 'links':
        found = re.search(r'^links: (\d+) lines lose a topic to an inverted mark, '
                          r'(\d+) stale \(\d+ kept\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('links summary line not found')
        lines, stale = int(found.group(1)), int(found.group(2))
        return {'lines': lines, 'stale': stale}, lines == 0 and stale == 0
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
    if name == 'topics':
        found = re.search(r'^topics: (\d+) problems \(rows \d+\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('topics summary line not found')
        problems = int(found.group(1))
        return {'problems': problems}, problems == 0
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
    if name == 'build':
        return {}, True  # just uses bash -euo pipefail; every build command must succeed.
    patterns = {
        'typecheck': ('kind_mismatches', r'^typecheck: (\d+) kind mismatches$'),
        'spell': ('unknown_words', r'^spell: (\d+) unknown words, \d+ occurrences, \d+ accent-only -> .+$'),
    }
    key, pattern = patterns[name]
    count = one_count(pattern, stdout + '\n' + stderr)
    return {key: count}, count == 0


def execute(root: Path, out: Path) -> JsonObject:
    """New directory only. Failures retain logs; an interrupted receipt never passes."""
    out.mkdir(parents=True, exist_ok=False)
    receipt: JsonObject = {'version': 1, 'root': str(root), 'status': 'running',
               'started': datetime.now(timezone.utc).isoformat(),
               'basis': basis(root), 'checks': [], 'passed': False}
    save(out / 'receipt.json', receipt)
    try:
        for name, command in COMMANDS.items():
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
        after = basis(root)
        receipt['changed_inputs'] = sorted(p for p in receipt['basis'].keys() | after.keys()
                                          if receipt['basis'].get(p) != after.get(p))
        receipt['passed'] = all(r['passed'] for r in receipt['checks']) and not receipt['changed_inputs']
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
    complete = ([r['name'] for r in checks] == list(COMMANDS)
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
    args = parser.parse_args()
    try:
        if args.status:
            result = inspect(ROOT, args.status.resolve())
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            directory = args.out or ROOT / 'tmp/checks' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
            lock_path = ROOT / 'tmp/pass6-checks.lock'
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            with lock_path.open('a') as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise ValueError('another checks runner is active')
                result = execute(ROOT, directory.resolve())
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
