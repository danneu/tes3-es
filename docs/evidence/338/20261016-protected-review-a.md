# Protected books, meaning review (set A)

Read-only review of 15 keep-listed books against the English, sentence by
sentence, for meaning only (brief: the orchestrator's prompt of 2026-10-16;
DECISIONS 33, 158, 312-316, 336, 337; scratch/20261016-lessons-rulings.md).
Every Spanish span below is verbatim from
`src/Espanol - Morrowind/28_Book.json` and occurs exactly once in that file
(`rg --count-matches -F`, one match each). No span contains a `\"` or
`\r\n` escape.

## Counts

| Record | Errors | Unclear |
|---|---|---|
| bk_a2_2_dagoth_message | 0 | 0 |
| bk_ArcanaRestored | 0 | 0 |
| bk_ArkayTheEnemy | 0 | 0 |
| bk_BlasphemousRevenants | 0 | 0 |
| bk_BM_Aevar | 0 | 0 |
| bk_BookDawnAndDusk | 1 | 1 |
| bk_DoorsOfTheSpirit | 0 | 0 |
| bk_fivesongsofkingwulfharth | 1 | 0 |
| bk_hanginggardenswasten | 0 | 0 |
| bk_HomiliesOfBlessedAlmalexia | 1 | 0 |
| bk_LegendaryScourge | 0 | 1 |
| bk_manyfacesmissinggod | 0 | 1 |
| bk_redbookofriddles | 0 | 0 |
| bk_saryonisermonsmanuscript | 0 | 0 |
| bk_SaryonisSermons | 0 | 0 |
| Total | 3 | 3 |

P01 and its verifiers (DECISIONS 313, 314) left these books in good shape.
What remains is small: one lost image, one false-friend adverb, one verb
with the wrong sense, and three items that need a ruling (two of them are
address under 158(1)). None of the current spans has a copy anywhere else
in src/ (`rg -c -F` over the whole tree).

## Findings

### bk_BookDawnAndDusk

**A1. "variously"**
- EN: "[The Book of Dawn and Dusk is a collections of sayings and aphorisms attributed variously to the Tribunals and to their saints and servants."
- Current: `atribuidos indistintamente al Tribunal y a sus santos y servidores`
- Proposed: `atribuidos ya al Tribunal, ya a sus santos y servidores`
- Reason: "indistintamente" means without distinction, as if each saying belonged to all of them equally. "variously" means some sayings to one source, some to another.

**A2. UNCLEAR: "protect us all"**
- EN: "By Breath and Blood protect us all!"
- Current: `¡Por el Aliento y la Sangre, protégenos a todos!`
- Proposed: `¡Por el Aliento y la Sangre, protegednos a todos!`
- Reason: the imperative is a prayer, from the faithful up to the gods. Under DECISIONS 158(1) an inferior addressing a god takes the reverential vos, and "protegednos" also fits a plural addressee (the three of Almsivi). The current tú is the only address in the book aimed upward. The other imperatives are maxims to the reader, a mortal, and stay tú. The book has a keep row, so either form is allowed. Recommendation: apply. It is UNCLEAR only because the English does not name who is addressed. The saying is not one of the sayings shared with the Saryoni books (DECISIONS 313(9)), so no twin changes.

### bk_fivesongsofkingwulfharth

**B1. "eaten down to six years old"**
- EN: "Seeing the strength of King Wulfharth, Orkey summoned the ghost of Alduin Time-Eater again. Nearly every Nord was eaten down to six years old."
- Current: `Casi todos los nórdicos volvieron a tener seis años.`
- Proposed: `A casi todos los nórdicos les devoraron los años hasta dejarlos en seis.`
- Reason: the Spanish drops "eaten". The image is the point. Alduin is the Time-Eater, and the same song says Orkey "stole their years away". "volvieron a tener" reads like a spontaneous change, with no devourer.

### bk_HomiliesOfBlessedAlmalexia

**C1. "steps into"**
- EN: "It is said that if a kagouti steps into a boiling pool, he will leap out immediately to avoid harm."
- Current: `si un kagouti se cuela en una charca hirviendo`
- Proposed: `si un kagouti se mete en una charca hirviendo`
- Reason: "colarse" means to slip in unseen or uninvited. The English is a plain "steps into". The fable sets the sudden step in against slow heating, and stealth plays no part.

