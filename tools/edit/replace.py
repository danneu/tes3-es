#!/usr/bin/env python3
"""Apply whole-word text replacements to a layer's Spanish text.

Usage:
    python3 -m tools.edit.replace <fixes.tsv> [<src_dir>...] [--layer <id>]
                                  [--dry-run] [--exclude <ids.txt>]

<fixes.tsv>: rows `from<TAB>to[<TAB>...]`, `#` comments allowed. <ids.txt>
lists `Type:id` records that are never edited (deliberate misspellings). The
source directories and the exclusions default to the layer's (tools/layout.py):
its own plugin directories and its `spell-nofix` list. Matching is
whole-word and case-sensitive, so list each capitalization separately
("dió" and "Dió"). Applies to the same fields spell.py checks, except
record ids: Dialogue topic ids and Cell names are identifiers and are never
touched. Inside scripts only the player-visible string literals are changed
(MessageBox and Choice arguments, Say subtitles).

Files are rewritten in split.py's format (json indent=2, ensure_ascii off)
so an untouched record produces no diff. Prints one line per replacement
count and a total to stderr.
"""

import collections
import json
import os
import re
import sys

from tools.tree import align  # noqa: E402
from tools.checks import spell  # noqa: E402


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
        rec[field] = spell.sub_script_literals(
            rec[field], lambda text: apply(text, fixes, counts))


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
    from tools.layout import tree
    dry = "--dry-run" in argv
    argv = [a for a in argv if a != "--dry-run"]
    layer = None
    if "--layer" in argv:
        i = argv.index("--layer")
        layer = argv[i + 1]
        del argv[i:i + 2]
    layout = tree()
    exclude_path = None
    if "--exclude" in argv:
        i = argv.index("--exclude")
        exclude_path = argv[i + 1]
        del argv[i:i + 2]
    elif layout.has(layer, "spell-nofix"):
        exclude_path = str(layout.path(layer, "spell-nofix"))
    exclude = read_exclude(exclude_path) if exclude_path else set()
    if len(argv) < 2:
        sys.exit(__doc__)
    fixes = read_fixes(argv[1])
    counts = collections.Counter()
    changed = 0
    for path in json_files(argv[2:] or [str(d) for d in layout.plugin_dirs(layer)]):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        before = json.dumps(data, ensure_ascii=False)
        for rec in data:
            if align.listed_key(spell.location(rec).lower(), exclude) is None:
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
