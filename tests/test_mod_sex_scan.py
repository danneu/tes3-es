"""A mod layer's player-sex scan and verdict index (tools/checks/player_sex_scan.py#mod_scan,
tools/checks/player_sex.py#layer_index)."""
from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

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
            f'{fx.PLUGIN_DIR}\t{iid}\t{topic}\tTopic\t{review.review_hash(said, [], "Topic")}\tnone'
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
              HEAD + f'{fx.MOD}\tk2\tkept\tTopic\t{review.review_hash("Dos.", [], "Topic")}\tnone'
              '\tsweep\t\t\t\n'
              f'{fx.MOD}\tgone\tkept\tTopic\tx\tnone\tsweep\t\t\t\n')
        found = scan.scan('ed', set())
        self.assertEqual((found.classes[scan.NONE], found.unreviewed), (3, []))
        self.assertEqual([row.id for row in found.stale_reviewed], ['gone'])

    def donor(self, *rows: tuple[str, str, str], back: str = '') -> None:
        """Make `gv` a donor of `ed`, with `rows` (id, said, verdict) on
        lines of `kept` in its table, and `ed` the row `back` text of k2."""
        layout.write_layer(self.tree.root, 'gv', 'core', [], [], mod='Giver.esp')
        layout.write_layer(self.tree.root, 'ed', 'core', [], [], mod=fx.MOD, draft=True,
                           donors=['gv'])
        self.tree = layout.Tree(self.tree.root)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        write(self.tree.place('gv', 'player-sex-reviewed'), HEAD + ''.join(
            self.row('Giver.esp', *row) for row in rows))
        write(self.tree.place('ed', 'player-sex-reviewed'), HEAD + back)

    def row(self, plugin: str, iid: str, said: str, verdict: str, note: str = '') -> str:
        words = {'twin': 'listo\tadjective', 'none': '\t',
                 'full-slots': 'listo\tadjective'}[verdict]
        return (f'{plugin}\t{iid}\tkept\tTopic\t{review.review_hash(said, [], "Topic")}\t{verdict}'
                f'\tsweep\t{words}\t{note or ("why" if verdict != "none" else "")}\n')

    def test_a_donor_layers_verdict_judges_the_same_line_with_the_same_text(self) -> None:
        self.core_row('Dos, antes.')
        self.donor(('k2', 'Dos.', 'none'))
        self.assertEqual(scan.scan('ed', set()).unreviewed, [])
        # Another text, another line and a ruling on the donor's own slots
        # judge nothing here.
        for rows in ([('k2', 'Dos, ayer.', 'none')], [('k1', 'Dos.', 'none')],
                     [('k2', 'Dos.', 'full-slots')]):
            with self.subTest(rows=rows):
                self.donor(*rows)
                self.assertEqual([u.rec['id'] for u in scan.scan('ed', set()).unreviewed], ['k2'])

    def test_an_own_row_wins_and_one_that_repeats_the_donors_is_refused_and_pruned(self) -> None:
        self.core_row('Dos, antes.')
        table = self.tree.place('ed', 'player-sex-reviewed')
        for kept in (self.row(fx.MOD, 'k2', 'Dos.', 'twin'),
                     # Its note can clear a doubt the donor's bare row leaves.
                     self.row(fx.MOD, 'k2', 'Dos.', 'none', 'no word names the player')):
            with self.subTest(kept=kept):
                self.donor(('k2', 'Dos.', 'none'), back=kept)
                found = scan.scan('ed', set())
                self.assertEqual((found.repeated, found.unreviewed), ([], []))
                self.assertEqual(generate.prune(self.tree, 'ed').verdicts, [])
        self.donor(('k2', 'Dos.', 'none'), back=self.row(fx.MOD, 'k2', 'Dos.', 'none'))
        self.assertEqual([(own.id, given.plugin) for own, given in
                          scan.scan('ed', set()).repeated], [('k2', 'Giver.esp')])
        self.assertEqual(generate.prune(self.tree, 'ed').verdicts, ['k2 (kept)'])
        self.assertEqual(review.read(str(table)).rows, [])
        found = scan.scan('ed', set())
        self.assertEqual((found.repeated, found.unreviewed), ([], []))

    def test_the_review_index_holds_the_lines_that_wait_for_spanish(self) -> None:
        index = player_sex.layer_index('ed')
        self.assertEqual(index.plugins, [fx.MOD])
        self.assertEqual(len(index.find(fx.MOD, 'n1', 'kept')), 1)
        self.assertEqual(len(index.find(fx.MOD, 'k2', 'kept')), 1)


