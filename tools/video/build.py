"""Make core's Spanish videos (plan/261107-1250/D7, D8, D10).

A video of core's video table (tools/video/table.py) is built only when
every one of its lines has a promoted clip; until then the game plays the
original. A built video is the original picture re-encoded as VP8 with a
Vorbis sound track: the music stem, and each promoted clip at its line's
start, the clips together brought to the video's `voice_lufs` and the mix
kept under a peak ceiling. Its container is WebM under the original's
name, which OpenMW opens by its bytes, not its extension.

Each built video keeps a record (`RECORDS` under the out folder) of the
digests of its inputs: the original video, each clip, its lines' starts,
its loudness, and this module and the stem's pinned requirements. A video
whose record still matches is left as it is, with no work at all: no
stem, no mix, no encode. The `Video` folder holds exactly the videos that
qualify now; any other is removed with its record, so an unpromoted line
gives the game back its original.

The music stem is the original sound track with the voice taken out by
Demucs (`htdemucs`, two stems, no random shift), run from a virtual
environment under core's tmp folder made from `REQUIREMENTS` on first need.
It is cached there by the original's digest and the requirements', so a
rebuild for a changed clip reuses it. Nothing derived from the game's
files is committed.

A clip that runs past the next line's start, or past the video's end,
fails the build naming its line, before any stem is made.

Usage: python3 -m tools.video.build [--layer ID]
Prints one line per video, then
    videos: N built, K kept, R removed
Exit 1 with the reason when a video cannot be built.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from tools.video import table

HERE = Path(__file__).resolve()
# The pinned Demucs environment (D10).
REQUIREMENTS = HERE.with_name("requirements-demucs.txt")
# The built videos' folder under the layer's out folder, where the game
# and the release (tools/build/release.py#copy_translation) look.
FOLDER = "Video"
# Where the records live under the layer's out folder, beside FOLDER.
RECORDS = ".videos"
# The peak ceiling of the mixed sound track, linear (`alimiter` limit).
CEILING = 0.85
# A clip may end this much past its slot: the gap an mp3 encoder pads.
SLACK = 0.05


class BuildError(RuntimeError):
    """A video cannot be built; the message says which and why."""


@dataclass(frozen=True)
class Video:
    """One video to build: its file name, the original, its lines in start
    order with their clips, and its voice loudness target."""
    name: str
    original: Path
    lines: list[tuple[table.Line, Path]]
    voice_lufs: float


# (original video, stem wav to write)
StemMaker = Callable[[Path, Path], None]
# (video, stem wav, target video): make the finished video
Encoder = Callable[[Video, Path, Path], None]


def digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def code_digest() -> str:
    """This module's and the stem requirements' digest: a change to either
    rebuilds every video."""
    return hashlib.sha256((digest(HERE) + digest(REQUIREMENTS)).encode()).hexdigest()


def record_of(video: Video) -> dict[str, object]:
    """What a built video was made from (module doc)."""
    return {
        "original": digest(video.original),
        "lines": [{"line": line.line, "start": table.seconds(line.start), "clip": digest(clip)}
                  for line, clip in video.lines],
        "voice_lufs": video.voice_lufs,
        "code": code_digest(),
    }


def qualifying(part: Path, video_root: Path | None) -> list[Video]:
    """The videos every line of which has a promoted clip, in table order.
    Raise BuildError when one needs MW_DATA and it is unset, or its
    original or mix row is missing."""
    lines, mixes = table.read_lines(part), table.read_mixes(part)
    loudness = {mix.video: mix.voice_lufs for mix in mixes}
    grouped: dict[str, list[table.Line]] = {}
    for line in lines:
        grouped.setdefault(line.video, []).append(line)
    found: list[Video] = []
    for name, own in grouped.items():
        clips = [(line, table.clip_path(part, line.path)) for line in own]
        if not all(clip.is_file() for _line, clip in clips):
            continue
        if video_root is None:
            raise BuildError(f"{name}: every line is promoted, but MW_DATA is not set; "
                             "the build reads the original video")
        original = video_root / name
        if not original.is_file():
            raise BuildError(f"{name}: no original video at {original}")
        try:
            target = table.seconds(loudness[name])
            clips.sort(key=lambda pair: table.seconds(pair[0].start))
        except (KeyError, ValueError):
            raise BuildError(f"{name}: run `just check`; the videos check names the bad "
                             "row") from None
        found.append(Video(name, original, clips, target))
    return found


def probe_duration(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def overruns(video: Video, length: Callable[[Path], float] = probe_duration) -> list[str]:
    """One line per clip that runs past the next line's start or the end."""
    end = length(video.original)
    out: list[str] = []
    for index, (line, clip) in enumerate(video.lines):
        start = table.seconds(line.start)
        after = video.lines[index + 1][0] if index + 1 < len(video.lines) else None
        limit = table.seconds(after.start) if after is not None else end
        stop = start + length(clip)
        if stop > limit + SLACK:
            where = f"line {after.line}'s start" if after is not None else "the video's end"
            out.append(f"{video.name} line {line.line}: its clip ends at {stop:.2f} s, past "
                       f"{where} ({limit:.2f} s); shorten the take or move a start")
    return out


