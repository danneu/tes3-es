"""Batches of a mod layer's own Spanish: extract strings, apply into the store.

`python3 -m tools.edit.batch extract|apply --layer <mod layer>` lands here
(plan D2 of docs/plans/20261023-pfp-replacement-layer.md), so `just
batch-extract`, `just batch-apply`, the translate-batches workflow and
`just run` work on a mod layer as on core.

extract  reads a strings TSV (tools/mods/strings.py `list`), or with
         --journal and --topic lists the strings itself (the report is
         then the empty string, tools/mods/quests.py), takes each
         row's string fresh from the generator, and writes one item per
         string in the core items' shape:

           {"type", "id", "field", "en", "es", "flags", "protect", "twins",
            "meta", "context", "record_note"?, "term_reasons"?, "repin"?}

         `type` and `id` name the record the plugin emits (core's id; the
         mod's own for a record core lacks); `field` is the text field, or
         `text:literal` / `script_text:literal` for one visible literal of a
         script. `en` is the mod's English, from the pin. `es` is our own
         Spanish when the store has it, else core's partner's, else empty.
         `flags` holds the short reason (new, changed, format, stale, own,
         core), and on a female twin's item its male line's current twin
         verdict, as core's report gives it (`add_verdicts`). A twin's item
         that only copies its male line's Spanish is `prewritten`: it comes
         last, in chunks of their own, each with its `.out.json`
         (`copy_only`, `write_batches`). A half of a line core splits by
         sex carries `pair` (the other half's id and current Spanish, as
         core's items do), and a copy `twin_of`, the id of the line it
         copies, with `speaker_copy` when it splits the line by speaker
         sex rather than player sex (`Where.speaker`): both translate the
         mod's English of that line. `twins` lists core's records whose
         English of the same field has the same words (`twin_key`), with
         their Spanish, so a name or a line stays consistent with core; a
         twin whose English differs in format shows it as `en`. A script
         literal's `twins` are the parent's literals of the same English,
         as the `twins` check pairs and holds them, one per Spanish wording
         (`literal_twins_of`). `meta` identifies the string for apply
         (`key`, `english`, `topic` of an INFO) and carries `record` (the
         mod's pin key), `reason`, `core_en` and `core_es`; the workflow
         copies it into its output. A string a re-pin changed, or an own
         string it left stale, carries `repin` (tools/mods/repin.py#Evidence)
         until own Spanish translates it again: the outgoing version,
         English, Spanish and how the build gave it (`from`, `en_old`,
         `es_old`, `status_old`); a string a move may have brought carries
         `moved_from`: the candidate records, `unique`, and only for a
         unique move the source's Spanish, reason and outgoing record
         (`es`, `status`, `context`). Nothing is carried: the writer
         reuses that Spanish only after reading both records' context.
         `context.source` is the mod's record without its text fields, so
         the writer sees what the string belongs to; a Script's is its type
         and id, and its whole English text is in the sidecar's `scripts`,
         by id, once per chunk (`script_shared`), which the byte budget
         counts once per chunk too. A Book text's item carries the book's
         `name` in its context, English and the Spanish the build shows
         (`book_name`), as the text drops the name field. A DialogueInfo's
         context is its line's instead (tools/mods/line_context.py), and
         what the items share is in the sidecar `<chunk>.context.json`
         (`sidecar`); `context.audience` says who hears a spoken line in
         each shipped build (`add_audience`). A Topic, Greeting or
         Persuasion line's text carries `links`, its declared rows in the
         parent's manifest and the layer's own links.tsv
         (tools/links/linkmap.py#mod_spoken), as core's items do, the
         links its English makes (`linkmap.EnglishLinks`), and `markup`:
         each of those topics a mod layer defines, which links only
         through a marker `@form#`, with the forms it may write
         (`add_markup`, DEC-0720). A journal entry's text (not a quest
         name's: `journal_entry`) carries `links` too, its English links
         (`EnglishLinks.of_journal`) and `markup`, with no rows: no
         manifest row governs a journal entry.
         An object name the shared sources decide (`Resolved.shared`: no own
         entry and no partner's Spanish, tools/mods/names.py) is one item
         per English name and kind, whichever of its records the rows name
         (plan/261126-1044/D6): type `names`, id `<kind>:<English>`, its
         `records` each with its context, the `others` of that name the row
         does not decide, `shared` (what the name takes with no row of the
         layer) and the layer's `row` (`name_item`). A Book's text is one
         item per English text: the first record's, with each other record
         of that English in `meta.copies` and what tells it apart (title,
         Spanish, note) in `context.copies` (`add_copy`); its `twins` add
         the books of the layer and its mod ancestors that show its English
         in Spanish already (`add_book_twins`). With `--chunk N` the
         items also go into chunks of at most N items whose file stays
         within CHUNK_BYTES; an item larger than that is a chunk of its
         own, never cut (`packed`). Rows with `group` and `block` columns
         (a list by journal or topic) keep each group together in one
         chunk; a larger one is cut between its blocks, and a block larger
         than a chunk between its records (`runs`). `--together TSV` (group, English rows)
         keeps each group's items next to each other, where its first item
         falls, and never cuts a group across chunks: one writer gets a
         book series' every volume (`gathered`, TOOL-0668). With context,
         an item on a name carries `applied_names`: the names the layer's
         chain already shows in Spanish that it builds on or shares a rare
         word with, each with one record's type and id
         (tools/mods/applied.py, `add_applied`, TOOL-0670), and
         `cell_rows`: the cells it relates to, each with the name the
         chain shows (tools/mods/cells.py#CellRows, `add_cell_rows`,
         TOOL-0695). A list of
         cells (`strings list --kinds cell`) gives `cells` items instead,
         each site's cells kept in one chunk (tools/mods/cells.py). A list
         of topics (`strings list --topics-unnamed`) gives `topics` items,
         one per topic the mod adds with no Spanish id yet
         (tools/mods/topic_ids.py).
apply    writes each item's `es_new` into the layer's store, and into each
         record of its `meta.copies` (`expanded`),
         (tools/mods/store.py) with the `_english` fingerprint of the mod's
         English (a literal under its English): a copy under its own id,
         fingerprinted on its line's English, `rationale` as the record's
         `_note` ("" drops it). An item whose string the source no longer
         has, an empty text, a character Windows-1252 lacks (the plugin's
         encoding), a quote or a line break in a literal, a header text the
         header cannot hold, or a `typography` problem no row of the
         layer's typography-keep excuses (TOOL-0711) fails the item;
         --force writes it anyway. The spoken lines' links are judged as
         core's apply judges them (`links_new`, `unprotect`; TOOL-0325) over
         the layer's placed plugin, and the rows they add go into the
         layer's own links.tsv; a link of the mod's English that a line
         neither carries nor declares fails as `linkmap` fails it
         (TOOL-0710), and so does a marker no `link` row declares or a
         declared markup topic with no marker; a marker outside a spoken
         line or a journal entry (a quest name is none), or one opening no
         live topic of the game, fails the item (`marker_problems`); a
         parent `link` row the mod's English no longer makes is
         unprotected with a note into a `drop` row there (`links_of`). A `names` item writes its answer as the layer's
         row, and an `own` entry for each record that must differ, with its
         reason; one that says what the name takes with no row writes
         nothing (`name_answer`). A record's own item on such a name needs a
         rationale. --force writes neither a failing `names` item nor such
         an own item without one: the build would refuse what they wrote.
         A name wider than the narrowest clipping list of the records it
         reaches fails, as the layer's `lint` measures it
         (tools/mods/widths.py).
         An item whose text the build already ships (core's,
         a reviewed one) and whose note stays is a no-op; only the store
         files that hold a changed record are rewritten; a reviewed string
         given own Spanish loses its format-reviewed row (`spent_reviews`,
         TOOL-0654). A file whose items carry verifiers' player-sex
         verdicts is refused outside `just run finish`, as core's is
         (tools/edit/batch.py#refuses_verdicts). The dry run prints the diffs, the review rows it would
         delete and the summary line `just run finish` reads. A file of
         `cells` items writes rows of the layer's cell-names table
         (tools/mods/cells.py#judge) and runs no generator; a file mixing
         them with other items is refused. A file of `topics` items writes
         rows of the layer's topics.tsv (tools/mods/topic_ids.py#judge),
         and holds nothing else either. A dry run of spoken lines tells,
         as a note, each English link to a topic with no Spanish id yet
         (`Loaded.unnamed`, TOOL-0718). A real `apply-each` judges every
         file against the state before any write (`assess`), writes those
         that touch no other file's records, strings or table keys in one
         go (`partition`, `write_all`), then the rest one by one, each
         after the state is loaded again (`Session`, TOOL-0690).
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping, Sequence
import csv
import difflib
import json
from pathlib import Path
import sys
from typing import Any

from dataclasses import dataclass, field, replace

from tools.checks import (player_sex, player_sex_review as review, player_sex_scan as scan,
                          typography)
from tools.edit import batch as edit_batch
from tools.links import linkmap, markup, phrase_forms, reach as link_reach
from tools.layout import Tree, tree
from tools.mods import (applied, cells, copies as mod_copies, generate, line_context, merge,
                        names as mod_names,
                        quests, repin as mod_repin, source as mod_source, store as mod_store,
                        strings as mod_strings, widths as mod_widths)
from tools.mods.renames import MapError, Maps
from tools.tree import keeps, markers, notes as tree_notes
from tools.tree import protect
from tools.tree.protect import engine_fold

Record = dict[str, Any]
TWINS = 8    # core twins an item shows at most
# The type of an item that answers one shared object name, a row of the
# layer's `names` table; its id is `<kind>:<English>`, so `Type:id` is the
# row's location in the text gates (tools/mods/store.py#own_texts).
NAMES_TYPE = mod_store.NAMES_LOCATION
# The most bytes a chunk file holds, unless one item alone is larger: about
# the 95th percentile of the chunks writers took in past runs, so the cap
# binds only on chunks of large items, such as a `names` item with many
# records (plan/261126-1044/FU27, TOOL-0660).
CHUNK_BYTES = 150_000


# --- extract ------------------------------------------------------------------------

Twins = dict[tuple[str, tuple[str, ...]], list[dict[str, str]]]


def twin_key(english: str) -> tuple[str, ...]:
    """What core's twins of a string share: its words in order
    (`store.words`), the same test `store.format_only` puts on a partner,
    so a twin differs only by spaces, punctuation or case; a text with no
    word is its own key."""
    return tuple(mod_store.words(english)) or ('', english)


def core_twins(layout: Tree, parent: str) -> Twins:
    """(field base, `twin_key` of the English) -> core's records with that
    English and their Spanish, from core's aligned table."""
    path = layout.aligned(parent)
    out: Twins = {}
    if not path.is_file():
        return out
    keys: dict[str, tuple[str, ...]] = {}    # a third of the rows repeat an English
    csv.field_size_limit(sys.maxsize)
    with path.open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream, delimiter='\t', quoting=csv.QUOTE_NONE):
            if not row.get('en') or not row.get('es'):
                continue
            base = mod_store.INDEXED.sub(r'\1', row['field'])
            # Core's line translates what its recording says (tools/tree/said.py).
            en = typography.unescape(row.get('said') or row['en'])
            key = keys.get(en)
            if key is None:
                key = keys[en] = twin_key(en)
            out.setdefault((base, key), []).append(
                {'type': row['type'], 'id': row['id'], 'topic': row.get('topic') or '',
                 'en': en, 'es': typography.unescape(row['es'])})
    return out


def twins_of(twins: Twins, base: str, english: str) -> list[dict[str, str]]:
    """Core's twins of a string, at most TWINS: those of the very English
    first, then those that differ only in format, which keep their `en` so
    the writer sees the difference."""
    found = twins.get((base, twin_key(english)), [])
    same = [t for t in found if t['en'] == english]
    near = [t for t in found if t['en'] != english]
    return ([{k: v for k, v in t.items() if k != 'en'} for t in same] + near)[:TWINS]


# English literal (stripped) -> the parent's records that show it, with
# their Spanish (`literal_twins`).
LiteralTwins = dict[str, list[dict[str, str]]]


def literal_twins(layout: Tree, layer: str, maps: Maps) -> LiteralTwins:
    """The parent's script literals by their English, as the `twins` check
    pairs them with the English masters and holds a mod layer's literals to
    them (tools/checks/twin_drift.py#parent_literal_pairs)."""
    from tools.checks import twin_drift
    parent = layout.layer(layer).parent
    assert parent is not None
    out: LiteralTwins = {}
    for en, es, where in twin_drift.parent_literal_pairs(
            layout, parent, [found.records for found in maps.parent_files]):
        rtype, _sep, rid = where.partition(':')
        out.setdefault(en, []).append({'type': rtype, 'id': rid, 'es': es})
    return out


