# Findings

### F1 -- Construction Set report on release 0.0.6

- Status: reported by the VM agent; F2 to F4 check parts of it.
- Date and investigator: 2026-10-29, the agent that runs the Construction
  Set in a VM, relayed by the owner.
- Commands, inputs, or reproduction: release 0.0.6 loaded in the
  Construction Set. The run stopped 28 minutes in, during the reference
  checks.
- Observation, as reported:
  1. The Construction Set rewrote 187 of the 326 Spanish scripts when it
     recompiled them. The agent's `vanilla_bytecode` reproduces the
     Construction Set's bytes on all 326.
  2. `vampdreamScript` line 65 is refused: the 512-byte cut falls inside
     the message's quotes, so the saved script has no bytecode.
     `VampireCheck` line 31 compiles, but the cut drops `, "Aceptar"` and
     the message shows no button.
  3. `Bloodmoon (es)` lists no `Tribunal.esm`; 11,005 of its references
     point at master 2. The Construction Set reported each reference it
     checked as "missing in master file".
  4. The headers record size 0 for the Spanish masters. The Construction
     Set warns "One or more plugins could not find the correct versions
     of the master files".
  5. 471 names are cut at 31 bytes, for example "Habilidad desatada:
     cuerpo a cu".
  6. Hundreds of "Previous/Following string is different" warnings. In
     `VA_VampMarara` (Morrowind (es)) one line's next id,
     `11318314972648532137`, is in no file.
  7. Only the end of the warning log was seen, all from `Bloodmoon (es)`.
- Inference: items 1 to 5 block or break vanilla; item 6 may hold real
  bugs; item 7 leaves the other two plugins unchecked.
- Uncertainty: the cause in item 3 is the agent's inference, not tested.
- Next action: check items 2 to 5 in the repo (F2 to F4); T5 tests item 3.

### F2 -- master lists and sizes in the source headers

- Date and investigator: 2026-10-29, orchestrator session.
- Commit and worktree state: branch `worktree-aaa` from `origin/master`,
  clean.
- Commands, inputs, or reproduction: read `masters` from each
  `layers/core/plugins/<plugin>/00_Header.json`.
- Measurements or examples:
  - `Morrowind (es)`: `Morrowind.esm` 79837557.
  - `Tribunal (es)`: `Morrowind.esm` 79837557, `Tribunal.esm` 4565686,
    `Morrowind (es).esp` 0.
  - `Bloodmoon (es)`: `Morrowind.esm` 79837557, `Bloodmoon.esm` 9631798,
    `Morrowind (es).esp` 0, `Tribunal (es).esp` 0.
- Observation: F1 items 3 and 4 hold. The size 0 entries follow
  the size rule then in force, which chose 0 because "the engine compares names only".
  That is true of OpenMW, not of the Construction Set.
- Inference: that size rule needs a vanilla-safe replacement (TOOL-0559
  replaced it). The build
  already writes real sizes for the errata plugin
  (`tools/build/errata.py`), so the code exists.

### F3 -- script lines over 512 bytes

- Date and investigator: 2026-10-29, orchestrator session.
- Commands, inputs, or reproduction: split each Script record's `text` on
  `\r\n`, strip leading spaces and tabs, and count cp1252 bytes.
- Measurements or examples: `VampireCheck` line 31, 523 bytes;
  `vampdreamScript` line 65, 516 bytes. No other line in the three
  plugins is over 512.
- Observation: F1 item 2 holds; only these two lines need fixing.
- Uncertainty: F1 gives 519 bytes for `vampdreamScript`. See the README's
  open questions.

### F4 -- names over 31 bytes

- Date and investigator: 2026-10-29, orchestrator session.
- Commands, inputs, or reproduction: count cp1252 bytes in every record's
  `name`, skipping Cell and Header records.
