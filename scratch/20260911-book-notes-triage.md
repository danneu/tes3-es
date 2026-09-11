# Triage of the September 4 book notes (2026-09-11)

The two notes `scratch/20260904-book-disputes.md` (13 disputes, 67
corrections, 3 proposed rule changes) and `scratch/20260904-book-oneoffs.md`
(three scripted one-offs, 6 owner questions, 3 observations) were the last
open items the STATUS "Books" deferred bullet pointed at. Every item in them
is sorted below. The live brief for books run 03+ is
`scratch/20260909-books-brief.md` (the 20260910 one is the pass 7 *titles*
brief and is closed); the class (b) rules were added to it as "Carried over
from the September 4 pass".

Counts: **(a) settled and applied 19 - (b) rule for the live brief 6 -
(c) open owner call 2 - (d) obsolete 3.**

## (a) Settled and applied

1. **The 13 disputes.** DECISIONS 42 adopts them as reviewed (6 writer, 1
   reviewer, 6 third rendering) and its status is `applied`. Spot-checked in
   `src/`: `Lo esencial que tienes que recordar` and `tengo que recordar`
   (BookSkill_Marksman2), `Usted y Justin eran tan buenos amigos, Majestad`
   (bk_RealBarenziah5), `Su Impiedad` x5 with `Me pidió usted` and `le ruego
   a Su Impiedad` (BookSkill_Alchemy1), `Creo que tienes razón`
   (BookSkill_Spear2), `Algunos de sus científicos` (BookSkill_Axe3), `se le
   había resbalado del dedo` (bk_poisonsong7), `damas tan finas como usted`
   (bookskill_marksman4), `a la espera de sus órdenes` (bk_shishireport).
   Commit `0e15ef50`.
2. **The 67 verifier corrections.** Applied with the batch in `4a0c73ed`.
   The two that were only *noted* are class (b) below.
3. **The address rule** (proposed rule change 1): DECISIONS 42, GUIDELINES
   "Variety", and the brief's "Address between characters" section. The
   Helseth dinner address the STATUS bullet named is one of its rulings and
   is both in the brief and in `src/`.
4. **The follow-up sweep** DECISIONS 42 asked for (the books that pass had
   migrated to tú-plus-honorific: the 2920 series, heavy armor 4,
   speechcraft 4, hand to hand 5, marksman 4): commit `0e15ef50`,
   "usted-upward address sweep over 13 books". `bookskill_heavy armor4` now
   reads `Se esfuerza demasiado, señor`. `BookSkill_Conjuration3` is not in
   `variety-keep.txt`, as the entry required.
5. **The `haber de` batch** (proposed rule change 3, first half): row 60 of
   `variety-lexicon.tsv`, 97 records in `0e15ef50`.
6. **`llevar razón`** (same rule change): row 61 of `variety-lexicon.tsv`.
7. **The topic-link false positive** (proposed rule change 2): `scripts/
   batch.py` no longer runs the topic check on Book records (the comment at
   line 615 names the town of Vos), and the brief says `protect` is empty on
   a book.
8. **"A book's address system is one unit"** (proposed rule change 4): the
   brief, "One form per ordered pair of characters per book, and a change to
   one pair brings that pair's other lines with it."
9. **One-off A, `sólo` -> `solo`** (535 occurrences, 224 records): applied.
   The only `sólo` left in the Book files is inside a `_note` field quoting
   deliberate uneducated speech.
10. **One-off B, the scroll incantation**: 81 + 2 = 83 records now read
    `¡AY DE TI!` (Morrowind 81, Bloodmoon 2), which is owner questions 1 and
    2 as decided.
11. **One-off C, interior section headings**: 155 lines converted, the 97
    held lines settled row by row in `scratch/20260904-book-sections.tsv`.
    The rule now lives in the brief's "Titles, headings and citations".
12. **Owner question 4** (the two song scrolls): `Canción del Abuelo
    Escarcha` and `Canción del Tío Repartedulces` in `src/`.
13. **Owner question 5** (cell names inside guidebook headings): converted.
14. **Owner question 6, month names**: settled by DECISIONS 143 and swept in
    books run B01 (`5822e10f`). The brief's "Calendar and dates" section
    carries the twelve names; `Deshielo` is gone from the Book files and
    every month reads in its canonical form. One record still holds a
    residue - class (b) below.
15. **Epithets** (the STATUS bullet): the brief's "Terms, names and
    epithets" bullet, and the heading rulings that held `Dios de los
    Gusanos`, `Nuevo Templo` and `El Dios Dragón y el Dios Ausente` as
    skips.
16. **Truncated books** (the STATUS bullet): the brief's "Lost and doubled
    text" section names the length ratio test and the known cases
    (`sc_elementalburstfire` 81 chars, `bk_BriefHistoryEmpire1_oh` 2466
    against its twin's 5806, `bk_BM_Stockcert`, the Thirsk pair). All three
    are still in the remaining plan, so a run reaches them.
17. **Genre, verse, letters, manuals, play scripts, markup-only records**:
    the brief's "Genres and their register" already carries every register
    ruling the September 4 notes made.
18. **`bk_kagrenac'stools`** (the unrelated-change correction): the upstream
    verb was restored in the same batch.
