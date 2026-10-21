"""Generate the README progress block for Spanish voice files."""

from __future__ import annotations

import argparse
from html import escape
import json
import os
from pathlib import Path

from tools.tree.align import twin_sound_path


START = "<!-- voice-progress:start -->"
END = "<!-- voice-progress:end -->"
AUDIO_SUFFIXES = {".mp3", ".wav"}


def audio_paths(directory: Path) -> set[str]:
    """Return case-insensitive audio paths relative to directory."""
    if not directory.is_dir():
        raise NotADirectoryError(directory)
    return {
        path.relative_to(directory).as_posix().casefold()
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.casefold() in AUDIO_SUFFIXES
    }


def unmatched_paths(english: set[str], spanish: set[str]) -> set[str]:
    """The Spanish files with no English counterpart. A female twin's own
    clip (DECISIONS 399(3)) has none of its own: it stands beside its male
    line's file, and is not a vanilla file to port, so it is not counted."""
    twins = {twin_sound_path(path).casefold() for path in english}
    return spanish - english - twins


def no_speech_paths(provenance: Path | None) -> set[str]:
    """Return the case-insensitive paths marked as needing no translation."""
    if provenance is None or not provenance.is_file():
        return set()
    with provenance.open(encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, dict):
        return set()
    return {
        str(path).replace("\\", "/").casefold()
        for path, entry in data.items()
        if isinstance(entry, dict) and entry.get("tool") == "none"
    }


def progress_block(image: str) -> str:
    """Render the generated Markdown block."""
    return f'{START}\n![Voice acting progress]({image})\n{END}'


def progress_svg(ported: int, total: int) -> str:
    """Render a GitHub-compatible progress bar as SVG."""
    percent = ported / total * 100 if total else 0.0
    width = percent * 6.4
    label = escape(f"{ported:,} / {total:,} ({percent:.2f}%)")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="32" role="img" aria-label="Voice acting progress: {label}">
  <rect width="640" height="32" rx="6" fill="#30363d"/>
  <rect width="{width:.2f}" height="32" rx="6" fill="#2da44e"/>
  <text x="320" y="21" text-anchor="middle" font-family="Verdana, sans-serif" font-size="14" fill="#ffffff">{label}</text>
</svg>
"""


def update_readme(readme: Path, block: str) -> bool:
    """Replace the marked block and report whether it changed."""
    text = readme.read_text(encoding="utf-8")
    start = text.find(START)
    end = text.find(END)
    if start < 0 or end < start:
        raise ValueError(f"voice progress markers are missing or out of order in {readme}")
    updated = text[:start] + block + text[end + len(END):]
    if updated == text:
        return False
    readme.write_text(updated, encoding="utf-8")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("english", type=Path, help="English Sound/Vo directory")
    parser.add_argument("spanish", type=Path, nargs="?",
                        help="Spanish Sound/Vo directory (default: the layer's audio)")
    parser.add_argument("readme", type=Path, nargs="?", default=Path("README.md"))
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--svg", type=Path, help="the progress image (default: the layer's)")
    parser.add_argument(
        "--provenance",
        type=Path,
        default=None,
        help="the layer's voice provenance file; files marked as needing no "
             "translation count as ported",
    )
    args = parser.parse_args()
    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    args.spanish = args.spanish or layout.path(layer, "audio")
    args.svg = args.svg or layout.place(layer, "voice-progress")

    english = audio_paths(args.english)
    spanish = audio_paths(args.spanish)
    no_speech = no_speech_paths(args.provenance)
    ported = len(english & (spanish | no_speech))
    unmatched = unmatched_paths(english, spanish)
    if unmatched:
        names = ", ".join(sorted(unmatched))
        raise ValueError(f"Spanish voice files without an English counterpart: {names}")
    args.svg.parent.mkdir(parents=True, exist_ok=True)
    svg = progress_svg(ported, len(english))
    svg_changed = not args.svg.exists() or args.svg.read_text(encoding="utf-8") != svg
    if svg_changed:
        args.svg.write_text(svg, encoding="utf-8")
    image = Path(os.path.relpath(args.svg.resolve(), args.readme.resolve().parent)).as_posix()
    changed = update_readme(args.readme, progress_block(image))
    changed = changed or svg_changed
    state = "updated" if changed else "already current"
    print(f"voice progress: {ported}/{len(english)} ({state})")


if __name__ == "__main__":
    main()