def literal_twins_of(twins: LiteralTwins, english: str, where: str) -> list[dict[str, Any]]:
    """The parent's records of one English literal, at most TWINS, the
    record `where` ("Type:id") left out: one per Spanish wording, the most
    common first, with `records`, how many show it when more than one, so a
    button that a hundred scripts show takes a line per way it reads."""
    found = [t for t in twins.get(english.strip(), [])
             if engine_fold(f"{t['type']}:{t['id']}") != engine_fold(where)]
    counts: dict[str, int] = {}
    first: dict[str, dict[str, str]] = {}
    for twin in found:
        counts[twin['es']] = counts.get(twin['es'], 0) + 1
        first.setdefault(twin['es'], twin)
    order = sorted(first, key=lambda es: -counts[es])
    return [{**first[es], **({'records': counts[es]} if counts[es] > 1 else {})}
            for es in order][:TWINS]


def context_of(rec: Record | None) -> dict[str, Any]:
    """The mod's record without its text fields; a script's type and id,
    whose whole text the chunk's sidecar holds once (`script_shared`)."""
    if rec is None:
        return {}
    if rec.get('type') == 'Script':
        return {'source': {'type': 'Script', 'id': rec.get('id')}}
    if rec.get('type') in mod_store.LITERAL_FIELDS:
        name = mod_store.LITERAL_FIELDS[str(rec['type'])]
        shown = {k: v for k, v in rec.items() if k in ('type', 'id', name)}
        if rec.get('type') == 'DialogueInfo':
            shown.update({k: rec[k] for k in ('speaker_id', 'speaker_race', 'speaker_class',
                                              'speaker_faction', 'filters', 'text') if rec.get(k)})
        return {'source': shown}
    texts = {name for name, _text in mod_store.text_fields(rec)}
    return {'source': {k: v for k, v in rec.items()
                       if k not in texts and k not in ('flags',) and v not in ('', None, [], {})
                       and k.split('[')[0] not in texts}}


def script_shared(rec: Record) -> dict[str, dict[str, Any]]:
    """What a Script literal's item shares with the chunk: its script's
    whole English text under `scripts`, by id, so a script with many
    literals is in the sidecar once, not in each item (`shared_of`)."""
    return {'scripts': {str(rec.get('id')): rec.get('text') or ''}}


def book_name(rec: Record | None, name: generate.Resolved | None) -> dict[str, str]:
    """A book's title for its text's item: the mod's English name and the
    Spanish the build shows for it (an own entry, a `names` row, core's),
    empty when it shows none yet; {} for a record with no name."""
    english = str((rec or {}).get('name') or '').strip()
    if not english:
        return {}
    return {'en': english, 'es': shown_es(name) if name is not None else ''}


def shown_es(found: generate.Resolved) -> str:
    """A string's Spanish as the plugin has it now: what the build resolved
    it to (own, the partner's, the clip's or its donors'), else for a refused
    one the parent partner's, else empty."""
    return found.spanish if not found.refused else (found.core_es or '')


Halves = dict[tuple[str, str, str, str], generate.Resolved]


def halves_of(strings: list[generate.Resolved]) -> Halves:
    """(folded topic, folded id, field, English) -> the string of the first
    half that copies that line (`Where.twin_of`), for `pair_of`."""
    out: Halves = {}
    for item in strings:
        if item.where.twin_of:
            out.setdefault((item.where.key[1], engine_fold(item.where.twin_of), item.field,
                            item.english), item)
    return out


def pair_of(found: generate.Resolved, current: dict[tuple[str, str, str], generate.Resolved],
            halves: Halves) -> dict[str, str] | None:
    """The other half of a line the parent splits by sex, as core's items
    carry it (tools/edit/batch.py, "pair"): a copy's line, or a line's
    first copy. Both halves translate one English, and the writer keeps
    them consistent (DEC-0388, DEC-0274)."""
    where = found.where
    if where.type != 'DialogueInfo':
        return None
    if where.twin_of:
        other = current.get((engine_fold(f'dialogueinfo:{where.key[1]}:{where.twin_of}'), found.field,
                             found.english))
    else:
        other = halves.get((where.key[1], where.key[2], found.field, found.english))
    if other is None:
        return None
    return {'half': 'female' if where.twin_of else 'male', 'other_id': other.where.id,
            'other_es': shown_es(other)}


def item_of(found: generate.Resolved, rec: Record | None, store: mod_store.Store,
            twins: Twins, layer: str,
            terms: bool, pair: dict[str, str] | None = None,
            evidence: mod_repin.Evidence | None = None,
            literals: LiteralTwins | None = None) -> dict[str, Any]:
    """One string's item; a literal's `twins` are the parent's literals of
    its English (`literal_twins`), when the caller gives them."""
    where = found.where
    reason = mod_strings.REASONS.get(found.status, found.status)
    es = shown_es(found)
    meta: dict[str, Any] = {'layer': layer, 'key': where.shown, 'english': found.english,
                            'record': where.record, 'reason': reason,
                            'core_en': found.core_en, 'core_es': found.core_es}
    if where.type == 'DialogueInfo':
        meta.update(topic=where.topic, dialogue_type=where.dialogue_type)
    base = mod_store.INDEXED.sub(r'\1', found.field.removesuffix(mod_store.LITERAL))
    item: dict[str, Any] = {
        'type': where.type, 'id': where.id, 'field': found.field, 'en': found.english, 'es': es,
        'flags': [reason], 'protect': [],
        'twins': (literal_twins_of(literals or {}, found.english, f'{where.type}:{where.id}')
                  if found.field.endswith(mod_store.LITERAL)
                  else twins_of(twins, base, found.english)),
        'meta': meta, 'context': context_of(rec)}
    if rec is not None and rec.get('type') == 'Script':
        item[SHARED] = script_shared(rec)
    if where.twin_of:
        item['twin_of'] = where.twin_of
    if where.speaker:
        item['speaker_copy'] = True
    if pair is not None:
        item['pair'] = pair
    if evidence is not None:
        literal = found.field.endswith(mod_store.LITERAL)
        own = None if literal else store.field(where.key, found.field)
        reviewed = (store.literal(where.key, found.field.removesuffix(mod_store.LITERAL),
                                  found.english) is not None if literal
                    else own is not None and own.english == mod_store.fingerprint(found.english))
        repinned = evidence.item(where.record, found.field, found.english, own, reviewed)
        if repinned is not None:
            item['repin'] = repinned
    note = store.notes.get(where.key)
    if note:
        item['record_note'] = {'owner': where.shown, 'note': note}
    if terms and not found.field.endswith(mod_store.LITERAL):
        from tools.terms import glossary
        # The layer's scope resolves every ancestor's terms and its own, the
        # ones its `lint` holds the string to (tools/terms/glossary.py#mod_rows).
        reasons = glossary.term_reasons(found.english, base, layer)
        if reasons:
            item['term_reasons'] = reasons
    return item


def name_item(key: mod_names.Key, members: list[generate.Resolved],
              others: list[generate.Resolved], names: mod_names.Names,
              source: dict[str, Record], store: mod_store.Store, twins: Twins, layer: str,
              context: bool, evidence: mod_repin.Evidence | None = None) -> dict[str, Any]:
    """One item for a name the shared sources decide (`Resolved.shared`):
    every record that takes it, with its context, and the records of that
    name and kind it does not decide (`others`: an own entry, a partner's
    Spanish, a refusal of another kind), with the Spanish they show. `es` is
    what the lookup gives now; `shared` what it gives with no row of the
    layer (an ancestor's row, core's one rendering, or core's renderings);
    `row` the layer's row, if any. A record a re-pin changed carries its
    `repin` evidence, as `item_of` gives it."""
    kind, english = key
    try:
        now = names.lookup(key, use=False)
    except MapError:
        now = None
    item: dict[str, Any] = {
        'type': NAMES_TYPE, 'id': f'{kind}:{english}', 'field': mod_names.FIELD, 'en': english,
        'es': now.spanish if now is not None else '',
        'flags': sorted({mod_strings.REASONS.get(m.status, m.status) for m in members}),
        'protect': [], 'twins': twins_of(twins, mod_names.FIELD, english),
        'meta': {'layer': layer, 'key': f'{NAMES_TYPE}:{kind}:{english}', 'english': english,
                 'names': kind}}
    try:
        below = names.below(key)
        if below is not None:
            item['shared'] = {'es': below.spanish, 'from': below.where}
    except MapError:
        item['shared'] = {'renderings': sorted(names.core.get(key, ()))}
    row = names.own.by_key.get(key)
    if row is not None:
        item['row'] = {'es': row.spanish, 'note': row.note, 'where': row.where}

    def shown(found: generate.Resolved, full: bool) -> dict[str, Any]:
        out: dict[str, Any] = {'type': found.where.type, 'id': found.where.id,
                               'key': found.where.shown,
                               'reason': mod_strings.REASONS.get(found.status, found.status)}
        if not full:
            out['es'] = shown_es(found)
            return out
        if found.core_en is not None:
            out.update(core_en=found.core_en, core_es=found.core_es)
        note = store.notes.get(found.where.key)
        if note:
            out['record_note'] = {'owner': found.where.shown, 'note': note}
        if evidence is not None:
            repinned = evidence.item(found.where.record, found.field, found.english,
                                     store.field(found.where.key, found.field), False)
            if repinned is not None:
                out['repin'] = repinned
        if context:
            out['context'] = context_of(source.get(found.where.record))
        return out
    item['records'] = [shown(m, True) for m in members]
    if others:
        item['others'] = [shown(o, False) for o in others]
    if context:
        from tools.terms import glossary
        reasons = glossary.term_reasons(english, mod_names.FIELD, layer)
        if reasons:
            item['term_reasons'] = reasons
    return item


def shared_names(strings: list[generate.Resolved], source: dict[str, Record]
                 ) -> tuple[dict[mod_names.Key, list[generate.Resolved]],
                            dict[mod_names.Key, list[generate.Resolved]]]:
    """The build's object names by key: those the shared sources decide,
    and those of a key among them that something else decides."""
    members: dict[mod_names.Key, list[generate.Resolved]] = {}
    for found in strings:
        if found.shared is not None:
            members.setdefault(found.shared, []).append(found)
    others: dict[mod_names.Key, list[generate.Resolved]] = {}
    for found in strings:
        if found.shared is not None or found.field != mod_names.FIELD:
            continue
        rec = source.get(found.where.record)
        kind = mod_names.kind_of(rec) if rec is not None else None
        if kind is not None and (kind, found.english) in members:
            others.setdefault((kind, found.english), []).append(found)
    return members, others


# An item's keys the batch file leaves out: what it shares with others, for
# the sidecar (tools/mods/line_context.py#Shared), and its place in the
# selection, for `runs` (tools/mods/quests.py#Pick).
SHARED, PICK = '_shared', '_pick'


def dumped_items(part: list[dict[str, Any]]) -> str:
    """A batch file's text."""
    return json.dumps([{k: v for k, v in item.items() if k not in (SHARED, PICK)}
                       for item in part], indent=1, ensure_ascii=False) + '\n'


# A file `dumped_items` writes is FRAME_BYTES plus each item's `item_bytes`:
# the brackets and line breaks around the list, less the one separator its
# last item lacks.
FRAME_BYTES = 2 * len(dumped_items([{}])) - len(dumped_items([{}, {}]))


def item_bytes(item: dict[str, Any]) -> int:
    """The bytes an item adds to a file `dumped_items` writes: its text
    inside the list and the separator after it."""
    return len(dumped_items([item]).encode('utf-8')) - FRAME_BYTES


def packed(items: list[dict[str, Any]], count: int,
           together: dict[str, str] | None = None,
           words: int | None = None) -> list[list[dict[str, Any]]]:
    """The items in order, cut into chunks of at most `count` items whose
    file holds at most CHUNK_BYTES, or with `words` whose items' English
    holds at most that many words (`item_words`); an item larger than that
    is a chunk of its own, whole (plan/261126-1044/FU27). A run of adjacent
    items (`runs`) is never cut: it starts the next chunk when it does not
    fit, and a run larger than a chunk is a chunk of its own, whole. A
    script the items share (`script_shared`) counts once per chunk, as its
    sidecar holds it; the word budget counts the items' English alone."""
    pieces: list[list[dict[str, Any]]] = []
    part: list[dict[str, Any]] = []
    budget = Budget(count, words)
    size = budget.frame
    seen: set[str] = set()
    for run in runs(items, count, together, words):
        scripts = {} if words else shared_scripts(run)
        weight = budget.weight(run) + sum(n for sid, n in scripts.items() if sid not in seen)
        if part and (len(part) + len(run) > count or size + weight > budget.cap):
            pieces.append(part)
            part, size, seen = [], budget.frame, set()
            weight = budget.weight(run) + sum(scripts.values())
        part += run
        size += weight
        seen.update(scripts)
    if part:
        pieces.append(part)
    return pieces


