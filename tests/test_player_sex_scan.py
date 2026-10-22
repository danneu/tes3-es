"""The player-sex candidate scan (tools/checks/player_sex_scan.py)."""

from __future__ import annotations

import contextlib
import io
import re
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

from tools.checks import player_sex
from tools.checks import player_sex_scan as scan
from tools.tree import keeps


class HitsTest(unittest.TestCase):
    def test_an_address_and_a_description_of_the_player_hit(self) -> None:
        hits = scan.hits_2p("Bienvenido, forastero. Eres educado y cortés.")
        self.assertIn("voc:forastero", hits)
        self.assertIn("voc:Bienvenido", hits)
        self.assertIn("cop2:Eres educado", hits)

    def test_the_speakers_aside_does_not_hit(self) -> None:
        self.assertEqual(scan.hits_2p("Para ser honesto, no lo sé."), [])

    RANKS = frozenset({"consejero", "hermano de la casa", "hermano", "archimago"})

    def test_a_bare_rank_name_does_not_gender_the_player(self) -> None:
        for text in ("Vuelve cuando seas consejero de la Casa Redoran.",
                     "Vuelve cuando seas hermano de la Casa Redoran.",
                     "¿Tienes lo que hace falta para ser archimago?"):
            self.assertEqual(scan.hits_2p(text, self.RANKS), [], text)
            self.assertNotEqual(scan.hits_2p(text), [], text)

    def test_a_rank_word_still_hits_as_a_vocative_or_with_an_article(self) -> None:
        self.assertEqual(scan.hits_2p("Hola, hermano.", self.RANKS), ["voc:hermano"])
        self.assertEqual(scan.hits_2p("Ahora eres el archimago.", self.RANKS),
                         ["cop2:eres el archimago"])
        # A rank name must match whole: "consejeros" is not "consejero".
        self.assertEqual(scan.hits_1p("Soy consejeros", self.RANKS), ["pc1:Soy consejeros"])

    def test_an_article_and_a_noun_of_one_gender_do_not_hit(self) -> None:
        self.assertEqual(scan.hits_2p("Eres un peligro para todos."), [])
        self.assertEqual(scan.hits_2p("Eres el único caso que he visto."), [])
        self.assertEqual(scan.hits_2p("Serás el primero en morir."), ["cop2:Serás el primero"])
        self.assertEqual(scan.hits_2p("Eres un forastero."), ["cop2:Eres un forastero"])

    def test_resultar_and_se_te_ve_about_the_player_hit(self) -> None:
        # Regression (STATUS A367): the ps-p6 writers found these unflagged.
        self.assertEqual(scan.hits_2p("No me estás resultando muy encantador que digamos."),
                         ["cop2:estás resultando muy encantador"])
        self.assertEqual(scan.hits_2p("Se te ve indispuesto."), ["cop2:Se te ve indispuesto"])
        self.assertEqual(scan.hits_2p("No se te ve preparado para esa clase de emociones."),
                         ["cop2:se te ve preparado"])
        self.assertEqual(scan.hits_2p("Me resultas muy trabajador."),
                         ["cop2:resultas muy trabajador"])
        # A word in -o too: the plain "estás" must not take "resultando".
        self.assertEqual(scan.hits_2p("No me estás resultando muy simpático."),
                         ["cop2:estás resultando muy simpático"])
        self.assertEqual(scan.hits_2p("Me estabas resultando pesado."),
                         ["cop2:estabas resultando pesado"])
        self.assertEqual(scan.hits_2p("Estás cansado."), ["cop2:Estás cansado"])

    def test_other_subjects_of_resultar_and_ver_do_not_hit(self) -> None:
        for text in ("No me resulta agradable.", "Resultas mejor así.",
                     "Se te ve bastante lejos de casa.",
                     "Se te ve muy cansada."):
            self.assertEqual(scan.hits_2p(text), [], text)

    def test_snowman_said_to_the_player_hits(self) -> None:
        # DECISIONS 418: an address noun with no word agreeing with it.
        for text in ("¡Estás acabado, muñeco de nieve!", "Eres torpe, muñeco de nieve.",
                     "¡Suplica piedad, muñeco de nieve!",
                     "Te derretirías en nuestros desiertos, muñeco de nieve."):
            self.assertIn("voc:muñeco de nieve", scan.hits_2p(text), text)

    def test_a_snowman_in_running_text_does_not_hit(self) -> None:
        self.assertEqual(scan.hits_2p("Hice un muñeco de nieve en el patio."), [])
        self.assertEqual(scan.hits_2p("Mira ese muñeco de nieve."), [])

    def test_a_race_or_status_noun_said_to_the_player_hits(self) -> None:
        # STATUS A373: about 600 Hello, Greeting and Topic lines called the
        # player by these, unflagged.
        for text, hit in (("¿Qué pasa, orco?", "voc:orco"),
                          ("Tienes nuestra atención, guardia rojo.", "voc:guardia rojo"),
                          ("Ahora no, bretón, estoy ocupada.", "voc:bretón"),
                          ("No es como la isla Summerset, ¿eh, alto elfo?", "voc:alto elfo"),
                          ("Saludos, ciudadano %PCName. Soy %Name.", "voc:ciudadano"),
                          ("Hablaré contigo, vampiro, pero no te serviré.", "voc:vampiro"),
                          ("¡Le contaste mi secreto a ese idiota! ¡Recadero!", "voc:Recadero"),
                          ("¿Amo?", "voc:Amo"),
                          ("¿Quieres un consejo, novato?", "voc:novato")):
            self.assertEqual(scan.hits_2p(text), [hit], text)

    def test_a_race_or_status_noun_in_running_text_does_not_hit(self) -> None:
        for text in ("Un orco me atacó en el camino.", "Los nórdicos son fuertes.",
                     "Somos leales ciudadanos del Imperio.", "Es un vampiro de verdad.",
                     "Te amo.", "Salve, imperial.",
                     # One form for both sexes, an adjective, a rank (390(6)).
                     "¡Idiota!", "Extraño.", "Tres bendiciones, iniciado.",
                     # A list of races: an item followed by another race word.
                     "Las diez razas comunes de Morrowind son: guardia rojo, bretón, "
                     "nórdico, altmer, dunmer, bosmer, imperial, khajiita, argoniano y orco."):
            self.assertEqual(scan.hits_2p(text), [], text)


