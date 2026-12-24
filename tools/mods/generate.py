"""Generate a mod layer's plugin: the English mod rebased onto its parent.

Plan D1, D2 and D6 (its name and place are plan/261111-1152/D1's): the
build writes one plugin. Every record is the pinned source's record
(tools/mods/source.py) with its visible strings from the layer's own
records (tools/mods/store.py) or the parent's, and its ids mapped through
the parent's renames
(tools/mods/renames.py); no record is stored whole, so a later parent edit
reaches the plugin on the next build, and no non-text field can drift from
the mod. The rules, per record class:

  INFO        under the parent's topic (`Maps.topic`; of a topic the parent
              renames per master, the one that holds the line, G4, else
              the layer's recorded destination, tools/mods/split_topics.py), with
              the parent's paired id (`Maps.info`), or the mod's id for a
              line the parent lacks; prev_id and next_id are the lines
              around it in the mod's merged English order mapped onto the
              parent (tools/mods/topic_order.py, G3). A DELETED one deletes
              the parent's line (G5). A line the parent splits by player or
              speaker sex (`Maps.copies`) becomes each half (G6): the mod's
              line under the half's id, with the PcSex filter and speaker
              sex the parent's split gives that half (`Generator.split`)
              and the half's own text; its copies keep their place after it,
              and a DELETED one deletes them all. The layer's declared
              changes (tools/mods/overrides.py) drop a filter slot or
              restore the parent's filter in one first,
              or keep a split line whole: the mod's line under the parent's
              id with our own text alone, each copy DELETED. A `speaker-split`
              row splits a parent line the mod does not write by speaker
              sex (`Generator.speaker_splits`): the parent's record filtered
              Male, then a Female copy with our own text, in the segment of
              its topic. A `split` or `own-speaker-split` row splits a
              line the mod writes by player or speaker sex
              (`own_split_spec`, `Generator.own_split`).
  Dialogue    the parent's record for each mapped id (one per master for a
              topic the parent renames per master), each followed by the
              INFOs that land on it; a topic the parent does not carry
              takes the id the layer's own topics.tsv gives it (G5), and
              without a row it is an error. A DELETED one erases each of
              those topics, lines and all, as the engine does
              (`Maps.erased_by`); a line after it is an error.
  Script      the mod's text, each visible literal ours or the parent's,
              each hidden topic id through the renames (a topic the parent
              renames per master to its recorded destination), and each
              Say's sound file the layer's declared changes give it
              (tools/mods/overrides.py `say-sound`); the engine compiles
              the text, so header and bytecode stay the mod's.
  Cell        the mod's record as the source has it: a cell keeps its
  PathGrid    English name and its Spanish one is a `.cel` row (DEC-0634,
              TOOL-0635).
  object      an align.FIELDS type: the mod's record with each text field
              ours or the parent's partner's (`Texts`).
  flat        any other record a later file replaces whole
              (`merge.flat_key`) with no visible text: the mod's record,
              unchanged (plan G1 of docs/plans/20261023-pfp-replacement-layer.md).
  Header      the mod's, with the author and the description ours, and the
              masters: the mod's, which are English files of the parent's
              ancestry and name a mod parent's English mod, then each parent
              plugin a record comes from and every mod ancestor's plugin,
              in load order, so the engine refuses a wrong order
              (plan/261126-1044/D1).
              A parent plugin's size is 0: no reader of the records may
              depend on the parent's build (plan/261105-0615/I3), and the
              pack writes it into the plugin file (tools/mods/pack.py).

A visible string takes our own Spanish, else the parent partner's while the
partner's English equals the mod's, or differs only in format and the
layer's format-reviewed file clears it (`Texts`, plan D3), else the own
Spanish a donor layer has for the same record, field and English, or the
partner's that a donor's format-reviewed file clears
(`Donors`, TOOL-0904); an object's
name with none takes its name's shared Spanish: the layer's `names`
row, a mod ancestor's, or core's one rendering (tools/mods/names.py,
plan/261126-1044/D6). A script
literal's partner is the parent's same literal, else its one literal of the
same words (`parent_literal`). A line that plays the clip of parent lines
with its English takes their Spanish instead, its donors' (`clip_donors`):
one with no partner by id, or one whose English is no longer its
partner's (`moved_donors`). It follows their split by player sex, splitting
where the parent splits them (`Generator.donor_split`) and staying whole
where it does not (`donor_whole`); own Spanish for it is unused unless an
`own-text` row keeps it, and so is a `split` or `unsplit` row; `prune`
deletes them.

Any other class, a missed lookup, a string with neither, a stale own string
and an own string or review row the source does not need all stop the
build with the record named: nothing falls back to English or to a guess
(plan I4). A draft layer (tools/layout.py#Layer.draft) instead emits every
record it can and refuses the rest, each with a named reason (`Refusal`),
in a report beside the built JSON (`refusal_report`), and lists the
store's problems there too: nothing is dropped silently (plan I1). Every
visible string the build resolves or refuses is written beside it as well
(`strings_report`), which the text gates, `just ctx` and batch-extract read.
The build writes the records, and beside them the records as the plugin
ships them, an overlay on the English mod under its own name
(tools/mods/overlay.py, plan/261111-1152/D1); tools/mods/pack.py packs
those into the plugin file (plan/261105-0615/D1). The checks that replay
the records alone name them as the English mod (tools/layout.py#Layer.mod).

Usage: python3 -m tools.mods.generate build --layer ID
       python3 -m tools.mods.generate prune --layer ID   (deletes the store's
           entries, verdict rows and split rows of inherited strings, the
           `names` rows that repeat what an ancestor or core gives, and the
           entries and cell rows that repeat a donor layer's, `prune`)
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
import gc
import hashlib
import marshal
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from functools import cached_property
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any

from tools.build import record as build_record
from tools.checks import trace
from tools.checks.check_esm_reverts import ADDTOPIC, ARG_RE, code_part, line_ids
from tools.layout import Tree, tree
from tools.mods import (catalogs as mod_catalogs, merge, names as mod_names, overlay,
                        overrides, source as mod_source, split_topics, store as mod_store,
                        topic_order)
from tools.mods.renames import (LITERALS, NEW_TOPIC, ClipPartner, InputError, MapError, Maps,
                                clip_key as renames_clip_key, fold)
from tools.tree import align, cell_table, keeps, said as said_table, shared
from tools.tree.fold import engine_fold
from tools.tree.literals import quoted_choices, script_literals, sub_script_literals

Record = dict[str, Any]
Key = tuple[str, ...]


@contextmanager
def collector_paused() -> Iterator[None]:
    """Run a load of the layer chain with the cyclic collector paused. Its
    full passes over the millions of live parent and source records found
    nothing to free and were a third of a one-shot tamriel-rebuilt build
    and half a batch session's reload (TOOL-0683). Running again after,
    it collects any cycle the load left; refcounting frees the rest."""
    enabled = gc.isenabled()
    gc.disable()
    try:
        yield
    finally:
        if enabled:
            gc.enable()


def json_copy(value: Any) -> Any:
    """A deep copy of a parsed record the generator changes, so the change
    never reaches the source or the parent. A record emitted as the source
    has it (a Cell, a PathGrid, a `flat` record) is the source's own
    object: no reader of the plugin's records changes one, and a batch
    session's next run reads the same source (tools/mods/batch.py#Session).
    A marshal round trip copies the builtin types a JSON parse gives
    exactly, several times faster than `copy.deepcopy`, and raises
    ValueError on any other type rather than share it."""
    return marshal.loads(marshal.dumps(value))

# The header's author: the mod's author, then the translator (owner, Q6),
# unless the layer writes its own (tools/layout.py#Layer.author).
AUTHOR_SUFFIX = ', traducido por danneu'
# The header fields' sizes in the plugin's Windows-1252 bytes
# (components/esm3/loadtes3.hpp#ESM::Header, the HEDR subrecord).
AUTHOR_BYTES = 32
DESCRIPTION_BYTES = 256
ENCODING = 'cp1252'


class GenerateError(ValueError):
    """Why the plugin cannot be generated, one line per record."""


class MissingBuild(GenerateError):
    """A built product of the layer is absent, or stale (`StaleBuild`):
    the layer must be built first (tools/links/linkmap.py#needed_below
    says so in one line)."""


class StaleBuild(MissingBuild, build_record.StaleBuild):
    """The layer's built products are there, but their build record does
    not vouch for them (`current`)."""


# Refusal reasons the generator gives in more than one place; the rest are
# written where they are raised (renames.py gives the lookups' own).
NEW_STRING = 'own Spanish needed: no core partner'
CHANGED_STRING = "own Spanish needed: English differs from core's"
FORMAT_ONLY = 'format-only, unreviewed'
STALE_OWN = 'stale own string'
HALF_OWNED = 'own Spanish needed: another half of the split is ours'
UNSPLIT_STRING = 'own Spanish needed: the layer keeps the split line whole'
# A line that plays a Spanish clip of the parent's keeps the clip's text
# (plan D4), and refuses when the parent's lines on that clip disagree.
VOICE_OWNERS = "the parent's lines on its Spanish clip say different things"
# A new line on the clip of parent lines with its English takes their Spanish
# (`clip_donors`), and refuses when they disagree or fit no audience of it.
CLIP_PARTNERS = "the parent's lines on its clip with its English give different Spanish"
CLIP_AUDIENCE = "the parent's lines on its clip with its English do not fit its audience"
CLIP_SPEAKER_SEX = 'a parent line on its clip with its English is split by speaker sex'
UNSUPPORTED = 'kind not supported'
# The refusals of one string: the record's other strings still resolve, so
# every string that needs our Spanish is listed (`Texts.strings`).
STRING_REASONS: frozenset[str] = frozenset({NEW_STRING, CHANGED_STRING, FORMAT_ONLY, STALE_OWN,
                                            HALF_OWNED, UNSPLIT_STRING, VOICE_OWNERS,
                                            CLIP_PARTNERS, CLIP_AUDIENCE, CLIP_SPEAKER_SEX,
                                            mod_names.RENDERINGS})
# The refusals of a line the parent splits by sex (`Generator.split`).
SPLIT_FULL = 'no filter slot for the sex split'
SPLIT_CLASH = 'the mod sets the sex the parent splits the line by'
SPLIT_SOUND = "the parent's twin has its own clip of a sound path the mod changes"
SPLIT_UNPAIRED = "the parent's split line has no English partner"
# The refusals of a line whose donors the parent splits by player sex
# (`clip_donors`), beside SPLIT_FULL and SPLIT_CLASH.
CLIP_TWIN_ID = "the twin id of the split its donors give is taken"
OWN_TEXT_SPLIT = "an own-text row on a line whose donors the parent splits by player sex"
SPLIT_ROW = "a split row on a line whose donors the parent does not split"
# A line paired by id with a split partner whose donors are unsplit, where
# the partner's live copy changes more than player sex (`moved_donors`).
LIVE_TWIN = "the partner's live twin changes more than player sex"
# How a string that resolves got its Spanish.
OWN = 'own'
CORE = 'core'
REVIEWED = 'core, format reviewed'
# A line on a Spanish clip whose English the mod changes or adds: the text
# of the parent's line that owns the clip (plan D4), not the mod's words.
VOICED = 'core, voiced'
# A line on the clip of parent lines with its English, with no partner by id
# or with English its partner's is not: their Spanish (`clip_donors`,
# `moved_donors`), whatever the layer's store holds.
INHERITED = 'core, same clip'
# A string with no Spanish of ours and none of the parent's that takes a
# donor layer's own (`Donors`), which is no parent's line on a clip.
DONATED = 'donor'
# An object name its partner leaves to the shared sources of
# plan/261126-1044/D6 (tools/mods/names.py): the layer's row, an
# ancestor's, core's one rendering.
NAMED: frozenset[str] = frozenset({mod_names.ROW, mod_names.ANCESTOR_ROW,
                                   mod_names.UNSEEN_ROW, mod_names.CORE_NAME})
# The other text of a record whose name an unseen row keeps: its English.
RESOLVED: frozenset[str] = (frozenset({OWN, CORE, REVIEWED, VOICED, INHERITED, DONATED,
                                       mod_names.UNSEEN_TEXT}) | NAMED)


@dataclass(frozen=True)
class Refusal:
    """A source record a draft build does not emit, and why: `reason` is
    the class the report counts, `detail` the message."""
    record: str      # the pin key (tools/mods/source.py#record_key)
    reason: str
    detail: str


# --- keys ------------------------------------------------------------------------

def mapped_keys(maps: Maps, rec: Record, dial: Record | None) -> list[Key]:
    """The keys a source record lands on in the merged store: what the
    plugin emits for it and what the engine replaces. Only a Dialogue the
    parent renames per master has more than one (G4), and a line copy the
    parent dropped has none (`Maps.spare_copy`)."""
    if rec.get('type') == 'Dialogue' and merge.deleted(rec):
        return [('Dialogue', fold(name)) for name in maps.erased_by(rec)]
    if rec.get('type') == 'Dialogue':
        names = maps.topics_of(str(rec['id']), str(rec.get('dialogue_type')))
        if len(names) < 2:
            names = [maps.topic(str(rec['id']), str(rec.get('dialogue_type')))]
        return [('Dialogue', fold(name)) for name in names]
    if spare(maps, rec, dial):
        return []
    key = mapped_key(maps, rec, dial)
    if key[0] == 'DialogueInfo':
        # A line the parent splits by sex lands on each half (G6), and one
        # the layer splits by player sex, or splits as the parent splits its
        # donors (`donor_split`), on its twin too.
        # The copy id of a split the layer declares comes from its spec.
        assert dial is not None
        spec = own_split_spec(maps, str(dial['id']), rec)
        said = maps.declared(mod_source.record_key(rec, str(dial['id'])), rec)
        own = [] if merge.deleted(rec) else [
            ('DialogueInfo', key[1], fold(spec.copy_id(key[2])))] if spec is not None else [
            ('DialogueInfo', key[1], fold(align.twin_id(key[2])))] if donor_split(
                maps, said, str(dial['id']), key[1], key[2]) else []
        return [key] + [('DialogueInfo', key[1], fold(half.get('id')))
                        for half, _of in maps.copies(key[1], key[2])] + own
    return [key]


def spare(maps: Maps, rec: Record, dial: Record | None) -> bool:
    """Whether the source record is a line copy the parent dropped, which
    the plugin does not write (`Maps.spare_copy`)."""
    return (rec.get('type') == 'DialogueInfo' and dial is not None
            and maps.spare_copy(str(dial['id']), str(rec['id']), str(dial.get('dialogue_type'))))


def speaker_split_keys(maps: Maps) -> list[tuple[Key, overrides.Override]]:
    """The keys the plugin writes for the parent lines the layer splits by
    speaker sex (`Generator.speaker_splits`), each with its row: the line,
    then its Female copy. No source record maps to them, so each reader
    of `mapped_states` that holds the plugin to its keys adds these."""
    return [(('DialogueInfo', topic, cid), row)
            for (topic, pid), row in maps.speaker_split_lines.items()
            for cid in (pid, fold(overrides.speaker_copy_id(pid)))]


def speaker_split_english(maps: Maps, key: Key) -> Record | None:
    """The English master's line a key of `speaker_split_keys` copies, or
    None when it has none."""
    pid = key[2] if (key[1], key[2]) in maps.speaker_split_lines \
        else key[2][:-len(overrides.SPEAKER_COPY_SUFFIX)]
    back = maps.english_of(key[1], pid)
    if back is None:
        return None
    found = maps.english_state.topics.get(fold(back[0]))
    line = found.order.lines.get(fold(back[1])) if found is not None else None
    return line.record if line is not None and not line.deleted else None


def mapped_states(maps: Maps, rec: Record, dial: Record | None) -> list[tuple[Key, bool]]:
    """Each of `mapped_keys` with whether the plugin deletes it: every key
    of a DELETED record, and the parent's copies of a line the layer keeps
    whole (tools/mods/overrides.py) or its donors do (`donor_whole`)."""
    keys = mapped_keys(maps, rec, dial)
    whole = (rec.get('type') == 'DialogueInfo' and dial is not None and bool(keys)
             and (maps.unsplit(str(dial['id']), rec) is not None
                  or donor_whole(maps, maps.declared(mod_source.record_key(rec, str(dial['id'])),
                                                     rec), keys[0][1], keys[0][2])))
    return [(key, merge.deleted(rec) or (whole and n > 0)) for n, key in enumerate(keys)]


def mapped_key(maps: Maps, rec: Record, dial: Record | None) -> Key:
    """The key a source record lands on in the merged store (one of
    `mapped_keys` for a Dialogue). `dial` is the source's Dialogue an INFO
    follows."""
    kind = str(rec.get('type'))
    if kind in ('Header', 'TES3'):
        return ('Header',)
    if kind == 'Dialogue':
        return mapped_keys(maps, rec, dial)[0]
    if kind == 'DialogueInfo':
        if dial is None:
            raise MapError(f'INFO {rec.get("id")} has no dialogue before it')
        topic, rid = maps.info(str(dial['id']), str(rec['id']),
                               str(dial.get('dialogue_type')))
        return ('DialogueInfo', fold(topic), fold(rid))
    if kind == 'Cell':
        return ('Cell', merge.cell_key(rec))
    if kind == 'PathGrid':
        return ('PathGrid', merge.grid_key(rec))
    flat = merge.flat_key(rec)
    if flat is None:
        raise MapError(f'{kind} records are not supported in a mod layer',
                       f'{UNSUPPORTED}: {kind}')
    return flat


def emitted_key(rec: Record, dial: Record | None) -> Key:
    """The key of a record the plugin holds (already mapped)."""
    kind = str(rec.get('type'))
    if kind in ('Header', 'TES3'):
        return ('Header',)
    if kind == 'Dialogue':
        return ('Dialogue', fold(rec.get('id')))
    if kind == 'DialogueInfo':
        return ('DialogueInfo', fold(dial.get('id') if dial else ''), fold(rec.get('id')))
    if kind == 'Cell':
        return ('Cell', merge.cell_key(rec))
    if kind == 'PathGrid':
        return ('PathGrid', merge.grid_key(rec))
    return merge.flat_key(rec) or (kind, fold(rec.get('id')))


# A voice's recordings share a folder and a file stem; the trailing number
# (and a letter after it, as `Hlo_IM000d`) tells one line from the next.
VOICE_STEM = re.compile(r'\d+[a-z]?$')


def voice_of(path: str) -> tuple[str, str]:
    """(folder, file stem) of a sound path, case-folded: one voice's lines."""
    folder, _, name = fold(path).replace('\\', '/').rpartition('/')
    return folder, VOICE_STEM.sub('', name.rpartition('.')[0])


