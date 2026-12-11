"""Same-speaker twin drift: which groups count and which are deliberate."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.checks import twin_drift  # noqa: E402
from tools.tree import align  # noqa: E402

HEADER = "type\tid\tfield\ten\tes\tmatch\ttopic\tlayer\tscope\ten_sources\tes_sources\n"


def row(iid: str, en: str, es: str, topic: str = "t") -> str:
    return f"DialogueInfo\t{iid}\ttext\t{en}\t{es}\tid\t{topic}\tcore\tcore\t\t\n"


class TwinDriftTests(unittest.TestCase):
    def groups(self, rows: list[str], who: dict[str, str]) -> list[twin_drift.Group]:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + "".join(rows))
        self.addCleanup(os.unlink, f.name)
        return twin_drift.groups(f.name, who, {"hello", "hit"})

    def test_one_speaker_two_wordings_is_one_group(self) -> None:
        found = self.groups([
            row("1", "Very well. Carry on.", "Muy bien. Continúa."),
            row("2", "Very well. Carry on.", "De acuerdo. Continúa."),
            row("3", "Very well. Carry on.", "Muy bien. Continúa."),
        ], {"1": "synnolian", "2": "synnolian", "3": "synnolian"})
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][2]["Muy bien. Continúa."], ["1", "3"])

    def test_english_that_differs_only_in_spacing_is_one_line(self) -> None:
        """Regression: vanilla's double spaces after a period hid three
        drifting copies from the check until Patch for Purists
        normalized the English (Sigvatr, Taren Andoren, Torasa Aram)."""
        found = self.groups([
            row("1", "Never!  Besides, Gustav got it.", "¡Nunca! Además, Gustav se lo buscó."),
            row("2", "Never! Besides, Gustav got it.", "¡Jamás! Además, Gustav se lo buscó."),
        ], {"1": "sigvatr", "2": "sigvatr"})
        self.assertEqual([(g[1], sorted(g[2])) for g in found], [(
            "Never! Besides, Gustav got it.",
            ["¡Jamás! Además, Gustav se lo buscó.", "¡Nunca! Además, Gustav se lo buscó."])])

    def test_different_speakers_and_unfiltered_lines_do_not_count(self) -> None:
        found = self.groups([
            row("1", "Very well. Carry on.", "Muy bien. Continúa."),
            row("2", "Very well. Carry on.", "De acuerdo. Continúa."),
            row("3", "Very well. Carry on.", "Adelante."),
        ], {"1": "a", "2": "b", "3": ""})
        self.assertEqual(found, [])

    def test_only_written_sounds_are_barks(self) -> None:
        """DEC-0331: a subtitle follows its own clip's sound; DEC-0538(3): a
        stage direction takes one form; a word reads the same in each copy."""
        for sound in ("Hmph!", "Humph.", "Oomph!", "Ungh!", "Arrgh!", "AAAIIEE.", "Hmm.",
                      "Ummm..."):
            with self.subTest(sound=sound):
                self.assertTrue(twin_drift.is_bark(sound, True))
                self.assertFalse(twin_drift.is_bark(sound, False))
        for line in ("Groan.", "Cough", "Yell.", "Sigh.", "Fool!", "Go away.", "Right.",
                     "Fresh game.", "Hey!", "Ummm... pudding!"):
            with self.subTest(line=line):
                self.assertFalse(twin_drift.is_bark(line, True))
        found = self.groups([
            row("1", "Groan.", "Gemido.", "Hit"),
            row("2", "Groan.", "¡Ugh!", "Hit"),
        ], {"1": "x", "2": "x"})
        self.assertEqual([g[1] for g in found], ["Groan."])

    def test_barks_and_gender_variants_are_deliberate(self) -> None:
        found = self.groups([
            row("1", "Hmph!", "¡Bah!", "Hit"),
            row("2", "Hmph!", "¡Hmph!", "Hello"),
            row("3", "You look tired, friend.", "Pareces cansado, amigo."),
            row("4", "You look tired, friend.", "Pareces cansada, amiga."),
        ], {"1": "x", "2": "x", "3": "x", "4": "x"})
        self.assertEqual(found, [])

    def test_short_answer_outside_a_voice_topic_counts(self) -> None:
        found = self.groups([
            row("1", "Very well.", "Muy bien."),
            row("2", "Very well.", "De acuerdo."),
        ], {"1": "x", "2": "x"})
        self.assertEqual(len(found), 1)

    def test_short_line_said_in_a_voice_and_a_spoken_topic_counts(self) -> None:
        found = self.groups([
            row("1", "Very well.", "Muy bien.", "Hello"),
            row("2", "Very well.", "De acuerdo."),
        ], {"1": "x", "2": "x"})
        self.assertEqual(len(found), 1)

    def test_tu_against_usted_is_not_a_gender_variant(self) -> None:
        found = self.groups([
            row("1", "Very well. Carry on.", "Muy bien. Continúa."),
            row("2", "Very well. Carry on.", "Muy bien. Continúe."),
        ], {"1": "x", "2": "x"})
        self.assertEqual(len(found), 1)

    def test_accent_slips_count(self) -> None:
        found = self.groups([
            row("1", "Where is it?", "¿Dónde está?"),
            row("2", "Where is it?", "¿Donde está?"),
        ], {"1": "x", "2": "x"})
        self.assertEqual(len(found), 1)


class SpeakerlessTests(unittest.TestCase):
    """Lines with no speaker id group by topic and English; Voice topics
    are counted apart."""

    def found(self, rows: list[str], faction: dict[str, str] | None = None
              ) -> tuple[list[twin_drift.Group], list[twin_drift.Group]]:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + "".join(rows))
        self.addCleanup(os.unlink, f.name)
        return twin_drift.speakerless_groups(f.name, {"9": "someone"}, {"hello"}, faction)

    def test_a_spoken_topic_group_counts_and_a_voice_one_is_apart(self) -> None:
        said, voiced = self.found([
            row("1", "What's your question?", "¿Qué quieres preguntar?", "Greeting 9"),
            row("2", "What's your question?", "¿Qué querías preguntar?", "Greeting 9"),
            row("3", "What do you want, then?", "¿Y qué quieres?", "Hello"),
            row("4", "What do you want, then?", "¿Qué deseas, entonces?", "Hello"),
        ])
        self.assertEqual([(g[0], g[1]) for g in said], [("Greeting 9", "What's your question?")])
        self.assertEqual([(g[0], g[1]) for g in voiced], [("Hello", "What do you want, then?")])

    def test_other_topics_and_speaker_lines_do_not_join(self) -> None:
        said, voiced = self.found([
            row("1", "What's your question?", "¿Qué quieres preguntar?", "Greeting 9"),
            row("2", "What's your question?", "¿Qué querías preguntar?", "Greeting 5"),
            row("9", "What's your question?", "¿Cuál es tu pregunta?", "Greeting 9"),
        ])
        self.assertEqual((said, voiced), ([], []))

    def test_the_article_before_faction_agrees_across_factions(self) -> None:
        guild_legion = {"1": "mages guild", "2": "imperial legion",
                        "3": "fighters guild", "4": "redoran"}
        said, _ = self.found([
            row("1", "You're not a member of the %faction.", "No eres miembro del %faction.", "r"),
            row("2", "You're not a member of the %faction.", "No eres miembro de la %faction.", "r"),
            row("3", "Go to the %faction.", "Ve al %Faction.", "r"),
            row("4", "Go to the %faction.", "Ve a la %Faction.", "r"),
        ], guild_legion)
        self.assertEqual(said, [])
        said, _ = self.found([
            row("1", "Pity. Not of the %faction.", "¡Qué lástima! No eres del %faction.", "r"),
            row("2", "Pity. Not of the %faction.", "Qué lástima. No eres de la %faction.", "r"),
        ], guild_legion)
        self.assertEqual(len(said), 1)
        # A preposition dropped is not agreement.
        said, _ = self.found([
            row("1", "Not of the %faction.", "No eres del %faction.", "r"),
            row("2", "Not of the %faction.", "No eres %faction.", "r"),
        ], guild_legion)
        self.assertEqual(len(said), 1)

    def test_the_article_before_faction_must_agree_within_one_faction(self) -> None:
        for faction in ({"1": "imperial legion", "2": "imperial legion"},
                        {"1": "mages guild", "2": ""},
                        {}):
            for a, b in (("No eres miembro del %faction.", "No eres miembro de la %faction."),
                         ("Habla con el %Faction.", "Habla con la %Faction.")):
                with self.subTest(faction=faction, a=a):
                    said, _ = self.found([
                        row("1", "You're not a member of the %faction.", a, "r"),
                        row("2", "You're not a member of the %faction.", b, "r"),
                    ], faction)
                    self.assertEqual(len(said), 1)

    def test_factions_are_read_from_the_speaker_faction_filter(self) -> None:
        info = {"type": "DialogueInfo", "flags": "", "speaker_id": "",
                "text": "x", "filters": []}
        records = [dict(info, id="1", speaker_faction="Mages Guild"),
                   dict(info, id="2", speaker_faction="Imperial Legion"),
                   dict(info, id="3", speaker_faction="Imperial Legion"),
                   dict(info, id="4", speaker_faction="")]
        rows = [row("1", "Members of the %Faction only.", "Solo para miembros del %Faction.", "r"),
                row("2", "Members of the %Faction only.", "Solo para miembros de la %Faction.", "r"),
                row("3", "Members of the %Faction only.", "Solo para miembros de la %Faction.", "r")]
        with tempfile.TemporaryDirectory() as tmp:
            plugin = os.path.join(tmp, "Plugin")
            os.makedirs(os.path.join(plugin, "31_Dialogue"))
            with open(os.path.join(plugin, "31_Dialogue", "0001_r.json"), "w",
                      encoding="utf-8") as f:
                json.dump(records, f)
            faction = twin_drift.factions(list(align.src_files([plugin])))
        self.assertEqual(faction, {"1": "mages guild", "2": "imperial legion",
                                   "3": "imperial legion", "4": ""})
        said, _ = self.found(rows, faction)
        self.assertEqual(said, [])
        # The Legion copy that says "del" disagrees with the other Legion copy.
        said, _ = self.found(rows[:2] + [row("3", "Members of the %Faction only.",
                                             "Solo para miembros del %Faction.", "r")],
                             faction)
        self.assertEqual(len(said), 1)


class PlayerSexTwinTests(unittest.TestCase):
    """A female twin of a line split by player sex (DECISIONS 388) is grouped
    apart: compared with the other female twins, never with male lines."""

    EN = "Welcome, sir."

    def groups(self, rows: list[str], who: dict[str, str]) -> list[twin_drift.Group]:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + "".join(rows))
        self.addCleanup(os.unlink, f.name)
        return twin_drift.groups(f.name, who, set())

    @staticmethod
    def twin(iid: str, es: str) -> str:
        return row(iid, PlayerSexTwinTests.EN, es).replace("\tid\t", "\tplayer-sex-copy\t")

    def test_a_twin_may_differ_from_its_male_line(self) -> None:
        found = self.groups([row("1", self.EN, "Bienvenido, señor."),
                             self.twin("1F", "Bienvenida, señora."),
                             row("2", self.EN, "Bienvenido, señor.")],
                            {"1": "x", "1f": "x", "2": "x"})
        self.assertEqual(found, [])

    def test_two_twins_of_one_english_must_agree(self) -> None:
        found = self.groups([row("1", self.EN, "Bienvenido, señor."),
                             self.twin("1F", "Bienvenida, señora."),
                             row("2", self.EN, "Bienvenido, señor."),
                             self.twin("2F", "Te doy la bienvenida, señora.")],
                            {"1": "x", "1f": "x", "2": "x", "2f": "x"})
        self.assertEqual([(g[0], sorted(g[2])) for g in found],
                         [("x [PcSex 1]", ["Bienvenida, señora.", "Te doy la bienvenida, señora."])])

    def test_twins_compare_the_shown_text_not_the_markers(self) -> None:
        # A Topic twin links "forastero" through "@forastera#"; the Voice twin
        # of the same speaker and English may carry no marker (TOOLING 238),
        # and the player reads both as "forastera" (Tharsten Heart-Fang's
        # 1929830229122142844F and 12109247951228018206F).
        en = "I was trying to explain, outlander, that you have much to make up for."
        twin = lambda iid, es, topic: row(iid, en, es, topic).replace(  # noqa: E731
            "\tid\t", "\tplayer-sex-copy\t")
        who = {"1": "x", "1f": "x", "2": "x", "2f": "x"}
        rows = [row("1", en, "Intentaba explicarte, forastero, que tienes mucho.", "Greeting 1"),
                twin("1F", "Intentaba explicarte, @forastera#, que tienes mucho.", "Greeting 1"),
                row("2", en, "Intentaba explicarte, forastero, que tienes mucho.", "Hello")]
        found = twin_drift.groups(self.aligned(rows + [twin(
            "2F", "Intentaba explicarte, forastera, que tienes mucho.", "Hello")]), who, {"hello"})
        self.assertEqual(found, [])
        # A shown text that differs still drifts, marker or not.
        found = twin_drift.groups(self.aligned(rows + [twin(
            "2F", "Intentaba explicarte, extranjera, que tienes mucho.", "Hello")]), who, {"hello"})
        self.assertEqual([(g[0], sorted(g[2])) for g in found],
                         [("x [PcSex 1]", ["Intentaba explicarte, extranjera, que tienes mucho.",
                                           "Intentaba explicarte, forastera, que tienes mucho."])])

    def aligned(self, rows: list[str]) -> str:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + "".join(rows))
        self.addCleanup(os.unlink, f.name)
        return f.name

    def test_the_aligned_lines_give_each_line_its_english_and_the_twins(self) -> None:
        english, twins, texts = twin_drift.aligned_lines(self.aligned([
            row("1", "Rats!\\n", "¡Ratas!", "Rats"), self.twin("1F", "¡Ratas!")]))
        self.assertEqual(english, {("rats", "1"): "Rats!\n", ("t", "1f"): self.EN})
        self.assertEqual(twins, {"dialogueinfo:1f"})
        self.assertEqual(texts, [])

    def test_the_aligned_lines_keep_journal_gmst_and_book_texts(self) -> None:
        texts = twin_drift.aligned_lines(self.aligned([
            row("1", "I read: \"Go.\"", "Leí: \"Ve.\"", "BM_Stones"),
            row("2", "Go.", "Ve.", "rumores"),
            "GameSetting\tsDead\tvalue\tYou died.\tHas muerto.\tid\t\tcore\tcore\t\t\n",
            "Book\tbk_a\ttext\tA<BR>B\tA<BR>B\tid\t\tcore\tcore\t\t\n",
            "Book\tbk_a\tname\tA\tA\tid\t\tcore\tcore\t\t\n"]), {"bm_stones"})[2]
        self.assertEqual([text.where for text in texts],
                         ["DialogueInfo:1", "GameSetting:sDead", "Book:bk_a"])


class SexCopyTests(unittest.TestCase):
    """The Male and Female halves of a line split by speaker sex (DECISIONS
    274) may word the speaker differently; copies of one sex must still
    agree, and so must sex-filtered copies the English itself has."""

    EN = "I am a priest of the Imperial cult."

    def words(self, rows: str = "sacerdote\tsacerdotisa\tpriests\n") -> twin_drift.SexWords:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write("# masculine\tfeminine\tnote\n" + rows)
        self.addCleanup(os.unlink, f.name)
        return twin_drift.read_sex_words(f.name)

    def found(self, rows: list[str], sex: dict[str, str],
              words: twin_drift.SexWords | None = None) -> list[twin_drift.Group]:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + "".join(rows))
        self.addCleanup(os.unlink, f.name)
        said, _ = twin_drift.speakerless_groups(f.name, {}, set(), None, sex,
                                                words or self.words())
        return said

    @staticmethod
    def copy(iid: str, es: str) -> str:
        """A Spanish-only Female copy, as align.py pairs it."""
        return row(iid, SexCopyTests.EN, es, "mi oficio").replace("\tid\t", "\tsex-copy\t")

    def test_the_halves_of_a_split_line_may_differ_by_a_listed_word(self) -> None:
        words = self.words()
        said = self.found([
            row("1", self.EN, "Soy sacerdote del culto imperial.", "mi oficio"),
            self.copy("2", "Soy sacerdotisa del culto imperial."),
            row("3", self.EN, "Soy sacerdote del culto imperial.", "mi oficio"),
            self.copy("4", "Soy sacerdotisa del culto imperial."),
        ], {"1": "male", "2": "female", "3": "male", "4": "female"}, words)
        self.assertEqual(said, [])
        self.assertEqual(words.stale(), [])

    def test_a_word_not_listed_is_drift_between_the_halves(self) -> None:
        said = self.found([
            row("1", self.EN, "Soy sacerdote del culto imperial.", "mi oficio"),
            self.copy("2", "Soy sacerdotisa del culto imperial."),
        ], {"1": "male", "2": "female"}, self.words("monje\tmonja\tmonks\n"))
        self.assertEqual(len(said), 1)

    def test_agreement_alone_needs_no_listed_word(self) -> None:
        said = self.found([
            row("1", self.EN, "Soy un mago diestro del culto.", "mi oficio"),
            self.copy("2", "Soy una maga diestra del culto."),
        ], {"1": "male", "2": "female"}, self.words(""))
        self.assertEqual(said, [])

    def test_an_edit_to_one_half_only_is_reported(self) -> None:
        said = self.found([
            row("1", self.EN, "Soy sacerdote del culto imperial y sirvo a los fieles.", "mi oficio"),
            self.copy("2", "Soy sacerdotisa del culto imperial y atiendo a los fieles."),
        ], {"1": "male", "2": "female"})
        self.assertEqual(len(said), 1)

    def test_a_listed_phrase_stands_for_a_reworded_clause(self) -> None:
        words = self.words("soy mi propio armero\tde las labores de armero me encargo yo misma\tx\n")
        said = self.found([
            row("1", self.EN, "Soy duro, así que soy mi propio armero.", "mi oficio"),
            self.copy("2", "Soy dura, así que de las labores de armero me encargo yo misma."),
        ], {"1": "male", "2": "female"}, words)
        self.assertEqual(said, [])
        said = self.found([
            row("1", self.EN, "Soy duro, así que soy mi propio armero.", "mi oficio"),
            self.copy("2", "Soy dura, así que el trabajo de armero lo hago yo misma."),
        ], {"1": "male", "2": "female"}, words)
        self.assertEqual(len(said), 1)

    def test_a_listed_word_the_halves_do_not_use_is_stale(self) -> None:
        words = self.words("sacerdote\tsacerdotisa\tpriests\nmonje\tmonja\tmonks\n")
        self.found([
            row("1", self.EN, "Soy sacerdote del culto imperial.", "mi oficio"),
            self.copy("2", "Soy sacerdotisa del culto imperial."),
        ], {"1": "male", "2": "female"}, words)
        self.assertEqual([r.values for r in words.stale()], [("monje", "monja")])

    def test_copies_of_one_sex_must_agree(self) -> None:
        said = self.found([
            row("1", self.EN, "Soy sacerdote del culto imperial.", "mi oficio"),
            self.copy("2", "Soy sacerdotisa del culto imperial."),
            self.copy("4", "Soy clériga del culto imperial."),
        ], {"1": "male", "2": "female", "4": "female"})
        self.assertEqual(len(said), 1)

    def test_a_copy_with_no_sex_filter_is_compared_with_both(self) -> None:
        said = self.found([
            row("1", self.EN, "Soy sacerdote del culto imperial.", "mi oficio"),
            self.copy("2", "Soy sacerdotisa del culto imperial."),
        ], {"1": "any", "2": "female"})
        self.assertEqual(len(said), 1)

    def split_found(self, texts: dict[str, str], sex: dict[str, str],
                    twin_text: dict[str, str] | None = None,
                    copies: tuple[str, ...] = ()) -> list[twin_drift.Group]:
        """The groups of `texts`, each line's Spanish by id, read with the
        splits they make (TOOL-0786); `copies` are sex copies."""
        rows = [self.copy(i, es) if i in copies else row(i, self.EN, es, "mi oficio")
                for i, es in texts.items()]
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + "".join(rows))
        self.addCleanup(os.unlink, f.name)
        splits = twin_drift.Splits(dict(texts), dict(twin_text or {}),
                                   frozenset(i + "f" for i in twin_text or {}))
        said, _ = twin_drift.speakerless_groups(f.name, {}, set(), None, sex,
                                                self.words(), splits)
        return said

    def test_a_whole_copy_keeping_the_shared_sentences_passes(self) -> None:
        # TOOL-0786: a copy no sex filter splits rewords the part each half
        # words for its sex and keeps the rest.
        texts = {"1": "Soy sacerdote. Sirvo a los fieles del culto.",
                 "2": "Soy sacerdotisa. Sirvo a los fieles del culto.",
                 "3": "Ejerzo el sacerdocio. Sirvo a los fieles del culto."}
        sex = {"1": "male", "2": "female", "3": "any"}
        self.assertEqual(self.split_found(texts, sex, copies=("2",)), [])
        texts["3"] = "Ejerzo el sacerdocio. Atiendo a los fieles del culto."
        self.assertEqual(len(self.split_found(texts, sex, copies=("2",))), 1)

    def test_a_whole_copy_needs_a_clause_for_each_sentence(self) -> None:
        texts = {"1": "Soy sacerdote. Sirvo a los fieles del culto.",
                 "2": "Soy sacerdotisa. Sirvo a los fieles del culto.",
                 "3": "Sirvo a los fieles del culto."}
        sex = {"1": "male", "2": "female", "3": "any"}
        self.assertEqual(len(self.split_found(texts, sex, copies=("2",))), 1)

    def test_a_whole_copy_beside_a_player_split_keeps_its_edges(self) -> None:
        # One sentence reworded in each half: the copy keeps the words
        # before and after the reworded part.
        sex = {"1": "any", "3": "any"}
        twin = {"1": "No puedo ascenderte, ¿o sí, querida?"}
        texts = {"1": "No puedo ascenderte, ¿o sí, querido?",
                 "3": "No puedo ascenderte, ¿o sí, cariño?"}
        self.assertEqual(self.split_found(texts, sex, twin), [])
        texts["3"] = "No sé si ascenderte, ¿o sí, cariño?"
        self.assertEqual(len(self.split_found(texts, sex, twin)), 1)

    def test_edges_do_not_excuse_a_dropped_sentence(self) -> None:
        sex = {"1": "any", "3": "any"}
        twin = {"1": "Bienvenida, amiga. Está lista."}
        texts = {"1": "Bienvenido, amigo. Está listo.", "3": "Bienvenido."}
        self.assertEqual(len(self.split_found(texts, sex, twin)), 1)

    def test_an_id_reused_across_topics_is_no_split(self) -> None:
        # A mod's id in two topics names no one line (TOOL-0787).
        rows: list[twin_drift.AlignedRow] = [
            {"type": "DialogueInfo", "id": i, "field": "text", "en": "x", "es": es,
             "match": match, "topic": topic}  # type: ignore[typeddict-item]
            for i, es, match, topic in [
                ("7", "Uno.", "", "a"), ("7", "Dos.", "", "b"),
                ("7F", "Una.", align.MATCH_PLAYER_SEX_COPY, "a"),
                ("8", "Tres.", "", "a")]]
        splits = twin_drift.read_splits(rows)
        self.assertEqual((sorted(splits.text), splits.twin_text, splits.twins),
                         (["8"], {}, frozenset()))

    def test_a_split_alone_frees_no_third_wording(self) -> None:
        # Two whole copies that differ are drift, splits or not.
        texts = {"1": "Soy sacerdote. Sirvo a los fieles.",
                 "3": "Ejerzo el sacerdocio. Sirvo a los fieles.",
                 "4": "Me dedico al sacerdocio. Sirvo a los fieles."}
        sex = {"1": "any", "3": "any", "4": "any"}
        self.assertEqual(len(self.split_found(texts, sex)), 1)

    def test_an_added_line_takes_the_english_of_its_own_topic(self) -> None:
        # TOOL-0787: a mod reuses an info id across topics.
        english = {("work", "7"): "I work.", ("rest", "7"): "I rest.",
                   ("", "7"): "I work."}
        renames = {"trabajo": {"work"}, "descanso": {"rest"}}
        self.assertEqual(twin_drift.english_of_added(english, renames, "descanso", "7"),
                         "I rest.")
        self.assertEqual(twin_drift.english_of_added(english, renames, "Trabajo", "7"),
                         "I work.")
        self.assertEqual(twin_drift.english_of_added(english, renames, "otro", "7"),
                         "I work.")

    def test_sex_filtered_lines_of_the_english_are_still_compared(self) -> None:
        said = self.found([
            row("1", self.EN, "Soy sacerdote del culto imperial.", "mi oficio"),
            row("2", self.EN, "Soy sacerdotisa del culto imperial.", "mi oficio"),
        ], {"1": "male", "2": "female"})
        self.assertEqual(len(said), 1)

    def test_sexes_are_read_from_the_speaker_sex_filter(self) -> None:
        info = {"type": "DialogueInfo", "flags": "", "speaker_id": "",
                "text": "x", "filters": []}
        records = [dict(info, id="1", data={"speaker_sex": "Male"}),
                   dict(info, id="2", data={"speaker_sex": "Female"}),
                   dict(info, id="3", data={"speaker_sex": "Any"})]
        with tempfile.TemporaryDirectory() as tmp:
            plugin = os.path.join(tmp, "Plugin")
            os.makedirs(os.path.join(plugin, "31_Dialogue"))
            with open(os.path.join(plugin, "31_Dialogue", "0001_r.json"), "w",
                      encoding="utf-8") as f:
                json.dump(records, f)
            self.assertEqual(twin_drift.sexes(list(align.src_files([plugin]))),
                             {"1": "male", "2": "female", "3": "any"})


KEEP_HEADER = "# kind\twho\ten\tvariants\tnote\n"


class KeepTests(unittest.TestCase):
    """twins-keep.tsv excuses a group that differs on purpose; a row that
    excuses nothing is stale and fails the run."""

    def run_main(self, keep_rows: str, extra: str = "", sex_words: str = "",
                 literals: list[tuple[str, str, str]] | None = None) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            aligned = os.path.join(tmp, "aligned.tsv")
            with open(aligned, "w", encoding="utf-8") as f:
                f.write(HEADER
                        + row("1", "With this Belt, you are done.", "Con este cinto terminaste.")
                        + row("2", "With this Belt, you are done.", "Con estos zapatos terminaste.")
                        + extra)
            keep = os.path.join(tmp, "keep.tsv")
            with open(keep, "w", encoding="utf-8") as f:
                f.write(KEEP_HEADER + keep_rows)
            words = os.path.join(tmp, "words.tsv")
            with open(words, "w", encoding="utf-8") as f:
                f.write("# masculine\tfeminine\tnote\n" + sex_words)
            err = io.StringIO()
            with patch.object(twin_drift, "speakers",
                              lambda _src: {"1": "eno", "2": "eno", "3": "eno"}), \
                    patch.object(twin_drift, "voice_topics", lambda _src: set()), \
                    patch.object(twin_drift, "literal_pairs", lambda *_a: literals or []), \
                    contextlib.redirect_stderr(err):
                code = twin_drift.main(["twin_drift.py", aligned, tmp,
                                        "--out", os.path.join(tmp, "out.tsv"),
                                        "--out-speakerless", os.path.join(tmp, "loose.tsv"),
                                        "--out-literals", os.path.join(tmp, "literals.tsv"),
                                        "--out-races", os.path.join(tmp, "races.tsv"),
                                        "--out-formats", os.path.join(tmp, "formats.tsv"),
                                        "--keep", keep, "--sex-words", words])
        return code, err.getvalue()

    def test_a_kept_group_is_not_counted(self) -> None:
        code, err = self.run_main(
            "speaker\tEno\tWith this Belt, you are done.\tCon este cinto terminaste. || Con estos zapatos terminaste.\tthe real item\n")
        self.assertEqual(code, 0)
        self.assertIn("twin-drift: 0 groups, 0 records, 0 stale (1 kept)", err)

    def test_a_row_written_with_a_marker_excuses_its_shown_group(self) -> None:
        """Intent: a keep row's variants read as shown, as the groups' do.
        Why it exists: TR's twins-keep rows on "pequeño secreto" hold a TR
        line's "@pergamino de intervención de Almsivi#"; once the format
        groups read shown text (C3) they excused nothing and went stale.
        Scenario: the group's variants are plain; the row marks "cinto"."""
        code, err = self.run_main(
            "speaker\tEno\tWith this Belt, you are done.\tCon este @cinto# terminaste. || Con estos zapatos terminaste.\tthe real item\n")
        self.assertEqual(code, 0)
        self.assertIn("twin-drift: 0 groups, 0 records, 0 stale (1 kept)", err)

    def test_two_rows_alike_once_shown_are_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            keep = os.path.join(tmp, "keep.tsv")
            with open(keep, "w", encoding="utf-8") as f:
                f.write(KEEP_HEADER
                        + "speaker\tEno\tHi.\tHola. || @Hola#.\ta\n"
                        + "speaker\tEno\tHi.\tHola.\tb\n")
            with self.assertRaises(ValueError):
                twin_drift.read_keep(keep)

    def test_a_group_shown_once_is_not_read_again(self) -> None:
        """Intent: a group's wordings are matched as they are, never shown
        a second time. Why it exists: Codex review of TOOL-0806; a line's
        "@@Hola##" shows as "@Hola#", which a second reading turns to "Hola".
        Scenario: the row pins "@Hola#." as the report printed it."""
        with tempfile.TemporaryDirectory() as tmp:
            keep_path = os.path.join(tmp, "keep.tsv")
            with open(keep_path, "w", encoding="utf-8") as f:
                f.write(KEEP_HEADER + "speaker\tEno\tHi.\t@Hola#. || Adiós.\ta\n")
            keep = twin_drift.read_keep(keep_path)
        key = keep.key("speaker", "Eno", "Hi.", twin_drift.wordings({"@Hola#.": [], "Adiós.": []}))
        self.assertEqual(keep.match_shown(key), key)
        plain = keep.key("speaker", "Eno", "Hi.", twin_drift.wordings({"Hola.": [], "Adiós.": []}))
        self.assertEqual(keep.match_shown(plain), key)
        # A group that shows its marks (a literal, a book, a Voice
        # subtitle) dropped one: only a row as written excuses it.
        self.assertIsNone(keep.match(plain))

    def test_without_the_row_the_group_counts(self) -> None:
        code, err = self.run_main("")
        self.assertEqual(code, 0)
        self.assertIn("twin-drift: 1 groups, 2 records, 0 stale (0 kept)", err)

    def test_a_topic_row_excuses_a_speakerless_group(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            aligned = os.path.join(tmp, "aligned.tsv")
            with open(aligned, "w", encoding="utf-8") as f:
                f.write(HEADER
                        + row("1", "He's gone.", "Ya se fue.", "stacey")
                        + row("2", "He's gone.", "Nos dejó.", "stacey"))
            keep = os.path.join(tmp, "keep.tsv")
            with open(keep, "w", encoding="utf-8") as f:
                f.write(KEEP_HEADER + "topic\tstacey\tHe's gone.\tNos dejó. || Ya se fue.\tleft against dead\n")
            err = io.StringIO()
            with patch.object(twin_drift, "speakers", lambda _src: {}), \
                    patch.object(twin_drift, "voice_topics", lambda _src: set()), \
                    patch.object(twin_drift, "literal_pairs", lambda *_a: []), \
                    contextlib.redirect_stderr(err):
                code = twin_drift.main(["twin_drift.py", aligned, tmp,
                                        "--out", os.path.join(tmp, "out.tsv"),
                                        "--out-speakerless", os.path.join(tmp, "loose.tsv"),
                                        "--out-literals", os.path.join(tmp, "literals.tsv"),
                                        "--out-races", os.path.join(tmp, "races.tsv"),
                                        "--out-formats", os.path.join(tmp, "formats.tsv"),
                                        "--keep", keep,
                                        "--sex-words", os.path.join(tmp, "none.tsv")])
        self.assertEqual(code, 0)
        self.assertIn("twin-drift: 0 groups, 0 records, 0 stale (1 kept)", err.getvalue())
        self.assertIn("twin-drift speakerless: 0 spoken groups, 0 records; "
                      "0 Voice groups, 0 records ->", err.getvalue())

    def voice_main(self, keep_rows: str) -> str:
        """main over a Voice topic "Hello" that says one line two ways and
        one sound two ways; the summary it prints."""
        with tempfile.TemporaryDirectory() as tmp:
            aligned = os.path.join(tmp, "aligned.tsv")
            with open(aligned, "w", encoding="utf-8") as f:
                f.write(HEADER
                        + row("1", "Go ahead.", "Continúa.", "Hello")
                        + row("2", "Go ahead.", "Adelante.", "Hello")
                        + row("3", "Hmph!", "¡Hmpf!", "Hello")
                        + row("4", "Hmph!", "¡Bah!", "Hello"))
            keep = os.path.join(tmp, "keep.tsv")
            with open(keep, "w", encoding="utf-8") as f:
                f.write(KEEP_HEADER + keep_rows)
            err = io.StringIO()
            with patch.object(twin_drift, "speakers", lambda _src: {}), \
                    patch.object(twin_drift, "voice_topics", lambda _src: {"hello"}), \
                    patch.object(twin_drift, "literal_pairs", lambda *_a: []), \
                    contextlib.redirect_stderr(err):
                twin_drift.main(["twin_drift.py", aligned, tmp,
                                 "--out", os.path.join(tmp, "out.tsv"),
                                 "--out-speakerless", os.path.join(tmp, "loose.tsv"),
                                 "--out-literals", os.path.join(tmp, "literals.tsv"),
                                 "--out-races", os.path.join(tmp, "races.tsv"),
                                 "--out-formats", os.path.join(tmp, "formats.tsv"),
                                 "--keep", keep,
                                 "--sex-words", os.path.join(tmp, "none.tsv")])
        return err.getvalue()

    def test_a_drifting_voice_group_counts_and_a_sound_does_not(self) -> None:
        # DEC-0455: a Voice line takes one wording, so its group is counted
        # for the ratchet; the sound is a bark (`is_bark`), excused.
        self.assertIn("0 spoken groups, 0 records; 1 Voice groups, 2 records ->",
                      self.voice_main(""))

    def test_a_topic_row_excuses_a_voice_group(self) -> None:
        err = self.voice_main("topic\tHello\tGo ahead.\tAdelante. || Continúa.\tmust differ\n")
        self.assertIn("0 stale (1 kept)", err)
        self.assertIn("0 spoken groups, 0 records; 0 Voice groups, 0 records ->", err)

    def test_a_row_that_excuses_nothing_is_stale(self) -> None:
        code, err = self.run_main(
            "speaker\teno\tWith this Belt, you are done.\tCon este cinto terminaste. || Con estos zapatos terminaste.\tthe real item\n"
            "speaker\tvedam\tOnce our business is concluded.\tUno. || Dos.\tno longer differs\n")
        self.assertEqual(code, 1)
        self.assertIn("twin-drift: stale keep.tsv:3 speaker vedam", err)
        self.assertIn("twin-drift: 0 groups, 0 records, 1 stale (1 kept)", err)

    def test_a_third_wording_beside_the_kept_two_is_reported(self) -> None:
        code, err = self.run_main(
            "speaker\teno\tWith this Belt, you are done.\tCon este cinto terminaste. || Con estos zapatos terminaste.\tthe real item\n",
            row("3", "With this Belt, you are done.", "Con este cinturón terminaste."))
        self.assertEqual(code, 1)
        self.assertIn("twin-drift: stale keep.tsv:2 speaker eno", err)
        self.assertIn("twin-drift: 1 groups, 3 records, 1 stale (0 kept)", err)

    def test_a_reworded_wording_leaves_the_row_stale(self) -> None:
        """Intent: a row excuses only the wordings it pinned.
        Why it exists: a row once held only a count of wordings, so a group
        whose accepted wording was reworded stayed excused unseen.
        Scenario: "zapatos" becomes "botas"; the group still has two wordings."""
        code, err = self.run_main(
            "speaker\teno\tWith this Belt, you are done.\tCon este cinto terminaste. || "
            "Con estas botas terminaste.\tthe real item\n")
        self.assertEqual(code, 1)
        self.assertIn("twin-drift: stale keep.tsv:2 speaker eno", err)
        self.assertIn("twin-drift: 1 groups, 2 records, 1 stale (0 kept)", err)

    def test_a_sex_word_no_pair_uses_is_stale(self) -> None:
        code, err = self.run_main(
            "speaker\teno\tWith this Belt, you are done.\tCon este cinto terminaste. || Con estos zapatos terminaste.\tthe real item\n",
            sex_words="monje\tmonja\tmonks\n")
        self.assertEqual(code, 1)
        self.assertIn("twin-drift: stale words.tsv:2 monje monja monks", err)
        self.assertIn("twin-drift: 0 groups, 0 records, 1 stale (1 kept)", err)

    def test_a_literal_row_excuses_a_literal_group(self) -> None:
        pairs = [("Nevermind.", "Olvídalo.", "DialogueInfo:1"),
                 ("Nevermind.", "No me interesa.", "DialogueInfo:2")]
        belt = "speaker\teno\tWith this Belt, you are done.\tCon este cinto terminaste. || Con estos zapatos terminaste.\tthe real item\n"
        code, err = self.run_main(belt, literals=pairs)
        self.assertEqual(code, 0)
        self.assertIn("twin-drift literals: 1 groups, 2 records", err)
        code, err = self.run_main(
            belt + "literal\tany\tNevermind.\tNo me interesa. || Olvídalo.\tDECISIONS 339\n", literals=pairs)
        self.assertEqual(code, 0)
        self.assertIn("twin-drift literals: 0 groups, 0 records", err)
        self.assertIn("twin-drift: 0 groups, 0 records, 0 stale (2 kept)", err)

    def test_a_literal_row_that_excuses_nothing_is_stale(self) -> None:
        code, err = self.run_main(
            "speaker\teno\tWith this Belt, you are done.\tCon este cinto terminaste. || Con estos zapatos terminaste.\tthe real item\n"
            "literal\tany\tNevermind.\tNo me interesa. || Olvídalo.\tDECISIONS 339\n",
            literals=[("Nevermind.", "Olvídalo.", "DialogueInfo:1")])
        self.assertEqual(code, 1)
        self.assertIn("twin-drift: stale keep.tsv:3 literal any", err)


class LiteralTests(unittest.TestCase):
    """Script literals: one English string, one Spanish wording."""

    def test_two_wordings_of_one_literal_are_a_group(self) -> None:
        found = twin_drift.literal_groups([
            ("Yes, here it is.", "Sí, aquí está.", "DialogueInfo:1"),
            ("Yes, here it is.", "Sí, aquí lo tienes.", "DialogueInfo:2"),
            ("Yes, here it is.", "Sí, aquí está.", "DialogueInfo:3"),
            ("No", "No", "Script:a"), ("No", "No", "Script:b")])
        self.assertEqual(found, [("any", "Yes, here it is.", {
            "Sí, aquí está.": ["DialogueInfo:1", "DialogueInfo:3"],
            "Sí, aquí lo tienes.": ["DialogueInfo:2"]})])

    def test_gender_agreement_alone_is_not_drift(self) -> None:
        self.assertEqual(twin_drift.literal_groups([
            ("Free the slave.", "Liberas al esclavo.", "DialogueInfo:1"),
            ("Free the slave.", "Liberas a la esclava.", "DialogueInfo:2"),
            ("Thank him.", "Le das las gracias, agradecido.", "DialogueInfo:3"),
            ("Thank him.", "Le das las gracias, agradecida.", "DialogueInfo:4")]),
            [("any", "Free the slave.", {"Liberas al esclavo.": ["DialogueInfo:1"],
                                      "Liberas a la esclava.": ["DialogueInfo:2"]})])

    def test_a_female_twin_is_compared_only_with_female_twins(self) -> None:
        """Intent: a female twin's literal may differ from its male line's
        and must agree with the other female twins of its English (DEC-0388).
        Why it exists: once literal_pairs paired the twins, the buttons a
        female player says ("Soy una heroína obstinada") drifted from the male
        lines' in one group."""
        found = twin_drift.literal_groups([
            ("I am a hero.", "Soy un héroe.", "DialogueInfo:1"),
            ("I am a hero.", "Soy una heroína.", "DialogueInfo:1F"),
            ("I am a hero.", "Soy un héroe.", "DialogueInfo:2"),
            ("I am a hero.", "Soy toda una heroína.", "DialogueInfo:2F")],
            {"dialogueinfo:1f", "dialogueinfo:2f"})
        self.assertEqual(found, [("any [PcSex 1]", "I am a hero.", {
            "Soy una heroína.": ["DialogueInfo:1F"],
            "Soy toda una heroína.": ["DialogueInfo:2F"]})])

    def test_a_short_button_is_not_a_bark(self) -> None:
        found = twin_drift.literal_groups([("Ok", "Aceptar", "Script:a"),
                                           ("Ok", "De acuerdo", "Script:b")])
        self.assertEqual([g[1] for g in found], ["Ok"])

    def test_a_literal_quoted_by_a_record_must_read_as_the_record(self) -> None:
        """Intent: a script literal whose English a journal quotes, a
        GameSetting holds or a book prints as a line reads in Spanish as that
        record does, end punctuation and quote marks aside.
        Why it exists: the stone scripts of Bloodmoon drifted from the
        journal entries that quote them ("Viaja hacia el sur" against "Viaja
        al sur"), and the play script from the book of the same play."""
        stone = "Travel south. Find the Good Beast and ease its suffering."
        journal = twin_drift.RecordText(
            "DialogueInfo:9", f'It read: "{stone}" Then it faded.',
            'Decía: "Viaja al sur. Encuentra a la Buena Bestia y alivia su sufrimiento". Luego se borró.')
        play = twin_drift.RecordText(
            "Book:bk_play", "Act one<BR>\r\nANARA: Not at all, serjo. Please.<BR>",
            "Acto uno<BR>\r\nANARA: Para nada, serjo. Pase, por favor.<BR>")
        death = twin_drift.RecordText("GameSetting:sKilledEssential",
                                      "With this death, the thread is severed.",
                                      "Con esta muerte, el hilo se ha roto.")
        texts = [journal, play, death]
        agree = [(stone, "Viaja al sur. Encuentra a la Buena Bestia y alivia su sufrimiento.",
                  "Script:stone"),
                 ("Not at all, serjo. Please.", "Para nada, serjo. Pase, por favor.",
                  "Script:play"),
                 ("With this death, the thread is severed.",
                  "Con esta muerte, el hilo se ha roto.", "Script:death")]
        self.assertEqual(twin_drift.literal_groups(
            agree + twin_drift.record_pairs(agree, texts)), [])
        drift = [(stone, "Viaja hacia el sur. Encuentra a la Buena Bestia y alivia su sufrimiento",
                  "Script:stone"),
                 ("Not at all, serjo. Please.", "Claro que no, serjo. Por favor.", "Script:play"),
                 ("With this death, the thread is severed.",
                  "Con esta muerte, el hilo se rompió.", "Script:death")]
        found = twin_drift.literal_groups(drift + twin_drift.record_pairs(drift, texts))
        self.assertEqual([(g[1], {ids[0] for ids in g[2].values()}) for g in found], [
            ("Not at all, serjo. Please.", {"Script:play", "Book:bk_play"}),
            (stone, {"Script:stone", "DialogueInfo:9"}),
            ("With this death, the thread is severed.",
             {"Script:death", "GameSetting:sKilledEssential"})])
        self.assertIn("Para nada, serjo. Pase, por favor", found[0][2])

    def test_a_short_literal_or_a_female_twin_pairs_with_no_record(self) -> None:
        texts = [twin_drift.RecordText("Book:bk_a", "Yes<BR>I am a hero of the realm.",
                                       "Sí<BR>Soy un héroe del reino.")]
        pairs = [("Yes", "Vale", "Script:a"),
                 ("I am a hero of the realm.", "Soy una heroína del reino.", "DialogueInfo:1F")]
        self.assertEqual(twin_drift.record_pairs(pairs, texts, {"dialogueinfo:1f"}), [])

    def pairs(self, english: list[dict[str, object]],
              spanish: list[dict[str, object]],
              aligned: dict[tuple[str, str], str] | None = None,
              call: str | None = None) -> list[tuple[str, str, str]]:
        with tempfile.TemporaryDirectory() as tmp:
            master = os.path.join(tmp, "master.json")
            with open(master, "w", encoding="utf-8") as f:
                json.dump(english, f)
            plugins = os.path.join(tmp, "es")
            os.mkdir(plugins)
            with open(os.path.join(plugins, "records.json"), "w", encoding="utf-8") as f:
                json.dump(spanish, f)
            return twin_drift.literal_pairs([Path(master)], Path(tmp) / "none.tsv",
                                            list(align.src_files([plugins])), aligned, call)

    def test_literals_pair_by_position_and_a_say_path_is_not_text(self) -> None:
        en = 'MessageBox "Pick one" "Yes" "No"\r\nSay "Vo\\a.wav" "Hello"'
        es = 'MessageBox "Elige uno" "Sí" "No"\r\nSay "Vo\\a.wav" "Hola"'
        found = self.pairs([{"type": "Script", "id": "Pick", "text": en}],
                           [{"type": "Script", "id": "pick", "text": es}])
        self.assertEqual(found, [("Pick one", "Elige uno", "Script:pick"),
                                 ("Yes", "Sí", "Script:pick"), ("No", "No", "Script:pick"),
                                 ("Hello", "Hola", "Script:pick")])

    def test_a_call_keeps_only_the_literals_both_records_show_with_it(self) -> None:
        en = 'MessageBox "Ready?" "Yes" "No"\r\nChoice "Continue" 1'
        es = 'MessageBox "¿Listo?" "Sí" "No"\r\nChoice "Continúa" 1'
        found = self.pairs([{"type": "Script", "id": "go", "text": en}],
                           [{"type": "Script", "id": "go", "text": es}], call="choice")
        self.assertEqual(found, [("Continue", "Continúa", "Script:go")])

    def test_a_female_twin_pairs_with_its_male_lines_english(self) -> None:
        """Intent: a female twin (id + "F", DEC-0388) whose English the
        aligned table does not give still pairs through its male line."""
        found = self.pairs(
            [{"type": "Dialogue", "id": "ready", "dialogue_type": "Topic"},
             {"type": "DialogueInfo", "id": "7", "text": "Ready?",
              "script_text": 'Choice "I am ready" 1'}],
            [{"type": "Dialogue", "id": "ready", "dialogue_type": "Topic"},
             {"type": "DialogueInfo", "id": "7F", "text": "¿Lista?",
              "script_text": 'Choice "Estoy preparada" 1'}])
        self.assertEqual(found, [("I am ready", "Estoy preparada", "DialogueInfo:7F")])

    def test_a_record_whose_literal_count_differs_is_left_out(self) -> None:
        found = self.pairs(
            [{"type": "Script", "id": "door", "text": 'MessageBox "Locked."'}],
            [{"type": "Script", "id": "door",
              "text": 'MessageBox "Cerrada."\r\nMessageBox "Aún no."'}])
        self.assertEqual(found, [])

    def test_a_result_script_pairs_through_its_topic(self) -> None:
        found = self.pairs(
            [{"type": "Dialogue", "id": "rats", "dialogue_type": "Topic"},
             {"type": "DialogueInfo", "id": "1", "text": "Rats!",
              "script_text": 'Choice "I can get rid of them." 1'}],
            [{"type": "Dialogue", "id": "rats", "dialogue_type": "Topic"},
             {"type": "DialogueInfo", "id": "1", "text": "¡Ratas!",
              "script_text": 'Choice "Puedo librarte de ellas." 1'},
             {"type": "DialogueInfo", "id": "2", "text": "Sin original",
              "script_text": 'Choice "Nada." 1'}])
        self.assertEqual(found, [("I can get rid of them.", "Puedo librarte de ellas.",
                                  "DialogueInfo:1")])

    def test_a_line_with_another_id_pairs_through_its_aligned_english(self) -> None:
        """Intent: a Spanish line whose id is no English id (a female twin, a
        regenerated id) pairs with the English line of its topic that says
        the English align gave it, when that English names one script shape.
        Why it exists: literal_pairs left out every such line, about a third
        of the result scripts with literals (the stage-direction twin gaps)."""
        english = [
            {"type": "Dialogue", "id": "rats", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "1", "text": "Rats!",
             "script_text": 'Choice "I can get rid of them." 1'},
            {"type": "DialogueInfo", "id": "2", "text": "Mice!",
             "script_text": 'Choice "Cats." 1'},
            {"type": "DialogueInfo", "id": "3", "text": "Mice!",
             "script_text": 'Choice "Traps." 1'}]
        spanish = [
            {"type": "Dialogue", "id": "rats", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "1F", "text": "¡Ratas!",
             "script_text": 'Choice "Puedo librarte de ellas." 1'},
            {"type": "DialogueInfo", "id": "77", "text": "¡Ratas!",
             "script_text": 'Choice "Yo me encargo." 1'},
            {"type": "DialogueInfo", "id": "78", "text": "¡Ratones!",
             "script_text": 'Choice "Gatos." 1'}]
        aligned = {("rats", "1f"): "Rats!", ("rats", "77"): "Rats! ",
                   ("rats", "78"): "Mice!"}
        self.assertEqual(self.pairs(english, spanish, aligned), [
            ("I can get rid of them.", "Puedo librarte de ellas.", "DialogueInfo:1F"),
            ("I can get rid of them.", "Yo me encargo.", "DialogueInfo:77")])


def race(en: str, es: str) -> str:
    """An aligned Race name row."""
    return f"Race\t{en}\tname\t{en}\t{es}\tid\t\tcore\tcore\t\t\n"


RACES = (race("Redguard", "Guardia rojo") + race("High Elf", "Alto elfo")
         + race("Breton", "Bretón") + race("Dark Elf", "Elfo oscuro"))


class RaceFrameTests(unittest.TestCase):
    """Lines whose English differs only by a race name agree outside it
    (tools/checks/twin_drift.py#race_groups)."""

    def run_main(self, rows: str, keep_rows: str = "") -> tuple[int, str, str]:
        """main over a Voice topic "Hello" with the Race rows of RACES; the
        exit code, the summary and the races report."""
        with tempfile.TemporaryDirectory() as tmp:
            aligned = os.path.join(tmp, "aligned.tsv")
            with open(aligned, "w", encoding="utf-8") as f:
                f.write(HEADER + RACES + rows)
            keep = os.path.join(tmp, "keep.tsv")
            with open(keep, "w", encoding="utf-8") as f:
                f.write(KEEP_HEADER + keep_rows)
            err = io.StringIO()
            with patch.object(twin_drift, "speakers", lambda _src: {}), \
                    patch.object(twin_drift, "voice_topics", lambda _src: {"hello"}), \
                    patch.object(twin_drift, "literal_pairs", lambda *_a: []), \
                    contextlib.redirect_stderr(err):
                code = twin_drift.main(["twin_drift.py", aligned, tmp,
                                        "--out", os.path.join(tmp, "out.tsv"),
                                        "--out-speakerless", os.path.join(tmp, "loose.tsv"),
                                        "--out-literals", os.path.join(tmp, "literals.tsv"),
                                        "--out-races", os.path.join(tmp, "races.tsv"),
                                        "--out-formats", os.path.join(tmp, "formats.tsv"),
                                        "--keep", keep,
                                        "--sex-words", os.path.join(tmp, "none.tsv")])
            report = Path(tmp, "races.tsv").read_text(encoding="utf-8")
        return code, err.getvalue(), report

    def test_a_wording_that_drifts_across_races_is_a_group(self) -> None:
        # The Tribunal greeting said "modos" for one race, "formas" for another.
        code, err, report = self.run_main(
            row("1", "Strange customs, strange ways, Redguard",
                "Costumbres extrañas, modos extraños, guardia rojo", "Hello")
            + row("2", "Strange customs, strange ways, High Elf",
                  "Costumbres extrañas, formas extrañas, alto elfo", "Hello"))
        self.assertEqual(code, 0)
        self.assertIn("twin-drift races: 1 groups, 2 records ->", err)
        self.assertIn("voice\tHello\tStrange customs, strange ways, <race>\t"
                      "Costumbres extrañas, formas extrañas, <raza> || "
                      "Costumbres extrañas, modos extraños, <raza>\t2 1\n", report)
        # Identical English is the speakerless Voice count's, not this one.
        self.assertIn("0 Voice groups", err)

    def test_the_race_word_and_its_agreement_may_differ(self) -> None:
        # A race word in either gender or number, and an article agreeing
        # with it, are the slot, not drift.
        _code, err, _report = self.run_main(
            row("1", "A Redguard?", "¿Un guardia rojo?", "Hello")
            + row("2", "A High Elf?", "¿Una alta elfa?", "Hello")
            + row("3", "A Breton?", "¿Una bretona?", "Hello")
            + row("4", "Dark Elves, here?", "¿Elfos oscuros, aquí?", "Hello")
            + row("5", "Bretons, here?", "¿Bretones, aquí?", "Hello"))
        self.assertIn("twin-drift races: 0 groups, 0 records ->", err)

    def test_another_frame_or_a_longer_word_is_no_slot(self) -> None:
        # "Redguard?" and "A Breton?" are two frames, and a word that starts
        # with a race name is no slot.
        _code, err, _report = self.run_main(
            row("1", "Redguard?", "¿Guardia rojo?", "Hello")
            + row("2", "A Breton?", "¿Así que bretón?", "Hello")
            + row("3", "Bretonnian wine.", "Vino bretoniano.", "Hello")
            + row("4", "Redguardish wine.", "Vino rojizo.", "Hello"))
        self.assertIn("twin-drift races: 0 groups, 0 records ->", err)

    def test_a_topic_row_with_the_frame_excuses_the_group(self) -> None:
        rows = (row("1", "Redguard?", "¿Un guardia rojo?", "Hello")
                + row("2", "Breton?", "¿Así que bretón?", "Hello"))
        code, err, _report = self.run_main(rows, "topic\tHello\t<race>?\t¿Así que <raza>? || ¿Un <raza>?\tmust differ\n")
        self.assertEqual(code, 0)
        self.assertIn("twin-drift races: 0 groups, 0 records ->", err)
        self.assertIn("0 stale (1 kept)", err)
        code, err, _report = self.run_main(rows, "topic\tHello\tElf?\t¿Así que <raza>? || ¿Un <raza>?\tno such frame\n")
        self.assertEqual(code, 1)
        self.assertIn("twin-drift races: 1 groups, 2 records ->", err)

    def test_slots_come_from_the_race_records(self) -> None:
        slots = twin_drift.race_slots(list(twin_drift.read_aligned(
            self.aligned(RACES), core_only=True)))
        self.assertEqual(slots.frame("Two High Elves and a Dark Elf."),
                         "Two <race> and a <race>.")
        self.assertIsNone(slots.frame("No race here."))
        self.assertEqual(slots.mask("Dos altas elfas y un Elfo Oscuro; bretonas."),
                         "Dos <raza> y un <raza>; <raza>.")
        self.assertIsNone(twin_drift.race_slots([]).frame("A Redguard?"))

    def aligned(self, text: str) -> str:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + text)
        self.addCleanup(os.unlink, f.name)
        return f.name