def same_sex(value: int, **rec: object) -> dict[str, object]:
    return {"filters": [{"function": "SameSex", "comparison": "Equal",
                         "value": {"type": "Integer", "data": value}}], **rec}


class SoloAndTitleTest(unittest.TestCase):
    """The shapes the ps-p3 writers found unflagged (STATUS A348)."""

    def test_alone_agreeing_with_the_player_hits(self) -> None:
        for text in ("Se ve que sabes cuidarte solo. Antes de que te inscriba...",
                     "Si tienes monedas de sobra, puedes aprender solo.",
                     "En vez de eso, vas a morir solo.",
                     "Ya puedes irte solo, ¿no?",
                     "Tendrás que arreglártelas solo!"):
            self.assertTrue([h for h in scan.hits_2p(text) if h.startswith("solo:")], text)

    def test_only_and_someone_elses_alone_do_not_hit(self) -> None:
        for text in ("Vienes solo a charlar.",
                     "Cúrate y déjame solo.",
                     "Mis guardias saben cuidarse solos.",
                     "No podría arreglármelas solo.",
                     "Estoy bastante solo.",
                     "Este asunto no va a resolverse solo, y no lo haré yo."):
            self.assertEqual([h for h in scan.hits_2p(text) if h.startswith("solo:")], [], text)

    def test_the_players_title_hits_in_any_person_but_the_givers_own(self) -> None:
        for text in ("¡Saludos, mi campeón de los cacharros!",
                     "Este comportamiento es impropio del campeón de los cacharros, %PCName.",
                     "¡Aquí y ahora te bautizo campeón de los cacharros!"):
            self.assertIn("title:campeón de los cacharros", scan.hits_2p(text), text)
        self.assertEqual(scan.hits_2p("Tendré que seguir siendo mi propio campeón de los "
                                      "cacharros."), [])


