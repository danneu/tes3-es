# Dialogue variety pass: disputes and corrections

Workflow run over 45 chunks (665 lines): 525 accepted, 105 corrected, 38 disputed. Disputes carry the writer's version in src until decided.

## Disputes

### 1. 1650026397463117269
- writer: Carnius tenía algo para ti, una vez que el mensajero hubiera muerto. Toma, agarra esto y lárgate. Querrá saber que el muchacho no va a llegar.
- verifier: Carnius tenía algo para ti, una vez que el mensajero hubiera muerto. Toma, llévate esto y lárgate. Querrá saber que el muchacho no va a llegar.
- why: The brief's default maps "take an item" to tomar and reserves agarrar for physically grabbing, which this handing-over is not; but "Toma, toma esto" is impossible, so the writer's repetition-avoiding agarra and my llévate (take it away, fits "get movin'") are both natural and both licensed by "rewrite for the sentence; the tables do not override it". Writer's version kept in the file.

### 2. 21336241973127526375
- writer: Me dijeron que para llegar donde se encuentra el rebaño de Drulene Falen, debería tomar el camino a Gnisis, tomar el camino de la izquierda en la bifurcación tan pronto como me adentre en las colinas y después tomar el camino de la derecha en la siguiente bifurcación. Drulene está casi justo al oeste de Ald'ruhn.
- verifier: Me dijeron que para llegar donde se encuentra el rebaño de Drulene Falen, debería tomar el camino a Gnisis, desviarme por el camino de la izquierda en la bifurcación tan pronto como me adentre en las colinas y después tomar el camino de la derecha en la siguiente bifurcación. Drulene está casi justo al oeste de Ald'ruhn.
- why: coger -> tomar leaves three 'tomar el camino' in one sentence; Spanish tolerates repetition less than English, but the English repeats 'take' three times too and the other two 'tomar' are unflagged, so mirroring vs. varying is taste the brief does not settle. Writer's version kept.

### 3. 15850267563061225175
- writer: Tengo un hueso para ti. ¡Ven a agarrarlo!
- verifier: Tengo un hueso para ti. ¡Ven por él!
- why: Two natural verbs for 'come and get it': 'agarrarlo' is the brief's coger -> agarrar mapping and is idiomatic spoken Mexican; 'ven por él' is the crisper taunt but drops the verb entirely. Taste call, writer's version kept.

### 4. 303191180823546279
- writer: Tengo un hueso para ti. ¡Ven a agarrarlo!
- verifier: Tengo un hueso para ti. ¡Ven por él!
- why: Duplicate of 15850267563061225175, same judgment call; writer's version kept so the pair stays consistent.

### 5. 6509115912744716143
- writer: ... Toma, agarra esta mineral de ébano, y encuentra cuatro piezas más como ésta. ...
- verifier: ... Toma, agarra este mineral de ébano, y encuentra cuatro piezas más como ésta. ...
- why: The gender slip "esta mineral" sits inside the very clause the flagged fix rewrites, so correcting it is defensible; but the brief limits edits to the flag plus agreement the flag forces, and explicitly prescribes flagging a suspected upstream error in `note` instead. The brief does not settle which reading wins, so the writer's version and its note are kept in the file.

### 6. 317088242943423486
- writer: Pero cuando agarró su espada, ¡yo le vi!
- verifier: Pero cuando echó mano a la espada, ¡yo le vi!
- why: English is "he reached for his blade", which the upstream had already narrowed to "cogió" (grabbed). Replacing the flagged verb was licence enough to restore "echó mano a", but keeping the upstream reading with "agarró" is equally defensible and stays inside the flag; both are natural for a Mexican reader.

### 7. 131538025407411938
- writer: ¡Toma, agarra la gema!
- verifier: ¡Toma, llévate la gema!
- why: "Here, take the gem!" while handing it over: "agarra" reads as a physical grab and doubles the imperative after "Toma", "llévate" reads as the handover, but both are natural and the brief lists agarrar and llevarse as equally valid coger replacements.

### 8. 2197661891600714247
- writer: Le di al pobre hechicero una poción de levitación de manera que pudiese escapar de su alta percha. Acepté su falda como gratificación, pero me negué a tomar el sombrero.
- verifier: Le di al pobre hechicero una poción de levitación de manera que pudiese escapar de su alta percha. Acepté su falda como gratificación, pero me negué a llevarme el sombrero.
- why: coger -> tomar vs llevarme for 'refused to take the hat': the brief sanctions both and both read naturally; llevarme pairs better with the accept/refuse contrast, but tomar is not wrong, so the writer's version stands.

### 9. 331154072700815539
- writer: Le di al pobre hechicero una poción de levitación de manera que pudiese escapar de su alta percha. Acepté el sombrero como gratificación, pero me negué a tomar la falda.
- verifier: Le di al pobre hechicero una poción de levitación de manera que pudiese escapar de su alta percha. Acepté el sombrero como gratificación, pero me negué a llevarme la falda.
- why: Same call as its sibling record: tomar vs llevarme for 'refused to take the skirt' is a choice between two natural verbs; writer's version kept.

### 10. 125496956243006655
- writer: ¡Todos saludan a %PCName, líder de Thirsk! Mi señoría, puedo proporcionarle digno de su nueva posición. A condición de tener suficiente oro y los materiales apropiados, puedo fabricar conjuntos de típicas armadura de oso de las nieves y armadura de lobo de las nieves dignas de un jefe.
- verifier: ¡Todos saludan a %PCName, líder de Thirsk! Mi señoría, puedo proporcionarte digno de tu nueva posición. A condición de tener suficiente oro y los materiales apropiados, puedo fabricar conjuntos de típicas armadura de oso de las nieves y armadura de lobo de las nieves dignas de un jefe.
- why: The brief says a mistaken plural over a singular English addressee becomes tú, but the guidelines also say not to touch an existing usted; here "vuestra" sits next to an unflagged usted clitic ("proporcionarle"), so "su" (keep the formal address, change only the flag) and "tu" (project-default tú, which would force the unflagged "proporcionarle" to change too) are both defensible. Writer's "su" kept.

