"""The errata log: the generated plugin and its gate (DECISIONS 431)."""
from __future__ import annotations

import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from fixture_layers import Declared, build, write
from mod_fixture import write_source

from tools import layout
from tools.build import errata as gen
from tools.checks import errata as gate
from tools.checks import errata_base as base
from tools.checks import load_order
from tools.mods import generate, merge
from tools.mods.renames import Maps
from tools.tree import align

Record = dict[str, Any]
HEAD = '# type\tid\ttopic\tfield\twas\tnow\twrong\tevidence\tlead\tpfp\n'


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

    MODS: tuple[Declared, ...] = ()

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tree = build(self.root, Declared('core', masters=['Morrowind', 'Tribunal'],
                                              plugins=[('Morrowind (es)', 'Morrowind'),
                                                       ('Tribunal (es)', 'Tribunal')]),
                          *self.MODS)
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
        # Object records by (plugin, file).
        self.objects: dict[tuple[str, str], list[Record]] = {}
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
        for (name, file), records in self.objects.items():
            write(self.tree.place('core', 'plugins') / name / file, json.dumps(records, indent=2))
        for name, records in self.english.items():
            write(self.tree.english(name), json.dumps(records))
        write(Path(align.id_pairs_path(str(self.tree.aligned('core')))),
              '\t'.join(align.IDS_COLUMNS) + '\n'
              + ''.join('\t'.join(pair + ('core',)) + '\n' for pair in self.pairs))

    def log(self, *rows: str) -> None:
        write(self.tree.place('core', 'errata'), HEAD + ''.join(r + '\t\t\n' for r in rows))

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

    def test_a_layer_ships_its_errata_after_its_content(self) -> None:
        # plan/261111-1730/D2, D8: core's errata is named for Morrowind and
        # follows core's plugins; no layer's content lists it.
        self.log(ROW)
        self.assertEqual(self.tree.content('core'), ['Morrowind (es).esp', 'Tribunal (es).esp'])
        self.assertEqual(self.tree.errata_plugin('core'), 'Morrowind - correcciones extra (es)')
        self.assertEqual(self.tree.shipped('core'), ['Morrowind (es).esp', 'Tribunal (es).esp',
                                                     'Morrowind - correcciones extra (es).esp'])

    def test_a_malformed_log_is_a_read_problem(self) -> None:
        self.log('DialogueInfo\t1\t\tfilters[0].value.data\ttwo\t1\tw\te')
        self.assertEqual(self.problems(), ['read'])
        self.log('DialogueInfo\t1\t\tfilters[0]..data\t2\t1\tw\te')
        self.assertEqual(self.problems(), ['read'])
        self.log('DialogueInfo\t1\t\tfilters[0].value.data\t2\t1\tw')
        self.assertEqual(self.problems(), ['read'])

    def test_the_lead_column_is_empty_or_pfp(self) -> None:
        place = self.tree.place('core', 'errata')
        for lead in ('', 'pfp'):
            write(place, HEAD + ROW + f'\t{lead}\t\n')
            self.assertEqual([r.lead for r in gen.read(place)], [lead])
        write(place, HEAD + ROW + '\tPfP\t\n')
        with self.assertRaisesRegex(gen.ErrataError, 'lead'):
            gen.read(place)
        write(place, HEAD + ROW + '\n')  # eight columns
        with self.assertRaisesRegex(gen.ErrataError, '8 columns'):
            gen.read(place)

    def test_the_pfp_column_is_empty_or_a_judgment(self) -> None:
        # TOOL-0556: empty until `just errata-pfp --write` judges the row.
        place = self.tree.place('core', 'errata')
        for value in ('', 'same', 'differs', 'ours'):
            write(place, HEAD + ROW + f'\t\t{value}\n')
            self.assertEqual([r.pfp for r in gen.read(place)], [value])
        write(place, HEAD + ROW + '\t\tSame\n')
        with self.assertRaisesRegex(gen.ErrataError, 'pfp'):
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
            'type': 'Weapon\t1\t\tdata.speed\t2\t1\tw\te',
        }
        self.english['Morrowind'][2]['filters'][0]['value']['data'] = 4
        self.write()
        for kind, row in cases.items():
            with self.subTest(kind=kind):
                self.log(row)
                self.assertIn(kind, self.problems())
        self.log(ROW, ROW)
        self.assertIn('duplicate', self.problems())

    def test_two_spellings_of_one_record_are_a_duplicate(self) -> None:
        # D6: a blank topic and the topic name one record.
        self.log(ROW, 'DialogueInfo\t1\tHello\tfilters[00].value.data\t2\t1\tw\te')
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


def cell(name: str, interior: bool, region: str = '') -> Record:
    return {'type': 'Cell', 'flags': '', 'name': name,
            'data': {'flags': 'IS_INTERIOR' if interior else '', 'grid': [0, 0]},
            'region': region, 'references': []}


def not_cell(name: str) -> str:
    return json.dumps({'index': 0, 'filter_type': 'NotCell', 'function': 'NotCell',
                       'comparison': 'Equal', 'id': name,
                       'value': {'type': 'Integer', 'data': 0}})


class CellValueTest(Fixture):
    """research/2 F13: a cell value a row writes must start a name some
    cell goes by in game (tools/checks/errata.py#CellNames)."""

    def setUp(self) -> None:
        super().setUp()
        self.spanish['Morrowind (es)'][1]['speaker_cell'] = ''
        self.english['Morrowind'][2]['speaker_cell'] = ''
        self.english['Morrowind'] += [
            cell('Balmora, Guild of Mages', True), cell('Balmora', False, 'Bitter Coast Region'),
            {'type': 'Region', 'flags': '', 'id': 'Bitter Coast Region',
             'name': 'Bitter Coast Region'},
            {'type': 'GameSetting', 'flags': '', 'id': 'sDefaultCellname',
             'value': {'type': 'String', 'data': 'Wilderness'}}]
        self.write()

    def speaker(self, value: str) -> list[str]:
        self.log(f'DialogueInfo\t0\t\tspeaker_cell\t""\t{json.dumps(value)}\tw\te')
        return self.problems()

    def test_a_speaker_cell_must_start_a_name_a_cell_goes_by(self) -> None:
        for value in ('Balmora, Guild of Mages', 'balmora, guild', 'Balmora', 'Bitter Coast',
                      'Wilderness'):
            with self.subTest(value=value):
                self.assertEqual(self.speaker(value), [])
        for value in ('Balmora, Gremio de Magos', 'Balmora, Guild of Magse', 'Costa Amarga'):
            with self.subTest(value=value):
                self.assertEqual(self.speaker(value), ['cell'])

    def test_a_cell_filter_must_start_a_name_a_cell_goes_by(self) -> None:
        race_3 = json.dumps(race(3))
        self.log(f'DialogueInfo\t0\t\tfilters[0]\t{race_3}\t{not_cell("Balmora, Guild")}\tw\te')
        self.assertEqual(self.problems(), [])
        self.log(f'DialogueInfo\t0\t\tfilters[0]\t{race_3}\t{not_cell("Gremio")}\tw\te')
        self.assertEqual([p.detail for p in gate.run('core')[0]],
                         ["filters[0].id 'Gremio' starts no cell, region or sDefaultCellname "
                          'name of the masters or the chain'])

    def test_a_cell_of_the_chain_counts(self) -> None:
        self.assertEqual(self.speaker('Nueva Celda'), ['cell'])
        write(self.tree.place('core', 'plugins') / 'Tribunal (es)' / '02_Cell' / '0000_x.json',
              json.dumps([cell('Nueva Celda', True)]))
        self.assertEqual(self.problems(), [])


PFP = Declared('pfp', parent='core', mod='Patch for Purists.esm')
ED = Declared('ed', parent='core', mod='Expansion Delay.ESP', after=['pfp'])
ROW_2 = 'DialogueInfo\t2\t\tfilters[0].comparison\t"GreaterEqual"\t"Equal"\tw\te'
ROW_ID = 'DialogueInfo\t0\t\tfilters[0].id\t"PCRace"\t"Random100"\tw\te'


def whole_set() -> tuple[list[Record], gen.Errata]:
    """The log judged on the whole set (tools/build/errata.py#errata), the
    state the erratas must leave in game (plan/261111-1730/I1), header
    first; a log the plan refuses a row of raises, as the build does."""
    tree = layout.tree()
    rows = gen.read(tree.path('core', 'errata'))
    made = gen.plan(rows, tree.plugin_dirs('core'))
    if made.problems:
        raise gen.Refused(made.problems)
    keep = gen.read_keep(tree.place('core', 'errata-keep'))
    result = gen.errata(made, gen.mod_plugins('core'), tree.plugin_dirs('core'), 'core', keep)
    result.rows = rows
    body = result.records()
    return [gen.errata_header('core', len(body), [])] + body, result


def base_found(records: list[Record]) -> list[base.Found]:
    """The `errata-base` problems of a whole-set errata (`whole_set`)."""
    tree = layout.tree()
    made = gen.plan(gen.read(tree.path('core', 'errata')), tree.plugin_dirs('core'))
    keep = gen.read_keep(tree.place('core', 'errata-keep'))
    return base.check_errata(records, made, gen.mod_plugins('core'), 'core', keep).problems


