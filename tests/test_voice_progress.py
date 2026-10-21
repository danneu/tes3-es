"""Behavioral coverage for README voice progress generation."""

import os
from pathlib import Path
import tempfile
import unittest

from tools.voice import voice_progress

ROOT = Path(__file__).resolve().parents[1]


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
            line = voice_progress.progress_line("images/progress.svg")

            self.assertTrue(voice_progress.update_readme(readme, line))
            self.assertFalse(voice_progress.update_readme(readme, line))
            self.assertEqual(
                readme.read_text(encoding="utf-8"),
                f"before\n{voice_progress.START}\n{line}\n{voice_progress.END}\nafter\n",
            )

    def test_the_current_readme_round_trips_byte_for_byte(self) -> None:
        # Regression: the rewrite dropped the blank line inside the block,
        # so every `just voice-ui` promote changed README.md. The image path
        # is the one `main` computes for the root layer.
        from tools.layout import tree
        layout = tree()
        readme = ROOT / "README.md"
        svg = layout.place(layout.layer(None).id, "voice-progress")
        image = Path(os.path.relpath(svg.resolve(), readme.parent)).as_posix()
        text = readme.read_text(encoding="utf-8")
        self.assertEqual(voice_progress.splice(text, voice_progress.progress_line(image)), text)

    def test_a_new_image_keeps_the_blank_lines_around_it(self) -> None:
        start, end = voice_progress.START, voice_progress.END
        for lead, trail in (("\n\n", "\n"), ("\n", "\n\n"), ("\n\n", "\n\n"), ("\n", "\n")):
            text = f"head\n\n{start}{lead}old{trail}{end}\n\ntail\n"
            self.assertEqual(voice_progress.splice(text, "new"),
                             f"head\n\n{start}{lead}new{trail}{end}\n\ntail\n", (lead, trail))
        self.assertEqual(voice_progress.splice(f"{start}{end}", "new"), f"{start}\nnew\n{end}")

    def test_missing_markers_are_refused(self) -> None:
        with self.assertRaises(ValueError):
            voice_progress.splice(f"{voice_progress.END}\n{voice_progress.START}", "new")

    def test_svg_contains_proportional_fill_and_label(self) -> None:
        svg = voice_progress.progress_svg(1, 4)

        self.assertIn('width="160.00"', svg)
        self.assertIn("1 / 4 (25.00%)", svg)


if __name__ == "__main__":
    unittest.main()
