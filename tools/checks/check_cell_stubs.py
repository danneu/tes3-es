#!/usr/bin/env python3
"""Gate: every DELETED interior deletes every live vanilla reference of its cell.

Core holds no DELETED interior since research/2 roadmap C1 (DEC-0634;
empty until roadmap D1 deletes it). Before it, a renamed interior was a
DELETED record of the English name next to a Spanish clone. OpenMW merges every file's record of an interior name and
reads the deleted flag only after the references are in
(apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load), so the English cell
stays empty only if its references are deleted one by one.

A reference is identified by its RefNum, (owner file, refr_index). In a
master every reference with `mast_index` 0 is its own; otherwise, and in a
plugin, `mast_index` is 1-based into that file's own `masters` list. For
every interior name some plugin DELETEs, the union of every plugin's
deleted RefNums must cover every live vanilla RefNum of the cell (missing),
and a deleted reference must name a live vanilla RefNum of the same object
(orphan). Only a plugin that masters the owner can name a RefNum, so an
expansion's reference needs a stub in that expansion's plugin.

It is a check of its own, not part of check_esm_reverts.py: a stub's
deletions are the one world-side exception to "equal the masters", and
its own receipt row names it.

Usage: python3 -m tools.checks.check_cell_stubs [--json] [--layer ID] [plugin-dir ...]
The layer (default: the root layer, tools/layout.py) names the English
masters, their dumps and the plugin directories (its ancestry's). Exit status 1 if anything is missing or orphaned.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

from tools.tree import shared
from tools.tree.english import load as load_english

Record = dict[str, Any]
RefNum = tuple[str, int]


def is_interior(rec: Record) -> bool:
    return "IS_INTERIOR" in str(rec.get("data", {}).get("flags", ""))


def is_deleted(rec: Record) -> bool:
    return "DELETED" in str(rec.get("flags", ""))


def owner(own: str, masters: list[str], ref: Record) -> str:
    mi = int(ref.get("mast_index", 0))
    return own if mi == 0 else masters[mi - 1]


def vanilla(files: list[tuple[str, list[str], list[Record]]]) -> dict[str, dict[RefNum, Record]]:
    """Interior name (folded) -> live references after the masters merge.
    `files` is (own file name, its masters, its records) in load order."""
    cells: dict[str, dict[RefNum, Record]] = {}
    for own, masters, recs in files:
        for rec in recs:
            if rec.get("type") != "Cell" or not is_interior(rec):
                continue
            table = cells.setdefault(str(rec.get("name", "")).lower(), {})
            for ref in rec.get("references", []) or []:
                num = (owner(own, masters, ref), int(ref["refr_index"]))
                if ref.get("deleted"):
                    table.pop(num, None)
                else:
                    table[num] = ref
    return cells


def check(master_files: list[tuple[str, list[str], list[Record]]],
          plugin_files: list[tuple[str, list[str], list[Record]]]) -> tuple[list[str], list[str]]:
    """(missing, orphan) finding lines."""
    van = vanilla(master_files)
    deleted: dict[str, dict[RefNum, tuple[str, Record]]] = {}
    for own, masters, recs in plugin_files:
        for rec in recs:
            if rec.get("type") != "Cell" or not is_interior(rec) or not is_deleted(rec):
                continue
            here = deleted.setdefault(str(rec.get("name", "")).lower(), {})
            for ref in rec.get("references", []) or []:
                if ref.get("deleted"):
                    here[(owner(own, masters, ref), int(ref["refr_index"]))] = (own, ref)
    missing: list[str] = []
    orphan: list[str] = []
    for name, dels in sorted(deleted.items()):
        live = van.get(name, {})
        for num, ref in sorted(live.items()):
            if num not in dels:
                missing.append(f"missing: {name}: {num[0]}#{num[1]} {ref.get('id')} is not deleted"
                               f" (a plugin that masters {num[0]} must delete it)")
        for num, (own, ref) in sorted(dels.items()):
            v = live.get(num)
            if v is None:
                orphan.append(f"orphan: {name}: {own} deletes {num[0]}#{num[1]} {ref.get('id')}, no live vanilla reference")
            elif str(v.get("id", "")).lower() != str(ref.get("id", "")).lower():
                orphan.append(f"orphan: {name}: {own} deletes {num[0]}#{num[1]} as {ref.get('id')}, vanilla has {v.get('id')}")
    return missing, orphan


def load(path: str) -> list[Record]:
    data = shared.parsed(path)  # the loader's parse in a forked check
    return data if isinstance(data, list) else [data]


def header_masters(recs: list[Record]) -> list[str]:
    for rec in recs:
        if rec.get("type") in ("Header", "TES3"):
            return [name for name, _size in (rec.get("masters") or [])]
    return []


def load_masters(dumps: list[tuple[str, str]]) -> list[tuple[str, list[str], list[Record]]]:
    """The English masters in load order, from (master, dump path) pairs."""
    out: list[tuple[str, list[str], list[Record]]] = []
    for m, path in dumps:
        data = load_english(path)
        recs = data if isinstance(data, list) else [data]
        out.append((m + ".esm", header_masters(recs), recs))
    return out


def load_plugin(root: str) -> tuple[str, list[str], list[Record]]:
    masters = header_masters(load(os.path.join(root, "00_Header.json")))
    recs: list[Record] = []
    for dirpath, _dirs, files in os.walk(root):
        for filename in sorted(files):
            if filename.endswith(".json") and "_Cell" in dirpath:
                recs.extend(load(os.path.join(dirpath, filename)))
    return os.path.basename(root) + ".esp", masters, recs


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--json", action="store_true", help='print {"missing": N, "orphan": M}')
    ap.add_argument("--layer", help="the layer (default: the root layer)")
    ap.add_argument("roots", nargs="*")
    args = ap.parse_args(argv[1:])
    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    dumps = [(m, str(layout.english(m))) for m in layout.masters(layer)]
    roots = args.roots or [str(d) for item in layout.ancestry(layer)
                           for d in layout.plugin_dirs(item.id)]
    missing, orphan = check(load_masters(dumps), [load_plugin(r) for r in roots])
    if args.json:
        print(json.dumps({"missing": len(missing), "orphan": len(orphan)}))
    else:
        for line in missing + orphan:
            print(line)
        print(f"cell-stubs: {len(missing)} missing, {len(orphan)} orphan")
    return 1 if missing or orphan else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
