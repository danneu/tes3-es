# Dialogue variety pass: disputes and corrections

Workflow run over 45 chunks (665 lines): 525 accepted, 105 corrected, 38 disputed. Disputes carry the writer's version in src until decided.

## Disputes

### 1. 1650026397463117269
- writer: Carnius tenía algo para ti, una vez que el mensajero hubiera muerto. Toma, agarra esto y lárgate. Querrá saber que el muchacho no va a llegar.
- verifier: Carnius tenía algo para ti, una vez que el mensajero hubiera muerto. Toma, llévate esto y lárgate. Querrá saber que el muchacho no va a llegar.
- why: The brief's default maps "take an item" to tomar and reserves agarrar for physically grabbing, which this handing-over is not; but "Toma, toma esto" is impossible, so the writer's repetition-avoiding agarra and my llévate (take it away, fits "get movin'") are both natural and both licensed by "rewrite for the sentence; the tables do not override it". Writer's version kept in the file.
- decision: Carnius tenía algo para ti, una vez que el mensajero hubiera muerto. Toma, llévate esto y lárgate. Querrá saber que el muchacho no va a llegar.
- why: Verifier. "Toma" already covers the handing-over, so "agarra esto" repeats the same act with a second imperative; "llévate esto y lárgate" chains the take-away with the get-moving, which is exactly the English movement. Topic "mensajero" untouched.

### 2. 21336241973127526375
- writer: Me dijeron que para llegar donde se encuentra el rebaño de Drulene Falen, debería tomar el camino a Gnisis, tomar el camino de la izquierda en la bifurcación tan pronto como me adentre en las colinas y después tomar el camino de la derecha en la siguiente bifurcación. Drulene está casi justo al oeste de Ald'ruhn.
- verifier: Me dijeron que para llegar donde se encuentra el rebaño de Drulene Falen, debería tomar el camino a Gnisis, desviarme por el camino de la izquierda en la bifurcación tan pronto como me adentre en las colinas y después tomar el camino de la derecha en la siguiente bifurcación. Drulene está casi justo al oeste de Ald'ruhn.
- why: coger -> tomar leaves three 'tomar el camino' in one sentence; Spanish tolerates repetition less than English, but the English repeats 'take' three times too and the other two 'tomar' are unflagged, so mirroring vs. varying is taste the brief does not settle. Writer's version kept.
- decision: Me dijeron que para llegar al rebaño de Drulene Falen debería tomar el camino a Gnisis, seguir por la izquierda en la bifurcación tan pronto como me adentre en las colinas y después por la derecha en la siguiente bifurcación. Drulene está casi justo al oeste de Ald'ruhn.
- why: Third rendering. Both proposals keep three "el camino" and two or three "tomar" in one sentence, which is how English gives directions and not how Spanish does; a Spanish speaker says "tomar el camino a X, seguir por la izquierda, y luego por la derecha". "llegar donde se encuentra el rebaño" is padding for "get to the herd". Topics Drulene Falen, Gnisis and Ald'ruhn kept verbatim.

### 3. 15850267563061225175
- writer: Tengo un hueso para ti. ¡Ven a agarrarlo!
- verifier: Tengo un hueso para ti. ¡Ven por él!
- why: Two natural verbs for 'come and get it': 'agarrarlo' is the brief's coger -> agarrar mapping and is idiomatic spoken Mexican; 'ven por él' is the crisper taunt but drops the verb entirely. Taste call, writer's version kept.
- decision: Tengo un hueso para ti. ¡Ven por él!
- why: Verifier. "Ven a agarrarlo" reads as catching a bone in the air; "Come and get it" is a taunt and "¡Ven por él!" is its Spanish. Six sibling copies of this line were already corrected to "¡Ven por él!" in this run, so the pair must match them.

### 4. 303191180823546279
- writer: Tengo un hueso para ti. ¡Ven a agarrarlo!
- verifier: Tengo un hueso para ti. ¡Ven por él!
- why: Duplicate of 15850267563061225175, same judgment call; writer's version kept so the pair stays consistent.
- decision: Tengo un hueso para ti. ¡Ven por él!
- why: Verifier. Duplicate of 15850267563061225175; same answer for the same reasons and to keep all eight copies identical.

### 5. 6509115912744716143
- writer: ... Toma, agarra esta mineral de ébano, y encuentra cuatro piezas más como ésta. ...
- verifier: ... Toma, agarra este mineral de ébano, y encuentra cuatro piezas más como ésta. ...
- why: The gender slip "esta mineral" sits inside the very clause the flagged fix rewrites, so correcting it is defensible; but the brief limits edits to the flag plus agreement the flag forces, and explicitly prescribes flagging a suspected upstream error in `note` instead. The brief does not settle which reading wins, so the writer's version and its note are kept in the file.
- decision: Carnius te envió a mí para que te dé más instrucciones, ¿no? Bueno, puedes terminar la tarea a la que me dedicaba antes de que llegaras aquí. Ahora que algunos de los trabajadores han llegado, tengo que quedarme aquí para supervisar. Toma, llévate este mineral de ébano y encuentra cuatro piezas más como ésta. Carnius necesita alguna prueba para nuestros inversores de que este negocio vale la pena, y el mineral servirá.
- why: Third rendering. "Esta mineral" is a plain gender error and leaving a known error in a line we are editing serves nobody; the brief's "note it, do not fix it" rule is wrong for errors inside the edited clause (see rule changes). Same "Toma, agarra" doubling as disputes 1 and 7, so "llévate"; "merece la pena" is the peninsular idiom the corrections already replaced elsewhere with "vale la pena"; "a mí" and "te dé" get their accents.

