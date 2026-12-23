"""Run the required checks of a layer and retain source-bound evidence.

Usage: python3 -m tools.checks.runner [--layer ID] [--out DIR | --status DIR |
       --ratchet [RECEIPT]] [--reuse]

`just check [layer]` runs it: the unit tests and every check, side by side
where one does not read another's output (`execute`), into a receipt that
records the tree it verified and the outside inputs it read. Every check
executes. With `--reuse` (`just check-quick`), a translation edit defers
integration checks (`deferred_checks`). A remaining check whose inputs are all
unchanged since a run where it executed and passed, or ended as a draft's
(`is_draft`), is not run again: its row names that run in `reused_from`
and takes its exit code (tools/checks/cache.py). The unit tests' passing
result is reused the same way under a declared key (`remember_units`,
TOOL-0790). That is what
a commit runs (`just precommit`); a release runs every check, and
`--ratchet` refuses a partial receipt or one with a reused row (TOOL-0440).
Every layer path comes from tools/layout.py: the commands, the receipt
basis, the receipts under the layer's tmp folder and the ratchet file.

In a git checkout the checks never read the live tree: `main` writes the
tree as the run begins into a borrowed snapshot (`snapshot`) and runs
there (`run_in_snapshot`), so an edit made during the run neither fails
it nor enters it (TOOL-0752). Only a tree that is no git checkout (a
test's fixture) is checked in place, where an edit fails the run.

The run's build jobs are the recorded rebuild of its mod layers
(`Rebuild`, plan/261104-2045/D6): a stale mod layer is built again and its
record sealed, a current one is not, and no check reads a build that
failed. So every check of a mod layer sees records built from the current
inputs.

Some of the counts a run records cannot be zero yet: the `variety` rows
that no longer excuse a hit, the `topics` heuristic warnings, the live
Spanish topics the pairing leaves unplaced and the `twins` same-speaker
drift groups. They are not gates, so nothing stopped them from rising. The
ratchet files (check, metric, value, note) of the layer and of each mod
layer of its set below it (`ratchet_files`) are the baseline for exactly
the metrics they list: a run above its value fails, and a run below
it fails too, with `lower it`, so the file always states the truth and an
improvement is a visible diff. `--ratchet` writes the last run's values back
into the files, keeping the notes.

Every count printed shows its change since HEAD's receipt, and under it
the findings that are new or fixed since then (tools/checks/since.py).
"""
import argparse
from collections.abc import Callable, Collection, Iterator
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
import contextlib
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
import fcntl
from functools import partial
import hashlib
import itertools
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, TypeAlias

from tools.build import companions, lock
from tools.checks import cache, since, trace, zygote
from tools.mods import source as mod_source
from tools.checks.sizes import over_caps
from tools.layout import (KEEP_DIR, LAYERS_DIR, MOD_SOURCES, OUT, PARTS, SNAPSHOTS, TMP,
                          Layer, Tree, shared_root, tree)
from tools.tree import keeps  # the one reader for the tree's TSV files, TOOL-0181

JsonObject: TypeAlias = dict[str, Any]


# Joins a mod layer's id and one of its checks in a check name
# (`expansion-delay:build`): the root's run holds every mod layer's set
# beside its own, under one receipt (plan D7).
SEP = ':'


def commands_for(layer: str) -> dict[str, list[str]]:
    """The check set of one layer, in run order: a translation layer's own
    set, then the set of each mod layer of its set below it
    (tools/layout.py#Tree.below, `mod_commands`), so core's run holds the
    bundle's set and no layer outside it (plan/261126-1044/D13); a mod
    layer's set runs first the `align` and `build` of the translation
    layer it builds on (tools/layout.py#Tree.translation), and each mod
    ancestor's source check, build and pack, all of which it reads
    (plan/261126-1044/D2), then the set of each mod layer below it."""
    layout = tree()
    item = layout.layer(layer)
    if item.mod is not None:
        out: dict[str, list[str]] = {}
        for each in [item, *layout.below(item.id)]:
            out.update({name: command for name, command in alone(layout, each).items()
                        if name not in out})
        return out
    out = layer_commands(item.id)
    for child in layout.below(item.id):
        out.update(mod_commands(child.id))
    out.update(below_jobs(layout, item.id, out))
    return out


def below_jobs(layout: Tree, layer: str, out: dict[str, list[str]]) -> dict[str, list[str]]:
    """A `LINKMAP_BELOW` job for each mod layer on translation layer
    `layer` whose own `linkmap` is not in `out`, its run's set: the games
    of a set outside the bundle's, which the layer's `linkmap` reads
    (tools/links/linkmap.py#needed_below). None when the run has no
    `linkmap` of the layer."""
    if LINKMAP not in out:
        return {}
    return {f'{item.id}{SEP}{LINKMAP_BELOW}':
            ['python3', '-m', 'tools.links.linkmap', 'below', '--layer', item.id]
            for item in layout.mods()
            if f'{item.id}{SEP}{LINKMAP}' not in out
            and layer in {a.id for a in layout.ancestry(item.id)}}


def alone(layout: Tree, item: Layer) -> dict[str, list[str]]:
    """One mod layer's set with the jobs of the layers it reads
    (`commands_for`)."""
    base = layer_commands(layout.translation(item.id))
    ancestors = {name: command for other in layout.ancestry(item.id)[:-1]
                 if other.mod is not None
                 for name, command in mod_commands(other.id).items()
                 if base_name(name) in CHAIN_JOBS}
    # A layer of a set outside the bundle's has its head's errata build,
    # whose files its `load-order` replays (plan/261126-1044/FU9).
    head = set_head(item.id)
    erratas = {name: command for name, command in mod_commands(head).items()
               if base_name(name) == ERRATA_BUILD} if head else {}
    # The layers its replays and its clash check read are built too, each
    # on its own mod ancestors (`installed_reads`, `after_of`); packed too
    # when that errata build writes their erratas, which master each
    # overlay at its packed size (tools/build/errata.py#errata_layers).
    jobs = CHAIN_JOBS if erratas else ('mod-source', 'build')
    earlier = {name: command for read in installed_reads(layout, item.id)
               for other in layout.ancestry(read) if other.mod is not None
               for name, command in mod_commands(other.id).items()
               if base_name(name) in jobs}
    # The layer it leaves records to: its build reads that English mod
    # (tools/mods/shadow.py), and nothing else of it.
    if item.leaves_to is not None:
        job = f'{item.leaves_to}{SEP}mod-source'
        earlier.setdefault(job, mod_commands(item.leaves_to)[job])
    return {'align': base['align'], 'build': base['build'], 'publication': base['publication'],
            **ancestors, **earlier,
            **erratas, **mod_commands(item.id)}


def installed_reads(layout: Tree, layer: str) -> list[str]:
    """The mod layers whose builds a mod layer's `load-order` and
    `layer-clash` read beside its own chain, in its installed order
    (tools/layout.py#Tree.installed): those before it, among them every
    layer it loads after, and the bundle's layers after its set, which
    never see it, so its run judges them (plan/261126-1044/D14). So a set
    head's reads hold both layers of each pair its install reverses
    (tools/checks/layer_clash.py#reversed_pairs)."""
    mods = [item.id for item in layout.installed(layer)]
    at = mods.index(layer) if layer in mods else len(mods)
    return mods[:at] + [other for other in mods[at + 1:]
                        if layout.head(other) != layout.head(layer)]


def mod_commands(layer: str) -> dict[str, list[str]]:
    """A mod layer's check set (plan D7), each name prefixed with the layer
    (`SEP`). `mod-source` checks the pinned English source and dumps it;
    the build generates the plugin from it and the parent; the rest read
    the records, the source and the parent's maps (tools/mods/); the pack
    makes the plugin file from the records and the parent's plugin build
    (tools/mods/pack.py) and its companion files, and `PACK_READERS` read
    them."""
    checks: dict[str, list[str]] = {
        'mod-source': ['python3', '-m', 'tools.checks.mod_source', '--layer', layer],
        'build': ['python3', '-m', 'tools.mods.generate', 'build', '--layer', layer],
        PACK: ['python3', '-m', 'tools.mods.pack', '--layer', layer],
        'mod-coverage': ['python3', '-m', 'tools.checks.mod_coverage', '--layer', layer],
        'esm-reverts': ['python3', '-m', 'tools.checks.check_esm_reverts', '--layer', layer,
                        '--json'],
        # The layer's own cell-names table keys only the cells and regions
        # its mod adds, and shows no name twice (tools/tree/cell_names.py#mod_lasting);
        # its cells show each name part as their chain does (tools/tree/cell_parts.py).
        'cell-names': ['python3', '-m', 'tools.tree.cell_names', 'check', '--layer', layer],
        'load-order': ['python3', '-m', 'tools.checks.load_order', '--layer', layer],
        # The plugin as it ships masters the parent's plugins and then the
        # English mod, so the engine refuses it without them or before them
        # (tools/checks/headers.py#mod_problems).
        'headers': ['python3', '-m', 'tools.checks.headers', '--layer', layer],
        'layer-clash': ['python3', '-m', 'tools.checks.layer_clash', '--layer', layer],
        # Every link of every spoken line of the Spanish game with the
        # plugin, the parent's lines included, is declared in the chain's
        # links.tsv files and matches the English game with the mod
        # (tools/links/linkmap.py#mod_check, plan/261126-1044/PO14); every
        # topic that English game makes learnable is still learnable in
        # the Spanish one (a new topic whose Spanish name no line carries
        # is `lost`, tools/links/linkmap.py#mod_game).
        'linkmap': ['python3', '-m', 'tools.links.linkmap', 'check', '--layer', layer],
        'linkmap-learnable': ['python3', '-m', 'tools.links.linkmap', 'learnable',
                              '--layer', layer],
        # The lines the parent splits by player or speaker sex, as the
        # engine holds them after the plugin loads (plan G6, I4): each pair
        # the parent's table names keeps its shape with the mod's filters
        # (tools/checks/player_sex.py#mod_pairs); no spoken line a woman
        # can say describes its speaker as a man, a parent line the mod
        # lets a woman reach included (tools/checks/speaker_sex.py#mod_findings); every
        # explicit link a twin keeps has a phrase-forms row
        # (tools/links/phrase_forms.py#mod_check).
        'player-sex': ['python3', '-m', 'tools.checks.player_sex', 'check', '--layer', layer],
        'speaker-sex': ['python3', '-m', 'tools.checks.speaker_sex', '--layer', layer],
        # A title before a name agrees with that NPC's sex, the NPCs of the
        # layer's own load order (tools/checks/named_sex.py); a gate at 0.
        'named-sex': ['python3', '-m', 'tools.checks.named_sex', '--layer', layer],
        'phrase-forms': ['python3', '-m', 'tools.links.phrase_forms', 'check', '--layer', layer],
        # No topic id the layer's last release shipped has left its
        # topics.tsv, since OpenMW drops it from old saves
        # (tools/links/topics.py#shipped_problems); the rest of `topics`
        # judges a translation layer's pairing only.
        'topics': ['python3', '-m', 'tools.links.topics', 'check', '--layer', layer],
        # Every spoken line the plugin writes has a current player-sex
        # verdict: the layer's own, or the parent's while the line keeps its
        # text (tools/checks/player_sex_scan.py#mod_scan); and identical
        # English said by one speaker reads the same once the plugin loads
        # (tools/checks/twin_drift.py#mod_main). A mod layer's counts gate
        # at 0 (`metrics`); its ratchet lifts no gate.
        'player-sex-scan': ['python3', '-m', 'tools.checks.player_sex_scan', '--layer', layer],
        'twins': ['python3', '-m', 'tools.checks.twin_drift', '--layer', layer],
        # Each Choice button the plugin writes ends as its English ends
        # (tools/checks/choice_period.py, DEC-0454).
        'choice-period': ['python3', '-m', 'tools.checks.choice_period', '--layer', layer],
        # Every voiced line the mod rewrites on the master's recording is
        # followed by the parent's `said` table or kept with a reason
        # (tools/checks/said.py, DEC-0538).
        'said': ['python3', '-m', 'tools.checks.said', '--layer', layer],
        # Every clip of the layer's own sits on a path it owns and says the
        # built text of the lines that play it (plan/261103-1304/I3,
        # tools/checks/voice_text.py).
        'voice-text': ['python3', '-m', 'tools.checks.voice_text', '--layer', layer],
        # The layer's own Spanish (tools/mods/store.py), as core's text is
        # checked (plan I5 of docs/plans/20261023-pfp-replacement-layer.md).
        # `lint` holds it to every ancestor's terms and the layer's own
        # (tools/terms/glossary.py#mod_rows, plan/261126-1044/D7).
        'lint': ['python3', '-m', 'tools.terms.glossary', 'check', '--layer', layer, '--json'],
        'spell': ['python3', '-m', 'tools.checks.spell_env', layer],
        'typography': ['python3', '-m', 'tools.checks.typography', '--layer', layer],
        'glyphs': ['python3', '-m', 'tools.checks.glyphs', '--layer', layer],
        'variety': ['just', 'variety', layer],
        'notes': ['python3', '-m', 'tools.checks.notes', '--layer', layer],
        # Every Script and result the plugin wins compiles where its source
        # record does in the English mod (tools/checks/script_compile.py).
        SCRIPT_COMPILE: ['python3', '-m', 'tools.checks.script_compile', '--layer', layer],
        # Our merged dialogue order is OpenMW's for every topic of the
        # build, by danmw-inspect (tools/checks/merge_order.py,
        # plan/261104-2045/D5), the errata's build too. It reads the built
        # plugins (`after_of`).
        MERGE_ORDER: ['python3', '-m', 'tools.checks.merge_order', '--layer', layer],
        # The link model links each spoken line of the build as OpenMW's
        # own matcher does (tools/checks/link_oracle.py).
        LINK_ORACLE: ['python3', '-m', 'tools.checks.link_oracle', '--layer', layer],
        # No id of the layer's own records differs from another of its own,
        # or of a layer it loads on, only in the case of a letter the
        # engine does not fold (tools/checks/id_case.py).
        ID_CASE: ['python3', '-m', 'tools.checks.id_case', '--layer', layer],
    }
    layout = tree()
    if layer in layout.layers and layout.layer(layer).mod is not None \
            and layout.head(layer) == layer and layout.errata_plugin(layout.root_id):
        # The head of a set outside the bundle's builds its set's erratas and
        # judges them, as core's run does the bundle's (plan/261126-1044/FU9);
        # its `script-compile` and `merge-order` judge their build too.
        checks.update({
            ERRATA_BUILD: ['python3', '-m', 'tools.build.errata', 'build', '--layer', layer],
            ERRATA_BASE: ['python3', '-m', 'tools.checks.errata_base', '--layer', layer],
            AUDIENCE: ['python3', '-m', 'tools.checks.audience', '--layer', layer],
        })
    return {f'{layer}{SEP}{name}': command for name, command in checks.items()}


def base_name(name: str) -> str:
    """A check's name without its mod layer's prefix."""
    return name.rpartition(SEP)[2]


def mod_parent(layout: Tree, layer: str) -> str | None:
    """A mod layer's parent when that is a mod layer too, whose products
    the layer's own read (plan/261126-1044/D2); None otherwise, and for a
    name that is no layer (a test's stand-in)."""
    if layer not in layout.layers:
        return None
    parent = layout.layer(layer).parent
    return parent if parent is not None and layout.layer(parent).mod is not None else None


def is_draft(layout: Tree, name: str) -> bool:
    """Whether a check belongs to a draft mod layer (tools/layout.py#Layer.draft),
    whose checks print their counts but gate nothing (plan D6 of
    docs/plans/20261023-pfp-replacement-layer.md). Its build and every check
    must still end and print its summary: a crash fails the run."""
    layer, sep, _base = name.rpartition(SEP)
    return bool(sep) and layer in layout.layers and layout.layer(layer).draft


# A draft layer's checks whose exit code is their only result.
EXIT_ONLY: frozenset[str] = frozenset({'align', 'build', 'pack'})


# The job that builds each layer's errata: after the mod builds, before
# the `errata` check (`after_of`).
ERRATA_BUILD = 'errata-build'
# The check of what that build wrote against each errata's chain, after it.
ERRATA_BASE = 'errata-base'
# The script gate reads core's built plugins and each layer's errata
# (tools/checks/script_compile.py), so it waits for the build and the
# errata build (`after_of`).
SCRIPT_COMPILE = 'script-compile'
# The merge-order check reads the built plugins and the erratas, so it waits
# for the build and the errata build.
MERGE_ORDER = 'merge-order'
# Who hears each line in each shipped build, which reads every build's
# plugins, so it waits for the errata build too (tools/checks/audience.py).
AUDIENCE = 'audience'
# The link model against OpenMW's own matcher, built from its source
# (tools/checks/link_oracle.py, plan/261113-1855/D4). It reads the English
# dumps and the built plugins, so it waits for `align` and the build.
LINK_ORACLE = 'link-oracle'
# The record ids against the two case folds (tools/checks/id_case.py). It
# reads only the layers' record files.
ID_CASE = 'id-case'
# A mod layer's job that packs its records into its plugin file
# (tools/mods/pack.py, plan/261105-0615/D1).
PACK = 'pack'
# The chain of the translation parent's plugin build and the packs of the
# mod layers on it (`Rebuild.jobs`); a deep layer's chains are named by
# their jobs, which hold SEP.
PLUGIN_CHAIN = 'plugin'
# The hyperlink manifest's check; each waits for those of the mod layers
# below its layer (`linkmaps_below`).
LINKMAP = 'linkmap'
# A translation layer's run's job that writes what one game below it makes
# of the rows (tools/links/linkmap.py#below_main), for each game whose own
# `linkmap` is outside the run (`below_jobs`): its layer's `linkmap` waits
# for them and reads their files, so it never computes those games one
# after another itself (TOOL-0836).
LINKMAP_BELOW = 'linkmap-below'
# The explicit-link table's check, which waits for every mod layer's
# source check (`after_of`).
PHRASE_FORMS = 'phrase-forms'
# A mod layer's jobs that make its two products, the steps of its
# recorded rebuild (`Rebuild`): a mod layer's set alone runs them for each
# mod ancestor too (`commands_for`).
CHAIN_JOBS: tuple[str, ...] = ('mod-source', 'build', PACK)
# The mod checks that read what a pack writes, not only the records: the
# plugin files through tools/checks/inspector.py#spanish_order, or the
# companion files through tools/checks/link_oracle.py#loads. Each loads
# its mod ancestors' products too, so it waits for the pack of every mod
# layer of its ancestry, its own included (`after_of`, TOOL-0728).
# tests/test_mod_layer.py pins the set against the modules' sources.
PACK_READERS: frozenset[str] = frozenset({SCRIPT_COMPILE, MERGE_ORDER, 'speaker-sex',
                                          LINK_ORACLE})


