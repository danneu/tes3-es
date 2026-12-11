#!/usr/bin/env python3
"""Mark a layer's expected links that plain matching already shows.

Usage:
    python3 -m tools.links.place_markers --layer ID [--context dialogue|journal]
        [--dry-run] [--flip]

A layer with plugin files (core) is marked there. A generated mod layer
is marked in its store (tools/mods/store.py): each text its last build
shows that the layer owns, so build it first. A text it takes from core
or an ancestor is that layer's to mark, and is counted.

Scaffolding for docs/plans/impl/261210-2200-core-markup-links.md (C3 to
C6), deleted with tools/links/expected.py after C7. Before the flip every
layer still matches plainly, so a marker may only land where it changes
nothing on screen (PO2): where an expected link (tools/links/expected.py,
mechanical rows and verdicts) stands exactly on a plain match of its
topic, and no other topic's plain match overlaps it in any supported load
order that shows the text (the layer's game, its descendants', and each
install holding it: tools/links/phrase_forms.py#orders).
Such a match is a group of one topic in every window (tools/links/
displayed.py#groups), and so is the marker, so every window shows the same
link either way. A link whose span the marker would change (D2: the match
covers only the start of its word), whose target is not the plain match's,
or that shares its words with another topic waits for the flip (C7).

`--flip` is C7's mode, for once plain matching is gone: it marks every
expected link not yet marked, the span-changing (D2), overlapped and keyed
ones too (`place_all`), holding only the shown text.

Each marker takes its form from the root layer's registry `link-forms.tsv`
(`expected.registry`): `@<word><DELs>#`, a plain own-id word with none. A
form that needs a `.top` row gets one in the layer's phrase-forms table.

Each placement is proved on its text: the plain matches of the marked text,
outside the markers and in shown characters, are those of the text before
less the marked ones; one that fails is left plain and counted.

Summary:
    place markers <layer> <context>: M markers in T texts (F files); skipped:
      ...counts by reason; R new phrase-forms rows
"""
from __future__ import annotations

import argparse
import collections
import functools
import json
import os
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.layout import Tree as Layout, tree
from tools.links import expected
from tools.tree import align, markers, protect
from tools.tree.fold import engine_fold

Record = dict[str, Any]
Match = tuple[int, int, str]

# Why an expected link stays plain (`place`).
MARKED = 'already a marker'
SPAN = 'no plain match of its topic on exactly its span (C7)'
SHARED = 'another topic matches over it (C7)'
NO_FORM = 'no registry form opens it'
MOVED = 'marking it would move another plain match'
KEYED = 'a load order showing it seeds its topic by a .mrk keyword (C7)'
# Why an expected link stays plain under `--flip` (`place_all`).
CROSSED = 'its span crosses another expected link or a marker'
SHOWN = 'marking it would change the shown text'


@dataclass
class Placed:
    text: str
    markers: int = 0
    skipped: collections.Counter[str] = field(default_factory=collections.Counter)
    rows: dict[str, str] = field(default_factory=dict)   # .top key -> target


def raw_at(shown: expected.Shown, position: int) -> int | None:
    """Where a shown position falls in the raw text, None inside a marker."""
    cut = 0
    for begin, end, shown_begin, shown_end in shown.tokens:
        if position < shown_begin:
            break
        if position < shown_end:
            return None
        cut += (end - begin) - (shown_end - shown_begin)
    return position + cut


def plain_matches(raw: str, trie: protect.Trie) -> list[Match]:
    """The keyword walk's candidates of every stretch outside the markers,
    before overlap resolution, in shown characters."""
    shown = expected.render(raw)
    return sorted((shown.at(begin + offset), shown.at(begin + offset) + (end - begin), topic)
                  for offset, plain in markers.segments(raw)
                  for begin, end, topic in protect.trie_matches(plain, trie))


