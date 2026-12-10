"""The voice-text gate: a voiced line says what its Spanish clip says."""
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tools.checks import voice_text
from tools.voice import lines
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
            found = voice_text.mismatches(lines.plugin_files([plugin]), recorded_texts(provenance))
        return [(m.id, m.clip) for m in found]

    def test_the_lookup_folds_case_and_slashes_and_the_voice_tool_normalizes(self) -> None:
        provenance = {"a/m/hlo_1.mp3": {"text": "¡Hola, forastero!"}}
        self.assertEqual(self.found([line("1", "Hola forastero...")], provenance), [])
        self.assertEqual(self.found([line("1", "¡Hola, amigo!")], provenance),
                         [("1", "A/M/Hlo_1.mp3")])

    def test_a_speaker_label_on_a_say_subtitle_is_not_spoken(self) -> None:
        # BILL_FG_Nchurdamz04's subtitle names Larienna; her clip does not.
        script = {"type": "Script", "id": "Nchurdamz04",
                  "text": 'Begin Nchurdamz04\r\nSay "Vo\\Misc\\L_1.wav", '
                          '"Larienna: \'¡Por fin! Una forma de vencer.\'"\r\nEnd'}
        said = recorded_texts({"Misc/L_1.mp3": {"text": "¡Por fin! Una forma de vencer."}})
        self.assertEqual(voice_text.say_mismatches([script], said, {}), [])
        named = recorded_texts({"Misc/L_1.mp3": {"text": "Larienna. ¡Por fin! Una forma de vencer."}})
        self.assertEqual(len(voice_text.say_mismatches([script], named, {})), 1)

    def test_a_say_naming_a_wav_is_held_to_the_mp3_clip_it_plays(self) -> None:
        # DaedraAzura says `Vo\Misc\DA_AzuraIntro1.wav`; the clip is the .mp3.
        script = {"type": "Script", "id": "DaedraAzura",
                  "text": 'Begin DaedraAzura\r\nSay "Vo\\Misc\\DA_1.wav", "Bien hecho."\r\nEnd'}
        provenance = {"Misc/DA_1.mp3": {"text": "Bien hecho, mortal."}}
        found = voice_text.say_mismatches([script], recorded_texts(provenance), {})
        self.assertEqual([(m.id, m.clip) for m in found], [("DaedraAzura", "Misc/DA_1.mp3")])

    def test_a_respelled_clip_is_compared_with_its_source_text(self) -> None:
        provenance = {"a/m/Hlo_1.mp3": {"text": "¿Qué quieres, doon-mer?",
                                         "source_text": "¿Qué quieres, dunmer?"}}
        self.assertEqual(self.found([line("1", "¿Qué quieres, dunmer?")], provenance), [])

    def test_a_female_twin_on_the_male_lines_clip_is_held_to_nothing(self) -> None:
        # Intent: a twin with no clip of its own falls back to its male
        # line's clip (DECISIONS 415), so a feminized twin of a voiced line
        # may differ from it; the male line is still held to its clip.
        provenance = {"a/m/Hlo_1.mp3": {"text": "¡Hola, forastero!"}}
        records = [line("1", "¡Hola, forastero!", filters=pc(0)),
                   line("1F", "¡Hola, forastera!", "1", filters=pc(1))]
        self.assertEqual(self.found(records, provenance), [])
        records[0]["text"] = "¡Hola, amigo!"
        self.assertEqual(self.found(records, provenance), [("1", "A/M/Hlo_1.mp3")])

    def test_a_clip_with_no_stored_text_and_an_unvoiced_line_are_skipped(self) -> None:
        provenance = {"a/m/Hlo_1.mp3": {"marked": True, "reason": "no speech"}}
        records = [line("1", "Otra cosa."), line("2", "Nada.", sound="")]
        self.assertEqual(self.found(records, provenance), [])


