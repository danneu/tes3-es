"""The topic registry: its file format, the seed, and what `check` reports.

`topics.tsv` is the committed pairing of English and Spanish dialogue topics
(tools/links/topics.py). The pairing itself is exercised in test_topic_pairs.py;
here the subject is the file and the checker that keeps it true.
"""
import contextlib
import os
from pathlib import Path
import tempfile
import unittest
from typing import Any, Iterator

from fixture_layers import Declared, build

from tools.layout import Tree, override
from tools.tree import align  # noqa: E402
from tools.links import topics  # noqa: E402

Record = dict[str, Any]
SourceFile = tuple[str, list[Record]]


def info(iid: str, text: str = "", speaker: str = "", cell: str = "") -> Record:
    return {"type": "DialogueInfo", "id": iid, "flags": "", "text": text,
            "speaker_id": speaker, "speaker_race": "", "speaker_class": "",
            "speaker_faction": "", "speaker_cell": cell, "player_faction": "",
            "data": {"dialogue_type": "Topic", "speaker_sex": "Any",
                     "disposition": 0, "speaker_rank": -1, "player_rank": -1},
            "filters": [], "script_text": ""}


def dialogue(name: str, *infos: Record, kind: str = "Topic",
             deleted: bool = False) -> list[Record]:
    return [{"type": "Dialogue", "id": name,
             "flags": "DELETED" if deleted else "", "dialogue_type": kind},
            *infos]


# The master each fixture file translates, as a layer.toml would declare it
# (plan/261020-0900/I3); `english` and `spanish` record it.
DECLARED: dict[str, str] = {}


def declared(path: str) -> str:
    return DECLARED[path]


def english(*groups: list[Record], master: str = "Bloodmoon") -> list[SourceFile]:
    path = f"/tree/en/{master}.json"
    DECLARED[path] = master
    return [(path, [r for g in groups for r in g])]


def spanish(*groups: list[Record], master: str = "Bloodmoon") -> list[SourceFile]:
    path = f"/tree/es/{master}/24_Dialogue/t.json"
    DECLARED[path] = master
    return [(path, [r for g in groups for r in g])]


def rows(*values: tuple[str, str, str, str, str]) -> topics.Registry:
    return topics.Registry([topics.Row(*v) for v in values])


def problems(registry: topics.Registry, en_files: list[SourceFile],
             es_files: list[SourceFile]) -> list[str]:
    found, _warnings = topics.check_files(registry, en_files, es_files, False, declared)
    return [f"{p.kind}: {p.detail}" for p in found]


def kinds(registry: topics.Registry, en_files: list[SourceFile],
          es_files: list[SourceFile]) -> list[str]:
    found, _warnings = topics.check_files(registry, en_files, es_files, False, declared)
    return sorted(p.kind for p in found)


class FileFormatTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp.name, "topics.tsv")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, body: str) -> None:
        with open(self.path, "w", encoding="utf-8") as stream:
            stream.write(body)

    def test_comments_and_blank_lines_are_ignored(self) -> None:
        self.write("# a comment\n\n  \nBloodmoon\tTopic\tsnow\tnieve\t\n")
        registry = topics.read_registry(self.path)
        self.assertEqual([r.key for r in registry.rows],
                         [("Bloodmoon", "Topic", "snow", "nieve")])

    def test_a_missing_file_is_empty_not_an_error(self) -> None:
        self.assertEqual(len(topics.read_registry(self.path + ".nope")), 0)

    def test_a_row_with_an_empty_side_needs_a_note(self) -> None:
        self.write("Bloodmoon\tTopic\t\tnieve\t\n")
        with self.assertRaises(ValueError):
            topics.read_registry(self.path)
        self.write("Bloodmoon\tTopic\t\tnieve\tSpanish-only\n")
        self.assertEqual(len(topics.read_registry(self.path)), 1)

    def test_a_row_without_five_columns_is_rejected(self) -> None:
        self.write("Bloodmoon\tTopic\tsnow\tnieve\n")
        with self.assertRaises(ValueError):
            topics.read_registry(self.path)

    def test_a_row_with_no_topic_at_all_is_rejected(self) -> None:
        self.write("Bloodmoon\tTopic\t\t\tnothing\n")
        with self.assertRaises(ValueError):
            topics.read_registry(self.path)

    def test_a_round_trip_keeps_the_rows_and_the_spaces_in_an_id(self) -> None:
        """Bethesda shipped a topic whose id ends in a space."""
        written = [topics.Row("Tribunal", "Topic", "duties", "deberes", ""),
                   topics.Row("Morrowind", "Topic", "Telvanni Mouths ",
                              "vocales Telvanni", "")]
        topics.write_registry(self.path, written)
        back = topics.read_registry(self.path)
        self.assertEqual([r.topic_en for r in back.rows],
                         ["Telvanni Mouths ", "duties"])  # Morrowind sorts first
        self.assertEqual(back.rows[0].topic_es, "vocales Telvanni")


