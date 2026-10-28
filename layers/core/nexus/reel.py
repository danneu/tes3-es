"""Record the Nexus video's shots in reel.toml, macOS only.

For each shot: write the `just play` profile (shoot.py#write_profile) with
the reel's settings and the reel staging script in lua/; start OpenMW with
sound; record its window and sound (macos/record.swift) from the moment
the window shows; cut the shot out between the script's start and end
markers, and write tmp/nexus-reel/<shot>.mp4. Then join every shot's clip,
in reel.toml's order, into tmp/nexus-reel/reel.mp4. `just nexus-reel`
builds first unless told --no-build.

Don't touch the mouse or keyboard while a shot runs: OpenMW takes them.

    python3 layers/core/nexus/reel.py [shot ...]
    python3 layers/core/nexus/reel.py --join
"""

import argparse
import json
import queue
import re
import subprocess
import sys
import threading
import time
import tomllib
from pathlib import Path
from typing import IO, Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from frame import LEVEL  # noqa: E402
from shoot import OPENMW, Settings, records, write_profile  # noqa: E402
from shoot import WORK as SHOOT_WORK  # noqa: E402
from tools.layout import tree  # noqa: E402

SHOTS = HERE / "reel.toml"
WORK = ROOT / "tmp" / "nexus-reel"
TIMEOUT = 120
NO_INTRO = "fallback=Movies_New_Game,tes3es-no-intro.bik"
PLUGIN = "tes3es_reel.esp"
FADE = 0.6  # seconds of fade from and to black at each end of a shot

# The reel's settings.cfg values under each shot's own: a 1080p window
# and the UI drawn at twice its size, so subtitles read on a phone.
SETTINGS: Settings = {
    "Video": {"resolution x": 1920, "resolution y": 1080, "window mode": 2},
    "GUI": {"scaling factor": 2.0, "subtitles": True},
}

# The nix shell's SDK variables hide Xcode's swiftc.
SWIFTC = ["env", "-u", "DEVELOPER_DIR", "-u", "SDKROOT", "/usr/bin/swiftc", "-O"]


def tool(name: str) -> Path:
    """macos/<name>.swift compiled into WORK; recompiled when the source is
    newer. Compiled, it starts in a blink, where `swift` takes seconds."""
    source = HERE / "macos" / f"{name}.swift"
    binary = WORK / name
    if not binary.exists() or binary.stat().st_mtime < source.stat().st_mtime:
        subprocess.run([*SWIFTC, str(source), "-o", str(binary)], check=True)
    return binary


SAY = re.compile(r'\bSay\s*,?\s*"([^"]+)"\s*,\s*"([^"]*)"', re.IGNORECASE)


def voice_key(path: str) -> str:
    return path.replace("/", "\\").lower()


def subtitle(line: str) -> str:
    """The Spanish text the core layer gives the voice file `line`: the
    Info record whose sound_path names it, or the script Say that does."""
    key = voice_key(line)
    for plugin in tree().plugin_dirs("core"):
        for path in plugin.glob("*_Script.json"):
            for script in json.loads(path.read_text(encoding="utf-8")):
                for file, text in SAY.findall(script.get("text", "")):
                    if voice_key(file) == key:
                        return text
        for path in plugin.glob("*_Dialogue/*.json"):
            for record in json.loads(path.read_text(encoding="utf-8")):
                if voice_key(record.get("sound_path") or "") == key:
                    return record.get("text", "")
    raise SystemExit(f"reel: no record names the voice file {line}")


def staged(shot: dict[str, Any]) -> dict[str, Any]:
    """The shot as player.lua reads it: settings merged over the reel's,
    and `line` as its file in the game's file system and its subtitle."""
    out = {**shot, "settings": merged(shot)}
    if "line" in shot:
        file = "sound/" + shot["line"].replace("\\", "/").lower()
        out["line"] = {"file": file, "text": subtitle(shot["line"])}
    return out


def merged(shot: dict[str, Any]) -> Settings:
    out: Settings = {section: dict(values) for section, values in SETTINGS.items()}
    for section, values in shot.get("settings", {}).items():
        out.setdefault(section, {}).update(values)
    return out


def timed_lines(stream: IO[str], into: "queue.Queue[tuple[float, str]]") -> None:
    """Put each line of stream into `into` with the time it arrived."""
    for line in stream:
        into.put((time.monotonic(), line))


def window_id() -> str | None:
    out = subprocess.run([str(tool("winid"))], capture_output=True, text=True)
    return out.stdout.split()[0] if out.returncode == 0 else None


def skip_intro(cfg: Path) -> None:
    """Point the new-game movie at a file that doesn't exist. OpenMW has no
    flag to skip only that movie; it logs the missing file and goes on."""
    lines = [NO_INTRO if line.startswith("fallback=Movies_New_Game,") else line
             for line in cfg.read_text(encoding="utf-8").splitlines()]
    cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")


def add_plugin(cfg: Path) -> None:
    """Write the reel's plugin into the profile's data and load it. It sets
    iMaxActivateDist to 0, so nothing is ever in focus and no name label
    shows. Hiding the HUD would hide the labels too, but also the
    subtitles."""
    plugin = tree().plugin_dirs("core")[0]
    header = records(plugin, "Header")[0]
    header.update(author="tes3es", description="Settings for the Nexus video",
                  num_objects=1)
    setting = {"type": "GameSetting", "flags": "", "id": "iMaxActivateDist",
               "value": {"type": "Integer", "data": 0}}
    path = SHOOT_WORK / "data" / PLUGIN
    source = path.with_suffix(".json")
    source.write_text(json.dumps([header, setting], ensure_ascii=False), encoding="utf-8")
    subprocess.run(["tes3conv", str(source), str(path)], check=True)
    with cfg.open("a", encoding="utf-8") as f:
        f.write(f"content={PLUGIN}\n")


