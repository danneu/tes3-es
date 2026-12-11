"""The player-sex verdict table (tools/checks/player_sex_review.py) and the
scan's use of it, its only source (STATUS A380, A389)."""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from typing import Any
from unittest import mock

from fixture_layers import Declared, build, write
from tools import layout
from tools.checks import player_sex_review as review
from tools.checks import player_sex_scan as scan

Record = dict[str, Any]
PLUGIN = 'P (es)'
PC_SEX_FILTER: Record = {'index': 0, 'filter_type': 'Function', 'function': 'PcSex',
                         'comparison': 'Equal', 'id': '',
                         'value': {'type': 'Integer', 'data': 0}}
FEMALE_FILTER: Record = {**PC_SEX_FILTER, 'value': {'type': 'Integer', 'data': 1}}


def same_sex(value: int) -> Record:
    return {'index': 0, 'filter_type': 'Function', 'function': 'SameSex',
            'comparison': 'Equal', 'id': '', 'value': {'type': 'Integer', 'data': value}}


def info(iid: str, text: str, filters: list[Record] | None = None,
         speaker_sex: str = 'Any') -> Record:
    return {'type': 'DialogueInfo', 'flags': '', 'id': iid, 'prev_id': '', 'next_id': '',
            'data': {'dialogue_type': 'Greeting', 'disposition': 0, 'speaker_rank': -1,
                     'speaker_sex': speaker_sex, 'player_rank': -1},
            'speaker_id': '', 'speaker_race': '', 'speaker_class': '', 'speaker_faction': '',
            'speaker_cell': '', 'player_faction': '', 'sound_path': '', 'text': text,
            'filters': filters or [], 'script_text': ''}


def row(iid: str, topic: str, verdict: str, text: str = '', words: str = 'amigo',
        line: int = 0, **over: str) -> review.Row:
    values = dict(plugin=PLUGIN, id=iid, topic=topic, type='Greeting',
                  hash=review.review_hash(text, [], 'Greeting'), verdict=verdict, source='audit',
                  words=words if verdict == review.TWIN else '',
                  shape='address' if verdict == review.TWIN else '',
                  note='Said to the player.' if verdict == review.TWIN else '')
    values.update(over)
    return review.Row(**values, line=line)


class ReadTest(unittest.TestCase):
    def table(self, body: str) -> str:
        with tempfile.NamedTemporaryFile('w', suffix='.tsv', delete=False,
                                         encoding='utf-8') as f:
            f.write('# ' + '\t'.join(review.COLUMNS) + '\n' + body)
        self.addCleanup(Path(f.name).unlink)
        return f.name

    def test_a_none_row_needs_no_words_and_a_twin_row_does(self) -> None:
        ok = self.table(f'{PLUGIN}\t1\tHello\tVoice\tabc\tnone\taudit\t\t\t\n')
        self.assertEqual(len(review.read(ok).rows), 1)
        bad = self.table(f'{PLUGIN}\t1\tHello\tVoice\tabc\ttwin\taudit\t\t\t\n')
        with self.assertRaisesRegex(ValueError, 'words is required'):
            review.read(bad)

    def test_a_full_slots_row_needs_its_note(self) -> None:
        ok = self.table(f'{PLUGIN}\t1\tHello\tVoice\tabc\tfull-slots\teditor\t\t\tDEC-0390(4)\n')
        self.assertEqual([r.verdict for r in review.read(ok).rows], [review.FULL_SLOTS])
        bad = self.table(f'{PLUGIN}\t1\tHello\tVoice\tabc\tfull-slots\teditor\t\t\t\n')
        with self.assertRaisesRegex(ValueError, 'note is required'):
            review.read(bad)

    def test_a_second_row_for_one_line_and_a_bad_verdict_fail(self) -> None:
        line = f'{PLUGIN}\t1\tHello\tVoice\tabc\tnone\taudit\t\t\t\n'
        with self.assertRaisesRegex(ValueError, 'duplicate row'):
            review.read(self.table(line + line))
        with self.assertRaisesRegex(ValueError, 'verdict'):
            review.read(self.table(line.replace('none', 'maybe')))

    def test_the_hash_covers_text_and_choice_labels(self) -> None:
        base = review.review_hash('Hola.', [], 'Greeting')
        self.assertNotEqual(base, review.review_hash('Hola, amigo.', [], 'Greeting'))
        self.assertNotEqual(base, review.review_hash('Hola.', ['Sí, soy digno.'], 'Greeting'))


