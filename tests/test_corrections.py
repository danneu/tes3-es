"""The base-game corrections log: the generated plugin and its gate (DECISIONS 431)."""
from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fixture_layers import Declared, build, write

from tools import layout
from tools.build import corrections as gen
from tools.checks import corrections as gate
from tools.tree import align

Record = dict[str, Any]
HEAD = '# type\tid\ttopic\tfield\twas\tnow\twrong\tevidence\tlead\n'


def race(value: int, comparison: str = 'Equal') -> Record:
    return {'index': 0, 'filter_type': 'Global', 'function': 'VariableCompare',
            'comparison': comparison, 'id': 'PCRace', 'value': {'type': 'Integer', 'data': value}}


def sex(value: int) -> Record:
    return {'index': 1, 'filter_type': 'Function', 'function': 'PcSex', 'comparison': 'Equal',
            'id': '', 'value': {'type': 'Integer', 'data': value}}


def info(iid: str, prev: str, filters: list[Record], text: str = 'Hola.') -> Record:
    return {'type': 'DialogueInfo', 'flags': '', 'id': iid, 'prev_id': prev, 'next_id': '',
            'data': {'dialogue_type': 'Voice'}, 'speaker_race': 'Khajiit', 'text': text,
            'filters': filters, 'script_text': ';PCRace=1'}


def topic(name: str = 'Hello') -> Record:
    return {'type': 'Dialogue', 'flags': '', 'id': name, 'dialogue_type': 'Voice'}


def header(*masters: str) -> list[Record]:
    return [{'type': 'Header', 'flags': '', 'version': 1.3, 'file_type': 'Esp', 'author': 'a',
             'description': 'd', 'num_objects': 0, 'masters': [[f'{m}.esm', 7] for m in masters]}]


