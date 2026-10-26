"""Export the player-visible Morrowind.ini strings as OpenMW fallback= lines.

OpenMW reads the character-creation questions and the level-up messages
from fallback settings, not from any plugin. openmw-iniimporter derives
them from Morrowind.ini by turning "Section:Key" into "Section_Key"
(spaces and colons become underscores) and appending ",value" verbatim
(references/openmw/apps/mwiniimporter/importer.cpp, mergeFallback). This
script does the same for the text-bearing keys only, so a release can ship
them as lines a player pastes into openmw.cfg, without the importer.

A release never ships a Morrowind.ini for players to copy over their
own: that would clobber their settings, and OpenMW never reads the ini
after the import.

With `--font <omwfont>`, a last line sets Fonts_Font_0, the default font,
to that file's stem: OpenMW loads fonts/<stem>.fnt or, failing that,
fonts/<stem>.omwfont (components/fontloader/fontloader.cpp#FontLoader::loadFont).
The layer ships its own TrueType font because the game's bitmap fonts
cannot draw "¿", "¡", "Ñ" or accented capitals (TOOL-0374). Fonts_Font_2,
the Daedric scroll font, is left alone.

Usage: python3 -m tools.build.fallback <Morrowind.ini> [--encoding cp1252]
       [--font <omwfont>]

(`just release` calls `lines` with the layer's built ini text and its
`font` part, tools/build/release.py#assemble_translation.)
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

# The keys whose values are text the player reads. Question_N_Sound and the
# gameplay numbers the importer also carries are deliberately absent: a
# translation must not change them.
TEXT_KEYS: list[tuple[str, str]] = [
    ("Level Up", f"Level{n}") for n in range(2, 21)
] + [("Level Up", "Default")] + [
    (f"Question {n}", key)
    for n in range(1, 11)
    for key in ("Question", "AnswerOne", "AnswerTwo", "AnswerThree")
]


def parse_ini(text: str) -> dict[tuple[str, str], str]:
    """Return {(section, key): value} for a Morrowind.ini body.

    Values are kept verbatim after the first "=", except for a trailing
    carriage return. Comment lines start with ";". Duplicate keys keep the
    last value, as the importer's multimap iteration effectively does.
    """
    values: dict[tuple[str, str], str] = {}
    section = ""
    for raw in text.splitlines():
        line = raw.rstrip("\r")
        if not line or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
            continue
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[(section, key)] = value
    return values


def fallback_key(section: str, key: str) -> str:
    return f"{section}:{key}".replace(" ", "_").replace(":", "_")


def fallback_lines(values: dict[tuple[str, str], str]) -> list[str]:
    """Return the fallback= lines for every text key, in TEXT_KEYS order.

    Raises KeyError naming the first missing key, so a truncated ini fails
    the build instead of silently shipping English questions.
    """
    lines: list[str] = []
    for section, key in TEXT_KEYS:
        if (section, key) not in values:
            raise KeyError(f"[{section}] {key}")
        lines.append(f"fallback={fallback_key(section, key)},{values[(section, key)]}")
    return lines


def font_line(omwfont: Path) -> str:
    """The fallback= line that makes `omwfont` the default font."""
    return f"fallback=Fonts_Font_0,{omwfont.stem}"


def lines(ini: Path, font: Path | None = None, encoding: str = "cp1252") -> list[str]:
    """The fallback= lines of `ini`, then the default font's line; a key
    the ini lacks is a KeyError."""
    out = fallback_lines(parse_ini(ini.read_bytes().decode(encoding)))
    if font is not None:
        out.append(font_line(font))
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("ini", type=Path, help="Morrowind.ini to read")
    parser.add_argument(
        "--encoding", default="cp1252", help="encoding of the ini (default: cp1252)"
    )
    parser.add_argument(
        "--font", type=Path, help="the default font's .omwfont; adds Fonts_Font_0 last"
    )
    args = parser.parse_args(argv)
    if args.font is not None and not args.font.is_file():
        print(f"{args.font}: no such font", file=sys.stderr)
        return 1
    try:
        found = lines(args.ini, args.font, args.encoding)
    except KeyError as missing:
        print(f"{args.ini}: missing {missing.args[0]}", file=sys.stderr)
        return 1
    sys.stdout.write("\n".join(found) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
