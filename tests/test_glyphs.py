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

    def test_a_quest_names_marker_is_read_as_drawn(self) -> None:
        # The journal draws a quest name verbatim, so its marker's DEL byte
        # (outside the codes) shows; an entry's body hides it.
        def line(rid: str, state: str | None) -> dict[str, object]:
            out: dict[str, object] = {'type': 'DialogueInfo', 'id': rid,
                                      'text': 'La @Casa\x7f#',
                                      'data': {'dialogue_type': 'Journal'}}
            if state is not None:
                out['quest_state'] = state
            return out
        self.records(line('q', 'Name'), line('e', None))
        problems = self.problems()
        self.assertEqual(len(problems), 1, problems)
        self.assertIn('DialogueInfo q U+007F', problems[0])

    def test_a_mod_layers_lua_catalog_is_read(self) -> None:
        from types import SimpleNamespace
        from unittest import mock
        from tools.mods import store
        tree = build(self.root / 'mods', Declared('core', masters=['M'], plugins=[('core', 'M')]),
                     Declared('mod', parent='core', mod='Mod.esp'))
        write(tree.place('mod', 'l10n') / 'ModLua' / 'es.yaml', '# nota\nKey: "Valor"\n')
        with layout.override(tree), mock.patch.object(store, 'own_texts', return_value=[]), \
                mock.patch.object(store, 'read', return_value=SimpleNamespace(records=[])):
            self.assertEqual([text for _, text in glyphs.texts('mod')], ['Key: "Valor"'])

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


class ShownTest(unittest.TestCase):
    """Intent: glyphs reads a dialogue line as the game draws it.
    Why it exists: it stripped the marks of every line, but the journal
    shows a quest name verbatim and a Voice subtitle draws its marks
    (tools/tree/markers.py#shown_as), so a DEL byte there went unreported."""

    def test_a_plugin_line_is_read_by_its_kind_and_quest_state(self) -> None:
        def read(kind: str, state: str | None = None) -> object:
            record: dict[str, object] = {'type': 'DialogueInfo', 'id': '1',
                                         'text': 'con @esclavos\x7f#',
                                         'data': {'dialogue_type': kind}}
            if state is not None:
                record['quest_state'] = state
            return glyphs.record_shown(record)['text']  # type: ignore[index]
        self.assertEqual(read('Topic'), 'con esclavos')
        self.assertEqual(read('Journal'), 'con esclavos')
        self.assertEqual(read('Journal', 'Name'), 'con @esclavos\x7f#')
        self.assertEqual(read('Voice'), 'con @esclavos\x7f#')
        book = {'type': 'Book', 'id': 'b', 'text': '@a\x7f#'}
        self.assertEqual(glyphs.record_shown(book), book)

    def test_a_mod_line_is_read_by_its_kind_and_the_builds_quest_names(self) -> None:
        from types import SimpleNamespace
        from unittest import mock
        from tools.mods import generate, store
        records = [('p', '', {'type': 'Dialogue', 'id': 'J', 'dialogue_type': 'Journal'}),
                   ('p', '', {'type': 'Dialogue', 'id': 'T', 'dialogue_type': 'Topic'}),
                   ('p', '', {'type': 'Dialogue', 'id': 'V', 'dialogue_type': 'Voice'})]

        def own(topic: str, rid: str, text: str, field: str = 'text') -> store.OwnText:
            return store.OwnText(f'DialogueInfo:{rid}', ('DialogueInfo', topic, rid), field,
                                 text, 'x')
        marked = 'con @esclavos\x7f#'
        with mock.patch.object(store, 'read', return_value=SimpleNamespace(records=records)), \
                mock.patch.object(generate, 'quest_name_keys',
                                  return_value={('DialogueInfo', 'j', 'q')}) as asked:
            shown = store.Shown(mock.Mock(), 'mod')
            self.assertEqual(shown(own('t', '1', marked)), 'con esclavos')
            self.assertEqual(shown(own('v', '2', marked)), marked)
            self.assertEqual(shown(own('t', '3', marked, 'script_text:literal')), marked)
            self.assertEqual(asked.call_count, 0)  # no journal line with a marker yet
            self.assertEqual(shown(own('j', 'e', 'Sin marcas')), 'Sin marcas')
            self.assertEqual(asked.call_count, 0)
            self.assertEqual(shown(own('j', 'q', marked)), marked)
            self.assertEqual(shown(own('j', 'e', marked)), 'con esclavos')
            self.assertEqual(asked.call_count, 1)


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
