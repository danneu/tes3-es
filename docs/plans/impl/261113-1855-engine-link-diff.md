# Check the link model against the engine's own matcher

Status: draft 3 (2026-11-13), revised after two reviews. Follows TOOL-0640 (commit
ad885172). New files are named without their root folder, so the doc
checks do not read them as live paths.

## Problem, outcome, evidence

Every link check (`linkmap`, `linkmap-learnable`, `phrase-forms`, the
batch link guard) asks `tools/tree/protect.py` what the game links. That
module is a hand-written copy of OpenMW's matcher. Its tests share its
assumptions, so they cannot catch a wrong one.

Evidence: release 0.0.9 shipped the topic id "Órdenes" while Caius's
greeting said "órdenes". The copy folded "Ó"; the engine does not.
`linkmap` passed, the game never offered the topic and the main quest
stopped. With the copy corrected, the same tree failed 174 declared
links (commit ad885172).

Outcome: a check runs the engine's real matcher over every spoken line
and fails on any line where it and `tools/tree/protect.py#hyperlinks`
disagree. A wrong assumption in the copy then fails a release, whether or
not anyone has thought of it.

Read on 2026-11-13 at references/openmw f4bec41:

- `apps/openmw/mwdialogue/keywordsearch.cpp` includes only the standard
  library, `components/misc/strings/lower.hpp`,
  `components/misc/strings/algorithm.hpp` and
  `components/translation/translation.hpp`.
- `Translation::Storage` has `addPhraseForm`, "manual population for
  testing", so a harness can load phrase forms without the file reader.
  Its header pulls in `components/files/collections.hpp` and
  `components/toutf8/toutf8.hpp`.
- `clang` 21 is on the path of the dev shell.
- A probe driver linked against the unmodified `keywordsearch.cpp` and
  `translation.cpp` and ran: "órdenes" links the id "órdenes", "Órdenes"
  does not, and a seeded Voice id "Alarm" matches inside "alarma". The
  link needs the file loader's symbols, which nothing calls.

## Decisions

- D1. The oracle is the engine's source, compiled unmodified from
  `references/openmw/`. It reproduces the path that decides what a line
  teaches, `dialoguemanagerimp.cpp#DialogueManager::parseTopicIdsFromText`.
  A small C++ driver of ours seeds `KeywordSearch` as
  `DialogueManager::getKeywordSearch` does: every Dialogue record id of
  the load order, whatever its type, each through `topicKeyword`. It
  adds the phrase forms, runs `parseHyperText` on each text and prints
  each match. Nothing of the matcher is rewritten.
- D6. The seed follows the engine's store, read from the plugins'
  records with none of the copy's helpers: a deleted record erases its
  id, a later plugin may add it again
  (`apps/openmw/mwworld/esmstore.cpp`, `apps/openmw/mwworld/store.cpp`).
  The copy's side is built as its consumers build it
  (`tools/links/topic_graph.py#Side`), so its seeding is under test too.
- D2. Python feeds the driver and compares what the engine would act
  on. An engine match counts only when its id is a live record of type
  Topic, since `DialogueManager::addTopicsFromText` keeps no other. A
  match on another id still shows when it takes a span from a topic:
  the topic is then missing on the engine's side. The compare key is
  (begin, end, topic id as the engine folds it, explicit or not).
- D3. The driver speaks UTF-8 bytes, as the engine holds text after it
  decodes a plugin. Python converts character offsets to byte offsets at
  the boundary.
- D4. The check is `link-oracle`, an ordinary member of the check set
  (`tools/checks/runner.py#commands_for`): it reruns when its inputs
  change and is replayed otherwise. It fails when the reference tree is
  missing: a skipped oracle is how a wrong model ships.
- D7. A difference that shows the copy wrong is fixed in the copy, with
  a test, in the commit that adds the check. A record that links
  differently under the corrected copy goes to the owner. One candidate
  is known: the engine picks the longest overlapping match by bytes
  (`keywordsearch.cpp`), `tools/tree/protect.py#resolve_overlaps` by
  characters.
- D5. The check covers every spoken line of every layer's built text,
  with the Dialogue record ids and phrase forms of that layer's load
  order.

## Invariants

- I1. No file under `references/openmw/` is edited or copied into the
  repository. The driver includes the engine's files by path.
- I2. The check compares matches only. Which links are right for a line
  stays with `linkmap` and `links.tsv`.

## Proof obligations

- PO1. The driver links against the unmodified `keywordsearch.cpp` and
  `translation.cpp` on macOS and Linux. The loader symbols nothing
  calls are satisfied without copying engine code.
