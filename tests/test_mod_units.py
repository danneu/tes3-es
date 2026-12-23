"""The unit plan of a mod layer's dialogue (tools/mods/units.py) and its
selection through `strings list` and `strings units`."""
from __future__ import annotations

from typing import Any
import unittest

import mod_fixture as fx
from test_mod_lines import entry, journal, source, tests_journal
from test_mod_store import Fixture
from tools.mods import generate, quests, strings as mod_strings, units

Record = dict[str, Any]


def line(iid: str, text: str, speaker: str = '', **extra: Any) -> Record:
    return fx.info(iid, '', text, speaker_id=speaker, **extra)


def global_filter(name: str) -> Record:
    return {'index': 0, 'filter_type': 'Global', 'function': 'Global', 'comparison': 'Equal',
            'id': name, 'value': {'type': 'Integer', 'data': 1}}


def choice(value: int) -> Record:
    return {'index': 0, 'filter_type': 'Function', 'function': 'Choice', 'comparison': 'Equal',
            'id': '', 'value': {'type': 'Integer', 'data': value}}


def quests_mod() -> list[Record]:
    """Three quests and the lines the signals read: q_b's shared line joins
    it to q_a; q_c stands alone."""
    return [fx.script('q_a_sc', 'Journal "q_a" 10', 'set q_state to 1', 'set Random100 to 5'),
            fx.script('weather_sc', 'set Random100 to 7'),
            journal('q_a'), entry('a1', 0, 'Quest A', quest_state='Name'),
            entry('a2', 10, 'I began A.'),
            journal('q_b'), entry('b1', 10, 'I began B.'),
            journal('q_c'), entry('c1', 10, 'I began C.'),
            fx.topic('kept'),
            line('k1', 'Both quests.', 'ann', filters=[tests_journal('q_b', 10)],
                 script_text='Journal q_a 20\r\nChoice "Yes." 1 "No." 2'),
            line('k2', 'You said yes.', 'ann', filters=[choice(1)]),
            line('k3', 'A vanilla gate.', 'cid', filters=[tests_journal('B8_MeetVivec', 50)]),
            line('k4', 'Ann again.', 'ann'),
            fx.topic('mixed'),
            line('m1', 'For A.', 'bob', filters=[tests_journal('q_a', 10)]),
            line('m2', 'For C.', 'bob', filters=[tests_journal('q_c', 10)]),
            line('m3', 'After C.', 'bob'),
            line('m4', 'Nobody.', ''), line('m5', 'Nobody again.', ''),
            line('m6', 'Nobody more.', ''), line('m7', 'Nobody still.', ''),
            line('m8', 'Nobody at all.', ''),
            fx.topic('weather'),
            line('w1', 'Ann on the weather.', 'ann'),
            line('w2', 'A quest state.', 'dan', filters=[global_filter('q_state')]),
            line('w3', 'A random rumour.', 'dan', filters=[global_filter('Random100')]),
            dict(fx.topic('Greeting 1'), dialogue_type='Greeting'),
            line('g1', 'Hello.', 'eve')]


def places(records: list[Record]) -> dict[str, tuple[str, str, str]]:
    return {key.split(':', 1)[1]: (place.group, place.block, place.how)
            for key, place in units.plan(records).places.items()}