class ScanTest(unittest.TestCase):
    """The scan over a fixture layer with a reviewed table."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        tree = build(root, Declared('core', masters=['P.esm'], plugins=[(PLUGIN, 'P.esm')]))
        context = layout.override(tree)
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        folder = tree.plugin_dirs('core')[0] / '31_Dialogue'
        write(folder / '0001_Greeting_1.json', json.dumps([
            {'type': 'Dialogue', 'id': 'Greeting 1', 'dialogue_type': 'Greeting'},
            info('1', 'Hola.'),                       # twin row: a candidate
            info('2', 'Hola.', [PC_SEX_FILTER]),      # twin row, split: done
            info('3', 'Adiós.'),                      # twin row, text changed
            info('4', 'Buenas.'),                     # none row, current
            info('5', 'Buenas.'),                     # none row, text changed
            info('6', 'Buenas.'),                     # no row
            info('7', 'Hola.'),                       # reused id, row on Greeting 2
            info('8', 'Hola, amigo.', [same_sex(1)], 'Male'),   # male player only
            info('9', 'Hola, amigo.', [same_sex(0)], 'Male'),   # female only, twin row
            info('10', 'Hola, amigo.'),               # English half of a vanilla pair
        ], ensure_ascii=False))
        write(folder / '0002_Greeting_2.json', json.dumps([
            {'type': 'Dialogue', 'id': 'Greeting 2', 'dialogue_type': 'Greeting'},
            info('7', 'Hola.'),
        ], ensure_ascii=False))
        write(tree.english('P.esm'), json.dumps([
            {'type': 'Dialogue', 'id': 'Greeting 1', 'dialogue_type': 'Greeting'},
            info('lass', 'Hello, lass.', [FEMALE_FILTER]),
            info('10', 'Hello, friend.'),
        ]))
        write(tree.aligned('core'), 'type\tid\tfield\ttopic\ten\tmatch\n')
        write(tree.place('core', 'links'), '')
        review.write(str(tree.place('core', 'player-sex-reviewed')), [
            row('1', 'Greeting 1', review.TWIN, 'Hola.'),
            row('2', 'Greeting 1', review.TWIN, 'Hola.'),
            row('3', 'Greeting 1', review.TWIN, 'Adiós, amigo.'),
            row('4', 'Greeting 1', review.NONE, 'Buenas.'),
            row('5', 'Greeting 1', review.NONE, 'Buenas tardes.'),
            row('7', 'Greeting 2', review.TWIN, 'Hola.'),
            row('9', 'Greeting 1', review.TWIN, 'Hola, amigo.'),
            row('99', 'Greeting 1', review.NONE, 'Nada.'),
        ])
        self.found = scan.scan('core', set())

    def test_only_a_current_twin_row_on_an_unsplit_line_is_a_candidate(self) -> None:
        got = {(c.male_id, c.topic): c.verdict.words for c in self.found.candidates}
        self.assertEqual(got, {('1', 'Greeting 1'): 'amigo', ('7', 'Greeting 2'): 'amigo'})
        self.assertEqual(self.found.female_only, [f'{PLUGIN} 9'])

    def test_every_spoken_line_falls_in_exactly_one_class(self) -> None:
        # The invariant of STATUS A389: split, a vanilla pair half, fixed to
        # one player sex by SameSex, a current verdict, or unreviewed; no
        # other way past the verdicts.
        self.assertEqual(self.found.classes, Counter({
            scan.SPLIT: 1, scan.MALE_ONLY: 1, scan.VANILLA_PAIR: 1, scan.CANDIDATE: 2,
            scan.FEMALE_ONLY: 1, scan.NONE: 1, scan.UNREVIEWED: 4}))
        self.assertEqual(sum(self.found.classes.values()), 11)  # every line of both files
        self.assertLessEqual(set(self.found.classes), set(scan.CLASSES))
        self.assertEqual(self.found.classes[scan.CANDIDATE], len(self.found.candidates))
        self.assertEqual(self.found.classes[scan.UNREVIEWED], len(self.found.unreviewed))

    def test_a_row_under_a_topic_that_no_longer_holds_its_line_is_stale(self) -> None:
        """Regression (1f627ff9): a topic rename left a verdict under the
        old id; an id used once still needs its own topic."""
        reviewed = review.Reviewed('', [
            row('211949291302148744', 'maestro se ha ido', review.NONE, 'x')])
        self.assertIsNone(reviewed.find(PLUGIN, '211949291302148744', 'amo se ha ido', False))
        self.assertEqual([r.topic for r in reviewed.stale()], ['maestro se ha ido'])
        self.assertIsNotNone(reviewed.find(PLUGIN, '211949291302148744', 'Maestro se ha ido',
                                           False))
        self.assertEqual(reviewed.stale(), [])

    def test_a_split_twin_row_is_no_candidate_and_not_stale(self) -> None:
        self.assertEqual([r.id for r in self.found.stale_reviewed], ['99'])

    def test_a_line_with_no_current_verdict_is_unreviewed(self) -> None:
        got = sorted((u.rec['id'], u.topic) for u in self.found.unreviewed)
        self.assertEqual(got, [('3', 'Greeting 1'), ('5', 'Greeting 1'), ('6', 'Greeting 1'),
                               ('7', 'Greeting 1')])
        notes = {u.rec['id']: u.notes for u in self.found.unreviewed}
        self.assertEqual(notes['3'], ['its twin verdict was for another text'])
        self.assertEqual(notes['5'], ['its none verdict was for another text'])

    def test_the_sweep_item_carries_the_audit_fields_and_hash(self) -> None:
        line = next(u for u in self.found.unreviewed if u.rec['id'] == '6')
        item = review.sweep_item(line.plugin, line.rec, line.topic, line.kind,
                                 'Hello, friend.', line.labels, {}, line.notes)
        self.assertEqual(item['why'], {'en_words': ['friend'], 'vocative': [],
                                       'choices': False})
        self.assertEqual(item['hash'], review.review_hash('Buenas.', [], 'Greeting'))
        self.assertEqual(item['spanish'], 'Buenas.')


class MainTest(unittest.TestCase):
    def run_main(self, found: scan.Scan) -> tuple[int, str]:
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(scan, 'scan', return_value=found), \
                contextlib.redirect_stdout(out):
            code = scan.main(['--layer', 'core', '--out', str(Path(folder) / 'c.tsv')])
        return code, out.getvalue()

    def test_the_unreviewed_count_prints_and_a_stale_row_fails(self) -> None:
        line = scan.Unreviewed(PLUGIN, 'Hello', 'Voice', info('6', 'Buenas.'), '', [], [])
        code, out = self.run_main(scan.Scan([], Counter(), unreviewed=[line]))
        self.assertEqual(code, 0)
        self.assertIn('player-sex-scan: 1 unreviewed lines (Voice 1)', out)
        stale = row('99', 'Greeting 1', review.NONE, line=7)
        code, out = self.run_main(scan.Scan([], Counter(), stale_reviewed=[stale]))
        self.assertEqual(code, 1)
        self.assertIn('player-sex-scan: stale player-sex-reviewed:7', out)


def item(iid: str, topic: str, text: str, plugin: str = PLUGIN) -> Record:
    """A slice line as `--unreviewed-out` writes it (the fields import reads)."""
    return {'plugin': plugin, 'id': iid, 'type': 'Greeting', 'topic': topic,
            'spanish': text, 'choices': [], 'hash': review.review_hash(text, [], 'Greeting')}


def twin(iid: str, topic: str = 'Greeting 1', **over: str) -> Record:
    entry = {'id': iid, 'topic': topic, 'words': 'amigo', 'shape': 'Address noun',
             'why': 'Said\tto the\nplayer.'}
    entry.update(over)
    return entry


class MergeTest(unittest.TestCase):
    """`import`: a sweep's slices and twins merged into the table."""

    def test_every_slice_line_becomes_a_row_twin_if_listed(self) -> None:
        rows, counts = review.merge([], [item('1', 'Greeting 1', 'Hola, amigo.'),
                                         item('2', 'Greeting 1', 'Hola.')],
                                    [twin('1', shape='choice label, vocative')], 'sweep2')
        got = {r.id: (r.verdict, r.source, r.words, r.shape, r.note) for r in rows}
        self.assertEqual(got, {'1': ('twin', 'sweep2', 'amigo', review.CHOICE_SHAPE,
                                     'Said to the player.'),
                               '2': ('none', 'sweep2', '', '', '')})
        self.assertEqual(rows[0].hash, review.review_hash('Hola, amigo.', [], 'Greeting'))
        self.assertEqual((counts['twin'], counts['none'], counts['added']), (1, 1, 2))

    def test_a_line_s_old_row_is_replaced_and_the_others_stay(self) -> None:
        old = [row('1', 'Greeting 1', review.NONE, 'Hola.'),
               row('3', 'Greeting 1', review.TWIN, 'Hola, amigo.'),
               # Topic renamed since: one row for the id, so it is the line's.
               row('4', 'Old Topic', review.NONE, 'Buenas.'),
               # The id in two topics: the topic decides.
               row('7', 'Greeting 1', review.NONE, 'Hola.'),
               row('7', 'Greeting 2', review.NONE, 'Hola.')]
        rows, counts = review.merge(old, [item('1', 'Greeting 1', 'Hola, amiga.'),
                                          item('4', 'Greeting 1', 'Buenas.'),
                                          item('7', 'Greeting 2', 'Hola, tonto.')],
                                    [], 'sweep2', note='A note.')
        got = sorted((r.id, r.topic, r.source, r.note) for r in rows)
        self.assertEqual(got, [('1', 'Greeting 1', 'sweep2', 'A note.'),
                               ('3', 'Greeting 1', 'audit', 'Said to the player.'),
                               ('4', 'Greeting 1', 'sweep2', 'A note.'),
                               ('7', 'Greeting 1', 'audit', ''),
                               ('7', 'Greeting 2', 'sweep2', 'A note.')])
        self.assertEqual(counts['replaced'], 3)

    def test_a_reused_id_s_row_in_its_other_topic_stays(self) -> None:
        # STATUS A385: the one row of an id the plugin uses in two topics is
        # its other topic's line, not a renamed topic.
        old = [row('7', 'Greeting 2', review.NONE, 'Hola.')]
        rows, counts = review.merge(old, [item('7', 'Greeting 1', 'Hola.')], [], 'editor',
                                    reused={(PLUGIN.lower(), '7')})
        self.assertEqual(sorted(r.topic for r in rows), ['Greeting 1', 'Greeting 2'])
        self.assertEqual(counts['added'], 1)

    def test_a_bad_twins_entry_is_refused(self) -> None:
        slices = [item('1', 'Greeting 1', 'Hola.'), item('1', 'Greeting 1', 'Hola.', 'Q (es)')]
        cases = {'is not in the slices': [twin('9')],
                 'two plugins': [twin('1')],
                 'listed twice': [twin('1', plugin=PLUGIN), twin('1', plugin=PLUGIN)],
                 'no words': [twin('1', plugin=PLUGIN, words=' ')]}
        for message, twins in cases.items():
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                review.merge([], slices, twins, 'sweep2')

    def test_a_line_in_two_slices_with_two_hashes_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for n, text in enumerate(('Hola.', 'Hola, amigo.')):
                path = Path(folder) / f's{n}.jsonl'
                path.write_text(json.dumps(item('1', 'Greeting 1', text)) + '\n',
                                encoding='utf-8')
                paths.append(str(path))
            self.assertEqual(len(review.read_slices([paths[0], paths[0]])), 1)
            with self.assertRaisesRegex(ValueError, 'another hash'):
                review.read_slices(paths)


class ImportMainTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        tree = build(self.root, Declared('core', masters=['P.esm'],
                                         plugins=[(PLUGIN, 'P.esm')]))
        context = layout.override(tree)
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        (tree.plugin_dirs('core')[0] / '31_Dialogue').mkdir(parents=True)
        self.table = tree.place('core', 'player-sex-reviewed')
        review.write(str(self.table), [row('5', 'Greeting 1', review.NONE, 'Buenas.')])
        write(self.root / 'sweep' / 'slice-001.jsonl',
              ''.join(json.dumps(i) + '\n' for i in (item('1', 'Greeting 1', 'Hola, amigo.'),
                                                       item('2', 'Greeting 1', 'Hola.'))))

    def run_main(self, twins: list[Record]) -> tuple[int, str, str]:
        write(self.root / 'twins.json', json.dumps(twins))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = review.main(['import', '--slices', str(self.root / 'sweep' / '*.jsonl'),
                                '--twins', str(self.root / 'twins.json'),
                                '--source', 'sweep2', '--layer', 'core'])
        return code, out.getvalue(), err.getvalue()

    def test_the_import_writes_a_table_read_accepts(self) -> None:
        code, out, _ = self.run_main([twin('1')])
        self.assertEqual(code, 0)
        self.assertIn('2 lines from 1 slices: 1 twin, 1 none; 0 replace a row, 2 are new; '
                      '3 rows', out)
        got = [(r.id, r.verdict) for r in review.read(str(self.table)).rows]
        self.assertEqual(got, [('1', 'twin'), ('2', 'none'), ('5', 'none')])

    def test_a_refused_import_writes_nothing(self) -> None:
        before = self.table.read_text(encoding='utf-8')
        code, _, err = self.run_main([twin('9')])
        self.assertEqual(code, 1)
        self.assertIn('twin 9 (Greeting 1) is not in the slices', err)
        self.assertEqual(self.table.read_text(encoding='utf-8'), before)


