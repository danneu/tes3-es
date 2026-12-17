"""A mod layer's `.mrk`: the keywords that make its topics link only by
markup (tools/links/markup.py, DEC-0720)."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from fixture_layers import Declared, build, build_plugins, write
import mod_fixture as fx

from tools import layout
from tools.links import linkmap, markup
from tools.mods import source as mod_source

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
        build_plugins(self.tree, 'core')
        for layer in ('td', 'tr', 'old'):
            self.source(layer)

    def topics(self, layer: str, *rows: str) -> None:
        write(self.tree.place(layer, 'topics'), HEADER + ''.join(row + '\n' for row in rows))

    def source(self, layer: str, *records: fx.Record) -> None:
        fx.write_source(self.tree, layer, [fx.header([['Morrowind.esm', 100]]), *records])

    def test_a_topic_of_the_english_mod_no_row_names_is_keyed_by_its_english_id(self) -> None:
        # DEC-0720: every topic the mod adds links only by markup, so one
        # still without a Spanish id matches by no word either. The store
        # keeps the English mod's spelling, the key the engine looks up.
        self.source('td', fx.topic('Vas'), fx.topic('kagouti'))
        self.source('tr', fx.topic('drink'), fx.topic('Shalk'), fx.topic('Vas'),
                    fx.topic('gone', deleted=True),
                    dict(fx.topic('TR_q'), dialogue_type='Journal'),
                    fx.topic('Balmora'))
        self.topics('core', 'Morrowind\tTopic\tBalmora\tBalmora\t')
        self.topics('td', 'TD\tTopic\tkagouti\tkagutí\t')
        self.topics('tr', 'TR\tTopic\tdrink\tbebida\t')
        self.assertEqual(markup.rows('td'), [('Vas', '~Vas~'), ('kagutí', '~kagutí~')])
        self.assertEqual(markup.rows('tr'), [('Shalk', '~Shalk~'), ('bebida', '~bebida~')])
        self.assertEqual(markup.topics(markup.keywords('tr')),
                         {'vas', 'kagutí', 'shalk', 'bebida'})
        self.assertEqual(markup.rows('old'), [])

    def test_replaced_source_with_the_same_size_and_mtime_must_match_its_pin(self) -> None:
        markup.english_topics('td', self.tree)
        path = self.tree.source('td') / 'TD.esm'
        old = path.stat()
        other = write(path.with_suffix('.new'), 'x' * old.st_size)
        os.utime(other, ns=(old.st_atime_ns, old.st_mtime_ns))
        other.replace(path)
        with self.assertRaisesRegex(mod_source.SourceError, 'sha256'):
            markup.english_topics('td', self.tree)

    def test_a_layer_without_its_english_mod_refuses_to_guess(self) -> None:
        (self.tree.source('tr') / 'TR.esm').unlink()
        with self.assertRaisesRegex(mod_source.SourceError, 'TR.esm is missing'):
            markup.rows('tr')

    def test_each_topic_row_of_the_layer_gets_a_keyword_no_text_holds(self) -> None:
        self.topics('tr', 'TR\tTopic\tdrink\tbebida\t', 'TR\tTopic\tAlfiq\tAlfiq\t',
                    'TR\tJournal\tTR_q\tTR_q\t')
        self.assertEqual(markup.rows('tr'), [('Alfiq', '~Alfiq~'), ('bebida', '~bebida~')])

    def test_an_id_the_english_mod_spells_in_another_case_is_keyed_both_ways(self) -> None:
        # The English mod loads first, so the store keeps its spelling.
        self.topics('tr', 'TR\tTopic\tOld Mine\told mine\t')
        self.assertEqual(markup.rows('tr'), [('Old Mine', '~old mine~'),
                                             ('old mine', '~old mine~')])

    def test_core_keys_its_game_and_a_plain_links_layer_writes_no_row(self) -> None:
        # Core's rows come from its game's live topics, not from its
        # topics.tsv: this game has none.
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
        # The games of one check read each layer's rows once (`held_rows`).
        held: dict[str, list[tuple[str, str]]] = {}
        self.assertEqual(markup.keywords('tr', held=held), markup.keywords('tr'))
        self.assertEqual(sorted(held), ['core', 'td', 'tr'])
        self.topics('tr', 'TR\tTopic\tdrink\tbebida\t\nTR\tTopic\tfish\tpez\t')
        self.assertNotIn('pez', markup.keywords('tr', held=held))
        self.assertIn('pez', markup.keywords('tr'))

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


class TranslationRowsTest(unittest.TestCase):
    """A translation layer's `.mrk` (plan
    docs/plans/impl/261210-2200-core-markup-links.md, C1): written behind
    `markup.TRANSLATION`, which the flip turned on."""

    def test_the_rows_key_each_live_topic_as_the_store_spells_it(self) -> None:
        # The store keeps the first spelling of an id, so a topic an
        # English master defines is keyed by the master's case; another
        # type of dialogue takes no row.
        live = [('Ashkhan Kaushad', 'Topic'), ('forastero', 'Topic'),
                ('Greeting 1', 'Greeting'), ('A2_1_MeetSellus', 'Journal'), (' ', 'Topic')]
        self.assertEqual(markup.store_rows(live), [('Ashkhan Kaushad', '~Ashkhan Kaushad~'),
                                                  ('forastero', '~forastero~')])

    def test_the_switch_is_on_and_gates_the_rows_and_the_file(self) -> None:
        self.assertTrue(markup.TRANSLATION)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tree = build(root, Declared('core', masters=['Morrowind'],
                                        plugins=[('Morrowind (es)', 'Morrowind')]))
            write(tree.english('Morrowind'), json.dumps(
                [fx.header([], file_type='Esm'), fx.topic('Balmora'), fx.topic('gone')]))
            write(tree.plugin_dirs('core')[0] / '00_Header.json',
                  json.dumps([fx.header([['Morrowind.esm', 100]])]))
            write(tree.plugin_dirs('core')[0] / '01_Dialogue/0000_forastero.json',
                  json.dumps([fx.topic('gone', deleted=True), fx.topic('forastero'),
                              fx.info('line', '', 'Hola.')]))
            build_plugins(tree, 'core')
            out = root / 'out'
            out.mkdir()
            with layout.override(tree):
                rows = [('Balmora', '~Balmora~'), ('forastero', '~forastero~')]
                self.assertEqual(markup.rows('core'), rows)
                self.assertEqual(markup.keywords('core'), dict(rows))
                dirs = [str(d) for d in tree.plugin_dirs('core')]
                path = tree.english('Morrowind')
                master = linkmap.master_files([str(path)])[0]
                with mock.patch('tools.tree.english.load', side_effect=AssertionError):
                    self.assertEqual(markup.keywords_for_dirs(dirs, {str(path): master}),
                                     dict(rows))
                # A custom dump with the same name cannot supply the built game's keywords.
                other = root / path.name
                write(other, json.dumps([fx.header([], file_type='Esm'), fx.topic('Vas')]))
                custom = linkmap.master_files([str(other)])[0]
                self.assertEqual(markup.keywords_for_dirs(dirs, {str(other): custom}), dict(rows))
                self.assertEqual([p.name for p in markup.write('core', out)],
                                 ['Morrowind (es).mrk'])
                self.assertEqual((out / 'Morrowind (es).mrk').read_bytes(),
                                 b'Balmora\t~Balmora~\r\nforastero\t~forastero~\r\n')
                with mock.patch.object(markup, 'TRANSLATION', False):
                    self.assertEqual(markup.rows('core'), [])
                    self.assertEqual(markup.write('core', out), [])
                self.assertFalse((out / 'Morrowind (es).mrk').exists())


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
