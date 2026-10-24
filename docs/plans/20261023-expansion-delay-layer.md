# Expansion Delay (es): the first mod layer

Status: draft, not reviewed (2026-10-23). Nothing in it is applied. The
owner chose the shape (a replacement plugin generated onto core); section
9 holds the calls still open. Patch for Purists is out of scope (OOS1).

## 1. Problem, outcome, evidence

Problem. Expansion Delay 1.3 by Half11 (Nexus 47588) delays the Dark
Brotherhood attacks and limits Bloodmoon's rumour topics. It changes no
English text, only logic. Yet the English plugin cannot be combined with
core:

- Loaded after core, it brings back an English `latest rumors` topic
  with 3 English lines, and English MessageBox text in `dbattackScript`.
- Loaded before core, core's records replace its records whole, so ED
  does nothing. Core's DELETED stub for `latest rumors` also erases its 3
  lines.

Outcome. A Spanish `Expansion Delay.ESP` that a player loads after core
instead of the English one. It is generated from the English mod's
records and core's Spanish, so its logic is ED's and its text is core's.
Checks prove the result before a commit and before a release.

Evidence (read at ef985fdc, OpenMW f4bec41 in `references/openmw`; the
English plugin converted to `tmp/mods/expansion-delay/ed.json`):

- E1. ED's 12 records, against the last master and core:
  - 3 DialogueInfo in `latest rumors` (6923112947019593,
    3103210864206706477, 29678150921094025770): filters, speaker class,
    race or faction, speaker rank. Core renames the topic to `últimos
    rumores` (layers/core/topics.tsv). Their core partners have
    regenerated ids (1092150551684845, 6434190082697010510,
    1838978131819211653; `tmp/core/aligned.ids.tsv`). The neighbours
    named by ED's prev_id and next_id are regenerated too
    (10131919635644927 is 27246184911284131321, 3199225652888819362 is
    3150831046233128013).
  - 4 DialogueInfo in `Solstheim` (2278720479126556737,
    2798917491184915920, 1169922125955110917, 3095424884419930413):
    filters, speaker class or race, disposition. The topic and ids are
    unchanged in core.
  - The two Dialogue headers. Core's `últimos rumores` is defined in all
    three core plugins. `latest rumors` is DELETED in `Morrowind (es)`.
  - Script `dbattackScript` (Tribunal): the logic is rewritten. ED drops
    the `GetPCCell "Seyda Neen, Census and Excise Office"` guard. Its only
    player-visible literal is `"You are awakened by a loud noise."` (5
    times). Core's copy has the vanilla logic and "Un fuerte sonido te
    despierta.".
  - Script `h11_Beauchamp` (new): ids and journal tests only, no visible
    string.
  - Npc `louis beauchamp`: ED adds `script` and `mesh`. Core carries the
    whole record (name "Louis Beauchamp").
  - The cell filters are `NotCell "Solstheim"` and `NotCell "Mournhold"`.
    These are prefixes, and every Spanish name of a covered cell keeps the
    prefix. No line core splits by player or speaker sex is among the 7.
- E2. Engine merge (`apps/openmw/mwworld/esmstore.cpp#ESMStore::load`):
  - A flat record of a later file replaces the earlier one whole.
  - A DELETED DIAL is erased with its infos (`eraseStatic`). The current
    dialogue pointer is not reset, and it carries across files
    (`ESM::Dialogue*& dialogue`). So an INFO after a DELETED DIAL attaches
    to the previous topic.
  - An INFO with a known id and the same prev_id is replaced in place.
    Any other INFO is moved after its prev_id
    (`components/esm3/infoorder.hpp#InfoOrder::insertInfo`).
- E3. Masters and names:
  - A plugin whose master is missing or loads later is refused
    (`apps/openmw/mwworld/esmloader.cpp#EsmLoader::load`).
  - A content file listed twice aborts start-up
    (`apps/openmw/main.cpp`).
  - A content name is matched case-insensitively, and the last `data=`
    folder that holds it wins
    (`components/files/collections.cpp#Collections::getPath`).
- E4. ED's readme forbids translating or altering the mod without the
  author's permission.
- E5. A precedent already exists: `tools/build/corrections.py` generates a
  plugin from tracked data and core's current records at build time. It
  keeps no copied record in git and writes the header masters so the
  engine refuses a wrong order.
