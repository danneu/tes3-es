"""`just ctx [<type>] <id> ... --layer <mod layer>`: mod-layer records in context.

tools/edit/ctx.py hands a mod layer's request here (plan D2 of
docs/plans/20261023-pfp-replacement-layer.md). It takes the layer's strings
as they are now (tools/mods/strings.py#current) and prints, for every
visible string of each record whose emitted id or mod id matches (case
aside):

    == <Type>:<id>       the record the plugin emits, the mod's pin key
    twin of:             of a half core adds to split a line by sex, the
                         line it copies
    <field>:             status (own, core, reviewed, donor, or why it is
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

from collections.abc import Callable
import json
import sys
from typing import TYPE_CHECKING, Any

from tools.layout import Tree, tree
from tools.mods import batch as mod_batch, generate, merge, overrides, store as mod_store, \
    strings as mod_strings
from tools.tree.fold import engine_fold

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
        try:
            return show_all(layer, wants, full)
        except generate.GenerateError as error:
            # The layer's strings cannot be had: say why, as one message.
            print(f'ctx: {error}', file=sys.stderr)
            return 1


def held_by(key: str, want: Want) -> bool:
    """Whether a pin key names a record asked for, by its type and id."""
    kind, _, rest = key.partition(':')
    return ((want[0] is None or kind.lower() == want[0].lower())
            and rest.rpartition(':')[2].lower() == want[1].lower())


def reported(layout: Tree, name: str) -> set[str]:
    """The pin keys the last build's strings report holds rows of; none
    when there is no readable report."""
    try:
        return {str(row.get('record')) for row in generate.read_strings(layout, name)}
    except (generate.MissingBuild, generate.GenerateError, OSError, ValueError):
        return set()


def no_string(key: str, rec: dict[str, Any] | None, fresh: bool,
              reported: Callable[[], set[str]]) -> tuple[bool, str]:
    """Why the mod's record of pin key `key` shows no visible string, and
    whether that is a tool fault: true only where the record owes one (a
    live INFO with text, or another record the last strings report held a
    row for). Pin membership alone proves nothing: a deleted line, an empty
    text and a cell or path grid emit none
    (tools/mods/generate.py#Generator.emit). A deleted or emptied line owes
    none whatever an older report holds: the mod may have changed since."""
    info = rec is not None and rec.get('type') == 'DialogueInfo'
    gone = rec is not None and merge.deleted(rec)
    empty = info and not str((rec or {}).get('text') or '').strip()
    if not gone and not empty and (info or key in reported()):
        return True, (f'ctx: the mod holds {key}, but this run gave it no visible string '
                      f'(fresh run: {"yes" if fresh else "no"})')
    why = ('it is a deleted line' if gone else 'its text is empty' if empty else
           f'a {key.partition(":")[0]} record has no visible string of its own')
    return False, f'ctx: the mod holds {key}, which owes no visible string: {why}'


def show_all(layer: str, wants: list[Want], full: bool) -> int:
    """Exit 0 when every record asked for shows, 1 when one is not the
    mod's or owes no string, and 2 when the mod holds one that owes a
    string this run did not give it (a tool fault)."""
    layout = tree()
    name = layout.layer(layer).id
    parent = layout.layer(name).parent or ''
    asked = {rid.lower() for _type, rid in wants}
    got = mod_strings.current(layout, name, lambda row: not asked.isdisjoint(ids(row)),
                              lambda key: any(held_by(key, want) for want in wants))
    found, source = got.rows, got.records
    missing = [want for want in wants if not any(wanted(row, want) for row in found)]
    fault = False
    report: list[set[str]] = []

    def in_report() -> set[str]:
        if not report:
            report.append(reported(layout, name))
        return report[0]
    for want in missing:
        keys = [key for key in got.held if held_by(key, want)]
        if not keys:
            print(f'ctx: no visible string of a record matching {want[1]!r} in layer {name}',
                  file=sys.stderr)
        for key in keys:
            owed, message = no_string(key, source.get(key), got.fresh, in_report)
            fault = fault or owed
            print(message, file=sys.stderr)
    if len(missing) == len(wants):
        return 2 if fault else 1
    notes = {mod_store.show_key(key): note
             for key, note in mod_store.read(layout, name).notes.items()}
    twins = mod_batch.core_twins(layout, parent)
    splits = {engine_fold(row.record): row for row in overrides.read(layout, name).speaker_splits()}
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
            show_record(shown, items, name, parent, source, notes, twins, hearing, full,
                        splits)
    return 2 if fault else 1 if missing else 0


def show_record(shown: str, items: list[mod_strings.Row], name: str, parent: str,
                source: dict[str, dict[str, Any]], notes: dict[str, str],
                twins: mod_batch.Twins, hearing: Hearing | None, full: bool,
                splits: dict[str, overrides.Override] | None = None) -> None:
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
        if item['status'] == generate.DONATED:
            print(f'  es (a donor layer\'s): {body(item["spanish"], full)}')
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
    split = (splits or {}).get(engine_fold(where['record']))
    context = (None if split is not None and where['record'] not in source
               else mod_batch.context_of(source.get(where['record'])).get('source'))
    if split is not None and context is None:
        print(f'source: the parent\'s line {where["record"]} (speaker-split, {split.dev}); '
              f'see `just ctx DialogueInfo {where["twin_of"]}`')
    if context:
        print('source:')
        print('  ' + body(json.dumps(context, ensure_ascii=False), full))
    if where['type'] == 'DialogueInfo':
        heard = hearing.line(where['topic'], where['id']) if hearing is not None else None
        if heard:
            print(f'audience: {heard}')
        print(f'core: just ctx DialogueInfo {where["id"]}  (topic {where["topic"]})')
    print()
