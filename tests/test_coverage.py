"""Alignment coverage: the gap sidecar align.py writes and the gate on it."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

from fixture_layers import Declared, build
from tools.tree import align  # noqa: E402
from tools.checks import coverage  # noqa: E402

GAP_HEADER = "\t".join(align.COVERAGE_COLUMNS) + "\n"
KEEP_HEADER = "# " + "\t".join(coverage.KEEP_COLUMNS) + "\n"


def gap(side: str, rtype: str, rid: str, field: str = "text", topic: str = "",
        text: str = "some text") -> str:
    return "\t".join([side, rtype, rid, topic, field, "core",
                      "/src/file.json", text]) + "\n"


class ReviewTests(unittest.TestCase):
    """The checker itself, against a hand-written sidecar."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.gaps = self.root / 'aligned.coverage.tsv'
        self.keep = self.root / 'coverage-keep.tsv'
        self.out = self.root / 'coverage.tsv'

    def run_check(self, gaps: str, keep: str = "") -> tuple[int, str]:
        self.gaps.write_text(GAP_HEADER + gaps, encoding='utf-8')
        self.keep.write_text(KEEP_HEADER + keep, encoding='utf-8')
        with patch('sys.stderr', new=io.StringIO()) as errors:
            code = coverage.check(str(self.gaps), str(self.keep), str(self.out))
        return code, errors.getvalue()

    def report(self) -> list[dict[str, str]]:
        lines = self.out.read_text(encoding='utf-8').splitlines()
        header = lines[0].split('\t')
        return [dict(zip(header, line.split('\t'))) for line in lines[1:]]

    def test_each_problem_class_is_counted_reported_and_fails(self) -> None:
        code, errors = self.run_check(
            gap('en', 'Book', 'bk_one', 'text', text='English only')
            + gap('es', 'DialogueInfo', '77', 'text', 'un tema', 'Sin original'),
            'en\tBook\tbk_absent\t*\texcuses a gap that is gone\n')
        self.assertEqual(code, 1)
        self.assertIn('coverage: 1 en-only, 1 es-only, 1 stale (0 kept)', errors)
        self.assertIn('coverage: en-only: Book bk_one text: English only', errors)
        self.assertIn('coverage: es-only: DialogueInfo 77 text in un tema', errors)
        self.assertEqual([row['problem'] for row in self.report()],
                         ['en-only', 'es-only', 'stale'])

    def test_a_clean_sidecar_passes(self) -> None:
        code, errors = self.run_check("")
        self.assertEqual(code, 0)
        self.assertIn('coverage: 0 en-only, 0 es-only, 0 stale (0 kept)', errors)
        self.assertEqual(self.report(), [])

    def test_a_row_excuses_its_gap_and_nothing_else(self) -> None:
        code, errors = self.run_check(
            gap('en', 'Book', 'bk_one', 'text')
            + gap('en', 'Book', 'bk_one', 'name'),
            'en\tBook\tBK_ONE\ttext\tupstream duplicate\n')
        self.assertEqual(code, 1)
        self.assertIn('coverage: 1 en-only, 0 es-only, 0 stale (1 kept)', errors)
        self.assertEqual([row['field'] for row in self.report()], ['name'])

    def test_a_wildcard_row_excuses_every_field_of_its_record(self) -> None:
        code, errors = self.run_check(
            gap('en', 'Book', 'bk_one', 'text')
            + gap('en', 'Book', 'bk_one', 'name')
            + gap('en', 'Book', 'bk_two', 'name'),
            'en\tBook\tbk_one\t*\tthe master ships this book twice\n')
        self.assertEqual(code, 1)
        self.assertIn('coverage: 1 en-only, 0 es-only, 0 stale (2 kept)', errors)
        self.assertEqual([row['id'] for row in self.report()], ['bk_two'])

    def test_a_row_does_not_cross_sides(self) -> None:
        code, _ = self.run_check(gap('es', 'Book', 'bk_one', 'text'),
                                 'en\tBook\tbk_one\t*\twrong side\n')
        self.assertEqual(code, 1)
        self.assertEqual([row['problem'] for row in self.report()],
                         ['es-only', 'stale'])

    def test_a_wildcard_row_that_matches_nothing_is_stale(self) -> None:
        code, errors = self.run_check("", 'es\tBook\tbk_one\t*\tno longer true\n')
        self.assertEqual(code, 1)
        self.assertIn('coverage: 0 en-only, 0 es-only, 1 stale (0 kept)', errors)
        self.assertIn('coverage: stale coverage-keep.tsv:2 '
                      'es Book bk_one * no longer true', errors)

    def test_a_script_row_excuses_a_dead_script_and_goes_stale_without_it(self) -> None:
        keep = 'en\tScript\tweatherScript\t*\tattached to nothing\n'
        code, errors = self.run_check(gap('en', 'Script', 'weatherscript', 'text'), keep)
        self.assertEqual(code, 0)
        self.assertIn('coverage: 0 en-only, 0 es-only, 0 stale (1 kept)', errors)
        code, errors = self.run_check("", keep)
        self.assertEqual(code, 1)
        self.assertIn('coverage: 0 en-only, 0 es-only, 1 stale (0 kept)', errors)

    def test_the_report_truncates_the_text(self) -> None:
        self.run_check(gap('en', 'Book', 'bk_one', 'text', text='x' * 200))
        self.assertEqual(self.report()[0]['text'], 'x' * coverage.TEXT_WIDTH)

    def test_a_row_without_a_note_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            coverage.read_keep(self.write_keep('en\tBook\tbk_one\t*\t\n'))

    def test_a_row_with_an_unknown_side_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            coverage.read_keep(self.write_keep('de\tBook\tbk_one\t*\tnote\n'))

    def test_comments_and_blank_lines_are_allowed(self) -> None:
        keep = coverage.read_keep(self.write_keep(
            '# a comment\n\n  \nen\tBook\tbk_one\t*\tnote\n'))
        self.assertEqual({key: row.note for key, row in keep.rows.items()},
                         {('en', 'book', 'bk_one', '*'): 'note'})

    def test_a_missing_sidecar_is_an_error_not_a_pass(self) -> None:
        with patch('sys.stderr', new=io.StringIO()) as errors:
            code = coverage.main(['coverage.py', 'check',
                                  '--gaps', str(self.root / 'absent.tsv'),
                                  '--keep', str(self.keep), '--out', str(self.out)])
        self.assertEqual(code, 2)
        self.assertIn('run `just align` first', errors.getvalue())

    def write_keep(self, body: str) -> str:
        self.keep.write_text(KEEP_HEADER + body, encoding='utf-8')
        return str(self.keep)


