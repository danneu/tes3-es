"""The derived default font (tools/build/font.py).

The pure parts run everywhere. Rebuilding the font needs fontTools and
Pillow (the nix dev shell) and the pinned references/openmw checkout; without them
those tests skip.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from tools import layout
from tools.build import font
from tools.checks import glyphs

HAS_FONTTOOLS = (importlib.util.find_spec('fontTools') is not None
                 and importlib.util.find_spec('PIL') is not None)
HAS_SOURCE = all((font.SOURCE_DIR / name).is_file() for name in font.PINS)

SOURCE = """<MyGUI type="Resource" version="1.1">
    <Resource type="ResourceTrueTypeFont">
        <Property key="Source" value="MysticCards.ttf"/>
        <Codes>
            <Code range="33 126"/>
            <Code range="160 161"/>
            <Code range="173"/>
            <Code range="191 382"/>
        </Codes>
    </Resource>
</MyGUI>
"""


class PureTest(unittest.TestCase):
    def test_omwfont_names_the_new_ttf_and_lists_the_ordinals(self) -> None:
        text = font.build_omwfont(SOURCE, 'New.ttf')
        root = ET.fromstring(text)
        source = root.find(".//Property[@key='Source']")
        assert source is not None
        self.assertEqual(source.get('value'), 'New.ttf')
        self.assertEqual([code.get('range') for code in root.iter('Code')],
                         ['33 126', '160 161', '170', '173', '186', '191 382'])
        self.assertEqual(font.code_ranges(text) - font.code_ranges(SOURCE), {0xAA, 0xBA})

    def test_runs_merge_neighbours(self) -> None:
        self.assertEqual(font.runs([32, 33, 34, 170, 186, 187]),
                         [(32, 34), (170, 170), (186, 187)])

    def test_the_licence_keeps_the_original_and_its_copyright(self) -> None:
        original = 'Copyright (c) 2022, OpenMW Team\nSIL OPEN FONT LICENSE Version 1.1\n'
        text = font.licence(original, 'TES3ES_Cards')
        self.assertTrue(text.endswith(original))
        self.assertIn('Modified Version', text)
        self.assertIn(font.FAMILY, text)

    def test_the_stem_and_names_avoid_the_reserved_names(self) -> None:
        stem = layout.checkout().place(None, 'font').stem
        for name in (stem, font.FAMILY, font.POSTSCRIPT):
            for reserved in font.RESERVED:
                self.assertNotIn(reserved, name.lower())


@unittest.skipUnless(HAS_FONTTOOLS and HAS_SOURCE,
                     'needs fontTools and Pillow (nix develop) and references/openmw')
class BuildTest(unittest.TestCase):
    def test_a_rebuild_is_byte_identical_to_the_shipped_files(self) -> None:
        tree = layout.checkout()
        shipped_font = tree.path(None, 'font')
        shipped_table = tree.path(None, 'font-coverage')
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / shipped_font.name
            table = Path(temp) / shipped_table.name
            written = font.build(font.SOURCE_DIR, out, table)
            for path in written:
                shipped = (shipped_table if path == table
                           else shipped_font.with_name(path.name))
                self.assertEqual(path.read_bytes(), shipped.read_bytes(), path.name)

    def test_the_font_maps_the_ordinals_and_carries_the_new_name(self) -> None:
        from fontTools.ttLib import TTFont

        tree = layout.checkout()
        ttf = TTFont(str(tree.path(None, 'font').with_suffix('.ttf')))
        cmap = ttf.getBestCmap()
        self.assertEqual(cmap[0xAA], 'ordfeminine')
        self.assertEqual(cmap[0xBA], 'ordmasculine')
        for name_id in (1, 3, 4, 6):
            for record in ttf['name'].names:
                if record.nameID == name_id:
                    for reserved in font.RESERVED:
                        self.assertNotIn(reserved, record.toUnicode().lower())
        self.assertEqual(ttf['name'].getDebugName(1), font.FAMILY)
        self.assertEqual(ttf['name'].getDebugName(6), font.POSTSCRIPT)
        table, _ = glyphs.read_coverage(tree.path(None, 'font-coverage'),
                                        tree.path(None, 'font').parent)
        self.assertEqual(table, set(cmap))


if __name__ == '__main__':
    unittest.main()
