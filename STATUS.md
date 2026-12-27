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

## Current position (2026-12-19)

Every ROADMAP.md pass is closed, as is the engine UI track (DEC-0145,
DEC-0147). Every spoken line, Say clip and video line is voiced in
Spanish or skipped with a reason (`just voice-ui`).
Release 0.1.0 (tag `v0.1.0`) is the current one; the builds once
numbered 0.0.11 were never published (owner, 2026-12-17). It is on GitHub
and on Nexus Mods (https://www.nexusmods.com/morrowind/mods/60800), the
core zip as the main file and the mod zips as optional files; the
`tes3-es-completo` bundle is on GitHub only. Every layer shares one version (TOOL-0532).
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

The twins check reads speaker copies from the build for the mod and
its ancestors (TOOL-0895).

Precommit and release check publication text separately from mod builds
(TOOL-0616).
Quick checks defer integration checks on text edits and player-sex
reviews (TOOL-0867).
Ready rebuild steps get memory before lighter checks so child layers
can start sooner (TOOL-0582).
Compare runs with the same tool paths (TOOL-0870) and the same job
selection. For slow runs, compare elapsed time with the CPU time
in the loader log (TOOL-0871). The runner now avoids per-job receipt writes and expanding
cached paths for the race check (TOOL-0871, TOOL-0872). Check cache
edits and changes to ffprobe or the link oracle leave mod builds
current (TOOL-0873). Load-order replay edits leave the link and text
checks current (TOOL-0614).
Checkouts share snapshot slots. Cached root listings and external tools'
local inputs follow the active slot (TOOL-0752). Quick runs share the
unit suite across layers of one checkout and skip parsing trailing
record fingerprints when finding its inputs (TOOL-0875). The runner splits
the cache tests across workers (TOOL-0622). They reuse the latest pass
between edits, including file size and symlink changes.
Rebuild tests check the lock during existing runs and start cold with
both dumps missing. The cold run also starts the failure and recovery test.
The records-only test packs the missing plugin before checking that an
edit invalidates the cached voice checks.
Build entry tests start from mod inputs so the entry makes the first
build. They share alignment rebuilds and replacement failures within
each scenario. The alignment test checks that the build
itself reuses the entry a separate process just wrote. The module shadowing
test checks new names again after the build recovers. Mod fixtures keep
the strings from the same build.
Quick runs share file statuses and hashes of external tools' inputs
across cache lookups. They share validated filenames for unchanged
mod pins and compare traced inputs with scan digests. Stable generated
inputs keep their digests across runs (TOOL-0522).
The errata build and base check index only logged records and possible
twins. The build uses the same index for overlay order (TOOL-0645).
Forked checks share the loader trace until it loads English (TOOL-0405).
Cache lookups share tool searches by path and recheck them before
accepting hits. Executed checks look up only the tools they can use
(TOOL-0870).
Typography skips scans when the text lacks the required punctuation.
It checks both languages for placeholders and tags (TOOL-0464).
Glossary lint shares English dumps across term and name width checks.
It searches masters only for missing forms (TOOL-0651).
Mod readers scan record boundaries in the mapped file. Coverage checks
shared records by store key without copying them. Edits to overlay
coverage leave mod builds current (TOOL-0701).
Link checks share masters across dialogue, actor placement and
keyword lookup. The oracle skips speaker filters and reuses verified mods
for companion lookup (TOOL-0641). Keywords use the verified English mods and just the
dialogue headers of joined translations (TOOL-0809). Topic votes and line
owners share aligned dialogue within a scan (TOOL-0405). Build verification keys on
content across slots (TOOL-0679) and shares matching file checks
between records and plugins (TOOL-0578). Topic checks reuse
results while the shipped registries and other inputs match (TOOL-0874).
Core link edits leave the unit pass current (TOOL-0790). Parent runs
skip spoken link details used only for findings (TOOL-0836). Script
scans skip target searches on lines without commands (TOOL-0764).
Keyword matching walks the trie only at candidate starts (TOOL-0142).
Topic pairing looks up aliases only for unclaimed topics and indexes
English votes only when an aligned row can use them (TOOL-0877).
Link checks reuse possible Spanish links when keywords do not overlap.
They share plain English matches across games when changed topics cannot
affect them. They skip searches that cannot use an English exception and skip
speaker filters when indexing English cells or pairing Spanish journal topics
(TOOL-0877). Link checks drop echoes after resolving overlaps and before
testing speakers (TOOL-0821). They read each line's select filters once
and share the speaker fields for speech and reachability. They share
the NPC groups that pass each line's or response's record filters and
group unconditional responses by speaker. They test each distinct set of
response filters once and reject conflicting speaker ids before actor
lookup (TOOL-0788). Speaker filters and placement use the same case
fold as topic ids (TOOL-0640). Mod link checks release coordinates
while reading cells. Both orders share a scan for actor reference
indexes and merge all moves and all versions of those indexes
(TOOL-0831). Parent views share translation plugins and parse mod
records on demand (TOOL-0521). Link checks merge shared files once until load
orders split or end. Both games share text moves and twin owners. Only
possible moves need speaker records (TOOL-0869). Load-order replays
merge flat records in file order and
sort only the differences (TOOL-0734). They group reference numbers by
owner before scanning cells and skip placements that put a required
master too late (TOOL-0793). Packs reuse the converter's digest (TOOL-0588).
Twins checks select lines by speaker before comparing their text (TOOL-0456).
Lint stops searching master texts once it finds every missing form
(TOOL-0651). Clip ownership stops at an empty set of paths (TOOL-0567).
Learnability shares response filters with the English scan (TOOL-0831).
The source check reuses checked mod records (TOOL-0791). Coverage
reuses a verified generation for a non-draft layer (TOOL-0592). Children
can share their parents' alignment in a records rebuild (TOOL-0592).
The runner verifies each build record in the process that writes it
(TOOL-0582). A run rebuilding bundled records warns about stale external sets.
Use `just build-records tamriel-data` to refresh the Tamriel set
before retrying (TOOL-0798).

Every prose unit of `layers/core/tables/prose-plan.tsv` is done, books
and voiced lines both (DEC-0544; RUN-A421, RUN-A422, RUN-A424).

### Every layer's topics link by markup

Plan `docs/plans/impl/261210-2200-core-markup-links.md`: C1-C10, D8 in;
rule M holds link counts (TOOL-0833) and rule J journal markers
(TOOL-0847). Finding #2's gaps are closed (the plan's "Gaps after C10").
Rule J holds on every layer: the G2 run judged TR's and Factions' open
journal findings by sense (owner, 2026-12-14), and `linkmap` is at 0 on
TR and Factions. TR's first-mention-only names are marked (D3), and PO1's
verdicts are rows.
The sense batch re-judged the referent rows and the TR `slave` rows by
sense (DEC-0850), and core's journals now mark a generic slave. Its
follow-ups are in too: TR's "report" verb markers are stripped, the
Daedric, precedent and Tamriel Data bounty rows are judged by sense, and
a row that keeps en-accident only because no speaker can answer says so
(linkmap reach). Rule J also walks each mod layer's game with the
layers it loads after (TOOL-0869), so PfP's journal copies carry the TR
and Master Index markers G2 gave core, or a TR row says why not; a
`<layer>:<id>` row covers one copy (TOOL-0881). Spoken lines in
that game are walked too (TOOL-0884), and a `+<layer>:<id>` row holds
only in that game (TOOL-0885); a `drop` row so written hides a TR link
PfP's speakers turn off, and a line no actor can say there owes no link
(TOOL-0886). Neither TR nor Factions holds a `with-spoken` row.
The calque-id pass is in too:
calqued ids keep their names (D5) and show natural `.top` forms.
Next: PO5 on the C11 build.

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
first, with Tamriel_Data, then Morrowind Rebirth (`research/3/D1`).
Both are sized (`research/3/F16`, F17).
Their layer plan is sliced and in implementation
(`docs/plans/impl/261126-1044-tamriel-rebuilt-layers.md`, roadmap B2): a
mod layer now builds, packs and is checked on a mod layer (TOOL-0643,
TOOL-0644), its errata judged on its English chain (TOOL-0645), and each
use of a topic core splits by master goes where its `split-topics` row
says (TOOL-0646). A `bundle = false`
layer heads a set the bundle and core's checks leave out (TOOL-0647), and
a full release skips each draft and names it (TOOL-0648). The Tamriel_Data, Mainland and Factions
layers are in and live, no longer drafts (C25)
(`layers/tamriel-data/`, `layers/tamriel-rebuilt/`,
`layers/tamriel-rebuilt-factions/`): each builds on real data, and
`just check tamriel-data` checks the set. `just build <layer>` writes
each refusal to `tmp/<layer>/<plugin>.refused.tsv`. A fresh clone needs,
for each layer, `just mod-fetch <layer> <download>`; TR's download serves
both tamriel-rebuilt and tamriel-rebuilt-factions.
`cell-names` holds each cell name part to its chain's Spanish
(TOOL-0650). The TR set loads after PfP and before
Expansion Delay (TOOL-0655, TOOL-0658). Each of the TR set's clashes
with PfP and Expansion Delay has a `clash-keep` row in TD's or
Factions' keep file: the later English file wins, as in English
(plan/261126-1044/FU22). A new TR version is pinned
with `just mod-pin` (TOOL-0657). TD's developer names no player sees
are `unseen:` rows of its `names` table (TOOL-0661, TOOL-0663).
C14's brief is `docs/briefs/20261129-c14-names-brief.md`.
TD's new topics have their ids in `layers/tamriel-data/topics.tsv`;
two AddTopic ids no topic has ("Kingdom o the Reach", "local priests")
pass (TOOL-0781). "pilgrimage" takes
"peregrinaje" in the mod layers (TOOL-0730).
The editor markers and pinned developer notes are `unseen:` rows
(TOOL-0672, TOOL-0698), and so are unused Activators. The owner
has not seen them hidden in game: the proof is the mesh files and
OpenMW's loader.
`business` is "negocio". A markup topic keeps its plain id
(DEC-0727). `strings plan` checks D8's units.
"the Elder Sister" and "the
Little Sister" are "Hermana Mayor" and "Hermana Menor" (TR
proper-nouns).
C17 and C18, the TR set's dialogue, are done; a new TR version's
dialogue takes their briefs again
(`docs/briefs/20261201-c17-dialogue-pilot-brief.md`,
`docs/briefs/20261201-c17-topic-ids-brief.md`,
`docs/briefs/20261202-c17-dialogue-brief.md`,
`docs/briefs/20261208-c18-dialogue-brief.md`). Plan D4 keeps a line on
its clip's words, and no `overrides.tsv` change moves an INFO's clip
(owner).
C20 to C24 are done (books, fields, Lua catalogs, the in-game warning
of TOOL-0775, the folders of TOOL-0776): mod-coverage and variety are 0
on every layer. C25 is done (owner, 2026-12-12): the three layers are
live, and `just check tamriel-data` passes on them. PO6 (Firemoth
remover notes), PO10 and PO11 in game stay open as release
gates under the markup-links plan's C11 release. PO9 is fixed: core's
run writes the TR games beside each other, and a warm precommit takes
about 31 s, against 277 on master (the plan's PO9 result).

### Morrowind Rebirth

Started 2026-12-22 (plan/261113-1846, whose Status says what the Tamriel
tooling changed). `layers/rebirth/` is a draft for the main plugin alone.
The Birthsigns, Races and Tools add-ons have draft layers of their own,
every name in Spanish. So does Rebirth's copy of Siege at Firemoth, which
takes nearly all its Spanish from `firemoth` (TOOL-0904). The patch
plugin's layer, `rebirth-patch`, takes `pfp`'s Spanish and needs none for
the records the main plugin writes too (its `leaves_to`); every other
visible string of it has Spanish (RUN-A497 to RUN-A501). The Mercenaries
add-on's layer, `rebirth-mercenaries`, has all its Spanish too (RUN-A502 and
RUN-A503, on `docs/briefs/20261223-rebirth-mercenaries-brief.md`). `just game=rebirth play` plays them.
Every visible string of the main plugin has Spanish (RUN-A490 to RUN-A496):
cells, names, topic ids, quests, topic dialogue, books, then effects,
settings and script messages.
The names passes take `docs/briefs/20261222-rebirth-names-brief.md`,
topic ids and prose `docs/briefs/20261223-rebirth-prose-brief.md`, the
patch plugin `docs/briefs/20261223-rebirth-patch-brief.md`. A
fresh clone needs `just mod-fetch rebirth` with the plugin of the
download's `Data Files`: the whole download holds two files of that name.
Before the layer leaves draft:

- Look at it in the game; nothing here has been played.
- Two of Rebirth's book images hold English words (plan/261113-1846/FU1):
  `BookArt/treasuremap_377_253.dds`, a map of Sadrith Mora, and
  `BookArt/TIC/tic_swordparts1.dds`, the parts of a sword. Draw Spanish
  ones or leave them; `layers/rebirth/dist/LEEME.txt` and the page draft
  say they are in English.
- Move the parts of `layers/core/nexus/rebirth-draft.bbcode` (the page's
  Rebirth and compatibility sections, core's two LEEME notes) to the places
  they name, add the README's table row, and delete the draft.
- The patch's bk_redorancookingsecrets holds the book twice, and so does ours.
- The patch plays Vo\Misc\BILL_assantus.mp3 (Script assantusScript), which
  has no Spanish clip.
- `rebirth-mercenaries`: that replay finds its lines at the head of
  'Greeting 5' before or after Rebirth's, as the English file's place goes;
  judge whether any speaker can say both.
- Sign names need `proper-nouns` rows for Ramine and Angus and a
  `case-exceptions` row for "Sevisa Thindo: Prestamista", if
  `sentence_case.py` ever runs on the layer.

Open:

- danmw-inspect (another repository) refuses a topic type of four bytes
  that OpenMW skips; TOOL-0898 mends a copy until it is fixed and
  `flake.nix` pins the fix.
- When the layer leaves draft, its speakers judge 11 core link rows no
  vanilla actor can say (TOOL-0899): prune or keep each then.
- Slips of core the patch's runs met, none changed: "¡Muere nigromante!"
  lacks its comma (nigromancia 28261116062223115087); "nueva cara Nórdica"
  has a capital (Greeting 1 875715130223979614, 30651148481191013316);
  26351180222618218171 (Mantle of Woe) drops "Tymvaul"; 53667529148037731
  says "Empeño de Falvilo", and pfp's copy "Empeño de Falvillo", for the
  ship whose cell is "Conato de Falvillo"; Movis Darys's button "Si no te
  unes te proporcionaré una honorable muerte." (275917676943623769, and the
  patch's copy 36311042238306881) reads stiffly and lacks a comma.
- `tools/links/linkmap.py#EnglishLinks.owed` finds spoken lines only, so
  the exception of TOOL-0832 never reaches a journal entry.

## Open owner calls

Blocked or deferred work. Each item names its entry and who can unblock
it; do the work, then delete it (AGENTS.md says where a lasting ruling
goes).

Wording and register calls are the editor's;
destructive steps, rows of the two protected lists and reversals of an
earlier owner call go to the owner.

### Waiting on the owner (from 2026-10-15)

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
- **Gate the name mentions** (orchestrator; TOOL-0843). They report
  without failing; `docs/checks.md#lint` says what gating takes. Left:
  a review of the lenient passes.
- **Preferred locale** (owner; not a call). No release file sets
  `preferred locales` (OpenMW reads no data-directory `settings.cfg`), so
  a player picks "español" under Language (LEEME.txt). Raise it if
  obscure.
- **Lines to voice again** (owner). Their clips no longer said the text
  and were dropped (DEC-0399): the House Cousin greetings, Tribunal
  Hello 1641213955310482285 (clip tHlo_IF034), 226041041265723271
  (tHlo_IM038), 29689312641009010913 (tHlo_DM148) and
  3226012030751624658 (tHlo_DF120), each with its F twin's own clip,
  now "Primo/Prima de la Casa Redoran" (DEC-0219).
- **"¡Lord, Madre y Mago!"** (owner). DEC-0342 keeps the ALMSIVI oath
  "Lord, Mother and Wizard" as "Lord, Madre y Mago", a proper-nouns row,
  while the epithet "Mother, Lord, and Wizard" is now "la Madre, el
  Señor y el Mago" (owner, 2026-12-26). Say whether the oath follows:
  core and pfp Books "BookSkill_Medium Armor2" and bk_poisonsong2, core
  DialogueInfo 245311060310745346 and tamriel-data Book
  T_Bk_GospelOfSaintFelmsTR.

- **Commodore Rone: "comodoro" or "comodora"?** (owner). TR lines
  25468224262755915965, 734513746971529485, 138549977198613969 and
  19730141051989726006 say "la comodora Rone"; 1200468961314725130 and a
  button say "la comodoro". The `named-sex` check takes "la comodoro
  Rone" only with keep rows.
- **"Duchess' Guard Silver Cuirass"** (owner; tamriel-data names). It
  reads "Coraza de plata de duquesa", without the guard. The full
  "Coraza de plata de guardia de la duquesa" is over the weapon and
  armor budget (DEC-0025). Its row's note still says core's twin drops
  the guard, which core no longer does.
- **TR_m3_AimrahIC6_Sermon28Revised** (owner; in variety-keep). The full
  read found "Pajas doradas se pegaron rápidamente por la mítica
  epidermis" for "Golden straws were quickly stuck through the mythic
  epidermal": they were stuck through it, not glued on.

### Open for the orchestrator

- **0.0.9 blocks the main quest** (owner, 2026-11-13; DEC-0639,
  TOOL-0640). Its topic id "Órdenes" never linked from "órdenes", so
  Caius never offers his orders. Fixed in the tree: the id is "órdenes",
  the ship topic is "Columbrete-Élfico", and two Bloodmoon lines carry
  `@Órdenes#`. The owner saw Caius offer it on a new game; 0.0.10 carries
  the fix. Not checked: what a 0.0.9 save that already learned
  "Órdenes" does with the new id.

- **Engine comparison check** (2026-11-13; plan/261113-1855, TOOL-0641).
  `link-oracle` runs in every layer's check set, with no difference.
  Left: showing its Linux build, and FU1, a scripted OpenMW run that asserts
  Caius offers "órdenes".

- **Ids still keyed by `str.lower`** (2026-11-13; TOOL-0640, TOOL-0642). Keep
  files, the mod store and `tools/tree/align.py`'s info signatures now
  key by `tools/tree/fold.py#engine_fold`, and so do `twin_drift`,
  `audience`, `typography`, `tools/mods/batch.py` and
  `tools/mods/overrides.py`. Kept on purpose: `script_compile`'s `Look`
  folds wider to report two records that differ only in case, and
  `voice_text` keys clip paths as the voice tools do. Left: many other
  modules still lower ids in maps of their own (`rg -c '\.lower\(\)'
  tools` lists them). Each lowers both sides of its own lookup, so it errs
  only where two spellings differ in an accented capital. The owner
  chose a check over a full sweep: `id-case` fails on two record ids
  that differ so, in any layer. Not covered: an id mentioned in the
  other case in a table row or script; no layer file holds one
  (2026-11-13). The errata builder and its two checks, the `said` table
  (`tools/tree/said.py`) and the mod generator key by the engine's
  fold; `tools/links/topics.py` lowers only to sort. Left: the
  check-only modules, and cell names and object ids, which no layer
  translates.

- **Saves from 0.0.7** (owner, 2026-11-13; research/2 D2, F15). Saves
  from 0.0.7 or earlier break under the next release (doors, HUD). No
  note, as nobody uses the mod yet; reopen if a player reports one.

- **Official GOTY plugins** (owner, 2026-11-12; plan
  `docs/plans/impl/261112-1236-official-plugins.md`). All eight are
  verified and ship inside core's zip since 0.0.8, switched off: the
  game's `Morrowind.ini` enables only the three masters (owner,
  2026-11-13). The plan's Status and C4 to C11 hold the results.
  Optional, not done: the full Firemoth trip and the EBQ_Artifact fight
  played by hand. A fresh clone needs, for each
  layer, `python3 -m tools.mods.source fetch --layer <layer>
  "$MW_DATA/<plugin>"`.
