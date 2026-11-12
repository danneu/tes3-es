"""ffprobe and ffmpeg helpers plus the lazily filled duration/loudness cache."""

from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
from typing import Any

DEFAULT_LOUDNESS: float = -18.0
WORKERS: int = 8
SAMPLE_RATE: int = 44100
BITRATE: str = "64k"
GAP_SECONDS: float = 0.25

_LOUDNORM_JSON = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.DOTALL)
_SILENCE_START = re.compile(r"silence_start: (-?[0-9.]+)")
_SILENCE_END = re.compile(r"silence_end: (-?[0-9.]+)")
_MEAN_VOLUME = re.compile(r"mean_volume: (-?[0-9.]+|-inf) dB")
# A pause shorter than this at the edges is the take's own padding.
EDGE_SECONDS: float = 0.05


def probe_duration(path: Path) -> float | None:
    """Return the duration of an audio file in seconds, or None if unreadable."""
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    try:
        return round(float(result.stdout.strip()), 3)
    except ValueError:
        return None


def measure_loudness(path: Path) -> float:
    """Return the integrated loudness of an audio file, or the default on failure."""
    command = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-i",
        str(path),
        "-af",
        "loudnorm=print_format=json",
        "-f",
        "null",
        "-",
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False)
    except OSError:
        return DEFAULT_LOUDNESS
    match = _LOUDNORM_JSON.search(result.stderr)
    if match is None:
        return DEFAULT_LOUDNESS
    try:
        measured = json.loads(match.group(0))
        return round(float(measured["input_i"]), 2)
    except (ValueError, KeyError, TypeError):
        return DEFAULT_LOUDNESS


def silence_profile(path: Path, duration: float, noise_db: float = -40.0,
                    min_seconds: float = 0.3) -> tuple[float, float | None]:
    """Return a take's longest pause between words, in seconds, and its mean
    volume in dB (None when ffmpeg cannot read it). A pause touching the start
    or the end is padding, not a pause."""
    command = [
        "ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
        "-af", f"silencedetect=noise={noise_db}dB:d={min_seconds},volumedetect",
        "-f", "null", "-",
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False)
    except OSError:
        return 0.0, None
    starts = [float(found) for found in _SILENCE_START.findall(result.stderr)]
    ends = [float(found) for found in _SILENCE_END.findall(result.stderr)]
    longest = 0.0
    for start, end in zip(starts, ends + [duration] * (len(starts) - len(ends))):
        if start > EDGE_SECONDS and end < duration - EDGE_SECONDS:
            longest = max(longest, end - start)
    volume = _MEAN_VOLUME.search(result.stderr)
    if volume is None:
        return round(longest, 3), None
    mean = float("-inf") if volume.group(1) == "-inf" else float(volume.group(1))
    return round(longest, 3), mean


