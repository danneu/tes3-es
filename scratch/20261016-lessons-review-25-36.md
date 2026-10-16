# 36 Lessons, sermons 25-36: meaning review (read-only)

Date: 2026-10-16. Source: `src/Espanol - Morrowind/28_Book.json`, English from
`tmp/en/Morrowind.json`. Each sermon was read whole, sentence by sentence, against
its English. Scope: meaning only (DECISIONS 158 register kept: obscure English
stays obscure; style, calque and word order not flagged unless the sense is wrong).
Already fixed by DECISIONS 336 and not re-flagged: sermon 32 "no es una ilusión",
sermon 26 "demonios de la letanía". The English typo "AMLSIVI" in sermon 36 stays
(DECISIONS 313(3), 314(3)).

Every "Current" span was checked against the record's decoded `text`: "record" is
its count there (must be 1), "file" its count in the raw JSON file, which is what an
editor's exact match sees. Spans do not cross a `<BR>`.

These records are in `variety-keep.txt`, not `spell-nofix.txt`, so `just spell`
checks the proposals once applied. The coinage "hiperoculares" (25.7) may need
`spell-allow.txt` or another wording.

Recurring terms kept as they are: adalid (Hortator), ALMSIVI, Ambiciosos (Grabbers),
Lugar Adyacente, Casa Provisional, Forma de Agua (Water Face; "Face" would be
"Rostro", but the five volumes agree, so it is a term question, not flagged here),
Tantán Maldito (Doom Drum), Receso del Dragón, Dualidad Hendida, el asiento de la
misericordia, Cuchilla del Oeste (the region), Baluarte del Lamento, andadura
(walking way/path), Muatra, Trino, Cuchillo de Ethos, the vosotros/vos forms
of entry 158 ("Dejad", "Caminad", "vuestra voluntad").

Noted, not counted: sermon 28 calls the dome-head demon "demonio con cabeza de
bóveda" where sermon 26 says "demonio de cabeza de cúpula" (the 28.1 proposal
aligns it). Sermon 32 uses "Velothianos" where other volumes say "Velothi".

## Counts

| Sermon | Record | Errors | Unclear | Mechanical |
|---|---|---|---|---|
| 25 | `bookskill_armorer4` | 14 | 3 | 0 |
| 26 | `bookskill_sneak5` | 7 | 0 | 0 |
| 27 | `bookskill_speechcraft5` | 6 | 0 | 2 |
| 28 | `bookskill_light armor5` | 10 | 0 | 0 |
| 29 | `bookskill_armorer5` | 7 | 1 | 0 |
| 30 | `bookskill_short blade5` | 10 | 1 | 1 |
| 31 | `bookskill_athletics5` | 9 | 2 | 2 |
| 32 | `bookskill_block5` | 10 | 0 | 2 |
| 33 | `bookskill_medium armor5` | 8 | 0 | 1 |
| 34 | `bookskill_unarmored5` | 7 | 0 | 1 |
| 35 | `bookskill_spear5` | 16 | 3 | 1 |
| 36 | `bookskill_mysticism4` | 7 | 1 | 2 |
| total | | 111 | 11 | 12 |

## Sermon 25 (`bookskill_armorer4`): 14 errors, 3 unclear, 0 mechanical

### 25.1 Error

- English: All cities are born of solid light.
- Current: `Todas las ciudades son creadas con luz consistente.` (record: 1, file: 1)
- Proposed: `Todas las ciudades nacen de luz sólida.`
- Why: "born of" lost; "consistente" reads as consistent or thick, not solid.

### 25.2 Error

- English: skin stretched painfully thin on bird's bones
- Current: `en los huesos del pájaro` (record: 1, file: 1)
- Proposed: `sobre huesos de pájaro`
- Why: Not a particular bird's bones: bird-like bones.

### 25.3 Error

- English: their red and yellow ends like razors in the sun
- Current: `su rojo y amarillo acaban como cuchillas en el sol` (record: 1, file: 1)
- Proposed: `sus puntas rojas y amarillas como navajas al sol`
- Why: "ends" is the noun (wing tips), read as the verb "acaban".

### 25.4 Error

- English: the awe too much to bear
- Current: `el miedo demasiado como para aguantarlo` (record: 1, file: 1)
- Proposed: `el sobrecogimiento demasiado grande para soportarlo`
- Why: awe is reverent wonder, not fear.

### 25.5 Error

- English: Cities from foreign countries put their denizens to sleep and walk to the star-wounded East to pay homage to me.
- Current: `y caminar hacia la estrella herida del Este` (record: 1, file: 1)
- Proposed: `y caminan hacia el Este herido por la estrella`
- Why: The cities walk (finite verb lost to an infinitive), and the East is wounded by a star, not "the wounded star of the East". The other sermon that has "star-wounded East" already says "del Este herido por la estrella".

### 25.6 UNCLEAR

- English: bows before Vivec the city, me it together.
- Current: `todo yo junto` (record: 1, file: 1)
- Proposed: `yo y ella juntos`
- Why: "me it together" = I and it (the city) together; "todo yo junto" drops "it". Recommend the proposal; "ella" is la ciudad.

### 25.7 Error

- English: Hyper eyed signposts along my traffic arm, soon to be an inner sea.
- Current: `Grandes indicadores mirados por el brazo del tráfico` (record: 1, file: 1)
- Proposed: `Indicadores hiperoculares a lo largo de mi brazo de tráfico`
- Why: "Hyper eyed" became "Grandes"; "mirados por" (looked at by) is invented; "my" lost.

### 25.8 Error

- English: My body is crawling with all gathered to see me rising up like a monolithic instrument of pleasure.
- Current: `Mi cuerpo está avanzando con todo recabado para verme elevarme` (record: 1, file: 1)
- Proposed: `Mi cuerpo hormiguea de todos los reunidos para verme alzarme`
- Why: "crawling with" = teeming with; "all gathered" = everyone gathered.

