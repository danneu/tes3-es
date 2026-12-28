"""Check, assemble, record and zip the release of one layer or of every layer
(TOOL-0532).

Usage: python3 -m tools.build.release [layer] [--dirty]

`just release` passes its arguments here. With no layer it releases every
layer of the tree; with one, that layer. It runs the check set once, which
builds every plugin it reads: the root layer's set holds every mod layer's
build (tools/checks/runner.py#commands_for), so the bare form and core run
the root's set, and a mod layer runs its own. A failing check releases
nothing.

Then each layer is assembled under its tmp folder: core's plugins with
their .top and .cel files (`copy_companions`, which every folder's plugins
go through), its tracked assets, `LEEME.txt`, `VERSION` and
`pegar-en-openmw.cfg` (`assemble_translation`); a mod layer's folder comes
from tools/mods/release.py#assemble. A mod layer that ships inside its
parent's folder (`copy_riders`) has no folder, zip or row of its own. A
mod layer whose plugin would do nothing ships no file and no line
(tools/mods/release.py#shipped, plan/261113-0850/D13). The bare form also assembles the
bundle when the root layer keeps an errata log (`Tree.bundle`,
plan/261111-1730/D5): every layer's zip content in one folder, with one
`LEEME.txt` and one paste block (`assemble_bundle`). Each zip ships its
layer's errata after its plugins (tools/layout.py#Tree.shipped). It is released like a
layer, its row keyed by its name. The folder's content hash
(`content_hash`) is compared with the root layer's `releases` table, which
holds one row per clean release (`decide`):

- no row for the layer's version: a clean release from a clean tree writes
  `release/<name>-<version>.zip` and appends the row. A tree with anything
  uncommitted but the table is dirty, and needs `--dirty`;
- a row with the same hash: `unchanged`; the zip is written only if missing;
- a row with another hash: refused, since the version must be bumped;
  `--dirty` writes `release/<name>-<version>-dirty.zip` instead and leaves
  the row and the clean zip alone.

Every layer is decided before anything is written: one refusal writes no
zip and no row, and one dirty layer makes a clean one dirty too, since
the layers share one version. Only the exact zip being written is replaced. The last
lines name each layer's outcome.

A draft mod layer, and a layer that loads on one, ships in no release
(`unreleased`, plan/261126-1044/D15): the bare form skips each, names it on
a `skipped` line and leaves it out of the bundle, and runs no check of a
draft head's set, which ships nothing. A release that names one refuses it
before any check.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable
from dataclasses import dataclass
import hashlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from tools.build import companions, fallback, playtest
from tools.layout import Layer, Tree, tree
from tools.links import markup
from tools.mods import guard, release as mod_release
from tools.tree import cel_files, cell_table, keeps
from tools.video import build as video_build

# The columns of the `releases` table, the note last (tools/tree/keeps.py).
COLUMNS: tuple[str, ...] = ('layer', 'version', 'sha256', 'note')
# The asset folders a translation layer's release ships; a new asset folder
# is left out until it is added here. l10n ships loose: OpenMW finds
# `l10n/<Context>/<locale>.yaml` in any data directory and builds the
# Options language list from those file stems.
ASSET_FOLDERS: tuple[str, ...] = ('Bookart', 'Fonts', 'Sound', 'Textures', 'l10n')
# A row's note: this, then the short commit the release was built from
# (`head`), which tools/build/publish.py reads back.
BUILT_FROM = 'built from '

CLEAN = 'clean'
UNCHANGED = 'unchanged'
DIRTY = 'dirty'
REFUSED = 'refused'
SKIPPED = 'skipped'


@dataclass(frozen=True)
class Staged:
    """One layer's assembled folder, named as its release."""
    layer: str
    name: str
    version: str
    folder: Path
    digest: str


@dataclass(frozen=True)
class Decision:
    """What the release does with one staged layer: its outcome, the zip it
    writes (None for none) and why."""
    status: str
    archive: str | None
    reason: str


def stream_hash(stream: io.BufferedIOBase) -> str:
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(1 << 20), b''):
        digest.update(block)
    return digest.hexdigest()


