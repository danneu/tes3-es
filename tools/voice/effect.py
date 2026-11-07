#!/usr/bin/env python3
"""Remake a voice's takes through its current effect.

A voice in voices.json may carry an `effect`: the keyword arguments of
`tools/voice/ui/audio.py#apply_effect`. Each new take of a line that speaks
with the voice goes through it (`tools/voice/ui/server.py#line_effects`).
This command brings the takes made before the effect, or with an older
one, up to date. It works from each take's kept raw ElevenLabs file, so it
spends no credits. It remakes every take the voice made of a line that
speaks with it now, at the take's own loudness target. A promoted take's
clip is published again with its provenance's `effect` and `duration`
updated, its review kept: the owner chose the effect by ear. A take with
no raw file is reported and left as it was.

Usage: python3 -m tools.voice.effect <group>
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import sys
from typing import Any

from tools.voice.ui import audio, server, store


@dataclass
class Remade:
    takes: list[str] = field(default_factory=list)
    clips: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)


def remake(state: server.State, group: str) -> Remade:
    """Remake through `group`'s current effect each take its voice made of a
    line that speaks with it (module doc); return what changed."""
    voices = state.core().store.voices()
    config = voices.get(group)
    if not isinstance(config, dict) or not config.get("voice_id"):
        raise ValueError(f"{group} has no voice of its own")
    own = config.get("effect") or None
    done = Remade()
    for entry in state.catalog().files:
        tone = state.line_tone(entry, voices)
        if tone.error or tone.group != group:
            continue
        bundle, path = state.bundle_for(entry), entry["path"]
        effects = server.line_effects(entry, own)
        for candidate_id in bundle.store.candidate_ids(path):
            raw, normalized, meta_path = bundle.store.candidate_files(path, candidate_id)
            meta: dict[str, Any] = store.read_json(meta_path, {})
            if (meta.get("voice_id") != config["voice_id"] or meta.get("effect") == own
                    or meta.get("loudness_target") is None):
                continue
            if not raw.is_file():
                done.missing.append(f"{path} {candidate_id}")
                continue
            server.make_take(raw, normalized, float(meta["loudness_target"]), effects)
            if own:
                meta["effect"] = own
            else:
                meta.pop("effect", None)
            meta["duration"] = audio.probe_duration(normalized)
            store.write_json(meta_path, meta)
            done.takes.append(f"{path} {candidate_id}")
            made = bundle.store.provenance_for(path)
            if made is None or made.get("candidate") != candidate_id:
                continue
            bundle.store.promote(path, candidate_id, bundle.clip_path(path))
            if own:
                made["effect"] = own
            else:
                made.pop("effect", None)
            made["duration"] = meta["duration"]
            bundle.store.set_provenance(path, made)
            bundle.audio_cache.put(f"es:{entry['key']}", duration=meta["duration"] or 0.0)
            done.clips.append(path)
    for bundle in state.bundles.values():
        bundle.audio_cache.save()
    return done


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("group", help="the voice's group key in voices.json, e.g. Misc/a2-6_azura")
    args = parser.parse_args(argv)
    state = server.State(server.REPO_ROOT, server.mw_data_dir(), tool="voice-effect")
    try:
        done = remake(state, args.group)
    except (ValueError, server.ApiError) as error:
        print(f"voice-effect: {error}", file=sys.stderr)
        return 1
    for clip in done.clips:
        print(f"voice-effect: published {clip} again")
    for take in done.missing:
        print(f"voice-effect: {take} has no raw file; left as it was", file=sys.stderr)
    print(f"voice-effect: {len(done.takes)} takes remade, {len(done.clips)} clips published")
    return 1 if done.missing else 0


if __name__ == "__main__":
    sys.exit(main())
