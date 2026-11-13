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


# The English mod: a topic it renames and one it erases, its own lamp and
# the master's chair in Hall, and Hall's path grid.
HALL = interior('Hall', [ref('chair', 1, 1, scale=2.0), ref('lamp', 5, 0)])
ENGLISH = merge.File('Mod.ESP', ['M.esm'], [
    {'type': 'Dialogue', 'id': 'greet', 'dialogue_type': 'Topic'},
    {'type': 'DialogueInfo', 'id': 'i1', 'prev_id': '', 'next_id': ''},
    {'type': 'Dialogue', 'id': 'old', 'dialogue_type': 'Topic'},
    {'type': 'DialogueInfo', 'id': 'i2', 'prev_id': '', 'next_id': ''},
    HALL,
    grid('Hall'),
])
# The build: the line under its Spanish topic, Hall and its grid as the
# mod has them (DEC-0634).
BUILT = [
    {'type': 'Header', 'masters': [['M.esm', 100]], 'num_objects': 4},
    {'type': 'Dialogue', 'id': 'saludo', 'dialogue_type': 'Topic'},
    {'type': 'DialogueInfo', 'id': 'i1', 'prev_id': '', 'next_id': ''},
    HALL,
    grid('Hall'),
]


def shipped() -> list[Record]:
    return overlay.records(copy.deepcopy(BUILT), ENGLISH, 300)


class RecordsTests(unittest.TestCase):
    def test_the_header_masters_the_english_mod_last_at_its_size(self) -> None:
        head = shipped()[0]
        self.assertEqual(head['masters'], [['M.esm', 100], ['Mod.ESP', 300]])
        self.assertEqual(head['num_objects'], len(shipped()) - 1)

    def test_each_english_topic_the_build_does_not_write_is_deleted(self) -> None:
        dropped = [r['id'] for r in shipped() if r['type'] == 'Dialogue' and merge.deleted(r)]
        self.assertEqual(dropped, ['greet', 'old'])

    def test_the_builds_own_references_take_the_english_mods_refnum(self) -> None:
        hall = next(r for r in shipped() if r['type'] == 'Cell')
        # The master's chair keeps the master's index; the mod's lamp takes
        # the English mod's.
        self.assertEqual(hall['references'], [ref('chair', 1, 1, scale=2.0), ref('lamp', 5, 2)])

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
        lines = [r for r in overlay.records(built, ENGLISH, 300)
                 if r['type'] == 'DialogueInfo']
        self.assertEqual([(r['id'], r['prev_id']) for r in lines][1::2],
                         [('i1', ''), ('i2', 'i1'), ('i3', 'i2')])

    def test_lines_that_name_each_other_are_refused(self) -> None:
        built = copy.deepcopy(BUILT)
        built[2] = dict(built[2], prev_id='i2')
        built.insert(3, {'type': 'DialogueInfo', 'id': 'i2', 'prev_id': 'i1', 'next_id': ''})
        with self.assertRaisesRegex(overlay.OverlayError, 'name each other'):
            overlay.records(built, ENGLISH, 300)

    def test_a_build_that_already_masters_the_english_mod_is_refused(self) -> None:
        built = copy.deepcopy(BUILT)
        built[0]['masters'].append(['Mod.ESP', 300])
        with self.assertRaisesRegex(overlay.OverlayError, 'already names Mod.ESP'):
            overlay.records(built, ENGLISH, 300)

    def test_a_cell_or_grid_the_build_does_not_write_is_refused(self) -> None:
        # The build writes every cell and grid of the mod under its key
        # (DEC-0634), so one it leaves out has nothing to stand for it.
        for kind in ('Cell', 'PathGrid'):
            with self.subTest(kind=kind):
                built = [r for r in copy.deepcopy(BUILT) if r['type'] != kind]
                with self.assertRaisesRegex(overlay.OverlayError, "path grid 'int:hall'"):
                    overlay.records(built, ENGLISH, 300)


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
        hall['references'][1] = dict(hall['references'][1], id='lampara', deleted=True)
        found = overlay.uncovered(records, 'Mod (es).esp', ENGLISH)
        self.assertEqual(len(found), 1)
        self.assertIn("deletes 'lampara', Mod.ESP places 'lamp'", found[0])


if __name__ == '__main__':
    unittest.main()