def file_hash(path: Path) -> str:
    with path.open('rb') as stream:
        return stream_hash(stream)


def pairs_hash(pairs: Iterable[tuple[str, str]]) -> str:
    """The sha256 of sorted (relative path, file sha256) pairs, one
    `path<TAB>sha256` line each: the one hash a folder and its zip share."""
    digest = hashlib.sha256()
    for name, sha in sorted(pairs):
        digest.update(f'{name}\t{sha}\n'.encode('utf-8'))
    return digest.hexdigest()


def content_hash(folder: Path) -> str:
    """The hash of a folder's files (`pairs_hash`). It hashes the files, not
    a zip, which would store their mtimes."""
    return pairs_hash((path.relative_to(folder).as_posix(), file_hash(path))
                      for path in folder.rglob('*') if path.is_file())


def zip_hash(archive_path: Path, name: str) -> str:
    """The `content_hash` of the folder a release zip holds: its file
    entries with the leading `<name>/` folder taken off. An entry outside
    that folder is an error."""
    prefix = f'{name}/'
    pairs: list[tuple[str, str]] = []
    with zipfile.ZipFile(archive_path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            if not info.filename.startswith(prefix):
                raise ValueError(f'{archive_path.name}: entry {info.filename!r} is outside '
                                 f'{prefix}')
            with archive.open(info) as stream:
                pairs.append((info.filename[len(prefix):], stream_hash(stream)))
    return pairs_hash(pairs)


@dataclass(frozen=True)
class Record:
    """One row of the `releases` table: the folder hash and the note."""
    sha256: str
    note: str


def read_table(path: Path) -> dict[tuple[str, str], Record]:
    """The table's row for each (layer, version); a second row for one is
    an error."""
    found: dict[tuple[str, str], Record] = {}
    for row in keeps.read(str(path), COLUMNS).rows.values():
        layer, version, sha = row.values
        if (layer, version) in found:
            raise ValueError(f'{row.where()}: a second row for {layer} {version}')
        found[(layer, version)] = Record(sha, row.note)
    return found


def read_records(path: Path) -> dict[tuple[str, str], str]:
    """The table's hash for each (layer, version)."""
    return {key: record.sha256 for key, record in read_table(path).items()}


def archive_name(name: str, version: str, dirty: bool = False) -> str:
    return f'{name}-{version}{"-dirty" if dirty else ""}.zip'


def zip_name(item: Staged, dirty: bool = False) -> str:
    return archive_name(item.name, item.version, dirty)


def decide(item: Staged, recorded: str | None, clean_tree: bool, dirty_ok: bool,
           have_zip: bool) -> Decision:
    """One layer's outcome from its recorded hash (None for no row), the
    tree's state, `--dirty` and whether its clean zip exists already."""
    if recorded == item.digest:
        return Decision(UNCHANGED, None if have_zip else zip_name(item),
                        'matches its release record')
    if recorded is None and clean_tree:
        return Decision(CLEAN, zip_name(item), 'first release of this version')
    if recorded is None:
        why = 'the tree has uncommitted changes'
    else:
        why = (f'{item.layer} {item.version} was released with other content; '
               f'bump the version in the root layer.toml')
    if dirty_ok:
        return Decision(DIRTY, zip_name(item, dirty=True), why)
    return Decision(REFUSED, None, f'{why} (or pass --dirty)')


def write_zip(folder: Path, target: Path) -> None:
    """Zip `folder` under its own name into `target`, replacing that file
    alone: the archive is written beside it and moved over it, so an
    existing zip is never merged into."""
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(f'.{target.name}.part')
    try:
        with zipfile.ZipFile(partial, 'w', zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(folder.rglob('*')):
                if path.is_file():
                    archive.write(path, f'{folder.name}/{path.relative_to(folder).as_posix()}')
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)


def publish(layout: Tree, staged: list[Staged], clean_tree: bool, dirty_ok: bool,
            commit: str, restamp: bool = False) -> int:
    """Decide every staged layer, then, unless one is refused, write each
    zip and append each clean row. With `restamp`, where the rows would then
    name different commits, each unchanged one is said to be built from
    `commit` too: its content is the same there, and tools/build/publish.py
    sends one commit (TOOL-0924). Prints one line per layer; 1 on a
    refusal."""
    table = layout.path(layout.root_id, 'releases')
    records = read_records(table)
    base = layout.releases()
    decisions = [(item, decide(item, records.get((item.layer, item.version)), clean_tree,
                               dirty_ok, (base / zip_name(item)).is_file()))
                 for item in staged]
    # Every layer shares one version (TOOL-0532), so a set with a dirty layer
    # records none: a clean row beside it would pin that version to content
    # its siblings' rows do not hold.
    if any(decision.status == DIRTY for _, decision in decisions):
        decisions = [(item, Decision(DIRTY, zip_name(item, dirty=True),
                                     f'{decision.reason}, but another layer is dirty'))
                     if decision.status == CLEAN else (item, decision)
                     for item, decision in decisions]
    refused = any(decision.status == REFUSED for _, decision in decisions)
    if not refused:
        for item, decision in decisions:
            if decision.archive is not None:
                write_zip(item.folder, base / decision.archive)
        rows = [f'{item.layer}\t{item.version}\t{item.digest}\t{BUILT_FROM}{commit}\n'
                for item, decision in decisions if decision.status == CLEAN]
        if rows:
            text = table.read_text(encoding='utf-8')
            with table.open('a', encoding='utf-8') as stream:
                stream.write(('' if not text or text.endswith('\n') else '\n') + ''.join(rows))
        written = read_table(table)
        keys = {(item.layer, item.version) for item, _ in decisions}
        if restamp and len({written[key].note for key in keys}) > 1:
            stamp(table, keys, commit)
            print(f'release: every row of this version now names {commit}')
    for item, decision in decisions:
        shown = f'release/{decision.archive}' if decision.archive else 'no zip written'
        if refused and decision.status != REFUSED:
            shown = 'not written'
        print(f'release: {item.layer} {item.version} {decision.status}: {decision.reason}; '
              f'{shown}')
    if refused:
        print('release: a layer was refused, so no zip and no record was written')
        return 1
    return 0


def stamp(table: Path, keys: set[tuple[str, str]], commit: str) -> None:
    """Rewrite the note of each (layer, version) row in `keys` as built from
    `commit`."""
    lines = table.read_text(encoding='utf-8').splitlines()
    for at, line in enumerate(lines):
        cells = line.split('\t')
        if tuple(cells[:2]) in keys:
            lines[at] = '\t'.join([*cells[:3], f'{BUILT_FROM}{commit}'])
    table.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def copy_built(layout: Tree, built: Path, folder: Path) -> None:
    """Copy one built plugin into `folder`; a missing build is a ValueError."""
    if not built.is_file():
        raise ValueError(f'{built.relative_to(layout.root)} is missing; build it first')
    shutil.copyfile(built, folder / built.name)


def copy_companions(layout: Tree, layer: str, plugin: str, folder: Path) -> None:
    """Copy into `folder` each companion file the build wrote beside the
    layer's `plugin` (tools/build/companions.py#SUFFIXES). Every release
    path calls it, so no folder ships a plugin without them. The `.cel` of
    a content file is required while the layer has cell-names rows, its own
    or a donor's (tools/tree/cell_table.py#layer_rows): a missing one is a
    ValueError, since the player would read the English names
    (plan/261113-0007/D7, TOOL-0635). So is the `.mrk`
    while the layer has markup rows: without it, its topics would link
    wherever their word appears (tools/links/markup.py, DEC-0720). The
    tables are read through `layout`, not the checkout's tree."""
    out = layout.out(layer)
    for suffix in companions.SUFFIXES:
        beside = out / f'{Path(plugin).stem}{suffix}'
        if beside.is_file():
            shutil.copyfile(beside, folder / beside.name)
        elif plugin in layout.content(layer) and (
                (suffix == cel_files.SUFFIX and cell_table.layer_rows(layer, layout))
                or (suffix == markup.SUFFIX and markup.rows(layer, layout))):
            raise ValueError(f'{beside.relative_to(layout.root)} is missing; build it first')


def assemble_translation(layout: Tree, layer: str, folder: Path) -> None:
    """Write a translation layer's player folder at `folder`, which must not
    exist: the built plugins in load order with their companion files and its
    errata, the tracked assets, LEEME.txt, VERSION and pegar-en-openmw.cfg,
    the block a player pastes at the end of openmw.cfg
    (docs/DEVELOPMENT.md#the-release-folder)."""
    item = layout.layer(layer)
    copy_translation(layout, item.id, folder)
    write_notes(layout, item.id, folder, item.release, 'leeme', layout.shipped(item.id),
                copy_riders(layout, item.id, folder), riders_below(layout, item.id))
    write_texts(layout, item.id, folder, item.release)


def riders_below(layout: Tree, layer: str) -> list[str]:
    """The English mods whose zips' lines the riders of the translation
    layer's folder (`copy_riders`) go below, for a player who installs zip by
    zip: each mod layer that its install (tools/layout.py#Tree.installed)
    loads before those riders and that ships a folder of its own, by its
    English plugin's stem. The bundle's block already lists the riders
    below them (`assemble_bundle`)."""
    order = layout.installed(layer)
    riders = {item.id for item in layout.riders(layer)}
    first = next((at for at, item in enumerate(order) if item.id in riders), None)
    if first is None:
        return []
    return [Path(str(item.mod)).stem for item in order[:first]
            if not item.in_parent and not unreleased(layout, item.id)]


def copy_riders(layout: Tree, layer: str, folder: Path) -> list[tuple[str, list[str]]]:
    """Copy into `folder` the plugin with its companion files
    (`copy_companions`), errata, clips and Lua catalogs of each mod layer
    that ships
    inside the layer's folder (tools/layout.py#Tree.riders,
    plan/261112-1236/D2). Returns each one's English plugin and the files
    its player loads, in load order. A layer whose plugin would do nothing
    (tools/mods/release.py#shipped) ships none of them and is not
    returned, so no paste block or notes name it."""
    found: list[tuple[str, list[str]]] = []
    for item in layout.riders(layer):
        plugins = mod_release.shipped(layout, item.id)
        if not plugins:
            continue  # plan/261113-0850/D13: no line, so no clip plays
        for plugin in plugins:
            copy_built(layout, layout.out(item.id) / plugin, folder)
            copy_companions(layout, item.id, plugin, folder)
        mod_release.copy_audio(layout, item.id, folder)
        mod_release.copy_l10n(layout, item.id, folder)
        mod_release.copy_pictures(layout, item.id, folder)
        found.append((str(item.mod), plugins))
    return found


def assemble_bundle(layout: Tree, folder: Path) -> None:
    """Write the bundle's player folder at `folder`, which must not exist:
    every zip's content of the bundle's set and nothing more
    (plan/261111-1730/D5, plan/261126-1044/D13): the root layer's folder,
    each mod layer of its set's plugin, errata, clips and Lua catalogs
    (tools/layout.py#Tree.below, tools/mods/release.py#copy_audio,
    tools/mods/release.py#copy_l10n) but a
    draft's and those on one (`unreleased`), with
    the bundle's own LEEME.txt and
    a paste block whose content= lines keep the zips' blocks' order. The
    root's riders (`copy_riders`) come commented out where the order the
    bundle's checks judge puts them (tools/layout.py#Tree.installed): after
    every mod layer they are declared `after`, before the layers a set
    loads before, so one a player enables loads where every install loads
    it. A mod layer that ships nothing (tools/mods/release.py#shipped) is
    left out, so the description's example must not list it (`example`)."""
    root = layout.layer()
    name = layout.bundle()
    if name is None:
        raise ValueError(f'layer {root.id} keeps no errata log, so there is no bundle')
    copy_translation(layout, root.id, folder)
    content = layout.shipped(root.id)
    tail: list[str] = []  # the lines after the riders'
    order = layout.below(root.id)
    last = max((at for at, item in enumerate(order) if item.in_parent), default=-1)
    for at, item in enumerate(order):
        plugins = [] if item.in_parent or unreleased(layout, item.id) \
            else mod_release.shipped(layout, item.id)
        if not plugins:
            continue
        for plugin in plugins:
            copy_built(layout, layout.out(item.id) / plugin, folder)
            copy_companions(layout, item.id, plugin, folder)
            (tail if at > last else content).append(plugin)
        mod_release.copy_audio(layout, item.id, folder)
        mod_release.copy_l10n(layout, item.id, folder)
        mod_release.copy_pictures(layout, item.id, folder)
    riders = copy_riders(layout, root.id, folder)
    example(layout)
    write_notes(layout, root.id, folder, name, 'leeme-bundle', content, riders, after=tail)


# The mark every file our folders load carries before its extension
# (tools/layout.py#overlay_name, tools/layout.py#Tree.errata_plugin,
# tools/mods/guard.py#omwscripts); no English file carries it.
OURS = ' (es)'


def installed_files(layout: Tree) -> list[str]:
    """What a player who installs every released folder that loads with
    the bundle's set loads from them, in order: the root's zip, then each
    mod layer's files in the order its player loads it
    (tools/build/playtest.py#order, which follows
    tools/layout.py#Tree.installed), as each folder's block lists them: its
    plugins (tools/mods/release.py#shipped), then its warning's
    `.omwscripts` (tools/mods/release.py#assemble). A draft, a layer on one
    (`unreleased`) and a layer that ships nothing load nothing."""
    files = layout.shipped(layout.root_id)
    for item in playtest.order(layout):
        plugins = [] if unreleased(layout, item.id) else mod_release.shipped(layout, item.id)
        files += plugins
        if plugins and guard.ships(layout, item.id):
            files.append(guard.omwscripts(layout, item.id))
    return files


def example_lines(text: str) -> list[str]:
    """Content lines in the Nexus example, including the player's English files."""
    return [line.removeprefix('content=').removesuffix('[/code]').strip()
            for line in text.splitlines() if line.startswith('content=')]


def example(layout: Tree) -> None:
    """Refuse a Nexus Mods description whose example load order is not the
    install of every released folder: its `content=` lines that name one
    of our files, those that carry `OURS`, are `installed_files`, in order
    (TOOL-0616). Every other line is the player's English. The owner
    pastes the page as it is, so no release fills it. A tree with no
    description has no example."""
    page = layout.place(layout.root_id, 'nexus') / 'description.bbcode'
    if not page.is_file():
        return
    loaded = installed_files(layout)
    unmarked = [name for name in loaded if not Path(name).stem.endswith(OURS)]
    if unmarked:
        raise ValueError(f'{", ".join(unmarked)} lack "{OURS}", so the example check '
                         'would take them for English files')
    listed = example_lines(page.read_text(encoding='utf-8'))
    ours = [name for name in listed if Path(name).stem.endswith(OURS)]
    if ours != loaded:
        lacks = [name for name in loaded if name not in ours]
        extra = [name for name in ours if name not in loaded]
        why = '; '.join(filter(None, [
            lacks and f'it lacks {", ".join(lacks)}',
            extra and f'no layer ships {", ".join(extra)}'])) or 'the order differs'
        raise ValueError(f'{page.relative_to(layout.root)}: the example load order is not the '
                         f'install\'s ({why}); it loads {", ".join(loaded)}')


def copy_translation(layout: Tree, layer: str, folder: Path) -> None:
    """Make `folder` and copy a translation layer's built plugins, their
    companion files (tools/build/companions.py#SUFFIXES), its errata, its
    built videos and its tracked assets into it."""
    item = layout.layer(layer)
    out = layout.out(item.id)
    folder.mkdir(parents=True)
    for plugin in layout.shipped(item.id):
        copy_built(layout, out / plugin, folder)
        copy_companions(layout, item.id, plugin, folder)
    # The build keeps its out folder to exactly the voiced videos
    # (tools/video/build.py#build), so each one ships, loose as the game reads it.
    for video in sorted((out / video_build.FOLDER).glob('*.bik')):
        (folder / video_build.FOLDER).mkdir(exist_ok=True)
        shutil.copyfile(video, folder / video_build.FOLDER / video.name)
    assets = layout.path(item.id, 'assets')
    listed = subprocess.run(['git', 'ls-files', '-z', '--', *ASSET_FOLDERS], cwd=assets,
                            capture_output=True, check=True).stdout.decode('utf-8')
    for name in filter(None, listed.split('\0')):
        source = assets / name
        # `git ls-files` still names a file deleted but not yet staged.
        if source.is_file():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, folder / name)


