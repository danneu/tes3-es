#!/usr/bin/env python3
"""Apply reviewed name proposals (pass 7) to src/.

Usage: apply_names.py <type> <slice-glob> [--write] [--decision N]

Each proposal: {"id", "en", "es", "es_new", "family", "note"}. Checks: the
record exists and its name equals `es`; `es_new` fits 31 characters; two
different English names never get one Spanish; twins (same English) get
the same Spanish. With --write: sets the name, sweeps every other record
whose English quotes the English name and whose Spanish quotes the old
Spanish name (whole-word, case kept on the first letter), renames a Topic
whose id is the old Spanish name through scripts/rename_topic.py, and
appends one terms/core entry per changed name (decision_refs = --decision).
Records in spell-nofix.txt / variety-keep.txt are never edited.
"""
import csv
import glob
import json
import re
import subprocess
import sys

sys.path.insert(0, "scripts")
import align  # noqa: E402
import variety  # noqa: E402

rtype = sys.argv[1]
pattern = sys.argv[2]
write = "--write" in sys.argv
decision = int(sys.argv[sys.argv.index("--decision") + 1]) if "--decision" in sys.argv else 0
skip = variety.read_skip(variety.DEF_SKIP)

files: dict[str, list[dict]] = {}
for path in sorted(glob.glob("src/*/*.json") + glob.glob("src/*/*/*.json")):
    files[path] = align.read_json(path)
by_key: dict[tuple[str, str], tuple[str, dict]] = {}
topics: dict[str, str] = {}
for path, recs in files.items():
    for r in recs:
        if "id" in r and "type" in r:
            by_key[(r["type"], str(r["id"]).lower())] = (path, r)
        if r.get("type") == "Dialogue" and r.get("dialogue_type") == "Topic":
            topics[str(r["id"]).lower()] = str(r["id"])

