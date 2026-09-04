#!/usr/bin/env python3
"""Apply whole-word text replacements to the Spanish text in src/.

Usage:
    replace.py <fixes.tsv> <src_dir>... [--dry-run] [--exclude <ids.txt>]

<fixes.tsv>: rows `from<TAB>to[<TAB>...]`, `#` comments allowed. <ids.txt>
lists `Type:id` records that are never edited (deliberate misspellings). Matching is
whole-word and case-sensitive, so list each capitalization separately
("dió" and "Dió"). Applies to the same fields spell.py checks, except
record ids: Dialogue topic ids and Cell names are identifiers and are never
touched. Inside scripts only MessageBox and Choice string literals are changed.

Files are rewritten in split.py's format (json indent=2, ensure_ascii off)
so an untouched record produces no diff. Prints one line per replacement
count and a total to stderr.
"""

import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import spell  # noqa: E402


def read_fixes(path):
    """Return (regex, mapping): one alternation over all source words."""
    mapping = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            src, dst = line.split("\t")[:2]
            mapping[src] = dst
    alt = "|".join(re.escape(w) for w in sorted(mapping, key=len, reverse=True))
    rx = re.compile(r"(?<![^\W\d_])(?:" + alt + r")(?![^\W\d_])")
    return rx, mapping


def apply(text, fixes, counts):
    rx, mapping = fixes

    def sub(m):
        src = m.group(0)
        counts[(src, mapping[src])] += 1
        return mapping[src]

    return rx.sub(sub, text)


def fix_record(rec, fixes, counts):
    t = rec.get("type")
    if "DELETED" in str(rec.get("flags", "")):
        return
    spec = align.FIELDS.get(t)
    if spec:
        for field in spec[1]:
            v = rec.get(field)
            if field == "value":
                if isinstance(v, dict) and v.get("type") == "String":
                    v["data"] = apply(v["data"], fixes, counts)
            elif isinstance(v, list):
                rec[field] = [apply(x, fixes, counts) if isinstance(x, str) else x for x in v]
            elif isinstance(v, str):
                rec[field] = apply(v, fixes, counts)
    field = "text" if t == "Script" else "script_text" if t == "DialogueInfo" else None
    if field and isinstance(rec.get(field), str):
        rec[field] = spell.SCRIPT_LINE_RE.sub(
            lambda line: spell.STRING_RE.sub(
                lambda m: '"' + apply(m.group(1), fixes, counts) + '"', line.group(0)),
            rec[field])


def json_files(dirs):
    for d in dirs:
        for root, _, files in os.walk(d):
            for name in sorted(files):
                if name.endswith(".json"):
                    yield os.path.join(root, name)


def read_exclude(path):
    with open(path, encoding="utf-8") as f:
        return {line.split("#", 1)[0].strip().lower() for line in f} - {""}


def main(argv):
    dry = "--dry-run" in argv
    argv = [a for a in argv if a != "--dry-run"]
    exclude = set()
    if "--exclude" in argv:
        i = argv.index("--exclude")
        exclude = read_exclude(argv[i + 1])
        del argv[i:i + 2]
    if len(argv) < 3:
        sys.exit(__doc__)
    fixes = read_fixes(argv[1])
    counts = collections.Counter()
    changed = 0
    for path in json_files(argv[2:]):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        before = json.dumps(data, ensure_ascii=False)
        for rec in data:
            if spell.location(rec).lower() not in exclude:
                fix_record(rec, fixes, counts)
        if json.dumps(data, ensure_ascii=False) != before:
            changed += 1
            if not dry:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                    f.write("\n")
    for (src, dst), n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"{n}\t{src} -> {dst}", file=sys.stderr)
    print(f"replace: {sum(counts.values())} replacements in {changed} files"
          f"{' (dry run)' if dry else ''}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
