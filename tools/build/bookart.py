"""Redraw the scroll maps from Bethesda's originals, with Spanish labels.

Each map in the layer's `bookart` table is read from the English game's
archives under MW_DATA, so no Bethesda or upstream art is committed. Its
English labels are cleared (`erase` takes each ink blob of a letter's size
wholly inside a box, so the coast or road a label touches stays; `scrub`
clears a box outright), the ink is traced to SVG with potrace at SCALE
times the original, the direction arrows are redrawn, and the Spanish labels
are set as outlines of the layer's font, each clearing the ink within HALO
of its letters. The drawing is cropped to its ink and rendered straight to
a power-of-two DDS: OpenMW cannot load a compressed texture of another size
(OpenSceneGraph resizes it; references/openmw f4bec41,
components/myguiplatform/myguitexture.cpp#OSGTexture::loadFromFile).

OpenMW draws a book image into the box its `<IMG>` tag names
(apps/openmw/mwgui/formatting.cpp#ImageElement::ImageElement), so the tool
sets every tag that shows a map to the crop's shape, as large as fits
MAX_BOX, and names the file outright. The texture is about twice the box
on each side: UI images have no mipmaps (the same loadFromFile), so a much
larger one breaks thin lines when shrunk, and a Retina screen shows two
pixels per unit.

A mod layer has no table: its pictures are SVG drawings in its
`picture-svg` part, their words already outlines of our font. Drawing the
layer renders each to the same path in its `pictures` part (`draw_svgs`,
TOOL-0921) and needs only rsvg-convert and magick; its book tags are
written by hand, with the box it prints.

Usage: python3 -m tools.build.bookart [--layer ID] [--check] [--only MAP] [--preview DIR]
                                      [--table TSV] [--draft]

`--draft --preview DIR` with `--table` lays out a map from a draft table
and writes only its preview, leaving the layer untouched.

Drawing needs MW_DATA and potrace, rsvg-convert and magick on PATH
(`nix develop` has the first two). `--check` draws nothing and needs only
MW_DATA: it fails on a bad row, a label that names no place, a label under
MIN_SIZE, a label whose letters leave the original's canvas (the crop stops
at its edge, so they would be cut off; drawing refuses one too), a map file
with no rows or not a power of two, and a tag that shows a map in a box over
MAX_BOX. It ends on a `bookart: N problems, M maps`
line, and runs in `just check` (tools/checks/runner.py#layer_commands).
"""
from __future__ import annotations

import argparse
import base64
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

from tools.layout import Tree, tree
from tools.tree import cell_table

SCALE = 4
INK = '#2a1c0e'
# Paper kept clear around every letter, in original pixels.
HALO = 2.0
# The smallest label size, in original pixels: Fort Moonmoth at 8 could
# not be read in game.
MIN_SIZE = 10
# The largest box a map gets. The scroll lays its text out 390 units wide
# (apps/openmw/mwgui/scrollwindow.cpp#ScrollWindow::setPtr) and shows 235
# tall (files/data/mygui/openmw_scroll.layout); 214 leaves the title line
# above the map, so the whole map shows without scrolling.
MAX_BOX = (377, 214)
# Degrees every arrow turns clockwise about its middle: an arrow square to
# the page reads as a letter, and a tilted one is easier to notice.
TILT = 15
# Paper kept around the drawing when it is cropped, in original pixels.
MARGIN = 4
ARCHIVES = ('Morrowind.bsa', 'Tribunal.bsa', 'Bloodmoon.bsa')
KINDS = {'erase': 4, 'scrub': 4, 'keep': 4, 'arrow': 4, 'label': 4, 'text': 4}
ANCHORS = ('start', 'middle', 'end')
# A label's look, an optional word after its anchor. The stone map's
# English is white letters on a faint tan glow, and ours keeps that look.
STYLES = {'glow': ('white', '#b5a67b')}
# The words a label may put before a place: "a la Puerta Espiritual".
DIRECTIONS = ('a la ', 'al ', 'hacia ', 'a ')
IMG = re.compile(r'<IMG\b[^>]*>', re.IGNORECASE)


