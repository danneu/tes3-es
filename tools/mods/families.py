"""A shortlist of the recurring words of a mod layer's coming names, for review before a wave.

C14's waves translate TD's names in parallel chunks, so a modifier that
recurs across chunks ("Purge", "of Respite", the joined "Leechstaff") came
back in several Spanish forms. Extraction gives each item the settled terms
its English matches (`term_reasons`, tools/mods/batch.py#name_item), so a
family settled as a term before the wave is extracted reaches every chunk.

scan   reads the `strings list` TSV of the coming wave (before `run prepare`
       or `batch-extract`), takes its distinct English names and groups them
       by family: a word (stem) a name holds alone or joined to another
       known word (`holds`), and an "of <words>" tail of two or more words.
       It lists each family of at least `--min` names, ranked by how many
       of them its terms (`family_terms`) do not reach (`lacking`): `missed`
       when the family has a term whose forms miss some names (a joined or
       new form), `open` when it has none. Each row shows a few lacking
       names, how core and the layer's chain (`names` rows) render the
       word, and the family's terms. An `open` family core or the chain
       renders with one Spanish word (`CORE_SHARE`) is left out; `--all`
       keeps it. The list
       is for review (Fable, then the owner on a real disagreement):
       frequency earns a review, not a term. The reviewer writes the
       approved term's id in a row's `term` column, or leaves it empty.
check  reads that TSV and the extracted chunks (or the strings TSV again,
       measured as extraction would) and fails each item of a family with a
       `term` that does not receive that term: a joined or hyphenated form
       the term's English forms do not cover.

Usage:
    python3 -m tools.mods.families scan --layer ID --strings TSV --out TSV [--min N] [--all]
    python3 -m tools.mods.families check --layer ID --families TSV FILE...
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

from tools.layout import Tree, tree

# A word of an English name; a hyphen joins two words into one compound.
WORD = re.compile(r"[A-Za-z][A-Za-z']*")
# Words no family is made of.
STOP = frozenset({'a', 'an', 'and', 'the', 'of', 'in', 'on', 'to', 'for', 'with', 'from', "'s"})
# The shortest stem matched inside a joined word, and the shortest part the
# stem is joined to: "Leech" in "Leechstaff", never "Ash" in "Ashlander".
JOINED_STEM = 4
JOINED_REST = 3
# A source (core, or the chain's `names` rows) renders a family "with one
# Spanish word" when that word is in at least this share of at least
# CORE_NAMES of its names that hold the family (`Rendering.settled`).
CORE_SHARE = 0.8
CORE_NAMES = 3
# Spanish words that say nothing of a rendering.
SPANISH_STOP = frozenset({'de', 'del', 'la', 'el', 'los', 'las', 'y', 'a', 'en', 'con', 'para',
                          'un', 'una', 'al'})
EXAMPLES = 3
COLUMNS: tuple[str, ...] = ('rank', 'family', 'status', 'names', 'lacking', 'joined',
                            'family_terms', 'examples', 'core', 'core_examples', 'chain',
                            'chain_examples', 'term')


def words(english: str) -> list[str]:
    """The folded words of a name; a hyphenated compound counts whole and by its parts."""
    out: list[str] = []
    for token in english.lower().split():
        parts = WORD.findall(token)
        if len(parts) > 1 and '-' in token:
            out.append('-'.join(parts))
        out += parts
    return out


def of_tail(english: str) -> str | None:
    """The "of <words>" tail of a name, folded, when it has two or more words."""
    found = re.search(r'\bof\s+(.+)$', english.lower())
    if found is None:
        return None
    tail = ' '.join(WORD.findall(found.group(1)))
    return f'of {tail}' if len(tail.split()) > 1 else None


def holds(family: str, word: str, vocabulary: frozenset[str]) -> bool | None:
    """Whether a word of a name puts it in the family: True when the word
    is the stem joined to another word of `vocabulary` ("Leechstaff",
    "Armor-Eater"), False when it is the stem alone, None when it is not of
    the family ("Lightning" is not of "light": "ning" is no word)."""
    if word == family:
        return False
    if '-' in word:
        return True if family in word.split('-') else None
    if len(family) < JOINED_STEM or len(word) - len(family) < JOINED_REST:
        return None
    if word.startswith(family) and word[len(family):] in vocabulary:
        return True
    if word.endswith(family) and word[:-len(family)] in vocabulary:
        return True
    return None


def members(family: str, english: str, vocabulary: frozenset[str]) -> tuple[bool, bool]:
    """Whether a name is of the family, and whether it holds the stem joined
    to another word (`holds`); an "of" family takes the name's whole tail."""
    if family.startswith('of '):
        return of_tail(english) == family, False
    found = [held for word in words(english)
             if (held := holds(family, word, vocabulary)) is not None]
    return bool(found), any(found)


def vocabulary(*names: Iterable[str]) -> frozenset[str]:
    """Every word of the given names, which a joined word may be made of."""
    return frozenset(word for group in names for english in group for word in words(english)
                     if '-' not in word)


