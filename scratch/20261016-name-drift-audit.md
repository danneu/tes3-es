# Name drift audit (2026-10-16)

Read-only. Nothing in `src/` or the sidecars was edited. The audit asks one
question: when the English prose quotes a named record verbatim, does the
Spanish of that record carry the record's Spanish name?

## Method

The helper is typed Python in the session scratchpad, run against
`tmp/aligned.tsv` after a fresh `just align`:

- `name_drift.py <repo> <outdir>` is the main pass.
- `old_names.py <repo> <out.tsv>` is the pass-7 residue sweep.
- `show.py` is a row viewer.

All three live in
`/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/`.
The raw tables are in its `out/` folder (`mismatches.tsv`, `fuzzy.tsv`,
`fewer.tsv`, `cased.tsv`, `multi.tsv`, `plugins.tsv`, `names.tsv`,
`old_names2.tsv`).

1. **Names.** The `name` field of Book, Weapon, Armor, Clothing, MiscItem,
   Ingredient, Alchemy, Light, Apparatus, Door, Npc, Creature, Spell,
   Container, Activator, Faction, Region and Birthsign records.
   - Cell names are added through `scripts/cell_parity.py#pair_cells`.
   - When both sides of an interior name have the same number of comma
     parts and the same town, each part is paired too ("Throne Room" ->
     "Salón del Trono").
   - One English name maps to the set of every Spanish name it has, and any
     member counts.
   - Accepted forms also include the paired Spanish topic id from
     `topics.tsv` and the `forward_spanish_forms` of a term whose English
     form equals the name.
2. **Distinctiveness.**
   - Multi-word names are kept. A name is "generic" when every capitalized
     word also occurs in lower case in the English corpus and the record is
     an item, container, activator, door or creature.
   - A single capitalized word is kept only when the English corpus never
     writes it in lower case, or writes it capitalized mid-sentence at
     least 4 times as often.
   - All-caps developer labels are dropped.
3. **Prose.**
   - DialogueInfo text (this covers journals and quest names), Book text,
     and the MagicEffect, Class, Birthsign, Skill and Race descriptions.
   - Script records paired by id between `tmp/en` and `src/`, comparing the
     string literals on MessageBox, Say and Choice lines.
   - Dialogue result scripts (`script_text`), paired by info id, through the
     same literal extractor (the Choice buttons).
   - Not covered: infos whose id the Spanish regenerated have no
     `script_text` pairing, because aligned.tsv pairs only their `text`.
   - Escaped `\n` and `\r`, and book tags, become spaces.
4. **English match.** One alternation, longest name first, case-sensitive and
   word-bounded. A name inside a longer matched name never fires on its own.
   The record's own name field never counts against itself.
5. **Spanish check.** Tiers, folding accents and case:
   - **exact:** an optional leading article dropped, an optional plural
     `-s`/`-es`, a trailing parenthesis dropped.
   - **punct:** separators loosened (hyphens, quotes).
   - **stem:** content-word stems in order within a small window.
   - Only "no tier" counts as a mismatch. The punct and stem hits were read
     separately.
6. **Side lists.**
   - **fewer:** the English names a thing N > 1 times and the Spanish fewer.
   - **case-only:** a name with inner capitals appears only in another
     casing.
   - **one English name, several Spanish names.**
   - **one record id, several Spanish names across the three plugins.**
7. **Residue sweep (`old_names.py`).** Every `es` -> `es_new` pair in
   `tmp/pass7/*-final*.json` (items, books, NPCs, creatures, spells). The old
   Spanish name is searched in all Spanish prose and script strings, and a
   hit is marked strong when that record's English names the thing.
8. **Triage.** Every mismatch, fuzzy, residue and case-only group was read
   by hand. `just ctx` was used for the topic+filters rows, `rg` checked how
   the rest of the corpus names the place, and `linkmap/links.tsv`,
   `topics.tsv`, `spell-nofix.txt` and `variety-keep.txt` were checked for
   every REAL record. **No REAL or UNCLEAR record is in spell-nofix.txt or
   variety-keep.txt.**

