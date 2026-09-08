#!/usr/bin/env python3
"""Reconcile the archived terminology TSVs into the version 1 core store.

This is an audit/replay tool, not an alternate editing authority. It reads
only its inputs and emits a patch by default; --write is a bulk migration
into a separately specified output directory. Never pass src/ as output.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, cast

from aligned import AlignedRow, read_aligned
from term_store import Collection, Store

JSON = dict[str, Any]
FILES = {"glossary.tsv": 4, "prose-ok.tsv": 5,
         "reserved.tsv": 5, "glossary-fix.tsv": 4}
ALIASES = {"Helmet": "Helm", "Rusty": "Rusted",
           "Daedric Prince": "Daedra Prince", "Archmage": "Arch-Mage"}

# Reviewed attribution, not a spelling-based guess about a term's sense.
# The original notes remain verbatim even where later decisions supersede them.
DECISION_TERMS: dict[int, list[str]] = {
    7: ["Yurt"], 8: ["Miner Arobar"],
    13: ["Warlock", "Warlock's Ring", "Drake", "Master", "Mistress", "Emperor",
         "Friar", "Chaplain", "Shaman", "Coven", "Scarab", "River", "Monarch", "Buoyant Armiger"],
    14: ["Manor"],
    16: ["Chest", "Chest of Drawers", "Chest of Fire", "Ancient Chest", "Large Chest",
         "Old Chest", "Small Chest", "Wooden Chest", "Salyn Sarethi's Chest"],
    17: ["Common Amulet", "Common Belt", "Common Left Glove", "Common Pants",
         "Common Right Glove", "Common Ring", "Common Robe", "Common Shirt",
         "Common Shoes", "Common Skirt"],
    18: ["Helm", "Helmet", "Greaves", "Gauntlet", "Bracer", "Cuirass"],
    19: ["Claymore"], 20: ["Belt"], 22: ["Daedra Lord", "Daedra Lords", "Daedra Prince", "Daedric Prince"],
    23: ["Rusted", "Rusty"], 24: ["Goldbrand", "Eltonbrand"],
    27: ["Nordic Fur", "Colovian Fur Helm"],
    28: ["Bloodworm Helm", "Her Hand's Greaves", "Peach Glass Pot", "Peach Glass Bowl",
         "Hide", "Dreugh Wax", "Bonemeal", "Scuttle", "Horn Lily", "Horn Lily Bulb",
         "Holly Berries", "Fearsome Grahl", "Corky", "Dwemer Coherer", "Beaker", "Cup"],
    29: ["Gateway", "Gateway Inn", "Gateway Haunt", "Gateway Inn Slave Key"],
    31: ["Wickwheat", "Hulking Fabricant", "Verminous Fabricant"],
    32: ["Bonemold"], 33: ["Marshmerrow", "Wolfsbane", "Heartwood"],
    34: ["Primate", "Ringleader", "Mastermind"],
    35: ["Bolt", "Petty Soul Gem", "Raw Adamantium", "Raw Ebony", "Dead Rat",
         "Dead Scamp", "Dead Guar", "Jinkblade", "Dart of Judgment", "Flamebolt", "Viperbolt"],
    36: ["Cliff Racer", "Racer Plumes", "Berserker", "Berserker Denmother", "Skeleton Berserker", "Berserk"],
    37: ["Scathecraw", "Scathecraw Plant", "Roobrush", "Kreshweed", "Kresh Fiber", "Hackle-lo", "Hackle-Lo Leaf", "Fire Petal"],
    43: ["Verminous Fabricant"],
    50: ["Glass", "Tower Shield", "Kwama Queen", "Bittergreen Plant", "Holly Bush", "Ordinator"],
    57: ["Tradehouse"], 60: ["Councilman", "Golden Saint"], 65: ["Outlander", "Steward"],
    66: ["Outlander", "Heartwight"], 72: ["Archmagister", "Gallant"],
}
HISTORY = {"Archmagister": [52, 71], "Gallant": [34]}
UNRESOLVED = {
    "Assassin", "Chest", "Clerk", "Club", "Comberry", "Coven", "Cup", "Diamond",
    "Expensive Shirt", "Flamebolt", "Growl", "Hand of Dagoth", "Hide", "Lantern",
    "Manor", "Master", "Mistress", "Mug", "Novice", "Poison", "Pot", "Puzzle",
    "Raw Ebony", "Raw Glass", "Recall", "Silver Flameskewer", "Silver Staff", "Smith",
    "Surpassing Sunlight", "Viperbolt", "Witch", "Glass", "Gallant", "Thug", "Old Man",
    "Finder", "Keeper", "Pickpocket", "Bolt",
}
REJECTIONS: dict[str, list[tuple[str, str]]] = {
    "Dreugh Wax": [("Cerumen", "DECISIONS 28: specifically earwax, not ordinary wax.")],
    "Bonemeal": [("Pasta de hueso", "DECISIONS 28: belongs to Bonemold; meal is ground bone.")],
    "Scuttle": [("Barrena", "DECISIONS 28: a drill bit, from misreading the nautical verb to scuttle.")],
    "Fearsome Grahl": [("Miedoso", "DECISIONS 28: frightened, the opposite of fearsome.")],
    "Bolt": [("Saeta", "DECISIONS 35: an arrow, not the crossbow Virote; valid in other English senses.")],
    "Petty Soul Gem": [("Banal", "DECISIONS 35: trivial, not the smallest size tier.")],
    "Glass": [("Cristal", "DECISIONS 50: the material is vidrio; cristal remains for crystal, not globally forbidden.")],
    "Outlander": [("extranjero", "DECISIONS 65: passport/foreigner sense loses the local suspicion of Outlander.")],
    "Steward": [("sobrecargo", "DECISIONS 65: a flight attendant or ship's purser, not the guild or House office.")],
    "Tradehouse": [("casa de comercio", "DECISIONS 57: a calque nobody says."),
                   ("posada", "DECISIONS 57: loses the trade counter."),
                   ("tienda", "DECISIONS 57: loses beds, drink and the publican.")],
    "Roobrush": [("Bermejal", "DECISIONS 37: bermejo is unfamiliar to Mexican readers."),
                 ("Matarroja", "DECISIONS 37: falsely reads as a sibling of Matalobos."),
                 ("Rastrojo", "DECISIONS 37: a basic dictionary word, not the English coinage.")],
    "Cliff Racer": [("Asolador de acantilados", "DECISIONS 36: overflows the blighted name's 31-character limit; a short Spanish coinage was preferred."),
                    ("Guñazú", "DECISIONS 36: carries nothing of the English.")],
    "Marshmerrow": [("Malvavisco", "DECISIONS 33: names the candy."),
                    ("Marismera", "DECISIONS 33: pantano is more dialect-neutral than marisma.")],
    "Goldbrand": [("Estigma", "DECISIONS 24: stigma is not brand in its archaic blade sense.")],
    "Dwemer construct": [("construcción", "DECISIONS 76: reads as a building."),
                         ("constructo", "DECISIONS 76: RPG jargon.")],
    "Tinkerer": [("Constructor", "DECISIONS 77: belongs to the Builder in Temple shrine literals.")],
    "Dwemer table set": [("juego de mesa", "DECISIONS 78: this is tableware, not a board game.")],
    "Retainer": [("Paniaguado", "DECISIONS 71: historically exact, but reads as a crony today."),
                 ("Allegado", "DECISIONS 71 explicitly rejects this alternative without a separate reason."),
                 ("Protegido", "DECISIONS 71 explicitly rejects this alternative without a separate reason.")],
    "Oathman": [("Hombre de juramento", "DECISIONS 71: gendered calque, six syllables on a badge.")],
    "Lawman": [("Hombre de ley", "DECISIONS 71: means an honest man, not the House rank."),
               ("Hombre de leyes", "DECISIONS 71: a lawyer's shingle, not the House rank."),
               ("Alguacil", "DECISIONS 71: an enforcer, not a law-learned counselor."),
               ("Legista", "DECISIONS 71 explicitly rejects this alternative without a separate reason.")],
    "Spellwright": [("Hechicero", "DECISIONS 72: belongs to the Sorcerer class and Mages Guild Magician, not Telvanni Spellwright.")],
    "Arch-Mage": [("Mago supremo", "DECISIONS 72: Spanish has archimago; supremo is reserved for Redoran Archmaster.")],
    "Archmagister": [("maestro supremo", "DECISIONS 72: reserved for Redoran Archmaster; the Mages Guild historical title also becomes archimagíster.")],
    "Associate": [("Afiliado", "DECISIONS 72 chooses Asociado for all three guilds; individual rejection reason not recorded.")],
    "Clerk": [("Escribano", "DECISIONS 72: a notary, not the rank label. Legacy prose acceptance remains; this rejection is not a global ban."),
              ("Funcionario", "Legacy note: replaced for the rank label only; remains accepted for an ordinary office clerk.")],
    "Wet Ear": [("Oreja mojada", "DECISIONS 72: meaningless calque of wet behind the ears.")],
    "Footpad": [("Bandolero", "DECISIONS 72: collides with Bandit.")],
    "Blackcap": [("Compinche", "DECISIONS 72: a crony, losing the hooded-rank sense.")],
    "Operative": [("Operario", "DECISIONS 72: a factory/manual worker, not the rank.")],
    "Thug": [("Gamberro", "DECISIONS 72: Spain slang.")],
    "Lifetaker": [("Asesino", "DECISIONS 72: collides with Assassin; Quitavidas keeps the English coinage.")],
    "Chiller": [("Verdugo", "DECISIONS 72: belongs to the Brotherhood's Executioner.")],
    "Knower": [("Sabio", "DECISIONS 72: the wise man, colliding with Mujer Sabia.")],
    "Exalted Master": [("Maestro exaltado", "DECISIONS 72: exaltado means hot-headed, not exalted.")],
    "Finder": [("Inspector", "DECISIONS 72: belongs to the Census and Excise rank.")],
    "Spymaster": [("Maestro espía", "Legacy note: a calque compound; DECISIONS 72 chooses Maestro de espías.")],
    "Diviner": [("Adivino", "DECISIONS 72: a fortune-teller, not the priestly office.")],
    "Theurgist": [("Taumaturgo", "DECISIONS 72: a thaumaturge, not a theurgist; also a class name.")],
    "Gallant": [("Galán", "DECISIONS 34: a ladies' man."),
                ("Gallardo", "DECISIONS 72 replaces the rank label with the unknighted noble Doncel; the adjective remains a legacy accepted form, not globally forbidden.")],
    "Keeper": [("Guardián", "DECISIONS 72: collides with Fighters Guild Guardian. The common-noun sense remains explicitly accepted.")],
    "Knight Bachelor": [("Caballero licenciado", "DECISIONS 72: licenciado means a graduate, not a newly dubbed knight.")],
    "Hearthfriend": [("Amigo leal", "Legacy note: drops hearth; DECISIONS 72 chooses Amigo del hogar.")],
    "Farseer": [("Visionario", "DECISIONS 72: a dreamer of schemes, not the seeing rank.")],
    "Stalker": [("Cazador", "DECISIONS 72: a hunter, not a stalker.")],
    "Fixer": [("Arreglador", "Legacy note: not a Spanish office; DECISIONS 72 chooses the Mexican word Gestor.")],
    "Deputy": [("Comisionado", "Legacy note: replaced by Delegado in DECISIONS 72; individual reason not recorded.")],
}
QUALIFICATIONS: dict[str, list[tuple[str, str]]] = {
    "Belt": [("Cinto", "DECISIONS 20: only for the 31-character name limit and the uniform Sanguine set; not a default prose synonym."),
             ("Cintos", "Plural of the documented length alternative; retained legacy acceptance, not a prose default.")],
    "Bonemold": [("pasta de hueso", "DECISIONS 32: prose names the material; item names use de hueso for length.")],
    "Gauntlet": [("Guant.", "DECISIONS 18 and 25: name-length abbreviation.")],
    "Hide": [("Piel", "Legacy note: animal-skin noun, not the spell or ordinary verb; awaiting sense separation."),
             ("Pieles", "Legacy acceptance for the animal-skin noun; awaiting sense separation.")],
}


@dataclass(frozen=True)
class LegacyLine:
    source: str
    number: int
    raw: str
    fields: tuple[str, ...]


def fold(value: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", value.lower())
                   if unicodedata.category(c) != "Mn")


def unique(forms: Iterable[str]) -> list[str]:
    result: dict[str, str] = {}
    for form in forms:
        result.setdefault(fold(form), form)
    return list(result.values())


def term_id(english: str) -> str:
    canonical = ALIASES.get(english, english)
    if canonical == "Outlander":
        return "outlander.person"
    return re.sub(r"[^a-z0-9]+", "-", fold(canonical)).strip("-") + ".legacy"


def references(note: str) -> list[int]:
    return sorted({int(n) for group in re.findall(
        r"DECISIONS\s+([0-9]+(?:\s*(?:,|and)\s*[0-9]+)*)", note)
                   for n in re.findall(r"\d+", group)})


def inventory(directory: Path) -> list[LegacyLine]:
    lines: list[LegacyLine] = []
    for filename, columns in FILES.items():
        for number, raw in enumerate((directory / filename).read_text(encoding="utf-8").splitlines(), 1):
            fields = tuple(raw.split("\t")) if raw and not raw.startswith("#") else ()
            if fields and len(fields) != columns:
                raise ValueError(f"{filename}:{number}: expected {columns} columns")
            lines.append(LegacyLine(filename, number, raw, fields))
    return lines


def word_present(form: str, text: str) -> bool:
    return re.search(r"(?<!\w)" + re.escape(fold(form)) + r"(?!\w)",
                     fold(re.sub(r"\\[nrt]", " ", text))) is not None


def exception_topic(line: LegacyLine, candidates: list[AlignedRow], forms: list[str]) -> tuple[str, str]:
    typ, rid, _field, english, reason = line.fields
    topics = {r["topic"] for r in candidates}
    if typ != "DialogueInfo":
        return "", "Non-dialogue identity has no topic."
    if len(topics) == 1:
        return next(iter(topics)), "Unique topic in frozen alignment, including stale allowances."
    # These two rows are explicitly about a copied belt line naming a ring
    # or boots. A unique actual discrepancy plus the recorded item evidence
    # resolves them; no general heuristic broadens an exception.
    if english == "Belt" and "ring and boots" in reason:
        intended = {r["topic"] for r in candidates
                    if word_present("Belt", r["en"])
                    and not any(word_present(form, r["es"]) for form in forms)
                    and any(word_present(item, r["es"]) for item in ("anillo", "zapatos"))}
        if len(intended) == 1:
            return next(iter(intended)), "Narrowed to the unique Belt discrepancy naming anillo/zapatos, as the original ring/boots reason specifies; other same-ID topics are not exempted."
    raise ValueError(f"{line.source}:{line.number}: migration blocker: ambiguous/missing topic for {typ}:{rid}: {sorted(topics)}")


def source_digest(directory: Path) -> str:
    """Hash every source path and byte, so the report can verify no src edits."""
    digest = hashlib.sha256()
    for path in sorted(directory.rglob("*.json")):
        digest.update(str(path.relative_to(directory)).encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def migrate(directory: Path, aligned: Path, source_root: Path | None = None) -> tuple[JSON, JSON]:
    lines = inventory(directory)
    indexed: dict[tuple[str, str, str], list[AlignedRow]] = defaultdict(list)
    for row in read_aligned(aligned, core_only=True):
        indexed[(row["type"], row["id"].lower(), row["field"])].append(row)
    terms: dict[str, JSON] = {}
    english_ids: dict[str, str] = {}
    ledger: list[JSON] = []
    comments = [f"{line.source}:{line.number}: {line.raw}" for line in lines if not line.fields and line.raw]
    decisions_by_term: dict[str, set[int]] = defaultdict(set)
    for number, english_forms in DECISION_TERMS.items():
        for form in english_forms:
            decisions_by_term[form].add(number)

    for line in lines:
        if line.source != "glossary.tsv" or not line.fields:
            continue
        english, preferred, raw_variants, note = line.fields
        identifier = term_id(english)
        if fold(english) in english_ids:
            raise ValueError(f"duplicate English entry: {english}")
        english_ids[fold(english)] = identifier
        variants = unique(raw_variants.split("|") if raw_variants else [])
        accepted = unique([preferred, *variants])
        refs = set(references(note)) | decisions_by_term[english]
        history = HISTORY.get(english, [])
        refs.difference_update(history)
        if identifier in terms:
            term = terms[identifier]
            if {fold(f) for f in term["matching"]["forward_spanish_forms"]} != {fold(f) for f in accepted}:
                raise ValueError(f"alias {english} has different legacy acceptance; cannot merge")
            term["english"]["aliases"].append(english)
            term["matching"]["forward_english_forms"].append(english)
            term["legacy_notes"].append(note)
            term["decision_refs"] = sorted(set(term["decision_refs"]) | refs)
            continue
        qualifications = QUALIFICATIONS.get(english, [])
        qualified = {fold(form) for form, _ in qualifications}
        inflections = ["Forastera", "Forasteros", "Forasteras"] if english == "Outlander" else []
        classified = qualified | {fold(f) for f in [preferred, *inflections]}
        unclassified = [form for form in variants if fold(form) not in classified]
        limitations = []
        if unclassified:
            limitations.append("Legacy accepted forms await linguistic classification; no morphology or sense was inferred from spelling.")
        if english in UNRESOLVED:
            limitations.append("Awaiting sense separation: overloaded legacy acceptance is preserved; human qualifications are not enforced by legacy-v1.")
        if not refs:
            limitations.append("Missing decision provenance: the original note is retained, but no clearly attributable supporting decision was recovered.")
        if english == "Dwemer construct":
            limitations.append("Historical note's substring claim is incorrect: legacy-v1 matches whole words, not Construct inside constructed. Forward trigger remains Dwemer construct; broader matching belongs to TODO 2.")
        if english in {"Arch-Mage", "Operative", "Master Thief"}:
            limitations.append("Legacy note's pending topic rename was completed by DECISIONS 72; note retained as history, not current work.")
        terms[identifier] = {
            "id": identifier,
            "english": {"canonical": english, "aliases": [],
                        "inflections": ["Outlanders"] if english == "Outlander" else [],
                        "sense": ("A person from outside local society, with the Dunmer's hint of suspicion."
                                  if english == "Outlander" else
                                  "Legacy entry; scope and qualifications are recorded in the original note. " + note)},
            "spanish": {"preferred": preferred, "inflections": inflections,
                        "alternatives": [{"form": form, "reason": why} for form, why in qualifications],
                        "unclassified": unclassified},
            "matching": {"policy": "legacy-v1", "forward_english_forms": [english], "forward_spanish_forms": accepted},
            "rationale": note,
            "provenance": "documented" if refs else "partial",
            "rejected": [{"form": form, "reason": why} for form, why in REJECTIONS.get(english, [])],
            "decision_refs": sorted(refs), "historical_decision_refs": history,
            "reservations": [], "replacements": [], "retired_replacements": [], "exceptions": [],
            "legacy_notes": [note], "limitations": limitations,
        }

    reverse_ids: dict[str, str] = {}
    for line in lines:
        if line.source != "reserved.tsv" or not line.fields:
            continue
        spanish, es_variants, english, en_variants, reason = line.fields
        identifier = english_ids[fold(english)]
        reverse_ids[fold(spanish)] = identifier
        terms[identifier]["reservations"].append({
            "spanish_forms": unique([spanish, *es_variants.split("|")]),
            "required_english_forms": unique([english, *en_variants.split("|")]), "reason": reason})
        terms[identifier]["legacy_notes"].append(reason)

    for line in lines:
        entry: JSON = {"source": line.source, "line": line.number, "raw": line.raw,
                       "kind": "row" if line.fields else "comment" if line.raw else "blank", "term_ids": []}
        if not line.fields:
            entry["disposition"] = "Preserved byte-for-byte in the archive; nonempty comments also retained as collection legacy_notes."
        elif line.source == "glossary.tsv":
            english, preferred, variant_text, _note = line.fields
            entry["term_ids"] = [english_ids[fold(english)]]
            entry["accepted_forms"] = [preferred, *(variant_text.split("|") if variant_text else [])]
            entry["disposition"] = "Imported with verbatim note and unchanged matching; case/accent-equivalent forms deduplicated."
            if english in ALIASES:
                entry["disposition"] += f" Documented alias of {ALIASES[english]}; one shared complete definition."
        elif line.source == "reserved.tsv":
            entry["term_ids"] = [reverse_ids[fold(line.fields[0])]]
            entry["disposition"] = "Imported reverse policy, retaining its separate English form list and verbatim note."
        elif line.source == "prose-ok.tsv":
            typ, rid, field, english, reason = line.fields
            if field == "name" or field.startswith("rank_names"):
                raise ValueError(f"{line.source}:{line.number}: prose exception cannot exempt names")
            forward = english_ids.get(fold(english))
            reverse = reverse_ids.get(fold(english))
            if bool(forward) == bool(reverse):
                raise ValueError(f"{line.source}:{line.number}: ambiguous or unknown exception term {english}")
            selected_id = forward or reverse
            assert selected_id is not None
            identifier = selected_id
            term = terms[identifier]
            topic, evidence = exception_topic(line, indexed[(typ, rid.lower(), field)], term["matching"]["forward_spanish_forms"])
            status = "deferred" if "book pass" in reason else "accepted"
            exception = {"term_id": identifier, "direction": "forward" if forward else "reverse",
                         "scope": "core", "type": typ, "id": rid, "field": field,
                         "topic": topic, "reason": reason, "status": status}
            term["exceptions"].append(exception)
            entry.update(term_ids=[identifier], disposition="Imported exact scoped exception with verbatim reason.",
                         topic=topic, identity_evidence=evidence, status=status)
        else:
            english, old, new, reason = line.fields
            identifier = english_ids[fold(english)]
            term = terms[identifier]
            map_refs = references(reason)
            replacement = {"old": old, "new": new, "reason": reason, "decision_refs": map_refs}
            if english == "Tower Shield":
                replacement["reason"] = reason + " Retired by DECISIONS 50: current Escudo torre rejects the upstream hyphen."
                replacement["decision_refs"] = [50]
                term["retired_replacements"].append(replacement)
                disposition = "Inactive: superseded by DECISIONS 50; the hyphenated target cannot authorize edits."
            elif fold(old) in {fold(form) for form in term["matching"]["forward_spanish_forms"]}:
                replacement["reason"] = reason + " Inactive: the current glossary explicitly accepts this old form; its note permits prose lists without the article. No separate numbered decision was recovered."
                term["retired_replacements"].append(replacement)
                disposition = "Imported inactive: old form is itself accepted by the current choice; the original glossary note is the authority, with missing numbered provenance disclosed."
            else:
                if fold(new) not in {fold(form) for form in term["matching"]["forward_spanish_forms"]}:
                    raise ValueError(f"{line.source}:{line.number}: unsupported replacement target {new}")
                if replacement not in term["replacements"]:
                    term["replacements"].append(replacement)
                disposition = "Imported active approved mapping; target is an accepted form."
            term["legacy_notes"].append(reason)
            entry.update(term_ids=[identifier], disposition=disposition)
        ledger.append(entry)

    for term in terms.values():
        term["legacy_notes"] = list(dict.fromkeys(term["legacy_notes"]))

    collection: JSON = {
        "version": 1, "id": "core", "parent": None,
        "en": [f"../../tmp/en/{name}.json" for name in ("Morrowind", "Tribunal", "Bloodmoon")],
        "es": [f"../../src/Espanol - {name}" for name in ("Bloodmoon", "Correccion Quests", "Morrowind", "Tribunal")],
        "legacy_notes": comments, "terms": sorted(terms.values(), key=lambda term: term["id"]),
    }
    report: JSON = {
        "version": 1, "frozen_alignment_sha256": hashlib.sha256(aligned.read_bytes()).hexdigest(),
        "sources": {filename: {"sha256": hashlib.sha256((directory / filename).read_bytes()).hexdigest(),
                                "rows": sum(bool(line.fields) for line in lines if line.source == filename)}
                    for filename in FILES},
        "totals": {"terms": len(terms), "legacy_lines": len(lines),
                   "exceptions": sum(len(term["exceptions"]) for term in terms.values()),
                   "deferred_exceptions": sum(ex["status"] == "deferred" for term in terms.values() for ex in term["exceptions"]),
                   "active_replacements": sum(len(term["replacements"]) for term in terms.values()),
                   "inactive_replacements": sum(len(term["retired_replacements"]) for term in terms.values())},
        "source_tree_sha256": source_digest(source_root) if source_root is not None else None,
        "blockers": [], "ledger": ledger,
    }
    return collection, report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, default=Path("terms/legacy"))
    parser.add_argument("--aligned", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--src-root", type=Path, default=Path("src"))
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.out.resolve() == Path("src").resolve() or Path("src").resolve() in args.out.resolve().parents:
        parser.error("migration output must not be in src/")
    collection, report = migrate(args.legacy, args.aligned, args.src_root)
    Store.from_documents({args.out / "core/collection.json": cast(Collection, collection)})
    outputs = {"core/collection.json": collection, "migration-report.json": report}
    if args.write:
        for relative in outputs:
            if (args.out / relative).exists():
                parser.error(f"refusing to overwrite existing migration output: {args.out / relative}")
    else:
        print("*** Begin Patch")
    for relative, content in outputs.items():
        path = args.out / relative
        rendered = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(rendered, encoding="utf-8")
        else:
            print(f"*** Add File: {path}")
            print("\n".join("+" + line for line in rendered.splitlines()))
    if not args.write:
        print("*** End Patch")


if __name__ == "__main__":
    main()
