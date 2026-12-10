"""Read-only proposed-text spelling diagnostic; never application evidence.

An item is a DialogueInfo text, a DialogueInfo result script
(`script_text`, a Choice label of the player-sex pass), a Script's text,
a mod layer's one literal of a script (`text:literal`,
`script_text:literal`, read as it stands), its header (no id), or any field of another record
type (a book, a name, a GameSetting).
A script's shown strings are checked as `spell` reads them
(tools/checks/spell.py#record_texts, `script_literals`), so a command or
an id in the script is not a word.

`just run finish` runs it on a run's verified files before apply and
prints the unknown words (tools/runs/run_loop.py#spell_report). An
unknown word is a spelling to fix or a researched row of the layer's
word list, never a reason to rewrite accurate Spanish. It writes
nothing, approves nothing, and does not replace `just spell` over the
tree.
"""
import sys

sys.dont_write_bytecode = True

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
from collections.abc import Callable
from typing import Any

from tools.checks import spell
from tools.layout import tree

JsonObject = dict[str, Any]
# (type, field) of the script items, read by their string literals.
SCRIPTS: tuple[tuple[str, str], ...] = (('DialogueInfo', 'script_text'), ('Script', 'text'))
# The DialogueInfo fields a batch may hold, a mod layer's one literal of a
# script among them (tools/mods/batch.py, read whole); another type may bring
# any field.
LITERAL = ':literal'
# A mod layer's `names` item: one row of the layer's names table
# (tools/mods/batch.py).
NAMES = 'names'
DIALOGUE_FIELDS: tuple[str, ...] = ('text', 'script_text', 'text' + LITERAL,
                                    'script_text' + LITERAL)


def shown(ref: dict[str, str], text: str) -> list[str]:
    """What the player reads of an item's proposed text: a script's string
    literals, or the whole text."""
    return list(spell.script_literals(text)) if (ref['type'], ref['field']) in SCRIPTS else [text]


def target(item: Any) -> dict[str, str]:
    if not isinstance(item, dict) or not isinstance(item.get('meta', {}), dict):
        raise ValueError('batch item and meta must be objects')
    meta: JsonObject = item.get('meta', {})
    if any(value != 'core' for value in (item.get('scope', 'core'),
                                        meta.get('scope', 'core'))):
        raise ValueError('batch target must have core scope')
    if not isinstance(item.get('type'), str) or not isinstance(item.get('field'), str):
        raise ValueError('batch target requires a string type and field')
    if item['type'] == 'DialogueInfo' and item['field'] not in DIALOGUE_FIELDS:
        raise ValueError('a DialogueInfo target must be ' + ' or '.join(DIALOGUE_FIELDS))
    # A mod layer's header item has no id: the plugin has one header.
    if item['type'] != 'Header' and (not isinstance(item.get('id'), str)
                                     or not item['id'].strip()):
        raise ValueError('batch target requires a nonblank string id')
    if not isinstance(item.get('es_new'), str):
        raise ValueError('batch target requires es_new text')
    ref: dict[str, str] = dict(scope='core', type=item['type'], id=str(item.get('id') or ''),
                               field=item['field'])
    if item['type'] == 'DialogueInfo':
        topic: Any = meta.get('topic', item.get('topic'))
        if not isinstance(topic, str) or not topic.strip():
            raise ValueError('DialogueInfo target requires exact topic')
        if 'topic' in item and item['topic'] != topic:
            raise ValueError('conflicting target topics')
        ref['topic'] = topic
    return ref


def own_targets(item: JsonObject) -> list[tuple[dict[str, str], tuple[str, ...], str]]:
    """The own entries a mod layer's `names` item writes, each at its record
    (`own[].key`, `Type:id`), with its Spanish."""
    out: list[tuple[dict[str, str], tuple[str, ...], str]] = []
    for own in item.get('own') or []:
        if not isinstance(own, dict) or not isinstance(own.get('es_new'), str):
            raise ValueError('an own entry requires es_new text')
        rtype, _sep, rid = str(own.get('key', '')).partition(':')
        if not rtype or not rid:
            raise ValueError(f"an own entry's key must be Type:id: {own.get('key')!r}")
        ref = dict(scope='core', type=rtype, id=rid, field=str(item.get('field')))
        out.append((ref, ('core', rtype.lower(), rid.lower(), ref['field'].lower(), ''),
                    own['es_new']))
    return out


