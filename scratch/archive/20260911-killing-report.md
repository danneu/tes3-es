# "killing" versus "asesinato" in the law and honor lines

Run K01, 2026-09-11. Closes the STATUS deferred item carried from run 21.

## The distinction

The English draws a line the upstream Spanish flattened. *Murder* is an
unlawful killing, and Spanish says **asesinato / asesinar** for it. Plain
*kill*, *killed*, *slay*, *slain* is neutral: a duel, a fight, a monster, an
execution under a writ, a battlefield death, a death reported without any
claim about its legality. Spanish says **matar** in the plain register,
**dar muerte** in the formal one (a Redoran councilor, a Temple priest, a
Morag Tong writ), **muerto a manos de / murió** where the English is passive
and the agent is incidental. The Morag Tong's writ killings are lawful
executions and the English never calls them murder; neither does the Spanish
now.

## Inventory

Source: `tmp/aligned.tsv` (45534 rows), two sweeps -- rows whose Spanish says
`asesin*` while the English says no `murder`/`assassin*` (224 rows), and rows
whose English says `murder`/`assassin*` while the Spanish says no `asesin*`
(34 rows). 258 rows, classified in `tmp/killing/inventory.tsv`:

| class | rows | meaning |
|---|---|---|
| (a) leave | 117 | English says murder/assassin and Spanish agrees, or the killing is plainly a criminal murder narrated as one |
| (b) rewrite | 92 | English says kill/slay in a lawful or neutral sense and Spanish said asesinato (77 rows), or the reverse (15 rows) |
| out of scope | 49 | 12 pass-7 `-slayer` weapon names, 37 whole-book records the books pass has not reached |

The 92 class-(b) rows are 91 DialogueInfo records plus one Book line. As
distinct Spanish strings they are 92; applied across twins and layer
duplicates they touch **152 record fields in 67 src files**, plus the one
book line in `28_Book.json` (153 changed lines in 68 files).

## What the checks say

`sh scripts/pass6/checks.sh` all passed: lint (name rows 0), typecheck 0,
build clean, spell 0, variety 0, links 0, topic-graph 0 missing / 0 stray,
topics 0, coverage 0, dupes 0.

Topic ids were left alone, as instructed. Three of them encode the old
reading and are the reason several rows stay in class (a): `Drerel fue
asesinado` (English `Drerel was killed`), `asesinado por los de tu clase`
(English `killed by your kind`) and `alguien asesinado` (English `someone
killed`). Every line that links one of those keeps the id verbatim.


## Rewritten lines

### Class (b), forward: English says kill/slay, Spanish said asesinar

**`1055992853094029653`** (topic `VA_VampChild`)
- EN: It appears Vilandon was a vampire hunter. He became one after hearing that his mother had been slain by one of our kind. Vilandon, it appears, was killed while performing his duties. He was bested by the vampire Kjeld, hundreds of years ago.
- antes: Parece que Vilandon era un cazavampiros. Se hizo cazador tras enterarse de que uno de los nuestros había asesinado a su madre. Y, por lo visto, murió asesinado mientras cumplía con sus tareas: lo venció el vampiro Kjeld hace cientos de años.
- ahora: Parece que Vilandon era un cazavampiros. Se hizo cazador tras enterarse de que uno de los nuestros había matado a su madre. Y, por lo visto, murió mientras cumplía con sus tareas: lo venció el vampiro Kjeld hace cientos de años.

**`113224823642314365`** (topic `Greeting 1`)
- EN: You have killed one of the inmates. Leave. You can live with the consequences of your actions.
- antes: Has asesinado a uno de los internos. Márchate. Puedes vivir con las consecuencias de tus actos.
- ahora: Has matado a uno de los internos. Márchate. Puedes vivir con las consecuencias de tus actos.

**`1162429522536710211`** (topic `Greeting 1`)
- EN: You've killed one of us. And now it is your turn to die.
- antes: Has asesinado a uno de los nuestros. Y ahora te toca morir a ti.
- ahora: Has matado a uno de los nuestros. Y ahora te toca morir a ti.

**`1174177902041623640`** (topic `Greeting 5`)
- EN: You have killed the wise woman Nibani Maesa. There can be no forgiveness. Leave. I have no more words for you.
- antes: Has asesinado a la mujer sabia Nibani Maesa. No hay lugar para el perdón. Vete. No tengo nada más que decirte.
- ahora: Has matado a la mujer sabia Nibani Maesa. No hay lugar para el perdón. Vete. No tengo nada más que decirte.

**`11895240421974627989`** (topic `MV_MissingCompanion`)
- EN: Unfortunately, Drerel Indaren was killed on our way to find his wife. Sadly, the two will never be reunited.
- antes: Por desgracia, Drerel Indaren murió asesinado mientras íbamos en busca de su esposa. Da pena: los dos nunca volverán a reunirse.
- ahora: Por desgracia, Drerel Indaren murió mientras íbamos en busca de su esposa. Da pena: los dos nunca volverán a reunirse.

**`1267118218952030419`** (topic `Helseth`)
- EN: I heard he had been killed. There'll be another soon.
- antes: Oí que lo habían asesinado. Pronto habrá otro.
- ahora: Oí que lo mataron. Pronto habrá otro.

**`13662270113030110918`** (topic `Greeting 5`)
- EN: You have killed the ashkhan Sul-Matuul. There can be no forgiveness. Leave. I have no more words for you.
- antes: Has asesinado al ashkhan Sul-Matuul. No hay lugar para el perdón. Vete. No tengo nada más que decirte.
- ahora: Has matado al ashkhan Sul-Matuul. No hay lugar para el perdón. Vete. No tengo nada más que decirte.

**`13939280921716627324`** (topic `TR08_Hlaalu_Alen_A`)
- EN: Bedal Alen has been slain according to the writ for honorable execution in the name of King Hlaalu Helseth. The execution was reported as a crime.
- antes: Bedal Alen murió asesinado conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Denunciaron la ejecución como un crimen.
- ahora: Le di muerte a Bedal Alen conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Denunciaron la ejecución como un crimen.

**`290422320263742777`** (topic `TR08_Hlaalu_Alen_A`)
- EN: Bedal Alen has been slain according to the writ for honorable execution in the name of King Hlaalu Helseth. No one has reported my actions.
- antes: Bedal Alen murió asesinado conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Nadie ha presentado un informe de mis actos.
- ahora: Le di muerte a Bedal Alen conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Nadie ha presentado un informe de mis actos.

**`2768753002682224755`** (topic `TR08_Hlaalu_Hloggar_A`)
- EN: Hloggar the Bloody has been slain according to the writ for honorable execution in the name of King Hlaalu Helseth. The execution was reported as a crime.
- antes: Hloggar el Sangriento murió asesinado conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Denunciaron la ejecución como un crimen.
- ahora: Le di muerte a Hloggar el Sangriento conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Denunciaron la ejecución como un crimen.

**`557854851346910953`** (topic `TR08_Hlaalu_Hloggar_A`)
- EN: Hloggar the Bloody has been slain according to the writ for honorable execution in the name of King Hlaalu Helseth. No one has reported my actions.
- antes: Hloggar el Sangriento murió asesinado conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Nadie ha presentado un informe de mis actos.
- ahora: Le di muerte a Hloggar el Sangriento conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Nadie ha presentado un informe de mis actos.

**`30481169072386517672`** (topic `TR08_Hlaalu_Berano_A`)
- EN: Forven Berano has been slain according to the writ for honorable execution in the name of King Hlaalu Helseth. The execution was reported as a crime.
- antes: Forven Berano murió asesinado conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Denunciaron la ejecución como un crimen.
- ahora: Le di muerte a Forven Berano conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Denunciaron la ejecución como un crimen.

**`296221180589431208`** (topic `TR08_Hlaalu_Berano_A`)
- EN: Forven Berano has been slain according to the writ for honorable execution in the name of King Hlaalu Helseth. No one has reported my actions.
- antes: Forven Berano murió asesinado conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Nadie ha presentado un informe de mis actos.
- ahora: Le di muerte a Forven Berano conforme al mandato de ejecución honorable en nombre del rey Hlaalu Helseth. Nadie ha presentado un informe de mis actos.

**`14240181313230314282`** (topic `tradiciones de Morrowind`)
- EN: A secret cult called the Sixth House is killing Imperial citizens.
- antes: Un culto secreto llamado la Sexta Casa asesina a ciudadanos imperiales.
- ahora: Un culto secreto llamado la Sexta Casa mata a ciudadanos imperiales.