## Raw counts

| measure | count |
|---|---|
| English names collected / kept | 9345 / 9088 (proper 6327, single-word proper 1144, generic 1378, lower-case multi-word 239) |
| prose rows scanned | 33978: 223 script pairs and 1074 dialogue result-script pairs |
| English name hits | 26034 |
| Spanish found: exact / punct / stem / none | 25602 / 23 / 136 / 111 |
| "fewer" rows (low confidence) | 174 |
| case-only rows | 144 |
| one English name, several Spanish (proper) | 17 names |
| one record, several Spanish names across plugins | 0 (22 records live in two plugins, all identical) |
| residue hits of pass-7 old names | 424 (28 strong, 396 weak) |

Triage outcome. Each REAL item, by the list it came from:

- **The 111 mismatches:** R1-R8, R10, R12 and R16. The rest are OK or
  UNCLEAR (U6-U11).
- **The 159 fuzzy rows:** R9 and R18; U10.
- **The 144 case-only rows:** R15 and R17; U12 and U13 (U12 was confirmed against
  every shrine script).
- **The residue sweep:** R11. It also independently confirms R1, R3 and
  R5.
- **The reverse checks** (one name with several Spanish names, banner
  against cell): R13 and R14; U1-U5.
- **The fewer list (174 rows):** sampled (Wraithguard, East Empire Company,
  Kolfinna, Pinetear, Ebony Mail, Big Helende, Bivale Teneran). Every gap
  was a pronoun or a short form ("el Guardamano"), so it holds no REAL.

Every REAL record lives in one plugin file, named in its item. The only
record with two copies is U7's (Tribunal and Bloodmoon).

## REAL

Each item gives: the name, the record and its Spanish name, the drifting
records, the current and proposed spans, and the link check. None of the
REAL records is keep-listed. Script fixes change string literals only, so no
quote is added or removed.

### R1. Sunder: Weapon `sunder` "Quebrantador" (DECISIONS 156(1))

- **Record:** Script `ouch_sunder` (`src/Espanol - Morrowind/08_Script.json`). English: "Sunder has dealt
  you a mortal wound."
  - Now: `Divisor te ha hecho una herida mortal.`
  - Fix: `Quebrantador te ha hecho una herida mortal.`
- **Links:** none (a script).
- Entry 156 says the scripts were swept, but this MessageBox was missed.

### R2. Extra-Comfy Pillow: MiscItem `misc_uni_pillow_unique` "Almohada requetecómoda" (DECISIONS 156(3))

- **Record:** Script `pillowScript` (`src/Espanol - Morrowind/08_Script.json`). English: "Your sleep is very
  restful on your Extra-Comfy Pillow".
  - Now: `con tu almohada Extra-Cómoda`
  - Fix: `con tu almohada requetecómoda`
- **Links:** none.

### R3. Spirit Bear: Creature `bm_bear_spr_unique` "Oso espíritu" (pass-7 rename from "Espíritu oso")

- **Records:** Scripts `weretracker2Script` and `weretrackerStatScript`
  (`src/Espanol - Bloodmoon/05_Script.json`), the same MessageBox. English: "The Skaal trackers have
  abandoned their quest for the Spirit Bear."
  - Now: `la búsqueda del Espíritu Oso.`
  - Fix: `la búsqueda del Oso espíritu.`
- The BM_BearHunt dialogue writes "al Oso espíritu", "del Oso espíritu".
- **Links:** none.

### R4. Mournhold: Cell "Mournhold"

- **Record:** Script `TribEnd` (`src/Espanol - Tribunal/04_Script.json`), Azura's voiced epilogue, four Say
  subtitles (tr_azuraend3a to 3d). English: "The skies of Mournhold are
  clear once again." The Spanish says Morrowind all four times.
  - Now: `Los cielos de Morrowind están claros una vez más.` (x4)
  - Fix: `Los cielos de Mournhold están claros una vez más.` (x4)
