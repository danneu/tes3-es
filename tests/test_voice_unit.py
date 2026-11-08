"""`voice_unit`: lines join on the twins key, a format twin, a shared sound
path and a player-sex half, never on a written sound; chunks never split a
component. A Script with a voiced Say is a line too (TOOL-0603)."""
import json
from pathlib import Path
import tempfile
import unittest
from typing import Any
from unittest import mock

from tools.edit import prose_report
from tools.runs import voice_unit
from tools.tree.aligned import AlignedRow


def row(iid: str, topic: str, en: str, es: str) -> AlignedRow:
    return AlignedRow(type="DialogueInfo", id=iid, field="text", en=en, es=es, match="",
                      topic=topic, layer="core", scope="core", en_sources=[], es_sources=[])


def info(iid: str, sound: str) -> dict[str, Any]:
    return {"type": "DialogueInfo", "id": iid, "speaker_id": "", "sound_path": sound}


def line(iid: str, bank: str = "b/f", es: str = "x") -> prose_report.Line:
    return prose_report.Line(type="DialogueInfo", id=iid, field="text", es=es, topic="Hello",
                             ttype="Voice", plugin="Morrowind", quest="", order=0, bank=bank)


def script(sid: str, *says: tuple[str, str]) -> prose_report.Line:
    return prose_report.Line(type="Script", id=sid, field="text", es="begin", topic="",
                             ttype="", plugin="Morrowind", quest="", order=0, bank="",
                             says=list(says))


class ScriptLinesTest(unittest.TestCase):
    def test_load_lines_takes_scripts_with_a_voiced_say(self) -> None:
        records = [
            {"type": "Script", "id": "CavernIncarnateDoor",
             "text": 'begin x\nSay "Vo\\Misc\\A2-6_cave_open.mp3", "Abierta."\nend'},
            {"type": "Script", "id": "NoSay", "text": 'begin x\nMessageBox "Hola."\nend'},
            {"type": "Script", "id": "FxSay", "text": 'Say "Fx\\magic\\a.wav", "Zas."'},
            {"type": "Script", "id": "Commented", "text": '; Say "Vo\\Misc\\b.mp3", "No."'}]
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "50_Script.json").write_text(json.dumps(records), encoding="utf-8")
            with mock.patch.object(prose_report, "plugin_of", return_value="Morrowind"):
                lines = prose_report.load_lines([tmp], [], says=True)
                plain = prose_report.load_lines([tmp], [])
        self.assertEqual([(ln.type, ln.id) for ln in lines], [("Script", "CavernIncarnateDoor")])
        self.assertEqual(lines[0].says, [("Vo\\Misc\\A2-6_cave_open.mp3", "Abierta.")])
        self.assertEqual(plain, [])

    def test_a_say_joins_the_lines_playing_its_clip(self) -> None:
        files = [[info("1", "Vo\\Misc\\A2-6_cave_open.mp3"), info("2", "vo\\b\\f\\x.mp3")],
                 [{"type": "Script", "id": "Door",
                   "text": 'Say "Vo\\Misc\\A2-6_cave_open.mp3", "Abierta."'},
                  {"type": "Script", "id": "Other", "text": 'Say "vo\\misc\\a2-6_cave_open.mp3", "A."'}]]
        found = voice_unit.components([], files)
        self.assertEqual(found.find("1"), found.find("script:door"))
        self.assertEqual(found.find("script:door"), found.find("script:other"))
        self.assertNotEqual(found.find("1"), found.find("2"))

    def test_pick_takes_scripts_in_all_their_banks_and_alone(self) -> None:
        found = voice_unit.Components()
        found.join(["script:door", "1"])  # the door plays line 1's clip
        lines = [line("1", "misc"), line("2", "b/f"),
                 script("Door", ("Vo\\Misc\\a.mp3", "Abierta.")),
                 script("Follow", ("Vo\\a\\m\\Flw_AM001.mp3", "¿Adónde vas?")),
                 script("Falling", ("Vo\\w\\m\\Fle_WM005.mp3", "¡AAAUUUGH!"))]
        def ids(bank: str, skip: list[str]) -> list[str]:
            return [ln.id for ln in voice_unit.pick(lines, found, bank, skip)]
        self.assertEqual(ids("all", []), ["1", "2", "Door", "Follow"])
        self.assertEqual(ids("scripts", []), ["1", "Door", "Follow"])
        self.assertEqual(ids("a/m", []), ["Follow"])
        self.assertEqual(ids("all", ["scripts"]), ["2"])


