"""TOOL-0782: a verb form with attached pronouns passes when its accent obeys
the stress rules (`tools/checks/enclitic.py`)."""
import shutil
import subprocess
import unittest
from unittest.mock import patch

from tools.checks import enclitic, spell

# A small es_ES: the forms it knows, and what `hunspell -m` says of them.
ANALYSES: enclitic.Analyses = {
    'entrega': [('entrega', None), ('entregar', 'E')],
    'duplica': [('duplicar', 'E')],
    'vigilar': [('vigilar', None)],
    'vigilarse': [('vigilar', 'R')],
    'dar': [('dar', None)],
    'darse': [('darse', None)],
    'dejemos': [('dejar', 'R')],
    'digamos': [('decir', 'X')],
    'vamos': [('vamos', None)],
    'sentad': [('sentar', 'R')],
    'vestid': [('vestir', 'X')],
    'id': [('id', None)],
    'oír': [('oír', None)],
    'oírse': [('oír', 'X')],
    'diciendo': [('decir', 'X')],
    'prohíbe': [('prohibir', 'I')],
    'mantén': [('mantén', None)],
    'mantener': [('mantener', None)],
    'mantenerse': [('mantener', 'X')],
    'sentado': [('sentado', None), ('sentar', 'D')],
    'lugar': [('lugar', None)],
    'do': [('do', None)],
    'casa': [('casa', None)],
    'zumban': [('zumbar', 'E')],
    'pon': [('pon', None)],
    'detén': [('detén', None)],
    'detener': [('detener', None)],
    'detenerse': [('detener', 'X')],
    'tiré': [('tirar', 'I')],
    'sé': [('saber', 'X')],
    'ten': [('ten', None)],
    'sal': [('sal', None)],
    'da': [('da', None)],
    'sise': [('sisar', 'E')],
    'cantaste': [('cantar', 'R')],
    'cantaba': [('cantar', 'R')],
    'cantar': [('cantar', None)],
    'cantarse': [('cantar', 'R')],
    'estemos': [('estemos', None)],
    'cantas': [('cantar', 'E')],
}


def ask(words: list[str], dictionary: str = 'es_ES') -> set[str]:
    return {w for w in words if w.lower() not in ANALYSES}


def analyse(words: list[str]) -> enclitic.Analyses:
    return {w: ANALYSES.get(w, []) for w in words}


def check(words: list[str]) -> tuple[set[str], dict[str, list[str]]]:
    with patch.object(enclitic, 'analyse', side_effect=analyse):
        return enclitic.check(words, ask)


class SpellingTests(unittest.TestCase):
    def test_an_attached_form_spelled_by_the_stress_rules_passes(self) -> None:
        words = ['Entrégamelo', 'vigilarla', 'Dejémoslo', 'duplícate', 'dármelo', 'darlo',
                 'oírlo', 'diciéndole', 'prohíbelo', 'mantenlo', 'ponte', 'detente', 'dáselo', 'Tenlo', 'estémonos',
                 'cantárselo']
        self.assertEqual(check(words), (set(words), {}))

    def test_a_wrong_accent_fails_and_names_the_right_one(self) -> None:
        accepted, fixes = check(['duplicate', 'Entregamelo', 'vigilárla', 'darmelo', 'oirlo',
                                 'diciendole', 'manténlo', 'dejemoslo'])
        self.assertEqual(accepted, set())
        self.assertEqual(fixes, {'duplicate': ['duplícate'], 'Entregamelo': ['Entrégamelo'],
                                 'vigilárla': ['vigilarla'], 'darmelo': ['dármelo'],
                                 'oirlo': ['oírlo'], 'diciendole': ['diciéndole'],
                                 'manténlo': ['mantenlo'], 'dejemoslo': ['dejémoslo']})

    def test_the_first_plural_drops_its_s_before_nos_and_se(self) -> None:
        accepted, fixes = check(['vámonos', 'digámoselo', 'vamosnos', 'digámosselo', 'vamonos'])
        self.assertEqual(accepted, {'vámonos', 'digámoselo'})
        self.assertEqual(fixes, {'vamonos': ['vámonos']})

    def test_a_vosotros_imperative_drops_its_d_before_os(self) -> None:
        accepted, fixes = check(['sentaos', 'vestíos', 'idos', 'sentados', 'vestios', 'sentadlo'])
        self.assertEqual(accepted, {'sentaos', 'vestíos', 'idos', 'sentadlo'})
        self.assertEqual(fixes, {'vestios': ['vestíos']})

    def test_a_word_that_is_no_verb_form_and_pronouns_fails(self) -> None:
        # A participle, a noun ending in -ar, a bare word with no verb flag,
        # pronouns out of order, a pair left out as uncertain, and the
        # forms `fits` leaves out.
        accepted, fixes = check(['sentadolo', 'lugarlo', 'dose', 'cásala', 'darmete',
                                 'dármele', 'Duplicate', 'DUPLÍCATE', 'zumbante', 'Idle',
                                 'Tirele', 'Selos', 'Tenos', 'Salse', 'dase', 'siseos',
                                 'cantástelo', 'cantastele', 'cantábalo'])
        self.assertEqual(accepted, set())
        self.assertEqual(fixes, {'Duplicate': ['Duplícate']})

    def test_the_stressed_vowel(self) -> None:
        for form, vowel in (('entrega', 4), ('vigilar', 5), ('dejemos', 3), ('cuida', 2),
                            ('diciendo', 4), ('prohíbe', 4), ('sentad', 4), ('pon', 1)):
            with self.subTest(form=form):
                self.assertEqual(enclitic.stressed(form), vowel)


