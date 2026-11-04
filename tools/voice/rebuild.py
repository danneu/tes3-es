"""Rebuild the stale mod layers the voice tools need, one rebuild at a time
(plan/261104-1610/D1, D3, D6).

A rebuild makes what `just build <layer>` makes for each stale mod layer,
in its out folder, with two differences (plan/261104-1610/RI4). Each
parent the layers share is aligned and built once, not once per layer.
And nothing is installed: every step runs with `OPENMW_DATA` cleared, so
the parent's build keeps to the repository. Every step carries one chain
start in `BUILD_STARTED_NS`, taken before the first parent step, so a
change landing during any step leaves its layers stale
(tools/build/outputs.py#started_ns).

The parent steps run the justfile's own recipes; the mod steps are the
mod branch of `just build`, so the chain stays the recipe's.

Rebuilds hold a lock file under the repository's tmp folder, so two voice
tools never write a layer's build files at once. A second request waits,
then rebuilds only the layers still stale. A `just build` run by hand
takes no lock (plan/261104-1610/AR1).
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import subprocess

from tools.build import outputs
from tools.layout import TMP, Tree
from tools.mods import renames
from tools.mods import source as mod_source
from tools.voice import lines

# A build step: the command and its environment, run in the repository;
# returns the exit code and everything the step printed.
Runner = Callable[[list[str], dict[str, str], Path], tuple[int, str]]
# The lock file, under the repository's tmp folder.
LOCK = 'voice-rebuild.lock'
# How many of a failed step's last lines its error shows; `output` has all.
SHOWN_LINES = 30


class RebuildError(RuntimeError):
    """A rebuild that left `layers` stale; `output` is what the failed
    step printed, if any."""

    def __init__(self, message: str, layers: list[str], output: str = '') -> None:
        super().__init__(message)
        self.layers = layers
        self.output = output


class StillStale(RebuildError):
    """A layer whose rebuild finished but which an input changed during."""


def run_step(command: list[str], env: dict[str, str], cwd: Path) -> tuple[int, str]:
    """Run one build step, its output captured."""
    try:
        done = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, check=False)
    except OSError as error:
        return 127, str(error)
    return done.returncode, done.stdout


def stale(layout: Tree, layers: Iterable[str]) -> list[str]:
    """The mod layers of `layers` whose build is stale or unverifiable
    (tools/voice/lines.py#fresh), in the order given."""
    found: list[str] = []
    for layer in layers:
        try:
            lines.fresh(layout, layer)
        except (lines.StaleBuild, mod_source.SourceError):
            found.append(layer)
    return found


def child_env(started: int) -> dict[str, str]:
    """The environment of every step: this one's, with no install folder
    and the chain's start."""
    env = {name: value for name, value in os.environ.items() if name != 'OPENMW_DATA'}
    env[outputs.STARTED] = str(started)
    return env


def steps(layout: Tree, layers: list[str]) -> list[tuple[list[str], list[str]]]:
    """The commands that rebuild `layers`, each with the layers that wait
    on it: each parent's alignment and build once, then each layer's
    source check and generation."""
    parents: dict[str, list[str]] = {}
    for layer in layers:
        parent = layout.layer(layer).parent
        if parent is not None:
            parents.setdefault(parent, []).append(layer)
    found: list[tuple[list[str], list[str]]] = []
    for parent, children in parents.items():
        found += [(['just', 'align', parent], children), (['just', 'build', parent], children)]
    for layer in layers:
        found += [(['python3', '-m', 'tools.checks.mod_source', '--layer', layer], [layer]),
                  (['python3', '-m', 'tools.mods.generate', 'build', '--layer', layer], [layer])]
    return found


@contextmanager
def one_at_a_time(layout: Tree, note: Callable[[str], None]) -> Iterator[None]:
    """Hold the voice tools' rebuild lock, waiting for another holder."""
    path = layout.root / TMP / LOCK
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            note('waiting for another voice-tool rebuild to finish')
            fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def rebuild(layout: Tree, layers: Iterable[str], run: Runner | None = None,
            note: Callable[[str], None] | None = None) -> list[str]:
    """Rebuild each stale mod layer of `layers` (module doc) and return
    those rebuilt, in the order given; none when all are current. Raise
    `RebuildError` with the failed step's output, or `StillStale` naming
    a layer an input changed during its rebuild. `note` hears progress."""
    say = note or (lambda _text: None)
    step = run or run_step
    wanted = list(layers)
    with one_at_a_time(layout, say):
        todo = stale(layout, wanted)
        if not todo:
            return []
        for layer in todo:
            try:
                renames.Maps(layout, layer)
            except renames.MapError as error:
                raise RebuildError(f'cannot rebuild {layer}: {error}', [layer]) from error
        say(f"rebuilding {', '.join(todo)}: {'its' if len(todo) == 1 else 'their'} "
            f"build is stale")
        env = child_env(outputs.clock_ns(layout.tmp(todo[0])))
        for command, waiting in steps(layout, todo):
            code, output = step(command, env, layout.root)
            if code != 0:
                shown = '\n'.join(output.rstrip().splitlines()[-SHOWN_LINES:])
                raise RebuildError(f"rebuilding {', '.join(waiting)}: `{' '.join(command)}` "
                                   f"failed (exit {code}):\n{shown}", waiting, output)
        left = stale(layout, todo)
        if left:
            raise StillStale(f"{', '.join(left)} went stale again: an input changed while "
                             f"it was rebuilt; run again", left)
        say(f"rebuilt {', '.join(todo)}")
        return todo
