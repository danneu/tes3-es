# PfP lines on the right Spanish clips

Status: the owner asked for the ideal fix on 2026-11-03 ("we always want
the ideal solution", "continue") after the Hlo_KF101 review.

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
- E3. 123 PfP lines on 94 paths play vanilla audio no vanilla line
  plays: Argonian werewolf-hunter barks, creature-attack cries for most
  races, "Good day.", "Does my ass look big?". Core never records those
  paths, so the layer plays English audio under Spanish text. Most are
  cries the fill marks no speech; about 30 are speech.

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

## Invariants

- I1. D1 never moves a line whose words differ from the master's, nor
  one moved to another voice (a speaker fix), nor a line the master
  lacks.
- I2. Every voiced line of a mod layer plays a Spanish clip of its own
  text or no Spanish clip at all; never one of other words.

## Proof obligations

- PO1. Generator tests for D1: a same-voice move that keeps the words
  stays on the master's path; a move with new words, or to another voice,
  keeps the mod's path; `esm-reverts` excuses the kept path under its
  entry and fails it without one.
- PO2. A PfP build in which both Khajiit lines play their own clip.

## Out of scope

- OOS1. Fixing crossed English audio in core. Core's Spanish clips are
  recorded from core's text, so core has no crossing to fix.

## Commit progress

- [x] C1. fix(pfp): keep a line the mod moves within one voice on its
  own clip (D1). The shared function, the generator and esm-reverts,
  DEV-PFP-14, a TOOLING entry with its DIGEST line, tests.
- [ ] C2. feat(voice): record the clips only a mod layer's lines play
  (D2). Layer clip storage, voice-fill and voice-ui for mod paths, the
  zip, the voice-text check, tests. Planned in detail before it starts.
