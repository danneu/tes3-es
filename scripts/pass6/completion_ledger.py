"""Save immutable historical completions and inspect unique frozen-unit credit."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any, Iterator

import checks
import complete_run
import run_state as rs

ROOT = Path(__file__).resolve().parents[2]
JsonObject = dict[str, Any]


def directory(root: Path) -> Path:
    path = root / 'progress/pass6/completions'
    rs.require(path.resolve().is_relative_to(root.resolve()), 'ledger escapes checkout')
    return path


@contextmanager
def locked(root: Path) -> Iterator[None]:
    path = root / 'tmp/pass6-checks.lock'
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def relative(root: Path, path: Path) -> str:
    rs.require(path.resolve().is_relative_to(root.resolve()), 'evidence escapes checkout')
    return str(path.resolve().relative_to(root.resolve()))


def read_records(root: Path) -> list[JsonObject]:
    """Read stored facts only; never consult old source or temporary evidence."""
    folder = directory(root)
    paths = sorted(folder.glob('*.json'))
    snapshots: dict[Path, bytes] = {}
    records: list[JsonObject] = []
    for path in paths:
        rs.require(not path.is_symlink(), 'ledger records cannot be symlinks')
        snapshots[path] = path.read_bytes()
        record = json.loads(snapshots[path])
        rs.require(isinstance(record, dict) and record.get('version') == 1,
                   'unsupported completion record')
        payload = record['completion']
        rs.require(record['sha256'] == rs.digest(rs.encoded(payload)), 'corrupt completion record')
        identity = payload['summary']['identity']
        rs.require(isinstance(identity, str) and re.fullmatch(r'[0-9a-f]{64}', identity)
                   and path.name == identity + '.json', 'completion identity differs from filename')
        summary = payload['summary']
        rows = payload['plan']['units']
        rs.require(summary['status'] == 'complete' and summary['coverage']['available']
                   and summary['unresolved_decisions'] == 0, 'record lacks completed coverage')
        names = [row['unit'] for row in rows]
        rs.require(names and len(names) == len(set(names))
                   and names == summary['coverage']['unit_ids']
                   and len(names) == summary['coverage']['unit_count'], 'record unit coverage differs')
        rs.require(re.fullmatch(r'[0-9a-f]{64}', payload['plan']['sha256']), 'invalid frozen plan hash')
        records.append(record)
    rs.require(paths == sorted(folder.glob('*.json')) and
               all(path.read_bytes() == data for path, data in snapshots.items()),
               'ledger changed during inspection')
    return records


def inspect(root: Path) -> JsonObject:
    with locked(root):
        records = read_records(root)
        plans: dict[str, set[str]] = {}
        for record in records:
            payload = record['completion']
            plans.setdefault(payload['plan']['sha256'], set()).update(
                payload['summary']['coverage']['unit_ids'])
        return dict(version=1, status='historical', records=len(records),
                    runs=[dict(identity=r['completion']['summary']['identity'],
                               run_id=r['completion']['summary']['run_id'],
                               recorded_at=r['completion']['recorded_at']) for r in records],
                    plans=[dict(sha256=key, unit_ids=sorted(units), unit_count=len(units))
                           for key, units in sorted(plans.items())],
                    note='Saved completion facts, not validation of current source. '
                         'No historical backfill or queue/commit bookkeeping is inferred.')


def publish(path: Path, record: JsonObject) -> None:
    """Publish a complete file without replacing any existing record."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='.completion-', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def record(root: Path, applied: Path, validated: Path, scope: str) -> JsonObject:
    root, applied, validated = root.resolve(), applied.resolve(), validated.resolve()
    rs.require(bool(scope.strip()), 'scope must not be empty')
    with locked(root):
        existing = read_records(root)
        request: JsonObject = dict(application=relative(root, applied),
                                   checks=relative(root, validated), scope=scope)
        receipt_paths = [applied / 'plan.json', applied / 'receipt.json', validated / 'receipt.json']
        request['receipts'] = {relative(root, path): checks.sha(path) for path in receipt_paths}
        for saved in existing:
            previous = saved['completion']['request']
            if previous['application'] == request['application']:
                rs.require(previous == request, 'conflicting retry for recorded application')
                return dict(status='previously_recorded', record=saved,
                            note='Existing historical completion; current source was not validated.')
        summary = complete_run.summarize(root, applied, validated, scope)
        rs.require(summary['coverage']['available'], 'durable completion requires bound unit coverage')
        app = rs.read(applied / 'plan.json')
        covered = rs.read(Path(app['coverage']['path']))
        basis = rs.read(validated / 'receipt.json')['basis']
        payload: JsonObject = dict(recorded_at=datetime.now(timezone.utc).isoformat(),
            request=request, summary=summary, source_basis=basis,
            plan=dict(path=relative(root, Path(covered['plan']['path'])),
                      sha256=covered['plan']['sha256'], units=[unit['row'] for unit in covered['units']]))
        saved = dict(version=1, completion=payload, sha256=rs.digest(rs.encoded(payload)))
        # Inspection and publication share the runner lock. Detect external edits
        # observed since validation before publishing a durable fact.
        rs.require(checks.basis(root) == basis and
                   all(Path(p).is_file() and checks.sha(Path(p)) == h
                       for p, h in summary['evidence'].items()) and
                   all(checks.sha(root / p) == h for p, h in request['receipts'].items()),
                   'source or evidence changed before recording completion')
        rs.require(read_records(root) == existing, 'ledger changed before publication')
        path = directory(root) / (summary['identity'] + '.json')
        publish(path, saved)
        return dict(status='recorded', path=str(path), record=saved,
                    note='Historical completion saved. Commit it with the reviewed work.')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('status', help='inspect saved history without revalidating source')
    add = commands.add_parser('record', help='validate and save a new completion')
    add.add_argument('--application', required=True, type=Path)
    add.add_argument('--checks', required=True, type=Path)
    add.add_argument('--scope', required=True)
    args = parser.parse_args(argv)
    try:
        result = inspect(ROOT) if args.command == 'status' else record(
            ROOT, args.application, args.checks, args.scope)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'completion-ledger: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
