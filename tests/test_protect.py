import unittest

from tools.tree import protect  # noqa: E402


def _index_class() -> type:
    for name in dir(protect):
        obj = getattr(protect, name)
        if isinstance(obj, type) and hasattr(obj, "add_all"):
            return obj
    raise AssertionError("protect.py exposes no index class")


class DeletedTopicsTest(unittest.TestCase):
    def test_deleted_topic_is_not_protected(self) -> None:
        idx = _index_class()()
        idx.add_all([
            {"type": "Dialogue", "id": "saber", "dialogue_type": "Topic", "flags": "DELETED"},
            {"type": "Dialogue", "id": "sable", "dialogue_type": "Topic"},
        ])
        self.assertNotIn("saber", idx.topics)
        self.assertIn("sable", idx.topics)


class QuestNameLinkTest(unittest.TestCase):
    """OpenMW hyperlinks journal entry bodies, never quest names."""

    def test_quest_name_is_not_link_bearing(self) -> None:
        self.assertFalse(protect.links_text("DialogueInfo", "Journal", "Name"))

    def test_journal_entry_body_is_link_bearing(self) -> None:
        self.assertTrue(protect.links_text("DialogueInfo", "Journal", "Finished"))
        self.assertTrue(protect.links_text("DialogueInfo", "Journal", None))

    def test_dialogue_topic_response_is_link_bearing(self) -> None:
        self.assertTrue(protect.links_text("DialogueInfo", "Topic", None))

    def test_a_name_outside_a_journal_is_link_bearing(self) -> None:
        self.assertTrue(protect.links_text("DialogueInfo", "Greeting", "Name"))

    def test_a_voice_line_is_not_link_bearing(self) -> None:
        """Hello, Idle, Attack... are a subtitle message box only."""
        self.assertFalse(protect.links_text("DialogueInfo", "Voice", None))

    def test_ini_text_is_not_link_bearing(self) -> None:
        self.assertFalse(protect.links_text("Ini"))

    def test_book_text_is_not_link_bearing(self) -> None:
        self.assertFalse(protect.links_text("Book"))


