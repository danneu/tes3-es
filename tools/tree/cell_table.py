"""The cell-names table as the tools read it: its rows, the Spanish names
and every shown name.

A layer's `cell-names` part (tools/layout.py#PARTS) maps each cell whose
shown name differs to that name: UTF-8, LF, no BOM, one
`english<TAB>spanish` row per cell, a line starting with `#` a comment
(plan/261112-1733/D1). tools/tree/cell_names.py checks it and
tools/tree/cel_files.py writes the `.cel` files from it.

A tool that needs a Spanish cell name takes it from here, never from a Cell
record, whose name goes back to English at research/2 roadmap C1
(plan/261112-1915/D1, D3). This module reads only the table: no English
dump and no aligned table, so a check that runs beside `align` may call it
(tools/checks/runner.py#BESIDE_ALIGN). For a mod layer with donors
(tools/layout.py#Layer.donors, TOOL-0904) it reads the donors' tables too,
and the layer's pinned English mod, which says which of their rows are
for its cells (`offered`).
"""
from __future__ import annotations

import codecs
from collections.abc import Iterable
from dataclasses import dataclass, replace
from pathlib import Path

from tools.layout import Tree, tree

COMMENT = "#"
PART = "cell-names"


@dataclass(frozen=True)
class Row:
    """One cell: its English name as the masters spell it, the name shown."""
    english: str
    spanish: str
    where: str


@dataclass(frozen=True)
class Problem:
    kind: str
    where: str
    detail: str

    def line(self) -> str:
        return f"cell-names: {self.kind} {self.where} -- {self.detail}"


class Refused(ValueError):
    """The table cannot be read: one line per reason."""

    def __init__(self, lines: list[str]) -> None:
        super().__init__("\n".join(lines))
        self.lines = lines


def parse(data: bytes, name: str) -> tuple[list[Row], list[Problem]]:
    """The rows of the table's bytes, and each break of its format (I0).

    A key keeps its exact spelling, which a `.cel` key needs
    (plan/261112-1733/D2), so no field is stripped or folded.
    """
    problems: list[Problem] = []
    if data.startswith(codecs.BOM_UTF8):
        problems.append(Problem("format", f"{name}:1", "starts with a byte order mark"))
        data = data[len(codecs.BOM_UTF8):]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        return [], [*problems, Problem("format", name, f"not UTF-8 at byte {error.start}")]
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    rows: list[Row] = []
    for number, body in enumerate(lines, 1):
        where = f"{name}:{number}"
        if body.endswith("\r"):
            problems.append(Problem("format", where, "a CR LF line end"))
            body = body[:-1]
        if body.startswith(COMMENT):
            continue
        fields = body.split("\t")
        if len(fields) != 2:
            problems.append(Problem("format", where,
                                    f"{len(fields)} fields, not english<TAB>spanish"))
        elif not all(fields):
            problems.append(Problem("format", where, "an empty field"))
        else:
            rows.append(Row(fields[0], fields[1], where))
    return rows, problems


def own_rows(layer: str | None, layout: Tree | None = None) -> list[Row]:
    """The rows of the layer's own table, none when it has no part of its
    own (a mod layer whose mod adds no cell it names, TOOL-0635), or Refused
    naming each line the reader cannot read: `parse` skips a broken row,
    which would drop it unseen. `layout` defaults to the checkout's tree."""
    layout = layout or tree()
    item = layout.layer(layer)
    if not layout.has(item.id, PART):
        return []
    return read(layout.path(item.id, PART))


def read(path: Path) -> list[Row]:
    """The rows of the table at `path`, or Refused naming each broken line."""
    rows, problems = parse(path.read_bytes(), path.name)
    if problems:
        raise Refused([problem.line() for problem in problems])
    return rows


def offered(layer: str | None, layout: Tree | None = None) -> dict[str, Row]:
    """English name -> the row a donor layer's own table (`Layer.donors`)
    has for it, the first donor's that has one, for each interior, named
    exterior and region the layer's English mod names exactly so. `where`
    names the donor. Refused on a donor's row the reader cannot read."""
    layout = layout or tree()
    item = layout.layer(layer)
    rows = {row.english: replace(row, where=f"{donor}/{row.where}")
            for donor in reversed(item.donors) for row in own_rows(donor, layout)}
    if not rows:
        return {}
    from tools.mods import source as mod_source
    from tools.tree import cell_names
    names = cell_names.mod_names(mod_source.load(layout, item.id, world=False).records)
    return {name: rows[name] for name in names.values() if name in rows}