19. **The `--apply` round trip audit** of the three scripts: done and
    reported in the one-offs note; the commits are in `git log 2026-09-04`.

## (b) Settled as a rule, not yet applied - added to the live brief

All six reach a run: every record named is still in
`scratch/20260904-prose-plan.tsv` at plan row 49 or later.

1. **Invoice, contract and recipe list lines** (owner question 3, "leave
   them to the books batch"): 28 lines in `bk_clientlist`,
   `bk_contract_ralen`, `bk_bartendersguide(_01)`,
   `bk_letterfromllaalam(2)`, `bk_notefrombildren`, `bk_notefromferele`,
   `bk_pillowinvoice`. Verified still Title Case: `Espada Centella de
   Acero`, `2 Partes de Sangre de Traidores`, `Liquen Verde`. The rule: the
   line is not a heading; the item part takes the item record's name
   verbatim, the rest is sentence case.
2. **`bk_Dagoth_Urs_Plans`**: `seres del corazón` twice for English
   "heartwights" -> `espectros del Corazón` (DECISIONS 66). This closes one
   of the two deferred `terms/legacy/prose-ok.tsv` rows the STATUS bullet
   named; the other is class (c).
3. **`bk_a1_1_packagedecoded`**: six lower-case `su Majestad` and
   `caballero-Errante de la Orden imperial`, the rank-pass residue the
   one-offs note observed. Still present.
4. **`bk_InvocationOfAzura`**: `el 3 del Fuego de la Chimenea` for
   Hearthfire -> `Fuego del Hogar`. The last month residue in the Book
   files.
5. **Two defects recorded but left standing** by the September 4 verifier,
   both confirmed still in `src/`: `bk_RealBarenziah5`, `Puso los ojos en
   blanco` ("His eyes turned blank") and `¿Sentimientos?  Si.
   Sentimiento.` ("Regret? Yes. Regret."); `BookSkill_Destruction5_open`,
   `un simple camiseta` and `Sus caballos` for "Their horse".
6. **`bk_Artifacts_Tamriel` / `bk_Yagrum's_Book`**: 17460 against 17445
   characters, so the DECISIONS 50 unification is still 15 characters short.
   The brief's twins bullet said "identical Spanish", which is wrong for
   this pair: DECISIONS 50 keeps the two intro paragraphs different and
   shares only the artifact list. The added rule says so.

## (c) Still open - owner calls

### 1. "glorifica" versus "honra" for English "honors"

The September 4 dialogue pass kept the writer's `glorifica` in
`15906308612994716580` ("He honors blood of the tribe unmourned", the sixth
trial) and wrote that "the same verse lives in a book, the books batch
settles both together" (`scratch/20260904-prose-disputes.md`, dispute 8).
The book is `bk_a2_1_sevenvisions`: `Él glorifica la sangre de la tribu no
compungida.` The same verb carries English "honors" in
`bk_a1_4_sharnsnotes` (`El Templo glorifica a San Nerevar`, English "The
Temple honors Saint Nerevar"), `bk_NerevarMoonandStar` (twice) and
`bk_fellowshiptemple`; eleven Book records and three Dialogue topics use
`glorificar` in total.

- **Recommendation: `honra` / `honrar` for "honor", keeping `glorificar` only
  where the English says "glorify" or "exalt".** The English distinguishes
  them: the Temple *honors* a saint and Nerevar *honors* blood owed to a
  tribe; "glorificar" is to render glory to a god, which reverses the
  direction in the sixth trial (the Incarnate is not worshipping the tribe)
  and overstates the Temple's veneration. A prophecy verse reads plainer for
  it: `Él honra la sangre de la tribu no llorada.`
- **Rejected: keep `glorifica` everywhere**, on the ground that the dialogue
  twin already says it and the books would then follow the corpus. It buys
  consistency with one line that was itself deferred to this decision, and it
  keeps a sense error in a prophecy the game quotes repeatedly.
- Scope if accepted: the verse in `bk_a2_1_sevenvisions` plus its Dialogue
  twin `15906308612994716580` (topic `las Siete Visiones`), and the "honors"
  occurrences in the other books as their runs reach them. The Dialogue line
  is outside the books pass, so it needs a one-line sweep of its own.

### 2. `bk_vivecs_plan` is keep-listed, so its heartwight row cannot close

`terms/legacy/prose-ok.tsv` holds two deferred Heartwight allowances "until
the book pass". One is `bk_Dagoth_Urs_Plans` (class (b) above). The other is
`bk_vivecs_plan`, whose `cualquier otro conectado al Corazón` renders English
"any surviving Heartwights" - but the record is row 35 of `variety-keep.txt`
("Vivec's own writing to the Nerevarine") and is therefore absent from
`scratch/20260904-prose-plan.tsv`. No books run will ever reach it.

- **Recommendation: fix the phrase by hand in the same commit as
  `bk_Dagoth_Urs_Plans`** - `y con cualquier espectro del Corazón que
  sobreviva` - and leave the `variety-keep.txt` row alone. The keep row
  protects the record's archaic register from a variety rewrite; it was never
  meant to exempt a settled glossary term, and a hand edit of one noun phrase
  does not touch the register.
- **Rejected: remove `bk_vivecs_plan` from `variety-keep.txt` so a run picks
  it up.** That hands Vivec's sermon-voice text to a full rewrite for the
  sake of one noun, and the keep row is also the registry entry that stops
  `just replace` and the lint-fix scripts from touching the record
  (TOOLING 181).

## (d) Obsolete

1. **`atracar` -> `asaltar` in `variety-lexicon.tsv`** (proposed rule change
   3, third item; named in DECISIONS 42). The row was never added, and it
   should not be: `bookskill_marksman4`, the only highway-robbery use, was
   fixed by dispute 9 (`asaltar en los caminos`). Every remaining `atracar`
   in `src/` - three in the Book files, three in Dialogue - is the nautical
   sense (a ship docking), which is neutral Spanish. A lexicon row would
   produce six false positives and no hits.
2. **`bk_Artifacts_Tamriel`'s untranslated English heading words**
   (`El Azote Daedric`, `Malla Dragonbone`, `Medialuna Daedric`), kept in the
   one-offs table "in case they come back". They have not: no `Daedric`,
   `Dragonbone` or `scuttle` survives in either artifact book. The brief's
   "Untranslated English words" rule covers any recurrence.
3. **The one-offs note's dry-run caveat** ("another agent is writing `src/`,
   every dry run has to be repeated at apply time", the 463 -> 465 `sólo`
   drift). The three scripts ran and committed on 2026-09-04; the counts were
   a pre-apply measurement and nothing depends on them now.

## Draft DECISIONS entry

Class (b) item 1 governs nine records and class (b) item 6 corrects a rule
the brief stated wrongly, so the carry-over does affect more than one record
and earns an entry.

    ## 189. The September 4 book notes are closed into the books brief (2026-09-11)

    Context: the two notes of the September 4 book pass
    (`scratch/20260904-book-disputes.md`, `scratch/20260904-book-oneoffs.md`)
    were the last thing the STATUS "Books" deferred bullet pointed at. Their
    13 disputes and 67 corrections were applied under entry 42, and the three
    scripted one-offs under entry 49 (6), (7) and (8), but six items were
    explicitly parked "for the books batch" and had no home once books run 03
    resumed: the invoice and recipe list lines (owner question 3), the two
    deferred Heartwight `prose-ok` rows, the rank residue in
    `bk_a1_1_packagedecoded`, a month residue, two recorded-but-unfixed
    meaning errors, and the unfinished `bk_Artifacts_Tamriel` /
    `bk_Yagrum's_Book` unification.

    Decision: the six become rules of `scratch/20260909-books-brief.md`
    ("Carried over from the September 4 pass"), each naming the records that
    carry it, and are fixed as those records reach a run. Two of them settle a
    rule rather than a record: a list line in an invoice, contract or recipe
    is not a heading, so the item part follows the item record's name verbatim
    and the rest of the line is sentence case (9 books, 28 lines); and the
    `bk_Artifacts_Tamriel` / `bk_Yagrum's_Book` pair shares one text only from
    the artifact list on, the two intro paragraphs staying different as entry
    50 wrote, so the brief's blanket "identical Spanish" is corrected. The
    `atracar` -> `asaltar` lexicon row entry 42 announced is dropped: the one
    robbery use was fixed by hand and the six survivors are all the nautical
    sense. Triage in `scratch/20260911-book-notes-triage.md`.

    Rejected: leaving the notes as the standing reference, which had a
    resuming run read two September 4 working files to find six live rules;
    and adding the `atracar` row for symmetry with entry 42, which would flag
    six correct sentences and nothing else.

    Consequences: `scratch/20260909-books-brief.md` gains one section; the
    STATUS "Books" deferred bullet shrinks to the two open owner calls
    ("glorifica" versus "honra", and `bk_vivecs_plan`'s keep-listed Heartwight
    row); `scratch/20260904-book-disputes.md` and
    `scratch/20260904-book-oneoffs.md` are history, not a queue.

    Status: applied (brief and STATUS); the record fixes land with their runs.
