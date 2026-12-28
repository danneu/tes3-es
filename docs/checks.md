# Checks

What each check of `just check` guards and how to fix it. Read this before
you fix a check or add a tool, table or exception file.

The check set is `tools/checks/runner.py#commands_for`;
tests/test_checks.py#ChecksDocTests fails when this file disagrees.

## Reading a failure

- **Quick runs.** A quick run leaves some checks to the next full run
  (`tools/checks/runner.py#deferred_checks`). Only a full receipt can
  verify a release or change a ratchet (TOOL-0867).
- **Logs.** Each run writes `tmp/<layer>/checks/<run>/receipt.json` and a
  stdout and stderr log per check beside it.
- **Snapshot.** A run checks the tree as it began, in a worktree under
  `tmp/check-trees/` (`tools/checks/runner.py#run_in_snapshot`); the next
  run judges an edit made meanwhile. A log path under `tmp/check-trees/`
  is the snapshot's copy: fix the file in the checkout.
- **Pass rule.** A check passes on its exit code and its counts at the
  thresholds of `tools/checks/runner.py#metrics`: 0 for a gate.
  `layers/core/keep/ratchet.tsv` pins counts that are not gates yet; a
  count above or below its pin fails. After a change lowers one, run
  `just ratchet` and commit the new value (TOOL-0087).
- **Keep files.** A finding that must stay is a row of a file under
  `layers/<layer>/keep/`; the header names its columns and
  `tools/tree/keeps.py` holds the shared rules. Every field is required and
  the last says why. A row that excuses nothing is stale and fails: delete
  it in the commit that makes it stale. A pinned column holds the exact
  text judged, so an edit makes the row stale (TOOL-0181). A keep row is
  for a finding that is no fault, never for unfinished work.
- **Notes that cite a deviation.** A row that sanctions a logic change
  (`esm-drift-keep`, a fold in `topics.tsv`, an `overrides.tsv` row) has
  the note `<DEV id>: <why>`, the id a live entry of the layer's
  `DEVIATIONS.md` (TOOL-0485).
- **Mod layers.** A mod layer's checks run as `<layer>:<name>` on the
  built plugin; fix and keep paths are the same-named entry's, in the mod
  layer's folder. Its counts gate at 0, save those its own
  `keep/ratchet.tsv` pins; `just ratchet --layer <head>` rewrites every
  ratchet of the set. Checks only a mod layer has are under "Mod-layer
  checks". Core's run checks the bundle alone: check a layer outside it
  (`[mod] bundle = false` and the layers below) with `just check <head>`
  (TOOL-0647).
- **Unit tests** run first in every `just check`
  (`tools/checks/unit_tests.py`). A test reads fixtures: a rule on a real
  table belongs in a check (TOOL-0523).

Each entry lists **Guards**, **Report** (beyond the logs), **Fix**,
**Keep** (how to accept a finding) and **Rule** (the log entry that holds
the why). A missing field means none.

## Translation-layer checks

### `align`

- Guards: the English dumps and aligned table (`tools/tree/align.py`).
- Report: `tmp/<layer>/aligned.tsv`.
- Fix: set `MW_DATA` to the English `Data Files`.

### `lint`

- Guards: each English form takes its settled Spanish in names and prose; a `matching.wrong_spanish_forms` form ("la factor")
  fails where its English matches, even beside an accepted form; no lowered person's name; no name
  over its list's pixel budget. A mod layer's own Spanish is judged
  against its own and its ancestors' terms; an ancestor's string is
  judged in that ancestor's run. A mod layer's own name may
  not share its Spanish with another English name of its family. The root
  layer's legacy term ledger must match its archive. Report-only: a line
  or book that names a record without any of its Spanish forms.
- Report: `just lint <layer> --explain` says why each finding fires; on a
  mod layer, `python3 -m tools.terms.glossary check --layer <layer> --explain`.
- Fix: read `just term <form>` first. `just lint-fix [layer] [--dry-run]`
  rewrites name fields to the glossary form; a mod layer's text goes
  through `just batch-apply --layer`. A name mention: fix the text, or the
  record's name if the slip is there.
- Keep: an entry in the term's `exceptions` array in
  `layers/<layer>/terms/collection.json` (term, direction, record, field,
  topic), or a `matching.excluded_english` rule for a class. A
  rule, exception or reservation for one mod layer's text goes in the collection that holds the
  term, with that layer as `scope`. A name a shorter term matches in
  another sense takes a term of that sense whose `matching.narrows` names
  it. A lowered name takes a `layers/<layer>/tables/proper-nouns.tsv` row. Only a mod
  layer's own name takes an exception: one record
  (`names:<kind>:<English>`), one term, a plain reason; a leading DEV id
  must be live in that layer's `DEVIATIONS.md`. Names that share their
  Spanish on purpose take a `keep/shared-names-keep.tsv` row (family,
  spanish, English names joined by ` | `, note). A name mention that is
  no fault takes a `keep/name-mentions-keep.tsv` row (kind, record,
  english, pin, note): `sense`, `-` and a Python pattern for another
  sense, or `record`, `Type:id` and the Spanish the miss prints.
- Rule: TOOL-0080, TOOL-0459, TOOL-0651, TOOL-0666, TOOL-0669, TOOL-0671,
  TOOL-0693, TOOL-0740, TOOL-0790, TOOL-0822, TOOL-0843, TOOL-0916.

### `cell-names`

