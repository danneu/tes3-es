## 282. Corrections to 279; three more Slave lines split by speaker sex (2026-09-24)

Context: review R28 of writer 25's work (DECISIONS 279, STATUS A150) found
a miscount, a claim about the game that does not hold, and three sex-Any
lines of slaves that describe the speaker in the masculine though the
population that says them has women in it. Writer 26, 2026-09-24.

Decision: (1) 279(5) says the generic "esclavo" lines got "8 lines, plus
the Male Slave copy" of topic-graph-keep "slave" rows. There were 7 generic
lines plus the Male Slave copy, 8 rows (STATUS A150 corrected to match).
(2) 279(2) and its Consequences say the Female mi oficio Slave copy
(2038584011611703692) links "esclava" for Falura, "as the English does".
The text is right and stays, but the link never shows in the game: the
line, like its English, carries the filter NotLocal NoLore == 0, and
Falura's FaluraScript declares `noLore` (0), as slaveScript does for every
scripted slave, so neither she nor any slave with slaveScript is offered
the line; and she is the only speaker who answers the topic. (3) 279(5)'s
"their English 'slave' links nothing in the game" has one exception, the
Caldera Mine line 25286185281740314077 ("This slave says nothing. Stay
safe? Stay quiet.", smuggling raw ebony, class Slave, cell Caldera Mine,
no sex filter). All four Caldera Mine slaves (Neesha, Khazura, Inorra,
Gilm) are women, so it is split per DECISIONS 274: the Male original keeps
"Este esclavo no dice nada. ..."; the Female copy 4917644708489080822 says
"Esta esclava no dice nada. ¿Estar a salvo? Guardar silencio." and links
"esclava" as the English links "slave". Falura could meet the line only by
following the player into the mine during B3_ZainabBride (FaluraScript's
follow package), and then the English and the Spanish link alike. The
line's keep row now reads as the Male Slave copy's (inflection, masculine;
the Female copy links). (4) Two more sex-Any Slave lines describe the
speaker, and female slaves say them; both are split per DECISIONS 274,
which prefers the split for a self-description: "go free" 303214343264320459
(Khajiit, choice 2, "Please do not punish poor %Name"), Male "no castigues
al pobre %Name", Female copy 8321442384934511194 "no castigues a la pobre
%Name"; "Twin Lamps" 11533968133135718 ("%Name was sure..."; its result
script Journal HH_TwinLamps1 5 is copied), Male "%Name estaba seguro...",
Female copy 2425542472785078177 "%Name estaba segura...". (5)
twins-sex-words.tsv gains "este"/"esta" and "al pobre"/"a la pobre", which
gender_only does not read as agreement (-e/-a is not an o/a ending; "al"
against "a la" changes the word count).

Rejected: R28's neutral wordings "%Name lo siente muchísimo. Por favor, ten
piedad de %Name." and "%Name creía que sí..." (each drops a word the
English says of the speaker, "poor" and "sure", where the split keeps it);
leaving the Caldera line masculine because its link is nearly unreachable
(the speakers are all women, which 274 settles by itself).

Consequences: STATUS A153, A154 and A155. Info order 0 pairs out of
English order in the three topics; topic-graph 0/0/0, links 0, twins 0.
