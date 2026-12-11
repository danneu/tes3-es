"""The audience check: one text, one audience by player sex in every build."""

import json
import os
from pathlib import Path
import shutil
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


class RedefinedSpeakerTest(unittest.TestCase):
    """A mod's NPC record can flip the audience of lines it never defines."""

    def builds(self, npc_flags: str) -> list[audience.Finding]:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        plugin = root / 'Core'
        (plugin / '02_Dialogue').mkdir(parents=True)
        spoken = line('¿Sí?', condition('SameSex', 1), sex='')
        spoken['speaker_id'] = 'Brerama Selas'
        (plugin / '02_Dialogue' / '0001_Hello.json').write_text(json.dumps(
            [{'type': 'Dialogue', 'id': 'Hello'}, spoken]), encoding='utf-8')
        (plugin / '01_Npc.json').write_text(json.dumps(
            [{'type': 'Npc', 'id': 'Brerama Selas', 'npc_flags': ''}]), encoding='utf-8')
        mod = [{'type': 'Npc', 'id': 'brerama selas', 'npc_flags': npc_flags}]
        builds, keys = audience.assemble('core', [plugin], [('pfp', mod)], [('pfp', ['pfp'])])
        return audience.findings(builds, keys)

    def test_a_mod_npc_that_flips_the_speaker_s_sex_makes_her_line_a_finding(self) -> None:
        self.assertEqual([(f.iid, f.heard) for f in self.builds('FEMALE')],
                         [('1', (('core', 'male'), ('pfp', 'female')))])

    def test_a_mod_npc_that_keeps_the_speaker_s_sex_is_no_finding(self) -> None:
        self.assertEqual(self.builds('AUTO_CALCULATE'), [])


class HearingTest(unittest.TestCase):
    """What ctx and a batch item show a writer: who hears one line in each build."""

    def heard(self, *builds: audience.Build,
              owned: dict[str, set[audience.LineKey]] | None = None) -> str:
        found = audience.hearing(list(builds), ('hello', '1'), owned or {})
        return audience.heard_line(found)

    def test_builds_that_differ_say_the_spanish_must_name_neither_sex(self) -> None:
        core = build('core', line('¡Suéltalo, mujer!', condition('SameSex', 1)))
        flipped = line('¡Suéltalo, mujer!', condition('SameSex', 0))
        pfp = audience.Build('pfp', {('hello', '1'): flipped}, {}, NOBODY, ('pfp',))
        both = audience.Build('bundle', {('hello', '1'): flipped}, {}, NOBODY,
                              ('pfp', 'errata'))
        self.assertEqual(self.heard(core, pfp, both),
                         'core: male; pfp, bundle: female -- ' + audience.NEITHER)

    def test_builds_that_agree_name_their_one_audience(self) -> None:
        rec = line('¿Sí?', condition('PcSex', 0))
        self.assertEqual(self.heard(build('core', rec), build('pfp', rec)), 'core, pfp: male')

    def test_the_store_not_the_built_text_says_whose_text_a_build_says(self) -> None:
        """Intent: a build says the layer's text unless a mod layer in it owns the line.
        Why it exists: RUN-A422's verifier could not see the errata flip a line, and a
        built plugin made before an edit holds the old text, so grouping builds by built
        text would hide the flip from the writer making that edit.
        Scenario: core's line was just edited; pfp's build holds the old text."""
        core = build('core', line('¡Suéltalo, mujer!', condition('SameSex', 1)))
        lagging = audience.Build('pfp', {('hello', '1'): line('¡Suéltalo!', condition(
            'SameSex', 0))}, {}, NOBODY, ('pfp',))
        self.assertIn(audience.NEITHER, self.heard(core, lagging))
        self.assertEqual(self.heard(core, lagging, owned={'pfp': {('hello', '1')}}),
                         'core: male; pfp: its own text')

    def test_a_mod_layer_sees_the_builds_its_text_reaches(self) -> None:
        rec = line('¿Sí?', condition('SameSex', 1))
        flipped = line('¿Sí?', condition('SameSex', 0))
        builds = [build('core', rec),
                  audience.Build('pfp', {('hello', '1'): flipped}, {}, NOBODY, ('pfp',)),
                  audience.Build('bundle', {('hello', '1'): flipped}, {}, NOBODY,
                                 ('pfp', 'errata'))]
        owned = {'pfp': {('hello', '1')}}
        found = audience.hearing(builds, ('hello', '1'), owned, ('pfp',))
        self.assertEqual(audience.heard_line(found), 'pfp, bundle: female; core: its own text')
        # A line the mod leaves with core's Spanish is core's text in core too.
        found = audience.hearing(builds, ('hello', '1'), {}, ('pfp',))
        self.assertIn(audience.NEITHER, audience.heard_line(found))

    def test_a_line_only_the_mod_has_is_silent_in_core(self) -> None:
        mod = audience.Build('pfp', {('hello', '1'): line('¿Sí?')}, {}, NOBODY, ('pfp',))
        core = audience.Build('core', {}, {}, NOBODY)
        self.assertEqual(audience.heard_line(audience.hearing([core, mod], ('hello', '1'), {},
                                                              ('pfp',))),
                         'pfp: either; core: silent')

    def test_a_build_that_drops_the_line_is_silent(self) -> None:
        self.assertEqual(self.heard(build('core', line('hermano', condition('PcSex', 0))),
                                    build('pfp', line('hermano', flags='DELETED'))),
                         'core: male; pfp: silent')

    def test_a_line_nobody_speaks_has_no_audience(self) -> None:
        journal = line('Hablé con él.')
        journal['data']['dialogue_type'] = 'Journal'
        self.assertEqual(audience.hearing([build('core', journal)], ('hello', '1'), {}), [])