### 11. 201042871787889172
- writer: Está bien. Un ataque sigiloso. Desde abajo. Muy inteligente. Incluso tenemos un trato con una banda de grahl para que sean los matones. No funcionó demasiado bien. Ves, estos grahl no son de fiar. Nos traicionaron. Literalmente se los comieron. Sólo yo salí con vida. Y ahora ni siquiera puedo ir arriba.
- verifier: Bueno. Un ataque sigiloso. Desde abajo. Muy inteligente. Incluso tenemos un trato con una banda de grahl para que sean los matones. No funcionó demasiado bien. Ves, estos grahl no son de fiar. Nos traicionaron. Literalmente se los comieron. Sólo yo salí con vida. Y ahora ni siquiera puedo ir arriba.
- why: Sentence-initial 'Vale.' here is a narrative discourse marker (Krish recapping a plan), not assent; 'Bueno.' reads cleaner and avoids the momentary parse 'Está bien [el] ataque sigiloso'. But the brief lists 'está bien' and 'bueno' as equally valid renderings of interjection 'vale' and en is empty, so it is a taste call the brief does not settle. Writer's version kept in the file.

### 12. 39432728910230461
- writer: Toma ébano en bruto de las minas. No se lo cuenta a nadie. No paga impuestos por él. Roba de la mina y evita los impuestos. Así que cuando se lo vende a los contrabandistas, en efecto consigue un beneficio muy bueno. Sin costes. Todo beneficio.
- verifier: Se lleva ébano en bruto de las minas. No se lo cuenta a nadie. No paga impuestos por él. Roba de la mina y evita los impuestos. Así que cuando se lo vende a los contrabandistas, en efecto consigue un beneficio muy bueno. Sin costes. Todo beneficio.
- why: "tomar X de las minas" vs "llevarse/sacar X de las minas": ambas caben en la tabla del brief (tomar = take an item, llevarse = take away). El robo de la frase siguiente favorece "se lleva", pero "toma" no es incorrecto; es eleccion de verbo, no defecto. Se conserva la version del escritor.

### 13. 313303234871916712
- writer: ¿Estás sugiriendo que nosotros hemos hecho eso? Está bien, %PCRace, es cierto. Kashtes y yo nos hemos apoderado de las pieles, y en nuestro poder permanecerán. Prepárate para reunirte con tus dioses, pues nadie puede tomar lo que ahora es nuestro.
- verifier: ¿Estás sugiriendo que nosotros hemos hecho eso? Está bien, %PCRace, es cierto. Kashtes y yo nos hemos quedado con las pieles, y en nuestro poder permanecerán. Prepárate para reunirte con tus dioses, pues nadie puede arrebatarnos lo que ahora es nuestro.
- why: Taste: the writer follows the brief's own mapping (apoderarse de = seize goods by force, topic is an asalto), but it puts "apoderado" one clause before the unflagged "en nuestro poder", an echo the edit itself creates; "quedarse con" / "arrebatar" avoid it. Both are natural and neither is settled by the brief, so the writer's version stands in the file.

### 14. 363422560210256272
- writer: Bueno, esta vez me atrapaste. Le dejaré ir. Pero no todo ha acabado entre nosotros, %PCName. Te lo recordaré.
- verifier: Bueno, esta vez me ganaste. Le dejaré ir. Pero no todo ha acabado entre nosotros, %PCName. Te lo recordaré.
- why: 'you got me this time' from a cornered bully can read as 'you caught me out' (atrapaste, the lexicon's atrapar for coger=catch) or 'you bested me' (ganaste); both are natural neutral Spanish and the brief does not settle which reading of 'got me' applies. Writer's version kept.

### 15. 626856532363514661
- writer: Pshhh... bueno, bueno.
- verifier: Pshhh... está bien, está bien.
- why: Both "bueno" and "está bien" are brief-sanctioned replacements for "vale" as a conceding "okay, okay"; "bueno, bueno" is doubly readable in Mexico (phone greeting / "fine, fine"), but reads naturally here, so the choice is taste, not a rule the brief settles.

### 16. 2943726195119031697
- writer: La tormenta de ceniza toma por sorpresa a un montón de gente. Cuando una tormenta se desata así de violenta, encuentra refugio en cualquier lugar cercano.
- verifier: La tormenta de ceniza tomó por sorpresa a un montón de gente. Cuando una tormenta se desata así de violenta, encuentra refugio en cualquier lugar cercano.
- why: English is past ("caught"), upstream used a generic present; the flagged word is the verb so its tense is arguably in scope, but the following sentence is generic present too and the brief forbids improving unflagged prose. Writer's tense kept.

### 17. 11705292952047724908
- writer: ... Déjame hacer unas cuantas anotaciones, entonces... Bien. Ahora tengo más de lo que necesito ...
- verifier: ... Déjame hacer unas cuantas anotaciones, entonces... Listo. Ahora tengo más de lo que necesito ...
- why: "There." marks a finished action; "Listo." is the idiomatic marker, "Bien." is one of the brief's listed vale-replacements and reads fine. Taste; writer's kept.

### 18. 470688971786123660
- writer: Entonces lo tomaré de tu cadáver.
- verifier: Entonces se lo quitaré a tu cadáver.
- why: Both are natural: the writer took the brief's default coger->tomar for taking an item, which reads a bit literal next to the English 'take it from your dead body'; 'quitarle algo a tu cadáver' is the more idiomatic threat. Verb choice only, no meaning drift, so the writer's version stays in the file.

### 19. 2057026574270891277
- writer: Así que quizás ese no es el amuleto de padre.... Pero lo quiero de todas formas, y si tú no me lo das lo tendré que tomar yo.
- verifier: Así que quizás ese no es el amuleto de padre.... Pero lo quiero de todas formas, y si tú no me lo das tendré que quitártelo.
- why: "take it myself" here is taking by force from a person: the brief's default for take-an-item is tomar (writer's choice), but quitártelo/agarrarlo is what a Latin American writer would more likely use in a threat. Both natural and calque-free; the brief does not settle which wins for forcible taking, so the writer's version stands in the file.

