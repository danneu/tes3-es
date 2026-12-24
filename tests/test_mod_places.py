"""plan/261111-1152/PO1: the gates over every place of the English mod.

`load-order` replays each place an English mod can take before its overlay
(tools/checks/load_order.py#places) and requires the same merged state in
each; `mod-coverage` requires the overlay to write every record the mod
writes (tools/checks/mod_coverage.py#uncovered). Each test drops one part of a
real overlay and shows a gate fails.
"""
from __future__ import annotations

import copy
import gc
import random
import sys
from typing import Any, cast
import unittest
import weakref

from tools.checks import load_order, mod_coverage
from tools.mods import merge, overlay

Record = dict[str, Any]


def dial(tid: str, deleted: bool = False) -> Record:
    return {'type': 'Dialogue', 'id': tid, 'dialogue_type': 'Topic',
            'flags': 'DELETED' if deleted else ''}


def line(iid: str, prev: str, text: str = '') -> Record:
    return {'type': 'DialogueInfo', 'id': iid, 'prev_id': prev, 'next_id': '', 'text': text}


def interior(name: str, refs: list[Record], deleted: bool = False) -> Record:
    return {'type': 'Cell', 'flags': 'DELETED' if deleted else '', 'name': name,
            'data': {'flags': 'IS_INTERIOR', 'grid': [0, 0]}, 'references': refs}


def ref(oid: str, index: int, master: int, **more: Any) -> Record:
    return {'id': oid, 'refr_index': index, 'mast_index': master, **more}


# The master: the topic `greet`, the topic `t` (a, b, c), the interior Hall
# with a chair, and the interior Gone.
MASTER = merge.File('M.esm', [], [
    dial('greet'), line('g1', '', 'Hello.'),
    dial('t'), line('a', ''), line('b', 'a'), line('c', 'b'),
    interior('Hall', [ref('chair', 1, 0)]), interior('Gone', []),
])
# Core in two plugins: the first renames greet to saludo and puts a last
# in t, and writes no cell (DEC-0634); the second adds an object.
CORE = [
    merge.File('C1.esp', ['M.esm'], [
        dial('greet', deleted=True), dial('saludo'), line('g1', '', 'Hola.'),
        dial('t'), line('b', ''), line('c', 'b'), line('a', 'c'),
    ]),
    merge.File('C2.esp', ['M.esm', 'C1.esp'], [{'type': 'Static', 'id': 'rock'}]),
]
# The English mod: changes g1, adds n after a, a lamp in Hall, and Gone's
# header again.
ENGLISH = merge.File('Mod.ESP', ['M.esm'], [
    dial('greet'), line('g1', '', 'Hello there.'),
    dial('t'), line('n', 'a', 'New.'),
    interior('Hall', [ref('lamp', 5, 0)]), interior('Gone', []),
])
OVERLAY = 'Mod (es).esp'
# The build: g1 under saludo, n after a, and the mod's Hall and Gone as it
# writes them.
BUILT = [
    {'type': 'Header', 'masters': [['M.esm', 1], ['C1.esp', 1], ['C2.esp', 1]]},
    dial('saludo'), line('g1', '', 'Hola, tú.'),
    dial('t'), line('n', 'a', 'Nuevo.'),
    interior('Hall', [ref('lamp', 5, 0)]), interior('Gone', []),
]


def shipped(built: list[Record] = BUILT, english: merge.File = ENGLISH) -> list[Record]:
    return overlay.records(copy.deepcopy(built), english, 300, overlay.core_keys(CORE))


def gates(records: list[Record], built: list[Record] = BUILT,
          english: merge.File = ENGLISH) -> tuple[list[str], list[str]]:
    """(mod-coverage's problems, the replay's) for the shipped records, the
    build's records `built` and the English mod `english`."""
    plugin = merge.plugin_file(OVERLAY, records)
    orders = load_order.places([MASTER], [*CORE, plugin], [(english, OVERLAY)])
    files = [MASTER, english, *CORE, plugin]
    return (mod_coverage.uncovered(records, OVERLAY, english, built, overlay.core_keys(CORE)),
            load_order.replay(orders, load_order.scope([english], files, [*CORE, plugin])))


def without(records: list[Record], drop: Any) -> list[Record]:
    return [r for r in records if not drop(r)]


