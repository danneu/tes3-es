#!/usr/bin/env python3
"""The links the game displays, as OpenMW's own matcher draws them.

Usage: python3 -m tools.links.displayed [--layer ID] [--out TSV]

The link oracle (tools/links/link_oracle.py) answers what the engine's
discovery search links in a text. What a player sees differs: the dialogue
window seeds its search only with the topics the actor offers and the
player knows, and links a match only for those
(apps/openmw/mwgui/dialogue.cpp#DialogueWindow::updateTopicsPane,
`Response::write`); the journal seeds and links only the topics it holds
(apps/openmw/mwgui/journalviewmodel.cpp). A longer topic the window does
not hold therefore hides no shorter one there, and a marker `@form#`
shows its name whether or not it links. This report gives, for each text
the engine parses, the shown text and each link's position in it and
target, for every set of topics a window may hold (plan
docs/plans/impl/261210-2200-core-markup-links.md, C1; its PO1 and PO2
compare these).

The sets. A window holds the topics its actor offers that the player
knows, and the player may know any of them, so a dialogue line's set is
any set of the topics some eligible speaker of the line answers
(tools/links/topic_graph.py#Side.answers, the speaker model of the link
checks), with one bound: a topic the line itself teaches (the discovery
search, `link_oracle.acted_on`) that every NPC answers in every state
(`Side.always`) is held by every NPC's window. A creature holds no such
topic. A journal entry, and a spoken line on the journal's topic page,
may meet any set of live topics.

The sets factor. Only the topics a window holds take part in its search,
so a text's candidates are the topics the copy's keyword walk finds in it
(tools/tree/protect.py#trie_matches, before overlap resolution) and the
targets of its markers, among those the window could hold. Candidates
whose matches overlap form a run the engine resolves alone
(`KeywordSearch::highlightKeywords` erases only what overlaps its pick),
and a marker links on its own: each such group shows, for a window, what
the window's topics among the group's make it show, whatever else the
window holds. So each group is asked of the engine once per subset of its
topics, with only that subset seeded (`link_oracle.engine_views`), and the
links a window holding any set S shows are, for each group, those of its
view seeding S's topics of the group. The rows:

    context  dialogue | page | journal
    id       the DialogueInfo id
    topic    its dialogue
    group    "<begin>-<end>" of the group in the shown text, then its
             topics, ";" between (empty on a text's own row)
    view     the topics seeded, ";" between
    spans    "<begin>-<end>:<topic>" per link of the group, " " between,
             in the shown text's characters
    shown    the shown text, escaped as aligned.tsv, on the text's own row

Summary on stdout:
    displayed: N texts (D dialogue, P page, J journal), G groups, V views,
    S spans -> <out>
"""
from __future__ import annotations

import argparse
import itertools
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.checks import link_oracle as oracle_check
from tools.checks import merge_order
from tools.layout import Tree, tree
from tools.links import link_oracle as oracle
from tools.links import phrase_forms, topic_graph
from tools.tree import align, markers, protect
from tools.tree.fold import engine_fold

Record = dict[str, Any]
DIALOGUE, PAGE, JOURNAL = 'dialogue', 'page', 'journal'
# A group of this many topics is asked 2**MOST_TOPICS times; a larger one
# is an error, not a silent cut.
MOST_TOPICS = 12


@dataclass(frozen=True)
class Text:
    """One text the engine parses, in one context, with the topics a window
    may hold for it (`allowed`) and those every window holds (`forced`)."""
    context: str
    id: str
    topic: str
    text: str
    allowed: frozenset[str]
    forced: frozenset[str] = frozenset()


# A group: its begin and end in the text, in characters, and its topics.
Group = tuple[int, int, tuple[str, ...]]


@dataclass
class View:
    group: Group            # in the shown text's characters
    seeded: tuple[str, ...]
    spans: list[oracle.Span]


@dataclass
class Shown:
    item: Text
    shown: str
    views: list[View] = field(default_factory=list)


def groups(text: str, trie: protect.Trie, forms: Mapping[str, str],
           allowed: frozenset[str]) -> list[Group]:
    """The topics of `text` a window holding `allowed` may link, grouped
    so that no two groups interact (module doc): the overlapping matches
    of one stretch between markers, and each marker, in text order."""
    out: list[tuple[int, int, set[str]]] = []
    for offset, plain in markers.segments(text):
        found = sorted((beg + offset, end + offset, topic) for beg, end, topic
                       in protect.trie_matches(plain, trie) if topic in allowed)
        for beg, end, topic in found:
            if out and beg < out[-1][1] and out[-1][0] >= offset:
                last = out[-1]
                out[-1] = (last[0], max(last[1], end), last[2] | {topic})
            else:
                out.append((beg, end, {topic}))
    for beg, end, form in markers.explicit(text):
        target = engine_fold(markers.standard_form(form, forms))
        if target in allowed:
            out.append((beg, end, {target}))
    return [(beg, end, tuple(sorted(topics))) for beg, end, topics in sorted(
        out, key=lambda group: group[0])]


