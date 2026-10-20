"""Commit 5a of drift phase 2: DialogueInfo non-text fields take the last master's value.

DECISIONS 348(3). A Spanish info pairs with the master info of the same id
under the English topic topics.tsv maps its topic to (several candidates:
the closest wins). Kept, by the three exceptions: speaker_sex (the splits),
quest_state on Journal infos (journal flags), Cell/NotCell filters and
speaker_cell (cell names), text, and the literals of script_text. Also kept:
the ids in HOLD (owner calls or later commits).

script_text is merged line by line: a master line whose logic matches one
of ours keeps our line (our literals); a master line we lack is taken from
the master, its AddTopic argument mapped to the Spanish topic id; a line of
ours the master lacks is dropped.

  python3 scratch/20261019-eval/drift/phase2/dialogfix.py [--write] [--only ID ...]
"""
from __future__ import annotations

import argparse
import collections
import difflib
import glob
import json
import re
import sys
from typing import Any

sys.path.insert(0, "scratch/20261019-eval/drift")
from common import MASTERS, PLUGINS, is_deleted, same  # noqa: E402

Info = dict[str, Any]
CELL_FILTERS = {"Cell", "NotCell"}
HOLD: dict[str, str] = {
    "613064632292223605": "compasión: TT_Compassion 100 kept (brief; master's 110 does not exist)",
    "98417052332465": "falso encarnado: TT_FalseIncarnate 55 exists, master's TT_Compassion 55 does not; owner",
    "389879302635925829": "peregrinaje: equals the live 'pilgrimage' copy of this id (TOOLING 167)",
}
QUOTED = re.compile(r'"[^"\r\n]*"?')
TEXT_ARG = re.compile(r'^\s*(showmap|choice|addtopic|messagebox|say)\b', re.I)


def norm_line(raw: str) -> str:
    """The logic of one script line: comment dropped, literals masked, the
    arguments of text-taking functions masked, case and blanks folded."""
    line = QUOTED.sub('"S"', raw)
    if ";" in line:
        line = line[: line.index(";")]
    line = " ".join(line.lower().replace(",", " ").split())
    m = TEXT_ARG.match(line)
    if m and m.group(1) in ("showmap", "addtopic"):
        return m.group(1) + " S"
    if m and m.group(1) == "choice":
        # labels masked, numbers kept
        parts = re.findall(r'"S"|\d+|[^\s"]+', line[len("choice"):])
        nums = [p for p in parts if p.isdigit()]
        return "choice " + " ".join(nums)
    return line


def logic(text: str) -> list[str]:
    return [n for n in (norm_line(r) for r in text.replace("\r", "").split("\n")) if n]


