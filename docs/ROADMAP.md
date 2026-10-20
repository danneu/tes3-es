# Roadmap

Work is organized as passes. Each pass has its own tooling and a "done"
test, and is finished before the next starts so that later passes build on
settled text. The in-game loop (see a bad line, `just find`, edit, `just
build`) runs alongside every pass; fixes found that way go wherever they
belong.

Background and findings: `docs/evidence/191/20260903-project-status.md`.

## 1. Correctness: spelling and accents

Mechanical, no style judgment. Shrinks noise for every later pass.

- [x] `just spell`: hunspell es_ES over every text field in `layers/core/plugins/`, with an
      allowlist seeded from the English masters (`spell-allow.txt`)
- [x] Triage the report (3598 words): 1105 fixes, 1877 allowed, 389
      untranslated English (left for pass 2), 220 noise
- [x] Apply the fixes with `just replace` (3930 replacements), skipping the
      records with deliberate misspellings (`spell-nofix.txt`)
- [x] Rename the 11 topic ids that carried a misspelling so hyperlinks in
      the corrected text still resolve (`tools/edit/rename_topic.py`)
- [x] Hand-check the nofix records for accidental typos among the
      deliberate ones
- [x] Renamed Cell "Vivec, Sala del Alfafero de San Delyn" to "Alfarero"
      with `tools/edit/rename_cell.py`, which also fixed its door destination
      and path grid
- [x] Decided "yurt" -> "yurta": 54 Cell names renamed with
      `rename_cell.py --map` (doors, path grids and the cell literals in
      scripts and result scripts followed), plus 74 text uses replaced from
      `docs/evidence/191/20260903-yurta-fixes.tsv`; term recorded in `glossary.tsv`
- [x] Done: `just spell` reports zero unallowed words

## 2. Correctness: translation errors

Every fix defensible by pointing at the English.

- [x] Fix the errors in `docs/evidence/191/20260903-glossary-report.md`
      (untranslated "Assassin" rank, "Anillo del Warlock", Robe of Burdens
      as a ring, Storm Helm as a shield, the lowercase and trailing-space
      slips, "Nada-en-Pozos" for Swims-In-Swells). The accent typos in the
      table (Caliz, Heroina, Majistral) were already fixed by pass 1. The
      Jug, Crate and Wooden Chest rows are term choices, held for pass 3.
- [x] Translate the ~6 untranslated dialogue lines listed in the status doc
- [x] Translate the 389 English words in `spell-allow.txt`'s untranslated
      section (rank names, GameSetting strings, MessageBox "Ok"/"Continue",
      bilingual book passages); remove each from the allowlist when done.
      Batched by record family in `docs/evidence/191/20260903-untranslated-inventory.md`.
      The section is empty; deliberately English words moved to permanent
      sections with a reason each.
  - [x] 1. Allowlist hygiene: move the deliberately-English words
  - [x] 2. GameSettings: class names (scripted) + Bloodmoon UI strings
  - [x] 3. Faction ranks + the untranslated dialogue topic ids
  - [x] 4. Item/NPC/Cell names with an English word left in
  - [x] 5. Fully untranslated dialogue + MessageBox/Choice script literals
  - [x] 6. Interjections (Growl!, *burp*, *gasp!*, Ouch, Hey)
  - [x] 7. Duplicated English clauses in books
  - [x] 8. Duplicated English clauses and stray English in dialogue
  - [x] 9. Stray English in books
  - [x] 10. O3 term decisions (Warlock, drakes, Master/Mistress, ...)
  - [x] 11. "Miner Arobar": kept as a proper name, allowlist move only
  - [x] 12. "lords" -> "señores", topic "Lords Daedra" -> "Señores Daedra"
- [x] `just typecheck`: English head noun implies an item kind ("Ring",
      "Helm", "Robe", "Shield") but the Spanish names another. 4 hits, 3
      real (signet ring, kwama egg sack, a scroll named as a note)
- [x] Grammar and agreement pass on names: ~200 heuristic hits, 24 real
      (17 "Fortalecer X" potions with a masculine quality adjective, a
      feminine claymore, three plurals, three female Dreamers)
- [x] Done: `just typecheck` reports zero mismatches

## 3. Term consistency for names

Settle terms before prose passes so prose is written against them.

- [x] Decide Chest: Cofre (DECISIONS 16; drove 239 lint rows)
- [x] Decide the other 12 judgment calls in the glossary report
      (`docs/evidence/191/20260904-term-decisions.md` is the decision sheet)
- [x] Decide whether "Sanguíneo/a" agrees with the effect or the item:
      the effect, "Cinto de Negativa Sanguínea" (DECISIONS 21; 5 records
      agreed with the item)