def own_clip(maps: Maps, rec: Record, dial: Record) -> str | None:
    """The master's sound path for a vanilla line the mod moves onto another
    recording of the same voice while keeping its words (plan/261103-1304/D1,
    DEV-PFP-14), else None. Such a move fixes English audio vanilla crossed;
    our Spanish clips record each line's own words at its own path, so the
    line keeps that path. A move with new words takes the other clip's
    (plan D4), and a move to another voice is a speaker fix; both keep the
    mod's path."""
    path = str(rec.get('sound_path') or '')
    found = maps.english_state.topics.get(fold(dial.get('id')))
    line = found.order.lines.get(fold(rec.get('id'))) if found is not None else None
    if not path or line is None or line.deleted:
        return None
    master = str(line.record.get('sound_path') or '')
    if not master or renames_clip_key(master) == renames_clip_key(path):
        return None
    if voice_of(master) != voice_of(path):
        return None
    if mod_store.words(str(rec.get('text') or '')) != mod_store.words(
            str(line.record.get('text') or '')):
        return None
    return master


@dataclass(frozen=True)
class Inheritance:
    """What a mod line takes from its donors (`clip_donors`): their Spanish,
    and each donor whose text it is, as (Spanish topic, parent id). Of
    donors the parent splits by player sex (`split`): a female half's
    `sound` is the donor twins' rule (align.twin_sound, 'own' or 'male'),
    and an unrestricted line's `twin` is what the twin the build gives it
    takes. `files` is each donor's winning content file
    (renames.py#ClipPartner.file), in the order of `donors`."""
    spanish: str
    donors: tuple[tuple[str, str], ...]
    files: tuple[str, ...] = ()
    split: bool = False
    sound: str = ''
    twin: Inheritance | None = None

    @property
    def shown(self) -> str:
        return ', '.join(f'{topic}:{rid}' for topic, rid in self.donors)

    @property
    def male(self) -> Inheritance:
        """The male half alone: what a line kept whole takes."""
        return replace(self, twin=None)

    def sound_path(self, path: str) -> str:
        """The sound path a line on `path` plays as this half: a female
        half the donor twins' rule applied to it (path plus F where they
        play their own clip), whether or not a clip is published."""
        return align.twin_sound_path(path) if self.sound == 'own' else path


# A line's audience by player sex (`audience`).
ANY_SEX, MALE_PLAYER, FEMALE_PLAYER = 'any sex', 'PcSex 0', 'PcSex 1'


def audience(rec: Record) -> str:
    """Who a line speaks to by player sex: ANY_SEX, MALE_PLAYER or
    FEMALE_PLAYER from its PcSex filter, whichever slot holds it, vanilla's
    or the parent's own; an unusual test is a group of its own."""
    for item in rec.get('filters') or []:
        if item.get('function') != align.PC_SEX:
            continue
        value = (item.get('value') or {}).get('data')
        comparison = item.get('comparison')
        if value in (0, 1) and comparison in ('Equal', 'NotEqual'):
            return (MALE_PLAYER, FEMALE_PLAYER)[value if comparison == 'Equal' else 1 - value]
        return f'PcSex {comparison} {value}'
    return ANY_SEX


def clip_donors(maps: Maps, rec: Record,
                exclude: tuple[str, str] | None = None) -> Inheritance | None:
    """The Spanish a mod line takes from the parent's lines on its clip with
    its English (renames.py#Maps.clip_partners), or None when it has no
    such donors. `rec` is the mod's line, with no partner by id unless
    `exclude` names it (`moved_donors`). Donors are
    grouped by audience (`audience`), and each group must give one Spanish
    (CLIP_PARTNERS). A line restricted to one sex takes that sex's group
    and the any-sex group, which must agree; an unrestricted line takes the
    one group there is; any other mix is CLIP_AUDIENCE. A donor split by
    speaker sex is CLIP_SPEAKER_SEX (DEC-0274), and split and unsplit
    donors mixed are CLIP_AUDIENCE. Donors the parent all splits by player
    sex give both halves (`split_donors`). `exclude`, (Spanish topic, id),
    is a line that is never a donor: the partner by id of a line that has
    one (`moved_donors`)."""
    path = str(rec.get('sound_path') or '')
    text = str(rec.get('text') or '')
    if not path or not text or merge.deleted(rec):
        return None
    found = maps.clip_partners.get((renames_clip_key(path), text))
    if found and exclude is not None:
        found = [partner for partner in found if (fold(partner.topic), fold(partner.id))
                 != (fold(exclude[0]), fold(exclude[1]))]
    if not found:
        return None
    named = ', '.join(partner.shown for partner in found)
    split: list[list[Half]] = []
    for partner in found:
        parts = halves(partner.record, partner.english, partner.chain)
        if any(half.speaker_sex is not None for half in parts):
            raise MapError(f"its clip's parent line {partner.shown} with its English is split "
                           f'by speaker sex (donors {named})', CLIP_SPEAKER_SEX)
        if parts:
            split.append(parts)
    if split:
        if len(split) != len(found):
            raise MapError(f"the parent's lines on its clip with its English ({named}) mix "
                           'lines split by player sex with lines that are not', CLIP_AUDIENCE)
        return split_donors(found, split, rec, named)
    groups: dict[str, list[ClipPartner]] = {}
    for partner in found:
        groups.setdefault(audience(partner.record), []).append(partner)
    for name, members in groups.items():
        texts = list(dict.fromkeys(str(p.record.get('text') or '') for p in members))
        if len(texts) > 1:
            raise MapError(f"the parent's lines on its clip with its English for {name} ("
                           + ', '.join(p.shown for p in members) + ') say ' + ' | '.join(texts)
                           + f' (donors {named})', CLIP_PARTNERS)
    want = audience(rec)
    if want == ANY_SEX:
        chosen = next(iter(groups.values())) if len(groups) == 1 else None
    else:
        chosen = groups.get(want, []) + groups.get(ANY_SEX, [])
        if len({str(p.record.get('text') or '') for p in chosen}) > 1:
            chosen = None
    if not chosen:
        raise MapError(f"the parent's lines on its clip with its English ({named}) speak to "
                       + ', '.join(sorted(groups)) + f', and the line to {want}', CLIP_AUDIENCE)
    return Inheritance(str(chosen[0].record.get('text') or ''),
                       tuple((p.topic, p.id) for p in chosen), tuple(p.file for p in chosen))


def split_donors(found: list[ClipPartner], split: list[list[Half]], rec: Record,
                 named: str) -> Inheritance:
    """What the mod line `rec` takes from donors `found`, each of which the
    parent splits by player sex into the halves `split` (plan D4): the male
    halves must give one Spanish and the twins one (CLIP_PARTNERS), and the
    twins one sound rule (align.twin_sound, CLIP_AUDIENCE). An unrestricted
    line takes both halves (the build splits it, `Generator.donor_split`),
    a `PcSex Equal 0` line the male half and an `Equal 1` line the female
    one; any other PcSex test is SPLIT_CLASH."""
    for partner, parts in zip(found, split):
        if len(parts) != 2 or any(half.pc_sex is None for half in parts):
            raise MapError(f"its clip's parent line {partner.shown} with its English is split "
                           f'in a way a new line cannot follow (donors {named})', CLIP_AUDIENCE)
    males = list(dict.fromkeys(str(parts[0].record.get('text') or '') for parts in split))
    twins = list(dict.fromkeys(str(parts[1].record.get('text') or '') for parts in split))
    for name, texts in (('male', males), ('female', twins)):
        if len(texts) > 1:
            raise MapError(f"the parent's lines on its clip with its English give their {name} "
                           'halves different Spanish: ' + ' | '.join(texts)
                           + f' (donors {named})', CLIP_PARTNERS)
    rules = {align.twin_sound(parts[1].record, parts[0].record) for parts in split}
    if len(rules) != 1 or not rules <= {'own', 'male'}:
        raise MapError(f"the parent's twins of the lines on its clip with its English ({named}) "
                       'play ' + ', '.join(sorted(rule or 'no sound' for rule in rules))
                       + ' clips, so no one sound fits its twin', CLIP_AUDIENCE)
    male = Inheritance(males[0], tuple((p.topic, p.id) for p in found),
                       tuple(p.file for p in found), split=True)
    female = Inheritance(twins[0], tuple((p.topic, parts[1].id) for p, parts in zip(found, split)),
                         tuple(p.chain_files[0] if p.chain_files else '' for p in found),
                         split=True, sound=next(iter(rules)))
    tests = [item for item in rec.get('filters') or [] if item.get('function') == align.PC_SEX]
    if not tests:
        return replace(male, twin=female)
    value = (tests[0].get('value') or {}).get('data')
    if len(tests) == 1 and tests[0].get('comparison') == 'Equal' and value in (0, 1):
        return female if value == 1 else male
    raise MapError(f"the parent splits the lines on its clip with its English ({named}) by "
                   'player sex, and the mod tests PcSex other than Equal 0 or 1', SPLIT_CLASH)


def moved_donors(maps: Maps, rec: Record, topic: str, rid: str) -> Inheritance | None:
    """What the mod's line `rec`, paired by id with the parent's line `rid`
    under the Spanish `topic`, takes from donors (plan D1(b) of
    docs/plans/impl/261104-1048-pfp-clip-partners.md), or None: a line whose
    English is its partner's master text or `said` row, or differs from
    either only in format (`Texts`), keeps today's rule, and so does one with
    no donors. The partner is never a donor (`clip_donors`). The donors,
    not the partner's halves, set its audience (plan Q4): over unsplit
    donors a split partner's copies go (`donor_whole`), and over split
    donors an unsplit partner splits (`donor_split`). A split partner over
    split donors keeps its halves, which must be one player-sex twin with
    the donor twins' sound rule (CLIP_AUDIENCE), on a line that tests no
    PcSex (SPLIT_CLASH). A partner split by speaker sex is CLIP_AUDIENCE."""
    path = str(rec.get('sound_path') or '')
    text = str(rec.get('text') or '')
    if not path or not text or merge.deleted(rec) \
            or not maps.clip_partners.get((renames_clip_key(path), text)):
        return None
    order, places = maps.parent_order(topic)
    at = places.get(fold(rid))
    english = maps.english_of(topic, rid) if at is not None else None
    en_topic = maps.english_state.topics.get(fold(english[0])) if english is not None else None
    en_line = en_topic.order.lines.get(fold(english[1])) if en_topic is not None else None
    if at is None or en_line is None:
        return None
    master = str(en_line.record.get('text') or '')
    # Keyed by the parent's own spelling of the id, as the said table is.
    declared = maps.parent_said.get((engine_fold(topic), str(order[at].record.get('id'))))
    core_en = declared.english if declared is not None and text != master else master
    if text == master or text == core_en or mod_store.format_only(core_en, text):
        return None
    found = clip_donors(maps, rec, (topic, rid))
    chain = maps.copies(topic, rid)
    if found is None or not chain:
        return found
    partner = order[at].record
    parts = halves(partner, en_line.record, chain)
    named = f'{topic}:{rid}'
    if any(half.speaker_sex is not None for half in parts):
        raise MapError(f'its partner {named} is split by speaker sex, which the lines on its '
                       f'clip with its English ({found.shown}) are not', CLIP_AUDIENCE)
    if not found.split:
        for copied, _of in chain:
            at_copy = places.get(fold(copied.get('id')))
            live = order[at_copy].record if at_copy is not None else copied
            why = twin_logic(live, partner)
            if why:
                raise MapError(f'its partner {named} is split by player sex and the lines on its '
                               f'clip with its English ({found.shown}) are not, but its live '
                               f'copy {live.get("id")} differs from it in {why}, which deleting '
                               'the copy would lose', LIVE_TWIN)
        return found
    if found.twin is None:
        raise MapError(f'its partner {named} and the lines on its clip with its English '
                       f'({found.shown}) are split by player sex, and the mod tests PcSex',
                       SPLIT_CLASH)
    rule = align.twin_sound(parts[-1].record, partner) if len(parts) == 2 else None
    if parts[-1].pc_sex is None or rule != found.twin.sound:
        raise MapError(f'its partner {named} is split by player sex, with a twin playing '
                       f'{rule or "no one"} clip, and the twins of the lines on its clip with '
                       f'its English ({found.shown}) play {found.twin.sound} clips', CLIP_AUDIENCE)
    return found


def twin_logic(twin: Record, male: Record) -> str:
    """What the parent's live `twin` changes of its `male` line beyond the
    PcSex test of a player-sex split, or '' for nothing: its other filters,
    its result script (so its Choice labels and script literals too) or its
    quest flags. A copy that changes any of them cannot simply go
    (`moved_donors`); `align._shared_with_twin` ignores literals, so it is
    not this test."""
    def others(rec: Record) -> list[Record]:
        return [{k: v for k, v in item.items() if k != 'index'}
                for item in rec.get('filters') or [] if item.get('function') != align.PC_SEX]
    out = [name for name, differs in (
        ('filters', others(twin) != others(male)),
        ('result script', str(twin.get('script_text') or '') != str(male.get('script_text') or '')),
        ('quest flags', twin.get('quest_state') != male.get('quest_state'))) if differs]
    return ', '.join(out)


def line_donors(maps: Maps, rec: Record, topic: str, rid: str) -> Inheritance | None:
    """What the mod's INFO `rec`, which lands on the parent's Spanish
    `topic` as `rid`, takes from donors: `clip_donors` for a line with no
    partner by id, `moved_donors` for one with a partner."""
    if fold(rid) in maps.parent_order(topic)[1]:
        return moved_donors(maps, rec, topic, rid)
    return clip_donors(maps, rec)


@dataclass(frozen=True)
class OwnSplit:
    """A split the layer declares on a line the mod writes
    (tools/mods/overrides.py): by player sex (`split`, a twin `<id>F` with
    PcSex) or by speaker sex (`own-speaker-split`, a Female copy `<id>W`)."""
    row: overrides.Override
    speaker: bool

    def copy_id(self, rid: str) -> str:
        """The id of the line the split adds after the line `rid`."""
        return overrides.speaker_copy_id(rid) if self.speaker else align.twin_id(rid)


