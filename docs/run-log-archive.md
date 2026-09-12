# Run log archive

Older rows moved out of STATUS.md's "## Run log" table (debt-board task 8).
These are runs whose commit predates 2026-09-10; the current-work cutoff and
column legend live in STATUS.md. Nothing here is queued.

| run | scope | units | accepted | corrected | disputed | commit |
|---|---|---|---|---|---|---|
| ui-l10n-close | the pass's two owner calls (DECISIONS 148): `sDifficulty`/`sEasy`/`sHard` added to `src/Espanol - Morrowind` so the Difficulty row is Spanish, and `WindowModeWindowedFullscreen` shortened to "Ventana sin bordes" (18 chars against a 200px box; the literal was 28, upstream's longest is 24); term table and brief revised | 1 | | 5 | 0 | |
| ui-l10n-rest | the remaining seven contexts: OMWControls (97), Interface (58), OMWShaders (39), OMWCamera (36), Calendar (35), OMWCombat (9); OMWControls takes Morrowind's own key-binding vocabulary, Calendar the Tamrielic weekdays (DECISIONS 147); `data/l10n` added to the release recipe; l10n 0 errors, 10 accounted-for warnings across 8 files | 6 | | | | |
| ui-l10n-engine | OMWEngine, all 177 keys: 112 written against the brief, 65 copied from the GameSettings they are mapped to; `Difficulty`/`DifficultyEasy`/`DifficultyHard` map to GameSettings the Spanish Morrowind.esm does not carry, so the menu shows OpenMW's English fallback there (see Open owner calls); l10n 0 errors, 4 expected warnings | 1 | | | | |
| ui-l10n-tools | `scripts/l10n_check.py` and `just l10n`: key parity, order, duplicates, ICU placeholder and plural identity against the pinned `en.yaml`, GMST-drift and untranslated-line warnings (TOOLING 146); brief in `scratch/archive/20260909-l10n-brief.md`; OMWMusic (5 keys) written as the first unit; 18 new tests, 179 pass, l10n 0 errors | 1 | | | | |
| ui-l10n-prep | engine UI dialect split decided (DECISIONS 145, TOOLING 146); term table in `scratch/archive/20260909-l10n-term-table.md`; two "vídeo" GameSettings fixed with a lexicon row; variety/spell/typecheck 0, lint name rows 0, build clean | 2 | | 2 | 0 | |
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
| B02 | Books 25-48 of the plan (book-sc_fur_armor .. book-bookskill_armorer1); Torre Adamantina, Dualidad Hendida, gormanzanas; DECISIONS 144 | 24 | 8 | 15 | 4 | 5a617be7 |
| L01 | Inverted-mark link audit: 162 (line, topic) pairs in 152 records, `just links` added to the check set; TOOLING 149, DECISIONS 150 | 162 | 10 | 147 | 0 | 21497b80 |
| D01 | Deferred dialogue items: CharGen correlative, cursed captain renames (desvelo eterno, mi única amiga), N de oro sweep (130), five items closed; DECISIONS 151 | 5 | 2 | 142 | 0 | 7b0baa18 |
| S01 | Pass 7 spell names: 858 reviewed in six Opus slices, reconciled by family; 205 names, 256 sweeps, 7 topic renames, 205 terms; DECISIONS 152 | 858 | 653 | 205 | 0 | 53ec547e |
| D02 | Deferred naming items: wolfgiver pair, homonym topic ids (3 renamed, 3 kept), Viejo aleta azul, book gold sums; DECISIONS 153 | 5 | 0 | 5 | 0 | 53ec547e |
| C01 | Pass 7 creature names: 396 reviewed in three Opus slices; 36 names, 146 sweeps, 4 topic renames, 13 held behind the legacy freeze; DECISIONS 154 | 396 | 347 | 36 | 13 | 63417a6b |
| N01 | Pass 7 NPC epithets, bynames and labels: 392 reviewed in three Opus slices; 120 names, 65 sweeps, 1 topic rename, 85 terms, The Good Beast casing closed; DECISIONS 155 | 392 | 272 | 120 | 0 | f9524839 |
| I01 | Pass 7 artifact and unique item names: 809 reviewed in four Opus slices; 174 names, 83 sweeps plus hand sweeps, 6 topic renames, 9 held behind the legacy freeze; DECISIONS 156 | 809 | 626 | 174 | 9 | 3ff08a35 |
