"""A mod layer's declared changes to its mod's logic.

The generator (tools/mods/generate.py) keeps every record's logic the
mod's (plan I2 of docs/plans/20261023-pfp-replacement-layer.md). Where the
layer must change it, the change is a row of the layer's `overrides` part
(tools/layout.py), never a hand edit, and each row names the entry of the
layer's DEVIATIONS.md that states it (tools/checks/deviations.py). A row:

    record    the mod's pin key (tools/mods/source.py#record_key), or a
              parent line's key in that shape, for `speaker-split`;
    change    `drop-filter <slot>`: the build leaves out the mod's filter in
              that slot; `restore-filter <slot>`: the build writes the
              parent's filter in that slot of a line the mod changes, in
              place of the mod's filter there, if any, and keeps the mod's
              other filters (`Overrides.restored`); `unsplit`: the build
              keeps the mod's line whole under the parent's id of the line
              the parent splits by player
              sex, emits each of the parent's copies DELETED, and takes the
              line's text from the layer's own Spanish alone, or keeps a
              new line whole whose donors the parent splits
              (tools/mods/generate.py#clip_donors), with their male half's
              text; or `split`: the build splits by player sex a line the
              parent does not split, as `player_sex split` splits one of the
              parent's (DEC-0388): the line takes `PcSex 0` in its highest
              free slot and a female twin `<id>F` follows it with `PcSex 1`,
              on the line's sound path, or on that path plus F where a clip
              plays there (tools/mods/generate.py#Generator.own_split), both
              halves' text the layer's own unless a Spanish clip says it
              (a line whose donors the parent splits is split as they are,
              so a row on it is redundant, and one on a line whose donors
              the parent does not split is refused); or
              `own-text`: a line with donors, the parent's lines on its
              clip with its English (tools/mods/generate.py#clip_donors),
              keeps the layer's own Spanish instead of theirs; or, on a
              Script, `say-sound <N> <path>`: the script's Nth Say line
              (from 1, as tools/tree/literals.py#say_sounds counts them)
              plays the sound file `path` instead of the mod's; or
              `speaker-split`: `record` names a line of the parent the mod
              does not write, by its English topic and id, which a woman
              reaches only once the mod loads
              (tools/checks/speaker_sex.py#mod_findings), and the plugin
              splits it by speaker sex as core splits its own (DEC-0274):
              the parent's line, filtered Male, then a Female copy `<id>W`
              with the layer's own Spanish
              (tools/mods/generate.py#Generator.speaker_splits); or
              `own-speaker-split`: the same split of a spoken line the mod
              writes, by its pin key: the mod's line filtered Male, then a
              Female copy `<id>W`, the Male record with the layer's own
              Spanish (tools/mods/generate.py#Generator.own_split; one
              line splits by one sex only, `generate.own_split_spec`);
    filters   the fingerprint of the mod's filters the row was written
              against (`filters_fingerprint`), for `say-sound` of the
              sound file the mod's Say plays (`sound_fingerprint`), for
              `restore-filter` of the mod's filters and the parent's filter
              it puts back (`restore_fingerprint`), and
              for `speaker-split` of the parent's line (`line_fingerprint`),
              so a new pin or a parent edit that changes them refuses the
              row until someone looks again;
    note      `<DEV id>: <why>`: the entry, which must be live, then a
              brief reason for this row, so the file reads on its own.

A row whose DEV entry is not live, whose fingerprint is not the mod's,
whose slot holds no filter (no Say, for `say-sound`), or that the build
never applies stops the build: an
`own-text` row counts only where its line has donors, whatever other rows
its record has. So does a `restore-filter` row whose line the parent lacks
or the mod deletes, whose slot holds no filter of the parent's, or whose
filter the mod holds already. Only INFO filters, player-sex splits, a
line's own text, a Say's sound file and a line's speaker-sex split are covered: a layer
needs nothing else yet.

Usage: python3 -m tools.mods.overrides rows --layer ID --change CHANGE
           --note '<DEV id>: why' [--write] ID[@English topic]...
prints (or with --write appends) one row per INFO of the mod, per script
for `say-sound`, or per line of the parent for `speaker-split`: its key and
the fingerprint, so no one copies them by hand. An id two topics share
names its English topic.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
import re
import sys
from typing import TYPE_CHECKING, Any

from tools.checks import deviations
from tools.layout import Tree, tree
from tools.mods.source import fingerprint
from tools.tree import keeps
from tools.tree.fold import engine_fold
from tools.tree.literals import say_sounds, sub_say_sound

if TYPE_CHECKING:
    from tools.mods.renames import Maps

Record = dict[str, Any]

COLUMNS: tuple[str, ...] = ('record', 'change', 'filters', 'note')
DROP = re.compile(r'drop-filter ([0-5])')
RESTORE = re.compile(r'restore-filter ([0-5])')
UNSPLIT = 'unsplit'
SPLIT = 'split'
OWN_TEXT = 'own-text'
SPEAKER_SPLIT = 'speaker-split'
OWN_SPEAKER_SPLIT = 'own-speaker-split'
# The suffix of the Female copy of a `speaker-split` row's line: not the
# player-sex twin's F (tools/tree/align.py#twin_id), so the Male line can
# still take a twin of its own.
SPEAKER_COPY_SUFFIX = 'W'
# The changes that split a line by sex or keep a split one whole: they say
# which halves of the line a Spanish text of it is for (`Overrides.sexes`).
SEX_CHANGES: frozenset[str] = frozenset({UNSPLIT, SPLIT, SPEAKER_SPLIT, OWN_SPEAKER_SPLIT})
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
    def restores(self) -> int | None:
        """The slot of a `restore-filter` row."""
        m = RESTORE.fullmatch(self.change)
        return int(m.group(1)) if m else None

    @property
    def changes_filters(self) -> bool:
        """Whether the row changes a filter of the mod's (`Overrides.filters`)."""
        return self.slot is not None or self.restores is not None

    @property
    def say_sound(self) -> tuple[int, str] | None:
        """(Say number, sound file) of a `say-sound` row."""
        m = SAY_SOUND.fullmatch(self.change)
        return (int(m.group(1)), m.group(2).strip()) if m else None


