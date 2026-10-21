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
