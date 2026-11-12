"""The local voice UI server: `python3 -m tools.voice.ui.server`."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Collection, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import mimetypes
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import threading
from typing import Any
import urllib.parse
import uuid

from tools.build import record
from tools.layout import Tree, tree
from tools.mods import source as mod_source
from tools.video import build as video_build, table as video_table
from tools.voice import (box_says, characters, clips, hints, lines, pronounce,
                         rebuild as mod_rebuild, tones)
from tools.voice.ui import audio, catalog, eleven, store
from tools.repo import ROOT
from tools.tree.atomic import atomic_binary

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
# The prefix of a character's bank key (plan/261109-1221/D9): its page's
# lines, samples and jobs go by `characters/<id>` as a group's go by the
# group's key. No group key starts with it.
CHARACTER_BANK: str = "characters/"
# Seconds an idle rebuild event stream waits before a keep-alive comment,
# which is also how soon it notices a page that went away.
STREAM_KEEPALIVE: float = 15.0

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


class LayerUnreadable(ApiError):
    """A mod layer whose lines can be neither read nor shown from a cache:
    the voice tools stop until it is rebuilt or fetched, since without its
    lines the root's entries would stand on its paths (plan/261103-1304/I5)."""

    def __init__(self, layer: str, reason: str) -> None:
        super().__init__(f"{layer}'s lines cannot be read and have no cached catalog "
                         f"to show read-only: {reason}", status=409)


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


def refuse_over_actor(path: str, made: dict[str, Any] | None) -> None:
    """Refuse to put a take or a no-speech mark over an actor's recording:
    a person's work is replaced only on purpose, by dropping it first
    (`just voice-drop`)."""
    if made and made.get("tool") == store.ACTOR_TOOL:
        raise ApiError(
            f"{path} is an actor's recording; to replace it, drop it first "
            f"(`just voice-drop`)", status=409)


def refuse_video_mark(entry: dict[str, Any]) -> None:
    """A video line has words by its row, so it takes no no-speech mark: a
    line with none is a row to delete (plan/261107-1250/D2)."""
    if entry.get("video"):
        raise ApiError(f"{entry['path']} is a video line; delete its row in videos.tsv "
                       "instead of marking it no speech", status=409)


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


class RebuildJob:
    """A background rebuild of the stale mod layers, then a catalog reload,
    which only a "Rebuild mods" click starts (TOOL-0595). `layers` are the
    ones stale when it started; `progress` holds each one's steps
    (tools/voice/rebuild.py#Progress); `error` is the failed build's
    message. A `superseded` job left a layer stale because a write landed
    during its build: no failure, and no pass follows (State._run_rebuild,
    plan/261106-1010/D7)."""

    def __init__(self, job_id: str, layers: list[str],
                 on_change: Callable[[], None] = lambda: None) -> None:
        self.id = job_id
        # Tells the event streams (State.changed); called with no lock held.
        self.on_change = on_change
        self.layers = layers
        self.superseded = False
        self.rebuilt: list[str] = []
        self.notes: list[str] = []
        self.progress: dict[str, dict[str, Any]] = {}
        self.error: str | None = None
        self.running = True
        self.lock = threading.Lock()

    def note(self, text: str) -> None:
        """Keep a progress line of the rebuild (tools/voice/rebuild.py#rebuild)."""
        with self.lock:
            self.notes.append(text)
        self.on_change()

    def step(self, layer: str, done: int, total: int, label: str) -> None:
        """Keep a layer's place in the rebuild (tools/voice/rebuild.py#Progress)."""
        with self.lock:
            self.progress[layer] = {"done": done, "total": total, "step": label}
        self.on_change()

    def snapshot(self) -> dict[str, Any]:
        """Return the JSON status of the job."""
        with self.lock:
            return {
                "id": self.id,
                "kind": "rebuild",
                "layers": list(self.layers),
                "rebuilt": list(self.rebuilt),
                "notes": list(self.notes),
                "progress": {layer: dict(at) for layer, at in self.progress.items()},
                "error": self.error,
                "superseded": self.superseded,
                "running": self.running,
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
                            "layer": entry.get("layer"),
                            "english": entry["english"], "spanish": entry["spanish"]})
    return {"matches": matches, "total": total}


def line_effects(entry: dict[str, Any], own: dict[str, Any] | None) -> list[dict[str, Any]]:
    """The effects a line's takes go through, in order: the vampire effect
    for a borrowing bank's line (TOOL-0593, plan/261109-1221/D8), then its
    character's `own` (plan/261109-1221/D5)."""
    effects: list[dict[str, Any]] = []
    if entry["group"] in catalog.BORROWING_BANKS:
        effects.append(catalog.BORROWED_EFFECT)
    if own:
        effects.append(own)
    return effects


def make_take(raw: Path, normalized: Path, target: float,
              effects: list[dict[str, Any]]) -> None:
    """Write the normalized take from ElevenLabs' raw one: through each
    effect in turn, then brought to `target` LUFS."""
    if not effects:
        audio.normalize(raw, normalized, target)
        return
    with tempfile.TemporaryDirectory(prefix="voice-effect-") as work:
        source = raw
        for index, effect in enumerate(effects):
            effected = Path(work) / f"effect{index}.wav"
            audio.apply_effect(source, effected, **effect)
            source = effected
        audio.normalize(source, normalized, target)


def new_counts() -> dict[str, int]:
    """A bank's line counts before any line is counted (`Handler.line_counts`)."""
    return {
        "files": 0,
        "with_text": 0,
        "with_spanish": 0,
        "with_candidates": 0,
        "skipped": 0,
        "stale": 0,
        "clips_to_review": 0,
        "marks_to_review": 0,
        "takes_to_review": 0,
        # The voicing progress: lines with no no-speech mark, and of those
        # the ones whose clip voices the current text. Every clip is the
        # owner's pick (store.REVIEW_APPROVED).
        "to_voice": 0,
        "approved": 0,
    }


def bank_character(key: str) -> int | None:
    """The character a bank key names (`CHARACTER_BANK`), None for a group's
    key; ValueError for a character key with no id."""
    if not key.startswith(CHARACTER_BANK):
        return None
    return characters.parse_id(key.removeprefix(CHARACTER_BANK))


def character_bank(cid: int) -> str:
    """A character's bank key (`CHARACTER_BANK`)."""
    return f"{CHARACTER_BANK}{cid}"


def promoted_directions(files: list[dict[str, Any]], provenance: dict[str, Any],
                        group: str | None) -> Iterator[str]:
    """The direction each of the group's clips in use was made with, every
    one of `files` with no group, in its plain form
    (tools/voice/tones.py#plain_direction); a clip with none is left out."""
    for entry in files:
        if group is not None and entry["group"] != group:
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


def tag_counts(files: list[dict[str, Any]], provenance: dict[str, Any], group: str | None,
               limit: int) -> list[dict[str, Any]]:
    """The single tags the group's clips in use were made with (every one
    of `files`'s with no group), most used first, for the bank header. A
    clip counts each tag once, whatever its case; a tag shows in its most
    used spelling."""
    counts: dict[str, Counter[str]] = {}
    for direction in promoted_directions(files, provenance, group):
        once = {tag.casefold(): tag for tag in direction.split(",")}
        for key, tag in once.items():
            counts.setdefault(key, Counter())[tag] += 1
    tags = [{"tag": spelled.most_common(1)[0][0], "count": sum(spelled.values())}
            for spelled in counts.values()]
    tags.sort(key=lambda tag: (-tag["count"], tag["tag"]))
    return tags[:limit]


def duration_sources(entries: list[dict[str, Any]], spanish: set[str],
                     english: Callable[[dict[str, Any]], tuple[str, Path]],
                     bundle: Bundle) -> list[tuple[str, Path]]:
    """Every clip whose length a bank of these entries shows, keyed as
    State.file_json reads it, so one parallel pass measures them all;
    `english` is `State.english_audio`."""
    sources: list[tuple[str, Path]] = []
    for entry in entries:
        sources.append(english(entry))
        if entry["path"].casefold() in spanish:
            sources.append((f"es:{entry['key']}", bundle.clip_path(entry["path"])))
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


@dataclass(frozen=True)
class Bundle:
    """One layer's voice parts (plan/261103-1304/D10): where its clips,
    takes, marks, directions and caches live, and how its lines are read.
    A line's action uses the bundle of the layer that owns its path, a
    bank's action core's (`State.bundle_for`, `State.core`)."""

    layer: str
    # A mod layer voices only the paths it owns, from its built records
    # (plan/261103-1304/D4).
    mod: bool
    layout: Tree
    store: store.Store
    # The layer's Spanish clips.
    spanish_root: Path
    tones_path: Path
    pronunciations: pronounce.Table
    audio_cache: audio.AudioCache
    # The layer's catalog cache file (tools/voice/ui/catalog.py#load).
    cache_path: Path
    dumps: list[tuple[str, Path]]
    plugins: list[tuple[str, Path]]
    # The layer's `voice-unscripted` table, which gives a clip no record
    # plays its text (tools/voice/unscripted.py); None reads no table.
    unscripted_path: Path | None = None
    # The `voice-box-says` tables of the layer's ancestry, whose rows make a
    # Say's clip speak its MessageBox (tools/voice/box_says.py).
    box_says_paths: tuple[Path, ...] = ()
    # The root layer's `video` part, whose lines it lists and whose clips
    # it promotes (tools/video/table.py, plan/261107-1250/D4, D5); None
    # for a mod layer.
    video_part: Path | None = None

    def clip_path(self, path: str) -> Path:
        """Where a line's Spanish clip lives: under the layer's audio, or a
        video line's in the video part (plan/261107-1250/D5)."""
        if self.video_part is not None and video_table.is_video_path(path):
            return video_table.clip_path(self.video_part, path)
        return self.spanish_root / path

    @property
    def plugin_dirs(self) -> list[Path]:
        """The layer's plugin folders."""
        return [directory for _master, directory in self.plugins]

    def voiced_lines(self) -> list[clips.Line]:
        """The layer's voiced lines, read afresh (tools/voice/clips.py#voiced_lines)."""
        if self.mod:
            return clips.voiced_lines(lines.record_files(self.layout, self.layer))
        return clips.voiced_lines(lines.plugin_files(self.plugin_dirs))

    def load_catalog(self, vo_root: Path, mods: list[tuple[str, Path]],
                     rebuild: bool = False) -> catalog.Catalog:
        """The layer's catalog, from its cache unless asked to rebuild."""
        return catalog.load(
            self.cache_path, vo_root, self.dumps, self.plugins, rebuild=rebuild,
            mods=mods,
            mod_lines=(lambda: lines.mod_sources(self.layout, self.layer))
            if self.mod else None,
            extra=[lines.fresh(self.layout, self.layer)] if self.mod else (),
            unscripted=self.unscripted_path,
            videos=self.video_part,
            box_says=self.box_says_paths,
        )

    def spanish_paths(self) -> set[str]:
        """Return the casefolded relative paths that already have Spanish
        audio, a video line's clip under its voice-ui path."""
        found: set[str] = set()
        roots = [(self.spanish_root, "")]
        if self.video_part is not None:
            roots.append((self.video_part, video_table.PREFIX))
        for base, top in roots:
            root = str(base)
            for directory, listing in self.store.dirs.walk(root):
                relative = Path(os.path.relpath(directory, root)).as_posix()
                if top and relative == ".":
                    continue  # the part's tables, not clips
                prefix = top + ("" if relative == "." else relative + "/")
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

    def tone_overrides(self) -> dict[str, tones.Override]:
        """Return the layer's per-line tone and direction overrides."""
        try:
            return tones.read_overrides(self.tones_path)
        except ValueError as error:
            raise ApiError(str(error), status=500) from error


