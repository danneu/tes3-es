#!/usr/bin/env python3
"""Compare the Spanish dialogue's hyperlink graph with the English one.

Usage:
    python3 -m tools.links.topic_graph [<aligned.tsv> <src_dir>...] [--layer <id>]
        [--en <english.json>...] [--out <report.tsv>]

The defaults are the layer's (tools/layout.py), as for linkmap.

The engine turns a topic id into a hyperlink wherever its keyword walk finds
it: a match may start at the text start or right after one of the seven
separators "\\n \\r space tab ' \\" ( [", nothing is required after it, and
overlapping candidates are resolved by the globally longest match
(references/openmw commit f4bec41444214a7903bebd178389ca22ca13f646,
apps/openmw/mwdialogue/keywordsearch.cpp:39-99
`KeywordSearch::highlightKeywords`; the ids seeded into the search are the
Topic dialogue ids, apps/openmw/mwgui/dialogue.cpp:634). That walk is
mirrored by `protect.trie_matches` + `protect.resolve_overlaps` (TOOL-0142),
which this check reuses the way `link_marks.py` does. An explicit
link `@form#` is a link to the topic the layer's phrase-forms table maps
its form to, and the walk runs only on the text between such links
(`protect.hyperlinks`, `Side.matches`; DEC-0388(2)). A mod layer's topic
is seeded with its `.mrk` keyword (`Side.keywords`), which no text holds,
so it links only by its marker (DEC-0720).

This is a diagnostic, run by `just topic-graph`. Neither the check set nor
`just lint` runs it: `linkmap check` (tools/links/linkmap.py) is the link gate,
and every finding this check can make is a linkmap finding too (tests/test_linkmap.py#TopicGraphSubsumedTest).
Its Spanish scan and engine model stay the ones linkmap imports. It does not
read links.tsv to excuse its findings: a second reader of the manifest would
be more code for a report nothing gates.

The player learns topics from the words NPCs say, so the Spanish line has to
offer the same topics the English line does -- no more and no fewer:

  * missing: the English line links a topic and the Spanish line does not
    link its Spanish counterpart. The quest can stall on it.
  * stray: the Spanish line links a topic the English line never linked,
    because a translated id can be an ordinary Spanish word ("Vas", a Dwemer
    ruin, is also the verb). `topic_collisions.py` reports this class too,
    as an ungated review list that skips what links.tsv declares; this
    check compares against the English, in both directions.

Two rules narrow a raw walk to a link that matters:

  * speaker compatibility. A topic only links for a speaker who has a
    response on it, so a walk hit is kept only when the line's speaker
    filters are compatible with at least one response of that topic. The
    rule is `topic_collisions.compatible`, over the side's own speakers
    (`Side.actors`): field by field, then the engine's actor test on the
    records. Each side compares cells in its own language: the Spanish
    line's against the Spanish responses, and on the English side the
    English line's own cell (`english_who`).
  * self-echo. A Topic response that names its own topic is not a link: the
    player clicked that topic to hear the line (as `link_marks.py` has it).

Prefix matches are treated as TOOL-0142 treats them, conservatively in
both directions: the reference side is read whole-word
(`protect.whole_word_only`, so the engine's accidental "entrega" inside
"entregado" never becomes a demand), and the side under test is credited
with every engine-true link (so "sanador" surviving as "sanadora" is not
reported missing, and a topic the English links only as a prefix does not
make the Spanish link stray).

Spanish topic ids are mapped to English ones through
`topic_collisions.english_ids`, with committed `topics.tsv` as the authority.
English topics absent from the registry but carrying the same entries are
attached as aliases (Bethesda's duplicate `pilgrimage`/`pligrimage` case).
Callers without a registry retain the older structural and aligned-row
fallbacks. A genuinely unpaired Spanish topic falls back to an identical
English id and is counted on stderr; a registry row declaring a Spanish-only
topic is already settled and is not counted as unpaired.

Only the dialogue kinds the engine draws in the dialogue window are walked
(Topic, Greeting, Persuasion -- `topic_collisions.LINE_TYPES`; a Voice line
is only ever a subtitle message box, protect.links_text), and only lines that have
both an English and a Spanish text.

Both link views come from one keyword walk (`Side.link_sets`), only the
`*_Dialogue` directories are read (`spanish_dialogue_files`), and one
parse of the English masters feeds both the walk and the topic snapshot
(`scan_english_files`). Rejected: caching results across runs (it needs
invalidation state); a looser speaker test; hard-coding the `pilgrimage`
alias in place of the general entry-owner rule.

Output (TSV, --out, default topic-graph.tsv in the layer's tmp folder):
    kind, topic_en, topic_es, type, id, dialogue_type, speaker, en, es
`kind` is "missing" or "stray"; for a missing row `topic_es` names the
Spanish id(s) that carry that English topic (empty when the pairing found
none), for a stray row `topic_en` names the English id(s) the Spanish topic
pairs with. `en` and `es` are escaped like aligned.tsv (\\n, \\r, \\t).

The report is raw: nothing is excused. The accepted exceptions are rows of
the layer's links.tsv (`en-accident`/`en-drop` for a missing link, `link` for a
stray one), and `linkmap check` reads them; the two keep
files this script used to read were deleted (TOOL-0301).

Summary on stderr, so stdout stays free for a JSON caller:
    topic-graph: N missing, M stray -> <out>

Exit code is 0; the counts are the report.
"""

