"""Explicit hyperlinks `@shown#` in dialogue text, read as OpenMW reads them.

A female twin whose feminine word no longer contains a topic id carries the
word as `@forastera#` (DEC-0388(2)). The engine cuts such a marker out
before its keyword walk, shows the text between `@` and `#`, and links the
topic the layer's phrase-forms table maps that text to
(references/openmw f4bec414, apps/openmw/mwdialogue/keywordsearch.cpp
`KeywordSearch::parseHyperText`; components/translation/translation.cpp
`Storage::topicStandardForm`).

This module is the one parser of the markers, so that every text tool reads
a marked line the same way: the spelling, style and font checks read the
shown text (`shown`), and the link tools read the explicit links and walk
only the plain text between them (`explicit`, `segments`;
`protect.hyperlinks` builds on these).
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping

# `parseHyperText` finds the first "@" from where it stands, then the first
# "#" after it; the text between is the shown form, and it may hold an "@".
# An "@" with no "#" after it is plain text, and so is a lone "#".
MARKER = re.compile(r"@([^#]*)#")

Span = tuple[int, int, str]   # (begin, end, shown form); the span covers both marks

# The dialogue kinds whose lines may carry a marker: the ones the dialogue
# window draws as hypertext (topic_collisions.LINE_TYPES). A Voice line is a
# subtitle (protect.py#links_text) and would show the marks; a journal entry is parsed
# but cannot be split by player sex, so it needs one only for a mod layer's
# markup topic (DEC-0720; tools/links/phrase_forms.py#marked_texts), and a
# quest name is never parsed.
MARKED_KINDS: frozenset[str] = frozenset({"Topic", "Greeting", "Persuasion"})


def explicit(text: str) -> list[Span]:
    """The explicit links of `text`, in order, with the marks inside the span."""
    return [(m.start(), m.end(), m.group(1)) for m in MARKER.finditer(text)]


def has_marker(text: str) -> bool:
    return MARKER.search(text) is not None


def segments(text: str) -> Iterator[tuple[int, str]]:
    """(offset, plain text) for each stretch outside the explicit links.

    The engine runs its keyword walk on each stretch alone
    (`highlightKeywords(begin + iterationPos, begin + posBegin)`), so a
    stretch starts a word whatever precedes it, and no plain match runs
    into a marker.
    """
    pos = 0
    for beg, end, _form in explicit(text):
        if beg > pos:
            yield pos, text[pos:beg]
        pos = end
    if pos < len(text):
        yield pos, text[pos:]


# A pseudo-asterisk: a form may end in any number of DEL bytes, which the
# window does not show and the lookup reads as "*" each
# (keywordsearch.cpp#KeywordSearch::parseHyperText, removePseudoAsterisks).
# They let one shown word open more than one topic: `@recompensa#` and
# `@recompensa\x7f#` look up "recompensa" and "recompensa*".
PSEUDO_ASTERISK = "\x7f"


def name(form: str) -> str:
    """What the window shows for a marker's form: its trailing DEL bytes dropped."""
    return form.rstrip(PSEUDO_ASTERISK)


def lookup_key(form: str) -> str:
    """The phrase-forms key a marker's form looks up: each trailing DEL
    byte as "*"."""
    shown_name = name(form)
    return shown_name + "*" * (len(form) - len(shown_name))


def shown(text: str) -> str:
    """The text as the dialogue window draws it: each marker by its name."""
    return MARKER.sub(lambda m: name(m.group(1)), text)


# The dialogue kinds whose text the engine parses as hypertext, so a marker
# shows as its name: the window's kinds and a journal entry, but not a quest
# name (protect.py#links_text, which this module cannot import).
PARSED_KINDS: frozenset[str] = MARKED_KINDS | {"Journal"}


def shown_as(text: str, kind: object, quest_state: object = None) -> str:
    """A dialogue line's text as the game shows it: `shown` where the engine
    parses hypertext, the literal text where it does not (a Voice subtitle,
    a quest name), since there the marks show."""
    quest_name = kind == "Journal" and quest_state == "Name"
    return shown(text) if kind in PARSED_KINDS and not quest_name else text


def standard_form(form: str, forms: Mapping[str, str]) -> str:
    """The topic id, as its row writes it, that an explicit link to `form`
    names.

    The lookup is exact and case-sensitive, on the form with each trailing
    DEL byte read as "*" (`lookup_key`), and a form with no row names that
    key itself (`Storage::topicStandardForm`). Whether a topic answers to
    that name is the engine's fold to decide
    (tools/tree/protect.py#explicit_topic).
    """
    key = lookup_key(form)
    return forms.get(key, key)
