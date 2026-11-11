"""Shared image steps for the Nexus page art: cut the game view out of a
capture, scale it, crop it and brighten it. Needs ImageMagick's `magick`.
"""

import subprocess
from pathlib import Path

# ImageMagick -level: black point, white point, gamma. Pulling the white
# point down and the gamma up lifts the dark interiors and night scenes
# without washing out faces.
LEVEL = "0%,75%,1.2"

# A box in source pixels: left, top, right, bottom.
Box = tuple[int, int, int, int]

FONT = Path(__file__).resolve().parent.parent / "assets" / "Fonts" / "TES3ES_Cards.ttf"

# The Spanish and Mexican flags in one, which marks every thumbnail as the
# Spanish translation.
FLAG = Path(__file__).resolve().parent / "flag.svg"

# Morrowind's subtitle box. Colors are sampled from the game's own box;
# TEXT is Morrowind's normal text color.
TEXT = "#CAA560"
FILL = "#040302E0"
BEVEL_LIGHT = "#C3B38E"
BEVEL_DARK = "#61543C"


def magick(*args: str) -> str:
    return subprocess.run(["magick", *args], check=True, capture_output=True,
                          text=True).stdout


def size(path: Path) -> tuple[int, int]:
    w, h = magick(str(path), "-format", "%w %h", "info:").split()
    return int(w), int(h)


def label(text: str, pointsize: int, fill: str = TEXT) -> list[str]:
    """magick arguments that make `text` in the game font on no background."""
    return ["-background", "none", "-font", str(FONT), "-pointsize", str(pointsize),
            "-fill", fill, "-gravity", "center", "-interline-spacing", "2",
            f"label:{text}"]


def box(path: Path, content: list[str], pad_x: int, pad_y: int) -> tuple[int, int]:
    """Draw the image `content` makes in a Morrowind-style subtitle box to
    path and return the box's width and height."""
    content_w, content_h = map(int, magick(*content, "-format", "%w %h", "info:").split())
    w, h = content_w + 2 * pad_x, content_h + 2 * pad_y
    magick(
        "-size", f"{w}x{h}", f"xc:{FILL}",
        "-fill", "none",
        "-stroke", BEVEL_LIGHT, "-draw", f"rectangle 0,0 {w - 1},{h - 1}",
        "-stroke", BEVEL_DARK, "-draw", f"rectangle 1,1 {w - 2},{h - 2}",
        # Settings carry into the parenthesized content; a stroke left set
        # here would outline its text.
        "-stroke", "none",
        "(", *content, ")", "-gravity", "center", "-compose", "over", "-composite",
        str(path),
    )
    return w, h


def text_box(path: Path, text: str, pointsize: int, pad_x: int, pad_y: int) -> tuple[int, int]:
    """Draw `text` in a Morrowind-style subtitle box to path and return the
    box's width and height."""
    return box(path, label(text, pointsize), pad_x, pad_y)


def flag(path: Path, height: int, radius: int) -> tuple[int, int]:
    """Draw FLAG `height` pixels tall with corners rounded by `radius` to
    path and return its width and height."""
    src_w, src_h = size(FLAG)
    w = round(src_w * height / src_h)
    magick(
        "-background", "none", "-density", "300", str(FLAG),
        "-resize", f"{w}x{height}!",
        "(", "-size", f"{w}x{height}", "xc:black", "-fill", "white",
        "-draw", f"roundrectangle 0,0 {w - 1},{height - 1} {radius},{radius}", ")",
        "-alpha", "off", "-compose", "CopyOpacity", "-composite",
        str(path),
    )
    return w, height


def window_view(path: Path, game_h: int) -> Box:
    """The game view in a `screencapture -o -l` window capture: everything
    under the title bar, which is whatever the game's own height leaves."""
    w, h = size(path)
    return 0, h - game_h, w, h


def zoomed(view: Box, factor: float) -> Box:
    """The middle of `view`, `factor` times smaller each way."""
    left, top, right, bottom = view
    dx = round((right - left) * (1 - 1 / factor) / 2)
    dy = round((bottom - top) * (1 - 1 / factor) / 2)
    return left + dx, top + dy, right - dx, bottom - dy


def render(source: Path, out: Path, view: Box, width: int,
           height: int | None = None, focus_y: int | None = None,
           level: str | None = LEVEL, extra: list[str] | None = None) -> int:
    """Cut `view` out of `source`, scale it to `width`, and brighten it by
    `level` (None leaves it). With `height`, keep that many rows centered
    on the source row `focus_y`. `extra` is more magick arguments to run
    last, such as a composite. Returns the first kept row of the scaled
    view."""
    left, top, right, bottom = view
    view_w, view_h = right - left, bottom - top
    scaled_h = round(view_h * width / view_w)
    args = [str(source),
            "-crop", f"{view_w}x{view_h}+{left}+{top}", "+repage",
            "-background", "black", "-alpha", "remove", "-alpha", "off",
            "-resize", f"{width}x{scaled_h}!"]
    crop_top = 0
    if height is not None:
        focus = scaled_h // 2 if focus_y is None else round((focus_y - top) * width / view_w)
        crop_top = min(max(focus - height // 2, 0), scaled_h - height)
        args += ["-crop", f"{width}x{height}+0+{crop_top}", "+repage"]
    if level is not None:
        args += ["-level", level]
    magick(*args, *(extra or []), str(out))
    return crop_top
