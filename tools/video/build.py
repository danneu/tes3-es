"""Make core's Spanish videos (plan/261107-1250/D7, D8, D10).

A video of core's video table (tools/video/table.py) is built only when
every one of its lines has a promoted clip; until then the game plays the
original. A built video is the original picture re-encoded as VP8 with a
Vorbis sound track: the music stem, and each promoted clip at its line's
start, the mix kept under a peak ceiling. Its container is WebM under the
original's name, which OpenMW opens by its bytes, not its extension.

The clips share one gain, chosen so the finished mix during the Spanish
speech is as loud as the original sound track during the English speech
(`TOLERANCE`). The English speech is where the voice stem is not silent
(`speech_spans`); the Spanish speech is each clip's own span from its
line's start. Loudness is not linear in the gain (the music, the limiter),
so `solve_gain` measures a few mixes of the sound alone before the one
encode. Matching the voice stem's own loudness instead left the loud
Bloodmoon mixes 1-3.5 dB quiet.

Each built video keeps a record (`RECORDS` under the out folder) of the
digests of its inputs: the original video, each clip, its lines' starts,
and this module and the stems' pinned requirements. A video whose record
still matches is left as it is, with no work at all: no stem, no mix, no
encode. The `Video` folder holds exactly the videos that
qualify now; any other is removed with its record, so an unpromoted line
gives the game back its original.

Encoding is slow, so a made video is first kept in the cache every
checkout shares (tools/layout.py#Tree.shared), named by `video_key`: the
record, the stems' digests and ffmpeg's identity (`ffmpeg_identity`).
Equal keys mean the same inputs to the same code and tools, so another
worktree copies the entry instead of encoding again; any change is a new
name. Entries are written whole, by rename, under a lock per entry
(`fill`), so checkouts that build at once make each entry once and never
read a part of one.

The stems are the original sound track split by Demucs (`htdemucs`, two
stems, no random shift): the music (`no_vocals`) and the voice
(`vocals`). Demucs runs from a virtual environment in the shared cache,
made from `REQUIREMENTS` on first need and named by them. Both stems are
cached there too, by the original's digest and the requirements'
(`stem_paths`), so a rebuild for a changed clip, or in another worktree,
reuses them. Nothing derived from the game's files is committed.

A clip that runs past the next line's start, or past the video's end,
fails the build naming its line, before any stem is made. A voice stem
with no speech, or a gain that cannot reach the target, fails it naming
the video.

Usage: python3 -m tools.video.build [--layer ID]
Prints one line per video, then
    videos: N built, C copied from the cache, K kept, R removed
Exit 1 with the reason when a video cannot be built.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import fcntl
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
# The folders of the stems, the made videos and the Demucs environments in
# the shared cache. A new form of `video_key` takes a new FORMAT.
STEMS, VIDEOS, ENVS = "video-stems", "videos", "demucs-envs"
FORMAT = 1
# The peak ceiling of the mixed sound track, linear (`alimiter` limit).
CEILING = 0.85
# A clip may end this much past its slot: the gap an mp3 encoder pads.
SLACK = 0.05
# The English speech in the voice stem (`speech_spans`): louder than
# SILENCE_DB, between silences of at least PAUSE seconds, and a span
# shorter than SHORTEST seconds dropped.
SILENCE_DB, PAUSE, SHORTEST = -30, 0.8, 0.3
# How close in LU the Spanish speech's loudness must come to the English
# speech's, the bounds of the clips' gain in dB, and the most mixes
# `solve_gain` measures.
TOLERANCE = 0.2
GAIN_RANGE = (-30.0, 30.0)
MAX_STEPS = 10


class BuildError(RuntimeError):
    """A video cannot be built; the message says which and why."""


@dataclass(frozen=True)
class Video:
    """One video to build: its file name, the original, and its lines in
    start order with their clips."""
    name: str
    original: Path
    lines: list[tuple[table.Line, Path]]


@dataclass(frozen=True)
class Stems:
    """The two Demucs stems of an original's sound track, as wav files."""
    music: Path
    vocals: Path


# (original video, stems to write)
StemMaker = Callable[[Path, Stems], None]
# (video, its stems, target video): make the finished video
Encoder = Callable[[Video, Stems, Path], None]
# A build's names: built, copied from the cache, kept and removed.
Outcome = tuple[list[str], list[str], list[str], list[str]]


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
        "code": code_digest(),
    }


def ffmpeg_identity() -> str:
    """ffmpeg's resolved path. A nix store path fixes the build and every
    library it links (libvpx, libvorbis), so it is the whole identity and
    no ffmpeg starts to tell it. Elsewhere the `-version` text joins it."""
    found = shutil.which("ffmpeg")
    if found is None:
        raise BuildError("ffmpeg is not on PATH; run the build in `nix develop`")
    resolved = os.path.realpath(found)
    if resolved.startswith("/nix/store/"):
        return resolved
    text = subprocess.run([found, "-version"], capture_output=True, text=True,
                          check=True).stdout
    return f"{resolved}\n{text}"


