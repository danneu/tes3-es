"""Behavioral coverage for the scroll-map redrawer (tools/build/bookart.py)."""

from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock

from tools.build import bookart
from tools.layout import tree


class TableTests(unittest.TestCase):
    def write(self, text: str) -> Path:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / 'bookart.tsv'
        path.write_text(text, encoding='utf-8')
        return path

    def test_rows_group_by_map_and_labels_keep_their_anchor(self) -> None:
        maps = bookart.read_table(self.write(
            '# c\nm1\terase\t1 2 3 4\tto X\nm1\tlabel\t5 6 11 10 middle\ta|X\n'
            'm2\tarrow\t1 1 2 2\teast\n'))
        self.assertEqual(list(maps), ['m1', 'm2'])
        label = maps['m1'][1]
        self.assertEqual((label.numbers, label.anchor, label.lines),
                         ((5.0, 6.0, 11.0, 10.0), 'middle', ['a', 'X']))

    def test_a_label_may_end_with_its_style(self) -> None:
        maps = bookart.read_table(self.write(
            'm\ttext\t1 2 12 12 middle glow\tPiedra del sol\nm\tlabel\t1 2 12 12 start\tX\n'))
        self.assertEqual([(row.anchor, row.style) for row in maps['m']],
                         [('middle', 'glow'), ('start', '')])

    def test_a_bad_row_names_its_line(self) -> None:
        for text in ('m\terase\t1 2 3\tx\n', 'm\tpaint\t1 2 3 4\tx\n',
                     'm\tlabel\t1 2 3 4\tx\n', 'm\tlabel\t1 2 3 4 left\tx\n',
                     'm\tscrub\t1 2 3 four\tx\n', 'm\terase\t1 2 3 4\t \n'):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, 'bookart.tsv:1'):
                bookart.read_table(self.write(text))


class NameTests(unittest.TestCase):
    def test_a_label_names_its_place_without_the_direction(self) -> None:
        self.assertEqual(bookart.place('a la|Puerta|Espiritual'), 'Puerta Espiritual')
        self.assertEqual(bookart.place('a Vivec'), 'Vivec')
        self.assertEqual(bookart.place('Ald\'ruhn'), 'Ald\'ruhn')

    def test_a_tag_finds_its_map_as_openmw_does(self) -> None:
        maps = {'balmoraregion_377_253', 'theempire_377_253'}
        self.assertEqual(bookart.shown('BalmoraRegion_377_253.tga', '377', '253', maps),
                         'balmoraregion_377_253')
        # OpenMW appends the box size to a name it cannot find.
        self.assertEqual(bookart.shown('theempire.tga', '377', '253', maps), 'theempire_377_253')
        self.assertIsNone(bookart.shown('theempire.tga', '300', '200', maps))
        self.assertIsNone(bookart.shown('MoragTong.tga', '96', '96', maps))

    def test_a_retagged_map_is_named_outright_in_its_new_box(self) -> None:
        self.assertEqual(bookart.retag('<IMG SRC="theempire.tga" WIDTH="377" HEIGHT="253">',
                                       'theempire_377_253', (377, 188)),
                         '<IMG SRC="theempire_377_253.tga" WIDTH="377" HEIGHT="188">')


class ArrowTests(unittest.TestCase):
    def test_a_north_arrow_leans_east_about_its_middle(self) -> None:
        x0, y0, x1, y1 = bookart.tilted((10, 20, 10, 0))
        self.assertAlmostEqual((x0 + x1) / 2, 10)
        self.assertAlmostEqual((y0 + y1) / 2, 10)
        self.assertGreater(x1, x0)
        self.assertAlmostEqual(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5, 20)


class SizeTests(unittest.TestCase):
    def test_the_box_keeps_the_crop_shape_within_the_scroll(self) -> None:
        self.assertEqual(bookart.fit((0, 0, 1312, 1024)), (274, 214))
        self.assertEqual(bookart.fit((0, 0, 2048, 1024)), (377, 188))

    def test_the_texture_is_a_power_of_two_twice_the_box(self) -> None:
        self.assertEqual(bookart.texture_size((274, 214)), (1024, 512))
        self.assertEqual(bookart.texture_size((256, 128)), (512, 256))


class EdgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # Reads the real font: tools/checks/cache.py#layer_files keys it (TOOL-0790).
        layout = tree()
        cls.font = bookart.Font(layout.path(layout.ordered()[0].id, 'font').with_suffix('.ttf'))

    def label(self, x: float, y: float, anchor: str, text: str) -> bookart.Row:
        return bookart.Row('m', 'label', (x, y, 10, 10), anchor, text, 7)

    def test_a_label_inside_the_map_passes(self) -> None:
        self.assertEqual(bookart.off_map([self.label(5, 15, 'start', 'Fuerte|Moonmoth')],
                                         self.font, 100, 50), [])

    def test_a_label_past_any_edge_names_its_line(self) -> None:
        for row in (self.label(95, 15, 'start', 'Moonmoth'),     # right
                    self.label(5, 15, 'middle', 'Moonmoth'),     # left
                    self.label(5, 3, 'start', 'Fuerte'),         # top
                    self.label(5, 40, 'start', 'Fuerte|Moonmoth')):  # its second line, bottom
            with self.subTest(row=row):
                self.assertEqual(bookart.off_map([row], self.font, 100, 50),
                                 [f'bookart.tsv:7: "{row.text}" runs past the 100x50 map'])

    def test_arrows_and_clearing_rows_are_not_measured(self) -> None:
        row = bookart.Row('m', 'erase', (90, 40, 120, 60), '', 'to Vivec', 1)
        self.assertEqual(bookart.off_map([row], self.font, 100, 50), [])


class ClearTests(unittest.TestCase):
    def test_erase_takes_letters_inside_and_leaves_lines_and_dots(self) -> None:
        width, height = 20, 12
        alpha = bytearray(width * height)

        def ink(x: int, y: int) -> None:
            alpha[y * width + x] = 255

        for y in range(2, 8):       # a letter's stem, wholly inside the box
            ink(4, y)
        for x in range(0, 20):      # a coast crossing the box
            ink(x, 10)
        ink(8, 4)                   # a road dot inside the box
        row = bookart.Row('m', 'erase', (1, 1, 12, 11), '', 'to X', 1)
        bookart.clear(alpha, width, height, [row])
        self.assertEqual([alpha[y * width + 4] for y in range(2, 8)], [0] * 6)
        self.assertEqual([alpha[10 * width + x] for x in range(20)], [255] * 20)
        self.assertEqual(alpha[4 * width + 8], 255)

    def test_scrub_and_keep_clear_every_pixel_of_their_box(self) -> None:
        width, height = 6, 6
        for kind in ('scrub', 'keep'):
            alpha = bytearray([255] * (width * height))
            bookart.clear(alpha, width, height, [bookart.Row('m', kind, (1, 1, 2, 2), '', 'x', 1)])
            self.assertEqual(sum(1 for a in alpha if a == 0), 4, kind)


class SvgTests(unittest.TestCase):
    def test_each_svg_renders_to_its_own_path_in_a_size_that_fits_its_shape(self) -> None:
        calls: list[tuple[str, ...]] = []
        sizes: list[tuple[int, int]] = []

        def render(source: str, size: tuple[int, int], scratch: Path, name: str) -> Path:
            sizes.append(size)
            return scratch / f'{name}.png'

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'svg/TIC').mkdir(parents=True)
            (root / 'svg/TIC/sword_es.svg').write_text('<svg viewBox="0 0 1000 1000"/>')
            with mock.patch.object(bookart, 'render', render), \
                    mock.patch.object(bookart, 'run', lambda *args: calls.append(args) or b''):
                drawn = bookart.draw_svgs(root / 'svg', root / 'out', root)
            self.assertEqual(drawn, [('TIC/sword_es.dds', (214, 214))])
            self.assertEqual(sizes, [(512, 512)])
            self.assertEqual(calls[0][-1], str(root / 'out/TIC/sword_es.dds'))


class ArchiveTests(unittest.TestCase):
    def test_a_file_is_read_from_a_morrowind_bsa(self) -> None:
        files = {'bookart\\a.dds': b'AAAA', 'bookart\\map.dds': b'map bytes'}
        names = b''.join(name.encode() + b'\0' for name in files)
        offsets, at = [], 0
        for name in files:
            offsets.append(at)
            at += len(name) + 1
        records, data, at = [], b'', 0
        for body in files.values():
            records += [len(body), at]
            data += body
            at += len(body)
        count = len(files)
        hash_offset = 12 * count + len(names)
        blob = (struct.pack('<III', 0x100, hash_offset, count)
                + struct.pack(f'<{2 * count}I', *records)
                + struct.pack(f'<{count}I', *offsets) + names + b'\0' * (8 * count) + data)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'Test.bsa'
            path.write_bytes(blob)
            self.assertEqual(bookart.archived(path, 'bookart\\map.dds'), b'map bytes')
            self.assertIsNone(bookart.archived(path, 'bookart\\none.dds'))


if __name__ == '__main__':
    unittest.main()
