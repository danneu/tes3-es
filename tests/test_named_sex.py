"""The named-sex check: a title before a name agrees with that NPC's sex."""

import os
import tempfile
import unittest
from typing import Any

from tools.checks import named_sex
from tools.checks.named_sex import Chain, Part, Text


def npc(nid: str, name: str, female: bool, klass: str = "Monk") -> dict[str, Any]:
    return {"type": "Npc", "id": nid, "name": name, "class": klass,
            "npc_flags": "FEMALE | AUTO_CALCULATE" if female else "AUTO_CALCULATE"}


def name_row(nid: str, english: str, spanish: str, status: str = "own") -> dict[str, str]:
    return {"type": "Npc", "id": nid, "field": "name", "english": english, "spanish": spanish,
            "status": status}


def rank_row(english: str, spanish: str) -> dict[str, str]:
    return {"type": "Faction", "id": "navy", "field": "rank_names[0]", "english": english,
            "spanish": spanish, "status": "own"}


def chain(*parts: Part) -> Chain:
    return named_sex.chain_of(list(parts))


WORLD_NPCS = [npc("an_deesei", "An-Deesei", True)]
WORLD = chain(Part(
    [name_row("an_deesei", "An-Deesei", "An-Deesei"),
     name_row("garisa", "Garisa Llethri", "Garisa Llethri"),
     name_row("rone", "Tibera Rone", "Tibera Rone"),
     name_row("raynasa", "Raynasa Rethan", "Raynasa Rethan"),
     name_row("mora", "Mora Gindal", "Mora Gindal"),
     name_row("cassia", "Cassia Vendicci", "Cassia Vendicci"),
     rank_row("Commodore", "Comodoro")],
    [npc("an_deesei", "An-Deesei", True), npc("garisa", "Garisa Llethri", False),
     npc("rone", "Tibera Rone", True), npc("raynasa", "Raynasa Rethan", True),
     npc("mora", "Mora Gindal", True), npc("cassia", "Cassia Vendicci", True)]))


def kinds(english: str, spanish: str, kind: str = "DialogueInfo",
          world: Chain = WORLD) -> list[tuple[str, str]]:
    found = named_sex.findings([Text(kind, "1", "t", english, spanish)], world)
    return [(item.kind, item.span) for item in found]


class JudgeTests(unittest.TestCase):

    def test_a_masculine_title_before_a_woman_is_found(self) -> None:
        self.assertEqual(kinds("Speak with the monk An-Deesei.",
                               "Habla con el monje An-Deesei."),
                         [("npc", "el monje An-Deesei")])
        self.assertEqual(kinds("Speak with the monk An-Deesei.",
                               "Habla con la monja An-Deesei."), [])

    def test_a_feminine_title_before_a_man_is_found(self) -> None:
        self.assertEqual(kinds("son of Redoran Councilor Garisa Llethri",
                               "hijo de la consejera Redoran Garisa Llethri", "Book"),
                         [("npc", "la consejera Redoran Garisa Llethri")])

    def test_the_article_is_judged_against_the_title_on_its_own(self) -> None:
        # "la comodoro": the article fits her, the rank does not.
        self.assertEqual(kinds("Commodore Rone", "la comodoro Rone"),
                         [("article", "la comodoro Rone")])
        self.assertEqual(kinds("Master X", "el maestra Nadie"),
                         [("article", "el maestra Nadie")])
        self.assertEqual(kinds("Commodore Rone", "la comodora Rone"), [])

    def test_a_one_form_title_takes_its_article_s_sex(self) -> None:
        self.assertEqual(kinds("Commander An-Deesei", "el comandante An-Deesei"),
                         [("npc", "el comandante An-Deesei")])
        self.assertEqual(kinds("Commander An-Deesei", "la comandante An-Deesei"), [])
        self.assertEqual(kinds("Commander An-Deesei", "Comandante An-Deesei"), [])

    def test_a_loan_the_english_puts_before_the_same_person_passes(self) -> None:
        # DEC-0013: "Lord" before a woman's name follows an English "Lord".
        self.assertEqual(kinds("the Hlaalu lord Raynasa Rethan",
                               "la lord Hlaalu Raynasa Rethan"), [])
        self.assertEqual(kinds("Lord Raynasa Rethan is here.", "Lord Raynasa Rethan está."), [])
        # Another word, or the loan before another person, is no excuse.
        self.assertEqual(kinds("Lady Raynasa Rethan", "Lord Raynasa Rethan"),
                         [("npc", "Lord Raynasa Rethan")])
        self.assertEqual(kinds("Lord Rethan Uvi met Raynasa Rethan.",
                               "Lord Raynasa Rethan conoció a Uvi."),
                         [("npc", "Lord Raynasa Rethan")])

    def test_one_shared_word_names_nobody(self) -> None:
        # "Rone" alone is no NPC's full name: the token is not judged.
        self.assertEqual(kinds("Commodore Rone", "el comodoro Rone"), [])

    def test_a_book_needs_two_words_of_a_name(self) -> None:
        world = chain(Part([name_row("rael", "Rael", "Rael")], [npc("rael", "Rael", True)]))
        self.assertEqual(kinds("Commander Rael", "el comandante Rael", "Book", world), [])
        self.assertEqual(kinds("Commander Rael", "el comandante Rael", "DialogueInfo", world),
                         [("npc", "el comandante Rael")])

    def test_the_english_title_of_the_same_person_drops_it(self) -> None:
        self.assertEqual(kinds("Prince Mora Gindal", "el príncipe Mora Gindal"), [])

    def test_a_shared_surname_in_the_english_does_not_drop_it(self) -> None:
        # Codex: "Prince Mora" is no tie to Mora Gindal; only her whole name,
        # or two of its words, is.
        self.assertEqual(kinds("Prince Mora visited Mora Gindal.",
                               "El príncipe Mora visitó al señor Mora Gindal."),
                         [("npc", "al señor Mora Gindal")])

    def test_an_unknown_name_is_judged_by_the_english_title_of_that_name(self) -> None:
        self.assertEqual(kinds("Empress Herda ruled.", "El emperador Herda reinó."),
                         [("english", "El emperador Herda")])
        self.assertEqual(kinds("Empress Herda ruled.", "La emperatriz Herda reinó."), [])
        # Another name's title marks nothing.
        self.assertEqual(kinds("Mother B and Agent B.", "Madre B y el emperador B Uno."), [])

    def test_a_name_the_english_titles_both_ways_marks_nothing(self) -> None:
        self.assertEqual(kinds("Lady Vendicci, mister Vendicci", "el señor Vendicci"), [])

    def test_markers_and_tags_are_read_through(self) -> None:
        self.assertEqual(kinds("the monk An-Deesei", "<BR>el monje @An-Deesei#"),
                         [("npc", "el monje An-Deesei")])

    def test_a_rank_head_noun_takes_its_feminine(self) -> None:
        titles = named_sex.lexicon(["Gran patriarca", "Comodoro", "Esclavo"])
        self.assertEqual((titles["patriarca"], titles["matriarca"]), ("m", "f"))
        self.assertEqual((titles["comodoro"], titles["comodora"]), ("m", "f"))
        self.assertNotIn("esclavo", titles)

    def test_a_one_form_rank_gets_no_feminine(self) -> None:
        # Codex: "Cabo" would give "caba", and "la cabo X" an article finding.
        self.assertNotIn("cabo", named_sex.lexicon(["Cabo"]))
        world = chain(Part([rank_row("Corporal", "Cabo")], WORLD_NPCS))
        self.assertEqual(kinds("Corporal An-Deesei", "la cabo An-Deesei", world=world), [])

    def test_a_titled_name_many_npcs_share_names_nobody(self) -> None:
        many = [npc(f"c{n}", "Capitán Uno", True) for n in range(named_sex.GENERIC + 1)]
        world = chain(Part([], many))
        self.assertEqual(kinds("Captain Uno", "el capitán Uno", world=world), [])
        world = chain(Part([], many[:1]))
        self.assertEqual(kinds("Captain Uno", "el capitán Uno", world=world),
                         [("npc", "el capitán Uno")])


