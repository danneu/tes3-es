"""A mod layer's cells and path grids (plan G7 of
docs/plans/20261023-pfp-replacement-layer.md): the generator, the cell
model of tools/mods/merge.py and the checks that read it."""
from __future__ import annotations

import collections
import copy
import json
from typing import Any
import unittest

import mod_fixture as fx
from fixture_layers import write
from test_mod_layer import Fixture
from tools.checks import cell_parity, check_esm_reverts, load_order, mod_coverage
from tools.mods import cells, generate, merge, overlay
from tools.mods.renames import Maps
from tools.tree import keeps

Record = dict[str, Any]


def ref(oid: str, index: int, x: float, master: int = 1, **extra: Any) -> Record:
    out: Record = {'mast_index': master, 'refr_index': index, 'id': oid,
                   'translation': [x, 0.0, 0.0], 'rotation': [0.0, 0.0, 0.0]}
    out.update(extra)
    return out


def door(index: int, x: float, to: str, master: int = 1) -> Record:
    return ref('door', index, x, master, destination={
        'translation': [0.0, 0.0, 0.0], 'rotation': [0.0, 0.0, 0.0], 'cell': to})


def cell(name: str, refs: list[Record], grid: tuple[int, int] | None = None,
         deleted: bool = False) -> Record:
    flags = 'HAS_WATER' if grid is not None else 'IS_INTERIOR'
    return {'type': 'Cell', 'flags': 'DELETED' if deleted else '', 'name': name,
            'data': {'flags': flags, 'grid': list(grid or (0, 0))}, 'references': refs}


def grid(name: str, at: tuple[int, int]) -> Record:
    return dict(fx.path_grid(name, at), points=[{'location': [0, 0, 0]}], connections='x')


def english() -> list[Record]:
    """The fixture master with a door outside, at grid 1,2, into `Hallway`."""
    return fx.english() + [cell('Rock', [door(5, 9.0, 'Hallway', master=0)], grid=(1, 2))]


def core() -> dict[str, list[Record]]:
    """The fixture's core, whose stubs delete their vanilla references as
    core's do (DEV-CORE-4), and which renames the exterior and its door."""
    out = fx.core()
    out['03_Cell/0000_Hall.json'] = [cell('Hall', [ref('a', 0, 0.0, deleted=True),
                                                   ref('b', 1, 0.0, deleted=True)],
                                          deleted=True)]
    out['03_Cell/0004_Roca.json'] = [cell('Roca', [door(5, 9.0, 'Pasillo')], grid=(1, 2))]
    return out


def mod_cells() -> list[Record]:
    """The mod's records of `Hall` (b moved, a deleted, z added), of the
    exterior (the door moved) and of Hall's path grid."""
    return [cell('Hall', [ref('b', 1, 5.0), ref('a', 0, 0.0, deleted=True),
                          ref('z', 7, 3.0, master=0)]),
            cell('Rock', [door(5, 10.0, 'Hallway')], grid=(1, 2)),
            grid('Hall', (0, 0))]


class CellFixture(Fixture):
    def make_cells(self, extra: list[Record] | None = None, draft: bool = False) -> None:
        self.make(records=fx.source() + (mod_cells() if extra is None else extra),
                  core_files=core(), draft=draft)
        write(self.tree.english(fx.MASTER), json.dumps(english()))

    def world(self, records: list[Record]) -> dict[str, Record]:
        return {f'{r["type"]}:{r.get("name", r.get("cell"))}': r for r in records
                if r['type'] in ('Cell', 'PathGrid')}


