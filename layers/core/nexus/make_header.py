"""Make the Nexus page header from the read-only screenshot.

Cuts the OpenMW game view out of the window capture, scales it so its
full width fits the header, crops the height around Jiub's face,
brightens the dark cabin (frame.py) and draws his opening line in a
Morrowind-style subtitle box. Needs ImageMagick's `magick`.

    python3 layers/core/nexus/make_header.py [out.png]
"""

import sys
import tempfile
from pathlib import Path

from frame import magick, render

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "header-original.png"
DEFAULT_OUT = HERE / "header.png"
FONT = HERE.parent / "assets" / "Fonts" / "TES3ES_Cards.ttf"

# Nexus header size.
OUT_W, OUT_H = 1300, 372

# The game view inside the window capture, in source pixels: left, top,
# right, bottom. Inset from the window edge to drop the shadow, the title
# bar, the border line and the rounded corners.
VIEW = (120, 142, 3560, 2232)

# The source row to put at the header's vertical center: Jiub's face.
FOCUS_Y = 1086

# Jiub's first line, as the CharGenNameNPC script says it, broken where
# the game breaks it.
SUBTITLE = "Levántate. Eso es. Estabas soñando.\n¿Cómo te llamas?"

# The subtitle box. Colors are sampled from the game's own box in the
# screenshot; TEXT is Morrowind's normal text color.
TEXT = "#CAA560"
FILL = "#040302E0"
BEVEL_LIGHT = "#C3B38E"
BEVEL_DARK = "#61543C"
POINTSIZE = 36
PAD_X, PAD_Y = 36, 18
# The box sits this far from the header's right edge, centered vertically.
BOX_RIGHT_MARGIN = 48


def subtitle_box(path: Path) -> tuple[int, int]:
    """Draw the subtitle box to path and return its width and height."""
    text = ["-background", "none", "-font", str(FONT), "-pointsize", str(POINTSIZE),
            "-fill", TEXT, "-gravity", "center", "-interline-spacing", "2",
            f"label:{SUBTITLE}"]
    text_w, text_h = map(int, magick(*text, "-format", "%w %h", "info:").split())
    w, h = text_w + 2 * PAD_X, text_h + 2 * PAD_Y
    magick(
        "-size", f"{w}x{h}", f"xc:{FILL}",
        "-fill", "none",
        "-stroke", BEVEL_LIGHT, "-draw", f"rectangle 0,0 {w - 1},{h - 1}",
        "-stroke", BEVEL_DARK, "-draw", f"rectangle 1,1 {w - 2},{h - 2}",
        "(", *text, ")", "-gravity", "center", "-compose", "over", "-composite",
        str(path),
    )
    return w, h


def main(out: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        box = Path(tmp) / "box.png"
        box_w, box_h = subtitle_box(box)
        box_x = OUT_W - BOX_RIGHT_MARGIN - box_w
        box_y = (OUT_H - box_h) // 2
        crop_top = render(SOURCE, out, VIEW, OUT_W, OUT_H, FOCUS_Y, extra=[
            str(box), "-gravity", "northwest", "-geometry", f"+{box_x}+{box_y}",
            "-composite"])
    print(f"{out} ({OUT_W}x{OUT_H}, from scaled row {crop_top})")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT)