### 20. 596317461978117401
- writer: ¿Lo recogerías por mí?
- verifier: ¿Lo sacarías por mí?
- why: el anillo está bajo el agua de la charca, así que la tabla del brief (recoger = levantar del suelo) apunta a sacar; pero "recoger" para ir a buscar algo es natural y neutro, y el brief no decide entre los dos. Se mantiene la versión del escritor.

### 21. 272228573618720353
- writer: Oí que mataste al Maestro Ladrón. Gran trabajo, %PCName. Gracias por ocuparte del Gremio de Ladrones por mí. Ahora el único que puede amenazar mi posición... eres tú. Mostraste compromiso, pero demasiada ambición. No te extrañaremos.
- verifier: Oí que mataste al Maestro Ladrón. Gran trabajo, %PCName. Gracias por ocuparte del Gremio de Ladrones por mí. Ahora el único que puede amenazar mi posición... eres tú. Mostraste compromiso, pero demasiada ambición. Nadie te extrañará.
- why: The English "You will not be missed" is agentless; "no te extrañaremos" supplies a first-person plural (defensible: the speaker heads the guild), "nadie te extrañará" keeps it impersonal. Both are natural active renderings that kill the calque; the brief does not settle which agent an impersonal passive should take. Writer's version kept.

### 22. 268212608920701313
- writer: Practica el hurto y robar bolsillos tomando cosas baratas de pequeños comerciantes. No vayas a por las cosas grandes hasta que no tengas experiencia.
- verifier: Practica el hurto y robar bolsillos llevándote cosas baratas de pequeños comerciantes. No vayas a por las cosas grandes hasta que no tengas experiencia.
- why: coger->tomar vs llevarse: the context is theft, where "llevándote" is the livelier verb, but the English itself is the euphemistic "taking", which "tomando" mirrors. The brief's table lists both and does not settle which sense wins; kept the writer's. (Separately, the unflagged peninsular "ir a por" in the second sentence is out of scope and noted in the file.)

### 23. 2375618193224823332
- writer: Mi hijo está retenido en el Feudo Venim, que es el primer feudo a tu derecha cuando entres en Skar. Bolvyn Venim retiene a mi hijo como un privilegio de justicia privada. Encuentra a mi hijo y tráemelo de vuelta. Una vez tú y Varvur salgan del Feudo Venim, estarán a salvo y nadie los seguirá.
- verifier: Mi hijo está retenido en el Feudo Venim, que es el primer feudo a tu derecha cuando entres en Skar. Bolvyn Venim retiene a mi hijo como un privilegio de justicia privada. Encuentra a mi hijo y tráemelo de vuelta. Una vez que tú y Varvur salgan del Feudo Venim, estarán a salvo y nadie los seguirá.
- why: The vosotros->ustedes conversion itself is correct (salgan / estarán / los seguirá). What is arguable is the surrounding 'una vez + subjunctive' without 'que': grammatical everywhere but distinctly peninsular in flavor, while a Mexican reader expects 'una vez que'. It predates the flagged words, so touching it may count as improving unflagged prose (pass 6); writer's version kept in the file.

### 24. 3150775931610718181
- writer: Es un adicto al skooma. Su esposa trabaja todo el tiempo en la Sala y él toma el dinero y se lo gasta todo en el skooma. Él y sus amigos se pasan todo el tiempo abajo en la Planta Subterránea consumiendo la droga. Pobre mujer.
- verifier: Es un adicto al skooma. Su esposa trabaja todo el tiempo en la Sala y él agarra el dinero y se lo gasta todo en el skooma. Él y sus amigos se pasan todo el tiempo abajo en la Planta Subterránea consumiendo la droga. Pobre mujer.
- why: 'he takes the money' here is taking his wife's earnings; 'agarra el dinero' (or 'se queda con el dinero') is what a Mexican speaker would say, but 'toma el dinero' is the brief's own default for coger=take payment and is understood everywhere. Which of two natural verbs; writer's version kept.

### 25. 2905825901273472750
- writer: ¡Gracias! Estoy seguro de que no han ido lejos... aunque estaba incapacitado, no creo que tardaran en llevársela. Probablemente se la hayan llevado a un santuario para realizar el ritual; creo que hay uno al oeste. ¡Es demasiado horrible pensarlo! ¡Por favor, date prisa!
- verifier: ¡Gracias! Estoy seguro de que no han ido lejos... aunque estaba incapacitado, no creo que tardaran en capturarla. Probablemente se la hayan llevado a un santuario para realizar el ritual; creo que hay uno al oeste. ¡Es demasiado horrible pensarlo! ¡Por favor, date prisa!
- why: 'llevársela' is a correct reading of 'took her', but it repeats llevar in the very next clause ('se la hayan llevado'); 'capturarla'/'atraparla' avoids the echo. Style call, no meaning defect; writer's version kept.