### 25.9 Error

- English: as they roam over and through and add to me.
- Current: `mientras discurren sobre y a través y añadidas a mí` (record: 1, file: 1)
- Proposed: `mientras discurren por encima y a través y se añaden a mí`
- Why: "add to me" is a verb with "they" as subject; "añadidas" is a stray participle.

### 25.10 Error

- English: the stride-heat of the market where I am traded for
- Current: `el calor progresivo del mercado` (record: 1, file: 1)
- Proposed: `el calor de los pasos del mercado`
- Why: "stride" (step) read as progress.

### 25.11 UNCLEAR

- English: yell of the children hear them play
- Current: `los gritos de los niños les oye jugar` (record: 1, file: 1)
- Proposed: `los gritos de los niños, oídlos jugar`
- Why: "hear them play" reads best as an aside to the reader, like "Walk across the lips of God" ("Caminad"); "les oye" makes it a third person who hears, with leísmo. Recommend the vosotros imperative.

### 25.12 Error

- English: Soon I am a million-eyed insect dreaming.
- Current: `Pronto soy un insecto durmiente de un millón de ojos.` (record: 1, file: 1)
- Proposed: `Pronto soy un insecto de un millón de ojos que sueña.`
- Why: dreaming, not sleeping.

### 25.13 Error

- English: Red-sparking war trumpets sound like cattle in the ribcage of shuffling transit.
- Current: `Las chispas rojas de las trompetas de guerra suenan como ganado aprisionado por el confuso tránsito.` (record: 1, file: 1)
- Proposed: `Las trompetas de guerra de chispas rojas suenan como ganado en la caja torácica del tránsito que arrastra los pies.`
- Why: Subject moved from the trumpets to the sparks; "in the ribcage" became "aprisionado"; "shuffling" became "confuso".

### 25.14 Error

- English: I flood over into the hills, houses rising like a rash, and I never scratch.
- Current: `Me inundo en las colinas, las casas se alzan como un salpullido, y nunca me araño.` (record: 1, file: 1)
- Proposed: `Me desbordo hacia las colinas, las casas se alzan como un salpullido, y nunca me rasco.`
- Why: "flood over into" = overflow into; scratching a rash is "rascarse", not "arañarse" (to claw oneself).

### 25.15 Error

- English: running river language giggling with footfalls
- Current: `lenguaje fluyente riéndose` (record: 1, file: 1)
- Proposed: `lenguaje de río que corre, riéndose`
- Why: "river" lost.

### 25.16 Error

- English: I am made of wire and string and mortar
- Current: `Estoy hecho de hilo y cuerda y argamasa` (record: 1, file: 1)
- Proposed: `Estoy hecho de alambre y cordel y argamasa`
- Why: wire is "alambre"; "hilo" is thread.

### 25.17 UNCLEAR

- English: and I accede my own precedent, world without am.
- Current: `tengo acceso a mi propio precedente` (record: 1, file: 1)
- Proposed: `accedo a mi propio precedente`
- Why: "accede" is not "access". It may be a play on "exceed"; "acceder" keeps the obscure word without choosing. Recommend the proposal.

## Sermon 26 (`bookskill_sneak5`): 7 errors, 0 unclear, 0 mechanical

### 26.1 Error

- English: where the Emperor Parasols grow wild.
- Current: `donde el Emperador Parasoles crecía salvaje` (record: 1, file: 1)
- Proposed: `donde los Parasoles del emperador crecen silvestres`
- Why: A plant (giant mushroom), plural and present. Sermon 2 says "un Parasol del emperador".

### 26.2 Error

- English: but radiated a tenuous sense-fabric so that the wizards would seek him out.
- Current: `de manera que los magos lo estuviesen esperando` (record: 1, file: 1)
- Proposed: `de manera que los magos lo buscaran`
- Why: "seek him out" is not "wait for him".

### 26.3 Error

- English: Before long the invisible one was among the libraries of the east
- Current: `entre las librerías del este` (record: 1, file: 1)
- Proposed: `entre las bibliotecas del este`
- Why: False friend: "librería" is a bookshop.

### 26.4 Error

- English: feeding the essential words ... to his walking dwarf and then running when the magic would fail.
- Current: `y entonces correr cuando la magia fallase` (record: 1, file: 1)
- Proposed: `y huyendo luego cuando la magia fallaba`
- Why: The infinitive breaks the clause; "running" here is running away.

### 26.5 Error

- English: So of course a giant bug appeared, with the greatest eastern wizard inside it.
- Current: `con los mejores magos del este en su interior` (record: 1, file: 1)
- Proposed: `con el mayor mago del este en su interior`
- Why: One wizard (the next sentence says "Él"), and "greatest" is power, not quality.

### 26.6 Error

- English: Colors bent into the earth.
- Current: `Los colores se adaptaron a la tierra.` (record: 1, file: 1)
- Proposed: `Los colores se doblaron hacia dentro de la tierra.`
- Why: "bent" read as adapted.

### 26.7 Error

- English: Of the eight monsters, this is the most confusing.
- Current: `este es el más turbador` (record: 1, file: 1)
- Proposed: `este es el más desconcertante`
- Why: confusing, not disturbing.

## Sermon 27 (`bookskill_speechcraft5`): 6 errors, 0 unclear, 2 mechanical

### 27.1 Error

- English: The efforts of madmen are a society of itself, but only if they are written.
- Current: `poder solo si están escritos` (record: 1, file: 1)
- Proposed: `pero solo si están escritos`
- Why: Typo "poder" for "pero" breaks the condition.

### 27.2 Error

- English: is the illusion of the vocal or the middle realms of thought, by which I mean the constructed.
- Current: `por los cuales trato de decir lo construido` (record: 1, file: 1)
- Proposed: `con lo cual me refiero a lo construido`
- Why: "I mean" is not "I try to say".

### 27.3 Error

