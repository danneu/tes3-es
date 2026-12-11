#!/usr/bin/env python3
"""The links each line should show once every topic links by markup.

Usage:
    python3 -m tools.links.expected prepare [--layer ID]... --out DIR [--size N]
        [--kind KIND]... [--start N]
    python3 -m tools.links.expected import --dir DIR
    python3 -m tools.links.expected check [--layer ID]
    python3 -m tools.links.expected forms
    python3 -m tools.links.expected mechanical --layer ID --out TSV

Scaffolding for docs/plans/impl/261210-2200-core-markup-links.md: this
module and the layers' `links-verdicts.tsv` are deleted after C7. They hold
PO1's expectation, built from the text of the frozen commit `FROZEN` and
independent of the marker generator: the Spanish spans each spoken line and
journal entry should link, and their targets. The flip's displayed links
(tools/links/displayed.py) must equal it. docs/links.md#the-expected-links
holds the rules; this module holds the code.

The expectation has two parts. The mechanical part follows from the frozen
game by rule (`classify`): it is recomputed, never committed, and cached
under tmp/ by the frozen commit and this file's bytes (`mechanical`). The
residue, the occurrences the rule cannot settle, an Opus judge settled; its
verdicts are each layer's committed `links-verdicts.tsv`.

`prepare` classifies each layer's game, caches its mechanical part, and
writes the residue, one item per distinct question, to DIR/batches/NNN.json
with each item's `just ctx` output. It refuses a tree whose layers differ
from `FROZEN` beyond comment lines (`frozen_drift`).

`import` validates every DIR/batches/NNN.out.json against its batch
(`apply_verdicts`) and writes each layer's `links-verdicts.tsv`. A missing
or malformed verdict stops it before any file is written.

`check` merges a layer's mechanical part and verdicts and holds them to the
tree (`check_rows`): each row names a live spoken line or journal entry of
the layer, reads its `word` at its place in the shown text and names a live
topic; no two rows of a text overlap; every residue place has a verdict and
every verdict a residue place (`coverage`).

`forms` writes the root layer's `link-forms.tsv`, the marker form of each
word and topic every layer's expected links use (`registry`), and `check`
holds each link to it: some marker in it opens the link's topic, and no
shipped `.top` row maps one of its keys elsewhere.

`mechanical` writes one layer's cache; `mechanical` itself runs it in a
worktree of `FROZEN` once the tree's layers have moved on (`frozen_build`).

Summaries:
    expected prepare: L layers, R mechanical rows, I items in B batches (N residue
      places covered) -> DIR
    expected import: R rows (J links, K none) in L tables
    expected forms: N links, R rows over W words (P plain, V with DELs, at most D) -> PATH
    expected check <layer>: N problems (M mechanical rows, V verdict rows)
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.layout import Tree as Layout, tree
from tools.tree import align, markers, protect
from tools.tree.fold import engine_fold

Record = dict[str, Any]

# The commit whose text the expectation reads: the parent of C1. C1 and C2
# change no record (`frozen_drift` proves it for a tree that still equals it).
FROZEN = 'b4abe482040fed4e2af5caa169781ff2560929c1'
COLUMNS = ('kind', 'context', 'id', 'dialogue', 'begin', 'end', 'word', 'topic', 'note')
# A verdict table holds LINK and NONE rows; the mechanical cache LINK rows
# and a RESIDUE row per place the judge settles.
LINK, NONE, RESIDUE = 'link', 'none', 'residue'
DIALOGUE, JOURNAL = 'dialogue', 'journal'
# The residue kinds (`classify`).
REPEAT, ES_ONLY, NOT_CARRIED, PREFIX = 'repeat', 'es-only', 'not-carried', 'prefix'
KINDS = (REPEAT, ES_ONLY, NOT_CARRIED, PREFIX)
BATCH_SIZE = 50
# How much of an item's `just ctx` output a batch carries.
CTX_CHARS = 6000
HEADER = """\
# The judge's verdicts on this layer's expected links (docs/links.md#the-expected-links,
# PO1 of docs/plans/impl/261210-2200-core-markup-links.md; scaffolding, deleted
# after C7). Written by `python3 -m tools.links.expected import`; the mechanical
# rows are recomputed from commit {frozen}. `begin` and `end` count characters of
# the shown text (markers shown as their names). A `none` row links nothing.
"""


FORM_COLUMNS = ('form', 'dels', 'target')
FORM_HEADER = """\
# The marker forms of every layer's expected links (docs/links.md#the-expected-links;
# scaffolding, deleted after C7). Written by `python3 -m tools.links.expected forms`.
# `@<form><dels DEL bytes>#` opens `target`: OpenMW looks the form up with each
# trailing DEL as "*" and shows it without them. A form whose own id is the
# topic it opens, with no DEL, needs no row.
"""
# A marker's pseudo-asterisk (tools/tree/markers.py#PSEUDO_ASTERISK), spelt
# here: `frozen_build` runs this file with the frozen commit's tools, whose
# markers module predates it, so `classify` uses only names that one has.
DEL = '\x7f'
# The files `frozen_drift` ignores: the expectation's, not the game's.
SCAFFOLDING = frozenset({'links-verdicts.tsv', 'link-forms.tsv'})


class ExpectedError(Exception):
    """A table, a batch or a verdict that cannot stand."""


# --- the shown text --------------------------------------------------------


@dataclass(frozen=True)
class Shown:
    """A text as the window shows it: each marker `@form#` by its form."""
    raw: str
    text: str
    # (raw begin, raw end, shown begin, shown end) of each marker.
    tokens: tuple[tuple[int, int, int, int], ...]

    def at(self, raw: int) -> int:
        """Where a raw position outside every marker falls in `text`."""
        cut = 0
        for begin, end, shown_begin, shown_end in self.tokens:
            if begin >= raw:
                break
            cut += (end - begin) - (shown_end - shown_begin)
        return raw - cut


def render(raw: str) -> Shown:
    """`raw` with each marker shown by its name, its pseudo-asterisks
    dropped (tools/links/link_oracle.py#displayed)."""
    parts: list[str] = []
    tokens: list[tuple[int, int, int, int]] = []
    at = size = 0
    for begin, end, _form in markers.explicit(raw):
        name = raw[begin + 1:end - 1].rstrip(DEL)
        parts.append(raw[at:begin])
        size += begin - at
        tokens.append((begin, end, size, size + len(name)))
        parts.append(name)
        size += len(name)
        at = end
    parts.append(raw[at:])
    return Shown(raw, ''.join(parts), tuple(tokens))


@dataclass(frozen=True)
class Occurrence:
    """One place a topic may link, in the shown text: a marker's name, or a
    plain match run on to the end of its word (D2)."""
    begin: int
    end: int
    word: str
    topic: str          # engine_fold
    explicit: bool = False


def occurrences(shown: Shown, topics: set[str], trie: protect.Trie,
                forms: Mapping[str, str]) -> list[Occurrence]:
    """The occurrences of `topics` in the text: its markers that open one
    of them, and the plain matches of the copy's keyword walk among them
    alone, the longest winning an overlap (protect.resolve_overlaps). Only
    those topics count: after the flip nothing else matches plainly."""
    raw = shown.raw
    found: list[tuple[int, int, str]] = []
    for offset, plain in markers.segments(raw):
        found += [(begin + offset, end + offset, topic) for begin, end, topic
                  in protect.trie_matches(plain, trie) if topic in topics]
    out: list[Occurrence] = []
    for begin, end, topic in protect.resolve_overlaps(found):
        stop = end
        while stop < len(raw) and raw[stop].isalnum():
            stop += 1
        low, high = shown.at(begin), shown.at(begin) + (stop - begin)
        out.append(Occurrence(low, high, shown.text[low:high], topic))
    by_raw = {(b, e): (sb, se) for b, e, sb, se in shown.tokens}
    for begin, end, form in markers.explicit(raw):
        topic = engine_fold(markers.standard_form(form, forms))
        if topic in topics:
            low, high = by_raw[(begin, end)]
            out.append(Occurrence(low, high, shown.text[low:high], topic, True))
    return sorted(out, key=lambda o: o.begin)


def word_spans(text: str, word: str) -> list[tuple[int, int]]:
    """Each place `word` stands in `text` as whole words: no letter or
    digit on either side."""
    out: list[tuple[int, int]] = []
    start = text.find(word)
    while word and start >= 0:
        end = start + len(word)
        if ((start == 0 or not text[start - 1].isalnum())
                and (end == len(text) or not text[end].isalnum())):
            out.append((start, end))
        start = text.find(word, start + 1)
    return out


# --- the texts ---------------------------------------------------------------

Key = tuple[str, str, str]      # (context, engine_fold id, engine_fold dialogue)


def live_texts(files: Iterable[Iterable[Record]]) -> dict[Key, tuple[str, str, str]]:
    """Each live spoken line and journal entry body with a text, the last
    copy winning: key -> (id, dialogue, raw text). A quest name is no
    journal entry (protect.links_text)."""
    out: dict[Key, tuple[str, str, str]] = {}
    for records in files:
        current = ''
        for rec in records:
            if rec.get('type') == 'Dialogue':
                current = str(rec.get('id') or '')
                continue
            if rec.get('type') != 'DialogueInfo':
                continue
            kind = (rec.get('data') or {}).get('dialogue_type')
            context = (DIALOGUE if kind in markers.MARKED_KINDS else
                       JOURNAL if kind == 'Journal' else None)
            if context is None:
                continue
            iid = str(rec.get('id') or '')
            key = (context, engine_fold(iid), engine_fold(current))
            text = rec.get('text')
            if align.deleted(rec) or not isinstance(text, str) or not text or (
                    context == JOURNAL and not protect.links_text(
                        'DialogueInfo', kind, rec.get('quest_state'))):
                out.pop(key, None)
                continue
            out[key] = (iid, current, text)
    return out


# --- the game ---------------------------------------------------------------


@dataclass
class Game:
    """A layer's link model, as `linkmap check` reads it (tools/links/linkmap.py):
    its tree and manifest, the keys (engine_fold id, dialogue) of the lines
    the layer's own plugins hold (None: every line), and its own journal
    entries with their English."""
    layer: str
    tree: Any                     # linkmap.Tree
    manifest: Any                 # linkmap.Manifest
    own: set[tuple[str, str]] | None
    journals: list[tuple[str, str, str]]
    en_text: dict[str, str]       # engine_fold info id -> English text


def load_game(layout: Layout, layer: str) -> Game:
    """`Game` of a layer: a translation layer's as `linkmap check` loads it,
    a mod layer's as `linkmap check --layer` does (`mod_problems`)."""
    from tools.links import linkmap
    if layout.layer(layer).mod is None:
        src = [str(d) for item in layout.ancestry(layer) for d in layout.plugin_dirs(item.id)]
        en = [str(layout.english(m)) for m in layout.masters(layer)]
        registry = align.read_topics(layout.place(layer, 'topics'))
        model = linkmap.load_tree(str(layout.aligned(layer)), src, en, registry)
        manifest = linkmap.Manifest(linkmap.read_map(linkmap.default_map(layer)))
        own_files = [align.read_json(path) for path in align.src_paths(src)]
        en_records: Iterable[Record] = (rec for path in en for rec in align.read_json(path))
        own: set[tuple[str, str]] | None = None
    else:
        from tools.mods import generate
        game = linkmap.mod_game(layer, answers=False, strict=False)
        model = linkmap.load_files_tree(
            game.aligned, game.src_dirs, game.en_paths, game.en_files, game.es_files,
            game.registry, linkmap.GameEnglish(game.en_files, game.pairs), game.twins,
            None, game.keywords, game.forms,
            placed=linkmap.placements(linkmap.world_files(layer)))
        manifest = game.manifest
        built = generate.read_built(layout, layer, world=False)
        own_files = [built]
        en_records = (rec for records in game.en_files for rec in records)
        own = set(info_keys(built))
    en_text = {engine_fold(str(rec.get('id') or '')): str(rec.get('text') or '')
               for rec in en_records if rec.get('type') == 'DialogueInfo'}
    journals = [value for key, value in live_texts(own_files).items() if key[0] == JOURNAL]
    return Game(layer, model, manifest, own, journals, en_text)


def info_keys(records: Iterable[Record]) -> Iterator[tuple[str, str]]:
    """(engine_fold id, engine_fold dialogue) of each DialogueInfo."""
    current = ''
    for rec in records:
        if rec.get('type') == 'Dialogue':
            current = str(rec.get('id') or '')
        elif rec.get('type') == 'DialogueInfo':
            yield engine_fold(str(rec.get('id') or '')), engine_fold(current)


# --- classify ---------------------------------------------------------------


@dataclass(frozen=True)
class Where:
    layer: str
    context: str
    id: str
    dialogue: str

    def key(self) -> Key:
        return (self.context, engine_fold(self.id), engine_fold(self.dialogue))


@dataclass
class Row:
    kind: str
    where: Where
    begin: int | None
    end: int | None
    word: str
    topic: str          # as the store writes it (an English id on a not-carried RESIDUE)
    note: str = ''

    def fields(self) -> list[str]:
        return [self.kind, self.where.context, self.where.id, self.where.dialogue,
                '' if self.begin is None else str(self.begin),
                '' if self.end is None else str(self.end), self.word, self.topic, self.note]


@dataclass
class Residue:
    """One occurrence set a judge settles: the occurrences of `topic` the
    Spanish has more of than the English (REPEAT), those of a topic the
    English line does not link (ES_ONLY), a journal's occurrences whose
    word only starts with the topic id (PREFIX), or an English journal link
    no Spanish occurrence carries (NOT_CARRIED: `topic` is the English id,
    `targets` its live Spanish partners)."""
    kind: str
    where: Where
    topic: str
    targets: list[str]
    shown: str
    en: str
    en_count: int
    candidates: list[Occurrence]
    fixed: list[Occurrence] = field(default_factory=list)

    def key(self) -> tuple[str, str, str, str, str]:
        """What makes two residues one judge item: the same question on the
        same texts."""
        return (self.kind, self.where.context, self.shown, self.en, engine_fold(self.topic))


@dataclass
class Split:
    rows: list[Row] = field(default_factory=list)
    residue: list[Residue] = field(default_factory=list)
    stats: collections.Counter[str] = field(default_factory=collections.Counter)

    def places(self) -> list[Row]:
        """A RESIDUE row per residue, the mechanical cache's record of what
        the verdicts must cover."""
        return [Row(RESIDUE, r.where, None, None, '', r.topic, '|'.join(r.targets))
                for r in self.residue]


def classify(game: Game) -> Split:
    """The layer's mechanical rows and residue.

    A spoken line: for each topic a `link` row of the manifest declares
    (self-echo and accidents never have one), its occurrences against the
    English line's links to the paired English topics. As many or fewer
    occurrences than English links are mechanical, every one linking (D3);
    more go to the judge (REPEAT), and so does a link the English line does
    not make (ES_ONLY). A journal entry: the same count for each topic it
    holds, but a topic the English entry does not link links nowhere (D6),
    an occurrence whose word only starts with the id goes to the judge
    (PREFIX), and an English whole-word link no Spanish occurrence carries
    goes to the judge (NOT_CARRIED) when a live Spanish partner exists."""
    from tools.links import linkmap
    model = game.tree
    names = model.spanish.names
    trie = model.spanish.trie()
    forms = model.spanish.forms
    out = Split()
    seen: set[tuple[str, str]] = set()
    for view in model.views:
        line = view.line
        key = (engine_fold(line.id), engine_fold(line.topic))
        if not line.live or not line.text or key in seen:
            continue
        if game.own is not None and key not in game.own:
            continue
        seen.add(key)
        rows = game.manifest.for_line(line.id, line.topic, view.sibling)
        intent = {engine_fold(r.topic) for r in rows if r.kind == linkmap.LINK}
        if not intent:
            continue
        out.stats['dialogue lines'] += 1
        shown = render(line.text)
        found = occurrences(shown, intent, trie, forms)
        english = model.english.matches(view.en_text or '')
        where = Where(game.layer, DIALOGUE, line.id, line.topic)
        sort(out, where, shown, view.en_text or '', found, english, model.paired, names,
             DIALOGUE)
    every = set(names)
    en_names = model.english.names
    for iid, journal, text in game.journals:
        out.stats['journal entries'] += 1
        shown = render(text)
        en_text = game.en_text.get(engine_fold(iid), '')
        found = occurrences(shown, every, trie, forms)
        english = model.english.matches(en_text)
        where = Where(game.layer, JOURNAL, iid, journal)
        carried = sort(out, where, shown, en_text, found, english, model.paired, names, JOURNAL)
        whole = {topic for _b, _e, topic in protect.whole_word_only(en_text, english)}
        for en_topic in sorted(whole - carried):
            partners = [names[t] for t in model.es_of.get(en_topic, []) if t in names]
            if not partners:
                out.stats['journal English links with no Spanish topic'] += 1
                continue
            out.residue.append(Residue(NOT_CARRIED, where, en_names.get(en_topic, en_topic),
                                       sorted(partners), shown.text, en_text, sum(
                                           1 for m in english if m[2] == en_topic),
                                       [], expected_of(out, where)))
    return out


def sort(out: Split, where: Where, shown: Shown, en_text: str, found: list[Occurrence],
         english: list[protect.Match], paired: Any, names: Mapping[str, str],
         context: str) -> set[str]:
    """`classify`'s count for one text; the English topics its mechanical
    occurrences carry."""
    by: dict[str, list[Occurrence]] = collections.defaultdict(list)
    for occ in found:
        by[occ.topic].append(occ)
    carried: set[str] = set()
    pending: list[Residue] = []
    for topic, mine in sorted(by.items()):
        partners = paired(topic)
        en_count = sum(1 for m in english if m[2] in partners)
        written = names.get(topic, topic)
        if en_count == 0:
            if context == JOURNAL:
                out.stats['journal Spanish-only occurrences (D6)'] += len(mine)
                continue
            pending.append(Residue(ES_ONLY, where, written, [written], shown.text, en_text,
                                   0, mine))
            continue
        carried |= partners
        if len(mine) > en_count:
            pending.append(Residue(REPEAT, where, written, [written], shown.text, en_text,
                                   en_count, mine))
            continue
        # A journal has no manifest to say a prefix match is meant: a word
        # that only starts with the id may be another word ("Marandus" for
        # Mara where that topic is not live), so the judge reads it (PREFIX).
        prefix = [occ for occ in mine if context == JOURNAL and not occ.explicit
                  and engine_fold(occ.word) != topic]
        if prefix:
            pending.append(Residue(PREFIX, where, written, [written], shown.text, en_text,
                                   en_count, prefix))
            mine = [occ for occ in mine if occ not in prefix]
        out.stats[f'{context} mechanical occurrences'] += len(mine)
        out.rows += [Row(LINK, where, occ.begin, occ.end, occ.word, written) for occ in mine]
    for item in pending:
        item.fixed = expected_of(out, where)
        out.residue.append(item)
    return carried


def expected_of(out: Split, where: Where) -> list[Occurrence]:
    """The mechanical occurrences already settled in the text at `where`."""
    return [Occurrence(r.begin or 0, r.end or 0, r.word, r.topic)
            for r in out.rows if r.where == where and r.begin is not None]


# --- the mechanical cache ---------------------------------------------------


def frozen_drift(layout: Layout) -> list[str]:
    """The layer files whose content differs from `FROZEN` in
    more than comment lines (`#`), the working tree and its untracked files
    included; the
    expectation's own tables (`SCAFFOLDING`) are no part of the game."""
    done = subprocess.run(['git', 'diff', '-U0', FROZEN, '--', 'layers'], cwd=layout.root,
                          capture_output=True, text=True, check=True)
    drift: list[str] = []
    path = ''
    for line in done.stdout.splitlines():
        if line.startswith('+++ ') or line.startswith('--- '):
            if line.startswith('+++ '):
                path = line[6:] if line.startswith('+++ b/') else line[4:]
            continue
        if Path(path).name in SCAFFOLDING:
            continue
        if line[:1] in '+-' and not line[1:].startswith('#') and path not in drift:
            drift.append(path)
    others = subprocess.run(['git', 'ls-files', '--others', '--exclude-standard', '--', 'layers'],
                            cwd=layout.root, capture_output=True, text=True, check=True)
    drift += [path for path in others.stdout.splitlines()
              if Path(path).name not in SCAFFOLDING and path not in drift]
    return drift


def generator_key() -> str:
    """The cache key: the frozen commit and this file's bytes."""
    return hashlib.sha256(FROZEN.encode() + Path(__file__).read_bytes()).hexdigest()[:16]


def cache_path(layout: Layout, layer: str) -> Path:
    return layout.tmp(layer) / 'links-expected' / f'mechanical-{generator_key()}.tsv'


def write_rows(path: Path, rows: Iterable[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ['\t'.join(COLUMNS)] + ['\t'.join(row.fields()) for row in rows]
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def mechanical(layout: Layout, layer: str) -> list[Row]:
    """The layer's mechanical rows and residue places (`Split.places`): the
    cache when it exists; else `classify` over the tree while its layers
    still equal `FROZEN`; else `frozen_build`."""
    path = cache_path(layout, layer)
    if not path.exists():
        if frozen_drift(layout):
            frozen_build(layout, layer, path)
        else:
            split = classify(load_game(layout, layer))
            write_rows(path, split.rows + split.places())
    return read_rows(path, layer, (LINK, RESIDUE), note=False)


def frozen_build(layout: Layout, layer: str, out: Path) -> None:
    """Write the cache from a worktree of `FROZEN` (tmp/frozen/<ref>/), made
    once: this file is copied in, `references/` (the OpenMW checkout and the
    pinned mod sources, which git ignores) linked to the checkout's, the
    layer's game built there (`just align`, or `just build` for a mod layer,
    which needs MW_DATA), and `mechanical` run there with that tree's tools.
    One lock holds it all, so parallel checks neither make the worktree
    twice nor build in it at once."""
    import fcntl
    frozen = layout.root / 'tmp' / 'frozen'
    frozen.mkdir(parents=True, exist_ok=True)
    work = frozen / FROZEN[:12]
    with open(frozen / f'{FROZEN[:12]}.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (work / '.git').exists():
            subprocess.run(['git', 'worktree', 'add', '--force', '--detach', str(work), FROZEN],
                           cwd=layout.root, check=True)
        references = layout.root / 'references'
        link = work / 'references'
        if references.exists() and not link.exists():
            link.symlink_to(references.resolve())
        shutil.copyfile(__file__, work / 'tools' / 'links' / 'expected.py')
        env = {k: v for k, v in os.environ.items() if k != 'TES3ES_BUILD_LOCK'}
        recipe = 'build' if layout.layer(layer).mod is not None else 'align'
        subprocess.run(['just', recipe, layer], cwd=work, env=env, check=True)
        subprocess.run([sys.executable, '-m', 'tools.links.expected', 'mechanical', '--layer',
                        layer, '--out', str(out)], cwd=work, env=env, check=True)


# --- prepare ----------------------------------------------------------------


def judge_items(residue: Sequence[Residue]) -> list[dict[str, Any]]:
    """The residue as judge items: one per distinct `Residue.key`, each
    naming every place it covers."""
    groups: dict[tuple[str, ...], list[Residue]] = {}
    for item in residue:
        groups.setdefault(item.key(), []).append(item)
    out: list[dict[str, Any]] = []
    for group in groups.values():
        first = group[0]
        out.append({
            'kind': first.kind, 'context': first.where.context, 'topic': first.topic,
            'targets': first.targets, 'es': first.shown, 'en': first.en,
            'en_count': first.en_count,
            'candidates': [{'n': n, 'begin': o.begin, 'end': o.end, 'word': o.word}
                           for n, o in enumerate(first.candidates, 1)],
            'fixed': [{'begin': o.begin, 'end': o.end, 'word': o.word, 'topic': o.topic}
                      for o in first.fixed],
            'where': [vars(item.where) for item in group]})
    out.sort(key=lambda i: (i['where'][0]['layer'], i['context'], i['kind'],
                            i['where'][0]['dialogue'].lower(), i['where'][0]['id']))
    return out


def ctx_texts(layout: Layout, layer: str, ids: Sequence[str]) -> dict[str, list[str]]:
    """`just ctx` output for each DialogueInfo id of a layer, in one run:
    id (lowercase) -> the sections whose header names it."""
    if not ids:
        return {}
    args = [sys.executable, '-m', 'tools.edit.ctx', '--layer', layer, '--no-twins']
    for iid in ids:
        args += ['DialogueInfo', iid]
    done = subprocess.run(args, cwd=layout.root, capture_output=True, text=True)
    if done.returncode != 0:
        raise ExpectedError(f'just ctx failed for {layer}: {done.stderr.strip()[-500:]}')
    out: dict[str, list[str]] = collections.defaultdict(list)
    wanted = {iid.lower() for iid in ids}
    for section in ('\n' + done.stdout).split('\n== ')[1:]:
        header = section.split('\n', 1)[0]
        for token in header.replace(':', ' ').split():
            if token.lower() in wanted:
                out[token.lower()].append('== ' + section.rstrip())
                break
    return out


def attach_ctx(layout: Layout, items: list[dict[str, Any]]) -> list[str]:
    """Each item's `ctx`: the `just ctx` section of its first place. The
    items whose line `just ctx` found no section for, as `layer id`."""
    by_layer: dict[str, list[str]] = collections.defaultdict(list)
    for item in items:
        first = item['where'][0]
        by_layer[first['layer']].append(first['id'])
    missing: list[str] = []
    for layer, ids in by_layer.items():
        found = ctx_texts(layout, layer, sorted(set(ids)))
        for item in items:
            first = item['where'][0]
            if first['layer'] != layer:
                continue
            sections = found.get(first['id'].lower(), [])
            pick = next((s for s in sections if first['dialogue'].lower()
                         in s.split('\n', 1)[0].lower()), sections[0] if sections else '')
            if not pick:
                missing.append(f'{layer} {first["id"]}')
            item['ctx'] = pick[:CTX_CHARS]
    return missing


def layers_of(layout: Layout, asked: Sequence[str]) -> list[str]:
    """The layers asked for, else every layer whose game has lines of its own."""
    from tools.links import linkmap
    if asked:
        return [layout.layer(name).id for name in asked]
    return [item.id for item in layout.ordered()
            if item.mod is None or linkmap.speaks(item.id)]


def prepare(layout: Layout, layers: Sequence[str], out: Path, size: int,
            kinds: Sequence[str] = KINDS, start: int = 1) -> int:
    """Classify, cache, and write the residue of `kinds` as batches from
    number `start`. A later run for a new kind keeps the batches before
    `start`, once their places are proved the same residue (`same_batches`)."""
    if size < 1 or start < 1:
        print('expected prepare: --size and --start must be positive', file=sys.stderr)
        return 2
    drift = frozen_drift(layout)
    if drift:
        print('expected: the layers differ from the frozen commit ' + FROZEN[:8]
              + ' beyond comments: ' + ', '.join(drift), file=sys.stderr)
        return 2
    rows = 0
    residue: list[Residue] = []
    for layer in layers:
        split = classify(load_game(layout, layer))
        write_rows(cache_path(layout, layer), split.rows + split.places())
        rows += len(split.rows)
        residue += split.residue
        print(f'expected prepare {layer}: {len(split.rows)} mechanical rows, '
              f'{len(split.residue)} residue; ' + ', '.join(
                  f'{n} {k}' for k, n in sorted(split.stats.items())), file=sys.stderr)
    batches = out / 'batches'
    batches.mkdir(parents=True, exist_ok=True)
    kept = [path for path in sorted(batches.glob('[0-9][0-9][0-9].json'))
            if int(path.stem) < start]
    if start > 1:
        faults = same_batches(kept, [r for r in residue if r.kind not in kinds])
        if faults:
            print('expected prepare: the kept batches no longer match the residue:\n'
                  + '\n'.join(faults[:20]), file=sys.stderr)
            return 1
    items = judge_items([r for r in residue if r.kind in kinds])
    last = start + (len(items) + size - 1) // size - 1
    if last > 999:
        print(f'expected prepare: batch {last} would need a fourth digit', file=sys.stderr)
        return 2
    try:
        missing = attach_ctx(layout, items)
    except ExpectedError as err:
        print(f'expected prepare: {err}', file=sys.stderr)
        return 1
    if missing:
        print('expected prepare: just ctx found no section for: ' + ', '.join(missing),
              file=sys.stderr)
        return 1
    # A batch rewritten from `start` on asks new questions under the old
    # item names, so its old answers go with it.
    for old in [*batches.glob('[0-9][0-9][0-9].json'), *batches.glob('[0-9][0-9][0-9].out.json')]:
        if int(old.name[:3]) >= start:
            old.unlink()
    count = 0
    for number, begin in enumerate(range(0, len(items), size), start):
        chunk = items[begin:begin + size]
        for k, item in enumerate(chunk, 1):
            item['item'] = f'{number:03d}-{k:02d}'
        (batches / f'{number:03d}.json').write_text(json.dumps(
            {'batch': f'{number:03d}', 'frozen': FROZEN, 'items': chunk},
            ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        count += 1
    covered = sum(len(item['where']) for item in items)
    print(f'expected prepare: {len(layers)} layers, {rows} mechanical rows, '
          f'{len(items)} items in {count} batches from {start:03d} ({covered} residue places '
          f'covered) -> {out}')
    return 0


def same_batches(paths: Sequence[Path], residue: Sequence[Residue]) -> list[str]:
    """Why the batches at `paths` do not hold exactly `residue`'s places,
    kind by kind."""
    def place(kind: str, where: Mapping[str, str], topic: str) -> tuple[str, ...]:
        return (kind, where['layer'], where['context'], engine_fold(where['id']),
                engine_fold(where['dialogue']), engine_fold(topic))
    have: set[tuple[str, ...]] = set()
    for path in paths:
        for item in json.loads(path.read_text(encoding='utf-8'))['items']:
            have |= {place(item['kind'], where, item['topic']) for where in item['where']}
    want = {place(r.kind, vars(r.where), r.topic) for r in residue}
    return ([f'missing from the batches: {p}' for p in sorted(want - have)]
            + [f'no longer residue: {p}' for p in sorted(have - want)])


# --- import -----------------------------------------------------------------


def verdict_rows(item: dict[str, Any], verdict: Any) -> list[Row]:
    """The rows one verdict gives every place of its item, or the reason it
    is malformed (ExpectedError)."""
    name = item['item']
    if not isinstance(verdict, dict):
        raise ExpectedError(f'{name}: the verdict is not an object')
    reason = verdict.get('reason')
    if not isinstance(reason, str) or not reason.strip() or '\n' in reason or '\t' in reason:
        raise ExpectedError(f'{name}: the verdict needs a one-line reason')
    links = verdict.get('links')
    if not isinstance(links, list):
        raise ExpectedError(f'{name}: "links" must be a list (empty for none)')
    text = item['es']
    spans: list[tuple[int, int, str]] = []
    candidates = {c['n']: c for c in item['candidates']}
    for link in links:
        if not isinstance(link, dict):
            raise ExpectedError(f'{name}: a link is not an object')
        if item['kind'] in (REPEAT, ES_ONLY, PREFIX):
            n = link.get('candidate')
            if set(link) != {'candidate'} or n not in candidates:
                raise ExpectedError(f'{name}: a link names a candidate by its "n" '
                                    f'({sorted(candidates)}), and nothing else')
            spans.append((candidates[n]['begin'], candidates[n]['end'], item['topic']))
            continue
        word, nth, target = link.get('word'), link.get('nth', 1), link.get('target')
        if set(link) - {'word', 'nth', 'target'} or not isinstance(word, str):
            raise ExpectedError(f'{name}: a link gives "word", "nth" and "target"')
        places = word_spans(text, word)
        if not isinstance(nth, int) or not 1 <= nth <= len(places):
            raise ExpectedError(f'{name}: "{word}" stands as whole words {len(places)} times, '
                                f'not {nth!r}')
        targets = {engine_fold(t): t for t in item['targets']}
        if not isinstance(target, str) or engine_fold(target) not in targets:
            raise ExpectedError(f'{name}: target {target!r} is not one of {item["targets"]}')
        spans.append((*places[nth - 1], targets[engine_fold(target)]))
    taken = [(f['begin'], f['end']) for f in item['fixed']]
    for begin, end, _topic in sorted(spans):
        if any(begin < e and b < end for b, e in taken):
            raise ExpectedError(f'{name}: the link "{text[begin:end]}" overlaps another')
        taken.append((begin, end))
    out: list[Row] = []
    note = reason.strip()
    for place in item['where']:
        where = Where(**place)
        if not spans:
            out.append(Row(NONE, where, None, None, '', item['targets'][0], note))
        out += [Row(LINK, where, begin, end, text[begin:end], topic, note)
                for begin, end, topic in sorted(spans)]
    return out


def apply_verdicts(directory: Path) -> list[Row]:
    """The rows of every batch in `directory`, each batch's `.out.json`
    checked whole; ExpectedError names every fault."""
    faults: list[str] = []
    rows: list[Row] = []
    for path in sorted((directory / 'batches').glob('[0-9][0-9][0-9].json')):
        batch = json.loads(path.read_text(encoding='utf-8'))
        answer = path.with_name(path.stem + '.out.json')
        if not answer.exists():
            faults.append(f'{answer.name}: missing')
            continue
        try:
            given = json.loads(answer.read_text(encoding='utf-8'))
        except json.JSONDecodeError as err:
            faults.append(f'{answer.name}: not JSON ({err})')
            continue
        verdicts = given.get('items') if isinstance(given, dict) else None
        if not isinstance(verdicts, list):
            faults.append(f'{answer.name}: no "items" list')
            continue
        by_item: dict[str, Any] = {}
        for verdict in verdicts:
            name = verdict.get('item') if isinstance(verdict, dict) else None
            if not isinstance(name, str) or name in by_item:
                faults.append(f'{answer.name}: a verdict with no item or a repeated one '
                              f'({name!r})')
                continue
            by_item[name] = verdict
        names = {item['item'] for item in batch['items']}
        faults += [f'{answer.name}: {name}: no such item' for name in sorted(set(by_item) - names)]
        for item in batch['items']:
            if item['item'] not in by_item:
                faults.append(f'{answer.name}: {item["item"]}: no verdict')
                continue
            try:
                rows += verdict_rows(item, by_item[item['item']])
            except ExpectedError as err:
                faults.append(f'{answer.name}: {err}')
    if faults:
        raise ExpectedError('\n'.join(faults))
    return rows


def overlaps(rows: Iterable[Row]) -> list[str]:
    """Each link that overlaps another link of its text: two answers that
    took the same words for different questions."""
    spans: dict[tuple[str, Key], list[Row]] = collections.defaultdict(list)
    faults: list[str] = []
    for row in sorted((r for r in rows if r.begin is not None), key=sort_key):
        where = row.where
        for other in spans[(where.layer, where.key())]:
            if (row.begin or 0) < (other.end or 0) and (other.begin or 0) < (row.end or 0):
                faults.append(f'{where.layer} {where.context} {where.id}@{where.dialogue}: '
                              f'{row.word!r} for {row.topic!r} overlaps {other.word!r} '
                              f'for {other.topic!r}')
        spans[(where.layer, where.key())].append(row)
    return faults


def import_tables(layout: Layout, directory: Path) -> int:
    try:
        rows = apply_verdicts(directory)
        faults = overlaps(rows)
        # The tables are replaced whole, so the answers must cover every
        # layer's residue, not only the batches at hand.
        for layer in layers_of(layout, []):
            places = [row for row in mechanical(layout, layer) if row.kind == RESIDUE]
            faults += [f'{layer}: {problem}' for problem in
                       coverage(places, [row for row in rows if row.where.layer == layer])]
        if faults:
            raise ExpectedError('\n'.join(faults))
    except ExpectedError as err:
        print(f'{err}\nexpected import: refused; no table written', file=sys.stderr)
        return 1
    by_layer: dict[str, list[Row]] = collections.defaultdict(list)
    for row in rows:
        by_layer[row.where.layer].append(row)
    for layer, found in sorted(by_layer.items()):
        write_table(layout.place(layer, 'links-verdicts'), found)
    kinds = collections.Counter(r.kind for r in rows)
    print(f'expected import: {len(rows)} rows ({kinds[LINK]} links, {kinds[NONE]} none) in '
          f'{len(by_layer)} tables')
    return 0


def sort_key(row: Row) -> tuple[str, str, str, int, str]:
    return (row.where.context, engine_fold(row.where.dialogue), engine_fold(row.where.id),
            -1 if row.begin is None else row.begin, engine_fold(row.topic))


def write_table(path: Path, rows: Iterable[Row]) -> None:
    lines = [HEADER.format(frozen=FROZEN[:8]).rstrip('\n'), '\t'.join(COLUMNS)]
    lines += ['\t'.join(row.fields()) for row in sorted(rows, key=sort_key)]
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


# --- the form registry ------------------------------------------------------


@dataclass(frozen=True)
class Form:
    """`@<form><dels DEL bytes>#` opens `target` (as the rows write it)."""
    form: str
    dels: int
    target: str

    def key(self) -> str:
        """The `.top` key the marker looks up (tools/tree/markers.py#lookup_key)."""
        return self.form + '*' * self.dels


def registry(links: Iterable[Row], topics: set[str], top: Mapping[str, str]) -> list[Form]:
    """The marker form of each (word, topic) the expected `links` use: one
    table for every layer, so that every load order reads a marker alike.

    A word's spellings that fold alike share their counts. Its plain form
    (no DEL) opens the word's own id when that is a live topic of some game
    (`topics`, engine_fold), else the topic an existing `.top` row gives a
    spelling of it (`top`: phrase -> engine_fold topic) when the links use
    that topic, else its most linked topic. Each other topic takes one DEL
    more, the most linked first, ties by topic id. Every spelling and topic
    gets a row but a plain form of its own id, which needs none."""
    counts: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    spellings: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    written: dict[str, str] = {}
    for row in links:
        if row.kind != LINK:
            continue
        word, topic = engine_fold(row.word), engine_fold(row.topic)
        counts[word][topic] += 1
        spellings[(word, topic)].add(row.word)
        written[topic] = min(written.get(topic, row.topic), row.topic)
    mapped: dict[str, set[str]] = collections.defaultdict(set)
    for phrase, topic in top.items():
        mapped[engine_fold(phrase)].add(topic)
    out: list[Form] = []
    for word, found in sorted(counts.items()):
        ranked = sorted(found, key=lambda t: (-found[t], t))
        held = sorted(t for t in mapped.get(word, ()) if t in found)
        plain = word if word in topics else held[0] if held else ranked[0]
        dels = {plain: 0} | {t: n for n, t in enumerate(
            (t for t in ranked if t != plain), 1)}
        for topic in ranked:
            if dels[topic] == 0 and topic == word:
                continue
            out += [Form(spelling, dels[topic], written[topic])
                    for spelling in sorted(spellings[(word, topic)])]
    return sorted(out, key=lambda f: (engine_fold(f.form), f.form, f.dels))


def write_forms(path: Path, forms: Iterable[Form]) -> None:
    lines = [FORM_HEADER.rstrip('\n'), '\t'.join(FORM_COLUMNS)]
    lines += [f'{f.form}\t{f.dels}\t{f.target}' for f in forms]
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def read_forms(path: Path) -> list[Form]:
    """The registry; ExpectedError names every row that cannot stand: a
    malformed one, a key twice, or a word and topic twice."""
    from tools.links import phrase_forms
    forms: list[Form] = []
    faults: list[str] = []
    keys: dict[str, int] = {}
    pairs: dict[tuple[str, str], int] = {}
    header = False
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if line.startswith('#') or not line:
            continue
        fields = line.split('\t')
        if not header:
            if tuple(fields) != FORM_COLUMNS:
                raise ExpectedError(f'{path}:{number}: the header is not {FORM_COLUMNS}')
            header = True
            continue
        where = f'{path}:{number}'
        if (len(fields) != len(FORM_COLUMNS) or not fields[0] or not fields[2]
                or not fields[1].isdigit()):
            faults.append(f'{where}: need form, a DEL count and a target')
            continue
        form = Form(fields[0], int(fields[1]), fields[2])
        if any(c in form.form for c in (*phrase_forms.FORBIDDEN, '*', DEL)):
            faults.append(f'{where}: {form.form!r} holds a character a marker cannot')
        pair = (form.form, engine_fold(form.target))
        if form.key() in keys:
            faults.append(f'{where}: the key {form.key()!r} again (line {keys[form.key()]})')
        if pair in pairs:
            faults.append(f'{where}: {form.form!r} opens {form.target!r} again '
                          f'(line {pairs[pair]})')
        keys[form.key()] = pairs[pair] = number
        forms.append(form)
    if faults:
        raise ExpectedError('\n'.join(faults))
    return forms


def form_problems(rows: Iterable[Row], forms: Iterable[Form]) -> list[str]:
    """Each expected link no marker opens: no registry row gives its word
    and topic, and the word is not its topic's own id with its plain key
    free."""
    opens = {f.key(): engine_fold(f.target) for f in forms}
    pairs = {(f.form, engine_fold(f.target)) for f in forms}
    problems: list[str] = []
    for row in rows:
        topic = engine_fold(row.topic)
        if row.kind != LINK or (row.word, topic) in pairs or (
                engine_fold(row.word) == topic and row.word not in opens):
            continue
        where = row.where
        problems.append(f'{where.context} {where.id}@{where.dialogue}: no registry form '
                        f'opens {row.topic!r} as {row.word!r}')
    return problems


def shipped_clashes(layout: Layout, forms: Iterable[Form]) -> list[str]:
    """Each registry key a layer's shipped `.top` row maps to another topic:
    loaded together, one of them would open the wrong topic (the plan's I3)."""
    from tools.links import phrase_forms
    opens = {f.key(): f for f in forms}
    problems: list[str] = []
    for item in layout.ordered():
        for row in phrase_forms.shipped_rows(item.id, layout):
            form = opens.get(row.phrase)
            if form is not None and engine_fold(form.target) != engine_fold(row.topic):
                problems.append(f'{row.where()} ({item.id}): {row.phrase!r} opens '
                                f'{row.topic!r}, the registry {form.target!r}')
    return problems


def implicit_clashes(layout: Layout, rows: Iterable[Row], forms: Iterable[Form]) -> list[str]:
    """Each plain marker of its own id the links use with no registry row
    (`form_problems` accepts it) that some layer's shipped `.top` row maps
    to another topic: loaded with that layer, the marker would open it."""
    from tools.links import phrase_forms
    keys = {f.key() for f in forms}
    used = {row.word: engine_fold(row.topic) for row in rows if row.kind == LINK
            and row.word not in keys and engine_fold(row.word) == engine_fold(row.topic)}
    problems: list[str] = []
    for item in layout.ordered():
        for row in phrase_forms.shipped_rows(item.id, layout):
            if row.phrase in used and engine_fold(row.topic) != used[row.phrase]:
                problems.append(f'{row.where()} ({item.id}): {row.phrase!r} opens '
                                f'{row.topic!r}, where the links mean its own id')
    return problems


def withdrawn(cached: Iterable[Row], verdicts: Iterable[Row]) -> set[tuple[Key, str]]:
    """The (text, topic) pairs whose mechanical links a `none` verdict
    withdraws: an owner's ruling that a text the rule links shows none of
    the topic (a journal entry the game never writes, C7). A `none` that
    answers a residue question of its text and topic is that answer, and
    withdraws nothing: a rejected prefix ("Skaalara") leaves the text's
    whole-word links ("skaal") standing."""
    cached = list(cached)
    linked = {(row.where.key(), engine_fold(row.topic)) for row in cached if row.kind == LINK}
    asked = {(row.where.key(), engine_fold(target)) for row in cached if row.kind == RESIDUE
             for target in (row.note.split('|') if row.note else [row.topic])}
    return {pair for row in verdicts if row.kind == NONE
            for pair in [(row.where.key(), engine_fold(row.topic))]
            if pair in linked and pair not in asked}


def mechanical_links(cached: Iterable[Row], verdicts: Iterable[Row]) -> list[Row]:
    """The mechanical link rows no `none` verdict withdraws (`withdrawn`)."""
    cached = list(cached)
    gone = withdrawn(cached, verdicts)
    return [row for row in cached if row.kind == LINK
            and (row.where.key(), engine_fold(row.topic)) not in gone]


def expected_links(layout: Layout, layer: str) -> list[Row]:
    """The layer's expected links: its mechanical rows no verdict withdraws,
    and its verdict links."""
    path = layout.place(layer, 'links-verdicts')
    verdicts = read_rows(path, layer, (LINK, NONE), note=True) if path.exists() else []
    return mechanical_links(mechanical(layout, layer), verdicts) + [
        row for row in verdicts if row.kind == LINK]


def write_registry(layout: Layout) -> int:
    from tools.checks import link_oracle, merge_order
    from tools.links import phrase_forms
    links: list[Row] = []
    topics: set[str] = set()
    top: dict[str, str] = {}
    try:
        for layer in layers_of(layout, []):
            links += expected_links(layout, layer)
    except ExpectedError as err:
        print(f'{err}\nexpected forms: a table does not parse', file=sys.stderr)
        return 1
    for item in layout.ordered():
        topics |= {engine_fold(name) for name, kind in link_oracle.store(
            file.records for file in merge_order.files(layout, item.id)).values()
            if kind == 'Topic'}
        for row in phrase_forms.shipped_rows(item.id, layout):
            top.setdefault(row.phrase, engine_fold(row.topic))
    forms = registry(links, topics, top)
    path = layout.place(layout.root_id, 'link-forms')
    write_forms(path, forms)
    words = {engine_fold(f.form) for f in forms}
    variants = [f for f in forms if f.dels]
    print(f'expected forms: {len(links)} links, {len(forms)} rows over {len(words)} words '
          f'({len(forms) - len(variants)} plain, {len(variants)} with DELs, at most '
          f'{max((f.dels for f in forms), default=0)}) -> {path}')
    return 0


# --- check ------------------------------------------------------------------


def parse_row(fields: list[str], layer: str, where: str, kinds: Sequence[str],
              note: bool) -> Row:
    """One row of a verdict table (`note`: its reason required) or of the
    cache, or why it does not parse (ExpectedError)."""
    if len(fields) != len(COLUMNS):
        raise ExpectedError(f'{where}: {len(fields)} fields, not {len(COLUMNS)}')
    kind, context, iid, dialogue, begin, end, word, topic, text = fields
    if kind not in kinds or context not in (DIALOGUE, JOURNAL):
        raise ExpectedError(f'{where}: kind {kind!r} or context {context!r} is unknown')
    if note and not text:
        raise ExpectedError(f'{where}: a verdict row needs its reason as the note')
    if not iid or not dialogue or not topic:
        raise ExpectedError(f'{where}: id, dialogue and topic are required')
    place = Where(layer, context, iid, dialogue)
    if kind != LINK:
        if begin or end or word:
            raise ExpectedError(f'{where}: a {kind} row has no span')
        return Row(kind, place, None, None, '', topic, text)
    if not (begin.isdigit() and end.isdigit()) or int(begin) >= int(end) or not word:
        raise ExpectedError(f'{where}: a link row needs begin < end and a word')
    return Row(kind, place, int(begin), int(end), word, topic, text)


def read_rows(path: Path, layer: str, kinds: Sequence[str], note: bool) -> list[Row]:
    """A verdict table or a cache; ExpectedError names every row that does
    not parse."""
    rows: list[Row] = []
    faults: list[str] = []
    header = False
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if line.startswith('#') or not line:
            continue
        if not header:
            if tuple(line.split('\t')) != COLUMNS:
                raise ExpectedError(f'{path}:{number}: the header is not {COLUMNS}')
            header = True
            continue
        try:
            rows.append(parse_row(line.split('\t'), layer, f'{path}:{number}', kinds, note))
        except ExpectedError as err:
            faults.append(str(err))
    if faults:
        raise ExpectedError('\n'.join(faults))
    return rows


def check_rows(rows: Iterable[Row], texts: Mapping[Key, tuple[str, str, str]],
               topics: set[str]) -> list[str]:
    """Why each expected row does not hold in the tree: its line is gone,
    its word is not at its place in the shown text, its topic is no live
    topic, or two rows of a text overlap."""
    problems: list[str] = []
    spans: dict[Key, list[tuple[int, int]]] = collections.defaultdict(list)
    shown: dict[Key, str] = {}
    for row in rows:
        where = row.where
        name = f'{where.context} {where.id}@{where.dialogue}'
        key = where.key()
        if key not in texts:
            problems.append(f'{name}: no live line')
            continue
        if engine_fold(row.topic) not in topics:
            problems.append(f'{name}: {row.topic!r} is no live topic')
        if row.begin is None or row.end is None:
            continue
        if key not in shown:
            shown[key] = render(texts[key][2]).text
        text = shown[key]
        if row.end > len(text):
            problems.append(f'{name}: {row.word!r} ends at {row.end}, past the text '
                            f'({len(text)} characters)')
        elif text[row.begin:row.end] != row.word:
            problems.append(f'{name}: {row.begin}-{row.end} reads '
                            f'{text[row.begin:row.end]!r}, not {row.word!r}')
        if any(row.begin < e and b < row.end for b, e in spans[key]):
            problems.append(f'{name}: {row.word!r} at {row.begin} overlaps another row')
        spans[key].append((row.begin, row.end))
    return problems


def marker_problems(rows: Iterable[Row], texts: Mapping[Key, tuple[str, str, str]],
                    forms: Mapping[str, str]) -> list[str]:
    """Why an expected link has no marker of its own in the stored text:
    after the flip only a marker links (TRANSLATION, tools/links/markup.py),
    so each link row whose line the layer holds must stand on a marker whose
    shown span is the row's and whose standard form opens the row's topic
    (markers.standard_form, protect.explicit_topic). PO1 reads the displayed
    links only where some speaker offers the topic; this reads the store,
    so it holds every link, offered or not."""
    problems: list[str] = []
    found: dict[Key, dict[tuple[int, int], str]] = {}
    for row in rows:
        key = row.where.key()
        if row.kind != LINK or row.begin is None or row.end is None or key not in texts:
            continue
        if key not in found:
            shown = render(texts[key][2])
            found[key] = {(sb, se): engine_fold(markers.standard_form(
                shown.raw[b + 1:e - 1], forms)) for b, e, sb, se in shown.tokens}
        opens = found[key].get((row.begin, row.end))
        where = f'{row.where.context} {row.where.id}@{row.where.dialogue}'
        if opens is None:
            problems.append(f'{where}: {row.word!r} at {row.begin}-{row.end} has no '
                            f'marker; it links {row.topic!r} only by one')
        elif opens != engine_fold(row.topic):
            problems.append(f'{where}: the marker on {row.word!r} at {row.begin} opens '
                            f'{opens!r}, not {row.topic!r}')
    return problems


def coverage(places: Iterable[Row], verdicts: Iterable[Row],
             withdrawing: set[tuple[Key, str]] | frozenset[tuple[Key, str]] = frozenset()
             ) -> list[str]:
    """Every residue place has a verdict on its question, and every verdict
    a question: a verdict row answers a place of its line whose targets (the
    RESIDUE row's note, `|`-joined; else its topic) hold the row's topic,
    or is a `none` that withdraws mechanical links (`withdrawn`)."""
    want: dict[tuple[Key, str], Row] = {}
    for row in places:
        for target in (row.note.split('|') if row.note else [row.topic]):
            want.setdefault((row.where.key(), engine_fold(target)), row)
    have = {(row.where.key(), engine_fold(row.topic)) for row in verdicts}
    missing: dict[tuple[Key, str], Row] = {}
    for row in places:
        targets = row.note.split('|') if row.note else [row.topic]
        if not any((row.where.key(), engine_fold(t)) in have for t in targets):
            missing[(row.where.key(), engine_fold(row.topic))] = row
    stray = {(row.where.key(), engine_fold(row.topic)): row for row in verdicts
             if (row.where.key(), engine_fold(row.topic)) not in want
             and not (row.kind == NONE
                      and (row.where.key(), engine_fold(row.topic)) in withdrawing)}
    return ([f'{r.where.context} {r.where.id}@{r.where.dialogue}: no verdict for its '
             f'{r.topic!r} residue' for _k, r in sorted(missing.items(), key=lambda i: i[0])]
            + [f'{r.where.context} {r.where.id}@{r.where.dialogue}: a {r.topic!r} verdict '
               'where no residue is' for _k, r in sorted(stray.items(), key=lambda i: i[0])])


def check(layout: Layout, layer: str) -> int:
    from tools.checks import link_oracle, merge_order
    from tools.links import linkmap
    if layout.layer(layer).mod is not None and not linkmap.speaks(layer):
        print(f'expected check {layer}: 0 problems (no lines of its own)', file=sys.stderr)
        return 0
    path = layout.place(layer, 'links-verdicts')
    try:
        verdicts = read_rows(path, layer, (LINK, NONE), note=True) if path.exists() else []
        cached = mechanical(layout, layer)
    except ExpectedError as err:
        print(f'{err}\nexpected check {layer}: a table does not parse', file=sys.stderr)
        return 1
    rows = mechanical_links(cached, verdicts)
    places = [row for row in cached if row.kind == RESIDUE]
    files = merge_order.files(layout, layer)
    own = files[-1:] if layout.layer(layer).mod is not None else files[len(
        layout.masters(layer)):]
    texts = live_texts(file.records for file in own)
    topics = {engine_fold(name) for name, kind in link_oracle.store(
        file.records for file in files).values() if kind == 'Topic'}
    problems = (check_rows(rows + verdicts, texts, topics)
                + coverage(places, verdicts, withdrawn(cached, verdicts)))
    from tools.links import markup, phrase_forms
    if markup.TRANSLATION:
        problems += marker_problems(rows + verdicts, texts, phrase_forms.forms(layer))
    registry_path = layout.place(layout.root_id, 'link-forms')
    if not registry_path.exists():
        problems.append(f'{registry_path}: no form registry (`expected forms` writes it)')
    else:
        try:
            forms = read_forms(registry_path)
        except ExpectedError as err:
            print(f'{err}\nexpected check {layer}: the registry does not parse', file=sys.stderr)
            return 1
        problems += form_problems(rows + verdicts, forms)
        problems += implicit_clashes(layout, rows + verdicts, forms)
        if layer == layout.root_id:
            problems += shipped_clashes(layout, forms)
    for problem in problems:
        print(f'expected: {problem}')
    print(f'expected check {layer}: {len(problems)} problems ({len(rows)} mechanical rows, '
          f'{len(verdicts)} verdict rows)', file=sys.stderr)
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('prepare')
    p.add_argument('--layer', action='append', default=[])
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--size', type=int, default=BATCH_SIZE)
    p.add_argument('--kind', action='append', choices=KINDS, default=[],
                   help='write only these residue kinds (default: every kind)')
    p.add_argument('--start', type=int, default=1, help='the first batch number')
    i = sub.add_parser('import')
    i.add_argument('--dir', type=Path, required=True)
    c = sub.add_parser('check')
    c.add_argument('--layer', default='')
    m = sub.add_parser('mechanical')
    m.add_argument('--layer', required=True)
    m.add_argument('--out', type=Path, required=True)
    sub.add_parser('forms')
    args = parser.parse_args(argv)
    layout = tree()
    if args.command == 'prepare':
        return prepare(layout, layers_of(layout, args.layer), args.out, args.size,
                       args.kind or KINDS, args.start)
    if args.command == 'import':
        return import_tables(layout, args.dir)
    if args.command == 'forms':
        return write_registry(layout)
    if args.command == 'mechanical':
        split = classify(load_game(layout, layout.layer(args.layer).id))
        write_rows(args.out, split.rows + split.places())
        return 0
    return check(layout, layout.layer(args.layer).id)


if __name__ == '__main__':
    sys.exit(main())
