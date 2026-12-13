"""`lint`'s name mentions: a record named in prose takes its Spanish name."""

import os
import tempfile
import unittest

from tools.terms import name_mentions
from tools.terms.name_mentions import Name, Part, Text
from tools.tree import keeps

HEADER = "# kind\trecord\tenglish\tpin\tnote\n"


def keep(*rows: str) -> keeps.Keeps:
    """A keep file holding `rows`, read as the check reads it."""
    handle, path = tempfile.mkstemp(suffix=".tsv")
    with os.fdopen(handle, "w", encoding="utf-8") as stream:
        stream.write(HEADER + "".join(row + "\n" for row in rows))
    try:
        return name_mentions.read_keep(path)
    finally:
        os.unlink(path)


def name(english: str, spanish: str, layer: str = "core", kind: str = "Activator",
         record: str = "") -> Name:
    return Name(kind, record or english, english, spanish, layer)


def text(english: str, spanish: str, record: str = "1", layer: str = "core",
         topic: str = "t") -> Text:
    return Text("DialogueInfo", record, topic, english, spanish, layer)


def run(parts: list[Part], kept: keeps.Keeps | None = None,
        terms: dict[str, set[str]] | None = None) -> name_mentions.Report:
    return name_mentions.run(parts, terms or {}, kept or keep())


def misses(report: name_mentions.Report) -> list[tuple[str, str]]:
    return [(item.record, item.english) for item in report.mentions if item.status == "miss"]


class IndexTest(unittest.TestCase):
    def test_a_word_the_prose_writes_in_lower_case_is_no_name(self) -> None:
        part = Part("core", [name("Bread", "Pan"), name("Balmora", "Balmora")],
                    [text("Fresh bread in Balmora.", "Pan fresco en Balmora."),
                     text("Bread is good.", "El pan es bueno.")])
        found = name_mentions.index([part], {"bread", "fresh", "in", "is", "good"})
        self.assertIn("balmora", found.entries)
        self.assertNotIn("bread", found.entries)

    def test_article_and_phrase_names_are_dropped(self) -> None:
        part = Part("core", [name("The Mistress", "La señora"), name("Help yourself", "Sírvete"),
                             name("The Swallow's Nest", "El Nido de la Golondrina")])
        found = name_mentions.index([part], set())
        self.assertEqual(set(found.entries), {"the swallow's nest"})

    def test_class_and_rank_names_and_unseen_rows_are_dropped(self) -> None:
        part = Part("tr", [name("Buoyant Armiger", "Armígero boyante"),
                           name("Aarlen Lleranoth", "Aarlen Lleranoth", kind="Book")],
                    generic={"buoyant armiger"}, hidden={("Book", "aarlen lleranoth")})
        self.assertEqual(name_mentions.index([part], set()).entries, {})

    def test_an_unseen_row_hides_only_its_own_layers_record(self) -> None:
        core = Part("core", [name("Blacklight", "Luz-Negra", record="sign")],
                    hidden={("Activator", "blacklight")})
        td = Part("td", [name("Blacklight", "Blacklight", layer="td", record="banner")])
        self.assertEqual(name_mentions.index([core, td], set()).entries["blacklight"].spanish,
                         {"Blacklight"})
        seen = Part("core", [name("Blacklight", "Luz-Negra", record="sign")])
        hides = Part("td", [name("Blacklight", "Blacklight", layer="td", record="banner")],
                     hidden={("Activator", "blacklight")})
        self.assertEqual(name_mentions.index([seen, hides], set()).entries["blacklight"].spanish,
                         {"Luz-Negra"})

    def test_a_later_layer_wins_its_record(self) -> None:
        core = Part("core", [name("Blacklight", "Luz-Negra", record="sign")])
        mod = Part("td", [name("Blacklight", "Blacklight", layer="td", record="sign")])
        found = name_mentions.index([core, mod], set())
        self.assertEqual(found.entries["blacklight"].spanish, {"Blacklight"})


