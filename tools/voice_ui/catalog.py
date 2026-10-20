"""Join the English voice file tree to the dialogue and script transcriptions.

The catalog is the read-only backbone of the voice UI: every English mp3 under
`$MW_DATA/Sound/Vo` becomes one entry carrying the English line, the Spanish
line, the records it came from, and the group (voice bank or Misc family) it
belongs to.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
from typing import Any

PLUGINS: tuple[str, ...] = ("Morrowind", "Tribunal", "Bloodmoon")

RACE_NAMES: dict[str, str] = {
    "a": "Argonian",
    "b": "Breton",
    "d": "Dark Elf",
    "h": "High Elf",
    "i": "Imperial",
    "k": "Khajiit",
    "n": "Nord",
    "o": "Orc",
    "r": "Redguard",
    "w": "Wood Elf",
}

SEX_NAMES: dict[str, str] = {"f": "female", "m": "male"}

SPECIAL_BANKS: dict[str, str] = {
    "ord": "Ordinator",
    "v": "Vampire (grunts)",
    "ww": "Werewolf (noises)",
}

AUDIO_SUFFIXES: frozenset[str] = frozenset({".mp3", ".wav"})

_TRAILING_INDEX = re.compile(r"[ _-]*[0-9]+[a-z]?$", re.IGNORECASE)
_SAY_LINE = re.compile(
    r'\bsay\b\s*,?\s*"([^"]*)"\s*,?\s*(?:"([^"]*)")?',
    re.IGNORECASE,
)
_NUMERIC_PREFIX = re.compile(r"^[0-9]+_")


# --- path normalization ---------------------------------------------------


def normalize_voice_text(text: str) -> str:
    """Normalize synthesis-only spelling and punctuation for stale checks."""
    letters = re.sub(r"[^a-záéíóúüñ' ]", "", text.lower().replace("-", ""))
    collapsed = re.sub(r"(.)\1+", r"\1", letters)
    return " ".join(collapsed.split())


def normalize_sound_path(raw: str) -> str:
    """Return a sound_path in canonical form: forward slashes, no `vo/`, folded."""
    text = raw.replace("\\", "/").strip().strip("/")
    folded = text.casefold()
    if folded.startswith("vo/"):
        folded = folded[3:]
    while "//" in folded:
        folded = folded.replace("//", "/")
    return folded


def join_key(raw: str) -> str:
    """Return the extension-insensitive join key for a sound_path or file path."""
    normalized = normalize_sound_path(raw)
    stem, dot, suffix = normalized.rpartition(".")
    if dot and f".{suffix}" in AUDIO_SUFFIXES:
        return stem
    return normalized


# --- groups ---------------------------------------------------------------


def group_for(relative_path: str) -> tuple[str, str]:
    """Return the (key, label) of the group owning a relative English file path."""
    parts = relative_path.replace("\\", "/").split("/")
    head = parts[0].casefold()
    if len(parts) == 3 and head in RACE_NAMES and parts[1].casefold() in SEX_NAMES:
        sex = parts[1].casefold()
        return f"{head}/{sex}", f"{RACE_NAMES[head]}, {SEX_NAMES[sex]}"
    if len(parts) == 2 and head in SPECIAL_BANKS:
        return head, SPECIAL_BANKS[head]
    subdirs = parts[1:-1]
    stem = Path(parts[-1]).stem
    prefix = _TRAILING_INDEX.sub("", stem) or stem
    key = "/".join(["Misc", *(part.casefold() for part in subdirs), prefix.casefold()])
    label = "/".join(["Misc", *subdirs, prefix])
    return key, label


def group_kind(key: str) -> str:
    """Return "misc" for Misc group keys and "bank" for voice bank keys."""
    return "misc" if key.split("/")[0] == "Misc" else "bank"


# --- script Say lines -----------------------------------------------------


def parse_say_lines(text: str) -> list[tuple[str, str]]:
    """Return (sound path, spoken text) for every non-comment Say line."""
    found: list[tuple[str, str]] = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith(";"):
            continue
        match = _SAY_LINE.search(stripped)
        if match is None:
            continue
        found.append((match.group(1), match.group(2) or ""))
    return found


# --- records --------------------------------------------------------------


@dataclass
class Source:
    """One record (or one Say line) that names a voice file."""

    plugin: str
    kind: str
    id: str
    topic: str
    speaker_id: str
    key: str
    text: str

    def as_reference(self) -> dict[str, str]:
        """Return the JSON shape the API exposes for a source."""
        return {
            "plugin": self.plugin,
            "kind": self.kind,
            "id": self.id,
            "topic": self.topic,
            "speaker_id": self.speaker_id,
        }


def sources_from_records(records: Iterable[dict[str, Any]], plugin: str) -> list[Source]:
    """Extract voiced dialogue and Say lines from one plugin's record list."""
    found: list[Source] = []
    topic = ""
    for record in records:
        kind = record.get("type")
        if kind == "Dialogue":
            topic = str(record.get("id") or "")
        elif kind == "DialogueInfo":
            sound = str(record.get("sound_path") or "")
            if not sound:
                continue
            found.append(
                Source(
                    plugin=plugin,
                    kind="info",
                    id=str(record.get("id") or ""),
                    topic=topic,
                    speaker_id=str(record.get("speaker_id") or ""),
                    key=join_key(sound),
                    text=str(record.get("text") or ""),
                )
            )
        elif kind == "Script":
            script_id = str(record.get("id") or "")
            for sound, said in parse_say_lines(str(record.get("text") or "")):
                found.append(
                    Source(
                        plugin=plugin,
                        kind="script",
                        id=script_id,
                        topic=script_id,
                        speaker_id="",
                        key=join_key(sound),
                        text=said,
                    )
                )
    return found


