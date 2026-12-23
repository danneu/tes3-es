"""Who hears each spoken line in each shipped build, against its one text.

Usage: python3 -m tools.checks.audience [--layer <id>]

One Spanish text (and one clip) serves every build we ship: the layer
alone, the layer with each mod layer (after the mod layers it loads
after), each of those with every layer's errata right after its plugins
(plan/261111-1730/D2, D3), and the bundle: every layer with its errata.
A mod layer or an errata can change a line's player-sex filters, so one
text reaches a male player in one build and a female player in another
(TOOL-0547). For every Topic, Greeting, Persuasion or Voice line a mod
layer or the errata defines, or whose speaker's sex an NPC record of one
sets otherwise (`Npcs.redefined`), this check finds its audience in each build
where it is live: male, female or either (`audience`: its PcSex filters,
and a SameSex filter with the speaker's sex,
tools/checks/player_sex_scan.py#fixed_player_sex). A finding is a line
two builds give one text but a different audience; a line a mod gives
its own text is compared only with the builds that give it that text.

Each build is the layer's plugins with each later plugin's records laid
over them by key (topic and id, case aside), as tools/build/errata.py
reads the set; a DELETED record is no line. Line order plays no part.

A finding that reads right to every player who hears it is a row of the
layer's `audience-keep` file (id, topic, spanish, note). The Spanish is
the exact text judged, so an edit to the line leaves the row excusing
nothing: the row is stale and fails (TOOL-0181), and the line returns to
be judged afresh.

It runs after the errata build (tools/checks/runner.py#after_of), which
runs after every mod build, and reads the plugins they wrote.

Output, one line per finding, then the summary the check runner reads:
    audience: <id>|<topic> "<text>": <build> male, <build> either, ...
    audience: N problems, S stale (K kept)
Exit 1 on a finding or a stale row.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
from typing import Any

from tools.build import errata as gen
from tools.checks.player_sex_scan import SPLIT_KINDS, fixed_player_sex
from tools.layout import tree
from tools.tree import align, keeps, markers
from tools.tree.fold import engine_fold
from tools.tree.split import safe_name

Record = dict[str, Any]
# A line's identity: its topic and id, lower case, as the engine matches them.
LineKey = tuple[str, str]
MALE, FEMALE = 0, 1
EVERYONE: frozenset[int] = frozenset({MALE, FEMALE})
# The record types of a mod's plugin the builds are made of.
READ_KINDS: frozenset[str] = frozenset({'Dialogue', 'DialogueInfo', 'Npc'})
KEEP_COLUMNS: tuple[str, ...] = ('id', 'topic', 'spanish', 'note')
COMPARE: dict[str, Callable[[float, float], bool]] = {
    'Equal': lambda a, b: a == b, 'NotEqual': lambda a, b: a != b,
    'Greater': lambda a, b: a > b, 'GreaterEqual': lambda a, b: a >= b,
    'Less': lambda a, b: a < b, 'LessEqual': lambda a, b: a <= b}


def shown(sexes: frozenset[int]) -> str:
    return {EVERYONE: 'either', frozenset({MALE}): 'male',
            frozenset({FEMALE}): 'female'}.get(sexes, 'nobody')


@dataclass(frozen=True)
class Npcs:
    """Every NPC id of a build and the female ones, lower case: the
    speaker's sex a SameSex filter needs."""
    every: frozenset[str]
    female: frozenset[str]

    def with_records(self, records: list[Record]) -> Npcs:
        """These NPCs with a plugin's NPC records laid over them."""
        every, female = set(self.every), set(self.female)
        for rec in records:
            if rec.get('type') == 'Npc':
                iid = engine_fold(str(rec.get('id') or ''))
                every.add(iid)
                female.discard(iid)
                if is_female(rec):
                    female.add(iid)
        return Npcs(frozenset(every), frozenset(female))

    def redefined(self, plugins: list[list[Record]]) -> set[str]:
        """The NPC ids whose sex an NPC record of `plugins` sets otherwise
        than these NPCs do, or that these NPCs lack: the only NPC facts
        `audience` reads, so the only speakers whose lines a plugin can
        flip without defining them."""
        out: set[str] = set()
        for records in plugins:
            for rec in records:
                if rec.get('type') == 'Npc':
                    iid = engine_fold(str(rec.get('id') or ''))
                    if iid not in self.every or (iid in self.female) != is_female(rec):
                        out.add(iid)
        return out


