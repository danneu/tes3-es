"""Build ordinary direct-result specs from explicit work and saved input bindings."""
from pathlib import Path
from typing import Any

import run_state as rs


def require_fresh(state: dict[str, Any]) -> None:
    rs.require(not state['historical'], 'record requires a fresh, non-historical run')
    superseded: set[str] = {old for event in state['events'] for old in event['supersedes']}
    rs.require(not any(rs.changed(event['output']) for event in state['events']
                       if event['id'] not in superseded), 'active result output changed')
    status: dict[str, Any] = rs.report(state)
    rs.require(not any('stale or unavailable evidence' in row['blockers']
                       for row in status['chunks']),
               'stale run inputs or evidence; prepare new work instead')


def build_spec(state: dict[str, Any], *, chunk: Path, role: str, output: Path,
               origin: str, evidence: list[str], parent: str | None = None,
               report_path: Path | None = None) -> dict[str, Any]:
    """The caller registers and saves under the normal run-state lock."""
    require_fresh(state)
    rs.require(role in ('writer', 'verifier'), 'record supports writer and verifier only')
    rs.require(isinstance(origin, str) and bool(origin.strip()), 'origin required')
    rs.require(evidence and all(isinstance(item, str) and item.strip() for item in evidence),
               'nonblank evidence references required')
    path: str = rs.absolute(state['root'], chunk)
    rs.require(path in state['chunks'], 'foreign chunk')
    expected: str = state['chunks'][path]['sha256']
    if role == 'writer':
        rs.require(parent is None and report_path is None,
                   'writer must not supply parent or report')
    else:
        rs.require(parent is not None and report_path is not None,
                   'verifier requires explicit writer parent and report')
        events: dict[str, Any] = {event['id']: event for event in state['events']}
        writer: dict[str, Any] | None = events.get(parent)
        rs.require(writer is not None and writer['role'] == 'writer'
                   and writer['chunk'] == path, 'missing or foreign writer parent')
        assert writer is not None
        rs.require(not any(parent in event['supersedes'] for event in state['events']),
                   'writer parent is superseded')
        rs.require(not writer['historical'] and not rs.changed(writer['output']),
                   'writer parent output changed or historical')
        expected = writer['output']['sha256']
    out: dict[str, Any] = rs.artifact(state['root'], output)
    spec: dict[str, Any] = dict(run=state['identity'], chunk=path, role=role,
                                origin=origin, evidence=evidence,
                                input_sha256=expected, output=out['path'],
                                output_sha256=out['sha256'])
    if role == 'verifier':
        spec['parent'] = parent
        assert report_path is not None
        spec['report'] = rs.read(rs.absolute(state['root'], report_path))
    return spec
