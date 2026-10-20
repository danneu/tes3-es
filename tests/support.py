"""Shared test setup: the one place that puts the tools on sys.path.

Every test imports it before any tool (`from support import ROOT`).
`python3 -m unittest discover -s tests` already puts tests/ on the path,
so this module is importable from each test file.
"""
import sys
from pathlib import Path

# The tools live in tools/ and tools/pass6/ until the tools package
# replaces this insert (plan/261020-0900, C3).
_TOOLS = Path(__file__).resolve().parent.parent / 'tools'
for _directory in (_TOOLS / 'pass6', _TOOLS):
    if str(_directory) not in sys.path:
        sys.path.insert(0, str(_directory))

from repo import ROOT  # noqa: E402

__all__ = ['ROOT']
