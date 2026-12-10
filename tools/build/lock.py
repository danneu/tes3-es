"""The build lock: one build at a time writes a checkout's built files.

Every builder holds it while it writes the out and tmp folders: `just
build` and `just align` (each recipe runs itself again under `main`), a
voice tool's rebuild (tools/voice/rebuild.py#rebuild) and a check run's
build jobs (tools/checks/runner.py#Rebuild). A check run's snapshot links
the checkout's out and tmp folders (tools/checks/runner.py#snapshot), so
one lock file serves the checkout and all its snapshots. A mod layer's
build chain reads its parent's built files from its start to its seal
(tools/build/record.py), so a holder keeps the lock for the whole chain,
and no other build can rewrite a file the chain read.

A holder's build steps hold it through their parent: each runs with
`HELD` in its environment (`held_env`), and a process that finds `HELD`
takes no lock of its own. Without it, a step's `just build` would wait
forever on the lock its own chain holds.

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

# The lock file, under the checkout's tmp folder.
LOCK = 'build.lock'
# Set in the environment of every process whose ancestor holds the lock.
HELD = 'TES3ES_BUILD_LOCK'


def held_env(base: Mapping[str, str]) -> dict[str, str]:
    """`base`, marked as run by a holder of the lock."""
    return {**base, HELD: '1'}


@contextmanager
def held(layout: Tree, note: Callable[[str], None]) -> Iterator[None]:
    """Hold the build lock, waiting while another builder holds it; take
    none when an ancestor holds it (`HELD`)."""
    if os.environ.get(HELD):
        yield
        return
    path = layout.root / TMP / LOCK
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a') as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            note('waiting for another build to finish')
            fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def run(layout: Tree, command: list[str], cwd: Path | None = None) -> int:
    """Run `command` holding the lock (`held`), with `HELD` set; return
    its exit code."""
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