def is_female(npc: Record) -> bool:
    return 'FEMALE' in str(npc.get('npc_flags') or '')


def audience(rec: Record, npcs: Npcs) -> frozenset[int]:
    """The player sexes a line can fire for: those its PcSex filters pass,
    narrowed by a SameSex filter where the speaker's sex fixes it."""
    sexes = set(EVERYONE)
    for f in rec.get('filters') or []:
        value = f.get('value') or {}
        test = COMPARE.get(str(f.get('comparison')))
        data = value.get('data')
        if f.get('function') == align.PC_SEX and test is not None \
                and isinstance(data, (int, float)) and not isinstance(data, bool):
            sexes = {s for s in sexes if test(s, data)}
    fixed = fixed_player_sex(rec, npcs.female, npcs.every)
    if fixed is not None:
        sexes &= {fixed}
    return frozenset(sexes)


@dataclass
class Build:
    """One shipped build: its name, its lines by key (a DELETED one
    included), each topic's spelling, its NPCs and the plugins laid over
    the layer's (mod layer ids, then the errata's name), in order."""
    name: str
    lines: dict[LineKey, Record]
    topics: dict[str, str]
    npcs: Npcs
    chain: tuple[str, ...] = ()


def add_lines(records: list[Record], lines: dict[LineKey, Record],
              topics: dict[str, str], only: set[str] | None = None) -> None:
    """Lay a plugin's DialogueInfos over `lines`, each under the DIAL
    before it, a later one winning; with `only`, just those topics."""
    topic = ''
    for rec in records:
        kind = rec.get('type')
        if kind == 'Dialogue':
            topic = str(rec.get('id') or '')
            topics.setdefault(engine_fold(topic), topic)
        elif kind == 'DialogueInfo' and (only is None or engine_fold(topic) in only):
            lines[(engine_fold(topic), engine_fold(str(rec.get('id') or '')))] = rec


def overlay(name: str, base: Build, plugins: list[tuple[str, list[Record]]],
            only: set[str] | None = None) -> Build:
    """`base` with each named plugin's lines (with `only`, just those
    topics') and NPCs laid over it, in order."""
    lines, topics, npcs = dict(base.lines), dict(base.topics), base.npcs
    for _name, records in plugins:
        add_lines(records, lines, topics, only)
        npcs = npcs.with_records(records)
    return Build(name, lines, topics, npcs, tuple(n for n, _r in plugins))


@dataclass(frozen=True)
class Finding:
    """A line two builds give one text but a different audience."""
    iid: str
    topic: str
    text: str
    heard: tuple[tuple[str, str], ...]  # (build, audience), in build order

    def line(self) -> str:
        return (f'audience: {self.iid}|{self.topic} "{self.text}": '
                + ', '.join(f'{build} {who}' for build, who in self.heard))


