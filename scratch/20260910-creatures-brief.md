# Brief: creature names (pass 7, 2026-09-10)

ROADMAP pass 7 "Flavor and whimsy": names where a 1:1 rendering is flat and
a bolder one fits the world. This brief covers the Creature records; read
GUIDELINES.md "Names" and "No calques" first, and DECISIONS 33 (coinages),
38 (other translations are informative only), 25 (31 characters) and 152
(the spell-name pass, whose rulings this pass follows).

## The set

`tmp/pass7/creatures.tsv`: all 396 Creature records, columns id, en
(English name), es (current Spanish), kind, script. 225 distinct English
names; the slices are alphabetical by English, so twins (same English on
several ids) sit together. About half the rows are proper names (the
Dagoth kin, unique NPC creatures, gods) that stay as they are; they are in
the file so you can check the epithets next to them ("Beldoh the Undying",
"Old Blue Fin", "The Good Beast", "Draugr Lord Aesliip", "Warchief Durgoc").

The name is what the player sees over the creature, in the combat and
journal text ("Killed: Kwama Forager"), in the bestiary books, and in
what NPCs say. Many creature names are also topic ids and are quoted in
dialogue hundreds of times (bonelord 62, game rat 30); `just ctx Creature
<id>` prints the record, its English and the topic ids that carry the same
name, and `rg -i "<english name>" tmp/aligned.tsv` shows every prose line
that quotes it in both languages.

## What a good name is

1. **Faithful in sense.** A player who knows the English must recognize
   the creature. Flavor lives in the wording, never in a new meaning.
   Read what the thing is before choosing: a Pack Guar carries packs, a
   Game Rat is hunted as game, a Pack Rat hoards, a Boarmaster rides and
   handles the bristleback boars, a Lightkeeper Grahl guards a light, a
   Bonelord is the greater undead that rules bonewalkers. Bestiary books
   and quest journals settle these ("Guide to Vvardenfell", the Bloodmoon
   Skaal quests); cite the record id in the note.
2. **The English register.** Plain English gets plain Spanish ("Snow
   Wolf"), a coinage gets a coinage on a native pattern ("Bonewalker",
   "Bonewolf", "Slaughterfish", "Nix-Hound", "Cliff Racer" -> Riscazor,
   DECISIONS 33), a taxonomic or lore word stays (kagouti, alit, shalk,
   scrib, netch, guar, durzog, grahl, riekling, draugr, dremora, daedroth,
   clannfear, ogrim, dreugh, atronach, spriggan, horker, udyrfrykte). A
   real English word gets the real Spanish word; "X de Y" is the last
   resort (GUIDELINES "Names").
3. **Not a calque.** Spanish word order: the head noun first, the
   modifier after ("Reina kwama", "Centurión esfera", "Netch toro",
   DECISIONS 76). A name that copies the English order ("Espíritu oso"
   for Spirit Bear, which is a bear) is a rewrite. Race and species words
   stay lower case after the head ("Guerrero kwama", "Esqueleto pirata").
4. **One family, one pattern.** The Blighted/Diseased pairs (infestado /
   enfermo), the Kwama castes, the Skeleton ranks, the Centurion kinds
   (Morrowind's "Centurion Sphere" and Tribunal's "Sphere Centurion" are
   the same machine and keep one Spanish name), the Atronachs, the
   Bonewalker/Bonelord family, the Grahl and Riekling kinds, the Goblin
   ranks, the Guar kinds, the Rat kinds, the Wolf and Bear kinds, the
   Ancestor Ghost / Greater Ancestor Ghost pair each keep one construction
   across every member, and the family word is the same word everywhere.
   "Greater" and "Lesser" form a ladder; keep the ladder's words distinct
   and ordered and put them where Spanish puts them ("Muerto viviente
   mayor", not "Gran muerto viviente").
5. **Sentence case**, proper nouns capitalized, 31 characters at most
   (`len(es_new) <= 31`).
6. **Terms already settled stay** unless the English shows them wrong.
   `just term <word>` before choosing a word another term owns. Terms
   whose id ends in `.legacy` are frozen by a migration test: propose the
   change anyway if the rule demands it, and write "legacy" in the family
   column so the owner can lift the freeze; the apply step will hold those.
7. **Proper names stay.** Named individuals keep their name; only the
   epithet or title around it is reviewed ("the Undying", "the Swimmer",
   "the Good Beast", "Draugr Lord", "Warchief", "Ghost of", "Wraith of").
   "Vivec", "Almalexia", "Hircine", "Dagoth Ur" are untouchable.
8. **Unique.** Two different English names never share one Spanish name
   (the Centurion Sphere / Sphere Centurion case is the one accepted
   exception; name it in the note); twins keep one Spanish name.

A name that is already all of this stays. Expect to keep most rows; the
pass is for the ones that are flat, wrong, off-register, calqued or
inconsistent with their family, not for touching everything.

## What to check before proposing

- `just ctx Creature <id>` for anything whose sense you are not sure of;
  `rg -i "<english name>" tmp/aligned.tsv` for the prose that quotes it. A
  name quoted in prose is still renamed when the rule says so; the sweep
  is done by the apply step, not by you. Note "quoted in prose (N)" so the
  owner sees the reach.
- Do not edit `src/`, `terms/` or anything under `scratch/`; write only
  your output file. Do not run scripts that write.

## Output

Write `tmp/pass7/creatures-slice-<n>.json`: a JSON list with one object
per input row you want changed, in input order (rows you keep are
omitted); twins get one object each:

    {"id": "...", "en": "...", "es": "<current>", "es_new": "<proposal>",
     "family": "<family word, 'legacy', or empty>",
     "note": "<one line: what was wrong and why this; evidence for a lore call>"}

Return, as your final text: kept/changed counts, the family-level changes
you made (one line each), and every row where you hesitated between two
renderings, with both and your pick. Nothing else.
