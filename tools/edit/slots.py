"""A cap on how many `batch apply --dry-run` processes run at once.

Each workflow verifier dry-runs its own chunk in its own process, and a
mod layer's dry run loads the whole layer. Many at once thrash the
machine, so each command-line dry run first takes one of a few slot
locks, `fcntl.flock` on files in one folder every worktree of the
repository shares (`folder`), and holds it until it exits. The OS frees
a flock when its process dies, so a crashed run leaves no stale slot.
An in-process dry run (`batch apply-each`, which `just run finish` runs)
takes none: it runs one file at a time, and finish never waits behind
the verifiers (TOOL-0761).
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import time

from tools.layout import TMP, shared_root

# The environment variable that overrides the cap, and the cap without it.
ENV = 'TES3ES_DRY_RUN_SLOTS'
DEFAULT = 3
# How often a waiting run tries the slots again.
POLL_SECONDS = 1.0


def cap(environ: Mapping[str, str] = os.environ) -> int:
    """How many dry runs may hold a slot at once: `ENV`, else `DEFAULT`."""
    raw = environ.get(ENV, '').strip()
    if not raw:
        return DEFAULT
    try:
        value = int(raw)
    except ValueError:
        value = 0
    if value < 1:
        raise ValueError(f'{ENV}={raw!r}: give a whole number of slots, 1 or more')
    return value


def folder(root: Path) -> Path:
    """The slot locks' folder, the same for every worktree of `root`'s repository."""
    return shared_root(root) / TMP / 'locks'


@contextmanager
def held(where: Path, slots: int, note: Callable[[str], None],
         poll: float = POLL_SECONDS) -> Iterator[int]:
    """Hold one of `slots` slot locks in `where` inside the block, and yield
    its number. When all are taken, `note` hears it once and the caller
    waits, trying the slots again every `poll` seconds."""
    where.mkdir(parents=True, exist_ok=True)
    said = False
    while True:
        for number in range(slots):
            handle = (where / f'dry-run-{number}.lock').open('a')
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                handle.close()
                continue
            try:
                yield number
            finally:
                handle.close()    # closing the file frees its lock
            return
        if not said:
            note(f'batch: waiting for a dry-run slot ({slots} in use)')
            said = True
        time.sleep(poll)
