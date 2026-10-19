#!/usr/bin/env python3
"""Writer 21: simulate OpenMW's info order for a topic in the English load
(Morrowind.esm, Tribunal.esm, Bloodmoon.esm) and in the Spanish load (the
masters, then the three Spanish plugins), after components/esm3/infoorder.hpp
and apps/openmw/mwworld/esmstore.cpp (a DELETED Dialogue erases the merged
topic, infos included; an info with an empty prev goes first, one whose prev
is unknown goes last).

Usage: 20260923-writer21-order.py <english topic> <spanish topic> [--diff]

Prints the Spanish order with each info's English position, and with --diff
the ids whose relative order differs from the English (a pair out of order
among infos present in both loads)."""
from __future__ import annotations

import json
import os
import sys
from typing import Any, Iterator

os.chdir("/Users/dan/Code/tes3-es")
sys.path.insert(0, "scripts")
import align  # noqa: E402

MASTERS = ["Morrowind", "Tribunal", "Bloodmoon"]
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
            self._mark(iid, deleted)
            return
        if at >= 0:
            self.items.pop(at)
        if not prev:
            pos = 0
        else:
            p = self.index(prev)
            pos = p + 1 if p >= 0 else len(self.items)
        self.items.insert(pos, info)
        self._mark(iid, deleted)

    def _mark(self, iid: str, deleted: bool) -> None:
        if deleted:
            self.dead.add(iid)
        else:
            self.dead.discard(iid)

    def final(self) -> list[Info]:
        return [i for i in self.items if i["id"] not in self.dead]


def streams(spanish: bool) -> Iterator[tuple[str, list[dict[str, Any]]]]:
    for m in MASTERS:
        yield m, json.load(open(f"tmp/en/{m}.json"))
    if spanish:
        for m in MASTERS:
            d = f"src/Espanol - {m}"
            recs: list[dict[str, Any]] = []
            for records in align.src_files([d]):
                recs.extend(records)
            yield "es-" + m, recs


def load(spanish: bool, keys: set[str]) -> dict[str, Order]:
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
                cur = dials.setdefault(key, Order()) if key in keys else None
            elif t == "DialogueInfo" and cur is not None:
                info = dict(r)
                info["_plugin"] = plugin
                cur.insert(info)
            elif t != "DialogueInfo":
                cur = None
    return dials


def describe(i: Info) -> str:
    d = i.get("data") or {}
    bits = [i.get("speaker_id") or "", i.get("speaker_faction") or ""]
    if d.get("speaker_rank", -1) != -1:
        bits.append(f"rank{d['speaker_rank']}")
    if d.get("player_rank", -1) != -1:
        bits.append(f"prank{d['player_rank']}")
    for f in i.get("filters") or []:
        bits.append(f"{f.get('function', f.get('filter_type', ''))}:{f.get('id', '')}{f.get('comparison', '')}{f.get('value', '')}")
    return " ".join(b for b in bits if b)


def main() -> None:
    en_topics = [t.lower() for t in sys.argv[1].split(",")]
    es_topic = sys.argv[2].lower()
    en_load = load(False, set(en_topics))
    es = load(True, {es_topic}).get(es_topic, Order()).final()
    # --alias es_id=en_id,...: a Spanish info re-created under a new id is
    # compared at the position of the English info it translates.
    alias: dict[str, str] = {}
    for a in sys.argv[3:]:
        if a.startswith("--alias="):
            for pair in a[len("--alias="):].split(","):
                k, v = pair.split("=")
                alias[k] = v
    for i in es:
        i["_en"] = alias.get(i["id"], i["id"])
    pos: dict[str, tuple[str, int]] = {}
    en: list[Info] = []
    for t in en_topics:
        infos = en_load.get(t, Order()).final()
        en.extend(infos)
        for n, i in enumerate(infos):
            pos[i["id"]] = (t, n)
    print(f"English {en_topics}: {len(en)} infos; Spanish {es_topic}: {len(es)} infos")
    for n, i in enumerate(es):
        e = pos.get(i["_en"])
        es_pos = f"{e[0][:4]}{e[1]}" if e else "-"
        print(f"{n:3} en={es_pos:>8} {i['_plugin']:13} {i['id']:22} {describe(i)[:70]} | {str(i.get('text'))[:60]}")
    if "--diff" in sys.argv:
        both = [i["_en"] for i in es if i["_en"] in pos]
        bad = [(a, b) for x, a in enumerate(both) for b in both[x + 1:] if pos[a][0] == pos[b][0] and pos[a][1] > pos[b][1]]
        print(f"pairs out of English order: {len(bad)}")
        for a, b in bad[:40]:
            print(f"  {a} (en {pos[a]}) before {b} (en {pos[b]})")
        missing = [i["id"] for i in en if i["id"] not in {j['_en'] for j in es}]
        print(f"English infos with no Spanish copy in this topic: {len(missing)} {missing[:20]}")


if __name__ == "__main__":
    main()
