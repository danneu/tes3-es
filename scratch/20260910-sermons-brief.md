# Brief: raise the 36 Lessons to the sermon register (pass 7)

Item: ROADMAP pass 7, "Raise the other 15 volumes of the 36 Lessons to the
sermon register (vosotros / vos reverencial) so all 37 read in one voice".
Decision entry: DECISIONS 158 (to be written with the commit).

## Why

The 36 Lessons of Vivec are scripture. DECISIONS 33 allows vosotros and the
reverential vos exactly there: "the archaic or sacred register that Latin
American readers know from the Bible and dubbed period drama". 22 volumes
were listed in `variety-keep.txt` and kept that register through pass 5.
The other 15 had already been migrated to ustedes/tú before the keep list
existed, so the series now speaks in two voices. This item raises the 15 so
that all 37 records read like the 22.

## The set

The 15 records to raise, all in `src/Espanol - Morrowind/28_Book.json`:

    BookSkill_Athletics3      sermon 1
    BookSkill_Alchemy4        sermon 2
    BookSkill_Mysticism3      sermon 4
    BookSkill_Armorer3        sermon 6
    BookSkill_Blunt Weapon5   sermon 9
    bookskill_heavy armor5    sermon 12
    BookSkill_Alteration4     sermon 13
    bookskill_long blade3     sermon 17
    BookSkill_Alchemy5        sermon 18
    bookskill_enchant4        sermon 19
    BookSkill_Armorer4        sermon 25
    bookskill_sneak5          sermon 26
    BookSkill_Armorer5        sermon 29
    bookskill_medium armor5   sermon 33
    BookSkill_Mysticism4      sermon 36

The models, already in the register (read at least three before writing):
`BookSkill_Axe4` (sermon 5), `BookSkill_Short Blade5` (sermon 30),
`bookskill_unarmored5` (sermon 34), `BookSkill_Short Blade4` (sermon 10).
The English of any record: `just en Book <id>`; the Spanish is in the file.

## Rules

1. Address forms, the whole point of the item:
   - A group addressed directly (Vivec to the Velothi, Ayem to the people,
     a speaker to "you all") takes vosotros: "ustedes" -> "vosotros",
     verbs to the second person plural ("miren" -> "mirad", "deben" ->
     "debéis", "saben" -> "sabéis"), "les/los/las" as the object of that
     address -> "os", "su/sus" -> "vuestro/vuestra/vuestros/vuestras",
     "se" reflexive of that address -> "os" ("márchense" -> "marchaos").
   - A god, king or lord addressed by an inferior takes the reverential
     vos: "¿Por qué hacéis esto, mi señor?", "vos sabíais", "vuestro
     templo", "os pido". Vivec, Ayem, Seht, Nerevar as Hortator, Molag Bal,
     the Daedra and the dwemer kings are addressed this way by those below
     them; the models show it.
   - A superior speaking down to a mortal, and equals speaking to each
     other, use tú, as the models do (Ayem to the netchiman's wife: "En ti
     hay una imagen ... que repetirás").
   - Vivec speaking to the reader in the closing formulas and asides keeps
     whatever the models do for the same formula; the closing line is
     "El final de las palabras es ALMSIVI" in every volume (DECISIONS 144)
     and stays.
   - Do not change a singular tú to vos merely because the English has
     "thou": thou is singular and mostly plain in these texts. Vos is for
     reverence, vosotros for number.
2. Only the register moves. Lexicon stays neutral Latin American (no
   coger, vale, ordenador, etc. come back); sentences are not otherwise
   rewritten. Fix an outright error against the English only if you meet
   it while raising a sentence, and say so in the note.
3. Every third-person pronoun that a raise touches must agree: once a
   group is "vosotros" it is "vuestro" and "os" for the rest of the volume.
   Read the whole record before writing; a sermon is one voice.
4. Markup (`<BR>`, `<DIV>`, `<FONT>`, `\r\n`), the heading line, names,
   the seven-syllable spells and coinages stay byte for byte. Nothing
   outside the `text` field changes.
5. Accents on the raised verbs: mirad, decid, sabéis, habéis, seréis,
   erais, fuisteis, vuestro; the imperative of ir is "id", of ser "sed".
6. A record where nothing addresses a group or a superior is returned
   unchanged with a note saying so; do not invent a raise.

## Output

Write `tmp/pass7/sermons/<slice>.json`: a JSON list of objects
`{"id", "text", "note"}`, one per record in your slice, `text` being the
full new text (unchanged text if kept). The note lists what was raised (who
addresses whom, the forms changed) and any error fixed. Do not edit `src/`.