def record(name: str, shot: dict[str, Any]) -> tuple[Path, float, float, int] | None:
    """Stage the shot in OpenMW and record it. Returns the raw recording,
    the shot's start and length in it, and the game view's height in
    pixels; None when it failed."""
    profile, game_h = write_profile(staged(shot), female=False, kit="tes3es_reel")
    skip_intro(profile / "openmw.cfg")
    add_plugin(profile / "openmw.cfg")
    raw = WORK / f"{name}-raw.mov"
    start = ["--start", shot["start"]] if "start" in shot else ["--new-game"]
    game = subprocess.Popen(
        [OPENMW, "--replace=config", "--config", str(profile), "--skip-menu", *start],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    assert game.stdout is not None
    lines: queue.Queue[tuple[float, str]] = queue.Queue()
    threading.Thread(target=timed_lines, args=(game.stdout, lines), daemon=True).start()
    recorder: subprocess.Popen[str] | None = None
    deadline = time.monotonic() + TIMEOUT
    first = begin = end = None
    result = "timed out"
    with (WORK / f"{name}.log").open("w", encoding="utf-8") as log:
        try:
            while time.monotonic() < deadline:
                if recorder is None and (wid := window_id()) is not None:
                    recorder = subprocess.Popen([str(tool("record")), wid, str(raw)],
                                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                text=True)
                    assert recorder.stdout is not None
                    threading.Thread(target=timed_lines, args=(recorder.stdout, lines),
                                     daemon=True).start()
                try:
                    at, line = lines.get(timeout=0.1)
                except queue.Empty:
                    continue
                log.write(line)
                if "TES3ES_REC_FIRST" in line:
                    first = at
                elif "TES3ES_REEL_START" in line:
                    begin = at
                    if first is None:
                        result = "the shot started before the recording"
                        break
                elif "TES3ES_REEL_END" in line:
                    end = at
                    result = ""
                    break
                elif "TES3ES_REEL_FAIL" in line:
                    result = line.strip()
                    break
        finally:
            if recorder is not None:
                assert recorder.stdin is not None
                recorder.stdin.close()
                recorder.wait(timeout=30)
            game.terminate()
            try:
                game.wait(timeout=10)
            except subprocess.TimeoutExpired:
                game.kill()
    if result or first is None or begin is None or end is None:
        print(f"reel: {name}: {result}; see {WORK / (name + '.log')}", file=sys.stderr)
        return None
    if recorder is not None and recorder.returncode != 0:
        print(f"reel: {name}: the recorder failed", file=sys.stderr)
        return None
    return raw, begin - first, end - begin, game_h


def levels() -> str:
    """frame.py#LEVEL, ImageMagick's -level black point, white point and
    gamma, as ffmpeg filters, so the clips match the screenshots."""
    black, white, gamma = LEVEL.split(",")
    lo, hi = float(black.rstrip("%")) / 100, float(white.rstrip("%")) / 100
    return (f"colorlevels=rimin={lo}:gimin={lo}:bimin={lo}:rimax={hi}:gimax={hi}:bimax={hi},"
            f"eq=gamma={gamma}")


def cut(raw: Path, offset: float, length: float, game_h: int, out: Path) -> None:
    """The shot's part of the recording as a 1080p clip, without the title
    bar, brightened like the screenshots, fading in from and out to black."""
    fades = f"fade=in:st=0:d={FADE},fade=out:st={length - FADE:.3f}:d={FADE}"
    audio = f"afade=in:st=0:d={FADE},afade=out:st={length - FADE:.3f}:d={FADE}"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{offset:.3f}", "-i", str(raw),
         "-t", f"{length:.3f}",
         "-vf", f"crop=iw:{game_h}:0:ih-{game_h},scale=1920:1080,{levels()},{fades}",
         "-af", audio, "-c:v", "libx264", "-crf", "16", "-preset", "slow",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", str(out)],
        check=True)


def join(names: list[str], out: Path) -> bool:
    """Join the shots' clips, in order, into one video. Each clip fades out
    to black and the next fades in from it, so the joins need no
    transition of their own; every clip has the same encoding (cut), so
    they join without encoding again."""
    clips = [WORK / f"{name}.mp4" for name in names]
    missing = [c.name for c in clips if not c.exists()]
    if missing:
        print(f"reel: not recorded yet: {', '.join(missing)}", file=sys.stderr)
        return False
    listing = WORK / "reel.txt"
    listing.write_text("".join(f"file '{c}'\n" for c in clips), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(listing), "-c", "copy", "-movflags", "+faststart", str(out)],
                   check=True)
    print(out)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("shots", nargs="*", help="shots to record (default: all)")
    parser.add_argument("--join", action="store_true",
                        help="record nothing; only join the clips already cut")
    args = parser.parse_args()
    shots = tomllib.loads(SHOTS.read_text(encoding="utf-8"))
    names = args.shots or list(shots)
    unknown = [n for n in names if n not in shots]
    if unknown:
        parser.error(f"unknown shots: {', '.join(unknown)}")
    WORK.mkdir(parents=True, exist_ok=True)
    ok = True
    for name in [] if args.join else names:
        taken = record(name, shots[name])
        if taken is None:
            ok = False
            continue
        out = WORK / f"{name}.mp4"
        cut(*taken, out)
        print(out)
    return 0 if ok and join(list(shots), WORK / "reel.mp4") else 1


if __name__ == "__main__":
    sys.exit(main())
