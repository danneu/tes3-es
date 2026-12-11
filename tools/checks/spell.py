#!/usr/bin/env python3
"""Spellcheck a layer's Spanish text with hunspell (es_ES).

Usage:
    python3 -m tools.checks.spell <report.tsv> [<src_dir>...] [--layer <id>]
                                  [--allow <words.txt>]... [--skip <ids.txt>]...

The defaults come from the layer (tools/layout.py): its own plugin
directories and ini text, its ancestry's word lists (the list is inherited,
plan/261020-0900/D4), and its own two record lists: the deliberate
misspellings and the records exempt from spellcheck (D10). A record list is
the layer's own because it names the layer's records; a word list is shared
down the ancestry, so it holds words only.

Checks every translatable field align.py knows about, plus
Topic/Greeting/Persuasion dialogue ids (the topic name shown to the player),
and the player-visible string literals of scripts and dialogue result scripts
(MessageBox/Choice arguments and Say subtitles). With the default
sources it also checks the Spanish cell names of the layer's `cell-names`
table, each located as `Cell:<name>` (tools/tree/cell_table.py#texts; a
Cell record's name goes back to English at research/2 roadmap C1,
plan/261112-1915/D3), and the values of the layer's l10n files (`l10n_texts`),
each located as `L10n:<context>:<key>`; DEC-0145's menu forms are words
the dictionary knows, and the English terms the engine keeps ("HUD",
"shader") are rows of the word list. It also checks the Spanish of the
layer's `voice-unscripted` table (`unscripted_texts`), each located as
`Unscripted:<clip path>`, and of its video lines (`video_texts`), each
located as `Video:<video stem>/<line>`.

On a mod layer, a rejected word that the layer's English (its last
build's strings report) holds and that en_US rejects as well is a name or
coinage kept as the mod spells it ("Remyn", "devahr"), not a word of ours,
so it is not reported (`kept_names`, TOOL-0779). A name that is also an
English word ("Mats", "Iron") still needs a word-list row: en_US knowing it
is what catches English left untranslated. Core reads no English: it runs
beside `align`, and its names are word-list rows.

On every layer, a rejected word that is a verb form es_ES knows with one
or two attached pronouns ("Entrégamelo", "vigilarla") passes when its
written accent obeys the stress rules (tools/checks/enclitic.py,
TOOL-0782); with a wrong accent ("duplicate") it is reported as "accent",
its right form the suggestion.

Output is one TSV row per unknown word, most frequent first:
    word, count, kind, suggestions, examples
`kind` is "accent" when the word differs from a word the dictionary knows
only in its accents (almost always a real error), or is a verb with
pronouns whose accent is wrong, else "". `suggestions` then holds those
accepted forms. `examples` lists up to three type:id locations.

Words are checked with `hunspell -l`, which only lists what it rejects.
The `-a` protocol also returns correction suggestions, and generating those
is an ngram search over the whole dictionary run once per *rejected* word:
measured over the 8457 words of the core word list, `-a` 111.8s against `-l`
0.48s for identical verdicts. The cost lands exactly mid-pass, when the
unknown list is long and the check is run repeatedly. Suggestions beyond the
accent case bought little -- the report is read by someone who can spell --
so this asks the dictionary the one question it answers cheaply.

A word list (`--allow`) holds accepted words one per line (`# reason` after
the word), matched case-insensitively but accent-sensitively; a record row
(`id:...`, the old form) there is an error. `--skip` names a file of
`Type:id` records to leave unchecked; a player-sex female twin `<id>F` is
listed when its male line is (`tools/tree/align.py#listed_key`). Skipped
without checking: tokens
with no lowercase letter (acronyms, roman numerals), `%Placeholders` and
`^Variables`, HTML tags, and identifiers: a word with a digit or an
underscore in it, taken whole (TOOL-0795).

Needs `hunspell` on PATH with the es_ES dictionary reachable (DICPATH), as
provided by `nix develop`.
"""

import collections
from collections.abc import Callable
import itertools
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata

from tools.checks import enclitic
from tools.layout import Tree
from tools.tree import align  # noqa: E402
from tools.tree import cell_table, markers
# The literal reader lives in tools/tree/literals.py, where the alignment's
# coverage can import it; these names stay importable from here.
from tools.tree.literals import (  # noqa: F401
    SAY_HEAD_RE, SCRIPT_LINE_RE, STRING_RE, line_literals, script_literals,
    sub_script_literals)

