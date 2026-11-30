"""The object names a mod layer's chain already shows in Spanish, and those
a name being translated builds on (TOOL-0670).

A names wave translates "Cloud Flutterling Wing" after an earlier wave
named the creature "Cloud Flutterling"; the term store holds neither, so
`batch extract` gives each name item the applied names related to it
(`Index.related`) and the writer reuses them. An applied name is one the
build shows in Spanish, different from its English (`from_build`): every
record of the parent's merged content (core's plugins and each mod
ancestor's) and the layer's own resolved names. A name shown as its
English tells the writer nothing, and a draft shows its refusals that way.

A name is related when it is a run of the item's words (its base: "Cloud
Flutterling" in "Cloud Flutterling Wing"), or shares a significant word
with it: no stop word, and one that at most RARE applied names hold. Bases
come first, longest first; then names by how many such words they share,
the rarest first. The item's own name and kind is left out; the list stops
at MOST.

Rejected: every name sharing any word ("Iron" holds hundreds); edit
distance or stems, which cost a scan of every name per item.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from tools.mods import merge, names as mod_names, store as mod_store

if TYPE_CHECKING:
    from tools.mods.generate import Resolved

Record = dict[str, Any]
Words = tuple[str, ...]

# A word that relates two names only when at most this many applied names
# hold it: "Flutterling" and "Cloud" do, "Iron" and "Dagger" do not.
RARE = 25
# The most applied names one item shows.
MOST = 12
# English function words, which relate nothing on their own.
STOP: frozenset[str] = frozenset(
    {'a', 'an', 'and', 'at', 'by', 'for', 'from', 'in', 'of', 'on', 'or', 'the', 'to', 'with'})


@dataclass(frozen=True)
class Applied:
    """One name the build shows in Spanish: its kind (tools/mods/names.py#kind_of)
    and one record that shows it."""
    kind: str
    english: str
    spanish: str
    type: str
    id: str

    def shown(self) -> dict[str, str]:
        """How a batch item lists it."""
        return {'type': self.type, 'id': self.id, 'en': self.english, 'es': self.spanish}


def words(english: str) -> Words:
    """A name's words as `store.words` reads them: case, spaces, punctuation
    and apostrophes aside."""
    return tuple(mod_store.words(english))


def significant(word: str) -> bool:
    return word not in STOP and not word.isdigit()


class Index:
    """The applied names, each (kind, English, Spanish) once with its first
    record, looked up by their words."""

    def __init__(self, found: Iterable[Applied]) -> None:
        seen: set[tuple[str, str, str]] = set()
        self.names: list[Applied] = []
        self.words: list[Words] = []
        self.by_words: dict[Words, list[int]] = defaultdict(list)
        self.by_word: dict[str, list[int]] = defaultdict(list)
        holders: dict[str, set[Words]] = defaultdict(set)
        for item in found:
            key = (item.kind, item.english, item.spanish)
            if key in seen:
                continue
            seen.add(key)
            mine = words(item.english)
            number = len(self.names)
            self.names.append(item)
            self.words.append(mine)
            self.by_words[mine].append(number)
            for word in set(mine):
                if significant(word):
                    self.by_word[word].append(number)
                    holders[word].add(mine)
        # How many distinct English names hold each word.
        self.count: dict[str, int] = {word: len(held) for word, held in holders.items()}

    def related(self, kind: str, english: str) -> list[Applied]:
        """The applied names related to one name (module doc), at most MOST."""
        mine = words(english)
        if not mine:
            return []
        out: list[int] = []
        taken: set[int] = set()

        def take(number: int) -> None:
            if number in taken or (self.names[number].kind == kind and self.words[number] == mine):
                return
            taken.add(number)
            out.append(number)
        for length in range(len(mine), 0, -1):
            for start in range(len(mine) - length + 1):
                run = mine[start:start + length]
                if any(map(significant, run)):
                    for number in self.by_words.get(run, ()):
                        take(number)
        shared: dict[int, list[int]] = defaultdict(list)
        for word in set(filter(significant, mine)):
            if self.count.get(word, 0) <= RARE:
                for number in self.by_word.get(word, ()):
                    shared[number].append(self.count[word])
        for number in sorted(shared, key=lambda n: (-len(shared[n]), min(shared[n]), n)):
            take(number)
        return [self.names[number] for number in out[:MOST]]


def from_build(english: merge.State, parent: merge.State, strings: Iterable[Resolved],
               source: dict[str, Record]) -> list[Applied]:
    """The applied names of a mod layer's build: each object record of the
    parent's English (`english`) whose name the parent's content
    (`parent`) shows in another Spanish, then each of the layer's own
    resolved names (tools/mods/generate.py#Resolved; `source` the pinned
    records by pin key) but one an unseen row keeps English."""
    found: list[Applied] = []
    for flat, (rec, _file) in english.flat.items():
        kind = mod_names.kind_of(rec)
        shown = parent.flat.get(flat)
        if kind is None or shown is None:
            continue
        en, es = str(rec.get('name') or ''), str(shown[0].get('name') or '')
        if en.strip() and es.strip() and es != en:
            found.append(Applied(kind, en, es, str(rec['type']), str(rec.get('id'))))
    for item in strings:
        if (item.field != mod_names.FIELD or item.refused
                or item.status == mod_names.UNSEEN_ROW or item.spanish == item.english):
            continue
        rec = source.get(item.where.record)
        kind = mod_names.kind_of(rec) if rec is not None else None
        if kind is not None and item.english.strip() and item.spanish.strip():
            found.append(Applied(kind, item.english, item.spanish, item.where.type, item.where.id))
    return found