def filters_fingerprint(filters: list[Record] | None) -> str:
    """The digest of an INFO's filters, as a row records it."""
    return fingerprint(list(filters or []))


def in_slot(filters: list[Record] | None, slot: int) -> list[Record]:
    """The filters of an INFO's list that sit in `slot`."""
    return [f for f in filters or [] if f.get('index') == slot]


def restore_fingerprint(filters: list[Record] | None, theirs: list[Record]) -> str:
    """The digest a `restore-filter` row records: the mod's filters and the
    parent's filters of the slot (`theirs`), so a change of either refuses
    the row."""
    return fingerprint({'mod': list(filters or []), 'parent': theirs})


def line_fingerprint(rec: Record) -> str:
    """The digest of a parent line, as a `speaker-split` row records it:
    every field but its place and our notes, so a parent edit to its words
    or logic refuses the row."""
    return fingerprint({k: v for k, v in rec.items()
                        if k not in ('prev_id', 'next_id') and not k.startswith('_')})


def speaker_copy_id(rid: str) -> str:
    """The id of the Female copy a `speaker-split` row adds after `rid`."""
    return rid + SPEAKER_COPY_SUFFIX


def sound_fingerprint(sound: str) -> str:
    """The digest of the sound file a Say plays, as a `say-sound` row records it."""
    return fingerprint(sound)


