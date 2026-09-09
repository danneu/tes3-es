"""Project frozen-plan progress from editorial history and durable completions."""
import argparse
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import completion_ledger as ledger
import run_state as rs

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atomic import atomic_text

ROOT = Path(__file__).resolve().parents[2]
JsonObject = dict[str, Any]
START = '<!-- pass6-progress:start -->'
END = '<!-- pass6-progress:end -->'


def git(root: Path, *args: str) -> bytes:
    result = subprocess.run(['git', '-C', str(root), *args], capture_output=True)
    rs.require(result.returncode == 0, 'Git inspection failed: ' + result.stderr.decode(errors='replace'))
    return result.stdout


def blob(root: Path, commit: str, path: str) -> bytes | None:
    if not git(root, 'ls-tree', '--name-only', '-z', commit, '--', path):
        return None
    return git(root, 'show', f'{commit}:{path}')


def commit_for(root: Path, head: str, path: str, data: bytes) -> str | None:
    if blob(root, head, path) != data:
        return None
    history = git(root, 'log', '--reverse', '--format=%H', head, '--', path)
    for commit in history.decode().splitlines():
        if blob(root, commit, path) == data:
            return commit
    raise ValueError('record exists at HEAD but its introducing commit was not found')


def names(value: Any, valid: set[str], label: str) -> set[str]:
    rs.require(isinstance(value, list) and all(isinstance(x, str) for x in value), f'invalid {label}')
    rs.require(len(value) == len(set(value)) and set(value) <= valid, f'duplicate or foreign {label}')
    return set(value)


def inspect(root: Path) -> JsonObject:
    """Caller holds the shared lock through inspection and optional publication."""
    snapshots: dict[Path, bytes] = {}
    def read(path: Path) -> bytes:
        rs.require(path.resolve().is_relative_to(root.resolve()), 'progress input escapes checkout')
        snapshots[path] = path.read_bytes()
        return snapshots[path]
    baseline_path = root / 'progress/pass6/baseline.json'
    baseline = json.loads(read(baseline_path))
    rs.require(isinstance(baseline, dict) and baseline.get('version') == 1 and baseline.get('kind') == 'editorial_baseline'
               and isinstance(baseline.get('reason'), str) and baseline['reason'].strip(),
               'invalid editorial baseline')
    plan_path = root / baseline['plan']['path']
    raw_plan = read(plan_path)
    rs.require(rs.digest(raw_plan) == baseline['plan']['sha256'], 'frozen plan differs from baseline')
    rows: list[dict[str, str]] = list(csv.DictReader(io.StringIO(raw_plan.decode()), delimiter='\t'))
    by_name: dict[str, dict[str, str]] = {row['unit']: row for row in rows}
    rs.require(rows and len(by_name) == len(rows), 'empty or duplicate frozen plan')
    completed = names(baseline['completed_units'], set(by_name), 'baseline units')
    optional = names(baseline['optional_units'], set(by_name), 'optional units')
    head_bytes = git(root, 'rev-parse', 'HEAD')
    head = head_bytes.decode().strip()
    evidence = baseline['evidence']
    git(root, 'merge-base', '--is-ancestor', evidence['commit'], head)
    historical = git(root, 'show', f"{evidence['commit']}:{evidence['path']}")
    rs.require(historical is not None and rs.digest(historical) == evidence['sha256'],
               'baseline historical evidence differs')
    records = ledger.read_records(root)
    run_rows: list[JsonObject] = []
    for record in records:
        payload = record['completion']
        rs.require(payload['plan']['sha256'] == baseline['plan']['sha256'], 'ledger uses another frozen plan')
        rs.require(all(by_name.get(row['unit']) == row for row in payload['plan']['units']),
                   'ledger selected rows differ from frozen plan')
        summary = payload['summary']
        completed.update(names(summary['coverage']['unit_ids'], set(by_name), 'ledger units'))
        path = ledger.directory(root) / (summary['identity'] + '.json')
        raw = read(path)
        rs.require(json.loads(raw) == record, 'ledger changed during progress inspection')
        run_rows.append(dict(identity=summary['identity'], run_id=summary['run_id'],
                             scope=summary['scope'], units=summary['coverage']['unit_count'],
                             counts=summary['counts'], recorded_at=payload['recorded_at'],
                             commit=commit_for(root, head, ledger.relative(root, path), raw)))
    ordered = list(by_name)
    remaining = [name for name in ordered if name not in completed and name not in optional]
    optional_remaining = [name for name in ordered if name not in completed and name in optional]
    result: JsonObject = dict(version=1, plan_sha256=baseline['plan']['sha256'],
        baseline_units=len(baseline['completed_units']), completed_required=len(completed - optional),
        required_total=len(set(by_name) - optional), remaining=remaining, optional_remaining=optional_remaining,
        next_unit=remaining[0] if remaining else None,
        head=head, input_hashes={ledger.relative(root, path): rs.digest(data) for path, data in snapshots.items()},
        runs=sorted(run_rows, key=lambda row: (row['recorded_at'], row['identity'])))
    rs.require(ledger.read_records(root) == records and git(root, 'rev-parse', 'HEAD') == head_bytes
               and all(path.read_bytes() == data for path, data in snapshots.items()),
               'inputs changed during progress inspection')
    return result