### 26. 171061544681826985
- writer: Bien. Gracias. Ésto servirá de ayuda. Puedo reponer unas cuantas pociones más. ¿Por qué no tomas éstas?
- verifier: Bien. Gracias. Ésto servirá de ayuda. Puedo reponer unas cuantas pociones más. ¿Por qué no te llevas éstas?
- why: 'Why not take these?' is an offer of items to keep. The brief's default for 'take an item' is tomar (the writer's choice), but it also lists llevarse for 'take away, help yourself', which is what a Mexican speaker would more likely say when handing potions over. Both are natural and brief-sanctioned; the writer's version is kept in the file.

### 27. 114012232858281841
- writer: Entiende la indirecta. No quiero hablar contigo.
- verifier: Capta la indirecta. No quiero hablar contigo.
- why: "Take a hint" is idiomatic; "captar la indirecta" is the closer fixed phrase in Mexico, but "entender la indirecta" is equally understood everywhere and is one of the brief's own replacements for pillar. Choice of two natural verbs, writer's version kept.

### 28. 206761854481713449
- writer: ¿Quieres ayudar? Seguro que lo haces, buen amigo. Mira, esos tipos en Caldera creen que hice algo mal, así que me están buscando. Soy demasiado listo para ellos, no obstante. Puedo esconderme realmente bien. Mi amigo puede ayudarme. ¿Quizás quieres llevarle una nota por mí? Puedo darte un regalo. ¡De veras!
- verifier: ¿Quieres ayudar? Seguro que lo haces, buen amigo. Mira, esos tipos de Caldera creen que hice algo mal, así que me están buscando. Soy demasiado listo para ellos, no obstante. Puedo esconderme realmente bien. Mi amigo puede ayudarme. ¿Quizás quieres llevarle una nota por mí? Puedo darte un regalo. ¡De veras!
- why: 'tíos' -> 'tipos' is right; the open question is 'esos tipos en Caldera' vs 'esos tipos de Caldera'. A locative 'en' modifying a noun mirrors English 'those guys in Caldera' where Spanish would normally use 'de', but the 'en' pre-dates the edit and is not forced by the flagged word, so it falls between the brief's no-calque rule and its scope rule. Writer's version kept in the file.

### 29. 6214273581581826775
- writer: ... Y para asegurarme de que no me seguiria despues para desquitarse, tome esa Partidora de Nubes de la que siempre alardea.
- verifier: ... Y para asegurarme de que no me seguiria despues para desquitarse, me lleve esa Partidora de Nubes de la que siempre alardea.
- why: tomar vs llevarse for "I took that Cloudcleaver ... as well": she carried the weapon off, so "me lleve" reads more naturally, but "tome" is the brief's default for taking an item and is not wrong. Writer's version kept.

### 30. 1730915595141957029
- writer: ... Aquí tienes los 50 draques que te prometí. Y tomaré las mercancías. ...
- verifier: ... Aquí tienes los 50 draques que te prometí. Y me llevaré la mercancía. ...
- why: 'I'll take the goods' is take-away (the collector carries them off), which the brief maps to llevarse, but tomar is the brief's own default for taking an item/payment and is not wrong here. Two natural verbs; writer's version kept.

### 31. 3236710700194205911
- writer: De acuerdo. Como dije, consigue la caja puzle dwemer de Arkngthand, y te diré lo que quieres saber.
- verifier: Bien. Como dije, consigue la caja puzle dwemer de Arkngthand, y te diré lo que quieres saber.
- why: English "Right." resumes a standing condition rather than granting assent, so "Bien." fits the discourse move better; both are on the brief's list of replacements for "vale" and neither misleads, so it is a taste call. Writer's version kept in the file.

### 32. 8425148811566024942
- writer: Esa mujer me parece familiar...
- verifier: Esa tipa me parece familiar...
- why: "gal" is informal and pairs with "that guy" in the twin line rendered "Ese tipo"; "tipa" keeps that register and parallel, "mujer" is flatter but perfectly natural and unambiguous in Mexico. The brief does not settle register matching for colloquial English nouns, so the writer's version stands.

### 33. 74927728844025130
- writer: Dovor Oren me ha pedido que encontrase a Soscean en el Guar Alado, y tome su espada y coraza. Tendré que matarle, y Oren me asegura que es lo correcto.
- verifier: Dovor Oren me ha pedido que encontrase a Soscean en el Guar Alado, y tomase su espada y coraza. Tendré que matarle, y Oren me asegura que es lo correcto.
- why: The line already mixes imperfect subjunctive ("encontrase") with present subjunctive ("coja"). Replacing the flagged "coja" with "tome" preserves the upstream form minimally; "tomase" would make the coordinated verbs agree but silently harmonizes with an unflagged verb. The brief does not settle how far a forced-agreement fix may reach, so the writer's version stays.

### 34. 27934322422936516257
- writer: ¿Gedna Relvel se ha ido? Entonces quizás otros no contraerán la enfermedad como Shunari. %PCName ha hecho algo bueno.
- verifier: ¿Gedna Relvel se ha ido? Entonces quizás otros no se enfermen como Shunari. %PCName ha hecho algo bueno.
- why: Both natural and faithful; "contraer la enfermedad" is a clinical register against this Khajiit's plain third-person speech, while "enfermarse"/"contagiarse" is colloquial. The brief does not settle register for Khajiit simple speech, so the writer's version stands in the file.

### 35. 21840139682906620446
- writer: Ey, %PCName. Te vi hablando con Felvan. Los dos parecían bastante cómodos. ¿Qué está pasando? No te has asustado, ¿verdad?
- verifier: Ey, %PCName. Te vi hablando con Felvan. Los dos se veían muy a gusto juntos. ¿Qué está pasando? No te has asustado, ¿verdad?
- why: The flag was only the verb person (parecíais -> parecían), which the writer handled correctly. The surrounding wording "parecían bastante cómodos" is a pre-existing literal rendering of "looked pretty cozy" (cozy here is chummy, not physically comfortable). Whether pre-existing lexical literalism inside a clause touched only for conjugation must be rewritten now or left to pass 6 is not settled by the brief, so the writer's version stands in the file.

