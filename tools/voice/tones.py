"""A voiced line's tone: which voice speaks it, and how (plan/261023-0940/D1).

A tone picks the voice, model and settings a line speaks with. A bank in
`voices.json` holds its base voice; its optional `tones` map gives a tone
its own voice, model or settings. A tone the map leaves out speaks with the
base voice.

A line's tone comes from its file prefix (`PREFIX_TONES`; an unmapped
prefix is `neutral`), unless the layer's `voice-tones` table overrides it.
That table also holds the line's direction (audio tags sent ahead of it,
tools/voice/ui/eleven.py#directed_text). A direction belongs to its line
alone: a line with none is sent with no tags, whatever its tone (TOOL-0527).
The table's `voice` column may name another group whose voice speaks the
line (plan/261106-1602/D1), and a group in `voices.json` may name, by
`voice_from`, the group whose voice it speaks with (D3). Its `hinted` column
keeps the text of the line's promoted take while it holds the owner's hints
past its start, so a re-voice of reworded Spanish keeps them
(tools/voice/hints.py, TOOL-0605).
`resolve` is the one place a line's tone and voice are decided
(plan/261023-0940/I4): generation, the voice UI and the provenance all read it.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
import os
from pathlib import Path
import re
import threading
from typing import Any

TONES: tuple[str, ...] = ("neutral", "aggressive", "fear", "pain")
DEFAULT_TONE: str = "neutral"

# The file prefix -> tone rule, casefolded (plan/261023-0940/E4).
PREFIX_TONES: dict[str, str] = {
    **dict.fromkeys(("atk", "batk", "cratk", "thf", "int", "op"), "aggressive"),
    **dict.fromkeys(("fle", "bfle"), "fear"),
    "hit": "pain",
}

HEADER: tuple[str, str, str] = ("path", "tone", "direction")
# The column a table gains once a row names a voice (plan/261106-1602/D2).
VOICE_COLUMN: str = "voice"
# The column a table gains once a row keeps a hinted text (TOOL-0605).
HINTED_COLUMN: str = "hinted"
_PREFIX = re.compile(r"^([A-Za-z]+)_")
# The base voice fields a tone may replace.
VOICE_FIELDS: tuple[str, ...] = ("voice_id", "voice_name", "model_id", "settings")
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
    """One `voice-tones` row: a line's tone, direction, voice (a group key)
    and hinted text; any may be empty."""
    tone: str = ""
    direction: str = ""
    voice: str = ""
    hinted: str = ""


@dataclass(frozen=True)
class Tone:
    """What a line is generated with, and where its tone and voice came from."""
    name: str
    source: str  # "override" or "rule"
    voice: dict[str, Any]  # voice_id, voice_name, model_id, settings; {} if none
    direction: str  # the line's own direction, "" if none
    group: str = ""  # the group whose voice speaks the line, after `voice_from`
    chosen: str = ""  # the line's own voice override, "" if none
    error: str = ""  # why the line has no voice, "" if it has one
    hinted: str = ""  # the line's saved hinted text, "" if none (TOOL-0605)


def speaking_group(key: str, voices: dict[str, dict[str, Any]]) -> tuple[str, dict[str, Any]]:
    """Return the group whose voice a group speaks with, and its config: the
    group itself, or the one its `voice_from` names, followed once
    (plan/261106-1602/I2). Raise ValueError for a group with no entry, a
    `voice_from` to a group with none, or one that chains."""
    config = voices.get(key)
    if not isinstance(config, dict):
        raise ValueError(f"{key} has no voice")
    target = config.get("voice_from")
    if not target:
        return key, config
    found = voices.get(str(target))
    if not isinstance(found, dict):
        raise ValueError(f"{key} takes its voice from {target}, which has no voice")
    if found.get("voice_from"):
        raise ValueError(f"{key} takes its voice from {target}, which takes its own from "
                         f"{found['voice_from']}; voice_from is one hop")
    return str(target), found


def check_voices(voices: dict[str, dict[str, Any]]) -> None:
    """Raise ValueError naming the first group whose `voice_from` names no
    voice or chains (plan/261106-1602/I2)."""
    for key in sorted(voices):
        if isinstance(voices[key], dict) and voices[key].get("voice_from"):
            speaking_group(key, voices)


def has_voice(key: str, voices: dict[str, dict[str, Any]]) -> bool:
    """True when a group, after `voice_from`, has a base voice to speak with."""
    try:
        return bool(speaking_group(key, voices)[1].get("voice_id"))
    except ValueError:
        return False


def prefix_tone(path: str) -> str:
    """Return the tone the file prefix of a voice path gives, `neutral` if unmapped."""
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    match = _PREFIX.match(name)
    if match is None:
        return DEFAULT_TONE
    return PREFIX_TONES.get(match.group(1).casefold(), DEFAULT_TONE)


def tone_config(bank: dict[str, Any], tone: str) -> dict[str, Any]:
    """Return a tone's voice fields: the base voice of the bank, with
    whatever the bank's `tones` map sets for the tone laid over it."""
    tones = bank.get("tones")
    own = tones.get(tone) if isinstance(tones, dict) else None
    own = own if isinstance(own, dict) else {}
    voice = {name: bank.get(name) for name in VOICE_FIELDS}
    for name in VOICE_FIELDS:
        if own.get(name):
            voice[name] = own[name]
    if isinstance(bank.get("settings"), dict) and isinstance(own.get("settings"), dict):
        voice["settings"] = {**bank["settings"], **own["settings"]}
    return voice


