# PfP lines on the right Spanish clips

Status: the owner asked for the ideal fix on 2026-11-03 ("we always want
the ideal solution", "continue") after the Hlo_KF101 review. D3 to D6
were revised the same day after an independent review of the first
draft (its D7 and generator change are RI5 and RI6).

## Problem

Patch for Purists changes the sound path of 140 vanilla lines
(`tmp/pfp/Patch for Purists-8593e1446e2e.json` against the masters):

- E1. About 110 move to another clip and take that clip's words (the
  crime-greeting swaps). Plan D4 of
  `docs/plans/20261023-pfp-replacement-layer.md` already gives them the
  clip's Spanish.
- E2. Some move to another clip of the same voice and keep their words,
  because vanilla's English audio is crossed: the Khajiit female
  "The Argonian speaks?" (11651279332970911884, PCRace 1) and "The Bosmer
  speaks?" (23053232212787924572, PCRace 10) swap Hlo_KF101 and
  Hlo_KF102. Our Spanish clips are not crossed: each records its own core
  line's words at that line's path. So under the layer the Argonian line
  plays and reads "bosmer", and the Wood Elf line "argoniano".
- E3. About 126 built PfP lines play about 97 paths no core line plays
  (dialogue, script `Say` or twin path): Argonian werewolf-hunter barks,
  creature-attack cries for most races, "Good day.", "Does my ass look
  big?". Core has no clip on any of them, so the layer plays English
  audio under Spanish text. Most are cries; about 22 are speech, some in
  banks core has no voice for yet (n/f, r/f, r/m, w/f, w/m, v). The
  counts are the review's, from `tmp/pfp/Patch for Purists.json`; C2's
  report gives the computed ones.

## Decisions

- D1. A line plays the Spanish clip recorded for its own words. When the
  mod moves a vanilla line onto another recording of the same voice (the
  same folder and file stem, the number aside) and keeps its words (the
  same words as the master's, `tools/mods/store.py#words`), the line
  keeps the master's path. One function decides it, shared by the
  generator and `esm-reverts`, which counts it as a DEVIATIONS excuse.
- D2. A path only mod lines play gets its own Spanish clip, owned by the
  mod layer: recorded by the voice tools in the bank its path names,
  stored under the layer, shipped in the layer's zip, and held to its
  lines' text by the layer's voice-text check.
- D3. A mod layer owns a sound path when one of its built lines plays it
  (a dialogue line, a script `Say`, or a twin's own path) and no
  ancestor's line does. Ownership is computed from the lines, never
  listed by hand. Core keeps its rule and its catalog: it lists every
  English recording, which its engine-played clips (`Misc/CharGen QA`,
  named by no line) and its no-text marks rely on.
- D4. One reader gives the lines a layer ships, dialogue and `Say`
  alike: a translation layer's plugins, or a mod layer's built records
  (`just build <layer>` writes them). The catalog, voice-text,
  `tools/voice/clips.py` and voice-stale read lines only through it. A
  mod layer's built records older than their inputs are refused with
  "run `just build <layer>`". A mod layer's catalog lists only the
  paths it owns, with its built lines' English and Spanish.
- D5. A mod layer speaks with its ancestors' voices. `voices` and
  `voice-pronunciations` are read along the layer chain, the nearest
  layer that defines an entry winning; only core clones or changes a
  voice, so a bank core lacks is cloned once, for every layer. So a Khajiit in a PfP line sounds like the same Khajiit in core.
  `voice-provenance` and `voice-tones` stay the layer's own: they are
  keyed by path, and a mod layer's paths are its own (D3).
- D6. A mod layer's clips ship wherever its plugin does: its zip, the
  `tes3-es-completo` bundle and `just play`'s profile get its `audio`
  part as loose files. The generator does not see them: a mod-owned
  clip is recorded from the built text, so the built text never follows
  the clip (RI6), and the layer's voice-text holds the clip to it. One
  exception: the build puts a mod twin on its twin path when the layer's
  own audio holds that clip, as it does for core's; that moves the path
  only, never the text, so no cycle forms.

- D8. One voice UI and one fill serve every layer. `just voice-ui`
  lists each layer's catalog together (core's as now, a mod layer's
  owned paths), every entry carrying its layer; a bank holds all its
  layers' lines, shown with a layer badge and a layer filter. A line's
  own state (its clip, mark, candidates, provenance, direction, cached
  audio) is read and written through the store of the layer that owns
  its path; a bank's state (its voice and tags, the tag and direction
  history of its clips in use) spans every layer, so a PfP take is made
  with core's history in view. A mod layer whose build is stale lists
  its lines read-only with the rebuild command; the other layers work.
  `just voice-fill <bank>` fills every layer's lines of the bank;
  `--layer` narrows it. The README bar stays core's.
