# The official plugins' Spanish ships switched on

Status: shelved (2026-11-13). Do not implement. The owner asked for the
plan on the guess that most players enable the official plugins, then
said that guess has no evidence. The game's own `Morrowind.ini` lists
only the three masters under `[Game Files]`, and OpenMW's setup imports
that list, so a player who changes nothing has the official plugins
switched off: the commented default of 0.0.8 is right for that player,
and a live line would stop their first start with a fatal error. The
owner chose to keep the default, sharpen the player texts and wait for a
player's report. The engine findings below (F2, the Patch for Purists
order) stay true and are why the file is kept.

The draft as written: it reverses
plan/261112-1236/D3 and I1, and the paste-line half of TOOL-0620. The
owner agreed to flip the default on 2026-11-13: "99% of players are going
to want the official plugins enabled." Owner calls 1 and 2 were answered
(pair plugins, named `<stem> - Patch for Purists (es).esp`) before the
shelving; neither is built.
TOOL-NNNN and DEC-NNNN are the next free numbers (0638 on 2026-11-13).

Who writes what. The orchestrator writes `docs/DECISIONS.md`,
`docs/GUIDELINES.md`, `docs/ROADMAP.md`, `README.md`, the `justfile`, and
the DIGEST lines of new TOOLING entries. An implementer hands those texts
to the orchestrator. Player texts land only as the owner approves them
("Owner texts").

## Problem, outcome, evidence

Core's paste block (`tools/build/release.py#write_notes`) writes the ten
`content=` lines of the eight official plugins' Spanish files commented
out, under `tools/mods/release.py#OPTIONAL_NOTE`. OpenMW does not enable
the English official plugins by itself; the player ticks them. A player
who ticks them and does not uncomment our lines gets no warning, and the
plugins are not just in English: core's plugins, loaded after them,
restate the vanilla records they change, so their items vanish (F2).

Outcome: in 0.0.9 the ten lines ship live in core's block and the
bundle's. A Patch for Purists player gets the plugins' records right
whatever the order of the two blocks (D4, owner call 1).

Evidence: scripted OpenMW 0.51.0 runs (revision f4bec41444, the same
commit as `references/openmw`) on 2026-11-13 from the 0.0.8 zips in
`release/`, unpacked in the session scratchpad. Each run used its own
`openmw.cfg` under `--replace=config --config <dir>`, the English game in
the owner's games folder, the pinned `references/mods/pfp`, and a Lua
driver that logs the content list, five records and two chests' contents
on the first frame, then quits. Each ran under `script` so a fatal error
is logged rather than shown in a box. Scratch scripts: setup.py, run.py,
don.omwscripts. Nothing outside the scratchpad was written; the
launcher was not run.

| Run          | Content order (after the masters)                          | Exit | Result                                                                   |
| ------------ | ---------------------------------------------------------- | ---- | ------------------------------------------------------------------------ |
| live         | English 8, core 4, official (es) 10                        | 0    | All Spanish; both chests hold the plugins' armor                         |
| commented    | English 8, core 4 (the 0.0.8 block as pasted)              | 0    | "Cruel Firestorm Arrow"; both chests lose the plugins' armor             |
| live-noen    | core 4, official (es) 10 (no English plugin enabled)       | 1    | Fatal: "asks for parent file adamantiumarmor.esp" (F3)                   |
| dup          | English 8 twice, core 4, official (es) 10                  | 0    | "Content file specified more than once" and quits, no window (F4)        |
| nofiles      | English 8 named, files absent, core 4, official (es) 10    | 1    | Fatal: "the content file does not exist" (F4)                            |
| en-after     | core 4, English 8, official (es) 10                        | 0    | Same rows as live (F5)                                                   |
| pfp-below    | English 8, PfP.esm, core 4, PfP (es) 2, official (es) 10   | 0    | Same rows as live (the documented order)                                 |
| pfp-above    | English 8, PfP.esm, core 4, official (es) 10, PfP (es) 2   | 0    | Both chests lose the armor; pauldron enchant 30; chest names swap (F6)   |
| pfp-block-en | PfP.esm, English 8, core 4, official (es) 10, PfP (es) 2   | 0    | Same rows as pfp-above                                                   |