def item_words(item: dict[str, Any]) -> int:
    """The English words an item asks a writer to translate: its `en`, and
    a `names` item's name once."""
    return len(str(item.get('en') or '').split())


@dataclass(frozen=True)
class Budget:
    """What a chunk holds at most besides its item count: CHUNK_BYTES of
    file, or with `words` that many English words (`item_words`)."""
    count: int
    words: int | None = None

    @property
    def frame(self) -> int:
        return 0 if self.words else FRAME_BYTES

    @property
    def cap(self) -> int:
        return self.words if self.words else CHUNK_BYTES

    def weight(self, run: list[dict[str, Any]]) -> int:
        return sum(map(item_words if self.words else item_bytes, run))

    def fits(self, run: list[dict[str, Any]]) -> bool:
        return len(run) <= self.count and self.frame + self.weight(run) <= self.cap


def shared_scripts(run: list[dict[str, Any]]) -> dict[str, int]:
    """Script id -> the bytes of its text, for each script the items share
    (`script_shared`)."""
    return {sid: len(json.dumps(text, ensure_ascii=False).encode('utf-8'))
            for item in run for sid, text in (item.get(SHARED) or {}).get('scripts', {}).items()}


def runs(items: list[dict[str, Any]], count: int,
         together: dict[str, str] | None = None,
         words: int | None = None) -> list[list[dict[str, Any]]]:
    """The runs of adjacent items no chunk cuts. Items of one group of
    `together` (English -> group, `read_together`) are a run. Items of one
    group of the selection (PICK) are a run when a chunk can hold them, else
    each of its blocks is, else each of the block's records: a line and its
    literals stay together."""
    def named(item: dict[str, Any]) -> object:
        english = item.get('en')
        return together.get(english.strip()) if together and isinstance(english, str) else None

    fits = Budget(count, words).fits

    def record(item: dict[str, Any]) -> object:
        return item['meta']['record']

    def cut(run: list[dict[str, Any]], *levels: Callable[[dict[str, Any]], object]
            ) -> list[list[dict[str, Any]]]:
        """The run whole when a chunk holds it, else its parts, each cut by
        the levels left."""
        if not levels or fits(run):
            return [run]
        return [one for part in adjacent(run, levels[0]) for one in cut(part, *levels[1:])]

    def group(item: dict[str, Any]) -> object:
        return item[PICK].group if PICK in item else named(item)

    return [one for run in adjacent(items, group)
            for one in (cut(run, lambda item: item[PICK].block, record)
                        if PICK in run[0] else [run])]


def adjacent(items: list[dict[str, Any]], key: Callable[[dict[str, Any]], object]
             ) -> list[list[dict[str, Any]]]:
    """The items in runs of one key; one with no key (None) is alone."""
    out: list[list[dict[str, Any]]] = []
    last: object = None
    for item in items:
        mine = key(item)
        if out and mine is not None and mine == last:
            out[-1].append(item)
        else:
            out.append([item])
        last = mine
    return out


def read_together(path: Path) -> dict[str, str]:
    """English -> group, from a TSV of (group, English) rows; `#` lines are
    comments. An English in two groups is an error."""
    found: dict[str, str] = {}
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip() or line.startswith('#'):
            continue
        cells = line.split('\t')
        if len(cells) != 2 or not all(cell.strip() for cell in cells):
            raise ValueError(f'{path}:{number}: want two columns, group and English')
        group, english = cells[0].strip(), cells[1].strip()
        if found.get(english, group) != group:
            raise ValueError(f'{path}:{number}: {english!r} is in two groups')
        found[english] = group
    return found


def gathered(items: list[dict[str, Any]], together: dict[str, str]) -> list[dict[str, Any]]:
    """The items with each group's members (`read_together`) moved up to
    follow its first one, so `packed` sees each group as one run; the rest
    keep their order."""
    slots: list[list[dict[str, Any]]] = []
    groups: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        english = item.get('en')
        key = together.get(english.strip()) if isinstance(english, str) else None
        if key is None:
            slots.append([item])
        elif key in groups:
            groups[key].append(item)
        else:
            groups[key] = [item]
            slots.append(groups[key])
    return [item for slot in slots for item in slot]


def sidecar(path: Path) -> Path:
    """The file of what a batch file's items share (`shared_of`)."""
    return path.with_name(f'{path.stem}.context.json')


def shared_of(part: list[dict[str, Any]]) -> line_context.Shared:
    """What the items share, each thing once, without the lines that are
    items themselves; empty when they share nothing."""
    out = line_context.empty()
    for item in part:
        for kind, found in (item.get(SHARED) or {}).items():
            for key, one in found.items():
                here = out.setdefault(kind, {})
                # A line may be told whole for a literal and shorter elsewhere.
                here[key] = ({**here.get(key, {}), **one} if isinstance(one, dict) else one)
    mine = {line_context.line_key(str(item['meta']['topic']), str(item['id'])) for item in part
            if item['type'] == 'DialogueInfo' and item['field'] == 'text'}
    out['lines'] = {key: line for key, line in out['lines'].items() if key not in mine}
    return {kind: found for kind, found in out.items() if found}


def write_pieces(out: Path, items: list[dict[str, Any]],
                 pieces: list[list[dict[str, Any]]]) -> list[Path]:
    """The batch file, and each piece as a chunk `<stem>.NNN.json`, each with
    its sidecar when its items share anything; names a chunk whose one item
    alone outgrows the budget."""
    def dump(path: Path, part: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dumped_items(part), encoding='utf-8')
        shared = shared_of(part)
        if shared:
            sidecar(path).write_text(json.dumps(shared, indent=1, ensure_ascii=False) + '\n',
                                     encoding='utf-8')
        else:
            sidecar(path).unlink(missing_ok=True)
    dump(out, items)
    chunks: list[Path] = []
    for number, part in enumerate(pieces):
        path = out.with_name(f'{out.stem}.{number:03d}.json')
        dump(path, part)
        chunks.append(path)
        size = path.stat().st_size
        if len(part) == 1 and size > CHUNK_BYTES:
            print(f'batch extract: {path.name} holds {part[0]["type"]}:{part[0]["id"]} alone, '
                  f'{size // 1000} kB, over the {CHUNK_BYTES // 1000} kB budget', file=sys.stderr)
    return chunks


def extract_items(layout: Tree, layer: str, rows: list[dict[str, str]], out: Path,
                  chunk: int | None, context: bool = True, types: set[str] | None = None,
                  limit: int | None = None,
                  together: dict[str, str] | None = None,
                  run: mod_strings.Run | None = None) -> list[Path]:
    """Items for the strings the rows name, fresh, written to `out` and with
    `chunk` its chunks of at most `chunk` items and CHUNK_BYTES (`packed`,
    `write_pieces`); returns the chunk paths. With
    `together`, each group's items sit together (`gathered`) and no chunk
    cuts a group. PREWRITTEN items come last (`cut`, `write_batches`)."""
    items = items_for(layout, layer, rows, context, types, limit, run)
    # Each site's cells sit together (tools/mods/cells.py#sites); a group
    # of `together` names wins.
    together = {**cells.sites(items, chunk), **(together or {})}
    if together:
        items = gathered(items, together)
    items = prewritten_last(items)
    pieces = cut(items, chunk, together) if chunk else []
    chunks = write_batches(out, items, pieces)
    print(f'batch extract: {len(items)} items -> {out}'
          + (f', {len(chunks)} chunks' if chunk else ''))
    return chunks


