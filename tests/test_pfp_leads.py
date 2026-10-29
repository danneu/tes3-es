"""Patch for Purists leads: the lead table, its diff and import, and its check."""
from __future__ import annotations

import copy
import dataclasses
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fixture_layers import Declared, build, write

from tools import layout
from tools.build import errata as gen
from tools.checks import pfp_leads as gate
from tools.checks import runner
from tools.pfp import leads as pfp

Record = dict[str, Any]


def race(value: int) -> Record:
    return {'index': 0, 'filter_type': 'Global', 'function': 'VariableCompare',
            'comparison': 'Equal', 'id': 'PCRace', 'value': {'type': 'Integer', 'data': value}}


def info(iid: str, value: int = 2, **extra: Any) -> Record:
    rec: Record = {'type': 'DialogueInfo', 'flags': '', 'id': iid, 'prev_id': '', 'next_id': '',
                   'data': {'dialogue_type': 'Voice', 'disposition': 30},
                   'speaker_race': 'Khajiit', 'text': 'Hello.', 'filters': [race(value)],
                   'script_text': ';PCRace=1', 'sound_path': 'a.mp3'}
    rec.update(extra)
    return rec


def topic(name: str = 'Hello') -> Record:
    return {'type': 'Dialogue', 'flags': '', 'id': name, 'dialogue_type': 'Voice'}


def changed(rec: Record, **fields: Any) -> Record:
    out = copy.deepcopy(rec)
    out.update(fields)
    return out


def row(iid: str, field: str = 'filters[0].value.data', lead: str = '', topic: str = '',
        was: str = '2', now: str = '1') -> gen.Row:
    return gen.Row(1, 'DialogueInfo', iid, topic, field, gen.parse_field(field), int(was),
                   int(now), 'w', 'e', lead)


def entry(iid: str, verdict: str = 'log', reason: str = '', core_id: str = '',
          name: str = 'Hello', fp: str = 'aaaaaaaaaaaa') -> pfp.Entry:
    return pfp.Entry('5.0.7', 'DialogueInfo', name, iid, core_id, fp, verdict, reason, 'n')


VANILLA = [topic(), info('1'), info('2'), info('3'), info('4'), info('5')]


def patched() -> list[Record]:
    """PfP: 1 fixes a filter, 2 changes only order/sound/text/script,
    3 changes its disposition, 4 is untouched, 5 is gone, 9 is new."""
    return [topic(),
            changed(VANILLA[1], filters=[race(1)]),
            changed(VANILLA[2], prev_id='1', sound_path='b.mp3', text='Hi.', script_text='x'),
            changed(VANILLA[3], data={'dialogue_type': 'Voice', 'disposition': 50}),
            VANILLA[4], info('9')]


class LeadTest(unittest.TestCase):
    def test_leads_skip_order_sound_text_and_new_records(self) -> None:
        leads, new = pfp.compute([VANILLA], patched())
        self.assertEqual([lead.id for lead in leads], ['1', '3'])
        self.assertEqual(new, 1)
        self.assertEqual(leads[0].diffs, (('filters[0].value.data', 2, 1),))

    def test_a_later_master_replaces_a_line(self) -> None:
        later = [topic(), info('1', 1)]
        leads, _new = pfp.compute([VANILLA, later], patched())
        self.assertEqual([lead.id for lead in leads], ['3'])

    def test_the_fingerprint_is_stable_and_follows_the_fix(self) -> None:
        a = pfp.compute([VANILLA], patched())[0][0]
        b = pfp.compute([VANILLA], patched())[0][0]
        self.assertEqual(a.fingerprint, b.fingerprint)
        self.assertRegex(a.fingerprint, r'^[0-9a-f]{12}$')
        # Order of the diffs does not matter; text and order fields do not count.
        self.assertEqual(pfp.fingerprint([('b', 1, 2), ('a', 0, 1)]),
                         pfp.fingerprint([('a', 0, 1), ('b', 1, 2)]))
        quieter = changed(patched()[1], text='Other.', next_id='x')
        self.assertEqual(pfp.compute([VANILLA], [topic(), quieter])[0][0].fingerprint,
                         a.fingerprint)
        other = changed(patched()[1], filters=[race(3)])
        self.assertNotEqual(pfp.compute([VANILLA], [topic(), other])[0][0].fingerprint,
                            a.fingerprint)


