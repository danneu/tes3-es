#!/usr/bin/env python3
"""Five scripted fixes over DialogueInfo text (ROADMAP pass 6, DECISIONS 49).

Usage:
    dialogue_case.py <src_dir>... [--apply]
                     [--fix names|case|titles|quotes|solo]
                     [--proper <tsv>] [--except <tsv>] [--skip <ids.txt>]
                     [--report <dir>] [--words]

    --apply       write the files; without it nothing is written
    --fix <name>  run only this fix; repeatable, default all five
    --report <d>  write one TSV per fix into <d> as well as to stdout
    --words       print the case word list and exit

Only DialogueInfo records are read, and of those only the `text` field and the
player-visible string literals of `script_text` (MessageBox, Choice and Say
subtitles, through scripts/spell.py). Books, names, topic ids and cell names
are other passes' business and are never written here.

The five fixes
--------------
names   A record name of two words or more that prose cites is written with the
        casing of its own `name` field, which pass 4 sentence-cased
        ("La Lengua Comun" -> "La lengua comun"). Only ever lower-cases: where
        the name has a capital and the text does not, the text wins, so no
        capital is ever introduced.

case    Carried English capitalization of common nouns in running prose
        (calques inventory S6, DECISIONS 49 item 5). An explicit word list,
        as in scripts/ranks.py: a heuristic is not used, so the pass stays
        reviewable and idempotent. WORDS holds the common nouns, PHRASES the
        multiword forms whose other words are not common nouns on their own.

titles  Journal quest names (`quest_state == "Name"`, 1797 records) still
        carry the English Title Case of the journal index. They take the
        sentence case of DECISIONS 44, with the same tables: the first word of
        the title and the first word after `: ` keep their capital, a word the
        corpus never writes in lower case is a proper noun and keeps it, and
        everything the tables protect keeps it.

quotes  Single quotes used as quotation marks become the double straight
        quotes of DECISIONS 49 item 1. Only a pair around a word or phrase is
        converted; an apostrophe inside a word (Ald'ruhn, Rithari's, na') is
        never touched, and neither is a quote inside a protected topic id or
        cell name. Anything that does not pair cleanly is reported, not
        rewritten.

quotes is disabled inside a script literal: the literal is delimited by `"`
itself, so writing one into it would end the string.

solo    "solo" carries no accent (2010 orthography, DECISIONS 49 item 6).

What keeps its capital in `case` and `titles`
---------------------------------------------
The first word of a sentence (demonyms.sentence_start); an engine placeholder
(%PCRank); every word row of scratch/20260904-proper-nouns.tsv; every phrase of
that table plus demonyms.PROSE_PHRASES; every Cell
name, matched case-insensitively as scripts/protect.py matches it; an ALL-CAPS
token. Dialogue topic ids are NOT protected: the engine matches a topic
case-insensitively, so a casing pass does not break a link (GUIDELINES, "What
never changes"), and pass 6 renames the ids that diverge with
scripts/rename_topic.py. The ids that would diverge are listed in the report.

Records in spell-nofix.txt and variety-keep.txt are never written, and neither
are the `record` rows of the exception table.
"""

import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import demonyms  # noqa: E402
import protect  # noqa: E402
import ranks  # noqa: E402
import spell  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_PROPER = demonyms.DEF_PROPER
DEF_EXCEPT = ranks.DEF_EXCEPT
DEF_SKIP = ranks.DEF_SKIP
FIXES = ("names", "case", "titles", "quotes", "solo")
# Record types whose `name` is an identifier or an organization, not a
# description prose can cite in sentence case.
NAME_SKIP_TYPES = {"Cell", "Dialogue", "DialogueInfo", "Script",
                   "GameSetting", "Faction", "Region", "Birthsign",
                   "Race", "Class"}
# Types whose `name` is a person, a place or an organization: a phrase of one
# is protected wherever prose spells it out ("Bragor Zapatos-Nuevos").
PERSON_TYPES = {"Npc", "Creature", "Faction", "Region"}

# `name` fields pass 4 lower-cased a proper noun in. Prose must not copy them,
# and they are listed in scratch/20260904-dialogue-case.md to be fixed by hand.
NAME_BUGS = {
    "Molag mar": "the town Molag Mar (three Activator signposts)",
    "Sotha sil": "the god Sotha Sil (an Activator signpost)",
    "Alma de Sotha sil": "the god Sotha Sil (a Spell name)",
    "Compañía minera de caldera": "the town Caldera (an Activator signpost)",
    "Maar gan": "the town Maar Gan (three Activator signposts)",
    "Maar gan (camino principal)": "the town Maar Gan",
    "Maar gan (camino secundario)": "the town Maar Gan",
    "Dagoth drals": "the Ash Vampire Dagoth Drals (a Creature name)",
}

