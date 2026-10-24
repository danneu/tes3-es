"""rename_cell.py's rename of a cell: the record, its references and its file."""
from __future__ import annotations

import io
import json
from pathlib import Path
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

from tools import layout
from tools.edit import rename_cell

Record = dict[str, Any]


def cell(name: str, door_to: str = '') -> Record:
    refs = [{'destination': {'cell': door_to}}] if door_to else []
    return {'type': 'Cell', 'flags': '', 'name': name, 'references': refs}


class RenameCellTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.plugin = Path(temporary.name) / 'Morrowind (es)'
        self.cells = self.plugin / '30_Cell'
        self.cells.mkdir(parents=True)
        (self.cells / '0001_hoyo_de_prueba_de_ken.json').write_text(
            json.dumps([cell('hoyo de prueba de Ken')]), encoding='utf-8')
        (self.cells / '0002_Balmora.json').write_text(
            json.dumps([cell('Balmora', door_to='hoyo de prueba de Ken')]), encoding='utf-8')

    def run_main(self, old: str, new: str) -> int | str | None:
        with patch('sys.stdout', new=io.StringIO()):
            try:
                rename_cell.main(['rename_cell.py', old, new, str(self.plugin)])
            except SystemExit as exit:
                return exit.code
        return None

    def test_a_case_only_rename_renames_the_cell_its_doors_and_its_file(self) -> None:
        """Regression (618ceff6): "Hoyo de prueba de Ken" was refused as the
        same name, and its record and file were edited by hand."""
        self.assertEqual(self.run_main('hoyo de prueba de Ken', 'Hoyo de prueba de Ken'), 0)
        self.assertEqual(sorted(p.name for p in self.cells.iterdir()),
                         ['0001_Hoyo_de_prueba_de_Ken.json', '0002_Balmora.json'])
        renamed = json.loads((self.cells / '0001_Hoyo_de_prueba_de_Ken.json')
                             .read_text(encoding='utf-8'))
        self.assertEqual(renamed[0]['name'], 'Hoyo de prueba de Ken')
        door = json.loads((self.cells / '0002_Balmora.json').read_text(encoding='utf-8'))
        self.assertEqual(door[0]['references'][0]['destination']['cell'],
                         'Hoyo de prueba de Ken')

    def test_the_same_name_is_refused(self) -> None:
        self.assertEqual(self.run_main('hoyo de prueba de Ken', 'hoyo de prueba de Ken'), 1)
        self.assertIn('0001_hoyo_de_prueba_de_ken.json',
                      [p.name for p in self.cells.iterdir()])


if __name__ == '__main__':
    unittest.main()

class KeepRowsTests(unittest.TestCase):
    """The keep rows that name a Spanish cell follow it, or they go stale
    and fail their check."""

    KEEPS = {
        'cell-refs-keep': 'Script a\thoyo de prueba de Ken\tn\nScript b\thoyo\tn\n',
        'cell-parity-keep': 'spanish\tShowMap hoyo de prueba de Ken\tn\n'
                            'spanish\thoyo de prueba\tn\n'
                            'record\tCell hoyo de prueba de Ken\tn\n'
                            'record\tDialogueInfo 7\tn\n'
                            'english\thoyo de prueba de Ken\tn\n',
    }

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        layout.write_layer(root, 'core', None, ['Morrowind'], [('Morrowind (es)', 'Morrowind')])
        self.layout = layout.Tree(root)
        fixture = layout.override(self.layout)
        fixture.__enter__()
        self.addCleanup(fixture.__exit__, None, None, None)
        self.plugin = self.layout.plugin_dirs('core')[0]
        cells = self.plugin / '30_Cell'
        cells.mkdir(parents=True)
        (cells / '0001_hoyo_de_prueba_de_ken.json').write_text(
            json.dumps([cell('hoyo de prueba de Ken')]), encoding='utf-8')
        for part, rows in self.KEEPS.items():
            path = self.layout.place('core', part)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('# a comment naming hoyo de prueba de Ken\n' + rows, encoding='utf-8')

    def keep(self, part: str) -> str:
        text = self.layout.place('core', part).read_text(encoding='utf-8')
        return text.removeprefix('# a comment naming hoyo de prueba de Ken\n')

    def run_main(self, *args: str) -> tuple[int | str | None, str]:
        with patch('sys.stdout', new=io.StringIO()) as out:
            try:
                rename_cell.main(['rename_cell.py', *args, str(self.plugin)])
            except SystemExit as exit:
                return exit.code, out.getvalue()
        return None, out.getvalue()

    def test_every_row_naming_the_whole_cell_follows_it(self) -> None:
        code, out = self.run_main('hoyo de prueba de Ken', 'Hoyo de prueba de Ken')
        self.assertEqual(code, 0, out)
        # A prefix is reported, never edited; an English value stays English.
        self.assertEqual(self.keep('cell-refs-keep'),
                         'Script a\tHoyo de prueba de Ken\tn\nScript b\thoyo\tn\n')
        self.assertEqual(self.keep('cell-parity-keep'),
                         'spanish\tShowMap Hoyo de prueba de Ken\tn\n'
                         'spanish\thoyo de prueba\tn\n'
                         'record\tCell Hoyo de prueba de Ken\tn\n'
                         'record\tDialogueInfo 7\tn\n'
                         'english\thoyo de prueba de Ken\tn\n')
        self.assertIn('keep rows updated: 3', out)

    def test_a_dry_run_writes_no_row(self) -> None:
        code, out = self.run_main('--dry-run', 'hoyo de prueba de Ken', 'Hoyo de prueba de Ken')
        self.assertEqual(code, 0, out)
        self.assertEqual(self.keep('cell-refs-keep'), self.KEEPS['cell-refs-keep'])
        self.assertIn('keep rows to update: 3', out)

    def test_a_refused_rename_moves_no_row(self) -> None:
        code, _out = self.run_main('hoyo de prueba de Ken', 'hoyo de prueba de Ken')
        self.assertEqual(code, 1)
        self.assertEqual(self.keep('cell-parity-keep'), self.KEEPS['cell-parity-keep'])