Each run that started logged the same three warnings, none naming a file
of ours.

## Findings

- F1. A content list holds one line per file; the engine cannot tell who
  wrote a line. `references/openmw/apps/openmw/main.cpp#parseOptions`
  reads the `content=` values in order and aborts on a repeat;
  `references/openmw/apps/openmw/mwworld/worldimp.cpp#World::loadContentFiles`
  loads them in that order.
- F2. Silent side (the 0.0.8 default, run commented). The game starts
  with no new warning. With the English plugins on and our lines off:
  `cruel_firestorm_arrow` reads "Cruel Firestorm Arrow"; vanilla records
  read Spanish ("Arco largo de hueso"), because core loads after the
  English plugin. Core also restates the vanilla chests the plugins
  fill (DEC-0202): `de_p_chest_02_meldor` in "Caldera, Hodlismod:
  Armorer" holds only `potion_local_brew_01` x3 and `steel battle axe`,
  without the seven adamantium pieces; `de_p_chest_02_aryne` in "Tel
  Aruhn, Aryne Telnim: Smith" holds only the arrows, without the Domina
  set. The player sees nothing wrong; the plugin seems not to work.
- F3. Refusal side (live lines, English plugin not enabled, run
  live-noen). OpenMW stops at load with exit 1, logging:

  > Fatal error: File <data folder>/adamantiumarmor (es).esp asks for
  > parent file adamantiumarmor.esp, but it is not available or has been
  > loaded in the wrong order. Please run the launcher to fix this issue.

  The text comes from
  `references/openmw/apps/openmw/mwworld/esmloader.cpp#EsmLoader::load`.
  `references/openmw/components/debug/debugging.cpp#Debug::wrapApplication`
  shows the same text in a message box titled "OpenMW: Fatal error" when
  stdin is not a terminal, which is how a player starts the game (read
  from source; the runs used a terminal). It names only the first
  missing file; the player meets the others one by one.
- F4. A block that enables the English plugins itself (item 2):
  - (a) Player has not enabled them: the content list is the live run's,
    which starts and is all Spanish (F1).
  - (b) Player already lists them (run dup): OpenMW logs "Content file
    specified more than once: adamantiumarmor.esp. Aborting...", then
    "Quitting peacefully.", and exits 0. `parseOptions` returns false and
    `references/openmw/apps/openmw/main.cpp#runApplication` returns 0
    without the message box, so the
    player sees the game not open at all. The check is a case-sensitive
    string set, so a repeat in another case is not caught (not run).
  - (c) English lines after core's (run en-after): the same rows as live.
    By construction: each `(es)` plugin restates every record a core
    plugin also writes (TOOL-0636, plan/261113-0850/F11), and
    `load-order` already replays each English mod anywhere after its
    masters and before its overlay (`tools/checks/load_order.py`).
  - Without the files (non-GOTY editions, run nofiles): "Fatal error:
    Failed loading adamantiumarmor.esp: the content file does not exist",
    exit 1.
  - With Patch for Purists (run pfp-block-en): the block puts the English
    plugins after `Patch for Purists.esm`, unlike the documented order;
    the rows match pfp-above, since only our plugins' order decides them.
