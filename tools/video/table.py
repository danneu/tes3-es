"""The lines and mix settings of the videos core voices (plan/261107-1250/D1, D2).

Some of the game's speech plays only as a video's sound track: Azura in the
Cavern of the Incarnate (`mw_cavern.bik`) and on the boat, with Jiub after
her (`mw_intro.bik`). Core's `video` part holds, per such video, its spoken
lines in `videos.tsv`, its mix settings in `mix.tsv` and each line's
promoted clip (`clip_path`); nothing derived from the game's files is
committed. voice-ui voices a line like any other
(plan/261107-1250/D4), and `just build` makes the video once every line
has a clip (plan/261107-1250/D7).

A line's English is what the original sound track says, checked against an
outside text where one exists (plan/261107-1250/D3); its `voice` is the
voice group that speaks it unless a `voice-tones` row picks another
(tools/voice/tones.py#resolve). The `videos` check holds the tables
(tools/checks/videos.py).

This module only reads the tables and names the part's files, so the
check, voice-ui and the build read them one way.
"""
from __future__ import annotations

from dataclasses import dataclass, fields
from pathlib import Path, PurePosixPath
from typing import TypeVar

# The voice-ui path prefix of a video line: `Video/<video stem>/<line>.mp3`.
PREFIX = "Video/"
CLIP_SUFFIX = ".mp3"


@dataclass(frozen=True)
class Line:
    """One spoken line: `video` the file name under `Video/` (mw_cavern.bik),
    `line` its number in the video, `start` where it begins in seconds,
    `english` what the original says, `spanish` its Spanish,
    `english_source` who wrote the English down and what it was checked
    against, `voice` the voice group that speaks it, and a free `note`."""
    video: str
    line: str
    start: str
    english: str
    spanish: str
    english_source: str
    voice: str
    note: str = ""

    @property
    def stem(self) -> str:
        return PurePosixPath(self.video).stem

    @property
    def path(self) -> str:
        """The line's path in voice-ui, its key with the clip suffix."""
        return f"{PREFIX}{self.stem}/{self.line}{CLIP_SUFFIX}"


@dataclass(frozen=True)
class Mix:
    """How one video's sound track is mixed: `voice_lufs` the integrated
    loudness its voice track is brought to (the original voice's), and a
    free `note`."""
    video: str
    voice_lufs: str
    note: str = ""


LINE_HEADER: tuple[str, ...] = tuple(field.name for field in fields(Line))
MIX_HEADER: tuple[str, ...] = tuple(field.name for field in fields(Mix))

Row = TypeVar("Row", Line, Mix)


def _read(table: Path, kind: type[Row]) -> list[Row]:
    header = tuple(field.name for field in fields(kind))
    if not table.is_file():
        return []
    lines = table.read_text(encoding="utf-8").splitlines()
    if not lines or tuple(lines[0].split("\t")) != header:
        raise ValueError(f"{table}:1: the header must be {' '.join(header)}")
    rows: list[Row] = []
    for number, text in enumerate(lines[1:], 2):
        if not text.strip():
            continue
        cells = text.split("\t")
        if len(cells) != len(header):
            raise ValueError(f"{table}:{number}: {len(cells)} fields, the header has "
                             f"{len(header)}")
        rows.append(kind(*(cell.strip() for cell in cells)))
    return rows


def read_lines(part: Path) -> list[Line]:
    """The part's `videos.tsv` rows in file order; [] when the file is
    missing. A field is taken as written, but for its outer spaces. Raise
    ValueError naming the line for a header other than `LINE_HEADER` or a
    row of another width."""
    return _read(part / "videos.tsv", Line)


def read_mixes(part: Path) -> list[Mix]:
    """The part's `mix.tsv` rows, read as `read_lines` reads its table."""
    return _read(part / "mix.tsv", Mix)


def clip_path(part: Path, path: str) -> Path:
    """Where the promoted clip of the video line at voice-ui `path` lives:
    `<video stem>/<line>.mp3` in the part. Raise ValueError for a path that
    is not a video line's."""
    if not is_video_path(path):
        raise ValueError(f"{path} is not a video line")
    return part / path[len(PREFIX):]


def is_video_path(path: str) -> bool:
    """True for a voice-ui path of a video line."""
    return path.replace("\\", "/").casefold().startswith(PREFIX.casefold())


def seconds(text: str) -> float:
    """A start or loudness field as a number; ValueError when it is none."""
    return float(text)