class KeepTest(unittest.TestCase):
    def keep(self, *rows: str) -> keeps.Keeps:
        handle, path = tempfile.mkstemp(suffix='.tsv')
        self.addCleanup(os.unlink, path)
        with os.fdopen(handle, 'w', encoding='utf-8') as out:
            out.write('# ' + '\t'.join(audience.KEEP_COLUMNS) + '\n')
            out.writelines(row + '\n' for row in rows)
        return audience.read_keep(path)

    def findings(self, text: str) -> list[audience.Finding]:
        return found(build('core', line(text, condition('SameSex', 1))),
                     build('pfp', line(text, condition('SameSex', 0))))

    def test_a_row_on_the_exact_text_excuses_the_finding(self) -> None:
        kept = self.keep('1\tHello\t¿Sí?\tno address')
        self.assertEqual(audience.judge(self.findings('¿Sí?'), kept), ([], []))

    def test_a_marker_is_no_edit_to_the_text_a_row_keeps(self) -> None:
        """Intent: builds are compared, and a row kept, on the text the window shows.
        Why it exists: markers land build by build (TOOL-0804); grouping on the raw
        text would split one shown line in two and leave its row stale.
        Scenario: only core carries the marker; the row keeps the plain words."""
        out = found(build('core', line('¿Sí, @forastero\x7f#?', condition('SameSex', 1))),
                    build('pfp', line('¿Sí, forastero?', condition('SameSex', 0))))
        self.assertEqual([f.heard for f in out], [(('core', 'male'), ('pfp', 'female'))])
        kept = self.keep('1\tHello\t¿Sí, forastero?\tno address')
        self.assertEqual(audience.judge(out, kept), ([], []))

    def test_a_voice_subtitle_shows_the_marks_so_they_count(self) -> None:
        voice = [line(text, condition('SameSex', side)) for text, side
                 in (('¿Sí, @forastero#?', 1), ('¿Sí, forastero?', 0))]
        for rec in voice:
            rec['data']['dialogue_type'] = 'Voice'
        self.assertEqual(found(build('core', voice[0]), build('pfp', voice[1])), [])

    def test_an_edited_text_leaves_the_row_stale_and_the_finding_back(self) -> None:
        for text in ('¿Sí, señora?', '¿sí?'):  # a change of case is an edit too
            with self.subTest(text=text):
                kept = self.keep('1\tHello\t¿Sí?\tno address')
                left, stale = audience.judge(self.findings(text), kept)
                self.assertEqual([f.text for f in left], [text])
                self.assertEqual([row.values for row in stale], [('1', 'Hello', '¿Sí?')])


if __name__ == '__main__':
    unittest.main()
