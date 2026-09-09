"""Project-owned review evidence. No model execution or translation application."""
import argparse
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any

import run_coverage

ROOT = Path(__file__).resolve().parents[2]
VERSION = 1


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')


def read(path):
    return json.loads(Path(path).read_bytes())


def absolute(root, path):
    return str((Path(root) / path).resolve())


def artifact(root, path, missing=False):
    path = absolute(root, path)
    try:
        data = Path(path).read_bytes()
    except FileNotFoundError:
        if missing:
            return dict(path=path, sha256=None, data=None)
        raise
    return dict(path=path, sha256=digest(data), data=json.loads(data))


def changed(ref):
    if ref['sha256'] is None:
        return True
    try:
        return digest(Path(ref['path']).read_bytes()) != ref['sha256']
    except FileNotFoundError:
        return True


def target(row, scope='core'):
    meta = row.get('meta', {})
    topic = meta.get('topic', row.get('topic'))
    require(row.get('type') and row.get('id') is not None and row.get('field'),
            'target requires type, id and field')
    require(row['type'] != 'DialogueInfo' or topic, 'DialogueInfo target requires topic')
    actual_scope = meta.get('scope', row.get('scope', scope))
    require(actual_scope == scope, 'non-core or mismatched target scope')
    return (scope, row['type'], str(row['id']).lower(), row['field'],
            str(topic).lower() if row['type'] == 'DialogueInfo' else '')


def resolve(row, targets):
    # Legacy writer/reviewer shapes omit topic. Resolve only if unambiguous.
    matches = [key for key in targets if key[2] == str(row.get('id')).lower()
               and ('type' not in row or key[1] == row['type'])
               and ('field' not in row or key[3] == row['field'])
               and ('scope' not in row or key[0] == row['scope'])
               and ('scope' not in row.get('meta', {}) or key[0] == row['meta']['scope'])
               and ('topic' not in row or key[4] == str(row['topic']).lower())
               and ('topic' not in row.get('meta', {})
                    or key[4] == str(row['meta']['topic']).lower())]
    require(len(matches) == 1, f'ambiguous or foreign target: {row.get("id")}')
    return matches[0]


def output_text(ref, targets, reconciliations=()):
    if ref['data'] is None:
        return None
    require(isinstance(ref['data'], list), 'output must be a batch array')
    aliases = {}
    for entry in reconciliations:
        old = resolve(entry['from'], targets)
        new = target(entry['to'])
        require(new[:4] == old[:4], 'reconciliation may only change topic identity')
        require(entry.get('reason') and entry.get('evidence'), 'reconciliation needs evidence')
        require(new not in aliases and (new not in targets or new == old), 'colliding reconciliation')
        require(old not in aliases.values(), 'duplicate reconciliation target')
        aliases[new] = old
    result = {}
    for row in ref['data']:
        try:
            explicit = target(row)
        except ValueError:
            explicit = None
        key = aliases[explicit] if explicit in aliases else resolve(row, targets)
        require(key not in result, 'duplicate output target')
        require(isinstance(row.get('es_new'), str), 'output requires es_new')
        result[key] = row['es_new']
    require(set(result) == set(targets), 'output has missing targets')
    return result


