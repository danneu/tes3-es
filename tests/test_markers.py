"""Explicit links `@form#` as each text tool reads them (DECISIONS 388(2))."""
import unittest

from tools.checks import spell
from tools.edit import batch
from tools.links import link_marks
from tools.tree import protect

FORMS = {"forastera": "forastero", "Forastera": "forastero"}


class HyperlinkTest(unittest.TestCase):
    def setUp(self) -> None:
        self.trie = protect.build_trie(["forastero", "sanador", "mi amigo"])

    def topics(self, text: str) -> list[str]:
        return [t for _b, _e, t in protect.hyperlinks(text, self.trie, FORMS)]

    def test_a_marker_links_its_mapped_topic(self) -> None:
        self.assertEqual(self.topics("Bienvenida, @forastera#."), ["forastero"])
        self.assertEqual(self.topics("@Forastera#, hola."), ["forastero"])

    def test_no_plain_match_runs_inside_or_across_a_marker(self) -> None:
        # Stripping the marks first would link "sanador" inside "sanadora".
        self.assertEqual(self.topics("@sanadora# y mi amigo"), ["mi amigo"])
        self.assertEqual(self.topics("mi @amigo#"), [])

    def test_a_marker_reaches_a_topic_only_as_the_engine_folds_it(self) -> None:
        trie = protect.build_trie(["órdenes", "Argoniano"])
        forms = {"Órdenes": "órdenes", "argoniana": "Argoniano", "Mandatos": "Órdenes"}

        def topics(text: str) -> list[str]:
            return [t for _b, _e, t in protect.hyperlinks(text, trie, forms)]

        self.assertEqual(topics("@Órdenes# nuevas"), ["órdenes"])
        self.assertEqual(topics("una @argoniana#"), ["argoniano"])
        # The row's topic is spelled with a capital the engine does not fold.
        self.assertEqual(topics("@Mandatos# nuevos"), [])

    def test_a_markup_topic_links_only_by_its_marker(self) -> None:
        # DEC-0720: its `.mrk` keyword is in no text, so a plain mention
        # links nothing, and a marker in any A to Z case, or a mapped form,
        # opens it. The keyword's key is exact, as the engine's lookup is.
        trie = protect.build_trie(["bebida", "comida y bebida", "sanador"],
                                  {"bebida": "~bebida~"})
        forms = {"bebidas": "bebida"}

        def topics(text: str) -> list[str]:
            return [t for _b, _e, t in protect.hyperlinks(text, trie, forms)]

        self.assertEqual(topics("Una bebida, sanador."), ["sanador"])
        self.assertEqual(topics("Una @bebida#, @Bebida# y @bebidas#."),
                         ["bebida", "bebida", "bebida"])
        self.assertEqual(topics("Comida y bebida."), ["comida y bebida"])
        other = protect.build_trie(["bebida"], {"Bebida": "~bebida~"})
        self.assertEqual([t for _b, _e, t in protect.hyperlinks("Una bebida.", other)],
                         ["bebida"])

    def test_a_stretch_after_a_marker_starts_a_word(self) -> None:
        self.assertEqual(self.topics("@forastera#sanador"), ["forastero", "sanador"])

    def test_without_markers_it_is_the_keyword_walk(self) -> None:
        text = "El sanador y el forastero."
        self.assertEqual(protect.hyperlinks(text, self.trie),
                         protect.resolve_overlaps(protect.trie_matches(text, self.trie)))

    def test_a_vocabulary_resolves_through_its_forms(self) -> None:
        vocab = protect.Vocabulary()
        vocab.add({"type": "Dialogue", "id": "forastero", "dialogue_type": "Topic"})
        vocab.forms = dict(FORMS)
        self.assertEqual(vocab.topics_in("Hola, @forastera#."), {"forastero"})

    def test_an_inverted_mark_never_hides_an_explicit_link(self) -> None:
        self.assertEqual(link_marks.lost_links("¡@Forastera#!", self.trie), [])
        self.assertEqual(link_marks.lost_links("¡Forastero!", self.trie), ["forastero"])


class ShownTextTest(unittest.TestCase):
    def test_spelling_reads_the_shown_form(self) -> None:
        rec = {"type": "DialogueInfo", "id": "1F", "text": "Hola, @forastera#.",
               "script_text": ""}
        self.assertEqual(list(spell.record_texts(rec)), [("text", "Hola, forastera.")])


class BatchApplyTest(unittest.TestCase):
    def check(self, iid: str, kind: str, new: str = "Bienvenida, @forastera#.") -> list[str]:
        item = {"type": "DialogueInfo", "id": iid, "field": "text",
                "es_new": new, "note": "keeps archaic register: none",
                "meta": {"dialogue_type": kind}}
        rec = {"type": "DialogueInfo", "id": iid, "data": {"dialogue_type": kind}}
        vocab = protect.Vocabulary()
        for topic in ("forastero", "órdenes"):
            vocab.add({"type": "Dialogue", "id": topic, "dialogue_type": "Topic"})
        fails, _warns, _noop = batch.check_item(item, "Bienvenida, forastera.", vocab, [], rec)
        return [f for f in fails if "explicit link" in f]

    def test_a_marker_is_refused_outside_a_female_twins_spoken_line(self) -> None:
        self.assertEqual(self.check("10F", "Greeting"), [])
        self.assertEqual(len(self.check("10", "Greeting")), 1)
        self.assertEqual(len(self.check("10F", "Voice")), 1)

    def test_a_case_form_may_mark_a_spoken_line_anyone_hears(self) -> None:
        # The engine folds A to Z only, so "Órdenes" needs the mark (DEC-0639).
        self.assertEqual(self.check("10", "Greeting", "@Órdenes# nuevas."), [])
        self.assertEqual(self.check("10", "Voice", "@Órdenes# nuevas."),
                         ["an explicit link @...# outside a spoken line"])
        # A to Z folds, so this capital needs no mark; a second form is named.
        self.assertEqual(self.check("10", "Greeting", "@Forastero#, @Órdenes# y @forastera#."),
                         ["an explicit link outside a female twin that is not a topic id in "
                          "another case: @Forastero#, @forastera#"])


if __name__ == "__main__":
    unittest.main()
