"""Draw the book and journal buttons from the layer's `buttons` table.

Each row becomes three textures in the layer's Textures folder,
`<texture>_idle.dds`, `_over.dds` and `_pressed.dds`, OpenMW's names for
an ImageButton's states (`components/widgets/imagebutton.cpp#ImageButton::setImage`).
The word is set in the layer's own font (`TES3ES_Cards.ttf`, SIL OFL) at
four times the original 64x32 per slot, with the shadowed halo of the
original buttons; OpenMW scales the image to the button's layout height
(`apps/openmw/mwgui/windowbase.cpp#BookWindowBase::adjustButton`), so the
extra pixels show as sharpness, not size. ImageMagick (`magick`) draws.

Usage: python3 -m tools.build.buttons [--layer ID] [--check]

`--check` draws nothing and fails when a row's word does not fit its
button or a `tx_menubook_*` texture in the assets has no row.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from tools.layout import Tree, tree

SCALE = 4
SLOT = (64, 32)
# Where the word starts, and the margin it must leave, in original pixels.
LEFT, TOP, MARGIN = 3, 6, 2
POINTSIZE = 14
# Glyph and halo colour per state, sampled from the original Cerrar button.
STATES: dict[str, tuple[str, str]] = {
    'idle': ('72,42,22', '207,183,141'),
    'over': ('132,73,38', '183,160,124'),
    'pressed': ('242,232,169', '209,191,136'),
}


@dataclass(frozen=True)
class Button:
    texture: str
    word: str
    slots: int

    @property
    def size(self) -> tuple[int, int]:
        return SLOT[0] * self.slots * SCALE, SLOT[1] * SCALE


def read_table(path: Path) -> list[Button]:
    out: list[Button] = []
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        cells = line.split('\t')
        if len(cells) != 3 or cells[2] not in ('1', '2') or not cells[1].strip():
            raise ValueError(f'{path.name}:{number}: want texture, word and slots 1 or 2')
        out.append(Button(cells[0], cells[1], int(cells[2])))
    return out


def magick(*args: str) -> str:
    return subprocess.run(['magick', *args], check=True, capture_output=True,
                          text=True).stdout


def mask(button: Button, font: Path, out: Path) -> None:
    """The word in white on black, at its place in the button."""
    width, height = button.size
    magick('-size', f'{width}x{height}', 'xc:black', '-font', str(font),
           '-pointsize', str(POINTSIZE * SCALE), '-fill', 'white', '-stroke', 'white',
           '-strokewidth', '1', '-gravity', 'NorthWest',
           '-annotate', f'+{LEFT * SCALE}+{TOP * SCALE}', button.word, str(out))


def fits(button: Button, glyphs: Path) -> bool:
    """Whether the drawn word keeps MARGIN clear on every side."""
    box = magick(str(glyphs), '-threshold', '5%', '-format', '%@', 'info:')
    size, x, y = box.split('+')
    w, h = (int(n) for n in size.split('x'))
    width, height = button.size
    margin = MARGIN * SCALE
    return (int(x) >= margin and int(y) >= margin
            and int(x) + w <= width - margin and int(y) + h <= height - margin)


def draw(button: Button, font: Path, textures: Path, scratch: Path) -> None:
    width, height = button.size
    glyphs = scratch / f'{button.texture}.mask.png'
    halo = scratch / f'{button.texture}.halo.png'
    mask(button, font, glyphs)
    magick(str(glyphs), '-blur', f'0x{1.5 * SCALE}', '-roll', f'+{SCALE}+{SCALE}',
           '-level', '0%,45%', str(halo))
    for state, (glyph, shadow) in STATES.items():
        magick('(', '-size', f'{width}x{height}', f'xc:rgb({shadow})', str(halo),
               '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', ')',
               '(', '-size', f'{width}x{height}', f'xc:rgb({glyph})', str(glyphs),
               '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', ')',
               '-background', 'none', '-compose', 'Over', '-flatten',
               '-define', 'dds:compression=dxt5',
               str(textures / f'{button.texture}_{state}.dds'))


def problems(layout: Tree, layer: str, buttons: list[Button], scratch: Path) -> list[str]:
    font = layout.path(layer, 'assets') / 'Fonts' / 'TES3ES_Cards.ttf'
    out: list[str] = []
    for button in buttons:
        glyphs = scratch / f'{button.texture}.fit.png'
        mask(button, font, glyphs)
        if not fits(button, glyphs):
            out.append(f'{button.texture}: "{button.word}" does not fit {button.slots} slot(s)')
    out += [f'{name} has no row in buttons.tsv'
            for name in unlisted(layout.path(layer, 'assets') / 'Textures', buttons)]
    return out


def unlisted(textures: Path, buttons: list[Button]) -> list[str]:
    """The `tx_menubook_*_idle.dds` files no row draws: art the table
    would leave as it is."""
    named = {b.texture for b in buttons}
    return [path.name for path in sorted(textures.glob('tx_menubook_*_idle.dds'))
            if path.name.removesuffix('_idle.dds') not in named]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default=None)
    parser.add_argument('--check', action='store_true', help='check the table; draw nothing')
    args = parser.parse_args(argv)
    if shutil.which('magick') is None:
        print('buttons: ImageMagick (magick) is not on PATH', file=sys.stderr)
        return 1
    layout = tree()
    layer = layout.layer(args.layer).id
    buttons = read_table(layout.path(layer, 'buttons'))
    with tempfile.TemporaryDirectory() as scratch:
        found = problems(layout, layer, buttons, Path(scratch))
        for problem in found:
            print(f'buttons: {problem}', file=sys.stderr)
        if found or args.check:
            return 1 if found else 0
        font = layout.path(layer, 'assets') / 'Fonts' / 'TES3ES_Cards.ttf'
        textures = layout.path(layer, 'assets') / 'Textures'
        for button in buttons:
            draw(button, font, textures, Path(scratch))
    print(f'buttons: {len(buttons) * len(STATES)} textures drawn')
    return 0


if __name__ == '__main__':
    sys.exit(main())