class PlacesTests(unittest.TestCase):
    def test_each_place_before_the_overlay_the_declared_first(self) -> None:
        plugin = merge.File(OVERLAY, [], [])
        orders = load_order.places([MASTER], [*CORE, plugin], [(ENGLISH, OVERLAY)])
        self.assertEqual([order.label for order in orders],
                         ['Mod.ESP after M.esm', 'Mod.ESP after C1.esp', 'Mod.ESP after C2.esp'])
        self.assertEqual([item.name for item in orders[0].files],
                         ['M.esm', 'Mod.ESP', 'C1.esp', 'C2.esp', OVERLAY])

    def test_two_mods_take_e13s_orders(self) -> None:
        # plan/261111-1152/E13: with core in three plugins, the first mod in
        # four places, the second also after the first overlay, and both
        # ways round where they share one: 4 * 5 + 4.
        three = [*CORE, merge.File('C3.esp', [], [])]
        other = merge.File('Two.esp', ['M.esm'], [])
        mods = [(ENGLISH, OVERLAY), (other, 'Two (es).esp')]
        middle = [*three, merge.File(OVERLAY, [], []), merge.File('Two (es).esp', [], [])]
        orders = load_order.places([MASTER], middle, mods)
        self.assertEqual(len(orders), 24)
        self.assertEqual(len({order.label for order in orders}), 24)
        self.assertEqual(orders[0].label, 'Mod.ESP after M.esm, Two.esp after Mod.ESP')
        self.assertIn('Mod.ESP after C3.esp, Two.esp after Mod (es).esp',
                      [order.label for order in orders])

    def test_a_mod_kept_ahead_of_another_loads_first_in_every_order(self) -> None:
        # plan/261113-1846/D5: the first mod's layer leaves records to the
        # second's. Of e13's 24 orders for three core plugins, those with
        # the second mod first go, and no other.
        three = [*CORE, merge.File('C3.esp', [], [])]
        mods = [(ENGLISH, OVERLAY), (merge.File('Two.esp', ['M.esm'], []), 'Two (es).esp')]
        middle = [*three, merge.File(OVERLAY, [], []), merge.File('Two (es).esp', [], [])]

        def first(order: load_order.Placed) -> bool:
            names = [item.name for item in order.files]
            return names.index('Mod.ESP') < names.index('Two.esp')
        every = load_order.places([MASTER], middle, mods)
        orders = load_order.places([MASTER], middle, mods, ahead=[(0, 1)])
        self.assertEqual([order.label for order in orders],
                         [order.label for order in every if first(order)])
        self.assertEqual(len(orders), 5 + 4 + 3 + 2)
        # One of the two alone may vary: it stays on its side of the other.
        for free in (frozenset({0}), frozenset({1})):
            found = load_order.places([MASTER], middle, mods, free, [(0, 1)])
            self.assertTrue(found and all(first(order) for order in found))

    def test_a_place_before_the_mods_own_master_is_left_out(self) -> None:
        late = merge.File('Late.esp', ['M.esm', 'C1.esp'], [])
        plugin = merge.File('Late (es).esp', [], [])
        orders = load_order.places([MASTER], [*CORE, plugin], [(late, 'Late (es).esp')])
        self.assertEqual([order.label for order in orders],
                         ['Late.esp after C1.esp', 'Late.esp after C2.esp'])

    def test_a_master_can_share_its_mods_place_but_must_load_first(self) -> None:
        parent = merge.File('Parent.esm', [], [])
        child = merge.File('Child.esp', ['PARENT.esm'], [])
        middle = [merge.File('C.esp', [], []), merge.File('P.esp', [], [])]
        mods = [(child, 'C.esp'), (parent, 'P.esp')]
        orders = load_order.places([], middle, mods)
        self.assertEqual([order.files for order in orders], [[parent, child, *middle]])

        # The first file of that name already supplies the master.
        earlier = merge.File('parent.esm', [], [])
        orders = load_order.places([earlier], middle, mods)
        self.assertEqual([order.files for order in orders], [
            [earlier, child, parent, *middle],
            [earlier, parent, child, *middle],
            [earlier, child, middle[0], parent, middle[1]]])


class TogetherTests(unittest.TestCase):
    """tools/checks/load_order.py#together: only the mods that write
    something in common are varied together."""

    A = merge.File('A.esp', ['M.esm'], [dial('t'), line('n', 'a')])
    B = merge.File('B.esp', ['M.esm'], [{'type': 'Static', 'id': 'rock'}])
    C = merge.File('C.esp', ['M.esm'], [dial('t'), line('m', 'b')])
    MIDDLE = [*CORE, merge.File('A (es).esp', [], []), merge.File('B (es).esp', [], []),
              merge.File('C (es).esp', [], [])]
    MODS = [(A, 'A (es).esp'), (B, 'B (es).esp'), (C, 'C (es).esp')]

    def sets(self, mods: list[merge.File]) -> list[list[int]]:
        return [sorted(one) for one in load_order.together(
            mods, [MASTER, *mods, *self.MIDDLE], base=[MASTER])]

    def test_mods_that_share_a_topic_go_together_and_the_rest_alone(self) -> None:
        self.assertEqual(self.sets([self.A, self.B, self.C]), [[0, 2], [1]])

    def test_a_grid_goes_with_the_mod_that_first_defines_its_interior(self) -> None:
        grid = merge.File('G.esp', ['M.esm'], [
            {'type': 'PathGrid', 'cell': 'Hall', 'data': {'grid': [0, 0]}}])
        hall = merge.File('H.esp', ['M.esm'], [interior('Hall', [])])
        # Hall is the master's, so its grid lands there wherever H.esp sits.
        self.assertEqual(self.sets([grid, hall, self.B]), [[0], [1], [2]])
        room = merge.File('R.esp', ['M.esm'], [interior('Room', [])])
        mine = merge.File('P.esp', ['M.esm'], [
            {'type': 'PathGrid', 'cell': 'Room', 'data': {'grid': [0, 0]}}])
        self.assertEqual(self.sets([mine, room, self.B]), [[0, 1], [2]])

    def test_a_reference_goes_with_the_mod_that_owns_it(self) -> None:
        owner = merge.File('O.esp', ['M.esm'], [interior('Own', [ref('lamp', 1, 0)])])
        mover = merge.File('V.esp', ['M.esm', 'O.esp'], [interior('Else', [ref('lamp', 1, 2)])])
        self.assertEqual(self.sets([owner, mover]), [[0, 1]])

    def test_a_file_whose_first_line_can_join_another_files_topic_joins_all(self) -> None:
        loose = merge.File('L.esp', ['M.esm'], [dial('gone', deleted=True), line('x', '')])
        self.assertTrue(load_order.carries(loose))
        self.assertFalse(load_order.carries(self.A))
        self.assertEqual(self.sets([self.A, self.B, loose]), [[0, 1, 2]])

    def test_a_mod_that_writes_nothing_the_view_compares_stays_in_place(self) -> None:
        files = [MASTER, self.A, self.B, self.C, *self.MIDDLE]
        rock = load_order.Scope(frozenset(), frozenset({('Static', 'rock')}), frozenset(),
                                frozenset(), frozenset(), frozenset())
        self.assertEqual([sorted(one) for one in load_order.together(
            [self.A, self.B, self.C], files, rock)], [[1]])
        orders = load_order.every_place([MASTER], self.MIDDLE, self.MODS, rock)
        self.assertEqual(len(orders), 4)
        nothing = load_order.Scope(frozenset(), frozenset(), frozenset(), frozenset(),
                                   frozenset(), frozenset())
        self.assertEqual([order.label for order in load_order.every_place(
            [MASTER], self.MIDDLE, self.MODS, nothing)],
            ['A.esp after M.esm, B.esp after A.esp, C.esp after B.esp'])

    def test_every_place_holds_each_sets_orders_once_the_declared_first(self) -> None:
        orders = load_order.every_place([MASTER], self.MIDDLE, self.MODS)
        labels = [order.label for order in orders]
        self.assertEqual(labels[0], 'A.esp after M.esm, B.esp after A.esp, C.esp after B.esp')
        self.assertEqual(len(labels), len(set(labels)))
        # A and C together (3 * 5 places, and both ways round in the three
        # they share), B alone (4 places); the declared order is in both.
        self.assertEqual(len(orders), 3 * 5 + 3 + 4 - 1)
        self.assertLess(len(orders), len(load_order.places([MASTER], self.MIDDLE, self.MODS)))

    def test_a_mod_held_in_place_keeps_its_declared_slot(self) -> None:
        orders = load_order.places([MASTER], self.MIDDLE, self.MODS, frozenset({0, 2}))
        for order in orders:
            names = [item.name for item in order.files]
            self.assertLess(names.index('B.esp'), names.index('C1.esp'))
        self.assertIn(['M.esm', 'C.esp', 'B.esp', 'A.esp'],
                      [[item.name for item in order.files[:4]] for order in orders])


