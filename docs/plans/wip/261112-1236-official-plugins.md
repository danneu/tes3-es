# The official GOTY plugins in Spanish, inside the core zip

Status: draft for the owner's review (2026-11-12).

## Problem, outcome, evidence

Morrowind GOTY ships eight official plugins beside the three masters:
adamantiumarmor, bcsounds, LeFemmArmor, AreaEffectArrows, Siege at
Firemoth, EBQ_Artifact, master_index and entertainers. Release 0.0.7
translates none of them.

Problem, for a player who enables one with 0.0.7:

- Its new names and lines are English.
- Its copies of vanilla records bring English names back where it loads
  after core (armor, bows, doors, the `Warp_*` scripts).
- It writes its references into interiors under their English names.
  Core renames those interiors (DEV-CORE-4), so the references land in a
  cell no door reaches. Every one of the eight does this; together they
  write 23 such cell records. This is read from `mods/cells.py` (deleted at C2);
  nobody has seen it in game.

Outcome: release 0.0.8 ships a Spanish plugin for each official plugin,
`<plugin> (es).esp`, which loads on top of the English one. The player
downloads nothing new: the plugins sit in the core zip, switched off
until the player enables the ones they use.

Evidence:

- Inventory of new text (2026-11-12, from tes3conv dumps of the GOG
  files against the English masters):

  | Plugin            | New names | New lines | Words (about) |
  | ----------------- | --------- | --------- | ------------- |
  | adamantiumarmor   | 0         | 0         | 0             |
  | bcsounds          | 3, unseen | 0         | 0             |
  | LeFemmArmor       | 12        | 0         | 0             |
  | AreaEffectArrows  | 39        | 0         | 0             |
  | Siege at Firemoth | about 25  | 20        | 400           |
  | EBQ_Artifact      | 4         | 36        | 900           |
  | master_index      | 1         | 93        | 2,200         |
  | entertainers      | 3 books   | 177       | 7,500         |

  No line of any of them has a sound file.
- Pilot: `layers/adamantiumarmor/` built with the mod-layer tools
  unchanged, `just check adamantiumarmor` passed, and the owner saw the
  seven pieces in `Vivec, Ralen Tilvur: Herrero` with core's names
  (2026-11-12).
- The pilot needed by hand: a `layer.toml`, a pin, a Spanish header
  description, a shorter author, and a `DEVIATIONS.md` plus a row of
  `tools/checks/check_esm_reverts.py#DEVS` that state what every mod
  layer's plugin does by construction.
- One layer's check run summed to about 185 s, 43 s of it core's build.

## Decisions

- D1. Each official plugin is its own mod layer, built as Patch for
  Purists and Expansion Delay are: a pin of the English file, the
  layer's own Spanish, and a generated plugin that loads on the English
  one (DEC-0612). The pin's source is the GOTY `Data Files` folder, not
  a download page.
- D2. An official-plugin layer ships inside its parent's release folder.
  It declares so in its `layer.toml`. Such a layer has no zip, no
  `LEEME.txt` and no row of the `releases` table of its own: its plugin
  is part of core's folder and of the bundle, and core's content hash
  covers it.
- D3. In core's paste block and the bundle's, each such plugin's
  `content=` line is written commented out, after core's own lines,
  under a Spanish comment that says to uncomment the ones the player
  uses. Core's `LEEME.txt` has a section that names the eight plugins
  and says the same.
- D4. What every mod layer's plugin does by construction is stated once
  and holds for every mod layer: its header names the parent's plugins
  and the English file as masters, its author credits the translator,
  and it moves the English file's references onto the parent's renamed
  cells. `esm-reverts` accepts these for any mod layer from that one
  statement. A layer's own `DEVIATIONS.md` holds only what is particular
  to it, and a layer with nothing particular needs none.
- D5. Order: adamantiumarmor (the pilot), bcsounds, LeFemmArmor,
  AreaEffectArrows, Siege at Firemoth, EBQ_Artifact, master_index,
  entertainers. Names-only plugins come first because they need only
  term rulings; entertainers comes last because it needs its own brief.
