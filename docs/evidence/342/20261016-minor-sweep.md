# Minor sweep: the audits' minor items (2026-10-16)

DECISIONS 342. Every MINOR, note, side finding or uncounted slip that the
2026-10-16 audits listed and did not apply, in one table. Each item was
checked against the current src/ and against its English (`just en`,
`just ctx`, or the script literals beside tmp/en). Kept means clear-cut:
a grammar slip, an accent, an inverted mark, a typo, a doubled space,
casing against DECISIONS 30, 236 or tables/proper-nouns.tsv, a word whose
sense is plainly wrong for the English, a calque that does not read as
Spanish. Dropped items name their reason.

Sources (all under scratch/): MA1 = 20261016-meaning-audit.md and its
results00-12.md notes; MA2 = 20261016-meaning-audit-2.md and its
folder; SA = 20261016-sample-audit.md; SB = 20261016-short-books-audit.md;
VS = 20261016-voice-sample-audit.md; VF = 20261016-voice-full-read.md
and its per-chunk lists (item numbers as there); PR =
20261016-protected-review-a.md and -b.md; LR =
20261016-lessons-review-*.md slip lists; ND = 20261016-name-drift-audit.md
side findings; D337 = 20261016-d337-notes.md.

Guards for every applied edit: no record has a generated Spanish clip
(voice/provenance.json keys and texts; `just voice-stale` lists the same
6 clips); keep-listed records (sermons 14, 24, 31) were edited by hand
with the Edit tool; Script records changed only in Say, MessageBox or
Choice literals; every record id exists in one plugin only; twins with
the same English and the same wrong Spanish took the same change.

Verdicts: APPLIED, DROP, FIXED (a later commit already fixed it).

## Table

