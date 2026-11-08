"""The owner's hints in a take's text, and carrying them onto a reworded line.

The owner may edit the text a take sends, adding bracketed hints that are
not in the line's Spanish: "[deadpan] Qué gracioso. [condescending] Ahora
ponte algo de ropa." A hint is a bracketed span of the take's `text` that
its `source_text` does not hold. Hints at the start join the line's
direction (`direction_with`); the rest of the hinted text is kept in the
line's `voice-tones` row while it still holds a hint (`hinted_rest`), so a
clip dropped because its Spanish changed is re-voiced with them
(`transplant`). TOOL-0605.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import difflib
import re
from typing import Any

from tools.voice import tones

_BRACKET = re.compile(r"\[[^\]]*\]")
_WORD = re.compile(r"\S+")
_EDGE = re.compile(r"^\W+|\W+$")


def hint_spans(text: str, source: str) -> list[tuple[int, int]]:
    """The (start, end) of each hint in `text`: a bracketed span that
    `source` does not hold, counted, so a bracket the line itself speaks
    ("[Gran bostezo.]") is no hint."""
    own = Counter(_BRACKET.findall(source))
    spans: list[tuple[int, int]] = []
    for match in _BRACKET.finditer(text):
        if own[match.group()] > 0:
            own[match.group()] -= 1
        else:
            spans.append(match.span())
    return spans


@dataclass(frozen=True)
class Split:
    """A take's text cut at its hints: the hints it starts with, as written,
    and the text after them, which may hold more."""
    leading: list[str]
    rest: str
    mid: int  # how many hints `rest` holds


def own_brackets(text: str) -> Counter[str]:
    """The bracketed spans of `text`, counted."""
    return Counter(_BRACKET.findall(text))


def split(text: str, source: str) -> Split:
    """Cut `text` into its leading hints and the rest (`Split`). A take
    that left out a bracket of its line ("[Eructo.]" sent as "[Burp]") has
    no leading hints: its first hint may stand for the line's own, which a
    direction sent ahead of the line would repeat, so the whole text is
    the rest."""
    spans = hint_spans(text, source)
    leading: list[str] = []
    at = len(text) - len(text.lstrip())
    replaced = own_brackets(source) - own_brackets(text)
    for start, end in [] if replaced else spans:
        if start != at:
            break
        leading.append(text[start:end])
        at = end + len(text[end:]) - len(text[end:].lstrip())
    return Split(leading, text[at:].strip(), len(spans) - len(leading))


def take_split(made: dict[str, Any] | None) -> Split | None:
    """The `Split` of a promoted take's text; None for an entry that is no
    generated take (a hand-made clip, a mark), whose line keeps its row."""
    if not made or made.get("tool") != "elevenlabs":
        return None
    text = str(made.get("text") or "")
    return split(text, str(made.get("source_text", text) or ""))


def direction_with(direction: str, leading: list[str]) -> str:
    """The take's direction followed by its leading hints, in
    `tones.plain_direction`'s form. A hint whose tags are all there already
    adds nothing; one hint's own tags are kept as written, repeats and all
    ("[Tos, tos, tos.]")."""
    kept = tones.plain_direction(direction)
    for hint in leading:
        have = {tag.casefold() for tag in kept.split(",") if tag}
        tags = [tag for tag in tones.plain_direction(hint).split(",") if tag]
        new = [tag for tag in tags if tag.casefold() not in have]
        if new:
            kept = ",".join(tag for tag in (kept, *new) if tag)
    return kept


def hinted_rest(cut: Split) -> str:
    """What the line keeps of the take's hinted text: the rest after its
    leading hints, or "" when that holds no hint."""
    return cut.rest if cut.mid else ""


def plain(hinted: str, source: str = "") -> str:
    """`hinted` with its hints taken out and spaces closed up."""
    out = hinted
    for start, end in reversed(hint_spans(hinted, source)):
        before, after = out[:start], out[end:]
        if before.endswith(" ") and (after.startswith(" ") or not after):
            before = before.rstrip(" ")
        out = before + after
    return " ".join(out.split())


def _key(word: str) -> str:
    """A word as the alignment compares it: casefolded, edge punctuation off."""
    return _EDGE.sub("", word).casefold() or word


@dataclass(frozen=True)
class Transplant:
    """A saved hinted text carried onto the line's current Spanish: the text
    to send, the hints it could not place and the brackets of the Spanish
    it left out (`transplant`)."""
    text: str
    unplaced: list[str]
    dropped: list[str]


def transplant(hinted: str, spanish: str) -> Transplant:
    """Put the hints of `hinted` into `spanish`. A bracket of the Spanish
    that `hinted` lacks is left out, as the owner replaced it with a hint
    ("[Tose]" sent as "[Tos, tos, tos.]"). When the Spanish then reads as
    the hinted text's words, the result is `hinted` itself. Otherwise each
    hint goes before the word it stood before, else after the word it
    followed, where the word-by-word alignment of the old words to the new
    keeps that word; a hint with neither is unplaced, and the brackets left
    out are reported, since a new one may be the line's own."""
    lacking = own_brackets(spanish) - own_brackets(hinted)
    dropped: list[str] = []
    spoken = spanish
    for match in reversed(list(_BRACKET.finditer(spanish))):
        if lacking[match.group()] > 0:
            lacking[match.group()] -= 1
            dropped.insert(0, match.group())
            spoken = spoken[:match.start()] + spoken[match.end():]
    spoken = " ".join(spoken.split())
    old = plain(hinted, spoken)
    if old == spoken:
        return Transplant(hinted, [], [])
    spans = hint_spans(hinted, spoken)
    # Each hint and the index of the old word it stood before.
    marks: list[tuple[str, int]] = []
    count, at = 0, 0
    for start, end in spans:
        count += len(_WORD.findall(hinted[at:start]))
        marks.append((hinted[start:end], count))
        at = end
    new_words = [(match.start(), match.end()) for match in _WORD.finditer(spoken)]
    matcher = difflib.SequenceMatcher(
        None, [_key(word) for word in old.split()],
        [_key(spoken[a:b]) for a, b in new_words], autojunk=False)
    same: dict[int, int] = {}
    for tag, i1, i2, j1, _j2 in matcher.get_opcodes():
        if tag == "equal":
            same.update((i1 + k, j1 + k) for k in range(i2 - i1))
    inserts: list[tuple[int, int, str]] = []  # (position, order, text)
    unplaced: list[str] = []
    for order, (hint, index) in enumerate(marks):
        if index in same:
            inserts.append((new_words[same[index]][0], order, hint + " "))
        elif index - 1 in same:
            inserts.append((new_words[same[index - 1]][1], order, " " + hint))
        else:
            unplaced.append(hint)
    text = spoken
    for position, _order, piece in sorted(inserts, reverse=True):
        text = text[:position] + piece + text[position:]
    return Transplant(" ".join(text.split()), unplaced, dropped)
