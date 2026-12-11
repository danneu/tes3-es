"""Read alignment rows without losing topic, layer, or source identity."""

import csv
import json
import os
from collections.abc import Iterable, Iterator
from os import PathLike
from typing import NotRequired, TextIO, TypedDict

from tools.layout import SNAPSHOTS


class AlignedRow(TypedDict):
    type: str
    id: str
    field: str
    en: str
    es: str
    match: str
    topic: str
    layer: str
    scope: str
    en_sources: list[str]
    es_sources: list[str]
    # The English the line's recording says where its record says otherwise
    # (tools/tree/said.py); empty or absent elsewhere.
    said: NotRequired[str]


def said_english(row: AlignedRow) -> str:
    """The English a row translates: its recording's words where the `said`
    table declares them, else the master's text. Translation checks read
    this; structural ones keep `en`."""
    return row.get("said") or row["en"]


ESCAPES = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\"}


def unescape(text: str) -> str:
    """A text as its record holds it: undo tools/tree/align.py#esc, which
    writes a line break, tab or backslash into the table as two characters."""
    if "\\" not in text:
        return text
    out, i = [], 0
    while i < len(text):
        if text[i] == "\\" and i + 1 < len(text):
            out.append(ESCAPES.get(text[i + 1], text[i:i + 2]))
            i += 2
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


FieldIdentity = tuple[str, str, str, str, str, str]


def portable(source: str, root: str) -> str:
    """A source path as the table keeps it: relative to the tree's root
    when inside it. A check run aligns in its own copy of the tree
    (tools/checks/runner.py#snapshot), so a table that named the copy
    would differ from run to run, and every record of what a check read
    from it would go stale in the next run (TOOL-0797)."""
    # A check tree first: it may lie inside `root` (the checkout's tmp).
    inside = in_check_tree(source)
    if inside is not None:
        return inside
    prefix = root.rstrip(os.sep) + os.sep
    return source[len(prefix):] if source.startswith(prefix) else source


def in_check_tree(source: str) -> str | None:
    """An absolute path inside a check run's copy of a tree (SNAPSHOTS), as
    a path relative to that copy's root; None for any other path. A table
    written before TOOL-0797 names its sources so, and the copy is the
    same tree, so the rest of the path names the same file in any tree."""
    marker = os.sep + SNAPSHOTS.replace("/", os.sep) + os.sep
    at = source.rfind(marker)
    if not os.path.isabs(source) or at < 0:
        return None
    _layer, sep, rest = source[at + len(marker):].partition(os.sep)
    return rest if sep and rest else None


def located(source: str, root: str) -> str:
    """A source path the table keeps (`portable`) as a path in the tree at
    `root`: the path the alignment read there."""
    if os.path.isabs(source):
        inside = in_check_tree(source)
        return source if inside is None else os.path.join(root, inside)
    return os.path.join(root, source)


def needs_root(source: str) -> bool:
    """Whether `located` reads the tree's root for this source."""
    return not os.path.isabs(source) or in_check_tree(source) is not None


def tree_root() -> str:
    from tools.layout import tree  # noqa: E402
    return str(tree().root)


def read_aligned(path: str | PathLike[str], core_only: bool = False) -> Iterator[AlignedRow]:
    with open(path, encoding="utf-8", newline="") as stream:
        yield from parse_aligned(stream, str(path), core_only)


def parse_aligned(stream: TextIO, path: str = "alignment snapshot",
                  core_only: bool = False) -> Iterator[AlignedRow]:
    root: str | None = None  # the tree's, once a row needs it (`located`)
    for number, raw in enumerate(csv.DictReader(
            stream, delimiter="\t", quoting=csv.QUOTE_NONE), 2):
        if any(not isinstance(raw.get(key), str) for key in
               ("type", "id", "field", "en", "es")):
            raise ValueError(f"{path}:{number}: missing aligned columns")
        scoped = "layer" in raw or "scope" in raw
        if scoped and (not raw.get("layer") or not raw.get("scope")):
            raise ValueError(f"{path}:{number}: missing layer or scope")
        row: AlignedRow = {
            "type": raw["type"], "id": raw["id"], "field": raw["field"],
            "en": raw["en"], "es": raw["es"], "match": raw.get("match", ""),
            "topic": raw.get("topic", ""), "layer": raw.get("layer", "core"),
            "scope": raw.get("scope", "core"), "en_sources": [], "es_sources": [],
        }
        if raw.get("said"):
            row["said"] = raw["said"]
        if core_only and (row["layer"] != "core" or row["scope"] != "core"):
            raise ValueError(f"{path}:{number}: non-core layer/scope requires "
                             "a scoped consumer")
        def sources_for(field: str) -> list[str]:
            try:
                sources = json.loads(raw[field]) if raw.get(field) else []
            except (TypeError, ValueError) as error:
                raise ValueError(f"{path}:{number}: invalid {field}") from error
            if not isinstance(sources, list) or any(
                    not isinstance(source, str) or not source for source in sources):
                raise ValueError(f"{path}:{number}: invalid {field}")
            return sources

        row["en_sources"] = sources_for("en_sources")
        row["es_sources"] = sources_for("es_sources")
        if any(needs_root(s) for s in row["es_sources"]):
            if root is None:
                root = tree_root()
            row["es_sources"] = [located(s, root) for s in row["es_sources"]]
        yield row


def identity(row: AlignedRow) -> FieldIdentity:
    return (row["type"], row["id"].lower(), row["field"],
            row.get("topic", "").lower(), row.get("layer", "core"),
            row.get("scope", "core"))


def require_unique(rows: Iterable[AlignedRow]) -> list[AlignedRow]:
    """Reject conflicting field values; identical plugin copies are safe."""
    rows = list(rows)
    seen: dict[FieldIdentity, tuple[str, str]] = {}
    for row in rows:
        key = identity(row)
        value = (row["en"], row["es"])
        if key in seen and seen[key] != value:
            raise ValueError(f"ambiguous aligned field {key}: conflicting copies")
        seen[key] = value
    return rows
