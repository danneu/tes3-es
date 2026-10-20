#!/usr/bin/env python3
"""Print the English and Spanish text of one record, side by side.

Usage:
    en.py <aligned.tsv> [<type>] <id>

Reads the table written by align.py (columns type, id, field, en, es, match,
topic) and prints one block per matching record:

    DialogueInfo 2039573792836428252
    text
      en: ...
      es: ...

<type> and <id> are matched case-insensitively; with <type> omitted every
record with that id is printed. A DialogueInfo id that Bethesda reused in
two topics names two records, and both are printed, each headed by its
topic. Exits non-zero if nothing matches.
"""

import sys

from tools.tree.aligned import read_aligned


def unesc(s):
    """Reverse align.py's esc(): \\n \\r \\t \\\\ back to the real characters."""
    out = []
    i = 0
    codes = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\"}
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s) and s[i + 1] in codes:
            out.append(codes[s[i + 1]])
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def main(argv: list[str]) -> None:
    if len(argv) == 3:
        tsv, want_type, want_id = argv[1], None, argv[2]
    elif len(argv) == 4:
        tsv, want_type, want_id = argv[1], argv[2].lower(), argv[3]
    else:
        sys.exit(__doc__)
    want_id = want_id.lower()

    rows = []
    try:
        for row in read_aligned(tsv):
            rtype, rid = row["type"], row["id"]
            if rid.lower() != want_id:
                continue
            if want_type is not None and rtype.lower() != want_type:
                continue
            rows.append(row)
    except (OSError, ValueError) as e:
        sys.exit(f"en: {e}\nen: run `just align` first")

    if not rows:
        what = f"{want_type} {want_id}" if want_type else want_id
        sys.exit(f"en: no record matching {what} in {tsv}")

    last = None
    for row in rows:
        rtype, rid, field, en, es, how, topic = (
            row["type"], row["id"], row["field"], row["en"], row["es"],
            row["match"], row["topic"])
        key = (rtype, rid, topic, row["layer"], row["scope"], tuple(row["es_sources"]))
        if key != last:
            if last is not None:
                print()
            print(f"{rtype} {rid}" + (f"  topic: {topic}" if topic else "")
                  + f"  layer: {row['layer']}  scope: {row['scope']}")
            last = key
        print(field + (f"  [English matched by {how}]"
                       if how and how != "id" else ""))
        for side, sources in (("en", row["en_sources"]), ("es", row["es_sources"])):
            if sources:
                print(f"  {side} sources: " + ", ".join(sources))
        print(f"  en: {unesc(en)}")
        print(f"  es: {unesc(es)}")


if __name__ == "__main__":
    main(sys.argv)
