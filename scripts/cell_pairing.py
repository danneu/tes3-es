"""Read-only exterior-label evidence and counterfactual topic suggestions."""
import json
from pathlib import Path
from typing import Any

import align

JsonObject = dict[str, Any]
Grid = tuple[int, int]


def exterior_cells(paths: list[Path]) -> tuple[dict[Grid, list[JsonObject]], set[str]]:
    """Keep all copies; malformed exterior records make their name uncertain."""
    cells: dict[Grid, list[JsonObject]] = {}
    uncertain: set[str] = set()
    for path in paths:
        for record in json.loads(path.read_bytes()):
            if record.get('type') != 'Cell':
                continue
            name = record.get('name')
            name = name.lower() if isinstance(name, str) else ''
            data = record.get('data')
            flags = data.get('flags') if isinstance(data, dict) else None
            if isinstance(flags, str) and 'IS_INTERIOR' in {flag.strip() for flag in flags.upper().split('|')}:
                continue
            grid = data.get('grid') if isinstance(data, dict) else None
            if (not isinstance(grid, list) or len(grid) != 2
                    or not all(type(value) is int for value in grid)):
                uncertain.add(name)
                continue
            if not isinstance(flags, str):
                uncertain.add(name)
            cells.setdefault((grid[0], grid[1]), []).append(dict(name=name,
                deleted=align.deleted(record), malformed=not isinstance(flags, str),
                source=str(path.resolve())))
    return cells, uncertain


def correspondences(english: list[Path], spanish: list[Path]) -> JsonObject:
    """Require agreement at every observed grid and an unambiguous reverse name."""
    en_cells, en_uncertain = exterior_cells(english)
    es_cells, es_uncertain = exterior_cells(spanish)
    evidence: dict[str, list[JsonObject]] = {}
    reverse: dict[str, set[str]] = {}
    for grid, copies in sorted(es_cells.items()):
        en_copies = en_cells.get(grid, [])
        en_names: set[str] = {copy['name'] for copy in en_copies}
        es_names: set[str] = {copy['name'] for copy in copies}
        for en_name in en_names:
            reverse.setdefault(en_name, set()).update(es_names)
        for name in es_names - {''}:
            valid = (len(en_names) == 1 and '' not in en_names and len(es_names) == 1
                     and not any(copy['deleted'] or copy['malformed'] for copy in copies + en_copies))
            evidence.setdefault(name, []).append(dict(grid=list(grid), valid=valid,
                english=en_copies, spanish=copies))
    accepted: dict[str, JsonObject] = {}
    rejected: dict[str, JsonObject] = {}
    for name in sorted(set(evidence) | (es_uncertain - {''})):
        witnesses = evidence.get(name, [])
        names: set[str] = {copy['name'] for witness in witnesses for copy in witness['english']}
        reasons: list[str] = []
        if name in es_uncertain or names & en_uncertain:
            reasons.append('malformed_exterior_copy')
        if not witnesses or not all(witness['valid'] for witness in witnesses) or len(names) != 1:
            reasons.append('missing_deleted_or_conflicting_copy')
        if any(reverse.get(en_name, set()) != {name} for en_name in names):
            reasons.append('ambiguous_reverse_name')
        if reasons:
            rejected[name] = dict(reasons=reasons, witnesses=witnesses)
        else:
            accepted[name] = dict(topic_cell_en=next(iter(names)), witnesses=witnesses)
    return dict(accepted=accepted, rejected=rejected)


def suggestions(english: list[Path], spanish: list[Path], topics: list[align.Topic],
                live_names: set[str], origins: dict[str, list[str]]) -> JsonObject:
    """Compare normal and normalized snapshots; never replace established origins."""
    cells = correspondences(english, spanish)
    mapping: dict[str, str] = {name: value['topic_cell_en'] for name, value in cells['accepted'].items()}
    _, en_topics, _ = align.scan(align.json_files([str(path) for path in english]))
    original: dict[int, int] = dict(align.pair_topics(en_topics, topics))
    normalized: list[align.Topic] = []
    used: dict[int, set[str]] = {}
    for index, (name, kind, infos) in enumerate(topics):
        rewritten: list[tuple[str, str, str, str]] = []
        for identifier, signature, speaker, script in infos:
            fields: list[Any] = json.loads(signature)
            cell: str = fields[4]
            if cell in mapping and mapping[cell] != cell:
                fields[4] = mapping[cell]
                used.setdefault(index, set()).add(cell)
            rewritten.append((identifier, json.dumps(fields, sort_keys=True), speaker, script))
        normalized.append((name, kind, rewritten))
    failures: list[JsonObject] = []
    proposed: dict[int, int] = dict(align.pair_topics(en_topics, normalized, failures))
    failure_by_index: dict[int, JsonObject] = {failure['spanish_topic_index']: failure for failure in failures}
    results: list[JsonObject] = []
    for index in sorted(set(used) | {i for i in original if original.get(i) != proposed.get(i)}
                        | (set(proposed) - set(original))):
        name = topics[index][0]
        if name not in live_names:
            continue
        old, new = original.get(index), proposed.get(index)
        if old is not None and old == new:
            continue
        failure = failure_by_index.get(index)
        candidates: list[int] = ([new] if new is not None else
            [candidate['english_topic_index'] for candidate in (failure or {}).get('candidates', [])])
        before: set[str] = {signature for _, signature, _, _ in topics[index][2]}
        after: set[str] = {signature for _, signature, _, _ in normalized[index][2]}
        scores: list[JsonObject] = []
        for candidate in candidates:
            en_sigs: set[str] = {signature for _, signature, _, _ in en_topics[candidate][2]}
            scores.append(dict(topic_en=en_topics[candidate][0], english_topic_index=candidate,
                overlap_before=len(before & en_sigs), overlap_after=len(after & en_sigs)))
        results.append(dict(topic_es=name, spanish_topic_index=index,
            status='replacement' if old is not None and new is not None else
                   'lost_pair' if old is not None else 'candidate' if new is not None else 'unpaired',
            previous_topic_en=en_topics[old][0] if old is not None else None,
            previous_english_topic_index=old, established_origins=origins.get(name.lower(), []),
            proposed_topic_en=en_topics[new][0] if new is not None else None,
            proposed_english_topic_index=new, cells=sorted(used.get(index, set())),
            signature_count_before=len(before), signature_count_after=len(after), candidates=scores,
            failure=failure))
    return dict(correspondences=cells, suggestions=results,
        limitations=['Exact exterior labels only; interior and prefix equivalence are not established.',
                    'Suggestions do not change origins, missing-link findings or coverage.',
                    'The global counterfactual can change competitors for topics with no substituted cell.'])