- D6. Release 0.0.8 does not wait for entertainers (owner, 2026-11-12).
  A layer still marked `draft` ships nothing: its plugin and its paste
  line are left out of the folder.
- D7. Names follow the term store: each new term is ruled by the owner
  before its names are written, one at a time. Dialogue, journals and
  books go through a batch run with the prose brief and a per-plugin
  addendum (DEC-0051: Opus writes), then the player-sex sweep.
  entertainers gets a brief of its own for jokes, songs and verse.
- D8. No notice goes on the Nexus page for 0.0.7 (owner, 2026-11-12).
  The 0.0.8 notes say the official plugins are now supported.

## Invariants

- I1. Core's paste block, pasted unchanged, starts the game whether or
  not any official plugin is enabled: it holds no live `content=` line
  for an official plugin's Spanish.
- I2. No release folder holds a file named as an English plugin
  (plan/261111-1152/I5 already holds this for mod layers).
- I3. Every record's logic is the English plugin's; only text and the
  parent's renames differ (the mod layers' existing rule).
- I4. A change to one official plugin's layer cannot change another's
  plugin.

## Proof obligations

- PO1. `just check <layer>` passes for each of the eight layers, and
  `just check` for the tree.
- PO2. A test of the release folder: core's staged folder holds each
  non-draft official plugin's `(es)` file; its paste block names each
  one only in a commented line; a draft layer's is in neither.
- PO3. A test of D4: a new mod layer with no `DEVIATIONS.md` of its own
  passes `esm-reverts`, and one that departs in an undeclared way still
  fails.
- PO4. In game, per plugin (owner, `just play`): the plugin's content is
  in core's Spanish cell with Spanish names. The plan's commit for each
  plugin lists what to look for and the `coc` lines.
- PO5. In game, once: OpenMW starts from core's pasted block with no
  official plugin enabled, and with all eight enabled and uncommented.
- PO6. `load-order` passes for each layer with Patch for Purists and
  Expansion Delay installed, and each record an official plugin and
  Patch for Purists both write is listed and judged before its layer
  ships.
- PO7. `just check` wall time is measured before the second layer and
  after the eighth. The numbers go in the commit that adds the eighth.

## Out of scope

- OOS1. The vanilla engine (ROADMAP pass 8, parked).
- OOS2. Voice: no line of these plugins has a clip.
- OOS3. Fixes to the official plugins' own bugs (the community patches
  for them). The layers translate the GOTY files as they are.
- OOS4. Editions whose plugin files differ from GOG's. The pins name
  GOG GOTY 1.6.0.1820.

## Accepted risks

- AR1. A player uncomments a line for a plugin they have not enabled.
  OpenMW stops and names the missing file. `LEEME.txt` says to enable
  the English plugin first.
- AR2. A player without the official plugins carries eight unused small
  files in the folder.
- AR3. Check time grows with eight more layers. PO7 measures it; a
  speed-up is its own work if the owner finds the time too long.

## Rejected ideas

- RI1. One extra optional zip for the eight. A second download and a
  second paste block for about 1 MB of files that came in the GOTY box.
- RI2. One zip per plugin. Eight optional files on the Nexus page.
- RI3. One layer that holds all eight plugins. About 30 tool files
  assume one English file per mod layer, the voice tool among them; D4
  removes the per-layer copies that made this attractive.
- RI4. Spanish plugins that replace the English ones and need no
  English file. They would switch the plugin on for a player who left
  it off, and would ship Bethesda's records whole.
- RI5. A paste block that enables the English plugins too. Not every
  edition has the files, and a `content=` name listed twice stops
  OpenMW.
- RI6. Copying the pilot's `DEVIATIONS.md` and `DEVS` row seven times.
  Eight copies of one statement drift.

## Open owner calls

Asked one at a time when their plugin comes up:

- A ROADMAP pass for this work, so each commit can check it off.

## Implementation discretion