class GateTests(unittest.TestCase):
    def test_the_overlay_passes_both_gates(self) -> None:
        self.assertEqual(gates(shipped()), ([], []))

    def test_a_missing_topic_delete_fails(self) -> None:
        covered, replayed = gates(without(
            shipped(), lambda r: r['type'] == 'Dialogue' and r['id'] == 'greet'))
        self.assertTrue(covered)
        # Core's own delete hides greet only while the mod loads before it.
        self.assertIn("Mod.ESP after C1.esp: the topic 'greet' is live; the declared order "
                      'erases it (and in 1 more order)', replayed)

    def test_the_overlay_leaves_every_cell_to_the_english_mod(self) -> None:
        # plan/261113-0850/I1: the build holds Hall and Gone as the mod does.
        self.assertFalse([r for r in shipped() if r['type'] == 'Cell'])

    def test_a_reference_the_build_changes_fails_coverage(self) -> None:
        # The overlay refuses such a build (tools/mods/overlay.py#same_world);
        # left out anyway, only mod-coverage sees it: the replay compares no
        # cell, as no file of ours writes one.
        built = copy.deepcopy(BUILT)
        built[5] = interior('Hall', [ref('lamp', 5, 0, scale=2.0)])
        covered, replayed = gates(shipped(), built)
        self.assertEqual(covered, ['Reference:int:hall:mod.esp:5: Mod.ESP writes it, '
                                   'Mod (es).esp does not, and the build holds it otherwise'])
        self.assertEqual(replayed, [])

    def test_an_equal_flat_record_ships_only_where_core_writes_its_key(self) -> None:
        # plan/261113-0850/D2: the English mod writes the rock, which core's
        # C2.esp writes too, and a tree; the build holds both as it does.
        rock = {'type': 'Static', 'id': 'rock', 'mesh': 'r.nif'}
        tree = {'type': 'Static', 'id': 'tree', 'mesh': 't.nif'}
        english = merge.File('Mod.ESP', ['M.esm'], [*ENGLISH.records, rock, tree])
        built = [*BUILT, rock, tree]
        records = shipped(built, english)
        self.assertIn(rock, records)
        self.assertNotIn(tree, records)
        self.assertEqual(gates(records, built, english), ([], []))
        covered, replayed = gates(without(records, lambda r: r is rock or r == rock),
                                  built, english)
        self.assertEqual(covered, ['Static:rock: Mod.ESP writes it, Mod (es).esp does not, and '
                                   'a core plugin writes it'])
        self.assertTrue(replayed)
        self.assertTrue(all('Static:rock' in line for line in replayed), replayed)
        covered, replayed = gates(records + [tree], built, english)
        self.assertEqual(covered, ['Static:tree: Mod (es).esp writes it as Mod.ESP does, and no '
                                   'core plugin writes it; a mod plugin leaves such a record to '
                                   'its English mod'])
        self.assertEqual(replayed, [])

    def test_a_shipped_cell_header_fails_coverage(self) -> None:
        covered, _replayed = gates(shipped() + [interior('Gone', [])])
        self.assertEqual(covered, ['Cell:int:gone: Mod (es).esp writes it; a mod plugin leaves '
                                   'every cell, path grid, land and region to its English mod'])

    def test_a_missing_first_copy_fails_the_replay_alone(self) -> None:
        # Core moves a, which the mod's n follows: loaded before core, n
        # keeps its place by a's old one, and restating n with the same
        # prev_id leaves it there.
        covered, replayed = gates(without(shipped(), lambda r: r.get('prev_id') == overlay.NOWHERE))
        self.assertEqual(covered, [])
        self.assertEqual(replayed, [
            "Mod.ESP after C1.esp: the topic 't' holds its lines in another order: line 2 is c, "
            "the declared order's n (and in 1 more order)"])


