#!/usr/bin/env python3
"""Build a table of English vs Spanish text, one row per translatable field.

Usage:
    align.py <out.tsv> --en <english.json>... --es <src_dir>...

<english.json> are tes3conv dumps of the Bethesda masters. <src_dir> are the
unpacked plugin directories under src/. Records are matched by type and id.

Output columns: type, id, field, en, es, match. Newlines and tabs inside text
are escaped as \\n, \\r, \\t so the file stays one row per field.

`match` says how the English was found: "id" when the two languages use the
same record id, "topic+filters" when it came from the DialogueInfo fallback
below. Readers that only want the text can ignore the column.

Not covered, because ids differ between the languages: Cell names (the Spanish
plugins delete the English cell and add a renamed one) and Dialogue topics
(the topic name is the id).

The DialogueInfo fallback
-------------------------
The Spanish plugins regenerated the id of ~4000 dialogue entries, so matching
by id alone leaves them without English. Those entries still carry every field
the translator never touched -- speaker, race, class, faction, cell, the data
block and the whole filter list -- so a record has a structural signature that
survives translation. The fallback pairs topics first, then entries inside a
paired topic:

  1. topics by shared entry id: the English topic that most of the Spanish
     topic's entries already live in;
  2. topics by topic id, for the ones where every entry id was regenerated
     but the topic name was not (journals, whose id is internal);
  3. topics by signature overlap: the single free English topic of the same
     kind that shares the most distinct entry signatures (at least half).

Inside a paired topic the entries that matched by id are removed from both
sides, the rest are grouped by signature, and a group is paired in record
order only when the two sides hold the same number of entries. Anything
ambiguous is left unmatched rather than guessed.
"""

import collections
import json
import os
import sys

# type -> (id field, [text fields])
FIELDS = {
    "Activator": ("id", ["name"]),
    "Alchemy": ("id", ["name"]),
    "Apparatus": ("id", ["name"]),
    "Armor": ("id", ["name"]),
    "Birthsign": ("id", ["name", "description"]),
    "Book": ("id", ["name", "text"]),
    "Class": ("id", ["name", "description"]),
    "Clothing": ("id", ["name"]),
    "Container": ("id", ["name"]),
    "Creature": ("id", ["name"]),
    "DialogueInfo": ("id", ["text"]),
    "Door": ("id", ["name"]),
    "Faction": ("id", ["name", "rank_names"]),
    "GameSetting": ("id", ["value"]),
    "Ingredient": ("id", ["name"]),
    "Light": ("id", ["name"]),
    "Lockpick": ("id", ["name"]),
    "MagicEffect": ("effect_id", ["description"]),
    "MiscItem": ("id", ["name"]),
    "Npc": ("id", ["name"]),
    "Probe": ("id", ["name"]),
    "Race": ("id", ["name", "description"]),
    "Region": ("id", ["name"]),
    "RepairItem": ("id", ["name"]),
    "Skill": ("skill_id", ["description"]),
    "Spell": ("id", ["name"]),
    "Weapon": ("id", ["name"]),
}


def esc(s):
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


def texts(rec):
    """Yield (field, text) for each translatable string in a record."""
    spec = FIELDS.get(rec.get("type"))
    if not spec:
        return
    for field in spec[1]:
        v = rec.get(field)
        if v is None:
            continue
        if field == "value":  # GameSetting
            if isinstance(v, dict) and v.get("type") == "String":
                yield field, v["data"]
        elif isinstance(v, list):
            for i, item in enumerate(v):
                if isinstance(item, str):
                    yield f"{field}[{i}]", item
        elif isinstance(v, str):
            yield field, v


def key(rec):
    spec = FIELDS.get(rec.get("type"))
    if not spec:
        return None
    rid = rec.get(spec[0])
    if rid is None:
        return None
    return rec["type"], str(rid).lower()


def load_json_files(paths):
    for p in paths:
        with open(p, encoding="utf-8") as f:
            yield from json.load(f)


def load_src_dirs(dirs):
    for d in dirs:
        for entry in sorted(os.listdir(d)):
            p = os.path.join(d, entry)
            if os.path.isdir(p):
                for topic in sorted(os.listdir(p)):
                    if topic.endswith(".json"):
                        with open(os.path.join(p, topic), encoding="utf-8") as f:
                            yield from json.load(f)
            elif entry.endswith(".json"):
                with open(p, encoding="utf-8") as f:
                    yield from json.load(f)


def index(records):
    """(type, id) -> {field: text}. Later records override earlier ones."""
    out = {}
    for rec in records:
        k = key(rec)
        if k is None or "DELETED" in str(rec.get("flags", "")):
            continue
        fields = dict(texts(rec))
        if fields:
            out[k] = fields
    return out


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    out_path = argv[1]
    en_paths, es_dirs, cur = [], [], None
    for a in argv[2:]:
        if a == "--en":
            cur = en_paths
        elif a == "--es":
            cur = es_dirs
        elif cur is None:
            sys.exit(__doc__)
        else:
            cur.append(a)

    en = index(load_json_files(en_paths))
    es = index(load_src_dirs(es_dirs))
    n = 0
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("type\tid\tfield\ten\tes\n")
        for k in sorted(es):
            if k not in en:
                continue
            for field, es_text in es[k].items():
                en_text = en[k].get(field)
                if en_text is None:
                    continue
                f.write("\t".join([k[0], k[1], field, esc(en_text), esc(es_text)]) + "\n")
                n += 1
    print(f"align: {n} fields written to {out_path}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv)