def findings(builds: list[Build], keys: set[LineKey]) -> list[Finding]:
    """Each line of `keys` whose audience differs between two builds that
    give it the same text; a build where it is deleted, is no spoken
    line or fires for nobody does not count."""
    out: list[Finding] = []
    for key in sorted(keys):
        by_text: dict[str, list[tuple[str, frozenset[int], Record]]] = {}
        for build in builds:
            rec = build.lines.get(key)
            if rec is None or align.deleted(rec) \
                    or str((rec.get('data') or {}).get('dialogue_type') or '') not in SPLIT_KINDS:
                continue
            heard = audience(rec, build.npcs)
            if heard:
                # Grouped by the text as the game shows it, so a marker one
                # build adds is no edit (TOOL-0804).
                shown_text = markers.shown_as(str(rec.get('text') or ''),
                                              (rec.get('data') or {}).get('dialogue_type'))
                by_text.setdefault(shown_text, []).append(
                    (build.name, heard, rec))
        for text, seen in by_text.items():
            if len({heard for _b, heard, _r in seen}) > 1:
                topic = next((b.topics[key[0]] for b in builds if key[0] in b.topics), key[0])
                out.append(Finding(str(seen[0][2].get('id') or ''), topic, text,
                                   tuple((b, shown(h)) for b, h, _r in seen)))
    return out


def read_keep(path: str) -> keeps.Keeps:
    return keeps.read(path, KEEP_COLUMNS, pinned=('spanish',))


def judge(found: list[Finding], kept: keeps.Keeps) -> tuple[list[Finding], list[keeps.Row]]:
    """The findings no keep row excuses, and the rows that excuse none. A
    row excuses a finding only on its exact Spanish, a pinned column
    (tools/tree/keeps.py): a change of case is an edit too. The Spanish is
    text as the game shows it (`findings`), so a marker is no edit (TOOL-0804)."""
    used: set[keeps.Key] = set()
    left: list[Finding] = []
    for finding in found:
        key = kept.match(kept.key(finding.iid, finding.topic, finding.text))
        if key is None:
            left.append(finding)
        else:
            used.add(key)
    return left, kept.stale(used)


def dialogue_files(dirs: list[Path]) -> list[Path]:
    """The topic files of the layer's plugins, in load order."""
    return [path for directory in dirs for group in sorted(directory.iterdir())
            if group.is_dir() and group.name.endswith('_Dialogue')
            for path in sorted(group.glob('*.json'))]


def core_npcs(dirs: list[Path]) -> Npcs:
    """Every NPC of the layer's plugins."""
    people: list[Record] = []
    for directory in dirs:
        for path in sorted(directory.glob('*_Npc.json')):
            people += align.read_json(str(path))
    return Npcs(frozenset(), frozenset()).with_records(people)


def core_build(name: str, dirs: list[Path], topics: set[str], npcs: Npcs) -> Build:
    """The layer's plugins: the lines of `topics` (lower case), read only
    from the files whose label (tools/tree/split.py#safe_name) could hold
    one, and `npcs`, its NPCs."""
    labels = {safe_name(t).lower() for t in topics}
    lines: dict[LineKey, Record] = {}
    spelled: dict[str, str] = {}
    for path in dialogue_files(dirs):
        if path.stem.partition('_')[2].lower() in labels:
            add_lines(align.read_json(str(path)), lines, spelled, topics)
    return Build(name, lines, spelled, npcs)


def spoken_by(dirs: list[Path], speakers: set[str]) -> set[LineKey]:
    """The keys of the layer's lines whose speaker is one of `speakers`
    (lower case). Only the files whose text names one are parsed, which
    keeps the check from parsing the whole of the layer's dialogue."""
    out: set[LineKey] = set()
    if not speakers:
        return out
    # Each speaker as the plugin JSON spells it (tools/tree/split.py writes
    # raw UTF-8); the parse below settles what the text scan only suggests.
    named = re.compile('"speaker_id": (?:' + '|'.join(
        re.escape(json.dumps(s, ensure_ascii=False)) for s in sorted(speakers)) + ')',
        re.IGNORECASE)
    for path in dialogue_files(dirs):
        if named.search(path.read_text(encoding='utf-8')):
            topic = ''
            for rec in align.read_json(str(path)):
                if rec.get('type') == 'Dialogue':
                    topic = engine_fold(str(rec.get('id') or ''))
                elif rec.get('type') == 'DialogueInfo' \
                        and engine_fold(str(rec.get('speaker_id') or '')) in speakers:
                    out.add((topic, engine_fold(str(rec.get('id') or ''))))
    return out