class ProphecyAndThirdPersonTest(unittest.TestCase):
    """The shapes the scan missed until STATUS A378: a prophecy title said of
    the player ("la Nerevarine", DECISIONS 390(1)) and the player in the
    third person (393(2))."""

    def test_a_prophecy_title_said_of_the_player_hits(self) -> None:
        for text, hit in (
                ("Vaya. Eres el Nerevarine, ¿eh?", "prophecy:Eres el Nerevarine"),
                ("Puede que seas el Nerevarine, pero...", "prophecy:seas el Nerevarine"),
                ("¿Eres REALMENTE el Nerevarine profetizado?",
                 "prophecy:Eres REALMENTE el Nerevarine"),
                ("He oído que afirmas ser el Encarnado.", "prophecy:afirmas ser el Encarnado"),
                ("¿Eres tú quien afirma ser el Nerevarine?",
                 "prophecy:tú quien afirma ser el Nerevarine"),
                ("Debes de ser el Nerevarine de verdad.", "prophecy:Debes de ser el Nerevarine"),
                ("no hay ninguna posibilidad de que te consideren el Nerevarine",
                 "prophecy:te consideren el Nerevarine"),
                ("no hay forma de que esas tribus te acepten como el Nerevarine",
                 "prophecy:te acepten como el Nerevarine"),
                ("¿Eso te hará el Nerevarine?", "prophecy:te hará el Nerevarine"),
                ("Llámate el Nerevarine si quieres.", "prophecy:Llámate el Nerevarine"),
                ("Eres, en efecto, el Encarnado y Nerevarine de la profecía.",
                 "prophecy:Eres, en efecto, el Encarnado"),
                ("proclamar que %PCName es el Encarnado y el Nerevarine",
                 "prophecy:%PCName es el Encarnado")):
            self.assertIn(hit, scan.hits_2p(text), text)

    def test_a_copula_hit_on_a_title_in_o_is_not_doubled(self) -> None:
        self.assertEqual(scan.hits_2p("Ahora eres el Encarnado."), ["cop2:eres el Encarnado"])

    def test_someone_elses_or_a_generic_title_does_not_hit(self) -> None:
        for text in ("Elvil Vidron, en Suran, afirma ser el Nerevarine.",
                     "El caso más reciente de una persona que afirma ser el Nerevarine.",
                     "¿Cómo va a ser el Nerevarine si está muerta?",
                     "Para ser el Nerevarine hay que pasar las pruebas.",
                     "Los ashlanders dicen que el Nerevarine será inmune.",
                     "La doctrina del Templo sobre el Nerevarine es clara.",
                     "Si el verdadero Nerevarine viene, lo sabremos."):
            self.assertEqual(scan.hits_2p(text), [], text)

    def test_the_player_as_an_outlander_in_the_third_person_hits(self) -> None:
        for text, hit in (
                ("Siente curiosidad por este forastero que afirma ser el Nerevarine.",
                 "third:este forastero"),
                ("He oído hablar de un forastero que busca cumplir las profecías.",
                 "third:un forastero que busca"),
                ("Oigo que el Forastero se gana el honor de la tribu.", "third:el Forastero"),
                ("Resulta que el Nerevarine es un forastero.",
                 "third:el Nerevarine es un forastero"),
                ("¿Eres tú ese forastero?", "cop2:Eres tú ese forastero"),
                ("Quizás tú seas ese forastero.", "cop2:seas ese forastero")):
            self.assertIn(hit, scan.hits_2p(text), text)

    def test_a_generic_or_other_outlander_does_not_hit(self) -> None:
        for text in ("Ningún forastero puede unirse al culto Nerevarine.",
                     "Con servicio leal, un forastero puede ascender.",
                     "Un forastero denunció que una mujer lo había amenazado.",
                     "Va contra nuestras costumbres que un forastero hable con un ashkhan.",
                     "Los forasteros no son bienvenidos.",
                     "Recuerda: el forastero es siempre sospechoso."):
            self.assertEqual(scan.hits_2p(text), [], text)

    def test_the_player_as_the_one_who_did_it_hits(self) -> None:
        # STATUS A379.
        for text, hit in (
                ("¿Eres el que bajó de ese barco?", "relative:Eres el que"),
                ("Sí, tú eres el que me pidió forjar la espada.", "relative:eres el que"),
                ("Eres al que llaman el Nerevarine.", "relative:Eres al que"),
                ("¿Eres tú el que vino ayer?", "relative:Eres tú el que")):
            self.assertIn(hit, scan.hits_2p(text), text)

    def test_someone_else_as_the_one_or_a_place_does_not_hit(self) -> None:
        for text in ("Él es el que manda aquí.", "Vas al que está más cerca.",
                     "Fue un forastero el que dio con el asesino.",
                     "Vienes al que fue mi hogar."):
            self.assertEqual(scan.hits_2p(text), [], text)

    def test_a_blessing_on_the_player_hits(self) -> None:
        for text, hit in (
                ("Bendito seas, y benditos todos tus empeños.", "blessed:Bendito seas"),
                ("Alabado sea Almsivi, y bendito seas, Nerevarine.", "blessed:bendito seas"),
                ("Tú, bendecido por Azura, debes levantar las maldiciones.",
                 "blessed:Tú, bendecido"),
                ("%PCName. ¿Héroe bendecido por las estrellas?", "blessed:Héroe bendecido")):
            self.assertIn(hit, scan.hits_2p(text), text)
        self.assertEqual(scan.hits_2p("Bendito seas, y benditos todos tus empeños."),
                         ["blessed:Bendito seas"])

    def test_a_blessing_on_someone_else_does_not_hit(self) -> None:
        for text in ("Bendita sea tu alma noble.", "Benditos sean tu aliento y tu sangre.",
                     "el vidente Airan, bendecido por Azura.",
                     "Su mano, bendecida por Azura, empuña una espada.",
                     "Sul-Matuul te ha bendecido.", "Bendito es oír con oídos pacientes."):
            self.assertEqual(scan.hits_2p(text), [], text)

    def test_lo_bastante_is_a_degree_word(self) -> None:
        self.assertEqual(scan.hits_2p("Quizá no seas lo bastante devoto para ser el %NextPCRank."),
                         ["cop2:seas lo bastante devoto"])

    def test_an_article_on_the_race_said_of_the_player_hits(self) -> None:
        # DECISIONS 398(1): the twin rewords it (STATUS A379).
        for text, hit in (
                ("Creo que en el fondo eres un %PCRace decente.", "pcrace:eres un %PCRace"),
                ("Pareces un %PCRace listo.", "pcrace:Pareces un %PCRace"),
                ("Es una injusticia que seas un %PCRace libre.", "pcrace:seas un %PCRace"),
                ("¡Debes de ser el %PCRace más rico de la historia!",
                 "pcrace:Debes de ser el %PCRace"),
                ("Has demostrado ser un %PCRace honorable.",
                 "pcrace:Has demostrado ser un %PCRace"),
                ("No eras más que un %PCRace recién salido del cascarón.",
                 "pcrace:eras más que un %PCRace"),
                ("¡Tú, el de allá! Sí, tú, %PCRace feo.", "pcrace:%PCRace feo"),
                ("Aléjate de mí, %PCRace bobo y pulgoso.", "pcrace:%PCRace bobo y pulgoso"),
                ("Para ti no, amiguito %PCRace.", "pcrace:amiguito %PCRace")):
            self.assertIn(hit, scan.hits_2p(text), text)

    def test_a_generic_race_or_a_bare_address_does_not_hit(self) -> None:
        for text in ("Ahora sé cómo piensa un %PCRace.",
                     "Nunca conocí a un %PCRace que me cayera bien.",
                     "Me los echo a los dos, a ti y a tu horrible *hipo* amigo %PCRace.",
                     "Va a ser cada %PCRace por su cuenta, ¿no?",
                     "Y menos aún de los que hablan y parecen un %PCRace.",
                     "Hola, %PCRace.", "¿Me crees tonto, %PCRace?",
                     "Para ser un %PCRace, hablas bien."):
            self.assertEqual(scan.hits_2p(text), [], text)

    def test_the_players_own_claim_in_a_choice_hits(self) -> None:
        self.assertEqual(scan.hits_1p("Soy el Nerevarine y voy a enfrentarme a Dagoth Ur."),
                         ["pc1:Soy el Nerevarine"])
        self.assertEqual(scan.hits_1p("Busco al Nerevarine."), [])
        # "contigo" is a pronoun (STATUS A379).
        self.assertEqual(scan.hits_1p("Estoy contigo. | Creo a Sosia."), [])

    def test_a_female_twin_is_told_by_its_filter(self) -> None:
        def rec(comparison: str, data: int) -> dict[str, object]:
            return {"filters": [{"function": "PcSex", "comparison": comparison,
                                 "value": {"type": "Integer", "data": data}}]}
        self.assertTrue(scan.for_female_player(rec("Equal", 1)))
        self.assertFalse(scan.for_female_player(rec("Equal", 0)))
        self.assertFalse(scan.for_female_player(rec("NotEqual", 1)))
        self.assertFalse(scan.for_female_player({"filters": []}))


