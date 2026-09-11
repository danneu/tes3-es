"""The duplicate-dialogue gate: the loader replay and what it reports."""

from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import dupes  # noqa: E402

Record = dict[str, Any]


def dial(topic: str, deleted: bool = False, kind: str = 'Topic') -> Record:
    return {'type': 'Dialogue', 'flags': 'DELETED' if deleted else '',
            'id': topic, 'dialogue_type': kind}


def info(iid: str, text: str = 'a line', cell: str = '', speaker: str = '',
         deleted: bool = False, sound: str = '') -> Record:
    """One DialogueInfo. `cell` only ever matters as present or absent."""
    return {'type': 'DialogueInfo', 'flags': 'DELETED' if deleted else '',
            'id': iid, 'prev_id': '', 'next_id': '',
            'data': {'dialogue_type': 'Topic', 'disposition': 0,
                     'speaker_rank': -1, 'speaker_sex': 'Any',
                     'player_rank': -1},
            'speaker_id': speaker, 'speaker_race': '', 'speaker_class': '',
            'speaker_faction': '', 'speaker_cell': cell, 'player_faction': '',
            'sound_path': sound, 'text': text, 'filters': [], 'script_text': ''}


REGISTRY_HEADER = 'master\tkind\ttopic_en\ttopic_es\tnote\n'


