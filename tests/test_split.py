"""Behavioral coverage for Spanish filenames and lossless JSON round trips."""

import json
from pathlib import Path
import sys
import tempfile
import unicodedata
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import split


class SafeNameTests(unittest.TestCase):
    def test_preserves_spanish_letters_and_existing_ascii(self) -> None:
        name = "búsqueda_ÁÉÍÓÚÜÑ-áéíóúüñ.AZaz09"
        self.assertEqual(split.safe_name(name), name)

    def test_composed_and_decomposed_spanish_have_same_filename(self) -> None:
        name = "ÁÉÍÓÚÜÑ-áéíóúüñ"
        self.assertEqual(split.safe_name(unicodedata.normalize("NFD", name)), name)

    def test_other_unicode_remains_sanitized(self) -> None:
        for char in ("\u00e0", "\u00e7", "\u00f8", "\u03b1", "\u4e2d", "\U0001f642"):
            with self.subTest(char=char):
                self.assertEqual(split.safe_name(f"a{char}b"), "a_b")

    def test_unsafe_path_punctuation_and_empty_labels(self) -> None:
        self.assertEqual(split.safe_name('búsqueda/\\:*?"<>|\x00\nfinal'),
                         "búsqueda_final")
        self.assertEqual(split.safe_name(" /\\ "), "_")
        self.assertEqual(split.safe_name(""), "_")

    def test_normalizes_before_length_limit(self) -> None:
        self.assertEqual(split.safe_name("n\u0303" * 61), "ñ" * 60)


class SplitRoundTripTests(unittest.TestCase):
    def test_spanish_paths_preserve_records_order_and_resplit_stability(self) -> None:
        records: list[split.Record] = [
            {"type": "Header", "author": "Prueba"},
            {"type": "Cell", "name": "Zaguán del señor"},
            {"type": "PathGrid", "id": "z", "points": [1, 2]},
            {"type": "Cell", "name": "Ático del pingüino"},
            {"type": "PathGrid", "id": "a", "points": [3]},
            {"type": "Dialogue", "id": "última búsqueda"},
            {"type": "DialogueInfo", "id": "first", "text": "¿Dónde está?"},
            {"type": "DialogueInfo", "id": "second", "text": "Aquí."},
            {"type": "Dialogue", "id": "año"},
            {"type": "DialogueInfo", "id": "third", "text": "Sí."},
            {"type": "Dialogue", "id": "an\u0303o"},
            {"type": "DialogueInfo", "id": "fourth", "text": "¡Aún más!"},
        ]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            original = root / "original.json"
            original.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
            first = root / "first"
            joined = root / "joined.json"
            second = root / "second"

            split.split(str(original), str(first))
            expected_paths = {
                "00_Header.json",
                "01_Cell/0000_Zaguán_del_señor.json",
                "01_Cell/0001_Ático_del_pingüino.json",
                "02_Dialogue/0000_última_búsqueda.json",
                "02_Dialogue/0001_año.json",
                "02_Dialogue/0002_año.json",
            }
            self.assertEqual(set(self.snapshot(first)), expected_paths)

            split.join(str(first), str(joined))
            self.assertEqual(json.loads(joined.read_text(encoding="utf-8")), records)
            split.split(str(joined), str(second))
            self.assertEqual(self.snapshot(first), self.snapshot(second))

    @staticmethod
    def snapshot(root: Path) -> dict[str, bytes]:
        # Filesystems can expose decomposed names even when created in NFC.
        return {
            unicodedata.normalize("NFC", path.relative_to(root).as_posix()): path.read_bytes()
            for path in root.rglob("*.json")
        }


if __name__ == "__main__":
    unittest.main()
