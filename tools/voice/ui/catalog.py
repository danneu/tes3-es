"""Join the English voice file tree to the dialogue and script transcriptions.

The catalog is the read-only backbone of the voice UI: every English mp3 under
`$MW_DATA/Sound/Vo` becomes one entry carrying the English line, the Spanish
line, the records it came from, and the group (voice bank or Misc family) it
belongs to.

A voiced female twin (DEC-0388, DEC-0399(3)) gets an entry of its own right
after its male line's, in the same group: its path is the twin path
(tools/tree/align.py#twin_sound_path), which has no English file, so
`english_path` names the male line's for playback, loudness and cloning.
The twin keeps playing the male clip until the owner promotes one for it.

A mod layer's catalog lists only the paths the layer owns
(tools/voice/lines.py#owned), with the Spanish of its built records
(`spanish_sources`), so the voice tools voice those paths alone in it
(plan/261103-1304/D4). The voice UI lists every layer's catalog as one
(`merge`): each path once, under the layer that owns it (D9).

An entry also carries `mod_english`: the other words a mod layer's pinned
English (tools/mods/source.py) gives a line on the same recording. A mod
that rewrites a vanilla subtitle often writes what the actor says, so the
owner sees it before voicing core's translation of the old words.

A Say listed in the layer's `voice-box-says` table (tools/voice/box_says.py)
speaks the MessageBox before it, not its subtitle: its English and Spanish
are that box's message (`speak_boxes`), and its sources stay the Say's.

A recording no record or Say line plays takes its English and Spanish from
the layer's `voice-unscripted` table (tools/voice/unscripted.py, TOOL-0598),
and its `unscripted` field names that table; the field is None on every
other entry. A row never changes an entry that has a record.

Core's catalog also lists each spoken line of a video
(tools/video/table.py, plan/261107-1250/D4) after the recordings: path
`Video/<video stem>/<line>.mp3` in the group `Video/<video stem>`, with
the row's texts, its `voice` group (`voice_group`) and its `video`: the
video's file name, the line's number, start and end in seconds (the next
line's start, or None for the video's end). Its English audio is the original sound track cut to the line
(`english_audio`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import asdict, dataclass, field, replace
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import threading
from typing import Any

from tools.checks import cache as check_cache
from tools.repo import ROOT
from tools.tree import align
from tools.voice.ui import audio
from tools.video import table as video_table
from tools.voice import box_says as box_says_table, tones, unscripted as unscripted_table

# The inputs come from tools/layout.py: (master, English dump) pairs and
# (master, plugin directory) pairs, in load order; and (mod layer id, dump
# of its pinned English source) pairs.
Dumps = list[tuple[str, Path]]
Plugins = list[tuple[str, Path]]
Mods = Sequence[tuple[str, Path]]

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
# Bumped when an entry's shape changes, so an older cache is rebuilt even
# when no input is newer than it.
CATALOG_VERSION: int = 6
# Bumped when `Source` or the English cache changes shape, so an older
# English cache is parsed again.
ENGLISH_VERSION: int = 3

_TRAILING_INDEX = re.compile(r"[ _-]*[0-9]+[a-z]?$", re.IGNORECASE)
_SAY_LINE = re.compile(
    r'\bsay\b\s*,?\s*"([^"]*)"\s*,?\s*(?:"([^"]*)")?',
    re.IGNORECASE,
)
_NUMERIC_PREFIX = re.compile(r"^[0-9]+_")
_MESSAGE_BOX = re.compile(r'\bmessagebox\b\s*,?\s*"([^"]*)"', re.IGNORECASE)
# A line that opens or closes a block of a script: a Say's MessageBox is
# looked for above it no further than this.
_BLOCK_EDGE = re.compile(r"(?:if|elseif|else|endif|begin|end)\b", re.IGNORECASE)


# --- path normalization ---------------------------------------------------


# A subtitle that is a speaker's name, a colon and the quoted words
# ("Larienna: '¡Por fin!'"): a Say shows no speaker, so the text names one.
_SPEAKER_LABEL = re.compile(r"^\s*[A-ZÁÉÍÓÚÑ][\w' -]{0,40}:\s*'(.+)'\s*$", re.DOTALL)


def spoken_text(text: str) -> str:
    """The words a clip says: the quoted words of a speaker-labelled
    subtitle (`_SPEAKER_LABEL`), else the text (TOOL-0608)."""
    labelled = _SPEAKER_LABEL.match(text)
    return labelled.group(1).strip() if labelled else text


def normalize_voice_text(text: str) -> str:
    """Normalize synthesis-only spelling and punctuation for stale checks."""
    letters = re.sub(r"[^a-záéíóúüñ' ]", "", spoken_text(text).lower().replace("-", ""))
    collapsed = re.sub(r"(.)\1+", r"\1", letters)
    return " ".join(collapsed.split())


# English texts that are one word naming a sound, as the idle and hello
# banks write a cough or a sigh. Their Spanish names the sound too
# ("Cough." / "Tos."), so it never reads as the English.
SOUND_WORDS: frozenset[str] = frozenset({
    "cough", "gasp", "groan", "growl", "growls", "grumbles", "grumbling", "grunt",
    "hiss", "hisses", "hmmm", "hmmph", "hmph", "humm", "humming", "humms", "humph",
    "purr", "purrs", "scream", "sigh", "sniff", "whistle", "whistles", "whistling", "yell",
})


def grunt_candidate(entry: dict[str, Any]) -> bool:
    """Report whether a line with Spanish text is likely a grunt that keeps
    its English audio: a pain line, since those are grunts, groans and
    screams whose text often names the sound ("Grunt." / "Gruñido."), a
    bracketed stage direction ("[Gruñe]", DEC-0538(3)), which ElevenLabs
    would drop as an audio tag, a line whose English is one word naming a
    sound (`SOUND_WORDS`), or a line whose Spanish sounds as its English
    (`grunt_sound`). A few are words ("¡No!", "Fetcher!"), so fill marks
    them for the owner to confirm in review
    (`tools/voice/baseline.py#auto_mark`)."""
    spanish = str(entry.get("spanish") or "")
    if not spanish.strip():
        return False
    if re.fullmatch(r"\[[^\]]*\]", spanish.strip()):
        return True
    if tones.prefix_tone(str(entry.get("path") or "")) == "pain":
        return True
    english = str(entry.get("english") or "")
    if english.strip(" .!?").lower() in SOUND_WORDS:
        return True
    return grunt_sound(spanish) == grunt_sound(english)


def grunt_sound(text: str) -> str:
    """Return how a grunt sounds, for comparing a line with its English:
    `normalize_voice_text` without spaces, and Spanish j read as English h,
    so a laugh respelled ("Ha-ha!" / "¡Ja, ja!") still matches."""
    return normalize_voice_text(text).replace(" ", "").replace("j", "h")


def differing_texts(texts: Iterable[str]) -> list[str]:
    """The distinct texts of female twins whose male lines share one
    recording, compared by `normalize_voice_text`, when there is more than
    one; else []. Such twins will share one clip on the twin path
    (`twin_entry`), so they must read the same: the voice UI refuses the
    promote (tools/voice/ui/server.py#refuse_split_twins) and the voice-text
    gate fails the tree (tools/checks/voice_text.py)."""
    found: dict[str, str] = {}
    for text in texts:
        found.setdefault(normalize_voice_text(text), text)
    return list(found.values()) if len(found) > 1 else []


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
    """Return "misc" for Misc and Video group keys and "bank" for voice bank keys."""
    return "misc" if key.split("/")[0] in ("Misc", VIDEO_GROUP) else "bank"


# Banks with no voice of their own: each line speaks with the race bank its
# file name codes, as a vampire's race actor recorded it (TOOL-0593).
BORROWING_BANKS: frozenset[str] = frozenset({"v"})
# Each take of a borrowing line is mixed from layers of itself, each shifted
# its semitones and kept at the clip's length, at its weight, then this gain,
# as the English vampire clips mix the race actor with a lower copy; the owner
# chose the layers by ear (tools/voice/ui/audio.py#apply_effect).
BORROWED_EFFECT: dict[str, Any] = {"layers": ((0, 1.0), (-3, 0.75)), "gain": 0.9}
# `CrAtk_vDF005` codes the Dark Elf female bank; a few names drop the `v`.
_BORROWED_CODE = re.compile(
    rf"^[a-z]+_v?([{''.join(RACE_NAMES)}])([{''.join(SEX_NAMES)}])[0-9]", re.IGNORECASE)


def voice_group(entry: dict[str, Any]) -> str:
    """Return the group whose default character speaks a line
    (plan/261109-1221/D3): its own group, or for a bank in `BORROWING_BANKS`
    the race bank its file name codes. Generation, fill and the views all
    read a line's character through it (tools/voice/tones.py#resolve).
    Raise ValueError for a borrowing line whose name codes no race bank."""
    group = str(entry["group"])
    if group not in BORROWING_BANKS:
        return group
    name = str(entry["path"]).replace("\\", "/").rsplit("/", 1)[-1]
    match = _BORROWED_CODE.match(name)
    if match is None:
        raise ValueError(f"{entry['path']}: a {SPECIAL_BANKS.get(group, group)} line borrows "
                         f"the voice its file name codes (CrAtk_vDF005 is d/f), and this "
                         f"name codes none")
    return f"{match.group(1).casefold()}/{match.group(2).casefold()}"


# --- script Say lines -----------------------------------------------------


@dataclass(frozen=True)
class Say:
    """One Say line of a script: its sound path, its subtitle, and the
    message of the MessageBox before it in its block ("" when none)."""
    sound: str
    said: str
    box: str


def parse_says(text: str) -> list[Say]:
    """Every non-comment Say line of a script's text. Its `box` is the
    nearest MessageBox line above it with no line opening or closing a
    block between (`_BLOCK_EDGE`): the box the same branch shows as the
    clip plays. Only the message counts; the button labels are not spoken."""
    found: list[Say] = []
    lines = text.splitlines()
    for index, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith(";"):
            continue
        match = _SAY_LINE.search(stripped)
        if match is None:
            continue
        found.append(Say(match.group(1), match.group(2) or "", box_before(lines, index)))
    return found


def box_before(lines: list[str], index: int) -> str:
    """The message of the MessageBox above line `index` in its block, or "" (`parse_says`)."""
    for line in reversed(lines[:index]):
        stripped = line.lstrip()
        if stripped.startswith(";"):
            continue
        if _BLOCK_EDGE.match(stripped):
            return ""
        match = _MESSAGE_BOX.search(stripped)
        if match is not None:
            return match.group(1)
    return ""


def parse_say_lines(text: str) -> list[tuple[str, str]]:
    """Return (sound path, spoken text) for every non-comment Say line."""
    return [(say.sound, say.said) for say in parse_says(text)]


# A `voice-box-says` link: the folded script id and the clip's join key.
BoxLink = tuple[str, str]


def box_links(tables: Iterable[Path]) -> set[BoxLink]:
    """The links of the `voice-box-says` tables (tools/voice/box_says.py)
    along a layer's ancestry; a missing table gives none."""
    return {(row.script.casefold(), join_key(row.clip))
            for table in tables for row in box_says_table.read(table)}


def say_text(script: str, say: Say, links: set[BoxLink]) -> str:
    """What a Say's clip speaks: its MessageBox's message when a
    `voice-box-says` row links it, else its subtitle."""
    return say.box if (script.casefold(), join_key(say.sound)) in links else say.said


def speak_boxes(sources: Iterable[Source], links: set[BoxLink]) -> list[Source]:
    """`sources` with each linked Say's text its MessageBox's message
    (`say_text`); the rest as they are."""
    return [replace(source, text=source.box)
            if source.kind == "script" and (source.id.casefold(), source.key) in links
            else source for source in sources]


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
    # A female twin: the join key of its male line's sound, which it plays
    # until it has its own clip; its `key` is then the twin path's.
    twin_of: str = ""
    # A Say: the message of the MessageBox before it (`Say.box`).
    box: str = ""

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
    prev: dict[str, Any] | None = None
    for record in records:
        kind = record.get("type")
        before, prev = prev, (record if kind == "DialogueInfo" else None)
        if kind == "Dialogue":
            topic = str(record.get("id") or "")
        elif kind == "DialogueInfo":
            sound = str(record.get("sound_path") or "")
            if not sound:
                continue
            key, twin_of = join_key(sound), ""
            if before is not None and align.player_sex_copy_of(record, before) is not None:
                male = str(before.get("sound_path") or "")
                if male:
                    twin_of = join_key(male)
                    key = join_key(align.twin_sound_path(male))
            found.append(
                Source(
                    plugin=plugin,
                    kind="info",
                    id=str(record.get("id") or ""),
                    topic=topic,
                    speaker_id=str(record.get("speaker_id") or ""),
                    key=key,
                    text=str(record.get("text") or ""),
                    twin_of=twin_of,
                )
            )
        elif kind == "Script":
            script_id = str(record.get("id") or "")
            for say in parse_says(str(record.get("text") or "")):
                found.append(
                    Source(
                        plugin=plugin,
                        kind="script",
                        id=script_id,
                        topic=script_id,
                        speaker_id="",
                        key=join_key(say.sound),
                        text=say.said,
                        box=say.box,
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


def mod_english(english: Iterable[Source], mods: Iterable[Source]) -> list[dict[str, str]]:
    """The distinct texts `mods` give a recording that differ from every
    vanilla text of it by more than `normalize_voice_text` folds away (so a
    spelling fix such as Cyrodil/Cyrodiil is not listed), each with the mod
    layer that gives it."""
    seen = {normalize_voice_text(source.text) for source in english}
    found: list[dict[str, str]] = []
    for source in mods:
        said = normalize_voice_text(source.text)
        if said and said not in seen:
            seen.add(said)
            found.append({"layer": source.plugin, "text": source.text.strip()})
    return found


def first_text(sources: Iterable[Source]) -> str | None:
    """Return the first non-empty text among sources, or None. A dialogue
    line wins over a script's Say subtitle: the dialogue text is what the
    voice-text check holds a clip to, and a Say subtitle can name the wrong
    clip (devalFollow says "Thank you." on the Hit line Flw_DM003)."""
    ordered = sorted(sources, key=lambda source: source.kind != "info")
    for source in ordered:
        text = source.text.strip()
        if text:
            return text
    return None


# --- loading --------------------------------------------------------------


def english_json_paths(dumps: Dumps) -> list[tuple[str, Path]]:
    """Return (master, json path) for the English master dumps that exist."""
    return [(plugin, path) for plugin, path in dumps if path.is_file()]


def spanish_json_paths(plugins: Plugins) -> list[tuple[str, list[Path]]]:
    """Return (master, files) for the Spanish dialogue and script JSON per plugin."""
    found: list[tuple[str, list[Path]]] = []
    for plugin, plugin_dir in plugins:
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


def read_records(path: Path) -> list[dict[str, Any]]:
    """One tes3conv JSON record list."""
    with path.open(encoding="utf-8") as stream:
        records: list[dict[str, Any]] = json.load(stream)
    return records


def load_english_sources(dumps: Dumps) -> list[Source]:
    """Load the English plugin dumps one at a time and keep only the voiced lines."""
    return english_with_states(dumps)[0]


# A dump as the English cache holds it: the digest of the bytes parsed and
# the stat those bytes had, None when the file changed while it was read.
DumpState = tuple[str, list[int] | None]


def signature(path: Path) -> list[int]:
    found = path.stat()
    return [found.st_ino, found.st_size, found.st_mtime_ns, found.st_ctime_ns]


def file_sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def english_with_states(dumps: Dumps) -> tuple[list[Source], list[DumpState]]:
    """`load_english_sources`, with each dump's state (`DumpState`)."""
    per_plugin: list[tuple[str, list[Source]]] = []
    states: list[DumpState] = []
    for plugin, path in english_json_paths(dumps):
        before = signature(path)
        raw = path.read_bytes()
        states.append((hashlib.sha256(raw).hexdigest(),
                       before if signature(path) == before else None))
        records: list[dict[str, Any]] = json.loads(raw)
        del raw
        per_plugin.append((plugin, sources_from_records(records, plugin)))
        del records
    return resolve_sources(per_plugin), states


def same_dump(path: Path, held: DumpState, written: int) -> bool:
    """Whether a dump is still the one the English cache written at
    `written` parsed: its stat as held, older than the cache by the racy
    window (tools/checks/cache.py#RACY_NS), or else its bytes' digest."""
    sha, sig = held
    try:
        now = signature(path)
    except OSError:
        return False
    if now == sig and max(now[2], now[3]) < written - check_cache.RACY_NS:
        return True
    return file_sha(path) == sha


def load_spanish_sources(plugins: Plugins) -> list[Source]:
    """Load the Spanish dialogue and script records that name a voice file."""
    per_plugin: list[tuple[str, list[Source]]] = []
    for plugin, files in spanish_json_paths(plugins):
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


def played_keys(plugins: Plugins) -> set[str]:
    """The join key of every clip a record or Say line of `plugins` plays,
    a female twin's own path included. A layer's Spanish plugins carry
    every voiced line and Say line its English masters do, so they answer
    for both."""
    return {source.key for source in load_spanish_sources(plugins)}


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
        return {"version": CATALOG_VERSION, "files": self.files, "groups": self.groups}

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Catalog":
        """Rebuild a catalog from its cached JSON."""
        return cls(files=list(data.get("files", [])), groups=list(data.get("groups", [])))

    def by_path(self) -> dict[str, dict[str, Any]]:
        """Return the files indexed by their original-case relative path."""
        return {entry["path"]: entry for entry in self.files}


def build(vo_root: Path, dumps: Dumps, plugins: Plugins, mods: Mods = (),
          english_sources: list[Source] | None = None,
          spanish_sources: list[Source] | None = None,
          owned: set[str] | None = None,
          unscripted: Path | None = None,
          videos: Path | None = None,
          box_says: Sequence[Path] = ()) -> Catalog:
    """Build the catalog from the English tree, the two sets of records and
    the mod layers' English. `english_sources` is the dumps' parse when the
    caller already holds it (`cached_english_sources`); `spanish_sources`
    replaces the plugins' for a mod layer, whose `owned` join keys are the
    only entries kept; `unscripted` is the layer's `voice-unscripted` table,
    `videos` its `video` part and `box_says` its `voice-box-says` tables
    (module doc)."""
    if english_sources is None:
        english_sources = load_english_sources(dumps)
    links = box_links(box_says)
    english = index_sources(speak_boxes(english_sources, links))
    modded = index_sources(speak_boxes(
        (source for layer, path in mods
         for source in sources_from_records(read_records(path), layer)), links))
    loaded = speak_boxes(spanish_sources if spanish_sources is not None
                         else load_spanish_sources(plugins), links)
    spanish = index_sources(source for source in loaded if not source.twin_of)
    twins: dict[str, list[Source]] = {}
    for source in loaded:
        if source.twin_of:
            twins.setdefault(source.twin_of, []).append(source)
    texts = ({join_key(row.path): row for row in unscripted_table.read(unscripted)}
             if unscripted is not None else {})
    shown = shown_path(unscripted) if unscripted is not None else None
    files: list[dict[str, Any]] = []
    labels: dict[str, str] = {}
    for relative in english_files(vo_root):
        key = join_key(relative)
        group_key, group_label = group_for(relative)
        if owned is not None and key not in owned and not (
                key in twins and join_key(align.twin_sound_path(relative)) in owned):
            continue
        labels.setdefault(group_key, group_label)
        en_sources = english.get(key, [])
        entry: dict[str, Any] = {
            "path": relative,
            "key": key,
            "group": group_key,
            "english": first_text(en_sources),
            "spanish": first_text(spanish.get(key, [])),
            "sources": [source.as_reference() for source in en_sources],
            "mod_english": mod_english(en_sources, modded.get(key, [])),
            "unscripted": None,
        }
        row = texts.get(key)
        if row is not None and not en_sources and not spanish.get(key):
            entry.update(english=row.english or None, spanish=row.spanish or None,
                         unscripted=shown)
        if owned is None or key in owned:
            files.append(entry)
        if key in twins and (owned is None
                             or join_key(align.twin_sound_path(relative)) in owned):
            files.append(twin_entry(entry, twins[key]))
    if videos is not None:
        for entry in video_entries(videos):
            labels.setdefault(entry["group"], entry["group"])
            files.append(entry)
    groups = [{"key": key, "label": labels[key], "kind": group_kind(key)} for key in labels]
    return Catalog(files=files, groups=sorted(groups, key=group_order))


# The group prefix of the video lines (module doc).
VIDEO_GROUP = "Video"


def video_entries(part: Path) -> list[dict[str, Any]]:
    """One entry per line of the `video` part's table (module doc), each
    video's lines in start order. A start that is no number is None; the
    `videos` check names it."""
    lines = video_table.read_lines(part)
    by_video: dict[str, list[video_table.Line]] = {}
    for line in lines:
        by_video.setdefault(line.video, []).append(line)
    files: list[dict[str, Any]] = []
    for video, own in by_video.items():
        own.sort(key=lambda line: _number(line.start) or 0.0)
        for index, line in enumerate(own):
            after = own[index + 1] if index + 1 < len(own) else None
            files.append({
                "path": line.path,
                "key": join_key(line.path),
                "group": f"{VIDEO_GROUP}/{line.stem}",
                "english": line.english or None,
                "spanish": line.spanish or None,
                "sources": [],
                "mod_english": [],
                "unscripted": None,
                "character": line.character,
                "video": {"file": video, "line": line.line, "start": _number(line.start),
                          "end": _number(after.start) if after is not None else None},
            })
    return files


def _number(text: str) -> float | None:
    try:
        return float(text)
    except ValueError:
        return None


def english_audio(entry: dict[str, Any], vo_root: Path, cuts: Path) -> tuple[str, Path]:
    """The audio-cache key and file of the English an entry plays, measures
    and clones from: a recording under `vo_root`, or for a video line the
    original sound track cut to the line in `cuts`, named by its bounds so
    a moved start names another cut (tools/voice/ui/audio.py#cut). The
    cut is made when missing."""
    video = entry.get("video")
    if not video:
        return entry["key"], vo_root / english_path(entry)
    start, end = video["start"] or 0.0, video["end"]
    bounds = f"{start:g}-{'end' if end is None else f'{end:g}'}"
    stem = PurePosixPath(video["file"]).stem
    target = cuts / stem / f"{video['line']}@{bounds}.mp3"
    if not target.is_file():
        audio.cut(video_original(vo_root, video), start, end, target)
    return f"{entry['key']}@{bounds}", target


def video_original(vo_root: Path, video: dict[str, Any]) -> Path:
    """The original video a video line plays in, in the data folder's
    `Video` beside its `Sound`."""
    return vo_root.parent.parent / "Video" / video["file"]


def shown_path(path: Path) -> str:
    """A table's path as voice-ui shows it: from the repository root when
    it lies under it."""
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def group_order(group: dict[str, str]) -> tuple[bool, str]:
    """The sidebar's group order: the voice banks first, then by key."""
    return group_kind(group["key"]) == "misc", group["key"].casefold()


class LayerConflict(ValueError):
    """Two mod layers own one sound path (plan/261103-1304/D9)."""


def merge(root: str, core: Catalog, mods: Sequence[tuple[str, Catalog]]) -> Catalog:
    """One catalog of every layer's lines (plan/261103-1304/D9), each entry
    carrying its `layer`. The root layer's catalog lists every English
    recording; a mod layer's entry replaces the root's entry of its key in
    place, so the root's order and group hold, and a mod's twin entry that
    the root lacks goes right after its male line's. Two mod layers owning
    one key are refused, naming both: sibling layers subtract only their
    ancestors' lines (tools/voice/lines.py#owned)."""
    owner: dict[str, str] = {}
    replacing: dict[str, dict[str, Any]] = {}
    for layer, built in mods:
        for entry in built.files:
            key = entry["key"]
            if key in owner:
                raise LayerConflict(f"{entry['path']} is owned by both {owner[key]} and {layer}; "
                                    "one sound path can have only one layer's clip")
            owner[key] = layer
            replacing[key] = {**entry, "layer": layer}
    keys = {entry["key"] for entry in core.files}
    after: dict[str, list[dict[str, Any]]] = {}
    for key, entry in list(replacing.items()):
        if key not in keys and entry.get("twin_of"):
            after.setdefault(str(entry["twin_of"]).casefold(), []).append(replacing.pop(key))
    files: list[dict[str, Any]] = []
    for entry in core.files:
        files.append(replacing.pop(entry["key"], None) or {**entry, "layer": root})
        files += after.pop(entry["path"].casefold(), [])
    # A mod entry with no root entry to sit at: not expected, since both
    # list the same English tree, but never dropped.
    files += list(replacing.values()) + [entry for left in after.values() for entry in left]
    groups = {group["key"]: group for built in (core, *(built for _layer, built in mods))
              for group in built.groups}
    return Catalog(files=files, groups=sorted(groups.values(), key=group_order))


def twin_entry(male: dict[str, Any], twins: list[Source]) -> dict[str, Any]:
    """The entry of the female twins that play `male`'s file: one clip on the
    twin path serves them all, as one male clip serves every line on it.
    `twin_texts` lists their distinct texts; the owner cannot promote one
    clip for twins that say different things."""
    path = align.twin_sound_path(male["path"])
    texts = list(dict.fromkeys(source.text.strip() for source in twins if source.text.strip()))
    return {
        "path": path,
        "key": join_key(path),
        "group": male["group"],
        "english": male["english"],
        "mod_english": male["mod_english"],
        "spanish": first_text(twins),
        "sources": [source.as_reference() for source in twins],
        "english_path": male["path"],
        "unscripted": None,
        "twin_of": male["path"],
        "twin_texts": texts,
    }


def english_path(entry: dict[str, Any]) -> str:
    """The English file an entry plays, measures and clones from."""
    return str(entry.get("english_path") or entry["path"])


def input_paths(dumps: Dumps, plugins: Plugins, mods: Mods = (),
                extra: Sequence[Path] = (), unscripted: Path | None = None,
                videos: Path | None = None,
                box_says: Sequence[Path] = ()) -> Iterator[Path]:
    """Yield every input whose mtime can invalidate the cached catalog. The
    `voice-unscripted`, `voice-box-says` and video tables count while they
    exist: a table deleted after the cache was written leaves its rows in
    the cache until another input changes."""
    for _plugin, path in english_json_paths(dumps):
        yield path
    for _plugin, files in spanish_json_paths(plugins):
        yield from files
    for _layer, path in mods:
        yield path
    yield from extra
    if unscripted is not None and unscripted.is_file():
        yield unscripted
    if videos is not None:
        if (videos / "videos.tsv").is_file():
            yield videos / "videos.tsv"
    yield from (table for table in box_says if table.is_file())


def is_stale(cache: Path, dumps: Dumps, plugins: Plugins, mods: Mods = (),
             extra: Sequence[Path] = (), unscripted: Path | None = None,
             videos: Path | None = None, box_says: Sequence[Path] = ()) -> bool:
    """Report whether the cached catalog is missing or older than any input.
    An input's time is its last change of any kind (ctime included), so a
    file put back with an older mtime still counts as changed."""
    if not cache.is_file():
        return True
    built = cache.stat().st_mtime_ns
    for path in input_paths(dumps, plugins, mods, extra, unscripted, videos, box_says):
        found = path.stat()
        if max(found.st_mtime_ns, found.st_ctime_ns) > built:
            return True
    return False


# A mod layer's Spanish sources and owned keys (`build`), loaded only when
# the cache is stale: reading the built records costs seconds.
ModLines = Callable[[], tuple[list[Source], set[str]]]


def load(cache: Path, vo_root: Path, dumps: Dumps, plugins: Plugins,
         rebuild: bool = False, mods: Mods = (), mod_lines: ModLines | None = None,
         extra: Sequence[Path] = (), unscripted: Path | None = None,
         videos: Path | None = None, box_says: Sequence[Path] = ()) -> Catalog:
    """Return the catalog, rebuilding and caching it when asked or when
    stale. A mod layer passes `mod_lines` and its built records as
    `extra`; `unscripted` is the layer's `voice-unscripted` table,
    `videos` its `video` part and `box_says` its `voice-box-says` tables."""
    if not rebuild and not is_stale(cache, dumps, plugins, mods, extra, unscripted, videos,
                                    box_says):
        found = cached(cache)
        if found is not None:
            return found
    english = cached_english_sources(english_cache(cache), dumps, rebuild)
    spanish, owned = mod_lines() if mod_lines is not None else (None, None)
    catalog = build(vo_root, dumps, plugins, mods, english_sources=english,
                    spanish_sources=spanish, owned=owned, unscripted=unscripted,
                    videos=videos, box_says=box_says)
    write_json(cache, catalog.as_json())
    return catalog


def cached(cache: Path) -> Catalog | None:
    """The catalog a cache file holds, however old, or None when there is
    none of this shape: a stale mod layer lists it read-only
    (plan/261103-1304/D10)."""
    if not cache.is_file():
        return None
    with cache.open(encoding="utf-8") as stream:
        data = json.load(stream)
    return Catalog.from_json(data) if data.get("version") == CATALOG_VERSION else None


def english_cache(cache: Path) -> Path:
    """The English sources' cache file, beside the catalog's."""
    return cache.with_name(f"{cache.stem}-english{cache.suffix}")


def cached_english_sources(cache: Path, dumps: Dumps, rebuild: bool = False) -> list[Source]:
    """The English dumps' voiced lines, parsed again only when asked, when
    the dumps differ, or when a dump's bytes are no longer those parsed
    (`same_dump`): a rewrite of the same bytes keeps the cache. Parsing the
    full masters is most of a rebuild, and a Spanish edit, the usual reason
    for one, leaves them alone (TOOL-0542, TOOL-0589)."""
    found = english_json_paths(dumps)
    # Each dump by the file it resolves to: a check run reaches the shared
    # tmp folder through its tree copy's link (tools/checks/runner.py#LINKED),
    # so two runs' paths differ while the file and the cache are one, and a
    # key by the path each saw had each run rewrite the cache (TOOL-XXXC).
    key = {"version": ENGLISH_VERSION,
           "dumps": [[plugin, os.path.realpath(path)] for plugin, path in found]}
    if not rebuild and cache.is_file():
        written = cache.stat().st_mtime_ns
        with cache.open(encoding="utf-8") as stream:
            data = json.load(stream)
        held = data.get("states")
        if (data.get("key") == key and isinstance(held, list) and len(held) == len(found)
                and all(same_dump(path, (sha, sig), written)
                        for (_plugin, path), (sha, sig) in zip(found, held))):
            return [Source(**source) for source in data["sources"]]
    sources, states = english_with_states(dumps)
    write_json(cache, {"key": key, "states": [list(state) for state in states],
                       "sources": [asdict(source) for source in sources]})
    return sources


def write_json(path: Path, data: Any) -> None:
    """Write a cache file whole, so a reader never sees half of one. The
    temporary file is the writer's own: two mod layers' voice-text checks
    write the English cache side by side."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False)
    os.replace(temporary, path)
