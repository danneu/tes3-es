# Brief: NPC epithets, bynames and labels (pass 7, 2026-09-10)

ROADMAP pass 7 "Flavor and whimsy": names where a 1:1 rendering is flat and
a bolder one fits the world. This brief covers the Npc records; read
GUIDELINES.md "Names" and "No calques" first, and DECISIONS 12 (Argonian
names like On-Wan stay English on purpose), 25 (31 characters), 30 and 46
(casing of ranks, demonyms and epithets), 33 (coinages), 38 (other
translations are informative only), 152 and 154 (the spell and creature
passes, whose rulings this pass follows).

## The set

`tmp/pass7/npcs.tsv`: the 392 Npc records whose Spanish name differs from
the English, columns id, en, es, plugin. The other 2649 NPCs carry their
English name unchanged (proper names) and are out of scope. The slices
are alphabetical by English, so twins (same English on several ids) sit
together. Four kinds of row:

- **Personal name plus epithet or title**: "Abbard the Wild", "Captain
  Falx Carius", "Goris the Maggot King", "Gentleman Jim Stacey", "Ghost of
  Ulfgar the Unending". The name stays; the epithet or title is reviewed.
- **Nord and Skaal bynames**: "Eydis Fire-Eye", "Godrod Hairy-Breeks",
  "Sold Fine-Hair", "Skjoldr Wolf-Runner". Transparent compounds that
  upstream translated; keep them translated, check the sense of each half
  and the Spanish word order.
- **Argonian descriptive names**: "Also-He-Washes", "Skink-in-Tree's-Shade",
  "Morning-Star-Steals-Away-Clouds", "Tern-Feather". Upstream translated
  these; keep them translated, check that every word is the right animal
  or thing (a skink is a lizard, a tern is a seabird). Opaque Argonian
  names (On-Wan, Eleedal-Lei) are not in the set except where upstream
  added an accent; leave those alone unless the accent is wrong.
- **Generic labels**: "Guard", "Dead Adventurer", "Dreamer Prophet",
  "Skaal Honor Guard", "Used Clutter Salesman", "Cattle", "Herd",
  "Todd's Super Tester Guy". Common nouns; some are quest flavor.

