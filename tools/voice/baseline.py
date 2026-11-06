#!/usr/bin/env python3
"""The voice baseline: clone a bank's voice, then fill its lines (plan/261023-0940).

`clone` gives a bank with no voice one (plan/261023-0940/D7). It samples the
bank's longest neutral English lines within ElevenLabs' instant-cloning limits
(`tools/voice/ui/server.py#check_sample_limits`), clones the sample, saves
the voice, and generates one test line per tone as a voice-ui candidate for
the owner to audition. A test line is sent with its own direction, if any:
a tone has none (TOOL-0527). A tone the owner dislikes is re-cloned by hand
in voice-ui before the bank is filled.

It stops when the bank already has a voice or the account has no free voice
slot: the tools never delete an ElevenLabs voice, and freeing a slot is the
owner's call (plan/261023-0940/I5).

`fill` gives every line of the named banks, in the order given, one
candidate for the owner to review (TOOL-0528). A bank holds every layer's
lines (plan/261103-1304/D8): each take is written to the layer that owns
its line's path, with core's voice for the bank; `--layer` fills only that
layer's lines. Before it reads the catalog it rebuilds every stale mod
layer it fills (`tools/voice/rebuild.py`; none with `--layer core`), so
their lines are writable; a failed rebuild, or a layer still read-only
after it, stops the run before it spends a credit (plan/261104-1610/D1).
A dry run rebuilds nothing: it names the layers a run would rebuild and
counts their lines from their last build. It never publishes: a take
reaches the game only when the owner clicks Use on it in voice-ui's review
queue (`tools/voice/ui/server.py#State.review_queue`). It first marks no
speech, as `auto`, each unvoiced line that is likely nonspeech
(`auto_mark`), for the owner to confirm or turn down in review. A line is
filled when it has Spanish text, no clip, no no-speech mark and no
unheard candidate (`tools/voice/ui/server.py#unheard`). Female twins whose
texts differ are skipped and reported: one clip cannot serve them, so
promoting it is refused. Each take is the line's tone and its own direction
(`tools/voice/tones.py#resolve`); `--direction` saves one as the direction
of each line it takes. Given more than once, each makes its own take of a
line, in order, `""` one with no direction; the last stays the line's
saved direction. `--tone` takes only lines of one tone, `--limit` at
most that many lines over the run, spread over each bank. It never
overwrites a clip, a no-speech mark, a candidate or a voice.

A kill loses at most the takes in flight: a take lives in its layer's tmp
folder, and only a whole candidate (`tools/voice/ui/server.py#complete`)
counts, so the next run makes a line again whose take a kill cut off. A
kill between a take and its checks leaves a candidate with no suspect
flags. A twin moves onto its own path only when the owner promotes its
take (`server.State.promote`), so fill moves none.

Credits: the usage counter is read once at the start. It lags, so the run
then counts what it sends itself, at `--rate` credits per character, and
stops before the next line would take the month below `--floor`. At the end
it prints the credits per character the counter has shown so far.

Each candidate gets free checks stored in its metadata (`checks`, and
`suspect` when one fails), which a promote carries into the provenance: a
Spanish-to-English length ratio far from the bank's norm, a long pause
between words, a near-silent take. Voice-ui's review queue puts suspects
first.

Both commands run the voice UI's own code in-process
(`tools/voice/ui/server.py#State`), so `just voice-ui` need not be running.
`clone` takes no layer: voices are core's, and a mod layer speaks with them
(TOOL-0568).

Usage:
    python3 -m tools.voice.baseline clone <bank> [--tone TONE] [--dry-run]
    python3 -m tools.voice.baseline fill <bank>... [--layer ID] [--floor PCT]
        [--rate CREDITS] [--tone TONE] [--limit N] [--direction TEXT]... [--dry-run]
"""
from __future__ import annotations

import argparse
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from difflib import SequenceMatcher
import math
import statistics
import string
import sys
from typing import Any

from tools.voice import lines as layer_lines, rebuild, tones
from tools.voice.ui import audio, catalog, eleven, server, store

