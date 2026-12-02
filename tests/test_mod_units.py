"""The unit plan of a mod layer's dialogue (tools/mods/units.py) and its
selection through `strings list` and `strings units`."""
from __future__ import annotations

from typing import Any
import unittest

import mod_fixture as fx
from test_mod_lines import entry, journal, source, tests_journal
from test_mod_store import Fixture
from tools.mods import quests, strings as mod_strings, units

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

    def test_a_unit_and_a_journal_together_are_refused(self) -> None:
        self.make(source())
        code, _out, err = self.run_quiet(mod_strings.main, [
            'list', '--layer', 'ed', '--unit', 'Q_One', '--journal', 'Q_One'])
        self.assertEqual(code, 1)
        self.assertIn('not with --journal', err)


if __name__ == '__main__':
    unittest.main()