def attribute(tag: str, name: str) -> str | None:
    found = re.search(rf'\b{name}\s*=\s*"([^"]*)"', tag, re.IGNORECASE)
    return found.group(1) if found else None


@dataclass(frozen=True)
class Row:
    map: str
    kind: str
    numbers: tuple[float, ...]
    anchor: str
    text: str
    line: int
    style: str = ''

    @property
    def lines(self) -> list[str]:
        return self.text.split('|')


def read_table(path: Path) -> dict[str, list[Row]]:
    """The rows of each map, in table order."""
    maps: dict[str, list[Row]] = {}
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        cells = line.split('\t')
        where = f'{path.name}:{number}'
        if len(cells) != 4 or cells[1] not in KINDS or not cells[0] or not cells[3].strip():
            raise ValueError(f'{where}: want map, kind ({", ".join(KINDS)}), numbers and text')
        words = cells[2].split()
        anchor = style = ''
        if cells[1] in ('label', 'text'):
            if words and words[-1] in STYLES:
                style = words.pop()
            anchor = words.pop() if words else ''
            if anchor not in ANCHORS:
                raise ValueError(f'{where}: a {cells[1]} ends its numbers with {", ".join(ANCHORS)}')
        try:
            numbers = tuple(float(word) for word in words)
        except ValueError:
            raise ValueError(f'{where}: "{cells[2]}" is not numbers') from None
        if len(numbers) != KINDS[cells[1]]:
            raise ValueError(f'{where}: a {cells[1]} takes {KINDS[cells[1]]} numbers')
        maps.setdefault(cells[0], []).append(
            Row(cells[0], cells[1], numbers, anchor, cells[3], number, style))
    return maps


def place(text: str) -> str:
    """The place a label names: its lines joined, less a leading direction."""
    joined = ' '.join(part.strip() for part in text.split('|'))
    for word in DIRECTIONS:
        if joined.startswith(word):
            return joined[len(word):]
    return joined


TOPIC = re.compile(r'"id":\s*"((?:[^"\\]|\\.)*)",\s*"dialogue_type":\s*"Topic"')


def head(path: Path, pattern: re.Pattern[str]) -> str | None:
    """The first match in a record file's head: a topic's id comes before
    the bulk of the file."""
    with path.open(encoding='utf-8') as handle:
        found = pattern.search(handle.read(2048))
    return json.loads(f'"{found.group(1)}"') if found else None


def place_names(plugins: Path, terms: Path, cells: Iterable[str]) -> set[str]:
    """Our names of places: `cells`, the Spanish cell and region names of the
    cell-names table (and each part of one, so the town before the comma and
    a quarter after it, as in "Vivec, Hlaalu"; plan/261112-1915/D2), dialogue
    topics (Foyada Mamaea is only a topic) and the place terms. A Cell or
    Region record keeps its English name (DEC-0634), so none is read here."""
    names: set[str] = set()
    for name in cells:
        names.update({name, *name.split(', ')})
    for path in plugins.glob('*/*_Dialogue/*.json'):
        names.add(head(path, TOPIC) or '')
    for term in json.loads(terms.read_text(encoding='utf-8'))['terms']:
        if term['id'].endswith('.place'):
            names.add(term['spanish']['preferred'])
    return {name for name in names if name}


@dataclass(frozen=True)
class Tag:
    path: Path
    record: str
    tag: str
    map: str

    @property
    def box(self) -> tuple[int, int]:
        return int(attribute(self.tag, 'WIDTH') or 0), int(attribute(self.tag, 'HEIGHT') or 0)


def shown(src: str, width: str, height: str, maps: set[str]) -> str | None:
    """The map an `<IMG>` tag shows, found as OpenMW finds it: by its name,
    else by its name with the box size appended
    (components/misc/resourcehelpers.cpp#correctBookartPath)."""
    stem = src.replace('\\', '/').rsplit('/', 1)[-1].rsplit('.', 1)[0].lower()
    for name in (stem, f'{stem}_{width}_{height}'):
        if name in maps:
            return name
    return None