def subsets(group: Sequence[str], forced: frozenset[str]) -> list[tuple[str, ...]]:
    """Every set of the group's topics a window may hold: each subset that
    holds the forced ones."""
    free = [topic for topic in group if topic not in forced]
    held = tuple(topic for topic in group if topic in forced)
    return [tuple(sorted(held + chosen)) for size in range(len(free) + 1)
            for chosen in itertools.combinations(free, size)]


def shown_at(position: int, text: str, tokens: Sequence[oracle.Match]) -> int:
    """Where a position of the text falls in its shown form, the explicit
    links `tokens` shown by their names (`link_oracle.displayed`); a
    position inside a link falls at its start."""
    cut = 0
    for begin, end, _topic, explicit in tokens:
        if not explicit or begin >= position:
            break
        if end > position:
            return begin - cut
        cut += (end - begin) - len(text[begin + 1:end - 1].rstrip('\x7f'))
    return position - cut


def display(items: Sequence[Text], trie: protect.Trie, forms: Mapping[str, str],
            written: Mapping[str, str], root: Path | None = None,
            loads: Iterable[tuple[Path, str]] = ()) -> list[Shown]:
    """Each text's shown form and its views (module doc), from one run of
    the driver. `written` gives each topic (engine_fold) as the store
    writes it, the id the engine seeds."""
    plan: list[tuple[Shown, list[tuple[Group, tuple[str, ...]]]]] = []
    asks: dict[tuple[tuple[str, ...], str], int] = {}

    def ask(seeded: tuple[str, ...], text: str) -> None:
        asks.setdefault((seeded, text), len(asks))

    for item in items:
        wanted: list[tuple[Group, tuple[str, ...]]] = []
        ask((), item.text)
        for group in groups(item.text, trie, forms, item.allowed):
            topics = group[2]
            if len(topics) > MOST_TOPICS:
                raise oracle.OracleError(f'{item.context} {item.id}: {len(topics)} topics in one '
                                         f'group ({", ".join(topics)}), more than {MOST_TOPICS}')
            for seeded in subsets(topics, item.forced):
                ask(seeded, item.text)
                wanted.append((group, seeded))
        plan.append((Shown(item, ''), wanted))
    order = list(asks)
    answers = oracle.engine_views(
        forms, [([written.get(topic, topic) for topic in seeded], text)
                for seeded, text in order],
        root, loads)
    out: list[Shown] = []
    for shown, wanted in plan:
        text = shown.item.text
        tokens = answers[asks[((), text)]]
        shown.shown = oracle.displayed(text, tokens, set())[0]
        for (begin, end, topics), seeded in wanted:
            low = shown_at(begin, text, tokens)
            high = shown_at(end, text, tokens)
            if text.startswith('@', begin) and text[end - 1:end] == '#':
                high = low + len(text[begin + 1:end - 1].rstrip('\x7f'))
            _text, spans = oracle.displayed(text, answers[asks[(seeded, text)]], set(seeded))
            shown.views.append(View((low, high, topics), seeded,
                                    [s for s in spans if low <= s[0] < high]))
        out.append(shown)
    return out


def journal_entries(files: Iterable[Iterable[Record]]) -> list[tuple[str, str, str]]:
    """(id, journal, text) of each live journal entry body with a text, the
    engine's last copy of each (a quest name is shown raw:
    protect.links_text)."""
    found: dict[tuple[str, str], tuple[str, str, str]] = {}
    for records in files:
        current = ''
        for rec in records:
            if rec.get('type') == 'Dialogue':
                current = str(rec.get('id') or '')
                continue
            if rec.get('type') != 'DialogueInfo':
                continue
            key = (engine_fold(current), engine_fold(str(rec.get('id') or '')))
            kind = (rec.get('data') or {}).get('dialogue_type')
            text = rec.get('text')
            if (align.deleted(rec) or kind != 'Journal' or not isinstance(text, str) or not text
                    or not protect.links_text('DialogueInfo', kind, rec.get('quest_state'))):
                found.pop(key, None)
                continue
            found[key] = (str(rec.get('id') or ''), current, text)
    return list(found.values())


