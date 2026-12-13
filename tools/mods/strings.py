"""A mod layer's visible strings by how they resolve, for translation and review.

The generator (tools/mods/generate.py#Texts) resolves every visible string
of the pinned source: our own Spanish (tools/mods/store.py), core's, core's
after a format review, or a refusal. This module runs it fresh and lists
the strings, so a list is never older than the store:

  list     the strings of chosen kinds (tools/mods/store.py#kind_of: name,
           description, book, literal, setting, rank, line, ...), record
           types and reasons, as a TSV that `batch extract` reads
           (`--layer <mod layer>`), or with --counts their counts. The kind
           `cell`, which lists alone, gives the interiors, named exteriors
           and regions the layer's English mod adds, reason `new` with no
           row of the layer's cell-names table, `own` with one and `kept`
           with a row of its cell-names-kept file
           (tools/mods/cells.py#listing); no generator runs.
           --topics-unnamed, which lists alone, gives the topics the
           English mod adds with no Spanish id in any topics.tsv of the
           chain, kind `topic`, reason `new`; --topic-order <tsv> keeps only
           those of the file's `topic_en` column, in its order
           (tools/mods/topic_ids.py#listing). With
           --journal or --topic (repeatable, ids as the English mod spells
           them, tools/mods/quests.py) only the records they take are
           listed, in a batch's order, and two more columns give each
           one's `group` and `block`, which `batch extract` cuts chunks
           by. With --unit (a unit of the plan, repeatable) or --part
           (quests or topics) the unit plan of tools/mods/units.py selects
           and places them instead. With --ids FILE (one id or Type:id a
           line) only the records it lists are kept, whatever else selects. The reasons are short names: new (no
           core partner), changed (the English words differ from core's), format (format-only,
           unreviewed), stale (a stale own string), unsplit (a line the
           layer keeps whole, tools/mods/overrides.py), voice (a line on a
           Spanish clip whose owners disagree), own, core, reviewed,
           voiced (a line on a Spanish clip that keeps the clip's text
           though the mod's English differs, plan D4: the layer's
           DEVIATIONS.md names them by this reason), inherited (a line
           that takes the Spanish of core's lines on its clip with its
           English, tools/mods/generate.py#clip_donors), and the refusals
           of such a line, partners (they disagree), audience (they fit no
           audience of it) and speaker-sex (one is split by speaker sex);
           an object name's shared Spanish (tools/mods/names.py): name-row
           (the layer's row), ancestor-name-row, unseen (a row of the
           layer or an ancestor that keeps a name no player sees in English,
           and the rest of its record's text with it),
           core-name (core's one rendering), and renderings (core's two,
           which need a row).
  review   the format-only strings no review has cleared, as JSON with
           core's English, the mod's English and core's Spanish: the input
           of the Opus review of plan D3. A cleared string becomes a row of
           the layer's format-reviewed keep file (record, field, english,
           note); one whose punctuation changes the meaning becomes own
           Spanish through a batch instead.
  units    the strings `list` selects, extracted as batch chunks for
           `just run prepare` (tools/runs/run_loop.py), chunks first..last
           (1-based) of the selection; prints the chunk paths last. A
           chunk holds at most --chunk items and stops at a size budget,
           or with --words at that many English words, an item over it a
           chunk alone (tools/mods/batch.py#packed), so the whole selection is
           extracted before the chunks are cut; a chunk's number holds
           only for one store state, so prepare each run fresh. A
           selection by journal or topic whose records need a topic with
           no Spanish id yet is refused (tools/mods/topic_ids.py#needed,
           TOOL-0719). A site's
           cells stay in one chunk (tools/mods/cells.py#sites). The
           names a `names` row decides count once per name and kind, as
           `batch extract` gives them one item (tools/mods/batch.py). By
           --unit or --part it refuses a fault of the partition and a unit
           that waits for a topic's Spanish id, and proves the chunks hold
           each selected string once (`extract_problems`).
  plan     the unit plan (tools/mods/units.py) and the partition of its
           strings, from the last build while its record holds: a TSV of
           each string's part, reason and place (default
           tmp/<layer>/unit-plan.tsv), the units that wait for topic ids
           beside it (`.waiting.tsv`), and counts. --check fails on a fault
           of the partition; --unit and --part print their units' counts,
           and with --finished fail when one still needs our Spanish: the
           proof `just run finish` asks of a run's units.

Usage:
    python3 -m tools.mods.strings list --layer ID [--kinds name,literal]
        [--types Npc,Script] [--reasons new,changed] [--journal ID ...]
        [--topic ID ...] [--unit ID ...] [--part quests|topics] [--ids FILE]
        [--topics-unnamed [--topic-order TSV]] [--out FILE] [--counts]
    python3 -m tools.mods.strings review --layer ID [--out FILE]
    python3 -m tools.mods.strings units --layer ID --prefix P --first N --last M
        [--chunk N] [--words N] [--kinds ...] [--types ...] [--reasons ...] [--journal ID ...] [--topic ID ...]
        [--unit ID ...] [--part quests|topics]
    python3 -m tools.mods.strings plan --layer ID [--check] [--finished] [--unit ID ...]
        [--part quests|topics] [--out FILE]
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
import json
import os
from pathlib import Path
import sys
from typing import Any

from tools.build import record as build_record
from tools.layout import Tree, tree
from tools.mods import (cells, generate, names as mod_names, overrides, quests,
                        source as mod_source, store as mod_store, units as mod_units)
from tools.mods.renames import MapError, Maps
from tools.tree import align
from tools.tree.fold import engine_fold

Row = dict[str, Any]

# The short name of each status, for selection and counts.
REASONS: dict[str, str] = {
    generate.NEW_STRING: 'new', generate.CHANGED_STRING: 'changed',
    generate.FORMAT_ONLY: 'format', generate.STALE_OWN: 'stale',
    generate.UNSPLIT_STRING: 'unsplit', generate.VOICE_OWNERS: 'voice',
    generate.OWN: 'own', generate.CORE: 'core', generate.REVIEWED: 'reviewed',
    generate.VOICED: 'voiced', generate.INHERITED: 'inherited',
    generate.CLIP_PARTNERS: 'partners', generate.CLIP_AUDIENCE: 'audience',
    generate.CLIP_SPEAKER_SEX: 'speaker-sex', mod_names.ROW: 'name-row',
    mod_names.ANCESTOR_ROW: 'ancestor-name-row', mod_names.CORE_NAME: 'core-name',
    mod_names.RENDERINGS: 'renderings', mod_names.UNSEEN_ROW: 'unseen',
    mod_names.UNSEEN_TEXT: 'unseen', cells.KEPT: cells.KEPT}
# The reasons a list selects by default: the strings that need our Spanish.
NEEDED: tuple[str, ...] = ('new', 'changed', 'stale', 'unsplit', 'voice', 'renderings')
COLUMNS: tuple[str, ...] = ('record', 'key', 'type', 'id', 'topic', 'field', 'kind', 'reason',
                            'english', 'core_en', 'core_es')
# The columns a list by journal or topic adds (tools/mods/quests.py#Pick).
PICK_COLUMNS: tuple[str, ...] = ('group', 'block')
CHUNK = 40
Picks = dict[str, quests.Pick]


@dataclass(frozen=True)
class Selection:
    kinds: frozenset[str]     # empty: every kind
    types: frozenset[str]     # empty: every type, lower case
    reasons: frozenset[str]
    # The journals and topics that select and order the records
    # (tools/mods/quests.py#picks); without any, every record.
    journals: tuple[str, ...] = ()
    topics: tuple[str, ...] = ()
    # The units and parts of the unit plan that select and order them
    # (tools/mods/units.py#Plan.picks), never with journals or topics.
    units: tuple[str, ...] = ()
    parts: tuple[str, ...] = ()
    # The records to keep, by engine_fold of `id` or `Type:id` (`read_ids`);
    # empty: every record.
    ids: frozenset[str] = frozenset()

    @property
    def planned(self) -> bool:
        return bool(self.units or self.parts)

    @property
    def picky(self) -> bool:
        return bool(self.journals or self.topics or self.planned)

    def keeps(self, item: generate.Resolved) -> bool:
        return ((not self.kinds or kind(item) in self.kinds)
                and (not self.types or item.where.type.lower() in self.types)
                and (not self.ids or engine_fold(item.where.id) in self.ids
                     or engine_fold(f'{item.where.type}:{item.where.id}') in self.ids)
                and REASONS.get(item.status, item.status) in self.reasons)


def kind(item: generate.Resolved) -> str:
    return mod_store.kind_of(item.where.type, item.field)


def generated(layout: Tree, layer: str, maps: Maps | None = None,
              source: mod_source.Source | None = None) -> generate.Generated:
    """The generator's run, fresh: the strings and the placed plugin. A
    caller that holds the pinned English source already passes it, so it
    is not read and checked against the pin again."""
    name = layout.layer(layer).id
    if layout.layer(name).mod is None:
        raise ValueError(f'layer {name} is no mod layer')
    try:
        return generate.Generator(layout, name, maps, source).run()
    except (MapError, mod_store.StoreError, mod_source.SourceError) as error:
        raise generate.GenerateError(str(error)) from error


@dataclass(frozen=True)
class Run:
    """One generator run and the maps it used, for a caller that lists the
    strings and extracts them."""
    maps: Maps
    made: generate.Generated


def fresh(layout: Tree, layer: str) -> Run:
    maps = Maps(layout, layout.layer(layer).id)
    return Run(maps, generated(layout, layer, maps))


def resolve(layout: Tree, layer: str) -> list[generate.Resolved]:
    """Every visible string, fresh from the generator."""
    return generated(layout, layer).strings


@dataclass(frozen=True)
class Current:
    """`current`'s answer. `rows` are the visible strings kept; `records`
    the mod's records they belong to, and those `held` names, by pin key;
    `held` the pin keys the caller asked after; `fresh` whether a fresh
    run gave them (no current build)."""
    rows: list[Row]
    records: dict[str, mod_source.Record]
    held: list[str]
    fresh: bool


def current(layout: Tree, layer: str, keep: Callable[[Row], bool],
            keys: Callable[[str], bool] = lambda _key: False) -> Current:
    """The visible strings `keep` takes, as `Resolved.row` gives them, and
    the mod's records they belong to, by pin key, with the pin keys `keys`
    takes and their records. They are the last build's while its record
    holds (tools/build/record.py#check): a fresh run on the same inputs
    gives the same rows, but reads the whole layer chain to do it.
    Otherwise they are a fresh run's, and one line on stderr says so:
    whoever waits on it can build once instead.

    A row's `record` is the mod's pin key, except a speaker-split copy's
    (tools/mods/generate.py#Generator.speaker_splits), which is the parent
    line's English key: no record of the mod stands behind it. Any other
    row outside the pin fails (`outside_pin`)."""
    name = layout.layer(layer).id
    splits = overrides.read(layout, name).speaker_splits()
    try:
        build_record.check(layout, name)
    except build_record.StaleBuild:
        first = '' if os.environ.get('MW_DATA') else 'set MW_DATA, then '
        print(f'strings: {name} has no current build, so this is a slow fresh run; '
              f'{first}run `just build {name}` once', file=sys.stderr, flush=True)
        made = generated(layout, name)
        assert made.source is not None
        found = [row for row in (item.row() for item in made.strings) if keep(row)]
        pin = set(made.source.pin.records)
        held = [key for key in made.source.pin.records if keys(key)]
        wanted = {row['record'] for row in found if not outside_pin(row, pin, splits, name)}
        wanted.update(held)
        records = {key: rec for key, rec in mod_source.keyed(made.source.records)
                   if key in wanted} if wanted else {}
        return Current(found, records, held, True)
    found = [row for row in generate.read_strings(layout, name) if keep(row)]
    pinned = mod_source.pin_of(layout, name).records
    held = [key for key in pinned if keys(key)]
    wanted = {row['record'] for row in found
              if not outside_pin(row, set(pinned), splits, name)}
    wanted.update(held)
    return Current(found, mod_source.load_records(layout, name, wanted) if wanted else {},
                   held, False)


def outside_pin(row: Row, pin: set[str], splits: list[overrides.Override], layer: str
                ) -> bool:
    """Whether a string row names no record of the mod: true for a
    speaker-split copy, whose `record` is the key of its `speaker-split`
    row, whose id is that line's copy id and whose `twin_of` is the line.
    Any other row outside the pin raises: the report and the pin disagree."""
    if row['record'] in pin:
        return False
    for split in splits:
        line = split.record.rpartition(':')[2]
        if (engine_fold(split.record) == engine_fold(row['record'])
                and engine_fold(str(row.get('twin_of') or '')) == engine_fold(line)
                and engine_fold(row['id']) == engine_fold(overrides.speaker_copy_id(line))):
            return True
    raise generate.GenerateError(
        f'string row {row["record"]} names no record of the mod and no speaker-split row: '
        f'the strings report and the pin disagree; run `just build {layer}`')


def picked(made: generate.Generated, selection: Selection,
           plan: mod_units.Plan | None = None) -> tuple[list[generate.Resolved], Picks]:
    """A run's strings the selection keeps, and the pick of each one's
    record when journals or topics select (none otherwise): then they come
    in the picks' order, a record's strings in the build's."""
    found = [item for item in made.strings if selection.keeps(item)]
    if not selection.picky:
        return found, {}
    assert made.source is not None
    if selection.planned:
        if selection.journals or selection.topics:
            raise ValueError('--unit and --part select by the unit plan, '
                             'not with --journal or --topic')
        plan = plan or mod_units.plan(made.source.records)
        picks = plan.picks(selection.units, selection.parts)
    else:
        picks = quests.picks(made.source.records, selection.journals, selection.topics)
    place = {key: number for number, key in enumerate(picks)}
    return sorted((item for item in found if item.where.record in place),
                  key=lambda item: place[item.where.record]), picks


def selected(layout: Tree, layer: str, selection: Selection) -> list[generate.Resolved]:
    return picked(generated(layout, layer), selection)[0]


def rows_of(items: list[generate.Resolved], picks: Picks | None = None) -> list[dict[str, str]]:
    """The list rows of the strings, with PICK_COLUMNS when there are picks."""
    rows: list[dict[str, str]] = []
    for item in items:
        row = item.row()
        pick = (picks or {}).get(item.where.record)
        rows.append({**{c: str(row[c]) for c in COLUMNS[:6]}, 'english': str(row['english']),
                     'core_en': str(row['core_en'] or ''), 'core_es': str(row['core_es'] or ''),
                     'kind': kind(item), 'reason': REASONS.get(item.status, item.status),
                     **({'group': pick.group, 'block': pick.block} if pick else {})})
    return rows


def tsv(items: list[generate.Resolved], picks: Picks | None = None) -> str:
    return tsv_of(rows_of(items, picks), PICK_COLUMNS if picks else ())


def tsv_of(rows: list[dict[str, str]], more: tuple[str, ...] = ()) -> str:
    """The list TSV of rows keyed by COLUMNS and the columns `more`."""
    columns = COLUMNS + more
    lines = ['# The visible strings of a mod layer (tools/mods/strings.py)',
             '# ' + '\t'.join(columns)]
    lines += ['\t'.join(align.esc(row[c]) for c in columns) for row in rows]
    return '\n'.join(lines) + '\n'


def cell_rows(layout: Tree, layer: str, selection: Selection) -> list[dict[str, str]] | None:
    """The layer's own cells as list rows when the selection's kinds are
    `cell` (tools/mods/cells.py#listing), else None: cells are no generated
    string, so they list alone."""
    if cells.KIND not in selection.kinds:
        return None
    if selection.kinds != {cells.KIND}:
        raise ValueError(f'the kind {cells.KIND} lists alone: a cell is a row of the '
                         'cell-names table, not a string')
    if selection.picky:
        raise ValueError(f'a journal or a topic selects strings, not the kind {cells.KIND}')
    return cells.listing(cells.load_chain(layout, layer), selection.reasons, selection.types)


def topic_rows(layout: Tree, layer: str, args: argparse.Namespace) -> list[dict[str, str]] | None:
    """The topics of the English mod with no Spanish id yet as list rows,
    with --topics-unnamed (tools/mods/topic_ids.py#listing), else None:
    a topic id is a row of topics.tsv, not a string, so they list alone."""
    from tools.mods import topic_ids
    order = getattr(args, 'topic_order', None)
    if not getattr(args, 'topics_unnamed', False):
        if order:
            raise ValueError('--topic-order orders --topics-unnamed')
        return None
    if args.kinds or args.types or args.reasons or any(
            getattr(args, name, None) for name in ('journal', 'topic', 'unit', 'part')):
        raise ValueError('--topics-unnamed lists alone: no kinds, types, reasons, journal, '
                         'topic, unit or part')
    return topic_ids.listing(layout, layer, order)


def unnamed_needed(layout: Tree, run: Run, picks: Picks) -> None:
    """Refuse a selection by journal or topic whose records need a topic
    with no Spanish id yet (tools/mods/topic_ids.py#needed, TOOL-0719)."""
    from tools.mods import topic_ids
    assert run.made.source is not None
    found = topic_ids.needed(layout, run.maps, run.made.source.records, picks)
    if found:
        raise ValueError(topic_ids.refusal(found))


def read_tsv(path: Path) -> list[dict[str, str]]:
    """The rows of a `list` TSV, unescaped; the header names the columns."""
    from tools.edit.batch import unesc
    rows: list[dict[str, str]] = []
    columns: list[str] | None = None
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('#'):
            named = [p.strip() for p in line.lstrip('#').split('\t')]
            if 'key' in named and 'field' in named and 'english' in named:
                columns = named
            continue
        if not line.strip():
            continue
        if columns is None:
            raise ValueError(f'{path}: no `# ' + '\t'.join(COLUMNS) + '` header')
        parts = line.split('\t')
        if len(parts) != len(columns):
            raise ValueError(f'{path}: a row needs {len(columns)} columns: {line[:80]}')
        rows.append({c: unesc(v) for c, v in zip(columns, parts)})
    return rows


def counts(items: list[generate.Resolved]) -> list[str]:
    """`kind<TAB>reason<TAB>strings` lines, flat records and scripts apart
    from dialogue."""
    found: Counter[tuple[str, str, str]] = Counter()
    for item in items:
        group = 'dialogue' if item.where.type in ('Dialogue', 'DialogueInfo') else 'flat+scripts'
        found[(group, kind(item), REASONS.get(item.status, item.status))] += 1
    return [f'{g}\t{k}\t{r}\t{n}' for (g, k, r), n in sorted(found.items())]


def review_items(items: list[generate.Resolved]) -> list[dict[str, Any]]:
    """The format-only strings no review cleared, with what a reviewer
    compares, and the row a cleared one takes in the keep file."""
    out: list[dict[str, Any]] = []
    for item in items:
        if item.status != generate.FORMAT_ONLY:
            continue
        key = mod_store.review_key(item.where.key, item.field, item.english)
        out.append({'record': item.where.record, 'key': mod_store.show_key(item.where.key),
                    'type': item.where.type, 'id': item.where.id, 'topic': item.where.topic,
                    'field': item.field, 'kind': kind(item), 'core_en': item.core_en,
                    'english': item.english, 'core_es': item.core_es,
                    'keep_row': '\t'.join((item.where.shown, item.field, key[2], ''))})
    return out


def selection_of(args: argparse.Namespace) -> Selection:
    def split(value: str | None) -> frozenset[str]:
        return frozenset(v.strip().lower() for v in (value or '').split(',') if v.strip())
    reasons = split(args.reasons) or frozenset(NEEDED)
    unknown = reasons - set(REASONS.values())
    if unknown:
        raise ValueError(f'unknown reasons {sorted(unknown)}; known: '
                         + ', '.join(REASONS.values()))
    return Selection(split(args.kinds), split(args.types), reasons,
                     tuple(getattr(args, 'journal', None) or ()),
                     tuple(getattr(args, 'topic', None) or ()),
                     tuple(getattr(args, 'unit', None) or ()),
                     tuple(getattr(args, 'part', None) or ()),
                     read_ids(args.ids) if getattr(args, 'ids', None) else frozenset())


def read_ids(path: Path | str) -> frozenset[str]:
    """The records of an id list: one `id` or `Type:id` a line, `#` lines
    comments, folded as the engine folds ids. An empty list is an error:
    it would select every record."""
    found = frozenset(engine_fold(line.strip()) for line in
                      Path(path).read_text(encoding='utf-8').splitlines()
                      if line.strip() and not line.startswith('#'))
    if not found:
        raise ValueError(f'{path}: no id')
    return found


def once_per_name(items: list[generate.Resolved]) -> list[generate.Resolved]:
    """The strings, a name the shared sources decide (`Resolved.shared`)
    by its first record alone: its item carries every record."""
    seen: set[mod_names.Key] = set()
    out: list[generate.Resolved] = []
    for item in items:
        if item.shared is not None:
            if item.shared in seen:
                continue
            seen.add(item.shared)
        out.append(item)
    return out


# --- the unit plan's partition (tools/mods/units.py#partition) --------------------------

PLAN_COLUMNS: tuple[str, ...] = ('record', 'field', 'english', 'part', 'reason', 'group',
                                 'block', 'how')


@dataclass(frozen=True)
class Planned:
    """The unit plan of a mod layer and the partition of its strings."""
    plan: mod_units.Plan
    partition: mod_units.Partition


def planned(layout: Tree, layer: str, run: Run | None = None) -> Planned:
    """The plan and partition of `run`, or of the last build while its
    record holds, else of a fresh run (`current` says so on stderr)."""
    name = layout.layer(layer).id
    if run is not None:
        assert run.made.source is not None
        records = run.made.source.records
        resolved = [(s.where.record, s.field, s.english, s.status) for s in run.made.strings]
        refused = {item.record: item.reason for item in run.made.refused}
        maps = run.maps
    else:
        try:
            build_record.check(layout, name)
        except build_record.StaleBuild:
            first = '' if os.environ.get('MW_DATA') else 'set MW_DATA, then '
            print(f'strings: {name} has no current build, so this is a slow fresh run; '
                  f'{first}run `just build {name}` once', file=sys.stderr, flush=True)
            return planned(layout, name, fresh(layout, name))
        records = mod_source.load(layout, name, world=False).records
        resolved = [(row['record'], row['field'], row['english'], row['status'])
                    for row in generate.read_strings(layout, name)]
        refused = generate.read_refused(layout, name)
        maps = Maps(layout, name, world=False)
    plan = mod_units.plan(records)
    return Planned(plan, mod_units.partition(plan, records, resolved, refused, REASONS,
                                             NEEDED, lambda topic: bool(maps.topics_of(topic))))


def plan_report(found: Planned) -> str:
    """The partition as a TSV, a string a row, in plan order."""
    places = found.plan.places
    order = {key: number for number, key in enumerate(places)}
    lines = ['# The unit plan and coverage partition of a mod layer (tools/mods/strings.py plan)',
             '# ' + '\t'.join(PLAN_COLUMNS)]
    for (record, field_name, english), (part, reason) in sorted(
            found.partition.parts.items(), key=lambda kv: order[kv[0][0]]):
        place = places[record]
        lines.append('\t'.join(align.esc(value) for value in (
            record, field_name, english, part, reason, place.group, place.block, place.how)))
    return '\n'.join(lines) + '\n'


def waiting(found: Planned, units: list[str]) -> list[str]:
    """Why the units cannot start: a fault of the partition, or a topic of
    theirs with no Spanish id yet (owner ruling: a unit starts once all its
    topics have ids)."""
    problems = list(found.partition.problems)
    for unit in units:
        lacking = found.partition.missing.get(unit)
        if lacking:
            problems.append(f'the unit {unit} waits for the Spanish ids of {len(lacking)} '
                            'topics: ' + ', '.join(lacking))
    return problems


def plan_summary(found: Planned) -> list[str]:
    """The partition's counts, and the units that wait for topic ids."""
    plan, part = found.plan, found.partition
    counts = Counter(part_ for part_, _reason in part.parts.values())
    lines = ['strings: ' + ', '.join(f'{counts[name]} {name}' for name in mod_units.PARTS)
             + f'; {len(part.problems)} problems']
    for name, units in ((mod_units.QUESTS, [u for u in plan.units() if u in plan.journals]),
                        (mod_units.TOPICS, [u for u in plan.units() if u not in plan.journals])):
        lacking = [u for u in units if u in part.missing]
        lines.append(f'{name}: {len(units)} units, {len(units) - len(lacking)} ready, '
                     f'{len(lacking)} wait for {len({t for u in lacking for t in part.missing[u]})} '
                     'topic ids')
    return lines


def plan_command(layout: Tree, args: argparse.Namespace) -> int:
    """`plan`: the report, the summary, and with --check the faults, with
    --finished the named units that still need Spanish."""
    found = planned(layout, args.layer)
    out = (args.out or layout.tmp(args.layer) / 'unit-plan.tsv').resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(plan_report(found), encoding='utf-8')
    waits = out.with_name(out.stem + '.waiting.tsv')
    waits.write_text('# unit\tpart\ttopics with no Spanish id\n' + ''.join(
        f'{unit}\t{mod_units.QUESTS if unit in found.plan.journals else mod_units.TOPICS}\t'
        + ', '.join(topics) + '\n' for unit, topics in found.partition.missing.items()),
        encoding='utf-8')
    for line in plan_summary(found):
        print(line)
    def shown(path: Path) -> Path:
        return path.relative_to(layout.root) if path.is_relative_to(layout.root) else path
    print(f'strings: wrote {shown(out)} and {shown(waits)}')
    failed = False
    if args.check:
        for problem in found.partition.problems[:40]:
            print(f'plan: {problem}', file=sys.stderr)
        failed = bool(found.partition.problems)
    if args.unit or args.part:
        units = list(dict.fromkeys(pick.group for pick in
                                   found.plan.picks(args.unit, args.part).values()))
        counts = found.partition.counts(found.plan, units)
        for unit in units:
            print(f'unit {unit}: ' + ', '.join(f'{counts[unit][name]} {name}'
                                                for name in mod_units.PARTS))
        if args.finished:
            left = [unit for unit in units if counts[unit][mod_units.PLANNED]]
            print(f'finished: {len(units) - len(left)} of {len(units)} units'
                  + (f'; still to translate: {", ".join(left)}' if left else ''))
            failed = failed or bool(left)
    elif args.finished:
        raise ValueError('--finished needs --unit or --part')
    return 1 if failed else 0


def units(layout: Tree, args: argparse.Namespace) -> int:
    """Extract chunks first..last of the selection as batches named
    `<prefix>`, and print their paths as tools/runs/make_units.sh does."""
    from tools.mods import batch as mod_batch
    selection = selection_of(args)
    listed = topic_rows(layout, args.layer, args)
    if listed is None:
        listed = cell_rows(layout, args.layer, selection)
    run: Run | None = None
    if listed is not None:
        text = tsv_of(listed)
    else:
        run = fresh(layout, args.layer)
        state = planned(layout, args.layer, run) if selection.planned else None
        found, picks = picked(run.made, selection, state.plan if state else None)
        if state is not None:
            problems = waiting(state, list(dict.fromkeys(p.group for p in picks.values())))
            if problems:
                raise ValueError('the selection cannot start:\n' + '\n'.join(problems[:40])
                                 + (f'\n... and {len(problems) - 40} more'
                                    if len(problems) > 40 else ''))
        elif picks:
            unnamed_needed(layout, run, picks)
        text = tsv(once_per_name(found), picks)
    report = layout.root / 'tmp' / 'batches' / f'{args.prefix}.strings.tsv'
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(text, encoding='utf-8')
    rows = read_tsv(report)
    # Where a chunk ends depends on its items' size, so every selected
    # string is extracted before chunks first..last are cut (plan/261126-1044/FU27).
    # A site's cells stay in one chunk (tools/mods/cells.py#sites).
    made = mod_batch.items_for(layout, args.layer, rows, run=run)
    together = cells.sites(made, args.chunk)
    pieces = mod_batch.cut(mod_batch.gathered(made, together), args.chunk, together,
                           getattr(args, 'words', None))
    if selection.planned:
        problems = extract_problems(rows, pieces)
        if problems:
            raise ValueError('the extract does not hold the selection once:\n'
                             + '\n'.join(problems[:40]))
    chosen = pieces[args.first - 1:args.last]
    out = layout.root / 'tmp' / 'batches' / f'{args.prefix}.json'
    for old in out.parent.glob(f'{args.prefix}.[0-9][0-9][0-9].json'):
        old.unlink()
        mod_batch.sidecar(old).unlink(missing_ok=True)
    chunks = mod_batch.write_batches(out, [item for piece in chosen for item in piece], chosen)
    print(f'strings: {len(rows)} selected in {len(pieces)} chunks, '
          f'{sum(map(len, chosen))} items in chunks {args.first}..{args.last} -> {out}')
    if not chunks:
        print('no chunks: nothing selected')
        return 0
    print(''.join(f'"{path.relative_to(layout.root)}",' for path in chunks))
    return 0


def extract_problems(rows: list[dict[str, str]], pieces: list[list[dict[str, Any]]]
                     ) -> list[str]:
    """How the chunks fail to hold each selected row exactly once, and
    nothing else: the extract proof of a selection by the unit plan."""
    wanted = Counter((row['record'], row['field'], row['english']) for row in rows)
    from tools.mods.batch import records_of
    held = Counter((record, str(item.get('field')), str(item['meta'].get('english')))
                   for piece in pieces for item in piece for record in records_of(item))
    return ([f'{r} {f} {e[:40]!r}: selected {wanted[(r, f, e)]} times, extracted '
             f'{held[(r, f, e)]}' for r, f, e in wanted if held[(r, f, e)] != 1 or wanted[(r, f, e)] != 1]
            + [f'{r} {f} {e[:40]!r}: extracted but not selected'
               for r, f, e in held if (r, f, e) not in wanted])


def add_picks(command: argparse.ArgumentParser) -> None:
    """The options `selection_of` reads the journals and topics from."""
    for name, what in (('journal', 'the lines, entries and scripts of this journal'),
                       ('topic', 'the lines of this topic')):
        command.add_argument(f'--{name}', action='append', default=[], metavar='ID',
                             help=f'a mod layer: {what}, by its English id; repeatable')
    command.add_argument('--unit', action='append', default=[], metavar='ID',
                         help='a mod layer: the strings of this unit of the unit plan '
                         '(tools/mods/units.py), a quest group by its first journal or a '
                         'topic; repeatable')
    command.add_argument('--part', action='append', default=[],
                         choices=(mod_units.QUESTS, mod_units.TOPICS),
                         help='a mod layer: every unit of this part of the unit plan')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('list', 'review', 'units', 'plan'):
        command = sub.add_parser(name)
        command.add_argument('--layer', required=True)
        if name == 'plan':
            command.add_argument('--unit', action='append', default=[], metavar='ID',
                                 help='print the counts of this unit; repeatable')
            command.add_argument('--part', action='append', default=[],
                                 choices=(mod_units.QUESTS, mod_units.TOPICS),
                                 help='print the counts of every unit of this part')
            command.add_argument('--check', action='store_true',
                                 help='fail on a string in no part or outside the mod')
            command.add_argument('--finished', action='store_true',
                                 help='fail when a unit --unit or --part names still has a '
                                 'string that needs our Spanish')
            command.add_argument('--out', type=Path, help='the report (default: '
                                 'tmp/<layer>/unit-plan.tsv)')
            continue
        if name != 'review':
            command.add_argument('--kinds', help='comma-separated kinds (default: all)')
            command.add_argument('--types', help='comma-separated record types (default: all)')
            command.add_argument('--reasons', help='comma-separated reasons (default: '
                                 + ','.join(NEEDED) + ')')
            add_picks(command)
            command.add_argument('--ids', metavar='FILE',
                                 help='only the records this file lists, one id or Type:id '
                                 'a line')
            command.add_argument('--topics-unnamed', action='store_true',
                                 help='a mod layer: the topics its English mod adds with no '
                                 'Spanish id yet, which list alone (tools/mods/topic_ids.py)')
            command.add_argument('--topic-order', metavar='TSV',
                                 help='with --topics-unnamed: only the topics of this file '
                                 '(its topic_en column), in its order')
        if name != 'units':
            command.add_argument('--out', type=Path, help='the file to write (default: stdout)')
        if name == 'list':
            command.add_argument('--counts', action='store_true', help='print counts only')
        if name == 'units':
            command.add_argument('--prefix', required=True)
            command.add_argument('--first', type=int, default=1)
            command.add_argument('--last', type=int, default=1)
            command.add_argument('--chunk', type=int, default=CHUNK,
                                 help=f'items per chunk at most (default: {CHUNK})')
            command.add_argument('--words', type=int,
                                 help='English words per chunk at most, in place of the '
                                 'byte budget; an item over it is a chunk alone '
                                 '(tools/mods/batch.py#packed)')
    args = parser.parse_args(argv)
    layout = tree()
    try:
        args.layer = layout.layer(args.layer).id
        if args.command == 'units':
            return units(layout, args)
        if args.command == 'plan':
            return plan_command(layout, args)
        listed = (topic_rows(layout, args.layer, args) if args.command == 'list' else None)
        if listed is None and args.command == 'list':
            listed = cell_rows(layout, args.layer, selection_of(args))
        if args.command == 'review':
            text = json.dumps(review_items(resolve(layout, args.layer)), indent=1,
                              ensure_ascii=False) + '\n'
        elif listed is not None:
            text = ('\n'.join(f'{k}\t{t}\t{r}\t{n}' for (k, t, r), n in sorted(Counter(
                (row['kind'], row['type'], row['reason']) for row in listed).items())) + '\n'
                    if args.counts else tsv_of(listed))
        else:
            selection = selection_of(args)
            made = generated(layout, args.layer)
            items, picks = picked(made, selection)
            text = '\n'.join(counts(items)) + '\n' if args.counts else tsv(items, picks)
            # An empty list then never looks like a broken one.
            print(f'strings: {len(items)} of {len(made.strings)} visible strings match '
                  f'(reasons: {",".join(sorted(selection.reasons))})', file=sys.stderr)
    except (ValueError, OSError) as error:
        print(f'strings: {error}', file=sys.stderr)
        return 1
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding='utf-8')
        print(f'strings: wrote {args.out}', file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
