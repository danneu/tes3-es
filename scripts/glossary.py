#!/usr/bin/env python3
"""Glossary tools over the aligned English/Spanish table from align.py.

Usage:
    glossary.py candidates <aligned.tsv> [min_count]
        List English names that have more than one Spanish rendering, most
        variants first. Output is TSV: count, en, renderings "es (n) | es (n)".
        Only the `name` and `rank_names` fields are considered.

    glossary.py check <glossary.tsv> <aligned.tsv> [<prose-ok.tsv>]
                      [--reserved <reserved.tsv>]
        Report fields whose English text contains a glossary term (whole
        words, case-insensitive) but whose Spanish text contains neither the
        canonical form nor an allowed variant. Output is TSV:
        type, id, field, term, expected, en, es.

        Also report the other direction, for the words <reserved.tsv> keeps
        for one English term: fields whose Spanish text contains a reserved
        word (any listed inflection, whole words, case-insensitive) while the
        English text names neither the reserving term nor a variant of it.
        Those rows have the same shape, with the reserved Spanish word in the
        `term` column and the English term it requires in `expected`. The
        default file is `reserved.tsv` beside <glossary.tsv>; it is optional.

        Rows listed in <prose-ok.tsv> are not reported, reserved rows too (by
        the reserved Spanish word in the term column). The default is
        `prose-ok.tsv` beside <glossary.tsv>; it is optional. Exceptions that
        matched nothing are counted on stderr, so a stale one shows up.

    glossary.py fix <glossary.tsv> <aligned.tsv> <src_dir>...
                    [--map <retired.tsv>] [--dry-run]
        Rewrite the `name` field of the records `check` reports, so they say
        what the glossary decided. Two rules produce the new name:

          * the English name IS a glossary term ("Wooden Chest"): the whole
            name becomes that term's canonical Spanish;
          * a retired Spanish word is named in <retired.tsv>: it is replaced
            whole-word by the decided one, keeping the capitalization the
            record had.

        Only `name` is touched, never prose, and never a Cell or Dialogue
        record, whose names are ids (see rename_cell.py / rename_topic.py).
        Every plugin copy of a record id is rewritten, so the copies agree
        (DECISIONS 11). A name that would pass the 31 characters the engine
        shows is skipped and listed; shorten it by hand. Files are rewritten
        in split.py's format, so an untouched record produces no diff, and
        editor-only "_" keys are kept.

Glossary format (TSV, `#` comments allowed):
    en<TAB>es<TAB>variants<TAB>notes
`variants` is a `|`-separated list of other accepted Spanish forms (for
example gendered forms). Matching on the Spanish side is also whole-word and
case-insensitive, so capitalization differences are reported by a separate
check, not by the glossary.

Prose exception table for `check` (TSV, `#` comments allowed):
    type<TAB>id<TAB>field<TAB>en term<TAB>reason
One row per reviewed record whose English uses a glossary term in a sense the
glossary does not cover, so the Spanish is right without the decided word:
"master" as the amo of a slave, "hide" the verb against the Hide spell,
"staff" as personnel, "master files" in a GameSetting. The reason column is
required and says which sense it is. Only `check` reads this file; the name
side of the glossary is untouched, so an exception can never let a wrong item
name through. Term matching folds case and accents, like the glossary itself.

Reserved-word table for `check` (TSV, `#` comments allowed):
    es<TAB>es variants<TAB>en<TAB>en variants<TAB>notes
One row per Spanish word the translation spends on a single English term, so
using it for anything else is an error: "forastero" is reserved for
"outlander", and a line calling a plain stranger a forastero is reported. Both
variant columns are `|`-separated; matching folds case and accents on both
sides, like the glossary itself.

Retired-word table for `fix` (TSV, `#` comments allowed):
    en term<TAB>retired Spanish<TAB>replacement<TAB>notes
The replacement happens only inside records that `check` flags for that very
term, and the replacement must itself be a form the term accepts, so a
mapping can never introduce a word the glossary does not know.
"""

import collections
import json
import os
import re
import sys
import unicodedata
from collections.abc import Iterator
from typing import TypedDict

from aligned import AlignedRow, read_aligned as aligned_rows, require_unique

GlossaryEntry = tuple[str, str, list[str], list[re.Pattern[str]], str]
RecordKey = tuple[str, str]


class Divergence(TypedDict):
    en: str
    es: str
    terms: list[GlossaryEntry]
    sources: list[str]

# Records whose `name` is an identifier the engine matches on, so a rename
# has to go through rename_cell.py / rename_topic.py instead.
ID_NAMED = {"Cell", "PathGrid", "Dialogue", "DialogueInfo"}

# What the engine shows of an item name before it is cut off.
NAME_LIMIT = 31


def fold(s):
    """Lowercase and strip accents, for matching only."""
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