def after_of(name: str, active: dict[str, list[str]]) -> tuple[str, ...]:
    """The jobs a check waits for. A translation layer's check waits for
    `align` and the build unless it is in BESIDE_ALIGN, the build for
    `align` alone; the errata build waits for
    the layer's build and every mod layer's build and pack, and the
    `errata` check also for the errata build, and the errata base and
    audience checks for it alone; the script gate and `merge-order` for
    `align`, the build and the errata build, and `speaker-sex` and
    `link-oracle` for `align` and the build. A mod layer's `mod-source`
    waits for nothing; its build, which makes its records, for `align` and
    `mod-source` (which writes the dump); its pack for the parent's build (whose plugins' sizes the
    plugin's header lists) and its own build; every other check of it for
    `align`, the translation layer's build and its own build (which seals
    the records' record when the run rebuilds them, `Rebuild`), a check in
    PACK_READERS also for the pack
    of each mod layer of its ancestry, its `link-oracle` also for the
    parent's build, whose plugins it
    reads, and its `load-order` and `layer-clash` also for the builds of
    the mod layers before it in its installed order
    (tools/layout.py#Tree.installed) and of the bundle's layers after its
    set, whose records they read, its
    `load-order` also for the errata build. A `linkmap` waits for the
    `linkmap` of each mod layer below its layer (`linkmaps_below`); a mod
    layer's `linkmap` or `LINKMAP_BELOW` also for the source check and
    build of each layer its game with what it loads after holds
    (tools/layout.py#Tree.loaded_with); and a
    `phrase-forms` for every mod layer's source check. On a mod parent,
    the layer's source check and build also wait for the
    parent's build, whose records the build reads, and its pack for the
    parent's pack, whose plugin's size it writes; so the layer's own
    chain starts once its parent's chains have ended (`Rebuild`).
    Only the jobs of this run count."""
    layer, sep, base = name.rpartition(SEP)
    parent = mod_parent(tree(), layer) if sep else None
    # The errata build of this check's run: core's, or a set head's
    # (plan/261126-1044/FU9).
    head = set_head(layer) if sep else ''
    errata_build = f'{head}{SEP}{ERRATA_BUILD}' if head else ERRATA_BUILD
    if base == ERRATA_BUILD:
        # Core's build first, which clears its out folder's plugins, then
        # every mod build and pack of the run, whose records and plugins
        # it reads (DEC-0534).
        wanted: tuple[str, ...] = ('build', *(job for job in active if SEP in job
                                              and base_name(job) in ('build', PACK)))
    elif name == 'errata':
        wanted = ('align', ERRATA_BUILD)
    elif base in (ERRATA_BASE, AUDIENCE):
        wanted = (errata_build,)
    elif name in (SCRIPT_COMPILE, MERGE_ORDER):
        wanted = ('align', 'build', ERRATA_BUILD)
    elif name in ('speaker-sex', LINK_ORACLE):
        # Each reads the built plugins (tools/checks/speaker_sex.py,
        # tools/checks/link_oracle.py).
        wanted = ('align', 'build')
    elif not sep:
        # The build reads the English dumps `align` writes; any other check
        # may read what the build writes (the joined plugins that
        # tools/links/markup.py#translation_rows reads), so it waits for
        # both (TOOL-0837).
        wanted = () if name in BESIDE_ALIGN else ('align',) if name == 'build' \
            else ('align', 'build')
    elif base == 'mod-source':
        wanted = (f'{parent}{SEP}build',) if parent else ()
    elif base == 'build':
        layout = tree()
        leaves_to = layout.layer(layer).leaves_to if layer in layout.layers else None
        wanted = ('align', f'{layer}{SEP}mod-source',
                  *((f'{leaves_to}{SEP}mod-source',) if leaves_to else ()),
                  *((f'{parent}{SEP}build',) if parent else ()))
    elif base == PACK:
        wanted = ('build', f'{layer}{SEP}build', *((f'{parent}{SEP}{PACK}',) if parent else ()))
    else:
        # The translation layer's build too: a mod's game loads its joined
        # plugins (tools/links/markup.py#translation_rows), which it
        # rewrites (TOOL-0837).
        wanted = ('align', 'build', f'{layer}{SEP}build')
        if base in PACK_READERS:
            layout = tree()
            mods = ([item.id for item in layout.ancestry(layer) if item.mod is not None]
                    if layer in layout.layers else [layer])
            wanted += tuple(f'{each}{SEP}{PACK}' for each in mods)
        if base == LINK_ORACLE:
            wanted += ('build',)
        if base == 'voice-text':
            # It reads the English voice cache of its parent's dumps, which
            # core's `box-says` writes when it is stale
            # (tools/voice/lines.py#english_played, TOOL-0838). Without
            # that writer in the run, each sibling's `voice-text` writes the
            # cache when stale, so it waits for those before it (TOOL-0853).
            layout = tree()
            above = layout.layer(layer).parent if layer in layout.layers else None
            if 'box-says' in active and above == layout.translation(layer):
                wanted += ('box-says',)
            else:
                for job in active:
                    if job == name:
                        break
                    other, sep, other_base = job.rpartition(SEP)
                    if (sep and other_base == 'voice-text' and other in layout.layers
                            and layout.layer(other).parent == above):
                        wanted += (job,)
        if base in (SCRIPT_COMPILE, MERGE_ORDER) and set_head(layer) == layer:
            # A set head's judges its set's erratas' build too.
            wanted += (errata_build,)
        if base in ('load-order', 'layer-clash'):
            layout = tree()
            others = installed_reads(layout, layer) if layer in layout.layers else []
            wanted += tuple(f'{other}{SEP}build' for other in others)
            if base == 'load-order':
                # It replays the erratas in their places
                # (tools/checks/load_order.py#errata_replays).
                wanted += (errata_build,)
    if base == LINKMAP:
        wanted += linkmaps_below(layer, active)
    if base in (LINKMAP, LINKMAP_BELOW):
        layout = tree()
        if sep and layer in layout.layers and layout.layer(layer).mod is not None:
            # Its game with what it loads after reads those layers' dumps
            # and builds (tools/links/linkmap.py#with_orders).
            own = {item.id for item in layout.ancestry(layer)}
            wanted += tuple(f'{item.id}{SEP}{job}' for item in layout.loaded_with(layer)
                            if item.id not in own for job in ('mod-source', 'build'))
    if base == PHRASE_FORMS:
        # It reads the `.mrk` rows of each layer of a supported order, a mod
        # layer's from its English dump (tools/links/phrase_forms.py#defined_topics).
        wanted += tuple(job for job in active if base_name(job) == 'mod-source')
    return tuple(dict.fromkeys(job for job in wanted if job in active and job != name))


def linkmaps_below(layer: str, active: dict[str, list[str]]) -> tuple[str, ...]:
    """The `linkmap` and `LINKMAP_BELOW` jobs of this run of the mod layers
    below `layer` (every mod layer, for '', the run's translation layer):
    each writes what its
    game makes of the rows above it, which the layer's own `linkmap` reads
    (tools/links/linkmap.py#needed_below)."""
    layout = tree()
    found: list[str] = []
    for job in active:
        child, sep, base = job.rpartition(SEP)
        if base not in (LINKMAP, LINKMAP_BELOW) or not sep or child == layer \
                or child not in layout.layers:
            continue
        if not layer or layer in {item.id for item in layout.ancestry(child)}:
            found.append(job)
    return tuple(found)


def order_only(name: str, after: str) -> bool:
    """Whether job `name` waits for `after` only to run after it, and runs
    though it failed: a `linkmap` waits for those below it
    (`linkmaps_below`), whose findings say nothing of its own, and
    computes a game itself when its file cannot vouch."""
    return base_name(name) == LINKMAP and base_name(after) in (LINKMAP, LINKMAP_BELOW)


def set_head(layer: str) -> str:
    """The head of a mod layer's set outside the bundle's, whose run builds
    its erratas (tools/layout.py#Tree.errata_set), or '' for any other
    layer and for a name that is no layer (a test's stand-in)."""
    layout = tree()
    if layer not in layout.layers:
        return ''
    top = layout.head(layer)
    return '' if top == layout.root_id else top


def layer_commands(layer: str) -> dict[str, list[str]]:
    """A translation layer's own check set, in run order."""
    return {
        # Alignment is shared by every table-backed checker. Keep it in the
        # receipt as an ordinary check, then call dependency-free leaf recipes;
        # the public `just lint`, `just links`, etc. still align themselves for
        # standalone use. Alignment is not cached by timestamps: its basis
        # includes inputs outside the plugins, and a stale table would weaken
        # the standalone checks. `just lint` keeps its checks as the aggregate
        # a person runs.
        'align': ['just', 'align', layer],
        'lint': ['just', '_lint', layer, '--json'],
        # The cell-names table keys every row on a master's spelling of a
        # cell, region or default name, and holds values the engine can
        # show and no two alike (tools/tree/cell_names.py), and each name
        # part shows one Spanish part (tools/tree/cell_parts.py). It reads
        # the English dumps.
        'cell-names': ['python3', '-m', 'tools.tree.cell_names', 'check', '--layer', layer],
        'typecheck': ['just', '_typecheck', layer],
        'build': ['just', 'build', layer],
        # Each Spanish plugin masters the Spanish plugins loaded before it,
        # so the engine refuses a wrong order (tools/checks/headers.py).
        'headers': ['python3', '-m', 'tools.checks.headers', '--layer', layer],
        # No two record ids differ only in the case of a letter the engine
        # does not fold, so a tool that joins two records' ids by
        # `str.lower` answers as the engine does (tools/checks/id_case.py).
        ID_CASE: ['python3', '-m', 'tools.checks.id_case', '--layer', layer],
        # No script line is longer than the Construction Set compiles
        # (tools/checks/script_lines.py).
        'script-lines': ['python3', '-m', 'tools.checks.script_lines', '--layer', layer],
        # Every Script and result core's build and the erratas win compiles
        # where its English does, under OpenMW's grammar through
        # danmw-inspect (tools/checks/script_compile.py, plan/261104-2045/D3).
        # It reads the built plugins and align's sources, so it waits for
        # them (`after_of`).
        SCRIPT_COMPILE: ['python3', '-m', 'tools.checks.script_compile', '--layer', layer],
        # Our merged dialogue order is OpenMW's once the plugin loads
        # (tools/checks/merge_order.py).
        MERGE_ORDER: ['python3', '-m', 'tools.checks.merge_order', '--layer', layer],
        # `tools/tree/protect.py`, the copy of OpenMW's topic matcher every
        # link check asks, links each spoken line as the engine's own
        # matcher does, built from `references/openmw`
        # (tools/checks/link_oracle.py, plan/261113-1855).
        LINK_ORACLE: ['python3', '-m', 'tools.checks.link_oracle', '--layer', layer],
        # Fails unless the current shell's hunspell and DICPATH are the
        # flake dev shell's (tools/checks/spell_env.py).
        'spell': ['python3', '-m', 'tools.checks.spell_env', layer],
        'variety': ['just', 'variety', layer],
        # Every character the default font draws is in the shipped font's
        # cmap and .omwfont Codes (tools/checks/glyphs.py, TOOL-0374).
        'glyphs': ['python3', '-m', 'tools.checks.glyphs', '--layer', layer],
        # The scroll-map table: every label names a place, is large enough
        # and stays on its original map, every map has its texture and a
        # book tag that fits its box (tools/build/bookart.py#problems,
        # TOOL-0517, TOOL-0540). It reads every
        # layer's books, so a mod layer needs no run of its own.
        'bookart': ['python3', '-m', 'tools.build.bookart', '--check', '--layer', layer],
        # The written form of the text: marks, spaces, quotes, capitals the
        # logs lower, numbers, and the placeholders and book tags the
        # English has (tools/checks/typography.py#RULES lists them all);
        # exceptions in the layer's typography-keep file. Reads the aligned
        # table `align` wrote.
        'typography': ['python3', '-m', 'tools.checks.typography', '--layer', layer],
        # The engine UI strings against OpenMW's pinned English l10n: key
        # parity and order, YAML, ICU placeholders (tools/checks/
        # l10n_check.py). Errors gate; warnings are recorded.
        'l10n': ['python3', '-m', 'tools.checks.l10n_check', '--layer', layer],
        # The declared hyperlink manifest (docs: docs/links.md, TOOL-0301):
        # every link of every spoken line declared, and every topic the
        # English makes learnable still learnable in Spanish. It is the link
        # gate: `topic-graph` is no longer run here, because
        # every missing or stray link it reports is also a linkmap problem
        # (tests/test_linkmap.py#TopicGraphSubsumedTest). `just topic-graph`
        # stays as a diagnostic; keeping it in the run as an ungated, recorded
        # check was rejected: it costs a full keyword walk, and nothing acts
        # on its report.
        'linkmap': ['python3', '-m', 'tools.links.linkmap', 'check', '--layer', layer],
        'linkmap-learnable': ['python3', '-m', 'tools.links.linkmap', 'learnable',
                              '--layer', layer],
        'topics': ['just', '_topics', layer],
        'coverage': ['just', '_coverage', layer],
        'esm-reverts': ['just', '_esm-reverts', layer, '--json'],
        'dupes': ['just', '_dupes', layer],
        # One speaker saying one English line two ways (tools/checks/twin_drift.py);
        # ratcheted at 0, deliberate groups in the layer's twins keep file.
        'twins': ['python3', '-m', 'tools.checks.twin_drift', '--layer', layer],
        # Each Choice button ends as its English ends (tools/checks/choice_period.py,
        # DEC-0454); a gate at 0. Reads the aligned table.
        'choice-period': ['python3', '-m', 'tools.checks.choice_period', '--layer', layer],
        # Each `said` row names a live line and says other English than its
        # master (tools/checks/said.py, DEC-0538). Reads the aligned table.
        'said': ['python3', '-m', 'tools.checks.said', '--layer', layer],
        # Every line split by player sex has its twin in place, with the
        # right filters, and neither half changed since the pair was
        # accepted (tools/checks/player_sex.py, DEC-0388).
        'player-sex': ['python3', '-m', 'tools.checks.player_sex', 'check', '--layer', layer],
        # The lines still to split by player sex (tools/checks/player_sex_scan.py,
        # TOOL-0424); the count is ratcheted, so it may only fall. It fails
        # on any spoken line no current verdict covers (`metrics`).
        'player-sex-scan': ['python3', '-m', 'tools.checks.player_sex_scan', '--layer', layer],
        # The spoken lines a woman can say that describe their speaker as a
        # man (tools/checks/speaker_sex.py, DEC-0274); the count is
        # ratcheted, a stale row of the layer's speaker-sex keep file fails.
        'speaker-sex': ['python3', '-m', 'tools.checks.speaker_sex', '--layer', layer],
        # A title before a name agrees with that NPC's sex ("la monja
        # An-Deesei"; tools/checks/named_sex.py); a gate at 0, exceptions in
        # the layer's named-sex keep file. Reads the aligned table.
        'named-sex': ['python3', '-m', 'tools.checks.named_sex', '--layer', layer],
        # Every voiced line says the text of the Spanish clip it owns; a
        # female twin on its male line's path owns none (DEC-0415), and
        # twins of one recording read the same (tools/checks/voice_text.py);
        # exceptions in the layer's voice-text-keep file.
        'voice-text': ['python3', '-m', 'tools.checks.voice_text', '--layer', layer],
        # The pronunciation table is well formed and every row names a word
        # some voiced line says (tools/checks/voice_pronunciations.py).
        'voice-pronunciations': ['python3', '-m', 'tools.checks.voice_pronunciations',
                                 '--layer', layer],
        # Every row of the voice-unscripted table names a clip of the English
        # VO tree that no record or Say line plays, once, with its texts and
        # their sources (tools/checks/unscripted.py, TOOL-0598).
        'unscripted': ['python3', '-m', 'tools.checks.unscripted', '--layer', layer],
        # Every row of the voice-box-says table names a Say that follows a
        # MessageBox in the English and the Spanish script, which its clip
        # speaks (tools/checks/box_says.py). Reads the English dumps.
        'box-says': ['python3', '-m', 'tools.checks.box_says', '--layer', layer],
        # Every line of core's video table names a video under MW_DATA, once,
        # in start order, with its texts and a voice; a video with promoted
        # lines has its music stem (tools/checks/videos.py, plan/261107-1250/PO1).
        'videos': ['python3', '-m', 'tools.checks.videos', '--layer', layer],
        # Every group default, borrow and `voice-tones` row names a character
        # with a voice (tools/checks/characters.py, plan/261109-1221/PO6).
        'characters': ['python3', '-m', 'tools.checks.characters', '--layer', layer],
        # Every `@form#` explicit link sits in a spoken line or a journal
        # entry, opens a live topic and opens it in every supported load
        # order; no row goes unused (tools/links/phrase_forms.py).
        'phrase-forms': ['python3', '-m', 'tools.links.phrase_forms', 'check', '--layer', layer],
        # Each layer's errata: each row judged on its record's last
        # definition on that layer's chain (tools/build/errata.py#erratas,
        # DEC-0534). It reads the overlays the mod builds wrote, so it
        # waits for them (`after_of`).
        ERRATA_BUILD: ['python3', '-m', 'tools.build.errata', 'build',
                            '--layer', layer],
        # Every row of the errata log holds the English
        # master's value and core's, and the generated plugin differs from
        # core only in the logged fields (tools/checks/errata.py,
        # DEC-0431). Reads the English dumps `align` writes.
        'errata': ['python3', '-m', 'tools.checks.errata', '--layer', layer],
        # Each record that build wrote differs from its last definition on
        # its errata's chain only in its applied rows' fields, and each DIAL
        # equals its last definition (tools/checks/errata_base.py, DEC-0534).
        ERRATA_BASE: ['python3', '-m', 'tools.checks.errata_base', '--layer', layer],
        # A line two shipped builds give one text but a different audience
        # by player sex, unless its keep row judged that exact text
        # (tools/checks/audience.py, TOOL-0547). It reads every build's
        # plugins, so it waits for the errata build (`after_of`).
        AUDIENCE: ['python3', '-m', 'tools.checks.audience', '--layer', layer],
        # Every errata row from a Patch for Purists lead has a `log`
        # row in the layer's pfp-leads table, and back (tools/checks/
        # pfp_leads.py). Reads the two tables only.
        'pfp-leads': ['python3', '-m', 'tools.checks.pfp_leads', '--layer', layer],
        # Every errata, pfp-leads and keep row of every layer says why
        # (tools/checks/reasons.py, TOOL-0555). Reads those tables only.
        'reasons': ['python3', '-m', 'tools.checks.reasons'],
        # Every record note is pinned to the English and Spanish of the
        # lines that show it, sits on its chain's original line, and stays
        # short and off the keep rows' reasons (tools/checks/notes.py,
        # plan/261022-1259/I2, I3). Reads the aligned table `align` wrote.
        'notes': ['python3', '-m', 'tools.checks.notes', '--layer', layer],
        # Every DECISIONS and TOOLING entry is cited in the digest, and every
        # cite names a real entry (tools/checks/digest_check.py).
        'digest': ['just', '_digest', '--json'],
        # No live doc cites a repository path git does not track
        # (tools/checks/doc_paths.py, plan/261020-0900/I5).
        'doc-paths': ['just', '_doc-paths'],
        'publication': ['python3', '-m', 'tools.checks.publication'],
        # Every entry and run cite in a live file is a well-formed token
        # naming a live entry, and no retired spelling is left
        # (tools/checks/cites.py, plan/261022-1259/I1).
        'cites': ['just', '_cites'],
        # Every layer declares a DEV tag and keeps a DEVIATIONS.md of
        # well-formed, rising entries under it (tools/checks/deviations.py);
        # `cites` resolves each DEV- cite against them.
        'deviations': ['python3', '-m', 'tools.checks.deviations'],
        # Advisory budgets for the docs a session reads (TOOL-0867).
        'sizes': ['just', '_sizes'],
        # Every tracked evidence file, brief and plan is cited or belongs to
        # an open plan; a gate (tools/checks/orphans.py, plan/261022-1259/I5).
        'orphans': ['just', '_orphans'],
    }


