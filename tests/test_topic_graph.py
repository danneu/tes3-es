import json
import os
import tempfile
import unittest
from typing import Any
from unittest.mock import patch

from tools.tree import aligned  # noqa: E402
from tools.links import topic_collisions  # noqa: E402
from tools.links import topic_graph  # noqa: E402
from tools.links import topics as topic_registry  # noqa: E402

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

    def run_check(self) -> list[dict[str, str]]:
        with open(self.en_path, "w", encoding="utf-8") as f:
            json.dump(self.english, f, ensure_ascii=False)
        with open(self.aligned, "w", encoding="utf-8") as f:
            f.write("\t".join(ALIGNED_COLUMNS) + "\n")
            for iid, es_topic, en, match in self.rows:
                f.write("\t".join([
                    "DialogueInfo", iid, "text", en, "", match, es_topic,
                    "core", "core", "[]", "[]"]) + "\n")
        missing, stray = topic_graph.check(
            self.aligned, [os.path.dirname(self.src)], [self.en_path], self.out)
        with open(self.out, encoding="utf-8") as f:
            head = f.readline().rstrip("\n").split("\t")
            found = [dict(zip(head, line.rstrip("\n").split("\t")))
                     for line in f]
        self.assertEqual((missing, stray), (
            sum(1 for r in found if r["kind"] == "missing"),
            sum(1 for r in found if r["kind"] == "stray")))
        return found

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
        found = self.run_check()
        self.assertEqual([(r["kind"], r["topic_en"], r["topic_es"], r["id"])
                          for r in found],
                         [("missing", "smuggling", "contrabando", "g1")])

    def test_a_topic_only_the_spanish_links_is_stray(self) -> None:
        self.smuggling()
        self.greeting("g1", "I hear talk of dark dealings here.",
                      "Aquí se habla de contrabando.")
        found = self.run_check()
        self.assertEqual([(r["kind"], r["topic_es"], r["topic_en"], r["id"])
                          for r in found],
                         [("stray", "contrabando", "smuggling", "g1")])

    def test_a_line_that_keeps_the_link_reports_nothing(self) -> None:
        self.smuggling()
        self.greeting("g1", "I hear talk of smuggling here.",
                      "Aquí se habla de contrabando.")
        found = self.run_check()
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
        found = self.run_check()
        self.assertEqual(found, [])

    def test_a_speaker_with_no_compatible_response_does_not_link(self) -> None:
        """Neither side links a topic this speaker has no response on."""
        self.smuggling(speaker="otro")
        self.greeting("g1", "I hear talk of smuggling here.",
                      "Aquí se habla de contrabando.", speaker="npc")
        found = self.run_check()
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
        found = self.run_check()
        self.assertEqual(sorted((r["kind"], r["id"]) for r in found),
                         [("missing", "gm"), ("stray", "gs")])


class SideTest(unittest.TestCase):
    def test_equal_speaker_filters_keep_separate_response_ids(self) -> None:
        side = topic_graph.Side()
        side.add_topic("ash")
        side.add_response("ash", line(), "a")
        side.add_response("ash", line(filters=[select("Journal", "q")]), "b")
        self.assertTrue(side.answers("ash", filters("guard")))
        self.assertEqual(len(side.distinct_responses("ash")), 1)
        self.assertTrue(side.always("ash"))
        side.drop_response("ash", "a")
        self.assertFalse(side.always("ash"))
        self.assertTrue(side.answers("ash", filters("guard")))
        side.add_response("ash", filters("noble"), "b")
        self.assertFalse(side.answers("ash", filters("guard")))
        side.drop_topic("ash")
        self.assertFalse(side.answers("ash", filters("noble")))

    def test_reachability_keeps_responses_with_different_exclusions(self) -> None:
        side = topic_graph.Side()
        side.actors.add(npc("guard"))
        side.add_topic("ash")
        guard = filters("guard")
        barred = line(filters=[select("NotId", "guard")])
        side.add_response("ash", barred, "a")
        side.add_response("ash", line(), "b")
        side.add_response("ash", barred, "c")
        self.assertTrue(side.reaches("ash", guard))
        side.drop_response("ash", "b")
        self.assertFalse(side.reaches("ash", guard))

    def test_an_echo_still_hides_a_shorter_topic(self) -> None:
        side = topic_graph.Side()
        who = filters("caius")
        for topic_id in ("ash", "ash storm", "rain"):
            side.add_topic(topic_id)
            side.add_response(topic_id, who)
        self.assertEqual(side.link_sets("Ash storm or rain?", who, own={"ash storm"}),
                         ({"rain"}, {"rain"}))

    def test_ids_that_differ_in_a_capital_outside_a_to_z_are_two_topics(self) -> None:
        # The engine folds only A to Z, so each id keeps its own responses.
        side = topic_graph.Side()
        caius = topic_collisions.speaker({"speaker_id": "caius"})
        for tid, who in (("Órdenes", caius),
                         ("órdenes", topic_collisions.speaker({"speaker_id": "otro"})),
                         ("Plan", caius)):
            side.add_topic(tid)
            side.add_response(tid, who)
        self.assertEqual(side.link_sets("Órdenes nuevas.", caius)[1], {"Órdenes"})
        self.assertEqual(side.link_sets("Tus órdenes.", caius)[1], set())
        self.assertEqual(side.link_sets("Un PLAN.", caius)[1], {"plan"})


def npc(nid: str, faction: str = "", rank: int = 0, race: str = "Dark Elf",
        female: bool = False, cls: str = "Agent", script: str = "") -> Record:
    return {"type": "Npc", "id": nid, "flags": "", "race": race, "class": cls,
            "faction": faction, "npc_flags": "FEMALE" if female else "",
            "script": script, "data": {"rank": rank}}


def filters(speaker_id: str = "", faction: str = "", rank: int = -1,
            sex: str = "Any", cls: str = "", cell: str = "") -> dict[str, str]:
    return topic_collisions.speaker({
        "speaker_id": speaker_id, "speaker_faction": faction, "speaker_class": cls,
        "speaker_cell": cell, "data": {"speaker_sex": sex, "speaker_rank": rank}})