class MentionTest(unittest.TestCase):
    def found(self, *names: Name) -> name_mentions.Index:
        return name_mentions.index([Part("core", list(names))], set())

    def keys(self, english: str, found: name_mentions.Index) -> list[str]:
        return [key for key, _begin, _end in name_mentions.mentions(english, found)]

    def test_case_is_ignored_but_the_first_capital_kept(self) -> None:
        found = self.found(name("Cyrodiil City", "Ciudad de Cyrodiil"))
        self.assertEqual(self.keys("the unrest in Cyrodiil city grows", found), ["cyrodiil city"])
        self.assertEqual(self.keys("the unrest in cyrodiil city grows", found), [])

    def test_a_possessive_ends_the_name(self) -> None:
        found = self.found(name("Cyrodiil City", "Ciudad de Cyrodiil"))
        self.assertEqual(self.keys("You'd fit in at Cyrodiil City's Arena.", found),
                         ["cyrodiil city"])

    def test_the_longest_name_wins(self) -> None:
        found = self.found(name("Seyda Neen", "Seyda Neen"),
                           name("Seyda Neen Lighthouse", "Faro de Seyda Neen"))
        self.assertEqual(self.keys("Go to the Seyda Neen Lighthouse.", found),
                         ["seyda neen lighthouse"])

    def test_a_capitalised_neighbour_makes_a_longer_name(self) -> None:
        found = self.found(name("House Redoran", "Casa Redoran"), name("Balmora", "Balmora"))
        self.assertEqual(self.keys("Ask the House Redoran Councilors.", found), [])
        self.assertEqual(self.keys("He met Vivec Balmora there.", found), [])

    def test_a_title_or_a_sentence_start_does_not_hide_a_name(self) -> None:
        found = self.found(name("Garisa Llethri", "Garisa Llethri"))
        self.assertEqual(self.keys("Ask Councilor Garisa Llethri.", found), ["garisa llethri"])
        self.assertEqual(self.keys("Done. Garisa Llethri waits.", found), ["garisa llethri"])

    def test_plain_words_at_a_sentence_start_are_no_mention(self) -> None:
        found = name_mentions.index([Part("core", [name("Silver Scales", "Balanza de plata")])],
                                    {"silver", "scales"})
        self.assertEqual(self.keys("Silver scales covered his skin.", found), [])


class VerdictTest(unittest.TestCase):
    def test_forms_article_and_plural_pass(self) -> None:
        part = Part("core", [name("Ash Ghoul", "El necrófago de ceniza")],
                    [text("Two Ash Ghoul are here.", "Hay dos necrófagos de ceniza.")])
        self.assertEqual(misses(run([part])), [])

    def test_a_linked_topic_holding_the_name_passes(self) -> None:
        part = Part("core", [name("Cyrodiil City", "Ciudad de Cyrodiil")],
                    [text("with all the unrest in Cyrodiil city",
                          "con toda la @intranquilidad en Cyrodiil#")],
                    topics={"Unrest in Cyrodiil City": "Intranquilidad en Cyrodiil"})
        self.assertEqual(misses(run([part])), [])
        unlinked = Part("core", part.names, [text("with all the unrest in Cyrodiil city",
                                                  "con toda la intranquilidad en Cyrodiil")],
                        topics=part.topics)
        # Unlinked, the lowered "city" leaves the proper part to judge: a
        # lenient pass, listed for review.
        self.assertEqual([item.status for item in run([unlinked]).mentions], ["lenient"])

    def test_another_name_of_the_place_misses(self) -> None:
        part = Part("tr", [name("Cyrodiil City", "Ciudad de Cyrodiil")],
                    [text("I fought in the Arena in Cyrodiil City.",
                          "Luché en el Coliseo de la Ciudad Imperial, en Cyrodiil."),
                     text("in the Elder Council in Cyrodiil City.",
                          "residen en Cyrodiil, en el Antiguo Consejo de la capital de Cyrodiil.",
                          record="2")])
        self.assertEqual(misses(run([part])), [("DialogueInfo:1", "Cyrodiil City"), ("DialogueInfo:2", "Cyrodiil City")])

    def test_an_upper_case_heading_is_no_lowered_mention(self) -> None:
        part = Part("tr", [name("Cyrodiil City", "Ciudad de Cyrodiil")],
                    [text("CYRODIIL CITY", "Ciudad Imperial, en Cyrodiil.")])
        self.assertEqual(misses(run([part])), [("DialogueInfo:1", "Cyrodiil City")])

    def test_lenient_takes_agreement_short_words_and_cell_order(self) -> None:
        part = Part("core", [name("Battlemage", "Mago de combate"),
                             name("Caldera Mine", "Caldera, Mina"),
                             name("Snow Bear Left Pauldron", "Hombrera izq. de oso de las nieves")],
                    [text("a Battlemage came", "llegó una maga de combate"),
                     text("at Caldera Mine", "en la Mina de Caldera", record="2"),
                     text("a Snow Bear Left Pauldron", "una hombrera izquierda de oso de las nieves",
                          record="3")])
        report = run([part])
        self.assertEqual(misses(report), [])
        self.assertEqual(sorted(item.record for item in report.mentions), ["DialogueInfo:1", "DialogueInfo:2", "DialogueInfo:3"])

    def test_lenient_refuses_a_long_word_between(self) -> None:
        part = Part("core", [name("Molag Amur Ridge", "Cresta de Molag Amur")],
                    [text("near Molag Amur Ridge", "cerca de la cresta desolada de Molag Amur")])
        self.assertEqual(misses(run([part])), [("DialogueInfo:1", "Molag Amur Ridge")])

    def test_a_lowered_mention_needs_only_its_proper_part(self) -> None:
        part = Part("core", [name("Molag Amur Region", "Región de Molag Amur")],
                    [text("the desolate Molag Amur region", "la región desolada de @Molag Amur#")])
        report = run([part])
        self.assertEqual([item.status for item in report.mentions], ["lenient"])

    def test_a_title_may_stand_apart_from_the_name(self) -> None:
        part = Part("td", [name("Duchess Bredami Vaynth", "Duquesa Bredami Vaynth", kind="Npc")],
                    [text("Firewatch's Duchess Bredami Vaynth", "la duquesa de Firewatch, Bredami Vaynth")])
        self.assertEqual(run([part]).mentions, [])

    def test_a_term_form_passes(self) -> None:
        part = Part("core", [name("Fighters Guild", "Gremio de Luchadores")],
                    [text("the Fighters Guild hires", "el gremio de guerreros contrata")])
        self.assertEqual(misses(run([part], terms={"fighters guild": {"gremio de guerreros"}})), [])


