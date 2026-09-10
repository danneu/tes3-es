# Brief: artifact and unique item names (pass 7, 2026-09-10)

ROADMAP pass 7 "Flavor and whimsy": names where a 1:1 rendering is flat and
a bolder one fits the world. This brief covers the Weapon, Armor, Clothing
and MiscItem records that are not plain stock ("Iron Longsword", "Common
Shirt", "Redware Pot" are done and out of scope). Read GUIDELINES.md
"Names" and "No calques" first, and DECISIONS 24 (Goldbrand and Eltonbrand
wait for a truer rendering: "brand" is the archaic word for a blade), 25
(31 characters), 26 and 30 (sentence case), 33 (coinages), 38 (other
translations are informative only), 83(1) (Trueflame is "Llama
Verdadera"), 152, 154 and 155 (the spell, creature and NPC passes, whose
rulings this pass follows: real word for real word, coinage for coinage,
one family one pattern).

## The set

`tmp/pass7/items.tsv`: 809 rows, columns id, type, en, es, plugin, sorted
by the English with the item noun stripped so that enchantment families
("Amulet of Heartfire", "Belt of Heartfire") and twins (same English on
several ids, often `_unique` and `_unique_x`) sit together. Four kinds of
row:

- **Named artifacts and relics**: "Chrysamere", "Goldbrand", "Bittercup",
  "Wraithguard", "Spell Breaker", "Eleidon's Ward", "Fork of
  Horripilation", "Boots of Blinding Speed", "Bloodskal", "Gravedigger".
  Invented words stay as they are (Chrysamere, Umbra, Bloodskal is the
  clan's name); transparent English gets Spanish (Spell Breaker is
  "Rompehechizos", Cloudcleaver "Partidora de nubes"); an English name
  still standing untranslated ("Gravedigger", "Clanbringer", "Enamor") is
  a row to decide, not to skip. The book "Tamrielic Artifacts"
  (`just ctx Book bk_artifacts_tamriel`) and the Daedric shrine quests
  describe most of them; read the description before choosing a word.
- **Enchanted-item families**: "Cruel Flamebolt Ring", "Dire Viperblade",
  "Wild Shardstar", "Amulet of Far Silence", "Frostguard Robe", "Grey
  Shaft of Holding", the Arrow of Wasting set, the Firebite set, the
  Cruel/Dire/Wild rungs. Their enchantment is usually a Spell record of
  the same name that pass 152 already ruled on (`just term <word>`,
  `rg -i "<name>" tmp/aligned.tsv`); the item follows the spell wording
  and the rung word (Cruel "cruel", Dire "horrendo/a", Wild "desatado/a",
  Wasting "devastador/a") is the same word on every member.
- **Owner-named items**: "Caius' Ring", "Adusamsi's Robe", "Skull of
  Griss the Yellow", "Helm of Graff the White", "Mace of Aevar
  Stone-Singer". The owner's name follows the Npc record exactly (pass 155
  changed epithets and bynames: "Graff el blanco" and "Aevar Piedracantor"
  must be checked against `rg -i "graff|aevar" src/*/*Npc*`).
- **Quest and joke items**: "BanHammer", "Extra-Comfy Pillow", "Fat
  Lute", "Gambolpuddy", "Clutterbane", "Old Man's Lucky Coin",
  "Foe-Grinder", "The Chiding Cuirass", "Fenrick's Doorjam Ring",
  "Juicedaw Feather Ring", "Belt of Northern Knuck Knuck", "Todd's
  Super Tester"-style developer records ("* Sunder *", "FOR SPELL
  CASTING", "Unique Dwemer Artifact"). Read what the item is (`just ctx`,
  the dialogue that gives it) before translating the joke; a developer
  record stays as it is and is noted.

The name is what the player sees in the inventory, in the journal, in
shop lists and in what NPCs say. Some names are topic ids and many are
quoted in prose; `just ctx <Type> <id>` prints the record and its English,
and `rg -i "<english name>" tmp/aligned.tsv` shows every prose line that
quotes it in both languages.

## What a good name is