# The paste file of the launcher route: the fallback= lines alone.
TEXTS_FILE = 'pegar-textos-y-fuente.cfg'


def write_notes(layout: Tree, layer: str, folder: Path, name: str, notes_part: str,
                content: list[str], riders: list[tuple[str, list[str]]],
                below: list[str] | None = None, after: list[str] | None = None) -> None:
    """Write LEEME.txt from the layer's `notes_part`, VERSION and
    pegar-en-openmw.cfg for the folder `name`, loading `content` in order,
    then `after`. Each file of `riders` (`copy_riders`) gets a commented-out
    content= line between the two: pasted as it is, the block loads none of
    them, so it starts the game whether or not the player has their English
    plugins (plan/261112-1236/D3, I1). `below` names the zips a player who
    installs zip by zip puts those lines below (`riders_below`): the notes
    must hold the line `@BELOW@`, which says so, and the block says it too."""
    item = layout.layer(layer)
    notes = layout.path(item.id, notes_part).read_text(encoding='utf-8')
    shown = [plugin for _, plugins in riders for plugin in plugins]
    if below and shown and '@BELOW@\n' not in notes:
        raise ValueError(f'{layout.place(item.id, notes_part).relative_to(layout.root)}: '
                         f'the notes need a line @BELOW@, which tells a player to put the '
                         f'switched-off plugins below {", ".join(below)}')
    fallbacks = fallback.lines(layout.path(item.id, 'ini-built'), layout.path(item.id, 'font'))
    # The font lines are listed; the notes describe the translated ones.
    fonts = [line for line in fallbacks if line.startswith('fallback=Fonts_')]
    (folder / 'LEEME.txt').write_text(
        mod_release.fill(layout, notes, item.version,
                         mod_release.pasted(name, content + (after or []), fonts),
                         mod_release.optional(riders), below if shown else []),
        encoding='utf-8')
    (folder / 'VERSION').write_text(item.version + '\n', encoding='utf-8')
    lines = [
        f'# --- {name}: inicio ---',
        f'# {name} {item.version}: Morrowind en español para OpenMW. Instrucciones en LEEME.txt.',
        '# Pega todo este bloque al final de tu openmw.cfg y cambia la ruta de',
        f'# data= por la ruta completa de la carpeta {name}.',
        f'data="/ruta/completa/a/{name}"',
        *(f'content={plugin}' for plugin in content),
        *mod_release.commented(riders, below),
        *(f'content={plugin}' for plugin in after or []),
        *fallbacks,
        f'# --- {name}: fin ---',
    ]
    (folder / 'pegar-en-openmw.cfg').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def write_texts(layout: Tree, layer: str, folder: Path, name: str) -> None:
    """Write the paste file of the launcher route (`TEXTS_FILE`) for the
    folder `name`. The launcher sets the folder and ticks the plugins but
    cannot write a fallback= line, so a player who installs with it pastes
    only these. A separate file, because pasting the whole block as well
    would list each plugin twice, and OpenMW quits on a repeated content=
    line. The bundle has none: its LEEME gives the paste route alone."""
    item = layout.layer(layer)
    fallbacks = fallback.lines(layout.path(item.id, 'ini-built'), layout.path(item.id, 'font'))
    texts = [
        f'# --- {name} (textos y fuente): inicio ---',
        f'# {name} {item.version}: solo si instalaste con el lanzador de OpenMW.',
        '# Pega todo este bloque al final de tu openmw.cfg, con el lanzador cerrado.',
        *fallbacks,
        f'# --- {name} (textos y fuente): fin ---',
    ]
    (folder / TEXTS_FILE).write_text('\n'.join(texts) + '\n', encoding='utf-8')


