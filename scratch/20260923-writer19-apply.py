#!/usr/bin/env python3
"""Writer 19 (T8): set every copy of the chosen twin-drift groups to one Spanish.

Usage: python3 scratch/20260923-writer19-apply.py <first> <last> [--write]

Groups come from scratch/20260923-writer19-twins0.tsv, targets from
scratch/20260923-writer19-targets.py. A DialogueInfo is rewritten when its id
is one of the group's ids, its speaker is the group's speaker and its stripped
text is one of the group's Spanish variants; surrounding whitespace is kept.
Files are written as scripts/batch.py writes them (indent 2, UTF-8, newline).
"""

from __future__ import annotations

import csv
import json
import os
import sys
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import align  # noqa: E402
from importlib import import_module  # noqa: E402

TARGETS: dict[int, str] = import_module("20260923-writer19-targets").TARGETS
SRC = ["src/Espanol - Morrowind", "src/Espanol - Tribunal", "src/Espanol - Bloodmoon"]


def files(dirs: list[str]) -> list[str]:
    out: list[str] = []
    for d in dirs:
        for root, _dirs, names in os.walk(d):
            out.extend(os.path.join(root, n) for n in names if n.endswith(".json"))
    return sorted(out)


def main() -> int:
    lo, hi = int(sys.argv[1]), int(sys.argv[2])
    write = "--write" in sys.argv
    rows = list(csv.DictReader(open(os.path.join(HERE, "20260923-writer19-twins0.tsv"),
                                    encoding="utf-8"), delimiter="\t"))
    # (id lower, speaker, stripped text) -> target
    plan: dict[tuple[str, str, str], tuple[int, str]] = {}
    for n, row in enumerate(rows, 1):
        if lo <= n <= hi and n in TARGETS:
            for variant in row["variants"].split(" || "):
                for rid in row["ids"].split():
                    plan[(rid.lower(), row["speaker"], variant)] = (n, TARGETS[n])
    changed: dict[int, int] = {}
    for path in files(SRC):
        data: list[dict[str, Any]] = json.load(open(path, encoding="utf-8"))
        dirty = False
        for rec in data:
            if rec.get("type") != "DialogueInfo" or align.deleted(rec):
                continue
            text = str(rec.get("text") or "")
            key = (str(rec.get("id")).lower(), str(rec.get("speaker_id") or "").strip().lower(),
                   text.strip())
            hit = plan.get(key)
            if not hit or text.strip() == hit[1]:
                continue
            lead = text[:len(text) - len(text.lstrip())]
            tail = text[len(text.rstrip()):]
            rec["text"] = lead + hit[1] + tail
            changed[hit[0]] = changed.get(hit[0], 0) + 1
            dirty = True
            print(f"G{hit[0]} {rec['id']} {path}")
        if dirty and write:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")
    print(f"{sum(changed.values())} records in {len(changed)} groups"
          + ("" if write else " (dry run)"), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