def resolve_sources(per_plugin: Iterable[tuple[str, list[Source]]]) -> list[Source]:
    """Apply plugin override order: a later plugin's record id replaces an earlier one."""
    by_record: dict[tuple[str, str], list[Source]] = {}
    order: list[tuple[str, str]] = []
    for _plugin, sources in per_plugin:
        seen_here: set[tuple[str, str]] = set()
        for source in sources:
            record = (source.kind, source.id)
            if record not in by_record:
                order.append(record)
            if record not in seen_here:
                seen_here.add(record)
                by_record[record] = []
            by_record[record].append(source)
    return [source for record in order for source in by_record[record]]


def index_sources(sources: Iterable[Source]) -> dict[str, list[Source]]:
    """Group resolved sources by their join key."""
    index: dict[str, list[Source]] = {}
    for source in sources:
        index.setdefault(source.key, []).append(source)
    return index


def first_text(sources: Iterable[Source]) -> str | None:
    """Return the first non-empty text among sources, or None."""
    for source in sources:
        text = source.text.strip()
        if text:
            return text
    return None


# --- loading --------------------------------------------------------------


def english_json_paths(en_dir: Path) -> list[tuple[str, Path]]:
    """Return (plugin, json path) for the English plugin dumps that exist."""
    found: list[tuple[str, Path]] = []
    for plugin in PLUGINS:
        path = en_dir / f"{plugin}.json"
        if path.is_file():
            found.append((plugin, path))
    return found


def spanish_json_paths(src_root: Path) -> list[tuple[str, list[Path]]]:
    """Return (plugin, files) for the Spanish dialogue and script JSON per plugin."""
    found: list[tuple[str, list[Path]]] = []
    for plugin in PLUGINS:
        plugin_dir = src_root / f"Espanol - {plugin}"
        if not plugin_dir.is_dir():
            continue
        files: list[Path] = []
        for entry in sorted(plugin_dir.iterdir()):
            if entry.is_dir() and entry.name.endswith("_Dialogue"):
                files.extend(sorted(entry.glob("*.json")))
            elif entry.is_file() and entry.name.endswith("_Script.json"):
                files.append(entry)
        if files:
            found.append((plugin, files))
    return found


def topic_from_filename(name: str) -> str:
    """Return the topic name encoded in a src dialogue file name."""
    return _NUMERIC_PREFIX.sub("", Path(name).stem)


def load_english_sources(en_dir: Path) -> list[Source]:
    """Load the English plugin dumps one at a time and keep only the voiced lines."""
    per_plugin: list[tuple[str, list[Source]]] = []
    for plugin, path in english_json_paths(en_dir):
        with path.open(encoding="utf-8") as stream:
            records: list[dict[str, Any]] = json.load(stream)
        per_plugin.append((plugin, sources_from_records(records, plugin)))
        del records
    return resolve_sources(per_plugin)


