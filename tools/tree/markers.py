"""Explicit hyperlinks `@shown#` in dialogue text, read as OpenMW reads them.

A female twin whose feminine word no longer contains a topic id carries the
word as `@forastera#` (DECISIONS 388(2)). The engine cuts such a marker out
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
# subtitle (TOOLING 238) and would show the marks; a journal entry is parsed
# but cannot be split by player sex, so it never needs one (DECISIONS 388(2)).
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


def shown(text: str) -> str:
    """The text as the dialogue window draws it: each marker by its form."""
    return MARKER.sub(lambda m: m.group(1), text)


def topic_of(form: str, forms: Mapping[str, str]) -> str:
    """The lowercased topic id an explicit link to `form` opens.

    The lookup is exact and case-sensitive, and a form with no row names
    itself (`Storage::topicStandardForm`), which links nothing unless a
    topic has that id.
    """
    return forms.get(form, form).lower()
