"""The name rules of typography (TOOL-0500): one spelling per name, the
saint's "s" an English possessive hides, placeholder case and record names
in lower case. Each fixture is a slip commit 289f3f94 fixed in core."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import name_forms, typography
from tools.checks.name_forms import Text, name_problems


def npc(rid: str, name: str) -> dict[str, str]:
    return {'type': 'Npc', 'id': rid, 'name': name}


def topic(rid: str, *lines: tuple[str, str]) -> list[dict[str, str]]:
    return [{'type': 'Dialogue', 'id': rid, 'dialogue_type': 'Topic'},
            *({'type': 'DialogueInfo', 'id': iid, 'text': text} for iid, text in lines)]


class LayerTest(unittest.TestCase):
    """Through `typography.check`, as `just check` runs it."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = build(self.root, Declared('core', masters=['M'], plugins=[('core', 'M')]))
        self.plugin = self.tree.plugin_dirs('core')[0]

    def records(self, name: str, records: list[dict[str, str]]) -> None:
        write(self.plugin / name, json.dumps(records))

    def english(self, rows: list[tuple[str, str, str, str, str]]) -> None:
        write(self.tree.aligned('core'), 'type\tid\tfield\ten\tes\n'
              + ''.join('\t'.join(row) + '\n' for row in rows))

    def run_check(self) -> list[str]:
        with layout.override(self.tree):
            left, stale, _ = typography.check('core')
        self.assertEqual(stale, [])
        return [p.line() for p in left]

    def test_a_case_slip_inside_a_name(self) -> None:
        self.records('01_Npc.json', [npc('maiq', "M'Aiq el Mentiroso")])
        self.records('02_Dialogue.json', topic(
            'rumores', ('1', "M'Aiq sabe mucho."), ('2', "Dicen que M'Aiq miente."),
            ('3', "Busca a M'aiq.")))
        self.assertEqual(self.run_check(), [
            "typography: name-form DialogueInfo:3 text: \"M'aiq\" for \"M'Aiq\" (1 vs 3)"])

    def test_a_label_that_is_the_minority_spelling(self) -> None:
        self.records('01_Npc.json', [npc('hort', 'Hort Ledd')])
        self.records('02_Dialogue.json', topic(
            'fantasma', ('1', 'Soy Hort-Ledd.'), ('2', 'Hort-Ledd murió aquí.')))
        self.assertEqual(self.run_check(), [
            "typography: name-form Npc:hort name: 'Hort Ledd' for 'Hort-Ledd' (1 vs 2)"])

    def test_a_cell_and_a_topic_may_spell_a_name_two_ways(self) -> None:
        # The cell's name comes from the cell-names table (plan/261112-1915/D3);
        # a cell that keeps its name has no row, so the town part of a
        # renamed one gives the label.
        write(self.tree.place('core', 'cell-names'),
              'Ald-ruhn, Guild of Mages\tAld-ruhn, Gremio de Magos\n')
        self.records('02_Dialogue.json', topic(
            "Ald'ruhn", ('1', "Ald'ruhn queda al norte."), ('2', 'Ve a Ald-ruhn.')))
        self.assertEqual(self.run_check(), [])

    def test_headings_sentence_case_and_fused_words_are_no_variants(self) -> None:
        self.records('01_Npc.json', [npc('a', 'Dagoth Ur'), npc('b', 'Luna-y-Estrella'),
                                     npc('c', 'Bal Ur')])
        self.records('02_Dialogue.json', topic(
            'x', ('1', 'DAGOTH-UR, el anillo luna-y-estrella y Balur.')))
        self.assertEqual(self.run_check(), [])

    def test_a_deliberate_misspelling_is_not_read(self) -> None:
        self.records('01_Npc.json', [npc('a', "Dro'Zhirr")])
        self.records('02_Dialogue.json', topic('x', ('1', "Dro'Zhirr vino."), ('2', "Dro'zhirr.")))
        write(self.tree.place('core', 'spell-nofix'), 'DialogueInfo:2\t# slurred\n')
        self.assertEqual(self.run_check(), [])

    def test_a_saints_s_lost_to_the_english_possessive(self) -> None:
        self.records('01_Dialogue.json', topic('Santa Rilms', ('1', 'Santa Rilms ayuda.')))
        self.records('02_Spell.json', [{'type': 'Spell', 'id': "rilm's grace",
                                         'name': 'Gracia de Rilm'},
                                        {'type': 'Spell', 'id': 'mena', 'name': 'Beso de Mena'}])
        self.english([('Spell', "rilm's grace", 'name', "Rilm's Grace", 'Gracia de Rilm'),
                      ('Spell', 'mena', 'name', "Mena's Kiss", 'Beso de Mena')])
        self.assertEqual(self.run_check(), [
            "typography: name-s Spell:rilm's grace name: 'Rilm' for 'Rilms'"])

    def test_a_singular_the_text_writes_in_lower_case_is_a_common_noun(self) -> None:
        self.records('01_Dialogue.json', topic('Espadas', ('1', 'Una espada.')))
        self.records('02_Weapon.json', [{'type': 'Weapon', 'id': 'w', 'name': 'Espada de Ulf'}])
        self.english([('Weapon', 'w', 'name', "Ulf's Espada's Edge", 'Espada de Ulf')])
        self.assertEqual(self.run_check(), [])

    def test_a_placeholder_in_odd_case(self) -> None:
        self.records('01_Dialogue.json', topic(
            'x', ('1', 'Hola, %PCCLass.'), ('2', 'Hola, %PCName, %name y %PCRace.')))
        self.assertEqual(self.run_check(), [
            "typography: placeholder-case DialogueInfo:1 text: %PCCLass 'Hola, %PCCLass.'"])

    def test_a_record_name_in_lower_case(self) -> None:
        self.records('01_Book.json', [
            {'type': 'Book', 'id': 'p', 'name': 'papel', 'text': ''},
            {'type': 'Book', 'id': 's', 'name': '36 lecciones de Vivec', 'text': ''}])
        self.assertEqual(self.run_check(), ["typography: name-capital Book:p name: 'papel'"])


