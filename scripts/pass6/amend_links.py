"""Record exact topic-link decisions for unchanged, already-reviewed text."""
import copy
from pathlib import Path
import sys
from typing import Any

import record_result
import run_state as rs

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import protect

JsonObject = dict[str, Any]


def record(state: JsonObject, *, parent: str, kind: str, identifier: str,
           topic: str | None, links: list[str], reason: str, origin: str,
           evidence: list[str], source_settled: bool = False,
           owner_authorization: str | None = None) -> str:
    """Caller holds the run-state lock and rechecks freshness before saving.

    The caller supplies the judgment and its source evidence. Vocabulary checks
    establish the exact dropped set, not whether dropping it is appropriate.
    """
    record_result.require_fresh(state)
    rs.require(kind == 'DialogueInfo', 'only DialogueInfo.text supports link amendments')
    rs.require(isinstance(identifier, str) and identifier.strip(), 'target id required')
    rs.require(isinstance(topic, str) and topic.strip(), 'dialogue requires topic')
    rs.require(all(isinstance(value, str) and value.strip() for value in (reason, origin)),
               'nonblank reason and origin required')
    rs.require(evidence and all(isinstance(value, str) and value.strip() for value in evidence),
               'nonblank evidence references required')
    rs.require(type(source_settled) is bool and
               source_settled != (owner_authorization is not None),
               'declare either source-settled or owner authorization')
    rs.require(owner_authorization is None or
               (isinstance(owner_authorization, str) and owner_authorization.strip()),
               'nonblank owner authorization required')
    rs.require(links and all(isinstance(link, str) and link.strip() for link in links),
               'nonempty exact links required')
    approved: set[str] = {link.lower() for link in links}
    rs.require(len(approved) == len(links), 'duplicate links')

    events: dict[str, JsonObject] = {event['id']: event for event in state['events']}
    previous: JsonObject | None = events.get(parent)
    rs.require(previous is not None and previous['role'] in ('verifier', 'amendment'),
               'explicit verifier or amendment parent required')
    assert previous is not None
    path: str = previous['chunk']
    report: JsonObject = next(row for row in rs.report(state)['chunks'] if row['chunk'] == path)
    rs.require(not report['blockers'], 'parent chunk is not a fresh review-complete candidate')
    chain: set[str] = set()
    cursor: JsonObject | None = events[report['current_event']]
    while cursor is not None:
        rs.require(not cursor.get('reconciliations'), 'topic renames require separate operations')
        chain.add(cursor['id'])
        cursor = events.get(cursor['parent'])
    rs.require(parent in chain and not any(parent in event['supersedes'] for event in events.values()),
               'parent is outside the active review chain or superseded')

    target: JsonObject = dict(type=kind, id=identifier, field='text')
    if topic is not None:
        target['topic'] = topic
    key: tuple[str, str, str, str, str] = rs.target(target)
    items: list[JsonObject] = state['chunks'][path]['data']
    matches: list[JsonObject] = [item for item in items if rs.target(item) == key]
    rs.require(len(matches) == 1, 'foreign target')
    original: JsonObject = matches[0]
    keys: list[tuple[str, str, str, str, str]] = [rs.target(item) for item in items]
    texts: dict[tuple[str, str, str, str, str], str] = rs.output_text(previous['output'], keys)
    final_text: str = texts[key]
    rs.require(state['source_paths'], 'complete prepared source inventory required')
    vocabulary = protect.Vocabulary()
    for source in state['source_paths']:
        for entry in rs.read(source):
            vocabulary.add(entry)
    lost: set[str] = vocabulary.topics_in(original['es']) - vocabulary.topics_in(final_text)
    rs.require(approved == lost, 'links must exactly match actual dropped topics')

    decision: JsonObject = dict(target, es_new=final_text, reason=reason, evidence=evidence,
                                owner_required=not source_settled, links=links)
    if owner_authorization is not None:
        decision['owner_authorization'] = owner_authorization
    spec: JsonObject = dict(run=state['identity'], chunk=path, role='amendment',
                            origin=origin, parent=parent, evidence=evidence,
                            input_sha256=previous['output']['sha256'],
                            output=previous['output']['path'],
                            output_sha256=previous['output']['sha256'], decisions=[decision])
    pending: JsonObject = copy.deepcopy(state)
    result: str = rs.register(pending, spec)
    rs.require(parent == report['current_event'] or result in chain,
               'parent is not the current review result; name the current event explicitly')
    state['events'] = pending['events']
    return result