def book_files(layout: Tree) -> list[Path]:
    """The book records of every layer: a mod layer that edits a scroll
    (Patch for Purists fixes bk_guide_to_balmora) loads over core's tag."""
    out: list[Path] = []
    for layer in layout.ordered():
        if layout.has(layer.id, 'plugins'):
            out += sorted(layout.path(layer.id, 'plugins').glob('**/*Book.json'))
    return out


def tags(files: list[Path], maps: set[str]) -> list[Tag]:
    """Every book `<IMG>` tag that shows one of the maps."""
    out: list[Tag] = []
    for path in files:
        for rec in json.loads(path.read_text(encoding='utf-8')):
            for tag in IMG.findall(rec.get('text') or ''):
                name = shown(attribute(tag, 'SRC') or '', attribute(tag, 'WIDTH') or '',
                             attribute(tag, 'HEIGHT') or '', maps)
                if name:
                    out.append(Tag(path, rec['id'], tag, name))
    return out


def dds_size(data: bytes) -> tuple[int, int]:
    height, width = struct.unpack('<II', data[12:20])
    return width, height


def power_of_two(n: int) -> bool:
    return n > 0 and n & (n - 1) == 0


def textures(folder: Path) -> dict[str, Path]:
    return {path.stem.lower(): path for path in sorted(folder.glob('*.dds'))}


def problems(layout: Tree, layer: str, maps: dict[str, list[Row]],
             data: Path | None) -> list[str]:
    """What `--check` fails on. The edge check reads the originals from
    `data`, the English Data Files."""
    plugins = layout.path(layer, 'plugins')
    names = place_names(plugins, layout.path(layer, 'terms'),
                        cell_table.spanish_names(layer))
    out: list[str] = []
    for rows in maps.values():
        for row in rows:
            where = f'bookart.tsv:{row.line}'
            if row.kind not in ('label', 'text'):
                continue
            if row.numbers[2] < MIN_SIZE:
                out.append(f'{where}: "{row.text}" is under the {MIN_SIZE} px a label needs')
            if row.kind == 'label' and place(row.text) not in names:
                out.append(f'{where}: "{place(row.text)}" is no cell, region, topic or place term')
    if data is None:
        out.append('MW_DATA is not set; the edge check reads the original maps')
    else:
        font = Font(layout.path(layer, 'font').with_suffix('.ttf'))
        for stem, rows in maps.items():
            out += off_map(rows, font, *dds_size(original(data, stem)))
    files = textures(layout.path(layer, 'assets') / 'Bookart')
    for name, path in files.items():
        size = dds_size(path.read_bytes())
        if name not in maps:
            out.append(f'{path.name} has no rows in bookart.tsv')
        elif not all(power_of_two(n) for n in size):
            out.append(f'{path.name} is {size}, not a power of two on each side')
    out += [f'{name} has rows but no texture' for name in maps if name not in files]
    found = tags(book_files(layout), set(maps))
    for tag in found:
        width, height = tag.box
        if width > MAX_BOX[0] or height > MAX_BOX[1]:
            out.append(f'{tag.record}: {tag.tag} is over the {MAX_BOX[0]}x{MAX_BOX[1]} box')
    out += [f'{name}: no book shows it' for name in maps if name not in {t.map for t in found}]
    return out


# --- Drawing ---------------------------------------------------------------


def archived(archive: Path, name: str) -> bytes | None:
    """One file of a Morrowind BSA, or None: a header, each file's size and
    offset, the name offsets, the names, the hashes, then the data."""
    with archive.open('rb') as handle:
        _, hash_offset, count = struct.unpack('<III', handle.read(12))
        records = struct.unpack(f'<{2 * count}I', handle.read(8 * count))
        offsets = struct.unpack(f'<{count}I', handle.read(4 * count))
        block = handle.read(hash_offset - 12 * count)
        for i, start in enumerate(offsets):
            if block[start:block.index(b'\0', start)].decode('cp1252').lower() == name:
                size, offset = records[2 * i], records[2 * i + 1]
                handle.seek(12 + hash_offset + 8 * count + offset)
                return handle.read(size)
    return None


