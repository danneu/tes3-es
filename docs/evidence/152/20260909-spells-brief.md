# Brief: spell names (pass 7, 2026-09-09)

ROADMAP pass 7 "Flavor and whimsy": names where a 1:1 rendering is flat and
a bolder one fits the world. This brief covers the Spell records; read
GUIDELINES.md "Names" and "No calques" first, and DECISIONS 33 (coinages),
38 (other translations are informative only) and 25 (31 characters).

## The set

`tmp/pass7/spells-flavor.tsv`: 858 of the 1065 Spell records, columns
id, spell_type, en, es (current Spanish), effects. Left out: 207 plain
effect names ("Absorb Agility", "Resist Fire [Ranged]"), which follow the
effect vocabulary and are not this pass's business. What is in: named
spells ("Alad's Caliginy", "Stormhand", "Wulfharth's Cups"), abilities
("Royal Blood"), powers, the 29 diseases and blights, and the systematic
families (Shrine X Skill, Wild Fortify X, TouchDrain X, Grave Curse: X,
Masterful/Assured/Surpassing X, Master X Trap, Sanguine X, Imperial X).

The name is what the player sees in the spell list, on a shrine, in a
vendor's window, and, for diseases, in the magic menu and in what NPCs say
("you have swamp fever"). Disease and a few spell names are also topic ids
and are quoted in dialogue and books; `just ctx Spell <id>` prints the
record, its English and the topic ids that carry the same name.

## What a good name is

1. **Faithful in sense.** A player who knows the English (a wiki, a
   friend) must recognize the spell. Flavor lives in the wording, never
   in a new meaning. "Wulfharth's Cups" is not "Fortuna de Wulfharth" if
   the spell is a drinking joke; find out what it does (effects column,
   `just ctx`) before choosing.
2. **The English register.** A plain English name gets a plain Spanish
   name; a playful, archaic or medical English name gets Spanish of the
   same color. Disease names are the clearest case: Rust Chancre,
   Serpiginous Dementia, Collywobbles, Droops, Rattles, Witbane,
   Helljoint, Dampworm sit between a physician's chart and a village
   nickname. Give them Spanish of that shape (a chancro, a demencia, a
   folk name built with Spanish word formation), never a real-world
   diagnosis: "Malaria" for Swamp Fever puts a mosquito disease in
   Vvardenfell. A real English word gets the real Spanish word; a coinage
   gets a coinage on a native pattern; "X de Y" is the last resort
   (GUIDELINES "Names", DECISIONS 33).
3. **Not a calque.** Word order and grammar are Spanish: "Y de X" for
   "X's Y", adjective after the noun, no English capitalization. A
   Spanish name that only sounds like a spell because it copies the
   English shape ("Guardián antepasado" for Ancestor Guardian, which is
   the guardian ancestor) is a rewrite.
4. **One family, one pattern.** The Shrine, Wild, TouchDrain, Grave
   Curse, Masterful/Assured/Surpassing, Master Trap, Sanguine, Imperial
   and Daedric families each keep one construction across every member,
   and the family word is the same word everywhere. If you change one
   member's pattern, change the family, and say so once in the note. The
   grade words (Weak/Strong/Great/Dire/Dread/Variable, Masterful/
   Assured/Surpassing) form ladders; keep each ladder's words distinct and
   ordered.
5. **Sentence case**, proper nouns capitalized, demonyms and race words
   lower case ("Velocidad daédrica", "Fuerza orca"). 31 characters at
   most (`len(es_new) <= 31`); abbreviate the way the family already does
   ("Hab. sagrada:", "[dist.]") rather than pick a different word.
6. **Effect vocabulary stays.** Where a name is built on an effect word
   (Resist, Fortify, Drain, Absorb, Restore, Cure, Immune), use the word
   the effect list uses (`src/*/01_GameSetting.json`, ids `sEffect*`),
   so the spell reads like its own effect line.
7. **Proper names stay.** Gods, saints, NPCs, places, races, "Almsivi",
   "Sanguine" as the Prince's brand (DECISIONS 22: the Sanguine adjective
   agrees with the effect noun and the item names quote the spell name
   verbatim, so a Sanguine spell rename changes the item names too;
   flag it, do not avoid it).
8. **Unique.** Two different English names never share one Spanish name;
   two records with the same English keep the same Spanish (twins are
   in your slice because the slices are alphabetical by English).

A name that is already all of this stays. Expect to keep most rows; the
pass is for the ones that are flat, wrong, off-register, calqued or
inconsistent with their family, not for touching everything.

## What to check before proposing

- `just ctx Spell <id>` for anything named after a person, a joke or an
  effect you are not sure of; `rg -i "<english name>" tmp/aligned.tsv`
  shows every prose line that quotes it, in both languages. A name quoted
  in dialogue or books is still renamed when the rule says so; the sweep
  is done by the apply step, not by you. Note "quoted in prose" in the
  note so the owner sees the reach.
- `just term <word>` before choosing a word another term already owns.
- Do not edit `src/`, `terms/` or anything under `scratch/`; write only
  your output file. Do not run scripts that write.

## Output

Write `tmp/pass7/spells-slice-<n>.json`: a JSON list with one object per
input row you want changed, in input order (rows you keep are omitted):

    {"id": "...", "en": "...", "es": "<current>", "es_new": "<proposal>",
     "family": "<family word or empty>",
     "note": "<one line: what was wrong and why this; evidence for a lore call>"}

Return, as your final text: kept/changed counts, the family-level changes
you made (one line each), and every row where you hesitated between two
renderings, with both and your pick. Nothing else.
