"""tools/mods/overlay.py: the shipped records undo what the English mod
writes and the build does not restate (plan/261111-1152/D1-D3,
plan/261111-1152/PO3)."""
from __future__ import annotations

import copy
from typing import Any
import unittest

from tools.mods import merge, overlay

Record = dict[str, Any]


def interior(name: str, refs: list[Record], flags: str = 'IS_INTERIOR') -> Record:
    return {'type': 'Cell', 'name': name, 'data': {'flags': flags, 'grid': [0, 0]},
            'references': refs}


def ref(id: str, index: int, master: int, **more: Any) -> Record:
    return {'id': id, 'refr_index': index, 'mast_index': master, **more}


def grid(cell: str) -> Record:
    return {'type': 'PathGrid', 'cell': cell, 'data': {'grid': [0, 0]},
            'points': [[0, 0, 0]], 'connections': [0]}


MASTER = merge.File('M.esm', [], [interior('Hall', [ref('chair', 1, 0)]), grid('Hall')])
# The English mod: a topic it renames and one it erases, its own lamp and
# the master's chair in Hall, and Hall's path grid.
ENGLISH = merge.File('Mod.ESP', ['M.esm'], [
    {'type': 'Dialogue', 'id': 'greet', 'dialogue_type': 'Topic'},
    {'type': 'DialogueInfo', 'id': 'i1', 'prev_id': '', 'next_id': ''},
    {'type': 'Dialogue', 'id': 'old', 'dialogue_type': 'Topic'},
    {'type': 'DialogueInfo', 'id': 'i2', 'prev_id': '', 'next_id': ''},
    interior('Hall', [ref('chair', 1, 1, scale=2.0), ref('lamp', 5, 0)]),
    grid('Hall'),
])
# The build: the line under its Spanish topic, the lamp in Sala.
BUILT = [
    {'type': 'Header', 'masters': [['M.esm', 100]], 'num_objects': 3},
    {'type': 'Dialogue', 'id': 'saludo', 'dialogue_type': 'Topic'},
    {'type': 'DialogueInfo', 'id': 'i1', 'prev_id': '', 'next_id': ''},
    interior('Sala', [ref('lamp', 5, 0)]),
]


def shipped(base: list[merge.File] | None = None) -> list[Record]:
    return overlay.records(copy.deepcopy(BUILT), ENGLISH, 300, base or [MASTER])


class RecordsTests(unittest.TestCase):
    def test_the_header_masters_the_english_mod_last_at_its_size(self) -> None:
        head = shipped()[0]
        self.assertEqual(head['masters'], [['M.esm', 100], ['Mod.ESP', 300]])
        self.assertEqual(head['num_objects'], len(shipped()) - 1)

    def test_each_english_topic_the_build_does_not_write_is_deleted(self) -> None:
        dropped = [r['id'] for r in shipped() if r['type'] == 'Dialogue' and merge.deleted(r)]
        self.assertEqual(dropped, ['greet', 'old'])

    def test_a_lost_cell_is_the_parents_with_each_english_reference_deleted(self) -> None:
        hall = next(r for r in shipped() if r['type'] == 'Cell' and r['name'] == 'Hall')
        # The master's chair under the master's index, the mod's lamp under
        # the mod's, each under the English object id.
        self.assertEqual([(r['id'], r['mast_index'], r['refr_index'], r['deleted'])
                          for r in hall['references']],
                         [('chair', 1, 1, True), ('lamp', 2, 5, True)])

    def test_a_lost_path_grid_is_the_parents_else_deleted(self) -> None:
        grids = [r for r in shipped() if r['type'] == 'PathGrid']
        self.assertEqual(grids, [grid('Hall')])
        bare = merge.File('M.esm', [], [interior('Hall', [ref('chair', 1, 0)])])
        grids = [r for r in shipped([bare]) if r['type'] == 'PathGrid']
        self.assertEqual(grids, [dict(grid('Hall'), flags='DELETED')])

    def test_the_builds_own_references_take_the_english_mods_refnum(self) -> None:
        sala = next(r for r in shipped() if r['type'] == 'Cell' and r['name'] == 'Sala')
        self.assertEqual(sala['references'], [ref('lamp', 5, 2)])

    def test_each_line_comes_first_from_nowhere_then_as_built(self) -> None:
        lines = [r for r in shipped() if r['type'] == 'DialogueInfo']
        self.assertEqual([(r['id'], r['prev_id']) for r in lines],
                         [('i1', overlay.NOWHERE), ('i1', '')])

    def test_lines_go_in_the_order_of_their_chain(self) -> None:
        # A line after a later one waits for it: its second copy must follow
        # a line already in its place.
        built = copy.deepcopy(BUILT)
        built[3:3] = [{'type': 'DialogueInfo', 'id': 'i3', 'prev_id': 'i2', 'next_id': ''},
                      {'type': 'DialogueInfo', 'id': 'i2', 'prev_id': 'i1', 'next_id': 'i3'}]
        lines = [r for r in overlay.records(built, ENGLISH, 300, [MASTER])
                 if r['type'] == 'DialogueInfo']
        self.assertEqual([(r['id'], r['prev_id']) for r in lines][1::2],
                         [('i1', ''), ('i2', 'i1'), ('i3', 'i2')])

    def test_lines_that_name_each_other_are_refused(self) -> None:
        built = copy.deepcopy(BUILT)
        built[2] = dict(built[2], prev_id='i2')
        built.insert(3, {'type': 'DialogueInfo', 'id': 'i2', 'prev_id': 'i1', 'next_id': ''})
        with self.assertRaisesRegex(overlay.OverlayError, 'name each other'):
            overlay.records(built, ENGLISH, 300, [MASTER])

    def test_a_build_that_already_masters_the_english_mod_is_refused(self) -> None:
        built = copy.deepcopy(BUILT)
        built[0]['masters'].append(['Mod.ESP', 300])
        with self.assertRaisesRegex(overlay.OverlayError, 'already names Mod.ESP'):
            overlay.records(built, ENGLISH, 300, [MASTER])

    def test_a_cell_neither_the_build_nor_the_parent_writes_is_refused(self) -> None:
        with self.assertRaisesRegex(overlay.OverlayError, "the cell 'hall'"):
            overlay.records(copy.deepcopy(BUILT), ENGLISH, 300, [])