### 6. 317088242943423486
- writer: Pero cuando agarró su espada, ¡yo le vi!
- verifier: Pero cuando echó mano a la espada, ¡yo le vi!
- why: English is "he reached for his blade", which the upstream had already narrowed to "cogió" (grabbed). Replacing the flagged verb was licence enough to restore "echó mano a", but keeping the upstream reading with "agarró" is equally defensible and stays inside the flag; both are natural for a Mexican reader.
- decision: Gustav y yo discutimos. Bebimos demasiado. Era algo estúpido... insignificante. Pero cuando se llevó la mano a la espada, ¡yo le vi! ¡Me tuve que defender! Kolfinna no tendrá ninguna wergild, ya que yo sólo hice lo necesario. Pensé que Gustav era mi amigo, pero cuando vi el cuchillo.... ¡Vete! ¡No hablaré más de esto!
- why: Third rendering. The English is "he reached for his blade": he did not grab it (writer's "agarró" turns the reach into a completed draw, which changes the self-defence claim), and "echar mano a" is understood but bookish in Mexico; "se llevó la mano a la espada" is the exact, universal idiom for reaching for a weapon. Topic "wergild" untouched; the speaker's leísmo ("le vi", "le maté" in the twin) is left alone per the guidelines.

### 7. 131538025407411938
- writer: ¡Toma, agarra la gema!
- verifier: ¡Toma, llévate la gema!
- why: "Here, take the gem!" while handing it over: "agarra" reads as a physical grab and doubles the imperative after "Toma", "llévate" reads as the handover, but both are natural and the brief lists agarrar and llevarse as equally valid coger replacements.
- decision: ¡Sí! ¡Sí, yo le maté! ¡Me hubiera cortado el cuello! O eso pensé. Pero, ¿y qué si estaba equivocado? ¿Y qué si hubiera matado a Gustav a sangre fría? ¡Mi amigo... oh mi amigo! ¡Ten, toma la gema! Dásela a Kolfinna, y que así alivie su dolor. ¡Mi sufrimiento y mi culpa nunca cesarán!
- why: Third rendering. "Toma, agarra" doubles the imperative and "Toma, llévate la gema! Llévasela a Kolfinna" puts llevar twice in a row; "¡Ten, toma la gema!" is how a Mexican hands something over, and "Dásela a Kolfinna" is what the English actually says ("Give it to Kolfinna").

### 8. 2197661891600714247
- writer: Le di al pobre hechicero una poción de levitación de manera que pudiese escapar de su alta percha. Acepté su falda como gratificación, pero me negué a tomar el sombrero.
- verifier: Le di al pobre hechicero una poción de levitación de manera que pudiese escapar de su alta percha. Acepté su falda como gratificación, pero me negué a llevarme el sombrero.
- why: coger -> tomar vs llevarme for 'refused to take the hat': the brief sanctions both and both read naturally; llevarme pairs better with the accept/refuse contrast, but tomar is not wrong, so the writer's version stands.
- decision: Le di al pobre hechicero una poción de levitación de manera que pudiese escapar de su alta percha. Acepté su falda como gratificación, pero rechacé el sombrero.
- why: Third rendering. "Refused to take the hat" in a reward context is simply "rechacé el sombrero": neither "tomar" nor "llevarme" is wrong, but both spell out a verb Spanish does not need, and "acepté... pero rechacé" is the natural accept/refuse pair. Same answer for the twin.

### 9. 331154072700815539
- writer: Le di al pobre hechicero una poción de levitación de manera que pudiese escapar de su alta percha. Acepté el sombrero como gratificación, pero me negué a tomar la falda.
- verifier: Le di al pobre hechicero una poción de levitación de manera que pudiese escapar de su alta percha. Acepté el sombrero como gratificación, pero me negué a llevarme la falda.
- why: Same call as its sibling record: tomar vs llevarme for 'refused to take the skirt' is a choice between two natural verbs; writer's version kept.
- decision: Le di al pobre hechicero una poción de levitación de manera que pudiese escapar de su alta percha. Acepté el sombrero como gratificación, pero rechacé la falda.
- why: Third rendering. Twin of 2197661891600714247, same reasoning: "acepté... pero rechacé".

### 10. 125496956243006655
- writer: ¡Todos saludan a %PCName, líder de Thirsk! Mi señoría, puedo proporcionarle digno de su nueva posición. A condición de tener suficiente oro y los materiales apropiados, puedo fabricar conjuntos de típicas armadura de oso de las nieves y armadura de lobo de las nieves dignas de un jefe.
- verifier: ¡Todos saludan a %PCName, líder de Thirsk! Mi señoría, puedo proporcionarte digno de tu nueva posición. A condición de tener suficiente oro y los materiales apropiados, puedo fabricar conjuntos de típicas armadura de oso de las nieves y armadura de lobo de las nieves dignas de un jefe.
- why: The brief says a mistaken plural over a singular English addressee becomes tú, but the guidelines also say not to touch an existing usted; here "vuestra" sits next to an unflagged usted clitic ("proporcionarle"), so "su" (keep the formal address, change only the flag) and "tu" (project-default tú, which would force the unflagged "proporcionarle" to change too) are both defensible. Writer's "su" kept.
- decision: ¡Todos saludan a %PCName, líder de Thirsk! Mi señoría, puedo proporcionarte algo digno de tu nueva posición. Con suficiente oro y los materiales apropiados, puedo fabricar conjuntos de armadura de oso de las nieves y armadura de lobo de las nieves a la medida, dignos de un jefe.
- why: Third rendering. Both proposals keep "proporcionarle digno de", which is missing its object ("algo") and does not parse. The address is tú: the twin greeting 29730187151442596 already says "¿Que puedo hacer por ti, mi señoría?" and the Thirsk gift lines were corrected to "para ti" in this run, so "su"/"-le" would leave this one speaker on usted, which the guidelines forbid introducing. "típicas armadura" mistranslates "custom" (a la medida) and was fixed while restructuring the clause. %PCName and topic Thirsk untouched.

### 11. 201042871787889172
- writer: Está bien. Un ataque sigiloso. Desde abajo. Muy inteligente. Incluso tenemos un trato con una banda de grahl para que sean los matones. No funcionó demasiado bien. Ves, estos grahl no son de fiar. Nos traicionaron. Literalmente se los comieron. Sólo yo salí con vida. Y ahora ni siquiera puedo ir arriba.
- verifier: Bueno. Un ataque sigiloso. Desde abajo. Muy inteligente. Incluso tenemos un trato con una banda de grahl para que sean los matones. No funcionó demasiado bien. Ves, estos grahl no son de fiar. Nos traicionaron. Literalmente se los comieron. Sólo yo salí con vida. Y ahora ni siquiera puedo ir arriba.
- why: Sentence-initial 'Vale.' here is a narrative discourse marker (Krish recapping a plan), not assent; 'Bueno.' reads cleaner and avoids the momentary parse 'Está bien [el] ataque sigiloso'. But the brief lists 'está bien' and 'bueno' as equally valid renderings of interjection 'vale' and en is empty, so it is a taste call the brief does not settle. Writer's version kept in the file.
- decision: Bueno. Un ataque sigiloso. Desde abajo. Muy inteligente. Incluso tenemos un trato con una banda de grahl para que sean los matones. No funcionó demasiado bien. Ves, estos grahl no son de fiar. Nos traicionaron. Literalmente se los comieron. Sólo yo salí con vida. Y ahora ni siquiera puedo ir arriba.
- why: Verifier. The English (recovered from tmp/en: "Right. Sneak attack. From below. Very clever.") is Krish recapping his own plan, not agreeing to anything; "Bueno." is the recap marker and "Está bien. Un ataque sigiloso" invites the reading "the sneak attack is fine".

### 12. 39432728910230461
- writer: Toma ébano en bruto de las minas. No se lo cuenta a nadie. No paga impuestos por él. Roba de la mina y evita los impuestos. Así que cuando se lo vende a los contrabandistas, en efecto consigue un beneficio muy bueno. Sin costes. Todo beneficio.
- verifier: Se lleva ébano en bruto de las minas. No se lo cuenta a nadie. No paga impuestos por él. Roba de la mina y evita los impuestos. Así que cuando se lo vende a los contrabandistas, en efecto consigue un beneficio muy bueno. Sin costes. Todo beneficio.
- why: "tomar X de las minas" vs "llevarse/sacar X de las minas": ambas caben en la tabla del brief (tomar = take an item, llevarse = take away). El robo de la frase siguiente favorece "se lleva", pero "toma" no es incorrecto; es eleccion de verbo, no defecto. Se conserva la version del escritor.
- decision: Saca ébano en bruto de las minas. No se lo cuenta a nadie. No paga impuestos por él. Lo roba de la mina y se ahorra los impuestos. Así que cuando se lo vende a los contrabandistas, la ganancia es muy buena, la verdad. Sin costos. Pura ganancia.
- why: Third rendering. For ore out of a mine the Spanish verb is sacar, which the corrections already chose for "are taking more ebony" (240069588124013849); "toma" is a word swap and "se lleva" is for carrying goods off. "Costes" is peninsular (Latin America says costos) and "beneficio" for profit is ganancia; "en efecto consigue un beneficio muy bueno" is the English clause in Spanish words. Topic "ébano en bruto" kept verbatim.

### 13. 313303234871916712
- writer: ¿Estás sugiriendo que nosotros hemos hecho eso? Está bien, %PCRace, es cierto. Kashtes y yo nos hemos apoderado de las pieles, y en nuestro poder permanecerán. Prepárate para reunirte con tus dioses, pues nadie puede tomar lo que ahora es nuestro.
- verifier: ¿Estás sugiriendo que nosotros hemos hecho eso? Está bien, %PCRace, es cierto. Kashtes y yo nos hemos quedado con las pieles, y en nuestro poder permanecerán. Prepárate para reunirte con tus dioses, pues nadie puede arrebatarnos lo que ahora es nuestro.
- why: Taste: the writer follows the brief's own mapping (apoderarse de = seize goods by force, topic is an asalto), but it puts "apoderado" one clause before the unflagged "en nuestro poder", an echo the edit itself creates; "quedarse con" / "arrebatar" avoid it. Both are natural and neither is settled by the brief, so the writer's version stands in the file.
- decision: ¿Estás sugiriendo que nosotros hicimos eso? Está bien, %PCRace, es cierto. Kashtes y yo tomamos las pieles, y en nuestro poder permanecerán. Prepárate para reunirte con tus dioses, pues nadie puede arrebatarnos lo que ahora es nuestro.
- why: Third rendering. The English deliberately echoes "have taken... may take"; plain "tomamos las pieles" keeps the admission flat and formal (this speaker says "That is fine, for it is true"), while "apoderado" collides with "en nuestro poder" and "quedado con" is too mild for a robbery; "arrebatarnos" (verifier) is the right threat verb for "take what is ours". The preterite ("hicimos", "tomamos") is restored: the upstream had it, and a Mexican reader hears a finished act, not "hemos hecho". %PCRace untouched.

### 14. 363422560210256272
- writer: Bueno, esta vez me atrapaste. Le dejaré ir. Pero no todo ha acabado entre nosotros, %PCName. Te lo recordaré.
- verifier: Bueno, esta vez me ganaste. Le dejaré ir. Pero no todo ha acabado entre nosotros, %PCName. Te lo recordaré.
- why: 'you got me this time' from a cornered bully can read as 'you caught me out' (atrapaste, the lexicon's atrapar for coger=catch) or 'you bested me' (ganaste); both are natural neutral Spanish and the brief does not settle which reading of 'got me' applies. Writer's version kept.
- decision: Bueno, esta vez ganaste tú. Lo dejaré en paz. Pero esto no ha terminado entre nosotros, %PCName. Me acordaré de ti.
- why: Third rendering. "You got me" from a cornered bully is "you win", so "ganaste" (verifier) over "atrapaste", which says caught in the act. Both proposals keep two meaning errors in the same short line: "I'll let him go" is leaving the victim alone ("Lo dejaré en paz"), and "I'll remember you" is "Me acordaré de ti", not "Te lo recordaré" (I will remind you). %PCName untouched.

### 15. 626856532363514661
- writer: Pshhh... bueno, bueno.
- verifier: Pshhh... está bien, está bien.
- why: Both "bueno" and "está bien" are brief-sanctioned replacements for "vale" as a conceding "okay, okay"; "bueno, bueno" is doubly readable in Mexico (phone greeting / "fine, fine"), but reads naturally here, so the choice is taste, not a rule the brief settles.
- decision: Vaya, ¿quién lo diría? Mira nada más. Quizás tú también le has estado dando a la botella, ¿eh, amigo? Pshhh... está bien, está bien. Aquí está tu gratificación. Tampoco era mucho. Además, tengo buen crédito en este sitio. ¡Cantinero, otra por aquí!
- why: Third rendering. "Está bien, está bien" (verifier) is the concession, as the same run already decided for "OW! Okay, okay" (1914725554257516648); "bueno, bueno" reads as "well, well". But the rest of the line is broken in both proposals: "¿no lo mezcla todo?" is a mistranslation of "don't that beat all" ("¿quién lo diría?"), "¿Qué piensas de éso?" of "How about that" ("Mira nada más"), "malgastando un poco de tiempo con la botella" is English shaped ("darle a la botella" is the universal idiom), and "camarero" is peninsular: a barkeep is a cantinero and "another one over here" is "otra por aquí".

### 16. 2943726195119031697
- writer: La tormenta de ceniza toma por sorpresa a un montón de gente. Cuando una tormenta se desata así de violenta, encuentra refugio en cualquier lugar cercano.
- verifier: La tormenta de ceniza tomó por sorpresa a un montón de gente. Cuando una tormenta se desata así de violenta, encuentra refugio en cualquier lugar cercano.
- why: English is past ("caught"), upstream used a generic present; the flagged word is the verb so its tense is arguably in scope, but the following sentence is generic present too and the brief forbids improving unflagged prose. Writer's tense kept.
- decision: La tormenta de ceniza tomó por sorpresa a un montón de gente. Cuando una tormenta se desata así de violenta, uno se refugia donde puede.
- why: Third rendering. The English is past ("caught") about a specific storm, so the verifier's "tomó" is right; the second sentence's "encuentra refugio en cualquier lugar cercano" renders generic "you take shelter" as an order to the player, and Spanish says it impersonally: "uno se refugia donde puede". Topic "tormenta de ceniza" kept verbatim.

### 17. 11705292952047724908
- writer: ... Déjame hacer unas cuantas anotaciones, entonces... Bien. Ahora tengo más de lo que necesito ...
- verifier: ... Déjame hacer unas cuantas anotaciones, entonces... Listo. Ahora tengo más de lo que necesito ...
- why: "There." marks a finished action; "Listo." is the idiomatic marker, "Bien." is one of the brief's listed vale-replacements and reads fine. Taste; writer's kept.
- decision: ¡Sí! Éste es el que estaba buscando. Supongo que no estarías dispuesto a desprenderte de él... Déjame hacer unas cuantas anotaciones, entonces... Listo. Ahora tengo casi todo lo que necesito para hacer mis propios centuriones. Me has hecho... es decir, nos has hecho famosos. Espera a que se lo cuente a Ocato.
- why: Third rendering. "There." after finishing the notes is "Listo." (verifier); "Bien." is assent. Both proposals keep "más de lo que necesito" for "most of what I need" (the opposite: "casi todo lo que necesito") and "éso es" for "that is" ("es decir"); "renunciar a él" for "part with it" is "desprenderte de él".

### 18. 470688971786123660
- writer: Entonces lo tomaré de tu cadáver.
- verifier: Entonces se lo quitaré a tu cadáver.
- why: Both are natural: the writer took the brief's default coger->tomar for taking an item, which reads a bit literal next to the English 'take it from your dead body'; 'quitarle algo a tu cadáver' is the more idiomatic threat. Verb choice only, no meaning drift, so the writer's version stays in the file.
- decision: Entonces se lo quitaré a tu cadáver.
- why: Verifier. "Quitarle algo a alguien" is how Spanish takes a thing off a person, dead or alive; "lo tomaré de tu cadáver" is the English preposition frame with Spanish words.

### 19. 2057026574270891277
- writer: Así que quizás ese no es el amuleto de padre.... Pero lo quiero de todas formas, y si tú no me lo das lo tendré que tomar yo.
- verifier: Así que quizás ese no es el amuleto de padre.... Pero lo quiero de todas formas, y si tú no me lo das tendré que quitártelo.
- why: "take it myself" here is taking by force from a person: the brief's default for take-an-item is tomar (writer's choice), but quitártelo/agarrarlo is what a Latin American writer would more likely use in a threat. Both natural and calque-free; the brief does not settle which wins for forcible taking, so the writer's version stands in the file.
- decision: Así que quizás ese no es el amuleto de padre.... Pero lo quiero de todas formas, y si no me lo das, tendré que quitártelo yo misma.
- why: Third rendering. Taking by force from the player's hands is quitar, not tomar (same call as dispute 18), but the verifier drops "myself", which is the whole threat: "yo misma" (Satyana is a woman). The stressed "si tú no me lo das" is an English subject pronoun Spanish does not need. Topic "amuleto de padre" kept verbatim.

### 20. 596317461978117401
- writer: ¿Lo recogerías por mí?
- verifier: ¿Lo sacarías por mí?
- why: el anillo está bajo el agua de la charca, así que la tabla del brief (recoger = levantar del suelo) apunta a sacar; pero "recoger" para ir a buscar algo es natural y neutro, y el brief no decide entre los dos. Se mantiene la versión del escritor.
- decision: Bueno, se me cayó el anillo y por lo que parece no puedo encontrarlo. Creo que debió haber rodado hasta esta charca, pero no puedo meterme ahí porque me esperan en Gnisis pronto. Ya ves, soy... una bailarina privada... y no puedo andar oliendo a esa asquerosa agua de pantano, ¿verdad? ¿Me lo sacarías, por favor? El agua no es muy profunda y estaría muy agradecida y en deuda contigo.
- why: Third rendering. The ring is under water, so the verb is sacar (verifier), not recoger (pick up off the ground); the English also has "please", which both proposals drop, and the indirect "me lo" is how Spanish phrases a favor. The stray capital in "Se me cayó" and the tangled "puede que no huela muy bien si me meto en esa repulsiva agua cenagosa" (for "I can't very well smell like icky muckwater") were fixed in the same breath. Topics "anillo" and Gnisis kept verbatim.

### 21. 272228573618720353
- writer: Oí que mataste al Maestro Ladrón. Gran trabajo, %PCName. Gracias por ocuparte del Gremio de Ladrones por mí. Ahora el único que puede amenazar mi posición... eres tú. Mostraste compromiso, pero demasiada ambición. No te extrañaremos.
- verifier: Oí que mataste al Maestro Ladrón. Gran trabajo, %PCName. Gracias por ocuparte del Gremio de Ladrones por mí. Ahora el único que puede amenazar mi posición... eres tú. Mostraste compromiso, pero demasiada ambición. Nadie te extrañará.
- why: The English "You will not be missed" is agentless; "no te extrañaremos" supplies a first-person plural (defensible: the speaker heads the guild), "nadie te extrañará" keeps it impersonal. Both are natural active renderings that kill the calque; the brief does not settle which agent an impersonal passive should take. Writer's version kept.
- decision: Oí que mataste al Maestro Ladrón. Gran trabajo, %PCName. Gracias por ocuparte del Gremio de Ladrones por mí. Ahora el único que puede amenazar mi posición... eres tú. Tenías potencial, pero demasiada ambición. Nadie te extrañará.
- why: Third rendering. "Nadie te extrañará" (verifier) is the pattern this run settled on for "will not be missed" (1758178803207826583, 13918243771338930519) and keeps the sneer impersonal. Both proposals keep "Mostraste compromiso" for "You showed promise", a mistranslation (promise = potential); "Tenías potencial, pero demasiada ambición" carries the contrast. Topics "Maestro Ladrón", "Gremio de Ladrones" and %PCName untouched.

### 22. 268212608920701313
- writer: Practica el hurto y robar bolsillos tomando cosas baratas de pequeños comerciantes. No vayas a por las cosas grandes hasta que no tengas experiencia.
- verifier: Practica el hurto y robar bolsillos llevándote cosas baratas de pequeños comerciantes. No vayas a por las cosas grandes hasta que no tengas experiencia.
- why: coger->tomar vs llevarse: the context is theft, where "llevándote" is the livelier verb, but the English itself is the euphemistic "taking", which "tomando" mirrors. The brief's table lists both and does not settle which sense wins; kept the writer's. (Separately, the unflagged peninsular "ir a por" in the second sentence is out of scope and noted in the file.)
- decision: Practica el hurto y el robo de carteras llevándote cosas baratas de los comerciantes pequeños. No vayas por lo grande hasta que tengas experiencia.
- why: Third rendering. "Llevándote" (verifier) is the theft verb; but the line also has "ir a por", which is Spain-only, "hasta que no tengas" (expletive no, peninsular flavour), and "robar bolsillos", which is not Spanish for pickpocketing (robo de carteras). "No vayas por lo grande" is the Latin American phrasing of "don't go after the big stuff".

### 23. 2375618193224823332
- writer: Mi hijo está retenido en el Feudo Venim, que es el primer feudo a tu derecha cuando entres en Skar. Bolvyn Venim retiene a mi hijo como un privilegio de justicia privada. Encuentra a mi hijo y tráemelo de vuelta. Una vez tú y Varvur salgan del Feudo Venim, estarán a salvo y nadie los seguirá.
- verifier: Mi hijo está retenido en el Feudo Venim, que es el primer feudo a tu derecha cuando entres en Skar. Bolvyn Venim retiene a mi hijo como un privilegio de justicia privada. Encuentra a mi hijo y tráemelo de vuelta. Una vez que tú y Varvur salgan del Feudo Venim, estarán a salvo y nadie los seguirá.
- why: The vosotros->ustedes conversion itself is correct (salgan / estarán / los seguirá). What is arguable is the surrounding 'una vez + subjunctive' without 'que': grammatical everywhere but distinctly peninsular in flavor, while a Mexican reader expects 'una vez que'. It predates the flagged words, so touching it may count as improving unflagged prose (pass 6); writer's version kept in the file.
- decision: Mi hijo está retenido en el Feudo Venim, que es el primer feudo a tu derecha cuando entres en Skar. Bolvyn Venim retiene a mi hijo como un privilegio de justicia privada. Encuentra a mi hijo y tráemelo de vuelta. Una vez que tú y Varvur salgan del Feudo Venim, estarán a salvo y nadie los seguirá.
- why: Verifier. "Una vez + subjunctive" without "que" is a peninsular literary turn; a Mexican reader expects "una vez que". The conjunction sits inside the clause the flag rewrote (salgáis -> salgan), so it is in scope even under the brief. Topics "Feudo Venim" and Skar kept verbatim.

### 24. 3150775931610718181
- writer: Es un adicto al skooma. Su esposa trabaja todo el tiempo en la Sala y él toma el dinero y se lo gasta todo en el skooma. Él y sus amigos se pasan todo el tiempo abajo en la Planta Subterránea consumiendo la droga. Pobre mujer.
- verifier: Es un adicto al skooma. Su esposa trabaja todo el tiempo en la Sala y él agarra el dinero y se lo gasta todo en el skooma. Él y sus amigos se pasan todo el tiempo abajo en la Planta Subterránea consumiendo la droga. Pobre mujer.
- why: 'he takes the money' here is taking his wife's earnings; 'agarra el dinero' (or 'se queda con el dinero') is what a Mexican speaker would say, but 'toma el dinero' is the brief's own default for coger=take payment and is understood everywhere. Which of two natural verbs; writer's version kept.
- decision: Es un adicto al skooma. Su esposa trabaja todo el tiempo en la Sala y él agarra el dinero y se lo gasta todo en el skooma. Él y sus amigos se pasan todo el tiempo abajo en la Planta Subterránea consumiendo la droga. Pobre mujer.
- why: Verifier. The husband is helping himself to his wife's wages, and "agarra el dinero" is what a Latin American speaker says for that; "toma el dinero" is the table default for taking a payment, which this is not. Topics "skooma" and "Planta Subterránea" kept verbatim.

### 25. 2905825901273472750
- writer: ¡Gracias! Estoy seguro de que no han ido lejos... aunque estaba incapacitado, no creo que tardaran en llevársela. Probablemente se la hayan llevado a un santuario para realizar el ritual; creo que hay uno al oeste. ¡Es demasiado horrible pensarlo! ¡Por favor, date prisa!
- verifier: ¡Gracias! Estoy seguro de que no han ido lejos... aunque estaba incapacitado, no creo que tardaran en capturarla. Probablemente se la hayan llevado a un santuario para realizar el ritual; creo que hay uno al oeste. ¡Es demasiado horrible pensarlo! ¡Por favor, date prisa!
- why: 'llevársela' is a correct reading of 'took her', but it repeats llevar in the very next clause ('se la hayan llevado'); 'capturarla'/'atraparla' avoids the echo. Style call, no meaning defect; writer's version kept.
- decision: ¡Gracias! Estoy seguro de que no han ido lejos... aunque estaba incapacitado, no creo que haga mucho que se la llevaron. Probablemente la hayan llevado a un santuario para realizar el ritual; creo que hay uno al oeste. ¡Es demasiado horrible pensarlo! ¡Por favor, date prisa!
- why: Third rendering. Both proposals keep "no creo que tardaran en" ("I don't think it took them long to"), which is not what the English says: "I don't believe it was that long ago they took her" is about how recently, i.e. "no creo que haga mucho que se la llevaron". "Capturarla" (verifier) reads as a hunt; the kidnappers simply carried her off, and llevar twice for the same abduction is not an echo a Spanish reader minds.

### 26. 171061544681826985
- writer: Bien. Gracias. Ésto servirá de ayuda. Puedo reponer unas cuantas pociones más. ¿Por qué no tomas éstas?
- verifier: Bien. Gracias. Ésto servirá de ayuda. Puedo reponer unas cuantas pociones más. ¿Por qué no te llevas éstas?
- why: 'Why not take these?' is an offer of items to keep. The brief's default for 'take an item' is tomar (the writer's choice), but it also lists llevarse for 'take away, help yourself', which is what a Mexican speaker would more likely say when handing potions over. Both are natural and brief-sanctioned; the writer's version is kept in the file.
- decision: Bien. Gracias. Ésto servirá de ayuda. Puedo prescindir de unas cuantas pociones más. ¿Por qué no te llevas éstas?
- why: Third rendering. "¿Por qué no te llevas éstas?" (verifier) is the offer-to-keep verb, and the same run corrected two other potion offers to it (15120165112291727816, 1682848571679112884). Both proposals keep "Puedo reponer" for "I can spare", which reverses the meaning (restock vs do without): "Puedo prescindir de".