def npc(iid: str, **extra: Any) -> Record:
    rec: Record = {'type': 'Npc', 'flags': 'BLOCKED', 'id': iid, 'name': 'Name', 'script': '',
                   'mesh': '', 'inventory': [[1, 'a']], 'race': 'Orc', 'class': 'Pauper',
                   'faction': '', 'head': 'h', 'npc_flags': 'IS_BASE',
                   'ai_data': {'hello': 0, 'services': 'BARTERS_WEAPONS | 0xa00000'},
                   'data': {'level': 1, 'rank': 0}}
    rec.update(extra)
    return rec


def creature(iid: str, mesh: str, sound: str = '', **extra: Any) -> Record:
    rec: Record = {'type': 'Creature', 'flags': '', 'id': iid, 'name': 'C', 'script': '',
                   'mesh': mesh, 'sound': sound, 'blood_type': 0,
                   'data': {'creature_type': 'Normal', 'soul': 10, 'level': 1}}
    rec.update(extra)
    return rec


def spell(iid: str, flags: str = '', **extra: Any) -> Record:
    rec: Record = {'type': 'Spell', 'flags': '', 'id': iid, 'name': 'S',
                   'data': {'spell_type': 'Spell', 'cost': 5, 'flags': flags},
                   'effects': [{'magic_effect': 'AbsorbAttribute', 'skill': 'None',
                                'attribute': 'Agility', 'range': 'OnTarget', 'area': 0,
                                'duration': 30, 'min_magnitude': 5, 'max_magnitude': 20}]}
    rec.update(extra)
    return rec


OBJECTS = [npc('worker'), npc('lazy', npc_flags='AUTO_CALCULATE | IS_BASE'),
           creature('rat', 'rat.nif'), creature('rat_b', 'rat.nif'), creature('bear', 'bear.nif'),
           spell('absorb'), spell('auto', 'AUTO_CALCULATE'),
           {'type': 'SoundGen', 'flags': '', 'id': 'g1', 'sound_gen_type': 'Roar',
            'creature': 'rat', 'sound': 's'},
           {'type': 'SoundGen', 'flags': '', 'id': 'g2', 'sound_gen_type': 'Roar',
            'creature': 'bear', 'sound': 's'}]


def objects_patched() -> list[Record]:
    """PfP's changes to OBJECTS: some in DEC-0475's fields, some tuning,
    some the engine ignores."""
    out = copy.deepcopy(OBJECTS[:7])
    worker, lazy, _rat, rat_b, _bear, absorb, auto = out
    worker.update(flags='PERSISTENT', faction='Mages Guild', script='PfP_New',
                  inventory=[[1, 'a'], [1, 'b']])
    worker['ai_data'] = {'hello': 30, 'services': 'OFFERS_SPELLS | 0xa00000'}
    worker['data'] = {'level': 9, 'rank': 0}
    lazy['ai_data'] = {'hello': 0, 'services': 'OFFERS_SPELLS'}  # autocalc: inert
    rat_b['sound'] = 'rat'  # the engine already borrows rat's sounds
    absorb['effects'][0]['attribute'] = 'Luck'
    auto['data']['cost'] = 9  # autocalc: inert
    return out