# align.py escapes the newlines and tabs inside a field as the two characters
# \n, \r, \t so that a row stays a row. Left alone, the `n` of a `\n` counts as
# a word character, so a term at the start of a line ("...<BR>\r\nCoraza de
# ebano") never matches. Turn the escapes back into whitespace before matching.
UNESCAPE = re.compile(r"\\[nrt]")


def unescape(s):
    return UNESCAPE.sub(" ", s)


def word_re(term):
    return re.compile(r"(?<![\w])" + re.escape(fold(term)) + r"(?![\w])")


def read_aligned(path: str | os.PathLike[str]) -> Iterator[AlignedRow]:
    return aligned_rows(path, core_only=True)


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
            entries.append((en, es, forms, [word_re(x) for x in forms], notes))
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


def read_prose_ok(path):
    """{(type, id, field, folded term)} of reviewed sense splits in prose."""
    allowed = set()
    if not path or not os.path.exists(path):
        return allowed
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 5 or not parts[4].strip():
                sys.exit(f"{path}:{lineno}: need type<TAB>id<TAB>field<TAB>"
                         "term<TAB>reason")
            t, i, field, term = (p.strip() for p in parts[:4])
            allowed.add((t, i, field, fold(term)))
    return allowed


def split_forms(head, variants):
    """[head] plus the `|`-separated variants, blanks dropped."""
    return [head] + [v.strip() for v in variants.split("|") if v.strip()]


def read_reserved(path):
    """[(es, en, [es regex], [en regex])] of Spanish words kept for one term."""
    rows = []
    if not path or not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            while len(parts) < 5:
                parts.append("")
            es, es_variants, en, en_variants, _ = (p.strip() for p in parts[:5])
            if not es or not en:
                sys.exit(f"{path}:{lineno}: need es<TAB>es variants<TAB>en"
                         "<TAB>en variants<TAB>notes")
            rows.append((es, en,
                         [word_re(x) for x in split_forms(es, es_variants)],
                         [word_re(x) for x in split_forms(en, en_variants)]))
    return rows


def check(glossary: str, aligned: str, prose_ok: str | None = None,
          reserved: str | None = None) -> None:
    beside = os.path.dirname(glossary) or "."
    if prose_ok is None:
        prose_ok = os.path.join(beside, "prose-ok.tsv")
    if reserved is None:
        reserved = os.path.join(beside, "reserved.tsv")
    entries = read_glossary(glossary)
    allowed = read_prose_ok(prose_ok)
    used = set()
    compiled = [(en, es, word_re(en), res) for en, es, _, res, _ in entries]
    kept = read_reserved(reserved)
    n = r = 0

    def report(row: AlignedRow, term: str, expected: str) -> bool:
        key = (row["type"], row["id"], row["field"], fold(term))
        if key in allowed:
            used.add(key)
            return False
        print("\t".join([row["type"], row["id"], row["field"], term, expected,
                         row["en"][:80], row["es"][:80], row["topic"],
                         row["layer"], row["scope"], ",".join(row["es_sources"])]))
        return True

    for row in read_aligned(aligned):
        en_f, es_f = fold(unescape(row["en"])), fold(unescape(row["es"]))
        for en, es, en_re, forms in compiled:
            if en_re.search(en_f) and not any(f.search(es_f) for f in forms):
                n += report(row, en, es)
        for es, en, es_forms, en_forms in kept:
            if (any(f.search(es_f) for f in es_forms)
                    and not any(f.search(en_f) for f in en_forms)):
                r += report(row, es, en)
    stale = len(allowed) - len(used)
    print(f"check: {n} divergences, {r} reserved-word misuses, "
          f"{len(used)} allowed by {prose_ok}"
          + (f", {stale} stale" if stale else ""), file=sys.stderr)


def read_retired(path):
    """[(en term, retired Spanish, replacement)] from a `fix` mapping table."""
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            if len(parts) < 3:
                sys.exit(f"fix: {path}: need en<TAB>retired<TAB>replacement")
            rows.append(tuple(p.strip() for p in parts[:3]))
    return rows


def match_case(src, dst):
    """dst, capitalized the way src is."""
    if src.isupper() and len(src) > 1:
        return dst.upper()
    if src[:1].isupper():
        return dst[:1].upper() + dst[1:]
    return dst[:1].lower() + dst[1:]


def substitute(text, retired, replacement):
    """Replace `retired` whole-word in text, keeping the case it was written in."""
    rx = re.compile(r"(?<!\w)" + re.escape(retired) + r"(?!\w)", re.IGNORECASE)
    return rx.sub(lambda m: match_case(m.group(0), replacement), text)


