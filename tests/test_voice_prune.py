"""`clips prune`: a take that says its line's old words is deleted; a take
that matches, a promoted take and a take of an unknown path stay."""
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tools.voice import clips
from tools.voice import lines as layer_lines
from tools.voice.ui import store

OLD, NEW, KEEP, OTHER = (f"01a18000-0000-7000-8000-00000000000{n}" for n in range(4))


def line(iid: str, text: str, sound: str = "Vo\\a\\m\\Idl_1.mp3") -> dict[str, Any]:
    return {"type": "DialogueInfo", "id": iid, "prev_id": "", "next_id": "",
            "data": {"dialogue_type": "Voice"}, "speaker_id": "", "sound_path": sound,
            "text": text, "filters": [], "script_text": ""}


class PruneTest(unittest.TestCase):
    def test_only_takes_of_old_words_go(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            plugin = root / "p"
            (plugin / "31_Dialogue").mkdir(parents=True)
            head = {"type": "Dialogue", "id": "Idle", "dialogue_type": "Voice"}
            (plugin / "31_Dialogue" / "0001_Idle.json").write_text(json.dumps(
                [head, line("1", "El amo hizo bien.")], ensure_ascii=False), encoding="utf-8")
            clip_store = store.Store(root / "work")
            takes = {OLD: "El señor hizo bien.", NEW: "¡El amo hizo bien!",
                     KEEP: "El señor hizo bien."}
            for candidate, text in takes.items():
                clip_store.write_candidate("a/m/Idl_1.mp3", candidate, b"mp3",
                                           {"source_text": text})
            clip_store.write_candidate("a/m/Gone_1.mp3", OTHER, b"mp3", {"source_text": "x"})
            clip_store.provenance_path.write_text(json.dumps(
                {"a/m/Idl_1.mp3": {"candidate": KEEP, "text": "El señor hizo bien."}}),
                encoding="utf-8")
            lines = clips.voiced_lines(layer_lines.plugin_files([plugin]))
            self.assertEqual([(key, candidate) for key, candidate, _ in
                              clips.stale_takes(lines, clip_store)],
                             [("a/m/Idl_1.mp3", OLD)])


if __name__ == "__main__":
    unittest.main()