class OursTests(unittest.TestCase):
    """plan/261113-0850/D6, D9, PO3: `load-order` judges the end state of
    what a file of ours writes; a record the plugin leaves to its English
    mod may be live from it."""

    ROCK = {'type': 'Static', 'id': 'rock', 'mesh': 'r.nif'}
    TREE = {'type': 'Static', 'id': 'tree', 'mesh': 't.nif'}

    def declared(self, plugin: list[Record]) -> list[str]:
        """`check` on the declared order, the English mod writing the rock
        (which core's C2.esp writes too) and the tree as the build has them,
        and the overlay holding `plugin`."""
        english = merge.File('Mod.ESP', ['M.esm'], [self.ROCK, self.TREE, interior('Hall', [
            ref('lamp', 5, 0)])])
        mine = merge.File(OVERLAY, ['M.esm', 'C1.esp', 'C2.esp', 'Mod.ESP'], plugin)
        keys = [(('Static', 'rock'), False), (('Static', 'tree'), False),
                (('Cell', 'int:hall'), False)]
        built = {('Static', 'rock'): self.ROCK, ('Static', 'tree'): self.TREE}
        return load_order.check([MASTER, english, *CORE, mine], OVERLAY, keys, set(),
                                merge.State(), built, None, frozenset({'mod.esp'}))

    def test_a_record_left_to_the_english_mod_passes_unless_core_writes_it(self) -> None:
        self.assertEqual(self.declared([self.ROCK]), [])
        self.assertEqual(self.declared([]),
                         ['Static:rock is live from C2.esp, not Mod (es).esp'])

    def test_a_cell_left_to_the_english_mod_is_read_from_it(self) -> None:
        # The overlay leaves Hall and its lamp to Mod.ESP: they pass while
        # live from it, and fail where a later file changes the lamp.
        english = merge.File('Mod.ESP', ['M.esm'], [interior('Hall', [ref('lamp', 5, 0)])])
        later = merge.File('Z.esp', ['M.esm', 'Mod.ESP'], [interior('Hall', [
            ref('lamp', 5, 2, scale=2.0)])])
        mine = merge.File(OVERLAY, ['M.esm', 'Mod.ESP'], [])
        keys = [(('Cell', 'int:hall'), False)]
        self.assertEqual(load_order.world_problems(
            [MASTER, english, mine], OVERLAY, keys, frozenset({'mod.esp'})), [])
        self.assertEqual(load_order.world_problems(
            [MASTER, english, later, mine], OVERLAY, keys, frozenset({'mod.esp'})),
            ['reference mod.esp#5 lamp in Cell:int:hall is live from Z.esp, not Mod.ESP'])

    def test_an_exterior_keeps_the_name_its_english_mod_gives_it(self) -> None:
        # DEC-0634, TOOL-0784: M.esm leaves ext:3,4 unnamed and Mod.ESP
        # names it, as TR_Mainland names Morrowind.esm's sea; the engine
        # takes the later name (apps/openmw/mwworld/store.cpp#Store<ESM::Cell>::load).
        def outside(name: str) -> Record:
            return {'type': 'Cell', 'flags': '', 'name': name,
                    'data': {'flags': 'HAS_WATER', 'grid': [3, 4]}, 'references': []}

        master = merge.File('M.esm', [], [outside('')])
        english = merge.File('Mod.ESP', ['M.esm'], [outside('Bal Foyen')])
        mine = merge.File(OVERLAY, ['M.esm', 'Mod.ESP'], [])
        keys = [(('Cell', 'ext:3,4'), False)]
        self.assertEqual(load_order.world_problems(
            [master, english, mine], OVERLAY, keys, frozenset({'mod.esp'})), [])
        # A later file that restates the master's name is still caught.
        later = merge.File('Z.esp', ['M.esm'], [outside('')])
        self.assertEqual(load_order.world_problems(
            [master, english, later, mine], OVERLAY, keys, frozenset({'mod.esp'})),
            ["Cell:ext:3,4 is named ''; the last English plugin names it 'Bal Foyen'"])

    def test_a_path_grid_the_english_mod_empties_must_be_gone(self) -> None:
        # TOOL-0917: the engine erases an empty grid
        # (apps/openmw/mwworld/store.cpp#Store<ESM::Pathgrid>::load); a
        # later file that brings it back is caught.
        def grid(cell: str, points: int) -> Record:
            return {'type': 'PathGrid', 'cell': cell, 'data': {'grid': [0, 0]},
                    'points': [{'x': n} for n in range(points)], 'connections': [0] * points}

        master = merge.File('M.esm', [], [interior('Hall', []), grid('Hall', 2)])
        english = merge.File('Mod.ESP', ['M.esm'], [grid('Hall', 0)])
        later = merge.File('Z.esp', ['M.esm'], [grid('Hall', 1)])
        mine = merge.File(OVERLAY, ['M.esm', 'Mod.ESP'], [])
        keys = [(('PathGrid', 'int:hall'), True)]
        self.assertEqual(load_order.world_problems(
            [master, english, mine], OVERLAY, keys, frozenset({'mod.esp'})), [])
        self.assertEqual(load_order.world_problems(
            [master, english, later, mine], OVERLAY, keys, frozenset({'mod.esp'})),
            ['PathGrid:int:hall is live from Z.esp; the mod erases it'])

    def test_a_plugins_own_grid_named_by_its_region_is_an_exteriors(self) -> None:
        # TOOL-0917: the plugin writes the grid of the exterior 0,0, and the
        # English mod, loaded after it, wins.
        grid = {'type': 'PathGrid', 'cell': 'Ashlands Region', 'data': {'grid': [0, 0]},
                'points': [{'x': 1}], 'connections': [0]}
        mine = merge.File(OVERLAY, ['M.esm'], [grid])
        english = merge.File('Mod.ESP', ['M.esm'], [dict(grid)])
        self.assertEqual(load_order.world_problems(
            [MASTER, mine, english], OVERLAY, [(('PathGrid', 'ext:0,0'), False)],
            frozenset({'mod.esp'})),
            ['PathGrid:ext:0,0 is live from Mod.ESP, not Mod (es).esp'])

    def test_a_reference_the_english_mod_writes_in_two_cells_is_its_own(self) -> None:
        # TOOL-0784: TR_Mainland writes its cave entrance #241981 in two
        # cells, so it is live in both in English too; the overlay places no
        # reference and cannot change that. A later file that copies one
        # into a third cell is still caught.
        def outside(at: tuple[int, int], refs: list[Record]) -> Record:
            return {'type': 'Cell', 'flags': '', 'name': '',
                    'data': {'flags': 'HAS_WATER', 'grid': list(at)}, 'references': refs}

        english = merge.File('Mod.ESP', ['M.esm'], [outside((1, 1), [ref('cave', 9, 0)]),
                                                    outside((1, 3), [ref('cave', 9, 0)])])
        mine = merge.File(OVERLAY, ['M.esm', 'Mod.ESP'], [])
        keys = [(('Cell', 'ext:1,1'), False), (('Cell', 'ext:1,3'), False)]
        self.assertEqual(load_order.world_problems(
            [MASTER, english, mine], OVERLAY, keys, frozenset({'mod.esp'})), [])
        later = merge.File('Z.esp', ['M.esm', 'Mod.ESP'], [outside((1, 5), [ref('cave', 9, 2)])])
        self.assertEqual(load_order.world_problems(
            [MASTER, english, later, mine], OVERLAY, keys, frozenset({'mod.esp'})),
            ['reference mod.esp#9 is live in 3 cells: ext:1,1, ext:1,3, ext:1,5'])
        # One the mod moves counts where it lands (Codex review).
        moving = merge.File('Mod.ESP', ['M.esm'], [
            outside((1, 1), [ref('cave', 9, 0, moved_cell=[1, 7])]),
            outside((1, 3), [ref('cave', 9, 0)])])
        self.assertIn('ext:1,7', load_order.world_problems(
            [MASTER, moving, later, mine], OVERLAY, keys, frozenset({'mod.esp'}))[0])
        self.assertEqual(load_order.world_problems(
            [MASTER, moving, mine], OVERLAY, keys, frozenset({'mod.esp'})), [])

    # Two English mods that write Hall's header differently, and their
    # overlays, which leave it to them.
    A = merge.File('A.esp', ['M.esm'], [dict(interior('Hall', []), water_height=1.0)])
    B = merge.File('B.esp', ['M.esm'], [dict(interior('Hall', []), water_height=2.0)])
    OVERLAYS = [merge.File('A (es).esp', ['M.esm', 'A.esp'], []),
                merge.File('B (es).esp', ['M.esm', 'B.esp'], [])]

    def replayed(self, core: list[merge.File], after: list[merge.File],
                 english_ours: bool = False) -> list[str]:
        """The replay of A and B in every place, with `core` for core's
        plugins and `after` loaded after the overlays; with `english_ours`,
        the English mods counted as files of ours."""
        middle = [*core, *self.OVERLAYS, *after]
        mods = [(self.A, 'A (es).esp'), (self.B, 'B (es).esp')]
        orders = load_order.places([MASTER], middle, mods)
        files = [MASTER, self.A, self.B, *middle]
        ours = files if english_ours else middle
        return load_order.replay(orders, load_order.scope([self.A, self.B], files, ours))

    def test_a_header_only_english_mods_write_is_not_compared(self) -> None:
        self.assertEqual(self.replayed(CORE, []), [])
        self.assertTrue(self.replayed(CORE, [], english_ours=True))  # control

    def test_a_header_core_writes_is_compared(self) -> None:
        # Loaded after core's Hall, either English mod's header wins over it.
        hall = merge.File('C3.esp', ['M.esm'], [interior('Hall', [])])
        found = self.replayed([*CORE, hall], [])
        self.assertTrue(found)
        self.assertTrue(all('Cell:int:hall has another header' in line for line in found), found)

    def test_a_header_an_errata_carries_ends_equal_in_every_order(self) -> None:
        errata = merge.File('E.esp', ['M.esm', 'A (es).esp', 'B (es).esp'],
                            [dict(interior('Hall', []), water_height=1.0)])
        self.assertEqual(self.replayed(CORE, [errata]), [])


