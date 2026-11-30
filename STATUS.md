# STATUS.md

<!-- history-note -->
> This file holds only what is in force. Superseded entries and older
> wording are deleted; git keeps them. Find an entry with
> `git log -S DEC-0417`, a run with `git log --grep RUN-A385`, and old
> wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

The working board: what is in flight, queued and deferred. A run's
commit subject ends in its `RUN-A###` token.

## Current position (2026-11-13)

Every ROADMAP.md pass is closed, as is the engine UI track (DEC-0145,
DEC-0147). Every spoken line, Say clip and video line is voiced in
Spanish or skipped with a reason (`just voice-ui`).
Release 0.0.9 is the current one: on 2026-11-13 it went up on GitHub
(tag `v0.0.9`), the same day as 0.0.8. It changes no game text: its
notes lead with the OpenMW launcher (TOOL-0638). The owner uploads it
to Nexus Mods (https://www.nexusmods.com/morrowind/mods/60800), the core
zip as the main file and the two mod zips as optional files, and pastes
in the new description. 0.0.8 added the official plugins in Spanish, the
`.cel` place names and the lean mod patches. Every layer shares one
version (TOOL-0532).
Read "Open owner calls" first.

A run goes through `just run` (TOOL-0345). Books take the combined brief
(`docs/briefs/20260909-books-brief.md` plus
`docs/briefs/20260924-books-brief-addendum.md`):

    just run prepare book <from> <to> --brief docs/briefs/20260924-books-brief-combined.md --what "books (...)"
    # Workflow translate-batches, args: the JSON prepare wrote (tmp/runs/book-<from>-<to>.args.json)
    just run finish tmp/runs/book-<from>-<to>.args.json   # disputes -> tmp/runs/<name>.disputes.json, dry-run, spelling, draft commit subject
    # dispute review: an Opus agent decides each dispute and patches the verified files
    just run finish tmp/runs/book-<from>-<to>.args.json --apply --decided   # apply, then the check set

A player-sex run takes `docs/briefs/20261021-player-sex-brief.md` plus an
addendum with its rules and per-line notes; git log has earlier
addenda (`git log --diff-filter=D -- docs/briefs/`).

## Queue

Every prose unit of `layers/core/tables/prose-plan.tsv` is done, books
and voiced lines both (DEC-0544; RUN-A421, RUN-A422, RUN-A424).

### Vanilla engine support

ROADMAP pass 8, owned by `docs/research/1-vanilla-engine/`. Parked by
the owner on 2026-10-30 until the OpenMW translation is polished and has
players; its index row names where to resume. It is not a goal while
parked: its open items (D7 B, B2, the game run, D4, D5) block nothing.
The 31-byte name rule is deferred by
the owner (`research/1/D4`). Script recompiling goes through a
command-line tool in `danmw` (`research/1/D3`, roadmap B).
`docs/VANILLA.md` lists each vanilla change and how to reverse it.

### Top mods

Owned by `docs/research/3-top-mods/`, started 2026-11-13: what it takes
to ship Spanish for the top N mods. The owner put Tamriel Rebuilt
first, with Tamriel_Data, then Morrowind Rebirth (`research/3/D1`,
2026-11-26). Both are sized (`research/3/F16`, F17 for TR 26.11.19).
Their layer plan is sliced and in implementation
(`docs/plans/impl/261126-1044-tamriel-rebuilt-layers.md`, roadmap B2): a
mod layer now builds, packs and is checked on a mod layer (TOOL-0643,
TOOL-0644), its errata judged on its English chain (TOOL-0645), and each
use of a topic core splits by master goes where its `split-topics` row
says (TOOL-0646). An object name neither a layer's own entry nor its
partner gives takes the layer's `names` row, a mod ancestor's, or core's
one rendering of that name and kind (TOOL-0649); a batch translates such
a name once and writes it as that row (TOOL-0659). A `bundle = false`
layer heads a set the bundle and core's checks leave out (TOOL-0647), and
a full release skips each draft and names it (TOOL-0648). The Tamriel_Data, Mainland and Factions
drafts are in (`layers/tamriel-data/`, `layers/tamriel-rebuilt/`,
`layers/tamriel-rebuilt-factions/`): each builds on real data, and
`just check tamriel-data` checks the set. `just build <layer>` writes
each refusal to `tmp/<layer>/<plugin>.refused.tsv`. A fresh clone needs,
for each layer, `just mod-fetch <layer> <download>`; TR's download serves
both tamriel-rebuilt and tamriel-rebuilt-factions. Each header's author
is over the header's 32 bytes, so each layer needs a `[mod] author` as
pfp's has. `cell-names` holds each cell name part to its chain's Spanish
(TOOL-0650); Mainland's 68 shared parts wait for
plan/261126-1044/C15's rows. A mod layer's `lint` holds its own Spanish
to every ancestor's terms (TOOL-0651). A mod layer's run checks its whole
game's spoken links against the English (TOOL-0652). The TR set loads
after PfP and before Expansion Delay (`[mod] before`, TOOL-0655), and
its run judges each record it writes with any bundle layer, and DEC-0176
on the whole set (TOOL-0656). Each install's checks judge the order its
player loads: the bundle loads its riders after Expansion Delay, core's
zip notes tell a zip player the same, and the TR head's run judges each
bundle pair the TR install reverses (TOOL-0658). The TR set's
`layer-clash` finds 20 clashes, none with a verdict yet: TD with PfP on 10 lines and 2 factions, TD with
Expansion Delay on 4 Solstheim lines, Factions with PfP on 2 lines and 2
factions. Write their `clash-keep` rows once the drafts ship every
record E15 counts (plan/261126-1044/FU22). A new TR version is pinned
with `just mod-pin` while the outgoing file is still in place: it
reports each string the version changes, adds or removes with the
outgoing Spanish, and batch items carry that evidence (TOOL-0657). A mod
layer's batch chunk stops at a size budget, so a large shared name, such
as TD's `Book:<Placeholder>`, is a chunk of its own (TOOL-0660). TD's
developer names no player sees (`<Placeholder>`, `<Template>`,
`<Deprecated>` and a few more) are `unseen:` rows of its `names` table,
kept in English, and its build stops if its cells or a child's place one
outside the test cells (TOOL-0661). Their records' other text (book
templates, rank names) stays English too, and TD's news scripts that name
unused slots are pinned in its `unseen-keep` file; re-read them at each
pin of the set (TOOL-0663). TD's armor "Dummy Decapitation"
stays in the pass: Mainland's dead Borgas Too-Sure carries it. Next:
plan/261126-1044/C14. The pilot of five TD names chunks is applied:
161 `names` rows, TD's first terms and 15 more `unseen:` rows for test
NPCs and catalog chests. Its brief is
`docs/briefs/20261129-c14-names-brief.md`; its "The run's order" lists
the steps left before the remaining chunks (TD's topic rows, rank
names, signs after C15). The rest of TD's names runs in waves of
about 40 chunks; each starts from its family shortlist (`just
families`, TOOL-0667) and settles its terms before the next. Waves 1
to 3 (RUN-A426, RUN-A427, RUN-A428) are applied with their terms and
the owner's rulings, which the brief records; their names fit their
lists (TOOL-0666). Wave 3's other "coins:" notes are not yet terms.
Wave 4 (`c14-td-w4.000`-`061`, RUN-A429) is fully applied, its 19
held names on the owner's rulings of 2026-11-30, with TD terms for
Passion Fruit "Maracuyá", Injunction "interdicto" and Brina Cross
"Cruce de Brina". The deprecated scroll "The Mistress" is an `unseen:`
row. Brina Cross is "Cruce de Brina" (TD term `brina-cross.place`):
C15's cell row, the banner T_Imp_SetCyr_BannerTownBrina_01 and the
texts of T_News_AbMonitor_10, T_News_AbMonitor_13 and
T_Sc_GuideToAnvilPC must use it.
Step 4 is done: TD's 31 new topics have their owner-approved ids in
`layers/tamriel-data/topics.tsv`, with two AddTopic ids no topic has
("Kingdom o the Reach", "local priests") kept as they are; core's
"nueve hoyos" and "grandes credos" lines follow. Those links resolve
only once TD's own lines of the topics are translated. Still refused: the
test script T_ScTest_TopicsTR4, which no script starts, adds both
"pilgrimage" and Bethesda's typo "pligrimage". Core pairs only the typo
with "peregrinaje" (DEV-CORE-6). A second core row for "pilgrimage"
fails `topics` ("over-claimed": two rows on one Spanish record of one
master; core's other folds span masters), and a TD row may not rename a
parent's topic (tools/mods/renames.py#Maps.own_problems). Clearing it
takes a tool change that lets `topics` accept a declared same-master
fold; the orchestrator decides. For TR: its line
6398485168604393 ("access your accounts") must use the singular id "tu
cuenta bancaria" or take a `links.tsv` exception when translated.
The C14 TD names are done, save the activator chunks that wait on C15.
Step 5's rank words are all TD terms (`*.rank` in TD's terms): Fable's
triage approved 2026-11-30, and the 11 class C words on the owner's
rulings of the same day (Enforcer keeps core's enforcer.class "Matón";
Servant is "Sirviente" in the Reach, "Fámulo" in the vampire clans).
The rank run is ready, not launched: `tmp/runs/c14-td-ranks.args.json`,
482 items in 15 chunks, re-extracted with every rank term; the split
script is the session scratchpad's `rank_groups.py`. "Knight of ___"
keeps its blank, "Caballero de ___" (term knight-of-blank.rank): TD's
lint with it added reports nothing new, so it needs no keep row; give
the item a `rationale` so the verifier keeps the blank.
Wave 4's "coins:" notes are not yet terms. Old Ebonheart is "Vieja Ebonheart" (TD term
`old-ebonheart.place`): C15's cell rows must use the same form. The
doc's task ledger holds the rest.

