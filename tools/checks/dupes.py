#!/usr/bin/env python3
"""Duplicate dialogue: a Spanish line the player also gets in English.

Usage:
    python3 -m tools.checks.dupes check  [--layer <id>] [--en <json>...] [--es <dir>...]
                    [--registry <tsv>] [--keep <tsv>] [--out <tsv>]
    python3 -m tools.checks.dupes report [--layer <id>] [--en ...] [--es ...]

The defaults come from the layer (tools/layout.py): the English dumps of its
masters, its ancestry's Spanish plugin directories in load order, its topic
registry and its dupes keep file.

A Spanish plugin translates a master by overriding its records. Where it
adds a record instead of overriding one, the master's record is still there
and the player gets the line twice, once untranslated. `check` finds that by
replaying the four Spanish plugins over the three English masters exactly as
the OpenMW loader does (references/openmw at openmw-0.51.0, f4bec41):

  * components/esm3/infoorder.hpp:20-59 -- `InfoOrder::insertInfo`: an INFO
    whose id the topic already holds overwrites that entry in place and
    re-assigns its deleted flag, so a later live record resurrects a deleted
    one; an unknown id is a new entry;
  * components/esm3/infoorder.hpp:72-85, components/esm3/loaddial.cpp:118-122
    and apps/openmw/mwworld/store.cpp:1007-1013 -- `removeDeleted` runs once,
    in `Dialogue::setUp`, after every content file is loaded, so a DELETED
    INFO holds its place in the list for the whole load and vanishes at the
    end;
  * apps/openmw/mwworld/store.cpp:1062-1083 -- `Store<ESM::Dialogue>::load`
    keeps the first declaration of a topic id (case-insensitive `RefId`), so
    a plugin re-declaring a topic appends into the InfoOrder the masters
    filled: topics are shared, not shadowed;
  * apps/openmw/mwworld/esmstore.cpp:450-455 with store.cpp:1087 -- a DELETED
    Dialogue record calls `eraseStatic`, which drops the whole topic with
    every info any master or earlier plugin gave it. That branch `continue`s
    without re-pointing `dialogue`, so an INFO following a DELETED DIAL in
    the same file lands in the *previous* topic; the replay reproduces that
    latent bug, and a deletion file must therefore contain no infos.

What it reports (one line each on stderr, exit 1 if any):
  * `line`: a live Spanish info in a topic the English still has, where a
    surviving English info of that topic -- one no Spanish record overrode
    or deleted -- fires on the same signature. Both halves are checked: the
    Spanish id the masters do not carry (the invented id of DEC-0178)
    and, as a cheap mirror, the Spanish id they do. An entry with neither
    text nor sound file -- the blank `nohello` / `noidle` gate record every
    Voice topic opens with -- is not a line, on either side of the pair;
  * `topic`: a `topics.tsv` Topic row whose two sides are both filled and
    differ, whose English topic still exists after the replay with one or
    more surviving infos -- the renamed Spanish topic is a second topic
    beside the English one, not a replacement of it;
  * `stale`: a row of the exception file that excused nothing. An exception
    that has stopped applying is the record of a decision that no longer
    describes the tree.

The signature is `align.entry_shape`: speaker, sex, ranks, disposition, the
whole filter list, and whether a cell filter is present -- cell names are
translated, so only their presence survives translation.

Neither the aligned table nor the topic pairing can find a duplicate: in
the table a duplicate is a pair, and the engine compares the firing
signature, not the pairing.

Exceptions are read by `tools/tree/keeps.py`, on the terms every exception file
of the tree keeps (see its docstring):

    the `dupes-keep` file    kind<TAB>topic<TAB>id<TAB>note

`kind` is `line` or `topic`. For a `line` row, `topic` is the Dialogue topic
and `id` the Spanish info id; for a `topic` row, `topic` is the English topic
id and `id` the Spanish one, which may be `*` for every Spanish partner of
that English topic.

`report` prints the plugin x class table the probe behind DEC-0178 used,
for auditing: for every live Spanish info whose id no master carries,
a = a delete-and-add override (a DELETED stub of the same file and text
carries the English id, or nothing English survives in the topic), b = a live
duplicate, c = a topic the English does not have, d = new content.

Summary on stderr, so a caller keeps stdout free:
    dupes: N line, M topic, K stale (J kept) -> <out>
"""

from __future__ import annotations

import argparse
import collections
import os
import sys
from dataclasses import dataclass, field

from tools.tree import align  # noqa: E402
from tools.tree import keeps  # noqa: E402
from tools.tree import provenance  # noqa: E402
from tools.tree.atomic import atomic_text  # noqa: E402

from tools.layout import tree  # noqa: E402
from tools.repo import ROOT  # noqa: E402
from tools.tree.english import load as load_english
HERE = str(ROOT)

