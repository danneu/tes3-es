"""Behavioral coverage for the core reviewed-batch identity boundary."""

import contextlib
from collections.abc import Mapping, Sequence
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from fixture_layers import Declared, build, build_plugins, write

from tools import layout
from tools.edit import batch
from tools.edit import ctx
from tools.links import linkmap, phrase_forms


def declared_rows(*lines: tuple[str, str]) -> phrase_forms.Declared:
    """A `link` row to the topic Bal Ur, absent from the game, on each
    (id, dialogue), as a layer outside the game declares it."""
    return phrase_forms.Declared(
        [linkmap.Row("link", iid, dialogue, "Bal Ur", "", "") for iid, dialogue in lines], {})


class BatchIdentityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "core"
        self.source.mkdir()
        self.lexicon = self.root / "lexicon.tsv"
        self.lexicon.write_text("pattern\tnote\treplacement\n", encoding="utf-8")
        self.skip = self.root / "skip.txt"
        self.skip.write_text("", encoding="utf-8")
        self.report = self.root / "report.tsv"
        self.report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                               "DialogueInfo\treused\ttext\tprose\t\t\n",
                               encoding="utf-8")
        self.aligned = self.root / "aligned.tsv"
        self.output = self.root / "batch.json"
        # No pair table: the real one is never read.
        self.pairs = self.root / "pairs.tsv"
        # No master cell: the real English dumps are never read.
        self.english = self.root / "english.json"
        self.english.write_text("[]", encoding="utf-8")

    def write_records(self, name: str, records: Sequence[Mapping[str, object]]) -> Path:
        path = self.source / name
        path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        return path

    def write_alignment(self, rows: Sequence[Sequence[str]], provenance: bool = False) -> None:
        header = "type\tid\tfield\ten\tes\tmatch\ttopic"
        if provenance:
            header += "\tlayer\tscope\ten_sources\tes_sources"
        self.aligned.write_text(header + "\n" + "\n".join("\t".join(row) for row in rows)
                                + "\n", encoding="utf-8")

    def run_batch(self, *arguments: str | Path) -> tuple[int, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = batch.main(list(map(str, arguments)) + (
                [] if "--english" in arguments else ["--english", str(self.english)]))
        return result, stdout.getvalue() + stderr.getvalue()

    def extract(self, *options: str | Path) -> tuple[int, str]:
        return self.run_batch("extract", self.report, self.output, self.source,
                              "--aligned", self.aligned, "--lexicon", self.lexicon,
                              "--skip", self.skip, "--pairs", self.pairs, *options)

    def apply(self, items: Sequence[Mapping[str, object]], *options: str) -> tuple[int, str]:
        self.output.write_text(json.dumps(items), encoding="utf-8")
        # The test's own tables: the layer's aligned table (24 MB) and pair
        # table cost a scan per apply and hold none of these records.
        if not self.aligned.exists():
            self.write_alignment([])
        return self.run_batch("apply", self.output, self.source,
                              "--lexicon", self.lexicon, "--skip", self.skip,
                              "--aligned", self.aligned, "--pairs", self.pairs, *options)

    @staticmethod
    def dialogue(topic: str, text: str, **extra: str) -> list[dict[str, str]]:
        return [{"type": "Dialogue", "id": topic, "dialogue_type": "Topic"},
                {"type": "DialogueInfo", "id": "reused", "text": text, **extra}]

    def test_extraction_keeps_same_id_twins_separate_by_topic(self) -> None:
        self.write_records("topics.json", self.dialogue("First", "Primero.")
                           + self.dialogue("Second", "Segundo."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "Same English.", "Primero.", "id", "first"],
            ["DialogueInfo", "reused", "text", "Same English.", "Segundo.", "id", "second"],
        ])
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        items = json.loads(self.output.read_text())
        self.assertEqual(len(items), 2)
        by_topic = {item["meta"]["topic"]: item for item in items}
        self.assertEqual(by_topic["First"]["en"], "Same English.")
        self.assertEqual(by_topic["First"]["twins"],
                         [{"id": "reused", "topic": "second", "es": "Segundo."}])
        self.assertEqual(by_topic["Second"]["twins"],
                         [{"id": "reused", "topic": "first", "es": "Primero."}])

    def test_a_twin_keeps_its_stored_id_spelling(self) -> None:
        # The pilot ps-p1 showed female twins as "<M>f": the twins came from
        # the aligned table's lowercased keys.
        self.write_records("topics.json", self.dialogue("First", "Hola, amigo.") + [
            {"type": "DialogueInfo", "id": "reusedF", "text": "Hola, amiga."}])
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "Hello, friend.", "Hola, amigo.", "id", "first"],
            ["DialogueInfo", "reusedF", "text", "Hello, friend.", "Hola, amiga.",
             "player-sex-copy", "first"],
        ])
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertEqual(item["twins"], [{"id": "reusedF", "topic": "first", "es": "Hola, amiga."}])

    def test_a_twins_script_item_carries_the_male_script_and_its_english(self) -> None:
        # The ps-p3 verifiers got an empty English and the male line's text
        # (2798319645206439151F, 1140817346183198607F).
        male_script = 'Choice "Sí, soy digno." 1'
        self.write_records("topics.json", [
            {"type": "Dialogue", "id": "unirte", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "reused", "text": "Bienvenido.",
             "script_text": male_script, "next_id": "reusedF"},
            {"type": "DialogueInfo", "id": "reusedF", "text": "Bienvenida.",
             "script_text": male_script, "prev_id": "reused"}])
        self.report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                               "DialogueInfo\treusedF\tscript_text\tplayer-sex\t\t\n",
                               encoding="utf-8")
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "Welcome.", "Bienvenido.", "id", "unirte"]])
        english = self.root / "Morrowind.json"
        english.write_text(json.dumps([
            {"type": "Dialogue", "id": "join"},
            {"type": "DialogueInfo", "id": "reused", "text": "Welcome.",
             "script_text": 'Choice "Yes, I am worthy." 1'}]), encoding="utf-8")
        result, output = self.run_batch("extract", self.report, self.output, self.source,
                                        "--aligned", self.aligned, "--lexicon", self.lexicon,
                                        "--skip", self.skip, "--english", english,
                                        "--pairs", self.pairs)
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertEqual(item["en"], 'Choice "Yes, I am worthy." 1')
        self.assertEqual(item["pair"], {"half": "female", "other_id": "reused",
                                        "other_es": male_script})
        self.assertEqual(item["protect"], [])

    def test_a_script_item_carries_the_english_script(self) -> None:
        # A voice run's Script items (TOOL-0603) got no English: the aligned
        # table holds no scripts.
        spanish = 'begin Door\nSay "Vo\\Misc\\open.mp3", "Abierta."\nend'
        self.write_records("50_Script.json", [{"type": "Script", "id": "Door", "text": spanish}])
        self.report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                               "Script\tDoor\ttext\tprose\tvoice:G001\t\n", encoding="utf-8")
        self.write_alignment([])
        english = self.root / "Morrowind.json"
        script = 'begin Door\nSay "Vo\\Misc\\open.mp3", "It opens."\nend'
        # tes3conv's layout, which the dump search reads (notes.dump_records).
        english.write_text(json.dumps([{"type": "Script", "id": "Door", "text": script}],
                                      indent=2), encoding="utf-8")
        result, output = self.extract("--english", english)
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertEqual((item["type"], item["field"], item["es"], item["en"]),
                         ("Script", "text", spanish, script))

    def test_a_row_naming_its_topic_selects_that_topics_line_only(self) -> None:
        self.write_records("topics.json", self.dialogue("First", "Primero.")
                           + self.dialogue("Second", "Segundo."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "One.", "Primero.", "id", "first"],
            ["DialogueInfo", "reused", "text", "Two.", "Segundo.", "id", "second"]])
        self.report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                               "DialogueInfo\treused@second\ttext\tprose\t\t\n"
                               "DialogueInfo\treused@Third\ttext\tprose\t\t\n",
                               encoding="utf-8")
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertEqual((item["id"], item["meta"]["topic"], item["es"]),
                         ("reused", "Second", "Segundo."))
        self.assertIn("dialogueinfo:reused@third (no record in that topic)", output.lower())

    def test_an_ids_file_may_name_a_topic(self) -> None:
        self.write_records("topics.json", self.dialogue("First", "Primero.")
                           + self.dialogue("Second", "Segundo."))
        self.write_alignment([])
        ids = self.root / "ids.txt"
        ids.write_text("DialogueInfo:reused@First\n", encoding="utf-8")
        result, output = self.extract("--ids", ids)
        self.assertEqual(result, 0, output)
        self.assertEqual([i["meta"]["topic"] for i in json.loads(self.output.read_text())],
                         ["First"])

    def test_a_player_sex_row_skips_a_twin_an_earlier_run_accepted(self) -> None:
        # Regression (STATUS A358): the bare report id 1582818284250414443F
        # took the twin ps-p3 had accepted in "Marsus Tullius" along with the
        # new draft in "pieles de Marsus Tullius".
        plugin = self.source / "Morrowind (es)" / "31_Dialogue"
        plugin.mkdir(parents=True)
        records: list[dict[str, str]] = []
        for topic in ("Marsus Tullius", "pieles de Marsus Tullius"):
            records += [{"type": "Dialogue", "id": topic, "dialogue_type": "Topic"},
                        {"type": "DialogueInfo", "id": "158", "text": "Hola, amigo.",
                         "next_id": "158F"},
                        {"type": "DialogueInfo", "id": "158F", "text": "Hola, amiga.",
                         "prev_id": "158"}]
        (plugin / "topics.json").write_text(json.dumps(records, ensure_ascii=False),
                                            encoding="utf-8")
        self.pairs.write_text(
            "# plugin\tmale_id\tdialogue\tmale\tfemale\tstate\tnote\n"
            "Morrowind (es)\t158\tMarsus Tullius\ta\tb\taccepted\tDECISIONS 388\n"
            "Morrowind (es)\t158\tpieles de Marsus Tullius\ta\tb\tdraft\tDECISIONS 388\n",
            encoding="utf-8")
        self.write_alignment([])
        self.report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                               "DialogueInfo\t158F\ttext\tplayer-sex\tvoc:amigo\t\n",
                               encoding="utf-8")
        source = self.source / "Morrowind (es)"
        result, output = self.run_batch("extract", self.report, self.output, source,
                                        "--aligned", self.aligned, "--lexicon", self.lexicon,
                                        "--skip", self.skip, "--pairs", self.pairs,
                                        "--no-context")
        self.assertEqual(result, 0, output)
        self.assertEqual([i["meta"]["topic"] for i in json.loads(self.output.read_text())],
                         ["pieles de Marsus Tullius"])
        self.assertIn("1 player-sex items skipped", output)
        # Another pass's row still takes the accepted twin.
        self.report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                               "DialogueInfo\t158F@Marsus Tullius\ttext\tprose\t\t\n",
                               encoding="utf-8")
        result, output = self.run_batch("extract", self.report, self.output, source,
                                        "--aligned", self.aligned, "--lexicon", self.lexicon,
                                        "--skip", self.skip, "--pairs", self.pairs,
                                        "--no-context")
        self.assertEqual(result, 0, output)
        self.assertEqual([i["meta"]["topic"] for i in json.loads(self.output.read_text())],
                         ["Marsus Tullius"])

    def test_extraction_turns_a_stray_category_into_unprotect(self) -> None:
        """A "stray:<topic_es>" row names the link the rewrite is to remove."""
        self.report.write_text(
            "type\tid\tfield\tcategory\tmatch\tsnippet\n"
            "DialogueInfo\treused\ttext\tstray:contrabando\tsmuggling\t\n"
            "DialogueInfo\treused\ttext\tmissing:Talk\thabla conmigo\t\n",
            encoding="utf-8")
        self.write_records("topics.json",
                           self.dialogue("First", "Hablé del contrabando."))
        self.write_alignment([["DialogueInfo", "reused", "text",
                               "I spoke of it.", "Hablé del contrabando.",
                               "id", "first"]])
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertEqual(item["unprotect"], ["contrabando"])
        self.assertEqual(item["flags"], ["stray:contrabando:smuggling",
                                         "missing:Talk:habla conmigo"])

    def test_extraction_omits_unprotect_when_nothing_is_stray(self) -> None:
        self.report.write_text(
            "type\tid\tfield\tcategory\tmatch\tsnippet\n"
            "DialogueInfo\treused\ttext\tmissing:Talk\thabla conmigo\t\n",
            encoding="utf-8")
        self.write_records("topics.json", self.dialogue("First", "Primero."))
        self.write_alignment([["DialogueInfo", "reused", "text", "First.",
                               "Primero.", "id", "first"]])
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertNotIn("unprotect", item)

    def test_application_changes_only_selected_topic_in_every_copy(self) -> None:
        records = self.dialogue("First", "Primero.")
        first = self.write_records("topics.json", records + self.dialogue("Second", "Segundo."))
        second = self.write_records("copy.json", records)
        item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                "es_new": "Nuevo.", "meta": {"topic": "first", "layer": "core", "scope": "core"}}
        before = first.read_bytes(), second.read_bytes()
        result, output = self.apply([item], "--dry-run")
        self.assertEqual(result, 0, output)
        self.assertEqual((first.read_bytes(), second.read_bytes()), before)
        result, output = self.apply([item])
        self.assertEqual(result, 0, output)
        self.assertEqual([r["text"] for r in json.loads(first.read_text()) if r["type"] == "DialogueInfo"],
                         ["Nuevo.", "Segundo."])
        self.assertEqual(json.loads(second.read_text())[1]["text"], "Nuevo.")

    def test_a_file_with_player_sex_verdicts_applies_only_through_finish(self) -> None:
        """TOOLING 429 left a gap: a bare apply wrote a verified file and
        dropped its verifiers' verdicts. Only `just run finish` writes them."""
        path = self.write_records("topics.json", self.dialogue("First", "Primero."))
        item = {"type": "DialogueInfo", "id": "reused", "field": "text", "es_new": "Nuevo.",
                "meta": {"topic": "First"}, "player_sex": {"verdict": "none"}}
        before = path.read_bytes()
        for options in ((), ("--force",)):
            with self.subTest(options=options):
                result, output = self.apply([item], *options)
                self.assertEqual(result, 1, output)
                self.assertIn("1 items carry a player-sex verdict", output)
                self.assertIn("just run finish", output)
                self.assertEqual(path.read_bytes(), before)
        result, output = self.apply([item], "--dry-run")
        self.assertEqual(result, 0, output)
        result, output = self.apply([item], "--from-finish")
        self.assertEqual(result, 0, output)
        self.assertEqual(json.loads(path.read_text())[1]["text"], "Nuevo.")

    def test_ambiguous_target_refuses_entire_batch_even_with_force(self) -> None:
        path = self.write_records("topics.json", self.dialogue("First", "Primero.")
                                  + self.dialogue("Second", "Segundo."))
        before = path.read_bytes()
        base = {"type": "DialogueInfo", "id": "reused", "field": "text", "es_new": "Nuevo."}
        result, output = self.apply([{**base, "meta": {"topic": "First"}}, base], "--force")
        self.assertEqual(result, 1, output)
        self.assertIn("meta.topic", output)
        self.assertEqual(path.read_bytes(), before)

    def test_a_listed_record_is_refused_even_with_force(self) -> None:
        # Regression (STATUS A364): Beauchamp's Choice label went into a
        # spell-nofix line through `batch-apply`, which read no list.
        path = self.write_records("topics.json", self.dialogue("First", "Primero."))
        before = path.read_bytes()
        self.skip.write_text("DialogueInfo:reused  # deliberate stutter\n", encoding="utf-8")
        item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                "es_new": "Nuevo.", "meta": {"topic": "First"}}
        result, output = self.apply([item], "--force")
        self.assertEqual(result, 1, output)
        self.assertIn("--allow-protected reused", output)
        self.assertEqual(path.read_bytes(), before)

    def test_a_twin_is_listed_through_its_male_line(self) -> None:
        records: list[dict[str, str]] = [
            {"type": "Dialogue", "id": "First", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "10F", "text": "Hola."}]
        path = self.write_records("topics.json", records)
        before = path.read_bytes()
        self.skip.write_text("DialogueInfo:10  # the male line's row\n", encoding="utf-8")
        item = {"type": "DialogueInfo", "id": "10F", "field": "text", "es_new": "Hola, amiga.",
                "meta": {"topic": "First"}}
        result, output = self.apply([item])
        self.assertEqual(result, 1, output)
        self.assertIn("dialogueinfo:10;", output)
        self.assertEqual(path.read_bytes(), before)
        result, output = self.apply([item], "--allow-protected", "10F")
        self.assertEqual(result, 0, output)
        self.assertEqual(json.loads(path.read_text())[1]["text"], "Hola, amiga.")

    def test_a_twin_that_keeps_a_masculine_article_is_refused(self) -> None:
        # STATUS A384: seven twins read "a un asesina tan vil" and no check
        # caught it before the verifiers.
        self.write_records("topics.json", [
            {"type": "Dialogue", "id": "First", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "10", "text": "No ayudo a un asesino tan vil."},
            {"type": "DialogueInfo", "id": "10F", "text": "No ayudo a un asesino tan vil."}])
        item = {"type": "DialogueInfo", "id": "10F", "field": "text",
                "es_new": "No ayudo a un asesina tan vil.", "meta": {"topic": "First"}}
        result, output = self.apply([item], "--dry-run")
        self.assertEqual(result, 1, output)
        self.assertIn('"un asesina"', output)
        result, output = self.apply([{**item, "es_new": "No ayudo a una asesina tan vil."}],
                                    "--dry-run")
        self.assertEqual(result, 0, output)

    def test_a_batch_that_makes_a_pair_identical_is_refused(self) -> None:
        # The release audit (2026-10-23): a dry run passed such a pair and
        # only `just run finish` found it.
        self.write_records("topics.json", [
            {"type": "Dialogue", "id": "First", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "10", "text": "Eres un héroe."},
            {"type": "DialogueInfo", "id": "10F", "text": "Eres una heroína."}])
        pairs = ("--pairs", str(self.pairs))
        twin = {"type": "DialogueInfo", "id": "10F", "field": "text",
                "es_new": "Eres un héroe.", "meta": {"topic": "First"}}
        male = {"type": "DialogueInfo", "id": "10", "field": "text",
                "es_new": "Eres una heroína.", "meta": {"topic": "First"}}
        for items in ([twin], [male], [{**male, "es_new": "Te admiro."},
                                       {**twin, "es_new": "Te admiro."}]):
            result, output = self.apply(items, "--dry-run", *pairs)
            self.assertEqual(result, 1, (items, output))
            self.assertIn("saying what its male line says", output)
        for note in ("unsplit: the line does not gender her", "identical: no word genders her"):
            result, output = self.apply([{**twin, "note": note}], "--dry-run", *pairs)
            self.assertEqual(result, 0, (note, output))
        result, output = self.apply([{**twin, "es_new": "Eres toda una heroína."}],
                                    "--dry-run", *pairs)
        self.assertEqual(result, 0, output)
        self.pairs.write_text("# plugin\tmale_id\tdialogue\tmale\tfemale\tstate\tnote\n"
                              "core\t10\t\taaaaaaaaaaaa\tbbbbbbbbbbbb\taccepted\t"
                              "identical: no word genders her\n", encoding="utf-8")
        result, output = self.apply([twin], "--dry-run", *pairs)
        self.assertEqual(result, 0, output)

    def test_an_allowed_id_no_item_edits_as_protected_is_refused(self) -> None:
        path = self.write_records("topics.json", self.dialogue("First", "Primero."))
        before = path.read_bytes()
        item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                "es_new": "Nuevo.", "meta": {"topic": "First"}}
        result, output = self.apply([item], "--allow-protected", "reused", "--force")
        self.assertEqual(result, 1, output)
        self.assertIn("--allow-protected reused: no item of the batch edits", output)
        self.assertEqual(path.read_bytes(), before)

    def test_conflicting_english_copies_are_not_arbitrarily_selected(self) -> None:
        self.write_records("topic.json", self.dialogue("First", "Primero."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "One.", "Primero.", "id", "first"],
            ["DialogueInfo", "reused", "text", "Another.", "Primero.", "id", "first"],
        ])
        result, output = self.extract()
        self.assertEqual(result, 1, output)
        self.assertIn("conflicting English", output)
        self.assertFalse(self.output.exists())

    def test_core_provenance_keeps_disagreeing_spanish_copies_visible(self) -> None:
        first = self.write_records("first.json", self.dialogue("First", "Uno."))
        second = self.write_records("second.json", self.dialogue("First", "Dos."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "Same English.", text, "id", "first",
             "core", "core", '["master.json"]', json.dumps([str(path)])]
            for text, path in (("Uno.", first), ("Dos.", second))
        ], provenance=True)
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        items = json.loads(self.output.read_text())
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["en"], "Same English.")
        self.assertEqual(items[0]["meta"]["copies"], 2)
        self.assertTrue(items[0]["meta"]["copies_disagree"])
        self.assertEqual(set(items[0]["meta"]["copy_texts"]), {"Uno.", "Dos."})

    def test_matching_first_copy_does_not_skip_changes_to_other_copies(self) -> None:
        first = self.write_records("first.json", self.dialogue("First", "Nuevo."))
        second = self.write_records("second.json", self.dialogue("First", "Anterior."))
        item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                "es_new": "Nuevo.", "meta": {"topic": "first"}}
        result, output = self.apply([item])
        self.assertEqual(result, 0, output)
        self.assertEqual(json.loads(first.read_text())[1]["text"], "Nuevo.")
        self.assertEqual(json.loads(second.read_text())[1]["text"], "Nuevo.")

    def test_matching_copy_does_not_bypass_checks_on_copy_that_changes(self) -> None:
        first = self.write_records("first.json", self.dialogue("First", "Nuevo."))
        second = self.write_records("second.json", self.dialogue("First", "Anterior %PCName."))
        before = first.read_bytes(), second.read_bytes()
        item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                "es_new": "Nuevo.", "meta": {"topic": "first"}}
        result, output = self.apply([item])
        self.assertEqual(result, 1, output)
        self.assertIn("placeholders changed", output)
        self.assertEqual((first.read_bytes(), second.read_bytes()), before)

    def test_only_the_archaic_register_note_keeps_variety_hits(self) -> None:
        self.write_records("topic.json", self.dialogue("First", "Venid aquí."))
        for note, result_wanted in (("keeps the male line's wording", 1),
                                    ("keeps: a twin of 1234", 1),
                                    ("the prayer keeps vosotros", 1),
                                    ("keeps archaic register: a quoted prayer", 0),
                                    ("Two fixes. Keeps archaic register: a quoted prayer", 0)):
            item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                    "es_new": "Vosotros, venid aquí.", "note": note, "meta": {"topic": "first"}}
            result, output = self.apply([item], "--dry-run")
            self.assertEqual(result, result_wanted, (note, output))
            if result_wanted:
                self.assertIn("variety hits remain", output)

    def test_a_kept_record_keeps_vosotros_but_not_a_peninsular_word(self) -> None:
        from tools.checks import variety
        self.lexicon.write_text("pattern\tnote\treplacement\n"
                                "(?<![^\\W\\d_])ech\\w+\\s+de\\s+menos\techar de menos\textrañar\n",
                                encoding="utf-8")
        lexicon = variety.read_lexicon([str(self.lexicon)])
        item = {"type": "Book", "id": "kept", "field": "text", "es_new": "Escuchad: nadie me extrañará."}
        fails, _warns, _noop = batch.check_item(item, "Escuchad.", None, lexicon, kept=True)
        self.assertEqual(fails, [])
        item["es_new"] = "Escuchad: nadie me echará de menos."
        fails, _warns, _noop = batch.check_item(item, "Escuchad.", None, lexicon, kept=True)
        self.assertEqual(fails, ["variety hits remain: lexicon:echará de menos"])
        item["es_new"] = "Escuchad: nadie me extrañará."
        fails, _warns, _noop = batch.check_item(item, "Escuchad.", None, lexicon)
        self.assertEqual(fails, ["variety hits remain: vosotros:Escuchad"])

    def test_a_word_the_english_holds_is_no_variety_hit(self) -> None:
        # As the report has it (TOOL-0773): a name, and "tío" for uncle.
        from tools.checks import variety
        lexicon = variety.read_lexicon(variety.default_lexicon())
        item = {"type": "Book", "id": "b", "field": "text",
                "es_new": "Wheedle llegó. Ese tío tan pesado.",
                "en": "Wheedle came. That annoying uncle."}
        fails, _warns, _noop = batch.check_item(item, "Viejo texto.", None, lexicon)
        self.assertEqual(fails, [])
        item["en"] = "He came. That annoying man."
        fails, _warns, _noop = batch.check_item(item, "Viejo texto.", None, lexicon)
        self.assertEqual(fails, ["variety hits remain: lexicon:tío, vosotros:Wheedle"])

    def test_ungluing_a_placeholder_plural_needs_no_force(self) -> None:
        # The engine reads "%PCRaces" as %PCRace and a letter "s".
        path = self.write_records("topic.json", self.dialogue("First", "Más %PCRaces como tú."))
        item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                "es_new": "Más gente como tú, %PCRace.", "meta": {"topic": "first"}}
        result, output = self.apply([item])
        self.assertEqual(result, 0, output)
        self.assertEqual(json.loads(path.read_text())[1]["text"], "Más gente como tú, %PCRace.")

    def test_a_new_glued_placeholder_fails(self) -> None:
        path = self.write_records("topic.json", self.dialogue("First", "Más gente, %PCRace."))
        before = path.read_bytes()
        item = {"type": "DialogueInfo", "id": "reused", "field": "text",
                "es_new": "Más %PCRaces.", "meta": {"topic": "first"}}
        result, output = self.apply([item])
        self.assertEqual(result, 1, output)
        self.assertIn("letters glued to a placeholder: %PCRaces", output)
        self.assertEqual(path.read_bytes(), before)

    def test_missing_topic_alignment_never_borrows_another_topic(self) -> None:
        self.write_records("topic.json", self.dialogue("First", "Primero."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "Wrong topic.", "Segundo.", "id", "second"],
        ])
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        self.assertEqual(json.loads(self.output.read_text())[0]["en"], "")

    def test_non_core_alignment_and_items_fail_closed(self) -> None:
        path = self.write_records("topic.json", self.dialogue("First", "Primero."))
        self.write_alignment([
            ["DialogueInfo", "reused", "text", "One.", "Primero.", "id", "first",
             "core", "core", '["master.json"]', '["core/topic.json"]'],
            ["DialogueInfo", "reused", "text", "Two.", "Primero.", "id", "first",
             "mod", "core", '["mod.json"]', '["mod/topic.json"]'],
        ], provenance=True)
        result, output = self.extract()
        self.assertEqual(result, 1, output)
        self.assertFalse(self.output.exists())
        before = path.read_bytes()
        for meta in ({"layer": "mod"}, {"scope": "mod"}):
            result, output = self.apply([{"type": "DialogueInfo", "id": "reused", "field": "text",
                                         "es_new": "Nuevo.", "meta": {"topic": "first", **meta}}],
                                        "--force")
            self.assertEqual(result, 1, output)
            self.assertIn("only core batches", output)
            self.assertEqual(path.read_bytes(), before)


