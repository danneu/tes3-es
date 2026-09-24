"""Same-speaker twin drift: which groups count and which are deliberate."""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import twin_drift  # noqa: E402

HEADER = "type\tid\tfield\ten\tes\tmatch\ttopic\tlayer\tscope\ten_sources\tes_sources\n"


def row(iid: str, en: str, es: str, topic: str = "t") -> str:
    return f"DialogueInfo\t{iid}\ttext\t{en}\t{es}\tid\t{topic}\tcore\tcore\t\t\n"


class TwinDriftTests(unittest.TestCase):
    def groups(self, rows: list[str], who: dict[str, str]) -> list[twin_drift.Group]:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + "".join(rows))
        self.addCleanup(os.unlink, f.name)
        return twin_drift.groups(f.name, who, {"hello", "hit"})

    def test_one_speaker_two_wordings_is_one_group(self) -> None:
        found = self.groups([
            row("1", "Very well. Carry on.", "Muy bien. Continúa."),
            row("2", "Very well. Carry on.", "De acuerdo. Continúa."),
            row("3", "Very well. Carry on.", "Muy bien. Continúa."),
        ], {"1": "synnolian", "2": "synnolian", "3": "synnolian"})
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][2]["Muy bien. Continúa."], ["1", "3"])

    def test_different_speakers_and_unfiltered_lines_do_not_count(self) -> None:
        found = self.groups([
            row("1", "Very well. Carry on.", "Muy bien. Continúa."),
            row("2", "Very well. Carry on.", "De acuerdo. Continúa."),
            row("3", "Very well. Carry on.", "Adelante."),
        ], {"1": "a", "2": "b", "3": ""})
        self.assertEqual(found, [])

    def test_barks_and_gender_variants_are_deliberate(self) -> None:
        found = self.groups([
            row("1", "Groan.", "¡Nnngh!", "Hit"),
            row("2", "Groan.", "¡Ugh!", "Hello"),
            row("3", "You look tired, friend.", "Pareces cansado, amigo."),
            row("4", "You look tired, friend.", "Pareces cansada, amiga."),
        ], {"1": "x", "2": "x", "3": "x", "4": "x"})
        self.assertEqual(found, [])

    def test_short_answer_outside_a_voice_topic_counts(self) -> None:
        found = self.groups([
            row("1", "Very well.", "Muy bien."),
            row("2", "Very well.", "De acuerdo."),
        ], {"1": "x", "2": "x"})
        self.assertEqual(len(found), 1)

    def test_short_line_said_in_a_voice_and_a_spoken_topic_counts(self) -> None:
        found = self.groups([
            row("1", "Very well.", "Muy bien.", "Hello"),
            row("2", "Very well.", "De acuerdo."),
        ], {"1": "x", "2": "x"})
        self.assertEqual(len(found), 1)

    def test_tu_against_usted_is_not_a_gender_variant(self) -> None:
        found = self.groups([
            row("1", "Very well. Carry on.", "Muy bien. Continúa."),
            row("2", "Very well. Carry on.", "Muy bien. Continúe."),
        ], {"1": "x", "2": "x"})
        self.assertEqual(len(found), 1)

    def test_accent_slips_count(self) -> None:
        found = self.groups([
            row("1", "Where is it?", "¿Dónde está?"),
            row("2", "Where is it?", "¿Donde está?"),
        ], {"1": "x", "2": "x"})
        self.assertEqual(len(found), 1)


class SpeakerlessTests(unittest.TestCase):
    """Lines with no speaker id group by topic and English; Voice topics
    are counted apart."""

    def found(self, rows: list[str]) -> tuple[list[twin_drift.Group], list[twin_drift.Group]]:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + "".join(rows))
        self.addCleanup(os.unlink, f.name)
        return twin_drift.speakerless_groups(f.name, {"9": "someone"}, {"hello"})

    def test_a_spoken_topic_group_counts_and_a_voice_one_is_apart(self) -> None:
        said, voiced = self.found([
            row("1", "What's your question?", "¿Qué quieres preguntar?", "Greeting 9"),
            row("2", "What's your question?", "¿Qué querías preguntar?", "Greeting 9"),
            row("3", "What do you want, then?", "¿Y qué quieres?", "Hello"),
            row("4", "What do you want, then?", "¿Qué deseas, entonces?", "Hello"),
        ])
        self.assertEqual([(g[0], g[1]) for g in said], [("Greeting 9", "What's your question?")])
        self.assertEqual([(g[0], g[1]) for g in voiced], [("Hello", "What do you want, then?")])

    def test_other_topics_and_speaker_lines_do_not_join(self) -> None:
        said, voiced = self.found([
            row("1", "What's your question?", "¿Qué quieres preguntar?", "Greeting 9"),
            row("2", "What's your question?", "¿Qué querías preguntar?", "Greeting 5"),
            row("9", "What's your question?", "¿Cuál es tu pregunta?", "Greeting 9"),
        ])
        self.assertEqual((said, voiced), ([], []))

    def test_the_article_before_faction_follows_the_filter(self) -> None:
        said, _ = self.found([
            row("1", "You're not a member of the %faction.", "No eres miembro del %faction.", "r"),
            row("2", "You're not a member of the %faction.", "No eres miembro de la %faction.", "r"),
            row("3", "Go to the %faction.", "Ve al %Faction.", "r"),
            row("4", "Go to the %faction.", "Ve a la %Faction.", "r"),
        ])
        self.assertEqual(said, [])
        said, _ = self.found([
            row("1", "Pity. Not of the %faction.", "¡Qué lástima! No eres del %faction.", "r"),
            row("2", "Pity. Not of the %faction.", "Qué lástima. No eres de la %faction.", "r"),
        ])
        self.assertEqual(len(said), 1)
        # A preposition dropped is not agreement.
        said, _ = self.found([
            row("1", "Not of the %faction.", "No eres del %faction.", "r"),
            row("2", "Not of the %faction.", "No eres %faction.", "r"),
        ])
        self.assertEqual(len(said), 1)