def own_split_spec(maps: Maps, english_topic: str, rec: Record) -> OwnSplit | None:
    """The split the layer declares on the mod's INFO `rec` of
    `english_topic`, if any. The build, `mapped_keys`, topic_order and
    esm-reverts all read it here, so they agree on the copy. A line splits
    by one sex only: a `split` row beside an `own-speaker-split` one, or an
    `unsplit` row beside it, is refused."""
    key = mod_source.record_key(rec, english_topic)
    player = maps.overrides.split(key)
    speaker = maps.overrides.own_speaker_split(key)
    if speaker is not None:
        other = player or maps.overrides.unsplit(key)
        if other is not None:
            raise overrides.OverrideError(f'{speaker.where}: {key}: an `{other.change}` row too; '
                                          'a line splits by one sex only')
        return OwnSplit(speaker, True)
    return OwnSplit(player, False) if player is not None else None


def donor_split(maps: Maps, rec: Record, english_topic: str, topic: str, rid: str) -> bool:
    """Whether the build splits the mod's INFO `rec` of `english_topic`,
    which lands on the parent's Spanish `topic` as `rid`, by player sex as
    the parent splits its donors (`line_donors`, `Generator.donor_split`),
    adding a twin the parent lacks: a live line with no `unsplit` row and no
    PcSex test, over donors the parent splits, whose partner by id, if any,
    the parent does not split. A line whose donors refuse is no split: its
    record is refused."""
    if merge.deleted(rec) or not rec.get('text') or not rec.get('sound_path'):
        return False
    if maps.unsplit(english_topic, rec) is not None:
        return False
    if fold(rid) in maps.parent_order(topic)[1] and maps.copies(topic, rid):
        return False
    try:
        found = line_donors(maps, rec, topic, rid)
    except MapError:
        return False
    return found is not None and found.twin is not None


def donor_whole(maps: Maps, rec: Record, topic: str, rid: str) -> bool:
    """Whether the build keeps the mod's INFO `rec`, paired by id with the
    parent's split line `rid` under the Spanish `topic`, whole because its
    donors are not split (`moved_donors`): the partner's copies go out
    deleted, as under an `unsplit` row."""
    if merge.deleted(rec) or fold(rid) not in maps.parent_order(topic)[1] \
            or not maps.copies(topic, rid):
        return False
    try:
        found = moved_donors(maps, rec, topic, rid)
    except MapError:
        return False
    return found is not None and not found.split


def show_key(key: Key) -> str:
    return ':'.join(key)


def with_dialogue(records: list[Record]) -> list[tuple[Record, Record | None]]:
    """Each record with the Dialogue it follows (None outside dialogue)."""
    out: list[tuple[Record, Record | None]] = []
    dial: Record | None = None
    for rec in records:
        if rec.get('type') == 'Dialogue':
            dial = rec
        elif rec.get('type') != 'DialogueInfo':
            dial = None
        out.append((rec, dial))
    return out


# --- texts -------------------------------------------------------------------------

Partner = Callable[[], tuple[str, str]]


@dataclass(frozen=True)
class Where:
    """The record a string belongs to: its pin key, the key the plugin emits
    it under, and its type, id and topic as the plugin spells them."""
    record: str
    key: Key
    type: str
    id: str
    topic: str = ''
    dialogue_type: str = ''
    # Of a copy that splits a line by sex (`Half`), the id of the line it copies.
    twin_of: str = ''
    # Of a line the layer keeps whole (tools/mods/overrides.py), the DEV id
    # of the entry: its text is our own Spanish or refused.
    unsplit: str = ''
    # Of a half of a line the layer splits by player sex itself
    # (tools/mods/overrides.py), the DEV id of the entry: no clip decides
    # its twin's text, which is our own Spanish or refused.
    split: str = ''
    # Of a copy (`twin_of`), whether it splits its line by speaker sex
    # (DEC-0274: `Half.speaker`, a `speaker-split` or `own-speaker-split`
    # copy) rather than by player sex (DEC-0388). Only a player-sex twin
    # takes a player-sex verdict.
    speaker: bool = False

    @property
    def player_twin_of(self) -> str:
        """Of a female twin that splits its line by player sex, the id of
        the line it copies; '' for any other string, a speaker-sex copy
        included."""
        return '' if self.speaker else self.twin_of

    @property
    def shown(self) -> str:
        """The emitted key as the plugin spells it: `Header`, `Type:id`,
        `DialogueInfo:topic:id` (the store and the keep files name it so)."""
        return ':'.join(part for part in (self.type if self.type != 'Header' else 'Header',
                                          self.topic, self.id) if part)


@dataclass(frozen=True)
class Resolved:
    """One visible string and how the build resolved it: `status` is OWN,
    CORE, REVIEWED or the refusal reason; `spanish` is empty when refused."""
    where: Where
    field: str
    english: str
    status: str
    spanish: str
    core_en: str | None
    core_es: str | None
    # Of an INHERITED string, its donors and their files (`Inheritance`).
    donors: tuple[tuple[str, str], ...] = ()
    donor_files: tuple[str, ...] = ()
    # Of an object name its partner leaves to the shared sources
    # (tools/mods/names.py), the name's key: the string took a row or core's
    # rendering, or was refused for want of one, so a `names` row decides it.
    shared: mod_names.Key | None = None

    @property
    def refused(self) -> bool:
        return self.status not in RESOLVED

    def row(self) -> dict[str, Any]:
        out = {'record': self.where.record, 'key': mod_store.show_key(self.where.key),
               'type': self.where.type, 'id': self.where.id, 'topic': self.where.topic,
               'dialogue_type': self.where.dialogue_type, 'twin_of': self.where.twin_of,
               'field': self.field,
               'english': self.english, 'status': self.status, 'spanish': self.spanish,
               'core_en': self.core_en, 'core_es': self.core_es}
        if self.where.speaker:
            out['speaker_copy'] = True
        if self.donors:
            out['donors'] = [list(donor) for donor in self.donors]
            out['donor_files'] = list(self.donor_files)
        return out


class Donors:
    """The own Spanish of the layers one mod layer names as its donors
    (tools/layout.py#Layer.donors, TOOL-0904), the first that has an entry
    winning. A donor gives what its store holds and never what it took from
    a donor of its own, so two layers may donate to each other. Its `names`
    rows are not given: a row names no record, and which records it served
    only the donor's English file tells."""

    def __init__(self, layout: Tree, layer: str, own: overrides.Overrides) -> None:
        self.own = own
        self.given = [(donor, mod_store.read(layout, donor), mod_store.reviewed(layout, donor),
                       overrides.read(layout, donor)) for donor in layout.layer(layer).donors]

    def entry(self, at: Where, name: str, english: str) -> mod_store.Own | None:
        """The donor's entry for the string `name` of `at`: of the same
        key, field and English, and on a line both layers split by sex, or
        keep whole, alike. Else its text is for another audience: a line
        split by player sex gives its male half the line's own id."""
        given = self.giver(at.key, at.record, name, english)
        return None if given is None else replace(given[2], where=f'{given[0]}/{given[2].where}')

    def giver(self, key: Key, record: str, name: str,
              english: str) -> tuple[str, mod_store.Store, mod_store.Own] | None:
        """The donor that gives the string `name` of the emitted `key`, whose
        pin key is `record`, with its store and the entry (`entry`)."""
        for donor, store, _reviewed, changes in self.given:
            found = store.owner(key, name, english)
            if found is not None and changes.sexes(record) == self.own.sexes(record):
                return donor, store, found
        return None

    def note(self, key: Key, record: str, name: str, english: str) -> str:
        """The store `_note` of the donor's record that gives the string
        (`giver`), or ""."""
        given = self.giver(key, record, name, english)
        return '' if given is None else given[1].notes.get(key, '')

    def review(self, at: Where, name: str, english: str) -> keeps.Row | None:
        """The donor's format-reviewed row that lists the string (`listed`),
        on the terms of `entry`: both layers have one parent, so the review
        read this very pair of English texts, and the parent's Spanish for
        the same audience."""
        for _donor, _store, reviewed, changes in self.given:
            key = listed(reviewed, at, name, english)
            if key is not None and changes.sexes(at.record) == self.own.sexes(at.record):
                return reviewed.rows[key]
        return None


def listed(reviewed: keeps.Keeps, at: Where, name: str, english: str) -> keeps.Key | None:
    """The format-reviewed row that lists the string `name` of `at`: its
    own, else its male line's, since a twin's Spanish is that line's in the
    other form."""
    found = reviewed.match(mod_store.review_key(at.key, name, english))
    if found is None and at.twin_of:
        found = reviewed.match(mod_store.review_key(
            (at.key[0], at.key[1], fold(at.twin_of)), name, english))
    return found


class Texts:
    """The Spanish of each visible string, in this order: our own entry
    (tools/mods/store.py) whose English is the mod's, a stale one refused;
    the parent partner's while its English equals the mod's; the partner's
    when the two differ only in format (`store.format_only`) and the
    format-reviewed file lists the string, or lists the male line a female
    twin copies; a donor layer's own entry (`donors`, DONATED), which as the
    partner's is for this very record, so it comes before the shared
    Spanish of a name; the partner's, where a donor's format-reviewed file
    lists the string (`Donors.review`); else a refusal. An own entry that says what a
    donor would give without it is `repeated`, a problem that `prune`
    deletes: each Spanish string has one owner. So is a format-reviewed row
    whose every string a donor's row clears too (`repeated_reviews`). A `partner` raises a
    MapError with the reason NEW_STRING when the parent has no text for the
    string. A line on
    a Spanish clip (`voice`) never takes our own entry, and takes the clip's
    text (VOICED) where it would need ours (plan D4); an entry that says the
    text the line got is harmless, and one that says other words is unused.
    A string with donors (`inherit`, `clip_donors`) takes theirs before all
    of that (INHERITED), and any own entry on it is unused, even one that
    says the same: `prune` deletes it. An object's name (`named`) that
    would be refused takes the shared Spanish of its name instead
    (`names`, tools/mods/names.py), and an own entry on one is noted
    there for its rule. Any other string of a record whose name took an
    unseen row keeps its English where it would be refused (UNSEEN_TEXT),
    so the record's name must resolve first. Every string is recorded in
    `strings`."""

    def __init__(self, store: mod_store.Store, reviewed: keeps.Keeps,
                 names: mod_names.Names | None = None, donors: Donors | None = None) -> None:
        self.store = store
        self.reviewed = reviewed
        self.names = names
        self.donors = donors
        self.used: set[tuple[Key, str, str]] = set()
        self.used_reviews: set[keeps.Key] = set()
        # Each used review row of ours: the donor's row that would clear the
        # string without it, or None, for each string it cleared.
        self.cleared_by: dict[keeps.Key, list[keeps.Row | None]] = {}
        self.repeated_reviews: dict[keeps.Key, keeps.Row] = {}
        self.strings: list[Resolved] = []
        # (key, field) of each voiced string: the Spanish it resolved to, or
        # None when refused. An own entry saying other words is unused.
        self.voiced: dict[tuple[Key, str], str | None] = {}
        # (key, field) of each inherited string: what it took, or None when
        # refused. Any own entry on one is unused (`redundant`).
        self.inherited: dict[tuple[Key, str], Inheritance | None] = {}
        # The own entries on inherited strings and the `repeated` ones,
        # which `unused` lists.
        self.redundant: list[mod_store.Own] = []
        # Our entries that a donor's entry repeats, each with the donor's.
        self.repeated: dict[mod_store.Own, mod_store.Own] = {}
        # The records that show a name an unseen row keeps in English
        # (tools/mods/names.py#Names.unseen_problems judges them the same).
        self.unseen: set[Key] = set()

    def spanish(self, at: Where, name: str, english: str, partner: Partner | None,
                voice: Callable[[], str] | None = None,
                inherit: Callable[[], Inheritance] | None = None,
                named: mod_names.Key | None = None) -> str:
        literal = name.endswith(mod_store.LITERAL)
        own = (self.store.literal(at.key, name.removesuffix(mod_store.LITERAL), english)
               if literal else self.store.field(at.key, name))
        core_en: str | None = None
        core_es: str | None = None

        def done(status: str, spanish: str = '', donors: tuple[tuple[str, str], ...] = (),
                 files: tuple[str, ...] = (), shared: mod_names.Key | None = None) -> str:
            self.strings.append(Resolved(at, name, english, status, spanish, core_en, core_es,
                                         donors, files, shared))
            if (named is not None and self.names is not None and status in RESOLVED
                    and spanish == english.strip() and self.names.unseen(named)):
                # It shows a kept name in English, as the build guard judges it.
                self.unseen.add(at.key)
            if voice is not None and status in RESOLVED:
                self.voiced[(at.key, name)] = spanish
            return spanish

        def refuse(message: str, reason: str, shared: mod_names.Key | None = None) -> MapError:
            done(reason, shared=shared)
            return MapError(f'{name}: {message}', reason)

        if inherit is not None:
            self.inherited[(at.key, name)] = None
            try:
                got = inherit()
            except MapError as error:
                raise refuse(str(error), error.reason or CLIP_PARTNERS) from error
            self.inherited[(at.key, name)] = got
            return done(INHERITED, got.spanish, got.donors, got.files)
        failed: MapError | None = None
        if partner is not None:
            try:
                core_en, core_es = partner()
            except MapError as error:
                failed = error
        digest = mod_store.fingerprint(english)
        if voice is not None:
            self.voiced[(at.key, name)] = None
            own = None

        def cleared() -> keeps.Key | None:
            """The review that lets the string take its partner's Spanish
            though their English differs in format, if any."""
            if core_en is None or not mod_store.format_only(core_en, english):
                return None
            return listed(self.reviewed, at, name, english)

        def gift() -> mod_store.Own | None:
            """The donor's entry the string takes once neither our entry
            nor the parent gives its Spanish. A record whose name an unseen
            row keeps in English keeps its other text so too."""
            if self.donors is None or named is None and at.key in self.unseen:
                return None
            return self.donors.entry(at, name, english)

        def donor_review() -> keeps.Row | None:
            if self.donors is None or named is None and at.key in self.unseen:
                return None
            return self.donors.review(at, name, english)

        def voiced() -> str:
            assert voice is not None
            try:
                return done(VOICED, voice())
            except MapError as error:
                raise refuse(str(error), error.reason or VOICE_OWNERS) from error
        if own is not None:
            self.used.add((at.key, name, own.english))
            if literal or own.english == digest:
                if named is not None and self.names is not None:
                    # What the record would take with no entry: its
                    # partner's Spanish while their English is the same.
                    self.names.entry(named, own.spanish, at.key in self.store.notes, own.where,
                                     core_es if core_en == english else None)
                if at.unsplit or core_en != english and cleared() is None:
                    given = gift()
                    if given is not None and given.spanish == own.spanish:
                        self.repeated[own] = given
                return done(OWN, own.spanish)
            raise refuse(f'stale own string ({own.where}): its English {own.english}, the '
                         f"mod's {digest} {english!r}", STALE_OWN)
        if failed is not None and failed.reason != NEW_STRING:
            raise failed
        missing = f'no Spanish of ours for {english!r} (english {digest})'

        def shared(message: str, reason: str) -> str:
            """A donor's Spanish, or the name's shared Spanish, where the
            string's partner gives none, else the refusal the partner's
            case gives."""
            given = gift()
            if given is not None:
                return done(DONATED, given.spanish)
            if named is None and at.key in self.unseen:
                return done(mod_names.UNSEEN_TEXT, english)
            if named is None or self.names is None:
                raise refuse(message, reason)
            try:
                found = self.names.lookup(named)
            except MapError as error:
                raise refuse(str(error), error.reason, named) from error
            if found is None:
                raise refuse(f'{message}; no row of the layer or an ancestor and no core '
                             'record names it', reason, named)
            return done(found.status, found.spanish, shared=named)
        if at.unsplit and voice is not None:
            # A line the layer keeps whole needs our own Spanish, which a
            # Spanish clip never takes: it says the clip's text.
            return voiced()
        if at.unsplit:
            given = gift()
            if given is not None:
                return done(DONATED, given.spanish)
            raise refuse(f'{missing}; the layer keeps the split line whole ({at.unsplit}), so '
                         "neither half's Spanish fits", UNSPLIT_STRING)
        if core_en is None or core_es is None:
            if voice is not None:
                return voiced()
            return shared(f'{missing} and the parent has no partner', NEW_STRING)
        if core_en == english:
            return done(CORE, core_es)
        if mod_store.format_only(core_en, english):
            found = cleared()
            if found is not None:
                self.used_reviews.add(found)
                # A donor's entry comes before its review, so with one the
                # string would read otherwise without our row.
                self.cleared_by.setdefault(found, []).append(
                    donor_review() if gift() is None else None)
                return done(REVIEWED, core_es)
            if gift() is None and donor_review() is not None:
                return done(REVIEWED, core_es)
            return shared(f"{missing}; it differs from the parent partner's {core_en!r} only "
                          'in format, and the format-reviewed file does not list it',
                          FORMAT_ONLY)
        if voice is not None:
            return voiced()
        return shared(f"{missing}, and the parent partner's English is {core_en!r}",
                      CHANGED_STRING)

    def unused(self, excused: set[Key]) -> list[str]:
        """The store's entries and review rows that name no string the build
        resolved, less those of a record refused for another reason."""
        out: list[str] = []
        self.redundant = list(self.repeated)
        out += [f'{own.where}: {own.field} says {given.spanish!r}, which the donor '
                f'layer entry {given.where} gives without it: delete it with `python3 -m '
                'tools.mods.generate prune`' for own, given in self.repeated.items()]
        self.repeated_reviews = {key: rows[0] for key, rows in self.cleared_by.items()
                                 if rows[0] is not None and None not in rows}
        out += [f'{self.reviewed.rows[key].where()}: the donor layer row {given.where()} clears '
                f'the string without it ({self.reviewed.rows[key].shown()}): delete it with '
                '`python3 -m tools.mods.generate prune`'
                for key, given in self.repeated_reviews.items()]
        for own in self.store.owned():
            if own.key in excused or (own.key, own.field, own.english) in self.used:
                continue
            if (own.key, own.field) in self.inherited:
                got = self.inherited[(own.key, own.field)]
                if got is None:
                    continue  # refused: the refusal names the fault, which is the parent's
                self.redundant.append(own)
                out.append(f"{own.where}: {own.field} takes the Spanish of the parent's lines "
                           f'on its clip with its English ({got.shown}), {got.spanish!r}, so '
                           'the entry is unused: delete it with `python3 -m tools.mods.generate '
                           'prune`, or keep it with an `own-text` row (tools/mods/overrides.py)')
                continue
            if (own.key, own.field) in self.voiced:
                said = self.voiced[(own.key, own.field)]
                if said is not None and own.spanish == said:
                    continue
                out.append(f'{own.where}: {own.field} is a line on a Spanish clip, which keeps '
                           f"the clip's text (plan D4), {said!r}, not the entry's "
                           f'{own.spanish!r}: if the entry fixes what the English recording '
                           'says, give core its words and retake the clip; else delete the '
                           'entry')
                continue
            out.append(f'{own.where}: {own.field} names no string of the source'
                       + (f' (English literal {own.english!r})'
                          if own.field.endswith(mod_store.LITERAL) else
                          f' (english {own.english})'))
        shown = {engine_fold(mod_store.show_key(key)) for key in excused}
        for row in self.reviewed.stale(self.used_reviews):
            if row.key[0] not in shown:
                out.append(f'{row.where()}: names no format-only string of the source '
                           f'({row.shown()})')
        return out