class PlanTests(unittest.TestCase):
    def test_a_shared_line_goes_once_to_its_first_journal_and_joins_the_quests(self) -> None:
        found = places(quests_mod())
        self.assertEqual(found['kept:k1'], ('q_a', 'q_b', units.NAMED))
        self.assertEqual([found[f'{q}:{e}'] for q, e in (('q_a', 'a1'), ('q_b', 'b1'))],
                         [('q_a', 'q_a', units.ENTRY), ('q_a', 'q_b', units.ENTRY)])
        self.assertEqual(found['q_c:c1'], ('q_c', 'q_c', units.ENTRY))

    def test_a_journal_the_mod_lacks_joins_and_places_nothing(self) -> None:
        self.assertEqual(places(quests_mod())['kept:k3'], ('kept', 'kept', units.TOPIC))

    def test_a_journal_less_line_takes_the_first_signal_naming_one_quest(self) -> None:
        found = places(quests_mod())
        # Its parent offers the choice it answers.
        self.assertEqual(found['kept:k2'], ('q_a', 'q_b', 'choice chain'))
        # Its speaker names q_a in this topic.
        self.assertEqual(found['kept:k4'], ('q_a', 'q_b', 'speaker+topic'))
        # Bob names q_a and q_c here; the line before his names q_c alone.
        self.assertEqual(found['mixed:m3'], ('q_c', 'q_c', 'neighbour'))
        # A global only q_a's script sets.
        self.assertEqual(found['weather:w2'], ('q_a', 'q_a', 'global'))

    def test_a_global_anything_else_sets_and_a_speaker_alone_tie_nothing(self) -> None:
        """Regression, D8 scope: Random100 put 3,154 rumours in one quest;
        owner ruling: a line its speaker alone ties stays in its topic."""
        found = places(quests_mod())
        self.assertEqual(found['weather:w3'], ('weather', 'weather', units.TOPIC))
        self.assertEqual(found['weather:w1'], ('weather', 'weather', units.TOPIC))

    def test_a_topic_most_of_whose_lines_one_quest_names_owns_the_rest(self) -> None:
        mod = quests_mod()
        mod += [fx.topic('owned'), line('o1', 'A1.', 'x', filters=[tests_journal('q_c', 1)]),
                line('o2', 'A2.', 'y', filters=[tests_journal('q_c', 2)]), line('o3', 'Rest.')]
        self.assertEqual(places(mod)['owned:o3'], ('q_c', 'q_c', 'topic owner'))

    def test_every_line_has_one_place_in_plan_order(self) -> None:
        plan = units.plan(quests_mod())
        self.assertEqual(len(plan.places), 20)
        self.assertEqual(plan.units(), ['q_a', 'q_c', 'kept', 'mixed', 'weather', 'Greeting 1'])
        self.assertEqual(plan.journals, {'q_a': ['q_a', 'q_b'], 'q_c': ['q_c']})
        # A group's entries come first, then its lines block by block.
        self.assertEqual([key.split(':', 1)[1] for key, place in plan.places.items()
                          if place.group == 'q_a'],
                         ['q_a:a1', 'q_a:a2', 'q_b:b1', 'kept:k1', 'kept:k2', 'kept:k4',
                          'mixed:m1', 'weather:w2'])

    def test_picks_take_units_and_parts(self) -> None:
        plan = units.plan(quests_mod())
        self.assertEqual(set(plan.picks(['Q_C']).values()), {quests.Pick('q_c', 'q_c')})
        self.assertEqual({pick.group for pick in plan.picks(parts=[units.TOPICS]).values()},
                         {'kept', 'mixed', 'weather', 'Greeting 1'})
        for unit, part in ((['nothing'], []), ([], ['all'])):
            with self.subTest(unit=unit, part=part), self.assertRaises(ValueError):
                plan.picks(unit, part)


