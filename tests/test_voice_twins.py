"""Deleting a clip, and the voiced female twin's own path (DECISIONS 399)."""
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tools.checks import player_sex, voice_text
from tools.layout import tree
from tools.tree import align
from tools.voice import clips, lines, pronounce, tones, voice_progress
from tools.voice.ui import audio, catalog, server, store
from tools.voice.voice_stale import recorded_texts

MALE = "Vo\\n\\m\\Hlo_1.mp3"
OWN = "Vo\\n\\m\\Hlo_1F.mp3"


def bare_state() -> server.State:
    """A State with no `__init__`, for tests that set only the parts they
    use; a promote or a removal counts toward the mods' debt, so it has that
    counter and its lock (tools/voice/ui/server.py#State._count_publish)."""
    state = object.__new__(server.State)
    state._rebuild_cv = threading.Condition()
    state._published = 0
    return state


def bundle(root: Path, **given: Any) -> server.Bundle:
    """A core bundle for a State built by hand: its parts under root, the
    audio cache a mock, unless given."""
    parts: dict[str, Any] = {
        "layer": "core", "mod": False, "layout": tree(),
        "store": store.Store(root / "work", root / "characters.json", root / "provenance.json"),
        "spanish_root": root / "es", "tones_path": root / "tones.tsv",
        "pronunciations": pronounce.Table(root / "pronunciations.tsv"),
        "audio_cache": mock.MagicMock(), "cache_path": root / "voice-catalog.json",
        "dumps": [], "plugins": []}
    parts.update(given)
    return server.Bundle(**parts)


def pc(value: int) -> list[dict[str, Any]]:
    return [{"index": 0, "filter_type": "Function", "function": "PcSex", "comparison": "Equal",
             "id": "", "value": {"type": "Integer", "data": value}}]


def info(iid: str, text: str, prev: str, value: int | None, sound: str = MALE,
         nxt: str = "") -> dict[str, Any]:
    return {"type": "DialogueInfo", "id": iid, "prev_id": prev, "next_id": nxt,
            "data": {"dialogue_type": "Voice"}, "speaker_id": "", "sound_path": sound,
            "text": text, "filters": pc(value) if value is not None else [],
            "script_text": ""}


def pair(twin_sound: str = MALE, twin_text: str = "¡Fuera, forastera!") -> list[dict[str, Any]]:
    return [{"type": "Dialogue", "id": "Hello", "dialogue_type": "Voice"},
            info("1", "¡Fuera, forastero!", "", 0, nxt="1F"),
            info("1F", twin_text, "1", 1, sound=twin_sound)]


class Fixture:
    """A plugin directory, a Spanish audio tree and a voice store."""

    def __init__(self, root: Path, records: list[dict[str, Any]]) -> None:
        self.plugin = root / "p"
        (self.plugin / "31_Dialogue").mkdir(parents=True)
        self.file = self.plugin / "31_Dialogue" / "0001_Hello.json"
        clips.write_records(self.file, records)
        self.audio = root / "es"
        self.store = store.Store(root / "work", root / "characters.json", root / "provenance.json")
        self.cache = audio.AudioCache(root / "work" / "cache.json")

    def clip(self, key: str, text: str, candidate: str | None = None) -> None:
        path = self.audio / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"mp3")
        entry: dict[str, Any] = {"text": text, "tool": "elevenlabs"}
        if candidate is not None:
            entry["candidate"] = candidate
            self.store.write_candidate(key, candidate, b"raw", {"text": text})
        self.store.set_provenance(key, entry)
        self.cache.put(f"es:{catalog.join_key(key)}", duration=1.0)

    def records(self) -> list[dict[str, Any]]:
        return json.loads(self.file.read_text(encoding="utf-8"))

    def lines(self) -> list[clips.Line]:
        return clips.voiced_lines(lines.plugin_files([self.plugin]))