def normalize(source: Path, destination: Path, target_loudness: float) -> None:
    """Write a mono 44.1 kHz 64 kbps mp3 loudness-matched to the English
    file: the first sound track alone, with none of the source's tags or
    cover art, which a person's recording may carry (its date, its device)."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    filters = f"loudnorm=I={target_loudness:.2f}:TP=-1.5:LRA=11"
    command = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source),
        "-map",
        "0:a:0",
        "-map_metadata",
        "-1",
        "-af",
        filters,
        "-ac",
        "1",
        "-ar",
        "44100",
        "-c:a",
        "libmp3lame",
        "-b:a",
        "64k",
        str(destination),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0 or not destination.is_file():
        raise RuntimeError(f"ffmpeg failed for {source.name}: {result.stderr.strip()[:400]}")


def cut(source: Path, start: float, end: float | None, destination: Path) -> None:
    """Write `source`'s sound track from `start` to `end` seconds (its end
    when None) as an mp3, published whole: a video line's English
    (tools/voice/ui/catalog.py#english_audio)."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(f"{destination.stem}.{os.getpid()}.part.mp3")
    command = ["ffmpeg", "-hide_banner", "-nostats", "-loglevel", "error", "-y",
               "-ss", f"{start:.3f}", *(["-to", f"{end:.3f}"] if end is not None else []),
               "-i", str(source), "-vn", "-c:a", "libmp3lame", "-b:a", "128k", str(partial)]
    _run(command, f"cutting {source.name}")
    os.replace(partial, destination)


def _run(command: list[str], what: str) -> None:
    """Run one ffmpeg command, raising with its stderr when it fails."""
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed while {what}: {result.stderr.strip()[:400]}")


TAIL_SECONDS = 1.2
"""How long each of `apply_effect`'s `tails` rings."""


def tail_impulse(rate: int) -> str:
    """A filter graph source labelled [ir]: a reverb burst of seeded white
    noise, low-passed and fading out exponentially after a short swell, so
    every take of a voice gets the same tail."""
    return (f"anoisesrc=r={rate}:seed=7:d={TAIL_SECONDS}:a=1,lowpass=f=2500:p=1,"
            f"aeval='val(0)*exp(-t/0.25)*min(1\\,t/0.03)'[ir]")


def apply_effect(source: Path, destination: Path,
                 layers: Sequence[Sequence[float]] = ((0, 1.0),), gain: float = 1.0,
                 echoes: Sequence[Sequence[float]] = (), bands: Sequence[Sequence[float]] = (),
                 high_shelf: Sequence[float] | None = None,
                 tails: Sequence[Sequence[float]] = ()) -> None:
    """Write `source` mixed from `layers`, each a copy of it shifted that many
    semitones and kept at the clip's length, at its weight, then `gain`;
    then each of `echoes` (delay ms, gain) added; then each of `bands` (Hz,
    Q, dB) and `high_shelf` (Hz, dB) as EQ; then each of `tails` (delay ms,
    gain) added: the voice convolved with a smooth reverb burst
    (`tail_impulse`, at unit energy) and delayed, a washed-out echo where
    `echoes` gives a clean one. The vampire
    effect (catalog.BORROWED_EFFECT) and a character's `effect`
    (tools/voice/characters.py) are its keyword arguments. The layers keep the clip's length; the
    echoes ring on past its end by their longest delay, and the tails by
    theirs plus TAIL_SECONDS. The destination's extension picks the
    format; a wav is 32-bit float, so the mix does not clip before
    `normalize` levels it."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
         "stream=sample_rate", "-of", "default=noprint_wrappers=1:nokey=1", str(source)],
        capture_output=True, text=True, check=False)
    try:
        rate = int(probe.stdout.split()[0])
    except (IndexError, ValueError):
        raise RuntimeError(f"ffprobe read no sample rate from {source.name}") from None
    outputs = [f"s{index}" for index in range(len(layers))]
    chains: list[str] = []
    for index, (shift, _) in enumerate(layers):
        ratio = 2 ** (shift / 12)
        chain = (f"asetrate={rate * ratio},aresample={rate},atempo={1 / ratio}"
                 if shift else "anull")
        chains.append(f"[{outputs[index]}]{chain}[o{index}]")
    weights = " ".join(str(weight) for _, weight in layers)
    after = [f"volume={gain}"]
    if echoes:
        after.append("aecho=in_gain=1:out_gain=1:"
                     f"delays={'|'.join(str(delay) for delay, _ in echoes)}:"
                     f"decays={'|'.join(str(decay) for _, decay in echoes)}")
    after += [f"equalizer=f={hz}:t=q:w={q}:g={db}" for hz, q, db in bands]
    if high_shelf:
        after.append(f"highshelf=f={high_shelf[0]}:g={high_shelf[1]}")
    tail_parts: list[str] = []
    if tails:
        longest = max(delay for delay, _ in tails) / 1000 + TAIL_SECONDS
        after.append(f"apad=pad_dur={longest},asplit=2[dry][wet]")
        delayed = "".join(f"[t{index}]" for index in range(len(tails)))
        tail_parts = [
            tail_impulse(rate),
            f"[wet][ir]afir=irnorm=2:dry=1:wet=1,asplit={len(tails)}{delayed}",
            *(f"[t{index}]adelay={delay}:all=1,volume={tail_gain}[d{index}]"
              for index, (delay, tail_gain) in enumerate(tails)),
            f"[dry]{''.join(f'[d{index}]' for index in range(len(tails)))}"
            f"amix=inputs={len(tails) + 1}:normalize=0:duration=first",
        ]
    graph = ";".join([
        f"[0]asplit={len(layers)}{''.join(f'[{label}]' for label in outputs)}",
        *chains,
        f"{''.join(f'[o{index}]' for index in range(len(layers)))}"
        f"amix=inputs={len(layers)}:normalize=0:weights={weights},{','.join(after)}",
        *tail_parts,
    ])
    codec = ["-c:a", "pcm_f32le"] if destination.suffix == ".wav" else []
    _run(["ffmpeg", "-hide_banner", "-nostats", "-loglevel", "error", "-y",
          "-i", str(source), "-filter_complex", graph, *codec, str(destination)],
         "applying a voice effect")


def make_silence(destination: Path, seconds: float) -> None:
    """Write a mono 44.1 kHz 64 kbps mp3 holding that many seconds of silence."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    _run(
        [
            "ffmpeg", "-hide_banner", "-nostats", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", f"anullsrc=r={SAMPLE_RATE}:cl=mono",
            "-t", f"{seconds:.3f}",
            "-ac", "1", "-ar", str(SAMPLE_RATE),
            "-c:a", "libmp3lame", "-b:a", BITRATE,
            str(destination),
        ],
        "generating silence",
    )