- PO2. Planted faults, on fixture texts in the driver's test: restore
  `str.lower` in the copy and see a difference on an accented capital;
  break overlap resolution and see one; drop a separator from the
  copy's list and see one.
- PO3. On the tree at ad885172 or later the check reports no difference.
  Any difference found is a finding to judge, not a row to excuse.
- PO4. Time the check on core, build step included. It runs at every
  precommit whose inputs changed, so it must stay cheap.
- PO5. Read how the engine's Dialogue store iterates
  (`DialogueManager::getKeywordSearch` loops over it unfiltered) and
  seed the driver with exactly that set. If the copy's Topic-only
  seeding then differs on a real line, that is a finding (PO3).
- PO6. The check reports how many lines it compared and fails at zero.
  A unit test hands the comparison an oracle answer that differs from
  the copy's and expects a failure.

## Out of scope

- OOS1. Who answers a topic and which topics an actor knows
  (`dialoguemanagerimp.cpp`, the dialogue window). The copy models part
  of this in `tools/links/linkmap.py`; an oracle for it needs the game's
  stores loaded. A scripted run in OpenMW covers it better (FU1).
- OOS2. The vanilla engine. Its matcher is not ours to compile.
- OOS4. The matchers that draw links. The dialogue window seeds its own
  with the topics in the actor's list (`mwgui/dialogue.cpp`), and the
  journal with the topics the player has entries for
  (`mwgui/journalviewmodel.cpp`). Both depend on game state, as OOS1
  does. Journal text is therefore not compared.
- OOS3. Record id comparison outside links. The fold sweep after
  TOOL-0640 handles the link tools' keys.

## Accepted risks

- AR1. The oracle is as old as the pinned commit. `just
  fetch-references` moves it; the check then tests the new engine.

## Rejected ideas

- RI1. More unit tests of the copy: they share its assumptions.
- RI2. A check that fails any id with a capital outside A to Z: it
  guards one known mismatch and fails "Columbrete-Élfico".
- RI3. Porting the matcher to a Python extension that the tools call in
  place of the copy: every check would then need a compiler and the
  reference tree. Revisit if PO4 shows the oracle is fast and the copy
  keeps drifting.

## Commit progress

- [x] C1. The driver and its build step, with a test that runs it on a
  handful of texts. Covers PO1.
- [x] C2. The `link-oracle` check, its runner entry, its `docs/checks.md`
  section, a TOOLING entry and its DIGEST line. Covers PO2 to PO4.

## Follow up

- FU1. A scripted OpenMW run that starts a game, joins the Blades and
  asserts Caius offers "órdenes". It covers OOS1 on the one route that
  broke.

## Implementation notes

- C1 satisfies the loader symbols of `translation.cpp` with definitions
  in the driver that abort if called. Rejected: a linker flag that drops
  unused code (it differs per platform), and the engine's own file and
  encoding sources (they pull in its logging and more).
- C1 built and ran on macOS only. PO1's Linux half is not shown yet.
- C1 holds the acted-on filter of D2 and the planted faults of PO2,
  since the driver's test needs both to compare the copy with the
  engine. C2 keeps the check, PO3 and PO4.
- The driver's test showed D2's overlap case on a fixture: with the
  Voice id "Alarm" seeded, the engine links nothing for the topic "ala"
  in "alarma". Whether a real line does this is C2's question.
- C2, PO3: `python3 -m tools.checks.link_oracle --layer <id>` reports no
  difference on any of the eleven layers, over about 19,000 distinct
  spoken texts each. In core the engine also matches the Voice ids
  "Alarm" (four lines) and "Hit" (one); none takes a topic's span.
- C2, PO4: a layer takes 5 to 16 seconds with the driver built; the
  build adds about 2 seconds, once per change of the driver or the
  reference tree.
- C2, PO5: `Store<ESM::Dialogue>` iterates every record it holds. The
  engine's store then has two topics the link checks' core side lacks,
  "Gates of Symmachus" and "my tale": English topics with no line, which
  `topics.tsv` already records. No Spanish line can match them.
- C2, D7: the byte-length overlap was a real fault of the copy, shown on
  a constructed text ("ññ b" against "b cde"). It is fixed in
  `tools/tree/protect.py#resolve_overlaps`. No spoken line of any layer
  links differently: the check passed on every layer before and after.
- C2 compares each distinct text once: the lines the link checks judge,
  and the spoken lines of the layer's built plugins.
- C2 lets a passing run be reused: the compiler and the driver are
  named in `tools/checks/cache.py#SPAWNS`. The files the engine sources
  include are held only by the reference tree's commit.
