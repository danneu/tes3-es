# Patch for Purists as the first mod layer: research (2026-10-22)

Status: parked. The owner decided that Patch for Purists (PfP) 5.0.7 will
be the project's first mod layer and its test of the layer system
(DECISIONS 348(4)), after the player-sex work is finished and checked.
Shape chosen by the owner: players install the English PfP from Nexus;
the layer ships a generated plugin that loads after the Spanish core
plugins and merges PfP's fixes with core's Spanish. This note is the
read-only research behind that plan; no layer exists yet.

PfP's files live in the git-ignored folder references/pfp (version
5.0.7, an ESM of 10,201 records). Its readme asks for permission before
any translation; the owner reports that the author welcomes it. Get that
in writing before a public release and credit it.

## Key finding

With PfP loaded before our plugins, most of PfP's dialogue and cell
fixes are not merely overridden but deleted: a DELETED DIAL is passed to
`eraseStatic` (apps/openmw/mwworld/esmstore.cpp#ESMStore::load, OpenMW
f4bec414), which drops the topic and every INFO loaded under it, so
core's 1,662 renamed-topic stubs remove PfP's lines in those topics.
The generator must translate PfP's English topic ids, cell names and
RefNums into core's Spanish ones.

The finding also undoes the premise of DECISIONS 348's rejected (1), "A
player who wants the fixes installs the patch". The English PfP and core
cannot be combined as they stand. Loaded before core, PfP loses its lines
in renamed topics and its fixes to every object core carries. Loaded
after core, PfP's English replaces core's Spanish.

## Proposed design: a rebased build (2026-10-22)

Proposed, not decided; it needs a DECISIONS entry. It replaces the
override plugin that the sections below assume.

Core is vanilla's English plus a translation. DECISIONS 348(3) requires
every non-text field to equal the masters, except what translating needs
(renames, player-sex splits, journal flags). `align` pairs each core
record with its English source. Applied to a different English base
(the GOG masters plus PfP), the same translation yields a complete
second build of the three Spanish plugins with PfP's fixes inside. A
player with PfP installs that build in place of core. Neither build
loads on top of the other.

The rebase takes each record of the merged English base and:

- copies the translation from core where the English under a field is
  unchanged;
- flags a field whose English PfP changed (stale; to review);
- flags a record PfP adds (new; to translate);
- applies core's renames and player-sex splits to PfP's records, with
  PfP's filters, result scripts and order;
- rewrites script sources through core's English-to-Spanish literal
  map and the rename maps, and flags a literal the map lacks;
- drops a corrections row whose `was` PfP already changed (45 rows
  today), and flags the one PfP fixes differently.

Why it beats the override plugin:

- No load-order rules: PfP's fixes are already in the Spanish records,
  so the DELETED stubs remove only English lines.
- One mechanism covers PfP's text fixes, its new records and every later
  PfP release: rebuild, then review what is stale or new.
- The three-way script merge shrinks to the scripts where core changes
  more than literals and names.

Costs and risks:

- Two full builds to release and check; the layer's check set roughly
  doubles the check time.
- A player switches builds to add or drop PfP; no single config line.
- It holds only as far as 348(3) holds. Any non-text difference between
  core and vanilla needs its own rebase rule. That includes core's 99
  script edits, its clone references in renamed cells, and journal flags.
  P0 measures that difference first.

Unchanged by the pivot: the layer-system gaps below, about 12k words to
translate or review, the 717 split lines PfP touches, the 27 voiced
lines, and written permission from the author before a release.

Rejected: the override plugin, which loads after core and replaces
whole records. Every merge rule must also defeat core's records and
stubs, and each PfP release needs another hand merge.

## What PfP contains

- 9,443 overrides of vanilla records and 758 new records. INFO 5,880 /
  690 new; DIAL 1,258 / 2 ("cursed people", "bal ur"); Book 532; Cell
  344; Npc 242; Script 198 / 23 new; Container 214; MiscItem 182; Weapon
  129; Creature 104; Spell 83; Armor 59; Activator 47 / 7; Clothing 35;
  GameSetting 26; Ingredient 21; small counts of others. 4 DELETED INFOs.
- Core carries all 5,880 overridden INFOs: 5,144 match by id through
  `topics.tsv`, 736 only through the align table's topic and filters
  pairing (ids core regenerated). 169 PfP interiors are cells core
  renamed; 70 more cells core carries; 105 it does not.

## Text

- 3,490 INFOs change English vs vanilla (about 1,000 only whitespace or
  punctuation); 2,279 records change real words, about 4,650 words
  (Topic 1,047 records, Voice 501, Book 309, Journal 305, Greeting 121).
- About 400 names change ("Blood Feat" to "Blood Feast", "Fadile" to
  "Fadila"); 26 GMST typo fixes; MessageBox or Say strings in 47 scripts.
