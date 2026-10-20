# Protected records, meaning review B (2026-10-16)

Read-only review. Every record was read whole, English beside Spanish,
sentence by sentence (books split on `<BR>`, the paragraph counts match
in all 14 books). Only meaning errors and address forms that break
DECISIONS 158(1) are listed. Style, the deliberate archaic register, the
deliberate misspellings of the spell-nofix books, and everything entries
312-316 and 336-337 settled are left alone. Every "current" span below
was checked with `rg -c -F` and occurs exactly once in the file named.
None of the dialogue lines is in a second plugin.

## Summary

| Record | Errors | Unclear |
|---|---|---|
| Book bk_SpiritOfTheDaedra | 0 | 0 |
| Book bk_vivec_murders | 1 (A1, address) | 0 |
| Book bk_vivec_no_murder | 0 | 1 (U2) |
| Book bk_vivecs_plan | 0 | 0 |
| Book BookSkill_Athletics1 | 1 (A2, address) | 0 |
| Book BookSkill_Sneak3 | 0 | 0 |
| Book bk_RealBarenziah1 (blessing + clear errors) | 0 | 0 |
| Book bk_realbarenziah4 (incantation + clear errors) | 1 (B1) | 0 |
| Book sc_FiercelyRoastThyEnemy_unique | 0 | 0 |
| Book BookSkill_Athletics2 (spell-nofix) | 0 | 0 |
| Book BookSkill_Acrobatics2 (spell-nofix) | 0 | 0 |
| Book BookSkill_Mysticism5 (spell-nofix) | 0 | 0 |
| Book bk_Airship_Captains_Journal (spell-nofix) | 0 | 0 |
| Book bk_yellowbookofriddles (spell-nofix) | 0 | 0 |
| DialogueInfo 108707789268526921 | 2 (D1, D2) | 0 |
| DialogueInfo 14148643117627102 | 2 (D3, D4) | 0 |
| DialogueInfo 26442662180976552 | 0 (rest checked) | 0 |
| DialogueInfo 280595387110124720 | 2 (D5, D6) | 0 |
| DialogueInfo 2823228763200130073 (VOICED) | 1 (D7) | 0 |
| DialogueInfo 28643110711167622166 | 0 (one mechanical, M1) | 0 |
| DialogueInfo 31338133502524219876 | 1 (D8: idiom + address) | 0 |
| DialogueInfo 31776119681834815685 | 0 | 0 |

Total: 11 errors (8 of meaning, 3 of address: A1, A2 and D8's address
half), 1 unclear, 1 mechanical.

Voice check: each record's `sound_path` was read in src/. Only
2823228763200130073 has a clip (`Vo\\ord\\Idl_ORM001.mp3`); the other
seven dialogue lines have an empty `sound_path` and are not voiced.

## Owner question first: does 158(1) reach keep-listed books outside the 36 Lessons?

