"""Stage 4 of the topic pairing, and the registry that precedes every stage.

Stage 3 compares `align.info_sig`, which carries `speaker_cell`, and cell
names are translated, so a topic whose entries are filtered per settlement
never matches its English original. Stage 4 compares the same filters minus
the cell name, in record order, inside one master and at equal entry count.
Stage 0 is `topics.tsv` (tools/links/topics.py): what it names is never guessed.
"""
import io
import unittest
from contextlib import redirect_stderr
from typing import Any

from tools.tree import align  # noqa: E402
from tools.links import topics  # noqa: E402

Record = dict[str, Any]


def info(iid: str, text: str = "", cell: str = "", speaker: str = "",
         filters: list[Any] | None = None) -> Record:
    return {"type": "DialogueInfo", "id": iid, "flags": "", "text": text,
            "speaker_id": speaker, "speaker_race": "", "speaker_class": "",
            "speaker_faction": "", "speaker_cell": cell, "player_faction": "",
            "data": {"dialogue_type": "Topic", "speaker_sex": "Any",
                     "disposition": 0, "speaker_rank": -1, "player_rank": -1},
            "filters": filters or [], "script_text": ""}


def dialogue(name: str, *infos: Record) -> list[Record]:
    return [{"type": "Dialogue", "id": name, "flags": "",
             "dialogue_type": "Topic"}, *infos]


# The master each fixture file translates, as a layer.toml would declare it
# (plan/261020-0900/I3); every path a test builds is listed here.
DECLARED: dict[str, str] = {
    "/tree/tmp/en/Morrowind.json": "Morrowind",
    "/tree/tmp/en/Tribunal.json": "Tribunal",
    "/tree/tmp/en/Bloodmoon.json": "Bloodmoon",
    "/tree/src/Espanol - Morrowind/31_Dialogue/a.json": "Morrowind",
    "/tree/src/Espanol - Tribunal/22_Dialogue/b.json": "Tribunal",
    "/tree/src/Espanol - Bloodmoon/24_Dialogue/topics.json": "Bloodmoon",
}


def declared(path: str) -> str:
    return DECLARED[path]


def plugins(english: list[list[Record]], spanish: list[list[Record]],
            master: str = "Bloodmoon") -> tuple[list[Any], list[Any]]:
    """One English master file and one Spanish plugin translating it."""
    return ([(f"/tree/tmp/en/{master}.json", [r for recs in english for r in recs])],
            [(f"/tree/src/Espanol - {master}/24_Dialogue/topics.json",
              [r for recs in spanish for r in recs])])


def registry(*rows: tuple[str, str, str], master: str = "Bloodmoon"
             ) -> topics.Registry:
    """A registry of (topic_en, topic_es, note) rows, all of one master."""
    return topics.Registry([topics.Row(master, "Topic", en, es, note)
                            for en, es, note in rows])


def pair(english: list[list[Record]], spanish: list[list[Record]],
         rows: topics.Registry | None = None,
         failures: list[dict[str, Any]] | None = None) -> dict[str, str]:
    """Run the whole pairing over in-memory plugins; {topic_es: topic_en}."""
    en_files, es_files = plugins(english, spanish)
    _i, en_topics, _t = align.scan(items for _, items in en_files)
    _j, es_topics, _u = align.scan(items for _, items in es_files)
    pairs = align.pair_topics(en_topics, es_topics, failures,
                              align.topic_meta(en_files, declared),
                              align.topic_meta(es_files, declared), rows)
    return {es_topics[n][0]: en_topics[j][0] for n, j in pairs}


def entries(english: list[list[Record]], spanish: list[list[Record]],
            rows: topics.Registry | None = None) -> dict[str, str]:
    """The entry-level fallback: {Spanish entry id: English entry id}."""
    en_files, es_files = plugins(english, spanish)
    _i, en_topics, _t = align.scan(items for _, items in en_files)
    _j, es_topics, _u = align.scan(items for _, items in es_files)
    out, _spare, _paired = align.dialogue_fallback(
        en_topics, es_topics, False, align.topic_meta(en_files, declared),
        align.topic_meta(es_files, declared), rows)
    return out