class StoreCase(unittest.TestCase):
    """A mod layer with a line waiting for its Spanish and Choice labels,
    core's verdicts, and a build of its store."""

    LABELS = {'Yes, I am ready.': 'Sí, estoy en camino.', 'No.': 'No.'}

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.records = fx.source()
        self.records.append(fx.info('n1', 'k2', 'A new line.', script_text='Choice '
                                    + ' '.join(f'"{en}" {n}' for n, en in enumerate(self.LABELS))))
        self.tree = fx.make(self.root, records=self.records, draft=True)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        write(self.tree.place('core', 'player-sex-reviewed'), HEAD + ''.join(
            f'{fx.PLUGIN_DIR}\t{iid}\t{topic}\tTopic\t{review.review_hash(said, [], "Topic")}\tnone'
            '\tsweep\t\t\t\n' for iid, topic, said in (
                ('k2', 'kept', 'Dos.'), ('A2', 'rumores', 'Rumor A es.'),
                ('b', 'rumores', 'Rumor B es.'))))
        write(self.tree.place('ed', 'player-sex-reviewed'), HEAD)
        self.rebuild(self.tree, ['ed'])

    def rebuild(self, _tree: layout.Tree, layers: list[str], *_: Any, **__: Any) -> list[str]:
        """What tools/voice/rebuild.py#rebuild leaves: the build of the store."""
        made = generate.Generator(self.tree, 'ed').run()
        write(generate.built_json(self.tree, 'ed'), json.dumps(made.records))
        write(generate.placed_json(self.tree, 'ed'), json.dumps(made.placed))
        write(generate.refusal_report(self.tree, 'ed'),
              generate.report_text(fx.MOD, len(self.records) - 1, made.refused))
        write(generate.strings_report(self.tree, 'ed'), generate.strings_text(made.strings))
        return layers

    def apply(self, labels: dict[str, str] | None = None) -> None:
        """What `batch apply` writes of the run, with no rebuild."""
        fx.write_store(self.tree, 'ed', [
            fx.header_own(self.records),
            fx.own('DialogueInfo', 'n1', {'text': 'A new line.'},
                   text='Una línea nueva.', _topic='kept',
                   literals={'script_text': labels or self.LABELS})])