class ErrataFixture(Fixture):
    """DEC-0534: the log judged on the whole set, core then two mod layers."""

    MODS = (PFP, ED)

    def setUp(self) -> None:
        super().setUp()
        self.mod('pfp')
        self.mod('ed')

    def mod(self, layer: str, *records: Record) -> None:
        """A mod layer's generated plugin, as its build writes it."""
        write(generate.built_json(self.tree, layer), json.dumps([header()[0], *records]))

    def shipped(self) -> tuple[list[Record], gen.Errata]:
        records, result = whole_set()
        return records[1:], result

    def ids(self) -> list[str]:
        return [str(r['id']) for r in self.shipped()[0]]


def line_2(**extra: Any) -> Record:
    """Core's line 2 as a mod redefines it."""
    return info('2', '1F', [race(0, 'GreaterEqual')]) | extra


class ErrataTest(ErrataFixture):
    def test_a_row_starts_from_the_mods_record_or_cores(self) -> None:
        # PO7: the mod's other fields and prev_id stay; a record no mod
        # defines comes from core.
        self.log(ROW, ROW_2)
        self.mod('pfp', topic(), line_2(prev_id='X', speaker_race='Nord'))
        records, result = self.shipped()
        self.assertEqual([r['id'] for r in records], ['Hello', '1', '1F', '2'])
        self.assertEqual(records[3], line_2(prev_id='X', speaker_race='Nord')
                         | {'filters': [race(0)]})
        self.assertEqual(records[1]['filters'], [race(1), sex(0)])
        self.assertEqual((result.applied, result.noop, result.problems), ({2, 3}, set(), []))

    def test_the_fix_a_mod_already_makes_is_a_no_op(self) -> None:
        self.log(ROW_2)
        self.mod('pfp', topic(), line_2(filters=[race(0)]))
        self.assertEqual(self.ids(), [])
        self.assertEqual(self.shipped()[1].noop, {2})

    def test_a_mods_other_change_yields(self) -> None:
        # PO8: another value, another filter in the row's slot even with
        # the was, or a deleted record: the mod's version stands.
        self.log(ROW_2)
        for record in (line_2(filters=[race(0, 'Less')]),
                       line_2(filters=[race(0, 'GreaterEqual') | {'id': 'Random100'}]),
                       line_2(flags='DELETED')):
            with self.subTest(record=record):
                self.mod('pfp', topic(), record)
                records, result = self.shipped()
                self.assertEqual((records, result.applied, result.noop, result.problems),
                                 ([], set(), set(), []))
                self.assertEqual([p.kind for p in result.listed], ['yielded'])
                self.assertIn('0 applied, 0 no-op, 1 yielded, 0 failing, 1 rows',
                              gen.report(result)[-1])

    def test_a_filter_id_the_mod_already_fixed_is_a_no_op(self) -> None:
        self.log(ROW_ID)
        self.mod('pfp', topic(), info('0', '', [race(3) | {'id': 'Random100'}]))
        self.assertEqual(self.shipped()[1].noop, {2})

    def test_an_added_filter_is_judged_on_what_the_base_tests(self) -> None:
        self.log(f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1)}\tw\te')
        added = json.loads(cap(1))
        # The same filter in another slot: a no-op.
        self.mod('pfp', topic(), info('0', '', [race(3), added | {'index': 2}]))
        self.assertEqual(self.shipped()[1].noop, {2})
        # The variable tested otherwise: the mod's bound stands.
        self.mod('pfp', topic(), info('0', '', [race(3), added | {'value': {'type': 'Integer',
                                                                           'data': 7}}]))
        self.assertEqual([p.kind for p in self.shipped()[1].listed], ['yielded'])
        # The slot taken by another filter: the lowest free one.
        self.mod('pfp', topic(), info('0', '', [race(3), sex(0)]))
        records, _result = self.shipped()
        self.assertEqual(records[1]['filters'], [race(3), sex(0), added | {'index': 2}])

    def test_an_added_filter_follows_the_rows_before_it(self) -> None:
        # A cap on the variable an earlier row's filter tests is judged
        # against core as that row leaves it, on core's record and on a
        # mod's that already holds both.
        self.log('DialogueInfo\t0\t\tfilters[0].comparison\t"Equal"\t"GreaterEqual"\tw\te',
                 f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1)}\tw\te')
        both = [race(3, 'GreaterEqual'), json.loads(cap(1))]
        records, result = self.shipped()
        self.assertEqual(records[1]['filters'], both)
        self.assertEqual((result.applied, result.yielded), ({2, 3}, set()))
        self.mod('pfp', topic(), info('0', '', both))
        records, result = self.shipped()
        self.assertEqual((records, result.noop, result.yielded), ([], {2, 3}, set()))

    def test_too_few_free_slots_fail_unless_the_keep_lets_it_yield(self) -> None:
        # D5: a lack of room is no sign a mod fixed the slip.
        self.log(f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1)}\tw\te')
        full = [race(3)] + [sex(0) | {'index': n} for n in range(1, gen.SLOTS)]
        self.mod('pfp', topic(), info('0', '', full))
        _records, result = self.shipped()
        self.assertEqual([p.kind for p in result.problems], ['slots'])
        keep = self.tree.place('core', 'errata-keep')
        write(keep, 'DialogueInfo\t0\t\tthe mod keeps it off\n')
        records, result = self.shipped()
        self.assertEqual((records, result.problems, result.yielded), ([], [], {2}))
        self.assertIn('kept: the mod keeps it off', result.listed[0].detail)
        # A keep row whose record has room went stale.
        self.mod('pfp', topic(), info('0', '', [race(3)]))
        self.assertEqual([p.kind for p in self.shipped()[1].problems], ['keep'])

    def test_each_dial_is_its_last_definition(self) -> None:
        # A later mod's DIAL wins over the plugin the line comes from.
        self.log(ROW_2)
        self.mod('pfp', topic(), line_2())
        self.mod('ed', topic() | {'dialogue_type': 'Topic'})
        records, _result = self.shipped()
        self.assertEqual(records[0], topic() | {'dialogue_type': 'Topic'})

    def test_a_row_on_a_mod_record_is_still_proved_on_core(self) -> None:
        self.log(ROW, ROW_2)
        self.mod('pfp', topic(), line_2(filters=[race(0, 'Less')]))
        self.assertEqual(self.problems(), [])
        self.log(ROW, 'DialogueInfo\t2\t\tfilters[0].comparison\t"Less"\t"Equal"\tw\te')
        self.assertEqual(self.problems(), ['core', 'english'])



def dead(npc: str, slot: int) -> Record:
    return {'index': slot, 'filter_type': 'Dead', 'function': 'DeadType',
            'comparison': 'GreaterEqual', 'id': npc, 'value': {'type': 'Integer', 'data': 1}}


def row(field: str, was: Any, now: Any, iid: str = '0') -> str:
    return f'DialogueInfo\t{iid}\t\t{field}\t{json.dumps(was)}\t{json.dumps(now)}\tw\te'


# Line 0 widened from PCRace == 3 to >= 1 (E1's shape).
WIDEN = (row('filters[0].comparison', 'Equal', 'GreaterEqual'), row('filters[0].value.data', 3, 1))