class TwinPathTest(unittest.TestCase):
    def test_the_twin_path_puts_F_before_the_extension(self) -> None:
        self.assertEqual(align.twin_sound_path(MALE), OWN)
        self.assertEqual(align.twin_sound_path("vo/a/f/bIdl_AF005.mp3"), "vo/a/f/bIdl_AF005F.mp3")

    def test_a_twin_on_its_own_path_is_still_the_twin(self) -> None:
        # Intent: moving a twin to its own clip must not unpair it, or every
        # tool that finds twins by place and shape loses it.
        records = pair(OWN.lower().replace("\\", "/"))
        self.assertEqual(align.twin_sound(records[2], records[1]), "own")
        self.assertEqual(align.player_sex_copy_of(records[2], records[1]), "1")
        records = pair("Vo\\n\\m\\Hlo_2.mp3")
        self.assertEqual(align.twin_sound(records[2], records[1]), "other")
        self.assertIsNone(align.player_sex_copy_of(records[2], records[1]))

    def test_the_pair_gate_takes_the_own_path_and_refuses_another(self) -> None:
        for sound, ok in ((MALE, True), (OWN, True), ("Vo\\n\\m\\Hlo_2.mp3", False)):
            with tempfile.TemporaryDirectory() as temporary:
                fixture = Fixture(Path(temporary), pair(sound))
                index = player_sex.index_dirs([fixture.plugin])
                male = index.find("p", "1", "")[0]
                fields = [d for kind, d in player_sex.structure(male, index) if kind == "fields"]
                self.assertEqual(not fields, ok, (sound, fields))