class RunVerdictTests(StoreCase):
    """A run's verdicts on a mod layer's lines (`player_sex_review run`):
    the batches are in the store, and the build is older than they are."""

    def run_verdicts(self, *extra: str) -> int:
        entry = dict(id='n1', topic='kept', edits={'text': 'Una línea nueva.'},
                     player_sex={'verdict': 'none'})
        write(self.root / 'run.json', json.dumps([entry]))
        with mock.patch('tools.voice.rebuild.rebuild', side_effect=self.rebuild) as built, \
                contextlib.redirect_stdout(io.StringIO()):
            code = review.main(['run', '--file', str(self.root / 'run.json'), '--source', 'r',
                                '--layer', 'ed', *extra])
        self.built = built.call_count
        return code

    def unreviewed(self) -> list[str]:
        return [str(u.rec['id']) for u in scan.scan('ed', set()).unreviewed]

    def test_a_run_s_verdict_holds_once_its_labels_are_built(self) -> None:
        # Regression: `run` hashed the labels of the build made before the
        # apply, the English ones, so the next build left the row stale.
        self.apply()
        self.assertEqual(self.run_verdicts(), 0)
        self.rebuild(self.tree, ['ed'])
        self.assertEqual(self.unreviewed(), [])
        rows = review.read(str(self.tree.place('ed', 'player-sex-reviewed'))).rows
        self.assertEqual([(r.id, r.hash) for r in rows], [
            ('n1', review.review_hash('Una línea nueva.', list(self.LABELS.values()), 'Topic'))])

    def test_a_line_the_build_gives_another_text_takes_no_verdict(self) -> None:
        self.assertEqual(self.run_verdicts(), 0)    # nothing was applied
        self.assertEqual(review.read(str(self.tree.place('ed', 'player-sex-reviewed'))).rows, [])

    def test_a_dry_run_builds_nothing(self) -> None:
        self.assertEqual(self.run_verdicts('--dry-run'), 0)
        self.assertEqual(self.built, 0)


class StaleBuildTests(StoreCase):
    """A one-off verdict and the scan on a mod layer whose store is newer
    than its build (`player_sex_review.current_build`)."""

    def setUp(self) -> None:
        super().setUp()
        self.dirty = False
        self.built = 0
        for name, fake in (('stale', self.fake_stale), ('rebuild', self.fake_rebuild)):
            patch = mock.patch(f'tools.voice.rebuild.{name}', side_effect=fake)
            patch.start()
            self.addCleanup(patch.stop)

    def fake_stale(self, _tree: layout.Tree, layers: list[str]) -> list[str]:
        return list(layers) if self.dirty else []

    def fake_rebuild(self, tree: layout.Tree, layers: list[str], *a: Any, **k: Any) -> list[str]:
        self.built += 1
        self.dirty = False
        return self.rebuild(tree, layers)

    def edit(self) -> None:
        """An edit to the store, with no `just build`."""
        self.apply()
        self.dirty = True

    def judge(self) -> int:
        with contextlib.redirect_stdout(io.StringIO()):
            return review.main(['none', '--ids', 'n1@kept', '--source', 'editor',
                                '--note', 'No player.', '--layer', 'ed'])

    def scan_main(self) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            scan.main(['--layer', 'ed', '--out', str(self.root / 'c.tsv')])
        return out.getvalue()

    def test_a_verdict_after_an_edit_is_hashed_on_the_edit(self) -> None:
        # Regression: `none` hashed the line of the build made before the
        # edit, so the scan, on the next build, found it unreviewed again.
        self.edit()
        self.assertEqual(self.judge(), 0)
        self.assertEqual(self.built, 1)
        rows = review.read(str(self.tree.place('ed', 'player-sex-reviewed'))).rows
        self.assertEqual([(r.id, r.hash) for r in rows], [
            ('n1', review.review_hash('Una línea nueva.', list(self.LABELS.values()), 'Topic'))])
        self.assertIn('player-sex-scan: 0 unreviewed lines', self.scan_main())

    def test_the_scan_reads_an_edit_made_after_the_verdict(self) -> None:
        self.edit()
        self.judge()
        self.apply({**self.LABELS, 'No.': 'No, gracias.'})
        self.dirty = True
        said = self.scan_main()
        self.assertEqual(self.built, 2)
        self.assertIn('player-sex-scan: unreviewed', said)
        self.assertIn('|n1|kept', said)

    def test_a_current_build_is_not_rebuilt(self) -> None:
        self.judge()
        self.scan_main()
        self.assertEqual(self.built, 0)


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
        said = self.run_twins()
        self.assertIn('twin-drift: 0 groups, 0 records', said)
        self.assertIn('twin-drift journals: 0 groups, 0 records', said)   # TOOL-0733
        self.assertIn('twin-drift books: 0 groups, 0 records', said)   # TOOL-0758
