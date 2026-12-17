"""Behavioral tests for the variety matcher."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from tools.repo import ROOT
from tools.checks import variety


def reference_lexicon_hits(text: str, lexicon: variety.Lexicon) -> list[tuple[int, int, str]]:
    """The exact matcher without the gate."""
    seen: set[tuple[int, int]] = set()
    found: list[tuple[int, int, str]] = []
    for regex, _, _ in lexicon:
        for match in regex.finditer(text):
            group = "w" if "w" in regex.groupindex and match.group("w") else 0
            span = match.span(group)
            if span not in seen:
                seen.add(span)
                found.append((*span, match.group(group)))
    return sorted(found)


class GateTests(unittest.TestCase):
    """The vosotros gate is a filter: wherever a rule matches, the gate must."""

    def test_the_vosotros_gate_passes_every_rule_and_word(self) -> None:
        samples = ("Vosotros sabéis", "vuestra casa", "os digo", "llegasteis", "hablabais",
                   "si hablarais", "decidme", "sentaos", "vais", "Id con cuidado",
                   *sorted(variety.BARE_IMP | variety.IMP_REFLEX))
        for text in samples:
            with self.subTest(text=text):
                self.assertTrue(list(variety.scan_vosotros(text)))
                self.assertEqual(list(variety.vosotros_hits(text)),
                                 list(variety.scan_vosotros(text)))
        self.assertEqual(list(variety.vosotros_hits("Una espada antigua.")), [])


class LexiconGateTests(unittest.TestCase):
    def test_gate_preserves_every_lexicon_family(self) -> None:
        root = ROOT
        lexicon = variety.read_lexicon(variety.default_lexicon())
        text = """Cojo una patata. Vale. Venga, chaval. Estoy enfadado y me apetece.