import argparse
import os
import sys
from collections import defaultdict
from collections.abc import Callable, Container, Iterable
from itertools import pairwise
from typing import TYPE_CHECKING, Any

from tools.tree import align  # noqa: E402
from tools.tree import markers  # noqa: E402
from tools.tree import protect  # noqa: E402
from tools.tree.english import files as english_files  # noqa: E402
from tools.tree.protect import engine_fold  # noqa: E402
from tools.links import phrase_forms  # noqa: E402
from tools.links import topic_collisions  # noqa: E402

if TYPE_CHECKING:
    from tools.links.topics import Registry


COLUMNS = ["kind", "topic_en", "topic_es", "type", "id", "dialogue_type",
           "speaker", "en", "es"]

# The filter values printed in the `speaker` column, as link_marks.py prints
# them; the comparison itself uses topic_collisions.SPEAKER_FIELDS.
SHOWN_FIELDS = ("speaker_id", "speaker_race", "speaker_class",
                "speaker_faction", "speaker_cell", "player_faction")

Record = dict[str, Any]
Speaker = dict[str, str]
Finding = dict[str, str]


class Line:
    """One spoken DialogueInfo of the Spanish tree, with its filters."""

    __slots__ = ("id", "topic", "dialogue_type", "_who", "_rec", "shown", "text",
                 "copy_of", "live", "shadowed", "shadowed_named")

    def __init__(self, rec: Record, topic: str, copy_of: str = "",
                 who: Speaker | None = None) -> None:
        self.id: str = str(rec.get("id") or "")
        # The id of the info this one is the speaker-sex copy of, if any
        # (align.sex_copy_of); used only when aligned.tsv agrees.
        self.copy_of: str = copy_of
        self.topic: str = topic
        self.dialogue_type: str = str((rec.get("data") or {}).get(
            "dialogue_type", ""))
        # `who` is read on first use when not given: a scan that needs only
        # the lines and their copies (`scan_spanish_files`, filters=False)
        # never pays for it.
        self._who: Speaker | None = who
        self._rec: Record | None = rec if who is None else None
        self.shown: str = ";".join(str(rec.get(f) or "") for f in SHOWN_FIELDS
                                   if rec.get(f))
        self.text: str = str(rec.get("text") or "")
        # False once a later file replaces or deletes this INFO, or deletes
        # its topic: the engine never offers it (`scan_spanish_files`).
        self.live: bool = True
        # True when an earlier INFO of its dialogue answers every NPC in
        # every state: the engine takes the first INFO that passes
        # (filter.cpp#Filter::list), so no NPC says this one.
        self.shadowed: bool = False
        # True when an earlier INFO goes to every actor this one may, in
        # every state (`covers`): they say the earlier one.
        self.shadowed_named: bool = False

    @property
    def who(self) -> Speaker:
        """The line's speaker filters (topic_collisions.py#speaker)."""
        if self._who is None:
            assert self._rec is not None
            self._who, self._rec = topic_collisions.speaker(self._rec), None
        return self._who