def initialize(root: Path, run_id: str, chunks: list[str], brief: str,
               basis: dict[str, str] | None = None, historical: bool = False,
               coverage: str | None = None) -> dict[str, Any]:
    require(isinstance(run_id, str) and run_id.strip(), 'run id required')
    require(chunks and len(set(chunks)) == len(chunks), 'nonempty distinct chunks required')
    refs, seen = {}, set()
    for path in chunks:
        ref = artifact(root, path)
        require(isinstance(ref['data'], list) and ref['data'], 'empty or invalid input batch')
        keys = [target(row) for row in ref['data']]
        require(not seen.intersection(keys) and len(set(keys)) == len(keys),
                'duplicate input targets across run')
        seen.update(keys)
        require(ref['path'] not in refs, 'duplicate chunk path')
        refs[ref['path']] = ref
    brief_path = absolute(root, brief)
    brief_hash = digest(Path(brief_path).read_bytes()) if Path(brief_path).is_file() else None
    require(historical or brief_hash is not None, 'missing brief')
    require(historical or basis, 'fresh registration requires preparation fingerprints')
    normalized_basis = {absolute(root, p): h for p, h in (basis or {}).items()}
    source_paths = sorted(p for p in normalized_basis if Path(p).is_relative_to(Path(root).resolve() / 'src') and p.endswith('.json'))
    if not historical:
        require(not source_paths or source_paths == sorted(str(p.resolve()) for p in (Path(root)/'src').rglob('*.json')),
                'source inventory changed; prepare a new run')
    state = dict(version=VERSION, run_id=run_id, root=str(Path(root).resolve()),
                 historical=historical, brief=dict(path=brief_path, sha256=brief_hash),
                 basis=normalized_basis, source_paths=source_paths, chunks=refs, events=[], imports=[])
    if not historical:
        require(not any(changed(dict(path=p, sha256=h)) for p, h in normalized_basis.items()),
                'prepared inputs changed; prepare a new run')
        require(normalized_basis.get(brief_path) == brief_hash, 'brief is not bound to preparation')
    if coverage is not None:
        require(not historical, 'historical runs cannot add coverage')
        binding = run_coverage.ref(Path(absolute(root, coverage)))
        run_coverage.inspect(Path(root), binding,
                             [target(row) for ref in refs.values() for row in ref['data']],
                             normalized_basis)
        state['coverage'] = binding
    state['identity'] = digest(encoded({k: v for k, v in state.items() if k not in ('events', 'imports')}))
    return state


def load(path):
    state = read(path)
    require(state.get('version') == VERSION, 'unsupported run format version')
    return state


def register(state, spec):
    """Validate before adding an immutable event; caller saves atomically."""
    require(spec.get('run') == state['identity'], 'result belongs to another run')
    path = absolute(state['root'], spec['chunk'])
    require(path in state['chunks'], 'foreign chunk')
    chunk = state['chunks'][path]
    keys = [target(row) for row in chunk['data']]
    role = spec['role']
    require(role in ('writer', 'verifier', 'amendment'), 'unknown work role')
    require(isinstance(spec.get('origin'), str) and spec['origin'].strip(), 'origin required')
    historical = spec.get('historical', False)
    require(type(historical) is bool, 'historical must be boolean')
    require(not historical or state['historical'], 'historical evidence requires historical run')
    events = {e['id']: e for e in state['events']}
    parent = events.get(spec.get('parent'))
    if role != 'writer':
        require(parent is not None and parent['chunk'] == path, 'missing or foreign parent')
        require(parent['role'] == 'writer' if role == 'verifier'
                else parent['role'] in ('verifier', 'amendment'), 'invalid parent role')
    require(not historical or spec.get('evidence'), 'historical evidence needs a source reference')
    expected_input = chunk['sha256'] if role == 'writer' else parent['output']['sha256']
    if not historical:
        require(expected_input is not None and spec.get('input_sha256') == expected_input,
                'input fingerprint mismatch')
        require(not changed(chunk), 'input batch changed')
        if parent:
            require(not changed(parent['output']), 'parent output changed')
    out = artifact(state['root'], spec['output'], missing=historical)
    if not historical:
        require(spec.get('output_sha256') == out['sha256'], 'output fingerprint mismatch')
    reconciliations = spec.get('reconciliations', [])
    require(not reconciliations or role == 'amendment', 'only amendments reconcile identity')
    texts = output_text(out, keys, reconciliations)
    event = dict(chunk=path, role=role, origin=spec['origin'], parent=spec.get('parent'),
                 input_sha256=spec.get('input_sha256'), output=out,
                 historical=historical, evidence=spec.get('evidence', []),
                 supersedes=spec.get('supersedes', []), report=spec.get('report'),
                 decisions=spec.get('decisions', []), reconciliations=reconciliations)
    require(isinstance(event['supersedes'], list), 'supersedes must be a list')
    for old in event['supersedes']:
        require(old in events and events[old]['chunk'] == path
                and events[old]['role'] == role, 'supersedes must name existing same-role work')
    if role == 'verifier':
        report = event['report']
        require(isinstance(report, dict), 'verifier report required')
        classified = set()
        for category in ('corrected', 'disputed'):
            require(isinstance(report.get(category), list), f'{category} must be an array')
            for row in report[category]:
                key = resolve(row, keys)
                require(key not in classified, 'duplicate or overlapping review classifications')
                require(isinstance(row.get('reason'), str) and row['reason'].strip(), 'review reason required')
                classified.add(key)
        if 'accepted' in report:
            require(type(report['accepted']) is int and report['accepted'] >= 0,
                    'invalid reported accepted count')
        if not historical:
            writer_texts = output_text(parent['output'], keys)
            corrected = {resolve(row, keys) for row in report['corrected']}
            require(all(texts[key] == writer_texts[key] or key in corrected for key in keys),
                    'verifier changed a target without classifying it corrected')
        event['counts'] = dict(accepted=len(keys)-len(classified),
                               corrected=len(report['corrected']), disputed=len(report['disputed']))
    if role == 'amendment':
        require(texts is not None, 'amendment output required')
        before = output_text(parent['output'], keys, parent.get('reconciliations', []))
        require(before is not None, 'amendment requires parent output evidence')
        decisions = {}
        for row in event['decisions']:
            key = resolve(row, keys)
            require(key not in decisions, 'duplicate decision')
            require(row.get('reason') and row.get('evidence'), 'decision needs reason and evidence')
            require(type(row.get('owner_required')) is bool, 'declare owner_required for each decision')
            require(not row['owner_required'] or row.get('owner_authorization'), 'owner authorization required')
            require(row.get('es_new') == texts[key], 'decision text differs from output')
            require(isinstance(row.get('links', []), list)
                    and all(isinstance(link, str) and link for link in row.get('links', [])),
                    'override links must be exact strings')
            decisions[key] = row
        require(all(before[key] == texts[key] or key in decisions for key in keys),
                'amendment changes an unreviewed target')
    event['id'] = digest(encoded(event))
    if event['id'] not in events:
        state['events'].append(event)
    return event['id']