def assemble(name: str, dirs: list[Path], mods: list[tuple[str, list[Record]]],
             chains: list[tuple[str, list[str]]], wanted: set[LineKey] | None = None,
             keyed: set[str] | None = None) -> tuple[list[Build], set[LineKey]]:
    """The builds `builds_of` names, from the layer's plugin `dirs` and the
    named plugins laid over them (each mod layer's and each errata's):
    the layer alone, then each `(build, chain of plugin names)`. The keys
    are the lines a plugin defines and those whose speaker a plugin's NPC
    record redefines (`Npcs.redefined`): an NPC that turns female flips
    the SameSex audience of lines no plugin touches. With `keyed`, only the
    plugins it names give keys."""
    npcs = core_npcs(dirs)
    if wanted is not None:
        keys = wanted
    else:
        keys = set()
        keying = [(n, r) for n, r in mods if keyed is None or n in keyed]
        for _n, records in keying:
            found: dict[LineKey, Record] = {}
            add_lines(records, found, {})
            keys |= set(found)
        keys |= spoken_by(dirs, npcs.redefined([r for _n, r in keying]))
    base = core_build(name, dirs, {t for t, _i in keys}, npcs)
    plugins = dict(mods)
    out = [base]
    for build, chain in chains:
        out.append(overlay(build, base, [(n, plugins[n]) for n in chain],
                           None if wanted is None else {t for t, _i in wanted}))
    return out, keys


def builds_of(layer: str, wanted: set[LineKey] | None = None, seen_from: str | None = None
              ) -> tuple[list[Build], set[LineKey]]:
    """Every shipped build of `layer`, the layer alone first, and the keys
    of the lines the check compares (`assemble`). With `wanted`, the
    layer's own plugins are read only for those lines, and the keys are
    `wanted`: the cheap path `Hearing` takes for a few lines. The mod
    layers are those of the layer's errata set (tools/layout.py#Tree.errata_set)
    or, with `seen_from`, those that mod layer may load with
    (tools/layout.py#Tree.installed); the bundle's build holds its set alone.
    For the head of a set outside the bundle's, the builds are its set's on
    the translation layer below it: each member with its mod ancestors,
    then each with every errata (plan/261126-1044/FU9)."""
    layout = tree()
    if layout.layer(layer).mod is not None:
        return set_builds(layer)
    root = layout.layer(layer).id
    mods = gen.mod_plugins(layer, seen_from, READ_KINDS)
    # Each layer's errata by its plugin's stem, which no mod layer's store
    # names, so a build that loads it says the same layer's text.
    erratas: dict[str, tuple[str, list[Record]]] = {}
    if layout.errata_plugin(layer) is not None:
        for name in [root] + [n for n, _r in mods]:
            path = gen.plugin_json(name)
            if path.is_file():
                erratas[name] = (path.stem, json.loads(path.read_text(encoding='utf-8')))
            elif name == root:
                raise gen.ErrataError(f'{path.relative_to(layout.root)} is missing: the '
                                      'errata build writes it')

    def fixed(chain: list[str]) -> list[str]:
        """The chain with each layer's errata right after its plugin."""
        out: list[str] = []
        for name in chain:
            out += [name] + ([erratas[name][0]] if name in erratas else [])
        return out

    # A bundle layer's build seen from a set that cannot load one it loads
    # after goes without that one, and the bundle's build, which no player of
    # that set has, is left out (tools/layout.py#Tree.left_out).
    view = seen_from or layout.root_id
    chains = [(name, [other.id for other in layout.loads_after(name, view)] + [name])
              for name, _r in mods]
    if root in erratas:
        # With the erratas (plan/261111-1730/D2, D3): core's, each mod
        # layer's, and the bundle's whole set; the builds above are the
        # same installs with the erratas dropped.
        core = [erratas[root][0]]
        chains = [(f'{root}+errata', core)] + chains + [
            (f'{name}+errata', core + fixed(chain)) for name, chain in chains]
        bundle = layout.bundle()
        if bundle is not None and not layout.left_out(view):
            chains.append((bundle, core + fixed([n for n, _r in mods
                                                 if layout.head(n) == root])))
    return assemble(root, layout.plugin_dirs(layer),
                    mods + list(erratas.values()), chains, wanted)


