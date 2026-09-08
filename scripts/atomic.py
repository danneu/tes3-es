"""Publish complete UTF-8 files by replacing temporary siblings."""

from collections.abc import Iterator
from contextlib import contextmanager
import os
from pathlib import Path
import stat
import tempfile
from typing import TextIO


@contextmanager
def atomic_text(path: str | os.PathLike[str]) -> Iterator[TextIO]:
    """Keep the old destination on write/flush failure; clean temporary files."""
    destination = Path(path)
    fd, temporary = tempfile.mkstemp(prefix='.' + destination.name + '.',
                                     dir=destination.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as stream:
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
        if destination.exists():
            os.chmod(temporary, stat.S_IMODE(destination.stat().st_mode))
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