- Measurements or examples:
  - `Morrowind (es)`: 430 (Alchemy 174, Book 91, Spell 59, MiscItem 35,
    Clothing 24, Armor 20, Weapon 13, Activator 6, Container 3,
    Ingredient 3, Door 1, Apparatus 1).
  - `Tribunal (es)`: 12 (Armor 8, Spell 1, Weapon 1, Npc 1, Book 1).
  - `Bloodmoon (es)`: 29 (Armor 12, Weapon 7, Book 6, Region 1, Spell 1,
    Container 1, Clothing 1).
  - Counted in UTF-8 instead, the totals would be 510, 18 and 33.
- Observation: F1 item 5's 471 matches the cp1252 count, so the agent
  counted bytes as the engine stores them.
- Inference: DEC-0025 allows these names. Vanilla needs a new rule or
  shorter names (D4).

### F5 -- the OpenMW-only setup

- Date and investigator: 2026-10-29, orchestrator session.
- Commands, inputs, or reproduction: listed `layers/core/assets` and
  searched the repo for the OpenMW config.
- Observation: OpenMW reads `layers/core/assets/Fonts/TES3ES_Cards.omwfont`
  and the `l10n` folder; the README tells players to paste `fallback=`
  lines into `openmw.cfg`. The repo also holds
  `layers/core/assets/Morrowind.ini` and `layers/core/ini/Morrowind.json`.
- Uncertainty: not checked whether that `Morrowind.ini` is what vanilla
  needs, or what vanilla's fonts can draw. T7 covers this.

### F6 -- the mod plugins share the header and script problems

- Date and investigator: 2026-10-29, orchestrator session, prompted by a
  side agent's note that F1 covered only the core zip.
- Commands, inputs, or reproduction: read `layers/pfp/plugins/Header.json`,
  `layers/expansion-delay/plugins/Header.json` and
  `layers/pfp/plugins/Script.json`.
- Observation: the mod headers in the repo hold only a description;
  `tools/mods/generate.py#Generator.header` writes the masters at build
  time, with size 0 for the Spanish ones, by the size rule then in force. `pfp` translates 51
  Script records, and none stores bytecode in the layer JSON.
- Inference: F1 items 3 and 4 likely apply to the mod plugins too. Their
  scripts likely ship the mod's original bytes, as the core ones do (F1
  item 1). Superseded for item 4 by F8: the mod headers already carry
  built sizes.
- Uncertainty: no mod or errata plugin has been loaded in the
  Construction Set, and the built mod headers were not read. T5 and T8
  cover this.

### F7 -- where `vanilla_bytecode` lives and what it offers

- Date and investigator: 2026-10-29, orchestrator session; location from
  the owner.
- Commands, inputs, or reproduction: read
  the crate `~/Code/tes3-browser/rs/crates/vanilla_bytecode/`: its
  `Cargo.toml`, its library root and `compile::Names`, and its git log; read this repo's
  `flake.nix` and `justfile`.
- Observation: the crate is committed in the `danmw` repo (GitHub
  `danneu/danmw`, checked out at `~/Code/tes3-browser`), last at
  `6273ef3a`. It is a library only, with no binary. `compile(text, names)`
  needs a `Names` that answers for every global, record id and script
  local in the whole load order, because the bytes depend on the kind of
  record an argument names. It documents that a clean compile can repeat
  the Construction Set's own mistakes, and returns a `Warning` for them.
  This repo already builds tes3conv from GitHub with
  `rustPlatform.buildRustPackage` in `flake.nix` and calls it from the
  `justfile`.
- Inference: the build needs a command it can call on a built plugin and
  its load order. The tes3conv pattern, a pinned flake package, fits.
- Uncertainty: the crate's API may change while its repo is active; a
  pinned revision guards that. Not checked: how fast it compiles all
  scripts.

### F8 -- only the core headers wrote size 0

- Date and investigator: 2026-10-29, orchestrator session.
- Commands, inputs, or reproduction: read
  `tools/mods/generate.py#Generator.header`, `tools/mods/renames.py#parent_size`,
  `tools/build/errata.py#header` and `#set_header`.
