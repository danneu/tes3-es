"""plan/261111-1152/PO1: the gates over every place of the English mod.

`load-order` replays each place an English mod can take before its overlay
(tools/checks/load_order.py#places) and requires the same merged state in
each; `mod-coverage` requires the overlay to write every record the mod
writes (tools/mods/overlay.py#uncovered). Each test drops one part of a
real overlay and shows a gate fails.
"""
from __future__ import annotations

import copy
from typing import Any
import unittest

from tools.checks import load_order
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
# Core in two plugins: the first renames greet to saludo, puts a last in
# t, renames Hall to Sala by deleting the chair there and placing it in
# Sala, and deletes Gone; the second adds an object.
CORE = [
    merge.File('C1.esp', ['M.esm'], [
        dial('greet', deleted=True), dial('saludo'), line('g1', '', 'Hola.'),
        dial('t'), line('b', ''), line('c', 'b'), line('a', 'c'),
        interior('Hall', [ref('chair', 1, 1, deleted=True)]),
        interior('Sala', [ref('chair', 1, 0)]),
        interior('Gone', [], deleted=True),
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
# The build: g1 under saludo, n after a, the lamp in Sala.
BUILT = [
    {'type': 'Header', 'masters': [['M.esm', 1], ['C1.esp', 1], ['C2.esp', 1]]},
    dial('saludo'), line('g1', '', 'Hola, tú.'),
    dial('t'), line('n', 'a', 'Nuevo.'),
    interior('Sala', [ref('lamp', 5, 0)]),
]


def shipped() -> list[Record]:
    return overlay.records(copy.deepcopy(BUILT), ENGLISH, 300, [MASTER, *CORE])


def gates(records: list[Record]) -> tuple[list[str], list[str]]:
    """(mod-coverage's problems, the replay's) for the shipped records."""
    plugin = load_order.plugin_file(OVERLAY, records)
    orders = load_order.places([MASTER], [*CORE, plugin], [(ENGLISH, OVERLAY)])
    files = [MASTER, ENGLISH, *CORE, plugin]
    return (overlay.uncovered(records, OVERLAY, ENGLISH),
            load_order.replay(orders, load_order.scope([ENGLISH], files)))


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

    def test_a_place_before_the_mods_own_master_is_left_out(self) -> None:
        late = merge.File('Late.esp', ['M.esm', 'C1.esp'], [])
        plugin = merge.File('Late (es).esp', [], [])
        orders = load_order.places([MASTER], [*CORE, plugin], [(late, 'Late (es).esp')])
        self.assertEqual([order.label for order in orders],
                         ['Late.esp after C1.esp', 'Late.esp after C2.esp'])


class GateTests(unittest.TestCase):
    def test_the_overlay_passes_both_gates(self) -> None:
        self.assertEqual(gates(shipped()), ([], []))

    def test_a_missing_topic_delete_fails(self) -> None:
        covered, replayed = gates(without(
            shipped(), lambda r: r['type'] == 'Dialogue' and r['id'] == 'greet'))
        self.assertTrue(covered)
        # Core's own delete hides greet only while the mod loads before it.
        self.assertIn("Mod.ESP after C1.esp: the topic 'greet' is live; the declared order "
                      'erases it', replayed)
        self.assertIn("Mod.ESP after C2.esp: the topic 'greet' is live; the declared order "
                      'erases it', replayed)

    def test_a_missing_reference_delete_fails(self) -> None:
        records = shipped()
        hall = next(r for r in records if r['type'] == 'Cell' and r['name'] == 'Hall')
        hall['references'] = []
        covered, _replayed = gates(records)
        self.assertEqual(covered, ['Reference:int:hall:mod.esp:5: Mod.ESP writes it, '
                                   'Mod (es).esp does not'])

    def test_a_missing_cell_header_fails(self) -> None:
        covered, replayed = gates(without(
            shipped(), lambda r: r['type'] == 'Cell' and r['name'] == 'Gone'))
        self.assertTrue(covered)
        self.assertIn('Mod.ESP after C2.esp: Cell:int:gone has another header, from Mod.ESP',
                      replayed)

    def test_a_missing_first_copy_fails_the_replay_alone(self) -> None:
        # Core moves a, which the mod's n follows: loaded before core, n
        # keeps its place by a's old one, and restating n with the same
        # prev_id leaves it there.
        covered, replayed = gates(without(shipped(), lambda r: r.get('prev_id') == overlay.NOWHERE))
        self.assertEqual(covered, [])
        self.assertEqual(replayed, [
            "Mod.ESP after C1.esp: the topic 't' holds its lines in another order: line 2 is c, "
            "the declared order's n",
            "Mod.ESP after C2.esp: the topic 't' holds its lines in another order: line 2 is c, "
            "the declared order's n"])

    def test_the_errata_on_top_is_compared_too(self) -> None:
        records = shipped()
        plugin = load_order.plugin_file(OVERLAY, records)
        orders = load_order.places([MASTER], [*CORE, plugin], [(ENGLISH, OVERLAY)])
        # A file on top that changes a line in place, as the errata does.
        top = merge.File('E.esp', [OVERLAY], [dial('t'), line('a', 'c', 'Fixed.')])
        where = load_order.scope([ENGLISH], [MASTER, ENGLISH, *CORE, plugin, top])
        self.assertEqual(load_order.replay(orders, where, [top]), [])
        broken = without(records, lambda r: r.get('prev_id') == overlay.NOWHERE)
        orders = load_order.places([MASTER], [*CORE, load_order.plugin_file(OVERLAY, broken)],
                                   [(ENGLISH, OVERLAY)])
        found = load_order.replay(orders, where, [top])
        self.assertIn("Mod.ESP after C1.esp, E.esp on top: the topic 't' holds its lines in "
                      "another order: line 2 is c, the declared order's n", found)


    def test_a_refused_file_on_top_is_reported(self) -> None:
        plugin = load_order.plugin_file(OVERLAY, shipped())
        orders = load_order.places([MASTER], [*CORE, plugin], [(ENGLISH, OVERLAY)])
        top = merge.File('E.esp', ['Other.esp'], [])
        where = load_order.scope([ENGLISH], [MASTER, ENGLISH, *CORE, plugin, top])
        self.assertEqual(load_order.replay(orders, where, [top]), [
            'Mod.ESP after M.esm, E.esp on top: E.esp is refused: its master Other.esp is '
            'missing or loads later'])


class TrimTests(unittest.TestCase):
    def test_a_trimmed_file_keeps_what_the_scope_can_see(self) -> None:
        where = load_order.Scope(frozenset({'t'}), frozenset(), frozenset({'int:hall'}))
        item = merge.File('X.esp', [], [
            line('orphan', ''), dial('other'), line('o1', ''), {'type': 'Static', 'id': 'rock'},
            line('after', ''), dial('t'), line('t1', ''), interior('Gone', [ref('x', 1, 0)])])
        kept = load_order.trimmed(item, where).records
        self.assertEqual([r.get('id', r.get('name', r['type'])) for r in kept],
                         ['orphan', 'other', 'Reset', 'after', 't', 't1', 'Gone'])
        self.assertEqual(kept[-1]['references'], [])


if __name__ == '__main__':
    unittest.main()
