"""The speaker-sex check: masculine words about a speaker a woman can be."""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

from fixture_esp import Script, plugin
from fixture_layers import Declared, build, write
import mod_fixture as fx
from tools.checks import cache, inspector, speaker_sex
from tools.layout import Tree
from tools.tree import keeps

HAVE_TOOL = shutil.which(inspector.PROGRAM) is not None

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

    def test_an_infinitive_or_an_object_pronoun_still_describes_the_speaker(self) -> None:
        # The Codex pass's misses: core 130208973669912037 "temo quedar
        # atrapado" and 1638734833268324166 "me pone nervioso".
        vocabulary = VOCABULARY | {"atrapada", "nerviosa", "preocupada", "segura", "obligada",
                                   "preparada", "primera", "tranquila", "baja", "aprecia",
                                   "verla"}
        for text, found in (
                ("Temo quedar atrapado en alguna pelea.", ["Temo quedar atrapado"]),
                ("Quiero estar seguro de eso.", ["Quiero estar seguro"]),
                ("Al principio tengo que ser muy lento.", ["tengo que ser muy lento"]),
                ("NO verlo me pone nervioso.", ["me pone nervioso"]),
                ("Esto me tiene preocupado.", ["me tiene preocupado"]),
                ("Lo que me pone nervioso es el lago.", ["me pone nervioso"]),
                ("Me veo obligado a pedírtelo.", ["Me veo obligado"]),
                ("Me pongo nervioso cuando llueve.", ["Me pongo nervioso"]),
                # Not the speaker: another person, the third person, a thing.
                ("Vas a quedar atrapado.", []),
                ("Podría estar preocupado.", []),
                ("No quiero pensar en lo que me tienen preparado.", []),
                ("Ven a verme primero.", []),
                ("Me deja solo.", []),
                ("Eso me deja tranquilo.", ["me deja tranquilo"]),
                # TR's false hits: a preposition, a noun, an infinitive.
                ("Me pusieron bajo arresto.", []),
                ("Allí me tienen mucho aprecio.", []),
                ("No me dejaron verlo.", [])):
            with self.subTest(text=text):
                self.assertEqual(speaker_sex.masculine_self(text, vocabulary), found)


class SpeakerTest(unittest.TestCase):
    def people(self) -> speaker_sex.World:
        world, _lines = speaker_sex.world([("P", [
            npc("Ann", True), npc("Bob", False), npc("Cid", False, klass="Smith"),
            npc("Dee", True, klass="Guard", faction="Legion", rank=2, script="DeeScript"),
            {"type": "Cell", "name": "Balmora, Casa", "references": [{"id": "Ann"}]},
            {"type": "Cell", "name": "", "region": "Ascadian Isles Region",
             "references": [{"id": "Bob"}]}])])
        # The locals as danmw-inspect gives them, folded by ASCII.
        world.locals = {"deescript": {"talked", "État"}}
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
                (info("15", "x", filters=[not_filter("Local", "other", 1)]), False),
                # A non-ASCII local keeps its case, as the engine folds by
                # ASCII alone: `ÉTAT` is `État`, `état` is another name.
                (info("18", "x", filters=[not_filter("Local", "ÉTAT", 1)]), True),
                (info("19", "x", filters=[not_filter("Local", "état", 1)]), False)):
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
            found = speaker_sex.findings([plugin], [], {})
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

    def test_a_keep_row_reads_the_text_as_the_game_shows_it(self) -> None:
        """Intent: a marker is no edit of the text a keep row judged.
        Why it exists: C5 marked "@Templo#" in a TR line whose keep row holds
        TR's own "@Necrom#"; the row went stale though no word moved
        (TOOL-0806, as TOOL-0804 keys the player-sex verdicts).
        Scenario: the line and the row mark different words; a reworded
        line still goes unexcused; two rows alike once shown are refused."""
        line = speaker_sex.Finding("P", "1", "oficio", ("Soy acólita",),
                                   "Soy acólita del @Templo# y de Necrom.")
        reworded = speaker_sex.Finding("P", "1", "oficio", ("Soy acólita",),
                                       "Soy acólita del @Templo# y de Vivec.")
        with tempfile.TemporaryDirectory() as tmp:
            keep_path = os.path.join(tmp, "keep.tsv")
            with open(keep_path, "w", encoding="utf-8") as stream:
                stream.write("# id\ttopic\tspanish\tnote\n"
                             "1\toficio\tSoy acólita del Templo y de @Necrom#.\ta fixture\n")
            keep = speaker_sex.read_keep(keep_path)
            self.assertEqual(speaker_sex.report([line], keep)[1:], (0, 0))
            self.assertEqual(speaker_sex.report([reworded], keep)[1:], (1, 1))
            with open(keep_path, "a", encoding="utf-8") as stream:
                stream.write("1\toficio\tSoy acólita del Templo y de Necrom.\tagain\n")
            with self.assertRaises(ValueError):
                speaker_sex.read_keep(keep_path)

    def test_a_row_and_a_line_shown_alike_key_alike(self) -> None:
        """Intent: a row and a finding go through one key, stripped after
        their markers are read. Why it exists: Codex review of TOOL-0806;
        "@Necrom #" shows as "Necrom ", whose space only the finding's key
        stripped. Scenario: both end in a marker with a space inside."""
        line = speaker_sex.Finding("P", "1", "oficio", ("Soy acólita",),
                                   "Soy acólita de @Necrom #")
        with tempfile.TemporaryDirectory() as tmp:
            keep_path = os.path.join(tmp, "keep.tsv")
            with open(keep_path, "w", encoding="utf-8") as stream:
                stream.write("# id\ttopic\tspanish\tnote\n"
                             "1\toficio\tSoy acólita de @Necrom #\ta fixture\n")
            keep = speaker_sex.read_keep(keep_path)
            self.assertEqual(speaker_sex.report([line], keep)[1:], (0, 0))

    def test_a_voice_subtitle_matches_its_row_as_written(self) -> None:
        """Intent: a Voice subtitle shows its marks, so dropping one is an
        edit the row must see. Why it exists: Codex review of TOOL-0806.
        Scenario: the row marks "@Necrom#"; the subtitle as written passes,
        the subtitle without the marks does not, though a Topic line would."""
        def said(text: str, kind: str) -> speaker_sex.Finding:
            return speaker_sex.Finding("P", "1", "oficio", ("Soy acólita",), text, kind=kind)
        with tempfile.TemporaryDirectory() as tmp:
            keep_path = os.path.join(tmp, "keep.tsv")
            with open(keep_path, "w", encoding="utf-8") as stream:
                stream.write("# id\ttopic\tspanish\tnote\n"
                             "1\toficio\tSoy acólita de @Necrom#.\ta fixture\n")
            keep = speaker_sex.read_keep(keep_path)
        self.assertEqual(speaker_sex.report([said("Soy acólita de @Necrom#.", "Voice")], keep)[1:],
                         (0, 0))
        self.assertEqual(speaker_sex.report([said("Soy acólita de Necrom.", "Voice")], keep)[1:],
                         (1, 1))
        self.assertEqual(speaker_sex.report([said("Soy acólita de Necrom.", "Topic")], keep)[1:],
                         (0, 0))

