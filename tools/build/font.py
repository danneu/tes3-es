"""Derive the layer's default font from OpenMW's MysticCards.

OpenMW reads Morrowind's bitmap fonts as CP437, and the English GOTY font
has no glyph for "¿", "¡" or "Ñ", so the release switches the default font
(the fallback key Fonts_Font_0) to a TrueType font. FontLoader::loadFont
tries fonts/<name>.fnt first and then fonts/<name>.omwfont
(references/openmw components/fontloader/fontloader.cpp). The base is
OpenMW's own MysticCards (SIL OFL 1.1), which lacks "ª" and "º". This tool
adds them and renames the font, because the OFL reserves the names
"MysticCards" and "Pelagiad" for the original (TOOL-0374).

It reads the pinned inputs from references/openmw (`just fetch-references`)
and writes, beside the layer's `font` part (tools/layout.py):

- <stem>.ttf: the renamed font with ordfeminine (U+00AA) and ordmasculine
  (U+00BA), each a smaller raised copy of the font's own "a" or "o" over a
  bar, as Spanish typography draws them;
- <stem>.omwfont: the MyGUI resource, with Source naming the new .ttf and
  Codes widened by the two code points;
- <stem>FontLicense.txt: a modification notice, then the original licence
  verbatim;

and the layer's `font-coverage` table: the code points the new cmap maps,
with the .ttf's sha256, which `tools/checks/glyphs.py` reads without
fontTools. The output is a function of the inputs alone: no timestamp is
recalculated and every value is fixed here.

Usage: nix develop -c python3 -m tools.build.font [--layer ID]
(fontTools comes from the dev shell, flake.nix.)
"""
from __future__ import annotations

import argparse
import hashlib
import io
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from tools.build import vanilla_font
from tools.layout import tree
from tools.repo import ROOT

if TYPE_CHECKING:
    from fontTools.pens.basePen import AbstractPen
    from fontTools.ttLib import TTFont

# Where the input comes from. A refreshed references/ checkout with other
# bytes stops the tool: moving to a new upstream font is a deliberate change
# of these pins, not a side effect.
SOURCE_DIR = ROOT / 'references' / 'openmw' / 'files' / 'data' / 'fonts'
SOURCE_TAG = 'openmw-0.51.0 (f4bec41444214a7903bebd178389ca22ca13f646)'
SOURCE_STEM = 'MysticCards'
PINS: dict[str, str] = {
    'MysticCards.ttf': '7e9025faddb1f4eb93716f6110338b20cca73b9bc5d207549c125cd72bce8d20',
    'MysticCards.omwfont': '7aac626fa9eb2a5d5ab635a6437360d33acdcdc9cf9d97f8692c0bc1dbdd5c99',
    'MysticCardsFontLicense.txt':
        '1a2e259a727aee1bb67993c6d1bf83bbfe7a9262d62aa993c7c42f0299bb1705',
}

# The new name. None of it may contain an OFL Reserved Font Name.
FAMILY = 'TES3ES Cards'
POSTSCRIPT = 'TES3ES-Cards'
VERSION = 'Version 1.000'
RESERVED: tuple[str, ...] = ('mysticcards', 'mystic cards', 'pelagiad')
NOTE = ('Modified by the tes3-es project (2026): renamed, and the ordinal '
        'indicators U+00AA and U+00BA added.')

# The two glyphs: (name, code point, base glyph).
ORDINALS: tuple[tuple[str, int, str], ...] = (
    ('ordfeminine', 0x00AA, 'a'),
    ('ordmasculine', 0x00BA, 'o'),
)
SCALE = 0.62        # of the base letter
RAISE = 400         # font units from the baseline to the small letter's baseline
GAP = 30            # between the bar's top and the small letter's baseline
SIDE = 40           # added on each side of the scaled advance


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_pinned(directory: Path) -> dict[str, bytes]:
    """Each pinned input's bytes; a missing or changed file is an error."""
    found: dict[str, bytes] = {}
    for name, digest in PINS.items():
        path = directory / name
        if not path.is_file():
            raise ValueError(f'{path} is missing; run `just fetch-references`')
        data = path.read_bytes()
        if sha256(data) != digest:
            raise ValueError(f'{path} is not the pinned {SOURCE_TAG} file '
                             f'(sha256 {sha256(data)}); update PINS deliberately')
        found[name] = data
    return found


