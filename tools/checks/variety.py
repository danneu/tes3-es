#!/usr/bin/env python3
"""Report peninsular Spanish usages in a layer's text, for the neutral LatAm migration.

Usage:
    python3 -m tools.checks.variety <report.tsv> [<src_dir>...] [--layer <id>]
               [--lexicon <tsv>]... [--skip <ids.txt>]... [--keep <ids.txt>]
               [--category vosotros|lexicon]

The defaults come from the layer (tools/layout.py): its own plugin
directories and ini text, its ancestry's peninsular word lists (an
inherited part, plan/261020-0900/D4) and its own two record lists below.

Two categories of hit:

  vosotros  the second person plural: vosotros/vosotras, the clitic "os",
            vuestro/a/os/as, verb forms in -áis/-éis/-ís, -asteis/-isteis,
            -abais/-íais, -arais/-ierais/-ieseis, and plural imperatives
            (mirad, decidme, marchaos). The rules live in this file.
  lexicon   peninsular words with a neutral replacement (coger, vale, coche,
            patata...). The list is the layer's `variety-lexicon` part, so it
            can be edited without touching code; see its header for the format.

Fields scanned are the ones spell.py checks: everything align.py knows about,
plus Cell names, Topic/Greeting/Persuasion ids, and the player-visible string
literals in scripts.

Records named in the layer's `spell-nofix` list (deliberate misspellings)
and its `variety-keep` list (deliberate archaic vosotros: 36 Lessons,
Tribunal and Daedric speech, prophecies) are not reported (`--skip`, both by
default). Both files are `Type:id<TAB># reason`, one record per line. A
player-sex female twin `<id>F` is listed when its male line is
(`tools/tree/align.py#listed_key`), so its hits count toward that row.

The `variety-keep` list is this report's own exception file, so `--keep`
reads it a second time: a skipped record it names is still scanned, its hits
are counted as kept, and a row whose record has no peninsular usage left --
or names a record that is no longer in the tree -- is reported as stale, one
line per row:

    variety: stale <file>:<line> <Type:id> <reason>

Unlike the TSV exception files of `tools/tree/keeps.py`, a stale row here does
not fail the run. The same file is the tree's registry of records no script
may rewrite (`just replace`, `lint-fix`, the book and case scripts all read
it), so a row that no longer excuses a variety hit may still be earning its
place; it is a question for the owner, not a finding.

Output is a TSV, one row per hit:

    type, id, field, category, match, snippet (~80 chars around the match)

and a summary on stdout: hits per category, hits per record type, distinct
records touched. This is a report, not a gate: the exit status is always 0.
"""

import argparse
import collections
import hashlib
import os
import re
import sys
from typing import Pattern

from tools.checks import spell  # noqa: E402

from tools.layout import tree  # noqa: E402
from tools.tree.align import listed_key as listed  # noqa: E402


def default_lexicon(layer: str | None = None) -> list[str]:
    """The layer's peninsular word lists: its ancestry's, parents first."""
    return [str(path) for path in tree().chain(layer, "variety-lexicon")]


def protected_lists(layer: str | None = None) -> list[str]:
    """The layer's lists of records no script rewrites: its deliberate
    misspellings and its deliberate peninsular usages."""
    layout = tree()
    return [str(layout.path(layer, part)) for part in ("spell-nofix", "variety-keep")
            if layout.has(layer, part)]


def default_keep(layer: str | None = None) -> str | None:
    """The layer's own `variety-keep` list, the report's exception file."""
    layout = tree()
    return str(layout.path(layer, "variety-keep")) if layout.has(layer, "variety-keep") else None

# Word edges that count accented letters as word characters, unlike \b.
BEG = r"(?<![^\W\d_])"
END = r"(?![^\W\d_])"

# --- vosotros ---------------------------------------------------------------

