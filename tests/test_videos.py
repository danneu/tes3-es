"""Core's video tables and the `videos` check (plan/261107-1250/PO1)."""
from pathlib import Path
import tempfile
import unittest

from tools.checks import videos as check
from tools.video import move, table
from tools.voice.ui import store

VOICES: dict[str, dict[str, object]] = {"Misc/azura": {"voice_id": "abc"},
                                        "Misc/none": {}}


def line(video: str = "mw_cavern.bik", number: str = "1", start: str = "0",
         spanish: str = "Nerevar renacido.", voice: str = "Misc/azura") -> table.Line:
    return table.Line(video, number, start, "Nerevar reborn.", spanish, "owner", voice)


def mix(video: str = "mw_cavern.bik", lufs: str = "-14.8") -> table.Mix:
    return table.Mix(video, lufs)


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.root = Path(held.name)
        self.videos = self.root / "Video"
        self.videos.mkdir()
        (self.videos / "mw_cavern.bik").write_bytes(b"bik")
        self.part = self.root / "part"
        self.part.mkdir()

    def problems(self, lines: list[table.Line], mixes: list[table.Mix] | None = None,
                 video_root: Path | None = None) -> list[str]:
        return check.problems(lines, [mix()] if mixes is None else mixes,
                              video_root or self.videos, VOICES, lambda _path: 42.0)


class TableTest(Fixture):
    def test_reads_rows_and_names_paths(self) -> None:
        (self.part / "videos.tsv").write_text(
            "\t".join(table.LINE_HEADER) + "\n"
            + "mw_cavern.bik\t1\t0\tHi.\tHola.\towner\tMisc/azura\t\n", encoding="utf-8")
        [found] = table.read_lines(self.part)
        self.assertEqual(found.path, "Video/mw_cavern/1.mp3")
        self.assertEqual(table.clip_path(self.part, found.path), self.part / "mw_cavern" / "1.mp3")

    def test_missing_table_is_empty(self) -> None:
        self.assertEqual(table.read_lines(self.part), [])
        self.assertEqual(table.read_mixes(self.part), [])

    def test_bad_header_and_width_raise(self) -> None:
        (self.part / "videos.tsv").write_text("video\tline\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            table.read_lines(self.part)
        (self.part / "mix.tsv").write_text("\t".join(table.MIX_HEADER) + "\nx\ty\n",
                                           encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "mix.tsv:2"):
            table.read_mixes(self.part)

    def test_clip_path_refuses_a_vo_path(self) -> None:
        with self.assertRaises(ValueError):
            table.clip_path(self.part, "Misc/A2-6_Azura_01.mp3")


class CheckTest(Fixture):
    def test_good_rows_pass(self) -> None:
        self.assertEqual(self.problems([line(), line(number="2", start="20")]), [])

    def test_video_not_in_the_data(self) -> None:
        found = self.problems([line(video="mw_end.bik")], [mix("mw_end.bik")])
        self.assertTrue(any("no such video" in problem for problem in found), found)

    def test_repeated_line(self) -> None:
        found = self.problems([line(), line(start="5")])
        self.assertTrue(any("another row has this video and line" in p for p in found), found)

    def test_start_past_the_end(self) -> None:
        found = self.problems([line(start="42")])
        self.assertTrue(any("past the video's end" in p for p in found), found)

    def test_starts_follow_line_numbers(self) -> None:
        found = self.problems([line(start="10"), line(number="2", start="5")])
        self.assertTrue(any("not after line 1" in p for p in found), found)

    def test_bad_numbers(self) -> None:
        found = self.problems([line(number="0"), line(number="2", start="soon")])
        self.assertTrue(any("whole number" in p for p in found), found)
        self.assertTrue(any("number of seconds" in p for p in found), found)

    def test_empty_field(self) -> None:
        found = self.problems([line(spanish="")])
        self.assertTrue(any("empty spanish" in p for p in found), found)

    def test_voice_without_a_voice(self) -> None:
        found = self.problems([line(voice="Misc/none"), line(number="2", start="9",
                                                              voice="Misc/nobody")])
        self.assertEqual(sum("has no voice to speak with" in p for p in found), 2, found)

    def test_mix_row_needed(self) -> None:
        self.assertTrue(any("mix.tsv" in p for p in self.problems([line()], [])))
        self.assertTrue(any("mix.tsv" in p for p in self.problems([line()], [mix(lufs="")])))

    def test_no_mw_data(self) -> None:
        found = check.problems([line()], [mix()], None, VOICES, lambda _p: 42.0)
        self.assertTrue(any("MW_DATA is not set" in p for p in found), found)
        self.assertEqual(check.problems([], [], None, VOICES), [])



class MoveTest(unittest.TestCase):
    """PO7: the cavern's takes and promoted clip move onto its video line."""

    OLD, NEW = "Misc/A2-6_Azura_01.mp3", "Video/mw_cavern/1.mp3"

    def setUp(self) -> None:
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        root = Path(held.name)
        self.clips = store.Store(root / "work", root / "voices.json", root / "provenance.json")
        self.old_clip = root / "es" / self.OLD
        self.new_clip = table.clip_path(root / "part", self.NEW)
        self.ids = [store.uuid7(), store.uuid7()]
        for candidate in self.ids:
            self.clips.write_candidate(self.OLD, candidate, b"raw", {"text": "Hazlo."})
            self.clips.candidate_files(self.OLD, candidate)[1].write_bytes(b"take " + candidate.encode())

    def test_takes_move_and_nothing_is_promoted(self) -> None:
        moved = move.move(self.clips, self.OLD, self.NEW, self.old_clip, self.new_clip)
        self.assertEqual(moved, move.Moved(takes=6, promoted=False))
        self.assertEqual(self.clips.candidate_ids(self.NEW), self.ids)
        self.assertFalse(self.clips.candidate_dir(self.OLD).exists())
        self.assertFalse(self.new_clip.exists())

    def test_a_promoted_clip_moves_with_its_bytes_and_provenance(self) -> None:
        self.clips.promote(self.OLD, self.ids[1], self.old_clip)
        made = {"tool": "elevenlabs", "candidate": self.ids[1], "text": "Hazlo.",
                "review": store.REVIEW_APPROVED}
        self.clips.set_provenance(self.OLD, made)
        moved = move.move(self.clips, self.OLD, self.NEW, self.old_clip, self.new_clip)
        self.assertTrue(moved.promoted)
        self.assertEqual(self.new_clip.read_bytes(), b"take " + self.ids[1].encode())
        self.assertFalse(self.old_clip.exists())
        self.assertEqual(self.clips.provenance_for(self.NEW), made)
        self.assertIsNone(self.clips.provenance_for(self.OLD))
        self.assertTrue(self.clips.candidates(self.NEW)[1]["promoted"])

    def test_a_line_that_has_a_clip_is_refused(self) -> None:
        self.new_clip.parent.mkdir(parents=True)
        self.new_clip.write_bytes(b"mine")
        with self.assertRaises(ValueError):
            move.move(self.clips, self.OLD, self.NEW, self.old_clip, self.new_clip)
        self.assertEqual(self.clips.candidate_ids(self.OLD), self.ids)


if __name__ == "__main__":
    unittest.main()
