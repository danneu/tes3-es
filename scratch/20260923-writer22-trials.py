#!/usr/bin/env python3
"""Writer 22, task 1 (DECISIONS 264): the ordinal trials of the Seven Visions
go to lower case in dialogue and journal text ("la cuarta prueba", "las
siete pruebas"); "las Siete Visiones" keeps its capitals. A capital that
opens a sentence (or a line) stays. Book records are not touched (book
queue). Dry run by default; --write writes."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

SRC = [Path("src/Espanol - Morrowind"), Path("src/Espanol - Tribunal"),
       Path("src/Espanol - Bloodmoon")]
SKIP = {"75832463172813917", "17384185671932510007", "2799159172401615208"}
ORD = r"(?:Primera|Segunda|Tercera|Cuarta|Quinta|Sexta|Séptima)"
ORD_ANY = r"(?:[Pp]rimera|[Ss]egunda|[Tt]ercera|[Cc]uarta|[Qq]uinta|[Ss]exta|[Ss]éptima)"
# "Cuarta Prueba", "Cuarta y la Quinta Prueba", "Sexta y Séptima Prueba",
# "Siete Pruebas"; at least one capital somewhere in the phrase.
PHRASE = re.compile(
    rf"\b(?:{ORD_ANY}(?:\s+y\s+(?:la\s+)?{ORD_ANY})?\s+[Pp]rueba|[Ss]iete\s+[Pp]ruebas)\b")
# a capital here opens a sentence or a line
OPENER = re.compile(r"(?:^|[.!?¿¡:\n\r\"“]\s*|\\\s*)$")


def lower_phrase(text: str) -> str:
    out: list[str] = []
    last = 0
    for m in PHRASE.finditer(text):
        s = m.group(0)
        if s == s.lower():
            continue
        before = text[:m.start()]
        opener = bool(OPENER.search(before))
        low = s.lower()
        if opener:
            low = low[0].upper() + low[1:]
        out.append(text[last:m.start()])
        out.append(low)
        last = m.end()
    out.append(text[last:])
    return "".join(out)


def main() -> int:
    write = "--write" in sys.argv
    n = 0
    for d in SRC:
        for path in sorted(d.rglob("*.json")):
            recs: Any = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(recs, list):
                continue
            dirty = False
            for rec in recs:
                if rec.get("type") != "DialogueInfo" or str(rec.get("id")) in SKIP:
                    continue
                old = rec.get("text")
                if not isinstance(old, str):
                    continue
                new = lower_phrase(old)
                if new == old:
                    continue
                n += 1
                print(f"{rec.get('id')}\t{path.name}")
                print(f"  - {old!r}")
                print(f"  + {new!r}")
                rec["text"] = new
                dirty = True
            if dirty and write:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(recs, f, indent=2, ensure_ascii=False)
                    f.write("\n")
    print(f"{n} records {'written' if write else 'to change'}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
