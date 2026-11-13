#!/usr/bin/env python3
"""Alignment coverage: every live field of either language is in a pair.

Usage:
    python3 -m tools.checks.coverage check [--layer <id>] [--gaps <tsv>]
                                           [--keep <tsv>] [--out <tsv>]

The defaults are the layer's (tools/layout.py): the coverage sidecar of its
aligned table, its `coverage-keep` file and a report in its tmp folder.

The aligned table only ever holds pairs, so the two remainders are invisible
in it: a live English field the Spanish never translates, and a live Spanish
field with no English original. `tools/tree/align.py` collects both while the
records are in memory and writes them to `<aligned>.coverage.tsv` (see
`align.Coverage`); `just align` is the only producer, and this script is the
gate. The table stays pairs only, since every reader of it reads its rows as
pairs. Nothing here parses the plugins again.

What "live" means is what the alignment means by it, and nothing more:

  * the types and fields in `align.FIELDS` -- the translatable text of a
    record. Ids, numbers and every other field are not text;
  * and one more field, `Script text`, for an English Script whose source
    shows the player text (a MessageBox, Choice or Say literal,
    tools/tree/literals.py). It is paired when a Spanish plugin carries a
    Script of that id at all; the gap row shows its literals. A dead or
    debug script (attached to nothing, or to an object no master places)
    takes a keep row that says so;
  * a DELETED record is not there, and neither is one of a DELETED topic;
  * an empty or blank field is not a gap on either side;
  * Cell names and Dialogue topic ids are the record's identity rather than
    a field of it, so they are outside the table by construction: the topic
    pairing is gated by `just topics`; a cell name, a Region's name and the
    two cell settings keep the master's (DEC-0634), and their Spanish is a
    cell-names.tsv row that `cell-names` checks.

What it reports (one line each on stderr, exit 1 if any):
  * `en-only`: an English field of Morrowind, Tribunal or Bloodmoon that no
    Spanish record translates -- the English text is what the player sees;
  * `es-only`: a Spanish field with no English original -- either a
    Spanish-only addition or an entry the pairing could not place;
  * `stale`: a row of the exception file that excused nothing. An exception
    that has stopped applying is a problem of its own: it is the record of a
    decision that no longer describes the tree.

Exceptions are read by `tools/tree/keeps.py`, on the terms every exception file
of the tree keeps (see its docstring):

    the `coverage-keep` file    side<TAB>type<TAB>id<TAB>field<TAB>note

`side` is `en` or `es`, `type` and `id` name the record, and `field` may be
`*` for every field of it. A row is for a gap that is not one -- an entry the
English master ships twice, a Spanish-only record, a dead entry -- never for
a line nobody has translated yet: that is a translation run, not a note.

Summary on stderr, so a caller keeps stdout free:
    coverage: N en-only, M es-only, K stale (J kept) -> <out>
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass

from tools.tree import align  # noqa: E402
from tools.tree import keeps  # noqa: E402
from tools.tree.atomic import atomic_text  # noqa: E402

from tools.layout import tree  # noqa: E402

COLUMNS = ("problem", "type", "id", "field", "topic", "layer", "source", "text")
KEEP_COLUMNS = ("side", "type", "id", "field", "note")
KEEP_WILDCARD = ("field",)
SIDES = ("en", "es")
ANY_FIELD = keeps.ANY
TEXT_WIDTH = 80

# (side, type lower, id lower, field lower); the field may be ANY_FIELD.
Key = tuple[str, str, str, str]


@dataclass(frozen=True)
class Problem:
    """One row of the report."""
    kind: str      # "en-only", "es-only" or "stale"
    type: str
    id: str
    field: str
    topic: str
    layer: str
    source: str
    text: str
    keep: keeps.Row | None = None   # the exception row, on a `stale` problem

    def line(self) -> str:
        if self.keep is not None:
            return self.keep.stale_line("coverage")
        where = f" in {self.topic}" if self.topic else ""
        return (f"coverage: {self.kind}: {self.type} {self.id} "
                f"{self.field}{where}: {self.text}")

    def row(self) -> list[str]:
        return [self.kind, self.type, self.id, self.field, self.topic,
                self.layer, self.source, self.text]


def short(text: str, width: int = TEXT_WIDTH) -> str:
    """The first `width` characters of an escaped field, for the report."""
    return text[:width]


def read_gaps(path: str) -> list[dict[str, str]]:
    """The rows of `<aligned>.coverage.tsv`, as align.py wrote them."""
    if not os.path.exists(path):
        raise ValueError(f"{path}: not there; run `just align` first")
    out: list[dict[str, str]] = []
    with open(path, encoding="utf-8") as stream:
        header = stream.readline().rstrip("\n").split("\t")
        if tuple(header) != align.COVERAGE_COLUMNS:
            raise ValueError(f"{path}: expected columns "
                             + ", ".join(align.COVERAGE_COLUMNS))
        for number, raw in enumerate(stream, 2):
            parts = raw.rstrip("\n").split("\t")
            if len(parts) != len(header):
                raise ValueError(f"{path}:{number}: {len(parts)} columns")
            row = dict(zip(header, parts))
            if row["side"] not in SIDES:
                raise ValueError(f"{path}:{number}: unknown side {row['side']!r}")
            out.append(row)
    return out


def read_keep(path: str) -> keeps.Keeps:
    """The exception rows, on the shared terms of tools/tree/keeps.py."""
    return keeps.read(path, KEEP_COLUMNS, KEEP_WILDCARD, {"side": SIDES})


def keys_for(row: dict[str, str]) -> Key:
    """The exact key of a gap row; `Keeps.match` adds the whole-record rule."""
    return (row["side"], row["type"].lower(), row["id"].lower(),
            row["field"].lower())


def review(gaps: list[dict[str, str]], keep: keeps.Keeps
           ) -> tuple[list[Problem], int]:
    """(the problems, how many gaps the exceptions excused)."""
    problems: list[Problem] = []
    used: set[keeps.Key] = set()
    kept = 0
    for row in gaps:
        excuse = keep.match(keys_for(row))
        if excuse is not None:
            used.add(excuse)
            kept += 1
            continue
        problems.append(Problem(
            kind=f"{row['side']}-only", type=row["type"], id=row["id"],
            field=row["field"], topic=row["topic"], layer=row["layer"],
            source=row["source"], text=short(row["text"])))
    for row in keep.stale(used):
        side, rtype, rid, field = row.values
        problems.append(Problem(
            kind="stale", type=rtype, id=rid, field=field, topic="",
            layer="", source=row.where(),
            text=f"excuses no {side} gap: {short(row.note)}", keep=row))
    problems.sort(key=lambda p: (p.kind, p.type, p.topic, p.id, p.field))
    return problems, kept


def counts(problems: list[Problem]) -> tuple[int, int, int]:
    return (sum(1 for p in problems if p.kind == "en-only"),
            sum(1 for p in problems if p.kind == "es-only"),
            sum(1 for p in problems if p.kind == "stale"))


def write_report(out: str, problems: list[Problem]) -> None:
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with atomic_text(out) as stream:
        stream.write("\t".join(COLUMNS) + "\n")
        for problem in problems:
            stream.write("\t".join(problem.row()) + "\n")


def check(gaps_path: str, keep_path: str, out: str) -> int:
    problems, kept = review(read_gaps(gaps_path), read_keep(keep_path))
    for problem in problems:
        print(problem.line(), file=sys.stderr)
    write_report(out, problems)
    en_only, es_only, stale = counts(problems)
    print(f"coverage: {en_only} en-only, {es_only} es-only, "
          f"{keeps.summary(stale, kept)} -> {out}", file=sys.stderr)
    return 1 if en_only or es_only or stale else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check",))
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--gaps", help="the sidecar `just align` writes beside the table")
    parser.add_argument("--keep", help="accepted gaps (side, type, id, field, note)")
    parser.add_argument("--out", help="TSV report to write")
    args = parser.parse_args(argv[1:])
    try:
        layout = tree()
        layer = layout.layer(args.layer).id
        gaps = args.gaps or align.coverage_path(str(layout.aligned(layer)))
        keep = args.keep or str(layout.path(layer, "coverage-keep"))
        out = args.out or str(layout.tmp(layer) / "coverage.tsv")
        return check(gaps, keep, out)
    except (OSError, ValueError, KeyError) as error:
        print(f"coverage: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