- Observation: the mod generator writes each Spanish master's built size
  and refuses to run before the parent is built. The errata writes built
  sizes, falling back to 0 only for a plugin not yet built, and it is
  built last. The old size rule's text said mod layers wrote 0; the code did not.
- Inference: F1 item 4 was a core-only problem. Roadmap A2 needs only the
  core build.

### F9 -- renamed cells carry new copies of their objects

- Date and investigator: 2026-10-29, orchestrator session; raised by a side
  agent's note.
- Commands, inputs, or reproduction: counted `"mast_index"` values in
  the `23_Cell` folder of `layers/core/plugins/Bloodmoon (es)/` (gone
  since research/2 roadmap C1, DEC-0634; git keeps it).
- Measurements or examples: before roadmap A1, 11,005 references had
  index 2 (`Bloodmoon.esm`) and 10,921 had index 0 (the plugin's own).
  The same counts sit in pairs of cells, for example `Raven Rock, Bar`
  and `Roca del Cuervo, Bar` with 380 each.
- Observation: an interior cell is known by its name, so a renamed cell
  is a new cell. `tools/edit/rename_cell.py` keeps the English cell's
  references and gives the Spanish cell its own copies.
- Inference: OpenMW plays this as intended. Vanilla is unchecked: a save
  made before the rename may lose the state of the objects it moved, and
  objects might show twice if the English cell stays reachable.
- Uncertainty: not checked in vanilla or the Construction Set. H4 and T5
  cover this.

### F10 -- `Morrowind.ini` is already translated

- Date and investigator: 2026-10-29, orchestrator session.
- Commands, inputs, or reproduction: read `tools/build/ini_text.py`.
- Observation: the layer keeps the player-facing `Morrowind.ini` strings
  (the character questions, the level-up messages) as records, and
  `just build` packs them into `layers/core/assets/Morrowind.ini`, the
  file the release ships and openmw-iniimporter reads.
- Inference: the vanilla engine reads that file directly, so the
  `fallback=` part of F5 may already be done. T7 checks whether the
  shipped ini covers every `fallback=` line.

### F11 -- roadmap A in the tree

- Date and investigator: 2026-10-29, orchestrator session.
- Commands, inputs, or reproduction: `just build core`, then tes3conv
  back to JSON on each built plugin; `python3 -m tools.checks.headers`;
  `python3 -m tools.checks.script_lines`.
- Measurements or examples:
  - `Bloodmoon (es)`'s built header lists `Morrowind.esm`, `Tribunal.esm`,
    `Bloodmoon.esm`, `Morrowind (es).esp` 38658027 and
    `Tribunal (es).esp` 4256735; `Tribunal (es)`'s lists
    `Morrowind (es).esp` 38658027. Each matches the built file's size.
  - 11,005 references moved from master index 2 to 3; no other index
    changed.
  - `VampireCheck` line 31 is 503 bytes and `vampdreamScript` line 65 is
    480. The longest core script line is now 503 bytes; 24 lines are
    over 450.
- Observation: the master lists and sizes F1 items 3 and 4 named are
  fixed in the build, and `script-lines` gates F1 item 2.
- Uncertainty: a mod layer's JSON holds only its scripts' strings, so no
  check reads the mod plugins' full lines yet. T5 tests the fixes in the
  Construction Set.

### F12 -- the T5 build, and PfP as a master with plugin masters

- Date and investigator: 2026-10-29, orchestrator session.
- Commit and worktree state: `48aa2068` on `worktree-aaa`, clean.
- Commands, inputs, or reproduction: `just playtest-build`, then each
  built plugin's header read back with tes3conv.
- Measurements or examples: every Spanish master's recorded size matches
  its built file: `Morrowind (es).esp` 38657986, `Tribunal (es).esp`
  4256735, `Bloodmoon (es).esp` 3968965, `Patch for Purists.esm` 6096769,
  `Expansion Delay.ESP` 10565. The built `Patch for Purists.esm` has file
  type Esm and lists the three English masters, then the three Spanish
  `.esp` plugins. `Expansion Delay.ESP` is an Esp.
- Observation: OpenMW loads content files in `content=` order. The
  vanilla engine is said to load every master file (`.esm`) before any
  plugin (`.esp`).
- Inference: if so, vanilla loads our `Patch for Purists.esm` before
  the Spanish plugins it masters. H5 states this as a test.
- Uncertainty: the vanilla load-order rule is not checked here.

### F13 -- `danmw-vanilla` recompiles the core scripts as the CS does

- Date and investigator: 2026-10-29, the VM agent, by message to the
  orchestrator session. Its counts are claims until B2 reproduces them
  in this repo's build.
- Commit and worktree state: `danmw` master, not pushed yet; the core
  plugins of `48aa2068`, copied to a scratch folder.
- Commands, inputs, or reproduction: `danmw-vanilla check|recompile
  [--json] [--load FILE]... PLUGIN...`. The `--load` files, then the
  PLUGINs, are the load order; only the PLUGINs are rewritten, in place,
  keeping their modification times. For the core build:
  `--load` each English master, then the three Spanish plugins.
- Measurements or examples:
  - On the GOTY masters, `check` exits 0 with no changes.
  - On release 0.0.6, `check` reports 187 changed scripts and errors at
    `VampireCheck:31` and `vampdreamScript:65`; `recompile` writes
    nothing.
  - On the `48aa2068` build, `recompile` rewrites 187 scripts with 0
    errors, and a second `check` reports 0 changes. 32 warnings remain,
    each one vanilla compiles the same way.
  - On 0.0.6, the rewritten records equal, byte for byte, the 326 script
    records the Construction Set saved in the VM.
- Observation: the tool's interface differs from the brief: the load
  order is explicit, there is no output path, and a line the CS would
  cut is an error. Like the CS, it drops the trailing NUL tes3conv
  writes after the script text.
- Inference: roadmap B1 is met (F1 item 1, F7), and A3's line fixes
  hold in the compiler. H2 is confirmed in mechanism: the shipped
  bytecode differs from what the text compiles to for 187 scripts.
- Uncertainty: the mod and errata plugins were not run. The build
  machine needs SSH read access to the private `danmw` and `dannet`.
- Next action: B2, once `danmw` is pushed and a revision can be pinned.

### F14 -- T5: the Construction Set loads the 48aa2068 build

- Date and investigator: 2026-10-29, the VM agent, by message to the
  orchestrator session. Copies only; nothing saved or recompiled.
- Commit and worktree state: the build of F12.
- Commands, inputs, or reproduction: run 1 loads the English masters and
  the three core plugins; run 2 loads all nine files. Each box of the
  whole load was answered; an earlier driver stopped partway, so the
  0.0.6 counts of F1 were incomplete. The box texts sit in the VM
  agent's scratchpad (`vm-es2/run1-warnings.log`,
  `vm-es2/run2-warnings.log`), outside the repo. Boxes are assigned to a
  plugin offline: the last loaded file that holds the quoted id.