# Credits charged per character sent until PO2 measures v4
# (plan/261023-0940/PO2), and the share of the month a fill leaves unspent.
BOUND_RATE: float = 1.0
FLOOR_PERCENT: float = 10.0
# Consecutive failed takes after which a fill stops.
MAX_FAILURES: int = 5

# The suspect checks (plan/261023-0940/D12); PO3 tunes them on the first bank.
RATIO_SPREAD: float = 2.0  # how far a take's Spanish/English ratio may stray from the norm
DEFAULT_RATIO: float = 1.2  # the norm until a bank has NORM_MIN ratios
NORM_MIN: int = 10
# The longest run of words a clone sample's lines may share: a longer
# shared phrase is the same speech twice in the sample.
MAX_SHARED_WORDS: int = 2
RATIO_MIN_ENGLISH: float = 1.0  # shorter English lines vary too much to judge
MAX_PAUSE: float = 1.0
SILENT_DB: float = -40.0


class BaselineError(RuntimeError):
    """A step the owner must resolve before the tool can go on."""


@dataclass(frozen=True)
class Audition:
    """One test take: the line it voices and the candidate made for it."""
    tone: str
    path: str
    text: str
    candidate: str


def bank_entries(state: server.State, bank: str,
                 layer: str | None = None) -> list[dict[str, Any]]:
    """Return a voice bank's catalog entries, every layer's or only those
    of one layer; refuse a key that is no bank."""
    built = state.catalog()
    kinds = {group["key"]: group["kind"] for group in built.groups}
    if kinds.get(bank) != "bank":
        raise BaselineError(f"{bank} is not a voice bank; the banks are race/sex keys "
                            f"such as d/m (Misc groups get a voice by hand)")
    return [entry for entry in built.files if entry["group"] == bank
            and (layer is None or state.bundle_for(entry).layer == layer)]


def pick_sample(state: server.State, entries: list[dict[str, Any]],
                tone: str = tones.DEFAULT_TONE) -> list[dict[str, Any]]:
    """Return the bank's longest lines of one tone that fit the cloning
    limits, longest first. Twins are left out: they replay their male line's
    audio. A line that repeats more than MAX_SHARED_WORDS words in a row of
    a line already picked is left out too: the sample must not say the same
    speech twice. So is a grunt candidate or a line with no English text."""
    toned = [entry for entry in entries
             if not entry.get("twin_of") and tones.prefix_tone(entry["path"]) == tone
             and (entry["english"] or "").strip() and not catalog.grunt_candidate(entry)]
    cache = state.core().audio_cache  # a clone sample is the bank's (plan/261103-1304/D10)
    sources = [(entry["key"], state.vo_root / catalog.english_path(entry)) for entry in toned]
    cache.warm_durations([item for item in sources if item[1].is_file()])
    timed: list[tuple[float, dict[str, Any]]] = []
    for entry, (key, path) in zip(toned, sources):
        if path.is_file():
            seconds = cache.duration(key, path)
            if seconds:
                timed.append((seconds, entry))
    cache.save()
    picked: list[dict[str, Any]] = []
    said: list[list[str]] = []
    total = 0.0
    for seconds, entry in sorted(timed, key=lambda item: (-item[0], item[1]["path"])):
        if len(picked) == server.MAX_SAMPLE_FILES:
            break
        english = words(entry["english"] or "")
        if (total + seconds > server.MAX_SAMPLE_SECONDS
                or any(shared_words(english, other) > MAX_SHARED_WORDS for other in said)):
            continue
        said.append(english)
        picked.append(entry)
        total += seconds
    if not picked:
        raise BaselineError(f"the bank has no {tone} English line to sample")
    return picked


def words(text: str) -> list[str]:
    """Return a line's words, case and punctuation dropped."""
    found = (word.strip(string.punctuation) for word in text.casefold().split())
    return [word for word in found if word]


def shared_words(one: list[str], other: list[str]) -> int:
    """Return the length of the longest run of words two lines share."""
    return SequenceMatcher(None, one, other, autojunk=False).find_longest_match().size