**`1974820615163814181`** (topic `últimos acontecimientos`)
- EN: Let me tell you about current events. The Great Houses are always fighting each other in the Great House Wars. There's always trouble between outlanders -- non-Dunmer Imperial colonists -- and the Dunmer natives. The Temple is at war with a rebellious faction called the Dissident Priests. A secret cult called the Sixth House is killing Imperial citizens. Misshapen monsters and diseases called 'blight disease' are spreading from Red Mountain, a volcano where the Devil Dagoth Ur and his ash vampires live.
- antes: Te hablaré de los últimos acontecimientos. Las Grandes Casas siempre se pelean entre sí en las Guerras entre Casas. Siempre hay roces entre los forasteros, los colonos imperiales que no son dunmer, y los dunmer nativos. El Templo está en guerra con una facción rebelde llamada los Sacerdotes Disidentes. Un culto secreto llamado la Sexta Casa asesina a ciudadanos imperiales. Monstruos deformes y enfermedades que llaman "enfermedad de plaga" se extienden desde la Montaña Roja, un volcán donde viven el Demonio Dagoth Ur y los vampiros de ceniza a su servicio.
- ahora: Te hablaré de los últimos acontecimientos. Las Grandes Casas siempre se pelean entre sí en las Guerras entre Casas. Siempre hay roces entre los forasteros, los colonos imperiales que no son dunmer, y los dunmer nativos. El Templo está en guerra con una facción rebelde llamada los Sacerdotes Disidentes. Un culto secreto llamado la Sexta Casa mata a ciudadanos imperiales. Monstruos deformes y enfermedades que llaman "enfermedad de plaga" se extienden desde la Montaña Roja, un volcán donde viven el Demonio Dagoth Ur y los vampiros de ceniza a su servicio.

**`2262332245268119904`** (topic `tradiciones de Morrowind`)
- EN: Let me tell you about current events. The Great Houses are always fighting each other in the Great House Wars. There's always trouble between outlanders -- non-Dunmer Imperial colonists -- and the Dunmer natives. The Temple is at war with a rebellious faction called the Dissident Priests. A secret cult called the Sixth House is killing Imperial citizens. Misshapen monsters and diseases called 'blight disease' are spreading from Red Mountain, a volcano where the Devil Dagoth Ur and his ash vampires live.
- antes: Te hablaré de los últimos acontecimientos. Las Grandes Casas se pelean siempre entre sí en las Guerras entre Casas. Siempre hay roces entre los forasteros, colonos imperiales que no son dunmer, y los dunmer nativos. El Templo está en guerra con una facción rebelde llamada los Sacerdotes Disidentes. Un culto secreto llamado la Sexta Casa asesina a ciudadanos imperiales. Monstruos deformes y enfermedades que llaman "enfermedad de plaga" se extienden desde la Montaña Roja, un volcán donde viven el Demonio Dagoth Ur y sus vampiros de ceniza.
- ahora: Te hablaré de los últimos acontecimientos. Las Grandes Casas se pelean siempre entre sí en las Guerras entre Casas. Siempre hay roces entre los forasteros, colonos imperiales que no son dunmer, y los dunmer nativos. El Templo está en guerra con una facción rebelde llamada los Sacerdotes Disidentes. Un culto secreto llamado la Sexta Casa mata a ciudadanos imperiales. Monstruos deformes y enfermedades que llaman "enfermedad de plaga" se extienden desde la Montaña Roja, un volcán donde viven el Demonio Dagoth Ur y sus vampiros de ceniza.

**`2138229532310286030`** (topic `últimos acontecimientos`)
- EN: A secret cult called the Sixth House is killing outlanders. No one knows anything about the cult, but outlanders keep dying under suspicious circumstances.
- antes: Un culto secreto llamado la Sexta Casa asesina a forasteros. Nadie sabe nada de ese culto, pero los forasteros siguen muriendo en circunstancias sospechosas.
- ahora: Un culto secreto llamado la Sexta Casa mata a forasteros. Nadie sabe nada de ese culto, pero los forasteros siguen muriendo en circunstancias sospechosas.

**`142962805281871053`** (topic `ataques de Durmientes`)
- EN: Crazies with clubs have been attacking non-Dunmer. Call themselves Sleepers. Some folks hurt. A few killed. Sleepers go nuts when you try to arrest them, so we have to put them down. Some are strangers we can't trace. Others are locals, gone nuts. Ones we capture alive have complete amnesia, no idea where they are or what's going on. Just keep talking gibberish about the Sixth House awakening, serving Lord Dagoth, running foreigners out of Morrowind. Sounds like a new crazy cult or something.
- antes: Locos con garrotes han estado atacando a los que no son dunmer. Se llaman Durmientes. Algunos heridos. Unos pocos asesinados. Los Durmientes se vuelven locos cuando intentas arrestarlos, así que tenemos que acabar con ellos. Algunos son extraños a los que no podemos rastrear. Otros son lugareños, enloquecidos. Los que capturamos vivos tienen amnesia total, ni idea de dónde están o qué está pasando. Solo balbucean sobre el despertar de la Sexta Casa, de servir a Lord Dagoth, de expulsar a los extranjeros de Morrowind. Parece un nuevo culto de locos o algo así.
- ahora: Locos con garrotes han estado atacando a los que no son dunmer. Se llaman Durmientes. Algunos heridos. Unos pocos muertos. Los Durmientes se vuelven locos cuando intentas arrestarlos, así que tenemos que acabar con ellos. Algunos son extraños a los que no podemos rastrear. Otros son lugareños, enloquecidos. Los que capturamos vivos tienen amnesia total, ni idea de dónde están o qué está pasando. Solo balbucean sobre el despertar de la Sexta Casa, de servir a Lord Dagoth, de expulsar a los extranjeros de Morrowind. Parece un nuevo culto de locos o algo así.

**`14317185292636531007`** (topic `cazavampiros`)
- EN: Yes, he came nosing about our lair some weeks ago. Some of my spies have tracked him to the city of Ald'ruhn. It is not enough for you to kill him, though. I want him killed in broad daylight, with plenty of folk there to see his death. Let it serve as an example for all who would dare intrude in Ashmelech.
- antes: Sí, vino a husmear a nuestro cubil hace unas semanas. Algunos de mis espías le han seguido la pista hasta la ciudad de Ald'ruhn. Pero no basta con que lo mates. Lo quiero asesinado a plena luz del día, con gente de sobra para ver su muerte. Que sirva de ejemplo a todo el que ose irrumpir en Ashmelech.
- ahora: Sí, vino a husmear a nuestro cubil hace unas semanas. Algunos de mis espías le han seguido la pista hasta la ciudad de Ald'ruhn. Pero no basta con que lo mates. Lo quiero muerto a plena luz del día, con gente de sobra para ver su muerte. Que sirva de ejemplo a todo el que ose irrumpir en Ashmelech.

**`1452307133221012475`** (topic `Helseth`)
- EN: I heard the king has been killed! I don't believe he had any heirs.
- antes: ¡Oí que habían asesinado al rey! No creo que tuviera herederos.
- ahora: ¡Oí que mataron al rey! No creo que tuviera herederos.

**`145740852264813922`** (topic `Greeting 1`)
- EN: You have killed one of the inmates. I cannot forget what you've done. But I will forgive you.
- antes: Has asesinado a uno de los internos. No puedo olvidar lo que has hecho. Pero te perdonaré.
- ahora: Has matado a uno de los internos. No puedo olvidar lo que has hecho. Pero te perdonaré.

**`148783116026451344`** (topic `EB_Actor`)
- EN: I've killed Marcel Maurard, and Miun-Gei is glad he's gone. He's not happy that the guards will be around asking questions, though. He rewarded me with 250 gold.
- antes: He asesinado a Marcel Maurard y Miun-Gei se alegra de haberse librado de él. Eso sí, no le gusta que los guardias anden por ahí haciendo preguntas. Me dio una gratificación de 250 de oro.
- ahora: He matado a Marcel Maurard y Miun-Gei se alegra de haberse librado de él. Eso sí, no le gusta que los guardias anden por ahí haciendo preguntas. Me dio una gratificación de 250 de oro.

**`1575142002680515872`** (topic `C0_Act_C`)
- EN: In Citadel Vemynal, I have slain Dagoth Vemyn the Ash Vampire, chief lieutenant of the Sixth House and kin to Dagoth Ur.
- antes: En la Ciudadela Vemynal he asesinado a Dagoth Vemyn, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.
- ahora: En la Ciudadela Vemynal he dado muerte a Dagoth Vemyn, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.

**`1583817941739913941`** (topic `C0_Act_C`)
- EN: In Citadel Endusal, I have slain Dagoth Endus the Ash Vampire, chief lieutenant of the Sixth House and kin to Dagoth Ur.
- antes: En la Ciudadela Endusal he asesinado a Dagoth Endus, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.
- ahora: En la Ciudadela Endusal he dado muerte a Dagoth Endus, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.

**`1901611062623112193`** (topic `C0_Act_C`)
- EN: In Citadel Dagoth, I have slain Dagoth Araynys the Ash Vampire, chief lieutenant of the Sixth House and kin to Dagoth Ur.
- antes: En la Ciudadela Dagoth he asesinado a Dagoth Araynys, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.
- ahora: En la Ciudadela Dagoth he dado muerte a Dagoth Araynys, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.