class RecordTest(ErrataFixture):
    """A record's fix lands whole or yields whole, with its twin (plan PO1
    of docs/plans/20261027-errata-record-judgment.md)."""

    def shipped(self) -> tuple[list[Record], gen.Errata]:
        """The whole set's records; `errata-base` passes them."""
        records, result = whole_set()
        self.assertEqual(base_found(records), [])
        return records[1:], result

    def test_a_mod_that_changed_part_of_a_filter_otherwise_yields_it_all(self) -> None:
        # E1: the mod bounds the variable its own way; the value row must
        # not land on the mod's comparison.
        self.log(*WIDEN)
        self.mod('pfp', topic(), info('0', '', [race(3, 'LessEqual'),
                                                race(1, 'GreaterEqual') | {'index': 1}]))
        records, result = self.shipped()
        self.assertEqual((records, result.yielded, result.applied), ([], {2, 3}, set()))
        self.assertIn('PCRace LessEqual 3', result.listed[0].detail)

    def test_a_filter_the_mod_already_added_is_a_no_op_beside_the_rest(self) -> None:
        # E2: the mod added one of the two Dead filters, before the widened
        # one; the widening and the other Dead filter still land.
        self.log(*WIDEN, row('filters[1]', None, dead('ranes', 1)),
                 row('filters[2]', None, dead('navil', 2)))
        self.mod('pfp', topic(), info('0', '', [dead('ranes', 2), race(3)]))
        records, result = self.shipped()
        self.assertEqual(records[1]['filters'], [dead('ranes', 2), race(1, 'GreaterEqual'),
                                                 dead('navil', 1)])
        self.assertEqual((result.applied, result.noop, result.yielded), ({2, 3, 5}, {4}, set()))

    def test_added_filters_the_mod_already_holds_are_no_ops(self) -> None:
        # E3: each added filter is judged with every row of its record.
        self.log(row('filters[1]', None, dead('ranes', 1)), row('filters[2]', None, dead('navil', 2)))
        self.mod('pfp', topic(), info('0', '', [race(3), dead('navil', 4), dead('ranes', 5)]))
        records, result = self.shipped()
        self.assertEqual((records, result.noop, result.yielded), ([], {2, 3}, set()))

    def test_a_reordered_base_takes_the_fix_on_the_filter_it_names(self) -> None:
        # E4: the row names filters[0], which the mod moved to the end.
        other = race(5) | {'index': 1, 'id': 'Random100'}
        self.log(row('filters[0].value.data', 3, 1))
        self.mod('pfp', topic(), info('0', '', [other, race(3)]))
        records, _result = self.shipped()
        self.assertEqual(records[1]['filters'], [other, race(1)])

    def test_a_mod_that_changed_where_a_filter_moves_yields(self) -> None:
        self.log(ROW_ID)
        self.mod('pfp', topic(), info('0', '', [race(3), race(5) | {'index': 1,
                                                                   'id': 'Random100'}]))
        records, result = self.shipped()
        self.assertEqual((records, result.yielded), ([], {2}))

    def test_a_mod_that_changed_one_variable_of_the_fix_yields_the_record(self) -> None:
        self.log(row('filters[0].value.data', 3, 1), row('filters[1]', None, dead('navil', 1)))
        self.mod('pfp', topic(), info('0', '', [race(3, 'Less')]))
        records, result = self.shipped()
        self.assertEqual((records, result.yielded, result.applied), ([], {2, 3}, set()))

    def test_a_mod_that_made_part_of_the_fix_takes_the_rest(self) -> None:
        # The owner's call: a base that holds core's filters with some of
        # the record's rows applied gets the others.
        self.log(*WIDEN, row('filters[1]', None, race(5, 'Less') | {'index': 1}))
        self.mod('pfp', topic(), info('0', '', [race(3, 'GreaterEqual')]))
        records, result = self.shipped()
        self.assertEqual(records[1]['filters'], [race(1, 'GreaterEqual'),
                                                 race(5, 'Less') | {'index': 1}])
        self.assertEqual((result.applied, result.noop), ({3, 4}, {2}))
        # The report lists the record, so the owner can see a mod's choice
        # the errata overrode.
        self.assertEqual([p.line() for p in result.finished],
                         ['errata: finished lines 2, 3, 4 DialogueInfo 0 -- 0 in pfp holds line 2, '
                          'the errata adds lines 3, 4'])

    def test_a_twin_a_mod_changed_yields_both_halves(self) -> None:
        self.log(ROW)
        self.mod('pfp', topic(), info('1F', '1', [race(7), sex(1)]))
        records, result = self.shipped()
        self.assertEqual((records, result.yielded), ([], {2}))
        # A twin the mod already fixed: only the male line is carried.
        self.mod('pfp', topic(), info('1F', '1', [race(1), sex(1)]))
        records, result = self.shipped()
        self.assertEqual([r['id'] for r in records], ['Hello', '1'])
        self.assertEqual(result.applied, {2})

    def test_a_twin_only_a_mod_splits_yields_with_its_male_line(self) -> None:
        self.log(row('filters[0].value.data', 3, 1))
        self.mod('pfp', topic(), info('0', '', [race(3), sex(0)]), info('0F', '0', [race(5), sex(1)]))
        records, result = self.shipped()
        self.assertEqual((records, result.yielded), ([], {2}))


class BaseCheckTest(ErrataFixture):
    """PO10, the `errata-base` check: each record differs from its
    base only in its applied rows' fields, and each DIAL is its last
    definition."""

    def built(self) -> list[Record]:
        self.last = whole_set()[0]
        return copy.deepcopy(self.last)

    def found(self, plugin: list[Record] | None = None) -> list[str]:
        return [p.kind for p in base_found(plugin if plugin is not None else self.last)]

    def test_what_the_build_writes_passes(self) -> None:
        self.log(ROW, ROW_2, f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1)}\tw\te')
        self.mod('pfp', topic(), line_2(prev_id='X'), info('0', '', [race(3), sex(0)]))
        self.built()
        self.assertEqual(self.found(), [])

    def test_an_added_filter_twice_or_in_a_used_slot_fails(self) -> None:
        self.log(f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1)}\tw\te')
        plugin = self.built()
        self.assertEqual(self.found(), [])
        plugin[2]['filters'].append(json.loads(cap(2)))
        self.assertEqual(self.found(plugin), ['diff'])
        plugin = self.built()
        plugin[2]['filters'][1]['index'] = 0
        self.assertEqual(self.found(plugin), ['diff'])

    def test_a_quest_state_that_is_not_the_now_fails(self) -> None:
        self.log('DialogueInfo\t0\t\tquest_state\tnull\t"Finished"\tw\te')
        plugin = self.built()
        self.assertEqual(self.found(), [])
        plugin[2]['quest_state'] = 'Restart'
        self.assertEqual(self.found(plugin), ['diff'])

    def test_a_line_only_a_mod_splits_is_fixed_in_both_halves(self) -> None:
        self.log('DialogueInfo\t0\t\tfilters[0].value.data\t3\t1\tw\te')
        self.mod('pfp', topic(), info('0', '', [race(3), sex(0)]),
                 info('0F', '0', [race(3), sex(1)]))
        plugin = self.built()
        self.assertEqual([(r['id'], r['filters']) for r in plugin[2:]],
                         [('0', [race(1), sex(0)]), ('0F', [race(1), sex(1)])])
        self.assertEqual(self.found(), [])

    def test_a_field_no_row_logs_fails(self) -> None:
        self.log(ROW_2)
        self.mod('pfp', topic(), line_2(prev_id='X'))
        plugin = self.built()
        plugin[2]['prev_id'] = '1F'  # core's, undoing the mod's
        self.assertEqual(self.found(plugin), ['diff'])
        plugin = self.built()
        plugin[2]['filters'][0]['comparison'] = 'Less'
        self.assertEqual(self.found(plugin), ['diff'])

    def test_a_record_no_row_applies_on_or_none_is_on_fails(self) -> None:
        self.log(ROW_2)
        self.mod('pfp', topic(), line_2(filters=[race(0)]))
        plugin = self.built()
        self.assertEqual(len(plugin), 1)  # the mod holds the fix
        fixed = [topic(), line_2(filters=[race(0)])]
        self.assertEqual(self.found(plugin + fixed), ['idle'])
        self.assertEqual(self.found(plugin + [topic(), info('0', '', [race(3)])]), ['stray'])

    def test_a_record_a_mod_changed_otherwise_must_not_be_carried(self) -> None:
        # E1 as the per-row build shipped it: the mod's bound with our value.
        self.log(*WIDEN)
        mods = info('0', '', [race(3, 'LessEqual'), race(1, 'GreaterEqual') | {'index': 1}])
        self.mod('pfp', topic(), mods)
        plugin = self.built()
        self.assertEqual(self.found(), [])
        shipped = copy.deepcopy(mods)
        shipped['filters'][0]['value']['data'] = 1
        self.assertEqual(self.found(plugin + [topic(), shipped]), ['diff'])

    def test_an_added_filter_outside_the_slots_fails(self) -> None:
        self.log(f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1)}\tw\te')
        plugin = self.built()
        plugin[2]['filters'][1]['index'] = 9
        self.assertEqual(self.found(plugin), ['diff'])

    def test_a_dropped_record_or_twin_fails(self) -> None:
        self.log(ROW_2)
        plugin = self.built()
        self.assertEqual(self.found(plugin[:1]), ['missing'])
        self.log(ROW)
        plugin = self.built()
        self.assertEqual([r['id'] for r in plugin[2:]], ['1', '1F'])
        self.assertEqual(self.found(plugin[:3]), ['missing'])

    def test_a_dial_that_is_not_the_last_definition_fails(self) -> None:
        # A later mod's DIAL over a topic whose line an earlier plugin
        # defines: the errata must carry the later DIAL, not the line's.
        self.log(ROW_2)
        self.mod('pfp', topic(), line_2())
        self.mod('ed', topic() | {'dialogue_type': 'Topic', 'text': 'x', '_note': 'n'})
        plugin = self.built()
        self.assertEqual(self.found(), [])
        plugin[1] = topic()
        self.assertEqual(self.found(plugin), ['dial'])


class LayerFixture(Fixture):
    """plan/261111-1730: an errata per layer, each judged on its own chain."""

    def setUp(self) -> None:
        super().setUp()
        for item in self.MODS:
            self.english_mod(item.id)
            self.overlay(item.id)

    def english_mod(self, layer: str, *records: Record,
                    masters: tuple[str, ...] = ('Morrowind',)) -> None:
        """A mod layer's pinned English mod, which the overlay loads on."""
        write_source(self.tree, layer, [header(*masters)[0], *records])

    def overlay(self, layer: str, *records: Record) -> None:
        """A mod layer's overlay as it ships: core's chain, then its English mod."""
        tree = layout.tree()
        head = header('Morrowind', 'Tribunal')[0]
        head['masters'] += [['Morrowind (es).esp', 0], ['Tribunal (es).esp', 0],
                            [tree.layer(layer).mod, 11]]
        write(generate.shipped_json(tree, layer), json.dumps([head, *records]))

    def erratas(self) -> dict[str, tuple[list[Record], gen.Errata]]:
        out, stale = gen.erratas('core')
        self.assertEqual(stale, [])
        return out

    def loaded(self, *plugins: list[Record]) -> dict[gen.Key, Record]:
        """The last definition of each record once `plugins` load in order."""
        state: dict[gen.Key, Record] = {}
        for records in plugins:
            state.update(gen.keyed(records))
        return state

    def core(self) -> list[Record]:
        return [r for name in ('Morrowind (es)', 'Tribunal (es)') for r in self.spanish[name]]

    def written(self) -> dict[str, list[Record]]:
        """Each errata's JSON as the build writes it."""
        out = {name: records for name, (records, _r) in self.erratas().items()}
        for name, records in out.items():
            write(gen.plugin_json(name), json.dumps(records))
        return out