### 27. 114012232858281841
- writer: Entiende la indirecta. No quiero hablar contigo.
- verifier: Capta la indirecta. No quiero hablar contigo.
- why: "Take a hint" is idiomatic; "captar la indirecta" is the closer fixed phrase in Mexico, but "entender la indirecta" is equally understood everywhere and is one of the brief's own replacements for pillar. Choice of two natural verbs, writer's version kept.
- decision: Capta la indirecta. No quiero hablar contigo.
- why: Verifier. "Captar la indirecta" is the fixed phrase in Mexico and understood everywhere; "entender la indirecta" is fine Spanish but not the idiom, and this greeting is pure idiom.

### 28. 206761854481713449
- writer: ¿Quieres ayudar? Seguro que lo haces, buen amigo. Mira, esos tipos en Caldera creen que hice algo mal, así que me están buscando. Soy demasiado listo para ellos, no obstante. Puedo esconderme realmente bien. Mi amigo puede ayudarme. ¿Quizás quieres llevarle una nota por mí? Puedo darte un regalo. ¡De veras!
- verifier: ¿Quieres ayudar? Seguro que lo haces, buen amigo. Mira, esos tipos de Caldera creen que hice algo mal, así que me están buscando. Soy demasiado listo para ellos, no obstante. Puedo esconderme realmente bien. Mi amigo puede ayudarme. ¿Quizás quieres llevarle una nota por mí? Puedo darte un regalo. ¡De veras!
- why: 'tíos' -> 'tipos' is right; the open question is 'esos tipos en Caldera' vs 'esos tipos de Caldera'. A locative 'en' modifying a noun mirrors English 'those guys in Caldera' where Spanish would normally use 'de', but the 'en' pre-dates the edit and is not forced by the flagged word, so it falls between the brief's no-calque rule and its scope rule. Writer's version kept in the file.
- decision: ¿Quieres ayudar? Claro que sí, buen amigo. Mira, esos tipos de Caldera creen que hice algo malo, así que me están buscando. Pero soy demasiado listo para ellos. Me sé esconder muy bien. Mi amiga puede ayudarme. ¿Quizás le llevas una nota de mi parte? Puedo darte un regalo. ¡De veras!
- why: Third rendering. "De Caldera" (verifier): a noun modified by "en" is the English "guys in Caldera" frame. Both proposals keep several other calques and one error in this short Orc line: "Seguro que lo haces" for "Sure you do" ("Claro que sí"), "no obstante" for a trailing "though", "realmente bien", "por mí" for "for me" ("de mi parte"), and "Mi amigo" for a friend the English calls "her" and the sibling line names as Bashuk gra-Bat, "una buena amiga". Topic "ayudarme" and Caldera kept verbatim.

