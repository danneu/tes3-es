"""scripts/sentence_case.py keeps signs that name a cell (DECISIONS 215, 333)."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import sentence_case  # noqa: E402

Record = dict[str, Any]

CELLS: list[Record] = [
    {"type": "Cell", "name": "Balmora, Ocho Platos", "flags": ""},
    {"type": "Cell", "name": "Vivec, Hlaalu, Mercancías Generales", "flags": ""},
    {"type": "Cell", "name": "Balmora, Club Viejo", "flags": "DELETED"},
]


class SignNamesTest(unittest.TestCase):
    def test_place_part_and_canton_order(self) -> None:
        names = sentence_case.sign_names(CELLS)
        self.assertIn("Ocho Platos", names)
        self.assertIn("Mercancías Generales Hlaalu", names)
        self.assertIn("Hlaalu, Mercancías Generales", names)

    def test_deleted_cell_names_no_sign(self) -> None:
        self.assertNotIn("Club Viejo", sentence_case.sign_names(CELLS))


class RunTest(unittest.TestCase):
    def run_pass(self, records: list[Record]) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "records.json").write_text(
                json.dumps(records, ensure_ascii=False), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                sentence_case.main(["sentence_case.py", tmp])
            return out.getvalue()

    def test_sign_keeps_cell_capitals(self) -> None:
        report = self.run_pass(CELLS + [
            {"type": "Activator", "id": "banner_a", "name": "Ocho Platos"},
            {"type": "Activator", "id": "banner_b", "name": "Mercancías Generales Hlaalu"},
        ])
        self.assertNotIn("banner_a", report)
        self.assertNotIn("banner_b", report)

    def test_other_names_still_convert(self) -> None:
        report = self.run_pass(CELLS + [
            {"type": "Activator", "id": "banner_c", "name": "Club Viejo"},
            {"type": "MiscItem", "id": "plate", "name": "Ocho Platos"},
        ])
        self.assertIn("banner_c\tname\tClub Viejo\tClub viejo", report)
        self.assertIn("plate\tname\tOcho Platos\tOcho platos", report)


if __name__ == "__main__":
    unittest.main()