class StringRefused(MapError):
    """An INFO refused only for a string: its other fields and its place
    resolve, so a draft still places its `lines` (`Generated.placed`): the
    line, and each half of a line the parent splits by sex."""

    def __init__(self, error: MapError, lines: list[Line]) -> None:
        super().__init__(str(error), error.reason)
        self.lines = lines


class Pending:
    """The first string refusal of one record. Its other strings still
    resolve, so each one that needs our Spanish is recorded; any other
    MapError stops the record at once."""

    def __init__(self) -> None:
        self.error: MapError | None = None

    def take(self, resolve: Callable[[], str], fallback: str) -> str:
        try:
            return resolve()
        except MapError as error:
            if error.reason not in STRING_REASONS:
                raise
            self.error = self.error or error
            return fallback

    def done(self) -> None:
        if self.error is not None:
            raise self.error


get_field = mod_store.get_field
set_field = mod_store.set_field


def literal_pairs(english: str, spanish: str) -> dict[str, str]:
    """English visible literal -> Spanish, by position, for two versions of
    one script; a count mismatch or two Spanish forms is an error. A Choice
    one of them writes with bare words counts as quoted (`quoted_choices`)."""
    en, es = (script_literals(quoted_choices(text)) for text in (english, spanish))
    if len(en) != len(es):
        raise MapError(f'{len(en)} English literals against {len(es)} Spanish', LITERALS)
    out: dict[str, str] = {}
    for a, b in zip(en, es):
        if out.setdefault(a, b) != b:
            raise MapError(f'the literal {a!r} has two Spanish forms', LITERALS)
    return out


# --- scripts -----------------------------------------------------------------------

def hidden_ids(maps: Maps, text: str, record: str) -> str:
    """A script with each hidden topic id through the renames (TOOL-0478's
    classes): an AddTopic id to the parent's topic, or of a topic the parent
    renames per master, to the destination the layer records for the source
    record of pin key `record` (`Maps.addtopic`). A cell argument keeps its
    English name (DEC-0634). A bare value that changes is written quoted;
    one written twice bare on its line is an error."""
    lines = text.split('\n')
    for number, line in enumerate(lines):
        if '"' not in line and not ADDTOPIC.search(line):
            continue
        code = code_part(line)
        changes: dict[str, str] = {}
        for role, value in line_ids(code):
            if role == 'topic':
                changes[value] = maps.addtopic(value, record)
        for old, new in changes.items():
            if new == old:
                continue
            if f'"{old}"' in code:
                code = code.replace(f'"{old}"', f'"{new}"')
                continue
            bare = [m for m in ARG_RE.finditer(code) if m.group(3) == old]
            if len(bare) != 1:
                raise MapError(f'line {number + 1}: the bare id {old} would become {new!r} '
                               'and cannot be quoted in place', 'bare id in a script')
            code = code[:bare[0].start()] + f'"{new}"' + code[bare[0].end():]
        lines[number] = code + line[len(code_part(line)):]
    return '\n'.join(lines)


def script_text(texts: Texts, maps: Maps, at: Where, field_name: str, text: str,
                partner: Callable[[], dict[str, str]] | None, pending: Pending) -> str:
    """A script's or result script's text with its visible literals ours or
    the parent's and its hidden ids through the renames. A literal that
    needs our Spanish is left English and recorded in `pending`. A blank
    literal (a Say line's `" "` subtitle) has no words to translate, so it
    stays as it is: the batch apply refuses a blank Spanish, so it could
    never get one, and its line would stay unbuilt."""
    def literal(english: str) -> str:
        if not english.strip():
            return english

        def core() -> tuple[str, str]:
            assert partner is not None
            return parent_literal(partner(), english)
        return pending.take(lambda: texts.spanish(at, field_name + mod_store.LITERAL, english,
                                                  core if partner is not None else None),
                            english)
    return hidden_ids(maps, sub_script_literals(text, literal), at.record)


def parent_literal(found: dict[str, str], english: str) -> tuple[str, str]:
    """The parent's partner of a script literal and its Spanish, from the
    script's literal pairs `found`: the same literal, else the one literal
    that differs from it only in format (`store.format_only`), which then
    takes the format review as a field's partner does (`Texts.spanish`).
    None or two such literals raise NEW_STRING."""
    if english in found:
        return english, found[english]
    near = [other for other in found if mod_store.format_only(other, english)]
    if len(near) != 1:
        raise MapError(f'the parent has no literal {english!r}' + (
            f'; {len(near)} differ from it only in format: '
            + ' | '.join(map(repr, near)) if near else ''), NEW_STRING)
    return near[0], found[near[0]]


# --- the generator -----------------------------------------------------------------

@dataclass
class Generated:
    """The plugin's records, header first, the parent files they come from,
    the source records a draft build refused and the store's problems
    (both empty otherwise), and every visible string it resolved or
    refused, each once. `placed` is the plugin with every INFO refused
    only for a string put back with its text unresolved: the records whose
    order the `load-order` check proves (plan G3); it is `records` when
    nothing is refused for a string. `core` holds the flat keys the core
    plugins write, which the shipped plugin restates
    (tools/mods/overlay.py#core_keys)."""
    records: list[Record]
    core: frozenset[overlay.Key]
    sources: set[str] = field(default_factory=set)
    refused: list[Refusal] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    strings: list[Resolved] = field(default_factory=list)
    placed: list[Record] = field(default_factory=list)
    # The English mod, which `shipped` reads.
    source: mod_source.Source | None = None

    def shipped(self, layout: Tree, layer: str) -> list[Record]:
        """The shipped plugin's records (tools/mods/overlay.py#records)."""
        english, size = overlay.english_file(layout, layer, self.source)
        return overlay.records(self.records, english, size, self.core)


@dataclass
class Line:
    """An INFO the plugin places: the mod's record, without the layer's
    declared changes once `Generator.run` holds it, the Spanish topic it
    lands on and the record the plugin holds, whose prev_id and next_id
    `Generator.place` sets. `emitted` is False for one refused for a
    string, which only `Generated.placed` holds. A copy that splits a line
    by sex (`Half`) names the line it copies in `twin_of`: its place is the
    parent's, after that line, so no English order places it."""
    source: Record
    topic: str
    record: Record
    emitted: bool
    twin_of: str = ''
    # A line of a parent's line the layer splits by speaker sex
    # (`Generator.speaker_splits`): no source line places it.
    parent_copy: bool = False


def pc_sex_filter(value: int) -> Record:
    """A `PcSex Equal <value>` filter, its slot left to `Generator.split`."""
    return {'filter_type': 'Function', 'function': align.PC_SEX, 'comparison': 'Equal',
            'id': '', 'value': {'type': 'Integer', 'data': value}}


@dataclass(frozen=True)
class Half:
    """One line of a split the parent makes by player or speaker sex
    (DEC-0388, DEC-0274; renames.py#Maps.copies): the parent's record, the
    id of the line it copies ('' for the split line itself), and what the
    split adds to the line's logic: the parent's PcSex filter and the
    speaker sex, each None where the split adds none (the English line
    already has it)."""
    record: Record
    twin_of: str
    pc_sex: Record | None
    speaker_sex: str | None

    @property
    def id(self) -> str:
        return str(self.record.get('id'))

    @property
    def speaker(self) -> bool:
        """Whether the half is a copy by speaker sex: a copy whose id is not
        its line's twin id, as renames.py#Maps.copies tells them apart."""
        return bool(self.twin_of) and fold(self.id) != fold(align.twin_id(self.twin_of))


def halves(line: Record, english: Record, chain: list[tuple[Record, str]]) -> list[Half]:
    """The halves of the parent's `line`, whose English line is `english`
    and whose copies are `chain` (Maps.copies); none for a line the parent
    does not split."""
    if not chain:
        return []
    native = align.pc_sex(english) is not None
    any_sex = str((english.get('data') or {}).get('speaker_sex') or 'Any') == 'Any'
    out: list[Half] = []
    for rec, of in [(line, '')] + chain:
        sex = str((rec.get('data') or {}).get('speaker_sex') or 'Any')
        pc = (rec.get('filters') or [])[-1] if align.pc_sex(rec) is not None and not native \
            else None
        out.append(Half(rec, of, pc, sex if any_sex and sex != 'Any' else None))
    return out


def parent_halves(maps: Maps, topic: str, rid: str) -> list[Half]:
    """The halves of the parent's line `rid` under the Spanish `topic`, as
    the build reads them (`Generator.info`): none for a line the parent
    lacks, does not split, or has no English partner for."""
    chain = maps.copies(topic, rid)
    if not chain:
        return []
    order, places = maps.parent_order(topic)
    at = places.get(fold(rid))
    english = maps.english_of(topic, rid) if at is not None else None
    en_topic = maps.english_state.topics.get(fold(english[0])) if english is not None else None
    en_line = en_topic.order.lines.get(fold(english[1])) if en_topic is not None else None
    if at is None or en_line is None:
        return []
    return halves(order[at].record, en_line.record, chain)


@dataclass
class Segment:
    """One source Dialogue and its INFOs: the parent's dialogue record for
    each Spanish topic it maps to, and each placed INFO. `chosen` is each
    Spanish topic's INFOs in the order the plugin holds them."""
    source: Record
    dialogues: list[Record]
    lines: list[Line] = field(default_factory=list)
    chosen: dict[str, list[Line]] = field(default_factory=dict)

    def records(self, every: bool) -> list[Record]:
        """The dialogue records, each followed by its INFOs: the emitted
        ones, or with `every` the ones refused for a string too."""
        out: list[Record] = []
        for dial in self.dialogues:
            out.append(dial)
            name = fold(dial.get('id'))
            out += [line.record for line in self.chosen.get(name, self.of(name))
                    if every or line.emitted]
        return out

    def of(self, name: str) -> list[Line]:
        return [line for line in self.lines if fold(line.topic) == name]


def unique(strings: list[Resolved]) -> list[Resolved]:
    """Each string once, by record, field and English, first kept."""
    seen: set[tuple[Key, str, str]] = set()
    out: list[Resolved] = []
    for item in strings:
        mark = (item.where.key, item.field, item.english)
        if mark not in seen:
            seen.add(mark)
            out.append(item)
    return out


def carry_quest_state(out: Record, rec: Record, english: Record, parent: Record) -> None:
    """Give `out` the parent's journal flag (Name, Finished, Restart) where
    the mod's line `rec` keeps the masters' flag (`english`, the merged
    English line) and the parent changed it: a fix of the parent's
    (the parent's DEVIATIONS.md, DEV-CORE-9) that the mod never touched."""
    mine = rec.get('quest_state')
    theirs = parent.get('quest_state')
    if mine == english.get('quest_state') and theirs != mine:
        if theirs is None:
            out.pop('quest_state', None)
        else:
            out['quest_state'] = theirs


