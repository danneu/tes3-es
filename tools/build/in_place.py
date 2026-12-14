"""Write a product only when its bytes change.

A step that writes the same bytes again gives the file a new status, and
every reader that holds it by its status misses: a check's key ('stated'),
a build record's trusted stat (tools/build/record.py#sealed). So a writer
that goes through `write`, or `held` and `note`, leaves a file that holds
its new bytes already as it is.

It knows that without reading the file. A note beside the product, in a
`FOLDER` in its folder, holds the status the file had just after the step
wrote it, and the sha256 of the bytes it wrote. A file that still has
that status, older than `RACY_NS`, holds those bytes: any write since gave
it a new change time. The status is noted only while the path holds the
file the step wrote (its inode, size and modification time from before
the rename), so a replacement by another process in between is never
noted as this step's bytes. Only a file in a layer's tmp folder gets a
note (`placed`); elsewhere a write always writes.

No build or check trace holds a note (`is_cache`,
tools/checks/trace.py#ignored), and the stats here go through the stat no
recorder wraps: a note decides only whether a step writes the bytes it
computed, never what the file ends up holding. A check that leaves a
product in place lists it as a declared output, so its key still holds it
(tools/checks/runner.py#declared_outputs). The tracer imports this module
before its hook goes in, so it imports nothing of this repository but the
package at its top, and nothing that imports shutil: shutil picks its
removal by descriptor when it is imported, which the tracer refuses, unless
the tracer's stat is in place by then.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
from typing import BinaryIO

import tools

FOLDER = '.in-place'
# The name of a tree's tmp folder (tools/layout.py#TMP).
TMP = 'tmp'
# This checkout's tmp folder (tools/layout.py#TMP; in a check snapshot, the
# snapshot's), spelled as a trace spells a path: absolute, links kept.
TMP_PREFIX = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), 'tmp') + os.sep
# A note's name (`note_path`), its temporary, and a clock probe (`clock_ns`).
ENTRY = re.compile(r'\.?[0-9a-f]{32}\.json(?:\.\d+\.tmp)?|\.clock\.\d+')
# A file or directory whose status changed this close to a measure's start,
# or later, is measured again whatever its status says: a write in the same
# clock tick as the last one can leave every field as it was (git's "racy
# clean" case). Two seconds covers a file system that keeps whole seconds.
RACY_NS = 2_000_000_000


def placed(path: str | os.PathLike[str]) -> bool:
    """Whether the file at `path` gets a note: one in a folder of a tmp
    folder, as a layer's products are (tools/layout.py#Tree.tmp). Elsewhere
    `write` writes every time, and no note folder is made."""
    return os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(path)))) == TMP


def is_cache(path: str) -> bool:
    """Whether `path`, absolute and normalized (a trailing separator
    allowed), is a note folder under this checkout's tmp folder or a file in
    one, or a note's file (`ENTRY`) in one that `placed` names in any tree:
    a test's tree notes its products too. Any other name in a folder of
    that name outside this checkout is no note."""
    if FOLDER not in path:
        return False
    folder, name = os.path.split(path.rstrip(os.sep))
    if path.startswith(TMP_PREFIX):
        return name == FOLDER or os.path.basename(folder) == FOLDER
    return (os.path.basename(folder) == FOLDER and placed(folder)
            and ENTRY.fullmatch(name) is not None)


def status(path: str | os.PathLike[str]) -> list[int] | None:
    """A file's inode, size, modification and change times, unrecorded
    (module doc); None when it is missing."""
    try:
        st = tools._stat(path)
    except OSError:
        return None
    return [st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def note_path(path: str | os.PathLike[str]) -> Path:
    """The note of the product at `path`, beside it: named by the file's
    name, so a check snapshot, which reaches the folder through a link,
    shares it."""
    where = Path(path)
    named = hashlib.sha256(where.name.encode('utf-8')).hexdigest()[:32]
    return where.parent / FOLDER / f'{named}.json'


def clock_ns(path: str | os.PathLike[str]) -> int:
    """The file system's clock now: the change time of a file made in the
    note folder of the product at `path` (tools/build/outputs.py#clock_ns)."""
    folder = note_path(path).parent
    folder.mkdir(parents=True, exist_ok=True)
    probe = folder / f'.clock.{os.getpid()}'
    handle = os.open(probe, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        return os.fstat(handle).st_ctime_ns
    finally:
        os.close(handle)
        probe.unlink(missing_ok=True)


def held(path: str | os.PathLike[str], sha: str) -> list[int] | None:
    """The status that shows the file at `path` holds the bytes whose
    sha256 is `sha` already (module doc), or None."""
    if not placed(path):
        return None
    try:
        noted = json.loads(note_path(path).read_text(encoding='utf-8'))
        now = clock_ns(path)
    except (OSError, ValueError):
        return None
    sig = status(path)
    if sig is None or noted != [sig, sha] or max(sig[2], sig[3]) >= now - RACY_NS:
        return None
    return sig


def before_rename(stream: BinaryIO) -> list[int]:
    """The inode, size and modification time of a file being written,
    taken from its open stream before the rename that publishes it, which
    keeps all three."""
    stream.flush()
    st = os.fstat(stream.fileno())
    return [st.st_ino, st.st_size, st.st_mtime_ns]


def note(path: str | os.PathLike[str], sha: str, kept: list[int] | None = None,
         made: list[int] | None = None) -> None:
    """Note that the file at `path` holds the bytes whose sha256 is `sha`,
    while it still has the status `held` kept it by, or is the file the
    step wrote (`made`, from `before_rename`); otherwise drop the note, so
    the next step writes the file. A failure leaves no note."""
    if not placed(path):
        return
    target = note_path(path)
    sig = status(path)
    part = target.with_name(f'.{target.name}.{os.getpid()}.tmp')
    try:
        if sig is None or not (sig == kept or sig[:3] == made):
            target.unlink(missing_ok=True)
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        part.write_text(json.dumps([sig, sha]) + '\n', encoding='utf-8')
        os.replace(part, target)
    except OSError:
        part.unlink(missing_ok=True)


def write(path: str | os.PathLike[str], data: bytes) -> bool:
    """Put `data` at `path` whole, by rename, unless the file holds it
    already; return whether it wrote."""
    sha = hashlib.sha256(data).hexdigest()
    kept = held(path, sha)
    if kept is not None:
        return False
    from tools.tree.atomic import atomic_binary  # imports shutil (module doc)
    with atomic_binary(path) as stream:
        stream.write(data)
        made = before_rename(stream)
    note(path, sha, made=made)
    return True

