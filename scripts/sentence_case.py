#!/usr/bin/env python3
"""Convert Spanish `name` fields from upstream Title Case to sentence case.

ROADMAP pass 4, DECISIONS 26. Upstream writes item, creature, spell and rank
names in English Title Case ("Zapato Comun", "Espada de Hierro"); standard
Spanish, and Bethesda's own Spanish localizations, capitalize only the first
word and proper nouns ("Zapato comun", "Espada de hierro").

Usage:
    sentence_case.py [options] <src_dir>...

    --apply             write the files; without it nothing is written
    --proper <tsv>      proper-noun table   (default scratch/20260904-proper-nouns.tsv)
    --exceptions <tsv>  exception table     (default scratch/20260904-case-exceptions.tsv)
    --demonyms          also lowercase the `demonym` rows of the proper-noun
                        table ("espada dwemer", "casco nordico"). Off by
                        default: GUIDELINES leaves that to its own decision.
    --glossary <tsv>    also convert the Spanish column and the variants of
                        glossary.tsv, in place, with the same rules
    --limit <n>         stop after n changed names (for sampling)

Output is a TSV on stdout, one row per name the pass would change:

    type <TAB> id <TAB> field <TAB> before <TAB> after <TAB> flags

`flags` is empty for an ordinary conversion and `unknown:<word>` when a word
being lowercased is never written in lowercase anywhere in the corpus prose --
the sign of a proper noun the table does not know about. A summary goes to
stderr.

What is never touched:
  * Cell, PathGrid, Dialogue and DialogueInfo records, whose names are ids the
    engine matches on (GUIDELINES, "What never changes");
  * Npc records, whose names are proper names throughout;
  * anything the exception table keeps;
  * the first word of a name, whatever it is;
  * words and phrases in the proper-noun table;
  * ALL-CAPS tokens (roman numerals, "NO", "LEER") and tokens with an internal
    capital ("BlueDev", "Corazon-de-Piedra" is covered by the table).

Files are rewritten in split.py's format (indent=2, ensure_ascii=False,
trailing newline), so an untouched record produces no diff and editor-only
"_" keys survive.
"""

import collections
import json
import os
import re
import sys

# Record types whose `name` is an identifier or a proper name.
SKIP_TYPES = {"Cell", "PathGrid", "Dialogue", "DialogueInfo", "Npc"}

# Words that stay lower case anyway, so they are not "capitalized words" for
# the purpose of judging a name. Listing them keeps the report honest.
SMALL = {"de", "del", "la", "las", "el", "los", "y", "e", "en", "con", "a",
         "al", "para", "por", "o", "u", "un", "una", "unos", "unas", "que",
         "se", "su", "sus", "lo", "le", "les", "sin", "sobre"}

WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*", re.UNICODE)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_PROPER = os.path.join(HERE, "scratch", "20260904-proper-nouns.tsv")
DEF_EXCEPT = os.path.join(HERE, "scratch", "20260904-case-exceptions.tsv")