# ---------------------------------------------------------------- fix `case`
#
# Common nouns the upstream capitalized because the English does. One base
# form per gender; ranks.variants() generates the number and gender variants
# and only the ones the corpus actually writes capitalized are used.
#
# Grouped by the evidence that settles each group:
#   1. item and equipment head nouns -- pass 4 sentence-cased every item name
#      ("Espada de hierro"), so the head noun is lower case everywhere but as
#      the first word of a label;
#   2. schools of magic, effects and spell head nouns -- same, plus standard
#      Spanish, which lower-cases disciplines;
#   3. diseases and afflictions -- "la plaga", "la enfermedad corprus";
#   4. documents and errands;
#   5. offices and posts scripts/ranks.py did not carry (DECISIONS 46).
WORDS = """
    anillo amuleto bastón túnica bota cinturón cinto casco coraza brazal
    hombrera zapato guantelete greba espada hacha daga maza escudo arco
    flecha dardo camisa pantalón falda capa guante poción pergamino llave
    gema copa cota cinta tanto lanza martillo saya jubón

    conjuración alteración ilusión restauración destrucción misticismo
    alquimia encantamiento intervención invisibilidad levitación

    plaga enfermedad fiebre veneno maldición peste

    dios

    escrito papel informe nota carta recibo contrato licencia permiso
    peregrinaje

    canónigo sobrecargo factor joyero alcaide sanador
""".split()

# Forms ranks.variants() invents that are a different word in this corpus.
EXCLUDE = {
    "Contrata", "Contratas",          # hiring, not "contrato"
    "Tanta", "Tantas", "Tantos",      # the adverb, not the dagger
    "Sobrecarga", "Sobrecargas",      # the Burden effect, not the office
    "Capo", "Capos", "Coto", "Cotos", "Boto", "Botos", "Noto", "Carto",
    "Diosa", "Diosas",                # Almalexia and Mephala, named beings
    "Dios",                           # singular: the name, as in "por el amor
                                      # de Dios" and "la armadura de Dios";
                                      # only the plural and the epithets below
                                      # are the common noun
}

# Multiword forms whose other words are not common nouns of their own, so the
# word-by-word rule would leave them half converted. The lower-case form is
# the one the `name` field of the record they cite already uses.
PHRASES = {
    "Canónigo Supremo": "canónigo supremo",
    "Canóniga Suprema": "canóniga suprema",
    "Intervención Divina": "intervención divina",
    "Intervención Almsivi": "intervención almsivi",
    "Curar Enfermedad Común": "curar enfermedad común",
    "Curar Enfermedad de Plaga": "curar enfermedad de plaga",
    "Curar Enfermedad": "curar enfermedad",
    "Enfermedad Común": "enfermedad común",
    "Hacha de Guerra": "hacha de guerra",
    "Espada Larga": "espada larga",
    "Espada Corta": "espada corta",
    "Espada Ancha": "espada ancha",
    # the table protects "Sacerdotes Disidentes"; this is the half-lowered
    # form, which is not the organization's name as written
    "sacerdotes Disidentes": "sacerdotes disidentes",
    "sacerdote Disidente": "sacerdote disidente",
    "sacerdotisa Disidente": "sacerdotisa disidente",
    # a deity's epithet built on the common noun: both words go down together
    "Dios Viviente": "dios viviente",
    "Dioses Vivientes": "dioses vivientes",
    "Dios Dragón": "dios dragón",
    "Dios Loco": "dios loco",
    "Falsos Dioses": "falsos dioses",
    "Viejos Dioses": "viejos dioses",
    "Tres Dioses": "tres dioses",
    "Cinta Laberíntica": "cinta laberíntica",
}

# ------------------------------------------------------------- fix `quotes`
OPEN_PREV = set(" \t\r\n([{¿¡\"/*—-«")
CLOSE_NEXT = set(" \t\r\n)]}.,;:!?\"/—-»")

# ---------------------------------------------------------------- fix `solo`
SOLO_RX = re.compile(r"(?<![^\W\d_])([Ss])ólo(?![^\W\d_])")

