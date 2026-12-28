"""Write an OpenMW profile that plays the layers' fresh builds together.

The profile is a config directory (`tmp/playtest/` by default) that
`openmw --replace=config --config <dir>` reads instead of the player's own
`openmw.cfg`, so testing never edits that file. Its `openmw.cfg` keeps the
player's own setup -- every line outside the `# --- <release>: inicio/fin ---`
blocks our releases paste -- and then sets each layer up as a player would
install it: each mod layer's English source folder
(`tools/layout.py#Tree.source`, its download unpacked there, and each
folder in it that holds a pinned file, `nested_folders`) before the
tes3-es data, so core's art wins over the mod's, and its English plugin
right after the player's own content lines, as for a player who installed
the mod first; core's assets and out folder with its content and fallback
lines; then each mod layer's out folder and plugin, in the order a player
of every set loads them (`order`), which loads on the English plugin
(plan/261111-1152/D1). Each layer's errata loads right after its plugins,
as its zip's block loads it (tools/layout.py#Tree.shipped,
plan/261111-1730/D2, D3). A set head's in-game warning
(tools/mods/guard.py) loads from `guard/<layer>/` in the profile, written
afresh from the pins by each run, with its `.omwscripts` file after the
head's plugins. Saves go to the
profile's own `userdata/`; `settings.cfg` and `input_v3.xml` are copied
from the player's config once, so later changes made in the test stay.

`--layer` plays another game: the install of that layer's set
(tools/layout.py#Tree.installed), less the mods its players cannot load, in
a profile of its own (`tmp/playtest-<layer>/`), so its saves never meet the
other game's. `--list` prints the layers of the game, in tree order, for
the recipe that builds them.

`--release` plays what a player downloads: each layer's release folder,
staged afresh (tools/build/release.py#stage), takes the place of its assets
and out folders, in the same order. The run stops when no paste block
offers a plugin the game loads, or when the working folders serve a file
that no staged folder holds (`left_behind`): the game would lack it
silently, as it lacked the clips of TOOL-0922. Its profile, and so its
saves, are apart (`tmp/playtest-release/`).

Usage: python3 -m tools.build.playtest [--layer LAYER] [--release] [--list]
       [--user-config DIR] [--out DIR]
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path, PurePosixPath

from tools.build import fallback
from tools.layout import Layer, Tree, tree
from tools.mods import guard, release as mod_release, source as mod_source

USER_CONFIG = Path.home() / 'Library/Preferences/openmw'
COPIED = ('settings.cfg', 'input_v3.xml')
# Keys the profile sets itself; a second occurrence of one is an error in OpenMW.
OWN_KEYS = ('user-data', 'config', 'replace')
# Working files a release folder leaves out on purpose: hidden files, the
# archive of the art it ships loose (tools/build/bsa.py) with its note, and
# the ini it gives as fallback lines.
UNREAD = re.compile(r'(?:^|/)\.|\.bsa(?:\.note\.json)?$|^morrowind\.ini$')
BLOCK = re.compile(r'^# --- (.+): (inicio|fin) ---$')


def own_lines(text: str, plugins: set[str]) -> list[str]:
    """The player's lines outside our release blocks, less the keys the
    profile sets and the content lines of the plugins it loads itself.
    A content line of another plugin is kept even inside a block: the
    launcher rewrites the file and gathers every content line at its end."""
    out: list[str] = []
    inside = False
    for line in text.splitlines():
        found = BLOCK.match(line.strip())
        if found:
            inside = found.group(2) == 'inicio'
            continue
        key, _, value = line.partition('=')
        content = key.strip() == 'content'
        if inside and not content:
            continue
        if key.strip() in OWN_KEYS:
            continue
        if content and value.strip().lower() in plugins:
            continue
        out.append(line)
    return out


def quoted(path: Path) -> str:
    return f'"{path}"'


def order(layout: Tree, layer: str | None = None) -> list[Layer]:
    """Every mod layer that loads with the bundle's set, in the order its
    player loads it (tools/layout.py#Tree.installed): the install of the
    first set outside the bundle's, which holds the bundle's, else the
    bundle's; then each further set, in tree order, before the first layer
    its head loads before (tools/layout.py#Tree.late), else last. So a set
    moves no layer the earlier ones placed. A set that cannot load a bundle
    layer (tools/layout.py#Tree.left_out) is in no game with it, so none of
    its layers is here; `layer` asks for the install of its own set."""
    if layer:
        return layout.installed(layer)
    heads = [name for name in dict.fromkeys(layout.head(item.id) for item in layout.mods())
             if name != layout.root_id and not layout.left_out(name)]
    found = layout.installed(heads[0] if heads else layout.root_id)
    for head in heads[1:]:
        late = {item.id for item in layout.late(head)}
        at = next((n for n, item in enumerate(found) if item.id in late), len(found))
        found = found[:at] + layout.members(head) + found[at:]
    return found


def served(layout: Tree, item: Layer) -> list[Path]:
    """The layer's working folders the game reads, in load order: its assets
    when they hold something the game plays, then its out folder."""
    # A mod layer's own clips, on paths only its lines play
    # (plan/261103-1304/D6), its Lua catalogs (plan/261126-1044/D11) and its
    # book pictures (TOOL-0921).
    plays = item.mod is None or any(layout.place(item.id, part).is_dir()
                                    for part in ('audio', 'l10n', 'pictures'))
    return [*([layout.place(item.id, 'assets')] if plays else []), layout.out(item.id)]


def released(layout: Tree, layer: str | None) -> list[Layer]:
    """The mod layers of the game `order` gives that a player can download:
    no draft, and none that ships nothing."""
    # Imported here: tools/build/release.py imports this module.
    from tools.build import release
    return [item for item in order(layout, layer)
            if release.unreleased(layout, item.id) is None
            and mod_release.shipped(layout, item.id)]


def staged(layout: Tree, layer: str | None) -> dict[str, Path]:
    """Layer id -> its release folder, staged afresh: core's, then that of
    each layer of `released` with a folder of its own, in load order."""
    from tools.build import release
    own = [item.id for item in released(layout, layer) if not item.in_parent]
    return {name: release.stage(layout, name).folder for name in [layout.root_id, *own]}


def release_problems(layout: Tree, layer: str | None, folders: dict[str, Path]) -> list[str]:
    """What the staged `folders` lack of the game: a plugin that no paste
    block offers, and each file `left_behind`."""
    shipped = list(folders.values())
    blocks = {name for folder in shipped for name in offered(folder)}
    mods = released(layout, layer)
    loads = layout.shipped(layout.root_id) + [
        name for item in mods for name in layout.shipped(item.id) + (
            [guard.omwscripts(layout, item.id)] if guard.ships(layout, item.id) else [])]
    working = [folder for item in [layout.layer(), *mods] for folder in served(layout, item)]
    return ([f'no paste block offers {name}' for name in loads if name not in blocks]
            + [f'no release folder holds {name}' for name in left_behind(working, shipped)])


def offered(folder: Path) -> set[str]:
    """The plugins the folder's paste block loads or offers switched off."""
    text = (folder / 'pegar-en-openmw.cfg').read_text(encoding='utf-8')
    return {line.removeprefix('#').removeprefix('content=') for line in text.splitlines()
            if line.removeprefix('#').startswith('content=')}


def left_behind(folders: list[Path], shipped: list[Path]) -> list[str]:
    """The data paths the working `folders` serve and no `shipped` folder
    holds, less those no game reads (`UNREAD`)."""
    def paths(folder: Path) -> dict[str, str]:
        return {(name := path.relative_to(folder).as_posix()).lower(): name
                for path in folder.rglob('*') if path.is_file()}
    have = {name for folder in shipped for name in paths(folder)}
    return sorted({name for folder in folders if folder.is_dir()
                   for key, name in paths(folder).items()
                   if key not in have and not UNREAD.search(key)})


def profile(layout: Tree, user_cfg: str, out: Path,
            nested: dict[str, list[Path]] | None = None, layer: str | None = None,
            absent: frozenset[str] = frozenset(),
            folders: dict[str, Path] | None = None) -> str:
    """The profile's openmw.cfg (module doc); `nested` gives each mod
    layer's data folders inside its source folder (`nested_folders`),
    each loaded after it; `layer` picks the game (`order`), and `absent`
    names the script lists of the mods it lacks (`absent_scripts`).
    `folders` are the release folders that replace the working ones
    (`staged`)."""
    core = layout.ordered()[0]
    mods = order(layout, layer) if folders is None else released(layout, layer)
    loaded = {name.lower() for layer in layout.ordered() for name in layout.shipped(layer.id)}
    loaded |= {f'{stem}.esp'.lower() for layer in layout.ordered()
               if (stem := layout.errata_plugin(layer.id)) is not None}
    # Every layer's English mod, those of a set the profile cannot hold too.
    loaded |= {str(layer.mod).lower() for layer in layout.mods()}
    # A pasted release block's warning line, which the profile adds itself:
    # OpenMW refuses a content file listed twice.
    loaded |= {guard.omwscripts(layout, layer.id).lower() for layer in layout.mods()
               if guard.ships(layout, layer.id)}
    lines = own_lines(user_cfg, loaded | absent)
    lines += ['', '# --- playtest (tools/build/playtest.py) ---',
              f'user-data={quoted(out / "userdata")}']
    lines += [f'data={quoted(folder)}' for layer in mods
              for folder in [layout.source(layer.id), *(nested or {}).get(layer.id, [])]]
    lines += [f'data={quoted(folder)}'
              for folder in (served(layout, core) if folders is None else [folders[core.id]])]
    lines += [f'content={layer.mod}' for layer in mods]
    lines += [f'content={name}' for name in layout.shipped(core.id)]
    lines += fallback.lines(layout.path(core.id, 'ini-built'), layout.path(core.id, 'font'))
    for layer in mods:
        if folders is not None:
            if layer.id in folders:
                lines.append(f'data={quoted(folders[layer.id])}')
        else:
            *assets, built = served(layout, layer)
            lines += [f'data={quoted(folder)}' for folder in assets]
            # The donor clips its zip carries (TOOL-0922).
            if mod_release.absent_donors(layout, layer.id):
                lines.append(f'data={quoted(donated(out, layer))}')
            lines.append(f'data={quoted(built)}')
        lines += [f'content={name}' for name in layout.shipped(layer.id)]
        if guard.ships(layout, layer.id):
            if folders is None:
                lines.append(f'data={quoted(guarded(out, layer))}')
            lines.append(f'content={guard.omwscripts(layout, layer.id)}')
    return '\n'.join(lines) + '\n'


def nested_folders(layout: Tree, layer: str) -> list[Path]:
    """The data folders of the layer's pinned files that sit below its
    source folder, as an unpacked download keeps them
    (tools/mods/source.py#file_place): the mod's Lua and catalogs live
    there, and the warning reads the catalogs (tools/mods/guard.py)."""
    home = layout.source(layer)
    found: list[Path] = []
    for name, path in sorted(mod_source.pinned_files(layout, layer).items()):
        folder = path.parents[len(PurePosixPath(name).parts) - 1]
        if folder != home and folder not in found:
            found.append(folder)
    return found


def absent_scripts(layout: Tree, mods: list[Layer]) -> frozenset[str]:
    """The `.omwscripts` files, in lower case, of the English mods the game
    of `mods` lacks: a player's line of one would run its scripts without
    its plugin."""
    here = {item.id for item in mods}

    def scripts(ids: set[str]) -> set[str]:
        return {path.name.lower() for name in ids
                for path in layout.source(name).rglob('*.omwscripts')}
    return frozenset(scripts({item.id for item in layout.mods()} - here) - scripts(here))


def guarded(out: Path, layer: Layer) -> Path:
    """Where the profile at `out` holds the layer's in-game warning."""
    return out / 'guard' / layer.id


def donated(out: Path, layer: Layer) -> Path:
    """Where the profile at `out` holds the clips the layer takes from its
    donors (tools/mods/release.py#donor_clips)."""
    return out / 'donor-clips' / layer.id


def write(layout: Tree, user: Path, out: Path, layer_id: str | None = None,
          release: bool = False) -> list[str]:
    """Write the profile of the game `layer_id` picks (`order`), from the
    release folders with `release`; return the problems that stop a test."""
    mods = released(layout, layer_id) if release else order(layout, layer_id)
    problems = [f'{path} is missing; run `just build {layer.id}`'
                for layer in [layout.layer(), *mods]
                for path in [layout.out(layer.id) / name for name in layout.content(layer.id)]
                if not path.is_file()]
    core = layout.ordered()[0].id
    problems += [f'{path} is missing; run `python3 -m tools.build.errata build` after '
                 'the mod builds'
                 for path in [layout.out(core) / n for n in layout.errata_files(core)]
                 if not path.is_file()]
    problems += [f'{layout.source(layer.id)} is missing; '
                 f'run `just mod-fetch {layer.id} <download>`'
                 for layer in mods if not layout.source(layer.id).is_dir()]
    cfg = user / 'openmw.cfg'
    if not cfg.is_file():
        problems.append(f'{cfg} is missing; pass --user-config')
    if problems:
        return problems
    folders: dict[str, Path] | None = None
    if release:
        try:
            folders = staged(layout, layer_id)
        except ValueError as error:
            return [str(error)]
        problems += release_problems(layout, layer_id, folders)
    nested: dict[str, list[Path]] = {}
    for layer in mods:
        try:
            nested[layer.id] = nested_folders(layout, layer.id)
            if release:
                continue
            if guard.ships(layout, layer.id):
                guard.rewrite(layout, layer.id, guarded(out, layer))
            if mod_release.absent_donors(layout, layer.id):
                clips = donated(out, layer)
                shutil.rmtree(clips, ignore_errors=True)
                clips.mkdir(parents=True)
                mod_release.copy_donor_clips(layout, layer.id, clips)
        except ValueError as error:  # a SourceError too
            problems.append(f'{layer.id}: {error}')
    if problems:
        return problems
    out.mkdir(parents=True, exist_ok=True)
    (out / 'openmw.cfg').write_text(
        profile(layout, cfg.read_text(encoding='utf-8'), out, nested, layer_id,
                absent_scripts(layout, mods), folders), encoding='utf-8')
    for name in COPIED:
        if (user / name).is_file() and not (out / name).exists():
            shutil.copyfile(user / name, out / name)
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--user-config', type=Path, default=USER_CONFIG,
                        help="the player's OpenMW config directory")
    parser.add_argument('--out', type=Path, help='the profile directory (default '
                        'tmp/playtest, then -<layer> with --layer and -release with '
                        '--release)')
    parser.add_argument('--layer', default='',
                        help="play this layer's set (default: the game of every set "
                        'that loads with the bundle)')
    parser.add_argument('--release', action='store_true',
                        help='play the release folders, staged afresh')
    parser.add_argument('--list', action='store_true',
                        help="print the game's mod layers in tree order and write nothing")
    args = parser.parse_args(argv)
    layout = tree()
    layer = layout.layer(args.layer).id if args.layer else None
    if args.list:
        here = {item.id for item in order(layout, layer)}
        print('\n'.join(item.id for item in layout.mods() if item.id in here))
        return 0
    name = '-'.join(['playtest', *filter(None, [layer, args.release and 'release'])])
    out = (args.out or layout.root / 'tmp' / name).resolve()
    problems = write(layout, args.user_config, out, layer, args.release)
    for problem in problems:
        print(f'playtest: {problem}', file=sys.stderr)
    if problems:
        return 1
    print(out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
