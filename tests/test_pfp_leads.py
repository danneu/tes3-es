"""Patch for Purists leads: the lead table, its diff and import, and its check."""
from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fixture_layers import Declared, build, write

from tools import layout
from tools.build import corrections as gen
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
                                     'It tests 2.\tIts comment says 1.\tpfp'])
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
               'DialogueInfo\t1\t\tfilters[0].value.data\t2\t1\tw\te\tpfp\n')
        write(tree.place('core', 'corrections'), log)
        problems, count = gate.run('core')
        self.assertEqual(count, 1)
        self.assertEqual([p.split()[0] for p in problems], ['read'])

    def test_it_is_a_gate_beside_align(self) -> None:
        self.assertEqual(runner.commands_for('core')['pfp-leads'],
                         ['python3', '-m', 'tools.checks.pfp_leads', '--layer', 'core'])
        self.assertIn('pfp-leads', runner.BESIDE_ALIGN)
        self.assertEqual(runner.metrics('pfp-leads', 'pfp-leads: 0 problems, 4 leads\n', ''),
                         ({'problems': 0}, True))
        self.assertFalse(runner.metrics('pfp-leads', 'pfp-leads: 2 problems, 4 leads\n', '')[1])


if __name__ == '__main__':
    unittest.main()