# The checks that read neither what `align` writes (the English dumps, the
# aligned table and its coverage rows) nor another check's output, so they
# run beside `align` and the build; the build starts once `align` has
# finished, and every other check once both have, which keeps a new check
# safe by default (`after_of`). A check that comes to read
# align's output leaves this set. tests/test_checks.py pins the set against
# the modules' sources but sees only a direct use of the layout helpers;
# an audit hook on open() in each check process shows what it reads. One
# list of exceptions is kept, not a declared read set per check, which
# would be more to keep true.
BESIDE_ALIGN: frozenset[str] = frozenset({
    'spell', 'glyphs', 'bookart', 'l10n', 'player-sex', 'voice-text',
    'voice-pronunciations', 'unscripted', 'videos', 'characters',
    'pfp-leads', 'reasons', 'digest', 'doc-paths', 'cites', 'deviations',
    'sizes', 'orphans', 'headers', 'script-lines', 'publication'})
# The environment variable that turns off Python's cyclic garbage collector
# in a check's processes (tools/__init__.py): a check builds one large heap
# and exits, and the collector re-walking it cost 15 to 40% of its CPU.
# The unit tests keep the collector.
NO_GC = 'TES3ES_NO_GC'
# A check process's peak memory, and the loader's (tools/checks/zygote.py),
# which holds the parsed tree for the whole run: the runner starts no more
# checks at once than half the machine's memory holds beside the loader.
# Measured as the physical footprint (macOS proc_pid_rusage), which charges
# a forked check only the pages it copies.
PEAK_BYTES = 7 * 2**28  # 1.75 GiB
LOADER_BYTES = 3 * 2**29  # 1.5 GiB
# What a mod layer's check peaks at beyond PEAK_BYTES, per byte of its
# chain's English plugins (`weight`): measured on the largest, Mainland and
# the layer on it. A check not named stays within PEAK_BYTES there.
CHAIN_PEAKS: dict[str, int] = {
    'build': 20, 'load-order': 12, 'mod-coverage': 7, 'lint': 5, 'link-oracle': 3,
    'speaker-sex': 2, 'esm-reverts': 2, 'twins': 2, 'layer-clash': 1}


def budget() -> int | None:
    """The memory the checks may hold at once, beside the loader; None on a
    machine that does not say how much it has."""
    try:
        memory = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES')
    except (OSError, ValueError):
        return None
    return memory // 2 - LOADER_BYTES