## Open owner calls

Blocked or deferred work. Each item names its entry and who can unblock
it; do the work, then delete it (AGENTS.md says where a lasting ruling
goes).

Wording and register calls are the editor's;
destructive steps, rows of the two protected lists and reversals of an
earlier owner call go to the owner.

### Waiting on the owner (from 2026-10-15)

- **Expansion Delay's header names no page** (2026-11-12). Every other
  shipped plugin's description ends with the Nexus page's address. Its
  own is 230 of the header's 256 bytes, so the address fits only if the
  mod's description is shortened.
- **Errata rows for Patch for Purists** (owner; a later idea). Send the
  errata's rows to Patch for Purists' author.
- **In-game look at 0.0.4** (DEC-0025; owner, deferred 2026-10-20).
  Where OpenMW clips with no ellipsis (repair, recharge, quick-key magic,
  magic menu), check the 33 names that clipped in 0.0.4 in their new
  forms (RUN-A320) and those within 8 px of their budget
  (`tmp/width/research.md`; e.g. `gauntlet_fists_l_unique`,
  `adamantium_shortsword_db` at 277 px), plus the l10n labels "Compartir
  con el compañero" (Share) and "Precio por tu cabeza" (sBounty). Shorten
  a clipped name by the rungs of DEC-0025. Once a split ships, check
  that `Morrowind (es).top` links "forastera" (TOOL-0389). `just play`
  (TOOL-0515) starts the fresh builds in a profile of their own.
