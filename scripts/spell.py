#!/usr/bin/env python3
"""Spellcheck the Spanish text in src/ with hunspell (es_ES).

Usage:
    spell.py <report.tsv> <allow.txt> <src_dir>... [--skip <ids.txt>]

Checks every translatable field align.py knows about, plus Cell names,
Topic/Greeting/Persuasion dialogue ids (the topic name shown to the player),
and the player-visible string literals of scripts and dialogue result scripts
(MessageBox/Choice arguments and Say subtitles).

Output is one TSV row per unknown word, most frequent first:
    word, count, kind, suggestions, examples
`kind` is "accent" when the word differs from a word the dictionary knows
only in its accents (almost always a real error), else "". `suggestions`
then holds those accepted forms. `examples` lists up to three type:id locations.

Words are checked with `hunspell -l`, which only lists what it rejects.
The `-a` protocol also returns correction suggestions, and generating those
is an ngram search over the whole dictionary run once per *rejected* word:
measured over the 8457 words of spell-allow.txt, `-a` 111.8s against `-l`
0.48s for identical verdicts. The cost lands exactly mid-pass, when the
unknown list is long and the check is run repeatedly. Suggestions beyond the
accent case bought little -- the report is read by someone who can spell --
so this asks the dictionary the one question it answers cheaply.

<allow.txt> lists accepted words one per line (`# reason` after the word),
matched case-insensitively but accent-sensitively. `--skip` names a file of
`Type:id` records to leave unchecked (spell-nofix.txt). Skipped without checking: tokens
with no lowercase letter (acronyms, roman numerals), `%Placeholders`, HTML
tags, and anything with a digit.

Needs `hunspell` on PATH with the es_ES dictionary reachable (DICPATH), as
provided by `nix develop`.
"""

import collections
import itertools
import json
import os
import re
import subprocess
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align  # noqa: E402

TAG_RE = re.compile(r"<[^>]*>")
PLACEHOLDER_RE = re.compile(r"%\w+")
# Player-visible string literals in scripts: MessageBox, Choice and Say
# lines, each optionally called on a target ("Player->Say ...").
SCRIPT_LINE_RE = re.compile(
    r'^[ \t]*(?:(?:"[^"\n]*"|\w+)[ \t]*->[ \t]*)?(?:MessageBox|Choice|Say)\b[^\n]*',
    re.I | re.M)
# The head of a Say line, up to and including the call name: `Say` takes
# `"sound file" "subtitle"`, so its FIRST string is a path, not text.
SAY_HEAD_RE = re.compile(
    r'^[ \t]*(?:(?:"[^"\n]*"|\w+)[ \t]*->[ \t]*)?Say\b', re.I)
STRING_RE = re.compile(r'"([^"]*)"')
TOKEN_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
APOSTROPHE_RE = re.compile(r"['’]")
TOPIC_TYPES = {"Topic", "Greeting", "Persuasion"}
SKIP_IDS = set()  # filled from allow.txt lines starting with "id:"


def fold(s):
    return unicodedata.normalize("NFC", s.lower())


def strip_accents(s):
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def line_literals(line):
    """The player-visible string literals of one script line, in order.

    On a Say line the first string is the sound file it plays and only the
    second is the subtitle shown to the player, so the path is dropped. The
    optional `Target->` prefix may itself be a quoted id, so the strings are
    read from after the call name.
    """
    m = SAY_HEAD_RE.match(line)
    if m:
        return STRING_RE.findall(line[m.end():])[1:]
    return STRING_RE.findall(line)


def script_literals(text):
    """The player-visible string literals of a script, in order."""
    out = []
    for line in SCRIPT_LINE_RE.findall(text):
        out.extend(line_literals(line))
    return out