Te echo de menos, gilipollas. Hostia, joder, capullo, esto mola y es guay.
Un majo chulo curra, pilla algo y flipa con un coche cutre y un ordenador.
El vídeo muestra zumo, cerillas, melocotones, judías y alubias. Aparca ya.
Qué follón; estoy cabreado, mosqueado por esa chorrada. Toca las narices.
Vete a tomar por culo. El coste del camarero junto a la cuneta. Ve a por él.
Espera hasta que no quede nada. Has de marcharte. Llevas razón. Va por libre.
Enhorabuena. Algún que otro vendrá. Cuanto antes llegues, antes saldrás.
Ese tío. ¿De qué va esto? ¡Menudo banquete! Cotillean. No tienes buena pinta.
Pásate seguido. Ya no llegan tan seguido."""
        self.assertEqual(sorted(variety.lexicon_hits(text, lexicon)),
                         reference_lexicon_hits(text, lexicon))

    def test_ir_de_and_exclamative_menudo_are_peninsular(self) -> None:
        root = ROOT
        lexicon = variety.read_lexicon(variety.default_lexicon())
        for text, word in (("¿De qué va esto, orco?", "va"),
                           ("No sé de qué iba todo aquello.", "iba"),
                           ("Oh, menuda infección tienes.", "menuda"),
                           ("¡Y menudo banquete!", "menudo"),
                           ("Menuda maravilla de armadura.", "Menuda"),
                           ("Dijo: “menudo lío”.", "menudo")):
            with self.subTest(text=text):
                self.assertEqual([w for _a, _b, w in variety.lexicon_hits(text, lexicon)],
                                 [word])
        for text in ("¿De qué va a servir?", "Lo veo a menudo por aquí.",
                     "¿De qué se trata, orco?", "Es un hombre menudo y callado.",
                     "Por lo menudo del asunto, no importa.",
                     "Asegúrate de que van bien armados.",
                     "Era un hombre menudo pero fuerte.",
                     "Córtalo en trozos menudos para el guiso.",
                     "Lo veo a  menudo por aquí.",
                     "Pasa a\nmenudo."):
            with self.subTest(text=text):
                self.assertEqual(list(variety.lexicon_hits(text, lexicon)), [])

    def test_pinta_for_appearance_is_peninsular(self) -> None:
        root = ROOT
        lexicon = variety.read_lexicon(variety.default_lexicon())
        for text in ("No tienes buena pinta. Deberías ver a un sanador.",
                     "Tienes pinta de aventurero.",
                     "Habla por ahí; si les gusta tu pinta, soltarán la lengua.",
                     "Eso tiene mala pinta, forastero.",
                     "No me gusta la pinta que tiene ese tal Dovor Oren.",
                     "¿Ves a esa gente, con pinta de pobres desamparados?",
                     "Esto tiene toda la pinta de un chiste verde.",
                     "Esto tiene muy mala pinta.",
                     "¡Qué pinta tienes!",
                     "Esa espada tiene una pinta horrible.",
                     "Aquello tuvo pinta de trampa desde el principio.",
                     "Llegó gente de pinta rara al puerto.",
                     "Con esa pinta no te dejan entrar."):
            with self.subTest(text=text):
                self.assertEqual([w for _a, _b, w in variety.lexicon_hits(text, lexicon)],
                                 ["pinta"])
        for text in ("Llegan al pueblo tipos de mala pinta para abastecerse.",
                     "Unas tipas de muy mala pinta.",
                     "Cabalgaba sobre una radiante yegua pinta.",
                     "Ella pinta retratos junto al río.",
                     "El artista que pinta retratos vive en Balmora.",
                     "Un guar con pintas rojas en el lomo.",
                     "Una tela de pintas blancas.",
                     "No te ves bien. Deberías ver a un sanador."):
            with self.subTest(text=text):
                self.assertEqual(list(variety.lexicon_hits(text, lexicon)), [])

    def test_probar_a_before_an_infinitive_is_peninsular(self) -> None:
        lexicon = variety.read_lexicon(variety.default_lexicon())
        for text in ("Prueba a forzar la cerradura del cofre.",
                     "Si no, prueba a preguntar a los libreros.",
                     "Prueba a preguntarles a otros altos elfos.",
                     "Ya probé a abrirla y no pude.",
                     "He probado a hablar con él."):
            with self.subTest(text=text):
                self.assertEqual([w.split()[0].lower() for _a, _b, w
                                  in variety.lexicon_hits(text, lexicon)],
                                 [text.split(" a ")[0].split()[-1].lower()])
        for text in ("Si logras probar a las tribus Urshilaku, serás adalid.",
                     "Pone a prueba a los dunmer en busca de debilidad.",
                     "Tiene que haber pruebas a la vista.",
                     "No le veo fundamento ni pruebas a lo que especula.",
                     "Es probablemente a causa del clima.",
                     "Intenta forzar la cerradura."):
            with self.subTest(text=text):
                self.assertEqual(list(variety.lexicon_hits(text, lexicon)), [])

    def test_seguido_for_often_is_regional(self) -> None:
        lexicon = variety.read_lexicon(variety.default_lexicon())
        for text in ("Pásate seguido y veré si puedo hacerte un buen trato.",
                     "Ya no nos llegan tan seguido como antes.",
                     "Cuando enferman, cosa que pasa seguido, no pueden.",
                     "Ha llegado bastante seguido al Pabellón.",
                     "Viene muy seguido por aquí."):
            with self.subTest(text=text):
                self.assertEqual([w for _a, _b, w in variety.lexicon_hits(text, lexicon)],
                                 ["seguido"])
        for text in ("Si hubieras seguido mi consejo, no estarías aquí.",
                     "Lo he seguido.", "Alguien me ha seguido, ¿verdad?",
                     "Por cuarto día seguido, una niebla roja cubría la ciudad.",
                     "Brotó un brazo, seguido enseguida por un cráneo.",
                     "Un trueno seguido de lluvia.", "Acto seguido, se fue.",
                     "Sigue todo seguido.", "Es muy seguido por los jóvenes.",
                     "Fue seguido."):
            with self.subTest(text=text):
                self.assertEqual(list(variety.lexicon_hits(text, lexicon)), [])

    def test_a_field_with_no_usage_has_no_hit(self) -> None:
        root = ROOT
        lexicon = variety.read_lexicon(variety.default_lexicon())
        text = "Una espada antigua descansa sobre la mesa."
        self.assertEqual(list(variety.lexicon_hits(text, lexicon)), [])
        self.assertEqual(reference_lexicon_hits(text, lexicon), [])

    def test_a_new_row_needs_no_code_change(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lexicon.tsv"
            path.write_text("pattern\tnote\treplacement\nxyzzy\ttest\treplace\n")
            lexicon = variety.read_lexicon(str(path))
        self.assertEqual(list(variety.lexicon_hits("xyzzy", lexicon)),
                         [(0, 5, "xyzzy")])

    def test_a_repeated_text_is_reported_in_every_record(self) -> None:
        # main scans each distinct text once and reports it everywhere.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plugin = root / "plugin"
            plugin.mkdir()
            line = "Coged la espada, os lo ruego."
            records = [{"type": "Book", "id": f"b{n}", "name": name, "text": line}
                       for n, name in enumerate(("Uno", "Dos"))]
            (plugin / "01_Book.json").write_text(json.dumps(records), encoding="utf-8")
            lexicon = root / "lexicon.tsv"
            lexicon.write_text("pattern\tnote\treplacement\ncog\\w+\tcoger\ttomar\n")
            report = root / "variety.tsv"
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                variety.main([str(report), str(plugin), "--lexicon", str(lexicon),
                              "--skip", str(root / "none"), "--keep", str(root / "none")])
            rows = [row.split("\t")[:5] for row in report.read_text().splitlines()[1:]]
        self.assertEqual(rows, [
            ["Book", "b0", "text", "lexicon", "Coged"], ["Book", "b1", "text", "lexicon", "Coged"],
            ["Book", "b0", "text", "vosotros", "Coged"], ["Book", "b1", "text", "vosotros", "Coged"],
            ["Book", "b0", "text", "vosotros", "os"], ["Book", "b1", "text", "vosotros", "os"]])


class FalsePositiveTests(unittest.TestCase):
    """The Tamriel layers' false positives stay quiet and the peninsular use
    beside each still hits (TOOL-0770)."""

    def assert_lexicon(self, quiet: tuple[str, ...], loud: tuple[tuple[str, str], ...]) -> None:
        lexicon = variety.read_lexicon(variety.default_lexicon())
        for text in quiet:
            with self.subTest(text=text):
                self.assertEqual(list(variety.lexicon_hits(text, lexicon)), [])
        for text, word in loud:
            with self.subTest(text=text):
                self.assertIn(word, [w for _a, _b, w in variety.lexicon_hits(text, lexicon)])

    def test_t1_id_and_sed_as_nouns(self) -> None:
        for text in ("Sed de sangre de Molag Bal", "¿Qué fue, sed de sangre, o pura estupidez?",
                     "Sed en verso", "Seco:<BR><BR> Aridez, sed y desecación",
                     "Id Vano", "Id. de la misión: TR_m3_wil_Seer",
                     "ID de los PNJ: TR_m7_Brelyna Saran"):
            with self.subTest(text=text):
                self.assertEqual(list(variety.scan_vosotros(text)), [])
        for text, word in (("Sed fuertes, hermanos.", "Sed"), ("Id con cuidado.", "Id"),
                           ("Id en paz.", "Id"), ("Id y buscadlo.", "Id"),
                           ("¡ID A POR ÉL!", "ID"), ("Id de inmediato.", "Id"),
                           ("Sed de nuevo bienvenidos.", "Sed"),
                           ("Sed en todo momento prudentes.", "Sed")):
            with self.subTest(text=text):
                self.assertIn(word, [w for _a, _b, w in variety.scan_vosotros(text)])

    def test_t3_maja_beside_mortero(self) -> None:
        self.assert_lexicon(
            ("El mortero y la maja son un cuenco y una herramienta.",
             "[Entrega la maja y el mortero.]",
             "¿Acaso sabes usar un mortero y una maja?", "Una maja y mortero."),
            (("Tu hermana es muy maja.", "maja"),))

    def test_t4_vale_as_worth_and_scrip(self) -> None:
        self.assert_lexicon(
            ("Vale de la Compañía Hlaalu (10)", "Recibirás uno de oro por cada vale.",
             "Lleva la cuenta de cuánto vale. Si alguna vez...",
             "Trabaja mucho. Vale cada moneda.", "Paga lo que de verdad vale, y es tuya.",
             "Y mi palabra vale. Como te dije...", "No llevas ningún vale.",
             "que proclamen al mundo lo que aquel vale. Le sirve"),
            (("Vale, nos vemos mañana.", "Vale"), ("Está bien, vale.", "vale"),
             ("¿Vale?", "Vale")))

    def test_t5_hasta_que_no_with_a_real_negation(self) -> None:
        self.assert_lexicon(
            ("los hijos de Belharza, hasta que no quedó ninguno con vida.",
             "miembro a miembro,<BR> hasta que no queda más que<BR> un montón",
             "hasta que no hubo camino que recorrer,", "hasta que no existió tal cosa",
             "crecía ante él hasta que no vio nada más.",
             "hervimos el agua hasta que no le queda nada de sal.",
             "lo pulió hasta que no se distinguía de un ser mortal."),
            (("No me iré hasta que no me pagues.", "hasta que no"),
             ("Esperó hasta que no quedó satisfecho.", "hasta que no"),
             ("No abriré hasta que no se vaya el que nada sabe.", "hasta que no"),
             ("No pararé hasta que no se distinga el camino.", "hasta que no"),
             ("Nadie avanzó hasta que no se distinguió el camino.", "hasta que no")))

    def test_t6_haber_de_needs_an_infinitive(self) -> None:
        self.assert_lexicon(("Hemos encontrado todo lo que había de valor.",),
                            (("Has de marcharte ya.", "marcharte"),
                             ("Ha de cumplir su palabra.", "cumplir"),
                             ("Has de irte ya.", "irte"), ("Ha de ir solo.", "ir")))

    def test_t7_en_cuanto_a_por_que(self) -> None:
        self.assert_lexicon(('En cuanto a por qué Tiber Septim no ha intentado nada,',),
                            (("Ve a por él.", "a por"), ("¿Vas a por qué objeto?", "a por")))

    def test_t8_apetecible_is_an_adjective(self) -> None:
        self.assert_lexicon(("La carne se vuelve más apetecible.",
                             "las bebidas bosmer menos apetecibles"),
                            (("¿Te apetece un trago?", "apetece"),))

    def test_t9_aparcero_is_a_sharecropper(self) -> None:
        self.assert_lexicon(("Yo era granjero, ¿sabes? Aparcero. Un siervo.",),
                            (("Aparca el carro aquí.", "Aparca"),))

    def test_t10_capullo_as_bud_or_cocoon(self) -> None:
        self.assert_lexicon(("como una rosa en capullo.", "se acomodó en su capullo, sin"),
                            (("Eres un capullo.", "capullo"),))

    def test_t11_cojas_after_ser_is_lame(self) -> None:
        self.assert_lexicon(("sean fuertes o sean cojas,<BR> para mí",),
                            (("Coja la espada.", "Coja"), ("Que no cojas eso.", "cojas")))

    def test_t12_pillar_as_plunder_and_pillo_the_noun(self) -> None:
        self.assert_lexicon(("se ganaban la vida saqueando y pillando los asentamientos",
                             "A veces, Endelius es todo un pillo.", "Ese pillo me robó."),
                            (("Te he pillado.", "pillado"), ("Si te pillo, verás.", "pillo"),
                             ("Lo están pillando ahora.", "pillando")))

    def test_t14_por_que_pintas_is_the_verb(self) -> None:
        self.assert_lexicon(("Ely: ¿Por qué pintas cuadros tan sombríos?",),
                            (("¡Qué pinta tienes!", "pinta"),))


class OwnHitsTests(unittest.TestCase):
    """A mod layer's own texts: a kept record is scanned and its row used, so
    the row is not stale; a skipped one is left out (variety.own_hits)."""

    def test_a_kept_own_record_uses_its_row(self) -> None:
        from types import SimpleNamespace as Own
        owns = [Own(location="Book:kept", field="text", spanish="Mirad"),
                Own(location="Book:skip", field="text", spanish="Mirad"),
                Own(location="Book:open", field="text", spanish="Mirad"),
                Own(location="Book:clean", field="text", spanish="Mira")]
        keep = {"book:kept": (1, "Book:kept", "archaic")}
        skip = {"book:kept", "book:skip"}

        def text_hits(text: str) -> list[tuple[int, int, str, str]]:
            return [(0, len(text), text, "vosotros")] if text == "Mirad" else []
        used: set[str] = set()
        rows, skipped = variety.own_hits(owns, skip, keep, text_hits, used)
        self.assertEqual([row[1] for row in rows], ["open"])
        self.assertEqual((skipped, used), (2, {"book:kept"}))


class KeptRowsTests(unittest.TestCase):
    """A `variety-keep` row keeps only the vosotros register: a peninsular
    word in a kept record is reported like any other (variety.kept_rows)."""

    VOS = ("Book", "kept", "text", "vosotros", "Escuchad", "[Escuchad]")
    LEX = ("Book", "kept", "text", "lexicon", "echará de menos", "[echará de menos]")

    def test_a_kept_record_reports_its_lexicon_hits_only(self) -> None:
        used: set[str] = set()
        self.assertEqual(variety.kept_rows([self.VOS, self.LEX], "book:kept", used), [self.LEX])
        self.assertEqual(used, {"book:kept"})

    def test_a_row_with_no_vosotros_left_is_not_used(self) -> None:
        used: set[str] = set()
        self.assertEqual(variety.kept_rows([self.LEX], "book:kept", used), [self.LEX])
        self.assertEqual(used, set())

    def test_a_kept_record_keeps_an_archaic_lexicon_form(self) -> None:
        archaic = ("Book", "kept", "text", variety.ARCHAIC, "han de llegar", "[han de llegar]")
        used: set[str] = set()
        self.assertEqual(variety.kept_rows([archaic, self.LEX], "book:kept", used), [self.LEX])
        self.assertEqual(used, {"book:kept"})

    def test_an_archaic_rule_yields_its_own_category(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "lexicon.tsv"
            path.write_text("pattern\tnote\treplacement\tregister\n"
                            "han de\tbookish\tdeben\tarchaic\n"
                            "echar de menos\tpeninsular\textrañar\n", encoding="utf-8")
            lexicon = variety.read_lexicon(str(path))
        found = [(word, kind) for _a, _b, word, kind
                 in variety.hits("Los días que han de llegar; echar de menos.", lexicon, "lexicon")]
        self.assertEqual(found, [("han de", variety.ARCHAIC), ("echar de menos", "lexicon")])

    def test_an_unknown_register_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "lexicon.tsv"
            path.write_text("han de\tbookish\tdeben\told\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                variety.read_lexicon(str(path))

    def test_a_register_shifted_into_the_replacement_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "lexicon.tsv"
            path.write_text("han de\tbookish, deben\tarchaic\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                variety.read_lexicon(str(path))

    def test_an_unkept_record_reports_everything(self) -> None:
        used: set[str] = set()
        self.assertEqual(variety.kept_rows([self.VOS, self.LEX], None, used),
                         [self.VOS, self.LEX])


class ForeignTests(unittest.TestCase):
    """A hit the record's English holds is not Spanish, unless the Spanish
    uses the word more often than the English does (TOOL-0773)."""

    def hits(self, spanish: str, english: str | None) -> list[str]:
        lexicon = variety.read_lexicon(variety.default_lexicon())
        rows = [("Book", "b", "text", category, word, "")
                for _a, _b, word, category in variety.hits(spanish, lexicon)]
        theirs = {} if english is None else {"book:b": english}
        return [row[4] for row in variety.foreign(rows, {"book:b": spanish},
                                                  lambda _locations: theirs)]

    def test_t2_a_word_of_the_english_is_a_name(self) -> None:
        self.assertEqual(self.hits("El viejo Wheedle se rió. Wheedle sabía.",
                                   "Old Wheedle laughed. Wheedle knew."), [])
        self.assertEqual(self.hits("Greidla", "Greidla"), [])
        self.assertEqual(self.hits("Mola, el sabio, habló.", "Mola, the sage, spoke."), [])
        # Without English, or in another case there, the word still hits.
        self.assertEqual(self.hits("Mola, el sabio, habló.", None), ["Mola"])
        self.assertEqual(self.hits("Esto mola.", "Mola thinks this is cool."), ["mola"])

    def test_t2_a_peninsular_use_beside_the_name_still_hits(self) -> None:
        # "Vale" is the place once in the English; the Spanish's second
        # "Vale" is the interjection. Which one is which, the check cannot
        # tell, so the record keeps every hit of the word.
        self.assertIn("Vale", self.hits("Nos vemos en el Vale. Vale, hasta luego.",
                                         "Meet me in the Vale. Fine, see you."))

    def test_t13_tio_for_uncle_is_kinship(self) -> None:
        self.assertEqual(self.hits("No soporto a ese tío tan pesado.",
                                   "I can't stand that annoying uncle."), [])
        self.assertEqual(self.hits("Ese tío es un pesado.", "That guy is a bore."), ["tío"])

    def test_t13_a_tio_beyond_the_uncles_still_hits(self) -> None:
        self.assertEqual(self.hits("Mi tío dice que ese tío es un pesado.",
                                   "My uncle says that guy is a bore."), ["tío"])

    def test_no_row_reads_no_english(self) -> None:
        def unread(_locations: set[str]) -> dict[str, str]:
            raise AssertionError("read the English with nothing to judge")
        self.assertEqual(variety.foreign([], {}, unread), [])

    def test_a_translation_layer_reads_its_aligned_english(self) -> None:
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "aligned.tsv"
            path.write_text(
                "type\tid\tfield\ten\tes\tsaid\n"
                "Book\tB1\tname\tWheedle\tWheedle\t\n"
                "Book\tB1\ttext\tOld man.\\nWheedle laughed.\tViejo.\t\n"
                "DialogueInfo\t7\ttext\tMy uncle.\tMi tío.\tMy dear uncle.\n"
                "Book\tB2\ttext\tOther.\tOtro.\t\n", encoding="utf-8")
            layout = SimpleNamespace(layer=lambda _name: SimpleNamespace(mod=None),
                                     aligned=lambda _name: path)
            english = variety.english_texts(layout, "core", {"book:b1", "dialogueinfo:7"})
            # The table's escaped line break is read as one, so the name
            # after it is a whole word.
            self.assertEqual(english, {"book:b1": "Wheedle\nOld man.\nWheedle laughed.",
                                       "dialogueinfo:7": "My dear uncle."})
            self.assertTrue(variety.untranslated("Wheedle", "Wheedle, Wheedle",
                                                 english["book:b1"]))
            # Two INFOs of one id under two topics: a row cannot say whose
            # English it is, so neither has any.
            shared = Path(directory) / "shared.tsv"
            shared.write_text(
                "type\tid\tfield\ten\tes\ttopic\n"
                "DialogueInfo\t9\ttext\tThe Vale.\tEl Vale.\tplaces\n"
                "DialogueInfo\t9\ttext\tFine.\tVale.\tgreeting\n", encoding="utf-8")
            two = SimpleNamespace(layer=layout.layer, aligned=lambda _name: shared)
            self.assertEqual(variety.english_texts(two, "core", {"dialogueinfo:9"}), {})
            with contextlib.redirect_stderr(io.StringIO()) as said:
                missing = SimpleNamespace(layer=layout.layer,
                                          aligned=lambda _name: Path(directory) / "none.tsv")
                self.assertEqual(variety.english_texts(missing, "core", {"book:b1"}), {})
            self.assertIn("every hit stands", said.getvalue())


if __name__ == "__main__":
    unittest.main()
