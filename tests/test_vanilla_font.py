"""The vanilla bitmap font (tools/build/vanilla_font.py).

The layout parts run everywhere. Drawing needs Pillow (the nix dev shell);
tests/test_font.py rebuilds the shipped pair byte for byte.
"""
from __future__ import annotations

import struct
import unittest

from tools import layout
from tools.build import vanilla_font as vf

HEADER = 296


def glyph(width: int, height: int) -> vf.Glyph:
    return vf.Glyph(width, bytes(range(width * height)), 0, 1)


class LayoutTest(unittest.TestCase):
    def test_slots_hold_the_cp437_characters_spanish_needs(self) -> None:
        self.assertEqual(vf.slot_character(0xA8), '¿')
        self.assertEqual(vf.slot_character(0xAD), '¡')
        self.assertEqual(vf.slot_character(0xA5), 'Ñ')
        self.assertEqual(vf.slot_character(0xA4), 'ñ')
        self.assertEqual(vf.slot_character(0x41), 'A')

    def test_pack_wraps_rows_and_refuses_an_overflow(self) -> None:
        self.assertEqual(vf.pack([100, 100, 100], 10, 256),
                         [(0, 0), (101, 0), (0, 11)])
        with self.assertRaises(ValueError):
            vf.pack([200] * 30, 20, 256)

    def test_the_table_has_the_header_and_256_records(self) -> None:
        glyphs = {0x41: glyph(4, 3), 0x20: vf.Glyph(0, b'', 0, 5)}
        data = vf.fnt('Name', glyphs, {0x41: (8, 16)}, 3, 14.0)
        self.assertEqual(len(data), HEADER + 256 * vf.RECORD.size)
        self.assertEqual(struct.unpack_from('<fii', data, 0), (vf.LINE, 1, 1))
        self.assertEqual(data[12:HEADER].rstrip(b'\0'), b'Name')
        record = vf.RECORD.unpack_from(data, HEADER + 0x41 * vf.RECORD.size)
        self.assertEqual(record[1:3], (8 / vf.TEXTURE, 16 / vf.TEXTURE))
        self.assertEqual(record[9:], (4, 3, 0, 1, 14.0))
        space = vf.RECORD.unpack_from(data, HEADER + 0x20 * vf.RECORD.size)
        self.assertEqual((space[9], space[12]), (0, 5))
        empty = vf.RECORD.unpack_from(data, HEADER + 0x42 * vf.RECORD.size)
        self.assertEqual(set(empty), {0.0})

    def test_the_texture_is_white_with_the_ink_in_alpha(self) -> None:
        data = vf.tex({0x41: vf.Glyph(1, bytes([0, 200]), 0, 0)}, {0x41: (2, 3)}, 2)
        self.assertEqual(struct.unpack_from('<ii', data, 0), (vf.TEXTURE, vf.TEXTURE))
        def pixel(x: int, y: int) -> bytes:
            at = 8 + (y * vf.TEXTURE + x) * 4
            return data[at:at + 4]
        self.assertEqual(pixel(2, 3), bytes(4))
        self.assertEqual(pixel(2, 4), bytes((255, 255, 255, 200)))

    def test_the_bitmap_stem_differs_from_the_truetype_stem(self) -> None:
        # OpenMW loads fonts/<stem>.fnt before fonts/<stem>.omwfont.
        stem = layout.checkout().place(None, 'font').stem
        self.assertNotEqual(f'{stem}{vf.SUFFIX}'.lower(), stem.lower())


if __name__ == '__main__':
    unittest.main()