class AncestorTest(unittest.TestCase):
    def test_an_ancestors_prose_is_judged_against_a_name_only_this_layer_gives(self) -> None:
        core = Part("core", [name("Balmora", "Balmora")],
                    [text("near Blacklight and Balmora", "cerca de Luz-Negra y de Balmora", "c1")])
        mod = Part("td", [name("Blacklight", "Blacklight", layer="td")],
                   [text("Blacklight's walls", "Las murallas de Blacklight", "m1", layer="td")])
        report = run([core, mod])
        self.assertEqual([(item.record, item.ancestor) for item in report.mentions],
                         [("DialogueInfo:c1", True)])
        self.assertIn("an ancestor's prose renders this name row otherwise",
                      report.mentions[0].line())

    def test_a_name_an_ancestor_also_gives_is_its_runs_to_judge(self) -> None:
        core = Part("core", [name("Balmora", "Balmora")],
                    [text("in Balmora", "en la ciudad", "c1")])
        mod = Part("td", [name("Balmora", "Balmora", layer="td", record="sign")])
        self.assertEqual(run([core, mod]).mentions, [])


class KeepTest(unittest.TestCase):
    PART = Part("core", [name("Moonshadow", "Sombra lunar", kind="Spell"),
                         name("Neminda", "Neminda", kind="Npc")],
                [text("Azura of Moonshadow", "Azura, de la Sombra de la Luna", "1"),
                 text("I gave it to Neminda.", "Se lo di a Edwinna.", "2")])

    def test_sense_and_record_rows_excuse_and_count(self) -> None:
        kept = keep("sense\t-\tMoonshadow\tof Moonshadow\tthe realm",
                    "record\tDialogueInfo:2\tNeminda\tNeminda\tthe quest is Edwinna's")
        report = run([self.PART], kept)
        self.assertEqual((report.mentions, report.kept, report.stale), ([], 2, []))

    def test_a_row_pinned_to_an_old_name_is_stale(self) -> None:
        kept = keep("record\tDialogueInfo:2\tNeminda\tNeminda la Vieja\tthe quest is Edwinna's")
        report = run([self.PART], kept)
        self.assertEqual(misses(report), [("DialogueInfo:2", "Neminda")])
        self.assertEqual([row.values[1] for row in report.stale], ["DialogueInfo:2"])

    def test_the_summary_says_report_only(self) -> None:
        self.assertIn("report-only", run([self.PART]).summary())


if __name__ == "__main__":
    unittest.main()
