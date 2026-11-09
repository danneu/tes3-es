#!/usr/bin/env python3
"""Delete Spanish voice clips, and move voiced female twins between paths.

DEC-0399: when a voiced line and its Spanish clip disagree, the text
wins. The clip and its provenance entry are deleted, the line plays the
original English recording again, and `just voice-ui` lists it as a line to
voice. A voiced female twin plays its male line's clip until the owner
makes its own; promoting one moves the twin to its own path
(`tools/tree/align.py#twin_sound_path`), and deleting that clip moves it
back, so a woman never hears silence where no file stands.

Usage:
    python3 -m tools.voice.clips drop [--layer ID] [--dry-run] <target>...
    python3 -m tools.voice.clips prune [--layer ID] [--dry-run]

A target is a DialogueInfo id (its sound path names the clip) or a clip key
as the voice-text gate prints it (a/m/Hlo_AM017.mp3). `drop` deletes the
Spanish file, its provenance entry, the voice UI's candidate the clip was
promoted from and its cached duration, moves back any twin that sat on the
clip, and prints the other lines that played it: they lose it too. The
clip's direction and hinted text go back into the line's `voice-tones` row
first, so a re-voice starts from the tags and hints the owner promoted, not
from the last take generated (`restore_take`).

`prune` deletes every take waiting in review whose text no longer matches
any line it could be promoted for, compared as the voice-text gate
compares (tools/voice/ui/catalog.py#normalize_voice_text): a take says
its line's old words once the line is edited, and promoting it would fail
that gate. Run it after any pass that edits voiced lines. A promoted
take is left to `drop`, and a take of a path no line plays is left alone.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.tree import align
from tools.tree.atomic import atomic_text
from tools.voice import lines as layer_lines
from tools.voice import hints, tones
from tools.voice.lines import RecordFile
from tools.voice.ui import audio, catalog, store
from tools.voice.voice_stale import clip_key

Record = dict[str, Any]


def fold(key: str) -> str:
    return clip_key(key).casefold()


@dataclass
class Line:
    """One voiced DialogueInfo, where it sits, and the male line it is the
    female twin of (None for any other line)."""
    file: Path
    records: list[Record]
    pos: int
    male: Record | None
    writable: bool = True

    @property
    def rec(self) -> Record:
        return self.records[self.pos]

    @property
    def id(self) -> str:
        return str(self.rec.get("id") or "")

    @property
    def sound(self) -> str:
        return str(self.rec.get("sound_path") or "")

    def male_sound(self) -> str:
        return str(self.male.get("sound_path") or "") if self.male is not None else ""


def voiced_lines(files: Iterable[RecordFile]) -> list[Line]:
    """Every live DialogueInfo of `files` (tools/voice/lines.py#record_files)
    that has a sound path."""
    out: list[Line] = []
    for item in files:
        path, records = item.path, item.records
        prev: Record | None = None
        for pos, rec in enumerate(records):
            if rec.get("type") != "DialogueInfo":
                prev = None
                continue
            if rec.get("sound_path") and not align.deleted(rec):
                male = prev if align.player_sex_copy_of(rec, prev) is not None else None
                out.append(Line(path, records, pos, male, item.writable))
            prev = rec
    return out


def write_records(path: Path, records: list[Record]) -> None:
    """A plugin file in the tree's own format (tools/checks/player_sex.py#write_json),
    published whole: a kill mid-write leaves the old file (plan/261023-0940/D14)."""
    with atomic_text(path) as stream:
        json.dump(records, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def move_twins(lines: list[Line], male_key: str, own: bool) -> list[Line]:
    """Put every female twin whose male line plays `male_key` on its own
    path (`own`) or back on the male path, and write the files; return the
    twins moved."""
    moved: list[Line] = []
    for line in lines:
        if line.male is None or fold(line.male_sound()) != fold(male_key):
            continue
        target = align.twin_sound_path(line.male_sound()) if own else line.male_sound()
        if line.sound != target:
            if not line.writable:
                raise ValueError(f"{line.id} is a mod layer's line; its build places its twin")
            line.rec["sound_path"] = target
            moved.append(line)
    for path in dict.fromkeys(line.file for line in moved):
        write_records(path, next(line.records for line in moved if line.file == path))
    return moved


def find_file(root: Path, key: str) -> Path | None:
    """The file under `root` that `key` names, its case folded as the engine
    folds it, or None. The tree keeps the English tree's spelling, which a
    record's sound path need not share."""
    here = root
    for part in clip_key(key).split("/"):
        if not here.is_dir():
            return None
        match = next((child for child in sorted(here.iterdir())
                      if child.name.casefold() == part.casefold()), None)
        if match is None:
            return None
        here = match
    return here if here.is_file() else None


def provenance_key(provenance: dict[str, Any], key: str) -> str | None:
    """The provenance entry's own spelling of `key`, or None."""
    want = fold(key)
    return next((name for name in provenance if fold(name) == want), None)


def take_row(made: dict[str, Any] | None) -> tuple[str, str] | None:
    """The direction and hinted text a line keeps from its promoted take
    (tools/voice/hints.py): the take's direction followed by the hints its
    text starts with, "" for none, and the rest of its text while that
    holds a hint, else "". None for an entry that is no generated take (a
    hand-made clip, a no-speech mark), whose line keeps the row it has."""
    cut = hints.take_split(made)
    if made is None or cut is None:
        return None
    return (hints.direction_with(str(made.get("direction") or ""), cut.leading),
            hints.hinted_rest(cut))


def restore_take(tones_path: Path, path: str,
                 made: dict[str, Any] | None) -> tuple[str, str] | None:
    """Write the direction and hinted text of the take `made` records into
    `path`'s row of the `voice-tones` table at `tones_path` (`take_row`), so
    the line's next take starts from the promoted tags and hints; return
    them, or None when `made` is no generated take and the row is left
    alone."""
    row = take_row(made)
    if row is not None:
        tones.set_override(tones_path, path, direction=row[0], hinted=row[1])
    return row


@dataclass
class Dropped:
    """What `drop` did for one clip."""
    key: str
    file: Path | None
    entry: bool
    candidate: bool
    moved: list[Line]
    others: list[Line]
    # Twins on the clip a mod layer's build placed: its next build moves
    # them back (tools/mods/generate.py#Generator.split).
    rebuilt: list[Line] = field(default_factory=list)
    # The promoted direction and hinted text written back to the line's
    # tones row (with `tones_path`; a dry run reports what it would write),
    # None if none.
    direction: str | None = None
    hinted: str | None = None


def resolve(target: str, lines: list[Line]) -> str:
    """The clip key a target names: a clip key as given, or the sound path of
    the DialogueInfo with that id. Raises ValueError when no line has it."""
    if "/" in target or "\\" in target or target.lower().endswith((".mp3", ".wav")):
        return clip_key(target)
    named = [line for line in lines if line.id.lower() == target.lower()]
    if not named:
        raise ValueError(f"no voiced DialogueInfo {target}")
    if any(line.male is not None and align.twin_sound(line.rec, line.male) == "male"
           for line in named):
        raise ValueError(f"{target} is a female twin playing its male line's clip; voice "
                         "it in `just voice-ui`, or drop by the male id or the clip key")
    found = {clip_key(line.sound) for line in named}
    if len({fold(key) for key in found}) > 1:
        raise ValueError(f"{target} names lines on {len(found)} clips: " + ", ".join(sorted(found)))
    return sorted(found)[0]


def drop(key: str, lines: list[Line], audio_root: Path, clips: store.Store,
         cache: audio.AudioCache | None = None, dry_run: bool = False,
         tones_path: Path | None = None) -> Dropped:
    """Delete one clip with everything that would bring it back (module
    doc): the file, its provenance entry, the candidate it was promoted
    from and its cached duration. A twin on the clip goes back to its male
    line's path. With `tones_path`, the clip's direction and hinted text are
    first written back to its line's row there (`restore_take`)."""
    name = provenance_key(clips.provenance(), key)
    entry = clips.provenance_for(name) if name is not None else None
    file = find_file(audio_root, key)
    candidate = str(entry.get("candidate") or "") if entry else ""
    users = [line for line in lines if fold(line.sound) == fold(key)]
    own = [line for line in users if line.male is not None
           and align.twin_sound(line.rec, line.male) == "own"]
    others = [line for line in users if line not in own]
    rebuilt = [line for line in own if not line.writable]
    own = [line for line in own if line.writable]
    if dry_run:
        kept = (name is not None and store.is_candidate_id(candidate)
                and clips.candidate_files(name, candidate)[2].is_file())
        row = take_row(entry) if tones_path is not None else None
        return Dropped(name or key, file, name is not None, kept, own, others, rebuilt,
                       *(row or (None, None)))
    row = None
    if tones_path is not None and name is not None:
        row = restore_take(tones_path, name, entry)
    if file is not None:
        file.unlink()
        for parent in file.parents:
            if parent == audio_root or not parent.is_relative_to(audio_root) \
                    or any(parent.iterdir()):
                break
            parent.rmdir()
    removed = False
    if name is not None:
        if store.is_candidate_id(candidate):
            removed = clips.delete_candidate(name, candidate)
        clips.drop_provenance(name)
    if cache is not None:
        cache.drop(f"es:{catalog.join_key(key)}")
    moved: list[Line] = []
    for male in dict.fromkeys(line.male_sound() for line in own):
        moved += move_twins(lines, male, own=False)
    return Dropped(name or key, file, name is not None, removed, moved, others, rebuilt,
                   *(row or (None, None)))


def line_texts(lines: list[Line]) -> dict[str, set[str]]:
    """Folded clip key -> the normalized texts a take on that path may say:
    each line's own path, and a female twin's twin path
    (align.twin_sound_path), where its own take is made whichever path it
    plays now."""
    out: dict[str, set[str]] = {}
    for line in lines:
        text = catalog.normalize_voice_text(str(line.rec.get("text") or ""))
        keys = [line.sound] if line.male is None else [
            line.sound, align.twin_sound_path(line.male_sound())]
        for key in keys:
            out.setdefault(fold(key), set()).add(text)
    return out


def stale_takes(lines: list[Line], clips: store.Store) -> list[tuple[str, str, str]]:
    """(clip key, candidate id, its text) for every unpromoted take whose
    text matches no line of its path (module doc)."""
    texts = line_texts(lines)
    out: list[tuple[str, str, str]] = []
    root = clips.candidate_root
    if not root.is_dir():
        return out
    for meta_path in sorted(root.rglob("*.json")):
        if not store.is_candidate_id(meta_path.stem):
            continue
        key = meta_path.parent.relative_to(root).as_posix() + ".mp3"
        wanted = texts.get(fold(key))
        if wanted is None:
            continue
        meta = store.read_json(meta_path, {})
        said = meta.get("source_text", meta.get("text"))
        if not isinstance(said, str):
            continue
        promoted = (clips.provenance_for(key) or {}).get("candidate")
        if meta_path.stem != promoted and catalog.normalize_voice_text(said) not in wanted:
            out.append((key, meta_path.stem, said))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("command", choices=("drop", "prune"))
    parser.add_argument("targets", nargs="*", help="drop: DialogueInfo ids or clip keys")
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--dry-run", action="store_true", help="report, change nothing")
    args = parser.parse_args(argv)
    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    try:
        lines = voiced_lines(layer_lines.record_files(layout, layer))
    except layer_lines.StaleBuild as error:
        print(f"voice clips: {error}; nothing changed", file=sys.stderr)
        return 1
    work = layout.tmp(layer)
    clips = store.Store(work, layout.place(layer, "characters"),
                        layout.place(layer, "voice-provenance"))
    if args.command == "prune":
        stale = stale_takes(lines, clips)
        for key, candidate, said in stale:
            if not args.dry_run:
                clips.delete_candidate(key, candidate)
            print(f"voice clips: {'would delete' if args.dry_run else 'deleted'} "
                  f"{key} take {candidate}: {said}")
        print(f"voice clips: {len(stale)} takes no longer match their line")
        return 0
    if not args.targets:
        parser.error("drop needs at least one target")
    try:
        keys = list(dict.fromkeys(resolve(target, lines) for target in args.targets))
    except ValueError as error:
        print(f"voice clips: {error}; nothing changed", file=sys.stderr)
        return 1
    seen: set[str] = set()
    cache = audio.AudioCache(work / "voice-audio-cache.json")
    verb = "would drop" if args.dry_run else "dropped"
    for key in keys:
        if fold(key) in seen:
            continue
        seen.add(fold(key))
        done = drop(key, lines, layout.place(layer, "audio"), clips, cache, args.dry_run,
                    layout.place(layer, "voice-tones"))
        if done.file is None and not done.entry:
            print(f"voice clips: {key} has no Spanish clip")
            continue
        print(f"voice clips: {verb} {done.key}"
              + ("" if done.file else " (no file)") + ("" if done.entry else " (no provenance)")
              + (", its promoted candidate" if done.candidate else ""))
        if done.direction is not None:
            print(f"  direction back in voice-tones: {done.direction or '(none)'}")
        if done.hinted:
            print(f"  hinted text back in voice-tones: {done.hinted}")
        for line in done.moved:
            print(f"  twin {line.id} back on {line.male_sound()}")
        for line in done.others:
            print(f"  plays English again: {line.id}")
        for line in done.rebuilt:
            print(f"  twin {line.id}: run `just build {layer}` to move it back")
    cache.save()
    return 0


if __name__ == "__main__":
    sys.exit(main())
