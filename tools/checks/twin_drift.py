#!/usr/bin/env python3
"""Count same-speaker twin drift: one NPC saying one English line two ways.

Usage:
    python3 -m tools.checks.twin_drift [<aligned.tsv> <src_dir>...] [--layer <id>]
                  [--out <tsv>] [--out-speakerless <tsv>] [--out-literals <tsv>]
                  [--out-races <tsv>] [--out-formats <tsv>] [--keep <tsv>]
                  [--sex-words <tsv>]

The defaults are the layer's (tools/layout.py): its aligned table, its own
plugin directories, reports in its tmp folder, its `twins-keep` file and its
ancestry's `twins-sex-words` list.

A group is one speaker id and one English text (DialogueInfo `text`, each
run of whitespace read as one space, as vanilla's double spaces after a
period hid drifting copies) whose Spanish twins do not all read the
same. The Spanish compared is the shown text (tools/tree/markers.py#shown):
an explicit link `@forastera#` reads as "forastera", so a Topic twin that
carries one matches a Voice twin, which may carry none. A player who repeats the choice or reloads hears both, and the
conventions rule is that identical English and filters get identical
Spanish. The count is a ratchet metric of the layer's ratchet, held at 0 since
the sweep (DEC-0258). A ratchet at 0 already fails any rise, so the check
runner adds no gate of its own on the count.

The speaker is the DialogueInfo's `speaker_id` in the Spanish plugins (the
last plugin that carries the id wins, as the loader has it). Dialogue lines
of two speaker ids are never grouped: a player does not compare what two
named NPCs say.

A line with no speaker id is counted apart, per Spanish topic id and English
text: a guard, a class or a faction population says it, and a player who
asks the same topic of two of them compares the answers. The topic is the
Spanish id, the name the player sees and the name the report and the keep
file use, not the English one. Those groups are
split by where they are said. A group with a line in a spoken topic
(Topic, Greeting, Persuasion) is a `speakerless` group. A group said only
in Voice topics (Hello, Idle, Attack, Flee, Thief...) is a `voice` group,
and only its short written sounds are excused (`is_bark`). Both counts are
ratcheted at 0 like the speaker groups: the twins rule holds in Voice
topics too (DEC-0455), since the English of a Voice line never varies and
two wordings of it are an accident of separate passes, not flavor.

A third count covers the player-visible literals of scripts (MessageBox
and its buttons, Choice buttons, Say subtitles; tools/tree/literals.py),
in Scripts and in DialogueInfo result scripts. A literal group is one
English literal, whoever says it: a button reads one way across the game.
Each Spanish literal pairs with the English one at its position in the
English record (`literal_pairs`); a line whose id is no English id (a
female twin, a regenerated id) finds its English record through the English
text align gave it. A female twin's literals form their own groups, as its
text does (DEC-0388), with " [PcSex 1]" after "any". Only gender agreement
is excused here; every other wording that must differ, such as the two
DEC-0339 renderings of "Nevermind" or a button that names a slave's sex,
takes a keep row of kind "literal" with "any" (or "any [PcSex 1]") as its
who.

A literal group also holds the records that repeat its English
(`record_pairs`): a journal entry that quotes it, a GameSetting that
holds it, a book that prints it as a line (a play's line past its "ANARA:"
label). The English matches the whole record, one of its lines or one
quoted passage, end punctuation and quote marks aside (`span_key`), and
the record's Spanish must have the literal's Spanish as one of its spans.
A record that does not adds its own wording to the group.

A fourth count covers race frames (`race_groups`, TOOL-0501): lines of
one speaker, or of one Spanish topic with no speaker, whose English differs
only by a race name in one place ("Strange customs, strange ways, Nord"
against "..., High Elf"). Their Spanish must read the same outside the race
word: each race name, in any gender and number, reads as "<raza>"
(`RaceSlots`), so "guardia rojo" against "alta elfa", and an article that
agrees with it, are no drift, while "modos" against "formas" is. The race
names are the layer's Race records', from the aligned table. A frame said
by one English line alone is the other counts' work. The group's English is
the frame, with "<race>" for the name, and a keep row names it so.

A fifth count covers format twins (`format_groups`, TOOL-0503): lines of
one speaker or topic whose English has the same words in the same order,
differing only in punctuation, case, spaces or apostrophes ("Fire and
Faith?"" against "Fire and Faith"?"), as a mod layer matches its lines to
core's (tools/mods/store.py#words). Their Spanish is compared by its words
too, so a line that follows its English's punctuation is no drift. A group
shows its most common English line, and a keep row names that line.

A sixth count, a mod layer's alone, covers journal texts (`journal_groups`,
TOOL-0733): journal entries and quest names of the layer's own lines whose
English is one text and whose Spanish differs, across journals, since two
journals of one quest share a title and often an entry, and an English
sentence two entries of one journal share after the same sentence, since a
later entry often repeats an earlier one's sentences (TOOL-0891). A keep row of kind "journal" names them with "any"
as who. Core's journals are left out: they
hold such groups that no pass has judged.

A seventh count, a mod layer's alone, covers book texts (`book_groups`,
TOOL-0758): Book records of the layer and its mod ancestors whose English is
one text and whose Spanish differs, a group counting when it holds one of
the layer's books. A keep row of kind "book" names one with "any" as who.

These differences are deliberate and are not counted, following the
audit's classification:

  * barks: in a Voice topic only, an English line of at most 16
    characters and two words with no `%` variable that only writes
    sounds (`is_sound`), such as "Hmph!" or "AAAIIEE.". These are not
    counted: a subtitle writes the sound its own clip makes (DEC-0331).
    A stage direction ("Groan.", "Cough") takes one form per English form
    (DEC-0538(3)), and a word ("Fool!") reads the same in every copy, so
    both count; so does a short answer in a spoken topic ("Very well.").
  * gender agreement: variants that differ only in gendered endings or
    articles (o/a, os/as, el/la, un/una ...), which follow a sex or item
    filter rather than a choice of wording. Only o/a endings are stems, so
    tú against usted ("continúa"/"continúe") still counts. The article
    before %Faction is agreement too, but only between copies whose
    speaker_faction filters name different factions: "del %Faction" for
    the Gremio and "de la %Faction" for the Legión follow each faction's
    gender, while two copies for one faction, or a copy with no faction
    filter, must say the same article. A dropped preposition ("del
    %Faction" against "%Faction") still counts. No table of faction genders is
    kept: the check needs only to know that the copies' factions differ,
    which their filters show, and a table would be one more file to keep
    current.
  * a line split by speaker sex (DEC-0274): a Spanish-only copy that
    align.py pairs with the English of its sibling (match "sex-copy") may
    word the speaker as it must ("sacerdote" / "sacerdotisa" is not an o/a
    ending). When every copy of one variant is such a sex copy and the two
    are filtered to opposite speaker sexes (every copy of one Male, every
    copy of the other Female), the Male text is compared with the Female
    one after the rows of the `twins-sex-words` list (masculine, feminine, note)
    are applied: each row whose masculine word or phrase is in the Male
    text and whose feminine one is in the Female text replaces the first
    with the second, longest rows first, and what is left must differ only
    in gender agreement. So "sacerdote" / "sacerdotisa" agrees by its row,
    and an edit to one half that the other does not follow is reported.
    A row no pair uses is stale. Copies that the English itself filters by
    sex are compared as any twins, as are two copies of one sex.
  * a line split by player sex (DEC-0388): its female twin (match
    "player-sex-copy") is grouped apart, under its speaker or topic with
    " [PcSex 1]" appended, so female twins are compared with each other
    and male lines with male and unsplit ones. That the two halves of one
    pair move together is tools/checks/player_sex.py's gate.
  * a copy left whole against the halves of a split (TOOL-0786): when
    every copy of one variant is split on a sex (by speaker, in a group
    holding a sex copy; by player, a male half with its twin or a twin)
    that no copy of the other is, the whole copy must word that sex for
    either reader, so it is held only to the clauses every half of those
    splits says, a male half's twin among them, or to their shared opening
    and closing words when they share no clause (`holds_shared`).

A group that differs on purpose, where each copy must say something the
other must not (DEC-0258: an item word, a topic id only one plugin
has), is excused by a row of the `twins-keep` file (kind, who, en, variants,
note; kind "speaker" with the speaker id as who, or "topic" with the
Spanish topic id of a speakerless group; en the English line; variants the
Spanish wordings the group was accepted with, sorted and " || "-joined as
the report prints them, a pinned column (tools/tree/keeps.py)). A group
whose wordings differ in any way, a third one drifting in or an accepted
one reworded, is not excused and is judged afresh, and the row goes stale
with it. A row that excuses no group is stale, as in every exception file of the tree
(keeps.py), save a row of `GATE_KINDS`, which only a mod layer's batch dry
run builds (tools/mods/copies.py). A row is keyed by who and English, as the report prints a
group, not by info id: one group can span several ids and topics, and the
copies of a line have ids of their own.

Output (TSV, --out): speaker, en, variants (sorted, " || "-joined), ids;
(--out-speakerless) kind (spoken or voice), topic, en, variants, ids; and
(--out-literals) who, en, variants, ids ("Type:id" records); and
(--out-races) kind (speaker, spoken or voice), who, en, variants, ids.
Summary on stderr, so the check runner can ratchet it:
    twin-drift: N groups, M records, S stale (K kept) -> <out>
    twin-drift speakerless: N spoken groups, M records; V Voice groups,
        W records -> <out>
    twin-drift literals: N groups, M records -> <out>
    twin-drift races: N groups, M records -> <out>
    twin-drift journals: N groups, M records -> <out> (a mod layer's run)
    twin-drift books: N groups, M records -> <out> (a mod layer's run)

K counts the groups a keep row excused; S counts the stale rows of both
the `twins-keep` file and the `twins-sex-words` list. The exit code is 1 when a row of
either is stale, else 0; the group count is the report.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol
from collections.abc import Mapping

from tools.checks import typography  # noqa: E402
from tools.tree import align  # noqa: E402
from tools.tree.fold import engine_fold  # noqa: E402
from tools.tree import keeps  # noqa: E402
from tools.tree import markers  # noqa: E402
from tools.tree.aligned import AlignedRow, read_aligned, said_english  # noqa: E402
from tools.tree.english import load as load_english  # noqa: E402
from tools.tree.literals import script_shown  # noqa: E402

from tools.layout import tree  # noqa: E402
from tools.mods.store import words as store_words  # noqa: E402

# The plugin directories' files, read once by main (align.src_files order):
# one list of records per file, never mutated by the readers below.
Files = list[list[dict[str, Any]]]
KEEP_COLUMNS: tuple[str, ...] = ("kind", "who", "en", "variants", "note")
SEX_WORD_COLUMNS: tuple[str, ...] = ("masculine", "feminine", "note")
KINDS: tuple[str, ...] = ("speaker", "topic", "literal", "journal", "character", "sentence",
                          "filter", "book")
# The kinds only a mod layer's batch gate makes (tools/mods/copies.py,
# TOOL-0735, TOOL-0741): this check never builds them, so it never calls
# their rows stale.
GATE_KINDS: tuple[str, ...] = ("character", "sentence", "filter")
# The `who` of a literal keep row: a literal group spans every speaker.
ANY_SPEAKER = "any"
# Appended to the speaker or topic of a group of female twins, which are
# compared only with each other (DEC-0388); a keep row names it too.
FEMALE_PLAYER = " [PcSex 1]"

GENDER_WORDS = {"el", "la", "lo", "los", "las", "un", "una", "del", "al"}


def fold(text: str) -> str:
    """Casefolded, accent-free words only."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^\w]+", " ", text.casefold()).strip()