- D9. The unified catalog lists each path once, under its owning layer.
  Core's catalog lists every English recording, so a mod layer's owned
  entry replaces core's entry for that key in place (core's order and
  group kept; a mod twin entry after its male). Two layers owning one
  key (sibling mod layers, which subtract only their ancestors) are
  refused, naming both. Core's existing marks on mod-owned paths (46 for
  PfP, the no-text marks of RI5) stay in core's file but are never shown
  or rewritten.
- D10. The server holds one bundle per layer (store, audio root, tones,
  pronunciations, audio cache, catalog cache, voiced lines, stale
  message) and resolves each entry's bundle by the entry's layer; a
  line's action uses only that bundle, a bank's action (voice, tags,
  samples, clone) only core's. Read views (review queue, history, bank
  header) read the layers' provenance and directions merged by path,
  which D9 makes safe. URLs and front-end keys stay path-only. A stale
  mod layer lists its cached catalog read-only (a write is refused with
  the rebuild command); with no cache its lines are left out and core's
  entries for its keys show instead.

## Invariants

- I1. D1 never moves a line whose words differ from the master's, nor
  one moved to another voice (a speaker fix), nor a line the master
  lacks.
- I2. Every voiced line of a mod layer plays a Spanish clip of its own
  text or no Spanish clip at all; never one of other words.
- I3. A mod layer's `audio` and voice provenance hold only paths it
  owns (D3); its voice-text fails otherwise. Since a later `data=`
  folder wins in OpenMW, this is what keeps a mod's clip from shadowing
  core's, and the bundle's staging refuses a file both would write.
- I4. No voice tool or check reads a mod layer's built records older
  than their inputs (D4).
- I5. The unified catalog lists each path once, under its owning layer
  (D9), and the voice UI and fill never write another layer's parts for
  it. Core's files may hold marks on a mod-owned path from before (D9);
  nothing reads or writes them.

## Proof obligations

- PO1. Generator tests for D1: a same-voice move that keeps the words
  stays on the master's path; a move with new words, or to another voice,
  keeps the mod's path; `esm-reverts` excuses the kept path under its
  entry and fails it without one.
- PO2. A PfP build in which both Khajiit lines play their own clip.
- PO3. Ownership tests on a fixture mod layer: a path a core line plays
  is core's; a path only a mod line plays is the mod's, by dialogue,
  `Say` or twin path; the reader refuses stale built records.
- PO4. voice-text on a fixture mod layer fails a clip whose recorded
  text differs from a line that plays it (dialogue or `Say`), fails a
  clip on a core-owned path, and passes a no-speech mark.
- PO5. On a fixture mod layer, voice-fill fills only owned paths with
  the ancestor's bank voice, and voice-ui lists them.
- PO6. The pfp zip, the bundle and the play profile contain the layer's
  clips, and the bundle refuses a path core and the mod both ship (a
  staging test).
