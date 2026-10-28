"""Take the Nexus screenshots in scenes.toml, macOS only.

For each scene: write the `just play` profile to tmp/nexus-shots/profile,
with the scene's settings and the staging scripts in lua/ added; start
OpenMW on it; wait for the scripts' marker; click the scene's points
(macos/click.swift); capture the window and frame it (frame.py). Run
`just play` once first so the builds are fresh.

Don't touch the mouse or keyboard while a scene runs: OpenMW takes them.

    python3 layers/core/nexus/shoot.py [scene ...] [--out DIR]
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import tomllib
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from frame import render, window_view, zoomed  # noqa: E402
from split import split  # noqa: E402
from tools.build import playtest  # noqa: E402
from tools.layout import tree  # noqa: E402

SCENES = HERE / "scenes.toml"
WORK = ROOT / "tmp" / "nexus-shots"
OPENMW = os.environ.get("OPENMW_BIN", "/Applications/OpenMW.app/Contents/MacOS/openmw")
TIMEOUT = 120
TITLE_PT = 32  # macOS title bar, in points
OUT_W = 1920
FEMALE_PLAYER = "tes3es_female.esp"

# The nix shell's SDK variables hide Xcode's swift.
SWIFT = ["env", "-u", "DEVELOPER_DIR", "-u", "SDKROOT", "/usr/bin/swift"]

Settings = dict[str, dict[str, Any]]


def lua(value: Any) -> str:
    """A Lua literal for a TOML value. JSON's string escapes are Lua's."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "{ " + ", ".join(lua(v) for v in value) + " }"
    return "{ " + ", ".join(f"[{lua(k)}] = {lua(v)}" for k, v in value.items()) + " }"


def setting(value: Any) -> str:
    return ("true" if value else "false") if isinstance(value, bool) else str(value)


def with_settings(text: str, settings: Settings) -> str:
    """settings.cfg text with each `settings` value set, replacing the key in
    its section or adding it (and the section) when missing."""
    lines = text.splitlines()
    for section, values in settings.items():
        header = f"[{section}]"
        if header not in (line.strip() for line in lines):
            lines += ["", header]
        start = next(i for i, line in enumerate(lines) if line.strip() == header) + 1
        end = next((i for i in range(start, len(lines)) if lines[i].startswith("[")), len(lines))
        while end > start and not lines[end - 1].strip():
            end -= 1
        for key, value in values.items():
            line = f"{key} = {setting(value)}"
            found = next((i for i in range(start, end)
                          if lines[i].partition("=")[0].strip() == key), None)
            if found is None:
                lines.insert(end, line)
                end += 1
            else:
                lines[found] = line
    return "\n".join(lines) + "\n"


def game_height(settings_cfg: str) -> int:
    """The game view's height in pixels: the profile's `resolution y`."""
    for line in settings_cfg.splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "resolution y":
            return int(value)
    raise SystemExit("shoot: settings.cfg sets no `resolution y`")


def records(plugin: Path, kind: str) -> list[dict[str, Any]]:
    """The records of one type in a plugin directory's split JSON."""
    path = next(plugin.glob(f"*_{kind}.json"))
    return json.loads(path.read_text(encoding="utf-8"))


def write_female_player(path: Path) -> None:
    """A plugin that makes the player's base record female, with a female
    head and hair, so lines split by player sex (DEC-0388) give her twin.
    --skip-menu skips character creation, so the player is that record."""
    plugin = tree().plugin_dirs("core")[0]
    header = records(plugin, "Header")[0]
    player = next(r for r in records(plugin, "Npc") if r["id"] == "player")
    player["npc_flags"] = f"FEMALE | {player['npc_flags']}"
    for part in ("head", "hair"):
        player[part] = player[part].replace("_m_", "_f_")
    header.update(author="tes3es", description="Female player for the Nexus shots",
                  num_objects=1)
    source = path.with_suffix(".json")
    source.write_text(json.dumps([header, player], ensure_ascii=False), encoding="utf-8")
    subprocess.run(["tes3conv", str(source), str(path)], check=True)