class LayerErrataTest(LayerFixture):
    MODS = (PFP, ED)

    def test_cores_errata_carries_every_row_on_cores_chain(self) -> None:
        # plan/261111-1730/D2: the mod's own fix of line 2 does not touch core's errata.
        self.log(ROW, ROW_2)
        self.overlay('pfp', topic(), line_2(filters=[race(0, 'Less')]))
        records, result = self.erratas()['core']
        self.assertEqual([r['id'] for r in records[1:]], ['Hello', '1', '1F', '2'])
        self.assertEqual(records[4]['filters'], [race(0)])
        self.assertEqual((result.applied, result.yielded), ({2, 3}, set()))
        self.assertEqual(records[0]['masters'],
                         [['Morrowind.esm', 7], ['Tribunal.esm', 7], ['Morrowind (es).esp', 0],
                          ['Tribunal (es).esp', 0]])

    def test_a_mod_errata_masters_its_chain_and_cores_errata(self) -> None:
        # plan/261111-1730/D3: no other mod layer's plugin, whatever the layer loads after.
        self.log(ROW_2)
        self.overlay('pfp', topic(), line_2(speaker_race='Nord'))
        self.overlay('ed', topic(), line_2(speaker_race='Dunmer'))
        out = self.erratas()
        self.assertEqual(out['ed'][0][0]['masters'],
                         [['Morrowind.esm', 7], ['Tribunal.esm', 7], ['Morrowind (es).esp', 0],
                          ['Tribunal (es).esp', 0],
                          ['Morrowind - correcciones extra (es).esp', 0],
                          ['Expansion Delay.ESP', 11], ['Expansion Delay (es).esp', 0]])
        self.assertEqual([r['speaker_race'] for r in out['ed'][0][2:]], ['Dunmer'])
        self.assertEqual([r['speaker_race'] for r in out['pfp'][0][2:]], ['Nord'])

    def test_a_layer_that_defines_no_logged_record_has_no_errata(self) -> None:
        # plan/261111-1730/D1; a record no row is on is not carried either.
        self.log(ROW_2)
        self.overlay('pfp', topic(), info('0', '', [race(3)]))
        self.assertEqual(sorted(self.erratas()), ['core'])

    def test_a_mod_errata_recarries_each_record_of_cores_the_overlay_defines(self) -> None:
        # plan/261111-1730/D4: fixed, held already (no-op) or yielded, the overlay's record
        # is carried, so a core errata loaded after the overlay undoes
        # nothing of the mod's.
        self.log(ROW_2)
        cases = {'applied': (line_2(prev_id='X', speaker_race='Nord'),
                             line_2(prev_id='X', speaker_race='Nord', filters=[race(0)])),
                 'no-op': (line_2(filters=[race(0)]), line_2(filters=[race(0)])),
                 'yielded': (line_2(filters=[race(0, 'Less')]), line_2(filters=[race(0, 'Less')])),
                 'deleted': (line_2(flags='DELETED'), line_2(flags='DELETED'))}
        for fate, (mine, carried) in cases.items():
            with self.subTest(fate=fate):
                self.overlay('pfp', topic(), mine)
                out = self.erratas()
                records, result = out['pfp']
                self.assertEqual(records[1:], [topic(), carried])
                state = {'applied': result.applied, 'no-op': result.noop}.get(fate, result.yielded)
                self.assertEqual(state, {2})
                core = out['core'][0][1:]
                for order in ((core, [topic(), mine]), ([topic(), mine], core)):
                    end = self.loaded(self.core(), *order, records[1:])
                    self.assertEqual(end[gen.key_of(gen.DIALOGUE, 'Hello', '2')], carried)

    def test_a_topic_the_overlay_deletes_keeps_none_of_its_english_lines(self) -> None:
        # plan/261113-0850/D4: the engine erases a DELETED topic with its lines, so
        # the English mod's line 2 is not the layer's and no errata carries it.
        self.log(ROW_2)
        self.english_mod('pfp', topic(), line_2(filters=[race(0, 'Less')]))
        self.overlay('pfp', topic() | {'flags': 'DELETED'})
        self.assertEqual([r['type'] for r in gen.on_english('pfp')], ['Header', 'Dialogue'])
        self.assertEqual(sorted(self.erratas()), ['core'])
        # Left to the English mod, the line is the layer's: it yields there.
        self.overlay('pfp')
        self.assertEqual(self.erratas()['pfp'][1].yielded, {2})

    def test_linked_lines_follow_the_overlays_order(self) -> None:
        # The overlay moved line 0 after line 2: the errata writes 2 first,
        # so a line moved by a misplaced core errata goes back behind its
        # prev_id. Core's errata keeps core's order.
        self.log(ROW_ID, ROW_2)
        # The last definition of line 0 sets both its value and its position.
        self.overlay('pfp', topic(), info('0', '', [race(3)]),
                     line_2(prev_id='1F'), info('0', '2', [race(3)]))
        out = self.erratas()
        self.assertEqual([r['id'] for r in out['core'][0][2:]], ['0', '2'])
        self.assertEqual([(r['id'], r['prev_id']) for r in out['pfp'][0][2:]],
                         [('2', '1F'), ('0', '2')])

    def test_a_split_lines_halves_across_core_and_a_mod_land_or_yield_together(self) -> None:
        # plan/261111-1730/PO6: the overlay defines only the twin core split; the group is
        # judged whole, the male half from core's record.
        self.log(ROW)
        for twin, fixed in ((info('1F', '1', [race(2), sex(1)], 'argoniana'), True),
                            (info('1F', '1', [race(7), sex(1)], 'argoniana'), False)):
            with self.subTest(fixed=fixed):
                self.overlay('pfp', topic(), twin)
                out = self.erratas()
                records = out['pfp'][0][1:]
                self.assertEqual([r['id'] for r in records], ['Hello', '1', '1F'])
                end = self.loaded(self.core(), out['core'][0][1:], [topic(), twin], records)
                values = [end[gen.key_of(gen.DIALOGUE, 'Hello', i)]['filters'][0]['value']['data']
                          for i in ('1', '1F')]
                self.assertEqual(values, [1, 1] if fixed else [2, 7])

    def test_a_twin_only_a_mod_splits_lands_or_yields_with_its_male_line(self) -> None:
        # plan/261111-1730/PO6: core keeps line 0 whole; the mod splits it.
        self.log(row('filters[0].value.data', 3, 1))
        for data, fixed in ((3, True), (5, False)):
            with self.subTest(fixed=fixed):
                halves = [info('0', '', [race(3), sex(0)]), info('0F', '0', [race(data), sex(1)])]
                self.overlay('pfp', topic(), *halves)
                out = self.erratas()
                records = out['pfp'][0][1:]
                self.assertEqual([r['id'] for r in records], ['Hello', '0', '0F'])
                end = self.loaded(self.core(), out['core'][0][1:], [topic(), *halves], records)
                values = [end[gen.key_of(gen.DIALOGUE, 'Hello', i)]['filters'][0]['value']['data']
                          for i in ('0', '0F')]
                self.assertEqual(values, [1, 1] if fixed else [3, 5])

    def test_a_keep_row_no_errata_uses_is_stale(self) -> None:
        # The keep serves whichever errata lacks the slots.
        self.log(f'DialogueInfo\t0\t\tfilters[1]\tnull\t{cap(1)}\tw\te')
        keep = self.tree.place('core', 'errata-keep')
        write(keep, 'DialogueInfo\t0\t\tthe mod keeps it off\n')
        full = [race(3)] + [sex(0) | {'index': n} for n in range(1, gen.SLOTS)]
        self.overlay('pfp', topic(), info('0', '', full))
        out, stale = gen.erratas('core')
        self.assertEqual((stale, out['pfp'][1].yielded), ([], {2}))
        self.overlay('pfp', topic(), info('0', '', [race(3)]))
        self.assertEqual([p.kind for p in gen.erratas('core')[1]], ['keep'])

    def test_the_build_fails_without_a_mods_overlay(self) -> None:
        # Before it converts anything: no tes3conv runs here, and no errata
        # of an earlier build stays to ship.
        self.log(ROW)
        generate.shipped_json(self.tree, 'ed').unlink()
        stale = [self.tree.out('core') / 'Morrowind - correcciones extra (es).esp',
                 self.tree.out('pfp') / 'Patch for Purists - correcciones extra (es).esp']
        for path in stale:
            write(path, 'old')
        err = io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gen.build('core'), 1)
        self.assertIn('just build ed', err.getvalue())
        self.assertEqual([path.exists() for path in stale], [False, False])
        self.assertEqual(self.tree.errata_files('pfp'), [])

    def base_kinds(self, pfp: list[Record] | None = None) -> list[str]:
        if pfp is not None:
            write(gen.plugin_json('pfp'), json.dumps(pfp))
        return [p.kind for p in base.run('core').problems]

    def test_the_base_check_proves_each_errata_on_its_chain(self) -> None:
        # plan/261111-1730/D7, PO4: PfP fixed line 2 its own way, so its
        # errata carries the mod's line unchanged; core's carries our fix.
        self.log(ROW, ROW_2)
        self.overlay('pfp', topic(), line_2(filters=[race(0, 'Less')]))
        out = self.written()
        self.assertEqual(self.base_kinds(), [])
        ours = copy.deepcopy(out['pfp'])
        ours[2]['filters'] = [race(0)]
        self.assertEqual(self.base_kinds(ours), ['diff'])
        self.assertEqual(self.base_kinds(out['pfp'][:2]), ['missing'])
        gen.plugin_json('pfp').unlink()
        self.assertEqual(self.base_kinds(), ['missing'])
        heads = copy.deepcopy(out['pfp'])
        heads[0]['masters'] = [m for m in heads[0]['masters']
                               if m[0] != 'Morrowind - correcciones extra (es).esp']
        self.assertEqual(self.base_kinds(heads), ['header'])

    def test_a_core_errata_after_the_overlay_changes_nothing_the_mods_errata_settles(
            self) -> None:
        # plan/261111-1730/PO5, I4: the overlay links lines 0 and 1 other
        # than core does, writes the twin first under its male line's
        # prev_id, as tools/mods/overlay.py may, and deletes line 2.
        self.log(ROW_ID, ROW, ROW_2)
        mine = [topic(), info('1F', '', [race(2), sex(1)], 'argoniana'),
                info('1', '', [race(2), sex(0)], 'argoniano') | {'next_id': '1F'},
                info('0', '1F', [race(3)]), line_2(flags='DELETED')]
        self.overlay('pfp', *mine)
        out = self.erratas()
        self.assertEqual([p.kind for p in out['pfp'][1].listed], ['yielded'])
        tree = layout.tree()
        english = [merge.File('Morrowind.esm', [], self.english['Morrowind'][1:]),
                   merge.File('Tribunal.esm', ['Morrowind.esm'], []),
                   merge.File('Patch for Purists.esm', ['Morrowind.esm'], [])]
        core = [merge.File(f'{name}.esp', [f'{m}.esm' for m in ('Morrowind', 'Tribunal')
                                           if m == 'Morrowind' or 'Tribunal' in name],
                           self.spanish[name]) for name in ('Morrowind (es)', 'Tribunal (es)')]
        overlay = load_order.plugin_file(str(tree.layer('pfp').overlay),
                                         json.loads(generate.shipped_json(tree, 'pfp')
                                                    .read_text(encoding='utf-8')))
        errata, mods = (load_order.plugin_file(f'{tree.errata_plugin(name)}.esp', out[name][0])
                        for name in ('core', 'pfp'))
        right = english + core + [errata, overlay, mods]
        moved = english + core + [overlay, errata, mods]
        where = load_order.scope([errata], right, right)

        def replayed(*orders: list[merge.File]) -> list[str]:
            return load_order.replay([load_order.Placed(str(n), o) for n, o in enumerate(orders)],
                                     where)
        self.assertEqual(replayed(right, moved), [])
        # Without the mod's errata, core's undoes the mod's order and delete.
        self.assertNotEqual(replayed(right[:-1], moved[:-1]), [])


