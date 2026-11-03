"""The local voice UI server: `python3 -m tools.voice.ui.server`."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import random
import subprocess
import sys
import threading
from typing import Any
import urllib.parse
import uuid

from tools.layout import Tree, tree
from tools.mods import source as mod_source
from tools.voice import clips, lines, pronounce, tones
from tools.voice.ui import audio, catalog, eleven, store
from tools.repo import ROOT

HOST: str = "127.0.0.1"
PORT: int = 8765
JOB_WORKERS: int = 3
MAX_SAMPLE_FILES: int = 25
MAX_SAMPLE_SECONDS: float = 600.0
# How many of the owner's latest review decisions the review view lists.
REVIEW_HISTORY: int = 10
# How many lines the sidebar's search lists; it says how many more matched.
FIND_LIMIT: int = 50
# How many of a group's most used directions the review card offers.
TAG_COMBOS: int = 5
# How many of a group's most used single tags the bank header lists.
TAG_COUNTS: int = 5

REPO_ROOT: Path = ROOT
# The Solid UI as Vite builds it (plan/261024-1212/D2), served under /static.
WEB_DIR: Path = Path(__file__).resolve().parent / "web" / "dist"
# A browser refuses a module script served with any but a JavaScript type, so
# the types are fixed here rather than read from the system's mimetypes.
WEB_TYPES: dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
}


class ApiError(Exception):
    """An error to report to the client as `{"error": ...}` with a status."""

    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def check_sample_limits(count: int, total_seconds: float) -> None:
    """Refuse a voice sample that ElevenLabs instant cloning would not accept."""
    if count <= 0:
        raise ApiError("select at least one English file for the voice sample")
    if count > MAX_SAMPLE_FILES:
        raise ApiError(
            f"a voice sample takes at most {MAX_SAMPLE_FILES} files, got {count}"
        )
    if total_seconds > MAX_SAMPLE_SECONDS:
        raise ApiError(
            "a voice sample takes at most "
            f"{int(MAX_SAMPLE_SECONDS // 60)} minutes, got {total_seconds:.1f} seconds"
        )


def refuse_split_twins(entry: dict[str, Any]) -> None:
    """Refuse one clip for female twins that say different things: the twin
    path serves every twin of the male file (catalog.twin_entry)."""
    texts = catalog.differing_texts(entry.get("twin_texts") or [])
    if texts:
        raise ApiError(
            f"the female twins on {entry['path']} say different things; make their texts "
            "agree before promoting one clip for them: " + " | ".join(texts),
            status=409,
        )


def voice_mismatch(has_spanish: bool, file_voice_id: str | None, group_voice_id: str | None) -> bool:
    """Report whether a promoted file was made with a voice the group no longer uses."""
    if not has_spanish:
        return False
    return (file_voice_id or "") != (group_voice_id or "")


def voice_stale(has_spanish: bool, current_text: str, generated_text: object) -> bool:
    """Report whether promoted audio was generated from older dialogue text."""
    if not has_spanish or not isinstance(generated_text, str):
        return False
    return catalog.normalize_voice_text(current_text) != catalog.normalize_voice_text(
        generated_text
    )


def complete(candidate: dict[str, Any]) -> bool:
    """Report whether a candidate is whole: its normalized audio is on disk
    and its metadata was written after it (`State.generate` writes the
    duration last), so a take a kill cut off does not count."""
    return bool(candidate.get("exists")) and candidate.get("duration") is not None


def unheard(candidates: list[dict[str, Any]], made: dict[str, Any],
            has_spanish: bool) -> list[dict[str, Any]]:
    """The candidates of a line that wait for the owner's ear (TOOL-0528).

    A line with a no-speech mark has none. A line with no clip waits on each
    whole candidate. A line with a clip waits only on the candidates made
    after the owner last decided on it, by its promote or review stamp: a
    take the owner passed over is older than that decision."""
    if made.get("tool") == store.SKIP_TOOL:
        return []
    since = ""
    if has_spanish:
        since = max(str(made.get("promoted") or ""), str(made.get(store.REVIEWED) or ""))
    return [candidate for candidate in candidates
            if complete(candidate) and not candidate.get("promoted")
            and str(candidate.get("created") or "") > since]


def suspects(candidates: list[dict[str, Any]]) -> list[str]:
    """The failed free checks of some candidates, each once, in order
    (`tools/voice/baseline.py#suspicions` stores them on the candidate)."""
    found: list[str] = []
    for candidate in candidates:
        listed = candidate.get("suspect")
        for item in listed if isinstance(listed, list) else []:
            if str(item) not in found:
                found.append(str(item))
    return found


class Job:
    """A background generate-missing run."""

    def __init__(self, job_id: str, paths: list[str]) -> None:
        self.id = job_id
        self.paths = paths
        self.total = len(paths)
        self.done = 0
        self.failed: list[dict[str, str]] = []
        self.running = True
        self.cancelled = threading.Event()
        self.lock = threading.Lock()

    def snapshot(self) -> dict[str, Any]:
        """Return the JSON status of the job."""
        with self.lock:
            return {
                "done": self.done,
                "total": self.total,
                "failed": list(self.failed),
                "running": self.running,
                "cancelled": self.cancelled.is_set(),
            }


class Coalesced:
    """Runs a function on a thread of its own when asked. Asks that come
    while it runs add one more run, not one each: a burst of clicks
    redraws the progress bar twice at most."""

    def __init__(self, fn: Callable[[], None]) -> None:
        self._fn = fn
        self._wanted = threading.Event()
        threading.Thread(target=self._loop, daemon=True).start()

    def request(self) -> None:
        self._wanted.set()

    def _loop(self) -> None:
        while True:
            self._wanted.wait()
            self._wanted.clear()
            self._fn()


def find_lines(files: list[dict[str, Any]], query: str, limit: int) -> dict[str, Any]:
    """The lines of every group whose path or text holds the query, matched
    as the bank's own filter matches (web/src/bank.js#refilter), so a hit
    opens its bank with the same query showing it."""
    q = query.strip().casefold()
    if not q:
        return {"matches": [], "total": 0}
    matches: list[dict[str, Any]] = []
    total = 0
    for entry in files:
        text = f"{entry['path']} {entry['english'] or ''} {entry['spanish'] or ''}"
        if q not in text.casefold():
            continue
        total += 1
        if len(matches) < limit:
            matches.append({"path": entry["path"], "group": entry["group"],
                            "english": entry["english"], "spanish": entry["spanish"]})
    return {"matches": matches, "total": total}


def promoted_directions(files: list[dict[str, Any]], provenance: dict[str, Any],
                        group: str) -> Iterator[str]:
    """The direction each of the group's clips in use was made with, in its
    plain form (tools/voice/tones.py#plain_direction); a clip with none is
    left out."""
    for entry in files:
        if entry["group"] != group:
            continue
        made = provenance.get(entry["path"])
        if not isinstance(made, dict) or "candidate" not in made:
            continue
        direction = tones.plain_direction(str(made.get("direction") or ""))
        if direction:
            yield direction


def tag_combos(files: list[dict[str, Any]], provenance: dict[str, Any], group: str,
               limit: int) -> list[dict[str, Any]]:
    """The directions the group's clips in use were made with, most used
    first, so the owner can reuse one that worked for this voice. A combo is
    its set of tags: the same tags in another order count together and show
    in their most used order."""
    counts: dict[frozenset[str], Counter[str]] = {}
    for direction in promoted_directions(files, provenance, group):
        key = frozenset(direction.casefold().split(","))
        counts.setdefault(key, Counter())[direction] += 1
    combos = [{"direction": spelled.most_common(1)[0][0], "count": sum(spelled.values())}
              for spelled in counts.values()]
    combos.sort(key=lambda combo: (-combo["count"], combo["direction"]))
    return combos[:limit]


def tag_counts(files: list[dict[str, Any]], provenance: dict[str, Any], group: str,
               limit: int) -> list[dict[str, Any]]:
    """The single tags the group's clips in use were made with, most used
    first, for the bank header. A clip counts each tag once, whatever its
    case; a tag shows in its most used spelling."""
    counts: dict[str, Counter[str]] = {}
    for direction in promoted_directions(files, provenance, group):
        once = {tag.casefold(): tag for tag in direction.split(",")}
        for key, tag in once.items():
            counts.setdefault(key, Counter())[tag] += 1
    tags = [{"tag": spelled.most_common(1)[0][0], "count": sum(spelled.values())}
            for spelled in counts.values()]
    tags.sort(key=lambda tag: (-tag["count"], tag["tag"]))
    return tags[:limit]


def duration_sources(entries: list[dict[str, Any]], spanish: set[str], vo_root: Path,
                     spanish_root: Path) -> list[tuple[str, Path]]:
    """Every clip whose length a bank of these entries shows, keyed as
    State.file_json reads it, so one parallel pass measures them all."""
    sources: list[tuple[str, Path]] = []
    for entry in entries:
        sources.append((entry["key"], vo_root / catalog.english_path(entry)))
        if entry["path"].casefold() in spanish:
            sources.append((f"es:{entry['key']}", spanish_root / entry["path"]))
    return sources


def mod_dumps(layout: Tree) -> list[tuple[str, Path]]:
    """Each mod layer's dump of its pinned English source, for the catalog's
    `mod_english`. A layer whose source is not fetched is left out with a
    warning: the voice UI still serves core, and the mod's own build is
    what insists on its source."""
    found: list[tuple[str, Path]] = []
    for layer in layout.mods():
        try:
            pin, path = mod_source.located(layout, layer.id)
            mod_source.dumped(layout, layer.id, path, pin.sha256)
        except mod_source.SourceError as error:
            print(f"voice-ui: no mod English for {layer.id}: {error}", file=sys.stderr)
            continue
        found.append((layer.id, mod_source.dump_path(layout, layer.id, pin.sha256)))
    return found


class State:
    """Everything the request handlers share."""

    # Whether the layer is a mod layer (set in __init__).
    mod: bool = False

    def __init__(self, repo_root: Path, mw_data: Path, layer: str | None = None) -> None:
        layout = tree()
        self.layer = layout.layer(layer).id
        work = layout.tmp(self.layer)
        self.repo_root = repo_root
        self.mw_data = mw_data
        self.vo_root = mw_data / "Sound" / "Vo"
        self.spanish_root = layout.place(self.layer, "audio")
        self.dumps = [(m, layout.english(m)) for m in layout.masters(self.layer)]
        self.plugins = [(plugin.master, directory) for plugin, directory in
                        zip(layout.layer(self.layer).plugins, layout.plugin_dirs(self.layer))]
        self.plugin_dirs = [directory for _master, directory in self.plugins]
        self.mods = mod_dumps(layout)
        # A mod layer voices only the paths it owns, from its built records,
        # with the mod's own English after the masters' (plan/261103-1304/D4).
        self.mod = layout.layer(self.layer).mod is not None
        if self.mod:
            self.dumps += [(name, path) for name, path in self.mods if name == self.layer]
        self.layout = layout
        self.cache_path = work / "voice-catalog.json"
        ancestors = layout.ancestry(self.layer)[:-1]
        self.store = store.Store(
            work, layout.place(self.layer, "voices"),
            layout.place(self.layer, "voice-provenance"),
            [layout.place(each.id, "voices") for each in ancestors])
        self.tones_path = layout.place(self.layer, "voice-tones")
        self.pronunciations = pronounce.Table(
            layout.place(self.layer, "voice-pronunciations"),
            [layout.place(each.id, "voice-pronunciations") for each in ancestors])
        self.client = eleven.ElevenClient(eleven.api_key(repo_root))
        self.audio_cache = audio.AudioCache(work / "voice-audio-cache.json")
        self.jobs: dict[str, Job] = {}
        self._catalog: catalog.Catalog | None = None
        self._by_path: dict[str, dict[str, Any]] = {}
        self._by_folded: dict[str, str] = {}
        self._catalog_lock = threading.Lock()
        self.progress_worker: Coalesced | None = None

    def voiced_lines(self) -> list[clips.Line]:
        """The layer's voiced lines, read afresh (tools/voice/clips.py#voiced_lines)."""
        if self.mod:
            return clips.voiced_lines(lines.record_files(self.layout, self.layer))
        return clips.voiced_lines(lines.plugin_files(self.plugin_dirs))

    # --- catalog ----------------------------------------------------------

    def catalog(self, rebuild: bool = False) -> catalog.Catalog:
        """Return the catalog, building it on first use or when asked."""
        with self._catalog_lock:
            if self._catalog is None or rebuild:
                built = catalog.load(
                    self.cache_path, self.vo_root, self.dumps, self.plugins, rebuild=rebuild,
                    mods=self.mods,
                    mod_lines=(lambda: lines.mod_sources(self.layout, self.layer))
                    if self.mod else None,
                    extra=[lines.fresh(self.layout, self.layer)] if self.mod else (),
                )
                self._catalog = built
                self._by_path = built.by_path()
                self._by_folded = {path.casefold(): path for path in self._by_path}
            return self._catalog

    def entry(self, path: str) -> dict[str, Any]:
        """Return the catalog entry for a path, rejecting anything unknown."""
        self.catalog()
        resolved = self._by_folded.get(path.replace("\\", "/").casefold())
        if resolved is None:
            raise ApiError(f"unknown voice path: {path}", status=404)
        return self._by_path[resolved]

    def catalog_built(self) -> str | None:
        """Return when the catalog cache was written, or None."""
        if not self.cache_path.is_file():
            return None
        stamp = datetime.fromtimestamp(self.cache_path.stat().st_mtime, tz=timezone.utc)
        return stamp.strftime("%Y-%m-%dT%H:%M:%SZ")

    # --- derived state ----------------------------------------------------

    def spanish_paths(self) -> set[str]:
        """Return the casefolded relative paths that already have Spanish audio."""
        root = str(self.spanish_root)
        found: set[str] = set()
        for directory, listing in self.store.dirs.walk(root):
            relative = Path(os.path.relpath(directory, root)).as_posix()
            prefix = "" if relative == "." else relative + "/"
            found.update((prefix + name).casefold() for name in listing.files
                         if name.casefold().endswith(".mp3"))
        return found

    def candidate_paths(self) -> set[str]:
        """Return the casefolded relative paths that have at least one candidate."""
        root = str(self.store.candidate_root)
        found: set[str] = set()
        for directory, listing in self.store.dirs.walk(root):
            if directory != root and store.candidate_ids_in(listing):
                relative = Path(os.path.relpath(directory, root)).as_posix()
                found.add(f"{relative}.mp3".casefold())
        return found

    def file_json(
        self,
        entry: dict[str, Any],
        spanish: set[str] | None = None,
        with_duration: bool = True,
        voices: dict[str, dict[str, Any]] | None = None,
        overrides: dict[str, tones.Override] | None = None,
    ) -> dict[str, Any]:
        """Return the API shape of one file entry."""
        path = entry["path"]
        folded = path.casefold()
        has_spanish = folded in (spanish if spanish is not None else self.spanish_paths())
        skip_reason = self.store.skip_reason(path)
        config = (voices if voices is not None else self.store.voices()).get(entry["group"]) or {}
        tone = tones.resolve(path, config,
                             overrides if overrides is not None else self.tone_overrides())
        made = self.store.provenance_for(path) or {}
        candidates = self.store.candidates(path)
        waiting = {str(candidate["candidate"])
                   for candidate in unheard(candidates, made, has_spanish)}
        for candidate in candidates:
            candidate["unheard"] = str(candidate["candidate"]) in waiting
        made_voice_id = made.get("voice_id") or None
        made_voice_name = made.get("voice_name") or None
        generated_text = made.get("text")
        source_text = made.get("source_text", generated_text)
        duration_en: float | None = None
        duration_es: float | None = None
        if with_duration:
            duration_en = self.audio_cache.duration(
                entry["key"], self.vo_root / catalog.english_path(entry))
            if has_spanish:
                duration_es = self.audio_cache.duration(
                    f"es:{entry['key']}", self.spanish_root / path
                )
        return {
            "path": path,
            "key": entry["key"],
            "group": entry["group"],
            "english": entry["english"],
            # Other words a mod gives this recording, which may be what the
            # actor says (tools/voice/ui/catalog.py#mod_english).
            "mod_english": entry.get("mod_english") or [],
            "spanish": entry["spanish"],
            "sources": entry["sources"],
            "twin_of": entry.get("twin_of"),
            "twin_texts": entry.get("twin_texts"),
            "duration_en": duration_en,
            "duration_es": duration_es,
            "has_spanish": has_spanish,
            "skipped": skip_reason is not None,
            "skip_reason": skip_reason,
            # A mark's review (store.REVIEW_AUTO until the owner hears a
            # tool's mark); a clip is always the owner's pick.
            "review": (made.get("review")
                       if has_spanish or skip_reason is not None else None),
            # When its clip or mark last changed, for the bank's latest-first order.
            "updated": (store.updated_stamp(made)
                        if has_spanish or skip_reason is not None else "") or None,
            # Unvoiced and unmarked, and its Spanish reads as its English: the
            # owner hears it and marks it a grunt, or it is voiced (D4).
            "grunt_candidate": (not has_spanish and skip_reason is None
                                and catalog.grunt_candidate(entry)),
            "voice_id": made_voice_id,
            "voice_name": made_voice_name,
            "voice_stale": voice_stale(has_spanish, entry["spanish"] or "", source_text),
            "generated_text": generated_text if isinstance(generated_text, str) else None,
            "voice_mismatch": voice_mismatch(
                has_spanish, made_voice_id, tone.voice.get("voice_id") or None
            ),
            # Each candidate carries `unheard` (the module's `unheard`).
            "candidates": candidates,
            "tone": tone.name,
            "tone_voice_id": tone.voice.get("voice_id") or None,
            "tone_source": tone.source,
            "rule_tone": tones.prefix_tone(path),
            "direction": tone.direction,
            # The audio tags the owner keeps for this bank's voice, to nudge a retake.
            "voice_tags": list(config.get("tags") or []),
        }

    # --- tones --------------------------------------------------------------

    def tone_overrides(self) -> dict[str, tones.Override]:
        """Return the layer's per-line tone and direction overrides."""
        try:
            return tones.read_overrides(self.tones_path)
        except ValueError as error:
            raise ApiError(str(error), status=500) from error

    def line_tone(self, entry: dict[str, Any]) -> tones.Tone:
        """Return the tone a catalog entry is generated with (plan/261023-0940/I4)."""
        config = self.store.voice_for(entry["group"]) or {}
        return tones.resolve(entry["path"], config, self.tone_overrides())

    def set_tone(self, path: str, tone: str) -> dict[str, Any]:
        """Override a line's tone; an empty tone goes back to the prefix rule."""
        entry = self.entry(path)
        try:
            tones.set_override(self.tones_path, entry["path"], tone=tone)
        except ValueError as error:
            raise ApiError(str(error)) from error
        return self.file_json(entry)

    # --- generation -------------------------------------------------------

    def generate(
        self, path: str, text: str | None = None, direction: str | None = None
    ) -> dict[str, Any]:
        """Synthesize one candidate for a voice file and normalize it.

        The line's tone (tools/voice/tones.py) picks the voice, model and
        settings. `direction` is the line's own direction (audio tags sent
        ahead of it): None keeps the saved one and "" clears it; a line with
        none is sent with no tags (TOOL-0527). A changed one is saved as the
        line's override, so a retake and the next batch agree
        (plan/261023-0940/D3). The metadata keeps the direction apart from
        `text`, so staleness still compares the words alone.

        The words sent are respelled by the layer's pronunciation table
        (tools/voice/pronounce.py); `text` keeps the words and `sent` the
        respelled ones (plan/261029-0945/I1).
        """
        entry = self.entry(path)
        real_path = entry["path"]
        if self.store.voice_for(entry["group"]) is None:
            raise ApiError(f"no voice configured for group {entry['group']}", status=400)
        tone = self.line_tone(entry)
        config = tone.voice
        if not config.get("voice_id"):
            raise ApiError(f"no voice for tone {tone.name} of group {entry['group']}",
                           status=400)
        spoken = (text if text is not None else entry["spanish"]) or ""
        spoken = spoken.strip()
        if not spoken:
            raise ApiError(f"no Spanish text for {real_path}", status=400)
        settings: dict[str, Any] = {**store.DEFAULT_SETTINGS, **dict(config.get("settings") or {})}
        model_id = str(config.get("model_id") or eleven.DEFAULT_MODEL)
        direction = tone.direction if direction is None else tones.plain_direction(direction)
        respelled = self.pronunciations.respell(spoken)
        try:
            sent = eleven.directed_text(direction, respelled, model_id)
        except ValueError as error:
            raise ApiError(str(error), status=400) from error
        if direction != tone.direction:
            tones.set_override(self.tones_path, real_path, direction=direction)
        seed = random.randint(0, 2**31 - 1)
        language = eleven.language_code(model_id)
        payload = self.client.text_to_speech(
            str(config["voice_id"]), sent, model_id, settings, seed, language
        )
        candidate_id = store.uuid7()
        meta: dict[str, Any] = {
            "tool": "elevenlabs",
            "voice_id": config.get("voice_id", ""),
            "voice_name": config.get("voice_name", ""),
            "model_id": model_id,
            "settings": eleven.applied_settings(settings, model_id),
            "tone": tone.name,
            "text": spoken,
            "sent": respelled,
            "source_text": entry["spanish"] or "",
            "seed": seed,
            "created": store.now_stamp(),
            "candidate": candidate_id,
        }
        if direction:
            meta["direction"] = direction
        if language:
            meta["language_code"] = language
        self.store.write_candidate(real_path, candidate_id, payload, meta)
        raw_path, normalized, meta_path = self.store.candidate_files(real_path, candidate_id)
        target = self.audio_cache.loudness(
            entry["key"], self.vo_root / catalog.english_path(entry))
        audio.normalize(raw_path, normalized, target)
        self.audio_cache.save()
        meta["loudness_target"] = target
        meta["duration"] = audio.probe_duration(normalized)
        store.write_json(meta_path, meta)
        result = dict(meta)
        result["exists"] = normalized.is_file()
        result["promoted"] = False
        result["path"] = real_path
        return result

    # --- voice cloning ----------------------------------------------------

    def build_sample(self, group_key: str, paths: list[str]) -> dict[str, Any]:
        """Concatenate the chosen English files into one voice-cloning sample."""
        entries = [self.entry(path) for path in paths]
        total = 0.0
        for entry in entries:
            measured = self.audio_cache.duration(
                entry["key"], self.vo_root / catalog.english_path(entry))
            total += measured or 0.0
        self.audio_cache.save()
        check_sample_limits(len(entries), total)
        sources = [self.vo_root / catalog.english_path(entry) for entry in entries]
        for source in sources:
            if not source.is_file():
                raise ApiError(f"missing English audio: {source.name}", status=404)
        sample_id = store.uuid7()
        real_paths = [catalog.english_path(entry) for entry in entries]
        meta: dict[str, Any] = {
            "sample": sample_id,
            "group": group_key,
            "paths": real_paths,
            "created": store.now_stamp(),
        }
        destination = self.store.write_sample(group_key, sample_id, meta)
        try:
            audio.concat_with_gaps(sources, destination, audio.GAP_SECONDS)
        except (RuntimeError, ValueError) as error:
            self.store.delete_sample(group_key, sample_id)
            raise ApiError(str(error), status=500) from error
        duration = audio.probe_duration(destination)
        meta["duration"] = duration
        self.store.write_sample(group_key, sample_id, meta)
        return {"sample": sample_id, "duration": duration, "paths": real_paths}

    def create_voice(
        self,
        group_key: str,
        sample_id: str,
        name: str,
        description: str = "",
        remove_background_noise: bool = False,
    ) -> dict[str, Any]:
        """Clone an ElevenLabs voice from a sample and assign it to the group."""
        name = (name or "").strip()
        if not name:
            raise ApiError("the new voice needs a name")
        try:
            self.store.own_voices()  # before the clone spends a voice slot
        except ValueError as error:
            raise ApiError(str(error)) from error
        mp3, meta_path = self.store.sample_files(group_key, sample_id)
        if not mp3.is_file():
            raise ApiError(f"sample {sample_id} has no audio", status=404)
        meta = store.read_json(meta_path, {})
        created = self.client.add_voice(
            name=name,
            sample_name=f"{group_key.replace('/', '_')}-{sample_id}.mp3",
            sample=mp3.read_bytes(),
            description=description or "",
            labels={"project": "tes3-es", "group": group_key},
            remove_background_noise=remove_background_noise,
        )
        voices = self.client.voices(refresh=True)
        entry: dict[str, Any] | None = None
        for voice in voices:
            if voice.get("voice_id") == created["voice_id"]:
                entry = voice
        previous = self.store.voice_for(group_key) or {}
        config: dict[str, Any] = {
            "voice_id": created["voice_id"],
            "voice_name": name,
            "model_id": previous.get("model_id") or eleven.DEFAULT_MODEL,
            "settings": {**store.DEFAULT_SETTINGS, **dict(previous.get("settings") or {})},
            "cloned_from": {
                "sample": sample_id,
                "paths": list(meta.get("paths") or []),
                "created": store.now_stamp(),
            },
        }
        if previous.get("note"):
            config["note"] = str(previous["note"])
        saved = self.store.set_voice(group_key, config)
        return {
            "group": saved,
            "voice": entry,
            "voice_id": created["voice_id"],
            "requires_verification": created["requires_verification"],
        }

    def start_job(self, group_key: str, only_without_spanish: bool) -> str:
        """Queue a background generate-missing run for a group."""
        spanish = self.spanish_paths()
        skipped = {path.casefold() for path in self.store.skipped_paths()}
        paths: list[str] = []
        for entry in self.catalog().files:
            if entry["group"] != group_key:
                continue
            if not (entry["spanish"] or "").strip():
                continue
            if entry["path"].casefold() in skipped:
                continue
            if only_without_spanish and entry["path"].casefold() in spanish:
                continue
            paths.append(entry["path"])
        job = Job(uuid.uuid4().hex[:12], paths)
        self.jobs[job.id] = job
        threading.Thread(target=self._run_job, args=(job,), daemon=True).start()
        return job.id

    def _run_job(self, job: Job) -> None:
        """Generate a job's candidates, three requests at a time."""

        def one(path: str) -> None:
            if job.cancelled.is_set():
                return
            try:
                self.generate(path)
            except Exception as error:  # report, never kill the job
                with job.lock:
                    job.failed.append({"path": path, "error": str(error)})
            finally:
                with job.lock:
                    job.done += 1

        try:
            with ThreadPoolExecutor(max_workers=JOB_WORKERS) as pool:
                list(pool.map(one, job.paths))
        finally:
            with job.lock:
                job.running = False

    def promote(self, path: str, candidate_id: str) -> dict[str, Any]:
        """Publish a candidate as the Spanish voice file and record its
        provenance. Only the owner promotes, by ear, so the clip is
        `approved` and stamped reviewed (TOOL-0528); the candidate's checks
        and suspects come along with the rest of its metadata."""
        entry = self.entry(path)
        real_path = entry["path"]
        _raw, normalized, meta_path = self.store.candidate_files(real_path, candidate_id)
        if not normalized.is_file():
            raise ApiError(f"candidate {candidate_id} of {real_path} has no audio", status=404)
        meta = store.read_json(meta_path, {})
        twin_of = entry.get("twin_of")
        if twin_of:
            refuse_split_twins(entry)
        self.store.promote(real_path, candidate_id, self.spanish_root)
        record = {key: value for key, value in meta.items() if key != "created"}
        record.setdefault("source_text", entry["spanish"] or "")
        record["candidate"] = candidate_id
        record["promoted"] = store.now_stamp()
        record["review"] = store.REVIEW_APPROVED
        record[store.REVIEWED] = record["promoted"]
        self.store.set_provenance(real_path, record)
        self.audio_cache.put(f"es:{entry['key']}", duration=meta.get("duration") or 0.0)
        if twin_of and not self.mod:
            # The twins now have a clip of their own: move them onto it
            # (DEC-0399(3)). A mod layer's build moves its own
            # (tools/mods/generate.py#Generator.split).
            clips.move_twins(self.voiced_lines(), twin_of, own=True)
        self.run_voice_progress()
        return self.file_json(entry)

    def accept_current_text(self, path: str) -> dict[str, Any]:
        """Acknowledge that existing audio still represents the current line."""
        entry = self.entry(path)
        real_path = entry["path"]
        if not (self.spanish_root / real_path).is_file():
            raise ApiError(f"no Spanish audio to keep for {real_path}", status=409)
        made = self.store.provenance_for(real_path)
        if made is None or not isinstance(made.get("text"), str):
            raise ApiError(f"no generated-text provenance for {real_path}", status=409)
        made["source_text"] = entry["spanish"] or ""
        self.store.set_provenance(real_path, made)
        return self.file_json(entry)

    # --- review (TOOL-0528, plan/261023-0940/D6, D12) ----------------------

    def review_queue(self) -> list[dict[str, Any]]:
        """The lines that wait for the owner, derived on every call: each
        line with an unheard candidate (the module's `unheard`), each stale
        clip, and each tool's no-speech mark whose review says `auto`.
        Suspects first, then by bank, tone and path. A voice mismatch is a
        flag in the group view, not a reason to queue."""
        spanish = self.spanish_paths()
        with_candidates = self.candidate_paths()
        provenance = self.store.provenance()
        voices = self.store.voices()
        overrides = self.tone_overrides()
        queue: list[dict[str, Any]] = []
        for entry in self.catalog().files:
            path = entry["path"]
            folded = path.casefold()
            made = provenance.get(path)
            made = made if isinstance(made, dict) else {}
            if made.get("tool") == store.SKIP_TOOL:
                if made.get("review") == store.REVIEW_AUTO:
                    tone = tones.resolve(path, voices.get(entry["group"]) or {}, overrides)
                    queue.append({
                        "path": path,
                        "group": entry["group"],
                        "kind": "mark",
                        "tone": tone.name,
                        "reason": made.get("reason"),
                        "has_spanish": False,
                        "stale": False,
                        "unheard": 0,
                        "suspect": [],
                    })
                continue
            has_spanish = folded in spanish
            stale = voice_stale(has_spanish, entry["spanish"] or "",
                                made.get("source_text", made.get("text")))
            waiting = (unheard(self.store.candidates(path), made, has_spanish)
                       if folded in with_candidates else [])
            if not stale and not waiting:
                continue
            tone = tones.resolve(path, voices.get(entry["group"]) or {}, overrides)
            queue.append({
                "path": path,
                "group": entry["group"],
                "kind": "clip",
                "tone": tone.name,
                "has_spanish": has_spanish,
                "stale": stale,
                "unheard": len(waiting),
                "suspect": suspects(waiting),
            })
        queue.sort(key=lambda item: (not item["suspect"], item["group"],
                                     tones.TONES.index(item["tone"]), item["path"]))
        return queue

    def keep(self, path: str) -> dict[str, Any]:
        """Keep what a line has. For a tool's no-speech mark, record that the
        owner keeps the mark. For a clip, record that the owner keeps it over
        the takes made since (they no longer queue it), and a stale clip
        takes the line's current text as its source, as keeping the text
        does. Nothing new is published."""
        entry = self.entry(path)
        real_path = entry["path"]
        mark = self.store.provenance_for(real_path)
        if mark is not None and mark.get("tool") == store.SKIP_TOOL:
            if mark.get("review") != store.REVIEW_AUTO:
                raise ApiError(f"{real_path}'s no-speech mark is already the owner's",
                               status=409)
            mark["review"] = store.REVIEW_APPROVED
            mark[store.REVIEWED] = store.now_stamp()
            self.store.set_provenance(real_path, mark)
            self.run_voice_progress()
            return self.file_json(entry)
        if not (self.spanish_root / real_path).is_file():
            raise ApiError(f"no Spanish audio to keep for {real_path}; use a take", status=409)
        made = self.store.provenance_for(real_path)
        if made is None or made.get("tool") not in store.CLIP_TOOLS:
            raise ApiError(f"no clip provenance for {real_path}", status=409)
        made["review"] = store.REVIEW_APPROVED
        made[store.REVIEWED] = store.now_stamp()
        if voice_stale(True, entry["spanish"] or "", made.get("source_text", made.get("text"))):
            made["source_text"] = entry["spanish"] or ""
        self.store.set_provenance(real_path, made)
        self.run_voice_progress()
        return self.file_json(entry)

    def review_history(self, limit: int = REVIEW_HISTORY) -> list[dict[str, Any]]:
        """The owner's latest review decisions, newest first: each clip or mark
        whose provenance carries a review stamp, in the queue's item shape."""
        self.catalog()
        provenance = self.store.provenance()
        voices = self.store.voices()
        overrides = self.tone_overrides()
        stamped = sorted(((str(made.get(store.REVIEWED)), path)
                          for path, made in provenance.items()
                          if isinstance(made, dict) and made.get(store.REVIEWED)),
                         reverse=True)
        history: list[dict[str, Any]] = []
        for reviewed, path in stamped:
            entry = self._by_path.get(path)
            if entry is None:
                continue
            made = provenance[path]
            mark = made.get("tool") == store.SKIP_TOOL
            tone = tones.resolve(path, voices.get(entry["group"]) or {}, overrides)
            history.append({
                "path": path,
                "group": entry["group"],
                "kind": "mark" if mark else "clip",
                "tone": tone.name,
                "reviewed": reviewed,
                "reason": made.get("reason") if mark else None,
                # the tags the clip was made with, as the card's direction box reads them
                "direction": (None if mark
                              else tones.plain_direction(str(made.get("direction") or ""))),
                "english": entry["english"],
                "spanish": entry["spanish"],
            })
            if len(history) == limit:
                break
        return history

    def reopen(self, path: str) -> dict[str, Any]:
        """Send a no-speech mark the owner decided on back to the queue: its
        review returns to `auto` and its review stamp goes. A clip is never
        unheard (TOOL-0528): the review page reopens one on its card alone,
        where a retake, an older take, keep or no speech decides it again."""
        entry = self.entry(path)
        real_path = entry["path"]
        made = self.store.provenance_for(real_path)
        if made is None or not made.get(store.REVIEWED):
            raise ApiError(f"{real_path} has no review decision to reopen", status=409)
        if made.get("tool") != store.SKIP_TOOL:
            raise ApiError(f"{real_path} is a clip; reopen it on the review card", status=409)
        made["review"] = store.REVIEW_AUTO
        del made[store.REVIEWED]
        self.store.set_provenance(real_path, made)
        self.run_voice_progress()
        return self.file_json(entry)

    def voice_mark(self, path: str) -> dict[str, Any]:
        """Turn down a tool's no-speech mark: drop it and make one candidate
        of the line. The line stays in the queue for the owner to use a
        take, and with a candidate (later a clip) no fill marks it again."""
        entry = self.entry(path)
        real_path = entry["path"]
        mark = self.store.provenance_for(real_path)
        if (mark is None or mark.get("tool") != store.SKIP_TOOL
                or mark.get("review") != store.REVIEW_AUTO):
            raise ApiError(f"{real_path} has no no-speech mark awaiting review", status=409)
        self.store.unmark_skip(real_path)
        try:
            self.generate(real_path)
        except (ApiError, eleven.ElevenError, RuntimeError, OSError):
            self.store.set_provenance(real_path, mark)
            raise
        self.run_voice_progress()
        return self.file_json(entry)

    def clip_to_no_speech(self, path: str, reason: str | None) -> dict[str, Any]:
        """Replace a clip with a no-speech mark: the line keeps its English audio."""
        entry = self.entry(path)
        clips.drop(entry["path"], self.voiced_lines(), self.spanish_root,
                   self.store, self.audio_cache)
        self.audio_cache.save()
        self.mark_skip(entry["path"], reason)
        mark = self.store.provenance_for(entry["path"]) or {}
        mark[store.REVIEWED] = mark.get("marked") or store.now_stamp()
        self.store.set_provenance(entry["path"], mark)
        return self.file_json(entry)

    def remove_spanish(self, path: str) -> dict[str, Any]:
        """Delete a Spanish voice file and forget how it was made."""
        entry = self.entry(path)
        clips.drop(entry["path"], self.voiced_lines(), self.spanish_root,
                   self.store, self.audio_cache)
        self.audio_cache.save()
        self.run_voice_progress()
        return self.file_json(entry)

    def mark_skip(self, path: str, reason: str | None) -> dict[str, Any]:
        """Mark a file as having no spoken words, so it needs no Spanish override."""
        entry = self.entry(path)
        try:
            self.store.mark_skip(
                entry["path"], reason or store.DEFAULT_SKIP_REASON, self.spanish_root
            )
        except store.SkipConflict as error:
            raise ApiError(str(error), status=409) from error
        self.run_voice_progress()
        return self.file_json(entry)

    def unmark_skip(self, path: str) -> dict[str, Any]:
        """Drop a file's no-speech mark."""
        entry = self.entry(path)
        if not self.store.unmark_skip(entry["path"]):
            raise ApiError(f"{entry['path']} is not marked as no speech", status=404)
        self.run_voice_progress()
        return self.file_json(entry)

    def skip_group(self, group_key: str, reason: str | None, grunts: bool = False) -> int:
        """Mark every textless file of a group that has no Spanish audio, or
        with `grunts` every grunt candidate (the owner's one click for a
        bank, plan/261023-0940/D4); return the count."""
        spanish = self.spanish_paths()
        marked = 0
        for entry in self.catalog().files:
            if entry["group"] != group_key:
                continue
            if grunts:
                if not catalog.grunt_candidate(entry):
                    continue
            elif (entry["english"] or "").strip() or (entry["spanish"] or "").strip():
                continue
            path = entry["path"]
            if path.casefold() in spanish or self.store.is_skipped(path):
                continue
            default = store.GRUNT_SKIP_REASON if grunts else store.DEFAULT_SKIP_REASON
            self.store.mark_skip(path, reason or default, self.spanish_root)
            marked += 1
        if marked:
            self.run_voice_progress()
        return marked

    def warm_all_durations(self) -> None:
        """Measure every clip the cache lacks, a group at a time so each
        group's lengths are saved as soon as they are in. Run at startup in
        the background, so opening a bank never waits on ffprobe."""
        built = self.catalog()
        spanish = self.spanish_paths()
        by_group: dict[str, list[dict[str, Any]]] = {}
        for entry in built.files:
            by_group.setdefault(entry["group"], []).append(entry)
        for entries in by_group.values():
            self.audio_cache.warm_durations(
                duration_sources(entries, spanish, self.vo_root, self.spanish_root))

    def run_voice_progress(self) -> None:
        """Refresh the README progress bar: on the server's own thread when
        main started one, so a click never waits on it, else at once."""
        if self.progress_worker is not None:
            self.progress_worker.request()
        else:
            self.redraw_progress()

    def redraw_progress(self) -> None:
        """Redraw the README progress bar the way the justfile recipe does;
        the bar is core's, so a mod layer draws none."""
        if self.mod:
            return
        command = [
            sys.executable,
            "-m",
            "tools.voice.voice_progress",
            str(self.vo_root),
            "--layer",
            self.layer,
            "--provenance",
            str(self.store.provenance_path),
        ]
        subprocess.run(command, cwd=self.repo_root, capture_output=True, text=True, check=False)


# --- HTTP -----------------------------------------------------------------


def web_file(raw: list[str]) -> tuple[Path, str]:
    """The UI file a /static path names, and its content type.

    Only a file of a known type inside WEB_DIR is served (plan/261024-1212/I4):
    the segments are decoded before the check, so an encoded `..` is caught too.
    """
    parts = [urllib.parse.unquote(part) for part in raw]
    if not parts or any(part in (".", "..") or "/" in part or "\\" in part for part in parts):
        raise ApiError("not a UI file", status=404)
    root = WEB_DIR.resolve()
    path = root.joinpath(*parts).resolve()
    content_type = WEB_TYPES.get(path.suffix)
    if not path.is_relative_to(root) or not path.is_file() or content_type is None:
        raise ApiError("not a UI file", status=404)
    return path, content_type


def parse_range(header: str, size: int) -> tuple[int, int] | None:
    """Return the (start, end) byte range requested, or None when unusable."""
    if not header.startswith("bytes="):
        return None
    spec = header[len("bytes=") :].split(",")[0].strip()
    start_text, _, end_text = spec.partition("-")
    try:
        if start_text:
            start = int(start_text)
            end = int(end_text) if end_text else size - 1
        else:
            if not end_text:
                return None
            start = max(0, size - int(end_text))
            end = size - 1
    except ValueError:
        return None
    if start >= size or start > end:
        return None
    return start, min(end, size - 1)


class Handler(BaseHTTPRequestHandler):
    """Routes the JSON API and the audio streams."""

    server_version = "voice-ui"
    protocol_version = "HTTP/1.1"
    state: State

    def log_message(self, format: str, *args: Any) -> None:
        """Keep the console to one short line per request."""
        sys.stderr.write("%s %s\n" % (self.address_string(), format % args))

    # --- plumbing ---------------------------------------------------------

    def segments(self) -> tuple[list[str], dict[str, list[str]]]:
        """Return the raw (still-encoded) path segments and the parsed query."""
        parsed = urllib.parse.urlsplit(self.path)
        raw = [part for part in parsed.path.split("/") if part]
        return raw, urllib.parse.parse_qs(parsed.query)

    def body(self) -> dict[str, Any]:
        """Read and decode a JSON request body."""
        length = int(self.headers.get("content-length") or 0)
        if length <= 0:
            return {}
        try:
            decoded = json.loads(self.rfile.read(length).decode("utf-8"))
        except ValueError as error:
            raise ApiError(f"invalid JSON body: {error}") from error
        if not isinstance(decoded, dict):
            raise ApiError("JSON body must be an object")
        return decoded

    def send_json(self, data: Any, status: int = 200) -> None:
        """Send a JSON response."""
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("content-type", "application/json; charset=utf-8")
        self.send_header("content-length", str(len(payload)))
        self.send_header("cache-control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def send_error_json(self, message: str, status: int) -> None:
        """Send the `{"error": ...}` shape the UI expects."""
        self.send_json({"error": message}, status=status)

    def send_file(self, path: Path, content_type: str) -> None:
        """Send a file, honouring a single Range header."""
        if not path.is_file():
            raise ApiError(f"missing file: {path.name}", status=404)
        size = path.stat().st_size
        wanted = parse_range(self.headers.get("range", ""), size)
        start, end = wanted if wanted else (0, size - 1)
        length = end - start + 1
        self.send_response(HTTPStatus.PARTIAL_CONTENT if wanted else HTTPStatus.OK)
        self.send_header("content-type", content_type)
        self.send_header("content-length", str(length))
        self.send_header("accept-ranges", "bytes")
        self.send_header("cache-control", "no-store")
        if wanted:
            self.send_header("content-range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with path.open("rb") as stream:
            stream.seek(start)
            remaining = length
            while remaining > 0:
                chunk = stream.read(min(65536, remaining))
                if not chunk:
                    break
                self.wfile.write(chunk)
                remaining -= len(chunk)

    # --- verbs ------------------------------------------------------------

    def do_GET(self) -> None:
        """Serve the UI, the JSON reads and the audio streams."""
        self.dispatch(self.route_get)

    def do_PUT(self) -> None:
        """Serve the voice config write."""
        self.dispatch(self.route_put)

    def do_POST(self) -> None:
        """Serve generation, jobs and promotion."""
        self.dispatch(self.route_post)

    def do_DELETE(self) -> None:
        """Serve candidate and Spanish audio removal."""
        self.dispatch(self.route_delete)

    def dispatch(self, route: Any) -> None:
        """Run a route and turn any failure into the JSON error shape."""
        try:
            route()
        except ApiError as error:
            self.send_error_json(str(error), error.status)
        except eleven.ElevenError as error:
            self.send_error_json(str(error), error.status)
        except BrokenPipeError:
            return
        except Exception as error:  # last resort, keep the server alive
            self.send_error_json(f"{type(error).__name__}: {error}", 500)

    # --- routes -----------------------------------------------------------

    def route_get(self) -> None:
        """Dispatch a GET."""
        raw, query = self.segments()
        if not raw:
            if not (WEB_DIR / "index.html").is_file():
                raise ApiError("the UI is not built: run `just voice-ui`", status=503)
            self.send_file(*web_file(["index.html"]))
            return
        if raw[0] == "static":
            self.send_file(*web_file(raw[1:]))
            return
        if raw[0] == "api":
            self.route_api_get(raw[1:], query)
            return
        if raw[0] == "audio":
            self.route_audio(raw[1:])
            return
        raise ApiError(f"unknown path: {self.path}", status=404)

    def route_api_get(self, raw: list[str], query: dict[str, list[str]]) -> None:
        """Dispatch a GET under /api."""
        state = self.state
        if raw == ["status"]:
            subscription: dict[str, Any] | None = None
            if state.client.has_key:
                try:
                    subscription = state.client.subscription()
                except eleven.ElevenError:
                    subscription = None
            self.send_json(
                {
                    "mw_data": str(state.mw_data),
                    "has_key": state.client.has_key,
                    "subscription": subscription,
                    "catalog_built": state.catalog_built(),
                    "tones": list(tones.TONES),
                    "grunt_reason": store.GRUNT_SKIP_REASON,
                }
            )
            return
        if raw == ["groups"]:
            self.send_json(self.groups_json(bool(query.get("rebuild"))))
            return
        if len(raw) == 2 and raw[0] == "groups":
            self.send_json(self.group_json(urllib.parse.unquote(raw[1])))
            return
        if raw == ["voices"]:
            self.send_json(state.client.voices(refresh=bool(query.get("refresh"))))
            return
        if len(raw) == 2 and raw[0] == "samples":
            key = urllib.parse.unquote(raw[1])
            self.known_group(key)
            self.send_json(state.store.samples(key))
            return
        if len(raw) == 2 and raw[0] == "jobs":
            self.send_json(self.job(raw[1]).snapshot())
            return
        if raw == ["review"]:
            self.send_json({"queue": state.review_queue(), "history": state.review_history()})
            return
        if raw == ["file"]:
            entry = state.entry((query.get("path") or [""])[0])
            found = state.file_json(entry)
            found["tag_combos"] = tag_combos(state.catalog().files, state.store.provenance(),
                                             entry["group"], TAG_COMBOS)
            self.send_json(found)
            return
        if raw == ["find"]:
            self.send_json(find_lines(state.catalog().files, (query.get("q") or [""])[0],
                                      FIND_LIMIT))
            return
        raise ApiError(f"unknown path: {self.path}", status=404)

    def route_put(self) -> None:
        """Dispatch a PUT."""
        raw, _query = self.segments()
        if len(raw) == 4 and raw[:2] == ["api", "groups"] and raw[3] == "voice":
            key = urllib.parse.unquote(raw[2])
            self.known_group(key)
            try:
                self.send_json(self.state.store.set_voice(key, self.body()))
            except ValueError as error:
                raise ApiError(str(error)) from error
            return
        if len(raw) == 4 and raw[:2] == ["api", "groups"] and raw[3] == "tags":
            key = urllib.parse.unquote(raw[2])
            self.known_group(key)
            tags = self.body().get("tags")
            if not isinstance(tags, list):
                raise ApiError("tags must be a list of audio tags")
            try:
                self.send_json({"tags": self.state.store.set_tags(key, [str(t) for t in tags])})
            except ValueError as error:
                raise ApiError(str(error)) from error
            return
        if raw == ["api", "tone"]:
            body = self.body()
            self.send_json(self.state.set_tone(str(body.get("path") or ""),
                                               str(body.get("tone") or "")))
            return
        raise ApiError(f"unknown path: {self.path}", status=404)

    def route_post(self) -> None:
        """Dispatch a POST."""
        state = self.state
        raw, _query = self.segments()
        if raw == ["api", "generate"]:
            body = self.body()
            path = str(body.get("path") or "")
            text = body.get("text")
            direction = body.get("direction")
            self.send_json(state.generate(
                path,
                str(text) if text is not None else None,
                str(direction) if direction is not None else None,
            ))
            return
        if raw == ["api", "keep"]:
            body = self.body()
            self.send_json(state.keep(str(body.get("path") or "")))
            return
        if raw == ["api", "reopen"]:
            body = self.body()
            self.send_json(state.reopen(str(body.get("path") or "")))
            return
        if raw == ["api", "voice-mark"]:
            body = self.body()
            self.send_json(state.voice_mark(str(body.get("path") or "")))
            return
        if raw == ["api", "no-speech"]:
            body = self.body()
            reason = body.get("reason")
            self.send_json(state.clip_to_no_speech(str(body.get("path") or ""),
                                                   str(reason) if reason is not None else None))
            return
        if raw == ["api", "accept-current-text"]:
            body = self.body()
            self.send_json(state.accept_current_text(str(body.get("path") or "")))
            return
        if raw == ["api", "generate-missing"]:
            body = self.body()
            key = str(body.get("key") or "")
            self.known_group(key)
            job_id = state.start_job(key, bool(body.get("only_without_spanish")))
            self.send_json({"job_id": job_id})
            return
        if len(raw) == 4 and raw[:2] == ["api", "jobs"] and raw[3] == "cancel":
            job = self.job(raw[2])
            job.cancelled.set()
            self.send_json(job.snapshot())
            return
        if raw == ["api", "skip"]:
            body = self.body()
            reason = body.get("reason")
            self.send_json(
                state.mark_skip(
                    str(body.get("path") or ""), str(reason) if reason is not None else None
                )
            )
            return
        if raw == ["api", "skip-group"]:
            body = self.body()
            key = str(body.get("key") or "")
            self.known_group(key)
            reason = body.get("reason")
            marked = state.skip_group(key, str(reason) if reason is not None else None,
                                      grunts=bool(body.get("grunts")))
            self.send_json({"marked": marked})
            return
        if raw == ["api", "samples"]:
            body = self.body()
            key = str(body.get("key") or "")
            self.known_group(key)
            paths = body.get("paths")
            if not isinstance(paths, list):
                raise ApiError("paths must be a list of voice paths")
            self.send_json(state.build_sample(key, [str(item) for item in paths]))
            return
        if raw == ["api", "voices"]:
            body = self.body()
            key = str(body.get("key") or "")
            self.known_group(key)
            self.send_json(
                state.create_voice(
                    key,
                    self.sample_id(body),
                    str(body.get("name") or ""),
                    str(body.get("description") or ""),
                    bool(body.get("remove_background_noise")),
                )
            )
            return
        if raw == ["api", "promote"]:
            body = self.body()
            self.send_json(state.promote(str(body.get("path") or ""), self.candidate_id(body)))
            return
        raise ApiError(f"unknown path: {self.path}", status=404)

    def route_delete(self) -> None:
        """Dispatch a DELETE."""
        state = self.state
        raw, _query = self.segments()
        if raw == ["api", "candidates"]:
            body = self.body()
            entry = state.entry(str(body.get("path") or ""))
            state.store.delete_candidate(entry["path"], self.candidate_id(body))
            self.send_json(state.file_json(entry))
            return
        if raw == ["api", "candidates", "others"]:
            body = self.body()
            entry = state.entry(str(body.get("path") or ""))
            state.store.delete_other_candidates(entry["path"])
            self.send_json(state.file_json(entry))
            return
        if raw == ["api", "samples"]:
            body = self.body()
            key = str(body.get("key") or "")
            self.known_group(key)
            state.store.delete_sample(key, self.sample_id(body))
            self.send_json(state.store.samples(key))
            return
        if raw == ["api", "spanish"]:
            body = self.body()
            self.send_json(state.remove_spanish(str(body.get("path") or "")))
            return
        if raw == ["api", "skip"]:
            body = self.body()
            self.send_json(state.unmark_skip(str(body.get("path") or "")))
            return
        raise ApiError(f"unknown path: {self.path}", status=404)

    def route_audio(self, raw: list[str]) -> None:
        """Serve English, Spanish and candidate audio."""
        state = self.state
        if not raw:
            raise ApiError("no audio path", status=404)
        kind = raw[0]
        if kind in ("en", "es"):
            entry = state.entry(urllib.parse.unquote("/".join(raw[1:])))
            if kind == "en":
                self.send_file(state.vo_root / catalog.english_path(entry), "audio/mpeg")
            else:
                self.send_file(state.spanish_root / entry["path"], "audio/mpeg")
            return
        if kind == "sample" and len(raw) >= 3:
            sample_id = urllib.parse.unquote(raw[-1])
            key = urllib.parse.unquote("/".join(raw[1:-1]))
            self.known_group(key)
            try:
                mp3, _meta = state.store.sample_files(key, sample_id)
            except ValueError as error:
                raise ApiError(str(error), status=400) from error
            self.send_file(mp3, "audio/mpeg")
            return
        if kind == "training" and len(raw) == 2:
            # The audio a voice was cloned from, as ElevenLabs keeps it, so
            # the owner can judge a clone against its source.
            try:
                mp3 = state.store.training_audio(urllib.parse.unquote(raw[1]),
                                                 state.client.training_audio)
            except ValueError as error:
                raise ApiError(str(error), status=400) from error
            self.send_file(mp3, "audio/mpeg")
            return
        if kind == "cand" and len(raw) >= 3:
            candidate_id = urllib.parse.unquote(raw[-1])
            entry = state.entry(urllib.parse.unquote("/".join(raw[1:-1])))
            try:
                _raw, normalized, _meta = state.store.candidate_files(entry["path"], candidate_id)
            except ValueError as error:
                raise ApiError(str(error), status=400) from error
            self.send_file(normalized, "audio/mpeg")
            return
        raise ApiError(f"unknown path: {self.path}", status=404)

    # --- helpers ----------------------------------------------------------

    def candidate_id(self, body: dict[str, Any]) -> str:
        """Return the `candidate` field of a request body as a candidate id."""
        value = body.get("candidate")
        if not isinstance(value, str) or not store.is_candidate_id(value):
            raise ApiError(f"candidate must be a uuid7 id, got {value!r}")
        return value

    def sample_id(self, body: dict[str, Any]) -> str:
        """Return the `sample` field of a request body as a sample id."""
        value = body.get("sample")
        if not isinstance(value, str) or not store.is_candidate_id(value):
            raise ApiError(f"sample must be a uuid7 id, got {value!r}")
        return value

    def job(self, job_id: str) -> Job:
        """Return a live job by id."""
        job = self.state.jobs.get(job_id)
        if job is None:
            raise ApiError(f"unknown job: {job_id}", status=404)
        return job

    def known_group(self, key: str) -> dict[str, str]:
        """Return the catalog group with this key, or fail."""
        for group in self.state.catalog().groups:
            if group["key"] == key:
                return group
        raise ApiError(f"unknown group: {key}", status=404)

    def groups_json(self, rebuild: bool) -> list[dict[str, Any]]:
        """Return the sidebar list with its counts."""
        state = self.state
        built = state.catalog(rebuild=rebuild)
        spanish = state.spanish_paths()
        candidates = state.candidate_paths()
        skipped = {path.casefold() for path in state.store.skipped_paths()}
        provenance = state.store.provenance()
        voices = state.store.voices()
        counts: dict[str, dict[str, int]] = {
            group["key"]: {
                "files": 0,
                "with_text": 0,
                "with_spanish": 0,
                "with_candidates": 0,
                "skipped": 0,
                "stale": 0,
                "clips_to_review": 0,
                "marks_to_review": 0,
                "takes_to_review": 0,
            }
            for group in built.groups
        }
        for entry in built.files:
            row = counts[entry["group"]]
            folded = entry["path"].casefold()
            row["files"] += 1
            if (entry["spanish"] or "").strip():
                row["with_text"] += 1
            if folded in spanish:
                row["with_spanish"] += 1
            if folded in candidates:
                row["with_candidates"] += 1
            if folded in skipped:
                row["skipped"] += 1
            made = provenance.get(entry["path"]) or {}
            source_text = made.get("source_text", made.get("text"))
            stale = voice_stale(folded in spanish, entry["spanish"] or "", source_text)
            if stale:
                row["stale"] += 1
            # What the review queue holds (State.review_queue): a clip that
            # is stale or has a take since, a tool's mark, or a line with
            # no clip and a take.
            waiting = folded in candidates and bool(
                unheard(state.store.candidates(entry["path"]), made, folded in spanish))
            if folded in spanish and (waiting or stale):
                row["clips_to_review"] += 1
            elif folded in skipped and made.get("review") == store.REVIEW_AUTO:
                row["marks_to_review"] += 1
            elif waiting:
                row["takes_to_review"] += 1
        return [
            {
                "key": group["key"],
                "label": group["label"],
                "kind": group["kind"],
                **counts[group["key"]],
                "voice": voices.get(group["key"]),
            }
            for group in built.groups
        ]

    def group_json(self, key: str) -> dict[str, Any]:
        """Return one group with all of its files."""
        state = self.state
        group = self.known_group(key)
        entries = [entry for entry in state.catalog().files if entry["group"] == key]
        spanish = state.spanish_paths()
        state.audio_cache.warm_durations(
            duration_sources(entries, spanish, state.vo_root, state.spanish_root))
        voices = state.store.voices()
        overrides = state.tone_overrides()
        files = [state.file_json(entry, spanish=spanish, voices=voices, overrides=overrides)
                 for entry in entries]
        state.audio_cache.save()
        return {
            "key": key,
            "label": group["label"],
            "kind": group["kind"],
            "voice": voices.get(key),
            "skipped": sum(1 for entry in files if entry["skipped"]),
            "mismatched": sum(1 for entry in files if entry["voice_mismatch"]),
            "stale": sum(1 for entry in files if entry["voice_stale"]),
            "grunt_candidates": sum(1 for entry in files if entry["grunt_candidate"]),
            "tag_counts": tag_counts(state.catalog().files, state.store.provenance(), key,
                                     TAG_COUNTS),
            "files": files,
        }


def mw_data_dir() -> Path:
    """The English "Data Files" directory from MW_DATA; exit with a hint when unset."""
    value = os.environ.get("MW_DATA", "")
    if not value:
        sys.exit('MW_DATA is not set. Point it at the "Data Files" directory that holds '
                 'the English Morrowind.esm and Sound/Vo, for example in .envrc:\n'
                 '  export MW_DATA="$HOME/Games/Morrowind/Data Files"')
    return Path(value)


def main() -> None:
    """Start the server and print its URL."""
    mimetypes.init()
    mw_data = mw_data_dir()
    layer = sys.argv[1] if len(sys.argv) > 1 else None
    state = State(REPO_ROOT, mw_data, layer)
    if state.mod:
        try:
            lines.fresh(state.layout, state.layer)
        except lines.StaleBuild as error:
            sys.exit(f"voice-ui: {error}")
    state.client.log = lambda line: print(line, file=sys.stderr, flush=True)
    migrated = state.store.migrate_candidates()
    if migrated:
        print(f"migrated {len(migrated)} numbered candidates to uuid7 ids", flush=True)
        for item in migrated:
            print(f"  {item['path']} {item['number']} -> {item['id']}", flush=True)
    Handler.state = state
    state.progress_worker = Coalesced(state.redraw_progress)
    threading.Thread(target=state.warm_all_durations, daemon=True).start()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.daemon_threads = True
    print(f"voice UI on http://{HOST}:{PORT}/  (MW_DATA={mw_data})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("stopping", flush=True)
    finally:
        state.audio_cache.save()
        state.redraw_progress()
        server.server_close()


if __name__ == "__main__":
    main()
