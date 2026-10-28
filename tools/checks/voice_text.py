#!/usr/bin/env python3
"""Every voiced line keeps the text of the clip it owns (DEC-0399, DEC-0415).

The layer's voice provenance file stores, for each generated clip, the text
it was recorded from. A DialogueInfo whose sound path has such a clip must
say that text, compared as the voice tool compares it
(tools/voice/ui/catalog.py#normalize_voice_text, against
tools/voice/voice_stale.py#recorded_texts).

A line is held to the clip it owns (DEC-0415). A female twin that still
plays its male line's sound path owns no clip: it falls back to the male
clip, Spanish or English, and is held to nothing here; the `player-sex`
gate holds its text to the male line. Once the owner makes its own clip it
sits on its own path (tools/tree/align.py#twin_sound_path) and is held to
that clip. A twin on its own path with no clip there is a problem too: no
vanilla file stands behind that path, so the player would hear nothing
(DEC-0399(3)).

The twins of male lines that share one recording will share one clip on
the twin path (catalog.twin_entry), so they must read the same, compared
as above (tools/voice/ui/catalog.py#differing_texts, which the voice
UI's promote also uses). A group whose texts differ is a problem whether
its twins sit on the male path or their own. The rule lives here, not in
the `player-sex` gate, which loads no voice module; one comparison serves
this gate and the promote refusal
(tools/voice/ui/server.py#refuse_split_twins), so they cannot drift.

Lines of different topics that own one sound path (Hello and Intruder both
play Hlo_AM022) must read the same too, voiced or not: one take can say only
one text, and the voice UI shows one of them, so the other would fail the
moment the owner promoted it. The twins gate does not catch them, since it
groups lines by topic (tools/checks/twin_drift.py). A group is excused when
its clip has a no-speech mark or every text is a written cry (`is_cry`): no
take is made of a cry, which plays its English recording, and each copy's
spelling follows its own English (DEC-0538(3)).

The fix for a mismatch is deleting the clip, not a keep row (DEC-0399(2)):
the text wins and the line plays the English recording until the
owner voices it again. Each problem prints the command that does it
(tools/voice/clips.py). The command it prints is the module, which works
with or without a recipe (`just voice-drop` wraps it).

Every provenance entry has one shape (plan/261023-0940/I1): a no-speech
mark (tool "none") or a clip (tool `tools/voice/ui/store.py#CLIP_TOOLS`)
whose `review` says whether the owner has heard it
(`tools/voice/ui/store.py#REVIEWS`). Any other entry is a problem, which
no keep row excuses.

Rejected: making `voice-stale` the gate (it lists clips to regenerate,
one row per clip), and comparing with the synthesis `text` alone (a
respelled word would read as a mismatch).

Usage: python3 -m tools.checks.voice_text [--layer ID]
Reads the layer's own plugin directories, its voice provenance and its
`voice-text-keep` file (id, clip, note: a line knowingly left saying other
words than its clip). Prints one line per mismatch, per group of twins
that differ and per stale keep row, then
    voice-text: N problems, K stale (J kept)
Exit 1 on any problem or stale row.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.tree import align, keeps
from tools.voice.ui import store
from tools.voice.ui.catalog import differing_texts, normalize_voice_text
from tools.voice.voice_stale import clip_key, recorded_texts

KEEP_COLUMNS: tuple[str, ...] = ("id", "clip", "note")
# Most dialogue files hold no voiced line; this skips them before parsing.
VOICED = re.compile(r'"sound_path"\s*:\s*"[^"]')
# A written cry's word: a cluster no Spanish word ends or holds ("¡Arrgh!",
# "¡Oof!", "¡Aumph!", "Juah."), or a laugh of vowels and h ("¡Ja!", j read as h).
CRY_WORD = re.compile(r"\w*(?:gh|rr|ff|hh|mph)\w*|\w*[hf]|[aeiouh]+")

Record = dict[str, Any]


@dataclass(frozen=True)
class Mismatch:
    """One voiced line whose text is not the clip it owns; `recorded` None
    for a twin on its own path with no clip there."""
    id: str
    clip: str
    text: str
    recorded: str | None

    def line(self, layer: str) -> str:
        if self.recorded is None:
            return (f"voice-text: {self.id} {self.clip}\n  a female twin on its own path with "
                    f"no clip there plays nothing\n  fix: promote its clip in `just voice-ui`, "
                    f"or put it back on its male line's path")
        return (f"voice-text: {self.id} {self.clip}\n  text  {self.text}\n"
                f"  clip  {self.recorded}\n  fix: delete the clip (DEC-0399(2)): "
                f"python3 -m tools.voice.clips drop --layer {layer} {self.id}")


@dataclass
class TwinGroup:
    """The female twins whose male lines play one recording `male`: one
    clip on the twin path will serve them all. `texts` maps each twin id to
    its text."""
    male: str
    texts: dict[str, str] = field(default_factory=dict)

    def line(self) -> str:
        shown = "\n".join(f"  {iid}  {text}" for iid, text in self.texts.items())
        return (f"voice-text: the female twins of {self.male} say different things\n{shown}\n"
                f"  fix: make them read the same; they will share one clip on "
                f"{clip_key(align.twin_sound_path(self.male))} (DEC-0399(3))")


@dataclass
class ClipGroup:
    """The lines that own one sound path `clip`; `texts` maps each id to
    its text."""
    clip: str
    texts: dict[str, str] = field(default_factory=dict)

    def line(self) -> str:
        shown = "\n".join(f"  {iid}  {text}" for iid, text in self.texts.items())
        return (f"voice-text: the lines on {self.clip} say different things\n{shown}\n"
                f"  fix: make them read the same; one take says one text")


def is_cry(text: str) -> bool:
    """Whether a Spanish line only writes cries (`CRY_WORD`). A word with
    "rr" ("¡Corre!") reads as a cry too; a shared clip of such words alone
    is rare enough to accept. Rejected: twin_drift's `is_sound`, written
    for the English, which misses "¡Rarrrh!" and "¡Oof!"."""
    words = re.findall(r"[^\W\d_]+", text.lower().replace("j", "h"))
    return bool(words) and all(CRY_WORD.fullmatch(word) for word in words)


def file_mismatches(records: list[Record], recorded: dict[str, tuple[str, str]],
                    twins: dict[str, TwinGroup] | None = None,
                    owners: dict[str, ClipGroup] | None = None) -> list[Mismatch]:
    """The voiced lines of one dialogue file whose normalized text differs
    from the clip they own (`recorded`, as `recorded_texts` builds it), and
    the female twins on their own path with no recorded clip there. A twin
    on its male line's path owns no clip and is skipped (DEC-0415).
    Each twin is also added to `twins`, by its male line's folded clip key,
    and each line that owns its path to `owners`, by its folded clip key."""
    out: list[Mismatch] = []
    prev: Record | None = None
    for rec in records:
        before, prev = prev, (rec if rec.get("type") == "DialogueInfo" else None)
        sound = str(rec.get("sound_path") or "")
        if rec.get("type") != "DialogueInfo" or not sound or align.deleted(rec):
            continue
        key = clip_key(sound)
        text = str(rec.get("text") or "")
        iid = str(rec.get("id") or "")
        where = ""
        if before is not None and align.player_sex_copy_of(rec, before) is not None:
            where = align.twin_sound(rec, before)
            if twins is not None:
                male = clip_key(str(before.get("sound_path") or ""))
                twins.setdefault(male.lower(), TwinGroup(male)).texts[iid] = text
        if where == "male":
            continue
        if owners is not None:
            owners.setdefault(key.lower(), ClipGroup(key)).texts[iid] = text
        found = recorded.get(key.lower())
        if found is None:
            if where == "own":
                out.append(Mismatch(iid, key, text, None))
            continue
        if normalize_voice_text(text) != normalize_voice_text(found[0]):
            out.append(Mismatch(iid, key, text, found[0]))
    return out


def problems(dirs: list[Path], recorded: dict[str, tuple[str, str]],
             silent: set[str] = frozenset()  # type: ignore[assignment]
             ) -> tuple[list[Mismatch], list[TwinGroup | ClipGroup]]:
    """The mismatches of every voiced line of `dirs`, once per id and clip,
    and the groups of twins on one recording, or of lines on one sound
    path, that say different things. The
    provenance stands for the file: promoting writes both and
    `tools/voice/clips.py#drop` deletes both, and a receipt hashes only the
    provenance. Rejected: checking the clip file on disk, which no receipt
    would see."""
    out: list[Mismatch] = []
    seen: set[tuple[str, str]] = set()
    twins: dict[str, TwinGroup] = {}
    owners: dict[str, ClipGroup] = {}
    for directory in dirs:
        for path in sorted(directory.glob("*_Dialogue/*.json")):
            raw = path.read_text(encoding="utf-8")
            if not VOICED.search(raw):
                continue
            for found in file_mismatches(json.loads(raw), recorded, twins, owners):
                if (found.id.lower(), found.clip.lower()) not in seen:
                    seen.add((found.id.lower(), found.clip.lower()))
                    out.append(found)
    shared = [group for key, group in owners.items() if key not in silent
              and not all(is_cry(text) for text in group.texts.values())]
    split: list[TwinGroup | ClipGroup] = [
        group for group in [*twins.values(), *shared]
        if differing_texts(group.texts.values())]
    return out, split


def mismatches(dirs: list[Path], recorded: dict[str, tuple[str, str]]) -> list[Mismatch]:
    """The mismatches of `problems`, without the twin groups."""
    return problems(dirs, recorded)[0]


def shape_problems(provenance: dict[str, Any]) -> list[str]:
    """One line per provenance entry that is neither a no-speech mark nor a
    clip with a known review state (plan/261023-0940/I1). A mark may carry
    a review state, which must be a known one."""
    out: list[str] = []
    for path, entry in sorted(provenance.items()):
        if not isinstance(entry, dict):
            out.append(f"voice-text: {path}\n  provenance entry is not an object")
            continue
        tool = entry.get("tool")
        if tool == store.SKIP_TOOL:
            if "review" in entry and entry["review"] not in store.REVIEWS:
                out.append(f"voice-text: {path}\n  mark review {entry['review']!r} is not "
                           f"one of {sorted(store.REVIEWS)}")
            continue
        if tool not in store.CLIP_TOOLS:
            out.append(f"voice-text: {path}\n  provenance tool {tool!r} is neither "
                       f"{store.SKIP_TOOL!r} nor one of {sorted(store.CLIP_TOOLS)}")
        elif entry.get("review") not in store.REVIEWS:
            out.append(f"voice-text: {path}\n  clip review {entry.get('review')!r} is not "
                       f"one of {sorted(store.REVIEWS)}")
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
    shapes: list[str] = []
    if provenance.is_file():
        with provenance.open(encoding="utf-8") as stream:
            data = json.load(stream)
        recorded = recorded_texts(data)
        shapes = shape_problems(data)
    kept = keeps.read(str(layout.place(layer, "voice-text-keep")), KEEP_COLUMNS)
    used: set[keeps.Key] = set()
    left: list[Mismatch] = []
    silent = {key.lower() for key, entry in data.items() if isinstance(entry, dict)
              and entry.get("tool") == store.SKIP_TOOL} if provenance.is_file() else set()
    found_all, split = problems(list(layout.plugin_dirs(layer)), recorded, silent)
    for found in found_all:
        hit = kept.match((found.id.lower(), found.clip.lower()))
        if hit is None:
            left.append(found)
        else:
            used.add(hit)
    stale = kept.stale(used)
    for found in left:
        print(found.line(layer))
    for group in split:
        print(group.line())
    for row in stale:
        print(row.stale_line("voice-text"))
    for shape in shapes:
        print(shape)
    print(f"voice-text: {len(left) + len(split) + len(shapes)} problems, "
          f"{keeps.summary(len(stale), len(kept))}")
    return 1 if left or split or stale or shapes else 0


if __name__ == "__main__":
    sys.exit(main())