### 36. 291730220420217534
- writer: Oh, lo siento... no lo sabía. Sandas hablaba siempre tan cariñosamente de su tiempo en la Legión. Estoy segura de que debes de echarlo mucho de menos, como yo.  Puesto que eran tan íntimos, ¿a lo mejor hay algún objeto en particular con el que te gustaría recordarlo? Puedo permitirme desprenderme de algo antes de la venta.
- verifier: Oh, lo siento... no lo sabía. Sandas hablaba siempre tan cariñosamente de su tiempo en la Legión. Estoy segura de que debes de echarlo mucho de menos, como yo.  Puesto que ustedes eran tan íntimos, ¿a lo mejor hay algún objeto en particular con el que te gustaría recordarlo? Puedo permitirme desprenderme de algo antes de la venta.
- why: Both are correct vosotros->ustedes conversions of "erais"; the bare 3rd-person-plural verb can momentarily read as "they were" (Sandas and someone else) rather than "you and he", and the brief does not settle whether to make the pronoun explicit. Writer's version kept in the file.

### 37. 40628024154631030
- writer: Vamos. Toma el cohesor de los dwemer y vuelve a poner en marcha la máquina. ¡Crearé tormentas de arena en Mournhold!
- verifier: Anda. Toma el cohesor de los dwemer y vuelve a poner en marcha la máquina. ¡Crearé tormentas de arena en Mournhold!
- why: en is "Go." (dismissal of the player). "Vamos" is literally inclusive but is used to urge someone else along, and the brief lists it first for venga; "Anda" is closer to a one-sided dismissal. Both are on the brief's own list, so this is taste, not a defect. Writer's version kept.

### 38. 20702175341119216542
- writer: La Oficina de los Vigías dice que atraparon al que mató a los dos Ordenanzas. No dijeron cómo. Pero oí que fue un extranjero el que atrapó al asesino. ...
- verifier: La Oficina de los Vigías dice que dieron con el que mató a los dos Ordenanzas. No dijeron cómo. Pero oí que fue un extranjero el que atrapó al asesino. ...
- why: The fix puts "atraparon" one clause before the unflagged "atrapó", an echo the en avoids ("they got the one who..." / "tracked the killer down"). "dieron con" would break it, but "atraparon" is correct and natural, and the second verb is out of scope, so this is style. Writer's version kept.

## Corrections

