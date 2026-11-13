"""Send one driver command to the running OpenMW test, or take a shot.

    python3 gt.py <log> P|M "cmd|arg|..." [wait seconds]
    python3 gt.py <log> shot <name>
    python3 gt.py <log> click x,y ...       (fractions of the game view)
    python3 gt.py <log> key <keycode> ...
"""
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CMD = HERE / 'data' / 'gt' / 'cmd.txt'
WINID = '/Users/dan/Code/tes3-es/layers/core/nexus/macos/winid.swift'
SWIFT = ['env', '-u', 'DEVELOPER_DIR', '-u', 'SDKROOT', '/usr/bin/swift']
TITLE_PT = 32


def window() -> list[int]:
    out = subprocess.run([*SWIFT, WINID], check=True, capture_output=True, text=True).stdout.split()
    return [int(v) for v in out]


def main() -> int:
    log = Path(sys.argv[1])
    what = sys.argv[2]
    if what == 'shot':
        wid = window()[0]
        path = HERE / 'shots' / f'{sys.argv[3]}.png'
        subprocess.run(['screencapture', '-x', '-o', '-l', str(wid), str(path)], check=True)
        print(path)
        return 0
    if what == 'click':
        _, x, y, w, h = window()
        vh = h - TITLE_PT
        pts = []
        for a in sys.argv[3:]:
            pre = 'm:' if a.startswith('m:') else ''
            fx, fy = (float(v) for v in a.removeprefix('m:').split(','))
            pts.append(f'{pre}{x + fx * w},{y + TITLE_PT + fy * vh}')
        subprocess.run([*SWIFT, str(HERE / 'click.swift'), *pts], check=True)
        return 0
    if what == 'key':
        subprocess.run([*SWIFT, str(HERE / 'key.swift'), *sys.argv[3:]], check=True)
        return 0
    text = sys.argv[3]
    wait = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
    lines = CMD.read_text().splitlines()
    n = max(int(line.split()[0]) for line in lines) + 1
    start = log.stat().st_size
    with CMD.open('a') as f:
        f.write(f'{n} {what} {text}\n')
    time.sleep(wait)
    with log.open('rb') as f:
        f.seek(start)
        new = f.read().decode('utf-8', 'replace')
    skipped = 0
    for line in new.splitlines():
        if 'Cell does not exist' in line:
            skipped += 1
            continue
        if 'GT ' in line or 'rror' in line or 'arning' in line:
            print(line)
    if skipped:
        print(f'({skipped} "Cell does not exist" lines)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