class Generator:
    def __init__(self, layout: Tree, layer: str, maps: Maps | None = None,
                 source: mod_source.Source | None = None,
                 store: mod_store.Store | None = None) -> None:
        self.layout = layout
        self.layer = layout.layer(layer)
        self.maps = maps or Maps(layout, self.layer.id)
        self.source = source or mod_source.load(layout, self.layer.id)
        try:
            names = mod_names.Names(layout, self.layer.id, lambda: self.maps.core_names)
            donors = Donors(layout, self.layer.id, self.maps.overrides) \
                if self.layer.donors else None
        except (mod_names.NamesError, overrides.OverrideError) as error:
            raise GenerateError(str(error)) from error
        self.texts = Texts(store if store is not None else mod_store.read(layout, self.layer.id),
                           mod_store.reviewed(layout, self.layer.id), names, donors)
        self.sources: set[str] = set()
        # The layer's `split` rows on lines its donors split already
        # (`donor_split`), and its `unsplit` rows on lines its donors keep
        # whole (`donor_whole`), which `emit` reports and `prune` deletes.
        self.redundant_splits: list[overrides.Override] = []

    @cached_property
    def source_lines(self) -> set[tuple[str, str]]:
        """(folded Spanish topic, folded id) of every INFO of the source as
        it lands on the parent (`Maps.info`): the ids a twin may not take."""
        out: set[tuple[str, str]] = set()
        for rec, dial in with_dialogue(self.source.records):
            if rec.get('type') != 'DialogueInfo' or dial is None:
                continue
            try:
                topic, rid = self.maps.info(str(dial['id']), str(rec['id']),
                                            str(dial.get('dialogue_type')))
            except MapError:
                continue
            out.add((fold(topic), fold(rid)))
        return out

    @cached_property
    def said(self) -> dict[said_table.Key, said_table.Said]:
        """The parent's declared recordings; a malformed row is the `said`
        check's to report."""
        return said_table.read(self.layout, self.layer.id)[0]

    def run(self) -> Generated:
        """The plugin; a refusal stops a layer that is not a draft
        (GenerateError, one line per record), and a draft's header error
        or a declared change the source no longer fits
        (tools/mods/overrides.py) always does."""
        try:
            return self.emit()
        except overrides.OverrideError as error:
            raise GenerateError(str(error)) from error

    def emit(self) -> Generated:
        refused: list[Refusal] = []
        excused: set[Key] = set()
        body: list[Record | Segment] = []
        head: Record | None = None
        # The refused dialogue the INFOs that follow it belong to: an INFO
        # emitted after it would join the topic before it.
        lost: str | None = None
        segment: Segment | None = None
        for rec, dial in with_dialogue(self.source.records):
            topic = str(dial.get('id')) if dial is not None else ''
            key = mod_source.record_key(rec, topic)
            kind = rec.get('type')
            # A refused record names no parent plugin as a master, and
            # lists its strings only when one of them is why.
            sources = set(self.sources)
            mark = len(self.texts.strings)
            try:
                if kind in ('Header', 'TES3'):
                    head = rec
                elif kind == 'Dialogue':
                    lost, segment = None, None
                    segment = Segment(rec, self.dialogue(rec))
                    body.append(segment)
                elif kind == 'DialogueInfo':
                    if dial is None:
                        raise MapError('no dialogue before it', 'INFO with no dialogue')
                    if merge.deleted(dial):
                        raise MapError('it follows a DELETED dialogue, so the engine puts it '
                                       'under the topic before that', 'INFO of a DELETED dialogue')
                    if spare(self.maps, rec, dial):
                        continue
                    try:
                        lines = self.info(rec, dial, key)
                    except StringRefused as error:
                        if lost is None and segment is not None:
                            segment.lines += [replace(line, source=rec) for line in error.lines]
                        raise
                    if lost is not None or segment is None:
                        raise MapError(f'its dialogue {lost} is refused', 'dialogue refused')
                    segment.lines += [replace(line, source=rec) for line in lines]
                elif kind == 'Script':
                    body.append(self.script(rec, key))
                elif kind in ('Cell', 'PathGrid'):
                    body.append(rec)  # as the source has it, shared (`json_copy`)
                else:
                    body.append(self.flat(rec, key))
            except InputError as error:
                raise GenerateError(str(error)) from error
            except MapError as error:
                self.sources = sources
                refused.append(Refusal(key, error.reason or str(error), str(error)))
                if error.reason not in STRING_REASONS:
                    del self.texts.strings[mark:]
                    try:
                        excused.update(mapped_keys(self.maps, rec, dial))
                    except MapError:
                        pass
                if kind == 'Dialogue':
                    lost = key
        # The layer's split-topic rows describe the source, so a fault in
        # them is an error even in a draft (tools/mods/split_topics.py).
        errors: list[str] = split_topics.problems(self.maps, self.source.records)
        # So are faults of its name rows (tools/mods/names.py).
        names = self.texts.names
        assert names is not None
        errors += names.table_problems()
        shown = {item.where.id.lower(): item.spanish for item in self.texts.strings
                 if item.field == mod_names.FIELD and not item.refused}

        def english() -> list[tuple[Record, Record | None]]:
            shipped = self.maps.parent_state.flat
            return [(rec, (shipped.get(key) or ({}, ''))[0])
                    for key, (rec, _file) in self.maps.english_state.flat.items()]

        def cells() -> list[Record]:
            return [rec for loaded in self.maps.english_files for rec in loaded.records
                    if rec.get('type') == 'Cell']
        errors += names.unseen_problems(self.source.records, shown, english, cells)
        problems = (self.maps.own_problems() + self.maps.copy_problems(self.source.records)
                    + names.entry_problems())
        segments = [item for item in body if isinstance(item, Segment)]
        # A declared change is an error even in a draft (`run`).
        errors += self.speaker_splits(segments)
        problems += self.place(segments)
        records = [rec for item in body
                   for rec in (item.records(False) if isinstance(item, Segment) else [item])]
        problems += split_topics.answer_problems(self.maps, records)
        placed = [rec for item in body
                  for rec in (item.records(True) if isinstance(item, Segment) else [item])]
        try:
            if head is None:
                raise MapError('the source has no header')
            header = self.header(head, len(records), refused if self.layer.draft else None)
        except MapError as error:
            errors.append(f'Header: {error}')
            header = {}
        problems += self.texts.unused(excused)
        problems += [f'{row.where}: {row.record}: the {row.change} row is redundant: the parent '
                     + ('splits its donors, the lines on its clip with its English, by player '
                        'sex, so the build splits it as they are' if row.change == overrides.SPLIT
                        else 'does not split its donors, the lines on its clip with its English, '
                        'by player sex, so the build keeps it whole as they are')
                     + '; delete it with `python3 -m tools.mods.generate prune`'
                     for row in self.redundant_splits]
        # A declared change no record took is an error even in a draft: its
        # entry describes a plugin that no longer exists.
        errors += self.maps.overrides.unused()
        if not self.layer.draft:
            errors = [f'{item.record}: {item.detail}' for item in refused] + problems + errors
        if errors:
            raise GenerateError('\n'.join(errors))
        return Generated([header] + records, overlay.core_keys(self.maps.parent_files),
                         self.sources, refused, problems,
                         unique(self.texts.strings),
                         [dict(header, num_objects=len(placed))] + placed,
                         self.source)

    def place(self, segments: list[Segment]) -> list[str]:
        """Set each placed INFO's prev_id and next_id from its Spanish
        topic's target order (tools/mods/topic_order.py#targets) and
        choose the order the plugin holds them in, all under the first
        dialogue record of their topic: the mod's file order when the
        engine then leaves the target, else the target's own order. A
        topic the layer folds into (`Maps.folds`) keeps that record alone. A
        DELETED INFO keeps the parent line's prev_id and next_id, so the
        engine deletes it in place; a split line that moves carries its
        copies (`carry`). The problems are each topic neither order
        reproduces."""
        out: list[str] = []
        groups: list[tuple[str, str, list[topic_order.Placed]]] = []
        seen: set[str] = set()
        for segment in segments:
            topic = str(segment.source['id'])
            if fold(topic) in seen:
                out.append(f'Dialogue:{topic}: the source holds the topic twice')
            seen.add(fold(topic))
            groups.append((topic, str(segment.source.get('dialogue_type')), [
                topic_order.Placed(line.source, line.topic, str(line.record['id']))
                for line in segment.lines if not line.twin_of and not line.parent_copy]))
        try:
            targets = topic_order.targets(self.maps, groups)
        except MapError as error:
            return out + [f'no target order: {error}']
        home: dict[str, Segment] = {}
        lines: dict[str, list[Line]] = {}
        folded = set(self.maps.folds.values())
        for segment in segments:
            segment.dialogues = [dial for dial in segment.dialogues
                                 if fold(dial.get('id')) not in folded
                                 or fold(dial.get('id')) not in home]
            for dial in segment.dialogues:
                home.setdefault(fold(dial.get('id')), segment)
                segment.chosen[fold(dial.get('id'))] = []
            for line in segment.lines:
                lines.setdefault(fold(line.topic), []).append(line)
        for name, mine in lines.items():
            order = targets.get(name, [])
            around = topic_order.neighbours(order)
            for line in mine:
                if not merge.deleted(line.record):
                    line.record['prev_id'], line.record['next_id'] = around[
                        fold(line.record['id'])]
            carry = self.carry(name, mine)
            want = [fold(rid) for rid in order]
            rank = {fold(rid): n for n, rid in enumerate(order)}
            ranked = sorted(mine, key=lambda line: rank.get(fold(line.record['id']), -1))
            chosen = carry(ranked)
            for candidate in (carry(mine), chosen):
                if topic_order.replay(self.maps, name, [line.record for line in candidate]) \
                        == want:
                    chosen = candidate
                    break
            else:
                out.append(f'Dialogue:{name}: no order of the plugin\'s lines leaves the '
                           "topic in the mod's English order mapped to the parent")
            if name in home:
                home[name].chosen[name] = chosen
            else:
                out.append(f'Dialogue:{name}: lines land on it, but no dialogue of the source '
                           'maps to it')
        return out

    def carry(self, topic: str, mine: list[Line]) -> Callable[[list[Line]], list[Line]]:
        """Make each split line that moves take its copies along, and
        return how to order a candidate file order for that.

        The engine keeps a known INFO where it is when its prev_id is the
        one it holds, and moves only the INFO itself
        (references/openmw f4bec41, components/esm3/infoorder.hpp
        #InfoOrder::insertInfo). A twin's prev_id is its male line's in the
        parent and in the target, so a moved male line would leave its
        twin behind. So each copy of a moved split line takes the line's
        new prev_id and comes before it in the file, the last copy first:
        each lands right after that prev_id, ahead of the ones read before
        it, and the line itself last, ahead of them all. `mine` is the
        topic's lines, each split's line followed by its copies
        (`Generator.info`); their prev_id are set already."""
        stored = {fold(line.record.get('id')): fold(line.record.get('prev_id'))
                  for line in self.maps.parent_order(topic)[0]}
        moving: dict[int, list[Line]] = {}
        head: Line | None = None
        for line in mine:
            if line.parent_copy:
                continue  # placed by its own prev_id (`speaker_splits`)
            if not line.twin_of:
                head = line
                continue
            if merge.deleted(line.record):
                continue  # a copy the layer deletes stays where the parent has it
            if head is None or merge.deleted(head.record) or fold(head.record.get('prev_id')) \
                    == stored.get(fold(head.record.get('id'))):
                continue
            line.record['prev_id'] = head.record['prev_id']
            moving.setdefault(id(head), []).append(line)
        carried = {id(line) for copies in moving.values() for line in copies}

        def order(candidate: list[Line]) -> list[Line]:
            out: list[Line] = []
            for line in candidate:
                if id(line) not in carried:
                    out += list(reversed(moving.get(id(line), []))) + [line]
            return out
        return order

    # -- classes ---------------------------------------------------------------

    def dialogue(self, rec: Record) -> list[Record]:
        """The parent's record of each Spanish topic the mod's dialogue
        maps to; a topic the parent lacks is the mod's record under the id
        the layer's own topics.tsv gives it (G5), one the layer folds into
        the parent's topic (`Maps.folds`) the parent's, and a journal the parent
        lacks is the mod's record under its own id, which no one sees.

        A DELETED dialogue is a DELETED record for each topic it erases
        (`Maps.erased_by`). The engine then drops the topic with its lines
        (references/openmw, apps/openmw/mwworld/esmstore.cpp#ESMStore::load)
        and lists and links only live topics
        (apps/openmw/mwdialogue/dialoguemanagerimp.cpp), so a line, choice or
        AddTopic elsewhere that still names it shows plain text or does
        nothing. To delete a topic the parent does not hold is no error: the
        engine erases nothing, and so does the record kept here for it."""
        if merge.deleted(rec):
            gone: list[Record] = []
            for name in self.maps.erased_by(rec):
                held = self.maps.parent_state.topics.get(fold(name))
                if held is not None:
                    self.sources.add(held.file)
                gone.append(dict(json_copy(held.record if held is not None else rec),
                                 flags='DELETED'))
            return gone
        english = str(rec['id'])
        kind = str(rec.get('dialogue_type'))
        names = self.maps.topics_of(english, kind)
        if not names:
            names = [self.maps.topic(english, kind)]
        new = kind == 'Topic' and fold(english) not in self.maps.topic_rows and bool(
            self.maps.own_rows.get(fold(english))) and fold(english) not in self.maps.folds
        if kind == 'Journal' and names == [english] and \
                fold(english) not in self.maps.parent_state.topics:
            return [json_copy(rec)]
        out: list[Record] = []
        for mapped in names:
            found = self.maps.parent_state.topics.get(fold(mapped))
            if new:
                if found is not None:
                    raise MapError(f'the layer names the new topic {english!r} {mapped!r}, '
                                   'which the parent already carries', NEW_TOPIC)
                out.append(dict(json_copy(rec), id=mapped))
                continue
            if found is None:
                raise MapError(f'the parent carries no topic {mapped!r}; a mod layer that adds '
                               "a topic names it in the layer's topics.tsv", NEW_TOPIC)
            if found.record.get('dialogue_type') != rec.get('dialogue_type'):
                raise MapError(f'the parent\'s {mapped!r} is a {found.record.get("dialogue_type")}',
                               'dialogue type differs')
            self.sources.add(found.file)
            out.append(json_copy(found.record))
        return out

    def parent_line(self, topic: str, rid: str) -> merge.Line | None:
        """The parent's live line of `rid` under `topic`; None for a line
        the parent lacks."""
        order, places = self.maps.parent_order(topic)
        at = places.get(fold(rid))
        return order[at] if at is not None else None

    def split(self, out: Record, half: Half, male: Record | None) -> None:
        """Add to `out`, the mod's line under a half's id, what the parent's
        split gives that half: its PcSex filter, in the highest slot the
        mod's filters leave free (align.free_slot, as `player_sex split`
        places it), and its speaker sex. A twin keeps the parent's sound
        rule (DEC-0399, DEC-0415): on its male line's path it plays the
        male half's clip, on its own path the male half's path plus F.
        A twin whose male line the mod moves to another recording follows
        it to that path plus F when that is a Spanish clip, which says the
        same words (align.twin_sound_path), or a clip of the layer's own
        (plan/261103-1304/D6), which moves the path and never the text.
        `male` is the parent's record of the line the half copies."""
        if half.pc_sex is not None:
            filters = list(out.get('filters') or [])
            if any(f.get('function') == align.PC_SEX for f in filters):
                raise MapError('the mod tests PcSex in a line the parent splits by player sex',
                               SPLIT_CLASH)
            slot = align.free_slot(filters)
            if slot is None or len(filters) >= align.FILTER_SLOTS:
                shown = '; '.join(' '.join(str(part) for part in (
                    f"{f.get('index')}:", f.get('filter_type'), f.get('function'), f.get('id'),
                    f.get('comparison'), (f.get('value') or {}).get('data')) if part not in
                    ('', None)) for f in filters)
                raise MapError(f"the parent splits it by player sex, but the mod's filters "
                               f'fill all {align.FILTER_SLOTS} slots, so PcSex has none '
                               f'({shown})', SPLIT_FULL)
            out['filters'] = filters + [dict(half.pc_sex, index=slot)]
        if half.speaker_sex is not None:
            data = dict(out.get('data') or {})
            if str(data.get('speaker_sex') or 'Any') != 'Any':
                raise MapError(f"the mod's speaker sex is {data.get('speaker_sex')} in a line "
                               'the parent splits by speaker sex', SPLIT_CLASH)
            data['speaker_sex'] = half.speaker_sex
            out['data'] = data
        if male is None:
            return
        path = str(out.get('sound_path') or '')
        moved = fold(path).replace('\\', '/') != fold(male.get('sound_path')).replace('\\', '/')
        twin = self.published_twin(path)
        if moved and twin is not None:
            out['sound_path'] = twin
        elif align.twin_sound(half.record, male) == 'own':
            if moved:
                raise MapError(f'its twin {half.id} plays its own clip of '
                               f'{male.get("sound_path")!r}, and the mod plays {path!r}',
                               SPLIT_SOUND)
            out['sound_path'] = align.twin_sound_path(path)

    def published_twin(self, path: str) -> str | None:
        """The twin path of a male line on `path` (align.twin_sound_path)
        when a clip plays there: a Spanish clip of the parent's or one of
        the layer's own; else None."""
        if not path:
            return None
        twin = align.twin_sound_path(path)
        if self.maps.spanish_clip(twin) or renames_clip_key(twin) in self.maps.own_clips:
            return twin
        return None

    def info(self, rec: Record, dial: Record, key: str) -> list[Line]:
        """The INFOs the plugin holds for one of the mod's: the line, or
        each half of a line the parent splits by sex (G6, plan I4), their
        prev_id and next_id left to `place`. One refused only for a string
        raises StringRefused with every half, so a draft still places them."""
        maps = self.maps
        kind = str(dial.get('dialogue_type'))
        topic, rid = maps.info(str(dial['id']), str(rec['id']), kind)
        line = self.parent_line(topic, rid)
        chain = maps.copies(topic, rid) if line is not None else []
        # A split the layer declares on the line, refused beside another.
        spec = own_split_spec(maps, str(dial['id']), rec)
        # The layer's declared changes: each row held to the mod's filters,
        # then those that change them.
        maps.overrides.check(key, rec)
        rec = maps.declared(key, rec)
        kept = own_clip(maps, rec, dial) if not merge.deleted(rec) else None
        if kept is not None:
            rec = dict(rec, sound_path=kept)
        # A line may take its donors' text (`clip_donors`, `moved_donors`); a
        # refusal waits for its text, so a draft places it.
        donated: Inheritance | None = None
        failed: MapError | None = None
        if not merge.deleted(rec):
            try:
                donated = (clip_donors(maps, rec) if line is None
                           else moved_donors(maps, rec, topic, rid))
            except MapError as error:
                failed = error
        halved = donated is not None and donated.twin is not None
        # A split partner over unsplit donors: its copies go, as under an
        # `unsplit` row (`donor_whole`), which is then redundant.
        dropped = bool(chain) and donated is not None and not donated.split
        if dropped and maps.overrides.unsplit(key) is not None:
            self.redundant_splits.append(maps.overrides.unsplit(key))
        kept_text = maps.overrides.own_text(key)
        if kept_text is not None and donated is not None and donated.split:
            # Own Spanish for one half would be checked against the other
            # half's clip, so the row cannot apply here.
            maps.overrides.use(kept_text)
            raise MapError(f'{kept_text.where}: an own-text row, but the parent splits its donors '
                           f'({donated.shown}) by player sex, so each half takes theirs',
                           OWN_TEXT_SPLIT)
        whole = maps.overrides.unsplit(key) if not dropped else None
        if whole is not None and not halved and failed is None \
                and not any(align.pc_sex(half) is not None for half, _ in chain):
            raise overrides.OverrideError(f'{whole.where}: {key}: the parent does not split the '
                                          'line by player sex')
        if spec is not None and spec.speaker:
            self.speaker_refusals(rec, spec.row, key, topic, rid, kind, line, chain,
                                  donated is not None or failed is not None)
        own_split = spec.row if spec is not None and not spec.speaker else None
        if own_split is not None and (chain or merge.deleted(rec)):
            raise overrides.OverrideError(
                f'{own_split.where}: {key}: ' + ('the parent splits the line by sex already'
                                                 if chain else 'the mod deletes the line'))
        if own_split is not None and failed is not None:
            raise failed
        if own_split is not None and donated is not None:
            if not donated.split:
                raise MapError(f'{own_split.where}: a split row, but the parent does not split '
                               f"its donors ({donated.shown}) by player sex: it judged that "
                               'English not to gender the player', SPLIT_ROW)
            # The donors' split makes the row's (plan D6).
            self.redundant_splits.append(own_split)
            own_split = None
        if merge.deleted(rec):
            if line is None:
                raise MapError(f'it deletes the line {rid}, which the parent lacks under '
                               f'{topic!r}', 'DELETED INFO the parent lacks')
            # The mod's record under the parent's id, in the parent line's
            # place, so the engine deletes it there; its text, which no one
            # sees, is the parent's, so no English enters the plugin. A
            # split line's halves all go (G6).
            self.sources.add(line.file)
            out: list[Line] = []
            for parent, of in [(line.record, '')] + chain:
                gone = json_copy(rec)
                gone['id'] = str(parent['id'])
                gone['prev_id'] = str(parent.get('prev_id') or '')
                gone['next_id'] = str(parent.get('next_id') or '')
                if rec.get('text'):
                    gone['text'] = str(parent.get('text') or '')
                if rec.get('script_text'):
                    gone['script_text'] = hidden_ids(maps, str(rec['script_text']), key)
                out.append(Line(rec, topic, gone, True, of))
            return out
        english = maps.english_of(topic, rid) if line is not None else None
        en_line = (maps.english_state.topics[fold(english[0])].order.lines.get(fold(english[1]))
                   if english is not None and fold(english[0]) in maps.english_state.topics
                   else None)
        if line is not None:
            self.sources.add(line.file)
        if chain and en_line is None:
            raise MapError(f'the parent splits its line {rid} by sex, and it has no English '
                           'partner', SPLIT_UNPAIRED)
        if spec is not None and (spec.speaker or own_split is not None):
            return self.own_split(rec, key, topic, rid, kind, line, en_line, spec)
        if halved and whole is None and not chain:
            assert donated is not None
            return self.donor_split(rec, key, topic, rid, kind, donated, line, en_line)
        # A line kept whole over split donors takes the male half alone.
        given = donated.male if donated is not None and whole is not None else donated
        inherit = self.inherit(key, given, failed) if not merge.deleted(rec) else None
        parts = (halves(line.record, en_line.record, chain)
                 if line is not None and en_line is not None and whole is None and not dropped
                 else [])
        parents = {fold(half.id): half.record for half in parts}
        pending = Pending()
        mark = len(self.texts.strings)
        lines: list[Line] = []
        for half in parts or [None]:
            parent = half.record if half is not None else (line.record if line else None)
            hid = half.id if half is not None else rid
            # A split partner over split donors (`moved_donors`): each half
            # takes its donors' half, and the twin their sound rule.
            mine = (donated.twin if half.twin_of else donated.male) \
                if half is not None and halved and donated is not None else None
            out_rec = self.half(rec, Where(
                key, ('DialogueInfo', fold(topic), fold(hid)), 'DialogueInfo', hid, topic, kind,
                half.twin_of if half is not None else '', whole.dev if whole else '',
                speaker=half is not None and half.speaker),
                parent, en_line, pending,
                self.inherit(key, mine, None) if mine is not None else inherit)
            if half is not None and mine is not None:
                self.split(out_rec, half, None)
                if out_rec.get('sound_path'):
                    out_rec['sound_path'] = mine.sound_path(str(out_rec['sound_path']))
            elif half is not None:
                self.split(out_rec, half, parents.get(fold(half.twin_of)))
            elif given is not None and out_rec.get('sound_path'):
                # A `PcSex Equal 1` line over split donors plays as their twins.
                out_rec['sound_path'] = given.sound_path(str(out_rec['sound_path']))
            lines.append(Line(rec, topic, out_rec, True, half.twin_of if half else ''))
        if whole is not None or dropped:
            # Each of the parent's copies goes, in its place, so only the
            # whole line is live.
            for copied, of in chain:
                gone = {k: json_copy(v) for k, v in copied.items() if not k.startswith('_')}
                gone['flags'] = 'DELETED'
                lines.append(Line(rec, topic, gone, True, of))
        if parts:
            self.halves_agree(mark, pending)
        if pending.error is not None:
            for item in lines:
                item.emitted = False
            raise StringRefused(pending.error, lines)
        return lines

    def speaker_splits(self, segments: list[Segment]) -> list[str]:
        """Split by speaker sex each parent line a `speaker-split` row names
        (tools/mods/overrides.py), as core splits its own (DEC-0274,
        DEV-CORE-7): the parent's record under its id, filtered Male, then
        a Female copy `<id>W` (overrides.speaker_copy_id), filtered the same
        otherwise, with our own Spanish of the line's English. Both join
        the segment of a topic the mod writes, and `place` gives them the
        places topic_order.target holds for them: the line's own, and the
        copy right after it. The problems are the rows that cannot apply:
        a fingerprint that is not the parent's line, a line the mod writes,
        the parent splits or filters by sex, a topic the mod does not
        write, or a copy with no Spanish of ours."""
        out: list[str] = []
        home = {fold(dial.get('id')): (segment, dial)
                for segment in segments for dial in segment.dialogues}
        for row in self.maps.overrides.speaker_splits():
            _kind, english_topic, english_id = row.record.split(':', 2)
            where = f'{row.where}: {row.record}'
            found = self.maps.english_state.topics.get(fold(english_topic))
            if found is None:
                out.append(f'{where}: no topic {english_topic!r} of the masters')
                continue
            kind = str(found.record.get('dialogue_type'))
            try:
                topic, rid = self.maps.info(english_topic, english_id, kind)
            except MapError as error:
                out.append(f'{where}: {error}')
                continue
            line = self.parent_line(topic, rid)
            en_line = found.order.lines.get(fold(english_id))
            cid = overrides.speaker_copy_id(rid)
            problem = (
                'the parent has no live line of it' if line is None else
                'its English line is gone' if en_line is None or en_line.deleted else
                f'the parent\'s line is now {overrides.line_fingerprint(line.record)}, the '
                f'row was written against {row.filters}; check {row.dev} again'
                if overrides.line_fingerprint(line.record) != row.filters else
                f'the mod writes the line, so it takes an `{overrides.OWN_SPEAKER_SPLIT}` row on '
                'its own record'
                if (fold(topic), fold(rid)) in self.source_lines else
                'the parent splits the line by sex already'
                if self.maps.copies(topic, rid) or str(
                    (line.record.get('data') or {}).get('speaker_sex') or 'Any') != 'Any' else
                f'the copy id {cid} is taken under {topic!r}'
                if self.parent_line(topic, cid) is not None
                or (fold(topic), fold(cid)) in self.source_lines else
                f'the mod writes no line of {topic!r}, so the plugin carries no dialogue '
                'for it' if fold(topic) not in home else '')
            if problem:
                out.append(f'{where}: {problem}')
                continue
            assert line is not None and en_line is not None
            segment, dial = home[fold(topic)]
            male = {k: json_copy(v) for k, v in line.record.items() if not k.startswith('_')}
            male['data'] = dict(male.get('data') or {}, speaker_sex='Male')
            female = dict(json_copy(male), id=cid)
            female['data'] = dict(male['data'], speaker_sex='Female')
            at = Where(row.record, ('DialogueInfo', fold(topic), fold(cid)), 'DialogueInfo', cid,
                       topic, str(dial.get('dialogue_type')), rid, speaker=True)
            try:
                female['text'] = self.texts.spanish(at, 'text', str(en_line.record.get('text')
                                                                     or ''), None)
            except MapError as error:
                out.append(f'{where}: its Female copy {cid} needs our Spanish: {error}')
                continue
            self.maps.overrides.use(row)
            self.sources.add(line.file)
            segment.lines += [Line(line.record, topic, male, True, parent_copy=True),
                              Line(line.record, topic, female, True, rid, parent_copy=True)]
        return out

    def own_split(self, rec: Record, key: str, topic: str, rid: str, kind: str,
                  line: merge.Line | None, en_line: merge.Line | None,
                  spec: OwnSplit) -> list[Line]:
        """The two halves of a line the layer splits itself (`spec`,
        tools/mods/overrides.py): the line under its id, then the copy
        `spec.copy_id` right after it.

        By player sex (`split`), as `player_sex split` splits one of the
        parent's (DEC-0388): the line takes `PcSex 0` in its highest free
        slot and its twin `<id>F` `PcSex 1`; the twin plays the line's sound
        path (DEC-0399) and copies its result script but for the shown
        literals. Where a clip plays on that path plus F
        (`published_twin`), the twin plays it, as a donor split's twin
        does (TOOL-0546), so a woman hears no masculine clip; a Spanish
        one of the parent's also gives the twin its text (`half`). Else
        the twin's text and literals are our own; so are the line's once
        the twin's are (`halves_agree`).

        By speaker sex (`own-speaker-split`), as core splits its own
        (DEC-0274): the line is filtered Male, and its Female copy `<id>W`
        is that very record with only its text our own Spanish, which no
        parent's line gives it; so its filters, sound and script are the
        line's (align.speaker_sex_copy_of). The line keeps the text it
        has, the parent's or ours (`speaker_refusals` holds what it may
        be)."""
        pending = Pending()
        mark = len(self.texts.strings)
        lines: list[Line] = []
        for hid, twin_of in ((rid, ''), (spec.copy_id(rid), rid)):
            at = Where(key, ('DialogueInfo', fold(topic), fold(hid)), 'DialogueInfo', hid, topic,
                       kind, twin_of, split=spec.row.dev if not spec.speaker else '',
                       speaker=spec.speaker and bool(twin_of))
            if spec.speaker and twin_of:
                out_rec = json_copy(lines[0].record)
                out_rec['id'] = hid
                out_rec['data'] = dict(out_rec.get('data') or {}, speaker_sex='Female')
                out_rec['text'] = pending.take(lambda: self.texts.spanish(
                    at, 'text', str(rec['text']), None), '')
            elif spec.speaker:
                out_rec = self.half(rec, at, line.record if line is not None else None,
                                    en_line, pending)
                self.split(out_rec, Half(out_rec, '', None, 'Male'), None)
            else:
                parent = line.record if line is not None and not twin_of else None
                out_rec = self.half(rec, at, parent, en_line if parent is not None else None,
                                    pending)
                self.split(out_rec, Half(out_rec, twin_of, pc_sex_filter(1 if twin_of else 0),
                                         None), None)
                twin = self.published_twin(str(out_rec.get('sound_path') or '')) \
                    if twin_of else None
                if twin is not None:
                    out_rec['sound_path'] = twin
            lines.append(Line(rec, topic, out_rec, True, twin_of))
        if not spec.speaker:
            self.halves_agree(mark, pending)
        if pending.error is not None:
            for item in lines:
                item.emitted = False
            raise StringRefused(pending.error, lines)
        return lines

    def speaker_refusals(self, rec: Record, row: overrides.Override, key: str, topic: str,
                         rid: str, kind: str, line: merge.Line | None,
                         chain: list[tuple[Record, str]], donors: bool) -> None:
        """Refuse an `own-speaker-split` row (`own_split`) on a line it
        cannot split: one no speaker says (`speaker_sex.SPOKEN`), with no
        text, that the mod deletes, that the parent splits by sex or whose
        parent line is a half of a split, whose speaker sex is set, on a
        recording, whose text comes from donors (`line_donors`), or whose
        copy id another line holds."""
        from tools.checks.speaker_sex import SPOKEN  # noqa: E402
        cid = overrides.speaker_copy_id(rid)
        parent = line.record if line is not None else {}
        sex = str((rec.get('data') or {}).get('speaker_sex') or 'Any')
        said = kind if kind not in SPOKEN else str(
            (rec.get('data') or {}).get('dialogue_type') or kind)
        problem = (
            f'a {said} line is not a spoken line' if said not in SPOKEN else
            'the mod deletes the line' if merge.deleted(rec) else
            'the line has no text' if not rec.get('text') else
            'the parent splits the line by sex already' if chain else
            "the parent's line is a half of a split by sex"
            if align.pc_sex(parent) is not None
            or str((parent.get('data') or {}).get('speaker_sex') or 'Any') != 'Any' else
            f"the mod's speaker sex is {sex}" if sex != 'Any' else
            'the line plays a recording, which the copy would share'
            if rec.get('sound_path') else
            "its text is its donors', the parent's lines on its clip" if donors else
            f'the copy id {cid} is taken under {topic!r}'
            if self.parent_line(topic, cid) is not None
            or (fold(topic), fold(cid)) in self.source_lines else '')
        if problem:
            raise overrides.OverrideError(f'{row.where}: {key}: {problem}; check {row.dev} again')

    def donor_split(self, rec: Record, key: str, topic: str, rid: str, kind: str,
                    donated: Inheritance, line: merge.Line | None = None,
                    en_line: merge.Line | None = None) -> list[Line]:
        """The two halves of a line with no partner by id, or an unsplit one,
        whose donors the parent splits by player sex (plan D4 of
        docs/plans/impl/261104-1048-pfp-clip-partners.md), placed as
        `own_split` places a split: the line under its id with `PcSex 0` in
        its highest free slot, then its twin `<id>F` with `PcSex 1`. Each
        half takes its donors' half's text (`donated`), and the twin plays
        the donor twins' sound rule applied to the line's path, whether or
        not a clip is published. A twin id another line of the mod or the
        parent holds in the topic is CLIP_TWIN_ID. A line paired by id with
        the parent's unsplit `line` (`moved_donors`), whose English line is
        `en_line`, keeps its partner's flags and literals on both halves."""
        twin = align.twin_id(rid)
        if self.parent_line(topic, twin) is not None or (fold(topic), fold(twin)) in \
                self.source_lines:
            raise MapError(f"its donors ({donated.shown}) are split by player sex, and the "
                           f'twin id {twin} is taken under {topic!r}', CLIP_TWIN_ID)
        assert donated.twin is not None
        pending = Pending()
        mark = len(self.texts.strings)
        lines: list[Line] = []
        for hid, twin_of, value, given in ((rid, '', 0, donated.male), (twin, rid, 1, donated.twin)):
            out_rec = self.half(rec, Where(
                key, ('DialogueInfo', fold(topic), fold(hid)), 'DialogueInfo', hid, topic, kind,
                twin_of), line.record if line is not None else None, en_line, pending,
                self.inherit(key, given, None))
            try:
                self.split(out_rec, Half(out_rec, twin_of, pc_sex_filter(value), None), None)
            except MapError as error:
                if error.reason != SPLIT_FULL:
                    raise
                raise MapError(f'its donors ({donated.shown}) are split by player sex, but the '
                               f"mod's filters fill all {align.FILTER_SLOTS} slots, so PcSex has "
                               'none; an `unsplit` row (tools/mods/overrides.py) keeps it whole '
                               'with their male half', SPLIT_FULL) from error
            if out_rec.get('sound_path'):
                out_rec['sound_path'] = given.sound_path(str(out_rec['sound_path']))
            lines.append(Line(rec, topic, out_rec, True, twin_of))
        self.halves_agree(mark, pending)
        if pending.error is not None:
            for item in lines:
                item.emitted = False
            raise StringRefused(pending.error, lines)
        return lines

    def half(self, rec: Record, at: Where, parent: Record | None,
             en_line: merge.Line | None, pending: Pending,
             inherit: Callable[[], Inheritance] | None = None) -> Record:
        """The mod's line under `at`'s id with its text and literals ours or
        those of `parent`, the parent's record of that id (None for a line
        the parent lacks), whose English line is `en_line`, or with the text
        of its donors (`inherit`, `Generator.inherit`). A half's English is
        its split line's (align.copy_source)."""
        out = json_copy(rec)
        out['id'] = at.id
        if parent is not None and en_line is not None:
            carry_quest_state(out, rec, en_line.record, parent)
        if rec.get('text'):
            # A line with donors takes their text, which wins over the
            # clip's (`clip_donors`).
            # The twin of the layer's own split speaks over its line's clip,
            # which says no text of its own (DEC-0399), unless the parent
            # publishes a Spanish clip on that path plus F, which it plays
            # and whose words it takes (`own_split`).
            path = str(rec.get('sound_path') or '')
            mute = bool(at.split and at.twin_of) and not (
                path and self.maps.spanish_clip(align.twin_sound_path(path)))
            voice = None if mute or inherit is not None else self.voice(rec, at, parent)

            def partner() -> tuple[str, str]:
                if parent is None:
                    raise MapError('a new line: the parent has no partner', NEW_STRING)
                if en_line is None:
                    raise MapError('the parent line has no English partner', NEW_STRING)
                # A twin's explicit link `@form#` (DEC-0388(2)) resolves
                # through the parent's phrase forms: the engine reads every
                # content file's `.top` into one map (tools/links/phrase_forms.py),
                # and `<layer>:phrase-forms` checks the plugin's markers.
                # The parent's line translates what its recording says
                # (tools/tree/said.py), which a mod's fixed subtitle matches.
                # Keyed as the aligned table keys the parent's line: its
                # topic and id, a twin by its line's (tools/tree/said.py).
                # A mod that kept the master's text kept core's line, so a
                # row the mod did not write (an `ear` row) still matches it.
                declared = self.said.get((engine_fold(at.topic), at.twin_of or at.id))
                english = str(en_line.record.get('text') or '')
                if declared is not None and str(rec['text']) != english:
                    english = declared.english
                return english, str(parent.get('text') or '')
            out['text'] = pending.take(
                lambda: self.texts.spanish(at, 'text', str(rec['text']), partner, voice, inherit),
                '')
        if rec.get('script_text'):
            def literals() -> dict[str, str]:
                if parent is None or en_line is None:
                    raise MapError('the parent line has no English partner', NEW_STRING)
                return literal_pairs(str(en_line.record.get('script_text') or ''),
                                     str(parent.get('script_text') or ''))
            out['script_text'] = script_text(self.texts, self.maps, at, 'script_text',
                                             str(rec['script_text']), literals, pending)
        return out

    def inherit(self, key: str, found: Inheritance | None,
                failed: MapError | None) -> Callable[[], Inheritance] | None:
        """How a half of the mod line of pin key `key` takes its donors'
        text: what `clip_donors` or `moved_donors` gave it (`found`), or
        the refusal it raised (`failed`); None for a line with no donors,
        whose text resolves as before. An `own-text` row of the line
        (tools/mods/overrides.py) keeps the store's Spanish instead, and
        counts as used only here, where the line has donors (or donors that
        refuse)."""
        row = self.maps.overrides.own_text(key)
        if failed is not None:
            # The row keeps our text over donors that disagree on theirs,
            # never over a refusal of the line's logic.
            if row is not None:
                self.maps.overrides.use(row)
                if failed.reason in STRING_REASONS:
                    return None
            error = failed

            def refused() -> Inheritance:
                raise error
            return refused
        if found is None:
            return None
        if row is not None:
            self.maps.overrides.use(row)
            return None
        return lambda: found

    def voice(self, rec: Record, at: Where, parent: Record | None) -> Callable[[], str] | None:
        """How a line on a Spanish clip of the parent's finds its text
        (plan D4), or None for a line on no such clip: the text of `parent`,
        the parent's record of the half, while the parent's line plays that
        clip; else that of the parent's lines that own the clip
        (renames.py#Maps.clip_owners), which must agree; with no owner,
        that of the parent's Says that play it (`Maps.clip_says`), which
        must agree too. A twin of a line
        that moved onto another line's clip plays that clip plus F when it
        is a Spanish clip (`split`), and takes its owners' text; else it has
        no such text."""
        path = str(rec.get('sound_path') or '')
        clip = self.maps.spanish_clip(path)
        if clip is None:
            return None
        twin_clip = self.maps.spanish_clip(align.twin_sound_path(path)) if at.twin_of else None
        line = self.parent_line(at.topic, at.twin_of or at.id) if at.topic else None
        here = line.record if line is not None else None

        def text() -> str:
            if parent is not None and here is not None and renames_clip_key(
                    str(here.get('sound_path') or '')) == clip:
                return str(parent.get('text') or '')
            said = clip
            if at.twin_of:
                if twin_clip is None:
                    raise MapError(f'its male line plays the clip {clip}, which the parent\'s '
                                   'line does not, so no twin text says it', VOICE_OWNERS)
                said = twin_clip
            owners = self.maps.clip_owners.get(said, [])
            # A clip no line owns says what the parent's Says of it say.
            texts = list(dict.fromkeys(
                [str(owner.get('text') or '') for owner in owners] if owners
                else self.maps.clip_says.get(said, [])))
            if len(texts) != 1:
                who = 'lines' if owners else 'Says'
                raise MapError(f'the parent\'s {who} on {said} say {len(texts)} texts: '
                               + ' | '.join(texts), VOICE_OWNERS)
            return texts[0]
        return text

    def halves_agree(self, mark: int, pending: Pending) -> None:
        """The halves of a split take one string from one source: when one
        takes our own Spanish, or a donor layer's, a half that takes the
        parent's is refused (HALF_OWNED), as the `player-sex` gate fails a
        half that changed alone. `mark` is where the split's strings start in `Texts.strings`."""
        strings = self.texts.strings
        owned = {(item.field, item.english) for item in strings[mark:]
                 if item.status in (OWN, DONATED)}
        for n in range(mark, len(strings)):
            item = strings[n]
            if (item.field, item.english) in owned and item.status in (CORE, REVIEWED):
                strings[n] = replace(item, status=HALF_OWNED, spanish='')
                pending.error = pending.error or MapError(
                    f'{item.field}: another half of the split owns its Spanish, so '
                    f'{item.where.id} needs ours too (english '
                    f'{mod_store.fingerprint(item.english)})', HALF_OWNED)

    def script(self, rec: Record, key: str) -> Record:
        flat = merge.flat_key(rec)
        assert flat is not None
        carried = self.maps.parent_state.flat.get(flat)
        if carried is not None:
            self.sources.add(carried[1])
        out = json_copy(rec)
        pending = Pending()
        # The layer's declared changes (tools/mods/overrides.py) are the
        # mod's text for it: a Say's sound file is no literal we translate.
        text = self.maps.overrides.script_text(key, str(rec.get('text') or ''))
        out['text'] = script_text(
            self.texts, self.maps, self.where(rec, key, flat), 'text', text,
            (lambda: self.maps.literals(str(rec['id']))) if carried is not None else None,
            pending)
        pending.done()
        return out

    @staticmethod
    def where(rec: Record, key: str, flat: Key) -> Where:
        rid = rec.get('id') or rec.get('effect_id') or rec.get('skill_id') or ''
        return Where(key, flat, str(rec.get('type')), str(rid))

    def flat(self, rec: Record, key: str) -> Record:
        """A record a later file replaces whole: an object with its text
        fields translated, or any other kind with no visible text as the
        mod has it (plan G1)."""
        kind = str(rec.get('type'))
        flat = merge.flat_key(rec)
        if flat is None:
            raise MapError(f'{kind} records are not supported in a mod layer',
                           f'{UNSUPPORTED}: {kind}')
        if merge.deleted(rec):
            raise MapError('a DELETED record is not supported in a mod layer',
                           'DELETED record')
        if kind in align.FIELDS:
            return self.object(rec, key)
        if mod_store.record_strings(rec, key):
            raise MapError(f'{kind} records with visible text are not supported',
                           f'{UNSUPPORTED}: {kind}')
        carried = self.maps.parent_state.flat.get(flat)
        if carried is not None:
            self.sources.add(carried[1])
        return rec  # as the source has it, shared (`json_copy`)

    def object(self, rec: Record, key: str) -> Record:
        """The mod's object with each text field ours or the parent
        partner's; an object the masters lack has no partner, so its text
        needs our own Spanish, save a name, which may take its shared
        Spanish (tools/mods/names.py)."""
        flat = merge.flat_key(rec)
        assert flat is not None
        carried = self.maps.parent_state.flat.get(flat)
        english = self.maps.english_state.flat.get(flat)
        if carried is not None:
            self.sources.add(carried[1])
        out = json_copy(rec)
        at = self.where(rec, key, flat)
        pending = Pending()
        # The name first, which align.FIELDS lists first anyway: an unseen
        # one keeps the rest in English (`Texts`).
        for name, text in sorted(align.texts(rec), key=lambda item: item[0] != mod_names.FIELD):
            if not text:
                continue
            partner: Partner | None = None
            if carried is not None and english is not None:
                def partner(name: str = name) -> tuple[str, str]:
                    assert english is not None and carried is not None
                    return get_field(english[0], name), get_field(carried[0], name)
            kind = mod_names.kind_of(rec) if name == mod_names.FIELD else None
            named = (kind, text) if kind is not None else None
            set_field(out, name, pending.take(
                lambda name=name, text=text, partner=partner, named=named: self.texts.spanish(
                    at, name, text, partner, named=named), text))
        pending.done()
        return out

    def header(self, rec: Record, count: int, refused: list[Refusal] | None = None) -> Record:
        """The plugin's header. With `refused` (a draft build), a description
        that needs our own Spanish is left empty, and an author or description
        the header cannot hold is the mod's author or empty, each refused
        there."""
        masters: list[list[Any]] = [list(m) for m in rec.get('masters') or []]
        english = self.layout.english_names(self.maps.parent)
        known = {fold(name) for name in english}
        strange = [m[0] for m in masters if fold(m[0]) not in known]
        if strange:
            raise MapError(f'masters {strange} are not the English files of the parent\'s '
                           f'ancestry ({", ".join(english)})')
        parent = self.layout.layer(self.maps.parent)
        if parent.mod is not None and fold(parent.mod) not in {fold(m[0]) for m in masters}:
            # The English edge the layers mirror (plan/261126-1044/D1, D2).
            raise MapError(f'the mod does not master {parent.mod}, the English mod of its '
                           f'parent layer {parent.id}')
        for item in self.layout.ancestry(self.maps.parent):
            for name in self.layout.content(item.id):
                # A mod ancestor's plugin always: the engine then refuses
                # this one without it or before it (plan/261126-1044/D1).
                if name in self.sources or item.mod is not None:
                    masters.append([name, 0])  # the pack's to write (module doc)
        author = self.layer.author or str(rec.get('author') or '') + AUTHOR_SUFFIX
        english = str(rec.get('description') or '')
        try:
            description = (self.texts.spanish(Where('Header', ('Header',), 'Header', ''),
                                              'description', english, None)
                           if english else '')
        except MapError as error:
            if refused is None:
                raise
            refused.append(Refusal('Header', error.reason, f'description: {error}'))
            description = ''
        fallback = {'author': str(rec.get('author') or ''), 'description': ''}
        fields = {'author': author, 'description': description}
        for label, limit in (('author', AUTHOR_BYTES), ('description', DESCRIPTION_BYTES)):
            try:
                size = len(fields[label].encode(ENCODING))
            except UnicodeEncodeError as error:
                problem = MapError(f'the {label} has a character Windows-1252 lacks: {error}',
                                   f'header {label} does not fit')
            else:
                if size <= limit:
                    continue
                problem = MapError(f'the {label} is {size} bytes; the header holds {limit}',
                                   f'header {label} does not fit')
            if refused is None:
                raise problem
            refused.append(Refusal('Header', problem.reason, f'{label}: {problem}'))
            fields[label] = fallback[label]
        author, description = fields['author'], fields['description']
        return {'type': 'Header', 'flags': rec.get('flags', ''), 'version': rec.get('version'),
                'file_type': rec.get('file_type', 'Esp'), 'author': author,
                'description': description, 'num_objects': count, 'masters': masters}


