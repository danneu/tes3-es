"""Directory listings, and what is read from them, cached under each
directory's modification time.

The voice UI derives its state from thousands of files on every request
(the Spanish clips, the candidates' metadata). Adding, removing or
replacing a file changes its directory's mtime, so one stat per directory
tells which listings still hold, and edits made outside the server (a git
checkout, a CLI tool) show up on the next request. Every writer here
replaces files whole (`store.write_json`, `atomic_binary`), never in place.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import os
import time
from typing import Any, Callable, Iterator, TypeVar

T = TypeVar("T")

# A directory changed this recently is read afresh and never cached: a
# coarse filesystem clock can give two changes one mtime, so a listing
# cached between them would hide the second (git's "racy clean" rule).
RACY_NS: int = 2_000_000_000


@dataclass
class Listing:
    """One directory's subdirectory and file names, sorted, plus the values
    callers derived from it, which stay valid exactly as long as it does."""

    dirs: tuple[str, ...]
    files: tuple[str, ...]
    derived: dict[str, Any] = field(default_factory=dict)


class DirCache:
    """Serves directory listings that cost one stat each while unchanged.
    Safe across the server's threads: a race only repeats a read."""

    def __init__(self) -> None:
        self._dirs: dict[str, tuple[int, Listing]] = {}

    def listing(self, directory: str) -> Listing | None:
        """Return the directory's listing, or None when it is not a directory."""
        now = time.time_ns()
        try:
            mtime = os.stat(directory).st_mtime_ns
        except OSError:
            self._dirs.pop(directory, None)
            return None
        cached = self._dirs.get(directory)
        if cached is not None and cached[0] == mtime:
            return cached[1]
        dirs: list[str] = []
        files: list[str] = []
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    (dirs if entry.is_dir() else files).append(entry.name)
        except OSError:
            self._dirs.pop(directory, None)
            return None
        found = Listing(tuple(sorted(dirs)), tuple(sorted(files)))
        if mtime < now - RACY_NS:
            self._dirs[directory] = (mtime, found)
        else:
            self._dirs.pop(directory, None)
        return found

    def derive(self, directory: str, name: str, build: Callable[[Listing], T]) -> T | None:
        """Return `build(listing)` for the directory, built once per listing;
        None when it is not a directory. `build` may read the directory's
        files, so the result must not be mutated by callers."""
        found = self.listing(directory)
        if found is None:
            return None
        if name not in found.derived:
            found.derived[name] = build(found)
        return found.derived[name]

    def walk(self, root: str) -> Iterator[tuple[str, Listing]]:
        """Yield every directory under `root`, itself included, with its listing."""
        found = self.listing(root)
        if found is None:
            return
        yield root, found
        for name in found.dirs:
            yield from self.walk(os.path.join(root, name))