class FixedPlayerSexTest(unittest.TestCase):
    NPCS = {"alven salas", "habasi"}
    FEMALE = {"habasi"}

    def fixed(self, rec: dict[str, object]) -> int | None:
        return scan.fixed_player_sex(rec, self.FEMALE, self.NPCS)

    def test_same_sex_and_a_known_speaker_fix_the_player(self) -> None:
        self.assertEqual(self.fixed(same_sex(1, speaker_id="alven salas")), 0)
        self.assertEqual(self.fixed(same_sex(0, speaker_id="habasi")), 0)
        self.assertEqual(self.fixed(same_sex(0, data={"speaker_sex": "Male"})), 1)

    def test_an_unknown_speaker_or_no_filter_fixes_nothing(self) -> None:
        self.assertIsNone(self.fixed(same_sex(1, speaker_id="", data={"speaker_sex": "Any"})))
        self.assertIsNone(self.fixed(same_sex(1, speaker_id="mudcrab")))
        self.assertIsNone(self.fixed({"speaker_id": "habasi", "filters": []}))


def hello(iid: str, disposition: int, sex: int | None = None,
          speaker_sex: str = "Male") -> dict[str, object]:
    """An English Nord Hello line, testing PcSex Equal `sex` when given."""
    filters = [] if sex is None else [{"index": 0, "filter_type": "Function",
                                       "function": "PcSex", "comparison": "Equal", "id": "",
                                       "value": {"type": "Integer", "data": sex}}]
    return {"type": "DialogueInfo", "id": iid, "speaker_race": "Nord",
            "data": {"dialogue_type": "Voice", "disposition": disposition,
                     "speaker_sex": speaker_sex, "speaker_rank": -1, "player_rank": -1},
            "filters": filters}


