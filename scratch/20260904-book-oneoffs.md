# Three scripted one-offs over the Book records (pass 6)

Applied in three commits (see git log 2026-09-04). The counts below are the
dry runs the applies were made from; the questions at the end were all
answered by the owner and the answers are folded into the rulings.

Scope: `Book` records only (`src/*/*_Book.json`: `28_Book.json` in Morrowind,
`19_Book.json` in Tribunal, `21_Book.json` in Bloodmoon). DialogueInfo belongs
to another agent.

    scripts/book_solo.py           sólo -> solo            tmp/book-solo.tsv
    scripts/book_incantation.py    WOE UPON YOU            tmp/book-incantation.tsv
    scripts/book_sections.py       interior headings       tmp/book-sections.tsv
    scratch/20260904-book-sections.tsv                     the heading rulings

Caveat: another agent is writing `src/` while this was measured. The `sólo`
count already moved from 463 to 465 during the session, and
`bk_Artifacts_Tamriel` was rewritten under the run (DECISIONS 50). Every dry
run has to be repeated at apply time; the numbers below are the state on
2026-09-04.

---

## A. `sólo` -> `solo` (DECISIONS 49 (6))

    535 occurrences in 224 records, matching the inventory exactly
      465 in 189 records: written by the script
       72 in  35 records: in spell-nofix.txt / variety-keep.txt, by hand

`Sólo` -> `Solo`, `sólo` -> `solo`, `SÓLO` -> `SOLO`; only the exact word, so
the adjective ("un sólo hueso" -> "un solo hueso") is caught by the same rule.
`aún` is out of scope. `name` fields are scanned as well as `text`; there are
no hits in `name`.

No writable record has `sólo` inside a quoted archaic passage. The three that
do are all already in the skip lists and go by hand:

| record | context |
|---|---|
| `bk_a2_2_dagoth_message` | `deseo concederos consejo y poder, sólo si vos me dais la palabra` |
| `bk_manyfacesmissinggod` | `'No sólo sois estúpidos por auto mutilaros,'` |
| `bookskill_unarmored4` | `el mundo que gobernaréis es sólo una esperanza discontinua y vosotros debéis` |

The other quoted hits (about 40) are ordinary novel dialogue in the
BookSkill stories, no archaic register.

## B. The scroll incantation (DECISIONS 49 (7))

    83 records, none of them in a skip list
      81  DOLOR SOBRE TI      (Morrowind)
       2  CALAMIDAD SOBRE TI  (Bloodmoon: sc_Chappy_sniper_test, sc_hiddenkiller)

The whole English line is `WOE UPON YOU` and the whole Spanish line is
ALL-CAPS, inside `<FONT FACE="Daedric">`, with no surrounding sentence: the
scroll's entire `text` is that one line. So the replacement is **`¡AY DE TI!`**,
ALL-CAPS, and the line stays grammatical because it is the whole utterance.
The corpus already writes `¡` and accented capitals inside the Daedric font
(`¡POR LOS DIOSES!`, `¡CONTEMPLAD!`, `PERDÓNAME.`, `SERÁ`), so the glyph set
is not a new risk.

DECISIONS 11: no Book id exists in more than one plugin (checked over all
three `*_Book.json` files), so there are no plugin copies to keep in step. The
two Bloodmoon records are a *different* Spanish rendering of the *same*
English, which is the case entry 11 covers, so they are converted with the
other 81 (see question 2).

## C. Interior section headings (DECISIONS 44 extended by 49 (8))

    252 candidate lines in 102 records
      114 converted by the script
       41 in 14 skip-list records, converted by hand
       97 held by a ruling: 66 skip, 23 name, 11 verse (+ 2 no-op title rows)

Two skip-list lines were held on a second reading, when their context was
open next to the English: `BookSkill_Athletics4`'s "Vivec les dijo, su
Trino:" is a speech tag introducing the quoted sermon, and
`bk_manyfacesmissinggod`'s "El Dios Dragon y el Dios Ausente" carries god
epithets that the rest of that record capitalizes throughout, so lowering
only the heading would split the record against itself.