**`196652496260566122`** (topic `C0_Act_C`)
- EN: In Citadel Dagoth, I have slain Dagoth Gilvoth the Ash Vampire, chief lieutenant of the Sixth House and kin to Dagoth Ur.
- antes: En la Ciudadela Dagoth he asesinado a Dagoth Gilvoth, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.
- ahora: En la Ciudadela Dagoth he dado muerte a Dagoth Gilvoth, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.

**`25774298118864418`** (topic `C0_Act_C`)
- EN: In Citadel Odrosal, I have slain Dagoth Odros the Ash Vampire, chief lieutenant of the Sixth House and kin to Dagoth Ur.
- antes: En la Ciudadela Odrosal he asesinado a Dagoth Odros, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.
- ahora: En la Ciudadela Odrosal he dado muerte a Dagoth Odros, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.

**`73091492870456883`** (topic `C0_Act_C`)
- EN: In Citadel Tureynulal, I have slain Dagoth Tureynul the Ash Vampire, chief lieutenant of the Sixth House and kin to Dagoth Ur.
- antes: En la Ciudadela Tureynulal he asesinado a Dagoth Tureynul, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.
- ahora: En la Ciudadela Tureynulal he dado muerte a Dagoth Tureynul, el vampiro de ceniza, lugarteniente principal de la Sexta Casa y pariente de Dagoth Ur.

**`157691931755493569`** (topic `Carnius Magius`)
- EN: Magius has been killed. I do not like to hear of these things happening under my command. Rest assured, I will get to the bottom of this.
- antes: Han asesinado a Magius. No me gusta enterarme de que estas cosas pasan bajo mi mando. Descuida, llegaré al fondo del asunto.
- ahora: Han matado a Magius. No me gusta enterarme de que estas cosas pasan bajo mi mando. Descuida, llegaré al fondo del asunto.

**`1583328785811620295`** (topic `Urjorad`)
- EN: Urjorad is the apprentice and protege of Dro'farahn Stiff-Neck, a healer and holy monk of the Imperial cult slain by Carecalmo. Urjorad had sworn vengeance for the life of his master, and pursued Carecalmo, armed with his dead master's weapons, enchantments, and a powerful item called Scroll of Fiercely Roasting. Urjorad is in no way strong enough to challenge Carecalmo and Meryaran, but he could not be persuaded from following his quest for revenge.
- antes: Urjorad es el aprendiz y protegido de Dro'farahn el Terco, un sanador y monje sagrado del culto imperial asesinado por Carecalmo. Urjorad juró vengar la muerte de su maestro y salió tras Carecalmo, armado con las armas y los encantamientos de su difunto maestro y con un objeto poderoso, el pergamino del asado feroz. Urjorad no es ni por asomo lo bastante fuerte para enfrentarse a Carecalmo y Meryaran, pero no hubo forma de disuadirlo de su búsqueda de venganza.
- ahora: Urjorad es el aprendiz y protegido de Dro'farahn el Terco, un sanador y monje sagrado del culto imperial muerto a manos de Carecalmo. Urjorad juró vengar la muerte de su maestro y salió tras Carecalmo, armado con las armas y los encantamientos de su difunto maestro y con un objeto poderoso, el pergamino del asado feroz. Urjorad no es ni por asomo lo bastante fuerte para enfrentarse a Carecalmo y Meryaran, pero no hubo forma de disuadirlo de su búsqueda de venganza.

**`160313018218666260`** (topic `saquear la mazmorra`)
- EN: You're smart. Get corprus disease. Get killed by corprus monsters. Get killed by Vistha-Kai. A very good plan. Plunder the dungeon of a 4000-year-old wizard. What could be easier?
- antes: Eres listo. Agarrar la enfermedad de corprus. Acabar asesinado por los monstruos corprus. Que te mate Vistha-Kai. Un plan buenísimo. Saquear la mazmorra de un mago de 4000 años. ¿Qué podría ser más fácil?
- ahora: Eres listo. Agarrar la enfermedad de corprus. Que te maten los monstruos corprus. Que te mate Vistha-Kai. Un plan buenísimo. Saquear la mazmorra de un mago de 4000 años. ¿Qué podría ser más fácil?

**`16186187232437826792`** (topic `Hassour`)
- EN: You have slain Dagoth Fovon and cleansed the dark cult from Hassour. As these cultists sometimes spread Blight diseases, perhaps you can make use of these scrolls and potions.
- antes: Has asesinado a Dagoth Fovon y acabado con el culto oscuro de Hassour. Como estos cultistas a veces propagan enfermedades de plaga, quizá te sirvan estos pergaminos y pociones.
- ahora: Has dado muerte a Dagoth Fovon y acabado con el culto oscuro de Hassour. Como estos cultistas a veces propagan enfermedades de plaga, quizá te sirvan estos pergaminos y pociones.

**`1682928329851015768`** (topic `Cota de Malla de Ébano`)
- EN: You have killed one of the Ashlander tribal leaders. You are not the type of person we want in the Temple.
- antes: Has asesinado a uno de los líderes tribales ashlander. No eres el tipo de persona que queremos en el Templo.
- ahora: Has dado muerte a uno de los líderes tribales ashlander. No eres el tipo de persona que queremos en el Templo.

**`169001464149025921`** (topic `Helseth`)
- EN: I'm surprised the king has been killed. He seemed like the careful sort.
- antes: Me sorprende que hayan asesinado al rey. Parecía de los precavidos.
- ahora: Me sorprende que hayan matado al rey. Parecía de los precavidos.

**`1710992772194726269`** (topic `Bolvyn Venim`)
- EN: You have slain Bolvyn Venim, the rightful head of House Redoran. How can the people trust you now?
- antes: Has asesinado a Bolvyn Venim, el legítimo líder de la Casa Redoran. ¿Cómo va a confiar la gente en ti ahora?
- ahora: Has dado muerte a Bolvyn Venim, el legítimo líder de la Casa Redoran. ¿Cómo va a confiar la gente en ti ahora?

**`1715515615309131232`** (topic `Gavas Drin`)
- EN: I've heard the Lord Archcanon was killed. Funny. I would have thought his goddess would have protected him.
- antes: Oí que han asesinado al señor Archcanon. Qué curioso. Habría pensado que su diosa lo protegería.
- ahora: Oí que mataron al señor Archcanon. Qué curioso. Habría pensado que su diosa lo protegería.

**`17156148121317622878`** (topic `Greeting 1`)
- EN: You have killed someone dear to me. It is a mistake you will not live to regret.
- antes: Has asesinado a alguien muy querido para mí. No vivirás para lamentar este error.
- ahora: Has matado a alguien muy querido para mí. No vivirás para lamentar este error.

**`175584992882510771`** (topic `Greeting 1`)
- EN: I am Vistha-Kai, Warden of the Corprusarium. And you have killed one of the inmates that I am sworn to protect. Prepare to receive your just punishment.
- antes: Soy Vistha-Kai, alcaide del Corprusarium. Y has asesinado a uno de los reclusos que he jurado proteger. Prepárate para recibir tu justo castigo.
- ahora: Soy Vistha-Kai, alcaide del Corprusarium. Y has matado a uno de los reclusos que he jurado proteger. Prepárate para recibir tu justo castigo.

**`1768532103816412397`** (topic `TR09_Journalist`)
- EN: I have killed Trels Varis. That will certainly stop him from printing lies about King Helseth. I should report to Tienius Delitian.
- antes: He asesinado a Trels Varis. Eso sin duda evitará que siga imprimiendo mentiras sobre el rey Helseth. Debo darle un informe a Tienius Delitian.
- ahora: He matado a Trels Varis. Eso sin duda evitará que siga imprimiendo mentiras sobre el rey Helseth. Debo darle un informe a Tienius Delitian.

**`186232106125396787`** (topic `VA_VampHunter`)
- EN: Dhaunayne Aundae has asked me to provide her with another service. Apparently, a vampire hunter has been nosing around Ashmelech. He was able to escape, but Aundae is furious about the intrusion. She wants this vampire hunter killed. She wants him killed in daylight, though, and around witnesses, in order to provide an example for other would-be vampire hunters.
- antes: Dhaunayne Aundae me ha pedido otro servicio. Por lo visto, un cazavampiros anduvo husmeando por Ashmelech. Logró escapar, pero Aundae está furiosa por la intrusión. Quiere muerto a ese cazavampiros. Eso sí, lo quiere ver asesinado a plena luz del día y con testigos, para que sirva de escarmiento a los demás aspirantes a cazavampiros.
- ahora: Dhaunayne Aundae me ha pedido otro servicio. Por lo visto, un cazavampiros anduvo husmeando por Ashmelech. Logró escapar, pero Aundae está furiosa por la intrusión. Quiere muerto a ese cazavampiros. Eso sí, quiere que muera a plena luz del día y con testigos, para que sirva de escarmiento a los demás aspirantes a cazavampiros.

