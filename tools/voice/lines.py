"""The records a layer ships, and the sound paths a mod layer owns
(plan/261103-1304/D3, D4).

A translation layer ships its Spanish plugins. A mod layer ships the
records its build writes (tools/mods/generate.py#built_json), seen as the
engine holds them: each topic the plugin touches merged with the parent's
in its final order (tools/checks/load_order.py#live_dialogue), so a twin
follows its male line and a parent's line on the same clip is beside it.
The build places a twin by its male line's neighbour, not in file order.
Those records are read only while the record of what their build read
still holds (plan/261103-1304/I4, plan/261104-1800/D1): a stale build
would hold the layer's clips to text its plugin no longer has. The
voice-text gate, `tools/voice/clips.py` and voice-stale read the lines
through here.

A mod layer owns a sound path when one of its lines plays it and no line
of its parent's game does: neither the English masters' nor an ancestor's
plugins'. Its clips, and only those, live in its own audio
(plan/261103-1304/I3), so none can shadow a clip of core's. A line plays
its sound path and, for a female twin, its twin path too
(tools/tree/align.py#twin_sound_path), where its own clip goes. A
translation layer has no such rule: core keeps clips no line names (the
CharGen quiz), which the engine plays (plan/261103-1304/RI5).
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tools.build import record
from tools.layout import Tree
from tools.mods import generate
from tools.tree import align
from tools.voice.ui import catalog

Record = dict[str, Any]

# Most dialogue files hold no voiced line; this skips them before parsing.
VOICED = re.compile(r'"sound_path"\s*:\s*"[^"]')
# A record type's `Source.kind` (tools/voice/ui/catalog.py#Source).
KINDS: dict[str, str] = {"DialogueInfo": "info", "Script": "script"}


@dataclass(frozen=True)
class RecordFile:
    """One file of a layer's records, in their order. `ours` holds the
    `id()` of the records the layer itself writes when the file also
    carries a parent's (a mod layer's merged topics); None when all are."""
    path: Path
    records: list[Record]
    ours: frozenset[int] | None = None
    # False for a mod layer's records: its build writes them, so no tool
    # may write them back (tools/voice/clips.py#move_twins).
    writable: bool = True

    def own(self, rec: Record) -> bool:
        return self.ours is None or id(rec) in self.ours


# A mod layer's built records that their record does not vouch for.
StaleBuild = record.StaleBuild


def plugin_files(dirs: Iterable[Path]) -> Iterator[RecordFile]:
    """The voiced dialogue files and the script files of plugin
    directories, in load order."""
    for directory in dirs:
        for path in sorted(directory.glob("*_Dialogue/*.json")):
            raw = path.read_text(encoding="utf-8")
            if VOICED.search(raw):
                yield RecordFile(path, json.loads(raw))
        for path in sorted(directory.glob("*_Script.json")):
            yield RecordFile(path, json.loads(path.read_text(encoding="utf-8")))


def fresh(layout: Tree, layer: str) -> Path:
    """A mod layer's built records file, refused unless the record of what
    its build chain read vouches for it and still holds
    (tools/build/record.py#check, plan/261104-1800/D1): a file, folder,
    path or program the chain read that changed, appeared or disappeared
    since makes it stale, and so does a missing record or one that could
    not vouch for a read; the error says which."""
    return record.check(layout, layer)


def built(layout: Tree, layer: str) -> list[RecordFile]:
    """A mod layer's built records as the engine holds them (module doc),
    its dialogue first and then the rest, once `fresh`."""
    path = fresh(layout, layer)
    from tools.checks import load_order
    live = load_order.live_dialogue(layout, layer)
    rest = [rec for rec in generate.read_built(layout, layer, world=False)
            if rec.get("type") not in ("Dialogue", "DialogueInfo")]
    return [RecordFile(path, live.records, frozenset(live.ours), writable=False),
            RecordFile(path, rest, writable=False)]


def record_files(layout: Tree, layer: str) -> list[RecordFile]:
    """The records `layer` ships (module doc)."""
    if layout.layer(layer).mod is not None:
        return built(layout, layer)
    return list(plugin_files(layout.plugin_dirs(layer)))


def played(files: Iterable[RecordFile]) -> set[str]:
    """The join keys (tools/voice/ui/catalog.py#join_key) of every path a
    live line of `files` plays, its own records only (`RecordFile.ours`): a
    DialogueInfo's sound path, a female twin's twin path, and the path of
    each script `Say`."""
    found: set[str] = set()
    for item in files:
        prev: Record | None = None
        for rec in item.records:
            kind = rec.get("type")
            before, prev = prev, (rec if kind == "DialogueInfo" else None)
            if not item.own(rec):
                continue
            if kind == "Script":
                found.update(catalog.join_key(sound) for sound, _text
                             in catalog.parse_say_lines(str(rec.get("text") or "")))
            sound = str(rec.get("sound_path") or "")
            if kind != "DialogueInfo" or not sound or align.deleted(rec):
                continue
            found.add(catalog.join_key(sound))
            male = str(before.get("sound_path") or "") if before is not None else ""
            if male and align.player_sex_copy_of(rec, before) is not None:
                found.add(catalog.join_key(align.twin_sound_path(male)))
    return found


def english_played(layout: Tree, layer: str) -> set[str]:
    """The join keys every voiced line of the English masters `layer` sees
    plays, a twin's twin path included, from the dumps' cached parse
    (tools/voice/ui/catalog.py#cached_english_sources)."""
    dumps = [(master, layout.english(master)) for master in layout.masters(layer)]
    cache = layout.tmp(layer) / "voice-lines-english.json"
    sources = catalog.cached_english_sources(cache, dumps)
    return {key for source in sources for key in (source.key, source.twin_of) if key}


def owned(layout: Tree, layer: str,
          files: list[RecordFile] | None = None) -> set[str] | None:
    """The join keys a mod layer owns (module doc), or None for a
    translation layer, which has no ownership rule. `files` is the layer's
    `record_files` when the caller holds them."""
    found = layout.layer(layer)
    if found.mod is None:
        return None
    paths = played(files if files is not None else record_files(layout, layer))
    if paths and found.parent:
        paths -= english_played(layout, found.parent)
    for ancestor in layout.ancestry(layer)[:-1]:
        if not paths:
            break
        paths -= played(record_files(layout, ancestor.id))
    return paths


def mod_sources(layout: Tree, layer: str) -> tuple[list[catalog.Source], set[str]]:
    """A mod layer's voiced lines as the voice catalog reads them, its own
    records only, and the join keys it owns
    (tools/voice/ui/catalog.py#load's `mod_lines`)."""
    files = record_files(layout, layer)
    found: list[catalog.Source] = []
    plugin = str(layout.layer(layer).mod)
    for item in files:
        mine = {(KINDS.get(str(rec.get("type")), ""), str(rec.get("id") or ""))
                for rec in item.records if item.own(rec)}
        found += [source for source in catalog.sources_from_records(item.records, plugin)
                  if (source.kind, source.id) in mine]
    return found, owned(layout, layer, files) or set()
