"""Characters: the named speakers that own the voices (plan/261109-1221).

A character holds a voice: its own ElevenLabs voice (`voice_id`,
`voice_name`, and a `tones` map that may give a tone its own), or the voice
of another character it names by `voice_from`. Either way it keeps its own
model, settings, tags, effect and note (plan/261109-1221/D4): a borrower takes only the
lender's voice IDs, base and per tone, so a re-clone of the lender carries
over. Borrowing is one hop (plan/261109-1221/I3).

Every clip group may name a default character; a line speaks as its
`voice-tones` row's character, else its video row's, else its group's
default (`tools/voice/tones.py#resolve`, plan/261109-1221/D3). A character's id is a positive
integer, never reused (plan/261109-1221/D2); its name is free text, and its slug comes from
the name.

The table is core's (`layout.place(layer, "characters")`, plan/261109-1221/D11): a mod layer
reads it and may not write it. On disk it is
`{"characters": {"<id>": {...}}, "groups": {"<group key>": <id>}}`. The
tools never delete a character (plan/261109-1221/I5); a hand edit that leaves a reference
dangling fails the `characters` check (tools/checks/characters.py).
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import unicodedata
from typing import Any

# The voice fields a tone may replace (`tone_config`).
VOICE_FIELDS: tuple[str, ...] = ("voice_id", "voice_name", "model_id", "settings")
# The fields a borrower takes from its lender (plan/261109-1221/D4).
BORROWED_FIELDS: tuple[str, ...] = ("voice_id", "voice_name")


@dataclass
class Table:
    """The characters by id and each group's default character's id."""
    characters: dict[int, dict[str, Any]] = field(default_factory=dict)
    groups: dict[str, int] = field(default_factory=dict)

    def as_json(self) -> dict[str, Any]:
        return {"characters": {str(cid): config for cid, config in sorted(self.characters.items())},
                "groups": dict(sorted(self.groups.items()))}

    def next_id(self) -> int:
        return max(self.characters, default=0) + 1

    def name(self, cid: int | None) -> str:
        found = self.characters.get(cid) if cid is not None else None
        return str(found.get("name") or f"character {cid}") if found else ""


def parse_id(text: object) -> int:
    """A character id from a table cell or a JSON value; ValueError when it
    is no positive whole number."""
    raw = str(text).strip()
    if not raw.isdigit() or int(raw) <= 0:
        raise ValueError(f"{raw!r} is no character id (a whole number from 1)")
    return int(raw)


def from_json(data: dict[str, Any]) -> Table:
    """A table from its JSON form; a key or value that is no id is skipped
    here and named by `problems`."""
    table = Table()
    characters = data.get("characters")
    for key, config in (characters.items() if isinstance(characters, dict) else ()):
        try:
            table.characters[parse_id(key)] = config if isinstance(config, dict) else {}
        except ValueError:
            continue
    groups = data.get("groups")
    for key, cid in (groups.items() if isinstance(groups, dict) else ()):
        try:
            table.groups[str(key)] = parse_id(cid)
        except ValueError:
            continue
    return table


def read(paths: Iterable[Path]) -> Table:
    """The tables of `paths` merged, a later file's character or group
    winning; a missing or broken file adds nothing."""
    merged = Table()
    for path in paths:
        if not path.is_file():
            continue
        try:
            loaded = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(loaded, dict):
            found = from_json(loaded)
            merged.characters.update(found.characters)
            merged.groups.update(found.groups)
    return merged


def lender(table: Table, cid: int) -> tuple[int, dict[str, Any]]:
    """The character whose voice `cid` speaks with, and its config: itself,
    or the one its `voice_from` names, followed once. Raise ValueError for
    a missing id, a lender that is missing, or one that borrows (plan/261109-1221/I3)."""
    config = table.characters.get(cid)
    if config is None:
        raise ValueError(f"no character {cid}")
    target = config.get("voice_from")
    if not target:
        return cid, config
    try:
        lent = parse_id(target)
    except ValueError as error:
        raise ValueError(f"{table.name(cid)} ({cid}) borrows from {target!r}: {error}") from error
    found = table.characters.get(lent)
    if found is None:
        raise ValueError(f"{table.name(cid)} ({cid}) borrows the voice of character {lent}, "
                         f"which does not exist")
    if found.get("voice_from"):
        raise ValueError(f"{table.name(cid)} ({cid}) borrows from {table.name(lent)} ({lent}), "
                         f"which borrows its own; borrowing is one hop")
    return lent, found


def tone_config(config: dict[str, Any], tone: str) -> dict[str, Any]:
    """A tone's voice fields from one config: its base fields, with what its
    `tones` map sets for the tone laid over them."""
    tones = config.get("tones")
    own = tones.get(tone) if isinstance(tones, dict) else None
    own = own if isinstance(own, dict) else {}
    voice = {name: config.get(name) for name in VOICE_FIELDS}
    for name in VOICE_FIELDS:
        if own.get(name):
            voice[name] = own[name]
    if isinstance(config.get("settings"), dict) and isinstance(own.get("settings"), dict):
        voice["settings"] = {**config["settings"], **own["settings"]}
    return voice


def voice(table: Table, cid: int, tone: str) -> dict[str, Any]:
    """The voice a character speaks a tone with (plan/261109-1221/D4): the lender's voice ID
    and name for the tone, the character's own model and settings for it.
    Raise ValueError as `lender` does."""
    lent, found = lender(table, cid)
    own = tone_config(table.characters[cid], tone)
    if lent != cid:
        borrowed = tone_config(found, tone)
        for name in BORROWED_FIELDS:
            own[name] = borrowed[name]
    return own


def borrowers(table: Table, cid: int) -> list[int]:
    """The ids of the characters whose `voice_from` names `cid`."""
    return sorted(other for other, config in table.characters.items()
                  if str(config.get("voice_from") or "") == str(cid))


def keep_voice(table: Table, cid: int) -> dict[str, Any]:
    """Make a borrower speak with its lender's current voice IDs as its own
    (plan/261109-1221/D12): its base and each tone's voice ID and name come
    to equal what `voice` gives it now, and its `voice_from` goes. Its
    model, settings, tags and effect stay. Return its entry; ValueError
    when it borrows nothing or its lender has no voice."""
    entry = table.characters.get(cid)
    if entry is None:
        raise ValueError(f"no character {cid}")
    lent, found = lender(table, cid)
    if lent == cid:
        raise ValueError(f"{table.name(cid)} ({cid}) borrows no voice")
    if not found.get("voice_id"):
        raise ValueError(f"{table.name(lent)} ({lent}) has no voice for "
                         f"{table.name(cid)} to keep")
    base = tone_config(found, "")
    lent_tones = found.get("tones") if isinstance(found.get("tones"), dict) else {}
    own_tones = entry.get("tones") if isinstance(entry.get("tones"), dict) else {}
    kept: dict[str, Any] = {}
    for tone in sorted({*lent_tones, *own_tones}):
        voice_fields = tone_config(found, tone)
        own = {name: value for name, value in dict(own_tones.get(tone) or {}).items()
               if name not in BORROWED_FIELDS}
        if voice_fields["voice_id"] != base["voice_id"]:
            own.update({name: voice_fields[name] for name in BORROWED_FIELDS})
        if own:
            kept[tone] = own
    for name in BORROWED_FIELDS:
        entry[name] = base[name]
    if kept:
        entry["tones"] = kept
    else:
        entry.pop("tones", None)
    entry.pop("voice_from", None)
    return entry


def has_voice(table: Table, cid: int) -> bool:
    """True when a character, after `voice_from`, has a base voice."""
    try:
        return bool(lender(table, cid)[1].get("voice_id"))
    except ValueError:
        return False


def problems(table: Table, data: dict[str, Any] | None = None) -> list[str]:
    """One line per broken reference of the table: a key or a group's value
    that is no id (read from `data`, the raw JSON, when given), a group
    whose default is missing, a character that borrows from a missing one
    or one that borrows, or one with no name."""
    out: list[str] = []
    if data is not None:
        characters = data.get("characters")
        for key in (characters if isinstance(characters, dict) else {}):
            try:
                parse_id(key)
            except ValueError as error:
                out.append(f"characters: {error}")
        groups = data.get("groups")
        for key, cid in (groups.items() if isinstance(groups, dict) else ()):
            try:
                parse_id(cid)
            except ValueError as error:
                out.append(f"characters: group {key}: {error}")
    for key, cid in sorted(table.groups.items()):
        if cid not in table.characters:
            out.append(f"characters: group {key} names character {cid}, which does not exist")
    for cid, config in sorted(table.characters.items()):
        if not str(config.get("name") or "").strip():
            out.append(f"characters: character {cid} has no name")
        if config.get("voice_from"):
            try:
                lender(table, cid)
            except ValueError as error:
                out.append(f"characters: {error}")
    return out


def slug(name: str) -> str:
    """The URL slug of a name: lowercase ASCII words joined by hyphens."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", plain.casefold()).strip("-") or "character"
