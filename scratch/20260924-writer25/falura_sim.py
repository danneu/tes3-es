"""Writer 25: which Greeting line Falura Llervu says on first meeting at B3_ZainabBride 25..39,
and whether the topic "esclava" then has an answer from her (so the link shows and is learned).

Speaker fields are matched against her NPC record (Dark Elf, Slave, female, no faction,
Tel Aruhn cell unknown -> cell-filtered infos are printed as "cell?"). Filters are
evaluated for Journal B3_ZainabBride, NotLocal/Local NoLore (0; she has FaluraScript), and
"has talked to the player before" (0); any other filter is printed and treated as unknown.
Greeting topics are scanned in order 0..9 across the three masters (Morrowind file order).
"""
from __future__ import annotations

import glob
import json
from typing import Any

ROOT = "/Users/dan/Code/tes3-es/src"
NPC = {"id": "falura llervu", "race": "Dark Elf", "class": "Slave", "sex": "Female"}


def load(path: str) -> list[dict[str, Any]]:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def cmp(a: float, op: str, b: float) -> bool:
    return {
        "Equal": a == b, "NotEqual": a != b, "Greater": a > b,
        "GreaterEqual": a >= b, "Less": a < b, "LessEqual": a <= b,
    }[op]


def verdict(r: dict[str, Any], stage: int) -> str:
    if r.get("speaker_id") and r["speaker_id"].lower() != NPC["id"]:
        return "no"
    if r.get("speaker_race") and r["speaker_race"] != NPC["race"]:
        return "no"
    if r.get("speaker_class") and r["speaker_class"] != NPC["class"]:
        return "no"
    if r.get("speaker_faction"):
        return "no"
    sex = r["data"].get("speaker_sex", "Any")
    if sex not in ("Any", NPC["sex"]):
        return "no"
    unknown: list[str] = []
    if r.get("speaker_cell"):
        unknown.append(f"cell={r['speaker_cell']}")
    if r.get("player_faction"):
        unknown.append(f"pcfaction={r['player_faction']}")
    for f in r.get("filters", []):
        fid = str(f.get("id", ""))
        val = (f.get("value") or {}).get("data")
        if f.get("filter_type") == "Journal" and fid.lower() == "b3_zainabbride":
            if not cmp(stage, f["comparison"], val):
                return "no"
        elif f.get("function") == "TalkedToPc":
            if not cmp(0, f["comparison"], val):
                return "no"
        elif fid == "NoLore" and f.get("filter_type") in ("NotLocal",):
            if not cmp(0, f["comparison"], val):
                return "no"
        else:
            unknown.append(f"{f.get('filter_type')}:{f.get('function')}:{fid}{f.get('comparison')}{val}")
    return "yes" if not unknown else "maybe " + "; ".join(unknown)


def infos(topic: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for f in sorted(glob.glob(f"{ROOT}/*/*_Dialogue/*.json")):
        recs = load(f)
        if recs and recs[0].get("type") == "Dialogue" and recs[0]["id"].lower() == topic.lower():
            out += [r for r in recs if r.get("type") == "DialogueInfo" and not r.get("flags")]
    return out


def main() -> None:
    for stage in (25, 30, 35, 39):
        print(f"== stage {stage}")
        done = False
        for g in range(10):
            for r in infos(f"Greeting {g}"):
                v = verdict(r, stage)
                if v == "no":
                    continue
                print(f"  Greeting {g} {r['id']} [{v}] {r['text'][:80]}")
                if v == "yes":
                    done = True
                    break
            if done:
                break
        for r in infos("esclava"):
            print(f"  esclava {r['id']} [{verdict(r, stage)}] {r['text'][:60]}")


if __name__ == "__main__":
    main()