class CompatibleTest(unittest.TestCase):
    """The engine's actor test on the game's records (filter.cpp
    `Filter::testActor`), as `topic_collisions.compatible` applies it."""

    def setUp(self) -> None:
        self.actors = topic_collisions.Actors()
        for rec in (npc("outsider"), npc("member", "T_Mw_JaNattaSyndicate", 3),
                    npc("woman", female=True), npc("savant", cls="Savant"),
                    {"type": "Creature", "id": "vivec_god", "flags": ""}):
            self.actors.add(rec)
        self.work = filters(faction="T_Mw_JaNattaSyndicate")

    def compatible(self, line: dict[str, str], resp: dict[str, str]) -> bool:
        return topic_collisions.compatible(line, resp, actors=self.actors)

    def test_a_faction_response_is_unreachable_from_a_speaker_outside_it(self) -> None:
        self.assertFalse(self.compatible(filters("outsider"), self.work))
        # Without the records the empty faction of the line reads as "any".
        self.assertTrue(topic_collisions.compatible(filters("outsider"), self.work))

    def test_a_faction_response_is_reachable_from_a_member(self) -> None:
        self.assertTrue(self.compatible(filters("member"), self.work))

    def test_the_rank_threshold_holds(self) -> None:
        for rank, reachable in ((2, True), (3, True), (4, False)):
            resp = filters(faction="T_Mw_JaNattaSyndicate", rank=rank)
            self.assertEqual(self.compatible(filters("member"), resp), reachable, rank)

    def test_a_speaker_a_script_can_raise_passes_every_rank(self) -> None:
        """RaiseRank can lift an NPC's rank in game: on itself through its
        script or a result it says, or by id from any script."""
        resp = filters(faction="T_Mw_JaNattaSyndicate", rank=9)
        for raising in ({"type": "Script", "id": "s", "flags": "", "text": "RaiseRank"},
                        {"type": "Script", "id": "t", "flags": "",
                         "text": '"member"->RaiseRank ; promoted'},
                        {"type": "DialogueInfo", "id": "i", "flags": "",
                         "speaker_id": "member", "script_text": "RaiseRank"}):
            actors = topic_collisions.Actors()
            actors.add(npc("member", "T_Mw_JaNattaSyndicate", 3, script="s"))
            self.assertFalse(topic_collisions.compatible(filters("member"), resp,
                                                         actors=actors))
            actors.add(raising)
            self.assertTrue(topic_collisions.compatible(filters("member"), resp,
                                                        actors=actors), raising)

    def test_a_script_started_on_an_actor_raises_it(self) -> None:
        """StartScript runs a script on its explicit target, else on the
        caller's own actor: the NPC a local script runs on, a result's
        speaker (miscextensions.cpp#OpStartScript). A RaiseRank in the
        started script raises that actor."""
        resp = filters(faction="T_Mw_JaNattaSyndicate", rank=9)
        promote = {"type": "Script", "id": "promote", "flags": "", "text": "RaiseRank"}
        for starter in ({"type": "Script", "id": "q", "flags": "",
                         "text": '"member"->StartScript "promote"'},
                        {"type": "Script", "id": "s", "flags": "",
                         "text": "StartScript promote ; on its own NPC"},
                        {"type": "DialogueInfo", "id": "i", "flags": "",
                         "speaker_id": "member", "script_text": "StartScript, promote"}):
            actors = topic_collisions.Actors()
            actors.add(npc("member", "T_Mw_JaNattaSyndicate", 3, script="s"))
            actors.add(promote)
            self.assertFalse(topic_collisions.compatible(filters("member"), resp,
                                                         actors=actors))
            actors.add(starter)
            self.assertTrue(topic_collisions.compatible(filters("member"), resp,
                                                        actors=actors), starter)

    def test_a_generic_result_raises_only_the_faction_it_picks(self) -> None:
        """A result with no speaker id runs on whoever says it, so it raises
        only an NPC its faction filter admits; without one, anyone."""
        resp = filters(faction="T_Mw_JaNattaSyndicate", rank=9)
        promote = {"type": "Script", "id": "promote", "flags": "", "text": "RaiseRank"}
        for faction, raises in (("Temple", False), ("T_Mw_JaNattaSyndicate", True),
                                ("", True)):
            actors = topic_collisions.Actors()
            actors.add(npc("member", "T_Mw_JaNattaSyndicate", 3))
            actors.add(promote)
            actors.add({"type": "DialogueInfo", "id": "i", "flags": "",
                        "speaker_faction": faction, "script_text": 'StartScript "promote"'})
            self.assertEqual(topic_collisions.compatible(filters("member"), resp,
                                                         actors=actors), raises, faction)

    def test_ids_fold_only_their_ascii_letters(self) -> None:
        """The engine folds an id's ASCII letters only
        (components/misc/strings/lower.hpp): "Ána" and "ána" are two NPCs."""
        actors = topic_collisions.Actors()
        actors.add(npc("Ána", "Hlaalu"))
        actors.add(npc("ána", "Redoran"))
        self.assertEqual(sorted(actors.npcs), ["Ána", "ána"])
        self.assertTrue(topic_collisions.compatible(filters("Ána"), filters(faction="Hlaalu"),
                                                    actors=actors))
        self.assertFalse(topic_collisions.compatible(filters("Ána"),
                                                     filters(faction="Redoran"), actors=actors))

    def test_placement_strips_spaces_and_folds_only_ascii_letters(self) -> None:
        actors = topic_collisions.Actors()
        actors.add(npc("Ána"))
        actors.add(npc("ána"))
        actors.place(topic_collisions.Placed(
            [(" ÁTRIO ", " ÁNA ", True), (" Costa ", "ána", False, (0, 0))],
            {(0, 0): " Costa ", (1, 0): " RÍO "}))
        self.assertEqual(actors.placed, {"Ána": {"Átrio"}, "ána": {"costa"}})
        self.assertEqual(actors.inner, {"Ána": {"Átrio"}})
        self.assertEqual(actors.near, {"ána": {"costa", "rÍo"}})
        self.assertEqual(actors.outdoors, {"costa", "rÍo"})

    def test_a_creature_ignores_the_npc_filters_in_a_game_of_creatures(self) -> None:
        """Two lines naming one scamp are compatible whatever their sex
        filters (filter.cpp#testActor tests the sex of an NPC only), even
        when the game holds no NPC."""
        actors = topic_collisions.Actors()
        actors.add({"type": "Creature", "id": "scamp", "flags": ""})
        self.assertTrue(topic_collisions.compatible(
            filters("scamp", sex="Male"), filters("scamp", sex="Female"), actors=actors))

    def test_pcraiserank_and_a_comment_raise_no_one(self) -> None:
        self.assertEqual(topic_collisions.raise_targets(
            "PCRaiseRank\n; RaiseRank\n\"x\"->PCRaiseRank"), ([], False))

    def test_the_test_runs_both_ways(self) -> None:
        """A line filtered by faction alone and a response by speaker alone."""
        self.assertFalse(self.compatible(self.work, filters("outsider")))
        self.assertTrue(self.compatible(self.work, filters("member")))

    def test_different_ids_conflict_even_without_actor_records(self) -> None:
        self.assertFalse(topic_collisions.compatible(filters("one"), filters("two")))

    def test_one_named_npc_must_pass_both_sides(self) -> None:
        member = filters("member")
        high = filters("member", rank=4)
        self.assertTrue(self.compatible(member, filters("member", rank=3)))
        self.assertFalse(self.compatible(member, high))
        self.assertFalse(self.compatible(high, member))

    def test_factionless_and_sex_filters_test_the_record(self) -> None:
        self.assertFalse(self.compatible(filters("member"), filters(faction="FFFF")))
        self.assertTrue(self.compatible(filters("outsider"), filters(faction="FFFF")))
        self.assertFalse(self.compatible(filters("woman"), filters(sex="Male")))
        self.assertTrue(self.compatible(filters("woman"), filters(sex="Female")))

    def test_a_creature_matches_only_its_own_id(self) -> None:
        """A creature is offered only the responses that name it, and never
        says a line that names no speaker."""
        god = filters("vivec_god")
        self.assertFalse(self.compatible(filters(cls="Savant"), god))
        self.assertFalse(self.compatible(filters(), god))
        self.assertFalse(self.compatible(god, filters()))
        self.assertTrue(self.compatible(god, filters("vivec_god")))

    def test_a_creature_named_on_both_sides_passes_their_npc_filters(self) -> None:
        """For a creature filter.cpp returns at the first race, class or
        faction filter, and tests the sex of NPCs only: two INFOs naming
        the same creature match whatever those say. The cell is the
        player's, tested for every speaker."""
        self.assertTrue(self.compatible(filters("vivec_god", sex="Male"),
                                        filters("vivec_god", sex="Female")))
        self.assertTrue(self.compatible(filters("vivec_god", cls="Savant"),
                                        filters("vivec_god", faction="Temple")))
        self.assertFalse(self.compatible(filters("vivec_god", cell="Vivec"),
                                         filters("vivec_god", cell="Balmora")))

    def test_a_line_with_no_speaker_needs_an_npc_passing_both(self) -> None:
        """No NPC is both a Savant and a Ja-Natta member: no witness."""
        self.assertFalse(self.compatible(filters(cls="Savant"), self.work))
        self.assertTrue(self.compatible(filters(cls="Agent"), self.work))
        self.assertTrue(self.compatible(filters(cls="Savant"), filters()))
        self.assertFalse(self.compatible(filters(cls="Savant"), filters(sex="Female")))

    def test_an_unknown_speaker_stays_any(self) -> None:
        self.assertTrue(self.compatible(filters("nobody_known"), self.work))

    def test_a_later_record_replaces_and_a_deleted_one_removes(self) -> None:
        self.actors.add(npc("outsider", "T_Mw_JaNattaSyndicate"))
        self.assertTrue(self.compatible(filters("outsider"), self.work))
        self.actors.add(dict(npc("outsider"), flags="DELETED"))
        self.assertNotIn("outsider", self.actors.npcs)

    def test_the_side_reads_npc_records_from_its_files(self) -> None:
        """`scan_spanish_files` fills `Side.actors`, and `link_sets` uses it."""
        records = [npc("outsider"), npc("member", "T_Mw_JaNattaSyndicate"),
                   *topic("trabajo", "Topic", dict(
                       info("w1", "Topic", "Hay trabajo."),
                       speaker_faction="T_Mw_JaNattaSyndicate"))]
        side = topic_graph.scan_spanish_files([records], {}, structural=False)[0]
        text = "Busco trabajo."
        self.assertEqual(side.link_sets(text, filters("outsider"))[1], set())
        self.assertEqual(side.link_sets(text, filters("member"))[1], {"trabajo"})
        waiting = side.answered_by(side.responses)
        self.assertEqual(waiting.link_sets(text, filters("outsider"))[1], set())

    def test_the_english_side_compares_the_english_lines_own_cell(self) -> None:
        """The Spanish line names its cell in Spanish; its English line's
        cell decides against English responses gated to a cell."""
        records = [npc("member", "T_Mw_JaNattaSyndicate"),
                   *topic("business", "Topic", dict(info("b1", "Topic", "Business."),
                                                    speaker_cell="Balmora")),
                   *topic("Greeting 1", "Greeting", dict(
                       info("g1", "Greeting", "Business is slow."),
                       speaker_cell="  Mournhold  "))]
        english = topic_graph.scan_english_files([records], structural=False)[0]
        spanish_line = topic_graph.Line(dict(info("g1", "Greeting", "Los negocios."),
                                             speaker_cell="Mournhold, Gran Bazar"),
                                        "Greeting 1")
        who, cells = topic_graph.english_who(english, spanish_line, None)
        self.assertEqual((who["speaker_cell"], cells), ("mournhold", True))
        self.assertEqual(english.link_sets("Business is slow.", who, cells)[1], set())
        self.assertEqual(english.link_sets("Business is slow.", spanish_line.who)[1],
                         {"business"})
        unknown = topic_graph.Line(info("g9", "Greeting", "x"), "Greeting 1")
        self.assertEqual(topic_graph.english_who(english, unknown, None)[1], False)
        # align paired g9 to g1 by its text: g1's cell holds.
        self.assertEqual(topic_graph.english_who(english, unknown, "Business is slow.")[0]
                         ["speaker_cell"], "mournhold")