`scripts/book_sections.py` is a sibling of pass 4's `scripts/book_headings.py`
and reuses its tables, its proper-noun protections and its `convert()` (which
gained an optional `extra_spans` argument so a raw segment's inline tags can
be protected; pass 4's own dry run is still `records=0 lines=0`).

Detection: a line alone between two blank `<BR>`-delimited lines, outside the
leading centered title block (pass 4 owns that), at most 60 characters, two or
more words with a capitalized non-initial word, no sentence punctuation, no
quotation marks (single quotes included: that is what kept the 36 Lessons'
quoted sentences out), not ALL-CAPS, not a byline or dateline opener, not a
`Parte/Capitulo/...` line, and the conversion must actually change something
(which drops every phrase made only of proper nouns, so name lists fall out on
their own).

Classes: `auto` when both neighbours are prose; `check` when the line matches a
Book `name` (a cited title), sits next to another short line (verse or a list),
is bracketed or parenthesised, carries a date or era, or opens with a lower-case
word. Every `check` row was read against the English and settled in
`scratch/20260904-book-sections.tsv` (154 rows: id, line, ruling, replacement,
why), so the run is reproducible.

The estimate in `scratch/20260904-calques-books.md` was 150 to 250 real
headings out of 522 loose candidates; 114 + 41 = 155 is inside it. Four rows
of the table hold the converted form of a line whose proper nouns needed a
hand-written replacement (Estrella Cuspide, Canal Puzle, Sotha Sil), so a
second run is a no-op.

### Heading decisions that are not obvious

| record | line | ruling | why |
|---|---|---|---|
| `bk_firmament` (13 lines) | `El Guerrero`, `El Mago`, `El Lord`, `La Torre`, ... | **name** | they are the thirteen Birthsign `name` fields verbatim, and Birthsigns keep their capitals (GUIDELINES, Names). Converting them would have been the worst single error in the pass |
| `bk_Artifacts_Tamriel` | `La Máscara de Vil Clávicus` | heading, hand-written replacement | `Vil Clávicus` is the Daedric Prince's name; the converter would have lowered `Vil` |
| `bk_A1_7_HuleeyaInformant` | `Estrella Cúspide y otros Encarnados en el Pasado` | heading, replacement | `Estrella Cúspide` is an Npc name (Peakstar) |
| `bk_PilgrimsPath` | `El Canal Puzle: El Santuario de la Cortesía` | heading, replacement | `Canal Puzle` is a cell name; the rest of the shrine headings convert normally (`La caverna Koal: el santuario del valor`) |
| `bk_HomiliesOfBlessedAlmalexia` | `Sotha Sil y los Scribs` | heading, replacement | `Sil` is attested lower case in the corpus, so the converter lowered a god's name |
| `bk_wherewereyoudragonbroke` (3) | `Mehra Nabisi, dunmer, maestra Triuna del Nuevo Templo:` and two more | skip | speaker attributions, and `Nuevo Templo` / `Dios de los Gusanos` are an organization and a god epithet (DECISIONS 46) |
| `sc_jeleen` | `sacerdote del Culto Imperial, Fuerte Frostmoth` | skip | a signature, and `Fuerte Frostmoth` is a cell name |
| `bk_hospitality_papers`, `bk_uleni's_papers` | `... Lord-mago`, `... Lord mago` | skip | signatures; `Lord` is an English loan that keeps its capital (DECISIONS 46) |
| `bk_stronghold_c_hlaalu` | `Firma de Su Excelencia, duque de Vvardenfell` | skip | `Su Excelencia` is a fixed treatment formula (DECISIONS 46). The sibling `Firma del Vasallo` converts |
| `bk_AnnotatedAnuad`, `bk_ChildrensAnuad` (3 each) | `Los dwemer (los Profundos, a veces llamados enanos)` | name | a gloss list of the peoples, and `los Profundos` / `los Oscuros` / `los Verdes` are the Anuad's names for them |
| `bk_istunondescosmology` | `La Bahía Iliac`, `Con la poco entusiasmada sociedad Occidental` | verse | lines of the song, which the short-neighbour class caught exactly as intended |
| `bookskill_light armor3` | `Estrofa de las Mujeres I:` etc. (10) | heading | structural labels of the song; but the two verse lines in the same book (`El primer hombre en la Sala`, `Había dejado al Lord de Gaer`) are **verse** |
| `bookskill_destruction1/3`, `bk_playscript` | `ANARA:  Gracias, no, no tengo frío --` | verse | play dialogue; converting would have lowered `Gracias` |
| `bookskill_destruction3` | `Un Fantasma` | name | a dramatis personae entry, next to `Personajes del drama`, which is a heading |
| `BookSkill_Armorer4/5`, `Block5`, `light armor4`, `long blade5`, `speechcraft5` | `La Sagrada Escritura de la Ciudad:` etc. | heading | the section heading that opens each sermon, read in context; not scripture text |
| `bk_a1_4_sharnsnotes` | `El Extraño` | title | a cited title: takes `bk_a2_1_thestranger`'s `name` verbatim (DECISIONS 49). Same for `Vidas de los Santos` in `bk_fellowshiptemple` |
| `bk_PostingOfTheHunt`, `bk_RealNerevar`, `bk_seydaneentaxrecord` | own title line | title | these books open `<DIV ALIGN="LEFT">`, so pass 4's centered-block rule never saw their title line; it takes the `name` field |
| `sc_fjaldingnote` | `Heinlen el Pesado` | name | the letter's signature |
| datelines (16 lines) | `Fecha: 7 del Deshielo, 397 3E`, `Gideon, Pantano Negro`, ... | skip | DECISIONS 44 keeps datelines; and `Pantano Negro`, `Bosque de Valen`, `Inconsciencia` are place names the converter would have lowered |
| lists (28 lines, 9 books) | `2 Partes de Sangre de Traidores`, `Espada Corta de Hierro (20)` | skip | see question 3 |

---

## Questions for the owner (all answered 2026-09-04)

**1. The incantation's case.** DECISIONS 49 (7) writes the replacement as
"¡Ay de ti!". Every Daedric-font line in the corpus is ALL-CAPS, the English
is `WOE UPON YOU`, and the line is the scroll's whole text.
**Decided: `¡AY DE TI!`.** *Recommendation was:* write `¡AY DE TI!`, so the scroll still reads as an
inscription. *Rejected:* the sentence case of entry 49 as literally written,
which would make these 83 scrolls the only lower-case Daedric inscriptions in
the game.

**2. The two `CALAMIDAD SOBRE TI` scrolls.** `sc_Chappy_sniper_test` and
`sc_hiddenkiller` (Bloodmoon) have the same English as the other 81.
**Decided: convert them, 83 records.** *Recommendation was:* convert them with the rest, per DECISIONS 11. *Rejected:* touching only the 81 the inventory counted, which leaves
two renderings of one English line.

**3. Invoice, contract and recipe list lines** (28 lines in `bk_clientlist`,
`bk_contract_ralen`, `bk_bartendersguide`(+`_01`), `bk_letterfromllaalam`(+`2`),
`bk_notefrombildren`, `bk_notefromferele`, `bk_pillowinvoice`): they are
heading-shaped, and the conversion is often right (`Espada Corta de Hierro
(20)` -> `Espada corta de hierro (20)`, which is the item's own name).
**Decided: leave them to the books batch.** *Recommendation was:* leave them. The line's case is governed by
`glossary.tsv`, not by heading rules, and a line that opens with a numeral
half-converts, because the script's "first word keeps its capital" rule lands
on the noun: `2 Partes de sangre de traidores`. *Rejected:* converting them
here, which would leave nine books with that half-converted shape.

**4. Two scroll `name` fields lost a character's name in pass 4.**
`sc_GrandfatherFrost` is `La canción del abuelo escarcha` and
`sc_unclesweetshare` is `La canción de tío Repartedulces`; Grandfather Frost
and Uncle Sweetshare are personal names, the local Santa Claus.
DECISIONS 49 (8) makes the in-text title follow the `name` field verbatim, so
the pass would copy the error into the text. Both lines are held as `skip`.
**Decided: fixed.** The names are now `La canción del Abuelo Escarcha` and
`La canción del Tío Repartedulces` (the owner also settled `de` -> `del` in
the second), both phrases are rows of
`scratch/20260904-proper-nouns.tsv`, and the two headings follow them.
*Rejected:* applying the rule as it stands and propagating the lowercase.

**5. Cell names inside guidebook headings.** `bk_guide_to_vivec` has
`El Cuartel Extranjero` and `Complejo del Coliseo` as section headings, and
`Vivec, Cuartel Extranjero` and `Vivec, Coliseo` are cell names.
**Decided: converted.** *Recommendation was:* convert them (`El cuartel extranjero`, `Complejo del coliseo`). Prose is not bound to a cell name's casing (GUIDELINES: a casing
pass over prose does not break a topic or cell link), and the game's own
Activator already reads `Cantón del coliseo`. *Rejected:* protecting every
cell name in prose, which would freeze Title Case into every guidebook and
into the pilgrimage shrine headings.

**6. Month names** are written both ways in the corpus (`Lucero del alba`,
`el Ocaso del Sol`, `Primera Semilla`). Three heading candidates are month
lines (`El Año Continúa en la Aurora del Sol`, `Fecha: 7 del Deshielo`,
`Final de la Recolección, año 172 3E`) and are held as `skip`.
**Decided: the books batch settles it.**
*Rejected:* lowercasing them in this pass, which would split the corpus
further while the majority form is still undecided.

## Observations, not this pass's work

- DECISIONS 50 puts `bk_Yagrum's_Book` and `bk_Artifacts_Tamriel` on one
  Spanish text; they are now 15 characters apart, so the unification is
  almost but not quite done. This pass converts both identically (10 headings
  each, same before and after), so it does not widen the gap.
- `bk_Artifacts_Tamriel` had three untranslated English words in its headings
  (`El Azote Daedric`, `Malla Dragonbone`, `Medialuna Daedric`) before it was
  rewritten under this run; the rulings for them are kept in the table in case
  they come back.
- `bk_a1_1_packagedecoded` reads `caballero-Errante de la Orden imperial` and
  `su Majestad` (five times), against DECISIONS 46's `Su Majestad`. A rank-pass
  residue for the books batch.

## The `--apply` round trip

`scripts/book_*.py --apply` was run against a copy of
`src/Espanol - Morrowind` under `tmp/`, then the result compared to the
original record by record:

- 285 records changed, `text` the only field touched;
- for every changed record the list of markup tags is identical and the
  `\r\n` count is identical;
- the only records whose text changes length are the 81 incantation scrolls,
  which is the one fix that replaces a phrase rather than a letter's case;
- no record of `spell-nofix.txt` or `variety-keep.txt` was written;
- the file is `indent=2`, `ensure_ascii=False` (no `\u` escapes in the
  output), with a trailing newline, so an untouched record produces no diff.
