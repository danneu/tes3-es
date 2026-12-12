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
Release 0.0.9 (tag `v0.0.9`) is the current one. The owner uploads it
to Nexus Mods (https://www.nexusmods.com/morrowind/mods/60800), the core
zip as the main file and the mod zips as optional files. Every layer shares one version (TOOL-0532).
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

### Every layer's topics link by markup

Plan `docs/plans/impl/261210-2200-core-markup-links.md`: C1-C10, D8 in;
PO6's `post-flip-links` check stays as the only link-count guard until
linkmap's rule M (Codex finding #2) lands. The calque-id pass is in too:
calqued ids keep their names (D5) and show natural `.top` forms. Next: PO5
on the C11 build.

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
drafts are in (`layers/tamriel-data/`, `layers/tamriel-rebuilt/`,
`layers/tamriel-rebuilt-factions/`): each builds on real data, and
`just check tamriel-data` checks the set. `just build <layer>` writes
each refusal to `tmp/<layer>/<plugin>.refused.tsv`. A fresh clone needs,
for each layer, `just mod-fetch <layer> <download>`; TR's download serves
both tamriel-rebuilt and tamriel-rebuilt-factions. Each header's author
is over the header's 32 bytes, so each layer needs a `[mod] author` as
pfp's has. `cell-names` holds each cell name part to its chain's Spanish
(TOOL-0650); Mainland's 68 shared parts wait for
C15's cell batches (TOOL-0686). The TR set loads after PfP and before
Expansion Delay (TOOL-0655, TOOL-0658). Each of the TR set's clashes
with PfP and Expansion Delay has a `clash-keep` row in TD's or
Factions' keep file: the later English file wins, as in English
(plan/261126-1044/FU22). A new TR version is pinned
with `just mod-pin` (TOOL-0657). TD's developer names no player sees
are `unseen:` rows of its `names` table (TOOL-0661, TOOL-0663).
C14's brief is `docs/briefs/20261129-c14-names-brief.md`. TD's waves 3
and 4 left "coins:" notes not yet terms.
Brina Cross is "Cruce de Brina" (TD term `brina-cross.place`):
C15's cell row, the banner T_Imp_SetCyr_BannerTownBrina_01 and the
texts of T_News_AbMonitor_10, T_News_AbMonitor_13 and
T_Sc_GuideToAnvilPC must use it.
TD's new topics have their ids in `layers/tamriel-data/topics.tsv`;
two AddTopic ids no topic has ("Kingdom o the Reach", "local priests")
pass (TOOL-0781). Core's "nueve hoyos" and "grandes credos" links resolve once TD's
lines of those topics are translated. "pilgrimage" takes
"peregrinaje" in the mod layers (TOOL-0730). For TR: its line
6398485168604393 ("access your accounts"), still English, marks
`@tus cuentas#` with a `.top` row for TD's "tu cuenta" when translated.
Narsis's Arch-Mage Ysadora is "archimaga" in her keys, cell and TD's
headline; her lines follow. Almalexia's is a woman too: lines
108225223843320129 and 8333139441512538 take "la archimaga"; the
charter's "archimago" stays, it names the office. The notes named "WARNING!" are "¡AVISO!", so
the bodies of TR_i3-280_sc_WarningNote and TR_m4_UshuKurNote must say
"aviso". Later passes follow the people:
Nibbles (Wood Elves topic) "Mordisquitos", Rifskald Whalebane "Mataballenas". Wave 2's held names are in: the quest pass gives TR's journal
line 415931 "Gauntlet of Shieldbearing" the armor's "portaescudos", and
TD and TR prose take "Eldenroot" (TD term `elden-root.place`) and
"cacica" for a hetwoman (`hetman.title`). Wave 1's rulings bind later passes: an arena is "Coliseo" (term
`arena.place`), so TR's topic "Arena" and C15's cells "Narsis, Arena*"
too; C15's cell "Raathim Ancestral Tomb, Lichgate" says "Puerta de los
muertos", as the door, and The Fortuna's cells "el Fortuna"; the quest
pass titles journals TR_NecMQ_Destroyer and TR_NecMQ_Schemer "Anilla de
la Destructora" and "Anilla de la Intrigante".
The editor markers and pinned developer notes are `unseen:` rows
(TOOL-0672, TOOL-0698), and so are unused Activators. The owner
has not seen them hidden in game: the proof is the mesh files and
OpenMW's loader.
C16's changed records are applied (RUN-A438), its held lines since:
`strings list --reasons changed,format,stale` finds none in TD, Mainland
or Factions. TD's cells and regions are applied (RUN-A469).
Next: later passes follow the places: topics Brazen Maiden "Doncella Atrevida", Vyper
Blades "Cuchillas Vyper"; the Hackle-Lounge lines "el
Salón Palma-lo"; journal TR_m7_HH_Alvynu_7BC's support pillar "puntal".