# A written sound, one word of it: vowels and h only ("AAAIIEE", "Ahh"); a
# run with no vowel ("Hmm", "Grr", "Shh"); one vowel letter, repeated or
# not, closed by "ph" ("Hmph", "Humph", "Oomph"); a word that opens on its
# one vowel and closes on "gh" ("Ugh", "Ungh", "Arrgh"; "Sigh" and "Cough"
# are words, "Fresh" ends in "sh"); or any word with a letter three times
# running ("Ummm").
SOUND = re.compile(r"[aeiouh]+|[^aeiouy]+|[^aeiou]*(?:([aeiou])\1*)?[^aeiou]*ph"
                   r"|([aeiou])\2*[^aeiou]*gh|\w*(\w)\3\3\w*", re.IGNORECASE)
LETTERS = re.compile(r"[^\W\d_]+")


def is_sound(en: str) -> bool:
    """Whether an English line only writes sounds (`SOUND`), not words or
    a stage direction ("Groan.", "Cough", "Yell.")."""
    words = LETTERS.findall(en)
    return bool(words) and all(SOUND.fullmatch(word) for word in words)


def is_bark(en: str, voice: bool) -> bool:
    """A short written sound of a Voice topic, not counted as drift.

    Its Spanish subtitle writes the sound its own clip makes (DEC-0331), so
    sibling records may differ. A stage direction ("Groan.") is not one: it
    takes one Spanish form per English form (DEC-0538(3)). Nor is a word
    ("Fool!", "Go away."), which reads the same in every copy, and only a
    Voice topic has barks: a short line of a spoken topic ("Very well.")
    is an answer.
    """
    return (voice and len(en) <= 16 and len(en.split()) <= 2 and "%" not in en
            and is_sound(en))


def stem(word: str) -> str:
    """The word without a gendered ending. Only o/a and os/as: stripping -e
    too would make "continúa" and "continúe" (tú and usted) one word. So
    "señores" against "señoras" counts as drift; that pair is rare and is
    accepted, to be read by hand."""
    return re.sub(r"(os|as|o|a)$", "", word)


def gender_only(a: str, b: str) -> bool:
    """Whether two Spanish lines differ only in gendered endings or articles."""
    ta, tb = fold(a).split(), fold(b).split()
    if len(ta) != len(tb) or ta == tb:
        return False
    return all(x == y or stem(x) == stem(y) or {x, y} <= GENDER_WORDS
               for x, y in zip(ta, tb))


# An article before %Faction agrees with the faction the line's filter names
# ("del %Faction" for the Gremio, "de la %Faction" for the Legión), so,
# between copies filtered on different factions, the article, contracted or
# not, is read as one placeholder word.
FACTION_ARTICLE = re.compile(
    r"\b(?:(de|a)\s+(?:la|los|las|el)|(del|al)|el|la|los|las)\s+(?=%faction\b)",
    re.IGNORECASE)


def faction_article(text: str) -> str:
    """The line with the article before %Faction replaced by one word."""
    def one(m: re.Match[str]) -> str:
        prep = m.group(1) or {"del": "de", "al": "a"}.get((m.group(2) or "").lower(), "")
        return f"{prep} ART " if prep else "ART "
    return FACTION_ARTICLE.sub(one, text)


def pinned_article(text: str) -> str:
    """The line with the article before %Faction fused into one word that
    gender_only cannot read as a gendered ending ("la %Faction" -> "FAlaX")."""
    return FACTION_ARTICLE.sub(lambda m: "FA" + re.sub(r"\W+", "", m.group(0)) + "X ", text)


def other_factions(a: set[str], b: set[str]) -> bool:
    """Whether every copy of one variant is filtered on a faction that no
    copy of the other is: only then can their %Faction articles differ."""
    return "" not in a and "" not in b and a.isdisjoint(b)


def same_but_agreement(a: str, b: str, factions_differ: bool = False) -> bool:
    """Whether two lines differ only in gender agreement, counting the
    article before %Faction as agreement when the copies' factions differ."""
    if a == b:
        return True
    if not factions_differ:
        # "el %Faction" against "la %Faction" is not a sex-filter variant.
        return gender_only(pinned_article(a), pinned_article(b))
    a, b = faction_article(a), faction_article(b)
    return a == b or gender_only(a, b)


def opposite_sexes(a: set[str], b: set[str]) -> bool:
    """Whether every copy of one variant is filtered to one speaker sex and
    every copy of the other to the other sex, so they never play for the
    same speaker."""
    return {frozenset(a), frozenset(b)} == {frozenset({"male"}), frozenset({"female"})}


def split_by_sex(a: list[str], b: list[str], sex: dict[str, str],
                 copies: set[str]) -> bool:
    """Whether variants `a` and `b` (their ids) are the two halves of a line
    split by speaker sex (DEC-0274): opposite sexes, and one of them
    made only of Spanish-only sex copies.

    Exempting every opposite-sex pair would be wrong: the English itself
    filters most Voice lines by sex, and those copies must still agree."""
    def all_copies(ids: list[str]) -> bool:
        return all(engine_fold(i) in copies for i in ids)
    return (opposite_sexes({sex.get(engine_fold(i), "any") for i in a},
                           {sex.get(engine_fold(i), "any") for i in b})
            and (all_copies(a) or all_copies(b)))


def word_re(words: str) -> re.Pattern[str]:
    """A folded word or phrase, matched on whole words."""
    return re.compile(r"(?<!\w)" + re.escape(words) + r"(?!\w)")


@dataclass
class SexWords:
    """The rows of the `twins-sex-words` list: a masculine word or phrase of the
    Male half of a split line and the feminine one its Female half says
    instead ("sacerdote" / "sacerdotisa", "soy mi propio armero" / "de las
    labores de armero me encargo yo misma"), and the rows a pair used.

    A twins-keep row per reworded group was rejected: it excuses the group
    while it has two wordings, so an edit to one half would pass. A built-in
    map of Spanish gendered nouns was rejected too: it would hold words no
    line uses, with no stale check."""
    keep: keeps.Keeps
    used: set[keeps.Key] = field(default_factory=set)

    def agree(self, male: str, female: str) -> bool:
        """Whether the Male and Female halves of a split line say the same
        once the rows are applied, but for gender agreement."""
        m, f = fold(pinned_article(male)), fold(pinned_article(female))
        rows = sorted(self.keep.rows.values(), key=lambda r: -len(fold(r.values[0])))
        for row in rows:
            masc, fem = word_re(fold(row.values[0])), fold(row.values[1])
            if masc.search(m) and word_re(fem).search(f):
                m = masc.sub(fem, m)
                self.used.add(row.key)
        return m == f or gender_only(m, f)

    def stale(self) -> list[keeps.Row]:
        return self.keep.stale(self.used)


def no_sex_words() -> SexWords:
    return SexWords(keeps.Keeps("", SEX_WORD_COLUMNS[:-1], (), {}))


# What a race name of a line's English and of its Spanish reads as in a
# race frame (`RaceSlots`).
RACE_EN = "<race>"
RACE_ES = "<raza>"
# Spanish accented letters to their plain ones, one letter for one, so a
# match on the plain text has the same span in the original.
PLAIN = str.maketrans("áéíóúüÁÉÍÓÚÜ", "aeiouuAEIOUU")


def english_race_forms(name: str) -> set[str]:
    """A race name and its plurals: "Nord", "Nords"; "High Elf", "High
    Elves". A form no line says ("Khajiits") matches nothing."""
    forms = {name, name + "s"}
    if name.endswith("f"):
        forms.add(name[:-1] + "ves")
    return forms


def spanish_race_pattern(name: str) -> str:
    """A regex, on plain lower text (`PLAIN`), for a Spanish race name in
    either gender and number: a word in -o or -a takes -o, -a, -os, -as or
    none ("alto elfo", "alta elfa", "khajiit"); one in -e takes -s; any
    other takes -a, -es or -as ("bretón", "bretona", "imperiales")."""
    def word(w: str) -> str:
        if w[-1] in "oa":
            return re.escape(w[:-1]) + "(?:o|a|os|as)?"
        if w[-1] == "e":
            return re.escape(w) + "s?"
        return re.escape(w) + "(?:a|es|as)?"
    return r"\s+".join(word(w) for w in name.translate(PLAIN).lower().split())


class Frame(Protocol):
    """How a pass reads lines as one group: `frame` the English (None for
    a line the pass leaves out), `mask` the Spanish compared."""

    def frame(self, en: str) -> str | None: ...

    def mask(self, es: str) -> str: ...