def workers() -> int:
    """How many checks run at once: one per core, capped by memory, since
    cores alone would let the checks outgrow it."""
    cores = os.cpu_count() or 1
    memory = budget()
    return max(1, min(cores, 2 if memory is None else memory // PEAK_BYTES))


def weight(layout: Tree, name: str) -> int:
    """A check's peak memory (`CHAIN_PEAKS`)."""
    layer, _sep, base = name.rpartition(SEP)
    factor = CHAIN_PEAKS.get(base, 0)
    if not factor or layer not in layout.layers:
        return PEAK_BYTES
    plugins = [layout.source(item.id) / item.mod for item in layout.ancestry(layer)
               if item.mod is not None]
    return PEAK_BYTES + factor * sum(p.stat().st_size for p in plugins if p.is_file())


# The doc names (tools/layout.py) the digest gate reads.
DIGEST_DOCS: tuple[str, ...] = ('decisions', 'tooling', 'digest')
# Where a check can read a repository file: an untracked file here is part of
# what a run verifies, so it enters the receipt's tree (`worktree_tree`). A
# static superset of `basis` (tests/test_checks.py pins that).
INPUT_DIRS: tuple[str, ...] = (f'{LAYERS_DIR}/', 'tools/', 'tests/', 'docs/', 'nix/',
                               '.claude/workflows/')
INPUT_FILES: tuple[str, ...] = ('justfile', 'flake.nix', 'flake.lock')
# The executables the checks run, by the name the commands use.
TOOLS: tuple[str, ...] = ('python3', 'just', 'nix', 'tes3conv', 'hunspell')


def is_input(path: str) -> bool:
    """Whether a repository-relative path is one a check may read."""
    return (path.startswith(INPUT_DIRS) or path in INPUT_FILES
            or ('/' not in path and path.endswith('.md')))


def without_git_env() -> dict[str, str]:
    """The environment minus the GIT_* variables git sets when it runs a
    command (a hook, `rebase --exec`): a child that runs git elsewhere (a test's throwaway repository, the
    OpenMW reference checkout) must not reach this repository's index or
    config through them."""
    return {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}


def git(root: Path, *args: str, env: dict[str, str] | None = None,
        stdin: bytes | None = None, pass_fds: tuple[int, ...] = ()) -> bytes:
    return subprocess.run(['git', *args], cwd=root, env=env, input=stdin, pass_fds=pass_fds,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout


def nul_paths(out: bytes) -> list[str]:
    return [p.decode('utf-8') for p in out.split(b'\0') if p]


def untracked_inputs(root: Path) -> list[str]:
    """Untracked, unignored files a check may read."""
    return [p for p in nul_paths(git(root, 'ls-files', '--others', '--exclude-standard', '-z'))
            if is_input(p)]


def worktree_tree(root: Path) -> str | None:
    """The tree of the working tree as the checks read it: the index with
    every tracked change and every untracked input added, built in a copy
    of the index. Staging all of that makes the index this tree. None
    outside a git checkout.

    The copy keeps the index's mtime. Git trusts an entry whose stat data
    matches the file, unless the entry is "racily clean": its file's mtime
    is no older than the index's own, so an edit in the same second could
    hide behind equal stat data, and git compares content instead. A copy
    with a fresh mtime makes every such entry look older than its index,
    and `git add -u` would keep the stale blob for a same-size edit made
    in the second the index was written (TOOL-0760)."""
    try:
        index = os.environ.get('GIT_INDEX_FILE') or git(
            root, 'rev-parse', '--git-path', 'index').decode().strip()
        with tempfile.TemporaryDirectory() as scratch:
            copy = Path(scratch) / 'index'
            if (root / index).is_file():
                shutil.copy2(root / index, copy)
            env = dict(os.environ, GIT_INDEX_FILE=str(copy), GIT_LITERAL_PATHSPECS='1')
            git(root, 'add', '-u', env=env)
            extra = untracked_inputs(root)
            if extra:
                git(root, 'add', '--pathspec-from-file=-', '--pathspec-file-nul', env=env,
                    stdin=b'\0'.join(p.encode('utf-8') for p in extra))
            return git(root, 'write-tree', env=env).decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return None


# The Git-ignored folders a run reads and writes in place, which a snapshot
# links to the checkout's own: the outputs and caches (tmp, out) and the
# references (the OpenMW checkout, the mod sources). Their .gitignore
# patterns carry no trailing slash, so git ignores the links too.
LINKED: tuple[str, ...] = (TMP, OUT, PurePosixPath(MOD_SOURCES).parts[0])
# A snapshot's commit is a function of its tree and HEAD alone, so the same
# tree on the same HEAD makes no new object.
SNAPSHOT_IDENTITY: dict[str, str] = {
    'GIT_AUTHOR_NAME': 'checks', 'GIT_AUTHOR_EMAIL': 'checks@localhost',
    'GIT_COMMITTER_NAME': 'checks', 'GIT_COMMITTER_EMAIL': 'checks@localhost',
    'GIT_AUTHOR_DATE': '@0 +0000', 'GIT_COMMITTER_DATE': '@0 +0000'}


@contextlib.contextmanager
def snapshot(root: Path, tree_id: str) -> Iterator[tuple[Path, int]]:
    """Borrow one detached worktree across checkouts and layers. Only
    close the descriptor: unlocking it would release a surviving child's
    hold on the same open file description."""
    home = shared_root(root)
    pool = home / SNAPSHOTS
    if pool.resolve() != home.resolve() / SNAPSHOTS:
        raise ValueError(f'refusing a linked snapshot pool: {pool}')
    pool.mkdir(parents=True, exist_ok=True)
    for number in itertools.count(1):
        place = pool / f'slot-{number}'
        with place.with_suffix('.lock').open('a') as lease:
            fd = lease.fileno()
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                continue
            # Leave an unrecognized folder or a broken registration alone.
            # A later slot can serve the run without touching it.
            if place.is_symlink() or (place.exists() and not owned_snapshot(home, place)):
                continue
            prepare_snapshot(root, place, tree_id, fd)
            yield place, fd
            return


def owned_snapshot(home: Path, place: Path) -> bool:
    """Only a linked checkout registered here can be cleaned."""
    marker = place / '.git'
    if marker.is_symlink() or not marker.is_file():
        return False
    try:
        gitdir = Path(git(place, 'rev-parse', '--absolute-git-dir',
                          env=without_git_env()).decode().strip()).resolve()
        return (gitdir.parent == (home / '.git/worktrees').resolve()
                and Path((gitdir / 'gitdir').read_text().strip()).resolve() == marker.resolve())
    except (OSError, ValueError, subprocess.CalledProcessError):
        return False


def prepare_snapshot(root: Path, place: Path, tree_id: str, fd: int) -> None:
    """Move a held slot to this run's tree. Clean ignored files too:
    the last checkout's links and byte code must not reach this one."""
    env = {**without_git_env(), **SNAPSHOT_IDENTITY}
    run = partial(git, env=env, pass_fds=(fd,))
    try:
        head = run(root, 'rev-parse', '--verify', '--quiet', 'HEAD^{commit}')
        parents = ['-p', head.decode().strip()]
    except subprocess.CalledProcessError:
        parents = []  # a repository with no commit yet
    commit = run(root, 'commit-tree', tree_id, *parents, '-m',
                 'checks: the tree a run checked').decode().strip()
    if place.exists():
        gitdir = Path(run(place, 'rev-parse', '--absolute-git-dir').decode().strip())
        # All git processes operating on the slot inherit the lease.
        for name in ('index.lock', 'HEAD.lock'):
            (gitdir / name).unlink(missing_ok=True)
        run(place, 'checkout', '--force', '--detach', '--quiet', commit)
        run(place, 'clean', '-fdx', '--quiet')
    else:
        # Git may still have a registration after tmp was cleared.
        with (place.parent / 'create.lock').open('a') as creating:
            fcntl.flock(creating, fcntl.LOCK_EX)
            git(root, 'worktree', 'add', '--force', '--detach', '--quiet', str(place),
                commit, env=env, pass_fds=(fd, creating.fileno()))
    for name in LINKED:
        link_to(place / name, root / name, made=name in MADE)


# The `LINKED` folders a snapshot links though the checkout lacks them: the
# run writes there, so the checkout gets them first (`link_to`).
MADE: frozenset[str] = frozenset({TMP, OUT})


def link_to(link: Path, target: Path, made: bool) -> None:
    """Make `link` a link to `target`, the checkout's own folder; with
    `made`, make that folder first when it is missing. A folder of the
    snapshot's own there is a private copy an earlier run wrote, when the
    checkout had none: it goes.

    Without this, a checkout with no `out` gave each snapshot a private
    one, which the first build made mid-run: every below record sealed in
    that run failed as "the repository root changed during the chain"
    (tools/build/record.py#Sealer.dirs), and the layers' runs no longer
    shared their plugins (TOOL-0846)."""
    if made:
        target.mkdir(exist_ok=True)
    if target.exists():
        link.symlink_to(target)


def in_snapshot(root: Path, place: Path, path: Path) -> Path:
    """`path`, an absolute path in the checkout, as the snapshot at `place`
    reaches it: through its link when it lies in a `LINKED` folder, else
    unchanged."""
    try:
        parts = path.relative_to(root).parts
    except ValueError:
        return path
    return place.joinpath(*parts) if parts and parts[0] in LINKED else path


def run_in_snapshot(layout: Tree, layer: str, tree_id: str, out: Path,
                    reuse: bool) -> int:
    """Run the layer's checks in a snapshot of `tree_id`, the tree as the
    run began, so an edit made while they run neither fails the run nor
    enters it. The snapshot's own runner runs them (`--snapshot-of`); the
    receipt lands in `out` through the snapshot's link and names this
    checkout as its root."""
    with snapshot(layout.root, tree_id) as (place, fd):
        command = [sys.executable, '-m', 'tools.checks.runner', '--layer', layer,
                   '--out', str(in_snapshot(layout.root, place, out)),
                   '--slot-fd', str(fd), '--snapshot-of', str(layout.root),
                   *(['--reuse'] if reuse else [])]
        env = {**without_git_env(), 'PWD': str(place)}
        process = subprocess.Popen(command, cwd=place, env=env, pass_fds=(fd,))
        try:
            return process.wait()
        except KeyboardInterrupt:
            # The terminal's interrupt reached the child too; let it mark its
            # receipt interrupted rather than kill it.
            process.wait()
            raise


def file_sha(path: Path) -> str:
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def run_mods(layout: Tree, layer: str) -> list[Layer]:
    """The mod layers whose English sources a run of `layer`'s set reads,
    in tree order: the layer and those below it (tools/layout.py#Tree.below),
    each with its mod ancestors and the layers its replays and clash check
    read (`installed_reads`, `commands_for`)."""
    wanted: set[str] = set()
    for item in [layout.layer(layer), *layout.below(layer)]:
        for read in [item.id, *(installed_reads(layout, item.id) if item.mod else [])]:
            wanted |= {a.id for a in layout.ancestry(read) if a.mod is not None}
            wanted |= {left} if (left := layout.layer(read).leaves_to) else set()
    return [item for item in layout.mods() if item.id in wanted]


def fingerprint(layout: Tree, layer: str) -> JsonObject:
    """What a run of `layer`'s set reads from outside the repository: the
    English masters under MW_DATA, the English source of each mod layer
    the run reads (`run_mods`), the executables the
    commands resolve, the Python and just versions and the pinned OpenMW
    reference checkout. A cache entry (tools/checks/cache.py) holds only
    while this is unchanged."""
    def output(command: list[str], cwd: Path) -> str | None:
        try:
            return subprocess.run(command, cwd=cwd, env=without_git_env(), text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    data = os.environ.get('MW_DATA', '')
    masters: dict[str, str | None] = {}
    if data:
        for master in layout.masters_everywhere():
            path = Path(data) / f'{master}.esm'
            masters[master] = file_sha(path) if path.is_file() else None
    found = {name: shutil.which(name) for name in TOOLS}
    openmw = layout.root / 'references' / 'openmw'
    # Each mod layer's English source, which sits outside git (plan D3, I5).
    sources: dict[str, str | None] = {}
    for item in run_mods(layout, layer):
        try:
            plugin, extras = mod_source.pin_names(layout, item.id)
            path = layout.source(item.id) / plugin
            sources[item.id] = file_sha(path) if path.is_file() else None
            # The other English files the pin holds, such as a Lua catalog.
            for name in extras:
                place = mod_source.file_place(layout, item.id, name)
                sources[f'{item.id}:{name}'] = file_sha(place) if place else None
        except (OSError, ValueError):
            sources[item.id] = None
    return {'mw_data': os.path.realpath(data) if data else None, 'masters': masters,
            'sources': sources,
            'tools': {name: os.path.realpath(path) if path else None
                      for name, path in found.items()},
            'python': output(['python3', '--version'], layout.root),
            'just': output(['just', '--version'], layout.root),
            'openmw': output(['git', 'rev-parse', 'HEAD'], openmw) if openmw.is_dir() else None}


def reused(receipt: JsonObject) -> int:
    """How many check rows of a receipt, the unit tests' included, did not
    execute in its run: a row that names another run (`reused_from`), or
    one that cannot say. Read from the rows themselves, so no
    receipt-level flag can vouch."""
    rows = receipt.get('checks')
    if not isinstance(rows, list) or not rows:
        return 1
    units = receipt.get('unit_tests')
    return sum(1 for row in [*rows, *([units] if units is not None else [])]
               if not isinstance(row, dict) or row.get('reused_from') is not None)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def basis(layout: Tree, layer: str) -> dict[str, str]:
    """Every file a run of the layer's checks depends on, hashed: the layer's
    inputs as the layout lists them, the code and the unit tests a full run
    runs, and the docs the digest gate reads. A receipt whose basis changed
    is stale. Every file is read: this is what `inspect` compares."""
    return scan(layout, layer).digests


# What `os.lstat` tells of a file: (mode, device, inode, size, mtime_ns,
# ctime_ns). Writing a file or swapping it for another changes one of them.
Status: TypeAlias = tuple[int, int, int, int, int, int]


def status_of(st: os.stat_result) -> Status:
    return (st.st_mode, st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


@dataclass
class Scan:
    """One hashing of the basis: each file's digest and `os.lstat` status
    by relative path, and when the scan began (time.time_ns)."""
    digests: dict[str, str]
    statuses: dict[str, Status]
    started_ns: int
    regular: dict[str, str] = field(default_factory=dict)

    def changed(self, later: 'Scan', reused: Collection[JsonObject] = ()) -> list[str]:
        """A reused job can depend on a file's status even if its bytes
        stayed the same. Only compare those jobs when the status moved."""
        return sorted(p for p in self.digests.keys() | later.digests.keys()
                      if self.digests.get(p) != later.digests.get(p)
                      or stat.S_IFMT(self.statuses[p][0]) != stat.S_IFMT(later.statuses[p][0])
                      or (p in self.regular and self.statuses[p] != later.statuses[p]
                          and any(p in entry['stats'] for entry in reused)))


def scan(layout: Tree, layer: str, before: Scan | None = None) -> Scan:
    """Hash the basis (`basis`). With `before`, an earlier scan of the same
    run, a regular file whose status is unchanged since it, and older than
    its start by tools/build/in_place.py#RACY_NS, keeps its digest unread: a
    write changes the status, so only a file that did not change is
    skipped. `inspect` never takes this path: it reads every file."""
    root = layout.root
    # The layer's inputs and its mod descendants', each layer's own files
    # listed once (tools/layout.py#Tree.inputs): those outside its set too,
    # since the root's tree-wide checks (`deviations`, `reasons`, `cites`)
    # read every layer.
    layers = {a.id for a in layout.ancestry(layer)}
    for child in layout.descendants(layer):
        if child.mod is not None:
            layers.update(a.id for a in layout.ancestry(child.id))
    # A donor's own Spanish is its taker's too (tools/layout.py#Layer.donors).
    layers.update([donor for name in layers for donor in layout.layer(name).donors])
    # So is the pin of the layer it leaves records to (tools/mods/shadow.py).
    layers.update([left for name in layers if (left := layout.layer(name).leaves_to)])
    paths: set[Path] = set()
    for layer_id in layers:
        paths |= layout.own_inputs(layer_id)
    for directory, pattern in [('tools', '*.py'), ('tools', '*.sh'), ('tools', '*.just'),
                               ('tests', '*.py')]:
        paths.update((root / directory).rglob(pattern))
    paths.update(root.glob('flake.*'))
    paths.add(root / 'justfile')
    paths.update(layout.doc(name) for name in DIGEST_DOCS)
    # The doc-path gate reads every Markdown file, and the cite gate the
    # tracked workflows too.
    paths.update(root.glob('*.md'))
    paths.update(root.glob('.claude/workflows/*.js'))
    paths.update(layout.doc('docs').rglob('*.md'))
    # Paths as strings: Path sorting and `relative_to` took most of a
    # second. One read at a time: threads fought over the interpreter lock
    # and cost more CPU, most of it system time, for no faster a result
    # (TOOL-0524).
    # The status comes before the read: a write between them changes the
    # status the next scan compares, so it reads the file again.
    prefix = str(root) + os.sep
    started_ns = time.time_ns()
    trusted = before.started_ns - cache.RACY_NS if before is not None else 0
    digests: dict[str, str] = {}
    statuses: dict[str, Status] = {}
    regular: dict[str, str] = {}
    for name in sorted({str(p) for p in paths}):
        try:
            st = os.lstat(name)
            status = status_of(st)
        except (FileNotFoundError, NotADirectoryError):
            continue  # not a file
        if stat.S_ISDIR(status[0]):
            continue
        rel = name[len(prefix):]
        if (before is not None and stat.S_ISREG(status[0]) and status[5] < trusted
                and before.statuses.get(rel) == status):
            digests[rel] = before.digests[rel]
        else:
            try:
                with open(name, 'rb') as handle:
                    digests[rel] = hashlib.file_digest(handle, 'sha256').hexdigest()
            except (FileNotFoundError, IsADirectoryError, NotADirectoryError):
                continue  # gone, or a link to no file
        statuses[rel] = status
        if stat.S_ISREG(st.st_mode):
            regular[rel] = trace.fields(st, True)
    return Scan(digests, statuses, started_ns, regular)


def save(path: Path, value: JsonObject) -> None:
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)


def one_count(pattern: str, text: str) -> int:
    matches = re.findall(pattern, text, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError('missing or ambiguous checker summary')
    return int(matches[0])


def baseline_metrics(output: str) -> dict[str, int]:
    """A layer's `linkmap-dead` line (tools/links/linkmap.py#baseline_report)
    as metrics: the dead markers outside its baseline and the baseline rows
    the run no longer reports, which a draft's ratchet and any other
    layer's gate hold at 0 (TOOL-0830). None when the output lacks it."""
    out: dict[str, int] = {}
    found = re.search(r'^linkmap-dead: (\d+) new, (\d+) gone ', output, re.MULTILINE)
    if found is not None:
        out.update(dead_new=int(found.group(1)), dead_gone=int(found.group(2)))
    return out


def metrics(name: str, stdout: str, stderr: str) -> tuple[dict[str, int], bool]:
    layered = SEP in name
    name = base_name(name)
    if name == LINKMAP_BELOW:
        # It judges nothing (tools/links/linkmap.py#below_main): its one
        # line says what it did, and its exit code that it ended.
        if len(re.findall(r'^linkmap-below: ', stdout, re.MULTILINE)) != 1:
            raise ValueError('missing or ambiguous linkmap-below line')
        return {}, True
    if name == 'mod-source':
        count = one_count(r'^mod-source: (\d+) problems, \d+ records$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'mod-coverage':
        count = one_count(r'^mod-coverage: (\d+) problems, \d+ own strings$',
                          stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'load-order':
        count = one_count(r'^load-order: (\d+) problems, \d+ files$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'layer-clash':
        found = re.search(r'^layer-clash: (\d+) clashes, (\d+) stale \(\d+ kept\)$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('layer-clash summary line not found')
        clashes, stale = int(found.group(1)), int(found.group(2))
        return {'clashes': clashes, 'stale': stale}, clashes == 0 and stale == 0
    if name == 'lint':
        report = json.loads(stdout)
        findings = report['findings']
        if not isinstance(findings, list):
            raise ValueError('invalid lint findings')
        names = prose = 0
        for finding in findings:
            status, field = finding['status'], finding['row']['field']
            if status not in ('allowed', 'divergence', 'non-enforcement'):
                raise ValueError('unknown lint finding status')
            if status != 'allowed':
                if field == 'name' or field.startswith('rank_names'):
                    names += 1
                else:
                    prose += 1
        # The stale count comes from the summary line on stderr, as it does
        # for every other exception file: a term exception that excuses
        # nothing is a decision that no longer describes the tree.
        # An absent form is a term form no English matches
        # (tools/terms/glossary.py#absent_forms): it enforces nothing.
        found = re.findall(r'^check: \d+ divergences, \d+ reserved-word misuses, '
                           r'\d+ allowed by term exceptions, '
                           r'\d+ allowed by sense rules, (\d+) stale, '
                           r'(\d+) absent forms, \d+ non-enforcement$',
                           stdout + '\n' + stderr, re.MULTILINE)
        if len(found) != 1:
            raise ValueError('missing or ambiguous checker summary')
        stale, absent = (int(value) for value in found[0])
        # Prose findings are a gate like the name rows since L02 closed the
        # last of them; the ratchet row that held them down is gone.
        return ({'name_issues': names, 'prose_issues': prose, 'stale': stale,
                 'absent': absent},
                names == 0 and prose == 0 and stale == 0 and absent == 0)
    if name == 'linkmap':
        found = re.search(r'^linkmap: (\d+) unreachable, (\d+) undeclared, '
                          r'(\d+) miscounted, (\d+) not-carried, (\d+) unnoted, '
                          r'(\d+) stale \(\d+ rows\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('linkmap summary line not found')
        keys = ('unreachable', 'undeclared', 'miscounted', 'not_carried', 'unnoted', 'stale')
        counts = {key: int(found.group(n)) for n, key in enumerate(keys, 1)}
        counts.update(baseline_metrics(stdout + '\n' + stderr))
        return counts, not any(counts.values())
    if name == 'linkmap-learnable':
        found = re.search(r'^linkmap-learnable: (\d+) ok, '
                          r'(\d+) unpaired, (\d+) lost, (\d+) dead-addtopic '
                          r'\(\d+ English-learnable topics\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('linkmap-learnable summary line not found')
        counts = {key: int(found.group(n)) for n, key in
                  enumerate(('ok', 'unpaired', 'lost', 'dead_addtopic'), 1)}
        return counts, (counts['unpaired'] == 0 and counts['lost'] == 0
                        and counts['dead_addtopic'] == 0)
    if name == 'variety':
        found = re.search(r'^variety: (\d+) hits in \d+ records '
                          r'\(\d+ records skipped\), (\d+) stale \(\d+ kept\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('variety summary line not found')
        hits, stale = int(found.group(1)), int(found.group(2))
        # `stale` is recorded, not required: the `variety-keep` list is also the
        # tree's registry of records no script may rewrite, so a row with no
        # peninsular usage left is a question for the owner, not a failure.
        return {'hits': hits, 'stale': stale}, hits == 0
    if name == 'typography':
        found = re.search(r'^typography: (\d+) problems, (\d+) stale \(\d+ kept\)$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('typography summary line not found')
        problems, stale = int(found.group(1)), int(found.group(2))
        # The name rules (tools/checks/name_forms.py) wait on owner calls:
        # core's count is held by the ratchet, a mod layer's gates at 0.
        names = one_count(r'^typography names: (\d+) problems$', stdout + '\n' + stderr)
        return ({'problems': problems, 'stale': stale, 'names': names},
                problems == 0 and stale == 0 and (names == 0 or not layered))
    if name in ('phrase-forms', 'voice-text', 'named-sex', AUDIENCE):
        found = re.search(rf'^{name}: (\d+) problems, (\d+) stale \(\d+ kept\)$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError(f'{name} summary line not found')
        problems, stale = int(found.group(1)), int(found.group(2))
        return {'problems': problems, 'stale': stale}, problems == 0 and stale == 0
    if name == 'speaker-sex':
        # The count is held by the ratchet until the lines left are split
        # (tools/checks/speaker_sex.py); a stale keep row fails here.
        found = re.search(r'^speaker-sex: (\d+) problems, (\d+) stale \(\d+ kept\)$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('speaker-sex summary line not found')
        problems, stale = int(found.group(1)), int(found.group(2))
        # A mod layer's count gates at 0; its ratchet lifts no gate.
        return {'problems': problems, 'stale': stale}, stale == 0 and (
            problems == 0 or not layered)
    if name == 'topics':
        found = re.search(r'^topics: (\d+) problems \(rows \d+\) -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('topics summary line not found')
        problems = int(found.group(1))
        # Heuristic warnings are diagnostic, not problems
        # (tools/links/topics.py);
        # recorded so the ratchet can hold them down.
        warned = one_count(r'^topics: (\d+) heuristic warnings$',
                           stdout + '\n' + stderr)
        return {'problems': problems, 'warnings': warned}, problems == 0
    if name == 'coverage':
        found = re.search(r'^coverage: (\d+) en-only, (\d+) es-only, (\d+) stale '
                          r'\(\d+ kept\) -> .+$', stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('coverage summary line not found')
        en_only, es_only, stale = (int(found.group(n)) for n in (1, 2, 3))
        return ({'en_only': en_only, 'es_only': es_only, 'stale': stale},
                en_only == 0 and es_only == 0 and stale == 0)
    if name == 'dupes':
        found = re.search(r'^dupes: (\d+) line, (\d+) topic, (\d+) stale '
                          r'\(\d+ kept\) -> .+$', stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('dupes summary line not found')
        lines, topics, stale = (int(found.group(n)) for n in (1, 2, 3))
        return ({'lines': lines, 'topics': topics, 'stale': stale},
                lines == 0 and topics == 0 and stale == 0)
    if name == 'twins':
        # The group count is held by the ratchet (at 0 since the sweep,
        # DEC-0258); a stale row of the `twins-keep` file fails here, as in
        # every exception file.
        found = re.search(r'^twin-drift: (\d+) groups, \d+ records, (\d+) stale '
                          r'\(\d+ kept\) -> .+$', stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('twin-drift summary line not found')
        stale = int(found.group(2))
        # Lines with no speaker id, per topic and English
        # (tools/checks/twin_drift.py#speakerless_groups): the spoken-topic
        # and the Voice-topic counts are both held by the ratchet (DEC-0455).
        loose = re.search(r'^twin-drift speakerless: (\d+) spoken groups, \d+ records; '
                          r'(\d+) Voice groups, \d+ records -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if loose is None:
            raise ValueError('twin-drift speakerless summary line not found')
        # Script literals grouped by their English string
        # (tools/checks/twin_drift.py#literal_groups): ratcheted at 0 like the
        # speaker groups.
        literal = re.search(r'^twin-drift literals: (\d+) groups, \d+ records -> .+$',
                            stdout + '\n' + stderr, re.MULTILINE)
        if literal is None:
            raise ValueError('twin-drift literals summary line not found')
        # Lines whose English differs only by a race name
        # (tools/checks/twin_drift.py#race_groups), held by the ratchet.
        races = re.search(r'^twin-drift races: (\d+) groups, \d+ records -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if races is None:
            raise ValueError('twin-drift races summary line not found')
        # Lines whose English differs only in format
        # (tools/checks/twin_drift.py#format_groups), held by the ratchet.
        formats = re.search(r'^twin-drift formats: (\d+) groups, \d+ records -> .+$',
                            stdout + '\n' + stderr, re.MULTILINE)
        if formats is None:
            raise ValueError('twin-drift formats summary line not found')
        counts = {'groups': int(found.group(1)), 'stale': stale,
                  'speakerless': int(loose.group(1)), 'voice': int(loose.group(2)),
                  'literals': int(literal.group(1)), 'races': int(races.group(1)),
                  'formats': int(formats.group(1))}
        # A journal text across journals (tools/checks/twin_drift.py#journal_groups):
        # a mod layer's run prints it, core's not (TOOL-0733).
        entries = re.search(r'^twin-drift journals: (\d+) groups, \d+ records -> .+$',
                            stdout + '\n' + stderr, re.MULTILINE)
        if entries is not None:
            counts['journals'] = int(entries.group(1))
        # A book text across the set's books (tools/checks/twin_drift.py#book_groups),
        # a mod layer's run only (TOOL-0758).
        books = re.search(r'^twin-drift books: (\d+) groups, \d+ records -> .+$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if books is not None:
            counts['books'] = int(books.group(1))
        # A mod layer's counts gate at 0; its ratchet lifts no gate.
        return counts, stale == 0 and (not layered or not any(counts.values()))
    if name == 'esm-reverts':
        report = json.loads(stdout)
        counts = {key: report[key] for key in ('reverts', 'drift', 'stale', 'undeclared')}
        if not all(isinstance(value, int) for value in counts.values()):
            raise ValueError('invalid esm-reverts counts')
        return counts, counts['drift'] == 0 and counts['stale'] == 0 and counts['undeclared'] == 0
    if name == 'digest':
        report = json.loads(stdout)
        counts = {key: report[key] for key in ('missing', 'unknown', 'empty', 'placeholders')}
        if not all(isinstance(value, int) for value in counts.values()):
            raise ValueError('invalid digest counts')
        return counts, not any(counts.values())
    if name in ('doc-paths', 'publication'):
        count = one_count(rf'^{name}: (\d+) problems$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'cites':
        count = one_count(r'^cites: (\d+) problems$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'headers':
        count = one_count(r'^headers: (\d+) problems, \d+ plugins$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == SCRIPT_COMPILE:
        found = re.findall(r'^script-compile: (\d+) problems, (\d+) reported, \d+ judged$',
                           stdout + '\n' + stderr, re.MULTILINE)
        if len(found) != 1:
            raise ValueError('missing or ambiguous script-compile summary')
        problems, reported = (int(n) for n in found[0])
        # A record whose English is refused is reported, never a gate
        # (plan/261104-2045/AR1).
        return {'problems': problems, 'reported': reported}, problems == 0
    if name == MERGE_ORDER:
        count = one_count(r'^merge-order: (\d+) differences, \d+ topics$', stdout + '\n' + stderr)
        return {'differences': count}, count == 0
    if name == LINK_ORACLE:
        found = re.findall(r'^link-oracle: (\d+) differences, (\d+) lines$',
                           stdout + '\n' + stderr, re.MULTILINE)
        if len(found) != 1:
            raise ValueError('missing or ambiguous link-oracle summary')
        count, lines = (int(n) for n in found[0])
        # A run that compared nothing proved nothing (plan/261113-1855/PO6).
        return {'differences': count, 'lines': lines}, count == 0 and lines > 0
    if name == 'script-lines':
        count = one_count(r'^script-lines: (\d+) problems, \d+ scripts$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'deviations':
        count = one_count(r'^deviations: (\d+) problems, \d+ entries$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'sizes':
        found = re.search(r'^sizes: status (\d+) bytes, digest (\d+) bytes, (\d+) long digest '
                          r'lines, (\d+) long decisions, (\d+) long tooling entries$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('sizes summary line not found')
        keys = ('status_bytes', 'digest_bytes', 'digest_long_lines', 'long_decisions',
                'long_tooling')
        counts = {key: int(found.group(n)) for n, key in enumerate(keys, 1)}
        return counts, True
    if name == 'orphans':
        found = re.search(r'^orphans: (\d+) evidence, (\d+) briefs, (\d+) plans$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('orphans summary line not found')
        counts = {key: int(found.group(n))
                  for n, key in enumerate(('evidence', 'briefs', 'plans'), 1)}
        return counts, not any(counts.values())
    if name == 'player-sex':
        found = re.search(r'^player-sex: (\d+) problems, (\d+) pairs$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('player-sex summary line not found')
        problems, pairs = int(found.group(1)), int(found.group(2))
        return {'problems': problems, 'pairs': pairs}, problems == 0
    if name == 'player-sex-scan':
        # The candidates are work to do, not a gate: the ratchet holds the
        # count, so a change that adds one fails and a split run lowers it.
        # An unreviewed line (tools/checks/player_sex_review.py) is a gate:
        # every spoken line needs a current verdict, so an edit that changes
        # a judged line fails until a sweep or a `none` ruling judges it
        # again; the scan's log names the lines and the commands. A ratchet
        # let the count rise and hid a wrong row (RUN-A385).
        text = stdout + '\n' + stderr
        count = one_count(r'^player-sex-scan: (\d+) candidates in \d+ topics -> .+$', text)
        unreviewed = one_count(r'^player-sex-scan: (\d+) unreviewed lines \(.*$', text)
        return {'candidates': count, 'unreviewed': unreviewed}, unreviewed == 0
    if name == 'errata':
        count = one_count(r'^errata: (\d+) problems, \d+ rows, \d+ lines$',
                          stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == ERRATA_BUILD:
        # How the rows fare on the set is the mod plugins' to say, so only a
        # failing row (one the build cannot judge) is a gate, and a row
        # whose `pfp` column says otherwise than PfP alone judges (TOOL-0556).
        text = stdout + '\n' + stderr
        found = re.findall(r'^errata: (\d+) applied, (\d+) no-op, (\d+) yielded, '
                           r'(\d+) failing, \d+ rows$', text, re.MULTILINE)
        if len(found) != 1:
            raise ValueError('missing or ambiguous errata-build summary')
        counts = dict(zip(('applied', 'no-op', 'yielded', 'failing'), map(int, found[0])))
        counts['pfp-stale'] = one_count(r'^errata: pfp: (\d+) stale; .*$', text)
        return counts, counts['failing'] == 0 and counts['pfp-stale'] == 0
    if name == ERRATA_BASE:
        count = one_count(r'^errata-base: (\d+) problems, \d+ records, \d+ dials$',
                          stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'said':
        # A mod layer's open rewrites are recorded apart; the root layer's
        # ratchet holds them (tools/checks/said.py).
        found = re.search(r'^said: (\d+) problems, (?:(\d+) open, )?\d+ (?:rows|rewrites)$',
                          stdout + '\n' + stderr, re.MULTILINE)
        if found is None:
            raise ValueError('said summary line not found')
        problems = int(found.group(1))
        counts = {'problems': problems}
        if found.group(2) is not None:
            counts['open'] = int(found.group(2))
        return counts, problems == 0
    if name == 'pfp-leads':
        count = one_count(r'^pfp-leads: (\d+) problems, \d+ leads$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'reasons':
        count = one_count(r'^reasons: (\d+) problems, \d+ rows$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'glyphs':
        count = one_count(r'^glyphs: (\d+) problems$', stdout + '\n' + stderr)
        return {'problems': count}, count == 0
    if name == 'l10n':
        text = stdout + '\n' + stderr
        if re.search(r'^l10n: (?:layer \S+ has no l10n assets|no es\.yaml files found), '
                     r'nothing to check$', text, re.MULTILINE):
            return {'errors': 0, 'warnings': 0}, True
        found = re.findall(r'^l10n: (\d+) errors, (\d+) warnings in \d+ file\(s\)$',
                           text, re.MULTILINE)
        if len(found) != 1:
            raise ValueError('missing or ambiguous l10n summary')
        errors, warnings = (int(n) for n in found[0])
        # Warnings (a value equal to the English, a GameSetting mismatch) are
        # often deliberate (see tools/checks/l10n_check.py): recorded, not
        # required.
        return {'errors': errors, 'warnings': warnings}, errors == 0
    if name in ('align', 'build', PACK):
        return {}, True  # just uses bash -euo pipefail; every recipe command must succeed.
    patterns = {
        'typecheck': ('kind_mismatches', r'^typecheck: (\d+) kind mismatches$'),
        'spell': ('unknown_words', r'^spell: (\d+) unknown words, \d+ occurrences, \d+ accent-only -> .+$'),
        'notes': ('problems', r'^notes: (\d+) problems, \d+ notes$'),
        'choice-period': ('problems', r'^choice-period: (\d+) problems, \d+ labels$'),
        'bookart': ('problems', r'^bookart: (\d+) problems, \d+ maps$'),
        'voice-pronunciations': ('problems', r'^voice-pronunciations: (\d+) problems, \d+ rows$'),
        'unscripted': ('problems', r'^unscripted: (\d+) problems, \d+ rows$'),
        'box-says': ('problems', r'^box-says: (\d+) problems, \d+ rows$'),
        'videos': ('problems', r'^videos: (\d+) problems, \d+ lines$'),
        'characters': ('problems', r'^characters: (\d+) problems, \d+ characters$'),
        'cell-names': ('problems', r'^cell-names: (\d+) problems, \d+ rows$'),
        ID_CASE: ('problems', r'^id-case: (\d+) problems, \d+ ids$'),
    }
    key, pattern = patterns[name]
    count = one_count(pattern, stdout + '\n' + stderr)
    return {key: count}, count == 0


# How many of a failed check's own problem lines the console shows
# (`failure_lines`); the log holds the rest.
SHOWN_PROBLEMS = 5
# The scan's count lines, which `failure_lines` does not repeat.
SCAN_COUNTS = re.compile(r'^player-sex-scan: \d+ (?:candidates in|unreviewed lines)')


def failure_lines(name: str, row: JsonObject, stdout_path: Path, stderr_path: Path,
                  stdout: str) -> list[str]:
    """What the console prints under a failed check's status line, which
    shows only its metrics or error: the check's two logs, and for
    player-sex-scan the lines it names (an unreviewed line, a stale row, a
    twin's gendered Choice label), the first SHOWN_PROBLEMS of them and how
    many more. The scan's log names only the first unreviewed lines
    (tools/checks/player_sex_scan.py#unreviewed_lines), so the count of the
    rest comes from the `unreviewed` metric."""
    out = [f'  log: {stdout_path}', f'  log: {stderr_path}']
    if name != 'player-sex-scan':
        return out
    named = [line for line in stdout.splitlines()
             if line.startswith('player-sex-scan: ') and not SCAN_COUNTS.match(line)]
    listed = sum(1 for line in named if line.startswith('player-sex-scan: unreviewed '))
    unreviewed = (row.get('metrics') or {}).get('unreviewed', 0)
    total = len(named) - listed + max(listed, unreviewed)
    shown = named[:SHOWN_PROBLEMS]
    out += [f'  {line}' for line in shown]
    if total > len(shown):
        out.append(f'  ... and {total - len(shown)} more (see the log)')
    return out


RATCHET_COLUMNS: tuple[str, ...] = ('check', 'metric', 'value', 'note')


@dataclass(frozen=True)
class Baseline:
    """One ratchet row: the metric it names and the value it allows."""
    check: str
    metric: str
    value: int
    row: keeps.Row


def read_ratchet(path: Path) -> list[Baseline]:
    """The ratchet rows, in file order. A missing file ratchets nothing."""
    read = keeps.read(str(path), RATCHET_COLUMNS)
    rows: list[Baseline] = []
    seen: dict[tuple[str, str], keeps.Row] = {}
    for row in read.rows.values():
        check, metric, value = row.values
        if not value.isdigit():
            raise ValueError(f'{row.where()}: value must be a count')
        if (check, metric) in seen:
            raise ValueError(f'{row.where()}: {check}.{metric} already at '
                             f'line {seen[(check, metric)].line}')
        seen[(check, metric)] = row
        rows.append(Baseline(check, metric, int(value), row))
    return rows


def produced(receipt: JsonObject) -> dict[tuple[str, str], int]:
    """Every metric the run recorded, keyed by check and metric name."""
    return {(row['name'], metric): value
            for row in receipt['checks']
            for metric, value in row.get('metrics', {}).items()}


def ratchet_files(layout: Tree, layer: str) -> list[tuple[str, Path]]:
    """Each ratchet file a run of `layer` answers to, with the prefix the
    run gives its rows' checks: the layer's own, then each mod layer's of
    its set below it, whose checks the run holds (`commands_for`). A mod
    layer's file names its own checks bare (`linkmap`), and the run names
    them `<layer>:linkmap` (`mod_commands`). A file may be missing."""
    item = layout.layer(layer)
    return [(f'{each.id}{SEP}' if each.mod is not None else '',
             layout.place(each.id, 'ratchet'))
            for each in [item, *layout.below(item.id)]]


def ratchets(layout: Tree, layer: str, receipt: JsonObject) -> JsonObject:
    """The run against every ratchet file it answers to (`ratchet_files`)."""
    rows: list[JsonObject] = []
    problems: list[str] = []
    for prefix, path in ratchet_files(layout, layer):
        result = ratchet(path, receipt, prefix=prefix)
        rows += result['rows']
        problems += result['problems']
    return {'rows': rows, 'problems': problems, 'passed': not problems}


def ratchet(path: Path, receipt: JsonObject,
            only: set[str] | None = None, prefix: str = '') -> JsonObject:
    """Compare the run against every ratchet row.

    Above the baseline is a regression; below it is a baseline that no
    longer states the truth, and both fail. A row naming a metric the run
    did not produce is stale, on the terms every exception file of the tree
    keeps. A metric with no row is simply not ratcheted. `prefix` turns a
    row's check into the run's name for it (`ratchet_files`).
    """
    now = produced(receipt)
    rows: list[JsonObject] = []
    problems: list[str] = []
    for baseline in read_ratchet(path):
        check = prefix + baseline.check
        if only is not None and check not in only:
            continue
        value = now.get((check, baseline.metric))
        rows.append({'check': check, 'metric': baseline.metric,
                     'baseline': baseline.value, 'value': value})
        name = f'{check}.{baseline.metric}'
        if value is None:
            problems.append(baseline.row.stale_line('ratchet'))
        elif value > baseline.value:
            problems.append(f'ratchet: {name} {value} > {baseline.value}')
        elif value < baseline.value:
            problems.append(f'ratchet: {name} {value} < {baseline.value}, lower it')
    return {'rows': rows, 'problems': problems, 'passed': not problems}


def rewrite(path: Path, receipt: JsonObject, prefix: str = '') -> list[str]:
    """Write the run's values into the ratchet file, keeping comments and
    notes; `prefix` as `ratchet` takes it."""
    text, changed = rewritten(path, receipt, prefix)
    path.write_text(text, encoding='utf-8')
    return changed


def rewrite_all(layout: Tree, layer: str, receipt: JsonObject) -> list[str]:
    """`rewrite` every ratchet file of the run (`ratchet_files`), none
    of them unless all can be."""
    refuse_reused(receipt)
    texts = [(path, *rewritten(path, receipt, prefix))
             for prefix, path in ratchet_files(layout, layer) if path.exists()]
    for path, text, _changed in texts:
        path.write_text(text, encoding='utf-8')
    return [line for _path, _text, changed in texts for line in changed]


def refuse_reused(receipt: JsonObject) -> None:
    """A ratchet is written only from a run that executed every check (TOOL-0440)."""
    if receipt.get('selection', {}).get('skipped'):
        raise ValueError('cannot ratchet from a partial run; run `just check`')
    if reused(receipt):
        raise ValueError(f'cannot ratchet from a receipt that reused {reused(receipt)} stored '
                         'results; run `just check`')


def rewritten(path: Path, receipt: JsonObject, prefix: str) -> tuple[str, list[str]]:
    """The ratchet file's text with the run's values, and what changed."""
    refuse_reused(receipt)
    read_ratchet(path)  # the format is validated before the text is made
    now = produced(receipt)
    changed: list[str] = []
    lines: list[str] = []
    for number, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not raw.strip() or raw.lstrip().startswith('#'):
            lines.append(raw)
            continue
        check, metric, value, note = (p.strip() for p in raw.split('\t'))
        current = now.get((prefix + check, metric))
        if current is None:
            raise ValueError(f'{path.name}:{number}: {prefix}{check}.{metric} '
                             'was not produced by this run')
        if str(current) != value:
            changed.append(f'{prefix}{check}.{metric} {value} -> {current}')
        lines.append('\t'.join([check, metric, str(current), note]))
    return '\n'.join(lines) + '\n', changed


def receipts(layout: Tree, layer: str) -> Path:
    """Where the layer's check receipts go."""
    return layout.tmp(layer) / 'checks'


def newest(layout: Tree, layer: str) -> Path:
    """The receipt directory of the layer's last run."""
    base = receipts(layout, layer)
    directories = [p for p in base.glob('*') if (p / 'receipt.json').is_file()]
    if not directories:
        raise ValueError(f'no receipt under {base}; run the checks first')
    return max(directories, key=lambda p: (p / 'receipt.json').stat().st_mtime)


# The unit tests, one module at a time in several processes.
UNIT_TESTS: list[str] = [sys.executable, '-m', 'tools.checks.unit_tests']


@dataclass(frozen=True)
class Job:
    """One command the runner starts: a check, or the unit tests (`UNIT`).
    `chain` marks a step of a recorded rebuild (`Rebuild`): it runs as its
    own process, is never reused and saves no entry. `then` are the
    commands, each with its environment, that run after `command`
    succeeds, their output in the job's logs. A job with `skip` is not
    run and passes: its log says why."""
    name: str
    command: list[str]
    env: dict[str, str] | None
    after: tuple[str, ...]
    chain: bool = False
    then: tuple[tuple[list[str], dict[str, str]], ...] = ()
    skip: str | None = None

    @property
    def traced(self) -> bool:
        """Whether the job's Python processes record what they read
        (tools/checks/trace.py): every check the cache may reuse."""
        return self.name != UNIT


# The job name of the unit tests; no check is named so.
UNIT = cache.UNIT


class Forks:
    """The run's loader process (tools/checks/zygote.py) and how each
    check runs in it, worked out on first use."""

    def __init__(self, root: Path, layer: str, env: dict[str, str], out: Path,
                 lease: tuple[int, ...] = ()) -> None:
        self.root = root
        self.lock = threading.Lock()
        self.known: tuple[JsonObject | None, dict[str, str]] | None = None
        folder = out / 'trace' / '_loader'
        folder.mkdir(parents=True)
        self.loader = zygote.Loader(root, layer, dict(env, **{cache.TRACE: str(folder)}),
                                    out / '_loader.log', lease)

    def plan(self, job: Job) -> tuple[zygote.Plan, dict[str, str]] | None:
        """How to fork the job and the variables `just` would export for
        it, or None to run it as a subprocess."""
        if job.name == UNIT or job.chain:
            return None  # a chain step records its reads from its own process
        with self.lock:
            if self.known is None:
                self.known = zygote.recipes(self.root)
            recipes, exported = self.known
        steps = zygote.plan(job.command, self.root, recipes)
        if steps is None:
            return None
        return steps, (exported if steps.echo else {})


class Pool:
    """Runs jobs side by side, each in its own process group, and stops
    every live one when the run is interrupted (`stop`). With `forks`, a
    check it can fork runs in the loader process, sharing the parsed
    plugin tree; one that exits non-zero there runs again as a
    subprocess, so a failure's logs are the ones the command writes, unless
    it is a draft layer's (`drafts`), whose non-zero exit is its usual
    result and whose counts gate nothing."""

    def __init__(self, root: Path, out: Path,
                 reuse: Callable[[Job], int | None] | None = None,
                 forks: Forks | None = None, lease: tuple[int, ...] = ()) -> None:
        self.lease = lease
        self.root, self.out = root, out
        self.lock = threading.Lock()
        self.live: set[subprocess.Popen[bytes]] = set()
        self.forked: set[int] = set()
        self.stopping = False
        # `reuse(job)` is the exit code of the run that saved the result it
        # put in the job's logs, or None when it put none.
        # One lookup runs at a time (`looking`): side by side, the worker
        # threads' stat calls and reads fought over the interpreter lock,
        # which cost several times the CPU, most of it system time, and
        # more wall time (TOOL-0524).
        self.reuse = reuse
        self.looking = threading.Lock()
        self.forks = forks
        # Each executed job's start (time.time_ns), for its trace.
        self.started: dict[str, int] = {}
        # `sample(job)` gives the key parts no trace records
        # (tools/checks/cache.py#sampled); `samples` holds each executed
        # job's, taken as it started, or None when it moved while the job
        # ran or could not be taken.
        self.sample: Callable[[Job], JsonObject] | None = None
        self.samples: dict[str, JsonObject | None] = {}
        # Each executed job's end (time.time_ns), for its row's `seconds`.
        self.ended: dict[str, int] = {}
        # `complete(job)` gives the files a traced job wrote, with their
        # digests as it ended (tools/checks/cache.py#completed); `outputs`
        # holds each executed job's.
        self.complete: Callable[[Job], dict[str, str | None]] | None = None
        self.outputs: dict[str, dict[str, str | None]] = {}
        # The jobs of a draft mod layer (`is_draft`), never run twice.
        self.drafts: frozenset[str] = frozenset()
        # `weight(job)` is its peak memory, and `budget` what the jobs
        # running at once may reach, None for no bound.
        self.weight: Callable[[Job], int] = lambda job: 0
        self.budget: int | None = None
        # `prepare(job)` is the job as it starts (`Rebuild.prepare`).
        self.prepare: Callable[[Job], Job] = lambda job: job

    def seconds(self, name: str) -> float | None:
        """An executed job's wall time, for the next run's order."""
        with self.lock:
            if name not in self.started or name not in self.ended:
                return None
            return round((self.ended[name] - self.started[name]) / 1e9, 3)

    def trace(self, job: Job, env: dict[str, str] | None) -> dict[str, str] | None:
        """The job's environment with a fresh trace folder, when traced."""
        if not job.traced:
            return env
        folder = self.out / 'trace' / job.name
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        return dict(os.environ if env is None else env, **{cache.TRACE: str(folder)})

    def fork(self, job: Job, steps: zygote.Plan, env: dict[str, str]) -> int:
        """Run one check in the loader process; its exit code."""
        assert self.forks is not None
        stdout_path, stderr_path = logs(self.out, job.name)
        with self.lock:
            if self.stopping:
                raise KeyboardInterrupt
            print(f'Checking {job.name}...', flush=True)
            self.started[job.name] = time.time_ns()
        child = self.forks.loader.run(job.name, steps, stdout_path, stderr_path, env,
                                      english_needed=bool(job.after))
        assert child.pid is not None
        with self.lock:
            self.forked.add(child.pid)
            stopping = self.stopping
        if stopping:
            self.stop()
        try:
            code = child.wait()
        finally:
            with self.lock:
                self.forked.discard(child.pid)
        if code is None:
            raise OSError(self.forks.loader.failed or 'the loader process ended')
        return code

    def run(self, job: Job) -> int:
        """Run one job to its end, its output in the job's two logs; a
        job `reuse` satisfies is not started and ends with the exit code
        of the run it reuses."""
        with self.lock:
            if self.stopping:
                raise KeyboardInterrupt
        job = self.prepare(job)
        if job.skip is not None:
            stdout_path, stderr_path = logs(self.out, job.name)
            stdout_path.write_text(f'{job.skip}\n')
            stderr_path.write_text('')
            print(f'Kept {job.name}: {job.skip}', flush=True)
            return 0
        if self.reuse is not None and not job.chain:
            with self.looking:
                stored = self.reuse(job)
            if stored is not None:
                print(f'Reused {job.name}', flush=True)
                return stored
        before = self.sampled(job) if self.sample is not None else None
        code = self.execute(job)
        with self.lock:
            self.ended[job.name] = time.time_ns()
        # A draft's non-zero exit is its usual result (`drafts`), which a
        # later run may reuse too.
        if job.traced and self.complete is not None and (code == 0 or job.name in self.drafts):
            outputs = self.complete(job)
            with self.lock:
                self.outputs[job.name] = outputs
        if before is None:
            return code
        after = self.sampled(job)
        with self.lock:
            self.samples[job.name] = before if before == after else None
        return code

    def sampled(self, job: Job) -> JsonObject | None:
        assert self.sample is not None
        try:
            return self.sample(job)
        except (OSError, ValueError, subprocess.CalledProcessError):
            return None

    def execute(self, job: Job) -> int:
        """Start one job, forked when it can be, and wait for its end."""
        planned = self.forks.plan(job) if self.forks is not None else None
        if planned is not None:
            steps, exported = planned
            env = self.trace(job, job.env)
            code = self.fork(job, steps, dict(os.environ if env is None else env, **exported))
            if code <= 0 or job.name in self.drafts:
                return code  # passed, ended by a signal or a draft's: never run again
        stdout_path, stderr_path = logs(self.out, job.name)
        env = self.trace(job, job.env)
        # The `then` steps record into the job's trace folder too.
        traced = {cache.TRACE: env[cache.TRACE]} if env and cache.TRACE in env else {}
        steps = [(job.command, env),
                 *((command, dict(step, **traced)) for command, step in job.then)]
        with stdout_path.open('wb') as stdout, stderr_path.open('wb') as stderr:
            for command, step_env in steps:
                with self.lock:
                    if self.stopping:
                        raise KeyboardInterrupt
                    if job.name not in self.started:
                        print('Checking the unit tests...' if job.name == UNIT
                              else f'Checking {job.name}...', flush=True)
                        self.started[job.name] = time.time_ns()
                    process = subprocess.Popen(command, cwd=self.root, env=step_env,
                                               stdout=stdout, stderr=stderr,
                                               start_new_session=True, pass_fds=self.lease)
                    self.live.add(process)
                try:
                    code = process.wait()
                finally:
                    with self.lock:
                        self.live.discard(process)
                if code != 0:
                    return code
        return 0

    def stop(self) -> None:
        """Start no more jobs and end every live one with its children,
        the loader process's included."""
        with self.lock:
            self.stopping = True
            live = list(self.live)
            forked = list(self.forked)
        for signal_number in (signal.SIGTERM, signal.SIGKILL):
            for pid in forked:
                zygote.end(pid, signal_number)
            for process in live:
                if process.poll() is None:
                    with contextlib.suppress(ProcessLookupError, PermissionError):
                        os.killpg(process.pid, signal_number)
            for process in live:
                with contextlib.suppress(subprocess.TimeoutExpired):
                    process.wait(timeout=5)
        if self.forks is not None:
            self.forks.loader.stop()

    def all(self, jobs: list[Job], limit: int,
            done: Callable[[Job, int | None, str | None], bool]) -> None:
        """Run every job, at most `limit` at once and their `weight` within
        `budget` (a job too heavy for it runs alone), each once the jobs it
        names in `after` have ended. During a rebuild, chain steps and unit
        tests go first, in their original order. `done(job,
        exit code, error)` runs in this thread as each one ends and says
        whether it passed. A job whose `after` names one that failed is
        not run: every job it waits for is a build it would read, so it
        ends at once with the error `not run` (plan/261104-2045/D6). A
        wait only for order (`order_only`) runs it all the same."""
        pending = list(jobs)
        if any(job.chain for job in pending):
            pending.sort(key=lambda job: not (job.chain or job.name == UNIT))
        ended: set[str] = set()
        failed: set[str] = set()
        running: dict[Future[int], Job] = {}
        with ThreadPoolExecutor(max_workers=limit) as executor:
            try:
                while pending or running:
                    moved = True
                    while moved:
                        moved = False
                        for job in list(pending):
                            if len(running) >= limit:
                                break
                            if not all(name in ended for name in job.after):
                                continue
                            if self.budget is not None and running and self.weight(job) + sum(
                                    map(self.weight, running.values())) > self.budget:
                                # Let running checks free enough memory for the build.
                                # New light checks could keep its whole subtree waiting.
                                if job.chain:
                                    break
                                continue  # a lighter one may fit
                            pending.remove(job)
                            broken = [name for name in job.after if name in failed
                                      and not order_only(job.name, name)]
                            if broken:
                                ended.add(job.name)
                                failed.add(job.name)
                                done(job, None, f'not run: {broken[0]} failed')
                                moved = True
                            else:
                                running[executor.submit(self.run, job)] = job
                    if not running:
                        if not pending:
                            break
                        raise ValueError('unsatisfiable job order: '
                                         + ', '.join(job.name for job in pending))
                    finished, _ = wait(running, return_when=FIRST_COMPLETED)
                    for future in finished:
                        job = running.pop(future)
                        ended.add(job.name)
                        try:
                            code: int | None = future.result()
                            error: str | None = None
                        except OSError as failure:
                            code, error = None, str(failure)
                        if not done(job, code, error):
                            failed.add(job.name)
            except BaseException:
                self.stop()
                raise


def logs(out: Path, name: str) -> tuple[Path, Path]:
    """A job's stdout and stderr logs in the receipt directory."""
    return out / f'{name}.stdout.log', out / f'{name}.stderr.log'


def check_environment(env: dict[str, str]) -> dict[str, str]:
    """Run with the same locale and terminal in every session. Keep the
    tool search order, dropping Codex's session and release helpers."""
    env.update(LC_ALL='C.UTF-8', TERM='dumb', NO_COLOR='1')
    env.pop('LC_CTYPE', None)
    env.pop(cache.TRACE, None)
    if 'PATH' in env:
        helpers = re.compile(r'/arg0-[^/]+/codex-arg0[^/]*$|/(?:\.codex|@openai/codex)/.*/codex-path$')
        paths = (part for part in env['PATH'].split(os.pathsep) if not helpers.search(part))
        env['PATH'] = os.pathsep.join(dict.fromkeys(paths))
    return env


def jobs_for(active: dict[str, list[str]], tests: list[str] | None,
             times: dict[str, float] | None = None) -> list[Job]:
    """The run's jobs: `align` first, the unit tests (without git's hook
    variables, `without_git_env`) and the `BESIDE_ALIGN` checks beside it,
    every other check after it. With `times` (`past_times`), the jobs after
    `align` go longest first, a job never timed before any timed one;
    otherwise, and among equals, in `active` order. The checks run without
    the cyclic garbage collector (`NO_GC`)."""
    first = [name for name in active if name == 'align']
    checks = check_environment(dict(os.environ, **{NO_GC: '1'}))
    jobs = [Job(name, active[name], checks, ()) for name in first]
    if tests is not None:
        tested = check_environment(without_git_env())
        tested.pop(NO_GC, None)
        jobs.append(Job(UNIT, tests, tested, ()))
    jobs += [Job(name, command, checks, after_of(name, active))
             for name, command in active.items() if name != 'align']
    if times is not None:
        head, rest = jobs[:len(first)], jobs[len(first):]
        jobs = head + sorted(rest, key=lambda job: -times.get(job.name, float('inf')))
    return jobs


# How many of the newest receipts `past_times` reads.
PAST_RECEIPTS = 20


def past_times(layout: Tree, layer: str) -> dict[str, float]:
    """Each job's wall time in the newest receipt where it executed (a
    reused row has none), from the layer's last `PAST_RECEIPTS`
    receipts; a damaged receipt is skipped. Not the last receipt alone,
    which times only what a warm run executed, and not a hand-kept order,
    which goes stale."""
    base = receipts(layout, layer)
    found: dict[str, float] = {}
    try:
        directories = sorted((p for p in base.iterdir() if p.is_dir()), reverse=True)
    except OSError:
        return found
    for directory in directories[:PAST_RECEIPTS]:
        try:
            receipt = json.loads((directory / 'receipt.json').read_text())
            rows = [*receipt['checks'], {'name': UNIT, **receipt.get('unit_tests', {})}]
            for row in rows:
                seconds = row.get('seconds')
                if isinstance(seconds, (int, float)) and row.get('reused_from') is None:
                    found.setdefault(row['name'], float(seconds))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return found


# The shown tail of a failed rebuild step's log.
SHOWN_LINES = 30


class Rebuild:
    """The run's build jobs as the recorded rebuild of its mod layers
    (plan/261104-2045/D6, I3; plan/261104-1800/D1; plan/261105-0615/D3).
    The run's jobs that run a step of tools/voice/rebuild.py#steps (the
    parent's `align` and `build`, each mod layer's `mod-source`, `build`
    and `pack`) are the two chains, one for both entries. The run
    holds the build lock throughout (tools/build/lock.py, `execute`), so
    no other build writes beside them, and it reads which layers' records
    and plugin files are stale under it. Each of those jobs runs as a step
    of the build (`lock.held_env`), one the chain skips or does not plan
    too.

    A product whose record holds is not built again: a layer's `build`
    passes unrun (`Job.skip`) while its records are current, and its
    `pack` while its plugin file is. A layer whose pack is no job of the
    run has only its records rebuilt: no check of the run reads its plugin
    file (`after_of`). For the stale ones, the chain's jobs
    are the rebuild's steps (`Job.chain`): they record what they read
    from their chain's start, and each layer's `build` and `pack` then seal
    and check their records in one process. The records' chain
    starts at launch with the parent's alignment; the plugin chain, the
    parent's plugin build and the packs, takes its start as its first job
    starts (`prepare`), once the parent is aligned, since that build reads
    the English dumps the alignment writes and no trace of the plugin chain
    holds their writer. The pack waits for both chains (`after_of`). Every check that reads the built records
    waits for `build`, one that reads the plugin file for `pack` too, and
    none runs after a failed one (`Pool.all`). Only a mod layer whose
    `build` job runs the chain's generation takes part, so a test's
    stand-in command builds nothing here.

    A layer on a mod parent (`mod_parent`) reads what its parent's chains
    write, so its records and its plugin file are each a chain of their
    own, with no parent step: their jobs wait for the parent's
    (`after_of`), and each chain's start is taken as its first job starts
    (`prepare`), after the parent's last write. One shared start would
    make the child's seal see its parent's products change during its own
    chain (plan/261126-1044/D2)."""

    def __init__(self, layout: Tree, active: dict[str, list[str]]) -> None:
        from tools.build import record
        from tools.voice import rebuild
        self.layout = layout
        # The run's mod layers built by the chain, those whose records and
        # whose plugin files are stale with why, and the chain's jobs not
        # yet ended.
        self.layers: list[str] = []
        self.stale: dict[str, str] = {}
        self.unpacked: dict[str, str] = {}
        self.pending: set[str] = set()
        self.failed = False
        self.began: int | None = None
        self.seconds: float | None = None
        # Each chain job's chain, the folder it records into and the
        # commands its `then` runs (a seal with --check); each chain's
        # start once taken; the chain jobs whose start is taken at launch.
        self.planned: dict[str, tuple[str, Path | None, list[list[str]]]] = {}
        self.starts: dict[str, int] = {}
        self.lazy: set[str] = set()
        self.guard = threading.Lock()
        self.deep: list[str] = []
        for name, command in active.items():
            layer, sep, base = name.rpartition(SEP)
            if (sep and base == 'build' and layer in layout.layers
                    and layout.layer(layer).mod is not None
                    and command in [step[0] for step in rebuild.steps(layout, [layer], Path())]):
                self.layers.append(layer)
        if not self.layers:
            return
        self.deep = [layer for layer in self.layers if mod_parent(layout, layer) is not None]
        shallow = [layer for layer in self.layers if layer not in self.deep]
        commands = [step[0] for step in rebuild.steps(layout, shallow, Path(), shallow)]
        for layer in self.deep:
            commands += [step[0] for step in rebuild.steps(layout, [layer], Path(), [layer],
                                                           with_parents=False)]
        self.pending = {name for name, command in active.items() if command in commands}
        # Only a layer whose pack is a job of the run has its plugin file
        # made here: a run that reads only a layer's records (a mod layer's
        # run over a layer its `load-order` reads, `alone`) leaves the
        # plugin file to the runs that pack it.
        packs = [layer for layer in self.layers if f'{layer}{SEP}{PACK}' in active]
        with record.one_load():
            self.stale = rebuild.why_stale(layout, self.layers)
            self.unpacked = rebuild.why_stale(layout, packs, record.PLUGIN)
            # A shared input can also invalidate a game outside this run.
            # Only linkmap knows whether any row needs that game.
            if self.stale:
                outside = [name.rpartition(SEP)[0] for name in active
                           if base_name(name) == LINKMAP_BELOW]
                stale = rebuild.why_stale(layout, outside)
                for head in sorted({layout.head(layer) for layer in stale}):
                    print(f'The {head} set has stale records. If linkmap needs them, run '
                          f'`just build-records {head}` before retrying.', flush=True)

    def plan(self, steps: list[tuple[list[str], list[str], Path | None]],
             by_command: dict[tuple[str, ...], str], chain: Callable[[str], str]) -> None:
        """Note each step's job, its chain (`chain` of the job's name) and
        its trace folder, and each seal as the `then` of the job before it."""
        last: str | None = None
        for command, _waiting, traced in steps:
            if traced is not None:
                traced.mkdir(parents=True, exist_ok=True)
            name = by_command.get(tuple(command))
            if name is not None:
                self.planned[name] = (chain(name), traced, [])
                last = name
                continue
            # A step no job of the run makes, a seal: the job of the
            # step before it, the layer's generation or pack, runs it
            # last, then checks the record it sealed.
            if last is None or traced is not None:
                raise ValueError(f'the rebuild step `{" ".join(command)}` is no job of '
                                 'the run, nor a seal after one')
            self.planned[last][2].append([*command, '--check'])

    def filled(self, job: Job, started: int) -> Job:
        """A chain job with its chain's start in its environment and its
        `then` steps'."""
        from tools.voice import rebuild
        _chain, traced, seals = self.planned[job.name]
        base = job.env or os.environ
        after = rebuild.step_env(base, started, None)
        return replace(job, env=rebuild.step_env(base, started, traced), chain=True,
                       then=tuple((command, after) for command in seals))

    def rebuilt(self) -> list[str]:
        """The layers the run rebuilds, in run order: those whose records
        are stale, or whose plugin file is and is packed here."""
        return [layer for layer in self.layers if layer in self.stale or layer in self.unpacked]

    def jobs(self, jobs: list[Job]) -> list[Job]:
        """The run's jobs, those of the chains made their steps (class doc)."""
        if not self.layers:
            return jobs
        from tools.build import outputs, record
        from tools.voice import rebuild
        current = {f'{layer}{SEP}build' for layer in self.layers if layer not in self.stale}
        packed = {f'{layer}{SEP}{PACK}' for layer in self.layers if layer not in self.unpacked}
        by_command = {tuple(job.command): job.name for job in jobs
                      if job.name in self.pending}
        for layer in self.rebuilt():
            print(f'rebuilding {layer}: {self.unpacked.get(layer) or self.stale[layer]}',
                  flush=True)
        # Before any chain's start (tools/mods/source.py#dump_each).
        mod_source.dump_each(self.layout, self.rebuilt())
        shallow = [layer for layer in self.rebuilt() if layer not in self.deep]
        if shallow:
            self.starts[''] = outputs.clock_ns(self.layout.tmp(shallow[0]))
            traces = record.begin(self.layout, shallow[0])
            # The plugin chain (the parent's build and each pack) takes its
            # start as its first job starts, after `align`, which the
            # records' chain runs: a cold run's `align` writes the English
            # dumps and their parse cache, which the parent's build reads.
            self.plan(rebuild.steps(self.layout, [layer for layer in shallow
                                                  if layer in self.stale], traces,
                                    [layer for layer in shallow if layer in self.unpacked]),
                      by_command, lambda name: PLUGIN_CHAIN
                      if name == 'build' or base_name(name) == PACK else '')
        for layer in self.rebuilt():
            if layer in self.deep:
                traces = record.begin(self.layout, layer)
                self.plan(rebuild.steps(self.layout, [layer] if layer in self.stale else [],
                                        traces, [layer] if layer in self.unpacked else [],
                                        with_parents=False),
                          by_command, lambda name: name if base_name(name) == PACK
                          else f'{name.rpartition(SEP)[0]}{SEP}build')
        self.began = time.time_ns()
        out: list[Job] = []
        for job in jobs:
            if job.name in current:
                job = replace(job, skip='its build record holds, so it is not built again')
            elif job.name in packed:
                job = replace(job, skip="its plugin file's record holds, so it is not packed "
                              'again')
            elif job.name in self.planned:
                chain = self.planned[job.name][0]
                if chain in self.starts:
                    job = self.filled(job, self.starts[chain])
                else:
                    job = replace(job, chain=True)
                    self.lazy.add(job.name)
            elif job.name in self.pending:
                # A parent step no chain plans runs all the same, as a
                # step of the build (class doc).
                job = replace(job, env=lock.held_env(job.env or os.environ))
            out.append(job)
        return out

    def prepare(self, job: Job) -> Job:
        """The job as it starts: a chain job whose chain starts at launch
        (class doc) takes the chain's start, which the chain's first job
        to start takes."""
        if job.name not in self.lazy:
            return job
        from tools.build import outputs
        chain = self.planned[job.name][0]
        with self.guard:
            if chain not in self.starts:
                self.starts[chain] = outputs.clock_ns(
                    self.layout.tmp(job.name.rpartition(SEP)[0] or self.rebuilt()[0]))
            started = self.starts[chain]
        return self.filled(job, started)

    def ended(self, name: str, passed: bool) -> None:
        """Note a job's end; once the chain's last job ends, say how long
        the rebuild took."""
        if name not in self.pending:
            return
        self.pending.discard(name)
        self.failed = self.failed or not passed
        if self.pending:
            return
        if self.rebuilt() and not self.failed and self.began is not None:
            self.seconds = round((time.time_ns() - self.began) / 1e9, 1)
            print(f"rebuilt {', '.join(self.rebuilt())} in {self.seconds}s", flush=True)

    def receipt(self) -> JsonObject:
        """What the receipt keeps of the rebuild: the layers whose records
        and whose plugin files were stale, with why."""
        return {'layers': self.layers, 'stale': self.stale, 'unpacked': self.unpacked,
                'seconds': self.seconds}


def tail(path: Path, count: int) -> list[str]:
    """A log's last `count` lines."""
    try:
        return path.read_text().rstrip().splitlines()[-count:]
    except (OSError, ValueError):
        return []


def cache_dir(layout: Tree, layer: str) -> Path:
    """Where the layer's reusable check results live (tools/checks/cache.py)."""
    return layout.tmp(layer) / 'checks-cache'


def code_digests(layout: Tree) -> Path:
    """Where every layer's runs keep the code digests they took, by the
    bytes they took them of (tools/checks/cache.py#Hashes.code)."""
    return cache_dir(layout, layout.root_id) / 'code-digests.memo'


def below_unsealed(layout: Tree, name: str, entry: JsonObject) -> str | None:
    """Why a saved result of a mod layer's check that wrote the layer's
    below record (tools/build/record.py#seal_check) must run again: the
    record it left cannot vouch. Reused, it would leave every later parent
    run computing that game itself (tools/links/linkmap.py#needed_below);
    run again, the check seals the record afresh. None otherwise."""
    from tools.build import record
    layer, sep, _base = name.rpartition(SEP)
    if not sep or layer not in layout.layers:
        return None
    path = record.record_path(layout, layer, record.BELOW)
    if cache.relative(layout.root, str(path)) not in entry.get('outputs', {}):
        return None
    found = record.load(path)
    problem = None if found is None else found.get('problem')
    return None if not problem else f'its below record cannot vouch: {problem}'


def declared_outputs(layout: Tree, layer: str, name: str) -> set[str]:
    """Files a check writes out of its traces' sight, which its key then
    holds as outputs: `align`'s tes3conv dumps and the products it may leave
    in place; a build's plugins, archive
    and companion files and the assets the `bsa` recipe stages (written by
    tes3conv, rsync and the archive tool from the recipe's shell), with
    their copies under OPENMW_DATA, and the joined plugins it may leave in
    place; each layer's errata the tes3conv
    tools/build/errata.py#build starts writes; a mod layer's dump of
    its source and its plugin (tools/mods/source.py#tes3conv)."""
    own, _, check = name.rpartition(SEP)
    if own and check == 'mod-source':
        try:
            sha = mod_source.pin_of(layout, own).sha256
        except (OSError, ValueError):
            return set()
        return {str(mod_source.dump_path(layout, own, sha))}
    if own and check == PACK:
        plugin = layout.layer(own).mod
        return {str(layout.out(own) / plugin)} if plugin else set()
    if check == ERRATA_BUILD:
        # Core's run's, or a set head's, which writes core's and those of
        # the bundle's layers it loads too (plan/261126-1044/FU9).
        from tools.build.errata import errata_layers
        base = layout.translation(own or layer)
        return {str(layout.out(item.id) / f'{stem}.esp')
                for item in [layout.layer(base), *errata_layers(layout, own or layer)]
                if (stem := layout.errata_plugin(item.id)) is not None}
    if own:
        return set()
    if check == 'align':
        # Its products too, of the layer it aligns (`alone`): a run leaves
        # one whose bytes are there already unwritten
        # (tools/tree/align.py#publish), so no trace holds it.
        from tools.tree import align
        aligned = str(layout.aligned(layout.translation(layer)))
        return ({str(layout.english(master)) for master in layout.masters(layer)}
                | {align.product_path(aligned, name) for name in align.PRODUCTS})
    if check != 'build':
        return set()
    # A mod layer's set alone builds the translation layer it builds on
    # (`commands_for`).
    built = layout.translation(layer)
    out = layout.out(built)
    # The files the build makes by name, never what else lies in the out
    # folder: the errata build writes there too (TOOL-0684, TOOL-0687).
    stems = [folder.name for folder in layout.plugin_dirs(built)]
    names = [f'{stem}{suffix}' for stem in stems for suffix in ('.esp', *companions.SUFFIXES)]
    names.append(f'{layout.layer(built).release}.bsa')
    found = {str(out / name) for name in names}
    install = os.environ.get('OPENMW_DATA')
    if install:  # justfile#build copies the plugins, archive and companion files
        found |= {os.path.join(install, name) for name in names}
    found |= {str(p) for p in (layout.tmp(built) / 'bsa-data').rglob('*') if p.is_file()}
    # The joined plugins: a build leaves one whose bytes are there already
    # unwritten (tools/build/outputs.py#plugins), so no trace holds it.
    found |= {str(layout.tmp(built) / f'{stem}.json') for stem in stems}
    return found


def execute(layout: Tree, layer: str, out: Path,
            commands: dict[str, list[str]] | None = None,
            tests: list[str] | None = None, reuse: bool = False,
            fork: bool = False, origin: Path | None = None,
            lease: tuple[int, ...] = ()) -> JsonObject:
    """New directory only. Failures retain logs; an interrupted receipt never passes.

    `origin` is the checkout the tree under `layout.root` is a snapshot of
    (`run_in_snapshot`): the receipt names it as its root, so `inspect`
    there holds the receipt against that checkout's files, and its
    baseline is a receipt of that checkout, named by its path there.

    `tests` is the unit-test command a full run (`main`) passes; the receipt
    then vouches for the tests too. The checks run side by side (`jobs_for`,
    at most `workers()` at once), but the receipt lists them in `commands`
    order. The receipt records the tree it verified (`worktree_tree`, only
    when the working tree did not move during the run) and the outside
    inputs (`fingerprint`); a run saves cache entries only when neither
    moved.

    With `reuse`, a check whose saved entry still holds is not run: its
    logs come from the run that executed it, named in its row's
    `reused_from` (tools/checks/cache.py states the invariant). Every
    executed check that passed saves an entry at the end of a run whose
    tree, inputs and fingerprint did not move.

    With `fork`, the checks that can run in the loader process do
    (`Forks`, tools/checks/zygote.py), sharing one parse of the plugin
    tree and the English dumps.

    The whole run holds the build lock, waiting for it, with its mark in
    the environment of every job (tools/build/lock.py#holding): no other
    build or run writes `tmp/` or `out/` while the checks read them. A
    snapshot's run takes none: its caller (`main`) holds it already.

    Every process of the run compiles into one byte code folder of the
    run's own (tools/checks/cache.py#private_byte_code)."""
    with (lock.holding(layout, lambda text: print(text, flush=True)),
          cache.private_byte_code()):
        return execute_held(layout, layer, out, commands, tests, reuse, fork, origin, lease)


def deferred_checks(root: Path) -> set[str]:
    """Integration checks left to the full run for a translation edit.

    A snapshot commit has the checkout's HEAD as its parent. Read both
    sides of a rename. Without that comparison keep every check.
    """
    try:
        paths = nul_paths(git(root, 'diff', '--no-renames', '--name-only', '-z',
                              'HEAD^', 'HEAD', '--'))
    except (OSError, UnicodeError, subprocess.CalledProcessError):
        return set()
    deferred = {LINK_ORACLE, MERGE_ORDER, 'load-order', 'layer-clash', SCRIPT_COMPILE}
    text = {PARTS[key].path.split('/')[0] for key in
            ('plugins', 'terms', 'characters', 'ini', 'links')}
    for path in paths:
        if path.startswith(('docs/', 'tests/')) or path.endswith('.md'):
            continue
        parts = PurePosixPath(path).parts
        if len(parts) < 3 or parts[0] != LAYERS_DIR:
            return set()
        relative = '/'.join(parts[2:])
        if relative == PARTS['player-sex-reviewed'].path:
            continue
        if parts[2] not in text | {KEEP_DIR}:
            return set()
        if relative == PARTS['clash-keep'].path:
            deferred.discard('layer-clash')
        # Dialogue result scripts can include nested translated literals.
        if parts[2] == PARTS['plugins'].path and ('Dialogue' in path or path.endswith('Script.json')):
            deferred.discard(SCRIPT_COMPILE)
    return deferred


def execute_held(layout: Tree, layer: str, out: Path,
                 commands: dict[str, list[str]] | None, tests: list[str] | None,
                 reuse: bool, fork: bool, origin: Path | None,
                 lease: tuple[int, ...]) -> JsonObject:
    """`execute`, the build lock held."""
    root = layout.root
    active = commands if commands is not None else commands_for(layer)
    deferred = deferred_checks(root) if reuse and origin is not None else set()
    skipped = [name for name in active if base_name(name) in deferred]
    if skipped:
        active = {name: cmd for name, cmd in active.items() if base_name(name) not in deferred}
        print(f'Quick run defers {len(skipped)} checks to just check: '
              + ', '.join(sorted({base_name(name) for name in skipped})), flush=True)
    out.mkdir(parents=True, exist_ok=False)
    start = scan(layout, layer)
    receipt: JsonObject = {'version': 1, 'root': str(origin or root), 'layer': layer,
               'status': 'running',
               'started': datetime.now(timezone.utc).isoformat(),
               'basis': start.digests,
               'selection': {'mode': 'quick' if skipped else 'full',
                             'checks': list(active), 'skipped': skipped},
               'tree': None, 'fingerprint': None, 'checks': [], 'passed': False}
    if origin is not None:
        receipt['snapshot'] = str(root)
    save(out / 'receipt.json', receipt)
    rebuilding: Rebuild | None = None
    try:
        tree_before = worktree_tree(root)
        receipt['fingerprint'] = fingerprint(layout, layer)
        # HEAD and the receipts are the checkout's: a snapshot's HEAD is the
        # commit of the tree it checks, whose parent is the checkout's HEAD,
        # and its receipt folder is a link that may later point elsewhere.
        home = receipts(layout, layer)
        if origin is not None:
            home = origin / home.relative_to(root)
        baseline = since.find(home, since.head_trees(origin or root))
        receipt['baseline'] = None if baseline is None else {
            'commit': baseline.label, 'receipt': str(baseline.folder)}
        print(f'baseline: {baseline.label}, {baseline.folder}' if baseline is not None
              else f'baseline: none; no receipt holds HEAD or its last {since.DEPTH - 1} '
              'parents', flush=True)
        rows: dict[str, JsonObject] = {}
        for name, command in active.items():
            rows[name] = {'name': name, 'command': command, 'status': 'pending',
                          'exit_code': None, 'passed': False, 'reused_from': None}
            receipt['checks'].append(rows[name])
        if tests is not None:
            receipt['unit_tests'] = {'command': tests, 'exit_code': None, 'passed': False,
                                     'reused_from': None}
        rebuilding = Rebuild(layout, active)
        planned = jobs_for(active, tests, past_times(layout, layer))
        # The loader's environment is the checks', never a chain step's,
        # whose trace folder would hold the loader as a process of the chain.
        checks_env = next((job.env for job in planned if job.name != UNIT and job.env), None)
        jobs = rebuilding.jobs(planned)
        envs = {job.name: dict(os.environ if job.env is None else job.env) for job in jobs}
        layer_store = cache_dir(layout, layer)
        unit_store = cache_dir(layout, layout.root_id)
        hashes = cache.Hashes(root, start.digests, regular=start.regular,
                              codes=code_digests(layout))
        # Each looked-up job's (source receipt or None, why), written by the
        # worker threads and copied into its row by `done` in this thread.
        looked: dict[str, tuple[str | None, str]] = {}
        # Each reused job's entry, as its lookup read it, for `races`.
        entries: dict[str, JsonObject] = {}

        def reused(job: Job) -> int | None:
            """Put a saved result in the job's logs when its entry holds;
            the exit code it saved, or None."""
            if not reuse or not (job.name in rows or job.name == UNIT):
                return None
            store = unit_store if job.name == UNIT else layer_store
            key = unit_fingerprint(receipt) if job.name == UNIT else receipt['fingerprint']
            entry, why = cache.lookup(store, job.name, job.command, key,
                                      envs[job.name], root, hashes)
            unsealed = None if entry is None else below_unsealed(layout, job.name, entry)
            if unsealed is not None:
                entry, why = None, unsealed
            if entry is not None:
                entries[job.name] = entry
                for source, target in zip(cache.logs(store, job.name), logs(out, job.name)):
                    shutil.copyfile(source, target)
            looked[job.name] = (None if entry is None else entry['receipt'], why)
            return None if entry is None else int(entry['exit_code'])

        def done(job: Job, code: int | None, error: str | None) -> bool:
            stdout_path, stderr_path = logs(out, job.name)
            if job.name == UNIT:
                row = receipt['unit_tests']
                row['exit_code'] = code
                row['passed'] = code == 0
                if error is not None:
                    row['error'] = error
                if job.name in looked:
                    row['reused_from'], row['cache'] = looked[job.name]
                if row['reused_from'] is None:
                    row['seconds'] = pool.seconds(job.name)
                    if not row['passed']:
                        cache.drop(unit_store, UNIT)  # a failing result is never reused
                row['logs'] = {p.name: sha(p) for p in (stdout_path, stderr_path) if p.exists()}
                print(f"unit tests: {'passed' if row['passed'] else 'failed'}"
                      + (f" (reused from {row['reused_from']})" if row['reused_from'] else ''),
                      flush=True)
                return bool(row['passed'])
            row = rows[job.name]
            row['exit_code'] = code
            if job.name in looked:
                row['reused_from'], row['cache'] = looked[job.name]
            if job.skip is not None:
                row['current'] = job.skip
            draft = is_draft(layout, job.name)
            try:
                if error is not None:
                    row['error'] = error
                elif code != 0 and (not draft or base_name(job.name) in EXIT_ONLY):
                    row['error'] = f'command exited {code}'
                else:
                    row['metrics'], row['passed'] = metrics(
                        job.name, stdout_path.read_text(), stderr_path.read_text())
                    if draft:
                        # Counted, not gated: the summary parsed, so the check ran.
                        row['draft'] = row['passed'] = True
                    elif not row['passed']:
                        row['error'] = 'required threshold exceeded'
            except (OSError, ValueError, KeyError, TypeError) as failure:
                row['error'] = str(failure)
            row['status'] = ('draft' if row.get('draft') else 'passed') if row['passed'] \
                else 'failed'
            if row['reused_from'] is None:
                row['seconds'] = pool.seconds(job.name)
            row['logs'] = {p.name: sha(p) for p in (stdout_path, stderr_path) if p.exists()}
            shown = row.get('metrics', row.get('error', ''))
            if baseline is not None and 'metrics' in row:
                shown = since.annotate(row['metrics'], baseline.rows.get(job.name),
                                       baseline.label)
            print(f"{job.name}: {row['status']} {shown}", flush=True)
            if job.name == 'sizes' and 'metrics' in row and over_caps(row['metrics']):
                print(f'  size warning: see {stdout_path}', flush=True)
            if baseline is not None:
                for line in since.changes(job.name, out, row, baseline):
                    print(line, flush=True)
            if not row['passed'] and stdout_path.exists():
                try:
                    stdout = stdout_path.read_text()
                except (OSError, ValueError):
                    stdout = ''
                # The slot may point at a different checkout by the time
                # the reader follows a failure's log path.
                shown_logs = logs(out.resolve(), job.name)
                for line in failure_lines(job.name, row, *shown_logs, stdout):
                    print(line, flush=True)
                if job.chain:  # the build's own error, which every check after it waits on
                    for line in tail(stderr_path, SHOWN_LINES) or tail(stdout_path, SHOWN_LINES):
                        print(f'  {line}', flush=True)
            assert rebuilding is not None
            rebuilding.ended(job.name, bool(row['passed']))
            return bool(row['passed'])

        forks = Forks(root, layer, checks_env or dict(os.environ), out, lease) if fork else None
        pool = Pool(root, out, reused, forks, lease)
        pool.drafts = frozenset(name for name in active if is_draft(layout, name))
        weights = {job.name: weight(layout, job.name) for job in jobs}
        pool.weight, pool.budget = lambda job: weights[job.name], budget()
        pool.prepare = rebuilding.prepare
        pool.sample = lambda job: cache.sampled(job.name, root, envs[job.name], job.command)
        pool.complete = lambda job: cache.completed(
            out / 'trace' / job.name, declared_outputs(layout, layer, job.name), hashes.file)
        try:
            pool.all(jobs, workers(), done)
        finally:
            if forks is not None:
                forks.loader.stop()
            hashes.save_codes()
        # A check that raced another job fails, cached run or not: its
        # result hung on timing.
        for name, lines in races(layout, out, rows, pool, jobs, entries).items():
            row = rows[name]
            row['raced'] = lines
            if row['passed']:
                row.pop('draft', None)
                row['passed'], row['status'], row['error'] = False, 'failed', '; '.join(lines)
            cache.drop(layer_store, name)
            for line in lines:
                print(line, flush=True)
        if rebuilding.layers:
            receipt['rebuild'] = rebuilding.receipt()
        try:
            receipt['ratchet'] = ratchets(layout, layer, receipt)
        except (OSError, ValueError) as error:
            receipt['ratchet'] = {'rows': [], 'problems': [f'ratchet: {error}'],
                                  'passed': False}
        for problem in receipt['ratchet']['problems']:
            print(problem, flush=True)
        after = scan(layout, layer, start)
        receipt['changed_inputs'] = start.changed(after, entries.values())
        receipt['changed_inputs'] += hashes.changed_programs(
            {n: envs[n].get('PATH') for n in entries})
        receipt['passed'] = (all(r['passed'] for r in receipt['checks'])
                             and receipt.get('unit_tests', {'passed': True})['passed']
                             and receipt['ratchet']['passed']
                             and not receipt['changed_inputs'])
        if tree_before is not None and worktree_tree(root) == tree_before:
            receipt['tree'] = tree_before
        if (receipt['tree'] is not None and not receipt['changed_inputs']
                and fingerprint(layout, layer) == receipt['fingerprint']):
            remember(layout, layer, out, receipt, rows, pool, jobs, envs, after)
            remember_units(layout, layer, out, receipt, pool, envs, after)
        receipt['status'] = 'passed' if receipt['passed'] else 'failed'
    except BaseException:
        receipt['status'] = 'interrupted'
        save(out / 'receipt.json', receipt)
        raise
    finally:
        shutil.rmtree(out / 'trace', ignore_errors=True)
    receipt['finished'] = datetime.now(timezone.utc).isoformat()
    save(out / 'receipt.json', receipt)
    return receipt


def remember(layout: Tree, layer: str, out: Path, receipt: JsonObject,
             rows: dict[str, JsonObject], pool: Pool, jobs: list[Job],
             envs: dict[str, dict[str, str]], basis_now: Scan) -> None:
    """Save an entry for every check that executed and passed, from its
    trace; a row records why it saved none. A check that raced another
    job (`races`) has failed, so it saves none."""
    root = layout.root
    store = cache_dir(layout, layer)
    hashes = cache.Hashes(root, basis_now.digests, still=True, regular=basis_now.regular,
                          codes=code_digests(layout))
    chained = {job.name for job in jobs if job.chain}
    for name, row in rows.items():
        if row['reused_from'] is not None or not row['passed'] or name not in pool.started:
            continue
        if name in chained:
            row['stored'] = ('a step of the recorded rebuild: its key would hold the chain\'s '
                             'start and trace folder')
            continue
        manifest = cache.manifest(name, out / 'trace' / name, root, pool.started[name],
                                  set(basis_now.digests), declared_outputs(layout, layer, name),
                                  pool.outputs.get(name), hashes.file)
        if isinstance(manifest, str):
            row['stored'] = manifest
            continue
        inputs = pool.samples.get(name)
        why = cache.blocked(envs[name])
        if why is not None or inputs is None:
            row['stored'] = why or ('the declared inputs or programs moved while the check '
                                    'ran, or could not be read')
            continue
        try:
            cache.store(store, name, row['command'], manifest, receipt['fingerprint'],
                        envs[name], root, hashes, out.name, *logs(out, name), inputs=inputs,
                        exit_code=row['exit_code'])
            row['stored'] = True
        except (OSError, subprocess.CalledProcessError) as error:
            cache.drop(store, name)
            row['stored'] = f'not saved: {error}'
    hashes.save_codes()


# What `cache.Hashes.file` gives for an output that is no file now: gone,
# or a folder the job made (often one that was there already).
GONE_OR_FOLDER: frozenset[str | None] = frozenset({None, 'dir'})


def races(layout: Tree, out: Path, rows: dict[str, JsonObject], pool: Pool,
          jobs: list[Job], entries: dict[str, JsonObject]) -> dict[str, list[str]]:
    """Each check that read a file another job of the run writes, though
    it does not wait for that job (`after_of`, its jobs' jobs included),
    with a line per such writer: what it read hung on timing. A probe of
    the file, or a read of its status, counts as a read; a folder a job
    made (`GONE_OR_FOLDER`) is no file it wrote. The test
    reads the traces, and a reused job's saved entry (`entries`), so a
    missing wait shows whether or not the run may use the cache
    (TOOL-0853). A writer that cannot vouch for itself still wrote: what
    it left at its end (TOOL-0837). A step of the recorded rebuild is a
    writer only: its seal fails when an input of its chain changed during
    the chain, and the seal's own read of a sibling's record
    (tools/build/record.py#reusable) changes no digest it writes."""
    root = layout.root
    chained = {job.name for job in jobs if job.chain}
    reads: dict[str, set[str]] = {}
    written: dict[str, set[str]] = {}
    for name, row in rows.items():
        if row['reused_from'] is not None and name in entries:
            entry = entries[name]
            reads[name] = set(entry['files']).union(entry['probes'], entry['stats'])
            written[name] = {p for p, sha in entry['outputs'].items() if sha not in GONE_OR_FOLDER}
        elif name in pool.started:
            if name not in chained:
                reads[name] = {cache.relative(root, p)
                               for p in cache.traced_reads(out / 'trace' / name)}
            written[name] = {cache.relative(root, p)
                             for p, sha in (pool.outputs.get(name) or {}).items()
                             if sha not in GONE_OR_FOLDER}
    after = {job.name: set(job.after) for job in jobs}
    for name in after:
        pending = list(after[name])
        while pending:
            for more in after.get(pending.pop(), set()) - after[name]:
                after[name].add(more)
                pending.append(more)
    found: dict[str, list[str]] = {}
    writers = sorted((name, paths) for name, paths in written.items() if paths)
    for name, read in reads.items():
        # Every such writer, so one run shows each missing wait.
        for other, paths in writers:
            if other == name or other in after.get(name, ()):
                continue
            shared = read & paths
            if not shared:
                continue
            first = min(shared, key=lambda path: os.path.join(str(root), path))
            more = f' and {len(shared) - 1} more of its files' if len(shared) > 1 else ''
            found.setdefault(name, []).append(
                f'{name} read {first}{more}, which {other} '
                'writes, without waiting for it; add the wait in '
                'tools/checks/runner.py#after_of')
    return found


def unit_fingerprint(receipt: JsonObject) -> JsonObject:
    # The run's sources cover only the selected layers. The suite keys
    # every layer's sources directly (tools/checks/cache.py#layer_files).
    return {k: v for k, v in receipt['fingerprint'].items() if k != 'sources'}


def remember_units(layout: Tree, layer: str, out: Path, receipt: JsonObject, pool: Pool,
                   envs: dict[str, dict[str, str]], basis_now: Scan) -> None:
    """Save the unit tests' entry when they executed and passed and their
    key (`Pool.run`) did not move while they ran (TOOL-0790); the row
    records why it saved none."""
    row = receipt.get('unit_tests')
    if row is None or row.get('reused_from') is not None or UNIT not in pool.started:
        return
    if not row['passed']:
        return  # `done` dropped the entry
    root = layout.root
    store = cache_dir(layout, layout.root_id)
    why = cache.blocked(envs[UNIT])
    before = pool.samples.get(UNIT)
    if why is None and before is None:
        why = 'the declared inputs or programs moved while the tests ran, or could not be read'
    if why is not None:
        row['stored'] = why
        return
    assert before is not None
    hashes = cache.Hashes(root, basis_now.digests, still=True, regular=basis_now.regular)
    try:
        cache.store(store, UNIT, row['command'], cache.Manifest(), unit_fingerprint(receipt),
                    envs[UNIT], root, hashes, f'{layer}/{out.name}', *logs(out, UNIT), inputs=before,
                    exit_code=0)
        row['stored'] = True
    except (OSError, subprocess.CalledProcessError) as error:
        cache.drop(store, UNIT)
        row['stored'] = f'not saved: {error}'


def inspect(layout: Tree, out: Path,
            commands: dict[str, list[str]] | None = None) -> JsonObject:
    """Whether a saved receipt still stands: complete, passed, its logs intact
    and its basis unchanged. `commands` is the check set it must have run
    (default: its layer's)."""
    receipt = json.loads((out / 'receipt.json').read_text())
    if receipt['version'] != 1 or receipt['root'] != str(layout.root):
        raise ValueError('unsupported receipt version or different checkout')
    layer = receipt.get('layer') or layout.root_id
    every = commands if commands is not None else commands_for(layer)
    checks = receipt['checks']
    selection = receipt.get('selection', {'mode': 'full', 'checks': list(every),
                                           'skipped': []})
    expected = selection.get('checks', [])
    valid_selection = (selection.get('mode') == 'full'
                       and expected == list(every) and not selection.get('skipped'))
    complete = (valid_selection and [r['name'] for r in checks] == expected
                and all(r['command'] == every[r['name']] and r['passed']
                        and (r['exit_code'] == 0 and r['status'] == 'passed'
                             or r['status'] == 'draft' and is_draft(layout, r['name']))
                        for r in checks))
    current = basis(layout, layer)
    stale = sorted(p for p in receipt['basis'].keys() | current.keys()
                   if receipt['basis'].get(p) != current.get(p))
    damaged: list[str] = []
    for row in checks:
        for filename, expected_sha in row.get('logs', {}).items():
            path = out / filename
            if not path.exists() or sha(path) != expected_sha:
                damaged.append(filename)
    return {'passed': bool(receipt['passed'] and receipt['status'] == 'passed'
                           and complete and not stale and not damaged),
            'recorded_status': receipt['status'], 'stale_inputs': stale,
            'changed_logs': damaged, 'checks': checks}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--layer', help='the layer to check (default: the root layer)')
    options = parser.add_mutually_exclusive_group()
    options.add_argument('--out', type=Path, help='new receipt directory')
    options.add_argument('--status', type=Path, help='inspect existing receipt without running checks')
    options.add_argument('--ratchet', nargs='?', const='', metavar='RECEIPT',
                         help="write the values of a receipt (default: the layer's "
                         "last run) into the ratchet files of the run's layers")
    parser.add_argument('--reuse', action='store_true',
                        help='reuse a stored result whose inputs are unchanged (`just '
                        'check-quick`); `--ratchet` refuses such a receipt')
    parser.add_argument('--slot-fd', type=int, help=argparse.SUPPRESS)
    parser.add_argument('--snapshot-of', type=Path, metavar='CHECKOUT',
                        help=argparse.SUPPRESS)  # set by `run_in_snapshot` alone
    args = parser.parse_args(argv)
    try:
        layout = tree()
        layer = layout.layer(args.layer).id
        if args.status:
            result = inspect(layout, args.status.resolve())
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.ratchet is not None:
            directory = Path(args.ratchet).resolve() if args.ratchet else newest(layout, layer)
            receipt = json.loads((directory / 'receipt.json').read_text())
            changed = rewrite_all(layout, layer, receipt)
            print(f"ratchet: {len(changed)} values rewritten from "
                  f"{directory / 'receipt.json'}")
            for line in changed:
                print(f'  {line}')
            result = {'passed': True}
        else:
            directory = args.out or receipts(layout, layer) / datetime.now(
                timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
            if args.snapshot_of is not None:
                # A snapshot's run: its caller holds the build lock, and
                # this process carries its mark. The receipt path
                # stays unresolved, inside the snapshot, as every path of
                # its run is.
                directory = Path(os.path.abspath(directory))
                result = execute(layout, layer, directory, commands_for(layer), UNIT_TESTS,
                                 reuse=args.reuse, fork=True, origin=args.snapshot_of,
                                 lease=() if args.slot_fd is None else (args.slot_fd,))
                shown = args.snapshot_of / directory.relative_to(layout.root) \
                    if directory.is_relative_to(layout.root) else directory
                print(f"Checks {result['status']}; receipt: {shown / 'receipt.json'}")
                if result.get('changed_inputs'):
                    print('The snapshot changed during checks: '
                          + ', '.join(result['changed_inputs']))
                return 0 if result['passed'] else 1
            directory = directory.resolve()
            # The tree as the run was asked for: an edit made while it
            # waits for the lock is the next run's.
            tree_id = worktree_tree(layout.root)
            # Held from before the snapshot until the receipt is written,
            # by the snapshot's runner and every job too, through the
            # mark in their environment (tools/build/lock.py#holding).
            with lock.holding(layout, lambda text: print(text, flush=True)):
                if tree_id is not None:
                    return run_in_snapshot(layout, layer, tree_id, directory, args.reuse)
                # No git checkout (a test's fixture): the checks read the
                # tree in place, and an edit during the run fails it.
                result = execute(layout, layer, directory, commands_for(layer),
                                 UNIT_TESTS, reuse=args.reuse, fork=True)
            print(f"Checks {result['status']}; receipt: {directory / 'receipt.json'}")
            if result.get('changed_inputs'):
                print('Inputs changed during checks: ' + ', '.join(result['changed_inputs']))
        return 0 if result['passed'] else 1
    except (OSError, ValueError, KeyError, TypeError,
            subprocess.CalledProcessError) as error:
        print(f'checks: {error}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('checks: interrupted; partial logs retained', file=sys.stderr)
        return 130


if __name__ == '__main__':
    sys.exit(main())
