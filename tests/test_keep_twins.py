"""A player-sex female twin carries its male line's record-list rows
(owner ruling 2026-10-21): variety, spell and the edit scripts treat
`DialogueInfo:<id>F` as listed when `DialogueInfo:<id>` is."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tools.checks import spell, variety
from tools.tree import align

Record = dict[str, Any]


class ListedKeyTests(unittest.TestCase):
    def test_a_twin_is_covered_by_its_male_line(self) -> None:
        rows = {"dialogueinfo:123"}
        self.assertEqual(align.listed_key("dialogueinfo:123", rows), "dialogueinfo:123")
        self.assertEqual(align.listed_key("dialogueinfo:123f", rows), "dialogueinfo:123")

    def test_a_twins_own_row_comes_first(self) -> None:
        rows = {"dialogueinfo:123", "dialogueinfo:123f"}
        self.assertEqual(align.listed_key("dialogueinfo:123f", rows), "dialogueinfo:123f")

    def test_only_a_dialogue_info_twin_inherits(self) -> None:
        self.assertIsNone(align.listed_key("book:bk_af", {"book:bk_a"}))
        self.assertIsNone(align.listed_key("dialogueinfo:124f", {"dialogueinfo:123"}))
        self.assertIsNone(align.listed_key("dialogueinfo:123", {"dialogueinfo:123f"}))


def line(iid: str, text: str, prev: str = "", nxt: str = "") -> Record:
    return {"type": "DialogueInfo", "flags": "", "id": iid, "prev_id": prev, "next_id": nxt,
            "data": {"dialogue_type": "Topic", "disposition": 0, "speaker_rank": -1,
                     "speaker_sex": "Any", "player_rank": -1},
            "speaker_id": "dagoth gares", "speaker_race": "", "speaker_class": "",
            "speaker_faction": "", "speaker_cell": "", "player_faction": "",
            "sound_path": "", "text": text, "filters": []}


class RecordListTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        plugin = self.root / "plugin" / "31_Dialogue"
        plugin.mkdir(parents=True)
        (plugin / "0001_Dagoth_Ur.json").write_text(json.dumps([
            {"type": "Dialogue", "flags": "", "id": "Dagoth Ur", "dialogue_type": "Topic"},
            line("10", "Lo que una vez compartisteis, si eres digno.", nxt="10F"),
            line("10F", "Lo que una vez compartisteis, si eres digna.", prev="10"),
        ], ensure_ascii=False), encoding="utf-8")
        self.src = str(self.root / "plugin")

    def listing(self, name: str, *rows: str) -> str:
        path = self.root / name
        path.write_text("".join(f"{row}\t# reason\n" for row in rows), encoding="utf-8")
        return str(path)

    def variety(self, keep: str) -> tuple[str, str, str]:
        report = self.root / "variety.tsv"
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            variety.main([str(report), self.src, "--skip", keep, "--keep", keep])
        return report.read_text(encoding="utf-8"), out.getvalue(), err.getvalue()

    def test_variety_keeps_the_twin_under_its_male_lines_row(self) -> None:
        report, out, err = self.variety(self.listing("keep.txt", "DialogueInfo:10"))
        self.assertEqual(report.splitlines()[1:], [])
        # A kept record is scanned, not skipped: only its vosotros is kept.
        self.assertIn("0 hits in 0 records (0 records skipped), 0 stale (1 kept)", out)
        self.assertNotIn("stale", err)

    def test_the_twins_hits_alone_keep_the_male_row_used(self) -> None:
        # The male line lost its vosotros, the twin kept it: the row still earns its place.
        path = self.root / "plugin" / "31_Dialogue" / "0001_Dagoth_Ur.json"
        records = json.loads(path.read_text(encoding="utf-8"))
        records[1]["text"] = "Lo que una vez compartiste."
        path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        _, out, _ = self.variety(self.listing("keep.txt", "DialogueInfo:10"))
        self.assertIn("0 stale (1 kept)", out)

    def test_variety_reports_an_unlisted_pair(self) -> None:
        report, out, _ = self.variety(self.listing("keep.txt", "DialogueInfo:99"))
        self.assertEqual(sorted(row.split("\t")[1] for row in report.splitlines()[1:]),
                         ["10", "10F"])
        self.assertIn("0 records skipped", out)

    def spell_rows(self, nofix: str) -> list[str]:
        report = self.root / "spell.tsv"
        rejected = {"compartisteis"}

        def hunspell(words: list[str]) -> dict[str, list[str]]:
            return {w: [] for w in words if w in rejected}

        with mock.patch.object(spell, "hunspell", hunspell), \
                contextlib.redirect_stderr(io.StringIO()):
            spell.main(["spell", str(report), self.src, "--allow", self.listing("allow.txt"),
                        "--skip", nofix])
        return report.read_text(encoding="utf-8").splitlines()[1:]

    def test_spell_skips_the_twin_of_a_listed_male_line(self) -> None:
        self.assertEqual(self.spell_rows(self.listing("nofix.txt", "DialogueInfo:10")), [])

    def test_spell_checks_an_unlisted_pair(self) -> None:
        rows = self.spell_rows(self.listing("nofix.txt", "DialogueInfo:99"))
        self.assertEqual([row.split("\t")[:2] for row in rows], [["compartisteis", "2"]])


if __name__ == "__main__":
    unittest.main()