class AddedLayerTest(LayerFixture):
    """plan/261111-1730/PO7 and I7: a tree that gains the Expansion Delay layer."""

    MODS = (PFP,)

    def test_adding_a_mod_layer_changes_no_other_layers_errata(self) -> None:
        self.log(ROW, ROW_2)
        self.overlay('pfp', topic(), line_2(speaker_race='Nord'))
        before = {name: json.dumps(records) for name, (records, _r) in self.erratas().items()}
        self.assertEqual(sorted(before), ['core', 'pfp'])
        added = build(self.root, ED)
        with layout.override(added):
            # Expansion Delay redefines the same line its own way.
            write_source(added, 'ed', header('Morrowind'))
            self.overlay('ed', topic(), line_2(filters=[race(0, 'Less')]))
            after = {name: json.dumps(records) for name, (records, _r) in self.erratas().items()}
        self.assertEqual(sorted(after), ['core', 'ed', 'pfp'])
        self.assertEqual({k: v for k, v in after.items() if k != 'ed'}, before)


class OutsideSetErrataTest(LayerFixture):
    """plan/261126-1044/FU9: the head of a set outside the bundle's builds
    its set's erratas, and core's and the bundle's, which its run replays,
    leaving core's run's files alone while they hold the same text."""

    MODS = (PFP, Declared('td', parent='core', mod='TD.esm', bundle=False, after=['pfp']))

    def built(self) -> dict[str, str]:
        """Build the erratas of `td`'s run after core's, each plugin
        holding the number of the build that wrote it."""
        runs = iter(range(1, 10))
        writes: list[int] = []

        def tes3conv(args: list[str], check: bool) -> None:
            writes.append(next(runs))
            write(Path(args[2]), str(writes[-1]))

        tree = layout.tree()
        with patch.object(gen.subprocess, 'run', tes3conv), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gen.build('core'), 0)
            self.assertEqual(gen.build('td'), 0)
        return {name: path.read_text() for name in ('core', 'pfp', 'td')
                if (path := tree.out(name) / f'{tree.errata_plugin(name)}.esp').is_file()}

    def test_a_head_builds_its_sets_erratas_and_keeps_core_runs_files(self) -> None:
        self.log(ROW_2)
        self.overlay('pfp', topic(), line_2(speaker_race='Nord'))
        self.overlay('td', topic(), line_2(speaker_race='Dunmer'))
        out, stale = gen.erratas('td')
        self.assertEqual((sorted(out), stale), (['core', 'pfp', 'td'], []))
        self.assertEqual(json.dumps(out['pfp'][0]), json.dumps(self.erratas()['pfp'][0]))
        self.assertNotIn('td', self.erratas())
        # Core's run wrote core's (1) and PfP's (2); td's run only its own.
        self.assertEqual(self.built(), {'core': '1', 'pfp': '2', 'td': '3'})
        # A bundle errata that now carries nothing goes, as core's run would.
        self.overlay('pfp', topic())
        gen.plugin_json('core').unlink()
        with patch.object(gen.subprocess, 'run', lambda args, check: write(Path(args[2]), 'x')), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gen.build('td'), 0)
        tree = layout.tree()
        self.assertFalse((tree.out('pfp') / f'{tree.errata_plugin("pfp")}.esp').is_file())
        self.assertTrue(gen.plugin_json('core').is_file())


TD = Declared('td', parent='core', mod='TD.esm')
TR = Declared('tr', parent='td', mod='TR.esm')


class ChainErrataTest(LayerFixture):
    """plan/261126-1044/D10: `tr`, a mod layer on the mod layer `td`, takes
    its errata on its English chain, core then TD's records then its own."""

    MODS = (TD, TR)

    def setUp(self) -> None:
        super().setUp()
        self.english_mod('tr', masters=('Morrowind', 'TD'))
        self.overlay('tr')

    def overlay(self, layer: str, *records: Record) -> None:
        """A layer's overlay as it ships, `tr`'s mastering TD's English mod
        and plugin too; its build's records alike, which `tr`'s maps read."""
        tree = layout.tree()
        on_td = layer == 'tr'
        head = header('Morrowind', 'Tribunal', *(['TD'] if on_td else []))[0]
        head['masters'] = [[m, 11 if m == 'TD.esm' else 7] for m, _size in head['masters']]
        head['masters'] += [['Morrowind (es).esp', 0], ['Tribunal (es).esp', 0],
                            *([[tree.layer('td').overlay, 0]] if on_td else []),
                            [tree.layer(layer).mod, 11]]
        for path in (generate.shipped_json(tree, layer), generate.built_json(tree, layer)):
            write(path, json.dumps([head, *records]))

    def twins(self, td_race: int) -> None:
        """Core splits line 1; TD redefines only its twin, with `td_race`
        and TD's own text, and TR only the male line."""
        self.log(ROW)
        self.overlay('td', topic(), info('1F', '1', [race(td_race), sex(1)], 'de td'))
        self.overlay('tr', topic(), info('1', '0F', [race(2), sex(0)], 'argoniano')
                     | {'speaker_race': 'Nord'})

    def test_a_half_only_an_ancestor_defines_starts_from_its_record(self) -> None:
        for td_race, fixed in ((2, True), (7, False)):
            with self.subTest(fixed=fixed):
                self.twins(td_race)
                records, result = self.erratas()['tr']
                lines = {r['id']: r for r in records[1:] if r['type'] == gen.DIALOGUE}
                self.assertEqual(sorted(lines), ['1', '1F'])
                self.assertEqual((lines['1']['speaker_race'], lines['1F']['text']),
                                 ('Nord', 'de td'))
                self.assertEqual([lines[i]['filters'][0]['value']['data'] for i in ('1', '1F')],
                                 [1, 1] if fixed else [2, 7])
                self.assertEqual(result.yielded, set() if fixed else {2})

    def test_a_chain_errata_masters_each_ancestor_and_passes_the_checks(self) -> None:
        self.twins(7)
        out = self.written()
        self.assertEqual(out['tr'][0]['masters'][4:],
                         [['Morrowind - correcciones extra (es).esp', 0], ['TD.esm', 11],
                          ['TD (es).esp', 0], ['TR.esm', 11], ['TR (es).esp', 0]])
        self.assertEqual(base.run('core').problems, [])
        # Core's errata, TD's and TR's in their places leave the chain's judgment.
        self.assertEqual(load_order.errata_replays(self.tree, 'tr', Maps(self.tree, 'tr')), [])

    def test_a_twin_an_ancestor_splits_off_is_fixed_where_the_layer_redefines_it(
            self) -> None:
        # Core keeps line 0 whole; TD splits it, and TR redefines only the
        # twin, which is judged against core's line 0, a record core carries.
        self.log(row('filters[0].value.data', 3, 1))
        self.overlay('td', topic(), info('0', '', [race(3), sex(0)]),
                     info('0F', '0', [race(3), sex(1)]))
        self.overlay('tr', topic(), info('0F', '0', [race(3), sex(1)], 'de tr'))
        out = self.written()
        twin = next(r for r in out['tr'] if r.get('id') == '0F')
        self.assertEqual((twin['text'], twin['filters'][0]['value']['data']), ('de tr', 1))
        self.assertEqual(base.run('core').problems, [])
        self.assertEqual(load_order.errata_replays(self.tree, 'tr', Maps(self.tree, 'tr')), [])

    def test_an_ancestors_errata_moves_with_cores_after_the_layers_overlay(self) -> None:
        # plan/261111-1730/I4 on a chain: TD's errata masters core's, so it
        # moves with it behind TR's overlay; TR's errata, last, must still
        # settle the twin TR fixed its own way. Without the twin it does not.
        self.log(row('filters[0].value.data', 3, 1))
        self.overlay('td', topic(), info('0', '', [race(3), sex(0)]),
                     info('0F', '0', [race(3), sex(1)]))
        self.overlay('tr', topic(), info('0F', '0', [race(1), sex(1)], 'de tr'))
        out = self.written()
        maps = Maps(self.tree, 'tr')
        self.assertEqual(load_order.errata_replays(self.tree, 'tr', maps), [])
        write(gen.plugin_json('tr'), json.dumps([r for r in out['tr'] if r.get('id') != '0F']))
        found = load_order.errata_replays(self.tree, 'tr', maps)
        self.assertEqual(len(found), 1, found)
        self.assertIn('after TR (es).esp: DialogueInfo:hello:0f is live from TD - correcciones',
                      found[0])

    def test_a_record_only_an_ancestor_defines_is_in_its_errata_alone(self) -> None:
        self.log(ROW_2)
        self.overlay('td', topic(), line_2(speaker_race='Nord'))
        self.assertEqual(sorted(self.written()), ['core', 'td'])
        self.assertEqual(base.run('core').problems, [])