class StageFourTest(unittest.TestCase):
    def test_translated_cell_names_no_longer_hide_the_pair(self) -> None:
        """nieve/snow: no shared entry id, three cell names translated."""
        english = [dialogue("snow",
                            info("s1", "It won't keep us from our job.", speaker="Falco Galenus"),
                            info("s2", "A gift from the All-Maker.", cell="Skaal Village"),
                            info("s3", "Yeah, snow.", cell="Fort Frostmoth"),
                            info("s4", "No thanks.", cell="Raven Rock"),
                            info("s5", "It's white and wet.", cell="Solstheim"))]
        spanish = [dialogue("nieve",
                            info("x1", "No nos impedira trabajar.", speaker="Falco Galenus"),
                            info("x2", "Un regalo del Creador.", cell="Poblado Skaal"),
                            info("x3", "Si, nieve.", cell="Fuerte Frostmoth"),
                            info("x4", "No, gracias.", cell="Roca del Cuervo"),
                            info("x5", "Es blanca y esta mojada.", cell="Solstheim"))]
        self.assertEqual(pair(english, spanish), {"nieve": "snow"})

    def test_a_different_entry_count_is_never_paired(self) -> None:
        english = [dialogue("snow", info("s1", cell="Skaal Village"),
                            info("s2", cell="Raven Rock"))]
        spanish = [dialogue("nieve", info("x1", cell="Poblado Skaal"))]
        self.assertEqual(pair(english, spanish), {})

    def test_two_topics_of_the_same_shape_are_refused_not_guessed(self) -> None:
        """No proper noun to tell them apart: the owner decides, not the rule."""
        english = [dialogue("Hunter's Game", info("s1", "It is a hunt.", speaker="korst")),
                   dialogue("Hunter's plan", info("s2", "It is a plan.", speaker="korst"))]
        spanish = [dialogue("Juego del Cazador", info("x1", "Es una caza.", speaker="korst")),
                   dialogue("plan del Cazador", info("x2", "Es un plan.", speaker="korst"))]
        failures: list[dict[str, Any]] = []
        self.assertEqual(pair(english, spanish, failures=failures), {})
        self.assertEqual({f["reason"] for f in failures}, {"shape_tied"})
        self.assertEqual({c["topic_en"] for c in failures[0]["candidates"]},
                         {"Hunter's Game", "Hunter's plan"})

    def test_a_shared_proper_noun_breaks_the_tie_and_frees_its_partner(self) -> None:
        """One pair decided by a name; the other falls out by elimination."""
        english = [dialogue("Hrothmund's Barrow",
                            info("s1", "Hrothmund lies to the north.", speaker="korst")),
                   dialogue("recover the amulet",
                            info("s2", "Bring it back to me.", speaker="korst"))]
        spanish = [dialogue("Tumulo de Hrothmund",
                            info("x1", "Hrothmund yace al norte.", speaker="korst")),
                   dialogue("recuperar el amuleto",
                            info("x2", "Traemelo de vuelta.", speaker="korst"))]
        self.assertEqual(pair(english, spanish),
                         {"Tumulo de Hrothmund": "Hrothmund's Barrow",
                          "recuperar el amuleto": "recover the amulet"})

    def test_a_topic_id_two_masters_share_is_claimed_by_record(self) -> None:
        """`Advancement` exists in two masters; the Tribunal one is still free."""
        en_files = [("/tree/tmp/en/Morrowind.json",
                     dialogue("Advancement", info("a1", "You have advanced.", speaker="npc"))),
                    ("/tree/tmp/en/Tribunal.json",
                     dialogue("Advancement", info("a2", "Rank earned.", speaker="Vedam Dren")))]
        es_files = [("/tree/src/Espanol - Morrowind/31_Dialogue/a.json",
                     dialogue("Advancement", info("a1", "Has ascendido.", speaker="npc"))),
                    ("/tree/src/Espanol - Tribunal/22_Dialogue/b.json",
                     dialogue("Avance", info("z1", "Rango ganado.", speaker="Vedam Dren")))]
        _i, en_topics, _t = align.scan(items for _, items in en_files)
        _j, es_topics, _u = align.scan(items for _, items in es_files)
        pairs = align.pair_topics(en_topics, es_topics, None,
                                  align.topic_meta(en_files, declared),
                                  align.topic_meta(es_files, declared))
        named = {es_topics[n][0]: en_topics[j][0] for n, j in pairs}
        self.assertEqual(named, {"Advancement": "Advancement", "Avance": "Advancement"})
        self.assertEqual(len({j for _n, j in pairs}), 2)  # two records, not one

    def test_without_the_meta_nothing_changes(self) -> None:
        english = [dialogue("snow", info("s1", cell="Skaal Village"))]
        spanish = [dialogue("nieve", info("x1", cell="Poblado Skaal"))]
        _i, en_topics, _t = align.scan([recs for recs in english])
        _j, es_topics, _u = align.scan([recs for recs in spanish])
        self.assertEqual(align.pair_topics(en_topics, es_topics), [])