# Nouns and adjectives that end like a second-person-plural verb form.
# Everything here is checked against the whole lower-cased word.
STOP = {
    # -ís nouns (and plurals of nouns in -í)
    "país", "países", "anís", "anises", "maíz", "raíz", "jabalís", "rubís",
    "esquís", "colibrís", "bisturís", "maravedís", "maniquís", "borceguís",
    "alhelís", "frenesís", "gris", "iris", "tenis", "lapsus",
    # onomatopoeia
    "achís",
    # -ais/-eis nouns
    "seis", "veintiséis", "dieciséis", "reis",
    # -aos/-eos/-íos nouns and adjectives (see IMP_REFLEX below)
    "caos", "nabos", "reos", "feos", "recreos", "correos", "paseos", "deseos",
    "empleos", "museos", "ateos", "hebreos", "europeos", "trofeos", "bloqueos",
    "sorteos", "rodeos", "himeneos", "líos", "ríos", "bríos", "judíos", "tíos",
    "críos", "desafíos", "escalofríos", "navíos", "rocíos", "sombríos",
    "vacíos", "impíos", "fríos", "estíos", "míos", "mediodíos", "gentíos",
    "hastíos", "extravíos", "atavíos", "envíos", "monjíos", "señoríos",
    "poderíos", "regadíos", "albedríos", "caseríos", "cabríos", "sonríos",
}

# Bare plural imperatives: no clitic, so nothing but the word tells us.
BARE_IMP = {
    "mirad", "escuchad", "venid", "decid", "haced", "tened", "ved", "dejad",
    "llevad", "buscad", "tomad", "coged", "salid", "seguid", "esperad",
    "hablad", "dad", "poned", "traed", "marchad", "volved", "cuidad",
    "recordad", "olvidad", "pensad", "sabed", "oíd", "callad", "huid",
    "matad", "morid", "entrad", "quedad", "andad", "parad", "mostrad",
    "vivid", "abrid", "cerrad", "permitid", "disculpad", "perdonad",
    "aceptad", "creed", "temed", "guardad", "contad", "pagad", "dormid",
}
# Also nouns or other words ("la sed", "el id"), so only flagged when they
# open a sentence or follow ¡ / ¿ / a comma.
BARE_IMP_AMBIG = {"id", "sed"}

# Reflexive plural imperatives from -er and -ir verbs. These are a closed list
# on purpose: -eos and -íos are also the plural of a great many nouns and
# adjectives (cráneos, subterráneos, torneos, amoríos, desvaríos), and the
# stem gives no way to tell them apart. The -ar forms in -aos are matched by
# regex instead -- there "caos" is the only word in the way.
IMP_REFLEX = {
    "poneos", "moveos", "protegeos", "defendeos", "deshaceos", "haceos",
    "creeos", "temeos", "volveos", "veos", "tendeos", "ponedme",
    "vestíos", "uníos", "reuníos", "dirigíos", "arrepentíos", "sentíos",
    "dividíos", "decidíos", "subíos", "salíos", "venios", "idos", "iros",
    "medíos", "seguíos", "abríos",
}

# Clitics that can follow a plural imperative. "os" is deliberately absent:
# -ad + os loses the d ("sentaos", never "sentados"), so every -ados/-idos hit
# would be a past participle, not an imperative. The -aos/-eos/-íos rule below
# is what catches the reflexive form.
CLITIC = r"(?:me|te|se|le|les|lo|la|los|las|nos)"

