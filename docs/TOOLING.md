# Tooling decisions

<!-- history-note -->
> This file holds only what is in force; git keeps the rest. Find an
> entry with `git log -S DEC-0417`, a run with `git log --grep RUN-A385`,
> and old wording with `git log -S "<phrase>" -- <file>`. Commits before
> DEC-0447 spell these `## 417.`, `DECISIONS 417` and `A385`.
<!-- /history-note -->

Tooling decisions: the why behind the scripts, the term store and the run
bookkeeping, numbered with DECISIONS.md. Only principles that span tools
stay here: a tool's behavior goes in its docstring, the why of a change in
its commit body. Headings read `## TOOL-NNNN. Title (YYYY-MM-DD)`; cite
the token, as `just cites` requires.

## TOOL-0080. One validated term store serves every term tool (2026-09-08)

Rule: Each layer's `layers/<id>/terms/collection.json` is the one source for every
term tool. A documented term needs a `rationale`, any other its
`limitations`. An inherited term changes only by an override with a
reason and a ref; a child layer's new term needs a
rationale. No sense rule or exception excuses a name, and one that
excuses nothing fails.

Why: a verifier needs one answer before disputing a term.

Rejected: one TSV per concern (they drifted).

## TOOL-0087. Check results are evidence (2026-09-08)

Rule: A check passes only on its exit code and the summary counts
`tools/checks/runner.py` requires; a missing or ambiguous summary fails. A count that
cannot be 0 yet has a ratchet row, and a run above or below it fails
until `just ratchet` writes it back; at 0 it becomes a gate and the row
goes. A receipt approves no
translation.

Why: a tool can exit 0 with findings.

Rejected: a ratchet that fails only upward (it stops stating the truth).

## TOOL-0142. Every link tool uses one model of the engine's keyword match (2026-09-09)

Rule: A tool that asks whether a text hyperlinks a topic uses
`tools/tree/protect.py#trie_matches` and `#resolve_overlaps`, which mirror
OpenMW's KeywordSearch. The English is read whole-word
(`protect.whole_word_only`); a rewrite is credited with every link the
engine makes.

Why: a whole-word regex missed real prefix links (`guar` in "guardia").

Rejected:
- A whole-word or leftmost-longest regex in any tool.

## TOOL-0181. Exception files: one reader, and a stale row fails (2026-09-11)

Rule: Every exception file follows one policy, the TSV ones read
through `tools/tree/keeps.py`. A row excuses a reviewed finding that is
not a fault, never unfinished work, and gives its reason. A row that
excuses nothing fails, except in `variety-keep.txt` and
`spell-nofix.txt`, where only an owner call removes one.

Why: a stale row records a decision that no longer holds.

## TOOL-0276. A copy uses the link rows of the line it copies (2026-09-24)

Rule: A speaker-sex copy uses, besides its own, the links.tsv rows of
the first line up its chain that is not a copy
(`tools/links/topic_collisions.py#copy_owners`). An info aligned by its
own id needs its own rows.

Why: a copy has the same English and wording around the link.

Rejected:
- One row per copy: a copy of the note per split.
- Excusing by English text: a row would cover every twin.

## TOOL-0301. One declared manifest holds every link exception (2026-09-24)

Rule: `layers/core/links.tsv` declares every link of every spoken line
and every English link the Spanish drops, with a note where
`linkmap check` demands one. Every tool that excuses a link difference
reads it. A reseed never clears findings. `link-keep.tsv` serves only the
inverted-mark diagnostic.

Why: keep files per tool gave one exception two homes.

Rejected:
- A second engine model: linkmap imports `topic_graph.py`'s walk.

## TOOL-0325. links.tsv governs a spoken line's links in every tool (2026-10-16)

Rule: A spoken line (`tools/links/linkmap.py#is_spoken`) is judged
against `links.tsv` alone, other hyperlinked text by the whole-word
`protect` check. `batch apply` judges with `linkmap.check_rewrites` and
writes the rows. A new link goes in `links_new`; `unprotect` removes a
`link` row.

Why: a second rule disagreed with the link gate.

Rejected:
- `--force` to drop a stray link: it waives every check.

## TOOL-0327. A batch item carries ctx's context; apply reads none of it (2026-10-16)

Rule: `tools/edit/ctx.py#dialogue_context` defines a dialogue line's
context. `batch extract` writes it into each item, and each journal once
into `<out stem>.journals.json`. Run `just ctx` only for what the bundle
leaves out. `apply` never reads it, and a batch stays a JSON list.

Why: a ctx call per item cost seconds.

Rejected:
- Journals inline in each item: seven times the size.
- One journals file per unit: a chunk must stand alone.

## TOOL-0345. A run is a thin, stateless loop around the workflow (2026-10-16)

Rule: `just run prepare` ends where the translate-batches workflow
starts, and `just run finish` starts where it ends. `finish` recomputes
everything from disk and stores no state. Only `finish` applies the
verifiers' `player_sex` verdicts.

Why: hand steps lost numbers and verdicts.

Rejected:
- Also launching the workflow: the Workflow tool belongs to the session.
- `batch apply` writing the verdicts: it cannot see the writer's text in
  the journals.

## TOOL-0358. The plugins are the only source (2026-10-19)

Rule: `layers/core/plugins/` is the only source of the Spanish plugins.
Nothing regenerates it, and no upstream copy is tracked (commit
`fc08b69d` holds one). Parity is checked against the GOG masters, never
upstream.

Why: upstream has no authority, and an unpack from a tracked copy would
wipe every edit.

Rejected:
- Diffing the build against upstream: after thousands of edits it is
  noise.

## TOOL-0369. One owner of every path; each layer under `layers/<id>/` (2026-10-20)

Rule: A layer keeps every part it owns under `layers/<id>/`. Only
`tools/layout.py` spells a layer path. Git tracks nothing under `scratch/`; briefs go in
`docs/briefs/`, committed before a run, and an entry's evidence in
`docs/evidence/<entry>/`.

Why: a path spelled in many files drifts.

Rejected:
- Kind-first roots (`terms/<layer>/`): a layer spread over a dozen roots.
- A resolver for retired paths: two path vocabularies stay alive.

## TOOL-0370. The Spanish plugins are named "<master> (es)" (2026-10-20)

Rule: (1) Every Spanish plugin, its directory and its companions take
the English plugin's stem plus " (es)" (`Morrowind (es).esp`). (2) The
one exception is a layer's errata, `<English name> - correcciones extra
(es)`. (3) `content=` lines are written unquoted.

Why: stripping the suffix gives the master, and OpenMW reads `content`
verbatim.

Rejected: (1) "Español", accented: the name would depend on NFC or NFD.
(2) "ES": Spain's country code.

## TOOL-0374. The release ships its own default font, TES3ES Cards (2026-10-20)

Rule: The default font (`Fonts_Font_0`) is TES3ES Cards: OpenMW's
MysticCards renamed, with "ª" and "º" added (`tools/build/font.py`). It
ships with its OFL 1.1 licence and a change notice, never sold alone.
`Fonts_Font_2` stays.

Why: the game's CP437 font cannot draw "¿", "¡", "Ñ" or accented
capitals, and the OFL reserves the old names.

Rejected: dropping "¿" and "¡" (the RAE requires them).
Rejected: Better Dialogue Font or a patched Bethesda font (CP437; Bethesda's licence).
Rejected: rewriting the "ª" and "º" strings (the owner kept the text).

## TOOL-0389. Lines split by player sex: one shape every tool knows (2026-10-21)

Rule: (1) A split male line keeps its id and gains `PcSex` 0 as its last
filter, in the highest free slot; its twin `<id>F` has 1 there. (2) Read
markers through `tools/tree/markers.py`. Signers drop a split male line's
PcSex; a twin takes its male line's English and link rows.

Why: a twin has no English.

Rejected: stripping every PcSex from signatures (vanilla has its own).
Rejected: the lowest free slot (errata rows bound lines there).

## TOOL-0395. The split tools follow the engine's info order (2026-10-21)

Rule: (1) `split`, `unsplit` and the gate's `order` model OpenMW's
`InfoOrder::insertInfo`: prev_id alone places an info. (2) They relink
only the male line's own file, except in a renamed topic, where a later
plugin's follower points at the twin. `split` refuses a shape a later
plugin or file order would break. (3) A moved male line is rehashed
only if its hash was current.

Why: a wrong model puts a line between the halves, and rehashing every
moved line would hide an unsynced edit.

## TOOL-0405. Checks share one parse, and speed never changes a result (2026-10-21)

Rule: Checks parse through `tools/tree/english.py#load` and
`tools/tree/shared.py#parsed`, never `json.load`; `just check` forks them from
one loader that parses each file once (`tools/checks/zygote.py#serve`).
Checks set `TES3ES_NO_GC`; tests and the voice UI do not. A speed-up changes
no metric, ratchet row, log or report.

Why: A dozen checks parsed the same files.

Rejected: a disk cache or a lasting loader (stale parses or code); a
pickle cache (it costs what parsing does);
`gc.disable()` per check (each new check must repeat it).

## TOOL-0412. A twin carries its male line's keep rows; a protected line moves only by name (2026-10-21)

Rule: (1) A female twin takes its male line's row in `variety-keep`,
`spell-nofix`, `spell-skip` and `link-keep`; ask
`tools/tree/align.py#listed_key` (`link-keep`:
`tools/links/link_marks.py#keep_row`), never membership. (2) No script edits
a record `variety-keep` or `spell-nofix` names, twins included, even with
`--force`, unless `--allow-protected <id>` names it; an unused allowed id
fails.

Why: the owner approves each protected edit (DEC-0003).

Rejected: `<id>F` rows (every split needs an owner edit); a set subclass
whose `in` knows twins (set operations drop it); a blanket
`--allow-protected`.

## TOOL-0424. The verdict table is the one source of which lines gender the player (2026-10-22)

Rule: (1) `player-sex-reviewed.tsv`, the scan's only source, holds one
verdict per spoken line of a split kind, hashed on its text and Choice
labels. (2) An unreviewed line fails the check set, unratcheted; the
scan exits 0 so sweeps can list it. (3) Only `player_sex_review` writes rows, from the current line, all or nothing.

Why: an edit that voids a verdict cannot pass unseen.

Rejected: positives only (a clean line looks unread); keying by
topic (a rename fails the rows); a ratchet (it allows a rise).

## TOOL-0429. A pass that edits dialogue judges player sex on its lines (2026-10-22)

Rule: (1) The batch verifier gives each unsplit spoken line of a split kind
it checks a player-sex verdict on its final text. (2) `just run finish`
writes them through `player_sex_review run`, dry run first, setting aside a
verdict whose text a dispute changed. (3) The sweep and the
verifiers judge by `docs/briefs/player-sex-verdict.md` (`VERDICT_RULES`).

Why: an edit voids a verdict.

Rejected: verdicts in the journal's verify result (an INFO id can sit in two
topics); blocking apply on a missing verdict (the check set fails it).

## TOOL-0440. A commit passes on reused results; a release or ratchet on a full run (2026-10-21, amended 2026-11-13)

Rule: `just precommit` runs `just check-quick`, which reuses each stored
result whose inputs are unchanged (`tools/checks/cache.py`). A release runs
the full `just check` (`tools/build/release.py#run_checks`). `--ratchet`
refuses partial receipts and reused or unknown rows
(`tools/checks/runner.py#reused`); no receipt-level flag can vouch.

Why: a full run per commit takes minutes; the release run bounds the gaps
reuse leaves.

Rejected:
- A reused row passing a release or ratchet: nothing bounds the next gap.

## TOOL-0448. Gates hold the doc rules, in the commit that breaks them (2026-10-22, extends DEC-0447)

Rule: `just cites` fails a cite that is not one live token or names a
missing Rule item; `just digest`, an undigested entry; `just orphans`, an
evidence file, brief or plan nothing live cites. Size budgets are
advisory. A commit that deletes or moves an entry, plan, brief or evidence
file fixes every inbound cite and deletes what it orphans. A parser
that finds nothing fails.

Why: a rule no check holds erodes with each deletion.

Rejected:
- One sweep at the plan's end: the cites' context is gone.

## TOOL-0452. A run lives in git, and `run finish` drafts its commit subject (2026-10-22, extends DEC-0447)

Rule: STATUS keeps no run log. `just run finish` drafts a commit subject
ending in `(RUN-A###)`, numbered `--run` or one past git log's largest
(`tools/runs/run_loop.py#next_run_id`); the run's commit uses it, so
`git log --grep RUN-A###` finds it.

Why: the run log was 200 KB of STATUS retelling each commit.

Rejected: a commit-msg hook demanding the token; a counter file, a second
copy of git log.

## TOOL-0453. Every script literal pairs with its English, a twin's apart (2026-10-22, extends DEC-0258)

Rule: `tools/checks/twin_drift.py#literal_pairs` pairs a DialogueInfo with
no English id through its aligned English text, when the topic's lines with
that text share one list of literals. A female twin's literals group apart,
under "any [PcSex 1]".

Why: the id lookup alone missed a third of the scripts with literals.

Rejected: pairing by position (regenerated ids lose it); one group for twin
and male line (it flags every feminine button).

## TOOL-0456. Voice twin drift is ratcheted at 0 (2026-10-23, extends DEC-0455)

Rule: Speakerless groups heard only in Voice topics count apart
(`tools/checks/twin_drift.py#collect`) under the zero `voice` ratchet.
Written sounds stay excused (`tools/checks/twin_drift.py#is_bark`); a
`twins-keep.tsv` topic row excuses a group that must differ.

Why: DEC-0455 holds the twins rule in Voice topics.

Rejected: folding them into the `speakerless` count, which hides where a new
group sits.

## TOOL-0457. `run finish` accepts the pairs a run edited whole (2026-10-23, extends TOOL-0429)

Rule: `player_sex sync --drafts`, run by `just run finish --apply`, accepts
the draft pairs and each accepted pair whose halves both moved and are both
listed (`tools/checks/player_sex.py#sync`). A pair moved on one side stays
`changed`.

Why: the verifier already checked both halves side by side.

Rejected: syncing every edited pair, which hides a twin that did not follow
its male line.

## TOOL-0459. Lint fails a person's name lowered in a name (2026-10-23)

Rule: `lint` reports `name-shape.lowered-name` for a lower-case word in a non-Npc name field when the English capitalizes it and its capitalized form is a word of a multi-word Spanish Npc name (`tools/terms/glossary.py#lowered_names`). Fix: a `proper-nouns.tsv` row and the capital.

Why: sentence case lowers any word the proper-noun table lacks.

Rejected: one-word Npc names ("Kanet" is a plant); splitting hyphenated names ("Zelma-Alit" lends "Alit").

## TOOL-0460. Twin drift holds a script literal to the record that repeats it (2026-10-23, extends TOOL-0453)

Rule: a literal group also takes each Journal entry, GameSetting value or Book text whose English, one of its lines (past a play's "NAME:" label) or one quoted passage equals the literal's English, at 20 characters or more, ignoring end punctuation and quote marks (`tools/checks/twin_drift.py#record_pairs`). Its Spanish must hold the literal's Spanish as such a span.

Why: such records drifted from their scripts unseen.

Rejected: plain substrings (short buttons match any book); comparing spans
by index (books rewrap lines).

## TOOL-0462. A spoken line a woman says takes no masculine word about its speaker (2026-10-23)

Rule: `speaker-sex` reports a Topic, Greeting, Persuasion or Voice line a female Npc can say and reach whose Spanish describes its speaker in the masculine (`tools/checks/speaker_sex.py`). A line after a Female line under its exact conditions is not hers. It runs after `align`, since the English masters place an NPC no Spanish cell holds. A `speaker-sex-keep.tsv` row excuses a line; the ratchet holds 0.

Why: the release audit found 15 "Soy sanador" lines.

Rejected: the ending "-és", whose only pair is the verb "interesa"; a
fixed word list.

## TOOL-0463. A none verdict that a split twin contradicts needs a note (2026-10-23)

Rule: `player-sex-scan` counts a line unreviewed when its none row has no note and the line holds a short comma-set phrase ("¿Qué puedo hacer por ti, Amigo de Sangre?") that a split twin makes feminine (`tools/checks/player_sex_scan.py#doubted_address`). `player_sex_review none --note` clears it.

Why: nothing else cross-checks a none verdict against the twins.

Rejected: matching the twins' changed words anywhere in a line (427 to 1427 hits).

## TOOL-0464. A placeholder is the engine's built-in name; letters glued after it are text (2026-10-23)

Rule: `typography` and `batch-apply` read a %token as OpenMW does: the first built-in name after "%", then plain text (`tools/checks/typography.py#token_parts`). The `glued` rule rejects letters glued to a Spanish built-in token; apply refuses an item that adds one. `tools/checks/typography.py#problems_of` skips a scan only when its punctuation and every tag and placeholder are absent.

Why: the gates read "%PCRaces" as one token.

Rejected: a list of plural tokens, which misses the next one.

## TOOL-0465. Only "keeps archaic register:" turns off the batch variety gate (2026-10-23)

Rule: `batch-apply` skips the variety gate for an item only when its note starts "keeps archaic register:", at its start or a sentence's (`tools/edit/batch.py#VARIETY_KEEP`).

Why: writers start many notes "keeps", and any of them silenced the gate.

Rejected: a new keep field on the item, which no brief asks for.

## TOOL-0466. A batch that leaves a pair's halves alike is refused (2026-10-23)

Rule: `batch-apply`, dry run included, refuses an item on either half of a player-sex pair when the twin ends up saying what its male line says (`tools/checks/player_sex.py#identical`), unless either half's note or the pair row's note starts "identical:", or a half's note starts "unsplit:" (`tools/edit/batch.py#twin_identical_fails`).

Why: otherwise only the later `player-sex` gate finds it.

Rejected: a warning, which a run reads past; checking only the edited half (a male line can be rewritten into its twin's words).

## TOOL-0467. An errata row may fix a script's mis-closed string (2026-10-23, extends TOOL-0370)

Rule: a `script_text` row may only turn a master's `'` into the `"` that closes its engine string (`tools/build/errata.py#delimiter_fix`). `just build` replays the fix on core's Spanish script and refuses a core script whose string does not swallow the same code.

Why: the engine ends a string only at `"`, and a delimiter-only fix changes no text.

Rejected: fixing core (core keeps the master); a free-form script row (could change text or code); matching the Spanish by its words.

## TOOL-0468. A topic rename re-hashes the pairs it moves (2026-10-23)

Rule: `rename_topic.py` re-hashes, under the new id, the male half of each player-sex pair whose hash matched the old id (`tools/checks/player_sex.py#rehash_renamed`). A pair that had already moved still fails.

Why: `male_hash` holds the topic, so a rename left unchanged pairs failing.

Rejected: a topic-free hash (misses a line moved to another topic); re-hashing every pair (accepts a half moved before the rename).

## TOOL-0471. PfP leads are tracked by version and fingerprint (2026-10-23)

Rule: an `errata.tsv` row's `lead` column is empty or `pfp`. `layers/core/tables/pfp-leads.tsv` holds each judged PfP lead with its verdict and a fingerprint of its logic changes; `tools/pfp/leads.py diff` lists a new version's new and changed leads.

Why: a new PfP version should cost a review of its changes only.

Rejected: citing the PfP version in rows (rows never cite PfP); keeping only accepted leads (rejected ones would come back).

## TOOL-0474. Errata: quest flags, variable ties and regenerated ids (2026-10-23)

Rule: (1) A `quest_state` row with a null was adds the flag; a null now removes it; no other row has a null now. (2) A line ties to a variable its topic's other lines test (any filter type) or name as speaker, and to a Function they test.

Why: tes3conv omits an absent flag and refuses null; a sibling may test an NPC or faction another way.

## TOOL-0476. Errata rows take Npc, Creature and Spell fields (2026-10-23, extends TOOL-0471)

Rule: (1) `tools/build/objects.py` lists the fields a row may change. A bit row changes one bit; an `effects[N]` row with a null was appends an effect. (2) The plugin carries core's whole record. (3) The `errata` check fails an id or argument the masters lack, or a head or hair off the NPC's race and sex once a row changes one (`ref`), and a change OpenMW ignores (`inert`).

Why: OpenMW replaces a whole record and silently clears an unknown id.

Rejected: whole flag strings or effects lists (could drop one).

## TOOL-0478. esm-reverts compares script ids (2026-10-23, extends esm-reverts)

Rule: once the masked logic matches, `esm-reverts` compares a script's non-visible quoted strings with the master's, ignoring case and slash direction. Only a topics.tsv rename passes. A cell function's arguments count as cell values.

Why: the logic mask hid literals, and OpenMW silently ignores an unknown id.

Rejected: a separate check (would repeat the pairing of re-created infos); pairing infos by id alone (misses those).

## TOOL-0480. Mod layer tooling and checks (2026-10-23)

Rule: `just mod-fetch` and `just mod-pin` (`tools/mods/`) fetch and pin a mod layer's source. `just check` runs each mod layer's checks after core's under one receipt. A missing source fails.

Why: a core change can break a layer unseen, and the source sits outside git.

Rejected: a receipt per layer (the gate would pass on core's alone); skipping a missing source.

## TOOL-0481. Draft mod layers and implicit core text (2026-10-23)

Rule: with `[mod] draft = true`, a mod layer's build refuses what it cannot emit instead of failing, and its checks gate nothing but a crash or failed build. No release ships a draft. A visible string with no text row takes the parent partner's Spanish while their English is equal.

Why: a partial plugin must not hide what it leaves out.

Rejected: gating only the supported kinds; a branch; a `core` row per string (noise).

## TOOL-0482. A mod layer's own records (2026-10-24)

Rule: a mod layer's own Spanish is sparse tes3conv records (`tools/mods/store.py`), with an `_english` fingerprint per field; scripts store only `literals`, and the code stays the pin's. A changed English makes a string stale; a spacing, punctuation or case change takes core's Spanish once `keep/format-reviewed.tsv` lists it. `just ctx`, the batch tools and `just run` take the layer.

Why: the batch tools and core's gates then work on a layer's text.

Rejected: a TSV text table (needs its own tooling); whole Spanish scripts (drift from the pin).

## TOOL-0483. A mod layer's dialogue order (2026-10-24)

Rule: a mod layer's lines follow the mod's English order mapped onto core's ids per Spanish topic (`tools/mods/topic_order.py`). In a topic core renames per master, each line goes where core's file holds it. A new topic takes its id from the layer's `topics.tsv`.

Why: the mapped order keeps core's sex twins whole.

Rejected: the mod's prev_id through the id map (core's twins move lines); ordering each English topic alone (merged topics overwrite each other); `linkmap check` on a layer (no aligned table).

## TOOL-0484. A mod layer keeps core's sex splits (2026-10-24)

Rule: a line core splits by player or speaker sex (`tools/mods/renames.py#Maps.copies`) lands on each half with core's sex filters. A half's text is the layer's own, else core's while the English matches. Owning one half alone, or six full filter slots, refuses. A moved or DELETED split takes its copies along.

Why: OpenMW moves only an INFO whose prev_id changed, so a twin left behind would split from its line.

Rejected: refusing every split (845 lines lost); forking the core checks.

## TOOL-0485. Each layer lists its deviations; a mod layer declares its logic changes (2026-10-24)

Rule: each layer's `DEVIATIONS.md` holds one `DEV-<TAG>-N` entry for each way its shipped plugin differs from its source beyond the translation, citing its reason. A mod layer changes the mod's logic only by an `overrides.tsv` row naming a live entry (`tools/mods/overrides.py`): drop a filter slot, or keep a split line whole with our own text.

Why: the owner decided every deviation is declared and found by `rg 'DEV-'`, never hand-patched.

Rejected: DECISIONS entries per record.

## TOOL-0486. Every excuse esm-reverts makes names its deviation (2026-10-24)

Rule: each category of excuse `esm-reverts` makes, and what a layer ships beside its records, needs a live DEV entry in `tools/checks/check_esm_reverts.py#DEVS`, else the check fails (`undeclared`). An `esm-drift-keep` row reads `<DEV id>: <why>`, the why citing its DEC or TOOL entry.

Why: a logic change must not land without a DEV entry.

Rejected: a DEV cite per excused record.

## TOOL-0488. One Spanish topic id per English topic, unless declared a fold (2026-10-24)

Rule: `just topics` fails a Spanish Topic id that `topics.tsv` pairs with two English ids, across masters, unless each row reads `<DEV id>: <why>` citing its DEC entry; such a note on an unshared id is stale. `rename_topic.py --english <id>` renames only that English topic's record; `links.tsv` `topic` rows stay for `linkmap check`.

Why: "Empire" and "the Empire" shared "Imperio" unseen and shadowed lines.

Rejected: one master at a time (the engine merges across them); moving the shared id's link rows by guess.

## TOOL-0490. A mod's plugin keeps more of core: voiced text, journal flags (2026-10-24)

Rule: a mod's changed or new line on a Spanish clip of the parent's takes the parent's text for that clip (`tools/mods/generate.py#Generator.voice`), else is refused `voice`; an own entry for it is a store problem. A female twin's format-only change takes its male line's review row. A journal entry keeping the masters' quest flag takes the parent's.

Why: plan D4 (voice-text) and DEV-CORE-9's flag fixes.

Rejected: the mod's words on a Spanish clip.

## TOOL-0491. Mod layers declare their load order (2026-10-24)

Rule: `[mod] after` in `layer.toml` names the sibling mod layers a layer loads after. `load-order` replays the parent and those layers' plugins in that order (`tools/checks/load_order.py#combined`): the last plugin that emits a record wins.

Why: two replacement plugins change the same records, and the release order decides which wins.

Rejected: ED mastering PfP (would require PfP); two ED builds.

## TOOL-0492. The spoken-line checks run on a mod layer as the engine reads it (2026-10-24)

Rule: on a mod layer, `player-sex-scan` judges the built plugin: a verdict is the layer's own row, else the parent's whose hash matches. `twins` runs over the parent's rows with the plugin's lines in place and gates every count at 0. In every layer, `speaker-sex` lets a Not- filter bar only a speaker it matches, never comparing its value (`tools/checks/speaker_sex.py#passes`).

Why: comparing the value reversed the engine on PfP's Khuul lines.

Rejected: copying the parent's verdicts into the layer.

## TOOL-0493. A mod layer's batches judge their links (2026-10-24)

Rule: a mod layer's batch item for a Topic, Greeting or Persuasion line carries its `links` rows from the parent and the layer. `apply` judges them as core's does and writes changes into the layer's `links.tsv`; dropping a parent `link` row fails the item (`tools/mods/batch.py#links_of`).

Why: new lines must teach PfP's topics, and an undeclared link would pass unseen.

Rejected: hand rows after the run; writing into the parent's manifest.

## TOOL-0494. A check skips work only behind an exact test (2026-10-24, extends TOOL-0405)

Rule: A check skips a walk only behind a test that is a superset by construction (`tools/checks/glyphs.py#Drawable`), and a unit test still names a problem through the slow path. A run does repeated work once.

Why: the walks cost about 8 CPU seconds per `just check`.

Rejected: caching results across runs, which can go stale; a literal prefilter for the variety gate, which saves nothing.

## TOOL-0495. A mod string finds core's partner and twins by its words (2026-10-24, amends TOOL-0482)

Rule: a script literal with no exact match in the parent's script pairs with the parent's one literal of the same words (`tools/mods/generate.py#parent_literal`). It then takes core's Spanish only through a `format-reviewed.tsv` row. Batch `twins` and `just ctx` match by words too (`tools/mods/batch.py#twin_key`).

Why: PfP literals that differ from core's only in format ("Read Charter.") asked for new Spanish.

Rejected: collapsing only spaces, which misses trailing periods; shipping core's literal without a review row.

## TOOL-0496. A mod layer drops a parent link row, and rows follow a moved text (2026-10-24, amends TOOL-0493)

Rule: a mod layer's item drops a parent `link` row by unprotecting it with a note; apply writes a `drop` row, which must name a parent row. When the mod moves a text between INFOs of one topic and speaker, the parent's rows follow it (`tools/links/linkmap.py#text_moves`).

Why: PfP drops links core declares and swaps some lines' texts, so faithful Spanish failed apply.

Rejected: editing core's `links.tsv`; hand-written move rows, which go stale when the pin changes; glosses that keep the old link.

## TOOL-0497. A mod layer splits its own lines by player sex (2026-10-24, extends TOOL-0484)

Rule: a `split` row in a mod layer's `overrides.tsv` splits by player sex a line the parent does not split (`tools/mods/generate.py#Generator.own_split`). A row on a line the parent splits, or the mod deletes, stops the build. Both halves take our own text. `python3 -m tools.mods.overrides rows --change C --note N [--write] <id>...` writes the rows.

Why: PfP's new lines gender the player.

Rejected: a split in the store alone, with no logic row.

## TOOL-0498. Mod layer tools read bare ids, kept text and spacing as core's do (2026-10-24, amends TOOL-0480)

Rule: (1) A mod script's bare renamed cell or topic (`ShowMap Ghostgate`) becomes core's Spanish, quoted (`tools/mods/generate.py#hidden_ids`); a bare value followed by another word, or bare twice on a line, still stops the build. (2) `variety` keeps a layer's own text in its `variety-keep` records. (3) `twins` folds whitespace runs in the English. (4) `esm-reverts` maps PfP's `journal-flags` to DEV-PFP-10.

Why: PfP's bare cell names stopped the build.

Rejected: editing the mod's scripts, which the next pin undoes; inheriting core's `variety-keep`, which is each layer's own list.

## TOOL-0500. `typography` checks one spelling per name, placeholder case and capital names (2026-10-24)

Rule: `tools/checks/name_forms.py` flags a label's rarer inner case or separators (`name-form`); a topic word's "s" lost to an English possessive (`name-s`); a placeholder neither in `CASED` nor lower case (`placeholder-case`); a lower-case `name` (`name-capital`). Two labels may differ (Ald-ruhn, Ald'ruhn). Core's `typography names` count is ratcheted, a mod layer's gates at 0.

Why: they find all but one of DEC-0499's slips.

Rejected: keep rows for findings awaiting the owner; exact placeholder case, as vanilla writes "%name"; any final "s", which flags plurals and surnames.

## TOOL-0501. `twins` compares lines that differ only by a race name (2026-10-24)

Rule: `tools/checks/twin_drift.py#race_groups` groups one speaker's (or speakerless topic's) lines whose English differs only by one race name; their Spanish must agree outside the race word but for gender agreement. A group that must differ is a `twins-keep.tsv` row whose en is the frame ("<race>?"). Core's `twins races` count is ratcheted.

Why: one Tribunal line said "modos" for some races, "formas" for others.

Rejected: a hand-kept Spanish race list, which a mod's race outgrows; class and faction slots, whose names are common words.

## TOOL-0502. `rename_topic` carries a rename into mod layers (2026-10-24)

Rule: A topic rename carries into each mod layer below, and keep and errata rows naming the topic follow in every layer (`tools/edit/rename_topic.py#KEEP_TOPICS`). Given a mod layer's store folder, `rename_topic.py` renames a topic that layer adds.

Why: a keep file missing from KEEP_TOPICS keeps the old topic.

Rejected: a separate command per mod layer, which the caller can forget.

## TOOL-0503. `twins` compares lines that differ only in format (2026-10-24)

Rule: `tools/checks/twin_drift.py#format_groups` groups one speaker's (or speakerless topic's) lines whose English has the same words in order; their Spanish must have the same words but for gender agreement. A group that must differ is a `twins-keep.tsv` row naming its most common English line. Core's `twins formats` count is ratcheted, a mod layer's gates at 0.

Why: twins split by a moved "?" drifted.

Rejected: folding format into every group's key, which excuses drift between identical English; comparing the Spanish exactly, which fails a line that follows its English's punctuation.

## TOOL-0505. A `variety-keep` row keeps only the archaic register (2026-10-24)

Rule: in a `variety-keep` record, `just variety` and `batch-apply` keep only vosotros and lexicon rules whose `register` is `archaic` (`tools/checks/variety.py#KEPT`). A row with no hit left is stale. The list still guards its records from scripts.

Why: a row hid every hit in its record, so "algún que otro" sat in kept books.

Rejected: kept forms or words per row, which every rewrite churns.

## TOOL-0507. A clip records whether the owner has heard it (2026-10-23)

Rule: every clip's provenance entry carries `review`: a promote writes `approved`; a tool's no-speech mark is `auto` until the owner keeps it. The `voice-text` gate fails an entry that is neither a no-speech mark nor a clip with a known review (`tools/checks/voice_text.py#shape_problems`).

Why: the owner needs to know which clips and marks they have heard.

Rejected: a separate review list, which could drift from the clips; keeping unheard clips out of git.

## TOOL-0508. A clip and a twin move's plugin files are published whole (2026-10-23)

Rule: a promoted clip and each plugin file a twin move rewrites are written to a temporary sibling and renamed into place (`tools/tree/atomic.py`).

Why: a kill mid-write left a truncated mp3, which nothing noticed, or a broken plugin file.

Rejected: a check that finds partial files after the fact.

## TOOL-0509. `just voice-clone` clones a bank from its neutral lines and auditions its tones (2026-10-23)

Rule: `just voice-clone <bank>` clones a bank from its longest neutral English lines, saves the voice, and makes one test take per tone (`tools/voice/baseline.py#clone`). It refuses a bank that has a voice, which voice-ui re-clones by hand, or whose voice name the account holds.

Why: a neutral voice tagged per tone needs one slot per bank.

Rejected: deleting an old voice to free a slot, which is the owner's call.

## TOOL-0512. Voice-ui plays the audio a voice was cloned from (2026-10-23)

Rule: voice-ui's "Training audio" button plays the selected voice's training audio as ElevenLabs keeps it (`tools/voice/ui/store.py#Store.training_audio`).

Why: judging a clone means hearing what it was cloned from.

Rejected: the bank's newest built sample, which changes with each build; the local sample in `cloned_from`, which older voices and deleted samples lack.

## TOOL-0513. A tone may have its own cloned voice (2026-10-23)

Rule: `just voice-clone <bank> --tone <tone>` clones a tone its own voice from that tone's lines, for a bank that has its base voice (`tools/voice/baseline.py#clone`). Voice-ui checks a take against its line's tone voice.

Why: a clone of the aggressive lines beat the base voice tagged `[angry]`.

Rejected: a clone per tone for every bank, which 30 slots cannot hold.

## TOOL-0514. Fill marks likely nonspeech; the owner confirms in review (2026-10-24)

Rule: `just voice-fill` marks each unvoiced, unmarked grunt candidate (`tools/voice/ui/catalog.py#grunt_candidate`) no speech, `review: auto`, before spending credits. Review confirms or voices each mark; a line with a candidate or clip is never marked again.

Why: equal text is not proof ("¡No!" is a word), so the owner hears every mark.

Rejected: marks with no review; proposing only, which needs a hand pass before every fill.

## TOOL-0515. `just play` starts every layer's fresh build in a profile of its own (2026-10-24)

Rule: `just play` builds every layer, writes the profile `tmp/playtest/openmw.cfg` and starts OpenMW on it (`tools/build/playtest.py`). The profile keeps the player's own lines outside our release blocks, installs as LEEME.txt does, and never writes the player's `openmw.cfg`.

Why: testing core with mods meant hand-editing the player's `openmw.cfg`.

Rejected: installing into `OPENMW_DATA`, which overwrites the player's files; dropping the player's own lines, which tests without their other mods.

## TOOL-0516. `tools/build/buttons.py` draws the book, journal and main-menu buttons (2026-10-24)

Rule: every `tx_menubook_*` and `menu_*` button is drawn from `layers/core/tables/buttons.tsv` at four times the design size; `--check` fails on a word that does not fit or a texture with no row. A button's word is the game's GMST where one exists, so Take reads "Recoger" (`sTake`).

Why: OpenMW scales a button image to its design height, so a larger image is sharper.

Rejected: upscaling the old images, which stays blurry; drawing by hand, which no one can redo.

## TOOL-0517. `tools/build/bookart.py` redraws the scroll maps (2026-10-24)

Rule: every scroll map is redrawn from `layers/core/tables/bookart.tsv` over Bethesda's original. Each `<IMG>` tag (any layer's) gets the map's shape inside the scroll's view, on a power-of-two texture about twice the box. `--check` fails on an undersized label, an uncovered map, or a label no cell, region, topic or place term names.