def inspect(allow_paths: list[Path], skip_paths: list[Path], paths: list[Path],
            vocabulary: Callable[[], set[str] | None] | None = None) -> JsonObject:
    """Check complete proposals with the corpus rules (the word lists, the
    deliberate misspellings, the verbs with attached pronouns of
    tools/checks/enclitic.py and, given a mod layer's English `vocabulary`,
    its kept names: tools/checks/spell.py#kept_names), then recheck input
    bytes."""
    if not paths:
        raise ValueError('at least one explicit batch is required')
    inputs: list[Path] = [path.resolve() for path in paths]
    allow_rules = [path.resolve() for path in allow_paths]
    skip_rules = [path.resolve() for path in skip_paths]
    rules: list[Path] = allow_rules + skip_rules
    snapshots: dict[Path, bytes] = {path: path.read_bytes() for path in inputs + rules}
    allow: set[str] = set()
    skip: set[str] = set()
    for path in allow_rules:
        allow |= spell.parse_allow(snapshots[path].decode('utf-8'))
    for path in skip_rules:
        skip |= spell.parse_skip(snapshots[path].decode('utf-8'))
    counts: Counter[str] = Counter()
    locations: dict[str, dict[tuple[str, ...], JsonObject]] = {}
    seen: set[tuple[str, ...]] = set()
    skipped: list[dict[str, str]] = []
    for path in inputs:
        items: Any = json.loads(snapshots[path])
        if not isinstance(items, list) or not items:
            raise ValueError(f'{path}: expected a nonempty batch array')
        for item in items:
            ref: dict[str, str] = target(item)
            key: tuple[str, ...] = tuple(ref.get(name, '').lower()
                                        for name in ('scope', 'type', 'id', 'field', 'topic'))
            if ref['field'].endswith(LITERAL):
                # A mod layer's literal items share a field; the English
                # literal tells them apart (tools/mods/batch.py).
                key += (str(item.get('meta', {}).get('english', '')),)
            if ref['type'] == NAMES:
                # A names item's id is an English name, not a record id: two
                # names that differ only in case are two rows of the table.
                key += (ref['id'],)
            if key in seen:
                raise ValueError(f'duplicate batch target: {ref}')
            seen.add(key)
            # A mod layer's `names` item also writes an own entry for each
            # record of its `own` (tools/mods/batch.py#name_answer).
            for at, where, text in [(ref, key, item['es_new'])] + own_targets(item):
                # Located as `spell` locates the record: `Type:id`, or a bare
                # `Header` (tools/mods/store.py#own_texts).
                loc = f"{at['type']}:{at['id']}" if at['id'] else at['type']
                if spell.align.listed_key(loc.lower(), skip) is not None:
                    skipped.append(at)
                    continue
                for word in (w for piece in shown(at, text) for w in spell.tokens(piece)):
                    if spell.fold(word) in allow:
                        continue
                    counts[word] += 1
                    entry: JsonObject = locations.setdefault(word, {}).setdefault(
                        where, dict(target=at, occurrences=0))
                    entry['occurrences'] += 1
    bad: dict[str, list[str]] = (
        spell.hunspell(sorted(counts)) if vocabulary is None else
        spell.hunspell(sorted(counts), lambda rejected: spell.kept_names(rejected, vocabulary)))
    rows: list[JsonObject] = [dict(word=word, occurrences=counts[word],
                                 kind=spell.kind(word, suggestions), suggestions=suggestions,
                                 targets=list(locations[word].values()))
                              for word, suggestions in bad.items()]
    rows.sort(key=lambda row: (-row['occurrences'], row['word']))
    for path, data in snapshots.items():
        if path.read_bytes() != data:
            raise ValueError(f'input changed during spelling check: {path}')

    def binding(path: Path) -> dict[str, str]:
        return dict(path=str(path), sha256=hashlib.sha256(snapshots[path]).hexdigest())

    return dict(version=1, advisory=True, inputs=[binding(p) for p in inputs],
                rules=[binding(p) for p in rules], items=len(seen), skipped=skipped,
                unknown_words=len(rows), occurrences=sum(row['occurrences'] for row in rows),
                unknown=rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--layer', help='the layer whose lists apply (default: the root layer)')
    parser.add_argument('--allow', action='append', type=Path,
                        help="a word list; repeatable (default: the layer's)")
    parser.add_argument('--skip', action='append', type=Path,
                        help="a record list; repeatable (default: the layer's misspellings and skips)")
    parser.add_argument('batches', nargs='+', type=Path)
    args = parser.parse_args(argv)
    try:
        layout = tree()
        layer = layout.layer(args.layer).id
        allow = args.allow or layout.chain(layer, 'spell-allow')
        skip = args.skip if args.skip is not None else spell.record_lists(layout, layer)
        # A mod layer's names kept from its English pass, as in `spell`.
        mod = layout.layer(layer).mod is not None
        report: JsonObject = inspect(allow, skip, args.batches,
                                     (lambda: spell.english_vocabulary(layout, layer))
                                     if mod else None)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f'spell-batch: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report['unknown_words'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