- 17488234182763329812: "Vale, te necesito para distraer a la guardia" left the calque of "I need you to X" standing in the edited clause; rewritten as "Bueno, necesito que te encargues de distraer a la guardia" (necesito que + subjuntivo), keeping the topic link "distraer a la guardia" verbatim -- a first attempt with "necesito que distraigas" broke that link and failed the dry run.
- 1914725554257516648: "OW! Okay, okay" is a yielding under blows; "Bueno, bueno" reads as "well, well" for a Mexican reader, so "Está bien, está bien" (also on the brief's vale list) carries the concession; rest of the line untouched.
- 2994216798252631785: 'little buddy' is a sarcastic peer address; the writer applied the chaval -> muchacho table default ('muchachito' reads as 'little boy'), which this sentence argues against. Corrected to 'En tus sueños, amiguito.'
- 1141851691554626362: Writer fixed coger -> agarrar but left the calque "lo que quiera que tengas" standing in the same edited clause; neutral/Mexican Spanish is "lo que sea que tengas". New es_new: "¿Pero que...? ¡Tienes una enfermedad, y yo no quiero agarrar lo que sea que tengas!"
- 8985144431559211178: "¿vale?" -> "¿de acuerdo?" repeated the "De acuerdo" that opens the previous sentence; used "¿sí?" instead (brief allows it).
- 906435552289930557: "no me apetece nada ir" -> "no tengo ganas de ir" dropped the intensifier "nada"; en is empty so meaning must be preserved exactly: "no tengo nada de ganas de ir".
- 52529232386222232: "Come and get it!" is not "¡Ven a atraparlo!" (that means catch the bone in the air) -- "¡Ven por él!".
- 518143721474127056: Same line: "¡Ven a atraparlo!" drifts from "Come and get it!" -> "¡Ven por él!".
- 2909160741821531903: Same line: "¡Ven a atraparlo!" drifts from "Come and get it!" -> "¡Ven por él!".
- 1719961521726118644: Same line: "¡Ven a atraparlo!" drifts from "Come and get it!" -> "¡Ven por él!".
- 203605265344318077: Same line: "¡Ven a atraparlo!" drifts from "Come and get it!" -> "¡Ven por él!".
- 22538182802102028849: Same line: "¡Ven a atraparlo!" drifts from "Come and get it!" -> "¡Ven por él!".
- 329037752319230405: Switching the vosotros forms to tú left "Tengo un regalo para usted" standing, so the line changes address mid-speech; corrected to "para ti" for one consistent tú.
- 1025816887259352400: Same mixed address as its twin: "para usted" alongside tuvieras/tu/te; corrected to "para ti".
- 5259144842186318381: The English tag is "right?", a confirmation tag (¿verdad?); "¿de acuerdo?" asks for consent and drifts from the English -- the lexicon default was applied over the sentence.
- 1806549171825510747: Writer's 'Extrañaré no verla por aquí' keeps an upstream inversion inside the flagged predicate itself: it says 'I'll miss NOT seeing her', the opposite of en 'I'm going to miss having her around'. Rewritten as 'Voy a extrañar tenerla por aquí.'
- 2182878901212026068: "mientras toma nuestro dinero ganado con el sudor de nuestra frente" es plano y deja en pie el calco posesivo del ingles en la clausula editada; se reescribe como "mientras se lleva el dinero que ganamos con el sudor de nuestra frente" (un recaudador odiado se lleva/se queda con el dinero, no lo "toma")
- 17487252923134815764: Writer dropped the pronoun entirely ("cómo viven los forasteros"), losing the second-person address of "how you foreigners live"; his rationale is wrong, since the appositive "ustedes los forasteros" (cf. "nosotros los mexicanos") is standard Spanish, so restored as "cómo viven ustedes los forasteros".
- 2363849332656219826: "no tomase su dinero" is word-for-word for "not take his money" off a murder victim; Spanish uses llevarse -> "pero no se llevase su dinero" (kept the -se subjunctive to match the unflagged "asesinase")
- 15039233462678614391: Writer swapped vosotros -> ustedes but left the English passive with agent standing ('la mina fue cerrada por ustedes, forasteros'); the flagged clause is exactly the passive the brief tells us to turn active, so rewritten as 'ustedes, los forasteros, habían cerrado la mina y ... las Legiones la vigilaban'.
- 240069588124013849: "están tomando más ébano" is a word-for-word calque of "are taking"; in a mining context Spanish says sacar/extraer, so "están sacando más ébano del que informan".
- 6773155293010824296: "¿Los atrapaste a los dos?" drifts from the English: the record only fires with Dead filters on Sevilo Othan and Daynila Valas, so "You got both of them?" means killed, not caught -> "¿Acabaste con los dos?"
- 2211038052156625862: Writer changed vosotros 'tenéis' to ustedes 'tienen', but the English addresses one person and the same sentence already uses singular 'quieres'; upstream pluralized by mistake, so the tú form 'tienes' is required.
- 2046811183206471931: Register clash: 'los mineros agarran enfermedades de plaga' is colloquial inside expository prose; changed to 'contraen', which is neutral and universally understood.
- 30075315553227320780: Same expository passage in the savant's encyclopedic version: 'agarran enfermedades de plaga' -> 'contraen enfermedades de plaga'.
- 314758905907924166: "Honor among thieves, right?" is a confirmation tag, not a request for consent; "¿de acuerdo?" reads as asking the player to agree to a deal -> "¿verdad?"
- 25211281192704618231: "Honor among thieves, right?" is a confirmation tag, not a request for consent; "¿de acuerdo?" reads as asking the player to agree to a deal -> "¿verdad?"
- 121251574853022655: "Honor among thieves, right?" is a confirmation tag, not a request for consent; "¿de acuerdo?" reads as asking the player to agree to a deal -> "¿verdad?"
- 1578412810324268594: "Honor among thieves, right?" is a confirmation tag, not a request for consent; "¿de acuerdo?" reads as asking the player to agree to a deal -> "¿verdad?"
- 32672164182856330047: "Honor among thieves, right?" is a confirmation tag, not a request for consent; "¿de acuerdo?" reads as asking the player to agree to a deal -> "¿verdad?"
- 577346852195211225: "Honor among thieves, right?" is a confirmation tag, not a request for consent; "¿de acuerdo?" reads as asking the player to agree to a deal -> "¿verdad?"
- 1189011105943620160: "asegúrate de que no te atrapan" left the flagged verb in the indicative; ensuring a future outcome takes the subjunctive -> "asegúrate de que no te atrapen" (the corpus already has that form elsewhere). Second "te atrapan" after "Si nunca" is correct and stays.
- 5155151192949414183: "los de tu especie pueden ser disciplinados" keeps the English passive standing in the very clause the flagged modal sits in; recast as impersonal "Quizás se pueda disciplinar a los de tu especie después de todo" (also fixes the quizás + indicative).
- 944330767195161189: Writer dropped the emphatic capitalized "NO" that both en ("does NOT feel like") and es carry, and "no le dan ganas de" reads as a passing impulse; restored "Addhiranirr NO tiene ganas de hablarte".
- 2862116269315918635: "Vale" opening an announcement of completion ("Okay, statue all built") became "Está bien", which reads as concession/assent rather than "done"; changed to "Bien" (also on the brief's list) so the discourse function matches the English.
- 20815453503610801: en dice "I got him out of Vivec" (lo saqué), no "lo atrapé"; el verbo marcado (pillé) era precisamente el que arrastraba el error, y el mismo Frald dice después "sacarle de la ciudad" -> "Sí, lo saqué de Vivec."
- 18328210343169811341: "¿Fuiste capaz de tomar ésto de uno de nuestros barcos?" deja el calco de "were able to" y tomar es débil para llevarse mercancía de un barco -> "¿Lograste sacar ésto de uno de nuestros barcos?"
- 2443617506215076705: "no one got past us" es "nadie pasó junto a nosotros", no "nadie la tomó delante de nosotros"; el verbo marcado (cogió) era el del error y sin el arreglo el párrafo se contradice con "la consiguió de alguna otra manera"
- 31959230201741413535: duplicado del anterior: misma corrección de "nadie la tomó delante de nosotros" -> "nadie pasó junto a nosotros"
- 21102296461689323779: English "right?" is a confirmation tag, not a request for agreement; "¿de acuerdo?" drifts in meaning -> "¿verdad?"
- 15120165112291727816: "¿por qué no tomas esta poción?" reads as drinking it; the English offers the potion, so "te llevas" (llevarse = help yourself)
- 13307218391695915682: "agarrado una buena tajada" is a word-swap into a peninsular idiom (tajada = drunkenness is Spain-only and opaque in Mexico); rewrote the clause as "seguramente agarró una buena borrachera esa noche" for "he must have tied one on"
- 23897229372508420148: "Yeah. Right." is sarcastic agreement; "Sí. Bueno." reads as hesitation, so the default from the vale table overrode the sentence -- "Sí. Claro."
- 95123413300347676: lexicon swap left the stiff impersonal future "a ninguno se le extrañará" in a rough gossip line; active "y nadie los va a extrañar" is what the register calls for
- 84372506210727392: meaning drift: "Honor among thieves, right?" is a tag question ("¿no?"), while "¿de acuerdo?" asks the listener to agree to a proposal
- 28846221251116526872: Mechanical vuestros->suyos left the address ambiguous: 'cada uno de los suyos ... en sus camas' reads as third person or usted, drifting from the English 'murder you outlanders in your beds'; made the 2pl address explicit as 'matando a cada uno de ustedes, extranjero, en sus camas' (the vocative 'extranjero' is a topic link and must stay verbatim - the first attempt with 'los extranjeros' failed the dry-run topic check).
- 14070324592755230041: "verse atrapado con la guardia baja" keeps the English get-passive shape in the edited clause; Spanish says it actively: "nadie quiere que lo agarren con la guardia baja".
- 3116115784294229235: for money a thief made off with, "tomó casi todo" is a word-for-word rendering of "took"; the natural verb is "se llevó casi todo".
- 1230026433104975479: same as 3116115784294229235: "tomó" -> "se llevó" for money taken/embezzled.
- 83172224776130996: The flagged fix put 'tomaras' next to the untouched 'hicieses' in the same coordinated clause; mixing the -ra and -se subjunctive paradigms in one sentence reads wrong and 'hicieses' is the peninsular-flavored form. Harmonized to 'que tomaras ... y que hicieras'.
- 189714244278993115: The edited clause still read 'Solo has de tomar el camino norte fuera de Suran': 'el camino norte fuera de Suran' is a word-order calque of 'the road north out of Suran' and 'has de' is peninsular. Rewrote as 'Solo tienes que tomar el camino que sale de Suran hacia el norte'.
- 16840272952122724027: Same line as 189714244278993115: calqued 'el camino norte fuera de Suran' and peninsular 'has de' left standing in the edited clause; same rewrite applied.
- 267775512220712783: vosotros "sois" -> bare "son" loses the addressee: "Dicen que son todos unos herejes" reads as third person; corrected to "Dicen que todos ustedes son unos herejes" to keep the English "you're all".
- 2987732068325268228: writer's own note claimed to avoid repeating 'Bien', but the output reads 'Bien, déjalo aquí. Bien, encontré un lugar.' back to back; second one changed to 'Bueno,' for the English 'Okay, I found a place.'
- 297982611418195727: es_new left "detrás mío" (substandard possessive) and the English noun-phrase shape in the very clause it edited; now "Toma el hacha del agua que está detrás de mí..."
- 18255178579924776: "pillaron" -> "atraparon" reads as physical capture; English "my parents caught me and a boy ... right before the ceremony" is catching in the act, so "nos sorprendieron"
- 1682848571679112884: "¿Por qué no tomas esta ropa?" is an unnatural collocation for an offered gift; "¿Por qué no te llevas esta ropa?" is the verb the brief prescribes for help-yourself/take-away
- 2117739392514831372: "como veis" -> "como ven" pluralizes an address the English aims at one person ("you see", Salyn Sarethi speaking to the player); brief says use the singular tu form: "como ves"
- 2060116972638820972: same riddle line: ustedes form for a single addressee; "como ven" -> "como ves"
- 21129323712343623609: same riddle line: ustedes form for a single addressee; "como ven" -> "como ves"
- 5177267951377612659: "vuestros" -> "sus" clashes with the "tu cobardia" in the same breath and with the English's single "your"; fixed to "tus", and the calque "asi llamados" in the edited clause becomes "supuestos"
- 2369241622602432340: "Te tomare esa calavera" is a mechanical coger->tomar swap; "tomar algo a alguien" is not idiomatic Spanish. Rewrote as "Me quedare con esa calavera" for "I'll just take that skull from you"
- 19468301572861514981: Removed the writer's added commas around the appositive: 'Ustedes los argonianos' is standard apposition (as in item 2569513770180337736 and in the whole corpus, which writes 'Vosotros los X' with no commas); the comma version reads as an aside/vocative and is an unrelated punctuation change. Note also rewritten: the singular 'Vete' is not an upstream error, the English does the same (generic plural noun phrase, then an order to the player).
- 17204238311757528214: Same: commas around 'los bosmer' removed to restore the appositive; note corrected, singular 'Vete' mirrors the English rather than being an upstream error.
- 32158230791649219284: Same: commas around 'los bretones' removed to restore the appositive; note corrected, singular 'Vete' mirrors the English rather than being an upstream error.
- 1720432554220426276: Same: commas around 'los dunmer' removed to restore the appositive; note corrected, singular 'Vete' mirrors the English rather than being an upstream error.
- 207301605207435624: Same: commas around 'los altmer' removed to restore the appositive; note corrected, singular 'Vete' mirrors the English rather than being an upstream error.
- 23294494203719355: Same: commas around 'los imperiales' removed to restore the appositive; note corrected, singular 'Vete' mirrors the English rather than being an upstream error.
- 1165793933134132209: "Ustedes criaturas son..." is the English "You creatures" with Spanish words; the Spanish appositive takes the article, as the sibling lines' "ustedes los extranjeros" shows -> "Ustedes las criaturas son siempre lo mismo."
- 3014813681561623831: same missing article in the edited clause -> "Ustedes las criaturas son siempre iguales."
- 2424694982580532389: writer singularized to "tienes", but the English addresses a group ("you people"); the brief's singular exception applies only when the English addresses one person, so the plural stays: "¿Por qué tienen que venir a molestar a los bajitos? Márchate."
- 19372143973123026: same drift as the sibling line: "you people" is plural -> "¿Por qué tienen siempre que venir a molestar a los pequeños? Márchate."
- 2410147382092537: "¿Date prisa, de acuerdo?" leaves the opening ¿ on an imperative that is not a question; the tag carries the marks -> "Date prisa, ¿de acuerdo?"
- 384018574277275746: Left peninsular 'asegúrate de que no te pillen' standing one sentence before the fixed 'te atrapan'; 'pillar' is the same lexicon entry the writer replaced in item 2802655181704113213, so the field still reads Spain-flavored. Changed to 'no te atrapen'.
- 1924621231332328703: flagged clause left the calque 'no merecen las molestias' (literal 'worth the trouble', and 'merecer la pena' is the peninsular idiom); corpus and LatAm usage is 'no valen la pena'
- 8404116322248922837: same calque 'no merecen las molestias' in the flagged clause -> 'no valen la pena'
- 108621928533116605: same calque 'no merecen las molestias' in the flagged clause -> 'no valen la pena'
- 31056147192873022010: 'incordio' is a Spain-only word left standing in the clause the writer edited; neutral 'una molestia' for 'a nuisance'
- 957482611817825802: 'Ustedes cruentos ladrones' calques the English apposition (no article) and reads 'bloody' as gory; 'siempre iguales' drifts from 'all the same' -> 'Ustedes los malditos ladrones son todos iguales'
- 6086983181276562: same calque 'no se merecen las molestias' in the flagged clause -> 'no valen la pena'
- 956743211081424770: same calque 'no se merecen las molestias' in the flagged clause -> 'no valen la pena'
- 338347072759332364: same calque 'no se merecen las molestias' in the flagged clause -> 'no valen la pena'
- 1445462603177715116: same calque 'no se merecen las molestias' in the flagged clause -> 'no valen la pena'
- 25395576813427100: same calque, plus the writer carried over the upstream's dropped negation, inverting the meaning of 'aren't worth the trouble'
- 1184122568439920164: same calque, plus the writer carried over the upstream's dropped negation, inverting the meaning of 'aren't worth the trouble'
- 33832225750411126: same calque 'no se merecen las molestias' in the flagged clause -> 'no valen la pena'
- 31936199201671728616: same calque 'no se merecen las molestias' in the flagged clause -> 'no valen la pena'
- 115559598648518771: same calque, plus the writer carried over the upstream's dropped negation, inverting the meaning of 'aren't worth the trouble'
- 59732632148368003: Writer's "su presencia" clashes with the tú address in the same sentence ("Te doy la bienvenida") and reads as usted, which the brief forbids introducing; the English greets one person, so vuestra -> tu presencia.
- 4845224261423415490: English "Whew" is a sigh after the belch, not a curse; "Maldición" drifts in meaning and register. Replaced with "Uf." (already used elsewhere in the corpus).
- 231514959214284811: Calque left standing in the edited clause: "Eventualmente se enojó" renders English "eventually" with a false friend (Spanish "eventualmente" = occasionally/possibly); rewritten as "Al final se enojó y me amenazó."
- 1758178803207826583: "he won't be missed" -> writer's "no se le extrañará" is a word-for-word swap that leaves the stiff impersonal passive standing; turned active as "nadie lo extrañará", which is what a Mexican reader would say in this sneering line
- 19612315831551812427: "me fuerzan a tomar" (un aprendiz) is a word-for-word calque of English "forced into taking"; Spanish accepts an apprentice -> "que me fuerzan a aceptar".
- 2043809244472246: Both flagged clauses kept English shape: "veréis más y más de mí" is the literal idiom "see more of me" (-> "me verán cada vez más") and "dejaré que vean mis poderes usados contra..." is a participial passive Spanish would not use (-> "dejaré que vean cómo uso mis poderes contra...").
- 3024419079315415033: The clause carrying the flagged "tío" was left as the existential calque "está éste tipo" ("there's this guy", plus the ungrammatical accent on the determiner); rewritten as "hay un tipo". The coger fixes (tomarlo, toma) were fine.
- 13918243771338930519: "pero no lo extrañarán" leaves the immediately preceding plural subject "los dioses" as the implied agent; the idiomatic active for "he will not be missed" is "pero nadie lo extrañará".
- 26868235901425923363: "me tomó tanto por sorpresa como destructivo fue para la ciudad" is a broken comparative and an English-shaped clause; rewritten as "fue tan sorpresivo para mí como destructivo para la ciudad".
- 21740212341063352: "cogió" here is "caught (you spying)" -- the quest journal in src/Espanol - Tribunal/22_Dialogue/0437_MS_Adulterer.json says "Me han descubierto mientras espiaba a Taren Andoren" -- so "¿¡Te descubrió?!?", not "atrapó" (physical capture).
- 8474320461408627467: "¡Anda ya!" is as peninsular as "¡Venga ya!" and reads as Spain slang to a Mexican reader; replaced with the neutral exasperated "¡Ay, por favor!".
- 160733912206410341: "¿Se te antoja venderlo?" is craving register, wrong for a curator's purchase offer (recovered en: "Are you willing to sell it, %PCName?"); -> "¿Te interesa venderlo?"
- 5105104126109444: same line as 160733912206410341: "se te antoja" -> "te interesa", matching en "Are you willing to sell it"
- 1408578293022615551: "te lo tomaré" is not natural Spanish (tomar with that dative reads as drinking); en is "Great, I'll take that from you" -> "Genial, me quedo con eso"
- 822725000302101565: meaning drift: en "Shame you didn't get the other one" means kill him (kill-the-trainers quest), not capture; "no atraparas" -> "no acabaras con el otro"
- 54005459191395904: same line as 822725000302101565: "no atraparas" -> "no acabaras con el otro" per en "didn't get the other one"
- 11663217201230316797: "el pequeño muchacho" is unidiomatic (prenominal pequeño + muchacho); -> "el muchachito", which carries the diminutive naturally
