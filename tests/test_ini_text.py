"""Behavioral coverage for the Morrowind.ini <-> JSON mirror."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fallback
import ini_text


def sample_ini() -> bytes:
    lines = ["[General]\r\nSkip=1\r\n"]
    lines.append("[Level Up]\r\n" + "".join(f"Level{n}=nivel {n}\r\n" for n in range(2, 21)) + "Default=por defecto\r\n")
    for n in range(1, 11):
        lines.append(f"[Question {n}]\r\nQuestion=pregunta {n}\r\nAnswerOne=uno\r\nAnswerTwo=dos\r\n"
                     f"AnswerThree=tres\r\nSound=Vo\\Misc\\CharGen QA{n}.wav\r\n")
    return "".join(lines).encode("cp1252")


class RoundTripTests(unittest.TestCase):
    def test_unpack_then_pack_is_byte_identical(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            ini = Path(d) / "Morrowind.ini"
            ini.write_bytes(sample_ini())
            out = Path(d) / "ini.json"
            ini_text.unpack(ini, out)
            records = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(len(records), 60)
            self.assertEqual(records[-1], {
                "type": "Ini", "id": "Question_10_AnswerThree",
                "section": "Question 10", "key": "AnswerThree", "text": "tres"})
            ini_text.pack(out, ini)
            self.assertEqual(ini.read_bytes(), sample_ini())

    def test_pack_rewrites_only_the_edited_value(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            ini = Path(d) / "Morrowind.ini"
            ini.write_bytes(sample_ini())
            out = Path(d) / "ini.json"
            ini_text.unpack(ini, out)
            records = json.loads(out.read_text(encoding="utf-8"))
            records[0]["text"] = "Hoy despertaste con un nuevo propósito, ¿no?"
            out.write_text(json.dumps(records), encoding="utf-8")
            ini_text.pack(out, ini)
            expected = sample_ini().replace(b"Level2=nivel 2", "Level2=Hoy despertaste con un nuevo propósito, ¿no?".encode("cp1252"))
            self.assertEqual(ini.read_bytes(), expected)

    def test_pack_refuses_an_ini_missing_a_key(self) -> None:
        records = [{"type": "Ini", "section": "Question 3", "key": "AnswerTwo", "text": "x"}]
        with self.assertRaises(KeyError):
            ini_text.pack_text("[Question 3]\r\nQuestion=q\r\n", records)


class BatchTests(unittest.TestCase):
    def test_batch_pairs_english_with_spanish(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            es = Path(d) / "es.ini"
            es.write_bytes(sample_ini())
            en = Path(d) / "en.ini"
            en.write_bytes(sample_ini().replace(b"pregunta 1", b"question 1"))
            src = Path(d) / "ini.json"
            ini_text.unpack(es, src)
            out = Path(d) / "batch.json"
            ini_text.batch(src, en, out)
            items = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(len(items), 60)
            q1 = next(i for i in items if i["id"] == "Question_1_Question")
            self.assertEqual((q1["en"], q1["es"], q1["field"]), ("question 1", "pregunta 1", "text"))
            self.assertEqual(q1["meta"], {"section": "Question 1", "key": "Question"})


if __name__ == "__main__":
    unittest.main()
