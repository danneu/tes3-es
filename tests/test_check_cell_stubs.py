"""The DELETED-stub gate: every vanilla RefNum of a renamed interior is deleted."""
from pathlib import Path
import sys
import unittest
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import check_cell_stubs as stubs  # noqa: E402

Record = dict[str, Any]


def ref(index: int, obj: str, mast: int = 0, deleted: bool = False) -> Record:
    out: Record = {'mast_index': mast, 'refr_index': index, 'id': obj,
                   'translation': [1.0, 2.0, 3.0], 'rotation': [0.0, 0.0, 0.0]}
    if deleted:
        out['deleted'] = True
    return out


def cell(name: str, refs: list[Record], deleted: bool = False) -> Record:
    return {'type': 'Cell', 'flags': 'DELETED' if deleted else '', 'name': name,
            'data': {'flags': 'IS_INTERIOR', 'grid': [0, 0]}, 'references': refs}


MW = ('Morrowind.esm', [], [cell('Hall', [ref(1, 'chair'), ref(2, 'table')])])
TR = ('Tribunal.esm', ['Morrowind.esm'], [cell('Hall', [ref(7, 'guard')])])
BM = ('Bloodmoon.esm', ['Morrowind.esm', 'Tribunal.esm'], [cell('Hall', [ref(1, 'lamp')])])
MW_ESP = ['Morrowind.esm']
TR_ESP = ['Morrowind.esm', 'Tribunal.esm']
BM_ESP = ['Morrowind.esm', 'Bloodmoon.esm']


def run(masters: list[tuple[str, list[str], list[Record]]],
        plugins: list[tuple[str, list[str], list[Record]]]) -> tuple[list[str], list[str]]:
    return stubs.check(masters, plugins)


class CellStubsTests(unittest.TestCase):
    def test_complete_stub_passes(self) -> None:
        plugin = ('es.esp', MW_ESP, [cell('Hall', [ref(1, 'chair', 1, True), ref(2, 'table', 1, True)], True)])
        self.assertEqual(run([MW], [plugin]), ([], []))

    def test_missing_refnum_is_flagged(self) -> None:
        plugin = ('es.esp', MW_ESP, [cell('Hall', [ref(1, 'chair', 1, True)], True)])
        missing, orphan = run([MW], [plugin])
        self.assertEqual(len(missing), 1)
        self.assertIn('Morrowind.esm#2 table', missing[0])
        self.assertEqual(orphan, [])

    def test_colliding_indices_from_two_masters_are_not_confused(self) -> None:
        # Morrowind.esm #1 (chair) and Bloodmoon.esm #1 (lamp) share an index.
        mw_stub = ('es.esp', MW_ESP, [cell('Hall', [ref(1, 'chair', 1, True), ref(2, 'table', 1, True)], True)])
        missing, _orphan = run([MW, BM], [mw_stub])
        self.assertEqual(len(missing), 1)
        self.assertIn('Bloodmoon.esm#1 lamp', missing[0])

    def test_later_master_reference_needs_the_plugin_that_masters_it(self) -> None:
        # The Tribunal reference cannot be named by the Morrowind plugin
        # (Asciene Rane in the Grand Council Chambers).
        mw_stub = ('mw.esp', MW_ESP, [cell('Hall', [ref(1, 'chair', 1, True), ref(2, 'table', 1, True)], True)])
        missing, _orphan = run([MW, TR], [mw_stub])
        self.assertEqual(len(missing), 1)
        self.assertIn('Tribunal.esm#7 guard', missing[0])
        tr_stub = ('tr.esp', TR_ESP, [cell('Hall', [ref(7, 'guard', 2, True)], True)])
        self.assertEqual(run([MW, TR], [mw_stub, tr_stub]), ([], []))

    def test_stubs_in_two_plugins_cover_together(self) -> None:
        mw_stub = ('mw.esp', MW_ESP, [cell('Hall', [ref(1, 'chair', 1, True), ref(2, 'table', 1, True)], True)])
        bm_stub = ('bm.esp', BM_ESP, [cell('Hall', [ref(1, 'lamp', 2, True)], True)])
        self.assertEqual(run([MW, BM], [mw_stub, bm_stub]), ([], []))

    def test_empty_vanilla_cell_stays_bare(self) -> None:
        # The Vor Lair cells: nothing in vanilla, nothing to delete.
        empty = ('Bloodmoon.esm', ['Morrowind.esm', 'Tribunal.esm'], [cell('Lair', [])])
        plugin = ('bm.esp', BM_ESP, [cell('Lair', [], True)])
        self.assertEqual(run([empty], [plugin]), ([], []))

    def test_deleted_reference_matching_no_vanilla_is_flagged(self) -> None:
        plugin = ('es.esp', MW_ESP, [cell('Hall', [ref(1, 'chair', 1, True), ref(2, 'table', 1, True),
                                                    ref(9, 'ghost', 1, True), ref(1, 'stool', 1, True)], True)])
        missing, orphan = run([MW], [plugin])
        self.assertEqual(missing, [])
        self.assertEqual(len(orphan), 2)
        self.assertTrue(any('#9 ghost' in line for line in orphan))
        self.assertTrue(any('as stool, vanilla has chair' in line for line in orphan))

    def test_live_clone_is_not_a_stub(self) -> None:
        plugin = ('es.esp', MW_ESP, [cell('Sala', [ref(1, 'chair')])])
        self.assertEqual(run([MW], [plugin]), ([], []))


if __name__ == '__main__':
    unittest.main()