def marker(word: str, topic: str, forms: Mapping[tuple[str, str], expected.Form],
           keys: set[str]) -> tuple[str, str] | None:
    """(marker, `.top` key needing a row or '') for `word` opening `topic`
    (engine_fold), or None when the registry gives no form."""
    form = forms.get((word, topic))
    if form is not None:
        return ('@' + word + expected.DEL * form.dels + '#',
                form.key() if form.dels or engine_fold(word) != topic else '')
    if engine_fold(word) == topic and word not in keys:
        return '@' + word + '#', ''
    return None


def place(raw: str, links: Sequence[expected.Row], trie: protect.Trie,
          forms: Mapping[tuple[str, str], expected.Form], keys: set[str]) -> Placed:
    """`raw` with each of `links` (rows of this text, shown characters)
    that plain matching already shows as it is marked (module doc)."""
    out = Placed(raw)
    before = plain_matches(raw, trie)
    for row in sorted(links, key=lambda r: -(r.begin or 0)):
        begin, end, topic = row.begin or 0, row.end or 0, engine_fold(row.topic)
        shown = expected.render(out.text)
        low, high = raw_at(shown, begin), raw_at(shown, end - 1)
        if low is None or high is None:
            out.skipped[MARKED] += 1
            continue
        if (begin, end, topic) not in before:
            out.skipped[SPAN] += 1
            continue
        if any(b < end and begin < e and (b, e, t) != (begin, end, topic) for b, e, t in before):
            out.skipped[SHARED] += 1
            continue
        found = marker(row.word, topic, forms, keys)
        if found is None:
            out.skipped[NO_FORM] += 1
            continue
        text = out.text[:low] + found[0] + out.text[high + 1:]
        after = plain_matches(text, trie)
        if expected.render(text).text != shown.text or after != [
                m for m in before if m != (begin, end, topic)]:
            out.skipped[MOVED] += 1
            continue
        before = after
        out.text = text
        out.markers += 1
        if found[1]:
            out.rows[found[1]] = row.topic
    return out


def place_all(raw: str, links: Sequence[expected.Row],
              forms: Mapping[tuple[str, str], expected.Form], keys: set[str]) -> Placed:
    """`raw` with each of `links` marked by its registry form, whatever
    plain matching shows (`--flip`, C7): the span-changing (D2), the
    overlapped and the keyed links. Only the shown text is held: a marker
    never changes what the window prints, so a link that would is left."""
    out = Placed(raw)
    spans = sorted((r.begin or 0, r.end or 0) for r in links)
    crossed = {span for span, after in zip(spans, spans[1:]) if after[0] < span[1]}
    crossed |= {after for span, after in zip(spans, spans[1:]) if after[0] < span[1]}
    for row in sorted(links, key=lambda r: -(r.begin or 0)):
        begin, end, topic = row.begin or 0, row.end or 0, engine_fold(row.topic)
        shown = expected.render(out.text)
        low, high = raw_at(shown, begin), raw_at(shown, end - 1)
        if low is None and high is None:
            out.skipped[MARKED] += 1
            continue
        if low is None or high is None or (begin, end) in crossed \
                or out.text[low:high + 1] != shown.text[begin:end]:
            out.skipped[CROSSED] += 1
            continue
        found = marker(row.word, topic, forms, keys)
        if found is None:
            out.skipped[NO_FORM] += 1
            continue
        text = out.text[:low] + found[0] + out.text[high + 1:]
        if expected.render(text).text != shown.text:
            out.skipped[SHOWN] += 1
            continue
        out.text = text
        out.markers += 1
        if found[1]:
            out.rows[found[1]] = row.topic
    return out