def sub_script_literals(text, fn):
    """Rewrite every player-visible string literal of a script through `fn`."""
    def one_line(match):
        line = match.group(0)
        m = SAY_HEAD_RE.match(line)
        head, rest = (line[:m.end()], line[m.end():]) if m else ("", line)
        if m:
            path = STRING_RE.search(rest)  # the sound file stays as it is
            if path:
                head, rest = head + rest[:path.end()], rest[path.end():]
        return head + STRING_RE.sub(
            lambda s: '"' + fn(s.group(1)) + '"', rest)

    return SCRIPT_LINE_RE.sub(one_line, text)


def record_texts(rec):
    """Yield (field, text) for everything a player can read in this record."""
    t = rec.get("type")
    if "DELETED" in str(rec.get("flags", "")):
        return
    yield from align.texts(rec)
    if t == "Cell" and rec.get("name"):
        yield "name", rec["name"]
    elif t == "Dialogue" and rec.get("dialogue_type") in TOPIC_TYPES:
        yield "id", rec["id"]
    for field in ("script_text", "text") if t in ("DialogueInfo", "Script") else ():
        v = rec.get(field)
        if isinstance(v, str) and (t == "Script" or field == "script_text"):
            for m in script_literals(v):
                yield f"{field}:script", m


def location(rec):
    t = rec.get("type")
    rid = rec.get("id") or rec.get("effect_id") or rec.get("skill_id") or rec.get("name")
    return f"{t}:{rid}"


def tokens(text):
    text = TAG_RE.sub(" ", text)
    text = PLACEHOLDER_RE.sub(" ", text)
    # Escaped line breaks as tes3conv writes them: `\r\n` in book text, a bare
    # `\n` inside script MessageBox literals. Left in, the escape's letter
    # glues onto the next word ("nAhora").
    text = text.replace("\\r\\n", " ").replace("\\n", " ")
    for tok in TOKEN_RE.findall(text):
        if not any(c.islower() for c in tok):
            continue
        yield tok


def parse_allow(text: str) -> tuple[set[str], set[str]]:
    """Parse allowance bytes already captured by a caller's snapshot."""
    words: set[str] = set()
    ids: set[str] = set()
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("id:"):
            ids.add(line[3:].strip().lower())
        else:
            words.add(fold(line))
    return words, ids


def read_allow(path: str) -> tuple[set[str], set[str]]:
    if not os.path.exists(path):
        return set(), set()
    with open(path, encoding="utf-8") as f:
        return parse_allow(f.read())


# A word the dictionary must reject and one it must accept, sent with every
# batch. `-l` prints only the words it rejects, so a run that dies after
# printing nothing is indistinguishable from "everything is spelled fine" --
# which would report 0 unknown words and pass the gate. The pair turns that
# silence into an error. Neither is a word `tokens` can yield from src/.
CANARY_BAD = "zzqxwvj"
CANARY_GOOD = {"es_ES": "hola", "en_US": "hello"}
# Whether a dictionary counts an apostrophe as a word character is declared
# per dictionary (en_US does, es_ES does not), and it decides how `-l` reads
# back: en_US judges "Aren't" whole and stays silent when it accepts it,
# while es_ES only ever judges the fragments "Aren" and "t". Applying the
# fragment rule to en_US made it reject contractions it in fact knows, on the
# strength of a fragment some other word in the batch had put in the reply.
# This word answers the question in the same round trip: it comes back whole
# from a dictionary that keeps such words together, and in pieces from one
# that splits them.
CANARY_APOSTROPHE = "zzq'xwvj"

# Accents this dictionary distinguishes, for rebuilding the accented form of
# a word whose accents were dropped.
ACCENTS = {"a": "a\u00e1", "e": "e\u00e9", "i": "i\u00ed", "o": "o\u00f3",
           "u": "u\u00fa\u00fc", "n": "n\u00f1"}
# Guard the 2**n variant explosion: past this many accentable letters a word
# is long enough that a dropped accent is not the likely explanation.
MAX_ACCENTABLE = 8


