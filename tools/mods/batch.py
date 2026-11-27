"""Batches of a mod layer's own Spanish: extract strings, apply into the store.

`python3 -m tools.edit.batch extract|apply --layer <mod layer>` lands here
(plan D2 of docs/plans/20261023-pfp-replacement-layer.md), so `just
batch-extract`, `just batch-apply`, the translate-batches workflow and
`just run` work on a mod layer as on core.

extract  reads a strings TSV (tools/mods/strings.py `list`), takes each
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
         core). A half of a line core splits by sex carries `pair` (the
         other half's id and current Spanish, as core's items do), and a
         copy `twin_of`, the id of the line it copies: both translate the
         mod's English of that line. `twins` lists core's records whose
         English of the same field has the same words (`twin_key`), with
         their Spanish, so a name or a line stays consistent with core; a
         twin whose English differs in format shows it as `en`. `meta` identifies the string for apply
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
         `context.source` is the mod's record without its text fields (a Script's whole English text instead), so
         the writer sees what the string belongs to; a spoken line's
         `context.audience` says who hears it in each shipped build
         (`add_audience`). A Topic, Greeting or
         Persuasion line's text carries `links`, its declared rows in the
         parent's manifest and the layer's own links.tsv
         (tools/links/linkmap.py#mod_spoken), as core's items do.
apply    writes each item's `es_new` into the layer's store
         (tools/mods/store.py) with the `_english` fingerprint of the mod's
         English (a literal under its English): a copy under its own id,
         fingerprinted on its line's English, `rationale` as the record's
         `_note` ("" drops it). An item whose string the source no longer
         has, an empty text, a character Windows-1252 lacks (the plugin's
         encoding), a quote or a line break in a literal, a header text the
         header cannot hold, or a `typography` problem fails the item;
         --force writes it anyway. The spoken lines' links are judged as
         core's apply judges them (`links_new`, `unprotect`; TOOL-0325) over
         the layer's placed plugin, and the rows they add go into the
         layer's own links.tsv; a parent `link` row the mod's English no
         longer makes is unprotected with a note into a `drop` row there
         (`links_of`). An item whose text the build already ships (core's,
         a reviewed one) and whose note stays is a no-op; only the store
         files that hold a changed record are rewritten; a reviewed string
         given own Spanish loses its format-reviewed row (`spent_reviews`,
         TOOL-0654). A file whose items carry verifiers' player-sex
         verdicts is refused outside `just run finish`, as core's is
         (tools/edit/batch.py#refuses_verdicts). The dry run prints the diffs, the review rows it would
         delete and the summary line `just run finish` reads.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import json
from pathlib import Path
import sys
from typing import Any

from dataclasses import dataclass

from tools.checks import typography
from tools.edit import batch as edit_batch
from tools.links import linkmap
from tools.layout import Tree, tree
from tools.mods import (generate, repin as mod_repin, source as mod_source, store as mod_store,
                        strings as mod_strings)
from tools.mods.renames import Maps
from tools.tree import notes as tree_notes
from tools.tree.protect import engine_fold

Record = dict[str, Any]
TWINS = 8    # core twins an item shows at most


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


def context_of(rec: Record | None) -> dict[str, Any]:
    """The mod's record without its text fields; a script's whole text."""
    if rec is None:
        return {}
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
            evidence: mod_repin.Evidence | None = None) -> dict[str, Any]:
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
        'twins': [] if found.field.endswith(mod_store.LITERAL)
        else twins_of(twins, base, found.english),
        'meta': meta, 'context': context_of(rec)}
    if where.twin_of:
        item['twin_of'] = where.twin_of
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


def write_items(out: Path, items: list[dict[str, Any]], chunk: int | None) -> list[Path]:
    """The batch file, and with `chunk` its chunks `<stem>.NNN.json`."""
    def dump(path: Path, part: list[dict[str, Any]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(part, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    dump(out, items)
    chunks: list[Path] = []
    if chunk:
        for number, start in enumerate(range(0, len(items), chunk)):
            path = out.with_name(f'{out.stem}.{number:03d}.json')
            dump(path, items[start:start + chunk])
            chunks.append(path)
    return chunks


def extract_items(layout: Tree, layer: str, rows: list[dict[str, str]], out: Path,
                  chunk: int | None, context: bool = True, types: set[str] | None = None,
                  limit: int | None = None) -> list[Path]:
    """Items for the strings the rows name, fresh; returns the chunk paths."""
    name = layout.layer(layer).id
    parent = layout.layer(name).parent or ''
    maps = Maps(layout, name)
    made = mod_strings.generated(layout, name, maps)
    resolved = made.strings
    current = {(engine_fold(mod_store.show_key(s.where.key)), s.field, s.english): s
               for s in resolved}
    halves = halves_of(resolved)
    pinned = mod_source.load(layout, name)
    source = {key: rec for key, rec in mod_source.keyed(pinned.records)}
    evidence = mod_repin.evidence(layout, name, pinned.pin)
    store = mod_store.read(layout, name)
    twins = core_twins(layout, parent)
    spoken: Any = None
    items: list[dict[str, Any]] = []
    missing = 0
    for row in rows:
        found = current.get((engine_fold(row['key']), row['field'], row['english']))
        if found is None:
            missing += 1
            print(f'batch: {row["key"]} {row["field"]}: no such string in the source now',
                  file=sys.stderr)
            continue
        if types and found.where.type.lower() not in types:
            continue
        item = item_of(found, source.get(found.where.record), store, twins, name,
                       context, pair_of(found, current, halves), evidence)
        if is_spoken(found):
            if spoken is None:
                spoken = linkmap.mod_spoken(name, made.placed, spoken_strings(made), maps)
                manifest = spoken.manifest()
            item['links'] = linkmap.links_object(
                spoken.spoken.rows(manifest, found.where.id, found.where.topic))
        if not context:
            item.pop('context')
        items.append(item)
        if limit is not None and len(items) >= limit:
            break
    if context:
        add_audience(name, items)
    chunks = write_items(out, items, chunk)
    print(f'batch extract: {len(items)} items -> {out}' + (f', {len(chunks)} chunks' if chunk
                                                          else '')
          + (f'; {missing} rows name no string' if missing else ''))
    return chunks


def add_audience(layer: str, items: list[dict[str, Any]]) -> None:
    """Put into each spoken line's `context` who hears it in each shipped
    build the layer's text reaches (tools/checks/audience.py#Hearing), as
    core's items carry it (TOOL-0548); the builds are read once."""
    lines = {(engine_fold(str(i['meta']['topic'])), engine_fold(str(i['id'])))
             for i in items if i['type'] == 'DialogueInfo'}
    if not lines:
        return
    hearing = edit_batch.hearing_of(layer, lines)
    for item in items:
        if item['type'] == 'DialogueInfo':
            heard = hearing.line(str(item['meta']['topic']), str(item['id']))
            if heard:
                item['context']['audience'] = heard


