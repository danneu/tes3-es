"""GameSetting string values converted to sentence case (DECISIONS 184)."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import gmst_case  # noqa: E402

WORDS: set[str] = {'Morrowind', 'Xbox'}
DEMONYMS: set[str] = set()
PHRASES: list[str] = ['Estrella Vespertina']


def case(value: str) -> str:
    return gmst_case.convert_value(value, WORDS, DEMONYMS, PHRASES)[0]


class ConvertValueTests(unittest.TestCase):
    """What the conversion does to one string."""

    def test_title_case_label_becomes_sentence_case(self) -> None:
        self.assertEqual(case('Clase de Armadura'), 'Clase de armadura')

    def test_proper_noun_survives(self) -> None:
        self.assertEqual(case('¿Salir de Morrowind?'), '¿Salir de Morrowind?')

    def test_protected_phrase_survives(self) -> None:
        self.assertEqual(case('Mes de Estrella Vespertina'),
                         'Mes de Estrella Vespertina')

    def test_format_tokens_survive(self) -> None:
        self.assertEqual(case('Tu habilidad %s se ha incrementado hasta %d.'),
                         'Tu habilidad %s se ha incrementado hasta %d.')
        # A leading printf token stands in for the sentence's first word, so
        # the word after it is mid-sentence.
        self.assertEqual(case('%s Objeto Perdido'), '%s objeto perdido')
        self.assertEqual(case('Retraso de %.0f Segundos'),
                         'Retraso de %.0f segundos')

    def test_all_caps_token_survives(self) -> None:
        self.assertEqual(case('Pulsa START para Continuar.'),
                         'Pulsa START para continuar.')

    def test_each_sentence_keeps_its_first_word(self) -> None:
        self.assertEqual(
            case('Guardando Partida. Por favor no apagues tu Xbox.'),
            'Guardando partida. Por favor no apagues tu Xbox.')

    def test_line_break_starts_a_sentence(self) -> None:
        self.assertEqual(case("Es '%s'. \r\n¿Te gustaría Cargarla?"),
                         "Es '%s'. \r\n¿Te gustaría cargarla?")

    def test_abbreviation_does_not_start_a_sentence(self) -> None:
        self.assertEqual(case('Rueda Ab. Ratón'), 'Rueda ab. ratón')

    def test_capitalized_article_inside_a_sentence_is_lowered(self) -> None:
        self.assertEqual(case('Se Lanza Una Vez'), 'Se lanza una vez')
        self.assertEqual(case('Caminar Sobre el Agua'), 'Caminar sobre el agua')

    def test_hyphenated_compound_is_cased_part_by_part(self) -> None:
        self.assertEqual(case('Auto-Guardar al Descansar'),
                         'Auto-guardar al descansar')

    def test_trailing_space_and_colon_survive(self) -> None:
        self.assertEqual(case('Configuración Final: '), 'Configuración final: ')

    def test_idempotent(self) -> None:
        once = case('Cierra el Menú de Descripción. Rueda Ab. Ratón')
        self.assertEqual(case(once), once)


class SelectionTests(unittest.TestCase):
    """Which records the pass reads at all."""

    def test_only_string_game_settings(self) -> None:
        records: list[dict[str, object]] = [
            {'type': 'GameSetting', 'id': 'sOne',
             'value': {'type': 'String', 'data': 'Clase de Armadura'}},
            {'type': 'GameSetting', 'id': 'fTwo',
             'value': {'type': 'Float', 'data': 1.0}},
            {'type': 'Armor', 'id': 'three', 'name': 'Casco de Hierro'},
        ]
        self.assertEqual([r['id'] for r in gmst_case.string_settings(records)],
                         ['sOne'])


class ApplyTests(unittest.TestCase):
    """The end-to-end run over a source tree."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root / '01_GameSetting.json'

    def write(self, records: list[dict[str, object]]) -> None:
        self.path.write_text(json.dumps(records, indent=2, ensure_ascii=False) + '\n',
                             encoding='utf-8')

    def run_pass(self, *flags: str) -> list[dict[str, object]]:
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            gmst_case.main(['gmst_case.py', *flags, str(self.root)])
        return json.loads(self.path.read_text(encoding='utf-8'))

    def test_dry_run_writes_nothing_and_apply_writes(self) -> None:
        self.write([{'type': 'GameSetting', 'id': 'sArmorRating',
                     'value': {'type': 'String', 'data': 'Clase de Armadura'}}])
        self.assertEqual(self.run_pass()[0]['value']['data'], 'Clase de Armadura')
        self.assertEqual(self.run_pass('--apply')[0]['value']['data'],
                         'Clase de armadura')

    def test_placeholder_equal_to_its_own_id_is_left_alone(self) -> None:
        self.write([{'type': 'GameSetting', 'id': 'sQuick0Xbox',
                     'value': {'type': 'String', 'data': 'sQuick0Xbox'}}])
        self.assertEqual(self.run_pass('--apply')[0]['value']['data'],
                         'sQuick0Xbox')

    def test_setting_keep_row_exempts_a_family(self) -> None:
        table = self.root / 'exceptions.tsv'
        table.write_text('kind\tvalue\taction\treason\n'
                         'gmst\t^sKeyName_\tkeep\tkey caps\n', encoding='utf-8')
        self.write([{'type': 'GameSetting', 'id': 'sKeyName_45',
                     'value': {'type': 'String', 'data': 'Num Lock'}}])
        records = self.run_pass('--apply', '--exceptions', str(table))
        self.assertEqual(records[0]['value']['data'], 'Num Lock')


class KeepTableTests(unittest.TestCase):
    """The `gmst` rows of the shipped exception table."""

    def test_shipped_table_keeps_the_key_names_and_the_start_cell(self) -> None:
        patterns = gmst_case.read_setting_keeps(gmst_case.DEF_EXCEPT)
        for setting in ('sKeyName_45', 'sStartCell', 'sStartCellError'):
            with self.subTest(setting=setting):
                self.assertTrue(any(p.search(setting) for p in patterns))
        self.assertFalse(any(p.search('sArmorRating') for p in patterns))


if __name__ == '__main__':
    unittest.main()
