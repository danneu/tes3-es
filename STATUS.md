# STATUS.md

The working board of the project: what is in flight, what is done, what is
queued and what was deferred. ROADMAP.md keeps the pass-level view and the
done tests; DECISIONS.md keeps the why. This file is the one place any agent
reads first to know where things stand, and the one file subagents are
expected to edit when they finish or defer something. Update it in the same
commit as the work. Plain ASCII except Spanish text.

## Current position (2026-09-09)

Pass 6, "Naturalness in prose". Morrowind and Tribunal dialogue are done
(runs 1-30). Bloodmoon quest dialogue and journals are done (runs 31-50).
The game-opening unit is done (DECISIONS 135). Bloodmoon dialogue is
complete (run 51) and the Correccion journals too (run 52), so every
dialogue and journal unit has been reviewed once. The Morrowind.ini strings
(class quiz, level-up messages) are done as `Ini` records in ini/ (DECISIONS
139, TOOLING 137-138), and `just release` builds the one-line-install folder
for players. What remains in the required queue is the books: 579 units.
The books brief is `scratch/20260909-books-brief.md` (it supplements the
prose brief; the workflow's `brief` argument points at it). Book units are
one whole record each, 24 per run. The loop is

    sh scripts/pass6/make_book_units.sh 49 72   # extract the 49th..72nd book units of the plan
    # Workflow translate-batches, args {chunks:[...], brief:"scratch/20260909-books-brief.md", what:"books (...)", writer:"opus"}
    # dispute review: an Opus agent decides each dispute and patches the verified files
    sh scripts/pass6/apply_run.sh                     # apply the reviewed batches
    sh scripts/pass6/checks.sh                        # the pre-commit check set

The "Remaining units" table under "Queue and recorded completions" holds the
current counts.

A side track opened on 2026-09-09: the OpenMW Options menu still shows English
for the strings that belong to the engine rather than to any content file.
Translating them means writing `data/l10n/<Context>/es.yaml`, 456 keys across
eight contexts, of which OMWEngine (177) is what a player actually sees.
DECISIONS 145 exempts the engine UI from the neutral LatAm target and draws
the line by file location, so `src/` is unaffected and pass 5 stays closed.
The surface is smaller than the key counts suggest: the engine's own
`files/data-mw/l10n/*/gmst.yaml` maps 127 of the 456 keys to GameSettings,
which win while `gmst overrides l10n` is true, so 329 keys are real work and
those 127 are copied from the ESP rather than translated. Terms are settled in
`scratch/20260909-l10n-term-table.md`, the spec in
`scratch/20260909-l10n-brief.md`, and `just l10n` checks a written file
(TOOLING 146). All eight contexts are written (DECISIONS 147) and the release
recipe now ships `data/l10n`, so the pass is closed except for one screenshot
and one owner call. The books remain the required queue.

## Run log

| run | scope | units | accepted | corrected | disputed | commit |
|---|---|---|---|---|---|---|
| ui-l10n-rest | the remaining seven contexts: OMWControls (97), Interface (58), OMWShaders (39), OMWCamera (36), Calendar (35), OMWCombat (9); OMWControls takes Morrowind's own key-binding vocabulary, Calendar the Tamrielic weekdays (DECISIONS 147); `data/l10n` added to the release recipe; l10n 0 errors, 10 accounted-for warnings across 8 files | 6 | | | | |
| ui-l10n-engine | OMWEngine, all 177 keys: 112 written against the brief, 65 copied from the GameSettings they are mapped to; `Difficulty`/`DifficultyEasy`/`DifficultyHard` map to GameSettings the Spanish Morrowind.esm does not carry, so the menu shows OpenMW's English fallback there (see Open owner calls); l10n 0 errors, 4 expected warnings | 1 | | | | |
| ui-l10n-tools | `scripts/l10n_check.py` and `just l10n`: key parity, order, duplicates, ICU placeholder and plural identity against the pinned `en.yaml`, GMST-drift and untranslated-line warnings (TOOLING 146); brief in `scratch/20260909-l10n-brief.md`; OMWMusic (5 keys) written as the first unit; 18 new tests, 179 pass, l10n 0 errors | 1 | | | | |
| ui-l10n-prep | engine UI dialect split decided (DECISIONS 145, TOOLING 146); term table in `scratch/20260909-l10n-term-table.md`; two "vídeo" GameSettings fixed with a lexicon row; variety/spell/typecheck 0, lint name rows 0, build clean | 2 | | 2 | 0 | |
| ini | the 60 Morrowind.ini strings: class quiz and level-up messages as one batch, Opus writer and verifier (DECISIONS 139); variety 0, spell 0, 144 tests | 1 | 53 | 7 | 0 | 1283cfcc |
| terms-follow-up | reconcile eight Bloodmoon journal titles with approved terms and live Tribunal copies (DECISIONS 81); lint/typecheck/spell 0, build clean | | | 8 | 0 | 6bdc145b |
| 1 | main quest mw-mq-01..14 | 14 | | | | beb71769 |
| 2 | main quest mw-mq-15..28 | 14 | | | | 973ec294 |
| 3 | main quest mw-mq-29..42 (first Opus writer) | 14 | | | | a8ecb80a |
| 4 | main quest mw-mq-43..56 | 14 | | | | 0b49768d |
| 5 | main quest mw-mq-57..70 | 14 | | | | cb612efa |
| 6 | main quest mw-mq-71..74, journal 01..07 | 11 | | | | 89675549 |
| 7 | side quests mw-quest-001..014 | 14 | | | | b10f264c |
| 8 | side quests mw-quest-015..028 | 14 | | | | 9bb5bbbf |
| 9 | side quests mw-quest-029..042 | 14 | 448 | 18 | 9 | 46315575 |
| 10 | side quests mw-quest-043..056 | 14 | 384 | 13 | 8 | bb284e38 |
| 11 | side quests mw-quest-057..070 | 14 | 407 | 24 | 14 | f680c8a6 |
| 12 | side quests mw-quest-071..084 | 14 | 442 | 30 | 6 | 9cf91748 |
| 13 | side quests mw-quest-085..098 | 14 | 439 | 22 | 18 | 008848ab |
| 14 | side quests mw-quest-099..112 | 14 | 383 | 41 | 6 | 687c710e |
| 15 | side quests mw-quest-113..126 | 14 | 405 | 34 | 15 | 0c1fdc24 |
| 16 | side quests mw-quest-127..142 | 16 | 455 | 29 | 11 | de061fa9 |
| 17 | side-quest journals mw-quest-journal-01..41 | 41 | 1242 | 119 | 34 | 04134b81 |
| 18 | greetings mw-greeting-01..54 | 54 | 1357 | 98 | 49 | c4ba7e6e |
| 19 | generic topics mw-topic-001..050 | 49 | 1394 | 119 | 40 | abdb4894 |
| 20 | generic topics mw-topic-051..100 | 50 | 1519 | 137 | 50 | d653ec68 |
| 21 | generic topics mw-topic-101..150 | 50 | 1489 | 126 | 42 | c0127376 |
| 22 | generic topics mw-topic-151..175 (writer: Codex CLI, retired; verifier Opus) | 25 | 555 | 177 | 28 | ddebc3c6 |
| 23a | generic topics mw-topic-176..200 | 25 | 750 | 60 | 22 | 8758dc07 |
| 23b | generic topics mw-topic-201..225 | 25 | 806 | 62 | 16 | efdc4687 |
| 24 | generic topics mw-topic-226..255 | 30 | 821 | 61 | 15 | 86bc334a |
| 25 | persuasion mw-persuasion-01..16 | 16 | 445 | 11 | 3 | 2667fadc |
| 26 | Tribunal quests tr-quest-01..24 | 24 | 624 | 47 | 19 | ff27c3e7 |
| 27 | Tribunal quests tr-quest-25..48 | 24 | 539 | 29 | 15 | 1eab773b |
| 28 | Tribunal topics tr-topic-01..24 | 24 | 677 | 48 | 24 | 19883e51 |
| 29 | Tribunal topics tr-topic-25..48 | 24 | 687 | 47 | 23 | efc1f998 |
| 30 | Tribunal greetings tr-greeting-01..07 and journals tr-journal-01..13; DECISIONS 82-84 | 20 | 519 | 47 | 16 | cdae18b2 |
| 31 | Bloodmoon bm-quest-01; direct Codex trial, DECISIONS 86; all checks clean | 1 | 25 | 0 | 0 | 51665316 |
| 32 | Bloodmoon bm-quest-02; full-path trial, DECISIONS 90; all checks clean | 1 | 28 | 0 | 0 | 613f1f5c |
| 33 | Bloodmoon bm-quest-03 plus one Ristaag invitation twin; DECISIONS 91; all checks clean | 1 | 29 | 0 | 0 | 5de79cbf |
| 34 | Bloodmoon bm-quest-04 plus four dialogue twins; DECISIONS 93; all checks clean | 1 | 27 | 0 | 0 | 11c3afc1 |
| 35 | Bloodmoon bm-quest-05; DECISIONS 95; all checks clean | 1 | 36 | 0 | 0 | 0db1721a |
| 36 | Bloodmoon bm-quest-06 plus one curse journal companion; DECISIONS 97; all checks clean | 1 | 30 | 4 | 0 | 764a0f9b |
| 37 | Bloodmoon bm-quest-07 plus three strength-test journal companions; DECISIONS 99; all checks clean | 1 | 25 | 0 | 0 | 1d3f925f |
| 38 | Bloodmoon bm-quest-08; generated writer/verifier handoffs; DECISIONS 103; all checks clean | 1 | 19 | 3 | 0 | 13ce7d72 |
| 39 | Bloodmoon bm-quest-09 plus refusal companion; DECISIONS 104; all checks clean | 1 | 14 | 1 | 0 | ddc60095 |
| 40 | Bloodmoon bm-quest-10 plus prophecy twin; DECISIONS 105; all checks clean | 1 | 20 | 2 | 0 | 237d7e6d |
| 41 | Bloodmoon bm-quest-11 plus prophecy twin; early spelling allowance; DECISIONS 107 | 1 | 20 | 1 | 0 | aff54ae2 |
| 42 | Bloodmoon bm-quest-12; Castle Karstaag siege, dead horkers and exact topic exception; DECISIONS 108 | 1 | 10 | 0 | 0 | 53d79176 |
| 43 | Bloodmoon bm-quest-13 plus nine armor-response twins; DECISIONS 109 | 1 | 35 | 0 | 0 | 43517357 |
| 44 | Bloodmoon bm-quest-14; DECISIONS 117 | 1 | 26 | 0 | 0 | e3fd3092 |
| 45 | Bloodmoon bm-quest-15 plus three companions; DECISIONS 125 | 1 | 36 | 4 | 0 | ac1a9137 |
| 46 | Bloodmoon bm-quest-16 plus one companion; DECISIONS 126 | 1 | 4 | 1 | 0 | e61f83f7 |
| 47 | Bloodmoon bm-quest-17; DECISIONS 127 | 1 | 28 | 0 | 0 | 52f0236d |
| 48 | Bloodmoon quests bm-quest-18..41; DECISIONS 128 | 24 | 593 | 54 | 22 | d2da83f9 |
| 49 | Bloodmoon quests bm-quest-42..65; matanza topic id; DECISIONS 132 | 24 | 615 | 39 | 8 | bcff5b1a |
| 50 | Bloodmoon journals bm-journal-01..34; quest-title conventions, ten sweeps, two topic renames; DECISIONS 133, TOOLING 134 | 34 | 1033 | 51 | 44 | d093b73d |
| opening | The game opening: 18 CharGen scripts and 20 census-office lines, one voice; DECISIONS 135 | 1 | 35 | 3 | 0 | 2ec9d3ea |
| 51 | Bloodmoon topics, greetings, persuasion (bm-topic-01..23, bm-greeting-01..05, bm-persuasion-01); DECISIONS 136 | 29 | 761 | 63 | 7 | 9424536e |
| 52 | Correccion journals cq-journal-01..44; three item/topic renames; link check mirrors the engine; DECISIONS 141, TOOLING 142 | 44 | 1368 | 62 | 23 | be5c3d82 |
| B01 | Books 1-24 of the plan (book-bk_bm_stockcert .. book-sc_frosselnote, Bloodmoon); books brief; month names and Caída de la Escarcha; DECISIONS 143 | 24 | 14 | 9 | 2 | 5822e10f |
| B02 | Books 25-48 of the plan (book-sc_fur_armor .. book-bookskill_armorer1); Torre Adamantina, Dualidad Hendida, gormanzanas; DECISIONS 144 | 24 | 8 | 15 | 4 | (next commit fills) |

Runs 1-8 predate the counts in the run headers; their details are in
`scratch/20260904-prose-disputes.md`. The unit partition is frozen in
`scratch/20260904-prose-plan.tsv` (written once by `just prose-report
--write-plan`); do not regenerate it mid-pass, unit membership would shift.

## Queue and recorded completions

### Remaining units

Hand-kept: `scratch/20260904-prose-plan.tsv` minus the runs in the run log
above. Update it in the same commit as the run.

Required units remaining: 579. Optional units remaining: 189.
Next required unit: book-bookskill_armorer2 (plan row 49; `sh scripts/pass6/make_book_units.sh 49 72`).

| Family | Remaining | Next unit | Priority |
|---|---:|---|---|
| books | 531 | book-bookskill_armorer2 | required |
| mw-voice | 143 | mw-voice-001 | optional |
| tr-voice | 21 | tr-voice-01 | optional |
| bm-voice | 25 | bm-voice-01 | optional |

## Deferred items

Each has an owning DECISIONS entry; close it by doing the work, updating the
entry's status with a new entry (never edit an old one) and removing the row.

- Inverted marks break links (TOOLING 142): OpenMW only links a topic that
  follows one of its seven separators, and "¿"/"¡" are not among them, so
  "¿Drulene Falen?" does not link. Audit every dialogue line where a live
  topic id follows an inverted mark directly (the check now reports these as
  drops when a rewrite creates them) and decide per case whether to reword.
- Prison-ship woman (DECISIONS 135): CharGenWoman1 still reads "Cuanto antes
  te vayas, antes podremos seguir", the peninsular construction; the
  neutral form is "Entre más pronto te vayas, más pronto podremos seguir".
  Add "cuanto antes" to variety-lexicon.tsv when it is fixed.
- Bloodmoon item pair (DECISIONS 133): Weapon `BM_dagger_wolfgiver` is still
  "Daga de plata wolfgiver" and the scroll is "Pergamino del Finalizador de
  Lobos"; name them as a pair with "el dador del lobo" in the item-name pass.
- Casing (DECISIONS 133(7)): three dialogue mentions and the topic id still
  read "Viejo Aleta Azul" against the creature's "Viejo aleta azul"; the
  casing pass settles it.
- Bloodmoon cell 0098 "Solstheim, Cave of Hidden Music" keeps an English name
  beside the Spanish cell 0191; check whether it is a vanilla duplicate before
  renaming.
- BM_Missionary journal (DECISIONS 127, queued bm-journal-08): title
  El misionero perdido misgenders Mirisa (English 1993326604289994235;
  female NPC mirisa). Review with stage 10's over-a-month absence,
  stage 50's over-three-week captivity and stage 100's safe return.
  Run47 reviewed spoken dialogue only; no journal credit is claimed.

- Cell-pairing review prose findings (DECISIONS 122): Glaciar de Mortrag
  ES222958101825330773 / EN26098147251684223764 turns reported collapse news
  into direct hearing; review with BM_WildHunt, bm-quest-37..39. Alcohol
  ES23081155911142610798 / EN12337293053027529039 reverses "don't have any more"
  into "tendrás un poco más"; review the Choice 3 refusal with BM_Morale,
  bm-quest-21..24. That review should also restore the alcoholic sense of spirits
  in ES3002219667257447001 / EN2662419136307604715; the tracked audit links
  the repeated calques/typos. Correspondence approval did not approve this prose.

- BM_Falmer100/30751120132903932323 (DECISIONS 104, queued bm-journal-07):
  restore that the identification of the Snow Prince as Falmer is Athellor's
  conviction (English "he's convinced"), not an independently established fact.
  No dependency on the completed run39 dialogue; review with the full journal.

- Cursed captain topic labels (DECISIONS 97): eterno despertar describes
  sleeplessness, and mi único amigo refers to female Oddfrid. Correct topic
  labels and linked prose together through rename_topic.py; preserve their
  functional links until that separate reviewed operation.

- Topic-collision triage (DECISIONS 64): `nix develop -c just
  topic-collisions` lists lines that hyperlink a common-word topic id. Policy:
  a proper name or item that is a Spanish word gets a qualified id ("ruinas
  de Vas" done; "tanto" the Akaviri dagger and "ceder" (English "yield", entry 68) are the next candidates), a verb or
  function-word topic takes a noun form when the English allows ("servir",
  "encanta"), content words that link their own concept are accepted in
  `topic-collisions-ok.tsv`. "Fondo" for Background is also a poor rendering
  and should become "Antecedentes" or similar in the same triage. About 175
  topics to look at; an Opus agent pass.
- "mujer sabia" casing (DECISIONS 63): follow the English's own case; the
  corpus has 91 lowercase to 41 capitalized to reconcile.
- "killing" versus "asesinato" in the law and honor lines (run 21): the
  seven Redoran/Hlaalu/Temple lines now say "asesinato vil" for "foul
  murder" but still render "killing" as "asesinato"; "homicidio" or "matar"
  is the distinction the English draws. Revisit when `mw-topic-151..255`
  reaches the murder topics, or as a small sweep.
- Cell casing "Vivec, Oficinas del Canónigo" versus "Oficinas del canónigo"
  in prose (run 21 note): pending the casing pass.
- Books: the two heartwight books (DECISIONS 66, prose-ok rows), the
  Helseth dinner address, "glorifica" versus "honra", epithets, month
  names, truncated books (earlier book-pass notes in
  `scratch/20260904-book-disputes.md` and `scratch/20260904-book-oneoffs.md`).
- 36 Lessons in variety-keep.txt (ROADMAP 7 raise): BookSkill_Block5 "Dualidad Sesgada" -> "Dualidad Hendida", BookSkill_Athletics5 "la silla de la misericordia" -> "el asiento de la misericordia" (DECISIONS 144).
- Voice units: optional, not planned.

## Open owner calls


**Three Options-menu labels have no Spanish GameSetting to copy.** The
engine maps `Difficulty`, `DifficultyEasy` and `DifficultyHard` to
`sDifficulty`, `sEasy` and `sHard`, which the official patch added and the
Spanish Morrowind.esm does not carry (they are absent from all four `src/`
plugins; `files/data-mw/scripts/omw/esmfallbacks.lua` lists them under
"Missing in unpatched MW 1.0"). OpenMW's Lua fallback then invents them in
English, and because a GameSetting outranks `es.yaml` the Difficulty row of
the menu reads "Difficulty / Easy / Hard" no matter what we write. The fix is
three new GameSetting records in `src/Espanol - Morrowind`, which is why it is
an owner call and not a correction: every other record there came from
`original/*.esp`, so adding records makes `just check` show a diff against the
original and makes a future `just unpack` drop them. Recommendation: add the
three (Dificultad / Fácil / Difícil -- dialect-neutral, so pass 5 is not
reopened) and note the new invariant in TOOLING. Rejected: leaving it, which
keeps `just check` clean at the cost of three English words in the menu the
project exists to remove.

The l10n pass has one thing to verify rather than decide: the Video tab's
combo boxes are a fixed 200px (`openmw_settings_window.layout` lines 283 and
293) and "Pantalla completa en ventana" is the longest string it now shows.
German ships one as long in the same box, so this wants a screenshot, not a
decision.

Also noted, not urgent: nothing in the release sets `preferred locales`, so a
player installing it picks "español" once from the Language dropdown, which
now lists it. A `settings.cfg` in `release/tes3-es/` would preset it, but that
directory is last in the config chain, which makes it OpenMW's *user* settings
file -- it would be rewritten on exit and would collide with a player's own
settings. Worth a decision only if the dropdown proves too obscure.

## Conventions worth remembering

- Sweeps keyed on an English word must check the speaker and the English of
  every hit (DECISIONS 55, the honey lesson). Replacing "el X" inside "del X"
  needs a word-boundary aware pattern (the "dla señora" slip of run 21).
- `--force` on a batch apply is only for links the reviewer listed as
  accidental (DECISIONS 54, 67); a topical link is never forced away.
- Twins: identical English and filters get identical Spanish; a single
  out-of-batch twin is swept to the faithful reading rather than matched.
- Two processes never write `src/` at once: a review agent patches only
  `tmp/batches/*.verified.json`; sweeps and renames wait for the workflow.
- Subagents never edit ROADMAP.md, DECISIONS.md, GUIDELINES.md, README.md
  or justfile, never `git add` or commit, never run `just lint` or `just
  align` while the orchestrator might. They may and should edit this file.
