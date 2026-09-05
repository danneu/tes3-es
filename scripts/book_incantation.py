#!/usr/bin/env python3
"""Rewrite the scroll incantation "WOE UPON YOU" in Book text.

ROADMAP pass 6, DECISIONS 49 (7). Every scroll in the game prints one line of
Daedric-font text; for 83 of them the English is "WOE UPON YOU", rendered
"DOLOR SOBRE TI" (81 records) and "CALAMIDAD SOBRE TI" (2 records), both of
which read as the English word by word. The line becomes the Spanish
imprecation "AY DE TI", and because the whole line is ALL-CAPS -- in the
English too, and in every other Daedric-font line of the corpus -- it is
written "¡AY DE TI!". The corpus already writes "¡" and accented capitals
inside the Daedric font ("¡POR LOS DIOSES!", "PERDÓNAME."), so the glyph set
is not a new risk.

The two "CALAMIDAD SOBRE TI" records have the same English as the other 81,
so DECISIONS 11 puts them on the same Spanish; they are converted here.

Usage:
    book_incantation.py [<src_dir>...] [--apply] [--skip <ids.txt>]

    --apply        write the files; without it nothing is written
    --skip <file>  records never edited; repeatable
                   (default spell-nofix.txt and variety-keep.txt)

The match is the whole ALL-CAPS phrase between the Daedric `<FONT>` tags, so
nothing outside a scroll incantation can be hit and the markup is untouched.
A TSV goes to stdout, a summary to stderr.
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

NEW = "¡AY DE TI!"
# The two upstream renderings of "WOE UPON YOU", each as the whole content of
# a Daedric-font run.
OLD = ("DOLOR SOBRE TI", "CALAMIDAD SOBRE TI")
RX = re.compile(
    r'(<FONT[^>]*FACE="Daedric"[^>]*>)\s*(' + "|".join(OLD) + r')\s*(</FONT>)',
    re.I)


def convert(text):
    changes = []

    def one(m):
        changes.append((m.group(2),
                        demonyms.window(text, m.start(2), m.end(2)),
                        demonyms.window(text, m.start(2), m.end(2), NEW)))
        return m.group(1) + NEW + m.group(3)

    return RX.sub(one, text), changes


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

    rows, counts, hand = [], collections.Counter(), []
    files = [p for p in demonyms.json_files(dirs) if p.endswith("_Book.json")]
    for path in sorted(files):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        dirty = False
        for rec in data:
            if rec.get("type") != "Book":
                continue
            v = rec.get("text")
            if not isinstance(v, str) or not v:
                continue
            new, changes = convert(v)
            if not changes:
                continue
            skipped = spell.location(rec).lower() in skip
            if skipped:
                hand.append(rec["id"])
            else:
                rec["text"] = new
                dirty = True
            for word, before, after in changes:
                counts[word] += 1
                rows.append((path.split(os.sep)[-2], rec["id"],
                             "HAND" if skipped else "", word, before, after))
        if dirty and apply:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")

    print("plugin\tid\tflag\tbefore-phrase\tbefore\tafter")
    for row in rows:
        print("\t".join(row))
    written = [r for r in rows if not r[2]]
    print(f"incantation: {len(written)} records rewritten to {NEW!r}"
          + ("" if apply else " (dry run)"), file=sys.stderr)
    print(f"  hand (skip lists): {len(hand)} {' '.join(sorted(hand))}",
          file=sys.stderr)
    for w, n in counts.most_common():
        print(f"  {n:5d}  {w}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
