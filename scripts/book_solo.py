#!/usr/bin/env python3
"""Drop the pre-2010 accent of "solo" inside Book text.

ROADMAP pass 6, DECISIONS 49 (6): "solo" and the demonstratives carry no
accent, in books too. The demonstratives were swept already (commit 24f6778);
this is the "solo" half, restricted to Book records because the dialogue side
is a sibling pass.

Usage:
    book_solo.py [<src_dir>...] [--apply] [--skip <ids.txt>]

    --apply        write the files; without it nothing is written
    --skip <file>  records never edited; repeatable
                   (default spell-nofix.txt and variety-keep.txt)

Only the exact word "solo" is touched: `sólo` -> `solo`, `Sólo` -> `Solo`,
`SÓLO` -> `SOLO`. `aún` is a different word (it is not the adverb/adjective
ambiguity the 2010 rule removed) and is out of scope. Nothing else on the
line moves, so the markup, the `\\r\\n` sequences and every tag survive.

A TSV of

    type <TAB> id <TAB> field <TAB> word <TAB> before <TAB> after

goes to stdout, in scripts/demonyms.py's format, and a summary to stderr.
Records in the skip lists are reported with the flag HAND in the `field`
column suffix and never written: they are edited by hand.
"""

import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demonyms  # noqa: E402
import spell  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_SKIP = [os.path.join(HERE, "spell-nofix.txt"),
            os.path.join(HERE, "variety-keep.txt")]
FIELDS = ("name", "text")
RX = re.compile(r"(?<![^\W\d_])[sS]ólo(?![^\W\d_])|(?<![^\W\d_])SÓLO(?![^\W\d_])")


def fix(word):
    return "SOLO" if word.isupper() else ("Solo" if word[0].isupper() else "solo")


def convert(text):
    """-> (new text, [(word, before window, after window)])."""
    changes = []
    out, last = [], 0
    for m in RX.finditer(text):
        new = fix(m.group(0))
        out.append(text[last:m.start()])
        out.append(new)
        last = m.end()
        changes.append((m.group(0),
                        demonyms.window(text, m.start(), m.end()),
                        demonyms.window(text, m.start(), m.end(), new)))
    if not changes:
        return text, changes
    out.append(text[last:])
    return "".join(out), changes


def main(argv):
    argv = list(argv[1:])
    apply = "--apply" in argv
    argv = [a for a in argv if a != "--apply"]
    skip_paths = []
    while "--skip" in argv:
        i = argv.index("--skip")
        skip_paths.append(argv[i + 1])
        del argv[i:i + 2]
    dirs = [a for a in argv if not a.startswith("-")] or \
        [os.path.join(HERE, "src")]

    skip = set()
    for path in (skip_paths or DEF_SKIP):
        skip |= demonyms.read_skip(path)

    rows, counts = [], collections.Counter()
    hand = collections.Counter()
    files = [p for p in demonyms.json_files(dirs) if p.endswith("_Book.json")]
    for path in sorted(files):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        dirty = False
        for rec in data:
            if rec.get("type") != "Book":
                continue
            skipped = spell.location(rec).lower() in skip
            for field in FIELDS:
                v = rec.get(field)
                if not isinstance(v, str) or not v:
                    continue
                new, changes = convert(v)
                if not changes:
                    continue
                if skipped:
                    hand[rec["id"]] += len(changes)
                else:
                    rec[field] = new
                    dirty = True
                for word, before, after in changes:
                    counts[word] += 1
                    rows.append(("Book", rec["id"],
                                 field + ("\tHAND" if skipped else "\t"),
                                 word, before, after))
        if dirty and apply:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")

    print("type\tid\tfield\tflag\tword\tbefore\tafter")
    for row in rows:
        print("\t".join(row))
    written = [r for r in rows if r[2].endswith("\t")]
    records = len({r[1] for r in written})
    print(f"solo: {len(written)} replacements in {records} records"
          + ("" if apply else " (dry run)"), file=sys.stderr)
    print(f"  hand (skip lists): {sum(hand.values())} in {len(hand)} records: "
          + " ".join(sorted(hand)), file=sys.stderr)
    for w, n in counts.most_common():
        print(f"  {n:5d}  {w}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