def original(data: Path, stem: str) -> bytes:
    for archive in ARCHIVES:
        if (data / archive).exists():
            found = archived(data / archive, f'bookart\\{stem}.dds')
            if found is not None:
                return found
    raise FileNotFoundError(f'bookart\\{stem}.dds is in none of {", ".join(ARCHIVES)} under {data}')


def run(*args: str) -> bytes:
    return subprocess.run(list(args), check=True, capture_output=True).stdout


def blobs(ink: list[bool], width: int, height: int) -> Iterator[list[int]]:
    """The 8-connected ink blobs, as pixel indexes."""
    seen = [False] * len(ink)
    for start, is_ink in enumerate(ink):
        if not is_ink or seen[start]:
            continue
        blob, stack = [], [start]
        seen[start] = True
        while stack:
            p = stack.pop()
            blob.append(p)
            px, py = p % width, p // width
            for nx in (px - 1, px, px + 1):
                for ny in (py - 1, py, py + 1):
                    if 0 <= nx < width and 0 <= ny < height:
                        q = ny * width + nx
                        if ink[q] and not seen[q]:
                            seen[q] = True
                            stack.append(q)
        yield blob


def clear(alpha: bytearray, width: int, height: int, rows: list[Row]) -> None:
    """Clear the English: each letter-sized blob wholly inside an erase box,
    with its faint rim, then every pixel of each scrub box. A road dot is a
    few pixels, so it stays."""
    ink = [a > 115 for a in alpha]
    boxes = [row.numbers for row in rows if row.kind == 'erase']
    for blob in blobs(ink, width, height):
        xs = [p % width for p in blob]
        ys = [p // width for p in blob]
        letter = max(ys) - min(ys) >= 4 or len(blob) >= 12
        inside = any(x0 <= min(xs) and max(xs) <= x1 and y0 <= min(ys) and max(ys) <= y1
                     for x0, y0, x1, y1 in boxes)
        if not (letter and inside):
            continue
        for p in blob:
            px, py = p % width, p // width
            for nx in (px - 1, px, px + 1):
                for ny in (py - 1, py, py + 1):
                    if 0 <= nx < width and 0 <= ny < height and not ink[ny * width + nx]:
                        alpha[ny * width + nx] = 0
            alpha[p] = 0
    for row in rows:
        # A kept box is placed as it is (`kept`), so the trace leaves it out.
        if row.kind in ('scrub', 'keep'):
            x0, y0, x1, y1 = (int(n) for n in row.numbers)
            for y in range(max(0, y0), min(height - 1, y1) + 1):
                for x in range(max(0, x0), min(width - 1, x1) + 1):
                    alpha[y * width + x] = 0


def trace(alpha: bytearray, width: int, height: int, scratch: Path) -> str:
    """The ink as one SVG group of filled paths, at SCALE."""
    raw = scratch / 'alpha.gray'
    raw.write_bytes(bytes(alpha))
    mask = scratch / 'ink.pbm'
    # Upscale smoothly before the threshold so potrace gets clean edges.
    run('magick', '-size', f'{width}x{height}', '-depth', '8', f'gray:{raw}',
        '-filter', 'Lanczos', '-resize', f'{SCALE * 100}%', '-threshold', '45%', '-negate', str(mask))
    traced = scratch / 'ink.svg'
    run('potrace', str(mask), '-s', '--flat', '-t', '6', '-a', '1.0', '-O', '0.4',
        '-W', f'{width * SCALE}pt', '-H', f'{height * SCALE}pt', '-o', str(traced))
    body = traced.read_text(encoding='utf-8')
    group = body[body.index('<g'):body.rindex('</g>') + 4]
    return group.replace('fill="#000000"', f'fill="{INK}"')


class Font:
    """The layer's font, set as outlines, so no renderer needs it."""

    def __init__(self, path: Path) -> None:
        from fontTools.ttLib import TTFont
        font = TTFont(path)
        self.glyphs = font.getGlyphSet()
        self.cmap = font.getBestCmap()
        self.upem = font['head'].unitsPerEm

    def placed(self, text: str, anchor: str) -> list[tuple[str, float]]:
        """Each glyph of a line and its pen position, in font units."""
        names = [self.cmap[ord(c)] for c in text]
        width = sum(self.glyphs[n].width for n in names)
        pen_x = {'start': 0, 'middle': -width / 2, 'end': -width}[anchor]
        out = []
        for n in names:
            out.append((n, pen_x))
            pen_x += self.glyphs[n].width
        return out

    def line(self, text: str, x: float, y: float, size: float, anchor: str, halo: bool) -> str:
        from fontTools.pens.svgPathPen import SVGPathPen
        k = size / self.upem
        parts = []
        for n, pen_x in self.placed(text, anchor):
            pen = SVGPathPen(self.glyphs)
            self.glyphs[n].draw(pen)
            if pen.getCommands():
                parts.append(f'<path transform="translate({pen_x:.1f} 0)" d="{pen.getCommands()}"/>')
        stroke = (f' stroke="black" stroke-width="{2 * HALO * SCALE / k:.0f}" stroke-linejoin="round"'
                  if halo else '')
        return (f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})"{stroke}>'
                f'{"".join(parts)}</g>')

    def extent(self, row: Row) -> tuple[float, float, float, float]:
        """The ink of a label's letters, left, top, right and bottom, in
        original pixels."""
        from fontTools.pens.boundsPen import BoundsPen
        x, y, size, leading = row.numbers
        k = size / self.upem
        boxes = []
        for i, text in enumerate(row.lines):
            for n, pen_x in self.placed(text, row.anchor):
                pen = BoundsPen(self.glyphs)
                self.glyphs[n].draw(pen)
                if pen.bounds:
                    x0, y0, x1, y1 = pen.bounds
                    base = y + i * leading
                    boxes.append((x + (pen_x + x0) * k, base - y1 * k,
                                  x + (pen_x + x1) * k, base - y0 * k))
        return (min(b[0] for b in boxes), min(b[1] for b in boxes),
                max(b[2] for b in boxes), max(b[3] for b in boxes))

    def label(self, row: Row, halo: bool = False) -> str:
        x, y, size, leading = row.numbers
        return ''.join(self.line(text, x * SCALE, (y + i * leading) * SCALE, size * SCALE,
                                 row.anchor, halo) for i, text in enumerate(row.lines))

    def styled(self, row: Row) -> str:
        """A label in its style: the map's ink, or letters on a soft glow."""
        if not row.style:
            return f'<g fill="{INK}">{self.label(row)}</g>'
        fill, glow = STYLES[row.style]
        return (f'<g fill="{glow}" stroke="{glow}" stroke-width="{HALO * SCALE:.0f}" '
                f'opacity="0.5" filter="url(#glow)">{self.label(row)}</g>'
                f'<g fill="{fill}">{self.label(row)}</g>')


