# Register review: which records keep vosotros (2026-09-04)

Draft of `variety-keep.txt` under DECISIONS 39. The 306 records that
`just variety --category vosotros` reported before the keep list existed were
read one by one; the working table, with speaker, faction, race, topic and the
head of both texts, is `scratch/20260904-register-review.tsv` (columns
`decision`, `class`, `reason` at the end).

Criterion, as approved: keep the list small and content-based.

  a. scripture and sermon: the 36 Lessons of Vivec, Vivec's other sacred
     writings, Temple liturgy, prophecies, Daedric scripture, ancient quoted
     texts, in-fiction archaic documents whose Spanish is already vos.
  b. speech by gods, Daedra and the Tribunal, including Dagoth Ur and his ash
     vampires in sermon voice.
  c. the 17 records whose *English* is archaic (thee/thou/ye) and whose
     Spanish already carries vosotros (`tmp/register-ids.txt`).

Everything else migrates: ordinary NPCs, guards, letters, notes, ordinary
books, journals.

No `src/` file was edited. Nothing was committed.

## Counts

| bucket | records | hits |
| --- | ---: | ---: |
| KEEP class a -- scripture, liturgy, sacred writing | 38 | -- |
| KEEP class b -- god / Daedra / Dagoth speech | 6 | -- |
| KEEP class c -- archaic English thee/thou | 7 | -- |
| **KEEP total** | **51** | **302** |
| MIGRATE | 255 | 1255 |
| **all vosotros records before the list** | **306** | **1557** |

By type: KEEP is 43 Books and 8 DialogueInfo. MIGRATE is 103 Books,
135 DialogueInfo, 16 MagicEffect, 1 Script.

After writing the list, `just variety --category vosotros` reports
**1255 hits in 255 records (78 records skipped)** -- 78 being the 27
`spell-nofix.txt` records plus these 51. So the keep list removes 302 of the
1557 hits, about a fifth, and leaves the migration a flat 1255.

Of the 17 archaic-English records, 15 are KEEP and 2 migrate (both Barenziah,
see DOUBTFUL).

## The keep list

Class, type, id, title or speaker, reason.