class PartitionTests(unittest.TestCase):
    def partition(self, strings: list[tuple[str, str, str, str]], refused: dict[str, str],
                  has_id: Any = lambda _topic: True) -> units.Partition:
        records = quests_mod()
        return units.partition(units.plan(records), records, strings, refused,
                               mod_strings.REASONS, mod_strings.NEEDED, has_id)

    def test_every_string_is_in_one_part(self) -> None:
        k1, k2 = 'DialogueInfo:kept:k1', 'DialogueInfo:kept:k2'
        found = self.partition([
            (k1, 'text', 'Both quests.', generate.NEW_STRING),
            (k1, units.LITERAL_FIELD, 'Yes.', generate.OWN),
            (k1, units.LITERAL_FIELD, 'No.', generate.CORE),
            # A split line's halves: one still needs our Spanish.
            (k2, 'text', 'You said yes.', generate.OWN),
            (k2, 'text', 'You said yes.', generate.CHANGED_STRING),
            ('DialogueInfo:kept:k4', 'text', 'Ann again.', generate.CLIP_PARTNERS),
            # A string of no record of the plan is no business of it.
            ('Script:q_a_sc', 'text:literal', 'Hi.', generate.NEW_STRING)],
            {'DialogueInfo:mixed:m1': 'new topic'})
        parts = found.parts
        self.assertEqual(parts[(k1, 'text', 'Both quests.')], (units.PLANNED, 'new'))
        self.assertEqual(parts[(k1, units.LITERAL_FIELD, 'Yes.')], (units.DONE, 'own'))
        self.assertEqual(parts[(k1, units.LITERAL_FIELD, 'No.')], (units.CORE, 'core'))
        self.assertEqual(parts[(k2, 'text', 'You said yes.')], (units.PLANNED, 'changed'))
        self.assertEqual(parts[('DialogueInfo:kept:k4', 'text', 'Ann again.')],
                         (units.REFUSED, 'partners'))
        self.assertEqual(parts[('DialogueInfo:mixed:m1', 'text', 'For A.')],
                         (units.REFUSED, 'new topic'))
        # Every other string neither resolves nor is refused.
        self.assertEqual(len(parts), 6)
        self.assertEqual(len(found.problems), len(units.universe(quests_mod())) - 6)
        self.assertIn("DialogueInfo:q_a:a1 text 'Quest A': in no part: neither resolved "
                      'nor refused', found.problems)

    def test_a_string_the_mod_does_not_hold_is_a_problem(self) -> None:
        found = self.partition([('DialogueInfo:kept:k1', 'text', 'Other.', generate.OWN)], {})
        self.assertIn('the English mod does not hold', found.problems[0])

    def test_a_unit_lists_its_topics_without_a_spanish_id(self) -> None:
        mod = quests_mod()
        next(r for r in mod if r.get('id') == 'w1')['script_text'] = 'AddTopic "the storm"'
        found = units.partition(units.plan(mod), mod, [], {}, mod_strings.REASONS,
                                mod_strings.NEEDED,
                                lambda topic: topic not in ('mixed', 'the storm'))
        self.assertEqual(found.missing, {'q_a': ['mixed'], 'q_c': ['mixed'], 'mixed': ['mixed'],
                                         'weather': ['the storm']})


