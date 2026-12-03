"""Copies of one English line that a mod layer's batches word apart.

A batch run gives each chunk to its own writer and verifier, who see only
that chunk (docs/DEVELOPMENT.md#a-batch-run). One English line said by one
speaker in several quests, a button shown in several scripts, a quest title
two journals share, then gets a Spanish text per chunk. The `twins` check
finds them, but only after `just run finish --apply` has written them, and
a reviewer had to find them by hand before (TOOL-0733).

`Copies` holds the layer's strings as the batches would leave them: each
string's current Spanish (tools/mods/generate.py#Resolved), with the
`es_new` of every pending item over it. `batch apply-each` hands it every
file of the call, so a dry run of a whole run (`just run finish`) holds
each chunk against all the others and against the layer's own records; a
lone `batch apply` holds its file against the layer. `problems` gives the
groups that hold one of a file's items and whose copies differ.

The groups are the `twins` check's (tools/checks/twin_drift.py), built
from the same rules and excused by the same `twins-keep` rows and
`twins-sex-words` list, the layer's and its ancestors': a speaker's
lines by speaker id, the lines with no speaker id by Spanish topic, a
female twin apart from its male line, a script literal by its English
alone, gender agreement and a speaker-sex split's word pairs aside. A
group of journal entries or quest names is one English text, whatever
the journal (`twin_drift.journal_groups`). Only the layer's own strings are
compared here; a copy of a parent's line is the `twins` check's to judge
after the apply.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from tools.checks import twin_drift
from tools.layout import Tree
from tools.mods import store as mod_store
from tools.tree import align, keeps
from tools.tree.aligned import AlignedRow
from tools.tree.fold import engine_fold

# What tells a string apart, as tools/mods/batch.py#Loaded.current keys it:
# (the emitted key, engine_fold; the field; the mod's English).
Key = tuple[str, str, str]
LITERAL = mod_store.LITERAL


def key_of(item: Mapping[str, Any]) -> Key | None:
    """The `Key` of a batch item, from its `meta` as apply finds it; None
    for an item that names no string (a `names` or `cells` item)."""
    meta = item.get('meta')
    if not isinstance(meta, dict) or not meta.get('key'):
        return None
    return (engine_fold(str(meta['key'])), str(item.get('field') or ''),
            str(meta.get('english') or ''))


@dataclass(frozen=True)
class Pending:
    """An item's proposed text and the file it comes from."""
    es: str
    path: str


def pending_of(files: Iterable[tuple[str, Sequence[Any]]]) -> dict[Key, Pending]:
    """The proposed texts of the files' items, a later file's winning."""
    out: dict[Key, Pending] = {}
    for path, items in files:
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get('es_new'), str):
                continue
            key = key_of(item)
            if key is not None:
                out[key] = Pending(item['es_new'], path)
    return out


@dataclass(frozen=True)
class Copy:
    """One group whose copies differ: its kind (a twins-keep kind), who
    says it, its English, and each Spanish wording with its members'
    records (`Type:id`, or a DialogueInfo's bare id) and the files they
    come from ('' for a record already in the layer)."""
    kind: str
    who: str
    en: str
    variants: dict[str, list[str]]
    files: dict[str, str]

    def message(self) -> str:
        shown = ' || '.join(
            f'"{es}" ({", ".join(self.where(i) for i in ids)})'
            for es, ids in sorted(self.variants.items()))
        return (f'copies: {self.kind} {self.who}: "{self.en}" reads '
                f'{len(self.variants)} ways: {shown}; give every copy one text, or accept '
                f'the group with a twins-keep row (kind {self.kind}, who {self.who}; TOOL-0733)')

    def where(self, member: str) -> str:
        path = self.files.get(member, '')
        return f'{member} in {path}' if path else f'{member} in the layer'


def keep_files(layout: Tree, layer: str) -> list[keeps.Keeps]:
    """The twins-keep rows of the layer and each ancestor."""
    return [twin_drift.read_keep(str(layout.place(item.id, 'twins-keep')))
            for item in layout.ancestry(layer)]


