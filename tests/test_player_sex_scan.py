"""The player-sex candidate scan (tools/checks/player_sex_scan.py)."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

from tools.checks import player_sex_review as review
from tools.checks import player_sex_scan as scan


def same_sex(value: int, **rec: object) -> dict[str, object]:
    return {"filters": [{"function": "SameSex", "comparison": "Equal",
                         "value": {"type": "Integer", "data": value}}], **rec}


def pc_sex(data: int, comparison: str = "Equal") -> dict[str, object]:
    return {"filters": [{"function": "PcSex", "comparison": comparison,
                         "value": {"type": "Integer", "data": data}}]}


def verdict(verdict: str, text: str = "Hola, amigo.", labels: list[str] | None = None,
            words: str = "amigo", shape: str = "address") -> review.Row:
    twin = verdict == review.TWIN
    return review.Row("P", "1", "t", "Greeting", review.review_hash(text, labels or [], 'Greeting'),
                      verdict, "audit", words if twin else "", shape if twin else "",
                      "Said to her." if twin else "")


class FemaleTwinTest(unittest.TestCase):
    def test_a_female_twin_is_told_by_its_filter(self) -> None:
        self.assertTrue(scan.for_female_player(pc_sex(1)))
        self.assertFalse(scan.for_female_player(pc_sex(0)))
        self.assertFalse(scan.for_female_player(pc_sex(1, "NotEqual")))
        self.assertFalse(scan.for_female_player({"filters": []}))


class ClassifyTest(unittest.TestCase):
    """Every spoken line falls in exactly one class, in the docstring's
    order; only a verdict makes a candidate (STATUS A389)."""

    HASH = review.review_hash("Hola, amigo.", [], 'Greeting')

    def cls(self, rec: dict[str, object], fixed: int | None = None, paired: bool = False,
            row: review.Row | None = None) -> str:
        return scan.classify(rec, fixed, paired, row, self.HASH)

    def test_the_classes_in_order(self) -> None:
        twin, none = verdict(review.TWIN), verdict(review.NONE)
        self.assertEqual(self.cls(pc_sex(0), 0, True, twin), scan.SPLIT)
        self.assertEqual(self.cls({}, 0, True, twin), scan.MALE_ONLY)
        self.assertEqual(self.cls({}, None, True, twin), scan.VANILLA_PAIR)
        self.assertEqual(self.cls({}, None, False, twin), scan.CANDIDATE)
        self.assertEqual(self.cls({}, 1, False, twin), scan.FEMALE_ONLY)
        self.assertEqual(self.cls({}, None, False, none), scan.NONE)
        self.assertEqual(self.cls({}, 1, False, none), scan.NONE)
        self.assertEqual(self.cls({}, None, False, None), scan.UNREVIEWED)
        self.assertEqual(self.cls({}, 1, False, None), scan.UNREVIEWED)

    def test_a_stale_verdict_twin_or_none_is_unreviewed(self) -> None:
        for v in (review.TWIN, review.NONE):
            row = verdict(v, "Hola, amiga.")
            self.assertEqual(self.cls({}, None, False, row), scan.UNREVIEWED, v)

    def test_a_marker_keeps_a_verdict_current_and_a_word_does_not(self) -> None:
        # A verdict judges the words; a marker shows as its name
        # (tools/tree/markers.py), so it is no new text.
        row = verdict(review.NONE, "Hola, amigo.")
        for text in ("Hola, @amigo#.", "Hola, @amigo\x7f\x7f#."):
            current = review.review_hash(text, [], 'Greeting')
            self.assertEqual(scan.classify({}, None, False, row, current), scan.NONE, text)
        stale = review.review_hash("Hola, @amiga#.", [], 'Greeting')
        self.assertEqual(scan.classify({}, None, False, row, stale), scan.UNREVIEWED)
        # A Voice subtitle shows the marks, so there they are new text.
        self.assertNotEqual(review.review_hash("Hola, @amigo#.", [], 'Voice'),
                            review.review_hash("Hola, amigo.", [], 'Voice'))

    def test_a_doubted_none_counts_only_with_a_note(self) -> None:
        none = verdict(review.NONE)
        self.assertEqual(scan.classify({}, None, False, none, self.HASH, True), scan.UNREVIEWED)
        noted = review.Row(*none.fields()[:9], "The address is the killer's.")
        self.assertEqual(scan.classify({}, None, False, noted, self.HASH, True), scan.NONE)
        self.assertEqual(scan.classify({}, None, False, none, self.HASH, False), scan.NONE)

    def test_a_current_full_slots_verdict_is_its_own_class(self) -> None:
        # Whether it holds is the scan's check (`check_full_slots`), not the class's.
        self.assertEqual(self.cls({}, None, False, verdict(review.FULL_SLOTS)), scan.FULL_SLOTS)
        self.assertEqual(self.cls({}, None, False, verdict(review.FULL_SLOTS, "Hola, amiga.")),
                         scan.UNREVIEWED)

    def test_the_classes_are_exactly_these(self) -> None:
        # A new class is a new way past the verdicts: add it here on purpose.
        # FULL_SLOTS is one (plan/261104-1048-pfp-clip-partners D12).
        self.assertEqual(scan.CLASSES, (scan.SPLIT, scan.MALE_ONLY, scan.VANILLA_PAIR,
                                        scan.CANDIDATE, scan.FEMALE_ONLY, scan.NONE,
                                        scan.FULL_SLOTS, scan.UNREVIEWED))


class TwinLabelsTest(unittest.TestCase):
    """STATUS A379: `split` copies the male line's result script, so a label
    nobody reworded keeps "Soy el Nerevarine"; now the verdict says which
    labels change."""

    MALE = {"script_text": 'Choice "Soy el Nerevarine." 1 "No." 2'}

    def test_unchanged_labels_the_verdict_names_fail(self) -> None:
        by_shape = verdict(review.TWIN, words="Soy la Nerevarine", shape=review.CHOICE_SHAPE)
        by_words = verdict(review.TWIN, words="Soy el Nerevarine (x1)", shape="title")
        for row in (by_shape, by_words):
            self.assertTrue(scan.twin_labels_unchanged(self.MALE, dict(self.MALE), row))
        twin = {"script_text": 'Choice "Soy la Nerevarine." 1 "No." 2'}
        self.assertFalse(scan.twin_labels_unchanged(self.MALE, twin, by_shape))

    def test_a_verdict_about_the_text_or_none_passes(self) -> None:
        about_text = verdict(review.TWIN, words="amigo", shape="address")
        self.assertFalse(scan.twin_labels_unchanged(self.MALE, dict(self.MALE), about_text))
        self.assertFalse(scan.twin_labels_unchanged(self.MALE, dict(self.MALE),
                                                    verdict(review.NONE)))
        self.assertFalse(scan.twin_labels_unchanged(self.MALE, dict(self.MALE), None))


class FixedPlayerSexTest(unittest.TestCase):
    NPCS = {"alven salas", "habasi"}
    FEMALE = {"habasi"}

    def fixed(self, rec: dict[str, object]) -> int | None:
        return scan.fixed_player_sex(rec, self.FEMALE, self.NPCS)

    def test_same_sex_and_a_known_speaker_fix_the_player(self) -> None:
        self.assertEqual(self.fixed(same_sex(1, speaker_id="alven salas")), 0)
        self.assertEqual(self.fixed(same_sex(0, speaker_id="habasi")), 0)
        self.assertEqual(self.fixed(same_sex(0, data={"speaker_sex": "Male"})), 1)

    def test_an_unknown_speaker_or_no_filter_fixes_nothing(self) -> None:
        self.assertIsNone(self.fixed(same_sex(1, speaker_id="", data={"speaker_sex": "Any"})))
        self.assertIsNone(self.fixed(same_sex(1, speaker_id="mudcrab")))
        self.assertIsNone(self.fixed({"speaker_id": "habasi", "filters": []}))


def hello(iid: str, disposition: int, sex: int | None = None,
          speaker_sex: str = "Male") -> dict[str, object]:
    """An English Nord Hello line, testing PcSex Equal `sex` when given."""
    filters = [] if sex is None else [{"index": 0, "filter_type": "Function",
                                       "function": "PcSex", "comparison": "Equal", "id": "",
                                       "value": {"type": "Integer", "data": sex}}]
    return {"type": "DialogueInfo", "id": iid, "speaker_race": "Nord",
            "data": {"dialogue_type": "Voice", "disposition": disposition,
                     "speaker_sex": speaker_sex, "speaker_rank": -1, "player_rank": -1},
            "filters": filters}


class VanillaPairTest(unittest.TestCase):
    """STATUS A386: the pair test ignored disposition, speaker sex and order,
    so the Nord's "Get out of here, before you get hurt!" at 0 counted as
    covered by "What is it, lass?" at 50 and no sweep saw it."""

    def paired(self, *recs: dict[str, object]) -> list[str]:
        return [str(r["id"]) for r in scan.sex_paired(list(recs))]

    def test_a_line_after_a_female_line_under_the_same_conditions_is_male_only(self) -> None:
        self.assertEqual(self.paired(hello("lass", 50, 1), hello("new", 50)), ["lass", "new"])

    def test_another_disposition_speaker_sex_or_order_covers_nobody(self) -> None:
        self.assertEqual(self.paired(hello("lass", 50, 1), hello("hurt", 0)), ["lass"])
        self.assertEqual(self.paired(hello("lass", 50, 1, "Female"), hello("new", 50)),
                         ["lass"])
        self.assertEqual(self.paired(hello("new", 50), hello("lass", 50, 1)), ["lass"])
        # A male-player line leaves the next line to women: not a male half.
        self.assertEqual(self.paired(hello("lad", 50, 0), hello("new", 50)), ["lad"])


class MainTest(unittest.TestCase):
    def run_main(self, found: scan.Scan) -> tuple[int, str]:
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(scan, "scan", return_value=found), \
                contextlib.redirect_stdout(out):
            code = scan.main(["--layer", "core", "--out", str(Path(folder) / "c.tsv")])
        return code, out.getvalue()

    def test_a_female_twins_unchanged_labels_fail_the_scan(self) -> None:
        code, out = self.run_main(scan.Scan([], Counter(), [], [
            "Morrowind (es) 548828339314879592F: Soy el Nerevarine."]))
        self.assertEqual(code, 1)
        self.assertIn("a female twin's Choice labels equal its male line's, though its "
                      "verdict is about them: Morrowind (es) 548828339314879592F", out)
        self.assertIn("player-sex-scan: 0 candidates in 0 topics", out)
        self.assertEqual(self.run_main(scan.Scan([], Counter()))[0], 0)

    def test_an_abbreviated_option_is_refused(self) -> None:
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            scan.main(["--unreviewed", "x.jsonl"])


class ProtectedTest(unittest.TestCase):
    """A line the record lists name shows before `split` refuses it (STATUS A363)."""

    LISTS = {"spell-nofix": {"dialogueinfo:1397925723839622925"},
             "variety-keep": {"dialogueinfo:14148643117627102"}}

    def test_the_column_names_the_list(self) -> None:
        self.assertEqual(scan.protected_by("1397925723839622925", self.LISTS), "spell-nofix")
        self.assertEqual(scan.protected_by("14148643117627102F", self.LISTS), "variety-keep")
        self.assertEqual(scan.protected_by("5", self.LISTS), "")

    def test_the_row_carries_it_and_the_verdict(self) -> None:
        cand = scan.Candidate("P", "1", "", "t", "Greeting", 1, "", "", "",
                              verdict(review.TWIN), [], "", "Hola, amigo.", "spell-nofix")
        row = dict(zip(scan.COLUMNS, cand.row()))
        self.assertEqual(len(cand.row()), len(scan.COLUMNS))
        self.assertEqual(row["protected"], "spell-nofix")
        self.assertEqual((row["words"], row["shape"], row["why"], row["source"]),
                         ("amigo", "address", "Said to her.", "audit"))
        self.assertEqual(scan.COLUMNS[:3], ("plugin", "male_id", "dialogue"))


class SpeakerSexPairTest(unittest.TestCase):
    """A speaker-sex pair is a DECISIONS 274 copy, which aligned.tsv names."""

    @staticmethod
    def lines() -> list[scan.Record]:
        def line(iid: str, prev: str, nxt: str, sex: str) -> scan.Record:
            return {"type": "DialogueInfo", "id": iid, "prev_id": prev, "next_id": nxt,
                    "data": {"dialogue_type": "Greeting", "speaker_sex": sex},
                    "filters": [], "text": "Hola, forastero.", "script_text": ""}
        return [{"type": "Dialogue", "id": "Greeting 6"},
                line("m", "", "f", "Male"), line("f", "m", "x", "Female"),
                line("x", "f", "", "Any")]

    def test_a_copy_aligned_as_sex_copy_and_its_sibling_are_a_pair(self) -> None:
        records = self.lines()
        copies = {("f", "greeting 6")}
        self.assertEqual([scan.speaker_sex_pair(records, pos, "Greeting 6", copies)
                          for pos in (1, 2, 3)], [True, True, False])

    def test_two_vanilla_lines_that_differ_by_speaker_sex_are_not(self) -> None:
        # Regression (STATUS A376): place and filters alone held
        # 5856306951826118985 and four more lines, each with its own English.
        records = self.lines()
        self.assertEqual([scan.speaker_sex_pair(records, pos, "Greeting 6", set())
                          for pos in (1, 2, 3)], [False, False, False])


class ReportTest(unittest.TestCase):
    def cand(self, row: review.Row, labels: list[str], dialogue: str = "") -> scan.Candidate:
        return scan.Candidate("P", "123", dialogue, dialogue or "t", "Topic", 1, "", "", "",
                              row, labels, "", "Hola, amigo.")

    def test_a_text_verdict_reports_the_text_and_carries_the_verdict(self) -> None:
        rows = scan.report_rows([self.cand(verdict(review.TWIN), ['"Adiós."'])])
        self.assertEqual([(r[1], r[2], r[3]) for r in rows], [("123F", "text", "player-sex")])
        self.assertEqual(rows[0][4], "verdict:amigo [address] why: Said to her.")

    def test_a_choice_verdict_or_a_named_label_reports_the_script(self) -> None:
        # Regression (STATUS A358): a line whose words sit in its Choice label
        # needs a script_text item, and its text one too when the words are
        # there as well.
        labels = ['"Sí, soy digno."']
        choice = verdict(review.TWIN, words="soy digno", shape=review.CHOICE_SHAPE)
        self.assertEqual([r[2] for r in scan.report_rows([self.cand(choice, labels)])],
                         ["script_text"])
        both = verdict(review.TWIN, words="amigo, soy digno", shape="address")
        self.assertEqual([r[2] for r in scan.report_rows([self.cand(both, labels)])],
                         ["text", "script_text"])

    def test_a_reused_id_names_its_topic(self) -> None:
        # Regression (STATUS A358): a bare 1582818284250414443F made
        # batch-extract take the twin ps-p3 had accepted in another topic.
        cand = self.cand(verdict(review.TWIN), [], "pieles de Marsus Tullius")
        self.assertEqual([r[1] for r in scan.report_rows([cand])],
                         ["123F@pieles de Marsus Tullius"])


if __name__ == "__main__":
    unittest.main()


class AddressTest(unittest.TestCase):
    """A none verdict a split twin contradicts (Lord Irarak, RUN-A380)."""

    def test_addresses_end_a_sentence_or_open_one(self) -> None:
        self.assertEqual(scan.addresses("¿Qué puedo hacer por ti, Amigo de Sangre?"),
                         {"amigo de sangre"})
        self.assertEqual(scan.addresses("Amigo, escucha lo que te digo. ¡Forastero, ten mucho cuidado ahora!"),
                         {"amigo", "forastero"})
        # A short opening clause counts as well: only a twin's change makes it matter.
        self.assertEqual(scan.addresses("Mantén la distancia, @forastero#."),
                         {"mantén la distancia", "forastero"})
        self.assertEqual(scan.addresses("Diez rangos: rango dos, novicio; rango tres, iniciado;"),
                         set())
        self.assertEqual(scan.addresses("Sin comas no hay nada."), set())

    def test_a_twin_makes_an_address_feminine(self) -> None:
        self.assertEqual(scan.twin_addresses("¿Qué pasa, Amigo de Sangre?",
                                             "¿Qué pasa, Amiga de Sangre?"),
                         {"amigo de sangre"})
        self.assertEqual(scan.twin_addresses("Un placer, señor.", "Un placer, señora."),
                         {"señor"})
        # A twin that changes another word leaves the address alone.
        self.assertEqual(scan.twin_addresses("Hola, amigo. Estás perdido.",
                                             "Hola, amigo. Estás perdida."), set())

    def test_a_line_with_such_an_address_is_doubted(self) -> None:
        feminized = {"amigo de sangre"}
        self.assertEqual(scan.doubted_address(
            "Sí, soy Lord Irarak. ¿Qué puedo hacer por ti, Amigo de Sangre?", feminized),
            ["amigo de sangre"])
        self.assertEqual(scan.doubted_address("Mi amigo de sangre llega hoy.", feminized), [])
