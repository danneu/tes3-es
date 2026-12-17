"""tools/mods/overlay.py: the shipped records undo what the English mod
writes and the build does not restate (plan/261111-1152/D1-D3,
plan/261111-1152/PO3)."""
from __future__ import annotations

import copy
from typing import Any
import unittest

from tools.checks import mod_coverage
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
# the master's chair in Hall, Hall's path grid, a land square on its own
# texture, a region and a rock.
HALL = interior('Hall', [ref('chair', 1, 1, scale=2.0), ref('lamp', 5, 0)])
LAND = {'type': 'Landscape', 'grid': [3, 4], 'texture_indices': [1]}
TEXTURE = {'type': 'LandscapeTexture', 'id': 'sand', 'index': 0, 'file_name': 'sand.dds'}
REGION = {'type': 'Region', 'id': 'Isle', 'name': 'Isle'}
ROCK = {'type': 'Static', 'id': 'rock', 'mesh': 'rock.nif'}
ENGLISH = merge.File('Mod.ESP', ['M.esm'], [
    {'type': 'Dialogue', 'id': 'greet', 'dialogue_type': 'Topic'},
    {'type': 'DialogueInfo', 'id': 'i1', 'prev_id': '', 'next_id': ''},
    {'type': 'Dialogue', 'id': 'old', 'dialogue_type': 'Topic'},
    {'type': 'DialogueInfo', 'id': 'i2', 'prev_id': '', 'next_id': ''},
    HALL,
    grid('Hall'),
    TEXTURE, LAND, REGION, ROCK,
])
# The build: the line under its Spanish topic, and every world record and
# the rock as the mod has them (DEC-0634).
BUILT = [
    {'type': 'Header', 'masters': [['M.esm', 100]], 'num_objects': 8},
    {'type': 'Dialogue', 'id': 'saludo', 'dialogue_type': 'Topic'},
    {'type': 'DialogueInfo', 'id': 'i1', 'prev_id': '', 'next_id': ''},
    HALL,
    grid('Hall'),
    TEXTURE, LAND, REGION, ROCK,
]
# The flat keys core's plugins write: none, or the rock.
NO_CORE: frozenset[overlay.Key] = frozenset()
CORE_ROCK: frozenset[overlay.Key] = frozenset({('Static', 'rock')})


def shipped() -> list[Record]:
    return overlay.records(copy.deepcopy(BUILT), ENGLISH, 300, NO_CORE)


