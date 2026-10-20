# Short-books audit: the whole 10-149 band and the books under 10 words (2026-10-16)

Read-only. Nothing in src/ was edited and nothing was committed. This
follows up scratch/20261016-sample-audit.md. That audit read only 10 of
the 132 books in the shortest band, and it left out the 128 books under 10
English words. It noted that a full read of this band would remove most of
the book uncertainty.

## Result

- Meaning errors: 0 in 250 books (about 7,117 English words).
- MINOR items: 4. They are in 3 books, and one of them is a name
  mismatch.
- The 10-149 band is now read in full: 122 books here and 10 in the
  sample audit, 132 of 132. The sample audit put the band's upper bound at
  about 37 errors by records or 45 by words. That bound is now an exact
  count: 0.
- The 128 books under 10 words, read in full, also have 0 meaning errors.

## Method

- Data: `just align` on 2026-10-16 (45,045 fields, the same count as the
  sample audit).
- Filters: the sample audit's own, reused from its sample.py through
  `load_keep`, `unesc` and `words`:
  - Book text only, with the English from tmp/aligned.tsv.
  - Not in spell-nofix.txt or variety-keep.txt, with ids compared
    case-insensitively.
  - English and Spanish both non-empty.
  - Words counted after HTML tags are stripped.
- Script: short.py in
  /private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/.
  Its output is in that folder's `short/` directory: the chunks T0 and
  S1-S7, brief-addendum.md, and results-*.md.
- The script reproduces the audit's populations exactly: 128 books under
  10 words and 132 books in the 10-149 band.
- The script finds all 10 of the audit's sampled books and skips them:
  - bk_notefromirgola, bk_ynglingletter, bk_6thhouseravings,
    bk_a1_2_introtocadiusus, writ_navil
  - sc_jeleen, bk_landdeed_hhrd, bk_pillowinvoice, bk_treasuryreport,
    note to hrisskar
- No id appears twice among the 250 books read, so no record can carry
  another plugin's English.
- Seven Opus readers worked from the sample audit's brief
  (sample/brief.md) plus a short addendum. The addendum covers:
  - whole-band coverage;
  - in-fiction forms, which are listed and not "fixed";
  - non-deliberate typos.
- Each reader covered one part:

| Chunk | Books | EN words | Meaning errors | Minor |
|---|---|---|---|---|
| T0 (under 10 words) | 128 | 483 | 0 | 0 |
| S1 | 43 | 1,030 | 0 | 1 |
| S2 | 24 | 1,009 | 0 | 0 |
| S3 | 19 | 1,047 | 0 | 1 |
| S4 | 14 | 1,017 | 0 | 0 |
| S5 | 11 | 1,096 | 0 | 2 |
| S6 + S7 | 11 | 1,435 | 0 | 0 |
| All | 250 | 7,117 | 0 | 4 |

- Coverage: each results file accounts for every record in its chunk
  (250 of 250).
- No reader reported an alignment doubt.
- Recall check:
  - The orchestrator read T0 (128 books) and S4 (14 books, 1,017 words)
    in full, on its own.
  - It agreed with both readers: no meaning error and no MINOR item.
  - T0 is almost all scroll inscriptions in the Daedric font, such as
    "WOE UPON YOU" for «¡AY DE TI!» (82 of them).
- Word counts are the script's: 483 for T0 plus 6,634 for the band, or
  7,117 in all.

## Meaning errors

None.

## MINOR items

Every span was checked with `rg -c -F`. None of them changes a fact.

- bk_fortpelagiadprisonerlog (src/Espanol - Morrowind/28_Book.json):
  - Current span: «Posada A Medio Camino» (rg -c: 1 in the file).
  - The English is "Halfway Inn". The cell is «Taberna A Medio Camino»
    (src/Espanol - Morrowind/30_Cell/1785_Pelagiad_Taberna_A_Medio_Camino.json),
    and so are 08_Script.json and 8 dialogue files.
  - Proposed: «Taberna A Medio Camino».
  - The same stray form is in one dialogue line in
    src/Espanol - Morrowind/31_Dialogue/1432_Ligereza_sanguínea.json.
    That line is outside this audit's scope, but a fix should cover both.
