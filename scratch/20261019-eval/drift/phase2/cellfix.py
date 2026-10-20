"""Commit 4 of drift phase 2: cells and path grids take the merged vanilla values.

DECISIONS 348(3). For every live cell record in the plugins:
  - a reference that names a vanilla RefNum (mast_index != 0) takes the
    vanilla reference's fields (destination.cell is text and stays);
  - a renamed interior's clone (the union of every plugin's record of the
    Spanish name) is matched against the English cell's merged vanilla
    references by object id and rounded position; a pair takes the vanilla
    fields, a vanilla reference with no position match takes them from an
    unmatched clone reference of the same id (a moved object), and a clone
    reference left over is removed;
  - cell-level data equals the last master's record of the English cell;
  - a clone's PathGrid equals the English cell's.
Text (cell names, destination.cell) is never touched.

  python3 scratch/20261019-eval/drift/phase2/cellfix.py [--write]
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import sys
from typing import Any

sys.path.insert(0, "scratch/20261019-eval/drift")
from common import MASTERS, PLUGINS, load, same  # noqa: E402

Rec = dict[str, Any]
RefNum = tuple[str, int]
NOFIELD = ("mast_index", "refr_index")


def is_interior(rec: Rec) -> bool:
    return "IS_INTERIOR" in str(rec.get("data", {}).get("flags", ""))


def cell_key(rec: Rec) -> str:
    if is_interior(rec):
        return "int:" + str(rec["name"]).lower()
    return "ext:%d,%d" % tuple(rec["data"]["grid"])


def pos_key(ref: Rec) -> tuple[str, int, int, int]:
    t = ref.get("translation", [0, 0, 0])
    return (str(ref.get("id", "")).lower(), round(t[0]), round(t[1]), round(t[2]))


def vanilla() -> tuple[dict[str, dict[RefNum, Rec]], dict[str, Rec], dict[str, Rec]]:
    refs: dict[str, dict[RefNum, Rec]] = collections.defaultdict(dict)
    cells: dict[str, Rec] = {}
    grids: dict[str, Rec] = {}
    for m in MASTERS:
        recs = load(f"tmp/en/{m}.json")
        mlist = [n for n, _s in (recs[0].get("masters") or [])]
        for rec in recs:
            if rec.get("type") == "Cell":
                k = cell_key(rec)
                cells[k] = rec
                for ref in rec.get("references", []) or []:
                    mi = int(ref.get("mast_index", 0))
                    num = (m + ".esm" if mi == 0 else mlist[mi - 1], int(ref["refr_index"]))
                    if ref.get("deleted"):
                        refs[k].pop(num, None)
                    else:
                        refs[k][num] = ref
            elif rec.get("type") == "PathGrid":
                cell = str(rec.get("cell", ""))
                k = "int:" + cell.lower() if cell else "ext:%d,%d" % tuple(rec["data"]["grid"])
                grids[k] = rec
    return refs, cells, grids


def fix_ref(ours: Rec, van: Rec, log: list[str], where: str) -> None:
    """Make ours carry van's fields, keeping RefNum fields and destination.cell."""
    for k in list(ours):
        if k in NOFIELD or k.startswith("_"):
            continue
        if k not in van:
            log.append(f"{where}\t{ours.get('id')}\t.{k}\t{json.dumps(ours[k])}\t<missing>")
            del ours[k]
    for k, v in van.items():
        if k in NOFIELD:
            continue
        if k == "destination" and isinstance(v, dict) and isinstance(ours.get(k), dict):
            new = dict(v)
            new["cell"] = ours[k].get("cell", v.get("cell"))
            if "cell" not in v:
                new.pop("cell", None)
            if not same(new, ours[k]):
                log.append(f"{where}\t{ours.get('id')}\t.destination\t{json.dumps(ours[k], ensure_ascii=False)}\t{json.dumps(new, ensure_ascii=False)}")
                ours[k] = new
            continue
        if k == "id":
            continue  # same object; case only
        if k not in ours or not same(ours[k], v):
            log.append(f"{where}\t{ours.get('id')}\t.{k}\t{json.dumps(ours.get(k, '<missing>'), ensure_ascii=False)}\t{json.dumps(v, ensure_ascii=False)}")
            ours[k] = v


