## 279. The topic "slave" is "esclava", Falura Llervu's; the mi oficio Slave line is split (2026-09-24)

Context: the Morrowind topic "slave" was "esclavo" in Spanish. Only Falura
Llervu answers it, a woman (Npc falura llervu, FEMALE), in three infos
filtered on B3_ZainabBride (242353080333663429 at 40-46, 19305127511043825617
at 30-46, 32110160961009722548 at 25-46: "Me llamo Falura Llervu..."). The
three carry only a comment as result script, so the quest advances without
the topic (review R27). No AddTopic and no Script names it. Her first
greeting, "[La esclava mira al suelo esperando a que hables.]" (Greeting 5,
93157056201147893), is the English's link to the topic and did not link
("esclava" is not "esclavo"; topic-graph-keep row), and her own lines
called her "un esclavo" ("mejor que ser un esclavo", "hechizos de esclavo
doméstico", "una vida de esclavo"). For the same reason DECISIONS 277(4) left
the mi oficio Slave line 16121119831397932765 unsplit: "Soy una esclava"
would have dropped the id. The case is the one DECISIONS 269 settled for
On-Wan and "esclava fugitiva" (STATUS A139). Orchestrator, 2026-09-24; writer 25, STATUS
A150.

Decision: (1) The topic is renamed "esclava" (rename_topic.py; topics.tsv
row). (2) The mi oficio Slave line is split per DECISIONS 274: the Male
original keeps "Soy un esclavo, sera. ..."; the Female copy
(2038584011611703692) says "Soy una esclava, sera." and the rest unchanged
("Sirvo a mi dueño y señor" speaks of the master, and the English has no
other word about the speaker), so it links the topic, as the English does
for Falura. (3) Falura speaks of herself in the feminine: "mejor que ser
esclava" (9703141368216906), "hechizos de esclava doméstica"
(2691292701868521581), "Antes yo era esclava;" (1608012281368725721, "Before,
I was a slave"). (4) The lines of B3_ZainabBride that mean her, the slave to
be passed off as a Telvanni lady, say "esclava": journal 25 "cómo vestir a
la esclava", 30 "hacer pasar a una esclava", 35 "para vestir a la esclava
Falura Llervu", 45 "mejor que ser esclava"; Savile Imayn 17711726492724879
"¿Necesitas una esclava que se haga pasar...?"; Sonummu Zabamat
1821411532332019224 "necesitas una esclava: una dunmer bonita" (and "mi
amiga, Savile Imayn", who is a woman). (5) Every other "esclavo" stays: the
generic and male slaves of other lines. Their English "slave" links nothing
in the game, since no speaker of theirs answers the topic, so each gets a
topic-graph-keep "slave" row (8 lines, plus the Male Slave copy); the 7
"esclavo" rows of topic-collisions-ok.tsv (plurals that linked "esclavo")
are stale and removed, as is the greeting's keep row.

Rejected: keeping "esclavo" and leaving the Slave line unsplit (277(4); the
greeting and her lines would keep the wrong gender or lose the link);
teaching the topic by AddTopic (a second mechanism for a link the text can
carry, as in 269).

Consequences: at B3_ZainabBride 25-39 her first greeting links "esclava"
and she answers it (scratch/20260924-writer25/falura_sim.py); a Female
Slave's mi oficio answer links it too. 71 Female infos in "mi oficio".
topic-graph 0/0/0; `just links` 0.

## 280. Corrections to 277 (2026-09-24)

Context: review R27 of writer 24's work (DECISIONS 277) found a miscount in
the Context and a wording in 277(2) that does not read as Spanish.

Decision: (1) 277's Context says 70 lines were "review R26's 67 and the
Temple pair, less the Slave line, plus the two Nightblade lines ... plus the
Clothier pair writer 24a made". The Clothier pair is already one of R26's
67. The count is 67, less the Slave line, plus the two Temple priests
(which R26 did not count, 265(3) having made them neutral), plus the two
Nightblades: 70. With the Slave line (279) there are 71. (2) 277(2)'s
crusader and warrior copies said "yo misma hago de armero", which keeps the
topic "armero" but uses a masculine noun for the speaker. They now say "así
que de las labores de armero me encargo yo misma" (crusader) and "Y como
toda buena guerrera, de las labores de armero me encargo yo misma: no quiero
pelear..." (warrior), where "armero" names the trade. R27's "el trabajo de
armero lo hago yo misma" was not used: "trabajo" is the topic "work" and
linked a stray in both lines. (3) The Master-at-Arms Female copy said
"Estoy dispuesto a entrenarte": now "dispuesta". (4) 277(4), the Slave line
left unsplit, is superseded by 279.

Consequences: STATUS A151. topic-graph 0/0/0.

## 281. twin_drift.py compares the halves of a sex-split line through twins-sex-words.tsv (2026-09-24)

Context: TOOLING 275(2) let twin_drift.py skip any pair of variants that
are the Male and Female halves of a line split by speaker sex (DECISIONS
274), since "sacerdote" / "sacerdotisa" is not an o/a ending. The skip is
blanket: an edit to one half that the other does not follow is never
reported (review R27 fix 2). 275's Rejected also says a keep row per split
line would have been "about 70 rows"; in fact 58 of the 71 pairs differ only
in agreement, which gender_only already accepts, and only 13 pairs, in 9
kinds of difference, need anything more. Writer 25, 2026-09-24.

Decision: (1) The halves are compared: the Male text, with the rows of a
new exception file twins-sex-words.tsv applied, must differ from the Female
text only in gender agreement (gender_only, with the %Faction article
pinned as between copies of one faction). A row names a masculine word or
phrase, the feminine one the Female half says instead, and a note; it
applies to a pair when its masculine side is in the Male half and its
feminine side in the Female half, matched case- and accent-insensitive on
whole words, longest rows first. (2) Nine rows: sacerdote/sacerdotisa,
guardián/cuidadora (the Temple priestess, 277(2)), monje/monja,
príncipe/princesa, ropero/costurera, peleadores/peleadoras, and the three
reworded clauses that keep a topic id: the monks' "me defiendo cuerpo a
cuerpo y desprotegido" / "practico la defensa cuerpo a cuerpo y el arte de
pelear desprotegido", the healers' "sin armas y desprotegido" / "sin armas y
con el cuerpo desprotegido", the crusader's and warrior's "soy mi propio
armero" / "de las labores de armero me encargo yo misma". (3) The file is
read by keeps.py like every exception file (header `# masculine<TAB>feminine
<TAB>note`); a row no pair uses is stale, prints a `twin-drift: stale` line,
counts in the summary's stale figure and makes the run exit 1. (4) Tests in
tests/test_twin_drift.py: a listed word is accepted; an unlisted one is
drift; agreement alone needs no row; an edit to one half only is reported;
a listed phrase stands for a reworded clause and an unlisted rewording is
still reported; a row the halves do not use is stale, and main exits 1 on
it.

Rejected: a twins-keep.tsv row per reworded group (it excuses the group as
long as it has two wordings, so an edit to one half would still pass,
which is the defect); a built-in map of Spanish gendered nouns (it would
hold words no line uses, with no stale check); a wider stem rule in
gender_only (-e/-a would make the tú and usted forms "continúa" /
"continúe" one word, and it would apply to every twin, not only the halves
of a split).

Consequences: twins 0 / 0 stale, speakerless 0, voice 440; an edit to one
half is reported (a changed Male warrior line in a copy of aligned.tsv gives
1 spoken group). Corrects 275's "about 70 rows". STATUS A152.