# Each rule is (name, compiled regex). The regex matches a whole word unless
# it says otherwise; a `w` group narrows what gets reported. Rejected: one
# combined regex for these rules (no repeatable gain over the separate ones).
VOSOTROS_RULES = [
    ("pronoun", re.compile(BEG + r"(?:vosotros|vosotras)" + END, re.I)),
    ("vuestro", re.compile(BEG + r"vuestr[oa]s?" + END, re.I)),
    ("clitic-os", re.compile(BEG + r"os" + END, re.I)),
    # -asteis/-isteis, -abais/-íais, -arais/-ierais/-aseis/-ieseis
    ("preterite", re.compile(BEG + r"\w{2,}(?:asteis|isteis)" + END, re.I)),
    ("imperfect", re.compile(BEG + r"\w{2,}(?:abais|íais)" + END, re.I)),
    ("subjunctive", re.compile(
        BEG + r"\w{2,}(?:arais|ierais|aseis|ieseis|areis|iereis)" + END, re.I)),
    # -áis / -éis (future -aréis/-eréis/-iréis and conditional -aríais are
    # subsumed) and -ís, minus the nouns in STOP.
    ("present", re.compile(BEG + r"\w{2,}(?:áis|éis|ís)" + END, re.I)),
    # irregular forms without a written accent
    ("present", re.compile(BEG + r"(?:vais|sois|veis|dais|ibais|erais)" + END, re.I)),
    # imperative + clitic: miradlo, decidme, poneos
    ("imperative", re.compile(BEG + r"\w{2,}(?:ad|ed|id)" + CLITIC + r"s?" + END, re.I)),
    ("imperative", re.compile(BEG + r"\w{2,}aos" + END, re.I)),
]

SENT_START = re.compile(r"(?:^|[¡¿,.!?;:\r\n\"«»—])[\s\"'«»]*$")


def sentence_initial(text, pos):
    """True if the word at `pos` opens a sentence or follows ¡ ¿ or a comma."""
    head = text[max(0, pos - 40):pos]
    head = re.sub(r"<[^>]*>", " ", head)
    return bool(SENT_START.search(head))


def hyphenated(text, a, b):
    """True inside a hyphenated proper name (Foyada Bani-Dad, Ashar-Dad)."""
    return text[a - 1:a] == "-" or text[b:b + 1] == "-"


def vosotros_hits(text):
    """Yield (start, end, form) for every second-person-plural usage."""
    seen = set()

    def take(a, b, word):
        if (a, b) in seen or hyphenated(text, a, b):
            return False
        seen.add((a, b))
        return True

    for _, rx in VOSOTROS_RULES:
        for m in rx.finditer(text):
            word = (m.group("w") if "w" in rx.groupindex else m.group(0))
            if word.lower() in STOP:
                continue
            if take(m.start(), m.end(), word):
                yield m.start(), m.end(), word
    # word lists: bare plural imperatives and the -eos/-íos reflexive forms
    for m in re.finditer(BEG + r"[^\W\d_]{2,}" + END, text):
        low = m.group(0).lower()
        if low in BARE_IMP or low in IMP_REFLEX:
            if take(m.start(), m.end(), m.group(0)):
                yield m.start(), m.end(), m.group(0)
    # "id" and "sed" are also words ("la sed"), so only at a sentence start
    for m in re.finditer(BEG + r"(?:id|sed)" + END, text, re.I):
        if m.group(0).lower() in BARE_IMP_AMBIG \
                and sentence_initial(text, m.start()) \
                and take(m.start(), m.end(), m.group(0)):
            yield m.start(), m.end(), m.group(0)


# --- lexicon ----------------------------------------------------------------