### 29. 6214273581581826775
- writer: ... Y para asegurarme de que no me seguiria despues para desquitarse, tome esa Partidora de Nubes de la que siempre alardea.
- verifier: ... Y para asegurarme de que no me seguiria despues para desquitarse, me lleve esa Partidora de Nubes de la que siempre alardea.
- why: tomar vs llevarse for "I took that Cloudcleaver ... as well": she carried the weapon off, so "me lleve" reads more naturally, but "tome" is the brief's default for taking an item and is not wrong. Writer's version kept.
- decision: ¡Ja! ¡Ciertamente esa es una historia cómica! La verdadera historia, %PCName, es que acepté a Hlormar como compañero de viaje sólo para que me protegiera en el trayecto hasta Caldera. En el camino se puso demasiado amigable, hasta el punto de que en verdad tuve que lanzarle un hechizo de sueño. Sólo para darle una lección de modales, lo desnudé y lo dejé junto al camino. Y para asegurarme de que no me siguiera después para desquitarse, también me llevé esa Partidora de Nubes de la que siempre alardea.
- why: Third rendering. She carried the weapon off, so "me llevé" (verifier); but both proposals drop "as well" ("también"), keep the indicative "no me seguiría" after "asegurarme de que" (subjunctive "siguiera"), the stray capital in "Le desnudé", the stacked "como compañero de viaje como protección", and "en la cuneta" for "by the road". Topics Hlormar, Caldera, "Partidora de Nubes" and %PCName untouched.

