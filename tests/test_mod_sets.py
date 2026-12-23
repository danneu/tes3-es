"""The TR set between Patch for Purists and Expansion Delay
(plan/261126-1044/D14, PO15, D3, FU6).

The chain is tests/test_mod_chain.py's, `td` on core, `tr` on `td` and
`fa` on `tr`, now a set of its own: `td` declares `bundle = false`, loads
after the bundle's `pp` (an .esm) and before its `ed` (an .esp). `pp`
changes core's lines a and b, `td` line b and `tr` line a, each its own
way; `ed` changes lines a and b too.
"""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
from typing import Any

import mod_fixture as fx
import test_mod_chain
from fixture_layers import write
from test_mod_chain import TD, td_source
from test_mod_split_topics import REGISTRY, split_core
from tools import layout
from tools.build import errata, playtest
from tools.checks import audience, layer_clash, load_order, runner
from tools.mods import generate
from tools.mods.renames import Maps
from tools.tree import keeps

Record = dict[str, Any]
PP, ED, AD, T2, RB = 'PP.esm', 'ED.esp', 'AD.esp', 'T2.esm', 'RB.esp'


def pp_source() -> list[Record]:
    return [fx.header([[f'{fx.MASTER}.esm', 100]], author='Pp'),
            fx.topic('rumors'),
            fx.info('a', '', 'Rumor A.', 'b', speaker_race='Redguard'),
            fx.info('b', 'a', 'Rumor B.', 'c', speaker_race='Redguard')]


def ed_source() -> list[Record]:
    return [fx.header([[f'{fx.MASTER}.esm', 100]], author='Ed'),
            fx.topic('rumors'), fx.info('a', '', 'Rumor A.', 'b', speaker_race='Nord'),
            fx.info('b', 'a', 'Rumor B.', 'c', speaker_race='Nord')]


def ad_source() -> list[Record]:
    return [fx.header([[f'{fx.MASTER}.esm', 100]], author='Ad'),
            fx.topic('rumors'), fx.info('a', '', 'Rumor A.', 'b', speaker_race='Breton')]


