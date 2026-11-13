"""Write the two test profiles, p007 (release 0.0.7) and phead (out/ at HEAD).

Both keep the base lines of the earlier gametest profile (masters, English
mods, fallbacks), share one user-data dir, and load the same content names.
As kept, it expects the scratch layout of the 2026-11-13 run: a sibling
`gametest/profile/` with that base openmw.cfg, the 0.0.7 bundle unzipped
under `v007/`, and this folder's `data/` (the Lua driver) beside it.
"""
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'gametest' / 'profile'
REPO = Path('/Users/dan/Code/tes3-es')
REL = HERE / 'v007' / 'tes3-es-completo'

ENGLISH = ['Patch for Purists.esm', 'Expansion Delay.ESP']
OURS = ['Morrowind (es).esp', 'Tribunal (es).esp', 'Bloodmoon (es).esp',
        'Morrowind - correcciones extra (es).esp', 'Patch for Purists (es).esp',
        'Patch for Purists - correcciones extra (es).esp', 'Expansion Delay (es).esp']


def q(p: Path) -> str:
    return f'data="{p}"'


def base() -> list[str]:
    out: list[str] = []
    for line in (BASE / 'openmw.cfg').read_text(encoding='utf-8').splitlines():
        if line.startswith('# --- playtest'):
            break
        out.append(line)
    return out


def write(name: str, data: list[Path]) -> None:
    d = HERE / name
    d.mkdir(exist_ok=True)
    lines = base() + ['', f'# --- savetest {name} ---', f'user-data="{HERE / "userdata"}"']
    lines += [q(p) for p in data]
    lines += [q(HERE / 'data')]
    lines += [f'content={c}' for c in ENGLISH + OURS] + ['content=gt.omwscripts']
    (d / 'openmw.cfg').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    for f in ('settings.cfg', 'input_v3.xml'):
        if not (d / f).exists():
            shutil.copyfile(BASE / f, d / f)


def main() -> None:
    write('p007', [REL])
    write('phead', [REPO / 'layers/core/assets', REPO / 'out/core', HERE / 'headextra',
                    REPO / 'layers/pfp/assets', REPO / 'out/pfp', REPO / 'out/expansion-delay'])


if __name__ == '__main__':
    main()
