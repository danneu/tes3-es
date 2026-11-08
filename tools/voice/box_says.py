"""The Say lines whose clip speaks the MessageBox before them.

Most script Says are subtitled with what their clip speaks. A few are not:
WolfDoorScript shows the riddle in a MessageBox and then plays
`Say "vo\\misc\\wolfdoor.mp3","A booming voice calls out."`, whose clip
speaks the whole riddle while the subtitle only names the sound. The
layer's `voice-box-says` table lists such a Say by its script and clip, and
the voice tools then take the clip's English and Spanish from that box's
message, never from the subtitle, which stays as the game shows it
(tools/voice/ui/catalog.py#say_text). The box is found by position, not
copied here: the nearest MessageBox above the Say in its block
(tools/voice/ui/catalog.py#parse_says), so an edit of the box reaches the
clip's line as any edit of a record does. The `box-says` check holds each
row to a Say that has such a box in both languages
(tools/checks/box_says.py).

This module only reads the table, so the catalog, voice-text, voice-stale
and the check read it one way.
"""
from __future__ import annotations

from dataclasses import dataclass, fields
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tools.layout import Tree


@dataclass(frozen=True)
class Row:
    """One linked Say: the `script` id that plays it, the `clip` as its Say
    names it under the VO tree, and a `note` saying why."""
    script: str
    clip: str
    note: str


HEADER: tuple[str, ...] = tuple(field.name for field in fields(Row))


def read(table: Path) -> list[Row]:
    """The table's rows in file order; [] when the file is missing. A field
    is taken as written, but for its outer spaces. Raise ValueError naming
    the line for a header other than `HEADER` or a row of another width."""
    if not table.is_file():
        return []
    lines = table.read_text(encoding="utf-8").splitlines()
    if not lines or tuple(lines[0].split("\t")) != HEADER:
        raise ValueError(f"{table}:1: the header must be {' '.join(HEADER)}")
    rows: list[Row] = []
    for number, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        cells = line.split("\t")
        if len(cells) != len(HEADER):
            raise ValueError(f"{table}:{number}: {len(cells)} fields, the header has "
                             f"{len(HEADER)}")
        rows.append(Row(*(cell.strip() for cell in cells)))
    return rows


def tables(layout: Tree, layer: str) -> list[Path]:
    """The `voice-box-says` tables of `layer`'s ancestry, parents first,
    whether or not each exists: a mod's copy of a script plays its
    parent's clip, so the parent's rows hold for it too."""
    return [layout.place(each.id, "voice-box-says") for each in layout.ancestry(layer)]