# --------------------------------------------------------------- fix `titles`
TITLE_SMALL = {"de", "del", "la", "las", "el", "los", "y", "e", "en", "con",
               "a", "al", "para", "por", "o", "u", "un", "una", "unos",
               "unas", "que", "se", "su", "sus", "lo", "le", "les", "sin",
               "sobre", "ante", "tras", "desde", "hasta", "entre"}


def load(dirs):
    """[(path, records)] for every json file under `dirs`."""
    return [(p, json.load(open(p, encoding="utf-8")))
            for p in demonyms.json_files(dirs)]


def dialogue_texts(rec):
    """Yield (field, text) for the fields this pass may rewrite."""
    if isinstance(rec.get("text"), str):
        yield "text", rec["text"]


def build_case(loaded, keep):
    """-> (regex, {found: lower}) for the `case` fix."""
    present = demonyms.corpus_words(r for _, data in loaded for r in data)
    lower = {}
    for base in WORDS:
        for v in ranks.variants(base):
            cap = v[:1].upper() + v[1:]
            if cap in present and cap not in keep and cap not in EXCLUDE:
                lower[cap] = v
    lower.update(PHRASES)
    alt = "|".join(re.escape(w) for w in sorted(lower, key=len, reverse=True))
    rx = re.compile(r"(?<![^\W\d_])(?:" + alt + r")(?![^\W\d_])")
    return rx, lower


def read_keep_nondemonym(path):
    """Single-word rows of the proper-noun table that are not demonyms.

    A demonym is lower case on purpose (DECISIONS 30), so a name that writes
    "Cofre dwemer" is right, not a slip.
    """
    keep = set()
    for line in open(path, encoding="utf-8"):
        if line.startswith("#"):
            continue
        row = line.rstrip("\n").split("\t")
        if len(row) >= 2 and row[0] != "word" and " " not in row[0] \
                and row[1] not in ("demonym", "numeral") and len(row[0]) > 2:
            keep.add(row[0])
    return keep


def build_names(records, protected_words):
    """-> (regex, {lowercased name: name as written}) for the `names` fix.

    Every `name` field of two words or more that pass 4 already sentence-cased.
    A citation of one of these in prose is rewritten to the casing of the name
    itself (DECISIONS 49 item 8 says a cited book title follows its `name`; the
    same holds for the item and spell names prose quotes). Nothing is ever
    upper-cased, and a name whose lower-case word is attested capitalized in a
    person, place or organization name is dropped: those are the three pass-4
    slips ("Molag mar", "Sotha sil", "Compañía minera de caldera"), which are
    reported instead of being copied into prose.
    """
    seen = collections.Counter()  # noqa: F841 (kept for the docstring's sake)
    for rec in records:
        if rec.get("type") in NAME_SKIP_TYPES:
            continue
        n = rec.get("name")
        if isinstance(n, str) and len(n.strip()) >= 8 and " " in n.strip():
            seen[n.strip()] += 1
    canon, dropped = {}, []
    for n in sorted(seen, key=lambda s: -seen[s]):
        if n == n.title():
            continue                       # nothing to lower
        if n in NAME_BUGS:
            dropped.append((n, NAME_BUGS[n]))
            continue
        bad = [w for w in demonyms.WORD.findall(n)
               if w[:1].islower() and w[:1].upper() + w[1:] in protected_words]
        if bad:
            dropped.append((n, "lower-cases " + ", ".join(bad)
                            + ", which the proper-noun table protects"))
            continue
        canon.setdefault(n.lower(), n)
    alt = "|".join(re.escape(k) for k in sorted(canon, key=len, reverse=True))
    rx = re.compile(r"(?<![^\W\d_])(?:" + alt + r")(?![^\W\d_])", re.I)
    return rx, canon, dropped


def spans_of(text, phrases, cell_rx, name_rx=None):
    """The character spans no fix may touch."""
    spans = demonyms.protected_spans(text, phrases)
    spans += [(m.start(), m.end()) for m in cell_rx.finditer(text)]
    if name_rx is not None:
        spans += [(m.start(), m.end()) for m in name_rx.finditer(text)]
    return spans


def in_spans(spans, a, b):
    """True when [a, b) touches a protected span at all, not only inside one.

    Overlap, not containment: "Club del Muro Sur" must not be rewritten as a
    whole just because the protected phrase "Muro Sur" is shorter than it.
    """
    return any(a < e and s < b for s, e in spans)


