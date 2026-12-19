# Every layer's topics link by markup

## Problem

Plain matching links a core topic wherever its word appears in a line the
speaker says. That gives accidental links (228 core lines through
`accident` rows), self-echo highlights, ids qualified to dodge plain text
("fe verdadera", "deberes", "mi plan") and wording bent to make a link
(the Caldera Services line 26241148101455412669, DEC-0300). DEC-0720 moved
mod layers' topics to markup and kept core plain for cost (13,143 lines).
The owner wants control over every link and the best Spanish wording.

Premises (research 2026-12-10, reviewed twice by Codex and once by Opus
against references/openmw at openmw-0.51.0; scratch in the orchestrator's
job folder `core-mrk/`):

- OpenMW 0.51 loads `.top` and `.mrk` beside each content file; the first
  file to load a key wins. Markers parse in Topic, Greeting and Persuasion
  lines and journal bodies whether or not any `.mrk` is loaded; message
  boxes, Voice subtitles, books and quest names show them raw. A marker
  naming a topic the speaker does not offer shows as plain text. Every
  marker spelling goes through `topicStandardForm`; the id lookup is
  exact, then A to Z lowercase.
- A marked span links to its marker's topic and is skipped by plain
  matching; the whole marker label becomes the link. So a marker whose
  span and target equal what plain matching already finds changes nothing
  on screen while core is still plain; a marker that widens the span (D2)
  does change it.
- A core `.mrk` stops every plain mention of a core topic from linking or
  teaching in every layer, so core cannot move alone.
- The topic store keeps the first-loaded spelling of an id; core loads
  after the English masters, and `.mrk` lookup is case-sensitive.
- Saves store journal entry text and recorded conversation text: what a
  save already holds keeps its old text.
- A save restores a known topic only if its id still exists, and a
  recorded conversation line only if its topic and INFO still exist; both
  happen at load, before any Lua runs. 0.51 Lua can add a known topic but
  cannot list known topics or write conversation entries, so no script can
  migrate a renamed id.
- Core: 13,355 of 24,125 spoken lines link; of 28,121 `link` row pairs,
  27,595 are mechanical (788 need one of 70 `.top` forms), 420 already
  marked. Journals: 8,331 plain links are candidates for D6.
- Other layers' links to core topics: TR 18,430 lines, TD 1,360,
  Factions 70, pfp 210, masterindex 28, firemoth 3, entertainers 11,
  ebqartifact 1.

## Decision

Every topic of every layer links only by markup. Each layer's `.mrk` gives
each of its topics a keyword no text holds; a line or journal entry links
by `@form#`, and a form other than the id beyond A to Z case takes a `.top`
row. `plain_links` goes. Lines bent to make or dodge a plain link are
rewritten to the best Spanish, with the link placed by marker (owner,
2026-12-10: un-bending is in scope).

Markers whose span and target equal plain matching's land first, while
core still matches plainly, so every commit before the flip shows what
the game showed before. One flip commit then loads every `.mrk`, drops
plain matching and adds the markers that change a span (D2).

Owner decisions (2026-12-10: D1, D4, D5, D7 selected; D2, D3, D6 take the
recommendation unless the owner objects):

- D1. Scope: all layers in one release. Rejected: core only, which drops
  every layer's plain links to core topics.
- D2. A word that holds a topic id only as its start ("forasteros") is
  marked whole, with a `.top` row. Rejected: `@forastero#s`, which keeps
  the half-word highlight.
- D3. Mark every occurrence the English links. Rejected: first occurrence
  only, which loses parity.
- D4. Self-echo (a Topic answer naming its own topic, 6,174 lines) is not
  marked: it teaches nothing. Rejected: marking it for highlight parity.
