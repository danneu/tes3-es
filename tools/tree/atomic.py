"""Publish complete files by replacing temporary siblings."""

from collections.abc import Iterator
from contextlib import contextmanager
import os
from pathlib import Path
import stat
import tempfile
from typing import IO, Any, BinaryIO, TextIO, cast


@contextmanager
def _atomic(path: str | os.PathLike[str], mode: str, **options: Any) -> Iterator[IO[Any]]:
    """Keep the old destination on write/flush failure; clean temporary files."""
    destination = Path(path)
    fd, temporary = tempfile.mkstemp(prefix='.' + destination.name + '.',
                                     dir=destination.parent)
    try:
        with os.fdopen(fd, mode, **options) as stream:
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
        if destination.exists():
            os.chmod(temporary, stat.S_IMODE(destination.stat().st_mode))
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


@contextmanager
def atomic_text(path: str | os.PathLike[str]) -> Iterator[TextIO]:
    """A UTF-8 text file published whole or not at all."""
    with _atomic(path, 'w', encoding='utf-8', newline='') as stream:
        yield cast(TextIO, stream)


@contextmanager
def atomic_binary(path: str | os.PathLike[str]) -> Iterator[BinaryIO]:
    """A binary file published whole or not at all."""
    with _atomic(path, 'wb') as stream:
        yield cast(BinaryIO, stream)