def free_slots(client: eleven.ElevenClient) -> int:
    """Return how many more voices the account can hold."""
    found = client.subscription()
    limit, used = found.get("voice_limit"), found.get("voice_slots_used")
    if not isinstance(limit, int) or not isinstance(used, int):
        raise BaselineError("ElevenLabs did not report the voice slots; check the account")
    return limit - used


def audition_line(entries: list[dict[str, Any]], tone: str) -> dict[str, Any] | None:
    """Return a typical line of one tone to test it on: of the lines with
    Spanish text, the one of median length. Grunt candidates are left out:
    a grunt likely keeps its English audio and says little about a tone."""
    lines = sorted((entry for entry in entries
                    if (entry["spanish"] or "").strip() and not entry.get("twin_of")
                    and not catalog.grunt_candidate(entry)
                    and tones.prefix_tone(entry["path"]) == tone),
                   key=lambda entry: (len(entry["spanish"]), entry["path"]))
    return lines[len(lines) // 2] if lines else None


def clone(state: server.State, bank: str, dry_run: bool = False,
          tone: str = tones.DEFAULT_TONE) -> list[Audition]:
    """Clone a bank's voice, save its tones and make one test take per tone.

    With another tone than the default, clone that tone its own voice from
    the bank's lines of that tone, for a bank that has its base voice: the
    tone's lines then speak with it, and one test take of the tone is made."""
    if tone not in tones.TONES:
        raise BaselineError(f"unknown tone {tone!r}; use one of {', '.join(tones.TONES)}")
    core = state.core()
    try:
        core.store.own_voices()
    except ValueError as error:
        raise BaselineError(str(error)) from error
    entries = bank_entries(state, bank)
    if bank in catalog.BORROWING_BANKS:
        raise BaselineError(f"{bank} borrows each line's voice from the race bank its file "
                            f"name codes (TOOL-0593); clone that bank instead")
    base = core.store.voice_for(bank) or {}
    own = tone != tones.DEFAULT_TONE
    if not own and base.get("voice_id"):
        raise BaselineError(f"{bank} already has a voice; re-clone it by hand in voice-ui")
    if own and not base.get("voice_id"):
        raise BaselineError(f"{bank} has no voice yet; clone its {tones.DEFAULT_TONE} voice first")
    if own and ((base.get("tones") or {}).get(tone) or {}).get("voice_id"):
        raise BaselineError(f"{bank}'s {tone} tone already has its own voice")
    picked = pick_sample(state, entries, tone)
    seconds = sum(core.audio_cache.duration(entry["key"],
                                            state.vo_root / catalog.english_path(entry)) or 0.0
                  for entry in picked)
    print(f"{bank}: sample of {len(picked)} {tone} lines, {seconds:.1f} s")
    for entry in picked:
        print(f"  {catalog.english_path(entry)}  {entry['english']}")
    if dry_run:
        return []
    if not state.client.has_key:
        raise BaselineError(f"{eleven.KEY_NAME} is not set")
    if free_slots(state.client) <= 0:
        raise BaselineError("the ElevenLabs account has no free voice slot; free one by "
                            "hand (the tools never delete a voice) and run this again")
    label = next(group["label"] for group in state.catalog().groups if group["key"] == bank)
    name = f"{label} (auto, {tone})"
    # A run killed between cloning and saving leaves a voice in the account
    # that no bank names; cloning again would hold a second slot.
    orphans = [voice["voice_id"] for voice in state.client.voices(refresh=True)
               if voice["name"] == name]
    if orphans:
        raise BaselineError(f"the account already has {name!r} ({', '.join(orphans)}), "
                            f"likely from an interrupted clone; delete it by hand or "
                            f"assign it to {bank} in voice-ui, then run this again")
    sample = state.build_sample(bank, [entry["path"] for entry in picked])
    if own:
        mp3, _meta = core.store.sample_files(bank, sample["sample"])
        made = state.client.add_voice(
            name=name, sample_name=f"{bank.replace('/', '_')}-{sample['sample']}.mp3",
            sample=mp3.read_bytes(), description="",
            labels={"project": "tes3-es", "group": bank}, remove_background_noise=False)
        voice = dict(base)
        voice["tones"] = dict(voice.get("tones") or {})
        own_tone = dict(voice["tones"].get(tone) or {})
        own_tone.update(voice_id=made["voice_id"], voice_name=name)
        voice["tones"][tone] = own_tone
        core.store.set_voice(bank, voice)
        print(f"{bank}: {tone} voice {made['voice_id']} saved")
        names: tuple[str, ...] = (tone,)
    else:
        made = state.create_voice(bank, sample["sample"], name)
        print(f"{bank}: voice {made['voice_id']} saved")
        names = tones.TONES
    takes: list[Audition] = []
    # A line whose own pick is another group's voice would test that voice
    # (plan/261106-1602/D10).
    voices = core.store.voices()
    overrides = state.tone_overrides()
    speaking = [entry for entry in entries
                if state.line_tone(entry, voices, overrides).group == bank]
    for name in names:
        entry = audition_line(speaking, name)
        if entry is None:
            print(f"  {name}: no line with Spanish text that speaks with {bank}'s voice to test")
            continue
        meta = state.generate(entry["path"])
        takes.append(Audition(name, entry["path"], entry["spanish"], str(meta["candidate"])))
        print(f"  {name}: {entry['path']}  {entry['spanish']}")
    print(f"audition them in `just voice-ui`, group {bank}; re-clone a tone there "
          f"before filling the bank")
    return takes


# --- fill -------------------------------------------------------------------


@dataclass
class Budget:
    """Credits a fill may still spend: counted locally from the start."""
    available: float
    rate: float
    spent: float = 0.0
    characters: int = 0

    def take(self, characters: int) -> bool:
        """Reserve one line's credits; False when it would cross the floor."""
        cost = math.ceil(characters * self.rate)
        if self.spent + cost > self.available:
            return False
        self.spent += cost
        self.characters += characters
        return True


@dataclass
class Report:
    """What one fill did, per bank: `filled` counts the lines given a
    candidate (in a dry run, to be given one), and `layers` splits that
    count by the layer each line is written to. `rebuilt` names the mod
    layers rebuilt first (in a dry run, to be rebuilt)."""
    filled: dict[str, int] = field(default_factory=dict)
    layers: dict[str, dict[str, int]] = field(default_factory=dict)
    suspects: dict[str, int] = field(default_factory=dict)
    marked: dict[str, int] = field(default_factory=dict)
    rebuilt: list[str] = field(default_factory=list)
    split_twins: list[str] = field(default_factory=list)
    failed: list[tuple[str, str]] = field(default_factory=list)
    stopped: str = ""


def per_layer(state: server.State, entries: list[dict[str, Any]]) -> dict[str, int]:
    """How many of the entries each layer owns."""
    found: dict[str, int] = {}
    for entry in entries:
        layer = state.bundle_for(entry).layer
        found[layer] = found.get(layer, 0) + 1
    return found


def shown(state: server.State, counts: dict[str, int]) -> str:
    """A per-layer split for a report line, in layer order, e.g.
    " (core 3, pfp 2)"; empty when there is nothing to split."""
    split = [f"{layer} {counts[layer]}" for layer in state.bundles if counts.get(layer)]
    return f" ({', '.join(split)})" if split else ""


def nonspeech_reason(entry: dict[str, Any]) -> str | None:
    """Why a line likely has no words to voice, or None: a grunt candidate
    (`tools/voice/ui/catalog.py#grunt_candidate`), or a file no text
    describes at all."""
    if catalog.grunt_candidate(entry):
        return store.GRUNT_SKIP_REASON
    if not (entry["english"] or "").strip() and not (entry["spanish"] or "").strip():
        return store.NO_TEXT_SKIP_REASON
    return None


def auto_mark(state: server.State, entries: list[dict[str, Any]],
              dry_run: bool) -> list[str]:
    """Mark no speech, as `auto`, each line with no clip, no mark and no
    candidate that is likely nonspeech; return their paths. A dry run marks
    nothing. A mark the owner turned down left a candidate, and later a
    clip (`server.State.voice_mark`), so it is never marked again."""
    spanish = state.spanish_paths()
    skipped = {path.casefold() for path in state.skipped_paths()}
    with_candidates = state.candidate_paths()
    marked: list[str] = []
    for entry in entries:
        path = entry["path"]
        folded = path.casefold()
        reason = nonspeech_reason(entry)
        if (reason is None or folded in spanish or folded in skipped
                or folded in with_candidates):
            continue
        if not dry_run:
            bundle = state.writer(entry)
            bundle.store.mark_skip(path, reason, bundle.spanish_root, review=store.REVIEW_AUTO)
        marked.append(path)
    return marked


def unfilled(state: server.State, entries: list[dict[str, Any]],
             report: Report) -> list[dict[str, Any]]:
    """The bank's lines to take: Spanish text, no clip, no no-speech mark
    and no unheard candidate of the line's current text: a take made before
    the text changed says the old words. Female twins whose texts differ are
    left out and reported."""
    spanish = state.spanish_paths()
    skipped = {path.casefold() for path in state.skipped_paths()}
    with_candidates = state.candidate_paths()
    out: list[dict[str, Any]] = []
    for entry in entries:
        path = entry["path"]
        folded = path.casefold()
        if not (entry["spanish"] or "").strip() or folded in spanish or folded in skipped:
            continue
        owner = state.bundle_for(entry).store
        text = entry["spanish"].strip()
        if folded in with_candidates and any(
                (candidate.get("source_text") or text).strip() == text
                for candidate in server.unheard(
                    owner.candidates(path), owner.provenance_for(path) or {}, False)):
            continue
        if entry.get("twin_of") and catalog.differing_texts(entry.get("twin_texts") or []):
            report.split_twins.append(path)
            continue
        out.append(entry)
    return out


def sent_text(state: server.State, entry: dict[str, Any], direction: str | None = None) -> str:
    """The text a take of this line sends, direction included: the given
    one, else the line's own, and the words respelled as
    `server.State.generate` sends them."""
    tone = state.line_tone(entry)
    if tone.error:
        raise ValueError(tone.error)
    model = str(tone.voice.get("model_id") or eleven.DEFAULT_MODEL)
    chosen = tone.direction if direction is None else tones.plain_direction(direction)
    words = state.bundle_for(entry).pronunciations.respell((entry["spanish"] or "").strip())
    return eleven.directed_text(chosen, words, model)


def take(state: server.State, entry: dict[str, Any],
         direction: str | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """Generate one candidate and measure it: (candidate metadata, checks)."""
    bundle = state.bundle_for(entry)
    meta = state.generate(entry["path"], direction=direction)
    _raw, normalized, _meta = bundle.store.candidate_files(entry["path"], meta["candidate"])
    spanish = float(meta.get("duration") or 0.0)
    english = bundle.audio_cache.duration(entry["key"],
                                          state.vo_root / catalog.english_path(entry)) or 0.0
    pause, volume = audio.silence_profile(normalized, spanish)
    checks: dict[str, Any] = {"pause": pause, "mean_volume": volume}
    if english:
        checks["ratio"] = round(spanish / english, 3)
        checks["english"] = english
    return meta, checks


Outcome = tuple[dict[str, Any], dict[str, Any]] | Exception


def takes(state: server.State, entry: dict[str, Any],
          directions: list[str | None]) -> list[Outcome]:
    """One take per direction, in order, so the last stays the line's saved
    direction; a failed take is returned, not raised, so the ones made
    before it still count."""
    out: list[Outcome] = []
    for direction in directions:
        try:
            out.append(take(state, entry, direction))
        except (server.ApiError, eleven.ElevenError, RuntimeError, OSError) as error:
            out.append(error)
    return out


def suspicions(checks: dict[str, Any], norm: float) -> list[str]:
    """The checks a take fails (plan/261023-0940/D12)."""
    found: list[str] = []
    ratio = checks.get("ratio")
    if (isinstance(ratio, float) and checks.get("english", 0.0) >= RATIO_MIN_ENGLISH
            and not norm / RATIO_SPREAD <= ratio <= norm * RATIO_SPREAD):
        found.append(f"length ratio {ratio} against the bank's {norm:.2f}")
    if checks.get("pause", 0.0) > MAX_PAUSE:
        found.append(f"a {checks['pause']} s pause")
    volume = checks.get("mean_volume")
    if isinstance(volume, float) and volume < SILENT_DB:
        found.append(f"near silent ({volume} dB)")
    return found


def bank_ratios(state: server.State, bank: str) -> list[float]:
    """The length ratios already recorded for a bank's clips, in every layer
    (plan/261103-1304/D8)."""
    prefix = bank.casefold() + "/"
    return [float(entry["checks"]["ratio"]) for path, entry in state.provenance().items()
            if path.casefold().startswith(prefix) and isinstance(entry, dict)
            and isinstance(entry.get("checks"), dict)
            and isinstance(entry["checks"].get("ratio"), (int, float))]


def record_checks(state: server.State, entry: dict[str, Any], meta: dict[str, Any],
                  checks: dict[str, Any], suspect: list[str]) -> None:
    """Store a take's checks, and its suspects if any, in the candidate's
    metadata, where review reads them and a promote copies them."""
    _raw, _normalized, meta_path = state.bundle_for(entry).store.candidate_files(
        entry["path"], str(meta["candidate"]))
    saved = store.read_json(meta_path, {})
    saved["checks"] = checks
    if suspect:
        saved["suspect"] = suspect
    store.write_json(meta_path, saved)


def spread(items: list[Any], limit: int | None) -> list[Any]:
    """Return at most limit items spread evenly over the list, so a trial
    hears every kind of line rather than the first prefix's."""
    if limit is None or len(items) <= limit:
        return items
    return [items[index * len(items) // limit] for index in range(limit)]


def require_voices(state: server.State, bank: str) -> None:
    """Refuse a bank whose lines have no voice to speak with by default: its
    own, or for a bank that borrows, each one its lines borrow
    (catalog.voice_group). A line's own pick of a voice wins
    (plan/261106-1602/D8); one naming a group with no voice fails that line
    alone (`sent_text`, I3)."""
    voices = state.core().store.voices()
    overrides = state.tone_overrides()
    groups: set[str] = set()
    for entry in bank_entries(state, bank):
        tone = state.line_tone(entry, voices, overrides)
        if tone.chosen:
            continue
        if tone.error and not tone.group:
            raise BaselineError(tone.error)
        if not tone.voice.get("voice_id"):
            groups.add(tone.group)
    if groups:
        group = min(groups)
        borrowed = "" if group == bank else f", whose voice {bank} lines borrow,"
        raise BaselineError(f"{group}{borrowed} has no voice; "
                            f"run `just voice-clone {group}` first")


def fill_bank(state: server.State, bank: str, budget: Budget, report: Report,
              dry_run: bool, limit: int | None = None, tone: str | None = None,
              directions: list[str] | None = None, layer: str | None = None) -> bool:
    """Give one bank's lines a candidate each, one per direction if given,
    or only limit of them, or only the lines of one tone or one layer;
    return False when the run must stop."""
    chosen: list[str | None] = list(directions) if directions else [None]
    entries = bank_entries(state, bank, layer)
    if tone is not None:
        overrides = state.tone_overrides()
        entries = [entry for entry in entries
                   if state.line_tone(entry, overrides=overrides).name == tone]
    marked = auto_mark(state, entries, dry_run)
    waiting = [entry for entry in unfilled(state, entries, report)
               if entry["path"] not in marked]
    todo = spread(waiting, limit)
    start = budget.characters
    ratios = bank_ratios(state, bank)
    lines = made = suspects = failures = 0
    taken: dict[str, int] = {}
    going = True
    pending: list[tuple[dict[str, Any], Future[list[Outcome]]]] = []

    def settle(entry: dict[str, Any], done: Future[list[Outcome]]) -> None:
        nonlocal lines, made, suspects, failures, going
        took = False
        for outcome in done.result():
            if isinstance(outcome, Exception):
                report.failed.append((entry["path"], str(outcome)))
                failures += 1
                if failures >= MAX_FAILURES:
                    report.stopped = f"{failures} takes failed in a row"
                    going = False
                continue
            meta, checks = outcome
            failures = 0
            norm = statistics.median(ratios) if len(ratios) >= NORM_MIN else DEFAULT_RATIO
            suspect = suspicions(checks, norm)
            record_checks(state, entry, meta, checks, suspect)
            if isinstance(checks.get("ratio"), float):
                ratios.append(checks["ratio"])
            made += 1
            took = True
            suspects += bool(suspect)
            if made % 50 == 0:
                print(f"{bank}: {made} candidates, {budget.characters} characters sent",
                      flush=True)
        lines += took
        if took:
            owner = state.bundle_for(entry).layer
            taken[owner] = taken.get(owner, 0) + 1

    with ThreadPoolExecutor(max_workers=server.JOB_WORKERS) as pool:
        for entry in todo:
            if not going:
                break
            try:
                characters = sum(len(sent_text(state, entry, direction))
                                 for direction in chosen)
            except ValueError as error:
                report.failed.append((entry["path"], str(error)))
                continue
            if not budget.take(characters):
                report.stopped = "the next line would cross the credit floor"
                going = False
                break
            if dry_run:
                lines += 1
                owner = state.bundle_for(entry).layer
                taken[owner] = taken.get(owner, 0) + 1
                continue
            pending.append((entry, pool.submit(takes, state, entry, chosen)))
            while len(pending) > server.JOB_WORKERS:
                settle(*pending.pop(0))
        for entry, done in pending:
            settle(entry, done)
    report.filled[bank] = lines
    report.layers[bank] = taken
    by_path = {entry["path"]: entry for entry in entries}
    marks = shown(state, per_layer(state, [by_path[path] for path in marked]))
    if dry_run:
        print(f"{bank}: {len(marked)} to mark no speech{marks}, {lines} lines to take"
              f"{shown(state, taken)}, {lines * len(chosen)} takes, "
              f"{budget.characters - start} characters")
        return going
    for bundle in state.bundles.values():
        bundle.audio_cache.save()
    if marked:
        state.run_voice_progress()
    report.marked[bank] = len(marked)
    report.suspects[bank] = suspects
    print(f"{bank}: {len(marked)} marked no speech{marks}, {lines} lines taken"
          f"{shown(state, taken)}, {made} candidates, {suspects} suspect, "
          f"{len(waiting) - lines} left", flush=True)
    return going


def fill(state: server.State, banks: list[str], floor: float = FLOOR_PERCENT,
         rate: float = BOUND_RATE, dry_run: bool = False, limit: int | None = None,
         tone: str | None = None, directions: list[str] | None = None,
         layer: str | None = None) -> Report:
    """Give the named banks' lines a candidate each, in order, under the
    credit floor: every layer's lines, or only one layer's; with a limit, at
    most that many lines over the run, for a trial; with a tone, only that
    tone's lines; with directions, one take per direction, the last saved as
    the direction of each line taken. It first rebuilds the stale mod
    layers it fills (module doc)."""
    if tone is not None and tone not in tones.TONES:
        raise BaselineError(f"unknown tone {tone!r}; use one of {', '.join(tones.TONES)}")
    if layer is not None and layer not in state.bundles:
        raise BaselineError(f"{layer} has no voice lines of its own; the voiced layers are "
                            f"{', '.join(state.bundles)}")
    for bank in banks:
        if not dry_run:
            require_voices(state, bank)
    report = Report()
    mods = [name for name, bundle in state.bundles.items()
            if bundle.mod and layer in (None, name)]
    if mods and dry_run:
        report.rebuilt = rebuild.stale(state.layout, mods)
        if report.rebuilt:
            print(f"a run would rebuild {', '.join(report.rebuilt)} first; these counts read "
                  f"the last build", flush=True)
    elif mods:
        report.rebuilt = rebuild.rebuild(
            state.layout, mods, note=lambda text: print(f"{state.tool}: {text}", flush=True))
        if report.rebuilt:
            state.catalog(reload=True)
    for bank in banks:
        # A layer read-only here went stale after its rebuild (plan/261104-1610/I4).
        locked = next((entry for entry in bank_entries(state, bank, layer)
                       if entry.get("read_only")), None)
        if locked is not None and not dry_run:
            raise BaselineError(f"{state.bundle_for(locked).layer}'s lines are read-only, so "
                                f"nothing was spent: {locked['read_only']}; run again")
    used: int | None = None
    if state.client.has_key:
        counter = state.client.subscription()
        used, monthly = counter.get("character_count"), counter.get("character_limit")
        if not isinstance(used, int) or not isinstance(monthly, int):
            raise BaselineError("ElevenLabs did not report the character counter")
        budget = Budget(available=monthly - used - monthly * floor / 100, rate=rate)
        print(f"credits: {used} of {monthly} used; this run may spend "
              f"{max(budget.available, 0):.0f} at {rate} per character, keeping {floor}% "
              f"of the month", flush=True)
    elif dry_run:
        budget = Budget(available=math.inf, rate=rate)
    else:
        raise BaselineError(f"{eleven.KEY_NAME} is not set")
    for bank in banks:
        left = None if limit is None else limit - sum(report.filled.values())
        if left is not None and left <= 0:
            break
        if not fill_bank(state, bank, budget, report, dry_run, left, tone, directions, layer):
            break
    if report.split_twins:
        print(f"skipped {len(report.split_twins)} female twins whose texts differ: "
              + ", ".join(report.split_twins))
    for path, error in report.failed:
        print(f"failed {path}: {error}")
    if report.stopped:
        print(f"stopped: {report.stopped}; run again to go on")
    if not dry_run and sum(report.filled.values()):
        print("review the candidates in `just voice-ui`, Review; Use publishes one", flush=True)
    if not dry_run and used is not None and budget.characters:
        moved = state.client.subscription().get("character_count")
        if isinstance(moved, int):
            print(f"the counter moved {moved - used} for {budget.characters} characters sent "
                  f"({(moved - used) / budget.characters:.2f} per character; it may still lag)")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    cloning = commands.add_parser("clone", help="clone a bank's voice and audition its tones")
    cloning.add_argument("bank", help="a voice bank key, e.g. d/m")
    cloning.add_argument("--layer", help=argparse.SUPPRESS)  # refused: voices are core's
    cloning.add_argument("--tone", default=tones.DEFAULT_TONE, choices=tones.TONES,
                         help="clone this tone its own voice, for a bank that has its "
                              "base voice (default: the base voice)")
    cloning.add_argument("--dry-run", action="store_true",
                         help="print the sample it would clone, and stop")
    filling = commands.add_parser("fill", help="give every line of the banks one candidate")
    filling.add_argument("banks", nargs="+", help="voice bank keys, filled in this order")
    filling.add_argument("--layer", help="fill only this layer's lines (default: every "
                                          "layer's lines of the banks)")
    filling.add_argument("--floor", type=float, default=FLOOR_PERCENT,
                         help="the percent of the month's credits to leave unspent")
    filling.add_argument("--rate", type=float, default=BOUND_RATE,
                         help="credits counted per character sent")
    filling.add_argument("--dry-run", action="store_true",
                         help="count the lines and characters, and spend nothing")
    filling.add_argument("--limit", type=int,
                         help="take at most this many lines over the run, spread over each bank")
    filling.add_argument("--tone", choices=tones.TONES, help="take only the lines of this tone")
    filling.add_argument("--direction", action="append", dest="directions",
                         help="send this direction and save it as each taken line's own; "
                              "repeat for one take per direction, \"\" for none, the last "
                              "saved")
    args = parser.parse_args(argv)
    if args.command == "clone" and args.layer is not None:
        print(f"voice-clone: voices are core's (TOOL-0568); every layer's lines of a bank "
              f"speak with core's voice, so clone {args.bank} without --layer",
              file=sys.stderr)
        return 1
    state = server.State(server.REPO_ROOT, server.mw_data_dir(), tool=f"voice-{args.command}")
    try:
        if args.command == "clone":
            clone(state, args.bank, args.dry_run, args.tone)
        else:
            report = fill(state, args.banks, args.floor, args.rate, args.dry_run, args.limit,
                          args.tone, args.directions, args.layer)
            if report.failed or report.stopped:
                return 1
    except (BaselineError, server.ApiError, eleven.ElevenError, layer_lines.StaleBuild,
            rebuild.RebuildError) as error:
        print(f"voice-{args.command}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