- F5. The launcher, read from source (not run). Opening it loads
  openmw.cfg's content list into a profile
  (`references/openmw/components/config/launchersettings.cpp#LauncherSettings::setContentList`)
  and ticks each listed file through
  `references/openmw/components/contentselector/model/contentmodel.cpp#ContentModel::setCheckState`,
  which also ticks every master of a ticked file that is in a data
  folder. So with live `(es)` lines and the English files present, the
  launcher ticks the English plugins itself and writes them back on
  close. `#ContentModel::sortFiles` puts each master before its
  dependents, and `#ContentModel::setContentList` only moves a listed
  file later, so the English plugin stays before its `(es)`. The model
  holds one row per file: a name listed twice comes out once, at its last
  listed place. A file named but absent is dropped on save; an `(es)`
  whose master is absent stays ticked with a missing-dependency error
  (`#ContentModel::checkForLoadOrderErrors`).
- F6. Patch for Purists order (item 3). Core's block comes first, so its
  live official lines load above the PfP block's. Run pfp-above against
  pfp-below: `de_p_chest_02_meldor` and `de_p_chest_02_aryne` lose the
  armor as in F2 and read "Cofre de madera" for "Cofre";
  `com_chest_01_arrows` reads "Cofre" for "Cofre de madera";
  `adamantium_pauldron_right` has enchant capacity 30 for 100. These are
  rows of the clash-keep files, which judge the keys both shipped plugins
  write (TOOL-0636's `layer-clash`, `tools/checks/layer_clash.py#shipped`):
  11 rows against pfp in `layers/adamantiumarmor/keep/clash-keep.tsv` (2),
  `layers/areaeffectarrows/keep/clash-keep.tsv` (1),
  `layers/lefemmarmor/keep/clash-keep.tsv` (3),
  `layers/entertainers/keep/clash-keep.tsv` (4, three of them lines) and
  `layers/ebqartifact/keep/clash-keep.tsv` (1, a line). Each judges the
  official plugin's copy the winner, which needs its `(es)` after PfP's.
  No check replays the other order: `load-order`'s `combined` loads our
  plugins in tree order only, and `layer-clash` judges the winner of
  that order. Expansion Delay shares no key with an official layer (its
  clash-keep lists only pfp rows), and the two erratas that both carry
  the Suran slave market carry it equal (plan/261113-0850/D9).
- F7. No paste-block design across two blocks fixes F6 by construction.
  Two plugins that write one key differently leave the last one's; the
  engine enforces order only through masters, and neither plugin may
  master the other's mod. The order-free design needs a third plugin
  that masters both and restates what both write (D4).
- F8. A live rider line must be uninstallable. Core's DESINSTALAR list is
  `tools/mods/release.py#pasted` of the folder's own content and fonts
  (`tools/build/release.py#write_notes`); it omits the riders' lines,
  which a 0.0.8 player who uncommented them also could not find there.
- F9. The documented English order disagrees with the layers. The
  Nexus example (`layers/core/nexus/description.bbcode`) loads the
  English official plugins before `Patch for Purists.esm`; each official
  `layer.toml` says a load order lists `Patch for Purists.esm` before
  every `.esp`, and the clash-keep notes say the plugin's copy "wins in
  the English game too". In OpenMW the list order decides, so under the
  documented order the English game loses the adamantium armor to PfP's
  chest. Our end state does not depend on it (F4 c); the player texts
  below avoid the claim. FU1.

## Decisions

- D1. Live by default. Core's paste block and the bundle's write each
  shipped rider's `content=` lines live, in today's place (after the
  folder's own lines, before the fallbacks), under a new comment. The
  refusal (F3) names the file; the silent side (F2) shows nothing and
  breaks the plugin. A player without an English plugin comments its
  lines out.
- D2. The block never names an English plugin (F4 b: a repeat quits with
  no window, and the players most likely to have ticked the plugins are
  the ones it would hit). The launcher already ticks them from the live
  `(es)` lines (F5).
- D3. A rider's lines join DESINSTALAR (F8): `@LINES@` lists the
  folder's content, then each shipped rider's lines, then the fonts.
- D4. (Owner call 1, recommended option.) Order-free Patch for Purists:
  for each in-parent mod layer that loads `after` a layer with a folder
  of its own (today pfp), a pair plugin restates, with the declared
  order's end state, every key at `load-order`'s grain that both sides'
  shipped files write (a flat record, a topic with the lines of both
  sides, a cell header, a reference). A side is the layer's shipped
  plugins and errata. The pair masters both sides and ships, live, at
  the end of the other layer's block (the PfP zip), so the engine loads
  it after both whatever the blocks' order. A pair with nothing to
  restate ships nothing (TOOL-0637's rule). The bundle has one block in
  the declared order, where a pair restates only, so the bundle ships
  none and `#example` is unchanged.
- D5. Names. The pair is `<English stem> - Patch for Purists (es).esp`
  (owner call 2), after the errata's `<stem> - correcciones extra
  (es).esp`; the parent layer's English stem comes from its pin.
- D6. One owner. `tools/mods/release.py` decides which rider and pair
  lines a block writes; `#write_notes`, `#assemble_bundle`, the mod
  zip's `#assemble` and `tools/build/release.py#example` read it.
- D7. Upgrade from 0.0.8: none beyond ACTUALIZAR, which already says to
  repaste a changed block.

## Invariants

- I1. Pasted unchanged after the player ticks the English plugins, core's
  block loads every shipped rider's Spanish (replaces
  plan/261112-1236/I1).
- I2. No block names an English plugin's file.
- I3. With pairs (D4), the end state of every key a file of ours writes
  is the same with core's block before the PfP block as in the declared
  order.
- I4. Every live line a folder's block writes is in its DESINSTALAR list.

## Proof obligations

- PO1. `tests/test_release.py`: core's block and the bundle's write a
  rider's plugin and errata lines live, after every line of the folder,
  under the new comment; no comment and no line without a rider; a draft
  rider and a do-nothing rider (D13) write nothing; `example` accepts the
  live list and still refuses a page that lists a layer that ships
  nothing; DESINSTALAR lists the rider lines (I4). The existing tests
  `test_a_layer_that_ships_in_its_parent_is_switched_off_there`,
  `test_a_switched_off_layers_errata_ships_under_its_plugin`,
  `test_a_block_with_no_such_layer_has_no_commented_line` and
  `test_a_mod_layer_whose_plugin_would_do_nothing_ships_none` change
  their expectations.
- PO2. (D4) Pair tests: a key both sides write ends equal in both block
  orders with the pair and differs without it; no pair without such a
  key; the pair masters both sides; it ships in the PfP folder and block
  after PfP's lines and in neither core's folder nor the bundle; I4 holds
  for the PfP block.
- PO3. (D4) `load-order`: the set replay also runs the riders above the
  layer they load after, then the pair, and must equal the declared
  order for every key a file of ours writes; a test where a missing pair
  fails it.
- PO4. Scripted OpenMW runs on the staged 0.0.9 folders, as in the
  Evidence (the same driver), one per case: live with the English eight
  (all Spanish, both chests hold the armor); live with none (the F3
  error, exit 1); English lines after core's (rows equal to live); no
  English files (the F3 error); core block then PfP block with the pairs
  (rows equal to the declared order, I3); the same without the pairs
  (the F6 rows, a control); the bundle's block. A dump comparison as
  plan/261113-0850/PO7 for the PfP pair case.
- PO5. Owner, in the launcher (not scriptable): on a throwaway profile,
  paste core's 0.0.9 block with no English official plugin ticked, open
  the launcher. Expect the eight ticked, and after closing, the
  openmw.cfg lists each before its `(es)`. This settles owner call 3.
- PO6. `just precommit` passes after each commit; `just check` before
  the release (TOOL-0440).

## Deliverables beside the code

- `tools/layout.py` (the `in_parent` comment), `docs/DEVELOPMENT.md`
  "The release folder" (the in-parent paragraph: lines live; with D4,
  the pair in the other layer's folder).
- `docs/TOOLING.md`: TOOL-0620's Rule and Why follow D1 ("writes its
  `content=` lines live after every line of its parent (TOOL-NNNN)");
  its Rejected "a block that enables the English plugins" gains "a
  repeated `content=` line quits OpenMW". New TOOL-NNNN (draft below).
  With D4, TOOL-NNNN+1 for the pair plugin and the `load-order` replay.
- `docs/checks.md`: `load-order` Guards (PO3), with D4.
- `docs/DIGEST.md` (orchestrator): the release line ending "an
  `in_parent` mod layer ships switched off in its parent's" reads "ships
  on in its parent's"; cites add TOOL-NNNN.
- `STATUS.md`: a 0.0.9 item, closed by C3.

TOOL-NNNN draft:

> TOOL-NNNN. A rider's paste lines ship live (2026-11-13, plan/261113-1144,
> amends TOOL-0620)
>
> Rule: core's paste block and the bundle's write each shipped rider's
> `content=` lines live after the folder's own, under one comment
> (`tools/mods/release.py`), and its DESINSTALAR list names them. No
> block names an English plugin.
>
> Why: with the lines off, a player who ticks an official plugin reads it
> in English and loses its items to core's restated records; with them
> on, a missing English plugin stops OpenMW with its name.
>
> Rejected: commented lines (plan/261112-1236/D3); a block that enables
> the English plugins (a repeated `content=` line quits OpenMW with no
> window).

## Owner texts

Every text here goes to the owner for approval before it lands. Text
under "With D4" lands only with owner call 1's option C.

Block comment over the ten lines (replaces
`tools/mods/release.py#OPTIONAL_NOTE`), two lines:

> # Plugins oficiales de Bethesda en español: cada línea necesita su
> # plugin en inglés activado. Si no usas uno, pon # al principio de su línea.

`layers/core/dist/LEEME.txt`, end of step 5 adds:

> El bloque también activa los plugins oficiales en español, que
> necesitan sus plugins en inglés activados (ver PLUGINS OFICIALES).

`layers/core/dist/LEEME.txt`, section PLUGINS OFICIALES, whole:

> Morrowind GOTY trae ocho plugins oficiales de Bethesda. Esta carpeta
> trae su versión en español, y el bloque que pegaste ya la activa. Cada
> línea en español necesita su plugin en inglés activado, en el lanzador
> de OpenMW o en tu openmw.cfg. Si un plugin tiene dos líneas, la segunda
> son sus correcciones extra. A la izquierda va el plugin en inglés:
>
> @OPTIONAL@
>
> Si falta un plugin en inglés, OpenMW no arranca y dice qué archivo
> pide. Actívalo, o pon # al principio de sus líneas en español si no lo
> usas. Si tu edición de Morrowind no trae estos plugins, pon # al
> principio de todas esas líneas.

Without D4 (option A of owner call 1) the section keeps its last
sentence: "Si también usas la versión en español de Patch for Purists,
mueve esas líneas debajo de las de ese mod."

`layers/core/dist/LEEME-completo.txt`, section PLUGINS OFICIALES: the
same text as core's (it has no Patch for Purists sentence today).

`layers/pfp/dist/LEEME.txt`, step 6, with D4:

> 6. El bloque también trae, al final, una línea por cada plugin oficial
>    de Bethesda que cambia lo mismo que Patch for Purists, como
>    content=adamantiumarmor - Patch for Purists (es).esp. Con ella, lo
>    que añade ese plugin oficial (como la armadura de adamantio del cofre
>    de Hodlismod) no se pierde. Si no usas ese plugin oficial, pon # al
>    principio de su línea, aquí y en el bloque de tes3-es.

With option B of owner call 1 instead:

> 6. Borra del bloque de tes3-es las líneas content= de los plugins
>    oficiales: este bloque las trae otra vez, después de las suyas, que
>    es donde deben ir. Si quedan en los dos bloques, OpenMW no arranca.

With option A, step 6 reads: "Mueve las líneas de los plugins oficiales
del bloque de tes3-es debajo de las de este bloque."

`layers/core/nexus/description.bbcode`:

- Requisitos adds a third item:

  > [*][b]Los plugins oficiales de Morrowind GOTY[/b], activados en
  > inglés. Si no los tienes, ver Plugins oficiales.

- Example comments: "# Opcional: los plugins oficiales de Bethesda, en
  inglés" becomes "# Los plugins oficiales de Bethesda, en inglés";
  "# Opcional: los plugins oficiales en español, solo los que tengas
  activados en inglés" becomes "# Los plugins oficiales en español (cada
  uno necesita el suyo en inglés)". The `content=` lines do not change,
  so `#example` passes unchanged.
- Section "Plugins oficiales (opcional)" becomes "Plugins oficiales",
  with this text after the list of eight (the list stays):

  > Morrowind GOTY trae ocho plugins oficiales de Bethesda. La carpeta de
  > tes3-es trae su versión en español, y el bloque que pegas ya la
  > activa. Cada línea en español necesita su plugin en inglés activado,
  > en el lanzador de OpenMW o en tu [font=Courier New]openmw.cfg[/font],
  > como en el ejemplo de Instalación. Si no usas uno, pon
  > [font=Courier New]#[/font] al principio de sus líneas en español; si
  > tu edición no trae estos plugins, al principio de todas. Si falta un
  > plugin en inglés, OpenMW no arranca y dice qué archivo pide. El
  > [font=Courier New]LEEME.txt[/font] dice qué línea es de cada plugin.

  The sentence "Si también usas Patch for Purists (es), mueve esas líneas
  debajo de las suyas, como en el ejemplo de Instalación." goes with D4
  or B, stays with A.
- With D4, the Patch for Purists item of "Traducciones de mods" adds:
  "Trae también una línea por cada plugin oficial que cambia lo mismo que
  el mod, para que no se pierda lo que ese plugin añade."

`README.md` (orchestrator), the official plugins row's "What it is":
"The eight free plugins the GOTY edition ships, on by default; each
needs its English plugin enabled".

DEC-NNNN draft (orchestrator):

> DEC-NNNN. The official plugins' Spanish ships switched on (2026-11-13,
> plan/261113-1144)
>
> Rule: core's paste block and the bundle's load each official plugin's
> `(es)` files. A player without an English official plugin comments
> its lines out; OpenMW names the missing file.
>
> Why: most players enable the official plugins (owner, 2026-11-13). With
> our lines off, a ticked plugin reads in English and loses its items to
> core's restated chests, with no warning; a missing English plugin
> stops OpenMW with its name.
>
> Rejected: lines off by default (plan/261112-1236/D3); a block that also
> enables the English plugins (a repeated `content=` line quits OpenMW
> with no window).