def concat_with_gaps(
    sources: list[Path], destination: Path, gap: float = GAP_SECONDS
) -> None:
    """Join audio files with gaps after decoding each input independently."""
    if not sources:
        raise ValueError("concat_with_gaps needs at least one source")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="voice-sample-") as workdir:
        work = Path(workdir)
        silence = work / "silence.mp3"
        make_silence(silence, gap)
        ordered: list[Path] = []
        for index, source in enumerate(sources):
            if index:
                ordered.append(silence)
            ordered.append(source)
        inputs: list[str] = []
        filters: list[str] = []
        labels: list[str] = []
        for index, source in enumerate(ordered):
            inputs.extend(["-i", str(source)])
            label = f"a{index}"
            filters.append(
                f"[{index}:a]aresample={SAMPLE_RATE},"
                f"aformat=sample_fmts=fltp:channel_layouts=mono,"
                f"asetpts=PTS-STARTPTS[{label}]"
            )
            labels.append(f"[{label}]")
        filters.append(f"{''.join(labels)}concat=n={len(labels)}:v=0:a=1[out]")
        _run(
            [
                "ffmpeg", "-hide_banner", "-nostats", "-loglevel", "error", "-y",
                *inputs,
                "-filter_complex", ";".join(filters), "-map", "[out]",
                "-ac", "1", "-ar", str(SAMPLE_RATE),
                "-c:a", "libmp3lame", "-b:a", BITRATE,
                str(destination),
            ],
            "concatenating the voice sample",
        )
    if not destination.is_file():
        raise RuntimeError("ffmpeg wrote no voice sample")


class AudioCache:
    """Durations and English loudness keyed by relative path, persisted as JSON."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.Lock()
        # One writer at a time: concurrent generations share the temporary file.
        self._save_lock = threading.Lock()
        self._dirty = False
        self._entries: dict[str, dict[str, float]] = {}
        if path.is_file():
            try:
                with path.open(encoding="utf-8") as stream:
                    loaded: dict[str, Any] = json.load(stream)
            except (OSError, ValueError):
                loaded = {}
            for key, value in loaded.items():
                if isinstance(value, dict):
                    self._entries[key] = {
                        name: float(number)
                        for name, number in value.items()
                        if isinstance(number, (int, float))
                    }

    def get(self, key: str) -> dict[str, float]:
        """Return the cached measurements for a path (possibly empty)."""
        with self._lock:
            return dict(self._entries.get(key, {}))

    def put(self, key: str, **values: float) -> None:
        """Merge measurements for a path into the cache."""
        with self._lock:
            entry = self._entries.setdefault(key, {})
            entry.update(values)
            self._dirty = True

    def drop(self, key: str) -> None:
        """Forget a path's measurements (its file was deleted)."""
        with self._lock:
            if self._entries.pop(key, None) is not None:
                self._dirty = True

    def duration(self, key: str, path: Path) -> float | None:
        """Return the cached duration, measuring it once when missing."""
        cached = self.get(key).get("duration")
        if cached is not None:
            return cached
        measured = probe_duration(path)
        if measured is not None:
            self.put(key, duration=measured)
        return measured

    def loudness(self, key: str, path: Path) -> float:
        """Return the cached integrated loudness, measuring it once when missing."""
        cached = self.get(key).get("loudness")
        if cached is not None:
            return cached
        measured = measure_loudness(path)
        self.put(key, loudness=measured)
        return measured

    def warm_durations(self, items: list[tuple[str, Path]]) -> None:
        """Measure the missing durations of a group in parallel."""
        pending = [(key, path) for key, path in items if "duration" not in self.get(key)]
        if not pending:
            return
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            for key, measured in zip(
                (key for key, _ in pending),
                pool.map(probe_duration, (path for _, path in pending)),
            ):
                if measured is not None:
                    self.put(key, duration=measured)
        self.save()

    def save(self) -> None:
        """Write the cache back to disk when it changed."""
        with self._save_lock:
            with self._lock:
                if not self._dirty:
                    return
                snapshot = {key: dict(value) for key, value in sorted(self._entries.items())}
                self._dirty = False
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_name(self.path.name + ".tmp")
            with temporary.open("w", encoding="utf-8") as stream:
                json.dump(snapshot, stream, ensure_ascii=False, indent=1)
                stream.write("\n")
            os.replace(temporary, self.path)