- English: The truest body of work is made up of silence: as in the silence that results from no reference.
- Current: `pues en el silencio es donde resulta de ninguna referencia` (record: 1, file: 1)
- Proposed: `como en el silencio que resulta de ninguna referencia`
- Why: "as in" (for example) became "pues" (because), and the relative clause is broken.

### 27.4 Error

- English: By the word I mean the dead.
- Current: `Por la palabra sugiero la muerte.` (record: 1, file: 1)
- Proposed: `Por la palabra me refiero a lo muerto.`
- Why: "I mean" is not "I suggest", and "the dead" is not "death". "lo muerto" keeps both readings (dead people, the dead thing); "los muertos" is the literal alternative.

### 27.5 Error

- English: It is the dusty tongue, which is to say the given chart that most take as a story that is complete.
- Current: `lo que es decir del diagrama dado que la mayoría lo toman como una historia que está completa` (record: 1, file: 1)
- Proposed: `es decir, la carta dada que la mayoría toma por una historia completa`
- Why: "del" breaks the apposition (the tongue IS the chart); agreement "la mayoría lo toman".

### 27.6 Error

- English: No word is true until it is eaten.
- Current: `hasta que se ha comido` (record: 1, file: 1)
- Proposed: `hasta que es comida`
- Why: "se ha comido" reads "until it has eaten".

### 27.7 Mechanical (not counted)

- English: The third walking path explores hysteria
- Current: `El tercera andadura` (record: 1, file: 1)
- Proposed: `La tercera andadura`
- Why: Gender typo.

### 27.8 Mechanical (not counted)

- English: impossible to attack
- Current: `es imposible atacarle` (record: 1, file: 1)
- Proposed: `es imposible atacarlo`
- Why: Leísmo (the realm, a thing).

## Sermon 28 (`bookskill_light armor5`): 10 errors, 0 unclear, 0 mechanical

### 28.1 Error

- English: Then Vivec left Seht to look after the dome-head demon
- Current: `Entonces Vivec dejó a ocuparse del demonio con cabeza de bóveda` (record: 1, file: 1)
- Proposed: `Entonces Vivec dejó a Seht al cuidado del demonio de cabeza de cúpula`
- Why: Seht is missing. Sermon 26 calls the same monster "demonio de cabeza de cúpula"; the proposal aligns.

### 28.2 Error

- English: sword across the crust
- Current: `espada a través del caparazón` (record: 1, file: 1)
- Proposed: `espada sobre la corteza`
- Why: The crust is the ground the battle split (it created the West Gash), not a shell.

### 28.3 Error

- English: the snapping of his monster child's splintered legs
- Current: `del chico monstruo` (record: 1, file: 1)
- Proposed: `de su hijo monstruo`
- Why: Vivec's monster child (the Ruddy Man came from his spawn), not "the monster boy".

### 28.4 Error

- English: Vivec took the shell of The Ruddy Man to the dreughs that had modified his mother.
- Current: `Vivec tomó el caparazón de El Hombre Rubicundo para los dreughs que había modificado su madre.` (record: 1, file: 1)
- Proposed: `Vivec llevó el caparazón de El Hombre Rubicundo a los dreughs que habían modificado a su madre.`
- Why: Subject and object reversed: the dreughs modified the mother, not the mother the dreughs. "took ... to" is carried to them.

### 28.5 Error

- English: the dreughs had imbued the living armor with mythic inflexibility.
- Current: `con mística inflexibilidad` (record: 1, file: 1)
- Proposed: `con mítica inflexibilidad`
- Why: mythic, not mystic.

### 28.6 Error

- English: It molted soon after skill-draping the shaman and stretched his bones to the five corners.
- Current: `Mudó poco después de esconder la habilidad del chamán` (record: 1, file: 1)
- Proposed: `Mudó poco después de revestir de destreza al chamán`
- Why: "skill-draping" = draping the shaman in skill (it made wearers mighty killers); "esconder" is invented.

### 28.7 Error

- English: a series of flourishes by two supra numerates
- Current: `una serie de florecientes formada por dos supra numerantes` (record: 1, file: 1)
- Proposed: `una serie de florituras a cargo de dos supra numerantes`
- Why: "flourishes" is a noun (florid gestures); "florecientes" is an adjective.

### 28.8 Error

- English: the carcasses of the now-useless numbers between twelve and thirteen.
- Current: `los entonces inservibles números` (record: 1, file: 1)
- Proposed: `los ahora inservibles números`
- Why: now-useless, not then-useless.

### 28.9 Error

- English: After the ceremonial etchings were drawn into hardening resin
- Current: `Después de los grabados al aguafuerte ceremoniales fueron metidos en resina endurecedora` (record: 1, file: 1)
- Proposed: `Después de que los grabados al aguafuerte ceremoniales fueron trazados en la resina que se endurecía`
- Why: Clause broken ("Después de ... fueron"); "drawn" is traced, not put in; the resin is hardening, not a hardener.

### 28.10 Error

- English: equations whose solutions were to be found in the mouth of the Chimer inside
- Current: `en la boca de dentro del chimer` (record: 1, file: 1)
- Proposed: `en la boca del chimer de dentro`
- Why: "inside" modifies the Chimer (the sage inside the shell), not the mouth.

## Sermon 29 (`bookskill_armorer5`): 7 errors, 1 unclear, 0 mechanical

### 29.1 Error

- English: 24. The Star Wound.
- Current: `La Estrella Herida.` (record: 1, file: 1)
- Proposed: `La Herida de la Estrella.`
- Why: A wound (made by a star), not a wounded star; see sermon 25's "star-wounded East".

### 29.2 Error

- English: 26. The Rogue Plane.
- Current: `El Plano Tunante.` (record: 1, file: 1)
- Proposed: `El Plano Errante.`
- Why: rogue = stray, errant (a rogue plane), not a rascal.

### 29.3 Error

