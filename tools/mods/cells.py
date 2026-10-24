"""A mod layer's cells and path grids on the parent's renamed cells (plan G7).

The parent (core) renames an interior by a Spanish clone beside a DELETED
record of its English name, whose vanilla references it deletes one by one
(DEV-CORE-4). OpenMW never erases a DELETED cell and lets a later file's
reference replace an earlier one by RefNum
(`tools/mods/merge.py#load_cells`), so a mod's record of the English cell
would bring its references back under the English name, against plan I3 of
`docs/plans/20261023-pfp-replacement-layer.md`. The generator writes each
cell record of the mod instead as the parent names it:

  interior   a renamed one under its clone's name; each vanilla reference
             the mod changes or deletes onto the clone's reference that
             re-creates it, by object and position as esm-reverts pairs
             them (tools/checks/check_esm_reverts.py#clone_refs), under the
             clone's RefNum: its plugin and `refr_index`. A reference the
             mod adds keeps the mod's `refr_index`. A kept interior stays.
  exterior   keyed by grid; its name is the parent's for the grid where the
             mod keeps the English one.
  door       a destination that names a renamed interior names its clone.
  path grid  an interior's under the clone's name, an exterior's under the
             parent's name for its grid.

Every other field is the mod's. A reference whose RefNum moves to a parent
plugin carries that plugin's name in `mast_index` until the generator knows
the header's masters (`resolve_masters`).
"""
from __future__ import annotations

import copy
from functools import cached_property
from typing import Any

from tools.checks import check_esm_reverts as reverts
from tools.mods import merge
from tools.mods.renames import MapError

Record = dict[str, Any]

# Refusal reasons (tools/mods/generate.py#Refusal).
NO_PARTNER = "reference with no partner in the parent's clone"
RENAMED = 'the mod renames a cell'
LOST_DOOR = 'door to an interior the parent erases with no clone'


def layer(item: merge.File) -> reverts.Layer:
    return reverts.Layer(item.name, item.masters, item.records)


def grid_of(rec: Record) -> tuple[int, int]:
    grid = (rec.get('data') or {}).get('grid') or [0, 0]
    return (int(grid[0]), int(grid[1]))


def interior(rec: Record) -> bool:
    return 'IS_INTERIOR' in str((rec.get('data') or {}).get('flags', ''))


