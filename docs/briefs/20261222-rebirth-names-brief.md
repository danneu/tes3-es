# Morrowind Rebirth names: brief (2026-12-22)

The names pass of the `rebirth` layer (Morrowind Rebirth 7.2, research/3
roadmap A): cell and region names first, then object names, then topic ids.
Prose comes after, and cites the names this pass settles.

Read `docs/GUIDELINES.md` first ("No calques", "Variety", "Context before
interpretation", "Names"). Then read the brief this one builds on:

- cells and regions: `docs/briefs/20261201-c15-cell-names-brief.md`;
- object names: `docs/briefs/20261129-c14-names-brief.md`;
- topic ids: `docs/briefs/20261201-c17-topic-ids-brief.md`.

Their rules on input, form, width, notes and output hold here. Where they
name `tamriel-data`, `tamriel-rebuilt`, a wave, a chunk list or a run order,
read `rebirth` or skip it. This brief says what differs.

## What binds

- Rebirth's layer sits on core alone. Core's names and terms bind. The
  Tamriel layers' do not reach this layer, and a Rebirth player loads none
  of them, but they are the same project's work: take their word for the
  same thing (`layers/tamriel-data/tables/names.tsv`,
  `layers/tamriel-data/terms/collection.json`,
  `layers/tamriel-rebuilt/tables/cell-names.tsv`) unless the record shows
  another object. An owner's ruling quoted in those briefs holds here for
  the same English word.
- Rebirth's own terms are in `layers/rebirth/terms/collection.json`; items
  show them in `term_reasons`.
- `docs/briefs/20261222-rebirth-names-words.md` settles the recurring words:
  grades, elements, suffixes (-bane, -fang), armor, creatures, keys, cards.
  Read it in full before an object-names chunk and take its word. Depart
  only when the record shows another sense, and say so in `note`.
- The cell rows are in `layers/rebirth/tables/cell-names.tsv`. Use your own
  scratch file names: other writers run beside you.
- `just ctx <type> <id> --layer rebirth` shows a record. The dry run is
  `nix develop -c just batch-apply-dry rebirth <file>`.

## Object names: a vanilla name Rebirth reworded

About 1,490 names are vanilla's with other English. An item shows core's
Spanish of its records. Compare Rebirth's English with core's English
before you write, and decide which of the two cases it is.

### Only the order or the punctuation changed

Rebirth moves the qualifier to the end so that items sort by kind in the
English inventory: "Cheap Fortify Endurance" became "Fortify Endurance:
Cheap", "Rotheran Propylon Index" became "Propylon Index: Rotheran".
Spanish names already put the noun first and the grade last.

1. Keep core's Spanish letter for letter when it already sorts as Rebirth
   means: the noun first, the quality last. "Fortify Endurance: Cheap" is
   "Poción de fortalecer resistencia barata", "Fireball: Great" "Bola de
   fuego mayor", "Propylon Index: Rotheran" "Índice propylon de Rotheran".
   A lost head word ("Potion", "Skill"), a possessive for an "of", a
   hyphen or a corrected English typo is no reason to change it either.
2. Move the qualifier to the end when core's Spanish has it in the middle
   and the pair would not sort together. This is mostly the side of a
   glove, bracer, gauntlet or pauldron: "Indoril Pauldron: Left" is
   "Hombrera Indoril izq.", not core's "Hombrera izq. Indoril". The side
   is "izq." or "der." (DEC-0310), always last.
3. Never write the English colon before a grade or a side (owner,
   2026-12-22): "Bola de fuego: mayor" is a calque of a catalogue. A colon stays only where Spanish needs one of its own, as in
   a shop sign ("Nalcarya: alquimista") or a label that names a target
   ("Compañero: curar veneno").

A new Rebirth name of the same pattern ("Burden: Wild") takes the same
form: the effect or object first, the grade last, with the word core gives
that grade in that kind of record.

### The meaning changed

Then the name is translated from Rebirth's English, not from core's. The
classes seen in the data:

- another material or make: Ice Armor to Stalhrim (`BM_Ice_Boots`);
- another weapon or armor type: Flameblade to Flameknife
  (`cruel flameblade`), a Glass Helm that is now open (`glass_helm`);
- another container or object: Chest to Box (`chest_small_01_gold_ran`),
  Goblet to Chalice (`misc_de_goblet_01_redas`);
- a quality added or dropped: Plate to Fine Plate (`misc_com_plate_01`);
- an object that is now a named artifact or has an owner: Heartfang
  (`BM_axe_Heartfang_Unique`), Veloth's Malison (`ebony_spear_hrce_unique`);
- a key that now names its lock (`key_nelothtelnaga2`);
- a spell renamed after its effect and grade: "Erelvam's Wild Sty" to
  "Blind: Wild" (`erelvam's wild sty`);
- another grade: Wild to Great (`wild reflect`);
- another effect or target (`blindself`, `p_drain_luck_q`): the record's
  effect decides;
- a creature's state or trade: Ranched Betty Netch
  (`netch_betty_ranched`), Summoned Dremora (`dremora_summon`);
- a corpse now told apart: Dead Hero to Dead Thief (`thief dead 00`);
- a document or scroll renamed (`sc_reddeath`).

Core's Spanish sometimes already says what Rebirth corrects ("Santuario de
Santa Rilms" for "Shrine of St. Rilm"): then keep it.

When the English is itself a slip, translate what the record is and say so
in `rationale`: Rebirth calls both gloves of `BM_Nordic01` "Right".

## Object names: new

- "Dunmer", "Dwemer" and "Imperial" in a name are the words Rebirth chose
  over "Dark Elf" and "Dwarven". "Dwemer Halberd" is "Alabarda dwemer";
  core's "enano/a" was for "Dwarven" (DEC-0016).
- Two Rebirth names that differ in English never share a Spanish name in
  one kind of record (TOOL-0671). Grades and tiers most of all.
- A key names its cell, person or chest with the words the cell row or the
  name row gives it. The cell rows are applied before this pass.
- A sign or banner names its place as the cell row does (DEC-0014,
  DEC-0333).
- An NPC's name that is only a name stays. A role ("Hlaalu Guard", "Dead
  Miner") is translated in the NPC's sex.

## Cells and regions

- Core's row words win over the word table of the C15 brief where they
  differ.
- "Vivec Entrance" is the district outside Vivec's gates: one Spanish
  prefix for its whole site.
- A cell that carries an English slip or a trailing space keeps its key;
  its Spanish is clean.
- "Test Cell" is a developer's cell: "kept:", with the evidence that no
  door leads there.

## Topic ids

- An id that names a place, a shop or an object takes the words of its
  applied row.
- `property` and `property listings`, `Bank`, `Petrocca bank` and
  `Briricca Bank`, `blight spores` and `blight bounties` are families: one
  Spanish word each.
