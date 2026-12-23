"""Behavioral tests for tools/links/linkmap.py on small fixture trees.

Each test builds a tiny English master, a Spanish plugin directory and an
aligned table, then drives the public commands (seed, check, learnable)
and asserts on what they report, never on how they compute it.
"""

import contextlib
import dataclasses
import io
import json
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from collections.abc import Callable, Sequence
from typing import Any

from tools.links import linkmap as L  # noqa: E402
from tools.links import topic_collisions  # noqa: E402
from tools.links import topic_graph  # noqa: E402

Record = dict[str, object]

ALIGNED_COLUMNS = ["type", "id", "field", "en", "es", "match", "topic",
                   "layer", "scope", "en_sources", "es_sources"]


def info(iid: str, dialogue_type: str, text: str, speaker: str = "",
         script: str = "", **extra: object) -> Record:
    rec: Record = {"type": "DialogueInfo", "id": iid, "flags": "",
                   "data": {"dialogue_type": dialogue_type, "speaker_sex": "Any"},
                   "speaker_id": speaker, "speaker_race": "", "speaker_class": "",
                   "speaker_faction": "", "text": text, "script_text": script}
    rec.update(extra)
    return rec


def topic(name: str, dialogue_type: str, *infos: Record, deleted: bool = False
          ) -> list[Record]:
    return [{"type": "Dialogue", "id": name, "flags": "DELETED" if deleted else "",
             "dialogue_type": dialogue_type}, *infos]


