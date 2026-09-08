"""Print a completion summary and STATUS draft from matching application/check evidence."""
import argparse
import fcntl
import json
from pathlib import Path
import sys
from typing import Any, TypeAlias

import apply_reviewed as application
import checks
import run_state as rs

JsonObject: TypeAlias = dict[str, Any]
ROOT = Path(__file__).resolve().parents[2]


def summarize(root: Path, applied: Path, validated: Path, scope: str) -> JsonObject:
    """Read only. Require one unchanged evidence snapshot throughout inspection."""
    paths = [applied / 'plan.json', applied / 'receipt.json', validated / 'receipt.json']
    bindings = {str(p): checks.sha(p) for p in paths}
    before = checks.basis(root)
    app = application.inspect(root, applied)
    rs.require(app['status'] == 'applied', 'application is not complete: ' + str(app))
    validation = checks.inspect(root, validated)
    rs.require(validation['passed'], 'checks are not current and passing: ' + str(validation))
    plan = rs.read(applied / 'plan.json')
    receipt = rs.read(validated / 'receipt.json')
    expected = dict(plan['basis'])
    expected.update({row['path']: row['after'] for row in plan['files']})
    rs.require(receipt['basis'] == expected, 'checks do not cover the applied source and rules')
    review = plan['review']
    rs.require(review['review_complete'] and review['identity'] == plan['run']
               and review['run_id'] == plan['run_id'] and not review['unresolved_decisions'],
               'application lacks matching completed review evidence')
    # Recompute thresholds from both required logs; receipt flags alone are insufficient.
    for row in receipt['checks']:
        name = row['name']
        logs = [validated / f'{name}.{stream}.log' for stream in ('stdout', 'stderr')]
        rs.require(set(row['logs']) == {p.name for p in logs}, f'incomplete logs: {name}')
        for path in logs:
            bindings[str(path)] = row['logs'][path.name]
        metrics, passed = checks.metrics(name, logs[0].read_text(), logs[1].read_text())
        rs.require(passed and metrics == row.get('metrics'), f'check metrics disagree with logs: {name}')
    bindings.update(plan['evidence'])
    for row in plan['files']:
        for side in ('before', 'after'):
            bindings[str(applied / row[side + '_snapshot'])] = row[side]
    rs.require(before == checks.basis(root) == expected and
               all(Path(p).is_file() and checks.sha(Path(p)) == h for p, h in bindings.items()),
               'source or evidence changed during completion inspection')
    targets = plan['targets']
    counts = review['counts']
    # Scope is editorial input; chunk count is not a frozen-plan unit count.
    def cell(value: str) -> str:
        return ' '.join(value.split()).replace('|', '&#124;')
    status_row = (f"| {cell(plan['run_id'])} | {cell(scope)}; checks pass |  | "
                  f"{counts['accepted']} | {counts['corrected']} | {counts['disputed']} | pending commit |")
    return {'version': 1, 'status': 'complete', 'run_id': plan['run_id'], 'identity': plan['run'],
            'scope': scope, 'targets': len(targets), 'chunks': len(review['chunks']),
            'changed_fields': sum(t['before'] != t['after'] for t in targets),
            'changed_files': len(plan['files']), 'counts': counts,
            'unresolved_decisions': review['unresolved_decisions'], 'warnings': plan['warnings'],
            'checks': {r['name']: r['metrics'] for r in receipt['checks']},
            'evidence': bindings, 'status_row_draft': status_row,
            'note': 'Snapshot only; rerun before bookkeeping if sources, rules, evidence or environment change. '
                    'Scope is supplied by the caller; unit coverage and commit are not inferred. '
                    'No STATUS, queue, review state or source files were changed.'}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--application', required=True, type=Path)
    parser.add_argument('--checks', required=True, type=Path)
    parser.add_argument('--scope', required=True, help='human-readable scope for the STATUS draft')
    parser.add_argument('--json', action='store_true', help='include all evidence hashes')
    args = parser.parse_args()
    try:
        rs.require(bool(args.scope.strip()), 'scope must not be empty')
        lock_path = ROOT / 'tmp/pass6-checks.lock'
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with lock_path.open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = summarize(ROOT, args.application.resolve(), args.checks.resolve(), args.scope)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"{result['run_id']}: complete; {result['targets']} reviewed targets, "
                  f"{result['changed_fields']} changed fields in {result['changed_files']} files. All checks pass.")
            print('STATUS row draft (units left blank; fill from the frozen plan):')
            print(result['status_row_draft'])
            for warning in result['warnings']:
                print('Application warning: ' + json.dumps(warning, ensure_ascii=False))
            print(result['note'])
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'complete-run: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