class GeneratorTests(CellFixture):
    def test_a_renamed_interior_lands_on_the_clone_with_its_refnums(self) -> None:
        self.make_cells()
        built = self.generate()
        masters = [m[0] for m in built[0]['masters']]
        self.assertEqual(masters, [f'{fx.MASTER}.esm', f'{fx.PLUGIN_DIR}.esp'])
        out = self.world(built)
        self.assertNotIn('Cell:Hall', out)
        refs = [(r['mast_index'], r['refr_index'], r['id'], r.get('deleted', False),
                 r['translation'][0]) for r in out['Cell:Sala']['references']]
        # b and a sit on the clone's RefNums (core's plugin, its index); z
        # keeps the mod's own index.
        self.assertEqual(refs, [(2, 1, 'b', False, 5.0), (2, 0, 'a', True, 0.0),
                                (0, 7, 'z', False, 3.0)])
        self.assertEqual(out['PathGrid:Sala']['cell'], 'Sala')

    def test_an_exterior_and_a_door_take_the_parent_names(self) -> None:
        self.make_cells()
        out = self.world(self.generate())
        roca = out['Cell:Roca']
        self.assertEqual(roca['data']['grid'], [1, 2])
        self.assertEqual(roca['references'][0]['destination']['cell'], 'Pasillo')
        self.assertEqual(roca['references'][0]['translation'][0], 10.0)

    def test_an_exterior_path_grid_takes_the_parent_name_of_its_grid(self) -> None:
        self.make_cells(mod_cells() + [grid('Rock', (1, 2))])
        out = self.world(self.generate())
        self.assertEqual(out['PathGrid:Roca']['data']['grid'], [1, 2])

    def test_the_mapped_keys_name_the_parent_cells(self) -> None:
        self.make_cells()
        maps = Maps(self.tree, 'ed')
        keys = [generate.mapped_key(maps, rec, None) for rec in mod_cells()]
        self.assertEqual(keys, [('Cell', 'int:sala'), ('Cell', 'ext:1,2'),
                                ('PathGrid', 'int:sala')])

    def test_a_vanilla_reference_the_clone_lacks_is_refused(self) -> None:
        records = mod_cells()
        records[0]['references'].append(ref('q', 9, 1.0))
        self.make_cells(records, draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual([(item.record, item.reason) for item in made.refused],
                         [('Cell:Hall', cells.NO_PARTNER)])

    def test_a_mod_that_renames_an_exterior_is_refused(self) -> None:
        records = mod_cells()
        records[1]['name'] = 'Boulder'
        self.make_cells(records, draft=True)
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual([(item.record, item.reason) for item in made.refused],
                         [('Cell:1,2', cells.RENAMED)])

    def test_a_door_to_an_erased_interior_with_no_clone_is_refused(self) -> None:
        records = mod_cells()
        records[1]['references'][0]['destination']['cell'] = 'Attic'
        self.make_cells(records, draft=True)
        files = core()
        files['03_Cell/0005_Attic.json'] = [cell('Attic', [], deleted=True)]
        for inside, recs in files.items():
            write(self.tree.plugin_dirs('core')[0] / inside, json.dumps(recs))
        made = generate.Generator(self.tree, 'ed').run()
        self.assertEqual([(item.record, item.reason) for item in made.refused],
                         [('Cell:1,2', cells.LOST_DOOR)])


class CheckTests(CellFixture):
    """The generated cells pass every check; the English ones, or a changed
    reference, do not."""

    def built(self) -> list[Record]:
        self.make_cells()
        built = self.generate()
        self.write_built(built)
        return built

    def parity(self) -> list[str]:
        return cell_parity.mod_check('ed', keeps.read('/nonexistent', ('kind', 'value', 'note')),
                                     set())

    def test_the_generated_cells_pass(self) -> None:
        self.built()
        self.assertEqual(load_order.problems(self.tree, 'ed')[0], [])
        self.assertEqual(mod_coverage.problems(self.tree, 'ed')[0], [])
        self.assertEqual([f.line() for f in check_esm_reverts.mod_findings('ed')], [])
        self.assertEqual(self.parity(), [])

    def test_shipped_records_without_a_lines_first_copy_fail(self) -> None:
        # plan/261111-1152/E7: both copies of a line share one store key, so
        # only the comparison with the overlay of the built records sees it.
        self.built()
        path = generate.shipped_json(self.tree, 'ed')
        shipped = json.loads(path.read_text())
        first = next(n for n, r in enumerate(shipped) if r.get('prev_id') == overlay.NOWHERE)
        del shipped[first]
        path.write_text(json.dumps(shipped))
        self.assertIn('the shipped records differ from the overlay of the records; run the build',
                      mod_coverage.problems(self.tree, 'ed')[0])

    def test_esm_reverts_counts_the_clone_refnums_and_the_renames(self) -> None:
        self.built()
        tally: collections.Counter[str] = collections.Counter()
        check_esm_reverts.mod_findings('ed', tally)
        # b and a on the clone; Hall's name, Rock's name, the door and the
        # path grid's cell renamed.
        self.assertEqual((tally['clone-ref'], tally['cell-rename']), (2, 4))

    def test_a_changed_reference_or_an_english_door_is_drift(self) -> None:
        built = self.built()
        for change, field in (
                (lambda w: w['Cell:Sala']['references'][0].update(scale=2.0), '.scale'),
                (lambda w: w['Cell:Roca']['references'][0]['destination'].update(cell='Hall'),
                 '.destination.cell')):
            with self.subTest(field=field):
                plugin = copy.deepcopy(built)
                change(self.world(plugin))
                self.write_built(plugin)
                found = [f.line() for f in check_esm_reverts.mod_findings('ed')]
                self.assertEqual(len(found), 1, found)
                self.assertIn(field, found[0])

    def test_a_dropped_or_added_reference_is_drift(self) -> None:
        built = self.built()
        plugin = copy.deepcopy(built)
        refs = self.world(plugin)['Cell:Sala']['references']
        refs.append(ref('w', 8, 2.0, master=0))
        refs.pop(0)
        self.write_built(plugin)
        found = sorted(f.line() for f in check_esm_reverts.mod_findings('ed'))
        self.assertEqual(len(found), 2, found)
        self.assertIn('no source reference', found[0] + found[1])
        self.assertIn('missing', found[0] + found[1])

    def test_cell_parity_fails_an_english_name_or_door(self) -> None:
        built = self.built()
        plugin = copy.deepcopy(built)
        world = self.world(plugin)
        world['Cell:Sala']['name'] = 'Hall'
        world['Cell:Roca']['references'][0]['destination']['cell'] = 'Hallway'
        self.write_built(plugin)
        found = self.parity()
        self.assertEqual(len(found), 2, found)
        self.assertIn('GAINED cell hall', '\n'.join(found))
        self.assertIn('LOST   door pasillo\n  GAINED door hallway', '\n'.join(found))


class LoadOrderTests(CellFixture):
    def check(self, plugin: list[Record]) -> list[str]:
        maps = Maps(self.tree, 'ed')
        records = fx.source() + mod_cells()
        keys = [state for r, d in generate.with_dialogue(records)
                for state in generate.mapped_states(maps, r, d)]
        files = [*maps.english_files, *maps.parent_files, load_order.plugin_file(fx.MOD, plugin)]
        renamed = {'int:' + english for english in maps.world.clones}
        return load_order.world_problems(files, fx.MOD, keys, renamed)

    def test_the_generated_cells_load_under_the_parent_names(self) -> None:
        self.make_cells()
        self.assertEqual(self.check(self.generate()), [])

    def test_the_english_cells_after_core_bring_back_the_english(self) -> None:
        self.make_cells()
        header = self.generate()[0]
        found = self.check([header] + copy.deepcopy(mod_cells()))
        # b comes back to life under the English name, and z with it.
        self.assertIn("the English interior 'hall', which the parent renames, holds 2 "
                      'references the parent leaves out of it', found)
        self.assertIn("Cell:ext:1,2 is named 'Rock'; the parent names it 'Roca'", found)
        self.assertIn('PathGrid:int:sala is not live', found)

    def at_release(self, shipped: list[Record]) -> list[str]:
        """The world problems of the shipped plugin on its English mod,
        which loads right after its masters (plan/261111-1152/D2)."""
        maps = Maps(self.tree, 'ed')
        english, _size = overlay.english_file(self.tree, 'ed')
        records = fx.source() + mod_cells()
        keys = [state for r, d in generate.with_dialogue(records)
                for state in generate.mapped_states(maps, r, d)]
        files = [*maps.english_files, english, *maps.parent_files,
                 load_order.plugin_file(fx.OVERLAY, shipped)]
        renamed = {'int:' + english for english in maps.world.clones}
        return load_order.world_problems(files, fx.OVERLAY, keys, renamed,
                                         frozenset({merge.fold(fx.MOD)}))

    def test_the_overlay_deletes_what_the_english_mod_places_at_release(self) -> None:
        # plan/261111-1152/D3: the English Hall's references come back unless
        # the overlay deletes each under its RefNum.
        self.make_cells()
        shipped = generate.generate(self.tree, 'ed').shipped(self.tree, 'ed')
        self.assertEqual(self.at_release(shipped), [])
        hall = next(r for r in shipped
                    if r['type'] == 'Cell' and merge.cell_key(r) == 'int:hall')
        # Core deletes a and b after the English mod; z is the mod's own.
        hall['references'] = [r for r in hall['references'] if r['id'] != 'z']
        self.assertEqual(self.at_release(shipped), [
            "the English interior 'hall', which the parent renames, holds 1 references the "
            'parent leaves out of it',
            'reference mod.esp#7 is live in 2 cells: int:hall, int:sala'])

    def test_one_refnum_in_two_cells_is_a_problem(self) -> None:
        self.make_cells()
        plugin = self.generate()
        clone = self.world(plugin)['Cell:Sala']
        plugin.append(cell('Pasillo', [copy.deepcopy(clone['references'][0])]))
        found = self.check(plugin)
        self.assertIn('reference m (es).esp#1 is live in 2 cells: int:pasillo, int:sala', found)


class MergeCellTests(unittest.TestCase):
    """The engine's cell merge as tools/mods/merge.py#load_cells models it."""

    def load(self, *files: tuple[str, list[str], list[Record]]) -> merge.Cells:
        return merge.load_cells([merge.File(n, m, r) for n, m, r in files])

    def live(self, cells_: merge.Cells, key: str) -> list[tuple[str, int]]:
        return sorted(cells_.cells[key].live())

    def test_a_later_reference_replaces_or_deletes_by_refnum(self) -> None:
        base = ('M.esm', [], [cell('Hall', [ref('a', 0, 0.0, master=0),
                                            ref('b', 1, 0.0, master=0)])])
        stub = ('P.esp', ['M.esm'], [cell('Hall', [ref('a', 0, 0.0, deleted=True)],
                                          deleted=True)])
        back = ('Q.esp', ['M.esm'], [cell('Hall', [ref('a', 0, 4.0), ref('c', 0, 1.0, 0)])])
        # A DELETED cell still merges: it deletes a, and a later live a is back.
        self.assertEqual(self.live(self.load(base, stub), 'int:hall'), [('m.esm', 1)])
        self.assertEqual(self.live(self.load(base, stub, back), 'int:hall'),
                         [('m.esm', 0), ('m.esm', 1), ('q.esp', 0)])

    def test_a_moved_reference_leaves_its_exterior_for_the_target(self) -> None:
        base = ('M.esm', [], [cell('', [ref('r', 3, 0.0, master=0)], grid=(0, 0))])
        move = ('P.esp', ['M.esm'], [cell('', [ref('r', 3, 1.0, moved_cell=[1, 0])],
                                          grid=(0, 0))])
        state = self.load(base, move)
        self.assertEqual(self.live(state, 'ext:0,0'), [])
        self.assertEqual(self.live(state, 'ext:1,0'), [('m.esm', 3)])
        # With only the target watched, the move still arrives.
        watched = merge.load_cells([merge.File(*base), merge.File(*move)],
                                   frozenset({'ext:1,0'}))
        self.assertEqual(sorted(watched.cells), ['ext:1,0'])
        self.assertEqual(self.live(watched, 'ext:1,0'), [('m.esm', 3)])

    def test_a_path_grid_is_an_interiors_only_when_one_is_loaded(self) -> None:
        state = self.load(('M.esm', [], [cell('Hall', []), grid('Hall', (0, 0)),
                                          grid('Nowhere', (0, 0))]))
        self.assertEqual(sorted(state.grids), ['ext:0,0', 'int:hall'])
        empty = self.load(('M.esm', [], [cell('Hall', []), grid('Hall', (0, 0))]),
                          ('P.esp', ['M.esm'], [dict(grid('Hall', (0, 0)), points=[])]))
        self.assertEqual(empty.grids, {})

    def test_the_refusals_are_the_dialogue_merge_s(self) -> None:
        state = self.load(('M.esm', [], []), ('P.esp', ['Q.esp'], [cell('Hall', [])]))
        self.assertEqual(state.cells, {})
        self.assertIn('P.esp is refused', state.problems[0])


class FakeMaps:
    """The renames hidden_ids asks for: one cell and one topic."""

    def topic(self, value: str) -> str:
        return {'Ghostgate': 'Puerta Espiritual'}.get(value, value)

    def exact_cell(self, value: str) -> str:
        return {'Ghostgate': 'Puerta Espiritual'}.get(value, value)

    def cell(self, value: str, showmap: bool = False) -> str:
        return {'Ghostgate': 'Puerta Espiritual'}.get(value, value)


class HiddenIdTests(unittest.TestCase):
    """A script's cell arguments and AddTopic ids through the renames."""

    def hidden(self, text: str) -> str:
        return generate.hidden_ids(FakeMaps(), text)  # type: ignore[arg-type]

    def test_a_bare_cell_argument_is_written_quoted(self) -> None:
        """Regression: a line with no quote was skipped, so PfP's
        `ShowMap Ghostgate` kept its English cell (cell-parity LOST)."""
        self.assertEqual(self.hidden('ShowMap Ghostgate\r\n;scout; savant;'),
                         'ShowMap "Puerta Espiritual"\r\n;scout; savant;')
        self.assertEqual(self.hidden('ShowMap "Ghostgate"'), 'ShowMap "Puerta Espiritual"')
        self.assertEqual(self.hidden('AddTopic Ghostgate ; Ghostgate'),
                         'AddTopic "Puerta Espiritual" ; Ghostgate')

    def test_a_line_naming_no_rename_is_unchanged(self) -> None:
        self.assertEqual(self.hidden('ShowMap Vivec\r\nset x to 1'), 'ShowMap Vivec\r\nset x to 1')

    def test_a_bare_value_the_engine_cuts_is_an_error(self) -> None:
        with self.assertRaises(generate.MapError):
            self.hidden('ShowMap Ghostgate Fort')


class OwnCellTests(unittest.TestCase):
    """An interior the mod adds, under the layer's own name
    (tools/mods/cells.py#read_own, World.naming)."""

    MASTER = merge.File('M.esm', [], [cell('Hall', [])])
    MOD = [cell('Hall', [door(7, 1.0, 'Shop', master=0)]),
           cell('Shop', [door(8, 2.0, 'Hall', master=0), ref('counter', 9, 3.0, master=0)]),
           dict(fx.path_grid('Shop', (0, 0)))]

    def world(self, own: dict[str, str]) -> cells.World:
        return cells.World([self.MASTER], []).naming(own)

    def test_the_cell_its_grid_and_the_doors_into_it_take_the_layers_name(self) -> None:
        world = self.world({'shop': 'Tienda'})
        hall, _needs = world.cell(self.MOD[0], ['M.esm'])
        shop, _needs = world.cell(self.MOD[1], ['M.esm'])
        grid_rec, _needs = world.path_grid(self.MOD[2])
        self.assertEqual(hall['references'][0]['destination']['cell'], 'Tienda')
        self.assertEqual(shop['name'], 'Tienda')
        # Its references are the mod's own: they keep their RefNums.
        self.assertEqual([(r['mast_index'], r['refr_index']) for r in shop['references']],
                         [(0, 8), (0, 9)])
        self.assertEqual(shop['references'][0]['destination']['cell'], 'Hall')
        self.assertEqual(grid_rec['cell'], 'Tienda')
        self.assertEqual(world.own_keys, frozenset({'int:shop'}))

    def test_the_parents_world_is_left_without_the_name(self) -> None:
        parent = cells.World([self.MASTER], [])
        parent.naming({'shop': 'Tienda'})
        self.assertEqual(parent.interior_name('Shop'), 'Shop')
        self.assertEqual(parent.own_keys, frozenset())

    def test_a_row_may_only_name_an_interior_the_mod_adds_by_a_free_name(self) -> None:
        self.assertEqual(self.world({'shop': 'Tienda'}).own_problems(self.MOD, 'cells.tsv'), [])
        found = self.world({'hall': 'Sala', 'nowhere': 'Nada', 'shop': 'Hall'}).own_problems(
            self.MOD, 'cells.tsv')
        self.assertEqual(len(found), 3)
        self.assertIn("the interior 'hall' is the masters'", found[0])
        self.assertIn("the mod adds no interior 'nowhere'", found[1])
        self.assertIn("the Spanish name 'Hall' of 'shop' is already a cell", found[2])

    def test_the_table_is_one_english_and_one_spanish_name_a_row(self) -> None:
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp, 'cells.tsv')
            self.assertEqual(cells.read_own(path), {})
            path.write_text('# a comment\nShop, Old\tTienda vieja\n', encoding='utf-8')
            self.assertEqual(cells.read_own(path), {'shop, old': 'Tienda vieja'})
            path.write_text('Shop\n', encoding='utf-8')
            with self.assertRaises(cells.MapError):
                cells.read_own(path)
            path.write_text('Shop\tA\nshop\tB\n', encoding='utf-8')
            with self.assertRaises(cells.MapError):
                cells.read_own(path)


if __name__ == '__main__':
    unittest.main()
