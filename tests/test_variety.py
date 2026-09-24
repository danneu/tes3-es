"""Behavioral tests for the variety matcher."""
from pathlib import Path
import tempfile
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import variety


def reference_lexicon_hits(text: str, lexicon: variety.Lexicon) -> list[tuple[int, int, str]]:
    """The exact matcher without the candidate prefilter."""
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


class LexiconPrefilterTests(unittest.TestCase):
    def test_prefilter_preserves_every_lexicon_family(self) -> None:
        root = Path(__file__).resolve().parents[1]
        lexicon = variety.read_lexicon(str(root / "variety-lexicon.tsv"))
        text = """Cojo una patata. Vale. Venga, chaval. Estoy enfadado y me apetece.
Te echo de menos, gilipollas. Hostia, joder, capullo, esto mola y es guay.
Un majo chulo curra, pilla algo y flipa con un coche cutre y un ordenador.
El vídeo muestra zumo, cerillas, melocotones, judías y alubias. Aparca ya.
Qué follón; estoy cabreado, mosqueado por esa chorrada. Toca las narices.
Vete a tomar por culo. El coste del camarero junto a la cuneta. Ve a por él.
Espera hasta que no quede nada. Has de marcharte. Llevas razón. Va por libre.
Enhorabuena. Algún que otro vendrá. Cuanto antes llegues, antes saldrás.
Ese tío. ¿De qué va esto? ¡Menudo banquete! Cotillean. No tienes buena pinta."""
        self.assertTrue(lexicon.candidate_safe)
        self.assertEqual(sorted(variety.lexicon_hits(text, lexicon)),
                         reference_lexicon_hits(text, lexicon))

    def test_ir_de_and_exclamative_menudo_are_peninsular(self) -> None:
        root = Path(__file__).resolve().parents[1]
        lexicon = variety.read_lexicon(str(root / "variety-lexicon.tsv"))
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
        root = Path(__file__).resolve().parents[1]
        lexicon = variety.read_lexicon(str(root / "variety-lexicon.tsv"))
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

    def test_non_candidate_field_skips_the_exact_rules(self) -> None:
        root = Path(__file__).resolve().parents[1]
        lexicon = variety.read_lexicon(str(root / "variety-lexicon.tsv"))
        text = "Una espada antigua descansa sobre la mesa."
        self.assertEqual(list(variety.lexicon_hits(text, lexicon)), [])
        self.assertEqual(reference_lexicon_hits(text, lexicon), [])

    def test_changed_lexicon_disables_the_checked_in_prefilter(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "lexicon.tsv"
            path.write_text("pattern\tnote\treplacement\nxyzzy\ttest\treplace\n")
            lexicon = variety.read_lexicon(str(path))
        self.assertFalse(lexicon.candidate_safe)
        self.assertEqual(list(variety.lexicon_hits("xyzzy", lexicon)),
                         [(0, 5, "xyzzy")])


if __name__ == "__main__":
    unittest.main()