class Overrides:
    """One layer's rows, by folded pin key; `used` collects the rows a build applied."""

    def __init__(self, rows: list[Override]) -> None:
        self.rows: dict[str, list[Override]] = {}
        for row in rows:
            self.rows.setdefault(engine_fold(row.record), []).append(row)
        self.used: set[Override] = set()

    def __bool__(self) -> bool:
        return bool(self.rows)

    def of(self, key: str) -> list[Override]:
        return self.rows.get(engine_fold(key), [])

    def sexes(self, key: str) -> frozenset[str]:
        """The SEX_CHANGES the layer declares on the line of pin key `key`."""
        return frozenset(row.change for row in self.of(key)) & SEX_CHANGES

    def unsplit(self, key: str) -> Override | None:
        """The row that keeps the line of pin key `key` whole, if any."""
        return next((row for row in self.of(key) if row.change == UNSPLIT), None)

    def split(self, key: str) -> Override | None:
        """The row that splits the line of pin key `key` by player sex, if any."""
        return next((row for row in self.of(key) if row.change == SPLIT), None)

    def own_speaker_split(self, key: str) -> Override | None:
        """The row that splits the mod's line of pin key `key` by speaker
        sex, if any."""
        return next((row for row in self.of(key) if row.change == OWN_SPEAKER_SPLIT), None)

    def own_text(self, key: str) -> Override | None:
        """The row that keeps the layer's own Spanish for the line of pin key
        `key` though it has donors, if any; the build marks it used (`use`)
        only where it applies."""
        return next((row for row in self.of(key) if row.change == OWN_TEXT), None)

    def speaker_splits(self) -> list[Override]:
        """The `speaker-split` rows, in file order."""
        return [row for rows in self.rows.values() for row in rows
                if row.change == SPEAKER_SPLIT]

    def use(self, row: Override) -> None:
        self.used.add(row)

    def check(self, key: str, rec: Record) -> None:
        """Refuse a row of `key` written against other filters than the
        mod's, and mark its rows used but an `own-text` one, which the build
        marks where it applies. `restored` judges a `restore-filter` row."""
        rows = [row for row in self.of(key) if row.change != SPEAKER_SPLIT]
        if not rows:
            return
        digest = filters_fingerprint(rec.get('filters'))
        for row in rows:
            if row.restores is None and row.filters != digest:
                raise OverrideError(f'{row.where}: {row.record}: the mod\'s filters are now '
                                    f'{digest}, the row was written against {row.filters}; '
                                    f'check {row.dev} again')
        self.used.update(row for row in rows if row.change != OWN_TEXT)

    def filters(self, key: str, rec: Record,
                parent: Callable[[], Record | None]) -> list[Record]:
        """The filters the plugin writes for the mod's INFO `rec`: the mod's,
        less each slot a row drops, with the parent's in each slot a row
        restores. `parent` gives the parent's record of the line, None for
        a line it lacks."""
        self.check(key, rec)
        filters = [dict(f) for f in rec.get('filters') or []]
        taken: set[int] = set()
        for row in self.of(key):
            at = row.slot if row.slot is not None else row.restores
            if at is not None and at in taken:
                raise OverrideError(f'{row.where}: {row.record}: another row changes slot {at}')
            taken |= {at} if at is not None else set()
            if row.restores is not None:
                filters = self.restored(row, rec, filters, parent())
                continue
            slot = row.slot
            if slot is None:
                continue
            kept = [f for f in filters if f.get('index') != slot]
            if len(kept) == len(filters):
                raise OverrideError(f'{row.where}: {row.record}: no filter in slot {slot}')
            filters = kept
        return filters

    @staticmethod
    def restored(row: Override, rec: Record, filters: list[Record],
                 parent: Record | None) -> list[Record]:
        """`filters`, of the mod's INFO `rec`, with the filter `parent`
        holds in the slot of the `restore-filter` row in place of the
        mod's."""
        slot = row.restores
        assert slot is not None
        theirs = in_slot(parent.get('filters') if parent is not None else None, slot)

        def shown(items: list[Record]) -> list[Record]:
            return [dict(f, id=engine_fold(str(f.get('id') or ''))) for f in items]
        problem = ('the mod deletes the line' if 'DELETED' in str(rec.get('flags') or '') else
                   'the parent has no such line, so no filter to restore' if parent is None else
                   f'the parent has no filter in slot {slot}' if not theirs else
                   f"the mod's filter in slot {slot} is the parent's already"
                   if shown(theirs) == shown(in_slot(rec.get('filters'), slot)) else '')
        digest = restore_fingerprint(rec.get('filters'), theirs)
        if not problem and row.filters != digest:
            problem = (f"the mod's filters or the parent's filter are now {digest}, the row was "
                       f'written against {row.filters}')
        if problem:
            raise OverrideError(f'{row.where}: {row.record}: {problem}; check {row.dev} again')
        kept = [f for f in filters if f.get('index') != slot]
        at = next((n for n, f in enumerate(kept) if int(f.get('index') or 0) > slot), len(kept))
        return kept[:at] + [dict(f) for f in theirs] + kept[at:]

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
                    'names no line of the parent in a topic the mod writes'
                    if row.change == SPEAKER_SPLIT else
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
        if change not in (UNSPLIT, SPLIT, OWN_TEXT, SPEAKER_SPLIT, OWN_SPEAKER_SPLIT) \
                and not DROP.fullmatch(change) and not RESTORE.fullmatch(change) and not say:
            raise OverrideError(f'{where}: change must be `drop-filter <slot>`, '
                                f'`restore-filter <slot>`, `unsplit`, `split`, `own-text`, '
                                f'`speaker-split`, `own-speaker-split` or '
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
             parent_id: Callable[[str, str, Record], str] | None = None,
             digest: Callable[[str, Record], str] | None = None) -> list[str]:
    """One row per `<id>[@<English topic>]` of `specs` over the mod's
    `records` (file order, each INFO after its Dialogue). An id names the
    mod's INFO, or else the one `parent_id` (English topic, dialogue type,
    INFO) maps to that id in the parent, as the checks name lines. An id
    that names no INFO, or several without a topic to choose, is an
    error. For a `say-sound` change each spec is a script id instead, and
    the fingerprint is that of the sound file its Say plays in the mod.
    `digest` (pin key, INFO) gives the fingerprint of a change that is not
    pinned to the mod's filters alone."""
    from tools.mods.source import record_key  # noqa: E402
    say = SAY_SOUND.fullmatch(change)
    if say:
        scripts = {engine_fold(str(r.get('id'))): r for r in records if r.get('type') == 'Script'}
        rows: list[str] = []
        for spec in specs:
            rec = scripts.get(engine_fold(spec))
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
                 and (not want or engine_fold(t) == engine_fold(want))]
        if not found and parent_id is not None:
            found = [(t, r) for t, k, r in infos if engine_fold(parent_id(t, k, r)) == engine_fold(iid)
                     and (not want or engine_fold(t) == engine_fold(want))]
        if len(found) != 1:
            raise OverrideError(f'{spec}: {len(found)} INFOs of the mod; name its English topic '
                                'as <id>@<topic>' if found else f'{spec}: no INFO of the mod')
        t, rec = found[0]
        key = record_key(rec, t)
        out.append('\t'.join((key, change, digest(key, rec) if digest is not None
                              else filters_fingerprint(rec.get('filters')), note)))
    return out


