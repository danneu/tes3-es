# Pre-release evaluation: the reading set (2026-10-19)

This is a read-only preparation. Nothing in `src/` was changed, and no
reader has been launched. Files in `scratch/20261019-eval/`:

- `pick.py`: selects the items and writes `items.json`, `tally.tsv` and
  `sample-meta.json`.
- `build.py`: writes `chunks/`, `manifest.tsv` and `chunks.tsv`. It reads
  the context that `scripts/batch.py extract` wrote to `work/ctx.json`.
  The command is in its docstring.
- `show.py`: the readers' pager.
- `brief.md`: the readers' brief.
- `findings/`: where readers write, one file per chunk.

To rebuild:
1. `env MW_DATA=... just align`
2. `python3 scratch/20261019-eval/pick.py`
3. the batch extract named in `build.py`
4. `python3 scratch/20261019-eval/build.py`
5. `python3 scratch/20261019-eval/add_journals.py`, which writes the
   batch-extract report for its journal ids on the first run, then the
   batch extract into `work/ctx-journals.json`, then
   `add_journals.py` again. It writes chunks 16-18.

The data is `just align` of 2026-10-19 (45,045 fields, the same count as
340's run).

`manifest.tsv` lists every item, one row each, with these columns:
chunk, tier, set, category, sub, type, id, field, topic, plugin and
english_words.
- Rows with tier `read` are the reading set.
- Rows with tier `cut` are the set A items the trim leaves out. Their
  chunk is `-`.

## Size

English words are counted the way 340 counted them: words of letters,
digits and apostrophes, with HTML tags stripped.

| | Items | English words |
|---|---|---|
| Set A, read: chunks 01-09 | 3,987 | 76,734 |
| Set A, read: main-quest journals, chunks 16-18 (added 2026-10-19) | 694 | 22,291 |
| **Set A, read in all** | 4,681 | **99,025** |
| Set A, cut by the trim | 3,171 | 115,078 |
| **Set A untrimmed** | 7,852 | **214,103** |
| Set B (sample) | 440 | 50,184 |
| **Reading set (A read + B)** | 5,121 | **149,209** |

The owner chose "trimmed + all main-quest journals". So chunks 16-18 add
every main-quest journal the first trim had cut, under the corrected
Bloodmoon list (see "Bloodmoon main line" below). The untrimmed set A grew
from 199,674 to 214,103 words because that correction adds journals and
their dialogue. That is about 27 chunks of 8,000 words, far more than 10,
so set A stays trimmed (see "Trim" below). The reading set is 18 chunks.
`add_journals.py` wrote chunks 16-18 and rewrote `manifest.tsv` and
`chunks.tsv`. It did not touch set B, `items.json` or chunks 01-15, which
readers already had. The untrimmed figure leaves out the 50 NPC-only class
descriptions (about 225 words), which no player sees.

### Set A by category (read tier)

| Category | Items | EN words | What it is |
|---|---|---|---|
| opening | 38 | 1,846 | DECISIONS 135's unit: the 18 CharGen scripts and the 20 census-office lines (`tmp/opening.tsv`) |
| ini | 60 | 1,489 | `ini/Morrowind.json`: the class quiz (10 questions with 3 answers each) and the level-up messages |
| l10n | 177 | 1,021 | `data/l10n/OMWEngine/es.yaml` against OpenMW's English |
| gmst | 1,041 | 3,238 | every string GameSetting except the Xbox and disc messages |
| descriptions | 216 | 7,306 | the 10 races, 13 birthsigns, 21 playable classes, 27 skills, 8 attributes and 137 magic effects |
| names | 479 | 1,056 | the common item and spell names (see below) |
| persuasion | 483 | 5,772 | every Persuasion response (Admire, Bribe, Intimidate, Taunt, Info and Service Refusal) |
| greeting | 481 | 10,204 | generic greetings (296 lines, 6,327 words) and those of Seyda Neen and Balmora (185 lines, 3,877 words) |
| generic topics | 456 | 22,628 | the topics every NPC answers: lines open to anyone (317 lines, 15,638 words) and lines placed in Seyda Neen or Balmora (139 lines, 6,990 words) |
| main-quest journals | 111 | 3,506 | A1 (chunks 07-09) |
| main-quest journals, the rest | 694 | 22,291 | A2-CX, the TR_ main line, the Bloodmoon main line (chunks 16-18) |
| main-quest dialogue | 445 | 18,668 | lines whose filters name an A1 journal |

The l10n English is `references/openmw/files/data/l10n/OMWEngine/en.yaml`
in the local OpenMW `stable` checkout, the same reference `just l10n`
pins to. Nothing was missing at the source. The other l10n contexts
(Interface, Calendar, OMWControls and the rest) were not asked for and are
not in the set.

The ini English is the game's own
`$MW_DATA/../Morrowind.ini`, paired by section and
key the same way `scripts/ini_text.py batch` pairs them.

## Set A: definitions and choices

- **Main quest.** The prefixes were checked against the full journal list
  of the three plugins.
  - Morrowind: every `A1_`, `A2_`, `B1_`..`B8_` (including B2a-c),
    `C0_`, `C2_`, `C3_` and `CX_` journal. CX_BackPath is the main
    quest's alternative path.
  - Tribunal: the unnumbered `TR_` journals. These are Almalexia's and
    Helseth's line: DBAttack, DBHunt, Assassins, Champion, ShrineDead,
    MissingHand, Bamz, KillGoblins, ShowPower, MazedBand, SothaSil,
    Blade and MHAttack.
    - TR_Assassins and TR_Champion are Helseth's strand but share the
      prefix, so they are kept.
    - The numbered `TR05_`..`TR09_` journals are the Royal Palace side
      quests and are left out.
  - Bloodmoon: see "Bloodmoon main line" below. It was corrected after
    reading the journals.
- **Bloodmoon main line** (corrected 2026-10-19 by reading every BM_
  journal's entries).
  - The first list was BM_Rumors, BM_CariusGone, BM_SkaalAttack, the five
    rituals, BM_Beasts and BM_WildHunt. It came from memory, and it left
    out the steps that connect them.
  - The journals show this chain:
    - BM_Rumors: "An Island to the North";
    - BM_Smugglers: its last entry is "the Fort has been attacked in my
      absence", which starts the next quest;
    - BM_CariusGone: it ends with an order to earn the Skaal's trust;
    - BM_Stones, the Skaal test of loyalty: it is the six rituals, Water,
      Earth, Trees, Wind, Sun and Beasts ("I have completed all the six
      rituals");
    - BM_Trial, the test of wisdom;
    - BM_Draugr, the test of strength;
    - BM_Ceremony1, the Totem of Claw and Fang;
    - BM_BearHunt1, the Ristaag;
    - BM_FrostGiant1, Castle Karstaag;
    - BM_SkaalAttack, the siege of the village;
    - BM_WildHunt, Hircine's Hunt.
  - Added: BM_Smugglers, BM_Stones, BM_Trial, BM_Draugr, BM_Ceremony1,
    BM_BearHunt1 and BM_FrostGiant1.
  - Also added is the werewolf branch, the main line's alternative path in
    the way CX_BackPath is for Morrowind: BM_Ceremony2 (Dream of Hircine),
    BM_BearHunt2 and BM_FrostGiant2.
  - Left out: BM_Morale (the fort's rebellion), BM_WolfGiver (the
    lycanthropy cure), the other BM_ side quests and the East Empire
    Company (`CO_`).
  - The correction has a side effect on chunks 01-09, which stay as they
    are. 12 Bloodmoon lines already read in the greetings and
    generic-topic chunks now carry a Journal filter on a main-line
    journal, so they would count as main-quest dialogue. They are read
    once, where they are.
- **Main-quest dialogue** is any Topic, Greeting or Persuasion line with
  a Journal filter on a main-quest journal. Its act (and its chunk)
  comes from the first such filter.
- **Precedence.** Each line sits in one category only. The order is
  opening, main quest, generic topics, Persuasion, greetings.
- **Generic topics** (Spanish ids from topics.tsv): últimos rumores,
  pequeño consejo, pequeño secreto, mi oficio, Trasfondo, lugar
  específico, alguien en particular, Servicios and Entrenamiento.
  - Only "Services" and "Training" exist as service topics.
  - Barter, travel, spells, spellmaking, enchanting, repair and training
    are dialogue-window buttons. Their labels are GameSettings, already in
    chunk 01.
- **Greetings.** "Generic" here means no speaker and no cell filter. A
  race, class, faction or function filter is allowed, so these are the
  greetings any passer-by gives.
  - A literal reading (no filters at all) gives only 20 lines and 273
    words. That leaves out the disposition and race greetings every
    player hears, so the broader reading is used.
  - The place set is every greeting filtered to a cell whose name starts
    with "Seyda Neen" or "Balmora", plus every greeting by an NPC placed
    in such a cell in the English master: 122 NPCs.
- **Common names.**
  - Items are ranked by how many merchants (NPCs with a BARTERS_ service)
    carry the item, plus how many leveled item lists name it. The top 300
    distinct English names are taken.
  - Spells are every PC_START_SPELL spell, every race and birthsign
    spell, every disease and blight, and the 100 spells the most spell
    merchants sell.
  - That makes 479 names. Names whose English duplicates one already
    taken are dropped.
- **Voiced lines are left out of set A.** DECISIONS 341 read every voiced
  text in full, and a text fix there makes a clip stale. The opening's
  voiced Say lines and the one voiced census line stay in, because
  DECISIONS 135 treats the opening as one unit.
- **Keep-listed records are kept in set A** and tagged `keep`. The
  player sees them; a fix there is made by hand. One such item is in the
  set.
- **Which copy is shown.** A record in several plugins is shown as the
  copy that wins in load order (Bloodmoon > Tribunal > Morrowind). Where
  the copies differ, `copies_disagree` carries them all.

## Trim (visibility order)

What is kept is what every player meets in the first hours:
- the opening and the character-creation and UI text;
- every greeting, generic topic line and Persuasion response a player
  hears in Seyda Neen and Balmora or from anyone anywhere;
- the main quest up to the end of act A1 (Caius Cosades and the
  informants).

What is cut is listed below. The first rows are the ones to add back
first. The untrimmed set A is 214,103 words (199,674 before the Bloodmoon correction).

| Order to add back | Cut part | EN words | Why it was cut |
|---|---|---|---|
| (done) | All main-quest journals, A2-CX, TR_ and BM | 22,291 | restored as chunks 16-18 at the owner's call |
| 1 | Main-quest dialogue, A2 | 27,688 | later in the quest |
| 2 | Main-quest dialogue, B1-B8 | 21,859 | later still |
| 3 | Main-quest dialogue, C0-C3 and CX | 9,164 | the ending; C3 is mostly the whole island's reactions after Dagoth Ur |
| 4 | Main-quest dialogue, TR_ and BM main line | 27,966 | expansions (BM is 16,111 under the corrected list) |
| 5 | Generic-topic lines filtered to one named NPC | 8,725 | one speaker each |
| 6 | Generic-topic lines filtered to other towns' cells | 19,676 | per-town; Seyda Neen and Balmora are kept |

Rows 5 and 6 differ slightly from the first count. The corrected
Bloodmoon list reclassifies a few generic-topic lines as main-quest
dialogue.

## Set B: the sample (method of DECISIONS 340)

- **Method.** The same population definition and draw as 340's
  `sample.py` (scratch/20261016-sample-audit.md "Method"), with seed
  20261019.
  - Dialogue: DialogueInfo text of type Topic, Greeting, Persuasion or
    Journal. No sound_path. Not in spell-nofix.txt or variety-keep.txt.
    English and Spanish both non-empty. Plugin is the src/ directory that
    holds the record.
  - The 400 lines are split in proportion to plugin size, drawn with
    `random.Random(seed)` from each plugin's population sorted by topic
    and id.
  - Books: 10 per band from four bands by English word count (10-149,
    150-599, 600-1499, 1500+). Books under 10 words are left out.
- **Exclusion.** Lines in set A's read tier are removed from the
  population: 2,024 lines. Set B therefore estimates the error rate in
  the text set A does not read. Cut set A lines stay in B's population.
- **The population checks against 340.** 17,186 + 3,530 + 3,518 remaining
  + 2,024 excluded = 26,258, exactly 340's dialogue population. Removing
  set A, which is mostly Morrowind lines, moves the allocation from 340's
  292/54/54 to **284/58/58**. No id was drawn twice.
- **Books: a correction to 340, which needs the owner's attention.**
  - 340's script looked up a book's English by its exact-case id.
    `tmp/aligned.tsv` stores every Book id in lower case, so every book
    whose src id has a capital found no English and silently dropped out.
  - 340's 268 books (and its 396 "not keep-listed", 268 + 128) are
    exactly the books with all-lower-case ids.
  - The real population is 564 non-keep-listed books with text, 429 of
    them with 10 or more words. Band sizes are 173 / 104 / 95 / 57 books
    (9,803 / 36,060 / 95,997 / 119,744 words).
  - This draw uses the corrected population. 14 of the 40 drawn books
    have a capitalized id and could not have been drawn by 340.
  - The same bug understates 340's claim that "290 of the 396 books not
    keep-listed have now been read whole". The 290 are out of 564, and
    the uncovered book text is larger than 340 thought.
  - To reproduce 340's population exactly instead, filter `bpop` in
    `pick.py` to ids equal to their lower case.
- **The 290 books** already read whole for sense are not excluded. 340
  sampled from all books (as defined), so this draw does too. The 10-149
  band therefore re-reads short books the short-book audit
  (scratch/20261016-short-books-audit.md) already read, apart from the
  capitalized ids that audit never saw.
- **Drawn.** 400 dialogue lines (11,266 words) and 40 books (38,918
  words: 502 / 3,587 / 11,538 / 23,291 by band).

## Chunks

| Chunk | Set | Items | EN words |
|---|---|---|---|
| 01-opening-ui | A | 1,316 | 7,594 |
| 02-descriptions-names | A | 695 | 8,362 |
| 03-greetings | A | 481 | 10,204 |
| 04-persuasion-secret | A | 531 | 7,823 |
| 05-my-trade | A | 176 | 9,834 |
| 06-advice-rumors | A | 232 | 10,743 |
| 07-mq-a1-start | A | 232 | 9,313 |
| 08-mq-a1-informants | A | 196 | 7,013 |
| 09-mq-a1-vivec-zainsubani | A | 128 | 5,848 |
| 10-sample-dialogue-1 | B | 200 | 5,444 |
| 11-sample-dialogue-2 | B | 200 | 5,822 |
| 12-sample-books-1 | B | 9 | 9,733 |
| 13-sample-books-2 | B | 10 | 9,735 |
| 14-sample-books-3 | B | 10 | 9,721 |
| 15-sample-books-4 | B | 11 | 9,729 |
| 16-mq-journals-a2-b4 | A | 196 | 7,834 |
| 17-mq-journals-b5-cx-tribunal | A | 298 | 8,763 |
| 18-mq-journals-bloodmoon | A | 200 | 5,694 |
| recall-11 | B | 200 | 5,822 |

How the chunks were cut:
- Each chunk keeps one quest or one topic family together, so sizes
  range from 5,400 to 10,700 words.
- Chunks 03 and 06 run past 9,000 words to keep a topic family whole.
- The sample dialogue is split by alternate draw order, so each half
  keeps the plugin proportions. Inside a half, lines are sorted by plugin
  and topic.
- Books are packed by size into four chunks of about 9,700 words. 340's
  book chunks were 3,000-5,000 words.

- Chunks 16-18 keep each quest's entries together in index order.
  - 16 is acts A2 and B1-B4.
  - 17 is B5-B8, C0-C3, CX and the Tribunal main line.
  - 18 is Bloodmoon, in the order Rumors, Smugglers, CariusGone, the
    tests and rituals, the totem, the Ristaag, Karstaag, the siege and the
    Hunt, then the werewolf branch (Ceremony2, BearHunt2, FrostGiant2).
- **Read twice: 10 set-B items (348 words) are also in chunks 16-18.**
  These are main-quest journal entries the seed-20261019 draw had taken,
  when the first trim had left them out of set A. There is no re-draw.
  - The sample-chunk reading counts for set B's rate.
  - The 16-18 reading counts for set A's.
  - They are B2_AhemmusaSafe, B8_BackDoor2, B8_Nibani_2_Vivec, C0_Act_C,
    C3_DestroyDagoth, BM_BearHunt1, BM_Draugr, BM_Smugglers and two
    BM_FrostGiant1 entries. `manifest.tsv` has the ids.
  - Strictly, B's population (which removed only the read tier as it
    stood at draw time) now overlaps set A by these journals. The effect
    on B's rate is negligible: 10 of 24,234 lines.

**Readers: 19**, one per chunk plus one recall reader. Opus for all of
them, as in 340. The recall reader reads `recall-11.json`, a byte copy of
chunk 11 with only its name changed, and writes
`findings/recall-11.json`. Neither reader of chunk 11 sees the other's
findings.

## Comparing with 340

- **The comparable figure is verified MEANING errors (severity `error`)
  per 100 set-B dialogue lines.** brief.md "MEANING" copies 340's
  definition word for word, and its severity `minor` is 340's MINOR.
  - Set it against 340's 0.25 per 100 lines (Wilson 95% CI 0.04-1.4) and
    0.08 per 1000 English words.
  - Report it with a Wilson interval on 400 lines, and as a rate per 1000
    English words with an exact Poisson bound. Use the same formulas as
    340's `rates.py` (in the session scratchpad).
  - As in 340, the orchestrator checks every raised error against the
    English and its context before counting it.
- **Books.** Set the MEANING errors per 1000 words against 340's bound of
  0 in 33,353 words (pooled upper bound 0.11). Note that the population
  is now the corrected 429 books (see above).
- **Set A** gives a rate per 100 items and per 1000 words for the
  player-path text. It has no 340 baseline: set A is not a sample, and
  its MEANING count is a count, not an estimate.
- **NATURALNESS, CONSISTENCY and TYPO/GRAMMAR** have no 340 baseline.
  The nearest is 340's MINOR rate, about 2.75 per 100 dialogue lines and
  0.18 per 1000 book words. That figure mixed nuance loss, slips and
  calques, so compare it with the sum of all `minor` findings plus the
  non-MEANING `error` findings, and only loosely.
- **Recall.** Compare the two readers of chunk 11, as 340 did for D1 and
  B5:
  - the overlap on MEANING;
  - the overlap on each other kind.
  - Each reader's `items_read` and `english_words_read` must equal the
    chunk's totals before its counts are used.