def said(iid: str, prev: str, speaker: str, text: str = '') -> Record:
    return {**line(iid, prev, text), 'speaker_id': speaker}


class EnglishOrderTests(unittest.TestCase):
    """TOOL-0785: `english_orders` maps the English game's order of each
    mod's lines, leaving out a line its draft refuses for more than a
    string (Codex review)."""

    class Stub:
        """Maps whose `info` cannot map the line `lost`."""
        def info(self, topic: str, rid: str, kind: str = 'Topic') -> tuple[str, str]:
            if rid == 'lost':
                raise load_order.MapError(f'INFO {topic}/{rid}: no destination', 'split')
            return topic, rid

    def orders(self, refused: dict[str, str]) -> tuple[list[dict[tuple[str, str], list[str]]],
                                                       list[str]]:
        master = merge.File('M.esm', [], [dial('kept'), line('k1', ''), line('k2', 'k1')])
        mod = merge.File('Mod.ESP', ['M.esm'], [dial('kept'), line('n', 'k1'),
                                                line('lost', 'n')])
        problems: list[str] = []
        return load_order.english_orders([master, mod], [mod], [cast(Any, self.Stub())],
                                         [refused], problems), problems

    def test_a_refused_line_is_left_out_and_any_other_reported(self) -> None:
        found, problems = self.orders({'dialogueinfo:kept:lost': 'split topic'})
        self.assertEqual(found, [{('kept', 'kept'): ['n']}])
        self.assertEqual(problems, [])
        found, problems = self.orders({})
        self.assertEqual(found, [{('kept', 'kept'): ['n']}])
        self.assertEqual(problems, ['DialogueInfo:kept:lost: INFO kept/lost: no destination'])