class SeedTest(unittest.TestCase):
    def test_seed_then_check_reports_nothing(self) -> None:
        en = english(dialogue("snow", info("s1", "Snow.", speaker="npc")),
                     dialogue("duties", info("s2", "Sweep.", speaker="npc")))
        es = spanish(dialogue("nieve", info("s1", "Nieve.", speaker="npc")))
        seeded = topics.Registry(topics.seed_rows(en, es, topics.Registry([]), declared))
        self.assertEqual({(r.topic_en, r.topic_es) for r in seeded.rows},
                         {("snow", "nieve"), ("duties", "")})
        self.assertEqual(problems(seeded, en, es), [])

    def test_the_seed_keeps_a_note_already_written(self) -> None:
        en = english(dialogue("snow", info("s1", "Snow.", speaker="npc")))
        es = spanish(dialogue("nieve", info("s1", "Nieve.", speaker="npc")),
                     dialogue("Tumbas", info("x9", "Solo en espanol.")))
        old = rows(("Bloodmoon", "Topic", "", "Tumbas", "a Spanish-only addition"))
        seeded = topics.seed_rows(en, es, old, declared)
        note = next(r.note for r in seeded if r.topic_es == "Tumbas")
        self.assertEqual(note, "a Spanish-only addition")

    def test_a_deleted_rename_stub_gets_no_row(self) -> None:
        """`rename_topic.py` leaves a DELETED record where the old id was."""
        en = english(dialogue("snow", info("s1", "Snow.", speaker="npc")))
        es = spanish(dialogue("snow", deleted=True),
                     dialogue("nieve", info("s1", "Nieve.", speaker="npc")))
        seeded = topics.seed_rows(en, es, topics.Registry([]), declared)
        self.assertEqual([(r.topic_en, r.topic_es) for r in seeded],
                         [("snow", "nieve")])


