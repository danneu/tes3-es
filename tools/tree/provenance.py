"""Source records and field inheritance, independent of terminology choices.

The layers themselves, their ancestry and their inputs are declared in
layer.toml files and read by tools/layout.py. This module reads one
layer's Spanish files without losing where each record came from, and
resolves which layer each field value belongs to.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Iterator, TypedDict

from tools.tree import align


class FieldValue(TypedDict):
    value: str
    scope: str
    sources: list[str]


# Raw tes3conv records have type-specific nested data; the boundary remains
# open while layer declarations and resolved field values are typed.
Record = dict[str, Any]
SourceFile = tuple[str, list[Record]]
RecordIdentity = tuple[str, str, str]
FieldIdentity = tuple[str, str, str, str]
RecordCopy = tuple[RecordIdentity, str, int, Record]
FieldView = dict[FieldIdentity, list[FieldValue]]


def source_files(dirs: Iterable[str]) -> Iterator[SourceFile]:
    """Read source files without losing their location before indexing."""
    for path in source_paths(dirs):
        yield path, align.read_json(path)


def source_paths(dirs: Iterable[str]) -> list[str]:
    """The resolved path of each source file under `dirs`, in the order
    `source_files` reads them."""
    seen: set[str] = set()
    out: list[str] = []
    for directory in dirs:
        for entry in sorted(Path(directory).rglob("*.json")):
            path = str(entry.resolve())
            if path in seen:
                raise ValueError(f"ambiguous source ownership: {path}")
            seen.add(path)
            out.append(path)
    return out


def records(files: Iterable[SourceFile]) -> Iterator[RecordCopy]:
    """Yield (identity, source, topic index, record), preserving every copy."""
    topic_index = -1
    for source, items in files:
        topic = ""
        seen: set[RecordIdentity] = set()
        for rec in items:
            if rec.get("type") == "Dialogue":
                topic = str(rec.get("id") or "")
                topic_index += 1
            key = align.key(rec)
            if key is None or align.deleted(rec):
                continue
            if key[0] == "DialogueInfo" and not topic:
                raise ValueError(f"{source}: DialogueInfo {key[1]} has no topic")
            identity: RecordIdentity = (key[0], key[1],
                                        topic.lower() if key[0] == "DialogueInfo" else "")
            if identity in seen:
                raise ValueError(f"{source}: duplicate record identity {identity}")
            seen.add(identity)
            yield identity, source, topic_index, rec


def resolve_fields(copies: Iterable[RecordCopy], layer: str,
                   parent_fields: FieldView) -> tuple[FieldView, FieldView]:
    """Return current fields and the effective view for descendant comparison.

    A field keeps its parent's term scope only when its value equals the
    parent's; a changed or new field takes this layer's scope, so a layer's
    terms judge only the text it wrote. Values are exact unescaped strings.
    Conflicting parent values or scopes are an error, never chosen by input
    order, even when one matches the child.
    """
    current: FieldView = {}
    present: set[RecordIdentity] = set()
    for identity, source, _topic_index, rec in copies:
        present.add(identity)
        for field, value in align.texts(rec):
            key: FieldIdentity = (*identity, field)
            parents = parent_fields.get(key, [])
            choices = {(p["value"], p["scope"]) for p in parents}
            if len(choices) > 1:
                paths = sorted({s for p in parents for s in p["sources"]})
                raise ValueError(f"layer {layer}: ambiguous parent field {key} in {paths}")
            scope = layer
            if choices:
                parent_value, parent_scope = next(iter(choices))
                if value == parent_value:
                    scope = parent_scope
            values = current.setdefault(key, [])
            existing = next((p for p in values if p["value"] == value), None)
            if existing is None:
                values.append({"value": value, "scope": scope, "sources": [source]})
            elif source not in existing["sources"]:
                existing["sources"].append(source)
    effective = {k: v for k, v in parent_fields.items() if k[:3] not in present}
    effective.update(current)
    return current, effective
