"""The voice-box-says table: a Say's clip speaks the MessageBox before it (TOOL-0606)."""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from typing import Any

from tools.checks import box_says as check
from tools.checks import voice_text
from tools.voice import box_says, voice_stale
from tools.voice.ui import catalog
from tools.voice.voice_stale import recorded_texts

CLIP = "Misc/wolfdoor.mp3"
ENGLISH_BOX = "What is my name?"
SPANISH_BOX = "¿Cuál es mi nombre?"


def script(box: str, said: str, script_id: str = "WolfDoorScript") -> dict[str, Any]:
    """A script whose first branch shows `box` and plays the clip with
    `said`; its second branch plays another clip with no box in its block."""
    return {"type": "Script", "id": script_id, "text": "\n".join([
        f"Begin {script_id}",
        "If ( OnActivate == 1 )",
        f'\tMessageBox "{box}", "Ondjage", "Say nothing."',
        "\t; the riddle",
        f'\tSay "vo\\misc\\wolfdoor.mp3","{said}"',
        "\tSet controlvar to 1",
        "elseif ( controlvar == 2 )",
        '\tSay "vo\\misc\\wolfdoortrue.mp3","You answered correctly."',
        "endif",
        f"End {script_id}"])}


class Tree:
    """An English VO tree with the clip, an English dump and a Spanish
    plugin of the script, and a table beside them."""

    def __init__(self, root: Path, spanish_box: str = SPANISH_BOX) -> None:
        self.vo = root / "vo"
        for path in (CLIP, "Misc/wolfdoortrue.mp3"):
            (self.vo / path).parent.mkdir(parents=True, exist_ok=True)
            (self.vo / path).write_bytes(b"mp3")
        self.dump = root / "Bloodmoon.json"
        self.dump.write_text(json.dumps([script(ENGLISH_BOX, "A booming voice calls out.")]),
                             encoding="utf-8")
        self.plugin = root / "p"
        self.plugin.mkdir()
        self.write_spanish(spanish_box)
        self.dumps = [("Bloodmoon", self.dump)]
        self.plugins = [("Bloodmoon", self.plugin)]
        self.table = root / "box-says.tsv"

    def write_spanish(self, box: str) -> None:
        (self.plugin / "05_Script.json").write_text(
            json.dumps([script(box, "Una voz atronadora resuena.")]), encoding="utf-8")

    def link(self, clip: str = CLIP, script_id: str = "WolfDoorScript") -> None:
        self.table.write_text(f"script\tclip\tnote\n{script_id}\t{clip}\twhy\n", encoding="utf-8")


class TableTests(unittest.TestCase):
    def setUp(self) -> None:
        self.table = Path(self.enterContext(tempfile.TemporaryDirectory())) / "t.tsv"

    def test_rows_are_read_in_file_order(self) -> None:
        self.table.write_text("script\tclip\tnote\nB\tb.mp3\tn\n\nA\ta.mp3\t m \n",
                              encoding="utf-8")
        self.assertEqual(box_says.read(self.table),
                         [box_says.Row("B", "b.mp3", "n"), box_says.Row("A", "a.mp3", "m")])

    def test_a_missing_table_has_no_rows(self) -> None:
        self.assertEqual(box_says.read(self.table), [])

    def test_a_malformed_table_names_its_line(self) -> None:
        for text, where in (("script\tclip\n", ":1:"), ("script\tclip\tnote\na\tb\n", ":2:")):
            with self.subTest(text=text):
                self.table.write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, where):
                    box_says.read(self.table)


class ParseTests(unittest.TestCase):
    def test_a_say_takes_the_box_of_its_own_block_only(self) -> None:
        says = catalog.parse_says(script(ENGLISH_BOX, "A booming voice calls out.")["text"])
        self.assertEqual([(say.said, say.box) for say in says],
                         [("A booming voice calls out.", ENGLISH_BOX),
                          ("You answered correctly.", "")])

    def test_say_text_is_the_box_only_for_a_linked_say(self) -> None:
        say = catalog.parse_says(script(ENGLISH_BOX, "Calls out.")["text"])[0]
        self.assertEqual(catalog.say_text("WolfDoorScript", say, set()), "Calls out.")
        self.assertEqual(catalog.say_text("wolfdoorscript", say,
                                          {("wolfdoorscript", "misc/wolfdoor")}), ENGLISH_BOX)


class CatalogTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tree = Tree(Path(self.enterContext(tempfile.TemporaryDirectory())))

    def entry(self, path: str = CLIP) -> dict[str, Any]:
        built = catalog.build(self.tree.vo, self.tree.dumps, self.tree.plugins,
                              box_says=[self.tree.table])
        return built.by_path()[path]

    def test_an_unlinked_say_speaks_its_subtitle(self) -> None:
        entry = self.entry()
        self.assertEqual((entry["english"], entry["spanish"]),
                         ("A booming voice calls out.", "Una voz atronadora resuena."))

    def test_a_linked_say_speaks_its_box_and_keeps_its_sources(self) -> None:
        self.tree.link()
        entry = self.entry()
        self.assertEqual((entry["english"], entry["spanish"]), (ENGLISH_BOX, SPANISH_BOX))
        self.assertEqual([source["id"] for source in entry["sources"]], ["WolfDoorScript"])
        other = self.entry("Misc/wolfdoortrue.mp3")
        self.assertEqual(other["english"], "You answered correctly.")

    def test_an_edit_of_the_table_makes_the_cache_stale(self) -> None:
        cache = self.tree.table.parent / "work" / "catalog.json"

        def spanish() -> object:
            built = catalog.load(cache, self.tree.vo, self.tree.dumps, self.tree.plugins,
                                 box_says=[self.tree.table])
            return built.by_path()[CLIP]["spanish"]

        self.assertEqual(spanish(), "Una voz atronadora resuena.")
        self.tree.link()
        later = time.time() + 10
        os.utime(self.tree.table, (later, later))
        self.assertTrue(catalog.is_stale(cache, self.tree.dumps, self.tree.plugins,
                                         box_says=[self.tree.table]))
        self.assertEqual(spanish(), SPANISH_BOX)

    def test_the_english_cache_holds_across_tree_copies_that_link_the_dumps(self) -> None:
        # TOOL-XXXC: each check run reaches the shared tmp folder through
        # its own tree copy's link, so core's and TD's runs each rewrote
        # the cache `box-says` reads, and no warm run could reuse it.
        root = self.tree.table.parent
        shared = root / "tmp"
        (shared / "en").mkdir(parents=True)
        os.replace(self.tree.dump, shared / "en" / "Bloodmoon.json")
        copies = []
        for name in ("core", "tamriel-data"):
            (root / name).mkdir()
            (root / name / "tmp").symlink_to(shared)
            copies.append([("Bloodmoon", root / name / "tmp" / "en" / "Bloodmoon.json")])
        cache = shared / "voice-lines-english.json"
        first = catalog.cached_english_sources(cache, copies[0])
        written = cache.stat()
        self.assertEqual(catalog.cached_english_sources(cache, copies[1]), first)
        self.assertEqual(cache.stat().st_mtime_ns, written.st_mtime_ns)
        self.assertEqual(cache.stat().st_ino, written.st_ino)