def texts(side: topic_graph.Side, lines: Iterable[topic_graph.Line],
          learned: Mapping[str, set[str]],
          journals: Iterable[tuple[str, str, str]]) -> list[Text]:
    """The texts of the report: each live spoken line in the dialogue
    window and on the journal's topic page, and each journal entry.
    `learned` gives the topics each text teaches (the discovery search)."""
    every = frozenset(side.names)
    out: list[Text] = []
    for line in lines:
        if not line.live or not line.text:
            continue
        allowed = frozenset(topic for topic in candidates(line.text, side)
                            if topic in every and side.answers(topic, line.who, cells=True))
        creature = line.who['speaker_id'] in side.actors.creatures
        forced = frozenset() if creature else frozenset(
            topic for topic in learned.get(line.text, set()) & allowed if side.always(topic))
        out.append(Text(DIALOGUE, line.id, line.topic, line.text, allowed, forced))
        out.append(Text(PAGE, line.id, line.topic, line.text, every))
    for iid, journal, text in journals:
        out.append(Text(JOURNAL, iid, journal, text, every))
    return out


def candidates(text: str, side: topic_graph.Side) -> set[str]:
    """The topics the copy's keyword walk finds anywhere in `text`, and its
    markers' targets: a superset of what any window links there."""
    found = {topic for _offset, plain in markers.segments(text)
             for _b, _e, topic in protect.trie_matches(plain, side.trie())}
    found |= {engine_fold(markers.standard_form(form, side.forms))
              for _b, _e, form in markers.explicit(text)}
    return found


def build(layout: Tree, layer: str,
          contexts: frozenset[str] = frozenset({DIALOGUE, PAGE, JOURNAL})) -> list[Shown]:
    """The report's rows for the layer's game (module doc), of the texts
    in `contexts` alone."""
    files = merge_order.files(layout, layer)
    item = layout.layer(layer)
    own = files[-1:] if item.mod is not None else files[len(layout.masters(layer)):]
    side, lines = oracle_check.copy_game(layout, layer)
    live = oracle_check.store(file.records for file in files)
    written = {protect.engine_fold(name): name for name, kind in live.values() if kind == 'Topic'}
    topics = set(written)
    forms = phrase_forms.forms(layer)
    loads = oracle_check.loads(layout, layer)
    spoken = list(dict.fromkeys(line.text for line in lines if line.live and line.text))
    learned_matches = oracle.engine_matches([name for name, _kind in live.values()], forms,
                                            spoken, layout.root, loads)
    learned = {text: {m[2] for m in oracle.acted_on(found, topics)}
               for text, found in zip(spoken, learned_matches)}
    items = [text for text in texts(side, lines, learned,
                                    journal_entries(file.records for file in own))
             if text.context in contexts]
    return display(items, side.trie(), forms, written, layout.root, loads)


def rows(found: Iterable[Shown]) -> Iterable[list[str]]:
    """The report's rows (module doc)."""
    for shown in found:
        item = shown.item
        yield [item.context, item.id, item.topic, '', '', '', align.esc(shown.shown)]
        for view in shown.views:
            low, high, topics = view.group
            yield [item.context, item.id, item.topic, f'{low}-{high} ' + ';'.join(topics),
                   ';'.join(view.seeded),
                   ' '.join(f'{b}-{e}:{t}' for b, e, t in view.spans), '']


COLUMNS = ('context', 'id', 'topic', 'group', 'view', 'spans', 'shown')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    parser.add_argument('--out', type=Path, help='the report (default: '
                        'tmp/<layer>/link-oracle/displayed.tsv)')
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    out = args.out or layout.tmp(layer) / 'link-oracle' / 'displayed.tsv'
    found = build(layout, layer)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', encoding='utf-8') as stream:
        stream.write('\t'.join(COLUMNS) + '\n')
        for row in rows(found):
            stream.write('\t'.join(row) + '\n')
    count = {context: sum(1 for s in found if s.item.context == context)
             for context in (DIALOGUE, PAGE, JOURNAL)}
    views = [view for s in found for view in s.views]
    group_count = len({(s.item.context, s.item.id, s.item.topic, v.group)
                       for s in found for v in s.views})
    print(f'displayed: {len(found)} texts ({count[DIALOGUE]} dialogue, {count[PAGE]} page, '
          f'{count[JOURNAL]} journal), {group_count} groups, {len(views)} views, '
          f'{sum(len(v.spans) for v in views)} spans -> {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