KEEP_HEADER = "# kind\twho\ten\tnote\n"


class KeepTests(unittest.TestCase):
    """twins-keep.tsv excuses a group that differs on purpose; a row that
    excuses nothing is stale and fails the run."""

    def run_main(self, keep_rows: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            aligned = os.path.join(tmp, "aligned.tsv")
            with open(aligned, "w", encoding="utf-8") as f:
                f.write(HEADER
                        + row("1", "With this Belt, you are done.", "Con este cinto terminaste.")
                        + row("2", "With this Belt, you are done.", "Con estos zapatos terminaste."))
            keep = os.path.join(tmp, "keep.tsv")
            with open(keep, "w", encoding="utf-8") as f:
                f.write(KEEP_HEADER + keep_rows)
            err = io.StringIO()
            with patch.object(twin_drift, "speakers", lambda _src: {"1": "eno", "2": "eno"}), \
                    patch.object(twin_drift, "voice_topics", lambda _src: set()), \
                    contextlib.redirect_stderr(err):
                code = twin_drift.main(["twin_drift.py", aligned, tmp,
                                        "--out", os.path.join(tmp, "out.tsv"),
                                        "--out-speakerless", os.path.join(tmp, "loose.tsv"),
                                        "--keep", keep])
        return code, err.getvalue()

    def test_a_kept_group_is_not_counted(self) -> None:
        code, err = self.run_main(
            "speaker\tEno\tWith this Belt, you are done.\tthe real item\n")
        self.assertEqual(code, 0)
        self.assertIn("twin-drift: 0 groups, 0 records, 0 stale (1 kept)", err)

    def test_without_the_row_the_group_counts(self) -> None:
        code, err = self.run_main("")
        self.assertEqual(code, 0)
        self.assertIn("twin-drift: 1 groups, 2 records, 0 stale (0 kept)", err)

    def test_a_topic_row_excuses_a_speakerless_group(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            aligned = os.path.join(tmp, "aligned.tsv")
            with open(aligned, "w", encoding="utf-8") as f:
                f.write(HEADER
                        + row("1", "He's gone.", "Ya se fue.", "stacey")
                        + row("2", "He's gone.", "Nos dejó.", "stacey"))
            keep = os.path.join(tmp, "keep.tsv")
            with open(keep, "w", encoding="utf-8") as f:
                f.write(KEEP_HEADER + "topic\tstacey\tHe's gone.\tleft against dead\n")
            err = io.StringIO()
            with patch.object(twin_drift, "speakers", lambda _src: {}), \
                    patch.object(twin_drift, "voice_topics", lambda _src: set()), \
                    contextlib.redirect_stderr(err):
                code = twin_drift.main(["twin_drift.py", aligned, tmp,
                                        "--out", os.path.join(tmp, "out.tsv"),
                                        "--out-speakerless", os.path.join(tmp, "loose.tsv"),
                                        "--keep", keep])
        self.assertEqual(code, 0)
        self.assertIn("twin-drift: 0 groups, 0 records, 0 stale (1 kept)", err.getvalue())
        self.assertIn("twin-drift speakerless: 0 spoken groups, 0 records; "
                      "0 Voice groups, 0 records (not ratcheted)", err.getvalue())

    def test_a_row_that_excuses_nothing_is_stale(self) -> None:
        code, err = self.run_main(
            "speaker\teno\tWith this Belt, you are done.\tthe real item\n"
            "speaker\tvedam\tOnce our business is concluded.\tno longer differs\n")
        self.assertEqual(code, 1)
        self.assertIn("twin-drift: stale keep.tsv:3 speaker vedam", err)
        self.assertIn("twin-drift: 0 groups, 0 records, 1 stale (1 kept)", err)


if __name__ == "__main__":
    unittest.main()