@dataclass(frozen=True)
class RaceSlots:
    """The race names of a layer, read from its Race records' names in the
    aligned table, so a mod's race or a renamed one needs no list here.

    Lines whose English differs only by a race name in the same place ("...,
    High Elf" against "..., Nord") form one race frame, and their Spanish must
    agree outside the race word (`mask`). The Spanish race word takes the
    player's or the speaker's gender ("guardia rojo", "guardia roja"), so it
    is masked as one word in any gender and number, and the gender agreement
    around it is excused as in any group (`deliberate`). Class and faction
    names were left out: they are common nouns ("Guard", "Trader") that a
    line uses as words, and a frame keyed on them would join lines that
    differ in meaning."""
    english: re.Pattern[str] | None
    spanish: re.Pattern[str] | None

    def frame(self, en: str) -> str | None:
        """The English with each race name read as RACE_EN; None when it has
        none."""
        if self.english is None:
            return None
        out, n = self.english.subn(RACE_EN, en)
        return out if n else None

    def mask(self, es: str) -> str:
        """The Spanish with each race name, in any gender and number, read as
        RACE_ES."""
        if self.spanish is None:
            return es
        found = list(self.spanish.finditer(es.translate(PLAIN)))
        for m in reversed(found):
            es = es[:m.start()] + RACE_ES + es[m.end():]
        return es


def race_slots(rows: list[AlignedRow]) -> RaceSlots:
    """The RaceSlots of the Race names in `rows` (aligned rows)."""
    english: set[str] = set()
    spanish: set[str] = set()
    for row in rows:
        if row["type"] == "Race" and row["field"] == "name" \
                and row["en"].strip() and row["es"].strip():
            english |= english_race_forms(" ".join(row["en"].split()))
            spanish.add(spanish_race_pattern(row["es"]))

    def either(patterns: set[str], flags: int) -> re.Pattern[str] | None:
        if not patterns:
            return None
        # Longest first, so "Dark Elves" wins over a shorter name inside it.
        return re.compile(r"(?<![\w-])(?:" + "|".join(sorted(patterns, key=lambda p: -len(p)))
                          + r")(?![\w-])", flags)
    # The English names are case-sensitive: a race name is capitalized, and
    # "imperial" or "nord" in lower case is no slot.
    return RaceSlots(either({re.escape(f) for f in english}, 0),
                     either(spanish, re.IGNORECASE))


# Where a sentence or clause ends: its closing mark and the space after it.
# A colon or semicolon counts, so a neutral opening that runs into the next
# clause ("Me encargo de la instrucción militar: entreno...") keeps it.
SENTENCE_END = re.compile(r"(?<=[.!?…:;])\s+")
# Where a sentence ends, a colon or semicolon aside.
STOP_END = re.compile(r"(?<=[.!?…])\s+")


@dataclass(frozen=True)
class Splits:
    """The lines split by player sex (DEC-0388), read from the aligned rows:
    each line's Spanish as the player sees it, by lower id; each male half's
    female twin's, by the male half's lower id; and the twins' lower ids.
    `deliberate` reads a copy left whole against the halves of a split
    through them (TOOL-0786)."""
    text: dict[str, str]
    twin_text: dict[str, str]
    twins: frozenset[str]


def read_splits(rows: list[AlignedRow]) -> Splits:
    """The Splits of the DialogueInfo text rows of `rows`."""
    text: dict[str, str] = {}
    twin_text: dict[str, str] = {}
    twins: set[str] = set()
    topics: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        if row["type"] != "DialogueInfo" or row["field"] != "text":
            continue
        es = row["es"].strip()
        es = markers.shown(es) if "@" in es else es
        rid = engine_fold(row["id"])
        topics[rid].add(engine_fold(row.get("topic") or ""))
        text.setdefault(rid, es)
        if row["match"] == align.MATCH_PLAYER_SEX_COPY:
            twins.add(rid)
            twin_text[rid[:-len(align.TWIN_SUFFIX)]] = es
    # An id a mod reuses across topics (TOOL-0787) names no one line: it
    # takes no part in a split, so no copy is read against another topic's.
    reused = {rid for rid, found in topics.items() if len(found) > 1}
    reused |= {rid[:-len(align.TWIN_SUFFIX)] for rid in twins & reused}
    reused |= {rid + align.TWIN_SUFFIX.casefold() for rid in reused}
    for rid in reused:
        text.pop(rid, None)
        twin_text.pop(rid, None)
        twins.discard(rid)
    return Splits(text, twin_text, frozenset(twins))


def sentence_keys(text: str, mask: Callable[[str], str]) -> set[str]:
    """A line's sentences and clauses (`SENTENCE_END`), each masked as its
    group's lines are and folded."""
    found = (fold(mask(part)) for part in SENTENCE_END.split(text))
    return {key for key in found if key}


def holds_edges(plain: list[str], halves: list[str], twins: bool,
                splits: Splits, mask: Callable[[str], str]) -> bool:
    """Whether each copy in `plain` opens with the words every half (and,
    with `twins`, its female twin) opens with and closes with the words
    they all close with, when those edges hold a word at all."""
    seqs: list[list[str]] = []
    for half in halves:
        key = engine_fold(half)
        for text in [splits.text.get(key)] + ([splits.twin_text.get(key)] if twins else []):
            if text is not None:
                seqs.append(fold(mask(text)).split())
    if len(seqs) < 2:
        return False
    head = 0
    while all(head < len(s) and s[head] == seqs[0][head] for s in seqs):
        head += 1
    tail = 0
    while all(tail < len(s) - head and s[-1 - tail] == seqs[0][-1 - tail]
              for s in seqs):
        tail += 1
    if head + tail == 0:
        return False
    start, end = seqs[0][:head], seqs[0][len(seqs[0]) - tail:]
    for i in plain:
        text = splits.text.get(engine_fold(i))
        if text is None:
            return False
        words = fold(mask(text)).split()
        if (len(words) < head + tail or words[:head] != start
                or words[len(words) - tail:] != end):
            return False
    return True


def holds_shared(plain: list[str], split: list[str], partner: list[str],
                 dims: Callable[[str], set[str]], splits: Splits,
                 mask: Callable[[str], str]) -> bool:
    """Whether the copies `plain` of a group, left whole on a sex that every
    copy in `split` is split on, keep each sentence that the halves of those
    splits all say (TOOL-0786). A line split by speaker sex (DEC-0274) or
    player sex (DEC-0388) words that sex in each half, and a copy no filter
    splits must word that part for either sex (DEC-0077,
    docs/checks.md#speaker-sex), so it is held only to the sentences no half
    rewords. `partner` holds the copies of the other half of a speaker-sex
    split (`split_by_sex`); `dims` names the sexes a copy is split on
    ("speaker", "player"); a half's female twin counts on the player's sex.
    Only the halves of these splits are read: a third wording of the group
    is no half, and its words would wrongly free the copy."""
    lacking = set.intersection(*(dims(i) for i in split))
    lacking -= set().union(*(dims(i) for i in plain))
    if not lacking:
        return False
    shared: set[str] | None = None
    halves = split + (partner if "speaker" in lacking else [])
    for half in halves:
        key = engine_fold(half)
        texts = [splits.text.get(key)]
        if "player" in lacking:
            texts.append(splits.twin_text.get(key))
        for text in texts:
            if text is not None:
                found = sentence_keys(text, mask)
                shared = found if shared is None else shared & found
    if shared is None:
        return False
    # A neutral rewording keeps a clause for each sentence of the halves; a
    # copy with fewer says something else in fewer words ("Secuaz de la Casa
    # Hlaalu, ¿en qué puedo servirte?" against "Recluta y legionario. ¿En qué
    # puedo servirte?"), however much of the rest it keeps.
    first = splits.text.get(engine_fold(split[0]))
    if first is None:
        return False
    least = len(STOP_END.split(first))
    for i in plain:
        text = splits.text.get(engine_fold(i))
        if text is None or len(SENTENCE_END.split(text)) < least:
            return False
    if not shared:
        # One sentence, reworded in each half: hold the copy to the words
        # the halves share before and after the part they reword ("No puedo
        # ascenderte ..., ¿o sí," and nothing after "querido"/"querida").
        return holds_edges(plain, halves, "player" in lacking, splits, mask)
    for i in plain:
        text = splits.text.get(engine_fold(i))
        if text is None:
            return False
        # A shared clause may sit inside a longer one of the whole copy
        # ("También me dedico a encantar objetos..."): its words in a row.
        whole = f" {fold(mask(text))} "
        if any(f" {clause} " not in whole for clause in shared):
            return False
    return True


def deliberate(en: str, variants: dict[str, list[str]], voice: bool,
               faction: dict[str, str] | None = None,
               sex: dict[str, str] | None = None,
               copies: set[str] | None = None,
               words: SexWords | None = None,
               splits: Splits | None = None,
               mask: Callable[[str], str] | None = None) -> bool:
    """Whether a group's differences are the kinds the docstring exempts.

    `variants` maps each Spanish text to its DialogueInfo ids; `faction`
    maps an id (lower) to its speaker_faction filter (lower), `sex` to its
    speaker_sex filter (lower; "any" when there is none), `copies` holds
    the lower ids aligned as sex copies, and `words` the rows the halves
    of a split line are compared through."""
    if is_bark(en, voice):
        return True
    faction = faction or {}
    sex = sex or {}
    copies = copies or set()
    words = words or no_sex_words()
    texts = list(variants)
    names = [{faction.get(engine_fold(i), "") for i in variants[t]} for t in texts]
    # A speaker-sex split shows in a group as a Spanish-only sex copy among
    # its lines: only then are its Male and Female lines halves.
    has_copy = any(engine_fold(i) in copies for t in texts for i in variants[t])

    def dims(i: str) -> set[str]:
        key = engine_fold(i)
        out: set[str] = set()
        if has_copy and sex.get(key) in ("male", "female"):
            out.add("speaker")
        if splits is not None and (key in splits.twin_text or key in splits.twins):
            out.add("player")
        return out

    def agree(i: int, j: int) -> bool:
        a, b = variants[texts[i]], variants[texts[j]]
        if split_by_sex(a, b, sex, copies):
            male_first = sex.get(engine_fold(a[0])) == "male"
            male, female = (texts[i], texts[j]) if male_first else (texts[j], texts[i])
            return words.agree(male, female)
        if same_but_agreement(texts[i], texts[j], other_factions(names[i], names[j])):
            return True
        if splits is None:
            return False
        shown = mask or (lambda text: text)

        def partner(ids: list[str]) -> list[str]:
            return [i for t in texts if split_by_sex(ids, variants[t], sex, copies)
                    for i in variants[t]]
        return (holds_shared(a, b, partner(b), dims, splits, shown)
                or holds_shared(b, a, partner(a), dims, splits, shown))

    return all(agree(i, j) for i in range(len(texts)) for j in range(i + 1, len(texts)))