class Tree:
    """A throwaway repository: masters, plugin directories, the two TSVs."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.en: list[str] = []
        self.es: list[str] = []
        self.registry = root / 'topics.tsv'
        self.keep = root / 'dupes-keep.tsv'
        self.out = root / 'dupes.tsv'
        self.registry.write_text(REGISTRY_HEADER, encoding='utf-8')
        self.keep.write_text('# ' + '\t'.join(dupes.KEEP_COLUMNS) + '\n',
                             encoding='utf-8')

    def master(self, name: str, records: list[Record]) -> None:
        path = self.root / f'{name}.json'
        path.write_text(json.dumps(records), encoding='utf-8')
        self.en.append(str(path))

    def plugin(self, name: str, files: dict[str, list[Record]]) -> None:
        """One plugin directory; `files` is basename -> records, name-sorted."""
        directory = self.root / f'Espanol - {name}' / '01_Dialogue'
        directory.mkdir(parents=True, exist_ok=True)
        for basename, records in files.items():
            (directory / basename).write_text(json.dumps(records),
                                              encoding='utf-8')
        plugin = str(self.root / f'Espanol - {name}')
        if plugin not in self.es:
            self.es.append(plugin)

    def rows(self, *rows: tuple[str, str, str, str]) -> None:
        body = ''.join('\t'.join(row) + '\tnote\n' for row in rows)
        self.registry.write_text(REGISTRY_HEADER + body, encoding='utf-8')

    def exceptions(self, text: str) -> None:
        header = '# ' + '\t'.join(dupes.KEEP_COLUMNS) + '\n'
        self.keep.write_text(header + text, encoding='utf-8')

    def replay(self) -> dupes.Replay:
        return dupes.replay(dupes.content_files(self.en, self.es))

    def check(self) -> tuple[int, str]:
        with patch('sys.stderr', new=io.StringIO()) as errors:
            code = dupes.check(self.en, self.es, str(self.registry),
                               str(self.keep), str(self.out))
        return code, errors.getvalue()

    def report(self) -> list[dict[str, str]]:
        lines = self.out.read_text(encoding='utf-8').splitlines()
        header = lines[0].split('\t')
        return [dict(zip(header, line.split('\t'))) for line in lines[1:]]


class TreeTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tree = Tree(Path(temporary.name))


class ReplayTests(TreeTest):
    """The loader semantics the citations in the module docstring describe."""

    def test_a_plugin_appends_into_the_topic_the_master_filled(self) -> None:
        self.tree.master('Morrowind', [dial('rumors'), info('1', 'English')])
        self.tree.plugin('Morrowind',
                         {'0000_rumors.json': [dial('Rumors'), info('2', 'Nuevo')]})
        state = self.tree.replay()
        self.assertEqual(sorted(state.topics['rumors'].infos), ['1', '2'])
        self.assertEqual([i.id for i in state.topics['rumors'].survivors()], ['1'])

    def test_an_info_with_a_known_id_overrides_it(self) -> None:
        self.tree.master('Morrowind', [dial('rumors'), info('1', 'English')])
        self.tree.plugin('Morrowind',
                         {'0000_rumors.json': [dial('rumors'), info('1', 'Espanol')]})
        state = self.tree.replay()
        self.assertEqual(state.topics['rumors'].infos['1'].text, 'Espanol')
        self.assertEqual(state.topics['rumors'].survivors(), [])

    def test_a_deleted_info_is_gone_only_at_the_end_of_the_load(self) -> None:
        self.tree.master('Morrowind', [dial('rumors'), info('1'), info('2')])
        self.tree.plugin('Morrowind', {
            '0000_rumors.json': [dial('rumors'), info('1', deleted=True)]})
        state = self.tree.replay()
        self.assertEqual(sorted(state.topics['rumors'].infos), ['2'])

    def test_a_later_live_record_resurrects_a_deleted_info(self) -> None:
        self.tree.master('Morrowind', [dial('rumors'), info('1', 'English')])
        self.tree.plugin('Morrowind', {
            '0000_rumors.json': [dial('rumors'), info('1', deleted=True)]})
        self.tree.plugin('Tribunal', {
            '0000_rumors.json': [dial('rumors'), info('1', 'Resucitado')]})
        state = self.tree.replay()
        self.assertEqual(state.topics['rumors'].infos['1'].text, 'Resucitado')

    def test_a_deleted_dialogue_erases_the_topic_and_every_info(self) -> None:
        self.tree.master('Morrowind', [dial('rumors'), info('1'), info('2')])
        self.tree.plugin('Morrowind', {
            '0000_rumors.json': [dial('rumors'), info('1', 'Espanol')],
            '0001_rumors_delete.json': [dial('rumors', deleted=True)]})
        state = self.tree.replay()
        self.assertNotIn('rumors', state.topics)

    def test_a_plugin_after_the_deletion_recreates_the_topic_empty(self) -> None:
        self.tree.master('Morrowind', [dial('rumors'), info('1')])
        self.tree.plugin('Morrowind',
                         {'0000_rumors.json': [dial('rumors', deleted=True)]})
        self.tree.plugin('Tribunal',
                         {'0000_rumors.json': [dial('rumors'), info('9', 'Nuevo')]})
        state = self.tree.replay()
        self.assertEqual(sorted(state.topics['rumors'].infos), ['9'])
        self.assertEqual(state.topics['rumors'].survivors(), [])

    def test_an_info_after_a_deleted_dialogue_lands_in_the_previous_topic(self) -> None:
        """The latent engine bug: esmstore.cpp continues without re-pointing."""
        self.tree.master('Morrowind', [dial('keep'), info('1'), dial('drop'), info('2')])
        self.tree.plugin('Morrowind', {'0000_mixed.json': [
            dial('keep'), info('1', 'Espanol'),
            dial('drop', deleted=True), info('3', 'Perdido')]})
        state = self.tree.replay()
        self.assertNotIn('drop', state.topics)
        self.assertEqual(sorted(state.topics['keep'].infos), ['1', '3'])


class LineTests(TreeTest):
    """`line`: a Spanish line an English one still fires beside."""

    def duplicate_tree(self, spanish_id: str) -> None:
        self.tree.master('Morrowind', [
            dial('berserkers'), info('1', 'They are crazed Nords.'),
            info('2', 'Another line', speaker='reinhardt')])
        self.tree.plugin('Morrowind', {'0000_berserkers.json': [
            dial('berserkers'), info(spanish_id, 'Nordicos enloquecidos.')]})

    def test_an_invented_id_beside_a_surviving_english_info_is_a_line(self) -> None:
        self.duplicate_tree('900')
        code, errors = self.tree.check()
        self.assertEqual(code, 1)
        self.assertIn('dupes: 1 line, 0 topic, 0 stale (0 kept)', errors)
        self.assertIn('invented id, English 1 still fires here', errors)
        self.assertEqual([r['problem'] for r in self.tree.report()], ['line'])

    def test_the_mirror_catches_an_english_id_with_a_surviving_twin(self) -> None:
        self.duplicate_tree('1')  # overrides info 1; info 2 has another shape
        code, _errors = self.tree.check()
        self.assertEqual(code, 0)
        self.duplicate_tree('2')  # overrides info 2, but info 1 shares its shape
        code, errors = self.tree.check()
        self.assertEqual(code, 1)
        self.assertIn('English id, English 1 still fires here', errors)

    def test_a_different_firing_signature_is_new_content_not_a_line(self) -> None:
        self.tree.master('Morrowind', [dial('berserkers'), info('1', 'English')])
        self.tree.plugin('Morrowind', {'0000_berserkers.json': [
            dial('berserkers'), info('900', 'Solo en espanol', cell='Vivec')]})
        code, errors = self.tree.check()
        self.assertEqual(code, 0)
        self.assertIn('dupes: 0 line, 0 topic, 0 stale (0 kept)', errors)

    def test_deleting_the_english_twin_settles_it(self) -> None:
        self.duplicate_tree('900')
        directory = self.tree.root / 'Espanol - Morrowind' / '01_Dialogue'
        (directory / '0000_berserkers.json').write_text(json.dumps([
            dial('berserkers'), info('900', 'Nordicos enloquecidos.'),
            info('1', deleted=True)]), encoding='utf-8')
        code, _errors = self.tree.check()
        self.assertEqual(code, 0)

    def test_a_blank_voice_gate_record_is_not_a_line(self) -> None:
        self.tree.master('Morrowind', [
            dial('Hello', kind='Voice'), info('1', ''), info('2', '')])
        self.tree.plugin('Morrowind', {'0000_Hello.json': [
            dial('Hello', kind='Voice'), info('1', '')]})
        code, _errors = self.tree.check()
        self.assertEqual(code, 0)
        self.tree.plugin('Tribunal', {'0000_Hello.json': [
            dial('Hello', kind='Voice'), info('1', '', sound='vo/a.mp3')]})
        code, errors = self.tree.check()
        self.assertEqual(code, 0, errors)  # its twin is still blank


class TopicTests(TreeTest):
    """`topic`: the English original of a renamed topic is still live."""

    def renamed_tree(self) -> None:
        self.tree.master('Tribunal', [dial('rumors'), info('1', 'English')])
        self.tree.plugin('Tribunal', {'0000_rumores.json': [
            dial('rumores'), info('900', 'Espanol')]})
        self.tree.rows(('Tribunal', 'Topic', 'rumors', 'rumores'))

    def test_a_renamed_topic_whose_english_survives_is_reported(self) -> None:
        self.renamed_tree()
        code, errors = self.tree.check()
        self.assertEqual(code, 1)
        self.assertIn('dupes: 0 line, 1 topic, 0 stale (0 kept)', errors)
        self.assertIn('1 English infos survive', errors)
        self.assertEqual([r['id'] for r in self.tree.report()], ['rumores'])

    def test_deleting_the_english_topic_settles_it(self) -> None:
        self.renamed_tree()
        directory = self.tree.root / 'Espanol - Tribunal' / '01_Dialogue'
        (directory / '0001_rumors_delete.json').write_text(
            json.dumps([dial('rumors', deleted=True)]), encoding='utf-8')
        code, errors = self.tree.check()
        self.assertEqual(code, 0)
        self.assertIn('dupes: 0 line, 0 topic, 0 stale (0 kept)', errors)

    def test_a_row_with_one_side_empty_or_the_same_id_is_not_a_rename(self) -> None:
        self.tree.master('Tribunal', [dial('rumors'), info('1', 'English')])
        self.tree.plugin('Tribunal', {'0000_rumors.json': [dial('rumors')]})
        self.tree.rows(('Tribunal', 'Topic', 'rumors', 'rumors'),
                       ('Tribunal', 'Topic', 'ghost', ''))
        code, _errors = self.tree.check()
        self.assertEqual(code, 0)

    def test_only_topic_rows_of_the_registry_count(self) -> None:
        self.tree.master('Tribunal', [dial('Greeting 5', kind='Greeting'),
                                      info('1', 'English')])
        self.tree.plugin('Tribunal', {'0000_saludo.json': [
            dial('saludo', kind='Greeting'), info('900', 'Espanol')]})
        self.tree.rows(('Tribunal', 'Greeting', 'Greeting 5', 'saludo'))
        code, _errors = self.tree.check()
        self.assertEqual(code, 0)


class ExceptionTests(TreeTest):
    """dupes-keep.tsv: what it excuses and what it costs when it excuses nothing."""

    def setUp(self) -> None:
        super().setUp()
        self.tree.master('Tribunal', [dial('rumors'), info('1', 'English')])
        self.tree.plugin('Tribunal', {'0000_rumores.json': [
            dial('rumors'), info('900', 'Espanol'),
            dial('rumores'), info('901', 'Espanol')]})
        self.tree.rows(('Tribunal', 'Topic', 'rumors', 'rumores'))

    def test_a_row_excuses_its_own_finding_only(self) -> None:
        self.tree.exceptions('line\trumors\t900\tthe master ships it twice\n')
        code, errors = self.tree.check()
        self.assertEqual(code, 1)
        self.assertIn('dupes: 0 line, 1 topic, 0 stale (1 kept)', errors)

    def test_a_star_row_covers_every_spanish_partner_of_the_topic(self) -> None:
        self.tree.exceptions('topic\trumors\t*\tleft standing on purpose\n')
        code, errors = self.tree.check()
        self.assertEqual(code, 1)
        self.assertIn('dupes: 1 line, 0 topic, 0 stale (1 kept)', errors)

    def test_both_kinds_excused_passes(self) -> None:
        self.tree.exceptions('line\trumors\t900\tone\ntopic\trumors\t*\ttwo\n')
        code, errors = self.tree.check()
        self.assertEqual(code, 0)
        self.assertIn('dupes: 0 line, 0 topic, 0 stale (2 kept)', errors)

    def test_a_row_that_excuses_nothing_is_stale_and_fails(self) -> None:
        self.tree.exceptions('line\trumors\t900\tone\ntopic\trumors\t*\ttwo\n'
                             'line\tgone\t7\tnothing left to excuse\n')
        code, errors = self.tree.check()
        self.assertEqual(code, 1)
        self.assertIn('dupes: 0 line, 0 topic, 1 stale (2 kept)', errors)
        self.assertIn('dupes: stale dupes-keep.tsv:4 line gone 7 '
                      'nothing left to excuse', errors)
        self.assertEqual([r['problem'] for r in self.tree.report()], ['stale'])

    def test_a_row_without_a_note_or_with_an_unknown_kind_is_an_error(self) -> None:
        for bad in ('line\trumors\t900\t\n', 'other\trumors\t900\tnote\n',
                    'line\trumors\tnote\n'):
            self.tree.exceptions(bad)
            with patch('sys.stderr', new=io.StringIO()):
                code = dupes.main(['dupes.py', 'check',
                                   '--en', *self.tree.en, '--es', *self.tree.es,
                                   '--registry', str(self.tree.registry),
                                   '--keep', str(self.tree.keep),
                                   '--out', str(self.tree.out)])
            self.assertEqual(code, 2, bad)


class ReportTests(TreeTest):
    """`report`: the plugin x class table, for auditing."""

    def test_the_four_classes(self) -> None:
        self.tree.master('Morrowind', [
            dial('shared'), info('1', 'English one'), info('2', 'English two',
                                                           speaker='mage')])
        self.tree.plugin('Morrowind', {
            # b: an invented id beside a surviving English info of the shape
            '0000_shared.json': [dial('shared'), info('900', 'Duplicado')],
            # c: a topic the English does not have
            '0001_propio.json': [dial('propio'), info('901', 'Renombrado')],
        })
        self.tree.plugin('Correccion Quests', {
            # a: the English id is a DELETED stub of the same file and text
            '0000_shared.json': [dial('shared'), info('902', 'Corregido'),
                                 info('2', 'Corregido', deleted=True)],
            # d: new content in a topic the English has
            '0001_shared.json': [dial('shared'),
                                 info('903', 'Nuevo', cell='Vivec')],
        })
        with patch('sys.stdout', new=io.StringIO()) as out:
            code = dupes.report(self.tree.en, self.tree.es)
        self.assertEqual(code, 0)
        table = out.getvalue()
        self.assertIn('Espanol - Morrowind              a=    0 b=    1 '
                      'c=    1 d=    0 total=2', table)
        self.assertIn('Espanol - Correccion Quests      a=    1 b=    0 '
                      'c=    0 d=    1 total=2', table)
        self.assertIn('all                              a=    1 b=    1 '
                      'c=    1 d=    1', table)


if __name__ == '__main__':
    unittest.main()
