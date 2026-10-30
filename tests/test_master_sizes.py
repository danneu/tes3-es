import tempfile
import unittest
from pathlib import Path

from tools.build.master_sizes import MissingMaster, fill


class FillTests(unittest.TestCase):
    def test_a_spanish_master_gets_its_built_size(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'Morrowind (es).esp').write_bytes(b'x' * 7)
            header = {'masters': [['Morrowind.esm', 79837557], ['Morrowind (es).esp', 0]]}
            self.assertEqual(fill(header, Path(tmp)), 1)
            self.assertEqual(header['masters'], [['Morrowind.esm', 79837557],
                                                 ['Morrowind (es).esp', 7]])

    def test_an_unbuilt_master_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(MissingMaster):
                fill({'masters': [['Morrowind (es).esp', 0]]}, Path(tmp))


if __name__ == '__main__':
    unittest.main()
