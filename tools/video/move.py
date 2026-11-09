"""Move a VO clip's takes onto a video line (plan/261107-1250/D6, PO7).

The cavern's speech was first voiced on `Misc/A2-6_Azura_01.mp3`, an mp3
the game never plays, through `voice-unscripted` (TOOL-0598). Its line now
lives in core's video table (tools/video/table.py). `move` carries the
clip's work over to the video line's path: every take (raw, normalized
and metadata files), a promoted clip with its provenance entry, and the
clip itself into the video part. A no-speech mark is not carried. The old
path then gets a no-speech mark whose reason names the video, so voice-ui
stops asking for it.

Usage: python3 -m tools.video.move <vo path> <video line path> --reason TEXT [--layer ID]
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import shutil
import sys
from pathlib import Path

from tools.voice.ui import store


@dataclass(frozen=True)
class Moved:
    takes: int  # take files moved
    promoted: bool  # a promoted clip and its provenance moved


def move(clips: store.Store, old: str, new: str, old_clip: Path, new_clip: Path) -> Moved:
    """Move `old`'s takes, promoted clip and its provenance to `new`, its
    clip from `old_clip` to `new_clip`. Raise ValueError when `new` already
    has a clip or provenance, so nothing of it is overwritten."""
    if new_clip.exists() or clips.provenance_for(new) is not None:
        raise ValueError(f"{new} already has a clip or provenance; nothing moved")
    source, target = clips.candidate_dir(old), clips.candidate_dir(new)
    takes = 0
    if source.is_dir():
        target.mkdir(parents=True, exist_ok=True)
        for file in sorted(source.iterdir()):
            if (target / file.name).exists():
                raise ValueError(f"{target / file.name} exists; nothing more moved")
            shutil.move(file, target / file.name)
            takes += 1
        source.rmdir()
    made = clips.provenance_for(old)
    promoted = made is not None and made.get("tool") in store.CLIP_TOOLS
    if promoted and made is not None:
        if old_clip.is_file():
            new_clip.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(old_clip, new_clip)
        clips.set_provenance(new, made)
        clips.drop_provenance(old)
    return Moved(takes, promoted)


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    from tools.video import table
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("old", help="the VO clip's path, as voice-ui shows it")
    parser.add_argument("new", help="the video line's path, Video/<video stem>/<line>.mp3")
    parser.add_argument("--reason", required=True, help="the old path's no-speech reason")
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    clips = store.Store(layout.tmp(layer), layout.place(layer, "characters"),
                        layout.place(layer, "voice-provenance"))
    part = layout.place(layer, "video")
    if args.new not in {line.path for line in table.read_lines(part)}:
        print(f"video move: {args.new} is no line of {part / 'videos.tsv'}", file=sys.stderr)
        return 1
    old_clip = layout.place(layer, "audio") / args.old
    try:
        moved = move(clips, args.old, args.new, old_clip, table.clip_path(part, args.new))
        clips.mark_skip(args.old, args.reason, old_clip)
    except (ValueError, store.SkipConflict) as error:
        print(f"video move: {error}", file=sys.stderr)
        return 1
    print(f"video move: {args.old} -> {args.new}: {moved.takes} take files"
          + (", the promoted clip" if moved.promoted else "") + "; old path marked no speech")
    return 0


if __name__ == "__main__":
    sys.exit(main())