def speakers(files: Files) -> dict[str, str]:
    """DialogueInfo id (lower) -> speaker id (lower); later plugins win."""
    out: dict[str, str] = {}
    for records in files:
        for rec in records:
            if rec.get("type") == "DialogueInfo" and not align.deleted(rec):
                out[engine_fold(str(rec.get("id") or ""))] = \
                    engine_fold(str(rec.get("speaker_id") or "").strip())
    return out


def factions(files: Files) -> dict[str, str]:
    """DialogueInfo id (lower) -> speaker_faction filter (lower); later
    plugins win."""
    out: dict[str, str] = {}
    for records in files:
        for rec in records:
            if rec.get("type") == "DialogueInfo" and not align.deleted(rec):
                out[engine_fold(str(rec.get("id") or ""))] = \
                    engine_fold(str(rec.get("speaker_faction") or "").strip())
    return out


def sexes(files: Files) -> dict[str, str]:
    """DialogueInfo id (lower) -> speaker_sex filter (lower: any, male or
    female); later plugins win."""
    out: dict[str, str] = {}
    for records in files:
        for rec in records:
            if rec.get("type") == "DialogueInfo" and not align.deleted(rec):
                out[engine_fold(str(rec.get("id") or ""))] = \
                    str((rec.get("data") or {}).get("speaker_sex") or "Any").lower()
    return out


def voice_topics(files: Files) -> set[str]:
    """Lower-cased ids of the Dialogue records of type Voice."""
    out: set[str] = set()
    for records in files:
        for rec in records:
            if rec.get("type") == "Dialogue" and rec.get("dialogue_type") == "Voice":
                out.add(engine_fold(str(rec.get("id") or "")))
    return out


Group = tuple[str, str, dict[str, list[str]]]
Table = dict[tuple[str, str], dict[str, list[str]]]
# The English of a frame's lines and the Spanish of the first as shown,
# keyed by group key, variant and lower id: an id a mod reuses across
# topics (TOOL-0787) is a different line in each, and one speaker may say
# both in one group, so each line's English is kept (TOOL-0796).
Lines = dict[tuple[tuple[str, str], str, str], tuple[list[str], str]]


def collect(aligned: str | list[AlignedRow], who: dict[str, str], voices: set[str],
            speakerless: bool, slots: Frame | None = None,
            english: Lines | None = None
            ) -> tuple[Table, set[tuple[str, str]], set[str]]:
    """The Spanish variants of each group, the groups with a line outside a
    Voice topic, and the lower ids aligned as sex copies. A speaker group
    is (speaker, English) over the lines with a speaker id; a speakerless
    one is (topic, English) over the lines without.

    With `slots` (a Frame), a group is a frame: its English is
    `slots.frame` of the line's, a line with none is left out, and its
    Spanish is `slots.mask` of the line's; `english` then gets each
    line's English, which tells the frame's lines apart, and its shown
    Spanish (Lines), the text a keep row's variants hold.

    A line is grouped by the text the player sees, so twins that differ
    only by a link marker (a Topic twin's "@forastera#", a Voice twin's
    "forastera", since a Voice line takes no marker) do not drift. A keep
    row per such group was rejected: it excuses a difference the player
    never sees. A Voice subtitle shows its marks (markers.py#shown_as), so
    its text is read as stored. The rows carry no quest state, but a quest
    name, which shows its marks too, may hold no marker: phrase-forms
    reports one as misplaced (tools/links/phrase_forms.py#marked_texts)."""
    table: Table = defaultdict(lambda: defaultdict(list))
    spoken: set[tuple[str, str]] = set()
    copies: set[str] = set()
    twins: set[str] = set()
    rows = read_aligned(aligned, core_only=True) if isinstance(aligned, str) else aligned
    for row in rows:
        if row["type"] != "DialogueInfo" or row["field"] != "text":
            continue
        iid = engine_fold(row["id"])
        speaker = who.get(iid, "")
        if bool(speaker) == speakerless:
            continue
        voice = engine_fold(row["topic"]) in voices
        # A line translates what its recording says (tools/tree/said.py).
        en, es = " ".join(said_english(row).split()), row["es"].strip()
        if "@" in es:  # a substring test first: few lines hold a marker
            # Any parsed kind stands for the rest: a journal entry is parsed too.
            es = markers.shown_as(es, "Voice" if voice else "Topic")
        line_en, seen = en, es
        if not en or not es:
            continue
        if slots is not None:
            frame = slots.frame(en)
            if frame is None:
                continue
            en, es = frame, slots.mask(es)
        who_key = row["topic"] if speakerless else speaker
        if row["match"] == align.MATCH_PLAYER_SEX_COPY:
            # A female twin (DEC-0388) is compared only with the other
            # female twins of its group: identical English and filters get
            # identical Spanish, and its PcSex 1 filter is its own.
            who_key += FEMALE_PLAYER
            twins.add(iid)
        key = (who_key, en)
        if row["match"] == align.MATCH_SEX_COPY:
            copies.add(iid)
        if not voice:
            spoken.add(key)
        ids = table[key][es]
        if row["id"] not in ids:
            ids.append(row["id"])
        if slots is not None and english is not None:
            english.setdefault((key, es, iid), ([], seen))[0].append(line_en)
    # The female twin of a speaker-sex copy is a speaker-sex copy too
    # (the chain Mm, MmF, Fm, FmF): its halves may differ by speaker.
    copies |= {i for i in twins if i[:-len(align.TWIN_SUFFIX)] in copies}
    return table, spoken, copies


def drifting(table: Table, spoken: set[tuple[str, str]], copies: set[str],
             faction: dict[str, str] | None = None,
             sex: dict[str, str] | None = None,
             words: SexWords | None = None,
             splits: Splits | None = None) -> tuple[list[Group], list[Group]]:
    """The groups whose variants differ other than on purpose, split into
    those with a spoken line and those said only in Voice topics. With
    `splits`, a copy left whole is read against the halves of a split as
    `holds_shared` says."""
    said: list[Group] = []
    voiced: list[Group] = []
    for key, variants in table.items():
        voice = key not in spoken
        if len(variants) > 1 and not deliberate(key[1], variants, voice, faction, sex, copies,
                                                  words, splits):
            (voiced if voice else said).append((key[0], key[1], dict(variants)))
    said.sort(key=lambda g: (g[0], g[1]))
    voiced.sort(key=lambda g: (g[0], g[1]))
    return said, voiced


def groups(aligned: str | list[AlignedRow], who: dict[str, str],
           voices: set[str] | None = None,
           faction: dict[str, str] | None = None,
           sex: dict[str, str] | None = None,
           words: SexWords | None = None,
           splits: Splits | None = None) -> list[Group]:
    """(speaker, English, {Spanish: [ids]}) for every drifting group.

    `voices` holds the lower-cased Voice topic ids, whose short lines are
    barks; a group is a bark group when every one of its lines is voiced.
    `faction` and `sex` map an id to its speaker_faction and speaker_sex
    filters, and `words` holds the rows of the `twins-sex-words` list (see
    `deliberate`); `splits` the lines split by player sex (`drifting`).
    """
    said, voiced = drifting(*collect(aligned, who, voices or set(), False), faction, sex,
                            words, splits)
    return sorted(said + voiced, key=lambda g: (g[0], g[1]))


def speakerless_groups(aligned: str | list[AlignedRow], who: dict[str, str],
                       voices: set[str] | None = None,
                       faction: dict[str, str] | None = None,
                       sex: dict[str, str] | None = None,
                       words: SexWords | None = None,
                       splits: Splits | None = None
                       ) -> tuple[list[Group], list[Group]]:
    """(topic, English, {Spanish: [ids]}) for every drifting group of lines
    with no speaker id: those of spoken topics, and those of Voice topics."""
    return drifting(*collect(aligned, who, voices or set(), True), faction, sex, words,
                    splits)


# The kinds of a race-frame group, as the report prints them: a speaker's,
# a speakerless one with a line in a spoken topic, one said only in Voice.
RACE_KINDS: dict[str, str] = {"speaker": "speaker", "spoken": "topic", "voice": "topic"}


def frame_groups(rows: list[AlignedRow], who: dict[str, str], voices: set[str],
                 frame: Frame, faction: dict[str, str] | None = None,
                 sex: dict[str, str] | None = None, words: SexWords | None = None,
                 speakerless: bool | None = None, splits: Splits | None = None
                 ) -> list[tuple[str, Group, Lines]]:
    """(kind, (who, frame, {masked Spanish: [ids]}), its lines' text)
    for every frame whose lines differ other than on purpose; kind is a key
    of RACE_KINDS, and who the speaker or the Spanish topic, as in the other
    groups. A frame of one English line is left out: identical English is
    the other groups' work, and counting it here would count it twice.
    `speakerless` True or False keeps only the lines without or with a
    speaker; None takes both. `splits` is as `drifting` reads it, each
    sentence masked as the frame masks a line."""
    out: list[tuple[str, Group, Lines]] = []
    for speakerless in ((False, True) if speakerless is None else (speakerless,)):
        english: Lines = {}
        table, spoken, copies = collect(rows, who, voices, speakerless, frame, english)
        for key, variants in table.items():
            if len(variants) < 2:
                continue
            voice = key not in spoken
            lines = {line for es, ids in variants.items() for i in ids
                     for line in english[(key, es, engine_fold(i))][0]}
            if len(lines) > 1 and not deliberate(
                    key[1], variants, voice, faction, sex, copies, words, splits,
                    frame.mask):
                kind = "speaker" if not speakerless else "voice" if voice else "spoken"
                out.append((kind, (key[0], key[1], dict(variants)), english))
    return sorted(out, key=lambda g: (g[1][0], g[1][1]))


def race_groups(aligned: str | list[AlignedRow], who: dict[str, str], voices: set[str],
                slots: RaceSlots, faction: dict[str, str] | None = None,
                sex: dict[str, str] | None = None, words: SexWords | None = None,
                splits: Splits | None = None) -> list[tuple[str, Group]]:
    """(kind, (who, frame, {masked Spanish: [ids]})) for every race frame
    whose lines differ outside the race word other than on purpose."""
    rows = list(read_aligned(aligned, core_only=True)) if isinstance(aligned, str) else aligned
    return [(kind, group) for kind, group, _english in
            frame_groups(rows, who, voices, slots, faction, sex, words, splits=splits)]


