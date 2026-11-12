"""The review queue: lines with unheard takes, stale clips and the tools'
no-speech marks, suspects first (TOOL-0528, plan/261023-0940/D6, D12)."""
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import test_voice_twins
from tools.voice import tones
from tools.voice.ui import catalog, server, store

PROMOTED = "2026-01-10T00:00:00Z"
BEFORE = "2026-01-05T00:00:00Z"
AFTER = "2026-01-15T00:00:00Z"


def line(path: str, spanish: str) -> dict[str, Any]:
    return {"path": path, "key": path[:-4].lower(), "group": path.rsplit("/", 1)[0],
            "english": "English.", "spanish": spanish, "sources": []}


class ReviewCase(unittest.TestCase):
    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.files = [line("d/m/Hlo_DM001.mp3", "Hola."), line("d/m/Atk_DM001.mp3", "¡Muere!"),
                      line("a/f/Hlo_AF001.mp3", "Buenas."), line("a/f/Hlo_AF002.mp3", "Adiós."),
                      line("a/f/Hlo_AF003.mp3", "Sin clip.")]
        state = test_voice_twins.bare_state()
        self.bundle = test_voice_twins.bundle(root)
        state.bundles = {"core": self.bundle}
        state.vo_root = root / "vo"
        state.run_voice_progress = mock.MagicMock()
        state._catalog = catalog.Catalog(files=self.files, groups=[])
        state._by_path = {entry["path"]: entry for entry in self.files}
        state._by_folded = {path.casefold(): path for path in state._by_path}
        state._catalog_lock = mock.MagicMock()
        self.state = state
        # Every line but AF003 has a clip the owner picked; DM001, AF001 and
        # AF003 have a take since.
        for entry in self.files[:4]:
            self.clip(entry["path"], entry["spanish"])
        self.hlo = self.take("d/m/Hlo_DM001.mp3", AFTER)
        self.atk = self.take("d/m/Atk_DM001.mp3", BEFORE)
        self.af1 = self.take("a/f/Hlo_AF001.mp3", AFTER, suspect=["a 1.8 s pause"])
        self.af3 = self.take("a/f/Hlo_AF003.mp3", BEFORE)

    def clip(self, path: str, text: str) -> None:
        file = self.bundle.spanish_root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"mp3")
        self.bundle.store.set_provenance(path, {
            "tool": "elevenlabs", "review": "approved", "text": text, "source_text": text,
            "promoted": PROMOTED})

    def take(self, path: str, created: str, suspect: list[str] | None = None,
             whole: bool = True, into: server.Bundle | None = None) -> str:
        """A candidate as State.generate leaves it, in core's store unless
        `into`; `whole` False is one a kill cut off before its normalized
        audio."""
        layer = into or self.bundle
        candidate = store.uuid7()
        meta: dict[str, Any] = {"tool": "elevenlabs", "text": "x", "created": created,
                                "candidate": candidate}
        if whole:
            meta["duration"] = 1.0
        if suspect:
            meta["suspect"] = suspect
        layer.store.write_candidate(path, candidate, b"raw", meta)
        if whole:
            layer.store.candidate_files(path, candidate)[1].write_bytes(b"take")
        return candidate

    def queue(self) -> list[str]:
        return [item["path"] for item in self.state.review_queue()]