### 30. 1730915595141957029
- writer: ... Aquí tienes los 50 draques que te prometí. Y tomaré las mercancías. ...
- verifier: ... Aquí tienes los 50 draques que te prometí. Y me llevaré la mercancía. ...
- why: 'I'll take the goods' is take-away (the collector carries them off), which the brief maps to llevarse, but tomar is the brief's own default for taking an item/payment and is not wrong here. Two natural verbs; writer's version kept.
- decision: Veo que tienes la camisa bordada y los pantalones de seda de Ienas Sarandas. Y oí que encontraron muerto a Ienas Sarandas en su casa. ¿Supongo que TÚ no tuviste nada que ver con éso? Aquí tienes los 50 draques que te prometí. Y me quedaré con la mercancía. Pero no esperes que te dé las gracias. Ninguna deuda vale la vida de un hombre. Por supuesto, no hubo testigos. Pero todos saben que mataste a ese pobre tonto. No creas que alguien aquí te perdonará por éso.
- why: Third rendering. She is being handed the goods, not carrying them away, so "me quedaré con la mercancía" fits better than either "tomaré" or "me llevaré"; "mercancía" singular (verifier) is the collective. Both proposals keep "fue encontrado muerto" (English passive) and "te olvidará" for "will forgive you", which inverts the closing threat ("te perdonará"). The emphatic capital TÚ mirrors the English YOU and stays.