class FormatFrame:
    """Lines whose English has the same words in the same order
    (tools/mods/store.py#words: punctuation, case, spaces and apostrophes
    aside) are twins, as a mod layer's lines match core's (TOOL-0495).
    Their Spanish is compared by its words too, so a line that follows its
    English's punctuation agrees. A case change that matters ("temple" and
    "Temple") is a twins-keep row."""

    def frame(self, en: str) -> str | None:
        found = store_words(en)
        return " ".join(found) if found else None

    def mask(self, es: str) -> str:
        """The words, a variable keeping its "%" so `faction_article` still
        reads the article before %Faction (TOOL-0786)."""
        return " ".join(word for part in VARIABLE.split(es)
                        for word in ([part.casefold()] if VARIABLE.fullmatch(part)
                                     else store_words(part)))


# A text variable of a line ("%Faction", "%PCName").
VARIABLE = re.compile(r"(%\w+)")


def format_groups(rows: list[AlignedRow], who: dict[str, str], voices: set[str],
                  faction: dict[str, str] | None = None,
                  sex: dict[str, str] | None = None, words: SexWords | None = None,
                  speakerless: bool | None = None, splits: Splits | None = None
                  ) -> list[tuple[str, Group]]:
    """(kind, (who, English, {Spanish: [ids]})) for every group of lines
    whose English differs only in format (FormatFrame) and whose Spanish
    differs in words. A group shows its most common English line, and each
    variant as the Spanish of its first line, so a report and a keep row
    read as the game does."""
    out: list[tuple[str, Group]] = []
    for kind, (who_key, frame, variants), text in frame_groups(
            rows, who, voices, FormatFrame(), faction, sex, words, speakerless, splits):
        key = (who_key, frame)
        lines = Counter(line for es, ids in variants.items() for i in ids
                        for line in text[(key, es, engine_fold(i))][0])
        shown_en = min(lines, key=lambda line: (-lines[line], line))
        out.append((kind, (who_key, shown_en, {text[(key, es, engine_fold(ids[0]))][1]: ids
                                               for es, ids in variants.items()})))
    return sorted(out, key=lambda g: (g[1][0], g[1][1]))


# A record whose text a script literal may repeat: a journal entry that
# quotes it, the GameSetting a script shows instead, a book that prints a
# play's lines. (type, field); a DialogueInfo only under a Journal topic.
RECORD_FIELDS: frozenset[tuple[str, str]] = frozenset({
    ("DialogueInfo", "text"), ("GameSetting", "value"), ("Book", "text")})
# Where a record's text breaks into lines: a book tag or a line break.
LINE_BREAKS = re.compile(r"<[^>]*>|\r?\n")
# A play's speaker label at the start of a line ("ANARA: ").
SPEAKER_LABEL = re.compile(r"^[A-Z][A-Z'-]*(?: [A-Z][A-Z'-]*)*:\s+")
QUOTED = re.compile(r'"([^"]+)"|“([^”]+)”')
EDGES = "\"'“”‘’ \t.!?…"


def span_key(text: str) -> str:
    """A text as a span is compared: spaces collapsed, and the quote marks
    and end punctuation at either edge dropped, since a journal that quotes
    a message closes its period outside the quote ("...sufrimiento".)."""
    return " ".join(text.split()).strip(EDGES)


def spans(text: str) -> list[tuple[str, int, str]]:
    """(kind, index, key) of each span of a record's text a literal may
    repeat: the whole text, each line (and each line past a speaker label),
    and each quoted passage. The kind and index pair an English span with
    the Spanish one at the same place, for the report."""
    out = [("whole", 0, span_key(text))]
    for i, line in enumerate(part for part in LINE_BREAKS.split(text) if part.strip()):
        out.append(("line", i, span_key(line)))
        out.append(("label", i, span_key(SPEAKER_LABEL.sub("", line.strip()))))
    for i, match in enumerate(QUOTED.finditer(text)):
        out.append(("quote", i, span_key(match.group(1) or match.group(2))))
    return [(kind, i, key) for kind, i, key in out if key]


# The shortest literal key compared with a record: a shorter one ("Yes",
# "Done") repeats a line of some book by chance.
MIN_RECORD_SPAN = 20


@dataclass(frozen=True)
class RecordText:
    """The English and Spanish text of one record a literal may repeat."""
    where: str  # Type:id
    en: str
    es: str


def record_pairs(pairs: list[tuple[str, str, str]], texts: list[RecordText],
                 twins: set[str] | None = None) -> list[tuple[str, str, str]]:
    """More (English literal, Spanish, "Type:id") pairs for `literal_groups`:
    one per record whose English, a line of it or a quoted passage equals a
    literal's English (`span_key`). Its Spanish is the literal's own Spanish
    when the record's Spanish has it as a span, so the two agree; else the
    record's Spanish span at the same place (or its whole text), so the
    group shows two wordings. A female twin's literal is left out: its
    record pairs with the male line's."""
    twins = twins or set()
    index: dict[str, list[tuple[RecordText, str, int]]] = defaultdict(list)
    for text in texts:
        for kind, i, key in spans(text.en):
            if len(key) >= MIN_RECORD_SPAN:
                index[key].append((text, kind, i))
    out: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for en, es, where in pairs:
        if engine_fold(where) in twins:
            continue
        for text, kind, i in index.get(span_key(en), []):
            spanish = spans(text.es)
            if span_key(es) in {key for _k, _i, key in spanish}:
                shown_es = es
            else:
                shown_es = next((key for k, j, key in spanish if (k, j) == (kind, i)),
                                text.es)
            pair = (en, shown_es, text.where)
            if pair not in seen:
                seen.add(pair)
                out.append(pair)
    return out


def journal_topics(files: Files) -> set[str]:
    """Lower-cased ids of the Dialogue records of type Journal."""
    out: set[str] = set()
    for records in files:
        for rec in records:
            if rec.get("type") == "Dialogue" and rec.get("dialogue_type") == "Journal":
                out.add(engine_fold(str(rec.get("id") or "")))
    return out


EnglishKey = tuple[str, str, str]
# One shown literal: its text and the call that shows it
# (tools/tree/literals.py#script_shown).
Shown = tuple[str, str]
# (English topic, English text) -> each literal list its lines' scripts show.
ByText = dict[tuple[str, str], set[tuple[Shown, ...]]]


def shown_literals(script: str) -> list[Shown]:
    """A script's player-visible literals, each with its call."""
    return script_shown(script)


def english_scripts(masters: list[Path]) -> tuple[dict[EnglishKey, list[Shown]], ByText]:
    """The English masters' player-visible literals, by record and by line text.

    By record as `typography.english_literals` keys them: (type, id, English
    topic), a Script and the fallback of a DialogueInfo under the topic "".
    By text: a DialogueInfo's (English topic, text), for a Spanish line
    whose id is not the English one. One pass over the masters builds both.
    """
    by_id: dict[EnglishKey, list[Shown]] = {}
    by_text: ByText = defaultdict(set)
    for path in masters:
        if not path.is_file():
            continue
        topic = ""
        for rec in load_english(path):
            kind = rec.get("type")
            if kind == "Dialogue":
                topic = engine_fold(str(rec.get("id", "")))
            field = "text" if kind == "Script" else "script_text" if kind == "DialogueInfo" else ""
            if not field:
                continue
            script = rec.get(field)
            found = shown_literals(script) if isinstance(script, str) else []
            if kind == "DialogueInfo":
                by_text[(topic, str(rec.get("text") or "").strip())].add(tuple(found))
            if isinstance(script, str):
                rid = engine_fold(str(rec["id"]))
                if kind == "DialogueInfo":
                    by_id[(kind, rid, topic)] = found
                by_id.setdefault((kind, rid, ""), found)
    return by_id, by_text


def aligned_lines(aligned: str | list[AlignedRow], journals: set[str] | None = None
                  ) -> tuple[dict[tuple[str, str], str], set[str], list[RecordText]]:
    """From one read of the aligned table: (Spanish topic, id) -> the English
    text align gave each DialogueInfo line, for `literal_pairs`; the lower
    "dialogueinfo:id" keys of the female twins, for `literal_groups`; and
    the records of `RECORD_FIELDS`, a DialogueInfo only under a topic of
    `journals` (lower Spanish ids), for `record_pairs`."""
    english: dict[tuple[str, str], str] = {}
    twins: set[str] = set()
    texts: list[RecordText] = []
    journals = journals or set()
    rows = read_aligned(aligned, core_only=True) if isinstance(aligned, str) else aligned
    for row in rows:
        kind = row["type"]
        if ((kind, row["field"]) in RECORD_FIELDS and row["en"] and row["es"]
                and (kind != "DialogueInfo" or engine_fold(row["topic"]) in journals)):
            texts.append(RecordText(f"{kind}:{row['id']}", typography.unescape(row["en"]),
                                    typography.unescape(row["es"])))
        if kind != "DialogueInfo" or row["field"] != "text":
            continue
        rid = engine_fold(row["id"])
        if row["en"] and row["topic"]:
            english[(engine_fold(row["topic"]), rid)] = typography.unescape(row["en"])
        if row["match"] == align.MATCH_PLAYER_SEX_COPY:
            twins.add(f"dialogueinfo:{rid}")
    return english, twins, texts


