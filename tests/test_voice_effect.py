"""A character's `effect`: each take of a line that speaks with
it goes through it, and `just voice-effect` remakes older takes from their
raw files (tools/voice/effect.py). The API and the audio tools are stubbed,
as in test_voice_baseline, except the one real ffmpeg run."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

import test_voice_baseline
from tools.voice import baseline, effect
from tools.voice.ui import audio, catalog, store

ECHO: dict[str, Any] = {"layers": [[0, 1.0], [-5, 0.3]], "echoes": [[23.2, 0.15]],
                        "bands": [[800, 2, -7]], "high_shelf": [7000, 6]}


class VoiceEffectTests(unittest.TestCase):
    """On test_voice_baseline's vampire fixture: d/f/Atk_DF001 is d/f's own
    line, and v/CrAtk_vDF001 borrows d/f's voice."""

    setUp = test_voice_baseline.VampireFillTests.setUp
    use = test_voice_baseline.VampireFillTests.use

    def character(self, group: str) -> int:
        return baseline.character_id(self.state, group)

    def give_effect(self, given: dict[str, Any] | None) -> None:
        self.bundle.store.set_group_voice("d/f", {"voice_id": "DF", "voice_name": "Dunmer",
                                            "effect": given or {}})

    def test_a_take_goes_through_its_voices_effect_after_the_vampire_one(self) -> None:
        self.give_effect(ECHO)
        own = self.state.generate("d/f/Atk_DF001.mp3")
        self.assertEqual([call.kwargs for call in self.vampirize.call_args_list], [ECHO])
        self.assertEqual(own["effect"], ECHO)
        self.vampirize.reset_mock()
        borrowed = self.state.generate("v/CrAtk_vDF001.mp3")
        self.assertEqual([call.kwargs for call in self.vampirize.call_args_list],
                         [catalog.BORROWED_EFFECT, ECHO])
        self.assertEqual(borrowed["effect"], ECHO)

    def test_a_save_without_an_effect_keeps_it(self) -> None:
        self.give_effect(ECHO)
        saved = self.bundle.store.set_group_voice("d/f", {"voice_id": "DF2"})
        self.assertEqual(saved["effect"], ECHO)

    def test_the_remake_brings_old_takes_and_the_promoted_clip_to_the_effect(self) -> None:
        path = "d/f/Atk_DF001.mp3"
        first = self.state.generate(path)
        second = self.state.generate(path)
        self.state.promote(path, first["candidate"])
        self.bundle.store.set_provenance(path, {**(self.bundle.store.provenance_for(path) or {}),
                                                "review": store.REVIEW_APPROVED})
        self.vampirize.assert_not_called()
        self.give_effect(ECHO)
        done = effect.remake(self.state, self.character("d/f"))
        self.assertEqual(sorted(done.takes), sorted(f"{path} {take['candidate']}"
                                                    for take in (first, second)))
        self.assertEqual((done.clips, done.missing), ([path], []))
        self.assertEqual([take["effect"] for take in self.bundle.store.candidates(path)],
                         [ECHO, ECHO])
        made = self.bundle.store.provenance_for(path) or {}
        self.assertEqual((made["effect"], made["candidate"], made["review"]),
                         (ECHO, first["candidate"], store.REVIEW_APPROVED))
        self.assertEqual(self.bundle.clip_path(path).read_bytes(), b"vampire mp3")
        # The takes match the effect now, so a second run does no work.
        self.vampirize.reset_mock()
        self.assertEqual(effect.remake(self.state, self.character("d/f")).takes, [])
        self.vampirize.assert_not_called()

    def test_the_remake_leaves_a_take_another_voice_made(self) -> None:
        path = "d/f/Atk_DF001.mp3"
        self.state.set_line_character(path, str(self.character("n/m")))
        self.state.generate(path)
        self.state.set_line_character(path, "")
        self.give_effect(ECHO)
        self.assertEqual(effect.remake(self.state, self.character("d/f")).takes, [])

    def test_the_remake_takes_a_take_made_in_a_tone_the_line_left(self) -> None:
        # An attack line speaks aggressive, with d/f's aggressive voice; once
        # the line is neutral, that take is still the character's.
        path = "d/f/Atk_DF001.mp3"
        self.bundle.store.set_group_voice("d/f", {"voice_id": "DF", "voice_name": "Dunmer",
                                                  "tones": {"aggressive": {"voice_id": "DFA"}}})
        take = self.state.generate(path)
        self.assertEqual(take["voice_id"], "DFA")
        self.state.set_tone(path, "neutral")
        self.give_effect(ECHO)
        self.assertEqual(effect.remake(self.state, self.character("d/f")).takes,
                         [f"{path} {take['candidate']}"])

    def test_a_take_with_no_raw_file_is_reported_and_kept(self) -> None:
        path = "d/f/Atk_DF001.mp3"
        take = self.state.generate(path)
        raw, normalized, _meta = self.bundle.store.candidate_files(path, take["candidate"])
        raw.unlink()
        self.give_effect(ECHO)
        done = effect.remake(self.state, self.character("d/f"))
        self.assertEqual((done.takes, done.missing), ([], [f"{path} {take['candidate']}"]))
        self.assertEqual(normalized.read_bytes(), b"mp3")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg")
class ApplyEffectTests(unittest.TestCase):
    def test_the_echo_tail_is_all_the_effect_adds_and_the_rate_stays(self) -> None:
        work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        tone, effected = work / "tone.wav", work / "effect.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                        "sine=frequency=220:sample_rate=22050:duration=1.5", str(tone)],
                       check=True)
        audio.apply_effect(tone, effected, **ECHO)
        before, after = audio.probe_duration(tone), audio.probe_duration(effected)
        assert before is not None and after is not None
        self.assertAlmostEqual(after, before + 0.0232, delta=0.005)
        rate = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate",
                               "-of", "csv=p=0", str(effected)],
                              capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(rate, "22050")

    def test_a_reverb_tail_rings_past_its_delay_and_is_the_same_each_time(self) -> None:
        work = Path(self.enterContext(tempfile.TemporaryDirectory()))
        tone = work / "tone.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                        "sine=frequency=220:sample_rate=22050:duration=1.0", str(tone)],
                       check=True)
        first, second = work / "first.wav", work / "second.wav"
        for out in (first, second):
            audio.apply_effect(tone, out, tails=[[700, 0.1], [1400, 0.04]])
        after = audio.probe_duration(first)
        assert after is not None
        self.assertAlmostEqual(after, 1.0 + 1.4 + audio.TAIL_SECONDS, delta=0.01)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        # The voice ends at 1 s; the first tail comes back after 0.7 s.
        quiet = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(first), "-af",
                                "atrim=start=1.75:end=2.0,volumedetect", "-f", "null", "-"],
                               capture_output=True, text=True, check=True).stderr
        level = float(quiet.split("mean_volume:")[1].split("dB")[0])
        self.assertGreater(level, -60.0)


if __name__ == "__main__":
    unittest.main()
