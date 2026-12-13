"""Write a layer's built files so that a failed step keeps the old ones.

Each command makes its output beside the target and moves it into place by
rename only once it is complete (plan/261104-1610/D5, D7). A failure, or an
interruption before the rename, leaves the previous file as it was, and a
reader never sees a partial one.

`plugins` joins each plugin directory into one JSON (tools/tree/split.py),
writes its Spanish masters' sizes (tools/build/master_sizes.py) and converts
it with tes3conv into a stage folder new to the run. A later plugin takes
the sizes of the staged masters, which are the ones this build makes. Only
once every plugin converted does `publish` move each one into the out
folder, so a failed join or conversion leaves the previous plugins as they
were. An interruption while it publishes may leave old and new plugins side
by side, each one whole; a mod layer built on them stays stale, since their
sources changed. A plugin the layer no longer makes stays in the out
folder: nothing reads one there by listing it (the install and the release
copy the plugins the layout names).

`convert` is one tes3conv run (tools/mods/source.py#tes3conv): `just align`
dumps the English masters through it, so a reader such as voice-ui sees a
whole dump, old or new. It keeps a dump that is already the master's
(TOOL-0589): a note in `CONVERTED` beside it, named by the master's
trusted stat, what tes3conv resolves to and the dump's stat, holds the
dump's digest. A dump is kept only when such a note exists and its bytes
still have that digest, so readers that key a cache on its time keep their
cache. It never opens the master: a build chain's record holds the master
by name and digest (tools/build/record.py#Sealer.masters), and a read
would add its install path. It opens a dump only to keep it: a chain that
reads a file and then rewrites it cannot vouch for it, so a dump whose
bytes left its note's digest leaves that record unverified, as any change
during a chain does.

`archive` packs a folder into a TES3 BSA and verifies it before it
replaces the old archive.

`started` prints the moment a mod layer's build chain begins reading its
inputs (plan/261104-1610/D4): `just build` exports it as `BUILD_STARTED_NS` before
the parent's alignment and build, and the record of what the chain read
holds every input to it: one changed at or after it cannot be vouched for
(tools/build/record.py, plan/261104-1800/D1).

Usage:
    python3 -m tools.build.outputs plugins --layer ID
    python3 -m tools.build.outputs convert <source> <target>
    python3 -m tools.build.outputs archive <tool> <folder> <archive>
    python3 -m tools.build.outputs started --layer ID
"""
from __future__ import annotations

import argparse
import filecmp
import glob
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from tools.build import products
from tools.layout import Tree, tree
from tools.mods import source as mod_source
from tools.tree import split

# The name prefix of each run's stage folder under the layer's tmp folder.
STAGE = 'plugins-stage-'
# The environment variable that carries a build chain's start, in
# nanoseconds on the file system's clock (`started_ns`).
STARTED = 'BUILD_STARTED_NS'
# The folder beside the dumps that holds each one's note (`convert`).
CONVERTED = '.converted'
# A stat this close to now may not show a second change in the same clock
# tick; tools/checks/cache.py#RACY_NS, which a chain step does not import
# (each module a step imports is an input of the chain's record).
RACY_NS = 2_000_000_000
# Where a program found outside the nix store lives (tools/checks/cache.py#STORE).
STORE = '/nix/store/'


class StepFailed(RuntimeError):
    """A build step that failed; its previous output is kept."""


def plugins(layout: Tree, layer: str) -> list[Path]:
    """Convert every plugin of `layer` into the stage folder, then publish
    them; return the published plugins. A failure raises before anything in
    the out folder changes."""
    # Imported here: only the plugin build reads a master's size, and a mod
    # layer's records, whose chain runs `convert`, may not depend on one
    # (tools/build/record.py).
    from tools.build import master_sizes
    name = layout.layer(layer).id
    tmp = layout.tmp(name)
    tmp.mkdir(parents=True, exist_ok=True)
    # A new folder each run, so the check runner keys nothing on what lies
    # in it (TOOL-0678); a fixed one it would list after the job's own writes.
    stage = Path(tempfile.mkdtemp(dir=tmp, prefix=STAGE))
    try:
        made: list[str] = []
        for folder in layout.plugin_dirs(name):
            plugin = folder.name
            print(f'build: {plugin}', flush=True)
            # Joined in the stage and moved beside the layer's other files
            # only when its bytes differ, as `publish` does the plugin: a
            # rewrite each run changes its stat, and a check that keys on it
            # reruns every run (TOOL-XXXD).
            joined = stage / f'{plugin}.json'
            split.join(str(folder), str(joined))
            try:
                master_sizes.fill_file(joined, stage)
            except master_sizes.MissingMaster as error:
                raise StepFailed(str(error)) from error
            publish(stage, [joined.name], tmp)
            joined = tmp / joined.name
            # tes3conv takes the file type from the output's extension, not
            # the header, so the master file is written as .esm and keeps
            # its .esp name (TOOL-0561).
            converted = stage / f'{plugin}.esm'
            mod_source.tes3conv(joined, converted)
            os.replace(converted, stage / f'{plugin}.esp')
            made.append(f'{plugin}.esp')
        return publish(stage, made, layout.out(name))
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def publish(stage: Path, made: list[str], out: Path) -> list[Path]:
    """Move each plugin `made` names from `stage` into `out` by rename. A
    plugin whose bytes `out` already holds stays as it is, so a check that
    keys on its stat (TOOL-0679) reuses. It neither lists `out` nor deletes
    a file there: another step's output (the errata,
    tools/build/errata.py#build) stays that step's, and a listing of a
    folder the build writes would keep the check runner from reusing it
    (TOOL-0687)."""
    out.mkdir(parents=True, exist_ok=True)
    for plugin in made:
        path, target = stage / plugin, out / plugin
        if target.is_file() and filecmp.cmp(path, target, shallow=False):
            path.unlink()
        else:
            os.replace(path, target)
    return [out / plugin for plugin in made]