def donated(layer: str | None, layout: Tree | None = None) -> list[Row]:
    """The rows the layer takes from its donors (`offered`): those of the
    cells it neither has a row for nor keeps English by a
    `cell-names-kept` row (tools/mods/cells.py#read_kept)."""
    layout = layout or tree()
    rows = offered(layer, layout)
    if not rows:
        return []
    from tools.mods.cells import read_kept
    kept = read_kept(layout, layout.layer(layer).id)
    own = {row.english for row in own_rows(layer, layout)}
    return [row for name, row in rows.items() if name not in own and kept.key(name) not in kept]


def repeated(layer: str | None, layout: Tree | None = None) -> list[tuple[Row, Row]]:
    """The layer's own rows that say what a donor's gives without them,
    each with the donor's: the gate refuses them
    (tools/tree/cell_names.py#mod_main) and `prune` deletes them."""
    rows = offered(layer, layout)
    return [(row, rows[row.english]) for row in (own_rows(layer, layout) if rows else [])
            if row.english in rows and rows[row.english].spanish == row.spanish]


def prune(layout: Tree, layer: str) -> list[str]:
    """Delete the layer's `repeated` rows; the English names of their cells."""
    gone = [row for row, _given in repeated(layer, layout)]
    if gone:
        path = layout.path(layer, PART)
        lines = {f"{row.english}\t{row.spanish}" for row in gone}
        path.write_text("".join(line + "\n" for line in
                                path.read_text(encoding="utf-8").splitlines()
                                if line not in lines), encoding="utf-8")
    return [row.english for row in gone]


def layer_rows(layer: str | None, layout: Tree | None = None) -> list[Row]:
    """Every row the layer's cells show by: its own (`own_rows`) and those
    its donors give (`donated`), sorted by the English."""
    given = donated(layer, layout)
    rows = own_rows(layer, layout)
    return sorted([*rows, *given], key=lambda row: row.english) if given else rows


def rows_of(layer: str | None, layout: Tree | None = None) -> list[Row]:
    """The layer's rows for its `.cel` files (`layer_rows`), or Refused. The
    root layer must have a table; a mod layer may have none, and then ships
    no `.cel` (plan/261113-0007/D5) unless a donor gives it a row. `layout`
    defaults to the checkout's tree."""
    layout = layout or tree()
    item = layout.layer(layer)
    if item.id == layout.root_id:
        return read(layout.path(item.id, PART))
    return layer_rows(item.id, layout)


def spanish_names(layer: str | None) -> list[str]:
    """The Spanish cell names of the layer's own table, in table order: the
    names a translator wrote, for the tools that check our text
    (plan/261112-1915/D2). Refused on a row the reader cannot read."""
    return [row.spanish for row in own_rows(layer)]


def shown_names(layer: str | None, master_names: Iterable[str]) -> list[str]:
    """The name the game shows for each of `master_names`, the masters'
    interiors and named exteriors as they spell them: a row's value when the
    name is a key, else the name itself, in the order given
    (plan/261112-1915/D1, I3). The tables of the layer's ancestry all load,
    as their `.cel` files do, so a nearer layer's row wins. The caller
    passes the names (`tools/tree/cell_names.py#shown`), so this module
    still reads no dump. Refused on a row the reader cannot read."""
    layout = tree()
    shown: dict[str, str] = {}
    for item in layout.ancestry(layer):
        shown.update((row.english, row.spanish) for row in layer_rows(item.id))
    return [shown.get(name, name) for name in master_names]


def shown_by_key(layer: str | None) -> dict[str, str]:
    """Folded English name -> the shown name, for each row of the layer's
    ancestry (a nearer layer's row wins, as in `shown_names`): what a
    writer is told a `speaker_cell` or cell filter shows as. Refused on a
    row the reader cannot read."""
    layout = tree()
    shown: dict[str, str] = {}
    for item in layout.ancestry(layer):
        shown.update((row.english.lower(), row.spanish) for row in layer_rows(item.id))
    return shown


def texts(layer: str | None) -> list[tuple[str, str]]:
    """(location, Spanish name) for each of `spanish_names`, located as a
    Cell record was, `Cell:<name>`, so a skip, keep or nofix row naming a
    cell keeps matching (plan/261112-1915/D3)."""
    return [(f"Cell:{name}", name) for name in spanish_names(layer)]
