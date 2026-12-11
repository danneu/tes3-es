"""A marker's pseudo-asterisks (DEL bytes, tools/tree/markers.py#PSEUDO_ASTERISK)
through the checks that read record text: each reads the line as the window
shows it, so a DEL inside a marker is no finding, and a marker with one in a
text the engine does not parse is still misplaced."""
import unittest

from tools.checks import spell, typography
from tools.links import phrase_forms
from tools.terms import glossary
from tools.tree import markers
from tools.tree.literals import script_literals
from tools.voice.ui.catalog import normalize_voice_text

LINE = 'Tu @recompensa\x7f\x7f# te espera, @forastero#.'
SHOWN = 'Tu recompensa te espera, forastero.'


def info(text: str, kind: str = 'Greeting', script: str = '') -> dict[str, object]:
    return {'type': 'DialogueInfo', 'id': '10', 'text': text, 'script_text': script,
            'data': {'dialogue_type': kind}}


class PseudoAsteriskTest(unittest.TestCase):
    def test_spell_glyphs_and_lint_read_the_shown_text(self) -> None:
        # spell and typography read record_texts; glyphs and the glossary
        # lint read markers.shown directly.
        self.assertEqual(markers.shown(LINE), SHOWN)
        self.assertEqual(dict(spell.record_texts(info(LINE)))['text'], SHOWN)
        self.assertEqual(glossary.fold(markers.shown(LINE)), glossary.fold(SHOWN))

    def test_typography_finds_nothing_in_a_marked_line(self) -> None:
        es = dict(spell.record_texts(info(LINE)))['text']
        text = typography.Text('DialogueInfo:10', 'text', es,
                               'Your reward awaits, outlander.')
        self.assertEqual(typography.problems_of(text), [])

    def test_voice_text_reads_a_marked_line_as_its_clip(self) -> None:
        self.assertEqual(normalize_voice_text(LINE), normalize_voice_text(SHOWN))

    def test_a_script_literal_keeps_the_byte_and_the_gate_calls_it_misplaced(self) -> None:
        script = 'Choice "Mi @recompensa\x7f#" 1'
        self.assertEqual(script_literals(script), ['Mi @recompensa\x7f#'])
        found, _stale = phrase_forms.check([], [info('Hola.', script=script)], {'recompensa'})
        self.assertEqual([(p.kind, p.detail) for p in found],
                         [('misplaced', '@recompensa*# where the engine shows the marks')])


if __name__ == '__main__':
    unittest.main()