english: dict[tuple[str, str, str], str] = {}
spanish_names: dict[str, set[str]] = {}
for row in csv.DictReader(open("tmp/aligned.tsv", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
    english[(row["type"], row["id"].lower(), row["field"])] = row["en"]
    if row["type"] == rtype and row["field"] == "name":
        spanish_names.setdefault(row["es"].lower(), set()).add(row["en"].lower())

def word_re(s: str) -> re.Pattern:
    return re.compile(r"(?<![^\W\d_])" + re.escape(s) + r"(?![^\W\d_])", re.I)

def replace_keep_case(text: str, old: str, new: str) -> str:
    def sub(m: re.Match) -> str:
        found = m.group(0)
        if found[:1].isupper() and not new[:1].isupper():
            return new[:1].upper() + new[1:]
        if found[:1].islower() and new[:1].isupper() and not new.split()[0][1:2].isupper():
            return new[:1].lower() + new[1:]
        return new
    return word_re(old).sub(sub, text)

proposals: list[dict] = []
for f in sorted(glob.glob(pattern)):
    proposals.extend(json.load(open(f, encoding="utf-8")))
import os
twin_ok: set[str] = set()
if os.path.exists("tmp/pass7/twin-exceptions.json"):
    twin_ok = {i.lower() for i in json.load(open("tmp/pass7/twin-exceptions.json"))}

errors: list[str] = []
changes: dict[str, dict] = {}
new_by_en: dict[str, str] = {}
for p in proposals:
    key = (rtype, p["id"].lower())
    if key not in by_key:
        errors.append(f"{p['id']}: no such {rtype}"); continue
    path, rec = by_key[key]
    if rec.get("name") != p["es"]:
        errors.append(f"{p['id']}: current name is {rec.get('name')!r}, proposal says {p['es']!r}"); continue
    new = p["es_new"].strip()
    if new == p["es"]:
        errors.append(f"{p['id']}: unchanged"); continue
    if len(new) > 31:
        errors.append(f"{p['id']}: {new!r} is {len(new)} characters"); continue
    if p["id"].lower() in skip:
        errors.append(f"{p['id']}: in a never-edit list"); continue
    en = english.get((rtype, p["id"].lower(), "name"), p["en"])
    if en.lower() != p["en"].lower():
        errors.append(f"{p['id']}: English is {en!r}, proposal says {p['en']!r}"); continue
    if p["id"].lower() in twin_ok:
        changes[p["id"]] = {"path": path, "rec": rec, "en": en, "old": p["es"], "new": new, "note": p.get("note", ""), "sweep": p.get("sweep", True)}
        continue
    prev = new_by_en.setdefault(en.lower(), new)
    if prev != new:
        errors.append(f"{p['id']}: twins disagree for {en!r}: {prev!r} vs {new!r}"); continue
    owners = spanish_names.get(new.lower(), set()) - {en.lower()}
    if owners:
        errors.append(f"{p['id']}: {new!r} is already the name of {sorted(owners)}")
    changes[p["id"]] = {"path": path, "rec": rec, "en": en, "old": p["es"], "new": new, "note": p.get("note", ""), "sweep": p.get("sweep", True)}
# twins left unchanged
for (t, i), (path, rec) in by_key.items():
    if t != rtype or i in {k.lower() for k in changes} or i in twin_ok:
        continue
    en = english.get((t, i, "name"), "").lower()
    if en in new_by_en and rec.get("name") != new_by_en[en]:
        errors.append(f"{rec['id']}: twin of a changed name ({en!r}) was not proposed; would become {new_by_en[en]!r}")
def fold(s: str) -> str:
    return s.lower().replace("\u2019", "'")
seen_new: dict[str, str] = {}
for i, c in changes.items():
    o = seen_new.setdefault(c["new"].lower(), fold(c["en"]))
    if o != fold(c["en"]):
        errors.append(f"{i}: {c['new']!r} proposed for both {o!r} and {c['en']!r}")

# prose and name sweep
sweeps: list[tuple[str, dict, str, str, str]] = []
changed_ids = {k.lower() for k in changes}
for i, c in changes.items():
    if not c["sweep"]:
        continue
    en_re, old_re, new_re = word_re(c["en"]), word_re(c["old"]), word_re(c["new"])
    for (t, rid, field), en_text in english.items():
        if t == rtype and rid == i.lower():
            continue
        if not en_re.search(en_text):
            continue
        if (t, rid) not in by_key:
            continue
        path, rec = by_key[(t, rid)]
        if rid in skip or (t == rtype and field == "name" and (rid in changed_ids or en_text.lower() == c["en"].lower())):
            continue
        cur = rec.get(field)
        if isinstance(cur, str) and old_re.search(cur) and not new_re.search(cur):
            sweeps.append((path, rec, field, c["old"], c["new"]))
en_topics: set[str] = set()
for f in glob.glob("tmp/en/*.json"):
    for r in json.load(open(f, encoding="utf-8")):
        if r.get("type") == "Dialogue" and r.get("dialogue_type") == "Topic":
            en_topics.add(str(r["id"]).lower())
renames = sorted({(topics[c["old"].lower()], c["new"]) for c in changes.values()
                  if c["old"].lower() in topics and c["en"].lower() in en_topics})
for c in changes.values():
    if c["old"].lower() in topics and c["en"].lower() not in en_topics:
        print(f"TOPIC-SKIP {c['old']!r}: English topic is not {c['en']!r}")

print(f"{len(proposals)} proposals: {len(changes)} name changes, {len(sweeps)} field sweeps, {len(renames)} topic renames, {len(errors)} errors")
for e in errors:
    print("ERROR", e)
for path, rec, field, old, new in sweeps:
    print(f"SWEEP {rec['type']} {rec['id']} {field}: {old!r} -> {new!r}")
for old, new in renames:
    print(f"TOPIC {old!r} -> {new!r}")
leftovers = 0
for c in changes.values():
    if len(c["old"]) < 6:
        continue
    for (t, rid, field), en_text in english.items():
        if (t, rid) in by_key and t != rtype:
            cur = by_key[(t, rid)][1].get(field)
            if isinstance(cur, str) and word_re(c["old"]).search(cur) and not word_re(c["en"]).search(en_text):
                leftovers += 1
                print(f"LEFTOVER {t} {rid} {field}: {c['old']!r} in Spanish, English lacks {c['en']!r}: {cur[:80]!r}")

if write:
    if errors:
        sys.exit("refusing to write with errors")
    touched: set[str] = set()
    for c in changes.values():
        c["rec"]["name"] = c["new"]; touched.add(c["path"])
    for path, rec, field, old, new in sweeps:
        rec[field] = replace_keep_case(rec[field], old, new); touched.add(path)
    for path in touched:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(files[path], f, indent=2, ensure_ascii=False); f.write("\n")
    for old, new in renames:
        subprocess.run(["python3", "scripts/rename_topic.py", old, new] + sorted(glob.glob("src/*/")), check=True)
    if decision:
        tpath = "terms/core/collection.json"
        doc = json.load(open(tpath, encoding="utf-8"))
        ids = {t["id"] for t in doc["terms"]}
        forms_by_slug: dict[str, list[str]] = {}
        for c in changes.values():
            slug = re.sub(r"[^a-z0-9]+", "-", c["en"].lower()).strip("-") + "." + rtype.lower()
            forms = forms_by_slug.setdefault(slug, [])
            if c["new"] not in forms:
                forms.append(c["new"])
        for c in changes.values():
            slug = re.sub(r"[^a-z0-9]+", "-", c["en"].lower()).strip("-") + "." + rtype.lower()
            if slug in ids:
                print("TERM exists", slug); continue
            ids.add(slug)
            forms = forms_by_slug[slug]
            doc["terms"].append({
                "id": slug,
                "english": {"canonical": c["en"], "aliases": [], "inflections": [], "sense": f"{rtype} name."},
                "spanish": {"preferred": forms[0], "inflections": [], "alternatives": [], "unclassified": forms[1:]},
                "matching": {"policy": "legacy-v1", "forward_english_forms": [c["en"]], "forward_spanish_forms": list(forms)},
                "rationale": c["note"], "provenance": "documented",
                "rejected": [{"form": c["old"], "reason": c["note"]}] if c["old"] not in forms else [],
                "decision_refs": [decision], "historical_decision_refs": [],
                "reservations": [], "replacements": [], "retired_replacements": [],
                "exceptions": [], "legacy_notes": [], "limitations": [],
            })
        with open(tpath, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2, ensure_ascii=False); f.write("\n")
    print(f"wrote {len(changes)} names, {len(sweeps)} sweeps in {len(touched)} files; {len(renames)} topics renamed")