class RecordsTests(unittest.TestCase):
    def test_the_header_masters_the_english_mod_last_at_its_size(self) -> None:
        head = shipped()[0]
        self.assertEqual(head['masters'], [['M.esm', 100], ['Mod.ESP', 300]])
        self.assertEqual(head['num_objects'], len(shipped()) - 1)

    def test_each_english_topic_the_build_does_not_write_is_deleted(self) -> None:
        dropped = [r['id'] for r in shipped() if r['type'] == 'Dialogue' and merge.deleted(r)]
        self.assertEqual(dropped, ['greet', 'old'])

    def test_every_world_record_and_an_equal_flat_one_are_left_to_the_english_mod(self) -> None:
        # plan/261113-0850/D2, I1, I2: the build holds each as the mod does,
        # and no core plugin writes the rock.
        self.assertEqual([r['type'] for r in shipped()[1:]],
                         ['Dialogue', 'Dialogue', 'Dialogue', 'DialogueInfo', 'DialogueInfo'])

    def test_an_equal_flat_record_a_core_plugin_writes_ships(self) -> None:
        # With the English mod before core, only our copy puts its record back.
        records = overlay.records(copy.deepcopy(BUILT), ENGLISH, 300, CORE_ROCK)
        self.assertEqual(records[-1], ROCK)

    def test_a_flat_record_the_build_changes_ships(self) -> None:
        cases = [dict(ROCK, mesh='roca.nif'), dict(ROCK, flags='DELETED'),
                 dict(ROCK, id='Rock2')]
        for changed in cases:
            with self.subTest(record=changed):
                built = copy.deepcopy(BUILT)
                built[8] = changed
                self.assertEqual(overlay.records(built, ENGLISH, 300, NO_CORE)[-1], changed)

    def test_an_equal_topic_and_line_ship_the_line_twice(self) -> None:
        # Dialogue is outside the rule (plan/261113-0850/F7).
        built = copy.deepcopy(BUILT)
        built[1] = {'type': 'Dialogue', 'id': 'greet', 'dialogue_type': 'Topic'}
        records = overlay.records(built, ENGLISH, 300, NO_CORE)
        self.assertEqual([(r['type'], r['id']) for r in records[1:]],
                         [('Dialogue', 'old'), ('Dialogue', 'greet'), ('DialogueInfo', 'i1'),
                          ('DialogueInfo', 'i1')])
        self.assertEqual(records[2:], [built[1], dict(built[2], prev_id=overlay.NOWHERE),
                                       built[2]])

    def test_core_keys_are_every_flat_key_a_core_plugin_writes(self) -> None:
        files = [merge.File('C1.esp', [], [
            {'type': 'Dialogue', 'id': 'greet'}, {'type': 'DialogueInfo', 'id': 'i1'},
            interior('Hall', []), dict(ROCK, id='Rock', flags='DELETED')]),
            merge.File('C2.esp', [], [{'type': 'Skill', 'skill_id': 'Block'}])]
        self.assertEqual(overlay.core_keys(files), {('Static', 'rock'), ('Skill', 'block')})

    def test_a_cell_equal_but_for_its_masters_order_is_left_out(self) -> None:
        # References compare by RefNum, so a master's index may differ.
        english = merge.File('Mod.ESP', ['A.esm', 'M.esm'], [
            interior('Hall', [ref('chair', 1, 2, scale=2.0), ref('lamp', 5, 0)])])
        built = [{'type': 'Header', 'masters': [['M.esm', 100], ['A.esm', 50]]},
                 interior('Hall', [ref('lamp', 5, 0), ref('chair', 1, 1, scale=2.0)])]
        self.assertEqual(overlay.records(built, english, 300, NO_CORE)[1:], [])

    def test_a_mod_the_build_only_restates_ships_its_header_alone(self) -> None:
        # plan/261113-0850/D13, PO10: such a plugin would do nothing, so the
        # release ships none (tools/mods/release.py#shipped); a pin whose
        # record the build changes ships it again.
        english = merge.File('Mod.ESP', ['M.esm'], [HALL, grid('Hall'), ROCK])
        built = [{'type': 'Header', 'masters': [['M.esm', 100]]}, HALL, grid('Hall'), ROCK]
        records = overlay.records(copy.deepcopy(built), english, 300, NO_CORE)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['num_objects'], 0)
        built[3] = dict(ROCK, mesh='roca.nif')
        self.assertEqual(overlay.records(built, english, 300, NO_CORE)[1:], [built[3]])

    def test_a_world_record_the_build_changes_is_refused(self) -> None:
        cases: list[tuple[str, int, Record]] = [
            ('Cell:int:hall', 3, interior('Hall', [ref('chair', 1, 1, scale=2.0),
                                                   ref('lamp', 5, 0, scale=3.0)])),
            ('Cell:int:hall', 3, interior('Hall', [ref('chair', 1, 1, scale=2.0)])),
            ('Cell:int:hall', 3, dict(HALL, name='Sala')),
            ('PathGrid:int:hall', 4, dict(grid('Hall'), points=[])),
            ('LandscapeTexture:sand', 5, dict(TEXTURE, file_name='arena.dds')),
            ('Landscape:3,4', 6, dict(LAND, texture_indices=[2])),
            ('Region:isle', 7, dict(REGION, name='Isla')),
        ]
        for key, at, changed in cases:
            with self.subTest(key=key, record=changed):
                built = copy.deepcopy(BUILT)
                built[at] = changed
                with self.assertRaisesRegex(overlay.OverlayError,
                                            f'(writes {key} otherwise|writes {key}, which)'):
                    overlay.records(built, ENGLISH, 300, NO_CORE)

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
        lines = [r for r in overlay.records(built, ENGLISH, 300, NO_CORE)
                 if r['type'] == 'DialogueInfo']
        self.assertEqual([(r['id'], r['prev_id']) for r in lines][1::2],
                         [('i1', ''), ('i2', 'i1'), ('i3', 'i2')])

    def test_lines_that_name_each_other_are_refused(self) -> None:
        built = copy.deepcopy(BUILT)
        built[2] = dict(built[2], prev_id='i2')
        built.insert(3, {'type': 'DialogueInfo', 'id': 'i2', 'prev_id': 'i1', 'next_id': ''})
        with self.assertRaisesRegex(overlay.OverlayError, 'name each other'):
            overlay.records(built, ENGLISH, 300, NO_CORE)

    def test_a_build_that_already_masters_the_english_mod_is_refused(self) -> None:
        built = copy.deepcopy(BUILT)
        built[0]['masters'].append(['Mod.ESP', 300])
        with self.assertRaisesRegex(overlay.OverlayError, 'already names Mod.ESP'):
            overlay.records(built, ENGLISH, 300, NO_CORE)

    def test_a_world_record_the_build_does_not_write_is_refused(self) -> None:
        # The build writes every world record of the mod under its key
        # (DEC-0634), so one it leaves out has nothing to stand for it.
        for kind, key in (('Cell', 'Cell:int:hall'), ('PathGrid', 'PathGrid:int:hall'),
                          ('Region', 'Region:isle')):
            with self.subTest(kind=kind):
                built = [r for r in copy.deepcopy(BUILT) if r['type'] != kind]
                with self.assertRaisesRegex(overlay.OverlayError,
                                            f'the mod writes {key}, which the build does not'):
                    overlay.records(built, ENGLISH, 300, NO_CORE)

    def test_a_world_record_only_the_build_writes_is_refused(self) -> None:
        built = copy.deepcopy(BUILT) + [interior('Attic', [])]
        with self.assertRaisesRegex(overlay.OverlayError,
                                    'the build writes Cell:int:attic, which the mod does not'):
            overlay.records(built, ENGLISH, 300, NO_CORE)