TAG_RE = re.compile(r"<[^>]*>")
# A `%Placeholder` of a dialogue line, or a `^Variable` a script's
# MessageBox shows ("Empecemos, ^Name."): the engine's, not words of ours.
PLACEHOLDER_RE = re.compile(r"[%^]\w+")
# An identifier: a run of word characters with a digit or an underscore in
# it ("T_Glob_Bank_All", "TR1709duplicate"). Split there, its parts would
# read as words. The leading `\b` tries each word once: unanchored, a long
# word of letters alone took quadratic time.
IDENTIFIER_RE = re.compile(r"\b\w*[\d_]\w*")
# A web address or a plugin's file name, as a header's description names
# them ("TR_Factions.esp"): a name of a file, not words of ours.
FILE_RE = re.compile(r"https?://\S+|[\w.-]+\.(?:esm|esp|omwaddon|omwscripts|bsa)\b",
                     re.IGNORECASE)
TOKEN_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
APOSTROPHE_RE = re.compile(r"['’]")
TOPIC_TYPES = {"Topic", "Greeting", "Persuasion"}
ACTION_RE = re.compile(r"input\.ACTIONS\.\w+")


def fold(s):
    return unicodedata.normalize("NFC", s.lower())


def strip_accents(s):
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def record_texts(rec):
    """Yield (field, text) for everything a player can read in this record.

    Not a Cell's name: the Spanish cell names come from the cell-names
    table (tools/tree/cell_table.py#texts, plan/261112-1915/D3)."""
    t = rec.get("type")
    if "DELETED" in str(rec.get("flags", "")):
        return
    kind = (rec.get("data") or {}).get("dialogue_type")
    for field, text in align.texts(rec):
        # A dialogue line reads as the game shows it (markers.py#shown_as):
        # an explicit link `@form#` as its form where the engine parses
        # hypertext, its marks where it does not (a quest name, a Voice
        # subtitle); the checks read what the player reads.
        yield field, (markers.shown_as(text, kind, rec.get("quest_state"))
                      if t == "DialogueInfo" else text)
    if t == "Dialogue" and rec.get("dialogue_type") in TOPIC_TYPES:
        yield "id", rec["id"]
    for field in ("script_text", "text") if t in ("DialogueInfo", "Script") else ():
        v = rec.get(field)
        if isinstance(v, str) and (t == "Script" or field == "script_text"):
            for m in script_literals(v):
                yield f"{field}:script", m


def unscripted_texts(table: Path) -> list[tuple[str, str]]:
    """(location, Spanish) for every row of a `voice-unscripted` table
    (tools/voice/unscripted.py): words a take speaks, though no record
    holds them."""
    from tools.voice import unscripted
    return [(f"Unscripted:{row.path}", row.spanish) for row in unscripted.read(table)]


def video_texts(part: Path) -> list[tuple[str, str]]:
    """(location, Spanish) for every line of core's video table
    (tools/video/table.py): words a video's Spanish voice speaks."""
    from tools.video import table
    return [(f"Video:{line.stem}/{line.line}", line.spanish) for line in table.read_lines(part)]


def l10n_texts(directory: str) -> list[tuple[str, str]]:
    """(location, readable text) for every value of a layer's l10n files
    (`tools/checks/l10n_check.py#shown_text`): an ICU argument name or
    plural key is not a word. An `input.ACTIONS.<Name>` reference stays
    verbatim (DEC-0147), so it is blanked too."""
    from tools.checks import l10n_check
    return [(f"L10n:{context}:{key}", ACTION_RE.sub(" ", l10n_check.shown_text(value)))
            for context, key, value in l10n_check.values(directory)]


def location(rec):
    t = rec.get("type")
    rid = rec.get("id") or rec.get("effect_id") or rec.get("skill_id") or rec.get("name")
    return f"{t}:{rid}"


def tokens(text):
    text = TAG_RE.sub(" ", text)
    # Escaped line breaks as tes3conv writes them: `\r\n` in book text, a bare
    # `\n` inside script MessageBox literals. Left in, the escape's letter
    # glues onto the next word ("nAhora"). They are not unescaped in align:
    # other tools read those fields, and spelling needs only a word boundary.
    text = text.replace("\\r\\n", " ").replace("\\n", " ")
    # A web address before placeholders: "%20" in its path would read as one.
    text = FILE_RE.sub(" ", text)
    text = PLACEHOLDER_RE.sub(" ", text)
    text = IDENTIFIER_RE.sub(" ", text)
    for tok in TOKEN_RE.findall(text):
        if not any(c.islower() for c in tok):
            continue
        yield tok


def parse_allow(text: str) -> set[str]:
    """The folded words of a word list, from bytes a caller already holds.

    A record row (`id:Type:id`) is refused: a word list is inherited down the
    ancestry, so a record skip there would reach records of other layers
    (plan/261020-0900/D10). Skips go in the layer's own record list."""
    words: set[str] = set()
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("id:"):
            raise ValueError(f"record row in a word list: {line}; "
                             "list the record in the layer's spell-skip list")
        words.add(fold(line))
    return words