| c | type | id | title / speaker | reason |
| --- | --- | --- | --- | --- |
| a | Book | `bk_ArkayTheEnemy` | Arkay el enemigo | deity speaks, sermon to his servants |
| a | Book | `bk_BlasphemousRevenants` | Revenantes blasfemos | Temple sermon against necromancy |
| a | Book | `bk_BM_Aevar` | Historia de Aevar Piedracantor | Skaal sacred myth, the All-Maker and the Greedy Man speak |
| a | Book | `bk_BookDawnAndDusk` | Libro del amanecer y anochecer | Daedric scripture, archaic English |
| a | Book | `bk_DoorsOfTheSpirit` | Las puertas del espíritu | Temple liturgy on the dead |
| a | Book | `bk_fivesongsofkingwulfharth` | Cinco odas del rey Wulfharth | ancient Nord song, Wulfharth speaks |
| a | Book | `bk_hanginggardenswasten` | Jardines colgantes... | ancient mythic fragment |
| a | Book | `bk_HomiliesOfBlessedAlmalexia` | Homilías d la bendita Almalexia | Temple liturgy, Almalexia speaks |
| a | Book | `bk_manyfacesmissinggod` | El mito único | myth, the Daedra Lords speak |
| a | Book | `bk_saryonisermonsmanuscript` | Manuscrito sermones de Saryoni | Temple sermons, the words of Vivec |
| a | Book | `bk_SaryonisSermons` | Sermones de Saryoni | Temple sermons, the words of Vivec |
| a | Book | `bk_SpiritOfTheDaedra` | El espíritu del daedra | Daedric scripture, a Daedra speaks |
| a | Book | `bk_vivec_murders` | Nerevar en la Montaña Roja | Vivec's account of Red Mountain, Nerevar and Dagoth speak |
| a | Book | `bk_vivec_no_murder` | La batalla de la Montaña Roja | Temple account of Red Mountain, Azura speaks |
| a | Book | `bk_vivecs_plan` | Plan para derrotar a Dagoth Ur | Vivec's own writing to the Nerevarine |
| a | Book | `BookSkill_Athletics4` | 36 Lecciones de Vivec, sermón 8 | 36 Lessons of Vivec, sermon 8 |
| a | Book | `BookSkill_Athletics5` | 36 Lecciones de Vivec sermón 31 | 36 Lessons of Vivec, sermon 31 |
| a | Book | `BookSkill_Axe4` | 36 Lecciones de Vivec, sermón 5 | 36 Lessons of Vivec, sermon 5 |
| a | Book | `BookSkill_Axe5` | 36 Lecciones de Vivec sermón 16 | 36 Lessons of Vivec, sermon 16 |
| a | Book | `BookSkill_Axe5_open` | 36 Lecciones de Vivec sermón 16 | 36 Lessons of Vivec, sermon 16 |
| a | Book | `BookSkill_Block4` | 36 Lecciones de Vivec, sermón 7 | 36 Lessons of Vivec, sermon 7 |
| a | Book | `BookSkill_Block5` | 36 Lecciones de Vivec sermón 32 | 36 Lessons of Vivec, sermon 32 |
| a | Book | `BookSkill_Blunt Weapon4` | 36 Lecciones de Vivec, sermón 3 | 36 Lessons of Vivec, sermon 3 |
| a | Book | `bookskill_light armor4` | 36 Lecciones de Vivec sermón 21 | 36 Lessons of Vivec, sermon 21 |
| a | Book | `bookskill_light armor5` | 36 Lecciones de Vivec sermón 28 | 36 Lessons of Vivec, sermon 28 |
| a | Book | `bookskill_long blade4` | 36 Lecciones de Vivec sermón 20 | 36 Lessons of Vivec, sermon 20 |
| a | Book | `bookskill_long blade5` | 36 Lecciones de Vivec sermón 23 | 36 Lessons of Vivec, sermon 23 |
| a | Book | `bookskill_medium armor4` | 36 Lecciones de Vivec sermón 22 | 36 Lessons of Vivec, sermon 22 |
| a | Book | `BookSkill_Short Blade4` | 36 Lecciones de Vivec sermón 10 | 36 Lessons of Vivec, sermon 10 |
| a | Book | `BookSkill_Short Blade5` | 36 Lecciones de Vivec sermón 30 | 36 Lessons of Vivec, sermon 30 |
| a | Book | `BookSkill_Sneak3` | Azura y la caja | Daedric fable, vos reverencial addressed to Azura |
| a | Book | `bookskill_spear3` | 36 Lecciones de Vivec sermón 14 | 36 Lessons of Vivec, sermon 14 |
| a | Book | `bookskill_spear4` | 36 Lecciones de Vivec sermón 24 | 36 Lessons of Vivec, sermon 24 |
| a | Book | `bookskill_spear5` | 36 Lecciones de Vivec sermón 35 | 36 Lessons of Vivec, sermon 35 |
| a | Book | `bookskill_speechcraft5` | 36 Lecciones de Vivec sermón 27 | 36 Lessons of Vivec, sermon 27 |
| a | Book | `bookskill_unarmored3` | 36 Lecciones de Vivec sermón 11 | 36 Lessons of Vivec, sermon 11 |
| a | Book | `bookskill_unarmored4` | 36 Lecciones de Vivec sermón 15 | 36 Lessons of Vivec, sermon 15 |
| a | Book | `bookskill_unarmored5` | 36 Lecciones de Vivec sermón 34 | 36 Lessons of Vivec, sermon 34 |
| b | Book | `bk_a2_2_dagoth_message` | Mensaje de Dagoth Ur | Dagoth Ur's own message, sermon voice |
| b | DialogueInfo | `108707789268526921` | dagoth gares | Dagoth Gares speaks for Dagoth Ur, sermon voice |
| b | DialogueInfo | `14148643117627102` | dagoth gares | Dagoth Gares preaches the Sixth House |
| b | DialogueInfo | `28643110711167622166` | dagoth_ur_1 | Dagoth Ur speaks, sermon voice |
| b | DialogueInfo | `31338133502524219876` | atronach_frost_ttmk | frost atronach, a Daedra, archaic English "thy blood" |
| b | DialogueInfo | `31776119681834815685` | dagoth ulen | Dagoth Ulen, ash vampire preaching against the Daedra |
| c | Book | `bk_ArcanaRestored` | Arcana restaurada | archaic English, archaic ritual instructions in vos |
| c | Book | `bk_LegendaryScourge` | El legendario azote | archaic English, ancient verse |
| c | Book | `bk_redbookofriddles` | Libro rojo de las adivinanzas | archaic English, ancient riddle book |
| c | Book | `BookSkill_Athletics1` | La liberación de Zarek | archaic English thou/thee throughout, in-fiction archaic voice |
| c | DialogueInfo | `26442662180976552` | dialog placeholder | archaic English "Thou wilt come to me", Ghostfence echo |
| c | DialogueInfo | `280595387110124720` | arethan mandas | archaic English "to thy breast I cling" |
| c | DialogueInfo | `2823228763200130073` | Voice / Idle | archaic English "Submit to the Three... Thy Lords", Temple |
## Doubtful cases

