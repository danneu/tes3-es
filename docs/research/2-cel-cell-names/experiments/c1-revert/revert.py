"""The one-shot revert of roadmap C1: core's cells back to their masters' names.

The evidence of research/2/F13 (plan/261112-2155/D2). It restores every cell
value of core's plugins from the master slot `esm-reverts` pairs it with,
then deletes what is left equal to its master: clones, DELETED cells,
interior path grids no master defines, and the Cell, PathGrid, Region and
cell-setting records the restore made no-ops (D3).

It reads the check's own partner choice for each info by wrapping
`info_cells` and `info_diff` while the check runs (AR5). `info_diff` hands
`info_cells` a shallow copy of a split male line, so the partner is captured
in `info_diff` too and the restore writes the original record.

It needs the check as it stood before C1 (core's rename pairs and the
`cell-value` and `cell-rename` categories), so it runs only on a tree at
plan/261112-2155's commit 1 (`git show cb540b27`). Run from the repo root:

    python3 docs/research/2-cel-cell-names/experiments/c1-revert/revert.py . <plugins dir>

`<plugins dir>` is `layers/core/plugins` for the real run or a copy of it;
a copy is read as the real folder for header and master lookups. It
rewrites only the files whose records change and deletes the files left
empty, in tools/tree/split.py's format (indent 2, UTF-8, trailing LF).
"""
from __future__ import annotations

import collections
import json
import os
import sys
from pathlib import Path
from typing import Any

REPO = Path(sys.argv[1]).resolve()
SCR = Path(sys.argv[2]).resolve()
sys.path.insert(0, str(REPO))
os.chdir(REPO)

from tools.checks import cell_refs  # noqa: E402
from tools.checks import check_esm_reverts as R  # noqa: E402
from tools.layout import Tree, tree  # noqa: E402
from tools.tree import cell_table  # noqa: E402

Record = dict[str, Any]
REAL = REPO / "layers/core/plugins"
_plugin_master = Tree.plugin_master


def plugin_master(self: Tree, path: Any) -> str:
    """Reads a copy's file as the real one it copies."""
    p = str(Path(path).resolve())
    if p.startswith(str(SCR)):
        p = str(REAL) + p[len(str(SCR)):]
    return _plugin_master(self, p)


Tree.plugin_master = plugin_master  # type: ignore[method-assign]

layout = tree()
roots = [str(SCR / p.directory) for p in layout.layer("core").plugins]
masters = R.load_masters([(m, str(layout.english(m))) for m in layout.masters("core")])
plugins = [R.load_plugin(r) for r in roots]
plugin_ids = {id(r) for p in plugins for r in p.records}

# --- the check's own partner for each info -----------------------------------
captured: dict[int, tuple[Record, Record]] = {}
conflicts = 0
_info_cells = R.info_cells
_info_diff = R.info_diff


def info_cells(rec, last, cells, tally=None):  # type: ignore[no-untyped-def]
    global conflicts
    if id(last) not in plugin_ids and id(rec) in plugin_ids:
        old = captured.get(id(rec))
        if old is not None and old[1] is not last:
            conflicts += 1
        captured[id(rec)] = (rec, last)
    return _info_cells(rec, last, cells, tally)


def info_diff(rec, last, sex_split, player_split=False, renames=R.NO_RENAMES, tally=None,
              cells=True):  # type: ignore[no-untyped-def]
    # A split male line reaches info_cells as a copy without its PcSex
    # slot; capture the record itself here (the first prototype's miss).
    if cells and id(rec) in plugin_ids and id(last) not in plugin_ids:
        captured[id(rec)] = (rec, last)
    return _info_diff(rec, last, sex_split, player_split, renames, tally, cells)


R.info_cells = info_cells  # type: ignore[assignment]
R.info_diff = info_diff  # type: ignore[assignment]
pairs = R.CellPairs(lambda: R.rename_pairs(
    ((r.english, r.spanish) for r in cell_table.own_rows("core")), masters, plugins))
tally: collections.Counter[str] = collections.Counter()
refit = R.refit_pairs(masters, plugins, roots, str(layout.place("core", "topics")))
findings = R.check(masters, plugins, refit,
                   R.registry_map(str(layout.place("core", "topics"))), tally, pairs)