def import_claude(state, directory):
    """Import an existing collect-run snapshot as historical evidence."""
    require(state['historical'], 'Claude snapshots lack content bindings; use a historical run')
    directory = Path(directory)
    rows = read(directory / 'results.json')
    summary = read(directory / 'summary.json')
    pending = copy.deepcopy(state)
    for row in rows:
        path = absolute(state['root'], row['chunk'])
        require(path in state['chunks'], 'foreign Claude chunk')
        source = dict(collection=str(directory.resolve()), journal_line=row['journal_line'],
                      cache_key=row['cache_key'], provenance=summary['provenance'])
        writer = register(pending, dict(run=state['identity'], chunk=path, role='writer',
            origin='Claude saved writer artifact', historical=True, evidence=[source],
            output=path[:-5]+'.out.json'))
        register(pending, dict(run=state['identity'], chunk=path, role='verifier', parent=writer,
            origin='Claude saved verifier result', historical=True, evidence=[source],
            output=row['result']['verified'], report=row['result']))
    receipt = dict(summary=summary, results_sha256=digest((directory/'results.json').read_bytes()))
    if receipt not in pending['imports']:
        pending['imports'].append(receipt)
    state.update(pending)


def report(state):
    events = {e['id']: e for e in state['events']}
    superseded = {old for e in events.values() for old in e['supersedes']}
    basis_stale = [p for p, h in state['basis'].items() if changed(dict(path=p, sha256=h))]
    if state['source_paths']:
        current_sources = {str(p.resolve()) for p in (Path(state['root'])/'src').rglob('*.json')}
        basis_stale = sorted(set(basis_stale) | (current_sources ^ set(state['source_paths'])))
    brief_stale = changed(state['brief'])
    rows = []
    for path, chunk in state['chunks'].items():
        keys = [target(row) for row in chunk['data']]
        active = [e for e in events.values() if e['chunk'] == path and e['id'] not in superseded]
        writers = [e for e in active if e['role'] == 'writer']
        reviews = [e for e in active if e['role'] == 'verifier']
        blockers, chain = [], []
        current = None
        if len(writers) != 1:
            blockers.append('missing writing' if not writers else 'conflicting writers')
        if len(reviews) != 1:
            blockers.append('missing verification' if not reviews else 'conflicting verifiers')
        if len(reviews) == 1:
            current = reviews[0]
            if len(writers) != 1 or current['parent'] != writers[0]['id']:
                blockers.append('verification belongs to another writer attempt')
            chain = [events[current['parent']], current]
            while True:
                children = [e for e in active if e['role'] == 'amendment' and e['parent'] == current['id']]
                if len(children) > 1:
                    blockers.append('conflicting amendments')
                    break
                if not children:
                    break
                current = children[0]
                chain.append(current)
            reached = {e['id'] for e in chain}
            if any(e['role'] == 'amendment' and e['id'] not in reached for e in active):
                blockers.append('amendment belongs to another review attempt')
        disputes = {resolve(r, keys) for r in reviews[0]['report']['disputed']} if len(reviews) == 1 else set()
        for event in chain:
            for decision in event['decisions']:
                disputes.discard(resolve(decision, keys))
        if disputes:
            blockers.append('unresolved decisions')
        if state['historical'] or any(e['historical'] for e in chain):
            blockers.append('historical evidence; original content binding unavailable')
        if changed(chunk) or brief_stale or basis_stale or any(changed(e['output']) for e in chain):
            blockers.append('stale or unavailable evidence')
        review = reviews[0] if len(reviews) == 1 else None
        rows.append(dict(chunk=path, items=len(keys), blockers=blockers,
                         status='blocked' if blockers else 'review-complete candidate',
                         unresolved_decisions=len(disputes),
                         writer_events=[e['id'] for e in writers],
                         verifier_events=[e['id'] for e in reviews],
                         current_event=current['id'] if current else None,
                         reviewer=review['origin'] if review else None,
                         counts=review.get('counts') if review else None,
                         reported_accepted=review['report'].get('accepted') if review else None))
    totals = {category: sum((r['counts'] or {}).get(category, 0) for r in rows)
              for category in ('accepted', 'corrected', 'disputed')}
    return dict(version=VERSION, run_id=state['run_id'], identity=state['identity'],
                historical=state['historical'], items=sum(r['items'] for r in rows),
                review_reports=sum(r['counts'] is not None for r in rows),
                counts=totals, unresolved_decisions=sum(r['unresolved_decisions'] for r in rows),
                review_complete=all(not r['blockers'] for r in rows),
                application='not assessed; this tool never authorizes application',
                stale_basis=basis_stale, imports=state['imports'], chunks=rows)