**`1875122874799212572`** (topic `MV_RecoverWidowmaker`)
- EN: Botrir has been killed while attempting to recover his prized axe, Widowmaker. It is a shame I'll never get to see him wield it.
- antes: Botrir murió asesinado mientras intentaba recuperar su preciada hacha, la Enviudadora. Es una lástima que nunca llegue a verlo empuñarla.
- ahora: Botrir murió mientras intentaba recuperar su preciada hacha, la Enviudadora. Es una lástima que nunca llegue a verlo empuñarla.

**`19912311301638426264`** (topic `controlar a los ordenanzas`)
- EN: You have the Robe of St. Roris the martyr. It is the robe he wore when he was slain and was thus blessed with his blood. Will you hand over the robe now?
- antes: Tienes la túnica de San Roris, el mártir. Es la que vestía cuando fue asesinado, y así quedó bendecida con su sangre. ¿Me la entregas ahora?
- ahora: Tienes la túnica de San Roris, el mártir. Es la que vestía cuando le dieron muerte, y así quedó bendecida con su sangre. ¿Me la entregas ahora?

**`207924979163721176`** (topic `consejeros Redoran`)
- EN: You have killed one of the Redoran Councilors. I will not give you any aid.
- antes: Has asesinado a uno de los consejeros Redoran. No pienso darte ninguna ayuda.
- ahora: Has dado muerte a uno de los consejeros Redoran. No pienso darte ninguna ayuda.

**`219142276517679614`** (topic `DA_Malacath`)
- EN: I have killed Farvyn Oreyn. He was, as I suspected, remarkably weak for one of such a "distinguished" bloodline. His guards were, however, as strong as they looked.
- antes: He asesinado a Farvyn Oreyn. Era, como sospechaba, notablemente débil para venir de un linaje tan "distinguido". Sus guardias, no obstante, eran tan fuertes como parecían.
- ahora: He matado a Farvyn Oreyn. Era, como sospechaba, notablemente débil para venir de un linaje tan "distinguido". Sus guardias, no obstante, eran tan fuertes como parecían.

**`227483403021325540`** (topic `Oritius Maro`)
- EN: I heard he's been killed.
- antes: Oí que murió asesinado.
- ahora: Oí que lo mataron.

**`22962289122147813302`** (topic `CO_9a`)
- EN: Following Carnius' orders, I've killed Hroldar.
- antes: Por órdenes de Carnius, he asesinado a Hroldar.
- ahora: Por órdenes de Carnius, he matado a Hroldar.

**`24237226301277010706`** (topic `Fedris Hler`)
- EN: Apparently, Hler has been killed. An interesting development. It will have to be looked into.
- antes: Por lo visto, han asesinado a Hler. Un giro interesante. Habrá que investigarlo.
- ahora: Por lo visto, mataron a Hler. Un giro interesante. Habrá que investigarlo.

**`24406280682254922168`** (topic `CO_9a`)
- EN: I killed the messenger.
- antes: He asesinado al mensajero.
- ahora: Maté al mensajero.

**`246725811117666985`** (topic `adalid Redoran`)
- EN: I will never support you for Hortator. You have killed an honest and just councilor. I do not care if it was a fair fight or foul. You have harmed our House, and are not fit to lead as our champion.
- antes: Nunca te respaldaré como adalid. Has asesinado a un consejero honesto y justo. No me importa si fue una pelea limpia o sucia. Has dañado a nuestra Casa y no eres apto para dirigirla como su campeón.
- ahora: Nunca te respaldaré como adalid. Le has dado muerte a un consejero honesto y justo. No me importa si fue una pelea limpia o sucia. Has dañado a nuestra Casa y no eres apto para dirigirla como su campeón.

**`24751243121729526233`** (topic `Vivec`)
- EN: Vivec City, named for Vivec, a living god of Morrowind, is the largest settlement on Vvardenfell, and one of the largest cities in the East. Take the silt strider from Balmora to Vivec; it's fast, cheap, and safe. Or, if you're feeling adventurous, walk the road south from Balmora, past Pelagiad, through the Ascadian Isles to Vivec. Be careful. It's easy to lose the road or blunder into beasts when traveling by night or in bad weather. Travel by day to avoid getting lost. Or killed.
- antes: La Ciudad de Vivec, en honor a Vivec, un dios viviente de Morrowind, es el asentamiento más grande de Vvardenfell y una de las mayores ciudades del Este. Toma el zancador de ciénagas de Balmora a Vivec; es rápido, barato y seguro. O, si te sientes aventurero, sigue el camino al sur desde Balmora, pasa por Pelagiad y cruza las Islas Ascadian hasta Vivec. Ten cuidado. Es fácil perder el camino o toparte con bestias cuando viajas de noche o con mal tiempo. Viaja de día para evitar perderte. O ser asesinado.
- ahora: La Ciudad de Vivec, en honor a Vivec, un dios viviente de Morrowind, es el asentamiento más grande de Vvardenfell y una de las mayores ciudades del Este. Toma el zancador de ciénagas de Balmora a Vivec; es rápido, barato y seguro. O, si te sientes aventurero, sigue el camino al sur desde Balmora, pasa por Pelagiad y cruza las Islas Ascadian hasta Vivec. Ten cuidado. Es fácil perder el camino o toparte con bestias cuando viajas de noche o con mal tiempo. Viaja de día para evitar perderte. O que te maten.

**`251587601278934200`** (topic `Gavas Drin`)
- EN: Someone killed the priest. Let the Ordinators handle it.
- antes: Alguien ha asesinado al sacerdote. Que se encarguen los ordenanzas.
- ahora: Alguien mató al sacerdote. Que se encarguen los ordenanzas.

**`25241282992577624901`** (topic `A2_1_MeetSulMatuul`)
- EN: I have slain an Urshilaku Ashlander. This will make my mission to speak with Sul-Matuul and Nibani Maesa more difficult.
- antes: He asesinado a un ashlander Urshilaku. Esto hará más difícil mi misión de hablar con Sul-Matuul y Nibani Maesa.
- ahora: He matado a un ashlander Urshilaku. Esto hará más difícil mi misión de hablar con Sul-Matuul y Nibani Maesa.

**`254595220250974745`** (topic `ayudarnos a luchar`)
- EN: Unfortunately, I heard Mercius has been killed. That's a shame; he was a good man. Well, we'll have to explore other avenues. There are other jobs to be done.
- antes: Por desgracia, oí que han asesinado a Mercius. Una lástima; era un buen hombre. Bueno, tendremos que buscar otros caminos. Quedan otros trabajos por hacer.
- ahora: Por desgracia, oí que mataron a Mercius. Una lástima; era un buen hombre. Bueno, tendremos que buscar otros caminos. Quedan otros trabajos por hacer.

**`26963112292711925543`** (topic `Gavas Drin`)
- EN: I heard the Lord Archcanon was killed. How could someone do that?
- antes: Oí que han asesinado al señor Archcanon. ¿Cómo puede alguien hacer algo así?
- ahora: Oí que mataron al señor Archcanon. ¿Cómo puede alguien hacer algo así?

**`26973232212588411251`** (topic `Greeting 1`)
- EN: Halfhand is not dead, yet the Caenlorn have been killed? What have you done, %PCName? You are lucky I do not strike you down where you stand. However, I am not a shaman, and I do not hold the Caenlorn in as high regard as they do. Halfhand will be exiled. And you will prove your strength as a warrior if you wish to remain among the Skaal.
- antes: ¿Mediamano sigue vivo y en cambio han asesinado a los Caenlorn? ¿Qué has hecho, %PCName? Tienes suerte de que no te derribe aquí mismo. Ahora bien, no soy chamán, y no aprecio a los Caenlorn tanto como ellos. Mediamano irá al exilio. Y tendrás que probar tu fuerza como guerrero si quieres seguir entre los skaal.
- ahora: ¿Mediamano sigue vivo y en cambio han matado a los Caenlorn? ¿Qué has hecho, %PCName? Tienes suerte de que no te derribe aquí mismo. Ahora bien, no soy chamán, y no aprecio a los Caenlorn tanto como ellos. Mediamano irá al exilio. Y tendrás que probar tu fuerza como guerrero si quieres seguir entre los skaal.

**`26975135701238332216`** (topic `Fedris Hler`)
- EN: I've heard that Fedris Hler was killed. I can't believe that could happen!
- antes: Oí que a Fedris Hler lo habían asesinado. ¡No puedo creer que haya pasado algo así!
- ahora: Oí que a Fedris Hler lo mataron. ¡No puedo creer que haya pasado algo así!

**`27092745252236657`** (topic `moral por los suelos`)
- EN: Never mind. I've been informed that one of my priests has been killed. With things like this happening at the fort, I can't worry about a small morale problem. Even though you may have suspected his involvement, it doesn't matter now.
- antes: Olvídalo. Me informaron que han asesinado a uno de mis sacerdotes. Si en el fuerte pasan cosas así, no puedo preocuparme por un problema menor de moral. Aunque sospecharas que estaba implicado, ya no importa.
- ahora: Olvídalo. Me informaron que mataron a uno de mis sacerdotes. Si en el fuerte pasan cosas así, no puedo preocuparme por un problema menor de moral. Aunque sospecharas que estaba implicado, ya no importa.

