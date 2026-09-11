#!/usr/bin/env python3
"""Convert GameSetting string values from upstream Title Case to sentence case.

DECISIONS 184. Pass 4 (`scripts/sentence_case.py`) converted `name` fields but
never walked GameSetting `value.data`, so the interface labels upstream wrote
in English Title Case survived ("Clase de Armadura", "Correr Siempre",
"Sensibilidad del Raton"). Standard Spanish capitalizes only the first word of
a sentence and proper nouns.

Usage:
    gmst_case.py [options] <src_dir>...

    --apply             write the files; without it nothing is written
    --proper <tsv>      proper-noun table   (default scratch/20260904-proper-nouns.tsv)
    --exceptions <tsv>  exception table     (default scratch/20260904-case-exceptions.tsv)
    --terms <directory> also case the current Spanish forms in the term store
    --limit <n>         stop after n changed strings (for sampling)

Output is a TSV on stdout, one row per string the pass would change:

    GameSetting <TAB> id <TAB> value.data <TAB> before <TAB> after <TAB> flags

with `\\r` and `\\n` escaped in `before`/`after` so a row stays one line.
`flags` is empty for an ordinary conversion and `unknown:<word>` when a word
being lowercased is never written in lower case anywhere in the corpus prose --
the sign of a proper noun the table does not know about. A summary goes to
stderr.

Unlike a name, a GameSetting value is often a whole message of several
sentences, so the string is split into sentence-like segments first and the
first word of each segment is protected, as well as everything
`sentence_case.convert` protects: the proper-noun and exception tables,
ALL-CAPS tokens, tokens with an internal capital, and any word that is not
capitalized to begin with. Printf tokens (`%s`, `%d`, `%.0f`) carry lower-case
letters only, so they pass through untouched.

Files are rewritten in split.py's format (indent=2, ensure_ascii=False,
trailing newline), so an untouched record produces no diff.
"""

from __future__ import annotations

import collections
import json
import os
import re
import sys
from typing import Any, Iterable, Iterator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sentence_case import (  # noqa: E402
    DEF_EXCEPT,
    DEF_PROPER,
    HERE,
    SMALL,
    WORD,
    convert,
    protected_spans,
    json_files,
    load_records,
    prose_lowercase_words,
    read_exceptions,
    read_proper,
    read_tsv,
)


def read_setting_keeps(path: str) -> list[re.Pattern[str]]:
    """The `gmst` rows of the exception table: regexes over GameSetting ids."""
    return [re.compile(row[1]) for row in read_tsv(path)
            if len(row) >= 3 and row[0] == "gmst" and row[2] == "keep"]

# A segment boundary: sentence-ending punctuation followed by whitespace or
# the end of the string, or a line break, plus the blanks after it. Splitting
# here and converting each segment on its own protects the first word of every
# sentence, not just of the whole string. Requiring the whitespace keeps
# "Warnings.txt" and "%.0f" in one piece.
SEGMENT = re.compile(r"([.!?:]+(?=\s|$)[ \t]*|[\r\n]+[ \t]*)")

# Spanish abbreviations whose period does not end a sentence. The upstream
# writes control labels short ("Rueda Ab. Raton", "Re. Pag."), and without
# this the word after the period would be read as a sentence start and keep
# its capital. Matched case-insensitively on the word before the period.
ABBREVIATIONS = {"ab", "ar", "av", "bloq", "ed", "etc", "ej", "núm", "num",
                 "pág", "pag", "sr", "sra", "srta"}

ABBREVIATED = re.compile(r"(?<![^\W\d_])([^\W\d_]{1,4})\.$", re.UNICODE)


def segments(value: str) -> list[str]:
    """Split into alternating text/separator pieces (text at even indices).

    A boundary whose text piece ends in a known abbreviation is glued back
    onto that piece, so it never starts a new "sentence".
    """
    pieces = SEGMENT.split(value)
    merged: list[str] = [pieces[0]] if pieces else []
    for i in range(1, len(pieces), 2):
        separator, following = pieces[i], pieces[i + 1] if i + 1 < len(pieces) else ""
        match = ABBREVIATED.search(merged[-1] + separator.rstrip())
        if match and match.group(1).lower() in ABBREVIATIONS:
            merged[-1] += separator + following
        else:
            merged.extend([separator, following])
    return merged


def lower_small_words(segment: str, phrases: list[str]) -> tuple[str, list[str]]:
    """Lowercase a capitalized article or preposition inside a sentence.

    `sentence_case.convert` treats the SMALL words as already-lowercase and
    leaves them alone, which is right for a name that never capitalizes them.
    The upstream interface strings do ("Se Lanza Una Vez", "Caminar Sobre el
    Agua"), so this pass lowercases them too -- except as the first word of
    the sentence or inside a protected phrase.
    """
    spans = protected_spans(segment, phrases)
    out: list[str] = []
    changed: list[str] = []
    last, first = 0, True
    for m in WORD.finditer(segment):
        out.append(segment[last:m.start()])
        last = m.end()
        w = m.group(0)
        lower = (not first and w[:1].isupper() and w.lower() in SMALL
                 and not w.isupper()
                 and not any(c.isupper() for c in w[1:])
                 and not any(s <= m.start() and m.end() <= e for s, e in spans))
        first = False
        if lower:
            out.append(w.lower())
            changed.append(w)
        else:
            out.append(w)
    out.append(segment[last:])
    return "".join(out), changed


