"""`just ctx [<type>] <id> --layer <mod layer>`: one mod-layer record in context.

tools/edit/ctx.py hands a mod layer's request here (plan D2 of
docs/plans/20261023-pfp-replacement-layer.md). It runs the generator fresh
and prints, for every visible string of each record whose emitted id or
mod id matches (case aside):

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
from typing import Any

from tools.layout import tree
from tools.mods import batch as mod_batch, generate, source as mod_source, \
    store as mod_store, strings as mod_strings

TRUNC = 600


def body(text: str | None, full: bool) -> str:
    if text is None:
        return '(none)'
    return text if full or len(text) <= TRUNC else text[:TRUNC] + ' [...]'


def show(layer: str, want_type: str | None, want_id: str, full: bool) -> int:
    layout = tree()
    name = layout.layer(layer).id
    parent = layout.layer(name).parent or ''
    found = [s for s in mod_strings.resolve(layout, name)
             if (want_type is None or s.where.type.lower() == want_type)
             and want_id.lower() in (s.where.id.lower(),
                                     s.where.record.rpartition(':')[2].lower())]
    if not found:
        print(f'ctx: no visible string of a record matching {want_id!r} in layer {name}',
              file=sys.stderr)
        return 1
    source = dict(mod_source.keyed(mod_source.load(layout, name).records))
    store = mod_store.read(layout, name)
    twins = mod_batch.core_twins(layout, parent)
    by_record: dict[str, list[generate.Resolved]] = {}
    for item in found:
        by_record.setdefault(item.where.shown, []).append(item)
    lines = {(s.where.topic.lower(), s.where.id.lower()) for s in found
             if s.where.type == 'DialogueInfo'}
    from tools.checks.audience import Hearing  # the builds load only for a line
    hearing = Hearing(name, lines) if lines else None
    for shown, items in by_record.items():
        where = items[0].where
        print(f'== {shown}  (layer {name}; the mod\'s record {where.record})')
        if where.twin_of:
            print(f'twin of: {where.twin_of} (core splits the line by sex; this half '
                  'translates its English)')
        for item in items:
            print(f'{item.field}:')
            print(f'  status: {item.status}')
            print(f'  en (mod): {body(item.english, full)}')
            if item.core_en is not None:
                print(f'  en (core): {body(item.core_en, full)}')
                print(f'  es (core): {body(item.core_es, full)}')
            if item.status == generate.OWN:
                print(f'  es (ours): {body(item.spanish, full)}')
            if item.donors:
                print('  donors (core\'s lines on its clip with its English): '
                      + ', '.join(f'{topic}:{rid}' for topic, rid in item.donors))
                print(f'  es (donors): {body(item.spanish, full)}')
        note = store.notes.get(where.key)
        if note:
            print('note:')
            print(f'  {note}')
        terms: dict[str, dict[str, Any]] = {}
        shown_twins: list[str] = []
        for item in items:
            if item.field.endswith(mod_store.LITERAL):
                continue
            base = mod_store.INDEXED.sub(r'\1', item.field)
            from tools.terms import glossary
            for term in glossary.term_reasons(item.english, base, parent):
                terms.setdefault(term['id'], term)
            shown_twins += [f'  {t["type"]}:{t["id"]}: {t["es"]}'
                            + (f'  (en: {t["en"]})' if 'en' in t else '')
                            for t in mod_batch.twins_of(twins, base, item.english)]
        if terms:
            print('terms:')
            for term in terms.values():
                print(f"  {term['id']} -> {term['preferred']}: {term['rationale']}")
        if shown_twins:
            print('twins (core, same English words):')
            print('\n'.join(dict.fromkeys(shown_twins)))
        context = mod_batch.context_of(source.get(where.record)).get('source')
        if context:
            print('source:')
            print('  ' + body(json.dumps(context, ensure_ascii=False), full))
        if where.type == 'DialogueInfo':
            heard = hearing.line(where.topic, where.id) if hearing is not None else None
            if heard:
                print(f'audience: {heard}')
            print(f'core: just ctx DialogueInfo {where.id}  (topic {where.topic})')
        print()
    return 0
