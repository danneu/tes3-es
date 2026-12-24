"""Cell rows of the errata log: one reference of an interior (DEC-0626)."""
from __future__ import annotations

import copy
import json
import unittest
from typing import Any

from fixture_layers import write
from test_errata import PFP, LayerFixture

from tools.build import errata as gen
from tools.checks import errata_base as base
from tools.checks import load_order
from tools.mods import generate, merge
from tools.mods.renames import Maps

Record = dict[str, Any]
SHOP = 'Tienda'
KEY_ROW = f'Cell\t{SHOP}\t\treferences[7].key\tnull\t"key_shop"\tw\te'
CORE_FILE = 'morrowind (es).esp'


def door(index: int = 7, mast_index: int = 0, **extra: Any) -> Record:
    return {'mast_index': mast_index, 'refr_index': index, 'id': 'door_a', 'temporary': True,
            'translation': [1.0, 2.0, 3.0], 'rotation': [0.0, 0.0, 0.0], 'lock_level': 50} | extra


def crate(index: int = 8) -> Record:
    return {'mast_index': 0, 'refr_index': index, 'id': 'crate_a', 'temporary': True,
            'translation': [9.0, 9.0, 9.0], 'rotation': [0.0, 0.0, 0.0]}


def cell(name: str, *refs: Record, **extra: Any) -> Record:
    return {'type': 'Cell', 'flags': '', 'name': name,
            'data': {'flags': 'IS_INTERIOR', 'grid': [0, 0]}, 'water_height': 1.0,
            'references': list(refs)} | extra


def head_of(rec: Record) -> Record:
    return {k: rec[k] for k in ('type', 'flags', 'name', 'data')}


class CellFixture(LayerFixture):
    """Core renames an interior and holds its references as its own; the
    master holds the same door at the same place under the English name."""

    MODS = (PFP,)

    def setUp(self) -> None:
        super().setUp()
        self.shop = cell(SHOP, door(), crate())
        self.objects[('Morrowind (es)', '30_Cell/0001_Tienda.json')] = [self.shop]
        self.english['Morrowind'] += [
            cell('Shop', door(mast_index=0), crate()),
            {'type': 'MiscItem', 'flags': '', 'id': 'key_shop', 'name': 'Shop Key'}]
        self.write()

    def kinds(self, *rows: str) -> list[str]:
        self.log(*rows)
        return self.problems()

    def mod_cell(self, *refs: Record, **extra: Any) -> None:
        """The overlay restates the shop: core's file is its third master."""
        self.overlay('pfp', cell(SHOP, *refs, **extra))

    def found(self, layer: str, plugin: list[Record] | None = None) -> list[str]:
        """The `errata-base` problems of one layer's errata as built."""
        out = self.erratas()
        made = gen.plan(gen.read(self.tree.path('core', 'errata')), self.tree.plugin_dirs('core'))
        mods = [] if layer == 'core' else [(layer, gen.on_english(layer))]
        wanted = None if layer == 'core' else {k for k, _r in gen.keyed(out['core'][0])}
        records = plugin if plugin is not None else out[layer][0]
        return [p.kind for p in base.check_errata(records, made, mods, 'core', {}, wanted).problems]