class ListTests(Fixture):
    def test_a_list_by_unit_gives_the_plan_as_group_and_block(self) -> None:
        self.make(source())
        listed = self.root / 'list.tsv'
        code, _out, err = self.run_quiet(mod_strings.main, [
            'list', '--layer', 'ed', '--unit', 'q_one', '--out', str(listed)])
        self.assertEqual(code, 0, err)
        rows = mod_strings.read_tsv(listed)
        self.assertEqual([(r['id'], r['english'], r['group'], r['block']) for r in rows], [
            ('j1', 'The Quest', 'Q_One', 'Q_One'), ('j2', 'I met Ann.', 'Q_One', 'Q_One'),
            ('j3', 'I began.', 'Q_One', 'Q_One'),
            ('k3', 'See the rumors of Kept.', 'Q_One', 'Q_One'), ('k3', 'Yes.', 'Q_One', 'Q_One'),
            ('k3', 'No.', 'Q_One', 'Q_One'), ('k4', 'Fine.', 'Q_One', 'Q_One'),
            ('k5', 'Unrelated.', 'Q_One', 'Q_One')])

    def novel(self) -> list[Record]:
        """The fixture's quests, and a line of Q_Two in a topic with no
        Spanish id."""
        return source() + [fx.topic('novel'),
                           fx.info('n1', '', 'Something new.', speaker_id='ann',
                                   filters=[tests_journal('Q_Two', 5)])]

    def test_plan_partitions_every_string_and_names_the_units_that_wait(self) -> None:
        self.make(self.novel())
        report = self.root / 'plan.tsv'
        code, out, err = self.run_quiet(mod_strings.main, [
            'plan', '--layer', 'ed', '--check', '--out', str(report), '--unit', 'Q_Two'])
        self.assertEqual(code, 0, err)
        self.assertIn('strings: 9 planned, 0 done, 0 core, 1 refused; 0 problems', out)
        self.assertIn('quests: 2 units, 1 ready, 1 wait for 1 topic ids', out)
        self.assertIn('unit Q_Two: 1 planned, 0 done, 0 core, 1 refused', out)
        rows = [line.split('\t') for line in report.read_text().splitlines()[2:]]
        self.assertEqual(rows[-1], ['DialogueInfo:novel:n1', 'text', 'Something new.',
                                    units.REFUSED, 'new topic', 'Q_Two', 'Q_Two',
                                    units.NAMED])
        self.assertEqual(report.with_name('plan.waiting.tsv').read_text().splitlines()[1:],
                         ['Q_Two\tquests\tnovel'])

    def test_plan_finished_fails_a_unit_that_still_needs_spanish(self) -> None:
        self.make(self.novel())
        report = str(self.root / 'plan.tsv')
        code, out, _err = self.run_quiet(mod_strings.main, [
            'plan', '--layer', 'ed', '--out', report, '--unit', 'Q_One', '--finished'])
        self.assertEqual(code, 1)
        self.assertIn('finished: 0 of 1 units; still to translate: Q_One', out)
        code, _out, err = self.run_quiet(mod_strings.main, [
            'plan', '--layer', 'ed', '--out', report, '--finished'])
        self.assertEqual(code, 1)
        self.assertIn('--finished needs --unit or --part', err)

    def test_units_refuse_a_unit_that_waits_for_a_topic_id(self) -> None:
        self.make(self.novel())
        code, _out, err = self.run_quiet(mod_strings.main, [
            'units', '--layer', 'ed', '--prefix', 'p', '--unit', 'Q_Two'])
        self.assertEqual(code, 1)
        self.assertIn('the unit Q_Two waits for the Spanish ids of 1 topics: novel', err)
        self.assertFalse((self.root / 'tmp' / 'batches' / 'p.000.json').exists())

    def test_units_extract_a_ready_unit_whole_and_once(self) -> None:
        self.make(self.novel())
        code, out, err = self.run_quiet(mod_strings.main, [
            'units', '--layer', 'ed', '--prefix', 'p', '--last', '9', '--unit', 'Q_One',
            '--chunk', '4'])
        self.assertEqual(code, 0, err)
        self.assertIn('8 selected in 3 chunks', out)

    def test_the_extract_proof_names_a_row_missed_or_doubled(self) -> None:
        rows = [{'record': r, 'key': r, 'field': 'text', 'english': r} for r in ('a', 'b', 'c')]

        def item(record: str) -> dict[str, Any]:
            return {'field': 'text', 'meta': {'record': record, 'key': record, 'english': record}}
        self.assertEqual(mod_strings.extract_problems(rows, [[item('a'), item('b')],
                                                             [item('c')]]), [])
        self.assertEqual(mod_strings.extract_problems(rows, [[item('a'), item('b')],
                                                             [item('b'), item('d')]]), [
            "b text 'b': selected 1 times, extracted 2",
            "c text 'c': selected 1 times, extracted 0",
            "d text 'd': extracted but not selected"])

    def test_the_extract_proof_passes_a_line_the_parent_splits(self) -> None:
        """One English record on two Spanish halves is two rows, each once;
        a half missed or doubled is still named."""
        rows = [{'record': 'a', 'key': k, 'field': 'text', 'english': 'e'} for k in ('m', 'f')]

        def half(key: str) -> dict[str, Any]:
            return {'field': 'text', 'meta': {'record': 'a', 'key': key, 'english': 'e'}}
        self.assertEqual(mod_strings.extract_problems(rows, [[half('M')], [half('f')]]), [])
        self.assertEqual(mod_strings.extract_problems(rows, [[half('m'), half('m')]]), [
            "a (m) text 'e': selected 1 times, extracted 2",
            "a (f) text 'e': selected 1 times, extracted 0"])

    def test_a_unit_and_a_journal_together_are_refused(self) -> None:
        self.make(source())
        code, _out, err = self.run_quiet(mod_strings.main, [
            'list', '--layer', 'ed', '--unit', 'Q_One', '--journal', 'Q_One'])
        self.assertEqual(code, 1)
        self.assertIn('not with --journal', err)


if __name__ == '__main__':
    unittest.main()
