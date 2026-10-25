"""Mirror the player-visible Morrowind.ini strings as JSON records.

The character-creation questions and the level-up messages live in
Morrowind.ini, not in a plugin, so the plugins' JSON tree never saw them.
This script keeps them in the layer's ini source (its `ini-source` part) as
records the scanners and
the batch tooling already understand:

    {"type": "Ini", "id": "Question_1_Question", "section": "Question 1",
     "key": "Question", "text": "..."}

The id is the fallback key OpenMW reads (tools/build/fallback.py). The JSON is
the edited source; `just build` packs it back into the layer's built ini
text (its `ini-built` part, in the assets), which
stays the file the release and openmw-iniimporter read.

`pack` replaces only these values and keeps every other byte of the ini:
its encoding, line ends, comments and gameplay numbers. `batch` takes the
English from the game's English ini, since align.py has no English record
to pair an Ini record with. Rejected: an Ini record type inside a plugin
directory (the join would hand it to tes3conv), and translating the ini
by hand outside the batch loop (no spell, variety or verifier).

Usage:
    ini_text.py unpack <Morrowind.ini> <out.json>
    ini_text.py pack   <in.json> <Morrowind.ini>     rewrite the values in place
    ini_text.py batch  <in.json> <English.ini> <out.json>
                                                    a batch.py-style batch
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from tools.build import fallback

ENCODING = "cp1252"


def unpack(ini: Path, out: Path) -> None:
    values = fallback.parse_ini(ini.read_bytes().decode(ENCODING))
    records: list[dict[str, str]] = []
    for section, key in fallback.TEXT_KEYS:
        if (section, key) not in values:
            sys.exit(f"{ini}: missing [{section}] {key}")
        records.append({
            "type": "Ini",
            "id": fallback.fallback_key(section, key),
            "section": section,
            "key": key,
            "text": values[(section, key)],
        })
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_records(path: Path) -> list[dict[str, str]]:
    records = json.loads(path.read_text(encoding="utf-8"))
    return [r for r in records if r.get("type") == "Ini"]


def pack_text(text: str, records: list[dict[str, str]]) -> str:
    """Return the ini body with each record's value replaced, all else verbatim."""
    wanted = {(r["section"], r["key"]): r["text"] for r in records}
    seen: set[tuple[str, str]] = set()
    lines = text.split("\n")
    section = ""
    for i, raw in enumerate(lines):
        line = raw.rstrip("\r")
        eol = raw[len(line):]
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            continue
        if "=" not in line or line.startswith(";"):
            continue
        key = line.split("=", 1)[0]
        if (section, key) in wanted:
            lines[i] = f"{key}={wanted[(section, key)]}{eol}"
            seen.add((section, key))
    missing = sorted(set(wanted) - seen)
    if missing:
        raise KeyError(f"[{missing[0][0]}] {missing[0][1]}")
    return "\n".join(lines)


def pack(src: Path, ini: Path) -> None:
    records = read_records(src)
    body = ini.read_bytes().decode(ENCODING)
    try:
        packed = pack_text(body, records)
    except KeyError as missing:
        sys.exit(f"{ini}: no line for {missing.args[0]}")
    # An ini already packed is left alone: the build then only reads it,
    # so a check result can be reused (tools/checks/cache.py).
    if packed != body:
        ini.write_bytes(packed.encode(ENCODING))


def batch(src: Path, english: Path, out: Path) -> None:
    en = fallback.parse_ini(english.read_bytes().decode(ENCODING))
    items = []
    for r in read_records(src):
        items.append({
            "type": "Ini", "id": r["id"], "field": "text",
            "en": en.get((r["section"], r["key"]), ""), "es": r["text"],
            "flags": ["ini"], "protect": [], "twins": [],
            "meta": {"section": r["section"], "key": r["key"]},
        })
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("unpack")
    u.add_argument("ini", type=Path)
    u.add_argument("out", type=Path)
    p = sub.add_parser("pack")
    p.add_argument("src", type=Path)
    p.add_argument("ini", type=Path)
    b = sub.add_parser("batch")
    b.add_argument("src", type=Path)
    b.add_argument("english", type=Path)
    b.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    if args.cmd == "unpack":
        unpack(args.ini, args.out)
    elif args.cmd == "pack":
        pack(args.src, args.ini)
    else:
        batch(args.src, args.english, args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