1. **Faithful in sense.** A player who knows the English must recognize
   the item. Read what the name means before choosing: "Fork of
   Horripilation" is a table fork (the Sheogorath quest), "Ward" is a
   shield, "Mail" is armor, "Shaft" is an arrow shaft, "Bittercup" is a cup,
   "Skink" is a person's name where the Npc record says so, "brand" is a
   blade. "Horca de la horripilación" (a pitchfork or gallows) is a
   rewrite. Cite the record id or the aligned line in the note for a lore
   call.
2. **The English register.** A plain name gets plain Spanish ("Blessed
   Shield" -> "Escudo bendito"), a coined compound gets a Spanish coinage
   on the verb+noun pattern of DECISIONS 152 ("Spell Breaker" ->
   "Rompehechizos", "Cloudcleaver" -> "Partidora de nubes" or
   "Partenubes"), a joke gets a joke a Spanish player laughs at, an
   archaic name gets an archaic word. A real English word gets the real
   Spanish word; "X de Y" is the last resort (GUIDELINES "Names").
3. **Not a calque.** Spanish word order and idiom: "Espada BiPolar" copies
   the English capital, "Túnica de resistencia: fuego" is a spell label
   pasted onto a robe. The article goes where Spanish puts it.
4. **One family, one pattern.** Every rung family (Cruel/Dire/Wild,
   Firebite, Wasting, the -eater/-guard/-mirror robes, the Despair
   amulets, the Heart- amulets and rings, the Hortator set, the Her
   Hand's set, the Horny Fist set, the Zenithar hands, the Dark
   Brotherhood set, the propylon indexes) keeps one construction across
   every member, and the family word is the same word everywhere. Where
   a spell of the same name exists, the item says what the spell says.
5. **Casing.** A descriptive name takes sentence case like every other
   name ("Botas de velocidad cegadora", "Escudo de Auriel", "Anillo de
   Caius"). A coined or proper artifact name keeps a capital on each
   content word ("Llama Verdadera", "Marca Dorada", "Luna-y-Estrella",
   "Rompehechizos", "Guardamano Espectral"), and those are registered in
   `scratch/20260904-case-exceptions.tsv`; write "capital" in the family
   column for any name you propose that must keep its capitals, so the
   owner can add the row. Left/right abbreviations ("izq.", "der.") and
   other DECISIONS 25 abbreviations stay. 31 characters at most
   (`len(es_new) <= 31`).
6. **Terms already settled stay** unless the English shows them wrong.
   `just term <word>` before choosing a word another term owns (ward,
   mail, dart, tanto, katana, staff, propylon, soul gem, hortator).
   Terms whose id ends in `.legacy` are frozen by a migration test:
   propose the change anyway if the rule demands it, and write "legacy" in
   the family column so the owner can lift the freeze; the apply step will
   hold those.
7. **Proper names stay.** Owners, gods, saints and places keep their
   spelling; a changed spelling is a bug to fix. Saint titles follow the
   existing "San Felms" pattern.
8. **Unique.** Two different English names never share one Spanish name;
   twins keep one Spanish name.

A name that is already all of this stays. Expect to keep most rows; the
pass is for the ones that are flat, wrong, off-register, calqued,
untranslated, miscased or inconsistent with their family, not for
touching everything.

## What to check before proposing

- `just ctx <Type> <id>` and `rg -i "<english name>" tmp/aligned.tsv` for
  anything whose sense you are not sure of. A name quoted in prose is
  still renamed when the rule says so; the sweep is done by the apply
  step, not by you. Note "quoted in prose (N)" so the owner sees the reach.
- Do not edit `src/`, `terms/` or anything under `scratch/`; write only
  your output file. Do not run scripts that write.

## Output

Write `tmp/pass7/items-slice-<n>.json`: a JSON list with one object per
input row you want changed, in input order (rows you keep are omitted);
twins get one object each:

    {"id": "...", "type": "...", "en": "...", "es": "<current>",
     "es_new": "<proposal>",
     "family": "<family word, 'legacy', 'capital', or empty>",
     "note": "<one line: what was wrong and why this; evidence for a lore call>"}

Return, as your final text: kept/changed counts, the family-level changes
you made (one line each), and every row where you hesitated between two
renderings, with both and your pick. Nothing else.
