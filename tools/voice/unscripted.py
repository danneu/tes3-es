"""The text of the voice clips no record plays (TOOL-0598).

A clip in the English VO tree that no DialogueInfo or script Say line
names has no record to hold its words: the game may play the same speech
another way (A2-6_Azura_01 is the sound of a video), or not at all. The
layer's `voice-unscripted` table gives such a clip its English, its Spanish
and where each came from, so voice-ui can show and voice it like any line
(tools/voice/ui/catalog.py#build). A clip a record plays takes its text from
the record and `said.tsv` (DEC-0538), never from here; the `unscripted`
check holds the table to that (tools/checks/unscripted.py).

This module only reads and writes the table, so the catalog, the check and
`just transcribe` (tools/voice/transcribe.py) read it one way.
"""
from __future__ import annotations

from dataclasses import astuple, dataclass, fields, replace
import os
from pathlib import Path


@dataclass(frozen=True)
class Row:
    """One clip's texts: `path` as voice-ui shows it under the VO tree,
    `english` what the recording says, `spanish` the line's Spanish,
    `english_source` who wrote the English down, `plays` what plays the
    clip in game ("unused" if nothing does), and a free `note`."""
    path: str
    english: str
    spanish: str
    english_source: str
    plays: str
    note: str = ""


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


def write(table: Path, rows: list[Row]) -> None:
    """Write the table whole, sorted by path ignoring case, so a reader never
    sees half of it. Raise ValueError for a field holding a tab or a line
    break, which the format cannot hold."""
    for row in rows:
        for value in astuple(row):
            if "\t" in value or "\n" in value or "\r" in value:
                raise ValueError(f"{row.path}: a field holds a tab or a line break")
    ordered = sorted(rows, key=lambda row: row.path.casefold())
    text = "".join("\t".join(cells) + "\n"
                   for cells in [HEADER, *(astuple(row) for row in ordered)])
    table.parent.mkdir(parents=True, exist_ok=True)
    temporary = table.with_name(f"{table.name}.{os.getpid()}.tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, table)


def set_english(rows: list[Row], path: str, english: str, source: str) -> list[Row]:
    """`rows` with `path`'s English and its source set, its other fields as
    they were; a path with no row gets a new one, the rest of it empty for
    a person to fill. Paths compare ignoring case."""
    folded = path.casefold()
    for index, row in enumerate(rows):
        if row.path.casefold() == folded:
            return [*rows[:index], replace(row, english=english, english_source=source),
                    *rows[index + 1:]]
    return [*rows, Row(path, english, "", source, "")]