class World:
    """The parent's cells as one mod layer's generator sees them: the
    renamed interiors with their clones, and each exterior grid's name
    before and after the parent."""

    def __init__(self, english: list[merge.File], parent: list[merge.File]) -> None:
        self.english = english
        self.parent = parent
        self._paired: dict[str, dict[reverts.RefNum, reverts.CloneRef]] = {}

    @cached_property
    def vanilla(self) -> dict[str, dict[reverts.RefNum, Record]]:
        """The masters' live references by cell key and RefNum."""
        return reverts.vanilla_world([layer(f) for f in self.english])[0]

    @cached_property
    def clones(self) -> dict[str, str]:
        """English interior name (folded) -> its clone's name as the parent
        writes it (tools/checks/check_esm_reverts.py#clone_map)."""
        found = reverts.clone_map([layer(f) for f in self.english],
                                  [layer(f) for f in self.parent], self.vanilla)
        return {english: self.clone_records[spanish][0][1].get('name', spanish)
                for english, spanish in found.items()}

    @cached_property
    def clone_records(self) -> dict[str, list[tuple[reverts.Layer, Record]]]:
        """Live interior name (folded) -> the parent's live records of it,
        with their plugins, in load order."""
        out: dict[str, list[tuple[reverts.Layer, Record]]] = {}
        for item in self.parent:
            plugin = layer(item)
            for rec in item.records:
                if rec.get('type') == 'Cell' and interior(rec) and not merge.deleted(rec):
                    out.setdefault(merge.fold(rec.get('name')), []).append((plugin, rec))
        return out

    def clone_refs(self, english: str) -> dict[reverts.RefNum, reverts.CloneRef]:
        """A renamed interior's vanilla RefNums, the file folded, -> the
        clone's references that re-create them, computed once per interior
        a mod writes."""
        key = merge.fold(english)
        found = self._paired.get(key)
        if found is None:
            records = self.clone_records[merge.fold(self.clones[key])]
            paired = reverts.clone_refs(self.vanilla.get('int:' + key, {}), records)
            found = self._paired[key] = {(merge.fold(num[0]), num[1]): ref
                                         for num, ref in paired.items()}
        return found

    @cached_property
    def names(self) -> tuple[dict[tuple[int, int], str], dict[tuple[int, int], str]]:
        """Each exterior grid's name after the masters, and after the parent."""
        before: dict[tuple[int, int], str] = {}
        after: dict[tuple[int, int], str] = {}
        for files, out in ((self.english, before), (self.english + self.parent, after)):
            for item in files:
                for rec in item.records:
                    if rec.get('type') == 'Cell' and not interior(rec):
                        out[grid_of(rec)] = str(rec.get('name') or '')
        return before, after

    @cached_property
    def writers(self) -> dict[str, str]:
        """Cell key -> the parent file that last writes a record of it."""
        out: dict[str, str] = {}
        for item in self.parent:
            for rec in item.records:
                if rec.get('type') == 'Cell':
                    out[merge.cell_key(rec)] = item.name
        return out

    @cached_property
    def erased(self) -> set[str]:
        """Interiors (folded) the parent writes only as DELETED records: a
        door may lead there only when the interior has a clone."""
        live: set[str] = set()
        dead: set[str] = set()
        for item in self.parent:
            for rec in item.records:
                if rec.get('type') == 'Cell' and interior(rec):
                    (dead if merge.deleted(rec) else live).add(merge.fold(rec.get('name')))
        return dead - live

    def interior_name(self, name: str) -> str:
        """An interior's name after the parent: its clone's, or its own."""
        return self.clones.get(merge.fold(name), name)

    def exterior_name(self, grid: tuple[int, int], name: str) -> str:
        """An exterior's name after the parent: the parent's for its grid
        where the mod keeps the English one; a grid the masters lack keeps
        the mod's."""
        before, after = self.names
        if grid not in before:
            return name
        if merge.fold(name) != merge.fold(before[grid]):
            raise MapError(f'the exterior {grid[0]},{grid[1]} is {before[grid]!r} in the '
                           f'masters; the mod names it {name!r}', RENAMED)
        return after.get(grid, name)

    def cell_name(self, rec: Record) -> str:
        if interior(rec):
            return self.interior_name(str(rec.get('name') or ''))
        return self.exterior_name(grid_of(rec), str(rec.get('name') or ''))

    def cell_key(self, rec: Record) -> str:
        """The key the parent's name gives a mod's cell (merge.cell_key)."""
        return merge.cell_key(dict(rec, name=self.cell_name(rec)))

    def grid_name(self, rec: Record) -> str:
        """A path grid's cell name after the parent."""
        cell = str(rec.get('cell') or '')
        if self.grid_interior(rec):
            return self.interior_name(cell)
        before, after = self.names
        grid = (int(rec['data']['grid'][0]), int(rec['data']['grid'][1]))
        if grid in before and merge.fold(cell) == merge.fold(before[grid]):
            return after.get(grid, cell)
        return cell

    def grid_interior(self, rec: Record) -> bool:
        """Whether a path grid is an interior's: its grid is 0,0
        (merge.grid_key; an exterior 0,0 grid names no interior)."""
        return merge.grid_key(rec).startswith('int:')

    def grid_key(self, rec: Record) -> str:
        return merge.grid_key(dict(rec, cell=self.grid_name(rec)))

    def destination(self, ref: Record) -> Record:
        """A reference with its door destination named as the parent names it."""
        dest = ref.get('destination')
        if not isinstance(dest, dict) or not dest.get('cell'):
            return ref
        name = str(dest['cell'])
        if merge.fold(name) in self.erased and merge.fold(name) not in self.clones:
            raise MapError(f'door {ref.get("id")} leads to {name!r}, which the parent '
                           'erases with no clone', LOST_DOOR)
        spanish = self.interior_name(name)
        return ref if spanish == name else dict(ref, destination=dict(dest, cell=spanish))

    def cell(self, rec: Record, masters: list[str]) -> tuple[Record, set[str]]:
        """The mod's cell record as the parent names it (see the module
        docstring), and the parent files it needs loaded before it: those
        whose references it names and the one that last writes its key.
        `masters` are the mod's header masters."""
        out = copy.deepcopy(rec)
        out['name'] = self.cell_name(rec)
        needs: set[str] = set()
        writer = self.writers.get(merge.cell_key(out))
        if writer is not None:
            needs.add(writer)
        renamed = interior(rec) and merge.fold(rec.get('name')) in self.clones
        clone = self.clone_refs(str(rec.get('name'))) if renamed else None
        refs: list[Record] = []
        for ref in out.get('references') or []:
            index = int(ref.get('mast_index') or 0)
            if clone is not None and 0 < index <= len(masters):
                num = (merge.fold(masters[index - 1]), int(ref.get('refr_index') or 0))
                found = clone.get(num)
                if found is None:
                    raise MapError(f'reference {num[0]}#{num[1]} {ref.get("id")} has no '
                                   f'partner in the clone {out["name"]!r}', NO_PARTNER)
                ref = dict(ref, mast_index=found.file,
                           refr_index=int(found.ref.get('refr_index') or 0))
                needs.add(found.file)
            refs.append(self.destination(ref))
        if 'references' in out:
            out['references'] = refs
        return out, needs

    def path_grid(self, rec: Record) -> tuple[Record, set[str]]:
        """The mod's path grid under the parent's cell name, and the parent
        file that last writes that cell."""
        out = copy.deepcopy(rec)
        out['cell'] = self.grid_name(rec)
        key = merge.grid_key(out)
        writer = self.writers.get(key)
        return out, {writer} if writer is not None else set()


def resolve_masters(records: list[Record], masters: list[str]) -> None:
    """Set each reference's `mast_index` that names a parent plugin
    (`World.cell`) to that plugin's place in the header's `masters`."""
    places = {merge.fold(name): n + 1 for n, name in enumerate(masters)}
    for rec in records:
        if rec.get('type') != 'Cell':
            continue
        for ref in rec.get('references') or []:
            owner = ref.get('mast_index')
            if isinstance(owner, str):
                if merge.fold(owner) not in places:
                    raise MapError(f'cell {rec.get("name") or grid_of(rec)}: the header does not '
                                   f'name {owner}, which owns reference {ref.get("refr_index")}')
                ref['mast_index'] = places[merge.fold(owner)]