class SidecarTests(unittest.TestCase):
    """What `align.py` puts in the sidecar, from a two-record tree."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.table = self.root / 'aligned.tsv'
        self.tree = build(self.root / 'tree', Declared('core', masters=['master'],
                                                       plugins=[('es', 'master')]))
        self.master = self.tree.english('master')
        self.master.parent.mkdir(parents=True)
        self.spanish = self.tree.plugin_dirs('core')[0]
        self.spanish.mkdir(parents=True)

    def align(self, english: list[dict[str, Any]],
              spanish: list[dict[str, Any]]) -> list[dict[str, str]]:
        self.master.write_text(json.dumps(english), encoding='utf-8')
        (self.spanish / 'topic.json').write_text(json.dumps(spanish), encoding='utf-8')
        with patch('sys.stderr', new=io.StringIO()):
            align.main(['align.py', str(self.table)], self.tree)
        path = align.coverage_path(str(self.table))
        lines = Path(path).read_text(encoding='utf-8').splitlines()
        self.assertEqual(lines[0].split('\t'), list(align.COVERAGE_COLUMNS))
        return [dict(zip(align.COVERAGE_COLUMNS, line.split('\t')))
                for line in lines[1:]]

    def test_both_remainders_are_listed_and_pairs_are_not(self) -> None:
        rows = self.align(
            [{'type': 'Book', 'id': 'paired', 'name': 'Paired', 'text': 'Body'},
             {'type': 'Book', 'id': 'untranslated', 'name': 'Alone', 'text': ''}],
            [{'type': 'Book', 'id': 'paired', 'name': 'Emparejado', 'text': 'Cuerpo'},
             {'type': 'Book', 'id': 'anadido', 'name': 'Anadido', 'text': 'Propio'}])
        self.assertEqual(
            [(r['side'], r['id'], r['field']) for r in rows],
            [('en', 'untranslated', 'name'),
             ('es', 'anadido', 'name'), ('es', 'anadido', 'text')])
        self.assertEqual(rows[0]['text'], 'Alone')
        self.assertEqual(rows[0]['source'], str(self.master.resolve()))

    def test_a_field_the_english_record_lacks_is_a_spanish_gap(self) -> None:
        rows = self.align(
            [{'type': 'Book', 'id': 'paired', 'name': 'Paired'}],
            [{'type': 'Book', 'id': 'paired', 'name': 'Emparejado',
              'text': 'Texto que el ingles no tiene'}])
        self.assertEqual([(r['side'], r['field']) for r in rows], [('es', 'text')])

    def test_a_deleted_record_is_not_a_gap_on_either_side(self) -> None:
        rows = self.align(
            [{'type': 'Book', 'id': 'gone', 'flags': 'DELETED', 'name': 'Gone'}],
            [{'type': 'Book', 'id': 'ido', 'flags': 'DELETED', 'name': 'Ido'}])
        self.assertEqual(rows, [])

    @staticmethod
    def script(sid: str, body: str, flags: str = '') -> dict[str, Any]:
        return {'type': 'Script', 'id': sid, 'flags': flags,
                'text': f'Begin {sid}\r\n{body}\r\nEnd {sid}\r\n'}

    def test_a_script_that_shows_text_needs_a_spanish_copy(self) -> None:
        english = [self.script('DoorScript', 'if ( OnActivate == 1 )\r\n'
                               '\tMessageBox "It is locked." "Ok"\r\nendif'),
                   self.script('SayScript', 'Say "Vo\\a.wav" "Hello there."')]
        rows = self.align(english, [])
        self.assertEqual([(r['side'], r['type'], r['id'], r['field'], r['text'])
                          for r in rows],
                         [('en', 'Script', 'doorscript', 'text', 'It is locked. | Ok'),
                          ('en', 'Script', 'sayscript', 'text', 'Hello there.')])
        self.assertEqual(rows[0]['source'], str(self.master.resolve()))

    def test_a_spanish_copy_of_the_script_pairs_it(self) -> None:
        body = 'MessageBox "It is locked."'
        rows = self.align([self.script('DoorScript', body)],
                          [self.script('doorscript', 'MessageBox "Está cerrada."')])
        self.assertEqual(rows, [])

    def test_a_deleted_spanish_copy_does_not_pair_it(self) -> None:
        body = 'MessageBox "It is locked."'
        rows = self.align([self.script('DoorScript', body)],
                          [self.script('DoorScript', body, 'DELETED')])
        self.assertEqual([(r['side'], r['id']) for r in rows], [('en', 'doorscript')])

    def test_a_script_that_shows_no_text_is_not_a_gap(self) -> None:
        rows = self.align(
            [self.script('Quiet', 'set x to 1\r\nPlaySound "LockedDoor"'),
             self.script('Commented', ';MessageBox "RETURNING FOR JOURNAL < 80"'),
             self.script('PathOnly', 'Player->Say "Vo\\b.wav"'),
             self.script('Blank', 'MessageBox ""'),
             self.script('Gone', 'MessageBox "Old text"', 'DELETED')],
            [])
        self.assertEqual(rows, [])

    def test_a_later_master_copy_decides(self) -> None:
        """The load order keeps the last copy: a later DELETED one is gone."""
        rows = self.align([self.script('Twice', 'MessageBox "First"'),
                           self.script('Twice', 'MessageBox "Second"', 'DELETED')], [])
        self.assertEqual(rows, [])

    def dialogue(self, es_id: str, stub: list[dict[str, Any]]
                 ) -> list[dict[str, str]]:
        """One topic whose Spanish entry regenerated its id."""
        return self.align(
            [{'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'},
             {'type': 'DialogueInfo', 'id': 'vanilla', 'speaker_id': 'english',
              'text': 'English line'}],
            [{'type': 'Dialogue', 'id': 'topic', 'dialogue_type': 'Topic'},
             {'type': 'DialogueInfo', 'id': es_id, 'speaker_id': 'spanish',
              'text': 'Linea espanola'}] + stub)

    def test_a_renamed_entry_without_a_stub_stays_a_gap_on_both_sides(self) -> None:
        rows = self.dialogue('regenerated', [])
        self.assertEqual([(r['side'], r['id']) for r in rows],
                         [('en', 'vanilla'), ('es', 'regenerated')])

    def test_a_deleted_stub_is_not_a_pairing(self) -> None:
        """A DELETED record names no English original; the gap stays."""
        rows = self.dialogue('regenerated', [
            {'type': 'DialogueInfo', 'id': 'vanilla', 'flags': 'DELETED',
             'speaker_id': 'spanish', 'text': 'Linea espanola'}])
        self.assertEqual([(r['side'], r['id']) for r in rows],
                         [('en', 'vanilla'), ('es', 'regenerated')])

    def test_an_ambiguous_stub_is_not_guessed(self) -> None:
        rows = self.dialogue('regenerated', [
            {'type': 'DialogueInfo', 'id': 'vanilla', 'flags': 'DELETED',
             'speaker_id': 'spanish', 'text': 'Linea espanola'},
            {'type': 'DialogueInfo', 'id': 'otra', 'flags': 'DELETED',
             'speaker_id': 'spanish', 'text': 'Linea espanola'}])
        self.assertEqual([(r['side'], r['id']) for r in rows],
                         [('en', 'vanilla'), ('es', 'regenerated')])


if __name__ == '__main__':
    unittest.main()