class Side:
    """One language's topic ids, their responses' filters, and the trie."""

    def __init__(self) -> None:
        self.names: dict[str, str] = {}            # engine_fold -> as written
        self.responses: dict[str, list[Speaker]] = {}  # engine_fold -> filters
        # topic -> INFO id, both engine_fold -> its index in `responses`:
        # a later file's INFO of that id replaces or deletes it.
        self._slots: dict[str, dict[str, int]] = {}
        self._trie: protect.Trie | None = None
        # The other dialogues' names (greetings, voices, journals), folded
        # -> as written: the engine's discovery search seeds every dialogue
        # (dialoguemanagerimp.cpp#getKeywordSearch), so one can hide a topic
        # from discovery (`possible`).
        self.others: dict[str, str] = {}
        self._discovery: protect.Trie | None = None
        self._distinct: dict[str, list[Speaker]] = {}
        self._compatible: dict[tuple[str, tuple[str, ...]], bool] = {}
        # shown form -> topic id for the `@form#` explicit links
        # (tools/links/phrase_forms.py); the English side has none.
        self.forms: dict[str, str] = {}
        # id as written -> keyword, the `.mrk` rows of a mod layer's game
        # (tools/links/markup.py#keywords): such a topic links only by its
        # marker. Empty on the English side and in a translation layer's.
        self.keywords: dict[str, str] = {}
        # The game's NPC records, by speaker id, which the speaker test reads
        # (topic_collisions.py#compatible); filled by the scans.
        self.actors = topic_collisions.Actors()
        # "id:" + INFO id (engine_fold), or "text:" + its text -> its
        # speaker_cell filter, lowercased: the English side's own cells
        # (`cell_of`).
        self.cells: dict[str, str] = {}
        self._cell_clash: set[str] = set()

    def add_topic(self, tid: str) -> None:
        key = engine_fold(tid)
        self.names.setdefault(key, tid)
        self.responses.setdefault(key, [])
        self._trie = self._discovery = None

    def add_other(self, tid: str) -> None:
        """Note a dialogue of another kind than Topic (`others`)."""
        if tid.strip():
            self.others.setdefault(engine_fold(tid), tid)
            self._discovery = None

    def add_response(self, tid: str, who: Speaker, iid: str = "") -> None:
        """Add one response's filters to topic `tid`; the INFO `iid` a
        file before this one gave the topic is replaced, as the engine
        loads a later master's or plugin's record over it."""
        key = engine_fold(tid)
        found = self.responses.setdefault(key, [])
        slots = self._slots.setdefault(key, {})
        info = engine_fold(iid)
        if iid and info in slots:
            found[slots[info]] = who
        else:
            if iid:
                slots[info] = len(found)
            found.append(who)
        self._distinct.pop(key, None)
        self._compatible.clear()

    def drop_topic(self, tid: str) -> None:
        """Remove topic `tid` that an earlier file gave: a later file
        deletes its Dialogue record, and the engine erases it
        (esmstore.cpp)."""
        key = engine_fold(tid)
        if self.names.pop(key, None) is not None:
            self._trie = None
        self.others.pop(key, None)
        self._discovery = None
        self.responses.pop(key, None)
        self._slots.pop(key, None)
        self._distinct.pop(key, None)
        self._compatible.clear()

    def drop_response(self, tid: str, iid: str) -> None:
        """Remove the response `iid` an earlier file gave topic `tid`: a
        later file deletes it."""
        key = engine_fold(tid)
        slots = self._slots.get(key, {})
        index = slots.pop(engine_fold(iid), None)
        if index is None:
            return
        del self.responses[key][index]
        for info, at in slots.items():
            if at > index:
                slots[info] = at - 1
        self._distinct.pop(key, None)
        self._compatible.clear()

    def answered_by(self, responses: dict[str, list[Speaker]]) -> "Side":
        """This side's topics and forms with other `responses`
        (`responses_of`); the two share the trie."""
        out = Side()
        out.names, out.forms, out.keywords = self.names, self.forms, self.keywords
        out.others = self.others
        out.actors = self.actors
        out._trie = self.trie()
        out._discovery = self.discovery()
        out.responses = responses
        return out

    def trie(self) -> protect.Trie:
        if self._trie is None:
            self._trie = protect.build_trie(self.names.values(), self.keywords)
        return self._trie

    def discovery(self) -> protect.Trie:
        """The trie of every dialogue's name, topics and `others`."""
        if self._discovery is None:
            self._discovery = protect.build_trie(
                [*self.names.values(), *(n for k, n in self.others.items()
                                         if k not in self.names)], self.keywords)
        return self._discovery

    def markup(self) -> set[str]:
        """The topics (engine_fold) that link only by their marker: those a
        `.mrk` row of the game gives a keyword (tools/links/markup.py)."""
        return {engine_fold(name) for name in self.keywords
                if engine_fold(name) in self.names}

    def matches(self, text: str) -> list[protect.Match]:
        """Every link the engine makes in `text`, explicit links included
        (`protect.hyperlinks`)."""
        return protect.hyperlinks(text, self.trie(), self.forms)

    def note_cell(self, rec: Record) -> None:
        """Remember one INFO's cell filter by its id and by its text
        (`cell_of`); a key two INFOs of different cells share is dropped."""
        cell = engine_fold(str(rec.get("speaker_cell") or "").strip())
        text = rec.get("text")
        keys = ["id:" + engine_fold(str(rec.get("id") or ""))]
        if isinstance(text, str) and text:
            keys.append("text:" + text)
        for key in keys:
            if key in self._cell_clash:
                continue
            if self.cells.setdefault(key, cell) != cell:
                self._cell_clash.add(key)
                del self.cells[key]

    def cell_of(self, text: str | None, *ids: str) -> str | None:
        """The cell filter of the INFO saying `text`, else of the first of
        `ids`; None when this side holds no such INFO, or two of different
        cells."""
        keys = (["text:" + text] if text else []) + [
            "id:" + engine_fold(iid) for iid in ids if iid]
        for key in keys:
            if key in self.cells:
                return self.cells[key]
        return None

    def distinct_responses(self, phrase: str) -> list[Speaker]:
        """One response per set of speaker filters for answers and reaches.

        Keep the full list for INFO replacements, deletions and tests of
        unconditional responses, which also depend on player filters."""
        found = self._distinct.get(phrase)
        if found is None:
            found = list({topic_collisions.sayer_key(r): r
                          for r in self.responses.get(phrase, ())}.values())
            self._distinct[phrase] = found
        return found

    def answers(self, phrase: str, who: Speaker, cells: bool = False) -> bool:
        """Whether some actor who passes `who` can answer the topic
        `phrase`: one of its responses is `topic_collisions.compatible`
        with it. Remembered by filter set, which many lines share.
        Cell-blind unless `cells`: a caller whose line names its cell in
        another language than the responses passes False."""
        key = (phrase, tuple(who[field] for field in topic_collisions.FILTER_FIELDS)
               + ("cells" if cells else "",))
        found = self._compatible.get(key)
        if found is None:
            found = any(topic_collisions.compatible(who, response, cells=cells,
                                                    actors=self.actors)
                        for response in self.distinct_responses(phrase))
            self._compatible[key] = found
        return found

    def reaches(self, phrase: str, who: Speaker, cells: bool = False,
                stand: bool = True) -> bool:
        """Whether some actor may pass both `who` and one response of the
        topic `phrase`: `answers`, then `Actors.may_answer` on that
        response, which adds the Local and Not filters and, unless not
        `stand`, where the actors may stand. Remembered by every filter
        `may_answer` reads."""
        key = (phrase, topic_collisions.sayer_key(who)
               + ("reach", "cells" if cells else "", "stand" if stand else ""))
        found = self._compatible.get(key)
        if found is None:
            found = any(topic_collisions.compatible(who, response, cells=cells,
                                                    actors=self.actors)
                        and self.actors.may_answer(who, response, cells, stand)
                        for response in self.distinct_responses(phrase))
            self._compatible[key] = found
        return found

    def link_sets(self, text: str, who: Speaker, cells: bool = False,
                  own: Container[str] = ()
                  ) -> tuple[set[str], set[str]]:
        """(whole-word links, all engine links) for one speaker's line: the
        topics the keyword walk over every topic keeps (`matches`) that the
        speaker can answer (`answers`). Drop the response's own topics after
        resolving overlaps so they still hide shorter matches.

        Both graph directions need both views of the same keyword walk. Build
        them together so each language's text traverses its topic trie once.
        """
        if not text:
            return set(), set()
        found = (self.matches(text) if self.keywords or self.forms or "@" in text
                 else topic_collisions.plain_matches(text, self.trie()))
        all_hits = {phrase for _beg, _end, phrase in found
                    if phrase not in own and self.answers(phrase, who, cells)}
        whole_hits = {phrase for _beg, _end, phrase in
                      protect.whole_word_only(text, found)
                      if phrase in all_hits}
        return whole_hits, all_hits

    def possible(self, text: str, who: Speaker, cells: bool = False) -> list[protect.Match]:
        """Every link some speaker of the line might see, in text order: a
        superset of `link_sets`' all links, for a test that must not call
        a live link dead.

        The dialogue window searches only the topics this actor answers and
        the player knows (references/openmw/apps/openmw/mwdialogue/
        dialoguemanagerimp.cpp#getAvailableTopics, apps/openmw/mwgui/
        dialogue.cpp#DialogueWindow::setKeywords), so a longer topic one
        actor cannot answer does not hide a shorter one from that actor.
        A match the speaker can answer is kept unless a longer topic every
        NPC answers in every state hides it (`sure_hidden`), and only when
        this text teaches that topic: the engine's discovery search over
        every dialogue picks it here (dialoguemanagerimp.cpp#addTopicsFromText),
        so the player knows it. A text with a `%` or `^` substitution
        hides nothing: the window walks the text with the player's name and
        the like put in (dialogue.cpp), which can change which overlapping
        topic wins. An explicit link is kept when the speaker answers it."""
        return self.possible_with_overlap(text, who, cells)[0]

    def possible_with_overlap(self, text: str, who: Speaker, cells: bool = False
                              ) -> tuple[list[protect.Match], bool]:
        """Possible links and whether any keywords overlap before speaker
        filtering. Without overlaps the ordinary link search agrees."""
        if not text:
            return [], False
        overlaps = False
        creature = who["speaker_id"] in self.actors.creatures
        out: list[protect.Match] = []
        pieces = [(0, text)] if "@" not in text else list(markers.segments(text))
        for offset, plain in pieces:
            raw = protect.trie_matches(plain, self.trie())
            hidden: set[int] = set()
            # The trie lists matches in start order. Only overlapping
            # neighbours can make a discovery search necessary.
            overlap = any(left[1] > right[0] for left, right in pairwise(raw))
            overlaps |= overlap
            if overlap and not creature and "%" not in plain and "^" not in plain:
                taught = {phrase for _b, _e, phrase in
                          protect.resolve_overlaps(protect.trie_matches(plain, self.discovery()),
                                                   plain)}
                hidden = sure_hidden(plain, raw, lambda p: p in taught and self.always(p))
            out += [(beg + offset, end + offset, phrase)
                    for i, (beg, end, phrase) in enumerate(raw)
                    if i not in hidden and self.answers(phrase, who, cells)]
        out += [(beg, end, phrase) for beg, end, _form, phrase in self.marker_topics(text)
                if phrase is not None and self.answers(phrase, who, cells)]
        out.sort(key=lambda m: (m[0], m[1]))
        return out, overlaps

    def marker_topics(self, text: str) -> list[tuple[int, int, str, str | None]]:
        """Each explicit `@form#` of `text`: (start, end, form, the topic
        it names through the phrase forms, or None when it names none)."""
        if "@" not in text:
            return []
        return [(beg, end, form,
                 protect.explicit_topic(markers.standard_form(form, self.forms), self.trie()))
                for beg, end, form in markers.explicit(text)]

    def always(self, phrase: str) -> bool:
        """Whether the topic has a response the engine gives any NPC in any
        state (`topic_collisions.speaker`'s `always`)."""
        return any(r.get("always") for r in self.responses.get(phrase, ()))