def load_spanish_sources(src_root: Path) -> list[Source]:
    """Load the Spanish dialogue and script records that name a voice file."""
    per_plugin: list[tuple[str, list[Source]]] = []
    for plugin, files in spanish_json_paths(src_root):
        sources: list[Source] = []
        for path in files:
            with path.open(encoding="utf-8") as stream:
                records: list[dict[str, Any]] = json.load(stream)
            topic = topic_from_filename(path.name)
            for source in sources_from_records(records, plugin):
                if source.kind == "info":
                    source.topic = topic
                sources.append(source)
        per_plugin.append((plugin, sources))
    return resolve_sources(per_plugin)


def english_files(vo_root: Path) -> list[str]:
    """Return the relative posix paths of the English mp3 files, sorted."""
    if not vo_root.is_dir():
        raise NotADirectoryError(vo_root)
    found: list[str] = []
    for path in vo_root.rglob("*"):
        if path.is_file() and path.suffix.casefold() == ".mp3":
            found.append(path.relative_to(vo_root).as_posix())
    return sorted(found, key=str.casefold)


# --- the catalog ----------------------------------------------------------


@dataclass
class Catalog:
    """The built catalog: files in tree order plus the groups they belong to."""

    files: list[dict[str, Any]] = field(default_factory=list)
    groups: list[dict[str, str]] = field(default_factory=list)

    def as_json(self) -> dict[str, Any]:
        """Return the serializable form written to the cache file."""
        return {"files": self.files, "groups": self.groups}

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Catalog":
        """Rebuild a catalog from its cached JSON."""
        return cls(files=list(data.get("files", [])), groups=list(data.get("groups", [])))

    def by_path(self) -> dict[str, dict[str, Any]]:
        """Return the files indexed by their original-case relative path."""
        return {entry["path"]: entry for entry in self.files}


def build(vo_root: Path, en_dir: Path, src_root: Path) -> Catalog:
    """Build the catalog from the English tree and the two sets of records."""
    english = index_sources(load_english_sources(en_dir))
    spanish = index_sources(load_spanish_sources(src_root))
    files: list[dict[str, Any]] = []
    labels: dict[str, str] = {}
    for relative in english_files(vo_root):
        key = join_key(relative)
        group_key, group_label = group_for(relative)
        labels.setdefault(group_key, group_label)
        en_sources = english.get(key, [])
        files.append(
            {
                "path": relative,
                "key": key,
                "group": group_key,
                "english": first_text(en_sources),
                "spanish": first_text(spanish.get(key, [])),
                "sources": [source.as_reference() for source in en_sources],
            }
        )
    groups = [
        {"key": key, "label": labels[key], "kind": group_kind(key)}
        for key in sorted(labels, key=lambda item: (group_kind(item) == "misc", item.casefold()))
    ]
    return Catalog(files=files, groups=groups)


def input_paths(en_dir: Path, src_root: Path) -> Iterator[Path]:
    """Yield every JSON input whose mtime can invalidate the cached catalog."""
    for _plugin, path in english_json_paths(en_dir):
        yield path
    for _plugin, files in spanish_json_paths(src_root):
        yield from files


def is_stale(cache: Path, en_dir: Path, src_root: Path) -> bool:
    """Report whether the cached catalog is missing or older than any input."""
    if not cache.is_file():
        return True
    built = cache.stat().st_mtime
    return any(path.stat().st_mtime > built for path in input_paths(en_dir, src_root))


def load(cache: Path, vo_root: Path, en_dir: Path, src_root: Path, rebuild: bool = False) -> Catalog:
    """Return the catalog, rebuilding and caching it when asked or when stale."""
    if not rebuild and not is_stale(cache, en_dir, src_root):
        with cache.open(encoding="utf-8") as stream:
            return Catalog.from_json(json.load(stream))
    catalog = build(vo_root, en_dir, src_root)
    cache.parent.mkdir(parents=True, exist_ok=True)
    temporary = cache.with_name(cache.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(catalog.as_json(), stream, ensure_ascii=False)
    os.replace(temporary, cache)
    return catalog