def cell(value: Any) -> str:
    return ' '.join(str(value).split()).replace('|', '&#124;')


def render(result: JsonObject) -> str:
    lines = [START, 'Generated by `just progress-report --write`; editorial history and ledger credit.', '',
             f"Required units: {result['completed_required']}/{result['required_total']} complete; "
             f"{len(result['remaining'])} remaining. Optional units remaining: {len(result['optional_remaining'])}.",
             f"Next required unit: {cell(result['next_unit']) if result['next_unit'] else 'none'}.", '',
             '| Family | Remaining | Next unit | Priority |', '|---|---:|---|---|']
    for key, label in [('remaining', 'required'), ('optional_remaining', 'optional')]:
        groups: dict[str, list[str]] = {}
        for name in result[key]:
            family = 'books' if name.startswith('book-') else name.rsplit('-', 1)[0]
            groups.setdefault(family, []).append(name)
        for family, units in groups.items():
            lines.append(f'| {cell(family)} | {len(units)} | {cell(units[0])} | {label} |')
    lines += ['', 'Ledger run log (older runs remain in the manual log above):', '',
              '| run | scope | units | accepted | corrected | disputed | commit |',
              '|---|---|---:|---:|---:|---:|---|']
    for row in result['runs']:
        counts = row['counts']
        commit = row['commit'][:12] if row['commit'] else 'pending commit'
        lines.append(f"| {cell(row['run_id'])} | {cell(row['scope'])} | {row['units']} | "
                     f"{counts['accepted']} | {counts['corrected']} | {counts['disputed']} | {commit} |")
    if not result['runs']:
        lines += ['', 'No ledger records yet; completed baseline units retain their editorial provenance.']
    return '\n'.join([*lines, END])


def run(root: Path, write: bool = False) -> JsonObject:
    with ledger.locked(root):
        status = root / 'STATUS.md'
        before = status.read_bytes() if write else None
        result = inspect(root)
        if write:
            assert before is not None
            original = before.decode('utf-8')
            rs.require(original.count(START) == original.count(END) == 1, 'STATUS needs one managed progress section')
            start, end = original.index(START), original.index(END)
            rs.require(start < end, 'reversed STATUS markers')
            updated = original[:start] + render(result) + original[end + len(END):]
            # Repeat the projection before publication to reject observed external
            # edits to ledger, plan, baseline or Git history during rendering.
            rs.require(inspect(root) == result and status.read_bytes() == before,
                       'progress or STATUS changed before publication')
            if updated.encode('utf-8') != before:
                with atomic_text(status) as stream:
                    stream.write(updated)
        return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='replace the marked STATUS progress section')
    parser.add_argument('--json', action='store_true', help='print every remaining unit and exact commit hashes')
    args = parser.parse_args(argv)
    try:
        result = run(ROOT, args.write)
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'progress-report: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
