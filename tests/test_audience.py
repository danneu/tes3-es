"""The audience check: one text, one audience by player sex in every build."""

import os
import tempfile
import unittest
from typing import Any

from tools.checks import audience
from tools.tree import keeps

NOBODY = audience.Npcs(frozenset(), frozenset())


def line(text: str, *filters: dict[str, Any], sex: str = 'Male',
         flags: str = '') -> dict[str, Any]:
    return {'type': 'DialogueInfo', 'id': '1', 'flags': flags, 'text': text,
            'data': {'dialogue_type': 'Greeting', 'speaker_sex': sex},
            'speaker_id': '', 'filters': list(filters)}


def condition(function: str, value: int, comparison: str = 'Equal') -> dict[str, Any]:
    return {'index': 0, 'filter_type': 'Function', 'function': function,
            'comparison': comparison, 'id': '', 'value': {'type': 'Integer', 'data': value}}


def build(name: str, rec: dict[str, Any]) -> audience.Build:
    return audience.Build(name, {('hello', '1'): rec}, {'hello': 'Hello'}, NOBODY)


def found(*builds: audience.Build) -> list[audience.Finding]:
    return audience.findings(list(builds), {('hello', '1')})


class AudienceTest(unittest.TestCase):
    def test_pc_sex_and_same_sex_fix_the_audience(self) -> None:
        self.assertEqual(audience.audience(line('x'), NOBODY), audience.EVERYONE)
        self.assertEqual(audience.audience(line('x', condition('PcSex', 1)), NOBODY), {1})
        self.assertEqual(audience.audience(line('x', condition('PcSex', 1, 'NotEqual')), NOBODY),
                         {0})
        # A male speaker with SameSex = 1 speaks to men.
        self.assertEqual(audience.audience(line('x', condition('SameSex', 1)), NOBODY), {0})
        self.assertEqual(audience.audience(line('x', condition('SameSex', 1), sex='Female'),
                                           NOBODY), {1})
        both = line('x', condition('SameSex', 1), condition('PcSex', 1))
        self.assertEqual(audience.audience(both, NOBODY), frozenset())

    def test_a_flipped_filter_on_one_text_is_a_finding(self) -> None:
        out = found(build('core', line('¿Sí?', condition('SameSex', 1))),
                    build('pfp', line('¿Sí?', condition('SameSex', 0))))
        self.assertEqual([(f.iid, f.topic, f.text, f.heard) for f in out],
                         [('1', 'Hello', '¿Sí?', (('core', 'male'), ('pfp', 'female')))])

    def test_one_audience_in_every_build_is_no_finding(self) -> None:
        self.assertEqual(found(build('core', line('¿Sí?', condition('PcSex', 0))),
                               build('pfp', line('¿Sí?', condition('SameSex', 1)))), [])

    def test_a_deleted_line_does_not_count(self) -> None:
        self.assertEqual(found(build('core', line('hermano', condition('PcSex', 0))),
                               build('pfp', line('hermano', flags='DELETED'))), [])

    def test_a_mod_line_with_its_own_text_is_compared_per_text(self) -> None:
        core = build('core', line('Sí, señor.', condition('PcSex', 0)))
        mod = build('pfp', line('Sí, señora.', condition('PcSex', 1)))
        fixed = build('bundle', line('Sí, señora.', condition('PcSex', 1)))
        self.assertEqual(found(core, mod, fixed), [])
        out = found(core, mod, build('bundle', line('Sí, señora.')))
        self.assertEqual([f.heard for f in out], [(('pfp', 'female'), ('bundle', 'either'))])


class KeepTest(unittest.TestCase):
    def keep(self, *rows: str) -> keeps.Keeps:
        handle, path = tempfile.mkstemp(suffix='.tsv')
        self.addCleanup(os.unlink, path)
        with os.fdopen(handle, 'w', encoding='utf-8') as out:
            out.write('# ' + '\t'.join(audience.KEEP_COLUMNS) + '\n')
            out.writelines(row + '\n' for row in rows)
        return keeps.read(path, audience.KEEP_COLUMNS)

    def findings(self, text: str) -> list[audience.Finding]:
        return found(build('core', line(text, condition('SameSex', 1))),
                     build('pfp', line(text, condition('SameSex', 0))))

    def test_a_row_on_the_exact_text_excuses_the_finding(self) -> None:
        kept = self.keep('1\tHello\t¿Sí?\tno address')
        self.assertEqual(audience.judge(self.findings('¿Sí?'), kept), ([], []))

    def test_an_edited_text_leaves_the_row_stale_and_the_finding_back(self) -> None:
        for text in ('¿Sí, señora?', '¿sí?'):  # a change of case is an edit too
            with self.subTest(text=text):
                kept = self.keep('1\tHello\t¿Sí?\tno address')
                left, stale = audience.judge(self.findings(text), kept)
                self.assertEqual([f.text for f in left], [text])
                self.assertEqual([row.values for row in stale], [('1', 'Hello', '¿Sí?')])


if __name__ == '__main__':
    unittest.main()