- **Links:** none.
- The same strings carry other errors the editor may want to fix in the same
  pass (they are not name drift):
  - `Lo has hecho bien mortal` needs a vocative comma.
  - `el podría aún formar parte` and `pensé que el formaría parte` need
    "él".
  - `Vivec, está muerto` copies the English stray comma.

### R5. Temple shrine blessings: Spell names (DECISIONS 152; Grace -> Gracia per the spells-final rows)

The Choice button that asks for the blessing must carry the spell's name.
All three scripts are in `src/Espanol - Morrowind/08_Script.json`.

- **Script `shrineTemple`.** English "Lady's Grace".
  - Now: `"La Bendición de la Doncella"`
  - Fix: `"Gracia de la Doncella"` (Spell `lady's grace shrine`)
- **Script `shrineRilm`.** English "Rilm's Grace".
  - Now: `"La Bendición de Rilm"`
  - Fix: `"Gracia de Rilm"` (Spell `rilm's grace`)
- **Script `shrineVeloth`.** English "Veloth's Indwelling".
  - Now: `"La Morada de Veloth"`
  - Fix: `"La inhabitación de Veloth"` (Spell `veloth's indwelling`)
- **Links:** none.
- The other 13 shrine scripts already use the spell's words. Case-only
  differences remain on several buttons; see U12.
- Side finding: shrineRilm's `"Si"` button lacks its accent (`"Sí"`).

### R6. Throne Room: Cell "Mournhold, Palacio Real: Salón del Trono"

The prose says "Sala del Trono" in 8 records. Four other Tribunal dialogue
lines and the cell say "Salón del Trono".

- **Records** (all in `src/Espanol - Tribunal/`, `19_Book.json` and
  `22_Dialogue/`):
  - Book `bk_irano_note`
  - DialogueInfo 1515319115167534591 and 2285517835287472448 (deslealtad
    entre los guardias)
  - DialogueInfo 165287096110089436 (Hermandad Oscura)
  - DialogueInfo 25486115102774818200 and 3101520547166011858 (Tienius
    Delitian)
  - DialogueInfo 27324325721467821148 (luchar contra mi campeón)
  - DialogueInfo 449812871240537655 (TR07_Guard)
- **Fix:** `Sala del Trono` -> `Salón del Trono`. Keep the article, so "en la
  Sala del Trono" becomes "en el Salón del Trono" and "fuera de la Sala del
  Trono" becomes "fuera del Salón del Trono".
- **Links:** no topic contains these words. The declared rows (Guardia Real,
  guardia, Helseth, evidencia de conspiración, Tienius Delitian) stay intact.
- Not included: bk_realbarenziah5's lower-case "sala del trono" names
  another palace.

### R7. Hrothmund's Barrow: Cell "Solstheim, Túmulo de Hrothmund"; topic "Túmulo de Hrothmund"

- **Record:** DialogueInfo 22907504756187992 (una tarea más). The English
  says "find the barrow of Hrothmund the Red ... Inside the barrow ... Seek
  Hrothmund's Barrow at the eye of the wolf". The Spanish says "tumba" three
  times.
- **Spans:**
  - `encontrar la tumba de Hrothmund el Rojo` -> `encontrar el túmulo de
    Hrothmund el Rojo`
  - `Dentro de la tumba descansa` -> `Dentro del túmulo descansa`
  - `Busca la tumba de Hrothmund en el ojo del lobo` -> `Busca el Túmulo de
    Hrothmund en el ojo del lobo`