def stage(layout: Tree, layer: str) -> Staged:
    """Assemble a layer's folder afresh under its tmp folder and hash it."""
    item = layout.layer(layer)
    if item.in_parent:
        raise ValueError(f'layer {item.id} ships inside the folder of {item.parent}; '
                         f'release {item.parent}')
    why = unreleased(layout, item.id)
    if why is not None:
        raise ValueError(f'layer {item.id} ships in no release: {why}')
    folder = layout.tmp(item.id) / 'release' / item.release
    shutil.rmtree(folder, ignore_errors=True)
    if item.mod is not None:
        mod_release.assemble(layout, item.id, folder)
    else:
        assemble_translation(layout, item.id, folder)
    no_english_mod(layout, folder)
    return Staged(item.id, item.release, item.version, folder, content_hash(folder))


def no_english_mod(layout: Tree, folder: Path) -> None:
    """Refuse a release folder that holds a file named as an English mod's
    plugin (plan/261111-1152/I5): it would take the English file's place,
    and the plugin that loads on it would load on ours."""
    english = {str(item.mod).lower() for item in layout.mods()}
    found = sorted(path.name for path in folder.iterdir() if path.name.lower() in english)
    if found:
        raise ValueError(f'{folder.name} holds {", ".join(found)}, the name of an English mod\'s '
                         'plugin; a mod layer ships its plugin under its own name')


