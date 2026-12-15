"""Behavioral coverage for source provenance and field scope in alignment."""

import contextlib
import csv
import io
import json
from dataclasses import dataclass, field
from pathlib import Path
import tempfile
from typing import Any
import unittest

from tools import layout
from tools.tree import align, aligned


@dataclass
class Spec:
    """One fixture layer: its declaration and the records it carries."""
    name: str
    parent: str | None
    spanish: list[dict[str, Any]]
    english: list[dict[str, Any]] | None
    # Further plugin directories of the layer: directory name -> file -> records.
    extra: dict[str, dict[str, list[dict[str, Any]]]] = field(default_factory=dict)
    masters: list[str] | None = None
    plugin_master: str | None = None


class AlignmentTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.temp = Path(temporary.name).resolve()
        self.runs = 0
        self.root = self.temp
        self.output = self.temp / "aligned.tsv"
        self.candidates = self.temp / "aligned.candidates.tsv"
        self.specs: list[Spec] = []
        self.sources: list[Path] = []
        self.files: dict[tuple[str, str, str], Path] = {}

    def layer(self, name: str, parent: str | None, spanish: list[dict[str, Any]],
              english: list[dict[str, Any]] | None = None) -> Spec:
        """Declare a layer whose one plugin (named after it) holds `spanish`
        and, when `english` is given, whose own master (named after it) is it."""
        spec = Spec(name, parent, spanish, english)
        self.specs.append(spec)
        return spec

    def build(self) -> layout.Tree:
        """A fresh tree for the specs; each plugin translates the nearest
        master of its ancestry."""
        self.runs += 1
        self.root = self.temp / f"tree{self.runs}"
        self.sources, self.files = [], {}
        by_name = {spec.name: spec for spec in self.specs}

        def master_for(spec: Spec) -> str:
            if spec.plugin_master:
                return spec.plugin_master
            if spec.english is not None:
                return spec.name
            assert spec.parent is not None and spec.parent in by_name
            return master_for(by_name[spec.parent])

        for spec in self.specs:
            masters = spec.masters if spec.masters is not None else (
                [spec.name] if spec.english is not None else [])
            plugins = [(spec.name, master_for(spec))]
            plugins += [(directory, master_for(spec)) for directory in spec.extra]
            layout.write_layer(self.root, spec.name, spec.parent, masters, plugins)
        tree = layout.Tree(self.root)
        for spec in self.specs:
            dirs = {path.name: path for path in tree.plugin_dirs(spec.name)}
            self.write(dirs[spec.name] / "records.json", spec.spanish, (spec.name, spec.name, "records.json"))
            for directory, files in spec.extra.items():
                for name, records in files.items():
                    self.write(dirs[directory] / name, records, (spec.name, directory, name))
            if spec.english is not None:
                self.write(tree.english(spec.name), spec.english, (spec.name, "en", ""))
        return tree

    def write(self, path: Path, records: list[dict[str, Any]], key: tuple[str, str, str]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        self.sources.append(path)
        self.files[key] = path

    def run_alignment(self, layer: str | None = None) -> tuple[int, str]:
        """(exit status, stderr) of `align` over a fresh tree."""
        errors = io.StringIO()
        try:
            tree = self.build()
        except layout.LayoutError as error:
            return 1, str(error)
        before = {path: path.read_bytes() for path in self.sources}
        argv = ["align", str(self.output)] + (["--layer", layer] if layer else [])
        code = 0
        with contextlib.redirect_stderr(errors):
            try:
                align.main(argv, tree)
            except SystemExit as exit:
                code = int(exit.code or 0)
        self.assertEqual({path: path.read_bytes() for path in self.sources}, before)
        return code, errors.getvalue()

    def rows(self, layer: str | None = None) -> list[dict[str, Any]]:
        code, errors = self.run_alignment(layer)
        self.assertEqual(code, 0, errors)
        with self.output.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            self.assertIsNotNone(reader.fieldnames)
            self.assertEqual((reader.fieldnames or [])[:7],
                             ["type", "id", "field", "en", "es", "match", "topic"])
            rows = list(reader)
        for row in rows:
            row["en_sources"] = json.loads(row["en_sources"])
            row["es_sources"] = [aligned.located(s, str(self.root))
                                 for s in json.loads(row["es_sources"])]
        return rows

    def source_rows(self) -> set[tuple[str, str, str, str, str]]:
        """(topic, id, English topic, English id, match) of each Spanish
        line in the last run's sources sidecar."""
        return {(r["topic"], r["id"], r["en_topic"], r["en_id"], r["match"])
                for r in align.read_sources(align.sources_path(str(self.output)))}

    def assert_rejected(self, diagnostic: str, layer: str | None = None) -> None:
        self.output.write_text("existing aligned data\n", encoding="utf-8")
        self.candidates.write_text("existing candidates\n", encoding="utf-8")
        code, errors = self.run_alignment(layer)
        self.assertNotEqual(code, 0)
        self.assertIn(diagnostic, errors)
        self.assertEqual(self.output.read_text(), "existing aligned data\n")
        self.assertEqual(self.candidates.read_text(), "existing candidates\n")

    @staticmethod
    def book(name: str = "Libro", text: str = "Texto", **extra: Any) -> dict[str, Any]:
        return {"type": "Book", "id": "book", "name": name, "text": text, **extra}

    @staticmethod
    def dialogue(topic: str, text: str, entry: str = "reused",
                 speaker: str = "speaker") -> list[dict[str, Any]]:
        return [{"type": "Dialogue", "id": topic, "dialogue_type": "Topic"},
                {"type": "DialogueInfo", "id": entry, "text": text,
                 "speaker_id": speaker}]

    def test_core_preserves_text_and_exact_source_paths(self) -> None:
        spanish = self.book(text="Line one\nLine two\t\\literal", _note="Keep me")
        self.layer("core", None, [spanish], [self.book("Book", "Text")])
        rows = self.rows()
        self.assertEqual(len(rows), 2)
        by_field = {r["field"]: r for r in rows}
        self.assertEqual(by_field["text"]["es"], "Line one\\nLine two\\t\\\\literal")
        for row in rows:
            self.assertEqual((row["layer"], row["scope"]), ("core", "core"))
            self.assertEqual(row["es_sources"], [str(self.files[("core", "core", "records.json")])])
            self.assertEqual(row["en_sources"], [str(self.files[("core", "en", "")])])

    def test_the_table_names_a_spanish_source_relative_to_the_tree(self) -> None:
        # TOOL-0797: each check run aligns in its own copy of the tree.
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        self.rows()
        with self.output.open(encoding="utf-8", newline="") as stream:
            raw = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
        source = self.files[("core", "core", "records.json")]
        self.assertEqual({r["es_sources"] for r in raw},
                         {json.dumps([source.relative_to(self.root).as_posix()])})
        # A reader in another copy of the tree reads that copy's file.
        first = self.root
        other = self.build()
        self.assertNotEqual(other.root, first)
        with layout.override(other):
            read = list(aligned.read_aligned(self.output))
        self.assertEqual({tuple(r["es_sources"]) for r in read},
                         {(str(other.root / source.relative_to(first)),)})

    def test_a_source_named_inside_a_check_tree_reads_in_the_readers_tree(self) -> None:
        """Intent: a table reads the same from any tree.
        Why it exists: a table aligned in a check run before TOOL-0797 names
        its Spanish sources by absolute paths in that run's copy of the tree
        (tmp/check-trees/<layer>/), so `just ctx`, which matches a row by its
        source, found no English for any line. Scenario: such a table, and a
        current one, read as the reader's own files; a path outside any
        check tree stays as written."""
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        tree = self.build()
        rel = (tree.plugin_dirs("core")[0] / "0001_t.json").relative_to(tree.root).as_posix()
        copy = f"/elsewhere/repo/{layout.SNAPSHOTS}/slot-2/{rel}"
        nested = f"/r/{layout.SNAPSHOTS}/core/tmp/x/{layout.SNAPSHOTS}/td/{rel}"
        header = "type\tid\tfield\ten\tes\tmatch\ttopic\tlayer\tscope\ten_sources\tes_sources\n"
        table = header + "".join(
            f"DialogueInfo\t{n}\ttext\tHi\tHola\tid\tt\tcore\tcore\t[]\t{json.dumps([s])}\n"
            for n, s in enumerate((copy, nested, rel, "/outside/file.json")))
        with layout.override(tree):
            read = list(aligned.parse_aligned(io.StringIO(table)))
        self.assertEqual([r["es_sources"] for r in read],
                         [[str(tree.root / rel)]] * 3 + [["/outside/file.json"]])
        self.assertEqual(aligned.portable(copy, "/my/root"), rel)
        self.assertEqual(aligned.portable("/my/root/" + rel, "/my/root"), rel)
        # A check tree inside the writer's own checkout (Codex review).
        self.assertEqual(aligned.portable(f"/my/root/{layout.SNAPSHOTS}/core/{rel}",
                                          "/my/root"), rel)

    def test_each_field_inherits_independently_and_unrelated_fields_do_not_change_scope(self) -> None:
        self.layer("core", None, [self.book(), {"type": "Book", "id": "partial", "name": "Titulo"}],
                   [self.book("Book", "Text"), {"type": "Book", "id": "partial",
                                               "name": "Title", "text": "New field"}])
        self.layer("child", "core", [self.book(text="Otro texto", weight=20),
                                    {"type": "Book", "id": "partial", "name": "Titulo",
                                     "text": "Campo nuevo"},
                                    {"type": "Book", "id": "new", "name": "Nuevo"}],
                   [{"type": "Book", "id": "new", "name": "New"}])
        scopes = {(r["id"], r["field"]): r["scope"] for r in self.rows("child")
                  if r["layer"] == "child"}
        self.assertEqual(scopes, {("book", "name"): "core", ("book", "text"): "child",
                                  ("partial", "name"): "core", ("partial", "text"): "child",
                                  ("new", "name"): "child"})

    def test_grandchild_uses_resolved_parent_scope_and_siblings_remain_independent(self) -> None:
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        self.layer("child", "core", [self.book(text="Otro texto")])
        self.layer("grandchild", "child", [self.book(text="Otro texto", weight=30)])
        self.layer("sibling", "core", [self.book(text="Otro texto")])
        self.specs.reverse()  # Declaration order is not ancestry.
        scopes = {(r["layer"], r["field"]): r["scope"] for r in self.rows("grandchild")}
        scopes.update({(r["layer"], r["field"]): r["scope"] for r in self.rows("sibling")})
        self.assertEqual(scopes[("grandchild", "name")], "core")
        self.assertEqual(scopes[("grandchild", "text")], "child")
        self.assertEqual(scopes[("sibling", "text")], "sibling")
        self.assertEqual(scopes[("core", "text")], "core")

    def test_omitted_parent_record_still_resolves_for_grandchild(self) -> None:
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        self.layer("child", "core", [])
        self.layer("grandchild", "child", [self.book()])
        rows = [r for r in self.rows("grandchild") if r["layer"] == "grandchild"]
        self.assertEqual(len(rows), 2)
        self.assertEqual({r["scope"] for r in rows}, {"core"})

    def test_reused_dialogue_ids_keep_topic_english_and_scope_separate(self) -> None:
        english = self.dialogue("First", "First English", speaker="one")
        english += self.dialogue("Second", "Second English", speaker="two")
        spanish = self.dialogue("First", "Primero", speaker="one")
        spanish += self.dialogue("Second", "Segundo", speaker="two")
        self.layer("core", None, spanish, english)
        self.layer("child", "core", self.dialogue("First", "Primero", speaker="one")
                   + self.dialogue("Second", "Cambiado", speaker="two"))
        rows = {(r["layer"], r["topic"]): r for r in self.rows("child")}
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[("child", "First")]["en"], "First English")
        self.assertEqual(rows[("child", "Second")]["en"], "Second English")
        self.assertEqual(rows[("child", "First")]["scope"], "core")
        self.assertEqual(rows[("child", "Second")]["scope"], "child")
        # Each layer's copy of a reused id names its own topic's English.
        self.assertEqual(self.source_rows(), {
            ("First", "reused", "first", "reused", "id"),
            ("Second", "reused", "second", "reused", "id")})

    def test_regenerated_ids_fallback_stays_within_each_topic(self) -> None:
        english = self.dialogue("First", "First English", entry="original", speaker="one")
        english += self.dialogue("Second", "Second English", entry="original", speaker="two")
        spanish = self.dialogue("First", "Primero", speaker="one")
        spanish += self.dialogue("Second", "Segundo", speaker="two")
        self.layer("core", None, spanish, english)
        rows = {r["topic"]: r for r in self.rows()}
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows["First"]["en"], "First English")
        self.assertEqual(rows["Second"]["en"], "Second English")
        self.assertEqual({r["match"] for r in rows.values()}, {"topic+filters"})
        self.assertEqual(self.source_rows(), {
            ("First", "reused", "first", "original", "topic+filters"),
            ("Second", "reused", "second", "original", "topic+filters")})

    def test_the_fallbacks_id_pairs_are_written_beside_the_table(self) -> None:
        english = self.dialogue("First", "First English", entry="original", speaker="one")
        english += self.dialogue("Second", "Second English", entry="kept", speaker="two")
        spanish = self.dialogue("First", "Primero", speaker="one")
        spanish += self.dialogue("Second", "Segundo", entry="kept", speaker="two")
        self.layer("core", None, spanish, english)
        self.rows()
        # Only the regenerated id is paired; one matched by id is not listed.
        self.assertEqual(align.read_id_pairs(align.id_pairs_path(str(self.output))),
                         [{"topic": "First", "id": "reused", "en_topic": "First",
                           "en_id": "original", "layer": "core"}])

    def test_child_english_override_uses_child_text_and_source_for_dialogue(self) -> None:
        self.layer("core", None, self.dialogue("First", "Primero"),
                   self.dialogue("First", "First English"))
        self.layer("child", "core", self.dialogue("First", "Cambiado"),
                   self.dialogue("First", "Updated English"))
        rows = {r["layer"]: r for r in self.rows("child")}
        self.assertEqual(rows["core"]["en"], "First English")
        self.assertEqual(rows["child"]["en"], "Updated English")
        self.assertEqual(rows["child"]["en_sources"], [str(self.files[("child", "en", "")])])

    def test_unclaimed_candidates_keep_english_from_their_own_topic(self) -> None:
        english = self.dialogue("First", "First anchor", entry="anchor-one")
        english += self.dialogue("First", "First unclaimed", speaker="unmatched")[1:]
        english += self.dialogue("Second", "Second anchor", entry="anchor-two")
        english += self.dialogue("Second", "Second unclaimed", speaker="unmatched")[1:]
        spanish = self.dialogue("First", "Primero", entry="anchor-one")
        spanish += self.dialogue("First", "Sin pareja", entry="new-one", speaker="different")[1:]
        spanish += self.dialogue("Second", "Segundo", entry="anchor-two")
        spanish += self.dialogue("Second", "Sin pareja", entry="new-two", speaker="different")[1:]
        self.layer("core", None, spanish, english)
        self.rows()
        with self.candidates.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        self.assertEqual({r["topic"].lower(): r["en"] for r in rows},
                         {"first": "First unclaimed", "second": "Second unclaimed"})

    @staticmethod
    def info(entry: str, text: str, sex: str, prev: str = "", nxt: str = "",
             **extra: Any) -> dict[str, Any]:
        return {"type": "DialogueInfo", "id": entry, "prev_id": prev, "next_id": nxt,
                "text": text, "speaker_id": "", "speaker_class": "Priest",
                "data": {"dialogue_type": "Topic", "speaker_sex": sex},
                "filters": [{"function": "VariableCompare", "id": "NoLore"}],
                "script_text": "", **extra}

    def sex_copy_layer(self, female: dict[str, Any]) -> None:
        topic = {"type": "Dialogue", "id": "my trade", "dialogue_type": "Topic"}
        english = [topic, self.info("orig", "I am a priest.", "Any", nxt="next"),
                   self.info("next", "I am a monk.", "Any", prev="orig")]
        spanish = [dict(topic, id="mi oficio"),
                   self.info("orig", "Soy sacerdote.", "Male", nxt="copy"), female,
                   self.info("next", "Soy monje.", "Any", prev="copy")]
        self.layer("core", None, spanish, english)

    def coverage_ids(self) -> set[str]:
        path = self.temp / "aligned.coverage.tsv"
        with path.open(encoding="utf-8", newline="") as stream:
            return {r["id"] for r in csv.DictReader(stream, delimiter="\t")}

    def test_a_female_copy_translates_the_english_of_its_male_sibling(self) -> None:
        self.sex_copy_layer(self.info("copy", "Soy sacerdotisa.", "Female",
                                      prev="orig", nxt="next"))
        rows = {r["id"]: r for r in self.rows()}
        self.assertEqual(rows["copy"]["en"], "I am a priest.")
        self.assertEqual(rows["copy"]["match"], "sex-copy")
        self.assertEqual(rows["orig"]["match"], "id")
        self.assertEqual(self.coverage_ids(), set())

    def test_a_copy_that_differs_in_more_than_sex_or_place_has_no_english(self) -> None:
        cases = {
            "other filters": self.info("copy", "Soy sacerdotisa.", "Female", prev="orig",
                                       filters=[]),
            "other result": self.info("copy", "Soy sacerdotisa.", "Female", prev="orig",
                                      script_text="Journal x 10"),
            "same sex": self.info("copy", "Soy sacerdote.", "Male", prev="orig"),
            "no sex": self.info("copy", "Soy sacerdotisa.", "Any", prev="orig"),
            "not next in chain": self.info("copy", "Soy sacerdotisa.", "Female", prev="next"),
            "unchained": self.info("copy", "Soy sacerdotisa.", "Female"),
        }
        for name, female in cases.items():
            with self.subTest(name):
                self.specs = []
                self.sex_copy_layer(female)
                ids = {r["id"] for r in self.rows()}
                self.assertNotIn("copy", ids)
                self.assertEqual(self.coverage_ids(), {"copy"})

    @staticmethod
    def indexed(info: dict[str, Any]) -> dict[str, Any]:
        return dict(info, filters=[dict(f, index=n) for n, f in enumerate(info["filters"])])

    @staticmethod
    def pc(info: dict[str, Any], value: int) -> dict[str, Any]:
        """`info` with the player-sex split's `PcSex Equal value` in a new last slot."""
        filters = [dict(f, index=n) for n, f in enumerate(info["filters"])]
        filters.append({"index": len(filters), "filter_type": "Function", "function": "PcSex",
                        "comparison": "Equal", "id": "", "value": {"type": "Integer", "data": value}})
        return dict(info, filters=filters)

    def player_split_layer(self, spanish_male_id: str) -> None:
        """English `orig`, `next`; Spanish M (`spanish_male_id`) split by player sex."""
        topic = {"type": "Dialogue", "id": "Greeting 1", "dialogue_type": "Greeting"}
        english = [topic, self.indexed(self.info("orig", "Welcome, outlander.", "Any", nxt="next")),
                   self.info("next", "Hello.", "Any", prev="orig")]
        male = self.pc(self.info(spanish_male_id, "Bienvenido, forastero.", "Any",
                                 nxt=spanish_male_id + "F"), 0)
        female = self.pc(self.info(spanish_male_id + "F", "Bienvenida, @forastera#.", "Any",
                                   prev=spanish_male_id, nxt="next"), 1)
        spanish = [topic, male, female,
                   self.info("next", "Hola.", "Any", prev=spanish_male_id + "F")]
        self.layer("core", None, spanish, english)

    def test_a_female_twin_translates_the_english_of_its_male_line(self) -> None:
        for male_id, male_match in (("orig", "id"), ("regenerated", "topic+filters")):
            with self.subTest(male_match):
                self.specs = []
                self.player_split_layer(male_id)
                rows = {r["id"]: r for r in self.rows()}
                self.assertEqual(rows[male_id]["match"], male_match)
                self.assertEqual(rows[male_id]["en"], "Welcome, outlander.")
                twin = rows[male_id.lower() + "f"]
                self.assertEqual(twin["en"], "Welcome, outlander.")
                self.assertEqual(twin["match"], "player-sex-copy")
                self.assertEqual(self.coverage_ids(), set())

    def test_a_line_split_by_speaker_and_player_sex_aligns_all_four(self) -> None:
        topic = {"type": "Dialogue", "id": "my trade", "dialogue_type": "Topic"}
        english = [topic, self.info("orig", "I am a priest.", "Any")]
        spanish = [dict(topic, id="mi oficio"),
                   self.pc(self.info("orig", "Soy sacerdote, amigo.", "Male", nxt="origF"), 0),
                   self.pc(self.info("origF", "Soy sacerdote, amiga.", "Male",
                                     prev="orig", nxt="copy"), 1),
                   self.pc(self.info("copy", "Soy sacerdotisa, amigo.", "Female",
                                     prev="origF", nxt="copyF"), 0),
                   self.pc(self.info("copyF", "Soy sacerdotisa, amiga.", "Female",
                                     prev="copy"), 1)]
        self.layer("core", None, spanish, english)
        rows = {r["id"]: r for r in self.rows()}
        self.assertEqual({i: r["match"] for i, r in rows.items()},
                         {"orig": "id", "origf": "player-sex-copy", "copy": "sex-copy",
                          "copyf": "player-sex-copy"})
        self.assertEqual({r["en"] for r in rows.values()}, {"I am a priest."})
        self.assertEqual(self.coverage_ids(), set())
        # Under the renamed topic, every half traces to the one English line.
        self.assertEqual({row[:4] for row in self.source_rows()},
                         {("mi oficio", i, "my trade", "orig")
                          for i in ("orig", "origf", "copy", "copyf")})

    def test_a_twin_takes_its_male_lines_english_not_a_look_alike_neighbours(self) -> None:
        # Regression (STATUS A377): Zainab's 10508252262594319629 follows
        # 774318286171811680, a line of the other speaker sex with the same
        # filters and its own English. Once both were split, the walk went
        # from the twin past its male line to the neighbour's English.
        topic = {"type": "Dialogue", "id": "Greeting 6", "dialogue_type": "Greeting"}
        english = [topic, self.info("ho", "Ho, an outlander.", "Male", nxt="come"),
                   self.info("come", "Come closer, outlander.", "Female", prev="ho")]
        spanish = [topic,
                   self.pc(self.info("ho", "Vaya, un forastero.", "Male", nxt="hoF"), 0),
                   self.pc(self.info("hoF", "Vaya, una forastera.", "Male",
                                     prev="ho", nxt="come"), 1),
                   self.pc(self.info("come", "Acércate, forastero.", "Female",
                                     prev="hoF", nxt="comeF"), 0),
                   self.pc(self.info("comeF", "Acércate, forastera.", "Female",
                                     prev="come"), 1)]
        self.layer("core", None, spanish, english)
        rows = {r["id"]: r for r in self.rows()}
        self.assertEqual({i: (r["match"], r["en"]) for i, r in rows.items()},
                         {"ho": ("id", "Ho, an outlander."),
                          "hof": ("player-sex-copy", "Ho, an outlander."),
                          "come": ("id", "Come closer, outlander."),
                          "comef": ("player-sex-copy", "Come closer, outlander.")})

    def test_a_twin_out_of_shape_has_no_english(self) -> None:
        topic = {"type": "Dialogue", "id": "Greeting 1", "dialogue_type": "Greeting"}
        male = self.pc(self.info("orig", "Bienvenido.", "Any", nxt="origF"), 0)
        cases = {
            "male not filtered": (self.info("orig", "Bienvenido.", "Any", nxt="origF"),
                                  self.pc(self.info("origF", "Bienvenida.", "Any", prev="orig"), 1)),
            "wrong id": (male, self.pc(self.info("orig2", "Bienvenida.", "Any", prev="orig"), 1)),
            "same value": (male, self.pc(self.info("origF", "Bienvenida.", "Any", prev="orig"), 0)),
            "other script": (male, self.pc(self.info("origF", "Bienvenida.", "Any", prev="orig",
                                                     script_text="Goodbye"), 1)),
        }
        for name, (first, second) in cases.items():
            with self.subTest(name):
                self.specs = []
                english = [topic, self.info("orig", "Welcome.", "Any")]
                self.layer("core", None, [topic, first, second], english)
                ids = {r["id"] for r in self.rows()}
                self.assertNotIn(second["id"].lower(), ids)

    def test_conflicting_copies_survive_with_all_exact_source_locations(self) -> None:
        core = self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        core.extra["copy"] = {"same.json": [self.book()],
                              "other.json": [self.book(name="Otro libro")]}
        rows = self.rows()
        first = self.files[("core", "core", "records.json")]
        same = self.files[("core", "copy", "same.json")]
        other = self.files[("core", "copy", "other.json")]
        names = {r["es"]: r for r in rows if r["field"] == "name"}
        self.assertEqual(set(names), {"Libro", "Otro libro"})
        self.assertEqual(set(names["Libro"]["es_sources"]), {str(first), str(same)})
        self.assertEqual(names["Otro libro"]["es_sources"], [str(other)])
        text_row = next(r for r in rows if r["field"] == "text")
        self.assertEqual(set(text_row["es_sources"]), {str(first), str(same), str(other)})

    def test_ambiguous_parent_field_fails_even_when_child_matches_one_copy(self) -> None:
        core = self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        core.extra["conflict"] = {"conflict.json": [self.book(name="Otro libro")]}
        self.layer("child", "core", [self.book()])
        self.assert_rejected("ambiguous parent field", "child")

    def test_identical_parent_copies_are_unambiguous(self) -> None:
        core = self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        core.extra["copy"] = {"copy.json": [self.book()]}
        self.layer("child", "core", [self.book()])
        rows = [r for r in self.rows("child") if r["layer"] == "child"]
        self.assertEqual(len(rows), 2)
        self.assertEqual({r["scope"] for r in rows}, {"core"})

    def test_invalid_parent_declarations_fail_without_replacing_outputs(self) -> None:
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        child = self.layer("child", "core", [])
        grandchild = self.layer("grandchild", "child", [])
        child.plugin_master = grandchild.plugin_master = "core"
        for invalid, expected in [("missing", "missing parent"),
                                  (None, "exactly one layer"),
                                  ("grandchild", "cycle")]:
            with self.subTest(parent=invalid):
                child.parent = invalid
                self.assert_rejected(expected, "grandchild")

    def test_missing_and_doubly_claimed_inputs_are_rejected(self) -> None:
        self.layer("core", None, [self.book()], [self.book("Book", "Text")])
        child = self.layer("child", "core", [])
        child.masters = ["absent"]
        child.plugin_master = "core"
        code, errors = self.run_alignment("child")
        self.assertNotEqual(code, 0)
        self.assertIn("missing en input", errors)
        child.masters = ["core"]
        self.assert_rejected("repeat a master", "child")
        child.masters = None
        child.extra["core"] = {"records.json": [self.book()]}
        self.assert_rejected("claimed by core and child", "child")


class CellNameTextTests(unittest.TestCase):
    """plan/261112-2155/D4: a cell name is no text. A Region's name and the
    two cell settings are shown through `.cel` rows (DEC-0634);
    `sStartCellError` quotes the shown name, so it stays text."""

    @staticmethod
    def gmst(gid: str, value: str) -> dict[str, Any]:
        return {"type": "GameSetting", "id": gid, "value": {"type": "String", "data": value}}

    def test_a_region_and_the_cell_settings_are_no_text(self) -> None:
        for rec in ({"type": "Region", "id": "ai", "name": "Ascadian Isles Region"},
                    self.gmst("sDefaultCellname", "Wilderness"),
                    self.gmst("sStartCell", "Cavern of the Incarnate")):
            with self.subTest(rec.get("id")):
                self.assertEqual(list(align.texts(rec)), [])

    def test_the_start_cell_error_is_text(self) -> None:
        rec = self.gmst("sStartCellError", "No cell.")
        self.assertEqual(list(align.texts(rec)), [("value", "No cell.")])


if __name__ == "__main__":
    unittest.main()
