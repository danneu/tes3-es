#!/usr/bin/env python3
"""Every character reference resolves (plan/261109-1221/PO6).

The character table (tools/voice/characters.py) is a problem where a group's
default or a `voice_from` names no character, where a borrow chains, where
an id is no whole number from 1, or where a character has no name. A
`voice-tones` row is a problem where its `character` names no character
with a voice to speak with, in the layer's table and in each table of the
layers below it, which speak with its characters (plan/261109-1221/D11),
or where its direction is not in its one written form
(tools/voice/tones.py#plain_direction): every write normalizes the table,
so this catches a hand edit.
The `videos` check holds the video rows (tools/checks/videos.py). The tools never delete a character
(plan/261109-1221/I5), so a problem comes from a hand edit: fix the edit.

Usage: python3 -m tools.checks.characters [--layer ID]
Prints one line per problem, then
    characters: N problems, M characters
Exit 1 on any problem.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys
from typing import Any

from tools.voice import characters, tones


def raw(path: Path) -> dict[str, Any]:
    """A table file's JSON, {} when missing; ValueError when it will not parse."""
    if not path.is_file():
        return {}
    loaded = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise ValueError(f"{path}: the table must be a JSON object")
    return loaded


def row_problems(rows: dict[str, tuple[str, tones.Override]],
                 table: characters.Table) -> list[str]:
    """One line per `voice-tones` row whose character has no voice."""
    out: list[str] = []
    for _key, (path, row) in sorted(rows.items()):
        if not row.character:
            continue
        if not (row.character.isdigit() and characters.has_voice(table, int(row.character))):
            out.append(f"characters: voice-tones {path} names {row.character!r}, no "
                       f"character with a voice to speak with")
    return out


def direction_problems(table: Path) -> list[str]:
    """One line per `voice-tones` row of the file whose direction is not in
    `tones.plain_direction`'s form, read as written; none when missing."""
    if not table.is_file():
        return []
    out: list[str] = []
    with table.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            direction = row.get("direction") or ""
            if direction != tones.plain_direction(direction):
                out.append(f"characters: voice-tones {row.get('path')} has the direction "
                           f"{direction!r}, written {tones.plain_direction(direction)!r}")
    return out


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    found: list[str] = []
    table = characters.Table()
    for item in layout.ancestry(layer):
        path = layout.place(item.id, "characters")
        try:
            data = raw(path)
        except ValueError as error:
            found.append(f"characters: {error}")
            continue
        own = characters.from_json(data)
        found += characters.problems(characters.Table(), data)
        table.characters.update(own.characters)
        table.groups.update(own.groups)
    found += characters.problems(table)
    # The layer's set alone (plan/261126-1044/D13).
    for item in [layout.layer(layer), *(child for child in layout.descendants(layer)
                                        if layout.head(child.id) == layout.head(layer))]:
        found += row_problems(tones.read_rows(layout.place(item.id, "voice-tones")), table)
        found += direction_problems(layout.place(item.id, "voice-tones"))
    for line in found:
        print(line)
    print(f"characters: {len(found)} problems, {len(table.characters)} characters")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