print("before:", len(findings), "findings;", dict(sorted(tally.items())))
R.info_cells = _info_cells  # type: ignore[assignment]
R.info_diff = _info_diff  # type: ignore[assignment]

stats: collections.Counter[str] = collections.Counter()


def revert_text(ours: str, master: str, what: str) -> str:
    """Each cell slot of `ours` that differs from the master's slot of the
    same order takes the master's slot text verbatim, quotes or bare."""
    def spans(text: str) -> list[tuple[int, Any, str]]:
        out: list[tuple[int, Any, str]] = []
        for n, raw in enumerate(text.split("\n")):
            line = raw.rstrip("\r")
            if cell_refs.FUNC_RE.search(line):
                code = cell_refs.code_part(line)
                out += [(n, s, code) for s in R.cell_spans(code)]
        return out
    if not ours or not cell_refs.FUNC_RE.search(ours):
        return ours
    mine, theirs = spans(ours), spans(master or "")
    if len(mine) != len(theirs):
        stats[f"{what}: slot count differs"] += 1
        return ours
    lines = ours.split("\n")
    # Right to left within a line keeps the earlier offsets valid.
    for (n, s, _c), (_m, t, tcode) in sorted(zip(mine, theirs),
                                             key=lambda x: (x[0][0], -x[0][1].start)):
        if s.value.lower() == t.value.lower():
            continue
        line = lines[n]
        lines[n] = line[:s.start] + tcode[t.start:t.end] + line[s.end:]
        stats[f"{what} slots"] += 1
    return "\n".join(lines)


# --- infos ---------------------------------------------------------------------
for rec, last in captured.values():
    a, b = str(rec.get("speaker_cell") or ""), str(last.get("speaker_cell") or "")
    if a.lower() != b.lower():
        if b:
            rec["speaker_cell"] = last["speaker_cell"]
        else:
            rec.pop("speaker_cell", None)
        stats["info speaker_cell"] += 1
    fs = [f for f in rec.get("filters") or [] if f.get("filter_type") in R.CELL_FILTERS]
    gs = [f for f in last.get("filters") or [] if f.get("filter_type") in R.CELL_FILTERS]
    if len(fs) != len(gs):
        stats["info cell filters: count differs"] += 1
    for f, g in zip(fs, gs):
        if str(f.get("id") or "").lower() != str(g.get("id") or "").lower():
            f["id"] = g.get("id")
            stats["info cell filter"] += 1
    if rec.get("script_text"):
        rec["script_text"] = revert_text(rec["script_text"], last.get("script_text", ""),
                                         "info result")

# --- scripts, NPC travel and AI, Region names, cell settings -------------------
last_of: dict[tuple[str, str], Record] = {}
for m in masters:
    for rec in m.records:
        k = R.record_key(rec)
        if k is not None and not R.is_deleted(rec):
            last_of[k] = rec
for layer in plugins:
    for rec in layer.records:
        k = R.record_key(rec)
        if k is None or R.is_deleted(rec) or k not in last_of:
            continue
        last = last_of[k]
        if k[0] == "Script":
            rec["text"] = revert_text(rec.get("text", ""), last.get("text", ""), "script")
        for listname in ("travel_destinations", "ai_packages"):
            mine, theirs = rec.get(listname) or [], last.get(listname) or []
            if len(mine) == len(theirs):
                for x, y in zip(mine, theirs):
                    if isinstance(x, dict) and isinstance(y, dict) and "cell" in y \
                            and str(x.get("cell", "")).lower() != str(y.get("cell", "")).lower():
                        x["cell"] = y["cell"]
                        stats[f"{listname} cell"] += 1
        for _path, ours, master in R.name_slots(rec, last):
            if ours.lower() != master.lower():
                if k[0] == "Region":
                    rec["name"] = last["name"]
                else:
                    rec["value"]["data"] = last["value"]["data"]
                stats[f"{k[0]} name"] += 1

