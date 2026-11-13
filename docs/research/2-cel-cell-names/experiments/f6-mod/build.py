"""Build the mod test (research/2 task T4, finding F6).

Writes into `data/` beside this script:

  cel-test-english-mod.esp   stands in for an untranslated mod. It masters
                             only `Morrowind.esm` and holds two cells
                             under their English names: the interior
                             `Addamasartus` with one added crate and one
                             added lantern, and the exterior
                             `Ahemmusa Camp`, whose name core translates
                             in its own record.
  Morrowind (es).cel         the two rows that give those cells a marked
                             Spanish name.

The plugin loads after ours, so its record of the exterior wins and the
cell's own name is English again; only the row can show Spanish.

Usage: python3 docs/research/2-cel-cell-names/experiments/f6-mod/build.py
Needs `tes3conv` on PATH and `tmp/en/Morrowind.json` (`just align`).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MASTER = ("Morrowind.esm", 79837557)  # as layers/core's own header lists it
INTERIOR = "Addamasartus"
EXTERIOR = "Ahemmusa Camp"
# Where the cave's outer door puts the player, from the door's destination
# in tmp/en/Morrowind.json; the added objects stand a step further in.
ARRIVAL = (1280.0, 992.0, 480.0)

ROWS: list[tuple[str, str]] = [
    (INTERIOR, "Cueva Addamasartus [cel 3]"),
    (EXTERIOR, "Campamento Ahemmusa [cel 7]"),
]

Record = dict[str, Any]


def reference(index: int, object_id: str, dy: float, dz: float) -> Record:
    x, y, z = ARRIVAL
    return {"mast_index": 0, "refr_index": index, "id": object_id, "temporary": False,
            "translation": [x, y + dy, z + dz], "rotation": [0.0, 0.0, 0.0]}


def plugin(english: list[Record]) -> list[Record]:
    cells = {r["name"]: r for r in english if r["type"] == "Cell"
             and r["name"] in (INTERIOR, EXTERIOR)}
    interior = dict(cells[INTERIOR])
    interior["references"] = [reference(1, "crate_01", 120.0, 0.0),
                              reference(2, "light_com_lantern_02", 120.0, 90.0)]
    exterior = dict(cells[EXTERIOR])
    exterior["references"] = []
    header: Record = {"type": "Header", "flags": "", "version": 1.3, "file_type": "Esp",
                      "author": "tes3-es research 2", "description": "T4 mod test",
                      "num_objects": 2, "masters": [list(MASTER)]}
    return [header, interior, exterior]


def main() -> None:
    data = HERE / "data"
    data.mkdir(exist_ok=True)
    english: list[Record] = json.loads((ROOT / "tmp/en/Morrowind.json").read_text("utf-8"))
    source = HERE / "cel-test-english-mod.json"
    source.write_text(json.dumps(plugin(english), indent=2), "utf-8")
    out = data / "cel-test-english-mod.esp"
    subprocess.run(["tes3conv", str(source), str(out)], check=True)
    cel = data / "Morrowind (es).cel"
    cel.write_bytes("".join(f"{k}\t{v}\r\n" for k, v in ROWS).encode("cp1252"))
    print(f"{out}\n{cel}: {len(ROWS)} rows")


if __name__ == "__main__":
    main()