class DropTest(unittest.TestCase):
    def test_drop_deletes_the_clip_and_all_that_brings_it_back(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = Fixture(root, pair())
            candidate = store.uuid7()
            fixture.clip("n/m/Hlo_1.mp3", "¡Fuera de aquí!", candidate)
            lines = fixture.lines()
            key = clips.resolve("1", lines)
            done = clips.drop(key, lines, fixture.audio, fixture.store, fixture.cache)
            self.assertFalse((fixture.audio / "n/m/Hlo_1.mp3").exists())
            self.assertEqual(fixture.store.provenance(), {})
            self.assertEqual(fixture.store.candidate_ids("n/m/Hlo_1.mp3"), [])
            self.assertEqual(fixture.cache.get("es:n/m/hlo_1"), {})
            # Both halves played it: each goes back to the English recording.
            self.assertEqual([line.id for line in done.others], ["1", "1F"])
            self.assertEqual(fixture.records(), pair())

    def test_dropping_a_twins_own_clip_puts_it_back_on_the_male_path(self) -> None:
        # Intent: no vanilla file stands behind the twin path, so a twin left
        # there without its clip would say nothing (DECISIONS 399(3)).
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), pair(OWN))
            fixture.clip("n/m/Hlo_1F.mp3", "¡Fuera, forastera!")
            lines = fixture.lines()
            done = clips.drop(clips.resolve("1F", lines), lines, fixture.audio, fixture.store)
            self.assertEqual([line.id for line in done.moved], ["1F"])
            self.assertEqual(fixture.records()[2]["sound_path"], MALE)

    def test_a_dry_run_changes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), pair())
            fixture.clip("n/m/Hlo_1.mp3", "¡Fuera de aquí!")
            lines = fixture.lines()
            clips.drop("n/m/Hlo_1.mp3", lines, fixture.audio, fixture.store, dry_run=True)
            self.assertTrue((fixture.audio / "n/m/Hlo_1.mp3").exists())
            self.assertIn("n/m/Hlo_1.mp3", fixture.store.provenance())

    def test_drop_puts_the_promoted_tags_back_in_voice_tones(self) -> None:
        # Intent: voice-tones holds the last take's tags, promoted or not;
        # a re-voice must start from the ones the owner promoted.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = Fixture(root, pair())
            fixture.clip("n/m/Hlo_1.mp3", "¡Fuera de aquí!")
            made = fixture.store.provenance_for("n/m/Hlo_1.mp3") or {}
            fixture.store.set_provenance("n/m/Hlo_1.mp3", {**made, "direction": "gruff,slow"})
            table = root / "tones.tsv"
            tones.set_override(table, "n/m/Hlo_1.mp3", tone="aggressive", direction="shouted")
            done = clips.drop("n/m/Hlo_1.mp3", fixture.lines(), fixture.audio, fixture.store,
                              tones_path=table)
            self.assertEqual(done.direction, "gruff,slow")
            self.assertEqual(tones.read_overrides(table)["n/m/hlo_1.mp3"],
                             tones.Override("aggressive", "gruff,slow"))

    def test_drop_clears_tags_the_promoted_take_lacked_and_leaves_a_hand_made_clips(
            self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = Fixture(root, pair())
            table = root / "tones.tsv"
            fixture.clip("n/m/Hlo_1.mp3", "¡Fuera de aquí!")
            tones.set_override(table, "n/m/Hlo_1.mp3", direction="shouted")
            clips.drop("n/m/Hlo_1.mp3", fixture.lines(), fixture.audio, fixture.store,
                       tones_path=table)
            self.assertEqual(tones.read_overrides(table), {})
            fixture.clip("n/m/Hlo_1.mp3", "¡Fuera de aquí!")
            fixture.store.set_provenance("n/m/Hlo_1.mp3", {"tool": "manual", "text": "x"})
            tones.set_override(table, "n/m/Hlo_1.mp3", direction="shouted")
            done = clips.drop("n/m/Hlo_1.mp3", fixture.lines(), fixture.audio, fixture.store,
                              tones_path=table)
            self.assertIsNone(done.direction)
            self.assertEqual(tones.read_overrides(table)["n/m/hlo_1.mp3"].direction, "shouted")

    def test_drop_puts_the_promoted_hints_back_in_voice_tones(self) -> None:
        # Intent: a clip dropped because its Spanish changed must not take
        # the owner's hints with its provenance (TOOL-0605).
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = Fixture(root, pair())
            fixture.clip("n/m/Hlo_1.mp3", "[deadpan] ¡Fuera [yell] de aquí!")
            made = fixture.store.provenance_for("n/m/Hlo_1.mp3") or {}
            fixture.store.set_provenance("n/m/Hlo_1.mp3",
                                         {**made, "source_text": "¡Fuera de aquí!"})
            table = root / "tones.tsv"
            done = clips.drop("n/m/Hlo_1.mp3", fixture.lines(), fixture.audio, fixture.store,
                              tones_path=table)
            self.assertEqual((done.direction, done.hinted), ("deadpan", "¡Fuera [yell] de aquí!"))
            self.assertEqual(tones.read_overrides(table)["n/m/hlo_1.mp3"],
                             tones.Override("", "deadpan", "", "¡Fuera [yell] de aquí!"))

    def test_a_dry_run_writes_no_tags(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = Fixture(root, pair())
            fixture.clip("n/m/Hlo_1.mp3", "¡Fuera de aquí!")
            made = fixture.store.provenance_for("n/m/Hlo_1.mp3") or {}
            fixture.store.set_provenance("n/m/Hlo_1.mp3", {**made, "direction": "deadpan"})
            table = root / "tones.tsv"
            tones.set_override(table, "n/m/Hlo_1.mp3", direction="shouted")
            before = table.read_bytes()
            done = clips.drop("n/m/Hlo_1.mp3", fixture.lines(), fixture.audio, fixture.store,
                              dry_run=True, tones_path=table)
            self.assertEqual(done.direction, "deadpan")
            self.assertEqual(table.read_bytes(), before)

    def test_a_twin_on_the_male_clip_is_not_a_drop_target(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), pair())
            with self.assertRaises(ValueError):
                clips.resolve("1F", fixture.lines())

    def test_drop_leaves_no_empty_folder(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), pair())
            fixture.clip("n/m/Hlo_1.mp3", "¡Fuera de aquí!")
            (fixture.audio / "a").mkdir()
            lines = fixture.lines()
            clips.drop("n/m/Hlo_1.mp3", lines, fixture.audio, fixture.store)
            self.assertEqual(sorted(p.name for p in fixture.audio.iterdir()), ["a"])

    def test_an_unknown_line_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), pair())
            with self.assertRaises(ValueError):
                clips.resolve("2", fixture.lines())


