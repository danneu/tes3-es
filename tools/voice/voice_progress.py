"""Generate the README progress block for Spanish voice files.

A vanilla voice file is approved (its clip was heard, or it is marked no
speech), auto (a tool's no-speech mark, or a clip, that nobody has heard
yet; a fill publishes no clip, TOOL-0528) or missing
(plan/261023-0940/D13). The bar counts approved and auto files as ported
and marks the auto share apart.
"""

from __future__ import annotations

import argparse
from html import escape
import json
import os
from pathlib import Path
from typing import Any, NamedTuple

from tools.tree.align import twin_sound_path
from tools.voice.ui.store import REVIEW_AUTO, SKIP_TOOL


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
    clip (DEC-0399(3)) has none of its own: it stands beside its male
    line's file, and is not a vanilla file to port, so it is not counted."""
    twins = {twin_sound_path(path).casefold() for path in english}
    return spanish - english - twins


class Counts(NamedTuple):
    """The vanilla voice files by review state."""
    approved: int
    auto: int
    missing: int

    @property
    def total(self) -> int:
        return self.approved + self.auto + self.missing


def read_provenance(provenance: Path | None) -> dict[str, Any]:
    """Return the provenance entries keyed by case-insensitive path."""
    if provenance is None or not provenance.is_file():
        return {}
    with provenance.open(encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data, dict):
        return {}
    return {str(path).replace("\\", "/").casefold(): entry
            for path, entry in data.items() if isinstance(entry, dict)}


def counts(english: set[str], spanish: set[str], provenance: dict[str, Any]) -> Counts:
    """Count the English files approved, auto and missing. A clip or a
    no-speech mark is auto only while its provenance says so."""
    approved = auto = 0
    for path in english:
        entry = provenance.get(path, {})
        if path in spanish:
            if entry.get("review") == REVIEW_AUTO:
                auto += 1
            else:
                approved += 1
        elif entry.get("tool") == SKIP_TOOL:
            if entry.get("review") == REVIEW_AUTO:
                auto += 1
            else:
                approved += 1
    return Counts(approved, auto, len(english) - approved - auto)


def progress_line(image: str) -> str:
    """Render the generated Markdown that stands between the markers."""
    return f"![Voice acting progress]({image})"


def progress_svg(ported: int, total: int, auto: int = 0) -> str:
    """Render a GitHub-compatible progress bar as SVG. `auto` of the
    `ported` files are unheard: they fill the bar's tail in a paler green,
    and the label counts them."""
    percent = ported / total * 100 if total else 0.0
    width = percent * 6.4
    heard = (ported - auto) / total * 640 if total else 0.0
    text = f"{ported:,} / {total:,} ({percent:.2f}%)"
    if auto:
        text += f", {auto:,} unheard"
    label = escape(text)
    fills = f'  <rect width="{width:.2f}" height="32" rx="6" fill="#2da44e"/>\n'
    if auto:
        fills = (f'  <rect width="{width:.2f}" height="32" rx="6" fill="#7ee2a8"/>\n'
                 f'  <rect width="{heard:.2f}" height="32" rx="6" fill="#2da44e"/>\n')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="32" role="img" aria-label="Voice acting progress: {label}">
  <rect width="640" height="32" rx="6" fill="#30363d"/>
{fills}  <text x="320" y="21" text-anchor="middle" font-family="Verdana, sans-serif" font-size="14" fill="#ffffff">{label}</text>
</svg>
"""


def splice(text: str, line: str) -> str:
    """`text` with what stands between the markers replaced by `line`. The
    whitespace around the old content stays as it was, blank lines included,
    so a README a Markdown formatter spaced out is left byte-identical when
    the numbers have not moved. Between empty markers `line` gets a line of
    its own."""
    start = text.find(START)
    end = text.find(END)
    if start < 0 or end < start:
        raise ValueError("voice progress markers are missing or out of order")
    inner = text[start + len(START):end]
    body = inner.strip()
    if body:
        lead = inner[:inner.find(body)]
        trail = inner[inner.find(body) + len(body):]
    else:
        lead, trail = "\n", "\n"
    return text[:start + len(START)] + lead + line + trail + text[end:]


def update_readme(readme: Path, line: str) -> bool:
    """Replace the content of the marked block and report whether it changed."""
    text = readme.read_text(encoding="utf-8")
    try:
        updated = splice(text, line)
    except ValueError as error:
        raise ValueError(f"{error} in {readme}") from None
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
    if layout.layer(layer).mod is not None:
        # The README's bar is core's; a mod layer's clips are counted by
        # the voice UI alone (plan/261103-1304/D8).
        raise SystemExit(f"voice progress: {layer} is a mod layer; the bar is core's")
    args.spanish = args.spanish or layout.path(layer, "audio")
    args.svg = args.svg or layout.place(layer, "voice-progress")

    english = audio_paths(args.english)
    spanish = audio_paths(args.spanish)
    found = counts(english, spanish, read_provenance(args.provenance))
    ported = found.approved + found.auto
    unmatched = unmatched_paths(english, spanish)
    if unmatched:
        names = ", ".join(sorted(unmatched))
        raise ValueError(f"Spanish voice files without an English counterpart: {names}")
    args.svg.parent.mkdir(parents=True, exist_ok=True)
    svg = progress_svg(ported, len(english), found.auto)
    svg_changed = not args.svg.exists() or args.svg.read_text(encoding="utf-8") != svg
    if svg_changed:
        args.svg.write_text(svg, encoding="utf-8")
    image = Path(os.path.relpath(args.svg.resolve(), args.readme.resolve().parent)).as_posix()
    changed = update_readme(args.readme, progress_line(image))
    changed = changed or svg_changed
    state = "updated" if changed else "already current"
    print(f"voice progress: {ported}/{len(english)} ({state}); approved {found.approved}, "
          f"auto {found.auto}, missing {found.missing}")


if __name__ == "__main__":
    main()
