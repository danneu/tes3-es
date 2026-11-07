#!/usr/bin/env python3
"""Core's video tables name real videos, whole lines and voices (plan/261107-1250/PO1).

Each `videos.tsv` row is one spoken line of a video under `$MW_DATA/Video`
(tools/video/table.py). A row is a problem when its video is no file
there, when another row has its video and line number, when its line is
not a whole number from 1 or its start not a number of seconds from 0,
when its start lies past the video's end, when a later line of its video
does not start later, when a field but the note is empty, or when its
voice names a group with no voice in `voices` (after `voice_from`,
tools/voice/tones.py#has_voice). A video with lines is a problem without a
`mix.tsv` row whose voice loudness is a number. A table that will not
parse is one problem.

With rows to check and no MW_DATA, the check fails, as `unscripted` does:
it cannot see the videos. ffprobe gives a video's length. Missing tables
pass.

Usage: python3 -m tools.checks.videos [--layer ID]
Prints one line per problem, then
    videos: N problems, M lines
Exit 1 on any problem.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from collections.abc import Callable

from tools.video import table
from tools.voice import tones

REQUIRED: tuple[str, ...] = ("video", "line", "start", "english", "spanish",
                             "english_source", "voice")


def duration(video: Path) -> float:
    """A video's length in seconds, by ffprobe."""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(video)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def problems(lines: list[table.Line], mixes: list[table.Mix],
             video_root: Path | None, voices: dict[str, dict[str, object]],
             length: Callable[[Path], float] = duration) -> list[str]:
    """One line per problem; `video_root` None when MW_DATA is unknown."""
    out: list[str] = []
    if lines and video_root is None:
        out.append("videos: MW_DATA is not set; the check reads the videos under Video")
    lengths: dict[str, float | None] = {}
    seen: set[tuple[str, int]] = set()
    starts: dict[str, list[tuple[int, float]]] = {}
    for line in lines:
        name = f"videos: {line.video or '(no video)'} line {line.line or '?'}"
        empty = [column for column in REQUIRED if not getattr(line, column)]
        if empty:
            out.append(f"{name}\n  empty {', '.join(empty)}")
        if video_root is not None and line.video and line.video not in lengths:
            source = video_root / line.video
            lengths[line.video] = length(source) if source.is_file() else None
            if lengths[line.video] is None:
                out.append(f"{name}\n  no such video in {video_root}")
        number = int(line.line) if line.line.isdigit() and int(line.line) > 0 else None
        if line.line and number is None:
            out.append(f"{name}\n  the line must be a whole number from 1")
        try:
            start: float | None = table.seconds(line.start)
            if start is not None and start < 0:
                raise ValueError
        except ValueError:
            start = None
            if line.start:
                out.append(f"{name}\n  the start must be a number of seconds from 0")
        if number is not None:
            if (line.video, number) in seen:
                out.append(f"{name}\n  another row has this video and line")
            seen.add((line.video, number))
            if start is not None:
                starts.setdefault(line.video, []).append((number, start))
        end = lengths.get(line.video)
        if start is not None and end is not None and start >= end:
            out.append(f"{name}\n  starts at {start:g} s, past the video's end ({end:g} s)")
        if line.voice and not tones.has_voice(line.voice, voices):
            out.append(f"{name}\n  {line.voice} has no voice to speak with")
    for video, found in starts.items():
        ordered = sorted(found)
        for (before, early), (after, late) in zip(ordered, ordered[1:]):
            if late <= early:
                out.append(f"videos: {video} line {after}\n  starts at {late:g} s, "
                           f"not after line {before} ({early:g} s)")
    mixed: dict[str, table.Mix] = {mix.video: mix for mix in mixes}
    for video in dict.fromkeys(line.video for line in lines if line.video):
        mix = mixed.get(video)
        try:
            if mix is None:
                raise ValueError
            table.seconds(mix.voice_lufs)
        except ValueError:
            out.append(f"videos: {video}\n  needs a mix.tsv row whose voice_lufs is a number")
    return out


def read_voices(paths: list[Path]) -> dict[str, dict[str, object]]:
    """The voice groups of `voices` files, the later file winning."""
    found: dict[str, dict[str, object]] = {}
    for path in paths:
        if path.is_file():
            found.update(json.loads(path.read_text(encoding="utf-8")).get("groups", {}))
    return found


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    part = layout.place(layer, "video")
    try:
        lines, mixes = table.read_lines(part), table.read_mixes(part)
    except ValueError as error:
        print(f"videos: {error}")
        print("videos: 1 problems, 0 lines")
        return 1
    found: list[str] = []
    if lines:
        data = os.environ.get("MW_DATA", "")
        voices = read_voices([layout.place(item.id, "voices")
                              for item in layout.ancestry(layer)])
        found = problems(lines, mixes, Path(data) / "Video" if data else None, voices)
    for line in found:
        print(line)
    print(f"videos: {len(found)} problems, {len(lines)} lines")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