def parse_skip(text: str) -> set[str]:
    """The lower-cased `Type:id` keys of a record list."""
    return {line.split("#", 1)[0].strip().lower() for line in text.splitlines()} - {""}


def record_lists(layout: Tree, layer: str) -> list[Path]:
    """The layer's own record lists that exist: misspellings, then skips."""
    return [layout.path(layer, part) for part in ("spell-nofix", "spell-skip")
            if layout.has(layer, part)]


# Words the dictionary must reject and one it must accept, sent with every
# batch: one rejected word first, the accepted one next, another rejected word
# last. `-l` prints only the words it rejects, so a reply that is empty, cut
# short or from a dictionary that did not load would otherwise read as
# "everything is spelled fine" and pass the gate with 0 unknown words. The
# last word coming back proves hunspell read the whole input. None is a word
# `tokens` can yield from the plugins.
CANARY_BAD = "zzqxwvj"
CANARY_END = "qxzzvwj"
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


def ask(words: list[str], dictionary: str = "es_ES") -> set[str]:
    """Return the subset of `words` that `dictionary` rejects, via `hunspell -l`.

    Never `-a`: it builds correction suggestions for every rejected word, an
    n-gram search over the dictionary whose cost grows with the number of
    unknown words. So `hunspell` asks for a word's accented forms directly
    (`accent_variants`) instead of reading them from suggestions. Every call
    sends the canaries and raises ValueError unless they come back right.
    """
    if not words:
        return set()
    good = CANARY_GOOD[dictionary]
    probe = [CANARY_BAD, good, CANARY_APOSTROPHE, *words, CANARY_END]
    p = subprocess.run(["hunspell", "-d", dictionary, "-l", "-i", "UTF-8"],
                       input="\n".join(probe) + "\n",
                       capture_output=True, text=True, check=True)
    out = {line.strip() for line in p.stdout.splitlines() if line.strip()}
    if CANARY_BAD not in out or CANARY_END not in out or good in out:
        raise ValueError("invalid hunspell response: the canary words came back wrong "
                         f"(rejected: {sorted(out & {CANARY_BAD, good, CANARY_END})}; "
                         f"stderr: {p.stderr.strip()!r})")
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


def english_vocabulary(layout: Tree, layer: str) -> set[str] | None:
    """Every word of a mod layer's English, folded, from its last build's
    strings report (tools/mods/generate.py#strings_report), which the
    check waits for, and from the English names of its own cell-names
    table, whose Spanish names the check reads too (TOOL-0795). None when
    the report is missing, so every rejected word stands."""
    from tools.mods import generate
    if not generate.strings_report(layout, layer).is_file():
        return None
    texts = {str(row.get("english") or "") for row in generate.read_strings(layout, layer)}
    if layout.has(layer, cell_table.PART):
        texts.update(row.english for row in cell_table.read(layout.path(layer, cell_table.PART)))
    # One pass over the distinct texts, folding each distinct token once.
    text = "\n".join(texts).replace("\\r\\n", " ").replace("\\n", " ")
    return {fold(tok) for tok in set(TOKEN_RE.findall(text))}


def kept_names(rejected: set[str], vocabulary: Callable[[], set[str] | None]) -> set[str]:
    """The `rejected` words that are names kept as the mod spells them: the
    layer's English holds the word, and en_US rejects it too. An English
    word left in the Spanish ("Guild", "the") is one en_US knows, so it
    still stands; so does a misspelling of ours, which the English lacks.
    `vocabulary` is read only when a word is rejected (TOOL-0779)."""
    if not rejected:
        return set()
    known = vocabulary()
    if known is None:
        return set()
    held = sorted(w for w in rejected if fold(w) in known)
    return ask(held, "en_US") if held else set()


def hunspell(words: list[str],
             keep: Callable[[set[str]], set[str]] = lambda rejected: set()) -> dict[str, list[str]]:
    """Return {word: accented forms} for the words hunspell rejects, less
    the verbs with attached pronouns spelled right (TOOL-0782) and those
    `keep` returns of them.

    The value is empty unless the word is a known word with its accents
    dropped, or a verb with pronouns whose accent is wrong, which `kind`
    reads back as "accent". Asking the dictionary which accented form it
    accepts is cheaper and more exact than inferring one from a suggestion
    list.
    """
    bad = ask(words)
    attached, fixes = enclitic.check(bad, ask)
    bad -= attached
    bad -= keep(bad)
    variants: dict[str, list[str]] = {w: accent_variants(w) for w in sorted(bad)}
    rejected = ask(sorted({v for vs in variants.values() for v in vs}))
    return {w: list(dict.fromkeys([v for v in variants[w] if v not in rejected]
                                  + fixes.get(w, [])))
            for w in sorted(bad)}


def kind(word: str, suggestions: list[str]) -> str:
    return "accent" if suggestions else ""


