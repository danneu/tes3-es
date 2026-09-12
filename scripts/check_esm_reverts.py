#!/usr/bin/env python3
"""Report records in src/ that revert an expansion patch to an earlier ESM's value.

Morrowind.esm, Tribunal.esm and Bloodmoon.esm are loaded in that order, and an
ESP always loads after every ESM.  So whenever our plugin re-declares a base
record that Tribunal or Bloodmoon later patched, it silently undoes the patch.
A "revert" here is a field (or sub-field) where our value differs from the
last-loaded ESM's and matches an earlier ESM's -- that is, where we carry the
pre-expansion shape.  Text fields are compared too, but only through the same
rule, so a Spanish translation (which matches neither) never registers.

Usage: python3 scripts/check_esm_reverts.py [--json] [src-layer ...]
Exit status 1 if any revert is left.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

EN_DIR = "tmp/en"
MASTERS: list[str] = ["Morrowind.json", "Tribunal.json", "Bloodmoon.json"]
DEFAULT_ROOTS: list[str] = [
    "src/Espanol - Morrowind",
    "src/Espanol - Tribunal",
    "src/Espanol - Bloodmoon",
]
# Cells and path grids merge additively per plugin rather than replacing the
# master's list, so a field-by-field diff of them is meaningless here.
SKIP_TYPES: frozenset[str] = frozenset({"Dialogue", "DialogueInfo", "Header",
                                        "TES3", "Cell", "PathGrid", "Landscape"})

Key = tuple[Any, ...]
Record = dict[str, Any]


def key_of(rec: Record) -> Key | None:
    rtype = rec.get("type")
    if not isinstance(rtype, str) or rtype in SKIP_TYPES:
        return None
    if rtype == "Skill":
        return (rtype, rec.get("skill_id"))
    if rtype == "MagicEffect":
        return (rtype, rec.get("effect_id"))
    return (rtype, rec.get("id"))


def is_deleted(rec: Record) -> bool:
    flags = rec.get("flags")
    return (isinstance(flags, str) and "DELETED" in flags) or bool(rec.get("deleted"))


def strip(rec: Record) -> Record:
    return {k: v for k, v in rec.items() if not k.startswith("_")}


def load(path: str) -> list[Record]:
    with open(path, encoding="utf-8") as handle:
        data: list[Record] = json.load(handle)
    return data


def same(a: Any, b: Any) -> bool:
    """Equality that tolerates the float rounding tes3conv round-trips introduce."""
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= 1e-3 * max(1.0, abs(a), abs(b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return bool(a == b)


def compare(path: str, ours: Any, last: Any, earlier: list[Any],
            out: list[tuple[str, Any, Any]]) -> None:
    """Walk a field, recording every leaf where ours reverts to an earlier value."""
    if same(ours, last):
        return
    if isinstance(ours, dict) and isinstance(last, dict) and ours.keys() == last.keys():
        for sub in ours:
            subearlier = [e[sub] for e in earlier
                          if isinstance(e, dict) and sub in e]
            compare(f"{path}.{sub}", ours[sub], last[sub], subearlier, out)
        return
    if any(same(ours, e) for e in earlier):
        out.append((path, ours, last))


def masters() -> list[dict[Key, Record]]:
    maps: list[dict[Key, Record]] = []
    for name in MASTERS:
        table: dict[Key, Record] = {}
        for rec in load(os.path.join(EN_DIR, name)):
            key = key_of(rec)
            if key is not None and not is_deleted(rec):
                table[key] = strip(rec)
        maps.append(table)
    return maps


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true',
                         help='print {"reverts": N} instead of the prose summary')
    parser.add_argument('roots', nargs='*', default=DEFAULT_ROOTS)
    args = parser.parse_args(argv[1:])
    roots = args.roots
    maps = masters()
    multi: dict[Key, list[int]] = {}
    for index, table in enumerate(maps):
        for key in table:
            multi.setdefault(key, []).append(index)
    multi = {k: v for k, v in multi.items() if len(v) > 1}

    findings: list[dict[str, Any]] = []
    for root in roots:
        for dirpath, _dirs, files in os.walk(root):
            for filename in sorted(files):
                if not filename.endswith(".json"):
                    continue
                filepath = os.path.join(dirpath, filename)
                for rec in load(filepath):
                    if is_deleted(rec):
                        continue
                    key = key_of(rec)
                    if key is None or key not in multi:
                        continue
                    indexes = multi[key]
                    last = maps[indexes[-1]][key]
                    earlier = [maps[i][key] for i in indexes[:-1]]
                    ours = strip(rec)
                    for field, last_value in last.items():
                        if field not in ours:
                            continue
                        leaves: list[tuple[str, Any, Any]] = []
                        compare(field, ours[field], last_value,
                                [e[field] for e in earlier if field in e], leaves)
                        for fieldpath, ourv, lastv in leaves:
                            findings.append({
                                "file": filepath, "type": key[0], "id": key[1],
                                "field": fieldpath, "ours": ourv, "last": lastv,
                                "patched_by": MASTERS[indexes[-1]],
                            })

    if args.json:
        print(json.dumps({"reverts": len(findings)}))
    else:
        for finding in findings:
            print("{type} {id}: {field}\n  ours {ours!r}\n  {patched_by} {last!r}"
                  .format(**finding))
        print(f"{len(findings)} reverts in {', '.join(roots)}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
