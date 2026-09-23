"""Same-speaker twin drift: which groups count and which are deliberate."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import twin_drift  # noqa: E402

HEADER = "type\tid\tfield\ten\tes\tmatch\ttopic\tlayer\tscope\ten_sources\tes_sources\n"


def row(iid: str, en: str, es: str) -> str:
    return f"DialogueInfo\t{iid}\ttext\t{en}\t{es}\tid\tt\tcore\tcore\t\t\n"


class TwinDriftTests(unittest.TestCase):
    def groups(self, rows: list[str], who: dict[str, str]) -> list[twin_drift.Group]:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + "".join(rows))
        self.addCleanup(os.unlink, f.name)
        return twin_drift.groups(f.name, who)

    def test_one_speaker_two_wordings_is_one_group(self) -> None:
        found = self.groups([
            row("1", "Very well. Carry on.", "Muy bien. Continúa."),
            row("2", "Very well. Carry on.", "De acuerdo. Continúa."),
            row("3", "Very well. Carry on.", "Muy bien. Continúa."),
        ], {"1": "synnolian", "2": "synnolian", "3": "synnolian"})
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][2]["Muy bien. Continúa."], ["1", "3"])

    def test_different_speakers_and_unfiltered_lines_do_not_count(self) -> None:
        found = self.groups([
            row("1", "Very well. Carry on.", "Muy bien. Continúa."),
            row("2", "Very well. Carry on.", "De acuerdo. Continúa."),
            row("3", "Very well. Carry on.", "Adelante."),
        ], {"1": "a", "2": "b", "3": ""})
        self.assertEqual(found, [])

    def test_barks_and_gender_variants_are_deliberate(self) -> None:
        found = self.groups([
            row("1", "Groan.", "¡Nnngh!"),
            row("2", "Groan.", "¡Ugh!"),
            row("3", "You look tired, friend.", "Pareces cansado, amigo."),
            row("4", "You look tired, friend.", "Pareces cansada, amiga."),
        ], {"1": "x", "2": "x", "3": "x", "4": "x"})
        self.assertEqual(found, [])

    def test_accent_slips_count(self) -> None:
        found = self.groups([
            row("1", "Where is it?", "¿Dónde está?"),
            row("2", "Where is it?", "¿Donde está?"),
        ], {"1": "x", "2": "x"})
        self.assertEqual(len(found), 1)


if __name__ == "__main__":
    unittest.main()
