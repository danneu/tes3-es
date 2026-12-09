"""The build of core's Spanish videos (plan/261107-1250/D7, D8, D10, PO2, PO3)."""
from array import array
import math
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from tools.repo import ROOT
from tools.video import build, table

HEADER = "\t".join(table.LINE_HEADER) + "\n"


def ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


class Fixture(unittest.TestCase):
    """A video part with two lines of `intro.bik` and the originals' folder."""

    def setUp(self) -> None:
        held = tempfile.TemporaryDirectory()
        self.addCleanup(held.cleanup)
        self.root = Path(held.name)
        self.part = self.root / "part"
        self.part.mkdir()
        self.originals = self.root / "data"
        self.originals.mkdir()
        self.out, self.cache = self.root / "out", self.root / "cache"
        self.write_rows(("0.5", "1.8"))

    def write_rows(self, starts: tuple[str, ...]) -> None:
        rows = "".join(f"intro.bik\t{index}\t{start}\tHi.\tHola.\towner\tn/m\t\n"
                       for index, start in enumerate(starts, 1))
        (self.part / "videos.tsv").write_text(HEADER + rows, encoding="utf-8")

    def clip(self, line: int) -> Path:
        return table.clip_path(self.part, f"Video/intro/{line}.mp3")


# The synthetic original's music and English voice, as aevalsrc
# expressions: the voice speaks from 1 s to 2 s, between silences longer
# than build.PAUSE, so that is its one speech span.
MUSIC = "0.1*sin(2*PI*300*t)"
VOICE = "0.4*sin(2*PI*500*t)*between(t,1,2)"
ENGLISH_SPEECH = [(1.0, 2.0)]


def sound(expression: str, out: Path) -> None:
    """Three seconds of stereo 44.1 kHz sound from an aevalsrc expression."""
    escaped = expression.replace(",", "\\,")
    ffmpeg("-f", "lavfi", "-i", f"aevalsrc={escaped}|{escaped}:s=44100:d=3", str(out))