class OwnCellTests(unittest.TestCase):
    """An interior the mod adds and the layer renames
    (tools/mods/cells.py#read_own)."""

    # The mod adds the interior Shop with a counter, its path grid, and a
    # door to it in the master's Hall; the build names it Tienda.
    MOD = merge.File('Mod.ESP', ['M.esm'], [
        interior('Hall', [ref('door', 7, 0, destination={'cell': 'Shop'})]),
        interior('Shop', [ref('counter', 8, 0)]),
        grid('Shop'),
    ])
    MADE = [
        {'type': 'Header', 'masters': [['M.esm', 100]], 'num_objects': 3},
        interior('Hall', [ref('door', 7, 0, destination={'cell': 'Tienda'})]),
        interior('Tienda', [ref('counter', 8, 0)]),
        grid('Tienda'),
    ]

    def records(self) -> list[Record]:
        return overlay.records(copy.deepcopy(self.MADE), self.MOD, 300, [MASTER],
                               frozenset({'int:shop'}))

    def test_the_english_cell_is_the_mods_with_each_reference_deleted(self) -> None:
        shop = next(r for r in self.records() if r['type'] == 'Cell' and r['name'] == 'Shop')
        self.assertEqual(shop['data'], interior('Shop', [])['data'])
        self.assertEqual([(r['id'], r['mast_index'], r['refr_index'], r['deleted'])
                          for r in shop['references']], [('counter', 2, 8, True)])

    def test_the_english_grid_is_deleted_not_an_exteriors_restated(self) -> None:
        # With no interior Shop before the mod, a 0,0 grid would read as the
        # exterior's; the mod's own cell makes it Shop's.
        outside = merge.File('M.esm', [], MASTER.records + [
            {'type': 'PathGrid', 'cell': 'Wilds', 'data': {'grid': [0, 0]},
             'points': [[0, 0, 0]], 'connections': [0]}])
        made = overlay.records(copy.deepcopy(self.MADE), self.MOD, 300, [outside],
                               frozenset({'int:shop'}))
        grids = [(r['cell'], r.get('flags')) for r in made if r['type'] == 'PathGrid']
        self.assertEqual(grids, [('Shop', 'DELETED'), ('Tienda', None)])

    def test_the_spanish_cell_holds_the_mods_reference_and_covers_the_mod(self) -> None:
        made = self.records()
        tienda = next(r for r in made if r['type'] == 'Cell' and r['name'] == 'Tienda')
        self.assertEqual(tienda['references'], [ref('counter', 8, 2)])
        self.assertEqual(overlay.uncovered(made, 'Mod (es).esp', self.MOD), [])

    def test_a_new_cell_the_layer_does_not_rename_is_still_refused(self) -> None:
        with self.assertRaisesRegex(overlay.OverlayError, "the cell 'shop'"):
            overlay.records(copy.deepcopy(self.MADE), self.MOD, 300, [MASTER])


class UncoveredTests(unittest.TestCase):
    def test_the_overlay_covers_the_english_mod(self) -> None:
        self.assertEqual(overlay.uncovered(shipped(), 'Mod (es).esp', ENGLISH), [])

    def test_a_record_the_overlay_leaves_alone_is_reported(self) -> None:
        records = [r for r in shipped() if not (r['type'] == 'Dialogue' and r['id'] == 'old')]
        found = overlay.uncovered(records, 'Mod (es).esp', ENGLISH)
        # The topic, and its line, which no delete of the topic now hides.
        self.assertEqual(found, ['Dialogue:old: Mod.ESP writes it, Mod (es).esp does not',
                                 'DialogueInfo:old:i2: Mod.ESP writes it, Mod (es).esp does not'])

    def test_a_lost_cell_the_overlay_leaves_alone_is_reported(self) -> None:
        records = [r for r in shipped() if not (r['type'] == 'Cell' and r['name'] == 'Hall')]
        found = overlay.uncovered(records, 'Mod (es).esp', ENGLISH)
        self.assertEqual(found, [
            'Cell:int:hall: Mod.ESP writes it, Mod (es).esp does not',
            'Reference:int:hall:m.esm:1: Mod.ESP writes it, Mod (es).esp does not',
            'Reference:int:hall:mod.esp:5: Mod.ESP writes it, Mod (es).esp does not'])

    def test_a_delete_of_another_object_is_reported(self) -> None:
        # plan/261111-1152/PO3: the engine drops a delete whose object id is not the one it
        # placed, so the English lamp would stay.
        records = shipped()
        hall = next(r for r in records if r['type'] == 'Cell' and r['name'] == 'Hall')
        hall['references'][1]['id'] = 'lampara'
        found = overlay.uncovered(records, 'Mod (es).esp', ENGLISH)
        self.assertEqual(len(found), 1)
        self.assertIn("deletes 'lampara', Mod.ESP places 'lamp'", found[0])


if __name__ == '__main__':
    unittest.main()
