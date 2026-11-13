"""Write the smoke test's `.cel` file (research/2 task T1, finding F3).

The file is `data/Morrowind (es).cel` beside this script: one
`cell name<TAB>shown name` row per line, Windows-1252, CRLF, as
`references/openmw` reads it
(`components/translation/translation.cpp#Storage::loadDataFromStream`).
Each key is a cell name exactly as the current build holds it, so the test
needs no plugin of its own. Each value ends in a `[cel N]` mark that no
record holds, so a name read on screen proves the row supplied it.

Usage: python3 docs/research/2-cel-cell-names/experiments/f3-smoke/build.py
"""
from __future__ import annotations

from pathlib import Path

# (key, shown name, what the row proves). STEPS.md walks them in this order.
ROWS: list[tuple[str, str, str]] = [
    ("Seyda Neen", "Seyda Neén [cel 1]",
     "a named exterior; an accent in the value"),
    ("Seyda Neen, Taberna de Arrille", "Seyda Neen, Taberna [cel 2]",
     "an interior whose key holds a comma"),
    ("Addamasartus", "Cueva Addamasartus [cel 3]",
     "an interior only Morrowind.esm defines: the migration's own case"),
    ("Balmora", "Balmora [cel 4]",
     "a travel destination"),
    ("Región de la Costa Amarga", "Costa Amarga [cel 5]",
     "a region name shown for an unnamed exterior; an accent in the key"),
    ("seyda neen, faro", "NO DEBE VERSE [cel 6]",
     "control: a key in the wrong case must match nothing"),
]


def main() -> None:
    out = Path(__file__).resolve().parent / "data" / "Morrowind (es).cel"
    out.parent.mkdir(exist_ok=True)
    text = "".join(f"{key}\t{shown}\r\n" for key, shown, _ in ROWS)
    out.write_bytes(text.encode("cp1252"))
    print(f"{out}: {len(ROWS)} rows")


if __name__ == "__main__":
    main()