- PO8. On a fixture with a core and a mod layer: one bank lists both
  layers' lines with their layer; promoting, marking and directing a mod
  line writes only the mod layer's parts, a core line only core's; the
  bank's tag history, direction combos and ratios count both layers'
  clips; a core mark on a mod-owned key is neither shown nor rewritten
  by a bank-wide no-speech; two mod layers owning one key are refused;
  a stale mod build lists its cached lines read-only (a write is
  refused) or, with no cache, none; search returns each hit's layer;
  fill covers both layers and `--layer` narrows it.
- PO7. Core is unchanged by C2 and C3 (C6 to C9 change what the UI
  lists, by D9): core's voice-text, voice-ui list
  and zip give the same output before and after.

## Out of scope

- OOS1. Fixing crossed English audio in core. Core's Spanish clips are
  recorded from core's text, so core has no crossing to fix.
- OOS2. Cloning voices for the banks core has not cloned. That is the
  owner's call and costs voice slots; C5 records only banks with a
  voice, and the rest keep the English until those banks are cloned.

## Commit progress

- [x] C1. fix(pfp): keep a line the mod moves within one voice on its
  own clip (D1). The shared function, the generator and esm-reverts,
  DEV-PFP-14, a TOOLING entry with its DIGEST line, tests.
- [x] C2. feat(voice): check the clips a mod layer owns (D3, D4, I3,
  I4). The lines reader, mod-layer ownership, voice-text (with `Say`
  lines) on it and in `mod_commands`, PO3, PO4, PO7. A TOOLING entry and
  its DIGEST line.
- [x] C3. feat(voice): voice a mod layer with its ancestors' voices
  (D5). Chain-read `voices` and `voice-pronunciations`, the mod
  catalog, voice-fill, voice-ui and voice-progress on a mod layer, the
  build's twin rule of D6 (a promoted mod twin clip moves the twin; the
  voice UI cannot write built records), PO5.
- [x] C4. feat(release): ship a mod layer's clips (D6). Zip, bundle with
  its collision refusal, play profile, PO6.
- [x] C6. fix(voice): deleting a mod twin's clip leaves the twin to the
  build. `tools/voice/clips.py#drop` skips a twin it may not write and
  says the rebuild moves it back, instead of raising after the file and
  provenance are gone; a test.
- [x] C7. refactor(voice): one bundle per layer in the voice server
  (D10) with a single layer, no change in behavior; the existing tests
  pass.
- [x] C8. feat(voice): one voice UI for every layer (D8, D9, D10, I5).
  The merged catalog, the layer badge and filter, bank views across
  layers, read-only stale layers, the PO8 cases of the UI. Replaces
  `just voice-ui <layer>`.
- [x] C9. feat(voice): fill every layer's lines of a bank (D8);
  `--layer` narrows it, `clone --layer` is refused; the PO8 cases of
  fill.
- [ ] C5. feat(voice): record the PfP-only lines. `just voice-fill
  <bank> --layer pfp` for each bank with a voice (cries marked no
  speech), the owner's review in voice-ui, the clips committed.

## Rejected ideas

- RI1. Record the PfP-only paths in core. Core's text for them would
  come from PfP, so core's tools and checks would need PfP's build,
  which needs core's: a cycle. The tes3-es zip would also ship clips no
  core line plays.
- RI2. A hand-kept list of the paths a mod owns. It goes stale with each
  mod version; the lines already say it (D3).
- RI3. A separate voicing tool for mods. The only difference is where
  the lines come from (D4); everything after that is the same.
- RI4. Read the mod's Spanish from its string store instead of the built
  records. The build decides each line's final text and path (D1, D4 of
  the PfP plan, splits); a second reading of the store would drift from
  what ships.
- RI5. One ownership rule for every layer, with core's catalog
  delisting recordings no core line plays. It would delist core's ten
  `Misc/CharGen QA` clips, which the engine plays with no line naming
  them, fail them under I3, and turn about 430 no-text marks into
  "missing" in voice-progress.
