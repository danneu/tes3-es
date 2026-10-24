"""A mod layer's declared changes to its mod's logic.

The generator (tools/mods/generate.py) keeps every record's logic the
mod's (plan I2 of docs/plans/20261023-pfp-replacement-layer.md). Where the
layer must change it, the change is a row of the layer's `overrides` part
(tools/layout.py), never a hand edit, and each row names the entry of the
layer's DEVIATIONS.md that states it (tools/checks/deviations.py). A row:

    record    the mod's pin key (tools/mods/source.py#record_key);
    change    `drop-filter <slot>`: the build leaves out the mod's filter in
              that slot; or `unsplit`: the build keeps the mod's line whole
              under the parent's id of the line the parent splits by player
              sex, emits each of the parent's copies DELETED, and takes the
              line's text from the layer's own Spanish alone;
    filters   the fingerprint of the mod's filters the row was written
              against (`filters_fingerprint`), so a new pin that changes
              them refuses the row until someone looks again;
    note      `<DEV id>: <why>`: the entry, which must be live, then a
              brief reason for this row, so the file reads on its own.

A row whose DEV entry is not live, whose fingerprint is not the mod's,
whose slot holds no filter, or that no record of the source uses stops the
build. Only INFO filters and player-sex splits are covered: a layer needs
nothing else yet.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from tools.checks import deviations
from tools.layout import Tree
from tools.mods.source import fingerprint
from tools.tree import keeps

Record = dict[str, Any]

COLUMNS: tuple[str, ...] = ('record', 'change', 'filters', 'note')
DROP = re.compile(r'drop-filter ([0-5])')
UNSPLIT = 'unsplit'
NOTE = re.compile(r'(DEV-[A-Z][A-Z0-9]*-[1-9]\d*): (\S.*)')


class OverrideError(ValueError):
    """An overrides file the build cannot apply."""


@dataclass(frozen=True)
class Override:
    record: str        # the pin key, as the file spells it
    change: str
    filters: str
    dev: str
    where: str         # file:line

    @property
    def slot(self) -> int | None:
        m = DROP.fullmatch(self.change)
        return int(m.group(1)) if m else None


def filters_fingerprint(filters: list[Record] | None) -> str:
    """The digest of an INFO's filters, as a row records it."""
    return fingerprint(list(filters or []))


class Overrides:
    """One layer's rows, by folded pin key; `used` collects the keys a build applied."""

    def __init__(self, rows: list[Override]) -> None:
        self.rows: dict[str, list[Override]] = {}
        for row in rows:
            self.rows.setdefault(row.record.lower(), []).append(row)
        self.used: set[str] = set()

    def __bool__(self) -> bool:
        return bool(self.rows)

    def of(self, key: str) -> list[Override]:
        return self.rows.get(key.lower(), [])

    def unsplit(self, key: str) -> Override | None:
        """The row that keeps the line of pin key `key` whole, if any."""
        return next((row for row in self.of(key) if row.change == UNSPLIT), None)

    def check(self, key: str, rec: Record) -> None:
        """Refuse a row of `key` written against other filters than the mod's."""
        rows = self.of(key)
        if not rows:
            return
        digest = filters_fingerprint(rec.get('filters'))
        for row in rows:
            if row.filters != digest:
                raise OverrideError(f'{row.where}: {row.record}: the mod\'s filters are now '
                                    f'{digest}, the row was written against {row.filters}; '
                                    f'check {row.dev} again')
        self.used.add(key.lower())

    def filters(self, key: str, rec: Record) -> list[Record]:
        """The filters the plugin writes for the mod's INFO `rec`: the mod's,
        less each slot a row drops."""
        self.check(key, rec)
        filters = [dict(f) for f in rec.get('filters') or []]
        for row in self.of(key):
            slot = row.slot
            if slot is None:
                continue
            kept = [f for f in filters if f.get('index') != slot]
            if len(kept) == len(filters):
                raise OverrideError(f'{row.where}: {row.record}: no filter in slot {slot}')
            filters = kept
        return filters

    def unused(self) -> list[str]:
        """A problem line for each row no record of the source used."""
        return [f'{row.where}: {row.record} names no record of the source'
                for key, rows in self.rows.items() if key not in self.used for row in rows]


def read(layout: Tree, layer: str) -> Overrides:
    """The layer's rows; a missing file has none. A row whose change is not
    one of the two, whose note is not a DEV id and its reason, or whose entry
    is not a live one of this layer is an error."""
    path = layout.place(layer, 'overrides')
    try:
        found = keeps.read(str(path), COLUMNS)
    except ValueError as error:
        raise OverrideError(str(error)) from error
    if not found.rows:
        return Overrides([])
    live = deviations.live_ids(layout, layer)
    rows: list[Override] = []
    for row in found.rows.values():
        record, change, digest = row.values
        where = row.where()
        if change != UNSPLIT and not DROP.fullmatch(change):
            raise OverrideError(f'{where}: change must be `drop-filter <slot>` or `unsplit`, '
                                f'not {change!r}')
        note = NOTE.fullmatch(row.note)
        if note is None:
            raise OverrideError(f'{where}: the note must be `<DEV id>: <why>`, not {row.note!r}')
        dev = note.group(1)
        if dev not in live:
            raise OverrideError(f'{where}: {dev} is no live entry of the layer\'s '
                                'DEVIATIONS.md')
        if not record.startswith('DialogueInfo:'):
            raise OverrideError(f'{where}: only an INFO can be overridden, not {record!r}')
        rows.append(Override(record, change, digest, dev, where))
    return Overrides(rows)