def mod_writes(records: list[Record], specs: list[str]) -> None:
    """Refuse a `speaker-split` spec that names a line the mod writes,
    whose split is an `own-speaker-split` row on the mod's record."""
    for spec in specs:
        try:
            new_rows(records, OWN_SPEAKER_SPLIT, '', [spec])
        except OverrideError:
            continue
        raise OverrideError(f'{spec}: the mod writes the line, so it takes '
                            f'`--change {OWN_SPEAKER_SPLIT}`, a row on its own record')


def parent_rows(maps: Maps, note: str, specs: list[str]) -> list[str]:
    """One `speaker-split` row per `<id>@<English topic>` of `specs`: a
    live line of the parent under the Spanish topic the English one maps
    to, with the fingerprint of the parent's record of it."""
    from tools.mods.renames import MapError  # noqa: E402
    out: list[str] = []
    for spec in specs:
        rid, _at, english = spec.partition('@')
        found = maps.english_state.topics.get(engine_fold(english)) if english else None
        if found is None:
            raise OverrideError(f'{spec}: name the line as <id>@<English topic> of the masters')
        try:
            topic, pid = maps.info(english, rid, str(found.record.get('dialogue_type')))
        except MapError as error:
            raise OverrideError(f'{spec}: {error}') from error
        order, places = maps.parent_order(topic)
        at = places.get(engine_fold(pid))
        if at is None:
            raise OverrideError(f'{spec}: the parent has no live line {pid} under {topic!r}')
        out.append('\t'.join((f"DialogueInfo:{found.record.get('id')}:{rid}", SPEAKER_SPLIT,
                              line_fingerprint(order[at].record), note)))
    return out


def main(argv: list[str]) -> int:
    from tools.mods import source  # noqa: E402
    ap = argparse.ArgumentParser(description=(__doc__ or '').splitlines()[0])
    sub = ap.add_subparsers(dest='command', required=True)
    rows = sub.add_parser('rows', help='rows for INFOs of the mod by id (scripts, for '
                                       'say-sound; lines of the parent, for speaker-split)')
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
        restore = RESTORE.fullmatch(args.change)

        def restore_digest(key: str, rec: Record) -> str:
            parent = maps.parent_line(key)
            assert restore is not None
            return restore_fingerprint(rec.get('filters'), in_slot(
                parent.get('filters') if parent is not None else None, int(restore.group(1))))
        records = source.load(layout, args.layer).records
        if args.change == SPEAKER_SPLIT:
            mod_writes(records, args.ids)
        made = (parent_rows(maps, args.note, args.ids) if args.change == SPEAKER_SPLIT
                else new_rows(records, args.change, args.note, args.ids, parent_id,
                              restore_digest if restore else None))
        have = read(layout, args.layer)
    except OverrideError as error:
        print(f'overrides: {error}', file=sys.stderr)
        return 1
    if not args.write:
        print('\n'.join(made))
        return 0
    taken = {(engine_fold(row.record), row.change) for rows_ in have.rows.values() for row in rows_}
    fresh = [row for row in made if (engine_fold(row.split('\t')[0]), args.change) not in taken]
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