- **No-op records** (DEC-0202; owner). 4574 records byte-identical to
  their last English master stay in the plugins. Deleting them fails `just
  coverage` (2727 en-only), and a gate that accepts absence would hide
  untranslated names. Revisit at the project's end. Cell, path grid,
  Region and cell-setting records are excepted: they are deleted
  (DEC-0634); none was a no-op before C1, so the count holds.
- **Voiced female twins** (DEC-0399(3), DEC-0415; owner). A voiced twin
  plays its male line's clip until the owner makes it its own.
- **Preferred locale** (owner; not a call). No release file sets
  `preferred locales` (OpenMW reads no data-directory `settings.cfg`), so
  a player picks "español" under Language (LEEME.txt). Raise it if
  obscure.

### Open for the orchestrator

- **0.0.9 blocks the main quest** (owner, 2026-11-13; DEC-0639,
  TOOL-0640). Its topic id "Órdenes" never linked from "órdenes", so
  Caius never offers his orders. Fixed in the tree: the id is "órdenes",
  the ship topic is "Columbrete-Élfico", and two Bloodmoon lines carry
  `@Órdenes#`. The owner saw Caius offer the topic in OpenMW on a new
  game, by the journal stage and by handing him the package; 0.0.10
  carries the fix. Not checked: what a 0.0.9 save that already learned
  "Órdenes" does with the new id.

- **Engine comparison check** (2026-11-13; plan/261113-1855, TOOL-0641).
  `link-oracle` is in every layer's check set and reports no difference
  on any layer. Left: its Linux build is not shown, and FU1, a scripted
  OpenMW run that asserts Caius offers "órdenes".