- **Launcher-first install** (owner, 2026-11-13; TOOL-0638). Since
  0.0.9 core's LEEME, the mod notes and the Nexus description lead with
  the OpenMW launcher; the paste block is the manual route, and the
  bundle's. Core gains `pegar-textos-y-fuente.cfg`. The launcher sorts
  the official plugins' Spanish files above PfP's, which loses 7
  records, 4 lines and 2 topics' order (a `tools/mods/merge.py#Merge`
  replay); the notes say to drag them down. Won't fix unless a player
  reports it: the fix, a third plugin per official plugin (deleted plan
  `261113-1144-official-plugins-on`, D4), adds warned files to every
  launcher list. Also left: with Firemoth and PfP, the chargen
  captain's "Soy %name" (`greeting 1`) comes before "¿Dónde están tus
  papeles?"; the papers lines still come first, so only a player
  without the papers hears it. The launcher pictures are in
  `screenshots/` and on the Nexus page; `screenshots/annotate.py`
  redraws the labelled ones.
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
  PfP 5.0.7's leads are all judged (`pfp-leads.tsv`, DEC-0552).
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
- Twins: identical English and filters get identical Spanish; a single
  out-of-batch twin is swept to the faithful reading rather than matched.
- Two processes never write `layers/core/plugins/` at once: a review agent
  patches only `tmp/batches/*.verified.json`; sweeps and renames wait for
  the workflow.
- Subagents never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md
  or justfile, never `git add` or commit, and never run `just lint` or
  `just align` while the orchestrator might. They may edit this file.