**`6510149732120324900`** (topic `moral por los suelos`)
- EN: Never mind. I've been informed that one of my priests has been killed. With things like this happening at the fort, I can't worry about a small morale problem.
- antes: Olvídalo. Me informaron que han asesinado a uno de mis sacerdotes. Si en el fuerte pasan cosas así, no puedo preocuparme por un problema menor de moral.
- ahora: Olvídalo. Me informaron que mataron a uno de mis sacerdotes. Si en el fuerte pasan cosas así, no puedo preocuparme por un problema menor de moral.

**`27300183702503214922`** (topic `adalid Redoran`)
- EN: You have killed a Redoran counselor. I don't care why. That's a matter for the magistrates. But I'll never give you my vote for Hortator. And that's final.
- antes: Has asesinado a un consejero Redoran. No me importa el porqué. Eso es asunto de los magistrados. Pero nunca te daré mi voto para adalid. Y es mi última palabra.
- ahora: Le has dado muerte a un consejero Redoran. No me importa el porqué. Eso es asunto de los magistrados. Pero nunca te daré mi voto para adalid. Y es mi última palabra.

**`27676281911702111150`** (topic `adalid Redoran`)
- EN: You have killed a Redoran councilor. You must be judged by the law. But regardless of the law's judgement, I'll never give you my vote for Hortator. And that's final.
- antes: Has asesinado a un consejero Redoran. La ley debe juzgarte. Pero dicte lo que dicte la ley, nunca te daré mi voto para adalid. Y es mi última palabra.
- ahora: Le has dado muerte a un consejero Redoran. La ley debe juzgarte. Pero dicte lo que dicte la ley, nunca te daré mi voto para adalid. Y es mi última palabra.

**`2753728978297158514`** (topic `Indrele Rathryon`)
- EN: She is a poor widow who lives in Seyda Neen. Her husband, a Legionnaire, was killed by Camonna Tong thugs. She is a Dunmer, but she grew up in Cyrodiil and belongs to the Imperial Cult, so the Tribunal Temple will not give her charity.
- antes: Es una pobre viuda que vive en Seyda Neen. Su esposo, un legionario, murió asesinado a manos de unos rufianes de la Camonna Tong. Es dunmer, pero creció en Cyrodiil y pertenece al Culto Imperial, así que el Templo del Tribunal no le da caridad.
- ahora: Es una pobre viuda que vive en Seyda Neen. Su esposo, un legionario, murió a manos de unos rufianes de la Camonna Tong. Es dunmer, pero creció en Cyrodiil y pertenece al Culto Imperial, así que el Templo del Tribunal no le da caridad.

**`2763725737200808910`** (topic `Vilandon`)
- EN: Yes, my grandfather was killed by a vampire. It is no surprise. He hunted your kind to earn his bread. After his mother and father were slain by your ill breed, Vilandon spent his life trying to hunt you all down. It was his end, though. A vampire named Kjeld finally killed him, though it is said it was a long and bloody fight. But, that was hundreds of years ago. I will speak no more with you.
- antes: Sí, mi abuelo murió asesinado por un vampiro. No es de extrañar. Cazaba a los de tu especie para ganarse el pan. Después de que tu maldita raza matara a sus padres, Vilandon se pasó la vida dándoles caza a los tuyos. Y ese fue también su final. Un vampiro llamado Kjeld acabó matándolo, aunque dicen que fue una pelea larga y sangrienta. Pero eso fue hace cientos de años. No hablaré más contigo.
- ahora: Sí, mi abuelo murió a manos de un vampiro. No es de extrañar. Cazaba a los de tu especie para ganarse el pan. Después de que tu maldita raza matara a sus padres, Vilandon se pasó la vida dándoles caza a los tuyos. Y ese fue también su final. Un vampiro llamado Kjeld acabó matándolo, aunque dicen que fue una pelea larga y sangrienta. Pero eso fue hace cientos de años. No hablaré más contigo.

**`28175371615151421`** (topic `Trasfondo`)
- EN: My father was a Legionnaire stationed in Ebonheart. When my mother died, I was sent to live with my Uncle, but we didn't get along. I made my way here, and lived with my father for three years until he was killed by the Telvanni. He and Athyn Sarethi were friends, so I was adopted in a sense. I don't miss Hammerfell. I'm working for a just cause. I serve with some of the best warriors in Tamriel. And the Ashlands can have a peculiar beauty...
- antes: Mi padre era un legionario destinado en Ebonheart. Cuando mi madre murió, me mandaron a vivir con mi tío, pero no nos llevábamos bien. Vine hasta aquí y viví con mi padre tres años, hasta que cayó asesinado a manos de los Telvanni. Él y Athyn Sarethi eran amigos, así que en cierto modo me adoptaron. No extraño Hammerfell. Trabajo por una causa justa. Sirvo con algunos de los mejores guerreros de Tamriel. Y las Ashlands pueden tener una belleza peculiar...
- ahora: Mi padre era un legionario destinado en Ebonheart. Cuando mi madre murió, me mandaron a vivir con mi tío, pero no nos llevábamos bien. Vine hasta aquí y viví con mi padre tres años, hasta que los Telvanni lo mataron. Él y Athyn Sarethi eran amigos, así que en cierto modo me adoptaron. No extraño Hammerfell. Trabajo por una causa justa. Sirvo con algunos de los mejores guerreros de Tamriel. Y las Ashlands pueden tener una belleza peculiar...

**`2850113976518827084`** (topic `Báculo de San Llothis`)
- EN: The former captain of the Buoyant Armigers, Voruse Bethrimo, fought against the terrible creatures of Dagoth Ur, but was slain while protecting those under his command as they retreated. He carried the Crosier of St. Llothis, a holy artifact which is now in the hands of our enemies. You may wait until you are stronger to take this last quest, but I ask you to go to the depths of Red Mountain and retrieve the sacred Crosier of St. Llothis.
- antes: El anterior capitán de los Boyantes Armiger, Voruse Bethrimo, luchó contra las terribles criaturas de Dagoth Ur, pero cayó asesinado mientras protegía la retirada de quienes estaban a su mando. Llevaba consigo el Báculo de San Llothis, un artefacto sagrado que ahora está en manos de nuestros enemigos. Puedes esperar a ser más fuerte para emprender esta última misión, pero te pido que bajes a las profundidades de la Montaña Roja y recuperes el sagrado Báculo de San Llothis.
- ahora: El anterior capitán de los Boyantes Armiger, Voruse Bethrimo, luchó contra las terribles criaturas de Dagoth Ur, pero cayó mientras protegía la retirada de quienes estaban a su mando. Llevaba consigo el Báculo de San Llothis, un artefacto sagrado que ahora está en manos de nuestros enemigos. Puedes esperar a ser más fuerte para emprender esta última misión, pero te pido que bajes a las profundidades de la Montaña Roja y recuperes el sagrado Báculo de San Llothis.

**`2852529902886128917`** (topic `Arethan Mandas`)
- EN: You can find him in the cavern of Milk. On the Ald'ruhn-Caldera Road, west of Ald'ruhn, two crossroads marked by signposts are very close to one another. To reach Milk, head west from the 'Gnisis' sign on the westmost signpost, and watch right for a north-branching path to Milk. The Mad Lord has a few loyal followers and some outlaws have joined his "estate." They will protect Arethan Mandas with their lives.
- antes: Lo encontrarás en la caverna de Leche. En el camino Ald'ruhn-Caldera, al oeste de Ald'ruhn, hay dos cruces señalados con postes indicadores muy cerca uno del otro. Para llegar a Leche, sigue hacia el oeste el letrero de "Gnisis" del poste más occidental y fíjate a la derecha en un sendero que se desvía al norte, hacia Leche. El Lord Loco tiene unos cuantos seguidores leales y algunos forajidos se han sumado a su "hacienda". Protegerán a Arethan Mandas con sus vidas. Preferiría que curaran a Arethan Mandas de su locura antes que verlo asesinado. Quizá te convenga ir a Ebonheart y hablar con Llerar Mandas, el padre de Arethan.
- ahora: Lo encontrarás en la caverna de Leche. En el camino Ald'ruhn-Caldera, al oeste de Ald'ruhn, hay dos cruces señalados con postes indicadores muy cerca uno del otro. Para llegar a Leche, sigue hacia el oeste el letrero de "Gnisis" del poste más occidental y fíjate a la derecha en un sendero que se desvía al norte, hacia Leche. El Lord Loco tiene unos cuantos seguidores leales y algunos forajidos se han sumado a su "hacienda". Protegerán a Arethan Mandas con sus vidas. Preferiría que curaran a Arethan Mandas de su locura antes que verlo muerto. Quizá te convenga ir a Ebonheart y hablar con Llerar Mandas, el padre de Arethan.

