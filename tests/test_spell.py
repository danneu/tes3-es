"""Tokenizing of the text `tools/checks/spell.py` checks, and its lists."""
import contextlib
import io
import json
import subprocess
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import spell  # noqa: E402
from tools.mods import generate, store


class TokensTests(unittest.TestCase):
    def test_escaped_line_breaks_do_not_glue_onto_words(self) -> None:
        text = 'Como una vez\\nAhora espíritus\\r\\nColumnas'
        self.assertEqual(list(spell.tokens(text)),
                         ['Como', 'una', 'vez', 'Ahora', 'espíritus', 'Columnas'])

    def test_file_names_and_web_addresses_are_not_words(self) -> None:
        text = 'Traducción de TR_Factions.esp\\r\\nhttps://www.nexusmods.com/x y Data.ESM.'
        self.assertEqual(list(spell.tokens(text)), ['Traducción', 'de', 'y'])
        # A "%20" in an address's path is no placeholder to split it at.
        self.assertEqual(list(spell.tokens('Ver https://example.com/A%20B/Remyn ahora')),
                         ['Ver', 'ahora'])

    def test_identifiers_are_skipped_whole(self) -> None:
        """TOOL-0795: a word joined by an underscore or a digit is an
        identifier; split there, its parts would read as words."""
        text = 'Usa T_Glob_Bank_All, _Fan y TR1709duplicate (Denis418) en 1.ª planta'
        self.assertEqual(list(spell.tokens(text)), ['Usa', 'y', 'en', 'ª', 'planta'])

    def test_script_variables_are_not_words(self) -> None:
        """TOOL-0795: a MessageBox shows `^Name` as the engine fills it."""
        self.assertEqual(list(spell.tokens('Empecemos, ^Name. %PCName ríe')),
                         ['Empecemos', 'ríe'])

    def test_script_messagebox_lines_are_checked_whole(self) -> None:
        script = 'MessageBox "Encadenados\\nEl Templo seguro\\n" "Aceptar"\n'
        words = [tok for lit in spell.script_literals(script)
                 for tok in spell.tokens(lit)]
        self.assertEqual(words, ['Encadenados', 'El', 'Templo', 'seguro', 'Aceptar'])