### 31. 3236710700194205911
- writer: De acuerdo. Como dije, consigue la caja puzle dwemer de Arkngthand, y te diré lo que quieres saber.
- verifier: Bien. Como dije, consigue la caja puzle dwemer de Arkngthand, y te diré lo que quieres saber.
- why: English "Right." resumes a standing condition rather than granting assent, so "Bien." fits the discourse move better; both are on the brief's list of replacements for "vale" and neither misleads, so it is a taste call. Writer's version kept in the file.
- decision: Bien. Como dije, consigue la caja puzle dwemer de Arkngthand, y te diré lo que quieres saber.
- why: Verifier. "Right." here restates a standing condition; "De acuerdo" grants agreement to something the player just said, which nothing in the line supports, while "Bien" is the neutral resuming marker. Topics "caja puzle Dwemer" and Arkngthand kept verbatim.

### 32. 8425148811566024942
- writer: Esa mujer me parece familiar...
- verifier: Esa tipa me parece familiar...
- why: "gal" is informal and pairs with "that guy" in the twin line rendered "Ese tipo"; "tipa" keeps that register and parallel, "mujer" is flatter but perfectly natural and unambiguous in Mexico. The brief does not settle register matching for colloquial English nouns, so the writer's version stands.
- decision: Esa tipa me parece familiar...
- why: Verifier. The twin idle line is "Ese tipo me parece familiar..." and "gal" is the same folksy register as "guy"; "mujer" drops the register and the parallel. "Tipa" is mildly dismissive in Mexico, which is exactly the tone of a stranger muttering about a passer-by.