| # | Source | Record | Item | Verdict | Reason or applied span |
|---|---|---|---|---|---|
| 1 | MA1 notes | Nibani Maesa Choice 2528812312292411884; "en libertad" buttons | Choice buttons in the second person | DROP | A convention question, not a slip; MA2 found 24 narrated decline buttons that read the same way |
| 2 | MA1 notes, results05 | several | "magos de batalla" against "magos de combate" | DROP | Term question for `terms/`, not a slip |
| 3 | MA1 notes, results01 | bk_guide_to_vivec; DialogueInfo 2372713093177241669, 19611219373112329165, 2180567281021329577, 16223267531867614039, 205646955323927419, 15871201801537426826, 31667156871863411129, 2937717341137369493 | "Club de las naciones élficas" | APPLIED | "Club de las Naciones Élficas" (9 records): a DECIDED phrase in tables/proper-nouns.tsv. The Aldmeri lines' generic "las naciones élficas" stay |
| 4 | MA1 notes, results10 | Huleeya lines, bk_guide_to_vivec and others | "Club del shalk negro" | DROP | No proper-nouns row; prose may name a place in natural lower case (DECISIONS 236(4)); the name drift audit's U13 recommended no prose edit |
| 5 | MA1 notes, results06 | 0696 and others | "lobos de la nieve" against "lobo de las nieves" | DROP | "lobos de la nieve" is a topic id |
| 6 | MA1 notes, results11 | bookskill_spear4 (sermon 24, keep-listed) | "Boyantes Armigers" | APPLIED | "Boyantes Armiger" twice, by hand: the proper-nouns.tsv phrase, as the corpus writes the plural |
| 7 | MA1 notes, results00 | relic journals | "Báculo" capitalized against "hacha de San Felms" | DROP | "Báculo de San Llothis" is a topic id; consistency question with no rule behind it |
| 8 | MA1 notes | airship buttons | "supervivientes" | FIXED | A187 |
| 9 | MA1 notes, results02 | bookskill_armorer2 | "lady friend" lost its hint | DROP | Colour, not sense |
| 10 | MA1 notes, results08 | spell-nofix line | "God-grubbers" lost its sneer; "ni un chavo" | DROP | Colour; "chavo" is not in variety-lexicon.tsv |
| 11 | MA1 notes, results11 | 3560155239463158 | "nasty" as "repugnantes" | DROP | Nuance |
| 12 | MA1 notes, results00 | several | "stranger" as "viajero" | DROP | Nuance |
| 13 | MA1 notes, results03 | 2210121278655515631 (spell-nofix) | "Stands to reason" as "Estás de acuerdo" | DROP | Nuance in a slurred line |
| 14 | MA1 notes, results01 | several | "Tengo necesidad de que" | DROP | Stiff but Spanish |
| 15 | MA1 notes, results07 | several | "estoy preparado para" | DROP | Stiff but Spanish |
| 16 | MA1 notes, results04 | several | "sus trabajos" | DROP | Style |
| 17 | MA1 notes, results03 | 27763163211212118790 | "Ese era tu negocio conmigo" | DROP | "negocio" is the topic word |
| 18 | MA1 notes, results03 | vampire journals | masculine "bienvenido" | DROP | DECISIONS 243(1) |
| 19 | MA1 results12 | 67772165342107496 (Choice) | "'Plan para Derrotar a Dagoth Ur'" | APPLIED | "Plan para derrotar a Dagoth Ur", the book's sentence-case name (DECISIONS 30) |
| 20 | MA1 results12 | bk_thelostprophecy | "Bendecida por la Estrella" capital | DROP | May echo a title on purpose |
| 21 | MA1 results09 | several | "pal" lost; "La llegada de la era" | DROP | Nuance and style |
| 22 | MA1 results03 | 170724131641123497 | "colección" singular | DROP | Nuance |
| 23 | MA1 results03 | book | "tienen el deseo de interferir" | DROP | Style |
| 24 | MA1 results07 | several | "nada" after "a ver si"; "acabado en manos de"; "several" dropped | DROP | Style or nuance |
| 25 | MA1 results00 | 4556129062403225260 | "llévate estos. Es huevo" | DROP | The reader called it style; the line reads |
| 26 | MA1 results02 | 145448221388318435 | tense and number of "took" | DROP | Nuance |
| 27 | MA1 results02 | bk_vivec_no_murder, bookskill_athletics4 | vosotros | DROP | Ruled in DECISIONS 337 and 338 |
| 28 | MA1 results02, 06 | several | heavier wording, "solo", "montan guardia contra" | DROP | Style |
| 29 | MA1 results06 | 3454249193232319073 | "el Foyada" | DROP | The corpus writes it masculine |
| 30 | MA1 results04 | several | "Tendrás que matarme"; "abdicara"; "propia" | DROP | Style |
| 31 | MA1 results04 | topic 1347_Sjoring_Hard-Heart | English topic id | DROP | A topic rename, not a minor prose item |
| 32 | MA1 results01 | several | "la más mínima"; "artesanos"; comma before "y" | DROP | Style or optional punctuation |
| 33 | MA1 results11 | several | "hacerle un favor"; "una casa"; "try" lost | DROP | Style or nuance |
| 34 | MA1 results11 | IL_KnightShield | "y de su ocultación" | FIXED | DECISIONS 336 |
| 35 | MA1 results08 | several | "En adonises" garble; "La isla de origen" | DROP | Style |
| 36 | MA1 results05 | sermon 19 | "Dijo, 'Desde aquí'" quote style | DROP | The 36 Lessons' quote convention, not a slip |
| 37 | MA1 results05 | Aedra books | "los Aedra y daedra" | DROP | A corpus-wide pattern, also in a book title; no rule names "Aedra" |
| 38 | MA1 results05 | sermon 10 | "dice dentro del adalid" and others | FIXED | DECISIONS 336, 337 |
| 39 | MA1 results10 | several | perfect tense; "le conviene saber" | DROP | Nuance |
| 40 | MA2 | DA_Mehrunes journal | "el Navaja", "el Filo" | FIXED | DECISIONS 339 |
| 41 | MA2 | 317904973207495299 | "si no bajamos" | FIXED | DECISIONS 339 |
| 42 | MA2 | A2_4_MiloGone | "Desesperación" | FIXED | DECISIONS 339 |
| 43 | MA2 | 1690193581709411949 | Uncle Sweetshare "little" lost | DROP | Tone |
| 44 | MA2, results02 | BookSkill_Athletics5 (sermon 31, keep-listed) | "Incluso eso no cubre" calque | APPLIED | "Ni siquiera eso cubre las necesidades de la gente." by hand; English "Even that fails the needs of the people" |
| 45 | MA2, results04 | 1281821504188985983 | "over there" dropped | DROP | Nuance |
| 46 | MA2, results04 | prophecy lines | "casa no llorada" calque | DROP | A prophecy formula in 8 records; a term choice, not a slip |
| 47 | MA2 results02 | bookskill_athletics5, bookskill_heavy armor4 | "Difícilmente se encuentra"; "Berylth" spelling | DROP | Stiff but correct; consistent through the book |
| 48 | MA2 results05-08 | several | "No te interesa" consistency; "little" dropped (3); "No lo liberas" | DROP | Consistency or nuance |
| 49 | SA | 68333529153802365, 155083018658041521; TG_BitterBribe 21537241631515932179 (2), 1511526431282738232, 500611280972015825, 32647132552830716795 | "la copa Amarga" | APPLIED | "Copa Amarga" (6 records, 7 spans), the case-exceptions.tsv name (DECISIONS 156) |
| 50 | SA | 245311060310745346 | "¡Lord, Madre y mago!" | APPLIED | "Madre y Mago": the ALMSIVI triad, which tables/proper-nouns.tsv protects as deity epithets in three spellings ("el Lord y el Mago" and others); the oath's own spelling, as BookSkill_Medium Armor2 and bk_poisonsong2 write it, is added as a fourth row |
| 51 | SA | 898042363129026796, 103002032038235162 | "no era el esclavo" | APPLIED | "no era la esclava": Rabinna, and the next clause says "la había obligado" |
| 52 | SA | 1225229167227159949 | "El n'wah ... su carne" singular | DROP | Generic singular |
| 53 | SA | 1626524535912927357 | "mercancías comerciales queridas" | DROP | Topic id (AddTopic in the same record) |
| 54 | SA | 158791326429969956 | "quiero saber" for "let me know" | DROP | Nuance |
| 55 | SA | 271739161154546336 | "no faltan las jaulas" | DROP | Nuance |
| 56 | SA | 5594065291889243 | "justo lo que busca" | DROP | Nuance |
| 57 | SA | 235732575419158408 | "may" dropped | DROP | Nuance |
| 58 | SA | 2651780731598015298 | "en paz" for "in comfort" | DROP | Nuance |
| 59 | SA | 1675676051538012168 | "hagamos el trabajo juntos" | DROP | Spanish |
| 60 | SA | bk_nchunaksfireandfaith | Kherakah clause | DROP | The English is ambiguous too |
| 61 | SA | bookskill_conjuration5 | "La carga del guerrero" pun | DROP | Title and pun, not a slip |
| 62 | SA | bk_great_houses | "debido cuidado y esmero" | DROP | Nuance |
| 63 | SA | bk_a1_11_zainsubaninotes | "jóvenes y pequeños" | DROP | Literal but Spanish |
| 64 | SA | bk_wordsclanmother | "Palabras de la madre del clan Ahnissi" | APPLIED | "madre de clan Ahnissi": Ahnissi is the clan mother, not the clan (English "Words of Clan Mother Ahnissi"; the book name and a Feudo Nerano line already read so) |
| 65 | SA | bookskill_unarmored1 | "Hace demasiado tiempo" | DROP | Nuance |
| 66 | SB | bk_fortpelagiadprisonerlog | "Posada A Medio Camino" | FIXED | DECISIONS 340 |
| 67 | SB | bk_varoorders | "a principios de esta semana" | DROP | A usual rendering of "earlier this week"; no fact changes |
| 68 | SB | bk_a2_1_thestranger and two copies | "choked", "stark-born" dropped | DROP | Fair poetic simplification in a quoted verse |
| 69 | VS 24 | 2890483071515014748 | "notar mi músculo" | DROP | "notar" covers feeling by touch |
| 70 | VS 32, 168, 255, 271, 289 | several | "evil", "rare", "Continúa", "mayor", subject | DROP | Nuance |
| 71 | VS 49 | 30675246332261031515 | "Ahora muere" | DROP | The line has a generated clip |
| 72 | VS 106, VF N11/1361-1366, N12/1369-1378 | 2766225344273134841, 618415045212274233, 141751727216712873, 29788220312193320956, 58698542911428235, 2763532156289477005, 2065829941399219803, 794610784986326661 | ", Estoy ocupado" | APPLIED | ", estoy ocupado" (8 lines) |
| 73 | VS 128 | 36620582848330648 and 7 copies | "No quiero hacer nada contigo" | APPLIED | "No quiero tener nada que ver contigo" (8 lines): "I want nothing to do with you" |
| 74 | VS 180 | 18618131371173812684 | "feliz por conocerte" | APPLIED | "feliz de conocerte" |
| 75 | VS 273 | TribEnd | "no fue un pequeño alivio" | DROP | The litotes reads in Spanish too |
| 76 | VF C00/62 | 17319245691500610508 | "[¡Jaaggghh!]" for a hiss | DROP | A sound effect; no meaning changes |
| 77 | VF C01/151 | 6787158202142225603 | "Mi señoría" | DROP | Clip text, and GUIDELINES lists "mi señoría" as a rank vocative |
| 78 | VF C01/98, 100, N11/1337 | several | "alimaña" for "pest" | DROP | Tone |
| 79 | VF C01/121 | 3827285623220426460 | "valer la molestia" | DROP | Clip Hlo_AM019 |
| 80 | VF N00/156, 186, 195 | DaedraSheogorath | "la Tenedor" | FIXED | DECISIONS 341 |
| 81 | VF N00/168 | Script VampireMolag | "cual"; missing "¡" | APPLIED | "¡Le dije cuál sería"; "¡Aun así sigue desafiándome!" |
| 82 | VF N00/173 | Script DaedraMolagBal | leísmo "Mátale", "Le encontrarás"; "so that I might show him" | APPLIED / DROP | "Mátalo, mortal", "Lo encontrarás en" (DECISIONS 47); the reworded purpose clause is nuance |
| 83 | VF N00/177 | Script DaedraMolagBal | "ha crecido descuidado" | APPLIED | "se ha vuelto descuidado y holgazán": "crecer" does not mean "become" |
| 84 | VF N00/179 | Script DaedraBoethiah | double space; "Vamos." for "Go." | APPLIED / DROP | "hueso, En Caldera" (the verse keeps its capitals); "Vamos" urges, fair |
| 85 | VF N00/184 | Script DaedraAzura | "solución", "invalidar" | DROP | Nuance |
| 86 | VF N00/193 | Script DagothUrCreature2 | "¿Como piensas"; "grand and intoxicating" lost | APPLIED / DROP | "¿Cómo piensas"; the loss is nuance |
| 87 | VF N00/195 | Script DaedraSheogorath | double space; "¿Qué es esto?" | APPLIED / DROP | "con él. No es"; the question is fair |
| 88 | VF N00/198 | Script DaedraMolagBal | "ahora?." | APPLIED | "ahora? No tengo" |
| 89 | VF N00/199 | Script DaedraMehrunes | "del Navaja de Mehrunes" | DROP | DECISIONS 339 kept it with its voice. provenance.json has no key for Vo\Misc\DA_Mehrunes*, so the owner may reopen it under DECISIONS 341's rule |
| 90 | VF N00/201 | Script DaedraMephala | "con ansiedad" | DROP | "esperar con ansiedad" is current Spanish for "eagerly" |
| 91 | VF N00/204, 205 | Script DaedraMalacath | "el era"; "pueblo?."; leísmo "mátale", "Búscale" twice | APPLIED | "él era", "pueblo? Tengo", "mátalo ... Búscalo" in both copies of the speech |
| 92 | VF N00/206 | Script DaedraMehrunes | capital after comma; "debió ser"; "Bueno." | APPLIED / DROP | "Ahora, haré"; the rest is nuance |
| 93 | VF N00/196, N18/2030 | assabaScript; 245799431246342623, 15702176731853326937 | "¿Dónde vas?", "¿Dónde te gustaría ir?" | DROP | "dónde" with a motion verb is accepted usage |
| 94 | VF N01/258, 270 | 2446021573240720200, 945524784138612211 | "¡Ja!"; "Juego con ventaja" | DROP | Bark sound; fair |
| 95 | VF N02/406, N06/813, 844 | several | "aullido", "Grrrrr.", "Sin rodeos." | DROP | Sounds and tone |
| 96 | VF N03/510 | 2545016494536627392 | "¡Descansen!." to one player | APPLIED | "¡Descansa!" |
| 97 | VF N03/462 | 136903646196225806 | "Casi no te veo" for "Almost didn't see you" | APPLIED | "Casi no te vi con esta niebla." (tense) |
| 98 | VF N03/468, 477, 480 | several | small losses | DROP | Nuance |
| 99 | VF N04/619 | 1253415356490618395 (female copy) | "¿Necesitas un sirviente?" | APPLIED | "¿Necesitas una sirvienta?": the speaker offers herself, as DECISIONS 341 ruled for the female barks; the male copy stays |
| 100 | VF N04/576 | 20849308671045913431 | "dí algo" | APPLIED | "di algo" |
| 101 | VF N04/641 | 79162379514454044 | "nada extraño" | DROP | Fair |
| 102 | VF N05/665 | 970815823134058024 | "a otra a la que molestar" | DROP | A female speaker sending the player to another woman reads naturally |
| 103 | VF N07/892, 919, 957 | several | "rápido" added; flattened; calque | DROP | Nuance and style |
| 104 | VF N07/943 | 1068915293256262618 | "para mí" for "for me" | APPLIED | "Abraza un árbol por mí." (on my behalf, as the female twin says) |
| 105 | VF N08/969, 970 | 12100259671628910166, 4729122762921725740 | "decir" for "I can tell" | APPLIED | "Ya veo que esto no me va a gustar." (both) |
| 106 | VF N08/1058 | 124311518304217321 and twin | "libremente" | DROP | Style |
| 107 | VF N09/1083 | 262908171117271323, 1070817145251125548 | "sería mejor si te vas" | APPLIED | "sería mejor que te fueras" |
| 108 | VF N10/1166, 1174, 1195, 1210 | several | "mezquinos", "far", "tall tale", subjunctive | DROP | Nuance |
| 109 | VF N10/1176 | 7140168812579219652 | "Raramente veo alguien" | APPLIED | "Raramente veo a alguien" (personal "a") |
| 110 | VF N10/1181 | 12749294002187514334 | "ayuda, Estaría" | APPLIED | "ayuda, estaría" |
| 111 | VF N10/1185 | 12741196412521811817 | "quienes"; "so badly" lost | APPLIED / DROP | "quiénes"; the loss is nuance |
| 112 | VF N10/1252 | 28553105861991622585 | "Es difícil de creer que" | APPLIED | "Es difícil creer que" |
| 113 | VF N12/1406, 1407, 1445 | several | sarcasm lost; "pequeños ladrones" | DROP | Tone and style |
| 114 | VF N13/1474, demoted N13/1476 | 26403882802022308, 2196631079170601864, 26946232393233012688 | "Cuenta tus asuntos", "Cuenta tus palabras" | DROP | Terse orc barks; "contar" is "to tell"; rewording is style |
| 115 | VF N13/1495 | 6916787123428395 | "estas a las puertas" | APPLIED | "estás" |
| 116 | VF N13/1498 | 1085814486111575821 | "everywhere" dropped | DROP | Nuance |
| 117 | VF N13/1503 | 23559308601223114596 | "¿Entonces como" | APPLIED | "cómo" |
| 118 | VF N13/1554 | 8090211202378619603, 2318511839107318757 | "Al sol y caliente, hermana del pantano" | APPLIED | "Que el sol te caliente, hermana del pantano.", the twin's wording |
| 119 | VF N13/1568 | 188127857326234474 | "Háblale a tus amigos" | APPLIED | "Háblales" (agreement) |
| 120 | VF N14/1576 | 1208024132148925500 and twin | referent shift | DROP | Same attitude |
| 121 | VF N15/1699-1713 | High Elf female bank | "el honor" for "the pleasure" | FIXED | DECISIONS 341 |
| 122 | VF N15/1733 | 1058326600771618584 | "Agh. realmente" | APPLIED | "Agh. Realmente" |
| 123 | VF N16/1796, 1867 | several | "Compartimos la misma compañía"; "Qué hace khajiita" | DROP | Calque but readable; broken speech |
| 124 | VF N16/1837 | 2703131751219628687 | double space | APPLIED | "amigo. Te damos" |
| 125 | VF N16/1856 | 3096329620127621460 | "Habla, libremente." | APPLIED | "Habla libremente." |
| 126 | VF N16/1871 | 1020967260453131 | "¿Que ocurrió?" | APPLIED | "¿Qué ocurrió?" |
| 127 | VF N18/2005 | 22155216991482132102 | "your forest" | DROP | Nuance |
| 128 | VF N18/2037, 2038 | 736515292538812057, 18908232522069410661 | "Quienquiera que te dio" | APPLIED | "te haya dado" (subjunctive) |
| 129 | VF N19/2149 | 2878715757291353746 | "deberías de probar" | APPLIED | "Al menos podrías intentar ser civilizado y vestirte apropiadamente.", the twin's wording |
| 130 | VF N20/2197 | 19502106942396518836 | "bailar junto al fuego" | DROP | The English says "dance close to the fire" |
| 131 | VF N20/2274 | 22287139623266315014 | impersonal | DROP | Style |
| 132 | VF N21/2301 | 20992127811993920291 | "debería de querer" | APPLIED | "debería querer" |
| 133 | VF N21/2308, 2281 | several | "desagradable", "desgracia" | DROP | Nuance |
| 134 | VF N21/2342-2348 | Legion guard greetings | usted to the player | DROP | GUIDELINES "Variety": usted for a formal speaker is a pass-7 flavour call |
| 135 | VF N21/2359 | 32206303101122431243, 1528811580271405205 | "comparado" | APPLIED | "comparadas" (agrees with "heridas") |
| 136 | VF N22/2476, N23/2530, 2541, 2553, 2568 | several | small losses and additions | DROP | Nuance |
| 137 | VF N24/2670, 2674, 2594; demoted N24/2674, N24/2677 | Sotha_Alma, almaScript, several | small losses; "Por ahora"; "noble servidor"; "Él" | DROP | Nuance or fair readings |
| 138 | VF N24/2642 | 7832103221311512038 | "suficiente ladrón" | APPLIED | "suficiente, ladrón" (vocative comma) |
| 139 | VF N24/2656 | 118258642054619141 | "No puedes esconderte, ¡ladrón!" | APPLIED | "¡No puedes esconderte, ladrón!" |
| 140 | VF N25/2681, 2690, 2735, 2760, 2771 | Sotha_Alma, TribEnd, several | small losses; "costará entender" | DROP | Nuance; "costar entender" is grammatical |
| 141 | VF N25/2682 | Script playScript | "¿Puedo ofreceros" | APPLIED | "¿Puedo ofrecerte": Anara speaks tú to the one serjo elsewhere ("¿Puedo hacer algo por ti?") |
| 142 | VF N25/2683 | Script playScript | "ve dónde quieras"; "imperiales leales" | APPLIED / DROP | "ve donde quieras" (accent only); the second is nuance |
| 143 | VF N25/2737 | 187728468752110590, 1559748062983513859 | "y lo demás le seguirá" | APPLIED | "y lo demás vendrá después" (the "le" had no referent; twin included) |
| 144 | VF N25/2758, N27/2964 | 225341775161843812, 413410111189316500 | "Los dioses te conceden", "Los Nueve te conceden" | APPLIED | "Que los dioses te concedan justicia", "Que los Nueve te concedan sabiduría": a blessing takes the subjunctive, as twin N25/2759 says |
| 145 | VF N26/2792 | 10400267091313717381 | "¿Qué tal estas hoy?" | APPLIED | "estás" |
| 146 | VF N26/2838 | 2715514195320916832, 19547315481876511015 | "Bien por mí." | APPLIED | "Por mí no hay problema.", the twin's wording ("bien por mí" reads "good for me") |
| 147 | VF N26/2832 | 2329619354899112578 | "En fe, escucho..." | APPLIED | "A fe mía, te escucho...", the twin's wording |
| 148 | VF N26/2858, 2859, 2823; N27/2907 | several | "pesada"; "hoy"; "amigos" | DROP | Nuance |
| 149 | VF N28/3050 | 26185104271914419857 | "nada sobre él" | DROP | Nuance in an idle bark |
| 150 | VF N29/3099, 3102, 3104 | hircine1Script, hircine2Script | small losses; place name | DROP | Nuance or fair readings |
| 151 | VF N29/3105 | Script WolfDoorScript | "No has respondido" | APPLIED | Final period |
| 152 | VF N29/3179 | 30513231273074612964 | "Nuestra Aguamiel" | APPLIED | "Nuestra aguamiel" (common noun; "aguamiel" is feminine) |
| 153 | VF N30/3201, 3234, 3241, 3264-3265, 3274 | several | drunk lisp; "la patada"; "hace tanto" | DROP | Style or nuance |
| 154 | VF N30/3268 | 15400210971869826855, 26205253542073213293, 15576325383154414437 | "Todo esto, en primavera" | APPLIED | "Todo esto, y en la primavera, barro y moscas también.", the twin's wording: the dropped "y" put all the misery in spring |
| 155 | VF N31/3304, 3372, 3374 | several | "qué trabajo"; "se dé cuenta"; "Might" | DROP | Nuance; "Quizás" governs the subjunctive |
| 156 | VF N31/3308 | 23195741257494455 | "El dijo", "A mi" | APPLIED | "Él dijo", "A mí" |
| 157 | VF N31/3354 | 1366274232561125779 | "Apenas le toqué" | APPLIED | "Apenas lo toqué" (DECISIONS 47) |
| 158 | VF N31/3385 | 158651733684427741 | missing final period | APPLIED | "patanes como tú." |
| 159 | VF N32/3471 | 1546519467617416861 | "Que vida esta." | APPLIED | "Qué vida esta." |
| 160 | VF N32/3474, 3430 | several | "hace su trabajo"; "Extraño" | DROP | Calque but readable; fair |
| 161 | VF demoted N00/186 | DaedraSheogorath | "ermita" for "hermit" | DROP | Points to the same place |
| 162 | VF demoted N12/1435 | 40931191443612796 and twin | "parentesco" | DROP | Figurative use is fair |
| 163 | VF demoted N31/3364, 3366 | 13529119862776729388 and others | "frótalos" plural | DROP | The referent is unstated in the English |
| 164 | PR | bk_LegendaryScourge, bk_manyfacesmissinggod and others | address and "visión antigua" items | FIXED or ruled | DECISIONS 338 (applied or rejected there); M1 double space fixed |
| 165 | LR 13-24 | sermons 21, 22, 23 | "Cinco:", "el puerta", "Uno era", "del Ra'athim", "el tamaño de" | FIXED | A189 |
| 166 | LR 13-24 | bookskill_spear3 (sermon 14, keep-listed) | "como hicieron todos sus hijos" calque | APPLIED | "al igual que todos sus hijos", by hand (English "as did all his own children") |
| 167 | LR 01-12 | sermon 11 | "Un supervivencia" | FIXED | A188 |
| 168 | LR 13-24, 25-36 | sermons 16, 28, 33, 36 | "rey soberano"; "cabeza de bóveda"; "Dwemeriano(s)" | FIXED | A189-A191; no "Dwemerian" is left in 28_Book.json |
| 169 | LR 25-36 | sermon 32 | "Velothianos" against "Velothi" | DROP | Term question |
| 170 | ND side | TribEnd, shrineRilm, karrodMovement, 241682758788163302 | punctuation, "Sí", "¡Que comience", "repeat" | FIXED | A180 |
| 171 | ND side | 1178226943322409071, 16098297642387928469 | "sintonía" and "impronta personal de magicka" | DROP | Two wordings of one phrase; a term question |
| 172 | D337 | sermon 30 | City-Face's tú to Vivec | DROP | Address, left for the owner in D337 |
| 173 | D337 | sermon 5 | "dentro de ella" | DROP | Kept on purpose (agrees with "esta cosa") |
| 174 | in passing | Script playScript | Choice "No, gracias. ¿Cómo te llamas" | APPLIED | Closing "?" (GUIDELINES: a mechanical error is fixed wherever it is) |

## Counts

- Rows: 174. A row groups the copies of one span or wording, and several
  DROP rows also bundle a reader's small items from one chunk (rows 24,
  70, 98, 103, 108, 136, 137, 140, 148, 153, 155), so the counts are
  table rows, not single items. 14 were
  already fixed by a later commit (FIXED), so 160 were open.
- Kept and applied: 61 rows (54 APPLIED, 7 APPLIED / DROP, where the
  mechanical half was applied and the nuance half dropped).
- Dropped: 99 rows, plus the dropped halves of the 7 split rows.
- Records changed: 95. 81 dialogue records (65 Morrowind, 8 Tribunal, 8
  Bloodmoon; 63 of them voiced lines with no generated clip, 1 a Choice
  in a result script), 9 Script records (Say, MessageBox or Choice
  literals only) and 5 books, 3 of them keep-listed and edited by hand.
- The three doubled spaces removed are intended: Hello 2703131751219628687,
  DaedraBoethiah, DaedraSheogorath.