def set_builds(head: str) -> tuple[list[Build], set[LineKey]]:
    """The builds of the set `head` heads (tools/layout.py#Tree.errata_set)
    on its translation layer, and the keys of the lines they compare: the
    translation layer alone, each member on its mod ancestors (whose
    plugins it masters), then the same with every errata right after its
    plugins, core's first. The keys are the lines the set's plugins and
    erratas define or whose speaker they redefine: core's run judges the
    rest and never sees these (plan/261126-1044/FU9)."""
    layout = tree()
    root = layout.translation(head)
    mods = gen.mod_plugins(head, None, READ_KINDS)
    erratas: dict[str, tuple[str, list[Record]]] = {}
    if layout.errata_plugin(root) is not None:
        for name in [root] + [n for n, _r in mods]:
            path = gen.plugin_json(name)
            if path.is_file():
                erratas[name] = (path.stem, json.loads(path.read_text(encoding='utf-8')))
            elif name == root:
                raise gen.ErrataError(f'{path.relative_to(layout.root)} is missing: the '
                                      'errata build writes it')
    chains = [(name, [item.id for item in layout.ancestry(name) if item.mod is not None])
              for name, _r in mods]
    if root in erratas:
        core = [erratas[root][0]]
        chains = [(f'{root}+errata', core)] + chains + [
            (f'{name}+errata', core + [step for each in chain
                                       for step in [each] + ([erratas[each][0]]
                                                             if each in erratas else [])])
            for name, chain in chains]
    keyed = {name for name, _r in mods} | {erratas[name][0] for name, _r in mods
                                           if name in erratas}
    return assemble(root, layout.plugin_dirs(root), mods + list(erratas.values()), chains,
                    keyed=keyed)


def owned_lines(layer: str, seen_from: str | None = None) -> dict[str, set[LineKey]]:
    """Each mod layer of `builds_of`'s builds and the lines whose text its
    store owns (tools/mods/store.py): a build with that layer says its own
    text there, not the layer's."""
    from tools.mods import store  # the check itself never reads a store
    layout = tree()
    out: dict[str, set[LineKey]] = {}
    for item in layout.installed(seen_from) if seen_from else layout.below(layer):
        found = store.read(layout, item.id)
        out[item.id] = {(key[1], key[2]) for key, name in found.fields
                        if key[0] == 'DialogueInfo' and name == 'text'}
    return out


@dataclass(frozen=True)
class Heard:
    """One build's audience for one line: `sexes` is empty where the build
    does not say it, and `own` marks a build that says another layer's
    text than the viewed one (`hearing`)."""
    build: str
    sexes: frozenset[int]
    own: bool


def text_owner(chain: tuple[str, ...], key: LineKey, owned: dict[str, set[LineKey]]) -> str:
    """Whose Spanish a build with `chain` says for line `key`: the last
    mod layer in it whose store owns the line, or '' for the root layer's."""
    return next((name for name in reversed(chain) if key in owned.get(name, set())), '')