class RealBuildTest(Fixture):
    """PO2: ffmpeg makes a WebM with the original's picture and the clips,
    the voice as loud during its speech as the original's."""

    def setUp(self) -> None:
        super().setUp()
        ffmpeg("-f", "lavfi", "-i", "testsrc=size=160x120:rate=30000/1001:duration=3",
               "-f", "lavfi", "-i", f"aevalsrc={MUSIC}+{VOICE}|{MUSIC}+{VOICE}:s=44100:d=3"
               .replace(",", "\\,"),
               "-c:v", "mpeg4", "-c:a", "pcm_s16le", "-f", "matroska",
               str(self.originals / "intro.bik"))
        for line, frequency in ((1, 800), (2, 1200)):
            self.clip(line).parent.mkdir(exist_ok=True)
            ffmpeg("-f", "lavfi", "-i", f"sine=frequency={frequency}:duration=0.6",
                   "-ac", "1", "-c:a", "libmp3lame", str(self.clip(line)))

    def quiet_stems(self, original: Path, stems: build.Stems) -> None:
        """No music, and the original's voice."""
        sound("0", stems.music)
        sound(VOICE, stems.vocals)

    def real_stems(self, original: Path, stems: build.Stems) -> None:
        """The original's music and voice, as a perfect Demucs would split them."""
        sound(MUSIC, stems.music)
        sound(VOICE, stems.vocals)

    def speech_loudness(self, path: Path, spans: list[tuple[float, float]]) -> float:
        """The loudness of a file's sound over the spans, joined."""
        return build.span_loudness(["-i", str(path)],
                                   "[0:a]aformat=sample_rates=44100:channel_layouts=stereo[a]",
                                   spans, path.name)

    def probe(self, path: Path, stream: str, entries: str) -> dict[str, str]:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", stream,
                              "-count_frames", "-show_entries", f"stream={entries}",
                              "-of", "json", str(path)],
                             capture_output=True, text=True, check=True).stdout
        return json.loads(out)["streams"][0]

    def level(self, path: Path, start: float, end: float) -> float:
        """The mean square of the sound track between two times."""
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ss", str(start),
                              "-t", str(end - start), "-ac", "1", "-ar", "44100",
                              "-f", "f32le", "-"], capture_output=True, check=True).stdout
        samples = array("f")
        samples.frombytes(raw)
        return sum(value * value for value in samples) / max(1, len(samples))

    def test_a_fully_voiced_video_keeps_its_picture_and_plays_each_clip_at_its_start(self) -> None:
        built, _copied, _kept, _removed = build.build(self.part, self.originals, self.out,
                                                      self.cache, make_stem=self.quiet_stems)
        self.assertEqual(built, ["intro.bik"])
        made = self.out / "Video" / "intro.bik"
        before = self.probe(self.originals / "intro.bik", "v:0",
                            "width,height,r_frame_rate,nb_read_frames")
        after = self.probe(made, "v:0", "codec_name,width,height,r_frame_rate,nb_read_frames")
        self.assertEqual(after["codec_name"], "vp8")
        self.assertEqual((after["width"], after["height"], after["nb_read_frames"]),
                         (before["width"], before["height"], before["nb_read_frames"]))
        numerator, denominator = map(int, after["r_frame_rate"].split("/"))
        self.assertAlmostEqual(numerator / denominator, 30000 / 1001, places=2)
        self.assertEqual(self.probe(made, "a:0", "codec_name")["codec_name"], "vorbis")
        silent = self.level(made, 0.0, 0.4)
        self.assertGreater(self.level(made, 0.6, 1.0), 100 * silent + 1e-6)
        self.assertGreater(self.level(made, 1.9, 2.3), 100 * silent + 1e-6)
        self.assertLess(self.level(made, 1.2, 1.7), self.level(made, 0.6, 1.0) / 100)

    def test_the_spanish_speech_is_as_loud_as_the_english_speech(self) -> None:
        build.build(self.part, self.originals, self.out, self.cache, make_stem=self.real_stems)
        english = self.speech_loudness(self.originals / "intro.bik", ENGLISH_SPEECH)
        spanish = self.speech_loudness(self.out / "Video" / "intro.bik",
                                       [(0.5, 0.5 + build.probe_duration(self.clip(1))),
                                        (1.8, 1.8 + build.probe_duration(self.clip(2)))])
        self.assertAlmostEqual(spanish, english, delta=0.5)

    def test_the_voice_stems_speech_spans(self) -> None:
        stems = build.Stems(self.root / "music.wav", self.root / "vocals.wav")
        self.real_stems(self.originals / "intro.bik", stems)
        [(begin, stop)] = build.speech_spans(stems.vocals)
        self.assertAlmostEqual(begin, 1.0, places=2)
        self.assertAlmostEqual(stop, 2.0, places=2)
        sound("0", stems.vocals)
        self.assertEqual(build.speech_spans(stems.vocals), [])
        with self.assertRaisesRegex(build.BuildError, "intro.bik: no speech found"):
            build.encode_video(build.qualifying(self.part, self.originals)[0], stems,
                               self.root / "made.bik")

    def test_one_promoted_line_of_two_makes_no_video(self) -> None:
        self.clip(2).unlink()
        stem = mock.Mock()
        self.assertEqual(build.build(self.part, self.originals, self.out, self.cache,
                                     make_stem=stem), ([], [], [], []))
        self.assertFalse((self.out / "Video" / "intro.bik").exists())
        stem.assert_not_called()

    def test_a_clip_that_runs_into_the_next_line_or_past_the_end_fails_naming_it(self) -> None:
        for starts, line in ((("0.5", "0.9"), "line 1"), (("0.5", "2.7"), "line 2")):
            with self.subTest(starts=starts):
                self.write_rows(starts)
                stem = mock.Mock()
                with self.assertRaisesRegex(build.BuildError, f"intro.bik {line}: its clip"):
                    build.build(self.part, self.originals, self.out, self.cache,
                                make_stem=stem)
                stem.assert_not_called()


class SolveGainTest(unittest.TestCase):
    """The gain search on a mix whose loudness is the power sum of a fixed
    music level and the voice, squashed above a ceiling: not linear."""

    @staticmethod
    def mix(gain: float) -> float:
        summed = 10 * math.log10(10 ** (-20 / 10) + 10 ** ((gain - 15) / 10))
        return summed if summed < -8 else -8 + (summed + 8) / 4

    def test_it_reaches_the_target_in_a_few_measures(self) -> None:
        for target in (-19.0, -12.0, -7.5):
            with self.subTest(target=target):
                measured: list[float] = []
                gain = build.solve_gain(lambda level: measured.append(level) or self.mix(level),
                                        target, 0.0, "intro.bik")
                self.assertLessEqual(abs(self.mix(gain) - target), build.TOLERANCE)
                self.assertLessEqual(len(measured), 6, measured)

    def test_a_target_no_gain_reaches_fails_naming_the_video(self) -> None:
        for target in (-2.0, -40.0):
            with self.subTest(target=target), \
                    self.assertRaisesRegex(build.BuildError, "intro.bik: no voice gain"):
                build.solve_gain(self.mix, target, 0.0, "intro.bik")


