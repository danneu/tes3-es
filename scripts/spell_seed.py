#!/usr/bin/env python3
"""Seed spell-allow.txt with game-world words taken from the English masters.

Usage:
    spell_seed.py <english.json>... > words.txt

Prints every word that occurs in the English text (same fields spell.py
checks), is rejected by both the en_US and es_ES hunspell dictionaries, and
so is a proper noun of the game world (Vivec, Telvanni, Dwemer...). English
words merely left untranslated are accepted by en_US and therefore not
printed. Output is one word per line, most frequent first, with the count
as a comment.
"""

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402
import spell  # noqa: E402


def main(argv):
    counts = collections.Counter()
    for rec in align.load_json_files(argv[1:]):
        for _, text in spell.record_texts(rec):
            for tok in spell.tokens(text):
                counts[tok] += 1
    words = sorted(counts)
    bad = spell.ask(words, "en_US", strict=True) & spell.ask(
        words, "es_ES", strict=True)
    for w in sorted(bad, key=lambda w: (-counts[w], w)):
        print(f"{w}\t# {counts[w]}")


if __name__ == "__main__":
    main(sys.argv)
