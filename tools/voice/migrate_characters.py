#!/usr/bin/env python3
"""Move the voices from the group table to characters (plan/261109-1221/D7).

Before plan/261109-1221 a clip group owned a voice: `voice/voices.json` held
`{"groups": {<group key>: <voice>}}`, where a voice was its own fields or a
`voice_from` naming the group whose whole voice it took, and the
`voice-tones` and `videos.tsv` `voice` columns named a group. This command
makes the characters (tools/voice/characters.py) from that table, once:

- one character per group that owns a voice, groups whose voices differ in
  their notes alone sharing one;
- a bank's character named by its label (plan/261109-1221/D6), any other by its voice name
  without the voice vendor's description;
- a character whose voice ID per tone a bank's, or another one's, gives it
  borrows that voice instead of copying its ID (plan/261109-1221/D5);
- each group defaults to its own character, a `voice_from` group to its
  lender's (plan/261109-1221/D7), and each `voice` cell names the character its group
  speaks as.

`compare` proves the move changes no take (plan/261109-1221/PO1): for every group and every
row, each tone's voice ID, model, settings and effect are equal before and
after. The command refuses to write when they are not.

Usage: python3 -m tools.voice.migrate_characters [--dry-run]
"""
from __future__ import annotations

import argparse
from collections.abc import Iterable
import json
from pathlib import Path
import re
import sys
from typing import Any

from tools.voice import characters, tones
from tools.voice.ui import catalog, store

LEGACY_COLUMN: str = "voice"
# A name the voice-name rule does not give (plan/261109-1221/D5).
NAMES: dict[str, str] = {"Misc/tr_almaend": "Almalexia (final fight)",
                         "Misc/helsass": "Helseth's assassin", "Misc/yagrum": "Yagrum Bagarn"}
_VENDOR = re.compile(r"\s+-\s+.*$")
_RACE_SEX = re.compile(
    rf"\s*\((?:auto[^)]*|(?:{'|'.join(map(re.escape, catalog.RACE_NAMES.values()))})"
    rf"\s+(?:{'|'.join(catalog.SEX_NAMES.values())}))\)", re.IGNORECASE)


def is_bank(key: str) -> bool:
    return catalog.group_kind(key) == "bank"


def bank_label(key: str) -> str:
    """A bank's catalog label ("Dark Elf, male", "Ordinator")."""
    race, _, sex = key.partition("/")
    if sex:
        return f"{catalog.RACE_NAMES[race]}, {catalog.SEX_NAMES[sex]}"
    return catalog.SPECIAL_BANKS.get(key, key)


def name_for(key: str, config: dict[str, Any]) -> str:
    """The name a group's character gets (module doc)."""
    if key in NAMES:
        return NAMES[key]
    if is_bank(key):
        return bank_label(key)
    name = _RACE_SEX.sub("", _VENDOR.sub("", str(config.get("voice_name") or ""))).strip()
    return name.removeprefix("tes3-es ").strip() or key


def old_voice(voices: dict[str, dict[str, Any]], key: str,
              tone: str) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """What a group spoke a tone with before: the voice fields and effect
    of the group its `voice_from` names, else its own. Raise ValueError
    for a group with none."""
    config = voices.get(key)
    if not isinstance(config, dict):
        raise ValueError(f"{key} has no voice")
    if config.get("voice_from"):
        config = voices[str(config["voice_from"])]
    effect = config.get("effect")
    return (characters.tone_config(config, tone),
            effect if isinstance(effect, dict) and effect else None)


def _signature(config: dict[str, Any]) -> str:
    return json.dumps({k: v for k, v in config.items() if k != "note"}, sort_keys=True)


def migrate(voices: dict[str, dict[str, Any]]) -> characters.Table:
    """The characters and group defaults for an old group table."""
    owners = sorted((key for key, config in voices.items()
                     if isinstance(config, dict) and not config.get("voice_from")
                     and config.get("voice_id")),
                    key=lambda key: (not is_bank(key), key))
    table = characters.Table()
    by_signature: dict[str, int] = {}
    for key in owners:
        config = voices[key]
        signature = _signature(config)
        if signature in by_signature:
            table.groups[key] = by_signature[signature]
            continue
        cid = table.next_id()
        table.characters[cid] = {"name": name_for(key, config),
                                 **{k: v for k, v in config.items() if k != "voice_from"}}
        by_signature[signature] = table.groups[key] = cid
    # A copied voice ID borrows, from a bank before any other, then from
    # one with no effect (plan/261109-1221/D5).
    lenders: dict[str, int] = {}
    for key in sorted(owners, key=lambda key: (not is_bank(key),
                                               bool(voices[key].get("effect")), key)):
        cid = table.groups[key]
        config = table.characters[cid]
        lent = lenders.setdefault(str(config["voice_id"]), cid)
        if lent == cid:
            continue
        borrower = {k: v for k, v in config.items() if k not in characters.BORROWED_FIELDS}
        borrower["voice_from"] = lent
        trial = characters.Table(dict(table.characters), dict(table.groups))
        trial.characters[cid] = borrower
        if all(characters.voice(trial, cid, tone)["voice_id"]
               == characters.tone_config(config, tone)["voice_id"] for tone in tones.TONES):
            table.characters[cid] = borrower
    for key, config in sorted(voices.items()):
        if isinstance(config, dict) and config.get("voice_from"):
            table.groups[key] = table.groups[str(config["voice_from"])]
    return table