**`28946242011561130834`** (topic `a nuestra causa`)
- EN: I understand Hrundi has been killed. Unfortunately, we won't be able to use him in our plans. There are still other jobs for you to take care of.
- antes: Tengo entendido que Hrundi ha muerto asesinado. Por desgracia, ya no podremos contar con él en nuestros planes. Todavía quedan otros trabajos de los que encargarte.
- ahora: Tengo entendido que mataron a Hrundi. Por desgracia, ya no podremos contar con él en nuestros planes. Todavía quedan otros trabajos de los que encargarte.

**`309242245816442169`** (topic `respaldo en el Consejo`)
- EN: Normally I would support you, but you have killed my champion, Garding. Since you did this without any provocation, I will not offer you my support. That is final.
- antes: Normalmente te respaldaría, pero has asesinado a mi campeón, Garding. Como lo hiciste sin provocación alguna, no te ofreceré mi respaldo. Es mi última palabra.
- ahora: Normalmente te respaldaría, pero has matado a mi campeón, Garding. Como lo hiciste sin provocación alguna, no te ofreceré mi respaldo. Es mi última palabra.

**`309747949112402924`** (topic `DA_Azura`)
- EN: I've killed the Golden Saint Staada, the most powerful of the daedra I found on the island.
- antes: He asesinado a la santa dorada Staada, la más poderosa de los daedra que encontré en la isla.
- ahora: He matado a la santa dorada Staada, la más poderosa de los daedra que encontré en la isla.

**`3149714342646928`** (topic `Plitinius Mero`)
- EN: I heard he had been killed. He was a dear, dear friend of mine. If I find out who was responsible, there will be retribution.
- antes: Supe que lo habían asesinado. Era un amigo muy, muy querido. Si descubro quién fue el responsable, habrá represalias.
- ahora: Supe que lo mataron. Era un amigo muy, muy querido. Si descubro quién fue el responsable, habrá represalias.

**`3186922894921516318`** (topic `IL_TraitorWarrior`)
- EN: Frald the White told me that Honthjolf, a former Knight Errant of the Order of Ebonheart, has made a pact with the Daedra worshippers of Aharnabi, which is on the far southeastern shores of Azura's coast, near the Shrine of Azura. Honthjolf is a traitor to the Order and must be killed.
- antes: Frald el Blanco me dijo que Honthjolf, antiguo caballero andante de la Orden de Ebonheart, hizo un pacto con los miembros del culto daedra de Aharnabi, en la orilla más al sureste de la Costa de Azura, cerca del Santuario de Azura. Honthjolf es un traidor a la Orden y debe ser asesinado.
- ahora: Frald el Blanco me dijo que Honthjolf, antiguo caballero andante de la Orden de Ebonheart, hizo un pacto con los miembros del culto daedra de Aharnabi, en la orilla más al sureste de la Costa de Azura, cerca del Santuario de Azura. Honthjolf es un traidor a la Orden y hay que darle muerte.

**`3192561482494731045`** (topic `A2_4_MiloGone`)
- EN: Alvela Saram gave me a key to the entrance to the Ministry of Truth. I'll need keys for other doors inside; look for them in desks. She said there's sympathy for the Dissident priests among the Ordinators, but if anyone gets killed getting her out, we'll lose that sympathy.
- antes: Alvela Saram me dio una llave de la entrada al Ministerio de la Verdad. Necesitaré llaves para las otras puertas de dentro; tengo que buscarlas en los escritorios. Dijo que entre los ordenanzas hay simpatía por los sacerdotes disidentes, pero que si alguien resulta asesinado mientras la sacamos, perderemos esa simpatía.
- ahora: Alvela Saram me dio una llave de la entrada al Ministerio de la Verdad. Necesitaré llaves para las otras puertas de dentro; tengo que buscarlas en los escritorios. Dijo que entre los ordenanzas hay simpatía por los sacerdotes disidentes, pero que si alguien muere mientras la sacamos, perderemos esa simpatía.

**`337375121742430070`** (topic `Fedris Hler`)
- EN: I've heard the man was killed. He was no fool. Whomever killed him must have been very clever.
- antes: Me dijeron que al hombre lo habían asesinado. No era ningún tonto: quien lo mató debió de ser muy listo.
- ahora: Me dijeron que al hombre lo mataron. No era ningún tonto: quien lo mató debió de ser muy listo.

**`41818302637912748`** (topic `VA_VampHunter`)
- EN: Ano Vando is dead, although I fear that Dhaunayne Aundae will not be pleased. He was not killed in the middle of the day, and perhaps was not made example of properly.
- antes: Ano Vando ha muerto, aunque me temo que Dhaunayne Aundae no quedará contenta. No murió asesinado en pleno día, así que quizá no haya servido de escarmiento para los demás.
- ahora: Ano Vando ha muerto, aunque me temo que Dhaunayne Aundae no quedará contenta. No murió en pleno día, así que quizá no haya servido de escarmiento para los demás.

**`504839681959631443`** (topic `Fedris Hler`)
- EN: I've heard that Hler was killed.
- antes: Oí que a Fedris Hler lo habían asesinado.
- ahora: Oí que a Fedris Hler lo mataron.

**`754015538380312340`** (topic `reunirte con el canónigo`)
- EN: Since you have killed one of the leaders of the Ashlander tribes, there is no possibility that you could be considered the Nerevarine of prophecy. They will not accept you. And now there is no chance that the Archcanon would wish to speak with you.
- antes: Como has asesinado a uno de los líderes de las tribus ashlander, no hay posibilidad alguna de que puedan considerarte el Nerevarine de la profecía. No te aceptarán. Y ahora tampoco hay forma de que el canónigo supremo quiera hablar contigo.
- ahora: Como has dado muerte a uno de los líderes de las tribus ashlander, no hay posibilidad alguna de que puedan considerarte el Nerevarine de la profecía. No te aceptarán. Y ahora tampoco hay forma de que el canónigo supremo quiera hablar contigo.

**`8255178241471527339`** (topic `Barenziah`)
- EN: I've been told that the great lady has been killed. This is a loss for all of Morrowind. I can't express my sadness at this occurrence.
- antes: Me dijeron que asesinaron a la gran señora. Es una pérdida para todo Morrowind. No hay palabras para expresar mi tristeza por lo ocurrido.
- ahora: Me dijeron que mataron a la gran señora. Es una pérdida para todo Morrowind. No hay palabras para expresar mi tristeza por lo ocurrido.

### Class (b), reverse: English says murder, Spanish said matar

**`1152587411060828284`** (topic `rules_redoran`)
- EN: These are the rules of House Redoran. Steal from my kin, strike my kin unprovoked, or murder my kin, and I shall be cast out and called enemy. I must not break my word of honor. I must know my place, serve my superiors, and do my duty to my House. I must respect the teachings of the Tribunal. I must defend my House, my People, and my Honor.
- antes: Estas son las reglas de la Casa Redoran. Si les robo a los míos, los ataco sin provocación o los mato, me expulsarán y me llamarán enemigo. No debo faltar a mi palabra de honor. Debo saber cuál es mi lugar, servir a mis superiores y cumplir con mi deber para con mi Casa. Debo respetar las enseñanzas del Tribunal. Debo defender mi Casa, a mi pueblo y mi honor.
- ahora: Estas son las reglas de la Casa Redoran. Si les robo a los míos, los ataco sin provocación o los asesino, me expulsarán y me llamarán enemigo. No debo faltar a mi palabra de honor. Debo saber cuál es mi lugar, servir a mis superiores y cumplir con mi deber para con mi Casa. Debo respetar las enseñanzas del Tribunal. Debo defender mi Casa, a mi pueblo y mi honor.

**`25215141482939015689`** (topic `reglas`)
- EN: Steal from your kin, strike your kin unprovoked, or murder your kin, and you shall be cast out from us and called our enemy. Do not break your word of honor. Know your place, serve your superiors, and do your duty to your House. Respect the teachings of the Tribunal. Defend your House, your People, and your Honor.
- antes: Roba a los tuyos, golpea a los tuyos sin que te provoquen o mata a los tuyos, y te expulsaremos de entre nosotros y te llamaremos nuestro enemigo. No faltes a tu palabra de honor. Conoce tu lugar, sirve a tus superiores y cumple con tu deber para con tu Casa. Respeta las enseñanzas del Tribunal. Defiende tu Casa, a tu gente y tu honor.
- ahora: Roba a los tuyos, golpea a los tuyos sin que te provoquen o asesina a los tuyos, y te expulsaremos de entre nosotros y te llamaremos nuestro enemigo. No faltes a tu palabra de honor. Conoce tu lugar, sirve a tus superiores y cumple con tu deber para con tu Casa. Respeta las enseñanzas del Tribunal. Defiende tu Casa, a tu gente y tu honor.

