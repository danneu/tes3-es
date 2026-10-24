"""Every record note is pinned to the text it justifies (plan/261022-1259/I2, I3).

Usage: python3 -m tools.checks.notes [--layer ID] [--aligned TSV]

A record's `_note` carries a `_note_pin`: the hash of the English and
Spanish text of every record that shows the note, the owner and its copies,
the player-visible literals of their scripts included (tools/tree/notes.py). The gate fails, one line each:

  * stale: the pin no longer matches, so a record that shows the note
    changed since someone last confirmed it;
  * unpinned: a note without a pin; orphan pin: a pin without a note;
  * not owner: a note on a copy of a line (a female twin, a speaker-sex
    copy), which shows its chain's original line's note instead, or on a
    later plugin's copy of a record (`notes.first_copy`);
  * long: a note over tools/tree/notes.py#LIMIT characters, or an empty one;
  * keep repeat: a note that repeats the reason of a keep row naming the
    same record (`keep_reasons`). The keep row is where a reason a check
    consumes lives (plan/261022-1259/D13). A repeat is the same words once
    case, accents and punctuation are folded, or a difflib ratio of at
    least REPEAT_RATIO, which catches a reworded copy but not a note that
    adds the record's own evidence to the reason.

A stale note is re-read against the text, then re-pinned or dropped with
tools/edit/notes.py. The English comes from the aligned table `align`
writes. Prints `notes: <n> problems, <m> notes` last; exits 1 on any
problem.
"""
from __future__ import annotations

import argparse
import collections
from difflib import SequenceMatcher
import os
import re
import sys

from tools.layout import Tree, tree
from tools.terms.term_store import normalize
from tools.tree import notes
from tools.tree.notes import English

# The difflib ratio of two folded texts from which a note repeats a reason.
REPEAT_RATIO = 0.85
# The layer's record lists ("Type:id # reason") and the keep tables, with
# the column of their record key and the type, when the table names one.
LISTS = ("variety-keep", "spell-nofix", "spell-skip")
# part -> (the column of the key, how the key names the record)
TABLES: dict[str, tuple[int, str]] = {
    "typography-keep": (1, "type:id"),
    "esm-drift-keep": (1, "id"),
    "coverage-keep": (2, "id"),
    "link-keep": (0, "id"),
    "voice-text-keep": (0, "id"),
}
WORDS = re.compile(r"\W+")

# lowercased id -> [(where the row is, the folded reason)]
Reasons = dict[str, list[tuple[str, str]]]


def folded(text: str) -> str:
    return WORDS.sub(" ", normalize(text)).strip()


def keep_reasons(layout: Tree, layer: str) -> Reasons:
    """The reasons of every keep row that names one record."""
    found: Reasons = collections.defaultdict(list)
    for part in (*LISTS, *TABLES):
        if not layout.has(layer, part):
            continue
        path = layout.place(layer, part)
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if part in LISTS:
                key, _hash, reason = line.partition("#")
                rid = key.strip().partition(":")[2]
            else:
                cols = line.split("\t")
                column, shape = TABLES[part]
                if len(cols) <= column + 1:
                    continue
                key, reason = cols[column].strip(), cols[-1]
                rid = key.partition(":")[2] if shape == "type:id" else key
            if rid and reason.strip():
                found[rid.lower()].append((part, folded(reason)))
    return dict(found)


def repeats(note: str, reasons: list[tuple[str, str]]) -> str | None:
    """The keep part whose reason `note` repeats, or None."""
    mine = folded(note)
    for part, reason in reasons:
        if mine == reason or SequenceMatcher(None, mine, reason).ratio() >= REPEAT_RATIO:
            return part
    return None


def check(dirs: list[str], aligned: str, reasons: Reasons,
          dumps: list[str] | None = None) -> tuple[list[str], int]:
    """(one line per problem, the number of notes); `dumps` are the English
    master dumps, for the English of a script a pin covers."""
    files = list(notes.noted_files(dirs))
    ids: set[str] = set()
    for _path, records in files:
        ids |= notes.file_ids(records)
    english = English.read(aligned, ids, dumps or [])
    problems: list[str] = []
    count = 0
    for path, records in files:
        found = notes.owners(records, path, english)
        ks = notes.keys(records)
        where = os.path.relpath(path)
        for pos, rec in enumerate(records):
            has_note, has_pin = notes.NOTE in rec, notes.PIN in rec
            if not has_note and not has_pin:
                continue
            rtype, rid, topic = ks[pos]
            name = f"{where}: {rtype}:{rec.get('id')}" + (f" [{topic}]" if topic else "")
            if not has_note:
                problems.append(f"notes: {name}: orphan pin: a `_note_pin` without a note")
                continue
            count += 1
            note = rec[notes.NOTE]
            owner = found[pos]
            if owner != pos:
                problems.append(f"notes: {name}: not owner: the line copies "
                                f"{records[owner].get('id')}, whose note it shows; "
                                "move the note there")
                continue
            first = notes.first_copy([os.path.abspath(path), *english.holders(ks[pos])], dirs)
            if first != os.path.abspath(path):
                problems.append(f"notes: {name}: not owner: the record copies the one in "
                                f"{os.path.relpath(first)}, whose note it shows; "
                                "move the note there")
                continue
            problem = notes.text_problem(note)
            if problem:
                problems.append(f"notes: {name}: long: {problem}")
                continue
            part = repeats(note, reasons.get(rid, []))
            if part is not None:
                problems.append(f"notes: {name}: keep repeat: the {part} row says this; "
                                "drop the note or keep only what it adds")
            if not has_pin:
                problems.append(f"notes: {name}: unpinned: confirm it with "
                                f"`python3 -m tools.edit.notes pin {rtype} \"{rec.get('id')}\""
                                + (f" --topic \"{topic}\"" if topic else "") + "`")
            elif rec[notes.PIN] != notes.pin(records, notes.members(found, pos), path,
                                             english):
                problems.append(f"notes: {name}: stale: a line that shows the note changed; "
                                "re-read it, then `python3 -m tools.edit.notes pin` or "
                                f"`drop` {rtype} \"{rec.get('id')}\""
                                + (f" --topic \"{topic}\"" if topic else ""))
    return problems, count


def mod_problems(layout: Tree, layer: str) -> tuple[list[str], int]:
    """A mod layer's store notes (tools/mods/store.py): not long and not
    empty. A store note needs no pin: each owned string's `_english`
    fingerprint already says when the English it was written for moved."""
    from tools.mods import store
    found = store.read(layout, layer)
    problems: list[str] = []
    for key, note in found.notes.items():
        problem = notes.text_problem(note)
        if problem:
            problems.append(f"notes: {store.show_key(key)}: long: {problem}")
    return problems, len(found.notes)


def mod_main(layout: Tree, layer: str) -> int:
    problems, count = mod_problems(layout, layer)
    for line in problems:
        print(line)
    print(f"notes: {len(problems)} problems, {count} notes")
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--aligned", help="the aligned table (default: the layer's)")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    if layout.layer(layer).mod is not None:
        return mod_main(layout, layer)
    aligned = args.aligned or str(layout.aligned(layer))
    if not os.path.exists(aligned):
        print(f"notes: {aligned} is missing; run `just align` first", file=sys.stderr)
        return 1
    problems, count = check([str(d) for d in layout.plugin_dirs(layer)], aligned,
                            keep_reasons(layout, layer),
                            [str(layout.english(m)) for m in layout.masters(layer)])
    for line in problems:
        print(line)
    print(f"notes: {len(problems)} problems, {count} notes")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