def read_tsv(path):
    """Yield the non-comment, non-header rows of a TSV as lists."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            row = line.split("\t")
            if row and row[0] == "word" or row and row[0] == "kind":
                continue  # header
            yield row


def read_proper(path):
    """-> (protected words, demonym words, protected phrases longest first)."""
    words, demonyms, phrases = set(), set(), []
    for row in read_tsv(path):
        if len(row) < 2:
            continue
        term, category = row[0], row[1]
        if " " in term:
            phrases.append(term)
        elif category == "demonym":
            demonyms.add(term)
        else:
            words.add(term)
    phrases.sort(key=len, reverse=True)
    return words, demonyms, phrases


def read_exceptions(path):
    """-> (skipped types, skipped exact names, compiled skip regexes)."""
    types, names, regexes = set(), set(), []
    for row in read_tsv(path):
        if len(row) < 3 or row[2] != "keep":
            continue
        kind, value = row[0], row[1]
        if kind == "type":
            types.add(value)
        elif kind == "name":
            names.add(value)
        elif kind == "regex":
            regexes.append(re.compile(value))
    return types, names, regexes


def json_files(dirs):
    for d in dirs:
        for root, _, files in os.walk(d):
            for f in sorted(files):
                if f.endswith(".json"):
                    yield os.path.join(root, f)


def prose_lowercase_words(records):
    """Every word the corpus writes in lower case anywhere in running text.

    A word being lowercased by this pass that is not in this set has never
    been written in lower case in the whole translation, which is the strongest
    available signal that it is a proper noun the table is missing.
    """
    seen = set()
    for rec in records:
        for field in ("text", "description"):
            v = rec.get(field)
            if isinstance(v, str):
                for w in WORD.findall(v):
                    if w[:1].islower():
                        seen.add(w.lower())
    return seen


def protected_spans(name, phrases):
    """Character spans of name covered by a protected multiword phrase."""
    spans = []
    for p in phrases:
        start = 0
        while True:
            i = name.find(p, start)
            if i < 0:
                break
            spans.append((i, i + len(p)))
            start = i + 1
    return spans


def convert(name, words, demonyms, phrases, lower_demonyms):
    """-> (new name, [words lowercased])."""
    spans = protected_spans(name, phrases)
    out, changed, last, first = [], [], 0, True
    for m in WORD.finditer(name):
        out.append(name[last:m.start()])
        last = m.end()
        w = m.group(0)
        keep = (
            first
            or w.lower() in SMALL
            or not w[:1].isupper()
            or w in words
            or (w in demonyms and not lower_demonyms)
            or w.isupper()                       # roman numerals, acronyms
            or any(c.isupper() for c in w[1:])   # BlueDev, N'Gasta
            or any(s <= m.start() and m.end() <= e for s, e in spans)
        )
        first = False
        if keep:
            out.append(w)
        else:
            out.append(w.lower())
            changed.append(w)
    out.append(name[last:])
    return "".join(out), changed


def load_records(paths):
    for path in paths:
        with open(path, encoding="utf-8") as f:
            yield path, json.load(f)


def fix_glossary(path, words, demonyms, phrases, lower_demonyms, apply):
    """Convert the es column and the variants of glossary.tsv in place."""
    lines, n = [], 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            raw = line.rstrip("\n")
            if not raw or raw.startswith("#") or "\t" not in raw:
                lines.append(raw)
                continue
            col = raw.split("\t")
            before = list(col)
            if len(col) > 1 and col[1]:
                col[1] = convert(col[1], words, demonyms, phrases,
                                 lower_demonyms)[0]
            if len(col) > 2 and col[2]:
                col[2] = "|".join(
                    convert(v, words, demonyms, phrases, lower_demonyms)[0]
                    for v in col[2].split("|"))
            if col != before:
                n += 1
                for j, name in ((1, "es"), (2, "variants")):
                    if len(col) > j and col[j] != before[j]:
                        print("\t".join(["glossary", col[0], name,
                                         before[j], col[j], ""]))
            lines.append("\t".join(col))
    if apply:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return n


def main(argv):
    argv = list(argv[1:])
    apply = "--apply" in argv
    lower_demonyms = "--demonyms" in argv
    argv = [a for a in argv if a not in ("--apply", "--demonyms")]

    def opt(flag, default=None):
        if flag in argv:
            i = argv.index(flag)
            v = argv[i + 1]
            del argv[i:i + 2]
            return v
        return default

    proper_path = opt("--proper", DEF_PROPER)
    except_path = opt("--exceptions", DEF_EXCEPT)
    glossary_path = opt("--glossary")
    limit = int(opt("--limit", "0"))
    src_dirs = [a for a in argv if not a.startswith("-")]
    if not src_dirs:
        sys.exit(__doc__)

    words, demonyms, phrases = read_proper(proper_path)
    skip_types, skip_names, skip_res = read_exceptions(except_path)

    files = list(json_files(src_dirs))
    loaded = list(load_records(files))
    prose = prose_lowercase_words(r for _, data in loaded for r in data)

    stats = collections.Counter()
    unknown_words = collections.Counter()
    print("type\tid\tfield\tbefore\tafter\tflags")

    for path, data in loaded:
        dirty = False
        for rec in data:
            rtype = rec.get("type")
            if rtype in SKIP_TYPES:
                continue
            fields = []
            if isinstance(rec.get("name"), str) and rec["name"].strip():
                fields.append(("name", None))
            for i, rn in enumerate(rec.get("rank_names") or []):
                if isinstance(rn, str) and rn.strip():
                    fields.append(("rank_names", i))
            for field, idx in fields:
                before = rec["name"] if idx is None else rec["rank_names"][idx]
                fname = field if idx is None else f"{field}[{idx}]"
                if (rtype in skip_types and idx is None) or before in skip_names \
                        or any(r.search(before) for r in skip_res):
                    stats["exempt"] += 1
                    continue
                after, changed = convert(before, words, demonyms, phrases,
                                         lower_demonyms)
                if after == before:
                    stats["untouched"] += 1
                    continue
                flags = [f"unknown:{w}" for w in changed
                         if w.lower() not in prose]
                for w in changed:
                    if w.lower() not in prose:
                        unknown_words[w] += 1
                stats["changed"] += 1
                if flags:
                    stats["with unknown word"] += 1
                print("\t".join([rtype, str(rec.get("id", "")), fname,
                                 before, after, ",".join(flags)]))
                if idx is None:
                    rec["name"] = after
                else:
                    rec["rank_names"][idx] = after
                dirty = True
                if limit and stats["changed"] >= limit:
                    break
        if dirty and apply:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")

    if glossary_path:
        stats["glossary rows changed"] = fix_glossary(
            glossary_path, words, demonyms, phrases, lower_demonyms, apply)

    print(f"sentence_case: {stats['changed']} names changed, "
          f"{stats['untouched']} untouched, {stats['exempt']} exempt, "
          f"{stats['with unknown word']} with a word the table does not know"
          + (f", {stats['glossary rows changed']} glossary rows"
             if glossary_path else "")
          + ("" if apply else " (dry run)"), file=sys.stderr)
    if unknown_words:
        print("sentence_case: unknown words, most frequent first:",
              file=sys.stderr)
        for w, n in unknown_words.most_common(40):
            print(f"  {n:4d}  {w}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
