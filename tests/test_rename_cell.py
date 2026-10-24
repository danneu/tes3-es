"""rename_cell.py's rename of a cell: the record, its references and its file."""
from __future__ import annotations

import io
import json
from pathlib import Path
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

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
