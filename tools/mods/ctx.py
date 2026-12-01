"""`just ctx [<type>] <id> ... --layer <mod layer>`: mod-layer records in context.

tools/edit/ctx.py hands a mod layer's request here (plan D2 of
docs/plans/20261023-pfp-replacement-layer.md). It takes the layer's strings
as they are now (tools/mods/strings.py#current) and prints, for every
visible string of each record whose emitted id or mod id matches (case
aside):

    == <Type>:<id>       the record the plugin emits, the mod's pin key
    twin of:             of a half core adds to split a line by sex, the
                         line it copies
    <field>:             status (own, core, reviewed, or why it is
                         refused), the mod's English, core's partner
                         English and Spanish, and our own Spanish
    note:                the store record's `_note`
    terms:               the reasons of the terms the mod's English matches
    twins:               core records whose same field has the same English
                         words (tools/mods/batch.py#twin_key), with core's
                         English where it differs in format
    source:              the mod's record without its text fields (a
                         script's whole text); for an INFO, its speaker and
                         filters, and the `just ctx` command for core's line
    audience:            a spoken line: who hears it in each shipped build
                         the layer's text reaches, and in core's when the
                         layer keeps core's Spanish
                         (tools/checks/audience.py#Hearing)
"""
from __future__ import annotations

import json
import sys
from typing import TYPE_CHECKING, Any

from tools.layout import tree
from tools.mods import batch as mod_batch, generate, store as mod_store, \
    strings as mod_strings

if TYPE_CHECKING:
    from tools.checks.audience import Hearing

# A record asked for: its type, or None for any, and its id.
Want = tuple[str | None, str]

TRUNC = 600


def body(text: str | None, full: bool) -> str:
    if text is None:
        return '(none)'
    return text if full or len(text) <= TRUNC else text[:TRUNC] + ' [...]'


def shown_key(row: mod_strings.Row) -> str:
    """How the plugin spells the record of a string
    (tools/mods/generate.py#Where.shown)."""
    return generate.Where(row['record'], (), row['type'], row['id'], row['topic']).shown


def ids(row: mod_strings.Row) -> tuple[str, str]:
    """The ids a string's record answers to: the emitted one and the mod's."""
    return row['id'].lower(), row['record'].rpartition(':')[2].lower()


def wanted(row: mod_strings.Row, want: Want) -> bool:
    return ((want[0] is None or row['type'].lower() == want[0].lower())
            and want[1].lower() in ids(row))


def show(layer: str, wants: list[Want], full: bool) -> int:
    """Print each record asked for, in that order; every input is read once
    for them all, with the cyclic collector paused (TOOL-0685)."""
    with generate.collector_paused():
        return show_all(layer, wants, full)


def show_all(layer: str, wants: list[Want], full: bool) -> int:
    layout = tree()
    name = layout.layer(layer).id
    parent = layout.layer(name).parent or ''
    asked = {rid.lower() for _type, rid in wants}
    found, source = mod_strings.current(layout, name, lambda row: not asked.isdisjoint(ids(row)))
    missing = [want for want in wants if not any(wanted(row, want) for row in found)]
    for _type, rid in missing:
        print(f'ctx: no visible string of a record matching {rid!r} in layer {name}',
              file=sys.stderr)
    if len(missing) == len(wants):
        return 1
    notes = {mod_store.show_key(key): note
             for key, note in mod_store.read(layout, name).notes.items()}
    twins = mod_batch.core_twins(layout, parent)
    lines = {(row['topic'].lower(), row['id'].lower()) for row in found
             if row['type'] == 'DialogueInfo' and any(wanted(row, want) for want in wants)}
    from tools.checks.audience import Hearing  # the builds load only for a line
    hearing = Hearing(name, lines) if lines else None
    for want in wants:
        by_record: dict[str, list[mod_strings.Row]] = {}
        for row in found:
            if wanted(row, want):
                by_record.setdefault(shown_key(row), []).append(row)
        for shown, items in by_record.items():
            show_record(shown, items, name, parent, source, notes, twins, hearing, full)
    return 1 if missing else 0


def show_record(shown: str, items: list[mod_strings.Row], name: str, parent: str,
                source: dict[str, dict[str, Any]], notes: dict[str, str],
                twins: mod_batch.Twins, hearing: Hearing | None, full: bool) -> None:
    where = items[0]
    print(f'== {shown}  (layer {name}; the mod\'s record {where["record"]})')
    if where['twin_of']:
        print(f'twin of: {where["twin_of"]} (core splits the line by sex; this half '
              'translates its English)')
    for item in items:
        print(f'{item["field"]}:')
        print(f'  status: {item["status"]}')
        print(f'  en (mod): {body(item["english"], full)}')
        if item['core_en'] is not None:
            print(f'  en (core): {body(item["core_en"], full)}')
            print(f'  es (core): {body(item["core_es"], full)}')
        if item['status'] == generate.OWN:
            print(f'  es (ours): {body(item["spanish"], full)}')
        if item.get('donors'):
            print('  donors (core\'s lines on its clip with its English): '
                  + ', '.join(f'{topic}:{rid}' for topic, rid in item['donors']))
            print(f'  es (donors): {body(item["spanish"], full)}')
    note = notes.get(where['key'])
    if note:
        print('note:')
        print(f'  {note}')
    terms: dict[str, dict[str, Any]] = {}
    shown_twins: list[str] = []
    for item in items:
        if item['field'].endswith(mod_store.LITERAL):
            continue
        base = mod_store.INDEXED.sub(r'\1', item['field'])
        from tools.terms import glossary
        for term in glossary.term_reasons(item['english'], base, parent):
            terms.setdefault(term['id'], term)
        shown_twins += [f'  {t["type"]}:{t["id"]}: {t["es"]}'
                        + (f'  (en: {t["en"]})' if 'en' in t else '')
                        for t in mod_batch.twins_of(twins, base, item['english'])]
    if terms:
        print('terms:')
        for term in terms.values():
            print(f"  {term['id']} -> {term['preferred']}: {term['rationale']}")
    if shown_twins:
        print('twins (core, same English words):')
        print('\n'.join(dict.fromkeys(shown_twins)))
    context = mod_batch.context_of(source.get(where['record'])).get('source')
    if context:
        print('source:')
        print('  ' + body(json.dumps(context, ensure_ascii=False), full))
    if where['type'] == 'DialogueInfo':
        heard = hearing.line(where['topic'], where['id']) if hearing is not None else None
        if heard:
            print(f'audience: {heard}')
        print(f'core: just ctx DialogueInfo {where["id"]}  (topic {where["topic"]})')
    print()