def stage_bundle(layout: Tree, name: str) -> Staged:
    """Assemble the bundle afresh under the root layer's tmp folder and
    hash it; its row in the `releases` table is keyed by its name."""
    root = layout.layer()
    folder = layout.tmp(root.id) / 'release' / name
    shutil.rmtree(folder, ignore_errors=True)
    assemble_bundle(layout, folder)
    no_english_mod(layout, folder)
    return Staged(name, name, root.version, folder, content_hash(folder))


def unreleased(layout: Tree, layer: str) -> str | None:
    """Why no release ships the layer, or None when one may: it is a draft,
    or loads on one (tools/layout.py#Tree.draft_of, plan/261126-1044/D15)."""
    draft = layout.draft_of(layer)
    if draft is None:
        return None
    if draft.id == layout.layer(layer).id:
        return 'a draft ([mod] draft = true in its layer.toml)'
    return f'it loads on the draft {draft.id}'


def releasable(layout: Tree) -> list[Layer]:
    """The layers a bare `just release` zips: those with a folder of their
    own (tools/layout.py#Tree.released) that `unreleased` passes."""
    return [item for item in layout.released() if unreleased(layout, item.id) is None]


def units(layout: Tree) -> list[tuple[str, str]]:
    """What a bare `just release` ships, as (row key, zip name): every
    `releasable` layer, then the bundle when the tree has one."""
    found = [(item.id, item.release) for item in releasable(layout)]
    bundle = layout.bundle()
    return found + ([(bundle, bundle)] if bundle else [])