def union_trie(layout: Layout, layer: str) -> tuple[protect.Trie, set[str]]:
    """What a window's keyword walk may match in a text of `layer`, in any
    supported load order that loads it (tools/links/phrase_forms.py#orders:
    the layer's and each descendant's game, and each install holding it,
    such as TR with pfp), and the topics (engine_fold) one of those orders
    keys by keyword while another matches their name. The trie holds every
    live topic of those orders: by its name where some order matches it
    plainly, else by the `.mrk` keyword its orders seed instead
    (tools/links/markup.py), which no text holds. So a markup layer's own
    topic never reads as a plain match, as it never is one."""
    from tools.checks import link_oracle, merge_order
    from tools.links import markup, phrase_forms
    own = layout.layer(layer).id
    held = [order for order in phrase_forms.orders(layout) if own in order]
    found: dict[str, set[str]] = {}
    words: dict[str, dict[str, str]] = {}
    for item in dict.fromkeys(item for order in held for item in order):
        found[item] = {name for name, kind in link_oracle.store(
            file.records for file in merge_order.files(layout, item)).values()
            if kind == 'Topic'}
        words[item] = markup.keywords(item, layout)
    names: set[str] = set()
    plain: set[str] = set()
    keyed: dict[str, str] = {}
    for order in held:
        topics = set().union(*(found[item] for item in order))
        seeds = {name: word for item in order for name, word in words[item].items()}
        names |= topics
        plain |= {name for name in topics if name not in seeds}
        keyed.update({name: seeds[name] for name in topics if name in seeds})
    # One topic may be spelled apart in two orders ("Casa", "casa"): the
    # engine knows it by its fold, so the modes are compared folded.
    plain_folds = {engine_fold(name) for name in plain}
    mixed = {engine_fold(name) for name in keyed} & plain_folds
    return (protect.build_trie(sorted(names), {name: word for name, word in keyed.items()
                                              if engine_fold(name) not in plain_folds}), mixed)


def records_of(path: str) -> list[Record]:
    with open(path, encoding='utf-8') as stream:
        data = json.load(stream)
    return data if isinstance(data, list) else [data]


def serialize(records: list[Record]) -> str:
    """A record file's text, as the record files are written
    (tools/edit/rename_topic.py#dump)."""
    return json.dumps(records, indent=2, ensure_ascii=False) + '\n'


def dump(records: list[Record], path: str) -> None:
    tmp = path + '.tmp'
    Path(tmp).write_text(serialize(records), encoding='utf-8')
    os.replace(tmp, path)


def live_places(paths: Iterable[str], context: str) -> dict[expected.Key, tuple[str, int]]:
    """Key -> (file, index) of the live copy of each text of `context` the
    files hold, as `expected.live_texts` picks it."""
    found: dict[expected.Key, tuple[str, int]] = {}
    for path in paths:
        records = records_of(path)
        current = ''
        for index, rec in enumerate(records):
            if rec.get('type') == 'Dialogue':
                current = str(rec.get('id') or '')
                continue
            if rec.get('type') != 'DialogueInfo':
                continue
            one = expected.live_texts([[{'type': 'Dialogue', 'id': current}, rec]])
            key = (context, engine_fold(str(rec.get('id') or '')), engine_fold(current))
            if key in one:
                found[key] = (path, index)
            else:
                found.pop(key, None)
    return found


def append_rows(path: Path, rows: Mapping[str, str], note: str) -> None:
    """Append `.top` rows to a layer's phrase-forms table, starting the
    table with its header line when the layer has none yet."""
    from tools.links import phrase_forms
    lines = [f'{key}\t{target}\t{note}' for key, target in sorted(rows.items())]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        lines.insert(0, '# ' + '\t'.join(phrase_forms.COLUMNS))
    with path.open('a', encoding='utf-8') as stream:
        stream.write('\n'.join(lines) + '\n')


