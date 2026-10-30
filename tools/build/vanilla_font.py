"""Draw the layer's TrueType font as a bitmap font the vanilla engine reads.

Vanilla Morrowind draws text only from bitmap fonts: a `.fnt` glyph table
and the `.tex` texture it names, in Data Files/Fonts, chosen by the
`[Fonts]` lines of Morrowind.ini. The game's own fonts have no glyph for
"¿", "¡" or "Ñ" (research/1/F20). Morrowind.exe maps each cp1252 byte to a
CP437 slot of the font (research/1/F21), so this fills every slot with the
CP437 character of that slot, drawn from the shipped TES3ES Cards. "Á",
"Í", "Ó" and "Ú" map to the plain capitals' slots, so no font can draw
them apart.

The layout is the one `FontLoader::loadBitmapFont` reads
(references/openmw components/fontloader/fontloader.cpp): a header (the
line height, two 1s, the texture's name), 256 glyph records of 14 floats,
and a `.tex` of width, height and raw RGBA rows, top row first. Like the
game's fonts, the texture is white with the ink in its alpha, and every
glyph's cell starts at the same height, so the engine needs no per-glyph
ascent.

The stem must differ from the TrueType font's: OpenMW loads
fonts/<stem>.fnt before fonts/<stem>.omwfont (TOOL-0374), so a shared stem
would hand OpenMW this bitmap. The vanilla install names it in `[Fonts]`.

`tools/build/font.py#build` calls `draw` with the derived .ttf, so the
pair is rebuilt with the rest of the font. Pillow comes from the dev shell.
"""
from __future__ import annotations

import io
import struct
from dataclasses import dataclass

SUFFIX = '_Vanilla' # added to the .ttf's stem; see the stem rule above
PIXEL_SIZE = 16    # the size the .ttf is drawn at; its ascent matches the game font's
LINE = 16.0         # the header's line height, as in the game's Magic_Cards_Regular
BASELINE = 15       # pixels from the line's top to the baseline, as in that font
TEXTURE = 256       # the texture's width and height, as in the game's fonts
PAD = 1             # empty pixels between cells, so filtering cannot bleed
FIRST_SLOT = 0x20   # CP437 draws pictures below this; text never uses them
HEADER_NAME = 284   # bytes of the texture name field
RECORD = struct.Struct('<14f')


@dataclass(frozen=True)
class Glyph:
    """One slot: its ink as alpha rows, and where the pen goes."""
    width: int          # columns of the cell
    alpha: bytes        # width * the shared cell height, top row first
    left: int           # kerningLeft: pixels before the cell
    right: int          # kerningRight: the advance minus the cell's width


def slot_character(slot: int) -> str:
    """The character the game expects in a font slot."""
    return bytes([slot]).decode('cp437')


def pack(widths: list[int], height: int, size: int = TEXTURE) -> list[tuple[int, int]]:
    """Top-left corners for cells of these widths, in rows of the given height.

    Raises ValueError if they do not fit the square texture.
    """
    corners: list[tuple[int, int]] = []
    x = y = 0
    for width in widths:
        if x + width > size:
            x, y = 0, y + height + PAD
        corners.append((x, y))
        x += width + PAD
    if y + height > size:
        raise ValueError(f'{len(widths)} glyphs of height {height} overflow {size}x{size}')
    return corners


def fnt(name: str, glyphs: dict[int, Glyph], corners: dict[int, tuple[int, int]],
        height: int, ascent: float) -> bytes:
    """The glyph table. An empty slot is all zeros, as the game's are."""
    encoded = name.encode('ascii')
    if len(encoded) >= HEADER_NAME:
        raise ValueError(f'texture name {name!r} is too long')
    out = bytearray(struct.pack('<fii', LINE, 1, 1))
    out += encoded.ljust(HEADER_NAME, b'\0')
    for slot in range(256):
        glyph = glyphs.get(slot)
        if glyph is None:
            out += RECORD.pack(*[0.0] * 14)
            continue
        if glyph.width == 0:
            out += RECORD.pack(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, glyph.left, glyph.right, 0)
            continue
        x, y = corners[slot]
        u0, u1 = x / TEXTURE, (x + glyph.width) / TEXTURE
        v0, v1 = y / TEXTURE, (y + height) / TEXTURE
        out += RECORD.pack(0, u0, v0, u1, v0, u0, v1, u1, v1,
                           glyph.width, height, glyph.left, glyph.right, ascent)
    return bytes(out)


def tex(glyphs: dict[int, Glyph], corners: dict[int, tuple[int, int]], height: int) -> bytes:
    """The texture: white, with each glyph's ink as alpha; empty pixels all zero."""
    pixels = bytearray(TEXTURE * TEXTURE * 4)
    for slot, glyph in glyphs.items():
        if glyph.width == 0:
            continue
        x0, y0 = corners[slot]
        for row in range(height):
            for col in range(glyph.width):
                alpha = glyph.alpha[row * glyph.width + col]
                if alpha:
                    at = ((y0 + row) * TEXTURE + x0 + col) * 4
                    pixels[at:at + 4] = bytes((255, 255, 255, alpha))
    return struct.pack('<ii', TEXTURE, TEXTURE) + bytes(pixels)


def draw(ttf: bytes, codes: set[int], name: str) -> tuple[bytes, bytes]:
    """The .fnt and .tex for a .ttf whose cmap maps `codes`."""
    from PIL import Image, ImageDraw, ImageFont

    face = ImageFont.truetype(io.BytesIO(ttf), PIXEL_SIZE)
    slots = [s for s in range(FIRST_SLOT, 256) if ord(slot_character(s)) in codes]
    boxes = {s: face.getbbox(slot_character(s), anchor='ls') for s in slots}
    top = min(box[1] for box in boxes.values())
    bottom = max(box[3] for box in boxes.values())
    height = bottom - top
    glyphs: dict[int, Glyph] = {}
    for slot in slots:
        char = slot_character(slot)
        left, _, right, _ = boxes[slot]
        advance = round(face.getlength(char))
        start = min(0, left)
        width = right - start if right > left else 0
        if width == 0:
            glyphs[slot] = Glyph(0, b'', 0, advance)
            continue
        image = Image.new('L', (width, height), 0)
        ImageDraw.Draw(image).text((-start, -top), char, font=face, fill=255, anchor='ls')
        glyphs[slot] = Glyph(width, image.tobytes(), start, advance - width)
    drawn = [s for s in slots if glyphs[s].width]
    corners = dict(zip(drawn, pack([glyphs[s].width for s in drawn], height)))
    # The engine places a cell's top LINE - ascent below the line's top, and
    # the baseline is -top rows into the cell.
    ascent = LINE - top - BASELINE
    return fnt(name, glyphs, corners, height, ascent), tex(glyphs, corners, height)