class PfpColumnTest(LayerFixture):
    """TOOL-0556: the `pfp` column, judged on core and PfP's overlay alone."""

    MODS = (PFP, ED)

    def test_the_pfp_column_is_each_row_judged_on_pfp_alone(self) -> None:
        # PfP holds the fix (same), changed the record its own way
        # (differs) or leaves it at the master's (ours); another mod's
        # version of a line does not change the column.
        self.log(ROW, ROW_2, ROW_ID)
        self.overlay('pfp', topic(), info('0', '', [race(3, 'Less')]), line_2(filters=[race(0)]))
        self.overlay('ed', topic(), info('1', '0F', [race(5), sex(0)], 'argoniano'))
        result = self.erratas()['core'][1]
        self.assertEqual(result.pfp, {2: 'ours', 3: 'same', 4: 'differs'})
        report = gen.report(result)
        self.assertIn('errata: pfp line 2 DialogueInfo 1: the column says nothing, PfP alone '
                      'judges ours', report)
        self.assertIn('errata: pfp: 3 stale; 1 same, 1 differs, 1 ours', report)
        self.assertIn('3 applied, 0 no-op, 0 yielded, 0 failing, 3 rows', report[-1])

    def test_the_writer_rewrites_only_the_pfp_cells(self) -> None:
        self.log(ROW, ROW_2)
        self.overlay('pfp', topic(), line_2(filters=[race(0)]))
        place = self.tree.place('core', 'errata')
        write(place, '# a comment\n' + place.read_text(encoding='utf-8')
              .replace(ROW_2 + '\t\t', ROW_2 + '\tpfp\tdiffers'))
        before = place.read_text(encoding='utf-8')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(gen.main(['pfp']), 1)
        self.assertIn('the column says differs, PfP alone judges same', out.getvalue())
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gen.main(['pfp', '--write']), 0)
        self.assertEqual(place.read_text(encoding='utf-8'),
                         before.replace(ROW + '\t\t', ROW + '\t\tours')
                         .replace(ROW_2 + '\tpfp\tdiffers', ROW_2 + '\tpfp\tsame'))
        with contextlib.redirect_stdout(out):
            self.assertEqual(gen.main(['pfp']), 0)
        self.assertIn('errata: pfp: 0 stale; 1 same, 0 differs, 1 ours', out.getvalue())


class ErrataObjectTest(ErrataFixture):
    def test_a_mods_object_is_the_base_whatever_the_case(self) -> None:
        self.objects = {('Morrowind (es)', '19_Npc.json'): [npc('fargoth', 'Fargoth')]}
        self.write()
        self.log(NPC_CLASS)
        self.mod('pfp', npc('Fargoth', 'Fargoth', faction='Mages Guild'))
        records, _result = self.shipped()
        self.assertEqual(records, [npc('Fargoth', 'Fargoth', faction='Mages Guild',
                                       **{'class': 'Healer Service'})])


    def test_a_flags_bit_no_row_logs_fails(self) -> None:
        self.objects = {('Morrowind (es)', '19_Npc.json'): [npc('fargoth', 'Fargoth')]}
        self.write()
        self.log('Npc\tfargoth\t\tflags.PERSISTENT\tfalse\ttrue\tw\te')
        records, _result = whole_set()
        self.assertEqual(records[1]['flags'], 'PERSISTENT | BLOCKED')
        self.assertEqual(base_found(records), [])
        records[1]['flags'] = 'PERSISTENT'  # BLOCKED cleared beside the logged bit
        self.assertEqual([p.kind for p in base_found(records)], ['diff'])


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

    def test_the_base_check_wants_the_replayed_script(self) -> None:
        self.scripts(MASTER, 'Choice "Dáselo.\' 1 "Quédatelo." 2')
        self.row(MASTER, FIXED)
        records = gen.erratas('core')[0]['core'][0]
        write(gen.plugin_json('core'), json.dumps(records))
        self.assertEqual(base.run('core').problems, [])
        records[2]['script_text'] = FIXED  # the English, not core's fixed
        write(gen.plugin_json('core'), json.dumps(records))
        self.assertEqual([p.kind for p in base.run('core').problems], ['diff'])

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


SPANISH = 'Choice "Dáselo.\' 1 "Quédatelo." 2'
REPAIRED = 'Choice "Dáselo." 1 "Quédatelo." 2'


class ModScriptTest(ErrataFixture):
    """A script row on a mod's record, beside a filter row that applies
    (plan PO1 of docs/plans/20261027-errata-record-judgment.md)."""

    def setUp(self) -> None:
        super().setUp()
        self.spanish['Morrowind (es)'][1]['script_text'] = f'{SPANISH}\nGoodbye'
        self.write()
        self.log(row('script_text', f'{MASTER}\nGoodbye', f'{FIXED}\nGoodbye'),
                 row('filters[0].value.data', 3, 1))

    def with_script(self, script: str) -> tuple[list[Record], gen.Errata]:
        self.mod('pfp', topic(), info('0', '', [race(3)]) | {'script_text': script})
        records, result = whole_set()
        self.assertEqual(base_found(records), [])
        return records[2:], result

    def test_the_fix_replays_on_the_mods_script_and_keeps_its_other_lines(self) -> None:
        records, result = self.with_script(f'{SPANISH}\nJournal "X" 10')
        self.assertEqual(records[0]['script_text'], f'{REPAIRED}\nJournal "X" 10')
        self.assertEqual(records[0]['filters'], [race(1)])
        self.assertEqual(result.applied, {2, 3})

    def test_a_script_the_mod_already_fixed_is_a_no_op(self) -> None:
        records, result = self.with_script(f'{REPAIRED}\nJournal "X" 10')
        self.assertEqual(records[0]['script_text'], f'{REPAIRED}\nJournal "X" 10')
        self.assertEqual((result.noop, result.applied), ({2}, {3}))

    def test_a_script_the_mod_changed_otherwise_yields_the_record(self) -> None:
        records, result = self.with_script('Choice "Otra cosa" 3\nGoodbye')
        self.assertEqual((records, result.yielded), ([], {2, 3}))


def npc(iid: str, name: str, **extra: Any) -> Record:
    rec: Record = {'type': 'Npc', 'flags': 'BLOCKED', 'id': iid, 'name': name, 'script': '',
                   'mesh': '', 'inventory': [], 'spells': [],
                   'ai_data': {'hello': 30, 'fight': 30, 'flee': 30, 'alarm': 0,
                               'services': 'BARTERS_WEAPONS | 0xa00000'},
                   'race': 'Wood Elf', 'class': 'Pauper', 'faction': '',
                   'head': 'b_n_wood elf_m_head_01', 'hair': 'b_n_wood elf_m_hair_01',
                   'npc_flags': 'IS_BASE',
                   'data': {'level': 2, 'disposition': 50, 'reputation': 0, 'rank': 0,
                            'gold': 0, 'stats': {'health': 10}}}
    rec.update(extra)
    return rec


def creature(iid: str, name: str, mesh: str, sound: str = '', **extra: Any) -> Record:
    rec: Record = {'type': 'Creature', 'flags': '', 'id': iid, 'name': name, 'script': '',
                   'mesh': mesh, 'sound': sound, 'blood_type': 0,
                   'data': {'creature_type': 'Normal', 'level': 1, 'soul': 10}}
    rec.update(extra)
    return rec


def effect(kind: str = 'AbsorbAttribute', attribute: str = 'Agility',
           skill: str = 'None') -> Record:
    return {'magic_effect': kind, 'skill': skill, 'attribute': attribute, 'range': 'OnTarget',
            'area': 0, 'duration': 30, 'min_magnitude': 5, 'max_magnitude': 20}


def spell(iid: str, name: str, flags: str = '', cost: int = 5, **extra: Any) -> Record:
    rec: Record = {'type': 'Spell', 'flags': '', 'id': iid, 'name': name,
                   'data': {'spell_type': 'Spell', 'cost': cost, 'flags': flags},
                   'effects': [effect()]}
    rec.update(extra)
    return rec


