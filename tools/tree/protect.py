#!/usr/bin/env python3
"""The phrases a rewrite of Spanish text must keep verbatim.

Two kinds of phrase are engine identifiers as well as prose:

  * Dialogue topic ids. The engine hyperlinks a topic in a dialogue line by
    matching the topic id against the text, so dropping or bending the word
    breaks the link.
  * Cell names. A line that names a place the player can travel to has to
    spell it the way the game shows it, or the door and the map disagree.

`Vocabulary` collects the topics from records and the cell names from the
cell-names table's answer (`add_cells`), and reports the ones a text uses.
The phrase list a rewrite is shown (`found`) matches whole-word,
case-insensitive and accent-sensitive, on the word edges variety.py defines
(which count accented letters as word characters, unlike `\\b`).

`topics_in` is different: it answers "which topics does the engine actually
hyperlink here", so it reproduces KeywordSearch instead of the whole-word
rule (see `LINK_SEPARATORS` and `Vocabulary.topics_in`).

Used by batch.py (the topic-link check in `apply`, the `protect` list in
`extract`) and by ctx.py; both build `protect` through `Vocabulary.guarded`.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
import re
from typing import TYPE_CHECKING

from tools.checks import variety  # noqa: E402
from tools.tree import markers
from tools.tree.fold import engine_fold  # noqa: F401  (the link tools read it from here)

if TYPE_CHECKING:
    from tools.links.phrase_forms import Declared

# Dialogue kinds whose id the engine looks for in running text.
LINKED_TYPES = {"Topic"}

# The characters a topic id may start after. In openmw f4bec414 (tag
# openmw-0.51.0), apps/openmw/mwdialogue/keywordsearch.cpp:39-48
# `KeywordSearch::highlightKeywords` walks every position of the text and
# only skips the ones whose *preceding* character is outside this set
# (`wordSeparators`, keywordsearch.cpp:45). Nothing is required after a
# match: keywordsearch.cpp:51-63 accepts a keyword as soon as the trie
# spells it out, so the topic "sanador" still links inside "sanadora".
LINK_SEPARATORS = "\n\r \t'\"(["
SEPARATOR = re.compile("[" + re.escape(LINK_SEPARATORS) + "]")

# Record types whose text the engine draws without parsing hypertext.
# Ini: the class-quiz and level-up strings are drawn by InfoBoxDialog and
# the level-up window as plain MyGUI captions; no parseHyperText
# (apps/openmw/mwgui/charactercreation.cpp, levelupdialog.cpp; tools/build/ini_text.py).
UNLINKED_TYPES = {"Book", "Ini"}


def links_text(record_type, dialogue_type=None, quest_state=None):
    """True when the engine hyperlinks topic ids inside this text.

    Book text is drawn by the book window, which never parses hypertext, and
    the pronoun "vos" would match the town Vos in every book.

    A journal quest name is not hyperlinked either. In openmw f4bec414
    (tag openmw-0.51.0), apps/openmw/mwgui/journalviewmodel.cpp:155
    `JournalViewModelImpl::visitQuestNames` hands `quest.getName()` to the
    visitor verbatim, and journalwindow.cpp:606 feeds it to an `MWList` of
    buttons; `Quest::getName` (apps/openmw/mwdialogue/quest.cpp:35) returns
    the response of the info whose `mQuestStatus` is `QS_Name`. The only
    call of `KeywordSearch::parseHyperText` is in
    journalviewmodel.cpp:108, inside `BaseEntry::ensureLoaded`, over
    `mEntry->getText()` -- a journal entry's body. So a topic id that a
    quest title happens to contain never linked, and a title losing one is a
    checker artifact, never a reason to keep a mistranslation (DEC-0133).

    A Voice line (Hello, Idle, Attack, Hit, Flee, Thief...) is not
    hyperlinked either: `DialogueManager::say` shows it only as a subtitle
    message box (openmw f4bec414, apps/openmw/mwdialogue/
    dialoguemanagerimp.cpp:655-656). No exception row excuses a link in
    a Voice line: it would excuse a link the engine never draws.
    """
    if record_type in UNLINKED_TYPES:
        return False
    if record_type == "DialogueInfo" and dialogue_type == "Voice":
        return False
    return not (record_type == "DialogueInfo"
                and dialogue_type == "Journal"
                and quest_state == "Name")


Match = tuple[int, int, str]    # (begin, end, phrase)


class Trie(dict[str, list]):
    """A char trie over topic keywords: {char: [subtrie, phrase | None]},
    and `phrases`, every topic it was seeded with, as `engine_fold` keys
    them: the topics an explicit link may open (`explicit_topic`)."""

    def __init__(self) -> None:
        super().__init__()
        self.phrases: set[str] = set()


def build_trie(ids: Iterable[str], keywords: Mapping[str, str] | None = None) -> Trie:
    """A char trie over topic ids as written: {char: [subtrie, phrase | None]}.

    A path spells the id's keyword as the engine folds it (`engine_fold`),
    and the phrase at its end is the id's fold, the key the link tools know
    it by. The keyword is the id, unless `keywords` (a `.mrk`'s rows, id as
    written -> keyword, tools/links/markup.py) gives one: the lookup is
    exact and case-sensitive, as `Translation::Storage::topicKeyword` is
    (references/openmw tag openmw-0.51.0,
    components/translation/translation.cpp), and the engine seeds
    `topicKeyword(id)` (apps/openmw/mwdialogue/dialoguemanagerimp.cpp).
    """
    root = Trie()
    for name in ids:
        phrase = engine_fold(name)
        root.phrases.add(phrase)
        path = engine_fold(keywords.get(name, name)) if keywords else phrase
        node: dict[str, list] = root
        for ch in path[:-1]:
            node = node.setdefault(ch, [{}, None])[0]
        if path:
            last = node.setdefault(path[-1], [{}, None])
            last[1] = phrase
    return root


def explicit_topic(standard_form: str, trie: Trie) -> str | None:
    """The phrase of the topic an explicit link to `standard_form` opens.

    `parseHyperText` folds the standard form and looks it up among the
    folded topic ids (keywordsearch.cpp, apps/openmw/mwgui/dialogue.cpp), so
    it opens a topic only where the two folds are equal; None otherwise.
    It asks the ids, never their keywords: a topic seeded with a keyword
    no text holds still opens by its marker.
    """
    phrase = engine_fold(standard_form)
    return phrase if phrase in trie.phrases else None


def trie_matches(text: str, trie: Mapping[str, list]) -> list[Match]:
    """[(begin, end, phrase)] the engine's keyword walk finds, in its order.

    Mirrors `KeywordSearch::highlightKeywords` before overlap resolution
    (openmw f4bec414, apps/openmw/mwdialogue/keywordsearch.cpp:36-65): a
    candidate may start at the beginning of the text or right after one of
    `LINK_SEPARATORS`, and ends wherever a trie node spells a whole phrase,
    with no boundary required after it. Positions ascend, and for one
    position the shorter phrase comes first.
    """
    low = engine_fold(text)
    out: list[Match] = []
    end = len(low)
    # Prepend a separator so each match starts at the candidate's index
    # in the original text, including the candidate at zero.
    for boundary in SEPARATOR.finditer(" " + low):
        i = j = boundary.start()
        node: Mapping[str, list] = trie
        while j < end and (step := node.get(low[j])) is not None:
            node, phrase = step
            j += 1
            if phrase is not None:
                out.append((i, j, phrase))
    return out


def resolve_overlaps(matches: Iterable[Match], text: str | None = None) -> list[Match]:
    """The matches the engine keeps, longest-first, in text order.

    keywordsearch.cpp:66-99: overlapping candidates are not resolved
    leftmost-first. The loop scans the leading run of candidates that
    overlap each other, takes the longest of them (the earliest one on a
    tie), emits it and drops everything overlapping it, then starts over.
    So "gremio de luchadores" beats "maestro del gremio", and a topic is
    dropped only when nothing longer covers it.

    The engine holds a text as UTF-8 and measures a match in bytes, so
    "ñ" counts two: "ññ b" beats "b cde". The size is that of the span of
    `text` the match covers; without `text`, of its phrase, which spells
    that span unless the topic was seeded with a keyword (`build_trie`).
    """
    left = list(matches)
    out: list[Match] = []
    while left:
        best, best_size = 0, 0
        for i, (beg, end, phrase) in enumerate(left):
            spelled = phrase if text is None else text[beg:end]
            size = end - beg if spelled.isascii() else len(spelled.encode("utf-8", "surrogatepass"))
            if size > best_size:
                best, best_size = i, size
            if i + 1 == len(left):
                break
            if end <= left[i + 1][0]:
                break  # no overlap: the run this pass considers ends here
        kept = left.pop(best)
        out.append(kept)
        left = [m for m in left if not (m[0] < kept[1] and m[1] > kept[0])]
    out.sort(key=lambda m: m[0])
    return out


def hyperlinks(text: str, trie: Trie,
               forms: Mapping[str, str] | None = None) -> list[Match]:
    """Every link the engine makes in `text`, explicit and plain, in order.

    Mirrors `KeywordSearch::parseHyperText` (openmw f4bec414,
    apps/openmw/mwdialogue/keywordsearch.cpp): each `@form#` marker whose
    standard form names a topic (`explicit_topic`) is a link to it spanning
    both marks, and the keyword walk with its overlap resolution runs on
    each stretch of plain text between markers alone. A marker that names
    no topic links nothing. With no marker this is
    `resolve_overlaps(trie_matches(text, trie), text)`.
    """
    if "@" not in text:
        return resolve_overlaps(trie_matches(text, trie), text)
    out: list[Match] = []
    for offset, plain in markers.segments(text):
        out.extend((beg + offset, end + offset, phrase) for beg, end, phrase
                   in resolve_overlaps(trie_matches(plain, trie), plain))
    for beg, end, form in markers.explicit(text):
        phrase = explicit_topic(markers.standard_form(form, forms or {}), trie)
        if phrase is not None:
            out.append((beg, end, phrase))
    out.sort(key=lambda m: m[0])
    return out


def is_explicit(text: str, match: Match) -> bool:
    """Whether `match` (from `hyperlinks`) is an `@form#` marker."""
    return text.startswith("@", match[0]) and text[match[1] - 1:match[1]] == "#"


def whole_word_only(text: str, matches: Iterable[Match]) -> list[Match]:
    """The matches that end the word they start, not a prefix of a longer one.

    Project policy on top of the engine mirror, not engine behavior: the
    engine happily links "entrega" inside "entregado", but such an
    accidental prefix link is not a phrase a rewrite has to keep, so the
    check protects only the links a text spells as whole words. A rewrite
    is still credited with every engine-true link it produces (that is
    `topics_in` without `whole_word`), so a whole-word link kept as a prefix
    match -- "sanador" inside "sanadora" -- survives the check.
    """
    return [m for m in matches
            if m[1] == len(text) or not text[m[1]].isalnum()]


def word_re(term):
    """A whole-word, case-insensitive regex for one phrase."""
    return re.compile(variety.BEG + re.escape(term) + variety.END, re.I)


class Vocabulary:
    """Topic ids and cell names, and what a text uses of them."""

    def __init__(self):
        self.topics = {}   # engine_fold -> as written
        self.cells = {}    # lowercased -> as written; a prose phrase, no link
        # The layer's phrase forms (shown form -> topic id) that `@form#`
        # markers resolve through; tools/links/phrase_forms.py#forms.
        self.forms: dict[str, str] = {}
        # The `.mrk` rows of the game (id as written -> keyword) that seed
        # its markup topics; tools/links/markup.py#keywords.
        self.keywords: dict[str, str] = {}
        # Gives the topics this game lacks that a layer loaded with it
        # declares a line links (tools/links/phrase_forms.py#Declared), or
        # None; asked only when a marker names no live topic, since it
        # reads the mods' sources.
        self.declared: Callable[[], Declared | None] = lambda: None
        self._rx = None
        self._trie = None

    def add(self, rec):
        """Collect from one record; safe to call on every record of the plugins."""
        t = rec.get("type")
        if t == "Dialogue" and rec.get("dialogue_type") in LINKED_TYPES:
            # A topic the plugin deletes (the English id replaced by a
            # Spanish one) never links in game, so its id is not a phrase
            # to protect even when it is also a Spanish word ("saber",
            # "Arena"). DEC-0078.
            if "DELETED" in str(rec.get("flags", "")):
                return
            name = rec.get("id")
            if isinstance(name, str) and name.strip():
                self.topics.setdefault(engine_fold(name), name)
                self._rx = None
                self._trie = None

    def add_all(self, records):
        for rec in records:
            self.add(rec)
        return self

    def add_cells(self, names: Iterable[str]) -> "Vocabulary":
        """Collect cell names: every name the game shows
        (`tools/tree/cell_names.py#shown`), never a Cell record's, whose
        name goes back to English at research/2 roadmap C1 (TOOL-0632)."""
        for name in names:
            if isinstance(name, str) and name.strip():
                self.cells.setdefault(name.lower(), name)
                self._rx = None
        return self

    def terms(self):
        """lowercased -> (as written, "topic" | "cell"); topics win a clash.

        The prose guard's key, not an id's: `found` matches case-insensitively,
        so two topic ids that differ only in a capital outside A to Z show as
        one phrase here, the first one added.
        """
        out = {k: (v, "cell") for k, v in self.cells.items()}
        topics: dict[str, tuple[str, str]] = {}
        for name in self.topics.values():
            topics.setdefault(name.lower(), (name, "topic"))
        out.update(topics)
        return out

    def regex(self):
        """One alternation over every phrase, longest first."""
        if self._rx is None:
            names = sorted(self.terms(), key=lambda s: (-len(s), s))
            if not names:
                self._rx = re.compile(r"(?!)")  # matches nothing
            else:
                self._rx = re.compile(
                    variety.BEG + "(?:" + "|".join(re.escape(n) for n in names)
                    + ")" + variety.END, re.I)
        return self._rx

    def found(self, text):
        """[(phrase as written, kind)] used by `text`, first occurrence order."""
        if not text:
            return []
        terms = self.terms()
        seen, out = set(), []
        for m in self.regex().finditer(text):
            key = m.group(0).lower()
            if key in seen or key not in terms:
                continue
            seen.add(key)
            out.append(terms[key])
        return out

    def guarded(self, text: str, spoken: bool = False) -> list[tuple[str, str]]:
        """The `found` phrases a rewrite of `text` is shown in `protect`.

        A spoken line's hyperlinks are declared in links.tsv
        (`linkmap.is_spoken`), so for it only the cell names stay, a name
        that is both a cell and a topic included. Every other text keeps
        its topic ids too.
        """
        found = self.found(text)
        if not spoken:
            return found
        return [(name, kind) for name, kind in found
                if kind == "cell" or name.lower() in self.cells]

    def topic_trie(self) -> Trie:
        if self._trie is None:
            self._trie = build_trie(self.topics.values(), self.keywords)
        return self._trie

    def topics_in(self, text: str | None, whole_word: bool = False) -> set[str]:
        """The topic ids, as `engine_fold` keys them, the engine hyperlinks
        in `text`.

        This is batch.py's link check, so it has to answer what the game
        does, not what a whole-word regex does: only topic ids are seeded
        into KeywordSearch (apps/openmw/mwgui/dialogue.cpp:634,
        journalviewmodel.cpp:55), a match needs a separator before it and
        nothing after it, and overlapping candidates are resolved by the
        longest match rather than the leftmost one.

        `whole_word` narrows the answer to the links worth protecting (see
        `whole_word_only`); it is policy, not engine behavior, so it is a
        filter over the same matches rather than a change to the matching.
        """
        if not text:
            return set()
        found = hyperlinks(text, self.topic_trie(), self.forms)
        if whole_word:
            found = whole_word_only(text, found)
        return {phrase for _, _, phrase in found}
