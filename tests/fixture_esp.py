"""Tiny TES3 plugins written byte by byte, for tests that hand real plugin
files to danmw-inspect (tests/test_script_compile.py). Only the records
and subrecords the script compiler reads: a header, scripts, dialogues
and their lines. The layout follows danmw's own encoder
(rs/crates/formats/src/encode.rs in danmw)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import struct

KINDS = {'Topic': 0, 'Voice': 1, 'Greeting': 2, 'Persuasion': 3, 'Journal': 4}


def sub(tag: bytes, data: bytes) -> bytes:
    return tag + struct.pack('<I', len(data)) + data


def record(tag: bytes, body: bytes) -> bytes:
    return tag + struct.pack('<III', len(body), 0, 0) + body


def z(text: str) -> bytes:
    return text.encode('cp1252') + b'\0'


@dataclass(frozen=True)
class Script:
    id: str
    lines: tuple[str, ...]

    def encode(self) -> bytes:
        name = self.id.encode('cp1252').ljust(32, b'\0')
        text = '\r\n'.join((f'Begin {self.id}', *self.lines, 'End')).encode('cp1252')
        return record(b'SCPT', sub(b'SCHD', name + bytes(20)) + sub(b'SCTX', text))


@dataclass(frozen=True)
class Text:
    """A script whose source is `text` whole, as a tes3conv dump holds it."""
    id: str
    text: str

    def encode(self) -> bytes:
        name = self.id.encode('cp1252').ljust(32, b'\0')
        return record(b'SCPT', sub(b'SCHD', name + bytes(20))
                      + sub(b'SCTX', self.text.encode('cp1252')))


def scripts(records: list[dict[str, object]]) -> list[Text]:
    """The Script records of a tes3conv dump, as plugin records."""
    return [Text(str(r['id']), str(r.get('text') or '')) for r in records
            if r.get('type') == 'Script' and 'DELETED' not in str(r.get('flags', ''))]


def dialogue(records: list[dict[str, object]]) -> list['Dialogue | Line']:
    """The Dialogue and DialogueInfo records of a tes3conv dump, in order,
    as plugin records: each line's id, links, result and deletion."""
    out: list[Dialogue | Line] = []
    for r in records:
        gone = 'DELETED' in str(r.get('flags', ''))
        if r.get('type') == 'Dialogue':
            out.append(Dialogue(str(r['id']), str(r.get('dialogue_type') or 'Topic'), gone))
        elif r.get('type') == 'DialogueInfo':
            out.append(Line(str(r['id']), str(r.get('prev_id') or ''), str(r.get('next_id') or ''),
                            str(r.get('script_text') or ''), str(r.get('text') or '') or 'Hm.',
                            gone))
    return out


@dataclass(frozen=True)
class Dialogue:
    id: str
    kind: str = 'Topic'
    deleted: bool = False

    def encode(self) -> bytes:
        body = sub(b'NAME', z(self.id)) + sub(b'DATA', bytes([KINDS[self.kind]]))
        return record(b'DIAL', body + (sub(b'DELE', bytes(4)) if self.deleted else b''))


@dataclass(frozen=True)
class Line:
    """A line of the dialogue before it, with no speaker."""
    id: str
    previous: str = ''
    next: str = ''
    result: str = ''
    text: str = 'Hm.'
    deleted: bool = False

    def encode(self) -> bytes:
        data = struct.pack('<ii', 0, 0) + bytes([0xff, 0xff, 0xff, 0])
        body = (sub(b'INAM', z(self.id)) + sub(b'PNAM', z(self.previous))
                + sub(b'NNAM', z(self.next)) + sub(b'DATA', data)
                + sub(b'NAME', self.text.encode('cp1252')))
        if self.result:
            body += sub(b'BNAM', self.result.encode('cp1252'))
        if self.deleted:
            body += sub(b'DELE', bytes(4))
        return record(b'INFO', body)


@dataclass(frozen=True)
class Raw:
    """A record as its bytes (`record`), for one no encoder here writes."""
    data: bytes

    def encode(self) -> bytes:
        return self.data


Plugged = Script | Text | Dialogue | Line | Raw
# A script no test names, whose comment pads a plugin to a size.
PAD = 'fixturepad'


def plugin(path: Path, masters: list[str], records: list[Plugged],
           size: int | None = None) -> Path:
    """Write a plugin of `records` over `masters` (file names) to `path`;
    with `size`, padded to that many bytes by one more script, for a
    fixture whose header lists the plugin's size."""
    hedr = struct.pack('<fI', 1.3, 0) + bytes(32 + 256) + struct.pack('<I', 0)
    body = sub(b'HEDR', hedr)
    for master in masters:
        body += sub(b'MAST', z(master)) + sub(b'DATA', struct.pack('<Q', 0))
    out = record(b'TES3', body) + b''.join(r.encode() for r in records)
    if size is not None:
        empty = len(Text(PAD, f'Begin {PAD}\r\n;\r\nEnd').encode())
        if len(out) + empty > size:
            raise ValueError(f'{path.name}: {len(out) + empty} bytes is past {size}')
        out += Text(PAD, f'Begin {PAD}\r\n;' + 'x' * (size - len(out) - empty)
                    + '\r\nEnd').encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out)
    return path