class NoneMainTest(unittest.TestCase):
    """`none`: one-off rulings written from the lines as they stand."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        tree = build(root, Declared('core', masters=['P.esm'], plugins=[(PLUGIN, 'P.esm')]))
        context = layout.override(tree)
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        folder = tree.plugin_dirs('core')[0] / '31_Dialogue'
        write(folder / '0001_Greeting_1.json', json.dumps([
            {'type': 'Dialogue', 'id': 'Greeting 1', 'dialogue_type': 'Greeting'},
            info('1', 'Hola.'),
            info('7', 'Buenas.'),                     # reused id, row on Greeting 2
            info('8', 'Hola.', [PC_SEX_FILTER]),      # split: needs no row
        ], ensure_ascii=False))
        write(folder / '0002_Greeting_2.json', json.dumps([
            {'type': 'Dialogue', 'id': 'Greeting 2', 'dialogue_type': 'Greeting'},
            info('7', 'Hola.'),
        ], ensure_ascii=False))
        write(tree.english('P.esm'), '[]')
        write(tree.aligned('core'), 'type\tid\tfield\ttopic\ten\tmatch\n')
        write(tree.place('core', 'links'), '')
        self.table = tree.place('core', 'player-sex-reviewed')
        review.write(str(self.table), [row('7', 'Greeting 2', review.NONE, 'Hola.')])

    def run_main(self, *ids: str, extra: tuple[str, ...] = ('none', '--note', 'neutral')
                 ) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = review.main([extra[0], '--ids', *ids, '--source', 'editor',
                                *extra[1:], '--layer', 'core'])
        return code, out.getvalue(), err.getvalue()

    def rows(self) -> list[tuple[str, str, str, str]]:
        return sorted((r.id, r.topic, r.hash, r.source)
                      for r in review.read(str(self.table)).rows)

    TWIN = ('twin', '--words', 'amigo', '--shape', 'Address noun', '--note', 'Said to her.')

    def test_none_rows_take_the_line_as_it_stands_and_the_rest_stay(self) -> None:
        code, out, err = self.run_main('1F', 'P (es)|7|greeting 1')
        self.assertEqual(code, 0, err)
        self.assertEqual(self.rows(), [
            ('1', 'Greeting 1', review.review_hash('Hola.', [], 'Greeting'), 'editor'),
            ('7', 'Greeting 1', review.review_hash('Buenas.', [], 'Greeting'), 'editor'),
            ('7', 'Greeting 2', review.review_hash('Hola.', [], 'Greeting'), 'audit')])
        self.assertIn('player-sex-review: 0 lines still unreviewed', out)

    def test_what_is_still_unreviewed_is_named(self) -> None:
        code, out, _ = self.run_main('1')
        self.assertEqual(code, 0)
        self.assertIn('player-sex-review: 1 lines still unreviewed', out)
        self.assertIn(f'player-sex-scan: unreviewed {PLUGIN}|7|Greeting 1 (Greeting)', out)

    def test_a_bad_line_is_refused_and_nothing_written(self) -> None:
        before = self.table.read_text(encoding='utf-8')
        for spec, message in (('7', 'names 2 lines'), ('99', 'names no line'),
                              ('8', 'split by player sex'), ('7@Greeting 3', 'names no line')):
            with self.subTest(spec=spec):
                code, _, err = self.run_main('1', spec)
                self.assertEqual(code, 1)
                self.assertIn(message, err)
                self.assertEqual(self.table.read_text(encoding='utf-8'), before)

    def test_twin_rows_take_the_line_as_it_stands_with_the_verdict(self) -> None:
        # STATUS A388: twin rows were typed or sliced by hand.
        code, out, err = self.run_main('1', '7@Greeting 1', extra=self.TWIN)
        self.assertEqual(code, 0, err)
        got = {(r.id, r.topic): (r.verdict, r.hash, r.words, r.shape, r.note, r.source)
               for r in review.read(str(self.table)).rows}
        self.assertEqual(got[('1', 'Greeting 1')],
                         ('twin', review.review_hash('Hola.', [], 'Greeting'), 'amigo', 'address',
                          'Said to her.', 'editor'))
        self.assertEqual(got[('7', 'Greeting 1')][0], 'twin')
        self.assertEqual(got[('7', 'Greeting 2')][0], 'none')
        self.assertIn('player-sex-review: 2 lines: 2 twin, 0 none', out)

    def test_a_twin_ruling_needs_its_words_and_refuses_a_bad_line(self) -> None:
        before = self.table.read_text(encoding='utf-8')
        code, _, err = self.run_main('1', extra=('twin', '--words', ' ', '--shape', 'address',
                                                 '--note', 'x'))
        self.assertEqual((code, 'no words' in err), (1, True))
        code, _, err = self.run_main('8', extra=self.TWIN)
        self.assertEqual((code, 'split by player sex' in err), (1, True))
        self.assertEqual(self.table.read_text(encoding='utf-8'), before)

    def test_an_abbreviated_option_is_refused(self) -> None:
        # STATUS A388: `--ids` read as a prefix crashed a tool.
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            review.main(['none', '--id', '1', '--source', 'x', '--note', 'y'])


class RunMainTest(unittest.TestCase):
    """`run`: a batch run's verdicts on the lines it edited (STATUS A390)."""

    OTHER = 'Q (es)'
    TWIN = {'verdict': 'twin', 'words': 'forastero', 'shape': 'Address noun',
            'why': 'Said to her.'}

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        tree = build(self.root, Declared('core', masters=['P.esm', 'Q.esm'],
                                         plugins=[(PLUGIN, 'P.esm'), (self.OTHER, 'Q.esm')]))
        context = layout.override(tree)
        context.__enter__()
        self.addCleanup(context.__exit__, None, None, None)
        first, second = (d / '31_Dialogue' for d in tree.plugin_dirs('core'))
        write(first / '0001_Greeting_1.json', json.dumps([
            {'type': 'Dialogue', 'id': 'Greeting 1', 'dialogue_type': 'Greeting'},
            info('1', 'Hola, forastero.'),            # twin verdict, two plugin copies
            info('2', 'Buenas.'),                     # unchanged: its none row stays
            info('3', 'Adiós.'),                      # no verdict: still unreviewed
            info('4', 'Hola.', [PC_SEX_FILTER]),      # split: needs no row
            info('5', 'Hola, amigo.', [same_sex(1)], 'Male'),   # male only: needs none
        ], ensure_ascii=False))
        write(second / '0001_Greeting_1.json', json.dumps([
            {'type': 'Dialogue', 'id': 'Greeting 1', 'dialogue_type': 'Greeting'},
            info('1', 'Hola, forastero.'),
        ], ensure_ascii=False))
        for master in ('P.esm', 'Q.esm'):
            write(tree.english(master), '[]')
        write(tree.aligned('core'), 'type\tid\tfield\ttopic\ten\tmatch\n')
        write(tree.place('core', 'links'), '')
        self.table = tree.place('core', 'player-sex-reviewed')
        review.write(str(self.table), [
            row('2', 'Greeting 1', review.NONE, 'Buenas.'),
            row('3', 'Greeting 1', review.TWIN, 'Adiós, amigo.')])
        self.entries: list[Record] = [
            {'id': '1', 'topic': 'Greeting 1', 'edits': {'text': 'Hola, forastero.'},
             'player_sex': self.TWIN},
            {'id': '2', 'topic': 'Greeting 1', 'edits': {'text': 'Buenas.'},
             'player_sex': self.TWIN},
            {'id': '3', 'topic': 'Greeting 1', 'edits': {'text': 'Adiós.'}, 'player_sex': None},
            {'id': '4', 'topic': 'Greeting 1', 'edits': {'text': 'Hola.'}, 'player_sex': None},
            {'id': '5', 'topic': 'Greeting 1', 'edits': {'text': 'Hola, amigo.'},
             'player_sex': None, 'dropped': 'disputed'}]

    def run_main(self, *extra: str) -> tuple[int, str, str]:
        listed = self.root / 'run.player-sex.json'
        listed.write_text(json.dumps(self.entries, ensure_ascii=False), encoding='utf-8')
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = review.main(['run', '--file', str(listed), '--source', 'mw-mq-4-5',
                                '--layer', 'core', *extra])
        return code, out.getvalue(), err.getvalue()

    def rows(self) -> dict[tuple[str, str], tuple[str, str, str, str]]:
        return {(r.plugin, r.id): (r.verdict, r.hash, r.source, r.shape)
                for r in review.read(str(self.table)).rows}

    def test_a_run_writes_its_verdicts_on_every_copy_and_names_what_lacks_one(self) -> None:
        code, out, err = self.run_main()
        self.assertEqual(code, 0, err)
        twin = ('twin', review.review_hash('Hola, forastero.', [], 'Greeting'), 'mw-mq-4-5', 'address')
        self.assertEqual(self.rows(), {
            (PLUGIN, '1'): twin, (self.OTHER, '1'): twin,
            (PLUGIN, '2'): ('none', review.review_hash('Buenas.', [], 'Greeting'), 'audit', ''),
            (PLUGIN, '3'): ('twin', review.review_hash('Adiós, amigo.', [], 'Greeting'), 'audit',
                            'address')})
        self.assertIn('2 twin verdicts; the scan lists their lines as candidates', out)
        self.assertIn(f'{PLUGIN}|2|Greeting 1: keeps its none row (source audit); the '
                      'verifier said twin', out)
        # Line 5 is the male player's only (SameSex): the scan wants no verdict.
        self.assertIn('player-sex-review: 1 edited lines lack a verdict:\n'
                      f'  {PLUGIN}|3|Greeting 1: no verdict\n', out)
        self.assertIn('judge each:', out)
        self.assertIn('player-sex-review: 1 lines still unreviewed', out)

    def test_a_dry_run_lays_the_edits_over_and_writes_nothing(self) -> None:
        before = self.table.read_text(encoding='utf-8')
        self.entries[0]['edits'] = {'text': 'Hola, forastero.',
                                    'script_text': 'Choice "Soy el elegido" 1'}
        code, out, err = self.run_main('--dry-run')
        self.assertEqual(code, 0, err)
        self.assertEqual(self.table.read_text(encoding='utf-8'), before)
        self.assertIn('2 twin, 0 none; 0 replace a row, 2 are new', out)
        self.assertIn('(dry run, nothing written)', out)
        self.assertIn('2 twin verdicts; once applied, the scan lists their lines', out)
        self.assertIn('2 edited lines lack a verdict (a SameSex line or vanilla-pair half '
                      'among them needs none):', out)
        self.assertIn(f'{PLUGIN}|5|Greeting 1: disputed', out)
        self.assertNotIn('still unreviewed', out)

    def test_a_line_that_is_not_the_run_s_text_is_not_judged(self) -> None:
        self.entries[0]['edits'] = {'text': 'Hola, forastera.'}
        code, out, _ = self.run_main()
        self.assertEqual(code, 0)
        self.assertNotIn((PLUGIN, '1'), self.rows())
        self.assertIn(f"{PLUGIN}|1|Greeting 1: its text is not the run's text; was the "
                      "batch applied?", out)

    def test_a_bad_entry_is_refused_and_nothing_written(self) -> None:
        before = self.table.read_text(encoding='utf-8')
        for entry, message in (({'id': '99', 'topic': 'Greeting 1', 'edits': {}},
                                'names no line'),
                               ({'id': '1', 'edits': {'name': 'x'}}, 'a field other than')):
            with self.subTest(message=message):
                self.entries = [entry]
                code, _, err = self.run_main()
                self.assertEqual(code, 1)
                self.assertIn(message, err)
                self.assertEqual(self.table.read_text(encoding='utf-8'), before)

    def test_a_dry_run_passes_a_new_twin_the_apply_makes(self) -> None:
        # ps-td-1-999: a mod layer's `split` emits its twin `<id>F` only once
        # the apply writes the twin's text, so the dry run found no line and
        # refused the whole list. The twin tests PcSex: it takes no row.
        twin = {'id': '3F', 'topic': 'Greeting 1', 'edits': {'text': 'Adiós, amiga.'},
                'player_sex': None}
        self.entries = [twin]
        before = self.table.read_text(encoding='utf-8')
        code, out, err = self.run_main('--dry-run')
        self.assertEqual(code, 0, err)
        self.assertEqual(self.table.read_text(encoding='utf-8'), before)
        self.assertIn('1 female twins the apply makes; each tests PcSex, so it takes no row',
                      out)
        self.assertNotIn('lack a verdict', out)
        # After the apply the rebuilt build must hold the twin.
        code, _, err = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn('3F (Greeting 1): names no line', err)
        # A twin id whose male line is missing too is still refused.
        self.entries = [dict(twin, id='99F')]
        code, _, err = self.run_main('--dry-run')
        self.assertEqual(code, 1)
        self.assertIn('99F (Greeting 1): names no line', err)

    def test_a_twin_verdict_without_its_words_is_not_written(self) -> None:
        self.entries = [{'id': '1', 'topic': 'Greeting 1', 'edits': {'text': 'Hola, forastero.'},
                         'player_sex': {'verdict': 'twin', 'shape': 'address', 'why': 'x'}}]
        code, out, _ = self.run_main()
        self.assertEqual(code, 0)
        self.assertNotIn((PLUGIN, '1'), self.rows())
        self.assertIn(f'{PLUGIN}|1|Greeting 1: a twin verdict without words', out)


class PiecesTest(unittest.TestCase):
    def test_pieces_split_at_commas_and_drop_asides(self) -> None:
        self.assertEqual(review.pieces('el orco (x2); Bienvenido, amigo (address)'),
                         ['el orco', 'Bienvenido', 'amigo'])

    def test_names_any_folds_case(self) -> None:
        self.assertTrue(review.names_any('soy digno', ['Sí, Soy digno.']))
        self.assertFalse(review.names_any('amigo', ['Sí.']))


if __name__ == '__main__':
    unittest.main()