def off_map(rows: list[Row], font: Font, width: int, height: int) -> list[str]:
    """The labels whose letters leave the original's canvas: the crop stops
    at its edge, so they would be cut off."""
    out = []
    for row in rows:
        if row.kind not in ('label', 'text'):
            continue
        x0, y0, x1, y1 = font.extent(row)
        if x0 < 0 or y0 < 0 or x1 > width or y1 > height:
            out.append(f'bookart.tsv:{row.line}: "{row.text}" runs past the {width}x{height} map')
    return out


def tilted(numbers: tuple[float, ...]) -> tuple[float, float, float, float]:
    """An arrow's tail and tip, turned TILT degrees clockwise about its middle."""
    x0, y0, x1, y1 = numbers
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    c, s = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))

    def turn(x: float, y: float) -> tuple[float, float]:
        # y grows down, so this turn is clockwise on the page.
        return mx + (x - mx) * c - (y - my) * s, my + (x - mx) * s + (y - my) * c

    return (*turn(x0, y0), *turn(x1, y1))


def arrow(row: Row) -> str:
    """A shaft and a filled head, in the map's ink, turned by TILT."""
    x0, y0, x1, y1 = tilted(row.numbers)
    dx, dy = x1 - x0, y1 - y0
    n = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / n, dy / n
    head, half = 3.6, 2.2
    bx, by = x1 - ux * head, y1 - uy * head
    px, py = -uy * half, ux * half
    tri = ' '.join(f'{x * SCALE:.1f},{y * SCALE:.1f}'
                   for x, y in ((x1, y1), (bx + px, by + py), (bx - px, by - py)))
    return (f'<line x1="{x0 * SCALE:.1f}" y1="{y0 * SCALE:.1f}" x2="{bx * SCALE:.1f}" '
            f'y2="{by * SCALE:.1f}" stroke="{INK}" stroke-width="{1.4 * SCALE}" stroke-linecap="round"/>'
            f'<polygon points="{tri}" fill="{INK}" stroke="{INK}" stroke-width="{0.6 * SCALE}" '
            f'stroke-linejoin="round"/>')


