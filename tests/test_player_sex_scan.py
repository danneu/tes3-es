"""The player-sex candidate scan (tools/checks/player_sex_scan.py)."""

from __future__ import annotations

import unittest

from tools.checks import player_sex_scan as scan


class HitsTest(unittest.TestCase):
    def test_an_address_and_a_description_of_the_player_hit(self) -> None:
        hits = scan.hits_2p("Bienvenido, forastero. Eres educado y cortés.")
        self.assertIn("voc:forastero", hits)
        self.assertIn("voc:Bienvenido", hits)
        self.assertIn("cop2:Eres educado", hits)

    def test_the_speakers_aside_does_not_hit(self) -> None:
        self.assertEqual(scan.hits_2p("Para ser honesto, no lo sé."), [])

    RANKS = frozenset({"consejero", "hermano de la casa", "hermano", "archimago"})

    def test_a_bare_rank_name_does_not_gender_the_player(self) -> None:
        for text in ("Vuelve cuando seas consejero de la Casa Redoran.",
                     "Vuelve cuando seas hermano de la Casa Redoran.",
                     "¿Tienes lo que hace falta para ser archimago?"):
            self.assertEqual(scan.hits_2p(text, self.RANKS), [], text)
            self.assertNotEqual(scan.hits_2p(text), [], text)

    def test_a_rank_word_still_hits_as_a_vocative_or_with_an_article(self) -> None:
        self.assertEqual(scan.hits_2p("Hola, hermano.", self.RANKS), ["voc:hermano"])
        self.assertEqual(scan.hits_2p("Ahora eres el archimago.", self.RANKS),
                         ["cop2:eres el archimago"])
        # A rank name must match whole: "consejeros" is not "consejero".
        self.assertEqual(scan.hits_1p("Soy consejeros", self.RANKS), ["pc1:Soy consejeros"])

    def test_an_article_and_a_noun_of_one_gender_do_not_hit(self) -> None:
        self.assertEqual(scan.hits_2p("Eres un peligro para todos."), [])
        self.assertEqual(scan.hits_2p("Eres el único caso que he visto."), [])
        self.assertEqual(scan.hits_2p("Serás el primero en morir."), ["cop2:Serás el primero"])
        self.assertEqual(scan.hits_2p("Eres un forastero."), ["cop2:Eres un forastero"])


def same_sex(value: int, **rec: object) -> dict[str, object]:
    return {"filters": [{"function": "SameSex", "comparison": "Equal",
                         "value": {"type": "Integer", "data": value}}], **rec}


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


class LostLinksTest(unittest.TestCase):
    def test_a_topic_holding_a_hit_word_in_o_is_lost(self) -> None:
        self.assertEqual(scan.lost_links(["forastero", "Nerevarine"],
                                         ["voc:forastero"], set()), ["forastero"])

    def test_a_masculine_prefix_of_the_feminine_still_links(self) -> None:
        self.assertEqual(scan.lost_links(["sanador"], ["voc:sanador"], set()), [])

    def test_a_drafted_word_catches_an_address_the_hits_miss(self) -> None:
        # "Bienvenido, amigo del clan": the hit is "Bienvenido" alone.
        self.assertEqual(scan.lost_links(["amigo del clan"], ["voc:Bienvenido"], {"amigo"}),
                         ["amigo del clan"])


class ReportTest(unittest.TestCase):
    def test_the_report_names_the_twin_of_each_candidate(self) -> None:
        cand = scan.Candidate("P", "123", "", "t", "Topic", 1, "", "", "", [],
                              ["voc:forastero"], ['"Sí, soy digno."'], ["pc1:soy digno [choice]"],
                              "", "Hola, forastero.")
        rows = scan.report_rows([cand])
        self.assertEqual([(r[1], r[2]) for r in rows],
                         [("123F", "text"), ("123F", "script_text")])


if __name__ == "__main__":
    unittest.main()
