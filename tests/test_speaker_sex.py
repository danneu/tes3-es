"""The speaker-sex check: masculine words about a speaker a woman can be."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tools.checks import speaker_sex
from tools.tree import keeps

VOCABULARY = {"apotecaria", "orgullosa", "ocupada", "lenta", "hacienda", "lista",
              "sanadora", "gondolera", "campeona", "maestra", "mejora"}


def npc(nid: str, female: bool, klass: str = "Miner", faction: str = "",
        rank: int = 0, script: str = "") -> dict[str, Any]:
    return {"type": "Npc", "id": nid, "name": nid, "race": "Dark Elf", "class": klass,
            "faction": faction, "script": script,
            "npc_flags": "FEMALE | AUTO_CALCULATE" if female else "AUTO_CALCULATE",
            "data": {"rank": rank}}


def info(iid: str, text: str, sex: str = "Any", **fields: Any) -> dict[str, Any]:
    rec: dict[str, Any] = {"type": "DialogueInfo", "id": iid, "flags": "", "text": text,
                           "data": {"speaker_sex": sex, "speaker_rank": -1},
                           "speaker_id": "", "speaker_race": "", "speaker_class": "",
                           "speaker_faction": "", "speaker_cell": "", "filters": []}
    rec.update(fields)
    return rec


def not_filter(kind: str, name: str, value: int) -> dict[str, Any]:
    return {"index": 0, "filter_type": kind, "function": kind, "comparison": "Equal",
            "id": name, "value": {"type": "Integer", "data": value}}


class WordsTest(unittest.TestCase):
    def test_masculine_words_about_the_speaker(self) -> None:
        for text, found in (
                ("Soy apotecario. Vendo pociones.", ["Soy apotecario"]),
                ("No soy orgulloso.", ["soy orgulloso"]),
                ("Ahora mismo no estoy ocupado.", ["estoy ocupado"]),
                ("Fue por ser listo y prudente.", ["por ser listo"]),
                ("Soy un durmiente, uno entre miles.", ["Soy un durmiente"]),
                ("Encantado de conocerte.", ["Encantado"]),
                ("Lo hice yo mismo.", ["yo mismo"]),
                ("Estoy haciendo negocios.", []),
                ("Soy un poco torpe.", []),
                ("Es un placer conocerte.", []),
                ("Soy oráculo del Culto Imperial.", []),
                ("Estoy libre.", []),
                # Agent nouns in "-or" and "-ón" (the release audit's "Soy sanador").
                ("Soy sanador, pero no conozco la cura.", ["Soy sanador"]),
                ("Soy campeón del clan.", ["Soy campeón"]),
                ("Soy mejor que tú.", []),
                # "soy el" and a name set off by a comma before "el".
                ("Soy el maestro %Name.", ["Soy el maestro"]),
                ("Soy el que manda.", []),
                ("Soy %Name, el gondolero.", ["Soy %Name, el gondolero"]),
                ("Me llamo Dalse Adren, el gondolero.", ["Me llamo Dalse Adren, el gondolero"]),
                ("Soy %Name, el de siempre.", [])):
            with self.subTest(text=text):
                self.assertEqual(speaker_sex.masculine_self(text, VOCABULARY), found)


class SpeakerTest(unittest.TestCase):
    def people(self) -> speaker_sex.World:
        world, _lines = speaker_sex.world([("P", [
            npc("Ann", True), npc("Bob", False), npc("Cid", False, klass="Smith"),
            npc("Dee", True, klass="Guard", faction="Legion", rank=2, script="deescript"),
            {"type": "Script", "id": "deescript", "text": "begin x\nshort talked\nend"},
            {"type": "Cell", "name": "Balmora, Casa", "references": [{"id": "Ann"}]},
            {"type": "Cell", "name": "", "region": "Ascadian Isles Region",
             "references": [{"id": "Bob"}]}])])
        return world

    def test_who_can_say_a_line(self) -> None:
        people = self.people()
        for rec, female in (
                (info("1", "x", speaker_id="Ann"), True),
                (info("2", "x", speaker_id="Bob"), False),
                (info("3", "x", speaker_id="creature"), False),
                (info("4", "x"), True),
                (info("5", "x", sex="Male"), False),
                (info("6", "x", speaker_class="Smith"), False),
                (info("7", "x", speaker_faction="Legion"), True),
                (info("8", "x", speaker_faction="Legion", data={"speaker_sex": "Any",
                                                                "speaker_rank": 3}), False),
                (info("9", "x", speaker_cell="balmora"), True),
                (info("10", "x", speaker_cell="Ascadian"), False),
                (info("11", "x", filters=[not_filter("NotClass", "Miner", 1),
                                          not_filter("NotClass", "Guard", 1)]), False),
                (info("12", "x", filters=[not_filter("NotClass", "Guard", 0)]), True),
                (info("13", "x", filters=[not_filter("NotId", "Ann", 1),
                                          not_filter("NotId", "Dee", 1)]), False),
                # OpenMW never compares a Not- function's value: NotId Dee
                # keeps Dee out whatever the value, so no woman is left.
                (info("16", "x", speaker_class="Guard",
                      filters=[not_filter("NotId", "Dee", 0)]), False),
                (info("17", "x", filters=[not_filter("NotClass", "Miner", 0)]), True),
                (info("14", "x", filters=[not_filter("Local", "talked", 1)]), True),
                (info("15", "x", filters=[not_filter("Local", "other", 1)]), False)):
            with self.subTest(id=rec["id"]):
                self.assertEqual(speaker_sex.female_speaker(rec, people), female)


class ShadowTest(unittest.TestCase):
    def test_a_line_after_a_female_line_under_its_conditions_is_hers_never(self) -> None:
        female = info("1", "Soy la maestra.", sex="Female", speaker_faction="Telvanni")
        same = info("2", "Soy el maestro.", speaker_faction="Telvanni")
        other = info("3", "Soy el maestro.", speaker_faction="Redoran")
        before = info("4", "Soy el maestro.", speaker_faction="Hlaalu")
        later = info("5", "Soy la maestra.", sex="Female", speaker_faction="Hlaalu")
        self.assertEqual(speaker_sex.shadowed([before, female, same, other, later]), [same])


class PlacementTest(unittest.TestCase):
    def test_an_npc_no_spanish_cell_holds_is_placed_by_the_masters(self) -> None:
        people, _lines = speaker_sex.world([("P", [
            npc("Dalse", True, klass="Gondolier"), npc("Ann", True),
            {"type": "Cell", "name": "Balmora", "references": [{"id": "Ann"}]}])])
        speaker_sex.place_from_masters(people, [[
            {"type": "Cell", "name": "Vivec", "references": [{"id": "Dalse"}, {"id": "Ann"}]}]])
        self.assertEqual(people.npcs["dalse"].cells, {"vivec"})
        self.assertEqual(people.npcs["ann"].cells, {"balmora"})
        line = info("1", "Soy %Name, el gondolero.", speaker_class="Gondolier",
                    speaker_cell="Vivec")
        self.assertTrue(speaker_sex.female_speaker(line, people))


class FindingsTest(unittest.TestCase):
    def test_findings_read_the_plugins_and_the_keep_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugin = Path(tmp) / "Morrowind (es)"
            (plugin / "31_Dialogue").mkdir(parents=True)
            (plugin / "19_Npc.json").write_text(json.dumps([npc("Ann", True)]),
                                                encoding="utf-8")
            (plugin / "31_Dialogue" / "0001_oficio.json").write_text(json.dumps([
                {"type": "Dialogue", "id": "oficio", "dialogue_type": "Topic"},
                info("1", "Soy apotecario."),
                info("2", "Soy apotecario.", sex="Male"),
                info("3", "Soy apotecaria.", sex="Female"),
                info("4", "Es un placer conocerte, amigo; ¿no eras tú un servidor?")]),
                encoding="utf-8")
            (plugin / "31_Dialogue" / "0002_j.json").write_text(json.dumps([
                {"type": "Dialogue", "id": "diario", "dialogue_type": "Journal"},
                info("5", "Estoy seguro de que lo hice.")]), encoding="utf-8")
            found = speaker_sex.findings([plugin])
            self.assertEqual([(f.plugin, f.id, f.topic, f.words) for f in found],
                             [("Morrowind (es)", "1", "oficio", ("Soy apotecario",))])
            keep_path = os.path.join(tmp, "keep.tsv")
            with open(keep_path, "w", encoding="utf-8") as stream:
                stream.write("# id\ttopic\tspanish\tnote\n"
                             "1\toficio\tSoy apotecario.\ta fixture\n"
                             "9\toficio\tSoy apotecario.\tstale\n")
            lines, problems, stale = speaker_sex.report(found, speaker_sex.read_keep(keep_path))
            self.assertEqual((problems, stale), (0, 1))
            self.assertEqual(lines[-1], "speaker-sex: 0 problems, 1 stale (1 kept)")
            # The row is pinned to the Spanish judged: a rewording is judged afresh.
            with open(keep_path, "w", encoding="utf-8") as stream:
                stream.write("# id\ttopic\tspanish\tnote\n"
                             "1\toficio\tSoy boticario.\ta fixture\n")
            lines, problems, stale = speaker_sex.report(found, speaker_sex.read_keep(keep_path))
            self.assertEqual((problems, stale), (1, 1))


if __name__ == "__main__":
    unittest.main()