def generate(layout: Tree, layer: str) -> Generated:
    try:
        return Generator(layout, layer).run()
    except (MapError, mod_store.StoreError, mod_source.SourceError) as error:
        raise GenerateError(str(error)) from error


def built_json(layout: Tree, layer: str) -> Path:
    """The generated records in tes3conv JSON, which the checks read and
    tools/mods/pack.py packs into the plugin file."""
    plugin = layout.layer(layer).mod
    assert plugin is not None
    return layout.tmp(layer) / f'{Path(plugin).stem}.json'


# The built lists this process has read outside any `held` block
# (`record_list`), by path, `world` and the trace that saw the read
# (`tracer`): the file's status when read, and its records. A block keeps
# its own (tools/mods/source.py#HELD_LISTS).
_LISTS: dict[tuple[str, bool, tuple[int, str]],
             tuple[tuple[int, int, int, int], list[Record]]] = {}


def tracer() -> tuple[int, str]:
    """Which traces record this process's reads now: the check's recorder
    and the build chain's folder. A memo serves only the traces that saw
    its file read, so a read is never hidden from a trace."""
    return id(trace.RECORDER), os.environ.get(trace.BUILD_ENV, '')


def require_file(layout: Tree, path: Path) -> None:
    """Name a missing build product before trying to read it."""
    if not path.is_file():
        raise MissingBuild(f'{path.relative_to(layout.root)} is missing; run the build first')