class SetTests(test_mod_chain.Chain):

    def setUp(self) -> None:
        super().setUp()
        self.declare()
        self.put('pp', pp_source(), [])
        self.put('ed', ed_source(), [])

    def declare(self) -> None:
        """Redeclare the tree with the bundle's two layers and the set's place."""
        layout.write_layer(self.root, 'pp', 'core', [], [], mod=PP)
        layout.write_layer(self.root, 'ed', 'core', [], [], mod=ED, after=['pp'])
        layout.write_layer(self.root, 'td', 'core', [], [], mod=TD, bundle=False,
                           after=['pp'], before=['ed'])
        self.tree = layout.Tree(self.root)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)

    def clashes(self, layer: str) -> list[tuple[str, str]]:
        return [(other, generate.show_key(key))
                for other, key, _pin in layer_clash.clashes(self.tree, layer)]

    def test_the_set_loads_between_the_layers_it_names(self) -> None:
        self.assertEqual([item.id for item in self.tree.installed('tr')],
                         ['pp', 'td', 'tr', 'fa', 'ed'])
        self.assertEqual([item.id for item in self.tree.installed('ed')], ['pp', 'ed'])
        self.assertEqual([item.id for item in self.tree.loads_after('fa')], ['pp'])
        # The set's last layer judges it whole, though ED ends the order.
        self.assertEqual({name: load_order.last_of_set(self.tree, name)
                          for name in ('td', 'tr', 'fa', 'pp', 'ed')},
                         {'td': False, 'tr': False, 'fa': True, 'pp': False, 'ed': True})

    def test_each_record_two_layers_write_is_judged_in_the_set_s_run(self) -> None:
        self.build('pp', 'ed', 'td', 'tr', 'fa')
        # TD after PfP and before Expansion Delay, which never sees TD: TD's
        # run judges both.
        self.assertEqual(self.clashes('td'), [('pp', 'DialogueInfo:rumores:b'),
                                              ('ed', 'DialogueInfo:rumores:b')])
        # FU6: a layer of another parent, outside the chain.
        self.assertEqual(self.clashes('tr'), [('pp', 'DialogueInfo:rumores:a2'),
                                              ('ed', 'DialogueInfo:rumores:a2')])
        self.assertEqual(self.clashes('ed'), [('pp', 'DialogueInfo:rumores:a2'),
                                              ('pp', 'DialogueInfo:rumores:b')])
        # The pin reads the two layers in load order: TD first, then ED.
        td, ed = Maps(self.tree, 'td'), Maps(self.tree, 'ed')
        mine, theirs = layer_clash.sources(self.tree, 'td', td), \
            layer_clash.sources(self.tree, 'ed', ed)
        key = next(key for other, key, _pin in layer_clash.clashes(self.tree, 'td')
                   if other == 'ed')
        want = layer_clash.pin(key, (td, mine), (ed, theirs))
        self.assertIn(('ed', key, want), layer_clash.clashes(self.tree, 'td'))
        self.assertNotEqual(want, layer_clash.pin(key, (ed, theirs), (td, mine)))

    def test_a_row_judges_a_later_layer_on_the_judging_layer_s_parent(self) -> None:
        # TR's row on its clash with ED rests on TD's line n1, which only
        # TR's parent holds; the pin reads it there, not in ED's (core).
        self.build('pp', 'ed', 'td', 'tr', 'fa')
        path = self.tree.place('tr', 'clash-keep')
        head = '# ' + '\t'.join(layer_clash.KEEP_COLUMNS) + '\n'

        def row(pin: str) -> None:
            write(path, head + f'ed\tDialogueInfo:rumores:a2\tDialogueInfo:{test_mod_chain.NEWS}'
                  f':n1\t{pin}\tED loads after the TR set, as in English\n')
        row('0' * layer_clash.PIN_LENGTH)
        kept = keeps.read(str(path), layer_clash.KEEP_COLUMNS, pinned=('pin',))
        now = next(pin for other, _key, pin in layer_clash.clashes(self.tree, 'tr', kept)
                   if other == 'ed')
        row(now)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(layer_clash.main(['--layer', 'tr']), 1)
        # The row is used, not stale; only the clash with PfP is left.
        self.assertEqual(out.getvalue().splitlines()[-1],
                         'layer-clash: 1 clashes, 0 stale (1 kept)')

    def test_a_row_may_rest_on_land_of_the_judging_layer_s_parent(self) -> None:
        # Neither TR nor ED writes TD's land; the pin binds its heights,
        # which the check otherwise leaves unread.
        pins: list[str] = []
        for offset in (1.0, 1.0, 2.0):
            ground = dict(fx.land((2, 3)), vertex_heights={'offset': offset})
            fx.write_source(self.tree, 'td', td_source() + [ground])
            self.build('pp', 'ed', 'td', 'tr', 'fa')
            path = self.tree.place('tr', 'clash-keep')
            write(path, '# ' + '\t'.join(layer_clash.KEEP_COLUMNS) + '\n'
                  'ed\tDialogueInfo:rumores:a2\tLandscape:2,3\t'
                  + '0' * layer_clash.PIN_LENGTH + '\tED loads after the TR set\n')
            kept = keeps.read(str(path), layer_clash.KEEP_COLUMNS, pinned=('pin',))
            pins += [pin for other, _key, pin in layer_clash.clashes(self.tree, 'tr', kept)
                     if other == 'ed']
        self.assertEqual(pins[0], pins[1])
        self.assertNotEqual(pins[0], pins[2])

    def test_a_layer_is_replayed_after_what_its_ancestor_loads_after(self) -> None:
        self.build('pp', 'ed', 'td', 'tr', 'fa')
        # TD's plugin loads between PfP's and TR's, as the player has it, so
        # line b, which PfP and TD both write, is live from TD's.
        found = load_order.combined(self.tree, 'tr')
        self.assertEqual(found, [], found)
        self.assertEqual(load_order.combined(self.tree, 'ed'), [])
        # A line TR's plugin lacks is live from PfP's, which loads before it.
        built = generate.read_built(self.tree, 'tr')
        write(generate.built_json(self.tree, 'tr'), json.dumps(
            [r for r in built if r.get('id') != 'A2'], ensure_ascii=False))
        self.assertIn('core + pp + td + tr: DialogueInfo:rumores:a2 is live from PP (es).esp, '
                      'not TR (es).esp', load_order.combined(self.tree, 'tr'))

    def test_the_bundle_s_layers_after_the_set_are_built_in_its_run(self) -> None:
        active = runner.commands_for('td')
        for name in ('pp:build', 'ed:build'):
            self.assertIn(name, active)
            self.assertIn(name, runner.after_of('td:layer-clash', active))
        self.assertIn('ed:build', runner.after_of('fa:load-order', active))
        self.assertNotIn('ed:build', runner.after_of('fa:spell', active))
        # The bundle's own run holds no layer of the set.
        self.assertFalse([name for name in runner.commands_for('ed') if name.startswith('t')])
        self.assertEqual([item.id for item in runner.run_mods(self.tree, 'td')],
                         ['pp', 'ed', 'td', 'tr', 'fa'])

    def add_second_set(self) -> None:
        """A bundle layer `ad`, after PfP, that changes line a its own way,
        and a second set's head `t2`, which loads before `ad`: the bundle
        and the TR install load AD before ED, t2's install after it. One
        set never reverses a bundle pair: the bundle lists the layers any
        set loads before last (tools/layout.py#Tree.installed)."""
        layout.write_layer(self.root, 'ad', 'core', [], [], mod=AD, after=['pp'])
        layout.write_layer(self.root, 't2', 'core', [], [], mod=T2, bundle=False,
                           after=['pp'], before=['ad'])
        self.tree = layout.Tree(self.root)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        self.put('ad', ad_source(), [])
        self.put('t2', [fx.header([[f'{fx.MASTER}.esm', 100]], author='T2')], [])
        self.build('pp', 'ed', 'ad', 'td', 'tr', 'fa', 't2')

    def test_a_pair_a_set_reverses_is_judged_once_in_each_order(self) -> None:
        self.add_second_set()
        self.assertEqual([item.id for item in self.tree.installed('ed')], ['pp', 'ad', 'ed'])
        self.assertEqual([item.id for item in self.tree.installed('td')],
                         ['pp', 'ad', 'td', 'tr', 'fa', 'ed'])
        self.assertEqual([item.id for item in self.tree.installed('t2')],
                         ['pp', 'ed', 't2', 'ad'])
        line = 'DialogueInfo:rumores:a2'
        # The bundle: ED loads after AD, so ED's run judges the pair.
        self.assertIn(('ad', line), self.clashes('ed'))
        self.assertNotIn('ed', [other for other, _ in self.clashes('ad')])
        # t2's install loads AD after ED: its head's run judges that order,
        # once; the TR install keeps the bundle's order, so its head judges
        # no pair.
        pair = f'ed{layer_clash.PAIR}ad'
        self.assertEqual([other for other, _ in self.clashes('t2')
                          if layer_clash.PAIR in other], [pair])
        self.assertIn((pair, line), self.clashes('t2'))
        for name in ('td', 'tr', 'fa'):
            self.assertFalse([other for other, _ in self.clashes(name)
                              if layer_clash.PAIR in other], name)
        # Each pin reads the two in the order that install loads them, so
        # each names its own winner: ED in the bundle, AD in t2's install.
        key = next(key for other, key, _pin in layer_clash.clashes(self.tree, 'ed')
                   if other == 'ad')
        ad, ed = Maps(self.tree, 'ad'), Maps(self.tree, 'ed')
        ad_src, ed_src = layer_clash.sources(self.tree, 'ad', ad), \
            layer_clash.sources(self.tree, 'ed', ed)
        bundle = layer_clash.pin(key, (ad, ad_src), (ed, ed_src), judge=ed)
        t2 = layer_clash.pin(key, (ed, ed_src), (ad, ad_src), judge=ad)
        self.assertNotEqual(bundle, t2)
        self.assertIn(('ad', key, bundle), layer_clash.clashes(self.tree, 'ed'))
        self.assertIn((pair, key, t2), layer_clash.clashes(self.tree, 't2'))
        # A row in the head's file judges t2's order alone.
        head = '# ' + '\t'.join(layer_clash.KEEP_COLUMNS) + '\n'
        write(self.tree.place('t2', 'clash-keep'),
              head + f'{pair}\t{line}\t-\t{t2}\tAD loads after ED in the t2 install\n')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            layer_clash.main(['--layer', 't2'])
        lines = out.getvalue().splitlines()
        self.assertFalse([text for text in lines if pair in text or 'ed before ad' in text], lines)
        self.assertTrue(lines[-1].endswith('0 stale (1 kept)'), lines)
        # With no row, the line names the install and the order.
        write(self.tree.place('t2', 'clash-keep'), head)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(layer_clash.main(['--layer', 't2']), 1)
        self.assertIn(f'layer-clash: in the install of t2, ed before ad: both emit {line} '
                      f'(pin {t2})', out.getvalue().splitlines())
        # The head's run builds both layers of the pair first.
        active = runner.commands_for('t2')
        for name in ('ad:build', 'ed:build'):
            self.assertIn(name, runner.after_of('t2:layer-clash', active))

    def test_a_set_never_reads_a_bundle_layer_it_loads_without(self) -> None:
        # `rb` replaces PfP and loads after `ad`, which loads after PfP in
        # the bundle. PfP is never built, so any reader of the set's run
        # that brought it back would fail or name it.
        layout.write_layer(self.root, 'ad', 'core', [], [], mod=AD, after=['pp'])
        layout.write_layer(self.root, 'rb', 'core', [], [], mod=RB, bundle=False,
                           after=['ad'], without=['pp', 'ed'])
        self.tree = layout.Tree(self.root)
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        self.put('ad', ad_source(), [])
        self.put('rb', [fx.header([[f'{fx.MASTER}.esm', 100]], author='Rb'), fx.topic('rumors'),
                        fx.info('a', '', 'Rumor A.', 'b', speaker_race='Orc'),
                        fx.info('b', 'a', 'Rumor B.', 'c', speaker_race='Orc')], [])
        self.build('ad', 'rb')
        # PfP and ED write lines a and b too.
        self.assertEqual(self.clashes('rb'), [('ad', 'DialogueInfo:rumores:a2')])
        self.assertEqual(load_order.combined(self.tree, 'rb'), [])
        # A line the plugin lacks is live from the last layer of its install.
        built = generate.read_built(self.tree, 'rb')
        write(generate.built_json(self.tree, 'rb'), json.dumps(
            [r for r in built if r.get('id') != 'A2'], ensure_ascii=False))
        self.assertIn('core + ad + rb: DialogueInfo:rumores:a2 is live from AD (es).esp, '
                      'not RB (es).esp', load_order.combined(self.tree, 'rb'))
        # The audience view of a line: `ad` alone, with no PfP under it, and
        # no bundle, which this player cannot load.
        write(self.tree.place('core', 'errata'), '')
        write(errata.plugin_json('core'), '[]')
        heard = audience.Hearing('rb', {('rumores', 'a2')})
        self.assertEqual(heard.error, '')
        self.assertEqual([build.name for build in heard.builds],
                         ['core', 'core+errata', 'ad', 'rb', 'ad+errata', 'rb+errata'])
        # The run builds no left-out layer, and its errata build writes none.
        active = runner.commands_for('rb')
        self.assertIn('ad:build', active)
        self.assertFalse([name for name in active if name.startswith(('pp:', 'ed:'))])
        self.assertEqual([item.id for item in errata.errata_layers(self.tree, 'rb')],
                         ['ad', 'rb'])
        self.assertEqual({Path(path).parent.name for path in runner.declared_outputs(
            self.tree, 'rb', 'rb:errata-build')}, {'core', 'ad', 'rb'})
        # The game of the bundle and the TR set holds no layer of this one,
        # though its head sorts first.
        self.assertEqual([item.id for item in playtest.order(self.tree)],
                         [item.id for item in self.tree.installed('td')])

    def test_a_further_set_moves_no_layer_of_the_game_of_every_set(self) -> None:
        # `aa` sorts before `td` and names no place, `zz` loads before ED:
        # each joins the game, and PfP, the TR set and ED keep their order.
        before = [item.id for item in playtest.order(self.tree)]
        self.assertEqual(before, ['pp', 'td', 'tr', 'fa', 'ed'])
        for name, late in (('aa', []), ('zz', ['ed'])):
            layout.write_layer(self.root, name, 'core', [], [], mod=f'{name}.esm', bundle=False,
                               before=late)
            tree = layout.Tree(self.root)
            now = [item.id for item in playtest.order(tree)]
            self.assertEqual([item for item in now if item in before], before)
            self.assertEqual(sorted(now), sorted(item.id for item in tree.mods()))
        self.assertLess(now.index('zz'), now.index('ed'))

    def test_no_npc_answers_both_halves_of_a_split_in_the_whole_set(self) -> None:
        # DEC-0176 on the set: PfP's k1 drops its race filter, so every
        # race answers `guardado`; TD adds Ivan, an Imperial, who answers
        # `conservado`. Each passes alone; together Ivan answers both.
        for inside, recs in split_core().items():
            write(self.tree.plugin_dirs('core')[0] / inside, json.dumps(recs, ensure_ascii=False))
        write(self.tree.place('core', 'topics'), REGISTRY)
        self.put('pp', pp_source() + [fx.topic('kept'), fx.info('k1', '', 'Kept one.', 'k2')], [])
        self.put('td', test_mod_chain.td_source() + [fx.npc('ivan', 'Ivan', race='Imperial')], [
            fx.own('Npc', 'td_guard', {'name': 'Guard'}, name='Guardia'),
            fx.own('Npc', 'ivan', {'name': 'Ivan'}, name='Iván'),
            fx.own('DialogueInfo', 'n1', {'text': 'News.'}, text='Noticias.',
                   _topic=test_mod_chain.NEWS)])
        self.build('pp', 'ed', 'td', 'tr', 'fa')
        self.assertEqual(load_order.set_answers(self.tree, 'fa', Maps(self.tree, 'fa')), [
            'set, core + pp + td + tr + fa + ed: Dialogue:conservado and Dialogue:guardado: '
            "the NPC ivan answers both Spanish ids of the English topic 'kept' (DEC-0176), "
            'through k2 and k1'])
        # Only the set's last layer replays it; the bundle's set alone holds no Ivan.
        self.assertEqual(load_order.set_answers(self.tree, 'tr', Maps(self.tree, 'tr')), [])
        self.assertEqual(load_order.set_answers(self.tree, 'ed', Maps(self.tree, 'ed')), [])


# Chain's own tests run in tests/test_mod_chain.py, not again here.
for _name in [n for n in vars(test_mod_chain.Chain) if n.startswith('test_')]:
    setattr(SetTests, _name, None)

if __name__ == '__main__':
    import unittest
    unittest.main()