- Measurements, run 1:
  - No master-version box, and no "missing in master file" box for
    `Bloodmoon (es)`; all 380 Raven Rock references use index 3.
  - One "1 duplicate references were removed" box, naming no file; 0.0.6
    had it too, and no English-only load was run.
  - 471 "Chunk size N too big in chunk FNAM ... Max size is 32" boxes:
    the CS cuts each name over 31 bytes (F4).
  - 575 "Infostring is too long" boxes. The English masters hold infos
    of exactly 512 characters and raise none. Reproduced in this repo:
    575 core infos are over 512 cp1252 bytes (523, 23 and 29 by plugin),
    and 596 are 512 or more.
  - 782 "String is different" Previous boxes and 738 Following.
  - The `danmw-vanilla` count of both script lines differs from F11 by
    the `\r` the CS counts; both lines compile.
  - `Bloodmoon (es)` deletes the cell `Raven Rock, Bar` and its 380
    references; `Roca del Cuervo, Bar` holds 380 new ones with the same
    object ids. Nothing shows twice.
- Measurements, run 2:
  - The CS accepts PfP and loads its masters as `Morrowind.esm`,
    `Tribunal.esm`, `Bloodmoon.esm`, `Bloodmoon (es)`, `Tribunal (es)`,
    `Morrowind (es)`, then PfP, then the other plugins.
  - 660 "missing in master file" boxes for PfP in 157 cells: exactly
    every PfP reference into a Spanish master (indices 4 to 6). Its
    references into the English masters resolve.
  - "199 duplicate references were removed"; two Voice infos name cells
    the CS cannot find, `Tierra Salvaje` and `Caverna del Encarnado`.
  - PfP's own: 224 chunk-size, 389 infostring, 171 Previous and 55
    Following boxes. Errata: 3 Previous and 1 Following, all in `Hello`.
    Expansion Delay: none.
