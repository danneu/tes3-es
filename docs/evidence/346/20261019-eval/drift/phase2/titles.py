"""Prophecy verse titles in sentence case and in quotes (owner call 2026-10-19, amends DECISIONS 347(7)).

Each edit names the record and the exact span; every copy of the record in
every plugin is edited, and each span must occur in it.
Run from the repo root: python3 scratch/20261019-eval/drift/phase2/titles.py
"""
from __future__ import annotations

import glob
import json
from typing import Any

EDITS: dict[str, list[tuple[str, str]]] = {
    "2590938892420412739": [('"el Extraño"', '"El extraño"')],
    "210245154569010987": [('"Las Siete Maldiciones"', '"Las siete maldiciones"')],
    "253481798128665567": [('"Las Siete Maldiciones"', '"Las siete maldiciones"')],
    "568820157669732248": [("En La profecía perdida,", 'En "La profecía perdida",')],
    "26247323472996427214": [('"Las Siete Maldiciones"', '"Las siete maldiciones"')],
    "32192118222595624495": [('"Las Siete Maldiciones"', '"Las siete maldiciones"')],
    "1522532721216974818": [('"Las Siete Maldiciones"', '"Las siete maldiciones"')],
    "2503712409524725855": [('"Las Siete Maldiciones"', '"Las siete maldiciones"')],
    "308574348295993367": [("La profecía sobre el extraño.", 'La profecía de "El extraño".')],
    "2619330914230387314": [("perdido. Las Siete Maldiciones. Y otras.", 'perdido. "Las siete maldiciones". Y otras.')],
    "19585277631266715339": [('"Las Siete Maldiciones del Sharmat"', '"Las siete maldiciones del Sharmat"')],
    "309174525291904929": [("copias: el Extraño y las Siete Visiones.", 'copias: "El extraño" y las Siete Visiones.')],
    "1449919062308162706": [("la profecía sobre el Extraño.", 'la profecía de "El extraño".')],
    "bk_a1_4_sharnsnotes": [("2. Las siete maldiciones;", '2. "Las siete maldiciones";')],
}


def main() -> None:
    done: dict[str, int] = {}
    for path in sorted(glob.glob("src/*/*.json") + glob.glob("src/*/*/*.json")):
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        if not any(f'"id": "{k}"' in text for k in EDITS):
            continue
        recs: list[dict[str, Any]] = json.loads(text)
        dirty = False
        for rec in recs:
            key = str(rec.get("id"))
            if key not in EDITS or rec.get("type") not in ("DialogueInfo", "Book"):
                continue
            for old, new in EDITS[key]:
                assert rec["text"].count(old) == 1, (path, key, old)
                rec["text"] = rec["text"].replace(old, new)
            done[key] = done.get(key, 0) + 1
            dirty = True
        if dirty:
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(recs, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
    assert set(done) == set(EDITS), set(EDITS) - set(done)
    print(done)


if __name__ == "__main__":
    main()
