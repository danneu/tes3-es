#!/usr/bin/env python3
"""The voice baseline: clone a bank's voice, then fill its lines (plan/261023-0940).

`clone` gives a bank with no voice one (plan/261023-0940/D7). It samples the
bank's longest calm English lines within ElevenLabs' instant-cloning limits
(`tools/voice/ui/server.py#check_sample_limits`), clones the sample, saves
the voice with each tone's default direction
(`tools/voice/tones.py#DEFAULT_DIRECTIONS`), and generates one test line per
tone as a voice-ui candidate for the owner to audition. A tone the owner
dislikes is re-cloned or re-directed by hand in voice-ui before the bank is
filled.

It runs the voice UI's own code in-process (`tools/voice/ui/server.py#State`),
so `just voice-ui` need not be running. It stops when the bank already has
a voice or the account has no free voice slot: the tools never delete an
ElevenLabs voice, and freeing a slot is the owner's call
(plan/261023-0940/I5).

Usage:
    python3 -m tools.voice.baseline clone <bank> [--layer ID] [--dry-run]
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from typing import Any

from tools.voice import tones
from tools.voice.ui import catalog, eleven, server


class BaselineError(RuntimeError):
    """A step the owner must resolve before the tool can go on."""


@dataclass(frozen=True)
class Audition:
    """One test take: the line it voices and the candidate made for it."""
    tone: str
    path: str
    text: str
    candidate: str


def bank_entries(state: server.State, bank: str) -> list[dict[str, Any]]:
    """Return a voice bank's catalog entries; refuse a key that is no bank."""
    built = state.catalog()
    kinds = {group["key"]: group["kind"] for group in built.groups}
    if kinds.get(bank) != "bank":
        raise BaselineError(f"{bank} is not a voice bank; the banks are race/sex keys "
                            f"such as d/m (Misc groups get a voice by hand)")
    return [entry for entry in built.files if entry["group"] == bank]


def pick_sample(state: server.State, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return the bank's longest calm lines that fit the cloning limits,
    longest first. Twins are left out: they replay their male line's audio."""
    calm = [entry for entry in entries
            if not entry.get("twin_of") and tones.prefix_tone(entry["path"]) == "calm"]
    sources = [(entry["key"], state.vo_root / catalog.english_path(entry)) for entry in calm]
    state.audio_cache.warm_durations([item for item in sources if item[1].is_file()])
    timed: list[tuple[float, dict[str, Any]]] = []
    for entry, (key, path) in zip(calm, sources):
        if path.is_file():
            seconds = state.audio_cache.duration(key, path)
            if seconds:
                timed.append((seconds, entry))
    state.audio_cache.save()
    picked: list[dict[str, Any]] = []
    total = 0.0
    for seconds, entry in sorted(timed, key=lambda item: (-item[0], item[1]["path"])):
        if len(picked) == server.MAX_SAMPLE_FILES:
            break
        if total + seconds > server.MAX_SAMPLE_SECONDS:
            continue
        picked.append(entry)
        total += seconds
    if not picked:
        raise BaselineError("the bank has no calm English line to sample")
    return picked


def free_slots(client: eleven.ElevenClient) -> int:
    """Return how many more voices the account can hold."""
    found = client.subscription()
    limit, used = found.get("voice_limit"), found.get("voice_slots_used")
    if not isinstance(limit, int) or not isinstance(used, int):
        raise BaselineError("ElevenLabs did not report the voice slots; check the account")
    return limit - used


def audition_line(entries: list[dict[str, Any]], tone: str) -> dict[str, Any] | None:
    """Return a typical line of one tone to test it on: of the lines with
    Spanish text, the one of median length."""
    lines = sorted((entry for entry in entries
                    if (entry["spanish"] or "").strip() and not entry.get("twin_of")
                    and tones.prefix_tone(entry["path"]) == tone),
                   key=lambda entry: (len(entry["spanish"]), entry["path"]))
    return lines[len(lines) // 2] if lines else None


def clone(state: server.State, bank: str, dry_run: bool = False) -> list[Audition]:
    """Clone a bank's voice, save its tones and make one test take per tone."""
    entries = bank_entries(state, bank)
    if (state.store.voice_for(bank) or {}).get("voice_id"):
        raise BaselineError(f"{bank} already has a voice; re-clone it by hand in voice-ui")
    picked = pick_sample(state, entries)
    seconds = sum(state.audio_cache.duration(entry["key"],
                                             state.vo_root / catalog.english_path(entry)) or 0.0
                  for entry in picked)
    print(f"{bank}: sample of {len(picked)} calm lines, {seconds:.1f} s")
    for entry in picked:
        print(f"  {catalog.english_path(entry)}  {entry['english']}")
    if dry_run:
        return []
    if not state.client.has_key:
        raise BaselineError(f"{eleven.KEY_NAME} is not set")
    if free_slots(state.client) <= 0:
        raise BaselineError("the ElevenLabs account has no free voice slot; free one by "
                            "hand (the tools never delete a voice) and run this again")
    sample = state.build_sample(bank, [entry["path"] for entry in picked])
    label = next(group["label"] for group in state.catalog().groups if group["key"] == bank)
    made = state.create_voice(bank, sample["sample"], f"{label} (auto, calm)")
    voice = dict(made["group"])
    voice["tones"] = {name: {"direction": direction}
                      for name, direction in tones.DEFAULT_DIRECTIONS.items() if direction}
    state.store.set_voice(bank, voice)
    print(f"{bank}: voice {made['voice_id']} saved with tones "
          + ", ".join(f"{name} {direction or '(none)'}"
                      for name, direction in tones.DEFAULT_DIRECTIONS.items()))
    takes: list[Audition] = []
    for name in tones.TONES:
        entry = audition_line(entries, name)
        if entry is None:
            print(f"  {name}: no line with Spanish text to test")
            continue
        meta = state.generate(entry["path"])
        takes.append(Audition(name, entry["path"], entry["spanish"], str(meta["candidate"])))
        print(f"  {name}: {entry['path']}  {entry['spanish']}")
    print(f"audition them in `just voice-ui`, group {bank}; re-clone or re-direct a tone "
          f"there before filling the bank")
    return takes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    cloning = commands.add_parser("clone", help="clone a bank's voice and audition its tones")
    cloning.add_argument("bank", help="a voice bank key, e.g. d/m")
    cloning.add_argument("--layer", help="the layer (default: the root layer)")
    cloning.add_argument("--dry-run", action="store_true",
                         help="print the sample it would clone, and stop")
    args = parser.parse_args(argv)
    state = server.State(server.REPO_ROOT, server.mw_data_dir(), args.layer)
    try:
        clone(state, args.bank, args.dry_run)
    except (BaselineError, server.ApiError, eleven.ElevenError) as error:
        print(f"voice-clone: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