def line(**fields: object) -> dict[str, str]:
    """A line's filters (`topic_collisions.speaker`) from INFO fields."""
    rec: dict[str, object] = {"data": {"speaker_sex": "Any", "speaker_rank": -1}}
    rec.update(fields)
    return topic_collisions.speaker(rec)


def select(kind: str, name: str, comparison: str = "Equal", value: float = 1,
           function: str = "VariableCompare") -> dict[str, object]:
    return {"filter_type": kind, "function": function, "comparison": comparison,
            "id": name, "value": {"type": "Integer", "data": value}}


class SayTest(unittest.TestCase):
    """`Actors.can_say`, which takes away a row's unjudged protection
    (linkmap.py#unjudged): it claims a speaker only for an actor the
    records prove passes every filter that picks the speaker."""

    def setUp(self) -> None:
        self.actors = topic_collisions.Actors()
        for rec in (npc("guard", cls="Guard", script="guardscript"),
                    npc("trader", cls="Trader", faction="Hlaalu", rank=2),
                    {"type": "Creature", "id": "scamp", "flags": "", "script": ""},
                    {"type": "Script", "id": "guardScript", "flags": "",
                     "text": "Begin guardScript\r\n\tshort QuestVar ; the quest sets it\r\nEnd"},
                    {"type": "Script", "id": "raise", "flags": "",
                     "text": '"trader"->RaiseRank'}):
            self.actors.add(rec)

    def test_a_local_filter_needs_an_actor_whose_script_declares_it(self) -> None:
        """filter.cpp#testFunctionLocal rejects an actor whose script lacks
        the local, whatever its value; NotLocal passes it."""
        self.assertTrue(self.actors.can_say(line(filters=[select("Local", "questvar")])))
        self.assertFalse(self.actors.can_say(line(filters=[select("Local", "othervar")])))
        self.assertFalse(self.actors.can_say(line(speaker_id="trader",
                                                  filters=[select("Local", "questvar")])))
        self.assertTrue(self.actors.can_say(line(filters=[select("NotLocal", "othervar")])))

    def test_notid_and_the_cell_bind_one_npc_of_a_like_group(self) -> None:
        """Two NPCs alike in record and script differ to a line only by
        id and cell, and the test keeps them apart (TOOL-0788): a line in
        Vivec that a NotId takes from the one NPC there has no speaker,
        though its twin in Balmora is not named."""
        actors = topic_collisions.Actors()
        for rec in (npc("g1", cls="Guard"), npc("g2", cls="Guard")):
            actors.add(rec)
        actors.place(topic_collisions.Placed([("Balmora", "g1", False), ("Vivec, Arena", "g2", True)], {}))
        say = actors.can_say
        self.assertTrue(say(line(speaker_cell="Vivec")))
        self.assertFalse(say(line(speaker_cell="Vivec", filters=[select("NotId", "g2")])))
        self.assertTrue(say(line(speaker_cell="Vivec", filters=[select("NotId", "g1")])))
        self.assertTrue(say(line(filters=[select("NotId", "g2")])))
        self.assertFalse(say(line(filters=[select("NotId", "g1"), select("NotId", "g2")])))
        self.assertFalse(say(line(speaker_cell="Ald")))
        self.assertFalse(say(line(filters=[select("NotCell", "Balmora"),
                                           select("NotId", "g2")])))
        # A Weather filter fails in an ordinary interior.
        self.assertFalse(say(line(filters=[select("NotId", "g1"),
                                           select("Function", "", "Equal", 0, "Weather")])))

    def test_no_actor_passes_comparisons_no_value_meets(self) -> None:
        """filter.cpp#testSelectStructs needs every select to hold, on the
        one value its variable has: a local equal to both 1 and 2 never
        holds, nor a journal index above 5 and below 6."""
        say = self.actors.can_say
        self.assertFalse(say(line(filters=[select("Local", "questvar"),
                                           select("Local", "questvar", value=2)])))
        self.assertTrue(say(line(filters=[select("Local", "questvar"),
                                          select("Local", "questvar", "GreaterEqual")])))
        self.assertFalse(say(line(filters=[select("Journal", "q", "Greater", 5),
                                           select("Journal", "q", "Less", 6)])))
        self.assertTrue(say(line(filters=[select("Global", "g", "Greater", 5),
                                          select("Global", "g", "Less", 6)])))
        self.assertFalse(say(line(filters=[select("Global", "g", "GreaterEqual", 5),
                                           select("Global", "g", "Less", 5)])))
        self.assertFalse(say(line(filters=[select("Function", "", "Equal", 2,
                                                  "TalkedToPc")])))

    def test_notlocal_beside_local_negates_its_comparison(self) -> None:
        """A Local filter needs the local declared, so NotLocal on it is
        the negated comparison (filter.cpp#testSelectStructNumeric)."""
        say = self.actors.can_say
        self.assertFalse(say(line(filters=[select("Local", "questvar"),
                                           select("NotLocal", "questvar")])))
        self.assertTrue(say(line(filters=[select("Local", "questvar", "GreaterEqual"),
                                          select("NotLocal", "questvar")])))

    def test_notlocal_alone_binds_an_actor_that_declares_the_local(self) -> None:
        """No value of the guard's questvar fails both `< 0` and `>= 0`, so
        the guard cannot pass both NotLocal filters; the trader, whose
        script lacks it, passes them (filter.cpp#testSelectStructNumeric)."""
        both = [select("NotLocal", "questvar", "Less", 0),
                select("NotLocal", "questvar", "GreaterEqual", 0)]
        self.assertFalse(self.actors.can_say(line(speaker_id="guard", filters=both)))
        self.assertTrue(self.actors.can_say(line(speaker_id="trader", filters=both)))

    def test_an_equality_holds_whole_values_too(self) -> None:
        """A short local or a journal index never equals 0.5."""
        say = self.actors.can_say
        self.assertFalse(say(line(filters=[select("Local", "questvar", value=0.5)])))
        self.assertFalse(say(line(filters=[select("Journal", "q", value=0.5)])))
        # A count is never below 0 (ContainerStore::count).
        self.assertFalse(say(line(filters=[select("Item", "gold_001", "Less", 0)])))
        self.assertTrue(say(line(filters=[select("Item", "gold_001", "Equal", 0)])))
        self.actors.add({"type": "Script", "id": "guardScript", "flags": "",
                         "text": "Begin guardScript\r\nfloat QuestVar\r\nEnd"})
        self.assertTrue(say(line(filters=[select("Local", "questvar", value=0.5)])))

    def test_pcsex_and_samesex_must_leave_the_player_a_sex(self) -> None:
        """A female player (PcSex 1) of the male guard's sex (SameSex 1) is
        no player; a female guard leaves one (filter.cpp#getSelectStructInteger,
        #getSelectStructBoolean)."""
        both = [select("Function", "", "Equal", 1, "PcSex"),
                select("Function", "", "Equal", 1, "SameSex")]
        self.assertFalse(self.actors.can_say(line(speaker_id="guard", filters=both)))
        self.actors.add(npc("guardess", cls="Guard", female=True))
        self.assertTrue(self.actors.can_say(line(speaker_id="guardess", filters=both)))
        self.assertTrue(self.actors.can_say(line(speaker_class="Guard", filters=both)))

    def test_health_percentages_are_whole_and_rank_requirement_tops_at_three(self) -> None:
        """filter.cpp casts both health percentages to whole numbers, and
        RankRequirement sums two flags worth 1 and 2."""
        say = self.actors.can_say
        self.assertFalse(say(line(filters=[select("Function", "", "Greater", 0, "HealthPercent"),
                                           select("Function", "", "Less", 1, "HealthPercent")])))
        self.assertFalse(say(line(speaker_id="trader", filters=[
            select("Function", "", "Equal", 4, "RankRequirement")])))
        self.assertTrue(say(line(speaker_id="trader", filters=[
            select("Function", "", "Equal", 3, "RankRequirement")])))

    def test_a_disposition_above_an_npc_s_highest_leaves_a_creature(self) -> None:
        """An NPC's disposition stays at 100 or below
        (MechanicsManager::getDerivedDisposition); a creature skips the test
        (filter.cpp#testDisposition)."""
        say = self.actors.can_say
        def needs(n: int) -> dict[str, object]:
            return {"speaker_sex": "Any", "speaker_rank": -1, "disposition": n}
        self.assertTrue(say(line(speaker_id="guard", data=needs(100))))
        self.assertFalse(say(line(speaker_id="guard", data=needs(101))))
        self.assertFalse(say(line(data=needs(101))))
        self.assertTrue(say(line(speaker_id="scamp", data=needs(101))))

    def test_a_choice_and_a_local_keep_to_the_values_they_hold(self) -> None:
        """A choice number starts at 1 (filter.cpp#testSelectStruct), and a
        short local holds no 32768 (components/interpreter/types.hpp)."""
        say = self.actors.can_say
        self.assertFalse(say(line(filters=[select("Function", "", "Equal", -1, "Choice")])))
        self.assertTrue(say(line(filters=[select("Function", "", "Equal", 2, "Choice")])))
        self.assertTrue(say(line(filters=[select("Function", "", "Equal", 0, "Choice")])))
        self.assertFalse(say(line(filters=[select("Local", "questvar", value=32768)])))
        self.actors.add({"type": "Script", "id": "guardScript", "flags": "",
                         "text": "Begin guardScript\r\nlong QuestVar\r\nEnd"})
        self.assertTrue(say(line(filters=[select("Local", "questvar", value=32768)])))

    def test_a_short_local_and_a_capped_function_hold_whole_values(self) -> None:
        """The guard's `short questvar` holds no value above 5 and below 6,
        and FriendHit never passes 4 (filter.cpp#getSelectStructInteger)."""
        say = self.actors.can_say
        between = [select("Local", "questvar", "Greater", 5),
                   select("Local", "questvar", "Less", 6)]
        self.assertFalse(say(line(filters=between)))
        self.actors.add({"type": "Script", "id": "guardScript", "flags": "",
                         "text": "Begin guardScript\r\nfloat QuestVar\r\nEnd"})
        self.assertTrue(say(line(filters=between)))
        self.assertFalse(say(line(filters=[select("Function", "", "Greater", 4,
                                                  "FriendHit")])))
        self.assertTrue(say(line(filters=[select("Function", "", "Equal", 4,
                                                 "FriendHit")])))

    def test_a_player_rank_with_no_player_faction_needs_a_speaker_faction(self) -> None:
        """The player's rank is read in the speaker's own faction
        (filter.cpp#testPlayer): a factionless speaker fails."""
        say = self.actors.can_say
        ranked = {"speaker_sex": "Any", "speaker_rank": -1, "player_rank": 0}
        self.assertFalse(say(line(speaker_id="guard", data=ranked)))
        self.assertTrue(say(line(speaker_id="trader", data=ranked)))
        # The rank needs the player in the trader's faction: SameFaction holds.
        self.assertFalse(say(line(speaker_id="trader", data=ranked, filters=[
            select("Function", "", "Equal", 0, "SameFaction")])))
        self.assertTrue(say(line(speaker_id="trader", data=ranked, filters=[
            select("Function", "", "Equal", 1, "SameFaction")])))
        # A named player faction puts the player in it: its own member
        # fails SameFaction 0, another faction's member passes.
        self.assertFalse(say(line(speaker_id="trader", player_faction="Hlaalu", filters=[
            select("Function", "", "Equal", 0, "SameFaction")])))
        self.assertTrue(say(line(speaker_id="trader", player_faction="Redoran", filters=[
            select("Function", "", "Equal", 0, "SameFaction")])))
        # At rank 9 in the speaker's faction RankRequirement is 0
        # (filter.cpp#getSelectStructInteger).
        top = {"speaker_sex": "Any", "speaker_rank": -1, "player_rank": 9}
        need = [select("Function", "", "Equal", 3, "RankRequirement")]
        self.assertFalse(say(line(speaker_id="trader", player_faction="Hlaalu", data=top,
                                  filters=need)))
        self.assertFalse(say(line(speaker_id="trader", data=top, filters=need)))
        self.assertTrue(say(line(speaker_id="trader", player_faction="Hlaalu",
                                 data=dict(top, player_rank=8), filters=need)))

    def test_a_weather_filter_fails_in_an_ordinary_interior(self) -> None:
        """filter.cpp#testSelectStruct rejects a Weather condition outside
        an exterior or a cell that behaves like one."""
        weather = [select("Function", "", "Equal", 0, "Weather")]
        self.actors.place(topic_collisions.Placed([("Balmora, Guard Tower", "guard", True)], {}))
        self.assertFalse(self.actors.can_say(line(speaker_id="guard", filters=weather)))
        self.actors.place(topic_collisions.Placed([("Balmora, Guard Tower", "guard", False)], {}))
        self.assertTrue(self.actors.can_say(line(speaker_id="guard", filters=weather)))

    def test_a_function_a_creature_or_a_factionless_actor_fails(self) -> None:
        """SameRace, SameSex and Werewolf are false for a creature, and
        SameFaction for an actor with no faction, whatever the player
        (filter.cpp#getSelectStructBoolean)."""
        say = self.actors.can_say
        same_race = select("Function", "", function="SameRace")
        self.assertFalse(say(line(speaker_id="scamp", filters=[same_race])))
        self.assertTrue(say(line(speaker_id="scamp", filters=[
            select("Function", "", value=0, function="SameRace")])))
        self.assertTrue(say(line(speaker_id="guard", filters=[same_race])))
        # RankRequirement reads the speaker's faction, Reputation an NPC's.
        self.assertFalse(say(line(speaker_id="guard", filters=[
            select("Function", "", function="RankRequirement")])))
        self.assertTrue(say(line(speaker_id="guard", filters=[
            select("Function", "", value=0, function="RankRequirement")])))
        self.assertFalse(say(line(speaker_id="scamp", filters=[
            select("Function", "", function="Reputation")])))
        self.assertTrue(say(line(speaker_id="scamp", filters=[
            select("Function", "", value=0, function="Reputation")])))
        same_faction = select("Function", "", function="SameFaction")
        self.assertFalse(say(line(speaker_id="guard", filters=[same_faction])))
        self.assertFalse(say(line(speaker_id="scamp", filters=[same_faction])))
        self.assertTrue(say(line(speaker_id="trader", filters=[same_faction])))
        self.assertFalse(say(line(speaker_class="Guard", filters=[same_faction])))

    def test_the_not_filters_exclude_their_actors(self) -> None:
        self.assertFalse(self.actors.can_say(line(speaker_class="Guard",
                                                  filters=[select("NotId", "guard")])))
        self.assertFalse(self.actors.can_say(line(speaker_id="guard",
                                                  filters=[select("NotClass", "Guard")])))
        self.assertFalse(self.actors.can_say(line(filters=[
            select("NotClass", "Guard"), select("NotFaction", "Hlaalu")])))
        self.assertTrue(self.actors.can_say(line(filters=[select("NotClass", "Guard")])))
        # A creature has no class, race or faction to exclude.
        self.assertTrue(self.actors.can_say(line(speaker_id="scamp",
                                                 filters=[select("NotClass", "Guard")])))

    def test_the_rank_is_the_record_s(self) -> None:
        """A script can raise the trader, which lets a response reach it
        (`compatible`), but proves no speaker of a higher rank's line."""
        high = line(speaker_faction="Hlaalu", data={"speaker_rank": 5})
        self.assertTrue(topic_collisions.compatible(line(speaker_id="trader"), high,
                                                    actors=self.actors))
        self.assertFalse(self.actors.can_say(high))
        self.assertTrue(self.actors.can_say(line(speaker_faction="Hlaalu",
                                                 data={"speaker_rank": 2})))

    def test_an_actor_says_a_line_only_where_a_reference_places_it(self) -> None:
        """Once the cells are known, an unplaced record says nothing, and the
        cell and NotCell filters test the cells its references stand in."""
        self.actors.place(topic_collisions.Placed(
            [("Balmora, Guard Tower", "guard", True), ("", "scamp", False),
             ("Balmora, Guard Tower", "guard_sword", True)], {}))
        self.assertEqual(self.actors.placed, {"guard": {"balmora, guard tower"},
                                              "scamp": {""}})
        self.assertFalse(self.actors.can_say(line(speaker_class="Trader")))
        self.assertTrue(self.actors.can_say(line(speaker_class="Guard",
                                                 speaker_cell="Balmora")))
        self.assertFalse(self.actors.can_say(line(speaker_class="Guard",
                                                  speaker_cell="Vivec")))
        self.assertFalse(self.actors.can_say(line(speaker_class="Guard",
                                                  filters=[select("NotCell", "Balmora")])))
        self.assertTrue(self.actors.can_say(line(speaker_id="scamp")))


