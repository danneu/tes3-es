#!/usr/bin/env python3
"""Lower-case ranks, offices, posts and member nouns in Spanish prose.

ROADMAP pass 6, decided in scratch/20260904-rank-words.md. Standard Spanish
writes titles, dignities, posts and ranks as common nouns, in lower case, even
before a personal name and in the vocative ("el adalid", "el maestro Aryon",
"la desaparición del capitán Carius", "Sí, capitán"). Names and rank_names
were converted in pass 4; this script does the running text.

Usage:
    ranks.py <src_dir>... [--apply] [--proper <tsv>] [--except <tsv>]
                          [--skip <ids.txt>]

    --apply          write the files; without it nothing is written
    --proper <tsv>   proper-noun table (default scratch/20260904-proper-nouns.tsv)
    --except <tsv>   exception table   (default scratch/20260904-case-exceptions.tsv);
                     its `record` rows name whole records this pass never touches
    --skip <file>    records never edited; repeatable
                     (default spell-nofix.txt and variety-keep.txt)
    --words          print the word list and exit

The word list is WORDS below -- the faction rank names, the class names and
the civil and military titles of the brief -- expanded with gender and number
variants. A variant is used only if the corpus actually writes it capitalized,
so the list stays honest. PHRASES adds the multiword titles whose second word
is not a rank noun of its own ("Gran Maestro", "Mago de Combate", "Jefe de
Guerra"), which would otherwise be left half converted.

The fields, the skip of a record in spell-nofix.txt, the protection of a
phrase in the proper-noun table and the TSV report are scripts/demonyms.py's,
whose helpers this script reuses:

    type <TAB> id <TAB> field <TAB> word <TAB> before <TAB> after

What keeps its capital: the first word of a sentence (a phrase that opens one
keeps only that first capital: "Gran maestro"); the English loans Lord, Lady
and Armiger; the fossilized treatment formulas (Su Majestad, Su Alteza, Su
Excelencia, Su Señoría); San/Santa/Santo (DECISIONS 30); the epithets
Nerevarine and Encarnado; an engine placeholder (%PCRank, %Faction); and every
phrase of the proper-noun table -- organizations ("Gremio de Magos", "Guardia
Real", "Sacerdotes Disidentes"), god names and epithets ("Señora de la
Misericordia", "Rey Sombrío") and the office phrase "Mujer Sabia". None of
these is in WORDS, and the phrases are matched first. A proper noun the tables
do not know is added there, never special-cased here.
"""

import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import demonyms  # noqa: E402
import spell  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEF_PROPER = demonyms.DEF_PROPER
DEF_EXCEPT = os.path.join(HERE, "scratch", "20260904-case-exceptions.tsv")
DEF_SKIP = [os.path.join(HERE, "spell-nofix.txt"),
            os.path.join(HERE, "variety-keep.txt")]

# Ranks, offices, posts and member nouns: one base form per gender, the number
# and gender variants generated. Every faction rank name, every class name and
# the civil and military titles of the setting, plus the tail of section 1 of
# the brief (words the corpus never capitalizes, harmless to carry).
WORDS = """
    acólito adalid adepto adivino agente alcalde alquimista apóstol aprendiz
    archicanciller archimago ashkhan asesino bandido bandolero bardo barón
    boyante bravucón brujo bruja cabecilla caballero cacique camarero campeón
    canciller capataz capitán centinela centurión cerebro chamán clérigo
    comandante concejal conde conjurador consejero curandero custodio defensor
    discípulo duque duquesa ejecutor embajador emisario emperador emperatriz
    escudero esclavo espadachín espía evocador explorador general
    gentilhombre gobernador guardia guardián guerrero guía gulakhan hechicero
    heraldo hermano hermana herrero iniciado inquisidor invocador jefe juez
    ladrón lancero legado legionario
    maestro maestra maga mago magistrado mariscal matón mayordomo mercader prestamista
    monje notario novicio oficial oráculo ordenador ordenanza paladín pariente
    patriarca patrón peregrino prefecto primado primo princesa príncipe profeta
    profetisa protector ratero recluta redentor regente reina rey rufián sabia
    sabio sacerdote sacerdotisa salvador secuaz seglar senescal señor señora
    simpatizante sirviente soldado taumaturgo templario tribuno verdugo vidente
    vigía vigilante visionario viuda vocal
""".split()