def hearing(builds: list[Build], key: LineKey, owned: dict[str, set[LineKey]],
            view: tuple[str, ...] = ()) -> list[Heard]:
    """Who hears line `key` in each build, seen from the layer whose build
    has the chain `view` (() the root layer), or nothing when that build's
    line is no spoken line. A build says the viewed layer's text when the
    same layer's Spanish wins in both (`text_owner`): a mod line that keeps
    core's Spanish is core's text in core's build too. Whose text a build
    says comes from the mod stores, never from the built text: a built
    plugin lags an edit made since, the very edit a writer is making."""
    viewer = next((b for b in builds if b.chain == view), None)
    rec = viewer.lines.get(key) if viewer is not None else None
    if rec is None or str((rec.get('data') or {}).get('dialogue_type') or '') not in SPLIT_KINDS:
        return []
    says = text_owner(view, key, owned)
    out: list[Heard] = []
    for build in builds:
        mine = build.lines.get(key)
        sexes = (frozenset() if mine is None or align.deleted(mine)
                 else audience(mine, build.npcs))
        out.append(Heard(build.name, sexes, text_owner(build.chain, key, owned) != says))
    return out


NEITHER = 'the builds differ: the Spanish must name neither sex'


def heard_line(heard: list[Heard], silent: bool = True) -> str:
    """One line for a writer: the builds that say the layer's text,
    grouped by audience, a plain warning where they differ, then the
    builds that say other text and, with `silent`, those that say nothing."""
    groups: dict[str, list[str]] = {}
    rest: list[str] = []
    for item in heard:
        if item.own:
            rest.append(f'{item.build}: its own text')
        elif not item.sexes:
            if silent:
                rest.append(f'{item.build}: silent')
        else:
            groups.setdefault(shown(item.sexes), []).append(item.build)
    parts = [f'{", ".join(names)}: {who}' for who, names in groups.items()]
    if len(groups) > 1:
        parts[-1] += f' -- {NEITHER}'
    return '; '.join(parts + rest)


class Hearing:
    """Who hears a few lines in every shipped build, read once: what
    tools/edit/ctx.py, tools/mods/ctx.py and a batch item show beside a
    line's filters. `layer` is the layer whose text the writer edits: a mod
    layer's lines are seen from its own build, among the builds of the
    translation layer below it, a draft's from all it places
    (tools/build/errata.py#mod_plugins). A build that cannot be read leaves
    every line's answer saying why."""

    def __init__(self, layer: str, keys: set[LineKey]) -> None:
        self.builds: list[Build] = []
        self.owned: dict[str, set[LineKey]] = {}
        self.error = ''
        self.view: tuple[str, ...] = ()
        try:
            layout = tree()
            seen_from: str | None = None
            if layout.layer(layer).mod is not None:
                seen_from = layout.layer(layer).id
                self.view = tuple(other.id for other in layout.loads_after(layer)) \
                    + (seen_from,)
                layer = [item for item in layout.ancestry(layer) if item.mod is None][-1].id
            # A layer outside the bundle's set is seen among the builds it may
            # load with (plan/261126-1044/D13).
            self.builds, _keys = builds_of(layer, keys, seen_from)
            self.owned = owned_lines(layer, seen_from)
        except (gen.ErrataError, ValueError) as error:
            self.error = str(error)

    def line(self, topic: str, iid: str) -> str | None:
        """The audience line of a line, or None for no spoken line."""
        if self.error:
            return f'unknown, a build cannot be read: {self.error}'
        found = hearing(self.builds, (engine_fold(topic), engine_fold(iid)), self.owned, self.view)
        # A build without the mod layer is silent on every line the mod adds.
        return heard_line(found, silent=not self.view) if found else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--layer', default='', help='the layer (default: the root layer)')
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id
    try:
        builds, keys = builds_of(layer)
        kept = read_keep(str(layout.place(layer, 'audience-keep')))
    except (gen.ErrataError, ValueError) as error:
        print(f'audience: {error}')
        print(f'audience: 1 problems, {keeps.summary(0, 0)}')
        return 1
    left, stale = judge(findings(builds, keys), kept)
    for finding in left:
        print(finding.line())
    for row in stale:
        print(row.stale_line('audience'))
    print(f'audience: {len(left)} problems, {keeps.summary(len(stale), len(kept))}')
    return 1 if left or stale else 0


if __name__ == '__main__':
    sys.exit(main())
