"""The cell names the tools read come from the cell-names table, never from a
Cell record (plan/261112-1915): the table-only module, and each reader it
feeds, on fixture trees that hold no aligned table and no English dump but
the one a shown-names test writes and passes."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from fixture_layers import Declared, build, write

from tools import layout
from tools.build import bookart
from tools.checks import glyphs, spell, typography, variety
from tools.edit import sentence_case
from tools.mods import source as mod_source
from tools.tree import cell_names, cell_table, protect

# A cell the records name but no table row does: no reader may see it.
RECORD_ONLY = 'Lugar Falso, Cogedero'
ROW = 'Balmora, Club del Consejo'


class Fixture(unittest.TestCase):
    """Core with one plugin, a mod layer under it, a Cell record whose name
    no row holds, and a table of one row. Nothing under tmp/: a reader that
    opened the English dumps or the aligned table would fail (PO5)."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tree = build(self.root,
                          Declared('core', masters=['M'], plugins=[('M (es)', 'M')]),
                          Declared('mod', parent='core', mod='M2.esp'))
        self.enterContext(layout.override(self.tree))
        plugin = self.tree.plugin_dirs('core')[0]
        write(plugin / '01_Cell' / '0001.json', json.dumps(
            [{'type': 'Cell', 'name': RECORD_ONLY, 'data': {'flags': 'IS_INTERIOR'}}]))
        write(plugin / '02_Dialogue.json', json.dumps(
            [{'type': 'Dialogue', 'id': 'x', 'dialogue_type': 'Topic'},
             {'type': 'DialogueInfo', 'id': '1', 'text': 'Hola.'}]))
        self.table(f'Balmora, Council Club\t{ROW}\n')
        write(self.tree.place('core', 'spell-allow'), 'hola\n')

    def table(self, text: str) -> None:
        write(self.tree.place('core', 'cell-names'), text)


class AnswerTest(Fixture):
    """PO4: the Spanish-names answer."""

    def test_the_values_in_table_order(self) -> None:
        self.table('# why\nB\tBe\nA\tA uno\n')
        self.assertEqual(cell_table.spanish_names('core'), ['Be', 'A uno'])
        self.assertEqual(cell_table.texts('core'), [('Cell:Be', 'Be'), ('Cell:A uno', 'A uno')])

    def test_a_broken_row_fails_and_names_its_line(self) -> None:
        self.table('A\tA uno\nsolo\n')
        with self.assertRaises(cell_table.Refused) as raised:
            cell_table.spanish_names('core')
        self.assertIn('cell-names.tsv:2', str(raised.exception))

    def test_a_layer_without_its_own_table_has_no_names(self) -> None:
        self.assertFalse(self.tree.has('mod', 'cell-names'))
        self.assertEqual(cell_table.spanish_names('mod'), [])


class ReaderTest(Fixture):
    """PO3 and PO5: each reader beside `align` sees the row's value as
    `Cell:<value>` and never the record's name, with no dump present."""

    def test_spell_checks_the_rows_value(self) -> None:
        report = self.root / 'spell.tsv'
        rejects = lambda words: {word: [] for word in words}  # noqa: E731
        with mock.patch.object(spell, 'hunspell', rejects), \
                contextlib.redirect_stderr(io.StringIO()):
            spell.main(['spell', str(report), '--layer', 'core'])
        text = report.read_text(encoding='utf-8')
        self.assertIn('Club\t1\t\t\tCell:' + ROW, text)
        self.assertNotIn('Falso', text)

    def test_spell_with_explicit_sources_takes_no_table_names(self) -> None:
        report = self.root / 'spell.tsv'
        rejects = lambda words: {word: [] for word in words}  # noqa: E731
        plugin = str(self.tree.plugin_dirs('core')[0])
        with mock.patch.object(spell, 'hunspell', rejects), \
                contextlib.redirect_stderr(io.StringIO()):
            spell.main(['spell', str(report), plugin, '--layer', 'core'])
        self.assertNotIn('Cell:', report.read_text(encoding='utf-8'))

    def test_variety_reads_the_rows_value(self) -> None:
        self.table('Balmora, Council Club\tBalmora, Cogedero del Consejo\n')
        lexicon = write(self.root / 'lexicon.tsv', 'cogedero\tpeninsular\n')
        report = self.root / 'variety.tsv'
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            variety.main([str(report), '--layer', 'core', '--lexicon', str(lexicon)])
        rows = report.read_text(encoding='utf-8').splitlines()[1:]
        self.assertEqual([row.split('\t')[:3] for row in rows],
                         [['Cell', 'Balmora, Cogedero del Consejo', 'name']])

    def test_typography_reads_the_rows_value(self) -> None:
        cells = [t for t in typography.texts('core', with_english=False)
                 if t.record.startswith('Cell:')]
        self.assertEqual(cells, [typography.Text(f'Cell:{ROW}', 'name', ROW, None)])

    def test_bookart_places_the_rows_value_and_its_parts(self) -> None:
        terms = write(self.root / 'terms.json', json.dumps({'terms': []}))
        names = bookart.place_names(self.tree.path('core', 'plugins'), terms,
                                    cell_table.spanish_names('core'))
        self.assertEqual(names, {ROW, 'Balmora', 'Club del Consejo'})

    def test_glyphs_reads_the_rows_value(self) -> None:
        # Glyphs reads every string of the plugins, the record's name too;
        # the row's value reaches it besides.
        self.assertIn((f'Cell:{ROW}', ROW), list(glyphs.texts('core')))

    def test_a_mod_layers_typography_and_glyphs_read_its_own_rows(self) -> None:
        # plan/261113-0007/D10: its `.cel` shows them; core's rows are core's.
        write(self.tree.place('mod', 'cell-names'), 'Mod Keep\tTorreón del Mod\n')
        mine = ('Cell:Torreón del Mod', 'Torreón del Mod')
        self.assertEqual([(t.record, t.es) for t in typography.texts('mod')], [mine])
        self.assertEqual(list(glyphs.texts('mod')), [mine])