def layer_bundle(layout: Tree, layer: str, mods: list[tuple[str, Path]]) -> Bundle:
    """Build one layer's bundle. `mods` are the mod dumps (`mod_dumps`): a
    mod layer reads its own English after the masters' (plan/261103-1304/D4).
    Characters and pronunciations read along the layer's chain (D5)."""
    work = layout.tmp(layer)
    mod = layout.layer(layer).mod is not None
    dumps = [(m, layout.english(m)) for m in layout.masters(layer)]
    if mod:
        dumps += [(name, path) for name, path in mods if name == layer]
    ancestors = layout.ancestry(layer)[:-1]
    return Bundle(
        layer=layer,
        mod=mod,
        layout=layout,
        store=store.Store(
            work, layout.place(layer, "characters"),
            layout.place(layer, "voice-provenance"),
            [layout.place(each.id, "characters") for each in ancestors]),
        spanish_root=layout.place(layer, "audio"),
        tones_path=layout.place(layer, "voice-tones"),
        pronunciations=pronounce.Table(
            layout.place(layer, "voice-pronunciations"),
            [layout.place(each.id, "voice-pronunciations") for each in ancestors]),
        audio_cache=audio.AudioCache(work / "voice-audio-cache.json"),
        cache_path=work / "voice-catalog.json",
        dumps=dumps,
        plugins=[(plugin.master, directory) for plugin, directory in
                 zip(layout.layer(layer).plugins, layout.plugin_dirs(layer))],
        unscripted_path=layout.place(layer, "voice-unscripted"),
        box_says_paths=tuple(box_says.tables(layout, layer)),
        video_part=None if mod else layout.place(layer, "video"),
    )


def voiced_layers(layout: Tree) -> list[str]:
    """The layers the voice tools serve, root first: the root layer, which
    lists every English recording, and each mod layer, which lists the
    paths it owns (plan/261103-1304/D3). A mod layer that owns none lists
    nothing and costs one cached read, so none is left out by hand: one
    that gains a voiced line shows it with no change here."""
    return [layout.root_id, *(layer.id for layer in layout.mods())]


