"""Behavioral coverage for the button drawer (tools/build/buttons.py)."""

from pathlib import Path
import tempfile
import unittest

from tools.build import buttons
from tools.layout import tree


class TableTests(unittest.TestCase):
    def write(self, text: str) -> Path:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'buttons.tsv'
        path.write_text(text, encoding='utf-8')
        return path

    def test_rows_and_their_drawn_size(self) -> None:
        rows = buttons.read_table(self.write('# c\ntx_a\tCerrar\t1\ntx_b\tVer todas\t2\n'))
        self.assertEqual([(b.texture, b.word, b.size) for b in rows],
                         [('tx_a', 'Cerrar', (256, 128)), ('tx_b', 'Ver todas', (512, 128))])

    def test_a_bad_row_names_its_line(self) -> None:
        for text in ('tx_a\tCerrar\n', 'tx_a\tCerrar\t3\n', 'tx_a\t \t1\n'):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, 'buttons.tsv:1'):
                buttons.read_table(self.write(text))

    def test_a_texture_without_a_row_is_named(self) -> None:
        folder = self.write('').parent
        for name in ('tx_menubook_a_idle.dds', 'tx_menubook_b_idle.dds', 'tx_menubook_b_over.dds'):
            (folder / name).write_bytes(b'')
        self.assertEqual(buttons.unlisted(folder, [buttons.Button('tx_menubook_a', 'A', 1)]),
                         ['tx_menubook_b_idle.dds'])

    def test_the_table_draws_every_book_button_the_assets_hold(self) -> None:
        layout = tree()
        table = buttons.read_table(layout.path('core', 'buttons'))
        self.assertEqual(buttons.unlisted(layout.path('core', 'assets') / 'Textures', table), [])


if __name__ == '__main__':
    unittest.main()