class CheckTest(unittest.TestCase):
    def setUp(self) -> None:
        self.en = english(dialogue("snow", info("s1", "Snow.", speaker="npc")))
        self.es = spanish(dialogue("nieve", info("s1", "Nieve.", speaker="npc")))
        self.good = rows(("Bloodmoon", "Topic", "snow", "nieve", ""))

    def test_a_complete_registry_reports_nothing(self) -> None:
        self.assertEqual(problems(self.good, self.en, self.es), [])

    def test_a_spanish_topic_with_no_row_is_reported(self) -> None:
        es = spanish(dialogue("nieve", info("s1", "Nieve.", speaker="npc")),
                     dialogue("lluvia", info("s2", "Lluvia.", speaker="npc")))
        self.assertEqual(kinds(self.good, self.en, es), ["no-row"])

    def test_an_english_topic_with_no_row_is_reported(self) -> None:
        en = english(dialogue("snow", info("s1", "Snow.", speaker="npc")),
                     dialogue("rain", info("s2", "Rain.", speaker="npc")))
        self.assertEqual(kinds(self.good, en, self.es), ["no-row"])

    def test_a_row_naming_a_topic_that_is_gone_is_stale(self) -> None:
        registry = rows(("Bloodmoon", "Topic", "snow", "nevada", "renamed"))
        found = problems(registry, self.en, self.es)
        self.assertIn("stale", found[0])
        self.assertEqual(kinds(registry, self.en, self.es), ["no-row", "stale"])

    def test_a_row_names_its_ids_as_the_engine_folds_them(self) -> None:
        # Only A to Z fold: "Nieve" is another id than the record's "nieve"
        # once the capital is outside A to Z.
        en = english(dialogue("snow", info("s1", "Snow.", speaker="npc")))
        es = spanish(dialogue("órdenes", info("s1", "Órdenes.", speaker="npc")))
        self.assertEqual(kinds(rows(("Bloodmoon", "Topic", "SNOW", "Órdenes", "")), en, es),
                         ["no-row", "stale"])
        self.assertEqual(problems(rows(("Bloodmoon", "Topic", "SNOW", "órdenes", "")), en, es),
                         [])

    def test_a_row_in_the_wrong_master_is_stale_and_says_where(self) -> None:
        registry = rows(("Tribunal", "Topic", "snow", "nieve", ""))
        found = problems(registry, self.en, self.es)
        self.assertTrue(any("Bloodmoon Topic" in f for f in found), found)

    def test_a_duplicated_row_is_reported_as_over_claimed(self) -> None:
        registry = rows(("Bloodmoon", "Topic", "snow", "nieve", ""),
                        ("Bloodmoon", "Topic", "snow", "nieve", ""))
        self.assertEqual(kinds(registry, self.en, self.es),
                         ["over-claimed", "over-claimed"])

    def test_a_row_of_the_wrong_kind_is_stale(self) -> None:
        """The ids exist, but as Topic records, not as a Journal."""
        registry = rows(("Bloodmoon", "Journal", "snow", "nieve", ""))
        found = problems(registry, self.en, self.es)
        self.assertEqual(kinds(registry, self.en, self.es),
                         ["no-row", "no-row", "stale", "stale"])
        self.assertTrue(any("Bloodmoon Topic" in f for f in found), found)

    def test_a_deleted_spanish_topic_needs_no_row(self) -> None:
        es = spanish(dialogue("snow", deleted=True),
                     dialogue("nieve", info("s1", "Nieve.", speaker="npc")))
        self.assertEqual(problems(self.good, self.en, es), [])

    def test_identical_ids_of_another_kind_need_no_row(self) -> None:
        en = english(dialogue("snow", info("s1", "Snow.", speaker="npc")),
                     dialogue("MS_Liar", info("j1", "Journal."), kind="Journal"))
        es = spanish(dialogue("nieve", info("s1", "Nieve.", speaker="npc")),
                     dialogue("MS_Liar", info("j1", "Diario."), kind="Journal"))
        self.assertEqual(problems(self.good, en, es), [])

    def test_a_spanish_journal_id_the_english_lacks_is_reported(self) -> None:
        """The mangled ids (`HH_SunkenTreaClaro`) must not pass in silence."""
        es = spanish(dialogue("nieve", info("s1", "Nieve.", speaker="npc")),
                     dialogue("HH_SunkenTreaClaro", info("j1", "Diario."),
                              kind="Journal"))
        self.assertEqual(kinds(self.good, self.en, es), ["no-row"])
        registry = rows(("Bloodmoon", "Topic", "snow", "nieve", ""),
                        ("Bloodmoon", "Journal", "", "HH_SunkenTreaClaro",
                         "id mangled by a replace pass"))
        self.assertEqual(problems(registry, self.en, es), [])

    def test_an_english_record_of_another_kind_needs_no_row(self) -> None:
        """A master may declare a Journal the Spanish plugin never overrides."""
        en = english(dialogue("snow", info("s1", "Snow.", speaker="npc")),
                     dialogue("MS_Liar", info("j1", "Journal."), kind="Journal"))
        self.assertEqual(problems(self.good, en, self.es), [])

    def test_the_stages_disagreeing_is_a_warning_not_a_problem(self) -> None:
        en = english(dialogue("snow", info("s1", "Snow.", speaker="npc")),
                     dialogue("nieve", info("s2", "Nieve.", speaker="npc")))
        es = spanish(dialogue("nieve", info("x1", "Nieve.", speaker="npc")))
        registry = rows(("Bloodmoon", "Topic", "snow", "nieve", "read both"),
                        ("Bloodmoon", "Topic", "nieve", "", "dropped"))
        found, warnings = topics.check_files(registry, en, es, True, declared)
        self.assertEqual(found, [])
        self.assertEqual(len(warnings), 1)
        self.assertIn("the stages say 'nieve'", warnings[0])