class ReviewTests(ReviewCase):

    def test_unheard_takes_queue_their_lines_suspects_first(self) -> None:
        # Atk_DM001's take predates its clip: the owner passed it over.
        self.assertEqual(self.queue(), ["a/f/Hlo_AF001.mp3", "a/f/Hlo_AF003.mp3",
                                        "d/m/Hlo_DM001.mp3"])
        first = self.state.review_queue()[0]
        self.assertEqual((first["kind"], first["has_spanish"], first["unheard"], first["suspect"]),
                         ("clip", True, 1, ["a 1.8 s pause"]))

    def test_a_mod_layers_lines_come_after_cores_in_each_bank(self) -> None:
        # A core publish starts the mods' rebuild, which a mod card waits
        # on; the bank's core lines come first and give it time. Suspects
        # still lead, and each bank keeps its place.
        mod = test_voice_twins.bundle(Path(self.enterContext(tempfile.TemporaryDirectory())),
                                      layer="pfp", mod=True)
        self.state.bundles["pfp"] = mod
        for path, suspect in (("a/f/Hlo_AF000.mp3", ["a clipped end"]),
                              ("d/m/Hlo_DM000.mp3", None)):
            entry = {**line(path, "Del mod."), "layer": "pfp"}
            self.files.append(entry)
            self.state._by_path[path] = entry
            self.state._by_folded[path.casefold()] = path
            self.take(path, AFTER, suspect=suspect, into=mod)
        self.assertEqual(self.queue(), ["a/f/Hlo_AF001.mp3", "a/f/Hlo_AF000.mp3",
                                        "a/f/Hlo_AF003.mp3", "d/m/Hlo_DM001.mp3",
                                        "d/m/Hlo_DM000.mp3"])

    def test_a_take_cut_off_by_a_kill_queues_nothing(self) -> None:
        self.take("a/f/Hlo_AF002.mp3", AFTER, whole=False)
        self.assertNotIn("a/f/Hlo_AF002.mp3", self.queue())

    def test_using_a_take_publishes_it_heard_and_ends_the_wait(self) -> None:
        self.take("a/f/Hlo_AF003.mp3", BEFORE)
        self.state.promote("a/f/Hlo_AF003.mp3", self.af3)
        self.assertEqual((self.bundle.spanish_root / "a/f/Hlo_AF003.mp3").read_bytes(), b"take")
        made = self.bundle.store.provenance_for("a/f/Hlo_AF003.mp3") or {}
        self.assertEqual((made["review"], made["reviewed"]), ("approved", made["promoted"]))
        # The other take is older than the owner's pick, so it is passed over.
        self.assertNotIn("a/f/Hlo_AF003.mp3", self.queue())

    def test_no_take_replaces_an_actors_recording(self) -> None:
        # TOOL-0618: a person's work goes only on purpose, by a drop first.
        path = "a/f/Hlo_AF003.mp3"
        file = self.bundle.spanish_root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"actor")
        self.bundle.store.set_provenance(path, {
            "tool": "actor", "review": "approved", "text": "Sin clip.",
            "source_text": "Sin clip."})
        with self.assertRaises(server.ApiError) as refused:
            self.state.promote(path, self.af3)
        self.assertIn("voice-drop", str(refused.exception))
        # Nor does a no-speech mark, one key on the review card.
        with self.assertRaises(server.ApiError):
            self.state.clip_to_no_speech(path, "grunt")
        self.assertEqual(file.read_bytes(), b"actor")
        self.assertEqual((self.bundle.store.provenance_for(path) or {})["tool"], "actor")
        # It was made with no voice, so the bank does not call it a mismatch.
        self.assertFalse(self.state.file_json(self.state.entry(path))["voice_mismatch"])

    def test_installing_a_recording_publishes_it_as_the_actors(self) -> None:
        path = "a/f/Hlo_AF003.mp3"
        recording = self.bundle.spanish_root.parent / "take.wav"
        recording.write_bytes(b"wav")

        def normalize(source: Path, destination: Path, target: float) -> None:
            destination.write_bytes(b"clip at %.1f" % target)

        self.state.english_audio = mock.MagicMock(return_value=("en", recording))
        with mock.patch.object(server.audio, "normalize", normalize), \
                mock.patch.object(server.audio, "probe_duration", return_value=2.5), \
                mock.patch.object(self.bundle.audio_cache, "loudness", return_value=-20.0):
            shown = self.state.install_recording(path, recording)
        self.assertEqual((self.bundle.spanish_root / path).read_bytes(), b"clip at -20.0")
        made = self.bundle.store.provenance_for(path) or {}
        self.assertEqual((made["tool"], made["review"], made["text"], made["source_text"],
                          made["duration"], made["loudness_target"]),
                         ("actor", "approved", "Sin clip.", "Sin clip.", 2.5, -20.0))
        self.assertTrue(shown["actor"])
        # The takes made before it wait no longer: the recording is the owner's pick.
        self.assertNotIn(path, self.queue())

    def test_a_missing_recording_changes_nothing(self) -> None:
        path = "a/f/Hlo_AF003.mp3"
        with self.assertRaises(server.ApiError):
            self.state.install_recording(path, self.bundle.spanish_root / "none.wav")
        self.assertIsNone(self.bundle.store.provenance_for(path))

    def test_a_take_after_the_owners_last_decision_queues_the_line_again(self) -> None:
        self.state.promote("a/f/Hlo_AF003.mp3", self.af3)
        self.take("a/f/Hlo_AF003.mp3", "2999-01-01T00:00:00Z")
        self.assertIn("a/f/Hlo_AF003.mp3", self.queue())

    def test_keeping_the_clip_passes_over_the_takes_since(self) -> None:
        self.state.keep("d/m/Hlo_DM001.mp3")
        self.assertNotIn("d/m/Hlo_DM001.mp3", self.queue())
        self.assertEqual((self.bundle.spanish_root / "d/m/Hlo_DM001.mp3").read_bytes(), b"mp3")

    def test_a_line_without_a_clip_cannot_be_kept(self) -> None:
        with self.assertRaises(server.ApiError):
            self.state.keep("a/f/Hlo_AF003.mp3")

    def test_the_bank_view_flags_each_unheard_take(self) -> None:
        def unheard(path: str) -> list[bool]:
            entry = self.state.file_json(self.state.entry(path), with_duration=False)
            return [candidate["unheard"] for candidate in entry["candidates"]]
        self.assertEqual(unheard("d/m/Hlo_DM001.mp3"), [True])
        self.assertEqual(unheard("d/m/Atk_DM001.mp3"), [False])

    def test_a_stale_clip_queues_until_kept_and_again_when_the_text_moves(self) -> None:
        self.files[3]["spanish"] = "Hasta luego."
        self.assertIn("a/f/Hlo_AF002.mp3", self.queue())
        self.state.keep("a/f/Hlo_AF002.mp3")
        self.assertNotIn("a/f/Hlo_AF002.mp3", self.queue())
        self.assertEqual(self.bundle.store.provenance_for("a/f/Hlo_AF002.mp3")["source_text"],
                         "Hasta luego.")
        self.files[3]["spanish"] = "Nos vemos."
        self.assertIn("a/f/Hlo_AF002.mp3", self.queue())

    def test_a_tools_mark_queues_until_the_owner_keeps_it(self) -> None:
        self.files.append(line("d/m/Hit_DM001.mp3", "¡Ay!"))
        self.state._by_path["d/m/Hit_DM001.mp3"] = self.files[-1]
        self.state._by_folded["d/m/hit_dm001.mp3"] = "d/m/Hit_DM001.mp3"
        self.bundle.store.mark_skip("d/m/Hit_DM001.mp3", "grunt",
                                   self.bundle.spanish_root / "d/m/Hit_DM001.mp3", review="auto")
        item = next(item for item in self.state.review_queue()
                    if item["path"] == "d/m/Hit_DM001.mp3")
        self.assertEqual((item["kind"], item["reason"]), ("mark", "grunt"))
        self.state.keep("d/m/Hit_DM001.mp3")
        self.assertNotIn("d/m/Hit_DM001.mp3", self.queue())
        self.assertEqual(self.bundle.store.provenance_for("d/m/Hit_DM001.mp3")["review"],
                         "approved")
        self.assertTrue(self.bundle.store.is_skipped("d/m/Hit_DM001.mp3"))

    def test_the_owners_own_mark_neither_queues_nor_takes_a_keep(self) -> None:
        # The take Hlo_DM001 waited on no longer counts once it is no speech.
        self.state.clip_to_no_speech("d/m/Hlo_DM001.mp3", "grunt")
        self.assertNotIn("d/m/Hlo_DM001.mp3", self.queue())
        with self.assertRaises(server.ApiError):
            self.state.keep("d/m/Hlo_DM001.mp3")

    def mark_af3(self) -> None:
        self.bundle.store.delete_candidate("a/f/Hlo_AF003.mp3", self.af3)
        self.bundle.store.mark_skip("a/f/Hlo_AF003.mp3", "grunt",
                                   self.bundle.spanish_root / "a/f/Hlo_AF003.mp3", review="auto")

    def test_turning_a_mark_down_makes_a_take_and_publishes_nothing(self) -> None:
        self.mark_af3()
        self.state.generate = mock.MagicMock(
            side_effect=lambda path: {"candidate": self.take(path, AFTER)})
        self.state.promote = mock.MagicMock()
        self.state.voice_mark("a/f/Hlo_AF003.mp3")
        self.assertFalse(self.bundle.store.is_skipped("a/f/Hlo_AF003.mp3"))
        self.state.promote.assert_not_called()
        self.assertFalse((self.bundle.spanish_root / "a/f/Hlo_AF003.mp3").exists())
        item = next(item for item in self.state.review_queue()
                    if item["path"] == "a/f/Hlo_AF003.mp3")
        self.assertEqual((item["kind"], item["has_spanish"], item["unheard"]), ("clip", False, 1))

    def test_a_failed_take_keeps_the_mark(self) -> None:
        self.mark_af3()
        self.state.generate = mock.MagicMock(side_effect=server.ApiError("no text"))
        with self.assertRaises(server.ApiError):
            self.state.voice_mark("a/f/Hlo_AF003.mp3")
        self.assertEqual(self.bundle.store.provenance_for("a/f/Hlo_AF003.mp3")["review"],
                         "auto")

    def test_only_a_tools_mark_can_be_turned_down(self) -> None:
        self.bundle.store.delete_candidate("a/f/Hlo_AF003.mp3", self.af3)
        self.bundle.store.mark_skip("a/f/Hlo_AF003.mp3", "grunt",
                                   self.bundle.spanish_root / "a/f/Hlo_AF003.mp3")
        with self.assertRaises(server.ApiError):
            self.state.voice_mark("a/f/Hlo_AF003.mp3")

    def test_no_speech_replaces_the_clip_with_a_mark(self) -> None:
        self.state.clip_to_no_speech("d/m/Atk_DM001.mp3", "grunt")
        self.assertFalse((self.bundle.spanish_root / "d/m/Atk_DM001.mp3").exists())
        self.assertEqual(self.bundle.store.skip_reason("d/m/Atk_DM001.mp3"), "grunt")
        self.assertNotIn("d/m/Atk_DM001.mp3", self.queue())

    def test_the_sidebar_counts_a_current_clip_of_each_line_to_voice(self) -> None:
        self.state._catalog.groups[:] = [{"key": key, "label": key, "kind": "bank"}
                                         for key in ("d/m", "a/f")]
        self.state.clip_to_no_speech("d/m/Atk_DM001.mp3", "grunt")
        self.files[3]["spanish"] = "Hasta luego."
        handler = object.__new__(server.Handler)
        handler.state = self.state
        progress = {group["key"]: (group["approved"], group["to_voice"])
                    for group in handler.groups_json(rebuild=False)}
        # A no-speech line is nothing to voice; a stale clip voices old text.
        self.assertEqual(progress, {"d/m": (1, 1), "a/f": (1, 3)})


