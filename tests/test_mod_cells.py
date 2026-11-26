"""A mod layer's cells and path grids (plan G7 of
docs/plans/20261023-pfp-replacement-layer.md): the cell model of
tools/mods/merge.py, and a script's hidden ids, whose cell arguments keep
their English names (DEC-0634)."""
from __future__ import annotations

from typing import Any
import unittest

import mod_fixture as fx
from tools.mods import generate, merge

Record = dict[str, Any]


def ref(oid: str, index: int, x: float, master: int = 1, **extra: Any) -> Record:
    out: Record = {'mast_index': master, 'refr_index': index, 'id': oid,
                   'translation': [x, 0.0, 0.0], 'rotation': [0.0, 0.0, 0.0]}
    out.update(extra)
    return out


def cell(name: str, refs: list[Record], grid: tuple[int, int] | None = None,
         deleted: bool = False) -> Record:
    flags = 'HAS_WATER' if grid is not None else 'IS_INTERIOR'
    return {'type': 'Cell', 'flags': 'DELETED' if deleted else '', 'name': name,
            'data': {'flags': flags, 'grid': list(grid or (0, 0))}, 'references': refs}


def grid(name: str, at: tuple[int, int]) -> Record:
    return dict(fx.path_grid(name, at), points=[{'location': [0, 0, 0]}], connections='x')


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
    """The rename hidden_ids asks for: one topic."""

    def addtopic(self, value: str, record: str) -> str:
        return {'Ghostgate': 'Puerta Espiritual'}.get(value, value)


class HiddenIdTests(unittest.TestCase):
    """A script's AddTopic ids through the renames; its cell arguments keep
    their English names."""

    def hidden(self, text: str) -> str:
        return generate.hidden_ids(FakeMaps(), text, 'Script:s')  # type: ignore[arg-type]

    def test_a_bare_topic_id_is_written_quoted(self) -> None:
        self.assertEqual(self.hidden('AddTopic Ghostgate ; Ghostgate'),
                         'AddTopic "Puerta Espiritual" ; Ghostgate')
        self.assertEqual(self.hidden('AddTopic "Ghostgate"'), 'AddTopic "Puerta Espiritual"')

    def test_a_cell_argument_keeps_its_english_name(self) -> None:
        for text in ('ShowMap Ghostgate\r\n;scout; savant;', 'ShowMap "Ghostgate"',
                     'if ( GetPCCell "Ghostgate" == 1 )', 'PositionCell 0 0 0 0 "Ghostgate"'):
            with self.subTest(text=text):
                self.assertEqual(self.hidden(text), text)


if __name__ == '__main__':
    unittest.main()