class CellPlanTest(CellFixture):
    def test_the_plugin_carries_the_cells_head_and_the_one_reference(self) -> None:
        self.log(KEY_ROW)
        records, made = gen.generate('core')
        self.assertEqual([r['type'] for r in records], ['Header', 'Cell'])
        # Neither the water height nor the crate: the cell keeps the earlier files'.
        self.assertEqual(records[1], head_of(self.shop) | {
            'references': [door(mast_index=2, key='key_shop')]})
        self.assertEqual(records[0]['masters'][1][0], 'Morrowind (es).esp')
        self.assertEqual(made.used, {2})
        self.assertEqual(self.problems(), [])

    def test_a_row_the_plan_cannot_place_is_refused(self) -> None:
        cases = {
            'missing': [KEY_ROW.replace(SHOP, 'Otra'), KEY_ROW.replace('[7]', '[99]')],
            'field': [KEY_ROW.replace('.key', '.lock_level'), KEY_ROW.replace('"key_shop"', '5'),
                      KEY_ROW.replace('references[7].key', 'name')],
            'core': [KEY_ROW.replace('null', '"key_old"')],
            'same': [KEY_ROW.replace('null', '"key_shop"')],
        }
        for kind, rows in cases.items():
            for line in rows:
                with self.subTest(row=line):
                    self.assertEqual(self.kinds(line)[0], kind)

    def test_a_row_on_an_interior_core_does_not_define_applies_to_the_masters(self) -> None:
        # plan/261112-2155/D8: once core holds no Cell, a row names the master's interior.
        master = self.english['Morrowind'][-2]
        self.log(KEY_ROW.replace(SHOP, 'Shop'))
        records, made = gen.generate('core')
        self.assertEqual(records[1:], [head_of(master) | {
            'references': [door(mast_index=1, key='key_shop')]}])
        self.assertEqual([m[0] for m in records[0]['masters']],
                         ['Morrowind.esm', 'Morrowind (es).esp'])
        self.assertEqual(made.overrides[0].key, (gen.CELL, 'int:shop', 'morrowind.esm#7'))
        self.assertEqual(self.problems(), [])

    def test_core_s_interior_wins_over_the_masters_of_the_same_name(self) -> None:
        self.english['Morrowind'][-2] = cell(SHOP, door(lock_level=10), crate())
        self.write()
        self.log(KEY_ROW)
        records, _made = gen.generate('core')
        self.assertEqual(records[1:], [head_of(self.shop) | {
            'references': [door(mast_index=2, key='key_shop')]}])

    def test_a_name_core_only_deletes_finds_no_master_interior(self) -> None:
        self.objects[('Morrowind (es)', '30_Cell/0002_Shop.json')] = [
            cell('Shop', door(mast_index=1)) | {'flags': 'DELETED'}]
        self.write()
        self.assertEqual(self.kinds(KEY_ROW.replace(SHOP, 'Shop')), ['missing'])

    def test_two_rows_on_one_reference_field_are_a_duplicate(self) -> None:
        self.assertIn('duplicate', self.kinds(KEY_ROW, KEY_ROW))

    def test_the_masters_reference_must_hold_was(self) -> None:
        self.english['Morrowind'][-2] = cell('Shop', door(key='key_shop'))
        self.write()
        self.assertEqual(self.kinds(KEY_ROW), ['english'])
        self.english['Morrowind'][-2] = cell('Shop', door(translation=[0.0, 0.0, 0.0]))
        self.write()
        self.assertEqual(self.kinds(KEY_ROW), ['english'])

    def test_a_key_the_masters_lack_or_a_door_with_no_lock_fails(self) -> None:
        self.assertEqual(self.kinds(KEY_ROW.replace('key_shop', 'key_none')), ['ref'])
        unlocked = door()
        del unlocked['lock_level']
        for records in (self.shop['references'], self.english['Morrowind'][-2]['references']):
            records[0] = copy.deepcopy(unlocked)
        self.write()
        self.assertEqual(self.kinds(KEY_ROW), ['inert'])


class CellErrataTest(CellFixture):
    def test_cores_errata_carries_the_reference_for_its_own_masters(self) -> None:
        self.log(KEY_ROW)
        records, result = self.erratas()['core']
        self.assertEqual(records[1:], [head_of(self.shop) | {
            'references': [door(mast_index=3, key='key_shop')]}])
        self.assertEqual(result.applied, {2})
        self.assertEqual(self.found('core'), [])

    def test_a_mod_errata_recarries_the_reference_the_overlay_defines(self) -> None:
        # The overlay's own change to the door stays; its head of the cell is the last.
        self.log(KEY_ROW)
        cases = {'applied': (door(mast_index=3, lock_level=90),
                             door(mast_index=3, lock_level=90, key='key_shop')),
                 'no-op': (door(mast_index=3, key='key_shop'),
                           door(mast_index=3, key='key_shop')),
                 'yielded': (door(mast_index=3, key='key_other'),
                             door(mast_index=3, key='key_other')),
                 'deleted': (door(mast_index=3, deleted=True), door(mast_index=3, deleted=True))}
        for fate, (mine, carried) in cases.items():
            with self.subTest(fate=fate):
                mod = cell(SHOP, mine, crate(), data={'flags': 'IS_INTERIOR | HAS_WATER',
                                                      'grid': [0, 0]})
                self.overlay('pfp', mod)
                records, result = self.erratas()['pfp']
                self.assertEqual(records[1:], [head_of(mod) | {'references': [carried]}])
                state = {'applied': result.applied, 'no-op': result.noop}.get(fate, result.yielded)
                self.assertEqual(state, {2})
                self.assertEqual(self.found('pfp'), [])

    def test_a_cell_the_overlay_leaves_to_the_english_mod_is_still_recarried(self) -> None:
        # plan/261113-0850/D4, PO4: the English mod relocked the master's door. Restated
        # or left out by the overlay, the mod's errata carries the same door and head.
        self.log(KEY_ROW.replace(SHOP, 'Shop'))
        english = cell('Shop', door(mast_index=2, lock_level=90), crate())
        # Its masters run Tribunal first: its index 2 is the overlay's 1.
        self.english_mod('pfp', english, masters=('Tribunal', 'Morrowind'))
        restated = cell('Shop', door(mast_index=1, lock_level=90), crate() | {'mast_index': 5})
        carried = []
        for overlay in ([restated], []):
            with self.subTest(restated=bool(overlay)):
                self.overlay('pfp', *overlay)
                records, result = self.erratas()['pfp']
                carried.append(records[1:])
                self.assertEqual(result.applied, {2})
                self.assertEqual(self.found('pfp'), [])
        self.assertEqual(carried, 2 * [[head_of(english) | {
            'references': [door(mast_index=1, lock_level=90, key='key_shop')]}]])

    def test_the_replay_judges_the_door_the_overlay_leaves_to_the_english_mod(self) -> None:
        # TOOL-0917: the shipped plugin holds no cell, so a log judged on it
        # alone expected the master's door, without the lock the mod gives it.
        self.log(KEY_ROW.replace(SHOP, 'Shop'))
        self.english_mod('pfp', cell('Shop', door(mast_index=1, lock_level=90)))
        self.overlay('pfp')
        shipped = generate.shipped_json(self.tree, 'pfp').read_text(encoding='utf-8')
        write(generate.built_json(self.tree, 'pfp'), shipped)
        out = self.written()
        self.assertEqual([ref['lock_level'] for ref in out['pfp'][1]['references']], [90])
        maps = Maps(self.tree, 'pfp')
        self.assertEqual(load_order.errata_replays(self.tree, 'pfp', maps), [])
        # An errata that puts the master's lock back is still caught.
        out['pfp'][1]['references'][0]['lock_level'] = 50
        write(gen.plugin_json('pfp'), json.dumps(out['pfp']))
        found = load_order.errata_replays(self.tree, 'pfp', maps)
        self.assertTrue(any('morrowind.esm#7' in line for line in found), found)

    def test_a_reference_the_overlay_adds_or_leaves_alone_brings_no_errata(self) -> None:
        self.log(KEY_ROW)
        self.mod_cell(door(index=7, mast_index=0), crate())
        self.assertEqual(sorted(self.erratas()), ['core'])

    def test_the_pfp_column_reads_the_overlays_reference(self) -> None:
        self.log(KEY_ROW)
        for mine, value in ((door(mast_index=3, key='key_shop'), gen.SAME),
                            (door(mast_index=3, key='key_other'), gen.DIFFERS),
                            (door(mast_index=3), gen.OURS)):
            with self.subTest(value=value):
                self.mod_cell(mine)
                self.assertEqual(self.erratas()['core'][1].pfp, {2: value})


