#!/usr/bin/env python3
"""Writer 20, task 10: rewrite the hits of the two new variety-lexicon rows
("de qué va" for "be about", exclamative "menudo") in the records
tmp/variety.tsv names. Only those records' text fields are touched; the
rewrite is a fixed list of string replacements, each asserted to apply."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

SRC = [Path("src/Espanol - Morrowind"), Path("src/Espanol - Tribunal"),
       Path("src/Espanol - Bloodmoon")]
# (old, new): the longer pattern first.
SWAPS: list[tuple[str, str]] = [
    ("¿De qué va todo esto?", "¿De qué se trata todo esto?"),
    ("¿De qué va esto?", "¿De qué se trata?"),
    ("¿de qué va esto?", "¿de qué se trata?"),
    ("¿De qué va esto, ", "¿De qué se trata, "),
    ("¡No sé de qué va todo esto,", "¡No sé de qué se trata todo esto,"),
    ("“¿De qué va todo esto, señor?”", "“¿De qué se trata todo esto, señor?”"),
    ("Menuda maravilla de armadura.", "Qué maravilla de armadura."),
    ("Oh, menuda infección tienes.", "Vaya, qué infección tienes."),
    ("¡Y menudo banquete!", "¡Y qué banquete!"),
    ("Y menuda muerte, por lo que me han contado.", "Y qué muerte, por lo que me han contado."),
]


def main() -> int:
    write = "--write" in sys.argv
    wanted: set[tuple[str, str]] = set()
    for line in open("tmp/variety.tsv", encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if p[0] != "type":
            wanted.add((p[0], p[1]))
    done: set[tuple[str, str]] = set()
    for d in SRC:
        for path in sorted(d.rglob("*.json")):
            recs: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(recs, list):
                continue
            dirty = False
            for rec in recs:
                key = (str(rec.get("type")), str(rec.get("id")))
                if key not in wanted or not isinstance(rec.get("text"), str):
                    continue
                old = rec["text"]
                new = old
                for a, b in SWAPS:
                    new = new.replace(a, b)
                if new == old:
                    continue
                print(f"{key[0]} {key[1]} ({path.name})")
                rec["text"] = new
                done.add(key)
                dirty = True
            if dirty and write:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(recs, f, indent=2, ensure_ascii=False)
                    f.write("\n")
    missed = sorted(wanted - done)
    for m in missed:
        print(f"not rewritten: {m}")
    print(f"{len(done)} records {'written' if write else 'to change'}", file=sys.stderr)
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