The name is what the player sees over the NPC, in the journal ("Killed:
..."), in the dialogue window title and in what other NPCs say. Some NPC
names are also topic ids and are quoted in prose; `just ctx Npc <id>`
prints the record, its English, the class and faction, and the topic ids
that carry the same name; `rg -i "<english name>" tmp/aligned.tsv` shows
every prose line that quotes it in both languages.

## What a good name is

1. **Faithful in sense.** A player who knows the English must recognize
   the person. Read what the epithet means before choosing: "the Fair" is
   about looks or justice (the dialogue decides), "the Seal" may be the
   animal, "the Harrier" is a hawk or a harasser, "the Crow" is a crow (a
   grajo is a rook), "Hawker" is a street seller, "Highlander" is a
   highlander, "Farseer" is a seer, "Fine-Hair" is Harald Fairhair's
   byname, "Sold" is the given name. A byname split into the wrong words
   ("Crin-Bien Vendido" for Sold Fine-Hair) is a rewrite. Cite the
   record id or the aligned line in the note for a lore call.
2. **The English register.** Plain English gets plain Spanish ("the
   Smith" -> "el Herrero"), a playful name gets a playful Spanish one on a
   native pattern ("Sugar-Lips Habasi", "Uncle Sweetshare", "Pretty
   Kitty", "Crazy-Legs Arantamo", "New-Shoes Bragor"), a rank or office
   gets the settled rank word (`just term <word>`; Hetman, Chaplain,
   Admiral, Boss, Mistress, Widow, Granny). A real English word gets the
   real Spanish word; "X de Y" is the last resort (GUIDELINES "Names").
3. **Not a calque.** Spanish word order and Spanish idiom: the head first
   ("Habasi Labios-de-Azúcar" keeps the name first because Spanish puts
   the nickname after; "Dardo Negro Adren" copies the English order and
   reads as a rank). An epithet made of a noun takes its article ("el Rey
   Larva", "la Piedra"); a byname does not. Race and species words stay
   lower case ("Inocente nórdica").
4. **One family, one pattern.** The Dead X labels, the Dreamer set, the
   Guard set (Guard, Elite Guard, Guard Captain, Hlaalu/Redoran/Telvanni
   Guard, Sharpshooter, Duke's Guard, Royal Guard, Ordinator Guard, Skaal
   Honor Guard, Company Guard), the Dark Brotherhood ranks (Apprentice,
   Journeyman, Operator, Punisher, Assassin, checked against the Faction
   rank names with `just term`), the Glenmoril witches, the Black Dart
   gang, the werewolf-victim labels (Wandering Lunatic, Insane Wanderer,
   Confused Lunatic, Gibbering Lunatic, Wandering Idiot), the Fryse Hags,
   the Smugglers, the Innocents and the Hard-Heart / Ice-Mane / Half-Troll
   pairs each keep one construction across every member, and the family
   word is the same word everywhere. Sharpshooter must be one word for the
   three houses ("Tirador de 1ª" is not a name).
5. **Casing.** A generic label made of common nouns takes sentence case
   like every other name ("Aventurero muerto", "Guardia de élite", "Profeta
   soñadora", "Ganado"); the sentence-case pass skipped Npc records on the
   premise that they were all proper names, and this pass corrects the
   ones that are not. A personal epithet keeps its capitals ("Celarus el
   Sabio", "Goris el Rey Larva"), and a byname or Argonian name keeps a
   capital on each content word with lower-case linkers ("Eydis
   Ojo-de-Fuego", "Nada-entre-Olas"). A title before a name keeps its
   capital as the first word of the label ("Duque Vedam Dren"), and only
   there. 31 characters at most (`len(es_new) <= 31`).
6. **Terms already settled stay** unless the English shows them wrong.
   `just term <word>` before choosing a word another term owns (guard,
   ordinator, dreamer, smuggler, witch, hag, werewolf, vampire, hetman).
   Terms whose id ends in `.legacy` are frozen by a migration test:
   propose the change anyway if the rule demands it, and write "legacy" in
   the family column so the owner can lift the freeze; the apply step will
   hold those.
7. **Proper names stay.** Given names and surnames are untouchable; a
   changed spelling ("Mebestien" for Mebestian) is a bug to fix. Place
   names inside an epithet follow the cell or region name if one exists
   ("of White Haven", "of Cloudrest", "of Shimmerene": check `rg` in
   `src/*/*Cell*` and `tmp/aligned.tsv` before translating or keeping).
8. **Gender.** The label follows the NPC's sex (`just ctx` prints it,
   GUIDELINES "Gendered NPC names"): "Heroína muerta", "Minera Kati",
   "Vampiresa". Check the ones upstream got wrong ("Hreirek la Canija",
   "Fjori el Recio", "Twice-Bitten").
9. **Unique.** Two different English names never share one Spanish name;
   twins keep one Spanish name.

A name that is already all of this stays. Expect to keep many rows; the
pass is for the ones that are flat, wrong, off-register, calqued,
miscased or inconsistent with their family, not for touching everything.
Developer records ("player", "dialog placeholder", "Todd's Super Tester
Guy", "Star", "Herd", "Fore Paw", "Gnaw Tooth", "Big Head") are in the
game files; check what they are before deciding, and say so in the note.

## What to check before proposing

- `just ctx Npc <id>` for anything whose sense you are not sure of;
  `rg -i "<english name>" tmp/aligned.tsv` for the prose that quotes it. A
  name quoted in prose is still renamed when the rule says so; the sweep
  is done by the apply step, not by you. Note "quoted in prose (N)" so the
  owner sees the reach.
- Do not edit `src/`, `terms/` or anything under `scratch/`; write only
  your output file. Do not run scripts that write.

## Output

Write `tmp/pass7/npcs-slice-<n>.json`: a JSON list with one object per
input row you want changed, in input order (rows you keep are omitted);
twins get one object each:

    {"id": "...", "en": "...", "es": "<current>", "es_new": "<proposal>",
     "family": "<family word, 'legacy', or empty>",
     "note": "<one line: what was wrong and why this; evidence for a lore call>"}

Return, as your final text: kept/changed counts, the family-level changes
you made (one line each), and every row where you hesitated between two
renderings, with both and your pick. Nothing else.
