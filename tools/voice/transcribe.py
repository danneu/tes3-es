"""Write down what an unscripted clip says (TOOL-0598).

`just transcribe <vo path>` sends one English recording under
`$MW_DATA/Sound/Vo` to ElevenLabs speech-to-text and writes the text into
the layer's `voice-unscripted` table (tools/voice/unscripted.py) as the
row's english, with `elevenlabs <model>` as its english_source; the other
columns stay as they were, and a new row leaves them empty for a person to
fill. It refuses a clip a record or Say line plays: that clip's English is
its record's, or a `said.tsv` row's (DEC-0538).

Usage: python3 -m tools.voice.transcribe <vo path> [--layer ID]
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys

from tools.repo import ROOT
from tools.voice import unscripted
from tools.voice.ui import catalog, eleven


class Refused(ValueError):
    """A clip the tool will not transcribe; the message says why."""


def transcribe(table: Path, vo_root: Path, path: str, played: set[str],
               client: eleven.ElevenClient) -> unscripted.Row:
    """Transcribe the clip at `path` under `vo_root`, write its row to
    `table` and return the row. `played` is the join keys of the clips
    records play (tools/voice/ui/catalog.py#played_keys). Raise Refused for
    a clip that is no file or that a record plays, ValueError for a table
    that will not parse."""
    audio = vo_root / path
    if not audio.is_file():
        raise Refused(f"{path}: no such file in the English VO tree ({vo_root})")
    if catalog.join_key(path) in played:
        raise Refused(f"{path}: a record or Say line plays this clip; its English is the "
                      f"record's, or a said.tsv row's")
    # Read before the call, so a table that will not parse spends nothing.
    rows = unscripted.read(table)
    text = client.speech_to_text(audio.name, audio.read_bytes())
    rows = unscripted.set_english(rows, path, text, f"elevenlabs {eleven.STT_MODEL}")
    unscripted.write(table, rows)
    folded = path.casefold()
    return next(row for row in rows if row.path.casefold() == folded)


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("path", help="the clip under Sound/Vo, as voice-ui shows it")
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    data = os.environ.get("MW_DATA", "")
    if not data:
        print('transcribe: MW_DATA is not set; point it at the English "Data Files"',
              file=sys.stderr)
        return 1
    layout = tree()
    layer = layout.layer(args.layer).id
    plugins = [(plugin.master, directory) for plugin, directory in
               zip(layout.layer(layer).plugins, layout.plugin_dirs(layer))]
    table = layout.place(layer, "voice-unscripted")
    client = eleven.ElevenClient(eleven.api_key(ROOT))
    try:
        row = transcribe(table, Path(data) / "Sound" / "Vo", args.path,
                         catalog.played_keys(plugins), client)
    except (ValueError, eleven.ElevenError) as error:
        print(f"transcribe: {error}", file=sys.stderr)
        return 1
    print(row.english)
    print(f"transcribe: wrote {row.path} to {table}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