class Index:
    """Names by their words, so a family looks only at the words that hold it."""

    def __init__(self, names: Iterable[str], known: frozenset[str]) -> None:
        self.known = known
        self.by_word: dict[str, set[str]] = {}
        self.by_tail: dict[str, set[str]] = {}
        for english in names:
            for word in words(english):
                self.by_word.setdefault(word, set()).add(english)
            tail = of_tail(english)
            if tail is not None:
                self.by_tail.setdefault(tail, set()).add(english)

    def held(self, family: str) -> dict[str, bool]:
        """The names of the family, each with whether it holds the stem joined."""
        if family.startswith('of '):
            return {english: False for english in self.by_tail.get(family, ())}
        out: dict[str, bool] = {}
        for word, names in self.by_word.items():
            if family in word and (joined := holds(family, word, self.known)) is not None:
                for english in names:
                    out[english] = out.get(english, False) or joined
        return out


def stems(names: Iterable[str]) -> set[str]:
    """Every family a name of the wave can belong to."""
    out: set[str] = set()
    for english in names:
        out.update(word for word in words(english) if word not in STOP and len(word) > 2)
        tail = of_tail(english)
        if tail is not None:
            out.add(tail)
    return out


@dataclass
class Rendering:
    """How one source renders a family: its names, and the Spanish word most of them hold."""
    names: int = 0
    top: str = ''
    share: int = 0
    examples: tuple[str, ...] = ()

    def shown(self) -> str:
        return f'{self.top} {self.share}/{self.names}' if self.names else ''

    def settled(self) -> bool:
        return self.names >= CORE_NAMES and self.share >= CORE_SHARE * self.names


def rendering(family: str, pairs: dict[str, list[str]], index: Index) -> Rendering:
    """How a source's names (English -> its Spanish names) render the family."""
    held = sorted(index.held(family))
    if not held:
        return Rendering()
    counts: Counter[str] = Counter()
    for english in held:
        for spanish in pairs[english]:
            counts.update({word for word in re.findall(r"\w+", spanish.lower())
                           if word not in SPANISH_STOP})
    top, share = counts.most_common(1)[0] if counts else ('', 0)
    total = sum(len(pairs[english]) for english in held)
    return Rendering(total, top, share,
                     tuple(f'{english} = {pairs[english][0]}' for english in held[:EXAMPLES - 1]))


def core_pairs(layout: Tree) -> dict[str, list[str]]:
    """Core's record names: each English with its distinct Spanish."""
    from tools.tree.aligned import read_aligned
    out: dict[str, set[str]] = {}
    for row in read_aligned(layout.aligned('core')):
        if row['field'] == 'name' and row['en'].strip() and row['es'].strip():
            out.setdefault(row['en'].strip(), set()).add(row['es'].strip())
    return {english: sorted(spanish) for english, spanish in out.items()}


def chain_pairs(layout: Tree, layer: str) -> dict[str, list[str]]:
    """The `names` rows of the layer and its mod ancestors: each English with its Spanish."""
    from tools.mods import names as mod_names
    out: dict[str, set[str]] = {}
    for item in layout.ancestry(layer):
        if item.mod is None:
            continue
        for row in mod_names.read(layout, item.id).rows:
            if not row.unseen:
                out.setdefault(row.english.strip(), set()).add(row.spanish)
    return {english: sorted(spanish) for english, spanish in out.items()}


def wave_names(path: Path) -> list[str]:
    """The distinct English names of a `strings list` TSV."""
    from tools.mods import strings
    return sorted({row['english'].strip() for row in strings.read_tsv(path)
                   if row['field'] == 'name' and row['english'].strip()})


def term_ids(english: str, layer: str, rules: bool = True) -> set[str]:
    """The terms extraction gives a name (tools/mods/batch.py#name_item);
    without `rules`, every term a form of which matches it, before a sense
    rule leaves one out on purpose."""
    from tools.terms import glossary
    if rules:
        return {reason['id'] for reason in glossary.term_reasons(english, 'name', layer)}
    scope = glossary.loaded_scope(layer)
    return {scope.terms[position].resolved.definition['id']
            for position in glossary.english_matches(scope, glossary.fold(english))}


def family_terms(family: str, layer: str) -> set[str]:
    """The terms of the layer's scope that settle the family: a term's id
    names its English word first (`leech.weapon`, `moon-sugar.item`), so a
    term settles the family its id's first part spells. A term that merely
    holds the word ("blackberry.plant" for "black") settles none."""
    from tools.terms import glossary
    slug = family.removeprefix('of ').replace(' ', '-')
    return {term.resolved.definition['id'] for term in glossary.loaded_scope(layer).terms
            if term.resolved.definition['id'].split('.')[0] == slug}