- Observation: H1 is confirmed. F1's master blockers and both script
  lines are gone. Two limits are new: an info text holds at most 512
  bytes, and a name is cut at 31.
- Inference: H5 is confirmed in a new form: the CS loads the Spanish
  plugins before PfP, but in reverse, so PfP's master indices 4 to 6 no
  longer name the plugins they meant. H4's risk looks real: a save's
  state for the bar's old references points at deleted ones.
- Competing interpretations: the PfP references may fail for another
  reason than the reversed order, such as how the CS maps an `.esp`
  master of an `.esm`. The duplicate-reference box may come from the
  English masters.
- Uncertainty: no game run, so H4 is untested in play.

### F15 -- T11: the two Voice cell boxes come from run 2's load order

- Date and investigator: 2026-10-29, orchestrator session.
- Commands, inputs, or reproduction: `rg` for each name as a
  `speaker_cell`, and in the run logs of F14; `just ctx DialogueInfo
  193419224975110833`; the English record read from
  `tmp/en/Bloodmoon.json`.
- Measurements or examples:
  - Each box names an info of `Bloodmoon (es)`'s `Hello`, a Voice topic:
    `193419224975110833` (Gualtierus Spurius, cell `Tierra Salvaje`;
    English `Wilderness`) and `1097260391359021977` (cell `Caverna del
    Encarnado`; English `Cavern of the Incarnate`).
  - `Morrowind (es)` alone defines both names: `Caverna del Encarnado` is
    its cell, and `Tierra salvaje` is its `sDefaultCellname`, the name of
    every unnamed exterior cell.
  - Run 1 holds no "not found for dialogue" box. In run 2 the boxes fall
    among `Bloodmoon (es)`'s, which loaded before `Morrowind (es)` (F14).
  - The `Morrowind (es)` infos with cell `Caverna del Encarnado` raise no
    box in either run.
- Observation: the boxes appear only when `Bloodmoon (es)` loads before
  `Morrowind (es)`.
- Inference: the info conditions are right; the cause is PfP's reversed
  master order, so T9's fix should clear them too.
- Uncertainty: the condition reads `Tierra Salvaje` and the setting
  `Tierra salvaje`. Both engines are said to match cell names without
  case, and run 1 raised no box, so this is not the cause; the case
  differs from sentence case (DEC-0026) all the same, so the condition
  now reads `Tierra salvaje`.

### F16 -- T9: PfP's 660 references are sound; three variants to test

- Date and investigator: 2026-10-29, orchestrator session.
- Commands, inputs, or reproduction: the F12 build's files, copied from
  the VM agent to `tmp/vm-es2/files/`, read with tes3conv; variants
  written to `tmp/t9/`.