def hyphen_bound(text, a, b):
    """True next to a hyphen: a compound epithet ("Bragor Zapatos-Nuevos")."""
    return (a and text[a - 1] == "-") or (b < len(text) and text[b] == "-")


ALLCAPS = re.compile(r"(?<![^\W\d_])[^\W\d_]*[A-ZÁÉÍÓÚÑÜ]{2,}[^\W\d_]*(?![^\W\d_])")


def lower_like(found, model):
    """`found` with only the letters `model` writes in lower case lowered.

    An ALL-CAPS token inside `found` is left alone: it is shouted or an
    acronym ("AZÚCAR LUNAR", "Intervención de ALMSIVI"), not a casing slip.
    """
    out = [b if a.isupper() and b == a.lower() else a
           for a, b in zip(found, model)]
    for m in ALLCAPS.finditer(found):
        out[m.start():m.end()] = list(found[m.start():m.end()])
    return "".join(out)


def fix_names(text, rx, canon, spans):
    """-> (new text, [(name, before, after)])."""
    changes, out, last = [], [], 0
    for m in rx.finditer(text):
        if in_spans(spans, m.start(), m.end()):
            continue
        new = lower_like(m.group(0), canon[m.group(0).lower()])
        if demonyms.sentence_start(text, m.start()):
            new = m.group(0)[:1] + new[1:]
        if new == m.group(0):
            continue
        out.append(text[last:m.start()])
        out.append(new)
        last = m.end()
        changes.append((m.group(0),
                        demonyms.window(text, m.start(), m.end()),
                        demonyms.window(text, m.start(), m.end(), new)))
    if not changes:
        return text, changes
    out.append(text[last:])
    return "".join(out), changes


def fix_case(text, rx, lower, spans):
    """-> (new text, [(word, before, after)]); ranks.convert with spans given."""
    changes, out, last = [], [], 0
    for m in rx.finditer(text):
        if in_spans(spans, m.start(), m.end()):
            continue
        if hyphen_bound(text, m.start(), m.end()):
            continue
        if m.start() and text[m.start() - 1] == "%":
            continue
        new = lower.get(m.group(0)) or m.group(0).lower()
        if demonyms.sentence_start(text, m.start()):
            new = new[:1].upper() + new[1:]
            if new == m.group(0):
                continue
        out.append(text[last:m.start()])
        out.append(new)
        last = m.end()
        changes.append((m.group(0),
                        demonyms.window(text, m.start(), m.end()),
                        demonyms.window(text, m.start(), m.end(), new)))
    if not changes:
        return text, changes
    out.append(text[last:])
    return "".join(out), changes


def fix_title(text, spans, keepwords, attested):
    """Sentence-case one journal quest name. -> (new text, [(word, ...)])."""
    changes, out, last = [], [], 0
    # the first word of the title and the first word after a colon keep their
    # capital, even behind an opening mark ("Gremio de Magos: ¡No soy...")
    starts = set()
    for m in re.finditer(r'(?:^|:)[\s"\'«¡¿(\[]*', text):
        starts.add(m.end())
    for m in demonyms.WORD.finditer(text):
        w = m.group(0)
        if not w[:1].isupper() or m.start() in starts:
            continue
        if in_spans(spans, m.start(), m.end()):
            continue
        if hyphen_bound(text, m.start(), m.end()):
            continue
        if m.start() and text[m.start() - 1] == "%":
            continue
        if w.upper() == w and len(w) > 1:
            continue                              # ALL-CAPS token
        if any(c.isupper() for c in w[1:]):
            continue                              # internal capital
        if w in keepwords:
            continue
        low = w.lower()
        if low not in attested and low not in TITLE_SMALL:
            continue                              # never lower-cased: a name
        out.append(text[last:m.start()])
        out.append(low)
        last = m.end()
        changes.append((w, demonyms.window(text, m.start(), m.end()),
                        demonyms.window(text, m.start(), m.end(), low)))
    if not changes:
        return text, changes
    out.append(text[last:])
    return "".join(out), changes


def quote_marks(text, spans):
    """The `'` positions that are candidate quotation marks, with their role."""
    out = []
    for m in re.finditer(r"'", text):
        i = m.start()
        prev = text[i - 1] if i else ""
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if prev.isalnum() and nxt.isalnum():
            continue                              # apostrophe inside a word
        if in_spans(spans, i, i + 1):
            continue                              # topic id or cell name
        opening = ((prev == "" or prev in OPEN_PREV)
                   and nxt not in ("", " ", "\t", "\r", "\n"))
        closing = ((nxt == "" or nxt in CLOSE_NEXT)
                   and prev not in ("", " ", "\t", "\r", "\n"))
        out.append((i, opening, closing))
    return out