**`2867339301622328493`** (topic `unirte a la Casa Redoran`)
- EN: Do not steal from your kin, strike your kin unprovoked, or murder your kin. Do not break your word. Honor your superiors and do your duty to your House. Respect the teachings of the Tribunal. Defend your House, your People, and your Honor. If you fail in these things, you will be cast out. If you fail twice, you will be cast out with no chance of regaining your honor.
- antes: No robes a los tuyos, ni ataques a los tuyos sin motivo, ni mates a los tuyos. No rompas tu palabra. Honra a tus superiores y cumple con tu deber para con tu Casa. Respeta las enseñanzas del Tribunal. Defiende tu Casa, a tu Gente y tu Honor. Si fracasas en estas cosas, serás expulsado. Si fracasas por segunda vez, serás expulsado sin posibilidades de restablecer tu honor.
- ahora: No robes a los tuyos, ni ataques a los tuyos sin motivo, ni asesines a los tuyos. No rompas tu palabra. Honra a tus superiores y cumple con tu deber para con tu Casa. Respeta las enseñanzas del Tribunal. Defiende tu Casa, a tu Gente y tu Honor. Si fracasas en estas cosas, serás expulsado. Si fracasas por segunda vez, serás expulsado sin posibilidades de restablecer tu honor.

**`1422899051651327353`** (topic `Casco del Fundador`)
- EN: Like I said, get the Founder's Helm from Alvis Teri. Do whatever you must to get the helm back, but do not murder Alvis Teri, for that would shame House Redoran.
- antes: Como te dije, quítale el casco del Fundador a Alvis Teri. Haz lo que haga falta para recuperarlo, pero no lo mates: eso sería deshonrar a la Casa Redoran.
- ahora: Como te dije, quítale el casco del Fundador a Alvis Teri. Haz lo que haga falta para recuperarlo, pero no lo asesines: eso sería deshonrar a la Casa Redoran.

**`2022786072039829140`** (topic `tareas`)
- EN: Like I said, go talk to Alvis Teri at the Eight Plates in Balmora. Get the Founder's Helm back from him, but do not murder him.
- antes: Como te dije, ve a hablar con Alvis Teri en los Ocho platos de Balmora. Quítale el casco del Fundador, pero no lo mates.
- ahora: Como te dije, ve a hablar con Alvis Teri en los Ocho platos de Balmora. Quítale el casco del Fundador, pero no lo asesines.

**`27451116663095514262`** (topic `cortesía`)
- EN: You murdered Salyn Sarethi. Now the Armigers will never accept us as equals. I can't expel you over this, but I can still give you orders: Leave Ebonheart now and do not return.
- antes: Mataste a Salyn Sarethi. Ahora los Armigers nunca nos aceptarán como iguales. No puedo expulsarte por esto, pero aún puedo darte órdenes: vete de Ebonheart ahora mismo y no vuelvas.
- ahora: Asesinaste a Salyn Sarethi. Ahora los Armigers nunca nos aceptarán como iguales. No puedo expulsarte por esto, pero aún puedo darte órdenes: vete de Ebonheart ahora mismo y no vuelvas.

**`2798319645206439151`** (topic `unirte a la Casa Telvanni`)
- EN: We trust all members of House Telvanni to use their own judgement. If you steal from another Telvanni, but still live, then clearly you deserve whatever you stole. Murdering your opponents by magic or treachery is the traditional way of settling disputes. If you win, then clearly your argument has more merit. You may be expelled as in any other Great House, but most Telvanni will not care or even know about it. Does this appeal to you?
- antes: Confiamos en que todos los miembros de la Casa Telvanni usen su propio criterio. Si le robas a otro Telvanni y sobrevives, está claro que mereces lo que te llevaste. Matar a tus rivales con magia o a traición es la forma tradicional de resolver las disputas. Si ganas, está claro que tu argumento tiene más mérito. Te pueden expulsar, como en cualquier otra Gran Casa, pero a la mayoría de los Telvanni no les importará, y ni siquiera se enterarán. ¿Te atrae la idea?
- ahora: Confiamos en que todos los miembros de la Casa Telvanni usen su propio criterio. Si le robas a otro Telvanni y sobrevives, está claro que mereces lo que te llevaste. Asesinar a tus rivales con magia o a traición es la forma tradicional de resolver las disputas. Si ganas, está claro que tu argumento tiene más mérito. Te pueden expulsar, como en cualquier otra Gran Casa, pero a la mayoría de los Telvanni no les importará, y ni siquiera se enterarán. ¿Te atrae la idea?

**`1002419911754313725`** (topic `Greeting 5`)
- EN: You have slain one of the peace-loving Erabenimsun. You deserve to die. Though we have no champion to bring us justice, we still have our pride. We will not treat with you, even though you threaten to murder us, too.
- antes: Has matado a uno de los pacíficos Erabenimsun. Mereces morir. Aunque no tenemos un campeón que nos haga justicia, aún nos queda el orgullo. No trataremos contigo, aunque amenaces con matarnos a nosotros también.
- ahora: Has matado a uno de los pacíficos Erabenimsun. Mereces morir. Aunque no tenemos un campeón que nos haga justicia, aún nos queda el orgullo. No trataremos contigo, aunque amenaces con asesinarnos a nosotros también.

**`14173191683162810366`** (topic `asesinato de Processus Vitellius`)
- EN: We heard. He was a good man, and his murder should be avenged.
- antes: Ya nos enteramos. Era un buen hombre, y hay que vengar su muerte.
- ahora: Ya nos enteramos. Era un buen hombre, y hay que vengar su asesinato.

**`2138581353121119655`** (topic `HR_ClearSarethi`)
- EN: Varvur Sarethi told me that he did not murder Bralen Carvaren, but that he has been troubled with bad dreams.
- antes: Varvur Sarethi me dijo que no mató a Bralen Carvaren, pero que lo atormentan unas pesadillas.
- ahora: Varvur Sarethi me dijo que no asesinó a Bralen Carvaren, pero que lo atormentan unas pesadillas.

**`234474573173624647`** (topic `Zallay Subaddamael`)
- EN: This outcast murdered my husband. I have heard that he has taken refuge in a place called Aharasaplit on the island of Sheogorad, the large island north of Vvardenfell. You might find information about Zallay Subaddamael or Aharasaplit camp in the fishing village of Dagon Fel on Sheogorad island.
- antes: Este proscrito mató a mi esposo. He oído que se refugió en un lugar llamado Aharasaplit, en la isla de Sheogorad, la gran isla al norte de Vvardenfell. Quizá encuentres información sobre Zallay Subaddamael o el campamento Aharasaplit en Dagon Fel, el pueblo pesquero de la isla de Sheogorad.
- ahora: Este proscrito asesinó a mi esposo. He oído que se refugió en un lugar llamado Aharasaplit, en la isla de Sheogorad, la gran isla al norte de Vvardenfell. Quizá encuentres información sobre Zallay Subaddamael o el campamento Aharasaplit en Dagon Fel, el pueblo pesquero de la isla de Sheogorad.

**`2499839573515549`** (topic `Lugrub gro-Ogdum`)
- EN: I came to the mines to get fresh kwama eggs for my family. Lugrub gro-Ogdum was sleeping, and I snuck past him. When I found enough eggs, I went back the way I came, only this time Lugrub was awake. Lugrub murdered me so that no one would know he failed his duty. He dropped the broken axe he used next to my body in the water behind me.
- antes: Vine a las minas por algún huevo de kwama fresco para mi familia. Lugrub gro-Ogdum dormía y pasé a hurtadillas junto a él. Cuando encontré suficientes huevos, volví por donde había venido, solo que esta vez Lugrub estaba despierto. Lugrub me mató para que nadie supiera que faltó a su deber. Dejó caer el hacha rota que usó junto a mi cuerpo, en el agua, detrás de mí.
- ahora: Vine a las minas por algún huevo de kwama fresco para mi familia. Lugrub gro-Ogdum dormía y pasé a hurtadillas junto a él. Cuando encontré suficientes huevos, volví por donde había venido, solo que esta vez Lugrub estaba despierto. Lugrub me asesinó para que nadie supiera que faltó a su deber. Dejó caer el hacha rota que usó junto a mi cuerpo, en el agua, detrás de mí.

