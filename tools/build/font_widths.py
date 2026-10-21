"""Write the default font's advance table, which the name width check reads.

OpenMW draws a TrueType default font through MyGUI's ResourceTrueTypeFont
(MyGUI 3.4.3, the version references/openmw's CMakeLists.txt requires). A
line's width is the sum of each glyph's FreeType advance, `advance.x / 64`
after `FT_Load_Glyph(..., FT_LOAD_DEFAULT)`, rounded up once at the end
(MyGUI `TextView::update`); there is no kerning and no letter spacing. The
font is set to the `Size` OpenMW writes, the `[GUI] font size` setting
(default 16), at the .omwfont's `Resolution` times the ceiling of the GUI
scale (references/openmw components/fontloader/fontloader.cpp
#FontLoader::loadTrueTypeFont, files/settings-default.cfg). A widget's
`FontHeight` is the font size too (components/widgets/fontwrapper.hpp), and
MyGUI scales every advance by FontHeight / the font's default height, the
ascent plus descent it computes from the face and OS/2 metrics; the table
records that height so the check can apply the same scale.

The table has one row per code point MyGUI draws (the cmap and the
.omwfont Codes both list it, plus the space): the code point in hex and its
advance in 1/64 px. It records the .ttf's sha256, so the check needs neither
FreeType nor fontTools and calls the table stale when the font changes.
Hinted advances depend on the FreeType build, so the table names the
version that wrote it.

Usage: nix shell --impure --expr '(import (builtins.getFlake "nixpkgs") {}).python3.withPackages
         (ps: [ ps.fonttools ps.freetype-py ])' -c python3 -m tools.build.font_widths [--layer ID]
       (or any Python with freetype-py and fontTools; the dev shell lacks freetype-py)
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

from tools.build.font import code_ranges
from tools.layout import tree

# OpenMW's defaults at GUI scale 1.0: `[GUI] font size` and the .omwfont's
# Resolution (fontloader.cpp reads 70 when the file has none).
FONT_SIZE = 16
SPACE = 0x20
RESOLUTION = re.compile(r'key="Resolution"\s+value="(\d+)"')


def resolution(omwfont_text: str) -> int:
    """The .omwfont's Resolution property, or OpenMW's fallback of 70."""
    found = RESOLUTION.search(omwfont_text)
    return int(found.group(1)) if found else 70


def measure(ttf: Path, codes: set[int], size: int, dpi: int) -> tuple[dict[int, int], int, str]:
    """(advance in 1/64 px per code point, MyGUI default height, FreeType version)."""
    import freetype
    from fontTools.ttLib import TTFont

    face = freetype.Face(str(ttf))
    face.set_char_size(size * 64, 0, dpi, dpi)
    metrics = face.size
    ascent = metrics.ascender >> 6
    descent = -metrics.descender >> 6
    os2 = TTFont(str(ttf))['OS/2']
    ppem = metrics.y_ppem
    upem = face.units_per_EM
    # MyGUI_ResourceTrueTypeFont.cpp#initialiseFreeType, C integer division.
    ascent = max(ascent, os2.usWinAscent * ppem // upem)
    descent = max(descent, os2.usWinDescent * ppem // upem)
    ascent = max(ascent, int(os2.sTypoAscender * ppem / upem))
    descent = max(descent, int(-os2.sTypoDescender * ppem / upem))
    mapped = {code for code, _ in face.get_chars()}
    advances: dict[int, int] = {}
    for code in sorted((codes & mapped) | {SPACE}):
        face.load_char(chr(code), freetype.FT_LOAD_DEFAULT)
        advances[code] = int(face.glyph.advance.x)
    version = '.'.join(str(part) for part in freetype.version())
    return advances, ascent + descent, version


def table(advances: dict[int, int], height: int, ttf: bytes, stem: str, size: int,
          dpi: int, version: str) -> str:
    head = [
        '# The default font\'s glyph advances, written by',
        '# `python3 -m tools.build.font_widths`; do not edit. The name width',
        '# check (tools/checks/name_width.py) reads it.',
        f'# font: {stem}.ttf sha256 {hashlib.sha256(ttf).hexdigest()}',
        f'# size: {size} resolution: {dpi} load: FT_LOAD_DEFAULT freetype: {version}',
        f'# height: {height}',
        '# code point, advance in 1/64 px',
    ]
    body = [f'{code:04X}\t{advance}' for code, advance in sorted(advances.items())]
    return '\n'.join(head + body) + '\n'


def build(omwfont: Path, out: Path, size: int = FONT_SIZE) -> Path:
    text = omwfont.read_text(encoding='utf-8')
    ttf = omwfont.with_suffix('.ttf')
    dpi = resolution(text)
    advances, height, version = measure(ttf, code_ranges(text), size, dpi)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(table(advances, height, ttf.read_bytes(), omwfont.stem, size, dpi, version),
                   encoding='utf-8')
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    layout = tree()
    try:
        written = build(layout.path(args.layer, 'font'), layout.place(args.layer, 'font-widths'))
    except ImportError as error:
        print(f'font_widths: {error}; run it where freetype-py and fontTools are installed',
              file=sys.stderr)
        return 1
    print(f'font_widths: wrote {written.relative_to(layout.root)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