One line each, both readings, then what the draft does.

* `Book:bk_wherewereyoudragonbroke` -- "Where Were You When the Dragon Broke?"
  is a mythic first-person address, 24 hits; KEEP reading: an ancient
  mystical text; MIGRATE reading: a scholar haranguing a crowd as plural you,
  which the criterion sends to ustedes. **Drafted MIGRATE.**
* `Book:bk_fivesongsofkingwulfharth` -- ancient Nord song; KEEP reading:
  ancient quoted text with a divine figure (Wulfharth, Shor's champion)
  speaking; MIGRATE reading: the vosotros is only him addressing a crowd of
  soldiers. **Drafted KEEP.**
* `Book:bk_manyfacesmissinggod` -- KEEP reading: the Daedra Lords speak, myth;
  MIGRATE reading: a scholarly essay that happens to quote them.
  **Drafted KEEP.**
* `Book:bk_hanginggardenswasten` -- one hit ("Vuestro Aldmeris"); KEEP
  reading: an ancient mythic fragment; MIGRATE reading: a single stray form
  not worth an exception. **Drafted KEEP.**
* `Book:BookSkill_Sneak3` -- "Azura and the Box"; the vos is mortals
  addressing a goddess, i.e. vos reverencial, not deity speech; KEEP reading:
  Daedric fable, reverential address to Azura; MIGRATE reading: a folk tale by
  an ordinary narrator. **Drafted KEEP.**
* `Book:bk_vivecs_plan` -- KEEP reading: Vivec's own writing to the
  Nerevarine; MIGRATE reading: a practical strategy memo, not scripture (2
  hits). **Drafted KEEP.**
* `Book:bk_ArkayTheEnemy` -- KEEP reading: a god preaching to his servants;
  MIGRATE reading: a necromancer cult tract, not canonical scripture.
  **Drafted KEEP.**
* `Book:bk_saryoni_note` -- KEEP reading: the Archcanon writing to the
  Nerevarine in vos reverencial; MIGRATE reading: a personal letter, and
  letters migrate. **Drafted MIGRATE.**
* `Book:bk_ordolegionis` -- KEEP reading: an archaic drill manual in vos;
  MIGRATE reading: secular Legion regulations, no sacred register.
  **Drafted MIGRATE.**
* `Book:bk_corpsepreperation1_c/_o/3_c` -- KEEP reading: a ritual manual in
  formal vos; MIGRATE reading: a necromancer's practical how-to, secular.
  **Drafted MIGRATE.**
* `Book:bk_RealBarenziah1` and `bk_realbarenziah4` -- both are in the 17
  archaic-English records, so criterion (c) would keep them; but the archaic
  English is one quoted blessing ("Grant her thy blessings, ye kind gods") in
  vol. 1 and one quoted incantation ("I bid thee waken") in vol. 4, inside an
  otherwise plain novel whose other volumes carry 74, 27 and 5 vosotros hits
  of ordinary Spain-Spanish. Keeping 1 and 4 would split one series into two
  registers. **Drafted MIGRATE**, with the two quoted passages flagged to be
  raised by hand during the migration.
* `DialogueInfo:31776119681834815685` (Dagoth Ulen) -- KEEP reading: an ash
  vampire preaching to mortals as a class, sermon voice; MIGRATE reading: the
  English is plain and the vosotros is only a rhetorical plural.
  **Drafted KEEP.**
* `DialogueInfo:280595387110124720` (Arethan Mandas) -- KEEP reading: it is
  one of the 17, English "to thy breast I cling"; MIGRATE reading: the speaker
  is a madman raving, not a sacred voice. **Drafted KEEP**, on criterion (c).
* `Book:bk_NGastaKvataKvakis_c` / `_o` -- not a register case at all: the two
  hits in each are the word "sed" of the book's invented Esperanto-like
  language (inventory note 5). They are permanent false positives.
  **Not added**: `variety-keep.txt` is for register, and adding them would
  blur what the file means. If the owner wants them silenced, they belong in
  `spell-nofix.txt` or a third skip list.

## Consistent-register candidates

Records that are scripture or deity speech by the same criterion but carry no
vosotros today, so the tool never reports them. Not in the keep file; listed
so the owner can decide whether their register should be *raised* rather than
merely left alone. If they are not raised, the 36 Lessons will read in two
different voices depending on which volume the player picks up.

### The other 15 volumes of the 36 Lessons of Vivec

    Book:bookskill_heavy armor5	36 Lecciones de Vivec sermón 12
    Book:BookSkill_Alteration4	36 Lecciones de Vivec sermón 13
    Book:bookskill_long blade3	36 Lecciones de Vivec sermón 17
    Book:BookSkill_Alchemy5	36 Lecciones de Vivec sermón 18
    Book:bookskill_enchant4	36 Lecciones de Vivec sermón 19
    Book:BookSkill_Armorer4	36 Lecciones de Vivec sermón 25
    Book:bookskill_sneak5	36 Lecciones de Vivec sermón 26
    Book:BookSkill_Armorer5	36 Lecciones de Vivec sermón 29
    Book:bookskill_medium armor5	36 Lecciones de Vivec sermón 33
    Book:BookSkill_Mysticism4	36 Lecciones de Vivec sermón 36
    Book:BookSkill_Athletics3	36 Lecciones de Vivec, sermón 1
    Book:BookSkill_Alchemy4	36 Lecciones de Vivec, sermón 2
    Book:BookSkill_Mysticism3	36 Lecciones de Vivec, sermón 4
    Book:BookSkill_Armorer3	36 Lecciones de Vivec, sermón 6
    Book:BookSkill_Blunt Weapon5	36 Lecciones de Vivec, sermón 9

15 volumes.
### Temple, Daedric and prophetic books with no vosotros today

    Book:bk_BoethiahPillowBook          Libro del apoyo de Boethiah
    Book:bk_InvocationOfAzura           Invocación de Azura
    Book:bk_BookOfDaedra                El libro de los daedra
    Book:bk_AedraAndDaedra              Aedra y daedra
    Book:bk_Aedra_Tarer_Unique          Aedra y daedra de Tarer
    Book:bk_Boethiah's Glory_unique     La gloria de Boethiah
    Book:bk_CantatasOfVivec             Las cantatas de Vivec
    Book:bk_Ashland_Hymns               Himnos ashland
    Book:bk_ConsolationsOfPrayer        Compensaciones de la oración
    Book:bk_LivesOfTheSaints            Vidas de los santos
    Book:bk_a2_1_sevenvisions           Las siete visiones
    Book:bk_thelostprophecy             La profecía perdida
    Book:bk_NerevarMoonandStar          Nerevar Luna-y-Estrella
    Book:bk_SaintNerevar                San Nerevar
    Book:bk_vivecandmephala             Vivec y Mephala
    Book:bk_fellowshiptemple            La compañía del Templo

The strongest of these are the Boethiah Pillow Book, the Invocation of Azura,
the Seven Visions, The Lost Prophecy, the Cantatas of Vivec and the Ashland
Hymns: all six are exactly the classes the criterion names (Daedric scripture,
prophecy, liturgy) and all six are currently plain tú/ustedes prose.

### Deity, Daedra and ghost dialogue with no vosotros today

Speaker id, and how many DialogueInfo records they have:

    vivec_god            75    the Tribunal, in person
    almalexia            87    the Tribunal, in person
    dagoth_ur_1          38    (1 record kept; the other 37 are plain)
    dagoth_ur_2          14
    dagoth <17 ash vampires>  82 in all (3 kept: Gares x2, Ulen)
    dremora_ttmg / _ttpc  15   Daedra
    atronach_flame/frost/storm_ttmk  20  (1 kept)
    scamp_creeper          5   Daedra
    ghost_npc_* (Peakstar, Ane Teria, Conoon Chodal, Erur-Dan, Hort-Ledd,
      Idrenie Nerot)     106   the Ancestral ghosts of the Cavern of the
                               Incarnate, the Nerevarine prophecy voices
    ancestor_ghost_*, ulfgar_ghost, dwarven ghost_radac  30

The gap that will show most is `vivec_god` and `almalexia`: Vivec's sermons
are kept in the archaic register as books, but Vivec speaking to the player
face to face is plain prose, and Almalexia in Tribunal likewise. Same for the
Cavern of the Incarnate ghosts, which recite the Nerevarine prophecies.
Sheogorath, Azura, Hircine and Mehrunes Dagon have no NPC dialogue records of
their own -- they speak through scripted message boxes and through
`bk_*` books -- so nothing to list for them here.

## Notes for the migration pass

* Two quoted passages must be raised by hand after the sweep, because their
  book migrates as a whole: the birth blessing in `bk_RealBarenziah1` ("Grant
  her thy blessings and thy counsel, ye kind gods") and the incantation in
  `bk_realbarenziah4` ("I bid thee waken").
* The 16 `MagicEffect` hits are one sentence repeated across the Summon
  effects ("os vean" for "you and the summon"); all migrate to "los vean".
* `bk_NGastaKvataKvakis_c/_o` will keep reporting 2 hits each forever; see
  DOUBTFUL.