- [x] Decide Greaves (Grebas), Helm (Casco), Bracer (Brazal) and
      Gauntlet (Guantelete): DECISIONS 18. Belt is Cinturón with Cinto as
      the length variant: DECISIONS 20
- [x] Rename pass over the name-field lint rows: `glossary.py fix`
      (`just lint-fix`) rewrote 469 names from the glossary and
      `glossary-fix.tsv`; 40 more were done by hand, being the eight names
      that pass the 31-character limit, the Muñequera -> Brazal agreement
      fixes, the eleven claymores and the five Sanguine names
- [x] Extend `glossary.tsv` from the remaining candidates list: the
      candidates report is exhausted; 27 recurring container, plant and
      creature names added, "Ordinator" unified on ordenanza (see git log
      2026-09-04, DECISIONS 50)
- [x] Correct Verminous Fabricant from "Fabricado abichado" to
      "Fabricado verminoso" (DECISIONS 43)
- [x] Done: `just lint` reports zero name-field divergences; the 421
      prose divergences are carried into pass 6

## 4. Sentence case for names

One scripted pass and one commit, run before the prose passes so that
dialogue and books are written against final casing (DECISIONS 2 is
superseded). Sizing in `docs/evidence/191/20260903-case-inventory.md`.

- [x] Build the proper-noun table (people, places, gods, factions,
      artifacts that keep their capital) and the phrase exception list
      (now `layers/core/tables/proper-nouns.tsv` and `layers/core/tables/case-exceptions.tsv`,
      sizing in `docs/evidence/191/20260904-case-dryrun.md`)
- [x] Convert every name field and `glossary.tsv` from Title Case to
      sentence case ("Zapato común", "Espada de hierro"); commit as one
      mechanical diff (4625 names, 101 glossary rows)
- [x] Review the doubtful conversions and the AMBIGUOUS table rows: 8
      words lowercased, 12 names corrected by hand, each recorded in the
      tables so the pass stays idempotent
- [x] Decide demonym capitalization across names and dialogue: lower
      case (DECISIONS 30), run over names with
      `sentence_case.py --demonyms` and over prose with the new
      `demonyms.py` (retired, TOOLING 213; 8312 replacements in 4441 records)
- [x] Update GUIDELINES.md "Names"; add the DECISIONS entry (30)
- [x] Done: `just lint` and `just typecheck` clean; no Title Case name
      left outside the proper-noun table

## 5. Variety: neutral Latin American Spanish

The upstream is castellano; the target is neutral Latin American Spanish
with Mexican tie-break (DECISIONS 39). Done before prose because
naturalness is judged against the target variety.

- [x] `tools/checks/variety.py` / `just variety`: report vosotros forms, the
      "os" clitic, vuestro, second-person-plural verbs and the peninsular
      lexicon in `variety-lexicon.tsv`; inventory in
      `docs/evidence/191/20260904-variety-inventory.md`
- [x] Decide the register allowlist: 51 records keep vosotros / vos
      reverencial (22 Lessons volumes, sermons and scripture, Dagoth speech,
      7 archaic-English records) in `variety-keep.txt`; review in
      `docs/evidence/191/20260904-register-draft.md`. Deity dialogue stays plain.
- [x] Extend `variety-lexicon.tsv` from the inventory; settle the
      replacement for each word (coger, vale, venga, enfadar, ...)
- [x] Pilot: 30 dialogue lines, Sonnet writes, Opus verifies, batch
      dry-run checks between; 25/2/3 accepted/corrected/disputed, so this
      is the workflow for the pass (DECISIONS 40)
- [x] Lexicon sweep over names (few hits expected); glossary lines updated
- [x] Dialogue text, all categories, in reviewed batches: 665 lines in 45
      chunks through `translate-batches` (525 accepted, 105 corrected, 38
      disputed; `docs/evidence/41/20260904-dialogue-disputes.md`)
- [x] Decide the 38 dialogue disputes (Fable review, owner approval);
      coger and vale tables rewritten by sense (DECISIONS 41)
- [x] Script literals (67 records, 7 chunks): MessageBox dismiss buttons
      are "Aceptar", matching sOK
- [x] Magic effect descriptions, game settings, item names and the
      remaining dialogue (147 items, 10 chunks); Peach -> durazno in the
      glossary
- [x] `just ctx`: English, speaker, filters, journal, neighbours, twins and
      protected phrases in one call; alignment fallback by topic and
      filters recovers 2979 dialogue rows
- [x] Books (135 records, 106 chunks, Opus writes and verifies: 62
      accepted, 67 corrected, 13 disputed; `docs/evidence/42/20260904-book-disputes.md`)
- [x] Decide the 13 book disputes; forms of address inside books follow
      the characters, usted upward (DECISIONS 42); sweep over 13 books