Release notes for 0.0.9 (Nexus changelog, owner): "Los plugins oficiales
en español vienen activados: activa sus plugins en inglés o comenta sus
líneas."

## Out of scope

- OOS1. The documented English order (F9, FU1).
- OOS2. The engine's message texts; OpenMW owns them.
- OOS3. Expansion Delay: no key shared with an official layer (F6).

## Accepted risks

- AR1. A player without the English plugins meets a refusal per missing
  plugin, one at a time (F3). The launcher fixes all eight at once when
  the files exist (F5); a non-GOTY player comments ten lines.
- AR2. A 0.0.8 player who keeps the old block keeps the old behaviour
  (D7).
- AR3. F5 is read from the launcher's source, not run; PO5 checks it.

## Rejected ideas

- RI1. A block that enables the English plugins (F4): a repeat quits with
  no window; non-GOTY editions fail; with Patch for Purists it loads the
  English plugins after `Patch for Purists.esm`.
- RI2. Keeping the lines commented (F2): the failure is silent and
  breaks the plugins' items, not just their text.
- RI3. Pair content in PfP's own plugin or errata: either must then
  master the official plugins, and a PfP player without them could not
  start (F7).
- RI4. Letting PfP's copy win the 11 keys so core's block order is
  right: the plugins lose their armor (F6).