def prewritten_last(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The items with the PREWRITTEN ones moved after the rest."""
    return ([item for item in items if PREWRITTEN not in item]
            + [item for item in items if PREWRITTEN in item])


def cut(items: list[dict[str, Any]], count: int,
        together: dict[str, str] | None = None,
        words: int | None = None) -> list[list[dict[str, Any]]]:
    """`packed`, with the PREWRITTEN items after the rest, in chunks of
    their own, so the workflow runs no writer on those (`write_batches`)."""
    return (packed([item for item in items if PREWRITTEN not in item], count, together, words)
            + packed([item for item in items if PREWRITTEN in item], count, together, words))


def write_batches(out: Path, items: list[dict[str, Any]],
                  pieces: list[list[dict[str, Any]]]) -> list[Path]:
    """`write_pieces`, then the `.out.json` of each chunk, or with no
    pieces of the batch file, that holds PREWRITTEN items alone
    (`write_prewritten`); says how many there are."""
    chunks = write_pieces(out, items, pieces)
    files = list(zip(chunks, pieces)) if pieces else [(out, items)]
    copied = sum(PREWRITTEN in item for item in items)
    done = [path.name for path, part in files if write_prewritten(path, part)]
    if copied:
        print(f'batch extract: {copied} items prewritten with their male line\'s Spanish'
              + (f'; {len(done)} files hold them alone, each with its .out.json: '
                 + ' '.join(done) if done else ''))
    return chunks


def items_for(layout: Tree, layer: str, rows: list[dict[str, str]], context: bool = True,
              types: set[str] | None = None, limit: int | None = None,
              run: mod_strings.Run | None = None) -> list[dict[str, Any]]:
    """Items for the strings the rows name, fresh, in the rows' order; a
    list of cells gives `cells` items (tools/mods/cells.py), with no
    generator run. `run` is a generator run the caller made already."""
    name = layout.layer(layer).id
    from tools.mods import topic_ids
    topical = {row.get('kind') == topic_ids.KIND for row in rows}
    if True in topical:
        if False in topical:
            raise ValueError('a strings list of topics holds nothing else')
        return topic_ids.items_for(layout, name, rows, context, limit)
    listed = {row.get('kind') == cells.KIND for row in rows}
    if True in listed:
        if False in listed:
            raise ValueError('a strings list of cells holds nothing else')
        return cells.items_for(layout, name, rows, context, types, limit)
    parent = layout.layer(name).parent or ''
    run = run or mod_strings.fresh(layout, name)
    maps, made = run.maps, run.made
    resolved = made.strings
    current = {(engine_fold(mod_store.show_key(s.where.key)), s.field, s.english): s
               for s in resolved}
    halves = halves_of(resolved)
    assert made.source is not None
    pinned = made.source
    source = {key: rec for key, rec in mod_source.keyed(pinned.records)}
    evidence = mod_repin.evidence(layout, name, pinned.pin)
    store = mod_store.read(layout, name)
    twins = core_twins(layout, parent)
    literals: LiteralTwins | None = None    # read at the first literal
    spoken: linkmap.ModSpoken | None = None
    around: Around | None = None
    items: list[dict[str, Any]] = []
    missing = 0
    # A name the shared sources decide is one item per key, whichever of
    # its records the rows name (plan/261126-1044/D6, FU12).
    members, others = shared_names(resolved, source)
    # Each record's name as the build shows it, for a book's item (`book_name`).
    named = {s.where.record: s for s in resolved if s.field == mod_names.FIELD}
    # A book's text by its English: one item writes every record (`add_copy`).
    books: dict[str, dict[str, Any]] = {}
    names: mod_names.Names | None = None
    grouped: set[mod_names.Key] = set()
    for row in rows:
        found = current.get((engine_fold(row['key']), row['field'], row['english']))
        if found is None:
            missing += 1
            print(f'batch: {row["key"]} {row["field"]}: no such string in the source now',
                  file=sys.stderr)
            continue
        if types and found.where.type.lower() not in types:
            continue
        if found.shared is not None:
            if found.shared in grouped:
                continue
            grouped.add(found.shared)
            if names is None:
                names = mod_names.Names(layout, name, lambda: maps.core_names)
            items.append(name_item(found.shared, members[found.shared],
                                   others.get(found.shared, []), names, source, store, twins,
                                   name, context, evidence))
            if limit is not None and len(items) >= limit:
                break
            continue
        if literals is None and found.field.endswith(mod_store.LITERAL):
            literals = literal_twins(layout, name, maps)
        item = item_of(found, source.get(found.where.record), store, twins, name,
                       context, pair_of(found, current, halves), evidence, literals)
        if row.get('group'):
            item[PICK] = quests.Pick(row['group'], row['block'])
        entry = journal_entry(found, source.get(found.where.record))
        if found.where.type == 'DialogueInfo' and (context or is_spoken(found) or entry):
            if spoken is None:
                spoken = linkmap.mod_spoken(name, made.placed, spoken_strings(made), maps)
                manifest = spoken.manifest()
            if context and around is None:
                around = Around(layout, name, maps, pinned, spoken)
            if is_spoken(found):
                item['links'] = linkmap.links_object(
                    spoken.spoken.rows(manifest, found.where.id, found.where.topic))
            elif entry:
                # No manifest row governs a journal entry: only its English
                # links and the markers they call for.
                item['links'] = {}
            if around is not None:
                around.add(item, found.where, source.get(found.where.record), entry)
            if 'links' in item:
                add_markup(item, spoken.spoken.spanish)
        if context and found.where.type == 'Book' and found.field != mod_names.FIELD:
            shown = book_name(source.get(found.where.record), named.get(found.where.record))
            if shown:
                item['context']['name'] = shown
        if not context:
            item.pop('context')
            item.pop(SHARED, None)
        if found.where.type == 'Book' and found.field == 'text':
            first = books.setdefault(found.english, item)
            if first is not item:
                add_copy(first, item)
                continue
        items.append(item)
        if limit is not None and len(items) >= limit:
            break
    if books:
        add_book_twins(layout, name, items, resolved)
    add_verdicts(layout, name, items, made)
    if context:
        add_audience(name, items)
        add_applied(items, made, maps, source)
        add_cell_rows(layout, name, items, maps, pinned.records)
    if grouped or missing:
        print('batch extract: ' + ', '.join(
            ([f'{len(grouped)} items are shared names'] if grouped else [])
            + ([f'{missing} rows name no string'] if missing else [])))
    return items


# The key of an item's `meta` that lists the other records of its English,
# each written with its answer (`add_copy`, `expanded`).
COPIES = 'copies'


def add_copy(first: dict[str, Any], item: dict[str, Any]) -> None:
    """Fold `item`, a book text whose English is `first`'s, into `first`:
    its record goes into `meta.copies`, which apply writes with the same
    Spanish (`expanded`), and what tells it apart (its title, its Spanish
    now, its note) into `context.copies`."""
    meta = item['meta']
    first['meta'].setdefault(COPIES, []).append(
        {'type': item['type'], 'id': item['id'], 'key': meta['key'], 'record': meta['record']})
    for flag in item['flags']:
        if flag not in first['flags']:
            first['flags'].append(flag)
    if 'context' not in first:
        return
    shown: dict[str, Any] = {'id': item['id'], 'es': item['es']}
    for key in ('name',):
        if key in item.get('context', {}):
            shown[key] = item['context'][key]
    if 'record_note' in item:
        shown['record_note'] = item['record_note']['note']
    first['context'].setdefault(COPIES, []).append(shown)


def add_book_twins(layout: Tree, layer: str, items: list[dict[str, Any]],
                   strings: list[generate.Resolved]) -> None:
    """Give each Book text item, after core's twins, the other books of its
    English that already show Spanish: the layer's own, and each mod
    ancestor's as its last build shows them, with the ancestor's id as
    `layer`. The `twins` check holds them all to one text (TOOL-0758)."""
    found: dict[str, list[dict[str, str]]] = {}
    for item in layout.ancestry(layer):
        if item.mod is None or item.id == layer:
            continue
        try:
            rows = generate.read_strings(layout, item.id)
        except generate.GenerateError:
            continue
        for row in rows:
            if row.get('type') == 'Book' and row.get('field') == 'text' and row.get('spanish') \
                    and row.get('status') in generate.RESOLVED:
                found.setdefault(' '.join(str(row['english']).split()), []).append(
                    {'type': 'Book', 'id': str(row['id']), 'layer': item.id,
                     'es': str(row['spanish'])})
    for one in strings:
        if one.where.type == 'Book' and one.field == 'text' and shown_es(one):
            found.setdefault(' '.join(one.english.split()), []).append(
                {'type': 'Book', 'id': one.where.id, 'layer': layer, 'es': shown_es(one)})
    for item in items:
        if item['type'] != 'Book' or item['field'] != 'text':
            continue
        mine = {engine_fold(f'Book:{rid}') for rid in
                [item['id']] + [c['id'] for c in item['meta'].get(COPIES, [])]}
        more = [t for t in found.get(' '.join(item['en'].split()), [])
                if not (t['layer'] == layer and engine_fold(f"Book:{t['id']}") in mine)]
        if more:
            item['twins'] = (item['twins'] + more)[:TWINS]


def expanded(items: list[Any]) -> list[Any]:
    """A batch's items with one more for each record of an item's
    `meta.copies` (`add_copy`): the same answer, under that record's type,
    id and meta key."""
    out: list[Any] = []
    for item in items:
        out.append(item)
        meta = item.get('meta') if isinstance(item, dict) else None
        copies = meta.get(COPIES) if isinstance(meta, dict) else None
        if not isinstance(copies, list):
            continue
        base = {k: v for k, v in meta.items() if k != COPIES}
        for copy in copies:
            if isinstance(copy, dict):
                out.append({**item, 'type': copy.get('type'), 'id': copy.get('id'),
                            'meta': {**base, 'key': copy.get('key'),
                                     'record': copy.get('record')}})
    return out


# What an extract proof counts a string by: its record, the Spanish key it
# lands on, folded, its field and its English. A line the parent splits by
# sex or speaker is one record on two Spanish keys (TOOL-0900).
Proof = tuple[str, str, str, str]


def row_proof(row: dict[str, str]) -> Proof:
    """The proof key of a selected row (tools/mods/strings.py#tsv)."""
    return row['record'], engine_fold(row['key']), row['field'], row['english']


def item_proofs(item: dict[str, Any]) -> list[Proof]:
    """The proof key of each string an item writes: its own record's and
    its copies'."""
    meta = item.get('meta') or {}
    return [(str(each.get('record')), engine_fold(str(each.get('key'))),
             str(item.get('field')), str(meta.get('english')))
            for each in (meta, *(meta.get(COPIES) or [])) if isinstance(each, dict)]


def shown_proof(proof: Proof) -> str:
    record, key, field, english = proof
    return (f'{record}{"" if key == engine_fold(record) else f" ({key})"} '
            f'{field} {english[:40]!r}')


def add_markup(item: dict[str, Any], side: Any) -> None:
    """Give a spoken item's or a journal entry's `links` its `markup`: each
    topic of its `link` rows and of the Spanish ids its English links
    (`english`) that a mod
    layer defines, which links only through a marker (DEC-0720), with the
    forms a marker may write: the id, in any A to Z case, and each form the
    phrase forms map to it. `side` is the game's Spanish side
    (tools/links/topic_graph.py#Side). None: the key is left out."""
    links = item['links']
    marked = side.markup()
    wanted = [str(name) for name in links.get('link', [])]
    wanted += [str(name) for _en, ids in links.get('english', []) for name in ids]
    found: dict[str, list[str]] = {}
    for name in wanted:
        key = engine_fold(name)
        if key not in marked or side.names[key] in found:
            continue
        topic = side.names[key]
        # A `.top` key's trailing `*` is a DEL in the marker, which the
        # window does not show (tools/tree/markers.py#PSEUDO_ASTERISK).
        found[topic] = [topic] + sorted(
            form.rstrip('*') + '\x7f' * (len(form) - len(form.rstrip('*')))
            for form, to in side.forms.items() if engine_fold(to) == key and form != topic)
    if found:
        links['markup'] = [[topic, forms] for topic, forms in found.items()]


class Around:
    """What a mod layer's spoken items carry beyond their own record: their
    line's context and the links of its English, over the merged games."""

    def __init__(self, layout: Tree, layer: str, maps: Maps, source: mod_source.Source,
                 spoken: linkmap.ModSpoken) -> None:
        english = english_game(layout, layer, maps, source.records)
        self.lines = line_context.Lines(layer, maps, spoken.game, english)
        self.links = english_links(layout, maps, english, spoken)

    def add(self, item: dict[str, Any], where: generate.Where, rec: Record | None,
            entry: bool = False) -> None:
        """`entry`: the item is a journal entry (`journal_entry`)."""
        if rec is not None:
            item['context'], item[SHARED] = self.lines.of(
                where.topic, where.id, rec, where.twin_of,
                item['field'].endswith(mod_store.LITERAL))
        if 'links' in item:
            item['links'].update(self.links.of_journal(item['en']) if entry
                                 else self.links.of(where.id, where.topic, item['en']))


def add_applied(items: list[dict[str, Any]], made: generate.Generated, maps: Maps,
                source: dict[str, Record]) -> None:
    """Give each name item `applied_names`: the names the layer's chain
    already shows in Spanish that it builds on or shares a rare word with
    (tools/mods/applied.py, TOOL-0670). The generator has merged the
    parent's records already, so this reads no file."""
    index: applied.Index | None = None
    for item in items:
        if item['field'] != mod_names.FIELD:
            continue
        kind = item['meta'].get('names')
        if kind is None:
            rec = source.get(item['meta']['record'])
            kind = mod_names.kind_of(rec) if rec is not None else None
        if kind is None:
            continue
        if index is None:
            index = applied.Index(applied.from_build(maps.english_state, maps.parent_state,
                                                     made.strings, source))
        found = index.related(kind, item['en'])
        if found:
            item['applied_names'] = [name.shown() for name in found]


def add_cell_rows(layout: Tree, layer: str, items: list[dict[str, Any]], maps: Maps,
                  mod: Sequence[Record]) -> None:
    """Give each name item `cell_rows`: the cells it relates to, each with
    the name the layer's chain shows for it (tools/mods/cells.py#CellRows,
    TOOL-0695). A `names` item's records, or the item's own record, are
    the ones whose locks and placements count. The masters' and the
    ancestors' records are the ones the maps loaded already."""
    rows: cells.CellRows | None = None
    for item in items:
        if item['field'] != mod_names.FIELD:
            continue
        if rows is None:
            rows = cells.cell_rows(layout, layer, mod,
                                   [found.records for found in maps.english_files])
        ids = [str(rec['id']) for rec in item['records']] if 'records' in item \
            else [str(item['id'])]
        found = rows.of(item['en'], ids)
        if found:
            item['cell_rows'] = found


def add_audience(layer: str, items: list[dict[str, Any]]) -> None:
    """Put into each spoken line's `context` who hears it in each shipped
    build the layer's text reaches (tools/checks/audience.py#Hearing), as
    core's items carry it (TOOL-0548); the builds are read once."""
    lines = {(engine_fold(str(i['meta']['topic'])), engine_fold(str(i['id'])))
             for i in items if i['type'] == 'DialogueInfo'}
    if not lines:
        return
    hearing = edit_batch.hearing_of(layer, lines)
    told = {i['meta']['key'] for i in items
            if i['type'] == 'DialogueInfo' and 'line' not in i['context']}
    for item in items:
        # A literal's line says it, when that is an item too.
        if item['type'] == 'DialogueInfo' and not (
                'line' in item['context'] and item['meta']['key'] in told):
            heard = hearing.line(str(item['meta']['topic']), str(item['id']))
            if heard:
                item['context']['audience'] = heard


def add_verdicts(layout: Tree, layer: str, items: list[dict[str, Any]],
                 made: generate.Generated) -> None:
    """Give each female twin's item (`twin_of`, not a `speaker_copy`, which
    splits its line by speaker sex and takes no player-sex verdict) its
    male line's current twin verdict as a flag,
    `player-sex:verdict:<words> [<shape>] why: <note>`, as core's twins take it from `player_sex_scan --report`
    (tools/checks/player_sex_scan.py#verdict_match), and mark the items
    that need no writer (`copy_only`). The verdict is the one the scan
    reads for the male line as the build places it
    (tools/checks/player_sex_scan.py#ModTables.current); a twin whose male
    line has none is named on stderr and gets no flag."""
    twins = [item for item in items if item['type'] == 'DialogueInfo' and item.get('twin_of')
             and not item.get('speaker_copy')]
    if not twins:
        return
    plugin = layout.layer(layer).mod
    assert plugin is not None
    tables = scan.mod_tables(layout, layer)
    lines = {(engine_fold(str(dial['id'])), engine_fold(str(rec['id']))): rec
             for rec, dial in generate.with_dialogue(made.placed)
             if dial is not None and rec.get('type') == 'DialogueInfo'}
    tag = player_sex.REPORT_CATEGORY + ':'
    missing: set[str] = set()
    for item in twins:
        topic, male = str(item['meta']['topic']), str(item['twin_of'])
        rec = lines.get((engine_fold(topic), engine_fold(male)))
        row = None
        if rec is not None:
            labels = scan.choices(str(rec.get('script_text') or ''))
            row = tables.current(plugin, male, topic,
                                 review.review_hash(str(rec.get('text') or ''), labels,
                                                    (rec.get('data') or {}).get('dialogue_type')))
        if row is None or row.verdict != review.TWIN:
            missing.add(f'{topic}:{male}')
            continue
        item['flags'] = [flag for flag in item['flags'] if not str(flag).startswith(tag)] \
            + [tag + scan.verdict_match(row)]
        why = copy_only(item, row)
        if why:
            item[PREWRITTEN] = why
    if missing:
        print(f'batch extract: {len(missing)} male lines of female twins have no current twin '
              'verdict, so their twins carry none: ' + ', '.join(sorted(missing)[:10])
              + (' ...' if len(missing) > 10 else ''), file=sys.stderr)


# An item a script answered (`copy_only`): the writers skip a chunk of them,
# and its reason is the note of its entry (`write_prewritten`).
PREWRITTEN = 'prewritten'


def copy_only(item: dict[str, Any], row: review.Row) -> str:
    """Why a female twin's item needs no writer, or "": its answer is its
    male line's Spanish (`pair.other_es`), since the twin verdict `row`
    changes nothing it says. Core's split copies the male line's result
    script, and core's report hands a writer a twin's Choice labels only
    when the verdict's shape is "choice label" or a piece of its words is in
    a label, and its text only when the shape is not "choice label"
    (tools/checks/player_sex_scan.py#report_rows). The same rule holds for
    each of a mod twin's items, judged on the male Spanish it would copy:
    a literal outside that rule, or a text whose verdict is about its
    labels alone, copies it. An item with Spanish of its own other than
    that is the writer's. The verdict's words are matched in the text as
    the game shows it, as its hash reads it (TOOL-0804); a literal is
    shown as written."""
    pair = item.get('pair') or {}
    male = str(pair.get('other_es') or '')
    said = markers.shown_as(male, (item.get('meta') or {}).get('dialogue_type')) \
        if item['field'] == 'text' else male
    if pair.get('half') != 'female' or not male.strip() or item.get('es') not in ('', male) \
            or review.names_any(row.words, [said]):
        return ''
    if item['field'].endswith(mod_store.LITERAL) and row.shape != review.CHOICE_SHAPE:
        return (f'prewritten: copies its male line\'s; the verdict changes "{row.words}" '
                f'[{row.shape}], which this literal does not say')
    if item['field'] == 'text' and row.shape == review.CHOICE_SHAPE:
        return (f'prewritten: copies its male line\'s; the verdict changes "{row.words}" '
                'in its Choice labels only')
    return ''


def write_prewritten(path: Path, items: list[dict[str, Any]]) -> bool:
    """Write `<path stem>.out.json`, the workflow's writer output, when every
    item of the batch file `path` is PREWRITTEN: each its male line's
    Spanish, its reason as the note. Returns whether it wrote one."""
    if not items or not all(PREWRITTEN in item for item in items):
        return False
    rows = [{'type': item['type'], 'id': item['id'], 'field': item['field'],
             'es_new': item['pair']['other_es'], 'note': item[PREWRITTEN],
             **{key: item[key] for key in ('unprotect', 'meta') if key in item}}
            for item in items]
    path.with_suffix('.out.json').write_text(
        json.dumps(rows, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return True


def extract(args: argparse.Namespace) -> int:
    layout = tree()
    run: mod_strings.Run | None = None
    if args.journal or args.topic:
        if args.report:
            raise ValueError('--journal and --topic list the strings: give "" as the report')
        run = mod_strings.fresh(layout, args.layer)
        found, picks = mod_strings.picked(run.made, mod_strings.Selection(
            frozenset(), frozenset(), frozenset(mod_strings.NEEDED),
            tuple(args.journal), tuple(args.topic)))
        rows = mod_strings.rows_of(found, picks)
    else:
        rows = mod_strings.read_tsv(Path(args.report))
    types = {t.strip().lower() for t in (args.types or '').split(',') if t.strip()}
    together = read_together(Path(args.together)) if getattr(args, 'together', None) else None
    extract_items(layout, args.layer, rows, Path(args.out), args.chunk, args.context,
                  types or None, args.limit, together, run)
    return 0


def spoken_strings(made: generate.Generated) -> list[dict[str, Any]]:
    """The INFO texts of a build, as `linkmap.text_moves` reads them."""
    return [s.row() for s in made.strings
            if s.where.type == 'DialogueInfo' and s.field == 'text']


def is_spoken(found: generate.Resolved) -> bool:
    """A Topic, Greeting or Persuasion line's text, whose links the
    manifest declares (tools/links/linkmap.py#is_spoken)."""
    return found.field == 'text' and linkmap.is_spoken(found.where.type,
                                                       found.where.dialogue_type)


def journal_entry(found: generate.Resolved, rec: Record | None) -> bool:
    """A journal entry's text, which the journal parses as hypertext, so
    it may mark a markup topic (DEC-0720); a quest name's is shown raw
    (tools/tree/protect.py#links_text). `rec` is the mod's record."""
    return (rec is not None and found.where.type == 'DialogueInfo' and found.field == 'text'
            and found.where.dialogue_type == 'Journal'
            and protect.links_text('DialogueInfo', 'Journal', rec.get('quest_state')))


# --- apply --------------------------------------------------------------------------

@dataclass
class Links:
    """What a batch does to the layer's own manifest: the failures, and the
    rows it adds and drops (`linkmap.check_rewrites` over `mod_spoken`);
    `after` are the rows its lines read then, the parent's among them."""
    failures: list[tuple[str, str]]
    added: list[linkmap.Row]
    dropped: list[linkmap.Row]
    rows: list[linkmap.Row]
    path: str
    game: linkmap.ModSpoken
    after: linkmap.Manifest


def links_of(layer: str, made: generate.Generated, rewrites: list[linkmap.Rewrite],
             maps: Maps | None = None) -> Links:
    """Judge the batch's spoken lines against the parent's rows (as the
    layer reads them: `linkmap.layer_rows`) and the layer's own, as core's
    apply does. The parent's file is read-only: a parent `link` row the
    batch unprotects becomes the layer's `drop` row, whose note the
    `unprotect` entry [topic, note] gives (the mod's English no longer makes
    the link); a `links_new` link that a drop row hides takes the drop row
    out instead. A parent row the batch restates (a note on a link the line
    keeps, an en-* row of the same English topic) becomes the layer's own
    row, which replaces it (`linkmap.layer_rows`). A parent en-* row no
    line uses any more is left to the parent. Only the layer's
    own file changes."""
    game = linkmap.mod_spoken(layer, made.placed, spoken_strings(made), maps)
    result = linkmap.check_rewrites(game.spoken, game.parent_rows + game.own_rows, rewrites)
    failures = list(result.failures)
    parent = {row.key() for row in game.parent_rows}
    notes = {(engine_fold(rw.id), engine_fold(name)): note
             for rw in rewrites for name, note in rw.unprotect_notes.items()}
    restated = {row.key() for row in result.added}
    dropped: list[linkmap.Row] = []
    added: list[linkmap.Row] = []
    for row in result.dropped:
        if row.key() not in parent:
            dropped.append(row)
        elif row.key() in restated:
            continue
        elif row.kind == linkmap.LINK:
            note = notes.get((engine_fold(row.id), engine_fold(row.topic)), '')
            if not note:
                failures.append((row.id, f'the link row {row.shown()} is the parent\'s; '
                                 'a mod layer drops it only with a note saying why the '
                                 'mod\'s English no longer makes the link: "unprotect": '
                                 f'[["{row.topic}", "<note>"]]'))
                continue
            added.append(linkmap.Row(linkmap.DROP, row.id, row.dialogue, row.topic, '',
                                     note))
    drops = {row.key(): row for row in game.drops}
    hidden = {row.key(): row for row in game.hidden}
    for row in result.added:
        if row.kind == linkmap.LINK and row.key() in drops:
            dropped.append(drops.pop(row.key()))
            # The parent's row comes back; a count it does not hold stays
            # the layer's own row, which replaces it (rule M).
            back = hidden.get(row.key())
            if back is not None and back.count != row.count:
                added.append(row)
        else:
            added.append(row)
    gone = {row.key() for row in dropped}
    rows = [row for row in game.own_rows + game.drops if row.key() not in gone] + added
    return Links(failures, added, dropped, rows, game.own_path, game,
                 linkmap.Manifest(result.rows))


def english_game(layout: Tree, layer: str, maps: Maps, source: Sequence[Record]) -> merge.State:
    """The English game with the mod's `source` loaded last."""
    return merge.load(maps.english_files
                      + [merge.plugin_file(str(layout.layer(layer).mod), list(source))])


def english_links(layout: Tree, maps: Maps, english: merge.State,
                  spoken: linkmap.ModSpoken) -> linkmap.EnglishLinks:
    """The links the lines of `english` make (`english_game`), its actors
    placed as `linkmap check` places them (`linkmap.world_files`)."""
    return linkmap.EnglishLinks(
        spoken.spoken, linkmap.game_records(english), [str(layout.english(m)) for m in maps.masters],
        str(layout.aligned(maps.translation)), linkmap.ancestry_registry(maps),
        linkmap.placements(linkmap.world_files(maps.layer.id)))


def encoded(es: str) -> tuple[list[str], int]:
    """A Spanish text's size in the plugin's bytes, or why it has none."""
    try:
        return [], len(es.encode(generate.ENCODING))
    except UnicodeEncodeError as error:
        return [f'a character Windows-1252 lacks: {error}'], 0


def typography_problems(location: str, name: str, es: str, english: str,
                        kept: keeps.Keeps | None = None,
                        lexicon: Sequence[typography.Calque] | None = None) -> list[str]:
    """The `typography` problems of a text that the layer's keep rows
    `kept` leave, as the layer's check filters them (typography.py#unkept);
    `lexicon` is the layer's `calque` rows (typography.py#calque_rows)."""
    found = typography.problems_of(typography.Text(location, name, es, english), lexicon)
    if kept is not None:
        found = typography.unkept(found, kept)
    return [problem.line() for problem in found]


def text_problems(location: str, name: str, es: str, english: str,
                  kept: keeps.Keeps | None = None,
                  lexicon: Sequence[typography.Calque] | None = None) -> list[str]:
    """What the plugin's encoding and `typography` say of a Spanish text."""
    return encoded(es)[0] + typography_problems(location, name, es, english, kept, lexicon)


def rationale_problems(rationale: Any) -> list[str]:
    if rationale is not None and (not isinstance(rationale, str)
                                  or len(rationale) > tree_notes.LIMIT):
        return [f'rationale must be text of at most {tree_notes.LIMIT} characters']
    return []


def width_problems(budgets: mod_widths.Budgets | None, es: str,
                   records: list[tuple[str, Record | None]]) -> list[str]:
    """A name wider than the narrowest list of the records that show it
    (tools/mods/widths.py), with that record, its list and both widths."""
    over = budgets.over(es, records) if budgets is not None else None
    return [f'{es!r} is {over.line()}; shorten it by the rungs of DEC-0025'] if over else []


def marker_problems(found: generate.Resolved, es: str, marked: set[str],
                    forms: Mapping[str, str], rec: Record | None = None,
                    live: Callable[[], set[str]] | None = None,
                    declared: Callable[[], phrase_forms.Declared] | None = None
                    ) -> list[str]:
    """Where `es` carries an explicit link `@form#` the engine would show or
    that opens no live topic of the game. A spoken line's text and a
    journal entry's may carry one, a quest name's none (`journal_entry`
    over the mod's `rec`); no other text holds a marker. A form opens its
    phrase-forms row's topic (`forms`), else the topic its fold names: a
    mod layer's topic (`marked`, by engine_fold;
    tools/links/markup.py#topics) or any other live one, which `live`
    gives (engine_fold) and is asked only for a form no mod layer's topic
    takes. Every topic takes the same rule (plan
    docs/plans/impl/261210-2200-core-markup-links.md, C1). A topic of a
    layer outside the game that `declared` (phrase_forms.py#Declared) gives
    for this line passes too (DEC-0814). Whether a spoken line declares its markers is `linkmap`'s
    to judge (`links_of`)."""
    found_forms = [form for _beg, _end, form in markers.explicit(es)]
    if not found_forms:
        return []
    if not is_spoken(found) and not journal_entry(found, rec):
        return ['an explicit link @...# where the engine shows the marks: only a Topic, '
                'Greeting or Persuasion line or a journal entry (not a quest name) takes one']
    other = [form for form in found_forms
             if engine_fold(markers.standard_form(form, forms)) not in marked]
    if other and live is not None:
        known = live()
        other = [form for form in other
                 if engine_fold(markers.standard_form(form, forms)) not in known]
    if other and declared is not None:
        allowed = declared().topics(found.where.id, found.where.topic)
        other = [form for form in other
                 if engine_fold(markers.standard_form(form, forms)) not in allowed]
    if not other:
        return []
    return ['an explicit link that opens no live topic (a form other than a topic id takes '
            'a phrase-forms row): ' + ', '.join(f'@{form}#' for form in other)]


def problems_of(item: dict[str, Any], found: generate.Resolved | None,
                budgets: mod_widths.Budgets | None = None,
                rec: Record | None = None, kept: keeps.Keeps | None = None,
                lexicon: Sequence[typography.Calque] | None = None) -> list[str]:
    """Why an item cannot be written; with `budgets`, a name is measured
    against its record `rec`; `kept` are the layer's typography keep rows
    and `lexicon` its `calque` rows."""
    es = item.get('es_new')
    if found is None:
        return ['names no visible string of the source now (meta.key, field and '
                'meta.english must be the extracted ones; copy the input meta)']
    if not isinstance(es, str) or not es.strip():
        return ['es_new is empty']
    out, size = encoded(es)
    if found.field.endswith(mod_store.LITERAL) and ('"' in es or '\n' in es or '\r' in es):
        out.append('a script literal holds no double quote and no line break')
    if found.where.type == 'Header' and size > generate.DESCRIPTION_BYTES:
        out.append(f'{size} bytes; the header holds {generate.DESCRIPTION_BYTES}')
    # A header has no id: the layer check and its keep rows name it `Header`.
    record = f'{found.where.type}:{found.where.id}' if found.where.id else found.where.type
    out += typography_problems(record, found.field, es, found.english, kept, lexicon)
    if found.field == mod_names.FIELD:
        out += width_problems(budgets, es, [(found.where.shown, rec)])
    return out + rationale_problems(item.get('rationale'))


Plan = list[tuple[dict[str, Any], generate.Resolved, Record | None]]
# A `names` row to set (spanish, note) or delete (None).
RowEdit = tuple[str, str] | None


@dataclass
class NameAnswer:
    """What one grouped name item does: the row edit (absent when the
    table already says it), and the own entries of its records that must
    differ from the row."""
    problems: list[str]
    key: mod_names.Key | None = None
    edit: RowEdit = None
    changes_row: bool = False
    own: Plan | None = None


def name_answer(item: dict[str, Any], members: dict[mod_names.Key, list[generate.Resolved]],
                others: dict[mod_names.Key, list[generate.Resolved]], names: mod_names.Names,
                source: dict[str, Record], store: mod_store.Store,
                budgets: mod_widths.Budgets | None = None,
                kept: keeps.Keeps | None = None,
                lexicon: Sequence[typography.Calque] | None = None) -> NameAnswer:
    """Judge one grouped name item (`name_item`): `es_new` becomes the
    layer's row for the name, with `rationale` as its note ("" drops it,
    absent keeps the row's). An answer that says what the lookup gives
    with no row of the layer (an ancestor's row, core's one rendering) is
    no row: it writes nothing, or deletes the layer's row that departs. One
    that departs from that needs a note (tools/mods/names.py#Names.table_problems).
    A record whose name must differ from the row is an entry of `own`,
    {key, es_new, rationale}: an own entry with its reason as the record's
    `_note`, as plan/261126-1044/D6 asks; a row every record departs from
    would be a row no record takes. A record that has its own entry
    already (one of `others`) may be restated, so a batch applies twice.
    With `budgets`, the row fits the narrowest list among the records that
    take it, and each own entry its own record's (tools/mods/widths.py)."""
    meta = item.get('meta')
    kind = str(meta.get('names', '')) if isinstance(meta, dict) else ''
    english = str(meta.get('english', '')) if isinstance(meta, dict) else ''
    key = (kind, english)
    takers = members.get(key)
    if not takers:
        return NameAnswer([f'no record of the source takes the shared {kind} name {english!r} '
                           'now (meta.names and meta.english must be the extracted ones; copy '
                           'the input meta)'])
    es = item.get('es_new')
    if not isinstance(es, str) or not es.strip():
        return NameAnswer(['es_new is empty'])
    problems = text_problems(f'{NAMES_TYPE}:{kind}:{english}', mod_names.FIELD, es, english,
                             kept, lexicon)
    rationale = item.get('rationale')
    problems += rationale_problems(rationale)
    if any(c in text for text in (es, rationale or '') if isinstance(text, str)
           for c in '\t\r\n'):
        problems.append('a `names` row holds no tab and no line break')
    owned = [o for o in others.get(key, []) if o.status == generate.OWN]
    by_key = {engine_fold(m.where.shown): m for m in takers + owned}
    own: Plan = []
    seen: set[str] = set()
    entries = item.get('own') or []
    if not isinstance(entries, list):
        problems.append('own must be a list of {key, es_new, rationale}')
        entries = []
    for entry in entries:
        shown_key = str(entry.get('key', '')) if isinstance(entry, dict) else ''
        found = by_key.get(engine_fold(shown_key))
        where = f'own {shown_key or entry!r}'
        if found is None:
            problems.append(f'{where}: no record of the item has that key (records[].key)')
            continue
        if engine_fold(shown_key) in seen:
            problems.append(f'{where}: given twice')
            continue
        seen.add(engine_fold(shown_key))
        own_es, why = entry.get('es_new'), entry.get('rationale')
        if not isinstance(own_es, str) or not own_es.strip():
            problems.append(f'{where}: es_new is empty')
            continue
        if not isinstance(why, str) or not why.strip():
            problems.append(f'{where}: an own entry departs from the row only with a rationale '
                            "saying why (the record's `_note`)")
        if own_es == es:
            problems.append(f'{where}: says what the row says; drop the entry')
        problems += [f'{where}: {p}' for p in text_problems(
            f'{found.where.type}:{found.where.id}', mod_names.FIELD, own_es, english, kept,
            lexicon)]
        problems += [f'{where}: {p}' for p in rationale_problems(why)]
        problems += [f'{where}: {p}' for p in width_problems(
            budgets, own_es, [(found.where.shown, source.get(found.where.record))])]
        if (found.status == generate.OWN and found.spanish == own_es
                and store.notes.get(found.where.key) == why):
            continue    # the entry says it already
        own.append(({'es_new': own_es, 'rationale': why}, found,
                    source.get(found.where.record)))
    if all(engine_fold(m.where.shown) in seen for m in takers):
        problems.append('every record departs from the shared name in an own entry; '
                        'answer the name they share and keep only the records that differ')
    else:
        problems += width_problems(budgets, es, [
            (m.where.shown, source.get(m.where.record)) for m in takers
            if engine_fold(m.where.shown) not in seen])
    if problems:
        return NameAnswer(problems)
    try:
        below = names.below(key)
    except MapError:
        below = None   # core's renderings: only a row settles them
    row = names.own.by_key.get(key)
    if (row is not None and row.note and row.spanish != es and not isinstance(rationale, str)
            and (below is None or below.spanish != es)):
        return NameAnswer([f"the row's note ({row.note!r}) explains {row.spanish!r}: a rationale "
                           'keeps or rewrites it, or "" drops it'])
    note = (rationale if isinstance(rationale, str) else row.note if row is not None
            else '').strip()
    answer = NameAnswer([], key, None, False, own)
    if below is not None and below.spanish == es:
        answer.changes_row = row is not None
        return answer
    if below is not None and not note:
        return NameAnswer([f"{es!r} departs from {below.where}'s {below.spanish!r}: a rationale "
                           "says why (the row's note), or answer theirs"])
    answer.edit = (es, note)
    answer.changes_row = row is None or (row.spanish, row.note) != answer.edit
    return answer


def identity(found: generate.Resolved, like: Record | None) -> Record:
    where = found.where
    if where.type == 'Header':
        return {'type': 'Header'}
    rec: Record = {'type': where.type}
    for name in mod_store.IDENTITY.get(where.type, ('type', 'id'))[1:]:
        rec[name] = where.id if like is None else (like.get(name) or where.id)
    if where.type == 'DialogueInfo':
        rec['id'] = where.id
    return rec


def write(layout: Tree, layer: str, store: mod_store.Store, plan: Plan) -> int:
    """Write the planned items into the store; returns the records changed."""
    records: dict[mod_store.Key, tuple[str, Record]] = {}
    topics: dict[str, Record] = {}
    for _path, topic, rec in store.records:
        if rec.get('type') == 'Dialogue':
            topics.setdefault(mod_store.fold(rec['id']), rec)
        else:
            records[mod_store.store_key(rec, topic)] = (topic, rec)
    changed: set[mod_store.Key] = set()
    for item, found, like in plan:
        key = found.where.key
        topic, rec = records.get(key) or (found.where.topic, identity(found, like))
        records[key] = (topic, rec)
        if found.where.type == 'DialogueInfo':
            topics.setdefault(mod_store.fold(topic), mod_store.topic_record(
                topic, found.where.dialogue_type or 'Topic'))
        if found.field.endswith(mod_store.LITERAL):
            base = found.field.removesuffix(mod_store.LITERAL)
            rec.setdefault(mod_store.LITERALS, {}).setdefault(base, {})[found.english] = \
                item['es_new']
        else:
            mod_store.set_field(rec, found.field, item['es_new'], like)
            rec.setdefault(mod_store.ENGLISH, {})[found.field] = mod_store.fingerprint(
                found.english)
        if 'rationale' in item:
            if item['rationale']:
                rec[mod_store.NOTE] = item['rationale']
            else:
                rec.pop(mod_store.NOTE, None)
        changed.add(key)
    files: dict[str, list[tuple[str, Record]]] = {}
    for _key, (topic, rec) in records.items():
        files.setdefault(mod_store.file_for(str(rec['type'])), []).append((topic, rec))
    if 'Dialogue.json' in files:
        used = {mod_store.fold(t) for t, _r in files['Dialogue.json']}
        files['Dialogue.json'] += [(t, topics[t]) for t in sorted(used) if t in topics]
    # Only a file that holds a changed record is rewritten (in canonical
    # order); the others stay byte for byte as they are.
    dirty = {mod_store.file_for(str(records[key][1]['type'])) for key in changed}
    for name, part in files.items():
        if name in dirty:
            mod_store.write_file(store.home / name, part)
    return len(changed)


def spent_reviews(made: generate.Generated, plan: Plan) -> set[tuple[str, ...]]:
    """The format-reviewed rows the plan's strings stop using: each written
    REVIEWED string's own row, unless a reviewed twin the plan leaves is
    cleared through it (tools/mods/generate.py#Texts reads a twin's review
    from its male line's row)."""
    written = {(found.where.key, found.field, found.english) for _i, found, _r in plan}
    keys = {mod_store.review_key(found.where.key, found.field, found.english)
            for _i, found, _r in plan if found.status == generate.REVIEWED}
    for other in made.strings:
        if (other.status != generate.REVIEWED or not other.where.twin_of
                or (other.where.key, other.field, other.english) in written):
            continue
        key = other.where.key
        keys.discard(mod_store.review_key((key[0], key[1], mod_store.fold(other.where.twin_of)),
                                          other.field, other.english))
    return keys


def current_text(found: generate.Resolved, store: mod_store.Store) -> str:
    own = (store.literal(found.where.key, found.field.removesuffix(mod_store.LITERAL),
                         found.english)
           if found.field.endswith(mod_store.LITERAL) else store.field(found.where.key,
                                                                       found.field))
    return own.spanish if own is not None and found.status == generate.OWN else ''


@dataclass
class Loaded:
    """The layer's state a batch is judged against, loaded once (`load`),
    so the batches of one run share it until one of them writes (`Session`)."""
    layout: Tree
    layer: str
    maps: Maps
    made: generate.Generated
    current: dict[tuple[str, str, str], generate.Resolved]
    source: dict[str, Record]
    store: mod_store.Store
    budgets: mod_widths.Budgets | None
    members: dict[mod_names.Key, list[generate.Resolved]]
    others: dict[mod_names.Key, list[generate.Resolved]]
    kept: keeps.Keeps      # the layer's typography keep rows
    lexicon: tuple[typography.Calque, ...]   # its `calque` rows (typography.py#calque_rows)
    # The topics the game's mod layers define, which link only by markup,
    # by engine_fold, and the phrase forms their markers resolve through
    # (tools/links/markup.py#topics, tools/links/phrase_forms.py#forms).
    marked: set[str] = field(default_factory=set)
    forms: dict[str, str] = field(default_factory=dict)
    # The live Topic ids (engine_fold) of the layer's Spanish game and its
    # lines' owners (linkmap.py#line_owners), read once, only for a marker
    # no mod layer's topic takes (`live`, `declared`).
    live_topics: set[str] | None = None
    owners: linkmap.Owners | None = None
    # The topics of layers outside the game that their links.tsv declares
    # a line links (phrase_forms.py#Declared), read once.
    declared_rows: phrase_forms.Declared | None = None
    english_links: linkmap.EnglishLinks | None = None
    # Who offers each topic, read from the English game (tools/links/reach.py).
    reach: link_reach.Reach | None = None
    # The English game, kept only between `reach_of` and `english_of`, the
    # two readers of one load: it is the largest thing a run holds (TOOL-0732).
    english_state: merge.State | None = None
    # The copies the pending texts make (tools/mods/copies.py), by the
    # identity of the pending map they were built from.
    copies: tuple[int, mod_copies.Copies] | None = None

    def read_game(self) -> None:
        """Read `live_topics` and `owners` from the layer's Spanish game: its
        masters, its translation layers' plugins and its mod layers' placed
        plugins, as `links_of` reads them (linkmap.py#mod_spoken). Only they
        are kept: the game is large."""
        spoken, _game = linkmap.mod_side(self.layer, self.made.placed,
                                         spoken_strings(self.made), self.maps)
        self.live_topics, self.owners = set(spoken.spanish.names), spoken.owners

    def live(self) -> set[str]:
        """The live Topic ids of the layer's Spanish game, by engine_fold."""
        if self.live_topics is None:
            self.read_game()
        assert self.live_topics is not None
        return self.live_topics

    def declared(self) -> phrase_forms.Declared:
        """The topics a layer outside the game declares each line links
        (phrase_forms.py#Declared). A copy of a line (a sex twin, a
        speaker-split half, a copy of a copy) takes its line's, by the
        game's owners, as linkmap gives it the line's rows."""
        if self.declared_rows is None:
            if self.owners is None:
                self.read_game()
            assert self.owners is not None
            self.declared_rows = phrase_forms.Declared(
                phrase_forms.conditional_targets(self.layer, self.live(), self.layout),
                self.owners)
        return self.declared_rows

    def english_game(self) -> merge.State:
        if self.english_state is None:
            assert self.made.source is not None
            self.english_state = english_game(self.layout, self.layer, self.maps,
                                              self.made.source.records)
        return self.english_state

    def english_of(self, links: Links | None = None) -> linkmap.EnglishLinks:
        """The links the English lines make (`english_links`), read against
        the Spanish game of `links`, else the layer's as `links_of` reads it."""
        if self.english_links is None:
            spoken = links.game if links is not None else linkmap.mod_spoken(
                self.layer, self.made.placed, spoken_strings(self.made), self.maps)
            game = self.english_game()
            if self.reach is None:
                self.reach = link_reach.Reach.of_state(game)
            self.english_links = english_links(self.layout, self.maps, game, spoken)
            self.english_state = None
        return self.english_links

    def owed(self, found: generate.Resolved) -> set[str]:
        """The English topics (engine_fold) a spoken line's English owes
        (linkmap.py#EnglishLinks.owed); none for a journal entry."""
        if not is_spoken(found):
            return set()
        return self.english_of().owed(found.where.id, found.where.topic, found.english)

    def reach_of(self) -> link_reach.Reach:
        if self.reach is None:
            self.reach = link_reach.Reach.of_state(self.english_game())
            if self.english_links is not None:
                self.english_state = None
        return self.reach

    def copies_of(self, pending: Mapping[mod_copies.Key, mod_copies.Pending]
                  ) -> mod_copies.Copies:
        """The copies of the layer's strings with `pending` over them, built
        once per pending map."""
        if self.copies is None or self.copies[0] != id(pending):
            assert self.made.source is not None
            actors = [*(rec for english in self.maps.english_files for rec in english.records),
                      *self.made.source.records]
            self.copies = (id(pending), mod_copies.Copies(
                self.made.strings, self.source, pending,
                mod_copies.keep_files(self.layout, self.layer),
                mod_copies.sex_words(self.layout, self.layer),
                mod_copies.characters(actors), mod_copies.placed_sexes(self.made.placed)))
        return self.copies[1]

    def reach_problems(self, found: generate.Resolved, es: str, note: str) -> list[str]:
        """Each marker of `es` whose mod topic neither the line's speaker
        nor its quest offers (tools/links/reach.py), unless the record's
        `note` names the marker `@form#`: a line that means another quest's
        topic says why there (TOOL-0733). A marker of a topic the line's
        English owes (`owed`) passes too: linkmap fails the line without
        it, and reach's rules cannot see an actor who says a line by its
        class and answers the topic by its id (TOOL-0832)."""
        where = found.where
        if where.type != 'DialogueInfo' or found.field != 'text' or '@' not in es:
            return []
        rec = self.source.get(where.record)
        if rec is None or not (is_spoken(found) or journal_entry(found, rec)):
            return []
        out: list[str] = []
        line = link_reach.line_of(rec, where.topic, where.dialogue_type)
        owed: set[str] | None = None   # read only for a marker reach refuses
        for _beg, _end, form in markers.explicit(es):
            spanish = engine_fold(markers.standard_form(form, self.forms))
            if spanish not in self.marked or f'@{form}#' in note:
                continue
            english = sorted(self.maps.es_to_en.get(spanish) or {spanish})
            reach = self.reach_of()
            if any(reach.offered(topic, line) for topic in english):
                continue
            if owed is None:
                owed = self.owed(found)
            if any(engine_fold(topic) in owed for topic in english):
                continue
            topic = english[0]
            out.append(f'@{form}# opens the topic {reach.names.get(topic, topic)!r}, which '
                       f'neither this line\'s speaker nor its quest offers '
                       f'({reach.speakers(topic)}): if the English link is an accident, drop '
                       f'the marker (a spoken line declares an en-accident row); if the line '
                       f'means that topic, its note names @{form}# and says why (TOOL-0733)')
        return out

    def not_carried(self, links: Links, rewrites: list[linkmap.Rewrite],
                    english: Mapping[tuple[str, str], str]) -> list[tuple[str, str]]:
        """The English links the batch's lines neither carry nor declare
        (linkmap.py#EnglishLinks.not_carried), (line, message); `english`
        gives each line's by (id, topic)."""
        found = self.english_of(links)
        return [(rw.id, message) for rw in rewrites
                for message in found.not_carried(
                    rw.id, rw.topic, english[(rw.id, rw.topic)], rw.text, links.after)]

    def unnamed(self, links: Links, rewrites: list[linkmap.Rewrite],
                english: Mapping[tuple[str, str], str]) -> list[tuple[str, str]]:
        """(line, English topic) for each topic with no Spanish id yet that
        a line's English links whole (linkmap.py#EnglishLinks.unnamed)."""
        found = self.english_of(links)
        return [(rw.id, name) for rw in rewrites
                for name in found.unnamed(rw.id, rw.topic, english[(rw.id, rw.topic)])]


def load(layout: Tree, layer: str, maps: Maps,
         english: mod_source.Source | None = None) -> Loaded:
    """A fresh generator run and the tables a batch is judged against. The
    English source is the run's own (`Generated.source`), read once."""
    made = mod_strings.generated(layout, layer, maps, english)
    assert made.source is not None
    current = {(engine_fold(mod_store.show_key(s.where.key)), s.field, s.english): s
               for s in made.strings}
    source = dict(mod_source.keyed(made.source.records))
    budgets = mod_widths.budgets(layout, layer, [
        *(rec for english in maps.english_files for rec in english.records), *source.values()])
    members, others = shared_names(made.strings, source)
    return Loaded(layout, layer, maps, made, current, source, mod_store.read(layout, layer),
                  budgets, members, others, typography.keep_rows(layer),
                  typography.calque_rows(layer),
                  markup.topics(markup.keywords(layer, layout)), phrase_forms.forms(layer))


class Session:
    """The batches of one layer applied in one process (`batch apply-each`,
    which `just run finish` runs). The parent's maps and the pinned English
    source load once: a batch writes only the layer's own files, never
    those. The layer's own state is loaded again after a batch that wrote,
    so each batch is judged against the files as the one before left them,
    as separate processes would judge it.

    While `collecting` (a real `apply-each`), a batch of records is only
    judged, against the state before any write, and kept by its path with
    the lines it printed; `commit` then writes every batch no other one
    touches in one go (`partition`). A cell batch is never collected: its
    rows are judged among each other (`shown`), so it runs alone, after a
    staged dry run.

    While `staging` (`apply-each`: its dry run, and a real one's
    collecting), each cell batch is judged against the rows the cell
    batches before it would leave (tools/mods/cells.py#judge), so a
    cross-chunk finding fails the dry run, and a real run writes nothing
    when one would fail (TOOL-0694)."""

    def __init__(self, layout: Tree, layer: str) -> None:
        self.layout = layout
        self.layer = layout.layer(layer).id
        self.maps: Maps | None = None
        self.english: mod_source.Source | None = None
        self.loaded: Loaded | None = None
        self.cells: cells.Chain | None = None
        self.topics: Any = None    # tools/mods/topic_ids.py#Chain, on first use
        self.collecting: dict[str, Judged | None] | None = None
        self.staging = False
        # The proposed texts of every file of an `apply-each` (`pend`): each
        # file's copies are judged against all of them (tools/mods/copies.py).
        self.pending: dict[mod_copies.Key, mod_copies.Pending] | None = None

    def pend(self, paths: Sequence[str]) -> None:
        """Read the proposed texts of every file `paths` names, so each is
        judged against the others' copies (TOOL-0733). A file that is no
        list of items is left to its own `apply` to refuse."""
        files: list[tuple[str, list[Any]]] = []
        for path in paths:
            try:
                items = json.loads(Path(path).read_text(encoding='utf-8'))
            except (OSError, ValueError):
                continue
            if isinstance(items, list):
                files.append((path, expanded(items)))
        self.pending = mod_copies.pending_of(files)

    def stage(self, on: bool) -> None:
        """Start or end staging cell and topic batches, from the layer's files."""
        self.staging = on
        if self.cells is not None:
            self.cells.staged = None
        if self.topics is not None:
            self.topics.staged = None

    def state(self) -> Loaded:
        if self.loaded is None:
            # A sibling shares only the caches that read the parent.
            maps = (self.maps.sibling(self.layer) if self.maps is not None
                    else Maps(self.layout, self.layer))
            with generate.collector_paused():
                self.loaded = load(self.layout, self.layer, maps, self.english)
            self.maps, self.english = maps, self.loaded.made.source
        return self.loaded

    def apply(self, args: argparse.Namespace) -> int:
        items = json.loads(Path(args.batch).read_text(encoding='utf-8'))
        if not isinstance(items, list):
            print(f'batch: {args.batch}: not a list of items', file=sys.stderr)
            return 1
        items = expanded(items)
        from tools.mods import topic_ids
        if topic_ids.is_topics(items) is not False:
            return self.apply_topics(items, args)
        kind = cells.is_cells(items)
        if kind is None:
            print(f'batch: {args.batch}: a batch of `cells` items holds nothing else',
                  file=sys.stderr)
            return 1
        if kind:
            # A cell batch writes only the layer's table, which each judgment
            # reads again, so its chain loads once and no generator runs.
            if self.cells is None:
                self.cells = cells.load_chain(self.layout, self.layer)
            if self.collecting is not None:
                self.collecting[args.batch] = None    # it runs alone, after the others
                args = argparse.Namespace(**{**vars(args), 'dry_run': True})
            return cells.judge(items, self.cells, args, staged=self.staging)[0]
        pending = (self.pending if self.pending is not None
                   else mod_copies.pending_of([(args.batch, items)]))
        if self.collecting is not None:
            judged = assess(items, self.state(), args, pending)
            # `commit` judges the links of the batches it writes again, all
            # together (`write_all`), so a kept batch drops its own: they
            # hold a copy of the layer's spoken lines and manifest, which
            # over a run's chunks outgrew the machine (TOOL-0732).
            self.collecting[args.batch] = replace(judged, links=None)
            return judged.code
        try:
            code, wrote = judge(items, self.state(), args, pending)
        except BaseException:
            self.loaded = None   # a batch that broke off may have written part of it
            raise
        if wrote:
            self.loaded = None
        return code

    def apply_topics(self, items: list[Any], args: argparse.Namespace) -> int:
        """A batch of `topics` items (tools/mods/topic_ids.py): judged as a
        cell batch is, alone and staged; a write stales the loaded state."""
        from tools.mods import topic_ids
        if not topic_ids.is_topics(items):
            print(f'batch: {args.batch}: a batch of `topics` items holds nothing else',
                  file=sys.stderr)
            return 1
        if self.topics is None:
            if self.maps is None:
                self.maps = Maps(self.layout, self.layer)
            self.topics = topic_ids.load_chain(self.layout, self.layer,
                                               self.maps.sibling(self.layer))
        if self.collecting is not None:
            self.collecting[args.batch] = None    # it runs alone, after the others
            args = argparse.Namespace(**{**vars(args), 'dry_run': True})
        if not self.staging:
            self.topics.staged = None
        code, wrote = topic_ids.judge(items, self.topics, args, staged=self.staging)
        if wrote:
            self.loaded = None
        return code

    def commit(self, batches: Sequence[Judged]) -> list[str]:
        """Write `batches`, each judged against the current state and none
        touching another's (`partition`), in one write of each file; the
        summary line of each; a ValueError, with nothing written, when
        their links fail together."""
        state = self.state()
        if not any(batch.plan or batch.edits or batch.rewrites for batch in batches):
            return write_all(state, batches)    # no-ops: the state stays current
        try:
            return write_all(state, batches)
        finally:
            self.loaded = None


@dataclass
class Touched:
    """What a judged batch reads and writes, for `partition`: the store's
    record keys, the strings (record key, field, English) and the table
    keys (a `names` row's (kind, English))."""
    records: set[mod_store.Key]
    strings: set[tuple[mod_store.Key, str, str]]
    tables: set[tuple[str, ...]]

    def meets(self, other: Touched) -> bool:
        return bool(self.records & other.records or self.strings & other.strings
                    or self.tables & other.tables)


@dataclass
class Judged:
    """One batch judged against a state and not yet written (`assess`)."""
    code: int                    # 1: it fails, and nothing of it may be written
    plan: Plan
    edits: dict[mod_names.Key, RowEdit]
    rewrites: list[linkmap.Rewrite]
    links: Links | None
    noops: int
    failed: int
    counts: str                  # its links.tsv and names table counts
    touched: Touched


def partition(paths: Sequence[str], judged: Mapping[str, Judged | None]
              ) -> tuple[list[str], list[str]]:
    """The batches that can be written together, judged against one state,
    and those to apply one by one in order: a cell batch (None), and each
    batch whose records, strings or table keys another batch touches."""
    alone: set[str] = {path for path in paths if judged.get(path) is None}
    shared = [path for path in paths if path not in alone]
    for number, path in enumerate(shared):
        mine = judged[path]
        assert mine is not None
        for other in shared[number + 1:]:
            theirs = judged[other]
            assert theirs is not None
            if mine.touched.meets(theirs.touched):
                alone.update((path, other))
    return ([path for path in paths if path not in alone],
            [path for path in paths if path in alone])


def apply(args: argparse.Namespace) -> int:
    return Session(tree(), args.layer).apply(args)


def judge(items: list[Any], state: Loaded, args: argparse.Namespace,
          pending: Mapping[mod_copies.Key, mod_copies.Pending] | None = None
          ) -> tuple[int, bool]:
    """Judge a batch's items against `state` and, unless a dry run, write
    them; the exit code and whether anything was written."""
    judged = assess(items, state, args, pending)
    if judged.code or args.dry_run:
        return judged.code, False
    print(write_all(state, [judged], judged.links)[0])
    return 0, True


def write_all(state: Loaded, batches: Sequence[Judged],
              links: Links | None = None) -> list[str]:
    """Write the judged `batches` into the layer's files, each file once:
    the store, the format-reviewed rows the plans spend, the `names` rows
    and the layer's links.tsv, whose rows are judged again over every
    batch's rewrites unless `links` is that judgment. A `names` row it
    writes deletes each descendant layer's row of the key that now repeats
    it (tools/mods/names.py#prune_below). Returns each batch's output: a
    line per such row its keys deleted, then its summary line; refuses
    (ValueError) before writing when the links fail together."""
    layout, layer, made = state.layout, state.layer, state.made
    rewrites = [rewrite for batch in batches for rewrite in batch.rewrites]
    if links is None and rewrites:
        links = links_of(layer, made, rewrites, state.maps)
    if links is not None and links.failures:
        raise ValueError('the batches\' links fail together: ' + '; '.join(
            f'DialogueInfo:{line} links: {message}' for line, message in links.failures))
    plan = [entry for batch in batches for entry in batch.plan]
    edits: dict[mod_names.Key, RowEdit] = {}
    for batch in batches:
        edits.update(batch.edits)
    write(layout, layer, state.store, plan)
    mod_store.drop_reviews(layout, layer, spent_reviews(made, plan))
    pruned: list[mod_names.Pruned] = []
    unread = ''
    if edits:
        mod_names.update(layout, layer, edits)
        try:
            pruned = mod_names.prune_below(layout, layer, lambda: state.maps.core_names,
                                           set(edits))
        except mod_names.NamesError as error:
            unread = f'{mod_names.PRUNED.strip()} nothing below {layer}: {error}\n'
    if links and (links.added or links.dropped):
        linkmap.write_map(links.path, links.rows, layered=True)
    return [(unread if number == 0 else '')
            + ''.join(row.line() + '\n' for row in pruned if row.row.key in batch.edits)
            + f'batch apply: {len({found.where.key for _i, found, _r in batch.plan})} records in '
            f'the store of {layer}, {batch.noops} no-ops, {batch.failed} warnings, '
            f'{batch.counts}' for number, batch in enumerate(batches)]


def assess(items: list[Any], state: Loaded, args: argparse.Namespace,
           pending: Mapping[mod_copies.Key, mod_copies.Pending] | None = None) -> Judged:
    """Judge a batch's items against `state`, printing each finding, the
    diffs of a dry run and the rows it would change, and the dry run's
    summary line; nothing is written (`write_all`). `pending` holds the
    proposed texts of every file of the call (`Session.pend`), whose
    copies of this batch's lines must agree with its own (TOOL-0733);
    without it, the batch's own texts."""
    layout, layer, maps, made = state.layout, state.layer, state.maps, state.made
    current, source, store, budgets = state.current, state.source, state.store, state.budgets
    members, others = state.members, state.others
    plan: Plan = []
    rewrites: list[linkmap.Rewrite] = []
    spoken: dict[tuple[str, str], str] = {}
    noops = 0
    failed = 0
    names = mod_names.Names(layout, layer, lambda: maps.core_names)
    edits: dict[mod_names.Key, RowEdit] = {}
    named_keys: set[mod_names.Key] = set()
    touched = Touched(set(), set(), set())
    changing = 0   # the items that change something
    for item in items:
        if isinstance(item, dict) and item.get('type') == NAMES_TYPE:
            answer = name_answer(item, members, others, names, source, store, budgets,
                                 state.kept, state.lexicon)
            where = f"{NAMES_TYPE}:{item.get('id')}"
            if answer.key is not None and answer.key in named_keys:
                answer.problems.append('a second item of the name')
            if answer.key is not None:
                named_keys.add(answer.key)
                touched.tables.add(('names', *answer.key))
                # Every record the name reaches reads the row.
                touched.records.update(m.where.key for m in [*members.get(answer.key, ()),
                                                             *others.get(answer.key, ())])
            if answer.problems:
                failed += 1
                for problem in answer.problems:
                    print(f'batch: FAIL {where}: {problem}', file=sys.stderr)
                continue
            assert answer.key is not None and answer.own is not None
            if answer.changes_row:
                edits[answer.key] = answer.edit
            plan += answer.own
            if not answer.changes_row and not answer.own:
                noops += 1
                continue
            changing += 1
            if args.dry_run:
                for own, found, _rec in answer.own:
                    print(f'--- {found.where.shown} name (the row)')
                    print(f"+++ {found.where.shown} name (own entry): {own['es_new']}")
            continue
        meta = item.get('meta') if isinstance(item, dict) else None
        found = None
        if isinstance(meta, dict):
            found = current.get((engine_fold(str(meta.get('key', ''))), str(item.get('field')),
                                 str(meta.get('english', ''))))
        if found is not None:
            touched.records.add(found.where.key)
            touched.strings.add((found.where.key, found.field, found.english))
            if found.shared is not None:
                touched.tables.add(('names', *found.shared))
        where = f"{item.get('type')}:{item.get('id')} {item.get('field')}"
        problems = problems_of(item, found, budgets,
                               source.get(found.where.record) if found else None, state.kept,
                               state.lexicon)
        if found is not None and isinstance(item.get('es_new'), str):
            problems += marker_problems(found, item['es_new'], state.marked, state.forms,
                                       source.get(found.where.record), state.live,
                                       state.declared)
            note = (item['rationale'] if 'rationale' in item
                    else store.notes.get(found.where.key))
            problems += state.reach_problems(found, item['es_new'],
                                             note if isinstance(note, str) else '')
        if found is not None and isinstance(item.get('es_new'), str):
            rewrite, message = edit_batch.rewrite_of(
                item, {'id': found.where.id}, is_spoken(found), found.where.topic)
            if message:
                problems.append(message)
            elif rewrite is not None:
                rewrites.append(rewrite)
                spoken[(rewrite.id, rewrite.topic)] = found.english
        if problems:
            failed += 1
            for problem in problems:
                print(f'batch: FAIL {where}: {problem}', file=sys.stderr)
            if found is None or not args.force or not isinstance(item.get('es_new'), str):
                continue
        assert found is not None
        before = current_text(found, store)
        note_same = ('rationale' not in item
                     or (item['rationale'] or None) == store.notes.get(found.where.key))
        # The text the build already ships (core's, a reviewed one) is no
        # change either: an own copy of it would only shadow core's.
        ships = not found.refused and item['es_new'] == found.spanish
        if (before == item['es_new'] or ships) and note_same:
            noops += 1
            continue
        rationale = item.get('rationale')
        if (found.shared is not None and not problems
                and not (isinstance(rationale, str) and rationale.strip())):
            # The layer's `names` row decides this name (FU12): an own entry
            # on it is the exception, which says why.
            failed += 1
            print(f'batch: FAIL {where}: a shared name is a row of the `names` table: answer '
                  'its grouped item (extract it again), or give a rationale for an own entry',
                  file=sys.stderr)
            continue
        plan.append((item, found, source.get(found.where.record)))
        changing += 1
        if args.dry_run:
            print(f'--- {where} (current)')
            print(f'+++ {where} (es_new)')
            for line in difflib.unified_diff(before.splitlines(), item['es_new'].splitlines(),
                                             lineterm='', n=1):
                if not line.startswith(('---', '+++')):
                    print(line)
    for _item, found, _rec in plan:
        touched.records.add(found.where.key)
    if pending is None:
        pending = mod_copies.pending_of([(str(getattr(args, 'batch', '')), items)])
    for group in state.copies_of(pending).problems(str(getattr(args, 'batch', ''))):
        failed += 1
        print(f'batch: FAIL {group.message()}', file=sys.stderr)
    links = links_of(layer, made, rewrites, maps) if rewrites else None
    if links is not None:
        links.failures += state.not_carried(links, rewrites, spoken)
        # Not owed now (TOOL-0710), but owed once the topic is named (TOOL-0718).
        for line, name in state.unnamed(links, rewrites, spoken):
            print(f'batch: note DialogueInfo:{line} links {name!r} in English, a topic with no '
                  'Spanish id yet: once it has one, this line fails linkmap unless it carries it')
    for line, message in links.failures if links else ():
        failed += 1
        print(f'batch: FAIL DialogueInfo:{line} links: {message}', file=sys.stderr)
    judged = Judged(0, plan, edits, rewrites, links, noops, failed, '', touched)
    if failed and not args.force:
        print(f'batch apply: {failed} items fail; nothing written', file=sys.stderr)
        judged.code = 1
        return judged
    added, dropped = (links.added, links.dropped) if links else ([], [])
    for sign, rows in zip('-+', (dropped, added)):
        for row in rows:
            print(f'links.tsv: {sign} {row.shown()}' + (f' -- {row.note}' if row.note else ''))
    counts = f'links.tsv -{len(dropped)} +{len(added)} rows'
    judged.counts = f'{counts}, {name_rows(names, edits)}'
    reviews = mod_store.drop_reviews(layout, layer, spent_reviews(made, plan), dry_run=True)
    for row in reviews:
        print(f'format-reviewed: - {row.shown()} (now own Spanish)')
    if args.dry_run:
        # tools/runs/run_loop.py#DRY_LINE reads this line's shape.
        print(f'batch apply: {changing} items would change, {noops} no-ops, {failed} '
              f'warnings, {counts} (dry run)')
    return judged


def name_rows(names: mod_names.Names, edits: dict[mod_names.Key, RowEdit]) -> str:
    """Print the `names` rows the batch deletes and sets; their counts."""
    gone = added = 0
    file = names.own.path.name
    for key, edit in edits.items():
        row = names.own.by_key.get(key)
        if row is not None:
            gone += 1
            print(f'{file}: - ' + '\t'.join((row.kind, row.english, row.spanish, row.note)))
        if edit is not None:
            added += 1
            print(f'{file}: + ' + '\t'.join((*key, *edit)))
    return f'{file} -{gone} +{added} rows'