def video_key(record: dict[str, object], stems: Stems, tool: str) -> str:
    """A made video's name in the shared cache: the sha256 of everything
    its encode reads (module doc)."""
    whole = {"format": FORMAT, "record": record, "tool": tool,
             "stems": [digest(stems.music), digest(stems.vocals)]}
    return hashlib.sha256(json.dumps(whole, sort_keys=True).encode()).hexdigest()


def fill(finals: tuple[Path, ...], make: Callable[[tuple[Path, ...]], None]) -> bool:
    """Make the files `finals` with `make` unless they all exist; return
    whether this call made them. `make` writes beside them under names of
    this process. A lock beside the first keeps another process from
    making them at the same time, and each is renamed into place whole, so
    a reader sees a whole entry or a miss."""
    if all(path.is_file() for path in finals):
        return False
    first = finals[0]
    first.parent.mkdir(parents=True, exist_ok=True)
    with open(first.with_name(f"{first.name}.lock"), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if all(path.is_file() for path in finals):
            return False
        pending = tuple(path.with_name(f".{path.name}.{os.getpid()}.part{path.suffix}")
                        for path in finals)
        try:
            make(pending)
            for part, final in zip(pending, finals):
                os.replace(part, final)
        finally:
            for part in pending:
                part.unlink(missing_ok=True)
    return True


def qualifying(part: Path, video_root: Path | None) -> list[Video]:
    """The videos every line of which has a promoted clip, in table order.
    Raise BuildError when one needs MW_DATA and it is unset, its original
    is missing or a start is no number."""
    lines = table.read_lines(part)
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
            clips.sort(key=lambda pair: table.seconds(pair[0].start))
        except ValueError:
            raise BuildError(f"{name}: run `just check`; the videos check names the bad "
                             "row") from None
        found.append(Video(name, original, clips))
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


def build(part: Path, video_root: Path | None, out: Path, cache: Path | Callable[[], Path],
          make_stem: StemMaker | None = None, encode: Encoder | None = None,
          length: Callable[[Path], float] = probe_duration,
          tool: Callable[[], str] = ffmpeg_identity) -> Outcome:
    """Bring `out/Video` to exactly the qualifying videos (module doc);
    return the names built, copied from the cache, kept and removed.
    `cache` is the shared cache (tools/layout.py#Tree.shared), or what
    finds it, asked only when a video is not kept: finding it runs git,
    which a build whose videos all hold must not start, or the check
    cache could not reuse it (tools/checks/cache.py#SPAWNS)."""
    found: list[Path] = []

    def shared() -> Path:
        if not found:
            found.append(cache() if callable(cache) else cache)
        return found[0]
    make_stem = make_stem or (lambda original, stems: demucs_stems(shared())(original, stems))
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
    copied: list[str] = []
    kept: list[str] = []
    identity: str | None = None
    for video in videos:
        target, note = folder / video.name, records / f"{video.name}.json"
        record = record_of(video)
        if target.is_file() and note.is_file() and \
                json.loads(note.read_text(encoding="utf-8")) == record:
            kept.append(video.name)
            continue
        stems = stem_paths(shared(), str(record["original"]))
        identity = identity or tool()
        made: Path | None = None
        if stems.music.is_file() and stems.vocals.is_file():
            made = shared() / VIDEOS / f"{video_key(record, stems, identity)}.webm"
        # An entry passed the overrun test on these same inputs, so a copy
        # starts no ffprobe.
        if made is None or not made.is_file():
            problems = overruns(video, length)
            if problems:
                raise BuildError("\n".join(problems))
        if made is None:
            # `fill` calls each maker before the loop moves on.
            fill((stems.music, stems.vocals),
                 lambda pending: make_stem(video.original, Stems(*pending)))  # noqa: B023
            made = shared() / VIDEOS / f"{video_key(record, stems, identity)}.webm"
        fresh = fill((made,), lambda pending: encode(video, stems, pending[0]))  # noqa: B023
        (built if fresh else copied).append(video.name)
        folder.mkdir(parents=True, exist_ok=True)
        records.mkdir(parents=True, exist_ok=True)
        note.unlink(missing_ok=True)
        partial = target.with_name(f".{target.name}.{os.getpid()}.part")
        shutil.copyfile(made, partial)
        os.replace(partial, target)
        note.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return built, copied, kept, removed


def code_stem_key() -> str:
    """The stem cache's key for the pinned Demucs environment."""
    return digest(REQUIREMENTS)[:16]


def stem_paths(cache: Path, original_digest: str) -> Stems:
    """Where an original's stems are cached. The `.music` and `.vocals`
    suffixes keep an older single music stem (`<key>.wav`) from passing for
    either."""
    key = f"{original_digest[:16]}-{code_stem_key()}"
    return Stems(cache / STEMS / f"{key}.music.wav", cache / STEMS / f"{key}.vocals.wav")


def run(command: list[str], what: str) -> None:
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise BuildError(f"{what} failed: {result.stderr.strip()[-600:]}")


def demucs_stems(cache: Path) -> StemMaker:
    """The stem maker that runs Demucs from its environment under `cache`,
    one per set of `REQUIREMENTS`, made on first need."""
    def make(original: Path, stems: Stems) -> None:
        python = demucs_python(cache / ENVS / code_stem_key())
        with tempfile.TemporaryDirectory(prefix="video-stem-") as work:
            sound = Path(work) / "track.wav"
            run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(original),
                 "-vn", "-c:a", "pcm_s16le", str(sound)], f"reading {original.name}'s sound")
            run([str(python), "-I", "-m", "demucs", "--two-stems", "vocals", "-n", "htdemucs",
                 "--shifts", "0", "-o", work, str(sound)], f"Demucs on {original.name}")
            made = Path(work) / "htdemucs" / "track"
            shutil.move(made / "no_vocals.wav", stems.music)
            shutil.move(made / "vocals.wav", stems.vocals)
    return make