def fix_cell_data(ours: Rec, van: Rec, log: list[str], where: str) -> None:
    for k, v in van.items():
        if k in ("references", "type", "name", "flags") or k.startswith("_"):
            continue
        if k not in ours or not same(ours[k], v):
            log.append(f"{where}\t<cell>\t.{k}\t{json.dumps(ours.get(k, '<missing>'), ensure_ascii=False)}\t{json.dumps(v, ensure_ascii=False)}")
            ours[k] = v
    for k in list(ours):
        if k not in van and k not in ("references", "type", "name", "flags") and not k.startswith("_"):
            log.append(f"{where}\t<cell>\t.{k}\t{json.dumps(ours[k], ensure_ascii=False)}\t<missing>")
            del ours[k]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    van_refs, van_cell, van_grid = vanilla()
    files: dict[str, list[Rec]] = {}
    pm: dict[str, list[str]] = {}
    live: list[tuple[str, str, Rec]] = []   # plugin, path, cell record
    stubs: set[str] = set()
    grids: dict[str, list[Rec]] = collections.defaultdict(list)
    for plugin in PLUGINS:
        pm[plugin] = [n for n, _s in load(f"src/{plugin}/00_Header.json")[0]["masters"]]
        for path in sorted(glob.glob(f"src/{plugin}/*_Cell/*.json")):
            files[path] = load(path)
            for rec in files[path]:
                if rec.get("type") == "PathGrid":
                    cell = str(rec.get("cell", ""))
                    k = "int:" + cell.lower() if cell else "ext:%d,%d" % tuple(rec["data"]["grid"])
                    grids[k].append(rec)
                elif rec.get("type") == "Cell":
                    if "DELETED" in str(rec.get("flags", "")):
                        stubs.add(cell_key(rec))
                    else:
                        live.append((plugin, path, rec))
    log: list[str] = []
    dirty: set[str] = set()

    def mark(path: str, before: int) -> None:
        if len(log) != before:
            dirty.add(path)

    # 1. references naming a vanilla RefNum, and cell-level data of same-key records
    for plugin, path, rec in live:
        k = cell_key(rec)
        before = len(log)
        for ref in rec.get("references", []) or []:
            mi = int(ref.get("mast_index", 0))
            if mi == 0 or ref.get("deleted"):
                continue
            num = (pm[plugin][mi - 1], int(ref["refr_index"]))
            v = van_refs.get(k, {}).get(num)
            if v is None:
                log.append(f"ORPHAN {plugin}\t{k}\t{num}\t{ref.get('id')}")
                continue
            fix_ref(ref, v, log, f"{plugin}\t{k}\t{num[0]}#{num[1]}")
        if k in van_cell:
            fix_cell_data(rec, van_cell[k], log, f"{plugin}\t{k}")
        mark(path, before)

    # 2. clones
    by_name: dict[str, list[tuple[str, str, Rec]]] = collections.defaultdict(list)
    for plugin, path, rec in live:
        if is_interior(rec):
            by_name[cell_key(rec)].append((plugin, path, rec))
    pos_index: dict[tuple[str, int, int, int], set[str]] = collections.defaultdict(set)
    for name, entries in by_name.items():
        if name in stubs:
            continue
        for _p, _path, rec in entries:
            for ref in rec.get("references", []) or []:
                if int(ref.get("mast_index", 0)) == 0 and not ref.get("deleted"):
                    pos_index[pos_key(ref)].add(name)
    for k in sorted(stubs):
        vrefs = van_refs.get(k, {})
        if not vrefs:
            continue
        votes: collections.Counter[str] = collections.Counter()
        for ref in vrefs.values():
            for name in pos_index.get(pos_key(ref), set()):
                votes[name] += 1
        if not votes:
            log.append(f"NOCLONE\t{k}")
            continue
        cname = votes.most_common(1)[0][0]
        where = f"{k} -> {cname}"
        own: list[tuple[str, Rec, Rec]] = []  # path, cell record, ref
        for _p, path, rec in by_name[cname]:
            for ref in rec.get("references", []) or []:
                if int(ref.get("mast_index", 0)) == 0 and not ref.get("deleted"):
                    own.append((path, rec, ref))
        free: dict[tuple[str, int, int, int], list[int]] = collections.defaultdict(list)
        for i, (_path, _rec, ref) in enumerate(own):
            free[pos_key(ref)].append(i)
        used: set[int] = set()
        missing: list[tuple[RefNum, Rec]] = []
        for num, v in sorted(vrefs.items()):
            cands = [i for i in free.get(pos_key(v), []) if i not in used]
            if not cands:
                missing.append((num, v))
                continue
            i = cands[0]
            used.add(i)
            before = len(log)
            fix_ref(own[i][2], v, log, f"{where}\t{num[0]}#{num[1]}")
            mark(own[i][0], before)
        for num, v in missing:
            same_id = [i for i, (_pa, _r, ref) in enumerate(own)
                       if i not in used and str(ref.get("id", "")).lower() == str(v.get("id", "")).lower()]
            if not same_id:
                log.append(f"MISSING\t{where}\t{num}\t{v.get('id')}")
                continue
            i = min(same_id, key=lambda j: sum((a - b) ** 2 for a, b in zip(own[j][2]["translation"], v["translation"])))
            used.add(i)
            before = len(log)
            fix_ref(own[i][2], v, log, f"{where}\t{num[0]}#{num[1]} moved")
            mark(own[i][0], before)
        for i, (path, rec, ref) in enumerate(own):
            if i in used:
                continue
            log.append(f"{where}\tREMOVED\t{ref.get('id')}\t#{ref.get('refr_index')}\t{ref.get('translation')}")
            rec["references"] = [r for r in rec["references"] if r is not ref]
            dirty.add(path)
        # cell data
        for _p, path, rec in by_name[cname]:
            before = len(log)
            fix_cell_data(rec, van_cell[k], log, f"{where}")
            mark(path, before)
        # path grid
        vg = van_grid.get(k)
        for g in grids.get(cname, []):
            if vg is None:
                log.append(f"GRID-NOVANILLA\t{where}")
                continue
            a = {x: y for x, y in g.items() if x not in ("cell", "type") and not x.startswith("_")}
            b = {x: y for x, y in vg.items() if x not in ("cell", "type") and not x.startswith("_")}
            if not same(a, b):
                log.append(f"{where}\t<pathgrid>\t{len(g.get('points', []))} points -> {len(vg.get('points', []))}")
                for x in list(g):
                    if x not in ("cell", "type") and not x.startswith("_"):
                        del g[x]
                g.update(b)
                for path, recs in files.items():
                    if any(r is g for r in recs):
                        dirty.add(path)
        if vg is not None and not grids.get(cname):
            log.append(f"GRID-MISSING\t{where}")
    # 3. path grids of same-key cells (exteriors, unrenamed interiors)
    for k, gs in grids.items():
        if k in van_grid:
            for g in gs:
                a = {x: y for x, y in g.items() if x not in ("cell", "type") and not x.startswith("_")}
                b = {x: y for x, y in van_grid[k].items() if x not in ("cell", "type") and not x.startswith("_")}
                if not same(a, b):
                    log.append(f"GRID-OVERRIDE\t{k}")
    for line in log:
        print(line)
    print(len(log), "changes in", len(dirty), "files")
    if args.write:
        for path in sorted(dirty):
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(files[path], handle, indent=2, ensure_ascii=False)
                handle.write("\n")


if __name__ == "__main__":
    main()