- Measurements or examples:
  - The 660 PfP references with master index 4 to 6 (497, 24 and 139)
    each name a reference the Spanish master owns (index 0), in a cell of
    the same name; 2 change its object id. They sit in cells the
    Spanish plugins renamed, whose references are their own copies (F9).
  - No core plugin references an object a Spanish master owns: the
    references of `Tribunal (es)` and `Bloodmoon (es)` use index 0 or an
    English master. So run 1 of F14 did not test such references.
  - tes3conv sets the file type from the output's extension, not from
    the JSON's `file_type`.
- Observation: PfP is the only shipped plugin whose references point at
  objects an `.esp` master owns, and its data matches its masters.
- Inference: three explanations remain, each with a variant. V1, the CS
  maps a master index by load position: PfP lists the Spanish masters in
  the order the CS loaded them, with indices 4 and 6 swapped (636
  references). V2, the CS mishandles an `.esm` with `.esp` masters: PfP
  built as `Patch for Purists.esp`. V3, the CS never resolves an object
  an `.esp` master owns: the three Spanish plugins flagged as masters
  (one header byte), PfP unchanged.
- Competing interpretations: V1 is the weakest. Under a reversed
  mapping, index 5 still names `Tribunal (es)`, yet its 24 references
  failed too.
- Uncertainty: each variant differs from the F12 file only where named,
  and keeps its size: a round trip of the unchanged PfP is byte-identical.
- Next action: the VM agent loads each variant on the English masters.

### F17 -- T8: the vanilla lengths in every built plugin

- Date and investigator: 2026-10-29, orchestrator session.
- Commands, inputs, or reproduction: the F12 build's files in
  `tmp/vm-es2/files/`, read with tes3conv; a scratch measure counting
  cp1252 bytes: an object's name over 31 (cells, regions, settings,
  dialogue and scripts left out), an info's text over 512, and a script
  line over 512 past its indentation, counting the `\r` (F14).
- Measurements or examples:

  | Plugin | Names over 31 | Infos over 512 | Script lines over 512 (longest) |
  | --- | --- | --- | --- |
  | `Morrowind (es)` | 430 | 523 | 0 (504) |
  | `Tribunal (es)` | 12 | 23 | 0 (471) |
  | `Bloodmoon (es)` | 28 | 29 | 0 (427) |
  | `Patch for Purists.esm` | 108 | 196 | 0 (504) |
  | `Expansion Delay.ESP` | 0 | 0 | 0 (50) |
  | `Fe de erratas (es).esp` | 0 | 1 | 0 (none) |

- Observation: the core infos match F14's boxes by plugin (523, 23, 29).
  The core names total 470 against F14's 471 boxes; the one left is a
  region (one `REGN` box in run 1), which the measure skips. So region
  names are cut at 31 bytes too. PfP's own
  counts are about half of F14's PfP boxes (224 and 389).
- Inference: F14 assigned a box to the last loaded file holding the id,
  so PfP's boxes include core records it overrides. The counts here are
  each file's own. No mod or errata script line is over the limit, so
  T8's plan to move `script-lines` into the mod generator is not needed;
  B2's `danmw-vanilla` step gates the built mod plugins anyway.
- Uncertainty: D5 now covers 576 core and errata
  infos and 196 in PfP.

### F18 -- T9: the master flag on the Spanish plugins resolves PfP

- Date and investigator: 2026-10-29, the VM agent, by message to the
  orchestrator session. Box counts from the Construction Set; nothing
  saved, the game not started.
- Commands, inputs, or reproduction: each F16 variant loaded on the
  English masters, Expansion Delay and the errata plugin left out. Logs
  copied to `tmp/vm-es2/v1-warnings.log`, `v2-warnings.log` and
  `v3-warnings.log`.