class ComponentsTest(unittest.TestCase):
    def test_joins(self) -> None:
        rows = [row("1", "Hello", "Well, hello there.", "Vaya, hola."),
                row("2", "Hello", "Well, hello there.", "Vaya, hola."),
                row("3", "Intruder", "Get out!", "¡Fuera!"),
                row("4", "Hit", "Ungh!", "¡Ungh!"),
                row("5", "Hit", "Ungh!", "¡Ungh!"),
                row("6", "Hello", "Hi.", "Hola."),
                row("7", "Hello", "Must you speak with ME?", "¿Tienes que hablar CONMIGO?"),
                row("8", "Hello", "Must you speak with me?", "¿Tienes que hablar conmigo?")]
        files = [[{"type": "Dialogue", "id": "Hello", "dialogue_type": "Voice"},
                  info("1", "vo\\b\\f\\Hlo_BF117.mp3"), info("2", "vo\\b\\m\\Hlo_BM117.mp3"),
                  info("3", "vo\\b\\m\\Hlo_BM117.mp3"), info("4", "vo\\b\\f\\Hit_1.mp3"),
                  info("5", "vo\\b\\m\\Hit_1.mp3"), info("6", "vo\\b\\f\\Hlo_6.mp3"),
                  info("6F", "vo\\b\\f\\Hlo_6F.mp3")]]
        found = voice_unit.components(rows, files)
        self.assertEqual(found.find("1"), found.find("2"))  # twins key
        self.assertEqual(found.find("2"), found.find("3"))  # one sound path
        self.assertEqual(found.find("6"), found.find("6f"))  # player-sex half
        self.assertEqual(found.find("7"), found.find("8"))  # format twins
        self.assertNotEqual(found.find("4"), found.find("5"))  # a written sound
        self.assertNotEqual(found.find("1"), found.find("6"))

    def test_pick_all_skips_reviewed_components(self) -> None:
        found = voice_unit.Components()
        found.join(["a", "b"])  # a b/m line that must match a b/f line
        lines = [line("a", "b/m"), line("b", "b/f"), line("c", "b/m"), line("d", "a/f"),
                 line("e", "")]
        self.assertEqual([ln.id for ln in voice_unit.pick(lines, found, "all", ["b/f"])],
                         ["c", "d"])
        self.assertEqual([ln.id for ln in voice_unit.pick(lines, found, "b/m", [])],
                         ["a", "b", "c"])

    def test_pick_only_keeps_components_holding_a_listed_line(self) -> None:
        found = voice_unit.Components()
        found.join(["a", "b"])  # b has a clip; a must read the same
        lines = [line("a", "b/m"), line("b", "b/f"), line("c", "b/m")]
        self.assertEqual([ln.id for ln in voice_unit.pick(lines, found, "all", [], {"b"})],
                         ["a", "b"])

    def test_chunks_keep_components_whole(self) -> None:
        found = voice_unit.Components()
        found.join(["b", "c"])
        packed = voice_unit.chunks([line("a"), line("b"), line("c"), line("d")], found, 2)
        self.assertEqual([[ln.id for ln in chunk] for chunk in packed],
                         [["a"], ["b", "c"], ["d"]])


if __name__ == "__main__":
    unittest.main()