# Feminines and plurals the generator cannot reach from the base form.
IRREGULAR = {
    "rey": ["reyes"],
    "señor": ["señores"],
    "profeta": ["profetas"],
    "juez": ["jueces"],
    "vigía": ["vigías"],
    "jefe": ["jefa", "jefas"],
    "guía": ["guías"],
}

# Forms the generator invents that are a different word in this corpus, not a
# variant of the rank noun. (A proper noun is protected by a row of the
# proper-noun table instead; these are not proper nouns.)
EXCLUDE = {
    "Reino", "Reinos",      # kingdom, not a variant of "reina"
    "Reya", "Reyas",        # the surname Drathas Reyas, not a variant of "rey"
    "Custodia", "Custodias",  # the Wards of the constellations, and an item
}

# Multiword titles whose other words are not rank nouns, so the word-by-word
# rule would leave them half converted ("Gran maestro", "mago de Combate").
# Listed with the lower-case form the faction rank_names and class names use.
PHRASES = {
    "Gran Maestro": "gran maestro",
    "Grandes Maestros": "grandes maestros",
    "Gran Vidente": "gran vidente",
    "Gran Mago de Combate": "gran mago de combate",
    "Mago de Combate Real": "mago de combate real",
    "Mago de Combate": "mago de combate",
    "Magos de Combate": "magos de combate",
    "Mago de Batalla": "mago de batalla",
    "Magos de Batalla": "magos de batalla",
    "Alto Mago": "alto mago",
    "Alto Consejero": "alto consejero",
    "Primer Consejero": "primer consejero",
    "Consejero Mayor": "consejero mayor",
    "Honorable Consejero": "honorable consejero",
    "Honorable Consejera": "honorable consejera",
    "Maestro Supremo": "maestro supremo",
    "Maestros Supremos": "maestros supremos",
    "Mago Supremo": "mago supremo",
    "Mago Maestro": "mago maestro",
    "Sacerdote Supremo": "sacerdote supremo",
    "Ordenanza Supremo": "ordenanza supremo",
    "Ordenanzas de Guerra": "ordenanzas de guerra",
    "Maestro Mayor": "maestro mayor",
    "Maestro de Armas": "maestro de armas",
    "Maestro de la Caza": "maestro de la caza",
    "Maestro de Ceremonias": "maestro de ceremonias",
    "Maestro de Incunables": "maestro de incunables",
    "Maestros del Baile": "maestros del baile",
    "Alto Señor Artesano": "alto señor artesano",
    "Maestro Artesano": "maestro artesano",
    "Maestros Artesanos": "maestros artesanos",
    "Señor Artesano": "señor artesano",
    "Caballero Sagrado": "caballero sagrado",
    "Caballero Errante": "caballero errante",
    "Caballero Licenciado": "caballero licenciado",
    "Caballero de la Guirnalda": "caballero de la guirnalda",
    "Caballero del Dragón Imperial": "caballero del dragón imperial",
    "Caballero del Dragón": "caballero del dragón",
    "Jefe de Guerra": "jefe de guerra",
    "Jefe Militar": "jefe militar",
    "Protector del Pueblo": "protector del pueblo",
    "Protector de su Pueblo": "protector de su pueblo",
    "Prefecto de Hospitalidad": "prefecto de hospitalidad",
    "Campeón de la Chatarra": "campeón de la chatarra",
    "Campeón de los Cacharros": "campeón de los cacharros",
    "Guardias de Sangre": "guardias de sangre",
    "Espía Anónimo": "espía anónimo",
    "Rey Soberano": "rey soberano",
    "Reina Madre": "reina madre",
    "Reina Kwama": "reina kwama",
    "Cangrejo Emperador": "cangrejo emperador",
    "Centurión Araña": "centurión araña",
    "Centuriones Araña": "centuriones araña",
    "Centurión Esfera": "centurión esfera",
    "Cuartel General": "cuartel general",
    "Señor Esqueleto": "señor esqueleto",
    "Señores Esqueleto": "señores esqueleto",
    "Asesino a Sueldo": "asesino a sueldo",
    "Asesinos a Sueldo": "asesinos a sueldo",
}