@dataclass
class Family:
    """One family of the wave: its names, those no term of it reaches
    (`lacking`), and how core and the chain render it."""
    family: str
    status: str
    names: list[str]
    lacking: list[str]
    joined: int
    terms: set[str]
    core: Rendering
    chain: Rendering

    def row(self, rank: int) -> list[str]:
        return [str(rank), self.family, self.status, str(len(self.names)),
                str(len(self.lacking)), str(self.joined), ','.join(sorted(self.terms)),
                ' | '.join(self.lacking[:EXAMPLES]), self.core.shown(),
                ' | '.join(self.core.examples), self.chain.shown(),
                ' | '.join(self.chain.examples), '']


def scan(layout: Tree, layer: str, names: list[str], least: int, every: bool) -> list[Family]:
    """The wave's families, ranked (module doc)."""
    core = core_pairs(layout)
    chain = chain_pairs(layout, layer)
    known = vocabulary(names, core, chain)
    wave, core_index, chain_index = Index(names, known), Index(core, known), Index(chain, known)
    found = {english: term_ids(english, layer, rules=False) for english in names}
    out: list[Family] = []
    for family in sorted(stems(names)):
        held = wave.held(family)
        if len(held) < least:
            continue
        own = family_terms(family, layer)
        lacking = sorted(english for english in held if not found[english] & own)
        if not lacking:
            continue
        made = Family(family, 'missed' if own else 'open', sorted(held), lacking,
                      sum(held.values()), own, rendering(family, core, core_index),
                      rendering(family, chain, chain_index))
        if not own and (made.core.settled() or made.chain.settled()) and not every:
            continue
        out.append(made)
    out.sort(key=lambda item: (-len(item.lacking), item.family))
    return out


def write_tsv(path: Path, families: list[Family]) -> None:
    lines = ['# A wave\'s name families for review (tools/mods/families.py); write the '
             'approved term id in `term`',
             '# ' + '\t'.join(COLUMNS)]
    lines += ['\t'.join(item.row(rank)) for rank, item in enumerate(families, 1)]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def approved(path: Path) -> dict[str, str]:
    """family -> its `term`, for each row of a scan TSV that names one."""
    out: dict[str, str] = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('#') or not line.strip():
            continue
        cells = dict(zip(COLUMNS, line.split('\t')))
        if cells.get('term', '').strip():
            out[cells['family']] = cells['term'].strip()
    return out


def items_of(paths: list[Path], layer: str) -> list[tuple[str, str, set[str]]]:
    """(where, English, term ids) of each name: a chunk's items with the terms
    extraction gave them, or a strings TSV's names with the terms extraction
    would give them."""
    out: list[tuple[str, str, set[str]]] = []
    for path in paths:
        if path.suffix == '.tsv':
            out += [(f'{path.name}', english, term_ids(english, layer))
                    for english in wave_names(path)]
            continue
        for item in json.loads(path.read_text(encoding='utf-8')):
            if isinstance(item, dict) and isinstance(item.get('en'), str):
                out.append((f'{path.name} {item.get("id")}', item['en'].strip(),
                            {reason['id'] for reason in item.get('term_reasons') or []}))
    return out


def check(families: dict[str, str], items: list[tuple[str, str, set[str]]],
          known: frozenset[str], excluded: Callable[[str], set[str]]) -> list[str]:
    """Each item of an approved family that lacks the family's term, but one
    a sense rule of the term leaves out on purpose (`excluded`: the terms a
    form matches that `term_reasons` then drops)."""
    return [f'families: MISS {where}: {english!r} is of the family {family!r} but gets no '
            f'{term} (add its form to the term, or extract the chunk again)'
            for family, term in sorted(families.items()) for where, english, terms in items
            if members(family, english, known)[0] and term not in terms
            and term not in excluded(english)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    scanning = sub.add_parser('scan')
    scanning.add_argument('--layer', required=True)
    scanning.add_argument('--strings', type=Path, required=True)
    scanning.add_argument('--out', type=Path, required=True)
    scanning.add_argument('--min', type=int, default=3)
    scanning.add_argument('--all', action='store_true')
    checking = sub.add_parser('check')
    checking.add_argument('--layer', required=True)
    checking.add_argument('--families', type=Path, required=True)
    checking.add_argument('files', type=Path, nargs='+')
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    if args.command == 'scan':
        names = wave_names(args.strings)
        found = scan(layout, layer, names, args.min, args.all)
        write_tsv(args.out, found)
        print(f'families: {len(names)} names, {len(found)} families '
              f'({sum(item.status == "missed" for item in found)} missed) -> {args.out}')
        return 0
    chosen = approved(args.families)
    items = items_of(args.files, layer)
    known = vocabulary(core_pairs(layout), chain_pairs(layout, layer),
                       [english for _where, english, _terms in items])
    misses = check(chosen, items, known, lambda english: (
        term_ids(english, layer, rules=False) - term_ids(english, layer)))
    for line in misses:
        print(line, file=sys.stderr)
    print(f'families: {len(chosen)} approved families, {len(misses)} items miss their term')
    return 1 if misses else 0


if __name__ == '__main__':
    sys.exit(main())
