"""tools/edit/sentence_case.py keeps signs that name a cell (DECISIONS 215, 333)."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from typing import Any

from tools.edit import sentence_case  # noqa: E402

Record = dict[str, Any]

# The masters' cells as the game shows them (tools/tree/cell_names.py#shown).
CELLS: list[str] = ["Balmora, Ocho Platos", "Vivec, Hlaalu, Mercancías Generales"]
# A Spanish Cell record no master cell shows: it names no sign.
RECORD: Record = {"type": "Cell", "name": "Balmora, Club Viejo", "flags": "",
                  "data": {"flags": "IS_INTERIOR"}}


class SignNamesTest(unittest.TestCase):
    def test_place_part_and_canton_order(self) -> None:
        names = sentence_case.sign_names(CELLS)
        self.assertIn("Ocho Platos", names)
        self.assertIn("Mercancías Generales Hlaalu", names)
        self.assertIn("Hlaalu, Mercancías Generales", names)


class RunTest(unittest.TestCase):
    def run_pass(self, records: list[Record]) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp, "src")
            src.mkdir()
            Path(src, "records.json").write_text(
                json.dumps([RECORD, *records], ensure_ascii=False), encoding="utf-8")
            english = Path(tmp, "english.json")
            english.write_text(json.dumps(
                [{"type": "Cell", "name": name, "data": {"flags": "IS_INTERIOR"}}
                 for name in CELLS], ensure_ascii=False), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                sentence_case.main(["sentence_case.py", str(src), "--english", str(english)])
            return out.getvalue()

    def test_sign_keeps_cell_capitals(self) -> None:
        report = self.run_pass([
            {"type": "Activator", "id": "banner_a", "name": "Ocho Platos"},
            {"type": "Activator", "id": "banner_b", "name": "Mercancías Generales Hlaalu"},
        ])
        self.assertNotIn("banner_a", report)
        self.assertNotIn("banner_b", report)

    def test_other_names_still_convert(self) -> None:
        report = self.run_pass([
            {"type": "Activator", "id": "banner_c", "name": "Club Viejo"},
            {"type": "MiscItem", "id": "plate", "name": "Ocho Platos"},
        ])
        self.assertIn("banner_c\tname\tClub Viejo\tClub viejo", report)
        self.assertIn("plate\tname\tOcho Platos\tOcho platos", report)


class NameRowsTest(unittest.TestCase):
    def table(self, text: str) -> str:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name, "case-exceptions.tsv")
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_keep_rows_with_their_lines(self) -> None:
        path = self.table("# comment\nname\tTizona Dorada\tkeep\tGoldbrand\n"
                          "name\tOtra\tconvert\tadvice\ntype\tFaction\tkeep\tnames\n")
        self.assertEqual([(row.line, row.value) for row in sentence_case.name_rows(path)],
                         [(2, "Tizona Dorada")])

    def test_a_row_missing_its_action_tab_is_an_error(self) -> None:
        """Intent: a `name` row whose action is not its own column fails loudly.
        Why it exists: "La Abadía de San Delyn el Sabio" read `keep"el Sabio"...` as
        its action, so sentence case silently ignored the row."""
        path = self.table('name\tLa Abadía\tkeep"el Sabio" is an epithet\n')
        with self.assertRaisesRegex(ValueError, "case-exceptions.tsv:1"):
            sentence_case.name_rows(path)


if __name__ == "__main__":
    unittest.main()
