"""Set a scene's two player-sex shots side by side (shoot.py#shoot).

The halves differ only where a line splits by player sex (DEC-0388), so
the first pixels that differ inside the dialogue window start the changed
word: each half highlights its own form of it. Under the window, a large
callout repeats the changed sentence, read from the line's record and its
female twin, with the changed words in the half's color, and a caption under it in
that color says whose game it is. Each half is half the shot's width, so the result
is the size of a single shot. Needs ImageMagick's `magick` and `rg`.
"""

import json
import math
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from frame import BEVEL_LIGHT, TEXT, box, label, magick, size
from tools.layout import tree

# The highlight behind the changed word in the dialogue window: the
# half's color at this opacity (hex).
MARK_ALPHA = "70"
MARK_PAD = 3
# The arrow from the word in the window to the word in the callout: its
# width, its head's length and its shadow, wider by SHADOW on each side.
ARROW_WIDTH = 4
ARROW_HEAD = 44
ARROW_SHADOW = "#000000A0"
SHADOW = 2
# The arrow's gap from the highlight and from the callout.
ARROW_GAP = 6
# Laid over everything outside the dialogue window, so the window stands
# out from Fargoth and the scene.
DIM = "#000000A0"
# A difference brighter than this, of full scale, counts as changed text;
# the window's translucent background lets a little of the world through.
THRESHOLD = "25%"
# A pixel brighter than this is text, and a run of this many columns
# without text ends a word.
TEXT_THRESHOLD = "35%"
SPACE = 5
# Each half's color, male then female: its changed words in the callout
# and its caption.
COLORS = ("#A8D4F5", "#F7B8D2")
# The caption under the callout, with a shadow to read over the scene.
CAPTION_POINTSIZE = 64
CAPTION_GAP = 14
CAPTION_SHADOW = "90x4+0+0"
# The callout: its largest text size, its margin from the half's sides
# and its gap under the dialogue window.
CALLOUT_POINTSIZE = 56
CALLOUT_PAD_X, CALLOUT_PAD_Y = 30, 14
# The underline under the changed words: its gap under the glyphs and
# its thickness, as fractions of the text size.
UNDERLINE_GAP = 0.08
UNDERLINE = 0.06
CALLOUT_MARGIN = 24
CALLOUT_GAP = 36
DIVIDER = 4

Rect = tuple[int, int, int, int]


def dialogue_rect(scene: dict[str, Any], w: int, h: int) -> Rect:
    """The dialogue window in shot pixels, from the scene's settings:
    left, top, width, height."""
    win = scene["settings"]["Windows"]
    return (round(win["dialogue x"] * w), round(win["dialogue y"] * h),
            round(win["dialogue w"] * w), round(win["dialogue h"] * h))


def twin_texts(info: str) -> tuple[str, str]:
    """The text of the dialogue line `info` and of its female twin."""
    dirs = [str(d) for d in tree().plugin_dirs("core")]
    found = subprocess.run(["rg", "-l", "-F", f'"id": "{info}F"', *dirs], check=True,
                           capture_output=True, text=True).stdout.split("\n")[0]
    texts = {r["id"]: r["text"] for r in json.loads(Path(found).read_text(encoding="utf-8"))
             if r.get("type") == "DialogueInfo"}
    return texts[info], texts[f"{info}F"]


def changed_sentence(male: str, female: str) -> tuple[list[str], list[str], list[str], list[str]]:
    """The first sentence that differs, as the words before the change,
    his changed words, hers, and the words after."""
    sentence = re.compile(r"[^.?!]+[.?!]+")
    for his, hers in zip(sentence.findall(male), sentence.findall(female)):
        a, b = his.split(), hers.split()
        if a == b:
            continue
        start = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y)
        end = next(i for i, (x, y) in enumerate(zip(reversed(a), reversed(b))) if x != y)
        return a[:start], a[start:len(a) - end], b[start:len(b) - end], a[len(a) - end:]
    raise SystemExit("split: the line and its twin have no differing sentence")