- Guards: `layers/core/tables/cell-names.tsv`, the name the player sees
  for each cell, region and the default exterior, keyed by English: its
  format, keys spelled as the last master spells them, no key twice,
  values a `.cel` file can carry, sort order, and no name shown twice. A
  mod layer's own table keeps the same format, values and order; each key
  names an interior, named exterior or region of the mod that no master
  spells and no other layer keys; no value repeats a name already shown
  (`tools/tree/cell_names.py#mod_lasting`). Each part of a layer's cell
  names (split at ", ") shows one Spanish form along its chain
  (`tools/tree/cell_parts.py`); a cell split otherwise in Spanish is
  counted, not judged. A holding cell (`TR_HOLD_`) takes no row, and a mod
  layer's door, travel line, AI package, line or script that reaches one
  fails (`tools/mods/cells.py#hold_problems`).
- Fix: edit the row; a rename is a row edit, never a record edit
  (DEC-0634). A `part` finding takes the part the chain shows. A cell
  that keeps its English is an English answer in a `cells` batch.
- Keep: `cell-parts-keep.tsv` (cell, part, spanish, note) for a part that
  differs in kind (DEC-0631); spanish pins the exact part. A child showing
  a kept form needs its own row; `cell_parts.py#settle` picks the one form
  that needs none. A script that names a holding cell but moves no player
  there takes a `hold-keep.tsv` row (script, code, note), code being the
  fingerprint the finding prints.
- Rule: TOOL-0630, TOOL-0635, TOOL-0650, TOOL-0686, TOOL-0689.

### `typecheck`

- Guards: an item name keeps its kind ("Ring" is no "Túnica").
- Fix: rename it. An accepted rendering of a kind goes in
  `tools/terms/typecheck.py#KINDS`.
- Rule: DEC-0156.

### `build`

- Guards: each plugin converts to an `.esp`, `.top` and `.cel`. A mod
  layer's Spanish Lua catalogs must match its pinned English ones
  (`tools/mods/catalogs.py`).
- Report: `out/<layer>/`.
- Fix: the failing step names the file; fix its JSON or table row by hand.
- Rule: TOOL-0358, TOOL-0775.

### `headers`

- Guards: each Spanish plugin is a master file whose header masters every
  English master up to its own and every Spanish plugin before it.
- Fix: edit `masters` or `file_type` in
  `layers/<layer>/plugins/<plugin>/00_Header.json`; for a mod layer, run
  `just build <layer>`.
- Rule: TOOL-0559, TOOL-0561, TOOL-0613.

### `id-case`

- Guards: no two ids match under `str.lower` but not under
  `tools/tree/fold.py#engine_fold` ("Órdenes" beside "órdenes"), so tools
  may join ids by `str.lower`. Ids in tables, scripts and texts are not
  checked.
- Fix: rename one id; for a topic, `tools/edit/rename_topic.py`.
- Rule: TOOL-0642.

### `script-lines`

- Guards: no script line exceeds what the Construction Set compiles.
- Fix: shorten it or split a MessageBox.
- Rule: TOOL-0560.

### `script-compile`

- Guards: each Script and dialogue result our plugins win compiles in OpenMW
  (`danmw-inspect compile`) where its English does. A record with no
  English source, or two, fails; one whose English fails is only
  reported.
- Fix: repair the Spanish line; for a sourceless record see
  `tools/checks/script_compile.py`.
- Keep: none. Whether danmw should accept an English refusal is the
  owner's call.
- Rule: TOOL-0584, TOOL-0617.

### `merge-order`

- Guards: our dialogue merge (`tools/mods/merge.py`) orders topics and
  their live lines as OpenMW does (`danmw-inspect order`).
- Fix: a fault in `tools/mods/merge.py`, never in the records.
- Keep: none.
- Rule: TOOL-0586, TOOL-0617.

### `link-oracle`

- Guards: `tools/tree/protect.py`, our copy of OpenMW's topic matcher,
  links each spoken line as the engine does
  (`tools/links/link_oracle.py`). Needs `references/openmw`, a C++
  compiler and each `.mrk` a layer has rows for.
- Fix: fix the copy or its seeding, with a test; never a keep row. A
  line that then links differently goes to the owner. If the copy is
  right, a non-topic id takes a topic's span: reword the line or
  mark the link.
- Keep: none.
- Rule: TOOL-0641, TOOL-0722.

### `spell`

- Guards: hunspell es_ES knows every Spanish word; cell names come from
  the `cell-names` table. On a mod layer, a word its English holds and
  en_US rejects passes as a name. A verb es_ES knows with one or two attached pronouns passes
  if its accent obeys the stress rules (`tools/checks/enclitic.py`).
  Needs `nix` on PATH.
- Report: `tmp/<layer>/spell.tsv`.
- Fix: edit the text, or `just replace <fixes.tsv>` for many words.
- Keep: `spell-allow.txt` (`word # reason`, inherited) for a researched
  word, a diminutive or a form the enclitic rule leaves out included; `spell-skip.txt` for a record no player
  reads; `spell-nofix.txt` (`Type:id # reason`) for a deliberate
  misspelling; no script edits a listed record.
- Rule: TOOL-0369, TOOL-0779, TOOL-0782, DEC-0003, DEC-0331.

### `variety`

- Guards: no peninsular usage (vosotros, coger, vale...) or other
  regionalism ("seguido" for "often") remains, outside words the
  English holds.
- Report: `tmp/<layer>/variety.tsv`.
- Fix: edit the text. List a new word in `variety-lexicon.tsv`
  (pattern, note).
- Keep: `variety-keep.txt` (`Type:id # reason`), only for the archaic or
  sacred register, and excuses only that register's hits. It also lists records no script edits, so stale rows
  pass and only the owner removes one.
- Rule: DEC-0039, DEC-0075, DEC-0506, TOOL-0505, TOOL-0770, TOOL-0773.

### `glyphs`

- Guards: the default font draws every character the text uses, Spanish
  cell names included.
