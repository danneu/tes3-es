"""Check the README and Nexus description independently of game builds."""
from __future__ import annotations

from pathlib import Path
import re

from tools.build import playtest, release
from tools.layout import Tree, tree
from tools.mods import source


def typed(pin: source.PinHead, text: str) -> list[tuple[int, str]]:
    """(line number, version) of each place `text` names the English mod
    with a version after it; the name may be a Markdown or BBCode link."""
    named = re.compile(re.escape(Path(pin.file).stem)
                       + r'(?:\]\([^)\n]*\)|\[/url\])?[ \t]+v?(\d+(?:\.\d+)+)')
    return [(number, match.group(1))
            for number, line in enumerate(text.splitlines(), 1)
            for match in named.finditer(line)]


def versions(layout: Tree, page: Path, text: str) -> list[str]:
    """Only the published texts need checking. Release fills the zip notes from pins."""
    pins = [source.pin_head(layout, item.id) for item in layout.mods()]
    out: list[str] = []
    readme = layout.root / 'README.md'
    for path, contents in ((readme, readme.read_text(encoding='utf-8') if readme.is_file() else ''),
                           (page, text)):
        for pin in pins:
            out += [f'{path.relative_to(layout.root)}:{number} names {Path(pin.file).stem} '
                    f'{version}, the pin {pin.version}'
                    for number, version in typed(pin, contents) if version != pin.version]
    return out


def instructions(layout: Tree, text: str) -> list[str]:
    """Check the page before builds exist. The release also checks every shipped file."""
    out: list[str] = []
    font = f'fallback=Fonts_Font_0,{layout.path(None, "font").stem}'
    if font not in text:
        out.append(f'Nexus lacks {font}')
    overlays = {item.overlay for item in layout.mods()}
    expected = [item.overlay for item in playtest.order(layout)
                if not release.unreleased(layout, item.id)]
    listed = release.example_lines(text)
    if [name for name in listed if name in overlays] != expected:
        out.append('Nexus mod plugins differ from the install order')
    below = release.riders_below(layout, layout.root_id)
    told = [line for line in text.splitlines() if 'debajo de los' in line]
    if len(told) != 3 or any(name not in line for line in told for name in below):
        out.append(f'Nexus must say where the official plugins go below {", ".join(below)}')
    return out


def main() -> int:
    layout = tree()
    page = layout.place(layout.root_id, 'nexus') / 'description.bbcode'
    try:
        text = page.read_text(encoding='utf-8')
        found = versions(layout, page, text) + instructions(layout, text)
    except (OSError, ValueError) as error:
        found = [str(error)]
    for problem in found:
        print(f'publication: {problem}')
    print(f'publication: {len(found)} problems')
    return int(bool(found))


if __name__ == '__main__':
    raise SystemExit(main())