The name of the `layer.toml` key of D2, where the one statement of D4
lives, the wording of the paste block's comment, and whether the eight
layers share a brief addendum.

## Commit progress

- [x] C1. The pilot: `layers/adamantiumarmor/` as built, with its own
  `DEVIATIONS.md` and `DEVS` row for now. It loads after Patch for
  Purists, and its `clash-keep.tsv` judges the four records both write
  (PO6 for this layer).
- [x] C2. D4: the standard statement (DEV-CORE-18, DEV-CORE-19,
  TOOL-0619), `esm-reverts` reading it for every mod layer, PO3; the
  pilot's and Expansion Delay's `DEVIATIONS.md` and `DEVS` rows deleted.
  Patch for Purists keeps its own entries, which hold facts of that mod.
  The shared table covers the header and the renames; the sex splits
  and journal flags join it when a plugin with dialogue first needs them.
- [x] C3. D2, D3, D6: a layer ships in its parent's folder (`[mod]
  in_parent`, TOOL-0620); the paste block, `LEEME.txt` and the bundle;
  PO2. The commented lines come last in the bundle's block. In core's
  own block they sit before a separate Patch for Purists block, so
  core's `LEEME.txt` tells that player to move them below it.
- [x] C4. bcsounds: no new text but the launcher description. The nine
  exterior cells it shares with Patch for Purists are judged in its
  `clash-keep.tsv`: no reference is in both, so order does not matter.
  To look in game: the swamp chorus and the dragonflies outside Seyda
  Neen (`coc "Seyda Neen"`), the chorus inside
  `coc "Gnaar Mok, Choza de Rostlogi"`, and the options menu still in
  Spanish (the plugin carries stray English menu strings).
- [x] C5. LeFemmArmor: twelve armor names (owner, 2026-11-12: the
  Domina set keeps "Domina"; Gold Armor is "de oro") and the launcher
  description. Its `clash-keep.tsv` judges six records it shares with
  Patch for Purists and one cell with adamantiumarmor; where both change
  a record (a chest's name, two NPCs' skills) the plugin's copy wins, as
  in the English game. To look in game: the four gold pieces on show in
  `coc "Vivec, Redoran, Banco"`, the Domina set in the chest of
  `coc "Tel Aruhn, Aryne Telnim: Herrera"`, and Sirollus Saccus' stock
  in Ebonheart. This layer made `load-order` replay 25,200 orders and
  never end; TOOL-0621 fixed that in the commit before.
- [x] C6. AreaEffectArrows: 36 ammunition names, the shop's banner and
  cell, the launcher description. The words are core's own families
  (Cruel "cruel", Dire "horrendo", Dread "espantoso" as the Dread Curse
  spells; the head is the spell's name, "Tormenta de fuego", "Brote
  eléctrico"); the owner kept them on 2026-11-12 and parked coined
  compounds in `TODO.md`. Ammunition is in no clipping list, so the
  length is free. The plugin adds the first new interior of any mod
  layer, so it has its cell-names row (TOOL-0635): the shop is
  "Vivec, Aradraen: Flechera". To look in game: the banner and the door
  in `coc "Vivec, Cuartel Extranjero, Planta Central Inferior"`, then
  `coc "Vivec, Aradraen: Flechera"` and Aradraen's stock.
- [x] C7. Siege at Firemoth: the quest's 16 spoken lines and two
  journal entries, two topics, ten interiors, a region and 15 names. The
  words are core's: "Firemoth" stays, as Moonmoth and Frostmoth do;
  "Ward of Akavir" is "Protección de Akavir", as Eleidon's Ward is
  "Protección de Eleidon"; "Región de Firemoth"; the cells take core's
  parts ("Firemoth, Torreón", "Firemoth, Gran Salón", "Firemoth,
  Mazmorra"). Four lines gender the player and are split (DEV-FM-1).
  The plugin adds land and a journal, which the build now carries, and
  shares a greeting's neighbour with Patch for Purists (TOOL-0624). No
  value of the plugin names one of its cells by prefix, so that gap of
  C6 stays open (tools/mods/renames.py#Maps.cell). To look in game:
  Sellus Gravius' greeting and the topic "Firemoth" in
  `coc "Seyda Neen, Oficina del Censo e Impuestos"`, the crew on the
  dock behind it, the trip with Silm-Dar, `coc "Firemoth, Torreón"`,
  the shield in the tomb, and the journal.
- [x] C8. EBQ_Artifact: the quest's 13 journal entries, 23 spoken
  lines, two topics ("explorar estas ruinas", "honor familiar") and five
  names. The helm is "Casco de adamantio de Tohan", as core has "Casco
  de adamantio" and "Casco de ébano de Sarano". Eleven lines call the
  player "friend" or "stranger" and are split (DEV-EBQ-1). The plugin
  restates vanilla records, as its English does: a greeting core splits
  (now every mod layer's rule, DEV-CORE-20), and a greeting and three
  slave-pen doors that Patch for Purists fixes, whose fixes it undoes
  as the English plugin does (`layers/ebqartifact/keep/clash-keep.tsv`).
  The doors' key is now an errata fix (DEC-0626), so the layer's own
  errata puts it back; the greeting's filter is a lead judged out.
  `load-order` now reads two orders no NPC can tell apart as one
  (TOOL-0625). To look in game: "últimos rumores" in Dagon Fel, the
  brothers at Onnissiralis (`coc "Onnissiralis, Santuario"` is inside;
  they stand at the door outside), both topics, the fight, the key, the
  helm in the chest, and the journal.
- [x] C9. master_index: Folms Mirel's quest, 11 journal entries and 82
  spoken lines, eight new topics and one name. The words are core's:
  "índice propylon", "fortaleza dunmer", "cámara del propylon"; the new
  item is "Índice propylon maestro", after "Índice propylon de
  Andasreth". Seven stronghold names become topics and stay as they
  are. No line genders the player, so none is split; the one button
  that would ("I'm interested.") reads "Me interesa.", kept apart from
  core's "Estoy interesado." by a `twins-keep.tsv` row. The journal
  calls Brilnosu Llarys "he"; she is a woman in Folms Mirel's own line
  and in core, so the Spanish says so (DEV-CORE-13). The scripts' text
  and cell names are core's. To look in game: Folms Mirel in
  `coc "Caldera, Gremio de Magos"` (greeting, "trabajo", "índice
  propylon"), the index in the yurt of
  `coc "Campamento Urshilaku, Yurta de la Mujer Sabia"`, and after
  `player->additem index_master 1` and `journal MS_Master_Index 50` a
  trip out by a stronghold topic and back by a propylon.
- [x] C10. entertainers: Dulnea Ralaal's shows at the Eight Plates, 171
  lines of one topic, a second topic, two rumors, a greeting and three
  books. The owner let the song and the jokes be adapted (DEC-0628): the
  ballad is eight-syllable verse with one assonance, the joke book's
  jokes are reworded where they need it, the song titles are plain. The
  topics are "entretener a los clientes" and "patada alta". No line
  genders the player. Two English slips are not copied: "[Wipes his
  eye.]" of a woman, and "With a lute" on the line for no lute. Four
  records are shared with Patch for Purists and judged in
  `clash-keep.tsv`; as in English, the plugin's copies win. The link
  check called the topic's AddTopic dead; TOOL-0629 fixed the check. To
  look in game: Dulnea Ralaal in `coc "Balmora, Ocho Platos"` (greeting,
  "entretener a los clientes", each act), "patada alta", "últimos
  rumores" in Balmora, and the books: the ballad in
  `coc "Ald-ruhn, Aposentos Morvayn"`, the songbook in
  `coc "Balmora, Club del Muro Sur"`, the jokes in
  `coc "Seyda Neen, Casa de Fargoth"`.
- [ ] C11. README, the Nexus description and STATUS name the official
  plugins; PO5 and PO7 recorded.
