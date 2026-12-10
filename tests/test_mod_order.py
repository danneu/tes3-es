"""Plan D7, G8 and I6 of docs/plans/20261023-pfp-replacement-layer.md:
mod layers declare their order, and a layer that loads after another is
replayed after it."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

import mod_fixture as fx
from fixture_layers import Declared, write
from tools import layout
from tools.checks import load_order, runner
from tools.mods import generate

Record = dict[str, Any]
TWO = 'Two.esp'


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def make(self, after: list[str], **ed: Any) -> layout.Tree:
        """`ed` and `ed2`, which both change the line k2; `ed2` loads after
        the layers `after` names. `ed` is the fixture's own mod layer, made
        with the arguments `ed` (tests/mod_fixture.py#make)."""
        tree = fx.make(self.root, extra=[Declared('ed2', parent='core', mod=TWO, after=after)],
                       **ed)
        override = layout.override(tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        records = [fx.header([[f'{fx.MASTER}.esm', 100]], description=''), fx.topic('kept'),
                   fx.info('k2', 'k1', 'Kept two.', speaker_class='Smith')]
        fx.write_source(tree, 'ed2', records)
        fx.write_store(tree, 'ed2', [])
        self.tree = tree
        return tree

    def build(self, layer: str) -> list[Record]:
        built = generate.Generator(self.tree, layer).run().records
        write(generate.built_json(self.tree, layer), json.dumps(built, ensure_ascii=False))
        return built


class OrderTests(Fixture):
    def test_after_puts_a_layer_after_the_ones_it_names(self) -> None:
        self.make(after=[])
        self.assertEqual([item.id for item in self.tree.mods()], ['ed', 'ed2'])
        self.assertEqual(self.tree.loads_after('ed2'), [])
        tree = fx.make(Path(tempfile.mkdtemp(dir=self.root)),
                       extra=[Declared('aa', parent='core', mod=TWO)])
        self.assertEqual([item.id for item in tree.mods()], ['aa', 'ed'])
        layout.write_layer(tree.root, 'aa', 'core', [], [], mod=TWO, after=['ed'])
        tree = layout.Tree(tree.root)
        self.assertEqual([item.id for item in tree.mods()], ['ed', 'aa'])
        self.assertEqual([item.id for item in tree.loads_after('aa')], ['ed'])

    def test_after_must_name_a_mod_layer_of_the_same_parent(self) -> None:
        self.make(after=[])
        layout.write_layer(self.root, 'ed2', 'core', [], [], mod=TWO, after=['core'])
        with self.assertRaises(layout.LayoutError):
            layout.Tree(self.root)

    def test_a_later_layer_waits_for_the_earlier_build(self) -> None:
        self.make(after=['ed'])
        active = runner.commands_for('core')
        self.assertIn('ed:build', runner.after_of('ed2:load-order', active))
        self.assertIn('ed:build', runner.after_of('ed2:layer-clash', active))
        self.assertNotIn('ed:build', runner.after_of('ed2:spell', active))
        self.assertEqual([name for name in runner.commands_for('ed2') if name.startswith('ed:')],
                         ['ed:mod-source', 'ed:build'])


    def test_a_layer_s_run_builds_every_layer_before_it_its_clash_check_reads(self) -> None:
        # plan/261126-1044/D14: `ed2` loads after nothing, but `ed` comes
        # before it in the installed order, so its clash check reads `ed`.
        self.make(after=[])
        self.assertEqual([name for name in runner.commands_for('ed2') if name.startswith('ed:')],
                         ['ed:mod-source', 'ed:build'])
        self.assertEqual([name for name in runner.commands_for('ed') if name.startswith('ed2:')],
                         [])


class CombinedTests(Fixture):
    def test_the_later_layer_wins_the_record_both_emit(self) -> None:
        self.make(after=['ed'])
        self.build('ed')
        self.build('ed2')
        self.assertEqual(load_order.combined(self.tree, 'ed'), [])
        self.assertEqual(load_order.combined(self.tree, 'ed2'), [])
        self.assertEqual(load_order.problems(self.tree, 'ed2')[0], [])

    def test_a_restated_line_may_stand_before_an_earlier_layers_new_line(self) -> None:
        # `ed` puts a new line after k1; `ed2` restates k2, whose prev_id
        # is k1 too, so its plugin sets k2 right after k1.
        records = [fx.header([[f'{fx.MASTER}.esm', 100]], description='A mod.'),
                   fx.topic('kept'), fx.info('kn', 'k1', 'Kept new.', 'k2')]
        self.make(after=['ed'], records=records, store=[fx.header_own(records), fx.own(
            'DialogueInfo', 'kn', {'text': 'Kept new.'}, text='Nuevo.', _topic='kept')])
        self.build('ed')
        self.build('ed2')
        self.assertEqual(load_order.problems(self.tree, 'ed')[0], [])  # alone: k1, kn, k2
        self.assertEqual(load_order.combined(self.tree, 'ed2'), [])

    def test_a_later_layer_s_lines_follow_a_line_an_earlier_one_moved(self) -> None:
        # TOOL-0785: `ed` moves k1 after k2, as PfP moves a vanilla
        # greeting; `ed2` puts n after k1 and m after k2, as TD puts its
        # lines. In English the order is k2, m, k1, n, so ed2's lines hold
        # m before n, though against core alone n comes first.
        records = [fx.header([[f'{fx.MASTER}.esm', 100]], description='A mod.'),
                   fx.topic('kept'), fx.info('k1', 'k2', 'Kept one.')]
        self.make(after=['ed'], records=records)
        two = [fx.header([[f'{fx.MASTER}.esm', 100]], description='Two.'), fx.topic('kept'),
               fx.info('n', 'k1', 'New one.'), fx.info('m', 'k2', 'New two.')]
        fx.write_source(self.tree, 'ed2', two)
        fx.write_store(self.tree, 'ed2', [
            fx.header_own(two),
            fx.own('DialogueInfo', 'n', {'text': 'New one.'}, text='Nuevo uno.', _topic='kept'),
            fx.own('DialogueInfo', 'm', {'text': 'New two.'}, text='Nuevo dos.', _topic='kept')])
        self.build('ed')
        self.build('ed2')
        self.assertEqual(load_order.combined(self.tree, 'ed2'), [])
        # An ed2 plugin that kept core's order instead is caught.
        built = self.build('ed2')
        lines = {r.get('id'): r for r in built if r.get('type') == 'DialogueInfo'}
        swapped = [dict(lines['m'], prev_id='n') if r is lines['m'] else r for r in built]
        write(generate.built_json(self.tree, 'ed2'), json.dumps(swapped))
        found = load_order.combined(self.tree, 'ed2')
        self.assertIn("core + ed + ed2: the topic 'kept' does not hold the English order of "
                      "ed2's lines: n at 0, m at 1", found)

    def test_a_record_the_later_plugin_lacks_is_reported(self) -> None:
        self.make(after=['ed'])
        self.build('ed')
        built = self.build('ed2')
        write(generate.built_json(self.tree, 'ed2'),
              json.dumps([r for r in built if r.get('id') != 'k2']))
        found = load_order.combined(self.tree, 'ed2')
        # The replay of every place: Two.esp after Mod (es).esp keeps its k2.
        changed = 'DialogueInfo:kept:k2 is live from Two.esp with other values'
        self.assertEqual(found, [
            'core + ed + ed2: DialogueInfo:kept:k2 is live from '
            f'{fx.OVERLAY}, not {layout.overlay_name(TWO)}',
            f'core + ed + ed2: Mod.ESP after M.esm, Two.esp after {fx.OVERLAY}: {changed}',
            f'core + ed + ed2: Mod.ESP after M (es).esp, Two.esp after {fx.OVERLAY}: {changed}'])


if __name__ == '__main__':
    unittest.main()