def sure_hidden(text: str, raw: list[protect.Match],
                always: Callable[[str], bool]) -> set[int]:
    """The indices of the matches of `raw` (`protect.trie_matches` over
    `text`) that no actor's window links: each overlaps a match of a topic
    every NPC answers (`always`) that no overlapping match can drop. Such
    a match survives `protect.resolve_overlaps` over any subset holding it
    when every match overlapping it starts at or after it and is shorter,
    or as long and later: it then sits in the same run as each of them
    and wins it."""
    sizes = [end - beg if text[beg:end].isascii()
             else len(text[beg:end].encode("utf-8", "surrogatepass"))
             for beg, end, _phrase in raw]
    keepers: list[int] = []
    for i, (beg, end, phrase) in enumerate(raw):
        if not always(phrase):
            continue
        rivals = [j for j, (b, e, _p) in enumerate(raw) if j != i and b < end and e > beg]
        if all(raw[j][0] >= beg and (sizes[j] < sizes[i] or (sizes[j] == sizes[i] and j > i))
               for j in rivals):
            keepers.append(i)
    return {j for i in keepers for j, (b, e, _p) in enumerate(raw)
            if j != i and b < raw[i][1] and e > raw[i][0]}


def english_who(english: Side, line: Line, en_text: str | None
                ) -> tuple[Speaker, bool]:
    """A Spanish line's filters as its English line has them, and whether
    the cell can be compared: the English INFO's own cell, which names it
    in the English responses' language (`Side.cell_of`: the INFO saying
    the aligned English `en_text`, else the line's id, else the line it
    copies; align pairs some lines to an English line of another id). With
    no such INFO the cell is left out."""
    cell = english.cell_of(en_text, line.id, line.copy_of)
    if cell is None:
        return line.who, False
    return dict(line.who, speaker_cell=cell), True


