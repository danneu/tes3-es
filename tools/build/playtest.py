"""Write an OpenMW profile that plays every layer's fresh build together.

The profile is a config directory (`tmp/playtest/` by default) that
`openmw --replace=config --config <dir>` reads instead of the player's own
`openmw.cfg`, so testing never edits that file. Its `openmw.cfg` keeps the
player's own setup -- every line outside the `# --- <release>: inicio/fin ---`
blocks our releases paste -- and then sets each layer up as a player would
install it: each mod layer's English source folder
(`tools/layout.py#Tree.source`, its download unpacked there) before the
tes3-es data, so core's art wins over the mod's, and its English plugin
right after the player's own content lines, as for a player who installed
the mod first; core's assets and out folder with its content and fallback
lines; then each mod layer's out folder and plugin, in
`tools/layout.py#Tree.mods` order, which loads on the English plugin
(plan/261111-1152/D1); last the errata, which masters the whole set
(DEC-0534). Saves go to the
profile's own `userdata/`; `settings.cfg` and `input_v3.xml` are copied
from the player's config once, so later changes made in the test stay.

Usage: python3 -m tools.build.playtest [--user-config DIR] [--out DIR]
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

from tools.build import fallback
from tools.layout import Tree, tree

USER_CONFIG = Path.home() / 'Library/Preferences/openmw'
COPIED = ('settings.cfg', 'input_v3.xml')
# Keys the profile sets itself; a second occurrence of one is an error in OpenMW.
OWN_KEYS = ('user-data', 'config', 'replace')
BLOCK = re.compile(r'^# --- (.+): (inicio|fin) ---$')


def own_lines(text: str, plugins: set[str]) -> list[str]:
    """The player's lines outside our release blocks, less the keys the
    profile sets and the content lines of the plugins it loads itself."""
    out: list[str] = []
    inside = False
    for line in text.splitlines():
        found = BLOCK.match(line.strip())
        if found:
            inside = found.group(2) == 'inicio'
            continue
        if inside:
            continue
        key, _, value = line.partition('=')
        if key.strip() in OWN_KEYS:
            continue
        if key.strip() == 'content' and value.strip().lower() in plugins:
            continue
        out.append(line)
    return out


def quoted(path: Path) -> str:
    return f'"{path}"'


def errata(layout: Tree) -> list[str]:
    """Core's errata, when core keeps a log: it masters every plugin of
    the set, so it loads last (DEC-0534)."""
    stem = layout.errata_plugin(layout.ordered()[0].id)
    return [f'{stem}.esp'] if stem else []


def profile(layout: Tree, user_cfg: str, out: Path) -> str:
    core = layout.ordered()[0]
    mods = layout.mods()
    loaded = {name.lower() for layer in layout.ordered() for name in layout.content(layer.id)}
    loaded |= {name.lower() for name in errata(layout)}
    loaded |= {str(layer.mod).lower() for layer in mods}
    lines = own_lines(user_cfg, loaded)
    lines += ['', '# --- playtest (tools/build/playtest.py) ---',
              f'user-data={quoted(out / "userdata")}']
    lines += [f'data={quoted(layout.source(layer.id))}' for layer in mods]
    lines += [f'data={quoted(layout.path(core.id, "assets"))}',
              f'data={quoted(layout.out(core.id))}']
    lines += [f'content={layer.mod}' for layer in mods]
    lines += [f'content={name}' for name in layout.content(core.id)]
    lines += fallback.lines(layout.path(core.id, 'ini-built'), layout.path(core.id, 'font'))
    for layer in mods:
        # The layer's own clips, on paths only its lines play
        # (plan/261103-1304/D6).
        if layout.place(layer.id, 'audio').is_dir():
            lines.append(f'data={quoted(layout.place(layer.id, "assets"))}')
        lines.append(f'data={quoted(layout.out(layer.id))}')
        lines += [f'content={name}' for name in layout.content(layer.id)]
    lines += [f'content={name}' for name in errata(layout)]
    return '\n'.join(lines) + '\n'


def write(layout: Tree, user: Path, out: Path) -> list[str]:
    """Write the profile; return the problems that stop a test."""
    problems = [f'{path} is missing; run `just build {layer.id}`'
                for layer in layout.ordered()
                for path in [layout.out(layer.id) / name for name in layout.content(layer.id)]
                if not path.is_file()]
    problems += [f'{path} is missing; run `python3 -m tools.build.errata build` after '
                 'the mod builds'
                 for path in [layout.out(layout.ordered()[0].id) / n for n in errata(layout)]
                 if not path.is_file()]
    problems += [f'{layout.source(layer.id)} is missing; '
                 f'run `just mod-fetch {layer.id} <download>`'
                 for layer in layout.mods() if not layout.source(layer.id).is_dir()]
    cfg = user / 'openmw.cfg'
    if not cfg.is_file():
        problems.append(f'{cfg} is missing; pass --user-config')
    if problems:
        return problems
    out.mkdir(parents=True, exist_ok=True)
    (out / 'openmw.cfg').write_text(profile(layout, cfg.read_text(encoding='utf-8'), out),
                                    encoding='utf-8')
    for name in COPIED:
        if (user / name).is_file() and not (out / name).exists():
            shutil.copyfile(user / name, out / name)
    return []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--user-config', type=Path, default=USER_CONFIG,
                        help="the player's OpenMW config directory")
    parser.add_argument('--out', type=Path, help='the profile directory (default tmp/playtest)')
    args = parser.parse_args(argv)
    layout = tree()
    out = (args.out or layout.root / 'tmp' / 'playtest').resolve()
    problems = write(layout, args.user_config, out)
    for problem in problems:
        print(f'playtest: {problem}', file=sys.stderr)
    if problems:
        return 1
    print(out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
