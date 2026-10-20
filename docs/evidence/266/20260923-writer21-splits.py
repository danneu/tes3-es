#!/usr/bin/env python3
"""Writer 21, task 2: for an English topic whose Spanish name differs by
master, show (1) the English merged order with each info's master, (2) the
Spanish topics' infos, (3) every AddTopic naming a Spanish id, (4) every
Spanish line that contains a Spanish id at a word start, with its speaker, so
one can judge whether the non-Morrowind topic is learnable (OpenMW
dialoguemanagerimp.cpp:117-125: a line teaches a topic only when the actor
saying it has an answer in that topic).

Usage: 20260923-writer21-splits.py "<english topic>" "<es id>" ["<es id>" ...]
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from typing import Any

os.chdir("/Users/dan/Code/tes3-es")
sys.path.insert(0, "scripts")
import align  # noqa: E402

spec = importlib.util.spec_from_file_location("order", "scratch/20260923-writer21-order.py")
assert spec and spec.loader
order = importlib.util.module_from_spec(spec)
spec.loader.exec_module(order)

MASTERS = ["Morrowind", "Tribunal", "Bloodmoon"]


def who(i: dict[str, Any]) -> str:
    bits = []
    for f in ("speaker_id", "speaker_race", "speaker_class", "speaker_faction", "speaker_cell", "player_faction"):
        if i.get(f):
            bits.append(f"{f.replace('speaker_', '')}={i[f]}")
    d = i.get("data") or {}
    if d.get("speaker_rank", -1) != -1:
        bits.append(f"srank={d['speaker_rank']}")
    if d.get("player_rank", -1) != -1:
        bits.append(f"prank={d['player_rank']}")
    for f in i.get("filters") or []:
        v = f.get("value", {})
        bits.append(f"{f.get('function')}:{f.get('id', '')}{f.get('comparison', '')}{v.get('data') if isinstance(v, dict) else v}")
    return " ".join(bits)


def main() -> None:
    en_topic = sys.argv[1].lower()
    es_ids = [a.lower() for a in sys.argv[2:]]
    en = order.load(False, {en_topic}).get(en_topic, order.Order()).final()
    print(f"### English '{en_topic}' merged: {len(en)}")
    for n, i in enumerate(en):
        print(f"  {n:3} {i['_plugin'][:4]} {i['id']:22} {who(i)[:110]} | {str(i.get('text'))[:70]}")
    es = order.load(True, set(es_ids))
    for t in es_ids:
        infos = es.get(t, order.Order()).final()
        print(f"### Spanish '{t}' merged: {len(infos)}")
        for n, i in enumerate(infos):
            print(f"  {n:3} {i['_plugin'][3:7]} {i['id']:22} {who(i)[:110]} | {str(i.get('text'))[:70]}")
    pats = {t: re.compile(r"(?<![0-9A-Za-zÀ-ɏ])" + re.escape(t), re.I) for t in es_ids}
    add = re.compile(r"addtopic[ ,]*\"?([^\"\r\n;]+)", re.I)
    for m in MASTERS:
        cur = ""
        for records in align.src_files([f"src/Espanol - {m}"]):
            for r in records:
                if r.get("type") == "Dialogue":
                    cur = str(r["id"])
                    continue
                for field in ("script_text", "text"):
                    v = r.get(field)
                    if not isinstance(v, str):
                        continue
                    if field == "script_text" or r.get("type") == "Script":
                        for a in add.findall(v):
                            if a.strip().lower() in es_ids:
                                print(f"ADDTOPIC {m} {r.get('type')} {r.get('id')} topic={cur} -> {a.strip()}")
                    if r.get("type") != "DialogueInfo" or field != "text":
                        continue
                    for t, p in pats.items():
                        if p.search(v) and not align.deleted(r):
                            print(f"LINE {t!r} {m[:4]} {cur} {r['id']} [{who(r)[:90]}] | {v[:90]}")


main()