- [x] "haber de", "llevar razón", "atracar" batch (97 dialogue records,
      21 books)
- [x] Done: `just variety` reports 0 hits outside `variety-keep.txt` (82
      records kept: 27 deliberate misspellings, 55 archaic register or
      invented language); `just spell` 0, `just lint` name rows 0,
      `just typecheck` 0, `just build` clean

## 6. Naturalness in prose

Dialogue and books. Subjective; work by quest or topic in reviewed batches.

- [x] Choose a batching unit (journal quest, dialogue topic, or book) and a
      review workflow (subagent proposes, human approves): quest units for
      quest lines and journal text, topic units for the rest, one book per
      unit, about 1645 units (DECISIONS 48, `docs/evidence/48/20260904-batching.md`,
      `tools/edit/prose_report.py`); the workflow is `translate-batches.js`
      with the brief `docs/briefs/20260904-prose-brief.md`
- [x] Lowercase the demonym in the topic ids that still carry a capital
      ("cultura Imperial", "ruinas Dwemer") with `rename_topic.py`: 108
      ids renamed (commit ccf1519); the 14 DELETED English topics and the
      named "Oficina Imperial del Censo e Impuestos" keep theirs
- [x] Two DialogueInfo ids exist twice with different content: both are
      vanilla reuse, and 98 ids are like that. The tools now key records by
      (type, id, topic) (DECISIONS 45, commit 1c2310a); Neminda's Ascenso
      copy carried the Thieves Guild text and is fixed (ac54a19)
- [x] Audit the other 97 duplicated ids copy by copy against their own
      English (`docs/evidence/45/20260904-duplicate-ids.md`): 305 copies fine, 3
      more Requisitos/Ascenso copies carried another entry's text, fixed
      (b266a59); `align.py` now pairs sibling topics one-to-one (18bc961)
- [x] Drop the pre-2010 accents on demonstratives (ésto, éso, éste, aquél):
      1214 occurrences in 1113 records (24f6778), plus the six in Say
      subtitles, which spell/variety/batch now scan (a6bdd57)
