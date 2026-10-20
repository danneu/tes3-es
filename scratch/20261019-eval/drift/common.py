"""Shared loading for the drift analysis (scratch, phase 1).

Run every script from the repo root.
"""
from __future__ import annotations

import glob
import json
import os
from typing import Any, Iterator

Record = dict[str, Any]
Key = tuple[str, str]

MASTERS: list[str] = ["Morrowind", "Tribunal", "Bloodmoon"]
PLUGINS: list[str] = ["Espanol - Morrowind", "Espanol - Tribunal", "Espanol - Bloodmoon"]
# The master each plugin's record would replace at runtime, the last-loaded ESM
# (DECISIONS 200: every override starts from the last expansion shape).
WORLD_TYPES: frozenset[str] = frozenset({"Cell", "PathGrid", "Landscape"})
DIALOGUE_TYPES: frozenset[str] = frozenset({"Dialogue", "DialogueInfo"})


def load(path: str) -> list[Record]:
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    return data if isinstance(data, list) else [data]


def is_deleted(rec: Record) -> bool:
    flags = rec.get("flags")
    return (isinstance(flags, str) and "DELETED" in flags) or bool(rec.get("deleted"))


def key_of(rec: Record) -> Key | None:
    rtype = rec.get("type")
    if not isinstance(rtype, str) or rtype in {"Header", "TES3"}:
        return None
    if rtype == "Skill":
        return (rtype, str(rec.get("skill_id")))
    if rtype == "MagicEffect":
        return (rtype, str(rec.get("effect_id")))
    if rtype == "Cell":
        if "IS_INTERIOR" in str(rec.get("data", {}).get("flags", "")):
            return (rtype, "int:" + str(rec.get("name", "")).lower())
        return (rtype, "ext:%d,%d" % tuple(rec.get("data", {}).get("grid", [0, 0])))
    if rtype == "Landscape":
        return (rtype, "%d,%d" % tuple(rec.get("grid", [0, 0])))
    if rtype == "PathGrid":
        cell = str(rec.get("cell", ""))
        grid = rec.get("data", {}).get("grid", [0, 0])
        return (rtype, cell.lower() if cell else "ext:%d,%d" % tuple(grid))
    ident = rec.get("id")
    return (rtype, str(ident).lower())


def strip(rec: Record) -> Record:
    return {k: v for k, v in rec.items() if not k.startswith("_")}


HEAD = os.environ.get("DRIFT_BASE", "scratch/20261019-eval/drift/head/src")  # phase 2 sets DRIFT_BASE=src
INIT = "scratch/20261019-eval/drift/init/src"  # git archive 58e569ca src (upstream import)


def plugin_records(plugin: str, base: str = HEAD) -> Iterator[tuple[str, Record]]:
    root = f"{base}/{plugin}"
    for path in sorted(glob.glob(f"{root}/*.json") + glob.glob(f"{root}/*/*.json")):
        if os.path.basename(path) == "00_Header.json":
            continue
        for rec in load(path):
            yield path, rec


def master_tables() -> list[dict[Key, Record]]:
    """One table per master, deleted records left out, ids case-folded."""
    tables: list[dict[Key, Record]] = []
    for name in MASTERS:
        table: dict[Key, Record] = {}
        for rec in load(f"tmp/en/{name}.json"):
            key = key_of(rec)
            if key is not None and not is_deleted(rec):
                table[key] = strip(rec)
        tables.append(table)
    return tables


def last_master(tables: list[dict[Key, Record]], key: Key) -> tuple[int, Record] | None:
    for index in range(len(tables) - 1, -1, -1):
        if key in tables[index]:
            return index, tables[index][key]
    return None


def same(a: Any, b: Any) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= 1e-3 * max(1.0, abs(a), abs(b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= 1e-3 * max(1.0, abs(float(a)), abs(float(b)))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return bool(a == b)


def walk(path: str, ours: Any, last: Any, out: list[tuple[str, Any, Any]]) -> None:
    """Every leaf where ours differs from last. A list of different length is one leaf."""
    if same(ours, last):
        return
    if isinstance(ours, dict) and isinstance(last, dict):
        for k in sorted(set(ours) | set(last)):
            walk(f"{path}.{k}", ours.get(k, "<missing>"), last.get(k, "<missing>"), out)
        return
    if isinstance(ours, list) and isinstance(last, list) and len(ours) == len(last) \
            and all(not isinstance(x, (dict, list)) for x in ours + last):
        out.append((path, ours, last))
        return
    if isinstance(ours, list) and isinstance(last, list) and len(ours) == len(last):
        for x, y in zip(ours, last):
            walk(f"{path}[]", x, y, out)
        return
    out.append((path, ours, last))