- **Ids still keyed by `str.lower`** (2026-11-13; TOOL-0640, TOOL-0642). Keep
  files, the mod store and `tools/tree/align.py`'s info signatures now
  key by `tools/tree/fold.py#engine_fold`, and so do `twin_drift`,
  `audience`, `typography`, `tools/mods/batch.py` and
  `tools/mods/overrides.py`. Kept on purpose: `script_compile`'s `Look`
  folds wider to report two records that differ only in case, and
  `voice_text` keys clip paths as the voice tools do. Left: many other
  modules still lower ids in maps of their own (`rg -c '\.lower\(\)'
  tools` lists them; `tools/tree/align.py#key`, `player_sex`,
  `tools/edit/batch.py`, `tools/build/errata.py` and `check_esm_reverts`
  hold the most). Each lowers both sides of its own lookup, so it errs
  only where two spellings differ in an accented capital. The owner
  chose a check over a full sweep: `id-case` fails on two record ids
  that differ so, in any layer. Not covered: a mention of an id in the
  other case, in a table row or a script. No layer file holds one today
  (a scan of `layers/`, 2026-11-13). The tools that join table rows to
  ids and write what the game loads now key by the engine's fold: the
  errata builder and its two checks, the `said` table
  (`tools/tree/said.py`) and the mod generator. `tools/links/topics.py`
  lowers only to sort. Left: the check-only modules, and cell names and
  object ids everywhere, which no layer translates.

- **Saves from 0.0.7** (owner, 2026-11-13; research/2 D2, F15). Saves
  from 0.0.7 or earlier break under the next release: doors in visited
  places fail and the HUD freezes. The owner chose no note in `LEEME.txt`
  or the release notes, since nobody uses the mod yet. Reopen if a player
  reports a broken old save.