# --- cells and path grids --------------------------------------------------------
van_refs, van_cell, van_grid = R.vanilla_world(masters)
inside_all = R.interiors(list(masters) + list(plugins))
drop: set[int] = set()
kept: list[str] = []
for layer in plugins:
    for rec in layer.records:
        t = rec.get("type")
        if t == "Cell":
            k = R.cell_key(rec)
            if R.is_deleted(rec):
                drop.add(id(rec))
                stats["drop DELETED cell"] += 1
                continue
            if k not in van_cell:
                if R.is_interior(rec):
                    drop.add(id(rec))
                    stats["drop live interior no master defines"] += 1
                else:
                    stats["exterior no master defines (kept)"] += 1
                continue
            van = van_cell[k]
            if str(rec.get("name") or "") != str(van.get("name") or ""):
                stats["cell name restored " + ("int" if R.is_interior(rec) else "ext")] += 1
                rec["name"] = van.get("name")
            changed = False
            for ref in rec.get("references") or []:
                if int(ref.get("mast_index", 0)) == 0 or ref.get("deleted"):
                    changed = True
                    kept.append(f"{layer.name} {k} own or deleted ref {ref.get('id')}")
                    continue
                num = (R.owner(layer, ref), int(ref["refr_index"]))
                v = van_refs.get(k, {}).get(num)
                if v is None:
                    changed = True
                    kept.append(f"{layer.name} {k} {num} has no master reference")
                    continue
                d, vd = ref.get("destination"), v.get("destination")
                if d and vd and str(d.get("cell") or "") != str(vd.get("cell") or ""):
                    d["cell"] = vd.get("cell")
                    stats["door destination restored"] += 1
                if R.ref_diff(ref, v) \
                        or str(ref.get("id", "")).lower() != str(v.get("id", "")).lower():
                    changed = True
                    kept.append(f"{layer.name} {k} {num} {ref.get('id')} differs: "
                                f"{R.ref_diff(ref, v)[:2]}")
            leaves: list[Any] = []
            skip = {".references", ".type", ".flags"} | (
                {".data.grid"} if R.is_interior(van) else set())
            R.walk("", rec, van, frozenset(skip), leaves)
            if leaves:
                changed = True
                kept.append(f"{layer.name} {k} cell data differs: {leaves[:3]}")
            if changed:
                stats["cell still differs (kept)"] += 1
            else:
                drop.add(id(rec))
                stats["drop cell equal to its master"] += 1
        elif t == "PathGrid":
            k = R.grid_key(rec, inside_all)
            vg = van_grid.get(k)
            if vg is None:
                if k.startswith("int:"):
                    drop.add(id(rec))
                    stats["drop interior grid no master defines"] += 1
                else:
                    stats["exterior grid no master defines (kept)"] += 1
                continue
            if str(rec.get("cell") or "") != str(vg.get("cell") or ""):
                rec["cell"] = vg.get("cell")
                stats["grid cell restored"] += 1
            if R.same({x: y for x, y in rec.items() if x != "type"},
                      {x: y for x, y in vg.items() if x != "type"}):
                drop.add(id(rec))
                stats["drop grid equal to its master"] += 1
            else:
                stats["grid still differs (kept)"] += 1
        elif t in ("Region", "GameSetting") and R.record_key(rec) in last_of:
            if t == "Region" or str(rec.get("id", "")).lower() in R.CELL_GMSTS:
                if R.same({x: y for x, y in rec.items() if not x.startswith("_")},
                          last_of[R.record_key(rec)]):
                    drop.add(id(rec))
                    stats[f"drop {t} equal to its master"] += 1
                else:
                    stats[f"{t} still differs (kept)"] += 1

# --- write -------------------------------------------------------------------------
removed = rewritten = 0
for layer in plugins:
    by_path: dict[str, list[Record]] = {}
    for path, rec in zip(layer.paths, layer.records):
        by_path.setdefault(path, [])
        if id(rec) not in drop:
            by_path[path].append(rec)
    for path, recs in by_path.items():
        if not recs:
            os.remove(path)
            removed += 1
            continue
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        body = recs if isinstance(raw, list) else recs[0]
        text = json.dumps(body, indent=2, ensure_ascii=False) + "\n"
        if text != Path(path).read_text(encoding="utf-8"):
            Path(path).write_text(text, encoding="utf-8")
            rewritten += 1
print("captured info partners:", len(captured), "conflicts:", conflicts)
for key, value in sorted(stats.items()):
    print(f"  {key}: {value}")
print("kept records that still differ:", len(kept))
for line in kept:
    print("   ", line)
print("files rewritten:", rewritten, "files removed:", removed)