def kept(dds: Path, rows: list[Row], scratch: Path) -> str:
    """Each keep box's original pixels, smoothly upscaled, as an embedded
    image: art no trace can hold, such as the stone map's gold icons."""
    out = []
    for i, row in enumerate(r for r in rows if r.kind == 'keep'):
        x0, y0, x1, y1 = (int(n) for n in row.numbers)
        png = scratch / f'keep{i}.png'
        run('magick', f'{dds}[0]', '-crop', f'{x1 - x0}x{y1 - y0}+{x0}+{y0}', '+repage',
            '-filter', 'Lanczos', '-resize', f'{SCALE * 100}%', str(png))
        data = base64.b64encode(png.read_bytes()).decode()
        out.append(f'<image x="{x0 * SCALE}" y="{y0 * SCALE}" width="{(x1 - x0) * SCALE}" '
                   f'height="{(y1 - y0) * SCALE}" href="data:image/png;base64,{data}"/>')
    return ''.join(out)


def drawing(rows: list[Row], ink: str, font: Font, width: int, height: int) -> str:
    """The SVG body: the ink and kept art, cleared near every label, the
    arrows, the labels."""
    words = [row for row in rows if row.kind in ('label', 'text')]
    w, h = width * SCALE, height * SCALE
    return (f'<mask id="halo" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
            f'<rect width="{w}" height="{h}" fill="white"/>'
            f'<g fill="black">{"".join(font.label(row, halo=True) for row in words)}</g></mask>'
            f'<g mask="url(#halo)">{ink}</g>'
            f'{"".join(arrow(row) for row in rows if row.kind == "arrow")}'
            f'<filter id="glow"><feGaussianBlur stdDeviation="{SCALE}"/></filter>'
            f'{"".join(font.styled(row) for row in words)}')


def svg(body: str, view: tuple[int, int, int, int], size: tuple[int, int]) -> str:
    x, y, w, h = view
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]}" height="{size[1]}" '
            f'viewBox="{x} {y} {w} {h}" preserveAspectRatio="none">{body}</svg>')


def render(source: str, size: tuple[int, int], scratch: Path, name: str) -> Path:
    path = scratch / f'{name}.svg'
    path.write_text(source, encoding='utf-8')
    out = scratch / f'{name}.png'
    run('rsvg-convert', '-w', str(size[0]), '-h', str(size[1]), '-o', str(out), str(path))
    return out