def scan_english(en_paths: list[str], structural: bool = True) -> tuple[
        Side, list[align.Topic], dict[tuple[int, str], dict[str, str]]]:
    """`scan_english_files` over the English master dumps at `en_paths`."""
    return scan_english_files(english_files(en_paths), structural)


def scan_english_files(en_files: Iterable[list[Record]], structural: bool = True,
                       *, lines: list[Line] | None = None) -> tuple[
        Side, list[align.Topic], dict[tuple[int, str], dict[str, str]]]:
    """Link data plus the topic snapshot used by topic pairing, from the
    English masters' records (one list per dump).

    Building both views in one pass avoids parsing the large English master
    dumps again inside `topic_collisions.english_ids`. `structural=False`
    keeps pairing entries only for Topic dialogue and omits signatures.
    When supplied, `lines` collects the spoken lines for learnability,
    sharing each topic response's speaker filters.
    """
    side = Side()
    topics: list[align.Topic] = []
    in_topic: dict[tuple[int, str], dict[str, str]] = {}
    for records in en_files:
        current: str | None = None
        kind: str | None = None
        sig: align.Topic | None = None
        for rec in records:
            t = rec.get("type")
            side.actors.add(rec)
            if t == "Dialogue":
                current = str(rec.get("id") or "")
                kind = str(rec.get("dialogue_type") or "")
                sig = (current, kind, [])
                topics.append(sig)
                if align.deleted(rec):
                    side.drop_topic(current)
                    current, kind = None, None
                elif kind == "Topic" and current.strip():
                    side.add_topic(current)
                else:
                    side.add_other(current)
            elif t == "DialogueInfo":
                if align.deleted(rec):
                    if current is not None and kind == "Topic":
                        side.drop_response(current, str(rec.get("id") or ""))
                    continue
                iid = str(rec.get("id") or "").lower()
                side.note_cell(rec)
                if sig is not None and (structural or sig[1] == "Topic"):
                    sig[2].append((iid, align.info_sig(rec) if structural else "",
                                   str(rec.get("speaker_id") or ""),
                                   str(rec.get("script_text") or "")))
                    text = rec.get("text")
                    if isinstance(text, str):
                        in_topic.setdefault((len(topics) - 1, iid),
                                            {"text": text})
                if current is None:
                    continue
                who = None
                if kind == "Topic":
                    who = topic_collisions.speaker(rec)
                    side.add_response(current, who, iid)
                if lines is not None and kind in topic_collisions.LINE_TYPES and rec.get("text"):
                    lines.append(Line(rec, current, who=who))
    return side, topics, in_topic


def spanish_dialogue_files(src_dirs: list[str]) -> list[str]:
    """The repo's split Dialogue JSON files, excluding unrelated record trees."""
    paths: list[str] = []
    for directory in src_dirs:
        for entry in sorted(os.listdir(directory)):
            group = os.path.join(directory, entry)
            if not os.path.isdir(group) or not entry.endswith("_Dialogue"):
                continue
            paths.extend(
                os.path.join(group, name) for name in sorted(os.listdir(group))
                if name.endswith(".json"))
    return paths


# The split record files the speaker test reads besides the dialogue
# (topic_collisions.py#Actors): the speakers, and the scripts that can
# raise one in rank.
ACTOR_FILES = ("_Npc.json", "_Creature.json", "_Script.json")


def actor_files(src_dirs: list[str]) -> list[str]:
    """The split NPC, creature and script files of `src_dirs`
    (`ACTOR_FILES`)."""
    return [os.path.join(directory, name) for directory in src_dirs
            for name in sorted(os.listdir(directory))
            if name.endswith(ACTOR_FILES) and os.path.isfile(os.path.join(directory, name))]


def scan_spanish(src_dirs: list[str], structural: bool = True, filters: bool = True
                 ) -> tuple[Side, list[Line], list[align.Topic], set[int]]:
    """`scan_spanish_files` over the split NPC and Dialogue files of
    `src_dirs`, their layer's phrase forms and the `.mrk` rows its game
    loads (tools/links/markup.py#keywords_for_dirs)."""
    from tools.links import markup
    return scan_spanish_files(
        align.json_files(actor_files(src_dirs) + spanish_dialogue_files(src_dirs)),
        phrase_forms.forms_for_dirs(src_dirs), structural,
        markup.keywords_for_dirs(src_dirs), respell=True, filters=filters)


