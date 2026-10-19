#!/usr/bin/env python3
"""Writer 19: recount R18's speakerless twin drift with the plugin directories.

R18's scratch/20260923-review-r18/speakerless_drift.py passed `src/` to
twin_drift.speakers, which reads only the plugin directories' top level, so no
speaker id was known and speaker lines were counted as speakerless. This
passes the three plugin directories and classifies each (topic, English)
group of speakerless lines whose Spanish differs:

  same-sig   every variant has the same speaker filters (race, class,
             faction, cell, sex, pc faction/rank): plain drift
  split      the variants' speaker filters differ (different NPC groups)

Usage: python3 scratch/20260923-writer19-speakerless.py [--out FILE]
"""

from __future__ import annotations

import sys
from collections import defaultdict
from typing import Any

sys.path.insert(0, "scripts")
import align  # noqa: E402
import twin_drift as td  # noqa: E402
from aligned import read_aligned  # noqa: E402

SRC = ["src/Espanol - Morrowind", "src/Espanol - Tribunal", "src/Espanol - Bloodmoon"]


def sigs() -> dict[tuple[str, str], str]:
    """(topic lower, id lower) -> filter signature of the speaker population."""
    out: dict[tuple[str, str], str] = {}
    for records in align.src_files(SRC):
        topic = ""
        for rec in records:
            if rec.get("type") == "Dialogue":
                topic = str(rec.get("id")).lower()
            elif rec.get("type") == "DialogueInfo" and not align.deleted(rec):
                data: dict[str, Any] = rec.get("data") or {}
                parts = [str(rec.get(k) or "") for k in
                         ("speaker_race", "speaker_class", "speaker_faction",
                          "speaker_cell", "player_faction")]
                parts += [str(data.get("speaker_sex")), str(data.get("speaker_rank")),
                          str(data.get("player_rank"))]
                out[(topic, str(rec.get("id")).lower())] = "|".join(parts)
    return out


def main() -> int:
    who = td.speakers(SRC)
    voices = td.voice_topics(SRC)
    sig = sigs()
    table: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for row in read_aligned("tmp/aligned.tsv", core_only=True):
        if row["type"] != "DialogueInfo" or row["field"] != "text":
            continue
        en, es = row["en"].strip(), row["es"].strip()
        if not en or not es or who.get(row["id"].lower(), ""):
            continue
        table[(row["topic"], en)][es].append(row["id"])
    counts: dict[str, int] = defaultdict(int)
    records = 0
    out = open(sys.argv[2] if len(sys.argv) > 2 else "/dev/stdout", "w", encoding="utf-8")
    for (topic, en), variants in sorted(table.items()):
        voice = topic.lower() in voices
        if len(variants) < 2 or td.deliberate(en, list(variants), voice):
            continue
        per_variant = [{sig.get((topic.lower(), i.lower()), "?") for i in ids}
                       for ids in variants.values()]
        kind = "same-sig" if all(p == per_variant[0] for p in per_variant) else "split"
        short = len(en) <= 40
        counts[kind] += 1
        counts[kind + (" short" if short else " long")] += 1
        records += sum(len(v) for v in variants.values())
        out.write(f"{kind}\t{topic}\t{en}\t" + " || ".join(variants) + "\n")
    print(f"speakerless drift groups: {counts['same-sig'] + counts['split']} "
          f"({records} records); " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())),
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
