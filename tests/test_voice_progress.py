"""Behavioral coverage for README voice progress generation."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import voice_progress


class VoiceProgressTests(unittest.TestCase):
    def test_counts_matching_audio_paths_case_insensitively(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            english = root / "english"
            spanish = root / "spanish"
            (english / "Misc").mkdir(parents=True)
            (spanish / "misc").mkdir(parents=True)
            (english / "Misc" / "Line.MP3").touch()
            (english / "Misc" / "Other.wav").touch()
            (spanish / "misc" / "line.mp3").touch()

            self.assertEqual(
                voice_progress.audio_paths(english) & voice_progress.audio_paths(spanish),
                {"misc/line.mp3"},
            )

    def test_updates_only_the_marked_block(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            readme = Path(directory) / "README.md"
            readme.write_text(
                f"before\n{voice_progress.START}\nold\n{voice_progress.END}\nafter\n",
                encoding="utf-8",
            )
            block = voice_progress.progress_block("docs/voice-progress.svg")

            self.assertTrue(voice_progress.update_readme(readme, block))
            self.assertFalse(voice_progress.update_readme(readme, block))
            self.assertEqual(
                readme.read_text(encoding="utf-8"),
                f"before\n{block}\nafter\n",
            )

    def test_svg_contains_proportional_fill_and_label(self) -> None:
        svg = voice_progress.progress_svg(1, 4)

        self.assertIn('width="160.00"', svg)
        self.assertIn("1 / 4 (25.00%)", svg)


if __name__ == "__main__":
    unittest.main()