class HeardTests(unittest.TestCase):
    """Two orders that no NPC can tell apart are one order."""

    def replayed(self, first: str, second: str, text: str = '') -> list[str]:
        """The master holds a then b, by the speakers given; the other
        order loads a file that moves b before a."""
        master = merge.File('M.esm', [], [dial('t'), said('a', '', first),
                                          said('b', 'a', second)])
        mover = merge.File('X.esp', ['M.esm'], [dial('t'), said('b', '', second, text)])
        orders = [load_order.Placed('declared', [master]),
                  load_order.Placed('moved', [master, mover])]
        return load_order.replay(orders, load_order.scope([mover], [master, mover], [mover]))

    def test_lines_of_two_named_speakers_may_swap(self) -> None:
        self.assertEqual(self.replayed('ann', 'bob'), [])

    def test_lines_of_one_speaker_may_not_swap(self) -> None:
        self.assertEqual(self.replayed('ann', 'Ann'), [
            "moved: the topic 't' holds its lines in another order: line 1 is b, the "
            "declared order's a"])

    def test_a_line_that_names_no_speaker_may_not_move(self) -> None:
        self.assertTrue(self.replayed('ann', ''))
        self.assertTrue(self.replayed('', 'bob'))

    def test_a_swapped_line_is_still_compared_by_its_values(self) -> None:
        self.assertEqual(self.replayed('ann', 'bob', 'Other.'), [
            'moved: DialogueInfo:t:b is live from X.esp with other values'])


class TrimTests(unittest.TestCase):
    def test_a_trimmed_file_keeps_what_the_scope_can_see(self) -> None:
        where = load_order.Scope(frozenset({'t'}), frozenset(), frozenset({'int:hall'}),
                                 frozenset({'int:hall'}), frozenset(), frozenset())
        item = merge.File('X.esp', [], [
            line('orphan', ''), dial('other'), line('o1', ''), {'type': 'Static', 'id': 'rock'},
            line('after', ''), dial('t'), line('t1', ''), interior('Gone', [ref('x', 1, 0)])])
        kept = load_order.trimmed(item, where).records
        self.assertEqual([r.get('id', r.get('name', r['type'])) for r in kept],
                         ['orphan', 'other', 'Reset', 'after', 't', 't1', 'Gone'])
        self.assertEqual(kept[-1]['references'], [])


def ids(state: merge.State) -> dict[str, list[str]]:
    """Each topic's live line ids and its record's text, by topic key."""
    return {key: [str(topic.record.get('text', ''))]
            + [str(line.record['id']) for line in topic.order.final()]
            for key, topic in sorted(state.topics.items())}


class BranchTests(unittest.TestCase):
    """`Merge.copy` shares the topics until one side changes one, so each
    branch must end as a merge of its own files from the start would."""

    def test_each_branch_ends_as_its_files_merged_alone(self) -> None:
        start = merge.File('M.esm', [], [dial('t'), line('a', ''), line('b', 'a'),
                                         dial('u'), line('u1', ''), dial('u', deleted=True)])
        # `u` is erased but stays the current topic, so the INFO that opens
        # each next file joins it, out of the store.
        left = merge.File('L.esp', ['M.esm'], [
            line('orphan', ''), dict(dial('t'), text='left'), line('c', 'a')])
        right = merge.File('R.esp', ['M.esm'], [line('stray', 'u1'), dial('t'),
                                                 line('b', ''), dial('v'), line('v1', '')])
        last = merge.File('Z.esp', ['M.esm'], [line('more', ''), dial('t'), line('z', 'b')])
        head = merge.Merge()
        head.add(start)
        # The side copied from changes first, so a merge that kept changing
        # the topics it shares would show in the copy.
        branch = head.copy()
        head.add(right)
        branch.add(left)
        twig = branch.copy()
        branch.add(right)
        twig.add(last)
        for merging, files in ((head, [start, right]), (branch, [start, left, right]),
                               (twig, [start, left, last])):
            alone = merge.load(files)
            self.assertEqual(ids(merging.done()), ids(alone))
            self.assertEqual(merging.done().problems, alone.problems)
        self.assertEqual(ids(head.done())['t'], ['', 'b', 'a'])
        # `t` is current when Z.esp opens, so `more` joins it first.
        self.assertEqual(ids(twig.done())['t'], ['left', 'more', 'a', 'c', 'b', 'z'])


