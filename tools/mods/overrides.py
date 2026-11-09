"""A mod layer's declared changes to its mod's logic.

The generator (tools/mods/generate.py) keeps every record's logic the
mod's (plan I2 of docs/plans/20261023-pfp-replacement-layer.md). Where the
layer must change it, the change is a row of the layer's `overrides` part
(tools/layout.py), never a hand edit, and each row names the entry of the
layer's DEVIATIONS.md that states it (tools/checks/deviations.py). A row:

    record    the mod's pin key (tools/mods/source.py#record_key);
    change    `drop-filter <slot>`: the build leaves out the mod's filter in
              that slot; `cell <slot> <value>`: the build writes the Spanish
              cell value in that slot's Cell or NotCell filter, where no one
              Spanish value covers the English value's cells (it must cover
              some of them and nothing else, tools/mods/renames.py#Maps.cell_within);
              `unsplit`: the build keeps the mod's line whole
              under the parent's id of the line the parent splits by player
              sex, emits each of the parent's copies DELETED, and takes the
              line's text from the layer's own Spanish alone, or keeps a
              new line whole whose donors the parent splits
              (tools/mods/generate.py#clip_donors), with their male half's
              text; or `split`: the build splits by player sex a line the
              parent does not split, as `player_sex split` splits one of the
              parent's (DEC-0388): the line takes `PcSex 0` in its highest
              free slot and a female twin `<id>F` follows it with `PcSex 1`,
              on the line's sound path, both halves' text the layer's own
              (a line whose donors the parent splits is split as they are,
              so a row on it is redundant, and one on a line whose donors
              the parent does not split is refused); or
              `own-text`: a line with donors, the parent's lines on its
              clip with its English (tools/mods/generate.py#clip_donors),
              keeps the layer's own Spanish instead of theirs; or, on a
              Script, `say-sound <N> <path>`: the script's Nth Say line
              (from 1, as tools/tree/literals.py#say_sounds counts them)
              plays the sound file `path` instead of the mod's;
    filters   the fingerprint of the mod's filters the row was written
              against (`filters_fingerprint`), or for `say-sound` of the
              sound file the mod's Say plays (`sound_fingerprint`), so a
              new pin that changes them refuses the row until someone
              looks again;
    note      `<DEV id>: <why>`: the entry, which must be live, then a
              brief reason for this row, so the file reads on its own.

A row whose DEV entry is not live, whose fingerprint is not the mod's,
whose slot holds no filter (no cell filter, for `cell`; no Say, for
`say-sound`), or that the build never applies stops the build: an
`own-text` row counts only where its line has donors, whatever other rows
its record has. Only INFO filters, player-sex splits, a line's own text and
a Say's sound file are covered: a layer needs nothing else yet.

Usage: python3 -m tools.mods.overrides rows --layer ID --change CHANGE
           --note '<DEV id>: why' [--write] ID[@English topic]...
prints (or with --write appends) one row per INFO of the mod, or per
script for `say-sound`: its pin key and the fingerprint, so no one copies
them by hand. An id two topics share names its English topic.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import re
import sys
from typing import Any

from tools.checks import deviations
from tools.layout import Tree, tree
from tools.mods.source import fingerprint
from tools.tree import keeps
from tools.tree.literals import say_sounds, sub_say_sound

Record = dict[str, Any]

COLUMNS: tuple[str, ...] = ('record', 'change', 'filters', 'note')
DROP = re.compile(r'drop-filter ([0-5])')
CELL = re.compile(r'cell ([0-5]) (\S.*)')
# The key a `cell` row marks its filter with: the mod's English value, for
# the build's check (tools/mods/generate.py#Generator.mapped_fields).
CELL_ENGLISH = '_override_english'
UNSPLIT = 'unsplit'
SPLIT = 'split'
OWN_TEXT = 'own-text'
SAY_SOUND = re.compile(r'say-sound ([1-9][0-9]*) ([^"\s][^"]*)')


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

    @property
    def cell(self) -> tuple[int, str] | None:
        """(slot, Spanish value) of a `cell` row."""
        m = CELL.fullmatch(self.change)
        return (int(m.group(1)), m.group(2).strip()) if m else None

    @property
    def say_sound(self) -> tuple[int, str] | None:
        """(Say number, sound file) of a `say-sound` row."""
        m = SAY_SOUND.fullmatch(self.change)
        return (int(m.group(1)), m.group(2).strip()) if m else None


def filters_fingerprint(filters: list[Record] | None) -> str:
    """The digest of an INFO's filters, as a row records it."""
    return fingerprint(list(filters or []))


def sound_fingerprint(sound: str) -> str:
    """The digest of the sound file a Say plays, as a `say-sound` row records it."""
    return fingerprint(sound)


