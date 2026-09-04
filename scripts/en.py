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


def main(argv):
    if len(argv) == 3:
        tsv, want_type, want_id = argv[1], None, argv[2]
    elif len(argv) == 4:
        tsv, want_type, want_id = argv[1], argv[2].lower(), argv[3]
    else:
        sys.exit(__doc__)
    want_id = want_id.lower()

    try:
        f = open(tsv, encoding="utf-8")
    except OSError as e:
        sys.exit(f"en: {e}\nen: run `just align` first")

    rows = []
    with f:
        next(f, None)  # header
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 5:
                continue
            rtype, rid, field, en, es = parts[:5]
            how = parts[5] if len(parts) > 5 else ""
            topic = parts[6] if len(parts) > 6 else ""
            if rid.lower() != want_id:
                continue
            if want_type is not None and rtype.lower() != want_type:
                continue
            rows.append((rtype, rid, field, en, es, how, topic))

    if not rows:
        what = f"{want_type} {want_id}" if want_type else want_id
        sys.exit(f"en: no record matching {what} in {tsv}")

    # A reused id names one record per topic: head each with its topic.
    reused = len({(r[0], r[1], r[6]) for r in rows}) > len({(r[0], r[1])
                                                            for r in rows})
    last = None
    for rtype, rid, field, en, es, how, topic in rows:
        if (rtype, rid, topic if reused else "") != last:
            if last is not None:
                print()
            print(f"{rtype} {rid}" + (f"  topic: {topic}" if reused and topic
                                      else ""))
            last = (rtype, rid, topic if reused else "")
        print(field + (f"  [English matched by {how}]"
                       if how and how != "id" else ""))
        print(f"  en: {unesc(en)}")
        print(f"  es: {unesc(es)}")


if __name__ == "__main__":
    main(sys.argv)