def crop(png: Path, width: int, height: int) -> tuple[int, int, int, int]:
    """The drawing's ink, plus MARGIN, within the canvas, at SCALE."""
    box = run('magick', str(png), '-alpha', 'extract', '-threshold', '5%', '-format', '%@',
              'info:').decode()
    size, x, y = box.split('+')
    w, h = (int(n) for n in size.split('x'))
    m = MARGIN * SCALE
    x0, y0 = max(0, int(x) - m), max(0, int(y) - m)
    x1, y1 = min(width * SCALE, int(x) + w + m), min(height * SCALE, int(y) + h + m)
    return x0, y0, x1 - x0, y1 - y0


def fit(view: tuple[int, int, int, int]) -> tuple[int, int]:
    """The largest box of the crop's shape within MAX_BOX."""
    _, _, w, h = view
    k = min(MAX_BOX[0] / w, MAX_BOX[1] / h)
    return round(w * k), round(h * k)


def texture_size(box: tuple[int, int]) -> tuple[int, int]:
    """The smallest power of two at least twice the box, each side."""
    def side(n: int) -> int:
        size = 1
        while size < 2 * n:
            size *= 2
        return size
    return side(box[0]), side(box[1])


def retag(tag: str, stem: str, box: tuple[int, int]) -> str:
    """The tag naming the file outright, in the new box."""
    src = attribute(tag, 'SRC') or ''
    folder, _, base = src.replace('/', '\\').rpartition('\\')
    ext = base.rsplit('.', 1)[1] if '.' in base else 'dds'
    named = f'{folder}\\{stem}.{ext}' if folder else f'{stem}.{ext}'
    out = re.sub(r'(\bSRC\s*=\s*")[^"]*(")', lambda m: m.group(1) + named + m.group(2), tag,
                 flags=re.IGNORECASE)
    out = re.sub(r'(\bWIDTH\s*=\s*")\d+(")', rf'\g<1>{box[0]}\g<2>', out, flags=re.IGNORECASE)
    return re.sub(r'(\bHEIGHT\s*=\s*")\d+(")', rf'\g<1>{box[1]}\g<2>', out, flags=re.IGNORECASE)


def write_tags(found: list[Tag], stem: str, box: tuple[int, int]) -> None:
    """Rewrite the map's tags in the plugin files as text, so the files keep
    their formatting."""
    for tag in found:
        new = retag(tag.tag, stem, box)
        if new == tag.tag:
            continue
        text = tag.path.read_text(encoding='utf-8')
        old_raw = json.dumps(tag.tag, ensure_ascii=False)[1:-1]
        new_raw = json.dumps(new, ensure_ascii=False)[1:-1]
        if old_raw in text:
            tag.path.write_text(text.replace(old_raw, new_raw), encoding='utf-8')


def draw(stem: str, rows: list[Row], data: Path, font: Font, target: Path, scratch: Path,
         preview: Path | None) -> tuple[int, int]:
    dds = scratch / f'{stem}.dds'
    dds.write_bytes(original(data, stem))
    width, height = (int(n) for n in run('magick', 'identify', '-format', '%w %h',
                                         f'{dds}[0]').decode().split())
    cut = off_map(rows, font, width, height)
    if cut:
        raise SystemExit('\n'.join(f'bookart: {line}' for line in cut))
    alpha = bytearray(run('magick', str(dds), '-alpha', 'extract', '-depth', '8', 'gray:-'))
    clear(alpha, width, height, rows)
    body = drawing(rows, trace(alpha, width, height, scratch) + kept(dds, rows, scratch), font,
                   width, height)
    full = (width * SCALE, height * SCALE)
    view = crop(render(svg(body, (0, 0, *full), full), full, scratch, f'{stem}.full'),
                width, height)
    box = fit(view)
    size = texture_size(box)
    png = render(svg(body, view, size), size, scratch, stem)
    run('magick', str(png), '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=0',
        str(target))
    if preview is not None:
        preview.mkdir(parents=True, exist_ok=True)
        # As a Retina screen shows it: two pixels per unit of the box.
        shutil.copy(render(svg(body, view, (2 * box[0], 2 * box[1])), (2 * box[0], 2 * box[1]),
                           scratch, f'{stem}.preview'), preview / f'{stem}.png')
    return box


