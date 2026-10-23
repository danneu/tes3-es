"""Tokenizing of the text `tools/checks/spell.py` checks, and its lists."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import spell  # noqa: E402


class TokensTests(unittest.TestCase):
    def test_escaped_line_breaks_do_not_glue_onto_words(self) -> None:
        text = 'Como una vez\\nAhora espíritus\\r\\nColumnas'
        self.assertEqual(list(spell.tokens(text)),
                         ['Como', 'una', 'vez', 'Ahora', 'espíritus', 'Columnas'])

    def test_script_messagebox_lines_are_checked_whole(self) -> None:
        script = 'MessageBox "Encadenados\\nEl Templo seguro\\n" "Aceptar"\n'
        words = [tok for lit in spell.script_literals(script)
                 for tok in spell.tokens(lit)]
        self.assertEqual(words, ['Encadenados', 'El', 'Templo', 'seguro', 'Aceptar'])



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

        def dictionary(words: list[str], *, strict: bool = False) -> dict[str, list[str]]:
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

        def dictionary(words: list[str], *, strict: bool = False) -> dict[str, list[str]]:
            asked.append(words)
            return {}

        with layout.override(tree), patch.object(spell, 'hunspell', side_effect=dictionary), \
                contextlib.redirect_stderr(io.StringIO()):
            spell.main(['spell', str(root / 'spell.tsv')])
        self.assertEqual(asked, [['Reserva', 'dia', 'dias', 'para']])


if __name__ == '__main__':
    unittest.main()