def record_list(layout: Tree, layer: str, path: Path, world: bool = True) -> list[Record]:
    """The records of one of the layer's built lists, read once per
    process while the file keeps its status: a check that walks several
    parents' maps reads each ancestor's lists once. Each call returns a new
    list of the same records, which no reader changes (`json_copy`). The
    status is taken with the stat no trace records, as the forked checks'
    store takes it (tools/tree/shared.py#signature): the first read of the
    file, and any read after it changed, is traced as before."""
    require_file(layout, path)
    current(layout, layer)
    where = os.path.abspath(path)
    key = (where, world, tracer())
    lists = _LISTS if mod_source.HELD_LISTS is None else mod_source.HELD_LISTS
    status = shared.signature(where)
    memo = lists.get(key)
    if memo is not None and status is not None and memo[0] == status:
        return list(memo[1])
    try:
        found = mod_source.read_batches(path, world=world)
        records = mod_source.share(layout, layer, found) if world else \
            [rec for batch in found for rec in batch]
    except mod_source.SourceError as error:
        raise GenerateError(str(error)) from error
    if status is not None and status == shared.signature(where):
        lists[key] = (status, records)
    return list(records)


def current(layout: Tree, layer: str) -> None:
    """Raise StaleBuild unless the layer's build record vouches for its
    built products (tools/build/record.py#vouch): every reader of them
    here asks first, so no tool reads a build older than its inputs. A
    process checks once, or once per `one_load` block, and a build step
    checks nothing, its chain's seal vouching instead."""
    try:
        build_record.vouch(layout, layer)
    except build_record.StaleBuild as error:
        raise StaleBuild(str(error)) from error


def read_built(layout: Tree, layer: str, world: bool = True) -> list[Record]:
    """The records of the last build; without `world`, without the world's
    bulk (tools/mods/source.py#WORLD_FIELDS)."""
    path = built_json(layout, layer)
    return record_list(layout, layer, path, world)


