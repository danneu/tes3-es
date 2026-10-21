#!/usr/bin/env python3
"""Item-kind check over the aligned English/Spanish table from align.py.

Usage:
    typecheck.py <aligned.tsv>

Reports `name` fields whose English contains an item-kind keyword in head
noun position (the last word, or the last word before " of ") while the
Spanish contains none of the Spanish words that kind is rendered with. It
catches an English Ring that came out as a Túnica, not a term variant: every
rendering the upstream uses legitimately for a kind is listed in KINDS, so
Cofre / Baúl / Arcón all pass (choosing between them is a glossary matter,
see DECISIONS 10).

Output is TSV: type, id, en, es, expected.
"""

import re
import sys
import unicodedata
from collections.abc import Iterator
from os import PathLike

from tools.tree.aligned import AlignedRow, read_aligned as aligned_rows


def fold(s):
    """Lowercase and strip accents, for matching only."""
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


# English kind keywords -> the Spanish words that render them. Every form
# listed is one the upstream already uses for that kind, including the
# abbreviations a name falls back on when it would pass its length limit
# (DECISIONS 377; "Perg." for Pergamino, "Guant." for Guantelete).
# Forms are matched as whole words, so "perg" matches "Perg." but not
# "Pergamino"; both are listed where both occur.
KINDS = [
    # armor and clothing
    ("ring",                "anillo sortija"),
    ("amulet",              "amuleto colgante"),
    ("belt",                "cinturon cinto faja"),
    ("helm helmet",         "yelmo casco"),
    ("robe robes",          "tunica toga"),
    ("shield",              "escudo broquel rodela"),
    ("boot boots",          "bota botas botines"),
    ("gauntlet gauntlets",  "guantelete guanteletes guant guante guantes"),
    ("glove gloves",        "guante guantes guant"),
    ("cuirass",             "coraza peto"),
    ("greaves",             "grebas canillera canilleras quijotes"),
    ("pauldron",            "hombrera hombr"),
    ("bracer bracers",      "brazal brazales munequera esposa"),
    ("shirt",               "camisa"),
    ("pants",               "pantalones pantalon calzas"),
    ("skirt",               "falda"),
    ("shoes",               "zapatos"),
    # weapons
    ("dagger",              "daga punal"),
    ("sword",               "espada mandoble sable"),
    ("axe",                 "hacha pico segur"),
    ("mace",                "maza mazo"),
    ("bow",                 "arco"),
    ("spear",               "lanza"),
    ("staff",               "baston baculo vara cayado"),
    # consumables and misc
    ("potion",              "pocion pocima elixir brebaje"),
    ("scroll",              "pergamino pergam perg per rollo"),
    ("key",                 "llave"),
    ("book",                "libro tomo volumen"),
    # containers
    ("chest",               "cofre baul arcon comoda"),
    ("crate",               "caja cajon arcon"),
    ("barrel",              "barril tonel"),
    ("sack",                "saco bolsa talega"),
    ("urn",                 "urna"),
]

# Kinds that only ever describe a container, so a body part of the same name
# ("Chest of Fire" is a cuirass) is not one of them.
CONTAINER_KINDS = {"chest", "crate", "barrel", "sack", "urn"}
WEARABLE_TYPES = {"Armor", "Clothing"}

# Alchemy names graded by quality drop "Poción" for a whole family when its
# longest member would pass the name limit with it (DECISIONS 225, 377:
# "Bargain Fortify Intelligence" is "Fortalecer inteligencia asequible", and
# "Poción de" would take it to 43).
GRADES = re.compile(r"^(bargain|cheap|standard|quality|exclusive|fresh)\b")

# Records where the English name itself is wrong, so the Spanish rightly
# names another kind. Each carries a "_note" in its plugin saying so.
EXEMPT = {
    # A skirt mesh that vanilla named "Expensive Shirt"; "Falda Cara" is
    # right and matches expensive_skirt_01/02/04.
    ("Clothing", "expensive_skirt_03"),
    # "Hair Shirt of Saint Aralor" is a cilicio, the Spanish word for the
    # penitential garment (DECISIONS 156); "camisa" would be a calque.
    ("Clothing", "expensive_shirt_hair"),
    # No-h's Picture Book of Wood is "Álbum de maderas de No-h": a picture
    # book is an álbum, not a libro (DECISIONS 157).
    ("Book", "bk_briefhistoryofwood"),
    ("Book", "bk_briefhistoryofwood_01"),
}


def head_words(en):
    """The last word of the English name, and of the part before " of "."""
    f = fold(en)
    heads = []
    for part in (re.split(r"(?<![\w])of(?![\w])", f)[0], f):
        words = re.findall(r"[\w']+", part)
        if words:
            heads.append(words[-1])
    return heads


def read_aligned(path: str | PathLike[str]) -> Iterator[AlignedRow]:
    return aligned_rows(path, core_only=True)


def exempt(kind, row):
    if (row["type"], row["id"]) in EXEMPT:
        return True
    if kind in CONTAINER_KINDS and row["type"] in WEARABLE_TYPES:
        return True
    if kind == "potion" and row["type"] == "Alchemy":
        return bool(GRADES.match(fold(row["en"])))
    return False


def main(argv: list[str]) -> None:
    if len(argv) != 2:
        sys.exit(__doc__)
    kinds = []
    for keywords, spellings in KINDS:
        for kw in keywords.split():
            kinds.append((kw, spellings.split(),
                          [re.compile(r"(?<![\w])" + f + r"(?![\w])")
                           for f in spellings.split()]))
    n = 0
    for row in read_aligned(argv[1]):
        if row["field"] != "name" or not row["es"].strip():
            continue
        heads = head_words(row["en"])
        es = fold(row["es"])
        for kw, forms, res in kinds:
            if kw not in heads or exempt(kw, row):
                continue
            if not any(p.search(es) for p in res):
                print("\t".join([row["type"], row["id"], row["en"], row["es"],
                                 "/".join(forms), row["topic"], row["layer"],
                                 row["scope"], ",".join(row["es_sources"])]))
                n += 1
                break
    print(f"typecheck: {n} kind mismatches", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
