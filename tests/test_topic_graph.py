import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import topic_collisions  # noqa: E402
import topic_graph  # noqa: E402
import topics as topic_registry  # noqa: E402

Record = dict[str, object]

ALIGNED_COLUMNS = ["type", "id", "field", "en", "es", "match", "topic",
                   "layer", "scope", "en_sources", "es_sources"]


def info(iid: str, dialogue_type: str, text: str, speaker: str = "") -> Record:
    return {"type": "DialogueInfo", "id": iid, "flags": "",
            "data": {"dialogue_type": dialogue_type, "speaker_sex": "Any"},
            "speaker_id": speaker, "speaker_race": "", "speaker_class": "",
            "speaker_faction": "", "text": text}


def topic(name: str, dialogue_type: str, *infos: Record) -> list[Record]:
    return [{"type": "Dialogue", "id": name, "flags": "",
             "dialogue_type": dialogue_type}, *infos]


class TopicGraphTest(unittest.TestCase):
    """The Spanish hyperlink graph against the English one, end to end."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.src = os.path.join(self.root, "src", "core", "31_Dialogue")
        os.makedirs(self.src)
        self.en_path = os.path.join(self.root, "english.json")
        self.aligned = os.path.join(self.root, "aligned.tsv")
        self.out = os.path.join(self.root, "topic-graph.tsv")
        self.ok = os.path.join(self.root, "topic-collisions-ok.tsv")
        self.keep = os.path.join(self.root, "topic-graph-keep.tsv")
        self.english: list[Record] = []
        self.rows: list[tuple[str, str, str, str]] = []  # (info id, topic, English, match)

    def tearDown(self) -> None:
        self.temp.cleanup()

    # --- fixture -----------------------------------------------------------

    def add_spanish(self, name: str, records: list[Record]) -> None:
        path = os.path.join(self.src, name + ".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False)

    def add_english(self, records: list[Record]) -> None:
        self.english.extend(records)

    def add_alignment(self, iid: str, es_topic: str, en: str, match: str = "id") -> None:
        self.rows.append((iid, es_topic, en, match))

    def write_exceptions(self, path: str, rows: list[tuple[str, str, str]]) -> None:
        columns = (topic_graph.KEEP_COLUMNS if path == self.keep
                   else topic_graph.OK_COLUMNS)
        with open(path, "w", encoding="utf-8") as f:
            f.write("# note required\n")
            f.write("# " + "\t".join(columns) + "\n")
            for row in rows:
                f.write("\t".join(row) + "\n")

    def run_check(self) -> tuple[list[dict[str, str]], int, int]:
        with open(self.en_path, "w", encoding="utf-8") as f:
            json.dump(self.english, f, ensure_ascii=False)
        with open(self.aligned, "w", encoding="utf-8") as f:
            f.write("\t".join(ALIGNED_COLUMNS) + "\n")
            for iid, es_topic, en, match in self.rows:
                f.write("\t".join([
                    "DialogueInfo", iid, "text", en, "", match, es_topic,
                    "core", "core", "[]", "[]"]) + "\n")
        missing, stray, kept, stale = topic_graph.check(
            self.aligned, [os.path.dirname(self.src)], [self.en_path],
            self.out, self.ok, self.keep)
        with open(self.out, encoding="utf-8") as f:
            head = f.readline().rstrip("\n").split("\t")
            found = [dict(zip(head, line.rstrip("\n").split("\t")))
                     for line in f]
        self.assertEqual((missing, stray), (
            sum(1 for r in found if r["kind"] == "missing"),
            sum(1 for r in found if r["kind"] == "stray")))
        return found, kept, len(stale)

    def smuggling(self, *, speaker: str = "") -> None:
        """One paired topic: English "smuggling", Spanish "contrabando"."""
        self.add_english(topic("smuggling", "Topic",
                               info("s1", "Topic", "Smuggling is bad business.",
                                    speaker)))
        self.add_spanish("contrabando", topic(
            "contrabando", "Topic",
            info("s1", "Topic", "El contrabando es mal negocio.", speaker)))
        self.add_alignment("s1", "contrabando", "Smuggling is bad business.")

    def greeting(self, iid: str, en: str, es: str, speaker: str = "npc",
                 dialogue_type: str = "Greeting") -> None:
        self.add_english(topic("Greeting 1", "Greeting",
                               info(iid, dialogue_type, en, speaker)))
        self.add_spanish("Greeting 1", topic(
            "Greeting 1", "Greeting", info(iid, dialogue_type, es, speaker)))
        self.add_alignment(iid, "Greeting 1", en)

    # --- the two directions ------------------------------------------------

    def test_a_topic_the_english_links_and_the_spanish_drops_is_missing(self) -> None:
        self.smuggling()
        self.greeting("g1", "I hear talk of smuggling here.",
                      "Aquí se habla de asuntos turbios.")
        found, _kept, _stale = self.run_check()
        self.assertEqual([(r["kind"], r["topic_en"], r["topic_es"], r["id"])
                          for r in found],
                         [("missing", "smuggling", "contrabando", "g1")])

    def test_a_topic_only_the_spanish_links_is_stray(self) -> None:
        self.smuggling()
        self.greeting("g1", "I hear talk of dark dealings here.",
                      "Aquí se habla de contrabando.")
        found, _kept, _stale = self.run_check()
        self.assertEqual([(r["kind"], r["topic_es"], r["topic_en"], r["id"])
                          for r in found],
                         [("stray", "contrabando", "smuggling", "g1")])

    def test_a_line_that_keeps_the_link_reports_nothing(self) -> None:
        self.smuggling()
        self.greeting("g1", "I hear talk of smuggling here.",
                      "Aquí se habla de contrabando.")
        found, _kept, _stale = self.run_check()
        self.assertEqual(found, [])

    # --- the two rules that narrow a walk ----------------------------------

    def test_a_topic_response_echoing_its_own_topic_is_not_a_link(self) -> None:
        """The player clicked the topic to hear the line, in both languages."""
        self.add_english(topic("smuggling", "Topic",
                               info("s1", "Topic", "Smuggling? I know nothing.")))
        self.add_spanish("contrabando", topic(
            "contrabando", "Topic",
            info("s1", "Topic", "Contrabando? No sé nada.")))
        self.add_alignment("s1", "contrabando", "Smuggling? I know nothing.")
        found, _kept, _stale = self.run_check()
        self.assertEqual(found, [])

    def test_a_speaker_with_no_compatible_response_does_not_link(self) -> None:
        """Neither side links a topic this speaker has no response on."""
        self.smuggling(speaker="otro")
        self.greeting("g1", "I hear talk of smuggling here.",
                      "Aquí se habla de contrabando.", speaker="npc")
        found, _kept, _stale = self.run_check()
        self.assertEqual(found, [])

    def test_a_voice_line_links_nothing_in_either_language(self) -> None:
        """A Voice line is only a subtitle message box
        (dialoguemanagerimp.cpp:655-656): no missing and no stray row, while
        the same pair of texts in a Greeting reports both."""
        self.smuggling()
        for iid, en, es in (("m", "I hear talk of smuggling here.",
                             "Aquí se habla de asuntos turbios."),
                            ("s", "I hear talk of dark dealings here.",
                             "Aquí se habla de contrabando.")):
            for name, kind in (("Hello", "Voice"), ("Greeting 1", "Greeting")):
                rid = kind[0].lower() + iid
                self.add_english(topic(name, kind, info(rid, kind, en)))
                self.add_spanish(f"{name} {iid}", topic(
                    name, kind, info(rid, kind, es)))
                self.add_alignment(rid, name, en)
        found, _kept, _stale = self.run_check()
        self.assertEqual(sorted((r["kind"], r["id"]) for r in found),
                         [("missing", "gm"), ("stray", "gs")])

    # --- exceptions --------------------------------------------------------

    def test_an_exception_silences_a_row_and_is_counted_as_kept(self) -> None:
        self.smuggling()
        self.greeting("g1", "I hear talk of dark dealings here.",
                      "Aquí se habla de contrabando.")
        self.write_exceptions(self.ok, [("contrabando", "g1", "reviewed")])
        found, kept, stale = self.run_check()
        self.assertEqual((found, kept, stale), ([], 1, 0))

    def test_a_missing_row_is_silenced_by_the_keep_file(self) -> None:
        self.smuggling()
        self.greeting("g1", "I hear talk of smuggling here.",
                      "Aquí se habla de asuntos turbios.")
        self.write_exceptions(self.keep, [("smuggling", "g1", "reviewed")])
        found, kept, stale = self.run_check()
        self.assertEqual((found, kept, stale), ([], 1, 0))

    def split_greeting(self, copy_match: str) -> None:
        """g1 split by speaker sex (DECISIONS 274): the Male original and a
        Spanish-only Female copy after it, both dropping "smuggling"."""
        en = "I hear talk of smuggling here."
        self.smuggling()
        self.add_english(topic("Greeting 1", "Greeting", info("g1", "Greeting", en, "npc")))
        male = dict(info("g1", "Greeting", "Aquí se habla de asuntos turbios, amigo.", "npc"),
                    prev_id="", next_id="g1f", data={"dialogue_type": "Greeting",
                                                     "speaker_sex": "Male"})
        female = dict(male, id="g1f", prev_id="g1", next_id="",
                      text="Aquí se habla de asuntos turbios, amiga.",
                      data={"dialogue_type": "Greeting", "speaker_sex": "Female"})
        self.add_spanish("Greeting 1", topic("Greeting 1", "Greeting", male, female))
        self.add_alignment("g1", "Greeting 1", en)
        self.add_alignment("g1f", "Greeting 1", en, copy_match)
        self.write_exceptions(self.keep, [("smuggling", "g1", "reviewed")])

    def test_a_sex_copy_shares_its_siblings_exception_rows(self) -> None:
        self.split_greeting("sex-copy")
        found, kept, stale = self.run_check()
        self.assertEqual((found, kept, stale), ([], 2, 0))

    def test_an_info_not_aligned_as_a_sex_copy_needs_its_own_row(self) -> None:
        self.split_greeting("id")
        found, kept, stale = self.run_check()
        self.assertEqual([(r["kind"], r["id"]) for r in found], [("missing", "g1f")])
        self.assertEqual((kept, stale), (1, 0))

    def test_an_exception_that_matches_nothing_is_counted_stale(self) -> None:
        self.smuggling()
        self.greeting("g1", "I hear talk of smuggling here.",
                      "Aquí se habla de contrabando.")
        self.write_exceptions(self.ok, [("contrabando", "g1", "reviewed")])
        self.write_exceptions(self.keep, [("smuggling", "g1", "reviewed")])
        found, kept, stale = self.run_check()
        self.assertEqual((found, kept, stale), ([], 0, 2))

    def test_an_exception_row_without_a_note_is_rejected(self) -> None:
        self.write_exceptions(self.keep, [])
        with open(self.keep, "a", encoding="utf-8") as f:
            f.write("smuggling\tg1\n")
        with self.assertRaises(ValueError):
            topic_graph.read_exceptions(self.keep, topic_graph.KEEP_COLUMNS)

    # --- per-topic "*" rules ----------------------------------------------

    def two_lines(self) -> None:
        self.smuggling()
        self.add_english(topic(
            "Greeting 1", "Greeting",
            info("g1", "Greeting", "Smuggling is everywhere.", "npc"),
            info("g2", "Greeting", "More smuggling talk.", "npc")))
        self.add_spanish("Greeting 1", topic(
            "Greeting 1", "Greeting",
            info("g1", "Greeting", "Hay trapicheo por todas partes.", "npc"),
            info("g2", "Greeting", "Mas charla de trapicheo.", "npc")))
        self.add_alignment("g1", "Greeting 1", "Smuggling is everywhere.")
        self.add_alignment("g2", "Greeting 1", "More smuggling talk.")

    def test_a_star_rule_accepts_every_row_of_its_topic(self) -> None:
        self.two_lines()
        self.write_exceptions(self.keep, [("smuggling", "*", "English over-links")])
        found, kept, stale = self.run_check()
        self.assertEqual((found, kept, stale), ([], 2, 0))

    def test_a_star_rule_that_matches_nothing_is_stale(self) -> None:
        self.smuggling()
        self.greeting("g1", "I hear talk of smuggling here.",
                      "Aqui se habla de contrabando.")
        self.write_exceptions(self.keep, [("smuggling", "*", "English over-links")])
        found, kept, stale = self.run_check()
        self.assertEqual((found, kept, stale), ([], 0, 1))

    def test_a_star_rule_in_the_ok_file_accepts_every_stray_row(self) -> None:
        self.smuggling()
        self.add_english(topic(
            "Greeting 1", "Greeting",
            info("g1", "Greeting", "Nothing to report.", "npc"),
            info("g2", "Greeting", "Nothing at all.", "npc")))
        self.add_spanish("Greeting 1", topic(
            "Greeting 1", "Greeting",
            info("g1", "Greeting", "Nada de contrabando.", "npc"),
            info("g2", "Greeting", "Ni rastro de contrabando.", "npc")))
        self.add_alignment("g1", "Greeting 1", "Nothing to report.")
        self.add_alignment("g2", "Greeting 1", "Nothing at all.")
        self.write_exceptions(self.ok, [("contrabando", "*", "ordinary word")])
        found, kept, stale = self.run_check()
        self.assertEqual((found, kept, stale), ([], 2, 0))


class TopicPairingTest(unittest.TestCase):
    """`topic_collisions.english_ids` naming a renamed Spanish topic."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.src = os.path.join(self.root, "src", "core")
        os.makedirs(self.src)
        self.en_path = os.path.join(self.root, "english.json")
        self.aligned = os.path.join(self.root, "aligned.tsv")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, name: str, records: list[Record]) -> None:
        with open(os.path.join(self.src, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False)

    def english(self, records: list[Record]) -> None:
        with open(self.en_path, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False)

    def alignment(self, rows: list[tuple[str, str, str]]) -> None:
        with open(self.aligned, "w", encoding="utf-8") as f:
            f.write("\t".join(ALIGNED_COLUMNS) + "\n")
            for iid, es_topic, en in rows:
                f.write("\t".join(["DialogueInfo", iid, "text", en, "", "id",
                                   es_topic, "core", "core", "[]", "[]"]) + "\n")

    def names(self, registry: topic_registry.Registry | None = None
              ) -> dict[str, list[str]]:
        _topics, _lines, es_topics, dead = topic_collisions.scan_src([self.src])
        return topic_collisions.english_ids(
            [self.en_path], es_topics, dead=dead,
            aligned=self.aligned if os.path.exists(self.aligned) else None,
            registry=registry)

    def test_a_deleted_rename_stub_does_not_claim_the_english_topic(self) -> None:
        """The stub is not a topic of the built game, so it pairs with nothing."""
        self.english(topic("pilgrimage", "Topic",
                           info("p1", "Topic", "A pilgrimage is a hard road.")))
        self.write("stub", [{"type": "Dialogue", "id": "pilgrimage",
                             "flags": "DELETED", "dialogue_type": "Topic"}])
        self.write("peregrinaje", topic(
            "peregrinaje", "Topic",
            info("x1", "Topic", "El peregrinaje es un camino duro.")))
        names = self.names()
        self.assertEqual(names.get("peregrinaje"), ["pilgrimage"])
        self.assertIsNone(names.get("pilgrimage"))

    def test_a_topic_whose_entry_ids_were_regenerated_pairs_through_aligned(self) -> None:
        """No shared id, no shared signature: the aligned rows are the evidence."""
        self.english(topic("snow", "Topic",
                           info("s1", "Topic", "Snow, and plenty of it.", "otro")))
        self.write("nieve", topic(
            "nieve", "Topic", info("x1", "Topic", "Nieve, y de sobra.", "npc")))
        self.alignment([("x1", "nieve", "Snow, and plenty of it.")])
        self.assertEqual(self.names().get("nieve"), ["snow"])

    def test_without_the_aligned_rows_the_regenerated_topic_stays_unpaired(self) -> None:
        self.english(topic("snow", "Topic",
                           info("s1", "Topic", "Snow, and plenty of it.", "otro")))
        self.write("nieve", topic(
            "nieve", "Topic", info("x1", "Topic", "Nieve, y de sobra.", "npc")))
        self.assertIsNone(self.names().get("nieve"))

    def test_a_duplicated_english_topic_is_a_second_name_not_a_lost_link(self) -> None:
        """Bethesda shipped "pilgrimage" twice, once as the typo "pligrimage"."""
        self.english([
            *topic("pilgrimage", "Topic", info("p1", "Topic", "A hard road.")),
            *topic("pligrimage", "Topic", info("p1", "Topic", "A hard road."))])
        self.write("peregrinaje", topic(
            "peregrinaje", "Topic", info("p1", "Topic", "Un camino duro.")))
        self.assertEqual(self.names().get("peregrinaje"),
                         ["pilgrimage", "pligrimage"])

    def test_the_registry_pairs_directly_and_keeps_an_entry_alias(self) -> None:
        """The authority avoids heuristics; duplicate English entries still attach."""
        self.english([
            *topic("pilgrimage", "Topic", info("p1", "Topic", "A hard road.")),
            *topic("pligrimage", "Topic", info("p1", "Topic", "A hard road.")),
            *topic("snow", "Topic", info("s1", "Topic", "Much snow.")),
            *topic("tumbas", "Topic", info("z1", "Topic", "Other tombs."))])
        self.write("topics", [
            *topic("peregrinaje", "Topic", info("p1", "Topic", "Un camino.")),
            *topic("nieve", "Topic", info("x1", "Topic", "Mucha nieve.")),
            *topic("tumbas", "Topic", info("t1", "Topic", "Tumbas."))])
        registry = topic_registry.Registry([
            topic_registry.Row("Morrowind", "Topic", "pilgrimage", "",
                               "duplicate English alias"),
            topic_registry.Row("Morrowind", "Topic", "pligrimage",
                               "peregrinaje", ""),
            topic_registry.Row("Morrowind", "Topic", "snow", "nieve", ""),
            topic_registry.Row("Morrowind", "Topic", "", "tumbas",
                               "Spanish-only topic")])
        # If the registry path fell through to the aligned-row vote, this
        # deliberately malformed snapshot would fail to parse.
        with open(self.aligned, "w", encoding="utf-8") as f:
            f.write("not an alignment\n")
        names = self.names(registry)
        self.assertEqual(names.get("peregrinaje"),
                         ["pilgrimage", "pligrimage"])
        self.assertEqual(names.get("nieve"), ["snow"])
        self.assertIsNone(names.get("tumbas"))


if __name__ == "__main__":
    unittest.main()
