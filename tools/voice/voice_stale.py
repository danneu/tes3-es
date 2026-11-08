"""List generated voice clips whose source text no longer matches the record.

A layer's voice provenance file records, per clip path (e.g. "a/m/Atk_AM009.mp3"),
the Spanish text the clip was synthesized from. A dialogue record whose
current text differs from that has a stale clip that must be regenerated.

The female twin of a line split by player sex plays its male line's clip
(DEC-0388(3)), so its feminine text is no sign of a stale clip: only
the male line is compared (align.player_sex_copy_of). A twin on its own
path (align.twin_sound, DEC-0399(3)) has its own clip and is compared.

A record is compared with the clip's `source_text` when the entry has
one, else its synthesis `text` (`recorded_texts`), both after
`normalize_voice_text` (tools/voice/ui/catalog.py): case, punctuation,
pauses, doubled letters and `*emphasis*` do not count, only a change of
words does. A respelling for the synthesis ("doon-mer") is seen through
only by `source_text`. A clip no DialogueInfo plays, only a script Say,
is compared with what the Say speaks: its subtitle, or the MessageBox
before it where a `voice-box-says` row links them
(tools/voice/ui/catalog.py#say_text), so an edit of that box makes the
clip stale. This is a report, not a gate: the `voice-text`
gate (tools/checks/voice_text.py) holds a line to its clip, and this list
says which clips to regenerate. Run it after any pass that edits voiced
lines.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from tools.tree import align
from tools.voice.ui.catalog import BoxLink, normalize_voice_text, parse_says, say_text


def clip_key(sound_path: str) -> str:
    """The provenance key of the clip a sound path plays. A `.wav` path
    plays the `.mp3` of the same name, as every clip is (DaedraAzura's
    `Say "Vo\\Misc\\DA_AzuraIntro1.wav"`), so it keys that `.mp3`."""
    parts = sound_path.replace("\\", "/").split("/")
    if parts and parts[0].lower() == "vo":
        parts = parts[1:]
    key = "/".join(parts)
    if key.lower().endswith(".wav"):
        key = key[:-4] + ".mp3"
    return key


def recorded_texts(provenance: dict[str, dict[str, object]]) -> dict[str, tuple[str, str]]:
    """Lowercased clip key -> (the record text the clip stands for, the text
    it was synthesized from), for the clips that store one. The two differ
    where the synthesis text respells a word ("doon-mer" for "dunmer"), so a
    record is compared with `source_text` when the entry has it. Shared with
    the voice-text gate (tools/checks/voice_text.py)."""
    return {
        key.lower(): (str(entry.get("source_text", entry["text"])), str(entry["text"]))
        for key, entry in provenance.items()
        if "text" in entry
    }


def stale_says(scripts: list[dict[str, object]], by_key: dict[str, tuple[str, str]],
               links: set[BoxLink], played: set[str],
               seen: set[str]) -> list[tuple[str, str, str, str]]:
    """(clip, script id, generated text, current text) for each Say of
    `scripts` whose clip no DialogueInfo plays (`played`, folded clip keys)
    and whose spoken text (`say_text`) differs from its clip's (`by_key`,
    as `recorded_texts` builds it), once per clip (`seen`, which it fills)."""
    out: list[tuple[str, str, str, str]] = []
    for record in scripts:
        script = str(record.get("id") or "")
        for say in parse_says(str(record.get("text") or "")):
            key = clip_key(say.sound)
            current = say_text(script, say, links)
            if key.lower() in played or key.lower() not in by_key or not current.strip():
                continue
            compared, generated = by_key[key.lower()]
            if normalize_voice_text(current) != normalize_voice_text(compared) and key not in seen:
                seen.add(key)
                out.append((key, script, generated, current))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provenance", type=Path, nargs="?",
                        help="the voice provenance file (default: the layer's)")
    parser.add_argument("src_globs", nargs="*",
                        help="plugin directories (default: the records the layer ships)")
    parser.add_argument("--layer", help="the layer (default: the root layer)")
    parser.add_argument("--out", type=Path, help="write a TSV instead of stdout")
    args = parser.parse_args()
    from tools.layout import tree
    layout = tree()
    layer = layout.layer(args.layer).id
    args.provenance = args.provenance or layout.path(layer, "voice-provenance")
    from tools.voice import lines as layer_lines
    files = (list(layer_lines.plugin_files(Path(d) for d in args.src_globs)) if args.src_globs
             else layer_lines.record_files(layout, layer))

    with args.provenance.open(encoding="utf-8") as stream:
        provenance: dict[str, dict[str, object]] = json.load(stream)
    by_key = recorded_texts(provenance)

    from tools.voice import box_says
    from tools.voice.ui.catalog import box_links
    links = box_links(box_says.tables(layout, layer))

    stale: list[tuple[str, str, str, str]] = []
    seen: set[str] = set()
    scripts: list[dict[str, object]] = []
    played: set[str] = set()
    for item in files:
        before: dict[str, object] | None = None
        for record in item.records:
            prev, before = before, (record if record.get("type") == "DialogueInfo"
                                    else None)
            if record.get("type") == "Script":
                scripts.append(record)
            if record.get("type") != "DialogueInfo" or not record.get("sound_path"):
                continue
            played.add(clip_key(str(record["sound_path"])).lower())
            if (align.player_sex_copy_of(record, prev) is not None
                    and align.twin_sound(record, prev) != "own"):
                continue  # it plays its male line's clip
            key = clip_key(record["sound_path"])
            if key.lower() not in by_key:
                continue
            current = record["text"]
            compared, generated = by_key[key.lower()]
            if (
                normalize_voice_text(current) != normalize_voice_text(compared)
                and key not in seen
            ):
                seen.add(key)
                stale.append((key, record["id"], generated, current))
    stale += stale_says(scripts, by_key, links, played, seen)

    lines = ["clip\tid\tgenerated_text\tcurrent_text"]
    lines += ["\t".join(row) for row in stale]
    if args.out:
        args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        print("\n".join(lines))
    print(f"voice-stale: {len(stale)} clips whose text changed since generation", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
