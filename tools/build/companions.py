"""The companion files the engine reads beside a content file: which kinds
the build writes, and their bytes (plan/261112-1826/D3, D10).

Its own module so the writers (tools/links/phrase_forms.py#build,
tools/tree/cel_files.py#build, tools/links/markup.py#write), the release's
copy and the `build` check's declared outputs share one list and one
format without importing each other.
"""
from __future__ import annotations

from collections.abc import Iterable

# Each suffix names a `<plugin stem><suffix>` file the build writes into a
# layer's out folder. tools/build/release.py#copy_companions ships each
# beside its plugin and tools/checks/runner.py#declared_outputs declares its
# OPENMW_DATA copy, so a kind built here cannot be left out of either.
SUFFIXES: tuple[str, ...] = ('.top', '.cel', '.mrk')
ENCODING = 'cp1252'


def companion_bytes(rows: Iterable[tuple[str, str]]) -> bytes:
    """The file the engine reads for `.top`, `.cel` and `.mrk` alike: one
    `key<TAB>value` per line, CRLF, in Windows-1252
    (references/openmw/components/translation/translation.cpp#Storage::loadDataFromStream
    strips the CR and decodes through the game's encoder)."""
    return ''.join(f'{key}\t{value}\r\n' for key, value in rows).encode(ENCODING)
