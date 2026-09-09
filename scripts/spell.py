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
`kind` is "accent" when a suggestion differs only by accents (almost always
a real error), "near" when a suggestion is one edit away, else "".
`examples` lists up to three type:id locations.

<allow.txt> lists accepted words one per line (`# reason` after the word),
matched case-insensitively but accent-sensitively. `--skip` names a file of
`Type:id` records to leave unchecked (spell-nofix.txt). Skipped without checking: tokens
with no lowercase letter (acronyms, roman numerals), `%Placeholders`, HTML
tags, and anything with a digit.

Needs `hunspell` on PATH with the es_ES dictionary reachable (DICPATH), as
provided by `nix develop`.
"""

import collections
import difflib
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
    text = text.replace("\\r\\n", " ")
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


def hunspell(words: list[str], *, strict: bool = False) -> dict[str, list[str]]:
    """Return {word: suggestions or None} for words hunspell rejects."""
    inp = "".join("^" + w + "\n" for w in words)
    p = subprocess.run(["hunspell", "-d", "es_ES", "-a", "-i", "UTF-8"],
                       input=inp, capture_output=True, text=True, check=True)
    bad: dict[str, list[str]] = {}
    # One group of status lines per input line, groups separated by blanks.
    # A token containing an apostrophe may yield several status lines.
    groups = p.stdout.split("\n\n")
    groups[0] = groups[0].split("\n", 1)[1] if "\n" in groups[0] else ""  # banner
    if strict:
        responses: list[str] = groups[:]
        while responses and not responses[-1].strip():
            responses.pop()
        if not p.stdout.startswith('@(#)') or len(responses) != len(words):
            raise ValueError('invalid hunspell response: missing banner or word groups')
        for group in responses:
            lines: list[str] = group.splitlines()
            if not lines or any(re.fullmatch(r'\*|[+-] \S+|# \S+ \d+|& \S+ \d+ \d+: .+', line)
                                is None for line in lines):
                raise ValueError('invalid hunspell response status')
    for w, group in zip(words, groups):
        for line in group.split("\n"):
            if line and line[0] in "&#":
                sugg = line.split(": ", 1)[1].split(", ") if ": " in line else []
                bad.setdefault(w, []).extend(sugg)
    return bad


def kind(word, suggestions):
    for s in suggestions:
        if s.lower() != word.lower() and strip_accents(s).lower() == strip_accents(word).lower():
            return "accent"
    for s in suggestions:
        if difflib.SequenceMatcher(None, s.lower(), word.lower()).ratio() >= 0.85:
            return "near"
    return ""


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