- RI6. Let the generator see the mod's own clips, so PfP's rule that a
  voiced line says its clip covers them. That rule takes the parent's
  text (`tools/mods/generate.py#Texts.spanish`, `Maps.clip_owners`):
  every PfP-only line would lose its own Spanish and fail with
  `VOICE_OWNERS`, and the text would follow a clip recorded from that
  same text, a cycle.
- RI7. Keep one voice UI per layer and have a mod layer also read
  core's provenance for the bank's tag history. It fixes the missing
  history, but the owner's review stays split across UIs and queues, one
  more per mod layer (owner's choice, 2026-11-03).
- RI8. A composite store that routes by path. It would not cover the
  audio roots, tones, pronunciations, voiced lines or caches, which a
  line's actions also use (D10).
- RI9. One server per layer, merged in the front end. The review queue
  and search would be computed twice and merged by hand.

## Implementation notes

- C2: the build writes a twin before its male line, with the male's
  `prev_id`, so a mod layer's lines are read as the engine merges them
  (`tools/checks/load_order.py#live_dialogue`), not in file order. This
  also puts a core line on the same clip beside the mod's.
- C2: a mod layer's voice-text reads provenance along its chain, so a
  line on core's clip (a twin path, a clip the build follows) is held to
  it; on a path the layer owns only its own entries count. Shared-clip
  and twin groups count only on owned paths: on core's paths the build
  makes a line take the clip's text once the clip exists.
- C2: the `Say` rule applies to every layer; core's result is unchanged
  (0 problems before and after).
- C2: the freshness test skips the voice parts no build reads
  (`tools/voice/lines.py#VOICE_PARTS`), so promoting a clip leaves the
  build current; it counts the ancestors' audio, files and folders,
  since core's clips decide which lines take core's text.
- C2: a second review proposed reading the built records with an index
  by id instead of the engine merge (about 10 s on PfP). Rejected: the
  build gives a twin its male line's anchor as `prev_id`
  (44421990189006511F follows 896560421721311145, not its male line), so
  pairing by `prev_id` misses the twin; the merge is what pairs them.
- C3: voice-progress refuses a mod layer rather than drawing one: the
  README's bar is core's, and a mod layer has no README of its own.
- C3: the build's twin rule reads the layer's own twin clips, so the
  freshness test counts those files (a twin clip moves a twin); the
  layer's folders and other clips stay out, so a promote does not make
  the build stale.
- C7: `skip_group` and `auto_mark` are bank-wide, but each mark they write
  is a line's own, so each write goes to the line's bundle. A sample's
  English durations use core's audio cache, since a sample is the bank's.
  The merged read views take every bundle's entries; C8 still has to hide
  core's marks on mod-owned keys (I5). `test_only_core_clones_or_changes_a_voice`
  passes because `State.core` is the started bundle; C8 must make it core's.
- C8: a mod layer's staleness is read once, when the catalog loads, not on
  each write (owner's choice, 2026-11-03): a core promote makes a mod build
  stale by `tools/voice/lines.py#fresh`, yet it never changes a line on a
  mod-owned path; a write that reads built records still refuses a stale
  build. The Refresh rebuild forces only core's catalog; a mod layer's
  cache is rechecked, since forcing costs 20-25 s a layer.
- C8: voice-fill keeps its one-layer listing through `State(only=...)`
  until C9 makes fill span the bank.
- C9: a mod layer that cannot be read (a stale build, an unfetched
  source) and has no catalog cache stops voice-ui and voice-fill until it
  is rebuilt (owner's choice, 2026-11-03). Listing core's entries for its
  keys, as D10 said, would let a fill or bank-wide no-speech write core
  marks on the mod's paths, which I5 forbids. With a cache the layer is
  still listed read-only.
- C9: `--layer` narrows fill in `tools/voice/baseline.py#bank_entries`;
  C8's `State(only=...)` is gone, so the server always holds the merged
  catalog.
