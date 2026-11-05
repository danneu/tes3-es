"""The pronunciation table respells only what is sent (plan/261029-0945/PO1, I1, I2)."""
import tempfile
import unittest
from pathlib import Path

import test_voice_tones
from tools.checks import voice_pronunciations
from tools.voice import baseline, pronounce

ROWS: list[pronounce.Row] = [
    pronounce.Row("Redoran", "Redorán", "ear"),
    pronounce.Row("khajiita", "cajita", "jota"),
    pronounce.Row("khajiitas", "cajitas", "jota"),
]


def write(path: Path, rows: list[pronounce.Row]) -> None:
    lines = ["\t".join(pronounce.HEADER)] + [
        f"{row.written}\t{row.spoken}\t{row.source}" for row in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class RespellTests(unittest.TestCase):
    def test_a_row_matches_whole_words_only(self) -> None:
        self.assertEqual(pronounce.respell("Casa Redoran, redoranes.", ROWS),
                         "Casa Redorán, redoranes.")

    def test_the_replaced_word_keeps_its_capital(self) -> None:
        self.assertEqual(pronounce.respell("Khajiita, eres una khajiita.", ROWS),
                         "Cajita, eres una cajita.")
        # a capitalized spoken form is sent capitalized even for a lowercase word
        self.assertEqual(pronounce.respell("los redoran", ROWS), "los Redorán")

    def test_a_capitalized_spoken_form_is_always_sent_capitalized(self) -> None:
        rows = [pronounce.Row("orca", "Orca", "vocative"),
                pronounce.Row("altmer", "Áltmer", "stress")]
        self.assertEqual(pronounce.respell("Hola, orca. Los altmer, sí.", rows),
                         "Hola, Orca. Los Áltmer, sí.")

    def test_each_inflected_form_hits_its_own_row(self) -> None:
        self.assertEqual(pronounce.respell("khajiitas y khajiita", ROWS), "cajitas y cajita")

    def test_a_missing_table_respells_nothing(self) -> None:
        table = pronounce.Table(Path("/nonexistent/pronunciations.tsv"))
        self.assertEqual(table.respell("Redoran"), "Redoran")

    def test_an_edited_table_is_read_again(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "pronunciations.tsv"
            table = pronounce.Table(path)
            self.assertEqual(table.respell("Redoran"), "Redoran")
            write(path, ROWS[:1])
            self.assertEqual(table.respell("Redoran"), "Redorán")


class GenerateTests(unittest.TestCase):
    """State.generate sends the respelled words and keeps the words as `text`."""

    def setUp(self) -> None:
        test_voice_tones.GenerateTests.setUp(self)  # type: ignore[arg-type]
        entry = self.state._by_path["d/m/Atk_DM001.mp3"]
        entry["spanish"] = "¡Muere, khajiita de Redoran!"
        write(self.bundle.pronunciations.path, ROWS)

    def sent(self) -> str:
        return str(self.state.client.text_to_speech.call_args.args[1])

    def test_the_sent_words_are_respelled_and_the_text_is_not(self) -> None:
        meta = self.state.generate("d/m/Atk_DM001.mp3")
        self.assertEqual(self.sent(), "¡Muere, cajita de Redorán!")
        self.assertEqual(meta["text"], "¡Muere, khajiita de Redoran!")
        self.assertEqual(meta["sent"], "¡Muere, cajita de Redorán!")

    def test_typed_spoken_text_is_respelled_too(self) -> None:
        meta = self.state.generate("d/m/Atk_DM001.mp3", text="Khajiita, vete.")
        self.assertEqual(self.sent(), "Cajita, vete.")
        self.assertEqual(meta["text"], "Khajiita, vete.")

    def test_the_credit_count_counts_the_respelled_words(self) -> None:
        entry = self.state.entry("d/m/Atk_DM001.mp3")
        self.assertEqual(baseline.sent_text(self.state, entry), "¡Muere, cajita de Redorán!")


class CheckTests(unittest.TestCase):
    TEXTS = ["Archimaestre de Redoran.", "Hola, khajiita."]

    def found(self, rows: list[pronounce.Row]) -> list[str]:
        return voice_pronunciations.problems(rows, self.TEXTS)

    def test_a_good_table_passes(self) -> None:
        self.assertEqual(self.found(ROWS[:2]), [])

    def test_an_empty_field_fails(self) -> None:
        self.assertEqual(len(self.found([pronounce.Row("Redoran", "Redorán", "")])), 1)

    def test_a_row_that_changes_nothing_fails(self) -> None:
        self.assertEqual(len(self.found([pronounce.Row("Redoran", "redoran", "ear")])), 1)

    def test_a_row_that_only_capitalizes_passes(self) -> None:
        self.assertEqual(self.found([pronounce.Row("khajiita", "Khajiita", "vocative")]), [])

    def test_a_second_row_for_one_word_fails(self) -> None:
        rows = [ROWS[0], pronounce.Row("redoran", "Rédoran", "ear")]
        self.assertEqual(len(self.found(rows)), 1)

    def test_a_row_no_voiced_line_says_fails(self) -> None:
        # "khajiitas" is no whole word of the texts, though "khajiita" is.
        self.assertEqual(len(self.found([ROWS[2]])), 1)


if __name__ == "__main__":
    unittest.main()