def gen_record(creature_id: str) -> Record:
    return {'type': 'SoundGen', 'flags': '', 'id': f'{creature_id}0001',
            'sound_gen_type': 'Roar', 'creature': creature_id, 'sound': 's'}


def head(iid: str, race: str = 'Wood Elf', flags: str = '', part: str = 'Head') -> Record:
    return {'type': 'Bodypart', 'flags': '', 'id': iid, 'race': race, 'mesh': 'm',
            'data': {'part': part, 'vampire': False, 'flags': flags, 'bodypart_type': 'Skin'}}


class ObjectFixture(Fixture):
    """Npc, Creature and Spell records in core and the masters (DEC-0475)."""

    def setUp(self) -> None:
        super().setUp()
        spanish = {
            '19_Npc.json': [npc('fargoth', 'Fargoth el elfo'),
                            npc('lazy', 'Perezoso', npc_flags='AUTO_CALCULATE | IS_BASE')],
            '16_Creature.json': [creature('rat', 'Rata', 'r\\rat.nif'),
                                 creature('rat_b', 'Rata B', 'r\\rat.nif'),
                                 creature('bear', 'Oso', 'r\\bear.nif')],
            '11_Spell.json': [spell('absorb luck', 'Absorber suerte'),
                              spell('auto', 'Auto', 'AUTO_CALCULATE')],
        }
        self.objects = {('Morrowind (es)', name): recs for name, recs in spanish.items()}
        english = [copy.deepcopy(r) for recs in spanish.values() for r in recs]
        for rec in english:
            rec['name'] = 'English ' + rec['name']
        english += [{'type': 'Class', 'flags': '', 'id': c, 'name': c}
                    for c in ('Pauper', 'Healer Service')]
        english += [{'type': 'Faction', 'flags': '', 'id': 'Mages Guild', 'name': 'MG',
                     'rank_names': ['A', 'B', 'C', '', '', '', '', '', '', '']},
                    {'type': 'Script', 'flags': '', 'id': 'fargothScript', 'text': ''},
                    head('b_n_wood elf_m_head_01'), head('b_n_wood elf_m_head_02'),
                    head('b_n_wood elf_f_head_01', flags='FEMALE'),
                    head('b_n_nord_m_head_01', race='Nord'),
                    head('b_n_wood elf_m_hair_01', part='Hair'),
                    head('b_n_wood elf_f_hair_01', flags='FEMALE', part='Hair'),
                    gen_record('rat'), gen_record('bear'),
                    spell('fortify', 'F', effects=[effect('FortifySkill', 'None', 'Alchemy'),
                                                   effect(attribute='Luck')])]
        self.english['Morrowind'] += english
        self.write()

    def kinds(self, *rows: str) -> list[str]:
        self.log(*rows)
        return self.problems()


NPC_CLASS = 'Npc\tfargoth\t\tclass\t"Pauper"\t"Healer Service"\tw\te'


class ObjectTest(ObjectFixture):
    def test_the_plugin_carries_cores_whole_record_with_the_field_changed(self) -> None:
        self.log(NPC_CLASS, ROW)
        records, made = gen.generate('core')
        self.assertEqual([r['type'] for r in records],
                         ['Header', 'Npc', 'Dialogue', 'DialogueInfo', 'DialogueInfo'])
        expected = copy.deepcopy(self.objects[('Morrowind (es)', '19_Npc.json')][0])
        expected['class'] = 'Healer Service'
        self.assertEqual(records[1], expected)  # the Spanish name kept
        self.assertEqual(made.used, {2, 3})
        self.assertEqual(self.problems(), [])

    def test_a_bit_row_changes_only_its_bit(self) -> None:
        self.log('Npc\tfargoth\t\tflags.PERSISTENT\tfalse\ttrue\tw\te',
                 'Npc\tfargoth\t\tai_data.services.BARTERS_WEAPONS\ttrue\tfalse\tw\te',
                 'Npc\tfargoth\t\tai_data.services.OFFERS_SPELLS\tfalse\ttrue\tw\te')
        records, made = gen.generate('core')
        self.assertEqual(records[1]['flags'], 'PERSISTENT | BLOCKED')
        self.assertEqual(records[1]['ai_data']['services'], 'OFFERS_SPELLS | 0xa00000')
        self.assertEqual(self.problems(), [])
        # A plugin that loses the unknown bit is a diff.
        records[1]['ai_data']['services'] = 'OFFERS_SPELLS'
        self.assertEqual([p.kind for p in gate.check_plugin(records, made)], ['diff'])

    def test_only_the_listed_fields_and_shapes(self) -> None:
        cases = {
            'a tuning field': 'Npc\tfargoth\t\tdata.level\t2\t3\tw\te',
            'the whole flags': 'Npc\tfargoth\t\tflags\t"BLOCKED"\t"PERSISTENT | BLOCKED"\tw\te',
            'the whole services': 'Npc\tfargoth\t\tai_data.services\t"BARTERS_WEAPONS | 0xa00000"'
                                  '\t"0xa00000"\tw\te',
            'a bit no row may change': 'Npc\tfargoth\t\tflags.BLOCKED\ttrue\tfalse\tw\te',
            'a bit row with strings': 'Npc\tfargoth\t\tflags.PERSISTENT\t"no"\t"yes"\tw\te',
            'a topic': 'Npc\tfargoth\tHello\tclass\t"Pauper"\t"Healer Service"\tw\te',
            'a null was': 'Npc\tfargoth\t\tclass\tnull\t"Healer Service"\tw\te',
            'another type': 'Npc\tfargoth\t\tdata.rank\t0\t"1"\tw\te',
            'a creature service': 'Creature\trat\t\tai_data.services.OFFERS_SPELLS\tfalse\ttrue\tw\te',
            'a whole effect': f'Spell\tabsorb luck\t\teffects[0]\t{json.dumps(effect())}\t'
                              f'{json.dumps(effect(attribute="Luck"))}\tw\te',
        }
        for name, row in cases.items():
            with self.subTest(name):
                self.assertEqual(self.kinds(row), ['field'])

    def test_was_is_cores_and_the_masters_value(self) -> None:
        self.assertEqual(self.kinds('Npc\tfargoth\t\tclass\t"Guard"\t"Pauper"\tw\te'),
                         ['core', 'english'])
        self.assertEqual(self.kinds('Npc\tnobody\t\tclass\t"Pauper"\t"Guard"\tw\te'),
                         ['missing', 'english'])
        next(r for r in self.english['Morrowind'] if r.get('id') == 'fargoth')['class'] = 'Guard'
        self.write()
        self.assertEqual(self.kinds(NPC_CLASS), ['english'])

    def test_an_id_the_masters_lack_is_refused(self) -> None:
        cases = {
            'class': 'Npc\tfargoth\t\tclass\t"Pauper"\t"Nobody"\tw\te',
            'script': 'Npc\tfargoth\t\tscript\t""\t"PfP_Script"\tw\te',
            'faction': 'Npc\tfargoth\t\tfaction\t""\t"PfP Guild"\tw\te',
            'head of no head': 'Npc\tfargoth\t\thead\t"b_n_wood elf_m_head_01"\t"x"\tw\te',
            'head of a woman': 'Npc\tfargoth\t\thead\t"b_n_wood elf_m_head_01"\t'
                               '"b_n_wood elf_f_head_01"\tw\te',
            'head of a nord': 'Npc\tfargoth\t\thead\t"b_n_wood elf_m_head_01"\t'
                              '"b_n_nord_m_head_01"\tw\te',
            'sound creature': 'Creature\trat_b\t\tsound\t""\t"PfP_rat"\tw\te',
            'creature type': 'Creature\trat\t\tdata.creature_type\t"Normal"\t"Robot"\tw\te',
            'attribute on a skill effect': 'Spell\tabsorb luck\t\teffects[0].magic_effect\t'
                                           '"AbsorbAttribute"\t"FortifySkill"\tw\te',
        }
        for name, row in cases.items():
            with self.subTest(name):
                # A sound creature the masters lack falls back as the
                # blank one does, so it is inert too.
                self.assertEqual(set(self.kinds(row)) - {'inert'}, {'ref'})
        good = ['Npc\tfargoth\t\tscript\t""\t"fargothscript"\tw\te',
                'Npc\tfargoth\t\thead\t"b_n_wood elf_m_head_01"\t"b_n_wood elf_m_head_02"\tw\te',
                'Spell\tabsorb luck\t\teffects[0].attribute\t"Agility"\t"Luck"\tw\te']
        for row in good:
            with self.subTest(row):
                self.assertEqual(self.kinds(row), [])

    def test_a_rank_must_be_one_of_the_factions(self) -> None:
        faction = 'Npc\tfargoth\t\tfaction\t""\t"Mages Guild"\tw\te'
        self.assertEqual(self.kinds(faction, 'Npc\tfargoth\t\tdata.rank\t0\t2\tw\te'), [])
        self.assertEqual(self.kinds(faction, 'Npc\tfargoth\t\tdata.rank\t0\t3\tw\te'), ['ref'])

    def test_a_change_the_engine_ignores_is_refused(self) -> None:
        cases = {
            'services of an autocalc NPC':
                'Npc\tlazy\t\tai_data.services.OFFERS_SPELLS\tfalse\ttrue\tw\te',
            'cost of an autocalc spell': 'Spell\tauto\t\tdata.cost\t5\t9\tw\te',
            # rat_b has no sound generators; the engine borrows rat's, the
            # first creature with its mesh.
            'a sound it already plays': 'Creature\trat_b\t\tsound\t""\t"rat"\tw\te',
        }
        for name, row in cases.items():
            with self.subTest(name):
                self.assertEqual(self.kinds(row), ['inert'])
        self.assertEqual(self.kinds('Creature\trat_b\t\tsound\t""\t"bear"\tw\te'), [])
        self.assertEqual(self.kinds('Spell\tabsorb luck\t\tdata.cost\t5\t9\tw\te'), [])

    def test_a_field_no_row_logs_is_a_diff(self) -> None:
        self.log(NPC_CLASS)
        records, made = gen.generate('core')
        records[1]['name'] = 'Fargoth'
        self.assertEqual([p.detail for p in gate.check_plugin(records, made)],
                         ['name changed, no row logs it'])