class HunspellTests(unittest.TestCase):
    def test_spell_and_spell_batch_pass_the_attached_forms(self) -> None:
        """Both checks read the dictionary through `spell.hunspell`."""
        with patch.object(spell, 'ask', side_effect=ask), \
                patch.object(enclitic, 'analyse', side_effect=analyse):
            self.assertEqual(spell.hunspell(['vigilarla', 'duplicate', 'zzz']),
                             {'duplicate': ['duplícate'], 'zzz': []})


class AnalyseTests(unittest.TestCase):
    def test_a_wrong_reply_raises(self) -> None:
        for reply in ('', 'hablando  st:hablar fl:R\n\nx\n\n',
                      'hablando  st:hablar fl:R\n\nx\n\ncomiendo  st:comer fl:R\n\nextra\n\n'):
            process = subprocess.CompletedProcess(['hunspell'], 0, stdout=reply, stderr='')
            with self.subTest(reply=reply), \
                    patch.object(enclitic.subprocess, 'run', return_value=process), \
                    self.assertRaisesRegex(ValueError, 'invalid hunspell -m response'):
                enclitic.analyse(['x'])

    def test_a_right_reply_is_read_per_word(self) -> None:
        reply = ('hablando  st:hablar fl:R\n\nmira  st:mira\nmira  st:mirar fl:E\n\nzz\n\n'
                 'comiendo  st:comer fl:R\n\n')
        process = subprocess.CompletedProcess(['hunspell'], 0, stdout=reply, stderr='')
        with patch.object(enclitic.subprocess, 'run', return_value=process):
            self.assertEqual(enclitic.analyse(['mira', 'zz']),
                             {'mira': [('mira', None), ('mirar', 'E')], 'zz': []})


@unittest.skipUnless(shutil.which('hunspell'), 'hunspell is not on PATH (nix develop)')
class DictionaryTests(unittest.TestCase):
    """The rule against the pinned es_ES, as `spell` runs it."""

    def test_the_owners_examples(self) -> None:
        words = ['Entrégamelo', 'vigilarla', 'Dejémoslo', 'duplicate', 'vámonos', 'oirlo',
                 'dose', 'Amala']
        rejected = spell.ask(words)
        accepted, fixes = enclitic.check(rejected, spell.ask)
        self.assertEqual(accepted, {'Entrégamelo', 'vigilarla', 'Dejémoslo', 'vámonos'})
        self.assertEqual(fixes, {'duplicate': ['duplícate'], 'oirlo': ['oírlo'],
                                 'Amala': ['Ámala']})


if __name__ == '__main__':
    unittest.main()