class UncoveredTests(unittest.TestCase):
    """plan/261113-0850/D5, PO2: `mod-coverage`'s rule over store keys."""

    def uncovered(self, records: list[Record], built: list[Record] = BUILT,
                  core: frozenset[overlay.Key] = NO_CORE) -> list[str]:
        return mod_coverage.uncovered(records, 'Mod (es).esp', ENGLISH, built, core)

    def test_the_overlay_covers_the_english_mod(self) -> None:
        self.assertEqual(self.uncovered(shipped()), [])

    def test_a_record_the_overlay_leaves_alone_is_reported(self) -> None:
        records = [r for r in shipped() if not (r['type'] == 'Dialogue' and r['id'] == 'old')]
        # The topic, and its line, which no delete of the topic now hides.
        self.assertEqual(self.uncovered(records), [
            'Dialogue:old: Mod.ESP writes it, Mod (es).esp does not',
            'DialogueInfo:old:i2: Mod.ESP writes it, Mod (es).esp does not'])

    def test_an_equal_flat_record_left_out_passes_unless_core_writes_it(self) -> None:
        self.assertNotIn('Static', [r['type'] for r in shipped()])
        self.assertEqual(self.uncovered(shipped(), core=CORE_ROCK), [
            'Static:rock: Mod.ESP writes it, Mod (es).esp does not, and a core plugin writes it'])

    def test_a_flat_record_the_build_changes_left_out_is_reported(self) -> None:
        built = copy.deepcopy(BUILT)
        built[8] = dict(ROCK, mesh='roca.nif')
        self.assertEqual(self.uncovered(shipped(), built), [
            'Static:rock: Mod.ESP writes it, Mod (es).esp does not, and the build holds it '
            'otherwise'])
        self.assertEqual(self.uncovered(shipped(), [r for r in BUILT if r is not ROCK]), [
            'Static:rock: Mod.ESP writes it, and neither Mod (es).esp nor the build does'])

    def test_a_shipped_flat_record_the_rule_leaves_out_is_reported(self) -> None:
        # plan/261113-0850/D5, PO2: the reverse, and its control with core.
        records = shipped() + [ROCK]
        self.assertEqual(self.uncovered(records), [
            'Static:rock: Mod (es).esp writes it as Mod.ESP does, and no core plugin writes it; '
            'a mod plugin leaves such a record to its English mod'])
        self.assertEqual(self.uncovered(records, core=CORE_ROCK), [])
        self.assertEqual(self.uncovered(shipped() + [dict(ROCK, mesh='roca.nif')],
                                        [*BUILT[:8], dict(ROCK, mesh='roca.nif')]), [])

    def test_an_equal_line_shipped_is_not_reported(self) -> None:
        built = copy.deepcopy(BUILT)
        built[1] = {'type': 'Dialogue', 'id': 'greet', 'dialogue_type': 'Topic'}
        self.assertEqual(self.uncovered(overlay.records(built, ENGLISH, 300, NO_CORE), built),
                         [])

    def test_a_shipped_world_record_is_reported(self) -> None:
        for record in (HALL, grid('Hall'), LAND, TEXTURE, REGION):
            with self.subTest(type=record['type']):
                found = self.uncovered(shipped() + [record])
                self.assertEqual(len(found), 1, found)
                self.assertIn('Mod (es).esp writes it; a mod plugin leaves every cell', found[0])

    def test_a_shared_cell_still_uses_each_files_masters(self) -> None:
        # The same chair reference now names another master.
        built = [dict(BUILT[0], masters=[['Other.esm', 100]]), *BUILT[1:]]
        self.assertEqual(self.uncovered(shipped(), built), [
            'Reference:int:hall:m.esm:1: Mod.ESP writes it, and neither Mod (es).esp nor the '
            'build does'])

    def test_a_world_record_the_build_holds_otherwise_is_reported(self) -> None:
        # The overlay refuses such a build; here the check sees it alone.
        cases = [
            (3, interior('Hall', [ref('chair', 1, 1, scale=2.0), ref('lamp', 5, 0, scale=3.0)]),
             ['Reference:int:hall:mod.esp:5: Mod.ESP writes it, Mod (es).esp does not, and the '
              'build holds it otherwise']),
            (3, dict(HALL, water_height=5.0),
             ['Cell:int:hall: Mod.ESP writes it, Mod (es).esp does not, and the build holds it '
              'otherwise']),
            (7, dict(REGION, name='Isla'),
             ['Region:isle: Mod.ESP writes it, Mod (es).esp does not, and the build holds it '
              'otherwise']),
            (3, interior('Hall', [ref('chair', 1, 1, scale=2.0)]),
             ['Reference:int:hall:mod.esp:5: Mod.ESP writes it, and neither Mod (es).esp nor the '
              'build does']),
        ]
        for at, changed, want in cases:
            with self.subTest(record=changed):
                built = copy.deepcopy(BUILT)
                built[at] = changed
                self.assertEqual(self.uncovered(shipped(), built), want)


if __name__ == '__main__':
    unittest.main()