def demucs_python(env: Path) -> Path:
    """The Demucs environment's interpreter, made or remade so its pins are
    `REQUIREMENTS`'. The pins are copied in last, so they mark a whole
    environment; a lock beside it keeps two checkouts from making it at
    once."""
    python, pins = env / "bin" / "python", env / "requirements.txt"
    env.parent.mkdir(parents=True, exist_ok=True)
    with open(env.with_name(f"{env.name}.lock"), "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if python.is_file() and pins.is_file() and \
                pins.read_bytes() == REQUIREMENTS.read_bytes():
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
    return _measure(["-i", str(path)], "[0:a]ebur128=framelog=quiet[out]", path.name)


def _measure(inputs: list[str], graph: str, what: str) -> float:
    """The integrated loudness of the `[out]` of a filter graph that ends
    in ebur128."""
    result = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *inputs,
                             "-filter_complex", graph, "-map", "[out]", "-f", "null", "-"],
                            capture_output=True, text=True, check=False)
    found = re.findall(r"I:\s+(-?[0-9.]+|-inf) LUFS", result.stderr)
    if result.returncode != 0 or not found or found[-1] == "-inf":
        raise BuildError(f"measuring {what}'s loudness failed")
    return float(found[-1])


def span_loudness(inputs: list[str], graph: str, spans: list[tuple[float, float]],
                  what: str) -> float:
    """The integrated loudness of `[a]`, the output of `graph` over
    `inputs`, cut to `spans` and joined."""
    count = len(spans)
    split = "".join(f"[s{index}]" for index in range(count))
    cuts = "".join(f"[s{index}]atrim={begin:.3f}:{stop:.3f},asetpts=N/SR/TB[p{index}];"
                   for index, (begin, stop) in enumerate(spans))
    joined = "".join(f"[p{index}]" for index in range(count))
    return _measure(inputs, f"{graph};[a]asplit={count}{split};{cuts}"
                            f"{joined}concat=n={count}:v=0:a=1,ebur128=framelog=quiet[out]",
                    what)


def speech_spans(vocals: Path) -> list[tuple[float, float]]:
    """Where a voice stem speaks: the spans between silences of at least
    PAUSE seconds below SILENCE_DB, each at least SHORTEST seconds long."""
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(vocals), "-af",
                          f"silencedetect=noise={SILENCE_DB}dB:d={PAUSE}", "-f", "null", "-"],
                         capture_output=True, text=True, check=False).stderr
    marks = [(kind, float(at))
             for kind, at in re.findall(r"silence_(start|end): ([0-9.]+)", log)]
    spans: list[tuple[float, float]] = []
    begin = 0.0
    for kind, at in marks:
        if kind == "start":
            spans.append((begin, at))
        else:
            begin = at
    if not marks or marks[-1][0] == "end":
        spans.append((begin, probe_duration(vocals)))
    return [(left, right) for left, right in spans if right - left >= SHORTEST]


# The two sound inputs of a mix, as stereo 44.1 kHz.
STEREO = "aformat=sample_rates=44100:channel_layouts=stereo"


