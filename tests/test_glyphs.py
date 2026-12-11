"""The glyph check: plugin text against the shipped font's cmap and Codes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import glyphs

OMWFONT = """<MyGUI type="Resource" version="1.1">
    <Resource type="ResourceTrueTypeFont">
        <Property key="Source" value="F.ttf"/>
        <Codes>
            <Code range="33 126"/>
            <Code range="191 255"/>
        </Codes>
    </Resource>
</MyGUI>
"""


class GlyphsTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        self.plugin = self.tree.plugin_dirs('core')[0]
        font = write(self.tree.place('core', 'font'), OMWFONT)
        self.ttf = font.with_suffix('.ttf')
        self.ttf.write_bytes(b'ttf')
        # The cmap maps 00AA as well, but Codes do not list it.
        self.table(['0020-007E', '00AA', '00BF-00FF'])

    def table(self, rows: list[str]) -> None:
        digest = hashlib.sha256(self.ttf.read_bytes()).hexdigest()
        write(self.tree.place('core', 'font-coverage'),
              '\n'.join(['# x', f'# font: {self.ttf.name} sha256 {digest}', *rows]) + '\n')

    def records(self, *records: dict[str, object]) -> None:
        write(self.plugin / '01_Book.json', json.dumps(list(records), ensure_ascii=False))

    def problems(self) -> list[str]:
        with layout.override(self.tree):
            return glyphs.check('core')

    def test_covered_text_passes(self) -> None:
        self.records({'type': 'Book', 'id': 'b', 'text': '¿Qué?\r\n\tSí, ÁÉÑ.'})
        self.assertEqual(self.problems(), [])

    def test_a_character_outside_the_codes_is_reported_with_its_record(self) -> None:
        self.records({'type': 'MiscItem', 'id': 'key_divayth00', 'name': '637ª llave'})
        where = (self.plugin / '01_Book.json').relative_to(self.root).as_posix()
        self.assertEqual(self.problems(),
                         [f"glyphs: {where} MiscItem key_divayth00 U+00AA 'ª'"])

    def test_a_character_outside_the_cmap_is_reported(self) -> None:
        self.records({'type': 'Book', 'id': 'b', 'text': 'a — b'})
        self.assertEqual(len(self.problems()), 1)

    def test_daedric_face_and_notes_are_skipped(self) -> None:
        self.records({'type': 'Book', 'id': 'b', '_note': 'ª',
                      'text': '<FONT FACE="Daedric">ªº<font face="Magic Cards">bien'})
        self.assertEqual(self.problems(), [])
        self.records({'type': 'Book', 'id': 'b',
                      'text': '<FONT FACE="Daedric">x<FONT FACE="Magic Cards">º'})
        self.assertEqual(len(self.problems()), 1)

    def test_a_character_behind_a_json_escape_is_reported(self) -> None:
        # The raw text holds only ASCII; the walk still names the record.
        write(self.plugin / '01_Book.json',
              json.dumps([{'type': 'Book', 'id': 'b', 'text': 'a\u2014b\x0c'}]))
        where = (self.plugin / '01_Book.json').relative_to(self.root).as_posix()
        self.assertEqual(sorted(self.problems()),
                         [f"glyphs: {where} Book b U+000C '\\x0c'",
                          f"glyphs: {where} Book b U+2014 '—'"])

    def test_a_changed_ttf_makes_the_table_stale(self) -> None:
        self.records({'type': 'Book', 'id': 'b', 'text': 'bien'})
        self.ttf.write_bytes(b'other')
        self.assertEqual(len(self.problems()), 1)
        self.assertIn('stale', self.problems()[0])


class DrawableTest(unittest.TestCase):
    """The raw-bytes fast path: a file it passes is never walked."""

    def setUp(self) -> None:
        self.drawable = glyphs.Drawable(set(range(33, 127)) | set(range(191, 256)))

    def raw(self, value: object, ascii_only: bool = False) -> bytes:
        return json.dumps(value, ensure_ascii=ascii_only).encode('utf-8')

    def test_covered_text_passes(self) -> None:
        self.assertTrue(self.drawable(self.raw([{'text': '¿Qué?\r\n\tSí, "ÁÉÑ" \\ /'}])))

    def test_an_uncovered_character_fails(self) -> None:
        self.assertFalse(self.drawable(self.raw([{'text': 'a — b'}])))
        self.assertFalse(self.drawable(self.raw([{'_note': 'ª'}])))  # a superset

    def test_a_hidden_escape_fails(self) -> None:
        self.assertFalse(self.drawable(self.raw([{'text': 'Sí'}], ascii_only=True)))
        self.assertFalse(self.drawable(self.raw([{'text': 'a\bb'}])))
        self.assertFalse(self.drawable(self.raw([{'text': 'a\fb'}])))
        self.assertFalse(self.drawable(b'["\\\\\\u00aa"]'))  # \\\u00aa

    def test_an_escaped_backslash_before_u_passes(self) -> None:
        raw = self.raw([{'icon': 'w\\bm\\ufo.dds'}])
        self.assertIn(b'\\\\b', raw)
        self.assertTrue(self.drawable(raw))


class OwnShownTest(unittest.TestCase):
    def test_a_mod_line_is_read_as_shown(self) -> None:
        text = 'con más @esclavos\x7f# y @khajiitas#'
        self.assertEqual(glyphs.own_shown('DialogueInfo:1', 'text', text),
                         'con más esclavos y khajiitas')

    def test_other_fields_are_read_as_stored(self) -> None:
        self.assertEqual(glyphs.own_shown('Book:b', 'text', '@a\x7f#'), '@a\x7f#')
        self.assertEqual(glyphs.own_shown('DialogueInfo:1', 'script_text:literal', '@a#'),
                         '@a#')


class ShippedFontTest(unittest.TestCase):
    def test_the_shipped_table_matches_the_shipped_font(self) -> None:
        tree = layout.checkout()
        omwfont = tree.path(None, 'font')
        cmap, problems = glyphs.read_coverage(tree.path(None, 'font-coverage'),
                                              omwfont.parent)
        self.assertEqual(problems, [])
        covered = cmap & glyphs.read_codes(omwfont)
        for char in '¿¡ÑÁÉÍÓÚáéíóúüñªº—“”’':
            self.assertIn(ord(char), covered, char)


if __name__ == '__main__':
    unittest.main()