class VanillaPairTest(unittest.TestCase):
    """STATUS A386: the pair test ignored disposition, speaker sex and order,
    so the Nord's "Get out of here, before you get hurt!" at 0 counted as
    covered by "What is it, lass?" at 50 and no sweep saw it."""

    def paired(self, *recs: dict[str, object]) -> list[str]:
        return [str(r["id"]) for r in scan.sex_paired(list(recs))]

    def test_a_line_after_a_female_line_under_the_same_conditions_is_male_only(self) -> None:
        self.assertEqual(self.paired(hello("lass", 50, 1), hello("new", 50)), ["lass", "new"])

    def test_another_disposition_speaker_sex_or_order_covers_nobody(self) -> None:
        self.assertEqual(self.paired(hello("lass", 50, 1), hello("hurt", 0)), ["lass"])
        self.assertEqual(self.paired(hello("lass", 50, 1, "Female"), hello("new", 50)),
                         ["lass"])
        self.assertEqual(self.paired(hello("new", 50), hello("lass", 50, 1)), ["lass"])
        # A male-player line leaves the next line to women: not a male half.
        self.assertEqual(self.paired(hello("lad", 50, 0), hello("new", 50)), ["lad"])


class LostLinksTest(unittest.TestCase):
    def test_a_topic_holding_a_hit_word_in_o_is_lost(self) -> None:
        self.assertEqual(scan.lost_links(["forastero", "Nerevarine"],
                                         ["voc:forastero"], set()), ["forastero"])

    def test_a_masculine_prefix_of_the_feminine_still_links(self) -> None:
        self.assertEqual(scan.lost_links(["sanador"], ["voc:sanador"], set()), [])

    def test_only_the_words_a_row_changes_are_drafted(self) -> None:
        # Intent: the row "campeón de los cacharros" keeps "los" and
        # "cacharros", so a topic holding "los" loses no link by it.
        from tools.checks import player_sex
        import re
        swaps = [player_sex.Swap(m, f, re.compile(m)) for m, f in (
            ("campeón de los cacharros", "campeona de los cacharros"),
            ("hijo mío", "hija mía"), ("forastero", "@forastera#"))]
        self.assertEqual(scan.changed_words(swaps), {"hijo", "mío", "forastero"})

    def test_a_drafted_word_catches_an_address_the_hits_miss(self) -> None:
        # "Bienvenido, amigo del clan": the hit is "Bienvenido" alone.
        self.assertEqual(scan.lost_links(["amigo del clan"], ["voc:Bienvenido"], {"amigo"}),
                         ["amigo del clan"])