- English: 28. The Drowned Lamp.
- Current: `La Lámpara Apagada.` (record: 1, file: 1)
- Proposed: `La Lámpara Ahogada.`
- Why: drowned, not put out.

### 29.4 Error

- English: 29. The Captive Sage.
- Current: `El Vidente Cautivo.` (record: 1, file: 1)
- Proposed: `El Sabio Cautivo.`
- Why: sage, not seer; sermon 27 renders "sage" as "sabio".

### 29.5 Error

- English: 31. The Listening Frame.
- Current: `El Pabellón Auditivo.` (record: 1, file: 1)
- Proposed: `El Marco que Escucha.`
- Why: "pabellón auditivo" is the outer ear, a reading the English does not make.

### 29.6 UNCLEAR

- English: 35. The Prison-Shirt.
- Current: `La Camisa de Fuerza.` (record: 1, file: 1)
- Proposed: `La Camisa-Prisión.`
- Why: "camisa de fuerza" is a straitjacket, a narrower and anachronistic image. Recommend the literal compound.

### 29.7 Error

- English: They hang onto the Aurbis as the last nostalgia of their godhood.
- Current: `Cuelgan sobre el Aurbis como la pasada nostalgia de su divinidad.` (record: 1, file: 1)
- Proposed: `Se aferran al Aurbis como la última nostalgia de su divinidad.`
- Why: "hang onto" = cling to; "last" is not "past".

### 29.8 Error

- English: To be affixed to a symbol is too, too certain.
- Current: `Para ser fijado a un símbolo es también, igualmente cierto.` (record: 1, file: 1)
- Proposed: `Estar fijado a un símbolo es demasiado, demasiado cierto.`
- Why: "too, too" is excess, read as "also"; "Para ser" is a calque that breaks the subject.

## Sermon 30 (`bookskill_short blade5`): 10 errors, 1 unclear, 1 mechanical

### 30.1 Error

- English: killing a mystic that asked about higher order.
- Current: `matando a un místico que pedía un rango superior` (record: 1, file: 1)
- Proposed: `matando a un místico que preguntó por el orden superior`
- Why: He asked about a higher order (of things), he did not ask for promotion.

### 30.2 Error

- English: a bare urge of power, an esoteric wind nerve tuned to the frequency of huddled masses.
- Current: `un viento esotérico y agitado` (record: 1, file: 1)
- Proposed: `un nervio de viento esotérico`
- Why: "nerve" lost; "agitado" invented.

### 30.3 Error

- English: finding in the minds of the settled a veiled astrology
- Current: `en las mentes de lo colonizado` (record: 1, file: 1)
- Proposed: `en las mentes de los asentados`
- Why: "the settled" = settled people, not the colonized.

### 30.4 Error

- English: and this resonance made its head swim.
- Current: `y esta resonancia hizo nadar su cabeza` (record: 1, file: 1)
- Proposed: `y esta resonancia le hizo dar vueltas la cabeza`
- Why: Idiom read literally: "made its head swim" = made it dizzy.

### 30.5 Error

- English: Ha-Note moved sideways into the Adjacent Place, growing and unbeknownst.
- Current: `creciendo e inconsciente` (record: 1, file: 1)
- Proposed: `creciendo sin que nadie lo supiera`
- Why: unbeknownst = unknown to others, not unconscious.

### 30.6 Error

- English: Above the vocal, it trembled with new emotions
- Current: `Sobre el trozo cantado` (record: 1, file: 1)
- Proposed: `Por encima del verbo`
- Why: "the vocal" is sermon 27's term ("la ilusión del verbo", "os desprendéis del verbo"); "trozo cantado" is a sung passage.

### 30.7 Error

- English: absorbing more than the thirty known to exist in the middle world.
- Current: `absorbiendo más de los treinta conocidos para materializarse en el mundo medio` (record: 1, file: 1)
- Proposed: `absorbiendo más de las treinta que se sabe que existen en el mundo medio`
- Why: "known to exist" is not "known in order to materialize"; the thirty are emotions (feminine).

### 30.8 Error