FEMALE = 'Npc\tfargoth\t\tnpc_flags.FEMALE\tfalse\ttrue\tw\te'
FEMALE_HEAD = 'Npc\tfargoth\t\thead\t"b_n_wood elf_m_head_01"\t"b_n_wood elf_f_head_01"\tw\te'
FEMALE_HAIR = 'Npc\tfargoth\t\thair\t"b_n_wood elf_m_hair_01"\t"b_n_wood elf_f_hair_01"\tw\te'


class SexTest(ObjectFixture):
    """An NPC's sex, head and hair are judged together, once the rows of
    the record all apply."""

    def test_the_sex_bit_with_a_female_head_and_hair_passes(self) -> None:
        self.log(FEMALE, FEMALE_HEAD, FEMALE_HAIR)
        records, _made = gen.generate('core')
        self.assertEqual((records[1]['npc_flags'], records[1]['head'], records[1]['hair']),
                         ('FEMALE | IS_BASE', 'b_n_wood elf_f_head_01', 'b_n_wood elf_f_hair_01'))
        self.assertEqual(self.problems(), [])

    def test_a_sex_head_or_hair_that_disagrees_is_refused(self) -> None:
        cases = {
            'the sex bit alone': (FEMALE,),
            'the sex bit and a female head, a male hair': (FEMALE, FEMALE_HEAD),
            'a female hair without the sex bit': (FEMALE_HAIR,),
            'a head part as hair': (FEMALE, FEMALE_HEAD,
                                    'Npc\tfargoth\t\thair\t"b_n_wood elf_m_hair_01"\t'
                                    '"b_n_wood elf_f_head_01"\tw\te'),
        }
        for name, rows in cases.items():
            with self.subTest(name):
                # Judged on the record, not on each row: one problem per
                # part that disagrees.
                self.assertEqual(set(self.kinds(*rows)), {'ref'})

    def test_the_sex_bit_holds_booleans(self) -> None:
        self.assertEqual(self.kinds('Npc\tfargoth\t\tnpc_flags.FEMALE\t"no"\t"yes"\tw\te'),
                         ['field'])
        self.assertEqual(self.kinds('Npc\tfargoth\t\tnpc_flags.ESSENTIAL\tfalse\ttrue\tw\te'),
                         ['field'])


def added(**extra: Any) -> str:
    """A whole effect, as a log cell."""
    return json.dumps(effect(attribute='Luck') | extra)


APPEND = f'Spell\tabsorb luck\t\teffects[1]\tnull\t{added()}\tw\te'


class AppendTest(ObjectFixture):
    """A row whose was is null appends one whole effect to a spell."""

    def test_the_effect_is_added_after_cores_last(self) -> None:
        self.log(APPEND)
        records, _made = gen.generate('core')
        self.assertEqual(records[1]['effects'], [effect(), effect(attribute='Luck')])
        self.assertEqual(self.problems(), [])

    def test_only_the_next_index_and_a_whole_effect(self) -> None:
        cases = {
            'a later index': (f'Spell\tabsorb luck\t\teffects[2]\tnull\t{added()}\tw\te',
                              ['core', 'english']),
            'an extra key': (f'Spell\tabsorb luck\t\teffects[1]\tnull\t{added(cost=1)}\tw\te',
                             ['field']),
            'a missing key': ('Spell\tabsorb luck\t\teffects[1]\tnull\t'
                              + json.dumps({k: v for k, v in effect().items() if k != 'area'})
                              + '\tw\te', ['field']),
            'a count below 0': (f'Spell\tabsorb luck\t\teffects[1]\tnull\t{added(area=-1)}'
                                '\tw\te', ['field']),
            'a was': (f'Spell\tabsorb luck\t\teffects[1]\t{added()}\t{added()}\tw\te',
                      ['field']),
            'an effect no master uses': (f'Spell\tabsorb luck\t\teffects[1]\tnull\t'
                                         f'{added(magic_effect="Levitate")}\tw\te', ['ref']),
            'an attribute on a skill effect': (f'Spell\tabsorb luck\t\teffects[1]\tnull\t'
                                               f'{added(magic_effect="FortifySkill")}\tw\te',
                                               ['ref']),
            'a creature': (f'Creature\trat\t\teffects[0]\tnull\t{added()}\tw\te', ['field']),
        }
        for name, (row, kinds) in cases.items():
            with self.subTest(name):
                self.assertEqual(sorted(set(self.kinds(row))), kinds)


class ErrataAppendTest(ErrataFixture):
    """An append and a sex fix judged on a mod's record (DEC-0534)."""

    def setUp(self) -> None:
        super().setUp()
        self.objects = {('Morrowind (es)', '11_Spell.json'): [spell('absorb luck', 'Absorber')],
                        ('Morrowind (es)', '19_Npc.json'): [npc('fargoth', 'Fargoth')]}
        self.write()

    def test_a_base_in_cores_state_takes_the_effect_and_passes_the_base_check(self) -> None:
        self.log(APPEND)
        self.mod('pfp', spell('absorb luck', 'Absorber PfP'))
        records, result = whole_set()
        self.assertEqual(records[1]['effects'], [effect(), effect(attribute='Luck')])
        self.assertEqual(records[1]['name'], 'Absorber PfP')
        self.assertEqual(result.applied, {2})
        self.assertEqual(base_found(records), [])

    def test_a_base_that_holds_the_effect_is_a_no_op(self) -> None:
        self.log(APPEND)
        self.mod('pfp', spell('absorb luck', 'Absorber', effects=[effect(), effect(attribute='Luck')]))
        records, result = self.shipped()
        self.assertEqual((records, result.noop), ([], {2}))

    def test_a_base_with_other_effects_yields(self) -> None:
        self.log(APPEND)
        for effects in ([], [effect(), effect(attribute='Speed')]):
            with self.subTest(len(effects)):
                self.mod('pfp', spell('absorb luck', 'Absorber', effects=effects))
                records, result = self.shipped()
                self.assertEqual((records, result.yielded), ([], {2}))
                self.assertEqual(base_found([header()[0]]), [])

    def test_a_mod_that_made_the_npc_female_its_own_way_yields_it_whole(self) -> None:
        self.log(FEMALE, FEMALE_HEAD, FEMALE_HAIR)
        self.mod('pfp', npc('fargoth', 'Fargoth', npc_flags='FEMALE | IS_BASE',
                            head='b_n_wood elf_f_head_02', hair='b_n_wood elf_f_hair_01'))
        records, result = self.shipped()
        self.assertEqual((records, result.yielded), ([], {2, 3, 4}))


class FoldTest(unittest.TestCase):
    def test_a_topic_in_the_other_case_of_an_accent_is_another_key(self) -> None:
        # The engine folds A to Z only (tools/tree/fold.py#engine_fold).
        self.assertEqual(gen.key_of(gen.DIALOGUE, 'ÓRDENES', 'Ab'),
                         gen.key_of(gen.DIALOGUE, 'Órdenes', 'aB'))
        self.assertNotEqual(gen.key_of(gen.DIALOGUE, 'Órdenes', '1'),
                            gen.key_of(gen.DIALOGUE, 'órdenes', '1'))
        self.assertEqual(gen.keep_key(gen.DIALOGUE, '1', 'ÓRDENES'),
                         gen.keep_key(gen.DIALOGUE, '1', 'Órdenes'))
        self.assertNotEqual(gen.keep_key(gen.DIALOGUE, '1', 'Órdenes'),
                            gen.keep_key(gen.DIALOGUE, '1', 'órdenes'))


class BitTest(unittest.TestCase):
    def test_with_bit_keeps_every_other_part_in_tes3convs_order(self) -> None:
        from tools.build import objects
        self.assertEqual(objects.with_bit('IS_BASE | AUTO_CALCULATE', 'FEMALE', True,
                                          objects.NPC_FLAGS), 'FEMALE | IS_BASE | AUTO_CALCULATE')
        self.assertEqual(objects.with_bit('BLOCKED', 'PERSISTENT', True, objects.RECORD_FLAGS),
                         'PERSISTENT | BLOCKED')
        self.assertEqual(objects.with_bit('PERSISTENT | BLOCKED', 'PERSISTENT', False,
                                          objects.RECORD_FLAGS), 'BLOCKED')
        self.assertEqual(objects.with_bit('0xa00000 | OFFERS_TRAINING', 'BARTERS_WEAPONS', True,
                                          objects.SERVICES),
                         'BARTERS_WEAPONS | OFFERS_TRAINING | 0xa00000')
        self.assertEqual(objects.with_bit('', 'PERSISTENT', False, objects.RECORD_FLAGS), '')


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
