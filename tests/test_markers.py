"""Explicit links `@form#` as each text tool reads them (DECISIONS 388(2))."""
import unittest

from tools.checks import spell
from tools.edit import batch, ctx
from tools.links import link_marks
from tools.tree import markers, protect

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
               "script_text": "", "data": {"dialogue_type": "Topic"}}
        self.assertEqual(list(spell.record_texts(rec)), [("text", "Hola, forastera.")])

    def test_spelling_reads_a_quest_name_literally(self) -> None:
        """Intent: `record_texts` reads a line as the game shows it.
        Why it exists: the journal shows a quest name verbatim
        (protect.py#links_text), so its marks are what the player reads; it
        stripped them in every DialogueInfo. Scenario: a quest name and a
        Voice line keep their marks; a journal entry's body does not."""
        def read(kind: str, state: str | None) -> str:
            rec = {"type": "DialogueInfo", "id": "1", "text": "La @Casa Indoril#",
                   "script_text": "", "data": {"dialogue_type": kind}}
            if state is not None:
                rec["quest_state"] = state
            return dict(spell.record_texts(rec))["text"]
        self.assertEqual(read("Journal", "Name"), "La @Casa Indoril#")
        self.assertEqual(read("Voice", None), "La @Casa Indoril#")
        self.assertEqual(read("Journal", None), "La Casa Indoril")
        self.assertEqual(read("Topic", None), "La Casa Indoril")

    def test_the_marks_hide_exactly_where_the_engine_parses_hypertext(self) -> None:
        """Intent: `shown_as` strips the marks only in a text the engine parses.
        Why it exists: markers.py cannot import protect.py, so it keeps its
        own list of the parsed kinds (TOOL-0804); this holds the two together.
        Scenario: every dialogue kind, a quest name and a journal entry."""
        text = "Hola, @amigo#."
        for kind in ("Topic", "Greeting", "Persuasion", "Voice", "Journal", ""):
            for state in (None, "Name"):
                with self.subTest(kind=kind, state=state):
                    parsed = protect.links_text("DialogueInfo", kind, state) and kind != ""
                    self.assertEqual(markers.shown_as(text, kind, state),
                                     "Hola, amigo." if parsed else text)


class CtxTest(unittest.TestCase):
    def test_ctx_names_the_topic_each_marker_opens(self) -> None:
        topics = {"forastero": "forastero", "órdenes": "órdenes"}
        self.assertEqual(ctx.explicit_links("@forastera#, @Forastero#, @Ordenes#.",
                                            {"forastera": "forastero"}, topics), [
            "@forastera# -> forastero", "@Forastero# -> Forastero",
            "@Ordenes# -> Ordenes  (opens no live topic: no phrase-forms row)"])


class BatchApplyTest(unittest.TestCase):
    """`batch apply` holds a new marker to the one rule of every topic (plan
    docs/plans/impl/261210-2200-core-markup-links.md, C1)."""

    def check(self, iid: str, kind: str, new: str = "Bienvenida, @forastera#.",
              quest_state: str | None = None) -> list[str]:
        item = {"type": "DialogueInfo", "id": iid, "field": "text",
                "es_new": new, "note": "keeps archaic register: none",
                "meta": {"dialogue_type": kind}}
        rec = {"type": "DialogueInfo", "id": iid, "data": {"dialogue_type": kind},
               "quest_state": quest_state}
        vocab = protect.Vocabulary()
        for topic in ("forastero", "órdenes"):
            vocab.add({"type": "Dialogue", "id": topic, "dialogue_type": "Topic"})
        vocab.forms = {"forastera": "forastero", "Órdenes": "órdenes"}
        fails, _warns, _noop = batch.check_item(item, "Bienvenida, forastera.", vocab, [], rec)
        return [f for f in fails if "explicit link" in f]

    def test_a_marker_may_sit_in_any_spoken_line_and_a_journal_entry(self) -> None:
        for iid, kind in (("10F", "Greeting"), ("10", "Greeting"), ("10", "Topic"),
                          ("10", "Persuasion"), ("10", "Journal")):
            with self.subTest(kind=kind, id=iid):
                self.assertEqual(self.check(iid, kind), [])

    def test_a_marker_is_refused_where_the_engine_shows_the_marks(self) -> None:
        outside = ["an explicit link @...# outside a spoken line or a journal entry"]
        self.assertEqual(self.check("10F", "Voice"), outside)
        self.assertEqual(self.check("10", "Journal", quest_state="Name"), outside)

    def test_a_form_needs_a_row_unless_it_is_an_id_in_some_a_to_z_case(self) -> None:
        # The engine folds A to Z only, so "Órdenes" opens a topic only by
        # its row, and "Forastero" by its fold (DEC-0639).
        self.assertEqual(self.check("10", "Greeting", "@Órdenes# y @Forastero#."), [])
        self.assertEqual(self.check("10", "Greeting", "@forasteras# y @Ordenes#."),
                         ["an explicit link that opens no live topic (a form other than a "
                          "topic id takes a phrase-forms row): @Ordenes#, @forasteras#"])


if __name__ == "__main__":
    unittest.main()