class ChainTests(unittest.TestCase):

    def test_a_later_layer_s_record_of_an_id_wins(self) -> None:
        world = chain(Part([name_row("x", "Uvi Ra", "Uvi Ra")], [npc("x", "Uvi Ra", False)]),
                      Part([], [npc("x", "Uvi Ra", True)]))
        self.assertTrue(world.people["x"].female)
        self.assertEqual(kinds("the monk Uvi Ra", "el monje Uvi Ra", world=world),
                         [("npc", "el monje Uvi Ra")])

    def test_an_ancestor_does_not_see_a_descendant_s_npcs(self) -> None:
        ancestor = chain(Part([], [npc("a", "Ama Ru", False)]))
        self.assertEqual(kinds("the monk Ola Vu", "el monje Ola Vu", world=ancestor), [])

    def test_an_unseen_name_and_a_class_name_name_nobody(self) -> None:
        world = chain(Part([name_row("u", "Edda Unseen", "Edda Unseen", "an unseen name row"),
                            {"type": "Class", "id": "guard", "field": "name",
                             "english": "Guard", "spanish": "Guardia", "status": "own"}],
                           [npc("u", "Edda Unseen", True), npc("g", "Guardia", True)],
                           {"someone"}))
        self.assertNotIn("u", world.people)
        self.assertEqual(kinds("the monk Guardia", "el monje Guardia", world=world), [])


class ReportTests(unittest.TestCase):

    def test_a_row_excuses_its_span_and_a_row_that_excuses_none_is_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "named-sex-keep.tsv")
            with open(path, "w", encoding="utf-8") as out:
                out.write("# record\ttopic\tspan\tnote\n"
                          "Book:b\t-\tLord Ofelia\tDEC-0013 loan.\n"
                          "Book:b\t-\tLord Gone\tNo longer said.\n")
            keep = named_sex.read_keep(path)
            found = [named_sex.Finding("Book:b", "", "loan", "Lord Ofelia", "f"),
                     named_sex.Finding("Book:b", "", "npc", "lord Ofelia", "f")]
            lines, problems, stale = named_sex.report(found, keep)
        # The span is pinned: another spelling is judged afresh.
        self.assertEqual((problems, stale), (1, 1))
        self.assertEqual(lines[-1], "named-sex: 1 problems, 1 stale (1 kept)")


if __name__ == "__main__":
    unittest.main()
