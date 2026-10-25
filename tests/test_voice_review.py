"""The review queue: unheard and stale clips and the tools' no-speech marks,
suspects first (plan/261023-0940/D6, D12)."""
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tools.voice.ui import catalog, server, store


def line(path: str, spanish: str) -> dict[str, Any]:
    return {"path": path, "key": path[:-4].lower(), "group": path.rsplit("/", 1)[0],
            "english": "English.", "spanish": spanish, "sources": []}


class ReviewCase(unittest.TestCase):
    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.files = [line("d/m/Hlo_DM001.mp3", "Hola."), line("d/m/Atk_DM001.mp3", "¡Muere!"),
                      line("a/f/Hlo_AF001.mp3", "Buenas."), line("a/f/Hlo_AF002.mp3", "Adiós."),
                      line("a/f/Hlo_AF003.mp3", "Sin clip.")]
        state = object.__new__(server.State)
        state.store = store.Store(root / "work", root / "voices.json", root / "provenance.json")
        state.tones_path = root / "tones.tsv"
        state.spanish_root = root / "es"
        state.vo_root = root / "vo"
        state.plugin_dirs = []
        state.audio_cache = mock.MagicMock()
        state.run_voice_progress = mock.MagicMock()
        state._catalog = catalog.Catalog(files=self.files, groups=[])
        state._by_path = {entry["path"]: entry for entry in self.files}
        state._by_folded = {path.casefold(): path for path in state._by_path}
        state._catalog_lock = mock.MagicMock()
        self.state = state
        self.clip("d/m/Hlo_DM001.mp3", "Hola.", "auto")
        self.clip("d/m/Atk_DM001.mp3", "¡Muere!", "auto")
        self.clip("a/f/Hlo_AF001.mp3", "Buenas.", "auto", suspect=["a 1.8 s pause"])
        self.clip("a/f/Hlo_AF002.mp3", "Adiós.", "approved")

    def clip(self, path: str, text: str, review: str, suspect: list[str] | None = None) -> None:
        file = self.state.spanish_root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"mp3")
        entry: dict[str, Any] = {"tool": "elevenlabs", "review": review, "text": text,
                                 "source_text": text}
        if suspect:
            entry["suspect"] = suspect
        self.state.store.set_provenance(path, entry)

    def queue(self) -> list[str]:
        return [item["path"] for item in self.state.review_queue()]


class ReviewTests(ReviewCase):

    def test_unheard_clips_queue_suspects_first_then_bank_and_tone(self) -> None:
        self.assertEqual(self.queue(), ["a/f/Hlo_AF001.mp3", "d/m/Hlo_DM001.mp3",
                                        "d/m/Atk_DM001.mp3"])

    def test_approving_takes_a_clip_off_the_queue(self) -> None:
        self.state.approve("d/m/Hlo_DM001.mp3")
        self.assertNotIn("d/m/Hlo_DM001.mp3", self.queue())
        self.assertEqual(self.state.store.provenance_for("d/m/Hlo_DM001.mp3")["review"],
                         "approved")

    def test_a_stale_clip_queues_until_approved_and_again_when_the_text_moves(self) -> None:
        self.files[3]["spanish"] = "Hasta luego."
        self.assertIn("a/f/Hlo_AF002.mp3", self.queue())
        self.state.approve("a/f/Hlo_AF002.mp3")
        self.assertNotIn("a/f/Hlo_AF002.mp3", self.queue())
        self.assertEqual(self.state.store.provenance_for("a/f/Hlo_AF002.mp3")["source_text"],
                         "Hasta luego.")
        self.files[3]["spanish"] = "Nos vemos."
        self.assertIn("a/f/Hlo_AF002.mp3", self.queue())

    def test_the_bank_view_tells_an_unheard_clip_from_a_heard_one(self) -> None:
        def review(path: str) -> object:
            return self.state.file_json(self.state.entry(path), with_duration=False)["review"]
        self.assertEqual(review("d/m/Hlo_DM001.mp3"), "auto")
        self.assertEqual(review("a/f/Hlo_AF002.mp3"), "approved")
        self.assertIsNone(review("a/f/Hlo_AF003.mp3"))

    def test_a_line_without_a_clip_cannot_be_approved(self) -> None:
        with self.assertRaises(server.ApiError):
            self.state.approve("a/f/Hlo_AF003.mp3")

    def test_a_tools_mark_queues_until_the_owner_keeps_it(self) -> None:
        self.state.store.mark_skip("a/f/Hlo_AF003.mp3", "grunt", self.state.spanish_root,
                                   review="auto")
        self.state.store.mark_skip("d/m/Hlo_DM002.mp3", "grunt", self.state.spanish_root)
        item = next(item for item in self.state.review_queue()
                    if item["path"] == "a/f/Hlo_AF003.mp3")
        self.assertEqual((item["kind"], item["reason"]), ("mark", "grunt"))
        self.state.approve("a/f/Hlo_AF003.mp3")
        self.assertNotIn("a/f/Hlo_AF003.mp3", self.queue())
        self.assertEqual(self.state.store.provenance_for("a/f/Hlo_AF003.mp3")["review"],
                         "approved")
        self.assertTrue(self.state.store.is_skipped("a/f/Hlo_AF003.mp3"))

    def test_the_owners_own_mark_neither_queues_nor_takes_approval(self) -> None:
        self.state.clip_to_no_speech("d/m/Atk_DM001.mp3", "grunt")
        self.assertNotIn("d/m/Atk_DM001.mp3", self.queue())
        with self.assertRaises(server.ApiError):
            self.state.approve("d/m/Atk_DM001.mp3")

    def test_turning_a_mark_down_publishes_an_unheard_take(self) -> None:
        self.state.store.mark_skip("a/f/Hlo_AF003.mp3", "grunt", self.state.spanish_root,
                                   review="auto")
        self.state.generate = mock.MagicMock(return_value={"candidate": "C1"})
        self.state.promote = mock.MagicMock(return_value={})
        self.state.voice_mark("a/f/Hlo_AF003.mp3")
        self.assertFalse(self.state.store.is_skipped("a/f/Hlo_AF003.mp3"))
        self.state.promote.assert_called_once_with("a/f/Hlo_AF003.mp3", "C1", review="auto")

    def test_a_failed_take_keeps_the_mark(self) -> None:
        self.state.store.mark_skip("a/f/Hlo_AF003.mp3", "grunt", self.state.spanish_root,
                                   review="auto")
        self.state.generate = mock.MagicMock(side_effect=server.ApiError("no text"))
        with self.assertRaises(server.ApiError):
            self.state.voice_mark("a/f/Hlo_AF003.mp3")
        self.assertEqual(self.state.store.provenance_for("a/f/Hlo_AF003.mp3")["review"],
                         "auto")

    def test_only_a_tools_mark_can_be_turned_down(self) -> None:
        self.state.store.mark_skip("a/f/Hlo_AF003.mp3", "grunt", self.state.spanish_root)
        with self.assertRaises(server.ApiError):
            self.state.voice_mark("a/f/Hlo_AF003.mp3")

    def test_no_speech_replaces_the_clip_with_a_mark(self) -> None:
        self.state.clip_to_no_speech("d/m/Atk_DM001.mp3", "grunt")
        self.assertFalse((self.state.spanish_root / "d/m/Atk_DM001.mp3").exists())
        self.assertEqual(self.state.store.skip_reason("d/m/Atk_DM001.mp3"), "grunt")
        self.assertNotIn("d/m/Atk_DM001.mp3", self.queue())