Why: OpenMW stretches an image to its tag's box, needs exact sizes for compressed textures and gives UI images no mipmaps.

Rejected: 377x253 boxes (half blank, taller than the view).

## TOOL-0518. Review keeps the owner's latest decisions; banks sort latest first (2026-10-25)

Rule: keeping a clip or mark, using a take, and swapping a clip for no speech stamp the line `reviewed` (`tools/voice/ui/store.py#REVIEWED`). Reopen returns a mark to `auto`, unstamped; a clip reopens on the card, never as unheard. `sort=recent` orders a bank by latest stamp.

Why: unstamped approvals could not be found or redone.

Rejected: undoing to the previous state (Reopen plus the card covers every correction).

## TOOL-0519. A bank keeps its voice's favourite tags; review carries a direction (2026-10-25)

Rule: a character's `tags` are audio tags kept for its voice, through any save without them (`tools/voice/ui/store.py#prepare_tags`). Review carries the last direction to the next card of the same bank and tone, over the saved one; only a retake sends it.

Why: the owner wants proven tags at hand across a voice's lines.

Rejected: yielding to the saved direction (fill saves one on every line).

## TOOL-0521. A mod check reads the parent's plugins once, through its one `Maps` (2026-10-25, extends TOOL-0494)

Rule: pass one `tools/mods/renames.py#Maps` to helpers; use `Maps.sibling` for siblings. Check both products exist but parse only the requested view; keep failed loads too. The player-sex gate reads each topic's followers once per pass (`tools/checks/player_sex.py#TopicView`).

Why: independent readers parsed core again and again.

Rejected: handing out one file twice (a caller can change it); caching followers on the index (splits change them).

## TOOL-0522. `check-quick` reuses the build and the mod checks (2026-10-25, amends TOOL-0480)

Rule: a check may start an untraced program only when its key holds that program's inputs and outputs (`tools/checks/cache.py#SPAWNS`); a mod check takes its base check's programs. A change during a job prevents reuse; outputs always get a content check. `tools/checks/runner.py#fingerprint` and `tools/checks/inspector.py#english_mod` share filenames only for identical pin bytes (`tools/mods/source.py#pin_names`). A `tmp/` input reuses its digest by stat only if the stat held through the read and predates `tools/build/in_place.py#RACY_NS`.

Why: refusing these checks kept a no-change `just check-quick` near 27 s.

Rejected: comparing out files by modified time.

## TOOL-0523. Unit tests take all cores but one; the real bookart table is a check (2026-10-25)

Rule: the unit runner uses every core but one (`tools/checks/unit_tests.py#jobs_default`). Unit tests read fixtures; a check on a real table, like `bookart`, joins the cached check set. A mod layer has no `bookart`: it reads every layer's books.

Why: in a no-change `just check-quick` the tests run nearly alone.

Rejected: more workers when few checks run (the runner cannot foresee cache reuse).

## TOOL-0524. The runner reads and looks up on one thread at a time (2026-10-25)

Rule: the check runner's own Python work runs on one thread at a time (`tools/checks/runner.py#Pool.run`); threads only wait on check processes.

Why: Python threads doing stat calls and reads fight over the interpreter lock.