def extract(args: argparse.Namespace) -> int:
    layout = tree()
    rows = mod_strings.read_tsv(Path(args.report))
    types = {t.strip().lower() for t in (args.types or '').split(',') if t.strip()}
    extract_items(layout, args.layer, rows, Path(args.out), args.chunk, args.context,
                  types or None, args.limit)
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


# --- apply --------------------------------------------------------------------------

@dataclass
class Links:
    """What a batch does to the layer's own manifest: the failures, and the
    rows it adds and drops (`linkmap.check_rewrites` over `mod_spoken`)."""
    failures: list[tuple[str, str]]
    added: list[linkmap.Row]
    dropped: list[linkmap.Row]
    rows: list[linkmap.Row]
    path: str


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
    row, which replaces it (`linkmap.layer_rows`). A parent `accident` or
    en-* row no line uses any more is left to the parent. Only the layer's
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
    for row in result.added:
        if row.kind == linkmap.LINK and row.key() in drops:
            dropped.append(drops.pop(row.key()))
        else:
            added.append(row)
    gone = {row.key() for row in dropped}
    rows = [row for row in game.own_rows + game.drops if row.key() not in gone] + added
    return Links(failures, added, dropped, rows, game.own_path)


def problems_of(item: dict[str, Any], found: generate.Resolved | None) -> list[str]:
    """Why an item cannot be written."""
    es = item.get('es_new')
    if found is None:
        return ['names no visible string of the source now (meta.key, field and '
                'meta.english must be the extracted ones; copy the input meta)']
    if not isinstance(es, str) or not es.strip():
        return ['es_new is empty']
    out: list[str] = []
    try:
        size = len(es.encode(generate.ENCODING))
    except UnicodeEncodeError as error:
        out.append(f'a character Windows-1252 lacks: {error}')
        size = 0
    if found.field.endswith(mod_store.LITERAL) and ('"' in es or '\n' in es or '\r' in es):
        out.append('a script literal holds no double quote and no line break')
    if found.where.type == 'Header' and size > generate.DESCRIPTION_BYTES:
        out.append(f'{size} bytes; the header holds {generate.DESCRIPTION_BYTES}')
    for problem in typography.problems_of(typography.Text(
            f'{found.where.type}:{found.where.id}', found.field, es, found.english)):
        out.append(problem.line())
    rationale = item.get('rationale')
    if rationale is not None and (not isinstance(rationale, str)
                                  or len(rationale) > tree_notes.LIMIT):
        out.append(f'rationale must be text of at most {tree_notes.LIMIT} characters')
    return out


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