def fix_quotes(text, spans):
    """-> (new text, [(before, after)], [unpaired windows])."""
    ms = quote_marks(text, spans)
    pairs, left, i = [], [], 0
    while i < len(ms):
        pos, op, _ = ms[i]
        if op:
            for j in range(i + 1, len(ms)):
                if ms[j][2]:
                    pairs.append((pos, ms[j][0]))
                    i = j + 1
                    break
            else:
                left.append(pos)
                i += 1
        else:
            left.append(pos)
            i += 1
    if not pairs:
        return text, [], [demonyms.window(text, p, p + 1) for p in left]
    chars = list(text)
    changes = []
    for a, b in pairs:
        chars[a] = '"'
        chars[b] = '"'
        changes.append((demonyms.window(text, a, b + 1),
                        demonyms.window(text, a, b + 1,
                                        '"' + text[a + 1:b] + '"')))
    return ("".join(chars), changes,
            [demonyms.window(text, p, p + 1) for p in left])


def fix_solo(text):
    changes = []
    for m in SOLO_RX.finditer(text):
        changes.append((m.group(0),
                        demonyms.window(text, m.start(), m.end()),
                        demonyms.window(text, m.start(), m.end(),
                                        m.group(1) + "olo")))
    return SOLO_RX.sub(lambda m: m.group(1) + "olo", text), changes


