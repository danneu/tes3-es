#!/usr/bin/env python3
"""Every voiced line keeps the text its Spanish clip says (DECISIONS 388(3)).

The layer's voice provenance file stores, for each generated clip, the text
it was recorded from. A DialogueInfo whose sound path has such a clip must
say that text, compared as the voice tool compares it
(tools/voice/ui/catalog.py#normalize_voice_text, against
tools/voice/voice_stale.py#recorded_texts). The female twin of a split line
shares its male line's sound, so it is held to the male clip's text until
the owner makes its own clip; then it sits on its own path
(tools/tree/align.py#twin_sound_path) and is held to that clip. A twin on
its own path with no clip there is a problem too: no vanilla file stands
behind that path, so the player would hear nothing (DECISIONS 399(3)).

The fix for a mismatch is deleting the clip, not a keep row (DECISIONS
399(2)): the text wins and the line plays the English recording until the
owner voices it again. Each problem prints the command that does it
(tools/voice/clips.py).

Usage: python3 -m tools.checks.voice_text [--layer ID]
Reads the layer's own plugin directories, its voice provenance and its
`voice-text-keep` file (id, clip, note: a line knowingly left saying other
words than its clip). Prints one line per mismatch and per stale keep row,
then
    voice-text: N problems, K stale (J kept)
Exit 1 on any problem or stale row.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from tools.tree import align, keeps
from tools.voice.ui.catalog import normalize_voice_text
from tools.voice.voice_stale import clip_key, recorded_texts

KEEP_COLUMNS: tuple[str, ...] = ("id", "clip", "note")
# Most dialogue files hold no voiced line; this skips them before parsing.
VOICED = re.compile(r'"sound_path"\s*:\s*"[^"]')


@dataclass(frozen=True)
class Mismatch:
    """One voiced line whose text is not its clip's; `recorded` None for a
    twin on its own path with no clip there. `own` is the twin path of a
    female twin that plays its male line's clip: deleting that clip would
    take a right clip from the male line, so the fix is the twin's own."""
    id: str
    clip: str
    text: str
    recorded: str | None
    own: str = ""

    def line(self, layer: str) -> str:
        if self.own:
            return (f"voice-text: {self.id} {self.clip}\n  text  {self.text}\n"
                    f"  clip  {self.recorded}\n  fix: a female twin plays its male line's "
                    f"clip; voice it in `just voice-ui`, where promoting its clip moves it "
                    f"to {self.own} (DECISIONS 399(3))")
        if self.recorded is None:
            return (f"voice-text: {self.id} {self.clip}\n  a female twin on its own path with "
                    f"no clip there plays nothing\n  fix: promote its clip in `just voice-ui`, "
                    f"or put it back on its male line's path")
        return (f"voice-text: {self.id} {self.clip}\n  text  {self.text}\n"
                f"  clip  {self.recorded}\n  fix: delete the clip (DECISIONS 399(2)): "
                f"python3 -m tools.voice.clips drop --layer {layer} {self.id}")


def mismatches(dirs: list[Path], recorded: dict[str, tuple[str, str]]) -> list[Mismatch]:
    """The voiced lines of `dirs` whose normalized text differs from their
    clip's (`recorded`, as `recorded_texts` builds it), once per id and
    clip, and the female twins on their own path with no recorded clip
    there. The provenance stands for the file: promoting writes both and
    `tools/voice/clips.py#drop` deletes both, and a receipt hashes only the
    provenance."""
    out: list[Mismatch] = []
    seen: set[tuple[str, str]] = set()
    for directory in dirs:
        for path in sorted(directory.glob("*_Dialogue/*.json")):
            raw = path.read_text(encoding="utf-8")
            if not VOICED.search(raw):
                continue
            prev: dict[str, object] | None = None
            for rec in json.loads(raw):
                before, prev = prev, (rec if rec.get("type") == "DialogueInfo" else None)
                sound = str(rec.get("sound_path") or "")
                if rec.get("type") != "DialogueInfo" or not sound or align.deleted(rec):
                    continue
                key = clip_key(sound)
                found = recorded.get(key.lower())
                text = str(rec.get("text") or "")
                iid = str(rec.get("id") or "")
                where = ""
                if before is not None and align.player_sex_copy_of(rec, before) is not None:
                    where = align.twin_sound(rec, before)
                if where == "own" and found is None:
                    out.append(Mismatch(iid, key, text, None))
                    continue
                if found is None:
                    continue
                if (normalize_voice_text(text) != normalize_voice_text(found[0])
                        and (iid.lower(), key.lower()) not in seen):
                    seen.add((iid.lower(), key.lower()))
                    own = clip_key(align.twin_sound_path(sound)) if where == "male" else ""
                    out.append(Mismatch(iid, key, text, found[0], own))
    return out


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    provenance = layout.place(layer, "voice-provenance")
    recorded: dict[str, tuple[str, str]] = {}
    if provenance.is_file():
        with provenance.open(encoding="utf-8") as stream:
            recorded = recorded_texts(json.load(stream))
    kept = keeps.read(str(layout.place(layer, "voice-text-keep")), KEEP_COLUMNS)
    used: set[keeps.Key] = set()
    left: list[Mismatch] = []
    for found in mismatches(list(layout.plugin_dirs(layer)), recorded):
        hit = kept.match((found.id.lower(), found.clip.lower()))
        if hit is None:
            left.append(found)
        else:
            used.add(hit)
    stale = kept.stale(used)
    for found in left:
        print(found.line(layer))
    for row in stale:
        print(row.stale_line("voice-text"))
    print(f"voice-text: {len(left)} problems, {keeps.summary(len(stale), len(kept))}")
    return 1 if left or stale else 0


if __name__ == "__main__":
    sys.exit(main())
