"""A mod layer's player-sex scan and verdict index (tools/checks/player_sex_scan.py#mod_scan,
tools/checks/player_sex.py#layer_index)."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

import mod_fixture as fx
from fixture_layers import write
from tools import layout
from tools.checks import player_sex, player_sex_review as review, player_sex_scan as scan
from tools.mods import generate

Record = dict[str, Any]
HEAD = '# ' + '\t'.join(review.COLUMNS) + '\n'


class ModScanTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        records = fx.source()
        records.append(fx.info('n1', 'k2', 'A new line.'))  # waits for its Spanish
        self.tree = fx.make(Path(temp.name), records=records, draft=True)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        made = generate.Generator(self.tree, 'ed').run()
        write(generate.built_json(self.tree, 'ed'), json.dumps(made.records))
        write(generate.placed_json(self.tree, 'ed'), json.dumps(made.placed))
        write(generate.refusal_report(self.tree, 'ed'),
              generate.report_text(fx.MOD, len(records) - 1, made.refused))
        write(generate.strings_report(self.tree, 'ed'), generate.strings_text(made.strings))

    def core_row(self, text: str) -> None:
        """Core's verdicts: k2's on `text`, and the rumors lines' on theirs."""
        rows = [('k2', 'kept', text), ('A2', 'rumores', 'Rumor A es.'),
                ('b', 'rumores', 'Rumor B es.')]
        write(self.tree.place('core', 'player-sex-reviewed'), HEAD + ''.join(
            f'{fx.PLUGIN_DIR}\t{iid}\t{topic}\tTopic\t{review.review_hash(said, [])}\tnone'
            '\tsweep\t\t\t\n' for iid, topic, said in rows))

    def test_a_line_with_cores_text_keeps_cores_verdict(self) -> None:
        self.core_row('Dos.')
        found = scan.scan('ed', set())
        self.assertEqual(found.classes[scan.NONE], 3)
        self.assertEqual(found.unreviewed, [])

    def test_a_core_verdict_for_another_text_leaves_the_line_unreviewed(self) -> None:
        self.core_row('Dos, antes.')
        found = scan.scan('ed', set())
        self.assertEqual([u.rec['id'] for u in found.unreviewed], ['k2'])

    def test_the_layers_own_row_judges_and_one_naming_no_line_is_stale(self) -> None:
        self.core_row('Dos, antes.')
        write(self.tree.place('ed', 'player-sex-reviewed'),
              HEAD + f'{fx.MOD}\tk2\tkept\tTopic\t{review.review_hash("Dos.", [])}\tnone'
              '\tsweep\t\t\t\n'
              f'{fx.MOD}\tgone\tkept\tTopic\tx\tnone\tsweep\t\t\t\n')
        found = scan.scan('ed', set())
        self.assertEqual((found.classes[scan.NONE], found.unreviewed), (3, []))
        self.assertEqual([row.id for row in found.stale_reviewed], ['gone'])

    def test_the_review_index_holds_the_lines_that_wait_for_spanish(self) -> None:
        index = player_sex.layer_index('ed')
        self.assertEqual(index.plugins, [fx.MOD])
        self.assertEqual(len(index.find(fx.MOD, 'n1', 'kept')), 1)
        self.assertEqual(len(index.find(fx.MOD, 'k2', 'kept')), 1)


if __name__ == '__main__':
    unittest.main()


class ModTwinsTests(unittest.TestCase):
    """tools/checks/twin_drift.py#mod_main: one speaker saying one English
    line two ways, once the plugin loads."""

    def make(self, spanish: str) -> layout.Tree:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        records = fx.source()
        records[8]['speaker_id'] = 'bob'
        records.append(fx.info('n1', 'k2', 'Kept two.', speaker_id='bob'))
        store = [fx.header_own(records), fx.own('DialogueInfo', 'n1', {'text': 'Kept two.'},
                                                text=spanish, _topic='kept')]
        tree = fx.make(Path(temp.name), records=records, store=store, draft=True)
        override = layout.override(tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        write(tree.place('core', 'twins-sex-words'), '# masculine\tfeminine\tnote\n')
        write(tree.aligned('core'), 'type\tid\tfield\ten\tes\tmatch\ttopic\n' + ''.join(
            f'DialogueInfo\t{iid}\ttext\t{en}\t{es}\tid\t{topic}\n' for iid, en, es, topic in (
                ('k1', 'Kept one.', 'Uno.', 'kept'), ('k2', 'Kept two.', 'Dos.', 'kept'),
                ('A2', 'Rumor A.', 'Rumor A es.', 'rumores'))))
        made = generate.Generator(tree, 'ed').run()
        write(generate.built_json(tree, 'ed'), json.dumps(made.records))
        write(generate.placed_json(tree, 'ed'), json.dumps(made.placed))
        write(generate.refusal_report(tree, 'ed'),
              generate.report_text(fx.MOD, len(records) - 1, made.refused))
        write(generate.strings_report(tree, 'ed'), generate.strings_text(made.strings))
        return tree

    def run_twins(self) -> str:
        import contextlib
        import io
        from tools.checks import twin_drift
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            twin_drift.main(['twin_drift', '--layer', 'ed'])
        return err.getvalue()

    def test_a_new_line_that_words_a_twin_otherwise_is_a_group(self) -> None:
        self.make('Dos, otra vez.')
        self.assertIn('twin-drift: 1 groups, 2 records', self.run_twins())

    def test_the_same_wording_is_no_group(self) -> None:
        self.make('Dos.')
        self.assertIn('twin-drift: 0 groups, 0 records', self.run_twins())