class PeakstarTest(unittest.TestCase):
    """Regression (STATUS A364): Peakstar's 1561421557898423058 in
    "Luna-y-Estrella" genders the player, but no rule flagged it."""

    TEXT = ("Nadie puede negarlo; tú ERES Nerevar Renacido, el Encarnado profetizado. "
            "El Templo te considerará un enemigo. Todos sabrán quién eres. "
            "Debes prepararte y estar listo.")

    def test_a_third_person_taking_the_player_for_something_hits(self) -> None:
        hits = scan.hits_2p(self.TEXT)
        self.assertIn("cop2:te considerará un enemigo", hits)
        for text in ("Te consideran un enemigo.", "Todos te consideraban muerto."):
            self.assertTrue(scan.hits_2p(text), text)

    def test_a_copula_joined_to_its_modal_by_another_infinitive_hits(self) -> None:
        self.assertIn("cop2:Debes prepararte y estar listo", scan.hits_2p(self.TEXT))
        self.assertEqual(scan.hits_2p("Debes descansar y comer algo."), [])
        # A third person's infinitive pair is not the player's.
        self.assertEqual(scan.hits_2p("Él quiere comer y estar tranquilo."), [])


class KeepListTest(unittest.TestCase):
    """A ruled false hit or "unsplit:" line stays out of every scan; a row
    whose line no rule flags is stale (STATUS A364)."""

    def keep(self, text: str) -> keeps.Keeps:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False,
                                         encoding="utf-8") as f:
            f.write(text)
        self.addCleanup(Path(f.name).unlink)
        return keeps.read(f.name, scan.KEEP_COLUMNS)

    def test_a_listed_line_is_kept_out_and_its_row_used(self) -> None:
        kept = self.keep("# id\tnote\n2646028729211589912\tUnsplit: mistaken identity.\n"
                         "1\tFalse hit.\n")
        used: set[keeps.Key] = set()
        self.assertTrue(scan.keep_out(kept, used, "2646028729211589912"))
        self.assertFalse(scan.keep_out(kept, used, "2646028729211589912F"))
        self.assertEqual([row.shown() for row in kept.stale(used)], ["1"])

    def test_the_layer_list_reads(self) -> None:
        from tools.layout import tree
        kept = keeps.read(str(tree().place("core", "player-sex-keep")), scan.KEEP_COLUMNS)
        self.assertIn(("58802741427947025",), kept)

    def run_main(self, found: scan.Scan) -> tuple[int, str]:
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(scan, "scan", return_value=found), \
                contextlib.redirect_stdout(out):
            code = scan.main(["--layer", "core", "--out", str(Path(folder) / "c.tsv")])
        return code, out.getvalue()

    def test_a_stale_row_fails_the_scan(self) -> None:
        kept = self.keep("# id\tnote\n1\tFalse hit.\n")
        code, out = self.run_main(scan.Scan([], Counter(), [], kept.stale(set())))
        self.assertEqual(code, 1)
        self.assertIn("player-sex-scan: stale", out)
        self.assertIn("player-sex-scan: 0 candidates in 0 topics", out)
        self.assertEqual(self.run_main(scan.Scan([], Counter(), [], []))[0], 0)

    def test_a_female_twins_gendered_choice_fails_the_scan(self) -> None:
        # STATUS A379: three twins kept "Soy el Nerevarine" in their labels.
        code, out = self.run_main(scan.Scan([], Counter(), [], [], [
            "Morrowind (es) 548828339314879592F: pc1:Soy el Nerevarine [choice]"]))
        self.assertEqual(code, 1)
        self.assertIn("a female twin's Choice label genders the player: Morrowind (es) "
                      "548828339314879592F", out)
        self.assertIn("player-sex-scan: 0 candidates in 0 topics", out)


class ProtectedTest(unittest.TestCase):
    """A line the record lists name shows before `split` refuses it (STATUS A363)."""

    LISTS = {"spell-nofix": {"dialogueinfo:1397925723839622925"},
             "variety-keep": {"dialogueinfo:14148643117627102"}}

    def test_the_column_names_the_list(self) -> None:
        self.assertEqual(scan.protected_by("1397925723839622925", self.LISTS), "spell-nofix")
        self.assertEqual(scan.protected_by("14148643117627102F", self.LISTS), "variety-keep")
        self.assertEqual(scan.protected_by("5", self.LISTS), "")

    def test_the_row_carries_it_after_speaker_sex(self) -> None:
        cand = scan.Candidate("P", "1", "", "t", "Greeting", 1, "", "", "", [], ["voc:amigo"],
                              [], [], "", "Hola, amigo.", "spell-nofix")
        row = cand.row()
        self.assertEqual(len(row), len(scan.COLUMNS))
        self.assertEqual(row[scan.COLUMNS.index("protected")], "spell-nofix")
        self.assertEqual(scan.COLUMNS[:3], ("plugin", "male_id", "dialogue"))


