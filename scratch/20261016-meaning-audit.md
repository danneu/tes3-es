# Meaning audit: length outliers and negation mismatches (2026-10-16)

Read-only audit. Nothing in `src/` was edited.

## Method

Units, built after `just align` from tmp/aligned.tsv, tmp/en/*.json and
src/ (helper scripts in the session scratchpad: screen.py, dedupe.py):

- Dialogue: every DialogueInfo `text` with both sides non-empty, except
  dialogue type Voice and any line with a sound file (DECISIONS 331(7)):
  6080 skipped. 25716 units.
- Books: Book `text` split on `<BR>` (and `<P>`, `<DIV>`) when both sides
  split into the same number of pieces; else on double `<BR>`; else whole
  text. 16401 units.
- Scripts: the string literals of MessageBox, Choice and Say (subtitle only)
  lines in Script `text` (825 units) and in DialogueInfo result scripts
  (2067 units), paired by position when both sides have the same number of
  strings; identical strings skipped.

Screens:

1. Length: Spanish/English character ratio, for units whose English has at
   least 40 characters (30481 units). Corpus median 1.04; p0.5 0.737, p1
   0.782, p5 0.866, p95 1.229, p99 1.347, p99.5 1.409. Flagged below p0.5
   or above p99.5. Also flagged: English with 2 or more sentences more than
   the Spanish.
2. Negation: English cue (not, n't, never, no, no one, nothing, nobody,
   none, nor, neither, without, cannot, nowhere) against Spanish (no,
   nunca, jamás, nada, nadie, ningún/o/a/os/as, ni, sin, tampoco), per
   sentence when sentence counts match, else per text.
   - English-only negation: fixed escapes removed first ("nothing but",
     "not only", "no less", "no more than", "no doubt", "can't help", "no
     matter", "not at all", "never mind").
   - Spanish-only negation: fixed phrases removed first (tag "¿no?", "no
     importa", "no pasa nada", "sin duda", "sin embargo", "ni siquiera",
     "no ... más que" and similar), and the flag dropped when the English
     carries an implicit negative cue (un- words other than under/until/
     unique/..., -less, lack, fail, refuse, deny, unless, hardly, barely,
     few, little, nevermind, stop, avoid, prevent, forbid, anymore,
     impossible, unable, nor, neither, "too X to", forget, ignore, cease,
     -free, absent, missing, "rather than", "instead of", except, only,
     but). That filter dropped 1035 sentence pairs.

Flagged units: 1578 (len 304, sent 70, neg-en 418, neg-es 848; a unit can
carry several). Deduplicated by identical (English, Spanish): 1356 distinct
pairs, read in triage order: tier 2 low ratio or sentence drop (169), tier 3
English-only negation (369), tier 4 Spanish-only negation (698), tier 5 high
ratio (119), other (1).

## Results

(filled in below)

### Coverage

All 1356 distinct flagged pairs were read (13 chunks; 12 Opus readers
following one brief, then every ERROR re-read by the orchestrator).
Every "current span" below was checked by script to occur verbatim in its
record. A second check counted each span across all of src/. Every span
occurs exactly once except the two named below: "mi amigo Berwen" is in
both of E16's records, and the E30 sermon line occurs 7 times in that one
book. No other record carries the same wrong Spanish. The English of each
item has no copy elsewhere apart from the ones listed.

Artifacts, in scratch/20261016-meaning-audit/:
- screen.py and dedupe.py, the screens;
- flags.json, all flagged units;
- chunk00.json .. chunk12.json, the deduplicated pairs as read;
- brief.md, the readers' brief;
- results00.md .. results12.md, per-chunk verdicts and minor notes;
- checkspans.py and twins.py, the span checks;
- flags-negES-suppressed.json, the 1035 sentence pairs the implicit-cue
  filter dropped from the Spanish-only negation screen. Nobody has read
  them. A second pass could start there: about 2% of the neg-es tier that
  was read held errors.

Result: 31 ERROR items, E1-E31.
- 30 came from the readers.
- I found one more while checking them: E13.
- Checking also added spans to E30, the Sermon 10 "dice dentro del adalid" lines and their companions.

4 UNCLEAR. Tier 2 (low ratio, sentence drop) gave almost nothing: the
translation is tight, and the short Spanish was idiomatic every time.
Most errors came from the negation screens, where a lost or added "no"
marks a clause the translator misread.

Records marked [hand] are in spell-nofix.txt or variety-keep.txt: a
script must not touch them; edit them by hand.

## ERROR items

Each item: record, English, current Spanish span (verbatim), proposed span.

### Inverted or wrong logic

E1. DialogueInfo:24938220543234722849 (Sadrith Mora, papers)
- EN: "...unless you are Telvanni retainer or kin, unless you have the necessary Hospitality papers..."
- Current: "o si no llevas los papeles de hospitalidad"
- Proposed: "salvo que lleves los papeles de hospitalidad"
- Why: the papers are an exception; "o si no llevas" makes them a second ban.

E2. DialogueInfo:11812191621321520980
- EN: "You can't get up there unless you can fly. Or have potions."
- Current: "No hay forma de subir si no vuelas. O si no traes pociones."
- Proposed: "No hay forma de subir a menos que vueles. O que tengas pociones."
- Why: same inversion; potions are a second way up, not a second requirement.

E3. DialogueInfo:2889021502978628258
- EN: "even my closest associates have trouble persuading me to back off a debt."
- Current: "ni mis socios más cercanos logran convencerme de perdonar una deuda."
- Proposed: "hasta a mis socios más cercanos les cuesta convencerme de perdonar una deuda."
- Why: "have trouble" (hard) became "never manage" (impossible).

E4. Book:BookSkill_Block5 [hand: variety-keep, sermon 32] (paragraph "That some are more evil...")
- EN: "That some are more evil than others in [is] not an illusion. Or rather, it is a necessary illusion."
- Current: "Que algunos son más malévolos que otros en una ilusión."
- Proposed: "Que unos sean más malévolos que otros no es una ilusión."
- Why: the English typo "in" was copied as "en" and the "not" dropped; the sentence says nothing and the next one loses its turn.

E5. Script:sothaoillever (MessageBox)
- EN: "The lever is rusted shut. You do not possess the strength to turn it."
- Current: "La palanca está tan oxidada que no se mueve. Nadie posee la fuerza suficiente como para hacerlo."
- Proposed: "La palanca está trabada por el óxido. No tienes la fuerza suficiente para moverla."
- Why: the box shows only when `player->getstrength < 100`; a strong player does turn it, so "Nadie" and "no se mueve" are false. Edit the string literal only.

E6. DialogueInfo:12336263242395314510
- EN: "...that special friend of Crassius Curio that everyone was talking about. Wonder what ever happened to him?"
- Current: "del que todo el mundo habla. ¿No te preguntas qué fue de él?"
- Proposed: "del que todo el mundo hablaba. ¿Qué habrá sido de él?"
- Why: the speaker wonders; the Spanish asks the player, with an added negation, and moves the talk to the present.

E7. DialogueInfo:2076874752574127188
- EN: "I'm quite sure that I can pay you back in just a few days time."
- Current: "Estoy casi seguro de que te las devuelvo"
- Proposed: "Estoy seguro de que te las devuelvo"
- Why: "quite sure" is fully sure; "casi" weakens the borrower's pitch.

E8. DialogueInfo:1165936382809311282 (Greeting 1, Rite of the Wolf Giver)
- EN: "She still lives, but barely."
- Current: "Aún vive, pero nada más."
- Proposed: "Aún vive, pero a duras penas."

### Omissions and additions

E9. DialogueInfo:322422437341418749 (Servicios, Suran)
- EN: no sentence about barkeepers.
- Current: "ve al Feudo Oran. La Tienda de Suran y la Casa de las delicias terrenales de Desele tienen cantineros que alquilan cuartos y venden alimentos y artículos diversos. Entre nuestros"
- Proposed: "ve al Feudo Oran. Entre nuestros"
- Why: the added sentence has no English (the record's own link note says so); its invented links were already removed, so deleting it breaks no link.

E10. DialogueInfo:349314651485622512 (Louis Beauchamp, third Choice button, "Choice ... 4")
- EN: "I found the wreckage of the airship, but there were no survivors. I have recovered the captain's journal, which explains everything. I've recovered the Amulet of Infectious Charm as well."
- Current: "He encontrado los restos de la aeronave, estrellada contra las montañas de Solstheim. He recuperado el diario del capitán, donde explica todo."
- Proposed: "He encontrado los restos de la aeronave, pero no había sobrevivientes. He recuperado el diario del capitán, donde se explica todo."
- Why: "no survivors" dropped; the crash clause was copied from the sibling buttons. The siblings (267223209468811046, 12477278821875413117) say "supervivientes" and "aeronave" where the BM_Airship journal says "dirigible": worth aligning all three.

E11. Script:karstaagdoor2script (MessageBox)
- EN: "The castle above may not be entered until permission is granted by the master of the castle."
- Current: "El acceso al castillo está restringido a menos que el señor del castillo de permiso de entrar."
- Proposed: "No se puede entrar en el castillo de arriba hasta que el señor del castillo dé permiso."
- Why: "above" dropped; typo "de" for "dé".

E12. Script:sleepers (MessageBox, dream)
- EN: "A tall figure with a golden mask led you among the dead as through a wedding celebration."
- Current: "te guiaba entre los muertos como si nada"
- Proposed: "te guiaba entre los muertos como por una fiesta de bodas"
- Why: the simile is dropped and "como si nada" says something else.

E13. DialogueInfo:704576176671290 (IL_KnightShield journal; found while checking chunk 11)
- EN: "He apparently used a secret entrance to sneak into the Shrine and steal the mail."
- Current: "se valió de una entrada secreta y de su ocultación para colarse"
- Proposed: "se valió de una entrada secreta para colarse"
- Why: "y de su ocultación" is added.

E14. DialogueInfo:1655920093103808159 (BM_Morale journal)
- EN: "he has given me some useful Cure Disease potions"
- Current: "me entregó varios frascos de poción de curar enfermedad"
- Proposed: "me entregó varias pociones de curar enfermedad que me serán muy útiles"
- Why: "useful" dropped. Low stakes; apply if the editor agrees.

### Wrong sense, referent, person or gender

E15. DialogueInfo:101959143184119976 (campamento Erabenimsun)
- EN: "Erabenimsun camp lies north as the racer flies"
- Current: "queda al norte, por donde vuela el riscazor, entre"
- Proposed: "queda al norte, a vuelo de riscazor, entre"
- Why: "as the crow flies" (in a straight line), not "where the racer flies". "a vuelo de riscazor" is already used in 2529_Ald_Daedroth.json.
- Twins (different English, same error): DialogueInfo:22287356978105102 and 12810214851387231041 (campamento Urshilaku): "al sur de Ald Redaynia por donde vuela el riscazor" -> "al sur de Ald Redaynia, a vuelo de riscazor".

E16. DialogueInfo:485623526105921775
- EN: "Remember to talk to my friend Berwen in Tel Mora. I'll send word to her..."
- Current: "mi amigo Berwen"
- Proposed: "mi amiga Berwen"
- Same slip: DialogueInfo:48797672435519363 (mis pieles de guar): "pero mi amigo Berwen en Tel Mora será muy generosa" -> "mi amiga Berwen".

E17. DialogueInfo:1842725074327928094
- EN: "The Band should never have existed at all."
- Current: "La cinta nunca debió existir."
- Proposed: "La sortija nunca debió existir."
- Same slip: DialogueInfo:18187241012398231996 (TR_MazedBand journal): "Me dijo que la cinta no debe volver a usarse nunca" -> "Me dijo que la sortija no debe volver a usarse nunca".

E18. DialogueInfo:313189015207905749 (matched by topic+filters; the match is right)
- EN: "They're a cagey bunch."
- Current: "Son muy astutos."
- Proposed: "Son muy reservados."

E19. DialogueInfo:29808239682462111553
- EN: "'To you, Lord Dagon, I bite my thumb.'"
- Current: "Por ti, Lord Dagon, me muerdo el pulgar"
- Proposed: "Ante ti, Lord Dagon, me muerdo el pulgar"
- Why: the Shakespeare insult is aimed at Dagon; "Por ti" reads "for your sake".

E20. DialogueInfo:8740270002906713552
- EN: "Damn her for even laying hands on the axe of my fathers!"
- Current: "el hacha de mis padres"
- Proposed: "el hacha de mis antepasados"

E21. DialogueInfo:374125505778031275 (se parece a Tarvus; matched by topic+filters, the match is right)
- EN: "take a copy of the script ... Review the script"
- Current: "Toma, una copia del escrito." and "Repasa el escrito durante"
- Proposed: "Toma, una copia del guion." and "Repasa el guion durante"
- Why: the play's script; the quest journal and greeting already say "guion".

E22. DialogueInfo:1126525205295920139
- EN: "Before you speak another work [word], I must give you the sad news."
- Current: "Antes de que hables de otro trabajo, debo darte malas noticias."
- Proposed: "Antes de que digas una palabra más, debo darte malas noticias."
- Why: the English typo was translated.

E23. DialogueInfo:295153071310868423
- EN: "bring this matter to the attention of the investors"
- Current: "quizá sea hora de llevar esta materia ante los inversores"
- Proposed: "quizá sea hora de llevar este asunto ante los inversores"

E24. DialogueInfo:2156214581264491630 (últimos rumores)
- EN: "Someone said they heard you spoke with Tiber Septim at Ghostgate."
- Current: "Alguien dijo que te oyó hablar con Tiber Septim en la Puerta Espiritual."
- Proposed: "Alguien dijo que había oído que hablaste con Tiber Septim en la Puerta Espiritual."
- Why: rumor, not an eyewitness who overheard.

E25. DialogueInfo:1225621782201019766 (un favor, Gaenor's Choice button)
- EN: "Sure, here you are."
- Current: "Claro, porque no."
- Proposed: "Claro, aquí tienes."
- Why: the button hands over the gold; also "porque" for "por qué".

E26. DialogueInfo:7361308292213827751 (second Choice string)
- EN: "Boast of my worthy deeds, and demand the right to speak to Sul-Matuul"
- Current: "¿No has oído hablar de mis honorables proezas? Reclamo el derecho a hablar con Sul-Matuul"
- Proposed: "Presumo de mis honorables proezas y reclamo el derecho a hablar con Sul-Matuul"
- Why: a button describing the action, like its siblings; the Spanish invents a spoken rhetorical question.

E27. DialogueInfo:26442662180976552 [hand: variety-keep]
- EN: "Thou wilt come to me there, my love, our senses tingling, through the inky ocean delight, our voices mingling."
- Current: "Vuestro marchitamiento viene a mí allí, mi amor, nuestros sentidos vibrando, a través de la fascinación del océano ennegrecido"
- Proposed: "Vendréis a mí allí, mi amor, nuestros sentidos vibrando, a través del deleite del océano de tinta"
- Why: "wilt" read as the verb "to wilt"; keeps the vos register.

E28. Book:bk_manyfacesmissinggod [hand: variety-keep]
- EN: "promising them this was how you reached the new world, by making one out of the old."
- Current: "que así se llegaba al nuevo mundo: haciendo uno con el viejo."
- Proposed: "que así se llegaba al nuevo mundo: haciendo uno a partir del viejo."
- Why: "hacer uno con" reads "become one with".

E29. Book:bookskill_enchant4 [hand: variety-keep] (Sermon 19)
- EN: "stepped into a non-spatial space filling to capacity with mortal interaction and information, a canvas-less cartography of every single mind it has ever known, an event that had developed some semblance of a divine spark."
- Current: "un lugar no espacial llenándolo totalmente con interacción e información mortales, un mapa sin lienzo de cada simple mente que había conocido, y cada acontecimiento que había desarrollado algún parecido a una chispa divina"
- Proposed: "un lugar no espacial que se llenaba hasta el tope de interacción e información mortales, una cartografía sin lienzo de todas y cada una de las mentes que había conocido, un acontecimiento que había desarrollado cierto atisbo de chispa divina"
- Why: the space fills, not Vivec ("llenándolo"); "an event" is in apposition, not a third item; "cada simple mente" reads "every simple mind".

E30. Book:BookSkill_Short Blade4 [hand: variety-keep] (Sermon 10). Several spans, the first two found while checking the readers' notes:
- EN "Vivec says unto the Hortator remember the words of Vivec." (7 times). Current "Vivec dice dentro del adalid que recuerdes" (7 times, all in this book; no other book renders "unto" this way). Proposed "Vivec dice al adalid que recuerde". "dentro" means inside. Once the Hortator is named in the third person, the verb follows him ("recuerde"); "que recuerdes" with "al adalid" would mix persons.
- EN "TO ANSWER ALL THE THINGS / ... / NOT YET QUERIED". Current "TODAVÍA NO CUESTIONADO". Proposed "AÚN NO PREGUNTADAS". "queried" means asked; it agrees with "TODAS LAS COSAS".
- EN "He will sunder the whole for the sake of a shingle." Current "y Él dividirá el todo en un guijarro." Proposed "y Él partirá el todo por un guijarro." "for the sake of" became "into".
- EN "Pitch your voices into the color of bruise." Current "Adaptar vuestras voces al color del hematoma." Proposed "Templad vuestras voces al color del hematoma." An infinitive among vosotros commands ("Cambiad", "Dividíos"); "pitch" is tuning a voice.

E31. Book:BookSkill_Blunt Weapon4 [hand: variety-keep, sermon 3] (paragraph on love). Four spans:
- EN "and looks that linger too long." Current "y parece que consume demasiado tiempo." Proposed "y miradas que se demoran demasiado." The clause is invented.
- EN "where, eventually, it can sometimes be converted to a variety of true devotions". Current "donde, al fin y al cabo, pueden a veces ser convertidas en una variedad". Proposed "donde, con el tiempo, a veces puede convertirse en una variedad". The subject is love, singular; "eventually" means "in time".
- EN "tough, insoluble, and infusible unions". Current "producen toscas, insolubles e infusibles uniones". Proposed "producen uniones duras, insolubles e infusibles".
- EN "Its role and value in society at large are controversial." Current "Su papel y valor en la sociedad es generalmente controvertido." Proposed "Su papel y su valor en la sociedad en general son controvertidos."

E30 and E31 hold several spans each. E14 is the lightest item.

## UNCLEAR items

U1. Book:bookskill_long blade3 [hand: variety-keep] (Sermon 17)
- EN: "Vivec found him in a grub field outside of the swamps of the Deshaan Plain."
- Current: "Vivec le encontró en un campo sin hierba"
- Recommendation: "Vivec lo encontró en un campo de larvas" ("grub" as larvae, not "grubbed" land; also fixes the leísmo). Check the other Lessons for "grub" first. Same book, p4: "En este momento" should probably be "En ese momento".

U2. Book:bookskill_sneak5 [hand: variety-keep] (Sermon 26)
- EN: "Litany fiends appeared and drank from the excess."
- Current: "Una letanía de demonios aparecieron y bebieron del exceso."
- Recommendation: "Aparecieron demonios de la letanía y bebieron del exceso." This also fixes the agreement "Una ... aparecieron". Another sermon has "letanías de demonios" for the same phrase. Decide both together. The same goes for "Grabbers" = "Ambiciosos" across the sermons.

U3. Book:BookSkill_Short Blade4 [hand] "INTERMITTENT HOPES ENOUGH"
- Current: "INTERMITENTE TIENE ESPERANZAS SUFICIENTES"
- The English is cryptic ("hopes" may be a verb or a noun). The current form is a strained reading.
- Recommendation: "INTERMITENTE ESPERA LO BASTANTE". This keeps the verb reading, which fits the other capital lines ("DROWNED AND SMILING"). Owner's call.

U4. DialogueInfo:1031031522181778313 (Dagoth Vemyn greeting)
- EN: "What? You want to talk? You want to surrender?..."
- Current: "¿Quieres hablar? Pues habla conmigo. ¿Quieres ofrecer la rendición?"
- Recommendation: keep. The added "Pues habla conmigo" carries a declared topic link ("habla conmigo") and does not change the meaning. Remove it only if the link can live elsewhere.

## Notes (not meaning errors; for a later pass)

- Choice buttons written in the second person ("Le cuentas...", "Pones en libertad a tu esclavo." / "No lo liberas.") where the English and siblings are first person or infinitive (GUIDELINES "UI labels are not speech"): Nibani's corprus Choice; the "en libertad" topic buttons.
- Inconsistent forms seen in passing:
  - "magos de batalla" against "magos de combate";
  - "Club de las naciones élficas" against "Club de las Naciones Élficas";
  - "Club del shalk negro" (lower case);
  - "lobos de la nieve" against the record "lobo de las nieves";
  - "Boyantes Armigers" against "Boyantes Armiger";
  - "Báculo" capitalized against "hacha de San Felms" in the relic journals;
  - "supervivientes" (peninsular) in the airship buttons.
- Lost colour, not sense:
  - "lady friend" lost its romantic hint;
  - "God-grubbers" lost its sneer;
  - "nasty" became "repugnantes";
  - "stranger" became "viajero";
  - "Stands to reason" became "Estás de acuerdo" (a spell-nofix record).
- Calques noted: "Tengo necesidad de que", "estoy preparado", "sus trabajos", "Ese era tu negocio conmigo" (the topic word "negocio" must stay).
- English bugs the Spanish rightly does not copy: doubled sentences (several), "Snow Wolf Pauldron" for both sides, "Stents" for Stentus, a reversed "if you don't like them".
- The player's own vampire journals use the masculine "bienvenido". That matches DECISIONS 243(1); listed only for the deferred split by sex.