class CellBaseCheckTest(CellFixture):
    def setUp(self) -> None:
        super().setUp()
        self.log(KEY_ROW)
        self.mod_cell(door(mast_index=3))

    def tampered(self, change: Any) -> list[str]:
        plugin = copy.deepcopy(self.erratas()['pfp'][0])
        change(plugin[1])
        return self.found('pfp', plugin)

    def test_the_built_errata_passes(self) -> None:
        self.assertEqual(self.found('pfp'), [])

    def test_a_reference_changed_beyond_its_row_fails(self) -> None:
        def relock(rec: Record) -> None:
            rec['references'][0]['lock_level'] = 1
        self.assertEqual(self.tampered(relock), ['diff'])

    def test_a_reference_without_its_fix_fails(self) -> None:
        def unkey(rec: Record) -> None:
            del rec['references'][0]['key']
        self.assertEqual(self.tampered(unkey), ['diff'])

    def test_a_cell_with_another_head_or_field_fails(self) -> None:
        def rename(rec: Record) -> None:
            rec['data'] = {'flags': 'IS_INTERIOR | HAS_WATER', 'grid': [0, 0]}

        def water(rec: Record) -> None:
            rec['water_height'] = 5.0
        self.assertEqual(self.tampered(rename), ['cell'])
        self.assertEqual(self.tampered(water), ['cell'])

    def test_a_missing_or_stray_reference_fails(self) -> None:
        def drop(rec: Record) -> None:
            rec['references'].clear()

        def stray(rec: Record) -> None:
            rec['references'].append(crate() | {'mast_index': 3})
        self.assertEqual(self.tampered(drop), ['missing'])
        self.assertEqual(self.tampered(stray), ['stray'])


class KeyedTest(CellFixture):
    def test_a_reference_is_keyed_by_its_cell_and_owner_not_its_index(self) -> None:
        head = {'type': 'Header', 'masters': [['A.esm', 1], ['B.esp', 1]]}
        records = [head, cell('Shop', door(mast_index=2), door(index=9, mast_index=0))]
        self.assertEqual(list(gen.keyed(records)),
                         [((gen.CELL, 'int:shop', 'b.esp#7'), gen.bare(door()))])
        self.assertEqual(gen.placed(gen.bare(door()), 'b.esp', ['B.esp', 'A.esm'])['mast_index'], 1)
        with self.assertRaises(gen.ErrataError):
            gen.placed(gen.bare(door()), 'c.esp', ['B.esp'])
        self.assertEqual(list(gen.keyed(records[1:])), [])


class ReplayTest(unittest.TestCase):
    def view(self, mast_index: int, **extra: Any) -> load_order.View:
        ref = merge.Ref(door(mast_index=mast_index, **extra), 'an errata', False)
        return load_order.View([], {}, {}, {'int:shop': ({'name': 'Shop'}, 'an errata',
                                                         {('core.esp', 7): ref})}, {}, {})

    def test_a_reference_is_compared_by_its_refnum_not_its_files_master_index(self) -> None:
        # Two files with other masters write one reference under other indexes.
        self.assertEqual(load_order.differences(self.view(4), self.view(2)), [])
        self.assertEqual(len(load_order.differences(self.view(4), self.view(4, key='k'))), 1)