class CorpusTest(unittest.TestCase):
    def test_a_mod_layer_reports_only_its_own_strings(self) -> None:
        texts = [Text('Npc:hort', 'name', 'Hort-Ledd', own=False),
                 Text('DialogueInfo:1', 'text', 'Soy Hort-Ledd.', own=False),
                 Text('DialogueInfo:2', 'text', 'Hort Ledd.', own=False),
                 Text('DialogueInfo:3', 'text', 'Hort Ledd vive.')]
        found = [(f.rule, f.record) for f in name_problems(texts, set())]
        self.assertEqual(found, [('name-form', 'DialogueInfo:3')])

    def test_a_mod_string_that_keeps_its_parents_problem_is_reported_there(self) -> None:
        texts = [Text('Npc:hort', 'name', 'Hort-Ledd', own=False),
                 Text('DialogueInfo:1', 'text', 'Soy Hort-Ledd.', own=False),
                 Text('DialogueInfo:2', 'text', 'Hort Ledd, %PCname.', own=False),
                 Text('DialogueInfo:2', 'text', 'Hort Ledd, %PCname. Adiós.'),
                 Text('Book:p', 'name', 'papel', own=False), Text('Book:p', 'name', 'papel'),
                 Text('Book:q', 'name', 'Nota', own=False), Text('Book:q', 'name', 'nota')]
        found = [(f.rule, f.record) for f in name_forms.problems(texts, set())]
        self.assertEqual(found, [('name-capital', 'Book:q')])

    def test_the_cased_names_are_the_engine_names(self) -> None:
        self.assertEqual(tuple(name.lower() for name in name_forms.CASED),
                         typography.ENGINE_NAMES)


def series(*names: tuple[str, str] | tuple[str, str, bool]) -> list[str]:
    """The records the series rule reports among Book names (es, en[, own])."""
    texts = [Text(f'Book:{i}', 'name', item[0], item[1], *item[2:])
             for i, item in enumerate(names)]
    return sorted({f.record for f in name_forms.series_problems(texts)})


class SeriesTest(unittest.TestCase):
    """DEC-0157: a series numbers as its English does, in one shape."""

    def test_each_english_shape(self) -> None:
        self.assertEqual(series(('Canción venenosa II', 'Poison Song II'),
                                ('Tácticas, vol. 2', 'Tactics v2'),
                                ('Tácticas, vol. 3', 'Tactics Vol. 3'),
                                ('La flecha negra, volumen II', 'The Black Arrow, Volume II'),
                                ('Redención, volumen I', 'Redemption Volume I'),
                                ('Fragmentos, parte 2', 'Fragments, Part 2'),
                                ('Crónica, capítulo 4', 'Chronicle, Chapter 4'),
                                ('Historia de Odral, 3', "Odral's History, 3")), [])

    def test_a_title_that_breaks_its_english(self) -> None:
        self.assertEqual(series(('Tácticas v1', 'Tactics v1'),
                                ('Canción venenosa, II', 'Poison Song II'),
                                ('Canción venenosa, vol. III', 'Poison Song III'),
                                ('La flecha negra, volumen 2', 'The Black Arrow, Volume II'),
                                ('Crónica 4', 'Chronicle, Chapter 4'),
                                ('Canción: II', 'Song II'),
                                ('Tácticas, Vol. 1', 'Tactics v1')),
                         [f'Book:{i}' for i in range(7)])

    def test_a_width_rung_needs_a_budget(self) -> None:
        # The owner, 2026-12-11: "Volume" mirrors as "volumen"; "vol." and
        # "cap." are DEC-0157's width rungs, kept only by a keep row.
        self.assertEqual(series(('Redención, vol. I', 'Redemption Volume I'),
                                ('Crónica, cap. 4', 'Chronicle, Chapter 4')),
                         ['Book:0', 'Book:1'])

    def test_no_numbering(self) -> None:
        self.assertEqual(series(('Diario, 3E 426', 'Journal, 3E 426'),
                                ('Notas sobre la lección 29', 'Notes on Lesson 29'),
                                ('Fragmento 2', 'Fragment 2'),
                                ('LA GACETA 3', 'THE GAZETTE 3')), [])

    def test_one_shape_per_series(self) -> None:
        # The ancestors' titles carry no English; the stem groups them.
        self.assertEqual(series(('Tácticas, vol. 1', '', False),
                                ('Tácticas, vol. 2', '', False),
                                ('Tácticas v3', '', True)), [])
        self.assertEqual(series(('Tácticas, vol. 1', '', False),
                                ('Tácticas, vol. 2', '', False),
                                ('Tácticas, parte 3', '')), ['Book:2'])

    def test_a_series_may_mix_numerals_where_its_english_does(self) -> None:
        self.assertEqual(series(('La flecha negra, volumen 1', 'The Black Arrow, Volume 1'),
                                ('La flecha negra, volumen II', 'The Black Arrow, Volume II')), [])

    def test_a_mod_layer_names_row(self) -> None:
        texts = [Text('names:Book:Tactics v2', 'name', 'Tácticas v2', 'Tactics v2')]
        self.assertEqual([f.rule for f in name_forms.series_problems(texts)], ['series'])


if __name__ == '__main__':
    unittest.main()
