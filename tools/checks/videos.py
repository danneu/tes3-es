#!/usr/bin/env python3
"""Core's video tables name real videos, whole lines and voices (plan/261107-1250/PO1).

Each `videos.tsv` row is one spoken line of a video under `$MW_DATA/Video`
(tools/video/table.py). A row is a problem when its video is no file
there, when another row has its video and line number, when its line is
not a whole number from 1 or its start not a number of seconds from 0,
when its start lies past the video's end, when a later line of its video
does not start later, when a field but the note is empty, or when its
character is no character with a voice in the layer's character table
(tools/voice/characters.py#has_voice, plan/261109-1221/PO6). A table that
will not parse is one problem.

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
import os
from pathlib import Path
import subprocess
import sys
from collections.abc import Callable

from tools.video import table
from tools.voice import characters

REQUIRED: tuple[str, ...] = ("video", "line", "start", "english", "spanish",
                             "english_source", "character")


def duration(video: Path) -> float:
    """A video's length in seconds, by ffprobe."""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(video)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def problems(lines: list[table.Line],
             video_root: Path | None, known: characters.Table,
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
        if line.character and not (line.character.isdigit() and characters.has_voice(
                known, int(line.character))):
            out.append(f"{name}\n  {line.character} is no character with a voice to speak with")
    for video, found in starts.items():
        ordered = sorted(found)
        for (before, early), (after, late) in zip(ordered, ordered[1:]):
            if late <= early:
                out.append(f"videos: {video} line {after}\n  starts at {late:g} s, "
                           f"not after line {before} ({early:g} s)")
    return out


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    part = layout.place(layer, "video")
    try:
        lines = table.read_lines(part)
    except ValueError as error:
        print(f"videos: {error}")
        print("videos: 1 problems, 0 lines")
        return 1
    found: list[str] = []
    if lines:
        data = os.environ.get("MW_DATA", "")
        known = characters.read([layout.place(item.id, "characters")
                                 for item in layout.ancestry(layer)])
        found = problems(lines, Path(data) / "Video" if data else None, known)
    for line in found:
        print(line)
    print(f"videos: {len(found)} problems, {len(lines)} lines")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