class HistoryTests(ReviewCase):
    """The owner's latest decisions list newest first, and a mark reopens."""

    def history(self) -> list[tuple[str, str]]:
        return [(item["path"], item["kind"]) for item in self.state.review_history()]

    def decide(self) -> None:
        stamps = iter(f"2026-10-25T00:00:0{n}Z" for n in range(10))
        with mock.patch.object(store, "now_stamp", side_effect=lambda: next(stamps)):
            self.state.promote("d/m/Hlo_DM001.mp3", self.hlo)
            self.state.clip_to_no_speech("d/m/Atk_DM001.mp3", "grunt")
            self.state.keep("a/f/Hlo_AF001.mp3")

    def test_each_kind_of_decision_lists_newest_first(self) -> None:
        self.decide()
        self.assertEqual(self.history(), [("a/f/Hlo_AF001.mp3", "clip"),
                                          ("d/m/Atk_DM001.mp3", "mark"),
                                          ("d/m/Hlo_DM001.mp3", "clip")])
        self.assertEqual(len(self.state.review_history(limit=2)), 2)

    def test_a_clip_lists_the_tags_it_was_made_with(self) -> None:
        candidate = store.uuid7()
        self.bundle.store.write_candidate("a/f/Hlo_AF002.mp3", candidate, b"raw",
                                         {"tool": "elevenlabs", "text": "x", "duration": 1.0,
                                          "candidate": candidate, "direction": "gruff, slow"})
        self.bundle.store.candidate_files("a/f/Hlo_AF002.mp3", candidate)[1].write_bytes(b"take")
        self.decide()
        self.state.promote("a/f/Hlo_AF002.mp3", candidate)
        directions = {item["path"]: item["direction"] for item in self.state.review_history()}
        self.assertEqual(directions["a/f/Hlo_AF002.mp3"], "gruff,slow")
        self.assertEqual(directions["d/m/Hlo_DM001.mp3"], "")
        self.assertIsNone(directions["d/m/Atk_DM001.mp3"])

    def test_reopening_a_mark_queues_it_again_and_a_clip_stays_put(self) -> None:
        self.decide()
        self.state.reopen("d/m/Atk_DM001.mp3")
        self.assertIn("d/m/Atk_DM001.mp3", self.queue())
        self.assertEqual(self.history(), [("a/f/Hlo_AF001.mp3", "clip"),
                                          ("d/m/Hlo_DM001.mp3", "clip")])
        # a reopened mark is the tools' again, so the owner can keep or voice it
        self.state.keep("d/m/Atk_DM001.mp3")
        # a clip reopens on the review card alone (review.js#reopen)
        with self.assertRaises(server.ApiError):
            self.state.reopen("d/m/Hlo_DM001.mp3")
        self.assertNotIn("d/m/Hlo_DM001.mp3", self.queue())

    def test_the_bank_view_dates_each_line_by_its_latest_change(self) -> None:
        self.decide()
        def updated(path: str) -> object:
            return self.state.file_json(self.state.entry(path), with_duration=False)["updated"]
        self.assertEqual(updated("d/m/Hlo_DM001.mp3"), "2026-10-25T00:00:00Z")
        self.assertIsNone(updated("a/f/Hlo_AF003.mp3"))


