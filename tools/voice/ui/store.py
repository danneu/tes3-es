"""Persistence: the character table, provenance.json and the candidate directories."""

from __future__ import annotations

from collections.abc import Sequence
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import threading
import time
from typing import Any, Callable
import uuid

from tools.tree.atomic import atomic_binary
from tools.voice import characters as characters_mod, tones
from tools.voice.ui import eleven
from tools.voice.ui.dircache import DirCache, Listing


CANDIDATE_ID_RE: re.Pattern[str] = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)

SKIP_TOOL: str = "none"
DEFAULT_SKIP_REASON: str = "no speech"
GRUNT_SKIP_REASON: str = "grunt; keeps the English"
NO_TEXT_SKIP_REASON: str = "no text; keeps the English"
VOICE_ID: re.Pattern[str] = re.compile(r"[A-Za-z0-9]{1,64}")
# A clip's provenance tool, and whether the owner has heard a clip or mark:
# `auto` for a tool's no-speech mark until the owner keeps it, `approved`
# once heard. A clip is only ever promoted by the owner, so it is
# `approved` (TOOL-0528, plan/261023-0940/D5, I1).
# `actor` is a person's recording, installed whole
# (tools/voice/ui/server.py#State.install_recording); no take replaces it.
ACTOR_TOOL: str = "actor"
CLIP_TOOLS: frozenset[str] = frozenset({"elevenlabs", "manual", ACTOR_TOOL})
REVIEW_AUTO: str = "auto"
REVIEW_APPROVED: str = "approved"
REVIEWS: frozenset[str] = frozenset({REVIEW_AUTO, REVIEW_APPROVED})

DEFAULT_SETTINGS: dict[str, Any] = {
    "stability": 0.5,
    "similarity_boost": 0.75,
    "style": 0.0,
    "use_speaker_boost": True,
    "speed": 1.0,
}


_UUID7: Any = getattr(uuid, "uuid7", None)
_MILLIS_LOCK: threading.Lock = threading.Lock()
_LAST_MILLIS: int = 0


def uuid7_from_millis(millis: int) -> str:
    """Build an RFC 9562 version 7 UUID string from a unix-millisecond stamp."""
    raw = bytearray((millis & ((1 << 48) - 1)).to_bytes(6, "big") + secrets.token_bytes(10))
    raw[6] = (raw[6] & 0x0F) | 0x70  # version 7
    raw[8] = (raw[8] & 0x3F) | 0x80  # variant 10
    return str(uuid.UUID(bytes=bytes(raw)))


def _next_millis() -> int:
    """Return a unix-millisecond stamp that never repeats within this process."""
    global _LAST_MILLIS
    with _MILLIS_LOCK:
        millis = int(time.time() * 1000)
        if millis <= _LAST_MILLIS:
            millis = _LAST_MILLIS + 1
        _LAST_MILLIS = millis
        return millis


def uuid7() -> str:
    """Return a fresh time-ordered UUIDv7 as the standard 36-character string."""
    if _UUID7 is not None:
        return str(_UUID7())
    return uuid7_from_millis(_next_millis())


def is_candidate_id(text: str) -> bool:
    """Report whether a string is a well-formed candidate id."""
    return bool(CANDIDATE_ID_RE.match(text))


def now_stamp() -> str:
    """Return the current UTC time in the format used in the JSON files."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# The provenance field holding when the owner last decided on a clip or a
# mark: kept it, picked its take, or chose the English over it.
REVIEWED: str = "reviewed"


def updated_stamp(made: dict[str, Any]) -> str:
    """When a clip or mark last changed: the newest of its promote, mark and
    review stamps, or "" with none. `now_stamp` stamps sort as strings."""
    return max(str(made.get(name) or "") for name in ("promoted", "marked", REVIEWED))


def write_json(path: Path, data: dict[str, Any]) -> None:
    """Write sorted, 2-space-indented JSON with a trailing newline, atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True)
        stream.write("\n")
    os.replace(temporary, path)


def read_json(path: Path, fallback: dict[str, Any]) -> dict[str, Any]:
    """Read a JSON object, returning the fallback when it is missing or broken."""
    if not path.is_file():
        return dict(fallback)
    try:
        with path.open(encoding="utf-8") as stream:
            loaded = json.load(stream)
    except (OSError, ValueError):
        return dict(fallback)
    return loaded if isinstance(loaded, dict) else dict(fallback)


