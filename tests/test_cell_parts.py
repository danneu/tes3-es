"""The cell-part rule (tools/tree/cell_parts.py, plan/261126-1044/PO5): one
English part of a cell name shows one Spanish part along a layer's chain,
save a kept difference in kind."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import mod_fixture as fx
from fixture_layers import Declared, build, write
from tools import layout
from tools.mods import cells
from tools.tree import cell_names, cell_parts, keeps
from tools.tree.cell_parts import Cell

CORE = [Cell('core', 'Balmora, Guild of Mages', 'Balmora, Gremio de Magos'),
        Cell('core', 'Ald-ruhn, Guild of Mages', 'Ald-ruhn, Gremio de Magos'),
        Cell('core', 'Arkngthand, Hall', 'Arkngthand, Salón')]


class Judge(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def kept(self, layer: str, *rows: str) -> dict[str, keeps.Keeps]:
        path = self.dir / f'{layer}.tsv'
        path.write_text('# ' + '\t'.join(cell_parts.COLUMNS) + '\n'
                        + ''.join(row + '\n' for row in rows), encoding='utf-8')
        return {layer: keeps.read(str(path), cell_parts.COLUMNS, pinned=('spanish',))}

    def judge(self, *mine: Cell, kept: dict[str, keeps.Keeps] | None = None,
              layer: str = 'td') -> cell_parts.Judgment:
        return cell_parts.judge([*CORE, *mine], layer, kept or {})

    def test_a_part_shown_as_the_ancestors_show_it_passes(self) -> None:
        found = self.judge(Cell('td', 'Ebon Tower, Guild of Mages', 'Torre de Ébano, Gremio de Magos'))
        self.assertEqual(found.problems, [])

    def test_a_part_shown_another_way_than_the_ancestors_is_refused(self) -> None:
        found = self.judge(Cell('td', 'Ebon Tower, Guild of Mages', 'Torre de Ébano, Gremio de magos'))
        self.assertEqual([p.kind for p in found.problems], ['part'])
        self.assertIn("'Gremio de Magos'", found.problems[0].detail)

    def test_a_cell_with_no_row_shows_its_english_and_is_refused(self) -> None:
        found = self.judge(Cell('td', 'Ebon Tower, Guild of Mages', 'Ebon Tower, Guild of Mages'))
        self.assertEqual([p.where for p in found.problems], ["'Ebon Tower, Guild of Mages'"])

    def test_one_layer_showing_a_part_two_ways_is_refused_with_no_ancestor(self) -> None:
        found = self.judge(Cell('td', 'Old Keep, Vault', 'Viejo Torreón, Bóveda'),
                           Cell('td', 'New Keep, Vault', 'Nuevo Torreón, Cripta'))
        self.assertEqual([p.kind for p in found.problems], ['part'])

    def test_a_kept_difference_in_kind_passes_and_a_child_must_declare_its_own(self) -> None:
        cell = Cell('td', 'Ebon Tower, Hall', 'Torre de Ébano, Sala')
        kept = self.kept('td', 'Ebon Tower, Hall\tHall\tSala\tan institution, DEC-0631')
        self.assertEqual(self.judge(cell, kept=kept).problems, [])
        child = Cell('tr', 'Old Ebonheart, Hall', 'Viejo Ebonheart, Sala')
        found = cell_parts.judge([*CORE, cell, child], 'tr', kept).problems
        self.assertEqual([p.kind for p in found], ['part'])
        kept.update(self.kept('tr', 'Old Ebonheart, Hall\tHall\tSala\tan institution too'))
        self.assertEqual(cell_parts.judge([*CORE, cell, child], 'tr', kept).problems, [])

    def test_a_keep_row_that_excuses_nothing_is_stale(self) -> None:
        cell = Cell('td', 'Ebon Tower, Hall', 'Torre de Ébano, Salón')
        for row in ('Ebon Tower, Hall\tHall\tSalón\tsame as core',     # no difference
                    'Ebon Tower, Hall\tHall\tSala\tpinned to old text'):  # text moved on
            with self.subTest(row=row):
                found = self.judge(cell, kept=self.kept('td', row))
                self.assertEqual([p.kind for p in found.problems], ['stale'])
        # A needless row stays stale beside a real one that keeps the part split.
        other = Cell('td', 'Old Keep, Hall', 'Viejo Torreón, Sala')
        kept = self.kept('td', 'Ebon Tower, Hall\tHall\tSalón\tsame as core',
                         'Old Keep, Hall\tHall\tSala\ta ruin room')
        found = self.judge(cell, other, kept=kept)
        self.assertEqual([(p.kind, p.where) for p in found.problems], [('stale', 'td.tsv:2')])
        # A row on a form an ancestor already shows unkept is needed by
        # nothing, even where the ancestors show the part two ways.
        split = Cell('core', 'Ald Sotha, Hall', 'Ald Sotha, Sala')
        sala = Cell('td', 'Old Keep, Hall', 'Viejo Torreón, Sala')
        found = cell_parts.judge([*CORE, split, sala], 'td',
                                 self.kept('td', 'Old Keep, Hall\tHall\tSala\tsame as Ald Sotha'))
        self.assertEqual([p.kind for p in found.problems], ['stale'])

    def test_a_part_every_cell_keeps_still_has_one_form_that_needs_no_row(self) -> None:
        halls = [Cell('core', 'A, Hall', 'A, Sala'), Cell('core', 'B, Hall', 'B, Salón'),
                 Cell('core', 'C, Hall', 'C, Salón')]
        kept = self.kept('core', 'A, Hall\tHall\tSala\tan institution',
                         'B, Hall\tHall\tSalón\ta ruin room', 'C, Hall\tHall\tSalón\ta ruin room')
        found = cell_parts.judge(halls, 'core', kept)
        self.assertEqual([(p.kind, p.where) for p in found.problems],
                         [('stale', 'core.tsv:3'), ('stale', 'core.tsv:4')])
        # A child is held to that form, never let off by the ancestor's rows.
        english = Cell('td', 'D, Hall', 'D, Hall')
        self.assertEqual([p.kind for p in cell_parts.judge([*halls, english], 'td', kept).problems],
                         ['part'])

    def test_a_layer_that_keeps_every_form_needs_no_row_for_one_its_ancestors_show(self) -> None:
        core = [Cell('core', 'A, Hall', 'A, Sala'), Cell('core', 'B, Hall', 'B, Salón')]
        td = [Cell('td', 'X, Hall', 'X, Sala'), Cell('td', 'Y, Hall', 'Y, Salón')]
        kept = self.kept('td', 'X, Hall\tHall\tSala\tan institution', 'Y, Hall\tHall\tSalón\ta ruin')
        found = cell_parts.judge([*core, *td], 'td', kept).problems
        self.assertEqual([(p.kind, p.where) for p in found], [('stale', 'td.tsv:2')])

    def test_a_child_is_held_to_the_form_its_ancestors_gates_leave(self) -> None:
        # Core keeps its one Hall as Sala, which its gate leaves unkept; TD
        # keeps Salón twice against it, each row needed.
        core = [Cell('core', 'A, Hall', 'A, Sala')]
        td = [Cell('td', 'X, Hall', 'X, Salón'), Cell('td', 'Y, Hall', 'Y, Salón')]
        kept = {**self.kept('core', 'A, Hall\tHall\tSala\tan institution'),
                **self.kept('td', 'X, Hall\tHall\tSalón\ta ruin', 'Y, Hall\tHall\tSalón\ta ruin')}
        self.assertEqual([p.kind for p in cell_parts.judge(core, 'core', kept).problems], ['stale'])
        self.assertEqual(cell_parts.judge([*core, *td], 'td', kept).problems, [])
        for form, kinds in (('Sala', []), ('Salón', ['part'])):
            with self.subTest(form=form):
                child = Cell('tr', 'Z, Hall', f'Z, {form}')
                found = cell_parts.judge([*core, *td, child], 'tr', kept).problems
                self.assertEqual([p.kind for p in found], kinds)

    def test_an_ancestors_split_is_the_ancestors_finding_not_its_childs(self) -> None:
        split = Cell('core', 'Ald Sotha, Hall', 'Ald Sotha, Sala')
        child = Cell('td', 'Ebon Tower, Hall', 'Torre de Ébano, Salón')
        self.assertEqual(cell_parts.judge([*CORE, split, child], 'td', {}).problems, [])
        self.assertEqual([p.kind for p in cell_parts.judge([*CORE, split], 'core', {}).problems],
                         ['part'])

    def test_a_cell_split_otherwise_in_spanish_is_counted_not_judged(self) -> None:
        found = self.judge(Cell('td', 'Nchuleft Ruin', 'Nchuleft, Ruinas'))
        self.assertEqual((found.problems, found.unpaired), ([], ['Nchuleft Ruin']))


class ChainGate(unittest.TestCase):
    """The `cell-names` gate on `tr`, on `td` on core, judges each cell by
    the name the chain's tables show for it, on the real entry point."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tree = build(Path(temp.name),
                          Declared('core', masters=[fx.MASTER], plugins=[(fx.PLUGIN_DIR, fx.MASTER)]),
                          Declared('td', parent='core', mod='TD.esm'),
                          Declared('tr', parent='td', mod='TR.esm'),
                          Declared('fa', parent='tr', mod='Fa.esp'))
        override = layout.override(self.tree)
        override.__enter__()
        self.addCleanup(override.__exit__, None, None, None)
        write(self.tree.english(fx.MASTER), json.dumps(fx.english()))
        write(self.tree.place('core', 'cell-names'), 'Hall\tSalón\n')
        head = fx.header([[f'{fx.MASTER}.esm', 100]])
        fx.write_source(self.tree, 'td', [head, fx.interior('TD Keep, Hall', [])])
        fx.write_source(self.tree, 'tr', [head, fx.interior('TR Keep, Hall', [])])
        fx.write_source(self.tree, 'fa', [head])
        write(self.tree.place('td', 'cell-names'), 'TD Keep, Hall\tTorreón TD, Salón\n')

    def gate(self, layer: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cell_names.main(['check', '--layer', layer])
        return code, out.getvalue()

    def test_a_cell_the_chain_shows_in_english_fails_until_its_row_agrees(self) -> None:
        self.assertEqual(self.gate('td')[0], 0)
        code, out = self.gate('tr')
        self.assertEqual(code, 1)
        self.assertIn("part 'TR Keep, Hall'", out)
        write(self.tree.place('tr', 'cell-names'), 'TR Keep, Hall\tTorreón TR, Salón\n')
        self.assertEqual(self.gate('tr'), (0, 'cell-names: 0 cells split otherwise in Spanish, '
                                               'their parts not judged\n'
                                               'cell-names: 0 problems, 1 rows\n'))

    def test_a_cell_an_ancestor_names_first_is_the_ancestors_whatever_its_case(self) -> None:
        # TD shows "Hall" two ways; TR edits TD's cell, spelled otherwise.
        fx.write_source(self.tree, 'td', [fx.header([[f'{fx.MASTER}.esm', 100]]),
                                          fx.interior('TD Keep, Hall', []),
                                          fx.interior('TD Tower, Hall', [])])
        write(self.tree.place('td', 'cell-names'),
              'TD Keep, Hall\tTorreón TD, Salón\nTD Tower, Hall\tTorre TD, Sala\n')
        fx.write_source(self.tree, 'tr', [fx.header([[f'{fx.MASTER}.esm', 100]]),
                                          fx.interior('td tower, hall', []),
                                          fx.interior('TR Keep, Hall', [])])
        write(self.tree.place('tr', 'cell-names'), 'TR Keep, Hall\tTorreón TR, Salón\n')
        code, out = self.gate('td')
        self.assertEqual(code, 1)
        self.assertIn("part 'TD Keep, Hall'", out)
        self.assertEqual(self.gate('tr')[0], 0)

    def test_two_layers_no_player_loads_together_may_row_one_cell(self) -> None:
        # Rebirth ships its own Firemoth: each table names the same cell.
        head = fx.header([[f'{fx.MASTER}.esm', 100]])
        for without, codes in (([], (1, 1)), (['fm'], (0, 0))):
            with self.subTest(without=without):
                tree = build(self.tree.root, Declared('fm', parent='core', mod='FM.esp'),
                             Declared('rb', parent='core', mod='RB.esp', bundle=False,
                                      without=without))
                with layout.override(tree):
                    for layer in ('fm', 'rb'):
                        fx.write_source(tree, layer, [head, fx.interior('Fort, Hall', [])])
                        write(tree.place(layer, 'cell-names'), 'Fort, Hall\tFuerte, Salón\n')
                    found = {layer: self.gate(layer) for layer in ('fm', 'rb')}
                    self.assertEqual((found['fm'][0], found['rb'][0]), codes, found)
                    self.assertEqual("is a key of layer fm's table" in found['rb'][1],
                                     not without)
                    # The batch's dry run judges against the same tables.
                    self.assertEqual('fort, hall' in cells.load_chain(tree, 'rb').held,
                                     not without)

    def test_a_mod_with_no_cell_and_no_table_passes_unread(self) -> None:
        # A master dump nobody can parse: the early pass must not read it.
        write(self.tree.english(fx.MASTER), 'not json')
        self.assertEqual(self.gate('fa')[0], 0)


if __name__ == '__main__':
    unittest.main()