def topic_copies(paths: list[Path]) -> list[JsonObject]:
    """Read live Topic copies with file and record-position provenance."""
    copies: list[JsonObject] = []
    for path in paths:
        current: JsonObject | None = None
        for position, record in enumerate(json.loads(path.read_bytes())):
            if record.get('type') == 'Dialogue':
                current = None
                if record.get('dialogue_type') == 'Topic' and not align.deleted(record):
                    current = dict(topic=str(record.get('id') or ''), source=str(path.resolve()),
                                   position=position, infos=[])
                    copies.append(current)
            elif record.get('type') == 'DialogueInfo' and current is not None and not align.deleted(record):
                current['infos'].append(dict(id=str(record.get('id') or ''), position=position,
                                             signature=align.info_sig(record)))
    return copies


def recover(english: list[Path], spanish: list[Path], report: JsonObject,
            origins: dict[str, list[str]]) -> JsonObject:
    """Recover nominated unmapped names only with unique, complete copy evidence."""
    nominated: set[str] = {item['topic_es'].lower() for item in report['suggestions']
                          if item['status'] == 'candidate' and not origins.get(item['topic_es'].lower())}
    mapping: dict[str, str] = {name: value['topic_cell_en']
                              for name, value in report['correspondences']['accepted'].items()}
    en_copies = topic_copies(english)
    es_copies = topic_copies(spanish)
    indexes: list[dict[str, list[JsonObject]]] = []
    for copy in en_copies:
        index: dict[str, list[JsonObject]] = {}
        for info in copy['infos']:
            index.setdefault(info['signature'], []).append(info)
        indexes.append(index)
    recovered: dict[str, JsonObject] = {}
    refused: dict[str, JsonObject] = {}
    for name in sorted(nominated):
        evidence: list[JsonObject] = []
        for copy in es_copies:
            if copy['topic'].lower() != name:
                continue
            signatures: list[str] = []
            used: set[str] = set()
            for info in copy['infos']:
                fields: list[Any] = json.loads(info['signature'])
                cell: str = fields[4]
                if cell in mapping and mapping[cell] != cell:
                    fields[4] = mapping[cell]
                    used.add(cell)
                signatures.append(json.dumps(fields, sort_keys=True))
            candidates: list[JsonObject] = []
            # Check every English copy, including ones claimed by normal pairing.
            if signatures and len(set(signatures)) == len(signatures) and used:
                for en_copy, index in zip(en_copies, indexes):
                    if not all(len(index.get(signature, [])) == 1 for signature in signatures):
                        continue
                    pairs: list[JsonObject] = [dict(
                        spanish_id=info['id'], spanish_position=info['position'],
                        english_id=index[signature][0]['id'],
                        english_position=index[signature][0]['position'], signature=signature)
                        for info, signature in zip(copy['infos'], signatures)]
                    claimed: set[int] = {pair['english_position'] for pair in pairs}
                    candidates.append(dict(topic_en=en_copy['topic'], source=en_copy['source'],
                        position=en_copy['position'], pairs=pairs,
                        unclaimed_english=[dict(id=info['id'], position=info['position'])
                                           for info in en_copy['infos'] if info['position'] not in claimed]))
            evidence.append(dict(topic_es=copy['topic'], source=copy['source'],
                                 position=copy['position'], cells=sorted(used), candidates=candidates))
        names: set[str] = {candidate['topic_en'] for copy in evidence for candidate in copy['candidates']}
        if evidence and all(len(copy['candidates']) == 1 for copy in evidence) and len(names) == 1:
            recovered[name] = dict(topic_en=next(iter(names)), copies=evidence)
        else:
            refused[name] = dict(reason='incomplete, ambiguous or disagreeing live copies', copies=evidence)
    return dict(recovered=recovered, refused=refused)