### bk_LegendaryScourge

**D1. UNCLEAR: Mackkan's vos to the tomb-robber (DECISIONS 158(1))**
- EN: "Now see to thy safety henceforward, / And stick to thy parts and thy pride; / Or this mallet of mine, Malacath's Scourge, / Will meet with thine ear of a surety. / For quick as I can cry "Equality", / Though eight arms thou couldst boast of, / Such bumps thou shalt comb on thy brainpan, / Thou that breakest the howes of the dead."
- Who is addressed: the "he" of the first paragraph. He has "dealings with Mehrunes Dagon's thralls", he has "toads" Mackkan would have to fight, and the last line names him as one who "breakest the howes of the dead". The English shows a grave-robbing ally of Dagon's servants, not a god or a lord. Mackkan threatens him from above. Under 158(1), a superior speaking to a mortal, or two equals, take tú. 158(1) also says "thou" alone is no reason for vos. This row's keep comment is "archaic English, ancient verse", a register comment. It is not one of the scripture, liturgy or Daedra cases that 313(1) protects.
- The six spans change together (one ordered pair, entry 42). Each occurs once in the file:
  - `Mirad ahora por vuestra seguridad de aquí en adelante` -> `Mira ahora por tu seguridad de aquí en adelante`
  - `Y ateneos a vuestro sitio y a vuestro orgullo;` -> `Y atente a tu sitio y a tu orgullo;`
  - `Dará de cierto con vuestra oreja.` -> `Dará de cierto con tu oreja.`
  - `Aunque de ocho brazos pudierais jactaros,` -> `Aunque de ocho brazos pudieras jactarte,`
  - `Tales chichones peinaréis en la sesera,` -> `Tales chichones peinarás en la sesera,`
  - `Vos, que profanáis los túmulos de los muertos.` -> `Tú, que profanas los túmulos de los muertos.`
- Recommendation: apply tú. It is UNCLEAR only because P01 kept the vos as the row's register. The editor decides whether "ancient verse" covers a threat to a mortal.

### bk_manyfacesmissinggod

**E1. UNCLEAR: "the Elder view"**
- EN: "Despite this, the Psijiici still give a nice summary of the Elder view, and it will serve our purposes here."
- Current: `ofrecen un buen resumen de la visión antigua`
- Proposed: `ofrecen un buen resumen de la visión élfica`
- Reason: the capital E and the context point to the elves. The paragraph presents "Mythic Aurbis" as an account of "the basics of Aldmeri religion", the essay is built on the "Human/Aldmeri" split, and the Psijics are an elven order. "Elder" is the Aldmeri side, not "old". "la visión antigua" reads as an older view of the world. Recommendation: apply. It is UNCLEAR because "Elder" could also be read as "the old order's view".

## Checked and left alone

- bk_fivesongsofkingwulfharth: "un martillo de materia divina" for "a hammer of divine mass". "mass" may mean a body of matter, so "materia" is a fair reading, and "masa divina" can read as dough. Keep.

- bk_SaryonisSermons, bk_saryonisermonsmanuscript: the graces use tú to Lord Vivec ("Gracias por tu valor"). That is the wording settled in DECISIONS 316 together with the shrine scripts, so it is out of scope here. The two copies are identical to each other, and their five sayings match Dawn and Dusk (313(9)).
- bk_manyfacesmissinggod: "en el Principio" for "the Beginning Place" matches every other book that uses the phrase, so it stays. "epitafios" is kept per 313(3), and "haciendo uno a partir del viejo" per 336.
- bk_BM_Aevar: "Creador" for the English slip "All-Father" (para. 34) is an English slip that changes a fact; it follows 313(3)/314(3).
- bk_redbookofriddles: all three riddles can be solved in Spanish. "draque" is the coin term (terms/core), and "cruz / canto / cara" sets up the coin. The other two riddles carry the 314(2) wording.
- bk_HomiliesOfBlessedAlmalexia: "un foyada" matches the corpus's masculine "el Foyada".
- bk_DoorsOfTheSpirit: "vallado espiritual" and "Puerta de Espera" match the corpus.
