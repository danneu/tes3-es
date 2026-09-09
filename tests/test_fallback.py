"""Behavioral coverage for the Morrowind.ini -> fallback= exporter."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fallback


def full_ini(**overrides: str) -> dict[tuple[str, str], str]:
    values = {(section, key): f"{section}/{key}" for section, key in fallback.TEXT_KEYS}
    for name, value in overrides.items():
        section, key = name.split("__")
        values[(section.replace("_", " "), key)] = value
    return values


class ParseIniTests(unittest.TestCase):
    def test_sections_keys_and_verbatim_values(self) -> None:
        text = "; comment\r\n[Question 1]\r\nQuestion=Un día soleado, ¿sí? \r\n\r\n[Level Up]\r\nLevel2=a=b\r\n"
        self.assertEqual(
            fallback.parse_ini(text),
            {
                ("Question 1", "Question"): "Un día soleado, ¿sí? ",
                ("Level Up", "Level2"): "a=b",
            },
        )

    def test_cp1252_bytes_decode_to_spanish(self) -> None:
        text = "[Level Up]\nLevel2=ma\xf1ana\n".encode("cp1252").decode("cp1252")
        self.assertEqual(fallback.parse_ini(text)[("Level Up", "Level2")], "mañana")


class FallbackLinesTests(unittest.TestCase):
    def test_keys_follow_the_importer_naming(self) -> None:
        lines = fallback.fallback_lines(full_ini(Question_1__AnswerOne="¿Sacas tu daga?"))
        self.assertIn("fallback=Question_1_AnswerOne,¿Sacas tu daga?", lines)
        self.assertIn("fallback=Level_Up_Default,Level Up/Default", lines)
        self.assertEqual(len(lines), 60)

    def test_only_text_keys_are_exported(self) -> None:
        values = full_ini()
        values[("Question 1", "Sound")] = "Vo\\Misc\\CharGen QA1.wav"
        values[("Weather", "Sunrise Time")] = "6"
        joined = "\n".join(fallback.fallback_lines(values))
        self.assertNotIn("Sound", joined)
        self.assertNotIn("Weather", joined)

    def test_a_missing_question_fails_loudly(self) -> None:
        values = full_ini()
        del values[("Question 7", "AnswerThree")]
        with self.assertRaises(KeyError) as ctx:
            fallback.fallback_lines(values)
        self.assertEqual(ctx.exception.args[0], "[Question 7] AnswerThree")


if __name__ == "__main__":
    unittest.main()