def literal_pairs(masters: list[Path], registry: Path, files: Files,
                  english_text: dict[tuple[str, str], str] | None = None,
                  call: str | None = None) -> list[tuple[str, str, str]]:
    """(English literal, Spanish literal, "Type:id") for every player-visible
    literal (MessageBox, Choice, Say; tools/tree/literals.py) of a live
    Spanish Script or DialogueInfo result script; with `call` ("choice",
    "messagebox" or "say"), only the literals both records show with it.

    A literal pairs with the English one at its position in the English
    record (a DialogueInfo through its topic, as typography reads it), and
    only when both records show the same number of literals: a Spanish
    script that adds a line has no safe pairing, so it is left out. A
    female twin whose id is no English id takes its male line's English
    record (DEC-0388: the twin's id is the male id + "F"). Any other
    DialogueInfo whose id is no English id (a speaker-sex copy, a
    regenerated id) takes the English record through `english_text`, the
    English text align gave it (`aligned_lines`): the English lines of its
    English topic that say that text, when their scripts show one list of
    literals. Lines of one text with two script shapes are left out, as
    there is no telling which one the Spanish translates."""
    english, by_text = english_scripts(masters)
    to_english = typography.english_topics(registry)
    twin = engine_fold(align.TWIN_SUFFIX)
    out: list[tuple[str, str, str]] = []
    for records in files:
        topic = ""
        for rec in records:
            kind = rec.get("type")
            if kind == "Dialogue":
                topic = engine_fold(str(rec.get("id") or ""))
            field = "text" if kind == "Script" else "script_text" if kind == "DialogueInfo" else ""
            if not field or align.deleted(rec) or not isinstance(rec.get(field), str):
                continue
            shown = shown_literals(rec[field])
            if not shown:
                continue
            rid = engine_fold(str(rec.get("id") or ""))
            here = topic if kind == "DialogueInfo" else ""
            en_topic = to_english.get(here, here)
            found = english.get((str(kind), rid, en_topic), english.get((str(kind), rid, "")))
            if found is None and kind == "DialogueInfo" and rid.endswith(twin):
                found = english.get((str(kind), rid[:-len(twin)], en_topic))
            if found is None and kind == "DialogueInfo" and english_text:
                text = english_text.get((topic, rid))
                shapes = by_text.get((en_topic, text.strip())) if text else None
                if shapes and len(shapes) == 1:
                    found = list(next(iter(shapes)))
            if found is None or len(found) != len(shown):
                continue
            where = f"{kind}:{rec.get('id')}"
            out.extend((en.strip(), es.strip(), where)
                       for (en, en_call), (es, es_call) in zip(found, shown)
                       if en.strip() and es.strip()
                       and (call is None or en_call == es_call == call))
    return out


def literal_groups(pairs: list[tuple[str, str, str]],
                   twins: set[str] | None = None) -> list[Group]:
    """(who, English, {Spanish: [records]}) for every English literal whose
    Spanish differs other than in gender agreement. The group is the English
    string alone, whoever says it: a button or a message reads one way; who
    is ANY_SPEAKER. `twins` holds the lower "dialogueinfo:id" keys of the
    female twins: as in `collect` (DEC-0388), their literals are compared
    only with each other, under ANY_SPEAKER + FEMALE_PLAYER, since a female
    player's button may agree with her where the male line's does not.

    Grouping per speaker or topic was rejected: it split infos reused across
    topics into separate groups. No literal is a bark: `deliberate` is told
    no literal is voiced."""
    twins = twins or set()
    table: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for en, es, where in pairs:
        who = ANY_SPEAKER + (FEMALE_PLAYER if engine_fold(where) in twins else "")
        ids = table[(who, en)][es]
        if where not in ids:
            ids.append(where)
    found = [(who, en, dict(variants)) for (who, en), variants in table.items()
             if len(variants) > 1 and not deliberate(en, variants, False)]
    return sorted(found, key=lambda g: (g[1], g[0]))


def journal_groups(rows: list[AlignedRow]) -> list[Group]:
    """(who, English, {shown Spanish: [ids]}) for every English journal
    text whose Spanish differs other than in gender agreement, across
    journals: two journals of one quest share a title, and one quest often
    writes the same entry in two journals (TOOL-0733). `rows` are the
    journal entries and quest names alone; who is ANY_SPEAKER. A group
    inside one journal is a speakerless group too (`collect` keys it by the
    journal's id), so a mod layer's run counts it here only.

    An entry often extends another: a later stage repeats the earlier
    entry's sentences and adds one (TOOL-0891). So an English sentence of
    `copies.SENTENCE_WORDS` words or more that two different entries of one
    journal hold after the same English sentence (or both first) is a group
    too, its members' Spanish taken from the sentence in its place
    (`copies.sentence_pairs`); an entry whose sides do not pair sentence by
    sentence stays out of it, and a one-sentence entry joins with its whole
    text. After another sentence, or in another quest, a sentence may point
    back with a pronoun or drop a subject just named ("En ella" for "In his
    letter"), so its Spanish may differ."""
    from tools.mods import copies  # noqa: E402  (copies imports this module)
    table: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    # A shared sentence: its journal, the English sentence before it ('' for
    # the first) and itself.
    Place = tuple[str, str, str]
    shared: dict[Place, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))

    def add(into: dict[str, list[str]], es: str, rid: str) -> None:
        if "@" in es:
            es = markers.shown(es)
        if es and rid not in into[es]:
            into[es].append(rid)

    entries: list[tuple[AlignedRow, str, list[Place]]] = []
    texts: dict[Place, set[str]] = defaultdict(set)
    for row in rows:
        en = " ".join(said_english(row).split())
        if en:
            add(table[en], row["es"].strip(), row["id"])
        journal = engine_fold(row["topic"])
        english = copies.sentences(en, copies.EN_BREAK)
        places = [(journal, before, sentence)
                  for before, sentence in zip([""] + english, english)]
        entries.append((row, en, places))
        for place in places:
            texts[place].add(en)
    # The English alone finds the shared sentences, so only the entries
    # that hold one have their Spanish split.
    for row, en, places in entries:
        held = {i for i, place in enumerate(places) if len(texts[place]) > 1
                and len(place[2].split()) >= copies.SENTENCE_WORDS}
        if not held:
            continue
        pairs = ([(en, row["es"].strip())] if len(places) == 1
                 else copies.sentence_pairs(en, row["es"]) or [])
        for i, (_sentence, es) in enumerate(pairs):
            if i in held:
                add(shared[places[i]], es, row["id"])
    found = [(ANY_SPEAKER, en, dict(variants)) for en, variants in table.items()
             if len(variants) > 1 and not deliberate(en, variants, False)]
    found += [(ANY_SPEAKER, place[2], dict(variants)) for place, variants in shared.items()
              if len(variants) > 1 and not deliberate(place[2], variants, False)]
    return sorted(found, key=lambda g: g[1])


# A book's text: (member "Book:id", English, Spanish as the build shows it).
BookText = tuple[str, str, str]


def book_groups(texts: list[BookText]) -> list[Group]:
    """(who, English, {Spanish: [records]}) for every English book text
    whose Spanish differs other than in gender agreement, whichever books
    show it: two books of one text read one way (TOOL-0758). Who is
    ANY_SPEAKER; the English is compared with its spaces collapsed, the
    Spanish as OpenMW renders it: every "\\r" dropped (TOOL-0772), outer
    spaces aside, the rest as stored, since a book shows its "\\n" and
    double spaces."""
    table: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for member, en, es in texts:
        en, es = " ".join(en.split()), es.replace("\r", "").strip()
        if en and es and member not in table[en][es]:
            table[en][es].append(member)
    found = [(ANY_SPEAKER, en, dict(variants)) for en, variants in table.items()
             if len(variants) > 1 and not deliberate(en, variants, False)]
    return sorted(found, key=lambda g: g[1])


def mod_books(layout: Any, layer: str) -> tuple[list[BookText], set[str]]:
    """The Book texts of a mod layer's last build and of each mod
    ancestor's, as each build shows them (a refused one aside), a record
    the layer writes replacing an ancestor's of its id; and the lower
    members of the layer's own."""
    from tools.mods import generate  # noqa: E402
    texts: dict[str, BookText] = {}
    ours: set[str] = set()
    for item in layout.ancestry(layer):
        if item.mod is None:
            continue
        for row in generate.read_strings(layout, item.id):
            if row.get("type") != "Book" or row.get("field") != "text" \
                    or row.get("status") not in generate.RESOLVED:
                continue
            member = f"Book:{row['id']}"
            texts[engine_fold(member)] = (member, str(row["english"]), str(row["spanish"] or ""))
            if item.id == layer:
                ours.add(engine_fold(member))
    return list(texts.values()), ours


def read_keep(path: str) -> keeps.ShownKeeps:
    """The keep rows, each found by its variants as written and, for a group
    the engine shows as hypertext, with their markers read as names
    (`excuse`)."""
    keep = keeps.read(path, KEEP_COLUMNS, (), {"kind": KINDS}, pinned=("variants",))
    return keeps.with_shown(keep, "variants", lambda variants: wordings(dict.fromkeys(
        markers.shown(v) for v in variants.split(" || "))))


def wordings(variants: Mapping[str, object]) -> str:
    """A group's Spanish wordings as a keep row pins them and the report
    prints them: sorted, so file order plays no part, " || "-joined."""
    return " || ".join(sorted(variants))


def read_sex_words(path: str) -> SexWords:
    return SexWords(keeps.read(path, SEX_WORD_COLUMNS))


def excuse(found: list[Group], kind: str, keep: keeps.ShownKeeps,
           used: set[keeps.Key], parsed: bool = True) -> tuple[list[Group], int]:
    """The groups no keep row excuses, and how many were excused; the rows
    that excused one are added to `used`. A group the engine does not parse
    as hypertext (`parsed` false: a Voice subtitle, a script literal, a
    book) shows its marks, so only a row as written excuses it."""
    left: list[Group] = []
    kept = 0
    for group in found:
        key = keep.key(kind, group[0], group[1], wordings(group[2]))
        hit = keep.match_shown(key) if parsed else keep.match(key)
        if hit is None:
            left.append(group)
        else:
            used.add(hit)
            kept += 1
    return left, kept


def excuse_races(found: list[tuple[str, Group]], keep: keeps.ShownKeeps,
                 used: set[keeps.Key]) -> tuple[list[tuple[str, Group]], int]:
    """`excuse` for race-frame groups: a speaker row or a topic row, by the
    group's kind (RACE_KINDS), whose en is the frame ("..., <race>")."""
    left: list[tuple[str, Group]] = []
    kept = 0
    for kind, group in found:
        rest, more = excuse([group], RACE_KINDS[kind], keep, used)
        left.extend((kind, g) for g in rest)
        kept += more
    return left, kept


RACE_HEAD = "kind\twho\ten\tvariants\tids"


def race_summary(races: list[tuple[str, Group]], out: str) -> str:
    return (f"twin-drift races: {len(races)} groups, {records([g for _k, g in races])} "
            f"records -> {out}")