class DirectionTests(ReviewCase):
    """The line's direction in voice-tones follows the promoted take, so a
    re-voice starts from the tags the owner picked, not the last ones
    generated."""

    def direction(self, path: str) -> str:
        return tones.read_overrides(self.bundle.tones_path).get(
            path.casefold(), tones.Override()).direction

    def tagged_take(self, path: str, direction: str | None) -> str:
        candidate = self.take(path, AFTER)
        if direction is not None:
            meta_path = self.bundle.store.candidate_files(path, candidate)[2]
            meta = store.read_json(meta_path, {})
            meta["direction"] = direction
            store.write_json(meta_path, meta)
        return candidate

    def test_a_promote_makes_the_takes_tags_the_lines(self) -> None:
        path = "a/f/Hlo_AF003.mp3"
        # A later take with other tags saved them; the owner promotes the first.
        tones.set_override(self.bundle.tones_path, path, direction="shouted")
        self.state.promote(path, self.tagged_take(path, "gruff, slow"))
        self.assertEqual(self.direction(path), "gruff,slow")

    def test_promoting_an_untagged_take_clears_the_lines_tags(self) -> None:
        path = "a/f/Hlo_AF003.mp3"
        tones.set_override(self.bundle.tones_path, path, direction="shouted")
        self.state.promote(path, self.af3)
        self.assertEqual(self.direction(path), "")
        self.assertNotIn(path.casefold(), tones.read_overrides(self.bundle.tones_path))

    def test_removing_a_clip_puts_its_tags_back_on_the_line(self) -> None:
        path = "a/f/Hlo_AF002.mp3"
        made = self.bundle.store.provenance_for(path) or {}
        self.bundle.store.set_provenance(path, {**made, "direction": "deadpan"})
        tones.set_override(self.bundle.tones_path, path, direction="shouted")
        self.state.remove_spanish(path)
        self.assertIsNone(self.bundle.store.provenance_for(path))
        self.assertEqual(self.direction(path), "deadpan")


