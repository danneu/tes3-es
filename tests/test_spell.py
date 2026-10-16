"""Tokenizing of the text `scripts/spell.py` checks."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import spell  # noqa: E402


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


if __name__ == '__main__':
    unittest.main()