COLUMNS = ("problem", "topic", "id", "plugin", "source", "detail", "text")
KEEP_COLUMNS = ("kind", "topic", "id", "note")
KEEP_WILDCARD = ("id",)
KINDS = ("line", "topic")
ANY_ID = keeps.ANY
TEXT_WIDTH = 80

# (kind, topic lower, id lower); the id may be ANY_ID in a `topic` row.
Key = tuple[str, str, str]
Record = dict[str, object]
ContentFile = tuple[str, str, str, list[Record]]  # side, plugin, path, records


@dataclass
class Info:
    """One DialogueInfo as the replay currently holds it."""
    id: str          # case-folded
    side: str        # "en" or "es"
    plugin: str
    source: str
    deleted: bool
    sig: str
    text: str
    sound: str

    @property
    def speaks(self) -> bool:
        """Whether the entry says anything at all.

        The Voice topics open with a blank gate record (the `nohello` /
        `noidle` filter): no text, no sound file. Two of those firing on the
        same signature is not a line the player gets twice, and the Spanish
        plugins override them by id like any other record.
        """
        return bool(self.text.strip() or self.sound.strip())


@dataclass
class TopicState:
    """One Dialogue topic and the InfoOrder the load order filled."""
    id: str          # as the first declaration wrote it
    kind: str
    side: str        # the side that declared it first
    infos: dict[str, Info] = field(default_factory=dict)

    def survivors(self) -> list[Info]:
        """The English infos still standing: never overridden, never deleted."""
        return [i for i in self.infos.values()
                if i.side == "en" and not i.deleted]

    def live(self, side: str) -> list[Info]:
        return [i for i in self.infos.values()
                if i.side == side and not i.deleted]


@dataclass
class Replay:
    """The dialogue store after every content file has been loaded."""
    topics: dict[str, TopicState] = field(default_factory=dict)
    en_topic_ids: set[str] = field(default_factory=set)
    en_info_ids: set[str] = field(default_factory=set)
    # Topic (case-folded) -> the live infos the masters alone gave it.
    en_topic_infos: dict[str, list[Info]] = field(default_factory=dict)
    # Every live Spanish info occurrence, in load order, for `report`.
    es_entries: list[tuple[str, str, str, Info]] = field(default_factory=list)

    def finish(self) -> None:
        """`Dialogue::setUp`: removeDeleted, once, after the last file."""
        for topic in self.topics.values():
            topic.infos = {k: v for k, v in topic.infos.items() if not v.deleted}


def short(text: str, width: int = TEXT_WIDTH) -> str:
    return align.esc(text)[:width]


def content_files(en_paths: list[str], es_dirs: list[str]) -> list[ContentFile]:
    """Every content file in load order: the masters, then the plugins."""
    out: list[ContentFile] = []
    for path in en_paths:
        # The file's own name labels it, as a directory's name labels a plugin.
        out.append(("en", os.path.splitext(os.path.basename(path))[0], path,
                    load_english(path)))
    for directory in es_dirs:
        plugin = os.path.basename(os.path.normpath(directory))
        for path, records in provenance.source_files([directory]):
            out.append(("es", plugin, path, records))
    return out


def replay(files: list[ContentFile]) -> Replay:
    """Load the files in order with the loader's dialogue semantics."""
    state = Replay()
    masters_done = False
    for side, plugin, path, records in files:
        if side == "es" and not masters_done:
            masters_done = True
            snapshot_english(state)
        current: TopicState | None = None
        # A split male line is compared as it was before the split
        # (align.unsplit, DEC-0388); its female twin is new content.
        for rec in align.unsplit(records):
            rtype = rec.get("type")
            if rtype == "Dialogue":
                key = str(rec.get("id") or "").lower()
                if align.deleted(rec):
                    # eraseStatic drops the topic; `dialogue` is left pointing
                    # at the previous topic (esmstore.cpp:450-455).
                    state.topics.pop(key, None)
                    continue
                current = state.topics.get(key)
                if current is None:
                    current = TopicState(id=str(rec.get("id") or ""),
                                         kind=str(rec.get("dialogue_type") or ""),
                                         side=side)
                    state.topics[key] = current
            elif rtype == "DialogueInfo":
                if current is None:
                    continue  # "info record without dialog"
                info = Info(id=str(rec.get("id") or "").lower(), side=side,
                            plugin=plugin, source=path, deleted=align.deleted(rec),
                            sig=align.entry_shape(rec),
                            text=str(rec.get("text") or ""),
                            sound=str(rec.get("sound_path") or ""))
                current.infos[info.id] = info
                if side == "es" and not info.deleted:
                    state.es_entries.append((plugin, path, current.id, info))
            else:
                current = None  # dialogue = nullptr for any other record
    if not masters_done:
        snapshot_english(state)
    state.finish()
    return state