class Fixture(unittest.TestCase):
    """A core layer of two plugins, the English dumps and a log."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tree = build(self.root, Declared('core', masters=['Morrowind', 'Tribunal'],
                                              plugins=[('Morrowind (es)', 'Morrowind'),
                                                       ('Tribunal (es)', 'Tribunal')]))
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        male = info('1', '0F', [race(2), sex(0)], 'argoniano')
        male['next_id'] = '1F'
        male['_note'] = 'a translator note'
        twin = info('1F', '1', [race(2), sex(1)], 'argoniana')
        self.spanish: dict[str, list[Record]] = {
            'Morrowind (es)': [topic(), info('0', '', [race(3)]), male, twin,
                               info('2', '1F', [race(0, 'GreaterEqual')])],
            'Tribunal (es)': [topic()]}
        # align's id pairs: (Spanish topic, core id, English topic, English id).
        self.pairs: list[tuple[str, str, str, str]] = []
        self.english: dict[str, list[Record]] = {
            'Morrowind': [header()[0], topic(), info('0', '', [race(3)]),
                          info('1', '0', [race(2)], 'Argonian'),
                          info('2', '1', [race(0, 'GreaterEqual')])],
            'Tribunal': [header('Morrowind')[0]]}
        self.write()

    def write(self) -> None:
        for name, records in self.spanish.items():
            base = self.tree.place('core', 'plugins') / name
            master = name.removesuffix(' (es)')
            masters = ['Morrowind'] + ([master] if master != 'Morrowind' else [])
            write(base / '00_Header.json', json.dumps(header(*masters)))
            write(base / '01_Dialogue' / '0000_Hello.json', json.dumps(records, indent=2))
        for name, records in self.english.items():
            write(self.tree.english(name), json.dumps(records))
        write(Path(align.id_pairs_path(str(self.tree.aligned('core')))),
              '\t'.join(align.IDS_COLUMNS) + '\n'
              + ''.join('\t'.join(pair + ('core',)) + '\n' for pair in self.pairs))

    def log(self, *rows: str) -> None:
        write(self.tree.place('core', 'corrections'), HEAD + ''.join(r + '\t\n' for r in rows))

    def problems(self) -> list[str]:
        return [p.kind for p in gate.run('core')[0]]

    def checked(self) -> tuple[list[Record], gen.Plan]:
        """The plan as the gate makes it: with the English dumps, ties checked."""
        return gen.generate('core', [self.tree.english(m) for m in ('Morrowind', 'Tribunal')])


ROW = 'DialogueInfo\t1\t\tfilters[0].value.data\t2\t1\twrong\tevidence'


class GenerateTest(Fixture):
    def test_a_split_line_is_overridden_whole_with_its_twin_after_its_dial(self) -> None:
        self.log(ROW)
        records, made = gen.generate('core')
        self.assertEqual([r['type'] for r in records],
                         ['Header', 'Dialogue', 'DialogueInfo', 'DialogueInfo'])
        male, twin = records[2], records[3]
        self.assertEqual((male['id'], male['prev_id'], twin['id'], twin['prev_id']),
                         ('1', '0F', '1F', '1'))
        self.assertEqual([f['value']['data'] for f in male['filters']], [1, 0])
        self.assertEqual([f['value']['data'] for f in twin['filters']], [1, 1])
        self.assertEqual(twin['text'], 'argoniana')
        self.assertNotIn('_note', male)
        self.assertEqual(records[0]['masters'], [['Morrowind.esm', 7], ['Morrowind (es).esp', 0]])
        self.assertEqual(records[0]['num_objects'], 3)
        self.assertEqual(made.used, {2})  # the row is the log's second line
        self.assertEqual(self.problems(), [])

    def test_the_last_core_plugin_that_defines_a_line_supplies_it(self) -> None:
        self.spanish['Tribunal (es)'].append(info('2', '0', [race(0, 'GreaterEqual')]))
        self.write()
        self.log('DialogueInfo\t2\t\tfilters[0].comparison\t"GreaterEqual"\t"Equal"\tw\te')
        records, _made = gen.generate('core')
        self.assertEqual(records[0]['masters'], [['Morrowind.esm', 7], ['Tribunal.esm', 7],
                                                 ['Tribunal (es).esp', 0]])
        self.assertEqual(records[2]['prev_id'], '0')
        self.assertEqual(records[2]['filters'][0]['comparison'], 'Equal')
        self.assertEqual(self.problems(), [])

    def test_content_lists_the_plugin_last_only_with_a_log(self) -> None:
        self.assertEqual(self.tree.content('core')[-1], 'Tribunal (es).esp')
        self.log(ROW)
        self.assertEqual(self.tree.content('core'),
                         ['Morrowind (es).esp', 'Tribunal (es).esp', 'Correcciones (es).esp'])

    def test_a_malformed_log_is_a_read_problem(self) -> None:
        self.log('DialogueInfo\t1\t\tfilters[0].value.data\ttwo\t1\tw\te')
        self.assertEqual(self.problems(), ['read'])
        self.log('DialogueInfo\t1\t\tfilters[0]..data\t2\t1\tw\te')
        self.assertEqual(self.problems(), ['read'])
        self.log('DialogueInfo\t1\t\tfilters[0].value.data\t2\t1\tw')
        self.assertEqual(self.problems(), ['read'])

    def test_the_lead_column_is_empty_or_pfp(self) -> None:
        place = self.tree.place('core', 'corrections')
        for lead in ('', 'pfp'):
            write(place, HEAD + ROW + f'\t{lead}\n')
            self.assertEqual([r.lead for r in gen.read(place)], [lead])
        write(place, HEAD + ROW + '\tPfP\n')
        with self.assertRaisesRegex(gen.CorrectionsError, 'lead'):
            gen.read(place)
        write(place, HEAD + ROW + '\n')  # eight columns
        with self.assertRaisesRegex(gen.CorrectionsError, '8 columns'):
            gen.read(place)


class GateTest(Fixture):
    def test_each_defect_goes_red(self) -> None:
        cases = {
            'english': 'DialogueInfo\t0\t\tfilters[0].value.data\t3\t1\tw\te',
            'core': 'DialogueInfo\t2\t\tfilters[0].value.data\t1\t2\tw\te',
            'twin': 'DialogueInfo\t1F\t\tfilters[0].value.data\t2\t1\tw\te',
            'field': 'DialogueInfo\t1\t\ttext\t"x"\t"y"\tw\te',
            'same': 'DialogueInfo\t1\t\tfilters[0].value.data\t2\t2\tw\te',
            'missing': 'DialogueInfo\t9\t\tfilters[0].value.data\t2\t1\tw\te',
            'type': 'Npc\t1\t\tdata.level\t2\t1\tw\te',
        }
        self.english['Morrowind'][2]['filters'][0]['value']['data'] = 4
        self.write()
        for kind, row in cases.items():
            with self.subTest(kind=kind):
                self.log(row)
                self.assertIn(kind, self.problems())
        self.log(ROW, ROW)
        self.assertIn('duplicate', self.problems())

    def test_a_row_on_another_slot_than_the_english_is_refused(self) -> None:
        self.english['Morrowind'][3]['filters'] = [sex(0) | {'index': 0}]
        self.english['Morrowind'][3]['filters'][0]['value']['data'] = 2
        self.write()
        self.log(ROW)
        self.assertEqual(self.problems(), ['slot'])

    def test_a_field_no_row_logs_or_a_missing_twin_is_a_diff(self) -> None:
        self.log(ROW)
        records, made = gen.generate('core')
        self.assertEqual(gate.check_plugin(records, made), [])
        changed = copy.deepcopy(records)
        records[2]['speaker_race'] = 'Nord'
        self.assertEqual([p.detail for p in gate.check_plugin(records, made)],
                         ['speaker_race changed, no row logs it'])
        del changed[3]
        self.assertEqual([p.detail for p in gate.check_plugin(changed, made)],
                         ['a split line generated without its twin'])

    def test_a_logged_field_must_hold_its_now(self) -> None:
        self.log(ROW)
        records, made = gen.generate('core')
        records[2]['filters'][0]['value']['data'] = 7
        self.assertEqual([p.detail for p in gate.check_plugin(records, made)],
                         ['filters[0].value.data holds 7, not the now 1'])

    def test_a_masters_own_pcsex_line_needs_no_twin(self) -> None:
        # Line 2 tests PcSex 0 in the master itself: core never split it,
        # so no twin follows it and none is generated.
        for records in (self.spanish['Morrowind (es)'], self.english['Morrowind']):
            records[-1]['filters'].append(sex(0))
        self.write()
        self.log('DialogueInfo\t2\t\tfilters[0].comparison\t"GreaterEqual"\t"Equal"\tw\te')
        records, _made = gen.generate('core')
        self.assertEqual([r['id'] for r in records[2:]], ['2'])
        self.assertEqual(self.problems(), [])

    def test_the_slot_variable_is_compared_ignoring_case(self) -> None:
        # The engine compares a variable's name ignoring case: core's NoLore
        # and the English nolore are one filter.
        self.spanish['Morrowind (es)'][1]['filters'][0]['id'] = 'NoLore'
        self.english['Morrowind'][2]['filters'][0]['id'] = 'nolore'
        self.write()
        self.log('DialogueInfo\t0\t\tfilters[0].value.data\t3\t1\tw\te')
        self.assertEqual(self.problems(), [])
        self.english['Morrowind'][2]['filters'][0]['id'] = 'Random100'
        self.write()
        self.assertEqual(self.problems(), ['slot'])

    def test_a_regenerated_id_finds_its_english_through_aligns_pairs(self) -> None:
        self.spanish['Morrowind (es)'][1]['id'] = '0b'
        self.english['Morrowind'] += [topic('Other'), info('0', '', [race(9)])]
        self.write()
        self.log('DialogueInfo\t0b\t\tfilters[0].value.data\t3\t1\tw\te')
        self.assertEqual([p.detail for p in gate.run('core')[0]],
                         ['not in the English masters'])
        self.pairs = [('Hello', '0b', 'Hello', '0')]
        self.write()
        self.assertEqual(self.problems(), [])
        # The pair names the English topic: the same id elsewhere is not it.
        self.pairs = [('Hello', '0b', 'Other', '0')]
        self.write()
        self.assertEqual(self.problems(), ['english'])

    def test_without_aligns_pairs_the_check_asks_for_align(self) -> None:
        self.log(ROW)
        Path(align.id_pairs_path(str(self.tree.aligned('core')))).unlink()
        with self.assertRaisesRegex(SystemExit, 'run `just align`'):
            gate.run('core')

    def test_an_id_in_two_english_topics_must_hold_was_in_each(self) -> None:
        self.english['Morrowind'] += [topic('Other'), info('0', '', [race(3)])]
        self.write()
        self.log('DialogueInfo\t0\t\tfilters[0].value.data\t3\t1\tw\te')
        self.assertEqual(self.problems(), [])
        self.english['Morrowind'][-1]['filters'][0]['value']['data'] = 4
        self.write()
        self.assertEqual([p.detail for p in gate.run('core')[0]],
                         ['the master holds 4, not the was 3 (in Other)'])


def cap(slot: int, value: int = 5, variable: str = 'PCRace') -> str:
    """A filter that bounds a variable from above, as a log cell."""
    return json.dumps(race(value, 'Less') | {'index': slot, 'id': variable})


class EmptySlotTest(Fixture):
    """A row whose was is null adds a filter in an empty slot (A395)."""

    def test_a_cap_is_added_to_both_halves_of_a_split_line(self) -> None:
        self.log(f'DialogueInfo\t1\t\tfilters[2]\tnull\t{cap(2)}\tw\te')
        records, made = gen.generate('core')
        male, twin = records[2], records[3]
        for rec, sex_value in ((male, 0), (twin, 1)):
            self.assertEqual([(f['index'], f['id'] or f['function'], f['value']['data'])
                              for f in rec['filters']],
                             [(0, 'PCRace', 2), (1, 'PcSex', sex_value), (2, 'PCRace', 5)])
        self.assertEqual(made.used, {2})
        self.assertEqual(self.problems(), [])

    def test_a_cap_on_a_line_that_is_not_split(self) -> None:
        self.log(f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1)}\tw\te')
        records, _made = gen.generate('core')
        self.assertEqual([r['id'] for r in records[2:]], ['0'])
        self.assertEqual(len(records[2]['filters']), 2)
        self.assertEqual(self.problems(), [])

    def test_a_cap_may_test_the_variable_another_row_sets(self) -> None:
        self.log('DialogueInfo\t0\t\tfilters[0].id\t"PCRace"\t"Random100"\tw\te',
                 f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1, 40, "Random100")}\tw\te')
        self.assertEqual(self.problems(), [])
        self.log(f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1, 40, "Random100")}\tw\te')
        self.assertEqual(self.problems(), ['empty'])

    def test_only_an_empty_slot_at_the_end_of_the_list(self) -> None:
        cases = {
            'not the end of the list': f'DialogueInfo\t1\t\tfilters[1]\tnull\t{cap(2)}\tw\te',
            'past the end of the list': f'DialogueInfo\t1\t\tfilters[3]\tnull\t{cap(2)}\tw\te',
            'a used slot': f'DialogueInfo\t1\t\tfilters[2]\tnull\t{cap(1)}\tw\te',
            'no slot': f'DialogueInfo\t1\t\tfilters[2]\tnull\t{cap(6)}\tw\te',
            'not a filter path': 'DialogueInfo\t1\t\tspeaker_class\tnull\t"Guard"\tw\te',
            'not a whole filter': 'DialogueInfo\t1\t\tfilters[2]\tnull\t{"index": 2}\tw\te',
            'another variable': f'DialogueInfo\t1\t\tfilters[2]\tnull\t{cap(2, 5, "Random100")}'
                                '\tw\te',
        }
        for name, row in cases.items():
            with self.subTest(name):
                self.log(row)
                self.assertEqual(self.problems(), ['empty'])
                self.assertFalse(self.checked()[1].used)

    def test_the_english_must_have_the_slot_empty(self) -> None:
        self.english['Morrowind'][3]['filters'].append(race(9) | {'index': 2})
        self.write()
        self.log(f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1)}\tw\te')
        self.assertEqual(self.problems(), [])
        self.english['Morrowind'][2]['filters'].append(race(9) | {'index': 1})
        self.write()
        self.assertEqual(self.problems(), ['english'])


class KeyTest(Fixture):
    """A null was on quest_state adds the flag, a null now removes it."""

    def flag(self, spanish: str | None, english: str | None) -> None:
        for records, value in ((self.spanish['Morrowind (es)'], spanish),
                               (self.english['Morrowind'], english)):
            line = next(r for r in records if r.get('id') == '0')
            line.pop('quest_state', None)
            if value is not None:
                line['quest_state'] = value
        self.write()

    def test_a_null_was_adds_the_flag(self) -> None:
        self.log('DialogueInfo\t0\t\tquest_state\tnull\t"Finished"\tw\te')
        records, _made = gen.generate('core')
        self.assertEqual(records[2]['quest_state'], 'Finished')
        self.assertEqual(self.problems(), [])
        self.flag(None, 'Name')
        self.assertEqual(self.problems(), ['english'])
        self.flag('Name', 'Name')
        self.assertEqual(self.problems(), ['core', 'english'])

    def test_a_null_now_removes_the_flag(self) -> None:
        self.flag('Finished', 'Finished')
        self.log('DialogueInfo\t0\t\tquest_state\t"Finished"\tnull\tw\te')
        records, made = gen.generate('core')
        self.assertNotIn('quest_state', records[2])
        self.assertEqual(gate.check_plugin(records, made), [])
        self.assertEqual(self.problems(), [])
        self.flag('Finished', 'Name')
        self.assertEqual(self.problems(), ['english'])

    def test_a_null_now_elsewhere_is_refused(self) -> None:
        # tes3conv refuses a null filter: no row removes one.
        self.log(f'DialogueInfo\t0\t\tfilters[0]\t{json.dumps(race(3))}\tnull\tw\te')
        self.assertEqual(self.problems(), ['field'])
        self.assertFalse(gen.generate('core')[1].used)

    def test_the_flag_takes_only_its_values(self) -> None:
        self.log('DialogueInfo\t0\t\tquest_state\tnull\t"Done"\tw\te')
        self.assertEqual(self.problems(), ['field'])
        self.log('DialogueInfo\t0\t\tquest_state\tnull\tnull\tw\te')
        self.assertIn('same', self.problems())


FUNCTIONS = {'Journal': 'JournalType', 'Global': 'VariableCompare', 'NotId': 'NotIdType',
             'Function': 'PcVampire'}


def probe(kind: str, variable: str, slot: int = 1) -> Record:
    """A filter of `kind` on `variable` in `slot`."""
    return {'index': slot, 'filter_type': kind, 'function': FUNCTIONS[kind],
            'comparison': 'Equal', 'id': variable, 'value': {'type': 'Integer', 'data': 0}}


class TieTest(Fixture):
    """A row may add a filter the game's data ties to the line (DEC-0472).
    Each case adds a filter to line 0, whose only filter tests PCRace."""

    def add(self, kind: str, variable: str, slot: int = 1) -> list[str]:
        self.log(f'DialogueInfo\t0\t\tfilters[1]\tnull\t{json.dumps(probe(kind, variable, slot))}'
                 '\tw\te')
        return self.problems()

    def test_a_sibling_of_the_topic_ties_it(self) -> None:
        self.spanish['Morrowind (es)'][4]['filters'].append(probe('Journal', 'a1_x'))
        self.write()
        self.assertEqual(self.add('Journal', 'A1_X'), [])
        self.assertEqual(self.add('Global', 'A1_X'), [])  # another type, the same variable
        self.assertEqual(self.add('Global', 'A1_Y'), ['empty'])  # another variable
        self.assertIn('empty', self.add('Journal', 'A1_X', 0))  # a used slot

    def test_a_siblings_speaker_field_ties_a_filter_on_its_id(self) -> None:
        self.assertEqual(self.add('NotId', 'Fargoth'), ['empty'])
        self.spanish['Morrowind (es)'][4]['speaker_id'] = 'fargoth'
        self.write()
        self.assertEqual(self.add('NotId', 'Fargoth'), [])
        # The line's own speaker field is no sibling.
        self.spanish['Morrowind (es)'][4]['speaker_id'] = ''
        self.spanish['Morrowind (es)'][1]['speaker_id'] = 'fargoth'
        self.write()
        self.assertEqual(self.add('NotId', 'Fargoth'), ['empty'])

    def test_a_sibling_testing_the_same_function_ties_a_function(self) -> None:
        # A Function filter has no variable: a line of the topic testing the
        # same function ties it; the script, quest and name rules never do.
        self.spanish['Morrowind (es)'][1]['script_text'] = 'if ( PcVampire )'
        self.write()
        self.assertEqual(self.add('Function', ''), ['empty'])
        self.spanish['Morrowind (es)'][4]['filters'].append(probe('Function', ''))
        self.write()
        self.assertEqual(self.add('Function', ''), [])
        self.spanish['Morrowind (es)'][4]['filters'][-1]['function'] = 'PcLevel'
        self.write()
        self.assertEqual(self.add('Function', ''), ['empty'])

    def test_the_lines_own_script_ties_it(self) -> None:
        self.spanish['Morrowind (es)'][1]['script_text'] = 'set myglobal to 1'
        self.write()
        self.assertEqual(self.add('Global', 'MyGlobal'), [])
        self.assertEqual(self.add('Global', 'My'), ['empty'])  # a whole word only

    def test_a_quest_of_the_same_speaker_ties_a_journal(self) -> None:
        self.spanish['Morrowind (es)'][1]['speaker_id'] = 'Fargoth'
        other = info('7', '', [], 'Otra.') | {'speaker_id': 'fargoth',
                                             'script_text': 'SetJournalIndex "A2_Q" 10'}
        self.write()
        write(self.tree.place('core', 'plugins') / 'Tribunal (es)' / '01_Dialogue'
              / '0001_Other.json', json.dumps([topic('Other'), other]))
        self.assertEqual(self.add('Journal', 'A2_Q'), [])
        other['speaker_id'] = 'Hrisskar'
        write(self.tree.place('core', 'plugins') / 'Tribunal (es)' / '01_Dialogue'
              / '0001_Other.json', json.dumps([topic('Other'), other]))
        self.assertEqual(self.add('Journal', 'A2_Q'), ['empty'])

    def test_the_english_text_naming_the_npc_ties_it(self) -> None:
        self.english['Morrowind'].append({'type': 'Npc', 'flags': '', 'id': 'fargoth_id',
                                          'name': 'Fargoth'})
        self.english['Morrowind'][2]['text'] = 'Fargoth hides his ring.'
        self.write()
        self.assertEqual(self.add('NotId', 'Fargoth_ID'), [])
        self.english['Morrowind'][2]['text'] = 'Hello.'
        self.write()
        self.assertEqual(self.add('NotId', 'Fargoth_ID'), ['empty'])

    def test_a_filter_with_no_tie_is_refused(self) -> None:
        self.assertEqual(self.add('Journal', 'A9_Nothing'), ['empty'])
        _records, made = self.checked()
        self.assertEqual([p.detail for p in made.problems],
                         ['the new filter Journal/JournalType/A9_Nothing: no tie found to the '
                          'line (cap, script, topic, quest or name, DEC-0472)'])
        self.assertFalse(made.used)

    def test_the_build_checks_no_tie(self) -> None:
        # `just build` runs beside `just align`, so it reads no English dump
        # and leaves ties to the gate, which runs after align.
        self.add('Journal', 'A9_Nothing')
        _records, made = gen.generate('core')
        self.assertEqual(made.problems, [])


MASTER = 'Choice "Give it\' 1 "Keep it" 2'
FIXED = 'Choice "Give it" 1 "Keep it" 2'


class ScriptTest(Fixture):
    """A script_text row fixes only a mis-closed string, replayed on core."""

    def scripts(self, english: str, spanish: str) -> None:
        self.english['Morrowind'][2]['script_text'] = english
        self.spanish['Morrowind (es)'][1]['script_text'] = spanish
        self.write()

    def row(self, was: str, now: str) -> None:
        self.log(f'DialogueInfo\t0\t\tscript_text\t{json.dumps(was)}\t{json.dumps(now)}\tw\te')

    def test_the_quote_fix_is_replayed_on_the_spanish_script(self) -> None:
        self.scripts(f'; a comment\r\n{MASTER}', '; un comentario\r\nChoice "Dáselo.\' 1 "Quédatelo." 2')
        self.row(f'; a comment\r\n{MASTER}', f'; a comment\r\n{FIXED}')
        records, made = gen.generate('core')
        self.assertEqual(made.problems, [])
        self.assertEqual(records[2]['script_text'],
                         '; un comentario\r\nChoice "Dáselo." 1 "Quédatelo." 2')
        self.assertEqual(self.problems(), [])

    def test_any_other_change_is_refused(self) -> None:
        self.scripts(MASTER, 'Choice "Dáselo.\' 1 "Quédatelo." 2')
        for now in ('Choice "Give iT" 1 "Keep it" 2',   # a word
                    'Choice "Give it" 2 "Keep it" 2',   # code
                    'Choice "Give it\' 1 "Keep it\' 2',  # a " made '
                    'Choice "Give it" 1 "Keep it" 2 '):  # the length
            with self.subTest(now=now):
                self.row(MASTER, now)
                self.assertEqual(self.problems(), ['script'])
        # A ' inside a closed string is an apostrophe: the fix leaves a
        # string open.
        self.scripts('MessageBox "It\'s here"', 'MessageBox "Está aquí"')
        self.row('MessageBox "It\'s here"', 'MessageBox "It"s here"')
        self.assertEqual(self.problems(), ['script'])

    def test_a_core_script_without_the_same_error_is_refused(self) -> None:
        self.row(MASTER, FIXED)
        for spanish in ('Choice "Dáselo." 1 "Quédatelo." 2',  # already right
                        'Choice "Dáselo.\' 2 "Quédatelo." 2',  # other swallowed code
                        'Choice "Dáselo.\' 1 "Quédatelo" 2 3',  # other code after it
                        f'{MASTER}\r\n; dos líneas'):
            with self.subTest(spanish=spanish):
                self.scripts(MASTER, spanish)
                self.assertEqual(self.problems(), ['core'])

    def test_the_english_must_hold_the_was(self) -> None:
        self.scripts(FIXED, 'Choice "Dáselo.\' 1 "Quédatelo." 2')
        self.row(MASTER, FIXED)
        self.assertEqual(self.problems(), ['english'])


class PathTest(unittest.TestCase):
    def test_paths_read_write_and_diff(self) -> None:
        path = gen.parse_field('filters[0].value.data')
        self.assertEqual(path, ('filters', 0, 'value', 'data'))
        self.assertEqual(gen.field_text(path), 'filters[0].value.data')
        rec = {'filters': [race(2)]}
        self.assertEqual(gen.get_at(rec, path), 2)
        self.assertIs(gen.get_at(rec, ('filters', 3)), gen.MISSING)
        new = copy.deepcopy(rec)
        gen.set_at(new, path, 1)
        self.assertEqual(gen.differences(rec, new), [path])
        self.assertEqual(gen.differences(rec, {'filters': []}), [('filters', 0)])
        longer = copy.deepcopy(rec)
        gen.set_at(longer, ('filters', 1), race(5))
        self.assertEqual(len(longer['filters']), 2)
        self.assertEqual(gen.differences(rec, longer), [('filters', 1)])


if __name__ == '__main__':
    unittest.main()