def ask(words: list[str], dictionary: str = "es_ES", *,
        strict: bool = False) -> set[str]:
    """Return the subset of `words` that `dictionary` rejects, via `hunspell -l`."""
    if not words:
        return set()
    good = CANARY_GOOD[dictionary]
    probe = [CANARY_BAD, good, CANARY_APOSTROPHE, *words]
    p = subprocess.run(["hunspell", "-d", dictionary, "-l", "-i", "UTF-8"],
                       input="\n".join(probe) + "\n",
                       capture_output=True, text=True, check=True)
    out = {line.strip() for line in p.stdout.splitlines() if line.strip()}
    if strict and (CANARY_BAD not in out or good in out):
        raise ValueError("invalid hunspell response: the canary words came back "
                         f"wrong (rejected: {sorted(out & {CANARY_BAD, good})})")
    if CANARY_APOSTROPHE in out:  # judged whole, so the reply names the word
        return {w for w in words if w in out}
    return {w for w in words                      # judged in pieces
            if w in out or any(part in out for part in APOSTROPHE_RE.split(w))}


def accent_variants(word: str) -> list[str]:
    """Every way `word` could be accented differently, itself excluded.

    Built from the accent-stripped form, so this relates a word to a
    dictionary one whose accents it dropped ("corazon"), carries where the
    dictionary has none ("rehuyen" for "rehúyen"), or simply puts elsewhere.
    """
    base = strip_accents(word.lower())
    slots = [ACCENTS.get(c, c) for c in base]
    if sum(len(s) > 1 for s in slots) > MAX_ACCENTABLE:
        return []
    return [v for v in map("".join, itertools.product(*slots)) if v != word.lower()]


def hunspell(words: list[str], *, strict: bool = False) -> dict[str, list[str]]:
    """Return {word: accented forms} for the words hunspell rejects.

    The value is empty unless the word is a known word with its accents
    dropped, which `kind` reads back as "accent". Asking the dictionary which
    accented form it accepts is cheaper and more exact than inferring one
    from a suggestion list.
    """
    bad = ask(words, strict=strict)
    variants: dict[str, list[str]] = {w: accent_variants(w) for w in sorted(bad)}
    rejected = ask(sorted({v for vs in variants.values() for v in vs}), strict=strict)
    return {w: [v for v in variants[w] if v not in rejected] for w in sorted(bad)}


def kind(word: str, suggestions: list[str]) -> str:
    return "accent" if suggestions else ""


def main(argv):
    if len(argv) < 4:
        sys.exit(__doc__)
    skip_files = []
    while "--skip" in argv:
        i = argv.index("--skip")
        skip_files.append(argv[i + 1])
        del argv[i:i + 2]
    report, allow_path, src_dirs = argv[1], argv[2], argv[3:]
    allow, skip_ids = read_allow(allow_path)
    for path in skip_files:
        with open(path, encoding="utf-8") as f:
            skip_ids |= {line.split("#", 1)[0].strip().lower() for line in f} - {""}

    counts = collections.Counter()
    examples = collections.defaultdict(list)
    for rec in align.load_src_dirs(src_dirs):
        loc = location(rec)
        if loc.lower() in skip_ids:
            continue
        for _, text in record_texts(rec):
            for tok in tokens(text):
                if fold(tok) in allow:
                    continue
                counts[tok] += 1
                if len(examples[tok]) < 3 and loc not in examples[tok]:
                    examples[tok].append(loc)

    words = sorted(counts)
    bad = hunspell(words)
    rows = []
    for w, sugg in bad.items():
        rows.append((counts[w], w, kind(w, sugg), sugg))
    rows.sort(key=lambda r: (-r[0], r[1]))
    with open(report, "w", encoding="utf-8") as f:
        f.write("word\tcount\tkind\tsuggestions\texamples\n")
        for n, w, k, sugg in rows:
            f.write("\t".join([w, str(n), k, ", ".join(sugg[:5]), "; ".join(examples[w])]) + "\n")
    total = sum(n for n, *_ in rows)
    print(f"spell: {len(rows)} unknown words, {total} occurrences, "
          f"{sum(1 for r in rows if r[2] == 'accent')} accent-only -> {report}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
