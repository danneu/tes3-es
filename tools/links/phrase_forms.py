#!/usr/bin/env python3
"""The phrase-forms table: the shown form of an explicit link and its topic.

Usage:
    python3 -m tools.links.phrase_forms check [--layer <id>]
    python3 -m tools.links.phrase_forms build [--layer <id>] [--out <dir>]

A female twin whose feminine word loses a topic id says `@forastera#`
(DEC-0388(2)), and OpenMW maps the shown form to its topic through a
`<plugin>.top` file beside the plugin (`Translation::Storage`, references/
openmw f4bec414, components/translation/translation.cpp). The layer's
`phrase-forms` table (tools/layout.py) is the tracked source of that file:
columns phrase, topic, note. The phrase is matched exactly and
case-sensitively, so "Forastera" at the start of a sentence needs its own
row; it is unique in the table. The table is inherited down the ancestry,
parents first, and a phrase a parent already maps cannot be mapped again.

`build` writes the whole table to `<plugin>.top` for every plugin of the
layer, in the layer's out folder: Windows-1252, `phrase<TAB>topic`, CRLF,
as the in-game smoke test of 2026-10-20 proved
(docs/evidence/243/20261016-smoke/). The engine reads every content file's
`.top` into one map (`loadTranslationData` per content file, `emplace`, so
the first file wins), so a per-plugin split of the rows would add nothing
but a way to disagree; each plugin carries every row and works alone. With
no row, `build` writes no file and removes the layer's old ones. A player
without the `.top` sees a marked word as plain text, with no link.

`check` is the gate. One rule holds for every topic of every layer (plan
docs/plans/impl/261210-2200-core-markup-links.md, C1): a marker belongs in
a text the engine parses as hypertext, and needs a row only for a form
other than its topic's id in some A to Z case. It reports, one line each:
  misplaced    an `@...#` marker outside the text of a Topic, Greeting or
               Persuasion line or a journal entry's body: in a Voice line,
               a quest name, a result script, a Script, a book or any
               other record. The dialogue window and the journal parse
               hypertext (apps/openmw/mwgui/dialogue.cpp,
               apps/openmw/mwgui/journalviewmodel.cpp); a subtitle, a
               message box, a quest name or a book shows the marks;
  unmapped     a marker whose shown form has no row and is no live topic
               id in any A to Z case (`Storage::topicStandardForm` names
               the form itself, and the engine folds A to Z only), unless
               a layer outside its game declares that line links the topic in
               an order that defines it (`conditional_targets`): there the
               marker shows plain where the topic is absent;
  misresolved  a marker whose form opens another topic in a supported load
               order than in the layer's own game: another layer's `.top`
               loads first there, or maps a form the layer's lines use as
               an id (`orders`, `resolution_problems`; the plan's I3);
  conflict     a row of the layer that maps a form to another topic than a
               row of a layer loaded with it does; identical repeated
               rows pass, as core's table beside each of its plugins does;
  dead         a row whose topic is no live Spanish Topic id and no such
               declared conditional target;
  bad-row      a row the engine cannot read as written: a form or topic with
               a tab, "@" or "#", or a character Windows-1252 cannot encode;
and its unused rows as stale. On a mod layer it reads the built plugin
(`mod_check`), and what comes from the parent or a donor layer is that
layer's to answer for (`Taken`). Summary:
    phrase-forms: N problems, M stale (K kept)
Exit 1 on any problem or stale row.

A mod layer's own rows ship as `<overlay stem>.top` (`write_own`).
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tools.build.companions import companion_bytes
from tools.layout import LayoutError, Tree, tree
from tools.tree import align, markers, protect
from tools.tree.literals import script_literals

COLUMNS: tuple[str, ...] = ("phrase", "topic", "note")
ENCODING = "cp1252"
FORBIDDEN = ("\t", "@", "#", "\r", "\n")

Record = dict[str, Any]

if TYPE_CHECKING:
    from tools.links import linkmap


@dataclass(frozen=True)
class Row:
    """One phrase form: the shown text, the topic id it opens, why."""
    phrase: str
    topic: str
    note: str
    path: str
    line: int

    def where(self) -> str:
        return f"{os.path.basename(self.path)}:{self.line}"


def read(path: str) -> list[Row]:
    """The rows of one table, in file order; a missing file has none.

    Its own reader, not keeps.read: the phrase is case-sensitive, and
    keeps.read folds case to find duplicates.
    """
    rows: list[Row] = []
    if not os.path.exists(path):
        return rows
    header = False
    seen: dict[str, int] = {}
    with open(path, encoding="utf-8") as stream:
        for number, raw in enumerate(stream, 1):
            body = raw.rstrip("\n")
            if not body.strip():
                continue
            if body.lstrip().startswith("#"):
                named = tuple(p.strip() for p in body.lstrip().lstrip("#").split("\t"))
                header = header or named == COLUMNS
                continue
            parts = [p.strip() for p in body.split("\t")]
            if len(parts) != len(COLUMNS) or not all(parts):
                raise ValueError(f"{path}:{number}: need " + "<TAB>".join(COLUMNS)
                                 + ", every field filled")
            phrase, topic, note = parts
            if phrase in seen:
                raise ValueError(f"{path}:{number}: duplicate phrase {phrase!r}, "
                                 f"already at line {seen[phrase]}")
            seen[phrase] = number
            rows.append(Row(phrase, topic, note, path, number))
    if not header:
        raise ValueError(f"{path}: no `# " + "<TAB>".join(COLUMNS) + "` header line")
    return rows


def layer_rows(layer: str | None = None) -> list[Row]:
    """The table along the ancestry, parents first; a phrase twice is an error."""
    rows: list[Row] = []
    seen: dict[str, Row] = {}
    layout = tree()
    for item in layout.ancestry(layer):
        if not layout.has(item.id, "phrase-forms"):
            continue
        for row in read(str(layout.place(item.id, "phrase-forms"))):
            if row.phrase in seen:
                raise ValueError(f"{row.where()}: phrase {row.phrase!r} already "
                                 f"mapped at {seen[row.phrase].where()}")
            seen[row.phrase] = row
            rows.append(row)
    return rows


def forms(layer: str | None = None) -> dict[str, str]:
    """shown form -> topic id, the map `protect.hyperlinks` resolves through."""
    return {row.phrase: row.topic for row in layer_rows(layer)}


def forms_for_dirs(src_dirs: Iterable[str]) -> dict[str, str]:
    """The phrase forms of the layer that declares the first of `src_dirs` a
    layer declares; none when no layer declares any (a test's fixture
    plugins). A folder no layer declares (an ini folder) is passed over."""
    for directory in src_dirs:
        try:
            layer = tree().plugin_layer(directory)
        except LayoutError:
            continue
        return forms(layer)
    return {}


def renamed(path: str, old: str, new: str, dry_run: bool = False) -> int:
    """Rename the topic `old` to `new` in the table's rows (rename_topic.py
    keeps the table in step); how many rows changed. A row names the topic
    when the engine folds the two ids alike (tools/tree/fold.py#engine_fold).
    Comments stay as written."""
    if not os.path.exists(path):
        return 0
    lines = Path(path).read_text(encoding="utf-8").split("\n")
    changed = 0
    for n, body in enumerate(lines):
        if not body.strip() or body.lstrip().startswith("#"):
            continue
        parts = body.split("\t")
        if (len(parts) == len(COLUMNS)
                and protect.engine_fold(parts[1].strip()) == protect.engine_fold(old)):
            parts[1] = new
            lines[n] = "\t".join(parts)
            changed += 1
    if changed and not dry_run:
        Path(path).write_text("\n".join(lines), encoding="utf-8")
    return changed


def build(layer: str | None, out: Path) -> list[Path]:
    """Write `<plugin>.top` for each plugin of the layer; the paths written."""
    rows = [(row.phrase, row.topic) for row in layer_rows(layer)]
    data = companion_bytes(rows)
    written: list[Path] = []
    out.mkdir(parents=True, exist_ok=True)
    for plugin in tree().layer(layer).plugins:
        path = out / f"{plugin.directory}.top"
        if rows:
            path.write_bytes(data)
            written.append(path)
        elif path.exists():
            path.unlink()
    return written


# --- the gate -----------------------------------------------------------------

@dataclass(frozen=True)
class Problem:
    kind: str
    where: str
    detail: str

    def line(self) -> str:
        return f"phrase-forms: {self.kind} {self.where} -- {self.detail}"


SPOKEN = "spoken"
JOURNAL = "journal"


def marked_texts(records: Iterable[Record]) -> Iterator[tuple[str, str, str, str]]:
    """(where, text, parsed, dialogue) for every text of the records that
    holds a marker. `parsed` says where the engine parses it as hypertext:
    SPOKEN for a Topic, Greeting or Persuasion line's text, JOURNAL for a
    journal entry's (apps/openmw/mwgui/journalviewmodel.cpp), empty for any
    other text, whose marks the player sees: a Voice subtitle, a quest
    name, a script's or a result script's MessageBox or Choice, a book.
    `dialogue` is the Dialogue record an INFO follows, empty for any other
    record (`Declared.topics`)."""
    dialogue = ""
    for rec in records:
        rtype = str(rec.get("type") or "")
        if rtype == "Dialogue":
            dialogue = str(rec.get("id") or "")
        elif rtype != "DialogueInfo":
            dialogue = ""
        if rtype == "Script":
            for literal in script_literals(str(rec.get("text") or "")):
                if markers.has_marker(literal):
                    yield f"Script {rec.get('id')}", literal, "", ""
            continue
        for field, text in align.texts(rec):
            if markers.has_marker(text):
                kind = str((rec.get("data") or {}).get("dialogue_type") or "")
                parsed = ""
                if rtype == "DialogueInfo" and field == "text":
                    if kind in markers.MARKED_KINDS:
                        parsed = SPOKEN
                    elif kind == "Journal" and protect.links_text(
                            rtype, kind, rec.get("quest_state")):
                        parsed = JOURNAL
                where = f"{rtype} {rec.get('id')}" + ("" if field == "text" else f" {field}")
                yield where, text, parsed, dialogue if rtype == "DialogueInfo" else ""
        if rtype == "DialogueInfo":
            for literal in script_literals(str(rec.get("script_text") or "")):
                if markers.has_marker(literal):
                    yield f"DialogueInfo {rec.get('id')} script_text", literal, "", dialogue


def used_forms(records: Iterable[Record]) -> dict[str, str]:
    """form -> where: each form a marker writes in a text the engine
    parses, with the first such text."""
    out: dict[str, str] = {}
    for where, text, parsed, _dialogue in marked_texts(records):
        if parsed:
            for _beg, _end, form in markers.explicit(text):
                out.setdefault(markers.lookup_key(form), where)
    return out


@dataclass(frozen=True)
class Taken:
    """What a mod layer's game takes from other layers, whose own checks
    judge it (TOOL-0914): the rows of any table but `table`, the layer's
    own, and the text of the lines `givers` names, (engine-folded topic,
    engine-folded id) -> the layer that gives it. `absent` gives the topics
    that layer's own game lacks and its own check still accepts
    (`conditional_targets`). So a marker of a topic the giver's game has,
    or of none any order defines, is still a fault here."""
    table: str
    givers: Mapping[tuple[str, str], str]
    absent: Callable[[str], set[str]]

    def topics(self, where: str, dialogue: str) -> set[str]:
        """The topics the line `where` (`marked_texts`) may name in vain."""
        kind, _space, iid = where.partition(" ")
        giver = self.givers.get((protect.engine_fold(dialogue), protect.engine_fold(iid)))
        return self.absent(giver) if kind == "DialogueInfo" and giver is not None else set()


def check(rows: list[Row], records: Iterable[Record], live: set[str],
          declared: Declared | None = None,
          taken: Taken | None = None) -> tuple[list[Problem], list[Row]]:
    """(problems, unused rows) for the table against the records.

    `live` holds the live Spanish Topic ids as the engine folds them
    (tools/tree/fold.py#engine_fold): a row whose topic differs from
    its id in a capital the engine does not fold opens nothing, and a
    marker with no row opens its form's topic only where the fold finds
    it among them. The rule is one for every topic (module doc).
    `declared` names the topics a layer outside the game declares a line
    links: a marker or row naming one of them may name nothing here.
    `taken` names what a mod layer takes from others: a row of theirs is no
    finding, only a marker of the layer's game that opens nothing by it.
    """
    anywhere = declared.anywhere if declared is not None else set()
    problems: list[Problem] = []
    by_phrase = {row.phrase: row for row in rows}
    used: set[str] = set()
    # The rows this layer answers for, and the topics a dead one of them
    # reports, so a marker does not report it again.
    judged = [row for row in rows if taken is None or row.path == taken.table]
    dead: set[str] = set()
    for row in judged:
        for name, value in (("phrase", row.phrase), ("topic", row.topic)):
            bad = [c for c in FORBIDDEN if c in value]
            try:
                value.encode(ENCODING)
            except UnicodeEncodeError:
                bad.append("a character outside Windows-1252")
            if bad:
                problems.append(Problem("bad-row", row.where(),
                                        f"{name} {value!r} holds {', '.join(map(repr, bad))}"))
        if protect.engine_fold(row.topic) not in live | anywhere:
            dead.add(row.phrase)
            problems.append(Problem("dead", row.where(),
                                    f"{row.phrase} -> {row.topic}: no live Spanish topic"))
    for where, text, parsed, dialogue in marked_texts(records):
        def mine(topic: str, where: str = where, dialogue: str = dialogue) -> bool:
            """Whether the line may name `topic`, absent from the game: its
            giver's check accepts it (`taken`), or `declared` gives it the
            topic, asked only for one some line is declared."""
            if taken is not None and topic in taken.topics(where, dialogue):
                return True
            return (declared is not None and topic in anywhere
                    and where.startswith("DialogueInfo ")
                    and topic in declared.topics(where.partition(" ")[2], dialogue))
        for _beg, _end, form in markers.explicit(text):
            key = markers.lookup_key(form)
            if not parsed:
                problems.append(Problem("misplaced", where,
                                        f"@{key}# where the engine shows the marks"))
            elif key in by_phrase:
                used.add(key)
                target = protect.engine_fold(by_phrase[key].topic)
                if target not in live and key not in dead and not mine(target):
                    problems.append(Problem("unmapped", where,
                                            f"@{key}# opens {by_phrase[key].topic!r}, which "
                                            "this game lacks and no layer loaded with it "
                                            "declares for this line"))
            elif (protect.engine_fold(key) not in live
                  and not mine(protect.engine_fold(key))):
                problems.append(Problem("unmapped", where,
                                        f"@{key}# has no phrase-forms row and names no "
                                        "live topic"))
    return problems, [row for row in rows if row.phrase not in used]


# --- the marker-resolution gate (the plan's I3, PO4) --------------------------

def orders(layout: Tree) -> list[tuple[str, ...]]:
    """Every supported load order, as layer ids in load order: each layer's
    game (its ancestry), and the install each set makes on the root
    (tools/layout.py#Tree.installed), every layer of it loaded."""
    found: dict[tuple[str, ...], None] = {}
    for item in layout.ordered():
        found.setdefault(tuple(a.id for a in layout.ancestry(item.id)), None)
    root = tuple(a.id for a in layout.ancestry(layout.root_id))
    for head in dict.fromkeys([layout.root_id, *(layout.head(m.id) for m in layout.mods())]):
        found.setdefault(root + tuple(m.id for m in layout.installed(head)), None)
    return list(found)


def shipped_rows(layer: str, layout: Tree) -> list[Row]:
    """The rows the `.top` beside the layer's content files holds: a
    translation layer's whole table along its ancestry (`build`), a mod
    layer's own (`write_own`)."""
    item = layout.layer(layer)
    if item.mod is None:
        return layer_rows(item.id)
    if not layout.has(item.id, "phrase-forms"):
        return []
    return read(str(layout.place(item.id, "phrase-forms")))


Clash = tuple[str, Row, str, Row]


def loaded(order: Iterable[str], rows: Mapping[str, list[Row]]
           ) -> tuple[dict[str, tuple[str, Row]], list[Clash]]:
    """(form -> (layer, row) as the engine keeps it, the first file's row
    winning; each (layer, row, layer, row) whose two rows map one form to
    topics the engine tells apart), for the layers of `order` and the rows
    `shipped_rows` gives each."""
    held: dict[str, tuple[str, Row]] = {}
    clashes: list[Clash] = []
    for layer in order:
        for row in rows.get(layer, ()):
            first = held.get(row.phrase)
            if first is None:
                held[row.phrase] = (layer, row)
            elif protect.engine_fold(first[1].topic) != protect.engine_fold(row.topic):
                clashes.append((first[0], first[1], layer, row))
    return held, clashes


def resolution_problems(layer: str | None, used: Mapping[str, str],
                        layout: Tree | None = None) -> list[Problem]:
    """The markers `used` (form -> where) of the layer that open another
    topic in some supported load order holding the layer (`orders`) than
    in its own game (`forms`, the layer's ancestry), and the rows of its
    own that clash with a row loaded with them (`loaded`). Each finding is
    reported once, with the first order that shows it."""
    layout = layout or tree()
    own = layout.layer(layer).id
    rows = {item.id: shipped_rows(item.id, layout) for item in layout.ordered()}
    intended = forms(own)
    problems: list[Problem] = []
    seen: set[tuple[str, ...]] = set()
    for order in orders(layout):
        if own not in order:
            continue
        held, clashes = loaded(order, rows)
        names = " + ".join(order)
        for form, where in sorted(used.items()):
            want = intended.get(form, form)
            got = held[form][1].topic if form in held else form
            if protect.engine_fold(got) != protect.engine_fold(want) and ("m", form) not in seen:
                seen.add(("m", form))
                problems.append(Problem("misresolved", where,
                                        f"@{form}# opens {got!r} with {names} loaded, "
                                        f"not {want!r}"))
        for first_layer, first, later_layer, later in clashes:
            key = ("c", first.phrase, first_layer, later_layer)
            if own not in (first_layer, later_layer) or key in seen:
                continue
            seen.add(key)
            mine = later if later_layer == own else first
            problems.append(Problem("conflict", mine.where(),
                                    f"{first.phrase!r} opens {first.topic!r} in {first_layer} "
                                    f"and {later.topic!r} in {later_layer}; with {names} "
                                    "loaded the first wins"))
    return problems


def defined_topics(layer: str, layout: Tree) -> set[str]:
    """The live Topic ids the layer's own content defines, as the engine
    folds them: a mod layer's `.mrk` rows (tools/links/markup.py#rows,
    read from its pinned English and its topics table, so no build is
    needed), a translation layer's dialogue files less the topics they
    delete."""
    from tools.links import markup, topic_graph  # both read this module's table
    from tools.mods import merge  # noqa: E402
    item = layout.layer(layer)
    if item.mod is not None:
        return {protect.engine_fold(key) for key, _keyword in markup.rows(item.id, layout)}
    dirs = [str(d) for d in layout.plugin_dirs(item.id)]
    out: set[str] = set()
    for path in topic_graph.spanish_dialogue_files(dirs):
        for rec in align.read_json(path):
            if rec.get("type") == "Dialogue":
                key = protect.engine_fold(str(rec.get("id") or ""))
                # A later file's deletion, or its header of another type,
                # ends an earlier file's topic, as the store keeps the last.
                live = rec.get("dialogue_type") == "Topic" and not merge.deleted(rec)
                (out.add if live else out.discard)(key)
    return out


def conditional_targets(layer: str | None, live: set[str],
                        layout: Tree | None = None) -> list[linkmap.Row]:
    """The `link` rows (tools/links/linkmap.py#read_map) that a layer outside
    the layer's game holds, or any layer holds for a game with another
    layer (`linkmap.with_id`), for a topic absent from that game (`live`), in a
    supported order that defines the topic (`orders`, `defined_topics`) and
    loads the layer a row of a game with a layer names. The
    owner of a line's text marks such a mention, and it shows plain where
    the topic is absent (the plan's I3, B+). Anything else that names no
    topic stays an error. Which lines a row covers is linkmap's to say
    (`Declared`)."""
    from tools.links import linkmap  # linkmap reads this module's table
    layout = layout or tree()
    own = layout.layer(layer).id
    game = {item.id for item in layout.ancestry(own)}
    declared: dict[str, list[linkmap.Row]] = {}
    for item in layout.ordered():
        if not layout.has(item.id, "links"):
            continue
        rows = linkmap.read_map(str(layout.place(item.id, "links")),
                                layered=item.mod is not None)
        # A row of the game's own chain that holds only in a game with
        # another layer (`linkmap.with_id`, TOOL-0885) declares a topic
        # only that game may define.
        declared[item.id] = [row for row in rows if row.kind == linkmap.LINK
                             and protect.engine_fold(row.topic) not in live
                             and (item.id not in game
                                  or row.id.startswith(linkmap.WITH_LAYER))]
    defined: dict[str, set[str]] = {}
    out: dict[int, linkmap.Row] = {}
    for order in orders(layout):
        if own not in order:
            continue
        wanted = [row for lid in order for row in declared.get(lid, ())
                  if linkmap.with_layer(row.id) in ("", *order)]
        if not wanted:
            continue
        topics: set[str] = set()
        for lid in order:
            if lid not in game:
                if lid not in defined:
                    defined[lid] = defined_topics(lid, layout)
                topics |= defined[lid]
        for row in wanted:
            if protect.engine_fold(row.topic) in topics:
                out.setdefault(id(row), row)
    return list(out.values())


class Declared:
    """The topics `conditional_targets`' rows declare each line of a game
    links, the rows looked up as `linkmap check` looks up a line's
    (`linkmap.Manifest.for_line`): its own, those of the line a sex copy
    copies by the game's `owners` (`linkmap.line_owners`), a row of a game
    with a layer (`linkmap.with_id`, TOOL-0885), and a row naming a
    dialogue only on that dialogue's line. `owners` may be a function
    that reads them, called on the first lookup, since a mod layer's must
    load its whole game."""

    def __init__(self, rows: list[linkmap.Row],
                 owners: linkmap.Owners | Callable[[], linkmap.Owners]) -> None:
        from tools.links import linkmap  # linkmap reads this module's table
        self.manifest = linkmap.Manifest(rows)
        self._owners = owners
        # Every topic some line is declared to link: a row for one is not
        # dead (`check`).
        self.anywhere = {protect.engine_fold(row.topic) for row in rows}

    def rows(self, iid: str, topic: str | None) -> list[linkmap.Row]:
        """The rows of the line `iid` of `topic`; a topic of None, a caller
        that does not know it, takes every row of the id."""
        from tools.links import linkmap  # linkmap reads this module's table
        # A row of a game with a layer (`linkmap.with_id`) declares the
        # line in some supported order: the one that loads that layer.
        return self.manifest.for_line(iid, topic, linkmap.owner_of(self.owners(), iid, topic),
                                      loaded=None)

    def owners(self) -> linkmap.Owners:
        if callable(self._owners):
            self._owners = self._owners()
        return self._owners

    def topics(self, iid: str, topic: str | None) -> set[str]:
        """The topics of `rows`, by engine_fold."""
        return {protect.engine_fold(row.topic) for row in self.rows(iid, topic)}


def plugin_records(layer: str | None) -> Iterator[Record]:
    """Every record of the layer's ancestry's Spanish plugins."""
    layout = tree()
    dirs = [str(d) for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
    return align.load_src_dirs(dirs)


def spoken_game(layer: str | None,
                parsed: Mapping[str, list[Record]] | None = None) -> linkmap.Spoken:
    """The spoken lines of the layer's ancestry's Spanish plugins and their
    owners, as `linkmap check` reads them (linkmap.py#Spoken, the copies of
    the layer's aligned.tsv), without the speaker analysis no caller here
    reads. A dialogue file `parsed` holds (path ->
    records, `layer_records`) is not read again."""
    from tools.links import linkmap, topic_graph  # both read this module's table
    layout = tree()
    dirs = [str(d) for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
    held = parsed or {}
    files = (held[path] if path in held else align.read_json(path)
             for path in topic_graph.spanish_dialogue_files(dirs))
    return linkmap.Spoken(dirs, str(layout.aligned(layer)), es_files=files,
                          forms=forms_for_dirs(dirs), filters=False)


def live_topics(layer: str | None,
                parsed: Mapping[str, list[Record]] | None = None) -> set[str]:
    """The live Spanish Topic ids of the layer's ancestry, as the engine
    folds them (`spoken_game`)."""
    return set(spoken_game(layer, parsed).spanish.names)


def layer_records(layer: str | None) -> dict[str, list[Record]]:
    """path -> records of every file `plugin_records` reads, in its order:
    read once for both `check` and `live_topics`, since a second read of a
    file parses it again (tools/tree/shared.py)."""
    layout = tree()
    dirs = [str(d) for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
    return {path: align.read_json(path) for path in align.src_paths(dirs)}


def mod_check(layer: str, rows: list[Row]) -> tuple[list[Problem], list[Row]]:
    """`check` over a mod layer's built plugin (tools/mods/generate.py):
    a twin that takes the parent's Spanish keeps its marker, which the
    parent's `.top` maps in game, so the rows are the ancestry's and the
    live topics the translation plugins' and those of each mod layer's
    build along the ancestry, the plugin's own included
    (plan/261126-1044/D2). Only the layer's own rows can be stale, dead or
    bad, and a text the parent or a donor gives is judged as `Taken` says.
    The lines' owners are those of the merged Spanish game the build makes, as
    `linkmap check` reads it (linkmap.py#mod_side), loaded only when a
    marker names a topic the game lacks that some line is declared."""
    from tools.links import linkmap  # linkmap reads this module's table
    from tools.mods import generate, merge  # noqa: E402
    from tools.mods.renames import Maps  # noqa: E402
    layout = tree()
    built = generate.read_built(layout, layer, world=False)
    mods = [item.id for item in layout.ancestry(layer)[:-1] if item.mod is not None]
    parent = layout.layer(layer).parent
    assert parent is not None
    live = set(live_topics(parent))
    given: set[str] = set()  # the parent's live topics
    for records in [*(generate.read_built(layout, m, world=False) for m in mods), built]:
        if records is built:
            given = set(live)
        for rec in records:
            if rec.get("type") == "Dialogue" and rec.get("dialogue_type") == "Topic":
                (live.discard if merge.deleted(rec) else live.add)(
                    protect.engine_fold(str(rec.get("id") or "")))
    strings = generate.read_strings(layout, layer)
    found: dict[str, set[str]] = {}

    def absent(giver: str) -> set[str]:
        if giver not in found:
            there = given if giver == parent else given | defined_topics(giver, layout)
            found[giver] = {protect.engine_fold(row.topic)
                            for row in conditional_targets(giver, there, layout)}
        return found[giver]

    def owners() -> linkmap.Owners:
        spoken, _game = linkmap.mod_side(layer, built, strings,
                                         Maps(layout, layer, world=False), filters=False)
        return spoken.owners
    own = str(layout.place(layer, "phrase-forms"))
    problems, stale = check(rows, built, live,
                            Declared(conditional_targets(layer, live, layout), owners),
                            Taken(own, generate.text_givers(layout, layer, strings), absent))
    problems += resolution_problems(layer, used_forms(built), layout)
    return problems, [row for row in stale if row.path == own]


def write_own(layer: str, out: Path, layout: Tree | None = None) -> list[Path]:
    """Write a mod layer's own rows to `<overlay stem>.top` in `out`, or
    remove the file when it has none; the paths written. Its ancestors'
    `.top` files load before it, so it carries only the forms its own
    lines need, a markup topic's among them (DEC-0720);
    tools/mods/pack.py#pack calls it."""
    layout = layout or tree()
    found: list[tuple[str, str]] = []
    if layout.has(layer, "phrase-forms"):
        found = [(row.phrase, row.topic)
                 for row in read(str(layout.place(layer, "phrase-forms")))]
    written: list[Path] = []
    out.mkdir(parents=True, exist_ok=True)
    for content in layout.content(layer):
        path = out / f"{Path(content).stem}.top"
        if found:
            path.write_bytes(companion_bytes(found))
            written.append(path)
        elif path.exists():
            path.unlink()
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("check", "build"))
    parser.add_argument("--layer", default="", help="the layer (default: the root layer)")
    parser.add_argument("--out", type=Path, help="build: the folder (default: the layer's out)")
    args = parser.parse_args(argv)
    layer = tree().layer(args.layer).id
    if args.command == "build":
        written = build(layer, args.out or tree().out(layer))
        print(f"phrase-forms: {len(written)} .top files written")
        return 0
    rows = layer_rows(layer)
    if tree().layer(layer).mod is not None:
        problems, stale = mod_check(layer, rows)
    else:
        parsed = layer_records(layer)
        records = [rec for recs in parsed.values() for rec in recs]
        spoken = spoken_game(layer, parsed)
        live = set(spoken.spanish.names)
        problems, stale = check(rows, records, live,
                                Declared(conditional_targets(layer, live), spoken.owners))
        problems += resolution_problems(layer, used_forms(records))
    for problem in problems:
        print(problem.line())
    for row in stale:
        print(f"phrase-forms: stale {row.where()} {row.phrase} -> {row.topic} {row.note}")
    kept = len(rows) - len(stale)
    print(f"phrase-forms: {len(problems)} problems, {len(stale)} stale ({kept} kept)")
    return 0 if not problems and not stale else 1


if __name__ == "__main__":
    sys.exit(main())
