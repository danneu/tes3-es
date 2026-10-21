"""voice_stale against a line split by player sex (DECISIONS 388(3))."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from tools.voice import voice_stale


def pc(value: int) -> list[dict[str, Any]]:
    return [{"index": 0, "filter_type": "Function", "function": "PcSex", "comparison": "Equal",
             "id": "", "value": {"type": "Integer", "data": value}}]


def line(iid: str, text: str, prev: str, value: int,
         sound: str = "Vo\\a\\m\\Hlo_1.mp3") -> dict[str, Any]:
    return {"type": "DialogueInfo", "id": iid, "prev_id": prev, "next_id": "",
            "data": {"dialogue_type": "Voice"}, "speaker_id": "", "sound_path": sound,
            "text": text, "filters": pc(value), "script_text": ""}


class FemaleTwinTest(unittest.TestCase):
    def stale(self, male: str, female: str, own: bool = False) -> list[str]:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "p" / "31_Dialogue").mkdir(parents=True)
            records = [{"type": "Dialogue", "id": "Hello", "dialogue_type": "Voice"},
                       line("1", male, "", 0),
                       line("1F", female, "1", 1,
                            "Vo\\a\\m\\Hlo_1F.mp3" if own else "Vo\\a\\m\\Hlo_1.mp3")]
            (root / "p" / "31_Dialogue" / "0001_Hello.json").write_text(json.dumps(records))
            provenance = root / "provenance.json"
            provenance.write_text(json.dumps({"a/m/Hlo_1.mp3": {"text": "¡Hola, forastero!"},
                                              "a/m/Hlo_1F.mp3": {"text": "¡Hola, forastera!"}}))
            out = root / "out.tsv"
            argv = ["voice_stale", str(provenance), str(root / "p"), "--out", str(out)]
            with patch("sys.argv", argv), contextlib.redirect_stderr(io.StringIO()):
                voice_stale.main()
            return [row.split("\t")[1] for row in out.read_text().splitlines()[1:]]

    def test_a_twin_with_its_own_wording_is_not_stale(self) -> None:
        self.assertEqual(self.stale("¡Hola, forastero!", "¡Hola, forastera!"), [])

    def test_a_changed_male_line_is_stale(self) -> None:
        self.assertEqual(self.stale("¡Hola, extranjero!", "¡Hola, forastera!"), ["1"])

    def test_a_twin_on_its_own_path_is_held_to_its_own_clip(self) -> None:
        # DECISIONS 399(3): once it has its own clip, its words are that clip's.
        self.assertEqual(self.stale("¡Hola, forastero!", "¡Hola, forastera!", own=True), [])
        self.assertEqual(self.stale("¡Hola, forastero!", "¡Hola, extranjera!", own=True), ["1F"])


if __name__ == "__main__":
    unittest.main()