class StaleTests(unittest.TestCase):
    """A promoted clip of a linked Say is held to the box's Spanish."""

    LINKS = {("wolfdoorscript", "misc/wolfdoor")}

    def recorded(self) -> dict[str, tuple[str, str]]:
        return recorded_texts({CLIP: {"text": SPANISH_BOX, "tool": "elevenlabs",
                                      "review": "heard"}})

    def test_an_edit_of_the_box_makes_the_clip_stale(self) -> None:
        same = [script(SPANISH_BOX, "Una voz atronadora resuena.")]
        edited = [script("¿Cómo me llamo?", "Una voz atronadora resuena.")]
        self.assertEqual(voice_stale.stale_says(same, self.recorded(), self.LINKS, set(), set()),
                         [])
        found = voice_stale.stale_says(edited, self.recorded(), self.LINKS, set(), set())
        self.assertEqual([(clip, sid, now) for clip, sid, _made, now in found],
                         [("misc/wolfdoor.mp3", "WolfDoorScript", "¿Cómo me llamo?")])

    def test_voice_text_holds_the_clip_to_the_box(self) -> None:
        same = [script(SPANISH_BOX, "Una voz atronadora resuena.")]
        edited = [script("¿Cómo me llamo?", "Una voz atronadora resuena.")]
        self.assertEqual(voice_text.say_mismatches(same, self.recorded(), {}, self.LINKS), [])
        found = voice_text.say_mismatches(edited, self.recorded(), {}, self.LINKS)
        self.assertEqual([(m.id, m.text) for m in found], [("WolfDoorScript", "¿Cómo me llamo?")])
        # Without the link the subtitle is what the clip is held to.
        self.assertEqual(len(voice_text.say_mismatches(same, self.recorded(), {})), 1)


class CheckTests(unittest.TestCase):
    def problems(self, tree: Tree, extra: list[dict[str, Any]] | None = None) -> list[str]:
        english = catalog.load_english_sources(tree.dumps)
        english += catalog.sources_from_records(extra or [], "Bloodmoon")
        spanish = catalog.load_spanish_sources(tree.plugins)
        return check.problems(box_says.read(tree.table), english, spanish)

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.tree = Tree(self.root)

    def test_a_linked_say_with_its_boxes_passes(self) -> None:
        self.tree.link()
        self.assertEqual(self.problems(self.tree), [])

    def test_a_say_with_no_box_in_its_block_fails(self) -> None:
        self.tree.link("Misc/wolfdoortrue.mp3")
        found = self.problems(self.tree)
        self.assertEqual(len(found), 2)
        self.assertIn("English Say of this clip has no MessageBox", found[0])

    def test_a_missing_spanish_box_fails(self) -> None:
        self.tree.link()
        (self.tree.plugin / "05_Script.json").write_text(json.dumps([{
            "type": "Script", "id": "WolfDoorScript",
            "text": 'If ( x )\nSay "vo\\misc\\wolfdoor.mp3","Resuena."\nendif'}]),
            encoding="utf-8")
        found = self.problems(self.tree)
        self.assertEqual(len(found), 1)
        self.assertIn("Spanish Say of this clip has no MessageBox", found[0])

    def test_an_unknown_script_or_clip_fails(self) -> None:
        for script_id, clip in (("OtherScript", CLIP), ("WolfDoorScript", "Misc/x.mp3")):
            with self.subTest(script=script_id, clip=clip):
                self.tree.link(clip, script_id)
                found = self.problems(self.tree)
                self.assertEqual(len(found), 2)
                self.assertIn("English script plays no Say of this clip", found[0])

    def test_a_clip_a_dialogue_line_plays_fails(self) -> None:
        self.tree.link()
        line = [{"type": "Dialogue", "id": "Hello"},
                {"type": "DialogueInfo", "id": "1", "speaker_id": "", "text": "Hi.",
                 "sound_path": "Vo\\Misc\\wolfdoor.mp3"}]
        found = self.problems(self.tree, line)
        self.assertEqual(len(found), 1)
        self.assertIn("a dialogue line plays this clip", found[0])

    def test_a_repeated_or_empty_row_fails(self) -> None:
        self.tree.table.write_text(
            f"script\tclip\tnote\nWolfDoorScript\t{CLIP}\twhy\nwolfdoorscript\t{CLIP}\twhy\n"
            f"WolfDoorScript\t{CLIP}\t\n", encoding="utf-8")
        found = self.problems(self.tree)
        self.assertEqual(len(found), 2)
        self.assertIn("another row names the same script and clip", found[0])
        self.assertIn("empty note", found[1])


if __name__ == "__main__":
    unittest.main()