- RI5. One pair plugin for all five layers: a PfP player missing one
  official plugin would have to drop the fix for all five.
- RI6. Core's block carrying the PfP lines commented, with the PfP zip
  giving only a `data=` line: it trades one instruction for another and
  splits a zip's lines across two folders.

## Owner calls

1. The Patch for Purists order (F6, F7). Options:
   - C (recommended): pair plugins, D4. Correct by construction; no
     instruction about order. Cost: five more files and live lines in
     the PfP zip today (the five layers with shared keys), a new
     generated plugin with its tests and a `load-order` replay; a PfP
     player who skips an official plugin comments its pair too, and
     OpenMW names it if they forget.
   - B: the PfP block restates the ten lines after its own; its LEEME
     says to delete them from core's block. Forgotten, a direct start
     quits with no window (F4 b); the launcher would keep the last place,
     which is right (F5, from source). No new tooling beyond the block.
   - A (rejected): today's instruction to move the lines. Forgotten, the
     plugins lose their armor with no warning (F6).
   Rejected: A, a silent failure behind an instruction.
2. The pair's name (with C). Recommended: `adamantiumarmor - Patch for
   Purists (es).esp`, the errata's shape. Rejected: a Spanish tag such
   as `adamantiumarmor - compatibilidad PfP (es).esp`, which hides which
   mod it pairs with.
3. A launcher sentence in the player texts, once PO5 confirms F5.
   Recommended: add to core's LEEME and the Nexus section "Si abres el
   lanzador de OpenMW, activa solo los plugins en inglés que estén en tu
   carpeta Data Files." Rejected: saying it before PO5, since F5 is read
   from source only.

## Could not establish

- The launcher's behaviour (F5) and the message box (F3) were read from
  source, not run, by the task's rule.
- Whether the launcher writes openmw.cfg on close without Play; the
  owner's report says it does.
- What a repeated `content=` name in another case does (F4 b).
- Whether a pair needs more than the 11 clash-keep keys, for topic
  order; D4's rule and PO3 decide that, not this draft.
- No `just check` or build ran; the evidence is the 0.0.8 zips.

## Commit progress

- [ ] C1. feat(release): the official plugins' lines ship live. D1, D2,
  D3, D6, I1, I2, I4; PO1. `tools/mods/release.py` (the note, the live
  lines, DESINSTALAR), `tools/build/release.py#write_notes` and
  `#assemble_bundle` docstrings, `tools/layout.py`, `tests/test_release.py`,
  `docs/DEVELOPMENT.md`, TOOL-NNNN and TOOL-0620, STATUS. Owner texts:
  the block comment, both LEEME sections and step 5, the Nexus
  Requisitos, example comments and section, README row, DEC-NNNN and
  the DIGEST line. The PfP move sentence stays until C2.
- [ ] C2. feat(mods): a pair plugin makes the Patch for Purists order
  not matter. D4, D5, I3; PO2, PO3. Lands only with owner call 1's
  option C (option B replaces it with the PfP block change and no new
  tool; option A drops it). Owner texts: PfP step 6, the Nexus PfP
  sentence; the move sentences go. TOOL-NNNN+1, `docs/checks.md`.
- [ ] C3. docs: record PO4 and PO5 in this plan and STATUS. Owner call 3
  after PO5.

## Follow-ups

- FU1. The documented English order (F9): the Nexus example loads the
  English official plugins before `Patch for Purists.esm`, while the
  layers' notes assume after. Ask the owner which the English game
  should use, then fix the example or the notes.

## Implementation discretion

The constant's and helpers' names; whether `@OPTIONAL@` keeps its name;
how the pair generator computes the shared keys (from `layer-clash`'s
shipped sets and the topic replay, or a merge diff), as long as PO3
proves I3.