def write(layout: Tree, layer: str, store: mod_store.Store,
          plan: list[tuple[dict[str, Any], generate.Resolved, Record | None]]) -> int:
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


def spent_reviews(made: generate.Generated,
                  plan: list[tuple[dict[str, Any], generate.Resolved, Record | None]]
                  ) -> set[tuple[str, ...]]:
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


def apply(args: argparse.Namespace) -> int:
    layout = tree()
    layer = layout.layer(args.layer).id
    items = json.loads(Path(args.batch).read_text(encoding='utf-8'))
    if not isinstance(items, list):
        print(f'batch: {args.batch}: not a list of items', file=sys.stderr)
        return 1
    maps = Maps(layout, layer)
    made = mod_strings.generated(layout, layer, maps)
    current = {(engine_fold(mod_store.show_key(s.where.key)), s.field, s.english): s
               for s in made.strings}
    source = dict(mod_source.keyed(mod_source.load(layout, layer).records))
    store = mod_store.read(layout, layer)
    plan: list[tuple[dict[str, Any], generate.Resolved, Record | None]] = []
    rewrites: list[linkmap.Rewrite] = []
    noops = 0
    failed = 0
    for item in items:
        meta = item.get('meta') if isinstance(item, dict) else None
        found = None
        if isinstance(meta, dict):
            found = current.get((engine_fold(str(meta.get('key', ''))), str(item.get('field')),
                                 str(meta.get('english', ''))))
        where = f"{item.get('type')}:{item.get('id')} {item.get('field')}"
        problems = problems_of(item, found)
        if found is not None and isinstance(item.get('es_new'), str):
            rewrite, message = edit_batch.rewrite_of(
                item, {'id': found.where.id}, is_spoken(found), found.where.topic)
            if message:
                problems.append(message)
            elif rewrite is not None:
                rewrites.append(rewrite)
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
        plan.append((item, found, source.get(found.where.record)))
        if args.dry_run:
            print(f'--- {where} (current)')
            print(f'+++ {where} (es_new)')
            for line in difflib.unified_diff(before.splitlines(), item['es_new'].splitlines(),
                                             lineterm='', n=1):
                if not line.startswith(('---', '+++')):
                    print(line)
    links = links_of(layer, made, rewrites, maps) if rewrites else None
    for line, message in links.failures if links else ():
        failed += 1
        print(f'batch: FAIL DialogueInfo:{line} links: {message}', file=sys.stderr)
    if failed and not args.force:
        print(f'batch apply: {failed} items fail; nothing written', file=sys.stderr)
        return 1
    added, dropped = (links.added, links.dropped) if links else ([], [])
    for sign, rows in zip('-+', (dropped, added)):
        for row in rows:
            print(f'links.tsv: {sign} {row.shown()}' + (f' -- {row.note}' if row.note else ''))
    counts = f'links.tsv -{len(dropped)} +{len(added)} rows'
    reviews = mod_store.drop_reviews(layout, layer, spent_reviews(made, plan), dry_run=True)
    for row in reviews:
        print(f'format-reviewed: - {row.shown()} (now own Spanish)')
    if args.dry_run:
        print(f'batch apply: {len(plan)} items would change, {noops} no-ops, {failed} '
              f'warnings, {counts} (dry run)')
        return 0
    changed = write(layout, layer, store, plan)
    mod_store.drop_reviews(layout, layer, spent_reviews(made, plan))
    if links and (added or dropped):
        linkmap.write_map(links.path, links.rows, layered=True)
    print(f'batch apply: {changed} records in the store of {layer}, {noops} no-ops, '
          f'{failed} warnings, {counts}')
    return 0