- E6. Today's layer system cannot hold this layer. These are gaps 1-6 of
  `docs/plans/20261022-pfp-layer-research.md#what-the-layer-system-lacks-most-necessary-first`:
  - `just build` packs an ini, assets and a BSA, and `Tree.path` raises
    for a layer without them.
  - English masters are read only from MW_DATA and `tmp/en`
    (`tools/checks/runner.py#fingerprint`).
  - `tools/checks/runner.py#commands_for` gives every layer core's
    check set.
  - The commit gate verifies one layer's receipt.
  - The rename maps have no single reader for a child layer.
  - `just release` ships a whole core-shaped folder.

  Gap 7 (ctx and batch tooling for a text table) and gap 8 (keep files
  for a parent's findings) are not needed (OOS3, I6).
- E7. Core's script literals pair 1:1 by position with the master's, and
  no English literal has two Spanish forms
  (`tmp/pfp-layer/p0.md#1-every-non-text-difference-between-core-and-the-masters`).
  So an English-to-Spanish literal map is well defined.

## 2. Decision

- D1. Shape: a replacement. The layer builds one plugin with the original
  file name (`Expansion Delay.ESP`, owner call Q1). It holds every
  record of the English mod, rebased onto core, and loads after core.
  Players remove the English plugin. A mod that lists ED as a master
  keeps working.
- D2. Generated, never stored. Git holds only what is ours: the source
  pin, the text table and the player notes. The build regenerates the
  plugin from the pinned English mod and core's current records, as the
  corrections plugin does (E5). A non-text field cannot drift from ED,
  and a later core edit reaches the plugin on the next build.
- D3. The English source is not ours to commit:
  - It lives Git-ignored under `references/` with the readme beside it.
  - A pin in the layer holds the file name, the Nexus page, the version,
    the sha256 and size, and one fingerprint per record.
  - A recipe takes a path the person downloaded from Nexus. It checks the
    file against the pin, then puts it in place and dumps it with
    tes3conv.
  - Without the file, the layer's build and checks fail and say how to
    fetch it.
  - The file's hash joins the receipt fingerprint, like the MW_DATA
    masters.
- D4. The layer is `layers/<id>/` with id `expansion-delay` and parent
  `core`. Its tracked parts:
  - `layer.toml`: as today, declaring one generated plugin instead of a
    plugin directory (gap 1).
  - The source pin (D3).
  - The text table: one row per player-visible string of the source.
    That is an INFO text, an object name, a header description, or a
    script's distinct visible literal. Each row holds the record, the
    field or literal, a fingerprint of the English, and either `core` or
    our own Spanish with a note. `core` means core's partner record gives
    the text. A `core` row is valid only while the source's English
    equals the English of core's partner.
  - Its player notes (the `leeme` part).

  For 1.3 the table has 10 rows: 7 INFO texts, 1 literal and 1 name
  link to core, plus 1 own header description. It needs no rename map of
  its own, because ED adds no topic or cell (OOS2). It has no keep files.
- D5. One reader of core's rename maps (gap 5). It gives the topic
  renames (topics.tsv), the English-to-core INFO id pairing (align's, the
  source of `aligned.ids.tsv`), the cell pairing (cell-parity's) and
  each script's English-to-Spanish literal map (E7). The generator and
  the checks both read through it. Nothing copies a map into the layer.
- D6. Generator rules, per record class in ED. Each output record is the
  English mod's record, with text from the table and ids mapped. Any
  class not listed is a build error that names the record, and so is any
  map lookup that misses. Nothing falls back to English.

  | Class (ED 1.3) | Rule |
  |---|---|
  | INFO under a renamed topic (3) | Emit under core's Spanish topic, with core's paired id. prev_id is the core id of the line before it in core's merged order, mapped from ED's English order; ED reorders nothing. next_id follows. All other fields are ED's. Text per the table. |
  | INFO under a kept topic (4) | The same, with the id and topic unchanged. |
  | INFO whose core partner is split by player or speaker sex | Build error until a mod needs it (OOS4). ED 1.3 has none. |
  | Cell filter or cell argument | Map the English value to the Spanish value that covers the same cells (core's pairing; `Solstheim` and `Mournhold` map to themselves). A value with no such Spanish value is an error. |
  | Dialogue header | Emit core's record for the mapped id: `últimos rumores`, not `latest rumors`. Never write an English id of a topic core renames, live or DELETED. |
  | Script that core also carries (`dbattackScript`) | ED's text. Each visible literal comes from the table (`core` takes core's literal map for this script). Hidden ids go through the renames (TOOL-0478's classes). Bytecode and header are left to the engine, which compiles the text. |
  | New script (`h11_Beauchamp`) | Copied whole; a visible literal would need a table row. |
  | Object core carries (`louis beauchamp`) | ED's record, with each text field from the table. |
  | Header | Masters: the three ESMs, then each core plugin a record comes from, in load order, so the engine refuses a wrong order (E3). Author and description per Q6. |

- D7. Checks. The layer's check set (gap 3) is the build plus the checks
  below. `just check` with no layer runs core's set and then each child
  layer's set, under one receipt that the commit gate verifies (gap 4,
  owner call Q5). A core change can break the layer, so the gate never
  takes core alone.

  | Check | New or generalized | Proves |
  |---|---|---|
  | `mod-source` | new | The source matches the pin. On a mismatch it fails and lists the records added, removed or changed by fingerprint, and the table rows they make stale. |
  | `mod-coverage` | new | Every visible string of the source has exactly one table row. No row names a string the source lacks. Every `core` row is valid (D4). The plugin holds exactly the source's records, by mapped key, and nothing else. Each visible string it holds equals its row's Spanish. |
  | `esm-reverts` | generalized | For the layer, the English side is the masters plus the source and the Spanish side is core plus the plugin. Each emitted record's non-text values equal the source's, except the mapped classes of D6. TOOL-0478's script-id rule compares against the source, so a hidden id may differ only by a mapped rename. Findings are scoped to the records the layer emits. |
  | `cell-parity` | generalized | Over the same pair, every cell value in an emitted record covers the cells its English covers. |
  | `load-order` | new | Simulates E2 over the release's content order: masters, core's content, then the layer's. The final state has no live topic whose id core renames, and no INFO attached after a DELETED DIAL. Each record the source defines is live from the layer's plugin, with its Spanish text. Each touched topic's info order equals core's, with the layer's lines in place. A plugin whose masters load later is refused. |
  | `layer-clash` | new | Lists records that two layers both emit (by mapped key), across all layers. Any such clash fails unless a row of the later layer names it. With one child layer it reports 0. |

  The layer's own Spanish rows (the header description, for 1.3) also
  pass `spell` and `typography`.
- D8. Build and release (gap 6):
  - `just build expansion-delay` writes `Expansion Delay.ESP` to the
    layer's out folder. It packs no ini, assets or BSA.
  - `just release expansion-delay` writes its own folder and zip: the
    plugin, `LEEME.txt`, `VERSION` and a `pegar-en-openmw.cfg` block. The
    block has a `data=` line and `content=Expansion Delay.ESP`, and the
    player pastes it after the tes3-es block (Q2).
  - The LEEME tells the player to delete their old
    `content=Expansion Delay.ESP` line (a duplicate aborts start-up, E3)
    and the English file. It credits Half11 and Nexus 47588. It states
    that the plugin needs tes3-es and the three expansions.
  - Core's LEEME gains one line that points to it (Q3).
- D9. Records:
  - A DECISIONS entry: mod layers ship as generated replacements under
    the original file name. It amends TOOL-0370 with a second naming
    exception and settles DEC-0348(4)'s "one 1:1 plugin each" for this
    shape.
  - A TOOLING entry for the generator, the pin and the new and
    generalized checks, with their DIGEST lines.
  - README's layout section names the layer.
  - The orchestrator writes these. Subagents do not.

## 3. Invariants

- I1. No English leak. In the simulated final state, every visible string
  of a record the source defines is the Spanish its table row gives.
- I2. No drift. Every non-text value of an emitted record equals the
  source's, except the D6 mapped classes: topic id, INFO id, prev_id and
  next_id, cell values with equal cover, and hidden script ids by a
  mapped rename.
- I3. Exact record set. The plugin emits one record per source record,
  by mapped key, and nothing else. It emits no DELETED stub and no
  English id of a renamed topic.
- I4. Fail-closed generation. An unknown record class, a missed map
  lookup, a stale `core` row or a source that does not match the pin
  stops the build with the record named. Nothing falls back to English
  or to a guess.
- I5. Pinned source. The build and every check read only a source whose
  sha256 equals the pin. A receipt names that hash.
- I6. The layer's checks report only on records it emits and on the
  merged state. Core's findings and keep rows stay core's.
- I7. Wrong order is loud. The plugin's masters make the engine refuse it
  without core or before core.
- I8. Core is unchanged. Core's built plugins and release are
  byte-identical before and after this plan
  (plan/261020-0900/I8's oracle).

## 4. Proof obligations

- PO1 (I1, I3, E2). `load-order` fixture tests:
  - A DELETED DIAL erases its infos.
  - An INFO after a DELETED DIAL is reported.
  - A replaced INFO with the same prev_id keeps its place, and a
    different prev_id moves it.
  - Each of these is caught: the English plugin loaded after core
    (resurrected topic, English text), a Spanish plugin loaded before
    core (refused), and a plugin that writes `latest rumors`.
- PO2 (I2). Fixtures for the generalized `esm-reverts`:
  - A changed filter, speaker field or disposition fails.
  - A hidden script id that is translated fails.
  - A topic or cell value that maps through the renames passes.
  - Core's own receipt counts are unchanged.
- PO3 (I3, I4, D6). Generator tests, one per class row of D6, on fixture
  trees:
  - Renamed-topic INFO (id, topic and prev_id mapped).
  - Kept-topic INFO.
  - Script merge (core literal, own literal, missing literal is an
    error).
  - New script, object merge, header masters.
  - Each error row: split partner, unknown class, unmapped cell or id.
- PO4 (I5, D3). `mod-source` tests:
  - A changed byte fails.
  - A source with one record added, one removed and one changed names
    all three, and the table rows they make stale.
  - A missing file fails with the fetch text.
  - Changing the source makes a saved receipt stale.
- PO5 (D4, I1). `mod-coverage` tests:
  - A visible string with no row fails, and so does a row with no
    string.
  - A `core` row whose English no longer equals core's partner fails.
  - An extra record in the plugin fails.
- PO6 (I6). The layer's `esm-reverts` and `cell-parity` report 0 on the
  real tree while core's two DEC-0350 keep rows stay core's alone.
- PO7 (I7). Covered by PO1's wrong-order case, plus a header test: the
  masters list every core plugin a record comes from, in load order.
- PO8 (I8). Before and after the plan, `just build` and `just release`
  for core give the same bytes and file lists.
- PO9 (D7). Runner tests:
  - `just check` with no layer runs both sets in order.
  - The gate refuses a commit with only core's receipt.
  - `layer-clash` fails on a fixture with two sibling layers that emit
    one record, and passes with a naming row.

## 5. Done test

- `just check` passes with the pinned source present: core's set, then
  the layer's, with `load-order`, `mod-coverage` and `layer-clash` at 0.
- `just release expansion-delay` gives the zip of D8. Core's release is
  unchanged (PO8).
- In-game smoke test on OpenMW 0.51 with the GOG masters, tes3-es and
  the Spanish ED pasted after it. Run on a new character, using console
  steps where noted:
  1. Start-up: `openmw.log` has no master error and no "info record
     without dialog". The content list shows `Expansion Delay.ESP` last.
  2. Move ED's block before the tes3-es block. OpenMW refuses with the
     parent-file error. Restore it.
  3. At level 1, an Imperial Legion guard of rank 2 or higher has no son
     line. Then `player->setlevel 6`. The guard says "Hace poco mandaron
     a mi hijo..." under `últimos rumores`. No topic list anywhere shows
     `latest rumors`.
  4. An Agent at level 6 or higher says "Oí que ha habido problemas...",
     and the BM_Rumors 10 entry appears in Spanish.
  5. A Scout, after `Journal BM_Rumors 10`, says "Es la isla helada del
     norte..." under `Solstheim`, and the BM_Rumors 50 entry is added. An
     NPC with `NoLore` shows no `Solstheim` topic.
  6. Louis Beauchamp outside the Ald'ruhn Mages Guild is absent. After
     `Journal BM_Morale 10` and a cell change, he is present and named.
  7. Sleep repeatedly at level 10 or higher before
     `Journal B6_HlaaluHort 50`: no assassin. After it, an attack shows
     "Un fuerte sonido te despierta.". After `Journal TR_dbAttack 30`,
     no further attack.
  8. A save made with the English ED loads, and the topic list shows
     only Spanish topics.

## 6. Non-goals, accepted risks, rejected ideas

- OOS1. Patch for Purists. The engine of D5 and D6 is meant to be
  reusable for it, but nothing here plans for it.
- OOS2. A mod that adds a topic or cell, or a new text the table must
  translate at scale. The layer then needs a rename map of its own and
  ctx and batch tooling for its table (gap 7).
- OOS3. Gap 8, keep files on a parent's findings. I6 makes it moot here.
- OOS4. Rebasing onto a line core splits by player or speaker sex. It
  is an error until a mod needs it (D6).
- OOS5. Re-checking the links of the 7 lines. Their ids and text are
  core's, so core's links.tsv rows apply. ED's speaker filters change
  who can teach a topic, and that is ED's design.
- AR1. A player keeps the English file in a `data=` folder after ours.
  The English plugin then wins by name (E3), and the leak returns
  silently. Accepted: the LEEME says to delete it, and the default
  paste order puts our folder last.
- AR2. Every `just check` needs the mod file on disk. Accepted: a core
  edit can break the layer, so a check without it would vouch for
  nothing (Q5).
- AR3. Switching between the English and Spanish ED in one save changes
  3 INFO ids. Accepted: they are Topic lines, not journal entries.
- RI1. An override plugin named `Expansion Delay (es).esp` loaded after
  the English one. Rejected: it relies on load order and both plugins
  must be kept in step. The English file's DIAL still resurrects the
  topic, and a mod that masters ED sees the English file.
- RI2. Committing the generated plugin or its JSON. Rejected: copied
  non-text fields can drift from the source (D2).
- RI3. Folding ED into core. Rejected: DEC-0348(1) and (4).
- RI4. Running core's whole check set over the merged order. Rejected:
  it costs another full run and re-reports core's own findings (I6).

## 7. Implementation discretion

- The spelling of the pin, the table and the generated-plugin declaration
  in `layer.toml`, and where the source and its dump sit under
  `references/` and `tmp/`, provided D3, D4 and I5 hold.
- Whether `load-order` reads the built `.esp` files or the JSON the build
  converts, provided it models E2 exactly.

## 8. Order

1. Layout, pin and source recipe: gaps 1 and 2, and `mod-source`.
2. Rename reader (D5) and the generator (D6).
3. Checks (D7), the runner and the gate.
4. Build, release and LEEME (D8).
5. Records (D9), then the smoke test.

Each step leaves `just check` green.

## 9. Owner calls

- Q1. File name. Decided (owner, 2026-10-23): `Expansion Delay.ESP`, byte for byte, so it
  replaces the English file and its dependents still load. This amends
  TOOL-0370. Rejected: `Expansion Delay (es).esp`, which cannot replace
  the English plugin (RI1).
- Q2. Content lines. Decided (owner, 2026-10-23): a separate block from the layer's own
  release, pasted after tes3-es. It versions on its own and costs players
  without ED nothing. Rejected: listing it in core's block, which ships
  ED to every player and forces a commented line or a refused master.
- Q3. Distribution. Decided (owner, 2026-10-23): its own zip `<release>-<version>` with
  its own LEEME, plus one line in core's LEEME. Rejected: one bundle,
  which couples the two release cadences.
- Q4. Permission. Out of this plan's scope (owner, 2026-10-23); the
  LEEME and header still credit Half11.
- Q5. Missing source. Decided (owner, 2026-10-23): `just check` fails without the pinned
  file (AR2). Rejected: skipping the layer, which lets a core change
  break it unseen.
- Q6. Header. Decided (owner, 2026-10-23): author "Half11 (traducción: danneu)" (27 of the field's 32 bytes) and a
  Spanish description written as an own table row. Rejected: keeping the
  English description, which leaks English into the launcher.
- Q7. Version. Decided (owner, 2026-10-23; start corrected 2026-10-24): the layer's own
  version, starting at 0.0.1 and bumped 0.0.n per release, as tes3-es does,
  with the LEEME naming ED 1.3. Rejected: reusing "1.3", which leaves no
  room for our own fixes.