class GateTest(unittest.TestCase):
    def found(self, records: list[dict[str, Any]],
              provenance: dict[str, dict[str, object]]) -> list[voice_text.Mismatch]:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), records)
            return voice_text.mismatches(lines.plugin_files([fixture.plugin]), recorded_texts(provenance))

    def test_the_failure_names_the_deletion(self) -> None:
        found = self.found(pair(), {"n/m/Hlo_1.mp3": {"text": "¡Fuera de aquí!"}})
        self.assertIn("python3 -m tools.voice.clips drop --layer core 1",
                      found[0].line("core"))

    def test_a_twin_on_the_male_clip_owns_no_clip_and_is_held_to_nothing(self) -> None:
        # Intent: a twin with no clip of its own falls back to its male
        # line's Spanish clip (DECISIONS 415); only the male line is held to
        # it, so the 11 lines with a Spanish clip may split.
        self.assertEqual(self.found(pair(), {"n/m/Hlo_1.mp3": {"text": "¡Fuera, forastero!"}}),
                         [])

    def groups(self, records: list[dict[str, Any]]) -> list[voice_text.TwinGroup]:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), records)
            return voice_text.problems(lines.plugin_files([fixture.plugin]), {})[1]

    def test_twins_of_one_recording_must_read_the_same(self) -> None:
        # Intent: twins of male lines on one recording will share one clip
        # on the twin path; the gate holds them together at commit time, not
        # only the voice UI at promote time (STATUS A367).
        def two(second: str, sound: str = MALE) -> list[dict[str, Any]]:
            return pair() + [info("2", "¡Fuera, forastero!", "1F", 0, nxt="2F"),
                             info("2F", second, "2", 1, sound=sound)]
        self.assertEqual(self.groups(two("Fuera, forastera...")), [])
        found = self.groups(two("¡Largo, forastera!"))
        self.assertEqual([(g.male, sorted(g.texts)) for g in found],
                         [("n/m/Hlo_1.mp3", ["1F", "2F"])])
        self.assertIn("n/m/Hlo_1F.mp3", found[0].line())
        # A twin already on its own path still counts with the others.
        self.assertEqual(len(self.groups(two("¡Largo, forastera!", OWN))), 1)

    def test_twins_of_different_recordings_may_differ(self) -> None:
        records = pair() + [info("2", "¡Fuera, forastero!", "1F", 0, sound="Vo\\n\\m\\Hlo_2.mp3",
                                 nxt="2F"),
                            info("2F", "¡Largo, forastera!", "2", 1, sound="Vo\\n\\m\\Hlo_2.mp3")]
        self.assertEqual(self.groups(records), [])

    def test_a_twin_on_its_own_path_is_held_to_its_own_clip(self) -> None:
        provenance = {"n/m/Hlo_1.mp3": {"text": "¡Fuera, forastero!"},
                      "n/m/Hlo_1F.mp3": {"text": "¡Fuera, forastera!"}}
        self.assertEqual(self.found(pair(OWN), provenance), [])
        provenance["n/m/Hlo_1F.mp3"] = {"text": "¡Largo, forastera!"}
        self.assertEqual([(m.id, m.clip) for m in self.found(pair(OWN), provenance)],
                         [("1F", "n/m/Hlo_1F.mp3")])

    def test_a_twin_on_its_own_path_with_no_clip_fails(self) -> None:
        found = self.found(pair(OWN), {"n/m/Hlo_1.mp3": {"text": "¡Fuera, forastero!"}})
        self.assertEqual([(m.id, m.recorded) for m in found], [("1F", None)])
        self.assertIn("plays nothing", found[0].line("core"))