C17's pilot is applied (RUN-A439;
`docs/briefs/20261201-c17-dialogue-pilot-brief.md`). The owner chose
40-item chunks: $4-5k for 63,208 lines, before journals, books and reruns. Quests
wait for topic ids (owner): applied (RUN-A440 to RUN-A442;
`docs/briefs/20261201-c17-topic-ids-brief.md`), 545 of 545 groups
ready. `business` is "negocio". A markup topic keeps its plain id
(DEC-0727). `strings plan` checks D8's units.
The full pass takes `docs/briefs/20261202-c17-dialogue-brief.md`.
Its waves are applied (RUN-A444, RUN-A446 to RUN-A465); dialogue
done. "the Elder Sister" and "the
Little Sister" are "Hermana Mayor" and "Hermana Menor" (TR
proper-nouns); w09 (Mar-Utu) follows it.
TR's player-sex-scan lists no unreviewed line.
C18, TD's dialogue and Factions' rest, is done (RUN-A466 to
RUN-A468; `docs/briefs/20261208-c18-dialogue-brief.md`). TD's female Khajiit Hello lines to an Argonian and a
Bosmer (44584692339260244771, 93083939946976291869) play each
other's vanilla clip (Hlo_KF101 and Hlo_KF102), so they read "bosmer"
and "argoniano"; plan D4 keeps a line on its clip's words, and no
`overrides.tsv` change moves an INFO's clip (owner).
"bebida" links once a "drink" line has Spanish. 1113887382136313904
and 3075012971680616575's "city above" is Old Ebonheart.
C20 to C24 are done (books, fields, Lua catalogs, the in-game warning
of TOOL-0775, the folders of TOOL-0776): mod-coverage and variety are 0
on every layer; C25 is open, its twins and spell
done. PO10's playtest
proves the warning in game; PO6 decides what the notes say of the
Firemoth remover.

## Open owner calls

Blocked or deferred work. Each item names its entry and who can unblock
it; do the work, then delete it (AGENTS.md says where a lasting ruling
goes).

Wording and register calls are the editor's;
destructive steps, rows of the two protected lists and reversals of an
earlier owner call go to the owner.

### Waiting on the owner (from 2026-10-15)

- **Lint batch asks** (owner): keep the English "Tongs" in TR
  368220815281515352 (its note)? Is Nerus Lalrav, the Karthwasten
  books' author, a man?
- **Expansion Delay's header names no page** (2026-11-12). Every other
  shipped plugin's description ends with the Nexus address. ED's takes
  230 of the header's 256 bytes, so the address fits only if it shrinks.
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


- **Tag questions** (DEC-0049; RUN-A439): 69 core and 6 pfp lines open
  "¿" at the sentence, not the tag; match `¿[^¿?¡!.]*?, (eh|no|...)\?`.
  About 23, "¿Ah, sí?" or "¿Ah, no?", need the owner. Core's spell-allow
  rows Hmph, hmph and Hmpf contradict DEC-0572.

- **Tamriel Rebuilt player-sex split** (owner approved, 2026-12-09).
  DEV-TD-1, DEV-TR-1 and DEV-TRF-1 and their `split` rows split every
  candidate of each layer's player-sex-scan; the run writes the twins
  with `docs/briefs/20261209-tr-player-sex-split-addendum.md`, one run
  per layer. Done on all three (RUN-A472, RUN-A475, RUN-A477).
  The 38 lines with all six filter slots taken (37 TR, 1 TD) are
  reworded neutrally (DEC-0827); their "none" verdicts wait for a
  build. Still open: 29 TR lines a `SameSex`
  filter gives to a female player only, whose Spanish is feminine
  already. Twenty voiced lines (9 TR "ciudadano" greetings, 11 TD Hello
  lines) play a core clip whose core twin has a Spanish `F` clip; their
  twins take core's twin text, but `Generator.own_split` puts the twin
  on the male path, so she hears the masculine clip (DEC-0415 fallback).

- **Copy gate misses extended journal entries**. `tools/mods/copies.py`
  groups journal entries by their whole English
  (`tools/checks/twin_drift.py#journal_groups`), so an entry that extends
  another's sentences is never compared with it: TR_m7_HO_TT_05 entries
  120 to 132 against 110 and 111.

- **A mod layer's batch gate gives no speaker-sex copy its sibling's
  topics** (TOOL-0829). `tools/mods/batch.py#marker_problems` asks
  `tools/links/phrase_forms.py#conditional_targets`, so a female twin
  passes on its male line's child `link` rows. It does not apply
  `phrase_forms.with_copies`, as core's apply and `phrase-forms` do, so a
  mod batch still refuses a sex copy's marker for a topic only its
  sibling's row declares. Fix: wrap the `declared` map in `with_copies`
  in `tools/mods/batch.py`, with a test.

- **TR's 9 lost topics** (`linkmap-learnable`; TR's ratchet and the
  TR and Factions baselines hold them). Four are no loss: "adventurers
  like you", "controversial", "herne" and "my home" are answered only by
  named NPCs who stand in another town than every line that teaches them
  (Bahrammu, Helnim, Firewatch, Port Telvannis), so the English never
  teaches them there either, and the batch's reach check refuses the
  marker (TOOL-0733). `learnable` counts such a line because its English
  side reads no NPC placement: a tool gap. "beetle shell" and "skyrender
  venom" wait on the animal products answers, whose older markers
  (`@cera de dreugh#` and others) the reach check refuses, so no batch can
  mark them yet. "horned beetle" needs a reword of the six beetle resin
  copies ("escarabajos azules, pardos, verdes y cornudos"), two of which
  carry a refused `@resina de shalk#`. "amber" and "leaving" the English
  teaches only by accident (Jorna Amber-Throat's name, the plain verb):
  owner call.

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
