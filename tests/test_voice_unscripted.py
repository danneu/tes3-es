"""The voice-unscripted table: clips no record plays get their text from it (TOOL-0598)."""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest import mock

from tools.checks import unscripted as check
from tools.voice import transcribe
from tools.voice import unscripted
from tools.voice.ui import catalog, eleven

PLAYED = "n/m/Hlo_1.mp3"
LOOSE = "Misc/A2-6_Azura_01.mp3"


def row(path: str = LOOSE, english: str = "Nerevar reborn.", spanish: str = "Nerevar renacido.",
        source: str = "owner", plays: str = "unused", note: str = "") -> unscripted.Row:
    return unscripted.Row(path, english, spanish, source, plays, note)


class Tree:
    """An English VO tree with a played clip and a loose one, a plugin whose
    line plays the first, and a table beside them."""

    def __init__(self, root: Path) -> None:
        self.vo = root / "vo"
        for path in (PLAYED, LOOSE):
            (self.vo / path).parent.mkdir(parents=True, exist_ok=True)
            (self.vo / path).write_bytes(b"mp3")
        self.plugin = root / "p"
        (self.plugin / "31_Dialogue").mkdir(parents=True)
        (self.plugin / "31_Dialogue" / "0001_Hello.json").write_text(json.dumps([
            {"type": "Dialogue", "id": "Hello"},
            {"type": "DialogueInfo", "id": "1", "speaker_id": "", "text": "¡Fuera!",
             "sound_path": "Vo\\n\\m\\Hlo_1.mp3"}]), encoding="utf-8")
        self.plugins = [("Morrowind", self.plugin)]
        self.table = root / "unscripted.tsv"


class TableTests(unittest.TestCase):
    def setUp(self) -> None:
        self.table = Path(self.enterContext(tempfile.TemporaryDirectory())) / "t.tsv"

    def test_rows_round_trip_sorted_by_path(self) -> None:
        rows = [row("b/x.mp3", note="a note"), row("A/y.mp3")]
        unscripted.write(self.table, rows)
        self.assertEqual(unscripted.read(self.table), [rows[1], rows[0]])
        self.assertTrue(self.table.read_text(encoding="utf-8").startswith(
            "path\tenglish\tspanish\tenglish_source\tplays\tnote\n"))

    def test_a_missing_table_has_no_rows(self) -> None:
        self.assertEqual(unscripted.read(self.table), [])

    def test_a_malformed_table_names_its_line(self) -> None:
        for text, where in (("path\tenglish\n", ":1:"),
                            ("\t".join(unscripted.HEADER) + "\n\na\tb\n", ":3:")):
            with self.subTest(text=text):
                self.table.write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, where):
                    unscripted.read(self.table)

    def test_a_field_with_a_tab_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            unscripted.write(self.table, [row(english="a\tb")])
        self.assertFalse(self.table.exists())

    def test_set_english_keeps_the_other_fields_or_adds_a_bare_row(self) -> None:
        kept = row(note="n")
        changed = unscripted.set_english([kept], LOOSE.lower(), "New.", "elevenlabs scribe_v1")
        self.assertEqual(changed, [row(english="New.", source="elevenlabs scribe_v1", note="n")])
        added = unscripted.set_english([kept], "Misc/z.mp3", "Z.", "owner")
        self.assertEqual(added[1], unscripted.Row("Misc/z.mp3", "Z.", "", "owner", ""))


class CatalogTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tree = Tree(Path(self.enterContext(tempfile.TemporaryDirectory())))

    def entries(self) -> dict[str, dict[str, object]]:
        built = catalog.build(self.tree.vo, [], self.tree.plugins, unscripted=self.tree.table)
        return {str(entry["path"]): entry for entry in built.files}

    def test_a_row_gives_a_clip_no_record_plays_its_text(self) -> None:
        unscripted.write(self.tree.table, [row()])
        entry = self.entries()[LOOSE]
        self.assertEqual((entry["english"], entry["spanish"]),
                         ("Nerevar reborn.", "Nerevar renacido."))
        self.assertEqual(entry["unscripted"], str(self.tree.table))
        self.assertEqual(entry["sources"], [])

    def test_a_row_for_a_played_clip_is_ignored_and_fails_the_check(self) -> None:
        unscripted.write(self.tree.table, [row(PLAYED)])
        entry = self.entries()[PLAYED]
        self.assertEqual((entry["spanish"], entry["unscripted"]), ("¡Fuera!", None))
        found = check.problems(unscripted.read(self.tree.table), self.tree.vo,
                               catalog.played_keys(self.tree.plugins))
        self.assertEqual(len(found), 1)
        self.assertIn("a record or Say line plays this clip", found[0])

    def test_an_edit_of_the_table_makes_the_cache_stale(self) -> None:
        cache = self.tree.table.parent / "work" / "catalog.json"
        unscripted.write(self.tree.table, [row()])

        def spanish() -> object:
            built = catalog.load(cache, self.tree.vo, [], self.tree.plugins,
                                 unscripted=self.tree.table)
            return built.by_path()[LOOSE]["spanish"]

        self.assertEqual(spanish(), "Nerevar renacido.")
        unscripted.write(self.tree.table, [row(spanish="Nerevar, renacido.")])
        later = time.time() + 10
        os.utime(self.tree.table, (later, later))
        self.assertTrue(catalog.is_stale(cache, [], self.tree.plugins,
                                         unscripted=self.tree.table))
        self.assertEqual(spanish(), "Nerevar, renacido.")


class CheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tree = Tree(Path(self.enterContext(tempfile.TemporaryDirectory())))

    def problems(self, rows: list[unscripted.Row], vo: Path | None = None) -> list[str]:
        return check.problems(rows, vo or self.tree.vo, catalog.played_keys(self.tree.plugins))

    def test_a_good_row_passes(self) -> None:
        self.assertEqual(self.problems([row()]), [])

    def test_each_bad_row_is_named(self) -> None:
        cases = {
            "no such file": [row("Misc/none.mp3")],
            "another row names the same clip": [row(), row()],
            "empty english, spanish, english_source, plays": [row(english="", spanish="",
                                                                  source="", plays="")],
        }
        for reason, rows in cases.items():
            with self.subTest(reason=reason):
                found = self.problems(rows)
                self.assertEqual(len(found), 1, found)
                self.assertIn(reason, found[0])

    def test_rows_without_the_english_tree_fail(self) -> None:
        found = check.problems([row()], None, set())
        self.assertEqual(len(found), 1)
        self.assertIn("MW_DATA is not set", found[0])
        self.assertEqual(check.problems([], None, set()), [])

    def test_a_clip_no_record_plays_needs_a_clip_row_or_mark(self) -> None:
        # The played clip needs nothing; the loose one is named until a
        # Spanish clip, a row or a no-speech mark accounts for it, by its
        # join key, so case and extension do not matter.
        english = catalog.english_files(self.tree.vo)
        played = catalog.played_keys(self.tree.plugins)
        found = check.unaccounted(english, played, set())
        self.assertEqual(len(found), 1)
        self.assertIn(f"{LOOSE}\n  no record plays it", found[0])
        self.assertEqual(check.unaccounted(english, played, {catalog.join_key(LOOSE.upper())}),
                         [])


class TranscribeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tree = Tree(Path(self.enterContext(tempfile.TemporaryDirectory())))
        self.client = mock.create_autospec(eleven.ElevenClient, instance=True)
        self.client.speech_to_text.return_value = "Nerevar reborn, incarnate."

    def run_on(self, path: str) -> unscripted.Row:
        return transcribe.transcribe(self.tree.table, self.tree.vo, path,
                                     catalog.played_keys(self.tree.plugins), self.client)

    def test_a_new_clip_gets_a_row_with_its_english(self) -> None:
        self.run_on(LOOSE)
        self.client.speech_to_text.assert_called_once_with("A2-6_Azura_01.mp3", b"mp3")
        self.assertEqual(unscripted.read(self.tree.table), [unscripted.Row(
            LOOSE, "Nerevar reborn, incarnate.", "", "elevenlabs scribe_v1", "")])

    def test_a_known_clip_keeps_its_other_columns(self) -> None:
        unscripted.write(self.tree.table, [row(note="kept")])
        self.run_on(LOOSE)
        self.assertEqual(unscripted.read(self.tree.table), [row(
            english="Nerevar reborn, incarnate.", source="elevenlabs scribe_v1", note="kept")])

    def test_a_played_clip_is_refused_before_any_call(self) -> None:
        with self.assertRaisesRegex(transcribe.Refused, "plays this clip"):
            self.run_on(PLAYED)
        self.client.speech_to_text.assert_not_called()
        self.assertFalse(self.tree.table.exists())


class SpeechToTextTests(unittest.TestCase):
    def test_the_request_is_scribe_on_english_without_audio_events(self) -> None:
        client = eleven.ElevenClient("key")
        sent = mock.MagicMock(return_value=(b'{"text": " Hello. "}', "application/json"))
        with mock.patch.object(client, "_send", sent):
            self.assertEqual(client.speech_to_text("x.mp3", b"AUDIO"), "Hello.")
        method, path, body, content_type = sent.call_args.args
        self.assertEqual((method, path), ("POST", "/v1/speech-to-text"))
        self.assertTrue(content_type.startswith("multipart/form-data; boundary="))
        for part in (b'name="model_id"\r\n\r\nscribe_v1', b'name="language_code"\r\n\r\nen',
                     b'name="tag_audio_events"\r\n\r\nfalse',
                     b'name="file"; filename="x.mp3"\r\nContent-Type: audio/mpeg\r\n\r\nAUDIO'):
            self.assertIn(part, body)


if __name__ == "__main__":
    unittest.main()