Rejected: a process pool (each lookup needs the run's digests); threads for a cold page cache (reads are warm after a build).

## TOOL-0525. The end-of-run basis rescans by status (2026-10-25)

Rule: the end-of-run scan (`tools/checks/runner.py#scan`) keeps a file's start digest when its lstat is unchanged and its ctime predates the start by `tools/build/in_place.py#RACY_NS`. `basis` and `inspect` still read every file.

Why: the end scan measured the same paths again.

Rejected: mtime alone (tools can set it back); a stat cache across runs (a full run must read what it vouches for).

## TOOL-0526. No pre-commit hook; the committer runs `just precommit` (2026-10-25)

Rule: The repository has no git hook. Before a commit that a check reads, the committer runs
`just precommit` and sees it pass; plain prose docs need none (owner: it is slow).

Why: The owner removed the hook: it blocked every commit while several sessions
shared one working tree.

Rejected: keeping the hook and giving each session its own worktree.

## TOOL-0527. A voiced line takes its tone's voice and its own direction (2026-10-25)

Rule: a line's tone comes from its file prefix unless the layer's `voice-tones` table overrides it; a character's `tones` map may give a tone only its own voice, model or settings. A line's direction is its own `voice-tones` row, bracketed only when sent; no row means no tags (`tools/voice/tones.py#resolve`).

Why: an aggro clone made neutral lines aggressive; a tone-wide direction hid what a line sent.

Rejected: a tone-wide direction a line can clear.

## TOOL-0528. Fill makes candidates; only the take the owner uses is published (2026-10-25)

Rule: `just voice-fill` gives each line with Spanish text and no clip, no-speech mark or unheard candidate of its current text one candidate, and publishes nothing (`tools/voice/baseline.py#fill`). Each `--direction` (`""` for none) makes a take. Only Use publishes a take, as `approved`. The credit floor stands (plan/261023-0940/E3).

Why: the owner wants no unheard audio published.

Rejected: publishing as `auto`, then approving; a stored review queue (it drifts).

## TOOL-0529. `docs/checks.md` holds each check's fix and keep path (2026-10-25)

Rule: `docs/checks.md` has one entry per check of `tools/checks/runner.py#commands_for` (a mod layer's under its base name): what it guards, its report, fixing tool, keep file and log entry, enforced by tests/test_checks.py#ChecksDocTests. A new check, tool or keep file updates its entry in the same commit.

Why: agents dug through tool sources to learn fixes.

## TOOL-0532. `just release` releases every layer and records each clean release (2026-10-26)

Rule: `just release [layer] [--dirty]` (`tools/build/release.py`) hashes every layer (or one) against core's `releases` table. A new version on a clean tree writes `<name>-<version>.zip` and a row; a matching row is `unchanged`; else it refuses, or with `--dirty` writes `<name>-<version>-dirty.zip` and no row. Only the root layer.toml declares the version.

Why: a mod's plugin carries core's text, so one version names the set.

Rejected: hashing the zip (it stores mtimes); a version per layer.

## TOOL-0533. `just publish` makes a GitHub draft release with notes written from the commits (2026-10-26)

Rule: `just publish --notes-file <notes>` drafts `v<version>` from the clean zips once each row names one commit on `origin/master`, each zip matches its row, and no tag or release disagrees. Notes cover the commits since the last `v*` tag, Spanish then English; the owner publishes.

Why: the player's Spanish is written once per release, under `just term`.

Rejected: `Changelog:` commit trailers (git drops them when wrapped); git-cliff; release-please.

## TOOL-0535. `errata-base` proves each errata against its chain (2026-10-27)

Rule: after `errata-build`, it rejudges the errata log without the build's judgment. A carried record differs from its base only in rows' parts holding the fix and in logged flag bits; added filters take free slots. Exactly the records and twins DEC-0534(2) carries are carried. Each DIAL equals its last tes3conv definition, notes and `text` aside.

Why: a build that changed more would undo a mod silently.

Rejected: reading only the plugin (a dropped record passed).

## TOOL-0536. A mod's own text on a voiced line fails only when it differs (2026-10-27)

Rule: A mod layer's own entry for a line on a Spanish clip with no donor (TOOL-0574) fails the build only when its Spanish differs from the line's resolved text. Then, if it fixes the English recording, core takes its words and the clip is retaken; else it goes (`tools/mods/generate.py#Texts.unused`).

Why: a matching entry agrees with the clip.

Rejected: deleting entries on Use (real fixes vanish unseen).

## TOOL-0537. The voice UI shows a mod's other words for a recording (2026-10-27)

Rule: The voice catalog shows each mod text for a recording that differs from every vanilla text beyond `normalize_voice_text` (`tools/voice/ui/catalog.py#mod_english`). If the actor says the mod's words, core's line follows the recording (DEV-CORE-13) before it is voiced.

Why: PfP fixes subtitles to the actor's words.

Rejected: fill skipping such lines (a same-meaning change would block a line for good).

## TOOL-0539. The `said` table and its check (2026-10-27)

Rule: `align` puts each `said.tsv` row's English in the `said` column; `en` stays the master's (`tools/tree/said.py`). Translation readers and mod builds take `said`; structural readers keep `en`. The `said` check fails a malformed, orphan, no-op, stale or unmatched row; the ratchet holds unjudged ones.

Why: the PfP leads table skips text, missing rewrites.

Rejected: the recording's words in `en` (the player-sex scan and linkmap match the master's); rows in `pfp-leads.tsv` (verdicts tie to errata).

## TOOL-0540. `bookart` fails a label that leaves the map (2026-10-27, amends TOOL-0517)

Rule: `bookart --check` fails a label that leaves its original's canvas, read from the English archives under MW_DATA; drawing refuses one too (`tools/build/bookart.py#off_map`). Unset MW_DATA fails, not skips.

Why: the crop is clamped, so the label would ship cut off.

Rejected: checking only when drawing (an undrawn table edit goes unseen).

## TOOL-0541. A direction has one written form (2026-10-27, amends TOOL-0527)

Rule: a direction in `voice-tones` is its tags joined by bare commas ("gruff,slow"), the owner's choice. Each table write normalizes all rows (`tools/voice/tones.py#plain_direction`); a unit test fails other forms. ElevenLabs gets "[gruff, slow]".

Why: mixed spacing made searches miss rows.

Rejected: tidying once (edits drift again); refusing other forms on read (a hand edit would stop the voice UI).

## TOOL-0542. The voice UI caches the English voiced lines on their own (2026-10-27)

Rule: the voice UI caches the English dumps' voiced lines apart from the catalog (`tools/voice/ui/catalog.py#cached_english_sources`) and reparses the dumps only when their bytes or set change, or on a forced rebuild.

Why: every Spanish edit makes the catalog stale, and the English parse was most of a rebuild.

Rejected: keeping the catalog across Spanish edits (its Spanish must follow them).

## TOOL-0543. One clip, one text; `clips prune` drops takes of old words (2026-10-28, amends TOOL-0507)

Rule: `voice-text` fails lines that share one sound path and read differently, across topics (`tools/checks/voice_text.py#problems`), unless the clip is marked no-speech or every text is a written cry. After a pass that edits voiced lines, `just voice-prune` deletes unpromoted takes no line could use.

Why: one clip says one text, and stale takes get promoted by mistake.

Rejected: twin_drift's `is_sound` (misses "¡Rarrrh!"); pruning on UI load (takes vanish unasked).

## TOOL-0545. A voice run takes a bank and every line that must match it (2026-10-28)

Rule: `just voice-unit <bank> <name>` (`tools/runs/voice_unit.py`) packs one bank's lines and every line that must read the same into whole sets for `just run finish`. `all` takes every bank; `--skip <bank>` drops sets an earlier run took.

Why: twins ties most lines to other banks, so a bank-only run fails at finish.

Rejected: `extract --chunk` or units by topic (split a set); one item per set copied by script (breaks speaker-sex agreement).

## TOOL-0546. A twin follows its line onto another recording (2026-10-28)

Rule: When a mod moves a player-sex-split line onto another recording, its twin plays that path plus F if that Spanish clip exists, saying that clip's text if the mod rewords it (`tools/mods/generate.py#Generator.split`). Otherwise a twin with its own clip stops the build.

Why: PfP moves lines onto recordings whose F clip fits.

Rejected: an override keeping the vanilla path (needless DEVIATIONS entry); the male clip (a woman hears the masculine).

## TOOL-0547. One text, one audience in every shipped build (2026-10-28)

Rule: `audience` (`tools/checks/audience.py`) finds each spoken line whose player-sex audience differs between two shipped builds, mods and erratas included, and a mod's Npc sex changes. An `audience-keep.tsv` row excuses only the exact Spanish judged.

Why: one text serves every build, and PfP and the errata flip filters.

Rejected: a verdict per build in `player-sex-reviewed.tsv` (blind to disagreement).

## TOOL-0548. A writer sees who hears a line in every build (2026-10-28)

Rule: `just ctx` and each batch item's `context` show who hears a spoken line in each shipped build, with the winning layer's text (`tools/checks/audience.py#Hearing`). Where builds differ, the Spanish names neither sex; judge by this, not filters alone.

Why: a verifier saw only core's filter, which the errata flips.

Rejected: grouping by built text (built plugins lag the edit); ctx only (verifiers read batch items).

## TOOL-0549. `just changed` lists the text a commit would change (2026-10-28)

Rule: `just changed [ref]` (`tools/edit/changed.py`) prints each player-visible text the working tree changes. `just precommit` runs it after `just check-quick`, even when that fails (placeholders fail `cites` on purpose), and the committer confirms each record is in the owner's request.

Why: the owner wants side edits seen before a commit.

Rejected: a check gate (a change is no fault); `git diff` (buries text in JSON).

## TOOL-0550. A keep row is pinned to the text it judged (2026-10-28)

Rule: a keep table's `pinned` columns hold the judged text and match it exactly, case included (`tools/tree/keeps.py#read`). Editing the text makes the row stale. `twins-keep` pins the accepted wordings, sorted and " || "-joined as the report prints them.

Why: a judgment must be redone when its text changes.

Rejected: a hash column (hides what was judged).

## TOOL-0551. A lead note may not quote stale Spanish (2026-10-28)

Rule: `pfp-leads` fails a note quoting Spanish its line no longer says (`tools/checks/pfp_leads.py#stale_quotes`). A Spanish quote is single-quoted at word edges and holds a Spanish-only character or follows "Spanish"; it must appear in the INFO's current text or be its Spanish topic id, "..." marking an excerpt.

Why: notes quote Spanish as evidence.

Rejected: every single-quoted span (English apostrophes give false hits).

## TOOL-0554. `ctx` shows every reason recorded about a record (2026-10-28)

Rule: `just ctx`, and batch items as `reasons`, show every recorded reason for a record: errata, pfp-lead and keep rows, and the entries they cite. A female twin shows its male line's. A new keep file needs a `tools/tree/reasons.py#KEEPS` entry; a test enforces it.

Why: the reasons sat in five files.

Rejected: matching every keep column (a rule name can equal an id).

## TOOL-0555. `reasons` fails a judgment that does not say why (2026-10-28)

Rule: The `reasons` check (`tools/checks/reasons.py`) fails an errata row with an empty `wrong` or `evidence`, a pfp-leads or keep row with an empty note (in a list, the text after `#`), and a keep table with no `note` column.

Why: the owner wants every judgment, accepted words included, to carry its reason.

Rejected: exempting `spell-allow` (201 words got in unexplained).

## TOOL-0556. Each errata row says how it relates to PfP (2026-10-29)

Rule: The errata log's `pfp` column states each row's fate on core plus PfP alone (`tools/build/errata.py#against_pfp`): `same` (PfP holds our value), `differs` (PfP changed it its own way) or `ours` (PfP keeps the master's). `just errata-pfp [--write]` lists or fixes values; a wrong or empty one fails the check.

Why: the owner keeps every row in case PfP drops a fix.

Rejected: a separate generated table (unseen beside the log).

## TOOL-0558. The voice tools respell invented names for synthesis (2026-10-29)

Rule: `layers/<layer>/voice/pronunciations.tsv` respells whole words, any case, in the text sent to ElevenLabs (`tools/voice/pronounce.py`); a capitalized respelling stays capitalized, so "Hola, Orca" reads as an address. A take keeps both `text` and the respelled `sent`; records, subtitles and staleness use `text`.

Why: Spanish rules misread invented names (Redoran as re-DO-ran).

Rejected: ElevenLabs dictionaries (account state, not every model).

## TOOL-0559. Each Spanish plugin masters every plugin before it, with its built size (2026-10-29)

Rule: a translation layer's plugin header lists its English masters through the one it translates, none skipped, then every earlier Spanish plugin (`tools/checks/headers.py`). Spanish masters have size 0 in the source; `just build` writes the built size.

Why: the last plugin loaded wins, so a wrong `content=` order plays stale lines; OpenMW refuses a missing or later master.

Rejected: built sizes in the source (they change every build).

## TOOL-0560. No script line is longer than 512 bytes (2026-10-29)

Rule: `script-lines` (`tools/checks/script_lines.py`) fails a Script or DialogueInfo script line longer than `MAX_BYTES` in Windows-1252, leading whitespace aside.

Why: the Construction Set drops the rest of a longer line; OpenMW does not, so playtests miss it.

Rejected: counting UTF-8 bytes, which flags lines that fit; a warning only, since vanilla runs a cut line silently.

## TOOL-0561. Each Spanish plugin is a master file under its .esp name (2026-10-30)

Rule: a translation layer's plugin header says `file_type` Esm, and the plugin keeps its `.esp` name (`tools/checks/headers.py`).

Why: the Construction Set resolves a reference into a master only when the master carries the flag.

Rejected: renaming the plugins `.esm`, which changes every master list, `content=` line and saved load order.

## TOOL-0562. Every dialogue link names an info (2026-10-30)

Rule: each `prev_id` and `next_id` of a core plugin info names a same-topic info in an English master or core plugin (`tools/checks/check_esm_reverts.py#dangling_links`). Fix a broken link to the English master's.

Why: the Construction Set reports broken links that OpenMW silently tolerates.

Rejected: deriving every `next_id` at build (no known gain); reopen it if a CS run shows boxes from `next_id`.

## TOOL-0563. The default font also ships as a vanilla bitmap (2026-10-30)

Rule: `just font` also draws TES3ES Cards as a CP437 bitmap font (`tools/build/vanilla_font.py`). Its stem must differ from the TrueType font's, or OpenMW loads the bitmap instead.

Why: vanilla draws only bitmap fonts, and the game's fonts lack ¿ ¡ Ñ.

Rejected: patching the game's font (Bethesda's licence); separate Á Í Ó Ú glyphs (need an exe patch or a vanilla-only build).

## TOOL-0564. The voice UI lists its trees once per change (2026-11-02)

Rule: the voice UI lists the clip and candidate trees through `tools/voice/ui/dircache.py#DirCache`, cached per directory mtime. Writers must replace files whole, so every change moves an mtime.

Why: walking every file per review decision blocked the server.

Rejected: an index fed by the server's own writes (stale when git or a CLI tool changes files).

## TOOL-0565. Spell fails outside the pinned dev shell (2026-11-03)

Rule: `spell` fails, saying to enter `nix develop`, unless the shell's hunspell and DICPATH are the dev shell's pinned, existing store paths (`tools/checks/spell_env.py#main`). The dev shell keeps a GC root at `tmp/dev-profile`.

Why: garbage collection deleted the tools, so spell checks rebuilt the shell from source and hung a precommit.

Rejected: entering `nix develop` for the run (the build's tools are missing too); comparing tool names, not store paths (another version passes).

## TOOL-0566. A mod line moved within one voice keeps its own clip (2026-11-03)

Rule: a mod line moved onto another recording of the same voice, with the master's words, keeps the master's sound path (`tools/mods/generate.py#own_clip`, DEV-PFP-14).

Why: each Spanish clip holds its own core line's words; following the move made PfP's Argonian say "bosmer".

Rejected: a sound-path row per line in `overrides.tsv` (drifts as PfP changes); retaking the clip without the race (rewords core for a mod); applying it across voices, which is a speaker fix.

## TOOL-0567. A mod layer's clips sit on the paths it owns (2026-11-03)

Rule: a mod layer owns a sound path its built lines play and no parent-game line does (`tools/voice/lines.py#owned`). `voice-text` fails its own clip or mark on an unowned path. A clip only a `Say` plays is held to the subtitle, in every layer.

Why: a mod's clips must never shadow core's.

Rejected: one rule for every layer (core's CharGen quiz clips have no line).

## TOOL-0568. A mod layer is voiced in core's voices (2026-11-03)

Rule: `voices` and `voice-pronunciations` are read along the layer chain, nearest layer winning; only core clones or changes a voice (`tools/voice/ui/store.py#Store.own_voices`). `voice-fill` fills each layer's lines into that layer; `voice-clone` takes no layer. A twin's text never follows the clip the build moves it to.

Why: a PfP Khajiit should sound like core's.

Rejected: cloning per mod layer (clones drift); copying core's voices file (goes stale).

## TOOL-0569. A mod layer's clips ship with its plugin (2026-11-03)

Rule: a mod layer's zip, the bundle and `just play`'s profile carry the layer's tracked `audio` files loose (`tools/mods/release.py#copy_audio`). The bundle refuses a clip two layers ship.

Why: in the bundle's single folder one copy would silently replace another.

Rejected: a BSA per mod layer (loose files win anyway); shipping them in core's zip (core would ship clips none of its lines play).

## TOOL-0570. One voice UI serves every layer (2026-11-03)

Rule: `just voice-ui` merges every layer's catalog (`tools/voice/ui/catalog.py#merge`); a mod layer's owned entry replaces core's, and two mod layers may not own one key. A line's clip, mark, takes and direction live in its layer (`tools/voice/ui/server.py#State.bundle_for`); a bank's voice, tags, samples and clone are core's.

Why: the owner reviews a mod's clips with core's history in view.

Rejected: one UI per layer.

## TOOL-0574. A mod line takes the Spanish of the parent's lines on its clip with its English (2026-11-04)

Rule: a mod line without an id partner, or whose English left its partner's, takes the Spanish of the parent's other live lines on its clip with its English (`tools/mods/generate.py#clip_donors`). Donors must agree per PcSex audience; the line follows their player-sex split unless an `unsplit` row keeps it whole. `generate prune` deletes unused own entries and verdicts, save `full-slots`.

Why: PfP re-adds vanilla lines under new ids, and their own Spanish drifted.

Rejected: matching by English alone; pairing by the donor's id; picking among disagreeing donors.

## TOOL-0575. A build step replaces its output only once complete (2026-11-04)

Rule: each `just build` step writes beside its target and renames into place when complete (`tools/build/outputs.py`, `tools/mods/generate.py#publish`). A mod chain stamps its start (`BUILD_STARTED_NS`) on the disk's clock before the parent steps.

Why: a failed step left half-written outputs that looked fresh.

Rejected: deleting old outputs first (loses the last build); `time.time_ns()` (can run ahead of file stamps).

## TOOL-0576. voice-fill rebuilds the stale mod layers it fills (2026-11-04)

Rule: `voice-fill` first rebuilds each stale mod layer in its `--layer` scope (`tools/voice/rebuild.py#rebuild`), stopping before any credit is spent if a step fails or a layer stays stale or read-only. A dry run builds nothing. Rebuilds share a lock file and build each shared parent once.

Why: fills skipped stale layers' lines until the owner rebuilt by hand.

Rejected: `just build <mod>` per layer (rebuilds core per mod, may install).

## TOOL-0578. A mod layer is current while everything its build read is unchanged (2026-11-04)

Rule: a mod build chain records every step's reads (`tools/checks/trace.py#install_build`) into `<built>.record.json` (`tools/build/record.py#seal`). A missing record, an untraced program, a read before a rewrite (save an `IN_PLACE` part its own process rewrote), or a source changed since the chain started makes the layer stale.

Why: mtimes missed a file put back or changed mid-chain.

Rejected: hand-kept input lists, which miss what code reads.

## TOOL-0579. A clash-keep row is pinned to the changes it judged (2026-11-04)

Rule: a `clash-keep` row excuses a clash only at its pin (`tools/checks/layer_clash.py#pin`), a fingerprint of each layer's own changes to the record, not of inherited wording. When the clash changes, the row fails and names the new pin to write once rejudged.

Why: a record-only row kept passing after a second mod changed it.

Rejected: pinning the built records, which a core rewording would stale.

## TOOL-0581. A mod's speaker-sex check judges the parent lines it lets a woman reach (2026-11-04)

Rule: on a mod layer, `speaker-sex` judges the lines its plugin writes and any other live line a woman reaches only once the plugin loads (`tools/checks/speaker_sex.py#mod_findings`).

Why: a mod made a vanilla man a woman, who kept core's "Soy el capitán".

Rejected: rejudging every live line (repeats core's verdicts and keep rows per mod).

## TOOL-0582. `just check` keeps every mod layer current through the recorded rebuild (2026-11-04)

Rule: `tools/checks/runner.py#Rebuild` rebuilds stale layers under the build lock, outside the result cache. Each build and pack seals its record and checks it from disk. A failed step blocks its readers. During rebuilds, ready chain steps and unit tests run first, and one waiting for memory holds back later jobs (`#Pool::all`).

Why: Stale layers broke voice checks.

Rejected: a separate rebuild (duplicate work, unsealed generation); starting long checks first (delays builds other checks need).

## TOOL-0583. danmw-inspect comes from danmw pinned by commit (2026-11-04)

Rule: The dev shell pins `danmw-inspect` to the commit in `flake.nix`'s URL. The check cache keys it as a program (`tools/checks/cache.py#PROGRAMS`); the build record omits it, as no build step runs it. Its stderr on a clean exit is logged, not gated (owner). The shell drops x86_64-darwin, which danmw does not build.

Why: Checks ask OpenMW's rules through danmw.

Rejected: an unpinned local checkout; listing it in the build record (every bump rebuilt every mod).

## TOOL-0584. A translated script or result compiles where its English does (2026-11-05)

Rule: `script-compile` (`danmw-inspect compile`) requires each Script or result a build wins to compile if its English source does. The source comes from align's `sources` sidecar or a mod build's keys; none, two or a dead one fails. English refusals are reported, not gated.

Why: Broken scripts showed only in game.

Rejected: matching by id; comparing error kinds.

## TOOL-0585. The speaker-sex check reads script locals as OpenMW does (2026-11-05)

Rule: `speaker-sex` reads script locals with `danmw-inspect locals` over the build's whole load order, masters included (`tools/checks/inspector.py#locals_of`). A Local filter passes when the speaker's script declares the local, ASCII-folded as in the engine.

Why: A regex missed masters' scripts.

Rejected: the regex as a fallback (two readings of one fact); feeding masters to the regex (QuickFileParser's rules, not ours).

## TOOL-0586. Our merged dialogue order is OpenMW's (2026-11-05)

Rule: For every build, `merge-order` fails unless the topics merged by `tools/mods/merge.py`, and each topic's live INFO ids in order, equal `danmw-inspect order`. Links are not compared. Our side reads the converted build, never a draft's placed records.

Why: Every mod check and the generator rest on our merge.

Rejected: folding it into `load-order` (it judges a layer's intent, not the model); converting back with tes3conv (slow, same records).

## TOOL-0587. A clash-keep row pins every record its note rests on (2026-11-05)

Rule: A `clash-keep` row's `also` column lists, joined by `+` (`-` for none), the other records its note rests on; a split half names its line. Each is pinned like the record (`tools/checks/layer_clash.py#record_payload`), by logic alone if neither layer emits it. Unknown, repeated or the row's own names fail, as do two rows for one clash.

Why: An edit to such a record left the row standing.

Rejected: keys in the record column (the row key changes); pinning inherited wording (core rewordings stale it).

## TOOL-0588. A mod's records no longer wait for its parent's plugin build (2026-11-05)

Rule: A mod's records build reads no built plugin: its header lists each parent master at size 0, and the seal refuses reads in an out folder. The pack (`tools/mods/pack.py#pack`) writes the sizes; the plugin's record needs current records. The voice tools rebuild only records. Pack readers (`PACK_READERS`) wait for the pack.

Why: Records waited for core's plugin build.

Rejected: predicting the parent's size; size 0 in the shipped header.

## TOOL-0589. Alignment keeps an English dump its master made (2026-11-05, amends TOOL-0542)

Rule: `outputs convert` (`tools/build/outputs.py#convert`) keeps a dump while its note in `tmp/en/.converted/` holds its current digest, and never opens the master. The voice UI's English cache keys dumps by digest and stat (`catalog.py#same_dump`).

Why: Rerunning tes3conv made every mod catalog reparse the dumps.

Rejected: hashing the master (adds its install path to every record); mtime (an older-stamped dump passed).

## TOOL-0590. Untraced readers keep plugin parses by the bytes read (2026-11-05, extends TOOL-0405)

Rule: Only an untraced process (`tools/tree/shared.py#traced`) caches parses of `layers/` files in `tmp/parsed/`, keyed by the bytes' sha256 and the Python and marshal versions. Build steps and checks never touch it. Pruning spares entries a `tmp/` record names.

Why: Parsing core dominated a mod catalog's build.

Rejected: a path, size and mtime key; cache entries in chains or check keys (spurious rebuilds).

## TOOL-0591. A seal reuses a sibling's digests when its own record cannot vouch (2026-11-05, extends TOOL-0578)

Rule: A seal reuses a source's digest when its stat matches a record's (`tools/build/record.py#Sealer`): the layer's own last record or, if that cannot vouch, the first sibling's of the same kind that can (`#reusable`).

Why: Without its own record, a seal rehashed every source.

Rejected: merging every sibling's digests (more loading for no gain).

## TOOL-0592. A chain's step checks the bytes of a product another step wrote (2026-11-05, extends TOOL-0578)

Rule: Before replacing a shared path, a chain step notes its product's sha256 in the chain's `products` folder (`tools/build/products.py`). Readers fail on other bytes. The seal refuses unchecked reads and checks staged generator output, so `mod_coverage` may reuse a current non-draft build.

Why: A hand-run `just align` could swap `aligned.ids.tsv` mid-chain.

Rejected: private copies (large dumps); hashing shared paths at the seal (replaced and restored unseen).

## TOOL-0593. A vampire line borrows the voice of the race bank its file codes (2026-11-05, extends TOOL-0527)

Rule: The `v` bank has no voice. Each line borrows the race bank its file name codes, tones and tags included, through `tools/voice/ui/catalog.py#voice_group`; generation, `voice-fill` and the views use only that rule. A name coding no bank, or a bank with no voice, is refused before sending; so is `voice-clone v`.

Why: Race actors voiced the vampires, and their voices are cloned.

Rejected: cloning `v` (one voice for twenty actors); copying race voices into `v` (goes stale).

## TOOL-0594. Align reuses its computation while the bytes of its inputs and code hold (2026-11-05, plan/261105-1316)

Rule: `tools/tree/align.py` reuses products from `tmp/align-cache/`, keyed by its inputs' digests and the tools modules' bytes (`tools/tree/align_cache.py`), but still reads and records every input. It keeps an entry only from a computation that touched no path, environment or repository module, and none once a module changed after import.

Why: Align spent most of its time recomputing.

Rejected: skipping align under an inherited record; keying by stat or a hand-kept code version.

## TOOL-0595. voice-ui rebuilds the mod layers only on Rebuild mods (2026-11-06, plan/261106-1010)

Rule: In voice-ui only "Rebuild mods" rebuilds mod layers. Each write first checks which layers are stale (`tools/voice/ui/server.py#State.verify`); a stale layer's lines are read-only, and `/api/rebuild` says why. A pass a write staled is no failure.

Why: The automatic rebuild ran nonstop and blocked mod writes; the owner rebuilds when they choose.

Rejected: rebuilding after a quiet period, or when a stale line's card opens.

## TOOL-0597. voice-ui reads core's lines again after an edit outside it (2026-11-07)

Rule: Before loading a bank or group list, starting a generate job or writing a line, voice-ui rereads core's lines if a plugin file or English dump is newer than its catalog cache, or another process rewrote it (`tools/voice/ui/server.py#State.refresh_core`).

Why: Generate sent old Spanish for lines edited outside voice-ui.

Rejected: checking every request (too costly); a file watcher (a new dependency).

## TOOL-0598. A clip no record plays takes its text from the voice-unscripted table (2026-11-07)

Rule: Only `layers/core/voice/unscripted.tsv` holds the English and Spanish of a VO clip no record or Say line plays. A row never covers a played clip. On the root layer, `unscripted` fails an unplayed clip with no Spanish clip, row or no-speech mark. `just transcribe` fills a row's English.

Why: Clips played from a video had no text.

Rejected: take metadata (unreviewable, lost with takes); a file beside the mp3 (the asset tree ships); `said.tsv` rows (they name records).

## TOOL-0599. Core voices the speech of its videos from the video part (2026-11-07, plan/261107-1250)

Rule: `layers/core/video/videos.tsv` (`tools/video/table.py`) holds each spoken video's lines. It names videos, never `Sound/Vo` clips, and holds nothing derived from game files.

Why: Azura's speeches and Jiub's wake-up call play only in `mw_cavern.bik` and `mw_intro.bik`.

Rejected: keying lines on `Sound/Vo` clips (the intro has none); committing finished videos or stems (game-derived, several MB per redo).

## TOOL-0600. voice-ui voices a video's lines in a Video bank (2026-11-07, plan/261107-1250)

Rule: core's catalog lists each `videos.tsv` row as a line in group `Video/<video stem>` (`tools/voice/ui/catalog.py#video_entries`). Promoting writes the clip under `layers/core/video/<video stem>/`. A take past its slot is refused; a video line takes no no-speech mark.

Why: the build reads the promoted clips.

Rejected: a second provenance file (every view would merge two); clips under `assets/Sound/Vo` (loose mp3s no record plays).

## TOOL-0601. `just build` makes each fully voiced video, doing no work while its inputs hold (2026-11-07, plan/261107-1250)

Rule: `tools/video/build.py` makes a video once every line has a clip, as loud in the Spanish speech as the original in the English (`#solve_gain`). Stems and videos live in the shared cache (TOOL-0729). An overrunning clip or unreachable loudness fails the build.

Why: nothing game-derived in git; no rework without a change.

Rejected: `demucs-rs` (worse stem); matching the vocals stem's loudness (1-3.5 dB quiet).

## TOOL-0602. A character's `effect` shapes every take it makes; `just voice-effect` remakes older ones (2026-11-07, extends TOOL-0593)

Rule: a character may carry an `effect` (`tools/voice/ui/audio.py#apply_effect`), applied to each of its takes after a `v` line's vampire effect. `just voice-effect <character>` remakes older takes from raw files, with no credits. The owner chose Azura's pitch layer, five semitones down.

Why: the English Azura is processed.

Rejected: an effect per line in `voice-tones` (a row per new line); applying it at build time (voice-ui would differ from the game).

## TOOL-0603. A voice run takes the Scripts that speak a voiced Say (2026-11-08, extends TOOL-0545)

Rule: `just voice-unit` takes as one item each whole Script with a Say whose sound sits in a voice bank, unless all its Says are cries (`tools/edit/prose_report.py#voiced_says`); the writer reviews the Say subtitles. `scripts` runs them alone; `--skip scripts` drops them. A `.wav` Say path keys its `.mp3` clip.

Why: their Say lines went unreviewed.

Rejected: one item per Say (`apply` writes a script whole); a separate script tool (Says share clips with dialogue lines).

## TOOL-0604. A line's direction is its promoted take's (2026-11-08, amends TOOL-0527)

Rule: promoting a take writes its direction, or none, into the line's `voice-tones` row; a generate still saves its tags. Deleting a clip first writes its provenance direction back. A hand-made clip or a mark leaves the row alone.

Why: a re-voice must start from the promoted tags.

Rejected: reading provenance at generate time (a line with no clip has none); only provenance (a retake must remember its new tags).

## TOOL-0605. A line keeps its promoted take's hints (2026-11-08, extends TOOL-0604)

Rule: a hint is a bracketed span of a take's text its Spanish lacks. Promote and drop keep leading hints in the line's direction, the rest in the `voice-tones` `hinted` column. Word alignment moves hints onto reworded Spanish (`tools/voice/hints.py#transplant`); a take made without the owner's text sends that, or bare Spanish when a hint does not place.

Why: the owner's hints shape the delivery.

Rejected: moving every hint into the direction (a mid-line hint steers only later words).

## TOOL-0606. A Say's clip may speak the MessageBox before it (2026-11-08)

Rule: a `voice-box-says` row (`layers/<layer>/voice/box-says.tsv`) makes that script's Say clip speak the nearest MessageBox above it in its block; the subtitle stays (the owner's choice). The `box-says` check fails a row lacking such a box in either language, or whose clip a dialogue line plays.

Why: WolfDoorScript's clips speak its riddle boxes.

Rejected: `said.tsv` rows (they name DialogueInfo and change the shown text); copying the box text (it goes stale).

## TOOL-0607. A voice's `effect` may add reverb tails, washed-out echoes (2026-11-08, extends TOOL-0602)

Rule: `tails` in a voice's `effect` lists (delay ms, gain) pairs; each adds the voice through one fixed, seeded reverb burst (`tools/voice/ui/audio.py#tail_impulse`), so a remake gives the same take.

Why: the English raven echoes back as soft reverb.

Rejected: dense `echoes` clusters (evenly spaced taps ring at a pitch of their own).

## TOOL-0608. A speaker label on a subtitle is not spoken (2026-11-08)

Rule: a subtitle that is wholly a name, a colon and quoted words (`Larienna: '¡Por fin!…'`) speaks only the quoted words (`tools/voice/ui/catalog.py#spoken_text`). The subtitle keeps the label; clip-to-text comparisons drop it.

Why: the English recordings do not say the name.

Rejected: cutting the label from the Spanish subtitles (the player would lose who speaks).

## TOOL-0610. A mod layer changes a Say's sound file by an override row (2026-11-09, extends TOOL-0485)

Rule: a Script row of `overrides.tsv`, `say-sound <N> <path>`, makes the script's Nth Say (`tools/tree/literals.py#say_sounds`) play `path`. Its fingerprint is the digest of the file the mod's Say plays; the build refuses a stale row and fails an unused one.

Why: Patch for Purists defines devalFollow itself, keeping the slip DEC-0609 fixes.

Rejected: an esm-drift keep row (the build still writes the mod's path); a generic text-replace change (it could change any logic).

## TOOL-0611. Characters own the voices; a group names a default character, a line may pick another (2026-11-09, plan/261109-1221, extends TOOL-0527)

Rule: `layers/core/voice/characters.json` holds characters by stable numeric id; one may borrow only another's voice IDs by `voice_from`, one hop. A line speaks as its `voice-tones` row's `character`, else its `videos.tsv` row's, else its group's default, or for `v` its race bank's (`tools/voice/tones.py#resolve`). Tools never delete a character; mod layers write none.

Why: a copied voice ID went stale on a re-clone.

## TOOL-0613. A mod layer's build writes its shipped overlay beside its records (2026-11-11, plan/261111-1152, extends TOOL-0480)

Rule: the build's records stay one copy of each line under the English mod's name. Beside them it writes `<stem>.shipped.json` (`tools/mods/overlay.py#records`), packed as `<stem> (es).esp`. `mod-coverage` checks the overlay against TOOL-0636's rule. Release refuses a folder holding an English mod's name.

Why: DEC-0612; readers of the built records stay unchanged.

Rejected: overlay records in place of the built ones (readers would meet deletes and doubled lines).

## TOOL-0614. `load-order` replays every place of the English mods (2026-11-11, plan/261111-1152, extends TOOL-0483)

Rule: `load-order` also replays each English mod in every place between its masters and its overlay (`tools/checks/load_order.py#places`), alone and in the set. Each end state must match the declared order's within what the place can change and our files write. Keep shared readers in `tools/mods/merge.py#plugin_file` and `tools/mods/dialogue.py#live_dialogue` (link and text checks read them).

Why: replay catches a misplaced line.

Rejected: testing only before and after the parent (misses placements between plugins).

## TOOL-0615. Player notes take the English mod's version from its pin (2026-11-11, plan/261111-1152)

Rule: player notes write a mod layer's English version as `@MOD_VERSION:<layer>@`, which the release fills from the pin (`tools/mods/release.py#fill`) or refuses. A mod layer's paste block names the English mod and its version.

Why: an overlay fits one exact English version, and OpenMW loads another with no warning.

Rejected: typing the version in each note (two places to update).

## TOOL-0616. Check publication text separately from mod builds (2026-11-11, extends TOOL-0615)

Rule: where the README or Nexus description names a mod layer's English mod and version, the version is the pin's (`tools/checks/publication.py#versions`). `just release` refuses a description whose `content=` lines carrying ` (es)` are not `tools/build/release.py#installed_files` in order, for every released folder.

Why: no release fills these texts; the page shows one complete install, Tamriel Rebuilt included (owner's decision).

Rejected: checking publication text in the build (a page edit invalidates every mod build); a hand-kept list of English files.

## TOOL-0617. Each layer's errata is built, checked and shipped on its chain (2026-11-11, plan/261111-1730, extends TOOL-0535, TOOL-0614)

Rule: `errata-build` writes each layer's errata (`tools/build/errata.py#erratas`), core's first; `errata-base` judges each on its chain. `load-order`, `merge-order`, `script-compile` and `audience` read the set with every errata; `load-order` also replays each mod layer alone, and core's errata after each overlay. Every zip ships its errata.

Why: each errata must leave logged records as a whole-set build would, and a misplaced core errata must not undo a mod.

Rejected: replaying every subset (redundant); replaying core alone (its errata is the oracle's own build).

## TOOL-0618. An actor's recording is a clip kind of its own (2026-11-12)

Rule: a recorded clip carries the provenance tool `actor` (`tools/voice/ui/store.py#ACTOR_TOOL`). `just voice-actor install <clip> <recording>` publishes one, approved, for the line's current text; the owner checks the words by ear. A promote never puts a take over it; `just voice-drop` removes it first.

Why: the owner pays actors for some lines, and the Nexus page tells them from AI voices; `manual` marks clips made by hand with ElevenLabs.

Rejected: a field beside `manual` (two fields for one fact); marking the character (one may mix recordings and takes).

## TOOL-0619. What every mod layer's plugin does is declared once, in core's entries (2026-11-12, plan/261112-1236/D4, amends TOOL-0485, TOOL-0486)

Rule: `layers/core/DEVIATIONS.md` states once what every mod layer's plugin does by construction (DEV-CORE-18 to DEV-CORE-20); `esm-reverts` excuses those categories when the layer's own table names none (tools/checks/check_esm_reverts.py#MOD_DEVS). A mod layer keeps a `DEVIATIONS.md` only for what is particular to it.

Why: the statements describe the generator, not a layer.

Rejected: a copy per layer (they drift).

## TOOL-0620. A mod layer may ship inside its parent's folder, switched off (2026-11-12, plan/261112-1236/D2, D3, D6)

Rule: a mod layer with `[mod] in_parent = true` declares no `release`; its files ship in its parent's folder and the bundle (tools/build/release.py#copy_riders), its `content=` line comes commented out after every live one, and the notes list it at `@OPTIONAL@`. A draft one ships nothing and does not stop the release.

Why: a live `content=` line for a plugin the player lacks stops OpenMW.

Rejected: one extra zip (a second download and paste block); a block that enables the English plugins (not every edition has them).

## TOOL-0621. `load-order` varies together only the English mods that share a record (2026-11-12, plan/261112-1236/PO7, amends TOOL-0614)

**Rule.** The replay varies two English mods together only when both write the same topic, record, cell or path grid (`tools/checks/load_order.py#together`); the errata replay keeps in place a mod that writes nothing an errata writes. If any file's first INFO could join the previous file's topic, every mod varies with every other.

**Why.** A key's end state depends only on the order of the files that write it.

**Rejected.** Sampling orders: a pass would prove nothing.

## TOOL-0622. The unit-test runner splits the slow modules across processes (2026-11-12, amends TOOL-0523)

**Rule.** A module in `tools/checks/unit_tests.py#SPLIT` is dealt out to several worker processes by its source alone. Each of its tests must pass without the tests around it.

**Why.** Run whole, the slowest module set the length of every run.

**Rejected.** Splitting by the last run's times: a test leaning on another would fail only sometimes.

## TOOL-0624. A mod layer carries its mod's land and new journals (2026-11-12, plan/261112-1236/C7)

**Rule.** A mod's Landscape records, keyed by grid, and the LandscapeTexture records their indices count are copied as the mod has them (`tools/mods/merge.py#flat_key`); the shipped plugin leaves both to the English file. A journal the parent lacks keeps its own id and gets no `topics.tsv` row. With several layers, `load-order` compares a layer's order only among its plugin's lines.

**Why.** A later file's land replaces the earlier whole, and no one sees a journal id.

## TOOL-0625. `load-order` reads two orders no NPC can tell apart as one (2026-11-12, plan/261112-1236/C8, amends TOOL-0614)

**Rule.** The replay compares a topic's order as its speakers hear it (`tools/checks/load_order.py#heard`): the order of lines that name no speaker, and each named speaker's lines with the count of unnamed lines before each. Orders equal in that count as one; their lines are then compared by id.

**Why.** Only the named NPC ever says a line that names a speaker.

**Rejected.** Restating the other layer's lines (the player may not load it). Demanding the English file load before core (players order plugins freely).

## TOOL-0627. The errata judges a cell reference as a record of its own (2026-11-12, extends TOOL-0535, TOOL-0617)

Rule: the errata reads a Cell row's reference from core (`tools/build/errata.py#plan_ref`). It keys every reference to a master's object by cell and RefNum, without `mast_index`, and judges it as any record; it writes the index per errata's masters, and each cell as its last definition's name and DATA. `load-order` also compares references by RefNum alone.

Why: a later file replaces one reference, not the cell.

Rejected: carrying the whole cell (it undoes a mod's other references).

## TOOL-0629. `linkmap-learnable` reads a mod's own renamed topic as carried (2026-11-12, plan/261112-1236/C10)

Rule: `tools/links/linkmap.py#learnable` counts an English line as live only when the Spanish carries it under neither its topic nor that topic's Spanish id.

Why: a mod layer renames its mod's new topics and writes no English stub, so no Spanish line names the English topic.

Rejected: a deleted stub of the English topic (a logic change the English mod does not make); a keep row.

## TOOL-0630. Core's cell names are a tracked table that `cell-names` checks (2026-11-12, plan/261112-1733, plan/261112-1826)

Rule: `layers/core/tables/cell-names.tsv` maps each interior, named exterior and region of the masters, and `sDefaultCellname`, whose shown name differs to that name, keyed on the last master record's spelling. It is an inherited part; the build writes core's `.cel` from it. `cell-names` fails two cells that show one name. A cell rename edits its row.

Why: OpenMW shows a cell's name from a `.cel` row keyed exactly on its English name.

Rejected: one table per plugin.

## TOOL-0632. Tools take a Spanish cell name from the table, never from a Cell record (2026-11-12, plan/261112-1915, extends TOOL-0630)

Rule: a tool that needs a Spanish cell name asks `tools/tree/cell_table.py`. A check of text we wrote takes the table's values, as `Cell:<name>`. A tool that needs every name a player reads takes every shown name, a mod layer's own cells included (`tools/tree/cell_names.py#shown`).

Why: the Cell records go back to English, so reading them would fail silently.

Rejected: one answer for every reader (spell would meet English words; protect would drop kept names).

## TOOL-0633. `esm-reverts` compares every cell value with its master (2026-11-12, plan/261112-2029, amends TOOL-0478)

Rule: `esm-reverts` fails a cell value unlike the master's in the same place (for a copy or twin, its original's master), and a mod layer's cell, path grid, Region, `sDefaultCellname` or `sStartCell` name unlike its source's. The root layer's plugins hold no Cell, PathGrid, Landscape or Region record, `sDefaultCellname` or `sStartCell`. No layer renames a cell. `errata` fails a row cell value that starts no master or chain cell name (`tools/checks/errata.py#CellNames`).

Why: a restated record passes equality, and a case-only rename passes the fold, but `.cel` keys match exactly.

## TOOL-0635. A mod layer's cells keep its mod's names; its `.cel` shows the Spanish (2026-11-13, plan/261113-0007)

Rule: a mod layer's records keep its English mod's cell names. Its `layers/<id>/tables/cell-names.tsv` holds a row for each interior, named exterior or region the mod adds that no master spells (`tools/tree/cell_names.py#mod_lasting`); a master's spelling fails as a `key` problem, since core's `.cel` wins. The release stops when a layer with rows lacks its `.cel`.

Why: a renamed interior doubled the English one under OpenMW.

Rejected: keeping `cells.tsv` too (two lists of one name).

## TOOL-0636. A mod layer's plugin leaves to its English mod what it would only restate (2026-11-13, plan/261113-0850, amends TOOL-0613, TOOL-0624)

Rule: `tools/mods/overlay.py#records` writes no world record, and no other record the English mod writes alike unless a core plugin writes its key; dialogue always ships. The build fails a world record unlike the English mod's; `mod-coverage` checks the rule both ways.

Why: a restated record undoes changes by plugins loaded between the English mod and ours, and core may load after it.

Rejected: thinning dialogue (a line not restated keeps the English mod's place); dropping records in the build (readers would meet gaps).

## TOOL-0637. A mod plugin that would do nothing ships nowhere (2026-11-13, plan/261113-0850, extends TOOL-0636)

Rule: a mod layer whose built plugin holds nothing after its header, with no cell-names rows and no errata, ships nothing, clips included (`tools/mods/release.py#shipped`). A layer with its own folder stops the release instead.

Why: the owner ruled that a Spanish mod patch doing nothing is dropped.

Rejected: no plugin from the pack (the errata masters it); a hand list of empty layers (it goes stale).

## TOOL-0638. Core's folder ships a second paste file for a launcher install (2026-11-13)

Rule: core's folder also holds `pegar-textos-y-fuente.cfg`: only the `fallback=` lines of `pegar-en-openmw.cfg` (`tools/build/release.py#write_texts`). The notes give the launcher route first and the full block as the manual route. No other folder ships it.

Why: the launcher cannot write a `fallback=` line, and without the font line "¿", "¡" and "Ñ" do not draw.

Rejected: one file for both routes (after a launcher install it repeats each `content=` line, and OpenMW quits); dropping the paste step.

## TOOL-0640. The link tools fold case as the engine does (2026-11-13, amends TOOL-0142)

Rule: every id key in the link tools, keep files, mod store, align, speaker filters, script locals and placed references folds by tools/tree/fold.py#engine_fold, which lowers only A to Z, as OpenMW does. So a row, `AddTopic` or `unprotect` in the other case of an accented letter names no topic. `phrase-forms` excuses a case form from `not-twin`.

Why: `str.lower` also lowers "Ó", so `linkmap` passed links the game never drew.

Rejected: a check for ids with a capital outside A to Z (it fails "Columbrete-Élfico" and leaves the matcher wrong).

## TOOL-0641. `link-oracle` holds the link model to OpenMW's own matcher (2026-11-13, plan/261113-1855, extends TOOL-0640)

Rule: every layer runs tools/checks/link_oracle.py. It compiles OpenMW's unmodified link matcher from `references/openmw` and fails on any difference from tools/tree/protect.py#hyperlinks, an empty comparison or any missing source. tools/tree/protect.py#resolve_overlaps counts UTF-8 bytes, as OpenMW does. Fix the copy; there are no exceptions. Both ignore the speaker; displayed links still need speaker filters.

Why: the copy's own tests share its assumptions.

Rejected: shared seeds (hide mistakes); OpenMW in every tool (needs a compiler everywhere).

## TOOL-0642. `id-case` keeps the two case folds agreeing on every id (2026-11-13, extends TOOL-0640)

Rule: `id-case` (tools/checks/id_case.py) runs in every layer and fails when a layer's own id matches another loaded id under `str.lower` but not under tools/tree/fold.py#engine_fold. Rename one id; there is no keep. A tool reading an id from a table, script or text still needs `engine_fold`.

Why: many tools lower ids in their own maps.

Rejected: a lint on `.lower()` (it cannot tell an id from a word).

## TOOL-0643. A mod layer may build on a mod layer (2026-11-26, plan/261126-1044/D1, D2)

Rule: a mod layer's parent may be a mod layer whose English mod its own masters. The build refuses a header, even a draft's, that names another English file or does not master the parent's English mod. A child stays stale while its parent is (tools/build/record.py#check); `just build` and the voice rebuild build the parent first.

Why: reading the parent's build leaves no copy to drift.

Rejected: a sibling donor (an implicit dependency); the parent's steps in the child's chain (the child's seal would see them change).

## TOOL-0644. A mod layer's checks run along its chain (2026-11-26, plan/261126-1044/D2)

Rule: only a mod layer's check set runs its translation layer's `align` and `build` and its mod ancestors' source checks, builds and packs (tools/checks/runner.py#commands_for). A child's chains start on their own and wait for the parent's build and pack. Every mod check but layer-clash reads the whole ancestry.

Why: one shared start makes the child's seal see the parent's records change.

Rejected: one start per depth (two parents finish at different times).

## TOOL-0645. A mod layer's errata is judged on its English chain (2026-11-26, plan/261126-1044/D10)

Rule: `tools/build/errata.py#mod_errata` judges core's and each ancestor's overlay through the layer, each on its English mod. A layer carries a group if it defines a half judged against a record core carries. A mod's new twin uses the male line.

Why: a base from core alone would undo Tamriel_Data's changes under Tamriel Rebuilt.

Rejected: the layer's overlay alone (a twin from Tamriel_Data would start from core's).

## TOOL-0646. A mod layer records where each use of a split topic goes (2026-11-26, plan/261126-1044/D3)

Rule: when the parent renames a topic per master (core's "business": "negocio", "asuntos"), a mod line the parent holds keeps its id. A new line or AddTopic takes the layer's `split-topics` row, else the topic's `*` row (tools/mods/split_topics.py). The build refuses a use no row covers, an NPC answering two ids of one split and, even in a draft, a needless or malformed row.

Why: nobody can check an unrecorded choice.

Rejected: an AddTopic of every id (DEC-0176 reaches each by its own lines).

## TOOL-0647. A mod layer outside the bundle heads a set of its own (2026-11-26, plan/261126-1044/D13)

Rule: a mod layer declaring `[mod] bundle = false` heads a set of the layers below it (`tools/layout.py#Tree.head`). Core's checks, errata and bundle hold only the bundle's set; another set sees the bundle's layers, never the reverse. `just check <head>` runs a set. No bundle layer loads after one outside it. An `in_parent` layer never declares a set.

Why: the owner keeps the Tamriel Rebuilt layers out of the bundle.

Rejected: listing the bundle's layers in core's `layer.toml` (a second edit per mod layer).

## TOOL-0648. A full release skips each draft and names it (2026-11-26, plan/261126-1044/D15)

Rule: no release ships a draft mod layer or a layer on one (`tools/build/release.py#unreleased`). The bare `just release` ships the rest, prints a `skipped` line for each and skips a draft head's checks. A release naming one refuses it before any check.

Why: drafts sit on master for months, and refusing every full release meanwhile would freeze the shipped set.

Rejected: drafts on a long-lived branch (it drifts from master).

## TOOL-0649. A mod layer names a repeated object once per English name and kind (2026-11-26, plan/261126-1044/D6)

Rule: an object's `name` that neither its own entry nor its parent partner gives takes the layer's `names` row, else the nearest mod ancestor's, else core's one rendering of that kind (an Npc's by sex); two renderings wait for a row (tools/mods/names.py). Even a draft refuses an unused, repeated or kindless row, or one repeating or departing unnoted from the next source. An unnoted own entry must give what its record would take without it.

Why: per-record entries drift.

Rejected: the shared sources before the partner (renames parent-named records).

## TOOL-0650. One English cell part shows one Spanish part along a chain (2026-11-26, plan/261126-1044/I6, D7)

Rule: `cell-names` also judges the cells a layer's English files name first in its chain, part by part at ", " (tools/tree/cell_parts.py). It fails a part the layer shows two ways, or one way no ancestor shows while one shows it. A cell split otherwise in Spanish is not judged. Keep a difference in kind with a `cell-parts-keep` row; a child showing a kept form needs its own.

Why: nothing compared parts across tables.

Rejected: a parts table building names; judging words in a part.

## TOOL-0651. A mod layer's own Spanish holds to its ancestry's terms (2026-11-26, plan/261126-1044/D7)

Rule: `python3 -m tools.terms.glossary check --layer <mod>` checks the mod's own strings, except script literals, against its ancestors' terms and its own, with no pixel budgets.

Keep an exception in the term's collection with the mod as scope; it also covers descendants, except for names (TOOL-0693). Only a run's own layers' exceptions, rules and forms can go stale.

Why: no term held a mod's own text.

Rejected: linting the built plugin (judges core's text twice); copying core's exceptions to each mod.

## TOOL-0652. A mod layer's spoken links are checked on its whole game (2026-11-26, plan/261126-1044/PO14)

Rule: `python3 -m tools.links.linkmap check --layer <mod>` checks every spoken line of the Spanish game with the mod, the parent's included (tools/links/linkmap.py#mod_check). Only the layer's own rows go stale. A line that loses a parent's row by its text, not its speaker, is the layer's finding when another line still makes the link or the layer writes that text.

Why: the parent's check reads only its own text.

Rejected: judging only the layer's own lines; a parent's unused row stale in its child.

## TOOL-0653. A batch item declares en-* rows and notes on kept links (2026-11-26, plan/261126-1044/C11)

Rule: `links_new` also takes `"en": [[English topic, "en-drop" | "en-accident", note]]`; a `link` entry [topic, note] on a kept link sets that row's note. Both work on an unchanged text. Apply rejects an en-* topic that topics.tsv does not pair or the line's `link` carries (tools/links/linkmap.py#check_rewrites). A mod layer's own row replaces the parent's of its key; a mere repeat is stale.

Why: otherwise only a script after the run could write them.

Rejected: a separate `link_row` field (the verifier would not keep it).

## TOOL-0654. A mod layer's batch writes only what changes (2026-11-26, plan/261126-1044/C11)

Rule: a mod layer's apply (tools/mods/batch.py#apply) skips an item whose shipped text and note stay, rewrites only store files with a changed record, and drops the format-reviewed row of a reviewed string it gives own Spanish unless a reviewed twin reads it. Like core's, it refuses player-sex verdicts outside `just run finish`. The workflow dry-runs inside `nix develop`.

Why: link batches mostly keep their texts; Python outside the shell is too old.

## TOOL-0655. A set loads between the bundle's layers its head names (2026-11-26, plan/261126-1044/D14, D2)

Rule: a set's head may declare `[mod] before`: bundle layers that load after the set, with every bundle layer after or on one (`tools/layout.py#Tree.installed`). A layer also loads after its mod ancestors' `after`. `layer-clash` judges a layer against each installed layer before it outside its chain, and each bundle layer after its set.

Why: the English load order puts PfP.esm before TD.esm, and Expansion Delay.ESP after TR.

Rejected: Expansion Delay naming TR layers in `after` (puts them in the bundle's checks).

## TOOL-0656. DEC-0176 holds on a whole set (2026-11-26, plan/261126-1044/D3)

Rule: the `load-order` of each set's last layer (`tools/checks/load_order.py#set_answers`) fails when an NPC answers two Spanish ids of one English topic in the shipped state of the set's whole installed order. It also replays the whole set's erratas, bundle layers after the set included.

Why: two mod layers can pass alone yet break a split together.

Rejected: the test in a build (it may read another layer's stale records).

## TOOL-0657. A re-pin is judged against the outgoing English (2026-11-26, plan/261126-1044/D12)

Rule: on a pinned layer, `just mod-pin` first lists each changed string with its outgoing English, outgoing Spanish and new English, and move candidates (`tools/mods/repin.py#compare`); `batch extract` shows them as `repin`. Nothing is carried.

Why: a fingerprint cannot give back the words a stale string translated.

Rejected: carrying a unique move automatically; a committed report, which would commit the mod's English.

## TOOL-0658. Each install is judged in the order its player loads it (2026-11-26, amended 2026-12-19, plan/261126-1044/FU23, amends TOOL-0655)

Rule: `tools/layout.py#Tree.installed` is an install's one load order: the bundle's set in tree order, then its riders, then the layers a set's head names in `before` and those after them. Every order-dependent output and check reads it. `layer-clash` judges each two bundle layers a set's install loads the other way.

Why: the owner chose one order for every player; tree order gave Expansion Delay two orders.

Rejected: the zip order as a third install; Expansion Delay declaring `after` on the riders, which would tie its checks and links to them.

## TOOL-0659. A mod layer's batch translates a shared name once, as its row (2026-11-27, plan/261126-1044/FU12, D6)

Rule: a mod layer's batch gives each shared-source name one `names` item per English name and kind; apply writes the answer as a `names` row (`tools/mods/batch.py#name_answer`), none when it equals the default, and a departing row says why. A record that must differ is an `own` entry with a `_note` reason; a record's own item on such a name needs that entry.

Why: per-record entries fill no row and let records of one name disagree.

## TOOL-0660. A mod layer's chunk stops at a size budget (2026-11-27, plan/261126-1044/FU27)

Rule: a mod layer's batch chunk holds at most its item count and `tools/mods/batch.py#CHUNK_BYTES`; a larger item is its own chunk, never cut.

Why: a `names` item carries every record of its name with context; 40 reached 268 KB.

Rejected: counting records, a proxy for bytes; trimming records' context, since a writer must see every use of a name.

## TOOL-0661. A mod layer keeps a developer's name no player sees in English (2026-11-27, plan/261126-1044/C14)

Rule: a `names` row whose note starts `unseen:`, with its evidence, keeps the name's English for child layers too; no default batch or text gate reads it. The build fails if such a record or its holder sits in a non-test cell, a result script names it, or a playable class keeps it (`tools/mods/names.py#Names.unseen_problems`).

Why: the owner ruled that Tamriel_Data's developer names no player sees stay English.

Rejected: a keep file by record id, stale at each pin.

## TOOL-0663. An unseen record keeps all its text in English, and a script that names one is pinned (2026-11-29, plan/261126-1044/C14)

Rule: an `unseen:` record's other strings may stay English. A source script naming a kept record or its holder needs an `unseen-keep` row pinning its code's fingerprint (`tools/mods/names.py#script_problems`).

Why: the owner's follow-up to DEC-0662: a TD update to such a script needs a person.

Rejected: listing record ids, stale at each pin; a row per line, hundreds in TD's news scripts. Limit: a pin misses a new script reaching a pinned branch, so re-read TD's news numbers at each pin of the set (docs/DEVELOPMENT.md#commands).

## TOOL-0666. A mod layer's names fit their lists' pixels, in its lint and its batch dry run (2026-11-29, plan/261126-1044/FU17)

Rule: a mod layer's `names` row fits the narrowest clipping list of the records it reaches, and an own entry its record's, in the release font; `lint`, batch apply and dry run all measure it (`tools/mods/widths.py`). An enchantment's type is its last definition in the chain, masters included.

Why: verifiers passed names too wide for their list.

Rejected: fitting every record of its English, which fails rows whose narrowest record has a fitting own entry; character caps (DEC-0025).

## TOOL-0667. A wave of a mod layer's names starts from a reviewed shortlist of its families (2026-11-29, plan/261126-1044/C14)

Rule: before a wave is extracted, `just families` ranks name families by names no family term reaches (`tools/mods/families.py`); a family's terms are those whose id names it. Review approves a term per family; `just families-check` fails an approved family's item lacking it.

Why: extraction embeds terms, so only a term settled first reaches every chunk.

Rejected: auto-terming frequent words, since frequency earns only a review; finding a family's terms by their forms, which gave "bone" Wenbone.

## TOOL-0668. A mod layer's batch extract keeps a group of names in one chunk (2026-11-29, plan/261126-1044/C14)

Rule: `batch extract --layer <mod> --together <tsv>` reads (group, English) rows and never splits a group across chunks; a group larger than a chunk is a chunk of its own.

Why: the owner ruled that one writer titles every volume of a book series.

Rejected: pre-sorting the strings, which cannot stop a boundary cutting a series; detecting series from titles, whose volume words vary.

## TOOL-0669. A term may claim its spans from a shorter term in another sense (2026-11-29, plan/261126-1044/C14)

Rule: a term's `matching.narrows` names another term in scope, with a reason (`tools/terms/term_store.py#Narrowing`); the named term does not match inside the narrowing term's spans, names included. One narrowing form must hold a named form as a whole word.

Why: bell.legacy ("Campana") matched TD's "Death Bell" and "Bleak Bell", ruled "campanilla"; names take no exception.

Rejected: sense rules on names, stale in core; phrase forms for bell.legacy, which drop activators named "Bell"; longest match, which stops "Imperial" inside "Imperial Silver Cap".

## TOOL-0670. A mod layer's name item shows the names its chain already applied (2026-11-30, plan/261126-1044/C14)

Rule: with context, a mod layer's name item lists `applied_names`: Spanish names the chain already shows that are a run of its words or share a rare word, with a record id (`tools/mods/applied.py`).

Why: writers must see renderings the chain already settled.

Rejected: every name sharing any word ("Iron" holds hundreds); the `names` tables alone, which miss own entries and core names; stems or edit distance.

## TOOL-0671. A mod layer's lint finds two English names given one Spanish (2026-11-30, plan/261126-1044/C14)

Rule: a mod layer's `lint` flags a Spanish name its name rows give to two English names, ancestors' included, within a family (`tools/terms/glossary.py#shared_spanish`). Word order does not make names differ. A `shared-names-keep` row keeps an intended one.

Why: wave 3 gave the Devourer "Devorador", already the Hunger's name.

Rejected: a family per type, which misses a weapon and a misc item in one inventory; `twins-keep`, which judges lines said two ways.

## TOOL-0672. A hidden marker a cell places stays unseen (2026-11-30, plan/261126-1044/C14, extends TOOL-0661)

Rule: a kept record may stand in a cell when its mesh is an editor marker OpenMW never draws, as its file shows (root extra data "MRK", geometry "Tri EditorMarker...") (`tools/mods/names.py#HIDDEN_MESHES`); its holder still counts. A result script names a record only in code, not comments.

Why: the owner extended DEC-0662 to Mainland's editor markers and developer notes.

Rejected: reading meshes at build time, which ties the build to the mod's data; excusing a hidden holder, which a script may still open.

## TOOL-0675. `run finish` judges a run's chunks in one process (2026-11-30, extends TOOL-0345)

Rule: `just run finish` dry-runs every chunk in one process and applies them in one more (`tools/edit/batch.py#apply_each`), judging each file as a separate process would (`tools/mods/batch.py#Session`).

Why: a process per chunk cost about 47 s of CPU per Mainland names chunk.

Rejected: caching a passed dry run, since a sequential apply changes every later chunk's inputs.

## TOOL-0676. A draft layer's checks reuse with their exit code (2026-11-30)

Rule: A draft layer's check that ended with a parsed summary is stored like a pass, keeping its exit code (`tools/checks/cache.py#store`).

Why: Draft checks exit 1 on findings, so they reran every time.

Rejected: replaying exit 0 on reuse, which would pass a layer leaving draft on a stored failure.

## TOOL-0677. A run rebuilds the records it reads, not plugins it does not pack (2026-11-30)

Rule: A run checks plugin staleness only for layers whose pack job it runs, and rebuilds the stale records of every layer it builds (`tools/checks/runner.py#Rebuild`).

Why: A mod layer's run reads other layers' records, never their plugins, so planning their pack let a stale core stop tamriel-rebuilt runs.

Rejected: adding the pack jobs, which build plugin files no check of the run reads.

## TOOL-0678. Scratch folders are no input (2026-11-30)

Rule: Paths under a folder the job's own process made with `tempfile.mkdtemp` are not inputs (`tools/checks/cache.py#manifest`). `dream_archivetool` is a declared program of `build`; the errata build's outputs are not `build`'s.

Why: A `mkdtemp` folder is new, so it holds only what the job put there.

Rejected: `os.mkdir` folders, which may have held inputs.

## TOOL-0679. A stat'ed file's status is an input (2026-12-01, extends TOOL-0440)

Rule: A reused result keys on the inode, size and times of each regular file stat'ed (`tools/checks/cache.py#holds`); kind queries such as `exists` record only the kind. A digest lookup counts as a read even on a hit. The final scan rejects a changed status a reused job read, even if bytes match. A memo recording its own hits uses `trace.STAT`.

Why: `sizes` was reused on a stale STATUS.md size.

Rejected: keying on size alone (vouches for changed bytes); keying kind queries (one touched plugin misses every forked check).

## TOOL-0680. A traced process copies only the variables it reads (2026-12-01)

Rule: Code a check runs reads named variables, never a copy of `os.environ` (`tools/build/record.py#programs_now`).

Why: a copy put session variables in the key, so the result never reused.

Rejected: exempting environment copies in the recorder (a non-Python child's reads are unseen); a skip list of session variables (never complete).

## TOOL-0681. ffprobe's inputs are the videos the table names (2026-12-01, extends TOOL-0522)

Rule: `videos` may start ffprobe, a keyed program; its key holds the content of each video `videos.tsv` names (`tools/checks/cache.py#videos`).

Why: an undeclared ffprobe stored nothing, so `videos` always ran.

Rejected: hashing the whole Video folder (an unnamed video would miss); keying videos by stat (only content tells).

## TOOL-0682. A build keeps a plugin whose bytes are unchanged (2026-12-01, extends TOOL-0679)

Rule: The build replaces a plugin in its out folder only when its bytes changed (`tools/build/outputs.py#publish`).

Why: renaming every plugin into place made errata, which stats them, miss every run.

Rejected: copying the old times onto the new file (a new inode still misses); keying errata on plugin content (the stat rule keeps it correct).

## TOOL-0683. A batch session's load runs with the cyclic collector paused (2026-12-01, extends TOOL-0675)

Rule: `Session.state` pauses the cyclic collector while a load runs (`tools/mods/batch.py#Session.state`). The generator emits a Cell, PathGrid or flat record as the source's own object, which no reader of the plugin may change (`tools/mods/generate.py#json_copy`).

Why: full collector passes were half of a warm reload.

Rejected: `gc.freeze` after the first load (slower on small layers).

## TOOL-0684. The build leaves the errata to the errata build (2026-12-01, extends TOOL-0678)

Rule: The build installs only its own plugins and deletes none another step writes in its out folder (`tools/build/outputs.py#publish`).

Why: deleting the errata made `errata-build` miss on its own output every check run.

Rejected: deleting it so no stale errata outlives a build (the errata build always runs after the build, keyed on the plugins it reads).

## TOOL-0685. A one-shot mod build generates with the cyclic collector paused (2026-12-01, extends TOOL-0683)

Rule: Every load of a mod layer's chain, one-shot or batch, pauses the cyclic collector (`tools/mods/generate.py#collector_paused`).

Why: a one-shot tamriel-rebuilt generate spent a third of its time collecting; peak memory rises from 5.2 GB to 6.5 GB.

Rejected: pausing the pack and the mod-source check (little collection); breaking the load's cycles first (caught MapErrors keep their frames; worth doing, but larger).

## TOOL-0686. A mod layer's cell names run as batches (2026-12-01, plan/261126-1044/C15, extends TOOL-0635)

Rule: `strings list --kinds cell` lists a mod layer's new cells; `batch extract` makes a `cells` item for each, one chunk per site (`tools/mods/cells.py`); `cells prewrite` drafts answers. `batch apply` writes `cell-names` rows, none for an English answer. Its dry run holds the table to the gate's rules, save findings it had before, and the part rule only to the batch's cells with a row or an answer.

Why: the workflow's verifier needs a dry run.

Rejected: hand-built chunks (no dry run); store records (the table is the source).

## TOOL-0687. The build lists no folder it writes (2026-12-01, extends TOOL-0678, TOOL-0684)

Rule: The build stages its plugins in a new `tempfile.mkdtemp` folder and publishes them by name, never listing or pruning the out folder (`tools/build/outputs.py#publish`). It declares the files it makes, by name, as outputs (`tools/checks/runner.py#declared_outputs`).

Why: listing folders it wrote kept `build` from storing a result.

Rejected: passing a job's own writes in a folder it listed (the key holds the earlier listing); deleting plugins the layer no longer makes (install and release copy plugins by name).

## TOOL-0688. The unit tests start fewer processes and idle less (2026-12-01, extends TOOL-0622)

Rule: The `build` recipe asks the layout once (`tools/layout.py#build_facts`) and sets its variables with `declare`. A test's HTTP server polls for shutdown every 10 ms. A fixture shared by a class's tests is made once and copied (`tests/test_publish.py#make_base`). A test comparing two runs waits out any racy window between them, never relying on slow runs.

Why: the tests are CPU-bound, mostly starting Python.

Rejected: more workers (no faster); pytest-xdist (not in the shell).

## TOOL-0689. Holding cells take no row; kept cell names are recorded (2026-12-01, plan/261126-1044/C15, extends TOOL-0686)

Rule: A `TR_HOLD_` cell, or one `tools/mods/names.py#HOLD_NAMED` names, takes no `cell-names` row and is not listed. A mod layer's `cell-names` gate fails a door, travel line, AI package, cell filter, result script or script that reaches one, save a script its `hold-keep` file pins (`tools/mods/cells.py#hold_problems`). A `cells` English answer writes a `cell-names-kept` row ("held:" writes none); a kept row whose cell is gone or has a row is stale.

Why: the owner's rulings (Q45, Q48).

Rejected: reusing `unseen-keep` (its rows mean another thing).

## TOOL-0690. A mod layer's real apply-each writes its chunks at once (2026-12-01, extends TOOL-0686)

Rule: A real `batch apply-each` on a mod layer judges every file before any write and writes none if one fails. Files sharing no record key, string or table key with another write at once; the rest apply in order, each on a reloaded state (`tools/mods/batch.py#partition`). A cell batch always runs alone.

Why: one generator run per chunk was too slow.

Rejected: judging overlap only on changed items (misses a no-op a write would turn).

## TOOL-0691. A cell answer owns its note and its words (2026-12-01, plan/261126-1044/C15, extends TOOL-0689)

Rule: `cells` apply fails an entry whose note still starts "prewritten:", and an English answer whose note starts neither "kept:" nor "held:". It fails an answer that keeps, past its first part (where kept names stand), an English word the chain's parts always drop, unless hunspell's es_ES knows it (`tools/mods/cells.py#english_left`). A prewrite note calls a first part it leaves English a name only if the brief keeps it.

Why: untouched drafts and half-English answers passed the dry run.

## TOOL-0692. A cell batch's chain reads its table keys once (2026-12-01, extends TOOL-0690)

Rule: A cell batch's chain reads the masters' and the mod's cell names once (`tools/tree/cell_names.py#Keys`). Each chunk is still judged alone, against the rows the one before wrote.

Why: reading those names per chunk was most of the judging time.

Rejected: judging all cell chunks as one set (changes what `english_left` counts).

## TOOL-0693. A mod layer's name exception takes a plain reason (2026-12-01, plan/261126-1044/C15, amends TOOL-0651)

Rule: A mod layer's own exception may excuse a name with a plain reason: one record (a `names` row is `names:<kind>:<English>`), one term, one direction. A reason starting with a DEV id must name a live entry of that layer (`tools/terms/term_store.py#_term`). Core's names still take none, and no name excuse carries to a child.

Why: the owner's ruling; nothing could excuse the personal name "Hall" from `hall.place`.

Rejected: a DEV entry (it claims a departure the plugin does not make); a longer term narrowing `hall.place` (needs a longer form).

## TOOL-0694. A run's cell chunks are judged against each other before any write (2026-12-01, plan/261126-1044/C15, extends TOOL-0690, TOOL-0692)

Rule: In `batch apply-each`, dry or real, each cell batch is judged before any write against the rows earlier cell batches would leave, held in memory (`tools/mods/cells.py#judge`). A real run writes no chunk if one fails.

Why: a name split across chunks ("Refugio", "Santuario") passed each chunk's check against the table alone.

Rejected: judging all chunks as one set (changes what `english_left` counts); writing and rolling back the table.

## TOOL-0695. A mod layer's name item carries the cell rows it relates to (2026-12-01, extends TOOL-0670, TOOL-0686)

Rule: With context, a mod layer's `batch extract` gives each name item `cell_rows` (`tools/mods/cells.py#CellRows`): the cells its records' keys open or lock, the cells sharing its rarest words, and where its records are placed, each with its name from the chain's tables or a kept row, or why none.

Why: keys, banners and notes must follow their cells' Spanish names.

Rejected: loading the cell batch's chain (`load_chain` reads the masters and the mod again).

## TOOL-0698. The game's own editor marker is a hidden mesh (2026-12-01, plan/261126-1044/C14, extends TOOL-0672)

Rule: `tools/mods/names.py#HIDDEN_MESHES` lists the base game's `editormarker.nif`, so an `unseen:` record of it may stand in a cell. The path counts whole: a mesh of that name in another folder is not listed.

Why: it passes TOOL-0672's test, and only OpenCS shows markers.

Rejected: translating script-only names no player can hover; matching any mesh named "editormarker*" (no file proof covers it).

## TOOL-0699. A workflow's dry run has three ends and its own log (2026-12-01, extends TOOL-0345)

Rule: In `.claude/workflows/translate-batches.js` a writer and a verifier wait for their dry run to exit before they answer, and log it beside their own chunk. A verifier reports it `passed`, `failed` or `unfinished`; the totals list the failed and the unfinished apart.

Why: a verifier answered mid-run and miscounted its chunk; agents overwrote a shared log.

Rejected: rerunning an unfinished dry run in the workflow (`just run finish` does it anyway).

## TOOL-0700. `just ctx` takes several records and reads a current build's report (2026-12-01, extends TOOL-0588, TOOL-0685)

Rule: `just ctx <type> <id> [<type> <id>]...` reads the layer once. On a mod layer it shows the last build's strings report while the build's record holds (`tools/mods/strings.py#current`), else a fresh run's.

Why: One line took about 50 s of CPU, mostly repeated work.

Rejected: a new cache or index, which the build's record already is; remembering that a dump matched its pin.

## TOOL-0701. A check holds a large mod's world once or not at all (2026-12-01, extends TOOL-0700, TOOL-0683)

Rule: Checks that skip references, path grid points and land pass `world=False`; reading an omitted field then raises. Other checks share world records through `tools/mods/source.py#held`. The runner caps the total `weight` of concurrent checks at half the machine's memory.

Why: Concurrent checks each parsing Mainland's 666 MB dump used too much memory.

Rejected: parsing Mainland in the loader, which the build rewrites mid-run; a disk cache; weights alone, which slow the set.

## TOOL-0702. `just run finish` records the tokens a run spent (2026-12-01, plan/261126-1044/C17, extends TOOL-0345)

Rule: `finish` writes tmp/runs/<name>.tokens.tsv from the stored workflow transcripts (`tools/runs/tokens.py`), per phase, chunk and model, each token class priced apart. Never add or compare a workflow's `totalTokens`.

Why: Cache reads dominate the cost, so one sum across classes hides it.

Rejected: one price for all classes.

## TOOL-0703. A mod layer's dialogue batch is chosen by journal and topic (2026-12-01, plan/261126-1044/C17, extends TOOL-0660, TOOL-0668)

Rule: `batch extract`, `strings list`, `strings units` and `just run prepare` take a mod layer's repeatable `--journal` and `--topic` by English id; `units` and `prepare` take `--chunk`. Each record has a group (its selector) and a block (its journal or topic). A chunk cuts a group it cannot hold between blocks, a block between records, never a line from its literals (`tools/mods/batch.py#runs`).

Why: A large quest can be one group no chunk holds.

Rejected: filters alone: some lines reach their quest only by result script.

## TOOL-0704. A mod layer's line carries its context, and the chunk its shared part (2026-12-01, plan/261126-1044/C17, extends TOOL-0327, TOOL-0548)

Rule: A mod layer's DialogueInfo item carries its line's context and neighbours' keys; a literal, its line's key (`tools/mods/line_context.py`). `<chunk>.context.json` holds each shared journal, speaker and line once. `links.english` uses linkmap's resolver (`tools/links/linkmap.py#EnglishLinks`). A draft's audience reads its placed plugin; core items keep their shape.

Why: Writers ran `just ctx` per line, and each turn's cache reads dominate a run's cost.

Rejected: full neighbours and journals per item; the raw record; a separate resolver.

## TOOL-0705. A dispute names one item of its chunk (2026-12-01, extends TOOL-0345, TOOL-0429)

Rule: A dispute carries the item's `field`, `topic` and, for a literal, `english`, so `finish` matches it to that item (`tools/runs/run_loop.py#disputed_items`). An id-only dispute covers the item whose writer's text it quotes, else every item of the id. A disputed label decided otherwise still sets its line's verdict aside.

Why: Literals share their line's id, and an INFO id can sit in two topics.

Rejected: ignoring literals, which lets a verdict stand on labels it never judged; the new fields alone: stored journals lack them.

## TOOL-0706. A run's verdicts on a mod layer wait for its build (2026-12-01, extends TOOL-0429)

Rule: `player_sex_review run` on a mod layer rebuilds stale records first (`tools/voice/rebuild.py#rebuild`) and hashes each line as built. A line built with another text than the run's takes no verdict and is named. The dry run rebuilds nothing, so its counts are estimates.

Why: The old build kept English Choice labels, so menu lines hashed stale.

Rejected: laying the run's literals over the old script, which misreads older, twin and partner literals.

## TOOL-0747. Every player-sex verdict and scan reads a current mod build (2026-12-09, extends TOOL-0706)

Rule: `player_sex_review` (every command but a dry run) and `player_sex_scan` first rebuild a mod layer's stale records (`tools/checks/player_sex_review.py#current_build`), so a row hashes the text the scan compares.

Why: Otherwise agents had to run `just build <layer>` before each verdict.

Rejected: hashing the store's text, which misses what the build changes; refusing a stale build, which keeps the manual step.

## TOOL-0707. A verdict on a script literal is its line's (2026-12-01, extends TOOL-0429, TOOL-0705)

Rule: `tools/runs/run_loop.py#verdict_lines` counts a mod layer's `:literal` verdicts for their line: a twin on one item beats a none on another, and two different twins set the line aside. A run that edits only a line's labels lists the line. The workflow asks for a verdict on every item.

Why: A label's twin was lost under its text's none.

Rejected: setting a line aside when a none meets a twin: they judge different items.

## TOOL-0708. A noted dispute quotes the writer's text (2026-12-01, extends TOOL-0705)

Rule: A noted dispute (`tools/runs/run_loop.py#noted_disputes`) carries the writer's `.out.json` text as `es_writer`; its line's verdict stands while that text is decided. A verifier who corrected such an item writes `judged` in its verdict. With neither, the verdict is set aside.

Why: Without `es_writer`, no noted dispute's verdict matched.

Rejected: taking the verified file's text as judged: the dispute review patches that file.

## TOOL-0709. A blocked chunk shows every failure of its dry run (2026-12-01, extends TOOL-0345)

Rule: `finish` prints each `FAIL` line and the closing count of a blocked chunk's dry run, without diffs. A dry run naming no failure crashed, so all its output is shown (`tools/runs/run_loop.py#failures`).

Why: Showing only the last lines hid failures.

Rejected: the whole output: diffs bury the failures.

## TOOL-0710. A mod layer's apply fails a link its Spanish drops (2026-12-01, extends TOOL-0325, TOOL-0704)

Rule: A mod layer's `batch apply` and dry run judge each spoken line by `linkmap check`'s rule 5 (`tools/links/linkmap.py#EnglishLinks.not_carried`), against the rows the batch leaves. A topic with no Spanish id yet is not owed.

Why: A new mod line has no row to break, so it passed apply with its link lost.

Rejected: reading the chunk's `links.english`, which goes stale; a warning, which no one must answer.

## TOOL-0711. A mod layer's apply reads its typography keep rows (2026-12-01, extends TOOL-0464)

Rule: A mod layer's `batch apply` and dry run drop each `typography` finding that a row of the layer's own `typography-keep` excuses, through the check's filter (`tools/checks/typography.py#unkept`).

Why: Apply and check must judge a line alike.

Rejected: a copy of the keep match, which would drift; ancestors' rows, which the check ignores too.

## TOOL-0712. A draft's declared row waits for its topic's answers (2026-12-01, extends TOOL-0652)

Rule: When a mod layer's ancestry holds a draft, `linkmap check` counts a declared row in use if the game with each draft's placed plugin (`tools/links/linkmap.py#draft_files`) reaches its link. Undeclared links read the built game.

Why: A draft build lacks untranslated lines, so rows written against them read as unreachable or stale.

Rejected: the whole check on the placed game, which flags links in lines no batch has reached.

## TOOL-0713. A word "journal" in quoted text names no journal (2026-12-01, plan/261126-1044/C17, extends TOOL-0703)

Rule: `tools/mods/quests.py#script_journals` reads journal commands and tests only outside quoted text: a Choice or MessageBox label saying "journal" names none.

Why: `Choice "[Hand over the journal.]"` named a journal `.]`, which fused unrelated quests into one group.

Rejected: dropping names the mod does not define, which hides the misread.

## TOOL-0714. A mod layer's dialogue has a unit plan (2026-12-01, plan/261126-1044/D8, extends TOOL-0703)

Rule: `tools/mods/units.py#plan` gives every mod line and journal entry one unit and block. A line's mod journals join one quest group. A line goes to its first journal, else to the first `SIGNALS` signal naming one group. Speaker alone ties nothing (owner); a global counts only if set by quest material alone. Others go to topic units. `strings list`, `strings units` and `run prepare` take `--unit` and `--part`.

Why: `--journal` missed journal-less lines.

Rejected: copying a shared line into each quest; joining on vanilla journals, which fuses every quest.

## TOOL-0715. A mod layer's unit plan proves its coverage (2026-12-01, plan/261126-1044/D8, extends TOOL-0714)

Rule: `tools/mods/units.py#partition` puts each visible string of the plan in exactly one part; `strings plan --check` fails on a string in no part or outside the mod. `strings units` by unit refuses a fault and a unit with a topic lacking a Spanish id (owner). It and `run prepare` prove each selected row lands in one chunk.

Why: Extraction must cover each selected string once.

Rejected: a precommit check: the source load alone takes 20 s; `mod-coverage` stays the release gate.

## TOOL-0716. A run by the unit plan proves its units finished (2026-12-01, plan/261126-1044/D8, extends TOOL-0715)

Rule: `just run prepare --unit` or `--part` records the run's units and whether it took all their chunks. `finish --apply` then runs `strings plan --finished` on them (`tools/runs/run_loop.py#finished`): a run that took every chunk fails if a unit still needs our Spanish, and a partial run only names what remains.

Why: Otherwise a lost item left no trace.

Rejected: a file of finished units: the store already says.

## TOOL-0717. A mod layer's new topic ids run as batches (2026-12-01, plan/261126-1044/C17, extends TOOL-0686)

Rule: `strings list --topics-unnamed` lists a mod layer's new topics with no Spanish id; `batch extract` makes each a `topics` item (`tools/mods/topic_ids.py`), and apply writes its topics.tsv row.

Why: The topic ids gate the dialogue pass.

Rejected: names rows (they name objects); counting the lines an id would paint (the owner ruled mod topics link only by markup).

## TOOL-0718. A mod layer's dialogue dry run tells a link to a topic with no id (2026-12-01, plan/261126-1044/C17, extends TOOL-0710)

Rule: A mod layer's `batch apply` notes, without failing, each topic with no Spanish id that a written line's English links (`tools/links/linkmap.py#EnglishLinks.unnamed`).

Why: Such a line fails `linkmap` once the topic is named; the note lets the writer word it for that.

Rejected: failing the line (nothing clears it until the topic is named).

## TOOL-0719. `run prepare` refuses a dialogue selection that needs an unnamed topic (2026-12-01, plan/261126-1044/C17, extends TOOL-0703)

Rule: `strings units`, which `just run prepare` runs, refuses a selection whose records need a topic with no Spanish id (`tools/mods/topic_ids.py#needed`).

Why: The owner ruled a quest group's lines wait until every topic they need has an id.

Rejected: extracting the rest of the group (it splits a quest); a warning (no one must answer it).

## TOOL-0721. A mod layer's `.mrk` is derived from its own topics (2026-12-01, extends TOOL-0635)

Rule: Unless the layer sets `[mod] plain_links = true`, the pack writes `<overlay stem>.mrk` beside the plugin from the layer's own `topics.tsv`, with the keyword `~<Spanish id>~` (`tools/links/markup.py#write`). The link tools read the ancestry's rows, first key winning.

Why: Derived rows cannot miss a topic the owner names.

Rejected: a hand-kept table (a second list of topics).

## TOOL-0722. The link tools seed a markup topic by its `.mrk` keyword (2026-12-01, extends TOOL-0721)

Rule: The link tools seed a topic by its `.mrk` keyword (`markup.keywords`), so a markup topic links only through `@form#`. `linkmap` fails a markup link row no marker carries, and a marker no row declares.

Why: Matching the id would pass a line that lost its marker.

Rejected: dropping markup topics from the trie (a marker would name nothing).

## TOOL-0723. A mod layer ships its own phrase forms; a markup topic's marker may sit in a journal (2026-12-01, extends TOOL-0635)

Rule: The pack writes a layer's own phrase forms to `<overlay stem>.top` (`tools/links/phrase_forms.py#write_own`). A markup topic's marker may sit in any line the engine parses; it needs a row only for a form other than the id in any A to Z case. A result script's MessageBox or Choice, voice lines, scripts and books stay `misplaced`.

Why: The engine reads `.top` only beside a loaded plugin; a message box shows markers raw.

Rejected: core's `.top` (it would ship rows for topics it lacks).

## TOOL-0724. A mod layer's batch names its markup links and checks their markers (2026-12-01, extends TOOL-0710)

Rule: A spoken item's `links` gains `markup`: each linked topic a mod layer defines, with the forms a marker may write (`tools/mods/batch.py#add_markup`). Apply fails a marker outside a spoken line or journal entry and, outside a female twin, one naming no markup topic (`marker_problems`).

Why: The writer must know which links take a marker.

## TOOL-0725. A mod layer's `.mrk` also keys its topics still without a Spanish id (2026-12-02, extends TOOL-0721)

Rule: `markup.rows` also keys each topic the layer's English mod adds that no ancestry `topics.tsv` names and no ancestor's English mod defines, by its English id, with the keyword `~<English id>~` (`tools/links/markup.py#unnamed`).

Why: Without a row, an unnamed topic matched plainly.

Rejected: waiting for every topic's row (each new topic reopens the gap).

## TOOL-0726. A topic id's case check looks past a leading English article (2026-12-02, extends TOOL-0717)

Rule: `tools/mods/topic_ids.py#form_problems` skips a leading lower-case "the", "a" or "an". On a lower-case id it refuses a Spanish capital, unless the Spanish starts with a word the English capitalizes past its first ("rogue Orlukh" -> "Orlukh renegados").

Why: The article forced "profesor" for "the Professor", against the owner's "Avenida" for "the Avenue".

Rejected: a list of proper names (the English capital marks one).

## TOOL-0728. A check that reads a pack's files waits for every pack it loads, and keys the `.mrk` (2026-12-02, extends TOOL-0588)

Rule: Each mod check in `tools/checks/runner.py#PACK_READERS` waits for the pack of every mod layer of its ancestry. `link-oracle`'s cache key holds each companion file by content (`tools/checks/link_oracle.py#companions`).

Why: A check read a `.mrk` before its pack rewrote it, and the trace-blind cache kept the false result.

Rejected: hashing only what `loads` names (`markup.rows` reads the English mod).

## TOOL-0729. Every worktree copies a made video from one shared cache (2026-12-02, extends TOOL-0601)

Rule: Worktrees share encoded videos, stems and the Demucs environment in `tools/layout.py#Tree.shared`, keyed by `tools/video/build.py#video_key`. Entries are written by rename under a lock and never changed. Nothing prunes the folder.

Why: Each new worktree otherwise re-encoded every video.

Rejected: sharing the main checkout's `out/` (its videos may lag their inputs); keying on the record alone (a new ffmpeg would pass).

## TOOL-0730. A topic one master ships twice folds by its DEV note (2026-12-02, extends TOOL-0488)

Rule: A Topic row with no Spanish id whose note reads `<DEV id>: <why>` takes the Spanish id of its master and kind's row citing that DEV id (`tools/links/topics.py#fold_targets`). `topics` fails a fold with no target or two.

Why: Core holds "pilgrimage" and its typo "pligrimage" once, as "peregrinaje".

Rejected: a second "pilgrimage -> peregrinaje" row (align would re-pair it).

## TOOL-0731. A mod layer's journal entry carries its markup links; a quest name none (2026-12-02, extends TOOL-0724)

Rule: A journal entry's batch item (`tools/mods/batch.py#journal_entry`) gets its English links' `markup`, with no speaker filter, but no rows. `marker_problems` fails a marker in a quest name.

Why: The owner ruled a journal entry marks the first mention of a markup topic it means, as a spoken line does; the engine shows a quest name raw.

## TOOL-0732. A real `apply-each` keeps no chunk's links, and a finish shows its progress (2026-12-02, extends TOOL-0690)

Rule: A mod layer's real `apply-each` keeps each judged chunk without its `links` (`tools/mods/batch.py#Session.apply`); `write_all` judges them again. `apply-each` and finish print `progress: ` lines to stderr.

Why: Kept links ran a large apply out of memory, with an empty log.

Rejected: writing each chunk once judged (none may be written if one fails).

## TOOL-0733. A mod layer's batch dry run holds a run's copies together and fails an unoffered marker (2026-12-02)

Rule: `apply-each` holds each file's copies against every file's and the layer's, by `twins` groups and `twins-keep` rows (`tools/mods/copies.py`). It fails a marker whose topic neither speaker nor quest offers (`tools/links/reach.py`), unless the record's note names `@form#`.

Why: One writer per chunk let copies drift and markers land on other quests' topics.

Rejected: a keep file for meant markers (a record note holds one record's reason).

## TOOL-0734. `load-order` merges a topic once per writer sequence; finish reads only its chunks' journals (2026-12-02, extends TOOL-0617)

Rule: (1) When no trimmed file's INFO joins an earlier file's topic or follows a DELETED DIAL, the replay merges each topic once per sequence of its writing files (`tools/checks/load_order.py#by_topic`); else each order whole. (2) finish parses only journals naming a chunk's stem (`tools/runs/run_loop.py#find_journals`).

Why: (1) Whole orders were slow. (2) Old runs' journals warned.

Rejected: sharing a sequence's merge with longer ones (9 GB peak).

## TOOL-0735. The batch copy gate groups by character and by sentence, and prints texts as stored (2026-12-04, extends TOOL-0733)

Rule: `tools/mods/copies.py` adds kind `character`, one English line under several speaker ids of one character, and kind `sentence`, one character's English sentence, buttons included, in lines whose English differs and whose sentences `sentence_pairs` pairs. Messages show texts as stored, markers included.

Why: Most review fixes were one character's sentence drift.

Rejected: name alone (sixteen speaking ids are "Guard"); pairing unequal sentence counts (a guess).

## TOOL-0736. The batch copy gate holds a quote to whoever says it, and prints each literal as stored (2026-12-04, extends TOOL-0735)

Rule: In `tools/mods/copies.py`, each sentence of an attributed quote (`quote_body`: "Simine says, '...'") joins the `sentence` group of every character who says it, unless it already reads as one of them.

Why: a MessageBox on one character's line may quote another.

Rejected: the character the attribution names (a first name, not an actor's).

## TOOL-0737. A mod layer's blank script literal needs no Spanish (2026-12-05)

Rule: `tools/mods/generate.py#script_text` keeps a literal with no visible text (a Say line's `" "` subtitle) as it stands, and makes no batch item of it.

Why: apply refuses a blank Spanish, so the item could never get its Spanish.

Rejected: a store entry per record (apply refuses it); dropping blank strings from `tools/tree/literals.py#line_literals` (pairing checks read it).

## TOOL-0738. A donor line with no donor verdict falls back to its own player-sex row (2026-12-05, extends TOOL-0424)

Rule: In a mod layer's scan (`tools/checks/player_sex_scan.py#mod_scan`), a line that plays its donors' Spanish takes their verdict, and its own row is stale. When the donors give none, its own row judges it if the row's hash is current.

Why: the hash covers the text the line plays.

## TOOL-0739. The batch copy gate holds one character's format twins, and a cast of four records (2026-12-08, extends TOOL-0735)

Rule: In `tools/mods/copies.py`, kind `character` also holds one character's lines whose English differs only in format across its speaker ids (`tools/checks/twin_drift.py#format_groups`). `SHARED_NAME` is 4: TR's largest one-person cast is four records; its smallest shared role, five ("Guard Captain").

Why: the gate passed format twins ("Tell you what, ..." against "Tell you what -- ...").

Rejected: name alone ("Guard").

## TOOL-0740. A term may name the Spanish wordings its accepted forms hide (2026-12-08)

Rule: A term's `matching.wrong_spanish_forms` lists wrong forms, each with a reason, that hold an accepted form as whole words. One in the Spanish where the term's English matches is a forward divergence (`tools/terms/glossary.py#analyze`). The store refuses one that hides no accepted form.

Why: a woman Factor is "factora", yet "la factor" passed, holding "factor".

Rejected: enforcing every `rejected` form (some reject only a capital); a reservation (the English does not change).

## TOOL-0741. The batch copy gate holds speakerless lines of one filter set across topics (2026-12-08, extends TOOL-0733)

Rule: In `tools/mods/copies.py`, kind `filter` holds speakerless lines across topics that share one English text and identical filters, slots aside (`voice_of`). Only a filter set that picks speakers counts: a race, class, faction, cell or Local variable. Its keep row's who is the filter set as printed.

Why: the gate compared speakerless lines within one topic only.

Rejected: filterless lines across topics (their topic is their context).

## TOOL-0744. A run's dry verdicts pass a female twin its apply makes (2026-12-09, extends TOOL-0706)

Rule: `player_sex_review run` passes an entry whose twin `<id>F` does not exist yet while its male line does (`tools/checks/player_sex_review.py#run_plan`). The rebuilt build must hold it after the apply.

Why: a mod layer emits a `split` row's twin only once it has text.

Rejected: dropping the twins from `run finish`'s list (nothing would prove they were built); a verdict row per twin (a PcSex line reads none).

## TOOL-0745. A build whose videos all hold starts no git (2026-12-09, extends TOOL-0729)

Rule: `tools/video/build.py#build` looks up the shared cache (`tools/layout.py#Tree.shared`), which runs `git rev-parse`, only when a video is not kept.

Why: `tools/checks/cache.py#SPAWNS` allows no git for `build`, so a build that starts git is never cached.

Rejected: allowing git for `build` in SPAWNS (a later git call would pass unseen).

## TOOL-0746. An apply deletes the descendants' `names` rows that now repeat its own (2026-12-09)

Rule: When `batch apply` writes a mod layer's `names` rows, it deletes, parents first, each descendant's row of a written key that now repeats its inherited value (`tools/mods/names.py#prune_below`). `python3 -m tools.mods.generate prune` deletes a layer's own repeats. Both use the build's test (`Names.repeats`), so apply and build cannot disagree.

Why: a repeated row fails the descendant's build.

## TOOL-0748. A mod twin's batch item carries its male line's verdict (2026-12-09)

Rule: A mod layer's `batch extract` flags each female twin's item with its male line's `player-sex:verdict:` flag, as core does (`tools/mods/batch.py#add_verdicts`). It takes the layer's row for the male line, else an ancestor's, at the line's current hash only.

Why: a one-off script matched rows by id alone, ignoring topic, plugin and hash.

Rejected: the scan's candidates (they hold no verdict for a split male line).

## TOOL-0749. An own split's twin plays a feminine clip the parent publishes (2026-12-09, extends TOOL-0546)

Rule: A layer's own `split` twin plays its line's sound path plus F when that clip exists, the parent's Spanish one or the layer's own (`tools/mods/generate.py#Generator.own_split`). On the parent's clip it says that clip's words (`Generator.voice`); on its own clip its text stays ours.

Why: these twins played the male clip to women.

Rejected: the male clip under a feminine subtitle (audio and text disagree).

## TOOL-0750. A twin's item that only copies its male line is prewritten (2026-12-09)

Rule: A mod layer's extract answers a female twin's item with its male line's Spanish when the verdict changes nothing in it (`tools/mods/batch.py#copy_only`, by core's `tools/checks/player_sex_scan.py#report_rows`). Those items go in their own chunks listed as `prewritten`, so only verifiers read them.

Why: most twin items hold no verdict word.

Rejected: a regex list of gendered words (the verdict names what changes); a skip flag in mixed chunks (the writer still reads them).

## TOOL-0751. Check output shows each count's change since HEAD (2026-12-09)

Rule: A check run prints each changed count (`48 (+4 since HEAD)`) and the new and fixed findings (`tools/checks/since.py`). The baseline is the layer's newest receipt at HEAD's tree, else the nearest first-parent ancestor's.

Why: new findings were hard to pick out of old receipts.

Rejected: a committed per-layer counts file (`just precommit` would rewrite the tree it checks).

## TOOL-0752. A check run reads a snapshot of the tree as it began (2026-12-09)

Rule: `just check` and `just check-quick` run in a free worktree under `tmp/check-trees/` holding the checkout's git tree (`tools/checks/runner.py#run_in_snapshot`). `tmp`, `out` and `references` link back to the checkout. Build records, check entries and external tools' inputs keep paths relative (tools/build/inputs.py#relative): an absolute one would check a previous slot. The receipt names the checkout as its root.

Why: an edit during a run neither fails it nor enters it.

Rejected: rerunning affected checks (a mixed tree); a copy per run (slow).

## TOOL-0753. A mod layer's literal item carries the parent's literals of its English (2026-12-09)

Rule: A script literal's batch item lists in `twins` the parent's literals of the same English (`tools/checks/twin_drift.py#parent_literal_pairs`): one per Spanish wording, most common first (`tools/mods/batch.py#literal_twins_of`).

Why: the `twins` check holds a mod literal to core's by its English.

Rejected: one twin per record (a common button would flood it).

## TOOL-0754. A script's text is in a mod chunk's sidecar once (2026-12-09)

Rule: A mod layer's Script literal item names only the script in `context.source`. The chunk's sidecar `<chunk>.context.json` holds each script's English once, under `scripts` (`tools/mods/batch.py#script_shared`), and the byte budget counts it once.

Why: a script copied into each literal item bloated the chunks.

Rejected: a cut of the script around the literal (a writer needs the branches leading to a MessageBox).

## TOOL-0755. A mod layer's chunks can be cut by English words (2026-12-09, extends TOOL-0660)

Rule: `just run prepare --words N` cuts a mod layer's chunks at N English words in place of the byte budget, still at most `--chunk` items (`tools/mods/batch.py#packed`). An item over N words is a chunk alone.

Why: a writer's load is its words.

Rejected: a word budget on top of the byte budget (bytes would bind first).

## TOOL-0756. A mod layer's book item carries its title (2026-12-09)

Rule: A mod layer's Book text item has `context.name`: the English name and the Spanish the build shows (`tools/mods/batch.py#book_name`).

Why: `context_of` drops text fields, so writers could not match the text's heading to the Spanish name.

Rejected: the name in `context.source` (it shows the English alone).

## TOOL-0757. A mod layer's books of one English text are one batch item (2026-12-09, extends TOOL-0659)

Rule: A mod layer's extract gives each English Book text one item, listing its other records in `meta.copies` (`tools/mods/batch.py#add_copy`); apply and the copy gate write the answer to each.

Why: nothing held repeated texts' Spanish together.

Rejected: grouping by words (`twin_key`), which joins texts of different layout; a `names`-like item type (a book text has no table row).

## TOOL-0758. A mod layer's books of one English text read one way (2026-12-09, extends TOOL-0733)

Rule: `twins` fails when a mod layer's Book text and a same-English one (spaces collapsed) in it or its mod ancestors differ in Spanish (`tools/checks/twin_drift.py#book_groups`). A keep row of kind `book`, who `any`, accepts a group.

Why: two books of one text could take two Spanish texts.

Rejected: a parallel check and keep file (`twins` already groups by English and excuses by kind).

## TOOL-0759. A mod layer's run can take a list of records (2026-12-09)

Rule: `strings list`, `units` and `just run prepare` take `--ids FILE`, one `id` or `Type:id` a line, and keep only those records, on top of the other selectors (`tools/mods/strings.py#read_ids`). An empty list is refused.

Why: a held run could not be re-run on a hand-picked set.

Rejected: an `--id` flag per record (hundreds on one line).

## TOOL-0760. The tree a run hashes keeps git's racy-entry rule (2026-12-09, extends TOOL-0752)

Rule: `worktree_tree` stages into an index copy that keeps the index's mtime (`tools/checks/runner.py#worktree_tree`).

Why: with a fresh mtime, git trusts stat data for a same-size edit made in the index's second.

Rejected: hashing every tracked file (reads the whole tree each run); `update-index --really-refresh` (it still trusts matching stat data).

## TOOL-0761. Command-line batch dry runs take one of a few slots (2026-12-09)

Rule: a command-line `batch apply --dry-run` first takes one of `TES3ES_DRY_RUN_SLOTS` flock slots, shared by every worktree (`tools/edit/slots.py`). A real apply and `apply-each` take none.

Why: 16 parallel dry runs, each loading a mod layer, took up to 18 minutes.

Rejected: a warm layer server (another process to keep current); dropping the verifiers' dry run (they lose early feedback); a lock in `just run finish` (it must not wait behind verifiers).

## TOOL-0763. `player_sex unsplit` undoes a mod layer's own splits (2026-12-09)

Rule: on a mod layer, `player_sex unsplit` deletes each named line's `split` row and its twin's record, refusing the whole list if an id has no such row (`tools/checks/player_sex.py#mod_unsplit_rows`).

Why: `just run finish` names it as a mod run's next step.

Rejected: undoing a parent's or donor's split (that needs an `unsplit` row and a DEV entry, a decision).

## TOOL-0764. The speaker test reads the game's NPCs, creatures and cells (2026-12-09)

Rule: `tools/links/topic_collisions.py#compatible` applies `Filter::testActor`: a creature's id matches only itself; a named NPC must pass the other side's filters; two speakerless sides need one NPC passing both. An NPC a script can RaiseRank passes every rank filter. `#calls` must use the target search's command patterns.

Why: reading empty filters as "any" linked lines no speaker says.

Rejected: the record's rank alone (ajiraScript RaiseRanks); the plugins' scripts alone (they omit unchanged ones).

## TOOL-0765. `linkmap prune` deletes the rows no game needs (2026-12-09)

Rule: a row is unreachable or stale only if neither the layer's game nor a mod below whose pin can change dialogue or speakers needs it (`tools/links/linkmap.py#needless`). A row on lines no modelled actor can say is never a finding and never deleted. A mod layer's check judges only its own rows; `python3 -m tools.links.linkmap prune --layer L` applies the check's rule.

Why: a child game can make a parent's link.

Rejected: reseeding (loses notes).

## TOOL-0766. A mod parent's carried twins count as its sex copies (2026-12-09, extends TOOL-0574)

Rule: a mod layer reads its mod parent's sex copies in engine order (`tools/mods/renames.py#carried_in_place`, `#after`), so a twin carried before its moved line still counts.

Why: TD writes a moved split line's twin first, with the line's prev_id.

Rejected: writing the twin after its line (the engine would leave it behind); judging copies by id alone (a twin is one by place and filters).

## TOOL-0767. The split-topic speaker test reads a line's speaker cell (2026-12-09, extends TOOL-0646)

Rule: the speaker test gives a line with a speaker cell only NPCs placed in a cell whose name starts with it, case aside; an unnamed exterior uses its region name (`tools/mods/split_topics.py#placements`). An NPC placed nowhere, in a cell it cannot name, or movable by a script passes anywhere.

Why: a Narsis-only line got a Mournhold speaker.

Rejected: a speakerless line's result moving all it passes (one AiTravel frees every NPC).

## TOOL-0768. `just digest` fails an unnumbered entry token (2026-12-09, extends TOOL-0448)

Rule: `just digest` fails on a `DEC-` or `TOOL-` token whose number is letters in DECISIONS.md, TOOLING.md or DIGEST.md, outside history notes (`tools/checks/digest_check.py#placeholders`). The heading template `NNNN` passes.

Why: a branch writes four X until the orchestrator gives a number.

Rejected: leaving them to `just cites` (a branch that runs only `just digest` lands them).

## TOOL-0770. The variety rules pass the Tamriel layers' plain nouns and verbs (2026-12-10)

Rule: a variety rule skips a form its neighbours show is neutral: bare "sed" and "id" before a noun-only word (`tools/checks/variety.py#AMBIG_NOUN`), and what a `variety-lexicon.tsv` row's note excludes. `tests/test_variety.py#FalsePositiveTests` pairs each with a peninsular use that still hits. A row with `archaic` as replacement and no register fails to load.

Why: a report that never empties hides new hits.

Rejected: keep rows (they are for the archaic register).

## TOOL-0771. A row loses its protection only on what the records prove (2026-12-09, extends TOOL-0765)

Rule: `tools/links/topic_collisions.py#Actors.can_say` lifts a row's unjudged protection only for a placed actor, at its record's rank, that passes every filter picking the speaker. A longer topic hides a shorter one only when every NPC always answers it (`tools/links/topic_graph.py#Side.possible`). A child line that loses a parent row's link is the child check's finding.

Why: impossible filters proved speakers; rows died for rivals the speaker cannot answer.

Rejected: ignoring such filters (it removes protection); all-topic overlaps.

## TOOL-0772. Typography skips web addresses; book twins drop carriage returns (2026-12-10, extends TOOL-0464, TOOL-0758)

Rule: `typography` blanks each `http(s)://` address for its word, digit and punctuation rules (`tools/checks/typography.py#unlinked`); invisible-character, quote and English-paired rules read it whole. `twins` book groups drop carriage returns, as OpenMW does in books.

Why: addresses broke `numbers` and `marks`.

Rejected: blanking addresses for every rule (an invisible character breaks a link); collapsing Spanish whitespace (a book renders "\n" and double spaces).

## TOOL-0773. A variety hit the record's English holds is not Spanish (2026-12-10, extends TOOL-0770)

Rule: `variety` drops a hit whose word, whole and same case, occurs in the record's English at least as often as in its Spanish; "tío" counts "uncle" (`tools/checks/variety.py#untranslated`).

Why: names and foreign text fool any rule on the Spanish alone (owner's decision).

Rejected: skipping on any occurrence in the English (it hides a peninsular "Vale" beside the place "Vale"); a capitalised-word rule (it misses the names records).

## TOOL-0774. A mod's Lua catalogs join its pin, and the build checks the Spanish against them (2026-12-10, extends TOOL-0480)

Rule: a mod layer's pin lists each other English file it translates, with its sha256 (`pin --with`). The build fails when an `l10n/<Context>/es.yaml` is missing, unpinned or disagrees with the pinned `en.yaml`, drafts included (`tools/mods/catalogs.py`).

Why: a mod release may change only these files, and a bad catalog drops its whole context to English.

Rejected: OpenMW's `l10n` check (its English holds no mod context); copying the English into the layer.

## TOOL-0775. A set's folder warns in game on a wrong pin, partner or order (2026-12-10, extends TOOL-0774)

Rule: the head of a set outside the bundle ships a Lua menu script (`tools/mods/guard.py`) once it holds the warning's text, an l10n context of its own; every head shares one copy of the scripts and one popup. It warns when a member's English file differs from its pin, a member's English plugin loads without its Spanish one, or Spanish plugins break the install's order.

Why: two TR releases' Mainland differ only in header text.

Rejected: a record value as marker (the overlay restates it); hashing whole plugins in Lua (Mainland is 245 MB).

## TOOL-0776. A set head's run builds its set's erratas; a rider may ride a mod layer outside the bundle (2026-12-10, extends TOOL-0647, TOOL-0620)

Rule: the head of a set outside the bundle builds and checks its members' erratas, and core's and the bundle's, which its `load-order` replays (`tools/build/errata.py#errata_layers`). An `in_parent` layer may sit on such a set's mod layer: it ships switched off there, listed at `@OPTIONAL@` (`tools/mods/release.py#assemble`).

Why: core's run saw only the bundle's erratas, so a TR zip shipped none.

Rejected: TR erratas in core's run, which C5 keeps out.

## TOOL-0777. A key that meets the mod store's maps folds as the engine does (2026-12-10, extends TOOL-0640, TOOL-0642)

Rule: a tool that looks an id or topic up in a map the mod store keys folds it with tools/tree/fold.py#engine_fold, never `str.lower`. A join with align's keys keeps `str.lower` on both sides.

Why: `str.lower` turns "Torre de Ébano" into "torre de ébano", which misses the map's "torre de Ébano".

## TOOL-0778. A mod layer's ratchet holds its own checks in its set's run (2026-12-10, extends TOOL-0087, TOOL-0771)

Rule: a run reads the ratchet files of its layer and of its set's mod layers below it (`tools/checks/runner.py#ratchet_files`). A mod layer's file names its own checks bare; `just ratchet` rewrites every such file. A ratchet lifts no gate.

Why: the owner wants TR link counts only to fall, and draft-layer checks gate nothing.

Rejected: one file at the set's head (`just check tamriel-rebuilt` would not read it).

## TOOL-0780. `voice-text` counts a bracketed description as a cry (2026-12-10, extends TOOL-0543)

Rule: a line made only of cry words and bracketed descriptions ("[Gruñe]", "¡Agh! [Tose]") is a written cry (`tools/checks/voice_text.py#is_cry`). Lines on one sound path that all write cries may differ, and a voice run leaves them out.

Why: no take is made of a cry, and each copy follows its own English.

Rejected: a `voice-text-keep` row per clip (kept for mismatches the owner hears); one spelling per clip (it would subtitle a growl with unwritten words).

## TOOL-0781. `linkmap-learnable` passes an AddTopic dead in its English record too (2026-12-10, extends TOOL-0629)

Rule: `dead-addtopic` skips an AddTopic whose id no English topic has, when the same line's or script's English record names it too (`tools/links/linkmap.py#dead_in_english`). An id only the Spanish writes is still reported.

Why: the check allows no keep row, so the English mod's slip failed a layer.

Rejected: rewriting the AddTopic to a live id (a logic change the English does not make).

## TOOL-0783. A `speaker-split` row splits a parent line by speaker sex in the mod layer (2026-12-10, extends TOOL-0485)

Rule: a `speaker-split` row of a mod layer's `overrides.tsv` names a parent line the mod does not write, pinned to the parent's record (`tools/mods/overrides.py#line_fingerprint`). The plugin writes it under its id filtered Male, then a Female copy `<id>W` with the layer's Spanish (`tools/mods/generate.py#Generator.speaker_splits`).

Why: TR's female Apothecaries and Assassins reach core's "Soy apotecario" and "Soy asesino" (owner); core must stay untouched.

Rejected: a keep row (the words are hers); the `F` suffix, which the Male line may need.

## TOOL-0779. Spell passes a name the English holds and en_US rejects (2026-12-10, extends TOOL-0773)

Rule: on a mod layer, `spell` and `spell-batch` pass a word es_ES rejects when the layer's English holds it and en_US rejects it too (`tools/checks/spell.py#kept_names`). Core keeps its word-list rows.

Why: most of the Tamriel layers' unknown words were mod names.

Rejected: word-list rows for each name; a capitalized-word rule (passes "Guild", misses "devahr"); the record's own English (a female twin has none).

## TOOL-0782. Spell passes a verb with attached pronouns whose accent is right (2026-12-10, extends TOOL-0779)

Rule: on every layer, `spell` and `spell-batch` pass a verb form es_ES knows plus one or two pronouns, accented exactly where the stress rules put one (`tools/checks/enclitic.py`). Uncertain forms and diminutives stay word-list rows.

Why: owner-approved; hunspell attaches pronouns to only some verbs ("dámelo" passes, "vigilarla" fails).

Rejected: any known word plus pronouns ("dose", "Tirele").

## TOOL-0784. `load-order` holds a cell to its English mod's name and passes a RefNum the mod doubles (2026-12-10, extends TOOL-0636)

Rule: a cell a mod layer's source writes must be live under the name the last English plugin gives it (`tools/checks/load_order.py#world_problems`). A RefNum live in two cells passes where the English mod places it in both.

Why: the engine takes the later cell name, and the English mod doubles the reference.

## TOOL-0785. `load-order` holds a set's lines to the English game's order (2026-12-10, extends TOOL-0491)

Rule: each mod layer's live lines, replayed after the layers before it, hold the English game's order: English masters, then the chain's English mods in load order (`tools/checks/load_order.py#english_orders`).

Why: a mod moves vanilla lines in English too, so a target built on core alone flagged right orders.

## TOOL-0786. `twins` holds a copy left whole only to what the halves of a split share (2026-12-10, extends TOOL-0453)

Rule: when some copies of one English line are split by speaker or player sex and others are not, a whole copy passes if it keeps every clause the halves share and at least their sentence count, and, where they share no clause, their opening and closing words (`tools/checks/twin_drift.py#holds_shared`).

Why: a whole copy must word its sex part neutrally.

Rejected: passing any whole copy (it hid real drift).

## TOOL-0787. `twins` reads an added line's English by its own topic (2026-12-10, extends TOOL-0453)

Rule: a line the parent lacks takes the English of its id in the English topic its Spanish topic renames, else the first line of that id (`tools/checks/twin_drift.py#english_of_added`). An id reused across topics takes no part in a sex split.

Why: Tamriel Rebuilt reuses info ids across topics.

## TOOL-0796. A frame group reads each line's own text, not its id's (2026-12-10, extends TOOL-0787)

Rule: `tools/checks/twin_drift.py#collect` keeps each frame line's text by group, variant and id (`Lines`), so a reused id reads only its own topic's line.

Why: keyed by id alone, a group counted another topic's English.

Rejected: keying by (topic, id), which still mixes lines when one speaker says a reused id in two topics.

## TOOL-0792. The build keeps a BSA its note vouches for (2026-12-10)

Rule: `just bsa` packs again only when the note beside the archive (`tools/build/bsa.py#NOTE`) no longer matches the packed files' working-tree bytes, the packing code or the archive.

Why: owner-approved; every core build repacked an identical archive.

Rejected: a `git ls-files -s` key (misses unstaged edits); file times (a replacement can keep its time); a fixed stage folder (the runner hashes it).

## TOOL-0790. A quick run reuses the unit tests' passing result under a declared key (2026-12-10, reverses part of TOOL-0688)

Rule: `just check-quick` (so `just precommit`) reuses the unit tests' last passing result while their key holds (`tools/checks/cache.py#unit_inputs`); `just check` always runs them. Real tables are checked by `lint` and `characters`, not unit tests.

Why: the owner's decision; the slow tests ended most core runs.

Rejected: always running them (a release's full run proves them); tracing them (their programs read out of sight).

## TOOL-0788. The speaker tests key their answers on exactly what they read (2026-12-10, extends TOOL-0771)

Rule: speech and reachability key each speaker on exactly the filters it reads, missing ones as empty (`tools/links/topic_collisions.py#sayer_key`). Every NPC gets a plain response without actor filters. A named opener shadows only that actor; an unnamed one can cover named NPCs by class or other filters (`tools/links/topic_graph.py#Openers`).

Why: identical speaker filters give identical answers.

Rejected: merging INFOs (loses replacements and player conditions).

## TOOL-0789. A build dumps each mod's source before its chains start (2026-12-10, extends TOOL-0582)

Rule: a build entry that packs dumps each layer's missing source, one at a time, before its chains start (`tools/mods/source.py#dump_each`). The voice tools' rebuild packs nothing, so its `mod-source` still dumps inside the chain.

Why: in a cold worktree the dump came after the shared start, so the pack's seal failed.

Rejected: sealing the pack with the records chain's traces (wrong chain's reads); a start per chain in `just build` (TOOL-0582 shares one on purpose).

## TOOL-0791. A mod source's checked records are kept by pin, dump and code (2026-12-10, extends TOOL-0594)

Rule: a load that checks a mod's records against its pin caches them, keyed by hashes of pin, dump and code (`tools/mods/source.py#kept_source`); an entry serves only when all keys and its body's digest match.

Why: the owner's decision; each Tamriel_Data run parsed TR's 666 MB dump about 38 times.

Rejected: one file per layer rewritten on a miss (readers could see mixed keys); a hand-bumped code version (a missed bump serves stale records).

## TOOL-0794. A layer's `linkmap` reads what each game below it wrote while its record holds (2026-12-10, extends TOOL-0765)

Rule: a speaking mod layer's `linkmap check` saves its game's view of the rows in `tmp/<layer>/linkmap/below.json`. A parent's check reuses the file while its traced seal holds, else builds that game (`tools/links/linkmap.py#needed_below`). A `linkmap` job waits for those below its layer, and runs even if one failed.

Why: owner's choice; without it core rebuilt all 13 games (354 s, not 17 s).

Rejected: the check cache's entry as key (no hand run has one).

## TOOL-0797. The aligned table names a Spanish source relative to the tree's root (2026-12-10, extends TOOL-0794)

Rule: `align` writes each `es_sources` path inside the tree relative to its root (`tools/tree/aligned.py#portable`); readers join it to their own tree's root. `en_sources` keep the checkout's `tmp/en` paths.

Why: owner's decision. A check run aligns in its own tree copy, so absolute paths kept any sealed `below.json` from holding.

Rejected: adding the Tamriel builds to core's run (owner's choice; heavier runs); resolving a relative path against the current directory (a run's directory is not its tree's root).

## TOOL-0793. `load-order` merges a topic's shared writer prefix once and scans references once (2026-12-10, extends TOOL-0734)

Rule: `tools/checks/load_order.py#topic_states` merges a topic's shared writer prefix once and branches with `Merge.copy`. It keeps an explicit stack, since a closure cycle would retain every state while collection is off. It skips permutations when a required master has a unique name and falls in a later gap (`#places`).

Why: it cut CPU time by up to a fifth.

Rejected: keeping every prefix's merge (memory).

## TOOL-0795. Spell skips identifiers and script variables, and reads the cell table's English (2026-12-10, extends TOOL-0779)

Rule: `spell` and `spell-batch` skip a word with a digit or an underscore in it, taken whole ("T_Glob_Bank_All"), and a script's `^Variable` (`tools/checks/spell.py#tokens`). A mod layer's English vocabulary holds its cell-names table's English names, since the check reads the table's Spanish.

Why: the tokenizer split identifiers, so their parts were reported.

Rejected: word-list rows for identifier parts (they would pass English words anywhere).

## TOOL-0798. A layer's `linkmap` stops in one line when a game below it has no build (2026-12-10, extends TOOL-0794)

Rule: When a game below the checked layer needs a missing or stale
build, `tools/links/linkmap.py#game_below` stops the check with exit 2
and names `just build-records <layer>`. A broken product keeps its own
error.

Why: owner's decision; core's `linkmap` died in a traceback instead.

Rejected: skipping the game (`prune` would delete a row only it needs);
adding the Tamriel builds to core's run (owner's choice: every precommit
would rebuild Tamriel Rebuilt).

## TOOL-0799. A below record holds a verified module to its stat before import (2026-12-10, extends TOOL-0794)

Rule: `seal_check` holds a module verified by `tools/__init__.py#_ran_as_noted` to its stat before import (`tools.LOADED`); other files keep the read-time rule.

Why: no trace stamps `tools/__init__.py`'s read, so a fresh tree copy failed every seal.

Rejected: the change time alone (a coarse clock hides a same-tick edit); the stat for every module (stale byte code may run after a same-second, same-size edit).

## TOOL-0801. Markup tooling for core: one marker rule, a resolution gate, displayed links (2026-12-11, extends TOOL-0641)

Rule: on every layer, a marker sits in a spoken line or a journal entry and needs a `.top` row only for a form other than its topic's id in some A to Z case (`tools/links/phrase_forms.py#check`). `phrase-forms` also fails a marker that opens another topic in a supported load order, and a row clashing with a loaded layer's.

Rejected: a new check for the load-order failures (core's run builds no Tamriel layer).

## TOOL-0800. A unit test reads the real tree only through its declared key (2026-12-10, extends TOOL-0790)

Rule: a unit test that reads layer data runs on a fixture tree: in process under `layout.override`, or in a copy of the checkout (`tests/fixture_layers.py#checkout`). `tools/checks/cache.py#layer_files` names only the real files a test still reads.

Why: tests read real files the cache key missed.

Rejected: adding those files to the key (any record or keep edit would rerun the suite).

## TOOL-0802. `choice-period` holds each Choice button to its English end (2026-12-11, extends DEC-0454)

Rule: `choice-period` fails a Choice label that ends in a period its English lacks, or in no mark where its English has one. An ellipsis is no period; a doubled period is one. "Olvídalo." always keeps its period. On a mod layer it reads literals shown on a Choice line and on no other call of the same script. It gates at 0 on every layer.

Why: twin drift misses an error every copy shares.

Rejected: a keep file (no button needs one yet).

## TOOL-0804. Text-keyed verdicts hash the shown text (2026-12-11)

Rule: a player-sex verdict's hash, a note's pin and an audience keep row's Spanish read a dialogue line as the game shows it (`tools/tree/markers.py#shown_as`). The player-sex pair table stays on raw text, since a twin must follow its male line's markers.

Why: a verdict judges words, and a marker is not a word.

Rejected: refreshing the raw hashes in every marker commit (10,000 rows of churn).

## TOOL-0806. Typography, speaker-sex keep rows and twins-keep variants read shown text (2026-12-11)

Rule: typography reads a mod layer's line as the window draws it (`tools/checks/typography.py#mod_texts`). A speaker-sex or twins keep row matches as written or, for a hypertext line, with its markers as names (`tools/tree/keeps.py#ShownKeeps`); a Voice subtitle, literal or book matches only as written. Rows alike once shown are refused.

Why: TOOL-0804's reason: a marker is not a word.

Rejected: showing a twins group twice ("@@Hola##" shows as "@Hola#", then "Hola").

## TOOL-0808. Spell and typography read a quest name with its marks (2026-12-11)

Rule: `spell` and typography read a dialogue line through `tools/tree/markers.py#shown_as` with its kind and quest state, so a quest name and a Voice subtitle keep their marks. A mod layer's quest state comes from its last build.

Why: the journal shows a quest name verbatim.

Rejected: a quest state in the strings report (every mod layer must rebuild before its gates read it); keying by INFO id alone (a topic may reuse one).

## TOOL-0809. The link tools model the keyword switch; the accident kind is gone (2026-12-11, extends TOOL-0722)

Rule: With `tools/links/markup.py#TRANSLATION` on, each layer keys live topics as `~id~`, and link checks use the same rows. `links.tsv` holds `link`, `en-accident`, `en-drop` and a mod's `drop`. A replacement line inherits the original's rows; `seed` declares every Spanish link.

Why: a topic links only by a marker, written on purpose, so no Spanish link is an accident.

Rejected: matching plain words and filtering markup topics afterwards (a game the engine never plays).

## TOOL-0813. A marker for a child layer's topic may name nothing in the parent's game (2026-12-11, extends TOOL-0801)

Rule: `phrase-forms` passes a marker or `.top` row whose topic the layer's game lacks only when some supported load order adds a layer that declares a `link` row for that line and topic, and that order defines the topic (`tools/links/phrase_forms.py#conditional_targets`). Alias markers too. A deleted topic counts for none.

Why: DEC-0814 lets a line's owner mark a child's topic; OpenMW shows a marker naming no topic as plain text.

Rejected: passing any marker that opens its topic or nothing (hides typos).

## TOOL-0815. A process-wide cache of layer data keys by the tree (2026-12-11)

Rule: a process-wide cache of layer data keys by the tree it read (`tools/layout.py#tree`), not by layer name alone.

Why: the unit-test runner reuses workers, so a name-keyed cache leaked one test's fixture tree into later tests.

Rejected: clearing the cache in each overriding test (each new one must remember); a fresh process per test module (an interpreter start each).

## TOOL-0816. Glyphs reads a quest name and a Voice subtitle with their marks (2026-12-11, extends TOOL-0808)

Rule: `tools/checks/glyphs.py` reads a dialogue line as the game draws it, through `tools/tree/markers.py#shown_as` with its kind and quest state. Readers of aligned rows, which carry no kind, keep `markers.shown`: they compare words, and phrase-forms reports any marker in a quest name.

Why: glyphs missed a DEL byte drawn in a quest name or Voice subtitle.

Rejected: a kind and quest state in the aligned table (every reader and the cache would change).

## TOOL-0817. A source path inside a check tree reads as the reader's own (2026-12-11, extends TOOL-0797)

Rule: an absolute `es_sources` path inside a check run's copy of a tree (`tools/layout.py#SNAPSHOTS`) stands for the same tree-relative path in any tree (`tools/tree/aligned.py#located`).

Why: old tables hold such paths, and `just ctx` found no English for their lines.

Rejected: rebuilding the table in `just ctx` when a path looks foreign (a full align per lookup); matching rows by id alone in ctx (a record copied into two plugins needs its own source).

## TOOL-0819. A batch answers only for the link problems it makes (2026-12-11)

Rule: `tools/links/linkmap.py#check_rewrites` blames a batch only for link problems its text and rows add; the layer's `linkmap check` judges the rest.

Why: a batch sees one game, so it cannot apply `layer_findings`, which excuses rows a game below needs.

Rejected: `layer_findings` in the batch (minutes per apply); skipping `NO_RESPONSE` problems (a new unanswerable link must fail).

## TOOL-0821. `linkmap` owes an English link only where some actor may pass the line and an answer together (2026-12-11, extends TOOL-0764)

Rule: an owed English link (`tools/links/linkmap.py#english_links`) needs one actor that passes the line's and a response's Local and Not filters on one script and may stand in some cell, the next exterior included. It says no only on proof: an unrecorded, unplaced or movable actor may stand anywhere it can reach. A row's in-use test keeps the field test.

Why: many TR answers need locals or places vanilla speakers lack.

Rejected: `en-accident` rows (they call a missing speaker chance); `can_say` as is (it errs toward no speaker).

## TOOL-0822. A sense rule or required form may hold only beneath its term (2026-12-11, extends TOOL-0080)

Rule: an `excluded_english`, `names_only` or `scoped_required_english_forms` entry may name a `scope`, a layer beneath the term's. It then binds that layer and those below, and only that layer's lint judges it stale or absent. The store refuses a scope not beneath, or one an override between them would drop (`tools/terms/term_store.py#Store._check_scopes`).

Why: core's lint reads no mod text, so its rules for mod prose went stale.

Rejected: override copies (they drift).

## TOOL-0823. `typography` holds the Khajiit breeds to lower case (2026-12-11)

Rule: `breed` (`tools/checks/typography.py#breeds`) reports a capitalized word in `BREEDS` mid-sentence, and a capital "-Raht" anywhere. A quote starts a sentence only where a start stands before it, so 'como "Alfiq"' is caught.

Why: the owner ruled breeds common nouns, like demonyms (DEC-0030).

Rejected: a `lint` term (it folds case); reading every quote as a start, as `STARTS` does (passes 'como "Alfiq"').

## TOOL-0824. `typography` holds a Book series to its English numbering (2026-12-11)

Rule: `series` (`tools/checks/name_forms.py#series_problems`): a Book name ending in an English numbering keeps its numeral and ends as `english_numbering` says: bare stays bare, with a comma only where the English has one; v, v. or Vol. is ", vol. N"; Volume is ", volumen N"; Part, Chapter, Book, Act, Sermon or Entry goes in Spanish after a comma. A width rung ("vol.", "cap.") needs a `series` keep row naming its DEC-0025 list. Names sharing a Spanish stem, ancestors' included, take one word and comma.

Why: the owner's DEC-0157 (strict mirroring).

## TOOL-0825. `typography` fails single-quoted speech in books and lines (2026-12-11)

Rule: `single-quotes` (`tools/checks/typography.py#single_quoted`) reports a single-quoted span of four or more words in Book or DialogueInfo `text`, outside an open double quote. Script literals go unread: titles take single quotes.

Why: books use the raya for speech, lines straight double quotes (DEC-0049, DEC-0144).

Rejected: keep rows for pending books (keep rows mark no-fault findings).

## TOOL-0826. A mod twin reads its male line's English cell (2026-12-12, extends TOOL-0276)

Rule: `tools/links/linkmap.py#with_twins` sets a mod twin's empty `copy_of` to its male line's id, so `english_who` finds the male's English cell.

Why: the mod build gives a twin the male's predecessor as prev_id, so no twin read as a copy.

Rejected: reordering the build (the engine needs the order to keep a moved split together).

## TOOL-0828. `player-sex` fails a twin that rewords beyond its gendered words (2026-12-12)

Rule: an accepted female twin keeps its male line's %PC tags and sentence count, and adds or drops under three words beyond gender swaps, `twins-sex-words` rows and a capped rank or race tag allowance (`tools/checks/player_sex.py#divergence`). Straying more needs a "reworded:" note (`player-sex-pairs.tsv` row, mod twin `_note` or donor row); a stale one fails.

Why: a TR twin added a sentence addressed to the wrong person.

Rejected: a diff threshold with no tag allowance (most hits were required rewording).

## TOOL-0829. The DEC-0814 marker gate holds for a twin and for a mod layer's batch (2026-12-12, extends TOOL-0813)

Rule: a child's `link` row on a male line also declares its female twin and sex copies, in `phrase-forms`, batch apply and `linkmap` alike (`tools/links/phrase_forms.py#conditional_targets`). A mod layer's `batch apply` uses this gate; a mod copy takes its line's rows by `twin_of`.

Why: the gate matched rows by id, so it refused twins' and mod lines' declared markers.

Rejected: a `link` row per twin or copy (judged by the copy's speakers, so unreachable).

## TOOL-0830. A marker dead in every game that shows it fails (2026-12-12, extends TOOL-0765)

Rule: `linkmap check` rule 6 reports a marker whose topic no speaker of its line may see link, unless a game below links the same text (`tools/links/linkmap.py#marker_verdicts`). It skips markers naming no topic or their own topic, under a `link` row, or on lines no modelled actor says. Mod layers judge only their own texts. `keep/links-baseline.tsv` holds existing ones.

Why: a dead marker shows as plain text, and the owner ruled out stripping by one layer's view, which loses links PfP and TR owe.

## TOOL-0831. `linkmap learnable` counts an English line only where its topic's answerer may stand (2026-12-12, extends TOOL-0821)

Rule: `tools/links/linkmap.py#learnable` counts an English line only if one actor can say it and answer the topic, placement and Locals included. Every engine match counts, prefixes too. Placements keep every version of each actor reference across both languages and load orders.

Why: some TR topics are answered only in other towns.

Rejected: baseline rows (English never teaches those topics).

## TOOL-0832. The batch's reach check passes a marker the English owes (2026-12-12, extends TOOL-0733)

Rule: a mod batch dry run fails a marker reach refuses only when the line's English does not owe the topic either (`tools/links/linkmap.py#EnglishLinks.owed`).

Why: reach sees no speaker where a class (any Alchemist) or NPC ids answer, so it refused markers `not-carried` demands.

Rejected: a class rule in `reach.py` (a weaker copy of `Side.reaches`).

## TOOL-0833. `linkmap` rule M: a line marks each declared topic as often as its row's count says (2026-12-12)

Rule: a `link` row's `count` in links.tsv is the line's markers of the topic: empty for one, else at least 2. `linkmap check` reports as `miscounted` a line some speaker sees link that holds some but not that many (`tools/links/linkmap.py#marker_counts`). A line reads its own row before a sex sibling's. Batches set it in `links_new` "count".

Why: a count is a decision on the row, not a frozen build's.

Rejected: reusing `unreachable` (prune reads it as a row fault); counts derived from the English.

## TOOL-0834. `linkmap` rule 1 needs an actor whose records let it say the line and answer the topic (2026-12-12, extends TOOL-0821)

Rule: a `link` row is reachable only where some actor's records pass the Locals, on its script, and Not filters of the line and one response (`tools/links/linkmap.py#Tree.reached`); placement is not read. A core batch keeps the field test: its plugins lack most scripts.

Why: the field test passed rows whose answerers' scripts lack the line's Locals.

Rejected: full `Side.reaches` (placement fails thousands of core rows).

## TOOL-0835. An `en-accident` link teaches nothing; a draft holds its link and note counts at 0 (2026-12-12)

Rule: `linkmap learnable` counts no English link under an `en-accident` row as a learn path; `en-drop` links still count. `keep/links-baseline.tsv` holds dead markers only. A draft ratchets its `linkmap`, `linkmap-learnable` and `notes` counts at 0, like a live layer.

Why: the owner ruled TR's "amber" stays lost, and a ratchet at 0 lets no loss hide behind a repair.

Rejected: a learnable keep file (the `en-accident` row says it).

## TOOL-0836. A translation layer's run writes each game outside its set for its `linkmap`, all at once (2026-12-12, extends TOOL-0794)

Rule: core's run has a `<layer>:linkmap-below` job per mod layer whose `linkmap` is outside the run (`tools/checks/runner.py#below_jobs`); it only refreshes that game's `below.json`. Core's `linkmap` waits for them and runs even if one fails. No seal takes `below.json` or its record as an input. `tools/links/linkmap.py#game_below` skips exact spoken links, which only findings use.

Why: otherwise core's `linkmap` built the TR games in turn, for minutes.

Rejected: leaving TR out (core would prune rows TR needs); TR's full `linkmap` jobs in core's run (serial, and they gate on TR).

## TOOL-0837. A check waits for the build, and the build for `align` (2026-12-12)

Rule: core's `build` waits for `align`; checks outside `BESIDE_ALIGN` wait for both, a mod layer's for core's build too, and `phrase-forms` for every `mod-source` (`tools/checks/runner.py#after_of`). A check reading such an output unordered fails.

Why: an unordered read reruns every warm run.

Rejected: skipping unchanged writes (readers still see an unordered writer); a list of the build's readers (a new one races unseen).

## TOOL-0838. The English voice cache keys each dump by the file it resolves to (2026-12-12, extends TOOL-0542)

Rule: `tools/voice/ui/catalog.py#cached_english_sources` keys each dump by its resolved path. A mod layer's `voice-text` waits for core's `box-says`, which rewrites the shared cache when stale (`tools/checks/runner.py#after_of`).

Why: each tree reaches the shared tmp folder by its own link, so one cache got two keys.

Rejected: a key relative to the tree's root (a test's dumps sit outside any tree); `align` writing the cache (it would become an input of every mod's records).

## TOOL-0839. A missing input of a mod layer's chain stops its generator at once (2026-12-13)

Rule: a failed load of the chain (an ancestor's build, an English dump, a pinned mod) raises `tools/mods/renames.py#InputError`, which `tools/mods/generate.py#Generator.emit` turns into one `GenerateError`. Each cached map of `Maps` keeps its failure (`held_property`).

Why: otherwise each record reloads the missing input.

Rejected: building the ancestor on demand (a build is the caller's choice).

## TOOL-0842. `named-sex` holds a title before a name to that NPC's sex (2026-12-13)

Rule: on every layer, `tools/checks/named_sex.py` fails a title before a name whose NPC (by load order) has the other sex, an article that disagrees with its title, and, with no NPC, a title the English gives that name in the other sex. A shared word, a class or rank name and an `unseen:` row name nobody. An English title of the same sex for that person, or the same DEC-0013 loan, drops a finding. `named-sex-keep.tsv` rows pin the span.

Rejected: merging into `speaker-sex` (it skips books); single-word matches (usually wrong).

## TOOL-0843. `lint` reports a record's name in prose that its Spanish lacks (2026-12-13)

Rule: `lint` reports, without failing, a dialogue line or book whose English mentions a name its Spanish lacks in every form (`tools/terms/name_mentions.py`). Names come from English record names and `cell-names` rows by load order, not the term store; a mod layer also checks its ancestors' prose for names only it gives. `name-mentions-keep.tsv` holds sense and record rows, a record row pinned to the name's current Spanish.

Rejected: gating at once (lenient passes need review first).


## TOOL-0844. A run's plugin chain starts after `align`, and no trace holds the English parse cache (2026-12-13, extends TOOL-0789)

Rule: the check runner's plugin chain (core's `build` and each pack) starts with its first job, after `align` (`tools/checks/runner.py#Rebuild.jobs`); the records' chain starts at launch. No trace holds the English parse cache (TOOL-0855).

Why: `align` writes the dumps mid-run, which broke every pack's seal.

Rejected: sealing the pack with `align`'s trace; retries.

## TOOL-0846. A snapshot links `tmp` and `out`, and a check whose below record cannot vouch runs again (2026-12-13, extends TOOL-0752, TOOL-0836)

Rule: `snapshot` makes the checkout's `tmp` and `out` when missing and replaces a snapshot's own folder there with the link (`tools/checks/runner.py#link_to`). A mod layer's saved check result is not reused when its below record cannot vouch (`runner.py#below_unsealed`).

Why: a private `out/` per snapshot broke every below seal, and the cache kept the results.

Rejected: a seal that ignores the root's listing (a new file there can be an input).

## TOOL-0847. `linkmap` rule J: a journal entry marks what its English entry links (2026-12-13, extends TOOL-0833)

Rule: `linkmap check` compares each live journal entry with its English (`tools/links/linkmap.py#check_journals`). A Spanish topic marked more often than its English topics link, prefix links included, is `undeclared` unless a noted `link` row gives the count. An English whole-word link with fewer markers of its Spanish ids is `not-carried` unless a noted `en-*` row excuses it. A child's `link` row, count held, declares a parent's marker (DEC-0814); no `*` row applies. `seed` keeps an entry's rows.

Rejected: a baseline of today's differences (keep files hold no faults or open work).

## TOOL-0848. A Topic response's marker of its own topic is `undeclared` (2026-12-13)

Rule: `linkmap check` reports a marker naming a Topic response's own topic `undeclared`, whatever the rows say (`tools/links/linkmap.py#SELF_ECHO`).

Why: plan D4 never marks a self-echo, yet OpenMW links it.

Rejected: letting a `link` row declare it (D4 rejects the highlight).

## TOOL-0849. A `link` row naming a dialogue declares a child's topic for that dialogue's line alone (2026-12-13, extends DEC-0814)

Rule: a `phrase_forms.conditional_targets` row that names the dialogue of a reused INFO id declares that dialogue's line alone (`tools/links/linkmap.py#Manifest.for_line`). A batch item with no `meta.topic` gets every row of its id.

Rejected: keying every row by dialogue (in `linkmap` a blank one covers every line of the id).

## TOOL-0851. `typography` rules `signed` and `or-two` (2026-12-13)

Rule: `signed` fails "Firmado," before a line break, a tag or a script literal's break; a Spanish signature takes a colon (`tools/checks/typography.py#SIGNED`). "otro/otra X o dos" (English "another X or two") is the `or-two` row of the `calque` table. A `typography-keep` row excuses a real exception.

Rejected: limiting `signed` to Book records (a letter in a script literal reads the same).

## TOOL-0852. `typography` rule `signature`: no hyphen before a signer (2026-12-14)

Rule: `signature` fails a single hyphen before a signature or a quote's source (`tools/checks/typography.py#signature_hyphens`). Write "—Name" (DEC-0313). A hyphen line next to another is a list item and passes, as do lower-case and colon-ended lines.

Rejected: folding it into `dashes` (a stutter's keep row would excuse a signature); reading only the last line (a letter can sign before its list).

## TOOL-0853. A check that reads what an unordered job writes fails the run (2026-12-14, extends TOOL-0837)

Rule: after the jobs end, `tools/checks/runner.py#races` fails any check, reused ones included, that read a file another job wrote without waiting for that job. It runs even when the cache is off. A rebuild step counts only as a writer: its seal guards its reads. `spell` keeps its dev-shell probe per layer and replaces it whole; a sibling's `voice-text` waits for the ones before it when no `box-says` writes their cache.

## TOOL-0854. A reader of a mod layer's build stops on a stale build (2026-12-14, extends TOOL-0578)

Rule: each reader of a mod layer's built products asks its build record first (`tools/mods/generate.py#current`) and raises `StaleBuild`, a `MissingBuild` naming `just build <layer>`. A process checks once, or once per `one_load` block, while the built records keep their status. A build step (`tools/build/lock.py#STEP`) reads unchecked: its chain's seal vouches. `linkmap` reads a game's `below.json` only while that game's build holds.

Rejected: a check in each caller (about 20 of them); rebuilding on demand (the caller's choice).

## TOOL-0855. No trace holds any dump's parse cache (2026-12-14, extends TOOL-0844)

Rule: no build or check trace holds a `.parsed` folder under the checkout's tmp, or a file in one (`tools/tree/english.py#is_cache`). An entry adds no input: its name is the sha256 of the dump bytes its reader hashes, and the trace records that read. Entries are written whole.

Rejected: a reader of the source dumps of its own (two caches of one rule); a wait between the layers' `lint` jobs.

## TOOL-0856. A failed open is a probe in both recorders, and a probe races as a read (2026-12-14, extends TOOL-0853)

Rule: opening a missing file to read is a probe that saw no file (`tools/checks/trace.py#Recorder.hook`), and `tools/checks/cache.py#manifest` takes a read file now missing as gone. A job that found no file, then wrote it, stores nothing. The key holds byte code found missing as read at the end. `runner.py#races` counts a probe or status read as a read, and no folder as a write (a `mkdir` may find it there). Owner's choice: accept another process writing different valid byte code between a check's fallback to source and the store.

## TOOL-0857. `cites` reads the tests' comments and docstrings (2026-12-14, extends TOOL-0448)

Rule: `cites` fails a dead or malformed token, four-X placeholders included, in each tracked test's comments and statement strings (`tools/checks/cites.py#prose`). Code, string literals and retired spellings pass; a deliberate token sits in a history note.

Rejected: reading tests whole (fixtures cite dead tokens on purpose).

## TOOL-0858. Each part says whether the player sees it, and `just changed` lists every shown one (2026-12-14, extends TOOL-0549)

Rule: every part in `tools/layout.py#PARTS` declares `shown`: `Shown(form)`, or `Unlisted(why)` when the player never sees its text or another part lists it; a part without one fails at import. `tools/edit/changed.py` lists every shown part through its `FORMS` reader and stops on a form with no reader.

Rejected: a hand list in `changed.py` tested against PARTS (two lists for one fact).

## TOOL-0859. Each cache's module tells the tracer which paths are its cache (2026-12-14, extends TOOL-0855)

Rule: `tools/checks/trace.py#ignored` asks each cache's module (`is_cache`) for its paths: its folder in this checkout's tmp (align's, in any tree's) and, in any tree's, the files only it writes. Such a module imports only `tools.repo` and `tools.build.inputs` (no shutil) of this repository, since the tracer imports it before its hook.

Rejected: importing `tools/mods/source.py` from the tracer (an import cycle).

## TOOL-0860. A build chain that found no file and then wrote it cannot vouch (2026-12-14, extends TOOL-0856)

Rule: a chain that found no file and then wrote it fails its seal (`tools/build/record.py#Sealer.files`), except for a part the build rewrites in place (`IN_PLACE`), tried first by the process that rewrote it.

Why: the record would hide that the step hung on the file's absence.

Rejected: no exception (a part rewritten in place, missing, is the same step as one there).

## TOOL-0861. A build writes a product only when its bytes change (2026-12-14, extends TOOL-0594)

Rule: `tools/tree/align.py#publish` and `tools/build/outputs.py#plugins` leave a file in place when its bytes would not change (`tools/build/in_place.py`). The runner declares such files as outputs (`tools/checks/runner.py#declared_outputs`).

Why: a same-bytes rewrite changed the status checks hold files by, so they missed.

Rejected: ordering checks after builds (other readers still miss); comparing by reading the file (both recorders refuse a read, then a rewrite).

## TOOL-0863. One lock on a checkout's built files, held for a whole check run (2026-12-14, extends TOOL-0752)

Rule: `tmp/build.lock` (`tools/build/lock.py`) guards a checkout's `out/` and `tmp/`. Builds, `just align`, `just clean` and a voice rebuild hold it; a check run holds it from its snapshot to its receipt. A holder's children (`TES3ES_BUILD_LOCK`) take none. Only a build's steps read unvouched products.

Why: a mod's build rewrote core's plugins while core's checks read them.

Rejected: a read-write lock (macOS `flock` unlocks before it upgrades); a blocking
checks lock (a hand build still writes under a run).

## TOOL-0864. Every reader of a line's declared rows asks linkmap (2026-12-14, extends TOOL-0829)

Rule: `tools/links/phrase_forms.py#Declared` gets a line's `link` rows only from `tools/links/linkmap.py#Manifest.for_line`. A mod layer reads its merged game: the build for the check, the placed plugin for batch apply.

Why: copies of linkmap's rule drifted and dropped the rows of speaker-split lines.

Rejected: a check comparing the copies (it finds drift late and keeps both).

## TOOL-0865. `typography` rule `calque`: fixed calques as table rows (2026-12-14, extends TOOL-0851)

Rule: `calque` fails a text whose Spanish, link markers dropped, matches a row of `layers/core/keep/calque-lexicon.tsv` (mod layers may add rows) and whose English matches the row's optional English regex (`tools/checks/typography.py#calque_rows`). A `typography-keep` row with rule `calque` excuses an exception.

Why: a row costs a line and a test; a rule per phrase grows code and docs.

Rejected: a separate check like `variety` (typography already pairs the English); "estar feliz de" (owner allowed it); "cumplir con éxito" (common Latin American usage).

## TOOL-0866. A check run compiles its own byte code; only `just` jobs key the justfile (2026-12-14, extends TOOL-0440)

Rule: a check run compiles into a fresh `PYTHONPYCACHEPREFIX` folder, keyed by source alone (`tools/checks/cache.py#private_byte_code`). The justfile enters a key untraced only for a job that may start `just` (`cache.py#untraced`).

Why: byte code holds its source's time and path, and a justfile key on every job made recipe edits miss.

Rejected: checked-hash byte code (modules compiled at import stay timestamped); not keying byte code (Python runs it when its source keeps its second and size).

## TOOL-0867. Quick checks follow the edit (2026-12-14, extends TOOL-0440 and TOOL-0448)

Rule: A quick run defers integration checks for text edits
(`tools/checks/runner.py#deferred_checks`) and lists them in its
receipt. Full runs keep every job. Size budgets warn. Draft plans may
name paths that do not exist yet.

Why: Replaying engine comparisons for wording costs time; we accept
finding an interaction at release.

Rejected: Skipping script compilation on dialogue edits. A response can
carry a result script.

## TOOL-0868. Learnability scans each language independently (2026-12-14)

Rule: `tools/links/linkmap.py#learnable` counts the topics speakers can
teach in each language separately and keeps the separate AddTopic paths.
Only the line check pairs lines.

Why: The report needs only the topics a line links.

Rejected: Sharing the line check's model. Its Spanish actor list for
core includes inherited actors, which would change the inputs.

## TOOL-0869. `linkmap` rule J also walks a mod layer's game with what it loads after (2026-12-14, extends TOOL-0847)

Rule: a speaking mod layer with `[mod] after` also checks the game it loads into, in install order (`tools/layout.py#Tree.loaded_with`); the last journal copy and the last twin owner win. Moves apply per load order.

Why: PfP's journal copies replaced core's in a game with TR and lost the TR markers core's copies had.

Rejected: a hard-coded PfP + TR game (`after` lists declare each overlap); spoken lines there (a second full model per layer).

## TOOL-0870. Keep session settings and unrelated recipes out of build inputs (2026-12-14)

Rule: `tools/checks/runner.py#check_environment` fixes locale and
terminal across sessions and drops Codex helper directories from PATH. A
traced check keys every program it may start
(`tools/checks/cache.py#SPAWNS`), since a tool absent last run would be
missed. Keep shared settings and every recipe the build calls in
`justfile`; put independent recipes in `tools/commands.just`.

Why: Session settings and unrelated recipe edits made saved results
stale.

Rejected: Ignoring PATH in the key reuses results across different
tools. Parsing recipes duplicates just's parser.

## TOOL-0871. Save the receipt at the start and end of a run (2026-12-14)

Rule: `tools/checks/runner.py#execute_held` writes a running receipt at
the start and saves results once at the end, also on failure or
interruption. `tools/checks/zygote.py#serve` logs each child's CPU
time and major page faults.

Why: Rewriting the receipt after each job cost seconds per warm run.

Rejected: Periodic saves still rewrite the input list and leave readers
unsure how current the results are.

## TOOL-0872. Compare reads and writes in the cache's path format (2026-12-14, extends TOOL-0853)

Rule: `tools/checks/runner.py#races` converts fresh traces to the paths
`tools/build/inputs.py#relative` gives stored entries. A missing file
list makes an entry unusable.

Why: Expanding every cached read to an absolute path took seconds.
Treating a missing list as empty could hide a read or write.

Rejected: Skipping cached jobs misses a writer running beside a reused
reader, or the reverse.

## TOOL-0873. Keep check reuse code out of build records (2026-12-14)

Rule: Builds and checks share file and program identities in
`tools/build/inputs.py`. Programs only checks need (the link oracle, its
compilers, ffprobe) go in the check key alone.

Why: A build keys every module it imports, so a check cache edit made
every mod build stale.

Rejected: Excluding the cache from the trace hides code the build runs.
Copying the definitions lets them disagree.

## TOOL-0874. `topics` holds every topic id the last release shipped (2026-12-14)

Rule: `topics` fails a Spanish Topic id the layer's last release shipped that `topics.tsv` dropped (`tools/links/topics.py#shipped_problems`); ids compare as the engine folds them. What shipped is the registry at the `releases` table's commit. Never-shipped layers are exempt. `shipped-topics-keep.tsv` allows a drop with a reason; a row allowing nothing is stale. Mod layers run `topics` for this rule alone.

Why: OpenMW 0.51 cannot migrate a renamed id in a save.

Rejected: the built plugins at the tag (the registry pairs every record); every release (earlier drops broke saves already).

## TOOL-0875. Share a unit pass across layers of one checkout (2026-12-14, extends TOOL-0790)

Rule: Each checkout keeps the unit suite's last pass with its root
layer, for all its layers. Its key (`tools/checks/cache.py#layer_files`)
covers every mod pin, all sources and the readmes the release tests
read. A full run still executes the suite.

Why: The suite takes no layer argument.

Rejected: Picking tests by imports misses commands that recipes and
subprocesses start. Ignoring source differences loses input coverage.

## TOOL-0876. `mod-source` checks the master sizes a pinned plugin records (2026-12-14)

Rule: `mod-source` fails when a master in the pinned plugin's header differs in size from its file (`tools/checks/mod_source.py#master_sizes`): another mod layer's English mod by its pin `size`, other masters under MW_DATA, skipped when absent.

Why: re-pinning Tamriel_Data under an unchanged Tamriel Rebuilt failed no check.

Rejected: the pin's `Header` fingerprint (a digest, it holds no sizes); failing without MW_DATA (`mod-source` reads no base game file otherwise).

## TOOL-0877. Skip searches that cannot affect a link (2026-12-14)

Rule: `tools/links/linkmap.py#spanish_view` treats possible links as
exact unless keywords overlap before speaker filtering; topic responses
still need speaker filters. A keyword change rechecks only text holding
an added or removed id; markers can use phrase forms.

Why: Disjoint matches cannot hide each other.

Rejected: Testing overlap after speaker filtering. A longer topic the
speaker cannot answer can still win the exact search.

## TOOL-0878. `typography` holds "daedra" and "aedra" to lower case (2026-12-14, extends TOOL-0823)

Rule: `tools/checks/typography.py#class_words` reports a capital "Daedra", "Aedra" or adjective ("Daédrico") where no sentence starts; a quote counts as a start. A name holding the word joins `KEPT_CLASS_NAMES`; a title-cased epithet or a poem's named thing takes a `typography-keep` row.

Why: `lint` folds case.

Rejected: `breed`'s `quoted_start` (it flags quoted titles); exempting `proper-nouns.tsv` phrases, which DEC-0046 lowers in prose.

## TOOL-0879. A mod store stays in canonical order (2026-12-14)

Rule: `mod-coverage` reports a store file out of canonical order (`tools/mods/store.py#unordered`); `python3 -m tools.mods.store normalize --layer ID` fixes it. Every store writer goes through `tools/mods/store.py#write_file`.

Why: a drifted store makes the next canonical write move hundreds of unrelated lines.

Rejected: keeping a rename's file order (right only while some stores were not canonical); failing the read (it stops every tool on a hand edit).

## TOOL-0881. A `links.tsv` row can cover one layer's copy of an entry (2026-12-14, extends TOOL-0869)

Rule: where a mod layer loads after others, a line or entry shows the last writing layer's copy. A row with id `<layer>:<id>` covers that layer's copy alone, replacing the plain row of its side, dialogue and topic (`tools/links/linkmap.py#Manifest.for_line`). It lives in the file of the layer whose topic it names and is stale when unused.

Why: copies can mark a word a different number of times.

Rejected: several counts on one row (it passes a copy that lost a marker).

## TOOL-0882. A module only imported is keyed by its code (2026-12-15, extends TOOL-0873)

Rule: build records and check keys hash a module that was only imported, or read as align's key, by its syntax tree without docstrings, comments and positions (`tools/build/inputs.py#code_digest`). Other files and unparsable sources keep their bytes' sha256.

Why: edits that changed no code staled every mod build.

Rejected: compiled code objects (they vary by Python version); keying tests by code (they read sources as text).

## TOOL-0884. `linkmap` walks spoken lines in a mod layer's game with what it loads after (2026-12-14, extends TOOL-0869)

Rule: `tools/links/linkmap.py#with_findings` also checks spoken lines in a mod layer's game with what it loads after. Another layer's unreachable row stays that layer's unless the line lost a link the row makes on another line (`#text_fault`); no use there excuses a text fault in the layer's own game. Spoken findings only that game has go to `keep/links-baseline.tsv` as `with-spoken`; journal findings stay gated.

Why: their fixes need PfP texts and rows a TR file cannot hold yet.

Rejected: gating at once.


## TOOL-0885. A `links.tsv` row can hold only in the game with another layer (2026-12-15, extends TOOL-0881)

Rule: a row with id `+<layer>:<id>` covers line `<id>` in any copy, only in a game that loads `<layer>` with the row's chain, replacing there the plain row of its side, dialogue and topic (`tools/links/linkmap.py#Manifest.for_line`); a copy row replaces both. It sits in the file of the layer whose check walks that game; only that game judges its markers, and the row is stale if unused.

Why: the owner's decision: PfP's TR markers live only with TR loaded.

Rejected: copy rows for spoken lines (PfP's speakers change TR's lines too).


## TOOL-0886. Drop rows and reach in the game with another layer (2026-12-15, extends TOOL-0885)

Rule: a `drop` row with id `+<layer>:<id>` hides the row of its side, dialogue and topic, an inherited `link` row included, in a game loading `<layer>` (`tools/links/linkmap.py#Manifest.without_drops`); it is stale where it hides none. That walk skips rows no actor can say; every game calls a marker no actor reaches dead.

Why: the owner's decision: game-scoped drops, not text changes, handle TR links that PfP's speakers turn off.

Rejected: plain drop rows (TR's own game keeps the link); skipping unreachable markers only there (one is unreachable everywhere).


## TOOL-0887. `just precommit` also checks each set outside the bundle (2026-12-15, amends TOOL-0526)

Rule: when the tree changes a check input beyond prose docs (`docs/`, a top-level `.md`), `just precommit` first runs `just check-quick <head>` for each set outside the bundle (`tools/checks/sets.py#heads_to_check`); otherwise it only rebuilds those games' stale records, which core's linkmap reads.

Why: core's run checks only the bundle's set.

Rejected: always running those sets (18 s per docs-only commit); rebuilding in core's check run (it plans only the bundle); a hand-kept path list (it goes stale).


## TOOL-0891. A journal entry that extends another is held to its shared sentences (2026-12-16, extends TOOL-0733)

Rule: `twin_drift.journal_groups` also groups an English sentence of `copies.SENTENCE_WORDS` words or more that two entries of one journal hold after the same sentence, or both first, unless an entry's sides do not pair. These groups count as kind `journal`.

Why: a later stage that repeats an entry and adds a sentence escaped comparison.

Rejected: any shared sentence (most hits were pronouns pointing back); a new keep kind (`journal` rows already excuse groups).


## TOOL-0892. `speaker-sex` reads an infinitive and an object pronoun (2026-12-16, extends TOOL-0462)

Rule: `tools/checks/speaker_sex.py#masculine_self` also reads a masculine word after a first-person verb and a copular infinitive ("temo quedar atrapado"), after "me" and a verb of state ("me pone nervioso"), and after "me pongo", "me puse", "ponerme", "me veo", "me vi". It passes "me tiene" after "que" ("lo que me tienen preparado").

Why: it read only a copula right after the subject.

Rejected: any verb before the infinitive ("podría" and "debería" are also third person); bare "verme" ("ven a verme primero").


## TOOL-0895. An `own-speaker-split` row splits the mod's own line by speaker sex (2026-12-17, extends TOOL-0497, TOOL-0783)

Rule: an `own-speaker-split` row in a mod layer's `overrides.tsv` names a spoken line the mod writes, pinned as `split` is; the plugin filters it Male and adds a Female copy `<id>W`. `esm-reverts` holds each half to its sex, or to the parent half's if the parent splits the line (`tools/mods/generate.py#parent_halves`). Lines already split, deleted, voiced, donated or textless are refused.

Why: the owner chose core's split for Tamriel_Data's crusader line.

Rejected: widening `speaker-split` (its readers would count a line twice).


## TOOL-0896. A set's head names the bundle layers it loads without (2026-12-23, plan/261113-1846, extends TOOL-0647, TOOL-0655)

Rule: `[mod] without`, on a set's head, names the bundle layers its players cannot load. They and any layer that sits on one leave the set (`tools/layout.py#Tree.left_out`), but a layer only `after` one stays. `just play` and the Nexus example omit such a set.

Why: a Rebirth player loads none of three of our layers.

Rejected: named install sets (only one set needs them).


## TOOL-0897. A mod layer may delete a topic (2026-12-23, plan/261113-1846, extends TOOL-0624)

Rule: a mod's DELETED Dialogue deletes every Spanish id it maps to, lines included (`tools/mods/renames.py#Maps.erased_by`); one the parent lacks deletes nothing. A line after a deleted topic is refused. The topic's type comes from the English masters.

Why: OpenMW erases a deleted topic with its lines.

Rejected: dropping the record (the Spanish topic would outlive the English deletion).


## TOOL-0898. A plugin danmw-inspect refuses for a topic's type is handed over mended; a check whose program fails prints no summary (2026-12-23, extends TOOL-0583, TOOL-0676)

Rule: `tools/checks/inspector.py#run` hands danmw-inspect plugins stripped of any DIAL DATA that is not one byte long; delete `mended` when its test says the pinned danmw reads such a file. `script-compile`, `merge-order` and `link-oracle` exit 2 with no summary when their program fails, so a draft layer fails too.

Why: danmw-inspect refused a whole plugin for a type OpenMW skips.

Rejected: a rule in the runner (it cannot tell one problem from nothing read).


## TOOL-0899. A draft's speakers end no link row's protection (2026-12-23, extends TOOL-0765, TOOL-0771)

Rule: a parent's `linkmap check` and `prune` keep each row a draft below needs, but ignore lines only a draft's actors can say (`tools/links/linkmap.py#merged_below`); rows on those lines wait until the layer leaves draft.

Why: a half-translated draft speaks parent lines no vanilla actor says.

Rejected: pruning those rows now (no player has that game); leaving drafts out (it could delete their rows).


## TOOL-0900. The extract proof of a unit plan counts a split line's halves apart (2026-12-23, extends TOOL-0715)

Rule: `strings units` and `run prepare` count a string by its English record and its Spanish key (`tools/mods/batch.py#Proof`).

Why: a line core splits is one mod record and two Spanish ones.

Rejected: letting a row repeat (it would pass one half extracted twice and the other missed).


## TOOL-0901. The batch copy gate reads a split half's speaker sex from the build (2026-12-23, extends TOOL-0735)

Rule: `tools/mods/copies.py#Copies` takes a line's speaker sex from the record the build places, and the mod's own only for a line placed with none.

Why: the mod keeps lines core splits as one Any record, so the gate read "sacerdote" and "sacerdotisa" as two wordings.

Rejected: a twins-keep row per pair (it would also pass a later drift).

## TOOL-0902. `just game=<layer> play` plays a set that cannot load with the rest (2026-12-23, extends TOOL-0515, TOOL-0896)

Rule: `game` names the head of the set to play. `tools/build/playtest.py --layer` writes that set's install to a profile of its own, and `just playtest-build` builds only that game's layers. The player's lines for our mods the game lacks go, `.omwscripts` lists included.

Why: `just play` omits a set that cannot load with the rest.

Rejected: a second recipe (it repeats the build and the start); one profile for both games (it mixes their saves).

## TOOL-0903. A mod layer may join a set by name (2026-12-23, plan/261113-1846, extends TOOL-0896)

Rule: `[mod] set` names the head whose set the layer joins; its parent stays its base (`tools/layout.py#Layer.joins`). It loads after the head, plays only in its game, is checked with it and, with `in_parent`, ships in its folder.

Why: as a child of `rebirth`, each add-on would master a plugin its English lacks, which the build refuses.

Rejected: lifting that refusal; no set, which bundles them for players without Rebirth; folding them into `rebirth`, which players could not leave off; a head per add-on, never checked with Rebirth.

## TOOL-0904. A mod layer may take a donor layer's Spanish for identical English (2026-12-23, plan/261113-1846)

Rule: `[mod] donors` names same-parent layers. A string with no own entry or parent's Spanish takes the first donor's own entry or `cell-names` row with its key, field and English, before any shared name (`tools/mods/generate.py#Donors`); a line needs the same sex change in both. Donation may be mutual; it joins no set, order or install. An own row repeating a donor's is refused; `python3 -m tools.mods.generate prune` deletes it.

Why: one owner per string keeps copies from drifting.

Rejected: matching English alone, which gives a line another record's sense.

## TOOL-0905. A layer may load before its set's head, and leave it the records both write (2026-12-23, plan/261113-1846)

Rule: A set member names the head in its `after`, or the head names it. `[mod] leaves_to` names a later set layer; records its English mod also writes leave this layer for every reader (`tools/mods/shadow.py#kept`), except world records and a shared topic still holding one of its lines. `whole` gives the real file.

Why: Rebirth's patch loads before its main plugin, whose copies win.

Rejected: a skip per check, which each new reader must repeat; a key list in the layer, which goes stale.

## TOOL-0906. A donor's player-sex verdict judges the same line (2026-12-23)

Rule: `player-sex-scan` takes a donor's row when id, topic and hash match, except a `full-slots` row (`tools/checks/player_sex_scan.py#ModTables.donated`). An own row repeating a donor's is refused and `prune` deletes it, unless its note says what the donor's lacks.

Why: a copied row states one judgment twice and can drift.

Rejected: copying rows at build time.

## TOOL-0907. `load-order` says each finding once per replay (2026-12-23)

Rule: a replay prints each difference under the first order that shows it, with the count of further orders (`tools/checks/load_order.py#Told`).

Why: one fault shows in most of a set's thousands of orders.

Rejected: a cap on the log, which could hide a distinct finding.

## TOOL-0908. A donor's format review clears the same string (2026-12-23)

Rule: A donor's `format-reviewed` row clears the taker's string with the same record, field, English and sex change for the parent's Spanish (`tools/mods/generate.py#Donors.review`), after any donor entry. An own row a donor fully covers is refused; `prune` deletes it.

Why: both layers share a parent, so the review read this very pair of texts.

Rejected: copying the rows, which can drift.

## TOOL-0909. `load-order` keeps a layer's mod before the one it leaves records to (2026-12-23)

Rule: with `leaves_to`, no order tried loads the layer's English mod after the one it leaves records to (`tools/checks/load_order.py#left_ahead`); otherwise each may stand anywhere before its overlay.

Why: the layer has no Spanish for the records it leaves.

Rejected: fixing both mods in place, which proves nothing about where players put them.

## TOOL-0910. A mod layer may fold a topic its mod adds into its parent's (2026-12-23, extends TOOL-0730)

Rule: A mod layer's `topics.tsv` row may fold its topic into a parent's Spanish id if its note reads `<DEV id>: <why>` for a live entry of that layer (`tools/mods/renames.py#Maps.folds`). The mod's lines go first.

Why: Rebirth's patch mends topic ids with new topics but leaves the old lines on, which would answer first.

Rejected: a second Spanish id, which shows two topics of one name.

## TOOL-0911. A mod's edit of a line copy its parent dropped is not written (2026-12-23, extends TOOL-0730)

Rule: Where the masters ship one INFO id under two English topics the parent folds, the parent keeps the copy with its line's speaker, conditions and filters, else the one its `topics.tsv` row names (`tools/mods/renames.py#Maps.held_copies`). A mod's change to the other copy writes nothing. The build reports a mod that deletes one folded topic, or deletes or reconditions the held copy, but not its partner.

Why: the other copy is no line of the Spanish game.

Rejected: a `keep-parent` row per line, which someone must remember.

## TOOL-0912. The build's lines are replayed as they ship (2026-12-23, plan/261111-1152)

Rule: whoever replays a mod layer's records in its mod's place, the order proof included, takes them from `tools/mods/overlay.py#build_file`, which writes each INFO twice in chain order, as the shipped plugin does.

Why: OpenMW keeps a known INFO in place while its `prev_id` is unchanged, even if a line has come between.

Rejected: assuming order cannot matter, since one NPC can match two such lines; mending core's `prev_id`, which leaves the next case; copies in the built records, which every reader must skip.

## TOOL-0913. A donor's twin brings its excuse (2026-12-23, extends TOOL-0904)

Rule: `player-sex` excuses a twin a mod layer splits by the `_note` ("identical:", "reworded:") of the store record giving its Spanish: the layer's own, else the donor's (`tools/checks/player_sex.py#twin_excuses`).

Why: the note is about the text, which the donor's store holds.

Rejected: copying the note to the taker, which needs a copy of the record that `prune` drops.

## TOOL-0914. A mod layer answers for its own markers and rows (2026-12-23, extends TOOL-0813)

Rule: on a mod layer, `phrase-forms` reports dead or bad `.top` rows only of its own table. A marker in text a parent or donor gives may name a topic this game lacks if the giver's check accepts it as absent (`tools/links/phrase_forms.py#Taken`). A topic only the giver's game has still fails, as does a marker through a parent's row that opens nothing.

Why: core marks Tamriel Rebuilt topics, which no Rebirth order loads.

Rejected: skipping texts not the layer's own, which hides links a mod breaks by deleting a topic.

## TOOL-0915. A set may load before riders of its parent's folder (2026-12-23, plan/261113-1846/D11, amends TOOL-0655, TOOL-0658)

Rule: a head's `[mod] before` may name a rider (`in_parent`); bundle layers loading after it must be late too, unless the set leaves them out (`tools/layout.py#Tree`). `@LATE@` tells players to move the riders below the set; a `LEEME.txt` without it stops the release. The set's runs judge clashes, each row saying what Rebirth loses.

Why: Rebirth's readme loads Bethesda's add-ons after its own files.

Rejected: dropping the clashing line or keeping the old order (the owner chose the readme's order); moving the add-ons in every install, which reorders the bundle.

## TOOL-0916. A record the mod renames shares a Spanish name under its new English (2026-12-23, extends TOOL-0671)

Rule: before `lint` groups names sharing one Spanish, it drops an ancestor's row whose record the layer or a nearer mod ancestor renames (`tools/terms/glossary.py#english_names`).

Why: a `names` row holds no record id, so renamed records were judged by English their game never shows.

Rejected: a `shared-names-keep` row each, which calls two names one thing; dropping every restated record, which hides real pairs ("Hlervu Locket" beside "Hlervu's Locket").

## TOOL-0917. `load-order` reads path grids as the engine does and the log on the layer's whole game (2026-12-23, extends TOOL-0784)

Rule: an English mod's path grid with no points or no connections must be gone, like a DELETED one; a 0,0 grid is an interior's only if a loaded interior has its name (`tools/checks/load_order.py#grid_states`). The replay judges each layer's errata log on its English mod, as the errata build does.

Why: OpenMW erases empty grids, and an exterior grid may bear its region's name.

Rejected: a second empty-grid test beside `tools/mods/merge.py#Cells`.

## TOOL-0918. A mod layer puts its parent's filter back on a line (2026-12-23, extends TOOL-0485)

Rule: a `restore-filter <slot>` row in a mod layer's `overrides.tsv` puts the parent's filter back in that slot of a line the mod changes, keeping the mod's others. It is pinned to both layers' filters (`tools/mods/renames.py#Maps.declared`).

Why: Rebirth's patch flips `PcSex` on three greetings, so men heard "señora" and "muchacha".

Rejected: new words, which the clips do not say; an `audience-keep` row, which leaves the fault; spelling the filter out, which goes stale.

## TOOL-0919. The Finder's own file is no folder entry (2026-12-23, extends TOOL-0854)

Rule: `tools/checks/trace.py#entries` leaves `.DS_Store` out of folder listings, and a walk that only asks its kind records nothing; opening it still records it.

Why: git ignores the file, so builds made in the checkout and in a check snapshot looked stale to each other.

Rejected: deleting it, which the Finder rewrites; leaving out every git-ignored file, which a build may read.

## TOOL-0920. The menu texts serve every OpenMW the release supports (2026-12-27)

Rule: `l10n` checks the engine's `es.yaml` files against the newest OpenMW's English plus `tools/checks/l10n_check.py#RETIRED`, the dropped keys an older supported OpenMW shows. A retired key needs its Spanish and placeholders, and fails once the English has it again. Where a shared key's English changed, the Spanish follows the newer.

Why: without the retired keys, older OpenMW players read English.

Rejected: a second pinned OpenMW checkout, for a few texts; passing any extra key, which hides a misspelled one.

## TOOL-0921. A mod layer ships its own book pictures, drawn from SVG (2026-12-27, extends TOOL-0517)

Rule: a mod layer's Spanish book pictures are SVGs in its `picture-svg` part, words outlined in our font, rendered by `tools/build/bookart.py --layer` to its `pictures` part, which `tools/mods/release.py#copy_pictures` ships. Each takes the mod's file name plus `_es`; the layer's book tag names it.

Why: under the mod's name, the English picture wins when the mod's folder loads after ours.

Rejected: core's `bookart` table, whose check reads core's books and Bethesda's archives; reading the mod's texture at build time, since a painting must be redrawn anyway.

## TOOL-0922. A donor's clip ships where a mod's lines say its words (2026-12-28)

Rule: a mod layer's folder and the test profile also carry each clip of a donor its player never has, when every line of the layer on that sound path says the words the clip was recorded from (`tools/mods/release.py#donor_clips`). The clip stays in the donor's folder alone; none is made or edited.

Why: Rebirth's patch has Patch for Purists' lines, but its player cannot load that layer, so they heard the English under Spanish text.

Rejected: a second tracked copy (the two would drift); going by which layer gave the text, since core and the patch hold some of the same words.

## TOOL-0923. Conjunctions go by sound and an ellipsis takes a space (2026-12-28)

Rule: `typography` fails "y" before an i sound, "o" before an o sound and an ellipsis with a letter on both sides; its docstring gives the bounds. Three `calque-lexicon` rows fail "una guardia rojo", a hand-over "Aquí, toma" and an address with no comma ("Gracias %PCName").

Why: the December audit found each slip by eye, more than once, though DEC-0384 already settled "e" and "u".

Rejected: a row for "al este de" said of a place inside a town: it would need about as many exceptions as it guards lines.

## TOOL-0924. A release fails early and stays on one commit (2026-12-28)

Rule: `just release` refuses a dirty tree before the checks and names the files, and refuses if a commit or an edit was made while it ran. Until the version is tagged, a full run moves the rows of unchanged layers to the commit of a new row. `just publish` compares the draft's files with the zips it sent; for a partial draft it prints the command that deletes it.

Why: 0.2.0 found the dirty tree only after the full checks, and a late fix to one layer left rows naming two commits, which needed hand edits. A failed `gh release create --draft` keeps what it uploaded.

Rejected: `just publish` deleting the partial draft itself: nothing of ours deletes on GitHub unasked. Restamping after the tag: the row would no longer name what was released.

## TOOL-0929. A Choice does not open with an infinitive (2026-12-28)

Rule: `typography`'s `choice-infinitive` fails a dialogue Choice that opens with an infinitive, but for the menus of DEC-0926.

Why: DEC-0888 and DEC-0894 had no check, and some forty wordings had slipped through in core and the mods.

Rejected: a `calque-lexicon` row: it reads every text, and a row cannot name a field.

## TOOL-0930. `just play --release` plays the folders the zips hold (2026-12-28, extends TOOL-0515, TOOL-0902)

Rule: `tools/build/playtest.py --release` stages each release folder afresh and plays those in place of the working folders. It stops on a plugin no paste block offers and on a working file no release folder holds.

Why: `just play` reads the working folders, so a file a zip lacked passed every playtest, as Rebirth's six donor clips did (TOOL-0922).

Rejected: loading the paste blocks as written (a tester has every English mod, and the blocks leave the optional ones switched off).
