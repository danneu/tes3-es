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
(`mod_check`). Summary:
    phrase-forms: N problems, M stale (K kept)
Exit 1 on any problem or stale row.

A mod layer's own rows ship as `<overlay stem>.top` (`write_own`).
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tools.build.companions import companion_bytes
from tools.layout import LayoutError, Tree, tree
from tools.tree import align, markers, protect
from tools.tree.literals import script_literals

COLUMNS: tuple[str, ...] = ("phrase", "topic", "note")
ENCODING = "cp1252"
FORBIDDEN = ("\t", "@", "#", "\r", "\n")

Record = dict[str, Any]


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
    record (`declared_for`)."""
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


def check(rows: list[Row], records: Iterable[Record], live: set[str],
          conditional: Mapping[str, set[str]] | None = None
          ) -> tuple[list[Problem], list[Row]]:
    """(problems, unused rows) for the table against the records.

    `live` holds the live Spanish Topic ids as the engine folds them
    (tools/tree/fold.py#engine_fold): a row whose topic differs from
    its id in a capital the engine does not fold opens nothing, and a
    marker with no row opens its form's topic only where the fold finds
    it among them. The rule is one for every topic (module doc).
    `conditional` (where -> folded topics, `conditional_targets`) names
    the topics a layer outside the game declares a text links: a
    marker or row naming one of them may name nothing here.
    """
    conditional = conditional or {}
    anywhere = {topic for topics in conditional.values() for topic in topics}
    problems: list[Problem] = []
    by_phrase = {row.phrase: row for row in rows}
    used: set[str] = set()
    for row in rows:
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
            problems.append(Problem("dead", row.where(),
                                    f"{row.phrase} -> {row.topic}: no live Spanish topic"))
    for where, text, parsed, dialogue in marked_texts(records):
        declared = (declared_for(conditional, where.partition(" ")[2], dialogue)
                    if where.startswith("DialogueInfo ") else set())
        for _beg, _end, form in markers.explicit(text):
            key = markers.lookup_key(form)
            if not parsed:
                problems.append(Problem("misplaced", where,
                                        f"@{key}# where the engine shows the marks"))
            elif key in by_phrase:
                used.add(key)
                target = protect.engine_fold(by_phrase[key].topic)
                if target not in live and target in anywhere and target not in declared:
                    problems.append(Problem("unmapped", where,
                                            f"@{key}# opens {by_phrase[key].topic!r}, which "
                                            "this game lacks and no layer loaded with it "
                                            "declares for this line"))
            elif (protect.engine_fold(key) not in live
                  and protect.engine_fold(key) not in declared):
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
                        layout: Tree | None = None) -> dict[str, set[str]]:
    """where -> folded topics: for each line of the layer's game, the topics
    absent from its game (`live`) that a layer outside that game declares the
    line links (a `link` row of its links.tsv) in a supported order that
    defines the topic (`orders`, `defined_topics`). The owner of a line's
    text marks such a mention, and it shows plain where the topic is absent
    (the plan's I3, B+). Anything else that names no topic stays an error."""
    from tools.links import linkmap  # linkmap reads this module's table
    layout = layout or tree()
    own = layout.layer(layer).id
    game = {item.id for item in layout.ancestry(own)}
    declared: dict[str, list[tuple[tuple[str, str], str]]] = {}
    for item in layout.ordered():
        if item.id in game or not layout.has(item.id, "links"):
            continue
        rows = linkmap.read_map(str(layout.place(item.id, "links")),
                                layered=item.mod is not None)
        declared[item.id] = [((row.id, row.dialogue), protect.engine_fold(row.topic))
                             for row in rows if row.kind == "link"
                             and protect.engine_fold(row.topic) not in live]
    defined: dict[str, set[str]] = {}
    out: dict[str, set[str]] = {}
    for order in orders(layout):
        if own not in order:
            continue
        wanted = [(lid, pair) for lid in order for pair in declared.get(lid, ())]
        if not wanted:
            continue
        topics: set[str] = set()
        for lid in order:
            if lid not in game:
                if lid not in defined:
                    defined[lid] = defined_topics(lid, layout)
                topics |= defined[lid]
        for _lid, ((iid, dialogue), topic) in wanted:
            if topic in topics:
                # A female twin reads its male line's rows (TOOL-0276,
                # linkmap.py#Manifest.for_line), so the row declares both.
                for where in {iid, align.twin_id(iid)}:
                    out.setdefault(where_key(where, dialogue), set()).add(topic)
    return out


def where_key(iid: str, dialogue: str = "") -> str:
    """The key of `conditional_targets` for the rows of the line `iid`:
    "DialogueInfo <id>", and "@<dialogue>" after it, folded, for a row that
    names the dialogue of a reused id, which linkmap applies to that
    dialogue's line alone (linkmap.py#Manifest.for_line)."""
    return f"DialogueInfo {iid}" + (f"@{protect.engine_fold(dialogue)}" if dialogue else "")


def declared_for(conditional: Mapping[str, set[str]], iid: str, dialogue: str) -> set[str]:
    """The topics `conditional` declares for the line `iid` of the
    dialogue `dialogue`: its rows that name no dialogue and those that name
    this one. A caller that does not know the dialogue (a batch item with
    no meta.topic, which names its record only while the id sits in one
    dialogue: tools/edit/batch.py#copies_of) gets every row of the id."""
    out = set(conditional.get(where_key(iid), ()))
    if dialogue:
        return out | set(conditional.get(where_key(iid, dialogue), ()))
    prefix = where_key(iid) + "@"
    for where, topics in conditional.items():
        if where.startswith(prefix):
            out |= topics
    return out


def with_owners(conditional: Mapping[str, set[str]], owners: Mapping[str, str]
                ) -> dict[str, set[str]]:
    """`conditional` with each copy `owners` names given, beside what it
    holds, the topics declared for the line it copies. `owners` maps a copy
    id to the id it copies, either one parent of a chain (FmF -> Fm -> Mm);
    the walk follows it to the root apart from order, and a cycle stops it,
    as `topic_collisions.copy_owners` walks one."""
    out = {where: set(topics) for where, topics in conditional.items()}
    # id -> (the "@<dialogue>" of `where_key`, or "", -> topics)
    by_id: dict[str, dict[str, set[str]]] = {}
    for where, topics in conditional.items():
        if where.startswith("DialogueInfo "):
            iid, at, dialogue = where.partition(" ")[2].partition("@")
            by_id.setdefault(protect.engine_fold(iid), {})[at + dialogue] = topics
    step = {protect.engine_fold(copy): parent for copy, parent in owners.items()}
    for copy in owners:
        root, seen = copy, {protect.engine_fold(copy)}
        while protect.engine_fold(root) in step:
            parent = step[protect.engine_fold(root)]
            if protect.engine_fold(parent) in seen:
                break
            root = parent
            seen.add(protect.engine_fold(root))
        declared = by_id.get(protect.engine_fold(root), {}) if root != copy else {}
        for suffix, topics in declared.items():
            out.setdefault(f"DialogueInfo {copy}{suffix}", set()).update(topics)
    return out


def with_copies(conditional: Mapping[str, set[str]], records: Iterable[Record],
                copies: set[str]) -> dict[str, set[str]]:
    """`conditional` with each line among `records` (in plugin order) that
    `copies` (engine_fold ids, topic_graph.py#aligned_copies) names and
    that copies the line before it (align.sex_copy_of) given the topics
    declared for that line, followed down a chain of copies (`with_owners`),
    as linkmap gives a copy its sibling's rows (TOOL-0276,
    topic_collisions.py#copy_owners)."""
    owner: dict[str, str] = {}
    prev: Record | None = None
    before: Record | None = None
    for rec in records:
        if rec.get("type") != "DialogueInfo":
            prev = before = None
            continue
        copied = align.sex_copy_of(rec, prev, before)
        if copied and protect.engine_fold(str(rec.get("id") or "")) in copies:
            owner[str(rec.get("id") or "")] = copied
        prev, before = rec, prev
    return with_owners(conditional, owner)


def plugin_records(layer: str | None) -> Iterator[Record]:
    """Every record of the layer's ancestry's Spanish plugins."""
    layout = tree()
    dirs = [str(d) for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
    return align.load_src_dirs(dirs)


def live_topics(layer: str | None,
                parsed: Mapping[str, list[Record]] | None = None) -> set[str]:
    """The live Spanish Topic ids of the layer's ancestry, as the engine
    folds them. A dialogue file `parsed` holds (path -> records, `layer_records`) is not
    read again."""
    from tools.links import topic_graph  # topic_graph reads this module's table
    layout = tree()
    dirs = [str(d) for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
    held = parsed or {}
    files = (held[path] if path in held else align.read_json(path)
             for path in topic_graph.spanish_dialogue_files(dirs))
    side, _lines, _topics, _dead = topic_graph.scan_spanish_files(
        files, forms_for_dirs(dirs), structural=False)
    return set(side.names)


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
    (plan/261126-1044/D2). Only the layer's own rows can be stale."""
    from tools.mods import generate  # noqa: E402
    layout = tree()
    built = generate.read_built(layout, layer, world=False)
    mods = [item.id for item in layout.ancestry(layer)[:-1] if item.mod is not None]
    live = live_topics(layout.layer(layer).parent) | {
        protect.engine_fold(str(rec.get("id") or ""))
        for records in [*(generate.read_built(layout, m, world=False) for m in mods), built]
        for rec in records
        if rec.get("type") == "Dialogue" and rec.get("dialogue_type") == "Topic"}
    problems, stale = check(rows, built, live, conditional_targets(layer, live, layout))
    problems += resolution_problems(layer, used_forms(built), layout)
    own = str(layout.place(layer, "phrase-forms"))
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
        from tools.links import topic_graph  # topic_graph reads this module's table
        parsed = layer_records(layer)
        records = [rec for recs in parsed.values() for rec in recs]
        live = live_topics(layer, parsed)
        problems, stale = check(rows, records, live,
                                with_copies(conditional_targets(layer, live), records,
                                            topic_graph.aligned_copies(layer)))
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