class Fixture(unittest.TestCase):
    """A tree with two paired topics answered by anyone:
    English "smuggling" = Spanish "contrabando" (entry s1) and English
    "Vas" = Spanish "Vas" (entry v1, a Dwemer ruin and a Spanish verb).
    Its one NPC, "npc", says the lines: without an actor no line is proven
    spoken (`Actors.can_say`)."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.plugin = os.path.join(self.root, "src", "core")
        self.dialogue = os.path.join(self.plugin, "31_Dialogue")
        os.makedirs(self.dialogue)
        self.en_path = os.path.join(self.root, "english.json")
        self.aligned = os.path.join(self.root, "aligned.tsv")
        self.map = os.path.join(self.root, "links.tsv")
        self.out = os.path.join(self.root, "check.tsv")
        self.english: list[Record] = [
            {"type": "Npc", "id": "npc", "flags": "", "race": "Dark Elf", "class": "Agent",
             "faction": "", "npc_flags": "", "data": {"rank": 0}}]
        self.spanish: dict[str, list[Record]] = {}
        self.rows: list[tuple[str, str, str, str]] = []
        self.pair("smuggling", "contrabando", "s1", "Smuggling is bad.",
                  "El contrabando es malo.")
        self.pair("Vas", "Vas", "v1", "Vas is a Dwemer ruin.",
                  "Vas es una ruina dwemer.")

    def tearDown(self) -> None:
        self.temp.cleanup()

    # --- building the tree -------------------------------------------------

    def pair(self, en_id: str, es_id: str, iid: str, en: str, es: str,
             speaker: str = "") -> None:
        """A Topic paired by its shared entry id."""
        self.english.extend(topic(en_id, "Topic", info(iid, "Topic", en, speaker)))
        self.spanish[es_id] = topic(es_id, "Topic", info(iid, "Topic", es, speaker))
        self.rows.append((iid, es_id, en, "id"))

    def greeting(self, iid: str, en: str, es: str, speaker: str = "npc",
                 kind: str = "Greeting", name: str = "Greeting 1", **extra: object) -> None:
        self.english.extend(topic(name, kind, info(iid, kind, en, speaker, **extra)))
        self.spanish.setdefault(name, topic(name, kind)).append(
            info(iid, kind, es, speaker, **extra))
        self.rows.append((iid, name, en, "id"))

    def answered_by(self, iid: str, **fields: object) -> None:
        """Set filters on the response `iid`, in both languages."""
        for records in [self.english, *self.spanish.values()]:
            for rec in records:
                if rec.get("id") == iid and rec["type"] == "DialogueInfo":
                    rec.update(fields)

    def rewrite(self, iid: str, es: str) -> None:
        for records in self.spanish.values():
            for rec in records:
                if rec.get("id") == iid and rec["type"] == "DialogueInfo":
                    rec["text"] = es

    def write_tree(self) -> None:
        with open(self.en_path, "w", encoding="utf-8") as f:
            json.dump(self.english, f, ensure_ascii=False)
        for name in os.listdir(self.dialogue):
            os.remove(os.path.join(self.dialogue, name))
        for i, (name, records) in enumerate(sorted(self.spanish.items())):
            with open(os.path.join(self.dialogue, f"{i:03d}.json"), "w",
                      encoding="utf-8") as f:
                json.dump(records, f, ensure_ascii=False)
        with open(self.aligned, "w", encoding="utf-8") as f:
            f.write("\t".join(ALIGNED_COLUMNS) + "\n")
            for iid, es_topic, en, match in self.rows:
                f.write("\t".join(["DialogueInfo", iid, "text", en, "", match,
                                   es_topic, "core", "core", "[]", "[]"]) + "\n")

    # --- driving the commands ---------------------------------------------

    def tree(self) -> L.Tree:
        self.write_tree()
        return L.load_tree(self.aligned, [self.plugin], [self.en_path], None)

    def seed(self) -> list[L.Row]:
        rows, _stats = L.seed(self.tree(), L.read_map(self.map))
        L.write_map(self.map, rows)
        return L.read_map(self.map)

    def run_check(self) -> list[L.Problem]:
        """`check` as the command runs it on the root layer, its findings
        filtered by the rule prune shares (`layer_findings`); the fixture
        has no game below it."""
        self.write_tree()
        with patch.object(L, "descendants", lambda layer: []), \
                contextlib.redirect_stderr(io.StringIO()):
            problems, _tree, _manifest = L.run_check(
                self.aligned, [self.plugin], [self.en_path], self.map, self.out, None,
                "core")
        return problems

    def check(self) -> list[tuple[str, str, str, str]]:
        return [(p.problem, p.view.where if p.view else p.row.id if p.row else "",
                 p.topic, p.word) for p in self.run_check()]

    def messages(self) -> list[str]:
        return [p.message() for p in self.run_check()]

    def edit_map(self, keep: Callable[[L.Row], bool], add: Sequence[L.Row] = ()
                 ) -> None:
        rows = [r for r in L.read_map(self.map) if keep(r)] + list(add)
        L.write_map(self.map, rows)

    def declared(self, rows: list[L.Row]) -> set[tuple[str, str, str, str]]:
        return {(r.kind, r.id, r.topic, r.count) for r in rows}


class SeedTest(Fixture):

    def test_every_spanish_link_seeds_a_link_row(self) -> None:
        # A Spanish link is a marker, written on purpose (DEC-0720); one the
        # English does not make still owes a note.
        self.greeting("g1", "Smuggling is everywhere.",
                      "El contrabando está por todas partes y vas a verlo.")
        rows = self.seed()
        self.assertEqual(self.declared(rows),
                         {("link", "g1", "contrabando", ""), ("link", "g1", "Vas", "")})
        self.assertEqual(self.check(), [("unnoted", "g1", "Vas", "")])

    def test_an_uncarried_english_link_becomes_an_unnoted_en_drop(self) -> None:
        self.greeting("g1", "More smuggling.", "Más trapicheos.")
        self.assertEqual({(r.kind, r.id, r.topic, r.note) for r in self.seed()},
                         {("en-drop", "g1", "smuggling", "")})
        self.assertEqual(self.check(), [("unnoted", "g1", "smuggling", "")])

    def test_reseeding_keeps_english_side_rows_and_link_notes(self) -> None:
        self.greeting("g1", "Smuggling talk, nothing more.", "Solo habladurías y vas.")
        self.greeting("g2", "More smuggling.", "Más trapicheos.")
        self.seed()
        self.edit_map(lambda r: False, [
            L.Row("link", "g1", "", "Vas", "", "the verb, harmless"),
            L.Row("en-accident", "g1", "", "smuggling", "", "English accident, gossip"),
            L.Row("en-drop", "g2", "", "smuggling", "", "inflection, no Spanish form")])
        rows = self.seed()
        got = {(r.kind, r.id, r.topic, r.count, r.note) for r in rows}
        self.assertEqual(got, {
            ("link", "g1", "Vas", "", "the verb, harmless"),
            ("en-accident", "g1", "smuggling", "", "English accident, gossip"),
            ("en-drop", "g2", "smuggling", "", "inflection, no Spanish form")})
        self.assertEqual(self.check(), [])

    def test_a_star_row_stays_one_star_row(self) -> None:
        self.greeting("g1", "Smuggling here.", "Nada.")
        self.greeting("g2", "Smuggling there.", "Nada tampoco.")
        self.edit_map(lambda r: False, [
            L.Row("en-accident", "*", "", "smuggling", "", "English accident everywhere")])
        rows = self.seed()
        self.assertEqual(self.declared(rows), {("en-accident", "*", "smuggling", "")})
        self.assertEqual(self.check(), [])

    def test_reseeding_keeps_written_notes_and_classifications(self) -> None:
        self.greeting("g1", "Smuggling is everywhere.", "El contrabando y vas.")
        self.seed()
        self.edit_map(lambda r: r.topic != "Vas",
                      [L.Row("link", "g1", "", "Vas", "", "the ruin, on purpose")])
        self.edit_map(lambda r: True)  # rewrite sorted
        rows = self.seed()
        got = {(r.kind, r.topic, r.note) for r in rows}
        self.assertEqual(got, {("link", "contrabando", ""),
                               ("link", "Vas", "the ruin, on purpose")})

    def test_a_voice_line_declares_nothing(self) -> None:
        self.greeting("h1", "Smuggling, hm.", "Contrabando, vas.", kind="Voice",
                      name="Hello")
        self.assertEqual(self.seed(), [])


class CheckTest(Fixture):

    def seeded(self, en: str, es: str) -> None:
        self.greeting("g1", en, es)
        self.seed()

    def seed_noted(self) -> list[L.Row]:
        """`seed`, the Spanish-only "vas" of the split lines given the note
        such a link owes."""
        self.seed()
        self.edit_map(lambda r: r.topic != "Vas",
                      [dataclasses.replace(r, note="the verb") for r in L.read_map(self.map)
                       if r.topic == "Vas"])
        return L.read_map(self.map)

    # 1. reachable
    def test_a_rewrite_that_keeps_the_topic_in_other_words_is_fine(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está por todas partes.")
        self.rewrite("g1", "Hay contrabando en cada esquina.")
        self.assertEqual(self.check(), [])

    def test_a_rewrite_that_drops_an_intentional_link_is_unreachable(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está por todas partes.")
        self.rewrite("g1", "Hay trapicheo en cada esquina.")
        self.assertEqual(self.check(), [("unreachable", "g1", "contrabando", "")])
        self.assertIn("keyword walk does not find it", self.messages()[0])

    def test_a_longer_topic_overshadowing_the_link_is_unreachable(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está por todas partes.")
        self.pair("smuggling ring", "contrabando de skooma", "r1",
                  "The ring.", "La red.")
        self.rewrite("g1", "El contrabando de skooma está por todas partes.")
        found = self.check()
        self.assertIn(("unreachable", "g1", "contrabando", ""), found)
        self.assertTrue(any('overshadowed by the longer topic "contrabando de skooma"' in m
                            for m in self.messages()))

    def test_a_speaker_with_no_response_cannot_reach_the_link(self) -> None:
        self.greeting("g1", "Smuggling is everywhere.", "El contrabando.", speaker="npc")
        self.seed()
        self.spanish["contrabando"][1]["speaker_id"] = "otro"  # type: ignore[index]
        self.english[2]["speaker_id"] = "otro"  # type: ignore[index]
        found = self.check()
        self.assertIn(("unreachable", "g1", "contrabando", ""), found)
        self.assertTrue(any("no response on this topic" in m for m in self.messages()))

    # 2. undeclared
    def test_a_new_link_is_undeclared(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está por todas partes.")
        self.rewrite("g1", "El contrabando está por todas partes, ya vas a ver.")
        self.assertEqual(self.check(), [("undeclared", "g1", "Vas", "vas")])

    # 4. stale
    def test_a_row_for_a_line_that_is_gone_is_stale(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está por todas partes.")
        self.edit_map(lambda r: True, [L.Row("link", "zz9", "", "contrabando", "", "")])
        self.assertEqual(self.check(), [("stale", "zz9", "contrabando", "")])

    # 5. intent against the English
    def test_an_english_link_nobody_declared_is_not_carried(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está por todas partes.")
        self.edit_map(lambda r: r.kind != "link")
        self.rewrite("g1", "Hay trapicheo en cada esquina.")
        self.assertEqual(self.check(), [("not-carried", "g1", "smuggling", "")])

    def test_an_english_link_the_spanish_makes_without_a_row_is_not_carried(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está por todas partes.")
        self.edit_map(lambda r: r.kind != "link")
        self.assertEqual(self.check(), [("undeclared", "g1", "contrabando", "contrabando"),
                                        ("not-carried", "g1", "smuggling", "")])
        self.assertIn("links it with no link row", self.messages()[1])

    def test_an_english_side_row_needs_a_note(self) -> None:
        self.greeting("g1", "Smuggling is everywhere.", "Hay trapicheo.")
        self.seed()  # an en-drop row with no note
        self.assertEqual(self.check(), [("unnoted", "g1", "smuggling", "")])
        self.edit_map(lambda r: False,
                      [L.Row("en-drop", "g1", "", "smuggling", "", "no Spanish form")])
        self.assertEqual(self.check(), [])

    def test_a_row_names_its_topic_as_the_engine_folds_it(self) -> None:
        # A capital outside A-Z makes another id ("Órdenes" opens no topic
        # "órdenes"); an ASCII capital does not.
        self.pair("orders", "órdenes", "o1", "Your orders.", "Tus órdenes.")
        self.greeting("g1", "Your orders.", "Tus órdenes.")
        self.greeting("g2", "Smuggling is everywhere.", "El contrabando abunda.",
                      name="Greeting 2")
        self.edit_map(lambda r: False, [L.Row("link", "g1", "", "Órdenes", "", ""),
                                        L.Row("link", "g2", "", "CONTRABANDO", "", "")])
        self.assertEqual(self.check(), [("unreachable", "g1", "Órdenes", ""),
                                        ("undeclared", "g1", "órdenes", "órdenes"),
                                        ("not-carried", "g1", "orders", "")])
        self.assertIn("not a live Spanish topic id", self.messages()[0])

    def test_an_intentional_link_the_english_lacks_needs_a_note(self) -> None:
        self.seeded("Nothing here.", "Nada, ya vas a ver.")
        self.edit_map(lambda r: False, [L.Row("link", "g1", "", "Vas", "", "")])
        self.assertEqual(self.check(), [("unnoted", "g1", "Vas", "")])

    # speaker-sex copies and reused ids
    def split(self, copy_match: str) -> None:
        en = "Smuggling here, friend, you know."
        self.english.extend(topic("Greeting 1", "Greeting",
                                  info("g1", "Greeting", en, "npc")))
        male = info("g1", "Greeting", "El contrabando, amigo, ya vas viendo.", "npc",
                    prev_id="", next_id="g1f")
        male["data"] = {"dialogue_type": "Greeting", "speaker_sex": "Male"}
        female = dict(male, id="g1f", prev_id="g1", next_id="",
                      text="El contrabando, amiga, ya vas viendo.",
                      data={"dialogue_type": "Greeting", "speaker_sex": "Female"})
        self.spanish["Greeting 1"] = topic("Greeting 1", "Greeting", male, female)
        self.rows.append(("g1", "Greeting 1", en, "id"))
        self.rows.append(("g1f", "Greeting 1", en, copy_match))

    def test_a_speaker_sex_copy_shares_its_siblings_rows(self) -> None:
        self.split("sex-copy")
        rows = self.seed_noted()
        self.assertEqual({r.id for r in rows}, {"g1"})
        self.assertEqual(self.check(), [])
        self.rewrite("g1f", "Nada, amiga.")
        self.assertEqual(self.check(), [("unreachable", "g1f", "contrabando", ""),
                                        ("unreachable", "g1f", "Vas", "")])

    def test_a_copy_whose_speaker_cannot_answer_is_no_fault_while_another_links(self) -> None:
        """Only men answer: the female copy cannot link, the male one does,
        and the one row they share is reachable (filter.cpp's sex test)."""
        self.split("sex-copy")
        for records in (self.english, self.spanish["contrabando"]):
            for rec in records:
                if rec.get("type") == "DialogueInfo":
                    rec["data"] = {"dialogue_type": "Topic", "speaker_sex": "Male"}
        self.seed_noted()
        self.assertEqual(self.check(), [])
        self.rewrite("g1", "Nada, amigo.")
        found = self.check()
        self.assertIn(("unreachable", "g1", "contrabando", ""), found)
        self.assertTrue(any("no response on this topic" in m for m in self.messages()))

    def player_split(self, female_text: str) -> None:
        """g1 split by player sex (DECISIONS 388): g1 with PcSex 0, g1F with 1."""
        en = "Smuggling here, sir, you know."
        self.english.extend(topic("Greeting 1", "Greeting",
                                  info("g1", "Greeting", en, "npc")))
        def pc(value: int) -> list[Record]:
            return [{"index": 0, "filter_type": "Function", "function": "PcSex",
                     "comparison": "Equal", "id": "", "value": {"type": "Integer", "data": value}}]
        male = info("g1", "Greeting", "El contrabando, señor, ya verás.", "npc",
                    prev_id="", next_id="g1F", filters=pc(0))
        female = dict(male, id="g1F", prev_id="g1", next_id="", text=female_text, filters=pc(1))
        self.spanish["Greeting 1"] = topic("Greeting 1", "Greeting", male, female)
        self.rows.append(("g1", "Greeting 1", en, "id"))
        self.rows.append(("g1F", "Greeting 1", en, "player-sex-copy"))

    def test_a_female_twin_shares_its_male_lines_rows(self) -> None:
        self.player_split("El contrabando, señora, ya verás.")
        self.assertEqual({r.id for r in self.seed()}, {"g1"})
        self.assertEqual(self.check(), [])
        self.rewrite("g1F", "Nada, señora.")
        self.assertEqual(self.check(), [("unreachable", "g1F", "contrabando", "")])

    def test_an_explicit_link_carries_the_topic_through_the_phrase_forms(self) -> None:
        self.player_split("El contrabando, señora, ya verás.")
        self.seed()
        self.rewrite("g1F", "El @trapicheo#, señora, ya verás.")
        self.assertEqual(self.check(), [("unreachable", "g1F", "contrabando", "")])
        with patch("tools.links.phrase_forms.forms_for_dirs",
                   lambda dirs: {"trapicheo": "contrabando"}):
            self.assertEqual(self.check(), [])

    def test_a_twin_of_a_reused_id_takes_only_its_own_topics_rows(self) -> None:
        # Intent: a twin is held to every link of its male line, through a
        # plain word or a marker, and only to the rows of its own topic when
        # Bethesda reused the INFO id elsewhere (19449303251641231983).
        self.player_split("El contrabando, señora, ya verás.")
        self.greeting("g1", "Vas is near.", "Vas está cerca.", name="Greeting 2")
        self.assertEqual({(r.dialogue, r.topic) for r in self.seed() if r.kind == "link"},
                         {("Greeting 1", "contrabando"), ("Greeting 2", "Vas")})
        self.assertEqual(self.check(), [])
        self.rewrite("g1F", "Nada, señora.")
        self.assertEqual(self.check(), [("unreachable", "g1F", "contrabando", "")])

    def four_way(self, fmf_text: str) -> None:
        """g1 split by speaker sex (DECISIONS 274) and both halves by player
        sex (390(3)): Mm, MmF, Fm, FmF, as "mi oficio" 15382100702495829733
        and 4177538260429124847 are."""
        en = "Smuggling here, friend, you know."
        self.english.extend(topic("Greeting 1", "Greeting",
                                  info("g1", "Greeting", en, "npc")))

        def line(iid: str, prev: str, nxt: str, speaker: str, pc: int, text: str) -> Record:
            return info(iid, "Greeting", text, "npc", prev_id=prev, next_id=nxt,
                        data={"dialogue_type": "Greeting", "speaker_sex": speaker},
                        filters=[{"index": 0, "filter_type": "Function",
                                  "function": "PcSex", "comparison": "Equal", "id": "",
                                  "value": {"type": "Integer", "data": pc}}])
        self.spanish["Greeting 1"] = topic(
            "Greeting 1", "Greeting",
            line("g1", "", "g1F", "Male", 0, "El contrabando, amigo, ya verás."),
            line("g1F", "g1", "g1f", "Male", 1, "El contrabando, amiga, ya verás."),
            line("g1f", "g1F", "g1fF", "Female", 0, "El contrabando, amigo, ya verás."),
            line("g1fF", "g1f", "", "Female", 1, fmf_text))
        self.rows += [("g1", "Greeting 1", en, "id"),
                      ("g1F", "Greeting 1", en, "player-sex-copy"),
                      ("g1f", "Greeting 1", en, "sex-copy"),
                      ("g1fF", "Greeting 1", en, "player-sex-copy")]

    def test_a_copy_of_a_copy_shares_the_rows_at_the_end_of_the_chain(self) -> None:
        # Regression: linkmap followed copy_of one step, so 4177538260429124847F
        # (FmF) looked for rows on its sibling Fm, which holds none, and failed.
        self.four_way("El contrabando, amiga, ya verás.")
        self.assertEqual({r.id for r in self.seed()}, {"g1"})
        self.assertEqual(topic_graph.aligned_copies(self.aligned), {"g1f", "g1ff"})
        self.assertEqual(self.check(), [])
        self.rewrite("g1fF", "Nada, amiga.")
        self.assertEqual(self.check(), [("unreachable", "g1fF", "contrabando", "")])

    def test_a_line_not_aligned_as_a_copy_needs_its_own_rows(self) -> None:
        self.split("id")
        self.assertEqual({r.id for r in self.seed()}, {"g1", "g1f"})

    def test_a_reused_info_id_is_keyed_by_its_dialogue(self) -> None:
        self.greeting("g1", "Smuggling here.", "Contrabando aquí.", name="Greeting 1")
        self.greeting("g1", "Vas is there.", "Vas está allí.", name="Greeting 2")
        rows = self.seed()
        self.assertEqual({(r.kind, r.dialogue, r.topic) for r in rows},
                         {("link", "Greeting 1", "contrabando"),
                          ("link", "Greeting 2", "Vas")})
        self.assertEqual(self.check(), [])


class LineRowsTest(Fixture):
    """TOOL-0864: the `phrase-forms` gate reads a line's rows as `check`
    does: `Manifest.for_line` on the owners `line_owners` gives the game's
    lines (tools/links/phrase_forms.py#Declared)."""

    def test_the_gate_reads_every_lines_rows_as_check_does(self) -> None:
        # A twin, a speaker-split half and an FmF chain: g1, g1F, g1f, g1fF.
        CheckTest.four_way(self, "El contrabando, amiga, ya verás.")  # type: ignore[arg-type]
        # A reused id: g1 again under another dialogue.
        self.greeting("g1", "Vas is near.", "Vas está cerca.", name="Greeting 2")
        # A mod layer's twin g3W (`twin_of` g3), which aligned.tsv does not
        # pair: only the build's strings make it a copy.
        en = "Smuggling, you know."
        self.english.extend(topic("Greeting 3", "Greeting", info("g3", "Greeting", en, "npc")))
        male = info("g3", "Greeting", "El contrabando.", "npc", prev_id="", next_id="g3W")
        self.spanish["Greeting 3"] = topic("Greeting 3", "Greeting", male,
                                           dict(male, id="g3W", prev_id="g3", next_id=""))
        self.rows += [("g3", "Greeting 3", en, "id"), ("g3W", "Greeting 3", en, "id")]
        twins = {"g3w": "g3"}
        rows = [L.Row("link", "g1", "Greeting 1", "contrabando", "", ""),
                L.Row("link", "g1", "Greeting 2", "Vas", "", ""),
                L.Row("link", "g1", "", "Bal Ur", "", ""),
                L.Row("link", "g1f", "", "Vivec", "", ""),
                L.Row("link", "g3", "", "Bal Ur", "", ""),
                L.Row("link", "g3W", "", "Vivec", "", "")]
        self.write_tree()
        from tools.links import phrase_forms
        from tools.tree import align
        from tools.tree.english import files as english_files

        def files() -> list[list[Record]]:
            return list(align.json_files(topic_graph.spanish_dialogue_files([self.plugin])))
        tree = L.load_files_tree(self.aligned, [self.plugin], [self.en_path],
                                 english_files([self.en_path]), files(), None, twins=twins)
        gate = phrase_forms.Declared(rows, L.Spoken([self.plugin], self.aligned,
                                                    es_files=files(), twins=twins).owners)
        manifest = L.Manifest(rows)
        got = {(v.line.id, v.line.topic): [(r.id, r.topic) for r in gate.rows(v.line.id,
                                                                              v.line.topic)]
               for v in tree.views}
        want = {(v.line.id, v.line.topic): [(r.id, r.topic) for r in manifest.for_line(
                    v.line.id, v.line.topic, v.sibling)] for v in tree.views}
        self.assertEqual(got, want)
        # Not by accident: each copy reads the rows at its chain's end.
        self.assertEqual(want[("g1fF", "Greeting 1")],
                         [("g1", "contrabando"), ("g1", "Bal Ur")])
        self.assertEqual(want[("g1", "Greeting 2")], [("g1", "Vas"), ("g1", "Bal Ur")])
        self.assertEqual(want[("g3W", "Greeting 3")], [("g3W", "Vivec"), ("g3", "Bal Ur")])
        self.assertEqual(len(want), 9)  # the 7 above and the fixture's s1 and v1


class CollisionsTest(Fixture):
    """`topic-collisions` skips what links.tsv declares (TOOLING 322): a
    `link` row for the topic, on the line or on its speaker-sex sibling."""

    def hits(self, use_map: bool = True) -> list[tuple[str, str]]:
        self.write_tree()
        out = os.path.join(self.root, "collisions.tsv")
        with contextlib.redirect_stderr(io.StringIO()):
            topic_collisions.check(self.aligned, [self.plugin], [self.en_path],
                                   out, self.map if use_map else None)
        with open(out, encoding="utf-8") as f:
            return [(r.split("\t")[0], r.split("\t")[3])
                    for r in f.read().splitlines()[1:]]

    def test_a_declared_link_is_not_a_hit(self) -> None:
        self.greeting("g1", "Nothing here.", "Nada, ya vas a ver.")
        self.greeting("g2", "Nothing there.", "Nada, el contrabando.", name="Greeting 2")
        self.seed()
        self.assertEqual(sorted(self.hits(use_map=False)),
                         [("Vas", "g1"), ("contrabando", "g2")])
        self.assertEqual(self.hits(), [])
        # The same stray declared intentional ("same concept") is skipped too.
        self.edit_map(lambda r: r.id != "g2",
                      [L.Row("link", "g2", "", "contrabando", "", "same concept")])
        self.assertEqual(self.hits(), [])
        self.edit_map(lambda r: r.id != "g2")
        self.assertEqual(self.hits(), [("contrabando", "g2")])

    def test_a_link_row_covers_the_topic_through_any_word(self) -> None:
        self.greeting("g1", "Nothing here.", "Nada, ya vas a ver.")
        self.seed()
        self.rewrite("g1", "Nada, ya verás la vasija.")
        self.assertEqual(self.hits(), [])

    def test_a_speaker_sex_copy_uses_its_siblings_rows(self) -> None:
        self.split("sex-copy")
        self.assertEqual({r.id for r in self.seed()}, {"g1"})
        self.assertEqual(self.hits(), [])
        self.rows[-1] = ("g1f", "Greeting 1", self.rows[-1][2], "id")
        self.assertEqual(self.hits(), [("Vas", "g1f")])

    def test_a_copy_of_a_copy_uses_the_rows_at_the_end_of_the_chain(self) -> None:
        self.four_way("El contrabando, amiga, ya verás.")
        self.assertEqual({r.id for r in self.seed()}, {"g1"})
        self.assertEqual(self.hits(), [])

    split = CheckTest.split
    four_way = CheckTest.four_way


class TopicGraphSubsumedTest(Fixture):
    """`linkmap check` is the gate in place of `topic-graph` (TOOLING 323)
    because every finding topic-graph can make is a linkmap finding too.
    Each mutation runs both checks on one seeded fixture: topic-graph's
    `missing` must come with a linkmap `unreachable` or `not-carried`, and
    its `stray` with an `undeclared`. A prefix stray, which topic-graph
    never reports, fails linkmap all the same."""

    def graph(self) -> tuple[int, int]:
        """(missing, stray) of topic_graph.check on the fixture."""
        self.write_tree()
        with contextlib.redirect_stderr(io.StringIO()):
            return topic_graph.check(self.aligned, [self.plugin], [self.en_path],
                                     os.path.join(self.root, "graph.tsv"))

    def setUp(self) -> None:
        super().setUp()
        self.greeting("g1", "Smuggling is everywhere.",
                      "El contrabando está por todas partes.")
        self.seed()
        self.assertEqual(self.graph(), (0, 0))
        self.assertEqual(self.check(), [])

    def test_dropping_a_carried_link_fails_both(self) -> None:
        self.rewrite("g1", "Hay trapicheo en cada esquina.")
        self.assertEqual(self.graph(), (1, 0))
        self.assertEqual(self.check(), [("unreachable", "g1", "contrabando", "")])

    def test_dropping_a_carried_link_and_its_row_fails_both(self) -> None:
        self.rewrite("g1", "Hay trapicheo en cada esquina.")
        self.edit_map(lambda r: r.kind != "link")
        self.assertEqual(self.graph(), (1, 0))
        self.assertEqual(self.check(), [("not-carried", "g1", "smuggling", "")])

    def test_adding_a_whole_word_stray_link_fails_both(self) -> None:
        self.rewrite("g1", "El contrabando está por todas partes, ya vas a ver.")
        self.assertEqual(self.graph(), (0, 1))
        self.assertEqual(self.check(), [("undeclared", "g1", "Vas", "vas")])

    def test_a_prefix_stray_fails_linkmap_though_topic_graph_passes(self) -> None:
        self.rewrite("g1", "El contrabando está por todas partes, como en la vasija.")
        self.assertEqual(self.graph(), (0, 0))
        self.assertEqual(self.check(), [("undeclared", "g1", "Vas", "vasija")])


class MarkupTest(Fixture):
    """A topic a mod layer defines links only by its marker (DEC-0720):
    "Vas" stands for one, its `.mrk` keyword in no text."""

    KEYWORDS = {"Vas": "~Vas~"}

    def found(self) -> list[tuple[str, str, str, str, str]]:
        from tools.tree import align
        from tools.tree.english import files as english_files
        self.write_tree()
        tree = L.load_files_tree(
            self.aligned, [self.plugin], [self.en_path], english_files([self.en_path]),
            align.json_files(topic_graph.spanish_dialogue_files([self.plugin])), None,
            keywords=self.KEYWORDS)
        problems = L.check_views(tree, L.Manifest(L.read_map(self.map)))
        return [(p.problem, p.view.where if p.view else p.row.id if p.row else "",
                 p.topic, p.word, p.message()) for p in problems]

    def test_a_plain_mention_no_longer_links(self) -> None:
        # Seeded on plain matching, the row now needs the marker.
        self.greeting("g1", "Nothing here.", "Nada, ya vas a ver.")
        self.seed()
        [(problem, where, name, _word, message)] = self.found()
        self.assertEqual((problem, where, name), ("unreachable", "g1", "Vas"))
        self.assertIn("links only by its marker", message)

    def test_a_link_row_needs_the_marker(self) -> None:
        self.greeting("g1", "Vas is near.", "Vas está cerca.")
        self.seed()
        [(problem, _where, name, _word, message)] = self.found()
        self.assertEqual((problem, name), ("unreachable", "Vas"))
        self.assertIn("write @Vas#", message)
        self.rewrite("g1", "@Vas# está cerca.")
        self.assertEqual(self.found(), [])

    def test_a_substitution_never_supplies_a_marker(self) -> None:
        # A name the player or a global puts in holds no `@Vas#`, so a
        # substitution excuses only a plain-matching topic's link row.
        self.greeting("g1", "Vas is near.", "@Vas# está cerca.")
        self.seed()
        self.assertEqual(self.found(), [])
        self.rewrite("g1", "Hoy es %_day.")
        [(problem, _where, name, _word, _message)] = self.found()
        self.assertEqual((problem, name), ("unreachable", "Vas"))

    def test_a_marker_with_no_link_row_is_undeclared(self) -> None:
        self.greeting("g1", "Go there.", "Ve allí.")
        self.seed()
        self.rewrite("g1", "Ve a @Vas#.")
        [(problem, _where, name, _word, message)] = self.found()
        self.assertEqual((problem, name), ("undeclared", "Vas"))
        self.assertIn("a marker is an intentional link", message)

    def test_a_marker_of_the_response_s_own_topic_is_undeclared(self) -> None:
        """G4 (plan D4): the window links a Topic response's own topic like
        any other it offers (dialogue.cpp#Response::write), but the player
        just clicked it, so the line never marks it; a row cannot declare it."""
        self.seed()
        self.assertEqual(self.found(), [])
        self.rewrite("s1", "El @contrabando# es malo.")
        [(problem, where, name, word, message)] = self.found()
        self.assertEqual((problem, where, name, word),
                         ("undeclared", "s1", "contrabando", "contrabando"))
        self.assertIn("own topic", message)
        # A plain mention of its own topic is no link, marked or declared.
        self.rewrite("s1", "El contrabando es malo.")
        self.assertEqual(self.found(), [])

    def test_learnable_counts_only_a_marked_line(self) -> None:
        # An English line that links Vas teaches it; the Spanish plain
        # mention teaches nothing once the topic takes its keyword.
        self.greeting("g1", "Vas is near.", "Vas está cerca.")
        self.write_tree()
        from tools.tree import align
        from tools.tree.english import files as english_files
        en_files = list(english_files([self.en_path]))
        es_files = list(align.json_files(topic_graph.spanish_dialogue_files([self.plugin])))

        def status() -> str:
            found = L.learnable(self.aligned, [self.plugin], [self.en_path], en_files,
                                es_files, None, L.Manifest([]), keywords=self.KEYWORDS)
            return next(item.status for item in found if item.topic_en == "Vas")

        self.assertEqual(status(), "lost")
        es_files[[i for i, recs in enumerate(es_files)
                  if recs[0]["id"] == "Greeting 1"][0]][1]["text"] = "@Vas# está cerca."
        self.assertEqual(status(), "ok")


class FormatTest(Fixture):

    def write(self, *lines: str) -> None:
        with open(self.map, "w", encoding="utf-8") as f:
            f.write("# " + "\t".join(L.COLUMNS) + "\n")
            for line in lines:
                f.write(line + "\n")

    def test_core_check_refuses_a_map_a_rename_would_reformat(self) -> None:
        rows = [L.Row("link", "g1", "", "Vas", "", ""),
                L.Row("link", "g2", "", "contrabando", "", "")]
        L.write_map(self.map, rows)
        with open(self.map, encoding="utf-8") as f:
            lines = f.readlines()
        with open(self.map, "w", encoding="utf-8") as f:
            f.writelines(lines[:-2] + lines[-2:][::-1])
        err = io.StringIO()
        manifest = L.Manifest(L.read_map(self.map))
        with patch.object(L, "default_map", return_value=self.map), \
                patch.object(L, "run_check", return_value=([], None, manifest)), \
                patch.object(L.align, "read_topics", return_value=None), \
                contextlib.redirect_stderr(err):
            self.assertEqual(L.main(["check", "--layer", "core"]), 1)
        self.assertIn("row order", err.getvalue())

    def test_a_valid_file_reads_back(self) -> None:
        self.write("link\tg1\t\tcontrabando\t\t", "link\tg1\t\tVas\t\tthe verb",
                   "en-accident\t*\t\tsmuggling\t\tEnglish accident")
        self.assertEqual(len(L.read_map(self.map)), 3)

    def test_malformed_rows_are_refused(self) -> None:
        for bad in ("link\tg1\t\tcontrabando\tword\t",      # word on a link
                    "accident\tg1\t\tVas\tvas\t",            # the kind is gone
                    "link\t*\t\tcontrabando\t\t",            # `*` on a Spanish row
                    "maybe\tg1\t\tVas\t\t",                  # unknown kind
                    "link\tg1\tcontrabando"):                # wrong field count
            self.write(bad)
            with self.assertRaises(ValueError, msg=bad):
                L.read_map(self.map)

    def test_a_row_of_the_game_with_a_layer_holds_there_alone(self) -> None:
        """TOOL-0885: `+<layer>:<id>` replaces the plain row of its slot in a
        game that loads the layer, holds in no other game, and a lookup of
        what any game may declare (`loaded=None`) takes it too."""
        self.write("link\tg1\t\tVas\t\t", "link\t+pfp:g1\t\tVas\t2\tpfp's game marks it twice",
                   "en-drop\t+pfp:g1\t\tgo\t\tnote", "link\tg2\t\tcontrabando\t\t")
        manifest = L.Manifest(L.read_map(self.map))

        def shown(**kw: object) -> list[str]:
            return sorted(r.shown() for r in manifest.for_line("g1", "Greeting 1", **kw))
        self.assertEqual(shown(), ["link g1 Vas"])
        self.assertEqual(shown(loaded=["mi"]), ["link g1 Vas"])
        self.assertEqual(shown(loaded=["pfp"]), ["en-drop +pfp:g1 go", "link +pfp:g1 Vas x2"])
        self.assertEqual(shown(loaded=None), ["en-drop +pfp:g1 go", "link +pfp:g1 Vas x2",
                                              "link g1 Vas"])
        # A sex copy reads its sibling's.
        self.assertEqual([r.shown() for r in manifest.for_line("g1F", None, "g1",
                                                               loaded=["pfp"])
                          if r.kind == "link"], ["link +pfp:g1 Vas x2"])
        self.assertEqual(L.scoped_line("+pfp:g1"), "g1")
        self.assertEqual(L.scoped_line("pfp:g1"), "g1")
        self.assertEqual(L.scoped_line("g1"), "g1")
        for bad in ("link\t+pfp\t\tVas\t\t", "link\t+:g1\t\tVas\t\t",
                    "drop\t+pfp:g1\t\tVas\t\t"):
            self.write(bad)
            with self.assertRaises(ValueError, msg=bad):
                L.read_map(self.map, layered=True)

    def test_a_drop_row_of_the_game_with_a_layer_hides_a_row_there_alone(self) -> None:
        """TOOL-0886 (owner, 2026-12-15): a Tamriel Rebuilt link that
        Patch for Purists' speakers turn off takes `drop +pfp:<id>`, which
        hides the row of its slot in the game with PfP alone and counts as
        used only where it hid one. A lookup of what any game may declare
        (`loaded=None`) leaves it out."""
        self.write("link\tg1\t\tVas\t\t", "link\tg1\t\tcontrabando\t\t",
                   "drop\t+pfp:g1\t\tVas\t\tPfP's speaker answers no Vas",
                   "drop\t+pfp:g1\t\tnada\t\thides nothing")
        manifest = L.Manifest(L.read_map(self.map, layered=True))

        def shown(**kw: object) -> list[str]:
            return sorted(r.shown() for r in manifest.for_line("g1", "Greeting 1", **kw))
        self.assertEqual(shown(), ["link g1 Vas", "link g1 contrabando"])
        self.assertEqual(shown(loaded=["pfp"]), ["drop +pfp:g1 Vas", "link g1 contrabando"])
        self.assertEqual(shown(loaded=None), ["link g1 Vas", "link g1 contrabando"])
        rows = manifest.without_drops(manifest.for_line("g1", "Greeting 1", loaded=["pfp"]))
        self.assertEqual([r.shown() for r in rows], ["link g1 contrabando"])
        self.assertEqual(sorted(r.shown() for r in manifest.stale()),
                         ["drop +pfp:g1 nada", "link g1 Vas", "link g1 contrabando"])
        # Not a parent's row to hide: `layer_rows` keeps it with the own rows.
        own = L.read_map(self.map, layered=True)
        layered = L.layer_rows([], own[2:], {})
        self.assertEqual(([r.shown() for r in layered.own], layered.drops, layered.orphans),
                         (["drop +pfp:g1 Vas", "drop +pfp:g1 nada"], [], []))

    def test_a_drop_row_hides_an_inherited_row_of_its_game_with_a_layer(self) -> None:
        """Codex's review of 6c69354a: a parent's `link +pfp:g1` and a
        child's `drop +pfp:g1` share a key. The drop hides the link in the
        game with PfP, so it is in use there and not stale; a game without
        PfP applies neither."""
        layered = L.layer_rows([L.Row("link", "+pfp:g1", "", "Vas", "", "the parent's")],
                               [L.Row("drop", "+pfp:g1", "", "Vas", "", "not here")], {})
        manifest = L.Manifest(layered.parent + layered.own)
        self.assertEqual(manifest.for_line("g1", "Greeting 1", loaded=[]), [])
        rows = manifest.without_drops(manifest.for_line("g1", "Greeting 1", loaded=["pfp"]))
        self.assertEqual(rows, [])
        self.assertEqual([r.shown() for r in manifest.stale()], ["link +pfp:g1 Vas"])

    def test_a_duplicate_row_is_refused_case_folded(self) -> None:
        self.write("link\tg1\t\tcontrabando\t\t", "link\tG1\t\tContrabando\t\tnote")
        with self.assertRaises(ValueError):
            L.read_map(self.map)
        # Only A to Z fold: these name two topics, so they are two rows.
        self.write("link\tg1\t\tórdenes\t\t", "link\tg1\t\tÓrdenes\t\t")
        self.assertEqual(len(L.read_map(self.map)), 2)


class LearnableTest(Fixture):

    def learn(self) -> dict[str, str]:
        """English topic -> status; a dead AddTopic under "dead:<arg>"."""
        self.write_tree()
        scripts = os.path.join(self.plugin, "08_Script.json")
        if hasattr(self, "es_scripts"):
            with open(scripts, "w", encoding="utf-8") as f:
                json.dump(self.es_scripts, f, ensure_ascii=False)
        en_files = list(L.align.json_files([self.en_path]))
        es_files = list(L.align.json_files(L.topic_graph.spanish_dialogue_files([self.plugin])))
        result = L.learnable(self.aligned, [self.plugin], [self.en_path], en_files,
                             es_files, None, L.Manifest(L.read_map(self.map)),
                             placed=L.placements(L.master_files([self.en_path])), under=True)
        return {("dead:" if r.status == "dead-addtopic" else "") + r.topic_en: r.status
                for r in result}

    def test_a_topic_the_spanish_still_links_somewhere_is_learnable(self) -> None:
        self.greeting("g1", "Smuggling is everywhere.", "El contrabando abunda.")
        self.seed()
        self.assertEqual(self.learn()["smuggling"], "ok")

    def test_a_topic_response_teaches_a_prefix_but_not_its_own_topic(self) -> None:
        self.pair("roads", "caminos", "r1", "Roads cross vast plains.",
                  "Los caminos cruzan vastas llanuras.")
        found = self.learn()
        self.assertNotIn("roads", found)
        self.assertEqual(found["Vas"], "ok")
        self.rewrite("r1", "Los caminos cruzan grandes llanuras.")
        self.assertEqual(self.learn()["Vas"], "lost")

    def test_a_topic_no_spanish_line_links_is_lost(self) -> None:
        self.greeting("g1", "Smuggling is everywhere.", "Hay trapicheo.")
        self.assertEqual(self.learn()["smuggling"], "lost")

    def test_a_line_where_no_answerer_stands_teaches_nothing(self) -> None:
        # Intent: an English line teaches a topic only where some actor who
        # may say it may also answer the topic, placement included
        # (Side.reaches), as ReachTest does for an owed link.
        # Why it exists: TR's "herne" and four more showed as lost though
        # their only answerers stand in other towns.
        self.english.append({"type": "Npc", "id": "tr_npc", "flags": "", "race": "Dark Elf",
                             "class": "Agent", "faction": "", "npc_flags": "",
                             "data": {"rank": 0}})
        self.answered_by("s1", speaker_id="tr_npc")
        self.greeting("g1", "Smuggling is everywhere.", "Hay trapicheo.", speaker="",
                      speaker_cell="Sadrith Mora")
        self.english += [cell("Sadrith Mora, Inn", ["npc"]),
                         cell("Port Telvannis, Hall", ["tr_npc"])]
        self.assertNotIn("smuggling", self.learn())
        self.english[-1] = cell("Sadrith Mora, Hall", ["tr_npc"])
        self.assertEqual(self.learn()["smuggling"], "lost")

    def test_an_english_accident_teaches_nothing(self) -> None:
        """Intent: an English link the manifest calls an accident is no
        learn path, on a draft and a live layer alike.
        Why it exists: TR's "amber" is taught only by the name Jorna
        Amber-Throat; the owner ruled it stays lost (2026-12-12), and only
        a draft-only baseline held that (TOOL-0835).
        Scenario: the one English line is an accident, by its own row and
        by a `*` row; a second, plain line still teaches the topic."""
        self.greeting("g1", "Smuggling is everywhere.", "Hay trapicheo.")

        def rows(kind: str, iid: str) -> None:
            L.write_map(self.map, [L.Row(kind, iid, "", "smuggling", "", "a name, not the trade")])

        rows(L.EN_ACCIDENT, "g1")
        self.assertNotIn("smuggling", self.learn())
        rows(L.EN_ACCIDENT, "*")
        self.assertNotIn("smuggling", self.learn())
        # An en-drop row is no accident: the English means the link.
        rows(L.EN_DROP, "g1")
        self.assertEqual(self.learn()["smuggling"], "lost")
        # The line's own en-drop wins over a `*` en-accident, as in check.
        L.write_map(self.map, [L.Row(L.EN_DROP, "g1", "", "smuggling", "", "gender"),
                               L.Row(L.EN_ACCIDENT, "*", "", "smuggling", "", "a name")])
        self.assertEqual(self.learn()["smuggling"], "lost")
        rows(L.EN_ACCIDENT, "g1")
        self.greeting("g2", "Smuggling pays.", "El trapicheo paga.")
        self.assertEqual(self.learn()["smuggling"], "lost")

    def test_a_spanish_addtopic_keeps_it_learnable(self) -> None:
        self.greeting("g1", "Smuggling is everywhere.", "Hay trapicheo.")
        self.spanish["Greeting 1"][1]["script_text"] = 'AddTopic "contrabando"'  # type: ignore[index]
        self.assertEqual(self.learn()["smuggling"], "ok")

    def test_an_english_addtopic_counts_as_an_english_learn_path(self) -> None:
        self.english.append({"type": "Script", "id": "grant", "flags": "",
                             "text": 'Begin grant\r\n; AddTopic "Vas"\r\nAddTopic smuggling\r\nEnd'})
        self.greeting("g1", "Nothing.", "Nada.")
        self.es_scripts = [{"type": "Script", "id": "grant", "flags": "",
                            "text": 'Begin grant\r\nAddTopic "contrabando"\r\nEnd'}]
        result = self.learn()
        self.assertEqual(result["smuggling"], "ok")
        self.assertNotIn("Vas", result)  # the commented AddTopic grants nothing

    def test_an_addtopic_naming_a_renamed_id_is_dead(self) -> None:
        self.greeting("g1", "Smuggling is everywhere.", "El contrabando abunda.")
        self.spanish["Greeting 1"][1]["script_text"] = 'AddTopic "smuggling"'  # type: ignore[index]
        self.seed()
        result = self.learn()
        self.assertEqual((result["smuggling"], result["dead:smuggling"]),
                         ("ok", "dead-addtopic"))

    def test_an_addtopic_names_its_topic_as_the_engine_folds_it(self) -> None:
        # Intent: AddTopic finds a topic only where the engine's ASCII-only
        # fold of its argument equals the id's.
        # Why it exists: `AddTopic "Órdenes"` passed against the live id
        # "órdenes" though the engine adds no such topic.
        self.pair("orders", "órdenes", "o1", "Your orders.", "Tus órdenes.")
        self.greeting("g1", "Nothing.", "Nada.")
        self.spanish["Greeting 1"][1]["script_text"] = (  # type: ignore[index]
            'AddTopic "Órdenes"\r\nAddTopic "CONTRABANDO"')
        result = self.learn()
        self.assertEqual(result.get("dead:Órdenes"), "dead-addtopic")
        self.assertNotIn("dead:CONTRABANDO", result)

    def test_a_line_carried_under_its_topics_spanish_id_is_not_an_english_source(self) -> None:
        """No stub erases "smuggling" here, as in a mod layer's own topic:
        the Spanish line s1 under "contrabando" still stands for it."""
        self.english[2]["script_text"] = 'AddTopic "smuggling"'
        self.spanish["contrabando"][1]["script_text"] = 'AddTopic "contrabando"'
        self.seed()
        result = self.learn()
        self.assertEqual(result["smuggling"], "ok")
        self.assertNotIn("dead:smuggling", result)

    def test_an_english_script_the_plugin_leaves_live_still_counts(self) -> None:
        """The built game runs the English script when the plugin carries no
        record of that id, and its AddTopic names the English id."""
        self.english.append({"type": "Script", "id": "grant", "flags": "",
                             "text": 'AddTopic "smuggling"'})
        self.greeting("g1", "Nothing.", "Nada.")
        result = self.learn()
        self.assertEqual((result["smuggling"], result["dead:smuggling"]),
                         ("lost", "dead-addtopic"))

    def test_an_addtopic_dead_in_the_english_record_too_is_no_loss(self) -> None:
        """TOOL-0781: the English record's own AddTopic of an id no English
        topic has makes nothing learnable, so the Spanish loses nothing; a
        dead id the Spanish wrote itself is still reported."""
        self.english.append({"type": "Script", "id": "grant", "flags": "",
                             "text": 'AddTopic "Kingdom o the Reach"'})
        self.english.append({"type": "Script", "id": "left", "flags": "",
                             "text": 'AddTopic "local priests"'})
        self.greeting("g1", "Nothing.", "Nada.")
        self.es_scripts = [{"type": "Script", "id": "grant", "flags": "",
                            "text": 'AddTopic "kingdom o the reach"\r\nAddTopic "reino"'}]
        result = self.learn()
        self.assertNotIn("dead:kingdom o the reach", result)
        self.assertNotIn("dead:local priests", result)
        self.assertEqual(result.get("dead:reino"), "dead-addtopic")

    def test_a_dead_addtopic_is_matched_against_its_own_english_record(self) -> None:
        """The English record is the line's own, its topic renamed: an
        English line of another topic with the same INFO id excuses nothing."""
        self.english[2]["script_text"] = 'AddTopic "ghost topic"'
        self.spanish["contrabando"][1]["script_text"] = 'AddTopic "ghost topic"'
        self.assertNotIn("dead:ghost topic", self.learn())
        self.english[2]["script_text"] = ""
        self.english.extend(topic("Greeting 2", "Greeting", info(
            "s1", "Greeting", "Hello.", "npc", 'AddTopic "ghost topic"')))
        self.assertEqual(self.learn().get("dead:ghost topic"), "dead-addtopic")

    def test_a_link_only_another_line_makes_still_teaches_the_topic(self) -> None:
        self.greeting("g1", "Vas is to the north.", "Nada al norte.")
        self.greeting("g2", "Nothing.", "Ya vas viendo.")
        self.seed()
        self.assertEqual(self.learn()["Vas"], "ok")


class PruneTest(Fixture):
    """`prune` deletes exactly the rows the check reports unreachable or
    stale, and leaves every other line of the file as it was."""

    def prune(self) -> list[tuple[str, str, str, str, str]]:
        """`prune_main` on the root layer: the deleted rows its log lists,
        (kind, id, topic, word, reason) each."""
        self.write_tree()
        log = os.path.join(self.root, "pruned.tsv")
        if os.path.exists(log):
            os.remove(log)
        with patch.object(L, "descendants", lambda layer: []), \
                contextlib.redirect_stderr(io.StringIO()), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(L.prune_main("core", False, self.map, self.aligned,
                                          [self.plugin], [self.en_path], None, log), 0)
        if not os.path.exists(log):
            return []
        with open(log, encoding="utf-8") as f:
            rows = [line.rstrip("\n").split("\t") for line in f][1:]
        return [(kind, iid, name, word, reason) for _layer, kind, iid, name, word, reason
                in rows]

    def test_unreachable_and_stale_rows_of_every_kind_go_and_nothing_else(self) -> None:
        # g1 waits on a journal entry, so the NPC also says g2 after it
        # (topic_graph.py#Line.shadowed_named).
        self.greeting("g1", "Smuggling is everywhere.", "El contrabando, ya vas a ver.",
                      filters=[{"filter_type": "Journal", "function": "JournalType",
                                "comparison": "GreaterEqual", "id": "q",
                                "value": {"type": "Integer", "data": 10}}])
        self.greeting("g2", "More smuggling.", "Más trapicheos.")
        self.seed()
        self.edit_map(lambda r: True, [
            L.Row("link", "g2", "", "Vas", "", "the ruin, on purpose"),
            L.Row("en-accident", "g1", "", "Vas", "", "the English never links it"),
            L.Row("en-drop", "g2", "", "Vas", "", "the English never links it either")])
        before = L.read_map(self.map)
        with open(self.map, encoding="utf-8") as f:
            text = f.read()
        pruned = self.prune()
        self.assertEqual({(kind, iid, name) for kind, iid, name, _w, _r in pruned},
                         {("link", "g2", "Vas"), ("en-accident", "g1", "Vas"),
                          ("en-drop", "g2", "Vas")})
        self.assertTrue(all(reason.startswith(("unreachable", "stale"))
                            for *_rest, reason in pruned))
        with open(self.map, encoding="utf-8") as f:
            after = f.read()
        gone = {r.line for r in before
                if (r.kind, r.id, r.topic, r.count) in {p[:4] for p in pruned}}
        self.assertEqual(after, "".join(line for n, line in
                                        enumerate(text.splitlines(True), 1)
                                        if n not in gone))
        # The seeded en-drop of g2 is unnoted, a problem prune leaves alone.
        self.assertEqual(self.check(), [("unnoted", "g2", "smuggling", ""),
                                        ("unnoted", "g1", "Vas", "")])

    def test_a_link_one_copy_makes_and_another_does_not_stays(self) -> None:
        """A row a sex copy shares is needed while any line it covers links."""
        self.greeting("g1", "Smuggling is everywhere.", "El contrabando, siempre.")
        self.seed()
        problems = [L.Problem("unreachable", None, "contrabando", "", "", row)
                    for row in L.read_map(self.map)]
        manifest = L.Manifest([p.row for p in problems if p.row])
        manifest.reached.add(id(manifest.rows[0]))
        picked, left = L.prunable(problems, manifest, manifest.rows)
        self.assertEqual(picked, [])
        self.assertEqual(len(left), 1)

    def test_the_check_and_prune_share_one_rule_for_a_row_a_game_below_needs(self) -> None:
        """A row a game below reaches or uses is neither a finding nor
        pruned; a row no game needs is both (`needless`)."""
        kept = L.Row("link", "g1", "", "Vas", "", "", 3, "/p/links.tsv")
        dead = L.Row("link", "g2", "", "Vas", "", "", 4, "/p/links.tsv")
        problems = [L.Problem("unreachable", None, "Vas", "", L.NO_RESPONSE, kept),
                    L.Problem("stale", None, "Vas", "", "", dead),
                    L.Problem("undeclared", None, "Vas", "vas", "", None)]
        manifest = L.Manifest([kept, dead])
        below = L.Below(needed={("/p/links.tsv", 3)})
        self.assertEqual([L.needless(p, manifest, below) for p in problems],
                         [False, True, False])
        picked, left = L.prunable(problems, manifest, manifest.rows, below)
        self.assertEqual(([p.row for p in picked], [p.row for p in left]), ([dead], [kept]))
        with patch.object(L, "needed_below", lambda layer: {"child": below}):
            found = L.layer_findings("core", problems, manifest)
        self.assertEqual([p.problem for p in found], ["stale", "undeclared"])
        # Without a game below needing it, the row is a finding again.
        with patch.object(L, "needed_below", lambda layer: {}):
            self.assertEqual(len(L.layer_findings("core", problems, manifest)), 3)

    def unjudged_tree(self, local: str) -> None:
        """A greeting gated by a Local filter on `local`, which only the
        guard's script declares, links "Vas", which only a Skyrim faction
        no actor here belongs to answers (DEC-0743)."""
        self.english += [
            {"type": "Npc", "id": "guard", "flags": "", "race": "Nord", "class": "Guard",
             "faction": "", "npc_flags": "", "script": "guardscript", "data": {"rank": 0}},
            {"type": "Script", "id": "guardscript", "flags": "",
             "text": "Begin guardscript\nshort questvar\nEnd"}]
        self.answered_by("v1", speaker_faction="T_Sky_ImperialCult")
        self.greeting("g1", "Go to Vas.", "Ve a Vas.", speaker="", filters=[
            {"filter_type": "Local", "function": "VariableCompare", "comparison": "Equal",
             "id": local, "value": {"type": "Integer", "data": 1}}])
        self.edit_map(lambda r: True, [L.Row("link", "g1", "", "Vas", "", "the ruin")])

    def test_a_row_on_lines_no_modelled_actor_can_say_is_unjudged(self) -> None:
        """DEC-0743: no actor's script declares the local the greeting
        reads, so no modelled actor says it (filter.cpp#testFunctionLocal):
        its row is neither a finding nor pruned, through `can_say`."""
        self.unjudged_tree("othervar")
        self.assertEqual(self.check(), [])
        self.assertEqual(self.prune(), [])

    def test_a_row_on_a_line_a_modelled_actor_says_is_judged(self) -> None:
        """The guard's script declares the local: the guard says the line,
        cannot answer "Vas", and the row is both a finding and pruned."""
        self.unjudged_tree("questvar")
        self.assertEqual(self.check(), [("unreachable", "g1", "Vas", "")])
        self.assertEqual([p[:3] for p in self.prune()], [("link", "g1", "Vas")])

    def test_a_game_with_no_npc_proves_no_line_spoken(self) -> None:
        """Without an NPC record nothing proves the greeting's speaker, so
        its dropped link stays unjudged rather than pruned (DEC-0743)."""
        self.greeting("g1", "Smuggling is everywhere.", "El contrabando abunda.")
        self.seed()
        self.rewrite("g1", "Hay trapicheo.")
        self.assertEqual(self.check(), [("unreachable", "g1", "contrabando", "")])
        self.english.pop(0)
        self.assertEqual(self.check(), [])
        self.assertEqual(self.prune(), [])

    def test_the_unjudged_rule_holds_below(self) -> None:
        """A row no game says stays; one a game below says is judged; a
        row on no line of any game is prunable."""
        row = L.Row("link", "g1", "", "Vas", "", "", 3, "/p/links.tsv")
        gone = L.Row("link", "g9", "", "Vas", "", "", 4, "/p/links.tsv")
        problems = [L.Problem("unreachable", None, "Vas", "", L.NO_RESPONSE, row),
                    L.Problem("unreachable", None, "Vas", "", L.NO_RESPONSE, gone)]
        manifest = L.Manifest([row, gone])
        manifest.seen.add(id(row))
        self.assertEqual([L.needless(p, manifest) for p in problems], [False, True])
        spoken_below = L.Below(seen={("/p/links.tsv", 3)}, spoken={("/p/links.tsv", 3)})
        self.assertTrue(L.needless(problems[0], manifest, spoken_below))

    def test_a_draft_below_keeps_a_row_but_ends_no_protection(self) -> None:
        """A draft's actors say a line no other game's do: the row stays
        unjudged, while a row the draft needs is still needed. Once the
        layer is no draft its actors judge the row (TOOL-0899)."""
        said, used = ("/p/links.tsv", 3), ("/p/links.tsv", 4)
        games = {"mod": L.Below(needed={used}, seen={said, used}, spoken={said})}
        for draft, spoken in ((object(), set()), (None, {said})):
            layout = SimpleNamespace(layers={"mod": None}, draft_of=lambda name, d=draft: d)
            with patch.object(L, "layout_tree", lambda: layout):
                below = L.merged_below(games)
            self.assertEqual((below.needed, below.seen, below.spoken),
                             ({used}, {said, used}, spoken))

    def test_a_link_only_some_speakers_see_is_not_pruned(self) -> None:
        """The window searches the topics its actor answers
        (dialoguemanagerimp.cpp#getAvailableTopics): "casa roja", which
        only a Redoran answers, hides "casa" from no guard. A rival every
        NPC answers hides it from all."""
        self.english.append({"type": "Npc", "id": "guard", "flags": "", "race": "Nord",
                             "class": "Guard", "faction": "", "npc_flags": "",
                             "data": {"rank": 0}})
        self.pair("house", "casa", "h1", "A house.", "Una casa.")
        self.pair("red house", "casa roja", "r1", "The red house.", "La casa roja.")
        self.answered_by("r1", speaker_faction="Redoran")
        self.greeting("g1", "The red house is near.", "La casa roja está cerca.",
                      speaker="")
        self.edit_map(lambda r: True, [L.Row("link", "g1", "", "casa", "", "the house")])
        self.assertEqual(self.check(), [])
        self.assertEqual(self.prune(), [])
        self.answered_by("r1", speaker_faction="")
        self.assertIn(("unreachable", "g1", "casa", ""), self.check())
        self.assertEqual([p[:3] for p in self.prune()], [("link", "g1", "casa")])

    def test_core_s_actors_run_the_master_s_scripts_under_its_plugins(self) -> None:
        """The plugins restate Ajira, not her script: the game runs the
        master's ajiraScript, whose RaiseRank lifts her rank."""
        self.english += [
            {"type": "Npc", "id": "ajira", "flags": "", "race": "Khajiit",
             "class": "Alchemist", "faction": "Mages Guild", "npc_flags": "FEMALE",
             "script": "ajiraScript", "data": {"rank": 0}},
            {"type": "Script", "id": "ajiraScript", "flags": "",
             "text": "if ( GetJournalIndex MG_StolenReport >= 100 )\n\tRaiseRank\nendif"}]
        with open(os.path.join(self.plugin, "19_Npc.json"), "w", encoding="utf-8") as f:
            json.dump([dict(self.english[-2], name="Ajira")], f)
        from tools.tree import english
        with patch.object(english, "load", wraps=english.load) as load:
            actors = self.tree().spanish.actors
        load.assert_called_once_with(self.en_path)
        self.assertTrue(actors.can_rise("ajira"))
        self.assertTrue(topic_collisions.compatible(
            topic_collisions.speaker({"speaker_id": "ajira"}),
            topic_collisions.speaker({"speaker_faction": "Mages Guild",
                                      "data": {"speaker_rank": 1}}), actors=actors))

    def test_prune_refuses_a_map_its_games_do_not_read(self) -> None:
        """A mod's game, and every game below, read the layer's own file:
        rows of another file would go on that file's evidence."""
        with patch.object(L, "default_map", lambda layer=None: self.map), \
                patch.object(L, "mod_problems", side_effect=AssertionError), \
                contextlib.redirect_stderr(io.StringIO()):
            other = os.path.join(self.root, "other.tsv")
            self.assertEqual(L.prune_main("ed", True, other, self.aligned, [self.plugin],
                                          [self.en_path], None, None), 2)
            with patch.object(L, "descendants", lambda layer: ["ed"]):
                self.assertEqual(L.prune_main("core", False, other, self.aligned,
                                              [self.plugin], [self.en_path], None, None), 2)

    def test_a_superseded_copy_proves_no_speaker(self) -> None:
        """A row on a greeting whose live copy names an absent actor stays
        unjudged, though the copy it replaced had a speaker."""
        self.greeting("g1", "Smuggling is everywhere.", "El contrabando abunda.",
                      speaker="")
        self.seed()
        self.rewrite("g1", "Hay trapicheo.")
        self.assertEqual(self.check(), [("unreachable", "g1", "contrabando", "")])
        later = os.path.join(self.dialogue, "zzz.json")
        replaced = dict(self.spanish["Greeting 1"][1], speaker_id="absent")
        self.write_tree()
        with open(later, "w", encoding="utf-8") as f:
            json.dump([self.spanish["Greeting 1"][0], replaced], f, ensure_ascii=False)
        with patch.object(self, "write_tree", lambda: None):
            self.assertEqual(self.check(), [])

    def test_a_line_an_earlier_answer_to_every_npc_shadows_is_unjudged(self) -> None:
        """The engine takes a dialogue's first INFO that passes
        (filter.cpp#Filter::list): after an unconditional greeting no NPC
        says g1, so its row stays unjudged."""
        self.greeting("g1", "Smuggling is everywhere.", "El contrabando abunda.")
        self.seed()
        self.rewrite("g1", "Hay trapicheo.")
        self.assertEqual(self.check(), [("unreachable", "g1", "contrabando", "")])
        self.spanish["Greeting 1"].insert(1, topic_graph_info("g0", "Hola."))
        self.assertEqual(self.check(), [])

    def test_rows_on_a_line_with_the_player_s_name_stay(self) -> None:
        """A substitution (%PCName, ^PCName, %PCClass, %Cell) puts in text
        the player or a cell chooses, which can be any topic
        (components/interpreter/defines.cpp): a link on such a line is in
        use, in the Spanish and the English."""
        for name in ("%PCName", "^PCName", "%PCClass", "%Cell", "%_day", "^_day"):
            self.rows = self.rows[:2]
            self.spanish = {k: v for k, v in self.spanish.items() if k != "Greeting 1"}
            self.english = self.english[:5]
            self.greeting("g1", f"Hello, {name}.", f"Hola, {name}.")
            self.edit_map(lambda r: False, [
                L.Row("link", "g1", "", "contrabando", "", ""),
                L.Row("en-drop", "*", "", "Vas", "", "any line")])
            self.assertEqual(self.check(), [], name)
            self.assertEqual(self.prune(), [], name)

    def test_a_substitution_reaches_only_the_speaker_s_topics(self) -> None:
        """The window links only the topics its actor answers
        (dialoguemanagerimp.cpp#getAvailableTopics), whatever a name spells:
        a row for a topic only another actor answers is not in use."""
        self.pair("Ald", "Ald", "a1", "Ald is a town.", "Ald es un pueblo.", speaker="other")
        self.greeting("g1", "Hello, %PCName.", "Hola, %PCName.")
        self.edit_map(lambda r: False, [
            L.Row("link", "g1", "", "contrabando", "", ""),
            L.Row("link", "g1", "", "Ald", "", ""),
            L.Row("en-drop", "g1", "", "Ald", "", "the name")])
        self.assertEqual(sorted((kind, topic) for kind, _i, topic, _w, _r in self.prune()),
                         [("en-drop", "Ald"), ("link", "Ald")])

    def test_a_prune_with_nothing_to_delete_leaves_an_absent_map_absent(self) -> None:
        """`delete_rows` opens no file when nothing goes; check reads an
        absent map as empty."""
        if os.path.exists(self.map):
            os.remove(self.map)
        self.assertEqual(self.prune(), [])
        self.assertFalse(os.path.exists(self.map))

    def test_a_row_outside_the_own_file_is_left(self) -> None:
        row = L.Row("link", "g1", "", "Vas", "", "", 3)
        picked, left = L.prunable([L.Problem("stale", None, "Vas", "", "", row)],
                                  L.Manifest([row]), [])
        self.assertEqual((picked, len(left)), ([], 1))

    def test_a_line_edited_since_the_read_is_not_deleted(self) -> None:
        self.greeting("g1", "Nothing here.", "Nada, ya vas a ver.")
        self.seed()
        row = L.read_map(self.map)[0]
        with open(self.map, encoding="utf-8") as f:
            text = f.read()
        with open(self.map, "w", encoding="utf-8") as f:
            f.write(text.replace("\tVas\t", "\tVos\t"))
        with self.assertRaises(ValueError):
            L.delete_rows(self.map, [row])

    def test_a_drop_naming_no_parent_link_is_an_orphan_when_not_strict(self) -> None:
        parent = [L.Row("link", "a", "", "Vas", "", "")]
        own = [L.Row("drop", "a", "", "Vas", "", "the mod drops it"),
               L.Row("drop", "b", "", "Vas", "", "its parent row was pruned")]
        with self.assertRaises(ValueError):
            L.layer_rows(parent, own, {})
        layered = L.layer_rows(parent, own, {}, strict=False)
        self.assertEqual([r.id for r in layered.orphans], ["b"])
        self.assertEqual(layered.parent, [])

    def test_a_game_below_needs_the_links_it_makes_and_the_rows_it_uses(self) -> None:
        """`needed` names rows by file and line, as every game reads them."""
        link = L.Row("link", "a", "", "Vas", "", "", 4, "/p/links.tsv")
        far = L.Row("link", "b", "", "Vas", "", "", 5, "/p/links.tsv")
        used = L.Row("en-accident", "c", "", "smuggling", "", "note", 6, "/p/links.tsv")
        idle = L.Row("link", "d", "", "Vas", "", "", 7, "/p/links.tsv")
        manifest = L.Manifest([link, far, used, idle])
        for row in (link, far, used):
            manifest.use(row)
        manifest.reached.add(id(link))
        self.assertEqual(L.needed(manifest), {("/p/links.tsv", 4), ("/p/links.tsv", 6)})

    def test_a_parent_gets_the_same_row_and_marker_use_as_the_full_check(self) -> None:
        self.greeting("g1", "Vas and smuggling.", "@Vas# y nada más.")
        # Even after the wildcard is used, a later line can use its own row.
        self.greeting("g2", "Smuggling.", "Nada.")
        self.write_tree()
        rows = [L.Row("link", "g1", "", "Vas", "", "", 1, self.map),
                L.Row("en-drop", "*", "", "smuggling", "", "note", 2, self.map),
                L.Row("en-drop", "g2", "", "smuggling", "", "note", 3, self.map)]

        def usage(below_only: bool) -> L.Below:
            tree = L.load_files_tree(self.aligned, [self.plugin], [self.en_path],
                                     [self.english], self.spanish.values(), None,
                                     under=True, below_only=below_only)
            manifest = L.Manifest(rows)
            L.check_views(tree, manifest)
            return L.below_of(manifest)

        full = usage(False)
        self.assertEqual(full.needed, {(self.map, 1), (self.map, 2), (self.map, 3)})
        self.assertTrue(full.markers)
        self.assertEqual(usage(True), full)

    def test_an_english_exception_can_match_without_spelling_the_topic_id(self) -> None:
        self.greeting("g1", "@traffic#.", "Nada.")
        self.greeting("g2", "Trade.", "Nada.")
        tree = self.tree()
        for iid, forms, keywords in (("g1", {"traffic": "smuggling"}, {}),
                                     ("g2", {}, {"smuggling": "trade"})):
            with self.subTest(iid=iid):
                english, _, _ = topic_graph.scan_english_files([self.english])
                english.forms = forms
                english.keywords = keywords
                tree.english = english
                row = L.Row("en-drop", iid, "", "smuggling", "", "note", 1, self.map)
                manifest = L.Manifest([row])
                L.check_views(tree, manifest)
                self.assertEqual(L.needed(manifest), {(self.map, 1)})

    def test_the_log_names_each_deleted_row(self) -> None:
        log = os.path.join(self.root, "deleted.tsv")
        row = L.Row("link", "g1", "Greeting 1", "Vas", "", "")
        L.write_pruned(log, "core", [L.Pruned(row, "stale")])
        L.write_pruned(log, "core", [L.Pruned(row, "stale")])
        with open(log, encoding="utf-8") as f:
            lines = f.read().splitlines()
        self.assertEqual(lines[0].split("\t"), list(L.PRUNE_COLUMNS))
        self.assertEqual(lines[1:], ["core\tlink\tg1@Greeting 1\tVas\t\tstale"] * 2)


def cell(name: str, refs: Sequence[str], grid: Sequence[int] = (0, 0),
         inside: bool = True) -> Record:
    """A cell holding one reference to each of `refs`."""
    return {"type": "Cell", "flags": "", "name": name, "region": "",
            "data": {"flags": "IS_INTERIOR" if inside else "", "grid": list(grid)},
            "references": [{"id": ref, "refr_index": sum(map(ord, name)) * 100 + i + 1,
                            "translation": [0.0, 0.0, 0.0]} for i, ref in enumerate(refs)]}


class ReachTest(Fixture):
    """The Spanish owes an English link only where some actor may pass both
    the line's filters and one of the topic's responses' (`english_links`,
    `Actors.may_answer`): a Local the speaker's script lacks, or an
    answerer standing elsewhere, owes nothing; an answerer the records
    cannot pin down keeps the link owed."""

    def setUp(self) -> None:
        super().setUp()
        self.english.append({"type": "Npc", "id": "tr_npc", "flags": "", "race": "Dark Elf",
                             "class": "Agent", "faction": "", "npc_flags": "",
                             "data": {"rank": 0}})

    def local(self, name: str) -> dict[str, object]:
        return {"filter_type": "Local", "function": "VariableCompare", "comparison": "Equal",
                "id": name, "value": {"type": "Integer", "data": 1}}

    def test_a_local_the_speaker_s_script_lacks_owes_no_link(self) -> None:
        """filter.cpp#testFunctionLocal fails a Local the actor's script
        does not declare: npc never offers "smuggling". An en row on the
        line stays in use: the rows read the broader field test."""
        self.answered_by("s1", filters=[self.local("TR_Map")])
        self.greeting("g1", "Smuggling is everywhere.", "Hay trapicheo.")
        self.assertEqual(self.check(), [])
        self.edit_map(lambda r: False, [
            L.Row("en-drop", "g1", "", "smuggling", "", "no Spanish form")])
        self.assertEqual(self.check(), [])
        self.english[0]["script"] = "trScript"
        self.english.append({"type": "Script", "id": "trScript", "flags": "",
                             "text": "Begin trScript\nshort TR_Map\nEnd"})
        self.edit_map(lambda r: False)
        self.assertEqual(self.check(), [("not-carried", "g1", "smuggling", "")])

    def test_a_link_row_no_actor_can_say_with_its_answer_is_unreachable(self) -> None:
        """Intent: rule 1 judges a `link` row by `Side.reaches`, as an owed
        link is judged. Why it exists: TR's "@resina de shalk#" passed,
        though only Anarenen and Tendris Vedran answer the topic and their
        scripts lack the line's `TR_Map` (filter.cpp#matchesStaticFilters).
        Scenario: only a TR_Map answer gives "contrabando"; npc's script
        lacks the local, then declares it."""
        self.answered_by("s1", filters=[self.local("TR_Map")])
        self.greeting("g1", "Go there.", "El @contrabando# está por todas partes.")
        self.edit_map(lambda r: False, [
            L.Row("link", "g1", "", "contrabando", "", "the smuggling")])
        self.assertEqual(self.check(), [("unreachable", "g1", "contrabando", "")])
        self.assertIn(L.NO_REACH, self.messages()[0])
        self.english[0]["script"] = "trScript"
        self.english.append({"type": "Script", "id": "trScript", "flags": "",
                             "text": "Begin trScript\nshort TR_Map\nEnd"})
        self.assertEqual(self.check(), [])

    def test_a_marker_no_actor_reaches_is_dead_not_undeclared(self) -> None:
        """TOOL-0886 (owner, 2026-12-15): a marker the speaker fields allow
        but no actor who says the line can answer links nowhere. Rule 6
        calls it dead; rule 2 asks for no row, which would be unreachable."""
        self.answered_by("s1", filters=[self.local("TR_Map")])
        self.greeting("g1", "Go there.", "El @contrabando# está por todas partes.")
        self.edit_map(lambda r: False)
        self.assertEqual(self.check(), [(L.DEAD, "g1", "contrabando", "contrabando")])
        self.english[0]["script"] = "trScript"
        self.english.append({"type": "Script", "id": "trScript", "flags": "",
                             "text": "Begin trScript\nshort TR_Map\nEnd"})
        self.assertEqual(self.check(), [("undeclared", "g1", "contrabando", "contrabando")])

    def test_a_not_cell_over_the_line_s_cell_is_unreachable_unplaced(self) -> None:
        """Codex's review: with placement left out, a line said in Balmora
        and an answer barring Balmora still meet no actor."""
        not_cell = {"filter_type": "NotCell", "function": "NotCell", "comparison": "Equal",
                    "id": "Balmora", "value": {"type": "Integer", "data": 0}}
        self.answered_by("s1", filters=[not_cell])
        self.greeting("g1", "Go there.", "El @contrabando# está por todas partes.",
                      speaker_cell="Balmora")
        self.edit_map(lambda r: False, [
            L.Row("link", "g1", "", "contrabando", "", "the smuggling")])
        self.assertEqual(self.check(), [("unreachable", "g1", "contrabando", "")])
        self.answered_by("g1", speaker_cell="Caldera")
        self.assertEqual(self.check(), [])

    def test_a_tree_without_the_game_s_scripts_reads_no_reach(self) -> None:
        """A core batch reads the translation's plugins alone, which hold
        only the scripts they change (`Spoken.whole`): its walk keeps the
        field test."""
        self.answered_by("s1", filters=[self.local("TR_Map")])
        self.greeting("g1", "Go there.", "El @contrabando# está por todas partes.")
        row = L.Row("link", "g1", "", "contrabando", "", "the smuggling")
        tree = self.tree()
        self.assertEqual([p.problem for p in L.check_views(tree, L.Manifest([row]))],
                         ["unreachable"])
        tree.reach = False
        self.assertEqual(L.check_views(tree, L.Manifest([row])), [])
        self.assertFalse(L.Spoken([self.plugin], self.aligned).whole)

    def test_a_line_where_no_answerer_stands_owes_no_link(self) -> None:
        """Only tr_npc answers, and it stands in Port Telvannis: no player
        in Sadrith Mora meets it. In the exterior next to the line's, the
        player in Sadrith Mora can talk to it."""
        self.answered_by("s1", speaker_id="tr_npc")
        self.greeting("g1", "Smuggling is everywhere.", "Hay trapicheo.", speaker="",
                      speaker_cell="Sadrith Mora")
        self.english += [cell("Sadrith Mora, Inn", ["npc"]),
                         cell("Port Telvannis, Hall", ["tr_npc"])]
        self.assertEqual(self.check(), [])
        self.english[-1] = cell("Zafirbel Bay", ["tr_npc"], grid=(1, 0), inside=False)
        self.assertEqual(self.check(), [])
        self.english.append(cell("Sadrith Mora", [], grid=(0, 0), inside=False))
        self.assertEqual(self.check(), [("not-carried", "g1", "smuggling", "")])

    def test_both_sides_place_actors_by_the_same_grid(self) -> None:
        """Regression: `load_files_tree` gave the Spanish side the
        references without the exteriors' grid, so an exterior actor lost
        the cells next to his there. Both sides name the neighbour Bay."""
        from tools.tree import align
        from tools.tree.english import files as english_files
        self.greeting("g1", "Smuggling is everywhere.", "Hay trapicheo.")
        self.write_tree()
        en_files = list(english_files([self.en_path]))
        placed = L.Placed([("Port", "tr_npc", False, (5, 5))], {(5, 5): "Port", (5, 6): "Bay"})
        sides: list[topic_collisions.Actors] = []
        original = topic_collisions.Actors.place

        def place(actors: topic_collisions.Actors, placement: L.Placed) -> None:
            sides.append(actors)
            original(actors, placement)
        with patch.object(topic_collisions.Actors, "place", place):
            L.load_files_tree(
                self.aligned, [self.plugin], [self.en_path], en_files,
                align.json_files(topic_graph.spanish_dialogue_files([self.plugin])), None,
                L.GameEnglish(en_files), under=True, placed=placed)
        self.assertEqual(len(sides), 2)
        for actors in sides:
            self.assertEqual(actors.near.get("tr_npc"), {"port", "bay"})
            self.assertEqual(actors.outdoors, {"port", "bay"})

    def test_an_answerer_the_records_cannot_pin_down_keeps_the_link_owed(self) -> None:
        """An actor no reference places, one a script moves or spawns, one
        a levelled list holds, one a result it says makes follow, one a
        generic result it passes moves, and an id with no record may stand
        anywhere: the link stays owed."""
        self.answered_by("s1", speaker_id="tr_npc")
        self.greeting("g1", "Smuggling is everywhere.", "Hay trapicheo.", speaker="",
                      speaker_cell="Sadrith Mora")
        base = list(self.english) + [cell("Sadrith Mora, Inn", ["npc"])]
        placed = cell("Port Telvannis, Hall", ["tr_npc"])
        owed = [("not-carried", "g1", "smuggling", "")]
        follow = topic("follow me", "Topic", info("f1", "Topic", "Lead on.", "",
                                                  "AiFollow player 0 0 0 0",
                                                  speaker_class="Agent"))
        for case, extra in (
                ("unplaced", []),
                ("moved", [placed, {"type": "Script", "id": "q", "flags": "",
                                    "text": '"tr_npc"->PositionCell 0 0 0 0 "Sadrith Mora"'}]),
                ("spawned", [placed, {"type": "Script", "id": "q", "flags": "",
                                      "text": 'PlaceAtPC "tr_npc" 1 128 1'}]),
                ("listed", [placed, {"type": "LeveledCreature", "id": "l", "flags": "",
                                     "creatures": [["tr_npc", 1]]}]),
                ("follows", [placed, *topic("follow me", "Topic", info(
                    "f1", "Topic", "Lead on.", "tr_npc", "AiFollow player 0 0 0 0"))]),
                ("generic", [placed, *follow])):
            self.english = base + extra
            self.assertEqual(self.check(), owed, case)
        self.english = base + [placed]
        self.assertEqual(self.check(), [])
        self.answered_by("s1", speaker_id="ghost")
        self.assertEqual(self.check(), owed, "no record")

    def test_a_mod_twin_reads_its_male_line_s_english_cell(self) -> None:
        """Only Balmora answers "smuggling". g1 speaks in Sadrith Mora, and
        g2 says the same English in Balmora, so the text alone names no
        cell. A mod's twin g1F sits before g1 with g1's predecessor as its
        prev_id, so it reads as no copy (tools/mods/generate.py#Generator.carry):
        only `twins` pairs it. It owes what g1 owes, which is nothing."""
        from tools.tree import align
        from tools.tree.english import files as english_files
        en = "Smuggling is everywhere."
        self.answered_by("s1", speaker_cell="Balmora")
        self.english.extend(topic("Greeting 1", "Greeting",
                                  info("g1", "Greeting", en, "npc",
                                       speaker_cell="Sadrith Mora")))
        self.english.extend(topic("Greeting 2", "Greeting",
                                  info("g2", "Greeting", en, "npc", speaker_cell="Balmora")))
        male = info("g1", "Greeting", "Hay trapicheo, amigo.", "npc",
                    speaker_cell="Sadrith Mora", prev_id="g1F", next_id="")
        twin = dict(male, id="g1F", prev_id="", next_id="g1",
                    text="Hay trapicheo, amiga.")
        self.spanish["Greeting 1"] = topic("Greeting 1", "Greeting", twin, male)
        self.rows.append(("g1", "Greeting 1", en, "id"))
        self.write_tree()
        en_files = list(english_files([self.en_path]))
        tree = L.load_files_tree(
            self.aligned, [self.plugin], [self.en_path], en_files,
            align.json_files(topic_graph.spanish_dialogue_files([self.plugin])), None,
            L.GameEnglish(en_files), {"g1f": "g1"})
        views = {v.line.id: v for v in tree.views if v.line.topic == "Greeting 1"}
        self.assertEqual(views["g1F"].en_ref, views["g1"].en_ref)
        self.assertEqual(L.check_views(tree, L.Manifest([])), [])
        # Neither twin can use an exception for the Balmora response.
        exception = L.Row("en-drop", "g1", "", "smuggling", "", "note")
        problems = L.check_views(tree, L.Manifest([exception]))
        self.assertEqual([(p.problem, p.row) for p in problems], [("stale", exception)])


def topic_graph_info(iid: str, text: str) -> Record:
    """A greeting INFO with no filter: it answers every NPC."""
    return info(iid, "Greeting", text)


class MergedTest(unittest.TestCase):
    def test_parent_and_siblings_keep_their_own_topics(self) -> None:
        from tools.mods import merge

        parent = merge.File("base.esm", [], [{"type": "Dialogue", "id": "work"}])
        remove = merge.File("drop.esp", ["base.esm"], [
            {"type": "Dialogue", "id": "work", "flags": "DELETED"}])
        change = merge.File("edit.esp", ["base.esm"], [
            {"type": "Dialogue", "id": "work", "value": "changed"}])
        orders = [[parent, remove], [parent], [parent, change], [parent, remove, change]]
        for order, state in zip(orders, L.merged(*orders), strict=True):
            self.assertEqual({k: t.record for k, t in state.topics.items()},
                             {k: t.record for k, t in merge.load(order).topics.items()})


class PlacementsTest(unittest.TestCase):
    """`placements` names a cell as the engine shows it
    (worldimp.cpp#World::getCellName) and marks an ordinary interior."""

    def test_actor_filter_keeps_overrides_and_moves_in_both_orders(self) -> None:
        from tools.mods import merge

        def cell(*refs: dict[str, Any]) -> dict[str, Any]:
            return {"type": "Cell", "data": {"grid": [0, 0]}, "references": list(refs)}

        master = merge.File("M.esm", [], [cell(
            {"id": "A", "refr_index": 1}, {"id": "A", "refr_index": 2},
            {"id": " B ", "refr_index": 3}, {"id": "rock", "refr_index": 4})])
        patch_file = merge.File("P.esp", ["M.esm"], [cell(
            {"id": "rock", "mast_index": 1, "refr_index": 1},
            {"deleted": True, "mast_index": 1, "refr_index": 2},
            {"id": "rock", "refr_index": 5, "moved_cell": [1, 0]})])
        a = merge.load([merge.File("en", [], [{"type": "Npc", "id": "a"}])])
        b = merge.load([merge.File("es", [], [{"type": "Creature", "id": "b"}])])
        worlds = [([master], (a, a)), ([master, patch_file], (a, b))]
        expected = [L.placements(files, games) for files, games in worlds]
        self.assertEqual(L.actor_placements(*worlds), expected)
        self.assertEqual(expected[1], L.Placed([("", " B ", False, (0, 0))],
                                               {(0, 0): "", (1, 0): ""}))

    def test_an_unnamed_exterior_falls_back_to_its_region_id_then_the_default(self) -> None:
        from tools.mods import merge

        def cell(name: str, flags: str, grid: list[int], region: str, ref: str
                 ) -> dict[str, object]:
            return {"type": "Cell", "flags": "", "name": name, "region": region,
                    "data": {"flags": flags, "grid": grid},
                    "references": [{"id": ref, "refr_index": 1,
                                    "translation": [0.0, 0.0, 0.0]}]}
        records = [
            {"type": "GameSetting", "id": "sDefaultCellname", "flags": "",
             "value": {"type": "String", "data": "Wilderness"}},
            {"type": "Region", "id": "Named Region", "flags": "", "name": "Ascadian Isles"},
            {"type": "Region", "id": "Bare Region", "flags": "", "name": ""},
            cell("", "", [0, 0], "Named Region", "a"),
            cell("", "", [1, 0], "Bare Region", "b"),
            cell("", "", [2, 0], "", "c"),
            cell("Vivec, Plaza", "IS_INTERIOR | BEHAVES_LIKE_EXTERIOR", [0, 0], "", "d"),
            cell("Vivec, Hall", "IS_INTERIOR", [0, 0], "", "e")]
        files = [merge.File("Morrowind.esm", [], records)]
        found = L.placements(files)
        assert found is not None
        self.world_files_read_a_mod_s_default(records, cell)
        self.assertEqual(sorted(found.refs, key=lambda r: r[1]), [
            ("Ascadian Isles", "a", False, (0, 0)), ("Bare Region", "b", False, (1, 0)),
            ("Wilderness", "c", False, (2, 0)), ("Vivec, Plaza", "d", False, None),
            ("Vivec, Hall", "e", True, None)])
        self.assertEqual(found.exteriors, {(0, 0): "Ascadian Isles", (1, 0): "Bare Region",
                                           (2, 0): "Wilderness"})

        english = merge.load([merge.File("en.esm", [], [{"type": "Npc", "id": " A "}])])
        spanish = merge.load([merge.File("es.esm", [], [{"type": "Creature", "id": "D"}])])
        actors = L.placements(files, (english, spanish))
        assert actors is not None
        self.assertEqual(actors.exteriors, found.exteriors)
        self.assertCountEqual(actors.refs, [ref for ref in found.refs if ref[1] in ("a", "d")])

    def world_files_read_a_mod_s_default(self, records: list[dict[str, object]],
                                         cell: Callable[..., dict[str, object]]) -> None:
        """A pinned mod that renames `sDefaultCellname` renames the cells
        with no usable region (`world_files`)."""
        from pathlib import Path
        moved = cell("", "", [3, 0], "", "visitor")
        moved["references"] = [{"id": "visitor", "refr_index": 2, "moved_cell": [1, 0],
                                "translation": [1, 2, 3], "rotation": [0, 0, 0]}]
        mod = [{"type": "Header", "masters": [["Morrowind.esm", 1]]}, moved,
               {"type": "GameSetting", "id": "sDefaultCellname", "flags": "",
                "value": {"type": "String", "data": "Wastes"}}]
        item = SimpleNamespace(id="ed", masters=["Morrowind.esm"], mod="ed.esp")
        layout = SimpleNamespace(ancestry=lambda layer: [item], english=lambda m: m)
        def dumped(_layout: object, _id: str, _path: str, _sha: str,
                   kinds: tuple[str, ...]) -> list[dict[str, object]]:
            return [r for r in mod if r["type"] in kinds]
        from tools.mods import merge
        with patch.object(L, "layout_tree", lambda: layout), \
                patch.object(L, "master_files",
                             lambda paths: [merge.File("Morrowind.esm", [], records)
                                            for _path in paths]), \
                patch("tools.mods.source.located",
                      lambda _l, _i: (SimpleNamespace(file="ed.esp", sha256=""), Path("ed.esp"))), \
                patch("tools.mods.source.dumped", dumped):
            found = L.placements(L.world_files("ed"))
            # Two worlds of one check read each file once (`held`).
            reads: list[str] = []
            def counted(*args: Any) -> list[dict[str, object]]:
                reads.append(args[1])
                return dumped(*args)
            held: dict[str, merge.File] = {}
            with patch("tools.mods.source.dumped", counted):
                first = L.world_files("ed", held=held, locations={"ed": (Path("ed.esp"), "")})
                again = L.world_files("ed", [item], held)
            self.assertEqual(reads, ["ed"])
            self.assertEqual([id(f) for f in first], [id(f) for f in again])
        assert found is not None
        self.assertIn(("Wastes", "c", False, (2, 0)), found.refs)
        self.assertEqual([r for r in found.refs if r[1] == "visitor"],
                         [("Bare Region", "visitor", False, (1, 0))])


class SpeaksTest(unittest.TestCase):
    """`descendants` loads every game below a layer whose mod can change who
    says or answers a line, not only one with dialogue of its own: an NPC
    alone can be the first to pass an inherited greeting's filters."""

    PINS = {"arrows": ["Npc:aradraen", "Weapon:arrow"], "texture": ["Static:rock"],
            "talk": ["Dialogue:rumors"], "weather": ["Region:ascadian isles region"]}

    def test_a_mod_with_an_npc_alone_is_a_game_below(self) -> None:
        def item(name: str, mod: str | None) -> SimpleNamespace:
            return SimpleNamespace(id=name, mod=mod)
        layers = {"core": item("core", None), **{name: item(name, name + ".esp")
                                                 for name in self.PINS}}
        layout = SimpleNamespace(
            layers=layers,
            ancestry=lambda name: [layers["core"]] + ([layers[name]] if name != "core" else []))
        def pin_of(_layout: object, layer: str) -> SimpleNamespace:
            return SimpleNamespace(records={key: "" for key in self.PINS[layer]})
        with patch.object(L, "layout_tree", lambda: layout), \
                patch("tools.mods.source.pin_of", pin_of):
            # A region's name is an unnamed exterior's cell name, which a
            # speaker cell filter tests (linkmap.py#placements).
            self.assertEqual(L.descendants("core"), ["arrows", "talk", "weather"])
            self.assertFalse(L.speaks("texture"))


class DeadMarkerTest(Fixture):
    """Rule 6 (TOOL-0830): a marker that links in no game showing its text
    is a finding; one a game below links is not."""

    def dead_tree(self, text: str = "Ve a @Vas#.") -> None:
        """Greeting g1 says `text` to the player; only "otro", whom no
        line here names, answers "Vas"."""
        self.greeting("g1", "Go there.", "Ve allí.")
        self.seed()
        self.answered_by("v1", speaker_id="otro")
        self.rewrite("g1", text)

    def test_a_marker_no_speaker_of_its_line_can_answer_is_dead(self) -> None:
        self.dead_tree()
        [problem] = self.run_check()
        self.assertEqual((problem.problem, problem.view.where if problem.view else "",
                          problem.topic, problem.word), (L.DEAD, "g1", "Vas", "Vas"))
        self.assertEqual(problem.marker, L.marker_key("Ve a @Vas#.", 5))
        self.assertEqual(L.dead_identity(problem), (L.DEAD, "g1", "Greeting 1", "@Vas#", "1"))

    def test_a_second_dead_marker_of_one_form_has_its_own_identity(self) -> None:
        """A baseline holding the first must still see a second added."""
        self.dead_tree("Ve a @Vas# y vuelve de @Vas#.")
        self.assertEqual(sorted(L.dead_identity(p)[4] for p in self.run_check()), ["1", "2"])

    def test_a_marker_its_speaker_answers_is_live(self) -> None:
        self.greeting("g1", "Go there.", "Ve allí.")
        self.seed()
        self.rewrite("g1", "Ve a @Vas#.")
        self.assertEqual([p.problem for p in self.run_check()], ["undeclared"])

    def test_a_declared_dead_marker_is_rule_1_s_alone(self) -> None:
        self.dead_tree()
        self.edit_map(lambda r: True, [L.Row("link", "g1", "", "Vas", "", "the ruin")])
        self.assertEqual([p.problem for p in self.run_check()], ["unreachable"])

    def test_a_marker_naming_no_topic_is_a_conditional_target(self) -> None:
        """DEC-0814: a child layer's topic shows plain where the child is
        absent; the marker-resolution gate judges that marker."""
        self.dead_tree("Ve a @Narsis#.")
        self.assertEqual(self.run_check(), [])

    def test_a_line_no_modelled_actor_says_is_unjudged(self) -> None:
        self.dead_tree()
        self.answered_by("g1", speaker_faction="T_Sky_ImperialCult")
        self.assertEqual(self.run_check(), [])

    def test_a_marker_dead_here_but_live_in_a_game_below_passes(self) -> None:
        """Intent: judge a marker in every game that shows its text.
        Why it exists: owner ruling of 2026-12-12; 27 core markers, such as
        "@maestra Dratha#", are dead in core's game and live in PfP's.
        Scenario: the game below records the marker's key live."""
        self.dead_tree()
        self.write_tree()
        tree = L.load_tree(self.aligned, [self.plugin], [self.en_path], None)
        manifest = L.Manifest(L.read_map(self.map))
        problems = L.check_views(tree, manifest)
        [dead] = [p for p in problems if p.problem == L.DEAD]
        live_below = L.Below(markers={dead.marker})
        with patch.object(L, "needed_below", lambda layer: {"pfp": live_below}):
            self.assertEqual(L.layer_findings("core", problems, manifest), [])
        # A game below that does not show the text, or shows it dead, saves
        # nothing.
        with patch.object(L, "needed_below", lambda layer: {"pfp": L.Below()}):
            self.assertEqual(L.layer_findings("core", problems, manifest), [dead])

    def test_a_marker_a_row_of_another_game_declares_is_that_game_s(self) -> None:
        """Intent: a marker that links only in a game with another layer
        shows plain here, and that game's row judges it.
        Why it exists: owner, 2026-12-15: PfP's lines carry Tamriel
        Rebuilt markers, live only with TR loaded, under rows that hold
        only in the game with PfP (TOOL-0885).
        Scenario: the dead marker of g1 under a row `+pfp:g1` elsewhere."""
        self.dead_tree()
        self.write_tree()
        tree = L.load_tree(self.aligned, [self.plugin], [self.en_path], None)
        # A row's dialogue scopes it, as `Manifest.for_line` scopes it
        # (Codex's review of 8ff83249): an empty one holds on every line.
        for elsewhere, found in (({("g1", "", "vas")}, []),
                                 ({("g1", "greeting 1", "vas")}, []),
                                 ({("g1", "otro", "vas")}, [L.DEAD]),
                                 ({("g2", "", "vas")}, [L.DEAD])):
            with self.subTest(elsewhere=elsewhere):
                manifest = L.Manifest(L.read_map(self.map))
                manifest.elsewhere = elsewhere
                self.assertEqual([p.problem for p in L.check_views(tree, manifest)], found)

    def test_a_game_records_its_live_markers_for_the_game_above(self) -> None:
        self.greeting("g1", "Go there.", "Ve a @Vas#.")
        self.seed()
        self.write_tree()
        manifest = L.Manifest(L.read_map(self.map))
        L.check_views(L.load_tree(self.aligned, [self.plugin], [self.en_path], None),
                      manifest)
        self.assertEqual(L.below_of(manifest).markers, {L.marker_key("Ve a @Vas#.", 5)})

    def test_another_line_with_the_same_text_that_links_keeps_the_marker(self) -> None:
        """A key names a text, so a mod that moves a line keeps its verdict."""
        self.dead_tree()
        self.greeting("g2", "Go there.", "Ve a @Vas#.", speaker="otro")
        self.english.append({"type": "Npc", "id": "otro", "flags": "", "race": "Dark Elf",
                             "class": "Agent", "faction": "", "npc_flags": "",
                             "data": {"rank": 0}})
        self.assertNotIn(L.DEAD, [p.problem for p in self.run_check()])

    def test_an_unjudged_line_with_the_same_text_saves_no_other_line(self) -> None:
        """Codex's review: a copy no modelled actor says proves no link here,
        but a game above still keeps the marker by it."""
        self.dead_tree()
        self.greeting("g2", "Go there.", "Ve a @Vas#.", speaker="",
                      speaker_faction="T_Sky_ImperialCult")
        self.write_tree()
        manifest = L.Manifest(L.read_map(self.map))
        problems = L.check_views(L.load_tree(self.aligned, [self.plugin], [self.en_path], None),
                                 manifest)
        [dead] = [p for p in problems if p.problem == L.DEAD]
        self.assertEqual(dead.view.where if dead.view else "", "g1")
        self.assertIn(dead.marker, L.below_of(manifest).markers)

    def test_a_mod_layer_owns_only_the_texts_it_writes(self) -> None:
        strings = [{"type": "DialogueInfo", "field": "text", "id": "A", "status": "own"},
                   {"type": "DialogueInfo", "field": "text", "id": "B", "status": "core"},
                   {"type": "DialogueInfo", "field": "script_text:literal", "id": "C",
                    "status": "own"}]
        self.assertEqual(L.own_texts(strings), {"a"})


class CountTest(Fixture):
    """Rule M: a line holds as many markers of each declared topic as its
    row's count says (empty for one)."""

    TWICE = "El @contrabando# trae más @contrabando#."

    def counted(self) -> dict[str, str]:
        return {r.id: r.count for r in L.read_map(self.map) if r.topic == "contrabando"}

    def split(self, female: str) -> None:
        """g1 and its sex copy g1f, aligned as one (TOOL-0276), said by
        anyone of their sex: npc and npcf. A named male npc could not say
        the copy (`Tree.reached`)."""
        en = "Smuggling brings smuggling."
        self.english.append({"type": "Npc", "id": "npcf", "flags": "", "race": "Dark Elf",
                             "class": "Agent", "faction": "", "npc_flags": "FEMALE",
                             "data": {"rank": 0}})
        self.english.extend(topic("Greeting 1", "Greeting", info("g1", "Greeting", en, "")))
        male = info("g1", "Greeting", self.TWICE, "", prev_id="", next_id="g1f")
        male["data"] = {"dialogue_type": "Greeting", "speaker_sex": "Male"}
        copy = dict(male, id="g1f", prev_id="g1", next_id="", text=female,
                    data={"dialogue_type": "Greeting", "speaker_sex": "Female"})
        self.spanish["Greeting 1"] = topic("Greeting 1", "Greeting", male, copy)
        self.rows.append(("g1", "Greeting 1", en, "id"))
        self.rows.append(("g1f", "Greeting 1", en, "sex-copy"))

    def test_seed_writes_a_count_above_one(self) -> None:
        self.greeting("g1", "Smuggling brings smuggling.", self.TWICE)
        self.seed()
        self.assertEqual(self.counted(), {"g1": "2"})
        self.assertEqual(self.check(), [])

    def test_a_second_marker_the_row_does_not_count_is_miscounted(self) -> None:
        self.greeting("g1", "Smuggling is bad.", "El @contrabando# es malo.")
        self.seed()
        self.assertEqual(self.counted(), {"g1": ""})
        self.rewrite("g1", self.TWICE)
        self.assertEqual(self.check(), [(L.MISCOUNTED, "g1", "contrabando", "")])
        self.assertIn("2 markers of it; the row link g1 contrabando declares 1",
                      self.messages()[0])
        self.edit_map(lambda r: r.topic != "contrabando",
                      [dataclasses.replace(r, count="2") for r in L.read_map(self.map)
                       if r.topic == "contrabando"])
        self.assertEqual(self.check(), [])

    def test_a_dropped_marker_is_miscounted_and_none_left_is_rule_1_s(self) -> None:
        self.greeting("g1", "Smuggling brings smuggling.", self.TWICE)
        self.seed()
        self.rewrite("g1", "El @contrabando# trae más.")
        self.assertEqual(self.check(), [(L.MISCOUNTED, "g1", "contrabando", "")])
        self.rewrite("g1", "Nada.")
        self.assertEqual(self.check(), [("unreachable", "g1", "contrabando", "")])

    def test_a_line_whose_speakers_never_see_the_topic_link_is_rule_1_s(self) -> None:
        # As post-flip-links counted only displayed links: a topic no
        # speaker of the line answers shows no link to count.
        self.greeting("g1", "Smuggling is bad.", "El @contrabando# es malo.")
        self.seed()
        self.answered_by("s1", speaker_id="otro")
        self.rewrite("g1", self.TWICE)
        found = self.check()
        self.assertNotIn(L.MISCOUNTED, [p[0] for p in found])
        self.assertIn(("unreachable", "g1", "contrabando", ""), found)
        # Its own row still takes the text's count, for a game below that
        # links it; a line reading another's row would not.
        fixes = L.count_fixes(self.tree(), L.Manifest(L.read_map(self.map)), self.map)
        self.assertEqual(fixes.counts, {("es", "g1", "", "contrabando", ""): "2"})

    def test_a_count_is_a_link_row_s_and_at_least_two(self) -> None:
        for bad in ("link\tg1\t\tcontrabando\t1\t", "link\tg1\t\tcontrabando\t0\t",
                    "link\tg1\t\tcontrabando\t02\t", "link\tg1\t\tcontrabando\tx\t",
                    "en-drop\tg1\t\tsmuggling\t2\tnote"):
            with open(self.map, "w", encoding="utf-8") as f:
                f.write("# " + "\t".join(L.COLUMNS) + "\n" + bad + "\n")
            with self.assertRaises(ValueError, msg=bad):
                L.read_map(self.map)

    def test_a_copy_is_held_to_its_sibling_s_count_or_its_own_row(self) -> None:
        self.split(self.TWICE.replace("trae", "lleva"))
        self.seed()
        self.assertEqual(self.counted(), {"g1": "2"})
        self.rewrite("g1f", "El @contrabando# lleva más.")
        self.assertEqual(self.check(), [(L.MISCOUNTED, "g1f", "contrabando", "")])
        # A reseed gives the copy its own row, of one marker.
        self.seed()
        self.assertEqual(self.counted(), {"g1": "2", "g1f": ""})
        self.assertEqual(self.check(), [])

    def test_count_fixes_recount_the_own_row_and_add_a_copy_s(self) -> None:
        self.split("El @contrabando# lleva más.")
        self.greeting("g2", "Smuggling is bad.", "El @contrabando# es malo.")
        self.seed()
        # As before rule M: no counts, and the copy reads its sibling's row.
        self.edit_map(lambda r: r.topic != "contrabando",
                      [dataclasses.replace(r, count="") for r in L.read_map(self.map)
                       if r.topic == "contrabando" and r.id != "g1f"])
        self.rewrite("g2", "@contrabando# y @contrabando# y @contrabando#.")
        manifest = L.Manifest(L.read_map(self.map))
        fixes = L.count_fixes(self.tree(), manifest, self.map)
        self.assertEqual(fixes.counts, {("es", "g1", "", "contrabando", ""): "2",
                                        ("es", "g2", "", "contrabando", ""): "3"})
        # The copy matched the old count, and now differs from the new.
        self.assertEqual([(r.id, r.count) for r in fixes.added], [("g1f", "")])
        self.assertEqual(fixes.clashes, [])
        with patch.object(L, "descendants", lambda layer: []), \
                contextlib.redirect_stderr(io.StringIO()):
            code = L.counts_main("core", False, self.map, self.aligned, [self.plugin],
                                 [self.en_path], None)
        self.assertEqual((code, self.counted()), (0, {"g1": "2", "g1f": "", "g2": "3"}))
        self.assertEqual(self.check(), [])

    def test_a_count_on_a_parent_row_follows_its_moved_text(self) -> None:
        parent = [L.Row(L.LINK, "a", "", "contrabando", "2", "")]
        rows = L.layer_rows(parent, [], {"a": "b"})
        self.assertEqual([(r.id, r.count) for r in rows.parent], [("b", "2")])
        own = [L.Row(L.LINK, "b", "", "contrabando", "3", "")]
        rows = L.layer_rows(parent, own, {"a": "b"})
        self.assertEqual((rows.repeats, [r.count for r in rows.own]), ([], ["3"]))

    def test_the_writer_sees_a_count_above_one(self) -> None:
        rows = [L.Row(L.LINK, "g1f", "", "contrabando", "", ""),
                L.Row(L.LINK, "g1", "", "contrabando", "2", ""),
                L.Row(L.LINK, "g1", "", "Vas", "3", "")]
        self.assertEqual(L.links_object(rows),
                         {"link": ["contrabando", "contrabando", "Vas"], "en": [],
                          "count": {"Vas": 3}})
        self.assertNotIn("count", L.links_object(rows[:1]))


class JournalTest(Fixture):
    """Rule J (G2): a journal entry marks what its English entry links
    (plan D6), held by count; a noted row on the entry is the exception."""

    def entry(self, en: str, es: str, iid: str = "j1", quest: str = "MS_Smuggle") -> None:
        self.english.extend(topic(quest, "Journal", info(iid, "Journal", en)))
        self.spanish[quest] = topic(quest, "Journal", info(iid, "Journal", es))

    def test_journal_only_pairing_keeps_a_topic_alias_by_response_id(self) -> None:
        from tools.links.topics import Registry, Row
        self.english.extend(topic("smugling", "Topic", info("s1", "Topic", "Smuggling is bad.")))
        self.entry("Smugling is bad.", "El @contrabando# es malo.")
        registry = Registry([Row("Morrowind", "Topic", "smuggling", "contrabando", "")])
        tree = L.load_files_tree(self.aligned, [], [self.en_path], [self.english],
                                 self.spanish.values(), registry, forms={}, views=False)
        self.assertIn("smugling", tree.paired("contrabando"))
        self.assertEqual(L.check_journals(tree, L.Manifest([])), [])

    def test_an_entry_marking_what_the_english_links_passes(self) -> None:
        self.entry("Smuggling and more smuggling at Vas.",
                   "@Contrabando# y más @contrabando# en @Vas#. @contrabando#.")
        self.seed()
        found = self.check()
        self.assertEqual(found, [("undeclared", "j1", "contrabando", "")])
        self.assertIn("3 markers of it, 2 English links", self.messages()[0])
        self.rewrite("j1", "@Contrabando# y más @contrabando# en @Vas#.")
        self.assertEqual(self.check(), [])

    def test_a_dropped_marker_is_not_carried_until_a_noted_row_excuses_it(self) -> None:
        self.entry("Smuggling is bad.", "El @contrabando# es malo.")
        self.seed()
        self.assertEqual(self.check(), [])
        self.rewrite("j1", "El trapicheo es malo.")
        self.assertEqual(self.check(), [("not-carried", "j1", "smuggling", "")])
        self.edit_map(lambda r: True, [L.Row("en-drop", "j1", "", "smuggling", "", "")])
        self.assertEqual(self.check(), [("unnoted", "j1", "smuggling", "")])
        self.edit_map(lambda r: r.id != "j1",
                      [L.Row("en-drop", "j1", "", "smuggling", "", "the word goes")])
        self.assertEqual(self.check(), [])
        # Marked again, the row excuses nothing.
        self.rewrite("j1", "El @contrabando# es malo.")
        self.assertEqual([p[0] for p in self.check()], ["stale"])

    def test_a_prefix_link_may_be_marked_or_not(self) -> None:
        # The English links "smuggling" inside "smugglings" (D2 marks the
        # word whole), but owes only a whole word.
        self.entry("Smugglings abound.", "Abundan los contrabandos.")
        self.seed()
        self.assertEqual(self.check(), [])
        self.rewrite("j1", "Abundan los @contrabando#s.")
        self.assertEqual(self.check(), [])

    def test_a_spanish_only_link_takes_a_noted_row_with_the_entry_s_count(self) -> None:
        self.entry("He went away.", "Se fue a @Vas#, a @Vas#.")
        self.seed()
        self.assertEqual(self.check(), [("undeclared", "j1", "Vas", "")])
        self.edit_map(lambda r: True, [L.Row("link", "j1", "", "Vas", "", "the ruin")])
        self.assertEqual(self.check(), [("miscounted", "j1", "Vas", "")])
        self.edit_map(lambda r: r.id != "j1", [L.Row("link", "j1", "", "Vas", "2", "")])
        self.assertEqual(self.check(), [("unnoted", "j1", "Vas", "")])
        self.edit_map(lambda r: r.id != "j1",
                      [L.Row("link", "j1", "", "Vas", "2", "the ruin")])
        self.assertEqual(self.check(), [])

    def test_a_link_row_on_a_marked_topic_holds_as_a_child_s_declaration(self) -> None:
        """G7: a child layer's row declares a parent's marker of the child's
        topic for the parent's phrase-forms gate (DEC-0814), so rule J uses
        it, count held, though the English links the topic as often."""
        self.entry("Vas is near.", "@Vas# está cerca.")
        self.seed()
        self.edit_map(lambda r: True, [L.Row("link", "j1", "", "Vas", "", "")])
        self.assertEqual(self.check(), [])
        self.rewrite("j1", "Vas está cerca.")
        self.assertEqual([p[0] for p in self.check()], ["not-carried", "stale"])

    def test_a_dialogue_wide_row_excuses_no_entry(self) -> None:
        self.entry("Smuggling is bad.", "El trapicheo es malo.")
        self.seed()
        self.edit_map(lambda r: True, [L.Row("en-accident", "*", "", "smuggling", "", "n")])
        self.assertIn(("not-carried", "j1", "smuggling", ""), self.check())

    def test_seed_and_prune_keep_an_entry_s_rows(self) -> None:
        self.entry("Smuggling is bad.", "El trapicheo es malo.")
        self.seed()
        row = L.Row("en-drop", "j1", "", "smuggling", "", "the word goes")
        self.edit_map(lambda r: True, [row])
        self.assertIn(("en-drop", "j1", "smuggling", ""), self.declared(self.seed()))
        with patch.object(L, "descendants", lambda layer: []), \
                contextlib.redirect_stderr(io.StringIO()), \
                contextlib.redirect_stdout(io.StringIO()):
            L.prune_main("core", False, self.map, self.aligned, [self.plugin],
                         [self.en_path], None, None)
        self.assertIn(("en-drop", "j1", "smuggling", ""), self.declared(L.read_map(self.map)))


class DeadBaselineTest(unittest.TestCase):
    """A layer's baseline holds its dead markers by identity
    (`baseline_report`), a draft's and a live layer's alike."""

    def report(self, path: str, found: set[tuple[str, ...]],
               write: bool = False) -> tuple[str, str]:
        from pathlib import Path
        layout = SimpleNamespace(place=lambda _l, _p: Path(path))
        out, err = io.StringIO(), io.StringIO()
        with patch.object(L, "layout_tree", return_value=layout), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            L.baseline_report("tr", found, write)
        return out.getvalue(), err.getvalue()

    def test_the_runner_reads_the_line_as_metrics(self) -> None:
        from tools.checks import runner
        line = ("linkmap: 0 unreachable, 0 undeclared, 0 miscounted, 0 not-carried, 0 unnoted, "
                "0 stale (5 rows) -> x")
        counts, _ok = runner.metrics("linkmap", "", line)
        self.assertNotIn("dead_new", counts)
        counts, ok = runner.metrics("linkmap", "", line
                                    + "\nlinkmap-dead: 0 new, 1 gone (3 dead-marker rows) -> y\n")
        self.assertEqual((counts["dead_new"], counts["dead_gone"], ok), (0, 1, False))

    def test_a_draft_s_old_baseline_line_is_no_metric(self) -> None:
        """Intent: a draft's not-carried rows and lost topics are counts,
        held at 0 by its ratchet as a live layer's gate holds them.
        Why it exists: the draft-only identity baseline went once its
        last row did (TOOL-0835); its metrics would hold nothing."""
        from tools.checks import runner
        counts, _ok = runner.metrics(
            "linkmap-learnable", "",
            "linkmap-learnable: 5 ok, 0 unpaired, 0 lost, 0 dead-addtopic "
            "(5 English-learnable topics) -> x\n"
            "linkmap-baseline: 0 new, 0 gone (0 lost rows) -> y\n")
        self.assertEqual(set(counts), {"ok", "unpaired", "lost", "dead_addtopic"})

    def test_every_layer_holds_its_dead_markers_by_identity(self) -> None:
        """A layer keeps a dead-marker baseline: the rule came in with
        markers no pass has stripped yet (owner, 2026-12-12)."""
        path = os.path.join(tempfile.mkdtemp(), "keep", "links-baseline.tsv")
        a = (L.DEAD, "1", "Greeting 1", "@Vas#", "")
        b = (L.DEAD, "2", "Greeting 1", "@Vas#", "")
        c = (L.DEAD, "3", "Greeting 1", "@Vas#", "")
        self.report(path, {a, b}, write=True)
        out, err = self.report(path, {a, c})
        self.assertIn("linkmap-dead: 1 new, 1 gone (2 dead-marker, 0 with-spoken rows)", err)
        self.assertIn("baseline dead-marker the run no longer reports: 2 Greeting 1 @Vas#", out)
        self.assertIn("new dead-marker outside the baseline: 3 Greeting 1 @Vas#", out)
        # A row of a retired kind is refused, not silently held.
        with open(path, "a", encoding="utf-8") as f:
            f.write("lost\t\t\tamber\t\tnote\n")
        with self.assertRaises(ValueError):
            L.read_baseline(L.Path(path))
        # TOOL-0884: a spoken line's finding in the game with what the
        # layer loads after is held the same way, with its own note.
        w = (L.WITH, "4", "kept", 'maldito "malditos"', "undeclared")
        self.report(path, {a, w}, write=True)
        out, err = self.report(path, {a, w})
        self.assertIn("linkmap-dead: 0 new, 0 gone (1 dead-marker, 1 with-spoken rows)", err)
        with open(path, encoding="utf-8") as f:
            self.assertIn("\t".join(w + (L.BASELINE_NOTES[L.WITH],)), f.read())
        # Recording a run with none left deletes the file.
        self.report(path, set(), write=True)
        self.assertFalse(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
