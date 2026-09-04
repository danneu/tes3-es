#!/usr/bin/env python3
"""Rename a Dialogue topic id and every reference to it, across plugin trees.

Morrowind links a topic into dialogue text by matching the topic id verbatim
(case-insensitive) inside the text, so a topic whose id keeps an old
misspelling stops linking once the text is corrected. Renaming the topic means
touching every place the id is stored as an identifier:

  * the Dialogue record itself (type Dialogue, dialogue_type Topic)
  * AddTopic in DialogueInfo result scripts (field "script_text")
  * AddTopic in Script records (field "text")
  * DialogueInfo filter ids (filters[].id) that name the topic exactly

AddTopic is matched case-insensitively, with or without quotes around the
topic, and with either a comma or whitespace after the function name. An
unquoted topic must run to the end of the line (or to a comment) so that a
short id is not matched inside a longer one.

The topic's file under NN_Dialogue/ is renamed too, keeping the SSSS_ order
prefix and deriving the slug with split.safe_name, so that a fresh unpack
produces the same filename. Files are written with rename_cell.dump: the
format split.py writes, so only the changed lines show up in a diff, but
keeping editor-only "_note" keys instead of stripping them.

Usage:
    rename_topic.py <old> <new> <src_dir>...
"""

import os
import re
import sys

import rename_cell
import split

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


def rename_in_dir(old: str, new: str, src_dir: str) -> dict[str, int]:
    pats = addtopic_patterns(old)
    low = old.lower()
    counts = {"dialogue": 0, "script_text": 0, "script": 0, "filter": 0, "files": 0}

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
                        flt["id"] = new
                        counts["filter"] += 1
                        changed = True
                        print(
                            f"  warning: {path}: renamed a filter id matching "
                            f"the topic (filter_type "
                            f"{flt.get('filter_type')!r}) -- check this is "
                            f"really a topic reference"
                        )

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

        rename_cell.dump(records, path)
        counts["files"] += 1
        print(f"  {path}")

        if topic_here:
            base = os.path.basename(path)
            m = re.match(r"(\d+)_", base)
            if m:
                want = f"{m.group(1)}_{split.safe_name(new)}.json"
                if want != base:
                    dst = os.path.join(os.path.dirname(path), want)
                    if os.path.exists(dst):
                        print(f"  warning: {dst} exists, not renaming {path}")
                    else:
                        os.rename(path, dst)
                        print(f"  renamed file -> {want}")

    return counts


def main(argv: list[str]) -> None:
    if len(argv) < 4:
        sys.exit(__doc__)
    old, new, dirs = argv[1], argv[2], argv[3:]
    if not old or not new:
        sys.exit("rename_topic: old and new ids must be non-empty")

    total = {"dialogue": 0, "script_text": 0, "script": 0, "filter": 0, "files": 0}
    print(f"{old!r} -> {new!r}")
    for d in dirs:
        if not os.path.isdir(d):
            sys.exit(f"rename_topic: not a directory: {d}")
        for k, v in rename_in_dir(old, new, d).items():
            total[k] += v

    print(
        f"  Dialogue records: {total['dialogue']}, "
        f"AddTopic in result scripts: {total['script_text']}, "
        f"AddTopic in Script records: {total['script']}, "
        f"filter ids: {total['filter']}, "
        f"files written: {total['files']}"
    )
    if total["dialogue"] == 0:
        print("  warning: no Dialogue Topic record carried that id")


if __name__ == "__main__":
    main(sys.argv)
