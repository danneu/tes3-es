#!/usr/bin/env python3
"""Rename a Dialogue topic id and every reference to it, across plugin trees.

Morrowind links a topic into dialogue text by matching the topic id verbatim
(case-insensitive) inside the text, so a topic whose id keeps an old
misspelling stops linking once the text is corrected. Renaming the topic means
touching every place the id is stored as an identifier:

  * the Dialogue record itself (type Dialogue, dialogue_type Topic)
  * AddTopic in DialogueInfo result scripts (field "script_text")
  * AddTopic in Script records (field "text")

AddTopic is matched case-insensitively, with or without quotes around the
topic, and with either a comma or whitespace after the function name. An
unquoted topic must run to the end of the line (or to a comment) so that a
short id is not matched inside a longer one.

DialogueInfo filter ids (filters[].id) are *not* touched. A Morrowind
dialogue filter cannot test a topic: every filter type that carries an id
names something else -- Journal a journal id, Item an item, Dead / NotId an
NPC or creature, Local / NotLocal a script variable, Global a global,
NotClass a class, NotRace a race, NotFaction a faction, NotCell a cell.
Topic ids collide with those names constantly (a topic named after an NPC,
a class, a place), so rewriting a filter that happens to match the old topic
corrupts the filter: renaming the topic "guard" once rewrote 230 NotClass
filters naming the Guard class. Filters whose id equals the old topic are
reported and left alone.

The registry row is rewritten too: `topics.tsv` says which English topic each
Spanish one translates (scripts/topics.py), so a rename that left it alone
would make the row stale and `just topics` fail. Only the rows of the masters
whose Dialogue record was actually renamed are touched.

The topic's file under NN_Dialogue/ is renamed too, keeping the SSSS_ order
prefix and deriving the slug with split.safe_name, so that a fresh unpack
produces the same filename. Files are written with rename_cell.dump: the
format split.py writes, so only the changed lines show up in a diff, but
keeping editor-only "_note" keys instead of stripping them.

Usage:
    rename_topic.py <old> <new> <src_dir>...
    rename_topic.py --dry-run <old> <new> <src_dir>...   report, write nothing
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import align
import rename_cell
import split
import topics

# Word characters for the purposes of a topic id: letters (including accented
# ones), digits and the apostrophe that Morrowind ids use.
_WORD = r"[0-9A-Za-zÀ-ɏ']"


def addtopic_patterns(old: str) -> list[re.Pattern[str]]:
    """Patterns matching an AddTopic call naming `old`.

    Group "head" is everything up to the topic text, group "topic" the id.
    """
    esc = re.escape(old)
    quoted = re.compile(
        r'(?P<head>addtopic(?:[ \t]*,[ \t]*|[ \t]+)")(?P<topic>' + esc + r')(?=")',
        re.IGNORECASE,
    )
    bare = re.compile(
        r"(?P<head>addtopic(?:[ \t]*,[ \t]*|[ \t]+))(?P<topic>"
        + esc
        + r")(?=[ \t]*(?:;|\r|\n|$))",
        re.IGNORECASE | re.MULTILINE,
    )
    return [quoted, bare]


def sub_addtopic(text: str, pats: list[re.Pattern[str]], new: str) -> tuple[str, int]:
    total = 0
    for pat in pats:
        text, n = pat.subn(lambda m: m.group("head") + new, text)
        total += n
    return text, total


def json_files(src_dir: str) -> list[str]:
    out = []
    for root, _dirs, files in os.walk(src_dir):
        for f in files:
            if f.endswith(".json"):
                out.append(os.path.join(root, f))
    return sorted(out)


def rename_in_dir(
    old: str, new: str, src_dir: str, dry_run: bool = False
) -> dict[str, int]:
    pats = addtopic_patterns(old)
    low = old.lower()
    counts = {
        "dialogue": 0,
        "script_text": 0,
        "script": 0,
        "filter_skipped": 0,
        "files": 0,
    }

    skipped_types: set[str] = set()

    for path in json_files(src_dir):
        records = split.load(path)
        if not isinstance(records, list):
            continue
        changed = False
        topic_here = False

        for rec in records:
            rtype = rec.get("type")

            if (
                rtype == "Dialogue"
                and rec.get("dialogue_type") == "Topic"
                and isinstance(rec.get("id"), str)
                and rec["id"].lower() == low
            ):
                rec["id"] = new
                counts["dialogue"] += 1
                changed = True
                topic_here = True

            if rtype == "DialogueInfo":
                st = rec.get("script_text")
                if isinstance(st, str) and st:
                    st2, n = sub_addtopic(st, pats, new)
                    if n:
                        rec["script_text"] = st2
                        counts["script_text"] += n
                        changed = True
                for flt in rec.get("filters") or []:
                    fid = flt.get("id")
                    if isinstance(fid, str) and fid.lower() == low:
                        # Never a topic reference: see the module docstring.
                        counts["filter_skipped"] += 1
                        skipped_types.add(str(flt.get("filter_type")))

            if rtype == "Script":
                txt = rec.get("text")
                if isinstance(txt, str) and txt:
                    txt2, n = sub_addtopic(txt, pats, new)
                    if n:
                        rec["text"] = txt2
                        counts["script"] += n
                        changed = True

        if not changed:
            continue

        if not dry_run:
            rename_cell.dump(records, path)
        counts["files"] += 1
        print(f"  {path}")

        if topic_here and not dry_run:
            base = os.path.basename(path)
            m = re.match(r"(\d+)_", base)
            if m:
                want = f"{m.group(1)}_{split.safe_name(new)}.json"
                if want != base:
                    dst = os.path.join(os.path.dirname(path), want)
                    # A name that differs only by case is the same path on a
                    # case-insensitive filesystem: os.path.exists then finds
                    # the file being renamed, not another one.
                    same_file = want.lower() == base.lower()
                    if os.path.exists(dst) and not same_file:
                        print(f"  warning: {dst} exists, not renaming {path}")
                    else:
                        if same_file:
                            # macOS refuses a no-op case rename in one step.
                            tmp = dst + ".tmp"
                            os.rename(path, tmp)
                            os.rename(tmp, dst)
                        else:
                            os.rename(path, dst)
                        print(f"  renamed file -> {want}")

    if skipped_types:
        print(
            f"  note: left {counts['filter_skipped']} dialogue filter id(s) "
            f"equal to {old!r} alone (filter_type "
            f"{', '.join(sorted(skipped_types))}) -- filters never name a topic"
        )
    return counts


def master_of_dir(src_dir: str) -> str:
    """The master a plugin directory translates; `align.master_of` names a file."""
    return align.master_of(os.path.join(src_dir, "_"))


def update_registry(old: str, new: str, masters: set[str],
                    path: str = topics.DEF_REGISTRY,
                    dry_run: bool = False) -> int:
    """Point the registry rows of `masters` at the new Spanish topic id."""
    registry = topics.read_registry(path)
    rows: list[topics.Row] = []
    changed = 0
    for row in registry.rows:
        if (row.kind == topics.TOPIC and row.master in masters
                and row.topic_es.lower() == old.lower()):
            row = topics.Row(row.master, row.kind, row.topic_en, new, row.note)
            changed += 1
        rows.append(row)
    if changed and not dry_run:
        topics.write_registry(path, rows)
    return changed


def main(argv: list[str]) -> None:
    dry_run = "--dry-run" in argv[1:]
    argv = [a for a in argv if a != "--dry-run"]
    if len(argv) < 4:
        sys.exit(__doc__)
    old, new, dirs = argv[1], argv[2], argv[3:]
    if not old or not new:
        sys.exit("rename_topic: old and new ids must be non-empty")

    total = {
        "dialogue": 0,
        "script_text": 0,
        "script": 0,
        "filter_skipped": 0,
        "files": 0,
    }
    print(f"{old!r} -> {new!r}")
    if dry_run:
        print("dry run: nothing will be written")
    masters: set[str] = set()
    for d in dirs:
        if not os.path.isdir(d):
            sys.exit(f"rename_topic: not a directory: {d}")
        counts = rename_in_dir(old, new, d, dry_run)
        if counts["dialogue"]:
            masters.add(master_of_dir(d))
        for k, v in counts.items():
            total[k] += v

    if masters:
        rows = update_registry(old, new, masters, dry_run=dry_run)
        print(f"  topics.tsv rows {'to update' if dry_run else 'updated'}: "
              f"{rows} ({', '.join(sorted(masters))})")
        if not rows:
            print("  warning: no registry row named that topic; "
                  "run `python3 scripts/topics.py check`")

    print(
        f"  Dialogue records: {total['dialogue']}, "
        f"AddTopic in result scripts: {total['script_text']}, "
        f"AddTopic in Script records: {total['script']}, "
        f"filter ids left alone: {total['filter_skipped']}, "
        f"files {'to write' if dry_run else 'written'}: {total['files']}"
    )
    if total["dialogue"] == 0:
        print("  warning: no Dialogue Topic record carried that id")


if __name__ == "__main__":
    main(sys.argv)