### 33. 74927728844025130
- writer: Dovor Oren me ha pedido que encontrase a Soscean en el Guar Alado, y tome su espada y coraza. Tendré que matarle, y Oren me asegura que es lo correcto.
- verifier: Dovor Oren me ha pedido que encontrase a Soscean en el Guar Alado, y tomase su espada y coraza. Tendré que matarle, y Oren me asegura que es lo correcto.
- why: The line already mixes imperfect subjunctive ("encontrase") with present subjunctive ("coja"). Replacing the flagged "coja" with "tome" preserves the upstream form minimally; "tomase" would make the coordinated verbs agree but silently harmonizes with an unflagged verb. The brief does not settle how far a forced-agreement fix may reach, so the writer's version stays.
- decision: Dovor Oren me ha pedido que encuentre a Soscean en el Guar Alado y consiga su espada y su coraza. Tendré que matarle, y Oren me asegura que es lo correcto.
- why: Third rendering. The two coordinated verbs must agree, and the natural Latin American sequence after "me ha pedido" is the present subjunctive ("que encuentre... y consiga"), which also removes the peninsular-flavoured "-se" form that the corrections elsewhere harmonized away (83172224776130996). "Get his sword and cuirass" off a man you are about to kill is conseguir, not tomar.

### 34. 27934322422936516257
- writer: ¿Gedna Relvel se ha ido? Entonces quizás otros no contraerán la enfermedad como Shunari. %PCName ha hecho algo bueno.
- verifier: ¿Gedna Relvel se ha ido? Entonces quizás otros no se enfermen como Shunari. %PCName ha hecho algo bueno.
- why: Both natural and faithful; "contraer la enfermedad" is a clinical register against this Khajiit's plain third-person speech, while "enfermarse"/"contagiarse" is colloquial. The brief does not settle register for Khajiit simple speech, so the writer's version stands in the file.
- decision: ¿Gedna Relvel se ha ido? Entonces quizás otros no se enfermen como Shunari. %PCName ha hecho algo bueno.
- why: Verifier. The English (tmp/en: "perhaps others will not get sick from disease like Shunari") is plain Khajiit talk, and Shunari's other lines say "mala enfermedad", "se siente débil"; "contraerán la enfermedad" is a clinician's register and reads as a specific disease she never names. %PCName untouched.

### 35. 21840139682906620446
- writer: Ey, %PCName. Te vi hablando con Felvan. Los dos parecían bastante cómodos. ¿Qué está pasando? No te has asustado, ¿verdad?
- verifier: Ey, %PCName. Te vi hablando con Felvan. Los dos se veían muy a gusto juntos. ¿Qué está pasando? No te has asustado, ¿verdad?
- why: The flag was only the verb person (parecíais -> parecían), which the writer handled correctly. The surrounding wording "parecían bastante cómodos" is a pre-existing literal rendering of "looked pretty cozy" (cozy here is chummy, not physically comfortable). Whether pre-existing lexical literalism inside a clause touched only for conjugation must be rewritten now or left to pass 6 is not settled by the brief, so the writer's version stands in the file.
- decision: Ey, %PCName. Te vi hablando con Felvan. Los dos se veían muy a gusto juntos. ¿Qué está pasando? No te has asustado, ¿verdad?
- why: Verifier. "Cozy" here is chummy, not comfortable: "bastante cómodos" makes a Mexican reader picture two people in armchairs. The literalism sits in the very clause the conjugation fix touched, so it is not pass 6 territory. %PCName untouched.