def variants(word):
    """Gender and number variants of a Spanish rank noun, as candidates."""
    out = {word}
    if word.endswith(("o", "a")):
        stem = word[:-1]
        out |= {stem + s for s in ("o", "a", "os", "as")}
    elif word.endswith("ón"):
        stem = word[:-2] + "on"
        out |= {stem + s for s in ("es", "a", "as")}
    elif word.endswith(("án", "én", "ín")):
        stem = word[:-2] + {"á": "an", "é": "en", "í": "in"}[word[-2]]
        out |= {stem + s for s in ("es", "a", "as")}
    elif word.endswith("e"):
        out |= {word + "s"}
    elif word.endswith("z"):
        out |= {word[:-1] + "ces"}
    else:
        out |= {word + "es", word + "a", word + "as"}
    out |= set(IRREGULAR.get(word, ()))
    return {w for w in out if w}


def build_words(present, keep=()):
    """The capitalized single-word forms the corpus actually writes."""
    words = set()
    for base in WORDS:
        for v in variants(base):
            cap = v[:1].upper() + v[1:]
            if cap in present and cap not in EXCLUDE and cap not in keep:
                words.add(cap)
    return words


def read_keep(path):
    """Single words of the proper-noun table: proper nouns, never lowered.

    A rank word that names one being rather than an office ("Tribunos", the
    three god-kings) gets a row there, not a branch here.
    """
    keep = set()
    for line in open(path, encoding="utf-8"):
        if line.startswith("#"):
            continue
        row = line.rstrip("\n").split("\t")
        if len(row) >= 2 and row[0] != "word" and " " not in row[0]:
            keep.add(row[0])
    return keep


def read_records(path):
    """`record` rows of the exception table: whole records this pass skips."""
    out = set()
    for line in open(path, encoding="utf-8"):
        row = line.rstrip("\n").split("\t")
        if len(row) >= 2 and row[0] == "record":
            out.add(row[1].lower())
    return out


def convert(text, rx, lower, phrases):
    """-> (new text, [(word, before window, after window)]).

    Like demonyms.convert, except that a match opening a sentence is not
    skipped but written with its first letter kept: a phrase that starts a
    sentence loses the capital of its other words ("Gran maestro Berel Sala").
    A single word there is unchanged and reports nothing.
    """
    spans = demonyms.protected_spans(text, phrases)
    changes = []
    out, last = [], 0
    for m in rx.finditer(text):
        if any(s <= m.start() and m.end() <= e for s, e in spans):
            continue
        if m.start() and text[m.start() - 1] == "%":
            continue                                   # engine placeholder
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


def fix_record(rec, rx, lower, phrases, rows, counts):
    """demonyms.fix_record, over the same fields, with the convert above."""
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
        rec[field] = spell.sub_script_literals(
            rec[field], lambda text: run(text, field))
    return dirty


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
    dirs = [a for a in argv if not a.startswith("-")]
    if not dirs:
        sys.exit(__doc__)

    _, phrases = demonyms.read_proper(proper)
    phrases = sorted(set(phrases) | set(demonyms.PROSE_PHRASES),
                     key=len, reverse=True)
    skip = read_records(except_path)
    for path in skip_paths:
        skip |= demonyms.read_skip(path)

    files = list(demonyms.json_files(dirs))
    loaded = [(p, json.load(open(p, encoding="utf-8"))) for p in files]
    present = demonyms.corpus_words(r for _, data in loaded for r in data)

    lower = {w: w.lower() for w in build_words(present, read_keep(proper))}
    lower.update(PHRASES)
    alt = "|".join(re.escape(w) for w in sorted(lower, key=len, reverse=True))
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
    print(f"ranks: {len(rows)} replacements in {records} records, "
          f"{len(lower)} words and phrases, {skipped} records skipped"
          + ("" if apply else " (dry run)"), file=sys.stderr)
    for w, n in counts.most_common():
        print(f"  {n:5d}  {w}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