# A deliberately broad union of text every lexicon rule must consume. It is
# only a rejection filter: candidate fields still run all authoritative rules
# below. Keep stems broad so false positives cost time but never hide a hit.
# LEXICON_CANDIDATE_SOURCE_SHA256 is the hash of the pattern column of the
# word lists this union was checked against (read_lexicon). A pattern edit
# that leaves it stale turns the prefilter off (correct, only slower), and
# tests/test_variety.py#LexiconPrefilterTests fails. So a new or changed
# row widens a stem here if it needs one, recomputes the hash, and adds a
# hit of its own to that test's sample text, which carries one per row
# family: a missing stem then fails the test too. Rejected: one alternation
# of all the rules (regex backtracking made the run slower than separate
# rules).
LEXICON_CANDIDATE = re.compile(
    r"cog|coj|vale|venga|enfad|apete|chaval|ech|gilip|hostia|joder|capullo|"
    r"mol|guay|maj|chul|curr|pill|flip|cutre|coche|ordenador|vídeo|patata|"
    r"zumo|cerilla|melocot|jud[ií]a|alubia|aparc|foll|cabre|mosque|chorrada|"
    r"narices|tomar\s+por\s+culo|coste|camarer|cuneta|a\s+por|"
    r"hasta\s+que\s+no|(?:he|has|ha|hemos|han|había|habías|habían|habré|"
    r"habrás|habrá|habrán|habría|habrían)\s+de|raz[oó]n|por\s+libre|"
    r"enhorabuena|alg[uú]n|cuanto\s+antes|cotill|t[ií][oa]|qu[eé]\s+(?:va|iba)|menud|pint",
    re.I)
LEXICON_CANDIDATE_SOURCE_SHA256 = \
    "359553c2d215fd79967a52fc4ee19ecf82d6218e17e56829def3813338474a73"

LexiconRule = tuple[Pattern[str], str, str]


class Lexicon(list[LexiconRule]):
    """Compiled rules plus whether the checked-in prefilter covers them."""

    def __init__(self, rules: list[LexiconRule], candidate_safe: bool) -> None:
        super().__init__(rules)
        self.candidate_safe = candidate_safe


def read_lexicon(paths: str | list[str]) -> Lexicon:
    """-> [(compiled regex, note, replacement)] from one or more word lists,
    in order (a layer's ancestry, parents first)."""
    out: list[LexiconRule] = []
    sources: list[str] = []
    for path in [paths] if isinstance(paths, str) else paths:
        read_lexicon_file(path, out, sources)
    source_sha = hashlib.sha256("\n".join(sources).encode()).hexdigest()
    return Lexicon(out, source_sha == LEXICON_CANDIDATE_SOURCE_SHA256)


def read_lexicon_file(path: str, out: list[LexiconRule], sources: list[str]) -> None:
    """Append one word list's rules and their source patterns."""
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            row = line.split("\t")
            if row[0] == "pattern":
                continue
            if len(row) < 2:
                sys.exit(f"{path}:{lineno}: expected pattern<TAB>note<TAB>replacement")
            try:
                rx = re.compile(row[0], re.I | re.M)
            except re.error as e:
                sys.exit(f"{path}:{lineno}: bad regex: {e}")
            out.append((rx, row[1], row[2] if len(row) > 2 else ""))
            sources.append(row[0])


def lexicon_hits(text: str, lexicon: Lexicon):
    if lexicon.candidate_safe and LEXICON_CANDIDATE.search(text) is None:
        return
    seen = set()
    for rx, _, _ in lexicon:
        for m in rx.finditer(text):
            if "w" in rx.groupindex and m.group("w") is not None:
                a, b, word = m.start("w"), m.end("w"), m.group("w")
            else:
                a, b, word = m.start(), m.end(), m.group(0)
            if (a, b) in seen:
                continue
            seen.add((a, b))
            yield a, b, word


# --- the scan, as one call -------------------------------------------------

def hits(text, lexicon, category=None):
    """Yield (start, end, match, category) for every variety hit in `text`.

    The reusable form of what `main` does per field; `category` narrows the
    scan to "vosotros" or "lexicon" exactly as the CLI flag does.
    """
    if category in (None, "vosotros"):
        for a, b, word in vosotros_hits(text):
            yield a, b, word, "vosotros"
    if category in (None, "lexicon"):
        for a, b, word in lexicon_hits(text, lexicon):
            yield a, b, word, "lexicon"


# --- report -----------------------------------------------------------------