class MayAnswerTest(unittest.TestCase):
    """`Actors.may_answer`: whether some actor may pass a line's filters
    and a response's at once. It says no only where the records prove it."""

    def setUp(self) -> None:
        self.actors = topic_collisions.Actors()
        for rec in (npc("eno", script="nolore"), npc("tr_npc", faction="Temple"),
                    {"type": "Script", "id": "nolore", "flags": "",
                     "text": "Begin nolore\nshort NoLore\nEnd"},
                    {"type": "Creature", "id": "scamp", "flags": "", "script": ""}):
            self.actors.add(rec)
        self.inside = [("Vivec, Temple", "eno", True), ("Port Telvannis, Hall", "tr_npc", True)]
        self.outside = {(0, 0): "Sadrith Mora", (5, 5): "Port Telvannis"}

    def test_an_omitted_filter_means_any_until_the_speaker_sets_it(self) -> None:
        who = filters("tr_npc")
        del who["locals"]
        self.assertTrue(self.actors.may_answer(who, filters()))
        who["locals"] = "nolore"
        self.assertFalse(self.actors.may_answer(who, filters()))

    def test_matching_records_can_have_different_script_locals(self) -> None:
        temple = line(speaker_faction="Temple")
        lore = line(speaker_class="Agent", filters=[select("Local", "NoLore")])
        # One actor has the faction and another has the local.
        self.assertTrue(self.actors.witness(temple, lore))
        self.assertFalse(self.actors.may_answer(temple, lore))
        # The new member matches the first member's record filters.
        member = npc("second", faction="Temple", script="nolore")
        self.actors.add(member)
        self.assertTrue(self.actors.may_answer(temple, lore))
        self.actors.add(dict(member, flags="DELETED"))
        self.assertFalse(self.actors.may_answer(temple, lore))
        self.assertTrue(self.actors.witness(temple, lore))

    def test_both_sides_locals_and_not_ids_bind_one_actor(self) -> None:
        tr_map = [select("Local", "TR_Map")]
        self.assertFalse(self.actors.may_answer(line(speaker_id="eno"), line(filters=tr_map)))
        self.assertTrue(self.actors.may_answer(line(speaker_id="eno"),
                                               line(filters=[select("Local", "NoLore")])))
        self.assertFalse(self.actors.may_answer(
            line(filters=[select("NotId", "tr_npc")]), line(speaker_faction="Temple")))
        self.assertFalse(self.actors.may_answer(line(speaker_id="scamp"), line(filters=tr_map)))
        self.assertTrue(self.actors.may_answer(line(speaker_id="ghost"), line(filters=tr_map)))

    def test_an_outdoor_move_roams_the_exteriors_only(self) -> None:
        """AiTravel, Position and the like move an actor within its cell,
        which for an exterior one means across the exteriors
        (transformationextensions.cpp#OpPosition)."""
        travel = {"type": "Script", "id": "go", "flags": "", "text": '"tr_npc"->AiTravel 0 0 0'}
        self.actors.add(travel)
        here = line(speaker_cell="Sadrith Mora")
        self.actors.place(topic_collisions.Placed(self.inside, self.outside))
        self.assertFalse(self.actors.may_answer(here, line(speaker_id="tr_npc")))
        self.actors.place(topic_collisions.Placed([("Port Telvannis", "tr_npc", False, (5, 5))],
                                                   self.outside))
        self.assertTrue(self.actors.may_answer(here, line(speaker_id="tr_npc")))
        self.actors.add(dict(travel, text=""))
        self.assertFalse(self.actors.may_answer(here, line(speaker_id="tr_npc")))
        # The line's cell, named in another language, is not compared.
        self.assertTrue(self.actors.may_answer(here, line(speaker_id="tr_npc"), cells=False))

    def test_a_quoted_word_moves_no_one(self) -> None:
        self.assertEqual(topic_collisions.calls('MessageBox "Please move closer."').moves_self, 0)
        found = topic_collisions.calls('"tr_npc"->AiTravel 0 0 0\nPlaceAtPC "tr_npc" 1 128 1')
        self.assertEqual(found.moved, {"tr_npc": topic_collisions.ANYWHERE})

    def test_a_weather_filter_fails_only_in_the_actor_s_own_interior(self) -> None:
        """An interior and an exterior may share a name: only the actor
        standing inside fails Weather."""
        weather = line(filters=[select("Function", "", "Equal", 0, "Weather")])
        self.actors.place(topic_collisions.Placed(
            [("Town", "eno", True), ("Town", "tr_npc", False, (0, 0))], {(0, 0): "Town"}))
        self.assertFalse(self.actors.may_answer(line(speaker_id="eno"), weather))
        self.assertTrue(self.actors.may_answer(line(speaker_id="tr_npc"), weather))

    def test_an_ai_package_on_the_record_moves_its_actor(self) -> None:
        """A Follow or Escort package takes the actor anywhere, a Travel one
        across the exteriors."""
        here = line(speaker_cell="Sadrith Mora")
        for kind, moves in (("Wander", False), ("Travel", False), ("Follow", True),
                            ("Escort", True)):
            self.actors.add(dict(npc("tr_npc", faction="Temple"),
                                 ai_packages=[{"type": kind}]))
            self.actors.place(topic_collisions.Placed(self.inside, self.outside))
            self.assertEqual(self.actors.may_answer(here, line(speaker_id="tr_npc")), moves,
                             kind)

    def test_a_generic_result_moves_only_the_actors_it_passes(self) -> None:
        here = line(speaker_cell="Sadrith Mora")
        for faction, moves in (("Redoran", False), ("Temple", True), ("", True)):
            actors = topic_collisions.Actors()
            for rec in (npc("tr_npc", faction="Temple"),
                        {"type": "DialogueInfo", "id": "f1", "flags": "",
                         "speaker_faction": faction, "script_text": "AiFollow player 0 0 0 0"}):
                actors.add(rec)
            actors.place(topic_collisions.Placed(self.inside[1:], {}))
            self.assertEqual(actors.may_answer(here, line(speaker_id="tr_npc")), moves, faction)