class EngineMatchingTest(unittest.TestCase):
    """topics_in reproduces KeywordSearch, not a whole-word regex."""

    def vocab(self, *topics: str) -> object:
        idx = _index_class()()
        idx.add_all([{"type": "Dialogue", "id": t, "dialogue_type": "Topic"}
                     for t in topics])
        return idx

    def test_the_longest_candidate_wins_an_overlap_not_the_leftmost(self) -> None:
        idx = self.vocab("gremio de luchadores", "maestro del gremio")
        self.assertEqual(idx.topics_in("Me ascendió a maestro del Gremio de Luchadores."),
                         {"gremio de luchadores"})

    def test_a_shorter_overlapping_candidate_still_wins_when_it_is_longest(self) -> None:
        idx = self.vocab("gremio de luchadores", "maestro del gremio de luchadores")
        self.assertEqual(idx.topics_in("Soy maestro del Gremio de Luchadores."),
                         {"maestro del gremio de luchadores"})

    def test_a_match_needs_no_separator_after_it(self) -> None:
        idx = self.vocab("sanador")
        self.assertEqual(idx.topics_in("Habla con la sanadora."), {"sanador"})

    def test_a_match_needs_a_separator_before_it(self) -> None:
        idx = self.vocab("piedra", "sanador")
        self.assertEqual(idx.topics_in("Sjoring Corazón-de-Piedra, el sanador."),
                         {"sanador"})

    def test_consecutive_separators_keep_original_offsets_and_all_prefixes(self) -> None:
        trie = protect.build_trie(["sol", "solar"])
        self.assertEqual(protect.trie_matches("Sol [SOLAR ", trie),
                         [(0, 3, "sol"), (5, 8, "sol"), (5, 10, "solar")])

    def test_the_start_of_the_text_and_the_engine_separators_open_a_match(self) -> None:
        idx = self.vocab("vivec")
        for text in ("Vivec me llama.", 'dijo "Vivec"', "(Vivec)", "[Vivec]",
                     "no\nVivec", "no\tVivec", "el 'Vivec'"):
            with self.subTest(text=text):
                self.assertEqual(idx.topics_in(text), {"vivec"})

    def test_a_topic_that_is_really_gone_is_reported(self) -> None:
        idx = self.vocab("escondrijo de fargoth")
        self.assertEqual(idx.topics_in("El escondrijo de Fargoth"),
                         {"escondrijo de fargoth"})
        self.assertEqual(idx.topics_in("El escondite de Fargoth"), set())

    def test_non_overlapping_topics_are_all_reported(self) -> None:
        idx = self.vocab("adalid", "nerevarine")
        self.assertEqual(idx.topics_in("Una vez sea adalid y Nerevarine."),
                         {"adalid", "nerevarine"})

    def test_cell_names_never_count_as_links(self) -> None:
        idx = _index_class()()
        idx.add_cells(["Balmora"])
        self.assertEqual(idx.topics_in("Vuelvo a Balmora."), set())

    def test_a_cell_records_name_is_no_phrase(self) -> None:
        # Cell names come from the table's answer (add_cells), never from a
        # Cell record, whose name goes back to English (TOOL-0632).
        idx = _index_class()()
        idx.add_all([{"type": "Cell", "name": "Balmora"}])
        self.assertEqual(idx.found("Vuelvo a Balmora."), [])

    def test_whole_word_drops_an_accidental_prefix_link(self) -> None:
        idx = self.vocab("entrega", "sanador")
        self.assertEqual(idx.topics_in("Me ha entregado la sanadora."),
                         {"entrega", "sanador"})
        self.assertEqual(idx.topics_in("Me ha entregado la sanadora.",
                                       whole_word=True), set())
        self.assertEqual(idx.topics_in("Espero la entrega del sanador.",
                                       whole_word=True),
                         {"entrega", "sanador"})

    def test_whole_word_keeps_a_match_at_the_end_of_the_text(self) -> None:
        idx = self.vocab("nerevarine")
        self.assertEqual(idx.topics_in("Soy el Nerevarine", whole_word=True),
                         {"nerevarine"})

    def test_the_mod_store_and_the_aligner_key_ids_by_the_same_fold(self) -> None:
        from tools.mods import merge, renames
        from tools.tree import align
        for fold in (merge.fold, renames.fold):
            self.assertEqual(fold("Plan"), "plan")
            self.assertNotEqual(fold("Órdenes"), fold("órdenes"))
            self.assertEqual(fold(None), "")
        self.assertEqual(align.info_sig({"speaker_id": "Caius"}),
                         align.info_sig({"speaker_id": "caius"}))
        self.assertNotEqual(align.info_sig({"speaker_id": "Élan"}),
                            align.info_sig({"speaker_id": "élan"}))

    def test_only_ascii_capitals_fold(self) -> None:
        # Intent: a capital outside A-Z matches only itself, as the engine's
        # ASCII-only toLower leaves it.
        # Why it exists: release 0.0.9 shipped the topic "Órdenes" while
        # Caius's greeting said "órdenes"; the checks folded "Ó" and passed,
        # the game never offered the topic and the main quest stopped.
        # Scenario: each spelling of the id against each spelling in a line.
        low = self.vocab("órdenes")
        self.assertEqual(low.topics_in("Discutamos tus órdenes."), {"órdenes"})
        self.assertEqual(low.topics_in("Órdenes nuevas."), set())
        cap = self.vocab("Órdenes")
        self.assertEqual(cap.topics_in("Órdenes nuevas."), {"Órdenes"})
        self.assertEqual(cap.topics_in("Discutamos tus órdenes."), set())
        mixed = self.vocab("Columbrete-Élfico")
        self.assertEqual(mixed.topics_in("Un COLUMBRETE-Élfico."), {"columbrete-Élfico"})
        self.assertEqual(mixed.topics_in("Un columbrete-élfico."), set())
        # The two spellings are two topics, as they are two ids to the engine.
        both = self.vocab("Órdenes", "órdenes")
        self.assertEqual(both.topics_in("Órdenes y más órdenes."), {"Órdenes", "órdenes"})
        # An ASCII capital still folds, so these name one topic.
        self.assertEqual(self.vocab("Plan", "plan").topics_in("PLAN y plan."), {"plan"})

    def test_an_empty_vocabulary_matches_nothing(self) -> None:
        self.assertEqual(self.vocab().topics_in("Cualquier cosa."), set())


if __name__ == "__main__":
    unittest.main()