def prepare_tags(given: object) -> list[str]:
    """Return a bank's `tags` as stored: the audio tags the owner keeps for
    its voice, each as `tones.plain_direction` writes it, once, in order."""
    if not isinstance(given, list):
        return []
    tags: list[str] = []
    for tag in given:
        plain = tones.plain_direction(str(tag or ""))
        if plain and plain not in tags:
            tags.append(plain)
    return tags


def prepare_tones(given: object) -> dict[str, dict[str, Any]]:
    """Return a bank's `tones` map as stored: known tones only, each keeping
    the voice fields it replaces. A direction belongs to a line, never to a
    tone (TOOL-0527), so a tone's `direction` is dropped."""
    if not isinstance(given, dict):
        return {}
    prepared: dict[str, dict[str, Any]] = {}
    for name, own in given.items():
        if name not in tones.TONES:
            raise ValueError(f"unknown tone {name!r}; use one of {tones.TONES}")
        if not isinstance(own, dict):
            continue
        kept: dict[str, Any] = {}
        for field in tones.VOICE_FIELDS:
            if own.get(field):
                kept[field] = own[field]
        if kept:
            prepared[name] = kept
    return prepared


def candidate_ids_in(listing: Listing) -> list[str]:
    """Return the candidate ids a candidate directory's listing holds, oldest first."""
    return [name[: -len(".json")] for name in listing.files
            if name.endswith(".json") and is_candidate_id(name[: -len(".json")])]


class SkipConflict(Exception):
    """Raised when a file that already has Spanish audio is marked as no speech."""