class SpeakerSexPairTest(unittest.TestCase):
    """A speaker-sex pair is a DECISIONS 274 copy, which aligned.tsv names."""

    @staticmethod
    def lines() -> list[scan.Record]:
        def line(iid: str, prev: str, nxt: str, sex: str) -> scan.Record:
            return {"type": "DialogueInfo", "id": iid, "prev_id": prev, "next_id": nxt,
                    "data": {"dialogue_type": "Greeting", "speaker_sex": sex},
                    "filters": [], "text": "Hola, forastero.", "script_text": ""}
        return [{"type": "Dialogue", "id": "Greeting 6"},
                line("m", "", "f", "Male"), line("f", "m", "x", "Female"),
                line("x", "f", "", "Any")]

    def test_a_copy_aligned_as_sex_copy_and_its_sibling_are_a_pair(self) -> None:
        records = self.lines()
        copies = {("f", "greeting 6")}
        self.assertEqual([scan.speaker_sex_pair(records, pos, "Greeting 6", copies)
                          for pos in (1, 2, 3)], [True, True, False])

    def test_two_vanilla_lines_that_differ_by_speaker_sex_are_not(self) -> None:
        # Regression (STATUS A376): place and filters alone held
        # 5856306951826118985 and four more lines, each with its own English.
        records = self.lines()
        self.assertEqual([scan.speaker_sex_pair(records, pos, "Greeting 6", set())
                          for pos in (1, 2, 3)], [False, False, False])


class ReportTest(unittest.TestCase):
    def test_the_report_names_the_twin_of_each_candidate(self) -> None:
        cand = scan.Candidate("P", "123", "", "t", "Topic", 1, "", "", "", [],
                              ["voc:forastero"], ['"Sí, soy digno."'], ["pc1:soy digno [choice]"],
                              "", "Hola, forastero.")
        rows = scan.report_rows([cand], [])
        self.assertEqual([(r[1], r[2]) for r in rows],
                         [("123F", "text"), ("123F", "script_text")])

    @staticmethod
    def swaps() -> list[player_sex.Swap]:
        return [player_sex.Swap(m, f, re.compile(r"(?<![\w@])" + m + r"(?![\w#])", re.I))
                for m, f in (("mi amigo", "@mi amiga#"), ("amigo", "amiga"))]

    def test_a_choice_only_line_reports_the_words_its_text_drafts(self) -> None:
        # Regression (STATUS A358): 30831231841368617250 hit only in its Choice
        # label ("no estoy seguro"), so its twin got no text item, though the
        # text says "gran amigo", which no hit rule takes.
        cand = scan.Candidate("P", "308", "", "t", "Topic", 1, "", "", "", [], [],
                              ['"no estoy seguro."'], ["pc1:estoy seguro [choice]"], "",
                              "Por favor, gran amigo, ¿no vas a ayudarme?")
        rows = scan.report_rows([cand], self.swaps())
        self.assertEqual([(r[1], r[2], r[3], r[4]) for r in rows],
                         [("308F", "text", "player-sex", "word:amigo"),
                          ("308F", "script_text", "player-sex", "pc1:estoy seguro [choice]")])
        cand.spanish = "Te ayudaré."
        self.assertEqual([r[2] for r in scan.report_rows([cand], self.swaps())],
                         ["script_text"])

    def test_a_reused_id_names_its_topic(self) -> None:
        # Regression (STATUS A358): a bare 1582818284250414443F made
        # batch-extract take the twin ps-p3 had accepted in another topic.
        cand = scan.Candidate("P", "158", "pieles de Marsus Tullius",
                              "pieles de Marsus Tullius", "Topic", 1, "", "", "", [],
                              ["voc:amigo"], [], [], "", "Hola, amigo.")
        self.assertEqual([r[1] for r in scan.report_rows([cand], [])],
                         ["158F@pieles de Marsus Tullius"])


if __name__ == "__main__":
    unittest.main()