def draw_svgs(source: Path, target: Path, scratch: Path) -> list[tuple[str, tuple[int, int]]]:
    """Render each SVG under `source` to a DDS on the same path under
    `target`; returns each one's path and the largest box of its shape that
    fits a scroll."""
    out: list[tuple[str, tuple[int, int]]] = []
    for path in sorted(source.rglob('*.svg')):
        text = path.read_text(encoding='utf-8')
        x, y, w, h = (int(n) for n in (attribute(text, 'viewBox') or '').split())
        box = fit((x, y, w, h))
        png = render(text, texture_size(box), scratch, 'picture')
        made = target / path.relative_to(source).with_suffix('.dds')
        made.parent.mkdir(parents=True, exist_ok=True)
        # Uncompressed: DXT5 blocks leave specks of other colors in a thin
        # colored stroke, as the treasure map's X.
        run('magick', str(png), '-define', 'dds:compression=none', '-define', 'dds:mipmaps=0',
            str(made))
        out.append((made.relative_to(target).as_posix(), box))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default=None)
    parser.add_argument('--check', action='store_true', help='check the table; draw nothing')
    parser.add_argument('--only', action='append', default=[], help='draw only this map')
    parser.add_argument('--preview', type=Path, help='also write each map at 2x its box here')
    parser.add_argument('--table', type=Path, help='read this table, not the layer\'s')
    parser.add_argument('--draft', action='store_true',
                        help='write only the previews: no texture, no tag')
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    if args.check:
        # A layer with no table has no maps to check.
        maps = (read_table(args.table or layout.path(layer, 'bookart'))
                if args.table or layout.has(layer, 'bookart') else {})
        data = os.environ.get('MW_DATA', '')
        found = problems(layout, layer, maps, Path(data) if data else None) if maps else []
        for problem in found:
            print(f'bookart: {problem}', file=sys.stderr)
        print(f'bookart: {len(found)} problems, {len(maps)} maps')
        return 1 if found else 0
    if layout.has(layer, 'picture-svg'):
        with tempfile.TemporaryDirectory() as folder_name:
            for name, box in draw_svgs(layout.path(layer, 'picture-svg'),
                                       layout.place(layer, 'pictures'), Path(folder_name)):
                print(f'bookart: {name} drawn, its box {box[0]}x{box[1]}')
        return 0
    maps = read_table(args.table or layout.path(layer, 'bookart'))
    missing = [tool for tool in ('potrace', 'rsvg-convert', 'magick') if shutil.which(tool) is None]
    if missing:
        print(f'bookart: {", ".join(missing)} not on PATH (try `nix develop`)', file=sys.stderr)
        return 1
    data = os.environ.get('MW_DATA', '')
    if not data:
        print('bookart: MW_DATA is not set; point it at the English "Data Files"', file=sys.stderr)
        return 1
    if args.draft and args.preview is None:
        print('bookart: --draft writes only previews; give --preview', file=sys.stderr)
        return 1
    folder = layout.path(layer, 'assets') / 'Bookart'
    files = textures(folder)
    font = Font(layout.path(layer, 'font').with_suffix('.ttf'))
    found = tags(book_files(layout), set(maps))
    chosen = [stem for stem in maps if not args.only or stem in args.only]
    with tempfile.TemporaryDirectory() as scratch:
        for stem in chosen:
            target = files.get(stem, folder / f'{stem}.dds')
            box = draw(stem, maps[stem], Path(data), font,
                       Path(scratch) / 'draft.dds' if args.draft else target, Path(scratch),
                       args.preview)
            if not args.draft:
                write_tags([t for t in found if t.map == stem], target.stem, box)
            done = 'drafted' if args.draft else 'drawn'
            print(f'bookart: {target.name} {done}, shown at {box[0]}x{box[1]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