class Store:
    """Owns the checked-in JSON state and the throwaway candidate files."""

    def __init__(self, work_root: Path, characters_path: Path | None = None,
                 provenance_path: Path | None = None,
                 inherited_characters: Sequence[Path] = ()) -> None:
        """`work_root` holds the throwaway candidates and samples (the layer's
        tmp folder); the two JSON files are the layer's voice parts
        (tools/layout.py), kept under `work_root` when not given.
        `inherited_characters` are the ancestors' character tables, root
        first: a layer's lines speak with their characters
        (plan/261103-1304/D5). Only the root layer, which has none, writes
        characters (`own_characters`, plan/261109-1221/D11): a voice made
        under a mod layer would serve its lines alone and spend a second
        slot when core needs the same speaker."""
        self.characters_path = characters_path or work_root / "characters.json"
        self.inherited_characters = list(inherited_characters)
        self.provenance_path = provenance_path or work_root / "provenance.json"
        self.candidate_root = work_root / "voice-candidates"
        self.sample_root = work_root / "voice-samples"
        self._lock = threading.Lock()
        # provenance.json parsed, keyed by the file's stat: a group view asks
        # for several entries per line, and parsing the file each time made
        # opening a large bank take seconds.
        self._provenance_cache: tuple[tuple[int, int, int], dict[str, Any]] | None = None
        # The candidate tree and the Spanish clips, listed once per change:
        # the review queue and the counts read every line's candidates.
        self.dirs = DirCache()

    # --- the character table (tools/voice/characters.py) -------------------

    def characters(self) -> characters_mod.Table:
        """Return the character table, the layer's own over its ancestors'."""
        return characters_mod.read((*self.inherited_characters, self.characters_path))

    def own_characters(self) -> None:
        """Raise ValueError unless this layer may write characters (`__init__`)."""
        if self.inherited_characters:
            raise ValueError("characters are core's: clone or change one in core (no --layer), "
                             "and every layer speaks with it")

    def character(self, cid: int) -> dict[str, Any] | None:
        """Return a character's config, or None."""
        return self.characters().characters.get(cid)

    def group_character(self, group_key: str) -> dict[str, Any] | None:
        """Return a group's default character's config, or None."""
        table = self.characters()
        cid = table.groups.get(group_key)
        return table.characters.get(cid) if cid is not None else None

    def default_for(self, group_key: str, name: str = "") -> int:
        """Return a group's default character, made and named `name` (the
        group key when empty) and set as the default when it has none, so
        a voice saved or cloned for the group has a speaker
        (plan/261109-1221/D1)."""
        cid = self.characters().groups.get(group_key)
        if cid is None:
            cid = self.create_character(name or group_key)
            self.set_default(group_key, cid)
        return cid

    def set_group_voice(self, group_key: str, config: dict[str, Any],
                        name: str = "") -> dict[str, Any]:
        """Save a voice as a group's default character's own (`default_for`)."""
        self.own_characters()
        return self.set_voice(self.default_for(group_key, name), config)

    def _change(self, edit: Callable[[characters_mod.Table], Any]) -> Any:
        """Read the table, apply `edit`, refuse a result with a broken
        reference (plan/261109-1221/PO4), write it and return what `edit`
        returned. A refused edit leaves the saved table as it was."""
        self.own_characters()
        with self._lock:
            table = characters_mod.read((self.characters_path,))
            result = edit(table)
            broken = characters_mod.problems(table)
            if broken:
                raise ValueError("; ".join(line.removeprefix("characters: ")
                                           for line in broken))
            write_json(self.characters_path, table.as_json())
        return result

    def create_character(self, name: str) -> int:
        """Add a character with no voice yet and return its id, never one
        used before (plan/261109-1221/D2)."""
        name = " ".join(name.split())
        if not name:
            raise ValueError("a character needs a name")

        def edit(table: characters_mod.Table) -> int:
            cid = table.next_id()
            table.characters[cid] = {"name": name}
            return cid
        return int(self._change(edit))

    def set_voice(self, cid: int, config: dict[str, Any]) -> dict[str, Any]:
        """Store a character's own voice and return its entry as written.

        A config without `tones`, `tags` or `effect` keeps the character's
        saved ones, so saving or re-cloning the base voice never drops them.
        A saved voice is the character's own, so it drops its `voice_from`
        (`set_voice_from`); its name stays."""
        prepared: dict[str, Any] = {
            "voice_id": str(config.get("voice_id") or ""),
            "voice_name": str(config.get("voice_name") or ""),
            "model_id": str(config.get("model_id") or eleven.DEFAULT_MODEL),
            "settings": {**DEFAULT_SETTINGS, **dict(config.get("settings") or {})},
        }
        note = config.get("note")
        if note:
            prepared["note"] = str(note)
        cloned_from = config.get("cloned_from")
        if isinstance(cloned_from, dict):
            prepared["cloned_from"] = cloned_from

        def edit(table: characters_mod.Table) -> dict[str, Any]:
            previous = table.characters.get(cid)
            if previous is None:
                raise ValueError(f"no character {cid}")
            prepared["name"] = previous.get("name") or f"character {cid}"
            for name, prepare in (("tones", prepare_tones), ("tags", prepare_tags)):
                given = config.get(name)
                kept = prepare(previous.get(name) if given is None else given)
                if kept:
                    prepared[name] = kept
            effect = config.get("effect")
            if effect is None:
                effect = previous.get("effect")
            if isinstance(effect, dict) and effect:
                prepared["effect"] = effect
            table.characters[cid] = prepared
            return prepared
        return dict(self._change(edit))

    def set_voice_from(self, cid: int, lender: int | None) -> dict[str, Any]:
        """Make a character speak with another's voice IDs
        (plan/261109-1221/D4), or with its own again when `lender` is None,
        and return its entry as written. Its own voice fields stay, unread
        while `voice_from` is set, so going back loses nothing. A lender
        with no voice of its own, itself, or a borrow that would chain is
        refused (plan/261109-1221/I3)."""
        def edit(table: characters_mod.Table) -> dict[str, Any]:
            entry = table.characters.get(cid)
            if entry is None:
                raise ValueError(f"no character {cid}")
            if lender is None:
                entry.pop("voice_from", None)
                return entry
            if lender == cid:
                raise ValueError(f"{table.name(cid)} cannot borrow its own voice")
            found = table.characters.get(lender)
            if found is None or found.get("voice_from") or not found.get("voice_id"):
                raise ValueError(f"character {lender} has no voice of its own to lend")
            borrowers = sorted(table.name(other) for other, config in table.characters.items()
                               if config.get("voice_from") == cid)
            if borrowers:
                raise ValueError(f"{', '.join(borrowers)} borrow {table.name(cid)}'s voice; "
                                 f"borrowing is one hop")
            entry["voice_from"] = lender
            return entry
        return dict(self._change(edit))

    def keep_voice(self, cid: int) -> dict[str, Any]:
        """Make a borrower keep its lender's voice as its own before the
        lender is re-cloned (characters.keep_voice, plan/261109-1221/D12),
        and return its entry as written."""
        return dict(self._change(lambda table: characters_mod.keep_voice(table, cid)))

    def rename(self, cid: int, name: str) -> str:
        """Rename a character and return the name as stored; its id stays
        (plan/261109-1221/I6)."""
        name = " ".join(name.split())
        if not name:
            raise ValueError("a character needs a name")

        def edit(table: characters_mod.Table) -> None:
            entry = table.characters.get(cid)
            if entry is None:
                raise ValueError(f"no character {cid}")
            entry["name"] = name
        self._change(edit)
        return name

    def set_tags(self, cid: int, given: list[str]) -> list[str]:
        """Replace only a character's `tags` and return them as stored, so
        the review page can add and drop tags while it nudges retakes."""
        tags = prepare_tags(given)

        def edit(table: characters_mod.Table) -> None:
            entry = table.characters.get(cid)
            if entry is None:
                raise ValueError(f"no character {cid}")
            if tags:
                entry["tags"] = tags
            else:
                entry.pop("tags", None)
        self._change(edit)
        return tags

    def set_default(self, group_key: str, cid: int | None) -> int | None:
        """Make a character a group's default, or clear the group's default
        with None; return it. The character must exist (plan/261109-1221/PO4)."""
        def edit(table: characters_mod.Table) -> None:
            if cid is None:
                table.groups.pop(group_key, None)
            elif cid not in table.characters:
                raise ValueError(f"no character {cid}")
            else:
                table.groups[group_key] = cid
        self._change(edit)
        return cid

    # --- provenance.json --------------------------------------------------

    def _provenance_shared(self) -> dict[str, Any]:
        """Return the parsed provenance.json, re-read only when the file's
        stat changes (every write replaces it). Callers must not mutate it."""
        try:
            found = self.provenance_path.stat()
        except OSError:
            return {}
        stamp = (found.st_mtime_ns, found.st_size, found.st_ino)
        cached = self._provenance_cache
        if cached is not None and cached[0] == stamp:
            return cached[1]
        data = read_json(self.provenance_path, {})
        self._provenance_cache = (stamp, data)
        return data

    def provenance(self) -> dict[str, Any]:
        """Return the promoted file -> how it was made mapping; the caller's
        own copy."""
        return copy.deepcopy(self._provenance_shared())

    def provenance_for(self, path: str) -> dict[str, Any] | None:
        """Return a copy of the provenance entry for a relative voice path, or None."""
        entry = self._provenance_shared().get(path)
        return copy.deepcopy(entry) if isinstance(entry, dict) else None

    def set_provenance(self, path: str, entry: dict[str, Any]) -> None:
        """Record how one promoted file was made."""
        with self._lock:
            data = self.provenance()
            data[path] = entry
            write_json(self.provenance_path, data)

    def drop_provenance(self, path: str) -> None:
        """Forget the provenance of a file whose Spanish audio was removed."""
        with self._lock:
            data = self.provenance()
            if data.pop(path, None) is not None:
                write_json(self.provenance_path, data)

    # --- "needs no translation" marks -------------------------------------

    def is_skipped(self, path: str) -> bool:
        """Report whether a file is marked as having no spoken words."""
        entry = self.provenance_for(path)
        return bool(entry and entry.get("tool") == SKIP_TOOL)

    def skip_reason(self, path: str) -> str | None:
        """Return the reason recorded with a file's no-speech mark, or None."""
        entry = self.provenance_for(path)
        if not entry or entry.get("tool") != SKIP_TOOL:
            return None
        return str(entry.get("reason") or DEFAULT_SKIP_REASON)

    def skipped_paths(self) -> set[str]:
        """Return every path marked as needing no translation."""
        return {
            path
            for path, entry in self.provenance().items()
            if isinstance(entry, dict) and entry.get("tool") == SKIP_TOOL
        }

    def mark_skip(self, path: str, reason: str, clip: Path,
                  review: str | None = None) -> dict[str, Any]:
        """Record that a file has no spoken words; refuse it when its Spanish
        clip, at `clip`, exists. A mark a tool made carries `review` (`auto` until the owner
        confirms it); the owner's own marks carry none."""
        if clip.is_file():
            raise SkipConflict(f"{path} has Spanish audio; remove it before marking it no speech")
        entry: dict[str, Any] = {
            "tool": SKIP_TOOL,
            "reason": (reason or "").strip() or DEFAULT_SKIP_REASON,
            "marked": now_stamp(),
        }
        if review is not None:
            entry["review"] = review
        self.set_provenance(path, entry)
        return entry

    def unmark_skip(self, path: str) -> bool:
        """Drop a file's no-speech mark; report whether one was there."""
        if not self.is_skipped(path):
            return False
        self.drop_provenance(path)
        return True

    # --- candidates -------------------------------------------------------

    def candidate_dir(self, path: str) -> Path:
        """Return the directory holding the candidates for one voice file."""
        stem = path[: -len(".mp3")] if path.casefold().endswith(".mp3") else path
        return self.candidate_root / stem

    def candidate_ids(self, path: str) -> list[str]:
        """Return the candidate ids present for a voice file, oldest first."""
        found = self.dirs.listing(str(self.candidate_dir(path)))
        return candidate_ids_in(found) if found is not None else []

    def candidate_files(self, path: str, candidate_id: str) -> tuple[Path, Path, Path]:
        """Return the (raw mp3, normalized mp3, metadata) paths of a candidate."""
        if not is_candidate_id(candidate_id):
            raise ValueError(f"bad candidate id: {candidate_id}")
        directory = self.candidate_dir(path)
        return (
            directory / f"{candidate_id}.raw.mp3",
            directory / f"{candidate_id}.mp3",
            directory / f"{candidate_id}.json",
        )

    def candidates(self, path: str) -> list[dict[str, Any]]:
        """Return the metadata of every candidate for a voice file."""
        directory = self.candidate_dir(path)

        def read(listing: Listing) -> list[dict[str, Any]]:
            metas: list[dict[str, Any]] = []
            for candidate_id in candidate_ids_in(listing):
                meta = read_json(directory / f"{candidate_id}.json", {})
                meta["candidate"] = candidate_id
                meta["exists"] = f"{candidate_id}.mp3" in listing.files
                metas.append(meta)
            return metas

        promoted = (self.provenance_for(path) or {}).get("candidate")
        found = self.dirs.derive(str(directory), "candidates", read) or []
        return [{**copy.deepcopy(meta), "promoted": promoted == meta["candidate"]}
                for meta in found]

    def write_candidate(
        self, path: str, candidate_id: str, raw: bytes, meta: dict[str, Any]
    ) -> None:
        """Write a candidate's raw audio and metadata (the normalized mp3 is separate)."""
        raw_path, _normalized, meta_path = self.candidate_files(path, candidate_id)
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(raw)
        write_json(meta_path, meta)

    def delete_other_candidates(self, path: str) -> int:
        """Remove every candidate of a voice file except the promoted one; return the count."""
        promoted = (self.provenance_for(path) or {}).get("candidate")
        removed = 0
        for candidate_id in self.candidate_ids(path):
            if candidate_id == promoted:
                continue
            if self.delete_candidate(path, candidate_id):
                removed += 1
        return removed

    def delete_candidate(self, path: str, candidate_id: str) -> bool:
        """Remove a candidate's three files; report whether anything was removed."""
        removed = False
        for target in self.candidate_files(path, candidate_id):
            if target.is_file():
                target.unlink()
                removed = True
        directory = self.candidate_dir(path)
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
        return removed

    def migrate_candidates(self) -> list[dict[str, Any]]:
        """Rename integer-named candidates to fresh uuid7 ids; rewrite provenance."""
        root = self.candidate_root
        if not root.is_dir():
            return []
        renamed: list[dict[str, Any]] = []
        directories = sorted(item for item in root.rglob("*") if item.is_dir())
        for directory in directories:
            numbers: set[int] = set()
            for entry in directory.iterdir():
                head = entry.name.split(".")[0]
                if entry.is_file() and head.isdigit():
                    numbers.add(int(head))
            if not numbers:
                continue
            voice_path = f"{directory.relative_to(root).as_posix()}.mp3"
            for number in sorted(numbers):
                new_id = uuid7()
                for entry in sorted(directory.iterdir()):
                    head, _, suffix = entry.name.partition(".")
                    if entry.is_file() and head == str(number):
                        entry.rename(directory / f"{new_id}.{suffix}")
                meta_path = directory / f"{new_id}.json"
                meta = read_json(meta_path, {})
                if meta:
                    meta["candidate"] = new_id
                    write_json(meta_path, meta)
                renamed.append({"path": voice_path, "number": number, "id": new_id})
        self._rewrite_provenance_candidates(renamed)
        return renamed

    def _rewrite_provenance_candidates(self, renamed: list[dict[str, Any]]) -> None:
        """Point provenance entries at the new id of the candidate they named."""
        if not renamed:
            return
        by_key: dict[tuple[str, int], str] = {
            (str(item["path"]).casefold(), int(item["number"])): str(item["id"])
            for item in renamed
        }
        with self._lock:
            data = self.provenance()
            changed = False
            for path, entry in data.items():
                if not isinstance(entry, dict):
                    continue
                number = entry.get("candidate")
                if not isinstance(number, int) or isinstance(number, bool):
                    continue
                new_id = by_key.get((path.replace("\\", "/").casefold(), number))
                if new_id is not None:
                    entry["candidate"] = new_id
                    changed = True
            if changed:
                write_json(self.provenance_path, data)

    def promote(self, path: str, candidate_id: str, destination: Path) -> Path:
        """Copy a normalized candidate over the Spanish voice file at
        `destination` and return it.
        The copy is published whole: a kill mid-write leaves the old clip, or
        none, never part of one (plan/261023-0940/D14)."""
        _raw, normalized, _meta = self.candidate_files(path, candidate_id)
        if not normalized.is_file():
            raise FileNotFoundError(normalized)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with normalized.open("rb") as source, atomic_binary(destination) as target:
            shutil.copyfileobj(source, target)
        return destination

    # --- voice samples ----------------------------------------------------

    def sample_dir(self, group_key: str) -> Path:
        """Return the directory holding one group's voice-clone samples."""
        return self.sample_root / group_key.replace("/", "_")

    def training_audio(self, voice_id: str, fetch: Callable[[str], bytes]) -> Path:
        """Return the local copy of a voice's training audio, fetching it once:
        a voice's training audio never changes."""
        if not VOICE_ID.fullmatch(voice_id):
            raise ValueError(f"not an ElevenLabs voice id: {voice_id!r}")
        path = self.sample_root / "elevenlabs" / f"{voice_id}.mp3"
        if not path.is_file():
            payload = fetch(voice_id)
            path.parent.mkdir(parents=True, exist_ok=True)
            with atomic_binary(path) as target:
                target.write(payload)
        return path

    def sample_files(self, group_key: str, sample_id: str) -> tuple[Path, Path]:
        """Return the (mp3, metadata) paths of one sample."""
        if not is_candidate_id(sample_id):
            raise ValueError(f"bad sample id: {sample_id}")
        directory = self.sample_dir(group_key)
        return directory / f"{sample_id}.mp3", directory / f"{sample_id}.json"

    def sample_ids(self, group_key: str) -> list[str]:
        """Return a group's sample ids, newest first."""
        directory = self.sample_dir(group_key)
        if not directory.is_dir():
            return []
        ids = [
            entry.stem
            for entry in directory.iterdir()
            if entry.suffix == ".json" and is_candidate_id(entry.stem)
        ]
        return sorted(ids, reverse=True)

    def samples(self, group_key: str) -> list[dict[str, Any]]:
        """Return the metadata of a group's samples, newest first."""
        found: list[dict[str, Any]] = []
        for sample_id in self.sample_ids(group_key):
            mp3, meta_path = self.sample_files(group_key, sample_id)
            meta = read_json(meta_path, {})
            meta["sample"] = sample_id
            meta["exists"] = mp3.is_file()
            found.append(meta)
        return found

    def write_sample(self, group_key: str, sample_id: str, meta: dict[str, Any]) -> Path:
        """Record a sample's metadata beside its mp3 and return the mp3 path."""
        mp3, meta_path = self.sample_files(group_key, sample_id)
        mp3.parent.mkdir(parents=True, exist_ok=True)
        write_json(meta_path, meta)
        return mp3

    def delete_sample(self, group_key: str, sample_id: str) -> bool:
        """Remove a sample's two files; report whether anything was removed."""
        removed = False
        for target in self.sample_files(group_key, sample_id):
            if target.is_file():
                target.unlink()
                removed = True
        directory = self.sample_dir(group_key)
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
        return removed
