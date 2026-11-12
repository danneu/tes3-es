"""Install an actor's recording as a line's Spanish clip, or count the clips by kind.

`install <clip> <file>` publishes the recording
(`tools/voice/ui/server.py#State.install_recording`); the clip is named as
voice-ui shows it (`Misc/Yagrum_1.mp3`). With no command, it prints how many
clips each kind made (`tools/voice/ui/store.py#CLIP_TOOLS`) and lists the
actors' recordings, per layer.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys
from typing import Any

from tools.voice.ui import server, store


def kinds(provenance: dict[str, Any]) -> Counter[str]:
    """How many clips each kind made; a no-speech mark is not a clip."""
    return Counter(str(entry.get("tool")) for entry in provenance.values()
                   if isinstance(entry, dict) and entry.get("tool") in store.CLIP_TOOLS)


def recordings(provenance: dict[str, Any]) -> list[str]:
    """The paths of the actors' recordings, sorted."""
    return sorted(path for path, entry in provenance.items()
                  if isinstance(entry, dict) and entry.get("tool") == store.ACTOR_TOOL)


def report(layer: str, provenance: dict[str, Any]) -> list[str]:
    """A layer's counts by kind, then its recordings."""
    counted = kinds(provenance)
    total = sum(counted.values())
    lines = [f"voice-actor: {layer}: {total} clips: "
             + ", ".join(f"{counted[kind]} {kind}" for kind in sorted(store.CLIP_TOOLS))]
    lines += [f"  {path}" for path in recordings(provenance)]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(dest="command")
    installing = commands.add_parser("install", help="publish a recording as a line's clip")
    installing.add_argument("clip", help="the line's clip path, as voice-ui shows it")
    installing.add_argument("file", type=Path, help="the recording, in any format ffmpeg reads")
    args = parser.parse_args(argv)
    if args.command != "install":
        from tools.layout import tree
        layout = tree()
        for layer in layout.ordered():
            found = store.read_json(layout.place(layer.id, "voice-provenance"), {})
            if found:
                print("\n".join(report(layer.id, found)))
        return 0
    state = server.State(server.REPO_ROOT, server.mw_data_dir(), tool="voice-actor")
    try:
        done = state.install_recording(args.clip, args.file)
    except (server.ApiError, RuntimeError) as error:  # a refusal, or ffmpeg could not read it
        print(f"voice-actor: {error}", file=sys.stderr)
        return 1
    print(f"voice-actor: {done['path']} is now the recording "
          f"({done['duration_es']} s); hear it in voice-ui and check it says: {done['spanish']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