class PossibleTest(unittest.TestCase):
    """`Side.possible`: the window searches only the topics its actor
    answers (dialoguemanagerimp.cpp#getAvailableTopics), so a longer topic
    one speaker cannot answer hides no shorter one from that speaker."""

    def side(self, red_house: dict[str, str]) -> topic_graph.Side:
        records = [npc("guard", cls="Guard"), npc("noble", cls="Noble", faction="Redoran")]
        side = topic_graph.scan_spanish_files([records], {}, structural=False)[0]
        for tid, who in (("casa", line()), ("casa roja", red_house)):
            side.add_topic(tid)
            side.add_response(tid, who)
        return side

    def test_a_rival_some_speakers_cannot_answer_hides_nothing(self) -> None:
        side = self.side(line(speaker_faction="Redoran", filters=[select("Journal", "q")]))
        text = "La casa roja está cerca."
        guard = line(speaker_class="Guard")
        self.assertEqual(side.link_sets(text, guard)[1], set())
        self.assertEqual([m[2] for m in side.possible(text, guard)], ["casa"])
        # A Redoran noble may answer it, or may not yet: both stay possible.
        noble = line(speaker_class="Noble")
        self.assertEqual([m[2] for m in side.possible(text, noble)], ["casa", "casa roja"])

    def test_an_unanswerable_overlap_before_a_marker_still_changes_exact_links(self) -> None:
        from tools.links import linkmap

        side = self.side(line(speaker_faction="Redoran"))
        side.add_topic("puerta")
        side.add_response("puerta", line())
        spoken = topic_graph.Line({"id": "g", "text": "La casa roja y la @puerta# abierta.",
                                   "speaker_class": "Guard"}, "Greeting")
        view = linkmap.spanish_view(spoken, side, set(), {})
        self.assertEqual(view.es_links, {"puerta": {"puerta"}})
        self.assertEqual(view.maybe, {"casa": {"casa"}, "puerta": {"puerta"}})

    def test_a_deleted_topic_hides_nothing(self) -> None:
        """A later file's deleted Dialogue record erases the topic
        (esmstore.cpp), in either scan: "casa" links in "La casa roja"."""
        def dial(name: str, flags: str = "") -> dict[str, object]:
            return {"type": "Dialogue", "id": name, "flags": flags, "dialogue_type": "Topic"}
        def answer(iid: str) -> dict[str, object]:
            return {"type": "DialogueInfo", "id": iid, "flags": "", "text": "Sí.",
                    "data": {"dialogue_type": "Topic", "speaker_sex": "Any"}}
        files = [[npc("guard", cls="Guard"), dial("casa"), answer("c1"),
                  dial("casa roja"), answer("r1")], [dial("casa roja", "DELETED")]]
        guard = line(speaker_class="Guard")
        for side in (topic_graph.scan_english_files(files, structural=False)[0],
                     topic_graph.scan_spanish_files(files, {}, structural=False)[0]):
            self.assertNotIn("casa roja", side.names)
            self.assertEqual([m[2] for m in side.possible("La casa roja.", guard)],
                             ["casa"])

    def test_a_scan_without_filters_keeps_the_lines_and_their_copies(self) -> None:
        """`filters=False` reads no speaker, yet gives the same topics and
        lines, each with its copy and liveness, as the full scan, so the
        owners `linkmap.line_owners` builds from either agree; a line's
        `who` is still read on demand."""
        def dial(name: str, flags: str = "") -> dict[str, object]:
            return {"type": "Dialogue", "id": name, "flags": flags, "dialogue_type": "Topic"}
        def info(iid: str, sex: str, prev: str = "", flags: str = "") -> dict[str, object]:
            return {"type": "DialogueInfo", "id": iid, "flags": flags, "text": "Sí.",
                    "prev_id": prev, "speaker_id": "", "speaker_class": "Guard",
                    "data": {"dialogue_type": "Topic", "speaker_sex": sex}}
        files = [[npc("guard", cls="Guard"), dial("casa"), info("c1", "Male"),
                  info("c1f", "Female", "c1"), info("c2", "Any", "c1f"), dial("muerta"),
                  info("m1", "Any")],
                 [dial("casa"), info("c2", "Any", "c1f", "DELETED"), dial("muerta", "DELETED")]]
        full = topic_graph.scan_spanish_files(files, {}, structural=False)
        bare = topic_graph.scan_spanish_files(files, {}, structural=False, filters=False)
        def shape(scan: tuple[Any, ...]) -> tuple[object, ...]:
            side, lines, topics, dead = scan
            return (side.names, [(ln.id, ln.topic, ln.copy_of, ln.live) for ln in lines],
                    topics, dead)
        self.assertEqual(shape(bare), shape(full))
        self.assertEqual([ln.copy_of for ln in bare[1]], ["", "c1", "", ""])
        self.assertEqual([ln.who for ln in bare[1]], [ln.who for ln in full[1]])
        self.assertEqual(bare[0].responses, {"casa": []})

    def test_a_line_a_later_file_replaces_is_not_live(self) -> None:
        """The engine keeps the later INFO of an id (infoorder.hpp): the
        earlier copy proves no speaker."""
        def greeting(speaker: str) -> list[dict[str, object]]:
            return [{"type": "Dialogue", "id": "Greeting 1", "flags": "",
                     "dialogue_type": "Greeting"},
                    {"type": "DialogueInfo", "id": "g1", "flags": "", "text": "Hola.",
                     "speaker_id": speaker,
                     "data": {"dialogue_type": "Greeting", "speaker_sex": "Any"}}]
        side, lines = topic_graph.scan_spanish_files([greeting(""), greeting("absent")], {},
                                                     structural=False)[:2]
        self.assertEqual([(ln.who["speaker_id"], ln.live) for ln in lines],
                         [("", False), ("absent", True)])
        self.assertEqual([ln.shadowed for ln in lines], [False, False])
        opened = topic_graph.scan_spanish_files(
            [greeting("") + [dict(greeting("absent")[1], id="g2")]], {}, structural=False)[1]
        self.assertEqual([(ln.id, ln.shadowed) for ln in opened], [("g1", False), ("g2", True)])
        # An earlier greeting naming the same actor, and nothing else, is
        # the one that actor says (filter.cpp#Filter::list).
        named = topic_graph.scan_spanish_files(
            [greeting("absent") + [dict(greeting("absent")[1], id="g2"),
                                   dict(greeting("other")[1], id="g3")]], {},
            structural=False)[1]
        self.assertEqual([(ln.id, ln.shadowed, ln.shadowed_named) for ln in named],
                         [("g1", False, False), ("g2", False, True), ("g3", False, False)])
        # A replacement can move an opener to another speaker. Only
        # the new speaker's later line should be shadowed.
        moved = topic_graph.scan_spanish_files(
            [greeting("first"), greeting("second") + [dict(greeting("first")[1], id="g2"),
                                                       dict(greeting("second")[1], id="g3")]],
            {}, structural=False)[1]
        self.assertEqual([(ln.live, ln.shadowed_named) for ln in moved],
                         [(False, False), (True, False), (True, False), (True, True)])
        # A later file reopening the dialogue still follows the answer to all
        # (infoorder.hpp inserts its INFO after the earlier ones).
        later = topic_graph.scan_spanish_files(
            [greeting(""), [greeting("")[0], dict(greeting("absent")[1], id="g2")]], {},
            structural=False)[1]
        self.assertEqual([(ln.id, ln.shadowed) for ln in later], [("g1", False), ("g2", True)])
        # A later file's opener may go before an earlier file's line
        # (infoorder.hpp places it by its prev id): the line reads shadowed.
        ahead = topic_graph.scan_spanish_files(
            [greeting("absent"), [greeting("")[0], dict(greeting("")[1], id="g0")]], {},
            structural=False)[1]
        self.assertEqual([(ln.id, ln.shadowed) for ln in ahead], [("g1", True), ("g0", False)])
        named_ahead = topic_graph.scan_spanish_files(
            [greeting("absent"), [greeting("")[0], dict(greeting("absent")[1], id="g0")]], {},
            structural=False)[1]
        # An earlier greeting to every guard goes to each guard a later
        # line may reach, a narrower one too.
        def guards(iid: str, **more: object) -> dict[str, object]:
            return dict(greeting("")[1], id=iid, speaker_class="Guard", **more)
        same = topic_graph.scan_spanish_files(
            [[greeting("")[0], guards("g1"), guards("g2"),
              guards("g3", data={"dialogue_type": "Greeting", "speaker_sex": "Female"}),
              dict(greeting("")[1], id="g4", speaker_class="Noble")]], {},
            structural=False)[1]
        self.assertEqual([(ln.id, ln.shadowed, ln.shadowed_named) for ln in same],
                         [("g1", False, False), ("g2", False, True), ("g3", False, True),
                          ("g4", False, False)])
        # A line naming a guard follows the greeting to every guard.
        named_guard = topic_graph.scan_spanish_files(
            [[npc("watch", cls="Guard"), greeting("")[0], guards("g1"),
              dict(greeting("watch")[1], id="g2")]], {}, structural=False)[1]
        self.assertEqual([(ln.id, ln.shadowed_named) for ln in named_guard],
                         [("g1", False), ("g2", True)])
        # Either may come first, so both read shadowed.
        self.assertEqual([(ln.id, ln.shadowed_named) for ln in named_ahead],
                         [("g1", True), ("g0", True)])
        # A greeting is no topic, but the discovery search reads its name.
        self.assertEqual((side.names, side.others), ({}, {"greeting 1": "Greeting 1"}))
        english = topic_graph.scan_english_files([greeting("")], structural=False)[0]
        self.assertEqual(english.others, {"greeting 1": "Greeting 1"})

    def test_a_rival_the_text_does_not_teach_hides_nothing(self) -> None:
        """The player knows a topic once a text teaches it: the discovery
        search over every dialogue (dialoguemanagerimp.cpp#addTopicsFromText)
        here picks the longer greeting name, so "casa roja" stays unknown
        and the window links the known "casa"."""
        side = self.side(line())
        side.add_other("la casa roja entera")
        guard = line(speaker_class="Guard")
        self.assertEqual([m[2] for m in side.possible("La casa roja entera.", guard)],
                         ["casa", "casa roja"])
        self.assertEqual([m[2] for m in side.possible("La casa roja.", guard)],
                         ["casa roja"])

    def test_a_substitution_lets_any_rival_win(self) -> None:
        """The window walks the text with %PCName put in (dialogue.cpp): a
        name can make another overlapping topic win, so nothing is hidden."""
        side = self.side(line())
        guard = line(speaker_class="Guard")
        self.assertEqual([m[2] for m in side.possible("La casa roja %PCName.", guard)],
                         ["casa", "casa roja"])

    def test_only_a_plain_response_without_actor_filters_answers_every_npc(self) -> None:
        for response, plain, always in (
                (line(), True, True),
                (line(speaker_id="guard"), True, False),
                (line(player_faction="Hlaalu"), False, False),
                (line(data={"player_rank": 0}), False, False),
                (line(filters=[select("NotId", "guard")]), False, False)):
            with self.subTest(response=response):
                self.assertEqual(bool(response["plain"]), plain)
                self.assertEqual(bool(response["always"]), always)

    def test_a_rival_with_a_disposition_hides_nothing(self) -> None:
        """Below its disposition a response falls back to Info Refusal,
        which may hold no answer (filter.cpp#Filter::list): the rival is
        not always answered."""
        side = self.side(line(data={"speaker_sex": "Any", "speaker_rank": -1,
                                    "disposition": 50}))
        self.assertEqual([m[2] for m in side.possible("La casa roja.",
                                                      line(speaker_class="Guard"))],
                         ["casa", "casa roja"])

    def test_a_rival_every_npc_answers_hides_the_shorter_topic(self) -> None:
        side = self.side(line())
        text = "La casa y la casa roja están cerca."
        self.assertEqual([m[2] for m in side.possible(text, line(speaker_class="Guard"))],
                         ["casa", "casa roja"])


    def test_a_later_file_replaces_or_deletes_an_info_of_the_same_id(self) -> None:
        """The engine loads a later master's INFO over the earlier one of
        its id: a restricted or deleted "red house" answer hides "house"
        from no guard, in either scan and in `responses_of`."""
        def master(red: dict[str, object] | None) -> list[dict[str, object]]:
            return [{"type": "Dialogue", "id": "red house", "flags": "",
                     "dialogue_type": "Topic"},
                    {"type": "DialogueInfo", "id": "r1", "flags": "", "text": "Red.",
                     "data": {"dialogue_type": "Topic", "speaker_sex": "Any"},
                     **(red or {})}]
        first = [npc("guard", cls="Guard"), npc("noble", cls="Noble", faction="Redoran"),
                 {"type": "Dialogue", "id": "house", "flags": "", "dialogue_type": "Topic"},
                 {"type": "DialogueInfo", "id": "h1", "flags": "", "text": "A house.",
                  "data": {"dialogue_type": "Topic", "speaker_sex": "Any"}},
                 *master({})]
        guard = line(speaker_class="Guard")
        for later in ({"speaker_faction": "Redoran"}, {"flags": "DELETED"}):
            files = [first, master(later)]
            for side in (topic_graph.scan_english_files(files, structural=False)[0],
                         topic_graph.scan_spanish_files(files, {}, structural=False)[0]):
                self.assertFalse(side.always("red house"), later)
                self.assertEqual([m[2] for m in side.possible("The red house.", guard)],
                                 ["house"], later)
                self.assertEqual(len(side.responses["red house"]),
                                 0 if "flags" in later else 1)
            self.assertEqual(len(topic_graph.responses_of(files)["red house"]),
                             0 if "flags" in later else 1)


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
        with patch.object(aligned, "parse_aligned", wraps=aligned.parse_aligned) as read:
            with topic_collisions.shared_reads():
                self.assertEqual(self.names().get("nieve"), ["snow"])
                texts, _, _ = topic_graph.read_english_text(self.aligned)
                self.assertEqual(texts["x1", "nieve"], "Snow, and plenty of it.")
            read.assert_called_once()
        self.alignment([("x1", "nieve", "Fresh snow.")])
        self.assertEqual(topic_graph.read_english_text(self.aligned)[1]["x1"], "Fresh snow.")

    def test_without_the_aligned_rows_the_regenerated_topic_stays_unpaired(self) -> None:
        self.english(topic("snow", "Topic",
                           info("s1", "Topic", "Snow, and plenty of it.", "otro")))
        self.write("nieve", topic(
            "nieve", "Topic", info("x1", "Topic", "Nieve, y de sobra.", "npc")))
        self.assertIsNone(self.names().get("nieve"))

    def test_an_unpaired_topic_without_aligned_rows_needs_no_english_index(self) -> None:
        self.english(topic("snow", "Topic", info("s1", "Topic", "Snow.")))
        self.write("nieve", topic("nieve", "Topic", info("x1", "Topic", "Nieve.")))
        self.alignment([("x1", "otro", "Snow.")])
        with patch.object(topic_collisions, "english_topic_index") as index:
            self.assertNotIn("nieve", self.names(topic_registry.Registry([])))
            index.assert_not_called()

    def test_an_alias_needs_every_entry_under_one_spanish_topic(self) -> None:
        self.english(topic("snow", "Topic", info("s1", "Topic", "Snow."),
                           info("s2", "Topic", "More snow.")))
        self.write("nieve", topic("nieve", "Topic", info("s1", "Topic", "Nieve.")))
        registry = topic_registry.Registry([])
        self.assertNotIn("nieve", self.names(registry))
        self.write("otra", topic("otra", "Topic", info("s1", "Topic", "Otra."),
                                 info("s2", "Topic", "Más nieve.")))
        self.assertEqual(self.names(registry), {})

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