def format_summary(formats: list[tuple[str, Group]], out: str) -> str:
    return (f"twin-drift formats: {len(formats)} groups, "
            f"{records([g for _k, g in formats])} records -> {out}")


def write(path: str, head: str, rows: list[list[str]]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "\n")
        for row in rows:
            f.write("\t".join(row) + "\n")


def shown(group: Group) -> list[str]:
    """who, en, variants, ids."""
    who, en, variants = group
    return [who, en, wordings(variants),
            " ".join(i for text in sorted(variants) for i in variants[text])]


def records(found: list[Group]) -> int:
    return sum(len(ids) for _w, _e, v in found for ids in v.values())


def english_of_added(english_text: dict[tuple[str, str], str],
                     es_to_en: dict[str, set[str]], topic: str, iid: str) -> str:
    """The English of a line the parent has none for: the mod's line of that
    id in an English topic the Spanish `topic` renames, and only failing that
    the first line of that id in any topic. A mod may reuse an info id across
    topics, and the id alone would give each copy the other's English
    (TOOL-0787). `english_text` is keyed by (folded English topic, folded
    id), and by ("", folded id) for the first line of each id."""
    rid = engine_fold(iid)
    for name in sorted(es_to_en.get(engine_fold(topic), set()) | {engine_fold(topic)}):
        text = english_text.get((name, rid))
        if text is not None:
            return text
    return english_text.get(("", rid), "")


def mod_rows(layer: str) -> tuple[list[AlignedRow], Files, set[str], list[tuple[str, str, str]],
                                  RaceSlots]:
    """A mod layer's game as the twins check reads it (plan I5 of
    docs/plans/20261023-pfp-replacement-layer.md): the translation layer's
    aligned DialogueInfo text rows, and each mod ancestor's built lines over
    them, with each line the plugin writes put in its
    place (the mod's English, the line's Spanish as the engine holds it,
    tools/checks/load_order.py#live_dialogue) and each line of a topic it
    writes that is no longer live left out; the files the speakers, factions
    and sexes come from (the parent's, then the plugin's lines); the lower
    ids of the plugin's lines; and the visible script literals of the
    parent and the plugin (tools/mods/generate.py#strings_report), the
    plugin's replacing the parent's of a record it writes; and the parent's
    race names (`race_slots`). Literals that records quote (`record_pairs`)
    are left to the parent's own check."""
    from tools.checks import load_order  # noqa: E402
    from tools.mods import generate, merge, overrides, source as mod_source  # noqa: E402
    from tools.mods.renames import Maps  # noqa: E402
    layout = tree()
    name = layout.layer(layer).id
    parent = layout.layer(name).parent
    assert parent is not None
    maps = Maps(layout, name, world=False)
    live = load_order.live_dialogue(layout, name, maps)
    source = mod_source.load(layout, name, world=False)
    english = merge.load(maps.english_files + [merge.File(
        str(layout.layer(name).mod), [], [r for r in source.records
                                          if r.get("type") not in ("Header", "TES3")])])
    # By English topic and id, and by id alone for a line the mod adds,
    # which has no English topic of the parent's to look it up by.
    english_text: dict[tuple[str, str], str] = {}
    for found in english.topics.values():
        for line in found.order.final():
            text = str(line.record.get("text") or "")
            rid = engine_fold(str(line.record.get("id") or ""))
            english_text[(engine_fold(str(found.record.get("id") or "")), rid)] = text
            english_text.setdefault(("", rid), text)

    def added_english(topic: str, iid: str) -> str:
        return english_of_added(english_text, maps.es_to_en, topic, iid)

    def line_english(topic: str, rec: dict[str, Any],
                     before: dict[str, Any] | None) -> tuple[str, bool]:
        """The English a built line says, and whether it is a female
        twin by player sex. A twin or a speaker-sex copy (align.sex_copy_of)
        has no English record of its own: it says the English of the line
        it copies, the parent's or, for a line the mod adds, the mod's
        (DEC-0388, DEC-0274)."""
        iid = str(rec.get("id") or "")
        twin = before is not None and align.player_sex_copy_of(rec, before) is not None
        copied = str(before.get("id") or "") if before is not None and (
            twin or align.sex_copy_of(rec, before) is not None) else ""
        back = maps.english_of(topic, copied if twin else iid)
        if back is None and copied:
            back = maps.english_of(topic, copied)
        en = (english_text.get((engine_fold(back[0]), engine_fold(back[1])), "") if back
              else added_english(topic, iid))
        if not en and copied:
            en = added_english(topic, copied)
        return en, twin

    # The translation layer's alignment and topic renames, the parent's or
    # a mod parent's own (plan/261126-1044/D2).
    translation = layout.translation(parent)
    parent_rows = list(read_aligned(layout.aligned(translation), core_only=True))
    rows = {(engine_fold(row["topic"]), engine_fold(row["id"])): row for row in parent_rows
            if row["type"] == "DialogueInfo" and row["field"] == "text"}
    # A mod ancestor's lines, which no aligned row describes: each takes a
    # row from the ancestor's built records, as the plugin's own lines do
    # below, so a line of this layer is held against them too
    # (plan/261126-1044/D2).
    for item in layout.ancestry(parent):
        if item.mod is None:
            continue
        before = None
        built = list(generate.with_dialogue(generate.read_built(layout, item.id, world=False)))
        lines = {(engine_fold(str(dial.get("id") or "")), engine_fold(str(rec.get("id") or ""))):
                 rec for rec, dial in built if rec.get("type") == "DialogueInfo" and dial}
        for rec, dial in built:
            if rec.get("type") != "DialogueInfo" or dial is None:
                before = None
                continue
            here, before = before, rec
            if align.deleted(rec) or not isinstance(rec.get("text"), str):
                continue
            topic, iid = str(dial.get("id") or ""), str(rec.get("id") or "")
            # A speaker-sex copy `<id>W` of a line the build moves comes
            # before it in the file, with the line's prev_id
            # (generate.py#Generator.carry): it copies the line `<id>`,
            # after which it lands.
            copied = lines.get((engine_fold(topic), engine_fold(iid[:-1])))
            if copied is not None and iid[-1:].upper() == overrides.SPEAKER_COPY_SUFFIX:
                here, rec = copied, dict(rec, prev_id=copied.get("id"))
            en, twin = line_english(topic, rec, here)
            key = (engine_fold(topic), engine_fold(iid))
            old = rows.get(key)
            row: AlignedRow = dict(old) if old is not None else {  # type: ignore[assignment]
                "type": "DialogueInfo", "id": iid, "field": "text", "layer": "core",
                "scope": "core", "en_sources": [], "es_sources": []}
            row.update(en=en, es=str(rec["text"]), topic=topic,
                       match=align.MATCH_PLAYER_SEX_COPY if twin else
                       old["match"] if old is not None else "")
            row.pop("said", None)
            rows[key] = row
    ours: set[str] = set()
    written: set[str] = set()
    alive: set[tuple[str, str]] = set()
    topic = ""
    prev: dict[str, Any] | None = None
    for rec in live.records:
        if rec.get("type") == "Dialogue":
            topic, prev = str(rec.get("id") or ""), None
            written.add(engine_fold(topic))
            continue
        iid = str(rec.get("id") or "")
        key = (engine_fold(topic), engine_fold(iid))
        alive.add(key)
        before, prev = prev, rec
        if id(rec) not in live.ours:
            continue
        ours.add(engine_fold(iid))
        en, twin = line_english(topic, rec, before)
        old = rows.get(key)
        match = (align.MATCH_PLAYER_SEX_COPY if twin else
                 old["match"] if old is not None else "")
        row: AlignedRow = dict(old) if old is not None else {  # type: ignore[assignment]
            "type": "DialogueInfo", "id": iid, "field": "text", "layer": "core",
            "scope": "core", "en_sources": [], "es_sources": []}
        # `en` is now the mod's own English, which a parent's `said` row
        # (tools/tree/said.py) no longer describes.
        row.update(en=en, es=str(rec.get("text") or ""), match=match, topic=topic)
        row.pop("said", None)
        rows[key] = row
    table = [row for key, row in rows.items() if key[0] not in written or key in alive]
    files: Files = [item.records for item in maps.parent_files] + [live.records]
    built = generate.read_built(layout, name, world=False)
    emitted = {engine_fold(f"{rec.get('type')}:{rec.get('id')}") for rec in built
               if rec.get("type") in ("Script", "DialogueInfo")}
    pairs = [pair for pair in parent_literal_pairs(layout, parent,
                                                   [item.records for item in maps.parent_files],
                                                   parent_rows)
             if engine_fold(pair[2]) not in emitted]
    for item in generate.read_strings(layout, name):
        if str(item["field"]).endswith(":literal") and item["spanish"] \
                and engine_fold(f"{item['type']}:{item['id']}") in emitted:
            pairs.append((str(item["english"]).strip(), str(item["spanish"]).strip(),
                          f"{item['type']}:{item['id']}"))
            ours.add(engine_fold(f"{item['type']}:{item['id']}"))
    return table, files, ours, pairs, race_slots(parent_rows)


def parent_literal_pairs(layout: Any, parent: str, files: Files,
                         rows: list[AlignedRow] | None = None) -> list[tuple[str, str, str]]:
    """The `literal_pairs` of a mod layer's parent: its Spanish `files`
    against the English masters, through its translation layer's aligned
    `rows` (read here when not given) and topic registry. A mod layer's
    literal groups and its batch items' literal twins both read them
    (tools/mods/batch.py#literal_twins)."""
    translation = layout.translation(parent)
    if rows is None:
        path = layout.aligned(translation)
        rows = list(read_aligned(path, core_only=True)) if path.is_file() else []
    english_by_line, _twins, _texts = aligned_lines(rows)
    return literal_pairs([layout.english(m) for m in layout.masters(parent)],
                         layout.place(translation, "topics"), files, english_by_line)


def mine(found: list[Group], ours: set[str]) -> list[Group]:
    """The groups that hold a line or record the mod layer's plugin writes."""
    return [g for g in found if any(engine_fold(i) in ours for ids in g[2].values() for i in ids)]


