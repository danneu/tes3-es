"""Read-only work recommendations derived from existing review evidence."""

import json
from pathlib import Path
from typing import Any

import run_state as rs


def recommend(state: dict[str, Any]) -> dict[str, Any]:
    """Describe work, never select a provider, launch agents or approve application."""
    report: dict[str, Any] = rs.report(state)
    events: dict[str, Any] = {event['id']: event for event in state['events']}
    superseded: set[str] = {old for event in events.values() for old in event['supersedes']}
    active: list[dict[str, Any]] = [event for event in events.values()
                                  if event['id'] not in superseded]
    blockers: list[str] = []
    if state['historical'] or any(event['historical'] for event in active):
        blockers.append('historical evidence; no new work can be scheduled from this state')
    if any('stale or unavailable evidence' in row['blockers'] for row in report['chunks']):
        blockers.append('stale run inputs or evidence; inspect existing application receipts or prepare fresh work')
    stale_outputs: list[str] = sorted(event['id'] for event in active if rs.changed(event['output']))
    if stale_outputs:
        blockers.append('active result output changed or unavailable: ' + ', '.join(stale_outputs))
    chunks: list[dict[str, Any]] = []
    for row in report['chunks']:
        path: str = row['chunk']
        problems: set[str] = set(row['blockers'])
        parent: str | None = None
        input_ref: dict[str, Any] | None = None
        if blockers:
            action, reason = 'blocked', '; '.join(blockers)
        elif problems == {'missing writing', 'missing verification'}:
            action, reason = 'write', 'No writer result is registered.'
            input_ref = state['chunks'][path]
        elif problems == {'missing verification'} and len(row['writer_events']) == 1:
            action, reason = 'verify', 'Independently verify this exact writer result.'
            parent = row['writer_events'][0]
            input_ref = events[parent]['output']
        elif problems == {'unresolved decisions'}:
            action, reason = 'resolve', 'Research and adjudicate the unresolved decisions; do not infer approval.'
            parent = row['current_event']
            input_ref = events[parent]['output']
        elif not problems:
            action, reason = 'ready', 'Review is complete; application preflight remains required.'
            parent = row['current_event']
            input_ref = events[parent]['output']
        else:
            action, reason = 'blocked', '; '.join(row['blockers'])
        decisions: list[dict[str, Any]] = []
        if action == 'resolve':
            keys = [rs.target(item) for item in state['chunks'][path]['data']]
            review = events[row['verifier_events'][0]]
            unresolved: dict[tuple[str, ...], str] = {
                rs.resolve(item, keys): item['reason'] for item in review['report']['disputed']}
            current = events[row['current_event']]
            while current['role'] == 'amendment':
                for decision in current['decisions']:
                    unresolved.pop(rs.resolve(decision, keys), None)
                current = events[current['parent']]
            decisions = [dict(zip(('scope', 'type', 'id', 'field', 'topic'), key), reason=reason)
                         for key, reason in sorted(unresolved.items())]
        chunks.append(dict(chunk=path, items=row['items'], action=action, reason=reason,
                           parent=parent, input=({key: input_ref[key] for key in ('path', 'sha256')}
                                                 if input_ref else None),
                           brief=dict(state['brief']), blockers=list(row['blockers']),
                           writer_events=row['writer_events'], verifier_events=row['verifier_events'],
                           unresolved_decisions=row['unresolved_decisions'], decisions=decisions))
    all_ready: bool = bool(chunks) and all(row['action'] == 'ready' for row in chunks)
    return dict(version=1, run_id=state['run_id'], identity=state['identity'],
                action='preflight' if all_ready else ('blocked' if blockers else 'review'),
                blockers=blockers, stale_basis=report['stale_basis'], chunks=chunks,
                note='Snapshot only. Recheck before acting. Preflight does not authorize application; '
                     'this command does not inspect application/check receipts or launch work.')


def inspect(path: Path) -> dict[str, Any]:
    """Read one state snapshot and reject observed state or input drift."""
    before = path.read_bytes()
    state: dict[str, Any] = json.loads(before)
    rs.require(isinstance(state, dict), 'run state must be an object')
    rs.require(state.get('version') == rs.VERSION, 'unsupported run format version')
    result = recommend(state)
    rs.require(recommend(state) == result and path.read_bytes() == before,
               'state or evidence changed during inspection; retry next')
    return result


def render(result: dict[str, Any]) -> str:
    lines: list[str] = [f"Run {result['run_id']}: {result['action']}",
                        f"Run identity: {result['identity']}"]
    for row in result['chunks']:
        lines.extend(['', f"{row['chunk']}: {row['action']}", row['reason']])
        if row['input']:
            lines.append(f"Input: {row['input']['path']} (sha256 {row['input']['sha256']})")
            lines.append(f"Brief: {row['brief']['path']} (sha256 {row['brief']['sha256']})")
        if row['parent']:
            lines.append(f"Parent event: {row['parent']}")
        for decision in row['decisions']:
            lines.append(f"Decision: {decision['type']} {decision['id']} "
                         f"topic={decision['topic']}: {decision['reason']}")
    lines.extend(['', result['note']])
    return '\n'.join(lines)