- **File:** `src/Espanol - Bloodmoon/24_Dialogue/0762_una_tarea_más.json`.
- **Touches a link.** The engine matches case-insensitively, so any
  "túmulo de Hrothmund" in the line will link the topic "Túmulo de
  Hrothmund". The line's present rows are Aguamiel, hacha and Thirsk.
  - links.tsv has no en-drop or not-carried row for "Hrothmund's Barrow" on
    this line, and the gate passes. So the English link is probably not live
    for this speaker (svenja_outside); the topic's answers may be filtered to
    other speakers.
  - Unverified: the editor should run `python3 linkmap/linkmap.py check`
    after the edit. It will report the new link as undeclared or
    new-accident.
  - Declare it as a `link` row with a note ("the English names the same
    barrow; the topic explains it") if the speaker test allows it. Otherwise
    declare it as an `accident` row, or keep "tumba" only in the last
    sentence.
- Corpus: the other 22 prose uses already say "Túmulo de Hrothmund"; the
  two "tumba de Hrothmund" in the tree are both in this line.

### R8. Skaal Village: Cell "Poblado Skaal"

- **Record:** DialogueInfo 238943991687415916, the BM_SkaalAttack quest
  name (`src/Espanol - Bloodmoon/24_Dialogue/0288_BM_SkaalAttack.json`). English: "The Siege of the Skaal Village".
  - Now: `El asedio del pueblo skaal`
  - Fix: `El asedio del Poblado Skaal`
- "Pueblo skaal" elsewhere in the corpus renders "the Skaal people" and is
  right. Only this title names the village with "pueblo".
- **Links:** none (a quest name).

### R9. Kolbjorn Barrow: Cell "Solstheim, Túmulo Kolbjorn"

- **Records:** DialogueInfo 1721010094122448389, 19874107452094421220,
  285237842363716119 and 75446561807526 (topic "mi única amiga",
  `src/Espanol - Bloodmoon/24_Dialogue/0750_mi_única_amiga.json`).
  - Now: `Túmulo de Kolbjorn`
  - Fix: `Túmulo Kolbjorn` ("del Túmulo de Kolbjorn" becomes "del Túmulo
    Kolbjorn", "el Túmulo de Kolbjorn" becomes "el Túmulo Kolbjorn").
- The quest's own journal (BM_SadSeer, 5 uses) and every other Solstheim
  barrow say "Túmulo X".
- **Links:** only `draugr` rows, which are unaffected.

### R10. Morag Tong Guildhall: Cell (Ald'ruhn) "Sede de la Morag Tong"

- **Record:** DialogueInfo 920337182508630738 (Miner Arobar,
  `src/Espanol - Morrowind/31_Dialogue/2504_Miner_Arobar.json`).
  - Now: `entre la Sala del Consejo Redoran y la Sede del Gremio de la Morag
    Tong.`
  - Fix: `... y la Sede de la Morag Tong.`
- The other four uses say "Sede de la Morag Tong".
- **Links:** "Morag Tong" and "Skar" stay linked.

### R11. Fryse Hag: Creature "Arpía glacial" (DECISIONS 155(4); pass-7 rename from "Vieja Bruja Fryse")

- **Records:** DialogueInfo 28993171861636226957 and its twin
  30971152952011212842
  (`src/Espanol - Bloodmoon/24_Dialogue/0734_pequeño_consejo.json`). English: "try to get your hands on a frysehag's
  winterwound dagger".
  - Now: `una daga de herida invernal de alguna vieja bruja fryse`
  - Fix: `una daga de herida invernal de alguna arpía glacial`
- The English is lower case and one word, so the main pass missed it; the
  residue sweep found it.
- **Links:** `daga` and `las Manos` are unaffected.

### R12. Telvanni Enchanter banner: Activator `furn_bannerd_goods_v_te`

- The record itself drifts. Its name "Hechicero Telvanni" duplicates the
  Telvanni Sorcerer banner (`furn_bannerd_alchemy_v_ts`, fixed to Hechicero
  in DECISIONS 218).
- The cell is "Vivec, Telvanni, Encantador", the class Enchanter is
  "Encantador", and the prose (251743741222015110) says "encantador
  Telvanni".
- **Fix:** name `Hechicero Telvanni` -> `Encantador Telvanni`
  (`src/Espanol - Morrowind/23_Activator.json`).
- Entry 218 rules only on the Sorcerer banner and never names the
  Enchanter one.
- **Links:** none.

### R13. Miun-Gei: Enchanter banner: Activator `furn_bannerd_alchemy_v_mg`

- The cell is "Vivec, Miun-Gei: Encantador" and the class is Encantador.
- **Fix:** name `Miun-Gei: hechicero` -> `Miun-Gei: encantador`. The casing
  follows whatever U1 decides.

### R14. Female shopkeepers' banners against their cells

- Activator `furn_bannerd_clothing_01_ald_in`: `Bivale Teneran: ropero` ->
  `Bivale Teneran: ropera`. The cell is "Ald'ruhn, Bivale Teneran: Ropera"
  and the Npc is female.
- Activator `furn_bannerd_wa_shop_aldruhn`: `Dandera Selaro: herrero` ->
  `Dandera Selaro: herrera`. The cell is "...: Herrera" and the Npc is
  female.
- Casing per U1.

### R15. Menta Na's Key: MiscItem `key_menta_na`

- The record lower-cases a proper name. Creature `daedroth_menta_unique` is
  "Menta Na".
- **Fix:** name `Llave de menta Na` -> `Llave de Menta Na`
  (`src/Espanol - Morrowind/13_MiscItem.json`).
- Also add "Menta Na" (person) to `tables/proper-nouns.tsv`. The lower case
  is almost certainly the sentence-case pass lower-casing a name the table
  did not know (GUIDELINES "Names": add the proper noun to the table, never
  special-case it). Without the row, a later casing pass could undo the
  fix.

### R16. Jon Hawker: Npc `jon hawker` "Jon Buhonero"

- The upstream translated the surname, and pass 7 reviewed it and kept it
  (`tmp/pass7/npcs-slice-2.tsv`). The two IC25_JonHawker_free journals also
  say "Jon Buhonero". One Choice keeps the English.
- **Record:** DialogueInfo 186405935283923376, result-script Choice
  (`src/Espanol - Morrowind/31_Dialogue/0991_Anillo_en_la_Oscuridad.json`).
  - Now: `"Mencionas el rescate de Jon Hawker y tu gratificación."` and
    `"No dices nada acerca de Jon Hawker."`
  - Fix: `Jon Buhonero` in both.
- **Links:** none (Choice literals). Rewriting a Choice changes only the
  string literal.
- **Consequence:** the spell-allow.txt rows `Hawker` ("surname, Jon
  Hawker") and probably `Jon` go stale. Remove them once `just spell`
  confirms they are unused; the many `"Jon Hawker"` speaker_id values are
  ids, not checked text.
- If the owner would rather restore the English surname (GUIDELINES:
  proper names of people stay English unless the upstream translated
  them, which it did here), the edit runs the other way: the Npc name and
  the two journals.

### R17. Secret Caldera Ledger: Book `bk_calderarecordbook2` "Cuentas secretas de Caldera" (DECISIONS 157(4), (6))

- **Records:** DialogueInfo 2176253323006810316 and 317397797188695026,
  result-script Choices (topic "donar 500 draques",
  `src/Espanol - Morrowind/31_Dialogue/1628_donar_500_draques.json`).
  English: "Show him the Secret Caldera Ledger."
  - Now: `Le enseñas el Libro de Cuentas Secretas de Caldera.` and `Le
    enseñas el libro de Cuentas Secretas de Caldera.`
  - Fix (both): `Le enseñas el libro de cuentas secretas de Caldera.`
- This uses entry 157's full ledger shape ("Libro de cuentas de X", which
  the 31-character title shortens to "Cuentas ..."), in sentence case. It
  also makes the two copies one.
- **Links:** none.

### R18. The Fall of the Snow Prince: Book `bk_snowprince` "Caída del Prínc. de las Nieves"

- **Record:** DialogueInfo 26086230462119628166, result-script Choice
  (`src/Espanol - Bloodmoon/24_Dialogue/0779_Greeting_1.json`).
  - Now: `Además, allí había un libro, 'La Caída del Príncipe de las
    Nieves.'`
  - Fix: `Además, allí había un libro, "Caída del Príncipe de las Nieves".`
- Fix: also `en el túmulo Jolgeirr` -> `en el Túmulo Jolgeirr`, the cell's
  form.
- The other two dialogue lines quote the title as `"Caída del Príncipe de
  las Nieves"`: no article, double quotes, period outside.
- **Links:** none.

## UNCLEAR, with a recommendation

### U1. Shop and tavern banners against their cell names

Entry 215 says "a sign names its cell verbatim (entry 14)". Entry 236(4) lets
signs keep natural word order. 62 banner Activators differ from their cell's
last part.

- **Most differ only in casing.** The banners are sentence case from entries
  26 and 30; the cells keep Title Case: "Club del shalk negro" / "Club del
  Shalk Negro", "Meldor: armero" / "Meldor: Armero", "La navaja hueca" / "La
  Navaja Hueca".
- **Some also differ in the article.** "La mazmorra afortunada" against the
  cell "Balmora, Mazmorra Afortunada", and "El hoyo de Fara en el muro"
  against "Sadrith Mora, Hoyo de Fara en el Muro". Four dialogue lines quote
  the banner's form:
  - 1425616576295610166: "cantinero de La mazmorra afortunada"
  - 19314305732467947 and 439415983180316129: "en la mazmorra afortunada"
  - 527372282078813986: "cantinera de El hoyo de Fara en el muro"
- **Recommendation:** ask the owner whether entry 215 covers shop banners.
  If it does, every banner takes its cell's words and casing, and the four
  lines follow ("de la Mazmorra Afortunada", "del Hoyo de Fara en el Muro").
  The full list of 62 is in the scratchpad at
  `out/banners.txt`.

### U2. Milie Hastien: Fine Clothier

- The banner `furn_bannerd_clothing_01_hastie` says "Milie Hastien: ropero
  elegante". The cell says "Balmora, Milie Hastien: Ropero Exquisito".
- The words differ, and both forms are masculine for a female Npc.
- **Recommendation:** one wording in both places, feminine:
  "ropera exquisita" (the cell's word). The cell rename goes through
  `scripts/rename_cell.py`.

### U3. Hlaalu General Goods

- The banner `furn_bannerd_goods_hlaalu` says "Mercancías comunes Hlaalu".
  The cell says "Vivec, Hlaalu, Mercancías Generales".
- **Recommendation:** align the banner to the cell, "Mercancías generales
  Hlaalu". "General goods" is the trade sense, and "comunes" reads as
  "common, cheap".

### U4. Morag Tong Guild cells disagree with each other

- "Balmora, Gremio Morag Tong" against "Sadrith Mora, Gremio de la Morag
  Tong".
- The prose says "gremio de la Morag Tong" (22 uses) and never "Gremio Morag
  Tong".
- **Recommendation:** rename the Balmora cell to "Balmora, Gremio de la
  Morag Tong" with `scripts/rename_cell.py`. This is an owner call, because
  it changes a cell id.

### U5. Tower Dungeon cells disagree with each other

- "Tel Branora, Calabozos de la Torre" against "Tel Uvirith, Mazmorras de la
  Torre". No prose names either.
- **Recommendation:** one word for both; the corpus uses "mazmorra" and
  "calabozo" alike, so it is the owner's pick. This is low value and a cell
  rename.

### U6. Tombs of Skaalara

- **Record:** DialogueInfo 3369166081042929178 (Tótem de la Garra y el
  Colmillo). English: "it may be found in the Tombs of Skaalara". The Spanish
  says `en las tumbas antiguas de Skaalara`, and "antiguas" is not in the
  English.
- **Fix:** `en las Tumbas de Skaalara`, the cell name.
- **Touches a link.** "Tumbas de Skaalara" is a Spanish-only topic kept by
  owner call (DECISIONS 185; `topics.tsv` row with an empty English). The fix
  would make this line link it, and it would need a `link` row.
- **Recommendation:** fix it. The topic exists to explain this very place.
  Confirm that a second linking line is wanted.

### U7. Scrap Metal

- **Record:** DialogueInfo 5355144912284716178, the TG_AldruhnDefenses quest
  name "Thieves Guild: Retrieve the Scrap Metal". It has two copies, in
  `src/Espanol - Tribunal/22_Dialogue/0069_TG_AldruhnDefenses.json` and
  `src/Espanol - Bloodmoon/24_Dialogue/0054_TG_AldruhnDefenses.json`. The Spanish says
  `Gremio de Ladrones: Recuperar la chatarra`. The Ingredient is "Chatarra
  metálica".
- **Recommendation:** `Recuperar la chatarra metálica`, so the title names
  the item the quest asks for. Keeping the short form is defensible.

### U8. Strange Seeds

- **Record:** Script `plantScript` (Bloodmoon). The Spanish says `¿Deseas
  plantar las extrañas semillas en este terreno fértil?`. The MiscItem
  `bm_seeds_unique` is "Semillas extrañas".
- **Recommendation:** `las semillas extrañas`, the item's own order. Low
  priority.

### U9. lightning shield: Activator `active_akula_lightning`

- The record name drifts: "escudo de relámpago" against the Spell
  `lightning shield` "Escudo eléctrico" and the alchemy prose "escudo
  eléctrico". It is the only "relámpago" name in the tree.
- **Recommendation:** `escudo eléctrico`, if the activator's name shows in
  game (Akulakhan's chamber).

### U10. 'Ten-Tongues' Weerhat: Npc "'Diez-Lenguas' Weerhat" (DECISIONS 155(9))

- Five journal lines drop the quotes the English keeps:
  - 1910120722584628677
  - 22527328258781776
  - 244499154941416119
  - 25459225061713729395
  - 47892571940117908
- They say `Diez-Lenguas Weerhat`.
- **Recommendation:** restore the quotes ("'Diez-Lenguas' Weerhat") to match
  the record, or decide that prose drops them. Form only.

### U11. Telvanni Council House

- **Record:** DialogueInfo 1066620337269786260 (Sadrith Mora). English: "home
  of the Telvanni Council House". The Spanish says `hogar del Consejo
  Telvanni`; the cell part is "Casa del Consejo Telvanni".
- The paraphrase avoids a second "Casa" after "sede de la Casa Telvanni".
  The line links "Casa Telvanni".
- **Recommendation:** keep it, or use "donde está la Casa del Consejo
  Telvanni". Low value.

### U12. Shrine button casing

The spell names are sentence case. The buttons capitalize every word:

- `"El Misterio de Vivec"` (shrineTemple, shrineVivecMystery)
- `"La Furia de Vivec"`
- `"La Humildad de Vivec"`
- `"La Roca de Llothis"`
- `"Restaurar Atributos"` (shrineImperial)
- `"Curar Enfermedad"`, `"Curar Plaga"` and `"Curar Veneno"` on all 16
  shrine scripts. Spell "Curar veneno"; the English buttons are "Cure
  Disease", "Cure Blight" and "Cure Poison".

**Recommendation:** sentence case, as GUIDELINES "Names" and "Text" (UI
labels) ask. Fold it into the R5 edit.

### U13. Cell casing against prose (case-only list)

Cells keep Title Case. The prose, by entry 236(3)-(4), may name a place in
natural lower case. These are the largest groups:

- "Capillas Imperiales" (26 lines say "capillas imperiales"/"Capillas
  imperiales").
- "Misión Argoniana" (25 lines say "Misión argoniana", which follows the
  demonym rule; here the cell drifts, not the prose).
- "Ocho Platos", "Club de las Naciones Élficas", "Seis Peces", "Puchero y
  Argamasa", "Mina de Huevos Inanius" (lower-cased in prose).

**Recommendation:** no prose edit. Raise the "Misión Argoniana" cell
capital with the owner as a demonym-rule question.

## OK, by reason (for the record)

- **The English is wrong and the Spanish repairs it** (DECISIONS 67(4) and
  141(7)):
  - MG_Potion 3139587441170010072 names Edwinna, not Neminda.
  - MT_WritBemis 144202246544019733 says "Morag Tong:", not "Mages Guild:".
  - HT_DrakePride 28229117762658021605 says "Casa Telvanni:".
  - B6_YnglingHort 582296111211724270 says "Casa Hlaalu".
  - The adamantium bracer line 17718692774919325 is filtered on
    `adamantiumRightBracer`, so "derecho" is right.
  - "Ralen Hlaalu" is a typo for Hlaalo (18302821131843301).
  - "Minabi" in four MG_WiseWoman journals is the Npc Minabibi Assardarainat.
    The Spanish "Minabibi" is right; the cell Minabi is another place.
- **A different referent with the same English:**
  - The Lady / The Lord: the birthsigns against Almalexia, Barenziah, the
    archcanon and Sotha Sil (23 lines).
  - Arena: the Robot Arena topic, and "Tamriel the Arena" (19).
  - Masque: the Masque of Clavicus Vile, against the Npc.
  - Keep Out! (the door against a book notice).
  - Telvanni Sorcerer (the prose means a person).
  - Shrine to Mephala ("a Morag Tong Shrine to Mephala" is a description).
  - Moonshadow (Azura's realm in three books against the Spell "Sombra
    lunar").
  - Aedra and Daedra (the beings, not the book).
- **A topic-link constraint:**
  - Heart of the Udyrfrykte, 129751035215718132. "el corazón de esa bestia,
    el Udyrfrykte" keeps the "el Udyrfrykte" link, which "del Udyrfrykte"
    would lose (the engine checks the boundary before a match).
  - The Sanguine rings and belts. The prose carries the topic ids "Saber
    Transcendente sanguíneo" etc., which are longer than the abbreviated item
    names.
- **Abbreviation rule** (31 characters, entries 156 and 157): the prose
  quotes the full form of "Brazal de vidrio izq.", "Guant. izq: oso de las
  nieves", "Anillo saber sublime sanguíneo", "Pergamino: bendición de
  Daerir", "Caída del Prínc. de las Nieves", "Estatutos: Gremio de
  Luchadores".
- **Natural word order for places** (entry 236(4)): "la mina de Caldera" (13
  lines), "el Templo de Mournhold", "la Tesorería Hlaalu", "los consejeros
  Redoran", "santuario de la Puerta Espiritual", "aposentos del maestro
  Aryon".
- **Gender or number agreement:** "ladrona" and "maga" for the Thief and Mage
  birthsigns, "kagoutis en celo".
- **Short form of an artifact name:** the Wraithguard Choices
  (10614846064858263, 1191819453148052298, 146715092567610044) say "el
  Guardamano", as the dialogue does throughout.
- **Pairing artifact:** "Royal Guard" in 241682758788163302 is a swapped
  topic pairing already noted in links.tsv (en-drop row). Side note: its
  Spanish "No está de más repetírtelo" mistranslates "It's not a mistake
  you'll get to repeat".
- **Script object ids, not text:** "King Hlaalu Helseth" in karrodMovement.
  Side note: its subtitle `"Que comience el duelo!"` lacks the opening "¡".
- **Term exception already ruled:** Book bk_bookofrestandendings ("Sunder the
  lifeweave" is the verb; sunder.weapon exception).
- **One English name, several Spanish names:** the gendered Dead X, Dreamer
  and Thirsk Worker sets; Viperbolt (spell against arrow); and the English
  copy-paste names repaired by id (Silver Flameskewer/Shardskewer, Surpassing
  Sunlight/Sureflight, Hand of Dagoth/Azura). The rest are the banner/cell
  pairs of U1-U5.

## Side findings (not name drift)

- Script `TribEnd`: the punctuation and accent errors listed under R4.
- shrineRilm `"Si"` -> `"Sí"`. karrodMovement `"Que comience el duelo!"`
  needs "¡".
- Yagrum's Wraithguard lines say "sintonía personal de magicka"
  (1178226943322409071) and "impronta personal de magicka"
  (16098297642387928469) for the same "magicka signature".