def scan_spanish_files(es_files: Iterable[list[Record]], forms: dict[str, str],
                       structural: bool = True, keywords: dict[str, str] | None = None,
                       actors: topic_collisions.Actors | None = None, respell: bool = False,
                       *, spoken: bool = True, filters: bool = True
                       ) -> tuple[Side, list[Line], list[align.Topic], set[int]]:
    """(Spanish side, spoken lines, topics in align.scan's shape, deleted),
    from the records of `actor_files` and `spanish_dialogue_files` (one list
    per file), the
    explicit-link forms (`phrase_forms.forms_for_dirs`) and the game's
    `.mrk` rows (`keywords`, tools/links/markup.py#keywords).

    Of other record groups only NPC records count: they fill the side's
    `actors`, and cannot contribute topics, lines, responses or rename
    stubs. `structural=False`
    keeps pairing entries only for Topic dialogue and omits signatures.
    `actors`, when given, are the records loaded under these files (the
    English masters under a translation's plugins), which they add to.
    `respell` says `keywords` hold a translation layer's rows (its own
    game's, or a mod game's above it), keyed by the store's spelling,
    which the files need not share (`respelled`). A journal check sets
    `spoken=False`: it needs the INFO ids to pair aliases, but no Spanish
    responses or speaker filters. `filters=False` keeps the topics and the
    lines with their copies but reads no speaker: the side holds no actors
    or responses and no line is marked shadowed, for a caller that needs
    only the topic ids and the lines' owners (linkmap.py#Spoken).
    """
    side = Side()
    side.forms = forms
    side.keywords = keywords or {}
    if actors is not None:
        side.actors = actors
    lines: list[Line] = []
    es_topics: list[align.Topic] = []
    dead: set[int] = set()
    # Each topic keeps only the latest version of an INFO.
    seen: dict[str, dict[str, tuple[Line, int]]] = {}
    openers: dict[str, Openers] = defaultdict(Openers)
    for number, records in enumerate(es_files):
        current: str | None = None
        kind: str | None = None
        sig: align.Topic | None = None
        before: Record | None = None  # the previous live info of the topic
        before_prev: Record | None = None  # and the one before it
        for rec, signed in zip(records, align.unsplit(records) if structural else records):
            t = rec.get("type")
            if filters:
                side.actors.add(rec)
            if t == "Dialogue":
                before = before_prev = None
                current = str(rec.get("id") or "")
                kind = str(rec.get("dialogue_type") or "")
                sig = (current, kind, [])
                es_topics.append(sig)  # align.scan's shape: deleted ones too
                if align.deleted(rec):
                    # The English topic the Spanish plugin replaced with a
                    # renamed copy: no longer a topic in the built plugin.
                    dead.add(len(es_topics) - 1)
                    side.drop_topic(current)
                    for line, _ in seen.pop(engine_fold(current), {}).values():
                        line.live = False
                    openers.pop(engine_fold(current), None)
                    current, kind = None, None
                elif kind == "Topic" and current.strip():
                    side.add_topic(current)
                else:
                    side.add_other(current)
            elif t == "DialogueInfo" and current is not None:
                deleted = align.deleted(rec)
                if sig is not None and not deleted and (structural or kind == "Topic"):
                    sig[2].append((str(rec.get("id") or "").lower(),
                                   align.info_sig(signed) if structural else "",
                                   str(rec.get("speaker_id") or ""),
                                   str(rec.get("script_text") or "")))
                if not spoken:
                    continue
                topic = engine_fold(current)
                slot = seen.setdefault(topic, {})
                info = engine_fold(str(rec.get("id") or ""))
                if info in slot:
                    # A later file's INFO of this id replaces the earlier.
                    slot.pop(info)[0].live = False
                if filters:
                    openers[topic].discard(info)
                if deleted:
                    if kind == "Topic" and filters:
                        side.drop_response(current, str(rec.get("id") or ""))
                    continue
                if not filters:
                    if kind in topic_collisions.LINE_TYPES:
                        lines.append(Line(rec, current,
                                          align.sex_copy_of(rec, before, before_prev) or ""))
                        slot[info] = lines[-1], number
                    before_prev, before = before, rec
                    continue
                who = topic_collisions.speaker(rec)
                if kind == "Topic":
                    side.add_response(current, who, str(rec.get("id") or ""))
                if kind in topic_collisions.LINE_TYPES:
                    lines.append(Line(rec, current,
                                      align.sex_copy_of(rec, before, before_prev) or "", who))
                    slot[info] = lines[-1], number
                    openers[topic].mark(lines[-1], side.actors)
                if who.get("plain"):
                    openers[topic].add(info, who, number)
                before_prev, before = before, rec
    # A later file's opener may go before an earlier file's line
    # (infoorder.hpp#InfoOrder::insertInfo places it by its prev id), so
    # it shadows that line too: the row stays unjudged.
    for topic, opener in openers.items():
        for line, number in seen[topic].values():
            opener.mark(line, side.actors, number)
    if respell:
        # A translation's rows key each live topic by the one spelling the
        # store keeps for its fold, often a master's
        # (tools/links/markup.py#translation_rows); its plugins may spell
        # the id in another case, which the side holds.
        side.keywords = respelled(side.keywords, side.names.values())
    return side, lines, es_topics, dead


