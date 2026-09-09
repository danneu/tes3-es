"""Source-bound contextual choices among complete advisory topic candidates."""
import hashlib
import json
import os
from pathlib import Path
from typing import Any

JsonObject = dict[str, Any]


def basis(refusal: JsonObject, cells: JsonObject, root: Path) -> str:
    """Bind complete candidates, cell witnesses and their full source bytes."""
    labels: set[str] = {label for copy in refusal['copies'] for label in copy['cells']}
    evidence = dict(copies=refusal['copies'], cells={label: cells['accepted'][label]
                                                  for label in sorted(labels)})
    sources: set[Path] = set()

    def portable(value: Any) -> Any:
        if isinstance(value, list):
            return [portable(item) for item in value]
        if isinstance(value, dict):
            result: JsonObject = {}
            for key, item in value.items():
                if key == 'source':
                    path = Path(item).resolve()
                    sources.add(path)
                    result[key] = os.path.relpath(path, root)
                else:
                    result[key] = portable(item)
            return result
        return value

    normalized = portable(evidence)
    inputs: dict[str, str] = {os.path.relpath(path, root): hashlib.sha256(path.read_bytes()).hexdigest()
                              for path in sorted(sources)}
    return hashlib.sha256(json.dumps(dict(evidence=normalized, inputs=inputs),
                                    sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def inspect(path: Path, recovery: JsonObject, cells: JsonObject, root: Path) -> JsonObject:
    """Report stale/invalid choices without promoting them or modifying recovery."""
    document = json.loads(path.read_bytes())
    if (not isinstance(document, dict) or set(document) != {'version', 'entries'}
            or type(document['version']) is not int or document['version'] != 1
            or not isinstance(document['entries'], list)):
        raise ValueError('invalid reviewed-pair document')
    entries: dict[str, JsonObject] = {}
    required = {'topic_es', 'topic_en', 'evidence_sha256', 'review', 'reason'}
    for entry in document['entries']:
        if (not isinstance(entry, dict) or set(entry) != required
                or not all(isinstance(value, str) and value.strip() for value in entry.values())):
            raise ValueError('invalid reviewed-pair entry')
        name = entry['topic_es'].lower()
        if name in entries:
            raise ValueError(f'duplicate reviewed topic: {name}')
        digest = entry['evidence_sha256']
        if len(digest) != 64 or any(char not in '0123456789abcdef' for char in digest):
            raise ValueError('invalid reviewed-pair evidence digest')
        entries[name] = entry
    accepted: dict[str, JsonObject] = {}
    rejected: dict[str, JsonObject] = {}
    for name, entry in entries.items():
        refusal = recovery['refused'].get(name)
        if refusal is None:
            rejected[name] = dict(reason='not a currently refused cell candidate', review=entry)
            continue
        digest = basis(refusal, cells, root)
        if digest != entry['evidence_sha256']:
            rejected[name] = dict(reason='review evidence changed', review=entry, current_sha256=digest)
            continue
        copies: list[JsonObject] = []
        for copy in refusal['copies']:
            choices = [candidate for candidate in copy['candidates']
                       if candidate['topic_en'] == entry['topic_en']]
            if len(choices) != 1:
                break
            copies.append({**copy, 'candidates': choices})
        if not copies or len(copies) != len(refusal['copies']):
            rejected[name] = dict(reason='selected topic lacks a unique complete counterpart in every copy',
                                  review=entry)
            continue
        accepted[name] = dict(topic_en=entry['topic_en'], copies=copies, review=entry)
    return dict(accepted=accepted, rejected=rejected)
