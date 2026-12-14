"""The build lock: the one lock on a checkout's built files.

Whoever writes or reads the out and tmp folders as a whole holds it: `just
build`, `just align` and `just clean` (each recipe runs itself again under
`main`), a voice tool's rebuild (tools/voice/rebuild.py#rebuild) and a
check run, from before its snapshot until its receipt is written
(tools/checks/runner.py#main, #execute). A run's snapshot links the
checkout's out and tmp folders (tools/checks/runner.py#snapshot), so one
lock file serves the checkout and all its snapshots, and while a run goes
on nothing outside it writes a file its checks read. The holder waits;
it never fails for want of the lock.

Two marks in the environment carry the hold down to child processes:

- `HELD`: an ancestor holds the lock, so `held` takes none. Without it, a
  job's `just build` would wait forever on the lock its own run holds.
  A check run sets it for its whole length (`holding`), so its snapshot's
  runner, every job and every job's `then` steps carry it.
- `STEP`: the process is a step of a build, which reads products its own
  chain is still making (tools/build/record.py#building). A check run's
  checks carry `HELD` but not `STEP`, so they still ask a build record
  before they read.

`held_env` sets both: a builder's steps are its holder's.

Usage:
    python3 -m tools.build.lock <command> [<argument>...]
"""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import subprocess
import sys

from tools.layout import TMP, Tree, tree

# The lock file, under the checkout's tmp folder, outside every layer's
# folder, so `just clean` leaves it in place.
LOCK = 'build.lock'
# Set in the environment of every process whose ancestor holds the lock.
HELD = 'TES3ES_BUILD_LOCK'
# Set in the environment of every step of a build (module doc).
STEP = 'TES3ES_BUILD_STEP'


def held_env(base: Mapping[str, str]) -> dict[str, str]:
    """`base`, marked as a step of a build whose holder has the lock."""
    return {**base, HELD: '1', STEP: '1'}


@contextmanager
def held(layout: Tree, note: Callable[[str], None]) -> Iterator[None]:
    """Hold the build lock, waiting while another holds it; take none when
    an ancestor holds it (`HELD`)."""
    if os.environ.get(HELD):
        yield
        return
    path = layout.root / TMP / LOCK
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            note('waiting for another build or check run to finish')
            fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


@contextmanager
def holding(layout: Tree, note: Callable[[str], None]) -> Iterator[None]:
    """Hold the lock (`held`) with `HELD` set in this process's own
    environment, so every child it starts in the block carries it; put
    the environment back after."""
    with held(layout, note):
        before = os.environ.get(HELD)
        os.environ[HELD] = '1'
        try:
            yield
        finally:
            if before is None:
                os.environ.pop(HELD, None)
            else:
                os.environ[HELD] = before


def run(layout: Tree, command: list[str], cwd: Path | None = None) -> int:
    """Run `command` holding the lock (`held`) as a step of the build
    (`held_env`); return its exit code."""
    with held(layout, lambda text: print(text, file=sys.stderr, flush=True)):
        return subprocess.run(command, cwd=cwd, env=held_env(os.environ),
                              check=False).returncode


def main(argv: list[str] | None = None) -> int:
    command = sys.argv[1:] if argv is None else argv
    if not command:
        print(__doc__.split('Usage:')[1].strip(), file=sys.stderr)
        return 2
    return run(tree(), command)


if __name__ == '__main__':
    sys.exit(main())
