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
context with no Spanish catalog, and a Spanish catalog with no pinned
English, are problems too. The build runs it and fails on an error, a
draft's too (tools/mods/generate.py#build); a warning, such as a value
the Spanish keeps as the English, is printed only.
"""
from __future__ import annotations

from pathlib import Path

from tools.checks import l10n_check
from tools.layout import Tree
from tools.mods import source as mod_source

SPANISH = 'es.yaml'


def spanish(layout: Tree, layer: str) -> dict[str, Path]:
    """The layer's Spanish catalog of each context, by context."""
    if not layout.has(layer, 'l10n'):
        return {}
    return {path.parent.name: path
            for path in sorted(layout.path(layer, 'l10n').glob(f'*/{SPANISH}'))}


def problems(layout: Tree, layer: str) -> list[l10n_check.Problem]:
    """Every problem of the layer's Spanish catalogs against the English
    ones its pin holds. A pinned file out of place is a SourceError."""
    # A layer with no pin yet fails where the build reads its source.
    english = mod_source.catalogs(layout, layer) if layout.has(layer, 'mod-source') else {}
    ours = spanish(layout, layer)
    out: list[l10n_check.Problem] = []
    for context in sorted(english.keys() - ours.keys()):
        out.append(l10n_check.Problem(
            str(layout.place(layer, 'l10n') / context / SPANISH), '', 'missing',
            f'the pin holds the English catalog of {context}, and the layer has no Spanish'))
    for context in sorted(ours.keys() - english.keys()):
        out.append(l10n_check.Problem(
            str(ours[context]), '', 'extra',
            f'the pin holds no English catalog of {context} (pin it with '
            f'`python3 -m tools.mods.source pin --with l10n/{context}/en.yaml`)'))
    for context in sorted(ours.keys() & english.keys()):
        out += [argued(problem) for problem in l10n_check.check_file(
            str(ours[context]), str(english[context].parent.parent), None, {})]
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