def sound_graph(gain: float) -> str:
    """The finished sound track `[a]` from the music stem (input 1) and
    the placed voice (input 2) raised by `gain` dB: what the encode plays
    and what `solve_gain` measures."""
    return (f"[1:a]{STEREO}[m];[2:a]volume={gain:.3f}dB[v];"
            f"[m][v]amix=inputs=2:normalize=0,alimiter=limit={CEILING}:level=false[a]")


def solve_gain(measure: Callable[[float], float], target: float, guess: float,
               name: str) -> float:
    """The gain in GAIN_RANGE at which `measure` comes within TOLERANCE of
    `target`. `measure` rises with the gain but not linearly: start at
    `guess` and take secant steps (a slope of 1 until two points are
    known); once points lie on both sides of the target, a step that
    leaves their bracket bisects it instead. Raise BuildError naming the
    video when a bound of GAIN_RANGE misses the target on its side, or
    after MAX_STEPS measures."""
    low_bound, high_bound = GAIN_RANGE
    points: list[tuple[float, float]] = []
    gain = min(max(guess, low_bound), high_bound)
    for _step in range(MAX_STEPS):
        error = measure(gain) - target
        if abs(error) <= TOLERANCE:
            return gain
        points.append((gain, error))
        quiet = [level for level, miss in points if miss < 0]
        loud = [level for level, miss in points if miss > 0]
        slope = 1.0
        if len(points) > 1 and points[-1][0] != points[-2][0]:
            (before, then), (after, now) = points[-2], points[-1]
            slope = max((now - then) / (after - before), 0.05)
        step = gain - error / slope
        if quiet and loud:
            floor, ceiling = max(quiet), min(loud)
            if not floor < step < ceiling:
                step = (floor + ceiling) / 2
        else:
            step = min(max(step, low_bound), high_bound)
            if step == gain:
                break
        gain = step
    reached = ", ".join(f"{target + miss:.1f} at {level:+.1f} dB" for level, miss in points)
    raise BuildError(f"{name}: no voice gain in {low_bound:+g}..{high_bound:+g} dB brings its "
                     f"Spanish speech to the English speech's {target:.1f} LUFS (got {reached})")


def encode_video(video: Video, stems: Stems, target: Path) -> None:
    """Make the finished video at `target` (module doc): the clips placed
    on one voice track, the gain that matches the English speech's
    loudness found on the sound alone, then the one encode with the
    original's picture, size, rate and length."""
    end = probe_duration(video.original)
    english = speech_spans(stems.vocals)
    if not english:
        raise BuildError(f"{video.name}: no speech found in its voice stem "
                         f"({stems.vocals.name}), so nothing to match its loudness to")
    wanted = span_loudness(["-i", str(video.original)], f"[0:a]{STEREO}[a]", english,
                           f"{video.name}'s English speech")
    spanish = [(table.seconds(line.start), table.seconds(line.start) + probe_duration(clip))
               for line, clip in video.lines]
    with tempfile.TemporaryDirectory(prefix="video-mix-") as work:
        voice = Path(work) / "voice.wav"
        inputs = [arg for _line, clip in video.lines for arg in ("-i", str(clip))]
        delays = "".join(
            f"[{index}:a]{STEREO},"
            f"adelay={round(table.seconds(line.start) * 1000)}:all=1[v{index}];"
            for index, (line, _clip) in enumerate(video.lines))
        joined = "".join(f"[v{index}]" for index in range(len(video.lines)))
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs,
             "-filter_complex",
             f"{delays}{joined}amix=inputs={len(video.lines)}:normalize=0,"
             f"apad=whole_dur={end:.6f}[out]",
             "-map", "[out]", "-t", f"{end:.6f}", str(voice)], f"placing {video.name}'s lines")
        sound = ["-i", str(video.original), "-i", str(stems.music), "-i", str(voice)]
        gain = solve_gain(
            lambda level: span_loudness(sound, sound_graph(level), spanish,
                                        f"{video.name}'s Spanish speech"),
            wanted, wanted - span_loudness(["-i", str(voice)], "[0:a]anull[a]", spanish,
                                           f"{video.name}'s voice"),
            video.name)
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *sound,
             "-filter_complex", sound_graph(gain),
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
        built, copied, kept, removed = build(layout.place(layer, "video"),
                                             Path(data) / "Video" if data else None,
                                             layout.out(layer), layout.shared)
    except (BuildError, ValueError) as error:
        print(f"videos: {error}", file=sys.stderr)
        print("videos: the previous videos are kept", file=sys.stderr)
        return 1
    for name in built:
        print(f"videos: built Video/{name}")
    for name in copied:
        print(f"videos: copied Video/{name} from {layout.shared()}")
    for name in removed:
        print(f"videos: removed Video/{name}; not every line has a clip")
    print(f"videos: {len(built)} built, {len(copied)} copied from the cache, "
          f"{len(kept)} kept, {len(removed)} removed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