def main(argv):
    argv = list(argv[1:])
    apply = "--apply" in argv
    show = "--words" in argv
    argv = [a for a in argv if a not in ("--apply", "--words")]

    def opt(flag, default):
        out = []
        while flag in argv:
            i = argv.index(flag)
            out.append(argv[i + 1])
            del argv[i:i + 2]
        return out or default

    proper = opt("--proper", [DEF_PROPER])[-1]
    except_path = opt("--except", [DEF_EXCEPT])[-1]
    skip_paths = opt("--skip", DEF_SKIP)
    report_dir = opt("--report", [None])[-1]
    fixes = [f for f in opt("--fix", list(FIXES)) if f in FIXES]
    dirs = [a for a in argv if not a.startswith("-")]
    if not dirs or not fixes:
        sys.exit(__doc__)

    _, phrases = demonyms.read_proper(proper)
    phrases = sorted(set(phrases) | set(demonyms.PROSE_PHRASES),
                     key=len, reverse=True)
    keepwords = ranks.read_keep(proper)
    skip = ranks.read_records(except_path)
    for path in skip_paths:
        skip |= demonyms.read_skip(path)

    loaded = load(dirs)
    vocab = protect.Vocabulary()
    attested, topics = set(), {}
    protected_words, person_names = set(), set()
    for _, data in loaded:
        for rec in data:
            t = rec.get("type")
            if t == "Cell":
                vocab.add(rec)
            if t == "Dialogue":
                topics[rec["id"].lower()] = rec["id"]
            n = rec.get("name")
            if isinstance(n, str) and t in PERSON_TYPES | {"Cell"}:
                for m in demonyms.WORD.finditer(n):
                    if m.group(0)[:1].isupper():
                        protected_words.add(m.group(0))
                if t in PERSON_TYPES and " " in n.strip() and len(n.strip()) >= 6:
                    person_names.add(n.strip())
            for _, text in align.texts(rec):
                for m in demonyms.WORD.finditer(text):
                    if m.group(0)[:1].islower():
                        attested.add(m.group(0))
    cell_rx = vocab.regex()
    name_rx = re.compile(
        r"(?<![^\W\d_])(?:"
        + "|".join(re.escape(n) for n in sorted(person_names, key=len,
                                                reverse=True))
        + r")(?![^\W\d_])", re.I)
    names_rx, canon, dropped = build_names(
        (r for _, data in loaded for r in data),
        read_keep_nondemonym(proper))

    rx, lower = build_case(loaded, keepwords)
    if show:
        for w in sorted(lower):
            print(f"{w} -> {lower[w]}")
        return

    rows = {f: [] for f in FIXES}
    counts = {f: collections.Counter() for f in FIXES}
    recs = {f: set() for f in FIXES}
    unpaired, skipped, renames = [], 0, collections.Counter()

    for path, data in loaded:
        dirty = False
        for rec in data:
            if rec.get("type") != "DialogueInfo":
                continue
            loc = spell.location(rec)
            if loc.lower() in skip:
                skipped += 1
                continue
            rid = str(rec.get("id", ""))

            def run(text, field):
                nonlocal dirty
                changed = text
                spans = spans_of(changed, phrases, cell_rx, name_rx)
                if "names" in fixes:
                    changed, ch = fix_names(changed, names_rx, canon, spans)
                    for word, before, after in ch:
                        rows["names"].append((rid, field, word, before, after))
                        counts["names"][word] += 1
                        recs["names"].add((path, rid))
                    spans = spans_of(changed, phrases, cell_rx, name_rx)
                if "case" in fixes:
                    changed, ch = fix_case(changed, rx, lower, spans)
                    for word, before, after in ch:
                        rows["case"].append((rid, field, word, before, after))
                        counts["case"][word] += 1
                        recs["case"].add((path, rid))
                        tid = topics.get(word.lower())
                        if tid is not None and tid != lower.get(word, word.lower()):
                            renames[tid] += 1
                if ("titles" in fixes and field == "text"
                        and rec.get("quest_state") == "Name"):
                    changed, ch = fix_title(changed, spans, keepwords, attested)
                    for word, before, after in ch:
                        rows["titles"].append((rid, field, word, before, after))
                        counts["titles"][word] += 1
                        recs["titles"].add((path, rid))
                if "quotes" in fixes and field != "script_text":
                    # never inside a script literal: the literal is itself
                    # delimited by `"`, so a `"` in it would end the string
                    changed, ch, left = fix_quotes(changed, spans)
                    for before, after in ch:
                        rows["quotes"].append((rid, field, "'", before, after))
                        counts["quotes"]["'"] += 1
                        recs["quotes"].add((path, rid))
                    unpaired.extend((rid, field, w) for w in left)
                if "solo" in fixes:
                    changed, ch = fix_solo(changed)
                    for word, before, after in ch:
                        rows["solo"].append((rid, field, word, before, after))
                        counts["solo"][word] += 1
                        recs["solo"].add((path, rid))
                if changed != text:
                    dirty = True
                return changed

            for field, text in dialogue_texts(rec):
                rec[field] = run(text, field)
            if isinstance(rec.get("script_text"), str):
                rec["script_text"] = spell.sub_script_literals(
                    rec["script_text"], lambda t: run(t, "script_text"))
        if dirty and apply:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")

    header = "id\tfield\tword\tbefore\tafter"
    for f in fixes:
        print(f"# {f}")
        print(header)
        for row in rows[f]:
            print("\t".join(row))
        if report_dir:
            os.makedirs(report_dir, exist_ok=True)
            with open(os.path.join(report_dir, f"dialogue-{f}.tsv"), "w",
                      encoding="utf-8") as fh:
                fh.write(header + "\n")
                for row in rows[f]:
                    fh.write("\t".join(row) + "\n")
        print(f"{f}: {len(rows[f])} occurrences in {len(recs[f])} records"
              + ("" if apply else " (dry run)"), file=sys.stderr)
        for w, n in counts[f].most_common(40):
            print(f"  {n:5d}  {w}", file=sys.stderr)
    print(f"{skipped} records skipped (spell-nofix, variety-keep, exceptions)",
          file=sys.stderr)
    if "quotes" in fixes:
        print(f"unpaired single quotes left for hand review: {len(unpaired)}",
              file=sys.stderr)
        if report_dir:
            with open(os.path.join(report_dir, "dialogue-quotes-unpaired.tsv"),
                      "w", encoding="utf-8") as fh:
                fh.write("id\tfield\twindow\n")
                for row in unpaired:
                    fh.write("\t".join(row) + "\n")
    if "names" in fixes and dropped:
        print(f"name fields dropped from the `names` map, their lower-case "
              f"word being a proper noun elsewhere: {len(dropped)}",
              file=sys.stderr)
        for n, bad in dropped[:20]:
            print(f"         {n}  ({bad})", file=sys.stderr)
    if "case" in fixes and renames:
        print(f"topic ids whose spelling the case fix diverges from: "
              f"{len(renames)}", file=sys.stderr)
        for t, n in renames.most_common(20):
            print(f"  {n:5d}  {t}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