def settle_rows(layout: Layout, layer: str, wanted: Mapping[str, str]
                ) -> tuple[dict[str, str], dict[str, set[int]], list[str]]:
    """(the `.top` rows the layer's table must gain, the lines of its
    descendants' tables those rows make redundant, the conflicts) for the
    rows a placement needs. `phrase_forms.layer_rows` refuses a phrase twice
    along an ancestry, so a row an ancestor holds with the same target is
    reused, and a descendant's identical row is deleted once the layer
    holds it; either row naming another target is a conflict, and nothing
    is written (Codex, C7 rulings)."""
    from tools.links import phrase_forms
    held = {row.phrase: row for row in phrase_forms.layer_rows(layer)}
    conflicts = [f'{key!r} needs {target!r}, but {held[key].where()} maps it to '
                 f'{held[key].topic!r}' for key, target in sorted(wanted.items())
                 if key in held and engine_fold(held[key].topic) != engine_fold(target)]
    new_rows = {key: target for key, target in wanted.items() if key not in held}
    below: dict[str, set[int]] = collections.defaultdict(set)
    for item in layout.ordered():
        if item.id == layer or layer not in {a.id for a in layout.ancestry(item.id)} \
                or not layout.has(item.id, 'phrase-forms'):
            continue
        for row in phrase_forms.read(str(layout.place(item.id, 'phrase-forms'))):
            if row.phrase not in new_rows:
                continue
            if engine_fold(row.topic) != engine_fold(new_rows[row.phrase]):
                conflicts.append(f'{row.phrase!r} needs {new_rows[row.phrase]!r} in {layer}, '
                                 f'but {row.where()} maps it to {row.topic!r}')
            else:
                below[row.path].add(row.line)
    return new_rows, dict(below), conflicts


def drop_lines(path: str, numbers: set[int]) -> None:
    """Delete the given 1-based lines of a table."""
    lines = Path(path).read_text(encoding='utf-8').split('\n')
    Path(path).write_text('\n'.join(line for n, line in enumerate(lines, 1)
                                    if n not in numbers), encoding='utf-8')


# How one text's links are placed: `place` (display-neutral) or
# `place_all` (`--flip`), its tables bound.
Placing = Callable[[str, Sequence[expected.Row]], Placed]
# What a finished placement writes: file -> the call that writes it.
Writes = dict[str, Callable[[], None]]
# Why an expected link stays plain on a mod layer (`in_store`).
NOT_OWN = "not the layer's own text (core's or an ancestor's)"


def mark(rec: Record, found: list[expected.Row], how: Placing, total: Placed) -> bool:
    """Place `found` into `rec`'s text, adding to `total`; whether it changed."""
    result = how(str(rec['text']), found)
    total.skipped.update(result.skipped)
    total.rows.update(result.rows)
    if not result.markers:
        return False
    total.markers += result.markers
    rec['text'] = result.text
    return True


def in_plugins(layout: Layout, layer: str, context: str,
               by_key: Mapping[expected.Key, list[expected.Row]], how: Placing,
               total: Placed) -> tuple[int, Writes] | str:
    """Place a layer's links in its plugin files; (texts marked, writes), or
    why it cannot."""
    paths = [p for d in layout.plugin_dirs(layer) for p in align.src_paths([str(d)])]
    places = live_places(paths, context)
    missing = sorted(set(by_key) - set(places))
    if missing:
        return f"{len(missing)} expected texts not in the layer's files, first {missing[0]}"
    # Grouped by file, so each file is parsed once whether or not it changes.
    by_path: dict[str, list[tuple[int, list[expected.Row]]]] = collections.defaultdict(list)
    for key, found in by_key.items():
        path, index = places[key]
        by_path[path].append((index, found))
    writes: Writes = {}
    texts = 0
    for path, work in sorted(by_path.items()):
        records = records_of(path)
        for index, found in sorted(work, key=lambda item: item[0]):
            if mark(records[index], found, how, total):
                texts += 1
                writes[path] = functools.partial(dump, records, path)
    unlike = [path for path in writes
              if serialize(records_of(path)) != Path(path).read_text(encoding='utf-8')]
    if unlike:
        return f'{len(unlike)} files would change beyond their texts, first {unlike[0]}'
    return texts, writes


