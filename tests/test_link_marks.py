import json
import os
import tempfile
import unittest

from tools.links import link_marks  # noqa: E402


def topic(name: str, *lines: tuple[str, str, str]) -> list[dict]:
    """A Dialogue record and its DialogueInfo lines (id, dialogue_type, text)."""
    recs: list[dict] = [{"type": "Dialogue", "id": name, "dialogue_type": "Topic"}]
    for i, dtype, text in lines:
        recs.append({"type": "DialogueInfo", "id": i, "flags": "",
                     "data": {"dialogue_type": dtype}, "speaker_id": "npc", "text": text})
    return recs


class LinkMarksTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.src = os.path.join(self.root, "src", "core")
        os.makedirs(os.path.join(self.src, "31_Dialogue"))
        self.out = os.path.join(self.root, "report.tsv")
        self.keep = os.path.join(self.root, "link-keep.tsv")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, name: str, recs: list[dict]) -> None:
        with open(os.path.join(self.src, "31_Dialogue", name + ".json"), "w", encoding="utf-8") as f:
            json.dump(recs, f, ensure_ascii=False)

    def run_check(self) -> list[dict[str, str]]:
        findings, _, _ = link_marks.check([self.src], None, self.out, self.keep)
        return findings

    def test_mark_before_topic_is_reported_and_verb_first_is_not(self) -> None:
        self.write("Drulene Falen", topic("Drulene Falen"))
        self.write("Greeting 5", topic("Greeting 5",
            ("g1", "Greeting", "¿Drulene Falen sigue teniendo un problema?"),
            ("g2", "Greeting", "¿Sigue Drulene Falen teniendo un problema?"),
            ("g3", "Greeting", "¡Drulene Falen! Qué gusto verte.")))
        found = {(f["id"], f["topic"]) for f in self.run_check()}
        self.assertEqual(found, {("g1", "Drulene Falen"), ("g3", "Drulene Falen")})

    def test_prefix_match_and_own_topic_echo_are_ignored(self) -> None:
        self.write("guardia", topic("guardia"))
        self.write("Contrabando", topic("Contrabando",
            ("c1", "Topic", "¿Contrabando? No sé nada de eso."),
            ("c2", "Topic", "¡GUARDIAS! Este forastero habla de contrabando.")))
        self.write("Greeting 1", topic("Greeting 1",
            ("g1", "Greeting", "¿Contrabando? Aquí no, forastero.")))
        found = {(f["id"], f["topic"]) for f in self.run_check()}
        self.assertEqual(found, {("g1", "Contrabando")})

    def test_topic_linked_elsewhere_in_the_line_is_not_lost(self) -> None:
        self.write("Vivec", topic("Vivec"))
        self.write("Greeting 1", topic("Greeting 1",
            ("g1", "Greeting", "¿Vivec? Sí, Vivec es la ciudad más grande.")))
        self.assertEqual(self.run_check(), [])

    def test_keep_file_hides_a_line_and_counts_stale_rows(self) -> None:
        self.write("Vivec", topic("Vivec"))
        self.write("Greeting 1", topic("Greeting 1",
            ("g1", "Greeting", "¿Vivec? Nunca he estado.")))
        header = "# " + "\t".join(link_marks.KEEP_COLUMNS) + "\n"
        with open(self.keep, "w", encoding="utf-8") as f:
            f.write("# comment\n" + header
                    + "g1\tvivec\tgranted by g0\nzz\tvivec\tstale\n")
        findings, kept, stale = link_marks.check([self.src], None, self.out, self.keep)
        self.assertEqual((findings, kept, len(stale)), ([], 1, 1))
        self.assertEqual(stale[0].stale_line("links"),
                         "links: stale link-keep.tsv:4 zz vivec stale")

    def test_female_twin_takes_its_male_lines_keep_row(self) -> None:
        self.write("lanza", topic("lanza"))
        self.write("Greeting 1", topic("Greeting 1",
            ("g1", "Greeting", "¡Lanza tu hechizo, forastero!"),
            ("g1F", "Greeting", "¡Lanza tu hechizo, forastera!"),
            ("g2F", "Greeting", "¡Lanza tu hechizo, forastera!")))
        with open(self.keep, "w", encoding="utf-8") as f:
            f.write("# " + "\t".join(link_marks.KEEP_COLUMNS) + "\n"
                    + "g1\tlanza\thomonym: the verb\n")
        findings, kept, stale = link_marks.check([self.src], None, self.out, self.keep)
        self.assertEqual(([f["id"] for f in findings], kept, stale), (["g2F"], 2, []))

    def test_report_escapes_newlines(self) -> None:
        self.write("Vivec", topic("Vivec"))
        self.write("Greeting 1", topic("Greeting 1",
            ("g1", "Greeting", "Hola.\r\n¿Vivec? Nunca he estado.")))
        self.run_check()
        with open(self.out, encoding="utf-8") as f:
            lines = f.read().split("\n")
        self.assertEqual(len([line for line in lines if line]), 2)
        self.assertIn("Hola.\\r\\n¿Vivec?", lines[1])


if __name__ == "__main__":
    unittest.main()