class SharedClipTest(unittest.TestCase):
    """Lines of different topics on one sound path read the same: one take
    says one text."""

    def groups(self, texts: list[str], silent: set[str] = set()) -> list[dict[str, str]]:
        with tempfile.TemporaryDirectory() as temporary:
            plugin = Path(temporary) / "p"
            (plugin / "31_Dialogue").mkdir(parents=True)
            for n, text in enumerate(texts):
                head = {"type": "Dialogue", "id": f"T{n}", "dialogue_type": "Voice"}
                (plugin / "31_Dialogue" / f"000{n}_T{n}.json").write_text(
                    json.dumps([head, line(str(n), text)], ensure_ascii=False),
                    encoding="utf-8")
            _found, split = voice_text.problems(lines.plugin_files([plugin]), {}, silent)
        return [group.texts for group in split]

    def test_two_wordings_on_one_clip_fail_and_punctuation_does_not_count(self) -> None:
        self.assertEqual(self.groups(["¡Vete!", "¡Largo!"]), [{"0": "¡Vete!", "1": "¡Largo!"}])
        self.assertEqual(self.groups(["¡Vete! ¡No vuelvas!", "Vete. No vuelvas."]), [])

    def test_cries_and_no_speech_clips_are_excused(self) -> None:
        self.assertEqual(self.groups(["¡Rarrrh!", "¡Oof!", "¡Ja!", "Juah."]), [])
        self.assertEqual(self.groups(["¡Vete!", "¡Largo!"], {"a/m/hlo_1.mp3"}), [])

    def test_a_cry_is_told_from_a_word(self) -> None:
        for cry in ("¡Arrgh!", "¡Aumph!", "¡Hughn!", "¡JA!", "Oooff.", "¡Ejj!"):
            self.assertTrue(voice_text.is_cry(cry), cry)
        for word in ("¡Vete!", "¡Largo!", "¡Márchate!", "¡Ahora muere!", "", "[]"):
            self.assertFalse(voice_text.is_cry(word), word)

    def test_a_bracketed_description_is_a_cry(self) -> None:
        """DEC-0572: a cry is an interjection or a bracket; no take says either."""
        for cry in ("[Gruñe]", "[Gime].", "¡Agh! [Tose]"):
            self.assertTrue(voice_text.is_cry(cry), cry)
        for word in ("[Gime] ¡Vete!", "¡Largo! [Gruñe]"):
            self.assertFalse(voice_text.is_cry(word), word)
        self.assertEqual(self.groups(["¡Arrrgh!", "[Gruñe]"]), [])


class ShapeTest(unittest.TestCase):
    """plan/261023-0940/I1: a provenance entry is a no-speech mark or a
    reviewed clip."""

    def test_marks_and_reviewed_clips_pass(self) -> None:
        self.assertEqual(voice_text.shape_problems({
            "a/m/Hit_1.mp3": {"tool": "none", "reason": "grunt"},
            "a/m/Hit_2.mp3": {"tool": "none", "reason": "grunt", "review": "auto"},
            "a/m/Hlo_1.mp3": {"tool": "elevenlabs", "review": "auto", "text": "Hola."},
            "a/m/Hlo_2.mp3": {"tool": "manual", "review": "approved"},
            "a/m/Hlo_3.mp3": {"tool": "actor", "review": "approved", "text": "Hola."},
        }), [])

    def test_a_clip_with_no_review_fails(self) -> None:
        found = voice_text.shape_problems({"a/m/Hlo_1.mp3": {"tool": "elevenlabs"}})
        self.assertEqual(len(found), 1)
        self.assertIn("a/m/Hlo_1.mp3", found[0])

    def test_an_unknown_tool_or_review_fails(self) -> None:
        self.assertEqual(len(voice_text.shape_problems({
            "a/m/Hlo_1.mp3": {"tool": "tts", "review": "approved"},
            "a/m/Hlo_2.mp3": {"tool": "manual", "review": "heard"},
            "a/m/Hit_1.mp3": {"tool": "none", "review": "heard"},
        })), 3)


if __name__ == "__main__":
    unittest.main()