class ContextBundleTests(unittest.TestCase):
    """extract bundles ctx's dialogue sections; apply never reads them."""

    setUp = BatchIdentityTests.setUp
    write_records = BatchIdentityTests.write_records
    write_alignment = BatchIdentityTests.write_alignment
    run_batch = BatchIdentityTests.run_batch
    apply = BatchIdentityTests.apply

    QUEST_FILTER = {"filter_type": "Journal", "id": "MS_Quest", "function": "JournalType",
                    "comparison": "GreaterEqual", "value": {"type": "Integer", "data": 10}}

    def quest(self) -> None:
        """A journal and a topic whose second line is filtered on it."""
        self.write_records("10_quest.json", [
            {"type": "Dialogue", "id": "MS_Quest", "dialogue_type": "Journal"},
            {"type": "DialogueInfo", "id": "j10", "text": "Hablé con Fargoth.",
             "data": {"dialogue_type": "Journal", "disposition": 10}},
        ])
        self.write_records("20_topic.json", [
            {"type": "Dialogue", "id": "contrabando", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "a1", "text": "Primera línea.",
             "speaker_id": "fargoth"},
            {"type": "DialogueInfo", "id": "a2", "text": "Segunda línea.",
             "speaker_id": "fargoth", "filters": [self.QUEST_FILTER],
             "data": {"speaker_sex": "Male", "disposition": 30}},
        ])
        self.write_alignment([
            ["DialogueInfo", "j10", "text", "I spoke with Fargoth.", "Hablé con Fargoth.",
             "id", "MS_Quest"],
            ["DialogueInfo", "a1", "text", "First line.", "Primera línea.", "id", "contrabando"],
            ["DialogueInfo", "a2", "text", "Second line.", "Segunda línea.", "id", "contrabando"],
        ])
        self.report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                               "DialogueInfo\ta2\ttext\tprose\t\t\n", encoding="utf-8")

    def extract(self, *options: str) -> tuple[int, str]:
        return self.run_batch("extract", self.report, self.output, self.source,
                              "--aligned", self.aligned, "--lexicon", self.lexicon,
                              "--skip", self.skip, "--pairs", self.pairs, *options)

    def test_a_dialogue_item_carries_what_ctx_shows_and_its_journals_beside_it(self) -> None:
        self.quest()
        result, output = self.extract("--chunk", "1")
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertEqual(item["context"], {
            "speaker": "fargoth  sex=Male disposition>=30",
            "filters": ["journal 'MS_Quest' >= 10"],
            "journals": ["MS_Quest"],
            "neighbours": {"prev": {"id": "a1", "speaker": "fargoth",
                                    "en": "First line.", "es": "Primera línea."}},
        })
        journals = {"MS_Quest": {"in_src": True, "entries": [
            {"index": 10, "en": "I spoke with Fargoth.", "es": "Hablé con Fargoth."}]}}
        self.assertEqual(json.loads((self.root / "batch.journals.json").read_text()), journals)
        # Each chunk is self-contained: its own journals sit beside it.
        chunk, = json.loads((self.root / "batch.000.json").read_text())
        self.assertEqual(chunk, item)
        self.assertEqual(json.loads((self.root / "batch.000.journals.json").read_text()),
                         journals)

    def test_the_bundle_is_ctx_s_own_dialogue_context(self) -> None:
        """One definition: extract adds nothing ctx does not compute."""
        self.quest()
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        tree = ctx.Src([str(self.source)])
        rec = next(r for _p, r in ctx.load_src([str(self.source)]) if r.get("id") == "a2")
        rows, digest = ctx.read_snapshot(self.aligned)
        found = ctx.dialogue_context(rec, "a2", "contrabando", "Second line.", tree,
                                     ctx.english_lookup(rows), str(self.aligned), digest)
        self.assertEqual(found.pop("topic"), "contrabando (Topic)")
        found["journals"] = [one["name"] for one in found["journals"]]
        self.assertEqual(item["context"], found)

    def test_a_spoken_line_carries_who_hears_it_in_each_build(self) -> None:
        self.quest()
        asked: list[set[tuple[str, str]]] = []

        class Hearing:
            def line(self, topic: str, iid: str) -> str | None:
                return f"core: male; bundle: female ({topic} {iid})"

        def hearing(_args: object, lines: set[tuple[str, str]]) -> Hearing:
            asked.append(lines)
            return Hearing()

        with mock.patch.object(batch, "layer_hearing", hearing):
            result, output = self.extract()
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertEqual(item["context"]["audience"], "core: male; bundle: female (contrabando a2)")
        self.assertEqual(asked, [{("contrabando", "a2")}])

    def test_a_batch_over_other_directories_than_the_layer_s_gets_no_audience(self) -> None:
        self.quest()
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertNotIn("audience", item["context"])

    def test_a_book_gets_no_context_and_no_journals_file(self) -> None:
        self.write_records("30_book.json", [
            {"type": "Book", "id": "bk_a", "name": "Un libro", "text": "Texto del libro."}])
        self.write_alignment([["Book", "bk_a", "text", "Book text.", "Texto del libro.", "id", ""]])
        self.report.write_text("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                               "Book\tbk_a\ttext\tprose\t\t\n", encoding="utf-8")
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertNotIn("context", item)
        self.assertFalse((self.root / "batch.journals.json").exists())

    def test_no_context_leaves_the_item_as_before_and_removes_a_stale_journals_file(self) -> None:
        self.quest()
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        self.assertTrue((self.root / "batch.journals.json").exists())
        result, output = self.extract("--no-context")
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertNotIn("context", item)
        self.assertFalse((self.root / "batch.journals.json").exists())

    def test_apply_reads_the_same_item_alike_with_or_without_context(self) -> None:
        self.quest()
        result, output = self.extract()
        self.assertEqual(result, 0, output)
        item, = json.loads(self.output.read_text())
        self.assertIn("context", item)
        bare = {k: v for k, v in item.items() if k != "context"}
        topic = self.source / "20_topic.json"
        before = topic.read_bytes()
        runs = [self.apply([{**shape, "es_new": "Segunda línea, nueva."}], "--dry-run")
                for shape in (item, bare)]
        self.assertEqual(runs[0], runs[1])
        self.assertEqual(runs[0][0], 0, runs[0][1])
        self.assertEqual(topic.read_bytes(), before)
        result, output = self.apply([{**item, "es_new": "Segunda línea, nueva."}])
        self.assertEqual(result, 0, output)
        self.assertEqual([r.get("text") for r in json.loads(topic.read_text())][1:],
                         ["Primera línea.", "Segunda línea, nueva."])


class ShownCellTests(unittest.TestCase):
    """A writer sees the cell name the player sees beside the master's."""

    REC = {"type": "DialogueInfo", "speaker_cell": "Skaal Village", "data": {}}
    SHOWN = {"skaal village": "Poblado Skaal", "solstheim": "Solstheim"}

    def test_batch_meta_names_the_shown_cell(self) -> None:
        meta = batch.meta_for(self.REC, "nieve", "Topic", 1, self.SHOWN)
        self.assertEqual((meta["cell"], meta["cell_shown"]), ("Skaal Village", "Poblado Skaal"))

    def test_batch_meta_leaves_out_a_cell_shown_as_is(self) -> None:
        meta = batch.meta_for({**self.REC, "speaker_cell": "Solstheim"}, "nieve", "Topic", 1,
                              self.SHOWN)
        self.assertNotIn("cell_shown", meta)

    def test_ctx_speaker_line_names_the_shown_cell(self) -> None:
        self.assertEqual(ctx.speaker_line(self.REC, self.SHOWN),
                         "(anyone)  cell='Skaal Village' (shown 'Poblado Skaal')")
        self.assertEqual(ctx.speaker_line(self.REC), "(anyone)  cell='Skaal Village'")


class TopicLinkCheckTests(unittest.TestCase):
    """The link check reads the record, and matches the way the engine does."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "core"
        self.source.mkdir()
        self.lexicon = self.root / "lexicon.tsv"
        self.lexicon.write_text("pattern\tnote\treplacement\n", encoding="utf-8")
        self.batch = self.root / "batch.json"
        # Header only: the layer's aligned table holds none of these records.
        self.aligned = self.root / "aligned.tsv"
        self.aligned.write_text("type\tid\tfield\ten\tes\tmatch\ttopic\n", encoding="utf-8")
        # No master cell: the real English dumps are never read.
        self.english = self.root / "english.json"
        self.english.write_text("[]", encoding="utf-8")

    def write_records(self, name: str, records: Sequence[Mapping[str, object]]) -> Path:
        path = self.source / name
        path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        return path

    def journal(self, text: str, **extra: object) -> Path:
        """One journal quest with a single entry, plus two linkable topics."""
        self.write_records("00_topics.json", [
            {"type": "Dialogue", "id": "escondrijo de Fargoth", "dialogue_type": "Topic"},
            {"type": "Dialogue", "id": "gremio de luchadores", "dialogue_type": "Topic"},
            {"type": "Dialogue", "id": "maestro del gremio", "dialogue_type": "Topic"},
            {"type": "Dialogue", "id": "sanador", "dialogue_type": "Topic"},
            {"type": "Dialogue", "id": "entrega", "dialogue_type": "Topic"},
        ])
        return self.write_records("10_quest.json", [
            {"type": "Dialogue", "id": "MS_Lookout", "dialogue_type": "Journal"},
            {"type": "DialogueInfo", "id": "entry", "text": text,
             "data": {"dialogue_type": "Journal"}, **extra},
        ])

    def apply(self, es_new: str, *options: str) -> tuple[int, str]:
        """Apply an item with no meta at all, the way a rewrite writes it."""
        self.batch.write_text(json.dumps([{"type": "DialogueInfo", "id": "entry",
                                           "field": "text", "es_new": es_new}]),
                              encoding="utf-8")
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = batch.main(["apply", str(self.batch), str(self.source),
                                 "--lexicon", str(self.lexicon),
                                 "--aligned", str(self.aligned),
                                 "--pairs", str(self.root / "pairs.tsv"),
                                 "--english", str(self.english), *options])
        return result, stdout.getvalue() + stderr.getvalue()

    def test_quest_name_record_without_meta_is_not_link_checked(self) -> None:
        path = self.journal("Escondrijo de Fargoth", quest_state="Name")
        result, output = self.apply("El escondite de Fargoth")
        self.assertEqual(result, 0, output)
        self.assertNotIn("topic links dropped", output)
        self.assertEqual(json.loads(path.read_text())[1]["text"],
                         "El escondite de Fargoth")

    def test_entry_body_without_meta_still_fails_on_a_dropped_topic(self) -> None:
        path = self.journal("Escondrijo de Fargoth", quest_state="Finished")
        before = path.read_bytes()
        result, output = self.apply("El escondite de Fargoth")
        self.assertEqual(result, 1, output)
        self.assertIn("topic links dropped: escondrijo de fargoth", output)
        self.assertEqual(path.read_bytes(), before)

    def test_a_topic_inside_a_longer_match_is_not_reported_dropped(self) -> None:
        # "gremio de luchadores" is longer than "maestro del gremio", so the
        # engine links it in both texts; only protect's old leftmost rule
        # saw it disappear.
        path = self.journal("Me ascendió a maestro de el Gremio de Luchadores.",
                            quest_state="Finished")
        result, output = self.apply("Me ascendió a maestro del Gremio de Luchadores.")
        self.assertEqual(result, 0, output)
        self.assertNotIn("topic links dropped", output)
        self.assertEqual(json.loads(path.read_text())[1]["text"],
                         "Me ascendió a maestro del Gremio de Luchadores.")

    def test_a_topic_still_linking_as_a_prefix_is_not_reported_dropped(self) -> None:
        # "sanador" is a whole word in the old text, so it is protected; the
        # engine keeps linking it inside "sanadora", so nothing is lost.
        self.journal("Debo hablar con el sanador.", quest_state="Finished")
        result, output = self.apply("Debo hablar con la sanadora.")
        self.assertEqual(result, 0, output)
        self.assertNotIn("topic links dropped", output)

    def test_a_prefix_only_link_in_the_old_text_is_not_protected(self) -> None:
        # "entrega" only linked by accident inside "entregado": policy does
        # not protect it, so rewording the verb is not a failure.
        path = self.journal("Me ha entregado una calavera.",
                            quest_state="Finished")
        result, output = self.apply("Me entregó una calavera.")
        self.assertEqual(result, 0, output)
        self.assertNotIn("topic links dropped", output)
        self.assertEqual(json.loads(path.read_text())[1]["text"],
                         "Me entregó una calavera.")

    def test_a_whole_word_link_that_really_goes_still_fails(self) -> None:
        path = self.journal("Espero la entrega de la calavera.",
                            quest_state="Finished")
        before = path.read_bytes()
        result, output = self.apply("Espero el envío de la calavera.")
        self.assertEqual(result, 1, output)
        self.assertIn("topic links dropped: entrega", output)
        self.assertEqual(path.read_bytes(), before)

    def test_a_choice_label_is_not_link_checked(self) -> None:
        # OpenMW writes a Choice as one hot link with no topic search
        # (f4bec414, apps/openmw/mwgui/dialogue.cpp,
        # DialogueWindow::updateHistory): the ps-p3 writers had to
        # `unprotect` feminine labels (2522624425119794794F).
        self.write_records("00_topics.json", [
            {"type": "Dialogue", "id": "amigo", "dialogue_type": "Topic"}])
        path = self.write_records("10_topic.json", [
            {"type": "Dialogue", "id": "ayuda", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "entry", "text": "Hola.",
             "data": {"dialogue_type": "Topic"},
             "script_text": 'Choice "Soy tu amigo." 1'}])
        result, output = self.apply_item(field="script_text",
                                         es_new='Choice "Soy tu amiga." 1')
        self.assertEqual(result, 0, output)
        self.assertNotIn("topic links dropped", output)
        self.assertEqual(json.loads(path.read_text())[1]["script_text"],
                         'Choice "Soy tu amiga." 1')

    # --- unprotect: the stray links a rewrite is there to remove -----------

    def apply_item(self, **fields: object) -> tuple[int, str]:
        """Apply one item spelled out in full, for the keys `apply` omits."""
        item = {"type": "DialogueInfo", "id": "entry", "field": "text", **fields}
        self.batch.write_text(json.dumps([item], ensure_ascii=False),
                              encoding="utf-8")
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = batch.main(["apply", str(self.batch), str(self.source),
                                 "--lexicon", str(self.lexicon),
                                 "--english", str(self.english)])
        return result, stdout.getvalue() + stderr.getvalue()

    def test_unprotect_lets_the_named_link_go(self) -> None:
        path = self.journal("Espero la entrega de la calavera.",
                            quest_state="Finished")
        result, output = self.apply_item(es_new="Espero el envío de la calavera.",
                                         unprotect=["entrega"])
        self.assertEqual(result, 0, output)
        self.assertNotIn("topic links dropped", output)
        self.assertEqual(json.loads(path.read_text())[1]["text"],
                         "Espero el envío de la calavera.")

    def test_unprotect_does_not_excuse_any_other_dropped_link(self) -> None:
        path = self.journal("Espero la entrega en el escondrijo de Fargoth.",
                            quest_state="Finished")
        before = path.read_bytes()
        result, output = self.apply_item(
            es_new="Espero el envío en el escondite de Fargoth.",
            unprotect=["entrega"])
        self.assertEqual(result, 1, output)
        self.assertIn("topic links dropped: escondrijo de fargoth", output)
        self.assertNotIn("entrega", output.split("topic links dropped: ")[1])
        self.assertEqual(path.read_bytes(), before)

    def test_unprotect_names_the_topic_as_the_engine_folds_it(self) -> None:
        # Only A to Z fold: "Órdenes" names another id than the topic "órdenes".
        self.write_records("00_topics.json", [
            {"type": "Dialogue", "id": "órdenes", "dialogue_type": "Topic"}])
        self.write_records("10_quest.json", [
            {"type": "Dialogue", "id": "MS_Lookout", "dialogue_type": "Journal"},
            {"type": "DialogueInfo", "id": "entry", "text": "Cumplo tus órdenes.",
             "data": {"dialogue_type": "Journal"}, "quest_state": "Finished"}])
        result, output = self.apply_item(es_new="Cumplo tus mandatos.", unprotect=["Órdenes"])
        self.assertEqual(result, 1, output)
        self.assertIn("topic links dropped: órdenes", output)
        result, output = self.apply_item(es_new="Cumplo tus mandatos.", unprotect=["óRDENES"])
        self.assertEqual(result, 0, output)

    def test_an_unchanged_item_is_a_no_op_and_never_a_failure(self) -> None:
        text = "Espero la entrega de la calavera."
        path = self.journal(text, quest_state="Finished")
        before = path.read_bytes()
        result, output = self.apply_item(es_new=text)
        self.assertEqual(result, 0, output)
        self.assertNotIn("topic links dropped", output)
        self.assertEqual(path.read_bytes(), before)


class MarkupJournalLinkTests(unittest.TestCase):
    """In a declared layer every topic links only by marker (DEC-0720), so
    a journal entry's bare word links nothing: dropping its marker drops
    the link."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tree = build(self.root, Declared("core", masters=["Morrowind"],
                                              plugins=[("Morrowind (es)", "Morrowind")]))
        self.enterContext(layout.override(self.tree))
        self.plugin = self.tree.plugin_dirs("core")[0]
        self.dialogue = self.plugin / "10_Dialogue" / "a.json"
        write(self.dialogue, json.dumps([
            {"type": "Dialogue", "id": "contrabando", "dialogue_type": "Topic"},
            {"type": "Dialogue", "id": "MS_Smuggle", "dialogue_type": "Journal"},
            {"type": "DialogueInfo", "id": "entry", "text": "Hay @contrabando#.",
             "quest_state": "Finished", "data": {"dialogue_type": "Journal"}}],
            ensure_ascii=False))
        build_plugins(self.tree, "core")
        self.lexicon = write(self.root / "lexicon.tsv", "pattern\tnote\treplacement\n")
        self.english = write(self.root / "english.json", "[]")
        self.batch = self.root / "batch.json"

    def apply(self, es_new: str) -> tuple[int, str]:
        self.batch.write_text(json.dumps([{"type": "DialogueInfo", "id": "entry",
                                           "field": "text", "es_new": es_new}],
                                         ensure_ascii=False), encoding="utf-8")
        return self.run_batch()

    def run_batch(self) -> tuple[int, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = batch.main(["apply", str(self.batch), str(self.plugin),
                                 "--lexicon", str(self.lexicon),
                                 "--aligned", str(self.root / "aligned.tsv"),
                                 "--pairs", str(self.root / "pairs.tsv"),
                                 "--english", str(self.english)])
        return result, stdout.getvalue() + stderr.getvalue()

    def test_removing_the_marker_fails(self) -> None:
        before = self.dialogue.read_bytes()
        result, output = self.apply("Hay contrabando.")
        self.assertEqual(result, 1, output)
        self.assertIn("topic links dropped: contrabando", output)
        self.assertEqual(self.dialogue.read_bytes(), before)

    def test_a_keyword_spelled_as_the_store_spells_it_still_counts(self) -> None:
        # The `.mrk` keys a topic as the store spells it; the plugin may
        # spell it in another A to Z case.
        with mock.patch.object(batch.markup, "keywords_for_dirs",
                               lambda _dirs: {"Contrabando": "~Contrabando~"}):
            result, output = self.apply("Hay contrabando.")
        self.assertEqual(result, 1, output)
        self.assertIn("topic links dropped: contrabando", output)

    def test_a_folder_no_layer_declares_is_passed_over(self) -> None:
        ini = self.root / "ini"
        ini.mkdir()
        from tools.links import markup, phrase_forms
        self.assertEqual(markup.keywords_for_dirs([str(ini), str(self.plugin)]),
                         markup.keywords_for_dirs([str(self.plugin)]))
        self.assertTrue(markup.keywords_for_dirs([str(self.plugin)]))
        write(self.tree.place("core", "phrase-forms"),
              "# phrase\ttopic\tnote\ncontrabandos\tcontrabando\tn\n")
        self.assertEqual(phrase_forms.forms_for_dirs([str(ini), str(self.plugin)]),
                         {"contrabandos": "contrabando"})

    def test_a_child_layer_s_declared_topic_may_be_marked(self) -> None:
        # DEC-0814: core may mark a topic only a child defines, on a line
        # the child declares; any other absent topic still fails.
        declared = declared_rows(("entry", ""))
        with mock.patch.object(batch, "declared_for_dirs", lambda _d, _l, _a: declared):
            result, output = self.apply("Hay @contrabando# en @Bal Ur#.")
            self.assertEqual(result, 0, output)
            result, output = self.apply("Hay @contrabando# en @Bal Urr#.")
        self.assertEqual(result, 1, output)
        self.assertIn("opens no live topic", output)

    def test_a_declaration_naming_a_dialogue_holds_for_that_dialogue_alone(self) -> None:
        # G7: a row naming a reused id's dialogue declares that line only
        # (linkmap.py#Manifest.for_line); an item without meta.topic names
        # an id of one dialogue, so every row of the id applies.
        before = self.dialogue.read_bytes()
        for dialogue, code in (("ms_smuggle", 0), ("otro", 1)):
            with self.subTest(dialogue=dialogue), mock.patch.object(
                    batch, "declared_for_dirs",
                    lambda _d, _l, _a: declared_rows(("entry", dialogue))):
                for meta in ({"topic": "MS_Smuggle"}, None):
                    self.dialogue.write_bytes(before)
                    self.batch.write_text(json.dumps([dict(
                        {"type": "DialogueInfo", "id": "entry", "field": "text",
                         "es_new": "Hay @contrabando# en @Bal Ur#."},
                        **({"meta": meta} if meta else {}))]), encoding="utf-8")
                    result, output = self.run_batch()
                    self.assertEqual(result, code if meta else 0, output)

    def test_declarations_are_read_only_for_a_marker_naming_no_topic(self) -> None:
        # They read the mods' sources, which a plain edit must not need.
        def missing(_dirs: object, _live: object, _aligned: object) -> None:
            raise AssertionError("read the declarations")
        with mock.patch.object(batch, "declared_for_dirs", missing):
            result, output = self.apply("Hay mucho @contrabando#.")
        self.assertEqual(result, 0, output)

    def test_keeping_the_marker_passes(self) -> None:
        result, output = self.apply("Aquí hay @contrabando#.")
        self.assertEqual(result, 0, output)
        self.assertNotIn("topic links dropped", output)


if __name__ == "__main__":
    unittest.main()