- [x] Pass 4 residue: nine names kept a capitalized small word ("Un juego
      En La cena") (b49220a); "Fragment: On Artaeum" is "sobre Artaeum"
      (1b0b980); "a por" was only caught after ir, now after every verb:
      34 records and one Tribunal topic id (see git log)
- [x] Gyna to Prince Sylon in bookskill_illusion5: the pair stays tú and
      the honorific becomes the bare vocative "Alteza" (14c7975). The
      Helseth dinner book (BookSkill_Alchemy1) has guests on tú with "Su
      Alteza" to a prince; that is a books-batch question, not a one-liner
- [x] Leísmo: "matarle" 49x vs "matarlo" 25x; Latin American Spanish
      uses lo/la for a direct object. Decided: normalized (DECISIONS 47,
      `leismo.py`, retired by TOOLING 213); the unambiguous class is scripted, the rest
      (`docs/evidence/47/20260904-leismo-check.tsv`) is finished inside the batches
- [x] Rank words in prose (Ordenanza 308x, Maestro, Adalid, Apóstol) are
      still capitalized while names lowercase them: decided lower case
      (DECISIONS 46, brief in `docs/briefs/rank-words.md`), run with
      `ranks.py` (retired, TOOLING 213): 5912 occurrences in 3031 records plus 128 by
      hand, 48 topic ids (fe1600b, 48cb3a1, 56557ef), diff sample-verified
- [x] Book title headings inside book text are still Title Case: 251 books
      sentence-cased with `book_headings.py` (retired, TOOLING 213; DECISIONS 44, 322238c);
      titles cited inside prose are left to the prose batches
- [x] Inventory of calques and English word order: literal idioms,
      progressive tenses, over-frequent "Vale", English punctuation:
      `docs/evidence/49/20260904-calques-dialogue.md` and `-books.md` with regex
      tables; the rulings they needed are DECISIONS 49
- [x] Fix the 421 prose glossary divergences: 684 by the time the
      checker matched across line breaks; 4 left (glass, DECISIONS 50),
      238 sense splits recorded in `prose-ok.tsv`
- [x] Reconcile the eight Bloodmoon journal-title copies exposed by
      provenance-aware alignment: nine term findings resolved using the
      approved terms and live Tribunal copies (DECISIONS 81)
- [x] Main quest dialogue (Morrowind): 81 units in six workflow runs,
      about 2200 records; disputes and the rules they taught in
      `docs/evidence/51/20260904-prose-disputes.md` (DECISIONS 51, 52)
- [x] Faction and side quest dialogue (Morrowind): 142 dialogue units in
      eight workflow runs and 41 journal units in one, about 5600
      records; disputes in `docs/evidence/51/20260904-prose-disputes.md`
      (DECISIONS 53 to 60)
- [x] Generic topics, greetings and persuasion (Morrowind): 254 topic
      units and 16 persuasion units in nine workflow runs, about 8700
      records; disputes in `docs/evidence/51/20260904-prose-disputes.md`
      (DECISIONS 61 to 74)
- [x] Tribunal dialogue and journals (runs 26-30; DECISIONS 75-78, 82-84)
- [x] Bloodmoon dialogue and journals (runs 31-51 plus the game-opening
      unit; DECISIONS 86-136 for the run entries, 135 for the opening)
- [x] Books: runs B01-B25, every required book reviewed once (DECISIONS
      273-309; run log in STATUS.md)
- [x] Protected books: the 30 Book records in `variety-keep.txt` and
      `spell-nofix.txt` that the plan cannot reach, reviewed by hand
      (DECISIONS 312; run P01, DECISIONS 313)
- [x] Done: every required batch reviewed once; the optional voice
      units stay a backlog outside the done test (DECISIONS 311, 312)

## 7. Flavor and whimsy

Names where 1:1 is flat and a bolder rendering fits the world.

- [x] Artifact and unique item names: 809 reviewed, 174 renamed by family
      (Quebrantador, Tenedor de la horripilación, Sortija laberíntica, the
      one-word robe coinages, Foe- coinages, puño córneo, cangrejo topo,
      demoniaco/diabólico), 6 topics renamed; 9 rows held behind the
      legacy-term freeze (DECISIONS 156)
- [x] Creature names: 396 reviewed, 36 renamed by family (ancestral, de
      carga, Señor + species, mayor/horrendo ladders, Netch vaca, guardaluz,
      domajabalíes, Jabalí colmilludo), 4 topics renamed; 13 rows held
      behind the legacy-term freeze (DECISIONS 154)
- [x] NPC epithets and titles: 392 reviewed, 120 renamed (generic labels
      to sentence case, epithet senses, bynames rebuilt on both halves,
      gang names after the name, francotirador, Minero de huevos, Arpía
      glacial, Herd/Star/Broder restored), The Good Beast casing closed
      (DECISIONS 155)
- [x] Spell names: 858 reviewed, 205 renamed by family, 7 disease topics
      renamed, 11 coinages (DECISIONS 152); the deferred naming items
      (wolfgiver pair, homonym topics, Blue Fin casing, book gold sums)
      closed with it (DECISIONS 153)
- [x] Book titles: 635 reviewed, 234 renamed by kind and series, 4 topics
      renamed, 17 rows held behind the legacy freeze, Oblivion swept
      corpus-wide (DECISIONS 157)
- [x] Raise the other 15 volumes of the 36 Lessons to the sermon register
      (vosotros / vos reverencial) so all 37 read in one voice; hand-raise
      the quoted blessing and incantation in The Real Barenziah 1 and 4
      (7 volumes changed under the written convention, 8 already
      conformed; Barenziah 4 raised, Barenziah 1 already was; DECISIONS 158)
- [x] Each change recorded in `layers/core/terms/` with decision references; `just lint` clean after
      (13 terms added for the hand-applied and skipped names, entries 153 and 158
      included; 7 common-word names recorded in the entry, 5 frozen behind
      their `.legacy` terms; DECISIONS 159)

## Deferred

- [ ] Split lines that gender the player by player sex (DECISIONS 243): a
      female DialogueInfo with the PcSex filter placed right before each
      masculine line, a pair list, and a lint so one half of a pair cannot
      change without the other. Research and design:
      `docs/evidence/243/20260923-t58-gender-research.md`, candidates from
      `docs/evidence/243/20260923-t58-candidates.py` (about 2300 lines). Before
      starting, solve the lost topic link: the feminine word often no
      longer contains the topic id ("forastera" vs the topic "forastero",
      459 lines; "mi amigo", "eres el Elegido", "ser curado"), so the
      female line would lose its clickable link. Journals, script
      MessageBoxes and game settings cannot be split and need another
      answer. The female version says "señora"/"hermana" where the English
      says "sir"/"brother" to either sex (owner, 2026-09-23). Current
      design: `docs/plans/20261015-player-sex-split-design.md`; it waits on
      the owner's in-game smoke test, `docs/evidence/243/20261016-smoke/STEPS.md`
      (TODO.md "Owner").
- [ ] After 0.0.1, replace the upstream art in `layers/core/assets/` (the book maps in
      `layers/core/assets/Bookart/`, the menu and journal textures in `layers/core/assets/Textures/`)
      with the project's own (DECISIONS 348(6)).