def build(part: Path, video_root: Path | None, out: Path, cache: Path,
          make_stem: StemMaker | None = None, encode: Encoder | None = None,
          length: Callable[[Path], float] = probe_duration) -> tuple[list[str], list[str],
                                                                       list[str]]:
    """Bring `out/Video` to exactly the qualifying videos (module doc);
    return the names built, kept and removed. `cache` holds the stems."""
    make_stem = make_stem or demucs_stem(cache)
    encode = encode or encode_video
    videos = qualifying(part, video_root)
    folder, records = out / FOLDER, out / RECORDS
    wanted = {video.name.casefold() for video in videos}
    removed: list[str] = []
    for place in (folder, records):
        for old in sorted(place.glob("*")) if place.is_dir() else []:
            name = old.name[:-len(".json")] if place == records else old.name
            if name.casefold() not in wanted:
                old.unlink()
                if place == folder:
                    removed.append(old.name)
    built: list[str] = []
    kept: list[str] = []
    for video in videos:
        target, note = folder / video.name, records / f"{video.name}.json"
        record = record_of(video)
        if target.is_file() and note.is_file() and \
                json.loads(note.read_text(encoding="utf-8")) == record:
            kept.append(video.name)
            continue
        problems = overruns(video, length)
        if problems:
            raise BuildError("\n".join(problems))
        stem = cache / f"{str(record['original'])[:16]}-{code_stem_key()}.wav"
        if not stem.is_file():
            stem.parent.mkdir(parents=True, exist_ok=True)
            partial = stem.with_name(f"{stem.stem}.{os.getpid()}.part.wav")
            make_stem(video.original, partial)
            os.replace(partial, stem)
        folder.mkdir(parents=True, exist_ok=True)
        records.mkdir(parents=True, exist_ok=True)
        note.unlink(missing_ok=True)
        partial = target.with_name(f".{target.name}.{os.getpid()}.part")
        encode(video, stem, partial)
        os.replace(partial, target)
        note.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
        built.append(video.name)
    return built, kept, removed


def code_stem_key() -> str:
    """The stem cache's key for the pinned Demucs environment."""
    return digest(REQUIREMENTS)[:16]


def run(command: list[str], what: str) -> None:
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise BuildError(f"{what} failed: {result.stderr.strip()[-600:]}")


def demucs_stem(cache: Path) -> StemMaker:
    """The stem maker that runs Demucs from its environment under `cache`,
    made from `REQUIREMENTS` when missing or made from other pins."""
    def make(original: Path, stem: Path) -> None:
        python = demucs_python(cache / "demucs-env")
        with tempfile.TemporaryDirectory(prefix="video-stem-") as work:
            sound = Path(work) / "track.wav"
            run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(original),
                 "-vn", "-c:a", "pcm_s16le", str(sound)], f"reading {original.name}'s sound")
            run([str(python), "-I", "-m", "demucs", "--two-stems", "vocals", "-n", "htdemucs",
                 "--shifts", "0", "-o", work, str(sound)], f"Demucs on {original.name}")
            shutil.move(Path(work) / "htdemucs" / "track" / "no_vocals.wav", stem)
    return make