def topic_names() -> tuple[dict[str, set[str]], dict[str, str]]:
    es_to_en: dict[str, set[str]] = collections.defaultdict(set)
    en_to_es: dict[str, str] = {}
    with open("topics.tsv", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("#") or not line.strip():
                continue
            cols = line.rstrip("\n").split("\t")
            if cols[3]:
                es_to_en[cols[3].lower()].add(cols[2].lower())
                en_to_es.setdefault(cols[2].lower(), cols[3])
    return es_to_en, en_to_es


def master_infos() -> dict[tuple[str, str], Info]:
    infos: dict[tuple[str, str], Info] = {}
    for name in MASTERS:
        with open(f"tmp/en/{name}.json", encoding="utf-8") as handle:
            topic = ""
            for rec in json.load(handle):
                if rec.get("type") == "Dialogue":
                    topic = str(rec["id"]).lower()
                elif rec.get("type") == "DialogueInfo":
                    key = (topic, str(rec["id"]))
                    if is_deleted(rec):
                        infos.pop(key, None)
                    else:
                        infos[key] = rec
    return infos


def merge_script(ours: str, master: str, en_to_es: dict[str, str], notes: list[str]) -> str:
    if logic(ours) == logic(master):
        return ours
    sep = "\r\n" if "\r\n" in master or "\r\n" in ours else "\n"
    o_lines = ours.replace("\r\n", "\n").split("\n")
    m_lines = master.replace("\r\n", "\n").split("\n")
    o_norm = [norm_line(x) for x in o_lines]
    m_norm = [norm_line(x) for x in m_lines]
    out: list[str] = []
    sm = difflib.SequenceMatcher(a=m_norm, b=o_norm, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            out.extend(o_lines[j1:j2])
            continue
        # keep our comment-only and blank lines; take the master's logic lines
        for line in o_lines[j1:j2]:
            if not norm_line(line):
                out.append(line)
        for line in m_lines[i1:i2]:
            if not norm_line(line):
                continue
            m = re.match(r'^(\s*addtopic\s+)"?([^"\r\n]+?)"?\s*$', line, re.I)
            if m:
                es = en_to_es.get(m.group(2).lower())
                if es is None:
                    raise SystemExit(f"no Spanish topic for {line!r}")
                line = f'{m.group(1)}"{es}"'
            elif QUOTED.search(line) and re.match(r'^\s*(choice|messagebox|say|showmap)\b', line, re.I):
                raise SystemExit(f"master line with text: {line!r}")
            out.append(line)
            notes.append(f"+ {line}")
        for line in o_lines[j1:j2]:
            if norm_line(line):
                notes.append(f"- {line}")
    text = sep.join(out)
    if master.endswith(("\r\n", "\n")) and not text.endswith(sep):
        text += sep
    if logic(text) != logic(master):
        raise SystemExit(f"merge failed:\n{ours!r}\n{master!r}\n{text!r}")
    return text


def merge_filters(ours: list[Info], master: list[Info]) -> list[Info]:
    oc = [f for f in ours if f.get("filter_type") in CELL_FILTERS]
    mc = [f for f in master if f.get("filter_type") in CELL_FILTERS]
    if len(oc) != len(mc):
        raise SystemExit(f"cell filters differ in number: {oc} {mc}")
    out: list[Info] = []
    it = iter(oc)
    for f in master:
        out.append(next(it) if f.get("filter_type") in CELL_FILTERS else f)
    return out


def norm_filters(fs: list[Info]) -> list[Any]:
    return [dict(f, id=str(f.get("id", "")).lower()) for f in fs if f.get("filter_type") not in CELL_FILTERS]


ID_FIELDS = ("speaker_id", "speaker_race", "speaker_class", "speaker_faction", "player_faction")


def diff_info(rec: Info, last: Info) -> list[str]:
    """The fields that differ, by the rules in the docstring (none restored here)."""
    out: list[str] = []
    for f in ID_FIELDS:
        if str(rec.get(f, "")).lower() != str(last.get(f, "")).lower():
            out.append(f)
    for k in set(rec.get("data", {})) | set(last.get("data", {})):
        if k == "speaker_sex":
            continue
        if not same(rec["data"].get(k), last["data"].get(k)):
            out.append("data." + k)
    if str(rec.get("sound_path", "")).lower() != str(last.get("sound_path", "")).lower():
        out.append("sound_path")
    if not same(norm_filters(rec.get("filters", [])), norm_filters(last.get("filters", []))):
        out.append("filters")
    if logic(str(rec.get("script_text") or "")) != logic(str(last.get("script_text") or "")):
        out.append("script_text")
    journal = rec["data"].get("dialogue_type") == "Journal"
    if (not journal or str(rec["id"]) in JOURNAL_RESTORE) and rec.get("quest_state") != last.get("quest_state"):
        out.append("quest_state")
    return out


# The Morrowind copy of this entry lacks the Finished flag that the master
# and the Tribunal copy carry; a flag the master has is not one the
# translation needs to drop (DECISIONS 208(1) gave it to the Tribunal copy).
JOURNAL_RESTORE: frozenset[str] = frozenset({"31000343144618781"})
# Infos upstream re-created under new ids, paired with their English info by
# cell_parity.refit_keys (scratch/20261019-eval/drift/dialogue/unpaired-diff.tsv).
REFIT: dict[str, tuple[str, str]] = {}


def load_refit() -> None:
    with open("scratch/20261019-eval/drift/dialogue/unpaired-diff.tsv", encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            c = line.rstrip("\n").split("\t")
            REFIT[c[2]] = (c[3], c[4])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    es_to_en, en_to_es = topic_names()
    minfos = master_infos()
    load_refit()
    tally: collections.Counter[str] = collections.Counter()
    for plugin in PLUGINS:
        for path in sorted(glob.glob(f"src/{plugin}/*_Dialogue/*.json")):
            with open(path, encoding="utf-8") as handle:
                recs: list[Info] = json.load(handle)
            topic = ""
            dirty = False
            for rec in recs:
                if rec.get("type") == "Dialogue":
                    topic = str(rec["id"]).lower()
                    continue
                if rec.get("type") != "DialogueInfo" or is_deleted(rec):
                    continue
                cands = [minfos[(en, str(rec["id"]))] for en in sorted(es_to_en.get(topic, set()) | {topic})
                         if (en, str(rec["id"])) in minfos]
                if not cands and str(rec["id"]) in REFIT:
                    cands = [minfos[REFIT[str(rec["id"])]]]
                if not cands:
                    continue
                last = min(cands, key=lambda c: len(diff_info(rec, c)))
                fields = diff_info(rec, last)
                if not fields:
                    continue
                if str(rec["id"]) in HOLD:
                    print("HOLD", plugin, topic, rec["id"], fields, HOLD[str(rec["id"])], sep="\t")
                    continue
                notes: list[str] = []
                for f in fields:
                    tally[f] += 1
                    if f in ID_FIELDS:
                        notes.append(f"{f}: {rec.get(f)!r} -> {last.get(f)!r}")
                        rec[f] = last.get(f, "")
                    elif f.startswith("data."):
                        k = f[5:]
                        notes.append(f"{f}: {rec['data'].get(k)!r} -> {last['data'].get(k)!r}")
                        rec["data"][k] = last["data"][k]
                    elif f == "sound_path":
                        notes.append(f"sound_path: {rec.get(f)!r} -> {last.get(f)!r}")
                        rec[f] = last.get(f, "")
                    elif f == "filters":
                        new = merge_filters(rec.get("filters", []), last.get("filters", []))
                        notes.append(f"filters: {json.dumps(rec.get('filters'), ensure_ascii=False)} -> {json.dumps(new, ensure_ascii=False)}")
                        rec["filters"] = new
                    elif f == "script_text":
                        rec["script_text"] = merge_script(str(rec.get("script_text") or ""),
                                                          str(last.get("script_text") or ""), en_to_es, notes)
                    elif f == "quest_state":
                        notes.append(f"quest_state: {rec.get('quest_state')!r} -> {last.get('quest_state')!r}")
                        if "quest_state" in last:
                            rec["quest_state"] = last["quest_state"]
                        else:
                            rec.pop("quest_state", None)
                print("FIX", plugin, topic, rec["id"], "; ".join(notes), sep="\t")
                dirty = True
            if dirty and args.write:
                with open(path, "w", encoding="utf-8") as handle:
                    json.dump(recs, handle, indent=2, ensure_ascii=False)
                    handle.write("\n")
    print("TALLY", dict(tally))


if __name__ == "__main__":
    main()