- bk_varoorders (src/Espanol - Morrowind/28_Book.json):
  - Current span: «llegaron a principios de esta semana» (rg -c: 1).
  - The English "earlier this week" means a few days ago, not at the
    start of the week.
  - Proposed: «llegaron hace unos días» or «llegaron esta misma semana».
- bk_a2_1_thestranger (src/Espanol - Morrowind/28_Book.json), the
  Nerevarine prophecy verse:
  - Current span: «y los cielos se vuelvan negros». It drops "choked"
    from "skies choked black". It is a fair poetic simplification.
  - Current span: «Aunque nacido de progenitores desconocidos». It drops
    "stark-born".
  - Each span appears twice in 28_Book.json: this book and a second copy
    of the verse in bk_a1_4_sharnsnotes. The sample audit read that book
    and did not flag the verse. Each also appears once in
    src/Espanol - Morrowind/31_Dialogue/2984_el_Extraño.json.
  - Any change must be made in all three places, or the quoted prophecy
    will disagree with itself. Leaving it is reasonable.

## In-fiction forms (correct as they are; do not "fix")

Broken speech kept broken on purpose:
- bk_notefrombashuk: the orc's broken speech, kept broken. That includes
  «Quédate adonde vas» and the double negative «lo que no hicimos y que
  los jefes de ciudad saben que hicimos».
- bk_notefrombugrol: the orc's broken speech, kept broken. That includes
  «pegaespadazos» and «Ven por mí lo antes posible cuando puedas ya».
- bk_leaflet_false: Grugbob's broken testimonial, «Tomé poción y enfermé.
  Devolví buen almuerzo.»
- bk_miungei: Tsrazami speaks of himself in the third person.
- bk_notes-kagouti mating habits: clipped field-note fragments.
- bk_letterfromgadayn: a clumsy love letter, kept clumsy. «Queridísima»
  and «elfa del bosque» are feminine, which fits Eraldil.
- bk_uleni's_papers: a mock-official certificate. The English typo
  "Hereas" is read as «Por cuanto».

Ciphers and other text kept as is:
- bk_responsefromdivaythfyr, bk_nemindasorders,
  bk_ordersforbivaleteneran, bk_messagefrommasteraryon,
  bk_sottildescodebook: cipher text, copied unchanged.
- bk_notefrombildren: «¿¿¿Pociones???» keeps the note's "???".
- bk_ocato_recommendation: the English grants the Arch-Mage title to
  %PCName and then lets Trebonius keep it. The Spanish keeps the same
  contradiction.
- bk_five_far_stars: the English repeats the "May I shrink to dust" line
  of bk_words_of_the_wind by mistake. The Spanish keeps it.

English typos the Spanish reads by their intended sense:
- bk_dispelrecipe_tgca: "power" for "powder", rendered «polvo».
- bk_widowdeed: "heart" for "hearth", rendered «hogar».
- bk_treasuryorders: "must me done", rendered by its sense.
- bk_seydaneentaxrecord: the English misspells the name as "Terurise
  Grivayne". The Spanish uses the NPC's own spelling.
- bk_indreledeed: the English has "Velando" in the body. The Spanish
  uses "Velanda" throughout.
- sc_fjaldingnote: the English misspells the barrow as "Jolgierr". The
  Spanish uses the cell's spelling, «Jolgeirr».

## What this says

- The short band held most of the book uncertainty in the sample audit:
  37-45 of the 75-97 upper bound. It is now read in full and has 0
  errors.
- What remains of the book bound comes from the three longer bands, which
  the sample audit read at a rate of 0 errors.
- Together with the 40 sampled books, 290 of the 396 non-keep-listed
  books have now been read whole for meaning, with 0 meaning errors
  found.
