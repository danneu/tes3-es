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


def magick(*args: str) -> str:
    return subprocess.run(["magick", *args], check=True, capture_output=True,
                          text=True).stdout


def size(path: Path) -> tuple[int, int]:
    w, h = magick(str(path), "-format", "%w %h", "info:").split()
    return int(w), int(h)


def window_view(path: Path, game_h: int) -> Box:
    """The game view in a `screencapture -o -l` window capture: everything
    under the title bar, which is whatever the game's own height leaves."""
    w, h = size(path)
    return 0, h - game_h, w, h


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
