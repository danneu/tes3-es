# Dialogue casing, quotes and "solo" -- dry run

ROADMAP pass 6; DECISIONS 49 items 1, 5 and 6; calques inventory
`scratch/20260904-calques-dialogue.md` sections S5 and S6. Scope:
DialogueInfo records only (34471 of them, in the four `*_Dialogue` folders
under `src/`), field `text` plus the player-visible string literals of
`script_text`. Books are another agent's.

Script: `scripts/dialogue_case.py` (modelled on `scripts/ranks.py`, reusing
`demonyms.py`'s helpers, `protect.py`'s cell vocabulary and `spell.py`'s
script-literal helpers). `--apply` is implemented and has NOT been run on
`src/`. Reports of this dry run are in `tmp/case-dry/`.

    python3 scripts/dialogue_case.py src/* --report tmp/case-dry

## Counts

| fix | occurrences | records | report |
| --- | --- | --- | --- |
| `names`  cited record names follow their `name` field | 1339 | 1179 | `tmp/case-dry/dialogue-names.tsv` |
| `case`   common nouns in running prose | 2136 | 1741 | `tmp/case-dry/dialogue-case.tsv` |
| `titles` journal quest names | 1069 | 750 (of 1797) | `tmp/case-dry/dialogue-titles.tsv` |
| `quotes` single -> double quotes | 859 pairs | 629 | `tmp/case-dry/dialogue-quotes.tsv` |
| `solo`   sólo -> solo | 1324 | 1274 | `tmp/case-dry/dialogue-solo.tsv` |

29 records are skipped as listed in `spell-nofix.txt`, `variety-keep.txt` and
the `record` rows of the exception table. 17 single quotes do not pair and are
left for hand review (`tmp/case-dry/dialogue-quotes-unpaired.tsv`).

The pass is idempotent: applied to a copy of `src/` and re-run, all five fixes
report 0. The JSON round trip was verified on the copy (indent 2,
`ensure_ascii=False`, trailing newline, `\r\n` inside strings intact, same line
count, no field other than `text` and `script_text` touched).

S6 measured "about 6000 occurrences in 3900 records". That number counted every
mid-sentence capital whose lower-case form is frequent, so it also counted
place and person names the tables did not know (`Cuartel Extranjero` alone is
172 of the 178 `Extranjero`). The scripted part of S6 is the 4544 occurrences
of `names` + `case` + `titles` above; the rest is table rows and the family
decisions below.

## Fix A1: `names` -- a cited name follows its `name` field

Pass 4 sentence-cased every `name`; prose still quotes them in Title Case.
DECISIONS 49 item 8 already says a book title cited inside prose follows the
book's name field, and the same argument covers item and spell names. So the
fix takes every `name` of two words or more and rewrites a case-insensitive
citation of it in dialogue to the casing of the name itself. It only ever
lower-cases: a character where the name has a capital and the text does not is
left as the text has it, so the pass can never introduce a capital.

    La Lengua Común            -> La lengua común                 76
    Intervención Divina        -> Intervención divina             55
    Anillo de Luchador         -> Anillo de luchador              42
    Curar Enfermedad Común     -> Curar enfermedad común          19
    Antecedentes de la Ley dwemer -> Antecedentes de la ley dwemer 18
    Botas de Velocidad Cegadora   -> Botas de velocidad cegadora   14

337 distinct rewrites; the full table is the `word` column of
`tmp/case-dry/dialogue-names.tsv`. This is the engine that keeps the qualifier
in step with the head noun: the word list alone turns "un Casco de Oso de las
Nieves" into "un casco de Oso de las Nieves".

## Fix A2: `case` -- common nouns in running prose

An explicit word list, as `ranks.py` has, not a heuristic, so the pass stays
reviewable. Each group is settled by pass 4's names, not by this pass:

1. item and equipment head nouns (pass 4 wrote "Espada de hierro", so the head
   noun is lower case everywhere but as the first word of a label): anillo,
   amuleto, bastón, túnica, bota, cinturón, cinto, casco, coraza, brazal,
   hombrera, zapato, guantelete, greba, espada, hacha, daga, maza, escudo,
   arco, flecha, dardo, camisa, pantalón, falda, capa, guante, poción,
   pergamino, llave, gema, copa, cota, cinta, tanto, lanza, martillo, saya,
   jubón;
2. schools of magic and spell head nouns, which standard Spanish lower-cases:
   conjuración, alteración, ilusión, restauración, destrucción, misticismo,
   alquimia, encantamiento, intervención, invisibilidad, levitación;
3. diseases: plaga, enfermedad, fiebre, veneno, maldición, peste;
4. documents and errands: escrito, papel, informe, nota, carta, recibo,
   contrato, licencia, permiso, peregrinaje;
5. offices `ranks.py` did not carry (DECISIONS 46): canónigo, sobrecargo,
   factor, joyero, alcaide, sanador.

Top counts: Anillo 275, Plaga 146, Escrito 123, Bastón 83, Conjuración 80,
Espadas 76, Amuleto 70, Intervención 68, Canónigo Supremo 66, Casco 57,
Túnica 53, Cota 47, Peregrinaje 46, Botas 45, Cinturón 45, Espada 45,
Papeles 41, Cinto 41, Hombrera 36, Dardo 33.

Guards: the phrase list and the cell names protect a span; a match next to a
hyphen is skipped (the compound epithets, "Bragor Zapatos-Nuevos",
"maldición-de-Carne"); `%Placeholders` are skipped; a first word of a sentence
keeps its capital.

## Fix A3: `titles` -- journal quest names

1797 DialogueInfo records carry `quest_state == "Name"`: these are the quest
titles of the journal index, and 750 of them are still English Title Case
("Gremio de los Guerreros: El Libro de Códigos"). They take the sentence case
of DECISIONS 44, with the same protections plus the attestation test
`book_headings.py` uses (a word the corpus never writes in lower case is a
proper noun and keeps its capital). The first word of the title and the first
word after `: ` keep their capital, which is also S6's rule for the journal
header ("Faccion: descripcion en minusculas").

    Gremio de los Guerreros: El Libro de Códigos -> ... El libro de Códigos
    Mehra Milo y las Profecías Perdidas          -> ... las Profecías perdidas
    Culto Imperial: Recolectando Cuero de Netch  -> ... Recolectando cuero de Netch

## Fix B: `quotes`

859 pairs in 629 records. Only a pair is converted: an opening `'` (preceded by
a space, a bracket, an opening `¿` `¡` or the start of the text, and followed by
a non-space) matched with the next closing `'`. An apostrophe between two
letters or digits is never touched (Ald'ruhn, Rithari's, the illiterate "na'",
"tien'"), and neither is a quote inside a protected topic id or cell name
("Balmora, Caius Cosades' House"). Inside a `script_text` literal the fix is
disabled outright: the literal is itself delimited by `"`, so writing a `"`
into it would end the string and break the Choice line.

17 marks do not pair and are listed for hand review; they are three families:
a closing quote whose opening is missing ("Has limpiado el nombre de mi
marido'."), a mixed pair that opens with `'` and closes with `"` ("Comentado
Anuad' y "ABC del bárbaro."), and the dropped-letter apostrophes of drunk or
illiterate speech that sit at a word edge ("scumble....'").

## Fix C: `solo`

1324 occurrences in 1274 records (805 `sólo`, 519 `Sólo`), MessageBox, Choice
and Say literals included, through `spell.sub_script_literals`. `aún` / `aun`
is deliberately out of scope.

## Family decisions for the owner

Where pass 4's names already settle a word, it is settled here the same way and
is not listed. These are the ones the names do not settle.

**1. Should the `names` fix run at all (1339 occurrences, 1179 records)?**
It is the largest and the most mechanical piece, and it is the only one that
keeps a cited name whole. Its risk is that it inherits any error in a `name`
field: eight pass-4 slips were found this way (below) and are excluded by
name. Recommendation: run it, and read the 337-row rewrite table once before
applying. Rejected: leaving cited names to the prose writers, which means 1179
records get a judgment call each for a question the name field already answers.

**2. Journal quest names (750 records).** S6 asks for
"Faccion: descripcion en minusculas". Recommendation: run `titles` as
described, the whole title in sentence case with the first word after the colon
capitalized. Rejected: lower-casing after the colon too
("Gremio de Magos: gema de alma falsa", the calques inventory's own example);
the colon here separates a label from a title, and a title starts with a
capital in Spanish as in English.

**3. `Casas` (310 occurrences), `Grandes Casas` (222 of them).** The table
already keeps `Casa` capitalized as the Great House institution (DECISIONS 30
row: "Great House (`Casa Dagoth`) vs `casa` the building"), and `Gran Casa` and
`Sexta Casa` are protected phrases. Recommendation: follow the names, keep the
capital, and add the phrase rows `Grandes Casas`, `Guerras entre Casas` and
`Casa de los Problemas` so the plural is protected like the singular.
Rejected: lower-casing the plural, which would split the corpus against its own
singular.

**4. `Tribunal` (317), `Nueve Divinos` (196/80), `Legiones` (74),
`Imperio`, `Gremio`, `Templo`, `Consejo`.** The singulars are all DECIDED rows
of the table (DECISIONS 30); only the plurals and `Tribunal` have no row.
Recommendation: add `Tribunal` as a `deity` row (the three god-kings, like the
existing "los Tribunos" row of DECISIONS 46), `Legiones` as a `faction` row and
`Nueve Divinos` as a phrase row; nothing to rewrite. Rejected: lower-casing
`Tribunal` as an institution, which would contradict the `Templo` row it always
appears beside.

**5. `Extranjero` (185).** 172 of them are `Cuartel Extranjero`, the Vivec
Foreign Quarter, a place. The remaining 13 are the common noun "outlander",
whose topic id is already lower case (`extranjero`). Recommendation: add
`Cuartel Extranjero` as a `place` phrase row and let the 13 fall to the prose
batches. Rejected: a word row for `Extranjero`, which would protect the common
noun as well.

**6. Three topic ids diverge from the prose after fix A2:** `Escrito` (123
uses), `Espadas` (76), `Alcaide` (12). The engine matches a topic
case-insensitively, so nothing breaks either way (GUIDELINES, "What never
changes"), but the corpus would spell the id one way and the prose another.
Recommendation: rename the three with `scripts/rename_topic.py` in the same
commit, as pass 6 did for the 48 rank ids and the 108 demonym ids. Rejected:
leaving them, which re-opens a question the earlier renames closed.

**7. `Dios` (45) and `Dioses` (42), mostly the interjection "¡Por los
Dioses!".** No name settles it: `Dios` is not a name here but the generic
noun. Standard Spanish writes "por los dioses" and capitalizes `Dios` only as
the monotheist's name. Recommendation: add `dios` to the `case` word list so
the interjection and "el dios Dragón" go lower case, keeping every deity name
protected by its own row. Rejected: keeping the capital, which is the English
habit the pass exists to undo.

**8. `Occidental` / `Occidentales` (88).** These read as demonyms ("estilo
Occidental", "colonos imperiales Occidentales"), which DECISIONS 30 lower-cases.
Recommendation: add them as `demonym` rows in the proper-noun table and let
`scripts/demonyms.py` sweep them, not this pass, so all demonyms stay in one
place. Rejected: doing it here, which would put a demonym rule in two scripts.

**9. `sacerdotes Disidentes` (48).** The table protects the phrase
`Sacerdotes Disidentes`, so only the fully capitalized form is safe today.
Recommendation: lower-case `disidentes` when the head noun beside it is
already lower case, as a two-row phrase addition. Rejected: capitalizing
`Sacerdotes` to match the table, which spreads the English habit instead.

**10. `Cinturón de la armadura de dios` (the name field).** The `names` fix
copies it into prose. `dios` here is the deity in "God's Armor".
Recommendation: fix the `name` field to "Cinturón de la armadura de Dios" (a
pass-4 residue) before applying, so prose does not inherit it. Rejected:
special-casing it in this script.

## Proper-noun rows to add (227)

`tmp/proposed-proper-nouns.tsv` holds them in the table's row format. They are
the residue words that are attested capitalized in an Npc, Creature, Region,
Faction or Cell name and are (almost) never written in lower case in dialogue:
person and place names that never appeared in a non-initial position of a
`name` field, so pass 4's table has no row for them. Together they cover 3673
dialogue occurrences. The largest: Neloth 100, Skyrim 96, Addhiranirr 90,
Coliseo 88, Falco 70, Sil 69, Carius 64, Llethan 63, Darius 62, Dilborn 60,
Habasi 56, Angaredhel 56, Ra 51, Mossanon 51, Kaushad 44, Kaye 42, Hrundi 42,
Thrud 39, Odai 39, Karrod 38.

37 phrase rows are proposed as well; they are `EXTRA_PHRASES` in the script and
must move into the table before the pass is applied (the script says so in a
comment): Cuartel Extranjero, Vallado Espiritual, Gran Catedral, Gran Bazar,
Gran Salón, Gran Sala, Muro Sur, Pantano Negro, Mar Interior, Mar de Fantasmas,
Salón del Aguamiel, Fondo Buckmoth, Barrio Paraíso, Valle del Viento, Luna
Sangrienta, Nueve Divinos, Grandes Casas, Gran Casa, Guerras entre Casas,
Primera/Segunda/Tercera/Cuarta Era, Tejedora de Telarañas, Sacerdotes
Disidentes, Casa de los Problemas, Cuatro Esquinas, Siete Visiones, Siete
Pruebas, Siete Gracias, Siete Maldiciones, Primera..Séptima Prueba.

## Name fields to fix by hand (pass 4 slips)

Found by the `names` fix and excluded from it by name, so prose does not
inherit them. They are not this agent's files:

    Molag mar                     three Activator signposts   -> Molag Mar
    Maar gan (+ two variants)     three Activator signposts   -> Maar Gan
    Sotha sil                     an Activator signpost       -> Sotha Sil
    Alma de Sotha sil             a Spell name                -> Sotha Sil
    Compañía minera de caldera    an Activator signpost       -> Caldera
    Dagoth drals                  a Creature name             -> Dagoth Drals

## What is left afterwards

Measured on the applied copy: 17039 mid-sentence capitals in 8724 records are
still there. 3673 of them are the 227 proposed proper-noun rows, which cost
nothing to accept; the other 13366 are the long tail -- one-off person and
place names, place phrases the tables would have to spell out, and genuinely
doubtful words. That tail is the prose batches' work, as DECISIONS 49 item 5
intends ("leave only the long tail to the writers"). The full apply diff of the
test copy is `tmp/applytest-diff.txt` (1974 files, all of them under a
`*_Dialogue` folder).

## Applied

All ten recommendations were accepted by the owner on 2026-09-04 and applied in
five commits (`names` + the name fields, `case` + tables + topic renames,
`titles`, `quotes`, `solo`). What changed against the plan above:

* the 227 proposed word rows became 214: `J`, `M`, `Durmiente`, `Curtidores`,
  `Cerveceros`, `Tintoreros`, `Sastres`, `Alcantarillado`, `Pierna`, `Gorda`,
  `Sexta`, `Alado` and `Horca` were dropped as common nouns or single letters;
  `Guar Alado` went in as a phrase instead, and `Septim`, `Tribunal` and
  `Legiones` as words. The 38 phrase rows and the `Occidental` demonym row are
  in the table too, so `EXTRA_PHRASES` is gone from the script;
* 22 `name` fields were corrected first, so the `names` fix inherits them: the
  eight of the list above plus six more "de caldera" names (the town), the
  belt's "de Dios", "Anillo Septim" (the dynasty, not the coin), "Fuego de
  Dios", "Santuario del Tribunal", "Cantón del Coliseo" and "Llave de la celda
  del Coliseo". "Caldera Mining Company" follows the cell name
  "Caldera, Oficina de la Compañía Minera": "Compañía Minera de Caldera";
* the sample check found two classes the script now handles: an ALL-CAPS token
  is never lowered ("AZÚCAR LUNAR", "Intervención de ALMSIVI"), and a `name`
  field that itself lower-cases a word the table protects is dropped from the
  `names` map instead of being copied into prose.