- Fix: replace the character; a new font comes from `just font`.
- Keep: none.
- Rule: TOOL-0374, TOOL-0816.

### `bookart`

- Guards: map labels name places legibly on their own map; each map has
  its texture and book tag. Needs `MW_DATA`.
- Fix: edit `layers/core/tables/bookart.tsv`; redraw with
  `nix develop -c python3 -m tools.build.bookart`.
- Keep: none.
- Rule: TOOL-0517, TOOL-0540.

### `typography`

- Guards: the written form, by the rules `tools/checks/typography.py`
  lists, including the inherited calques of `calque-lexicon.tsv`.
- Fix: edit the text; a `calque` finding follows its row's note. A new
  calque is a `calque-lexicon.tsv` row (id, pattern, english, note) plus
  a test in `tests/test_typography.py`.
- Keep: `typography-keep.tsv` (rule, record, note) excuses a rule for a
  whole record. A place whose generic keeps its capital everywhere ("Montaña Roja")
  goes in `tools/checks/typography.py#KEPT_PLACES`; a name holding
  "Daedra" ("Posada del Daedra Muerto") in `#KEPT_CLASS_NAMES`.
- Rule: TOOL-0464, TOOL-0500, TOOL-0711, TOOL-0772, TOOL-0823, TOOL-0824, TOOL-0825, TOOL-0851, TOOL-0865, TOOL-0878, DEC-0030, DEC-0049, DEC-0840, DEC-0841, DEC-0862.

### `l10n`

- Guards: `layers/<layer>/assets/l10n/<Context>/es.yaml` matches OpenMW's
  pinned English in keys, order, YAML and ICU placeholders.
- Fix: edit the YAML; refresh the English with `just fetch-references`.
- Keep: `tools/checks/l10n_check.py#RETIRED`, keys a newer OpenMW
  dropped and a supported older one shows.
- Rule: DEC-0145, TOOL-0920.

### `linkmap`

- Guards: every link of every spoken line has a `links.tsv` row, and
  every row still links. A topic links only where a line marks it
  `@form#`; a row with no marker is unreachable, a marker with no row
  undeclared. A line marks each topic as often as its row's `count`
  says. A Topic response never marks its own topic. A journal entry
  marks what its English entry links, by count. A mod layer is checked
  in the whole game, and in the game with the layers loaded before it:
  a `<layer>:<id>` row covers only that layer's copy, a `+<layer>:<id>`
  row covers the line only in a game with that layer, and a `drop` row
  so written hides its topic's row there. A marker no actor reaches is
  dead. Every layer fails a marker that links in no game showing its
  text (`tools/links/linkmap.py#marker_verdicts`), outside
  `keep/links-baseline.tsv`. A draft layer is held to 0 too. A mod layer's batch dry run also fails a
  marker whose topic neither speaker nor quest offers
  (`tools/links/reach.py`), unless its English owes it.
- Report: `tmp/<layer>/linkmap/`.
- Fix: follow `docs/links.md`: reword, or edit `layers/<layer>/links.tsv`
  by hand; never reseed. `python3 -m tools.links.linkmap prune --layer
  <layer>` deletes unreachable or stale rows. A link lost on a line
  whose text this layer writes is a text fault. Miscounted: mark the
  topic as often as the row says, or set the row's count. A journal
  entry takes a noted `link` row for an extra marker, a noted
  `en-accident` or `en-drop` row for a missing one. A batch writes rows
  through `links_new`; `rename_topic.py` moves rows. Drop an unoffered marker; a spoken line then
  declares its English link `en-accident`. Strip a dead marker to its plain word, or give its
  speaker the topic, then run
  `python3 -m tools.links.linkmap check --layer <layer> --baseline`.
- Keep: a `links.tsv` row: `link`, or `en-accident`/`en-drop` (note
  required); for a dead marker, `keep/links-baseline.tsv`. An unoffered
  marker the line means: the record's note (the item's `rationale`)
  names it, `@form#`, and says why.
- Rule: TOOL-0301, TOOL-0325, TOOL-0652, TOOL-0712, TOOL-0722, TOOL-0733,
  TOOL-0764, TOOL-0765, TOOL-0771, TOOL-0778, TOOL-0809, TOOL-0830, TOOL-0832,
  TOOL-0833, TOOL-0835, TOOL-0847, TOOL-0848, TOOL-0869, TOOL-0884,
  TOOL-0885, TOOL-0886.

### `linkmap-learnable`

- Guards: every topic the English makes learnable stays learnable
  through some line or AddTopic. An English link under an `en-accident`
  row teaches nothing. The check does not test which line teaches.
- Report: `tmp/<layer>/linkmap/`.
- Fix: mark the topic in the line the English uses (DEC-0300); an
  AddTopic or keep row is no fix. A topic the English teaches only by
  accident takes a noted `en-accident` row on each such line.
- Keep: an `en-accident` row of `links.tsv`. An AddTopic the English
  record writes for a non-topic id is no finding.
- Rule: DEC-0300, TOOL-0778, TOOL-0781, TOOL-0835.

### `topics`

- Guards: `topics.tsv` pairs every Spanish topic with one English topic,
  outside declared folds. No topic id the layer's last release shipped
  leaves (`shipped`): OpenMW drops a renamed id from old saves. A mod
  layer runs only this rule; a never-shipped layer is exempt.
- Report: `tmp/<layer>/topics.tsv`.
- Fix: rename with `tools/edit/rename_topic.py`; fix an unsettled pairing
  by hand. For `shipped`, restore the shipped id and show the new word
  through a phrase-forms row, or allow the drop.