class Overrides:
    """One layer's rows, by folded pin key; `used` collects the rows a build applied."""

    def __init__(self, rows: list[Override]) -> None:
        self.rows: dict[str, list[Override]] = {}
        for row in rows:
            self.rows.setdefault(row.record.lower(), []).append(row)
        self.used: set[Override] = set()

    def __bool__(self) -> bool:
        return bool(self.rows)

    def of(self, key: str) -> list[Override]:
        return self.rows.get(key.lower(), [])

    def unsplit(self, key: str) -> Override | None:
        """The row that keeps the line of pin key `key` whole, if any."""
        return next((row for row in self.of(key) if row.change == UNSPLIT), None)

    def split(self, key: str) -> Override | None:
        """The row that splits the line of pin key `key` by player sex, if any."""
        return next((row for row in self.of(key) if row.change == SPLIT), None)

    def own_text(self, key: str) -> Override | None:
        """The row that keeps the layer's own Spanish for the line of pin key
        `key` though it has donors, if any; the build marks it used (`use`)
        only where it applies."""
        return next((row for row in self.of(key) if row.change == OWN_TEXT), None)

    def use(self, row: Override) -> None:
        self.used.add(row)

    def check(self, key: str, rec: Record) -> None:
        """Refuse a row of `key` written against other filters than the
        mod's, and mark its rows used but an `own-text` one, which the build
        marks where it applies."""
        rows = self.of(key)
        if not rows:
            return
        digest = filters_fingerprint(rec.get('filters'))
        for row in rows:
            if row.filters != digest:
                raise OverrideError(f'{row.where}: {row.record}: the mod\'s filters are now '
                                    f'{digest}, the row was written against {row.filters}; '
                                    f'check {row.dev} again')
        self.used.update(row for row in rows if row.change != OWN_TEXT)

    def filters(self, key: str, rec: Record) -> list[Record]:
        """The filters the plugin writes for the mod's INFO `rec`: the mod's,
        less each slot a row drops, with each `cell` row's value in its slot
        (marked with the English value under CELL_ENGLISH)."""
        self.check(key, rec)
        filters = [dict(f) for f in rec.get('filters') or []]
        for row in self.of(key):
            if row.cell is not None:
                slot, value = row.cell
                found = [f for f in filters if f.get('index') == slot
                         and f.get('filter_type') in ('Cell', 'NotCell')]
                if not found:
                    raise OverrideError(f'{row.where}: {row.record}: no Cell or NotCell '
                                        f'filter in slot {slot}')
                found[0][CELL_ENGLISH] = str(found[0].get('id') or '')
                found[0]['id'] = value
                continue
            slot = row.slot
            if slot is None:
                continue
            kept = [f for f in filters if f.get('index') != slot]
            if len(kept) == len(filters):
                raise OverrideError(f'{row.where}: {row.record}: no filter in slot {slot}')
            filters = kept
        return filters

    def script_text(self, key: str, text: str) -> str:
        """The mod's text of the script of pin key `key` with each of its
        `say-sound` rows applied; a row is refused when the script has no
        Say of its number or the Say plays another sound than the one it
        was written against."""
        for row in self.of(key):
            change = row.say_sound
            if change is None:
                continue
            n, sound = change
            sounds = say_sounds(text)
            if n > len(sounds):
                raise OverrideError(f'{row.where}: {row.record}: the mod\'s script has '
                                    f'{len(sounds)} Say lines, no Say {n}; check {row.dev} again')
            if sound_fingerprint(sounds[n - 1]) != row.filters:
                raise OverrideError(f'{row.where}: {row.record}: the mod\'s Say {n} now plays '
                                    f'{sounds[n - 1]!r} ({sound_fingerprint(sounds[n - 1])}), '
                                    f'the row was written against {row.filters}; '
                                    f'check {row.dev} again')
            text = sub_say_sound(text, n, sound)
            self.used.add(row)
        return text

    def unused(self) -> list[str]:
        """A problem line for each row the build never applied."""
        return [f'{row.where}: {row.record} ' + (
                    'has no donors, the parent\'s lines on its clip with its English, so it '
                    'has no text to keep' if row.change == OWN_TEXT else
                    'names no record of the source')
                for rows in self.rows.values() for row in rows if row not in self.used]