def bar(pen: AbstractPen, x0: int, x1: int, y0: int, y1: int) -> None:
    """A filled rectangle, clockwise as TrueType outer contours run."""
    pen.moveTo((x0, y0))
    pen.lineTo((x0, y1))
    pen.lineTo((x1, y1))
    pen.lineTo((x1, y0))
    pen.closePath()


def add_ordinal(font: TTFont, name: str, code: int, base: str) -> None:
    """Add one ordinal indicator built from `base` and map it."""
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    glyf = font['glyf']
    if glyf[base].isComposite():
        raise ValueError(f'glyph {base!r} is composite; the construction expects outlines')
    advance, _ = font['hmtx'][base]
    rule = glyf['underscore']
    thickness = round((rule.yMax - rule.yMin) * SCALE)
    source = glyf[base]
    x0 = SIDE + round(source.xMin * SCALE)
    x1 = SIDE + round(source.xMax * SCALE)
    pen = TTGlyphPen(font.getGlyphSet())
    font.getGlyphSet()[base].draw(TransformPen(pen, (SCALE, 0, 0, SCALE, SIDE, RAISE)))
    top = RAISE - GAP
    bar(pen, x0, x1, top - thickness, top)
    glyph = pen.glyph()
    glyph.recalcBounds(glyf)
    order = font.getGlyphOrder()
    font.setGlyphOrder(order + [name])
    glyf[name] = glyph
    font['hmtx'][name] = (round(advance * SCALE) + 2 * SIDE, glyph.xMin)
    for table in font['cmap'].tables:
        if table.isUnicode():
            table.cmap[code] = name


def rename(font: TTFont) -> None:
    """Replace every name record with the new name; keep the credit line."""
    table = font['name']
    credit = table.getDebugName(0) or ''
    values: dict[int, str] = {
        0: f'{credit} {NOTE}'.strip(),
        1: FAMILY,
        2: 'Regular',
        3: f'{FAMILY} : {VERSION} : tes3-es',
        4: FAMILY,
        5: VERSION,
        6: POSTSCRIPT,
        13: ('This Font Software is licensed under the SIL Open Font License, '
             'Version 1.1.'),
        14: 'https://openfontlicense.org',
    }
    table.names = []
    for name_id, value in sorted(values.items()):
        table.setName(value, name_id, 1, 0, 0)
        table.setName(value, name_id, 3, 1, 0x409)
    for record in table.names:
        if record.nameID in (0, 13, 14):
            continue
        text = record.toUnicode().lower()
        if any(reserved in text for reserved in RESERVED):
            raise ValueError(f'name {record.nameID} uses a Reserved Font Name: {text}')


def build_ttf(data: bytes) -> tuple[bytes, list[int]]:
    """The derived font's bytes and the sorted code points its cmap maps."""
    from fontTools.ttLib import TTFont

    font = TTFont(io.BytesIO(data), recalcTimestamp=False)
    for name, code, base in ORDINALS:
        if code in font.getBestCmap():
            raise ValueError(f'the source already maps U+{code:04X}')
        add_ordinal(font, name, code, base)
    rename(font)
    out = io.BytesIO()
    font.save(out)
    built = out.getvalue()
    codes = sorted(TTFont(io.BytesIO(built)).getBestCmap())
    return built, codes


CODE_RANGE = re.compile(r'<Code range="(\d+)(?: (\d+))?"/>')


def code_ranges(text: str) -> set[int]:
    """Every code point an .omwfont's Codes ranges list."""
    found: set[int] = set()
    for match in CODE_RANGE.finditer(text):
        low = int(match.group(1))
        high = int(match.group(2) or low)
        found.update(range(low, high + 1))
    return found


def runs(points: list[int]) -> list[tuple[int, int]]:
    """Sorted code points as inclusive (low, high) runs."""
    out: list[tuple[int, int]] = []
    for point in points:
        if out and point == out[-1][1] + 1:
            out[-1] = (out[-1][0], point)
        else:
            out.append((point, point))
    return out