class CatalogTest(unittest.TestCase):
    def build(self, records: list[dict[str, Any]]) -> catalog.Catalog:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = Fixture(root, records)
            vo = root / "vo"
            (vo / "n" / "m").mkdir(parents=True)
            (vo / "n" / "m" / "Hlo_1.mp3").write_bytes(b"")
            (vo / "n" / "m" / "Hlo_2.mp3").write_bytes(b"")
            return catalog.build(vo, [], [("Morrowind", fixture.plugin)])

    def test_a_voiced_twin_is_listed_next_to_its_male_line_in_its_group(self) -> None:
        for sound in (MALE, OWN):
            files = self.build(pair(sound)).files
            self.assertEqual([f["path"] for f in files],
                             ["n/m/Hlo_1.mp3", "n/m/Hlo_1F.mp3", "n/m/Hlo_2.mp3"])
            male, twin = files[0], files[1]
            self.assertEqual(male["spanish"], "¡Fuera, forastero!")
            self.assertEqual(twin["spanish"], "¡Fuera, forastera!")
            self.assertEqual(twin["group"], male["group"])
            self.assertEqual(catalog.english_path(twin), "n/m/Hlo_1.mp3")
            self.assertEqual(twin["twin_of"], "n/m/Hlo_1.mp3")

    def test_an_old_cache_is_rebuilt(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary) / "catalog.json"
            vo = Path(temporary) / "vo"
            (vo / "a").mkdir(parents=True)
            (vo / "a" / "x.mp3").write_bytes(b"")
            cache.write_text(json.dumps({"files": [], "groups": []}))
            self.assertEqual(len(catalog.load(cache, vo, [], []).files), 1)

    def test_a_spanish_edit_reuses_the_parsed_english(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = Fixture(root, pair())
            vo = root / "vo"
            (vo / "n" / "m").mkdir(parents=True)
            (vo / "n" / "m" / "Hlo_1.mp3").write_bytes(b"")
            dump = root / "Morrowind.json"
            dump.write_text(json.dumps(
                [{"type": "Dialogue", "id": "Hello"}, info("1", "Go away!", "", None)]))
            cache = root / "work" / "catalog.json"

            def load() -> catalog.Catalog:
                return catalog.load(cache, vo, [("Morrowind", dump)],
                                    [("Morrowind", fixture.plugin)])

            load()
            os.utime(fixture.file, (time.time() + 10, time.time() + 10))
            parsed = mock.patch.object(catalog, "english_with_states",
                                       side_effect=AssertionError("English re-parsed"))
            with parsed:
                self.assertEqual(load().files[0]["english"], "Go away!")
            # TOOL-0589: a dump written again with the same bytes, as an
            # alignment that converts again leaves it, keeps the parse.
            same = root / "same.json"
            same.write_bytes(dump.read_bytes())
            os.replace(same, dump)
            os.utime(dump, (time.time() + 20, time.time() + 20))
            with parsed:
                self.assertEqual(load().files[0]["english"], "Go away!")
            # Other bytes stamped older than the cache are still other bytes.
            dump.write_text(json.dumps(
                [{"type": "Dialogue", "id": "Hello"}, info("1", "Leave!", "", None)]))
            os.utime(dump, (time.time() - 3600, time.time() - 3600))
            self.assertEqual(load().files[0]["english"], "Leave!")


class ServerTest(unittest.TestCase):
    """State.promote and remove_spanish on a twin, with no API and no audio
    tools: the candidate is a file written by the fixture."""

    def state(self, fixture: Fixture, built: catalog.Catalog) -> server.State:
        state = bare_state()
        state.bundles = {"core": bundle(
            fixture.plugin.parent, store=fixture.store, spanish_root=fixture.audio,
            audio_cache=fixture.cache, plugins=[("Morrowind", fixture.plugin)])}
        state._catalog = built
        state._by_path = built.by_path()
        state._by_folded = {path.casefold(): path for path in state._by_path}
        state._catalog_lock = mock.MagicMock()
        return state

    def run_promote(self, records: list[dict[str, Any]]) -> tuple[Fixture, server.State]:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fixture = Fixture(root, records)
        vo = root / "vo"
        (vo / "n" / "m").mkdir(parents=True)
        (vo / "n" / "m" / "Hlo_1.mp3").write_bytes(b"")
        built = catalog.build(vo, [], [("Morrowind", fixture.plugin)])
        state = self.state(fixture, built)
        candidate = store.uuid7()
        twin = "n/m/Hlo_1F.mp3"
        fixture.store.write_candidate(twin, candidate, b"raw", {"text": "¡Fuera, forastera!"})
        fixture.store.candidate_files(twin, candidate)[1].write_bytes(b"mp3")
        with mock.patch.object(server.State, "run_voice_progress"), \
                mock.patch.object(server.State, "file_json", return_value={}):
            state.promote(twin, candidate)
        return fixture, state

    def test_promoting_a_twins_clip_moves_it_to_its_own_path(self) -> None:
        fixture, state = self.run_promote(pair())
        self.assertTrue((fixture.audio / "n/m/Hlo_1F.mp3").is_file())
        self.assertEqual(fixture.store.provenance()["n/m/Hlo_1F.mp3"]["review"], "approved")
        self.assertEqual(fixture.records()[2]["sound_path"], OWN)
        self.assertEqual(fixture.records()[1]["sound_path"], MALE)
        with mock.patch.object(server.State, "run_voice_progress"), \
                mock.patch.object(server.State, "file_json", return_value={}):
            state.remove_spanish("n/m/Hlo_1F.mp3")
        self.assertEqual(fixture.records()[2]["sound_path"], MALE)
        self.assertFalse((fixture.audio / "n/m/Hlo_1F.mp3").exists())

    def test_twins_that_say_different_things_share_no_clip(self) -> None:
        records = pair() + [info("2", "¡Fuera, forastero!", "1F", 0, nxt="2F"),
                            info("2F", "¡Largo, forastera!", "2", 1)]
        with self.assertRaises(server.ApiError) as caught:
            self.run_promote(records)
        self.assertEqual(caught.exception.status, 409)

    def test_a_male_clip_promotes_beside_a_fallback_twin_that_differs(self) -> None:
        # Intent: DECISIONS 415, the owner may promote a male clip alone; its
        # twin keeps the male path and falls back to the new clip, and the
        # voice-text gate holds only the male line to it.
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fixture = Fixture(root, pair())
        vo = root / "vo"
        (vo / "n" / "m").mkdir(parents=True)
        (vo / "n" / "m" / "Hlo_1.mp3").write_bytes(b"")
        state = self.state(fixture, catalog.build(vo, [], [("Morrowind", fixture.plugin)]))
        male = "n/m/Hlo_1.mp3"
        candidate = store.uuid7()
        fixture.store.write_candidate(male, candidate, b"raw", {"text": "¡Fuera, forastero!"})
        fixture.store.candidate_files(male, candidate)[1].write_bytes(b"mp3")
        with mock.patch.object(server.State, "run_voice_progress"), \
                mock.patch.object(server.State, "file_json", return_value={}):
            state.promote(male, candidate)
        self.assertEqual(fixture.store.provenance()[male]["source_text"], "¡Fuera, forastero!")
        self.assertEqual(fixture.records()[2]["sound_path"], MALE)
        self.assertEqual(voice_text.problems(lines.plugin_files([fixture.plugin]),
                                             recorded_texts(fixture.store.provenance())),
                         ([], []))


    def test_a_dropped_clip_is_listed_as_a_line_to_voice(self) -> None:
        # DECISIONS 399(2): the line plays English again and voice-ui lists it
        # among the files with no Spanish audio, which the "missing Spanish
        # only" filter and "Generate candidates for all missing" take.
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fixture = Fixture(root, pair())
        fixture.clip("n/m/Hlo_1.mp3", "¡Fuera de aquí!")
        vo = root / "vo"
        (vo / "n" / "m").mkdir(parents=True)
        (vo / "n" / "m" / "Hlo_1.mp3").write_bytes(b"")
        state = self.state(fixture, catalog.build(vo, [], [("Morrowind", fixture.plugin)]))
        entry = state.entry("n/m/Hlo_1.mp3")
        self.assertTrue(state.file_json(entry, with_duration=False)["has_spanish"])
        lines = fixture.lines()
        clips.drop(clips.resolve("1", lines), lines, fixture.audio, fixture.store)
        shown = state.file_json(entry, with_duration=False)
        self.assertFalse(shown["has_spanish"])
        self.assertEqual(shown["spanish"], "¡Fuera, forastero!")
        twin = state.file_json(state.entry("n/m/Hlo_1F.mp3"), with_duration=False)
        self.assertFalse(twin["has_spanish"])
        self.assertEqual(twin["twin_of"], "n/m/Hlo_1.mp3")


class UnsplitTest(unittest.TestCase):
    """`player_sex unsplit` deletes the twin, so its own clip has no line to
    play it; it goes as `clips drop` deletes a clip (TOOLING 402)."""

    @staticmethod
    def row(male_id: str) -> player_sex.PairRow:
        return player_sex.PairRow("p", male_id, "", "", "", "accepted", "")

    def undo(self, fixture: Fixture, rows: list[str], ids: list[str],
             dry_run: bool = False) -> list[player_sex.ClipLeft]:
        table = player_sex.Table(str(fixture.plugin.parent / "pairs.tsv"),
                                 list(player_sex.HEAD), [self.row(i) for i in rows])
        index = player_sex.index_dirs([fixture.plugin])
        paths, undone = player_sex.unsplit(table, index, ids)
        if not dry_run:
            for path in paths:
                player_sex.write_json(path, index.files[path])
        return player_sex.drop_twin_clips(undone, index, fixture.audio, fixture.store,
                                          fixture.cache, dry_run)

    def test_unsplit_drops_the_twins_own_clip_and_its_entry(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), pair(OWN))
            fixture.clip("n/m/Hlo_1.mp3", "¡Fuera, forastero!")
            candidate = store.uuid7()
            fixture.clip("n/m/Hlo_1F.mp3", "¡Fuera, forastera!", candidate)
            left = self.undo(fixture, ["1"], ["1F"])
            self.assertEqual([(c.key, c.users) for c in left], [("n/m/Hlo_1F.mp3", [])])
            dropped = left[0].dropped
            assert dropped is not None
            self.assertTrue(dropped.entry and dropped.candidate)
            self.assertFalse((fixture.audio / "n/m/Hlo_1F.mp3").exists())
            self.assertEqual(list(fixture.store.provenance()), ["n/m/Hlo_1.mp3"])
            self.assertEqual(fixture.store.candidate_ids("n/m/Hlo_1F.mp3"), [])
            # The male line keeps its clip and is the only line left.
            self.assertTrue((fixture.audio / "n/m/Hlo_1.mp3").is_file())
            self.assertEqual([r["id"] for r in fixture.records()[1:]], ["1"])

    def test_a_dry_run_unsplit_keeps_the_clip(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), pair(OWN))
            fixture.clip("n/m/Hlo_1F.mp3", "¡Fuera, forastera!")
            left = self.undo(fixture, ["1"], ["1"], dry_run=True)
            self.assertIsNotNone(left[0].dropped)
            self.assertTrue((fixture.audio / "n/m/Hlo_1F.mp3").is_file())
            self.assertIn("n/m/Hlo_1F.mp3", fixture.store.provenance())

    def test_a_twin_on_the_male_clip_leaves_nothing_to_drop(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), pair(MALE))
            fixture.clip("n/m/Hlo_1.mp3", "¡Fuera, forastero!")
            left = self.undo(fixture, ["1"], ["1"])
            self.assertEqual([(c.key, c.dropped) for c in left], [("n/m/Hlo_1F.mp3", None)])
            self.assertTrue((fixture.audio / "n/m/Hlo_1.mp3").is_file())

    def test_a_clip_another_twin_still_plays_stays(self) -> None:
        # Two male lines on one recording share one twin clip (the five
        # twins of n/f/bIdl_NF007): undoing one pair must not silence the other.
        records = [{"type": "Dialogue", "id": "Hello", "dialogue_type": "Voice"},
                   info("1", "¡Fuera, forastero!", "", 0, nxt="1F"),
                   info("1F", "¡Fuera, forastera!", "1", 1, sound=OWN, nxt="2"),
                   info("2", "¡Fuera, forastero!", "1F", 0, nxt="2F"),
                   info("2F", "¡Fuera, forastera!", "2", 1, sound=OWN)]
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Fixture(Path(temporary), records)
            fixture.clip("n/m/Hlo_1F.mp3", "¡Fuera, forastera!")
            left = self.undo(fixture, ["1", "2"], ["1"])
            self.assertEqual([(c.key, c.dropped, c.users) for c in left],
                             [("n/m/Hlo_1F.mp3", None, ["2F"])])
            self.assertTrue((fixture.audio / "n/m/Hlo_1F.mp3").is_file())


class ProgressTest(unittest.TestCase):
    def test_a_twin_clip_is_no_unmatched_file(self) -> None:
        english = {"n/m/hlo_1.mp3"}
        self.assertEqual(voice_progress.unmatched_paths(
            english, {"n/m/hlo_1.mp3", "n/m/hlo_1f.mp3", "n/m/hlo_9.mp3"}), {"n/m/hlo_9.mp3"})


if __name__ == "__main__":
    unittest.main()