Three records keep a vos that breaks 158(1) as the brief states it
(a group: vosotros; an inferior to a god or lord: vos; a superior to a
mortal, or equals: tú), and each has a variety-keep row naming that
register: A1 (Nerevar and Dumac, two kings, equals), A2 (Jalemmil and
her son Zarek, kin, plus the kidnappers' note to her) and the address
half of D8 (a frost atronach, a Daedra, to the player). This review
applies the brief and lists all three as errors with their spans. If
the owner rules that a keep row's named register overrides 158(1)
outside the 36 Lessons, all three address items drop together; D8's
idiom fix stands either way. One ruling settles all three.

## Errors

### B1. Book bk_realbarenziah4, paragraph 1

- English: "By her wish, she rode on a shiny roan mare, clad as a warrior..."
- Current (src/Espanol - Morrowind/28_Book.json): `montaba una lustrosa yegua pinta`
- Proposed: `montaba una lustrosa yegua ruana`
- Reason: a roan coat is "ruano/ruana" (white hairs mixed through a
  solid colour). "Pinta" is a pinto, a horse with large patches: a
  different coat. Minor, but the word is wrong. Outside the incantation,
  so not protected by the keep row (DECISIONS 313(1)).

### D1. DialogueInfo 108707789268526921 (Dagoth Gares, topic "amistad del Lord"; not a Voice line)

- English: "My Lord Dagoth bids you come to Red Mountain."
- Current (src/Espanol - Morrowind/31_Dialogue/1803_amistad_del_Lord.json): `Mi Lord Dagoth te propone que vengas`
- Proposed: `Mi Lord Dagoth te pide que vengas`
- Reason: "bids" is a summons, not a proposal. The dream line
  165644507137825997, which says the same thing ("bids you come and
  climb Red Mountain"), already has "te pide que vengas".

### D2. DialogueInfo 108707789268526921

- English: "he would grant you counsel and power, if only you would pledge that friendship anew."
- Current: `con solo que aceptases esa amistad nuevamente`
- Proposed: `con solo que le jurases de nuevo esa amistad`
- Reason: "pledge" is to swear or vow, an act of the player's, not to
  accept an offer. The current verb turns the player's oath into passive
  acceptance of Dagoth's friendship.

### D3. DialogueInfo 14148643117627102 (Dagoth Gares, topic "Dagoth Ur"; not a Voice line)

- English: "He bids you come to Red Mountain."
- Current (src/Espanol - Morrowind/31_Dialogue/3032_Dagoth_Ur.json): `Te propone que vengas a la Montaña Roja`
- Proposed: `Te pide que vengas a la Montaña Roja`
- Reason: as D1. Same English sentence as 108707789268526921; the two
  should say the same Spanish.

### D4. DialogueInfo 14148643117627102

- English: "he would grant you counsel and power, if only you would pledge that friendship anew."
- Current: `te dará consejo y poder, si aceptas de nuevo su amistad`
- Proposed: `te concedería consejo y poder, con solo que le jurases de nuevo esa amistad`
- Reason: as D2 ("pledge" is not "accept"); also restores the
  conditional "would grant" and "if only", and makes the clause identical
  to its twin after D2.

### D5. DialogueInfo 280595387110124720 (Arethan Mandas, Greeting 5; not a Voice line)

- English: "Oh, my daughter, my daughter is gone, my daughter would you not listen?"
- Current (src/Espanol - Morrowind/31_Dialogue/2863_Greeting_5.json): `¿no escuchaste a mi hija?`
- Proposed: `hija mía, ¿por qué no quisiste escuchar?`
- Reason: the father is reproaching his daughter Delyna for not
  listening to him ("my daughter" is a vocative). The current Spanish
  asks the player whether they listened to his daughter: wrong subject
  and object. The span starts after "se ha ido, ", so the full sentence
  reads "Oh, mi hija, mi hija se ha ido, hija mía, ¿por qué no quisiste
  escuchar?".

### D6. DialogueInfo 280595387110124720

- English: "Delyna, daughter, so bold. So stupid. Bold and stupid spy."
- Current: `Audaz y estúpido espía`
- Proposed: `Audaz y estúpida espía`
- Reason: gender. The spy is Delyna, his daughter; the two sentences
  before already say "tan audaz. Tan estúpida".

### D7. DialogueInfo 2823228763200130073 (Temple guard Idle, Bloodmoon) -- VOICED

- English: "Submit to the Three, the Spirits, and Thy Lords."
- Current (src/Espanol - Morrowind/31_Dialogue/3625_Idle.json): `los Espíritus y Vuestros Señores.`
- Proposed: `los Espíritus y tus Señores.`
- Reason: address mismatch inside one sentence: the tú imperative
  "Sométete" with the vos/vosotros possessive "Vuestros". "Thy" is
  singular, and a guard to a passer-by is not an inferior to a lord, so
  tú under 158(1); the possessive must follow the verb. This is a Voice
  (Idle) line: it stays frozen with its clip; listed for the record only.

### D8. DialogueInfo 31338133502524219876 (frost atronach, Tower of Tel Fyr riddle; Greeting 5, not a Voice line)

- English: "Answer this riddle for me, mortal. Or does thy blood run cold?"
- Current (src/Espanol - Morrowind/31_Dialogue/2863_Greeting_5.json): `Contestad a este acertijo para mí, mortal. ¿O vuestra sangre corre fría?`
- Proposed: `Contesta a este acertijo, mortal. ¿O se te hiela la sangre?`
- Reason: two errors. (1) Address: a Daedra speaking down to a mortal is
  a superior to a mortal, which takes tú under DECISIONS 158(1); the
  vos here is the only one among the three sibling atronachs (flame
  3226011992165631119 "Contesssta", storm 1659419319216922564
  "Responde ... vénceme"). "Thou" is not a reason for vos by itself
  (158(1)). (2) "does thy blood run cold" is the idiom for fear; "corre
  fría" is a literal calque the Spanish reader does not read as fear,
  while "se te hiela la sangre" is the Spanish idiom. "para mí" is
  dropped as a calque. The word "acertijo" (declared link) survives.
  The variety-keep row's reason ("a Daedra, archaic English 'thy blood'")
  would no longer apply after this fix; whether to drop the row is the
  owner's call. The address half depends on the owner question above;
  if the keep row wins, apply only the idiom:
  `Contestad a este acertijo, mortal. ¿O se os hiela la sangre?`.

## Address errors (subject to the owner question above)

### A1. Book bk_vivec_murders, paragraph 6: Nerevar and Dumac, equals, in vos

- English: Nerevar "You must give up your worship of the Heart of
  Lorkhan or I shall forget our friendship..."; Dumac "...And to come at
  my door in this way, arrayed in arms and armor and with your hosts
  around you, tells me you have already forgotten our friendship. Stand
  down, my sweet Nerevar, or I swear by the fifteen-and-one golden tones
  I shall kill you and all your people."
- Current span 1 (src/Espanol - Morrowind/28_Book.json): `¡Debéis renunciar a vuestra veneración del Corazón de Lorkhan`
- Proposed: `¡Debes renunciar a tu veneración del Corazón de Lorkhan`
- Current span 2: `con vuestras huestes a vuestro alrededor, me dice que ya olvidasteis nuestra amistad. Retiraos, querido Nerevar, o juro por los quince-y-un tonos dorados que os mataré a vos y a vuestra gente`
- Proposed: `con tus huestes a tu alrededor, me dice que ya olvidaste nuestra amistad. Retírate, querido Nerevar, o juro por los quince-y-un tonos dorados que te mataré a ti y a tu gente`
- Reason: two kings and old friends ("my sweet Nerevar") are equals,
  which take tú under 158(1); the brief and ruling 11 of
  scratch/20261016-lessons-rulings.md say the same. Nerevar already
  says tú to Dagoth-Ur in this book ("Quédate aquí"). Alternative
  reading for span 1: Nerevar's "you ... your worship" may be plural (the
  Dwemer, and Dumac answers "We shall not relinquish"), in which case
  span 1 stays as a vosotros and only span 2 changes.

### A2. Book BookSkill_Athletics1: Jalemmil and her son Zarek in mutual vos

- English: the whole dialogue between mother and son uses thee/thou
  ("I thought thou had been kidnapped", "Thou should have seen these
  men, mother"), and the kidnappers' note to her says "We have thy son
  ... with thee shortly".
- Spans (src/Espanol - Morrowind/28_Book.json), each checked once:

| Current | Proposed |
|---|---|
| `Tenemos a vuestro hijo` | `Tenemos a tu hijo` |
| `En breve nos pondremos en contacto con vos para comunicaros nuestras exigencias` | `En breve nos pondremos en contacto contigo para comunicarte nuestras exigencias` |
| `No me digáis que ya mandaron` | `No me digas que ya mandaron` |
| `Pensé que os habían raptado` | `Pensé que te habían raptado` |
| `Teníais que haber visto a esos hombres, madre.  A cualquiera de ellos le habría costado pasar por la puerta principal, os lo aseguro` | `Tenías que haber visto a esos hombres, madre.  A cualquiera de ellos le habría costado pasar por la puerta principal, te lo aseguro` |
| `¿Os rescataron?` | `¿Te rescataron?` |
| `y sé cuánto os preocupáis` | `y sé cuánto te preocupas` |
| `—¿Qué hicisteis?` | `—¿Qué hiciste?` |
| `Pero ¿volvisteis? —preguntó Jalemmil, asombrada—. ¿No fue entonces cuando escapasteis?` | `Pero ¿volviste? —preguntó Jalemmil, asombrada—. ¿No fue entonces cuando escapaste?` |
| `Eso podríais pensar` | `Eso podrías pensar` |
| `Pero teníais que haber visto el terreno` | `Pero tenías que haber visto el terreno` |

- Reason: a mother and her son are kin, and neither is an inferior
  addressing a god or lord, so tú under 158(1) ("thou" is not a reason
  for vos by itself). The brothers already say tú to Zarek ("un mocoso
  como tú", "Te lo demostraré") and he to them. The kidnappers' note is
  a stranger to a mortal and follows the same rule; if the owner prefers
  to keep the note's vos as a courtly threat, its two spans can stay
  while the family dialogue changes. The keep row's reason ("archaic
  English thou/thee throughout") would no longer hold after this; the
  row stays unless the owner removes it.

## Unclear

### U2. Book bk_vivec_no_murder, paragraph 19: vosotros in Vivec's closing warning

- English: "But we insist you adhere to Temple doctrine ... Act as a
  dutiful priest should, in accordance with your vows of obedience ...
  Defy me, and you will know what it is to stand against a god."
- Current: `Pero os exigimos que os ciñáis a la doctrina del Templo` ...
  `Actuad como debe hacerlo un sacerdote fiel a su deber, conforme a vuestros votos` ... `Desafiadme, y sabréis lo que es enfrentarse a un dios.`
- The frame says the words are addressed to the Dissident Priest and to
  the Inquisition magistrates, so the vosotros of paragraph 2 ("me
  habéis pedido") is a group and correct. The closing warning ("a
  dutiful priest", "your vows") reads as aimed at the priest alone,
  which under 158(1) (a god to a mortal) would be tú.
- Recommendation: keep. The English "you" does not mark number, the
  magistrates are present and may be priests under the same vows, and a
  switch to tú mid-paragraph would read as a slip.

## Mechanical (not meaning)

### M1. DialogueInfo 28643110711167622166 (Dagoth Ur, "preguntas finales")

- Current (src/Espanol - Morrowind/31_Dialogue/1666_preguntas_finales.json): `por vuestro saqueo y  espolio` (double space)
- Proposed: `por vuestro saqueo y espolio`
- No meaning error in the line; the vosotros there covers "you and your
  Emperors", a group.

## Records with no error, and what was checked

- bk_SpiritOfTheDaedra: Daedra to mortals in vosotros (a group); every
  heading and the hunt simile match the English.
- bk_vivec_murders: the poisoned candles/robes/invocations, Azura's
  curse, Dumac's oath; only A1.
- bk_vivec_no_murder: "concesiones" per 313(10); Sotha Sil's "Vuestra
  era" is plural (the old gods), then tú to Azura; only U2.
- bk_vivecs_plan: tú to the player per 313(2)/314(a); "un Kagrenac
  mortal" kept per 313(3).
- BookSkill_Athletics1: meaning is faithful; "ni tan a menudo ... ni
  tan poco" per 314(3); Ulin's "it would take him time" rendered by
  intent; only A2 (address).
- BookSkill_Sneak3: vos to Azura, tú from Azura; the editor's notes
  match.
- bk_RealBarenziah1: the blessing ("Concededle vuestro consejo y
  vuestras bendiciones, vosotros amables dioses ... su saber y su
  bienestar, su gente y su linaje") and "Bendecidla, bendecidla" are
  faithful; nothing else clearly wrong.
- bk_realbarenziah4: the incantation to Ephen is faithful; "his son",
  "his father's old friend" kept per 313(3); pun names per 313(8); only
  B1.
- sc_FiercelyRoastThyEnemy_unique: faithful.
- BookSkill_Athletics2, BookSkill_Acrobatics2, BookSkill_Mysticism5,
  bk_Airship_Captains_Journal: the letters' and journal's misspellings
  carry the right sense; "la cruz occidental" matches the other two
  Dance in Fire books.
- bk_yellowbookofriddles: all three riddles stay solvable; the reversed
  answers decode to "La respuesta: plomo", "Me matarás con una espada."
  and "El orco"; the logic riddle checks (only the Khajiit's statement is
  true if the Orc did it).
- 26442662180976552: the rest of the line ("nuestros sentidos vibrando
  ... nuestras voces entremezclándose") is faithful.
- 31776119681834815685: Dagoth Ulen's "you poor fools" is mortals as a
  group, so vosotros fits.