def divergences(entries: list[GlossaryEntry], aligned: str) -> dict[RecordKey, Divergence]:
    """(type, id) -> {name: es, terms: [entry], en: en} for divergent names."""
    compiled = [(e, word_re(e[0])) for e in entries]
    out: dict[RecordKey, Divergence] = {}
    rows = list(read_aligned(aligned))
    # Legacy replacement instructions name only a record, not a plugin copy.
    # Refuse conflicting names before planning any write.
    require_unique([row for row in rows if row["field"] == "name"])
    for row in rows:
        if row["field"] != "name" or row["type"] in ID_NAMED:
            continue
        en_f, es_f = fold(row["en"]), fold(row["es"])
        bad = [e for e, en_re in compiled
               if en_re.search(en_f) and not any(r.search(es_f) for r in e[3])]
        if bad:
            info = out.setdefault((row["type"], row["id"]),
                                  {"en": row["en"], "es": row["es"],
                                   "terms": bad, "sources": []})
            info["sources"] = sorted(set(info["sources"] + row["es_sources"]))
    return out


def new_name(info, retired):
    """The glossary form of a divergent name, or the name unchanged."""
    name = info["es"]
    en_f = fold(info["en"]).strip()
    # Shortest term first, so the longest whole-name term has the last word.
    for en, es, forms, _, _ in sorted(info["terms"], key=lambda e: len(e[0])):
        if fold(en).strip() == en_f:
            name = es
            continue
        for term, old, new in retired:
            if fold(term) == fold(en) and new in forms:
                name = substitute(name, old, new)
    return name


def json_files(dirs):
    for d in dirs:
        for root, _, files in os.walk(d):
            for f in sorted(files):
                if f.endswith(".json"):
                    yield os.path.join(root, f)


def fix(glossary: str, aligned: str, src_dirs: list[str], map_path: str | None = None,
        dry: bool = False) -> None:
    entries = read_glossary(glossary)
    retired = read_retired(map_path) if map_path else []
    known = {fold(e[0]): e[2] for e in entries}
    for term, old, new in retired:
        if fold(term) not in known:
            sys.exit(f"fix: no glossary term {term!r} for {old!r}")
        if new not in known[fold(term)]:
            sys.exit(f"fix: {term!r} does not accept {new!r}")

    plan, unresolved, toolong = {}, [], []
    for key, info in sorted(divergences(entries, aligned).items()):
        want = new_name(info, retired)
        if want == info["es"]:
            unresolved.append((key, info))
        elif len(want) > NAME_LIMIT:
            toolong.append((key, info, want))
        else:
            plan[key] = (want, info)

    changed = renamed = 0
    pending = []
    for path in json_files(src_dirs):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        dirty = False
        for rec in data:
            key = (rec.get("type"), str(rec.get("id", "")).lower())
            proposed = plan.get(key)
            if proposed is None:
                continue
            want, info = proposed
            if info["sources"] and not any(os.path.realpath(p) ==
                    os.path.realpath(path) for p in info["sources"]):
                continue
            if rec.get("name") == want:
                continue
            if rec.get("name") != info["es"]:
                sys.exit(f"fix: stale or conflicting name in {path}: {key}")
            print("\t".join([key[0], key[1], rec["name"], want]))
            rec["name"] = want
            dirty, renamed = True, renamed + 1
        if dirty:
            changed += 1
            pending.append((path, data))
    for path, data in pending if not dry else []:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")

    for (t, i), info in unresolved:
        print(f"fix: {t}:{i} {info['en']!r} -> {info['es']!r}: no rule for "
              + ", ".join(repr(e[0]) for e in info["terms"]), file=sys.stderr)
    for (t, i), info, want in toolong:
        print(f"fix: {t}:{i} {want!r} is {len(want)} characters, over "
              f"{NAME_LIMIT}; left as {info['es']!r}", file=sys.stderr)
    print(f"fix: {renamed} names in {changed} files"
          f"{' (dry run)' if dry else ''}; {len(toolong)} too long, "
          f"{len(unresolved)} with no rule", file=sys.stderr)


def main(argv):
    if len(argv) >= 3 and argv[1] == "candidates":
        candidates(argv[2], int(argv[3]) if len(argv) > 3 else 2)
    elif len(argv) >= 4 and argv[1] == "check":
        argv = list(argv)
        res_path = None
        if "--reserved" in argv:
            i = argv.index("--reserved")
            res_path = argv[i + 1]
            del argv[i:i + 2]
        if len(argv) not in (4, 5):
            sys.exit(__doc__)
        check(argv[2], argv[3], argv[4] if len(argv) == 5 else None, res_path)
    elif len(argv) >= 5 and argv[1] == "fix":
        argv = list(argv)
        dry = "--dry-run" in argv
        argv = [a for a in argv if a != "--dry-run"]
        map_path = None
        if "--map" in argv:
            i = argv.index("--map")
            map_path = argv[i + 1]
            del argv[i:i + 2]
        fix(argv[2], argv[3], argv[4:], map_path, dry)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
