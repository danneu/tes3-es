"""A voiced line's tone: which voice speaks it, and how (plan/261023-0940/D1).

A tone is a voice plus an optional direction (audio tags sent ahead of the
line, tools/voice/ui/eleven.py#directed_text) and settings. A bank in
`voices.json` holds its base voice; its optional `tones` map gives a tone
its own direction and, where the tag is not enough, its own voice, model
or settings. A tone the map leaves out speaks with the base voice and no
direction, so a bank without tones sounds as it did before tones existed.

A line's tone comes from its file prefix (`PREFIX_TONES`; an unmapped
prefix is `neutral`), unless the layer's `voice-tones` table overrides it.
That table also holds per-line directions, which win over the tone's.
`resolve` is the one place a line's tone is decided (plan/261023-0940/I4):
generation, the voice UI and the provenance all read it.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
import os
from pathlib import Path
import re
from typing import Any

TONES: tuple[str, ...] = ("neutral", "aggressive", "fear", "pain")
DEFAULT_TONE: str = "neutral"

# The file prefix -> tone rule, casefolded (plan/261023-0940/E4).
PREFIX_TONES: dict[str, str] = {
    **dict.fromkeys(("atk", "batk", "cratk", "thf", "int", "op"), "aggressive"),
    **dict.fromkeys(("fle", "bfle"), "fear"),
    "hit": "pain",
}

# The directions a freshly cloned bank starts with (plan/261023-0940/D7);
# the owner tunes them per bank in voice-ui.
DEFAULT_DIRECTIONS: dict[str, str] = {
    "neutral": "",
    "aggressive": "angry",
    "fear": "scared",
    "pain": "in pain",
}

HEADER: tuple[str, str, str] = ("path", "tone", "direction")
_PREFIX = re.compile(r"^([A-Za-z]+)_")
# The base voice fields a tone may replace.
VOICE_FIELDS: tuple[str, ...] = ("voice_id", "voice_name", "model_id", "settings")


_TAG = re.compile(r"\[([^\]]*)\]")


def plain_direction(direction: str) -> str:
    """A direction as the owner types and reads it: its tags joined by
    commas, with no brackets. The send adds them
    (`tools/voice/ui/eleven.py#directed_text`), since a v3/v4 model reads
    only bracketed words as tags."""
    tags = [tag.strip() for tag in _TAG.findall(direction)]
    rest = _TAG.sub(" ", direction).strip(" ,")
    return ", ".join([tag for tag in tags if tag] + ([" ".join(rest.split())] if rest else []))


@dataclass(frozen=True)
class Override:
    """One `voice-tones` row: a line's tone and direction; either may be empty."""
    tone: str = ""
    direction: str = ""


@dataclass(frozen=True)
class Tone:
    """What a line is generated with, and where its tone came from."""
    name: str
    source: str  # "override" or "rule"
    voice: dict[str, Any]  # voice_id, voice_name, model_id, settings
    direction: str  # what is sent: the line's direction, else the tone's
    line_direction: str  # the line's override direction, "" if none
    tone_direction: str  # the tone's own direction


def prefix_tone(path: str) -> str:
    """Return the tone the file prefix of a voice path gives, `neutral` if unmapped."""
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    match = _PREFIX.match(name)
    if match is None:
        return DEFAULT_TONE
    return PREFIX_TONES.get(match.group(1).casefold(), DEFAULT_TONE)


def tone_config(bank: dict[str, Any], tone: str) -> tuple[dict[str, Any], str]:
    """Return a tone's voice fields and direction: the base voice of the bank,
    with whatever the bank's `tones` map sets for the tone laid over it."""
    tones = bank.get("tones")
    own = tones.get(tone) if isinstance(tones, dict) else None
    own = own if isinstance(own, dict) else {}
    voice = {name: bank.get(name) for name in VOICE_FIELDS}
    for name in VOICE_FIELDS:
        if own.get(name):
            voice[name] = own[name]
    if isinstance(bank.get("settings"), dict) and isinstance(own.get("settings"), dict):
        voice["settings"] = {**bank["settings"], **own["settings"]}
    return voice, plain_direction(str(own.get("direction") or ""))


def resolve(path: str, bank: dict[str, Any], overrides: dict[str, Override]) -> Tone:
    """Return a line's tone: its override if any, else its prefix rule."""
    override = overrides.get(path.casefold(), Override())
    name = override.tone if override.tone in TONES else prefix_tone(path)
    voice, tone_direction = tone_config(bank, name)
    return Tone(
        name=name,
        source="override" if override.tone in TONES else "rule",
        voice=voice,
        direction=override.direction or tone_direction,
        line_direction=override.direction,
        tone_direction=tone_direction,
    )


def read_overrides(table: Path) -> dict[str, Override]:
    """Return the `voice-tones` rows keyed by casefolded path; {} if missing."""
    if not table.is_file():
        return {}
    found: dict[str, Override] = {}
    with table.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            path = (row.get("path") or "").strip()
            tone = (row.get("tone") or "").strip()
            if tone and tone not in TONES:
                raise ValueError(f"{table}: {path} has unknown tone {tone!r}; use one of {TONES}")
            if path:
                found[path.casefold()] = Override(
                    tone, plain_direction(row.get("direction") or ""))
    return found


def set_override(table: Path, path: str, tone: str | None = None,
                 direction: str | None = None) -> Override:
    """Set a line's tone or direction in `voice-tones` (None leaves a column as
    it is, "" clears it); a row left with both empty is dropped. Writes the
    table sorted by path, atomically, and returns the line's row."""
    if tone and tone not in TONES:
        raise ValueError(f"unknown tone {tone!r}; use one of {TONES}")
    rows: dict[str, tuple[str, Override]] = {}
    if table.is_file():
        with table.open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream, delimiter="\t"):
                kept = (row.get("path") or "").strip()
                if kept:
                    rows[kept.casefold()] = (kept, Override(
                        (row.get("tone") or "").strip(), (row.get("direction") or "").strip()))
    old = rows.get(path.casefold(), (path, Override()))[1]
    new = Override(
        old.tone if tone is None else tone.strip(),
        old.direction if direction is None else plain_direction(direction),
    )
    if new.tone or new.direction:
        rows[path.casefold()] = (path, new)
    else:
        rows.pop(path.casefold(), None)
    table.parent.mkdir(parents=True, exist_ok=True)
    temporary = table.with_name(table.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(HEADER)
        for key in sorted(rows):
            kept, row = rows[key]
            writer.writerow((kept, row.tone, row.direction))
    os.replace(temporary, table)
    return new
