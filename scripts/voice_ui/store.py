"""Persistence: voices.json, provenance.json and the candidate directories."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import threading
from typing import Any

CANDIDATE_ROOT: str = "tmp/voice-candidates"
VOICES_FILE: str = "voice/voices.json"
PROVENANCE_FILE: str = "voice/provenance.json"

SKIP_TOOL: str = "none"
DEFAULT_SKIP_REASON: str = "no speech"

DEFAULT_SETTINGS: dict[str, Any] = {
    "stability": 0.5,
    "similarity_boost": 0.75,
    "style": 0.0,
    "use_speaker_boost": True,
    "speed": 1.0,
}


def now_stamp() -> str:
    """Return the current UTC time in the format used in the JSON files."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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


class SkipConflict(Exception):
    """Raised when a file that already has Spanish audio is marked as no speech."""


class Store:
    """Owns the checked-in JSON state and the throwaway candidate files."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root
        self.voices_path = repo_root / VOICES_FILE
        self.provenance_path = repo_root / PROVENANCE_FILE
        self.candidate_root = repo_root / CANDIDATE_ROOT
        self._lock = threading.Lock()

    # --- voices.json ------------------------------------------------------

    def voices(self) -> dict[str, dict[str, Any]]:
        """Return the group -> voice config mapping."""
        data = read_json(self.voices_path, {"groups": {}})
        groups = data.get("groups")
        return groups if isinstance(groups, dict) else {}

    def voice_for(self, group_key: str) -> dict[str, Any] | None:
        """Return the voice config assigned to a group key, or None."""
        config = self.voices().get(group_key)
        return config if isinstance(config, dict) else None

    def set_voice(self, group_key: str, config: dict[str, Any]) -> dict[str, Any]:
        """Store a group's voice config and return the normalized form written."""
        prepared: dict[str, Any] = {
            "voice_id": str(config.get("voice_id") or ""),
            "voice_name": str(config.get("voice_name") or ""),
            "model_id": str(config.get("model_id") or "eleven_multilingual_v2"),
            "settings": {**DEFAULT_SETTINGS, **dict(config.get("settings") or {})},
        }
        note = config.get("note")
        if note:
            prepared["note"] = str(note)
        with self._lock:
            data = read_json(self.voices_path, {"groups": {}})
            groups = data.get("groups")
            if not isinstance(groups, dict):
                groups = {}
            groups[group_key] = prepared
            write_json(self.voices_path, {"groups": groups})
        return prepared

    # --- provenance.json --------------------------------------------------

    def provenance(self) -> dict[str, Any]:
        """Return the promoted file -> how it was made mapping."""
        return read_json(self.provenance_path, {})

    def provenance_for(self, path: str) -> dict[str, Any] | None:
        """Return the provenance entry for a relative voice path, or None."""
        entry = self.provenance().get(path)
        return entry if isinstance(entry, dict) else None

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

    def mark_skip(self, path: str, reason: str, spanish_root: Path) -> dict[str, Any]:
        """Record that a file has no spoken words; refuse it when Spanish audio exists."""
        if (spanish_root / path).is_file():
            raise SkipConflict(f"{path} has Spanish audio; remove it before marking it no speech")
        entry: dict[str, Any] = {
            "tool": SKIP_TOOL,
            "reason": (reason or "").strip() or DEFAULT_SKIP_REASON,
            "marked": now_stamp(),
        }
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

    def candidate_numbers(self, path: str) -> list[int]:
        """Return the candidate numbers present for a voice file, sorted."""
        directory = self.candidate_dir(path)
        if not directory.is_dir():
            return []
        numbers: list[int] = []
        for entry in directory.iterdir():
            if entry.suffix == ".json" and entry.stem.isdigit():
                numbers.append(int(entry.stem))
        return sorted(numbers)

    def next_candidate(self, path: str) -> int:
        """Return the next candidate number, never reusing one in the directory."""
        directory = self.candidate_dir(path)
        used = set(self.candidate_numbers(path))
        if directory.is_dir():
            for entry in directory.iterdir():
                stem = entry.name.split(".")[0]
                if stem.isdigit():
                    used.add(int(stem))
        return max(used) + 1 if used else 1

    def candidate_files(self, path: str, number: int) -> tuple[Path, Path, Path]:
        """Return the (raw mp3, normalized mp3, metadata) paths of a candidate."""
        directory = self.candidate_dir(path)
        return (
            directory / f"{number}.raw.mp3",
            directory / f"{number}.mp3",
            directory / f"{number}.json",
        )

    def candidates(self, path: str) -> list[dict[str, Any]]:
        """Return the metadata of every candidate for a voice file."""
        promoted = self.provenance_for(path) or {}
        found: list[dict[str, Any]] = []
        for number in self.candidate_numbers(path):
            _raw, normalized, meta_path = self.candidate_files(path, number)
            meta = read_json(meta_path, {})
            meta["candidate"] = number
            meta["exists"] = normalized.is_file()
            meta["promoted"] = promoted.get("candidate") == number
            found.append(meta)
        return found

    def write_candidate(self, path: str, number: int, raw: bytes, meta: dict[str, Any]) -> None:
        """Write a candidate's raw audio and metadata (the normalized mp3 is separate)."""
        raw_path, _normalized, meta_path = self.candidate_files(path, number)
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(raw)
        write_json(meta_path, meta)

    def delete_candidate(self, path: str, number: int) -> bool:
        """Remove a candidate's three files; report whether anything was removed."""
        removed = False
        for target in self.candidate_files(path, number):
            if target.is_file():
                target.unlink()
                removed = True
        directory = self.candidate_dir(path)
        if directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
        return removed

    def promote(self, path: str, number: int, spanish_root: Path) -> Path:
        """Copy a normalized candidate over the Spanish voice file and return it."""
        _raw, normalized, _meta = self.candidate_files(path, number)
        if not normalized.is_file():
            raise FileNotFoundError(normalized)
        destination = spanish_root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(normalized, destination)
        return destination