class ReuseTest(Fixture):
    """PO3: a record that still matches does no work; any input change
    rebuilds; a video that no longer qualifies is removed. Fixture bytes,
    a fake stem maker and a fake encoder."""

    def setUp(self) -> None:
        super().setUp()
        (self.originals / "intro.bik").write_bytes(b"original")
        for line in (1, 2):
            self.clip(line).parent.mkdir(exist_ok=True)
            self.clip(line).write_bytes(f"clip {line}".encode())
        self.stem = mock.Mock(side_effect=lambda original, stems: (
            stems.music.write_bytes(b"music"), stems.vocals.write_bytes(b"vocals")))
        self.encode = mock.Mock(side_effect=lambda video, stems, target: target.write_bytes(
            b"video %d" % self.encode.call_count))
        self.tool = "ffmpeg 1"

    def run_build(self, out: Path | None = None) -> build.Outcome:
        return build.build(self.part, self.originals, out or self.out, self.cache,
                           make_stem=self.stem, encode=self.encode,
                           length=lambda path: 3.0 if path.suffix == ".bik" else 0.1,
                           tool=lambda: self.tool)

    def test_unchanged_inputs_do_no_work(self) -> None:
        self.assertEqual(self.run_build(), (["intro.bik"], [], [], []))
        self.assertEqual(self.run_build(), ([], [], ["intro.bik"], []))
        self.assertEqual((self.stem.call_count, self.encode.call_count), (1, 1))

    def test_a_build_that_keeps_every_video_never_asks_where_the_shared_cache_is(self) -> None:
        # Finding the cache runs git, which would keep the check cache from
        # reusing the build (tools/checks/cache.py#SPAWNS).
        where = mock.Mock(return_value=self.cache)
        run = lambda: build.build(self.part, self.originals, self.out, where,  # noqa: E731
                                  make_stem=self.stem, encode=self.encode,
                                  length=lambda path: 3.0 if path.suffix == ".bik" else 0.1,
                                  tool=lambda: self.tool)
        self.assertEqual(run(), (["intro.bik"], [], [], []))
        self.assertEqual(where.call_count, 1)
        self.assertEqual(run(), ([], [], ["intro.bik"], []))
        self.assertEqual(where.call_count, 1)

    def test_another_checkout_copies_the_made_video_from_the_shared_cache(self) -> None:
        self.run_build()
        other = self.root / "other-out"
        self.assertEqual(self.run_build(other), ([], ["intro.bik"], [], []))
        self.assertEqual((self.stem.call_count, self.encode.call_count), (1, 1))
        self.assertEqual((other / "Video" / "intro.bik").read_bytes(),
                         (self.out / "Video" / "intro.bik").read_bytes())
        self.assertEqual(self.run_build(other), ([], [], ["intro.bik"], []))

    def test_a_copy_from_the_shared_cache_probes_nothing(self) -> None:
        self.run_build()
        probe = mock.Mock(side_effect=AssertionError("probed"))
        self.assertEqual(build.build(self.part, self.originals, self.root / "other-out",
                                     self.cache, make_stem=self.stem, encode=self.encode,
                                     length=probe, tool=lambda: self.tool),
                         ([], ["intro.bik"], [], []))
        probe.assert_not_called()

    def test_a_changed_input_or_tool_misses_the_shared_cache(self) -> None:
        self.run_build()
        self.clip(1).write_bytes(b"clip 1 retake")
        self.assertEqual(self.run_build(self.root / "retake")[0], ["intro.bik"])
        self.tool = "ffmpeg 2"
        self.assertEqual(self.run_build(self.root / "new-ffmpeg")[0], ["intro.bik"])
        self.assertEqual((self.stem.call_count, self.encode.call_count), (1, 3))
        # Each made video stays under its own key: going back is a copy.
        self.clip(1).write_bytes(b"clip 1")
        self.tool = "ffmpeg 1"
        self.assertEqual(self.run_build(self.root / "back")[1], ["intro.bik"])
        self.assertEqual((self.root / "back" / "Video" / "intro.bik").read_bytes(), b"video 1")
        self.assertEqual(len(list((self.cache / build.VIDEOS).glob("*.webm"))), 3)

    def test_a_changed_stem_misses_the_shared_cache(self) -> None:
        self.run_build()
        stems = build.stem_paths(self.cache, build.digest(self.originals / "intro.bik"))
        stems.music.write_bytes(b"other music")
        self.assertEqual(self.run_build(self.root / "other-out")[0], ["intro.bik"])
        self.assertEqual(self.stem.call_count, 1)

    def test_a_failed_encode_leaves_no_entry(self) -> None:
        def broken(video: build.Video, stems: build.Stems, target: Path) -> None:
            target.write_bytes(b"half")
            raise build.BuildError("encoding intro.bik failed")
        with self.assertRaisesRegex(build.BuildError, "encoding intro.bik failed"):
            build.build(self.part, self.originals, self.out, self.cache, make_stem=self.stem,
                        encode=broken, length=lambda path: 3.0 if path.suffix == ".bik"
                        else 0.1, tool=lambda: self.tool)
        self.assertEqual([path.name for path in (self.cache / build.VIDEOS).iterdir()
                          if not path.name.endswith(".lock")], [])
        self.assertEqual(self.run_build()[0], ["intro.bik"])

    def test_each_input_change_rebuilds_and_a_clip_change_reuses_the_stem(self) -> None:
        self.run_build()
        changes = {
            "clip": lambda: self.clip(1).write_bytes(b"clip 1 retake"),
            "start": lambda: self.write_rows(("0.5", "1.9")),
        }
        for name, change in changes.items():
            with self.subTest(change=name):
                change()
                self.assertEqual(self.run_build()[0], ["intro.bik"])
        self.assertEqual((self.stem.call_count, self.encode.call_count), (1, 3))
        with mock.patch.object(build, "code_digest", return_value="new code"):
            self.assertEqual(self.run_build()[0], ["intro.bik"])
        (self.originals / "intro.bik").write_bytes(b"patched original")
        self.assertEqual(self.run_build()[0], ["intro.bik"])
        self.assertEqual((self.stem.call_count, self.encode.call_count), (2, 5))

    def test_unpromoting_a_line_or_deleting_the_rows_removes_the_video(self) -> None:
        for undo in (lambda: self.clip(2).unlink(),
                     lambda: (self.part / "videos.tsv").write_text(HEADER, encoding="utf-8")):
            with self.subTest():
                self.clip(2).write_bytes(b"clip 2")
                self.write_rows(("0.5", "1.8"))
                self.run_build()
                undo()
                self.assertEqual(self.run_build(), ([], [], [], ["intro.bik"]))
                self.assertEqual(list((self.out / "Video").iterdir()), [])
                self.assertEqual(list((self.out / build.RECORDS).iterdir()), [])

    def test_an_old_single_stem_is_not_taken_for_the_pair(self) -> None:
        stems = build.stem_paths(self.cache, build.digest(self.originals / "intro.bik"))
        stems.music.parent.mkdir(parents=True)
        stems.music.with_name(stems.music.name.replace(".music", "")).write_bytes(b"old music")
        self.run_build()
        self.assertEqual(self.stem.call_count, 1)
        self.assertEqual((stems.music.read_bytes(), stems.vocals.read_bytes()),
                         (b"music", b"vocals"))

    def test_a_qualifying_video_needs_mw_data(self) -> None:
        with self.assertRaisesRegex(build.BuildError, "MW_DATA"):
            build.build(self.part, None, self.out, self.cache, make_stem=self.stem,
                        encode=self.encode)
        self.clip(2).unlink()
        self.assertEqual(build.build(self.part, None, self.out, self.cache), ([], [], [], []))


