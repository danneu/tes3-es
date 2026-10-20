"""Commit 6 of drift phase 2: Script logic equals the last master (owner call F1).

DECISIONS 348(3) and 200(4). Each plugin Script whose logic (comments
dropped, literals masked) differs from its last master takes the master's
lines, keeping our line wherever its logic matches (our literals ride on
it); header variable counts and the variable list follow the master,
bytecode is not touched (OpenMW compiles the source). A Script no master
defines and no record names is removed.

  python3 scratch/20261019-eval/drift/phase2/scriptfix.py [--write]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from typing import Any

sys.path.insert(0, "scratch/20261019-eval/drift")
sys.path.insert(0, "scratch/20261019-eval/drift/phase2")
from common import PLUGINS, key_of, last_master, master_tables  # noqa: E402
from dialogfix import logic, merge_script, topic_names  # noqa: E402

HEADER_KEEP = ("bytecode_length",)


def referenced(script_id: str) -> list[str]:
    """Plugin records outside Script that name the script."""
    out: list[str] = []
    low = script_id.lower()
    for plugin in PLUGINS:
        for path in glob.glob(f"src/{plugin}/*.json") + glob.glob(f"src/{plugin}/*/*.json"):
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            if low in text.lower():
                for rec in json.loads(text):
                    if rec.get("type") != "Script" and low in json.dumps(rec).lower():
                        out.append(f"{path} {rec.get('type')} {rec.get('id')}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    tables = master_tables()
    _es_to_en, en_to_es = topic_names()
    for plugin in PLUGINS:
        for path in sorted(glob.glob(f"src/{plugin}/*_Script.json")):
            with open(path, encoding="utf-8") as handle:
                recs: list[dict[str, Any]] = json.load(handle)
            out: list[dict[str, Any]] = []
            dirty = False
            for rec in recs:
                key = key_of(rec)
                assert key is not None
                found = last_master(tables, key)
                if found is None:
                    refs = referenced(str(rec["id"]))
                    print("NEW", plugin, rec["id"], "referenced by:", refs or "nothing")
                    if not refs:
                        dirty = True
                        continue
                    out.append(rec)
                    continue
                last = found[1]
                if logic(rec.get("text", "")) == logic(last.get("text", "")):
                    out.append(rec)
                    continue
                notes: list[str] = []
                rec["text"] = merge_script(rec.get("text", ""), last.get("text", ""), en_to_es, notes)
                for k, v in last.get("header", {}).items():
                    if k not in HEADER_KEEP and rec["header"].get(k) != v:
                        notes.append(f"header.{k}: {rec['header'].get(k)} -> {v}")
                        rec["header"][k] = v
                if rec.get("variables") != last.get("variables"):
                    notes.append(f"variables: {rec.get('variables')} -> {last.get('variables')}")
                    rec["variables"] = last.get("variables")
                print("FIX", plugin, rec["id"], " | ".join(notes), sep="\t")
                dirty = True
                out.append(rec)
            if dirty and args.write:
                with open(path, "w", encoding="utf-8") as handle:
                    json.dump(out, handle, indent=2, ensure_ascii=False)
                    handle.write("\n")


if __name__ == "__main__":
    main()
