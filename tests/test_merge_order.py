"""The merge-order check (tools/checks/merge_order.py, plan/261104-2045/PO5):
our merged dialogue order against danmw-inspect's, over real plugin files."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import fixture_esp as esp
import mod_fixture as fx
from fixture_layers import write
from tools import layout
from tools.checks import cache, inspector, merge_order
from tools.mods import generate, merge
from tools.tree import split

HAVE_TOOL = shutil.which(inspector.PROGRAM) is not None


@unittest.skipUnless(HAVE_TOOL, 'danmw-inspect is not on PATH (nix develop)')
class MergeOrderTests(unittest.TestCase):
    """A draft mod that moves `c` to the front of `rumors`, adds `n` (which
    it refuses: no Spanish), deletes `k1` and changes `k2`; core also keeps
    a topic `otro` no plugin of the mod touches."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        records = fx.source()
        records[7:7] = [fx.info('c', '', 'Rumor C.', 'a'),
                        fx.info('n', 'c', 'A brand new rumor.', 'a')]
        records.insert(-1, fx.info('k1', '', 'Kept one.', 'k2', flags='DELETED'))
        core = fx.core()
        core['04_Dialogue/0003_otro.json'] = [
            fx.topic('otro'), fx.info('o1', '', 'Uno.', 'o2'), fx.info('o2', 'o1', 'Dos.')]
        # Core inserts the live line `m3` between the master's `m1` and `m2`.
        core['04_Dialogue/0004_more.json'] = [
            fx.topic('more'), fx.info('m1', '', 'Uno.', 'm3'), fx.info('m3', 'm1', 'Tres.', 'm2'),
            fx.info('m2', 'm3', 'Dos.')]
        self.tree = fx.make(self.root, records=records, core_files=core, draft=True)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        english = fx.english() + [fx.topic('otro'), fx.info('o1', '', 'One.', 'o2'),
                                  fx.info('o2', 'o1', 'Two.'),
                                  fx.topic('more'), fx.info('m1', '', 'One.', 'm2'),
                                  fx.info('m2', 'm1', 'Two.')]
        write(self.tree.english(fx.MASTER), json.dumps(english))
        made = generate.Generator(self.tree, 'ed').run()
        self.built = made.records
        # The refused line is placed, but no plugin holds it.
        self.assertIn('n', [r.get('id') for r in made.placed])
        self.assertNotIn('n', [r.get('id') for r in self.built])
        write(generate.built_json(self.tree, 'ed'), json.dumps(self.built, ensure_ascii=False))
        write(generate.placed_json(self.tree, 'ed'), json.dumps(made.placed, ensure_ascii=False))
        data = self.root / 'data'
        env = patch.dict(os.environ, {'MW_DATA': str(data)})
        env.start()
        self.addCleanup(env.stop)
        esp.plugin(data / f'{fx.MASTER}.esm', [], esp.dialogue(english))
        joined = self.tree.tmp('core') / f'{fx.PLUGIN_DIR}.json'
        split.join(str(self.tree.plugin_dirs('core')[0]), str(joined))
        esp.plugin(self.tree.out('core') / f'{fx.PLUGIN_DIR}.esp', [f'{fx.MASTER}.esm'],
                   esp.dialogue(json.loads(joined.read_text(encoding='utf-8'))))
        # The English mod as a plugin file, and the plugin on it as the
        # build ships it, each line twice (plan/261111-1152/PO2).
        fx.plugin_source(self.tree, 'ed', esp.dialogue(records))
        shipped = fx.write_shipped(self.tree, 'ed', self.built)
        self.assertEqual(sum(1 for r in shipped if r.get('type') == 'DialogueInfo'),
                         2 * sum(1 for r in self.built if r.get('type') == 'DialogueInfo'))
        esp.plugin(self.tree.out('ed') / fx.OVERLAY,
                   [f'{fx.MASTER}.esm', f'{fx.PLUGIN_DIR}.esp', fx.MOD], esp.dialogue(shipped))

    def test_our_merge_and_openmws_agree_on_every_topic_of_both_builds(self) -> None:
        for name in ('core', 'ed'):
            with self.subTest(build=name):
                found, topics = merge_order.check(self.tree, name)
                self.assertEqual(found, [])
                self.assertGreaterEqual(topics, 3)
        # The mod's build moved `c` first, deleted `k1` and holds no `n`;
        # `a2`'s prev_id names the refused `n`, which no plugin holds, so
        # it goes last and `b` after it. `otro`, which it does not touch,
        # keeps core's order.
        state = merge.load(merge_order.files(self.tree, 'ed'))
        orders = merge_order.ours(state)
        self.assertEqual(orders['rumores'][1], ['c', 'a2', 'b'])
        self.assertEqual(orders['kept'][1], ['k2'])
        self.assertEqual(orders['otro'][1], ['o1', 'o2'])

    def test_a_break_in_our_order_fails_naming_the_topic_and_line(self) -> None:
        def in_place(order: merge.InfoOrder, rec: merge.Record, file: str) -> None:
            # A broken merge: a known line stays where it is, whatever its
            # prev_id, so the first copy of a line moves nothing.
            key = merge.fold(rec.get('id'))
            known = key in order.lines
            order.lines[key] = merge.Line(rec, file, merge.deleted(rec))
            if not known:
                order._link_before(key, None)
        with patch.object(merge.InfoOrder, 'insert', in_place):
            found, _topics = merge_order.check(self.tree, 'ed')
        self.assertIn('ed: topic rumores: line 1: ours a2, OpenMW c', found)

    def test_a_line_inserted_into_a_topic_sits_where_openmw_puts_it(self) -> None:
        found, _topics = merge_order.check(self.tree, 'core')
        self.assertEqual(found, [])
        orders = merge_order.ours(merge.load(merge_order.files(self.tree, 'core')))
        self.assertEqual(orders['more'][1], ['m1', 'm3', 'm2'])

        def in_place(order: merge.InfoOrder, rec: merge.Record, file: str) -> None:
            # A broken merge that ignores prev_id: a known line stays where
            # it was, a new one goes last.
            key = merge.fold(rec.get('id'))
            known = key in order.lines
            order.lines[key] = merge.Line(rec, file, merge.deleted(rec))
            if not known:
                order._link_before(key, None)
        with patch.object(merge.InfoOrder, 'insert', in_place):
            found, _topics = merge_order.check(self.tree, 'core')
        self.assertEqual(found, ['core: topic more: line 2: ours m2, OpenMW m3'])

    def test_the_errata_is_its_own_build_over_the_whole_set(self) -> None:
        # Core's errata moves core's `o2` before `o1`; it loads right after
        # core's plugins, before the mod's (plan/261111-1730/D2).
        write(self.tree.place('core', 'errata'), '')
        stem = self.tree.errata_plugin('core')
        errata = [fx.header([[f'{fx.MASTER}.esm', 0], [f'{fx.PLUGIN_DIR}.esp', 0]]),
                  fx.topic('otro'), fx.info('o2', '', 'Dos.', 'o1')]
        write(self.tree.tmp('core') / f'{stem}.json', json.dumps(errata))
        esp.plugin(self.tree.out('core') / f'{stem}.esp',
                   [f'{fx.MASTER}.esm', f'{fx.PLUGIN_DIR}.esp'], esp.dialogue(errata))
        self.assertEqual([name for name, _order in merge_order.builds(
            self.tree, 'core', os.environ['MW_DATA'])], ['core', 'errata'])
        found, _topics = merge_order.check(self.tree, 'core')
        self.assertEqual(found, [])
        state = merge.load(merge_order.errata_files(self.tree, 'core'))
        self.assertEqual(merge_order.ours(state)['otro'][1], ['o2', 'o1'])
        # The errata's order is judged: a broken merge of it fails.
        def last(order: merge.InfoOrder, rec: merge.Record, file: str) -> None:
            key = merge.fold(rec.get('id'))
            if key in order.lines:
                order._unlink(key)
            order.lines[key] = merge.Line(rec, file, merge.deleted(rec))
            order._link_before(key, None)
        with patch.object(merge.InfoOrder, 'insert', last):
            found, _topics = merge_order.check(self.tree, 'core')
        self.assertIn('errata: topic otro: line 1: ours o1, OpenMW o2', found)

    def test_a_topic_one_side_lacks_is_a_difference(self) -> None:
        mine = {'a': ('A', ['1']), 'b': ('B', [])}
        engine = {'a': ('A', ['1', '2']), 'c': ('C', [])}
        self.assertEqual(merge_order.differences('x', mine, engine), [
            'x: topic A: line 2: ours (end), OpenMW 2', 'x: topic B: ours only',
            "x: topic C: OpenMW's only"])


class DeclaredInputTests(unittest.TestCase):
    def test_the_build_handed_to_the_tool_is_keyed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve() / 'slot'
            layout.write_layer(root, 'core', None, ['M'], [('M (es)', 'M')])
            data = root.parent / 'data'
            write(data / 'M.esm', 'm')
            built = write(root / 'out/core/M (es).esp', 'es')
            env = {'PATH': os.environ.get('PATH', ''), 'MW_DATA': str(data)}
            command = ['python3', '-m', 'tools.checks.merge_order', '--layer', 'core']
            self.assertIn(inspector.PROGRAM, cache.SPAWNS['merge-order'])
            before = cache.declared('merge-order', root, env, command)
            self.assertEqual([[p for p, _d in order] for order in before['danmw-inspect']],
                             [[str(data / 'M.esm'), str(built.relative_to(root))]])
            write(built, 'changed')
            self.assertNotEqual(cache.declared('merge-order', root, env, command), before)


if __name__ == '__main__':
    unittest.main()
