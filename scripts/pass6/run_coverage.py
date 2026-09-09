"""Validate explicitly bound frozen-unit membership without inferring queue progress."""
import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any

JsonObject = dict[str, Any]
Target = tuple[str, str, str, str, str]


def require(condition: Any, message: str) -> None:
    if not condition:
        raise ValueError('coverage: ' + message)


def target(item: JsonObject) -> Target:
    require(isinstance(item, dict), 'invalid target')
    meta: JsonObject = item.get('meta', {})
    require(isinstance(meta, dict), 'invalid target metadata')
    require(item.get('type') in ('DialogueInfo', 'Book') and item.get('field') == 'text',
            'unsupported target')
    require(isinstance(item.get('id'), str) and item['id'].strip(), 'missing target id')
    require(item.get('scope', 'core') == meta.get('scope', 'core') == 'core', 'non-core target')
    topic: str = meta.get('topic', item.get('topic', ''))
    if item['type'] == 'DialogueInfo':
        require(isinstance(topic, str) and topic.strip(), 'missing exact topic')
        require('topic' not in item or item['topic'] == topic, 'conflicting topic')
    else:
        topic = ''
    return ('core', item['type'], item['id'].lower(), 'text', topic.lower())


def ref(path: Path) -> dict[str, str]:
    return dict(path=str(path.resolve()), sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def inspect(root: Path, binding: JsonObject, reviewed: list[Target],
            basis: dict[str, str] | None = None) -> JsonObject:
    """Validate artifact and every dependency against exact reviewed membership."""
    evidence: dict[str, str] = {}
    snapshots: dict[str, bytes] = {}

    def read(reference: JsonObject) -> bytes:
        require(isinstance(reference, dict) and set(reference) == {'path', 'sha256'},
                'invalid artifact reference')
        path = Path(reference['path'])
        require(path.is_absolute() and path.resolve().is_relative_to(root.resolve()),
                'artifact belongs to another checkout')
        data: bytes = path.read_bytes()
        require(hashlib.sha256(data).hexdigest() == reference['sha256'], f'changed artifact: {path}')
        if basis is not None:
            require(basis.get(str(path)) == reference['sha256'], f'artifact not bound to preparation: {path}')
        require(str(path) not in evidence or evidence[str(path)] == reference['sha256'],
                'conflicting artifact references')
        evidence[str(path)] = reference['sha256']
        snapshots[str(path)] = data
        return data

    document: JsonObject = json.loads(read(binding))
    require(isinstance(document, dict) and document.get('version') == 1, 'unsupported artifact')
    plan: list[dict[str, str]] = list(csv.DictReader(io.StringIO(
        read(document['plan']).decode('utf-8')), delimiter='\t'))
    planned: dict[str, dict[str, str]] = {}
    for row in plan:
        require(row.get('unit') and row['unit'] not in planned, 'invalid or duplicate frozen unit')
        planned[row['unit']] = row
    units: Any = document['units']
    require(isinstance(units, list) and units, 'selected units required')
    selected: dict[str, int] = {}
    unit_targets: set[Target] = set()
    for unit in units:
        require(isinstance(unit, dict) and isinstance(unit.get('row'), dict), 'invalid unit')
        row = unit['row']
        name: str = row['unit']
        require(name not in selected and planned.get(name) == row, 'duplicate or foreign selected unit')
        items: Any = json.loads(read(unit['extraction']))
        require(isinstance(items, list), 'invalid unit extraction')
        keys: list[Target] = [target(item) for item in items]
        require(len(keys) == len(set(keys)), 'duplicate target within unit')
        require(unit['targets'] == [list(key) for key in keys], 'unit membership differs from extraction')
        selected[name] = len(keys)
        unit_targets.update(keys)
    companions: list[Target] = []
    if 'companions' in document:
        companion = document['companions']
        require(isinstance(companion, dict), 'invalid companions')
        requests: Any = json.loads(read(companion['manifest']))
        require(isinstance(requests, list) and requests, 'invalid companion requests')
        companions = [target(request) for request in requests]
        require(len(companions) == len(set(companions)), 'duplicate companion claims')
        require(companion['targets'] == [list(key) for key in companions], 'foreign companion claim')
        raw: Any = json.loads(read(companion['extraction']))
        require(isinstance(raw, list), 'invalid companion extraction')
        extracted: set[Target] = {target(item) for item in raw}
        require(set(companions) <= extracted, 'companion missing from extraction')
    require(len(reviewed) == len(set(reviewed)), 'duplicate reviewed targets')
    require(set(reviewed) == unit_targets | set(companions),
            'reviewed targets do not match selected units and companions')
    for path, data in snapshots.items():
        require(Path(path).read_bytes() == data, f'artifact changed during inspection: {path}')
    return dict(available=True, unit_ids=list(selected), unit_count=len(selected),
                units=[dict(unit=name, targets=count) for name, count in selected.items()],
                unit_targets=len(unit_targets), companion_targets=len(companions),
                added_companion_targets=len(set(companions) - unit_targets), evidence=evidence)
