"""Preflight and serially apply a fresh reviewed prose run, with resumable receipts."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from typing import Any, TypeAlias

import checks
import run_state as rs
import run_coverage

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import batch
import protect
import variety

JsonObject: TypeAlias = dict[str, Any]
Target: TypeAlias = tuple[str, str, str, str, str]
RecordKey: TypeAlias = tuple[str, str, str]


def publish(path: Path, data: bytes, mode: int | None = None) -> None:
    """Replace one complete file atomically; never truncate a live source file."""
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        if mode is not None:
            os.chmod(temporary, mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def prepare(root: Path, state_path: Path, out: Path) -> JsonObject:
    state_hash = checks.sha(state_path)
    state = rs.load(state_path)
    rs.require(state['root'] == str(root), 'run belongs to another checkout')
    report = rs.report(state)
    rs.require(report['review_complete'], 'run is not a fresh review-complete candidate')
    before_basis = checks.basis(root)
    source_paths = sorted(str((root / p).resolve()) for p in before_basis
                          if p.startswith('src/') and p.endswith('.json'))
    rs.require(source_paths and source_paths == state['source_paths'],
               'application requires a complete prepared source inventory')
    evidence = {str(state_path): state_hash}
    if 'coverage' in state:
        covered = run_coverage.inspect(root, state['coverage'],
                    [rs.target(row) for chunk in state['chunks'].values() for row in chunk['data']],
                    state['basis'])
        evidence.update(covered['evidence'])
    evidence[state['brief']['path']] = state['brief']['sha256']
    events = {e['id']: e for e in state['events']}
    selected: list[tuple[Target, JsonObject, JsonObject | None]] = []
    for chunk_report in report['chunks']:
        chunk = state['chunks'][chunk_report['chunk']]
        evidence[chunk['path']] = chunk['sha256']
        keys = [rs.target(row) for row in chunk['data']]
        event = events[chunk_report['current_event']]
        chain: list[JsonObject] = []
        while event:
            rs.require(not event.get('reconciliations'),
                       'topic renames require an explicit separate operation')
            chain.append(event)
            evidence[event['output']['path']] = event['output']['sha256']
            event = events.get(event['parent'])
        final = chain[0]
        texts = rs.output_text(final['output'], keys)
        decisions: dict[Target, JsonObject] = {}
        for event in reversed(chain):
            for decision in event['decisions']:
                decisions[rs.resolve(decision, keys)] = decision
        outputs = {rs.resolve(row, keys): row for row in final['output']['data']}
        for item in chunk['data']:
            key = rs.target(item)
            rs.require(item['type'] in ('DialogueInfo', 'Book') and item['field'] == 'text',
                       'only DialogueInfo.text and Book.text are supported; use separate tools for other fields')
            rs.require(all(item.get('meta', {}).get(k, 'core') == 'core' for k in ('scope', 'layer')),
                       'only core targets are supported')
            result = dict(item, es_new=texts[key], note=outputs[key].get('note', ''))
            decision = decisions.get(key)
            if decision and decision.get('links'):
                rs.require(decision['es_new'] == texts[key], 'link decision is for another text version')
            selected.append((key, result, decision))

    skip = variety.read_skip([str(root / p) for p in ('spell-nofix.txt', 'variety-keep.txt')])
    lexicon = variety.read_lexicon(str(root / 'variety-lexicon.tsv'))
    vocabulary = protect.Vocabulary()
    documents: dict[str, list[JsonObject]] = {}
    index: dict[RecordKey, list[tuple[str, JsonObject]]] = {}
    for name in source_paths:
        path = Path(name)
        rs.require(path.is_relative_to(root / 'src'), 'source escapes checkout')
        documents[name] = json.loads(path.read_bytes())
        topic: str | None = None
        for record in documents[name]:
            vocabulary.add(record)
            if record.get('type') == 'Dialogue':
                topic = record.get('id')
            index.setdefault(batch.full_key(record, topic), []).append((name, record))
    changed_files: set[str] = set()
    targets: list[JsonObject] = []
    warnings: list[JsonObject] = []
    for key, item, decision in selected:
        _, kind, identifier, field, topic = key
        rs.require(f'{kind}:{identifier}'.lower() not in skip, f'protected record: {identifier}')
        copies = index.get((kind, identifier, topic if kind == 'DialogueInfo' else ''), [])
        # batch.full_key uses an empty topic for records outside dialogue.
        rs.require(copies, f'missing target: {key}')
        rs.require(len({name for name, _ in copies}) == len(copies), f'duplicate target in one file: {key}')
        values = [batch.get_field(record, field) for _, record in copies]
        rs.require(all(value == item['es'] for value in values), f'stale or conflicting source copies: {key}')
        failures, warns, noop = batch.check_item(item, values[0], vocabulary, lexicon)
        lost = vocabulary.topics_in(values[0]) - vocabulary.topics_in(item['es_new'])
        approved = {link.lower() for link in (decision or {}).get('links', [])}
        rs.require(not approved or approved == lost, f'link override does not match actual drops: {key}')
        if lost and approved == lost:
            failures.remove('topic links dropped: ' + ', '.join(sorted(lost)))
        rs.require(not failures, f'{key}: ' + '; '.join(failures))
        missing = [p for p in item.get('protect', [])
                   if p.lower() not in item['es_new'].lower() and p.lower() not in approved]
        rs.require(not missing, f'protected phrases dropped: {key}: {missing}')
        if kind == 'Book':
            tokens = r'<[^>]+>|\r\n|\\r\\n'
            rs.require(re.findall(tokens, values[0]) == re.findall(tokens, item['es_new']),
                       f'book markup changed: {key}')
        warnings.extend({'target': list(key), 'warning': w} for w in warns)
        targets.append({'target': list(key), 'before': values[0], 'after': item['es_new'],
                        'copies': [name for name, _ in copies], 'decision': decision})
        if not noop:
            for name, record in copies:
                rs.require(batch.set_field(record, field, item['es_new']), f'cannot set field: {key}')
                changed_files.add(name)

    rs.require(checks.basis(root) == before_basis and
               all(not rs.changed({'path': p, 'sha256': h}) for p, h in evidence.items()),
               'inputs changed during preflight')
    out.mkdir(parents=True, exist_ok=False)
    files: list[JsonObject] = []
    for n, name in enumerate(sorted(changed_files)):
        path = Path(name)
        before = path.read_bytes()
        after = (json.dumps(documents[name], ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        rs.require(rs.digest(before) == before_basis[str(path.relative_to(root))], 'source changed during snapshot')
        old, new = f'{n:04d}.before.json', f'{n:04d}.after.json'
        (out / old).write_bytes(before)
        (out / new).write_bytes(after)
        files.append({'path': str(path.relative_to(root)), 'before': rs.digest(before),
                      'after': rs.digest(after), 'before_snapshot': old, 'after_snapshot': new,
                      'mode': stat.S_IMODE(path.stat().st_mode)})
    plan = {'version': 1, 'root': str(root), 'run': state['identity'], 'run_id': state['run_id'],
            'basis': before_basis, 'evidence': evidence, 'review': report,
            'targets': targets, 'files': files, 'warnings': warnings}
    if 'coverage' in state:
        plan['coverage'] = state['coverage']
    checks.save(out / 'plan.json', plan)
    checks.save(out / 'receipt.json', {'version': 1, 'plan_sha256': checks.sha(out / 'plan.json'),
                                      'status': 'prepared', 'written_files': []})
    return plan


def inspect(root: Path, out: Path) -> JsonObject:
    receipt = rs.read(out / 'receipt.json')
    rs.require(receipt.get('version') == 1 and checks.sha(out / 'plan.json') == receipt['plan_sha256'],
               'unsupported receipt or changed application plan')
    plan = rs.read(out / 'plan.json')
    rs.require(plan.get('version') == 1 and plan['root'] == str(root), 'unsupported plan or different checkout')
    current = checks.basis(root)
    expected = dict(plan['basis'])
    pending: list[str] = []
    applied: list[str] = []
    blockers: list[str] = []
    for row in plan['files']:
        path = root / row['path']
        rs.require(path.resolve().is_relative_to(root / 'src'), 'application path escapes src')
        for side in ('before', 'after'):
            snapshot = out / row[side + '_snapshot']
            rs.require(snapshot.parent == out, 'snapshot path escapes application directory')
            if not snapshot.is_file() or checks.sha(snapshot) != row[side]:
                blockers.append(f'changed {side} snapshot: {row["path"]}')
        value = current.get(row['path'])
        if value == row['after']:
            applied.append(row['path'])
            expected[row['path']] = row['after']
        elif value == row['before']:
            pending.append(row['path'])
        else:
            blockers.append(f'unexpected source content: {row["path"]}')
    blockers.extend(f'changed input: {p}' for p in expected.keys() | current.keys()
                    if expected.get(p) != current.get(p))
    blockers.extend(f'changed review evidence: {p}' for p, h in plan['evidence'].items()
                    if rs.changed({'path': p, 'sha256': h}))
    status = 'blocked' if blockers else 'partial' if applied and pending else 'prepared' if pending else 'applied'
    return {'status': status, 'recorded_status': receipt['status'], 'run_id': plan['run_id'],
            'pending': pending, 'applied': applied, 'blockers': sorted(blockers),
            'validation': 'not assessed; run just run-checks after application'}


def apply(root: Path, out: Path) -> JsonObject:
    status = inspect(root, out)
    rs.require(not status['blockers'], 'application blocked: ' + '; '.join(status['blockers']))
    plan, receipt = rs.read(out / 'plan.json'), rs.read(out / 'receipt.json')
    receipt['status'] = 'applying'
    checks.save(out / 'receipt.json', receipt)
    try:
        for row in plan['files']:
            path = root / row['path']
            current = checks.sha(path)
            if current == row['after']:
                continue
            rs.require(current == row['before'], f'source changed before write: {path}')
            rs.require(all(not rs.changed({'path': p, 'sha256': h}) for p, h in plan['evidence'].items()),
                       'review evidence changed before write')
            data = (out / row['after_snapshot']).read_bytes()
            rs.require(rs.digest(data) == row['after'], 'snapshot changed before write')
            publish(path, data, row['mode'])
            rs.require(checks.sha(path) == row['after'], f'source readback failed: {path}')
            receipt['written_files'].append(row['path'])
            checks.save(out / 'receipt.json', receipt)
        status = inspect(root, out)
        rs.require(status['status'] == 'applied', 'source or evidence changed during application')
        receipt['status'] = 'applied'
        checks.save(out / 'receipt.json', receipt)
        status['recorded_status'] = 'applied'
        return status
    except BaseException:
        receipt['status'] = 'interrupted'
        checks.save(out / 'receipt.json', receipt)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--state', type=Path, help='preflight a fresh reviewed run')
    action.add_argument('--apply', type=Path, help='apply or resume a prepared application directory')
    action.add_argument('--status', type=Path, help='inspect without writing')
    parser.add_argument('--out', type=Path, help='new preflight directory, with --state')
    args = parser.parse_args()
    if bool(args.out) != bool(args.state):
        parser.error('--state and --out must be used together')
    try:
        if args.status:
            result = inspect(ROOT, args.status.resolve())
        else:
            directory = (args.out or args.apply).resolve()
            rs.require(directory.is_relative_to(ROOT / 'tmp'), 'application artifacts must be under tmp/')
            lock_path = ROOT / 'tmp/pass6-checks.lock'
            lock_path.parent.mkdir(parents=True, exist_ok=True)
            with lock_path.open('a') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                if args.state:
                    plan = prepare(ROOT, args.state.resolve(), directory)
                    print(f'Preflight passed: {len(plan["targets"])} targets, {len(plan["files"])} changed files. '
                          f'Inspect {directory / "plan.json"} before --apply.')
                    return 0
                result = apply(ROOT, directory)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result['status'] == 'applied' else 1
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f'apply-reviewed: {error}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('apply-reviewed: interrupted; inspect the receipt before resuming', file=sys.stderr)
        return 130


if __name__ == '__main__':
    sys.exit(main())
