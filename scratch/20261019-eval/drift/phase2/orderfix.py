"""Commit 5b of drift phase 2: dialogue order equals the master's.

For each topic phase2/dialogue/order.py flags, every live Spanish info
(Female copies aside) should follow the Spanish id of the nearest info
before its English partner in the English merged order (same id, or the
refit partner), or come first when none precedes it. OpenMW places an info
after its prev_id (components/esm3/infoorder.hpp#InfoOrder::insertInfo,
f4bec41). Only a live record whose prev_id says otherwise changes; a prev_id
naming a Female copy of the wanted info counts as right.

  env DRIFT_BASE=src python3 scratch/20261019-eval/drift/phase2/orderfix.py
"""
from __future__ import annotations

import glob
import json
import subprocess
import sys
from typing import Any

sys.path.insert(0, "scripts")
sys.path.insert(0, "scratch/20261019-eval/drift")
sys.path.insert(0, "scratch/20261019-eval/drift/phase2/dialogue")
import order  # noqa: E402

OUT = "scratch/20261019-eval/drift/phase2/dialogue"


def run_order() -> list[list[str]]:
    subprocess.run([sys.executable, f"{OUT}/order.py"], check=True)
    with open(f"{OUT}/order.tsv", encoding="utf-8") as handle:
        next(handle)
        return [line.rstrip("\n").split("\t") for line in handle]


def main() -> None:
    alias: dict[tuple[str, str], tuple[str, str]] = {}   # (es topic, es id) -> (en topic, en id)
    sexcopy: dict[tuple[str, str], str] = {}             # (es topic, copy id) -> original id
    with open(f"{OUT}/unpaired.tsv", encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            c = line.rstrip("\n").split("\t")
            if c[3] == "b:refit":
                t, i, _m = c[6].split("|")
                alias[(c[1], c[2])] = (t, i)
            elif c[3] == "a:sex-copy":
                sexcopy[(c[1], c[2])] = c[4]
    rows = run_order()
    topics = {(r[0], r[1]) for r in rows}
    en = {k: v.final() for k, v in order.load(False).items()}
    es = {k: v.final() for k, v in order.load(True).items()}
    changes: list[tuple[str, str, str, str, str]] = []   # plugin, topic, info, old, new
    for es_topic, en_topic in sorted(topics):
        en_seq = [i["id"] for i in en[en_topic]]
        en_at = {eid: n for n, eid in enumerate(en_seq)}
        # Spanish infos of this English topic, by English position
        placed: list[tuple[int, dict[str, Any]]] = []
        for info in es[es_topic]:
            if (es_topic, info["id"]) in sexcopy:
                continue
            et, eid = alias.get((es_topic, info["id"]), (en_topic, info["id"]))
            if et == en_topic and eid in en_at:
                placed.append((en_at[eid], info))
        placed.sort(key=lambda x: x[0])
        for n, (_pos, info) in enumerate(placed):
            want = placed[n - 1][1]["id"] if n > 0 else ""
            have = str(info.get("prev_id") or "")
            if have == want or sexcopy.get((es_topic, have)) == want:
                continue
            # a chain of Female copies after the wanted original also counts
            seen = have
            while (es_topic, seen) in sexcopy and sexcopy[(es_topic, seen)] != want:
                seen = sexcopy[(es_topic, seen)]
            if sexcopy.get((es_topic, seen)) == want:
                continue
            changes.append((info["_plugin"], es_topic, info["id"], have, want))
    done: list[str] = []
    for plugin, topic, info, old, new in changes:
        for path in glob.glob(f"src/{plugin}/*_Dialogue/*.json"):
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            if f'"id": "{info}"' not in text:
                continue
            recs: list[dict[str, Any]] = json.loads(text)
            cur = ""
            hit = 0
            for rec in recs:
                if rec.get("type") == "Dialogue":
                    cur = str(rec["id"]).lower()
                elif rec.get("type") == "DialogueInfo" and rec["id"] == info and cur == topic:
                    assert str(rec.get("prev_id") or "") == old
                    rec["prev_id"] = new
                    hit += 1
            if hit:
                with open(path, "w", encoding="utf-8") as handle:
                    json.dump(recs, handle, indent=2, ensure_ascii=False)
                    handle.write("\n")
                done.append(f"{plugin}\t{path.split('/')[-1]}\t{info}\t{old} -> {new}")
    with open(f"{OUT}/orderfix.log", "w", encoding="utf-8") as handle:
        handle.write("\n".join(done) + "\n")
    print(len(topics), "topics,", len(done), "prev_id changed")
    print(len(run_order()), "rows left")


if __name__ == "__main__":
    main()