class SharedReadsTest(unittest.TestCase):
    """`topic_collisions.shared_reads`: inside it each record's filters and
    each script text's facts are read once; outside it nothing is kept."""

    def test_a_record_is_read_once_inside_and_afresh_outside(self) -> None:
        rec = info("i1", "Topic", "Hello.", "bob")
        with topic_collisions.shared_reads():
            first = topic_collisions.speaker(rec)
            with topic_collisions.shared_reads():
                self.assertIs(topic_collisions.speaker(rec), first)
            # Another record of the same fields is its own read.
            self.assertIsNot(topic_collisions.speaker(dict(rec)), first)
            self.assertIs(topic_collisions.speaker(rec), first)
        again = topic_collisions.speaker(rec)
        self.assertIsNot(again, first)
        self.assertEqual(again, first)

    def test_shared_matches_follow_topic_changes_and_each_games_speakers(self) -> None:
        def game(topic: str, speaker: str) -> topic_graph.Side:
            side = topic_graph.Side()
            for name in ("ash", "rain", topic):
                side.add_topic(name)
                side.add_response(name, filters(speaker))
            return side

        first = game("fog", "bob")
        second = game("ash storm", "bob")
        third = game("ash storm", "ann")
        text = "ASH storm, fog and rain."
        bob = filters("bob")
        with topic_collisions.shared_reads():
            self.assertEqual(first.link_sets(text, bob)[1], {"ash", "fog", "rain"})
            self.assertEqual(second.link_sets(text, bob)[1], {"ash storm", "rain"})
            self.assertEqual(third.link_sets(text, bob)[1], set())
            self.assertEqual(first.link_sets(text, bob, own={"rain"})[1], {"ash", "fog"})

    def test_markers_and_alternate_keywords_use_their_own_game(self) -> None:
        plain, translated = topic_graph.Side(), topic_graph.Side()
        for side in (plain, translated):
            side.add_topic("rain")
            side.add_response("rain", filters())
        translated.forms = {"wet": "rain"}
        translated.keywords = {"rain": "storm"}
        with topic_collisions.shared_reads():
            for text in ("@wet#", "storm"):
                self.assertEqual(plain.link_sets(text, filters())[1], set())
                self.assertEqual(translated.link_sets(text, filters())[1], {"rain"})

    def test_actors_read_alike_inside_and_outside(self) -> None:
        script = {"type": "Script", "id": "s1", "flags": "",
                  "text": "begin s1\nshort companion\nRaiseRank\nend"}
        result = {**info("i1", "Topic", "Hi.", "bob"), "script_text": "bob->RaiseRank"}

        def facts() -> tuple[Any, ...]:
            actors = topic_collisions.Actors()
            for rec in (script, result):
                actors.add(rec)
            return (actors.script_calls, actors.script_locals, actors.script_short,
                    actors.script_long, actors.result_calls, actors.rising())
        plain = facts()
        with topic_collisions.shared_reads():
            self.assertEqual(facts(), plain)
            self.assertEqual(facts(), plain)


if __name__ == "__main__":
    unittest.main()
