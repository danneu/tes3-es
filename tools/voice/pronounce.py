"""Respell invented names for synthesis (plan/261029-0945).

ElevenLabs reads Spanish text by Spanish rules, so an invented name can come
out with the wrong stress or sound ("Redoran" as re-DO-ran). The layer's
`voice-pronunciations` table maps a written form to the form sent instead
(plan/261029-0945/D2). The voice tools apply it to the words they send and
nowhere else: a record, a subtitle and a take's `text` keep the written form
(plan/261029-0945/I1).

A row matches a whole word, ignoring case, and the respelling keeps the
capital of the word it replaces; every inflected form is its own row
(plan/261029-0945/D4). It applies to the owner's typed spoken text too,
where a typed respelling no longer holds the written form
(plan/261029-0945/D5).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
import re

HEADER: tuple[str, str, str] = ("written", "spoken", "source")


@dataclass(frozen=True)
class Row:
    """One table row: the written form, the form sent, and where it came from."""
    written: str
    spoken: str
    source: str


def read_rows(table: Path) -> list[Row]:
    """The table's rows in file order; [] if the file is missing."""
    if not table.is_file():
        return []
    with table.open(encoding="utf-8", newline="") as stream:
        return [Row(*((row.get(name) or "").strip() for name in HEADER))
                for row in csv.DictReader(stream, delimiter="\t")]


def word_pattern(written: str) -> re.Pattern[str]:
    """`written` as a whole word, ignoring case. A word character is any
    Unicode letter, digit or underscore, so "Redoran" never matches inside
    "Redoranes" nor "khajiita" inside "khajiitas"."""
    return re.compile(rf"(?<!\w){re.escape(written)}(?!\w)", re.IGNORECASE)


def keep_capital(found: str, spoken: str) -> str:
    """`spoken` with the case of the first letter of the word it replaces."""
    if not found or not spoken:
        return spoken
    first = spoken[0].upper() if found[0].isupper() else spoken[0].lower()
    return first + spoken[1:]


def respell(text: str, rows: list[Row]) -> str:
    """`text` with every row's written form replaced by its spoken form."""
    for row in rows:
        if row.written and row.spoken:
            text = word_pattern(row.written).sub(
                lambda match, spoken=row.spoken: keep_capital(match.group(0), spoken), text)
    return text


class Table:
    """A layer's table, read again when the file changes, so an edit takes
    effect in a running voice-ui without a restart."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._stamp: tuple[int, int] | None = None
        self._rows: list[Row] = []

    def rows(self) -> list[Row]:
        try:
            info = self.path.stat()
            stamp: tuple[int, int] | None = (info.st_mtime_ns, info.st_size)
        except FileNotFoundError:
            stamp = None
        if stamp != self._stamp:
            self._rows = read_rows(self.path) if stamp is not None else []
            self._stamp = stamp
        return self._rows

    def respell(self, text: str) -> str:
        return respell(text, self.rows())