class FoldTest(unittest.TestCase):
    """One Spanish id for two English topics merges them in the engine:
    "Empire" and "the Empire" were both "Imperio", and the 20 "Empire"
    lines shadowed the "the Empire" ones. A fold the project keeps is a
    `<DEV id>: <why>` note on each of its rows."""

    LIVE = frozenset({"DEV-CORE-16"})
    NOTE = "DEV-CORE-16: no NPC answers both (DEC-0176)"

    def problems(self, *rows: topics.Row) -> list[tuple[str, str, str]]:
        found = topics.fold_problems(topics.Registry(rows), self.LIVE)
        return [(p.kind, p.master, p.topic_en) for p in found]

    def test_two_english_topics_of_one_master_under_one_id_fail(self) -> None:
        self.assertEqual(
            self.problems(topics.Row("Morrowind", "Topic", "Empire", "Imperio", ""),
                          topics.Row("Morrowind", "Topic", "the Empire", "Imperio", "")),
            [("merged", "Morrowind", "Empire"), ("merged", "Morrowind", "the Empire")])

    def test_masters_count_as_one_and_case_folds(self) -> None:
        self.assertEqual(
            self.problems(topics.Row("Morrowind", "Topic", "Advancement", "Ascenso", ""),
                          topics.Row("Bloodmoon", "Topic", "promotion", "ascenso", self.NOTE)),
            [("merged", "Morrowind", "Advancement")])
        # A capital outside A to Z makes another id, which the engine keeps apart.
        self.assertEqual(
            self.problems(topics.Row("Morrowind", "Topic", "orders", "Órdenes", ""),
                          topics.Row("Bloodmoon", "Topic", "commands", "órdenes", "")),
            [])

    def test_a_declared_fold_passes_and_one_english_id_in_many_masters_is_no_fold(
            self) -> None:
        self.assertEqual(
            self.problems(topics.Row("Morrowind", "Topic", "Advancement", "Ascenso", self.NOTE),
                          topics.Row("Tribunal", "Topic", "Advancement", "Ascenso", self.NOTE),
                          topics.Row("Bloodmoon", "Topic", "promotion", "ascenso", self.NOTE),
                          topics.Row("Tribunal", "Topic", "Advancement", "Avance", "")),
            [])

    def test_a_fold_note_must_name_a_live_entry_and_cite_its_reason(self) -> None:
        for note in ("DEV-CORE-99: no NPC answers both (DEC-0176)",
                     "DEV-CORE-16: no NPC answers both", "folds in"):
            with self.subTest(note=note):
                self.assertEqual(
                    self.problems(topics.Row("Morrowind", "Topic", "a", "x", self.NOTE),
                                  topics.Row("Morrowind", "Topic", "b", "x", note)),
                    [("merged", "Morrowind", "b")])

    def test_a_fold_note_on_an_unshared_id_is_stale(self) -> None:
        self.assertEqual(
            self.problems(topics.Row("Morrowind", "Topic", "a", "x", self.NOTE)),
            [("stale-fold", "Morrowind", "a")])

    def test_a_row_with_no_spanish_id_folds_into_the_row_citing_its_entry(self) -> None:
        # Morrowind ships one line under "pilgrimage" and the typo
        # "pligrimage"; core holds it once, so the first row claims no
        # record and takes the second's id (core cites DEV-CORE-6; any live
        # entry does here).
        note = "DEV-CORE-16: Bethesda's typo (DEC-0176)"
        folded = topics.Row("Morrowind", "Topic", "pilgrimage", "", note)
        registry = topics.Registry([
            folded, topics.Row("Morrowind", "Topic", "pligrimage", "peregrinaje", note)])
        self.assertEqual(registry.spanish(folded), "peregrinaje")
        self.assertEqual(self.problems(*registry.rows), [])
        # The fold claims no Spanish record, so `topics` counts one row for it.
        en = english(dialogue("pilgrimage", info("p1", "Pilgrimage.")),
                     dialogue("pligrimage", info("p1", "Pilgrimage.")), master="Morrowind")
        es = spanish(dialogue("peregrinaje", info("p1", "Peregrinaje.")),
                     dialogue("pilgrimage", deleted=True), master="Morrowind")
        self.assertEqual(problems(registry, en, es), [])

    def test_a_row_with_no_spanish_id_and_a_plain_note_folds_into_nothing(self) -> None:
        row = topics.Row("Morrowind", "Topic", "pilgrimage", "", "a second name")
        registry = topics.Registry([
            row, topics.Row("Morrowind", "Topic", "pligrimage", "peregrinaje", "")])
        self.assertEqual(registry.spanish(row), "")
        self.assertEqual(self.problems(*registry.rows), [])

    def test_a_fold_into_no_spanish_id_or_two_fails(self) -> None:
        empty = topics.Row("Morrowind", "Topic", "pilgrimage", "", self.NOTE)
        # Another master's row is no target: the fold is within one master.
        for others in ([topics.Row("Tribunal", "Topic", "pligrimage", "peregrinaje", self.NOTE)],
                       [topics.Row("Morrowind", "Topic", "pligrimage", "peregrinaje", self.NOTE),
                        topics.Row("Morrowind", "Topic", "trek", "viaje", self.NOTE)]):
            with self.subTest(others=others):
                registry = topics.Registry([empty, *others])
                self.assertEqual(registry.spanish(empty), "")
                self.assertIn(("fold-target", "Morrowind", "pilgrimage"),
                              self.problems(*registry.rows))