def demucs_python(env: Path) -> Path:
    """The Demucs environment's interpreter, made or remade so its pins are
    `REQUIREMENTS`'."""
    python, pins = env / "bin" / "python", env / "requirements.txt"
    if python.is_file() and pins.is_file() and pins.read_bytes() == REQUIREMENTS.read_bytes():
        return python
    print(f"videos: making the Demucs environment in {env} (downloads PyTorch once)",
          flush=True)
    shutil.rmtree(env, ignore_errors=True)
    run([sys.executable, "-m", "venv", str(env)], "making the Demucs environment")
    run([str(python), "-m", "pip", "install", "--quiet", "-r", str(REQUIREMENTS)],
        "installing Demucs")
    shutil.copyfile(REQUIREMENTS, pins)
    return python


def loudness(path: Path) -> float:
    """A file's integrated loudness in LUFS, by ffmpeg's ebur128."""
    result = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
                             "-af", "ebur128", "-f", "null", "-"],
                            capture_output=True, text=True, check=False)
    found = re.findall(r"I:\s+(-?[0-9.]+|-inf) LUFS", result.stderr)
    if result.returncode != 0 or not found or found[-1] == "-inf":
        raise BuildError(f"measuring {path.name}'s loudness failed")
    return float(found[-1])


def encode_video(video: Video, stem: Path, target: Path) -> None:
    """Make the finished video at `target` (module doc): the voice track
    first, measured and brought to `voice_lufs`, then mixed over the stem
    and encoded with the original's picture, size, rate and length."""
    end = probe_duration(video.original)
    with tempfile.TemporaryDirectory(prefix="video-mix-") as work:
        voice = Path(work) / "voice.wav"
        inputs = [arg for _line, clip in video.lines for arg in ("-i", str(clip))]
        delays = "".join(
            f"[{index}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"adelay={round(table.seconds(line.start) * 1000)}:all=1[v{index}];"
            for index, (line, _clip) in enumerate(video.lines))
        joined = "".join(f"[v{index}]" for index in range(len(video.lines)))
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs,
             "-filter_complex",
             f"{delays}{joined}amix=inputs={len(video.lines)}:normalize=0,"
             f"apad=whole_dur={end:.6f}[out]",
             "-map", "[out]", "-t", f"{end:.6f}", str(voice)], f"placing {video.name}'s lines")
        gain = video.voice_lufs - loudness(voice)
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(video.original), "-i", str(stem), "-i", str(voice),
             "-filter_complex",
             f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo[m];"
             f"[2:a]volume={gain:.2f}dB[v];"
             f"[m][v]amix=inputs=2:normalize=0,alimiter=limit={CEILING}:level=false[a]",
             "-map", "0:v", "-map", "[a]",
             "-c:v", "libvpx", "-b:v", "0", "-crf", "6", "-qmin", "0", "-qmax", "20",
             "-pix_fmt", "yuv420p", "-c:a", "libvorbis", "-q:a", "6",
             "-t", f"{end:.6f}", "-f", "webm", str(target)], f"encoding {video.name}")


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    data = os.environ.get("MW_DATA", "")
    try:
        built, kept, removed = build(layout.place(layer, "video"),
                                     Path(data) / "Video" if data else None,
                                     layout.out(layer), layout.tmp(layer) / "video-stems")
    except (BuildError, ValueError) as error:
        print(f"videos: {error}", file=sys.stderr)
        print("videos: the previous videos are kept", file=sys.stderr)
        return 1
    for name in built:
        print(f"videos: built Video/{name}")
    for name in removed:
        print(f"videos: removed Video/{name}; not every line has a clip")
    print(f"videos: {len(built)} built, {len(kept)} kept, {len(removed)} removed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