def snapshot_english(state: Replay) -> None:
    """What the masters alone left, taken before the first Spanish file."""
    state.en_topic_ids = set(state.topics)
    state.en_topic_infos = {
        key: [i for i in topic.infos.values() if not i.deleted]
        for key, topic in state.topics.items()}
    state.en_info_ids = {i.id for infos in state.en_topic_infos.values()
                         for i in infos}


@dataclass(frozen=True)
class Problem:
    """One row of the report."""
    kind: str        # "line", "topic" or "stale"
    topic: str
    id: str
    plugin: str
    source: str
    detail: str
    text: str
    keep: "keeps.Row | None" = None   # the exception row, on a `stale` problem

    def line(self) -> str:
        if self.keep is not None:
            return self.keep.stale_line("dupes")
        return (f"dupes: {self.kind}: {self.topic} {self.id} "
                f"({self.detail}): {self.text}")

    def row(self) -> list[str]:
        return [self.kind, self.topic, self.id, self.plugin, self.source,
                self.detail, self.text]


def read_keep(path: str) -> keeps.Keeps:
    """The exception rows, on the shared terms of tools/tree/keeps.py."""
    return keeps.read(path, KEEP_COLUMNS, KEEP_WILDCARD, {"kind": KINDS})


def duplicate_lines(state: Replay) -> list[Problem]:
    """Live Spanish infos a surviving English info of the topic duplicates."""
    out: list[Problem] = []
    for plugin, source, topic_id, info in state.es_entries:
        key = topic_id.lower()
        state_topic = state.topics.get(key)
        if state_topic is None or key not in state.en_topic_ids:
            continue
        if state_topic.infos.get(info.id) is not info or not info.speaks:
            continue  # overridden or deleted later in the load order, or blank
        twins = [s for s in state_topic.survivors()
                 if s.sig == info.sig and s.speaks]
        if not twins:
            continue
        known = "English id" if info.id in state.en_info_ids else "invented id"
        out.append(Problem(
            kind="line", topic=topic_id, id=info.id, plugin=plugin,
            source=os.path.relpath(source, HERE), text=short(info.text),
            detail=f"{known}, English {twins[0].id} still fires here"))
    return out


def renamed_topics(state: Replay, registry_path: str) -> list[Problem]:
    """Registry rows whose English topic survives beside the renamed Spanish one."""
    out: list[Problem] = []
    registry = align.read_topics(registry_path)
    for row in registry.rows:
        if row.kind not in align.REGISTRY_KINDS:
            continue
        en, es = row.topic_en.strip(), row.topic_es.strip()
        if not en or not es or en.lower() == es.lower():
            continue
        topic = state.topics.get(en.lower())
        if topic is None:
            continue
        alive = topic.survivors()
        if not alive:
            continue
        out.append(Problem(
            kind="topic", topic=row.topic_en, id=row.topic_es,
            plugin=row.master, source=os.path.relpath(registry_path, HERE),
            detail=f"{len(alive)} English infos survive in the English topic",
            text=short(alive[0].text)))
    return out


def review(found: list[Problem], keep: keeps.Keeps
           ) -> tuple[list[Problem], int]:
    """(the problems, how many findings the exceptions excused)."""
    problems: list[Problem] = []
    used: set[keeps.Key] = set()
    kept = 0
    for problem in found:
        key: Key = (problem.kind, problem.topic.lower(), problem.id.lower())
        excuse = keep.match(key)
        if excuse is not None:
            used.add(excuse)
            kept += 1
            continue
        problems.append(problem)
    for row in keep.stale(used):
        kind, topic, rid = row.values
        problems.append(Problem(
            kind="stale", topic=topic, id=rid, plugin="", source=row.where(),
            detail=f"excuses no {kind} finding", text=short(row.note),
            keep=row))
    problems.sort(key=lambda p: (p.kind, p.topic.lower(), p.id.lower()))
    return problems, kept


def counts(problems: list[Problem]) -> tuple[int, int, int]:
    return (sum(1 for p in problems if p.kind == "line"),
            sum(1 for p in problems if p.kind == "topic"),
            sum(1 for p in problems if p.kind == "stale"))


def write_report(out: str, problems: list[Problem]) -> None:
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with atomic_text(out) as stream:
        stream.write("\t".join(COLUMNS) + "\n")
        for problem in problems:
            stream.write("\t".join(problem.row()) + "\n")


def check(en_paths: list[str], es_dirs: list[str], registry: str,
          keep_path: str, out: str) -> int:
    state = replay(content_files(en_paths, es_dirs))
    found = duplicate_lines(state) + renamed_topics(state, registry)
    problems, kept = review(found, read_keep(keep_path))
    for problem in problems:
        print(problem.line(), file=sys.stderr)
    write_report(out, problems)
    lines, topics, stale = counts(problems)
    print(f"dupes: {lines} line, {topics} topic, "
          f"{keeps.summary(stale, kept)} -> {out}", file=sys.stderr)
    return 1 if lines or topics or stale else 0


