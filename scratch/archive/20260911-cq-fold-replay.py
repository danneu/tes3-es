#!/usr/bin/env python3
"""Replay the OpenMW load order over the English masters plus the src plugins
and print, per Journal topic, the live quest title and the set of live
non-Name journal infos.

The point is to prove that folding `Espanol - Correccion Quests` into the
three parent plugins leaves the effective journal state unchanged: run it
with CQ before the fold and without CQ after, and diff.

Merge rules follow components/esm3/loaddial.cpp: a DialogueInfo replaces an
earlier record with the same id; a DELETED record removes it. A quest title
is whichever live info of the topic carries quest_state "Name"
(apps/openmw/mwdialogue/quest.cpp), found by scanning, not by id.

Usage: _cq_replay.py <out.txt> [--no-cq]
"""

import json
import os
import sys
from typing import Any

Record = dict[str, Any]

PLUGINS: list[str] = [
    "src/Espanol - Morrowind",
    "src/Espanol - Tribunal",
    "src/Espanol - Bloodmoon",
    "src/Espanol - Correccion Quests",
]
MASTERS: list[str] = [
    "tmp/en/Morrowind.json",
    "tmp/en/Tribunal.json",
    "tmp/en/Bloodmoon.json",
]


def iter_master(path: str) -> list[Record]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def iter_plugin(root: str) -> list[Record]:
    out: list[Record] = []
    for entry in sorted(os.listdir(root)):
        p = os.path.join(root, entry)
        if os.path.isdir(p):
            for name in sorted(os.listdir(p)):
                if name.endswith(".json"):
                    with open(os.path.join(p, name), encoding="utf-8") as f:
                        out.extend(json.load(f))
        elif entry.endswith(".json"):
            with open(p, encoding="utf-8") as f:
                out.extend(json.load(f))
    return out


def replay(sources: list[list[Record]]) -> tuple[dict[str, str], dict[str, dict[str, Record]]]:
    """Return (topic id -> dialogue_type, topic id -> live info id -> record)."""
    topics: dict[str, str] = {}
    infos: dict[str, dict[str, Record]] = {}
    for recs in sources:
        current: str | None = None
        for rec in recs:
            t = rec.get("type")
            if t == "Dialogue":
                current = rec["id"]
                topics[current] = rec.get("dialogue_type", "")
                infos.setdefault(current, {})
            elif t == "DialogueInfo":
                if current is None:
                    continue
                bucket = infos.setdefault(current, {})
                if "DELETED" in (rec.get("flags") or ""):
                    bucket.pop(rec["id"], None)
                else:
                    bucket[rec["id"]] = rec
            else:
                current = None
    return topics, infos


def render(out_path: str, use_cq: bool) -> None:
    sources = [iter_master(p) for p in MASTERS]
    for root in PLUGINS:
        if not use_cq and root.endswith("Correccion Quests"):
            continue
        if not os.path.isdir(root):
            continue
        sources.append(iter_plugin(root))
    topics, infos = replay(sources)

    lines: list[str] = []
    for topic in sorted(t for t, kind in topics.items() if kind == "Journal"):
        live = infos.get(topic, {})
        names = [r for r in live.values() if r.get("quest_state") == "Name"]
        title = " | ".join(sorted(r.get("text", "") for r in names))
        lines.append(f"TOPIC\t{topic}\tNAME\t{title}")
        rows: list[str] = []
        for iid, rec in live.items():
            if rec.get("quest_state") == "Name":
                continue
            data = rec.get("data", {})
            filt = json.dumps(rec.get("filters", []), sort_keys=True, ensure_ascii=False)
            rows.append(
                "\t".join([
                    "INFO", topic, iid,
                    rec.get("quest_state", "") or "",
                    str(data.get("disposition", "")),
                    filt,
                    (rec.get("text", "") or "").replace("\n", "\\n"),
                ])
            )
        lines.extend(sorted(rows))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        sys.exit(__doc__)
    render(argv[1], "--no-cq" not in argv)


if __name__ == "__main__":
    main(sys.argv)