- Measurements or examples:

  | Variant | Load order of the Spanish plugins | Missing in master | Duplicates removed | Voice boxes |
  | --- | --- | --- | --- | --- |
  | V1, masters reversed | MW, TR, BM, then PfP | 660 | 199 | none |
  | V2, PfP as `.esp` | MW, TR, BM (by mtime), then PfP | 660 | not reached | none |
  | V3, Spanish plugins flagged | MW, TR, BM, then PfP | 0 | 1 | none |

  `rg -c "missing in master file"` on the three logs gives 660, 660 and
  none. V3 raised no master-version box. Its dialogue boxes rose to
  1,044 Previous and 890 Following, PfP's own on top of run 1's.
- Observation: the CS loads an `.esm`'s `.esp` masters in reverse of its
  master list, which explains run 2's order. Order alone clears the Voice
  boxes (V1, V2) but not the references.
- Inference: the CS resolves a reference into a master only when that
  master carries the master flag. H5 is settled: the order was a
  symptom, and the flag fixes both. The run 1 duplicate box is the
  English masters' or the core plugins', not PfP's.
- Uncertainty: no game run; how the game treats a flagged `.esp` in a
  save is untested. "Active File Warning" did not appear in V3.

### F19 -- T6: the dialogue links, and where the odd ones came from

- Date and investigator: 2026-10-30, orchestrator session.
- Commit and worktree state: 57e66dab, clean; built plugins dumped to
  `tmp/t6/`. Upstream plugins from git: the three at fc08b69d
  (`original/`) and `Espanol - Correccion Quests.esp` at 281b116a^, the
  plugin DEC-0202 folded into ours. Dumped to `tmp/t6/up/`.
- Commands, inputs, or reproduction: scratch scripts compared each
  info's `prev_id` and `next_id` with the same (topic, id) in its English
  master, then traced each differing link to the upstream plugin that
  holds the same link on the same info. Run 1's log
  (`tmp/vm-es2/run1-warnings.log`) holds 782 Previous and 732 Following
  boxes.
- Measurements or examples (links that differ from the English master):

  | Plugin | Names an id no file holds | Names an id the plugin's masters lack | Other upstream layouts | Our own inserts |
  | --- | --- | --- | --- | --- |
  | `Morrowind (es)` | 556 next, from Correccion Quests | 172, Tribunal.esm infos, from Correccion Quests | 20, upstream Morrowind | 4,409 |
  | `Tribunal (es)` | 0 | 0 | 1,137, upstream Tribunal and Correccion Quests | 618 |
  | `Bloodmoon (es)` | 1 next (Correccion Quests), 1 prev (ours) | 0 | 0 | 305 |

  Example, `A1_2_AntabolisInformant`: Correccion Quests added two quest
  name infos to the journal, one under Tribunal's id 5255489245623642 and
  one under its own 128602051931931990. The fold dropped them from
  `Morrowind (es)` but kept their neighbours' links, so the first entry
  links to Tribunal's info and the last to an id no file holds. F1's
  `VA_VampMarara` link is one of the 556.
- Observation: every link to a missing id is a Correccion Quests
  quest-name info the fold dropped. The one dangling `prev_id`
  (`A1_SleepersAwake` info 10139324673011720337 in `Bloodmoon (es)`)
  sends that info last in OpenMW, which is where the English puts it, so
  `esm-reverts` passes. The CS does not box a link to an info the plugin
  itself adds.
- Inference: H3 is settled in a mixed form: the odd links are upstream's
  (Correccion Quests), and our fold made 558 of them dangle by dropping
  the infos they named. No other tool of ours broke a link. OpenMW reads
  only `prev_id`, so it plays every topic in the English order; the
  Tribunal links keep that order in vanilla too, which loads every
  English master first.
- Competing interpretations: four offline models of the CS's comparison
  (each link against the master's record, against the plugin's own
  masters, against the merged list as each file loads, and after each
  whole file loads) match at most 1,438 of the 1,514 boxes, each with
  thousands of extra mismatches. The CS checks something narrower that
  this did not pin down, so the box count after a fix needs a CS run.
- Uncertainty: what the vanilla game, not the CS, does with a `next_id`
  that names nothing; OpenMW ignores it.
