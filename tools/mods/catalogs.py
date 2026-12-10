"""A mod layer's Spanish catalogs for its English mod's Lua contexts.

A mod that ships OpenMW Lua keeps the text its scripts show in one
catalog per context, `l10n/<Context>/en.yaml`. The layer translates each
into `l10n/<Context>/es.yaml` under its `l10n` part, and the release
folder ships it loose (tools/mods/release.py#copy_l10n), where OpenMW
finds it in any data folder (plan/261126-1044/D11).

The English is the mod's own catalog, which joins the pin
(tools/mods/source.py#catalogs), so a catalog whose bytes changed fails
as a changed plugin does. `problems` holds each Spanish catalog to its
pinned English as `tools/checks/l10n_check.py` holds core's to OpenMW's:
the same keys in the same order and the same placeholders, each argument
under its English name (`argued`). A pinned
context with no Spanish catalog, and a Spanish catalog with no English,
are problems too. The build runs it and fails on an error, a
draft's too (tools/mods/generate.py#build); a warning, such as a value
the Spanish keeps as the English, is printed only.

A context of the layer's own, for text its own Lua shows
(tools/mods/guard.py), holds its English beside its Spanish (`own`), and
the Spanish is held to it the same way. The layer may not hold the
English of a pinned context: in game it would replace the mod's own.
"""
from __future__ import annotations

from pathlib import Path

from tools.checks import l10n_check
from tools.layout import Tree
from tools.mods import source as mod_source

SPANISH = 'es.yaml'
ENGLISH = 'en.yaml'


def spanish(layout: Tree, layer: str) -> dict[str, Path]:
    """The layer's Spanish catalog of each context, by context."""
    if not layout.has(layer, 'l10n'):
        return {}
    return {path.parent.name: path
            for path in sorted(layout.path(layer, 'l10n').glob(f'*/{SPANISH}'))}


def own(layout: Tree, layer: str) -> dict[str, Path]:
    """The English catalog of each context the layer holds its own English
    for, by context (module doc)."""
    if not layout.has(layer, 'l10n'):
        return {}
    return {path.parent.name: path
            for path in sorted(layout.path(layer, 'l10n').glob(f'*/{ENGLISH}'))}


def english(layout: Tree, layer: str) -> dict[str, Path]:
    """The English catalog each of the layer's Spanish ones is held to, by
    context: the pin's for the mod's contexts, the layer's own for its own.
    A pinned file out of place is a SourceError."""
    # A layer with no pin yet fails where the build reads its source.
    pinned = mod_source.catalogs(layout, layer) if layout.has(layer, 'mod-source') else {}
    return {**own(layout, layer), **pinned}


def problems(layout: Tree, layer: str) -> list[l10n_check.Problem]:
    """Every problem of the layer's Spanish catalogs against their English
    (`english`). A pinned file out of place is a SourceError."""
    english_of = english(layout, layer)
    ours = spanish(layout, layer)
    mine = own(layout, layer)
    out: list[l10n_check.Problem] = []
    for context in sorted(mine.keys() & english_of.keys()):
        if english_of[context] != mine[context]:
            out.append(l10n_check.Problem(
                str(mine[context]), '', 'shadow',
                f'the pin holds the English catalog of {context}; the layer\'s own would '
                'replace it in game'))
    for context in sorted(english_of.keys() - ours.keys()):
        out.append(l10n_check.Problem(
            str(layout.place(layer, 'l10n') / context / SPANISH), '', 'missing',
            f'the {"layer" if context in mine else "pin"} holds the English catalog of '
            f'{context}, and the layer has no Spanish'))
    for context in sorted(ours.keys() - english_of.keys()):
        out.append(l10n_check.Problem(
            str(ours[context]), '', 'extra',
            f'the pin holds no English catalog of {context}, and the layer none of its own '
            f'(pin it with `python3 -m tools.mods.source pin --with l10n/{context}/en.yaml`)'))
    for context in sorted(ours.keys() & english_of.keys()):
        out += [argued(problem) for problem in l10n_check.check_file(
            str(ours[context]), str(english_of[context].parent.parent), None, {})]
    return out


def argued(problem: l10n_check.Problem) -> l10n_check.Problem:
    """An argument named otherwise than in the English as an error: the
    mod's script supplies only the English names, so the value would show
    the bare name. Core's `l10n` only warns, for a deliberate swap such as
    German's date argument."""
    if problem.kind != 'argument':
        return problem
    return problem._replace(kind='placeholder', detail=f'an argument is renamed: {problem.detail}')


def lines(layout: Tree, found: list[l10n_check.Problem]) -> list[str]:
    """One line per problem, as `tools/checks/l10n_check.py` prints them."""
    def shown(path: str) -> str:
        place = Path(path)
        return str(place.relative_to(layout.root)) if place.is_relative_to(layout.root) \
            else path
    return [f'{shown(p.path)}: {p.key or "-"}: {p.kind}: {p.detail}' for p in found]

