"""A mod layer's `.mrk`: the keywords that make its topics link only by
markup (tools/links/markup.py, DEC-0720)."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fixture_layers import Declared, build, write

from tools import layout
from tools.links import markup

HEADER = '# master\tkind\ttopic_en\ttopic_es\tnote\n'


class MarkupRowsTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tree = build(self.root,
                          Declared('core', masters=['Morrowind'],
                                   plugins=[('Morrowind (es)', 'Morrowind')]),
                          Declared('td', parent='core', mod='TD.esm'),
                          Declared('tr', parent='td', mod='TR.esm'),
                          Declared('old', parent='core', mod='Old.esp', plain_links=True))
        self.enterContext(layout.override(self.tree))

    def topics(self, layer: str, *rows: str) -> None:
        write(self.tree.place(layer, 'topics'), HEADER + ''.join(row + '\n' for row in rows))

    def test_each_topic_row_of_the_layer_gets_a_keyword_no_text_holds(self) -> None:
        self.topics('tr', 'TR\tTopic\tdrink\tbebida\t', 'TR\tTopic\tAlfiq\tAlfiq\t',
                    'TR\tJournal\tTR_q\tTR_q\t')
        self.assertEqual(markup.rows('tr'), [('Alfiq', '~Alfiq~'), ('bebida', '~bebida~')])

    def test_an_id_the_english_mod_spells_in_another_case_is_keyed_both_ways(self) -> None:
        # The English mod loads first, so the store keeps its spelling.
        self.topics('tr', 'TR\tTopic\tOld Mine\told mine\t')
        self.assertEqual(markup.rows('tr'), [('Old Mine', '~old mine~'),
                                             ('old mine', '~old mine~')])

    def test_core_and_a_plain_links_layer_write_no_row(self) -> None:
        for layer in ('core', 'old'):
            self.topics(layer, 'X\tTopic\tdrink\tbebida\t')
            self.assertEqual(markup.rows(layer), [], layer)
        self.assertFalse(self.tree.layer('old').markup)
        self.assertFalse(self.tree.layer('core').markup)
        self.assertTrue(self.tree.layer('tr').markup)

    def test_a_game_reads_its_ancestrys_rows_the_first_key_winning(self) -> None:
        self.topics('td', 'TD\tTopic\tguar hide\tpiel de guar\t')
        self.topics('tr', 'TR\tTopic\tdrink\tbebida\t')
        self.assertEqual(markup.keywords('tr'), {'piel de guar': '~piel de guar~',
                                                 'bebida': '~bebida~'})
        self.assertEqual(markup.keywords('td'), {'piel de guar': '~piel de guar~'})
        self.assertEqual(markup.keywords('core'), {})
        self.assertEqual(markup.topics(markup.keywords('tr')), {'piel de guar', 'bebida'})

    def test_write_puts_the_file_beside_the_overlay_and_removes_it_without_rows(self) -> None:
        self.topics('tr', 'TR\tTopic\tdrink\tbebida\t', 'TR\tTopic\tcrux\tNúcleo\t')
        out = self.root / 'out'
        written = markup.write('tr', out)
        self.assertEqual([p.name for p in written], ['TR (es).mrk'])
        self.assertEqual((out / 'TR (es).mrk').read_bytes(),
                         b'N\xfacleo\t~N\xfacleo~\r\nbebida\t~bebida~\r\n')
        self.topics('tr')
        self.assertEqual(markup.write('tr', out), [])
        self.assertFalse((out / 'TR (es).mrk').exists())


class PlainLinksDeclarationTest(unittest.TestCase):
    def test_only_true_is_written_and_only_a_mod_layer_takes_it(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            build(root, Declared('core', masters=['M'], plugins=[('M (es)', 'M')]))
            path = write(root / 'layers' / 'm' / 'layer.toml',
                         'id = "m"\nparent = "core"\nrelease = "m"\nmasters = []\n'
                         'plugins = []\n\n[mod]\nplugin = "M.esp"\nplain_links = false\n')
            with self.assertRaisesRegex(layout.LayoutError, 'plain_links can only be true'):
                layout.parse(path)
            path.write_text(path.read_text().replace('false', 'true'), encoding='utf-8')
            self.assertTrue(layout.parse(path).plain_links)


if __name__ == '__main__':
    unittest.main()
