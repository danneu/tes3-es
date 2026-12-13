#!/usr/bin/env python3
"""Write, re-pin or drop a record's note after a deliberate edit.

Usage:
    python3 -m tools.edit.notes pin  <type> <id> [--topic T] [--layer L]
    python3 -m tools.edit.notes set  <type> <id> <text> [--topic T] [--layer L]
    python3 -m tools.edit.notes drop <type> <id> [--topic T] [--layer L]

`pin` confirms the record's note still holds for the text it now
justifies: it writes a fresh `_note_pin` (tools/tree/notes.py). Re-read
the note against the English and Spanish of the record and its copies
first, since that is what the pin certifies. `set` writes the note and
its pin, `drop` removes both. A DialogueInfo id is unique only inside
its topic, so a reused id needs --topic. `set` and `pin` write the copy
in the plugin that loads first, which owns the note
(tools/tree/notes.py#first_copy); `drop` clears every copy. The note
belongs to its chain's original line: naming a copy (a female twin, a
speaker-sex copy) is refused with the owner's id. The pin reads the
English from the layer's aligned table, so run `just align` after an
edit first. On a mod layer the note is the store record's `_note`
(tools/mods/store.py), which carries no pin: `set` and `drop` write it,
and a record the store does not hold takes none.
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from tools.layout import Tree, tree
from tools.tree import notes
from tools.tree.notes import English, Record


class NoteError(ValueError):
    """The command names no record, or one that cannot own a note."""


def locate(dirs: Sequence[str], rtype: str, rid: str, topic: str | None
           ) -> list[tuple[str, list[Record], int]]:
    """(path, records, position) of every plugin copy of the record."""
    want = (rtype.lower(), rid.lower())
    found: list[tuple[str, list[Record], int]] = []
    for path in notes.plugin_files(dirs):
        with open(path, "rb") as stream:
            if rid.lower().encode("utf-8") not in stream.read().lower():
                continue
        records: list[Record] = notes.read_records(path)
        for pos, key in enumerate(notes.keys(records)):
            if (key[0].lower(), key[1]) == want and (not topic or key[2] == topic.lower()):
                found.append((path, records, pos))
    topics = {notes.keys(r)[p][2] for _path, r, p in found}
    if not found:
        raise NoteError(f"notes: no {rtype} {rid}" + (f" under {topic!r}" if topic else ""))
    if len(topics) > 1:
        raise NoteError(f"notes: {rtype} {rid} is in {len(topics)} topics ("
                        + ", ".join(sorted(topics)) + "); name one with --topic")
    return found


def english_for(aligned: str, copies: Sequence[tuple[str, list[Record], int]],
                dumps: Sequence[str] = ()) -> English:
    ids: set[str] = set()
    for _path, records, _pos in copies:
        ids |= notes.file_ids(records)
    return English.read(aligned, ids, dumps)


def edit(dirs: Sequence[str], aligned: str, rtype: str, rid: str, topic: str | None,
         mode: str, text: str | None = None, dumps: Sequence[str] = ()) -> list[str]:
    """Apply one command to the record; the files written. `set` and `pin`
    write the first plugin's copy, `drop` every copy. `dumps` are the
    English master dumps, for a script the pin covers."""
    copies = locate(dirs, rtype, rid, topic)
    english = english_for(aligned, copies, dumps)
    if mode != "drop":
        first = notes.first_copy([path for path, _r, _p in copies], dirs)
        copies = [copy for copy in copies if copy[0] == first]
    written: list[str] = []
    for path, records, pos in copies:
        owner = notes.owners(records, path, english)[pos]
        if owner != pos:
            raise NoteError(f"notes: {rtype} {rid} shows the note of "
                            f"{records[owner].get('id')}, which owns it; name that line")
        rec = records[pos]
        if mode == "drop":
            if notes.NOTE not in rec and notes.PIN not in rec:
                continue
            rec.pop(notes.NOTE, None)
            rec.pop(notes.PIN, None)
        else:
            note = text if mode == "set" else rec.get(notes.NOTE)
            problem = notes.text_problem(note)
            if problem:
                raise NoteError(f"notes: {rtype} {rid}: {problem}")
            rec[notes.NOTE] = note
            shown = notes.members(notes.owners(records, path, english), pos)
            rec[notes.PIN] = notes.pin(records, shown, path, english)
        notes.write_records(path, records)
        written.append(path)
    return written


def edit_store(layout: Tree, layer: str, rtype: str, rid: str, topic: str | None,
               mode: str, text: str | None = None) -> list[str]:
    """Apply one command to a mod layer's store record
    (tools/mods/store.py): its `_note` sits beside our own Spanish, with no
    pin, so `pin` has nothing to do. A record the store does not hold takes
    no note: only our own Spanish needs one."""
    from tools.mods import store as mod_store
    if mode == "pin":
        raise NoteError(f"notes: a mod layer's note carries no pin ({layer}); "
                        "`set` rewrites it")
    try:
        found = mod_store.read(layout, layer)
    except mod_store.StoreError as exc:
        raise NoteError(f"notes: {exc}") from exc
    hits = [(path, rec_topic, rec) for path, rec_topic, rec in found.records
            if str(rec.get("type")).lower() == rtype.lower()
            and str(rec.get("id") or "").lower() == rid.lower()
            and (not topic or rec_topic.lower() == topic.lower())]
    if not hits:
        raise NoteError(f"notes: layer {layer}'s store holds no {rtype} {rid}"
                        + (f" under {topic!r}" if topic else "")
                        + "; a note needs our own Spanish of the record")
    topics = {rec_topic for _path, rec_topic, _rec in hits}
    if len(hits) > 1:
        raise NoteError(f"notes: {rtype} {rid} is in {len(topics)} topics ("
                        + ", ".join(sorted(topics)) + "); name one with --topic")
    path, _topic, rec = hits[0]
    if mode == "drop":
        if mod_store.NOTE not in rec:
            return []
        rec.pop(mod_store.NOTE)
    else:
        problem = notes.text_problem(text)
        if problem:
            raise NoteError(f"notes: {rtype} {rid}: {problem}")
        rec[mod_store.NOTE] = text
    mod_store.write_file(path, mod_store.by_file(found)[path])
    return [str(path)]


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    sub = p.add_subparsers(dest="mode", required=True)
    for mode in ("pin", "set", "drop"):
        one = sub.add_parser(mode)
        one.add_argument("type")
        one.add_argument("id")
        if mode == "set":
            one.add_argument("text")
        one.add_argument("--topic", help="the Dialogue topic of a DialogueInfo")
        one.add_argument("--layer", help="the layer (default: the root layer)")
    args = p.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    dirs = [str(d) for d in layout.plugin_dirs(layer)]
    try:
        if layout.layer(layer).mod is not None:
            written = edit_store(layout, layer, args.type, args.id, args.topic, args.mode,
                                 getattr(args, "text", None))
        else:
            written = edit(dirs, str(layout.aligned(layer)), args.type, args.id, args.topic,
                           args.mode, getattr(args, "text", None),
                           [str(layout.english(m)) for m in layout.masters(layer)])
    except (NoteError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    for path in written:
        print(f"notes: {args.mode} {args.type}:{args.id} -> {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
