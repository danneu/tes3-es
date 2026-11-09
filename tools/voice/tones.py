"""A voiced line's tone: which character speaks it, and how (plan/261023-0940/D1).

A tone picks the voice, model and settings a line speaks with. A character
(tools/voice/characters.py) holds its base voice; its optional `tones` map
gives a tone its own voice, model or settings. A tone the map leaves out
speaks with the base voice.

A line's tone comes from its file prefix (`PREFIX_TONES`; an unmapped
prefix is `neutral`), unless the layer's `voice-tones` table overrides it.
That table also holds the line's direction (audio tags sent ahead of it,
tools/voice/ui/eleven.py#directed_text). A direction belongs to its line
alone: a line with none is sent with no tags, whatever its tone (TOOL-0527).
The table's `character` column may name the character that speaks the line
instead of its group's default (plan/261109-1221/D3). Its `hinted` column
keeps the text of the line's promoted take while it holds the owner's hints
past its start, so a re-voice of reworded Spanish keeps them
(tools/voice/hints.py, TOOL-0605).
`resolve` is the one place a line's tone, character and voice are decided
(plan/261023-0940/I4, plan/261109-1221/I1): generation, the voice UI and
the provenance all read it.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
import os
from pathlib import Path
import re
import threading
from typing import Any

from tools.voice import characters

TONES: tuple[str, ...] = ("neutral", "aggressive", "fear", "pain")
DEFAULT_TONE: str = "neutral"

# The file prefix -> tone rule, casefolded (plan/261023-0940/E4).
PREFIX_TONES: dict[str, str] = {
    **dict.fromkeys(("atk", "batk", "cratk", "thf", "int", "op"), "aggressive"),
    **dict.fromkeys(("fle", "bfle"), "fear"),
    "hit": "pain",
}

HEADER: tuple[str, str, str] = ("path", "tone", "direction")
# The column a table gains once a row names a character (plan/261109-1221/D3).
CHARACTER_COLUMN: str = "character"
# The column a table gains once a row keeps a hinted text (TOOL-0605).
HINTED_COLUMN: str = "hinted"
_PREFIX = re.compile(r"^([A-Za-z]+)_")
VOICE_FIELDS: tuple[str, ...] = characters.VOICE_FIELDS
# One `set_override` at a time: a fill's takes run on several threads, and
# each may save its line's direction (tools/voice/baseline.py#fill).
_WRITE_LOCK: threading.Lock = threading.Lock()


_TAG = re.compile(r"\[([^\]]*)\]")


def plain_direction(direction: str) -> str:
    """A direction as the owner types and reads it, in its one written form:
    its tags, bracketed or typed, split at commas and joined by bare commas
    ("gruff,slow"), with no brackets. The send adds them
    (`tools/voice/ui/eleven.py#directed_text`), since a v3/v4 model reads
    only bracketed words as tags."""
    parts = _TAG.findall(direction) + [_TAG.sub(",", direction)]
    tags = (" ".join(tag.split()) for part in parts for tag in part.split(","))
    return ",".join(tag for tag in tags if tag)


@dataclass(frozen=True)
class Override:
    """One `voice-tones` row: a line's tone, direction, character (an id as
    written) and hinted text; any may be empty."""
    tone: str = ""
    direction: str = ""
    character: str = ""
    hinted: str = ""


@dataclass(frozen=True)
class Tone:
    """What a line is generated with, and where its tone and voice came from."""
    name: str
    source: str  # "override" or "rule"
    voice: dict[str, Any]  # voice_id, voice_name, model_id, settings; {} if none
    direction: str  # the line's own direction, "" if none
    character: int | None = None  # the character that speaks the line
    chosen: str = ""  # the line's own `voice-tones` character, "" if none
    error: str = ""  # why the line has no voice, "" if it has one
    hinted: str = ""  # the line's saved hinted text, "" if none (TOOL-0605)
    effect: dict[str, Any] | None = None  # the character's effect, if any
    tags: tuple[str, ...] = ()  # the audio tags the owner keeps for the character


def prefix_tone(path: str) -> str:
    """Return the tone the file prefix of a voice path gives, `neutral` if unmapped."""
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    match = _PREFIX.match(name)
    if match is None:
        return DEFAULT_TONE
    return PREFIX_TONES.get(match.group(1).casefold(), DEFAULT_TONE)


def resolve(path: str, group: str, table: characters.Table,
            overrides: dict[str, Override], missing: str = "", given: str = "") -> Tone:
    """Return a line's tone: its override if any, else its prefix rule; and
    its character (plan/261109-1221/D3): the one its row names, else
    `given` (a video row's), else the default of `group` (the line's group,
    tools/voice/ui/catalog.py#voice_group). Its voice is the character's,
    with a borrowed voice's IDs (`characters.voice`, plan/261109-1221/D4). A line with no
    voice gets an empty voice and the reason in `error`, so the other lines
    still resolve (plan/261109-1221/I2); `missing` is the reason when it has no group either."""
    override = overrides.get(path.casefold(), Override())
    name = override.tone if override.tone in TONES else prefix_tone(path)
    cid: int | None = None
    voice: dict[str, Any] = {}
    error = ""
    picked = override.character or given
    try:
        if picked:
            cid = characters.parse_id(picked)
        elif not group:
            raise ValueError(missing or "it has no voice group")
        elif group in table.groups:
            cid = table.groups[group]
        else:
            raise ValueError(f"{group} has no character")
        voice = characters.voice(table, cid, name)
        if not voice.get("voice_id"):
            voice = {}
            raise ValueError(f"{table.name(cid)} ({cid}) has no voice for tone {name}")
    except ValueError as failed:
        error = str(failed) if str(failed).startswith(path) else f"{path}: {failed}"
    config = table.characters.get(cid, {}) if cid is not None else {}
    effect = config.get("effect")
    return Tone(
        name=name,
        source="override" if override.tone in TONES else "rule",
        voice=voice,
        direction=override.direction,
        character=cid if cid in table.characters else None,
        chosen=override.character,
        error=error,
        hinted=override.hinted,
        effect=effect if isinstance(effect, dict) and effect else None,
        tags=tuple(str(tag) for tag in config.get("tags") or ()),
    )


def read_rows(table: Path) -> dict[str, tuple[str, Override]]:
    """Return the `voice-tones` rows as written, keyed by casefolded path;
    {} if missing. A table without the `character` or `hinted` column reads
    as having none (plan/261106-1602/PO2)."""
    rows: dict[str, tuple[str, Override]] = {}
    if not table.is_file():
        return rows
    with table.open(encoding="utf-8", newline="") as stream:
        # Unquoted, so a hinted text's quotation marks read as written.
        for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            path = (row.get("path") or "").strip()
            if path:
                rows[path.casefold()] = (path, Override(
                    (row.get("tone") or "").strip(),
                    plain_direction(row.get("direction") or ""),
                    (row.get(CHARACTER_COLUMN) or "").strip(),
                    (row.get(HINTED_COLUMN) or "").strip()))
    return rows


def read_overrides(table: Path) -> dict[str, Override]:
    """Return the `voice-tones` rows keyed by casefolded path; {} if missing.
    A row's character is checked where it resolves (`resolve`), so one bad
    row fails its own line alone (plan/261109-1221/I2)."""
    found: dict[str, Override] = {}
    for key, (path, row) in read_rows(table).items():
        if row.tone and row.tone not in TONES:
            raise ValueError(f"{table}: {path} has unknown tone {row.tone!r}; use one of {TONES}")
        found[key] = row
    return found


def set_override(table: Path, path: str, tone: str | None = None,
                 direction: str | None = None, character: str | None = None,
                 known: characters.Table | None = None,
                 hinted: str | None = None) -> Override:
    """Set a line's tone, direction, character or hinted text in
    `voice-tones` (None leaves a column as it is, "" clears it); a row left
    with all of them empty is dropped. A character must be one of `known`
    with a voice to speak (plan/261109-1221/PO4). Writes the table sorted
    by path, atomically, and returns the line's row."""
    if tone and tone not in TONES:
        raise ValueError(f"unknown tone {tone!r}; use one of {TONES}")
    if character:
        character = str(characters.parse_id(character))
        if not characters.has_voice(known or characters.Table(), int(character)):
            raise ValueError(f"character {character} has no voice to speak with")
    with _WRITE_LOCK:
        return _set_override(table, path, tone, direction, character, hinted)


def _set_override(table: Path, path: str, tone: str | None,
                  direction: str | None, character: str | None,
                  hinted: str | None = None) -> Override:
    """`set_override`'s read, change and write, under its lock. Every row is
    written in `plain_direction`'s form, so one write tidies a hand edit.
    The `character` and `hinted` columns are written only while a row fills
    them, so a table with none keeps its old form."""
    rows = read_rows(table)
    old = rows.get(path.casefold(), (path, Override()))[1]
    new = Override(
        old.tone if tone is None else tone.strip(),
        old.direction if direction is None else plain_direction(direction),
        old.character if character is None else character.strip(),
        old.hinted if hinted is None else " ".join(hinted.split()),
    )
    if new.tone or new.direction or new.character or new.hinted:
        rows[path.casefold()] = (path, new)
    else:
        rows.pop(path.casefold(), None)
    write_rows(table, rows)
    return new


def write_rows(table: Path, rows: dict[str, tuple[str, Override]]) -> None:
    """Write `voice-tones` rows sorted by path, atomically."""
    chosen = any(row.character for _kept, row in rows.values())
    hinted_any = any(row.hinted for _kept, row in rows.values())
    table.parent.mkdir(parents=True, exist_ok=True)
    temporary = table.with_name(table.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n",
                            quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow((*HEADER, *[CHARACTER_COLUMN] * chosen,
                         *[HINTED_COLUMN] * hinted_any))
        for key in sorted(rows):
            kept, row = rows[key]
            writer.writerow((kept, row.tone, row.direction, *[row.character] * chosen,
                             *[row.hinted] * hinted_any))
    os.replace(temporary, table)