class CanaryTests(unittest.TestCase):
    """`-l` prints only rejects, so a silent or cut-short reply must not read
    as "every word is spelled right": `just spell` would pass with 0 unknown."""

    def test_a_wrong_reply_raises(self) -> None:
        bad, end, good = spell.CANARY_BAD, spell.CANARY_END, spell.CANARY_GOOD['es_ES']
        for response in ('',                              # answered nothing
                         f'{bad}\n',                      # stopped before the end
                         f'{end}\n',                      # lost the first canary
                         f'{bad}\n{good}\n{end}\n'):      # rejects a real word
            process = subprocess.CompletedProcess(['hunspell'], 0, stdout=response, stderr='')
            with self.subTest(response=response), \
                    patch.object(spell.subprocess, 'run', return_value=process), \
                    self.assertRaisesRegex(ValueError, 'invalid hunspell response'):
                spell.ask(['errata'])

    def test_a_right_reply_passes(self) -> None:
        reply = f'{spell.CANARY_BAD}\nerrata\n{spell.CANARY_END}\n'
        process = subprocess.CompletedProcess(['hunspell'], 0, stdout=reply, stderr='')
        with patch.object(spell.subprocess, 'run', return_value=process):
            self.assertEqual(spell.ask(['errata', 'hola']), {'errata'})

    def test_main_fails_loudly(self) -> None:
        """A missing binary or a wrong reply exits nonzero, with no report."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        tree = build(root, Declared('core', masters=['Base'], plugins=[('base-es', 'Base')]))
        write(tree.plugin_dirs('core')[0] / '01_Npc.json',
              '[{"type": "Npc", "id": "visto", "name": "Errata"}]')
        write(tree.place('core', 'spell-allow'), 'palabra\n')
        report = root / 'spell.tsv'
        silent = subprocess.CompletedProcess(['hunspell'], 0, stdout='', stderr='')
        for effect in (FileNotFoundError('hunspell'), [silent]):
            errors = io.StringIO()
            with self.subTest(effect=effect), layout.override(tree), \
                    patch.object(spell.subprocess, 'run', side_effect=effect), \
                    contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as exited:
                spell.main(['spell', str(report)])
            self.assertEqual(exited.exception.code, 2)
            self.assertIn('spell: hunspell failed', errors.getvalue())
            self.assertFalse(report.exists())



class KeptNamesTests(unittest.TestCase):
    """TOOL-0779: a word the layer's English holds and en_US rejects is a
    name kept as the mod spells it; an English word en_US knows still
    stands, and so does a word the English lacks."""

    @staticmethod
    def dictionaries(words: list[str], dictionary: str = 'es_ES') -> set[str]:
        rejects = {'es_ES': {'Remyn', 'Mats', 'Errata'}, 'en_US': {'Remyn', 'Errata'}}
        return {w for w in words if w in rejects[dictionary]}

    def test_only_unknown_english_held_words_are_kept(self) -> None:
        asked: list[list[str]] = []

        def ask(words: list[str], dictionary: str = 'es_ES') -> set[str]:
            asked.append(words)
            return self.dictionaries(words, dictionary)

        with patch.object(spell, 'ask', side_effect=ask):
            kept = spell.kept_names({'Remyn', 'Mats', 'Errata'}, lambda: {'remyn', 'mats'})
        self.assertEqual(kept, {'Remyn'})
        self.assertEqual(asked, [['Mats', 'Remyn']])

    def test_the_english_is_read_only_when_a_word_is_rejected(self) -> None:
        def vocabulary() -> set[str]:
            raise AssertionError('read the English for no rejected word')
        self.assertEqual(spell.kept_names(set(), vocabulary), set())
        self.assertEqual(spell.kept_names({'Remyn'}, lambda: None), set())

    def mod_tree(self) -> tuple[Path, layout.Tree]:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        tree = build(root, Declared('core', masters=['Base'], plugins=[('base-es', 'Base')]),
                     Declared('ed', parent='core', mod='Ed.esp'))
        write(tree.place('core', 'spell-allow'), 'palabra\n')
        return root, tree

    def test_a_mod_layer_reports_only_words_not_kept(self) -> None:
        root, tree = self.mod_tree()
        own = store.OwnText('Book:b', ('Book', 'b'), 'text', 'Remyn Mats Errata', 'x')
        report = root / 'spell.tsv'
        with layout.override(tree), patch.object(spell, 'ask', side_effect=self.dictionaries), \
                patch.object(store, 'own_texts', return_value=[own]), \
                patch.object(spell, 'english_vocabulary', return_value={'remyn', 'mats'}), \
                contextlib.redirect_stderr(io.StringIO()):
            spell.main(['spell', str(report), '--layer', 'ed'])
        words = [line.split('\t')[0] for line in report.read_text().splitlines()[1:]]
        self.assertEqual(words, ['Errata', 'Mats'])

    def test_the_vocabulary_is_the_strings_reports_english(self) -> None:
        _root, tree = self.mod_tree()
        self.assertIsNone(spell.english_vocabulary(tree, 'ed'))
        write(generate.strings_report(tree, 'ed'), json.dumps(
            [{'english': 'Remyn of\\r\\nGyron', 'spanish': 'Errata'}, {'english': None}]))
        self.assertEqual(spell.english_vocabulary(tree, 'ed'), {'remyn', 'of', 'gyron'})

    def test_the_vocabulary_holds_the_cell_tables_english(self) -> None:
        """TOOL-0795: the check reads the table's Spanish names, so a name
        they keep from the English names is in the English too."""
        _root, tree = self.mod_tree()
        write(generate.strings_report(tree, 'ed'), json.dumps([{'english': 'Remyn'}]))
        write(tree.place('ed', 'cell-names'), 'Shubattu Mine\tMina Shubattu\n')
        self.assertEqual(spell.english_vocabulary(tree, 'ed'), {'remyn', 'shubattu', 'mine'})


class ListsTests(unittest.TestCase):
    """plan/261020-0900/D10: words are shared down the layers, records are not."""

    def test_a_record_row_in_a_word_list_is_refused(self) -> None:
        self.assertEqual(spell.parse_allow('Palabra # reason\n\n# note\n'), {'palabra'})
        with self.assertRaisesRegex(ValueError, 'record row in a word list'):
            spell.parse_allow('palabra\nid:Npc:test # editor record\n')

    def test_the_layers_record_lists_are_its_own(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        tree = build(root, Declared('core', masters=['Base'], plugins=[('base-es', 'Base')]),
                     Declared('child', 'core', masters=['Exp'], plugins=[('exp-es', 'Exp')]))
        write(tree.place('core', 'spell-skip'), 'Npc:core_test # editor record\n')
        nofix = write(tree.place('child', 'spell-nofix'), 'Book:b # deliberate\n')
        skip = write(tree.place('child', 'spell-skip'), 'Npc:child_test # editor record\n')
        self.assertEqual(spell.record_lists(tree, 'child'), [nofix, skip])
        self.assertEqual(spell.parse_skip(skip.read_text()), {'npc:child_test'})

    def test_the_check_skips_the_listed_records(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        tree = build(root, Declared('core', masters=['Base'], plugins=[('base-es', 'Base')]))
        plugin = tree.plugin_dirs('core')[0]
        records = '[{"type": "Npc", "id": "visto", "name": "Errata"},' \
                  ' {"type": "Npc", "id": "prueba", "name": "Otraerrata"}]'
        write(plugin / '01_Npc.json', records)
        write(tree.place('core', 'spell-allow'), 'palabra\n')
        write(tree.place('core', 'spell-skip'), 'Npc:prueba # editor record\n')
        report = root / 'spell.tsv'
        asked: list[list[str]] = []

        def dictionary(words: list[str], *_: object) -> dict[str, list[str]]:
            asked.append(words)
            return {}

        with layout.override(tree), patch.object(spell, 'hunspell', side_effect=dictionary), \
                contextlib.redirect_stderr(io.StringIO()):
            spell.main(['spell', str(report)])
        self.assertEqual(asked, [['Errata']])

    def test_the_l10n_values_are_checked_and_skippable(self) -> None:
        """DEC-0145's engine UI strings: their words, never ICU syntax or an
        `input.ACTIONS` name, under `L10n:<context>:<key>`."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        tree = build(root, Declared('core', masters=['Base'], plugins=[('base-es', 'Base')]))
        write(tree.plugin_dirs('core')[0] / '01_Npc.json', '[]')
        write(tree.place('core', 'spell-allow'), 'palabra\n')
        write(tree.place('core', 'l10n') / 'Ctx' / 'es.yaml',
              'Days: "{days, plural, one{{days} dia} other{{days} dias}}"\n'
              'Bind: "Reserva para input.ACTIONS.Activate"\n'
              'Quoted: "Shield hit"\n')
        write(tree.place('core', 'spell-skip'), 'L10n:Ctx:Quoted # an English name\n')
        asked: list[list[str]] = []

        def dictionary(words: list[str], *_: object) -> dict[str, list[str]]:
            asked.append(words)
            return {}

        with layout.override(tree), patch.object(spell, 'hunspell', side_effect=dictionary), \
                contextlib.redirect_stderr(io.StringIO()):
            spell.main(['spell', str(root / 'spell.tsv')])
        self.assertEqual(asked, [['Reserva', 'dia', 'dias', 'para']])


if __name__ == '__main__':
    unittest.main()