def uncommitted(root: Path, table: Path, env: dict[str, str] | None = None) -> list[str]:
    """Each path git shows as uncommitted, untracked files included, except
    the release table."""
    status = subprocess.run(['git', 'status', '--porcelain=v1', '-z', '--untracked-files=all',
                             '--no-renames'], cwd=root, env=env, capture_output=True,
                            check=True).stdout.decode('utf-8', 'surrogateescape')
    allowed = table.relative_to(root).as_posix()
    return [entry[3:] for entry in status.split('\0') if entry and entry[3:] != allowed]


def tagged(root: Path, version: str) -> bool:
    """Whether the version's tag exists here or on origin; an origin that
    cannot be read counts as holding it."""
    ref = f'refs/tags/v{version}'
    if subprocess.run(['git', 'rev-parse', '--verify', '--quiet', ref], cwd=root,
                      capture_output=True).returncode == 0:
        return True
    # `git ls-remote --exit-code` exits 2 where no ref matches.
    return subprocess.run(['git', 'ls-remote', '--exit-code', 'origin', ref], cwd=root,
                          capture_output=True).returncode != 2


def head(root: Path) -> str:
    return subprocess.run(['git', 'rev-parse', '--short=12', 'HEAD'], cwd=root,
                          capture_output=True, text=True, check=True).stdout.strip()