- Keep: a fold is a row noted `<DEV id>: <why>`. A topic one master
  ships twice leaves one row's Spanish id empty; it takes the id of the
  row citing the same DEV id. A mod layer folds its mod's topic into a
  parent's the same way (tools/mods/renames.py#Maps.folds). A dropped
  shipped id takes a `shipped-topics-keep.tsv` row (topic, note).
- Rule: TOOL-0488, DEC-0176, TOOL-0730, TOOL-0874.

### `coverage`

- Guards: every live English field has Spanish, and every Spanish field
  an English original.
- Report: `tmp/<layer>/coverage.tsv`.
- Fix: translate the field, or add the Spanish override.
- Keep: `coverage-keep.tsv` (side `en`/`es`, type, id, field or `*`, note).
- Rule: DEC-0178, DEC-0202.

### `esm-reverts`

- Guards: every non-text value, cell values included, equals the GOG
  masters', save the code's excuses, each tied to a DEVIATIONS entry.
  Every info's `prev_id` and `next_id` stays in its topic. Core holds no
  Cell, PathGrid, Landscape or Region record and no `sDefaultCellname`
  or `sStartCell`, even one equal to its master; a mod layer's equal its
  source's. Core holds no number GameSetting. No layer renames a cell.
  A line a mod layer splits by speaker sex matches the source line for
  that sex.
- Fix: restore the master's value; a base-game slip is an errata row,
  never a core edit. A `(link)` finding takes the English master's
  link; a `<held>` record leaves core. A Spanish cell name goes in `cell-names`.
- Keep: `esm-drift-keep.tsv` (type, id, field or `*`, note `<DEV id>:
  <why>`).
- Rule: DEC-0348, TOOL-0478, TOOL-0486, TOOL-0562, TOOL-0633, TOOL-0895.

### `dupes`

- Guards: no Spanish line or renamed topic sits beside its live English
  original.
- Report: `tmp/<layer>/dupes.tsv`.
- Fix: reuse the master's info id; rename topics with
  `tools/edit/rename_topic.py`.
- Keep: `dupes-keep.tsv` (kind `line`/`topic`, topic, id or `*`, note).
- Rule: DEC-0178.

### `twins`

- Guards: one English line reads one way per speaker, else per Spanish
  topic (Voice topics apart); so do script literals, lines that differ
  only by a race name or format, and a mod layer's journal entries, quest
  names and books. A mod's batch dry run holds a run's copies to these
  rules (`tools/mods/copies.py`), and alone holds one character's lines
  together across speaker ids and identically filtered topics. A quoted
  literal is no speaker's: each quoted sentence reads as one of its
  speakers.
- Report: `tmp/<layer>/twin-drift*.tsv`, ratcheted at 0.
- Fix: one wording for every copy, set by the English and the terms.
- Keep: `twins-keep.tsv` (kind, who, en, variants, note); copy who, en and
  variants (sorted, " || "-joined) from the report. who is the speaker id
  (`speaker`), the Spanish topic id (`topic`), `any` (`literal`, also
  `any [PcSex 1]`; `journal`; `book`), the character (`character`,
  `sentence`) or the filter set (`filter`). A rewording leaves the row
  stale. A word pair a speaker-sex split may differ in goes in
  `twins-sex-words.tsv` (masculine, feminine, note).
- Rule: DEC-0258, DEC-0455, TOOL-0453, TOOL-0501, TOOL-0503, TOOL-0550, TOOL-0733,
  TOOL-0735, TOOL-0736, TOOL-0739, TOOL-0741, TOOL-0758, TOOL-0772, TOOL-0786,
  TOOL-0787, TOOL-0891.

### `choice-period`

- Guards: a Choice button ends with an end mark only where its English
  does; "Olvídalo." always keeps its period.
- Fix: drop or add the period in the label and its twin copies, then refresh their player-sex
  hashes.
- Report, Keep: none; a button no English decides joins
  `tools/checks/choice_period.py#EXEMPT` by the owner's decision.
- Rule: DEC-0454, TOOL-0802.

### `player-sex`

- Guards: each player-sex split has its twin `<id>F`, rightly
  filtered and ordered, unchanged since accepted, rewording only what her
  sex asks (`player_sex.py#divergence`).
- Report: none.
- Fix: edit the other half, then
  `python3 -m tools.checks.player_sex sync <id>...`; `reslot` moves a
  clashing PcSex slot; `unsplit` undoes a pair.
- Keep: a `layers/<layer>/tables/player-sex-pairs.tsv` note starting
  `identical:` (halves match) or `reworded:` (twin rewords more); a mod layer's own split puts `reworded:`
  in the twin's store `_note`, in the layer it takes its text from. A
  stale note fails.
- Rule: DEC-0388, TOOL-0389, TOOL-0828, TOOL-0913.

### `player-sex-scan`

- Guards: every spoken line has a current verdict in
  `player-sex-reviewed.tsv`; candidates (twin verdicts not split) are
  ratcheted. A `full-slots` verdict fails once its built line tests
  PcSex, leaves a slot free, or plays no clip saying its text. A mod line
  that takes its donors' Spanish takes their verdict while they are
  current and agree; its own row is then stale or refused. A line kept whole
  over split donors keeps its own `full-slots` row.
- Report: `tmp/<layer>/player-sex-candidates.tsv`.
- Fix: `python3 -m tools.checks.player_sex_review none --ids <id>[@<topic>]...
  --source editor --note "<why>"`, or `twin ... --words <words> --shape
  <shape>`, or `full-slots ...`; many lines go through
  `.claude/workflows/sweep-player-sex.js`. A failing full-slots verdict
  wants the split or a fix to the line or clip. Split candidates with
  `python3 -m tools.checks.player_sex split <in.tsv>`; delete refused rows
  with `python3 -m tools.mods.generate prune --layer <layer>`.