@unittest.skipUnless(HAVE_TOOL, "danmw-inspect is not on PATH (nix develop)")
class MasterLocalsTest(unittest.TestCase):
    """plan/261104-2045/PO4: a Local filter on a local only an English
    master's script declares, a script the layer does not carry."""

    def test_a_local_only_a_masters_script_declares_lets_a_woman_reach_the_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            tree = build(root, Declared("core", masters=["M"], plugins=[("M (es)", "M")]))
            data = root / "data"
            plugin(data / "M.esm", [], [Script("annScript", ("short talked",))])
            plugin(tree.out("core") / "M (es).esp", ["M.esm"], [])
            write(tree.english("M"), json.dumps([{"type": "Header", "masters": []}]))
            folder = tree.plugin_dirs("core")[0]
            write(folder / "19_Npc.json", json.dumps([npc("Ann", True, script="annScript")]))
            local = dict(not_filter("Local", "Talked", 1), filter_type="Local")
            write(folder / "31_Dialogue" / "0001_oficio.json", json.dumps([
                {"type": "Dialogue", "id": "oficio", "dialogue_type": "Topic"},
                info("1", "Soy apotecario.", filters=[local]),
                # The feminine the check wants, written elsewhere.
                info("2", "Soy apotecaria.", sex="Female", speaker_class="Smith")]))
            with patch.dict(os.environ, {"MW_DATA": str(data)}):
                found = speaker_sex.layer_findings(tree, "core")
                self.assertEqual([f.id for f in found], ["1"])
                self.assertEqual(speaker_sex.load_orders(tree, "core"),
                                 [[str(data / "M.esm"), str(tree.out("core") / "M (es).esp")]])
                # Without the master's declaration no woman passes the filter.
                plugin(data / "M.esm", [], [Script("annScript", ("short other",))])
                self.assertEqual(speaker_sex.layer_findings(tree, "core"), [])
                # A non-ASCII local, as the tool folds it: by ASCII alone.
                plugin(data / "M.esm", [], [Script("annScript", ("short État",))])
                local["id"] = "ÉTAT"
                write(folder / "31_Dialogue" / "0001_oficio.json", json.dumps([
                    {"type": "Dialogue", "id": "oficio", "dialogue_type": "Topic"},
                    info("1", "Soy apotecario.", filters=[local]),
                    info("2", "Soy apotecaria.", sex="Female", speaker_class="Smith")]))
                self.assertEqual([f.id for f in speaker_sex.layer_findings(tree, "core")], ["1"])


class DeclaredInputTest(unittest.TestCase):
    """The cache keys each load order the check hands danmw-inspect (PO2)."""

    def test_a_mod_layers_two_builds_are_keyed_and_each_change_misses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            build(root, Declared("core", masters=["M"], plugins=[("M (es)", "M")]),
                  Declared("ed", parent="core", mod="Mod.ESP"))
            data = root / "data"
            write(data / "M.esm", "m")
            core = write(root / "out/core/M (es).esp", "es")
            tree = Tree(root)
            english = fx.write_source(tree, "ed", [{"type": "Header", "masters": [["M.esm", 1]]}])
            mod = write(root / "out/ed/Mod (es).esp", "mod")
            env = {"PATH": os.environ.get("PATH", ""), "MW_DATA": str(data)}
            command = ["python3", "-m", "tools.checks.speaker_sex", "--layer", "ed"]
            self.assertIn(inspector.PROGRAM, cache.SPAWNS["speaker-sex"])
            before = cache.declared("ed:speaker-sex", root, env, command)
            self.assertEqual([[p for p, _digest in order] for order in before["danmw-inspect"]],
                             [["data/M.esm", str(core.relative_to(root))],
                              ["data/M.esm", str(english.relative_to(root)),
                               str(core.relative_to(root)), str(mod.relative_to(root))]])
            write(mod, "changed")
            changed = cache.declared("ed:speaker-sex", root, env, command)
            self.assertNotEqual(changed, before)
            core.unlink()
            self.assertNotEqual(cache.declared("ed:speaker-sex", root, env, command), changed)


if __name__ == "__main__":
    unittest.main()
