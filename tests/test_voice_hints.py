"""The owner's hints in a take's text: leading ones join the line's
direction, the rest is kept and carried onto reworded Spanish (TOOL-0605)."""
import tempfile
import unittest
from pathlib import Path

from tools.voice import clips, hints, tones


class SplitTests(unittest.TestCase):
    def test_leading_hints_come_off_and_mid_hints_stay_in_the_rest(self) -> None:
        cut = hints.split("[deadpan] Qué gracioso. [condescending] Ahora ponte algo de ropa.",
                          "Qué gracioso. Ahora ponte algo de ropa.")
        self.assertEqual(cut.leading, ["[deadpan]"])
        self.assertEqual(cut.rest, "Qué gracioso. [condescending] Ahora ponte algo de ropa.")
        self.assertEqual(hints.hinted_rest(cut), cut.rest)

    def test_a_take_with_leading_hints_only_keeps_no_hinted_text(self) -> None:
        cut = hints.split("[español] [deadpan] Hace buen tiempo.", "Hace buen tiempo.")
        self.assertEqual(cut.leading, ["[español]", "[deadpan]"])
        self.assertEqual(hints.hinted_rest(cut), "")

    def test_brackets_the_line_itself_holds_are_no_hints(self) -> None:
        cut = hints.split("[Gran bostezo.] Hola. [Gran bostezo.]",
                          "[Gran bostezo.] Hola. [Gran bostezo.]")
        self.assertEqual((cut.leading, cut.mid), ([], 0))
        # One of two copies is the line's; the other is a hint.
        self.assertEqual(hints.hint_spans("[Tos] Hola. [Tos]", "[Tos] Hola."), [(12, 17)])

    def test_a_take_that_replaced_the_lines_own_bracket_keeps_its_whole_text(self) -> None:
        # Sent ahead as a direction, "[Burp]" would repeat the line's "[Eructo.]".
        cut = hints.split("[Burp] Uf. Debería dejar el mazte.",
                          "[Eructo.] Uf. Debería dejar el mazte.")
        self.assertEqual(cut.leading, [])
        self.assertEqual(hints.hinted_rest(cut), "[Burp] Uf. Debería dejar el mazte.")

    def test_a_hand_made_clip_or_mark_has_no_split(self) -> None:
        self.assertIsNone(hints.take_split({"tool": "manual", "text": "[x] Hola."}))
        self.assertIsNone(hints.take_split(None))


class DirectionTests(unittest.TestCase):
    def test_leading_hints_follow_the_takes_direction_once(self) -> None:
        self.assertEqual(
            hints.direction_with("scratchy, deadpan",
                                 ["[Deadpan]", "[mocking,scratchy]", "[guardia roja es un nombre]"]),
            "scratchy,deadpan,mocking,guardia roja es un nombre")

    def test_one_hints_repeated_tags_survive(self) -> None:
        self.assertEqual(hints.direction_with("", ["[Tos, tos, tos.]"]), "Tos,tos,tos.")

    def test_multi_word_hints_are_sent_as_tags(self) -> None:
        from tools.voice.ui import eleven
        direction = hints.direction_with("snob", ["[emphasis on gwars]"])
        self.assertEqual(eleven.directed_text(direction, "Hola.", "eleven_v3"),
                         "[snob, emphasis on gwars] Hola.")


class TransplantTests(unittest.TestCase):
    HINTED = "Qué gracioso. [condescending] Ahora ponte algo de ropa."

    def test_unchanged_spanish_gets_the_saved_text_exactly(self) -> None:
        saved = "Hola forastero,[ cold] ¿cómo estás?"
        moved = hints.transplant(saved, "Hola forastero, ¿cómo estás?")
        self.assertEqual((moved.text, moved.unplaced, moved.dropped), (saved, [], []))

    def test_reworded_spanish_keeps_the_hints_whose_words_survive(self) -> None:
        moved = hints.transplant(self.HINTED, "Muy gracioso. Ahora vístete con algo de ropa.")
        self.assertEqual(moved.text, "Muy gracioso. [condescending] Ahora vístete con algo de ropa.")
        self.assertEqual(moved.unplaced, [])
        # The word after is gone: the hint follows the word before it.
        moved = hints.transplant("¡Qué indignante! [yell] ¡Guardias!", "¡Qué indignante! ¡Socorro!")
        self.assertEqual(moved.text, "¡Qué indignante! [yell] ¡Socorro!")

    def test_a_hint_with_no_word_left_is_unplaced(self) -> None:
        moved = hints.transplant(self.HINTED, "Muy divertido. Vístete.")
        self.assertEqual(moved.text, "Muy divertido. Vístete.")
        self.assertEqual(moved.unplaced, ["[condescending]"])

    def test_a_replaced_bracket_of_the_spanish_is_left_out_and_reported(self) -> None:
        saved = "[Bostezo grande] Hola otra vez, mi amigo. [Bostezo grande]"
        same = hints.transplant(saved, "[Bosteza] Hola otra vez, mi amigo. [Bosteza]")
        self.assertEqual((same.text, same.dropped), (saved, []))
        moved = hints.transplant(saved, "[Bosteza] Hola de nuevo, mi amigo. [Bosteza]")
        self.assertEqual(moved.text, "[Bostezo grande] Hola de nuevo, mi amigo. [Bostezo grande]")
        self.assertEqual(moved.dropped, ["[Bosteza]", "[Bosteza]"])


class TableTests(unittest.TestCase):
    def test_the_hinted_column_round_trips_and_goes_when_empty(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            table = Path(temporary) / "tones.tsv"
            tones.set_override(table, "a/1.mp3", direction="gruff")
            self.assertEqual(table.read_text(encoding="utf-8").splitlines()[0],
                             "path\ttone\tdirection")
            saved = 'del [mocking] "deber solemne".'
            tones.set_override(table, "a/2.mp3", hinted=saved)
            text = table.read_text(encoding="utf-8")
            self.assertIn("path\ttone\tdirection\thinted\n", text)
            self.assertIn(saved, text)  # written as is, unquoted
            self.assertEqual(tones.read_overrides(table)["a/2.mp3"].hinted, saved)
            self.assertEqual(tones.read_overrides(table)["a/1.mp3"], tones.Override("", "gruff"))
            tones.set_override(table, "a/2.mp3", hinted="")
            self.assertEqual(table.read_text(encoding="utf-8"),
                             "path\ttone\tdirection\na/1.mp3\t\tgruff\n")

    def test_restore_take_writes_and_clears_both(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            table = Path(temporary) / "tones.tsv"
            made = {"tool": "elevenlabs", "direction": "sarcastic",
                    "text": "[deadpan] Qué te pasa. [mocking] ¿Te quemaron el bosque?",
                    "source_text": "Qué te pasa. ¿Te quemaron el bosque?"}
            self.assertEqual(clips.restore_take(table, "i/m/Hlo_1.mp3", made),
                             ("sarcastic,deadpan", "Qué te pasa. [mocking] ¿Te quemaron el bosque?"))
            row = tones.read_overrides(table)["i/m/hlo_1.mp3"]
            self.assertEqual((row.direction, row.hinted),
                             ("sarcastic,deadpan", "Qué te pasa. [mocking] ¿Te quemaron el bosque?"))
            plain = {"tool": "elevenlabs", "text": "Hola.", "source_text": "Hola."}
            self.assertEqual(clips.restore_take(table, "i/m/Hlo_1.mp3", plain), ("", ""))
            self.assertEqual(tones.read_overrides(table), {})


if __name__ == "__main__":
    unittest.main()
