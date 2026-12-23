"""plan/261113-1846/D5, I5, PO4: a mod layer leaves to a later layer of its
set the records that layer's English mod writes too (tools/mods/shadow.py)."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import mod_fixture as fx
from fixture_layers import Declared, write
from tools import layout
from tools.build import errata
from tools.checks import layer_clash, load_order, mod_coverage, runner
from tools.mods import generate, shadow, source as mod_source

Record = dict[str, Any]
LATER = 'Later.esp'


def ids(records: list[Record]) -> list[str]:
    return [str(rec.get('id', rec.get('name', rec['type']))) for rec in records]


class KeptTests(unittest.TestCase):
    """`shadow.kept` on bare record lists."""

    def test_a_flat_record_goes_and_the_header_and_the_world_stay(self) -> None:
        world = [fx.interior('Hall', []), fx.path_grid('Hall', (0, 0)), fx.land((1, 1))]
        mine = [fx.header([]), fx.npc('Bob', 'Bob'), fx.npc('ann', 'Ann'), *world]
        later = [fx.header([]), fx.npc('bob', 'Robert'), dict(fx.npc('ANN', ''), flags='DELETED'),
                 fx.script('ann'), *world]
        self.assertEqual(shadow.kept(mine, later), [mine[0], *world])
        # A script of the same id is another record.
        self.assertEqual(shadow.kept(mine, [fx.script('bob')]), mine)

    def test_a_topic_stays_only_while_a_line_of_it_does(self) -> None:
        mine = [fx.topic('both'), fx.info('a', '', 'A.'), fx.info('b', 'a', 'B.'),
                fx.topic('theirs'), fx.info('a', '', 'A.'),
                fx.topic('mine'), fx.info('a', '', 'A.'), fx.topic('bare')]
        later = [fx.topic('Both'), fx.info('A', '', 'Other.'), fx.topic('theirs'),
                 fx.info('a', '', 'Other.')]
        # The same id under another topic is another line.
        self.assertEqual(ids(shadow.kept(mine, later)), ['both', 'b', 'mine', 'a', 'bare'])

    def test_every_line_of_a_topic_the_later_mod_deletes_goes(self) -> None:
        mine = [fx.topic('gone'), fx.info('a', '', 'A.'), fx.topic('mine'), fx.info('b', '', 'B.')]
        self.assertEqual(ids(shadow.kept(mine, [fx.topic('gone', deleted=True)])), ['mine', 'b'])

    def test_a_line_after_ones_that_went_stands_after_the_line_before_them(self) -> None:
        mine = [fx.topic('t'), fx.info('a', 'x', 'A.', 'b'), fx.info('b', 'a', 'B.', 'c'),
                fx.info('c', 'b', 'C.', 'd'), fx.info('d', 'c', 'D.', 'y'),
                # Two that name each other end nowhere, and hang nothing.
                fx.info('m', 'n', 'M.'), fx.info('n', 'm', 'N.'), fx.info('o', 'n', 'O.')]
        later = [fx.topic('t'), *(fx.info(rid, '', 'Other.') for rid in 'bcmn')]
        found = shadow.kept(mine, later)
        self.assertEqual([(r['id'], r['prev_id'], r['next_id']) for r in found[1:3]],
                         [('a', 'x', 'd'), ('d', 'a', 'y')])
        self.assertEqual(ids(found), ['t', 'a', 'd', 'o'])
        self.assertEqual(mine[4]['prev_id'], 'c')  # the pinned record is not changed


class LayerTests(unittest.TestCase):
    """`ed` leaves to `bb`, which loads after it, what `Later.esp` writes."""

    # A changed name, a changed line, and a line only `ed` adds after a line
    # both add, in a topic both write.
    MINE = [fx.header([[f'{fx.MASTER}.esm', 100]], description='A mod.'),
            fx.npc('bob', 'Bobby'), fx.npc('ann', 'Ann'),
            fx.topic('rumors'), fx.info('b', 'a', 'Rumor B, new.', 'c'),
            fx.topic('kept'), fx.info('n1', 'k1', 'Both add it.', 'n2'),
            fx.info('n2', 'n1', 'Ours alone.', 'k2')]
    LATER = [fx.header([[f'{fx.MASTER}.esm', 100]], description='Later.'),
             fx.npc('bob', 'Bob'),
             fx.topic('rumors'), fx.info('b', 'a', 'Rumor B.', 'c'),
             fx.topic('kept'), fx.info('n1', 'k1', 'Both add it, later.', 'k2')]

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def make(self, leaves_to: str | None = 'bb', mine: list[Record] | None = None,
             later: list[Record] | None = None, **kwargs: Any) -> None:
        self.root = Path(tempfile.mkdtemp(dir=self.root))
        mine, later = mine or self.MINE, later or self.LATER
        self.tree = fx.make(self.root, records=mine, leaves_to=leaves_to, store=[
            fx.header_own(mine), fx.own('Npc', 'ann', {'name': 'Ann'}, name='Ana'),
            fx.own('DialogueInfo', 'n2', {'text': 'Ours alone.'}, text='Solo nuestra.',
                   _topic='kept')],
            extra=[Declared('bb', parent='core', mod=LATER, after=['ed'])], **kwargs)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        fx.write_source(self.tree, 'bb', later)
        fx.write_store(self.tree, 'bb', [
            fx.header_own(later),
            fx.own('DialogueInfo', 'n1', {'text': 'Both add it, later.'},
                   text='La añaden las dos.', _topic='kept')])

    def build(self, layer: str) -> list[Record]:
        made = generate.Generator(self.tree, layer).run()
        write(generate.built_json(self.tree, layer), json.dumps(made.records))
        write(generate.strings_report(self.tree, layer), generate.strings_text(made.strings))
        fx.write_shipped(self.tree, layer, made.records)
        return made.records

    def test_the_build_needs_no_spanish_for_them_and_every_check_agrees(self) -> None:
        self.make(leaves_to=None)
        with self.assertRaisesRegex(generate.GenerateError, 'Rumor B, new|own Spanish needed'):
            self.build('ed')
        self.make()
        self.build('ed')
        self.build('bb')
        self.assertEqual({row['record'] for row in generate.read_strings(self.tree, 'ed')},
                         {'Header', 'Npc:ann', 'DialogueInfo:kept:n2'})
        # I5: no key of the later mod, save the topic its own line joins; and
        # no delete of the English topic core renames, which `bb` deletes.
        self.assertEqual([(rec['type'], rec['id']) for rec in
                          generate.read_shipped(self.tree, 'ed')[1:]],
                         [('Npc', 'ann'), ('Dialogue', 'kept'),
                          ('DialogueInfo', 'n2'), ('DialogueInfo', 'n2')])
        for layer in ('ed', 'bb'):
            with self.subTest(layer):
                self.assertEqual(mod_coverage.problems(self.tree, layer)[0], [])
                self.assertEqual(load_order.problems(self.tree, layer)[0], [])
        self.assertEqual(layer_clash.clashes(self.tree, 'bb'), [])
        self.assertEqual({rec.get('id') for rec in errata.on_english('ed')
                          if rec['type'] != 'Header'}, {'ann', 'kept', 'n2'})

    def test_the_line_keeps_its_place_in_the_game_that_holds_both(self) -> None:
        # In English n2 follows n1, a line only the two mods hold; our n1
        # comes with `bb`, after our n2.
        self.make()
        self.build('ed')
        self.build('bb')
        seen: list[list[str]] = []
        real = load_order.merge.load

        def load(files: Any) -> Any:
            state = real(files)
            if {'Mod (es).esp', 'Later (es).esp'} <= {f.name for f in files}:
                seen.append([str(line.record['id']) for line in state.order('kept')])
            return state
        with mock.patch.object(load_order.merge, 'load', side_effect=load):
            self.assertEqual(load_order.combined(self.tree, 'bb'), [])
        self.assertEqual(seen, [['k1', 'n1', 'n2', 'k2']])

    def test_a_replay_holds_the_whole_file_only_beside_the_later_layer(self) -> None:
        self.make()
        self.assertEqual(ids(load_order.played(self.tree, 'ed', ['ed']).records),
                         ['ann', 'kept', 'n2'])
        self.assertEqual(ids(load_order.played(self.tree, 'ed', ['ed', 'bb']).records),
                         ids(self.MINE[1:]))

    def test_no_replay_loads_the_later_mod_first(self) -> None:
        labels: list[str] = []
        real = load_order.every_place

        def every(*args: Any, **kwargs: Any) -> Any:
            found = real(*args, **kwargs)
            labels.extend(order.label for order in found)
            return found
        self.make()
        chain = self.tree.members('core')
        self.assertEqual(load_order.left_ahead(chain), [(0, 1)])
        self.assertEqual(load_order.left_ahead(chain[:1]), [])
        self.build('ed')
        self.build('bb')
        with mock.patch.object(load_order, 'every_place', side_effect=every):
            self.assertEqual(load_order.combined(self.tree, 'bb'), [])
        self.assertGreater(len(labels), 1)
        for label in labels:
            self.assertLess(label.index('Mod.ESP after'), label.index('Later.esp after'))

    def test_a_plugin_that_writes_one_of_them_fails(self) -> None:
        self.make()
        built = self.build('ed')
        built.insert(1, fx.npc('bob', 'Bob'))
        write(generate.built_json(self.tree, 'ed'), json.dumps(built))
        found = mod_coverage.problems(self.tree, 'ed')[0]
        self.assertIn('the plugin holds Npc:bob, which no source record maps to', found)

    def test_a_held_block_reads_each_view_once_and_keeps_them_apart(self) -> None:
        self.make()
        with mod_source.held(), mock.patch.object(
                mod_source, 'read_source', side_effect=mod_source.read_source) as read:
            for _again in range(2):
                self.assertEqual(ids(mod_source.load(self.tree, 'ed').records)[1:],
                                 ['ann', 'kept', 'n2'])
                self.assertEqual(mod_source.load(self.tree, 'ed', whole=True).records, self.MINE)
        self.assertEqual([call.args[1] for call in read.call_args_list], ['ed', 'bb'])

    def test_a_run_of_the_layer_reads_the_later_mods_source_first(self) -> None:
        self.make()
        active = runner.commands_for('ed')
        self.assertEqual([name for name in active if name.startswith('bb:')], ['bb:mod-source'])
        self.assertIn('bb:mod-source', runner.after_of('ed:build', active))
        self.assertEqual({item.id for item in runner.run_mods(self.tree, 'ed')}, {'ed', 'bb'})
        pin = self.tree.place('bb', 'mod-source').relative_to(self.root)
        self.assertIn(str(pin), runner.basis(self.tree, 'ed'))


if __name__ == '__main__':
    unittest.main()
