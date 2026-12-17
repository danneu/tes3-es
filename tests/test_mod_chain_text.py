"""The text checks of a mod layer on a mod layer read its whole ancestry
(plan/261126-1044/D2): the translation layer's alignment, pairs and
verdicts, every ancestor's topics, keep rows and lines.

Each test runs one check on `tr` or `fa` of tests/test_mod_chain.py#Chain,
where a mod parent has no aligned table and no tables of core's.
"""
from __future__ import annotations

import contextlib
import io
import json
from typing import Any
import unittest
from unittest import mock

import mod_fixture as fx
from fixture_layers import write
import test_mod_chain
from test_mod_chain import NEWS, td_source, tr_source
from tools.checks import player_sex, player_sex_review as review, player_sex_scan, said
from tools.checks import speaker_sex, twin_drift, typography
from tools.links import linkmap, phrase_forms

Record = dict[str, Any]

HEADER = 'type\tid\tfield\ten\tes\tmatch\ttopic\tlayer\tscope\ten_sources\tes_sources\n'


class ChainText(test_mod_chain.Chain):
    """The chain with core's aligned table, which the fixture leaves out."""

    def setUp(self) -> None:
        super().setUp()
        write(self.tree.aligned('core'), HEADER + ''.join(
            f'DialogueInfo\t{iid}\ttext\t{en}\t{es}\tid\trumores\tcore\tcore\t\t\n'
            for iid, en, es in (('A2', 'Rumor A.', 'Rumor A es.'),
                                ('b', 'Rumor B.', 'Rumor B es.'))))

    def test_said_keys_the_master_lines_by_the_translation_alignment(self) -> None:
        self.build('td', 'tr', 'fa')
        for layer in ('tr', 'fa'):
            with self.subTest(layer):
                self.assertEqual(said.run(self.tree, layer)[0], [])

    def test_learnable_reads_the_translation_alignment(self) -> None:
        self.build('td', 'tr')
        # The dialogue scan has already verified both English mods.
        with mock.patch.object(linkmap.markup, 'english_topics', side_effect=AssertionError):
            self.assertEqual(linkmap.mod_learnable('tr'), [])

    def test_a_line_that_drifts_from_a_mod_ancestors_line_is_a_twin_group(self) -> None:
        # TR's guard says TD's English line in other Spanish words.
        td = td_source()
        td[-1]['speaker_id'] = 'td_guard'
        self.put('td', td, [
            fx.own('Npc', 'td_guard', {'name': 'Guard'}, name='Guardia'),
            fx.own('DialogueInfo', 'n1', {'text': 'News.'}, text='Noticias.', _topic=NEWS)])
        tr = tr_source()
        tr[-1].update(text='News.', speaker_id='td_guard')
        self.put('tr', tr, [fx.own('DialogueInfo', 'n2', {'text': 'News.'}, text='Novedades.',
                                   _topic=NEWS)])
        write(self.tree.place('core', 'twins-sex-words'), '# masculine\tfeminine\tnote\n')
        self.build('td', 'tr')
        with contextlib.redirect_stderr(io.StringIO()):
            twin_drift.main(['twin_drift', '--layer', 'tr'])
        found = (self.tree.tmp('tr') / 'twin-drift.tsv').read_text(encoding='utf-8')
        self.assertIn('Noticias.', found)
        self.assertIn('Novedades.', found)
        # TD's keep row excuses the group, and is no stale row of TR's.
        write(self.tree.place('td', 'twins-keep'), '# kind\twho\ten\tvariants\tnote\n'
              'speaker\ttd_guard\tNews.\tNoticias. || Novedades.\tTD says it two ways.\n')
        with contextlib.redirect_stderr(io.StringIO()):
            code = twin_drift.main(['twin_drift', '--layer', 'tr'])
        self.assertEqual(code, 0)
        found = (self.tree.tmp('tr') / 'twin-drift.tsv').read_text(encoding='utf-8')
        self.assertNotIn('Novedades.', found)
        # The sex words are core's list, which a mod parent does not hold.
        write(self.tree.place('core', 'twins-sex-words'), '# masculine\tfeminine\tnote\n'
              'sacerdote\n')
        with self.assertRaisesRegex(ValueError, 'twins-sex-words.tsv:'):
            twin_drift.main(['twin_drift', '--layer', 'tr'])

    def test_player_sex_holds_the_translation_pairs_and_every_ancestors_topics(self) -> None:
        write(self.tree.place('core', 'player-sex-pairs'), '\n'.join(
            player_sex.HEAD + [f'{fx.PLUGIN_DIR}\tA2\t\tm\tf\taccepted\tSplit.']) + '\n')
        self.build('td', 'tr')
        table, index = player_sex.mod_pairs('tr')
        self.assertEqual([row.male_id for row in table.rows], ['A2'])
        self.assertLessEqual({'rumores', NEWS}, index.renamed)

    def test_a_line_keeps_the_verdict_of_the_ancestor_whose_text_it_keeps(self) -> None:
        # TR keeps core's text on A2 and TD's on n1, which it moves to a
        # class: each verdict is its owner's row, core's by its plugin
        # folder and TD's by its English mod.
        tr = tr_source()
        tr.append(fx.info('n1', '', 'News.', 'n2', speaker_class='Scout'))
        tr[-2]['prev_id'] = 'n1'
        tr[-1], tr[-2] = tr[-2], tr[-1]
        self.put('tr', tr, [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Más noticias.',
                   _topic=NEWS)])
        self.build('td', 'tr')

        def row(plugin: str, iid: str, topic: str, text: str) -> review.Row:
            return review.Row(plugin, iid, topic, 'Topic', review.review_hash(text, [], 'Topic'),
                              review.NONE, 'test', '', '', 'no address')
        review.write(str(self.tree.place('core', 'player-sex-reviewed')),
                     [row(fx.PLUGIN_DIR, 'A2', 'rumores', 'Rumor A es.')])
        review.write(str(self.tree.place('td', 'player-sex-reviewed')),
                     [row('TD.esm', 'n1', NEWS, 'Noticias.')])
        found = player_sex_scan.scan('tr', set())
        self.assertEqual(sorted(str(item.rec.get('id')) for item in found.unreviewed), ['n2'])

    def test_speaker_sex_names_each_parent_plugin_and_reads_every_ancestors_rows(self) -> None:
        # A mod ancestor's plugin is one of the parent's files beside the
        # translation plugins, and only the translation layer must keep the
        # rows. The load orders danmw-inspect reads are left out.
        write(self.tree.place('core', 'speaker-sex-keep'), '# id\ttopic\tspanish\tnote\n')
        self.build('td', 'tr')
        with mock.patch.object(speaker_sex, 'spanish_order', lambda *_args: []), \
                mock.patch.object(speaker_sex, 'locals_of', lambda _order: {}):
            found, _keep = speaker_sex.judged(self.tree, 'tr', None)
        self.assertEqual(found, [])
        # TD's row excuses a finding on its own line, which TR reaches.
        line = speaker_sex.Finding('TD (es).esp', 'n1', NEWS, ('cansado',), 'Estoy cansado.')
        other = speaker_sex.Finding('TR (es).esp', 'n2', NEWS, ('solo',), 'Estoy solo.')
        write(self.tree.place('td', 'speaker-sex-keep'), '# id\ttopic\tspanish\tnote\n'
              f'n1\t{NEWS}\tEstoy cansado.\tTD: he speaks of his brother.\n')
        with mock.patch.object(speaker_sex, 'mod_findings', lambda _layer: [line, other]):
            found, keep = speaker_sex.judged(self.tree, 'tr', None)
        self.assertEqual(found, [other])
        self.assertEqual(speaker_sex.report(found, keep)[1:], (1, 0))

    def test_a_phrase_row_may_name_a_mod_ancestors_topic(self) -> None:
        # Fa writes no dialogue: TD's topic is live through TD's and TR's
        # builds alone.
        write(self.tree.place('td', 'phrase-forms'),
              f'# phrase\ttopic\tnote\nnoticias\t{NEWS}\tTD.\n')
        self.build('td', 'tr', 'fa')
        problems, _stale = phrase_forms.mod_check('fa', phrase_forms.layer_rows('fa'))
        self.assertEqual(problems, [])

    def test_a_name_is_held_against_every_ancestors_texts(self) -> None:
        # Core's Npc spells the name; TR's own line spells it another way.
        write(self.tree.plugin_dirs('core')[0] / '02_Npc.json',
              json.dumps([fx.npc('bob', 'MacKay')]))
        self.put('tr', tr_source(), [
            fx.own('DialogueInfo', 'n2', {'text': 'More news.'}, text='Noticias de Mackay.',
                   _topic=NEWS)])
        self.build('td', 'tr')
        left, _stale, _kept = typography.check('tr')
        self.assertEqual([p.rule for p in left], ['name-form'])


def load_tests(loader: unittest.TestLoader, _tests: unittest.TestSuite,
               _pattern: str | None) -> unittest.TestSuite:
    """This file's tests alone, not the chain's own, which ChainText inherits."""
    return unittest.TestSuite(ChainText(name) for name in sorted(vars(ChainText))
                              if name.startswith('test_'))


if __name__ == '__main__':
    unittest.main()
