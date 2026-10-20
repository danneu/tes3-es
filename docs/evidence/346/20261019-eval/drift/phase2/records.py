"""Commit 3 of drift phase 2: every non-text field of a record takes its last master's value.

DECISIONS 348(3). Covers every type but the world (Cell, PathGrid, Landscape),
dialogue and Script (commit 6). Text paths are kept as they are. A record no
master defines is reported; `--drop-new` deletes those of the types given.

  python3 scratch/20261019-eval/drift/phase2/records.py            # dry run, prints every change
  python3 scratch/20261019-eval/drift/phase2/records.py --write [--drop-new Bodypart]
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import sys
from typing import Any

sys.path.insert(0, "scratch/20261019-eval/drift")
from common import (DIALOGUE_TYPES, MASTERS, PLUGINS, WORLD_TYPES, is_deleted,  # noqa: E402
                    key_of, last_master, master_tables, same)

TEXT: frozenset[str] = frozenset({
    ".name", ".description", ".text", ".rank_names",
    ".ai_packages[].cell", ".travel_destinations[].cell",
})
SKIP: frozenset[str] = frozenset({"Script"})
Change = tuple[str, Any, Any]


def restore(path: str, ours: Any, last: Any, changes: list[Change]) -> Any:
    if path in TEXT:
        return ours
    if same(ours, last):
        return ours
    if isinstance(ours, dict) and isinstance(last, dict):
        out: dict[str, Any] = {}
        for k in ours:
            if k.startswith("_"):
                out[k] = ours[k]  # project notes, stripped at build
            elif k in last:
                out[k] = restore(f"{path}.{k}", ours[k], last[k], changes)
            else:
                changes.append((f"{path}.{k}", ours[k], "<missing>"))
        for k in last:
            if k not in ours:
                out[k] = last[k]
                changes.append((f"{path}.{k}", "<missing>", last[k]))
        return out
    if isinstance(ours, list) and isinstance(last, list) and len(ours) == len(last) \
            and any(isinstance(x, dict) for x in ours + last):
        return [restore(f"{path}[]", a, b, changes) for a, b in zip(ours, last)]
    if isinstance(ours, list) and isinstance(last, list):
        # whole-list replacement: no text may ride inside
        for item in last:
            if isinstance(item, dict) and any(k in item and item[k] for k in ("cell", "name", "text")):
                raise SystemExit(f"text inside a replaced list at {path}: {item}")
    changes.append((path, ours, last))
    return last


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--drop-new", nargs="*", default=[])
    args = ap.parse_args()
    tables = master_tables()
    tally: collections.Counter[tuple[str, str]] = collections.Counter()
    for plugin in PLUGINS:
        for path in sorted(glob.glob(f"src/{plugin}/*.json")):
            if os.path.basename(path) == "00_Header.json":
                continue
            with open(path, encoding="utf-8") as handle:
                recs: list[dict[str, Any]] = json.load(handle)
            out: list[dict[str, Any]] = []
            dirty = False
            for rec in recs:
                key = key_of(rec)
                if key is None or key[0] in WORLD_TYPES or key[0] in DIALOGUE_TYPES or key[0] in SKIP \
                        or is_deleted(rec):
                    out.append(rec)
                    continue
                if key[0] == "GameSetting":
                    gid = str(rec.get("id", ""))
                    if isinstance(rec.get("value", {}).get("data"), str) and not gid.endswith("ID"):
                        found = last_master(tables, key)
                        if found and found[1].get("value", {}).get("type") != rec["value"].get("type"):
                            print("GMST TYPE", gid)
                        out.append(rec)
                        continue
                found = last_master(tables, key)
                if found is None:
                    print("NEW", plugin, key)
                    if key[0] in args.drop_new:
                        dirty = True
                        tally[(key[0], "<dropped record>")] += 1
                        continue
                    out.append(rec)
                    continue
                changes: list[Change] = []
                new = restore("", rec, found[1], changes)
                for p, a, b in changes:
                    print(plugin, key[0], rec.get("id", key[1]), p, json.dumps(a, ensure_ascii=False)[:160],
                          "->", json.dumps(b, ensure_ascii=False)[:160], sep="\t")
                    tally[(key[0], p)] += 1
                if changes:
                    dirty = True
                out.append(new)
            if dirty and args.write:
                with open(path, "w", encoding="utf-8") as handle:
                    json.dump(out, handle, indent=2, ensure_ascii=False)
                    handle.write("\n")
    for (t, p), n in sorted(tally.items()):
        print("TALLY", t, p, n, sep="\t")
    print("MASTERS", MASTERS)


if __name__ == "__main__":
    main()