def render(result):
    lines = [f"# Run {result['run_id']}", '', f"Run identity: {result['identity']}", '',
             f"Review reports: {result['review_reports']}/{len(result['chunks'])}; {result['items']} input targets.",
             f"Derived counts: {result['counts']}",
             f"Unresolved decisions: {result['unresolved_decisions']}.", '',
             '| Chunk | Status / blockers | Accepted (reported) |', '|---|---|---|']
    for row in result['chunks']:
        counts = row['counts']
        accepted = f"{counts['accepted']} ({row['reported_accepted']})" if counts else '-'
        lines.append(f"| {Path(row['chunk']).name} | {', '.join(row['blockers']) or row['status']} | {accepted} |")
    lines += ['', result['application'] + '.',
              'Historical reports retain provider claims; current artifacts do not establish their original contents.']
    return '\n'.join(lines)+'\n'


def save(path, state):
    path = Path(path)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name+'.')
    try:
        with os.fdopen(fd, 'w') as stream:
            json.dump(state, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', type=Path, required=True)
    sub = parser.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init')
    origin = init.add_mutually_exclusive_group(required=True)
    origin.add_argument('--prepared', type=Path)
    origin.add_argument('--workflow', type=Path)
    init.add_argument('--run-id', required=True)
    reg = sub.add_parser('register')
    reg.add_argument('spec', type=Path)
    direct = sub.add_parser('record', help='record ordinary direct writer/verifier work')
    direct.add_argument('--role', choices=('writer', 'verifier'), required=True)
    direct.add_argument('--chunk', type=Path, required=True)
    direct.add_argument('--output', type=Path, required=True)
    direct.add_argument('--origin', required=True)
    direct.add_argument('--evidence', action='append', required=True)
    direct.add_argument('--parent', help='exact writer event reviewed (verifier only)')
    direct.add_argument('--report', type=Path, help='verifier report JSON')
    links = sub.add_parser('amend-links', help='record exact link decisions for reviewed text')
    links.add_argument('--parent', required=True, help='exact verifier or amendment event')
    links.add_argument('--type', choices=('DialogueInfo',), required=True)
    links.add_argument('--id', required=True)
    links.add_argument('--topic', required=True)
    links.add_argument('--link', action='append', required=True)
    links.add_argument('--reason', required=True)
    links.add_argument('--origin', required=True)
    links.add_argument('--evidence', action='append', required=True)
    authority = links.add_mutually_exclusive_group(required=True)
    authority.add_argument('--source-settled', action='store_true')
    authority.add_argument('--owner-authorization')
    imp = sub.add_parser('import-claude')
    imp.add_argument('collection', type=Path)
    status = sub.add_parser('status')
    status.add_argument('--json', action='store_true')
    next_work = sub.add_parser('next', help='describe the next review work without launching it')
    next_work.add_argument('--json', action='store_true')
    task = sub.add_parser('task', help='generate a bound writer/verifier task without launching it')
    task.add_argument('--chunk', type=Path, required=True)
    task.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'task':
            from task_packet import inspect as inspect_task, render as render_task
            result = inspect_task(args.state, args.chunk)
            print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render_task(result))
            return
        if args.command == 'next':
            from next_action import inspect, render as render_next
            result = inspect(args.state)
            print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render_next(result))
            return
        if args.command == 'status':
            result = report(load(args.state))
            print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result))
            return
        args.state.parent.mkdir(parents=True, exist_ok=True)
        with args.state.with_suffix(args.state.suffix+'.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if args.command == 'init':
                require(not args.state.exists(), 'state already exists')
                if args.prepared:
                    source = read(args.prepared/'workflow-args.json')
                    basis = read(args.prepared/'inputs.json')
                    if 'preparation_version' in source or 'coverage' in source:
                        require(source.get('preparation_version') == 2 and
                                isinstance(source.get('coverage'), str) and source['coverage'],
                                'invalid preparation coverage metadata')
                else:
                    source = read(args.workflow)['args']
                    if isinstance(source, str):
                        source = json.loads(source)
                    basis = None
                state = initialize(ROOT, args.run_id, source['chunks'], source['brief'],
                                   basis, historical=bool(args.workflow),
                                   coverage=source.get('coverage') if args.prepared else None)
                result = state['identity']
            else:
                state = load(args.state)
                if args.command == 'register':
                    result = register(state, read(args.spec))
                elif args.command == 'record':
                    from record_result import build_spec, require_fresh
                    spec = build_spec(state, chunk=args.chunk, role=args.role,
                                      output=args.output, origin=args.origin,
                                      evidence=args.evidence, parent=args.parent,
                                      report_path=args.report)
                    result = register(state, spec)
                    require_fresh(state)
                    require(not changed(next(e for e in state['events'] if e['id'] == result)['output']),
                            'output changed during registration')
                elif args.command == 'amend-links':
                    from amend_links import record
                    from record_result import require_fresh
                    result = record(state, parent=args.parent, kind=args.type,
                                    identifier=args.id, topic=args.topic, links=args.link,
                                    reason=args.reason, origin=args.origin, evidence=args.evidence,
                                    source_settled=args.source_settled,
                                    owner_authorization=args.owner_authorization)
                    require_fresh(state)
                else:
                    import_claude(state, args.collection)
                    result = 'imported historical Claude evidence'
            save(args.state, state)
            print(result)
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(1, f'run-state: {error}\n')


if __name__ == '__main__':
    main()