- Keep: the verdict table; never type a row by hand.
- Rule: TOOL-0424, TOOL-0463, TOOL-0738, TOOL-0747.

### `speaker-sex`

- Guards: no line a woman can say describes its speaker in the masculine.
  A mod layer gates at 0 on its lines and on parent lines it
  lets women reach.
- Report: none.
- Fix: reword neutrally, or split into Male and Female lines. A
  mod fixes a parent line in its layer, never in core:
  `python3 -m tools.mods.overrides rows --change speaker-split <id>@<English topic>`
  adds a Female copy `<id>W`; a line the mod writes takes `--change
  own-speaker-split`.
- Keep: `speaker-sex-keep.tsv` (id, Spanish topic, spanish, note) for
  words about someone else; an edit of spanish leaves the row stale.
- Rule: DEC-0274, TOOL-0462, TOOL-0550, TOOL-0581, TOOL-0585, TOOL-0783, TOOL-0892,
  TOOL-0895.

### `named-sex`

- Guards: a title before a name agrees with the NPC's sex ("la monja
  An-Deesei"), its article with the title. A span naming no NPC fails only
  where the English gives it the other sex's title. A DEC-0013 loan
  ("Lord Ofelia") passes where the English does the same.
- Report: none.
- Fix: title and article; a rank's feminine follows DEC-0445 and joins
  its term's forms.
- Keep: `named-sex-keep.tsv` (`Type:id`, topic or `-`, span, note) for a
  right title (a code name, a ship); editing span leaves the row stale.
- Rule: DEC-0013, DEC-0445, TOOL-0842.

### `voice-text`

- Guards: a voiced line says its Spanish clip's text (a Say, its subtitle
  or `box-says` box); lines sharing a recording read the same, cries and
  no-speech clips excused.
- Report: each problem prints its fix.
- Fix: the text wins: `just voice-drop [layer] <info-id|clip>...`.
- Keep: `voice-text-keep.tsv` (id, clip, note), the owner's choice only.
- Rule: DEC-0399, DEC-0415, TOOL-0543, TOOL-0567, TOOL-0606, TOOL-0780.

### `voice-pronunciations`

- Guards: `layers/core/voice/pronunciations.tsv` rows are whole, unique,
  and change a voiced word.
- Fix: edit or delete the row. Report, Keep: none.
- Rule: TOOL-0558.

### `unscripted`

- Guards: `layers/core/voice/unscripted.tsv` rows are filled, unique, and
  name English clips nothing plays; on root every such clip has a Spanish
  clip, row or no-speech mark.
- Fix: edit or delete the row. A played clip's words go to its record or
  `said.tsv`. A clip nobody will voice gets provenance tool `none`, reason
  "no record plays it".
- Report, Keep: none.
- Rule: TOOL-0598.

### `box-says`

- Guards: each `layers/<layer>/voice/box-says.tsv` row, once and noted,
  names a script whose Say follows a MessageBox; one clip, one box.
- Fix: edit or delete the row; dialogue clips take their line's
  text, others `unscripted.tsv`'s.
- Report, Keep: none.
- Rule: TOOL-0606.

### `videos`

- Guards: `layers/core/video/videos.tsv` rows name a real video, line
  starts in order, filled fields, a voiced character.
- Fix: edit the row. Report, Keep: none.
- Rule: TOOL-0599.

### `characters`

- Guards: `layers/core/voice/characters.json` references resolve, borrows
  are one hop, ids count from 1; `voice-tones` rows name voiced
  characters in `tools/voice/tones.py#plain_direction` form.
- Fix: undo the hand edit, or repoint it in voice-ui.
- Report, Keep: none.
- Rule: TOOL-0611, TOOL-0790.

### `said`

- Guards: `layers/<layer>/tables/said.tsv` rows name live lines with new
  English; each mod rewrite of a master recording has a row or keep row.
- Report: `tmp/<mod layer>/said-rewrites.tsv`.
- Fix: a `said.tsv` row (topic, id, english, source, note); a row on a
  Spanish-voiced line is the owner's.
- Keep: `said-keep.tsv` (topic, id, english, note).
- Rule: DEC-0538, TOOL-0539.

### `phrase-forms`

- Guards: `@form#` links sit only in spoken lines and journal bodies. A
  form other than its topic's id, as the engine folds case, needs a row
  naming a live topic. Each marker opens its own game's topic in every
  load order; no two layers map one form apart; no row is unused. A topic
  absent from the game is allowed only where an outside layer declares the
  link (DEC-0814).
- Fix: edit `layers/<layer>/tables/phrase-forms.tsv` (phrase, topic, note).
- Report, Keep: none.
- Rule: DEC-0388, DEC-0639, DEC-0720, DEC-0814, TOOL-0640, TOOL-0723,
  TOOL-0801, TOOL-0813, TOOL-0849, TOOL-0914.

### `errata-build`

- Guards: each layer's errata, built on its chain after the mod layers'
  builds (`tools/build/errata.py#errata_layers`); a set head outside
  core's set (`tamriel-data`) judges no keep row stale. A record's rows
  are judged with its twin on its last definition in the chain: it takes
  the rest of its fix, or yields whole when a mod changed part of it
  another way. It fails on a missing mod plugin, a row it cannot judge,
  too few free filter slots, or a stale or empty `pfp` cell (how the
  build judges the row on core and Patch for Purists alone).
- Report: `out/<layer>/<English name> - correcciones extra (es).esp`; the
  log lists yielded records and records that took the rest of a fix (a
  mod may have left it out on purpose).