def run_checks(layer: str) -> int:
    """`just check <layer>`, which also builds what the release ships. A
    full run, never `--reuse`: it bounds a stale pass a commit's reuse let
    through (TOOL-0440)."""
    return subprocess.run([sys.executable, '-m', 'tools.checks.runner', '--layer', layer]
                          ).returncode


def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0], allow_abbrev=False)
    parser.add_argument('layer', nargs='?', default='',
                        help='the layer to release (default: every layer)')
    parser.add_argument('--dirty', action='store_true',
                        help='release from a dirty tree, or a version released with other '
                             'content, as <name>-<version>-dirty.zip with no record')
    return parser.parse_args(argv)


def main(argv: list[str] | None = None,
         checks: Callable[[str], int] = run_checks) -> int:
    args = parse(argv)
    layout = tree()
    try:
        # Each refusal comes before the checks, which take minutes.
        if args.layer:
            item = layout.layer(args.layer)
            if item.in_parent:
                raise ValueError(f'layer {item.id} ships inside the folder of {item.parent}; '
                                 f'release {item.parent}')
            why = unreleased(layout, item.id)
            if why is not None:
                print(f'release: {item.id} {item.version} {REFUSED}: {why}, which no release '
                      'ships (plan/261126-1044/D15)')
                print('release: a layer was refused, so no zip and no record was written')
                return 1
            selected = [item]
        else:
            selected = releasable(layout)
        skipped: list[tuple[Layer, str]] = [] if args.layer else [
            (item, why) for item in layout.ordered()
            if (why := unreleased(layout, item.id)) is not None]
        # Core's run checks the bundle's set alone, so a full release also
        # runs the set of each layer that heads another (plan/261126-1044/D13)
        # but a draft's, which ships nothing.
        heads = [selected[0].id] if args.layer else [
            layout.root_id, *(item.id for item in layout.mods()
                              if layout.head(item.id) == item.id
                              and unreleased(layout, item.id) is None)]
        table = layout.path(layout.root_id, 'releases')
        bundle = None if args.layer else layout.bundle()
        commit, loose = head(layout.root), uncommitted(layout.root, table)
        records = read_records(table)
        keys = [item.id for item in selected] + ([bundle] if bundle else [])
        new = [key for key in keys if (key, layout.layer().version) not in records]
        if loose and new and not args.dirty:
            print(f'release: refused: {", ".join(new)} would be new, and the tree has '
                  'uncommitted changes (commit them, move them away, or pass --dirty):',
                  *(f'  {path}' for path in loose), sep='\n', file=sys.stderr)
            return 1
        if any(checks(name) != 0 for name in heads):
            print('release: the check set failed, so nothing was released', file=sys.stderr)
            return 1
        staged = [stage(layout, item.id) for item in selected]
        if bundle:
            staged.append(stage_bundle(layout, bundle))
        # The rows name `commit`, so nothing may change while the run builds.
        if not args.dirty and (head(layout.root), uncommitted(layout.root, table)) != (
                commit, loose):
            print('release: a commit or an edit was made during the run, so nothing was '
                  'released; run it again', file=sys.stderr)
            return 1
        for item, why in skipped:
            print(f'release: {item.id} {item.version} {SKIPPED}: {why}')
        restamp = not args.layer and not loose and not tagged(layout.root,
                                                              layout.layer().version)
        return publish(layout, staged, not loose, args.dirty, commit, restamp)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        print(f'release: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