class HistoryTests(ReviewCase):
    """The owner's latest decisions list newest first, and reopen to change."""

    def history(self) -> list[tuple[str, str]]:
        return [(item["path"], item["kind"]) for item in self.state.review_history()]

    def decide(self) -> None:
        stamps = iter(f"2026-10-25T00:00:0{n}Z" for n in range(10))
        with mock.patch.object(store, "now_stamp", side_effect=lambda: next(stamps)):
            self.state.approve("d/m/Hlo_DM001.mp3")
            self.state.clip_to_no_speech("d/m/Atk_DM001.mp3", "grunt")
            self.state.approve("a/f/Hlo_AF001.mp3")

    def test_each_kind_of_decision_lists_newest_first(self) -> None:
        self.decide()
        self.assertEqual(self.history(), [("a/f/Hlo_AF001.mp3", "clip"),
                                          ("d/m/Atk_DM001.mp3", "mark"),
                                          ("d/m/Hlo_DM001.mp3", "clip")])
        self.assertEqual(len(self.state.review_history(limit=2)), 2)

    def test_a_take_picked_by_ear_is_a_decision_and_an_unheard_one_is_not(self) -> None:
        self.state.store.candidate_files = mock.MagicMock(return_value=(
            None, self.state.spanish_root / "d/m/Hlo_DM001.mp3", Path("missing.json")))
        self.state.store.promote = mock.MagicMock()
        self.state.promote("d/m/Hlo_DM001.mp3", "C1", review="auto")
        self.assertEqual(self.history(), [])
        self.state.promote("d/m/Hlo_DM001.mp3", "C2")
        self.assertEqual(self.history(), [("d/m/Hlo_DM001.mp3", "clip")])

    def test_reopening_queues_a_decision_again_and_takes_it_off_the_list(self) -> None:
        self.decide()
        self.state.reopen("d/m/Hlo_DM001.mp3")
        self.state.reopen("d/m/Atk_DM001.mp3")
        self.assertIn("d/m/Hlo_DM001.mp3", self.queue())
        self.assertIn("d/m/Atk_DM001.mp3", self.queue())
        self.assertEqual(self.history(), [("a/f/Hlo_AF001.mp3", "clip")])
        # a reopened mark is the tools' again, so the owner can voice it
        self.state.approve("d/m/Atk_DM001.mp3")
        with self.assertRaises(server.ApiError):
            self.state.reopen("a/f/Hlo_AF002.mp3")  # approved before stamps existed

    def test_the_bank_view_dates_each_line_by_its_latest_change(self) -> None:
        self.decide()
        def updated(path: str) -> object:
            return self.state.file_json(self.state.entry(path), with_duration=False)["updated"]
        self.assertEqual(updated("d/m/Hlo_DM001.mp3"), "2026-10-25T00:00:00Z")
        self.assertIsNone(updated("a/f/Hlo_AF003.mp3"))


if __name__ == "__main__":
    unittest.main()
