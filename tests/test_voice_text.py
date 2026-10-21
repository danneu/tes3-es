"""The voice-text gate: a voiced line says what its Spanish clip says."""
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tools.checks import voice_text
from tools.voice.voice_stale import recorded_texts


def pc(value: int) -> list[dict[str, Any]]:
    return [{"index": 0, "filter_type": "Function", "function": "PcSex", "comparison": "Equal",
             "id": "", "value": {"type": "Integer", "data": value}}]


def line(iid: str, text: str, prev: str = "", sound: str = "Vo\\A\\M\\Hlo_1.mp3",
         filters: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    return {"type": "DialogueInfo", "id": iid, "prev_id": prev, "next_id": "",
            "data": {"dialogue_type": "Voice"}, "speaker_id": "", "sound_path": sound,
            "text": text, "filters": filters or [], "script_text": ""}


class VoiceTextTest(unittest.TestCase):
    def found(self, records: list[dict[str, Any]],
              provenance: dict[str, dict[str, object]]) -> list[tuple[str, str]]:
        with tempfile.TemporaryDirectory() as temporary:
            plugin = Path(temporary) / "p"
            (plugin / "31_Dialogue").mkdir(parents=True)
            head = {"type": "Dialogue", "id": "Hello", "dialogue_type": "Voice"}
            (plugin / "31_Dialogue" / "0001_Hello.json").write_text(
                json.dumps([head] + records, indent=2, ensure_ascii=False), encoding="utf-8")
            found = voice_text.mismatches([plugin], recorded_texts(provenance))
        return [(m.id, m.clip) for m in found]

    def test_the_lookup_folds_case_and_slashes_and_the_voice_tool_normalizes(self) -> None:
        provenance = {"a/m/hlo_1.mp3": {"text": "¡Hola, forastero!"}}
        self.assertEqual(self.found([line("1", "Hola forastero...")], provenance), [])
        self.assertEqual(self.found([line("1", "¡Hola, amigo!")], provenance),
                         [("1", "A/M/Hlo_1.mp3")])

    def test_a_respelled_clip_is_compared_with_its_source_text(self) -> None:
        provenance = {"a/m/Hlo_1.mp3": {"text": "¿Qué quieres, doon-mer?",
                                         "source_text": "¿Qué quieres, dunmer?"}}
        self.assertEqual(self.found([line("1", "¿Qué quieres, dunmer?")], provenance), [])

    def test_a_female_twin_on_the_male_lines_clip_is_checked(self) -> None:
        # Intent: a twin plays its male line's clip (DECISIONS 388(3)), so a
        # feminized twin of a voiced line no longer matches what is heard.
        provenance = {"a/m/Hlo_1.mp3": {"text": "¡Hola, forastero!"}}
        records = [line("1", "¡Hola, forastero!", filters=pc(0)),
                   line("1F", "¡Hola, forastera!", "1", filters=pc(1))]
        self.assertEqual(self.found(records, provenance), [("1F", "A/M/Hlo_1.mp3")])

    def test_a_clip_with_no_stored_text_and_an_unvoiced_line_are_skipped(self) -> None:
        provenance = {"a/m/Hlo_1.mp3": {"marked": True, "reason": "no speech"}}
        records = [line("1", "Otra cosa."), line("2", "Nada.", sound="")]
        self.assertEqual(self.found(records, provenance), [])


if __name__ == "__main__":
    unittest.main()
