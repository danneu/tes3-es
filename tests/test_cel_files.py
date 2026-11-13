"""A layer's `.cel` files, built from its own cell-names table
(plan/261112-1826, plan/261113-0007)."""
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

from fixture_layers import Declared, build, write

from tools import layout
from tools.tree import cel_files

ROOT = Path(__file__).resolve().parent.parent
SMOKE = ROOT / 'docs/research/2-cel-cell-names/experiments/f3-smoke'


def smoke_rows() -> list[tuple[str, str]]:
    """The rows T1's script wrote into the file the game read (research/2/F3)."""
    spec = importlib.util.spec_from_file_location('f3_smoke_build', SMOKE / 'build.py')
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [(key, shown) for key, shown, _ in module.ROWS]


class CelFilesTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tree = build(self.root,
                          Declared('core', masters=['Morrowind', 'Tribunal'],
                                   plugins=[('Morrowind (es)', 'Morrowind'),
                                            ('Tribunal (es)', 'Tribunal')]),
                          Declared('mod', parent='core', mod='M.esp'))
        self.enterContext(layout.override(self.tree))
        self.out = self.root / 'out'

    def table(self, text: str) -> None:
        write(self.tree.place('core', 'cell-names'), text)

    def test_the_rows_of_the_file_the_game_read_give_it_back_byte_for_byte(self) -> None:
        # PO1: a comment line is left out, and the rest is written as the
        # table holds it, in its order.
        rows = smoke_rows()
        self.table('# a comment\n' + ''.join(f'{key}\t{shown}\n' for key, shown in rows))
        cel_files.build('core', self.out)
        self.assertEqual((self.out / 'Morrowind (es).cel').read_bytes(),
                         (SMOKE / 'data' / 'Morrowind (es).cel').read_bytes())

    def test_a_comma_an_apostrophe_and_an_accent_are_written_as_spelled(self) -> None:
        self.table("Arkngthand, Heaven's Gallery\tArkngthand, Galería de los Cielos\n")
        cel_files.build('core', self.out)
        self.assertEqual((self.out / 'Tribunal (es).cel').read_bytes(),
                         b"Arkngthand, Heaven's Gallery\tArkngthand, Galer\xeda de los Cielos\r\n")

    def test_each_build_writes_every_plugins_file_afresh_and_none_without_rows(self) -> None:
        # PO2 (I1, D6).
        self.table('A\tUno\n')
        written = cel_files.build('core', self.out)
        self.assertEqual(sorted(p.name for p in written),
                         ['Morrowind (es).cel', 'Tribunal (es).cel'])
        self.table('A\tUno\nB\tDos\n')
        cel_files.build('core', self.out)
        for name in ('Morrowind (es).cel', 'Tribunal (es).cel'):
            self.assertEqual((self.out / name).read_bytes(), b'A\tUno\r\nB\tDos\r\n')
        self.table('# only a comment\n')
        self.assertEqual(cel_files.build('core', self.out), [])
        self.assertEqual(list(self.out.glob('*.cel')), [])

    def test_a_row_the_reader_cannot_read_fails_the_build_and_writes_nothing(self) -> None:
        # PO3 (I2, D4): `parse` skips the broken row, so a build that went
        # on would drop it from the game unseen.
        self.table('A\tUno\nB\n')
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cel_files.main(['build', '--layer', 'core',
                                             '--out', str(self.out)]), 1)
        self.assertIn('cell-names.tsv:2', stderr.getvalue())
        self.assertEqual(list(self.out.glob('*.cel')), [])

    def test_a_mod_layer_writes_its_own_rows_beside_its_overlay(self) -> None:
        # plan/261113-0007/PO4: OpenMW reads `<content file stem>.cel`, and
        # core's rows load from core's own files.
        self.table('A\tUno\n')
        write(self.tree.place('mod', 'cell-names'), '# why\nM Hall\tSala de M\n')
        self.assertEqual([p.name for p in cel_files.build('mod', self.out)], ['M (es).cel'])
        self.assertEqual((self.out / 'M (es).cel').read_bytes(), b'M Hall\tSala de M\r\n')

    def test_a_mod_layer_without_rows_writes_none_and_removes_a_stale_one(self) -> None:
        self.table('A\tUno\n')
        stale = write(self.out / 'M (es).cel', 'old')
        self.assertEqual(cel_files.build('mod', self.out), [])
        self.assertFalse(stale.exists())
        write(self.out / 'M (es).cel', 'old')
        write(self.tree.place('mod', 'cell-names'), '# no rows yet\n')
        self.assertEqual(cel_files.build('mod', self.out), [])
        self.assertEqual(list(self.out.glob('*.cel')), [])


if __name__ == '__main__':
    unittest.main()