def respelled(rows: dict[str, str], names: Iterable[str]) -> dict[str, str]:
    """`rows` with each of `names` keyed as well when a row's key folds
    like it: the row the store's spelling of that topic finds."""
    by_fold = {engine_fold(key): value for key, value in rows.items()}
    out = dict(rows)
    for name in names:
        if name not in out and engine_fold(name) in by_fold:
            out[name] = by_fold[engine_fold(name)]
    return out


# An opener's actor fields (`FILTER_FIELDS`), the empty ones left out.
Opener = tuple[tuple[str, str], ...]


class Openers:
    """Unconditional responses of one dialogue, grouped by speaker.
    A response naming an actor can shadow only lines naming that actor.
    A response with no speaker id may cover a named actor via its NPC filters.
    """

    def __init__(self) -> None:
        self.speakers: dict[str, str] = {}
        self.groups: dict[str, dict[str, tuple[Opener, int]]] = {}

    def discard(self, info: str) -> None:
        speaker = self.speakers.pop(info, None)
        if speaker is not None:
            del self.groups[speaker][info]

    def add(self, info: str, who: Speaker, number: int) -> None:
        fields = tuple((f, who[f]) for f in topic_collisions.FILTER_FIELDS if who[f])
        speaker = who["speaker_id"]
        self.speakers[info] = speaker
        self.groups.setdefault(speaker, {})[info] = fields, number

    def mark(self, line: Line, actors: topic_collisions.Actors, after: int = -1) -> None:
        speaker = line.who["speaker_id"]
        for key in ("", speaker) if speaker else ("",):
            for fields, number in self.groups.get(key, {}).values():
                if number <= after:
                    continue
                if not fields:
                    line.shadowed = True
                elif not line.shadowed_named and covers(fields, line.who, actors):
                    line.shadowed_named = True


def covers(fields: Opener, who: Speaker, actors: topic_collisions.Actors) -> bool:
    """Whether every actor that passes `who` passes the opener's actor
    fields: the line asks each of them for the same value, or names an NPC
    whose record passes them (`topic_collisions.passes`; a rank only
    rises)."""
    if all(who[f] == value for f, value in fields):
        return True
    named = who["speaker_id"]
    npc = actors.npcs.get(named) if named else None
    held = dict(fields)
    if npc is None or held.get("speaker_id", named) != named or held.get(
            "speaker_cell", who["speaker_cell"]) != who["speaker_cell"]:
        return False
    return topic_collisions.passes(npc, {f: held.get(f, "")
                                         for f in topic_collisions.FILTER_FIELDS})


def responses_of(files: Iterable[list[Record]]) -> dict[str, list[Speaker]]:
    """Each live topic's responses' filters (`Side.responses`), from records
    in `scan_spanish_files`' shape: a Dialogue record, then its INFOs."""
    side = Side()
    for records in files:
        current: str | None = None
        for rec in records:
            t = rec.get("type")
            if t == "Dialogue":
                live = rec.get("dialogue_type") == "Topic" and not align.deleted(rec)
                current = str(rec.get("id") or "") if live else None
            elif t == "DialogueInfo" and current is not None:
                iid = str(rec.get("id") or "")
                if align.deleted(rec):
                    side.drop_response(current, iid)
                else:
                    side.add_response(current, topic_collisions.speaker(rec), iid)
    return side.responses


def read_english_text(aligned: str) -> tuple[dict[tuple[str, str], str], dict[str, str],
                                             set[str]]:
    """(id, topic) -> English text, an id-only index, and the ids aligned as
    speaker-sex copies, every id keyed by `engine_fold`."""
    by_key: dict[tuple[str, str], str] = {}
    by_id: dict[str, str] = {}
    copies: set[str] = set()
    clash: set[str] = set()
    for iid, topic, text, match in topic_collisions.dialogue_rows(aligned):
        i = engine_fold(iid)
        if match in align.COPY_MATCHES:
            copies.add(i)
        by_key.setdefault((i, topic), text)
        if i in by_id and by_id[i] != text:
            clash.add(i)
        by_id.setdefault(i, text)
    for i in clash:
        by_id.pop(i, None)
    return by_key, by_id, copies


def journal_records(files: Iterable[Iterable[Record]]) -> list[tuple[Record, str]]:
    """(record, journal) of each live journal entry body with a text, the
    engine's last copy of each (a quest name is shown raw:
    protect.links_text): a later file's deletion ends an earlier one's
    entry."""
    found: dict[tuple[str, str], tuple[Record, str]] = {}
    for records in files:
        current = ""
        for rec in records:
            if rec.get("type") == "Dialogue":
                current = str(rec.get("id") or "")
                continue
            if rec.get("type") != "DialogueInfo":
                continue
            key = (engine_fold(current), engine_fold(str(rec.get("id") or "")))
            kind = (rec.get("data") or {}).get("dialogue_type")
            text = rec.get("text")
            if (align.deleted(rec) or kind != "Journal" or not isinstance(text, str) or not text
                    or not protect.links_text("DialogueInfo", kind, rec.get("quest_state"))):
                found.pop(key, None)
                continue
            found[key] = (rec, current)
    return list(found.values())