def lower_hyphen_parts(segment: str, words: set[str],
                       phrases: list[str]) -> tuple[str, list[str]]:
    """Case a hyphenated compound part by part ("Auto-Guardar" -> "Auto-guardar").

    `sentence_case.convert` reads a token with an internal capital as a name
    it must not touch ("BlueDev", "N'Gasta"). In an interface label the
    internal capital is usually just the upstream's Title Case reaching across
    a hyphen, so the parts after the first are lowercased -- unless the whole
    token or the part itself is in the proper-noun table, or the token sits
    inside a protected phrase.
    """
    spans = protected_spans(segment, phrases)
    out: list[str] = []
    changed: list[str] = []
    last = 0
    for m in WORD.finditer(segment):
        token = m.group(0)
        if "-" not in token or token in words \
                or any(s <= m.start() and m.end() <= e for s, e in spans):
            continue
        parts = token.split("-")
        new = [parts[0]]
        hit: list[str] = []
        for part in parts[1:]:
            if part[:1].isupper() and part not in words and not part.isupper() \
                    and not any(c.isupper() for c in part[1:]):
                new.append(part.lower())
                hit.append(part)
            else:
                new.append(part)
        if hit:
            changed.extend(hit)
            out.append(segment[last:m.start()])
            out.append("-".join(new))
            last = m.end()
    out.append(segment[last:])
    return "".join(out), changed


def convert_value(value: str, words: set[str], demonyms: set[str],
                  phrases: list[str]) -> tuple[str, list[str]]:
    """-> (new value, [words lowercased]), first word of each sentence kept."""
    pieces = segments(value)
    changed: list[str] = []
    for i in range(0, len(pieces), 2):
        after, hit = convert(pieces[i], words, demonyms, phrases, False)
        after, small = lower_small_words(after, phrases)
        after, hyphen = lower_hyphen_parts(after, words, phrases)
        pieces[i] = after
        changed.extend(hit + small + hyphen)
    return "".join(pieces), changed


def escape(value: str) -> str:
    """One TSV cell: no raw newlines, tabs or carriage returns."""
    return value.replace("\\", "\\\\").replace("\r", "\\r") \
                .replace("\n", "\\n").replace("\t", "\\t")


def string_settings(data: Iterable[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    """The GameSetting records of one file whose value is a string."""
    for rec in data:
        if rec.get("type") != "GameSetting":
            continue
        value = rec.get("value")
        if not isinstance(value, dict) or value.get("type") != "String":
            continue
        if isinstance(value.get("data"), str):
            yield rec


def main(argv: list[str]) -> None:
    args = list(argv[1:])
    apply = "--apply" in args
    args = [a for a in args if a != "--apply"]

    def opt(flag: str, default: str | None = None) -> str | None:
        if flag in args:
            i = args.index(flag)
            v = args[i + 1]
            del args[i:i + 2]
            return v
        return default

    proper_path = opt("--proper", DEF_PROPER)
    except_path = opt("--exceptions", DEF_EXCEPT)
    terms_path = opt("--terms")
    limit = int(opt("--limit", "0") or "0")
    src_dirs = [a for a in args if not a.startswith("-")]
    if not src_dirs:
        sys.exit(__doc__)

    words, demonyms, phrases = read_proper(proper_path)
    _, skip_names, skip_res = read_exceptions(except_path)
    skip_ids = read_setting_keeps(except_path)
    from variety import read_skip
    protected_records = read_skip([os.path.join(HERE, "spell-nofix.txt"),
                                   os.path.join(HERE, "variety-keep.txt")])
    if terms_path:
        from term_store import Store
        Store.load(terms_path)

    loaded = list(load_records(list(json_files(src_dirs))))
    prose = prose_lowercase_words(r for _, data in loaded for r in data)

    stats: collections.Counter[str] = collections.Counter()
    unknown_words: collections.Counter[str] = collections.Counter()
    print("type\tid\tfield\tbefore\tafter\tflags")

    for path, data in loaded:
        dirty = False
        for rec in string_settings(data):
            rid = str(rec.get("id", ""))
            if f"GameSetting:{rid}".lower() in protected_records:
                stats["exempt"] += 1
                continue
            if any(r.search(rid) for r in skip_ids):
                stats["exempt"] += 1
                continue
            before = rec["value"]["data"]
            # An untranslated placeholder: upstream leaves the setting's own id
            # as its value. It is not player-facing Spanish, so leave it alone.
            if before == rid:
                stats["exempt"] += 1
                continue
            if before in skip_names or any(r.search(before) for r in skip_res):
                stats["exempt"] += 1
                continue
            after, changed = convert_value(before, words, demonyms, phrases)
            if after == before:
                stats["untouched"] += 1
                continue
            flags = [f"unknown:{w}" for w in changed if w.lower() not in prose]
            for w in changed:
                if w.lower() not in prose:
                    unknown_words[w] += 1
            stats["changed"] += 1
            if flags:
                stats["with unknown word"] += 1
            print("\t".join(["GameSetting", rid, "value.data",
                             escape(before), escape(after), ",".join(flags)]))
            rec["value"]["data"] = after
            dirty = True
            if limit and stats["changed"] >= limit:
                break
        if dirty and apply:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")

    if terms_path:
        from sentence_case import fix_terms
        stats["terms changed"] = fix_terms(
            terms_path, words, demonyms, phrases, False, apply)

    print(f"gmst_case: {stats['changed']} strings changed, "
          f"{stats['untouched']} untouched, {stats['exempt']} exempt, "
          f"{stats['with unknown word']} with a word the table does not know"
          + (f", {stats['terms changed']} terms" if terms_path else "")
          + ("" if apply else " (dry run)"), file=sys.stderr)
    if unknown_words:
        print("gmst_case: unknown words, most frequent first:", file=sys.stderr)
        for w, n in unknown_words.most_common(60):
            print(f"  {n:4d}  {w}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