class RegistryStageTest(unittest.TestCase):
    """Stage 0: `topics.tsv` decides before the four stages guess."""

    def coin_flip(self) -> tuple[list[list[Record]], list[list[Record]]]:
        english = [dialogue("Hunter's Game", info("s1", "It is a hunt.", speaker="korst")),
                   dialogue("Hunter's plan", info("s2", "It is a plan.", speaker="korst"))]
        spanish = [dialogue("Juego del Cazador", info("x1", "Es una caza.", speaker="korst")),
                   dialogue("plan del Cazador", info("x2", "Es un plan.", speaker="korst"))]
        return english, spanish

    def test_a_row_settles_the_coin_flip_and_its_partner(self) -> None:
        english, spanish = self.coin_flip()
        named = pair(english, spanish,
                     registry(("Hunter's plan", "Juego del Cazador", "read")))
        self.assertEqual(named, {"Juego del Cazador": "Hunter's plan",
                                 "plan del Cazador": "Hunter's Game"})

    def test_a_row_wins_against_every_stage(self) -> None:
        """Even an identical topic id yields to the row the owner wrote."""
        english = [dialogue("snow", info("s1", "Snow.", speaker="npc")),
                   dialogue("nieve", info("s2", "Nieve.", speaker="npc"))]
        spanish = [dialogue("nieve", info("s1", "Nieve.", speaker="npc"))]
        self.assertEqual(pair(english, spanish,
                              registry(("snow", "nieve", "read"))),
                         {"nieve": "snow"})

    def test_a_row_with_no_english_keeps_the_topic_out_of_the_stages(self) -> None:
        """A Spanish-only topic is not guessed into the free English one."""
        english = [dialogue("snow", info("s1", "Snow.", speaker="npc"))]
        spanish = [dialogue("nieve", info("x1", "Nieve.", speaker="npc"))]
        self.assertEqual(pair(english, spanish), {"nieve": "snow"})
        self.assertEqual(pair(english, spanish,
                              registry(("", "nieve", "Spanish-only"))), {})

    def test_a_row_with_no_spanish_reserves_the_english_topic(self) -> None:
        """An English topic the translation dropped is claimed by nobody."""
        english = [dialogue("snow", info("s1", "Snow.", cell="Skaal Village"))]
        spanish = [dialogue("nieve", info("x1", "Nieve.", cell="Poblado Skaal"))]
        self.assertEqual(pair(english, spanish), {"nieve": "snow"})
        self.assertEqual(pair(english, spanish,
                              registry(("snow", "", "dropped"))), {})

    def test_a_row_naming_a_missing_topic_is_reported_stale(self) -> None:
        english, spanish = self.coin_flip()
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            named = pair(english, spanish,
                         registry(("Hunter's plan", "no existe", "x"),
                                  ("tampoco existe", "Juego del Cazador", "y")))
        self.assertEqual(named, {})
        self.assertIn("no Spanish Topic 'no existe'", stderr.getvalue())
        self.assertIn("no English Topic 'tampoco existe'", stderr.getvalue())

    def test_a_row_resolves_inside_its_own_master(self) -> None:
        """`Advancement` is a topic in three masters; the row means one of them.

        Taking the Morrowind record for a Tribunal row would also take it
        away from the Spanish topic whose entries the fallback places
        through it.
        """
        en_files = [("/tree/tmp/en/Morrowind.json",
                     dialogue("Advancement", info("m1", "Big topic.", speaker="npc"),
                              info("m2", "Second line.", speaker="npc"))),
                    ("/tree/tmp/en/Tribunal.json",
                     dialogue("Advancement", info("t1", "Rank earned.", speaker="Vedam Dren")))]
        es_files = [("/tree/src/Espanol - Morrowind/31_Dialogue/a.json",
                     dialogue("Ascenso", info("z1", "Tema grande.", speaker="npc"),
                              info("z2", "Segunda linea.", speaker="npc"))),
                    ("/tree/src/Espanol - Tribunal/22_Dialogue/b.json",
                     dialogue("Avance", info("y1", "Rango ganado.", speaker="Vedam Dren")))]
        _i, en_topics, _t = align.scan(items for _, items in en_files)
        _j, es_topics, _u = align.scan(items for _, items in es_files)
        pairs = align.pair_topics(en_topics, es_topics, None,
                                  align.topic_meta(en_files, declared),
                                  align.topic_meta(es_files, declared),
                                  registry(("Advancement", "Avance", "read"),
                                           master="Tribunal"))
        named = {(es_topics[n][0], align.topic_meta(en_files, declared)[j][0])
                 for n, j in pairs}
        self.assertIn(("Avance", "Tribunal"), named)
        self.assertIn(("Ascenso", "Morrowind"), named)

    def test_a_row_whose_english_lives_in_another_master_is_stale(self) -> None:
        en_files = [("/tree/tmp/en/Morrowind.json",
                     dialogue("Advancement", info("m1", "Big topic.", speaker="npc")))]
        es_files = [("/tree/src/Espanol - Tribunal/22_Dialogue/b.json",
                     dialogue("Avance", info("y1", "Rango ganado.", speaker="otro")))]
        _i, en_topics, _t = align.scan(items for _, items in en_files)
        _j, es_topics, _u = align.scan(items for _, items in es_files)
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            pairs = align.pair_topics(en_topics, es_topics, None,
                                      align.topic_meta(en_files, declared),
                                      align.topic_meta(es_files, declared),
                                      registry(("Advancement", "Avance", "read"),
                                               master="Tribunal"))
        self.assertEqual(pairs, [])
        self.assertIn("no English Topic 'Advancement' in Tribunal", stderr.getvalue())
        self.assertIn("it exists in Morrowind", stderr.getvalue())

    def test_an_ambiguous_id_is_skipped_not_called_stale(self) -> None:
        """A caller with no master (topic_collisions) cannot resolve the row."""
        english = [dialogue("Advancement", info("m1", "One.", speaker="npc")),
                   dialogue("Advancement", info("m2", "Two.", speaker="otro"))]
        spanish = [dialogue("Avance", info("y1", "Uno.", speaker="tercero"))]
        _i, en_topics, _t = align.scan([[r for recs in english for r in recs]])
        _j, es_topics, _u = align.scan([[r for recs in spanish for r in recs]])
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            pairs = align.pair_topics(
                en_topics, es_topics, None,
                registry=registry(("Advancement", "Avance", "read")))
        self.assertEqual(pairs, [])
        self.assertEqual(stderr.getvalue(), "")

    def test_two_records_of_one_master_share_an_id_and_the_stages_decide(self) -> None:
        """The plugin named both `Empire` and `the Empire` "Imperio".

        Neither row can say which record it means, so stage 0 steps aside
        instead of pairing the first row with the first record.
        """
        english = [dialogue("Empire", info("s1", "The Empire rules.", speaker="npc")),
                   dialogue("the Empire", info("s2", "Long live it.", speaker="otro"))]
        spanish = [dialogue("Imperio", info("s1", "El Imperio manda.", speaker="npc")),
                   dialogue("Imperio", info("s2", "Viva.", speaker="otro"))]
        rows = topics.Registry([topics.Row("Bloodmoon", "Topic", "Empire", "Imperio", ""),
                                topics.Row("Bloodmoon", "Topic", "the Empire", "Imperio", "")])
        en_files, es_files = plugins(english, spanish)
        _i, en_topics, _t = align.scan(items for _, items in en_files)
        _j, es_topics, _u = align.scan(items for _, items in es_files)
        pairs = align.pair_topics(en_topics, es_topics, None,
                                  align.topic_meta(en_files, declared),
                                  align.topic_meta(es_files, declared), rows)
        self.assertEqual({(es_topics[n][0], en_topics[j][0]) for n, j in pairs},
                         {("Imperio", "Empire"), ("Imperio", "the Empire")})

    def test_a_row_of_another_kind_never_steers_the_pairing(self) -> None:
        """Journal ids are identical in both languages; a row only records one."""
        english = [dialogue("snow", info("s1", "Snow.", speaker="npc"))]
        spanish = [dialogue("nieve", info("x1", "Nieve.", speaker="npc"))]
        rows = topics.Registry([topics.Row("Bloodmoon", "Journal", "", "nieve", "n/a")])
        self.assertEqual(pair(english, spanish, rows), {"nieve": "snow"})

    def test_an_overridden_topic_places_the_entries_it_rewrote(self) -> None:
        """Avance holds 2 of Advancement's 4 entries; both sides keep the rest.

        The two entries whose ids survived are matched by id and never reach
        the fallback; the two rewritten ones are placed by their
        cell-insensitive shape against what is left on the English side.
        """
        english = [dialogue("Advancement",
                            info("kept1", "Kept one.", speaker="Vedam Dren"),
                            info("kept2", "Kept two.", cell="Mournhold"),
                            info("en1", "Rank earned.", speaker="Vedam Dren",
                                 filters=[{"index": 0, "id": "TR_rank"}]),
                            info("en2", "Come back later.", cell="Mournhold",
                                 filters=[{"index": 0, "id": "TR_wait"}]))]
        spanish = [dialogue("Avance",
                            info("es1", "Rango ganado.", speaker="Vedam Dren",
                                 filters=[{"index": 0, "id": "TR_rank"}]),
                            info("es2", "Vuelve mas tarde.", cell="Ciudad Real",
                                 filters=[{"index": 0, "id": "TR_wait"}]))]
        self.assertEqual(entries(english, spanish,
                                 registry(("Advancement", "Avance", "read"))),
                         {"es1": "en1", "es2": "en2"})

    def test_an_ambiguous_leftover_group_is_left_unmatched(self) -> None:
        """Two Spanish entries of one shape against one English: no guess."""
        english = [dialogue("Advancement",
                            info("en1", "Rank earned.", cell="Mournhold"))]
        spanish = [dialogue("Avance",
                            info("es1", "Rango ganado.", cell="Ciudad Real"),
                            info("es2", "Rango ganado otra vez.", cell="Ciudad Real"))]
        self.assertEqual(entries(english, spanish,
                                 registry(("Advancement", "Avance", "read"))), {})


if __name__ == "__main__":
    unittest.main()
