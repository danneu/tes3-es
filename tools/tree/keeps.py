#!/usr/bin/env python3
"""One reader and one policy for the TSV exception files the checkers read.

An exception file names what it excuses, one row per finding the owner
reviewed and accepted, with the reason in the last column. A row that
excuses nothing is a problem of its own: it is the record of a decision
that no longer describes the tree. Every checker that reads one of these
files reports its stale rows one line each and exits 1 (TOOL-0181).

The exception files of a layer (tools/layout.py names them by part), their
columns and the column a `*` may stand in:

    link-keep                 id, topic, note
    coverage-keep             side, type, id, field, note (`*` field)
    dupes-keep                kind, topic, id, note       (`*` id)
    twins-keep                kind, who, en, variants, note  (pinned variants)
    twins-sex-words           masculine, feminine, note
    esm-drift-keep            type, id, field, note       (`*` field)
    typography-keep           rule, record, note
    voice-text-keep           id, clip, note
    audience-keep             id, topic, spanish, note    (pinned spanish)
    speaker-sex-keep          id, topic, spanish, note    (pinned spanish)
    named-sex-keep            record, topic, span, note   (pinned span)
    clash-keep                layer, record, also, pin, note  (pinned pin)
    cell-parts-keep           cell, part, spanish, note   (pinned spanish)
    cell-names-kept           cell, note
    unseen-keep               script, code, note          (pinned code)
    hold-keep                 script, code, note          (pinned code)
    shared-names-keep         family, spanish, english, note  (pinned english)
    name-mentions-keep        kind, record, english, pin, note  (pinned pin)
    shipped-topics-keep       topic, note

Each checker names its own columns in its `keeps.read` call, which is the
authority; other TSV files of the tree (the ratchet, read by
tools/checks/runner.py) use this reader too.

A hyperlink exception is a row of the layer's links.tsv, which has its own
reader (`linkmap.read_map`) and its own stale rule (`linkmap check`). The
two topic-graph keep files it replaced were deleted (TOOL-0301).

The format is the same in all of them:

  * a line whose first non-blank character is `#` is a comment, and a blank
    line is ignored. `#` is not a comment character inside a row: the notes
    are prose;
  * one comment line is the header, and names the columns separated by tabs
    (`# side<TAB>type<TAB>id<TAB>field<TAB>note`). It is required: a file
    whose header does not match what the checker asks for is an error, not
    a silently mis-read file;
  * a row has exactly as many tab-separated fields as the header names.
    Every field is required and is stripped of surrounding blanks -- the
    note included, so a row always says why;
  * a key column may hold `*` only where the checker allows it, and a `*`
    row is stale on the same terms as any other: it matched nothing;
  * two rows with the same key are an error, not a silent overwrite.

Keys are compared folded as the engine folds an id
(tools/tree/fold.py#engine_fold: A to Z only), save a pinned column. A
pinned column holds the text the row judged, compared exactly: a row that names a record by its id alone keeps
excusing it after any rewording, unseen, while a row pinned to the text
excuses nothing once the text changes, so it goes stale and the finding
comes back to be judged afresh (as tools/checks/notes.py pins a note). A
checker builds a finding's key with `Keeps.key`, which folds every column
but the pinned ones. `Keeps.match` returns the key that excuses a finding -- the exact
row, else the wildcard rule -- and the caller collects those in a `used`
set. `Keeps.stale(used)` turns that into the rows nothing used, and
`summary` writes the standard `K stale (J kept)` fragment of the summary
line every one of these checkers ends with.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field

from tools.tree.fold import engine_fold

ANY = "*"

# One row's key: the key columns, case-folded, in the file's own order.
Key = tuple[str, ...]


@dataclass(frozen=True)
class Row:
    """One exception row, with the place it was written."""
    key: Key                    # the key columns, case-folded
    values: tuple[str, ...]     # the key columns as the file spells them
    note: str
    path: str
    line: int

    def where(self) -> str:
        return f"{os.path.basename(self.path)}:{self.line}"

    def shown(self) -> str:
        return " ".join(self.values)

    def stale_line(self, check: str) -> str:
        """The one line a checker prints for a stale row."""
        return f"{check}: stale {self.where()} {self.shown()} {self.note}"


@dataclass(frozen=True)
class Keeps:
    """The rows of one exception file, keyed case-folded."""
    path: str
    columns: tuple[str, ...]    # the key columns, the note column dropped
    wildcard: tuple[str, ...]   # the key columns a `*` may stand in
    rows: dict[Key, Row]
    pinned: tuple[str, ...] = ()  # the key columns compared exactly

    def __contains__(self, key: Key) -> bool:
        return key in self.rows

    def __len__(self) -> int:
        return len(self.rows)

    def note(self, key: Key) -> str:
        return self.rows[key].note

    def key(self, *values: str) -> Key:
        """A finding's key: its key columns stripped, as a row's fields are,
        and case-folded save the pinned."""
        if len(values) != len(self.columns):
            raise ValueError(f"{self.path}: a key has {len(self.columns)} columns")
        return tuple(v.strip() if c in self.pinned else engine_fold(v.strip())
                     for c, v in zip(self.columns, values))

    def match(self, key: Key) -> Key | None:
        """The key that excuses this finding: the exact row, else a rule."""
        if key in self.rows:
            return key
        for column in self.wildcard:
            index = self.columns.index(column)
            rule = key[:index] + (ANY,) + key[index + 1:]
            if rule in self.rows:
                return rule
        return None

    def stale(self, used: set[Key]) -> list[Row]:
        """The rows nothing used, in the order the file lists them."""
        return [row for key, row in self.rows.items() if key not in used]


def read(path: str, columns: tuple[str, ...], wildcard: tuple[str, ...] = (),
         choices: dict[str, tuple[str, ...]] | None = None,
         pinned: tuple[str, ...] = ()) -> Keeps:
    """Read one exception file. A missing file excuses nothing.

    `columns` names every column, the note last; `wildcard` names the key
    columns a `*` may stand in; `choices` restricts a column to a fixed set
    of values (`side`, `kind`); `pinned` names the key columns that hold
    the judged text, compared exactly.
    """
    if len(columns) < 2 or columns[-1] != "note":
        raise ValueError(f"{path}: the last column must be the note")
    keys = columns[:-1]
    for column in wildcard + pinned:
        if column not in keys:
            raise ValueError(f"{path}: no key column named {column!r}")
    if set(wildcard) & set(pinned):
        raise ValueError(f"{path}: a pinned column cannot take *")
    rows: dict[Key, Row] = {}
    if not path or not os.path.exists(path):
        return Keeps(path, keys, wildcard, rows, pinned)
    header = False
    with open(path, encoding="utf-8") as stream:
        for number, raw in enumerate(stream, 1):
            body = raw.rstrip("\n")
            if not body.strip():
                continue
            if body.lstrip().startswith("#"):
                named = tuple(p.strip() for p in
                              body.lstrip().lstrip("#").split("\t"))
                if named == columns:
                    header = True
                continue
            parts = [p.strip() for p in body.split("\t")]
            if len(parts) != len(columns):
                raise ValueError(f"{path}:{number}: need "
                                 + "<TAB>".join(columns))
            values, note = tuple(parts[:-1]), parts[-1]
            for column, value in zip(keys, values):
                if not value:
                    raise ValueError(f"{path}:{number}: {column} is required")
                if value == ANY and column not in wildcard:
                    raise ValueError(f"{path}:{number}: {column} cannot be *")
                allowed = (choices or {}).get(column)
                if allowed is not None and value not in allowed:
                    raise ValueError(f"{path}:{number}: {column} must be "
                                     + " or ".join(allowed))
            if not note:
                raise ValueError(f"{path}:{number}: a row needs a note")
            key: Key = tuple(v if c in pinned else engine_fold(v)
                             for c, v in zip(keys, values))
            if key in rows:
                raise ValueError(f"{path}:{number}: duplicate row, "
                                 f"already at line {rows[key].line}")
            rows[key] = Row(key, values, note, path, number)
    if not header:
        raise ValueError(f"{path}: no `# " + "<TAB>".join(columns)
                         + "` header line")
    return Keeps(path, keys, wildcard, rows, pinned)


@dataclass(frozen=True)
class ShownKeeps(Keeps):
    """Keep rows whose pinned text may hold markers: each row is found by
    its text as written, and also by its text as the window shows it
    (TOOL-0806). The caller says which a finding may use."""
    # A row's key with its text as shown, to the row's own key.
    aliases: dict[Key, Key] = field(default_factory=dict)

    def match_shown(self, key: Key) -> Key | None:
        """The row that excuses a finding the engine shows as hypertext:
        one keyed by its text as written, else by its text as shown. The
        finding's own text is read once, by the caller; a text shown once
        is never read again."""
        hit = self.match(key)
        return hit if hit is not None else self.aliases.get(key)


def with_shown(keep: Keeps, column: str, show: Callable[[str], str]) -> ShownKeeps:
    """`keep` with each row also keyed by `show` of its text in `column`;
    two rows alike once shown are refused."""
    at = keep.columns.index(column)
    aliases: dict[Key, Key] = {}
    for key, row in keep.rows.items():
        alias = keep.key(*key[:at], show(key[at]), *key[at + 1:])
        if alias == key:
            continue
        other = alias if alias in keep.rows else aliases.get(alias)
        if other is not None:
            raise ValueError(f"{row.where()}: the same as {keep.rows[other].where()} "
                             "once its markers read as shown")
        aliases[alias] = key
    return ShownKeeps(keep.path, keep.columns, keep.wildcard, keep.rows, keep.pinned, aliases)


def summary(stale: int, kept: int) -> str:
    """The standard fragment every one of these summary lines ends with."""
    return f"{stale} stale ({kept} kept)"
