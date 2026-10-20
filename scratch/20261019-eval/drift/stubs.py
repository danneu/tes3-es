"""DELETED interior cell stubs against the vanilla references, by RefNum (owner file, refr_index).

A vanilla reference is owned by the master that places it (in tmp/en every
reference has mast_index 0, its own file). A plugin reference's mast_index
is 1-based into that plugin's own master list (00_Header.json). A stub
empties a vanilla reference only with a deleted reference of the same
RefNum, and only a plugin that masters the owner can name it (DECISIONS 203).

Writes:
  stubs.tsv          one row per stub cell: plugin, cell, vanilla, deleted, missing, unreachable
  stub-missing.tsv   one row per missing reference: plugin to edit, cell, owner, refr_index, object id,
                     and the exact reference object the repair appends
  stub-extra.tsv     deleted references in a stub that match no vanilla reference
Usage: python3 scratch/20261019-eval/drift/stubs.py
"""
from __future__ import annotations

import collections
import glob
import json
import sys
from typing import Any

sys.path.insert(0, "scratch/20261019-eval/drift")
from common import HEAD, MASTERS, PLUGINS, load  # noqa: E402

Ref = dict[str, Any]
RefNum = tuple[str, int]
OUT = "scratch/20261019-eval/drift"


def is_interior(rec: dict[str, Any]) -> bool:
    return "IS_INTERIOR" in str(rec.get("data", {}).get("flags", ""))


def vanilla() -> dict[str, dict[RefNum, Ref]]:
    """Interior name (folded) -> live vanilla references after the three masters merge."""
    cells: dict[str, dict[RefNum, Ref]] = collections.defaultdict(dict)
    for m in MASTERS:
        own = m + ".esm"
        masters = [name for name, _size in (load(f"tmp/en/{m}.json")[0].get("masters") or [])]
        for rec in load(f"tmp/en/{m}.json"):
            if rec.get("type") != "Cell" or not is_interior(rec):
                continue
            table = cells[str(rec["name"]).lower()]
            for ref in rec.get("references", []) or []:
                mi = int(ref.get("mast_index", 0))
                owner = own if mi == 0 else masters[mi - 1]
                num = (owner, int(ref["refr_index"]))
                if ref.get("deleted"):
                    table.pop(num, None)
                else:
                    table[num] = ref
    return cells


def plugin_masters(plugin: str) -> list[str]:
    return [name for name, _size in load(f"{HEAD}/{plugin}/00_Header.json")[0]["masters"]]


def repair_ref(ref: Ref, mast_index: int) -> Ref:
    """The deleted reference DECISIONS 203(1) appends: the vanilla object, position and
    rotation zeroed, mast_index remapped, deleted true."""
    out = {k: v for k, v in ref.items() if not k.startswith("_")}
    out["mast_index"] = mast_index
    out["translation"] = [0.0, 0.0, 0.0]
    out["rotation"] = [0.0, 0.0, 0.0]
    out["deleted"] = True
    return out


def main() -> None:
    van = vanilla()
    stubs: dict[str, list[tuple[str, str, set[RefNum]]]] = collections.defaultdict(list)
    deleted_by: dict[str, set[RefNum]] = collections.defaultdict(set)
    extra_rows: list[str] = []
    for plugin in PLUGINS:
        pm = plugin_masters(plugin)
        for path in sorted(glob.glob(f"{HEAD}/{plugin}/*_Cell/*.json")):
            for rec in load(path):
                if rec.get("type") != "Cell" or not is_interior(rec) or "DELETED" not in str(rec.get("flags", "")):
                    continue
                name = str(rec["name"]).lower()
                dels: set[RefNum] = set()
                for ref in rec.get("references", []) or []:
                    if not ref.get("deleted"):
                        continue
                    mi = int(ref.get("mast_index", 0))
                    owner = plugin + ".esp" if mi == 0 else pm[mi - 1]
                    num = (owner, int(ref["refr_index"]))
                    dels.add(num)
                    v = van.get(name, {}).get(num)
                    if v is None or str(v.get("id", "")).lower() != str(ref.get("id", "")).lower():
                        extra_rows.append("\t".join([plugin, rec["name"], owner, str(num[1]), str(ref.get("id")),
                                                     "no vanilla ref" if v is None else f"vanilla id {v.get('id')}"]))
                stubs[name].append((plugin, path.split("src/", 1)[1], dels))
                deleted_by[name] |= dels

    summary: list[str] = ["plugin\tcell\tfile\tvanilla\tdeleted\tmissing\tmissing_unreachable_here"]
    missing_rows: list[str] = ["plugin_to_edit\tcell\towner\trefr_index\tobject\tpersistent\trepair_ref_json"]
    short = 0
    for name, entries in sorted(stubs.items()):
        live = {num: ref for num, ref in van.get(name, {}).items() if num not in deleted_by[name]}
        for plugin, path, dels in entries:
            pm = plugin_masters(plugin)
            here = [n for n in live if n[0] in pm]
            gone = [n for n in live if n[0] not in pm]
            summary.append("\t".join([plugin, name, path, str(len(van.get(name, {}))), str(len(dels)),
                                      str(len(here)), str(len(gone))]))
        if live:
            short += 1
            first_plugin = entries[0][0]
            for num, ref in sorted(live.items()):
                # the plugin that can delete it: one of the stub's plugins that masters the owner,
                # else the Spanish plugin of that owner
                target = next((p for p, _f, _d in entries if num[0] in plugin_masters(p)), None)
                if target is None:
                    plugin_of = {"Morrowind.esm": "Espanol - Morrowind", "Tribunal.esm": "Espanol - Tribunal",
                                 "Bloodmoon.esm": "Espanol - Bloodmoon"}[num[0]]
                    mi = plugin_masters(plugin_of).index(num[0]) + 1
                    target = plugin_of + " (new stub needed)"
                else:
                    mi = plugin_masters(target).index(num[0]) + 1
                missing_rows.append("\t".join([target, name, num[0], str(num[1]), str(ref.get("id")),
                                               str(not ref.get("temporary", True)),
                                               json.dumps(repair_ref(ref, mi), ensure_ascii=False)]))
            del first_plugin
    with open(f"{OUT}/stubs.tsv", "w", encoding="utf-8") as handle:
        handle.write("\n".join(summary) + "\n")
    with open(f"{OUT}/stub-missing.tsv", "w", encoding="utf-8") as handle:
        handle.write("\n".join(missing_rows) + "\n")
    with open(f"{OUT}/stub-extra.tsv", "w", encoding="utf-8") as handle:
        handle.write("plugin\tcell\towner\trefr_index\tid\tproblem\n" + "\n".join(extra_rows) + "\n")
    print(f"{len(stubs)} stub cells, {short} short of vanilla, {len(missing_rows) - 1} missing refs, "
          f"{len(extra_rows)} deleted refs matching no vanilla ref")


if __name__ == "__main__":
    main()
