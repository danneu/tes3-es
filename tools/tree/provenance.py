"""Content layers and field inheritance, independent of terminology choices.

Layer manifests declare version 1 and a layers list. Each layer has an id,
parent (null for core), en (ordered master JSON paths), and es (plugin
directories). Paths are relative to the manifest. English masters retain
their declared load order; Spanish copies are all retained.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Iterator, Literal, TypedDict

from tools.tree import align


class Layer(TypedDict):
    id: str
    parent: str | None
    en: list[str]
    es: list[str]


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
SIDES: tuple[Literal["en", "es"], ...] = ("en", "es")


def layers_from_manifest(manifest_path: str | Path) -> list[Layer]:
    path = Path(manifest_path).resolve()
    data = align.read_json(path)
    if not isinstance(data, dict) or data.get("version") != 1:
        raise ValueError(f"{path}: expected a version 1 layer manifest")
    layers = data.get("layers")
    if not isinstance(layers, list) or not layers:
        raise ValueError(f"{path}: layers must be a nonempty list")
    result: list[Layer] = []
    for layer in layers:
        if not isinstance(layer, dict):
            raise ValueError(f"{path}: each layer must be an object")
        if not isinstance(layer.get("id"), str) or not layer["id"].strip():
            raise ValueError(f"{path}: each layer needs a nonempty id")
        if "parent" not in layer or (layer["parent"] is not None
                                    and not isinstance(layer["parent"], str)):
            raise ValueError(f"layer {layer['id']}: declare parent explicitly")
        item: Layer = {"id": layer["id"], "parent": layer["parent"], "en": [], "es": []}
        for side in SIDES:
            inputs = layer.get(side)
            if not isinstance(inputs, list) or any(
                    not isinstance(p, str) or not p for p in inputs):
                raise ValueError(f"layer {layer['id']}: {side} must be a path list")
            item[side] = [str((path.parent / p).resolve()) for p in inputs]
        result.append(item)
    return ordered_layers(result)


def ordered_layers(layers: list[Layer]) -> list[Layer]:
    """Validate ancestry and input ownership; return parents before children."""
    by_id: dict[str, Layer] = {}
    owners: dict[tuple[str, Path], str] = {}
    for layer in layers:
        name = layer["id"]
        if name in by_id:
            raise ValueError(f"duplicate layer id: {name}")
        by_id[name] = layer
        for side in SIDES:
            for source_path in layer[side]:
                source = Path(source_path).resolve()
                if not (source.is_file() if side == "en" else source.is_dir()):
                    raise ValueError(f"layer {name}: missing {side} input {source}")
                key = (side, source)
                if key in owners:
                    raise ValueError(f"ambiguous source {source}: {owners[key]} and {name}")
                owners[key] = name
    if "core" not in by_id or by_id["core"]["parent"] is not None:
        raise ValueError("core must exist and explicitly have no parent")
    out: list[Layer] = []
    visiting: set[str] = set()
    done: set[str] = set()

    def visit(name: str) -> None:
        if name in done:
            return
        if name in visiting:
            raise ValueError(f"layer cycle at {name}")
        if name not in by_id:
            raise ValueError(f"missing parent layer: {name}")
        visiting.add(name)
        parent = by_id[name]["parent"]
        if name != "core" and parent is None:
            raise ValueError(f"layer {name}: only core may have no parent")
        if parent is not None:
            visit(parent)
        visiting.remove(name)
        done.add(name)
        out.append(by_id[name])

    for name in sorted(by_id):
        visit(name)
    return out


def source_files(dirs: Iterable[str]) -> Iterator[SourceFile]:
    """Read source files without losing their location before indexing."""
    seen: set[str] = set()
    for directory in dirs:
        for entry in sorted(Path(directory).rglob("*.json")):
            path = str(entry.resolve())
            if path in seen:
                raise ValueError(f"ambiguous source ownership: {path}")
            seen.add(path)
            yield path, align.read_json(path)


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

    Values are exact unescaped strings. Conflicting parent values or scopes
    cannot be selected by input order, even when one matches the child.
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