def snippet(text, a, b, width=80):
    pad = max(0, (width - (b - a)) // 2)
    s = text[max(0, a - pad):a] + "[" + text[a:b] + "]" + text[b:b + pad]
    s = re.sub(r"\s+", " ", s)
    return s.replace("\t", " ").strip()


def read_skip(paths):
    ids = set()
    for path in paths:
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            ids |= {line.split("#", 1)[0].strip().lower() for line in f} - {""}
    return ids


def read_keep(path):
    """`Type:id` lowered -> (line number, the `# reason` as written).

    Same file shape as the skip lists; the reason is what a stale row prints.
    """
    rows = {}
    if not path or not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            location, _, note = line.partition("#")
            location = location.strip()
            if not location:
                continue
            rows[location.lower()] = (number, location, note.strip())
    return rows


def main(argv=None):
    p = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(__doc__.split("\n")[3:]))
    p.add_argument("report", help="TSV report to write")
    p.add_argument("src_dirs", nargs="*", help="unpacked plugin directories "
                   "(default: the layer's own, and its ini text)")
    p.add_argument("--layer", help="the layer (default: the root layer)")
    p.add_argument("--lexicon", action="append", metavar="FILE",
                   help="peninsular word list; repeatable (default: the layer's)")
    p.add_argument("--skip", action="append", metavar="FILE",
                   help="records to leave unreported; repeatable "
                        "(default: the layer's two record lists)")
    p.add_argument("--keep", metavar="FILE",
                   help="records whose peninsular usage is deliberate; a row "
                        "with none left is stale (default: the layer's)")
    p.add_argument("--category", choices=("vosotros", "lexicon"),
                   help="report only this category")
    args = p.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    if not args.src_dirs:
        args.src_dirs = [str(d) for d in layout.plugin_dirs(layer)] + (
            [str(layout.path(layer, "ini"))] if layout.has(layer, "ini") else [])
    if args.keep is None:
        args.keep = default_keep(layer)

    lexicon = read_lexicon(args.lexicon or default_lexicon(layer))
    skip = read_skip(args.skip if args.skip else protected_lists(layer))
    keep = read_keep(args.keep)

    rows = []
    skipped = 0
    used = set()
    for rec in spell.align.load_src_dirs(args.src_dirs):
        loc = spell.location(rec)
        low = loc.lower()
        rtype, _, rid = loc.partition(":")
        found = []
        # A female twin is listed when its male line is (align.listed_key).
        skipped_by = listed(low, skip)
        kept_by = listed(low, keep)
        if skipped_by is None or kept_by is not None:
            for field, text in spell.record_texts(rec):
                for a, b, word, category in hits(text, lexicon, args.category):
                    found.append((rtype, rid, field, category, word,
                                  snippet(text, a, b)))
        if kept_by is not None and found:
            used.add(kept_by)
        if skipped_by is not None:
            skipped += 1
            continue
        rows.extend(found)

    stale = [keep[key] for key in keep if key not in used]

    rows.sort(key=lambda r: (r[3], r[4].lower(), r[0], r[1]))
    with open(args.report, "w", encoding="utf-8") as f:
        f.write("type\tid\tfield\tcategory\tmatch\tsnippet\n")
        for row in rows:
            f.write("\t".join(row) + "\n")

    by_cat = collections.Counter(r[3] for r in rows)
    by_type = collections.Counter(r[0] for r in rows)
    records = {(r[0], r[1]) for r in rows}
    for number, location, note in sorted(stale):
        print(f"variety: stale {os.path.basename(args.keep or '')}:{number} "
              f"{location} {note}", file=sys.stderr)
    print(f"variety: {len(rows)} hits in {len(records)} records "
          f"({skipped} records skipped), {len(stale)} stale "
          f"({len(used)} kept) -> {args.report}")
    print("  by category:")
    for k, n in by_cat.most_common():
        print(f"    {n:6d}  {k}")
    print("  by record type:")
    for k, n in by_type.most_common():
        print(f"    {n:6d}  {k}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