class HintedTextTests(ReviewCase):
    """A promoted take's hints survive on the line: leading ones in its
    direction, the rest in its hinted text, carried onto reworded Spanish
    (TOOL-0605)."""

    PATH = "a/f/Hlo_AF003.mp3"  # its Spanish: "Sin clip."

    def row(self) -> tones.Override:
        return tones.read_overrides(self.bundle.tones_path).get(
            self.PATH.casefold(), tones.Override())

    def hinted_take(self, text: str) -> str:
        candidate = self.take(self.PATH, AFTER)
        meta_path = self.bundle.store.candidate_files(self.PATH, candidate)[2]
        meta = store.read_json(meta_path, {})
        store.write_json(meta_path, {**meta, "text": text, "source_text": "Sin clip.",
                                     "direction": "gruff"})
        return candidate

    def test_a_promote_keeps_the_takes_hints_and_a_plain_one_clears_them(self) -> None:
        self.state.promote(self.PATH, self.hinted_take("[deadpan] Sin [slow] clip."))
        self.assertEqual(self.row(), tones.Override("", "gruff,deadpan", "", "Sin [slow] clip."))
        self.state.promote(self.PATH, self.hinted_take("[deadpan] Sin clip."))
        self.assertEqual(self.row(), tones.Override("", "gruff,deadpan"))

    def test_removing_the_clip_writes_its_hinted_text_back(self) -> None:
        self.state.promote(self.PATH, self.hinted_take("Sin [slow] clip."))
        tones.set_override(self.bundle.tones_path, self.PATH, hinted="")
        self.state.remove_spanish(self.PATH)
        self.assertIsNone(self.bundle.store.provenance_for(self.PATH))
        self.assertEqual(self.row().hinted, "Sin [slow] clip.")

    def test_the_line_suggests_its_hints_on_the_current_spanish(self) -> None:
        entry = self.state._by_path[self.PATH]
        plain = self.state.file_json(entry, with_duration=False)
        self.assertEqual((plain["hinted_text"], plain["suggested_text"], plain["unplaced_hints"]),
                         (None, None, []))
        tones.set_override(self.bundle.tones_path, self.PATH, hinted="Sin [slow] clip.")
        same = self.state.file_json(entry, with_duration=False)
        self.assertEqual(same["suggested_text"], "Sin [slow] clip.")
        entry["spanish"] = "Todavía sin un clip."
        moved = self.state.file_json(entry, with_duration=False)
        self.assertEqual(moved["suggested_text"], "Todavía sin un [slow] clip.")
        entry["spanish"] = "Nada."
        lost = self.state.file_json(entry, with_duration=False)
        self.assertEqual((lost["suggested_text"], lost["unplaced_hints"]), ("Nada.", ["[slow]"]))


if __name__ == "__main__":
    unittest.main()
