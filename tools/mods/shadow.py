"""The records a mod layer leaves to a later layer of its set.

A layer that declares `[mod] leaves_to` (tools/layout.py#Layer.leaves_to,
plan/261113-1846/D5) writes no record that layer's English mod writes: that
mod loads after this one in every supported order, so this one's record is
never in the game. tools/mods/source.py#load gives every reader the English
mod without those records (`kept`), so the build, its reports, the checks
and the errata agree on what the layer answers for, with no rule of their
own. Only what replays or packs real files asks for the file whole.

  flat      a record the later mod writes too, live or as a delete, goes;
  world     a cell, path grid, land or region stays: no plugin of ours
            writes one (tools/mods/overlay.py#WORLD), and the build must
            hold each as the mod has it;
  lines     a line the later mod writes under the same topic goes, and so
            does every line of a topic it deletes;
  topics    a topic both write stays while a line of it does, since an INFO
            joins the DIAL before it; with no line left it goes. It names
            only the topic, so to write it again changes nothing;
  links     a line that stood after one that went stands after the line
            that one stood after, and so on to a line that stayed or one
            the mod does not write. The later layer then puts its own lines
            back between them (tools/mods/overlay.py#records), and no link
            names a line the parent's topic may lack, which would send the
            line to the topic's end (tools/mods/merge.py#InfoOrder.insert).
"""
from __future__ import annotations

from typing import Any

from tools.mods import merge
from tools.mods.merge import fold
from tools.mods.overlay import WORLD
from tools.mods.source import keyed

Record = dict[str, Any]


def kept(records: list[Record], later: list[Record]) -> list[Record]:
    """The records of a mod less those it leaves to the mod whose records
    are `later` (module doc), in file order; a line whose link changes is a
    copy, and the rest are the records themselves."""
    written: set[str] = set()
    erased: set[str] = set()
    for key, rec in keyed(later):
        if rec.get('type') in WORLD or key == 'Header':
            continue
        written.add(fold(key))
        if rec.get('type') == 'Dialogue' and merge.deleted(rec):
            erased.add(fold(rec.get('id')))
    out: list[Record] = []
    dial: Record | None = None
    left = False                    # the later mod writes the topic too
    lines: list[Record] = []
    gone: dict[str, Record] = {}    # the topic's lines that go, by folded id

    def flush() -> None:
        if dial is None or fold(dial.get('id')) in erased or left and not lines:
            return
        out.append(dial)
        out.extend(relinked(rec, gone) for rec in lines)

    for key, rec in keyed(records):
        kind = rec.get('type')
        theirs = fold(key) in written
        if kind == 'DialogueInfo' and dial is not None:
            if theirs:
                gone[fold(rec.get('id'))] = rec
            else:
                lines.append(rec)
            continue
        flush()
        dial = None
        if kind == 'Dialogue':
            dial, left, lines, gone = rec, theirs, [], {}
        elif not theirs:
            out.append(rec)
    flush()
    return out


def relinked(rec: Record, gone: dict[str, Record]) -> Record:
    """The line, its links past the lines that went (module doc)."""
    changed = {}
    for link in ('prev_id', 'next_id'):
        at, seen = rec.get(link), set()
        while fold(at) in gone and fold(at) not in seen:
            seen.add(fold(at))
            at = gone[fold(at)].get(link)
        if at != rec.get(link):
            changed[link] = at
    return dict(rec, **changed) if changed else rec
