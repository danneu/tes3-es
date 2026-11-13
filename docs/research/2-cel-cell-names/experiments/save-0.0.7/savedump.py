"""Summarize an OpenMW save: content files, player cell, cell states, topics, journal.

    python3 savedump.py <file.omwsave>
"""
import re
import struct
import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path


def records(data: bytes) -> Iterator[tuple[str, bytes]]:
    off = 0
    while off + 16 <= len(data):
        name = data[off:off + 4].decode('latin-1')
        size = struct.unpack_from('<I', data, off + 4)[0]
        body = data[off + 16:off + 16 + size]
        yield name, body
        off += 16 + size


def subs(body: bytes) -> Iterator[tuple[str, bytes]]:
    off = 0
    while off + 8 <= len(body):
        name = body[off:off + 4].decode('latin-1')
        size = struct.unpack_from('<I', body, off + 4)[0]
        yield name, body[off + 8:off + 8 + size]
        off += 8 + size


def text(b: bytes) -> str:
    return b.rstrip(b'\0').decode('latin-1', 'replace').encode('latin-1').decode('utf-8', 'replace')


def strings(b: bytes) -> list[str]:
    return [text(m) for m in re.findall(rb'[\x20-\x7e\xc0-\xff\x80-\xbf]{4,}', b)]


def main() -> int:
    data = Path(sys.argv[1]).read_bytes()
    kinds: Counter[str] = Counter()
    for name, body in records(data):
        kinds[name] += 1
        ss = list(subs(body))
        if name == 'SAVE':
            for s, v in ss:
                if s in ('DEPE', 'PLCE', 'PLNA'):
                    print('SAVE', s, text(v))
        elif name == 'PLAY':
            for s, v in ss:
                if s in ('CELL', 'SPAC', 'NAME', 'MARK', 'LKEP', 'CIDX', 'ESM:'):
                    print('PLAY', s, text(v) if s != 'LKEP' else struct.unpack('<3f', v))
        elif name == 'CSTA':
            head = ', '.join(f'{s}={text(v)!r}' if s in ('SPAC', 'NAME', 'CELL') else s for s, v in ss[:3])
            refs = Counter(s for s, _ in ss)
            print('CSTA', head, '| subrecords:', dict(refs))
        elif name == 'DIAS':
            print('DIAS', [text(v) for s, v in ss if s == 'TOPI'])
        elif name in ('JOUR', 'QUES'):
            print(name, [(s, text(v)[:40]) for s, v in ss if s in ('YETO', 'YEIN', 'TEXT', 'NAME', 'STAT', 'INFO', 'ACT_')])
        elif name == 'MARK':
            print('MARK', [(s, text(v)) for s, v in ss])
    print('RECORDS', dict(kinds))
    return 0


if __name__ == '__main__':
    sys.exit(main())