- Fix: a missing mod plugin: `just build <mod>` (a fresh clone: `just
  mod-fetch` first); a refused row: see `errata`; too few slots: the
  owner rules (drop a row, or a keep row); a stale `pfp` cell: `just
  errata-pfp --write`.
- Keep: `errata-keep.tsv` (type, id, topic, note): a record the owner
  lets yield for want of slots; a row whose record has room fails.
- Rule: DEC-0534, TOOL-0556, TOOL-0617, TOOL-0645, TOOL-0776.

### `errata-base`

- Guards: from the log alone, each carried record differs from its base
  (its last definition in the chain) only in its rows' parts and logged
  bits, holds each part fixed and adds filters in free slots; only the
  records and twins the rules name are carried, all of them; DIALs match
  their last definition, and cells hold only their last definition's
  name and DATA; the header masters only the layer's chain. A cell
  reference under a Cell row counts as a record.
- Report: none.
- Fix: a build fault: see `tools/build/errata.py#errata`.
- Keep: none.
- Rule: DEC-0534, TOOL-0535, TOOL-0617, TOOL-0627, TOOL-0645, TOOL-0776.

### `errata`

- Guards: each row's old value equals the English masters' and core's,
  yielded rows included, and core plus the log changes only the logged
  fields. A Cell row names its interior as its last definition on core's
  chain spells it, and is proved on the master's reference of the same
  object at the same place. Its key is a MiscItem of the masters, its
  reference locked or trapped. Each cell value a row writes starts,
  ignoring case, a name a cell goes by (a cell's, a Region's or
  `sDefaultCellname`) in the masters or the layer's chain
  (`tools/checks/errata.py#CellNames`).
- Report: none.
- Fix: edit `layers/<layer>/tables/errata.tsv`. A `cell` finding takes
  the English name the cell's last master gives it (DEC-0634).
- Keep: none.
- Rule: DEC-0431, DEC-0534, DEC-0626, TOOL-0633.

### `audience`

- Guards: one spoken line, one text, one audience by player sex in every
  shipped build with its erratas.
- Report: each finding prints the line, its text and who hears it in each
  build.
- Fix: reword the line to read right to every listener in every build,
  or split it by player sex.
- Keep: `audience-keep.tsv` (id, topic, spanish, note): the exact Spanish
  judged.
- Rule: TOOL-0547, TOOL-0617, TOOL-0776.

### `pfp-leads`

- Guards: errata rows from Patch for Purists leads and `pfp-leads.tsv`
  match both ways; a note's quote of Spanish is still in its line or
  names its topic.
- Report: none.
- Fix: `python3 -m tools.pfp.leads diff|import`, or edit the table; a
  stale quote: re-read the lead and quote the current text.
- Keep: none.
- Rule: TOOL-0471, TOOL-0551.

### `reasons`

- Guards: every judgment says why: errata rows in `wrong` and
  `evidence`, pfp-leads and keep rows in a note (in a list, after `#`).
- Report: none.
- Fix: write the real reason; never invent one. Ask the owner when it is
  unknown.
- Keep: none.
- Rule: TOOL-0555.

### `notes`

- Guards: every record note is pinned to its lines' text as shown (a
  marker is no edit), sits on its chain's original line, is short and
  does not repeat a keep row's reason. Drafts too hold the count at 0.
- Report: none.
- Fix: re-read a stale note, then `just note pin <type> <id> [--topic
  T]`, `just note set <type> <id> <text>` or `just note drop <type> <id>`.
- Keep: none.
- Rule: DEC-0006, TOOL-0835.

### `digest`

- Guards: DIGEST.md cites every DECISIONS and TOOLING entry, and no
  dead one.
- Report: none.
- Fix: add or update the entry's DIGEST line in the same commit.
- Keep: none.
- Rule: DEC-0447.

### `publication`

- Guards: the README and Nexus description give the pinned English mod
  versions; the Nexus instructions match the font and plugin order.
- Report: none.
- Fix: update the text; `python3 -m tools.checks.publication` checks it
  alone.
- Keep: none.
- Rule: TOOL-0616.

### `doc-paths`

- Guards: no live doc cites a path git does not track. Drafts under
  `docs/plans/wip/` are exempt until implementation.
- Report: none.
- Fix: correct or remove the path.
- Keep: none.
- Rule: TOOL-0369, TOOL-0867.

### `cites`

- Guards: every `DEC-`, `TOOL-`, `RUN-` and `DEV-` cite in a live file
  (in a test, only comments and docstrings) is one well-formed token
  naming a live entry; a sub-item (`DEC-0390(4)`) names an item its Rule defines.
- Report: none.
- Fix: correct the token; `python3 -m tools.edit.rename_cites` rewrites
  retired spellings.
- Keep: text between `<!-- history-note -->` markers.
- Rule: TOOL-0448, TOOL-0857.

### `deviations`

- Guards: each layer's `DEVIATIONS.md` holds well-formed, rising entries
  under its tag; a mod layer with nothing particular keeps none.
- Report: none.
- Fix: edit the layer's `DEVIATIONS.md`.
- Keep: none.
- Rule: TOOL-0485, TOOL-0619.

### `sizes`

- Guards: warns when session docs exceed their budgets
  (`tools/checks/sizes.py#over_caps`); an overage passes.
- Report: `just sizes`.
- Fix: shorten where that helps the reader.
- Keep: none.
- Rule: TOOL-0448, TOOL-0867.

### `orphans`

- Guards: every evidence file, brief and plan is cited or belongs to an
  open plan.
- Report: none.
- Fix: delete the file with its last cite, or cite it.
- Keep: none.
- Rule: TOOL-0448.

## Mod-layer checks

A mod layer also runs, under its prefix, the core checks
`tools/checks/runner.py#mod_commands` names, as described above. A
draft layer's `build` lists refusals in
`tmp/<layer>/<plugin>.refused.tsv`.