- Next action: D7.

### F20 -- T7: what vanilla needs in place of the OpenMW setup

- Date and investigator: 2026-10-30, orchestrator session.
- Commit and worktree state: 873def9e, clean.
- Commands, inputs, or reproduction: scratch scripts parsed the GOTY
  `Data Files/Fonts/*.fnt` and their `.tex` with the layout of
  `references/openmw/components/fontloader/fontloader.cpp#FontLoader::loadBitmapFont`
  and counted the inked pixels in each glyph slot; counted the missing
  characters in `layers/core/plugins`; compared each shipped `l10n`
  key with OpenMW's `files/data-mw/l10n/<Context>/gmst.yaml`.
- Measurements or examples:
  - Fonts. `Magic_Cards_Regular` and `century_gothic_font_regular` are
    laid out in CP437 order. Their CP437 slots hold á é í ó ú ü ñ É Ü.
    Nothing is drawn for ¿ ¡ Ñ ª º « », and CP437 has no slot for
    Á Í Ó Ú. OpenMW's loader comment lists the same gaps. Our plugins use
    ¿ 13,465 times, ¡ 6,336, Ñ 22, Á Í Ó Ú 558 together, and ª º 21; the
    ini text uses ¿ in 35 values.
  - `Morrowind.ini`. Vanilla reads the text from the ini itself, and
    `layers/core/assets/Morrowind.ini` holds every `fallback.TEXT_KEYS`
    value translated. Its `[Fonts]` section names the stock fonts. The
    release ships no ini, so it does not overwrite the player's
    (`tools/build/fallback.py`).
  - `l10n`. Interface has 47 of 58 keys from a GameSetting and Calendar
    15 of 35; vanilla reads those GameSettings from our plugins. The
    rest (durations, weekdays, date format, Copy, Move, Mouse, Reset,
    N/D) and every OMW* context are OpenMW's own UI.
- Observation: the stock fonts would show no ¿ or ¡ in most questions
  and exclamations.
- Inference: vanilla needs a bitmap font with these glyphs, and the ini
  text and a `[Fonts]` line in the player's own `Morrowind.ini`. It
  needs no replacement for `l10n`. `TES3ES_Cards.ttf` already draws every
  character (`just glyphs`), so the font can be drawn from it.
- Uncertainty: which slot vanilla draws for a cp1252 byte. If it reads
  the byte as the slot, á shows the ß glyph that sits there; OpenMW's
  loader instead maps through CP437 and says it follows Morrowind.
  Strings the exe holds itself were not checked. A VM screenshot of a
  line with á ¿ ¡ settles the first. Settled by F21.
- Next action: D8.

### F21 -- Morrowind.exe maps cp1252 bytes to CP437 font slots

- Date and investigator: 2026-10-30, orchestrator session.
- Commands, inputs, or reproduction: a scratch script searched the GOTY
  `Morrowind.exe` for a table whose entries for á é ñ ü are their CP437
  slots (0xA0 0x82 0xA4 0x81).
- Measurements or examples: one hit, a 128-byte table at file offset
  0x375ABC giving the slot for each byte 0x80 to 0xFF. ¿ goes to 0xA8,
  ¡ 0xAD, Ñ 0xA5, ª 0xA6, º 0xA7, « 0xAE, » 0xAF, É 0x90, Ü 0x9A. Á Í Ó
  Ú go to 0x41 0x49 0x4F 0x55, the plain capitals. Its substitutions
  match the ones `FontLoader::loadBitmapFont` copies (Á to A, † to +).
- Inference: vanilla draws each letter from its CP437 slot, as OpenMW
  does, so a font that fills the CP437 slots draws ¿ ¡ Ñ ª º. No font
  can draw Á Í Ó Ú apart from A I O U; our text uses them 558 times.
- Uncertainty: that the text renderer reads this table is inferred from
  its contents and OpenMW's match, not traced in the code. T12's
  screenshot, on the new font, confirms it.
