"""Draw the book, journal and main-menu buttons from the layer's `buttons` table.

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
button or a book or main-menu button texture in the assets has no row.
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


@dataclass(frozen=True)
class Style:
    """How one family of buttons looks, in design pixels (before SCALE).
    `colours` maps each state to its glyph and halo RGB; `suffixes` gives
    OpenMW's file suffix per state."""
    slot: tuple[int, int]
    pointsize: int
    left: int | None      # where the word starts; None centres it
    top: int
    margin: tuple[int, int, int, int]   # left, top, right, bottom clear space
    halo_blur: float
    halo_offset: int
    halo_level: int       # percent of the blurred mask that is full halo
    bevel: bool
    colours: dict[str, tuple[str, str]]
    suffixes: dict[str, str]


STYLES: dict[str, Style] = {
    # Dark ink on the book page; colours sampled from the original Cerrar.
    'book': Style(slot=(64, 32), pointsize=14, left=3, top=6, margin=(2, 2, 2, 2),
                  halo_blur=1.5, halo_offset=1, halo_level=45, bevel=False,
                  colours={'idle': ('72,42,22', '207,183,141'),
                           'over': ('132,73,38', '183,160,124'),
                           'pressed': ('242,232,169', '209,191,136')},
                  suffixes={'idle': '_idle', 'over': '_over', 'pressed': '_pressed'}),
    # Glowing gold on the main menu; colours sampled from the original
    # Nuevo. OpenMW crops 16 design pixels off a menu button's bottom
    # (apps/openmw/mwgui/mainmenu.cpp#MainMenu::updateMenu), so the
    # bottom margin keeps the word above them.
    'menu': Style(slot=(128, 64), pointsize=27, left=None, top=15, margin=(4, 4, 4, 17),
                  halo_blur=3.0, halo_offset=0, halo_level=35, bevel=True,
                  colours={'idle': ('190,156,66', '109,61,21'),
                           'over': ('226,184,92', '128,78,34'),
                           'pressed': ('128,88,44', '70,38,14')},
                  suffixes={'idle': '', 'over': '_over', 'pressed': '_pressed'}),
}


@dataclass(frozen=True)
class Button:
    texture: str
    word: str
    slots: int
    style: str = 'book'

    @property
    def look(self) -> Style:
        return STYLES[self.style]

    @property
    def size(self) -> tuple[int, int]:
        width, height = self.look.slot
        return width * self.slots * SCALE, height * SCALE

    def files(self) -> list[str]:
        """The texture file of each state, as OpenMW names it."""
        return [f'{self.texture}{suffix}.dds' for suffix in self.look.suffixes.values()]


def read_table(path: Path) -> list[Button]:
    out: list[Button] = []
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        cells = line.split('\t')
        if (len(cells) != 4 or cells[2] not in ('1', '2') or not cells[1].strip()
                or cells[3] not in STYLES):
            raise ValueError(f'{path.name}:{number}: want texture, word, slots 1 or 2 '
                             f'and a style ({", ".join(STYLES)})')
        out.append(Button(cells[0], cells[1], int(cells[2]), cells[3]))
    return out


def magick(*args: str) -> str:
    return subprocess.run(['magick', *args], check=True, capture_output=True,
                          text=True).stdout


def mask(button: Button, font: Path, out: Path) -> None:
    """The word in white on black, at its place in the button."""
    width, height = button.size
    look = button.look
    gravity, x = ('North', 0) if look.left is None else ('NorthWest', look.left * SCALE)
    magick('-size', f'{width}x{height}', 'xc:black', '-font', str(font),
           '-pointsize', str(look.pointsize * SCALE), '-fill', 'white', '-stroke', 'white',
           '-strokewidth', '1', '-gravity', gravity,
           '-annotate', f'+{x}+{look.top * SCALE}', button.word, str(out))


def fits(button: Button, glyphs: Path) -> bool:
    """Whether the drawn word keeps its style's margin clear."""
    box = magick(str(glyphs), '-threshold', '5%', '-format', '%@', 'info:')
    size, x, y = box.split('+')
    w, h = (int(n) for n in size.split('x'))
    width, height = button.size
    left, top, right, bottom = (m * SCALE for m in button.look.margin)
    return (int(x) >= left and int(y) >= top
            and int(x) + w <= width - right and int(y) + h <= height - bottom)


def draw(button: Button, font: Path, textures: Path, scratch: Path) -> None:
    width, height = button.size
    look = button.look
    glyphs = scratch / f'{button.texture}.mask.png'
    halo = scratch / f'{button.texture}.halo.png'
    mask(button, font, glyphs)
    shift = look.halo_offset * SCALE
    magick(str(glyphs), '-blur', f'0x{look.halo_blur * SCALE}', '-roll', f'+{shift}+{shift}',
           '-level', f'0%,{look.halo_level}%', str(halo))
    bevel: list[str] = []
    if look.bevel:
        shade = scratch / f'{button.texture}.shade.png'
        magick(str(glyphs), '-blur', f'0x{SCALE}', '-shade', '135x40', '-normalize',
               '-level', '25%,100%', str(shade))
        bevel = [str(shade), '-compose', 'Multiply', '-composite']
    for (state, (glyph, shadow)), name in zip(look.colours.items(), button.files()):
        magick('(', '-size', f'{width}x{height}', f'xc:rgb({shadow})', str(halo),
               '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', ')',
               '(', '-size', f'{width}x{height}', f'xc:rgb({glyph})', *bevel,
               str(glyphs), '-alpha', 'off', '-compose', 'CopyOpacity', '-composite', ')',
               '-background', 'none', '-compose', 'Over', '-flatten',
               '-define', 'dds:compression=dxt5', str(textures / name))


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
    """The book and main-menu button files no row draws: art the table
    would leave as it is."""
    drawn = {name for b in buttons for name in b.files()}
    return [path.name for pattern in ('tx_menubook_*.dds', 'menu_*.dds')
            for path in sorted(textures.glob(pattern)) if path.name not in drawn]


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
    print(f'buttons: {sum(len(b.files()) for b in buttons)} textures drawn')
    return 0


if __name__ == '__main__':
    sys.exit(main())
