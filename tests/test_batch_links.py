"""The batch round trip and links.tsv (docs/links.md "The batch round trip").

`tools/edit/batch.py extract` shows a spoken line's declared rows as `links`;
`apply` refuses a batch that loses a declared link or adds an undeclared
one, and rewrites the line's rows in the same write. `tools/edit/ctx.py` shows
a spoken line the same rows. Each test builds the
linkmap fixture tree, seeds its manifest, drives batch.py's command line
and asserts on the exit code, the report, the plugin and links.tsv.
"""

import contextlib
import io
import json
import os
import sys
import unittest
from collections.abc import Mapping, Sequence

from tools.edit import batch  # noqa: E402
from tools.edit import ctx  # noqa: E402
from test_linkmap import L, Fixture, info, topic  # noqa: E402

Item = Mapping[str, object]


class BatchFixture(Fixture):

    def setUp(self) -> None:
        super().setUp()
        self.lexicon = os.path.join(self.root, "lexicon.tsv")
        with open(self.lexicon, "w", encoding="utf-8") as f:
            f.write("pattern\tnote\treplacement\n")
        self.topics = os.path.join(self.root, "topics.tsv")
        self.batch = os.path.join(self.root, "batch.json")
        # The English master's cells, which protect's cell names come from
        # (tools/tree/cell_names.py#shown): none until a test adds one.
        self.cells = os.path.join(self.root, "cells.json")
        self.master_cells([])

    def master_cells(self, names: Sequence[str]) -> None:
        with open(self.cells, "w", encoding="utf-8") as f:
            json.dump([{"type": "Cell", "name": name, "data": {"flags": "", "grid": [i, 0]}}
                       for i, name in enumerate(names)], f)

    def run_batch(self, *arguments: str) -> tuple[int, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = batch.main([*arguments, "--english", self.cells])
        return result, stdout.getvalue() + stderr.getvalue()

    def apply(self, items: Sequence[Item], *options: str) -> tuple[int, str]:
        with open(self.batch, "w", encoding="utf-8") as f:
            json.dump(list(items), f, ensure_ascii=False)
        return self.run_batch("apply", self.batch, self.plugin,
                              "--lexicon", self.lexicon, "--map", self.map,
                              "--aligned", self.aligned, "--topics", self.topics,
                              *options)

    @staticmethod
    def item(iid: str, es_new: str, **extra: object) -> dict[str, object]:
        return {"type": "DialogueInfo", "id": iid, "field": "text",
                "es_new": es_new, **extra}

    def snapshot(self) -> tuple[bytes, bytes]:
        """The plugin and links.tsv as bytes, to show a refused batch wrote nothing."""
        def read(path: str) -> bytes:
            with open(path, "rb") as f:
                return f.read()
        src = b"".join(read(os.path.join(self.dialogue, n))
                       for n in sorted(os.listdir(self.dialogue)))
        return src, read(self.map)

    def text_of(self, iid: str) -> str:
        for name in sorted(os.listdir(self.dialogue)):
            with open(os.path.join(self.dialogue, name), encoding="utf-8") as f:
                for rec in json.load(f):
                    if rec.get("id") == iid and rec["type"] == "DialogueInfo":
                        return str(rec["text"])
        raise KeyError(iid)

    def manifest_rows(self) -> set[tuple[str, str, str, str, str]]:
        return {(r.kind, r.id, r.topic, r.count, r.note) for r in L.read_map(self.map)}

    def split(self) -> None:
        """A Greeting split by speaker sex: g1 (Male) and its copy g1f."""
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
        self.rows.append(("g1f", "Greeting 1", en, "sex-copy"))

    def extract(self, iid: str) -> dict[str, object]:
        report = os.path.join(self.root, "report.tsv")
        with open(report, "w", encoding="utf-8") as f:
            f.write("type\tid\tfield\tcategory\tmatch\tsnippet\n"
                    f"DialogueInfo\t{iid}\ttext\tprose\t\t\n")
        skip = os.path.join(self.root, "skip.txt")
        open(skip, "w").close()
        out = os.path.join(self.root, "out.json")
        result, output = self.run_batch(
            "extract", report, out, self.plugin, "--aligned", self.aligned,
            "--lexicon", self.lexicon, "--skip", skip, "--map", self.map)
        self.assertEqual(result, 0, output)
        with open(out, encoding="utf-8") as f:
            item, = json.load(f)
        return item

    def balmora(self) -> None:
        """A Greeting naming the master's cell Balmora, with an en-drop row,
        and a Spanish Cell record "Contrabando" no master cell shows."""
        self.master_cells(["Balmora"])
        cells = os.path.join(self.plugin, "20_Cell")
        os.makedirs(cells)
        with open(os.path.join(cells, "000.json"), "w", encoding="utf-8") as f:
            json.dump([{"type": "Cell", "name": "Contrabando"}], f)
        self.greeting("g1", "Smuggling in Balmora.",
                      "El contrabando en Balmora, ya vas viendo.")
        self.seed()
        self.edit_map(lambda r: True,
                      [L.Row("en-drop", "g1", "", "Balmora", "", "not a topic here")])

    def journal(self) -> None:
        self.spanish["MS_Quest"] = topic("MS_Quest", "Journal",
                                         info("j1", "Journal", "Hablé del contrabando."))
        self.rows.append(("j1", "MS_Quest", "I spoke of smuggling.", "id"))
        self.seed()


class ExtractTest(BatchFixture):

    def test_a_spoken_item_shows_its_rows_and_protect_keeps_only_cell_names(self) -> None:
        self.balmora()
        item = self.extract("g1")
        self.assertEqual(item["links"], {
            "link": ["contrabando", "Vas"],
            "en": [["Balmora", "en-drop", "not a topic here"]]})
        self.assertEqual(item["protect"], ["Balmora"])

    def test_a_speaker_sex_copy_shows_its_siblings_rows(self) -> None:
        self.split()
        self.assertEqual({r.id for r in self.seed()}, {"g1"})
        item = self.extract("g1f")
        self.assertEqual(item["links"], {"link": ["contrabando", "Vas"], "en": []})

    def test_a_journal_entry_keeps_its_topic_ids_in_protect_and_has_no_links(self) -> None:
        self.journal()
        item = self.extract("j1")
        self.assertEqual(item["protect"], ["contrabando"])
        self.assertNotIn("links", item)


class CtxTest(BatchFixture):
    """`just ctx` shows a spoken line what batch-extract shows it."""

    def ctx(self, iid: str, *options: str) -> str:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            result = ctx.main(["DialogueInfo", iid, "--aligned", self.aligned, "--no-twins",
                               "--src", self.plugin, "--map", self.map,
                               "--english", self.cells, *options])
        self.assertEqual(result, 0)
        return stdout.getvalue()

    @staticmethod
    def section(output: str, name: str) -> list[str]:
        """The indented lines under `name:`, or the heading's own text."""
        lines = output.splitlines()
        for i, line in enumerate(lines):
            if line.startswith(name + ":"):
                rest = line[len(name) + 1:].strip()
                body: list[str] = []
                for following in lines[i + 1:]:
                    if not following.startswith("  "):
                        break
                    body.append(" ".join(following.split()))
                return [rest] if rest else body
        return []

    def test_a_spoken_line_shows_the_links_extract_gives_it_and_only_cells_in_protect(self) -> None:
        self.balmora()
        output = self.ctx("g1")
        item = self.extract("g1")
        self.assertEqual(item["links"], {
            "link": ["contrabando", "Vas"],
            "en": [["Balmora", "en-drop", "not a topic here"]]})
        self.assertEqual(self.section(output, "links"), [
            "link contrabando", "link Vas", "en-drop Balmora -- not a topic here"])
        self.assertEqual(self.section(output, "protect"), ["cell Balmora"])
        self.assertEqual(item["protect"], ["Balmora"])

    def test_a_speaker_sex_copy_shows_its_siblings_rows(self) -> None:
        self.split()
        self.seed()
        self.assertEqual(self.section(self.ctx("g1f"), "links"),
                         ["link contrabando", "link Vas"])

    def test_a_link_marked_twice_shows_its_count(self) -> None:
        self.greeting("g1", "Smuggling brings smuggling.",
                      "El @contrabando# trae más @contrabando#.")
        self.seed()
        self.assertEqual(self.section(self.ctx("g1"), "links"), ["link contrabando x2"])

    def test_a_spoken_line_with_no_rows_says_so(self) -> None:
        self.greeting("g1", "Hello there.", "Hola, forastero.")
        self.seed()
        self.assertEqual(self.section(self.ctx("g1"), "links"), ["none declared"])

    def test_a_missing_manifest_is_named(self) -> None:
        self.balmora()
        os.remove(self.map)
        self.assertEqual(self.section(self.ctx("g1"), "links"),
                         [f"{self.map} is missing"])

    def test_a_journal_entry_keeps_its_topic_ids_in_protect_and_has_no_links(self) -> None:
        self.journal()
        output = self.ctx("j1")
        self.assertEqual(self.section(output, "protect"), ["topic contrabando"])
        self.assertEqual(self.section(output, "links"), [])
        self.assertEqual(self.extract("j1")["protect"], ["contrabando"])


class ApplyTest(BatchFixture):

    def seeded(self, en: str, es: str) -> None:
        self.greeting("g1", en, es)
        self.seed()

    def test_a_rewording_that_keeps_the_link_passes_and_drops_the_unprotected_one(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando, ya vas viendo.")
        result, output = self.apply([self.item("g1", "Hay contrabando, ya verás.",
                                               unprotect=["Vas"])])
        self.assertEqual(result, 0, output)
        self.assertIn("links.tsv: - link g1 Vas", output)
        self.assertEqual(self.text_of("g1"), "Hay contrabando, ya verás.")
        self.assertEqual(self.manifest_rows(), {("link", "g1", "contrabando", "", "")})
        self.spanish["Greeting 1"][1]["text"] = "Hay contrabando, ya verás."
        self.assertEqual(self.check(), [])

    def test_losing_a_declared_link_refuses_the_whole_batch(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando, ya vas viendo.")
        before = self.snapshot()
        result, output = self.apply([self.item("g1", "Hay trapicheo, ya vas viendo.")])
        self.assertEqual(result, 1, output)
        self.assertIn("unreachable g1 contrabando -- the keyword walk does not find it",
                      output)
        self.assertEqual(self.snapshot(), before)

    def test_an_undeclared_new_link_refuses_the_batch(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está aquí.")
        before = self.snapshot()
        result, output = self.apply([self.item("g1", "El contrabando, ya vas viendo.")])
        self.assertEqual(result, 1, output)
        self.assertIn('undeclared g1 Vas "vas"', output)
        self.assertEqual(self.snapshot(), before)

    def test_links_new_declares_the_new_link_and_apply_writes_its_row(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está aquí.")
        result, output = self.apply([self.item(
            "g1", "El contrabando, ya vas viendo.",
            links_new={"link": [["vas", "the verb"]]})])
        self.assertEqual(result, 0, output)
        self.assertEqual(self.manifest_rows(), {("link", "g1", "contrabando", "", ""),
                                                ("link", "g1", "Vas", "", "the verb")})
        self.spanish["Greeting 1"][1]["text"] = "El contrabando, ya vas viendo."
        self.assertEqual(self.check(), [])

    def test_a_problem_the_line_had_before_the_batch_is_not_the_batchs(self) -> None:
        # The row "contrabando" was unreachable in this game before the batch
        # (its speaker has no response), as a row a game below the layer
        # needs is: the layer's check judges it, the batch does not
        # (TOOL-0819). Rewording the rest of the line passes; dropping the
        # word still fails, and so does a new link the speaker cannot answer.
        self.seeded("Smuggling is everywhere.", "El contrabando está aquí.")
        self.spanish["contrabando"][1]["speaker_id"] = "otro"  # type: ignore[index]
        self.write_tree()
        result, output = self.apply([self.item("g1", "El contrabando está por aquí.")],
                                    "--dry-run")
        self.assertEqual(result, 0, output)
        result, output = self.apply([self.item("g1", "El trapicheo está aquí.")], "--dry-run")
        self.assertEqual(result, 1, output)
        self.assertIn("unreachable g1 contrabando", output)
        self.spanish["Vas"][1]["speaker_id"] = "otro"  # type: ignore[index]
        self.write_tree()
        result, output = self.apply([self.item(
            "g1", "El contrabando, ya vas viendo.",
            links_new={"link": [["vas", "the verb"]]})], "--dry-run")
        self.assertEqual(result, 1, output)
        self.assertIn("unreachable g1 Vas", output)
        self.assertIn("no response on this topic", output)

    def test_links_new_can_declare_an_intentional_link_with_its_note(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está aquí.")
        result, output = self.apply([self.item(
            "g1", "El contrabando de Vas está aquí.",
            links_new={"link": [["Vas", "the ruin is the subject"]]})])
        self.assertEqual(result, 0, output)
        self.assertIn(("link", "g1", "Vas", "", "the ruin is the subject"), self.manifest_rows())

    def test_links_new_that_the_text_does_not_make_is_refused(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está aquí.")
        before = self.snapshot()
        result, output = self.apply([self.item(
            "g1", "Hay contrabando aquí.",
            links_new={"link": ["Vas"]})])
        self.assertEqual(result, 1, output)
        self.assertIn("unreachable g1 Vas", output)
        self.assertEqual(self.snapshot(), before)

    def test_links_new_on_a_journal_entry_or_in_a_wrong_shape_is_refused(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está aquí.")
        result, output = self.apply([self.item("g1", "Hay contrabando aquí.",
                                               links_new={"links": ["Vas"]})])
        self.assertEqual(result, 1, output)
        self.assertIn("links_new must be", output)
        self.spanish["MS_Quest"] = topic("MS_Quest", "Journal",
                                         info("j1", "Journal", "Hablé del contrabando."))
        self.write_tree()
        result, output = self.apply([self.item("j1", "Hablé del contrabando, vas.",
                                               links_new={"link": ["Vas"]})])
        self.assertEqual(result, 1, output)
        self.assertIn("links_new applies only to the text of a Topic", output)

    def test_unprotect_removes_the_link_row_the_rewrite_drops(self) -> None:
        self.greeting("g1", "Dark dealings here.", "Aquí hay contrabando.")
        self.seed()
        self.edit_map(lambda r: False,
                      [L.Row("link", "g1", "", "contrabando", "", "keeps: same concept")])
        self.assertEqual(self.manifest_rows(), {("link", "g1", "contrabando", "",
                                        "keeps: same concept")})
        result, output = self.apply([self.item("g1", "Aquí hay trapicheos.",
                                               unprotect=["contrabando"])])
        self.assertEqual(result, 0, output)
        self.assertEqual(self.manifest_rows(), set())
        self.spanish["Greeting 1"][1]["text"] = "Aquí hay trapicheos."
        self.assertEqual(self.check(), [])

    def test_unprotect_of_a_link_the_text_still_makes_is_undeclared(self) -> None:
        self.greeting("g1", "Dark dealings here.", "Aquí hay contrabando.")
        self.seed()
        self.edit_map(lambda r: False,
                      [L.Row("link", "g1", "", "contrabando", "", "keeps: same concept")])
        result, output = self.apply([self.item("g1", "Aquí sí hay contrabando.",
                                               unprotect=["contrabando"])])
        self.assertEqual(result, 1, output)
        self.assertIn('undeclared g1 contrabando "contrabando"', output)

    def test_a_sex_copy_losing_its_siblings_link_is_refused(self) -> None:
        self.split()
        self.seed()
        result, output = self.apply([self.item("g1f", "Nada, amiga, ya vas viendo.")])
        self.assertEqual(result, 1, output)
        self.assertIn("unreachable g1f contrabando", output)

    def test_a_new_link_retires_the_en_row_it_now_carries(self) -> None:
        self.seeded("Smuggling is everywhere.", "Está por todas partes.")
        self.edit_map(lambda r: True if r.kind != "en-drop" else False,
                      [L.Row("en-drop", "g1", "", "smuggling", "", "no room")])
        with open(self.topics, "w", encoding="utf-8") as f:
            f.write("Morrowind\tTopic\tsmuggling\tcontrabando\t\n")
        result, output = self.apply([self.item(
            "g1", "El contrabando está por todas partes.",
            links_new={"link": ["contrabando"]})])
        self.assertEqual(result, 0, output)
        self.assertIn("links.tsv: - en-drop g1 smuggling", output)
        self.assertEqual(self.manifest_rows(), {("link", "g1", "contrabando", "", "")})
        self.spanish["Greeting 1"][1]["text"] = "El contrabando está por todas partes."
        self.assertEqual(self.check(), [])

    def test_an_item_that_keeps_its_text_can_declare_an_en_row(self) -> None:
        """Why it exists: a writer who finds that the Spanish cannot carry an
        English link had no batch field for the en-drop row, so a script
        had to write it after the run (plan/261126-1044/C11)."""
        self.seeded("Smuggling is everywhere.", "Está por todas partes.")
        self.edit_map(lambda r: r.kind != "en-drop", [])
        with open(self.topics, "w", encoding="utf-8") as f:
            f.write("Morrowind\tTopic\tsmuggling\tcontrabando\t\n")
        self.assertEqual([p[0] for p in self.check()], ["not-carried"])
        en = [["smuggling", "en-drop", "the line has no room for it"]]
        result, output = self.apply([self.item("g1", "Está por todas partes.",
                                               links_new={"en": en})])
        self.assertEqual(result, 0, output)
        self.assertIn("links.tsv: + en-drop g1 smuggling -- the line has no room", output)
        self.assertEqual(self.manifest_rows(), {
            ("en-drop", "g1", "smuggling", "", "the line has no room for it")})
        self.assertEqual(self.check(), [])
        # Restating it as an accident replaces the row.
        result, output = self.apply([self.item("g1", "Está por todas partes.", links_new={
            "en": [["smuggling", "en-accident", "keeps: English accident, the trade"]]})])
        self.assertEqual(result, 0, output)
        self.assertEqual(self.manifest_rows(), {
            ("en-accident", "g1", "smuggling", "", "keeps: English accident, the trade")})

    def test_an_en_row_the_line_carries_or_on_an_unknown_topic_is_refused(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está aquí.")
        with open(self.topics, "w", encoding="utf-8") as f:
            f.write("Morrowind\tTopic\tsmuggling\tcontrabando\t\n")
        before = self.snapshot()
        cases = {"smuggling": "carries it", "gossip": "not an English topic"}
        for name, message in cases.items():
            with self.subTest(name=name):
                result, output = self.apply([self.item(
                    "g1", "El contrabando está aquí.",
                    links_new={"en": [[name, "en-drop", "a reason"]]})])
                self.assertEqual(result, 1, output)
                self.assertIn(message, output)
                self.assertEqual(self.snapshot(), before)
        for entry in (["smuggling", "drop", "a reason"], ["smuggling", "en-drop"]):
            result, output = self.apply([self.item("g1", "El contrabando está aquí.",
                                                   links_new={"en": [entry]})])
            self.assertEqual(result, 1, output)
            self.assertIn("links_new must be", output)

    def test_links_new_gives_a_note_to_a_link_the_line_keeps(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está aquí.")
        result, output = self.apply([self.item(
            "g1", "El contrabando está aquí.",
            links_new={"link": [["contrabando", "the trade is the subject"]]})])
        self.assertEqual(result, 0, output)
        self.assertIn("links.tsv: - link g1 contrabando", output)
        self.assertEqual(self.manifest_rows(),
                         {("link", "g1", "contrabando", "", "the trade is the subject")})

    def test_a_second_marker_needs_its_count_declared(self) -> None:
        # Rule M: how often the line marks a topic is the row's count.
        self.seeded("Smuggling is everywhere.", "El @contrabando# está aquí.")
        twice = "El @contrabando# trae más @contrabando#."
        before = self.snapshot()
        result, output = self.apply([self.item("g1", twice)])
        self.assertEqual(result, 1, output)
        self.assertIn("miscounted g1 contrabando -- 2 markers of it", output)
        self.assertEqual(self.snapshot(), before)
        result, output = self.apply([self.item("g1", twice, links_new={
            "count": {"contrabando": 2}})])
        self.assertEqual(result, 0, output)
        self.assertEqual(self.manifest_rows(), {("link", "g1", "contrabando", "2", "")})
        self.assertEqual(self.extract("g1")["links"],
                         {"link": ["contrabando"], "en": [], "count": {"contrabando": 2}})
        # Back to one marker: a count of 1 writes the row empty.
        result, output = self.apply([self.item("g1", "El @contrabando# está aquí.", links_new={
            "link": [["contrabando", "one is enough"]], "count": {"contrabando": 1}})])
        self.assertEqual(result, 0, output)
        self.assertEqual(self.manifest_rows(),
                         {("link", "g1", "contrabando", "", "one is enough")})

    def test_a_count_in_a_wrong_shape_is_refused(self) -> None:
        self.seeded("Smuggling is everywhere.", "El @contrabando# está aquí.")
        for count in ({"contrabando": 0}, {"contrabando": "2"}, {"contrabando": True},
                      ["contrabando", 2]):
            result, output = self.apply([self.item("g1", "El @contrabando# está aquí.",
                                                   links_new={"count": count})])
            self.assertEqual(result, 1, (count, output))
            self.assertIn('"count": {topic: markers', output)

    def test_a_dry_run_reports_the_row_changes_and_writes_nothing(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando, ya vas viendo.")
        before = self.snapshot()
        result, output = self.apply([self.item("g1", "Hay contrabando, ya verás.",
                                               unprotect=["Vas"])], "--dry-run")
        self.assertEqual(result, 0, output)
        self.assertIn("links.tsv: - link g1 Vas", output)
        self.assertIn("links.tsv -1 +0 rows (dry run)", output)
        self.assertEqual(self.snapshot(), before)

    def test_a_missing_manifest_refuses_a_spoken_line(self) -> None:
        self.seeded("Smuggling is everywhere.", "El contrabando está aquí.")
        os.remove(self.map)
        result, output = self.apply([self.item("g1", "Hay contrabando aquí.")])
        self.assertEqual(result, 1, output)
        self.assertIn("is missing", output)


if __name__ == "__main__":
    unittest.main()
