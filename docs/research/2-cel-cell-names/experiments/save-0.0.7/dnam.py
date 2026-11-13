"""List door destinations (DNAM) saved in each CSTA of an OpenMW save, with the ref id before it.

    python3 dnam.py <file.omwsave>
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from savedump import records, subs, text  # noqa: E402


def main() -> int:
    data = Path(sys.argv[1]).read_bytes()
    for name, body in records(data):
        if name != 'CSTA':
            continue
        ss = list(subs(body))
        cell = ss[0][1]
        if cell[:1] == b'\x06':
            x, y = struct.unpack_from('<ii', cell, 1)
            cid = f'ext {x},{y}'
        else:
            cid = text(cell[1:])
        last = ''
        for s, v in ss[1:]:
            if s == 'NAME':
                last = text(v)
            if s == 'DNAM':
                print(f'{cid}: {last} -> {text(v)!r}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