def resolve(path: str, group: str, voices: dict[str, dict[str, Any]],
            overrides: dict[str, Override], missing: str = "") -> Tone:
    """Return a line's tone: its override if any, else its prefix rule; and
    its voice: the group its row's `voice` names, else `group` (the line's
    default, tools/voice/ui/catalog.py#voice_group), with `voice_from`
    followed once (plan/261106-1602/D4). A line with no voice gets an empty
    voice and the reason in `error`, so the other lines still resolve (I3);
    `missing` is the reason when it has no default group either."""
    override = overrides.get(path.casefold(), Override())
    name = override.tone if override.tone in TONES else prefix_tone(path)
    key = override.voice or group
    speaking, voice, error = key, {}, ""
    if not key:
        error = missing or f"{path} has no voice group"
    else:
        try:
            speaking, config = speaking_group(key, voices)
            voice = tone_config(config, name)
            if not voice.get("voice_id"):
                voice, error = {}, f"{path}: {speaking} has no voice for tone {name}"
        except ValueError as failed:
            error = f"{path}: {failed}"
    return Tone(
        name=name,
        source="override" if override.tone in TONES else "rule",
        voice=voice,
        direction=override.direction,
        group=speaking,
        chosen=override.voice,
        error=error,
        hinted=override.hinted,
    )


def _read_rows(table: Path) -> dict[str, tuple[str, Override]]:
    """Return the `voice-tones` rows as written, keyed by casefolded path;
    {} if missing. A table without the `voice` or `hinted` column reads as
    having none (plan/261106-1602/PO2)."""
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
                    (row.get(VOICE_COLUMN) or "").strip(),
                    (row.get(HINTED_COLUMN) or "").strip()))
    return rows


def read_overrides(table: Path) -> dict[str, Override]:
    """Return the `voice-tones` rows keyed by casefolded path; {} if missing.
    A row's voice is checked where it resolves (`resolve`), so one bad row
    fails its own line alone (plan/261106-1602/I3)."""
    found: dict[str, Override] = {}
    for key, (path, row) in _read_rows(table).items():
        if row.tone and row.tone not in TONES:
            raise ValueError(f"{table}: {path} has unknown tone {row.tone!r}; use one of {TONES}")
        found[key] = row
    return found


def set_override(table: Path, path: str, tone: str | None = None,
                 direction: str | None = None, voice: str | None = None,
                 voices: dict[str, dict[str, Any]] | None = None,
                 hinted: str | None = None) -> Override:
    """Set a line's tone, direction, voice or hinted text in `voice-tones`
    (None leaves a column as it is, "" clears it); a row left with all of them empty is
    dropped. A voice must be a group of `voices` that has one
    (plan/261106-1602/I3). Writes the table sorted by path, atomically,
    and returns the line's row."""
    if tone and tone not in TONES:
        raise ValueError(f"unknown tone {tone!r}; use one of {TONES}")
    if voice and not has_voice(voice.strip(), voices or {}):
        raise ValueError(f"{voice} has no voice to speak with")
    with _WRITE_LOCK:
        return _set_override(table, path, tone, direction, voice, hinted)


def _set_override(table: Path, path: str, tone: str | None,
                  direction: str | None, voice: str | None,
                  hinted: str | None = None) -> Override:
    """`set_override`'s read, change and write, under its lock. Every row is
    written in `plain_direction`'s form, so one write tidies a hand edit.
    The `voice` and `hinted` columns are written only while a row fills
    them, so a table with none keeps its old form."""
    rows = _read_rows(table)
    old = rows.get(path.casefold(), (path, Override()))[1]
    new = Override(
        old.tone if tone is None else tone.strip(),
        old.direction if direction is None else plain_direction(direction),
        old.voice if voice is None else voice.strip(),
        old.hinted if hinted is None else " ".join(hinted.split()),
    )
    if new.tone or new.direction or new.voice or new.hinted:
        rows[path.casefold()] = (path, new)
    else:
        rows.pop(path.casefold(), None)
    voiced = any(row.voice for _kept, row in rows.values())
    hinted_any = any(row.hinted for _kept, row in rows.values())
    table.parent.mkdir(parents=True, exist_ok=True)
    temporary = table.with_name(table.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n",
                            quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow((*HEADER, *[VOICE_COLUMN] * voiced, *[HINTED_COLUMN] * hinted_any))
        for key in sorted(rows):
            kept, row = rows[key]
            writer.writerow((kept, row.tone, row.direction, *[row.voice] * voiced,
                             *[row.hinted] * hinted_any))
    os.replace(temporary, table)
    return new
