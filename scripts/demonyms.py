#!/usr/bin/env python3
"""Lower-case demonyms and race adjectives in Spanish prose.

ROADMAP pass 4, DECISIONS 30. Standard Spanish writes peoples and the
adjectives derived from them in lower case ("los daneses", "una espada
dwemer"), where the upstream translation capitalizes them as English does.
scripts/sentence_case.py --demonyms does this inside `name` fields; this
script does the running text.

Usage:
    demonyms.py <src_dir>... [--apply] [--proper <tsv>] [--skip <ids.txt>]

    --apply         write the files; without it nothing is written
    --proper <tsv>  proper-noun table (default scratch/20260904-proper-nouns.tsv)
    --skip <file>   records never edited (default spell-nofix.txt)
    --words         print the word list and exit

The word list is built from the `demonym` rows of the proper-noun table,
expanded with gender and number variants, plus EXTRA below (race words the
name fields never carried, and Sanguineo, the Daedric Prince's name used as a
brand, which DECISIONS 30 lower-cases with the demonyms). A variant is used
only if the corpus actually writes it capitalized, so the list stays honest.

What is never touched:
  * Cell names and Dialogue topic ids -- neither type appears in align.FIELDS,
    so no field of theirs is read (GUIDELINES, "What never changes");
  * `name` and `rank_names`, which scripts/sentence_case.py owns;
  * records listed in spell-nofix.txt;
  * the first word of a sentence: nothing is lowered at the start of a text,
    after `.` `!` `?` `:` `;`, after an opening `!` or `?`, or after a line
    break, so a sentence never starts in lower case;
  * a word inside a protected phrase of the proper-noun table, matched
    case-sensitively ("Legion Imperial", "Culto Imperial", "Ciudad
    Imperial"). A phrase written with a lower-case head noun is not the
    organization's name and converts like any other prose.

Inside scripts only MessageBox and Choice string literals are read, as in
replace.py. Files are rewritten in split.py's format, so an untouched record
produces no diff.

Output is a TSV on stdout, one row per replacement:

    type <TAB> id <TAB> field <TAB> word <TAB> before <TAB> after

`before` and `after` are a window of the text around the change. A summary
goes to stderr.
"""

import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import spell  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_PROPER = os.path.join(HERE, "scratch", "20260904-proper-nouns.tsv")
DEF_SKIP = os.path.join(HERE, "spell-nofix.txt")

# Demonyms and race words the `name` fields never carried, so the proper-noun
# table (built from names) has no row for them, plus the Sanguine brand.
EXTRA = [
    "Altmer", "Bosmer", "Chimer", "Orsimer", "Falmer",
    "Ashlander", "Skaal",
    "Sanguíneo",
    # Redguard is "Guardia rojo"; only the two-word form is a demonym, the
    # bare "Guardia" is the Imperial Guard and half a dozen ranks.
]

# Place names the variant generator would otherwise reach from a demonym row:
# the Ashlands are a region, and Ascadian only ever names the Ascadian Isles.
EXCLUDE = {"Ashland", "Ashlands", "Ascadian"}

# Multiword demonyms. Listed with their lower-case form because the second
# word is not a demonym on its own ("Oscuro", "Alto", "Rojo").
PHRASES = {
    "Elfo Oscuro": "elfo oscuro", "Elfos Oscuros": "elfos oscuros",
    "Elfa Oscura": "elfa oscura", "Elfas Oscuras": "elfas oscuras",
    "Alto Elfo": "alto elfo", "Altos Elfos": "altos elfos",
    "Alta Elfa": "alta elfa", "Altas Elfas": "altas elfas",
    "Elfo del Bosque": "elfo del bosque",
    "Elfos del Bosque": "elfos del bosque",
    "Guardia Rojo": "guardia rojo", "Guardias Rojos": "guardias rojos",
    "Guardia Roja": "guardia roja", "Guardias Rojas": "guardias rojas",
}

