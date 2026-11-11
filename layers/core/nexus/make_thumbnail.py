"""Make the Nexus page thumbnail from the header's screenshot.

Cuts a 16:9 slice of the OpenMW game view, scales it to the Nexus
thumbnail size, brightens it (frame.py) and draws Jiub's opening line
large, in a subtitle box at the bottom as the game places it, with the
translation's flag in the top right corner. Needs
ImageMagick's `magick`.

    python3 layers/core/nexus/make_thumbnail.py [out.png]
"""

import sys
import tempfile
from pathlib import Path

from frame import flag, render, text_box
from make_header import SOURCE, SUBTITLE

HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE / "thumbnail.png"

# The size Nexus recommends for a thumbnail.
OUT_W, OUT_H = 1920, 1080

# A 16:9 slice of the game view, in source pixels: left, top, right,
# bottom. It ends above the game's own subtitle box.
VIEW = (160, 142, 3520, 2032)

# The subtitle box (frame.py#text_box), large enough to read when Nexus
# shows the thumbnail small.
POINTSIZE = 104
PAD_X, PAD_Y = 64, 40
# The box's gap from the thumbnail's bottom edge; it is centered across.
BOX_BOTTOM_MARGIN = 48

# The flag (frame.py#flag) in the top right corner: its height, its
# corner radius, and its gap from the top and right edges. The radius
# stays small so the flag doesn't clash with the square subtitle box.
FLAG_H = 200
FLAG_RADIUS = 16
FLAG_MARGIN = 48


def main(out: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        box = Path(tmp) / "box.png"
        box_w, box_h = text_box(box, SUBTITLE, POINTSIZE, PAD_X, PAD_Y)
        box_x = (OUT_W - box_w) // 2
        box_y = OUT_H - BOX_BOTTOM_MARGIN - box_h
        flag_png = Path(tmp) / "flag.png"
        flag(flag_png, FLAG_H, FLAG_RADIUS)
        render(SOURCE, out, VIEW, OUT_W, extra=[
            str(box), "-gravity", "northwest", "-geometry", f"+{box_x}+{box_y}",
            "-composite",
            str(flag_png), "-gravity", "northeast",
            "-geometry", f"+{FLAG_MARGIN}+{FLAG_MARGIN}", "-composite"])
    print(f"{out} ({OUT_W}x{OUT_H})")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT)