def mod_main(layer: str, args: argparse.Namespace) -> int:
    """`main` for a mod layer: the groups of `mod_rows` that hold one of its
    lines or literals. Each ancestor's keep rows and the sex words excuse
    them too; only the layer's own rows can be stale."""
    layout = tree()
    parent = layout.layer(layer).parent
    assert parent is not None
    table, files, ours, pairs, slots = mod_rows(layer)
    # Every ancestor's rows, a mod parent's and its own parent's alike
    # (plan/261126-1044/D2).
    parent_keeps = [read_keep(str(layout.place(item.id, "twins-keep")))
                    for item in layout.ancestry(parent)]
    keep = read_keep(args.keep or str(layout.place(layer, "twins-keep")))
    if args.sex_words is None:
        # The parent's ancestry's one list, a mod parent's too (`main`).
        lists = layout.chain(parent, "twins-sex-words")
        if len(lists) > 1:
            raise ValueError("one sex-word list per run: the stale rule cannot yet "
                             "merge an ancestry's lists")
        args.sex_words = str(lists[0])
    words = read_sex_words(args.sex_words)
    who, voices, faction, sex = speakers(files), voice_topics(files), factions(files), sexes(files)
    unused: set[keeps.Key] = set()
    used: set[keeps.Key] = set()

    def left(found: list[Group], kind: str, parsed: bool = True) -> tuple[list[Group], int]:
        rest, kept = mine(found, ours), 0
        for parent_keep in parent_keeps:
            rest, more = excuse(rest, kind, parent_keep, unused, parsed)
            kept += more
        rest, more = excuse(rest, kind, keep, used, parsed)
        return rest, kept + more
    splits = read_splits(table)
    found, kept = left(groups(table, who, voices, faction, sex, words, splits), "speaker")
    said, voiced = speakerless_groups(table, who, voices, faction, sex, words, splits)
    said, kept_said = left(said, "topic")
    voiced, kept_voiced = left(voiced, "topic", parsed=False)
    twins = {f"dialogueinfo:{engine_fold(row['id'])}" for row in table
             if row["match"] == align.MATCH_PLAYER_SEX_COPY}
    literals, kept_literals = left(literal_groups(pairs, twins), "literal", parsed=False)
    races: list[tuple[str, Group]] = []
    kept_races = 0
    for kind, group in race_groups(table, who, voices, slots, faction, sex, words, splits):
        rest, more = left([group], RACE_KINDS[kind])
        races.extend((kind, g) for g in rest)
        kept_races += more
    formats: list[tuple[str, Group]] = []
    for kind, group in format_groups(table, who, voices, faction, sex, words, splits=splits):
        rest, more = left([group], RACE_KINDS[kind])
        formats.extend((kind, g) for g in rest)
        kept_races += more
    # A journal text across journals, a mod layer's alone (TOOL-0733): the
    # batch dry run holds a run's copies so, and its keep rows live here.
    journals = journal_topics(files)
    entries, kept_entries = left(journal_groups(
        [row for row in table if engine_fold(row["topic"]) in journals]), "journal")
    # A book text across the books of the set, a mod layer's alone (TOOL-0758).
    texts, own_books = mod_books(layout, layer)
    ours |= own_books
    books, kept_books = left(book_groups(texts), "book", parsed=False)
    out_books = str(layout.tmp(layer) / "twin-drift-books.tsv")
    write(out_books, "who\ten\tvariants\tids", [shown(g) for g in books])
    out_journals = str(layout.tmp(layer) / "twin-drift-journals.tsv")
    write(out_journals, "who\ten\tvariants\tids", [shown(g) for g in entries])
    out = args.out or str(layout.tmp(layer) / "twin-drift.tsv")
    write(out, "speaker\ten\tvariants\tids", [shown(g) for g in found])
    write(args.out_speakerless or str(layout.tmp(layer) / "twin-drift-speakerless.tsv"),
          "kind\ttopic\ten\tvariants\tids",
          [["spoken"] + shown(g) for g in said] + [["voice"] + shown(g) for g in voiced])
    out_literals = args.out_literals or str(layout.tmp(layer) / "twin-drift-literals.tsv")
    write(out_literals, "who\ten\tvariants\tids", [shown(g) for g in literals])
    out_races = args.out_races or str(layout.tmp(layer) / "twin-drift-races.tsv")
    write(out_races, RACE_HEAD, [[kind] + shown(g) for kind, g in races])
    out_formats = args.out_formats or str(layout.tmp(layer) / "twin-drift-formats.tsv")
    write(out_formats, RACE_HEAD, [[kind] + shown(g) for kind, g in formats])
    stale = [row for row in keep.stale(used) if row.key[0] not in GATE_KINDS]
    for row in stale:
        print(row.stale_line("twin-drift"), file=sys.stderr)
    total_kept = (kept + kept_said + kept_voiced + kept_literals + kept_races + kept_entries
                  + kept_books)
    print(f"twin-drift: {len(found)} groups, {records(found)} records, "
          f"{keeps.summary(len(stale), total_kept)} "
          f"-> {out}", file=sys.stderr)
    print(f"twin-drift literals: {len(literals)} groups, {records(literals)} records "
          f"-> {out_literals}", file=sys.stderr)
    print(f"twin-drift speakerless: {len(said)} spoken groups, {records(said)} records; "
          f"{len(voiced)} Voice groups, {records(voiced)} records "
          f"-> {args.out_speakerless or layout.tmp(layer) / 'twin-drift-speakerless.tsv'}",
          file=sys.stderr)
    print(race_summary(races, out_races), file=sys.stderr)
    print(format_summary(formats, out_formats), file=sys.stderr)
    print(f"twin-drift journals: {len(entries)} groups, {records(entries)} records "
          f"-> {out_journals}", file=sys.stderr)
    print(f"twin-drift books: {len(books)} groups, {records(books)} records "
          f"-> {out_books}", file=sys.stderr)
    return 1 if stale else 0


def main(argv: list[str]) -> int:
    # No abbreviations: `--out` is a prefix of the other outputs (RUN-A389).
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("aligned", nargs="?")
    parser.add_argument("src", nargs="*")
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--out")
    parser.add_argument("--out-speakerless")
    parser.add_argument("--out-literals")
    parser.add_argument("--out-races")
    parser.add_argument("--out-formats")
    parser.add_argument("--keep",
                        help="groups that differ on purpose (kind, who, en, variants, note)")
    parser.add_argument("--sex-words",
                        help="words the halves of a split line may differ in "
                             "(masculine, feminine, note)")
    args = parser.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    if layout.layer(layer).mod is not None:
        return mod_main(layer, args)
    args.aligned = args.aligned or str(layout.aligned(layer))
    args.src = args.src or [str(d) for d in layout.plugin_dirs(layer)]
    args.out = args.out or str(layout.tmp(layer) / "twin-drift.tsv")
    args.out_speakerless = args.out_speakerless or str(
        layout.tmp(layer) / "twin-drift-speakerless.tsv")
    args.out_literals = args.out_literals or str(layout.tmp(layer) / "twin-drift-literals.tsv")
    args.out_races = args.out_races or str(layout.tmp(layer) / "twin-drift-races.tsv")
    args.out_formats = args.out_formats or str(layout.tmp(layer) / "twin-drift-formats.tsv")
    args.keep = args.keep or str(layout.path(layer, "twins-keep"))
    if args.sex_words is None:
        lists = layout.chain(layer, "twins-sex-words")
        if len(lists) > 1:
            parser.error("one sex-word list per run: the stale rule cannot yet "
                         "merge an ancestry's lists")
        args.sex_words = str(lists[0])
    keep = read_keep(args.keep)
    words = read_sex_words(args.sex_words)
    used: set[keeps.Key] = set()
    files: Files = list(align.src_files(args.src))
    who, voices, faction = speakers(files), voice_topics(files), factions(files)
    sex = sexes(files)
    # One parse of the aligned table for every pass below: it was a third of
    # the run when each pass read it again.
    rows = list(read_aligned(args.aligned, core_only=True))
    splits = read_splits(rows)
    found, kept = excuse(groups(rows, who, voices, faction, sex, words, splits), "speaker",
                         keep, used)
    said, voiced = speakerless_groups(rows, who, voices, faction, sex, words, splits)
    said, kept_said = excuse(said, "topic", keep, used)
    voiced, kept_voiced = excuse(voiced, "topic", keep, used, parsed=False)
    races, kept_races = excuse_races(race_groups(rows, who, voices, race_slots(rows), faction,
                                                 sex, words, splits), keep, used)
    formats, kept_formats = excuse_races(format_groups(rows, who, voices, faction, sex, words,
                                                       splits=splits), keep, used)
    english_text, twins, texts = aligned_lines(rows, journal_topics(files))
    pairs = literal_pairs([layout.english(m) for m in layout.masters(layer)],
                          layout.place(layer, "topics"), files, english_text)
    pairs += record_pairs(pairs, texts, twins)
    literals = literal_groups(pairs, twins)
    literals, kept_literals = excuse(literals, "literal", keep, used, parsed=False)
    write(args.out, "speaker\ten\tvariants\tids", [shown(g) for g in found])
    write(args.out_speakerless, "kind\ttopic\ten\tvariants\tids",
          [["spoken"] + shown(g) for g in said] + [["voice"] + shown(g) for g in voiced])
    write(args.out_literals, "who\ten\tvariants\tids", [shown(g) for g in literals])
    write(args.out_races, RACE_HEAD, [[kind] + shown(g) for kind, g in races])
    write(args.out_formats, RACE_HEAD, [[kind] + shown(g) for kind, g in formats])
    stale = keep.stale(used) + words.stale()
    for row in stale:
        print(row.stale_line("twin-drift"), file=sys.stderr)
    total_kept = kept + kept_said + kept_voiced + kept_literals + kept_races + kept_formats
    print(f"twin-drift: {len(found)} groups, {records(found)} records, "
          f"{keeps.summary(len(stale), total_kept)} -> {args.out}",
          file=sys.stderr)
    print(f"twin-drift literals: {len(literals)} groups, {records(literals)} records "
          f"-> {args.out_literals}", file=sys.stderr)
    print(f"twin-drift speakerless: {len(said)} spoken groups, {records(said)} records; "
          f"{len(voiced)} Voice groups, {records(voiced)} records "
          f"-> {args.out_speakerless}", file=sys.stderr)
    print(race_summary(races, args.out_races), file=sys.stderr)
    print(format_summary(formats, args.out_formats), file=sys.stderr)
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