class FillTest(unittest.TestCase):
    """Checkouts that build at once make a shared entry once, and no reader
    sees a part of one."""

    # Each process waits for `go`, then fills `entry`; its maker notes the
    # pid in `makers`, finds no entry yet, and writes slowly.
    WRITER = """
import os, sys, time
from pathlib import Path
from tools.video import build
entry, go, makers = map(Path, sys.argv[1:])
while not go.exists():
    time.sleep(0.01)
def make(pending):
    with makers.open("a") as log:
        log.write(f"{os.getpid()}\\n")
    assert not entry.exists()
    with pending[0].open("wb") as stream:
        for _ in range(5):
            stream.write(b"x" * 1000)
            stream.flush()
            time.sleep(0.05)
print(build.fill((entry,), make))
"""

    def test_writers_at_once_make_the_entry_once(self) -> None:
        with tempfile.TemporaryDirectory() as held:
            root = Path(held)
            entry, go, makers = root / "videos" / "k.webm", root / "go", root / "makers"
            writers = [subprocess.Popen([sys.executable, "-c", self.WRITER, str(entry), str(go),
                                         str(makers)], cwd=ROOT, stdout=subprocess.PIPE,
                                        text=True) for _ in range(3)]
            go.touch()
            said = sorted(writer.communicate(timeout=60)[0].strip() for writer in writers)
            self.assertEqual([writer.returncode for writer in writers], [0, 0, 0])
            self.assertEqual(said, ["False", "False", "True"])
            self.assertEqual(len(makers.read_text().splitlines()), 1)
            self.assertEqual(entry.read_bytes(), b"x" * 5000)
            self.assertEqual(sorted(path.name for path in entry.parent.iterdir()),
                             ["k.webm", "k.webm.lock"])


if __name__ == "__main__":
    unittest.main()