- **Lean mod patches** (owner, 2026-11-13; plan
  `docs/plans/impl/261113-0850-lean-mod-patches.md`). Before 0.0.8, each
  mod layer's plugin stops restating what its English mod writes
  (TOOL-0636, TOOL-0637). Done: every commit is in, the scripted OpenMW
  0.52 runs pass and the owner's in-game look was good on all five
  points (the plan's C5 holds both). It ships with 0.0.8.
- **Official GOTY plugins** (owner, 2026-11-12; plan
  `docs/plans/impl/261112-1236-official-plugins.md`). All eight are
  verified (2026-11-13) and ship in 0.0.8 inside core's zip, switched
  off in the paste block; the plan's Status and C4 to C11 hold the
  results. They stay switched off: the game's `Morrowind.ini` enables
  only the three masters, so a player who changes nothing has them off
  (owner, 2026-11-13). 0.0.9 says so in shorter
  player texts. Optional, not done: the full Firemoth trip and the
  EBQ_Artifact fight played by hand. A fresh clone needs, for each
  layer, `python3 -m tools.mods.source fetch --layer <layer>
  "$MW_DATA/<plugin>"`.
- **Launcher-first install** (owner, 2026-11-13; TOOL-0638). Released
  in 0.0.9: core's LEEME and the Nexus description lead with the OpenMW
  launcher and keep the paste block as the manual route; core's folder
  gains `pegar-textos-y-fuente.cfg`. The two mod folders' notes and the
  description's mod section follow; the bundle keeps the paste route.
  The launcher sorts the official plugins' Spanish files above the
  Patch for Purists ones, where they lose what both write (a replay
  with `tools/mods/merge.py#Merge`, 2026-11-13: 7 records, 4 lines and
  2 topics' order; clean without mods, and clean once the official
  files sit below). The notes tell that player to drag them down.
  Won't fix unless a player reports it (owner, 2026-11-13): the loss is
  small and the drag note covers it. The fix would be a third plugin
  per official plugin that masters both sides and restates what both
  write, which adds files with warnings to every player's launcher
  list; the deleted plan `261113-1144-official-plugins-on` in git holds
  the design (D4). Also known and left: with Siege at Firemoth and
  Patch for Purists, our documented order puts the chargen captain's "Soy %name"
  line of `greeting 1` before his "¿Dónde están tus papeles?" (the
  replay, and OpenMW's own list read through Lua's
  `core.dialogue.greeting`, 2026-11-13). The two papers hand-over lines
  still come first, so the game start works; only a player who reaches
  him without the papers hears the other line.
  The owner's launcher pictures are in `screenshots/` and on the Nexus
  page, and the description shows two of them;
  `screenshots/annotate.py` redraws the labelled ones.
- **Cell names** (owner, 2026-11-12; DEC-0631). An audit of every cell
  name led to 117 renames; prose and signs follow. The cell table holds those names (TOOL-0630).
- **Expansion Delay layer** (DEC-0479). Released for testers as 0.0.1
  (on core 0.0.5), then with core from 0.0.6. The in-game smoke test
  of `docs/plans/20261023-expansion-delay-layer.md#5-done-test` passed on
  2026-10-24 with PfP loaded (`just play`), all but step 8 (a save made
  with the English ED); left: step 8. A fresh clone needs `just mod-fetch
  expansion-delay <download>`.
- **Patch for Purists layer** (DEC-0477). Released for testers as 0.0.1
  (on core 0.0.5), then with core from 0.0.6; plan AR2 passed in game on
  2026-10-24 (`docs/plans/20261023-pfp-replacement-layer.md`). A new PfP
  version takes its briefs again: `docs/briefs/20261024-pfp-p1-brief.md`,
  `docs/briefs/20261024-pfp-p5-brief.md`,
  `docs/briefs/20261024-pfp-split-addendum.md`, and for its rewrites of
  voiced lines `docs/briefs/20261027-said-brief.md` (DEC-0538). Each layer
  lists where its plugin leaves its source in its `DEVIATIONS.md`, and a
  change to the mod's logic is a row of its `overrides.tsv`
  (tools/mods/overrides.py). `just build pfp` writes
  `tmp/pfp/Patch for Purists.refused.tsv`; `python3 -m tools.mods.strings
  list --layer pfp --counts` counts the strings. A fresh clone needs `just
  mod-fetch pfp <download>`.
- **Errata** (DEC-0431, DEC-0477, DEC-0534). Each layer's errata,
  `<English name> - correcciones extra (es)`, is built on its own chain:
  each record's rows are judged together on its last definition there,
  and the record yields whole where a mod changed part of the fix its
  own way (`errata-build` lists them); `errata-base` rejudges each
  record from the log. Each log row's `pfp` column says whether PfP
  makes the same fix, its own or none (TOOL-0556). Every zip ships its
  layer's errata.
  PfP 5.0.7's dialogue, NPC, creature and spell leads are all judged
  (`pfp-leads.tsv`, DEC-0552); Brerama Selas (female) and the corprus
  spell (disease immunity) are logged on the owner's ruling of
  2026-10-28, once TOOL-0476 took the sex bit, hair and an appended
  effect (DEC-0475(1)).
- **Voice pronunciations** (plan `docs/plans/impl/261029-0945-voice-pronunciations.md`):
  new takes respell invented names (TOOL-0558). C2, the queue of published
  clips to hear against the table (about 870 clips, most on the
  capital-only race rows), is deferred by the owner (2026-11-09).
- **Align cache timing** (plan `docs/plans/impl/261105-1316-align-skip.md`,
  TOOL-0594): PO19 and the real-tree PO18 wait for an idle machine; the
  cache stays only if a hit saves at least 6 s (Q3).
- **Character voices** (plan `docs/plans/impl/261109-1221-characters.md`,
  TOOL-0611): characters own the voices, and voice-ui's `#/characters`
  pages review one speaker's lines together. Left for the owner: the look
  in voice-ui (plan/261109-1221/PO7). Per-NPC voices need record changes and a
  plan of their own (plan/261109-1221/OOS1).
- **Nexus video** (owner). A tour of well-known places, each with one
  voiced line and its subtitle (`layers/core/nexus/reel.toml`,
  `just nexus-clip <shot>`, joined by `just nexus-reel`). Recorded: the
  boat opening with Jiub, the walk down to the Seyda Neen dock, Socucius
  Ergalla's greeting in the Census office, and the Balmora canal bank; Vivec, Ghostgate / Red Mountain and Mournhold /
  Solstheim are next.

## Conventions worth remembering

- A fix to a finding of a later full read takes the release audit's brief,
  `docs/briefs/20261023-release-audit-brief.md` (RUN-A416).
- A sweep keyed on an English word checks the speaker and the English of
  every hit (DEC-0055). Replacing "el X" inside "del
  X" needs a word-boundary aware pattern.
- `--force` on a batch apply is only for links the reviewer listed as
  accidental (DEC-0054, DEC-0067(1)); a topical link is never forced away.
- Twins: identical English and filters get identical Spanish; a single
  out-of-batch twin is swept to the faithful reading rather than matched.
- Two processes never write `layers/core/plugins/` at once: a review agent
  patches only `tmp/batches/*.verified.json`; sweeps and renames wait for
  the workflow.
- Subagents never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md
  or justfile, never `git add` or commit, and never run `just lint` or
  `just align` while the orchestrator might. They may edit this file.