- New text: about 7,300 words (new INFOs: Topic 116, Voice 448, Greeting
  79, Journal 44; about 15 object names).
- 27 PfP lines play a path that has a Spanish clip (the voice-text rule
  applies).
- Two assets collide with core's Spanish files: BookArt
  MagicStoneMap4.dds and Textures tx_menubook_next_over.dds; ours load
  later. What PfP changed in them is unverified.

## What the merge must do

- Non-dialogue records are replaced whole
  (apps/openmw/mwworld/store.cpp#TypedDynamicStore::load). About 900
  objects change non-text fields and need a merged record: PfP's record
  with core's name, text and descriptions. Text-only changes (2,671
  INFOs, 26 GMSTs, about 300 books, 177 containers, 26 scripts) need no
  merged record, only a review of whether the Spanish should change.
- Dialogue: the merged INFO goes under the Spanish topic with core's id.
  From PfP: filters, speaker fields, result script, sound path, quest
  flags, DELETED. From core: text, Choice and MessageBox literals, the
  PcSex slot. 92 lines carry `speaker_cell`, 59 cell filters, 24 AddTopic
  calls that need core's names. Never write INFOs after a DELETED DIAL,
  nor an English-id DIAL for a renamed topic.
- Player-sex twins: PfP touches 717 lines core split; each needs both
  halves rebuilt from PfP (294 with filter changes; 4 have six filters
  and no slot for PcSex). prev_id is re-chained in core's order
  (components/esm3/infoorder.hpp#InfoOrder::insertInfo): 64 new or moved
  PfP lines name a split male line as prev_id; 60 change only order.
- Scripts: a literal-aware three-way merge of PfP's source with core's
  Spanish literals and renamed cells and topics. 78 core-carried scripts
  change code; diffs overlap in 65 of the 99 scripts core edits; 24
  PfP-only scripts name renamed cells and 6 call AddTopic on renamed
  topics.
- Cells: core's clone references are core's own, so PfP's 622 edited and
  38 deleted references in renamed interiors are matched to clones by id
  and position; PfP's 35 new references there must be deleted from the
  English cell and re-added in the Spanish one; 22 door destinations
  name English cells.

## Load order and masters

OpenMW loads content files in the order listed
(apps/openmw/mwworld/worldimp.cpp#World::loadContentFiles). The merged
plugin masters the three ESMs, PfP, then the core plugins, and loads
last. Both it and `Correcciones (es)` replace whole INFOs, so it must
fold in the corrections rows PfP misses.

## Overlap with the corrections log

Against the 136-row log: 45 rows PfP fixes the same way, 1 differently
(29332323502603612824: PfP disables the line instead of changing the
weather), 90 it misses. The log stays for players without PfP.

## What the layer system lacks, most necessary first

1. A generated plugin for a child layer (the layout knows one generated
   plugin; `Tree.path` raises for a layer without ini or assets).
2. A place for PfP's English master: `align` and the check fingerprint
   read only the GOG masters.
3. A check set for the layer, with merge checks.
4. The commit gate: it checks the root layer only.
5. One reader of core's rename maps (topics, cells, regenerated ids,
   twins) for a child layer.
6. Release of a child layer (its own zip or a bundled one).
7. ctx and batch tooling for a stored text table.
8. Rules for keep files on a parent's findings (plan/261020-0900 OOS1).

## Phases

- P0 (small): measure every non-text difference between core and the
  GOG masters, script edits and cell clones included, and classify each
  as text, rename, split, flag or other; "other" decides whether the
  rebased build holds. Then the owner decisions; the layer's layer.toml,
  a pinned PfP version and hash, the layout parts.
- P1 (medium): Weapon end to end (121 merges, about 13 names, 1 new
  weapon) through build, check, the commit gate and release.
- P2 (medium): the other flat record types; triage of text-only changes.
- P3 (large): dialogue.
- P4 (medium): scripts. P5 (medium): cells.
- P6 (large): translation (about 7k new words plus the review), the 27
  voiced lines, the two assets, trimming nothing from the corrections
  log unless the owner decides otherwise.

## Owner decisions to take before P0

0. The rebased build or the override plugin (see "Proposed design").
   Under the rebased build, 1 becomes the build's release name, and 2
   and 3 are settled by the rebase rule for corrections rows.

1. The plugin's name ("Patch for Purists (es)" fits TOOLING 370).
2. Its order relative to `Correcciones (es)` and whether it folds in the
   rows PfP misses.
3. Rows PfP covers: keep, mark or drop.
4. A separate release zip or one bundle.
5. Whether core's names follow PfP's English fixes ("Fadila").
6. The four six-filter lines.
7. The two asset collisions.
8. The pinned PfP version and where its ESM comes from for the checks.
