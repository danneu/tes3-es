import sys, glob
sys.path.insert(0, "scripts")
import spell, align
text = open("spell-allow.txt", encoding="utf-8").read()
allow, ids = spell.parse_allow(text)
nofix = {l.split("#",1)[0].strip().lower() for l in open("spell-nofix.txt")} - {""}
skip = ids | nofix
seen: dict[str, str] = {}
idtoks: dict[str, set[str]] = {}
for rec in align.load_src_dirs(sorted(glob.glob("src/*/")) + ["ini"]):
    loc = spell.location(rec)
    for _, t in spell.record_texts(rec):
        for w in spell.tokens(t):
            if loc.lower() in ids:
                idtoks.setdefault(loc, set()).add(w)
            if loc.lower() in skip:
                continue
            seen.setdefault(spell.fold(w), w)
unused = sorted(allow - set(seen))
print("unused allow words:", len(unused), unused)
used = sorted(allow & set(seen))
bad = spell.hunspell([seen[f] for f in used])
redundant = [f for f in used if seen[f] not in bad]
print("allow words hunspell now accepts:", len(redundant), redundant[:20])
for i in sorted(ids):
    toks = {w for l, s in idtoks.items() if l.lower()==i for w in s}
    b = spell.hunspell(sorted(toks)) if toks else {}
    print("id row", i, "rejected words:", len(b), "record found:", bool(toks))