class ObjectLeadTest(unittest.TestCase):
    def leads(self, patched: list[Record] | None = None) -> dict[str, pfp.Lead]:
        leads, _new = pfp.compute([OBJECTS], objects_patched() if patched is None else patched,
                                  ['Morrowind'])
        return {lead.id: lead for lead in leads}

    def test_only_dec_0475_fields_count_one_bit_at_a_time(self) -> None:
        leads = self.leads()
        self.assertEqual(sorted(leads), ['absorb', 'worker'])
        self.assertEqual(leads['worker'].diffs, (
            ('ai_data.services.BARTERS_WEAPONS', True, False),
            ('ai_data.services.OFFERS_SPELLS', False, True),
            ('faction', '', 'Mages Guild'),
            ('flags.PERSISTENT', False, True),
            ('script', '', 'PfP_New')))
        self.assertEqual(leads['worker'].key, ('Npc', '', 'worker'))
        self.assertEqual(leads['worker'].master, 'Morrowind')
        self.assertEqual(leads['absorb'].diffs, (('effects[0].attribute', 'Agility', 'Luck'),))

    def test_a_sound_the_engine_does_not_borrow_is_a_lead(self) -> None:
        patched = objects_patched()
        patched[3]['sound'] = 'bear'
        self.assertEqual(self.leads(patched)['rat_b'].diffs, (('sound', '', 'bear'),))

    def test_tuning_changes_leave_the_fingerprint(self) -> None:
        before = self.leads()['worker'].fingerprint
        patched = objects_patched()
        patched[0]['data']['level'] = 50
        patched[0]['mesh'] = 'other.nif'
        self.assertEqual(self.leads(patched)['worker'].fingerprint, before)
        patched[0]['class'] = 'Healer Service'
        self.assertNotEqual(self.leads(patched)['worker'].fingerprint, before)

    def test_an_id_no_master_holds_is_named(self) -> None:
        self.assertEqual(self.leads()['worker'].unknown,
                         ('faction Mages Guild (no Faction of the masters)',
                          'script PfP_New (no Script of the masters)'))

    def test_the_item_shows_the_core_name_and_the_other_changes(self) -> None:
        item = pfp.object_item(self.leads()['worker'], ('Trabajador', 'Morrowind (es)'))
        self.assertEqual((item['english_name'], item['core_name']), ('Name', 'Trabajador'))
        self.assertEqual([c['field'] for c in item['changed']],
                         ['ai_data.services.BARTERS_WEAPONS', 'ai_data.services.OFFERS_SPELLS',
                          'faction', 'flags.PERSISTENT', 'script'])
        # BLOCKED is editor-only and the bits are the lead's: not listed.
        self.assertEqual(item['other_pfp_changes'], [
            {'field': 'ai_data.hello', 'vanilla': 0, 'pfp': 30},
            {'field': 'data.level', 'vanilla': 1, 'pfp': 9},
            {'field': 'inventory (only in each)', 'vanilla': [], 'pfp': [[1, 'b']]}])

    def test_objects_import_compare_and_check_by_type_and_id(self) -> None:
        leads = list(self.leads().values())
        rows = [{'field': 'flags.PERSISTENT', 'was': False, 'now': True, 'wrong': 'w',
                 'evidence': 'e'}]
        done = pfp.import_items([{'type': 'Npc', 'id': 'worker', 'verdict': 'log', 'rows': rows},
                                 {'type': 'Spell', 'id': 'absorb', 'verdict': 'out',
                                  'reason': 'not-a-bug'}],
                                '5.0.7', leads, [], [], {})
        self.assertEqual(done.errors, [])
        self.assertEqual(done.rows, ['Npc\tworker\t\tflags.PERSISTENT\tfalse\ttrue\tw\te\tpfp\t'])
        self.assertEqual([(e.type, e.topic, e.id) for e in done.entries],
                         [('Npc', '', 'worker'), ('Spell', '', 'absorb')])
        self.assertEqual(pfp.compare(leads, done.entries).new, [])
        self.assertEqual([e.id for e in pfp.compare(leads[:1], done.entries).dropped],
                         [leads[1].id])
        logged = gen.Row(1, 'Npc', 'worker', '', 'flags.PERSISTENT',
                         gen.parse_field('flags.PERSISTENT'), False, True, 'w', 'e', 'pfp')
        self.assertEqual(gate.check(done.entries, [logged]), [])
        # An INFO of the same id is another record.
        info_row = row('worker', lead='pfp')
        self.assertEqual(len(gate.check(done.entries, [info_row])), 2)
        # An object item takes no core_id; an own lead is seeded by type and id.
        bad = pfp.import_items([{'type': 'Npc', 'id': 'worker', 'core_id': 'x',
                                 'verdict': 'out', 'reason': 'design'}],
                               '5.0.7', leads, [], [], {})
        self.assertEqual(len(bad.errors), 1)
        own = pfp.import_items([], '5.0.7', leads, [], [logged.__class__(
            2, 'Npc', 'worker', '', 'class', ('class',), 'Pauper', 'Guard', 'w', 'e', '')], {})
        self.assertEqual([(e.id, e.verdict) for e in own.entries], [('worker', 'own')])

    def test_object_chunks_are_their_own_files_with_cores_name(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        tree = build(Path(temporary.name), Declared('core', masters=['Morrowind'],
                                                    plugins=[('Morrowind (es)', 'Morrowind')]))
        override = layout.override(tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        core = [dict(OBJECTS[0], name='Trabajador')]
        write(tree.place('core', 'plugins') / 'Morrowind (es)' / '19_Npc.json', json.dumps(core))
        out = Path(temporary.name) / 'chunks'
        leads = list(self.leads().values())
        self.assertEqual(pfp.write_object_chunks(out, leads, 'core'), 1)
        items = json.loads((out / 'objects.000.json').read_text())
        self.assertEqual([(i['id'], i['core_name'], i['core_plugin']) for i in items],
                         [('worker', 'Trabajador', 'Morrowind (es)'), ('absorb', None, None)])

    def test_table_rows_of_objects(self) -> None:
        good = pfp.Entry('5.0.7', 'Npc', '', 'worker', '', 'aaaaaaaaaaaa', 'out', 'design', '')
        self.assertEqual(pfp.entry_problems(good), [])
        for bad in (good.__class__(*good.cells()[:2], 'Hello', *good.cells()[3:]),
                    good.__class__('5.0.7', 'Weapon', *good.cells()[2:])):
            self.assertTrue(pfp.entry_problems(bad))


class TableTest(unittest.TestCase):
    def test_round_trip_and_problems(self) -> None:
        head = '# comment\n# ' + '\t'.join(pfp.COLUMNS) + '\n'
        text = pfp.render_table([entry('1'), entry('2', 'out', 'tuning')], head)
        entries, problems = pfp.parse_table(text)
        self.assertEqual(problems, [])
        self.assertEqual([e.id for e in entries], ['1', '2'])
        self.assertTrue(text.startswith('# comment\n'))
        bad = {
            'columns': '5.0.7\tDialogueInfo\tHello\t1\n',
            'verdict': '\t'.join(entry('1', 'maybe').cells()) + '\n',
            'reason': '\t'.join(entry('1', 'out', 'taste').cells()) + '\n',
            'owner reason': '\t'.join(entry('1', 'owner').cells()) + '\n',
            'fingerprint': '\t'.join(entry('1', fp='xyz').cells()) + '\n',
            'duplicate': text + '\t'.join(entry('1', 'out', 'design', name='HELLO').cells()) + '\n',
        }
        for name, body in bad.items():
            with self.subTest(name):
                self.assertTrue(pfp.parse_table(body)[1])


class CompareTest(unittest.TestCase):
    def test_buckets(self) -> None:
        leads, _new = pfp.compute([VANILLA], patched())
        one, three = leads
        entries = [entry('3', fp=three.fingerprint), entry('1', 'own'), entry('5'),
                   entry('7', 'out', 'design')]
        result = pfp.compare(leads, entries)
        self.assertEqual([lead.id for lead, _e in result.unchanged], ['3'])
        self.assertEqual([lead.id for lead, _e in result.changed], ['1'])
        self.assertEqual([e.id for e in result.dropped], ['5', '7'])
        self.assertEqual(pfp.compare(leads, []).new, leads)
        rows = [row('1'), row('5'), row('8')]
        self.assertEqual([r.id for r in pfp.second_look(entries[1], rows)], ['1'])
        self.assertEqual(pfp.second_look(entries[3], rows), [])


def item(iid: str, verdict: str, **extra: Any) -> Record:
    out: Record = {'topic': 'Hello', 'id': iid, 'core_id': '', 'group': '', 'verdict': verdict,
                   'reason': '', 'owner_why': '', 'note': 'n', 'rows': []}
    out.update(extra)
    return out


ROWS = [{'field': 'filters[0].value.data', 'was': 2, 'now': 1, 'shape': 'leaf',
         'wrong': 'It tests 2.', 'evidence': 'Its comment says 1.'}]


class ImportTest(unittest.TestCase):
    def setUp(self) -> None:
        self.leads, _new = pfp.compute([VANILLA], patched())

    def run_import(self, items: list[Record], log: list[gen.Row],
                   entries: list[pfp.Entry] | None = None,
                   topics: dict[str, list[str]] | None = None) -> pfp.Imported:
        return pfp.import_items(items, '5.0.7', self.leads, entries or [], log, topics or {})

    def test_log_rows_are_appended_with_lead_pfp(self) -> None:
        done = self.run_import([item('1', 'log', rows=ROWS),
                                item('3', 'out', reason='tuning', rows=ROWS)], [])
        self.assertEqual(done.errors, [])
        self.assertEqual(done.rows, ['DialogueInfo\t1\t\tfilters[0].value.data\t2\t1\t'
                                     'It tests 2.\tIts comment says 1.\tpfp\t'])
        self.assertEqual([(e.id, e.verdict, e.reason) for e in done.entries],
                         [('1', 'log', ''), ('3', 'out', 'tuning')])
        self.assertEqual(done.entries[0].fingerprint, self.leads[0].fingerprint)

    def test_owner_takes_its_reason_and_logs_nothing(self) -> None:
        done = self.run_import([item('1', 'owner', owner_why='Pattern: 40 lines', rows=ROWS)],
                               [])
        self.assertEqual((done.errors, done.rows), ([], []))
        self.assertEqual(done.entries[0].reason, 'pattern')

    def test_a_core_id_names_the_log_row(self) -> None:
        done = self.run_import([item('1', 'log', core_id='77', rows=ROWS)], [])
        self.assertEqual(done.entries[0].core_id, '77')
        self.assertTrue(done.rows[0].startswith('DialogueInfo\t77\t'))

    def test_a_logged_field_is_refused_unless_it_is_the_same_pfp_row(self) -> None:
        done = self.run_import([item('1', 'log', rows=ROWS)], [row('1')])
        self.assertEqual(len(done.errors), 1)
        done = self.run_import([item('1', 'log', rows=ROWS)], [row('1', lead='pfp')])
        self.assertEqual((done.errors, done.rows, done.kept), ([], [], 1))

    def test_two_core_topics_need_a_topic_on_each_row(self) -> None:
        done = self.run_import([item('1', 'log', rows=ROWS)], [], topics={'1': ['A', 'B']})
        self.assertEqual(len(done.errors), 1)
        done = self.run_import([item('1', 'log', rows=[dict(ROWS[0], topic='A'),
                                                       dict(ROWS[0], topic='B')])],
                               [], topics={'1': ['A', 'B']})
        self.assertEqual(done.errors, [])
        self.assertEqual([r.split('\t')[2] for r in done.rows], ['A', 'B'])

    def test_a_record_that_is_no_lead_is_an_error(self) -> None:
        self.assertEqual(len(self.run_import([item('4', 'out', reason='design')], []).errors), 1)

    def test_own_is_seeded_from_the_log(self) -> None:
        done = self.run_import([], [row('3', field='data.disposition', was='30', now='50')])
        self.assertEqual([(e.id, e.verdict) for e in done.entries], [('3', 'own')])
        self.assertEqual(done.own, 1)
        # A judged lead is not reseeded; a pfp row does not make a lead own.
        done = self.run_import([], [row('3', lead='pfp'), row('1')],
                               entries=[entry('1', 'out', 'design')])
        self.assertEqual([(e.id, e.verdict) for e in done.entries], [('1', 'out')])


class GateTest(unittest.TestCase):
    def test_problem_kinds(self) -> None:
        cases: dict[str, tuple[list[pfp.Entry], list[gen.Row]]] = {
            'unled': ([], [row('1', lead='pfp')]),
            'unled by verdict': ([entry('1', 'out', 'design')], [row('1', lead='pfp')]),
            'unlogged': ([entry('1')], [row('1')]),
            'own': ([entry('1', 'own'), entry('1', name='Other')], [row('1', lead='pfp')]),
        }
        for name, (entries, rows) in cases.items():
            with self.subTest(name):
                problems = gate.check(entries, rows)
                self.assertEqual(len(problems), 1, problems)
                self.assertTrue(problems[0].startswith(name.split()[0]), problems)
        self.assertEqual(gate.check([entry('1', core_id='77'), entry('2', 'own')],
                                    [row('77', lead='pfp'), row('2')]), [])

    def test_run_reads_both_tables(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        tree = build(Path(temporary.name), Declared('core', masters=['Morrowind'],
                                                    plugins=[('Morrowind (es)', 'Morrowind')]))
        override = layout.override(tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        self.assertEqual(gate.run('core'), ([], 0))
        head = '# ' + '\t'.join(pfp.COLUMNS) + '\n'
        write(tree.place('core', 'pfp-leads'), head + '\t'.join(entry('1').cells()) + '\nbad\n')
        log = ('# ' + '\t'.join(gen.COLUMNS) + '\n'
               'DialogueInfo\t1\t\tfilters[0].value.data\t2\t1\tw\te\tpfp\t\n')
        write(tree.place('core', 'errata'), log)
        problems, count = gate.run('core')
        self.assertEqual(count, 1)
        self.assertEqual([p.split()[0] for p in problems], ['read'])

    def test_a_note_quoting_spanish_its_line_no_longer_says_is_a_problem(self) -> None:
        """Intent: a note's quote of core's Spanish must match the line's current text.
        Why it exists: pfp-leads reasons quoted "Largo de aquí, señora." as evidence,
        and nothing noticed when the line became "Largo de aquí.".
        Scenario: one row quotes the old text, one an excerpt, one the topic id."""
        def note(iid: str, text: str, name: str = 'Hello') -> pfp.Entry:
            return dataclasses.replace(entry(iid, 'out', 'text', name=name), note=text)
        lines = {('hello', '1'): 'Largo de aquí.',
                 ('hello', '2'): 'Creo que tienes alma de ladrón, porque me robaste el corazón.',
                 ('escritor anónimo', '3'): 'Sí.'}
        entries = [note('1', "Core's Spanish 'Largo de aquí, señora.' names a woman; "
                         "the English 'Hit the road, mister.' a man."),
                   note('2', "Core's Spanish ('Creo que tienes alma de ladrón...') is neutral."),
                   note('3', "The core topic is 'escritor anónimo'.", name='anonymous writer'),
                   note('1', "Core's Spanish 'Largo de aqui.' after the rewording.")]
        problems = gate.stale_quotes(entries, {'anonymous writer': 'escritor anónimo'}, lines)
        self.assertEqual(problems, [
            "quote line 0 DialogueInfo Hello|1: 'Largo de aquí, señora.' is not in its "
            "line's Spanish (\"Largo de aquí.\")",
            "quote line 0 DialogueInfo Hello|1: 'Largo de aqui.' is not in its "
            "line's Spanish (\"Largo de aquí.\")"])

    def test_it_is_a_gate_beside_align(self) -> None:
        self.assertEqual(runner.commands_for('core')['pfp-leads'],
                         ['python3', '-m', 'tools.checks.pfp_leads', '--layer', 'core'])
        self.assertIn('pfp-leads', runner.BESIDE_ALIGN)
        self.assertEqual(runner.metrics('pfp-leads', 'pfp-leads: 0 problems, 4 leads\n', ''),
                         ({'problems': 0}, True))
        self.assertFalse(runner.metrics('pfp-leads', 'pfp-leads: 2 problems, 4 leads\n', '')[1])


if __name__ == '__main__':
    unittest.main()