A new line or AddTopic of a topic the parent renames per master takes a
row of the layer's `split-topics` table (topic, record or `*`, spanish,
note with the English evidence). The build stops on an uncovered use,
an unused row, or an NPC who answers two Spanish ids of one split.

An object's name with no own entry and no partner takes the layer's
`names` row (type, english, spanish, note), else a mod ancestor's, else
core's one rendering. The build stops on an unused row, a row that
repeats or departs from an ancestor's or core's without a note, and an
own entry without a `_note` that differs from what its record would get
(tools/mods/names.py). A batch writes such a name as the row, and a
record that must differ as an own entry with its reason. Prune repeating
rows with `python3 -m tools.mods.generate prune --layer ID`.

A `names` row whose note starts `unseen:` keeps a developer's name no
player sees in English. No record that shows it, nor its holder, may
stand in the layer's or an ancestor's cells outside the test cells,
unless the game never draws its mesh
(`tools/mods/names.py#HIDDEN_MESHES`, for meshes shown hidden only),
and no line's result may name one. Such a record keeps its other text in English, and a source
script that names one needs a row of
`layers/<layer>/keep/unseen-keep.tsv` pinning its code.

A stale build stops every reader of its records: run `just build
<layer>`. A logic change is a row of `layers/<layer>/overrides.tsv`,
written by `python3 -m tools.mods.overrides rows --layer ID --change
CHANGE --note '<DEV id>: why' [--write] ID...`; a Script's `say-sound`
row takes the script's id. The build and every check read a line's
filters with those rows applied (`tools/mods/renames.py#Maps.declared`).
The checks only a mod layer has:

### `mod-source`

- Guards: the English mod file and each English file in `[files]` match
  their pins in `layers/<layer>/mod/source.toml`, and each master in the
  plugin's header has the size the header records (a base game file
  only when MW_DATA holds it).
- Report: none.
- Fix: `just mod-fetch <layer> <file>`. Pin a new version with `just
  mod-pin <layer> <file>` before you fetch it, and review its report in
  `tmp/<layer>/repin/`; `--with l10n/<Context>/en.yaml` pins a file
  beside the plugin. A master at another size: pin one release's layers
  together, or re-pin the master's layer to the version the plugin was
  built against.
- Keep: none.
- Rule: TOOL-0480, TOOL-0657, TOOL-0774, TOOL-0791, TOOL-0876.

### `pack`

- Guards: the plugin in `out/<layer>/` is the layer's records, with each
  parent plugin's size in the header (size 0 in the records).
- Report: none.
- Fix: `just build <layer>`; it also builds a missing parent plugin.
- Keep: none.
- Rule: TOOL-0588.

### `linkmap-below`

- Guards: nothing; it writes `tmp/<layer>/linkmap/below.json` for each
  game outside the layer's set, for `linkmap` to read.
- Report: `tmp/<layer>/linkmap/below.json`.
- Fix: it fails only on a crash. A game with no build or a stale one
  stops `linkmap` on that game: run `just build-records <layer>`, naming
  a set's head to refresh its games together.
- Keep: none.
- Rule: TOOL-0794, TOOL-0836, TOOL-0854.

### `mod-coverage`

- Guards: every visible string of the layer resolves, the shipped records
  write what the English mod writes, and each store file is in canonical
  order (`tools/mods/store.py#unordered`). A layer with `[mod] leaves_to`
  answers for no record the later layer's mod also writes
  (`tools/mods/shadow.py`).
- Report: the refusal and strings reports in `tmp/<layer>/`.
- Fix: write the layer's Spanish with `just batch-extract` and
  `just batch-apply --layer`; an object name as a row of the layer's
  `names` table. A line on the clip of core's lines with their English
  takes their Spanish and player-sex split
  (`tools/mods/generate.py#clip_donors`); `python3 -m tools.mods.generate
  prune --layer ID` deletes entries and rows that repeat it. Store order:
  `python3 -m tools.mods.store normalize --layer ID`; writers go through
  `tools/mods/store.py#write_file`.
- Keep: a format-only string that may take core's Spanish:
  `layers/<layer>/keep/format-reviewed.tsv` (record, field, english
  fingerprint, note); a donor layer's row covers the taker, and an own row
  repeating it is refused. A developer's
  name no player sees: a `names` row repeating its English, note
  `unseen: <the evidence>`. A script that names it only in branches no
  value reaches: `layers/<layer>/keep/unseen-keep.tsv` (script, code
  fingerprint the build prints, note); re-read the script and what
  sets its values before re-pinning. Own Spanish for a line with donors: an `own-text` row of
  `layers/<layer>/overrides.tsv`.
- Rule: TOOL-0482, TOOL-0495, TOOL-0613, TOOL-0636, TOOL-0649, TOOL-0661,
  TOOL-0663, TOOL-0672, TOOL-0879.

### `load-order`

- Guards: merged as OpenMW merges them, in the declared order and with
  each English mod anywhere before its overlay, erratas included, the
  release's plugins leave every record, topic order, cell reference and
  path grid a file of ours writes where the layer means it; and no NPC of
  a set's merged state answers two Spanish ids of one English topic
  (DEC-0176). What only English files write ends as the English game
  leaves it, and core's errata after an overlay changes none of that
  mod's records.
- Report: none.
- Fix: the problem names the record. A layer that must load after another
  names it in `[mod] after` in its `layer.toml`; a set's head names the
  bundle's layers that load after its set in `[mod] before`. A problem
  that names an order (`Patch for Purists.esm after Tribunal (es).esp:
  ...`) is often a record the overlay fails to restate
  (tools/mods/overlay.py).
