"""Annotate the OpenMW Launcher Content Files screenshot with load-order groups.

Usage: python3 annotate.py <setup> <source.png> <output.png>
<setup> names a table in SETUPS: the groups of rows the screenshot shows.
The source may be a glob; the first match is used. The source is only read.
"""

import glob
import sys
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

Color = tuple[int, int, int]

BLUE: Color = (125, 200, 255)  # sky blue, distinct from the checkbox blue (21, 96, 211)
ORANGE: Color = (255, 160, 60)


@dataclass(frozen=True)
class Group:
    label: str
    rows: int  # visible rows in this group
    color: Color
    open_top: bool = False  # the group continues above the visible area
    open_bottom: bool = False  # the group continues below the visible area


# One table per screenshot: its rows, top to bottom. An unlabelled group
# (builtin.omwscripts, OpenMW's own file) gets no box.
SETUPS: dict[str, list[Group]] = {
    # Everything on, list scrolled to the top.
    "full": [
        Group("", 1, BLUE),
        Group("Inglés: juego base", 2, BLUE),
        Group("Inglés: plugins oficiales", 8, BLUE),
        Group("Inglés: mods", 2, BLUE),
        Group("Español: juego base", 4, ORANGE),
        Group("Español: mods", 3, ORANGE),
        Group("Español: plugins oficiales", 2, ORANGE, open_bottom=True),
    ],
    # The game and tes3-es only.
    "minimal": [
        Group("", 1, BLUE),
        Group("Inglés: juego base", 2, BLUE),
        Group("Español: juego base", 4, ORANGE),
    ],
}

LIST_WIDTH = 1298  # px, the list's width in a launcher window of this size
# A note above the launcher's language dropdown; empty draws none. The
# dropdown only sets the text encoding, and English and Spanish share one,
# so the pictures carry no note.
LANGUAGE_NOTE = ""

FONT_PATH ="/System/Library/Fonts/Helvetica.ttc"
FONT_INDEX = 1  # Helvetica Bold
FONT_SIZE = 36

PROBE_X = 1300  # a column inside the list where rows are empty
ROW_SHADES: set[Color] = {(23, 23, 23), (34, 34, 34)}  # alternating row backgrounds
MIN_ROW_HEIGHT = 40

BRACKET_GAP = 10  # px between the bracket and the scrollbar
TICK = 18  # length of the bracket's end ticks
INSET = 7  # vertical inset so adjacent brackets do not touch
LINE = 4
LABEL_GAP = 18  # px between label and bracket


def find_rows(img: Image.Image) -> list[tuple[int, int]]:
    """Return (top, bottom) of each list row, from runs of the row backgrounds."""
    rows: list[tuple[int, int]] = []
    start: int | None = None
    prev: Color | None = None
    for y in range(img.height + 1):
        c: Color | None = img.getpixel((PROBE_X, y)) if y < img.height else None  # type: ignore[assignment]
        if c != prev:
            if prev in ROW_SHADES and start is not None and y - start >= MIN_ROW_HEIGHT:
                rows.append((start, y - 1))
            start, prev = y, c
    return rows


def find_scrollbar_left(img: Image.Image, y: int) -> int:
    """Return the first x right of PROBE_X where the row background ends."""
    bg = img.getpixel((PROBE_X, y))
    x = PROBE_X
    while img.getpixel((x, y)) == bg:
        x += 1
    return x


def main(setup: str, src_pattern: str, out_path: str) -> None:
    groups = SETUPS[setup]
    src = sorted(glob.glob(src_pattern))[0]
    img = Image.open(src).convert("RGB")
    rows = find_rows(img)
    total = sum(g.rows for g in groups)
    # A short list leaves an empty area below its last row, which reads as
    # one more run of row background: more rows than the groups is fine.
    if len(rows) < total:
        raise SystemExit(f"found {len(rows)} rows, groups cover {total}: {rows}")
    # The last row can share its shade with that empty area and run into
    # it, so no row is taller than the step between two rows.
    step = rows[2][0] - rows[1][0]
    rows = [(top, min(bottom, top + step - 1)) for top, bottom in rows]

    bracket_x = find_scrollbar_left(img, rows[0][0] + 20) - BRACKET_GAP
    edge_y = rows[1][0] + 2  # a pixel line above the row's checkbox and text
    left = next(x for x in range(img.width) if img.getpixel((x, edge_y)) in ROW_SHADES) + 6
    font = ImageFont.truetype(FONT_PATH, FONT_SIZE, index=FONT_INDEX)
    draw = ImageDraw.Draw(img)

    i = 0
    for g in groups:
        top = rows[i][0] + INSET
        bottom = rows[i + g.rows - 1][1] - INSET
        i += g.rows
        if not g.label:
            continue
        x = bracket_x
        h = LINE // 2
        # A box around the group's rows; an open side means the group continues.
        draw.line([(left, top), (left, bottom)], fill=g.color, width=LINE)
        draw.line([(x, top), (x, bottom)], fill=g.color, width=LINE)
        if g.open_bottom:
            for ax in (left, x):
                draw.polygon([(ax, bottom + 8), (ax - 11, bottom - 12), (ax + 11, bottom - 12)], fill=g.color)
        else:
            draw.line([(left - h, bottom), (x + h, bottom)], fill=g.color, width=LINE)
        if g.open_top:
            for ax in (left, x):
                draw.polygon([(ax, top - 8), (ax - 11, top + 12), (ax + 11, top + 12)], fill=g.color)
        else:
            draw.line([(left - h, top), (x + h, top)], fill=g.color, width=LINE)
        mid = (top + bottom) / 2
        draw.text((x - TICK - LABEL_GAP, mid), g.label, font=font, fill=g.color, anchor="rm")

    # The language dropdown sits at a fixed place above the list's top right
    # corner.
    # Measured from the list's left edge: a scrollbar moves `bracket_x`.
    list_right = left - 6 + LIST_WIDTH
    top0 = rows[0][0]
    pad = 14  # room between the dropdown and its box, so it reads as a note
    box = (list_right - 252 - pad, top0 - 76 - pad, list_right - 78 + pad, top0 - 38 + pad)
    if LANGUAGE_NOTE:
        draw.rounded_rectangle(box, radius=12, outline=ORANGE, width=LINE)
        # The note sits above the box, off the line of the launcher's own controls.
        draw.text((box[2], box[1] - 10), LANGUAGE_NOTE, font=font, fill=ORANGE, anchor="rd")

    img.save(out_path)
    print(f"rows {rows[0]}..{rows[-1]}, bracket x {bracket_x}, saved {out_path}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