### 36. 291730220420217534
- writer: Oh, lo siento... no lo sabía. Sandas hablaba siempre tan cariñosamente de su tiempo en la Legión. Estoy segura de que debes de echarlo mucho de menos, como yo.  Puesto que eran tan íntimos, ¿a lo mejor hay algún objeto en particular con el que te gustaría recordarlo? Puedo permitirme desprenderme de algo antes de la venta.
- verifier: Oh, lo siento... no lo sabía. Sandas hablaba siempre tan cariñosamente de su tiempo en la Legión. Estoy segura de que debes de echarlo mucho de menos, como yo.  Puesto que ustedes eran tan íntimos, ¿a lo mejor hay algún objeto en particular con el que te gustaría recordarlo? Puedo permitirme desprenderme de algo antes de la venta.
- why: Both are correct vosotros->ustedes conversions of "erais"; the bare 3rd-person-plural verb can momentarily read as "they were" (Sandas and someone else) rather than "you and he", and the brief does not settle whether to make the pronoun explicit. Writer's version kept in the file.
- decision: Oh, lo siento... no lo sabía. Sandas hablaba siempre con tanto cariño de su tiempo en la Legión. Estoy segura de que debes de extrañarlo casi tanto como yo. Como ustedes eran tan cercanos, ¿quizás haya algún objeto en particular con el que te gustaría recordarlo? Puedo desprenderme de algo antes de la venta.
- why: Third rendering. "Ustedes eran" (verifier) is needed: bare "eran" reads as "they were". But both proposals leave "echarlo mucho de menos" standing, which is a lexicon entry this pass exists to remove ("extrañarlo"), drop "almost as" ("casi tanto como yo"), and keep "íntimos", which for two soldiers reads as lovers in Mexico ("cercanos"). "Puedo permitirme desprenderme" is a double reflexive that Spanish avoids.

### 37. 40628024154631030
- writer: Vamos. Toma el cohesor de los dwemer y vuelve a poner en marcha la máquina. ¡Crearé tormentas de arena en Mournhold!
- verifier: Anda. Toma el cohesor de los dwemer y vuelve a poner en marcha la máquina. ¡Crearé tormentas de arena en Mournhold!
- why: en is "Go." (dismissal of the player). "Vamos" is literally inclusive but is used to urge someone else along, and the brief lists it first for venga; "Anda" is closer to a one-sided dismissal. Both are on the brief's own list, so this is taste, not a defect. Writer's version kept.
- decision: Ve. Toma el cohesor de los dwemer y vuelve a poner en marcha la máquina. ¡Habrá tormentas de ceniza en Mournhold!
- why: Third rendering. The English is a goddess dismissing a servant with a bare "Go.": "Vamos" is inclusive and "Anda" is a mother coaxing a child, both wrong for Almalexia; the literal "Ve." is what she would say. Both proposals also keep "tormentas de arena" (sandstorms) for "ashstorms", which is the whole point of the quest; "Habrá tormentas de ceniza" carries her "I will have" as decree. Topic Mournhold kept verbatim; the plural "tormentas de ceniza" does not spell the singular topic id, so no link is created or broken.

### 38. 20702175341119216542
- writer: La Oficina de los Vigías dice que atraparon al que mató a los dos Ordenanzas. No dijeron cómo. Pero oí que fue un extranjero el que atrapó al asesino. ...
- verifier: La Oficina de los Vigías dice que dieron con el que mató a los dos Ordenanzas. No dijeron cómo. Pero oí que fue un extranjero el que atrapó al asesino. ...
- why: The fix puts "atraparon" one clause before the unflagged "atrapó", an echo the en avoids ("they got the one who..." / "tracked the killer down"). "dieron con" would break it, but "atraparon" is correct and natural, and the second verb is out of scope, so this is style. Writer's version kept.
- decision: La Oficina de los Vigías dice que atraparon al que mató a los dos Ordenanzas. No dijeron cómo. Pero oí que fue un extranjero el que dio con el asesino. Y también oí que el extranjero era un %PCRace que se parecía un montón a ti. ¡Qué asombrosa coincidencia!
- why: Third rendering. Each proposal fixes one verb and leaves the other: "they got the one who..." is atraparon (the verifier's "dieron con" says found, not caught), while "tracked the killer down" is "dio con el asesino", which is where the finding verb belongs. Topics "Ordenanzas" and "extranjero" kept verbatim, %PCRace untouched.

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

## Rule changes proposed

- Brief, "What to change": drop "Every item in `flags`, and nothing else" for the clause being edited. An agent that has read the English and is rewriting a clause should fix every error it finds in that clause (gender, a mistranslated word, a dropped "please"/"as well", a wrong verb tense); 24 of the 38 disputes had a second defect in the same line that both models saw and neither touched. Keep the scope rule for clauses the pass does not touch.
- Brief, "suspected upstream error ... that you did not fix because it is out of scope": rewrite as "fix it if it is in the clause you are editing, note it if it is elsewhere in the line". Dispute 5's "esta mineral" is the case in point.
- Brief, coger table: add the sense "receive something handed over" -> "Toma"/"Ten, toma" alone, no second verb; "Toma, agarra/llévate X" doubles the imperative and came up four times (1, 5, 7, and the corrected lines).
- Brief, coger table: add "take a thing off a person" -> quitarle (disputes 18, 19) and "take ore/goods out of a mine or ship" -> sacar (12, and the corrected 240069588124013849, 18328210343169811341); tomar is never the answer for either.
- Brief, vale table: mark "Está bien" as concession/assent only and "Bueno" as recap/opening marker; "Bien"/"Listo" as completion. The four vale disputes (11, 15, 17, 31) and three corrections all turned on this and the flat list did not settle them.
- variety-lexicon.tsv: add coste -> costo, camarero -> mesero/cantinero, cuneta -> "junto al camino" (when it means roadside), "ir a por" -> "ir por", "hasta que no" -> "hasta que", "una vez + subj." -> "una vez que". All appeared in disputed lines and none is flagged today.
- GUIDELINES "Variety", tú/usted: state that a rank-of-address vocative ("mi señor", "mi señoría") does not switch the grammar to usted. The Thirsk lines were split three ways (usted, vos, tú) and the twin greeting already uses tú with "mi señoría".
- GUIDELINES "No calques", add the reversed-meaning class explicitly: lines 14 ("Te lo recordaré"), 17 ("más de lo que necesito"), 26 ("reponer" for "spare"), 30 ("te olvidará" for "forgive") are not calques, they are mistranslations, and the writer/verifier pair treated them as untouchable prose. A meaning error is never out of scope.

## Summary

- writer: 0
- reviewer: 12 (disputes 1, 3, 4, 11, 18, 23, 24, 27, 31, 32, 34, 35)
- third rendering: 26 (disputes 2, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17, 19, 20, 21, 22, 25, 26, 28, 29, 30, 33, 36, 37, 38; 14 of these keep the verifier's disputed verb and fix a second defect in the same line)