def sex_words(layout: Tree, layer: str) -> twin_drift.SexWords:
    """The ancestry's one twins-sex-words list (twin_drift.py#mod_main);
    none excuses no word pair."""
    parent = layout.layer(layer).parent or layer
    lists = [layout.place(item.id, 'twins-sex-words') for item in layout.ancestry(parent)
             if layout.has(item.id, 'twins-sex-words')]
    if not lists:
        return twin_drift.no_sex_words()
    if len(lists) > 1:
        raise ValueError('one sex-word list per run: the stale rule cannot yet '
                         "merge an ancestry's lists")
    return twin_drift.read_sex_words(str(lists[0]))


class Copies:
    """The layer's strings with the pending texts over them (module doc)."""

    def __init__(self, strings: Iterable[Any], source: Mapping[str, Mapping[str, Any]],
                 pending: Mapping[Key, Pending], kept: Sequence[keeps.Keeps],
                 words: twin_drift.SexWords) -> None:
        rows: list[AlignedRow] = []
        journal_rows: list[AlignedRow] = []
        pairs: list[tuple[str, str, str]] = []
        who: dict[str, str] = {}
        faction: dict[str, str] = {}
        sex: dict[str, str] = {}
        voices: set[str] = set()
        twins: set[str] = set()
        files: dict[str, str] = {}
        for found in strings:
            where = found.where
            if where.type != 'DialogueInfo':
                continue
            key = (engine_fold(mod_store.show_key(where.key)), found.field, found.english)
            hit = pending.get(key)
            es = hit.es if hit is not None else ('' if found.refused else found.spanish)
            if not es.strip() or not found.english.strip():
                continue
            rid = str(where.id)
            twin = bool(where.twin_of) and rid == align.twin_id(str(where.twin_of))
            if found.field.endswith(LITERAL):
                member = f'DialogueInfo:{rid}'
                pairs.append((found.english.strip(), es.strip(), member))
                if twin:
                    twins.add(engine_fold(member))
                if hit is not None:
                    files[member] = hit.path
                continue
            if found.field != 'text':
                continue
            rec = source.get(where.record) or {}
            row: AlignedRow = {  # type: ignore[typeddict-item]
                'type': 'DialogueInfo', 'id': rid, 'field': 'text', 'topic': where.topic,
                'en': found.english, 'es': es,
                'match': (align.MATCH_PLAYER_SEX_COPY if twin else
                          align.MATCH_SEX_COPY if where.twin_of else '')}
            if hit is not None:
                files[rid] = hit.path
            if where.dialogue_type == 'Journal':
                journal_rows.append(row)
                continue
            rows.append(row)
            lower = engine_fold(rid)
            speaker = engine_fold(str(rec.get('speaker_id') or ''))
            if speaker:
                who[lower] = speaker
            faction[lower] = engine_fold(str(rec.get('speaker_faction') or '').strip())
            sex[lower] = str((rec.get('data') or {}).get('speaker_sex') or 'Any').lower()
            if where.dialogue_type == 'Voice':
                voices.add(engine_fold(where.topic))
        self.files = files
        found_groups: list[tuple[str, twin_drift.Group]] = []
        said, voiced = twin_drift.drifting(
            *twin_drift.collect(rows, who, voices, False), faction, sex, words)
        found_groups += [('speaker', g) for g in said + voiced]
        said, voiced = twin_drift.drifting(
            *twin_drift.collect(rows, who, voices, True), faction, sex, words)
        found_groups += [('topic', g) for g in said + voiced]
        found_groups += [('literal', g) for g in twin_drift.literal_groups(pairs, twins)]
        found_groups += [('journal', g) for g in twin_drift.journal_groups(journal_rows)]
        self.groups: list[Copy] = []
        for kind, group in found_groups:
            rest = [group]
            for keep in kept:
                rest, _excused = twin_drift.excuse(rest, kind, keep, set())
            for who_key, en, variants in rest:
                members = {m for ids in variants.values() for m in ids}
                self.groups.append(Copy(kind, who_key, en, variants,
                                        {m: files[m] for m in members if m in files}))

    def problems(self, path: str) -> list[Copy]:
        """The groups that hold an item of the file `path`."""
        return [group for group in self.groups if path in group.files.values()]
