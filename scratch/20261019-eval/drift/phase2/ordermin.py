"""Drop the prev_id changes of orderfix.py that the order does not need.

Replays each changed topic in memory (masters, then the three plugins, as
order.py does) and, change by change, puts the old prev_id back when the
topic's effective order still matches the English with it. What is left is
the smallest set this greedy pass finds; the files are rewritten to it.

  env DRIFT_BASE=src python3 scratch/20261019-eval/drift/phase2/ordermin.py
"""
from __future__ import annotations

import collections
import glob
import json
import sys
from typing import Any

sys.path.insert(0, "scripts")
sys.path.insert(0, "scratch/20261019-eval/drift")
sys.path.insert(0, "scratch/20261019-eval/drift/phase2/dialogue")
import order  # noqa: E402

OUT = "scratch/20261019-eval/drift/phase2/dialogue"
Info = dict[str, Any]


def topic_streams() -> dict[str, list[Info]]:
    """Folded topic id -> every Dialogue/Info record of it in load order (English then Spanish)."""
    out: dict[str, list[Info]] = collections.defaultdict(list)
    for plugin, recs in order.streams(True):
        cur = ""
        for r in recs:
            t = r.get("type")
            if t == "Dialogue":
                cur = str(r["id"]).lower()
                out[cur].append(dict(r, _plugin=plugin))
            elif t == "DialogueInfo" and cur:
                out[cur].append(dict(r, _plugin=plugin))
            else:
                cur = ""
    return out


def replay(recs: list[Info]) -> list[Info]:
    o: order.Order | None = None
    for r in recs:
        if r.get("type") == "Dialogue":
            if order.align.deleted(r):
                o = None
                continue
            o = o or order.Order()
        elif o is not None:
            o.insert(r)
    return o.final() if o else []


def main() -> None:
    alias: dict[tuple[str, str], tuple[str, str]] = {}
    sexcopy: set[tuple[str, str]] = set()
    with open(f"{OUT}/unpaired.tsv", encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            c = line.rstrip("\n").split("\t")
            if c[3] == "b:refit":
                t, i, _m = c[6].split("|")
                alias[(c[1], c[2])] = (t, i)
            elif c[3] == "a:sex-copy":
                sexcopy.add((c[1], c[2]))
    es_en: dict[str, set[str]] = collections.defaultdict(set)
    with open("topics.tsv", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("#") or not line.strip():
                continue
            cols = line.rstrip("\n").split("\t")
            if cols[2] and cols[3]:
                es_en[cols[3].lower()].add(cols[2].lower())
    en = {k: v.final() for k, v in order.load(False).items()}
    streams = topic_streams()
    log = [line.rstrip("\n").split("\t") for line in open(f"{OUT}/orderfix.log", encoding="utf-8") if line.strip()]
    # topic of each changed info
    by_topic: dict[str, list[tuple[str, str, str, str]]] = collections.defaultdict(list)
    for plugin, _fname, info, change in log:
        old, new = change.split(" -> ")
        for topic, recs in streams.items():
            if any(r.get("type") == "DialogueInfo" and r["id"] == info and r["_plugin"] == plugin for r in recs):
                by_topic[topic].append((plugin, info, old, new))
                break

    def bad(topic: str, recs: list[Info]) -> int:
        final = replay(recs)
        n = 0
        targets = sorted(es_en.get(topic, set()) | ({topic} if topic in en else set()))
        for et in targets:
            pos = {i["id"]: k for k, i in enumerate(en.get(et, []))}
            seq: list[int] = []
            for info in final:
                if (topic, info["id"]) in sexcopy:
                    continue
                at, eid = alias.get((topic, info["id"]), (et, info["id"]))
                if at == et and eid in pos:
                    seq.append(pos[eid])
            n += len(seq) - len(order.lis_keep(seq))
        return n

    reverted: list[tuple[str, str]] = []
    for topic, changes in by_topic.items():
        recs = streams[topic]
        base = bad(topic, recs)
        for plugin, info, old, _new in changes:
            rec = next(r for r in recs if r.get("type") == "DialogueInfo" and r["id"] == info and r["_plugin"] == plugin)
            keep = rec.get("prev_id")
            rec["prev_id"] = old
            if bad(topic, recs) <= base:
                reverted.append((plugin, info))
            else:
                rec["prev_id"] = keep
    print(len(log), "changes,", len(reverted), "not needed")
    olds = {(p, i): c.split(" -> ")[0] for p, _f, i, c in log}
    for plugin, info in reverted:
        for path in glob.glob(f"src/{plugin}/*_Dialogue/*.json"):
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            if f'"id": "{info}"' not in text:
                continue
            data: list[Info] = json.loads(text)
            for r in data:
                if r.get("type") == "DialogueInfo" and r["id"] == info:
                    r["prev_id"] = olds[(plugin, info)]
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
    keep_log = [x for x in log if (x[0], x[2]) not in set(reverted)]
    with open(f"{OUT}/orderfix.log", "w", encoding="utf-8") as handle:
        handle.write("\n".join("\t".join(x) for x in keep_log) + "\n")
    print(len(keep_log), "kept")


if __name__ == "__main__":
    main()
