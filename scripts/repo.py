"""The repository root, found in one place for every tool and test.

The root is the nearest directory above this file that holds the justfile
and .git, so moving a tool to another depth changes nothing here
(plan/261020-0900/D3). Layer paths are not this module's business.
"""
from pathlib import Path


def find_root(start: Path) -> Path:
    """The nearest directory at or above `start` holding justfile and .git."""
    for directory in (start, *start.parents):
        if (directory / 'justfile').is_file() and (directory / '.git').exists():
            return directory
    raise RuntimeError(f'no repository root (justfile and .git) above {start}')


ROOT: Path = find_root(Path(__file__).resolve().parent)
