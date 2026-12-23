"""The layout module: one parse of every layer.toml, one owner of layer paths.

Fixture trees only (plan/261020-0900/PO2): a two-layer tree loads parents
first and shares what D4 says is shared, every malformed ancestry is
refused, and nothing is guessed.
"""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest

from fixture_layers import Declared, build, write
from tools import layout


class LayoutTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.trees = 0

    def tree(self, *declared: Declared) -> layout.Tree:
        self.trees += 1
        return build(self.root / f'tree{self.trees}', *declared)

    def two_layers(self) -> layout.Tree:
        return self.tree(Declared('child', 'core', masters=['Expansion'],
                                  plugins=[('Mi expansión', 'Expansion')]),
                         Declared('core', masters=['Base'], plugins=[('base-es', 'Base')]))

    def test_resolved_matches_path_resolve(self) -> None:
        tree = self.two_layers()
        real = self.root / 'real'
        (real / 'sub').mkdir(parents=True)
        (real / 'sub' / 'file.json').write_text('{}')
        (self.root / 'linkdir').symlink_to(real)
        (real / 'linkfile.json').symlink_to(real / 'sub' / 'file.json')
        paths = [real / 'sub' / 'file.json', self.root / 'linkdir' / 'sub' / 'file.json',
                 real / 'linkfile.json', real / 'sub' / '..' / 'linkfile.json',
                 real / 'missing.json', self.root / 'linkdir' / 'missing.json',
                 real / 'sub' / '.', real, Path('relative.json')]
        for path in paths:
            for form in (path, str(path)):
                with self.subTest(path=form):
                    self.assertEqual(tree.resolved(form), Path(form).resolve())
                    self.assertEqual(tree.resolved(form), Path(form).resolve())

    def test_a_child_loads_after_its_parent_and_sees_its_masters(self) -> None:
        tree = self.two_layers()
        self.assertEqual([layer.id for layer in tree.ordered()], ['core', 'child'])
        self.assertEqual([layer.id for layer in tree.ancestry('child')], ['core', 'child'])
        self.assertEqual(tree.masters('child'), ['Base', 'Expansion'])
        self.assertEqual(tree.masters('core'), ['Base'])
        self.assertEqual(tree.layer().id, 'core')

    def test_an_inherited_part_is_the_union_and_an_own_part_is_the_layers_alone(self) -> None:
        tree = self.two_layers()
        core_words = write(tree.place('core', 'spell-allow'), 'palabra\n')
        child_words = write(tree.place('child', 'spell-allow'), 'vocablo\n')
        write(tree.place('core', 'dupes-keep'), '# kind\ttopic\tid\tnote\n')
        self.assertEqual(tree.chain('child', 'spell-allow'), [core_words, child_words])
        self.assertEqual(tree.chain('core', 'spell-allow'), [core_words])
        self.assertTrue(tree.has('core', 'dupes-keep'))
        self.assertFalse(tree.has('child', 'dupes-keep'))
        with self.assertRaisesRegex(layout.LayoutError, 'has no dupes-keep'):
            tree.path('child', 'dupes-keep')
        with self.assertRaisesRegex(layout.LayoutError, 'not an inherited part'):
            tree.chain('child', 'dupes-keep')

    def test_a_plugin_has_its_declared_master_whatever_its_directory_is_called(self) -> None:
        tree = self.two_layers()
        plugin = tree.plugin_dirs('child')[0]
        self.assertEqual(plugin.name, 'Mi expansión')
        self.assertEqual(tree.plugin_master(plugin / 'records.json'), 'Expansion')
        self.assertEqual(tree.plugin_layer(plugin), 'child')
        self.assertEqual(tree.file_master(tree.english('Base')), 'Base')
        with self.assertRaisesRegex(layout.LayoutError, 'no declared plugin directory'):
            tree.plugin_master(self.root / 'Base (es)')
        with self.assertRaisesRegex(layout.LayoutError, 'not the English dump'):
            tree.english_master(self.root / 'Base.json')

    def test_every_malformed_ancestry_is_refused(self) -> None:
        core = Declared('core', masters=['Base'], plugins=[('base-es', 'Base')])
        cases = [
            ([core, Declared('mod', 'missing')], 'missing parent layer'),
            ([core, Declared('a', 'b'), Declared('b', 'a')], 'layer cycle'),
            ([core, Declared('mod')], 'exactly one layer must have no parent'),
            ([Declared('a', 'b'), Declared('b', 'a')], 'exactly one layer must have no parent'),
            ([core, Declared('mod', 'core', plugins=[('base-es', 'Base')])],
             "claimed by core and mod"),
            ([core, Declared('mod', 'core', masters=['Base'])], 'repeat a master'),
            ([core, Declared('mod', 'core', plugins=[('mod-es', 'Absent')])],
             'no master of its ancestry'),
        ]
        for declared, message in cases:
            with self.subTest(message=message), \
                    self.assertRaisesRegex(layout.LayoutError, message):
                self.tree(*declared)

    def test_a_layer_out_of_the_bundle_heads_a_set_its_children_join(self) -> None:
        # plan/261126-1044/D5, D13: the TR layers form a set of their own.
        tree = self.tree(Declared('core'), Declared('pfp', 'core', mod='P.esp'),
                         Declared('td', 'core', mod='T.esm', bundle=False, after=['pfp']),
                         Declared('tr', 'td', mod='R.esm'), Declared('fac', 'tr', mod='F.esp'))
        self.assertEqual({n: tree.head(n) for n in ('core', 'pfp', 'td', 'tr', 'fac')},
                         {'core': 'core', 'pfp': 'core', 'td': 'td', 'tr': 'td', 'fac': 'td'})
        self.assertEqual([item.id for item in tree.members('core')], ['pfp'])
        self.assertEqual([item.id for item in tree.members('pfp')], ['pfp'])
        self.assertEqual([item.id for item in tree.members('fac')], ['td', 'tr', 'fac'])
        self.assertEqual([item.id for item in tree.below('core')], ['pfp'])
        self.assertEqual([item.id for item in tree.below('tr')], ['fac'])
        # A set installs on the bundle's, never the bundle's on it, whatever
        # the tree order (`zz` sorts after the TR layers).
        tree = self.tree(Declared('core'), Declared('pfp', 'core', mod='P.esp'),
                         Declared('td', 'core', mod='T.esm', bundle=False),
                         Declared('zz', 'core', mod='Z.esp'))
        self.assertEqual([item.id for item in tree.installed('td')], ['pfp', 'zz', 'td'])
        self.assertEqual([item.id for item in tree.installed('zz')], ['pfp', 'zz'])

    def test_a_set_loads_before_the_bundle_layers_its_head_names(self) -> None:
        # plan/261126-1044/D14: PfP, the TR set, then Expansion Delay, and a
        # bundle layer that loads after Expansion Delay or sits on it comes
        # after it too.
        tree = self.tree(Declared('core'), Declared('pfp', 'core', mod='P.esm'),
                         Declared('ed', 'core', mod='E.esp', after=['pfp']),
                         Declared('ee', 'core', mod='EE.esp', after=['ed']),
                         Declared('eon', 'ed', mod='EO.esp'),
                         Declared('zz', 'core', mod='Z.esp'),
                         Declared('td', 'core', mod='T.esm', bundle=False, after=['pfp'],
                                  before=['ed']),
                         Declared('tr', 'td', mod='R.esm'), Declared('fac', 'tr', mod='F.esp'))
        for name in ('td', 'tr', 'fac'):
            self.assertEqual([item.id for item in tree.installed(name)],
                             ['pfp', 'zz', 'td', 'tr', 'fac', 'ed', 'ee', 'eon'])
        self.assertEqual([item.id for item in tree.late('fac')], ['ed', 'ee', 'eon'])
        # The bundle's set never sees the TR set, and lists the layers it
        # loads before last, so both installs keep one order.
        self.assertEqual([item.id for item in tree.installed('ed')],
                         ['pfp', 'zz', 'ed', 'ee', 'eon'])
        self.assertEqual(tree.late('ed'), [])
        # D2: a layer loads after what an ancestor loads after.
        self.assertEqual([item.id for item in tree.loads_after('fac')], ['pfp'])
        self.assertEqual([item.id for item in tree.loads_after('ee')], ['pfp', 'ed'])
        # The game with what a layer loads after, in its install's order:
        # `zz` is installed too, but neither layer loads after it.
        self.assertEqual([item.id for item in tree.loaded_with('fac')],
                         ['pfp', 'td', 'tr', 'fac'])
        self.assertEqual([item.id for item in tree.loaded_with('eon')], ['pfp', 'ed', 'eon'])
        self.assertEqual(tree.loaded_with('pfp'), [])
        self.assertEqual(tree.loaded_with('zz'), [])

    def test_the_bundle_loads_its_riders_last_but_for_the_layers_a_set_loads_before(
            self) -> None:
        # The bundle's block lists a rider's line after every other layer's
        # but `ed`'s, which the TR set loads before
        # (tools/build/release.py#assemble_bundle), whatever the tree order:
        # `ed` sorts before `zz`. The TR install adds the set before `ed`
        # and keeps the bundle's order.
        tree = self.tree(Declared('core'), Declared('pfp', 'core', mod='P.esm'),
                         Declared('ab', 'core', mod='A.esp', after=['pfp'], in_parent=True),
                         Declared('ed', 'core', mod='E.esp', after=['pfp']),
                         Declared('zz', 'core', mod='Z.esp', in_parent=True),
                         Declared('td', 'core', mod='T.esm', bundle=False, after=['pfp'],
                                  before=['ed']),
                         Declared('tr', 'td', mod='R.esm'))
        self.assertEqual([item.id for item in tree.mods()], ['pfp', 'ab', 'ed', 'td', 'tr', 'zz'])
        for name in ('core', 'pfp', 'ab', 'ed', 'zz'):
            self.assertEqual([item.id for item in tree.installed(name)], ['pfp', 'ab', 'zz', 'ed'])
        self.assertEqual([item.id for item in tree.below('core')], ['pfp', 'ab', 'zz', 'ed'])
        self.assertEqual([item.id for item in tree.riders('core')], ['ab', 'zz'])
        for name in ('td', 'tr'):
            self.assertEqual([item.id for item in tree.installed(name)],
                             ['pfp', 'ab', 'zz', 'td', 'tr', 'ed'])

    def test_a_rider_rides_a_mod_layer_with_a_folder_outside_the_bundle(self) -> None:
        # plan/261126-1044/D2, D13: Factions ships in Mainland's folder,
        # switched off; the bundle places the root's riders alone.
        core, pfp = Declared('core'), Declared('pfp', 'core', mod='P.esm')
        td = Declared('td', 'core', mod='T.esm', bundle=False)
        tr = Declared('tr', 'td', mod='R.esm')
        tree = self.tree(core, pfp, td, tr, Declared('fac', 'tr', mod='F.esp', in_parent=True))
        self.assertEqual(tree.layer('fac').release, tree.layer('tr').release)
        self.assertEqual([item.id for item in tree.riders('tr')], ['fac'])
        self.assertEqual([item.id for item in tree.released()], ['core', 'td', 'tr', 'pfp'])
        self.assertEqual([item.id for item in tree.installed('fac')], ['pfp', 'td', 'tr', 'fac'])
        cases = [
            [core, pfp, Declared('pr', 'pfp', mod='R.esp', in_parent=True)],
            [core, pfp, td, Declared('tr', 'td', mod='R.esm', in_parent=True),
             Declared('fac', 'tr', mod='F.esp', in_parent=True)],
        ]
        for declared in cases:
            with self.subTest(declared=declared[-1]), self.assertRaisesRegex(
                    layout.LayoutError, 'in_parent needs a translation layer, or a mod layer'):
                self.tree(*declared)

    def test_a_layer_builds_the_erratas_of_its_set_when_it_heads_one(self) -> None:
        # plan/261126-1044/FU9: core's run builds the bundle's, a set head's
        # its own set's, and no other layer's run builds any.
        tree = self.tree(Declared('core'), Declared('pfp', 'core', mod='P.esm'),
                         Declared('td', 'core', mod='T.esm', bundle=False),
                         Declared('tr', 'td', mod='R.esm'),
                         Declared('fac', 'tr', mod='F.esp', in_parent=True))
        self.assertEqual({name: [item.id for item in tree.errata_set(name)]
                          for name in ('core', 'pfp', 'td', 'tr', 'fac')},
                         {'core': ['pfp'], 'pfp': [], 'td': ['td', 'tr', 'fac'], 'tr': [],
                          'fac': []})

    def test_no_layer_the_bundle_lists_earlier_loads_after_a_rider(self) -> None:
        core, pfp = Declared('core'), Declared('pfp', 'core', mod='P.esm')
        ab = Declared('ab', 'core', mod='A.esp', in_parent=True)
        for later in (Declared('ed', 'core', mod='E.esp', after=['ab']),
                      Declared('ed', 'ab', mod='E.esp')):
            with self.subTest(later=later), self.assertRaisesRegex(
                    layout.LayoutError, "layer ed: it loads after ab, which ships inside its "
                    "parent's folder"):
                self.tree(core, pfp, ab, later)
        # A layer a set loads before comes after the riders, so it may load
        # after one; a rider may not load after it.
        td = Declared('td', 'core', mod='T.esm', bundle=False, before=['ed'])
        tree = self.tree(core, pfp, ab, td, Declared('ed', 'core', mod='E.esp', after=['ab']))
        self.assertEqual([item.id for item in tree.installed('core')], ['pfp', 'ab', 'ed'])
        with self.assertRaisesRegex(layout.LayoutError, "layer zz: it ships inside its "
                                    "parent's folder and loads after ed"):
            self.tree(core, pfp, td, Declared('ed', 'core', mod='E.esp'),
                      Declared('zz', 'core', mod='Z.esp', after=['ed'], in_parent=True))

    def test_before_is_a_heads_and_names_a_bundle_layer_that_does_not_come_first(self) -> None:
        core, pfp = Declared('core'), Declared('pfp', 'core', mod='P.esm')
        ed = Declared('ed', 'core', mod='E.esp', after=['pfp'])
        cases = [
            ([core, pfp, Declared('td', 'core', mod='T.esm', before=['pfp'])],
             'only a head with bundle = false'),
            ([core, pfp, Declared('td', 'core', mod='T.esm', bundle=False, before=['tr']),
              Declared('tr', 'td', mod='R.esm')], "before names 'tr', no mod layer of the bundle"),
            ([core, pfp, Declared('td', 'core', mod='T.esm', bundle=False, before=['core'])],
             "before names 'core'"),
            # A rider moved below the set alone would load after a rider the
            # bundle lists after it: the bundle loads ab, zz; the set zz, ab.
            ([core, pfp, Declared('ab', 'core', mod='A.esp', in_parent=True),
              Declared('zz', 'core', mod='Z.esp', in_parent=True),
              Declared('td', 'core', mod='T.esm', bundle=False, before=['ab'])],
             'its set loads before ab, .* so its before must name zz too'),
            # So would a layer another set loads before, after the riders.
            ([core, pfp, ed, Declared('ab', 'core', mod='A.esp', in_parent=True),
              Declared('td', 'core', mod='T.esm', bundle=False, before=['ed']),
              Declared('rb', 'core', mod='R.esm', bundle=False, before=['ab'])],
             'layer rb: its set loads before ab, .* so its before must name ed too'),
            # Loading after a layer that loads after the set is a cycle, an
            # ancestor's `after` and a later layer's own included.
            ([core, pfp, ed, Declared('td', 'core', mod='T.esm', bundle=False, after=['ed'],
                                      before=['pfp'])], 'loads after pfp, ed, which its set loads before'),
            ([core, pfp, ed, Declared('td', 'core', mod='T.esm', bundle=False, after=['pfp'],
                                      before=['pfp'])], 'loads after pfp, which its set loads before'),
            ([core, pfp, Declared('td', 'pfp', mod='T.esm', bundle=False, before=['pfp'])],
             'loads after pfp, which its set loads before'),
        ]
        for declared, message in cases:
            with self.subTest(message=message), \
                    self.assertRaisesRegex(layout.LayoutError, message):
                self.tree(*declared)

    def test_a_set_loads_before_the_riders_its_head_names(self) -> None:
        # TOOL-0915: Rebirth's readme loads the official plugins after its
        # files. They ship switched off in core's folder, and only this
        # set's install moves them; `ed`, which another set loads before,
        # is not in it, so it need not be named.
        riders = [Declared('ab', 'core', mod='A.esp', after=['pfp'], in_parent=True),
                  Declared('zz', 'core', mod='Z.esp', after=['ab'], in_parent=True)]
        declared = [Declared('core'), Declared('pfp', 'core', mod='P.esm'),
                    Declared('ed', 'core', mod='E.esp', after=['pfp']), *riders,
                    Declared('td', 'core', mod='T.esm', bundle=False, before=['ed'])]
        rebirth = [Declared('zp', 'core', mod='Z.esm', in_parent=True, joins='rb'),
                   Declared('ad', 'core', mod='AD.esp', after=['rb'], in_parent=True, joins='rb')]

        def head(before: list[str]) -> list[Declared]:
            return [Declared('rb', 'core', mod='R.esp', bundle=False, after=['zp'],
                             without=['pfp', 'ed'], before=before), *rebirth]
        was, tree = self.tree(*declared, *head([])), self.tree(*declared, *head(['ab', 'zz']))
        for name in ('rb', 'zp', 'ad'):
            self.assertEqual([item.id for item in was.installed(name)],
                             ['ab', 'zz', 'zp', 'rb', 'ad'])
            self.assertEqual([item.id for item in tree.installed(name)],
                             ['zp', 'rb', 'ad', 'ab', 'zz'])
        # A layer that loads after a named one is late with it.
        self.assertEqual([item.id for item in self.tree(*declared, *head(['ab'])).late('rb')],
                         ['ab', 'zz'])
        for item in was.ordered():
            if was.head(item.id) != 'rb':
                self.assertEqual([other.id for other in tree.installed(item.id)],
                                 [other.id for other in was.installed(item.id)])
        self.assertEqual([item.id for item in tree.riders('core')], ['ab', 'zz'])
        self.assertEqual([item.id for item in tree.riders('rb')], ['zp', 'ad'])

    def test_a_set_loads_without_the_bundle_layers_its_head_names(self) -> None:
        # Rebirth replaces PfP: `mi`, which loads after PfP in the bundle,
        # stays, and `pq`, whose plugin masters PfP's, goes with it.
        declared = [Declared('core'), Declared('pfp', 'core', mod='P.esm'),
                    Declared('pq', 'pfp', mod='Q.esp'),
                    Declared('ed', 'core', mod='E.esp', after=['pfp']),
                    Declared('ee', 'core', mod='EE.esp', after=['ed']),
                    Declared('fm', 'core', mod='F.esp', after=['pfp'], in_parent=True),
                    Declared('mi', 'core', mod='M.esp', after=['pfp'], in_parent=True),
                    Declared('td', 'core', mod='T.esm', bundle=False, after=['pfp'],
                             before=['ed'])]
        before = self.tree(*declared)
        tree = self.tree(*declared,
                         Declared('rb', 'core', mod='R.esp', bundle=False, after=['mi'],
                                  before=['ee'], without=['pfp', 'ed', 'fm']),
                         Declared('rc', 'rb', mod='RC.esp'))
        for name in ('rb', 'rc'):
            self.assertEqual([item.id for item in tree.installed(name)], ['mi', 'rb', 'rc', 'ee'])
            self.assertEqual([item.id for item in tree.late(name)], ['ee'])
            self.assertEqual([item.id for item in tree.loads_after(name)], ['mi'])
        self.assertEqual([item.id for item in tree.loaded_with('rc')], ['mi', 'rb', 'rc'])
        # `mi` loads after PfP in its own install, not in this one.
        self.assertEqual([item.id for item in tree.loads_after('mi')], ['pfp'])
        self.assertEqual(tree.loads_after('mi', 'rb'), [])
        # Every other install is what it was.
        for item in before.ordered():
            self.assertEqual([other.id for other in tree.installed(item.id)],
                             [other.id for other in before.installed(item.id)])
        self.assertTrue(tree.apart('pq', 'rc') and tree.apart('rc', 'pq'))
        self.assertFalse(tree.apart('rb', 'mi') or tree.apart('td', 'pfp'))

    def test_a_layer_joins_a_set_by_name_without_sitting_on_its_head(self) -> None:
        # `ad` is an add-on of `rb` whose English masters only the game's:
        # it builds on core, plays in the head's game and ships in its folder.
        declared = [Declared('core'), Declared('pfp', 'core', mod='P.esm'),
                    Declared('rb', 'core', mod='R.esp', bundle=False, without=['pfp'])]
        before = self.tree(*declared)
        tree = self.tree(*declared, Declared('ad', 'core', mod='A.esp', after=['rb'],
                                             in_parent=True, joins='rb'))
        self.assertEqual(tree.head('ad'), 'rb')
        self.assertEqual([item.id for item in tree.ancestry('ad')], ['core', 'ad'])
        for name in ('rb', 'ad'):
            self.assertEqual([item.id for item in tree.installed(name)], ['rb', 'ad'])
        self.assertEqual([item.id for item in tree.below('rb')], ['ad'])
        self.assertEqual(tree.below('ad'), [])
        self.assertEqual([item.id for item in tree.errata_set('rb')], ['rb', 'ad'])
        self.assertEqual([item.id for item in tree.riders('rb')], ['ad'])
        self.assertEqual(tree.riders('core'), [])
        self.assertEqual(tree.layer('ad').release, tree.layer('rb').release)
        self.assertTrue(tree.apart('ad', 'pfp'))
        # The bundle's set does not see it.
        self.assertEqual([item.id for item in tree.below('core')],
                         [item.id for item in before.below('core')])

    def test_a_layer_may_join_a_set_before_its_head(self) -> None:
        # Rebirth's patch plugin loads before its main plugin, whose folder
        # ships it; the head says so, and the add-on follows both.
        tree = self.tree(Declared('core'), Declared('pfp', 'core', mod='P.esm'),
                         Declared('zp', 'core', mod='Z.esm', in_parent=True, joins='rb',
                                  leaves_to='rb'),
                         Declared('rb', 'core', mod='R.esp', bundle=False, after=['zp']),
                         Declared('ad', 'core', mod='A.esp', after=['rb'], in_parent=True,
                                  joins='rb'))
        self.assertEqual({tree.head(name) for name in ('zp', 'rb', 'ad')}, {'rb'})
        for name in ('zp', 'rb', 'ad'):
            self.assertEqual([item.id for item in tree.installed(name)],
                             ['pfp', 'zp', 'rb', 'ad'])
        self.assertEqual([item.id for item in tree.errata_set('rb')], ['zp', 'rb', 'ad'])
        self.assertEqual([item.id for item in tree.below('rb')], ['zp', 'ad'])
        self.assertEqual([item.id for item in tree.riders('rb')], ['zp', 'ad'])
        self.assertEqual({name: [item.id for item in tree.loads_after(name)]
                          for name in ('zp', 'rb', 'ad')},
                         {'zp': [], 'rb': ['zp'], 'ad': ['zp', 'rb']})
        self.assertEqual([item.id for item in tree.loaded_with('rb')], ['zp', 'rb'])
        self.assertEqual([item.id for item in tree.installed('core')], ['pfp'])

    def test_records_are_left_only_to_a_later_layer_of_the_set(self) -> None:
        core, rb = Declared('core'), Declared('rb', 'core', mod='R.esp', bundle=False)

        def zp(leaves_to: str, **keys: Any) -> Declared:
            return Declared('zp', 'core', mod='Z.esm', leaves_to=leaves_to, **keys)
        cases = [
            ('absent', [core, zp('absent')]), ('core', [core, zp('core')]),
            ('zp', [core, zp('zp')]),
            # `rb` loads first, or beside it in no declared order, or in
            # another set, whose players may load one alone.
            ('rb', [core, rb, zp('rb', after=['rb'], joins='rb')]),
            ('ot', [core, zp('ot'), Declared('ot', 'core', mod='O.esp')]),
            ('rb', [core, zp('rb'), Declared('rb', 'core', mod='R.esp', bundle=False,
                                             after=['zp'])]),
        ]
        for name, declared in cases:
            with self.subTest(name, count=len(declared)), self.assertRaisesRegex(
                    layout.LayoutError, f"leaves_to names '{name}', no mod layer of its set "
                                        'that loads after it'):
                self.tree(*declared)

    def test_a_donor_gives_text_and_joins_nothing(self) -> None:
        # TOOL-0904: `fr` takes `fm`'s Spanish though no player loads both,
        # and two layers may donate to each other.
        def declared(donors: list[str], back: list[str]) -> list[Declared]:
            return [Declared('core'), Declared('fm', 'core', mod='F.esp', donors=back),
                    Declared('rb', 'core', mod='R.esp', bundle=False, without=['fm']),
                    Declared('fr', 'core', mod='FR.esp', after=['rb'], in_parent=True, joins='rb',
                             donors=donors)]
        before, tree = self.tree(*declared([], [])), self.tree(*declared(['fm'], ['fr']))
        self.assertEqual((tree.layer('fr').donors, tree.layer('fm').donors), (('fm',), ('fr',)))
        self.assertTrue(tree.apart('fr', 'fm'))
        self.assertEqual(tree.order, before.order)
        for name in tree.order:
            for asked in (tree.ancestry, tree.installed, tree.below, tree.members,
                          tree.loads_after, tree.errata_set):
                was = getattr(before, asked.__name__)
                self.assertEqual([item.id for item in asked(name)],
                                 [item.id for item in was(name)], (name, asked.__name__))

    def test_a_donor_is_another_mod_layer_of_the_same_parent(self) -> None:
        core = Declared('core')
        pfp = Declared('pfp', 'core', mod='P.esp')
        for name, other, wanted in (
                ('absent', pfp, "donors names 'absent'"), ('core', pfp, "donors names 'core'"),
                ('ad', pfp, "donors names 'ad'"),
                ('pq', Declared('pq', 'pfp', mod='Q.esp'), "donors names 'pq'")):
            with self.subTest(name), self.assertRaisesRegex(
                    layout.LayoutError, wanted + ", no other mod layer of its parent 'core'"):
                self.tree(core, pfp, *([other] if other is not pfp else []),
                          Declared('ad', 'core', mod='A.esp', donors=[name]))
        with self.assertRaisesRegex(layout.LayoutError, 'donors repeats a layer'):
            self.tree(core, pfp, Declared('ad', 'core', mod='A.esp', donors=['pfp', 'pfp']))

    def test_a_set_is_joined_by_name_only_where_the_ancestry_gives_none(self) -> None:
        core = Declared('core')
        rb = Declared('rb', 'core', mod='R.esp', bundle=False)
        cases = [
            ([core, Declared('pfp', 'core', mod='P.esm'),
              Declared('ad', 'core', mod='A.esp', after=['pfp'], joins='pfp')],
             "set names 'pfp', no layer that heads a set"),
            ([core, Declared('ad', 'core', mod='A.esp', joins='absent')], "set names 'absent'"),
            ([core, rb, Declared('ad', 'rb', mod='A.esp', joins='rb')], 'already gives it one'),
            ([core, rb, Declared('ad', 'core', mod='A.esp', joins='rb')], 'after must name rb'),
            ([core, rb, Declared('ad', 'core', mod='A.esp', bundle=False, joins='rb')],
             'a head with bundle = false declares none'),
        ]
        for declared, message in cases:
            with self.subTest(message=message), \
                    self.assertRaisesRegex(layout.LayoutError, message):
                self.tree(*declared)

    def test_without_is_a_heads_and_names_bundle_layers_its_set_does_not_need(self) -> None:
        core, pfp = Declared('core'), Declared('pfp', 'core', mod='P.esm')
        pq = Declared('pq', 'pfp', mod='Q.esp')

        def head(parent: str = 'core', **keys: list[str]) -> Declared:
            return Declared('rb', parent, mod='R.esp', bundle=False, **keys)
        cases = [
            ([core, pfp, Declared('rb', 'core', mod='R.esp', without=['pfp'])],
             'without leaves .* only a head with bundle = false'),
            ([core, pfp, head(without=['pfp', 'pfp'])], 'without repeats a layer'),
            ([core, pfp, head(without=['absent'])], "without names 'absent', no mod layer"),
            ([core, pfp, head(without=['core'])], "without names 'core', no mod layer"),
            ([core, pfp, head(without=['rc']), Declared('rc', 'rb', mod='RC.esp')],
             "without names 'rc', no mod layer of the bundle's set"),
            ([core, pfp, head(after=['pfp'], without=['pfp'])], 'it loads after pfp, which its'),
            ([core, pfp, head(before=['pfp'], without=['pfp'])], 'it loads before pfp, which its'),
            # `pq` sits on PfP, so it is left out with it.
            ([core, pfp, pq, head(before=['pq'], without=['pfp'])], 'it loads before pq, which'),
            ([core, pfp, pq, head('pq', without=['pfp'])], 'it sits on pfp, pq, which its'),
        ]
        for declared, message in cases:
            with self.subTest(message=message), \
                    self.assertRaisesRegex(layout.LayoutError, message):
                self.tree(*declared)

    def test_a_set_is_declared_once_and_the_bundle_loads_after_none_of_it(self) -> None:
        core = Declared('core')
        td = Declared('td', 'core', mod='T.esm', bundle=False)
        cases = [
            ([core, td, Declared('tr', 'td', mod='R.esm', bundle=False)], 'declared once'),
            ([core, Declared('r', 'core', mod='R.esp', in_parent=True, bundle=False)],
             "cannot ship in its parent's folder"),
            ([core, td, Declared('ed', 'core', mod='E.esp', after=['td'])],
             'cannot load after td'),
        ]
        for declared, message in cases:
            with self.subTest(message=message), \
                    self.assertRaisesRegex(layout.LayoutError, message):
                self.tree(*declared)
        tree = self.tree(core, Declared('pfp', 'core', mod='P.esp'))
        path = tree.layer('pfp').home / 'layer.toml'
        path.write_text(path.read_text() + 'bundle = true\n')
        with self.assertRaisesRegex(layout.LayoutError, 'bundle can only be false'):
            layout.Tree(tree.root)

    def test_no_declaration_and_unknown_names_are_errors(self) -> None:
        with self.assertRaisesRegex(layout.LayoutError, 'no layer declaration'):
            layout.Tree(self.root / 'empty')
        tree = self.two_layers()
        with self.assertRaisesRegex(layout.LayoutError, "unknown layer 'other'"):
            tree.layer('other')
        with self.assertRaisesRegex(layout.LayoutError, "unknown part 'nowhere'"):
            tree.place('core', 'nowhere')
        with self.assertRaisesRegex(layout.LayoutError, "unknown doc 'nowhere'"):
            tree.doc('nowhere')

    def test_a_declaration_names_its_directory_and_every_key(self) -> None:
        path = layout.write_layer(self.root / 'odd', 'core', None, [], [])
        path.write_text(path.read_text().replace('version = "0.0.0"\n', ''))
        with self.assertRaisesRegex(layout.LayoutError, 'keys must be exactly'):
            layout.Tree(self.root / 'odd')
        path.write_text(path.read_text().replace('id = "core"', 'id = "other"')
                        + 'version = "1"\n')
        with self.assertRaisesRegex(layout.LayoutError, 'must match its directory'):
            layout.Tree(self.root / 'odd')

    def test_only_the_root_declares_a_version_and_every_layer_takes_it(self) -> None:
        tree = self.tree(Declared('core', version='2.1.0'), Declared('child', 'core'))
        self.assertEqual([tree.layer(n).version for n in ('core', 'child')], ['2.1.0', '2.1.0'])
        path = tree.layer('child').home / 'layer.toml'
        path.write_text(path.read_text() + 'version = "9"\n')
        with self.assertRaisesRegex(layout.LayoutError, 'keys must be exactly'):
            layout.Tree(tree.root)

    def test_the_command_line_answers_for_the_root_layer_by_default(self) -> None:
        tree = self.two_layers()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), layout.override(tree):
            self.assertEqual(layout.main(['masters', 'child']), 0)
            self.assertEqual(layout.main(['content']), 0)
        self.assertEqual(out.getvalue().splitlines(),
                         ['Base', 'Expansion', 'base-es.esp'])
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors), layout.override(tree):
            self.assertEqual(layout.main(['version', 'other']), 1)
        self.assertIn("unknown layer 'other'", errors.getvalue())

    def test_the_build_facts_answer_what_the_single_queries_answer(self) -> None:
        # The build recipe reads one `build` answer in place of a query per
        # fact; each fact must read as the query it replaced does.
        tree = self.tree(Declared('core', masters=['Base'], plugins=[('base-es', 'Base')]),
                         Declared('ed', 'core', mod='Ed.esp'),
                         Declared('kid', 'ed', mod='Kid Mod.esp'))
        for part in ('ini-source', 'ini-built'):
            write(tree.place('core', part), '')

        def ask(*argv: str) -> list[str]:
            out = io.StringIO()
            with contextlib.redirect_stdout(out), layout.override(tree):
                self.assertEqual(layout.main(list(argv)), 0)
            return out.getvalue().splitlines()

        def one(*argv: str) -> str:
            return '\n'.join(ask(*argv))
        for name in ('', 'core', 'ed', 'kid'):
            with self.subTest(layer=name):
                facts = dict(line.split('=', 1) for line in ask('build', name))
                single = {'L': one('layer', name), 'mod': one('mod', name)}
                if single['mod']:
                    parent = ask('ancestry', name)[-2]
                    single.update(parent=parent, aligned=one('translation', name),
                                  parent_mod=one('mod', parent))
                else:
                    single.update(out=one('out', name), tmp=one('tmp', name),
                                  ini_source=one('path', name, 'ini-source'),
                                  ini_built=one('path', name, 'ini-built'))
                self.assertEqual(facts, single)
        self.assertEqual(ask('build', 'kid')[1], 'mod=Kid Mod.esp')

    def test_the_checkout_declares_one_root_layer_with_its_plugins(self) -> None:
        tree = layout.checkout()
        root = tree.layer()
        self.assertEqual(root.parent, None)
        self.assertTrue(root.plugins)
        for directory in tree.plugin_dirs(root.id):
            self.assertTrue(directory.is_dir(), directory)


class SharedRootTest(unittest.TestCase):
    """Every worktree of a repository finds the main checkout's shared cache;
    a tree git does not know keeps its own."""

    def test_a_worktree_finds_the_main_checkout(self) -> None:
        with tempfile.TemporaryDirectory() as held:
            main = Path(held).resolve() / 'main'
            main.mkdir()
            git = ['git', '-c', 'user.name=t', '-c', 'user.email=t@t']
            for args in (['init', '-q'], ['commit', '-q', '--allow-empty', '-m', 'start'],
                         ['worktree', 'add', '-q', str(main / 'wt' / 'one')]):
                subprocess.run([*git, *args], cwd=main, check=True)
            worktree = main / 'wt' / 'one'
            self.assertEqual(layout.shared_root(worktree), main)
            self.assertEqual(layout.shared_root(main), main)
            # A folder inside a checkout is no checkout's top.
            inner = main / 'inner'
            inner.mkdir()
            self.assertEqual(layout.shared_root(inner), inner)

    def test_a_tree_outside_git_keeps_its_own(self) -> None:
        with tempfile.TemporaryDirectory() as held:
            root = Path(held).resolve()
            self.assertEqual(layout.shared_root(root), root)


if __name__ == '__main__':
    unittest.main()
