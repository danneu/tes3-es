"""Info order drift and lost English infos, over every topic.

Simulates OpenMW's merged info order (after scratch/20260923-writer21-order.py:
components/esm3/infoorder.hpp, a DELETED Dialogue erases the merged topic) for
the English load (three masters) and the Spanish load (masters, then the
frozen HEAD snapshot of the three Spanish plugins). Each Spanish info is
placed at its English partner: the same id, else the refit pairing in
unpaired.tsv. Sex copies (DECISIONS 274) are skipped.

Run from the repo root after unpaired.py:
    python3 scratch/20261019-eval/drift/dialogue/order.py

Writes order.tsv (infos out of English order: those outside the longest
run in English order) and lost.tsv (English infos of a topic with no live
Spanish or English copy in the Spanish load).
"""
from __future__ import annotations

import bisect
import collections
import json
import sys
from typing import Any, Iterator

sys.path.insert(0, "scripts")
sys.path.insert(0, "scratch/20261019-eval/drift")
import align  # noqa: E402
from common import HEAD, MASTERS, PLUGINS  # noqa: E402

OUT = "scratch/20261019-eval/drift/dialogue"
Info = dict[str, Any]


class Order:
    def __init__(self) -> None:
        self.items: list[Info] = []
        self.dead: set[str] = set()

    def index(self, iid: str) -> int:
        for n, it in enumerate(self.items):
            if it["id"] == iid:
                return n
        return -1

    def insert(self, info: Info) -> None:
        iid = info["id"]
        prev = info.get("prev_id") or ""
        at = self.index(iid)
        deleted = align.deleted(info)
        if at >= 0 and (self.items[at].get("prev_id") or "") == prev:
            self.items[at] = info
        else:
            if at >= 0:
                self.items.pop(at)
            if not prev:
                pos = 0
            else:
                p = self.index(prev)
                pos = p + 1 if p >= 0 else len(self.items)
            self.items.insert(pos, info)
        if deleted:
            self.dead.add(iid)
        else:
            self.dead.discard(iid)

    def final(self) -> list[Info]:
        return [i for i in self.items if i["id"] not in self.dead]


def streams(spanish: bool) -> Iterator[tuple[str, list[Info]]]:
    for m in MASTERS:
        with open(f"tmp/en/{m}.json", encoding="utf-8") as handle:
            yield m, json.load(handle)
    if spanish:
        for p in PLUGINS:
            recs: list[Info] = []
            for records in align.src_files([f"{HEAD}/{p}"]):
                recs.extend(records)
            yield p, recs


def load(spanish: bool) -> dict[str, Order]:
    dials: dict[str, Order] = {}
    for plugin, recs in streams(spanish):
        cur: Order | None = None
        for r in recs:
            t = r.get("type")
            if t == "Dialogue":
                key = str(r["id"]).lower()
                if align.deleted(r):
                    dials.pop(key, None)
                    cur = None
                    continue
                cur = dials.setdefault(key, Order())
            elif t == "DialogueInfo" and cur is not None:
                info = dict(r)
                info["_plugin"] = plugin
                cur.insert(info)
            elif t != "DialogueInfo":
                cur = None
    return dials


def lis_keep(seq: list[int]) -> set[int]:
    """Indexes of seq that form one longest strictly increasing subsequence."""
    tails: list[int] = []
    tails_at: list[int] = []
    parent: list[int] = [-1] * len(seq)
    for i, v in enumerate(seq):
        k = bisect.bisect_left(tails, v)
        if k == len(tails):
            tails.append(v)
            tails_at.append(i)
        else:
            tails[k] = v
            tails_at[k] = i
        parent[i] = tails_at[k - 1] if k > 0 else -1
    keep: set[int] = set()
    i = tails_at[-1] if tails_at else -1
    while i >= 0:
        keep.add(i)
        i = parent[i]
    return keep


def main() -> None:
    es_en: dict[str, set[str]] = collections.defaultdict(set)
    with open(f"{OUT}/topics-head.tsv", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("#") or not line.strip():
                continue
            cols = line.rstrip("\n").split("\t")
            if cols[2] and cols[3]:
                es_en[cols[3].lower()].add(cols[2].lower())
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
    en = {k: v.final() for k, v in load(False).items()}
    es = {k: v.final() for k, v in load(True).items()}
    en_pos: dict[str, dict[str, int]] = {t: {i["id"]: n for n, i in enumerate(infos)}
                                         for t, infos in en.items()}
    order_rows: list[list[str]] = []
    covered: dict[str, set[str]] = collections.defaultdict(set)
    for topic, infos in sorted(es.items()):
        targets = sorted(es_en.get(topic, set()) | ({topic} if topic in en else set()))
        per: dict[str, list[tuple[int, Info, str]]] = collections.defaultdict(list)
        for info in infos:
            iid = info["id"]
            if (topic, iid) in sexcopy:
                continue
            place = alias.get((topic, iid))
            cands = [place] if place else [(t, iid) for t in targets]
            for et, eid in cands:
                if et in en_pos and eid in en_pos[et]:
                    per[et].append((en_pos[et][eid], info, eid))
                    covered[et].add(eid)
                    break
        for et, seq in per.items():
            keep = lis_keep([p for p, _i, _e in seq])
            for n, (p, info, eid) in enumerate(seq):
                if n in keep:
                    continue
                before = seq[n - 1][2] if n > 0 else ""
                order_rows.append([topic, et, info["id"], eid, str(p), info["_plugin"],
                                   before, str(info.get("speaker_id") or ""),
                                   str(info.get("text") or "")[:100].replace("\t", " ")])
    lost_rows: list[list[str]] = []
    es_targets: dict[str, set[str]] = collections.defaultdict(set)
    for t, ens in es_en.items():
        for e in ens:
            es_targets[e].add(t)
    for et, infos in sorted(en.items()):
        live_es = es_targets.get(et, set()) | ({et} if et in es else set())
        if not live_es:
            continue
        for info in infos:
            if info["id"] in covered[et]:
                continue
            lost_rows.append([et, ";".join(sorted(live_es)), info["id"], info["_plugin"],
                              str(info.get("speaker_id") or ""),
                              str(info.get("text") or "")[:100].replace("\t", " ")])
    with open(f"{OUT}/order.tsv", "w", encoding="utf-8") as handle:
        handle.write("es_topic\ten_topic\tinfo\ten_info\ten_pos\tplugin\tafter_en_info\tspeaker\ttext\n")
        for r in order_rows:
            handle.write("\t".join(r) + "\n")
    with open(f"{OUT}/lost.tsv", "w", encoding="utf-8") as handle:
        handle.write("en_topic\tes_topics\ten_info\tmaster\tspeaker\ttext\n")
        for r in lost_rows:
            handle.write("\t".join(r) + "\n")
    print(len(order_rows), "out of order;", len(lost_rows), "English infos with no copy")


if __name__ == "__main__":
    main()