# Extra protected phrases for prose. The table's phrase list was written for
# names; these are the organizations and places that prose spells out.
PROSE_PHRASES = [
    "Ciudad Imperial", "Provincia Imperial", "Palacio Imperial",
    "Ejército Imperial", "Guardia Imperial", "Majestad Imperial",
    "Comisión Imperial", "Consejo Imperial", "Poblado Skaal",
    "Buenos Daedra", "Malos Daedra",
]

WORD = re.compile(r"[^\W\d_]+", re.UNICODE)
TAG = re.compile(r"<[^>]*>")


def read_proper(path):
    """-> (demonym words, protected phrases)."""
    demonyms, phrases = [], []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line or line.startswith("#"):
            continue
        row = line.split("\t")
        if len(row) < 2 or row[0] == "word":
            continue
        if " " in row[0]:
            phrases.append(row[0])
        elif row[1] == "demonym":
            demonyms.append(row[0])
    return demonyms, phrases


def variants(word):
    """Gender and number variants of a Spanish demonym, as candidates."""
    out = {word}
    if word.endswith(("o", "a")):
        stem = word[:-1]
        out |= {stem + s for s in ("o", "a", "os", "as")}
    elif word.endswith("os") or word.endswith("as"):
        stem = word[:-2]
        out |= {stem + s for s in ("o", "a", "os", "as")}
    elif word.endswith("ón"):
        out.add(word[:-2] + "ones")          # Bretón -> Bretones
        out.add(word[:-2] + "ona")
        out.add(word[:-2] + "onas")
    elif word.endswith("es"):
        out.add(word[:-2])                   # Imperiales -> Imperial
    else:
        out.add(word + "s")                  # Ashlander -> Ashlanders
        out.add(word + "es")                 # Imperial -> Imperiales
    return {w for w in out if w}


def corpus_words(records):
    """Every word the corpus writes with a leading capital, anywhere."""
    seen = collections.Counter()
    for rec in records:
        for field, text in align.texts(rec):
            for m in WORD.finditer(text):
                if m.group(0)[:1].isupper():
                    seen[m.group(0)] += 1
    return seen


def build_words(demonyms, present):
    """The final list of single words to lower-case."""
    words = set()
    for base in list(demonyms) + EXTRA:
        for v in variants(base):
            if v in present and v not in EXCLUDE:
                words.add(v)
    return words


def sentence_start(text, pos):
    """True if a word at `pos` opens a sentence, so it keeps its capital."""
    head = TAG.sub(" ", text[:pos])
    head = head.rstrip(" \t\r\n ")
    head = head.rstrip("\"'«»“”‘’([")
    head = head.rstrip(" \t\r\n ")
    if not head:
        return True
    return head[-1] in ".!?¡¿:;\r\n*-"


def protected_spans(text, phrases):
    spans = []
    for p in phrases:
        start = 0
        while True:
            i = text.find(p, start)
            if i < 0:
                break
            spans.append((i, i + len(p)))
            start = i + 1
    return spans


def convert(text, rx, lower, phrases):
    """-> (new text, [(word, before window, after window)])."""
    spans = protected_spans(text, phrases)
    changes = []
    out, last = [], 0
    for m in rx.finditer(text):
        if any(s <= m.start() and m.end() <= e for s, e in spans):
            continue
        if sentence_start(text, m.start()):
            continue
        new = lower.get(m.group(0)) or m.group(0).lower()
        out.append(text[last:m.start()])
        out.append(new)
        last = m.end()
        changes.append((m.group(0),
                        window(text, m.start(), m.end()),
                        window(text, m.start(), m.end(), new)))
    if not changes:
        return text, changes
    out.append(text[last:])
    return "".join(out), changes


