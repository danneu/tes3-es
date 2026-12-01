"""One English part of a cell name shows one Spanish part along a layer's
chain (plan/261126-1044/I6, D7; DEC-0631).

A cell name is parts joined by ", " ("Vivec, Guild of Mages"). A cell's
parts pair with the parts of the name the game shows for it on the layer's
whole chain, by position, when both split into as many: the row of the
nearest table of the ancestry that keys it, else the English name itself
(tools/tree/cell_table.py#shown_names). A cell whose shown name splits
otherwise ("Nchuleft Ruin" as "Nchuleft, Ruinas", DEC-0236) is counted and
not judged.

Each cell belongs to the first layer of the chain whose English files name
it: the root layer the masters' interiors, named exteriors, regions and
default name, a mod layer the ones its English mod adds
(tools/tree/cell_names.py#mod_names). A layer's gate judges its own cells:
a part they show two ways, or a way no ancestor shows it while an
ancestor's cells show it with no keep row. An ancestor showing a part two ways is
the ancestor's finding, never its child's.

A difference in kind (a Hall that is a ruin's room is "Salón", an
institution's "Sala") is a row of the layer's `cell-parts-keep` part:
cell, part, spanish (the part as the cell shows it, compared exactly, so
an edit leaves the row stale), note. It takes the cell's part out of the
judgment, its own layer's and every child's: a child that shows the kept
form needs a row of its own, so each difference is declared where it is.
Where a layer's rows keep every form of a part (`settle`): if the
ancestors show some of those forms unkept, the one of them most of the
layer's cells show needs no row; if they show the part but none of them,
every row is needed; if they do not show it, the layer's commonest form
needs no row. Ties go by code point order, and a row that needs none is
stale. Each
ancestor's forms are worked out by that same rule, so a child is held to
what the ancestors' own gates leave.
A row that excuses nothing is stale (tools/tree/keeps.py).

tools/tree/cell_names.py runs this inside the `cell-names` gate, as the
problem kinds `part` and `stale`.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, field

from tools.layout import Tree
from tools.tree import keeps
from tools.tree.cell_table import Problem
from tools.tree.fold import engine_fold

SEP = ", "
PART = "cell-parts-keep"
COLUMNS = ("cell", "part", "spanish", "note")


@dataclass(frozen=True)
class Cell:
    """One cell of the chain: the layer it belongs to, its English name and
    the name the chain shows for it."""
    layer: str
    english: str
    shown: str


@dataclass
class Judgment:
    """What the part rule found on one layer, for the gate to print."""
    problems: list[Problem] = field(default_factory=list)
    unpaired: list[str] = field(default_factory=list)   # the layer's cells not judged


def parts(name: str) -> list[str]:
    return name.split(SEP)


Hit = tuple[Cell, str, keeps.Key | None]


def judge(cells: Sequence[Cell], layer: str, kept: dict[str, keeps.Keeps],
          only: Collection[str] | None = None) -> Judgment:
    """The layer's part problems and stale keep rows over the chain's
    `cells`, every cell of an ancestor of `layer` or of `layer` itself, in
    chain order, and each layer's keep rows (`kept`, by layer; a layer with
    none may be missing). Each ancestor's forms come from the rule its own
    gate applies (`settle`), so a child is held to what the ancestors' gates
    leave. Only `layer`'s own rows are judged stale. With `only` (folded
    English parts), only those parts of the layer are judged and no row is
    judged stale: a batch's dry run judges what its rows touch
    (tools/mods/cells.py#judge)."""
    out = Judgment()
    # Layer -> folded English part -> [(cell, Spanish part, kept row or None)].
    hits: dict[str, dict[str, list[Hit]]] = {}
    spelled: dict[str, str] = {}
    for cell in cells:
        english, spanish = parts(cell.english), parts(cell.shown)
        if len(english) != len(spanish):
            if cell.layer == layer:
                out.unpaired.append(cell.english)
            continue
        rows = kept.get(cell.layer)
        for en, es in zip(english, spanish):
            low = engine_fold(en)
            spelled.setdefault(low, en)
            row = rows.match(rows.key(cell.english, en, es)) if rows is not None else None
            hits.setdefault(cell.layer, {}).setdefault(low, []).append((cell, es, row))
    # The forms each part shows unkept, layer by layer down the chain.
    above: dict[str, set[str]] = {}
    for owner, by_part in hits.items():
        if owner == layer:
            continue
        for low, found in by_part.items():
            settled = settle(found, above.get(low, set()))
            above.setdefault(low, set()).update(es for _c, es, row in settled if row is None)
    used: set[keeps.Key] = set()
    for low, found in sorted(hits.get(layer, {}).items()):
        if only is not None and low not in only:
            continue
        ancestry = above.get(low, set())
        found = settle(found, ancestry)
        # A row is used exactly when dropping it would raise a finding: the
        # layer's unkept forms hold another, or the ancestors show the part
        # and not as the row does.
        mine = {es for _cell, es, row in found if row is None}
        used.update(row for _cell, es, row in found if row is not None
                    and (mine - {es} or (ancestry and es not in ancestry)))
        judged = [(cell, es) for cell, es, row in found if row is None]
        forms = sorted({es for _cell, es in judged})
        strays = [es for es in forms if ancestry and es not in ancestry]
        if len(forms) < 2 and not strays:
            continue
        where = {es: [cell.english for cell, form in judged if form == es] for es in forms}
        said = "; ".join(f"{es!r} in {len(names)} ({', '.join(map(repr, names[:2]))}"
                         f"{', ...' if len(names) > 2 else ''})" for es, names in where.items())
        detail = f"the part {spelled[low]!r} shows {said}"
        if ancestry:
            detail += f"; the ancestors show {', '.join(map(repr, sorted(ancestry)))}"
        out.problems.append(Problem("part", repr(judged[0][0].english), detail))
    rows = kept.get(layer)
    if rows is not None and only is None:
        out.problems += [Problem("stale", row.where(), f"{row.shown()} excuses no part")
                         for row in rows.stale(used)]
    return out


def settle(found: list[Hit], ancestry: set[str]) -> list[Hit]:
    """One layer's hits of a part as its gate judges them: where its rows
    keep every form, the `default` one needs no row, so its rows count as
    absent. It is taken among the forms the ancestors show unkept
    (`ancestry`); where they show the part but none of the layer's forms,
    every row is needed; where they do not show it, among all the layer's."""
    if any(row is None for _cell, _es, row in found):
        return found
    forms = Counter(es for _cell, es, _row in found)
    shared = Counter({es: n for es, n in forms.items() if es in ancestry})
    if ancestry and not shared:
        return found
    common = default(shared or forms)
    return [(cell, es, None if es == common else row) for cell, es, row in found]


def default(forms: Counter[str]) -> str:
    """The form a part takes where every cell keeps its own: the one most
    cells show, ties broken by code point order."""
    return min(forms.items(), key=lambda item: (-item[1], item[0]))[0]


def read_keeps(layout: Tree, layer: str) -> keeps.Keeps:
    """The layer's `cell-parts-keep` rows; a layer with none has none."""
    path = layout.place(layer, PART)
    return keeps.read(str(path), COLUMNS, pinned=("spanish",))


def chain_cells(layout: Tree, layer: str, english: Sequence[dict[str, object]],
                mod: Sequence[dict[str, object]] | None,
                names: Sequence[tuple[str, str]] | None = None) -> list[Cell]:
    """Every cell of the layer's chain with its owner and shown name
    (`chain_names`, unless the caller has them), as the chain's tables
    show it."""
    from tools.tree import cell_table
    found = names if names is not None else chain_names(layout, layer, english, mod)
    shown = cell_table.shown_names(layer, [name for _owner, name in found])
    return [Cell(owner, name, value) for (owner, name), value in zip(found, shown)]


def chain_names(layout: Tree, layer: str, english: Sequence[dict[str, object]],
                mod: Sequence[dict[str, object]] | None) -> list[tuple[str, str]]:
    """(owner, English name) of every cell of the layer's chain: the
    masters' (`english`, in load order), then each mod ancestor's English
    mod's, then the layer's own English mod's (`mod`). Each name belongs to
    the first that names it, folded. A test or holding cell takes no row
    (tools/mods/cells.py#no_row), so it is left out. Apart from
    `chain_cells` so a batch can show the names through rows it has not
    written yet."""
    from tools.mods import cells as mod_cells
    from tools.mods import source as mod_source
    from tools.tree import cell_names
    owners: list[tuple[str, Iterable[str]]] = [(layout.root_id, [
        *cell_names.unnamed_names(english).values(),
        *cell_names.cells(english).named().values()])]
    for item in layout.ancestry(layer)[1:]:
        records = mod if item.id == layer and mod is not None else \
            mod_source.load(layout, item.id, world=False).records
        owners.append((item.id, cell_names.mod_names(records).values()))
    seen: set[str] = set()
    found: list[tuple[str, str]] = []
    for owner, names in owners:
        for name in names:
            if mod_cells.no_row(name):
                continue
            if name.lower() not in seen:
                seen.add(name.lower())
                found.append((owner, name))
    return found


def check(layout: Tree, layer: str, english: Sequence[dict[str, object]],
          mod: Sequence[dict[str, object]] | None = None,
          names: Sequence[tuple[str, str]] | None = None) -> Judgment:
    """The gate's part rules on the layer (`judge`), its chain read from
    the tree; `english` is the masters' records, `mod` the layer's own
    English mod's when it is a mod layer, `names` its `chain_names` when
    the caller has them."""
    cells = chain_cells(layout, layer, english, mod, names)
    kept = {item.id: read_keeps(layout, item.id) for item in layout.ancestry(layer)}
    return judge(cells, layer, kept)