def compare(voices: dict[str, dict[str, Any]], table: characters.Table,
            rows: Iterable[tuple[str, str, str]]) -> list[str]:
    """The differences in what a take is made from (plan/261109-1221/PO1): for every group
    of the old table and every (path, group, old voice cell) row, each
    tone's voice ID, model, settings and effect before and after. The
    voice name may become the lender's."""
    def settings(voice: dict[str, Any]) -> dict[str, Any]:
        return {**store.DEFAULT_SETTINGS, **dict(voice.get("settings") or {})}

    cases = [(f"group {key}", key, "") for key in sorted(voices)]
    for path, group, cell in rows:
        cases.append((path, group, cell))
    out: list[str] = []
    for label, group, cell in cases:
        old_key = cell or group
        new_cell = str(table.groups[cell]) if cell else ""
        for tone in tones.TONES:
            try:
                before, effect = old_voice(voices, old_key, tone)
            except (KeyError, ValueError):
                before, effect = {}, None
            after = tones.resolve(label, group, table,
                                  {label.casefold(): tones.Override(tone=tone)}, given=new_cell)
            if not before.get("voice_id"):
                if after.voice:
                    out.append(f"{label} {tone}: had no voice, now {after.voice['voice_id']}")
                continue
            got = (after.voice.get("voice_id"), after.voice.get("model_id"),
                   settings(after.voice), after.effect)
            wanted = (before["voice_id"], before.get("model_id"), settings(before), effect)
            if got != wanted:
                out.append(f"{label} {tone}: {wanted} became {got}")
    return out


def tone_rows(paths: Iterable[Path]) -> list[tuple[Path, str, str]]:
    """Each `voice-tones` row that names a group: (table, path, group)."""
    found: list[tuple[Path, str, str]] = []
    for path in paths:
        for kept, row in _legacy_rows(path).values():
            if row.character:
                found.append((path, kept, row.character))
    return found


def _legacy_rows(path: Path) -> dict[str, tuple[str, tones.Override]]:
    """A `voice-tones` table read with its old `voice` column as the
    character cell."""
    if not path.is_file():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    if lines and LEGACY_COLUMN in lines[0].split("\t"):
        header = [tones.CHARACTER_COLUMN if cell == LEGACY_COLUMN else cell
                  for cell in lines[0].split("\t")]
        temporary = path.with_name(path.name + ".legacy")
        temporary.write_text("\n".join(["\t".join(header), *lines[1:]]) + "\n", encoding="utf-8")
        try:
            return tones.read_rows(temporary)
        finally:
            temporary.unlink()
    return tones.read_rows(path)


def main(argv: list[str] | None = None) -> int:
    from tools.layout import tree
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="compare and print, write nothing")
    args = parser.parse_args(argv)
    layout = tree()
    root = layout.layer(None).id
    legacy = layout.place(root, "characters").with_name("voices.json")
    voices = json.loads(legacy.read_text(encoding="utf-8"))["groups"]
    table = migrate(voices)
    tone_tables = [layout.place(item.id, "voice-tones") for item in layout.ordered()]
    video_table = layout.place(root, "video") / "videos.tsv"
    video_lines = video_table.read_text(encoding="utf-8").splitlines()
    header = video_lines[0].split("\t")
    column = header.index(LEGACY_COLUMN)
    video_rows = [cells for cells in (line.split("\t") for line in video_lines[1:]) if cells[0]]
    rows = [(path, "", group) for _table, path, group in tone_rows(tone_tables)]
    rows += [(f"Video/{cells[0]}/{cells[1]}", "", cells[column]) for cells in video_rows]
    differences = compare(voices, table, rows)
    for line in differences:
        print(f"migrate-characters: {line}", file=sys.stderr)
    for cid, config in sorted(table.characters.items()):
        lent = config.get("voice_from")
        defaults = sorted(key for key, value in table.groups.items() if value == cid)
        print(f"{cid}\t{config['name']}\t{'from ' + str(lent) if lent else 'own'}\t"
              f"{', '.join(defaults)}")
    if differences:
        print(f"migrate-characters: {len(differences)} differences; nothing written",
              file=sys.stderr)
        return 1
    if args.dry_run:
        return 0
    store.write_json(layout.place(root, "characters"), table.as_json())
    for path in tone_tables:
        found = _legacy_rows(path)
        if not found:
            continue
        tones.write_rows(path, {key: (kept, tones.Override(
            row.tone, row.direction, str(table.groups[row.character]) if row.character else "",
            row.hinted)) for key, (kept, row) in found.items()})
    header[column] = tones.CHARACTER_COLUMN
    for cells in video_rows:
        cells[column] = str(table.groups[cells[column]]) if cells[column] else ""
    video_table.write_text("\n".join("\t".join(cells) for cells in [header, *video_rows]) + "\n",
                           encoding="utf-8")
    legacy.unlink()
    print(f"migrate-characters: {len(table.characters)} characters written; "
          f"{legacy} removed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
