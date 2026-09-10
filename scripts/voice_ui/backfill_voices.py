"""One-off: give the hand-made `manual` provenance entries their voice ids.

The entries written before this tool existed recorded only the voice name from
the old Misc README. This resolves those names against the account's voice list
(`GET /v1/voices`) and writes the matching `voice_id` back into
`voice/provenance.json`. A name the account does not have keeps its
`voice_name` and gets no id.

Run once: `python3 scripts/voice_ui/backfill_voices.py`
"""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any, Mapping, Sequence
import unicodedata

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from voice_ui import eleven, store
else:
    from . import eleven, store

REPO_ROOT: Path = Path(__file__).resolve().parents[2]

# The old notes name two custom clones almost identically, and one of them is
# spelled with a typo ("Sococius"). Neither can be told apart by a prefix, so
# the mapping from the note's name to the account's name is written out.
ALIASES: dict[str, str] = {
    "socucius ergalla": "Socucius Ergalla (chargen)",
    "sococius ergalla": "Socucius Ergalla (questions)",
}


def fold(name: str) -> str:
    """Casefold a voice name and drop accents, so `Rodriguez` matches `Rodríguez`."""
    decomposed = unicodedata.normalize("NFKD", str(name or ""))
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(stripped.casefold().split())


def resolve_voice_id(voice_name: str, voices: Sequence[Mapping[str, Any]]) -> str | None:
    """Return the account voice id for a recorded voice name, or None.

    An empty name resolves to nothing. A name in ALIASES is looked up under the
    account's spelling. Otherwise an exact match wins, and failing that a unique
    account name that starts with the recorded name (the library voices carry a
    trailing description, `Arturo Casares - Smooth, Rich and Tender`).
    """
    wanted = fold(voice_name)
    if not wanted:
        return None
    wanted = fold(ALIASES.get(wanted, wanted))
    exact = [
        str(voice.get("voice_id") or "") for voice in voices if fold(voice.get("name", "")) == wanted
    ]
    if len(exact) == 1:
        return exact[0] or None
    if len(exact) > 1:
        return None
    prefixed = [
        str(voice.get("voice_id") or "")
        for voice in voices
        if fold(voice.get("name", "")).startswith(wanted)
    ]
    if len(prefixed) == 1:
        return prefixed[0] or None
    return None


def backfill(entries: dict[str, Any], voices: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Resolve every manual entry's voice name; return one report row per entry."""
    report: list[dict[str, Any]] = []
    for path in sorted(entries):
        entry = entries[path]
        if not isinstance(entry, dict) or entry.get("tool") != "manual":
            continue
        if entry.get("voice_id"):
            continue
        name = str(entry.get("voice_name") or "")
        found = resolve_voice_id(name, voices)
        if found:
            entry["voice_id"] = found
        report.append({"path": path, "voice_name": name, "voice_id": found})
    return report


def main() -> int:
    """Resolve the manual entries and rewrite voice/provenance.json."""
    client = eleven.ElevenClient(eleven.api_key(REPO_ROOT))
    if not client.has_key:
        print(f"{eleven.KEY_NAME} is not set", file=sys.stderr)
        return 1
    voices = client.voices()
    print(f"{len(voices)} voices in the account")
    path = REPO_ROOT / store.PROVENANCE_FILE
    entries = store.read_json(path, {})
    report = backfill(entries, voices)
    by_id = {str(voice.get("voice_id")): str(voice.get("name")) for voice in voices}
    resolved = 0
    for row in report:
        if row["voice_id"]:
            resolved += 1
            print(f"  {row['path']}: {row['voice_name']!r} -> {row['voice_id']} "
                  f"({by_id.get(row['voice_id'], '?')})")
        else:
            print(f"  {row['path']}: {row['voice_name']!r} -> no id (name kept)")
    if report:
        store.write_json(path, entries)
    print(f"{resolved} of {len(report)} manual entries resolved; wrote {store.PROVENANCE_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