def steady(path: Path, now: int) -> list[int] | None:
    """A file's stat as a note may trust it, or None when it is missing or
    too recent (tools/build/record.py#steady)."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    if max(st.st_mtime_ns, st.st_ctime_ns) >= now - RACY_NS:
        return None
    return [st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def converter(now: int) -> str | None:
    """What tes3conv resolves to: its store path, or a path elsewhere with
    its trusted stat; None when it cannot be trusted."""
    found = shutil.which(os.environ.get('TES3CONV') or 'tes3conv')
    if found is None:
        return None
    real = os.path.realpath(found)
    if real.startswith(STORE):
        return real
    sig = steady(Path(real), now)
    return None if sig is None else f'{real} {sig}'


def note_path(source: Path, target: Path, now: int) -> Path | None:
    """The note that would vouch for `target` as `source`'s dump now, or
    None when an input is missing or too recent to trust by its stat."""
    master = steady(source, now)
    program = converter(now)
    try:
        dumped = os.stat(target)
    except OSError:
        return None
    if master is None or program is None:
        return None
    sig = [dumped.st_ino, dumped.st_size, dumped.st_mtime_ns, dumped.st_ctime_ns]
    key = json.dumps([os.path.realpath(source), master, program, sig])
    name = f'{target.name}.{hashlib.sha256(key.encode()).hexdigest()[:32]}.json'
    return target.parent / CONVERTED / name


def file_sha(path: Path) -> str:
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def convert(source: Path, target: Path) -> bool:
    """Dump `source` to `target` with tes3conv unless a note vouches that
    `target` is its dump already (module doc); return whether it ran."""
    folder = target.parent / CONVERTED
    note = note_path(source, target, clock_ns(target.parent))
    if note is not None and note.is_file():
        try:
            held = json.loads(note.read_text(encoding='utf-8'))['dump']
        except (OSError, ValueError, KeyError, TypeError):
            held = None
        if held is not None and file_sha(target) == held:
            return False
    # The master and converter as tes3conv will read them: a note may name
    # them only if they are trusted now and unchanged once it has run.
    began = clock_ns(target.parent)
    read = (steady(source, began), converter(began))
    # The digest is of the bytes this run made, taken before they replace
    # the dump: another writer may replace it after (tools/build/products.py).
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        part = Path(scratch) / target.name
        made = mod_source.tes3conv(source, part)
        os.replace(part, target)
    products.made(target, made)
    # The note names the stats seen before and after, and a keep hashes the
    # dump again, so a dump another writer put there is never kept as this.
    now = clock_ns(target.parent)
    note = note_path(source, target, now)
    if (None in read or (steady(source, now), converter(now)) != read
            or note is None or note_path(source, target, clock_ns(target.parent)) != note):
        return True
    for old in folder.glob(f'{glob.escape(target.name)}.*.json') if folder.is_dir() else ():
        if old != note:
            old.unlink(missing_ok=True)
    folder.mkdir(exist_ok=True)
    part = folder / f'.{note.name}.{os.getpid()}.tmp'
    part.write_text(json.dumps({'dump': made}) + '\n', encoding='utf-8')
    os.replace(part, note)
    return True


def archive(tool: str, folder: Path, target: Path) -> str:
    """Pack `folder` into the BSA `target` with the archive tool `tool`
    (dream_archivetool's commands), verified before it replaces the old;
    return the digest of the bytes this run made, taken before the
    replace, as another writer may replace `target` after it."""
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
        made = file_sha(part)
        os.replace(part, target)
    return made


def clock_ns(folder: Path) -> int:
    """The file system's clock now, in nanoseconds: the mtime of a file
    made in `folder`. A file written later gets a time no earlier, which
    `time.time_ns()` does not promise: a file system may stamp files from
    a coarser clock that lags it."""
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=folder, prefix='.clock-') as probe:
        return os.fstat(probe.fileno()).st_mtime_ns


def started_ns(layout: Tree, layer: str) -> int:
    """When the build of mod layer `layer` began reading its inputs: the
    chain's start that `STARTED` carries when a caller set it, or now on
    the clock of its tmp folder's file system."""
    value = os.environ.get(STARTED, '')
    if not value:
        return clock_ns(layout.tmp(layer))
    try:
        return int(value)
    except ValueError:
        raise StepFailed(f'{STARTED}={value!r} is not a time in nanoseconds') from None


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
    began = commands.add_parser('started', help="a mod layer's build chain's start")
    began.add_argument('--layer', default='', help='the mod layer')
    args = parser.parse_args(argv)
    try:
        if args.command == 'plugins':
            plugins(tree(), args.layer)
        elif args.command == 'started':
            layout = tree()
            layer = layout.layer(args.layer).id
            if not os.environ.get(STARTED, ''):
                # Before the chain's start (tools/mods/source.py#dump_each).
                mod_source.dump_each(layout, [layer])
            print(started_ns(layout, layer))
        elif args.command == 'convert':
            convert(args.source, args.target)
        else:
            archive(args.tool, args.folder, args.target)
    except (mod_source.SourceError, StepFailed) as error:
        print(f'build: {error}', file=sys.stderr)
        print('build: the previous output is kept', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
