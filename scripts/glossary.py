#!/usr/bin/env python3
"""Glossary tools over the aligned English/Spanish table from align.py.

Usage:
    glossary.py candidates <aligned.tsv> [min_count]
        List English names that have more than one Spanish rendering, most
        variants first. Output is TSV: count, en, renderings "es (n) | es (n)".
        Only the `name` and `rank_names` fields are considered.

    glossary.py check <glossary.tsv> <aligned.tsv>
        Report fields whose English text contains a glossary term (whole
        words, case-insensitive) but whose Spanish text contains neither the
        canonical form nor an allowed variant. Output is TSV:
        type, id, field, term, expected, en, es.

Glossary format (TSV, `#` comments allowed):
    en<TAB>es<TAB>variants<TAB>notes
`variants` is a `|`-separated list of other accepted Spanish forms (for
example gendered forms). Matching on the Spanish side is also whole-word and
case-insensitive, so capitalization differences are reported by a separate
check, not by the glossary.
"""

import collections
import csv
import re
import sys
import unicodedata


def fold(s):
    """Lowercase and strip accents, for matching only."""
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def word_re(term):
    return re.compile(r"(?<![\w])" + re.escape(fold(term)) + r"(?![\w])")


def read_aligned(path):
    with open(path, encoding="utf-8", newline="") as f:
        r = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        header = next(r)
        for row in r:
            yield dict(zip(header, row))


def read_glossary(path):
    entries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            while len(parts) < 4:
                parts.append("")
            en, es, variants, notes = parts[:4]
            forms = [es] + [v.strip() for v in variants.split("|") if v.strip()]
            entries.append((en, es, [word_re(x) for x in forms], notes))
    return entries


def candidates(aligned, min_count):
    seen = collections.defaultdict(collections.Counter)
    for row in read_aligned(aligned):
        if row["field"] != "name" and not row["field"].startswith("rank_names"):
            continue
        if row["en"] == row["es"] or not row["en"].strip():
            continue
        seen[row["en"]][(row["es"], row["type"])] += 1
    rows = []
    for en, c in seen.items():
        distinct = {es for es, _ in c}
        if len(distinct) >= min_count:
            rend = " | ".join(f"{es} ({n} {t})" for (es, t), n in c.most_common())
            rows.append((len(distinct), sum(c.values()), en, rend))
    rows.sort(key=lambda r: (-r[0], -r[1], r[2]))
    for nvar, _, en, rend in rows:
        print(f"{nvar}\t{en}\t{rend}")


def check(glossary, aligned):
    entries = read_glossary(glossary)
    compiled = [(en, es, word_re(en), forms) for en, es, forms, _ in entries]
    n = 0
    for row in read_aligned(aligned):
        en_f, es_f = fold(row["en"]), fold(row["es"])
        for en, es, en_re, forms in compiled:
            if en_re.search(en_f) and not any(f.search(es_f) for f in forms):
                print("\t".join([row["type"], row["id"], row["field"], en, es,
                                 row["en"][:80], row["es"][:80]]))
                n += 1
    print(f"check: {n} divergences", file=sys.stderr)


def main(argv):
    if len(argv) >= 3 and argv[1] == "candidates":
        candidates(argv[2], int(argv[3]) if len(argv) > 3 else 2)
    elif len(argv) == 4 and argv[1] == "check":
        check(argv[2], argv[3])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