class FormatTwinTests(unittest.TestCase):
    """Lines whose English differs only in punctuation, case or spaces are
    twins too (tools/checks/twin_drift.py#format_groups)."""

    def groups(self, rows: str, who: dict[str, str],
               voices: set[str] | None = None) -> list[tuple[str, twin_drift.Group]]:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(HEADER + rows)
        self.addCleanup(os.unlink, f.name)
        rows_read = list(twin_drift.read_aligned(f.name, core_only=True))
        return twin_drift.format_groups(rows_read, who, voices or set())

    def test_a_wording_that_drifts_across_a_format_change_is_a_group(self) -> None:
        # Baladas Demnevanni's question, with the "?" inside and outside the quote.
        found = self.groups(
            row("1", 'Have you found a copy of "Fire and Faith?"',
                '¿Has encontrado una copia de "El fuego y la fe"?')
            + row("2", 'Have you found a copy of "Fire and Faith"?',
                  '¿Encontraste un ejemplar de "El fuego y la fe"?')
            + row("3", 'Have you found a copy of "Fire and Faith"?',
                  '¿Encontraste un ejemplar de "El fuego y la fe"?'),
            {"1": "baladas", "2": "baladas", "3": "baladas"})
        self.assertEqual(found, [("speaker", (
            "baladas", 'Have you found a copy of "Fire and Faith"?',
            {'¿Has encontrado una copia de "El fuego y la fe"?': ["1"],
             '¿Encontraste un ejemplar de "El fuego y la fe"?': ["2", "3"]}))])

    def test_a_variant_reads_as_shown_so_a_marker_leaves_its_keep_row_current(self) -> None:
        """Intent: a format group's variants are the shown Spanish, as every group's are.
        Why it exists: C3 marked "Morag Tong" in a kept format group, and the raw
        variants no longer matched the twins-keep row (TOOL-0804's reasoning).
        Scenario: two format twins, one with a marker, that differ in words."""
        found = self.groups(
            row("1", "Guards?", "¿Los @guardias#?") + row("2", "guards!", "¡Guardias!"),
            {"1": "tienius", "2": "tienius"})
        self.assertEqual([sorted(group[2]) for _kind, group in found],
                         [["¡Guardias!", "¿Los guardias?"]])

    def test_a_voice_subtitle_shows_its_marks_so_its_variant_keeps_them(self) -> None:
        # A Voice line is a subtitle: the player reads "@" and "#".
        found = self.groups(
            row("1", "Guards?", "¿Los @guardias#?", "Hello")
            + row("2", "guards!", "¡Guardias!", "Hello"),
            {"1": "tienius", "2": "tienius"}, {"hello"})
        self.assertEqual([sorted(group[2]) for _kind, group in found],
                         [["¡Guardias!", "¿Los @guardias#?"]])

    def test_spanish_that_differs_in_format_only_agrees(self) -> None:
        # The Spanish may follow its English's punctuation.
        found = self.groups(
            row("1", "Guards?", "¿Guardias?") + row("2", "guards!", "¡Guardias!"),
            {"1": "tienius", "2": "tienius"})
        self.assertEqual(found, [])

    def test_identical_english_and_other_speakers_are_not_its_groups(self) -> None:
        # Identical English drift is the speaker count's; two speakers never group.
        found = self.groups(
            row("1", "Guards?", "¿Guardias?") + row("2", "Guards?", "¿Hay guardias?")
            + row("3", "guards?", "¿Los guardias?"),
            {"1": "a", "2": "a", "3": "b"})
        self.assertEqual(found, [])

    # Core reuses this info id in Ascenso and two join topics (TOOL-0796).
    REUSED = "4019180222525518104"

    def test_an_id_reused_in_another_topic_reads_only_its_own_line(self) -> None:
        # Identical English in one topic is no format group, whatever the
        # reused id says in another topic.
        found = self.groups(
            row(self.REUSED, "Ready?", "¿Listo?", "Ascenso")
            + row("2", "Ready?", "¿Preparado?", "Ascenso")
            + row(self.REUSED, "Welcome.", "Bienvenido.", "unirte"),
            {})
        self.assertEqual(found, [])

    def test_a_group_with_a_reused_id_shows_its_own_text(self) -> None:
        found = self.groups(
            row(self.REUSED, "Ready?", "¿Listo?", "Ascenso")
            + row("2", "ready!", "¿Preparado?", "Ascenso")
            + row(self.REUSED, "Welcome.", "Bienvenido.", "unirte"),
            {})
        self.assertEqual(found, [("spoken", (
            "Ascenso", "Ready?", {"¿Listo?": [self.REUSED], "¿Preparado?": ["2"]}))])

    def test_one_speaker_saying_a_reused_id_twice_counts_both_lines(self) -> None:
        # Two topics' lines under one id and one speaker make a format
        # frame whichever topic is read first.
        first = row(self.REUSED, "Ready?", "¿Listo?", "A")
        second = row(self.REUSED, "ready!", "¿Listo?", "B")
        other = row("2", "Ready?", "¿Preparado?", "C")
        who = {self.REUSED: "s", "2": "s"}
        expected = [("speaker", (
            "s", "Ready?", {"¿Listo?": [self.REUSED], "¿Preparado?": ["2"]}))]
        self.assertEqual(self.groups(first + second + other, who), expected)
        self.assertEqual(self.groups(second + first + other, who), expected)


if __name__ == "__main__":
    unittest.main()