def in_store(layout: Layout, layer: str, context: str,
             by_key: Mapping[expected.Key, list[expected.Row]], how: Placing,
             total: Placed) -> tuple[int, Writes] | str:
    """Place a generated mod layer's links in its store
    (tools/mods/store.py): each text its last build shows that the layer
    owns. A text it takes from core or an ancestor is that layer's to mark,
    and is counted (NOT_OWN)."""
    from tools.mods import generate, store
    found = store.read(layout, layer)
    files = store.by_file(found)
    for path, records in files.items():
        if store.dumps(records) != path.read_text(encoding='utf-8'):
            return f'{path} is not in canonical form; run tools.mods.store normalize'
    own: dict[tuple[str, str], tuple[Path, Record]] = {
        (engine_fold(str(rec['id'])), engine_fold(topic)): (path, rec)
        for path, topic, rec in found.records
        if rec.get('type') == 'DialogueInfo' and isinstance(rec.get('text'), str)}
    built = expected.live_texts([generate.read_built(layout, layer, world=False)])
    missing = sorted(set(by_key) - set(built))
    if missing:
        return (f"{len(missing)} expected texts not in the layer's last build, first "
                f"{missing[0]}; run just build {layer}")
    writes: Writes = {}
    texts = 0
    for key, rows in sorted(by_key.items()):
        slot = own.get((key[1], key[2]))
        if slot is None:
            total.skipped[NOT_OWN] += len(rows)
            continue
        path, rec = slot
        if rec['text'] != built[key][2]:
            return f'{key}: its store text is not its built text; run just build {layer}'
        if mark(rec, rows, how, total):
            texts += 1
            writes[str(path)] = functools.partial(store.write_file, path, files[path])
    return texts, writes


def run(layout: Layout, layer: str, context: str, dry_run: bool, flip: bool = False) -> int:
    from tools.links import phrase_forms
    rows = [row for row in expected.expected_links(layout, layer) if row.where.context == context]
    by_key: dict[expected.Key, list[expected.Row]] = collections.defaultdict(list)
    for row in rows:
        by_key[row.where.key()].append(row)
    registry = expected.read_forms(layout.place(layout.root_id, 'link-forms'))
    forms = {(f.form, engine_fold(f.target)): f for f in registry}
    keys = {f.key() for f in registry}
    total = Placed('')
    how: Placing
    if flip:
        how = functools.partial(place_all, forms=forms, keys=keys)
    else:
        trie, mixed = union_trie(layout, layer)
        how = functools.partial(place, trie=trie, forms=forms, keys=keys)
        # A topic some load order showing the text keys by keyword links
        # there only by marker, so marking it would add a link to that
        # order's window.
        for key in list(by_key):
            held = [row for row in by_key[key] if engine_fold(row.topic) not in mixed]
            if len(held) < len(by_key[key]):
                total.skipped[KEYED] += len(by_key[key]) - len(held)
                by_key[key] = held
    if layout.layer(layer).mod is None:
        done = in_plugins(layout, layer, context, by_key, how, total)
    else:
        done = in_store(layout, layer, context, by_key, how, total)
    if isinstance(done, str):
        print(f'place markers: {done}', file=sys.stderr)
        return 1
    texts, writes = done
    new_rows, below, conflicts = settle_rows(layout, layer, total.rows)
    if conflicts:
        for conflict in conflicts:
            print(f'place markers: {conflict}', file=sys.stderr)
        return 1
    if not dry_run:
        for write in writes.values():
            write()
        if new_rows:
            append_rows(layout.place(layer, 'phrase-forms'), new_rows,
                        "registry form (the root layer's link-forms.tsv)")
        for path, lines in below.items():
            drop_lines(path, lines)
    print(f'place markers {layer} {context}: {total.markers} markers in {texts} texts '
          f'({len(writes)} files){" (dry run)" if dry_run else ""}; skipped: '
          + (', '.join(f'{n} {why}' for why, n in total.skipped.most_common()) or 'none')
          + f'; {len(new_rows)} new phrase-forms rows')
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    parser.add_argument('--layer', default='')
    parser.add_argument('--context', choices=(expected.DIALOGUE, expected.JOURNAL),
                        default=expected.DIALOGUE)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--flip', action='store_true',
                        help='mark every expected link, whatever plain matching shows (C7)')
    args = parser.parse_args(argv)
    layout = tree()
    return run(layout, layout.layer(args.layer).id, args.context, args.dry_run, args.flip)


if __name__ == '__main__':
    sys.exit(main())