- English: Under this reason did the issue of Vehk slide into our realm, drawn by our coveting, hidden in loss.
- Current: `Por esta razón hicieron deslizarse en nuestro reino el asunto de Vehk empujado por nuestra codicia, escondido en la pérdida.` (record: 1, file: 1)
- Proposed: `Por esta razón se deslizó en nuestro reino la progenie de Vehk, atraída por nuestra codicia, escondida en la pérdida.`
- Why: "issue" = offspring (Ha-Note is Vehk's child), not "matter"; "drawn" = attracted, not pushed; the invented "hicieron" adds an agent.

### 30.9 Error

- English: Now many years had passed in Resdaynia
- Current: `Ahora muchos años han pasado en Resdaynia` (record: 1, file: 1)
- Proposed: `Ya habían pasado muchos años en Resdaynia`
- Why: Past perfect, not present perfect: the narrative is in the past.

### 30.10 Error

- English: We are from the place of the more-than-known emotions
- Current: `del lugar de las emociones más que conocidas` (record: 1, file: 1)
- Proposed: `del lugar de las emociones más allá de lo conocido`
- Why: "más que conocidas" is an idiom for "very well known", the opposite.

### 30.11 UNCLEAR

- English: Either we ask you to correct our error of culture, or merely take yours by dint of force.
- Current: `Te pedimos que corrijas nuestro error de cultura, o simplemente tomaremos la tuya por medio de la fuerza.` (record: 1, file: 1)
- Proposed: `O te pedimos que corrijas nuestro error de cultura, o simplemente tomamos la tuya por la fuerza.`
- Why: The English lists two options ("Two things we came for"); the Spanish makes an ultimatum. Recommend the proposal.

### 30.12 Mechanical (not counted)

- English: This thing is gone.
- Current: `Esta cosa es ha ido.` (record: 1, file: 1)
- Proposed: `Esta cosa se ha ido.`
- Why: Typo.

## Sermon 31 (`bookskill_athletics5`): 9 errors, 2 unclear, 2 mechanical

### 31.1 Error

- English: almost ready to make war on the rulers of Veloth.
- Current: `iniciar la guerra con los gobernadores de Veloth` (record: 1, file: 1)
- Proposed: `hacer la guerra a los gobernantes de Veloth`
- Why: rulers, not governors (an office); "con" can read as "alongside".

### 31.2 Error

- English: the first saint of the Triune way.
- Current: `el primer santo del Trino.` (record: 1, file: 1)
- Proposed: `el primer santo de la vía del Trino.`
- Why: "way" lost: he is a saint of the faith, not of the god.

### 31.3 Error

- English: and so took a respite from trying to find them.
- Current: `y así se tomó un respiro para tratar de encontrarlos` (record: 1, file: 1)
- Proposed: `y así se tomó un respiro de su búsqueda`
- Why: Reversed: he rested from searching, not paused in order to search.

### 31.4 Error

- English: I love him still, though he grows cold.
- Current: `Aún le amo, aunque aumenta su enfermedad.` (record: 1, file: 1)
- Proposed: `Aún lo amo, aunque se vuelve frío.`
- Why: "grows cold" (distant) read as illness; leísmo fixed with it.

### 31.5 Error

- English: minor monsters stirred up by the Dwemer
- Current: `monstruos menores seducidos por los dwemer` (record: 1, file: 1)
- Proposed: `monstruos menores azuzados por los dwemer`
- Why: stirred up = roused, incited; not seduced.

### 31.6 Error

- English: as they worked on their brass siege machines.
- Current: `sus máquinas de asedio metálicas` (record: 1, file: 1)
- Proposed: `sus máquinas de asedio de latón`
- Why: brass lost; sermon 36 has "Hombres de latón".

### 31.7 Error

- English: he had to take another feather from the Big Moon, further rendering it dead.
- Current: `además de darle muerte` (record: 1, file: 1)
- Proposed: `dejándola aún más muerta`
- Why: "further rendering it dead" = making it more dead (the moon is already dead), not "and also killing it".

### 31.8 Error

- English: and let some die in the ash from the striking.
- Current: `dejad que algunos mueran en la refriega` (record: 1, file: 1)
- Proposed: `dejad que algunos mueran en la ceniza de los golpes`
- Why: "in the ash from the striking" lost.

### 31.9 Error

- English: and I am the mangling messiah.
- Current: `soy el magullante mesías` (record: 1, file: 1)
- Proposed: `soy el mesías destrozador`
- Why: mangling = mutilating, not bruising.

### 31.10 UNCLEAR

- English: Afterwards, I dared to take on the sacred fire
- Current: `me atreví a enfrentarme al fuego sagrado` (record: 1, file: 1)
- Proposed: `me atreví a tomar sobre mí el fuego sagrado`
- Why: "take on" = confront, or assume. The sermon's context (Vivec as god, "the partaker of the Doom Drum") favours assume. Recommend the proposal.

### 31.11 UNCLEAR

- English: because, if an hour is golden, then immortal I am a secret code.
- Current: `entonces soy un código secreto inmortal` (record: 1, file: 1)
- Proposed: `entonces, inmortal, soy un código secreto`
- Why: "immortal" stands before "I" in the English and most likely describes Vivec, not the code. Recommend the proposal.

### 31.12 Mechanical (not counted)

- English: Let those that find him find him murdered
- Current: `Dejad que aquellos que le encuentran que le encuentren asesinado` (record: 1, file: 1)
- Proposed: `Dejad que aquellos que lo encuentren lo encuentren asesinado`
- Why: Doubled "que" and leísmo.

### 31.13 Mechanical (not counted)

- English: all those that dwell in the middle world
- Current: `aquellos que morar en el mundo medio` (record: 1, file: 1)
- Proposed: `aquellos que moran en el mundo medio`
- Why: Infinitive typo.

## Sermon 32 (`bookskill_block5`): 10 errors, 0 unclear, 2 mechanical

### 32.1 Error

- English: To be made of dirt is to be treated as such by your jailers.
- Current: `Estar hecho de mugre` (record: 1, file: 1)
- Proposed: `Estar hecho de tierra`
- Why: dirt here is earth (the mortal body), not grime.

### 32.2 Error

- English: Why do you think they escaped the compromise?
- Current: `¿Por qué crees que huyeron del compromiso?` (record: 1, file: 1)
- Proposed: `¿Por qué crees que escaparon de las concesiones?`
- Why: False friend; DECISIONS 313(10) settles "compromise" as "concesiones". If the owner reads "the compromise" as one particular pact, "del pacto" is the alternative.

### 32.3 Error

- English: My brooding has brought this on.
- Current: `Mis cavilaciones han puesto esto en funcionamiento.` (record: 1, file: 1)
- Proposed: `Mis cavilaciones han traído esto.`
- Why: "brought this on" = caused it; "poner en funcionamiento" is to switch on a machine.

### 32.4 Error

- English: How else to show yourselves people of the exodus into the vital: pain?
- Current: `¿Cuánto más para mostrar a vuestro propio pueblo del éxodo en lo sustancial; el dolor?` (record: 1, file: 1)
- Proposed: `¿De qué otro modo mostraros como pueblo del éxodo hacia lo vital: el dolor?`
- Why: "How else" read as "how much more"; "show yourselves [as] people" read as "show your own people"; the colon became a semicolon.

### 32.5 Error

- English: The sage who is not an anvil: a conventional sentence and nothing more.
- Current: `El vidente que no es un yunque` (record: 1, file: 1)
- Proposed: `El sabio que no es un yunque`
- Why: sage, not seer (cf. sermon 27's "El sabio que suprime").

### 32.6 Error

- English: By which I mean dead, the fourth walking way.
- Current: `Por la cual me refiero a la muerte` (record: 1, file: 1)
- Proposed: `Con lo cual quiero decir muerta`
- Why: "dead" is the adjective describing the sentence ("frase"), not "death".

### 32.7 Error

- English: A proper comprehension of the virtues: stage-managed and to be murdered.
- Current: `dirigido en fases y ser asesinado` (record: 1, file: 1)
- Proposed: `escenificada y destinada a ser asesinada`
- Why: stage-managed = staged, not "directed in phases"; agreement with "comprensión".

### 32.8 Error

- English: rejoice as a hostage released from drumming torment but that savors his wound.
- Current: `pero que lame sus heridas` (record: 1, file: 1)
- Proposed: `pero que saborea su herida`
- Why: "savors" (relishes), not "licks": "lamerse las heridas" is an idiom for recovering, the opposite sense.

### 32.9 Error

- English: The drum breaks and you find it to be a nest of hornets, which is to say: your sleep is over.
- Current: `El tambor rompe y crees que es un panal de avispones, lo que es decir: tu sueño se ha ido.` (record: 1, file: 1)
- Proposed: `El tambor se rompe y descubres que es un nido de avispones, es decir: tu sueño ha terminado.`
- Why: "find it to be" is discovery, not belief; "rompe" without "se" is transitive.

### 32.10 Error

- English: The suspicious is spectacle and the lie is only a theoretical inspiration.
- Current: `El receloso es espectáculo y el mentiroso es solo una inspiración teorética.` (record: 1, file: 1)
- Proposed: `Lo sospechoso es espectáculo y la mentira es solo una inspiración teórica.`
- Why: "the lie", not "the liar"; "the suspicious" is the suspect thing, not a wary person.

### 32.11 Mechanical (not counted)

- English: Remember that Boethiah asked you to become the color of bruise.
- Current: `que os convirtieses` (record: 1, file: 1)
- Proposed: `que os convirtierais`
- Why: Person agreement (os ... tú).

### 32.12 Mechanical (not counted)

- English: Eighth:
- Current: `Ocho:` (record: 1, file: 1)
- Proposed: `Octavo:`
- Why: Ordinal, as Primero ... Séptimo.

## Sermon 33 (`bookskill_medium armor5`): 8 errors, 0 unclear, 1 mechanical

### 33.1 Error

- English: creating the scripture of the pounding light
- Current: `la sagrada escritura de la luz irrefutable` (record: 1, file: 1)
- Proposed: `la sagrada escritura de la luz martilleante`
- Why: pounding = hammering (sermon 31-32's mace), not irrefutable.

### 33.2 Error

- English: was thrown out of the Pomegranate Banquet by a member of the Sweeps
- Current: `fue apartado del Banquete de las Granadas` (record: 1, file: 1)
- Proposed: `fue arrojado fuera del Banquete de las Granadas`
- Why: thrown out (it then flies from his hand), not set aside.

### 33.3 Error

- English: The Sweep did not take it for the monster that it was
- Current: `El Deshollinador no pensó lo que era el monstruo` (record: 1, file: 1)
- Proposed: `El Deshollinador no lo tomó por el monstruo que era`
- Why: Garbled: he did not recognize it as a monster.

### 33.4 Error

- English: to shave Lie Rock asunder by the named axe.
- Current: `con la denominada hacha` (record: 1, file: 1)
- Proposed: `con el hacha nombrada`
- Why: "the named axe" = the axe that bears a name; "la denominada" means "the so-called".

### 33.5 Error

- English: and gave him red sight by which to find Lie Rock
- Current: `le otorgaron visión infrarroja` (record: 1, file: 1)
- Proposed: `le otorgaron la vista roja`
- Why: "infrarroja" is an invented, anachronistic gloss.

### 33.6 Error

- English: come down out of the sky hole like a toll-road of hell.
- Current: `caer del cielo como` (record: 1, file: 1)
- Proposed: `caer del agujero del cielo como`
- Why: "sky hole" lost.

### 33.7 Error

- English: But Vivec merely raised his hand
- Current: `levantó sus manos` (record: 1, file: 1)
- Proposed: `levantó la mano`
- Why: one hand.

### 33.8 Error

- English: he saw the frozen comet above his lord's city. He asked whether or not Vivec wanted it removed. ... I shall keep it there
- Current: `vio el cuerpo celestial sobre` (record: 1, file: 1)
- Proposed: `vio el cometa paralizado sobre`
- Why: "frozen comet" lost ("paralizó" already renders "froze"). With "cometa" masculine, also change "que la quitasen" to "que lo quitasen" and "La mantendré allí" to "Lo mantendré allí" (both unique in the record); "lo" also fits Roca Farsante, which the record already takes as masculine ("le encontró").

### 33.9 Mechanical (not counted)

- English: if the love of the people of this city for me ever disappear
- Current: `a mi alguna vez` (record: 1, file: 1)
- Proposed: `a mí alguna vez`
- Why: Missing accent.

## Sermon 34 (`bookskill_unarmored5`): 7 errors, 0 unclear, 1 mechanical

### 34.1 Error

- English: The wise must look elsewhere for this string of power.
- Current: `El sabio debía buscar en otro sitio esta fuente de poder.` (record: 1, file: 1)
- Proposed: `El sabio debe buscar en otro sitio esta cadena de poder.`
- Why: Present (an aside to the reader), not past; "string" is the string of words in the name "GULGA MOR JIL and more", not a source.

### 34.2 Error

- English: He had the same vision that Vivec had so many years ago
- Current: `Tenía la misma visión que Vivec tenía desde hacía tantos años` (record: 1, file: 1)
- Proposed: `Tuvo la misma visión que Vivec había tenido tantos años atrás`
- Why: "desde hacía" means Vivec had been having it ever since; the English is one vision long ago (sermon 1's two-headed king).

### 34.3 Error

- English: He sat with his legs in the ocean
- Current: `Se sentó con sus piernas en el océano` (record: 1, file: 1)
- Proposed: `Estaba sentado con las piernas en el océano`
- Why: State, not the act of sitting down: he was already sitting there.

### 34.4 Error

- English: he asked why he should have to die and return to oblivion.
- Current: `volver a la inconsciencia` (record: 1, file: 1)
- Proposed: `volver al olvido`
- Why: oblivion = nothingness, not unconsciousness.

### 34.5 Error

- English: The fire is mine: let it consume thee
- Current: `dejemos que te consuma` (record: 1, file: 1)
- Proposed: `que te consuma`
- Why: "let it" is a wish, not "let us allow it"; no "we" in the English.

### 34.6 Error

- English: 'Do not betray your nature. Answer as you will.'
- Current: `'Para no traicionar vuestra naturaleza. Contestad lo que queráis.'` (record: 1, file: 1)
- Proposed: `'No traicionéis vuestra naturaleza. Contestad como queráis.'`
- Why: The imperative became a purpose clause; "as you will" is manner.

### 34.7 Error

- English: I knew the mightiest of my issue would succumb to Muatra
- Current: `el más poderoso de los monstruos sucumbiría` (record: 1, file: 1)
- Proposed: `el más poderoso de mi progenie sucumbiría`
- Why: "my issue" = my offspring. The sermon's ending ("Now I am the mightiest of your children") depends on it.

### 34.8 Mechanical (not counted)

- English: Say the words, Hortator.
- Current: `'Dí las palabras` (record: 1, file: 1)
- Proposed: `'Di las palabras`
- Why: Monosyllable takes no accent.

## Sermon 35 (`bookskill_spear5`): 16 errors, 3 unclear, 1 mechanical

### 35.1 Error

- English: The formulas of proper Velothi magic continue in ancient tradition
- Current: `Las fórmulas de la propia magia Velothi` (record: 1, file: 1)
- Proposed: `Las fórmulas de la verdadera magia Velothi`
- Why: proper = genuine, correct; "propia" = own.

### 35.2 Error

- English: but that virility is dead, by which I mean at least replaced.
- Current: `por lo que entiendo al menos reemplazado` (record: 1, file: 1)
- Proposed: `con lo cual quiero decir, al menos, reemplazada`
- Why: "by which I mean" read as "as far as I understand"; agreement with "virilidad".

### 35.3 Error

- English: Truth owes its medicinal nature to the establishment of the myth of justice.
- Current: `En verdad debe su naturaleza medicinal` (record: 1, file: 1)
- Proposed: `La verdad debe su naturaleza medicinal`
- Why: Subject "Truth" became the adverb "in truth"; the next sentence's "Sus" now has no referent.

### 35.4 UNCLEAR

- English: I can say nothing more than to loosen your equation of moods to lunar currency.
- Current: `soltar vuestra igualdad de estados anímicos a la vigencia lunar` (record: 1, file: 1)
- Proposed: `aflojar vuestra ecuación de los estados de ánimo con la moneda lunar`
- Why: "equation" is not "igualdad"; "currency" is most likely money (cf. sermon 25's "native coin"), though "vigencia" (validity) is a possible reading. Recommend the proposal.

### 35.5 Error

- English: Later, and by that I mean much, much later
- Current: `y por lo que entiendo mucho, mucho después` (record: 1, file: 1)
- Proposed: `y con eso quiero decir mucho, mucho después`
- Why: Same misreading of "by that I mean".

### 35.6 Error

- English: which is a return from the astral destiny
- Current: `que es una devolución del destino astral` (record: 1, file: 1)
- Proposed: `que es un regreso del destino astral`
- Why: "devolución" is giving back or a refund.

### 35.7 Error

- English: By that I mean the catastrophes, which will come from all five corners.
- Current: `Por eso denoto las catástrofes, que llegarán de todos y los cinco rincones.` (record: 1, file: 1)
- Proposed: `Con eso me refiero a las catástrofes, que llegarán de los cinco rincones.`
- Why: "Por eso" means "therefore"; "todos y los cinco" is garbled.

### 35.8 Error

- English: An imitation of submersion is love's premonition, its folly into the underworld, by which I mean the day
- Current: `es locura en el inframundo, por lo que denoto el día` (record: 1, file: 1)
- Proposed: `su locura hacia el inframundo, con lo cual me refiero al día`
- Why: "its" read as "it's"; "by which I mean" again.

### 35.9 UNCLEAR

- English: To keep one's powers intact at such a stage is to allow for the existence of what can only be called a continual spirit.
- Current: `Para mantener el poder de uno intacto en tal estado hay que tener en consideración la existencia` (record: 1, file: 1)
- Proposed: `Mantener intactos los propios poderes en tal etapa es dar cabida a la existencia`
- Why: "X is to Y" is an equation, made a purpose clause; "allow for" = make room for, or take into account. Recommend "dar cabida".

### 35.10 Error

- English: Pure existence is only granted to the holy
- Current: `solo está garantizada para lo sagrado` (record: 1, file: 1)
- Proposed: `solo se concede a lo sagrado`
- Why: False friend: granted = conceded, not guaranteed.

### 35.11 Error

- English: Late is the lover that comes to this by any other walking way than the fifth, which is the number of the limit of this world.
- Current: `Retrasado está el amante que llega a esto por algún otro camino a pie distinto del quinto, que es el número del límite de su mundo.` (record: 1, file: 1)
- Proposed: `Tardío es el amante que llega a esto por cualquier andadura que no sea la quinta, que es el número del límite de este mundo.`
- Why: "this world" became "his world"; "walking way" is "andadura" in sermons 27 and 32, not "camino a pie"; "Retrasado está" reads as delayed or slow-witted.

### 35.12 Error

- English: The uncultivated land of monsters is the rule.
- Current: `La tierra incultivable de monstruos` (record: 1, file: 1)
- Proposed: `La tierra inculta de los monstruos`
- Why: uncultivated, not uncultivable.

### 35.13 Error

- English: This is clearly attested by ANU and his double
- Current: `Esta está claramente atestada por ANU` (record: 1, file: 1)
- Proposed: `Esto está claramente atestiguado por ANU`
- Why: False friend: "atestada" means crammed full.

### 35.14 Error

- English: dominated at the center by the sword
- Current: `dominados por la espada` (record: 1, file: 1)
- Proposed: `dominados en el centro por la espada`
- Why: "at the center" lost.

### 35.15 Error

- English: predatory but at the same time instrumental to the will of critical harvest
- Current: `práctico para la voluntad` (record: 1, file: 1)
- Proposed: `instrumental para la voluntad`
- Why: instrumental (serving as a means), not practical.

### 35.16 Error

- English: a scenario by which one becomes as he is, of male and female, the magic hermaphrodite.
- Current: `uno se muestra como es, de masculino y femenino, la magia hermafrodita` (record: 1, file: 1)
- Proposed: `uno llega a ser como él es, de varón y hembra, el hermafrodita mágico`
- Why: becomes, not shows himself; "as he is" = as God is; "the magic hermaphrodite" is a being, not a kind of magic.

### 35.17 Error

- English: Mark the norms of violence and it barely registers, suspended as it is by treaties
- Current: `Marca las normas de la violencia y apenas lo registra, detenido como está` (record: 1, file: 1)
- Proposed: `Marcad las normas de la violencia y apenas se nota, suspendida como está`
- Why: "it barely registers" = it is hardly noticed, not "it records it"; agreement with "violencia". Vosotros as in "Haced de vuestro amor".

### 35.18 Error

- English: The lower regions crawl with these souls
- Current: `Las regiones inferiores se arrastran con estas almas` (record: 1, file: 1)
- Proposed: `Las regiones inferiores hormiguean de estas almas`
- Why: "crawl with" = teem with.

### 35.19 UNCLEAR

- English: which is nothing without a victim to cleave unto.
- Current: `una víctima en la que hendirse` (record: 1, file: 1)
- Proposed: `(keep)`
- Why: "cleave unto" is biblical "cling to"; "hendirse" takes the other sense, "split". With a sword the pun is likely intended. Recommend keeping it; the alternative is "a la que unirse".

### 35.20 Mechanical (not counted)

- English: Cosmic time is repeated: I wrote of this
- Current: `repetido: Escribí` (record: 1, file: 1)
- Proposed: `repetido: escribí`
- Why: Lower case after a colon.

## Sermon 36 (`bookskill_mysticism4`): 7 errors, 1 unclear, 2 mechanical

### 36.1 Error

- English: the Hortator Nerevar, who had traded his axe for the Ethos Knife.
- Current: `que había conseguido su hacha para el Cuchillo de Ethos` (record: 1, file: 1)
- Proposed: `que había cambiado su hacha por el Cuchillo de Ethos`
- Why: traded X for Y, read as got X for Y.

### 36.2 Error

- English: and behind them came the Dwemeri architects of tone.
- Current: `los arquitectos Dwemerianos` (record: 1, file: 1)
- Proposed: `los arquitectos tonales dwemer`
- Why: "of tone" lost. The dialogue says "arquitectos tonales" (Huevo del Tiempo, Desaparición de los enanos).

### 36.3 Error

- English: Under the sea, Seht stirred and brought the army
- Current: `Seht movilizó y trajo al ejército` (record: 1, file: 1)
- Proposed: `Seht se agitó y trajo al ejército`
- Why: "stirred" is intransitive (he woke, moved), not "mobilized".

### 36.4 Error

- English: It was a walking star, which burnt the armies of the Triune and destroyed the heartland of Veloth
- Current: `los ejércitos de los Trinos y destruyó el continente de Veloth` (record: 1, file: 1)
- Proposed: `los ejércitos del Trino y destruyó el corazón de Veloth`
- Why: One Triune, not several; heartland is the core region, not the continent.

### 36.5 Error

- English: which had been constructed before the gift of Molag Bal and destroyed in the manner of truth: by a great hammering.
- Current: `que habían sido construidos ante el obsequio de Molag Bal y destruidos en el nombre de la verdad` (record: 1, file: 1)
- Proposed: `que habían sido construidos antes del obsequio de Molag Bal y destruidos a la manera de la verdad`
- Why: "in the manner of truth" (sermon 31: truth is a hammering husband), not "in the name of"; "before" is most likely temporal (UNCLEAR part: "ante" reads "in the presence of").

### 36.6 Error

- English: Out of their fortresses they came with golden ballistae that walked
- Current: `catapultas doradas` (record: 1, file: 1)
- Proposed: `balistas doradas`
- Why: ballistae, not catapults.

### 36.7 Error

- English: It had been redeemed of all the iniquities of the foolish.
- Current: `de todas las iniquidades de la estupidez` (record: 1, file: 1)
- Proposed: `de todas las iniquidades de los necios`
- Why: the foolish (the Dwemer), not foolishness.

### 36.8 UNCLEAR

- English: but their high priest was Kagrenac the Blighter.
- Current: `Kagrenac el Canalla` (record: 1, file: 1)
- Proposed: `(keep)`
- Why: British "blighter" means scoundrel, so "Canalla" is right; the pun on the Blight is lost. Recommend keep.

### 36.9 Mechanical (not counted)

- English: Kagrenac then revealed that which he had built
- Current: `reveló que lo que había construido` (record: 1, file: 1)
- Proposed: `reveló lo que había construido`
- Why: Stray "que".

### 36.10 Mechanical (not counted)

- English: Clockwork dreughs, mockeries of the Dwemeri war machines
- Current: `coral. dreughs mecánicos` (record: 1, file: 1)
- Proposed: `coral. Dreughs mecánicos`
- Why: Capital after a period.