def window(text, a, b, replacement=None):
    body = text[a:b] if replacement is None else replacement
    s = text[max(0, a - 45):a] + "[" + body + "]" + text[b:b + 45]
    return TAG.sub(" ", s).replace("\r", " ").replace("\n", " ").replace("\t", " ")


def fix_record(rec, rx, lower, phrases, rows, counts):
    rtype = rec.get("type")
    spec = align.FIELDS.get(rtype)
    rid = str(rec.get(spec[0] if spec else "id", ""))
    dirty = False

    def run(text, field):
        nonlocal dirty
        new, changes = convert(text, rx, lower, phrases)
        for word, before, after in changes:
            rows.append((rtype, rid, field, word, before, after))
            counts[word] += 1
        dirty = dirty or bool(changes)
        return new

    if spec:
        for field in spec[1]:
            if field in ("name", "rank_names"):
                continue
            v = rec.get(field)
            if field == "value":
                if isinstance(v, dict) and v.get("type") == "String":
                    v["data"] = run(v["data"], field)
            elif isinstance(v, str):
                rec[field] = run(v, field)
    field = "text" if rtype == "Script" else \
        "script_text" if rtype == "DialogueInfo" else None
    if field and isinstance(rec.get(field), str):
        rec[field] = spell.SCRIPT_LINE_RE.sub(
            lambda line: spell.STRING_RE.sub(
                lambda m: '"' + run(m.group(1), field) + '"', line.group(0)),
            rec[field])
    return dirty


def json_files(dirs):
    for d in dirs:
        for root, _, files in os.walk(d):
            for name in sorted(files):
                if name.endswith(".json"):
                    yield os.path.join(root, name)


def read_skip(path):
    with open(path, encoding="utf-8") as f:
        return {line.split("#", 1)[0].strip().lower() for line in f} - {""}


def main(argv):
    argv = list(argv[1:])
    apply = "--apply" in argv
    show = "--words" in argv
    argv = [a for a in argv if a not in ("--apply", "--words")]

    def opt(flag, default):
        if flag in argv:
            i = argv.index(flag)
            v = argv[i + 1]
            del argv[i:i + 2]
            return v
        return default

    proper = opt("--proper", DEF_PROPER)
    skip_path = opt("--skip", DEF_SKIP)
    dirs = [a for a in argv if not a.startswith("-")]
    if not dirs:
        sys.exit(__doc__)

    demonyms, phrases = read_proper(proper)
    phrases = sorted(set(phrases) | set(PROSE_PHRASES), key=len, reverse=True)
    skip = read_skip(skip_path)

    files = list(json_files(dirs))
    loaded = [(p, json.load(open(p, encoding="utf-8"))) for p in files]
    present = corpus_words(r for _, data in loaded for r in data)

    words = build_words(demonyms, present)
    lower = {w: w.lower() for w in words}
    lower.update(PHRASES)
    alt = "|".join(re.escape(w) for w in
                   sorted(lower, key=len, reverse=True))
    rx = re.compile(r"(?<![^\W\d_])(?:" + alt + r")(?![^\W\d_])")

    if show:
        for w in sorted(lower):
            print(f"{present.get(w.split()[0], 0):5d}  {w} -> {lower[w]}")
        return

    rows, counts = [], collections.Counter()
    skipped = 0
    print("type\tid\tfield\tword\tbefore\tafter")
    for path, data in loaded:
        dirty = False
        for rec in data:
            if spell.location(rec).lower() in skip:
                skipped += 1
                continue
            if fix_record(rec, rx, lower, phrases, rows, counts):
                dirty = True
        if dirty and apply:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")
    for row in rows:
        print("\t".join(row))

    records = len({(r[0], r[1]) for r in rows})
    print(f"demonyms: {len(rows)} replacements in {records} records, "
          f"{len(lower)} words and phrases, {skipped} records skipped"
          + ("" if apply else " (dry run)"), file=sys.stderr)
    for w, n in counts.most_common():
        print(f"  {n:5d}  {w}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