class State:
    """Everything the request handlers share. Each layer's own parts are
    in `bundles`, root first (plan/261103-1304/D10), and the catalog lists
    every layer's lines as one (D9), so a bank's history spans them (D8)."""

    # Each layer's own catalog of the last load, unmerged (`load_layers`);
    # none before the first.
    _layer_catalogs: dict[str, catalog.Catalog] | None = None
    # Set by `listed`; a State the tests build by hand starts without it.
    _listed_memo: tuple[catalog.Catalog, dict[str, set[str]]] | None = None
    # The root's catalog cache file as the last load read it (`refresh_core`).
    _core_cache: list[int] | None = None
    # Names the command in what it prints; set again by `__init__`.
    tool: str = "voice-ui"

    def __init__(self, repo_root: Path, mw_data: Path, tool: str = "voice-ui") -> None:
        layout = tree()
        self.tool = tool
        self.repo_root = repo_root
        self.mw_data = mw_data
        self.vo_root = mw_data / "Sound" / "Vo"
        self.mods = mod_dumps(layout)
        self.layout = layout
        self.bundles: dict[str, Bundle] = {
            name: layer_bundle(layout, name, self.mods) for name in voiced_layers(layout)}
        self.client = eleven.ElevenClient(eleven.api_key(repo_root))
        self.jobs: dict[str, Job | RebuildJob] = {}
        self._catalog: catalog.Catalog | None = None
        self._by_path: dict[str, dict[str, Any]] = {}
        self._by_folded: dict[str, str] = {}
        # `_catalog_lock` guards the swap only; `_reload_lock` lets one load
        # run at a time while readers keep the catalog they have (`catalog`).
        self._catalog_lock = threading.Lock()
        self._reload_lock = threading.Lock()
        self.rebuild_job: RebuildJob | None = None
        # The rebuild worker's state and the mod layers' freshness, all
        # under this (`verify`, TOOL-0595).
        self._rebuild_cv = threading.Condition()
        self._queued_job: RebuildJob | None = None
        self._reload_wanted: set[str] = set()
        self._worker: threading.Thread | None = None
        self._writes = 0  # write requests in flight
        self._begun = 0  # write requests begun, for `_run_rebuild`
        self._published = 0  # clips published or removed (`_count_publish`)
        self._checks = 0  # freshness checks and worker reloads running
        # Each mod layer's last verdict: why it is stale, or None when
        # current. Every check takes a ticket first, and a verdict replaces
        # only an older one, so a slow check never undoes a newer one.
        self._tickets = 0
        self._verdicts: dict[str, str | None] = {}
        self._verdict_ticket: dict[str, int] = {}
        # The ticket of the last check that found a layer stale, and of the
        # load its catalog came from: a current layer whose load is not
        # newer than its last stale verdict lists old lines (`_needs_reload`).
        self._stale_ticket: dict[str, int] = {}
        self._load_ticket: dict[str, int] = {}
        # `_published` when each layer was last verified current; a layer
        # never verified current since start has none (plan/261106-1010/D5).
        self._current_at: dict[str, int] = {}
        # Bumped on each change of the rebuild status (`changed`); the
        # event streams wait on it, and `streams` counts the open ones.
        self._events = threading.Condition()
        self._version = 0
        self.streams = 0
        self.progress_worker: Coalesced | None = None

    # --- bundles (plan/261103-1304/D10) -------------------------------------

    def core(self) -> Bundle:
        """The root layer's bundle, which a bank's action uses: its voice,
        tags, samples and clone, and the README bar."""
        return next(iter(self.bundles.values()))

    def bundle_for(self, entry: dict[str, Any]) -> Bundle:
        """The bundle of the layer that owns a catalog entry's path
        (`catalog.merge` names it), which the line's own state (clip, mark,
        takes, provenance, direction, cached audio) is read through. An
        entry that names no layer is the root's."""
        layer = entry.get("layer")
        return self.bundles[layer] if layer else self.core()

    def read_only(self, entry: dict[str, Any]) -> str | None:
        """Why a line is read-only: its mod layer's last verdict (`verify`),
        or before any, the mark of the load that listed it stale
        (`mod_catalog`); none for a core line (plan/261106-1010/I3)."""
        bundle = self.bundle_for(entry)
        if not bundle.mod:
            return None
        with self._rebuild_cv:
            if bundle.layer in self._verdicts:
                return self._verdicts[bundle.layer]
        return entry.get("read_only")

    def writer(self, entry: dict[str, Any]) -> Bundle:
        """`bundle_for` for an action that writes the line's state; a line of
        a mod layer whose build is stale is refused at once, with why and
        Rebuild mods (plan/261106-1010/D3), or as rebuilding while "Rebuild
        mods" runs (plan/261104-1610/D2)."""
        bundle = self.bundle_for(entry)
        why = self.read_only(entry)
        if why:
            if self.rebuilding():
                raise ApiError(f"{entry['path']} is {bundle.layer}'s, read-only while it is "
                               f"rebuilding ({why}); try again once Rebuild mods is done",
                               status=409)
            raise ApiError(f"{entry['path']} is {bundle.layer}'s, read-only until its build "
                           f"is current: {why}; use Rebuild mods", status=409)
        return bundle

    def writing(self, path: str) -> tuple[dict[str, Any], Bundle]:
        """The entry and `writer` bundle of the line a write changes. A mod
        line's layer is checked now (`verify`), not taken from the last
        verdict (plan/261106-1010/D3); a current layer whose catalog lists
        old lines is read again first, so the write meets its records; so is
        the root's, when its records changed (`refresh_core`)."""
        self.refresh_core()
        entry = self.entry(path)
        bundle = self.bundle_for(entry)
        if bundle.mod:
            if bundle.layer not in self.verify([bundle.layer], reload=False) \
                    and self._needs_reload(bundle.layer):
                self.catalog(reload=True, layers={bundle.layer})
                entry = self.entry(path)
        return entry, self.writer(entry)

    def partition(self, entries: list[dict[str, Any]]
                  ) -> list[tuple[Bundle, list[dict[str, Any]]]]:
        """The entries grouped by `bundle_for`, in order."""
        found: dict[str, tuple[Bundle, list[dict[str, Any]]]] = {}
        for entry in entries:
            bundle = self.bundle_for(entry)
            found.setdefault(bundle.layer, (bundle, []))[1].append(entry)
        return list(found.values())

    # The read views below merge the bundles by path (D10). Each takes a
    # bundle's data only on the paths the merged catalog lists under its
    # layer (`listed`), so core's old marks on a mod's path are never read
    # (plan/261103-1304/I5).

    def listed(self) -> dict[str, set[str]]:
        """The casefolded paths the merged catalog lists under each layer."""
        built = self.catalog()
        if self._listed_memo is None or self._listed_memo[0] is not built:
            found: dict[str, set[str]] = {name: set() for name in self.bundles}
            for entry in built.files:
                found[self.bundle_for(entry).layer].add(entry["path"].casefold())
            self._listed_memo = (built, found)
        return self._listed_memo[1]

    def spanish_paths(self) -> set[str]:
        """Return the casefolded relative paths that already have Spanish audio."""
        listed = self.listed()
        found: set[str] = set()
        for bundle in self.bundles.values():
            found |= bundle.spanish_paths() & listed[bundle.layer]
        return found

    def candidate_paths(self) -> set[str]:
        """Return the casefolded relative paths that have at least one candidate."""
        listed = self.listed()
        found: set[str] = set()
        for bundle in self.bundles.values():
            found |= bundle.candidate_paths() & listed[bundle.layer]
        return found

    def skipped_paths(self) -> set[str]:
        """Return the paths with a no-speech mark."""
        listed = self.listed()
        found: set[str] = set()
        for bundle in self.bundles.values():
            found |= {path for path in bundle.store.skipped_paths()
                      if path.casefold() in listed[bundle.layer]}
        return found

    def provenance(self) -> dict[str, Any]:
        """Return how each clip or mark was made, by path."""
        listed = self.listed()
        merged: dict[str, Any] = {}
        for bundle in self.bundles.values():
            merged.update((path, made) for path, made in bundle.store.provenance().items()
                          if path.casefold() in listed[bundle.layer])
        return merged

    def tone_overrides(self) -> dict[str, tones.Override]:
        """Return the per-line tone and direction overrides."""
        listed = self.listed()
        merged: dict[str, tones.Override] = {}
        for bundle in self.bundles.values():
            merged.update((path, override) for path, override in bundle.tone_overrides().items()
                          if path.casefold() in listed[bundle.layer])
        return merged

    # --- catalog ----------------------------------------------------------

    def catalog(self, rebuild: bool = False, reload: bool = False,
                layers: Collection[str] | None = None) -> catalog.Catalog:
        """Return the catalog every layer's lines make (`catalog.merge`),
        loading it on first use or when asked: `reload` reads each layer's
        again, or only those of `layers` (`load_layers`), as after a mod
        layer's rebuild (tools/voice/rebuild.py), and `rebuild` also
        rebuilds the root's. A load runs off `_catalog_lock`,
        which only guards the swap: a reload after a rebuild takes seconds,
        and every request reads the catalog, so they keep the old one
        meanwhile."""
        found = self._catalog
        if found is not None and not (rebuild or reload):
            return found
        with self._reload_lock:
            if self._catalog is not None and not (rebuild or reload):
                return self._catalog  # loaded while this one waited
            built = self.load_layers(rebuild, None if rebuild else layers)
            by_path = built.by_path()
            by_folded = {path.casefold(): path for path in by_path}
            with self._catalog_lock:
                self._catalog, self._by_path, self._by_folded = built, by_path, by_folded
            return built

    def core_cache(self) -> list[int] | None:
        """The stat of the root's catalog cache file, None when it has none."""
        try:
            return catalog.signature(self.core().cache_path)
        except OSError:
            return None

    def refresh_core(self) -> None:
        """Read the root's lines again when a plugin file, English dump or
        its `voice-unscripted` or `voice-box-says` table changed since its
        catalog cache was written (`catalog.is_stale`), or
        another process wrote the cache since this one read it: an edit
        outside voice-ui, by hand or by a tool, would else leave every bank
        and Generate on the old text. It stats every input, so it runs where
        old text misleads (a page's load, a line's write), not on every
        request. A catalog no load read (`_layer_catalogs`) has no files to
        follow."""
        if self._catalog is None or self._layer_catalogs is None:
            return
        core = self.core()
        if self.core_cache() != self._core_cache or catalog.is_stale(
                core.cache_path, core.dumps, core.plugins, self.mods,
                unscripted=core.unscripted_path, videos=core.video_part,
                box_says=core.box_says_paths):
            self.catalog(reload=True, layers={core.layer})

    def load_layers(self, rebuild: bool,
                    layers: Collection[str] | None = None) -> catalog.Catalog:
        """Load each layer's catalog from its cache and merge them. `rebuild`
        rebuilds the root's. With `layers`, only those are loaded again and
        the others keep their catalog of the last load, merged by the same
        rule, so a pass that rebuilt one mod skips the root's seconds of
        load. A mod layer's cache follows its built records,
        so it is rebuilt once `just build` rewrites them and is not forced
        here: that reads the built records again, for seconds
        (tools/voice/lines.py#built).

        A mod layer whose build is stale (tools/voice/lines.py#fresh) lists
        its cached catalog read-only, each entry carrying the rebuild
        command as `read_only` (plan/261103-1304/D10). With no cache it
        raises `LayerUnreadable`: the root's entries would show on its paths,
        and a write there would land in the root (owner's choice, 2026-11-03)."""
        core = self.core()
        kept = self._layer_catalogs or {}
        wanted = set(self.bundles) if layers is None or not kept else set(layers)
        found: dict[str, catalog.Catalog] = {}
        verdicts: dict[str, str | None] = {}
        ticket, finished = self._ticket()
        with record.one_load():  # the mods' records share core's reads
            for bundle in self.bundles.values():
                if bundle.layer not in wanted and bundle.layer in kept:
                    found[bundle.layer] = kept[bundle.layer]
                elif bundle is core:
                    found[bundle.layer] = core.load_catalog(self.vo_root, self.mods,
                                                            rebuild=rebuild)
                    self._core_cache = self.core_cache()
                else:
                    found[bundle.layer], verdicts[bundle.layer] = self.mod_catalog(bundle)
        merged = catalog.merge(core.layer, found[core.layer],
                               [(name, built) for name, built in found.items()
                                if name != core.layer])
        self._layer_catalogs = found
        self._record(verdicts, ticket, finished, loaded=True)
        return merged

    def mod_catalog(self, bundle: Bundle) -> tuple[catalog.Catalog, str | None]:
        """A mod layer's catalog, its cached one read-only when stale
        (`catalog`), and why it is stale, if it is."""
        try:
            return bundle.load_catalog(self.vo_root, self.mods), None
        except (lines.StaleBuild, mod_source.SourceError) as error:
            # an unfetched source leaves the build unverifiable, as stale
            stale = str(error)
        found = catalog.cached(bundle.cache_path)
        if found is None:
            raise LayerUnreadable(bundle.layer, stale)
        print(f"{self.tool}: {bundle.layer}'s lines are read-only: {stale}",
              file=sys.stderr, flush=True)
        for entry in found.files:
            entry["read_only"] = stale
        return found, stale

    def english_audio(self, entry: dict[str, Any]) -> tuple[str, Path]:
        """The audio-cache key and file of a line's English, a video line's
        cut made on first use (tools/voice/ui/catalog.py#english_audio)."""
        if not entry.get("video"):
            return entry["key"], self.vo_root / catalog.english_path(entry)
        try:
            return catalog.english_audio(entry, self.vo_root,
                                         self.layout.tmp(self.core().layer) / "video-english")
        except RuntimeError as error:
            raise ApiError(str(error), status=500) from error

    def entry(self, path: str) -> dict[str, Any]:
        """Return the catalog entry for a path, rejecting anything unknown."""
        self.catalog()
        with self._catalog_lock:  # the two maps of one swap
            resolved = self._by_folded.get(path.replace("\\", "/").casefold())
            found = self._by_path.get(resolved) if resolved is not None else None
        if found is None:
            raise ApiError(f"unknown voice path: {path}", status=404)
        return found

    def catalog_built(self) -> str | None:
        """Return when a catalog cache was last written, or None."""
        written = [bundle.cache_path.stat().st_mtime for bundle in self.bundles.values()
                   if bundle.cache_path.is_file()]
        if not written:
            return None
        stamp = datetime.fromtimestamp(max(written), tz=timezone.utc)
        return stamp.strftime("%Y-%m-%dT%H:%M:%SZ")

    # --- derived state ----------------------------------------------------

    def file_json(
        self,
        entry: dict[str, Any],
        spanish: set[str] | None = None,
        with_duration: bool = True,
        table: characters.Table | None = None,
        overrides: dict[str, tones.Override] | None = None,
    ) -> dict[str, Any]:
        """Return the API shape of one file entry."""
        bundle = self.bundle_for(entry)
        path = entry["path"]
        folded = path.casefold()
        has_spanish = folded in (spanish if spanish is not None else bundle.spanish_paths())
        skip_reason = bundle.store.skip_reason(path)
        table = table if table is not None else self.core().store.characters()
        tone = self.line_tone(entry, table,
                              overrides if overrides is not None else bundle.tone_overrides())
        made = bundle.store.provenance_for(path) or {}
        candidates = bundle.store.candidates(path)
        waiting = {str(candidate["candidate"])
                   for candidate in unheard(candidates, made, has_spanish)}
        for candidate in candidates:
            candidate["unheard"] = str(candidate["candidate"]) in waiting
        made_voice_id = made.get("voice_id") or None
        made_voice_name = made.get("voice_name") or None
        generated_text = made.get("text")
        source_text = made.get("source_text", generated_text)
        # The owner's saved hints carried onto the current Spanish (TOOL-0605).
        moved = hints.transplant(tone.hinted, entry["spanish"] or "") if tone.hinted else None
        duration_en: float | None = None
        duration_es: float | None = None
        if with_duration:
            duration_en = bundle.audio_cache.duration(*self.english_audio(entry))
            if has_spanish:
                duration_es = bundle.audio_cache.duration(
                    f"es:{entry['key']}", bundle.clip_path(path)
                )
        return {
            "path": path,
            "key": entry["key"],
            "group": entry["group"],
            # The layer that owns the path (plan/261103-1304/D9), and the
            # rebuild command while its stale build keeps it read-only (D10).
            "layer": bundle.layer,
            "read_only": self.read_only(entry),
            "english": entry["english"],
            # Other words a mod gives this recording, which may be what the
            # actor says (tools/voice/ui/catalog.py#mod_english).
            "mod_english": entry.get("mod_english") or [],
            "spanish": entry["spanish"],
            "sources": entry["sources"],
            # The table that gives a line no record plays its text, or None
            # (tools/voice/ui/catalog.py#build).
            "unscripted": entry.get("unscripted"),
            # The video a video line plays in, its number and bounds, or None
            # (tools/voice/ui/catalog.py#video_entries).
            "video": entry.get("video"),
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
            # A person's recording, not a generated take (store.ACTOR_TOOL).
            "actor": has_spanish and made.get("tool") == store.ACTOR_TOOL,
            "voice_id": made_voice_id,
            "voice_name": made_voice_name,
            "voice_stale": voice_stale(has_spanish, entry["spanish"] or "", source_text),
            "generated_text": generated_text if isinstance(generated_text, str) else None,
            # A recording was made with no voice, so it has none to mismatch.
            "voice_mismatch": made.get("tool") != store.ACTOR_TOOL and voice_mismatch(
                has_spanish, made_voice_id, tone.voice.get("voice_id") or None
            ),
            # Each candidate carries `unheard` (the module's `unheard`).
            "candidates": candidates,
            "tone": tone.name,
            "tone_voice_id": tone.voice.get("voice_id") or None,
            "tone_source": tone.source,
            "rule_tone": tones.prefix_tone(path),
            "direction": tone.direction,
            # The text a re-voice starts from when the line keeps hints past
            # its start: the saved hinted text, its hints moved onto the
            # current Spanish; the hints that found no place and the
            # Spanish's own brackets it left out, for the owner to fix
            # (tools/voice/hints.py#transplant). None and [] without one.
            "hinted_text": tone.hinted or None,
            "suggested_text": moved.text if moved else None,
            "unplaced_hints": moved.unplaced if moved else [],
            "dropped_brackets": moved.dropped if moved else [],
            # The character that speaks the line, the line's own pick if
            # any, and why it has none (plan/261109-1221/D3, plan/261109-1221/I2).
            "character": tone.character,
            "character_name": table.name(tone.character) or None,
            "character_choice": tone.chosen or None,
            "voice_error": tone.error or None,
            # The audio tags the owner keeps for the character, to nudge a retake.
            "voice_tags": list(tone.tags),
        }

    # --- tones --------------------------------------------------------------

    def line_tone(self, entry: dict[str, Any],
                  table: characters.Table | None = None,
                  overrides: dict[str, tones.Override] | None = None) -> tones.Tone:
        """Return the tone, character and voice a catalog entry is generated
        with (plan/261023-0940/I4): its own row's character, else its video
        row's, else its group's default (catalog.voice_group,
        plan/261109-1221/D3). A line with no voice resolves with the reason
        in `error`, so a view still lists it and `generate` refuses it alone
        (plan/261109-1221/I2)."""
        try:
            group, missing = catalog.voice_group(entry), ""
        except ValueError as error:
            group, missing = "", str(error)
        return tones.resolve(
            entry["path"], group,
            table if table is not None else self.core().store.characters(),
            overrides if overrides is not None else self.bundle_for(entry).tone_overrides(),
            missing, str(entry.get("character") or ""))

    def set_tone(self, path: str, tone: str) -> dict[str, Any]:
        """Override a line's tone; an empty tone goes back to the prefix rule."""
        entry, bundle = self.writing(path)
        try:
            tones.set_override(bundle.tones_path, entry["path"], tone=tone)
        except ValueError as error:
            raise ApiError(str(error)) from error
        return self.file_json(entry)

    def set_line_character(self, path: str, character: str) -> dict[str, Any]:
        """Make a line speak as another character (plan/261109-1221/D3); an
        empty one goes back to its group's default. A character with no
        voice is refused and the saved choice kept (plan/261109-1221/PO4)."""
        entry, bundle = self.writing(path)
        try:
            tones.set_override(bundle.tones_path, entry["path"], character=character,
                               known=self.core().store.characters())
        except ValueError as error:
            raise ApiError(str(error)) from error
        return self.file_json(entry)

    def set_default(self, key: str, character: str) -> int | None:
        """Make a character a group's default (plan/261109-1221/D1), or
        clear it when `character` is empty. A borrowing bank's lines speak
        as the race bank their file names code (TOOL-0593), so it is refused."""
        if key in catalog.BORROWING_BANKS:
            raise ApiError(f"{key} borrows each line's character from the race bank its file "
                           f"name codes (TOOL-0593); pick a character per line instead")
        try:
            return self.core().store.set_default(
                key, characters.parse_id(character) if character else None)
        except ValueError as error:
            raise ApiError(str(error)) from error

    def group_label(self, key: str) -> str:
        return next((group["label"] for group in self.catalog().groups
                     if group["key"] == key), key)

    def bank_entries(self, key: str) -> list[dict[str, Any]]:
        """The catalog entries of a bank: a group's own, or every line,
        across groups, videos and layers, that speaks as the character a
        character bank key names (plan/261109-1221/D9)."""
        cid = bank_character(key)
        files = self.catalog().files
        if cid is None:
            return [entry for entry in files if entry["group"] == key]
        table = self.core().store.characters()
        overrides = self.tone_overrides()
        return [entry for entry in files
                if self.line_tone(entry, table, overrides).character == cid]

    def save_group_voice(self, key: str, config: dict[str, Any]) -> dict[str, Any] | None:
        """Save a voice as a group's default character's own, one named after
        the group made first when it has none (store.Store.default_for)."""
        try:
            store_ = self.core().store
            store_.set_group_voice(key, config, self.group_label(key))
        except ValueError as error:
            raise ApiError(str(error)) from error
        return self.character_json(store_.characters().groups[key])

    def character_json(self, cid: int | None,
                       table: characters.Table | None = None) -> dict[str, Any] | None:
        """A character as the API shows it: its id, slug and entry as
        stored, whether it has a voice to speak with, and the ids of the
        characters that borrow its voice (plan/261109-1221/D12); None for
        none."""
        table = table if table is not None else self.core().store.characters()
        config = table.characters.get(cid) if cid is not None else None
        if config is None or cid is None:
            return None
        return {**config, "id": cid, "name": table.name(cid),
                "slug": characters.slug(table.name(cid)),
                "has_voice": characters.has_voice(table, cid),
                "borrowers": characters.borrowers(table, cid)}

    def characters_json(self, counts: dict[int, dict[str, int]] | None = None
                        ) -> list[dict[str, Any]]:
        """Every character, by name (plan/261109-1221/D9), each with its
        line counts (`Handler.line_counts`) when `counts` is given."""
        table = self.core().store.characters()
        found = [self.character_json(cid, table) for cid in table.characters]
        listed = sorted((item for item in found if item is not None),
                        key=lambda item: (str(item["name"]).casefold(), item["id"]))
        if counts is not None:
            for item in listed:
                item["counts"] = counts.get(item["id"]) or new_counts()
        return listed

    def character_change(self, change: Callable[[], Any]) -> dict[str, Any]:
        """Run a store change to a character, and return the character list
        as it now stands; a refused change is a 400 (plan/261109-1221/PO4)."""
        try:
            change()
        except ValueError as error:
            raise ApiError(str(error)) from error
        return {"characters": self.characters_json()}

    # --- generation -------------------------------------------------------

    def generate(
        self, path: str, text: str | None = None, direction: str | None = None
    ) -> dict[str, Any]:
        """Synthesize one candidate for a voice file and normalize it.

        The line's tone and character (tools/voice/tones.py) pick the voice,
        model and settings. `direction` is the line's own direction (audio tags sent
        ahead of it): None keeps the saved one and "" clears it; a line with
        none is sent with no tags (TOOL-0527). A changed one is saved as the
        line's override, so a retake and the next batch agree
        (plan/261023-0940/D3). The metadata keeps the direction apart from
        `text`, so staleness still compares the words alone.

        The words sent are respelled by the layer's pronunciation table
        (tools/voice/pronounce.py); `text` keeps the words and `sent` the
        respelled ones (plan/261029-0945/I1).

        A line of a bank in `catalog.BORROWING_BANKS` is normalized through
        the vampire effect, noted in its `note` (TOOL-0593), whichever voice
        speaks it (plan/261109-1221/D8); a line whose character has an
        `effect` goes through that too, kept in its `effect` (`line_effects`).
        """
        entry, bundle = self.writing(path)
        real_path = entry["path"]
        tone = self.line_tone(entry)
        if tone.error:
            raise ApiError(tone.error, status=400)
        config = tone.voice
        spoken = catalog.spoken_text((text if text is not None else entry["spanish"]) or "")
        # With no text from the owner, the line's saved hints go back into
        # its Spanish (TOOL-0605), so a group job keeps them as the text box
        # does; when one cannot be placed, the bare Spanish goes and the
        # take says what it left out.
        left_out: list[str] = []
        if text is None and tone.hinted:
            moved = hints.transplant(tone.hinted, spoken)
            if moved.unplaced or moved.dropped:
                left_out = [tone.hinted[start:end]
                            for start, end in hints.hint_spans(tone.hinted, spoken)]
            else:
                spoken = moved.text
        spoken = spoken.strip()
        if not spoken:
            raise ApiError(f"no Spanish text for {real_path}", status=400)
        settings: dict[str, Any] = {**store.DEFAULT_SETTINGS, **dict(config.get("settings") or {})}
        model_id = str(config.get("model_id") or eleven.DEFAULT_MODEL)
        direction = tone.direction if direction is None else tones.plain_direction(direction)
        respelled = bundle.pronunciations.respell(spoken)
        try:
            sent = eleven.directed_text(direction, respelled, model_id)
        except ValueError as error:
            raise ApiError(str(error), status=400) from error
        if direction != tone.direction:
            tones.set_override(bundle.tones_path, real_path, direction=direction)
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
        if left_out:
            meta["hints_left_out"] = left_out
        if language:
            meta["language_code"] = language
        borrowed = entry["group"] in catalog.BORROWING_BANKS
        if borrowed:
            meta["note"] = f"Vampire effect (TOOL-0593): {catalog.BORROWED_EFFECT}."
        own = tone.effect
        if own:
            meta["effect"] = own
        bundle.store.write_candidate(real_path, candidate_id, payload, meta)
        raw_path, normalized, meta_path = bundle.store.candidate_files(real_path, candidate_id)
        # A video line's take, too, is brought to its English's loudness;
        # the build sets the video's voice level itself (tools/video/build.py).
        target = bundle.audio_cache.loudness(*self.english_audio(entry))
        # The raw file keeps ElevenLabs' take; the normalized one is made
        # from it through the line's effects.
        make_take(raw_path, normalized, target, line_effects(entry, own))
        bundle.audio_cache.save()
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
        """Concatenate the chosen English files into one voice-cloning sample.
        A character's sample takes only lines that speak as it now: a page
        may still show a line just moved to another (plan/261109-1221/D10)."""
        core = self.core()
        entries = [self.entry(path) for path in paths]
        if bank_character(group_key) is not None:
            own = {entry["path"] for entry in self.bank_entries(group_key)}
            strays = [entry["path"] for entry in entries if entry["path"] not in own]
            if strays:
                raise ApiError(f"not lines of {group_key}: {', '.join(strays)}")
        total = 0.0
        for entry in entries:
            measured = core.audio_cache.duration(*self.english_audio(entry))
            total += measured or 0.0
        core.audio_cache.save()
        check_sample_limits(len(entries), total)
        sources = [self.english_audio(entry)[1] for entry in entries]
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
        destination = core.store.write_sample(group_key, sample_id, meta)
        try:
            audio.concat_with_gaps(sources, destination, audio.GAP_SECONDS)
        except (RuntimeError, ValueError) as error:
            core.store.delete_sample(group_key, sample_id)
            raise ApiError(str(error), status=500) from error
        duration = audio.probe_duration(destination)
        meta["duration"] = duration
        core.store.write_sample(group_key, sample_id, meta)
        return {"sample": sample_id, "duration": duration, "paths": real_paths}

    def create_voice(
        self,
        group_key: str,
        sample_id: str,
        name: str,
        description: str = "",
        remove_background_noise: bool = False,
        character: int | None = None,
        keep: Collection[int] = (),
    ) -> dict[str, Any]:
        """Clone an ElevenLabs voice from a sample of `group_key` and save it
        as `character`'s own voice: by default the character a character
        bank key names, else the group's default character, made and named
        after the group when it has none (plan/261109-1221/D10). Each
        borrower in `keep` keeps the old voice as its own first
        (plan/261109-1221/D12)."""
        name = (name or "").strip()
        if not name:
            raise ApiError("the new voice needs a name")
        core = self.core()
        try:
            core.store.own_characters()  # before the clone spends a voice slot
            if character is None:
                character = bank_character(group_key)
        except ValueError as error:
            raise ApiError(str(error)) from error
        table = core.store.characters()
        if character is None:
            character = table.groups.get(group_key)
        elif character not in table.characters:
            raise ApiError(f"no character {character}", status=404)
        lent = characters.borrowers(table, character) if character is not None else []
        strays = sorted(set(keep) - set(lent))
        if strays:
            raise ApiError(f"character {strays[0]} does not borrow this voice, so it has "
                           f"none to keep")
        mp3, meta_path = core.store.sample_files(group_key, sample_id)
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
        if character is None:
            character = core.store.default_for(group_key, self.group_label(group_key))
        previous = core.store.character(character) or {}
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
        try:
            for borrower in sorted(set(keep)):  # a repeat would fail once detached
                core.store.keep_voice(borrower)
        except ValueError as error:
            raise ApiError(str(error)) from error
        saved = core.store.set_voice(character, config)
        return {
            "character": self.character_json(character),
            "saved": saved,
            "voice": entry,
            "voice_id": created["voice_id"],
            "requires_verification": created["requires_verification"],
        }

    def start_job(self, group_key: str, only_without_spanish: bool) -> str:
        """Queue a background generate-missing run for a bank (`bank_entries`)."""
        self.refresh_core()
        spanish = self.spanish_paths()
        skipped = {path.casefold() for path in self.skipped_paths()}
        paths: list[str] = []
        for entry in self.bank_entries(group_key):
            if self.read_only(entry):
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

    # --- rebuild mods (plan/261104-1610/D2, TOOL-0595) ----------------------

    def read_only_layers(self) -> dict[str, str]:
        """The mod layers whose last verdict is stale (`verify`), each with
        why, in bundle order."""
        self.catalog()  # the first load gives each mod layer a verdict
        with self._rebuild_cv:
            return {layer: why for layer in self.mod_layers()
                    if (why := self._verdicts.get(layer))}

    def stale_layers(self) -> dict[str, dict[str, Any]]:
        """Each stale mod layer's debt, for the sidebar
        (plan/261106-1010/D5): why, and how many clips were published or
        removed since it was last verified current; `at_start` and no count for one not verified
        current since voice-ui started (AR2)."""
        self.catalog()
        found: dict[str, dict[str, Any]] = {}
        with self._rebuild_cv:
            for layer in self.mod_layers():
                why = self._verdicts.get(layer)
                if not why:
                    continue
                since = self._current_at.get(layer)
                found[layer] = {"reason": why,
                                "pending": None if since is None else self._published - since,
                                "at_start": since is None}
        return found

    def rebuilding(self) -> bool:
        """Whether a rebuild job is going."""
        job = self.rebuild_job
        return job is not None and job.snapshot()["running"]

    def mod_layers(self) -> list[str]:
        """The mod layers voice-ui lists, in bundle order."""
        return [name for name, bundle in self.bundles.items() if bundle.mod]

    def start_rebuild(self) -> RebuildJob:
        """Queue a rebuild of the stale mod layers on the rebuild worker
        ("Rebuild mods", the only start of one in voice-ui,
        plan/261106-1010/D1), or return the one running or queued: a second
        click never starts a second build."""
        layers = list(self.verify(reload=False))
        with self._rebuild_cv:
            job = self._queued_job or self.rebuild_job
            if job is not None and job.snapshot()["running"]:
                return job
            job = RebuildJob(uuid.uuid4().hex[:12], layers, on_change=self.changed)
            self.rebuild_job = self._queued_job = job
            self.jobs[job.id] = job
            self._wake()
        return job

    def _ticket(self) -> tuple[int, int]:
        """A ticket for a check about to read the records, and the count of
        publishes it covers: each landed before it reads."""
        with self._rebuild_cv:
            self._tickets += 1
            return self._tickets, self._published

    def _count_publish(self) -> None:
        """Count a clip published or removed toward each stale layer's
        pending count: only that changes core's clips or twin paths, which
        is what stales a mod (plan/261106-1010/D5). A retake, a direction or
        a mark does not count."""
        with self._rebuild_cv:
            self._published += 1

    def _record(self, verdicts: dict[str, str | None], ticket: int, finished: int,
                loaded: bool = False) -> None:
        """Keep the verdicts of the check that took `ticket` with `finished`
        publishes counted, or of the load that listed those layers (`loaded`).
        A verdict older than the one kept is dropped; a current one resets
        its layer's pending count (plan/261106-1010/I7)."""
        with self._rebuild_cv:
            for layer, why in verdicts.items():
                if why is not None:
                    self._stale_ticket[layer] = max(self._stale_ticket.get(layer, 0), ticket)
                if loaded:
                    self._load_ticket[layer] = ticket
                if ticket < self._verdict_ticket.get(layer, 0):
                    continue
                self._verdict_ticket[layer] = ticket
                self._verdicts[layer] = why
                if why is None:
                    self._current_at[layer] = finished
        self.changed()

    def _needs_reload(self, layer: str) -> bool:
        """Whether a current layer's catalog came from a load no newer than
        a verdict that found it stale, so it may list old lines."""
        with self._rebuild_cv:
            return (layer in self._verdicts and self._verdicts[layer] is None
                    and self._load_ticket.get(layer, 0) <= self._stale_ticket.get(layer, 0))

    def verify(self, layers: Collection[str] | None = None,
               reload: bool = True) -> dict[str, str]:
        """Check which mod layers of `layers`, every one by default, are
        stale now (tools/voice/rebuild.py#why_stale: it reads the records,
        builds nothing) and keep the verdict; return the stale ones with
        why. With `reload`, a current layer whose catalog may list old
        lines is read again on the rebuild worker, so no request waits."""
        chosen = self.mod_layers() if layers is None else list(layers)
        if not chosen:
            return {}
        ticket, finished = self._ticket()
        with self._rebuild_cv:
            self._checks += 1
        try:
            found = mod_rebuild.why_stale(self.layout, chosen)
        finally:
            with self._rebuild_cv:
                self._checks -= 1
        self._record({layer: found.get(layer) for layer in chosen}, ticket, finished)
        wanted = {layer for layer in chosen if reload and self._needs_reload(layer)}
        if wanted:
            with self._rebuild_cv:
                self._reload_wanted |= wanted
                self._wake()
        return found

    @contextmanager
    def write(self) -> Iterator[None]:
        """Around a request that may write a layer's input: once it ends,
        check the mod layers (`verify`), before
        the handler sends its answer (`Handler.write_request`), so a page
        that has the answer reads which layers it staled
        (plan/261106-1010/I4). It starts no rebuild (I1)."""
        with self._rebuild_cv:
            self._writes += 1
            self._begun += 1
        try:
            yield
        finally:
            with self._rebuild_cv:
                self._writes -= 1
            try:
                self.verify()
            except Exception as failed:  # report, never fail the write
                print(f"{self.tool}: checking the mod layers failed: {failed}",
                      file=sys.stderr, flush=True)
            self.changed()

    def _wake(self) -> None:
        """Start the rebuild worker once and wake it; `_rebuild_cv` held."""
        if self._worker is None:
            self._worker = threading.Thread(target=self._rebuild_loop, daemon=True)
            self._worker.start()
        self._rebuild_cv.notify_all()
        self.changed()

    def _rebuild_loop(self) -> None:
        """The rebuild worker, one task at a time: a click's job
        (`_run_rebuild`), or reading again the current layers whose catalog
        may list old lines (`verify`)."""
        while True:
            with self._rebuild_cv:
                self._rebuild_cv.wait_for(
                    lambda: self._queued_job is not None or bool(self._reload_wanted))
                job, self._queued_job = self._queued_job, None
                wanted, self._reload_wanted = self._reload_wanted, set()
                self._checks += 1
            self.changed()
            try:
                if job is not None:
                    self._run_rebuild(job)  # reloads every layer that needs it
                elif wanted := {layer for layer in wanted if self._needs_reload(layer)}:
                    self.catalog(reload=True, layers=wanted)
            except Exception as failed:  # report, never kill the worker
                print(f"{self.tool}: reloading the mod layers failed: {failed}",
                      file=sys.stderr, flush=True)
            finally:
                with self._rebuild_cv:
                    self._checks -= 1
                self.changed()

    def rebuild_json(self) -> dict[str, Any]:
        """GET /api/rebuild: the read-only mod layers with why, each one's
        debt (`stale_layers`), the last rebuild job, and whether a check or
        a reload runs; the page follows it (web/src/rebuild.js)."""
        with self._rebuild_cv:
            checking = bool(self._checks or self._reload_wanted or self._queued_job)
        job = self.rebuild_job
        return {"read_only": self.read_only_layers(),
                "stale": self.stale_layers(),
                "job": job.snapshot() if job is not None else None,
                "checking": checking}

    def changed(self) -> None:
        """Tell the event streams the rebuild status may have moved
        (Handler.stream_rebuild); safe with `_rebuild_cv` held."""
        with self._events:
            self._version += 1
            self._events.notify_all()

    def wait_changed(self, seen: int | None, timeout: float) -> int:
        """The rebuild status's version once it differs from `seen`, or
        after `timeout` seconds, whichever is first."""
        with self._events:
            self._events.wait_for(lambda: self._version != seen, timeout)
            return self._version

    @contextmanager
    def streaming(self) -> Iterator[None]:
        """Count an open event stream for as long as the block runs."""
        with self._events:
            self.streams += 1
        try:
            yield
        finally:
            with self._events:
                self.streams -= 1

    def _run_rebuild(self, job: RebuildJob) -> None:
        """Rebuild every stale mod layer (tools/voice/rebuild.py#rebuild,
        which holds the voice tools' lock), check them all again and reload
        each one now current whose catalog may list old lines, so its lines
        are writable once its record vouches for them (plan/261106-1010/I5).
        A layer rebuilt before a step that failed is current, so it is
        reloaded too. The build holds no catalog lock: core's lines stay
        usable. A failure keeps the build's error.

        A layer that went stale during the build (`StillStale`) while a
        write ran is no failure: the job is `superseded`, the layer stays
        read-only and no pass follows (D7). One with no write behind it
        (an input changed outside voice-ui) is reported."""
        with self._rebuild_cv:
            begun, writing = self._begun, self._writes
        error: str | None = None
        rebuilt: list[str] = []
        try:
            rebuilt = mod_rebuild.rebuild(self.layout, self.mod_layers(), note=job.note,
                                          progress=job.step)
        except mod_rebuild.StillStale as failed:
            with self._rebuild_cv:
                written = bool(writing) or self._begun != begun
            if written:
                job.note(f"{', '.join(failed.layers)} went stale again: a write landed "
                         f"during the build; use Rebuild mods again")
                with job.lock:
                    job.superseded = True
            else:
                error = str(failed)
        except mod_rebuild.RebuildError as failed:
            error = str(failed)
        except Exception as failed:  # report, never kill the server
            error = f"{type(failed).__name__}: {failed}"
        try:
            self.verify(reload=False)
            wanted = {layer for layer in self.mod_layers() if self._needs_reload(layer)}
            if wanted:
                self.catalog(reload=True, layers=wanted)
        except Exception as failed:
            error = "\n".join(filter(None, [error, f"reloading the catalog: {failed}"]))
        if error:
            print(f"{self.tool}: rebuild mods failed: {error}", file=sys.stderr, flush=True)
        with job.lock:
            job.rebuilt = rebuilt
            job.error = error
            job.running = False
        self.changed()

    def promote(self, path: str, candidate_id: str) -> dict[str, Any]:
        """Publish a candidate as the Spanish voice file and record its
        provenance. Only the owner promotes, by ear, so the clip is
        `approved` and stamped reviewed (TOOL-0528); the candidate's checks
        and suspects come along with the rest of its metadata. The take's
        direction and hinted text become the line's, cleared if it had none,
        so the next take starts from the promoted tags and hints
        (tools/voice/clips.py#restore_take)."""
        entry, bundle = self.writing(path)
        real_path = entry["path"]
        _raw, normalized, meta_path = bundle.store.candidate_files(real_path, candidate_id)
        if not normalized.is_file():
            raise ApiError(f"candidate {candidate_id} of {real_path} has no audio", status=404)
        meta = store.read_json(meta_path, {})
        refuse_over_actor(real_path, bundle.store.provenance_for(real_path))
        twin_of = entry.get("twin_of")
        if twin_of:
            refuse_split_twins(entry)
        if entry.get("video"):
            self.refuse_video_overrun(entry, meta.get("duration") or
                                      audio.probe_duration(normalized))
        bundle.store.promote(real_path, candidate_id, bundle.clip_path(real_path))
        record = {key: value for key, value in meta.items() if key != "created"}
        record.setdefault("source_text", entry["spanish"] or "")
        record["candidate"] = candidate_id
        record["promoted"] = store.now_stamp()
        record["review"] = store.REVIEW_APPROVED
        record[store.REVIEWED] = record["promoted"]
        bundle.store.set_provenance(real_path, record)
        clips.restore_take(bundle.tones_path, real_path, record)
        bundle.audio_cache.put(f"es:{entry['key']}", duration=meta.get("duration") or 0.0)
        if twin_of and not bundle.mod:
            # The twins now have a clip of their own: move them onto it
            # (DEC-0399(3)). A mod layer's build moves its own
            # (tools/mods/generate.py#Generator.split).
            clips.move_twins(bundle.voiced_lines(), twin_of, own=True)
        self._count_publish()
        self.run_voice_progress()
        return self.file_json(entry)

    def install_recording(self, path: str, source: Path) -> dict[str, Any]:
        """Publish an actor's recording as the line's Spanish clip: brought
        to the English file's loudness in the clips' format, with no effect,
        and recorded as `store.ACTOR_TOOL`, approved, saying the line's
        current text. It replaces a generated clip or another recording;
        the owner checks by ear that it says the line."""
        if not source.is_file():
            raise ApiError(f"no recording at {source}", status=404)
        entry, bundle = self.writing(path)
        real_path = entry["path"]
        spanish = (entry["spanish"] or "").strip()
        if not spanish:
            raise ApiError(f"{real_path} has no Spanish text for a recording to say", status=409)
        twin_of = entry.get("twin_of")
        if twin_of:
            refuse_split_twins(entry)
        target = bundle.audio_cache.loudness(*self.english_audio(entry))
        destination = bundle.clip_path(real_path)
        with tempfile.TemporaryDirectory(prefix="voice-actor-") as work:
            made = Path(work) / "clip.mp3"
            audio.normalize(source, made, target)
            duration = audio.probe_duration(made)
            if entry.get("video"):
                self.refuse_video_overrun(entry, duration)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with made.open("rb") as clip, atomic_binary(destination) as out:
                out.write(clip.read())
        stamp = store.now_stamp()
        record: dict[str, Any] = {
            "tool": store.ACTOR_TOOL, "review": store.REVIEW_APPROVED, store.REVIEWED: stamp,
            "promoted": stamp, "text": spanish, "source_text": spanish,
            "loudness_target": target}
        if duration is not None:
            record["duration"] = duration
        bundle.store.set_provenance(real_path, record)
        bundle.audio_cache.put(f"es:{entry['key']}", duration=duration or 0.0)
        bundle.audio_cache.save()
        if twin_of and not bundle.mod:
            clips.move_twins(bundle.voiced_lines(), twin_of, own=True)
        self._count_publish()
        self.run_voice_progress()
        return self.file_json(entry)

    def refuse_video_overrun(self, entry: dict[str, Any], take: float | None) -> None:
        """Refuse a video line's take that runs past the next line's start
        or the video's end, by the build's own rule
        (tools/video/build.py#overruns), so a promote never leaves a video
        the build refuses. A length that cannot be read is left to the
        build."""
        video = entry["video"]
        start, end, where = video["start"] or 0.0, video["end"], "the next line's start"
        if end is None:
            end = audio.probe_duration(catalog.video_original(self.vo_root, video))
            where = "the video's end"
        if take is None or end is None:
            return
        if start + take > end + video_build.SLACK:
            raise ApiError(f"{entry['path']}: this take ends at {start + take:.2f} s, past "
                           f"{where} ({end:.2f} s); promote a shorter take", status=409)

    def accept_current_text(self, path: str) -> dict[str, Any]:
        """Acknowledge that existing audio still represents the current line."""
        entry, bundle = self.writing(path)
        real_path = entry["path"]
        if not bundle.clip_path(real_path).is_file():
            raise ApiError(f"no Spanish audio to keep for {real_path}", status=409)
        made = bundle.store.provenance_for(real_path)
        if made is None or not isinstance(made.get("text"), str):
            raise ApiError(f"no generated-text provenance for {real_path}", status=409)
        made["source_text"] = entry["spanish"] or ""
        bundle.store.set_provenance(real_path, made)
        return self.file_json(entry)

    # --- review (TOOL-0528, plan/261023-0940/D6, D12) ----------------------

    def review_queue(self) -> list[dict[str, Any]]:
        """The lines that wait for the owner, derived on every call: each
        line with an unheard candidate (the module's `unheard`), each stale
        clip, and each tool's no-speech mark whose review says `auto`.
        Suspects first, then by bank; within a bank core's lines before a
        mod layer's, then by tone and path. A core publish stales the mods
        until Rebuild mods (TOOL-0595), so a bank's mod cards come at the
        end of its core run, a natural point to click. A voice mismatch is
        a flag in the group view, not a reason to queue."""
        spanish = self.spanish_paths()
        with_candidates = self.candidate_paths()
        provenance = self.provenance()
        table = self.core().store.characters()
        overrides = self.tone_overrides()
        queue: list[dict[str, Any]] = []
        for entry in self.catalog().files:
            path = entry["path"]
            folded = path.casefold()
            made = provenance.get(path)
            made = made if isinstance(made, dict) else {}
            if made.get("tool") == store.SKIP_TOOL:
                if made.get("review") == store.REVIEW_AUTO:
                    tone = self.line_tone(entry, table, overrides)
                    queue.append({
                        "path": path,
                        "group": entry["group"],
                        "layer": self.bundle_for(entry).layer,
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
            waiting = (unheard(self.bundle_for(entry).store.candidates(path), made, has_spanish)
                       if folded in with_candidates else [])
            if not stale and not waiting:
                continue
            tone = self.line_tone(entry, table, overrides)
            queue.append({
                "path": path,
                "group": entry["group"],
                "layer": self.bundle_for(entry).layer,
                "kind": "clip",
                "tone": tone.name,
                "has_spanish": has_spanish,
                "stale": stale,
                "unheard": len(waiting),
                "suspect": suspects(waiting),
            })
        root = self.core().layer
        queue.sort(key=lambda item: (not item["suspect"], item["group"], item["layer"] != root,
                                     tones.TONES.index(item["tone"]), item["path"]))
        return queue

    def keep(self, path: str) -> dict[str, Any]:
        """Keep what a line has. For a tool's no-speech mark, record that the
        owner keeps the mark. For a clip, record that the owner keeps it over
        the takes made since (they no longer queue it), and a stale clip
        takes the line's current text as its source, as keeping the text
        does. Nothing new is published."""
        entry, bundle = self.writing(path)
        real_path = entry["path"]
        mark = bundle.store.provenance_for(real_path)
        if mark is not None and mark.get("tool") == store.SKIP_TOOL:
            if mark.get("review") != store.REVIEW_AUTO:
                raise ApiError(f"{real_path}'s no-speech mark is already the owner's",
                               status=409)
            mark["review"] = store.REVIEW_APPROVED
            mark[store.REVIEWED] = store.now_stamp()
            bundle.store.set_provenance(real_path, mark)
            self.run_voice_progress()
            return self.file_json(entry)
        if not bundle.clip_path(real_path).is_file():
            raise ApiError(f"no Spanish audio to keep for {real_path}; use a take", status=409)
        made = bundle.store.provenance_for(real_path)
        if made is None or made.get("tool") not in store.CLIP_TOOLS:
            raise ApiError(f"no clip provenance for {real_path}", status=409)
        made["review"] = store.REVIEW_APPROVED
        made[store.REVIEWED] = store.now_stamp()
        if voice_stale(True, entry["spanish"] or "", made.get("source_text", made.get("text"))):
            made["source_text"] = entry["spanish"] or ""
        bundle.store.set_provenance(real_path, made)
        self.run_voice_progress()
        return self.file_json(entry)

    def review_history(self, limit: int = REVIEW_HISTORY) -> list[dict[str, Any]]:
        """The owner's latest review decisions, newest first: each clip or mark
        whose provenance carries a review stamp, in the queue's item shape."""
        self.catalog()
        provenance = self.provenance()
        table = self.core().store.characters()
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
            tone = self.line_tone(entry, table, overrides)
            history.append({
                "path": path,
                "group": entry["group"],
                "layer": self.bundle_for(entry).layer,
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
        entry, bundle = self.writing(path)
        real_path = entry["path"]
        made = bundle.store.provenance_for(real_path)
        if made is None or not made.get(store.REVIEWED):
            raise ApiError(f"{real_path} has no review decision to reopen", status=409)
        if made.get("tool") != store.SKIP_TOOL:
            raise ApiError(f"{real_path} is a clip; reopen it on the review card", status=409)
        made["review"] = store.REVIEW_AUTO
        del made[store.REVIEWED]
        bundle.store.set_provenance(real_path, made)
        self.run_voice_progress()
        return self.file_json(entry)

    def voice_mark(self, path: str) -> dict[str, Any]:
        """Turn down a tool's no-speech mark: drop it and make one candidate
        of the line. The line stays in the queue for the owner to use a
        take, and with a candidate (later a clip) no fill marks it again."""
        entry, bundle = self.writing(path)
        real_path = entry["path"]
        mark = bundle.store.provenance_for(real_path)
        if (mark is None or mark.get("tool") != store.SKIP_TOOL
                or mark.get("review") != store.REVIEW_AUTO):
            raise ApiError(f"{real_path} has no no-speech mark awaiting review", status=409)
        bundle.store.unmark_skip(real_path)
        try:
            self.generate(real_path)
        except (ApiError, eleven.ElevenError, RuntimeError, OSError):
            bundle.store.set_provenance(real_path, mark)
            raise
        self.run_voice_progress()
        return self.file_json(entry)

    def clip_to_no_speech(self, path: str, reason: str | None) -> dict[str, Any]:
        """Replace a clip with a no-speech mark: the line keeps its English audio."""
        entry, bundle = self.writing(path)
        refuse_video_mark(entry)
        refuse_over_actor(entry["path"], bundle.store.provenance_for(entry["path"]))
        clips.drop(entry["path"], bundle.voiced_lines(), bundle.spanish_root,
                   bundle.store, bundle.audio_cache, tones_path=bundle.tones_path)
        bundle.audio_cache.save()
        self.mark_skip(entry["path"], reason)
        mark = bundle.store.provenance_for(entry["path"]) or {}
        mark[store.REVIEWED] = mark.get("marked") or store.now_stamp()
        bundle.store.set_provenance(entry["path"], mark)
        return self.file_json(entry)

    def remove_spanish(self, path: str) -> dict[str, Any]:
        """Delete a Spanish voice file and forget how it was made: the file,
        its provenance, the take it was promoted from and its cached length
        (tools/voice/clips.py#drop). A video line has no record or twin, so
        its clip in the video part goes alone, and its video keeps the
        original until it is voiced again (plan/261107-1250/D7)."""
        entry, bundle = self.writing(path)
        if entry.get("video"):
            real_path = entry["path"]
            bundle.clip_path(real_path).unlink(missing_ok=True)
            made = bundle.store.provenance_for(real_path) or {}
            clips.restore_take(bundle.tones_path, real_path, made)
            if store.is_candidate_id(str(made.get("candidate") or "")):
                bundle.store.delete_candidate(real_path, str(made["candidate"]))
            bundle.store.drop_provenance(real_path)
            bundle.audio_cache.drop(f"es:{entry['key']}")
        else:
            clips.drop(entry["path"], bundle.voiced_lines(), bundle.spanish_root,
                       bundle.store, bundle.audio_cache, tones_path=bundle.tones_path)
        bundle.audio_cache.save()
        self._count_publish()
        self.run_voice_progress()
        return self.file_json(entry)

    def mark_skip(self, path: str, reason: str | None) -> dict[str, Any]:
        """Mark a file as having no spoken words, so it needs no Spanish override."""
        entry, bundle = self.writing(path)
        refuse_video_mark(entry)
        try:
            bundle.store.mark_skip(
                entry["path"], reason or store.DEFAULT_SKIP_REASON,
                bundle.clip_path(entry["path"])
            )
        except store.SkipConflict as error:
            raise ApiError(str(error), status=409) from error
        self.run_voice_progress()
        return self.file_json(entry)

    def unmark_skip(self, path: str) -> dict[str, Any]:
        """Drop a file's no-speech mark."""
        entry, bundle = self.writing(path)
        if not bundle.store.unmark_skip(entry["path"]):
            raise ApiError(f"{entry['path']} is not marked as no speech", status=404)
        self.run_voice_progress()
        return self.file_json(entry)

    def skip_group(self, group_key: str, reason: str | None, grunts: bool = False) -> int:
        """Mark every textless file of a bank (`bank_entries`) that has no
        Spanish audio, or with `grunts` every grunt candidate (the owner's
        one click for a bank, plan/261023-0940/D4); return the count. The
        bank's mod layers are checked first, as one line's write checks its
        own (`writing`)."""
        self.verify({self.bundle_for(entry).layer for entry in self.bank_entries(group_key)
                     if self.bundle_for(entry).mod})
        spanish = self.spanish_paths()
        marked = 0
        # read again: a check may have reloaded a layer's lines
        for entry in self.bank_entries(group_key):
            if entry.get("video"):
                continue
            if grunts:
                if not catalog.grunt_candidate(entry):
                    continue
            elif (entry["english"] or "").strip() or (entry["spanish"] or "").strip():
                continue
            path = entry["path"]
            # Each mark is the line's own, in its layer (plan/261103-1304/D10);
            # a stale layer's lines are left as they are.
            if self.read_only(entry):
                continue
            bundle = self.writer(entry)
            if path.casefold() in spanish or bundle.store.is_skipped(path):
                continue
            default = store.GRUNT_SKIP_REASON if grunts else store.DEFAULT_SKIP_REASON
            bundle.store.mark_skip(path, reason or default, bundle.clip_path(path))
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
            for bundle, owned in self.partition(entries):
                bundle.audio_cache.warm_durations(
                    duration_sources(owned, spanish, self.english_audio, bundle))

    def run_voice_progress(self) -> None:
        """Refresh the README progress bar: on the server's own thread when
        main started one, so a click never waits on it, else at once."""
        if self.progress_worker is not None:
            self.progress_worker.request()
        else:
            self.redraw_progress()

    def redraw_progress(self) -> None:
        """Redraw the README progress bar the way the justfile recipe does;
        the bar is the root layer's (plan/261103-1304/D8)."""
        core = self.core()
        command = [
            sys.executable,
            "-m",
            "tools.voice.voice_progress",
            str(self.vo_root),
            "--layer",
            core.layer,
            "--provenance",
            str(core.store.provenance_path),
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

    def stream_rebuild(self) -> None:
        """GET /api/rebuild/events: the rebuild status (State.rebuild_json)
        as server-sent events, one when the stream opens and one each time
        it changes, with a keep-alive comment after `STREAM_KEEPALIVE` idle
        seconds. The page holds one stream instead of polling
        (web/src/rebuild.js); it ends when the page goes away, which the
        next write finds out."""
        state = self.state
        self.send_response(200)
        self.send_header("content-type", "text/event-stream; charset=utf-8")
        self.send_header("cache-control", "no-store")
        self.end_headers()
        self.close_connection = True  # no length: the stream ends the connection
        seen: int | None = None
        last = ""
        with state.streaming():
            try:
                while True:
                    version = state.wait_changed(seen, STREAM_KEEPALIVE)
                    if version == seen:
                        self.wfile.write(b": keep-alive\n\n")
                    else:
                        seen = version
                        shown = json.dumps(state.rebuild_json(), ensure_ascii=False)
                        if shown != last:
                            last = shown
                            self.wfile.write(f"data: {shown}\n\n".encode("utf-8"))
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, TimeoutError):
                return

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
        self.write_request(self.route_put)

    def do_POST(self) -> None:
        """Serve generation, jobs and promotion."""
        if self.segments()[0][:2] in (["api", "rebuild"], ["api", "jobs"]):
            self.dispatch(self.route_post)  # a rebuild's or a job's control writes no line
        else:
            self.write_request(self.route_post)

    def do_DELETE(self) -> None:
        """Serve candidate and Spanish audio removal."""
        self.write_request(self.route_delete)

    def write_request(self, route: Any) -> None:
        """Run a route that may write inside `State.write`, its answer held
        until the check that follows it is done, so a page that has the
        answer reads the rebuild status it left (plan/261106-1010/I4)."""
        sent, self.wfile = self.wfile, io.BytesIO()
        held = self.wfile
        try:
            with self.state.write():
                self.dispatch(route)
        finally:
            self.wfile = sent
            try:
                sent.write(held.getvalue())
            except (BrokenPipeError, ConnectionResetError):
                pass

    def dispatch(self, route: Any) -> None:
        """Run a route and turn any failure into the JSON error shape."""
        try:
            route()
        except ApiError as error:
            self.send_error_json(str(error), error.status)
        except eleven.ElevenError as error:
            self.send_error_json(str(error), error.status)
        except lines.StaleBuild as error:
            # A write that reads a mod layer's built records after its build
            # went stale (tools/voice/clips.py#drop): the message names the
            # rebuild.
            self.send_error_json(str(error), HTTPStatus.CONFLICT)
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
                    # the bank's layer filter; a line of the root needs no badge
                    "layers": list(state.bundles),
                    "root_layer": state.core().layer,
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
        if raw == ["characters"]:
            self.send_json(self.characters_json(bool(query.get("counts"))))
            return
        if len(raw) == 2 and raw[0] == "samples":
            key = urllib.parse.unquote(raw[1])
            self.known_bank(key)
            self.send_json(state.core().store.samples(key))
            return
        if len(raw) == 2 and raw[0] == "jobs":
            self.send_json(self.job(raw[1]).snapshot())
            return
        if raw == ["rebuild"]:
            self.send_json(state.rebuild_json())
            return
        if raw == ["rebuild", "events"]:
            self.stream_rebuild()
            return
        if raw == ["review"]:
            self.send_json({"queue": state.review_queue(), "history": state.review_history()})
            return
        if raw == ["file"]:
            entry = state.entry((query.get("path") or [""])[0])
            found = state.file_json(entry)
            found["tag_combos"] = tag_combos(state.catalog().files, state.provenance(),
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
        if len(raw) == 4 and raw[:2] == ["api", "characters"]:
            self.route_character_put(raw[2], raw[3])
            return
        if raw == ["api", "tone"]:
            body = self.body()
            self.send_json(self.state.set_tone(str(body.get("path") or ""),
                                               str(body.get("tone") or "")))
            return
        if raw == ["api", "line-character"]:
            body = self.body()
            self.send_json(self.state.set_line_character(str(body.get("path") or ""),
                                                         str(body.get("character") or "")))
            return
        if len(raw) == 4 and raw[:2] == ["api", "groups"] and raw[3] == "voice":
            key = urllib.parse.unquote(raw[2])
            self.known_group(key)
            self.send_json(self.state.save_group_voice(key, self.body()))
            return
        if len(raw) == 4 and raw[:2] == ["api", "groups"] and raw[3] == "character":
            key = urllib.parse.unquote(raw[2])
            self.known_group(key)
            self.send_json({"character": self.state.set_default(
                key, str(self.body().get("character") or ""))})
            return
        raise ApiError(f"unknown path: {self.path}", status=404)

    def route_character_put(self, raw_id: str, what: str) -> None:
        """PUT /api/characters/<id>/<voice|tags|voice-from|name>: change one
        character's own voice, its tags, the character it borrows from, or
        its name (plan/261109-1221/D9); answer with the character list."""
        state, body = self.state, self.body()
        try:
            cid = characters.parse_id(urllib.parse.unquote(raw_id))
        except ValueError as error:
            raise ApiError(str(error), status=404) from error
        core = state.core().store
        if what == "voice":
            self.send_json(state.character_change(lambda: core.set_voice(cid, body)))
        elif what == "tags":
            tags = body.get("tags")
            if not isinstance(tags, list):
                raise ApiError("tags must be a list of audio tags")
            self.send_json(state.character_change(
                lambda: core.set_tags(cid, [str(tag) for tag in tags])))
        elif what == "voice-from":
            given = str(body.get("from") or "")
            self.send_json(state.character_change(lambda: core.set_voice_from(
                cid, characters.parse_id(given) if given else None)))
        elif what == "name":
            self.send_json(state.character_change(
                lambda: core.rename(cid, str(body.get("name") or ""))))
        else:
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
            self.known_bank(key)
            job_id = state.start_job(key, bool(body.get("only_without_spanish")))
            self.send_json({"job_id": job_id})
            return
        if raw == ["api", "rebuild"]:
            self.send_json({"job_id": state.start_rebuild().id})
            return
        if raw == ["api", "rebuild", "check"]:
            # The page asks when it opens (plan/261106-1010/D2); the check
            # starts no rebuild.
            state.verify()
            self.send_json(state.rebuild_json())
            return
        if len(raw) == 4 and raw[:2] == ["api", "jobs"] and raw[3] == "cancel":
            job = self.job(raw[2])
            if isinstance(job, RebuildJob):
                raise ApiError("a rebuild cannot be cancelled", status=409)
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
            self.known_bank(key)
            reason = body.get("reason")
            marked = state.skip_group(key, str(reason) if reason is not None else None,
                                      grunts=bool(body.get("grunts")))
            self.send_json({"marked": marked})
            return
        if raw == ["api", "samples"]:
            body = self.body()
            key = str(body.get("key") or "")
            self.known_bank(key)
            paths = body.get("paths")
            if not isinstance(paths, list):
                raise ApiError("paths must be a list of voice paths")
            self.send_json(state.build_sample(key, [str(item) for item in paths]))
            return
        if raw == ["api", "voices"]:
            body = self.body()
            key = str(body.get("key") or "")
            self.known_bank(key)
            keep = body.get("keep") or []
            if not isinstance(keep, list):
                raise ApiError("keep must be a list of character ids")
            try:
                kept = [characters.parse_id(item) for item in keep]
            except ValueError as error:
                raise ApiError(str(error)) from error
            self.send_json(
                state.create_voice(
                    key,
                    self.sample_id(body),
                    str(body.get("name") or ""),
                    str(body.get("description") or ""),
                    bool(body.get("remove_background_noise")),
                    keep=kept,
                )
            )
            return
        if raw == ["api", "characters"]:
            # a new character, with no voice yet (plan/261109-1221/D9)
            name = str(self.body().get("name") or "")
            core = state.core().store
            made: list[int] = []
            listed = state.character_change(lambda: made.append(core.create_character(name)))
            self.send_json({**listed, "character": made[0]})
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
            entry, bundle = state.writing(str(body.get("path") or ""))
            bundle.store.delete_candidate(entry["path"], self.candidate_id(body))
            self.send_json(state.file_json(entry))
            return
        if raw == ["api", "candidates", "others"]:
            body = self.body()
            entry, bundle = state.writing(str(body.get("path") or ""))
            bundle.store.delete_other_candidates(entry["path"])
            self.send_json(state.file_json(entry))
            return
        if raw == ["api", "samples"]:
            body = self.body()
            key = str(body.get("key") or "")
            self.known_bank(key)
            state.core().store.delete_sample(key, self.sample_id(body))
            self.send_json(state.core().store.samples(key))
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
                self.send_file(state.english_audio(entry)[1], "audio/mpeg")
            else:
                self.send_file(state.bundle_for(entry).clip_path(entry["path"]),
                               "audio/mpeg")
            return
        if kind == "sample" and len(raw) >= 3:
            sample_id = urllib.parse.unquote(raw[-1])
            key = urllib.parse.unquote("/".join(raw[1:-1]))
            self.known_bank(key)
            try:
                mp3, _meta = state.core().store.sample_files(key, sample_id)
            except ValueError as error:
                raise ApiError(str(error), status=400) from error
            self.send_file(mp3, "audio/mpeg")
            return
        if kind == "training" and len(raw) == 2:
            # The audio a voice was cloned from, as ElevenLabs keeps it, so
            # the owner can judge a clone against its source.
            try:
                mp3 = state.core().store.training_audio(urllib.parse.unquote(raw[1]),
                                                        state.client.training_audio)
            except ValueError as error:
                raise ApiError(str(error), status=400) from error
            self.send_file(mp3, "audio/mpeg")
            return
        if kind == "cand" and len(raw) >= 3:
            candidate_id = urllib.parse.unquote(raw[-1])
            entry = state.entry(urllib.parse.unquote("/".join(raw[1:-1])))
            try:
                _raw, normalized, _meta = state.bundle_for(entry).store.candidate_files(
                    entry["path"], candidate_id)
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

    def job(self, job_id: str) -> Job | RebuildJob:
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

    def known_bank(self, key: str) -> dict[str, str]:
        """Return a bank's key, label and kind: a catalog group's, or a
        character's (`CHARACTER_BANK`); fail for neither."""
        try:
            cid = bank_character(key)
        except ValueError as error:
            raise ApiError(str(error), status=404) from error
        if cid is None:
            return self.known_group(key)
        table = self.state.core().store.characters()
        if cid not in table.characters:
            raise ApiError(f"no character {cid}", status=404)
        return {"key": key, "label": table.name(cid), "kind": "character"}

    def line_counts(self, keyed: Iterator[tuple[Any, dict[str, Any]]]
                    ) -> dict[Any, dict[str, int]]:
        """Count each bank's lines (`new_counts`), given each line with the
        bank it counts in: the sidebar's per group, the character list's
        per character."""
        state = self.state
        spanish = state.spanish_paths()
        candidates = state.candidate_paths()
        skipped = {path.casefold() for path in state.skipped_paths()}
        provenance = state.provenance()
        counts: dict[Any, dict[str, int]] = {}
        for key, entry in keyed:
            row = counts.setdefault(key, new_counts())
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
            if folded not in skipped:
                row["to_voice"] += 1
                if folded in spanish and not stale:
                    row["approved"] += 1
            # What the review queue holds (State.review_queue): a clip that
            # is stale or has a take since, a tool's mark, or a line with
            # no clip and a take.
            waiting = folded in candidates and bool(
                unheard(state.bundle_for(entry).store.candidates(entry["path"]), made,
                        folded in spanish))
            if folded in spanish and (waiting or stale):
                row["clips_to_review"] += 1
            elif folded in skipped and made.get("review") == store.REVIEW_AUTO:
                row["marks_to_review"] += 1
            elif waiting:
                row["takes_to_review"] += 1
        return counts

    def groups_json(self, rebuild: bool) -> list[dict[str, Any]]:
        """Return the sidebar list with its counts."""
        state = self.state
        if not rebuild:
            state.refresh_core()
        built = state.catalog(rebuild=rebuild)
        table = state.core().store.characters()
        counts = self.line_counts((entry["group"], entry) for entry in built.files)
        return [
            {
                "key": group["key"],
                "label": group["label"],
                "kind": group["kind"],
                **(counts.get(group["key"]) or new_counts()),
                # the group's default character (plan/261109-1221/D1)
                "character": table.groups.get(group["key"]),
            }
            for group in built.groups
        ]

    def characters_json(self, counted: bool) -> list[dict[str, Any]]:
        """Every character (State.characters_json), with each one's line
        counts when `counted`, for the character list (plan/261109-1221/D9)."""
        state = self.state
        if not counted:
            return state.characters_json()
        state.refresh_core()
        table = state.core().store.characters()
        overrides = state.tone_overrides()
        return state.characters_json(self.line_counts(
            (state.line_tone(entry, table, overrides).character, entry)
            for entry in state.catalog().files))

    def group_json(self, key: str) -> dict[str, Any]:
        """Return one bank with all of its files: a group's, or a
        character's lines across groups, videos and layers
        (plan/261109-1221/D9)."""
        state = self.state
        state.refresh_core()
        group = self.known_bank(key)
        cid = bank_character(key)
        entries = state.bank_entries(key)
        spanish = state.spanish_paths()
        owned = state.partition(entries)
        for bundle, mine in owned:
            bundle.audio_cache.warm_durations(
                duration_sources(mine, spanish, state.english_audio, bundle))
        table = state.core().store.characters()
        overrides = state.tone_overrides()
        files = [state.file_json(entry, spanish=spanish, table=table, overrides=overrides)
                 for entry in entries]
        for bundle, _mine in owned:
            bundle.audio_cache.save()
        return {
            "key": key,
            "label": group["label"],
            "kind": group["kind"],
            # the group's default character, or the page's own, whose voice
            # the panel edits (plan/261109-1221/D9)
            "character": state.character_json(table.groups.get(key) if cid is None else cid,
                                               table),
            "borrowing": key in catalog.BORROWING_BANKS,
            "skipped": sum(1 for entry in files if entry["skipped"]),
            "mismatched": sum(1 for entry in files if entry["voice_mismatch"]),
            "stale": sum(1 for entry in files if entry["voice_stale"]),
            "grunt_candidates": sum(1 for entry in files if entry["grunt_candidate"]),
            "tag_counts": tag_counts(entries, state.provenance(), None, TAG_COUNTS),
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


class Stamped(io.TextIOBase):
    """A text stream that starts each line it passes on with the local time,
    so a log of the server's output says when each line was written."""

    def __init__(self, stream: io.TextIOBase | Any) -> None:
        self.stream = stream
        self.lock = threading.Lock()
        self.at_start = True

    def write(self, text: str) -> int:
        with self.lock:
            out: list[str] = []
            for part in text.splitlines(keepends=True):
                if self.at_start:
                    out.append(datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3] + " ")
                out.append(part)
                self.at_start = part.endswith("\n")
            self.stream.write("".join(out))
        return len(text)

    def flush(self) -> None:
        self.stream.flush()


def main() -> None:
    """Start the server and print its URL."""
    sys.stdout = Stamped(sys.stdout)
    sys.stderr = Stamped(sys.stderr)
    mimetypes.init()
    if len(sys.argv) > 1:
        sys.exit("voice-ui serves every layer's lines (plan/261103-1304/D8); "
                 "it takes no layer: use the layer filter in the bank view")
    mw_data = mw_data_dir()
    state = State(REPO_ROOT, mw_data)
    try:
        state.catalog()
    except (catalog.LayerConflict, LayerUnreadable) as error:
        sys.exit(f"voice-ui: {error}")
    state.client.log = lambda line: print(line, file=sys.stderr, flush=True)
    for bundle in state.bundles.values():
        migrated = bundle.store.migrate_candidates()
        if migrated:
            print(f"migrated {len(migrated)} numbered candidates to uuid7 ids", flush=True)
            for item in migrated:
                print(f"  {item['path']} {item['number']} -> {item['id']}", flush=True)
    # A layer stale at start stays so until Rebuild mods (TOOL-0595).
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
        for bundle in state.bundles.values():
            bundle.audio_cache.save()
        state.redraw_progress()
        server.server_close()


if __name__ == "__main__":
    main()