def read(layout: Tree, layer: str) -> Overrides:
    """The layer's rows; a missing file has none. A row whose change is not
    one `read` knows, whose note is not a DEV id and its reason, or whose entry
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
        say = SAY_SOUND.fullmatch(change)
        if change not in (UNSPLIT, SPLIT, OWN_TEXT) and not DROP.fullmatch(change) \
                and not CELL.fullmatch(change) and not say:
            raise OverrideError(f'{where}: change must be `drop-filter <slot>`, '
                                f'`cell <slot> <value>`, `unsplit`, `split`, `own-text` or '
                                f'`say-sound <N> <path>`, not {change!r}')
        problem = deviations.note_problem(row.note, live)
        if problem is not None:
            raise OverrideError(f'{where}: {problem}')
        note = deviations.NOTE.fullmatch(row.note)
        assert note is not None
        dev = note.group(1)
        if say and not record.startswith('Script:'):
            raise OverrideError(f'{where}: `say-sound` changes a Script, not {record!r}')
        if not say and not record.startswith('DialogueInfo:'):
            raise OverrideError(f'{where}: only an INFO can take {change!r}, not {record!r}')
        rows.append(Override(record, change, digest, dev, where))
    return Overrides(rows)


def new_rows(records: list[Record], change: str, note: str, specs: list[str],
             parent_id: Callable[[str, str, Record], str] | None = None) -> list[str]:
    """One row per `<id>[@<English topic>]` of `specs` over the mod's
    `records` (file order, each INFO after its Dialogue). An id names the
    mod's INFO, or else the one `parent_id` (English topic, dialogue type,
    INFO) maps to that id in the parent, as the checks name lines. An id
    that names no INFO, or several without a topic to choose, is an
    error. For a `say-sound` change each spec is a script id instead, and
    the fingerprint is that of the sound file its Say plays in the mod."""
    from tools.mods.source import record_key  # noqa: E402
    say = SAY_SOUND.fullmatch(change)
    if say:
        scripts = {str(r.get('id')).lower(): r for r in records if r.get('type') == 'Script'}
        rows: list[str] = []
        for spec in specs:
            rec = scripts.get(spec.lower())
            if rec is None:
                raise OverrideError(f'{spec}: no script of the mod')
            n, sounds = int(say.group(1)), say_sounds(str(rec.get('text') or ''))
            if n > len(sounds):
                raise OverrideError(f'{spec}: the script has {len(sounds)} Say lines, no Say {n}')
            rows.append('\t'.join((record_key(rec, ''), change,
                                   sound_fingerprint(sounds[n - 1]), note)))
        return rows
    infos: list[tuple[str, str, Record]] = []
    topic = kind = ''
    for rec in records:
        if rec.get('type') == 'Dialogue':
            topic, kind = str(rec.get('id')), str(rec.get('dialogue_type'))
        elif rec.get('type') == 'DialogueInfo':
            infos.append((topic, kind, rec))
    out: list[str] = []
    for spec in specs:
        iid, _at, want = spec.partition('@')
        found = [(t, r) for t, _k, r in infos if str(r.get('id')) == iid
                 and (not want or t.lower() == want.lower())]
        if not found and parent_id is not None:
            found = [(t, r) for t, k, r in infos if parent_id(t, k, r).lower() == iid.lower()
                     and (not want or t.lower() == want.lower())]
        if len(found) != 1:
            raise OverrideError(f'{spec}: {len(found)} INFOs of the mod; name its English topic '
                                'as <id>@<topic>' if found else f'{spec}: no INFO of the mod')
        t, rec = found[0]
        out.append('\t'.join((record_key(rec, t), change, filters_fingerprint(rec.get('filters')),
                              note)))
    return out


def main(argv: list[str]) -> int:
    from tools.mods import source  # noqa: E402
    ap = argparse.ArgumentParser(description=(__doc__ or '').splitlines()[0])
    sub = ap.add_subparsers(dest='command', required=True)
    rows = sub.add_parser('rows', help='rows for INFOs (scripts, for say-sound) of the mod, by id')
    rows.add_argument('--layer', required=True)
    rows.add_argument('--change', required=True)
    rows.add_argument('--note', required=True, help="'<DEV id>: <why>'")
    rows.add_argument('--write', action='store_true', help="append to the layer's file")
    rows.add_argument('ids', nargs='+')
    args = ap.parse_args(argv[1:])
    layout = tree()
    try:
        from tools.mods.renames import MapError, Maps  # noqa: E402
        maps = Maps(layout, args.layer)

        def parent_id(topic: str, kind: str, rec: Record) -> str:
            try:
                return maps.info(topic, str(rec.get('id')), kind)[1]
            except MapError:
                return ''
        made = new_rows(source.load(layout, args.layer).records, args.change, args.note, args.ids,
                        parent_id)
        have = read(layout, args.layer)
    except OverrideError as error:
        print(f'overrides: {error}', file=sys.stderr)
        return 1
    if not args.write:
        print('\n'.join(made))
        return 0
    taken = {(row.record.lower(), row.change) for rows_ in have.rows.values() for row in rows_}
    fresh = [row for row in made if (row.split('\t')[0].lower(), args.change) not in taken]
    path = layout.place(args.layer, 'overrides')
    with open(path, 'a', encoding='utf-8') as f:
        f.writelines(row + '\n' for row in fresh)
    try:
        read(layout, args.layer)
    except OverrideError as error:
        print(f'overrides: wrote {len(fresh)} rows, but the file no longer reads: {error}',
              file=sys.stderr)
        return 1
    print(f'overrides: {len(fresh)} rows appended to {path} ({len(made) - len(fresh)} there already)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