def callout(path: Path, before: list[str], word: list[str], after: list[str],
            color: str, max_w: int) -> tuple[int, int, int]:
    """Draw the sentence in a subtitle box, `word` in `color` and
    underlined, at the largest size up to CALLOUT_POINTSIZE that fits
    max_w; return the box's width and height and the column of the word's
    middle."""
    parts = [(text, color) for text, color in
             ((" ".join(before), TEXT), (" ".join(word), color), (" ".join(after), TEXT))
             if text]
    for pointsize in range(CALLOUT_POINTSIZE, 12, -2):
        # A label drops its edge spaces, so each part is its own image and
        # the gaps between them are a space's width of nothing.
        gap_w = int(magick(*label("a a", pointsize), "-format", "%w", "info:")) - \
            int(magick(*label("aa", pointsize), "-format", "%w", "info:"))
        files: list[str] = []
        x, word_mid = CALLOUT_PAD_X, 0
        for i, (text, fill) in enumerate(parts):
            part = path.with_name(f"{path.stem}-{i}.png")
            magick(*label(text, pointsize, fill), str(part))
            part_w, _ = size(part)
            if fill != TEXT:
                underline(part, fill, pointsize)
                word_mid = x + part_w // 2
            x += part_w + gap_w
            files.append(str(part))
        content = ["-background", "none", files[0]]
        for f in files[1:]:
            content += ["-size", f"{gap_w}x1", "xc:none", f]
        content += ["+append"]
        w, h = box(path, content, CALLOUT_PAD_X, CALLOUT_PAD_Y)
        if w <= max_w:
            return w, h, word_mid
    raise SystemExit("split: the callout sentence does not fit")


def underline(path: Path, color: str, pointsize: int) -> None:
    """Underline the glyphs in the text image at path, in `color`."""
    x, y, w, h = bbox(str(path), "-alpha", "extract", "-threshold", "50%")
    top = y + h + round(UNDERLINE_GAP * pointsize)
    bottom = top + max(round(UNDERLINE * pointsize), 2) - 1
    img_w, img_h = size(path)
    magick(str(path), "-background", "none", "-gravity", "north",
           "-extent", f"{img_w}x{max(img_h, bottom + 1)}",
           "-fill", color, "-draw", f"rectangle {x},{top} {x + w - 1},{bottom}", str(path))


def first_change(male: Path, female: Path, scene: dict[str, Any]) -> tuple[int, int, int]:
    """Where the dialogue windows first differ: the column the change
    starts in and the rows of its first line of text."""
    left, top, w, h = dialogue_rect(scene, *size(male))
    diff = [str(male), str(female), "-compose", "difference", "-composite",
            "-crop", f"{w}x{h}+{left}+{top}", "+repage",
            "-colorspace", "gray", "-threshold", THRESHOLD]
    _, y, dw, dh = bbox(*diff)
    if dw >= w and dh >= h:
        raise SystemExit("split: the two shots' dialogue windows do not differ")
    # The first changed text line: the top rows of the difference, down to
    # the first row without one.
    rows = magick(*diff, "-crop", f"{w}x{dh}+0+{y}", "+repage", "-scale", f"1x{dh}!",
                  "-depth", "8", "txt:-").splitlines()[1:]
    lit = [not line.rstrip().endswith("gray(0)") for line in rows]
    line_h = lit.index(False) if False in lit else dh
    x, _, _, _ = bbox(*diff, "-crop", f"{w}x{line_h}+0+{y}", "+repage")
    return left + x, top + y, top + y + line_h


def bbox(*args: str) -> Rect:
    """The bounding box of the white pixels in the image `args` make:
    left, top, width, height."""
    dims, _, offset = magick(*args, "-format", "%@", "info:").partition("+")
    w, h = map(int, dims.split("x"))
    x, y = map(int, offset.split("+"))
    return x, y, w, h


def word_box(shot: Path, x: int, top: int, bottom: int) -> Rect:
    """The box of the word starting at column x in rows top..bottom of
    shot, as left, top, right, bottom: the text up to the first gap as
    wide as a space."""
    w, _ = size(shot)
    cols = magick(str(shot), "-crop", f"{w - x}x{bottom - top}+{x}+{top}", "+repage",
                  "-colorspace", "gray", "-threshold", TEXT_THRESHOLD,
                  "-scale", f"{w - x}x1!", "-depth", "8", "txt:-").splitlines()[1:]
    lit = [not line.rstrip().endswith("gray(0)") for line in cols]
    end, gap = 0, 0
    for i, on in enumerate(lit):
        gap = 0 if on else gap + 1
        if on:
            end = i + 1
        elif end and gap >= SPACE:
            break
    return x - MARK_PAD, top - 1, x + end + MARK_PAD, bottom + 1


def caption_image(path: Path, text: str, color: str) -> int:
    """Draw `text` in `color` over a soft dark shadow, with no box, to path
    and return its width."""
    text_png = path.with_name(f"{path.stem}-text.png")
    magick(*label(text, CAPTION_POINTSIZE, color), str(text_png))
    magick(str(text_png), "(", "+clone", "-background", "black", "-shadow", CAPTION_SHADOW, ")",
           "+swap", "-background", "none", "-layers", "merge", "+repage", str(path))
    return size(path)[0]