class RenameTest(unittest.TestCase):
    """tools/edit/rename_topic.py keeps the registry row in step with a rename."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp.name, "topics.tsv")
        topics.write_registry(self.path, [
            topics.Row("Bloodmoon", "Topic", "snow", "nieve", ""),
            topics.Row("Tribunal", "Topic", "snow", "nieve", "")])

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_only_the_renamed_master_s_row_moves(self) -> None:
        from tools.edit import rename_topic
        changed = rename_topic.update_registry("nieve", "nevada",
                                               {"Bloodmoon"}, self.path)
        self.assertEqual(changed, 1)
        back = topics.read_registry(self.path)
        self.assertEqual({(r.master, r.topic_es) for r in back.rows},
                         {("Bloodmoon", "nevada"), ("Tribunal", "nieve")})

    def test_a_dry_run_writes_nothing(self) -> None:
        from tools.edit import rename_topic
        changed = rename_topic.update_registry("nieve", "nevada", {"Bloodmoon"},
                                               self.path, dry_run=True)
        self.assertEqual(changed, 1)
        back = topics.read_registry(self.path)
        self.assertEqual({r.topic_es for r in back.rows}, {"nieve"})

    def test_a_plugin_directory_has_its_declared_master(self) -> None:
        from tools.edit import rename_topic
        with fixture_tree() as layout:
            plugin, directory = layout.layer().plugins[-1], layout.plugin_dirs()[-1]
            self.assertEqual(plugin.master, "Tribunal")
            self.assertEqual(rename_topic.master_of_dir(str(directory)), "Tribunal")
            self.assertEqual(rename_topic.master_of_dir(str(directory) + "/"), "Tribunal")


class ShippedTest(unittest.TestCase):
    """A topic id the layer's last release shipped stays in its registry
    (tools/links/topics.py#shipped_problems, plan 261210-2200 D5)."""

    RELEASE = topics.Release("core", "0.0.10", "abc123")
    SHIPPED = (("Morrowind", "Topic", "necromancy", "necromancia", ""),
               ("Morrowind", "Topic", "faith", "fe verdadera", ""))
    RENAMED = (("Morrowind", "Topic", "necromancy", "nigromancia", ""),
               ("Morrowind", "Topic", "faith", "fe verdadera", ""))

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.keep_path = os.path.join(self.temp.name, "shipped-topics-keep.tsv")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def keep(self, *lines: str) -> Any:
        from tools.tree import keeps
        if lines:
            Path(self.keep_path).write_text(
                "# topic\tnote\n" + "".join(f"{line}\n" for line in lines), encoding="utf-8")
        return keeps.read(self.keep_path, topics.SHIPPED_KEEP_COLUMNS)

    def found(self, release: topics.Release | None, current: topics.Registry,
              *keep_lines: str) -> list[tuple[str, str]]:
        return [(p.kind, p.topic_es) for p in topics.shipped_problems(
            release, rows(*self.SHIPPED), current, self.keep(*keep_lines))]

    def test_a_removed_shipped_id_fails(self) -> None:
        self.assertEqual(self.found(self.RELEASE, rows(*self.RENAMED)),
                         [("shipped", "necromancia")])

    def test_a_kept_id_passes_in_any_a_to_z_case(self) -> None:
        current = rows(("Morrowind", "Topic", "necromancy", "Necromancia", ""),
                       ("Morrowind", "Topic", "faith", "fe verdadera", ""))
        self.assertEqual(self.found(self.RELEASE, current), [])

    def test_a_case_change_outside_a_to_z_is_a_rename(self) -> None:
        shipped = rows(("Tribunal", "Topic", "orders", "Órdenes", ""))
        current = rows(("Tribunal", "Topic", "orders", "órdenes", ""))
        found = topics.shipped_problems(self.RELEASE, shipped, current, self.keep())
        self.assertEqual([p.kind for p in found], ["shipped"])

    def test_a_never_shipped_layer_may_rename(self) -> None:
        self.assertEqual(self.found(None, rows(*self.RENAMED)), [])

    def test_a_keep_row_allows_a_removed_id(self) -> None:
        self.assertEqual(self.found(self.RELEASE, rows(*self.RENAMED),
                                    "necromancia\tthe owner accepted the save loss"), [])

    def test_a_keep_row_that_allows_nothing_is_stale(self) -> None:
        self.assertEqual(self.found(self.RELEASE, rows(*self.SHIPPED),
                                    "necromancia\tno longer needed"),
                         [("stale-keep", "necromancia")])

    def test_the_last_release_is_the_newest_version(self) -> None:
        table = os.path.join(self.temp.name, "releases.tsv")
        Path(table).write_text(
            "# layer\tversion\tsha256\tnote\n"
            "core\t0.0.9\taa\tbuilt from 111111111111\n"
            "core\t0.0.10\tbb\tbuilt from 222222222222\n"
            "pfp\t0.0.10\tcc\tbuilt from 222222222222\n", encoding="utf-8")
        self.assertEqual(topics.last_release(table, "core"),
                         topics.Release("core", "0.0.10", "222222222222"))
        self.assertIsNone(topics.last_release(table, "tamriel-rebuilt"))
        self.assertEqual([r.version for r in topics.releases(table, "core")],
                         ["0.0.9", "0.0.10"])

    def test_the_shipped_registry_is_read_at_the_release_commit(self) -> None:
        import subprocess
        from fixture_layers import isolated_git_env
        env = isolated_git_env()
        root = self.temp.name

        def git(*args: str) -> str:
            return subprocess.run(["git", *args], cwd=root, env=env, check=True,
                                  capture_output=True, text=True).stdout.strip()
        git("init", "-q")
        Path(root, "topics.tsv").write_text("shipped\n", encoding="utf-8")
        git("add", "topics.tsv")
        git("commit", "-q", "-m", "release")
        commit = git("rev-parse", "--short=12", "HEAD")
        Path(root, "topics.tsv").write_text("renamed\n", encoding="utf-8")
        self.assertEqual(topics.shipped_text(root, commit, "topics.tsv", env), "shipped\n")
        self.assertIsNone(topics.shipped_text(root, commit, "other.tsv", env))
        with self.assertRaises(ValueError):
            topics.shipped_text(root, "0" * 12, "topics.tsv", env)


class HeldTest(unittest.TestCase):
    """A row of `held-topic-ids` holds: its shipped id stays in the registry
    and in the release it names, its wanted id is no topic yet, and the
    phrase-forms rows show the wanted word as the shipped id
    (tools/links/topics.py#held_problems, plan 261210-2200 D5)."""

    SHIPPED = (("Morrowind", "Topic", "necromancy", "necromancia", ""),
               ("Tribunal", "Topic", "Eleidon's Ward", "Protección de Eleidon", ""))
    FORMS = (("nigromancia", "necromancia"), ("Nigromancia", "necromancia"))

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp.name, "held-topic-ids.tsv")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def found(self, *lines: str, current: topics.Registry | None = None,
              forms: tuple[tuple[str, str], ...] = FORMS,
              marked: set[str] | None = None) -> list[tuple[str, str]]:
        from tools.tree import keeps
        Path(self.path).write_text("# shipped\twanted\trelease\tnote\n"
                                   + "".join(f"{line}\n" for line in lines),
                                   encoding="utf-8")
        held = keeps.read(self.path, topics.HELD_COLUMNS)
        shipped = rows(*self.SHIPPED)
        marks = None if marked is None else (lambda: marked)
        found = topics.held_problems(
            held, current or rows(*self.SHIPPED),
            lambda version: shipped if version == "0.0.10" else None, forms, marks)
        return [(p.topic_es, p.detail.split(": ", 1)[1]) for p in found]

    def test_held_rows_that_hold_pass(self) -> None:
        self.assertEqual(self.found(
            "necromancia\tnigromancia\t0.0.10\tthe art",
            "Protección de Eleidon\tAmparo de Eleidon\t0.0.10\tno markers",
            marked={"nigromancia"}), [])

    def test_a_renamed_held_id_fails(self) -> None:
        current = rows(("Morrowind", "Topic", "necromancy", "nigromancia", ""))
        self.assertEqual([detail for _id, detail in self.found(
            "necromancia\tnigromancia\t0.0.10\tthe art", current=current, marked=set())],
            ["the registry has no Topic id of the held shipped id",
             "the wanted id 'nigromancia' is already a Topic id of the registry"])

    def test_the_release_must_have_shipped_the_id(self) -> None:
        current = rows(*self.SHIPPED, ("Morrowind", "Topic", "guar", "Corky", ""))
        self.assertEqual(self.found(
            "necromancia\tnigromancia\t0.0.9\tthe art",
            "Corky\tCorchito\t0.0.10\tthe guar", current=current, marked=set()),
            [("necromancia", "the layer has no release 0.0.9 whose registry the check "
                             "can read"),
             ("Corky", "release 0.0.10 did not ship the id")])

    def test_a_form_of_the_wanted_word_must_open_the_held_id(self) -> None:
        self.assertEqual(self.found(
            "necromancia\tnigromancia\t0.0.10\tthe art",
            forms=(("Nigromancia", "nigromantes"),), marked=set()),
            [("necromancia", "the phrase-forms row 'Nigromancia' opens 'nigromantes', "
                             "not the held id")])

    def test_a_marked_wanted_word_needs_a_row(self) -> None:
        self.assertEqual(self.found(
            "Protección de Eleidon\tAmparo de Eleidon\t0.0.10\tmarked",
            marked={"amparo de eleidon"}),
            [("Protección de Eleidon", "a marker writes 'Amparo de Eleidon', but no "
                                       "phrase-forms row opens the held id")])

    def test_without_the_lines_every_held_row_needs_a_row(self) -> None:
        self.assertEqual(self.found(
            "Protección de Eleidon\tAmparo de Eleidon\t0.0.10\tno markers"),
            [("Protección de Eleidon", "no phrase-forms row shows 'Amparo de Eleidon' "
                                       "as the held id")])

    def test_an_id_held_twice_fails(self) -> None:
        self.assertEqual(self.found(
            "necromancia\tnigromancia\t0.0.10\tthe art",
            "Necromancia\tnigromancía\t0.0.10\tagain", marked=set()),
            [("Necromancia", "the shipped id is held twice, also at "
                             "held-topic-ids.tsv:2")])


class AlignTest(unittest.TestCase):
    def test_align_reads_the_root_layers_registry(self) -> None:
        with fixture_tree() as layout:
            topics.write_registry(str(layout.place(layout.root_id, "topics")), [
                topics.Row("Morrowind", "Topic", "snow", "nieve", "")])
            registry = align.read_topics()
        self.assertEqual(len(registry), 1)
        self.assertIn("Topic", registry.kinds)


@contextlib.contextmanager
def fixture_tree() -> Iterator[Tree]:
    """A root layer translating two masters, standing in for the real tree
    (TOOL-0523: a test reads fixtures, not the real tree)."""
    with tempfile.TemporaryDirectory() as temp:
        fixture = build(Path(temp), Declared("core", masters=["Morrowind", "Tribunal"],
                                             plugins=[("Morrowind (es)", "Morrowind"),
                                                      ("Tribunal (es)", "Tribunal")]))
        with override(fixture):
            yield fixture


if __name__ == "__main__":
    unittest.main()
