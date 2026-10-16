# 36 Lessons, sermons 1-12: meaning review (read-only)

Reviewed 2026-10-16 against `src/Espanol - Morrowind/28_Book.json`. Only meaning errors are listed (DECISIONS 158 register kept; style, word order and calques not flagged). Fixes already made by DECISIONS 158 and 336 (sermon 3's love paragraph, sermon 6's listed lines, sermon 10's "dice al adalid que recuerde", "AÚN NO PREGUNTADAS", "guijarro", "Templad") are not repeated. Every "Current" span below was checked by script to occur exactly once in its record's `text` (or the stated number of times), inside one line and without straight double quotes.

## Counts

| Sermon | Record id | Errors | Unclear |
|---|---|---|---|
| 1 | `BookSkill_Athletics3` | 5 | 2 |
| 2 | `BookSkill_Alchemy4` | 0 | 0 |
| 3 | `BookSkill_Blunt Weapon4` | 6 | 1 |
| 4 | `BookSkill_Mysticism3` | 9 | 0 |
| 5 | `BookSkill_Axe4` | 7 | 1 |
| 6 | `BookSkill_Armorer3` | 7 | 1 |
| 7 | `BookSkill_Block4` | 6 | 0 |
| 8 | `BookSkill_Athletics4` | 14 | 0 |
| 9 | `BookSkill_Blunt Weapon5` | 7 | 1 |
| 10 | `BookSkill_Short Blade4` | 13 | 0 |
| 11 | `bookskill_unarmored3` | 6 | 0 |
| 12 | `bookskill_heavy armor5` | 7 | 0 |
| total | | 87 | 6 |

## Recurring terms kept as they are

- Hortator = "adalid" (lower case), ALMSIVI and the closing "El final de las palabras es ALMSIVI.", Three in One = "Tres en Uno", Triune = "Trino" / "Trina", House of Troubles = "Casa de los Problemas", Mourning Hold = "Baluarte del Lamento", King of Rape = "Rey del Estupro", scamp = "bribón" (the creature's project name), netchiman (invariable), "hijo-hija", "guerrero-poeta", "reyes gobernantes", "asiento de la misericordia" (sermon 11, DECISIONS 159(3)).
- Simulacrum: sermon 3 says "copia", sermons 4 and 8 "simulacro", sermon 5 "imagen" (flagged below because "imagen" is the egg-image). "copia" is not wrong in meaning and is left.
- "anon" (later called) is "después" in sermons 1 and 7 and "más tarde" in sermon 5; both read correctly.
- "For we go different, and in thunder" is "y tronando" in sermon 8 and "y en trueno" in sermon 10; both read correctly.
- Not a meaning error, noted for the owner: sermon 11 addresses the Hortator in vosotros/vos but has one tú, "Lleva las tuyas, ambas"; sermon 11 also has the grammar slip "Un supervivencia".

## Sermon 1 (`BookSkill_Athletics3`)

### L1. ERROR

- English: They gifted the netchiman's wife with gills and milk fingers
- Current: `agallas y dedos membranosos`
- Proposed: `agallas y dedos de leche`
- Why: "milk fingers" is not webbed fingers; sermon 9 already says "su dedo de leche" for Vivec's "milk finger".

### L2. ERROR

- English: And Seht then extended his hands and multitudes of homunculi came forth
- Current: `multitudes de homúnculos salieron de su escondite`
- Proposed: `multitudes de homúnculos surgieron`
- Why: "from their hiding place" is added; nothing hid.

### L3. ERROR

- English: they raised the netchiman's wife back to the surface world and set her down on the shoals of Azura's coast
- Current: `y la puso en los rompientes de la costa de Azura`
- Proposed: `y la depositaron en los bajíos de la costa de Azura`
- Why: Wrong subject: the homunculi (plural) set her down, not Seht. "shoals" are shallows (bajíos), not breakers.

### L4. ERROR

- English: Go to the land of the Indoril in three months' time, for that is when war comes.
- Current: `en tres meses, para entonces es cuando llegará la guerra`
- Proposed: `en tres meses, pues es entonces cuando llegará la guerra`
- Why: "for" (because) was read as "para"; the Spanish says "by then" and loses the reason.

### L5. UNCLEAR

- English: they danced before the egg and its learning image
- Current: `su imagen de conocimiento`
- Proposed: `su imagen que aprendía`
- Why: UNCLEAR: "learning" most likely qualifies the image that is being taught (the whole sermon is spirits instructing the egg); "de conocimiento" makes it an image of knowledge. Recommend the change.

### L6. UNCLEAR

- English: find the face behind the splendor of my bladed carriage
- Current: `mi afilado carruaje`
- Proposed: `mi porte de cuchillas`
- Why: UNCLEAR: the speaker is a pillar of fighting styles dancing, so "carriage" most likely means bearing (porte), not a vehicle. Recommend the change; "afilado" also loses "bladed".

### L7. ERROR

- English: but in my right hand is how it could have won against me
- Current: `pero con mi mano derecha es como podía haberme ganado`
- Proposed: `pero en mi mano derecha está cómo pudo haberme vencido`
- Why: The Spanish says the world could have beaten him by means of his right hand; the English says his right hand holds the way it could have won.

## Sermon 2 (`BookSkill_Alchemy4`)

No meaning errors found.

## Sermon 3 (`BookSkill_Blunt Weapon4`)

### L8. ERROR

- English: The Dwemer spied the egg and captured the netchiman's wife.
- Current: `Los dwemer acecharon al huevo`
- Proposed: `Los dwemer divisaron el huevo`
- Why: "spied" is saw, not lay in wait for.

### L9. ERROR

- English: They bound her head to foot and brought her deep within the earth.
- Current: `Le ataron la cabeza a los pies y le llevaron`
- Proposed: `La ataron de pies a cabeza y la llevaron`
- Why: "head to foot" is all over; the Spanish ties her head to her feet. Leísmo fixed in the same span.

### L10. ERROR

- English: When the knives did not work, the Dwemer used solid sounds.
- Current: `sonidos consistentes`
- Proposed: `sonidos sólidos`
- Why: False friend: "consistentes" reads as consistent.

### L11. ERROR

- English: And make a secret door / At the altar of Padhome
- Current: `Al altar del Padhome`
- Proposed: `En el altar de Padhome`
- Why: "At the altar" places the door; "Al altar" makes it lead to the altar. Padhome is a name, no article.

### L12. UNCLEAR

- English: The fire is mine: let it consume thee, / And make a secret door
- Current: `Y crea una puerta secreta`
- Proposed: `Y que abra una puerta secreta`
- Why: UNCLEAR: "make" may be a second imperative to the mother or may continue "let it" (the fire makes the door). The fire is the actor of the prayer and the mother sleeps through it; recommend the fire as subject.

### L13. ERROR

- English: We Dwemer are only aspirants to this that the Velothi have.
- Current: `somos los únicos aspirantes a aquello`
- Proposed: `no somos más que aspirantes a aquello`
- Why: Reversal: "only aspirants" is merely aspirants, not the only aspirants.

### L14. ERROR

- English: The secret to doom is within this Sermon.
- Current: `El secreto para condenar`
- Proposed: `El secreto de la condena`
- Why: "doom" is the noun of the line above ("nuestra condena"), not the verb to condemn.

## Sermon 4 (`BookSkill_Mysticism3`)

### L15. ERROR

- English: went back to looking for the lands of the Indoril
- Current: `regresó para observar las tierras`
- Proposed: `volvió a buscar las tierras`
- Why: It resumed its search; it did not return to observe.

### L16. ERROR

- English: tried to defend the concept's existence
- Current: `defender el concepto de existencia`
- Proposed: `defender la existencia del concepto`
- Why: The Spanish defends the concept of existence.

### L17. ERROR

- English: it is the utter power of the sheer number of coincidences
- Current: `del impoluto número de coincidencias`
- Proposed: `de la mera cantidad de coincidencias`
- Why: "sheer" read as pure/spotless; it means the plain magnitude.

### L18. ERROR

- English: Let me talk to you of the world, which I share with mystery and love.
- Current: `el cual divido en misterio y amor`
- Proposed: `el cual comparto con el misterio y el amor`
- Why: "share with" read as "divide into".

### L19. ERROR

- English: I have-- lightly, in secret, missing candles because they're on the untrue side, and run my hand along the edge of a shadow made from one hundred and three divisions of warmth, and left no proof.
- Current: `He perdido levemente, en secreto, candelas debido a que están en el lado erróneo, y pasado mi mano a lo largo de la sombra provocada por ciento tres divisiones de temperatura y sin dejar evidencia alguna.`
- Proposed: `Yo sí: levemente, en secreto, esquivando las candelas porque están en el lado erróneo, y he pasado la mano por el borde de una sombra hecha de ciento tres divisiones de temperatura, sin dejar evidencia alguna.`
- Why: "I have--" answers "Have you taken the scenic route?"; "missing candles" is passing them by, not losing them. "the edge of" was lost.

### L20. ERROR

- English: Certitude is for the puzzle-box logicians
- Current: `los logísticos de la caja-puzle`
- Proposed: `los lógicos de la caja-puzle`
- Why: "logísticos" are logistics people.

### L21. ERROR

- English: girls of white glamour who harbor it on their own time
- Current: `que la abrigan en su propio tiempo`
- Proposed: `que la abrigan en sus ratos libres`
- Why: Idiom: "on their own time" is in their free time.

### L22. ERROR

- English: smiled fifty different and perfect ways all at once
- Current: `sonrió de cincuenta maneras diferentes al mismo tiempo`
- Proposed: `sonrió de cincuenta maneras diferentes y perfectas al mismo tiempo`
- Why: "and perfect" lost; it echoes "perfect to look upon from every angle".

### L23. ERROR

- English: The slave labor of the senses is as selfish as polar ice
- Current: `La ardua labor de los sentidos`
- Proposed: `La labor esclava de los sentidos`
- Why: "slave" lost; "ardua" is invented.

## Sermon 5 (`BookSkill_Axe4`)

### L24. ERROR

- English: the simulacrum (throughout the sermon)
- Current: `Finalmente la imagen de la esposa del netchiman se hizo inestable`
- Proposed: `Finalmente el simulacro de la esposa del netchiman se hizo inestable`
- Why: Referent clash: in sermons 1-4 and 8 "imagen" is Vivec's egg-image, and the simulacrum is "simulacro" (sermons 4, 8). Here "la imagen" names the simulacrum five times, so the reader takes the dead shell for Vivec. Change all five and their agreement (companion spans below). The companion span "para ser descubierta ochenta días" overlaps the "y se echó, para ser" fix below by two words; the two still apply in either order.
- Companion spans (each checked to occur once):
  - `que la imagen estaba rota y vacía` -> `que el simulacro estaba roto y vacío`
  - `observó la imagen con inquietud` -> `observó el simulacro con inquietud`
  - `observó la imagen de la esposa del netchiman y` -> `observó el simulacro de la esposa del netchiman y`
  - `por la imagen y te advierto` -> `por el simulacro y te advierto`
  - `la habían erigido chapuceramente` -> `lo habían erigido chapuceramente`
  - `para ser descubierta ochenta días` -> `para ser descubierto ochenta días`
  - `hay algo dentro de ella que llegará` -> `hay algo dentro de él que llegará`

### L25. ERROR

- English: the ashes of Red Mountain slowed its golden tendons
- Current: `dañaron sus tendones dorados`
- Proposed: `entorpecieron sus tendones dorados`
- Why: "slowed" is not damaged.

### L26. ERROR

- English: it fell on its knees beside the road ... and pitched over
- Current: `y se echó, para ser`
- Proposed: `y se desplomó, para ser`
- Why: "pitched over" is toppled; "se echó" is lay down to rest.

### L27. ERROR

- English: crafting our likenesses out of their flesh-metals
- Current: `haciendo a mano a nuestros semejantes con metal`
- Proposed: `fabricando semejanzas nuestras con sus metales de carne`
- Why: "nuestros semejantes" means our fellow men, not likenesses of us; "flesh-" and "their" lost.

### L28. ERROR

- English: which was four-cornered and good wounded, a belly-magic known nowhere else under the moons
- Current: `un mágico vientre no conocido`
- Proposed: `una magia del vientre no conocida`
- Why: A belly-magic is a kind of magic, not a magic belly.

### L29. ERROR

- English: I will not have my mother Ayem at uneven odds with one enemy while tending to another.
- Current: `al servir a otro`
- Proposed: `mientras se ocupa de otro`
- Why: "tending to" another enemy is dealing with it, not serving it.

### L30. ERROR

- English: Stay quiet until you've slept in the yesterday,
- Current: `hasta que hayas soñado con el pasado`
- Proposed: `hasta que hayas dormido en el ayer`
- Why: "slept in" is not dreamt of.

### L31. UNCLEAR

- English: Come, Hortator, unfold into a clear unknown,
- Current: `despliégate en un claro desconocido`
- Proposed: `despliégate en un desconocido diáfano`
- Why: UNCLEAR: "un claro desconocido" reads as an unknown clearing (claro the noun). The English has "clear" as an adjective on "unknown". Recommend the change.

## Sermon 6 (`BookSkill_Armorer3`)

### L32. ERROR

- English: which was hidden in the words that came next to the Hortator
- Current: `que llegaron con el adalid`
- Proposed: `que llegaron a continuación al adalid`
- Why: "next" is temporal and the Hortator is the recipient, as in sermon 10's "the words that came in the aftermath to the Hortator" ("que llegaron después al adalid"). "con" makes the words travel with him.

### L33. ERROR

- English: His only mystery is an invitation to elaborate further.
- Current: `una invitación para procesar más aún`
- Proposed: `una invitación a explayarse más aún`
- Why: "procesar" (to process, or to prosecute) is not "elaborate".

### L34. ERROR

- English: The Mother is active and clawed like a nix-hound, yet she is the holiest
- Current: `araña como un sabueso nix, todavía es la más sagrada`
- Proposed: `tiene garras como un sabueso nix, y aun así es la más sagrada`
- Why: "clawed" is having claws; "yet" is concessive (aun así), not "todavía" (still).

### L35. ERROR

- English: sword and symbol, pale like gold
- Current: `amarillento como el oro`
- Proposed: `pálido como el oro`
- Why: "pale" lost; "amarillento" is yellowish.

### L36. UNCLEAR

- English: For by the sword I mean the sensible.
- Current: `me refiero al sensato`
- Proposed: `me refiero a lo sensible`
- Why: UNCLEAR: "the sensible" set against "the dead" most likely means what the senses perceive (lo sensible), not a sensible person (el sensato). Recommend the change.

### L37. ERROR

- English: For by the word I mean the dead. (twice)
- Current (2 occurrences; replace all): `me refiero a la muerte`
- Proposed: `me refiero a los muertos`
- Why: "the dead" are the dead, not death. Occurs twice in the record; replace both.

### L38. ERROR

- English: the universal plot, which is begetting, which is creation
- Current: `que es concebida, que es creación`
- Proposed: `que es engendrar, que es creación`
- Why: "begetting" is the act, not a passive "is conceived".

### L39. ERROR

- English: There will be a splendor in your name when it is said to be true.
- Current: `cuando se diga para ser verdad`
- Proposed: `cuando se diga que es verdadero`
- Why: "para ser" makes it said in order to be true.

## Sermon 7 (`BookSkill_Block4`)

### L40. ERROR

- English: pausing before each scripture door to pay his respects
- Current: `cada puerta sagrada`
- Proposed: `cada puerta de escritura`
- Why: "scripture" lost; a sacred door is something else.

### L41. ERROR

- English: a legion of grim warriors who could die at least twice
- Current: `grotescos guerreros`
- Proposed: `sombríos guerreros`
- Why: False friend: grim is sombre, not grotesque.

### L42. ERROR

- English: winged bulls and the emperor of color that rode upon each
- Current: `el emperador del color que cabalgaba bajo ella`
- Proposed: `el emperador del color que cabalgaba sobre cada uno`
- Why: Reversal: "upon each" bull, not "under it" (the pennant).

### L43. ERROR

- English: a legion of double-crossed lovers
- Current: `un legión de amantes entrecruzados doblemente`
- Proposed: `una legión de amantes traicionados`
- Why: "double-crossed" is betrayed. Also "un legión".

### L44. ERROR

- English: Look upon the Hortator and see the wisdom he takes to wife.
- Current: `Observa sobre el adalid y verás la sabiduría que otorga a la esposa.`
- Proposed: `Contemplad al adalid y ved la sabiduría que toma por esposa.`
- Why: "takes to wife" is marries; the Spanish has him give wisdom to the wife. The major domo already uses vos ("vuestras legiones"), so the imperatives follow.

### L45. ERROR

- English: Of the oblivious fracture
- Current: `De la fractura de Oblivion`
- Proposed: `De la fractura olvidadiza`
- Why: "oblivious" is an adjective, not the realm; "olvidadiza" keeps the forgetting the pun turns on.

## Sermon 8 (`BookSkill_Athletics4`)

### L46. ERROR

- English: And presently Nerevar and Vivec were within sight of the capital and the Four Corners of the House of Troubles knew that it was not time to contest them.
- Current: `Y en cuanto Nerevar y Vivec tuvieron al alcance de la vista la capital y las Cuatro Esquinas de la Casa de los Problemas sabían que no era tiempo para combatirles.`
- Proposed: `Y al poco Nerevar y Vivec tuvieron a la vista la capital, y las Cuatro Esquinas de la Casa de los Problemas supieron que no era tiempo de combatirlos.`
- Why: The Spanish puts the Four Corners in sight and leaves "sabían" without a subject. "presently" is soon, not "as soon as".

### L47. ERROR

- English: Ayem was accompanied by her husband-state, a flickering image that was channeled to her ever-changing female need.
- Current: `Ayem estaba acompañado por su marido, una oscilante imagen que era guiado por su siempre cambiante necesidad femenina.`
- Proposed: `Ayem estaba acompañada por su esposo-estado, una oscilante imagen que se encauzaba hacia su siempre cambiante necesidad femenina.`
- Why: "husband-state" lost; Ayem is female; "channeled to" her need became guided by it (reversed direction).

### L48. ERROR

- English: for the Velothi then were still mostly good at heart
- Current: `para los Velothi entonces aún tenían`
- Proposed: `pues los Velothi entonces aún tenían`
- Why: "for" (because) read as "para"; the clause no longer parses.

### L49. ERROR

- English: needed Seht to wring them into usefulness
- Current: `necesitaban a Seht para ser de alguna utilidad`
- Proposed: `necesitaban que Seht los retorciera hasta hacerlos útiles`
- Why: "wring" lost; the Spanish can read as the Shouts needing Seht in order to be useful themselves at all.

### L50. ERROR

- English: He gifted her with the simulacrum of the netchiman's wife and the egg of Vivec inside.
- Current: `Él la dotó con el aspecto de la esposa del netchiman`
- Proposed: `Él le obsequió el simulacro de la esposa del netchiman`
- Why: He gives Ayem the simulacrum; "la dotó con el aspecto" gives her the wife's appearance.

### L51. ERROR

- English: the Hortator that shall deliver us
- Current: `el adalid que nos guiará`
- Proposed: `el adalid que nos librará`
- Why: "deliver" is save, not guide.

### L52. ERROR

- English: but I have learned much on the journey and have changed my mind
- Current: `y han cambiado mi mente`
- Proposed: `y he cambiado de parecer`
- Why: Wrong subject: "they have changed my mind".

### L53. ERROR

- English: as a people, cloaked in our former enemies
- Current: `camuflados como nuestros anteriores enemigos`
- Proposed: `cubiertos con nuestros anteriores enemigos`
- Why: "cloaked in" is wearing them, as Boethiah wore Trinimac's skin in the next line; "como" makes it disguised as them.

### L54. ERROR

- English: My rituals and ordeals and all the rhymes within, / Use no other motive than the revelation of my skin.
- Current: `No uséis otro motor que la revelación de mi piel.`
- Proposed: `No usan otro motivo que la revelación de mi piel.`
- Why: "Use" is indicative with "my rituals" as subject, not an imperative to the hearers.

### L55. ERROR

- English: My rituals and ordeals
- Current: `Mis rituales y experiencias`
- Proposed: `Mis rituales y ordalías`
- Why: "ordeals" are trials, not experiences.

### L56. ERROR

- English: We are delivered and made whole
- Current: `Somos entregados y hechos por completo`
- Proposed: `Somos librados y hechos íntegros`
- Why: "delivered" is saved, not handed over; "made whole" is made complete.

### L57. ERROR

- English: gilled and blended in all the arts of the star-wounded East
- Current: `vaciado y homogeneizado con todas las artes de la estrella herida del Este`
- Proposed: `con agallas y fundido en todas las artes del Este herido por las estrellas`
- Why: "gilled" (having gills, as in sermon 1) became "vaciado" (cast/emptied); "star-wounded East" became a wounded star of the East.

### L58. ERROR

- English: the magic hermaphrodite
- Current: `la magia hermafrodita`
- Proposed: `el hermafrodita mágico`
- Why: The Spanish says hermaphrodite magic; Vivec became a magic hermaphrodite.

### L59. ERROR

- English: Let us now guide the hands of the Hortator in war and its aftermath.
- Current: `Déjanos guiar las manos del adalid a la guerra y sus consecuencias.`
- Proposed: `Guiemos ahora las manos del adalid en la guerra y sus consecuencias.`
- Why: "Let us" is hortative, not a request to be allowed; "in war" is not "into war".

## Sermon 9 (`BookSkill_Blunt Weapon5`)

### L60. ERROR

- English: Vivec did guide the Hortator into swift and tricky union with the Dwemer
- Current: `una unión rauda y truculenta`
- Proposed: `una unión rauda y artera`
- Why: False friend: "truculenta" is cruel or gruesome; tricky is cunning.

### L61. ERROR

- English: The greatest demon chieftains of the frigid west
- Current: `Los mejores caciques demonio`
- Proposed: `Los mayores caciques demonio`
- Why: "greatest" is mightiest, not best.

### L62. ERROR

- English: Chemua could give clouds stomach aches
- Current: `Chemua podía dar nublados dolores de estómago`
- Proposed: `Chemua podía dar dolores de estómago a las nubes`
- Why: The clouds are the victims; "nublados" makes the stomach aches cloudy.

### L63. ERROR

- English: His raiders were small in number, but ran amok in the west hinterlands
- Current: `pero corrían furiosamente en`
- Proposed: `pero sembraban el caos en`
- Why: Idiom: "ran amok" is rampaged, not ran fast.

### L64. ERROR

- English: for the warrior-poet alone could understand the northern man's two-layered speech
- Current: `pues el guerrero-poeta solo podía comprender el discurso de los doblemente acodados hombres del norte`
- Proposed: `pues solo el guerrero-poeta podía comprender el discurso de dos capas del hombre del norte`
- Why: "alone" is only he; the Spanish reads "could only understand". "two-layered" qualifies the speech, and "acodados" (elbowed) is nonsense.

### L65. ERROR

- English: BARFOK, Maid of Planes
- Current: `Sirvienta de los Planos`
- Proposed: `Doncella de los Planos`
- Why: "Maid" here is maiden, not servant.

### L66. ERROR

- English: a winged human with lick-encrusted spear
- Current: `con una lanza incrustada,`
- Proposed: `con una lanza incrustada de lamidos,`
- Why: "lick-" lost; the obscure compound should stay.

### L67. UNCLEAR

- English: 'The coming forth and the driving away brings all things around.'
- Current: `traen todas las cosas alrededor`
- Proposed: `hacen girar todas las cosas`
- Why: UNCLEAR: "brings around" most likely means turns full circle (the coming forth and the driving away of the sermon's demons); "traen alrededor" is literal. Recommend the change.

## Sermon 10 (`BookSkill_Short Blade4`)

### L68. ERROR

- English: to indicate he needs no weapons of his own
- Current: `para indicar que no necesita armas.`
- Proposed: `para indicar que no necesita armas propias.`
- Why: "of his own" lost: he uses others' weapons, as "in the skin of his enemies" says.

### L69. ERROR

- English: The coming forth is always hidden
- Current: `La salida del escondite está siempre oculta`
- Proposed: `La aparición está siempre oculta`
- Why: "del escondite" is added and makes the paradox a tautology.

### L70. ERROR

- English: Write no contracts on the dead.
- Current: `No escribas contratos sobre la muerte.`
- Proposed: `No escribas contratos sobre los muertos.`
- Why: "the dead" are the dead, as in sermon 6.

### L71. ERROR

- English: We pledge ourselves to you, the Frame-maker, the Scarab
- Current: `el Creador, el Escarabajo`
- Proposed: `el Hacedor del Armazón, el Escarabajo`
- Why: "Frame-maker" flattened to "Creator".

### L72. ERROR

- English: Hoary Magnus and his ventured opinions cannot sway the understated
- Current: `no pueden influir en lo subestimado`
- Proposed: `no pueden influir en lo comedido`
- Why: False friend: understated is restrained, not underestimated.

### L73. ERROR

- English: A short season of towers, a rundown absolution
- Current: `una rauda absolución`
- Proposed: `una ruinosa absolución`
- Why: "rundown" is dilapidated, not quick.

### L74. ERROR

- English: Shift ye in your skin
- Current: `Cambiad vuestra piel`
- Proposed: `Removeos en vuestra piel`
- Why: "Shift in" is move within the skin; "Cambiad" is shed or change it.

### L75. ERROR

- English: and see yourself thence as timber, or mud-slats, or sheets of resin
- Current: `y os veréis a vosotros mismos como madera`
- Proposed: `y veos a vosotros mismos desde entonces como madera`
- Why: An imperative in the chain of imperatives became a future; "thence" lost.

### L76. ERROR

- English: for yet is the stride of SITHISIT quicker than the rush of enemies
- Current: `pues ya es el avance de SITHISIT`
- Proposed: `pues aún es el avance de SITHISIT`
- Why: "yet" is still, not already.

### L77. ERROR

- English: SITHISIT is the start of all true Houses, built against stasis and lazy slaves.
- Current: `construido contra esclavos estáticos y perezosos`
- Proposed: `construido contra la estaticidad y los esclavos perezosos`
- Why: "stasis" is a noun beside the slaves, not an adjective on them; the paragraph's next sentence uses "La estaticidad".

### L78. ERROR

- English: Quicken against false fathers
- Current: `Raudos contra los falsos padres`
- Proposed: `Avivaos contra los falsos padres`
- Why: An imperative among imperatives ("Move and move like this") became an adjective.

### L79. ERROR

- English: Stasis asks merely for nothing, for itself, which is nothing
- Current: `La estaticidad no pide absolutamente nada, por sí misma`
- Proposed: `La estaticidad pide meramente nada, para sí misma`
- Why: "merely for nothing" asks for nothing as its object, the point the next clause makes; "no pide absolutamente nada" and "por sí misma" (by itself) lose it.

### L80. ERROR

- English: INTERMITTENT HOPES ENOUGH
- Current: `INTERMITENTE TIENE ESPERANZAS SUFICIENTES`
- Proposed: `ESPERANZAS INTERMITENTES SUFICIENTES`
- Why: "INTERMITTENT" qualifies the hopes; "TIENE" is invented.

## Sermon 11 (`bookskill_unarmored3`)

### L81. ERROR

- English: All motifs can be mortally wounded.
- Current: `Todos los motivos heridos mortalmente.`
- Proposed: `Todos los motivos pueden ser heridos mortalmente.`
- Why: The verb is lost; the Spanish says all motifs are wounded.

### L82. ERROR

- English: There is no bone that cannot be broken, except for the heart bone.
- Current: `salvo el hueso central`
- Proposed: `salvo el hueso del corazón`
- Why: "heart bone" is not the central bone.

### L83. ERROR

- English: when really no one can leave that state and cause anything more but strife
- Current: `nadie puede dejar un estado y causar más que disensión`
- Proposed: `nadie puede dejar ese estado y causar nada más que disensión`
- Why: "that state" (sitting in the sacred) became any state.

### L84. ERROR

- English: fixation points of complexity that will erase from the awe of the people given enough time
- Current: `que se borrarán de miedo de la gente`
- Proposed: `que se borrarán del asombro de la gente`
- Why: "de miedo" reads as out of fear; the points fade from the people's awe.

### L85. ERROR

- English: Embrace the art of the people and marry it and by that I mean secretly have it murdered.
- Current: `Abrazad el arte del pueblo y emparejadlo y de ese modo secretamente denoto haberlo matado.`
- Proposed: `Abrazad el arte del pueblo y desposadlo, y con eso quiero decir que lo hagáis asesinar en secreto.`
- Why: "by that I mean" glosses "marry"; the Spanish says Vivec denotes having killed it. "have it murdered" is an order to the hearer.

### L86. ERROR

- English: Could you ever tell if they switched places?
- Current: `¿Podríais alguna vez decir si intercambiaron sus lugares?`
- Proposed: `¿Podríais alguna vez distinguir si intercambiaron sus lugares?`
- Why: "tell" is tell apart; "decir" reads as say.

## Sermon 12 (`bookskill_heavy armor5`)

### L87. ERROR

- English: Vivec then leapt through into their likenesses to observe
- Current: `Vivec entonces adoptó sus representaciones para observar`
- Proposed: `Vivec entonces saltó dentro de sus semejanzas para observar`
- Why: He leapt into them; "adoptó" says he took on their forms.

### L88. ERROR

- English: He left a few of his own behind to make the journey worthwhile.
- Current: `Dejó un poco de sí mismo atrás`
- Proposed: `Dejó atrás unos cuantos de los suyos`
- Why: "a few of his own" are secrets (the sentence before); "un poco de sí mismo" is a bit of himself. Sermon 2 has the same move: "dejó unos cuantos atrás".

### L89. ERROR

- English: 'How very beautiful you are, that you do not join us.'
- Current: `Eres tan hermosa, que no te unes a nosotros.`
- Proposed: `Qué hermoso eres, que no te unes a nosotros.`
- Why: Molag Bal is the King of Rape and "he" throughout; "hermosa" makes him female. "tan ... que" also reads as a result clause.

### L90. ERROR

- English: and had legions cleave them off
- Current: `y legiones los resquebrajaron`
- Proposed: `e hizo que legiones se los cercenaran`
- Why: "cleave off" is cut off, and Molag Bal orders it; "resquebrajaron" is cracked. The later "cercenados pies" needs them severed.

### L91. ERROR

- English: Mighty fires from the Beginning Place were brought like nets to hold Vivec
- Current: `se alzaron como redes`
- Proposed: `fueron traídos como redes`
- Why: "brought" (by someone) became rose up of themselves.

### L92. ERROR

- English: I am needed to counsel the Hortator in more important matters
- Current: `Necesito pedir el consejo del adalid`
- Proposed: `Se me necesita para aconsejar al adalid`
- Why: Reversal: Vivec counsels the Hortator (sermon 11, 12's opening, "the teacher of the king of the earth").

### L93. ERROR

- English: I am meant to be the teacher of the king of the earth.
- Current: `Pretendo ser el mentor del rey de la tierra.`
- Proposed: `Estoy destinado a ser el mentor del rey de la tierra.`
- Why: "meant to be" is destined; "pretendo" is I intend (or I claim).