- Keep: none.
- Rule: TOOL-0483, TOOL-0491, TOOL-0613, TOOL-0614, TOOL-0617, TOOL-0621,
  TOOL-0625, TOOL-0636, TOOL-0655, TOOL-0656, TOOL-0658, TOOL-0734, TOOL-0784,
  TOOL-0785, TOOL-0793, TOOL-0915, TOOL-0917.

### `layer-clash`

- Guards: no two mod layers emit the same record unseen where both
  shipped plugins write it, and no keep row outlives a change it excused.
  The same change, or one against the layer's mod ancestor, is no clash.
- Report: each clash prints its pin; a stale row's line names the row and
  its old pin.
- Fix: leave the record to one layer.
- Keep: `layers/<layer>/keep/clash-keep.tsv` (other layer, record, also,
  pin, note). A head's row on a pair its install reverses puts both layers,
  earlier first, as `<earlier>><later>` in the other-layer column. `also` names the records the note rests
  on, as keys the check shows (`Script:h11_Beauchamp`) joined by `+`, or
  `-` for none; a split half stands for its line. Write `also`, then copy
  the pin from the check's line. When a pin goes stale, re-read the
  records and re-pin only if the note still holds.
- Rule: TOOL-0491, TOOL-0579, TOOL-0587, TOOL-0636, TOOL-0644, TOOL-0655, TOOL-0658,
  TOOL-0915.

## Voice toolchain

The Spanish clips live in `layers/<layer>/assets/Sound/Vo/`. The voice
tools write the data files; edit them by hand only where noted.

- `just voice-ui`: the local browser tool (`tools/voice/ui/server.py`).
  Use in its Review queue is the only way to publish a take. A stale mod layer is read-only until the
  sidebar's "Rebuild mods", `just check` or `just build <layer>`. The
  voice tools rebuild the records, never the plugin file (TOOL-0588).
- `just voice-clone <character id|group> [--tone TONE] [--dry-run]`:
  clone a character's voice and make test lines. Characters are core's.
- `just voice-fill <character id|group>... [--layer ID] [--tone TONE] [--limit N]
  [--direction TEXT] [--dry-run]`:
  one candidate per unvoiced line, stopping before the month's credits run
  low; it publishes nothing.
- `just voice-drop [layer] [--dry-run] <info-id|clip>...`: delete a clip,
  the fix for a `voice-text` mismatch (DEC-0399).
- `just voice-actor install <clip> <recording>`: publish an actor's
  recording as a line's clip; no take replaces it until it is dropped.
- `just voice-prune [layer] [--dry-run]`: delete review takes that say a
  line's old words; run it after any edit of voiced lines.
- `just voice-stale [layer] [--out <tsv>]`: list clips whose line changed
  since recording. A report, not a gate; run it after a pass edits voiced
  lines.
- `just voice-progress [layer]`: redraw the README progress bar.
- `layers/core/voice/characters.json`: each character's voice settings
  and each group's default character. Hand edits are fine.
- `layers/<layer>/voice/tones.tsv` (path, tone, direction, then character
  and hinted once a row fills them; unquoted): a line's tone and voice
  overrides, resolved in `tools/voice/tones.py#resolve`. Hand edits are
  fine; join a direction's tags with bare commas ("gruff,slow").
- `layers/<layer>/voice/pronunciations.tsv` (written, spoken, source): invented
  names respelled for ElevenLabs, never in the record. Hand edits are fine.
- `layers/<layer>/voice/unscripted.tsv` (path, english, spanish,
  english_source, plays, note): a clip no record or Say line plays. Hand
  edits are fine. `just transcribe <vo path>` writes a row's
  English by speech-to-text.
- `layers/<layer>/voice/box-says.tsv` (script, clip, note): a Say whose
  clip speaks the MessageBox above it, not its subtitle. Hand edits are
  fine.
- `layers/core/video/videos.tsv` (video, line, start, english, spanish,
  english_source, character, note): one row per spoken line of a video.
  Hand edits are fine; only voice-ui writes the clips beside it.
- `layers/<layer>/voice/provenance.json`: only the tools write it.

## Common record edits

- `just find "<text>" [layer]`: find a phrase's record.
- `just en [<type>] <id> [layer]`: a record's English and Spanish.
- `just changed [ref]`: visible text changed against HEAD or ref.
- `just ctx [<type>] <id> [<type> <id>]... [--full] [--layer <id>]`: each
  record's context.
- `just term <form|id> [--layer <id>] [--json]`: the settled rendering and
  why; run it before disputing one.
- `just note pin|set|drop <type> <id> [text] [--topic T]`: a record's
  `_note`.
- `python3 -m tools.edit.rename_topic [--dry-run] [--english <id>] <old>
  <new> <src_dir>...`: the only way to rename a topic.
- Rename a cell in `layers/core/tables/cell-names.tsv`, never in a record
  (DEC-0634).
- `just replace <fixes.tsv> [--dry-run]`: whole-word Spanish replacements.
- `just lint-fix [layer] [--dry-run]`: name fields to the glossary.
- `python3 -m tools.edit.sentence_case [--apply]`: name fields to sentence
  case.
- `just batch-extract <report> <out>` and `just batch-apply <batch>
  [--dry-run]`: the reviewed-batch round trip, run by
  `just run prepare|finish`.
- `just families <layer> <strings.tsv> <out.tsv>` and `just families-check
  <layer> <families.tsv> <chunk or strings file>...`: a wave's name
  families to review, then the items lacking their term.
- `python3 -m tools.checks.player_sex split|sync|unsplit|reslot`: make,
  accept, undo or reslot a player-sex pair.
- `just ratchet [--layer <id>]`: store the last run's counts.