def aligned_copies(aligned: str) -> set[str]:
    """The speaker- and player-sex copies that share a sibling's rows
    (TOOL-0276). A merged game supplies its own English text."""
    return {engine_fold(iid) for iid, _, _, match in topic_collisions.dialogue_rows(aligned)
            if match in align.COPY_MATCHES}


def unescape(text: str) -> str:
    """aligned.tsv escaping back to the text the engine walks."""
    if "\\" not in text:
        return text
    out: list[str] = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == "\\" and i + 1 < len(text):
            nxt = text[i + 1]
            if nxt in "nrt\\":
                out.append({"n": "\n", "r": "\r", "t": "\t", "\\": "\\"}[nxt])
                i += 2
                continue
        out.append(c)
        i += 1
    return "".join(out)


def compare(line: Line, en_text: str, english: Side, spanish: Side,
            en_of: dict[str, list[str]], es_of: dict[str, list[str]]
            ) -> tuple[list[str], list[str]]:
    """(missing English topic ids, stray Spanish topic ids), as `engine_fold`
    keys them."""
    def paired(topic: str) -> set[str]:
        return {engine_fold(n) for n in en_of.get(topic, [topic])}

    own_es = engine_fold(line.topic)
    echo = line.dialogue_type == "Topic"
    own_en = paired(own_es) if echo else set()
    en_ref, en_all = english.link_sets(en_text, *english_who(english, line, en_text), own=own_en)
    es_ref, es_all = spanish.link_sets(line.text, line.who, cells=True,
                                       own=(own_es,) if echo else ())

    covered: set[str] = set()
    for topic in es_all:
        covered |= paired(topic)
    missing = sorted(en_ref - covered)
    stray = sorted(t for t in es_ref if not (paired(t) & en_all))
    return missing, stray


def check(aligned: str, src_dirs: list[str], en_paths: list[str], out: str,
          registry: "Registry | None" = None) -> tuple[int, int]:
    """Write the report; return (missing, stray).

    `registry` is the committed `topics.tsv`; `main` reads it, so a caller
    that builds its own tiny tree is not told the repository's rows are
    stale against it.
    """
    structural = registry is None
    english, en_topics, in_topic = scan_english(en_paths, structural)
    spanish, lines, es_topics, dead = scan_spanish(src_dirs, structural)
    en_of = topic_collisions.english_ids(
        en_paths, es_topics, dead=dead, aligned=aligned, report=True,
        registry=registry, en_snapshot=(en_topics, in_topic))
    es_of: dict[str, list[str]] = {}
    for es_id, en_ids in en_of.items():
        for en_id in en_ids:
            es_of.setdefault(engine_fold(en_id), []).append(es_id)

    by_key, by_id, _copies = read_english_text(aligned)

    findings: list[Finding] = []
    seen: set[tuple[str, ...]] = set()
    for line in lines:
        raw = by_key.get((engine_fold(line.id), engine_fold(line.topic)))
        if raw is None:
            raw = by_id.get(engine_fold(line.id))
        if not raw or not line.text:
            continue
        en_text = unescape(raw)
        missing, stray = compare(line, en_text, english, spanish, en_of, es_of)
        for kind, topics in (("missing", missing), ("stray", stray)):
            for topic in topics:
                if kind == "missing":
                    topic_en = english.names.get(topic, topic)
                    topic_es = "; ".join(sorted(
                        spanish.names.get(t, t) for t in es_of.get(topic, [])))
                else:
                    topic_es = spanish.names.get(topic, topic)
                    topic_en = "; ".join(en_of.get(topic, []))
                row: Finding = {
                    "kind": kind, "topic_en": topic_en, "topic_es": topic_es,
                    "type": "DialogueInfo", "id": line.id,
                    "dialogue_type": line.dialogue_type, "speaker": line.shown,
                    "en": align.esc(en_text), "es": align.esc(line.text),
                }
                fingerprint = tuple(row[c] for c in COLUMNS)
                if fingerprint in seen:
                    continue  # the same record in another plugin copy
                seen.add(fingerprint)
                findings.append(row)

    findings.sort(key=lambda f: (f["kind"], f["topic_en"].lower(),
                                 f["topic_es"].lower(), f["id"]))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\t".join(COLUMNS) + "\n")
        for row in findings:
            f.write("\t".join(row[c] for c in COLUMNS) + "\n")

    missing_n = sum(1 for f in findings if f["kind"] == "missing")
    return missing_n, len(findings) - missing_n


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("aligned", nargs="?", help="the aligned table")
    p.add_argument("src_dirs", nargs="*", help="unpacked Spanish plugin directories")
    p.add_argument("--layer", help="the layer (default: the root layer)")
    p.add_argument("--en", nargs="+", help="English master JSON")
    p.add_argument("--out", help="TSV report to write")
    args = p.parse_args(argv)
    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    args.aligned = args.aligned or str(layout.aligned(layer))
    args.src_dirs = args.src_dirs or [str(d) for item in layout.ancestry(layer)
                                      for d in layout.plugin_dirs(item.id)]
    args.en = args.en or [str(layout.english(m)) for m in layout.masters(layer)]
    args.out = args.out or str(layout.tmp(layer) / "topic-graph.tsv")
    missing, stray = check(args.aligned, args.src_dirs, args.en, args.out,
                           align.read_topics(layout.place(layer, "topics")))
    print(f"topic-graph: {missing} missing, {stray} stray -> {args.out}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
