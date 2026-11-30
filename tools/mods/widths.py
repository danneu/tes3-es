"""The pixel budget of a mod layer's own names (DEC-0025, plan/261126-1044/FU17).

A name that a clipping list shows fits that list, in pixels of the release
font (tools/checks/name_width.py). A mod layer's `names` row is one Spanish
for every record that takes it, so the row fits the narrowest list among
those records; a record's own entry replaces the row for that record alone,
so it fits that record's list. `lint` (`lint_widths`,
tools/terms/glossary.py#check) and the batch apply and its dry run
(`Budgets`, tools/mods/batch.py#name_answer) measure by these rules, so a
writer's dry run fails on what the lint would.

A record's lists come from the layer's own source record (its type, weapon
type and enchantment). An enchantment's type is its last definition in load
order: each layer's masters' English, then each mod's source, the root
first; a mod item often carries a master's enchantment.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tools.checks.name_width import (LIST_TYPES, FontWidths, NameList, NameWidths,
                                     enchant_types, lists_for, narrowest, release_font)
from tools.layout import Tree

Record = dict[str, Any]


@dataclass(frozen=True)
class Limit:
    """The narrowest list among some records, and the record that has it
    (`Type:id`, as the build's reports show it)."""
    list: NameList
    record: str


@dataclass(frozen=True)
class Over:
    """A name wider than its limit, as measured."""
    pixels: int
    limit: Limit

    def line(self) -> str:
        return (f'{self.pixels} px, wider than the {self.limit.list.pixels} px the '
                f'{self.limit.list.label} list gives {self.limit.record}')


@dataclass(frozen=True)
class Budgets:
    """The release font and the enchantment types a mod layer's records use."""
    font: FontWidths
    enchantments: dict[str, str]

    def limit(self, records: Iterable[tuple[str, Record | None]]) -> Limit | None:
        """The narrowest list among (shown key, source record) pairs; None
        when no list shows any of them."""
        best: Limit | None = None
        for shown, rec in records:
            found = narrowest(lists_for(rec, self.enchantments)) if rec is not None else None
            if found is not None and (best is None or found.pixels < best.list.pixels):
                best = Limit(found, shown)
        return best

    def over(self, name: str, records: Iterable[tuple[str, Record | None]]) -> Over | None:
        """How `name` passes the narrowest list of `records`, if it does."""
        limit = self.limit(records)
        if limit is None:
            return None
        pixels = self.font.width(name)
        return Over(pixels, limit) if pixels > limit.list.pixels else None


def release(layout: Tree, layer: str) -> FontWidths | None:
    """The release font the layer measures in; None in a tree that ships
    none, as in a fixture tree. A stale font table is an error."""
    found = release_font(layout, layer)
    if found is None:
        return None
    font, problems = found
    if problems:
        raise ValueError('; '.join(problems))
    return font


def budgets(layout: Tree, layer: str, records: Iterable[Record]) -> Budgets | None:
    """The layer's budgets from its chain's records in load order (module
    doc); None in a tree that ships no font."""
    font = release(layout, layer)
    return None if font is None else Budgets(font, enchant_types(records))


def chain_dumps(layout: Tree, layer: str) -> list[Path]:
    """The English of the layer's chain in load order: each layer's masters'
    dumps, then a mod layer's source dump, the root first."""
    from tools.mods import source as mod_source
    out: list[Path] = []
    for item in layout.ancestry(layer):
        out += [layout.english(master) for master in item.masters]
        if item.mod is not None:
            out.append(mod_source.dump_path(layout, item.id,
                                            mod_source.pin_of(layout, item.id).sha256))
    return out


def lint_widths(layout: Tree, layer: str) -> NameWidths | None:
    """The budgets of the rows `tools/terms/glossary.py#mod_rows` gives:
    a record's own entry by its `Type:id`, and a `names` row by its
    `names:<kind>:<English>` location, at the narrowest list among the
    records the last build gave that row (`holders` names the record).
    A record is its last definition in the chain, whose dumps are read only
    when a list can show one of the layer's own names. None in a tree that
    ships no font."""
    from tools.mods import generate, names as mod_names
    from tools.mods.store import NAMES_LOCATION
    from tools.tree import english as dumps
    font = release(layout, layer)
    if font is None:
        return None
    # (budget key, the record as `Type:id`, its source key) of each own name.
    rows: list[tuple[tuple[str, str], str, str]] = []
    for row in generate.read_strings(layout, layer):
        kind = str(row['type'])
        if row['field'] != mod_names.FIELD or kind not in LIST_TYPES:
            continue
        if row['status'] == mod_names.ROW:
            key = (kind, f'{NAMES_LOCATION}:{kind}:{row["english"]}'.lower())
        elif row['status'] == generate.OWN:
            key = (kind, str(row['id']).lower())
        else:
            continue
        rows.append((key, f"{kind}:{row['id']}", str(row['record']).lower()))
    if not rows:
        return NameWidths(font, {}, [])
    # One pass over the chain, which holds every master's records: keep
    # only the enchantments and the records a list can show.
    enchantments: list[Record] = []
    by_key: dict[str, Record] = {}
    for path in chain_dumps(layout, layer):
        for rec in _records(dumps.load(path)):
            kind = rec.get('type')
            if kind == 'Enchanting':
                enchantments.append(rec)
            elif kind in LIST_TYPES:
                by_key[f'{kind}:{rec.get("id")}'.lower()] = rec
    found = Budgets(font, enchant_types(enchantments))
    members: dict[tuple[str, str], list[tuple[str, Record | None]]] = {}
    for key, shown, record in rows:
        members.setdefault(key, []).append((shown, by_key.get(record)))
    budgets: dict[tuple[str, str], NameList] = {}
    holders: dict[tuple[str, str], str] = {}
    for key, takers in members.items():
        limit = found.limit(takers)
        if limit is not None:
            budgets[key] = limit.list
            if key[1].startswith(f'{NAMES_LOCATION}:'):
                holders[key] = limit.record
    return NameWidths(font, budgets, [], holders)


def _records(data: Any) -> Iterator[Record]:
    for rec in data if isinstance(data, list) else [data]:
        if isinstance(rec, dict):
            yield rec