def arrow(start: tuple[float, float], end: tuple[float, float], color: str,
          width: int, head: int) -> list[str]:
    """magick arguments that draw an arrow from start to end: a line of
    `width` ending in a filled head `head` long."""
    (x1, y1), (x2, y2) = start, end
    angle = math.atan2(y2 - y1, x2 - x1)
    # The line stops inside the head, so its square end doesn't show.
    bx, by = x2 - head * 0.6 * math.cos(angle), y2 - head * 0.6 * math.sin(angle)
    wing = math.radians(25)
    points = [(x2, y2)] + [(x2 - head * math.cos(angle + s * wing),
                            y2 - head * math.sin(angle + s * wing)) for s in (1, -1)]
    return ["-stroke", color, "-strokewidth", str(width), "-fill", "none",
            "-draw", f"line {x1:.1f},{y1:.1f} {bx:.1f},{by:.1f}",
            "-stroke", "none", "-fill", color,
            "-draw", "polygon " + " ".join(f"{x:.1f},{y:.1f}" for x, y in points)]


def dim(window: Rect) -> list[str]:
    """magick arguments that lay DIM over everything outside `window`:
    four bands around it."""
    left, top, w, h = window
    right, bottom = left + w, top + h
    big = 100_000
    bands = [(0, 0, big, top - 1), (0, bottom, big, big),
             (0, top, left - 1, bottom - 1), (right, top, big, bottom - 1)]
    return ["-fill", DIM, *(a for band in bands
                            for a in ("-draw", "rectangle {},{} {},{}".format(*band)))]


def half(shot: Path, out: Path, mark: Rect, x0: int, half_w: int, window: Rect,
         caption: str, color: str, sentence: tuple[list[str], list[str], list[str]],
         tmp: Path) -> None:
    """Highlight the word, crop the half and lay the callout over it with
    the caption under it, both in the half's color."""
    _, h = size(shot)
    call = tmp / f"{out.stem}-callout.png"
    call_w, call_h, word_mid = callout(call, *sentence, color, half_w - 2 * CALLOUT_MARGIN)
    cap = tmp / f"{out.stem}-caption.png"
    cap_w = caption_image(cap, caption, color)
    # Under the window, centered on it as far as the half allows.
    win_left, win_top, win_w, win_h = window
    center = win_left - x0 + win_w // 2
    call_x = min(max(center - call_w // 2, CALLOUT_MARGIN), half_w - CALLOUT_MARGIN - call_w)
    call_y = win_top + win_h + CALLOUT_GAP
    left, top, right, bottom = mark
    start = ((left + right) / 2 - x0, bottom + ARROW_GAP)
    end = (call_x + word_mid, call_y - ARROW_GAP)
    magick(
        str(shot), *dim(window), "-fill", color + MARK_ALPHA,
        "-draw", "roundrectangle {},{} {},{} 4,4".format(*mark),
        "-crop", f"{half_w}x{h}+{x0}+0", "+repage",
        *arrow(start, end, ARROW_SHADOW, ARROW_WIDTH + 2 * SHADOW, ARROW_HEAD + 2 * SHADOW),
        *arrow(start, end, color, ARROW_WIDTH, ARROW_HEAD),
        str(call), "-gravity", "northwest", "-geometry", f"+{call_x}+{call_y}", "-composite",
        str(cap), "-geometry",
        f"+{call_x + (call_w - cap_w) // 2}+{call_y + call_h + CAPTION_GAP}", "-composite",
        str(out))


def split(male: Path, female: Path, out: Path, scene: dict[str, Any]) -> None:
    """Write the male and female shots of `scene` side by side to out, at
    the size of one shot: each half is the half-width slice starting at the
    scene's `crop` fraction."""
    w, h = size(male)
    spec = scene["split"]
    half_w = w // 2
    x0 = round(spec["crop"] * w)
    before, his, hers, after = changed_sentence(*twin_texts(spec["info"]))
    x, top, bottom = first_change(male, female, scene)
    window = dialogue_rect(scene, w, h)
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        halves = [tmp / "male.png", tmp / "female.png"]
        for shot, path, caption, color, word in zip(
                (male, female), halves, spec["captions"], COLORS, (his, hers)):
            half(shot, path, word_box(shot, x, top, bottom), x0, half_w, window, caption,
                 color, (before, word, after), tmp)
        seam = f"rectangle {half_w - DIVIDER // 2},0 {half_w + DIVIDER // 2 - 1},{h}"
        magick(str(halves[0]), str(halves[1]), "+append",
               "-fill", BEVEL_LIGHT, "-draw", seam, "+repage", str(out))
