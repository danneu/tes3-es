"""Rebuild the records of the stale mod layers the voice tools need, one
rebuild at a time (plan/261104-1610/D1, D3, D6; plan/261105-0615/D3).

A rebuild makes the records `just build <layer>` makes for each mod layer
whose records are stale (tools/build/record.py), and not its plugin file:
the voice tools never read it, so they never wait for the parent's plugin
build. Each translation layer the layers' maps read (their parent, or a
mod parent's own) is aligned once per chain. When every stale layer at
a depth has a parent rebuilt here, they share that alignment (`rebuild`).
Every step runs with `OPENMW_DATA` cleared, so nothing is installed. Every
step carries one chain start in `BUILD_STARTED_NS`, taken before the
first parent step, and records what it reads: the parent's steps into a
folder each layer's record shares, each layer's own steps into its own.
A last step per layer seals its record from both, as the recipe does.

`steps` also makes the plugin's chain, the parent's plugin build and each
layer's pack, for the check runner, which runs both chains
(tools/checks/runner.py#Rebuild). The parent steps run the justfile's own
recipes; the mod steps are those of the mod branch of `just build`, so
each chain stays the recipe's.

A rebuild holds the build lock (tools/build/lock.py), as every builder
does, so no other build writes a layer's build files during its chain. A
second request waits, then rebuilds only the layers still stale. The
check runner runs the same `steps` as its own build jobs and holds the
same lock for its whole run (plan/261104-2045/D6). Each step runs marked as
the holder's (`step_env`), so its `just build` takes no lock of its own.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable, Mapping
import os
from pathlib import Path
import subprocess
import sys

from tools.build import lock, outputs, record
from tools.checks import trace
from tools.layout import Tree, tree
from tools.mods import renames
from tools.mods import source as mod_source
from tools.voice import lines

# A build step: the command and its environment, run in the repository;
# returns the exit code and everything the step printed.
Runner = Callable[[list[str], dict[str, str], Path], tuple[int, str]]
# A step of `steps`: its command, the layers that wait on it, and the
# trace folder it records into (none for a seal).
Step = tuple[list[str], list[str], Path | None]
# How many of a failed step's last lines its error shows; `output` has all.
SHOWN_LINES = 30
# Hears a layer's place in its rebuild: the layer, its steps done, its steps
# in all, and what the step now running does ("done" once all are).
Progress = Callable[[str, int, int, str], None]


class RebuildError(RuntimeError):
    """A rebuild that left `layers` stale; `output` is what the failed
    step printed, if any."""

    def __init__(self, message: str, layers: list[str], output: str = '') -> None:
        super().__init__(message)
        self.layers = layers
        self.output = output


class StillStale(RebuildError):
    """A layer whose rebuild finished but whose record does not vouch for
    it: an input changed during the rebuild, or a read it cannot place."""


def run_step(command: list[str], env: dict[str, str], cwd: Path) -> tuple[int, str]:
    """Run one build step, its output captured."""
    try:
        done = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, check=False)
    except OSError as error:
        return 127, str(error)
    return done.returncode, done.stdout


def chained(layout: Tree, layers: Iterable[str]) -> list[str]:
    """Each mod layer of `layers` with its mod ancestors, each ancestor
    before its children and each layer once: the layers a `rebuild` of
    `layers` checks (plan/261126-1044/D2)."""
    out: list[str] = []
    for layer in layers:
        out += [item.id for item in layout.ancestry(layer)
                if item.mod is not None and item.id not in out]
    return out


def stale(layout: Tree, layers: Iterable[str]) -> list[str]:
    """The layers a `rebuild` of `layers` would rebuild now: those of
    `chained` whose records are stale or unverifiable
    (tools/voice/lines.py#fresh), so a dry run names a stale mod parent
    too."""
    return list(why_stale(layout, chained(layout, layers)))


def why_stale(layout: Tree, layers: Iterable[str],
              kind: str = record.RECORDS) -> dict[str, str]:
    """Each mod layer of `layers` whose `kind` product is stale, in the
    order given, with why; the layers share one check of their parent's
    reads (tools/build/record.py#one_load)."""
    found: dict[str, str] = {}
    with record.one_load():
        for layer in layers:
            try:
                record.check(layout, layer, kind)
            except (lines.StaleBuild, mod_source.SourceError) as error:
                found[layer] = str(error)
    return found


def step_env(base: Mapping[str, str], started: int, traced: Path | None) -> dict[str, str]:
    """The environment of a step of the chain: `base`, with the chain's
    start and the folder the step records into, if any, run by the build
    lock's holder (tools/build/lock.py#held_env)."""
    env = lock.held_env({name: value for name, value in base.items()
                         if name != trace.BUILD_ENV})
    env[outputs.STARTED] = str(started)
    if traced is not None:
        env[trace.BUILD_ENV] = str(traced)
    return env


def child_env(started: int, traced: Path | None = None) -> dict[str, str]:
    """The environment of every step of a voice tool's rebuild: this one's
    with no install folder (`step_env`)."""
    return step_env({name: value for name, value in os.environ.items()
                     if name != 'OPENMW_DATA'}, started, traced)


def steps(layout: Tree, layers: list[str], traces: Path,
          packed: Iterable[str] = (), with_parents: bool = True) -> list[Step]:
    """The steps that rebuild the records of `layers` and the plugin files
    of `packed`, recording under `traces`: each parent's alignment once
    for the records and its plugin build once for the plugins, then each
    layer's source check, generation and seal, and its pack and seal
    (module doc). Without `with_parents`, the chain has no parent step and
    each seal reads the layer's own traces alone: the check runner's
    chain of a layer on a mod parent, whose parent steps are jobs the
    run ends first (tools/checks/runner.py#Rebuild)."""
    plugins = list(packed)
    found: list[Step] = []
    # The records align the translation layer their maps read, which is a
    # mod parent's own (tools/layout.py#Tree.translation); the plugins
    # build the parent itself.
    targets: dict[str, dict[str, str]] = {}
    for command, chosen, folder in ((['just', 'align'], layers, 'parent-{}'),
                                    (['just', 'build'], plugins, 'parent-{}-build')):
        if not with_parents:
            break
        parents: dict[str, list[str]] = {}
        for layer in chosen:
            parent = layout.layer(layer).parent
            if parent is not None:
                target = layout.translation(parent) if command[1] == 'align' else parent
                targets.setdefault(folder, {})[layer] = target
                parents.setdefault(target, []).append(layer)
        found += [([*command, parent], children, traces / folder.format(parent))
                  for parent, children in parents.items()]
    for layer in dict.fromkeys([*layers, *plugins]):
        for chosen, folder, own, made, kind in (
                (layers, 'parent-{}', layer, [
                    ['python3', '-m', 'tools.checks.mod_source', '--layer', layer],
                    ['python3', '-m', 'tools.mods.generate', 'build', '--layer', layer]],
                 record.RECORDS),
                (plugins, 'parent-{}-build', f'{layer}-plugin', [
                    ['python3', '-m', 'tools.mods.pack', '--layer', layer]], record.PLUGIN)):
            if layer not in chosen:
                continue
            target = targets.get(folder, {}).get(layer)
            folders = ([traces / folder.format(target)] if target is not None else []) + [
                traces / own]
            sealed = [part for f in folders for part in ('--trace', str(f))]
            kinds = [] if kind == record.RECORDS else ['--kind', kind]
            found += [(command, [layer], traces / own) for command in made]
            found.append((['python3', '-m', 'tools.build.record', 'seal', '--layer', layer,
                           *kinds, *sealed], [layer], None))
    return found


def step_label(command: list[str]) -> str:
    """What a step of `steps` does, in a word or two, for a progress line."""
    if command[:2] == ['just', 'align']:
        return f'aligning {command[2]}'
    if command[:2] == ['just', 'build']:
        return f'building {command[2]}'
    for module, label in (('tools.checks.mod_source', 'checking its source'),
                          ('tools.mods.generate', 'generating'),
                          ('tools.mods.pack', 'packing'),
                          ('tools.build.record', 'sealing')):
        if module in command:
            return label
    return ' '.join(command)


def rebuild(layout: Tree, layers: Iterable[str], run: Runner | None = None,
            note: Callable[[str], None] | None = None,
            progress: Progress | None = None) -> list[str]:
    """Rebuild each stale mod layer of `layers` (module doc) and return
    those rebuilt, in the order given; none when all are current. Raise
    `RebuildError` with the failed step's output, or `StillStale` naming
    a layer whose record does not vouch for its rebuild, and why. `note`
    hears progress lines, and `progress` each layer's steps before each
    step and once they are all done.

    A layer on a mod layer reads its parent's records, so a stale mod
    ancestor is rebuilt first, in a chain of its own, as `just build`
    builds it (plan/261126-1044/D2): each depth of mod ancestry is one
    chain, and a layer is rebuilt only if still stale after the one
    before."""
    say = note or (lambda _text: None)
    wanted = chained(layout, layers)
    depth = {layer: sum(item.mod is not None for item in layout.ancestry(layer))
             for layer in wanted}
    rebuilt: list[str] = []
    traces: Path | None = None
    with lock.held(layout, say):
        for level in sorted(set(depth.values())):
            todo = list(why_stale(layout, [layer for layer in wanted if depth[layer] == level]))
            if not todo:
                continue
            # A freshly built parent vouches for its alignment. Share its
            # product notes so a child still rejects a replaced table.
            if any(layout.layer(layer).parent not in rebuilt for layer in todo):
                traces = None
            traces = chain(layout, todo, run, say, progress, traces)
            rebuilt.extend(todo)
    order = {layer: n for n, layer in enumerate(wanted)}
    return sorted(rebuilt, key=order.__getitem__)


def chain(layout: Tree, todo: list[str], run: Runner | None,
          say: Callable[[str], None], progress: Progress | None, aligned: Path | None) -> Path:
    """Rebuild one depth under the lock. Return the trace root whose
    product notes cover the alignment for the next depth."""
    tell = progress or (lambda _layer, _done, _total, _step: None)
    step = run or run_step
    for layer in todo:
        try:
            renames.Maps(layout, layer)
        except renames.MapError as error:
            raise RebuildError(f'cannot rebuild {layer}: {error}', [layer]) from error
    say(f"rebuilding {', '.join(todo)}: {'its' if len(todo) == 1 else 'their'} "
        f"records are stale")
    started = outputs.clock_ns(layout.tmp(todo[0]))
    traces = aligned or record.begin(layout, todo[0])
    planned = steps(layout, todo, traces, with_parents=aligned is None)
    total = {layer: sum(layer in waiting for _c, waiting, _t in planned) for layer in todo}
    done = dict.fromkeys(todo, 0)
    for command, waiting, traced in planned:
        for layer in waiting:
            tell(layer, done[layer], total[layer], step_label(command))
        if traced is not None:
            traced.mkdir(parents=True, exist_ok=True)
        code, output = step(command, child_env(started, traced), layout.root)
        if code != 0:
            shown = '\n'.join(output.rstrip().splitlines()[-SHOWN_LINES:])
            raise RebuildError(f"rebuilding {', '.join(waiting)}: `{' '.join(command)}` "
                               f"failed (exit {code}):\n{shown}", waiting, output)
        for layer in waiting:
            done[layer] += 1
    for layer in todo:
        tell(layer, done[layer], total[layer], 'done')
    left = why_stale(layout, todo)
    if left:
        raise StillStale(f"{', '.join(left)} went stale again: "
                         + '; '.join(left.values()) + '; run again', list(left))
    say(f"rebuilt {', '.join(todo)}")
    return traces


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Refresh the records a layer's checks read.")
    parser.add_argument('layer')
    args = parser.parse_args(argv)
    try:
        layout = tree()
        layer = layout.layer(args.layer)
        wanted = [item.id for item in [layer, *layout.below(layer.id)] if item.mod is not None]
        if not rebuild(layout, wanted, note=print):
            print(f'{layer.id}: records are current')
    except (RebuildError, ValueError, OSError) as error:
        print(f'build-records: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