def quest_name_keys(layout: Tree, layer: str) -> set[Key]:
    """The store keys (tools/mods/store.py#store_key) of the last build's
    quest-name lines: each journal INFO whose `quest_state` is `Name`,
    which the journal shows literally (tools/tree/markers.py#shown_as).
    The store keeps no `quest_state`, so a text gate that reads the
    store's Spanish asks the build. Only the dialogue is parsed."""
    path = built_json(layout, layer)
    require_file(layout, path)
    current(layout, layer)
    out: set[Key] = set()
    topic = ''
    for rec in mod_source.read_kinds(path, ('Dialogue', 'DialogueInfo')):
        if rec.get('type') == 'Dialogue':
            topic = str(rec.get('id') or '')
        elif rec.get('quest_state') == 'Name':
            out.add(mod_store.store_key(rec, topic))
    return out


def shipped_json(layout: Tree, layer: str) -> Path:
    """The records as the plugin ships them, an overlay on the English mod
    (tools/mods/overlay.py#records), beside the built JSON: the pack packs
    them, and `merge-order` and `headers` read them."""
    return built_json(layout, layer).with_suffix('.shipped.json')


def read_shipped(layout: Tree, layer: str) -> list[Record]:
    path = shipped_json(layout, layer)
    return record_list(layout, layer, path)


def placed_json(layout: Tree, layer: str) -> Path:
    """A draft's placed plugin (`Generated.placed`) beside the built JSON;
    a layer that is not a draft writes none, its plugin being the same."""
    return built_json(layout, layer).with_suffix('.placed.json')


def read_placed(layout: Tree, layer: str, world: bool = True) -> list[Record]:
    """The records whose order the `load-order` check proves: a draft's
    placed plugin, else the plugin; `world` as `read_built` takes it."""
    if not layout.layer(layer).draft:
        return read_built(layout, layer, world)
    path = placed_json(layout, layer)
    return record_list(layout, layer, path, world)


# --- the refusal report ------------------------------------------------------------

REPORT_COLUMNS: tuple[str, ...] = ('record', 'reason', 'detail')


def refusal_report(layout: Tree, layer: str) -> Path:
    """A draft build's refusals, beside the built JSON: `#` lines with the
    count of each reason, then one `record<TAB>reason<TAB>detail` line per
    refused record. A build that is not a draft writes none."""
    return built_json(layout, layer).with_suffix('.refused.tsv')


def one_line(text: str) -> str:
    """A reason or detail as the report holds it: no tab or line break."""
    return ' '.join(text.split())


def report_text(plugin: str, total: int, refused: list[Refusal],
                problems: list[str] | None = None) -> str:
    """The report: the count of each reason, the store's problems (an own
    string or review row that names nothing), then one line per record."""
    counts = Counter(one_line(item.reason) for item in refused)
    lines = [f'# The source records of {plugin} the draft build refuses '
             '(tools/mods/generate.py): '
             f'{len(refused)} of {total}.', '#', '# reason\trecords']
    lines += [f'# {reason}\t{count}' for reason, count in counts.most_common()]
    if problems:
        lines += ['#', f'# {len(problems)} store problems (tools/mods/store.py):']
        lines += [f'# {one_line(problem)}' for problem in problems]
    lines += ['#', '# ' + '\t'.join(REPORT_COLUMNS)]
    lines += ['\t'.join((item.record, one_line(item.reason), one_line(item.detail)))
              for item in refused]
    return '\n'.join(lines) + '\n'


def read_refused(layout: Tree, layer: str) -> dict[str, str]:
    """Pin key -> reason of each record the last build refused; none for a
    layer that is not a draft, whose build refuses nothing."""
    if not layout.layer(layer).draft:
        return {}
    path = refusal_report(layout, layer)
    require_file(layout, path)
    current(layout, layer)
    out: dict[str, str] = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            record, reason, _detail = line.split('\t', 2)
            out[record] = reason
    return out


def strings_report(layout: Tree, layer: str) -> Path:
    """Every visible string the last build resolved or refused, beside the
    built JSON (`Resolved.row`), for the text gates and the batch tools."""
    return built_json(layout, layer).with_suffix('.strings.json')


def read_strings(layout: Tree, layer: str) -> list[dict[str, Any]]:
    path = strings_report(layout, layer)
    require_file(layout, path)
    current(layout, layer)
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, list):
        raise GenerateError(f'{path}: not a list')
    return data


def text_givers(layout: Tree, layer: str,
                strings: list[dict[str, Any]]) -> dict[tuple[str, str], str]:
    """(engine-folded topic, engine-folded id) -> the layer whose text each
    line of the strings report `strings` says, where it is not the layer's
    own: the parent, or the donor that gave it (`Donors.giver`)."""
    parent = layout.layer(layer).parent
    assert parent is not None
    donors = Donors(layout, layer, overrides.read(layout, layer))
    out: dict[tuple[str, str], str] = {}
    for row in strings:
        if row['type'] != 'DialogueInfo' or row['field'] != 'text' or row['status'] == OWN:
            continue
        giver: str | None = parent
        if row['status'] == DONATED:
            given = donors.giver(('DialogueInfo', fold(row['topic']), fold(row['id'])),
                                 row['record'], 'text', row['english'])
            giver = given[0] if given is not None else None
        if row['status'] in RESOLVED and giver is not None:
            out[engine_fold(row['topic']), engine_fold(row['id'])] = giver
    return out


def strings_text(strings: list[Resolved]) -> str:
    return json.dumps([item.row() for item in strings], indent=1, ensure_ascii=False) + '\n'


def emitted_source(layout: Tree, layer: str,
                   records: list[Record]) -> list[tuple[Record, Record | None]]:
    """`with_dialogue` over the source records the last build emitted: all
    of them, or a draft's less the refused ones (`read_refused`)."""
    refused = set(read_refused(layout, layer)) - {'Header'}  # a header refusal is a field's
    return [(rec, dial) for rec, dial in with_dialogue(records)
            if mod_source.record_key(rec, str((dial or {}).get('id', ''))) not in refused]


def publish(records: list[Record], built: Path,
            sides: dict[Path, str | None] | None = None) -> None:
    """Write the side files `sides` (each path's new text, or None for one
    this build does not write) and the records `built`, each replaced
    whole, the records last (plan/261104-1610/D5, plan/261104-2045/D6). An
    interruption before the records move leaves the old records, which the
    record of their build vouches for only while their inputs hold
    (tools/build/record.py), so a stale layer stays stale. So records a
    current record vouches for always have the side files of their own
    build beside them."""
    built.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=built.parent) as scratch:
        def stage(path: Path, text: str) -> Path:
            data = text.encode('utf-8')
            sys.audit(trace.GENERATED, os.path.abspath(path), hashlib.sha256(data).hexdigest())
            part = Path(scratch) / path.name
            part.write_bytes(data)
            return part

        new = stage(built, json.dumps(records, indent=2, ensure_ascii=False) + '\n')
        staged = {path: stage(path, text) if text is not None else None
                  for path, text in (sides or {}).items()}
        for path, side in staged.items():
            if side is None:
                path.unlink(missing_ok=True)
            else:
                os.replace(side, path)
        os.replace(new, built)


def build(layout: Tree, layer: str) -> int:
    """Write the layer's records and the files beside them, a draft's
    refusal report included; the pack makes the plugin file from them."""
    name = layout.layer(layer).id
    plugin = layout.layer(name).mod
    if plugin is None:
        print(f'generate: layer {name} is no mod layer', file=sys.stderr)
        return 1
    report = refusal_report(layout, name)
    draft = layout.layer(name).draft
    # The Lua catalogs gate a draft too: a wrong key or placeholder makes
    # OpenMW drop the whole context (plan/261126-1044/D11).
    try:
        found = mod_catalogs.problems(layout, name)
    except mod_source.SourceError as error:
        print(f'generate: {error}', file=sys.stderr)
        print('generate: nothing built', file=sys.stderr)
        return 1
    for line in mod_catalogs.lines(layout, found):
        print(f'generate: catalog {line}', file=sys.stderr)
    errors = [problem for problem in found if problem.is_error]
    if errors:
        print(f'generate: nothing built; {len(errors)} catalog errors', file=sys.stderr)
        return 1
    try:
        with collector_paused():
            made = generate(layout, name)
            shipped = made.shipped(layout, name)
    except (GenerateError, overlay.OverlayError) as error:
        for line in str(error).splitlines():
            print(f'generate: {line}', file=sys.stderr)
        print(f'generate: nothing built', file=sys.stderr)
        return 1
    # The files the checks read beside the records: replaced with them, so
    # a failed or cut build leaves the last build's whole (`publish`).
    sides: dict[Path, str | None] = {strings_report(layout, name): strings_text(made.strings),
                                     shipped_json(layout, name): json.dumps(
                                         shipped, indent=2, ensure_ascii=False) + '\n',
                                     placed_json(layout, name): None, report: None}
    if draft:
        assert made.source is not None
        total = sum(1 for rec in made.source.records
                    if rec.get('type') not in ('Header', 'TES3'))
        sides[placed_json(layout, name)] = json.dumps(made.placed, indent=2,
                                                      ensure_ascii=False) + '\n'
        sides[report] = report_text(plugin, total, made.refused, made.problems)
    publish(made.records, built_json(layout, name), sides)
    leaves_to = layout.layer(name).leaves_to
    if leaves_to is not None:
        assert made.source is not None
        print(f'build: {len(made.source.pin.records) - len(made.source.records)} records left '
              f'to {leaves_to} (tools/mods/shadow.py)')
    print(f'build: {plugin} ({len(made.records) - 1} records, masters '
          + ', '.join(str(m[0]) for m in made.records[0]['masters']) + ')')
    if draft:
        print(f'build: draft, {len(made.refused)} refusals, {len(made.problems)} store '
              f'problems; see {report.relative_to(layout.root)}')
    return 0


@dataclass
class Pruned:
    """What `prune` deleted: the own fields, the records left owning
    nothing, the verdict rows, the redundant `split` and `unsplit` rows,
    and the notes of the records it changed that still own something, which
    a reader checks still fit; the `names` rows that repeated what
    gives their Spanish without them; and the English of the `cell-names`
    rows that repeated a donor layer's, and its format-reviewed rows that
    did."""
    fields: list[str] = field(default_factory=list)
    records: list[str] = field(default_factory=list)
    verdicts: list[str] = field(default_factory=list)
    kept_notes: list[str] = field(default_factory=list)
    splits: list[str] = field(default_factory=list)
    names: list[mod_names.Pruned] = field(default_factory=list)
    cells: list[str] = field(default_factory=list)
    reviews: list[str] = field(default_factory=list)


def prune(layout: Tree, layer: str) -> Pruned:
    """Delete what the build reports redundant (`Texts.redundant`), an
    entry of an inherited string or one that repeats a donor layer's: each
    own field and its `_english` entry, or own literal, a store
    record left owning nothing with its note, a topic record left with no
    lines, the layer's player-sex verdict rows of inherited lines, whose
    verdict is their donors' (tools/checks/player_sex_scan.py#mod_scan), and
    those that repeat a donor layer's
    (tools/checks/player_sex_scan.py#ModTables.repeated), and
    each `split` row on a line its donors split already and `unsplit` row on
    one its donors keep whole (`Generator.redundant_splits`). First, the
    layer's `names` rows that repeat what an ancestor's row or core gives
    (tools/mods/names.py#prune), which the build reads, and the `cell-names`
    rows a donor layer's repeat (tools/tree/cell_table.py#repeated); so do
    the format-reviewed rows a donor's repeat (`Texts.repeated_reviews`). The
    entries an `own-text` row keeps and a `full-slots` verdict, which a line
    kept whole needs of its own, are not redundant, so they stay. A second run finds nothing. A
    build that fails before it checks the store raises GenerateError."""
    from tools.checks import player_sex_review as review, player_sex_scan  # noqa: E402
    name = layout.layer(layer).id
    # What can fail to load loads first, so a refusal has pruned nothing.
    maps = Maps(layout, name)
    source, store = mod_source.load(layout, name), mod_store.read(layout, name)
    try:
        pruned = mod_names.prune(layout, name, lambda: maps.core_names)
    except mod_names.NamesError as error:
        raise GenerateError(str(error)) from error
    cells = cell_table.prune(layout, name)
    gen = Generator(layout, name, maps=maps, source=source, store=store)
    try:
        gen.run()
    except GenerateError:
        if not gen.texts.redundant and not gen.texts.repeated_reviews \
                and not gen.redundant_splits and not pruned and not cells:
            raise
    out = Pruned(names=pruned, cells=cells)
    out.reviews = [row.shown() for row in mod_store.drop_reviews(
        layout, name, set(gen.texts.repeated_reviews))]
    store = gen.texts.store
    by_key: dict[Key, Record] = {}
    for _path, topic, rec in store.records:
        if rec.get('type') != 'Dialogue':
            by_key[mod_store.store_key(rec, topic)] = rec
    changed: dict[int, Record] = {}
    for own in gen.texts.redundant:
        rec = by_key[own.key]
        mod_store.drop(rec, own)
        changed[id(rec)] = rec
        out.fields.append(f'{mod_store.show_key(own.key)} {own.field}')
    gone: set[int] = set()
    for rec in changed.values():
        if not rec.get(mod_store.ENGLISH) and not rec.get(mod_store.LITERALS):
            gone.add(id(rec))
            out.records.append(f'{rec.get("type")}:{rec.get("id")}')
        elif rec.get(mod_store.NOTE):
            out.kept_notes.append(f'{rec.get("type")}:{rec.get("id")}: {rec[mod_store.NOTE]}')
    # write_file drops a topic record left with no line, and a file left
    # with no record.
    for path in {path for path, _topic, rec in store.records if id(rec) in changed}:
        mod_store.write_file(path, [(topic, rec) for p, topic, rec in store.records
                                    if p == path and id(rec) not in gone])
    plugin = str(layout.layer(name).mod)
    lines = {(fold(item.where.topic), fold(item.where.id)) for item in gen.texts.strings
             if item.status == INHERITED and item.where.type == 'DialogueInfo'}
    table = str(layout.place(name, 'player-sex-reviewed'))
    tables = player_sex_scan.mod_tables(layout, name)
    found = tables.own
    repeated = {id(row) for row, _given in tables.repeated()}
    dropped = [row for row in found.rows if id(row) in repeated
               or row.plugin.lower() == plugin.lower()
               and (fold(row.topic), fold(row.id)) in lines and row.verdict != review.FULL_SLOTS]
    if dropped:
        out.verdicts = [f'{row.id} ({row.topic})' for row in dropped]
        gone_rows = {id(row) for row in dropped}
        review.write(table, [row for row in found.rows if id(row) not in gone_rows])
    if gen.redundant_splits:
        out.splits = [row.record for row in gen.redundant_splits]
        redundant = {(engine_fold(row.record), row.change) for row in gen.redundant_splits}
        path = layout.place(name, 'overrides')
        kept_rows = [line for line in path.read_text(encoding='utf-8').splitlines(keepends=True)
                     if (cells := line.split('\t') + [''])[1] not in (overrides.SPLIT,
                                                                     overrides.UNSPLIT)
                     or (engine_fold(cells[0]), cells[1]) not in redundant]
        path.write_text(''.join(kept_rows), encoding='utf-8')
    return out


def prune_main(layout: Tree, layer: str) -> int:
    try:
        done = prune(layout, layer)
    except (GenerateError, MapError, mod_store.StoreError, mod_source.SourceError) as error:
        for line in str(error).splitlines():
            print(f'prune: {line}', file=sys.stderr)
        print('prune: nothing pruned; the build fails before it checks the store',
              file=sys.stderr)
        return 1
    for note in done.kept_notes:
        print(f'prune: kept the note of {note}')
    for row in done.names:
        print(row.line())
    for cell in done.cells:
        print(f"prune: deleted the cell-names row of {cell!r}, a donor's")
    for shown in done.reviews:
        print(f"prune: deleted the format-reviewed row {shown}, a donor's")
    print(f'prune: {len(done.fields)} own strings inherited or a donor\'s, {len(done.records)} '
          f'records left owning nothing, {len(done.verdicts)} verdict rows of inherited lines or '
          f'a donor\'s, '
          f'{len(done.splits)} split or unsplit rows its donors make, '
          f'{len(done.names)} names rows that repeat what gives them')
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('command', choices=('build', 'prune'))
    parser.add_argument('--layer', required=True, help='the mod layer')
    args = parser.parse_args(argv)
    layout = tree()
    name = layout.layer(args.layer).id
    return prune_main(layout, name) if args.command == 'prune' else build(layout, name)


if __name__ == '__main__':
    sys.exit(main())
