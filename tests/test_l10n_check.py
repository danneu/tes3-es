"""What l10n_check.py must catch in the engine UI translations."""
import json
from pathlib import Path
import tempfile
import unittest

from tools.checks import l10n_check


class ShownTextTests(unittest.TestCase):
    def test_only_the_readable_words_are_left(self) -> None:
        shown = l10n_check.shown_text(
            "Hace {n, plural, one{# día} other{{n} días}} en {cell}; {v, number, ::.00}")
        self.assertEqual(shown.split(), ["Hace", "#", "día", "días", "en", ";"])

    def test_nested_branches_are_read(self) -> None:
        shown = l10n_check.shown_text("{a, select, x{uno {b, plural, other{dos}}} other{tres}}")
        self.assertEqual(shown.split(), ["uno", "dos", "tres"])


class L10nCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.reference = self.root / 'reference'
        self.gmst = self.root / 'gmst'
        self.src = self.root / 'src' / 'plugin'
        for path in (self.reference / 'Ctx', self.gmst / 'Ctx', self.src):
            path.mkdir(parents=True)
        self.settings: dict[str, str] = {}

    def write_english(self, text: str) -> None:
        (self.reference / 'Ctx' / 'en.yaml').write_text(text, encoding='utf-8')

    def write_spanish(self, text: str) -> str:
        path = self.root / 'data' / 'Ctx' / 'es.yaml'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return str(path)

    def write_gmst_map(self, text: str) -> None:
        (self.gmst / 'Ctx' / 'gmst.yaml').write_text(text, encoding='utf-8')

    def write_gamesettings(self, values: dict[str, str]) -> None:
        records = [{'type': 'GameSetting', 'id': key,
                    'value': {'type': 'String', 'data': value}}
                   for key, value in values.items()]
        (self.src / '01_GameSetting.json').write_text(
            json.dumps(records), encoding='utf-8')
        self.settings = l10n_check.gamesettings([str(self.src)])

    def check(self, spanish: str,
              retired: dict[str, str] | None = None) -> list[l10n_check.Problem]:
        return l10n_check.check_file(self.write_spanish(spanish),
                                     str(self.reference), str(self.gmst),
                                     self.settings, retired)

    def kinds(self, problems: list[l10n_check.Problem]) -> list[tuple[str, str]]:
        return [(p.key, p.kind) for p in problems]

    # --- key set and order --------------------------------------------------

    def test_a_faithful_translation_is_clean(self) -> None:
        self.write_english('One: "Water"\nTwo: "Lights"\n')
        self.assertEqual(self.check('One: "Agua"\nTwo: "Luces"\n'), [])

    def test_a_missing_key_is_an_error(self) -> None:
        self.write_english('One: "Water"\nTwo: "Lights"\n')
        self.assertEqual(self.kinds(self.check('One: "Agua"\n')),
                         [('Two', 'missing')])

    def test_a_key_the_english_lacks_is_an_error(self) -> None:
        self.write_english('One: "Water"\n')
        problems = self.check('One: "Agua"\nInvented: "Nada"\n')
        self.assertIn(('Invented', 'extra'), self.kinds(problems))

    def test_reordered_keys_are_an_error(self) -> None:
        self.write_english('One: "Water"\nTwo: "Lights"\n')
        self.assertEqual(self.kinds(self.check('Two: "Luces"\nOne: "Agua"\n')),
                         [('Two', 'order')])

    def test_a_duplicated_key_is_an_error(self) -> None:
        """yaml.safe_load keeps the last one silently; the file is still wrong."""
        self.write_english('One: "Water"\n')
        self.assertEqual(self.kinds(self.check('One: "Agua"\nOne: "Aguas"\n')),
                         [('One', 'parse')])

    def test_unparseable_yaml_is_one_error_not_a_crash(self) -> None:
        self.write_english('One: "Water"\n')
        problems = self.check('One: "unclosed\n  - [\n')
        self.assertEqual([p.kind for p in problems], ['parse'])

    def test_on_and_off_are_strings_not_booleans(self) -> None:
        """YAML reads bare On/Off/Yes/No as booleans; the keys are words."""
        self.write_english('On: "On"\nOff: "Off"\n')
        self.assertEqual(self.check('On: "Activo"\nOff: "Inactivo"\n'), [])

    # --- texts only an older OpenMW shows ------------------------------------

    def test_a_retired_key_is_kept_anywhere_in_the_file(self) -> None:
        self.write_english('One: "Water"\nTwo: "Lights"\n')
        self.assertEqual(self.check('One: "Agua"\nOld: "Viejo"\nTwo: "Luces"\n',
                                    {'Old': 'Old'}), [])

    def test_a_retired_key_without_spanish_is_an_error(self) -> None:
        self.write_english('One: "Water"\n')
        self.assertEqual(self.kinds(self.check('One: "Agua"\n', {'Old': 'Old'})),
                         [('Old', 'missing')])

    def test_a_retired_key_keeps_its_placeholders(self) -> None:
        self.write_english('One: "Water"\n')
        self.assertEqual(self.kinds(self.check('One: "Agua"\nOld: "Viejo"\n',
                                               {'Old': 'Old ({value})'})),
                         [('Old', 'placeholder')])

    def test_a_retired_key_the_english_has_is_an_error(self) -> None:
        self.write_english('One: "Water"\n')
        problems = self.check('One: "Agua"\n', {'One': 'Water'})
        self.assertEqual(self.kinds(problems), [('One', 'retired')])
        self.assertTrue(problems[0].is_error)

    # --- placeholders -------------------------------------------------------

    def test_a_dropped_placeholder_is_an_error(self) -> None:
        self.write_english('One: "Saved {file}"\n')
        self.assertEqual(self.kinds(self.check('One: "Guardado"\n')),
                         [('One', 'placeholder')])

    def test_a_reformatted_placeholder_is_an_error(self) -> None:
        self.write_english('One: "View ({value, number, ::.00})"\n')
        self.assertEqual(
            self.kinds(self.check('One: "Vista ({value, number, ::.0})"\n')),
            [('One', 'placeholder')])

    def test_a_moved_placeholder_is_fine(self) -> None:
        self.write_english('One: "{file} has been saved"\n')
        self.assertEqual(self.check('One: "Se guardó {file}"\n'), [])

    def test_a_renamed_argument_is_a_warning_not_an_error(self) -> None:
        """It renders wrong, but ICU still parses, so it does not kill the file."""
        self.write_english('One: "{monthInGenitive} {year}"\n')
        problems = self.check('One: "{month} {year}"\n')
        self.assertEqual(self.kinds(problems), [('One', 'argument')])
        self.assertFalse(problems[0].is_error)

    def test_a_dropped_plural_branch_is_an_error(self) -> None:
        self.write_english('One: |-\n  {n, plural,\n    one{one file}\n'
                           '    few{{n} files}\n    other{{n} files}\n  }\n')
        problems = self.check('One: |-\n  {n, plural,\n    one{un archivo}\n'
                              '    other{{n} archivos}\n  }\n')
        self.assertEqual(self.kinds(problems), [('One', 'placeholder')])

    def test_branch_text_is_not_read_as_a_placeholder(self) -> None:
        """Literal text inside a branch must not count as another branch."""
        self.write_english('One: |-\n  {n, plural,\n    one{Found file: }\n'
                           '    other{Found {n} files}\n  }\n')
        self.assertEqual(
            self.check('One: |-\n  {n, plural,\n    one{Archivo hallado: }\n'
                       '    other{{n} archivos hallados}\n  }\n'), [])

    # --- the GMST overlap ---------------------------------------------------

    def test_a_value_that_contradicts_its_gamesetting_warns(self) -> None:
        self.write_english('DetailLevel: "Detail Level"\n')
        self.write_gmst_map('DetailLevel: "sDetail_Level"\n')
        self.write_gamesettings({'sDetail_Level': 'Nivel de Detalle'})
        problems = self.check('DetailLevel: "Nivel de detalle"\n')
        self.assertEqual(self.kinds(problems), [('DetailLevel', 'gmst')])
        self.assertFalse(problems[0].is_error)

    def test_a_value_copied_from_its_gamesetting_is_clean(self) -> None:
        self.write_english('DetailLevel: "Detail Level"\n')
        self.write_gmst_map('DetailLevel: "sDetail_Level"\n')
        self.write_gamesettings({'sDetail_Level': 'Nivel de Detalle'})
        self.assertEqual(self.check('DetailLevel: "Nivel de Detalle"\n'), [])

    def test_a_gmst_pattern_is_resolved_before_comparing(self) -> None:
        self.write_english('GammaValue: "Gamma ({value, number, ::.00})"\n')
        self.write_gmst_map('GammaValue:\n'
                            '  pattern: "{gmst:sGamma} ({value, number, ::.00})"\n')
        self.write_gamesettings({'sGamma': 'Corrección de gamma'})
        self.assertEqual(
            self.check('GammaValue: "Corrección de gamma '
                       '({value, number, ::.00})"\n'), [])

    def test_a_later_plugin_wins_the_gamesetting(self) -> None:
        first = self.root / 'src' / 'first'
        first.mkdir()
        (first / '01_GameSetting.json').write_text(json.dumps(
            [{'type': 'GameSetting', 'id': 'sVideo',
              'value': {'type': 'String', 'data': 'Vídeo'}}]), encoding='utf-8')
        (self.src / '01_GameSetting.json').write_text(json.dumps(
            [{'type': 'GameSetting', 'id': 'sVideo',
              'value': {'type': 'String', 'data': 'Video'}}]), encoding='utf-8')
        settings = l10n_check.gamesettings([str(first), str(self.src)])
        self.assertEqual(settings['svideo'], 'Video')

    def test_an_untranslated_line_warns_but_does_not_fail(self) -> None:
        self.write_english('One: "Water"\n')
        problems = self.check('One: "Water"\n')
        self.assertEqual(self.kinds(problems), [('One', 'english')])
        self.assertFalse(problems[0].is_error)


if __name__ == '__main__':
    unittest.main()
