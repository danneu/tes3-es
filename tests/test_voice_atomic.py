"""A clip publish or plugin rewrite that fails midway leaves the old file
whole (plan/261023-0940/D14)."""
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from tools.voice import clips
from tools.voice.ui import store


class AtomicWriteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_a_failed_clip_publish_keeps_the_old_clip(self) -> None:
        voices = store.Store(self.root / "work")
        path = "d/m/Hlo_DM001.mp3"
        candidate = store.uuid7()
        voices.write_candidate(path, candidate, b"raw", {})
        voices.candidate_files(path, candidate)[1].write_bytes(b"new take")
        old = self.root / "es" / path
        old.parent.mkdir(parents=True)
        old.write_bytes(b"old take")

        def half(source: Any, target: Any) -> None:
            target.write(source.read(3))
            raise OSError("disk full")

        with mock.patch.object(store.shutil, "copyfileobj", side_effect=half):
            with self.assertRaises(OSError):
                voices.promote(path, candidate, self.root / "es" / path)
        self.assertEqual(old.read_bytes(), b"old take")
        self.assertEqual(sorted(item.name for item in old.parent.iterdir()), ["Hlo_DM001.mp3"])
        voices.promote(path, candidate, self.root / "es" / path)
        self.assertEqual(old.read_bytes(), b"new take")

    def test_a_failed_plugin_rewrite_keeps_the_old_file(self) -> None:
        plugin = self.root / "0001_Hello.json"
        clips.write_records(plugin, [{"id": "1", "sound_path": "Vo\\n\\m\\Hlo_1.mp3"}])
        before = plugin.read_text(encoding="utf-8")

        def half(records: Any, stream: Any, **options: Any) -> None:
            stream.write('[{"id": ')
            raise OSError("killed")

        with mock.patch.object(clips.json, "dump", side_effect=half):
            with self.assertRaises(OSError):
                clips.write_records(plugin, [{"id": "1", "sound_path": "Vo\\n\\m\\Hlo_1F.mp3"}])
        self.assertEqual(plugin.read_text(encoding="utf-8"), before)
        self.assertEqual(json.loads(before)[0]["sound_path"], "Vo\\n\\m\\Hlo_1.mp3")
        self.assertEqual([item.name for item in self.root.iterdir()], ["0001_Hello.json"])


if __name__ == "__main__":
    unittest.main()
