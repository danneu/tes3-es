"""Behavioral tests for the variety matcher."""
import contextlib
import io
import json
from pathlib import Path
import re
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
    """`variety.any_of` is a filter: wherever a rule matches, the gate must."""

    def test_a_top_level_branch_keeps_its_own_start(self) -> None:
        # Factoring the word start out of "BEG foo|bar" must not bind it to "bar".
        gate = variety.any_of([variety.BEG + "foo|bar", variety.BEG + "baz"], 0)
        for text in ("xbar", "foo", "baz"):
            with self.subTest(text=text):
                self.assertIsNotNone(gate.search(text))
        self.assertIsNone(gate.search("xfoo"))

    def test_named_groups_join_and_backreferences_refuse(self) -> None:
        gate = variety.any_of(["(?P<w>uno)", variety.BEG + "(?P<w>dos)"], 0)
        self.assertIsNotNone(gate.search("dos"))
        for pattern in (r"(a)\1", "(?P<w>a)(?P=w)"):
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                variety.any_of([pattern], 0)
        self.assertIsNone(variety.any_of([], 0).search("anything"))

    def test_beg_moves_to_the_front_of_its_lookbehinds(self) -> None:
        beg = variety.BEG
        moved = variety.beg_first(r"(?<!lo que )(?<![(\])])" + beg + "vale")
        self.assertEqual(moved, beg + r"(?<!lo que )(?<![(\])])vale")
        for pattern in (beg + "(?<!x)vale", "(?<!x)vale", "vale" + beg, "(?<!x)" + beg + "*"):
            with self.subTest(pattern=pattern):
                self.assertEqual(variety.beg_first(pattern), pattern)
        rule = r"(?<!lo que )" + beg + r"(?P<w>vale)(?=\s*[.,?!])"
        gate = variety.any_of([rule], re.I)
        self.assertTrue(gate.pattern.startswith(beg))
        for text in ("Vale.", "¿vale?", "lo que vale.", "Esto vale!", "avale.", "vale la pena"):
            with self.subTest(text=text):
                self.assertEqual(gate.search(text) is None, re.search(rule, text, re.I) is None)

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
Ese tío. ¿De qué va esto? ¡Menudo banquete! Cotillean. No tienes buena pinta."""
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

    def test_an_unkept_record_reports_everything(self) -> None:
        used: set[str] = set()
        self.assertEqual(variety.kept_rows([self.VOS, self.LEX], None, used),
                         [self.VOS, self.LEX])

if __name__ == "__main__":
    unittest.main()