def write_profile(scene: dict[str, Any], female: bool,
                  kit: str = "tes3es_shots") -> tuple[Path, int]:
    """The scene's OpenMW profile and the game view's height in pixels. `kit`
    names the staging scripts in lua/: lua/<kit>.omwscripts, which reads
    the scene from scripts/<kit>/scene.lua."""
    profile = WORK / "profile"
    # playtest copies settings.cfg only once; each scene starts from the
    # player's own.
    (profile / "settings.cfg").unlink(missing_ok=True)
    problems = playtest.write(tree(), playtest.USER_CONFIG, profile)
    if problems:
        raise SystemExit("\n".join(f"shoot: {p}" for p in problems))
    cfg = with_settings((profile / "settings.cfg").read_text(encoding="utf-8"),
                        scene.get("settings", {}))
    (profile / "settings.cfg").write_text(cfg, encoding="utf-8")
    data = WORK / "data"
    (data / "scripts" / kit).mkdir(parents=True, exist_ok=True)
    staged = {k: v for k, v in scene.items()
              if k not in ("settings", "clicks", "start", "split")}
    staged["female"] = female
    (data / "scripts" / kit / "scene.lua").write_text(
        f"return {lua(staged)}\n", encoding="utf-8")
    content = [f"{kit}.omwscripts"]
    if female:
        write_female_player(data / FEMALE_PLAYER)
        content.append(FEMALE_PLAYER)
    with (profile / "openmw.cfg").open("a", encoding="utf-8") as f:
        f.write(f'data="{HERE / "lua"}"\ndata="{data}"\n')
        f.writelines(f"content={name}\n" for name in content)
    return profile, game_height(cfg)


def start_openmw(args: list[str]) -> "subprocess.Popen[str]":
    """Start OpenMW with `args`, its output piped, after a notification and
    a second's wait: OpenMW takes the mouse and keyboard, so the user gets
    a moment to let go of them."""
    message = "OpenMW starts in 1 s: hands off the mouse and keyboard"
    if shutil.which("terminal-notifier"):
        subprocess.run(["terminal-notifier", "-title", "tes3-es", "-message", message],
                       check=False)
    else:
        subprocess.run(["osascript", "-e",
                        f'display notification "{message}" with title "tes3-es"'], check=False)
    time.sleep(1.0)
    return subprocess.Popen(
        [OPENMW, *args],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")


def window() -> tuple[str, int, int, int, int]:
    """The OpenMW window's id and bounds in global points."""
    out = subprocess.run([*SWIFT, str(HERE / "macos" / "winid.swift")], check=True,
                         capture_output=True, text=True).stdout.split()
    return out[0], int(out[1]), int(out[2]), int(out[3]), int(out[4])


def capture(name: str, scene: dict[str, Any], female: bool) -> Path | None:
    """Stage the scene in OpenMW and return the framed game view, or None
    when it failed."""
    profile, game_h = write_profile(scene, female)
    raw = WORK / f"{name}-raw.png"
    proc = start_openmw(["--replace=config", "--config", str(profile),
                         "--skip-menu", "--start", scene["start"], "--no-sound"])
    assert proc.stdout is not None
    deadline = time.monotonic() + TIMEOUT
    result = "timed out"
    with (WORK / f"{name}.log").open("w", encoding="utf-8") as log:
        try:
            for line in proc.stdout:
                log.write(line)
                if "TES3ES_SHOT_FAIL" in line:
                    result = line.strip()
                    break
                if "TES3ES_SHOT_READY" in line:
                    wid, x, y, w, h = window()
                    view_h = h - TITLE_PT
                    points = [f"{x + fx * w},{y + TITLE_PT + fy * view_h}"
                              for fx, fy in scene.get("clicks", [])]
                    if points:
                        subprocess.run([*SWIFT, str(HERE / "macos" / "click.swift"), *points],
                                       check=True)
                    time.sleep(1.0)
                    subprocess.run(["screencapture", "-x", "-o", "-l", wid, str(raw)], check=True)
                    result = ""
                    break
                if time.monotonic() > deadline:
                    break
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
    if result:
        print(f"shoot: {name}: {result}; see {WORK / (name + '.log')}", file=sys.stderr)
        return None
    framed = WORK / f"{name}.png"
    render(raw, framed, zoomed(window_view(raw, game_h), scene.get("zoom", 1.0)), OUT_W)
    return framed


def shoot(name: str, scene: dict[str, Any], out: Path) -> bool:
    """Write the scene's shot to out. A split scene is shot once per player
    sex and the halves set side by side (split.py)."""
    if "split" not in scene:
        framed = capture(name, scene, female=False)
        if framed is None:
            return False
        shutil.copyfile(framed, out)
    else:
        male = capture(f"{name}-male", scene, female=False)
        female = capture(f"{name}-female", scene, female=True)
        if male is None or female is None:
            return False
        split(male, female, out, scene)
    print(out)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("scenes", nargs="*", help="scene names (default: all)")
    parser.add_argument("--out", type=Path, default=HERE / "screenshots",
                        help="where the framed shots go")
    args = parser.parse_args()
    scenes = tomllib.loads(SCENES.read_text(encoding="utf-8"))
    names = args.scenes or list(scenes)
    unknown = [n for n in names if n not in scenes]
    if unknown:
        parser.error(f"unknown scenes: {', '.join(unknown)}")
    if shutil.which("magick") is None:
        parser.error("needs ImageMagick's `magick` (the nix shell has it)")
    WORK.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    ok = [shoot(name, scenes[name], args.out / f"{name}.png") for name in names]
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