class HoldersTests(unittest.TestCase):
    """TOOL-0793: `merge.holders` scans once for several RefNum sets and
    must find for each what `holding` finds for it alone."""

    def test_each_set_gets_its_own_cells(self) -> None:
        master = merge.File('M.esm', [], [
            interior('Hall', [ref('chair', 1, 0), ref('lamp', 2, 0)]),
            {'type': 'Cell', 'name': '', 'data': {'flags': '', 'grid': [1, 2]},
             'references': [ref('rock', 3, 0, moved_cell=[4, 5])]},
        ])
        mod = merge.File('Mod.esp', ['M.esm'], [
            interior('Cave', [ref('chair', 1, 1), ref('tree', 1, 0)])])
        files = [master, mod]
        groups = [{('m.esm', 1)}, {('m.esm', 3), ('mod.esp', 1)}, set(), {('m.esm', 2)}]
        self.assertEqual(merge.holders(files, groups),
                         [merge.holding(files, nums) for nums in groups])
        self.assertEqual(merge.holders(files, groups), [
            {'int:hall', 'int:cave'}, {'ext:1,2', 'ext:4,5', 'int:cave'}, set(), {'int:hall'}])

    def test_shared_move_only_reaches_groups_naming_its_master(self) -> None:
        mod = merge.File('Mod.esp', ['Other.esm', 'M.esm'], [
            {'type': 'Cell', 'data': {'grid': [1, 2]},
             'references': [ref('rock', 3, 2, moved_cell=[4, 5])]},
            interior('Hall', [ref('lamp', 3, 1)]),
            interior('Cave', [ref('chair', 3, 0)])])
        groups = [{('m.esm', 3)}, {('m.esm', 3), ('mod.esp', 3)}, {('other.esm', 3)}]
        self.assertEqual(merge.holders([mod], groups), [
            {'ext:1,2', 'ext:4,5'}, {'ext:1,2', 'ext:4,5', 'int:cave'}, {'int:hall'}])