def main(argv: list[str]) -> None:
    import argparse
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report")
    parser.add_argument("src_dirs", nargs="*")
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--allow", action="append", metavar="FILE",
                        help="accepted words; repeatable (default: the layer's word lists)")
    parser.add_argument("--skip", action="append", metavar="FILE",
                        help="records to leave unchecked; repeatable "
                             "(default: the layer's misspellings and skips)")
    args = parser.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    report = args.report
    src_dirs = args.src_dirs or [str(d) for d in layout.plugin_dirs(layer)] + (
        [str(layout.path(layer, "ini"))] if layout.has(layer, "ini") else [])
    allow_paths = args.allow or [str(p) for p in layout.chain(layer, "spell-allow")]
    skip_files = args.skip if args.skip is not None else [
        str(p) for p in record_lists(layout, layer)]
    allow: set[str] = set()
    skip_ids: set[str] = set()
    for allow_path in allow_paths:
        with open(allow_path, encoding="utf-8") as f:
            allow |= parse_allow(f.read())
    for path in skip_files:
        with open(path, encoding="utf-8") as f:
            skip_ids |= parse_skip(f.read())

    counts = collections.Counter()
    examples = collections.defaultdict(list)
    # A mod layer's own Spanish is its store's owned strings
    # (tools/mods/store.py); a string it takes from core is checked in core.
    if not args.src_dirs and layout.layer(layer).mod is not None:
        from tools.mods import store
        for own in store.own_texts(layout, layer):
            loc = f"{own.location}:{own.field}"
            if align.listed_key(own.location.lower(), skip_ids) is not None:
                continue
            for tok in tokens(own.spanish):
                if fold(tok) in allow:
                    continue
                counts[tok] += 1
                if len(examples[tok]) < 3 and loc not in examples[tok]:
                    examples[tok].append(loc)
    for rec in align.load_src_dirs(src_dirs):
        loc = location(rec)
        if align.listed_key(loc.lower(), skip_ids) is not None:
            continue
        for _, text in record_texts(rec):
            for tok in tokens(text):
                if fold(tok) in allow:
                    continue
                counts[tok] += 1
                if len(examples[tok]) < 3 and loc not in examples[tok]:
                    examples[tok].append(loc)

    # The engine UI strings (DEC-0145), the unscripted clips' and the video
    # lines' Spanish: their readable words, located as `L10n:<context>:<key>`,
    # `Unscripted:<clip path>` and `Video:<video stem>/<line>`, so a skip
    # list can name one.
    extra: list[tuple[str, str]] = []
    if not args.src_dirs:
        extra += cell_table.texts(layer)
    if not args.src_dirs and layout.has(layer, "l10n"):
        extra += l10n_texts(str(layout.path(layer, "l10n")))
    if not args.src_dirs:
        extra += unscripted_texts(layout.place(layer, "voice-unscripted"))
        extra += video_texts(layout.place(layer, "video"))
    for loc, text in extra:
        if align.listed_key(loc.lower(), skip_ids) is not None:
            continue
        for tok in tokens(text):
            if fold(tok) in allow:
                continue
            counts[tok] += 1
            if len(examples[tok]) < 3 and loc not in examples[tok]:
                examples[tok].append(loc)

    words = sorted(counts)
    # A name a mod layer's English holds and en_US rejects is kept as the
    # mod spells it (TOOL-0779). Core's English is the masters, whose names
    # are word-list rows; an explicit source list has no English.
    kept: set[str] = set()

    def vocabulary() -> set[str] | None:
        found = english_vocabulary(layout, layer)
        if found is None:
            print("spell: no English (no build of the layer): "
                  "every rejected word stands", file=sys.stderr)
        return found

    def keep(rejected: set[str]) -> set[str]:
        kept.update(kept_names(rejected, vocabulary))
        return kept

    try:
        mod = not args.src_dirs and layout.layer(layer).mod is not None
        bad = hunspell(words, keep) if mod else hunspell(words)
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(f"spell: hunspell failed, so nothing was checked: {error}", file=sys.stderr)
        sys.exit(2)
    rows = []
    for w, sugg in bad.items():
        rows.append((counts[w], w, kind(w, sugg), sugg))
    rows.sort(key=lambda r: (-r[0], r[1]))
    with open(report, "w", encoding="utf-8") as f:
        f.write("word\tcount\tkind\tsuggestions\texamples\n")
        for n, w, k, sugg in rows:
            f.write("\t".join([w, str(n), k, ", ".join(sugg[:5]), "; ".join(examples[w])]) + "\n")
    total = sum(n for n, *_ in rows)
    print(f"spell: {len(kept)} names kept from the English", file=sys.stderr)
    print(f"spell: {len(rows)} unknown words, {total} occurrences, "
          f"{sum(1 for r in rows if r[2] == 'accent')} accent-only -> {report}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