def build_omwfont(text: str, source: str) -> str:
    """The MyGUI resource: Source names the new .ttf, Codes gain the ordinals.

    Only those two things change; the source's ranges are kept as written
    and the two code points are inserted in order, each on its own line.
    """
    if text.count(f'value="{SOURCE_STEM}.ttf"') != 1:
        raise ValueError('the source .omwfont does not name its .ttf once')
    text = text.replace(f'value="{SOURCE_STEM}.ttf"', f'value="{source}"')
    lines = text.splitlines(keepends=True)
    for _, code, _ in ORDINALS:
        if code in code_ranges(text):
            raise ValueError(f'the source Codes already list {code}')
        at = next(i for i, line in enumerate(lines)
                  if (m := CODE_RANGE.search(line)) and int(m.group(1)) > code)
        indent = lines[at][:len(lines[at]) - len(lines[at].lstrip())]
        lines.insert(at, f'{indent}<Code range="{code}"/>\n')
        text = ''.join(lines)
    return text


def licence(original: str, stem: str) -> str:
    """The modification notice, then the original licence verbatim."""
    notice = (
        f'{FAMILY} ({stem}.ttf, {stem}.omwfont, and the bitmap\n'
        f'{stem}{vanilla_font.SUFFIX}.fnt and .tex) is a Modified Version of the\n'
        f'MysticCards font that OpenMW ships ({SOURCE_TAG},\n'
        'files/data/fonts/MysticCards.ttf), made by the tes3-es project in 2026.\n'
        'Changes: the font is renamed, as the licence requires for the Reserved\n'
        'Font Names "MysticCards" and "Pelagiad", and it adds the ordinal\n'
        'indicators U+00AA and U+00BA, each built from the font\'s own "a" or "o".\n'
        'The bitmap draws the modified font for the vanilla Morrowind engine.\n'
        'It is distributed under the SIL Open Font License, Version 1.1, below,\n'
        'with the original copyright notices.\n'
        '\n'
        'Copyright (c) 2026, the tes3-es project (the modifications).\n'
        '\n'
    )
    return notice + original


def coverage(codes: list[int], ttf: bytes, stem: str) -> str:
    """The table the glyph check reads: the cmap's code points as runs."""
    head = [
        '# The code points the default font maps, written by',
        '# `python3 -m tools.build.font`; do not edit. tools/checks/glyphs.py',
        '# reads it with the shipped .omwfont Codes (TOOL-0374).',
        f'# font: {stem}.ttf sha256 {sha256(ttf)}',
        f'# source: references/openmw {SOURCE_TAG}',
    ]
    body = [f'{low:04X}' if low == high else f'{low:04X}-{high:04X}'
            for low, high in runs(codes)]
    return '\n'.join(head + body) + '\n'


def build(source: Path, omwfont: Path, table: Path) -> list[Path]:
    """Write the derived font, its resource, its licence and the coverage table."""
    inputs = read_pinned(source)
    stem = omwfont.stem
    if any(reserved in stem.lower() for reserved in RESERVED):
        raise ValueError(f'{stem} uses a Reserved Font Name')
    ttf, codes = build_ttf(inputs[f'{SOURCE_STEM}.ttf'])
    bitmap = f'{stem}{vanilla_font.SUFFIX}'
    vanilla_fnt, vanilla_tex = vanilla_font.draw(ttf, set(codes), bitmap)
    outputs: dict[Path, bytes] = {
        omwfont.with_name(f'{bitmap}.fnt'): vanilla_fnt,
        omwfont.with_name(f'{bitmap}.tex'): vanilla_tex,
        omwfont.with_suffix('.ttf'): ttf,
        omwfont: build_omwfont(inputs[f'{SOURCE_STEM}.omwfont'].decode('utf-8'),
                               f'{stem}.ttf').encode('utf-8'),
        omwfont.with_name(f'{stem}FontLicense.txt'): licence(
            inputs[f'{SOURCE_STEM}FontLicense.txt'].decode('utf-8'), stem).encode('utf-8'),
        table: coverage(codes, ttf, stem).encode('utf-8'),
    }
    for path, data in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return list(outputs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    parser.add_argument('--source', type=Path, default=SOURCE_DIR,
                        help='the folder holding the MysticCards files')
    args = parser.parse_args(argv)
    layout = tree()
    try:
        written = build(args.source, layout.place(args.layer, 'font'),
                        layout.place(args.layer, 'font-coverage'))
    except (ValueError, ImportError) as error:
        print(f'font: {error}', file=sys.stderr)
        return 1
    print(f'font: from {args.source} ({SOURCE_TAG})')
    for path in written:
        print(f'font: wrote {path.relative_to(layout.root)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