class ShownTest(Fixture):
    """PO3 for commit 2 (I3): every shown name is one per master interior
    and named exterior, the row's value for a key, else the name, and it is
    what protect and the sign rule take; a Cell record's name is not."""

    def setUp(self) -> None:
        super().setUp()
        self.dump = write(self.root / 'M.json', json.dumps([
            {'type': 'Cell', 'name': 'Vas', 'data': {'flags': '', 'grid': [1, 2]}},
            {'type': 'Cell', 'name': '', 'data': {'flags': '', 'grid': [3, 4]}},
            {'type': 'Cell', 'name': 'Balmora, Council Club',
             'data': {'flags': 'IS_INTERIOR'}},
            {'type': 'Cell', 'name': 'Gone Place', 'data': {'flags': 'IS_INTERIOR'}},
            {'type': 'Cell', 'name': 'Gone Place', 'flags': 'DELETED',
             'data': {'flags': 'IS_INTERIOR'}}]))

    def shown(self, layer: str) -> list[str]:
        return cell_names.shown(layer, [str(self.dump)])

    def test_a_key_shows_its_value_and_any_other_name_itself(self) -> None:
        self.assertEqual(cell_table.shown_names('core', ['Balmora, Council Club', 'Vas']),
                         [ROW, 'Vas'])

    def test_the_masters_interiors_and_named_exteriors(self) -> None:
        self.assertEqual(self.shown('core'), ['Vas', ROW])

    def test_a_mod_layer_shows_its_parents_rows(self) -> None:
        self.assertFalse(self.tree.has('mod', 'cell-names'))
        self.assertEqual(self.shown('mod'), ['Vas', ROW])

    def test_a_mod_layer_shows_its_own_rows_for_its_mods_cells(self) -> None:
        # plan/261113-0007/PO7: by default a mod layer reads its English mod
        # too, so the rows of its own table join its parent's.
        write(self.tree.place('mod', 'cell-names'), 'Mod Keep\tTorreón del Mod\n')
        source = mod_source.Source(
            mod_source.Pin('M2.esp', '', '1', '0' * 64, 0, ''), self.root / 'M2.esp',
            [{'type': 'Cell', 'name': 'Mod Keep', 'data': {'flags': 'IS_INTERIOR'}}])
        with mock.patch.object(layout.Tree, 'english', lambda _tree, _master: self.dump), \
                mock.patch.object(mod_source, 'load', return_value=source) as load:
            self.assertEqual(cell_names.shown('mod'), ['Vas', ROW, 'Torreón del Mod'])
            self.assertEqual(self.shown('mod'), ['Vas', ROW])
        self.assertEqual(load.call_count, 1)

    def test_protect_keeps_the_shown_names_and_no_records_name(self) -> None:
        records = json.loads((self.tree.plugin_dirs('core')[0] / '01_Cell' / '0001.json')
                             .read_text(encoding='utf-8'))
        vocab = protect.Vocabulary().add_all(records).add_cells(self.shown('core'))
        text = f'De {RECORD_ONLY} a {ROW}, y luego a Vas.'
        self.assertEqual(vocab.guarded(text, True), [(ROW, 'cell'), ('Vas', 'cell')])

    def test_a_sign_names_a_shown_cell_and_no_records_cell(self) -> None:
        signs = sentence_case.sign_names(self.shown('core'))
        self.assertIn('Club del Consejo', signs)
        self.assertNotIn('Cogedero', signs)


class ModLayerTest(Fixture):
    """PO7: a mod layer has no table of its own, and its name rules still see
    core's cell names, through its parent's texts."""

    def test_the_parents_cell_names_are_known_names(self) -> None:
        self.table('Hort Place\tHort Ledd, Casa\n')
        own = [typography.Text('DialogueInfo:1', 'text', 'Busca a Hort-Ledd.', '')]
        found = [p.line() for p in typography.name_problems('mod', own)]
        self.assertTrue(any("'Hort-Ledd' for 'Hort Ledd'" in line for line in found), found)
        self.table('')
        self.assertEqual(typography.name_problems('mod', own), [])


if __name__ == '__main__':
    unittest.main()