**`28846221251116526872`** (topic `pequeño secreto`)
- EN: So, you think House Hlaalu is just an Imperial puppet? Shows what you know. Who really runs House Hlaalu? Not the house council. Those posers do what Orvas Dren tells them. Orvas Dren is the Camonna Tong kingpin. And one day, when the time is right, Orvas Dren, the Camonna Tong, and all right-thinking Dunmer will rise up, murder you outlanders in your beds, and restore Morrowind to its ancient glory.
- antes: ¿Conque crees que la Casa Hlaalu no es más que un títere imperial? Eso demuestra lo poco que sabes. ¿Quién manda de verdad en la Casa Hlaalu? El consejo de la casa no. Esos farsantes hacen lo que les dice Orvas Dren. Orvas Dren es el capo de la Camonna Tong. Y un día, cuando llegue el momento, Orvas Dren, la Camonna Tong y todos los dunmer de bien se alzarán, matarán en sus camas a todo forastero y devolverán a Morrowind su antigua gloria.
- ahora: ¿Conque crees que la Casa Hlaalu no es más que un títere imperial? Eso demuestra lo poco que sabes. ¿Quién manda de verdad en la Casa Hlaalu? El consejo de la casa no. Esos farsantes hacen lo que les dice Orvas Dren. Orvas Dren es el capo de la Camonna Tong. Y un día, cuando llegue el momento, Orvas Dren, la Camonna Tong y todos los dunmer de bien se alzarán, asesinarán en sus camas a todo forastero y devolverán a Morrowind su antigua gloria.

**`657697982082225184`** (topic `esposo fue asesinado`)
- EN: What do you care, foreigner? You stole my land and it is as if you murdered him yourself. Get out of my house.
- antes: ¿Y a ti qué te importa, extranjero? Robaste mis tierras y es como si tú mismo lo hubieras matado. Fuera de mi casa.
- ahora: ¿Y a ti qué te importa, extranjero? Robaste mis tierras y es como si tú mismo lo hubieras asesinado. Fuera de mi casa.

**`1401011972212414346`** (topic `Hello`)
- EN: Khajiit do not murder... and get caught.
- antes: Khajiita no mata... no lo atrapan.
- ahora: Khajiita no asesina... no lo atrapan.


## Left as-is, with the reason

Borderline rows where `asesinato` stays although the English word is *kill*
or *slay*:

- **The Vivec murder mystery** (`siete víctimas`, `trabajo`, `testigos`,
  `town_Vivec`, `últimos rumores`, the journal name `Asesinatos misteriosos
  en Vivec`): seven throats slit by a stealthy killer, investigated by the
  Order of the Watch as a crime. The English calls the perpetrator `killer`
  and the deeds `killings`, but the Watch's own line says the player is to
  `execute` a criminal. This is murder in the legal sense the topic itself
  turns on; `asesino` / `asesinatos` stays. Note the Spanish already renders
  the plain verbs correctly there ("la mujer dunmer que maté", "los
  mataron"), so only the nouns are `asesin*`.
- **The Black Dart Gang** (`MS_BlackDart`, `mensaje`): Variner is ambushed
  and killed with poison darts by a criminal gang in the sewers, and his
  ghost asks the player to avenge him. `murió asesinado` stays.
- **`111491461075129000` (muerte del rey Llethan)**: "few will speak openly
  ... convinced that Llethan was killed to make way for the Helseth". The
  speaker is accusing Helseth of having Llethan murdered; the English's
  neutral verb is the caution of a frightened witness, not a claim that the
  killing was lawful.
- **`29890107001480426397` (TR_SothaSil)**: "Almalexia traveled to the
  Clockwork City to slay Sotha Sil". She killed him by stealth in his own
  city and the journal condemns her for it; `asesinar` stays.
- **`3046820477194124551` (Nerevar)**: "the power-hungry khans of the Great
  Houses slew Nerevar in secret". Treachery, and the topic id `asesino de
  Nerevar` (English `murder Nerevar`) already fixes the reading.
- **Agent nouns with no neutral Spanish counterpart**: `killer` /
  `killers` / `Child Killer` / `killer of my kin` / `I'm no killer` /
  `known as killers` (`habla conmigo`, `Greeting 2`, `Greeting 5`,
  `profecías Nerevarine`, `asuntos oscuros`, `mi ocupación`, `Nerevarine
  Erabenimsun`, `Fedris Hler`). Spanish has no neutral agent noun -- `homicida`
  is a court word and `matador` means a bullfighter -- and in every one of
  these the speaker is condemning the killing. `asesino` stays.
- **`1396224021218415248` (berserkers)**: "care only for savagery and
  murder" -> "el salvajismo y la matanza". `matanza` is the register the
  line wants (a berserker's slaughter, not a crime) and reads better than
  `el asesinato`. Left, though the English word is *murder*.
- **`378252583221720866` (complot)**: "a possible assassination plot against
  our royal person" -> "un complot para atentar contra nuestra real persona".
  Idiomatic and correct; Helseth's circumlocution survives.
- **`558735862909125090` (Arvama Rathri)**: "Murderous dog." -> "Perro
  asesino." The English adjective is *murderous*; nothing to fix.
- **`20864178043087331960` (TR_DBAttack)**: "An attempt was made on my life"
  -> "Alguien intentó asesinarme". A Dark Brotherhood assassination; correct.
- **The 12 `-slayer` weapon names** (`Iron Flameslayer` -> `Asesina de hierro
  abrasadora`, and the silver and steel rungs): pass 7 named these in run I01
  and they are item names, not law-and-honor prose. The `-slayer` family is
  worth a look in a naming pass -- `Asesina` for `-slayer` is the same
  conflation -- but renaming 12 weapon names needs a term decision and a
  prose sweep, not this run. Flagged, not touched.
- **37 whole-book records** matched only because the record is one long text
  containing both an English *kill* and a Spanish *asesin*. The books pass
  (579 units, 48 done) reads these line by line and is the right place for
  them. The one exception taken here is `bk_ravilamemorial`, a two-sentence
  museum plaque: "Ravila Neryon, killed while crusading to remove the blight"
  said `asesinada`; she died of the blight on a Temple crusade, so it is now
  `muerta`.

## Judgment call I could not settle from the English

**The `-slayer` weapon family (recommendation: rename, in a later naming
pass).** `Iron Flameslayer`, `Shardslayer`, `Sparkslayer`, `Viperslayer` and
their silver and steel rungs are all `Asesina de ...` in Spanish. `-slayer`
in English is the heroic word for a killer of monsters (dragonslayer,
giant-slayer), the opposite pole from *murderer*; the enchantments confirm it
(they are anti-creature weapons). The Spanish should be a matador-of word
(`Mataserpientes`, `Matachispas` on the Matalobos pattern already decided for
Wolfsbane, DECISIONS 38 and GUIDELINES "Coined names"). **Rejected: renaming
them here.** It needs a `-slayer` term entry, one decision covering all 12
names plus any prose that quotes them, and it belongs with the naming work,
not with a dialogue sweep. Nothing in this run depends on it.

## Draft DECISIONS entry

### 188. "killing" is not "asesinato"

**Context.** Run 21 deferred a note that the Redoran, Hlaalu and Temple lines
about law and honor rendered plain English *killing* as `asesinato`. A sweep
of `tmp/aligned.tsv` found the conflation was general: 224 rows said
`asesin*` where the English said no *murder*, and 34 said `matar` where the
English said *murder*. The English is careful about the difference, and the
game's law turns on it: the player kills Bolvyn Venim in a legal duel, the
Morag Tong kills under a writ for honorable execution, the Redoran rules
forbid murdering a kinsman but not fighting one, and a Redoran councilor says
"I do not care if it was a fair fight or foul" in the same breath as
"You have killed".

**Decision.** *Murder* and *assassin\** are `asesinato` / `asesinar` /
`asesino`. Plain *kill*, *killed*, *slay*, *slain* is `matar` in the plain
register, `dar muerte` in the formal one (councilors, priests, the writ
journals), and `murió` / `muerto a manos de` where the English is passive and
the agent is incidental. A Morag Tong writ killing is an execution, never an
`asesinato`. Where the English word is *kill* but the narrated deed is plainly
a criminal murder -- the Vivec seven-victims quest, the Black Dart Gang, the
murder of Nerevar, Almalexia's killing of Sotha Sil, Llethan's death --
`asesinato` stays: the register, not the dictionary, decides. Agent nouns are
an exception in the other direction: Spanish has no neutral counterpart to
*killer*, so `asesino` renders it wherever the speaker is condemning the
killing. 92 strings rewritten, 153 fields across 68 files.

**Rejected.** (1) Rendering every *kill* as `matar` mechanically: it would
have flattened the Vivec murder mystery and the Nerevar betrayal in the other
direction, and Spanish `matar` in "vengar su muerte" is weaker than what those
lines carry. (2) Renaming the topic ids that encode the old reading
(`Drerel fue asesinado`, `asesinado por los de tu clase`, `alguien
asesinado`): a topic rename rewrites every line that links it and is a
separate piece of work; the ids stay verbatim and the lines that carry them
stay in class (a). (3) Renaming the 12 `-slayer` weapon names in this run
(see the judgment call above).

**Consequences.** `matar` / `dar muerte` / `morir` is the default for the
English's neutral verbs; a reviewer who sees `asesinato` for a plain *kill*
should read the surrounding English before accepting it. The Morag Tong writ
journals now read "Le di muerte a X conforme al mandato de ejecución
honorable", first person like the rest of the entry. The three topic ids above
remain the one place the tree still says `asesinado` for `killed`.

**Status.** Done. Checks all passed.