class ByTopicTests(unittest.TestCase):
    """TOOL-0734: `replay` merges each topic once per sequence of the files
    that write it when every file's dialogue reads alone; it must say what
    merging each order whole says."""

    def random_file(self, rng: random.Random, name: str, masters: list[str]) -> merge.File:
        records: list[Record] = []
        for _ in range(rng.randint(1, 9)):
            roll = rng.random()
            if roll < 0.3:
                records.append(dial(rng.choice('tuv'), deleted=rng.random() < 0.15))
                if not merge.deleted(records[-1]):
                    for _ in range(rng.randint(0, 3)):
                        records.append(dict(line(rng.choice('abcdefg'), rng.choice(['', 'a', 'b',
                                                                                    'c', 'x'])),
                                            text=rng.choice('xyz'), speaker_id=rng.choice(
                                                ['', '', 'npc1', 'npc2'])))
            elif roll < 0.6:
                records.append({'type': 'Static', 'id': rng.choice(['rock', 'tree']),
                                'mesh': rng.choice('pq'),
                                'flags': 'DELETED' if rng.random() < 0.2 else ''})
            else:
                records.append(interior(rng.choice(['Hall', 'Cave']),
                                        [ref(rng.choice(['chair', 'lamp']), rng.randint(1, 3),
                                             0, deleted=rng.random() < 0.2)]))
        if rng.random() < 0.1:
            records.insert(0, line('lead', ''))    # it carries: the whole merge
        return merge.File(name, masters, records)

    def test_flat_differences_follow_key_order_and_the_last_writer(self) -> None:
        tree = {'type': 'Static', 'id': 'tree'}
        rock = {'type': 'Static', 'id': 'rock'}
        a = merge.File('A.esp', [], [tree, dict(rock, flags='DELETED')])
        b = merge.File('B.esp', [], [dict(tree, flags='DELETED'), rock])
        orders = [load_order.Placed('declared', [a, b]), load_order.Placed('moved', [b, a])]
        where = load_order.scope([a], [a, b], [b])
        self.assertEqual(load_order.replay(orders, where), [
            "moved: Static:rock is not live; the declared order's is from B.esp",
            "moved: Static:tree is live from A.esp; the declared order erases it"])

    def test_by_topic_says_what_the_whole_merge_says(self) -> None:
        rng = random.Random(733)
        fast = 0
        for _ in range(300):
            master = merge.File('M.esm', [], [dial('t'), line('a', ''), line('b', 'a'),
                                               interior('Hall', [ref('chair', 1, 0)])])
            ours = [self.random_file(rng, f'C{n}.esp', ['M.esm']) for n in range(3)]
            mods = [self.random_file(rng, f'E{n}.esp', ['M.esm']) for n in range(2)]
            mods = [(mod, ours[2 - n].name) for n, mod in enumerate(mods)]
            orders = load_order.places([master], ours, mods)
            where = load_order.scope([mod for mod, _name in mods],
                                     [master, *[mod for mod, _name in mods], *ours], ours)
            lean = [load_order.Placed(order.label,
                                      [load_order.trimmed(item, where) for item in order.files])
                    for order in orders]
            # One trimmed object per file, as `replay` keeps them.
            same: dict[str, merge.File] = {}
            lean = [load_order.Placed(order.label, [same.setdefault(item.name, item)
                                                    for item in order.files])
                    for order in lean]
            parts = {id(item): load_order.split(item) for item in same.values()}
            whole = load_order.whole(orders, where)
            self.assertEqual(load_order.whole(lean, where), whole)
            self.assertEqual(load_order.replay(orders, where), whole)
            alone = {key: found for key, found in parts.items() if found is not None}
            if len(alone) == len(parts):
                fast += 1
                self.assertEqual(load_order.by_topic(lean, where, alone), whole)
        self.assertGreater(fast, 100)

    def test_each_sequence_ends_as_its_own_files_merged_alone(self) -> None:
        """TOOL-0793: `topic_states` merges a shared prefix once and
        branches; a file later in one sequence must never reach an earlier
        branch, nor a sequence that ends where a longer one goes on."""
        def part(name: str, records: list[Record]) -> merge.File:
            return merge.File(name, ['M.esm'], records)

        master = merge.File('M.esm', [], [dial('t'), line('a', ''), line('b', 'a')])
        x = part('X.esp', [dial('t'), line('x', 'a', 'X.'), line('b', '', 'moved')])
        y = part('Y.esp', [dict(dial('t'), text='y'), line('y', ''), line('a', 'y', 'Y.')])
        gone = part('G.esp', [dial('t', deleted=True)])
        again = part('A.esp', [dial('t'), line('z', '')])
        files = [master, x, y, gone, again]
        parts: dict[int, load_order.Parts] = {}
        for item in files:
            found = load_order.split(item)
            assert found is not None
            parts[id(item)] = found
        runs = [(master,), (master, x), (master, y), (master, x, y), (master, y, x),
                (master, x, gone), (master, x, gone, again), (master, y, x, again),
                (master, x)]
        states = load_order.topic_states('t', runs, parts)
        self.assertEqual(len(states), len(runs) - 1)
        for run in runs:
            alone = merge.Merge()
            for item in run:
                alone.load(merge.File(item.name, [], parts[id(item)].topics['t']))
            topic = alone.state.topics.get('t')
            got = states[tuple(id(item) for item in run)]
            with self.subTest(run=[item.name for item in run]):
                if topic is None:
                    self.assertIsNone(got)
                    continue
                assert got is not None
                want = topic.order.final()
                self.assertEqual(got[0], topic.record)
                self.assertEqual(got[1], [one.record for one in want])
                self.assertEqual([(one.file, one.deleted) for one in got[2]],
                                 [(one.file, one.deleted) for one in want])
        # The master alone, read before X.esp and Y.esp go on with its merge.
        master_only = states[(id(master),)]
        assert master_only is not None
        self.assertEqual([rec['id'] for rec in master_only[1]], ['a', 'b'])
        x_only = states[(id(master), id(x))]
        assert x_only is not None
        self.assertEqual([rec['id'] for rec in x_only[1]], ['b', 'a', 'x'])
        self.assertIsNone(states[(id(master), id(x), id(gone))])

    @staticmethod
    def chain(count: int) -> tuple[list[merge.File], dict[int, load_order.Parts]]:
        """A master and `count` plugins that each add a line to `t`."""
        files = [merge.File('M.esm', [], [dial('t'), line('a', '')])]
        files += [merge.File(f'P{n}.esp', ['M.esm'], [dial('t'), line(f'l{n}', 'a')])
                  for n in range(count)]
        parts: dict[int, load_order.Parts] = {}
        for item in files:
            found = load_order.split(item)
            assert found is not None
            parts[id(item)] = found
        return files, parts

    def test_topic_states_are_freed_without_the_collector(self) -> None:
        """The runner turns the cyclic collector off (TOOL-0405), so a
        topic's states must be freed by reference counts alone once
        dropped, or every topic's would stay to the end."""
        files, parts = self.chain(3)
        enabled = gc.isenabled()
        gc.disable()
        try:
            states = load_order.topic_states('t', [tuple(files), tuple(files[:2])], parts)
            got = states[tuple(id(item) for item in files)]
            assert got is not None
            held = weakref.ref(got[2][0])
            del states, got
            self.assertIsNone(held())
        finally:
            if enabled:
                gc.enable()

    def test_a_writer_sequence_past_the_recursion_limit_merges(self) -> None:
        files, parts = self.chain(sys.getrecursionlimit() + 10)
        got = load_order.topic_states('t', [tuple(files)], parts)[
            tuple(id(item) for item in files)]
        assert got is not None
        self.assertEqual(len(got[1]), len(files))

    def test_an_info_after_a_deleted_dial_is_merged_whole(self) -> None:
        item = merge.File('X.esp', [], [dial('t'), dial('u', deleted=True), line('a', '')])
        self.assertIsNone(load_order.split(item))
        self.assertIsNone(load_order.split(merge.File('Y.esp', [], [line('a', '')])))
        found = load_order.split(merge.File('Z.esp', [], [
            {'type': 'Static', 'id': 'rock'}, line('lost', ''), dial('t'), line('a', ''),
            {'type': 'Static', 'id': 'tree'},
            line('dropped', '')]))
        assert found is not None
        self.assertEqual(found.problems, [
            'Z.esp: INFO lost has no dialogue before it and is dropped',
            'Z.esp: INFO dropped has no dialogue before it and is dropped'])
        self.assertEqual([rec.get('id') for rec in found.topics['t']], ['t', 'a'])


if __name__ == '__main__':
    unittest.main()
