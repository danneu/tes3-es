"""Print the subrecord order of one Cell record in a TES3 plugin."""
import struct
import sys
from pathlib import Path

data = Path(sys.argv[1]).read_bytes()
want = sys.argv[2].encode('cp1252')
pos = 0
while pos < len(data):
    tag = data[pos:pos + 4]
    size, _, flags = struct.unpack_from('<III', data, pos + 4)
    body = data[pos + 16:pos + 16 + size]
    if tag == b'CELL' and body[8:8 + len(want)] == want:
        print('record flags', hex(flags), 'size', size)
        p = 0
        seen: list[str] = []
        while p < len(body):
            sub = body[p:p + 4].decode()
            n = struct.unpack_from('<I', body, p + 4)[0]
            seen.append(f'{sub}({n})')
            p += 8 + n
        print(' '.join(seen[:14]), '... total subs', len(seen))
    pos += 16 + size
