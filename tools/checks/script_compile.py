"""A translated script or dialogue result compiles where its English does.

Plan/261104-2045/D3, I1. `danmw-inspect compile` (plan D1) says what
OpenMW's grammar makes of every script and result of a load order. For
each build a layer ships, this check compiles the English load order and
the Spanish one, and judges every Script and result the Spanish build's
own plugins win:

  core     the English masters; the masters, core's plugins and core's
           errata (plan/261111-1730/D2).
  errata   the masters, every English mod, core's plugins and errata, and
           every mod layer's plugin and errata in tree order, as the
           bundle loads them (tools/checks/inspector.py#with_erratas). Only
           the records the mod layers' erratas win; core's build judges
           core's. A set head's run judges its set's the same way, on core
           and that set alone. An errata copies a record's last
           definition on its chain, so one a mod's build defines is judged
           as that mod's record, against its English; any other as core's.
  a mod    the masters and the English mod; the masters, the English
           mod, the parent's plugins and the mod layer's built plugin, which
           loads on the English mod (tools/checks/inspector.py#with_mods).

Each judged record is traced to the English record it came from, never
by id alone (plan RI8). A core or errata line takes the record align
paired it with (tools/tree/align.py#SourceRow: the same id, a regenerated
one, or the line a sex copy or female twin copies) and a script its own
id, the engine's identity for a script. A mod's record takes the source
record whose build keys (tools/mods/generate.py#mapped_states) land on it,
so a split half, a renamed topic and a new id each reach their source;
a parent line the layer splits by speaker sex, and its Female copy, take
the masters' line they copy (tools/mods/generate.py#speaker_split_keys).
danmw-inspect names a record with its case folded by ASCII alone, as
the engine does (tools/tree/fold.py#engine_fold). A mod's provenance map
folds the same way, so "Ébano" and "ébano" are two records there, as in
the game. align's sources fold with `str.lower`, so a core record is
looked up by that fold, and two records only it joins are a problem,
never one judged as the other.

A record that compiles in its English must compile in the Spanish: a
refusal is a problem naming the record, the line and danmw's reason. Only
success is compared, not the kind of error. A record whose English is
refused (a mod's own irregularity, or GOTY's) is reported, not gated
(plan AR1). A Spanish record with no English source, or with two, is a
problem. A result whose English record is live and has no result text
compiles in the English; one whose English record is not live (absent or
deleted) is a problem.

Usage: python3 -m tools.checks.script_compile [--layer ID]
Prints one `script-compile: <build>: ...` line per problem and per
reported record, then `script-compile: N problems, R reported, J judged`.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
import os
from pathlib import Path
import sys
from typing import Any

# PROGRAM and InspectError are this check's names too (tests, the cache).
from tools.checks.inspector import (PROGRAM, InspectError, ascii_fold, content,  # noqa: F401
                                    english_order, errata_run, masters, mod_plugin, run,
                                    spanish_order, with_erratas)
from tools.layout import Tree, tree
from tools.tree.fold import engine_fold

# A script's key is ('script', id), a result's ('result', topic, info).
# danmw-inspect folds case by ASCII alone (`ascii_fold`), as the engine does
# (tools/tree/fold.py#engine_fold): its Key names one record. A `Look` is the
# same key folded by `fold`, the engine's fold too, so a topic id with an
# accented capital meets a mod's map entry; an Origin's `key` maps it into
# the fold of its provenance map.
Key = tuple[str, ...]
Look = tuple[str, ...]
@dataclass(frozen=True)
class Outcome:
    """One script's or result's compile outcome, as danmw-inspect prints it."""
    name: str              # `Script <id>` or `DialogueInfo <topic>/<id>`, as written
    look: Look             # its key as `fold` gives it
    plugin: str            # the path of the file whose record wins, as given
    refused: bool
    line: int | None
    text: str | None
    reason: str


@dataclass(frozen=True)
class Build:
    """One shipped build to judge: its Spanish load order, the plugins of
    it whose winning records are judged, and the layers a judged record's
    source may come from. With more than one (the errata), a record's is
    the last layer whose built plugin defines it, as the errata starts
    from a record's last definition in the set
    (tools/build/errata.py#errata), else the first."""
    name: str
    spanish: tuple[Path, ...]
    judged: frozenset[str]
    origins: tuple[str, ...]


def fold(value: object) -> str:
    """An id as the engine and the mod store fold it (TOOL-0640): `lower`
    would turn "Ébano" into "ébano" and miss a map keyed "Ébano"."""
    return engine_fold(str(value or ''))


def shown(look: Look) -> str:
    """A look as a record name, folded (`Outcome.name` keeps the case)."""
    return f'Script {look[1]}' if look[0] == 'script' else f'DialogueInfo {look[1]}/{look[2]}'


def builds(layout: Tree, layer: str, data: str | None = None) -> list[Build]:
    """The builds the layer's check judges. Cheap: the check cache asks for
    their load orders when the check starts and when it ends
    (tools/checks/cache.py#declared)."""
    if data is None:
        data = os.environ.get('MW_DATA', '')
    item = layout.layer(layer)
    if item.mod is not None:
        assert item.parent is not None
        plugin = mod_plugin(layout, item.id)
        out = [Build(item.id, spanish_order(layout, item.id, data),
                     frozenset({str(plugin)}), (item.id,))]
    else:
        english = masters(layout, item.id, data)
        own = content(layout, item.id)
        if item.parent is None:
            own += [layout.out(item.id) / name for name in layout.errata_files(item.id)]
        out = [Build(item.id, (*english, *own), frozenset(map(str, own)), (item.id,))]
    if errata_run(layout, item.id):
        # The root's run, or a set head's (plan/261126-1044/FU9).
        base = layout.translation(item.id)
        mods = [m.id for m in layout.errata_set(item.id)]
        erratas = {str(layout.out(name) / plugin) for name in mods
                   for plugin in layout.errata_files(name)}
        out.append(Build('errata', with_erratas(layout, item.id, data),
                         frozenset(erratas), (base, *mods)))
    return out


def load_orders(layout: Tree, layer: str, data: str | None = None) -> list[list[str]]:
    """Every load order the check hands danmw-inspect, in the order it
    runs them, each one once."""
    if data is None:
        data = os.environ.get('MW_DATA', '')
    out: list[list[str]] = []
    for build in builds(layout, layer, data):
        for order in (*(english_order(layout, o, data) for o in build.origins), build.spanish):
            paths = [str(p) for p in order]
            if paths not in out:
                out.append(paths)
    return out


def parse(items: list[dict[str, Any]]) -> dict[Key, Outcome]:
    """danmw-inspect's compile objects by Key; a Key printed twice is an
    error, never a silent overwrite."""
    out: dict[Key, Outcome] = {}
    for item in items:
        script = item['type'] == 'script'
        names = (item['id'],) if script else (item['topic'], item['info'])
        kind = 'script' if script else 'result'
        key: Key = (kind, *map(ascii_fold, names))
        name = f'Script {names[0]}' if script else f'DialogueInfo {names[0]}/{names[1]}'
        if key in out:
            raise InspectError(f'{PROGRAM} printed {name} twice')
        error = item.get('error') or {}
        out[key] = Outcome(name, (kind, *map(fold, names)), item['plugin'],
                           item['status'] == 'refused', error.get('line'), error.get('text'),
                           error.get('reason', ''))
    return out


def inspect(order: tuple[Path, ...]) -> dict[Key, Outcome]:
    """Each script's and result's outcome over the load order."""
    return parse(run('compile', order))


def by_look(outcomes: dict[Key, Outcome],
            key: Callable[[Look], Look] | None = None) -> dict[Look, Outcome | None]:
    """Outcomes by `key` of their Look (the Look itself by default); None
    where two records share one, which the provenance map cannot tell
    apart."""
    out: dict[Look, Outcome | None] = {}
    for found in outcomes.values():
        look = key(found.look) if key is not None else found.look
        out[look] = None if look in out else found
    return out


def defined(records: list[dict[str, Any]], out: dict[Look, str]) -> None:
    """Add each live Script and INFO of a plugin's records to `out`, by Look,
    with the text it compiles (a later record replaces an earlier one, a
    deleted one removes it)."""
    topic = ''
    for rec in records:
        kind = rec.get('type')
        deleted = 'DELETED' in str(rec.get('flags', ''))
        if kind == 'Dialogue':
            topic = fold(rec.get('id'))
            if deleted:
                for look in [k for k in out if k[0] == 'result' and k[1] == topic]:
                    del out[look]
            continue
        if kind == 'Script':
            look: Look = ('script', fold(rec.get('id')))
            text = str(rec.get('text') or '')
        elif kind == 'DialogueInfo' and topic:
            look = ('result', topic, fold(rec.get('id')))
            text = str(rec.get('script_text') or '')
        else:
            continue
        if deleted:
            out.pop(look, None)
        else:
            out[look] = text


def same_look(look: Look) -> Look:
    return look


def lowered(look: Look) -> Look:
    """A look as align keys its sources sidecar, each part by `str.lower`
    (tools/tree/align.py#align_layer); `id-case` holds such a join to the
    engine's (TOOL-0642)."""
    return tuple(part.lower() for part in look)


@dataclass
class Origin:
    """What one layer's records are judged against: its provenance map
    (built Look -> source Looks), its English load order's outcomes and
    the English records that order holds, each with its text, all keyed
    by `key` of a Look."""
    sources: dict[Look, set[Look]]
    english: dict[Look, Outcome | None]
    records: dict[Look, str]
    key: Callable[[Look], Look] = same_look


def core_origin(layout: Tree, layer: str, english: dict[Key, Outcome]) -> Origin:
    """A translation layer's: each line align paired
    (tools/tree/align.py#read_sources) and each English script by its id,
    the engine's identity for a script, over its masters' dumps."""
    from tools.tree import align
    from tools.tree.english import load as load_english
    sources: dict[Look, set[Look]] = defaultdict(set)
    for row in align.read_sources(align.sources_path(str(layout.aligned(layer)))):
        sources[lowered(('result', row['topic'], row['id']))].add(
            lowered(('result', row['en_topic'], row['en_id'])))
    found: dict[Look, str] = {}
    for master in layout.masters(layer):
        defined(load_english(layout.english(master)), found)
    records = {lowered(look): text for look, text in found.items()}
    for look in records:
        if look[0] == 'script':
            sources[look].add(look)
    return Origin(sources, by_look(english, lowered), records, lowered)


def mod_origin(layout: Tree, layer: str, english: dict[Key, Outcome]) -> Origin:
    """A mod layer's: each key the build emits live for a source Script or
    INFO (tools/mods/generate.py#mapped_states), the halves of a split
    included, over the masters' dumps and the English mod."""
    from tools.mods import generate, source as mod_source
    from tools.mods.renames import Maps
    from tools.tree.english import load as load_english
    maps = Maps(layout, layer, world=False)
    sources: dict[Look, set[Look]] = defaultdict(set)
    records = mod_source.load(layout, layer, world=False).records
    for rec, dial in generate.emitted_source(layout, layer, records):
        kind = rec.get('type')
        if kind == 'Script':
            sources[('script', fold(rec.get('id')))].add(('script', fold(rec.get('id'))))
        elif kind == 'DialogueInfo' and dial is not None:
            source: Look = ('result', fold(dial.get('id')), fold(rec.get('id')))
            for key, deleted in generate.mapped_states(maps, rec, dial):
                if not deleted:
                    sources[('result', key[1], key[2])].add(source)
    # A parent line the layer splits by speaker sex, and its Female copy,
    # come from the masters' line they copy (generate.speaker_split_keys).
    for key, row in generate.speaker_split_keys(maps):
        _kind, topic, rid = row.record.split(':', 2)
        sources[('result', key[1], key[2])].add(('result', fold(topic), fold(rid)))
    found: dict[Look, str] = {}
    for master in maps.masters:
        defined(load_english(layout.english(master)), found)
    defined(records, found)
    return Origin(sources, by_look(english), found)


def built_looks(layout: Tree, layer: str) -> set[Look]:
    """The live Scripts and INFOs a mod layer's last build wrote."""
    from tools.mods import generate
    from tools.mods.source import read_records
    path = generate.built_json(layout, layer)
    if not path.is_file():
        raise InspectError(f'{path.relative_to(layout.root)} is missing; build {layer} first')
    try:
        generate.current(layout, layer)
    except generate.StaleBuild as error:
        raise InspectError(str(error)) from error
    out: dict[Look, str] = {}
    defined(read_records(path, world=False), out)
    return set(out)


def judge(build: Build, spanish: dict[Key, Outcome], origin_of: Callable[[Look], Origin]
          ) -> tuple[list[str], list[str], int]:
    """(problems, reported, judged) for one build: each record the build's
    own plugins win, against its English source's outcome."""
    problems: list[str] = []
    reported: list[str] = []
    judged = [found for found in spanish.values() if found.plugin in build.judged]
    # Two records one origin's key joins (core's `lowered`: "Ébano" and
    # "ébano") cannot be told apart by its provenance map.
    keys = Counter((id(origin_of(f.look)), origin_of(f.look).key(f.look)) for f in judged)
    for found in judged:
        where = f'{build.name}: {found.name}'
        origin = origin_of(found.look)
        if keys[(id(origin), origin.key(found.look))] > 1:
            problems.append(f'{where}: another record differs from it only in case')
            continue
        names = sorted(origin.sources.get(origin.key(found.look), set()))
        if not names:
            problems.append(f'{where}: no English source')
            continue
        if len(names) > 1:
            problems.append(f'{where}: two English sources, ' + ', '.join(map(shown, names)))
            continue
        look = names[0]
        if look in origin.english and origin.english[look] is None:
            problems.append(f'{where}: its English {shown(look)} is two records that differ '
                            'only in case')
            continue
        before = origin.english.get(look)
        if before is None and (look not in origin.records or origin.records[look].strip()):
            # danmw-inspect leaves out only a result with no text.
            problems.append(f'{where}: its English {shown(look)} is no live record')
        elif before is not None and before.refused:
            reported.append(f'{where}: its English {before.name} is '
                            f'refused: line {before.line}: {before.reason}')
        elif found.refused:
            line = f'line {found.line}: {found.text}: ' if found.line is not None else ''
            problems.append(f'{where}: {line}{found.reason}')
    return problems, reported, len(judged)


def check(layout: Tree, layer: str) -> tuple[list[str], list[str], int]:
    """(problems, reported, judged) over every build of the layer."""
    data = os.environ.get('MW_DATA', '')
    problems: list[str] = []
    reported: list[str] = []
    judged = 0
    runs: dict[tuple[Path, ...], dict[Key, Outcome]] = {}
    origins: dict[str, Origin] = {}
    defines: dict[str, set[Look]] = {}

    def run(order: tuple[Path, ...]) -> dict[Key, Outcome]:
        if order not in runs:
            runs[order] = inspect(order)
        return runs[order]

    def origin(name: str) -> Origin:
        if name not in origins:
            english = run(english_order(layout, name, data))
            origins[name] = (mod_origin(layout, name, english)
                             if layout.layer(name).mod is not None
                             else core_origin(layout, name, english))
        return origins[name]

    for build in builds(layout, layer, data):
        spanish = run(build.spanish)

        def origin_of(look: Look, build: Build = build) -> Origin:
            for name in reversed(build.origins[1:]):
                if name not in defines:
                    defines[name] = built_looks(layout, name)
                if look in defines[name]:
                    return origin(name)
            return origin(build.origins[0])

        found = judge(build, spanish, origin_of)
        problems += found[0]
        reported += found[1]
        judged += found[2]
    return problems, reported, judged


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--layer', help='the layer (default: the root layer)')
    args = ap.parse_args(argv[1:])
    layout = tree()
    layer = layout.layer(args.layer).id
    try:
        problems, reported, judged = check(layout, layer)
    except InspectError as error:
        # No summary: the runner passes a draft's check that prints one.
        print(f'script-compile: {layer}: {error}', file=sys.stderr)
        return 2
    for line in problems:
        print(f'script-compile: {line}')
    for line in reported:
        print(f'script-compile: reported: {line}')
    print(f'script-compile: {len(problems)} problems, {len(reported)} reported, '
          f'{judged} judged')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