def rename_stubs(files: list[tuple[str, list[Record]]]
                 ) -> dict[tuple[str, str, str], str]:
    """(source, topic lower, live entry id) -> the id its DELETED twin carries.

    A plugin that regenerates a DialogueInfo id can leave the record it
    replaces behind as a DELETED stub with the same text still in it. Where
    exactly one live entry and exactly one stub of one topic in one file
    carry the very same text, the stub names that entry's original id, which
    is what makes the pair a delete-and-add (class `a`) rather than new
    content. Ambiguity (two live entries or two stubs of the same text) is
    left alone rather than guessed.
    """
    live: dict[tuple[str, str, str], list[str]] = {}
    dead: dict[tuple[str, str, str], list[str]] = {}
    for source, records in files:
        topic = ""
        for rec in records:
            if rec.get("type") == "Dialogue":
                topic = str(rec.get("id") or "").lower()
            elif rec.get("type") == "DialogueInfo":
                key = (source, topic, str(rec.get("text") or ""))
                side = dead if align.deleted(rec) else live
                side.setdefault(key, []).append(str(rec.get("id") or "").lower())
    out: dict[tuple[str, str, str], str] = {}
    for (source, topic, _text), ids in live.items():
        stubs = dead.get((source, topic, _text), [])
        if len(ids) == 1 and len(stubs) == 1 and ids[0] != stubs[0]:
            out[(source, topic, ids[0])] = stubs[0]
    return out


def classify(state: Replay, stubs: dict[tuple[str, str, str], str]
             ) -> list[tuple[str, str, str, str, str]]:
    """(plugin, class, topic, info id, source) for the probe's four classes."""
    rows: list[tuple[str, str, str, str, str]] = []
    for plugin, source, topic_id, info in state.es_entries:
        if info.id in state.en_info_ids:
            continue
        key = topic_id.lower()
        topic = state.topics.get(key)
        if key not in state.en_topic_ids:
            cls = "c"
        elif (source, key, info.id) in stubs:
            cls = "a"
        else:
            alive = topic.survivors() if topic is not None else []
            if not state.en_topic_infos.get(key):
                cls = "d"
            elif not alive:
                cls = "a"
            elif any(s.sig == info.sig for s in alive):
                cls = "b"
            else:
                cls = "d"
        rows.append((plugin, cls, topic_id, info.id,
                     os.path.relpath(source, HERE)))
    return rows


def report(en_paths: list[str], es_dirs: list[str]) -> int:
    files = content_files(en_paths, es_dirs)
    state = replay(files)
    stubs = rename_stubs([(path, records)
                          for side, _p, path, records in files
                          if side == "es"])
    rows = classify(state, stubs)
    tally: dict[tuple[str, str], int] = collections.Counter(
        (plugin, cls) for plugin, cls, _t, _i, _s in rows)
    plugins = [os.path.basename(os.path.normpath(d)) for d in es_dirs]
    print("plugin x class (a delete-and-add, b live duplicate, "
          "c renamed topic, d new content)")
    for plugin in plugins:
        total = sum(tally[(plugin, c)] for c in "abcd")
        print(f"  {plugin:32s} " + " ".join(
            f"{c}={tally[(plugin, c)]:5d}" for c in "abcd")
            + f" total={total}")
    print(f"  {'all':32s} " + " ".join(
        f"{c}={sum(tally[(p, c)] for p in plugins):5d}" for c in "abcd"))
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check", "report"))
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--en", nargs="+",
                        help="tes3conv dumps of the English masters, in load order")
    parser.add_argument("--es", nargs="+",
                        help="Spanish plugin directories, in load order")
    parser.add_argument("--registry", help="the committed topic pairing")
    parser.add_argument("--keep", help="accepted findings (kind, topic, id, note)")
    parser.add_argument("--out", help="TSV report to write")
    args = parser.parse_args(argv[1:])
    try:
        layout = tree()
        layer = layout.layer(args.layer).id
        args.en = args.en or [str(layout.english(m)) for m in layout.masters(layer)]
        args.es = args.es or [str(d) for item in layout.ancestry(layer)
                              for d in layout.plugin_dirs(item.id)]
        args.registry = args.registry or str(layout.place(layer, "topics"))
        args.keep = args.keep or str(layout.path(layer, "dupes-keep"))
        args.out = args.out or str(layout.tmp(layer) / "dupes.tsv")
        if args.command == "report":
            return report(args.en, args.es)
        return check(args.en, args.es, args.registry, args.keep, args.out)
    except (OSError, ValueError, KeyError) as error:
        print(f"dupes: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
