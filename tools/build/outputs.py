"""Write a layer's built files so that a failed step keeps the old ones.

Each command makes its output beside the target and moves it into place by
rename only once it is complete (plan/261104-1610/D5, D7). A failure, or an
interruption before the rename, leaves the previous file as it was, and a
reader never sees a partial one.

`plugins` joins each plugin directory into one JSON (tools/tree/split.py),
writes its Spanish masters' sizes (tools/build/master_sizes.py) and converts
it with tes3conv into a stage folder. A later plugin takes the sizes of the
staged masters, which are the ones this build makes. Only once every plugin
converted does `publish` move each one into the out folder, so a failed
join or conversion leaves the previous plugins as they were. An
interruption while it publishes may leave old and new plugins side by side,
each one whole; a mod layer built on them stays stale, since their sources
changed.

`convert` is one tes3conv run (tools/mods/source.py#tes3conv): `just align`
dumps the English masters through it, so a reader such as voice-ui sees a
whole dump, old or new.

`archive` packs a folder into a TES3 BSA and verifies it before it
replaces the old archive.

Usage:
    python3 -m tools.build.outputs plugins --layer ID
    python3 -m tools.build.outputs convert <source> <target>
    python3 -m tools.build.outputs archive <tool> <folder> <archive>
"""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from tools.build import master_sizes
from tools.layout import Tree, tree
from tools.mods import source as mod_source
from tools.tree import split

# The stage folder under the layer's tmp folder.
STAGE = 'plugins-stage'


class StepFailed(RuntimeError):
    """A build step that failed; its previous output is kept."""


def plugins(layout: Tree, layer: str) -> list[Path]:
    """Convert every plugin of `layer` into the stage folder, then publish
    them; return the published plugins. A failure raises before anything in
    the out folder changes."""
    name = layout.layer(layer).id
    tmp = layout.tmp(name)
    stage = tmp / STAGE
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    for folder in layout.plugin_dirs(name):
        plugin = folder.name
        print(f'build: {plugin}', flush=True)
        joined = tmp / f'{plugin}.json'
        split.join(str(folder), str(joined))
        master_sizes.fill_file(joined, stage)
        # tes3conv takes the file type from the output's extension, not the
        # header, so the master file is written as .esm and keeps its .esp
        # name (TOOL-0561).
        converted = stage / f'{plugin}.esm'
        mod_source.tes3conv(joined, converted)
        os.replace(converted, stage / f'{plugin}.esp')
    return publish(stage, layout.out(name))


def publish(stage: Path, out: Path) -> list[Path]:
    """Move each staged plugin into `out` by rename, then delete every
    other plugin there: one the layer no longer makes, or a numbered backup
    tes3conv left (name.000.esp)."""
    out.mkdir(parents=True, exist_ok=True)
    made = sorted(stage.glob('*.esp'))
    for path in made:
        os.replace(path, out / path.name)
    names = {path.name for path in made}
    for path in out.glob('*.esp'):
        if path.name not in names:
            path.unlink()
    return [out / path.name for path in made]


def archive(tool: str, folder: Path, target: Path) -> None:
    """Pack `folder` into the BSA `target` with the archive tool `tool`
    (dream_archivetool's commands), verified before it replaces the old."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        part = Path(scratch) / target.name
        for args in (['create', str(part), str(folder), '--format', 'tes3'],
                     ['verify', str(part), '--read-payloads']):
            try:
                subprocess.run([tool, *args], check=True)
            except (OSError, subprocess.CalledProcessError) as error:
                raise StepFailed(f'{tool} {args[0]} {target.name}: {error}') from error
        part.chmod(0o644)
        os.replace(part, target)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    commands = parser.add_subparsers(dest='command', required=True)
    built = commands.add_parser('plugins', help="the layer's plugins into its out folder")
    built.add_argument('--layer', default='', help='the layer (default: the root layer)')
    converted = commands.add_parser('convert', help='one tes3conv run')
    converted.add_argument('source', type=Path)
    converted.add_argument('target', type=Path)
    packed = commands.add_parser('archive', help='a folder into a TES3 BSA')
    packed.add_argument('tool')
    packed.add_argument('folder', type=Path)
    packed.add_argument('target', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'plugins':
            plugins(tree(), args.layer)
        elif args.command == 'convert':
            mod_source.tes3conv(args.source, args.target)
        else:
            archive(args.tool, args.folder, args.target)
    except (mod_source.SourceError, master_sizes.MissingMaster, StepFailed) as error:
        print(f'build: {error}', file=sys.stderr)
        print('build: the previous output is kept', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
