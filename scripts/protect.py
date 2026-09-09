#!/usr/bin/env python3
"""The phrases a rewrite of Spanish text must keep verbatim.

Two kinds of phrase are engine identifiers as well as prose:

  * Dialogue topic ids. The engine hyperlinks a topic in a dialogue line by
    matching the topic id against the text, so dropping or bending the word
    breaks the link.
  * Cell names. A line that names a place the player can travel to has to
    spell it the way the Cell record does, or the door and the map disagree.

`Vocabulary` collects both from records and reports the ones a text uses.
Matching is whole-word, case-insensitive and accent-sensitive, on the word
edges variety.py defines (which count accented letters as word characters,
unlike `\\b`).

Used by batch.py (the topic-link check in `apply`, the `protect` list in
`extract`) and by ctx.py.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import variety  # noqa: E402

# Dialogue kinds whose id the engine looks for in running text.
LINKED_TYPES = {"Topic"}

# Record types whose text the engine draws without parsing hypertext.
# Ini: the class-quiz and level-up strings are drawn by InfoBoxDialog and
# the level-up window as plain MyGUI captions; no parseHyperText
# (apps/openmw/mwgui/charactercreation.cpp, levelupdialog.cpp; TOOLING 138).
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
    checker artifact, never a reason to keep a mistranslation (DECISIONS 133).
    """
    if record_type in UNLINKED_TYPES:
        return False
    return not (record_type == "DialogueInfo"
                and dialogue_type == "Journal"
                and quest_state == "Name")


def word_re(term):
    """A whole-word, case-insensitive regex for one phrase."""
    return re.compile(variety.BEG + re.escape(term) + variety.END, re.I)


class Vocabulary:
    """Topic ids and cell names, and what a text uses of them."""

    def __init__(self):
        self.topics = {}   # lowercased -> as written
        self.cells = {}
        self._rx = None

    def add(self, rec):
        """Collect from one record; safe to call on every record in src/."""
        t = rec.get("type")
        if t == "Dialogue" and rec.get("dialogue_type") in LINKED_TYPES:
            # A topic the plugin deletes (the English id replaced by a
            # Spanish one) never links in game, so its id is not a phrase
            # to protect even when it is also a Spanish word ("saber",
            # "Arena"). DECISIONS 78(1), 130.
            if "DELETED" in str(rec.get("flags", "")):
                return
            self._put(self.topics, rec.get("id"))
        elif t == "Cell":
            self._put(self.cells, rec.get("name"))

    def add_all(self, records):
        for rec in records:
            self.add(rec)
        return self

    def _put(self, into, name):
        if isinstance(name, str) and name.strip():
            into.setdefault(name.lower(), name)
            self._rx = None

    def terms(self):
        """lowercased -> (as written, "topic" | "cell"); topics win a clash."""
        out = {k: (v, "cell") for k, v in self.cells.items()}
        out.update({k: (v, "topic") for k, v in self.topics.items()})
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

    def topics_in(self, text):
        """The lowercased topic ids `text` uses (batch.py's link check)."""
        return {m.group(0).lower() for m in self.regex().finditer(text or "")
                if m.group(0).lower() in self.topics}