- D5. Topic ids stay as shipped. A line bent around a qualified id ("fe
  verdadera") is un-bent by a marker on the plain word and a `.top` row
  (`fe` → `fe verdadera`). The owner chose renaming with a save migration
  if 0.51 Lua could do it; it cannot (premises), so the owner's fallback
  applies. Rejected: renaming without a migration, which erases old
  saves' known topics and conversation pages.
  Owner override (2026-12-15): the four ids held under D5 (necromancia,
  asistentes, Corky, Protección de Eleidon) were renamed anyway; D5 still
  governs any other shipped id.
- D6. Journals mark the occurrences that mirror the English. Rejected:
  marking the Spanish-only links.
- D7. Untranslated English mods lose plain links to the 440 topic ids
  English and Spanish share. Rejected: keeping those plain (two rules in
  one layer, as DEC-0720 rejected).
- D8 (owner, 2026-12-11, "B+"). The layer that owns a line's text marks
  each mention the English links, even of a child layer's topic; the
  child keeps the link row. Only demonstrated English links are marked,
  by the direct id where possible, an alias by its registry form. Where
  the child is not loaded the marker names no topic and shows plain
  (OpenMW 0.51). Rejected: copying the line into the child layer (a
  layer owns only records its pinned English holds), a whole-line
  override (it takes over the parent's prose), and leaving the mention
  plain (the child's link is lost).

## Invariants

- I1. After the flip, no text holds a `.mrk` keyword, and every live topic
  has a `.mrk` row under the store's spelling (English spelling for
  topics an English master defines); every link is a marker.
- I2. Markers appear only in spoken Topic, Greeting and Persuasion lines
  and journal bodies.
- I3. In every supported load order, every marker spelling used, direct
  ids included, resolves to its intended topic; identical repeated `.top`
  rows are allowed, conflicting resolutions are not. A marker the owning
  layer writes for a child layer's topic (D8) resolves to that topic or,
  in an order without it, to nothing, and never to another topic.
- I4. `linkmap` rule 5 and `learnable` report what they reported before
  the switch.
- I5. Every commit before the flip leaves every layer's displayed links
  unchanged and its checks green.

## Proof obligations

- PO1. An occurrence-level expectation, built in C2 from the frozen
  pre-C1 text and independent of the marker generator: for each line and
  journal entry, the Spanish spans that should link and their targets.
  Unambiguous occurrences resolve mechanically against the aligned
  English; the residue (Spanish-only dialogue links, repeated or prefix
  words, D6 journal occurrences) is judged by Opus and listed. The flip
  build's displayed links, per supported configuration, per eligible
  speaker and per available journal topic, equal that expectation. "Per
  eligible speaker" means per set of topics those speakers' windows can
  hold: a window's links depend only on that set
  (tools/links/displayed.py), so no NPC is enumerated.
- PO2. Every pre-flip marker commit changes no displayed link and no shown
  text: the oracle's displayed spans before and after are equal, and text
  with markers stripped is byte-identical.
- PO3. Rule 5 shows no new not-carried rows; `learnable` all ok, per layer.
- PO4. The marker-resolution gate (I3) over every supported load order.
- PO5. In-game smoke on 0.51: Caius's "órdenes", a "forasteros" line, a
  journal entry, a save from before the switch (known topics and
  conversation pages kept), the full TR + pfp order.
- PO6. Every un-bent line's intended spans and targets are recorded before
  the rewrite, and the rebuilt line matches them (oracle); the Caldera
  line teaches `encantar` with PfP loaded. The record is a frozen
  post-flip baseline: each line's displayed links (span text and target,
  `tools/links/displayed.py`) of every layer, written once under `tmp/`
  and keyed by the C7 commit. A check compares each line a C8 to C10
  batch rewrites with it: the links must be equal unless the batch's
  `links_new` or `unprotect` declares the change. As built, `post-flip-links`
  compared every line (until linkmap's rule M replaced it, TOOL-0833): a span's text may
  change (un-bending moves it), how often a line links each target may
  not unless its `link` or `drop` rows for that target changed.

## Non-goals, accepted risks, rejected ideas

- AR1. Journal entries and recorded conversation pages already in a save
  keep their old text and lose their core links. Release notes say so.
- AR2. Untranslated English mods and third-party Spanish text lose plain
  links to our topics (D7). Release notes say so.
- AR3. The vanilla Morrowind.exe would show raw markers; OpenMW is the
  supported engine (DEV-CORE-2).
- AR4. A player who updates core without updating TD, TR, Factions, pfp or
  the other mod zips loses those mods' links to core topics. The release
  notes and every layer's LEEME "ACTUALIZAR" section say to update all
  zips together.
- OOS1. OpenMW before 0.51.
- RI1. Core only (D1). RI2. Leaving core plain. RI3. Renaming ids with a
  Lua save migration (premises: 0.51 cannot).

## Gaps after C10 (Codex finding #2)

Holes in the guard left once `post-flip-links` went. The ones STATUS
tracked, and how each closed:

- G1, occurrence counts: rule M (TOOL-0833).
- G2, journal entries had no count or declaration guard: rule J
  (TOOL-0847, `tools/links/linkmap.py#check_journals`).
- G3, TD and Factions did not gate linkmap: both are live layers, and
  their ratchets hold every count at 0 (TOOL-0835).
- G4, a self-echo marker passed: it is `undeclared` (TOOL-0848).
- G7, `conditional_targets` keyed a row by INFO id alone: a row naming a
  dialogue declares that dialogue's line alone (TOOL-0849), and a child's
  row on a parent's journal entry is now used by rule J, not stale.

## Implementation discretion

- The un-bending batches find candidates from link notes, dodged ids,
  verb-phrase ids and an Opus judge-only sweep that includes lines that do
  not link (a successful dodge leaves no row).

## Commit progress

- [x] C1. feat(links): markup tooling for the root layer (core `.mrk`
  writer behind a switch that stays off, oracle displayed-span output,
  the unified phrase-forms rule, the marker-resolution gate, batch and
  ctx accept core markers); nothing loads a core `.mrk` yet.
- [x] C2. feat(links): freeze the pre-C1 snapshot and build the PO1
  expectation, with the Opus-judged residue listed.
- [x] C3. feat(core): display-neutral markers and `.top` rows for core
  dialogue from the expectation (PO2); span-changing markers wait for C7.
- [x] C4. feat(core): journal markers per D6 (PO2).
- [x] C5. feat(tamriel-data, tamriel-rebuilt, tamriel-rebuilt-factions):
  markers for core-topic links, journals included (PO2).
- [x] C6. feat(mods): markers in the `plain_links` layers (PO2).
- [x] C7. feat(links): the flip. Load every layer's `.mrk`, add the
  span-changing (D2) markers and those another topic's plain match
  overlaps, drop `plain_links` and the accident kind,
  rewrite docs/links.md, make `just build`'s install remove a plugin's
  own `.mrk` its build no longer writes, owner entries extend DEC-0388,
  DEC-0639, DEC-0720 and DEC-0727; PO1, PO3, PO4. Markers from C3 on take
  their form from the registry `link-forms.tsv` of the root layer (a
  trailing DEL per extra topic), and by C7 its rows stand in the
  phrase-forms tables as `form` plus one `*` per DEL. The first commit
  after C7, before C8 changes any line, writes PO6's frozen post-flip
  baseline and its check, then deletes the PO1 scaffolding:
  `expected.py`, its tests and its `links-expected` check,
  every layer's `links-verdicts.tsv` and the registry (that check holds
  each expected word in place, which un-bending moves). PO6's baseline
  and check outlive C10: they are the only guard on how often a line links
  each target, so they stay until linkmap holds marker counts itself (Codex
  finding #2, rule M), and go in the commit that lands that rule.
- [x] C8. fix(core): un-bend the noted lines and the dodged-id lines by
  marker and `.top` alias (PO6).
- [x] C9. fix(core): un-bend the verb-phrase id lines (PO6).
- [x] C10. fix(core, mods): Opus judge-only sweep, then rewrite the
  flagged lines (PO6).
- [x] C11. Release with notes (AR1, AR2, AR4) and LEEME updates; PO5.
