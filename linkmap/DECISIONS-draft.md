## 300. Four quest links restored: centurión araña, encontrado muerto, fe verdadera in the Ordinator greeting, AddTopic "puerta cerrada" (2026-09-24)

Context: the first `linkmap learnable` run (TOOLING 301) found three
English-learnable topics that no Spanish line or script taught, and one
AddTopic naming a dead id. `topic-graph` could not see any of them,
because each English link was excused line by line in
`topic-graph-keep.tsv`, including the `faith` `*` rule of entry 206.

- `centurion spider`: the English links it in 246551470990629104 and
  5249272462913321422 ("the centurion spider, the centurion sphere, and
  the steam centurion"). The Spanish id was the plural "centuriones
  araña", while the lines, the topic's own two responses and the Creature
  term all say "el centurión araña".
- `found dead`: answered only by Meralyn Othan and Almalexia (Tribunal,
  TR_ShowPower). Almalexia's line under "Final de los Tiempos"
  (617217641178732517, English "many of their members have been found
  dead") is how the player learns the quest topic. The eight others
  report a man found dead (Meralyn's brother, Drinar Varyon, Fedris Hler,
  Vandas, Ienas Sarandas, Gavas). Every subject is masculine, and the
  feminine id "encontrada muerta" matched none of them.
- `faith`: its only responder is ordinator_high fane. The English teaches
  the topic chiefly through that Ordinator's own greeting, "Faith, law,
  and justice. Walk on." (10226130343113922755, 1592024070112572945). The
  Spanish id "fe verdadera" (entry 206) appeared only in an Idle bark,
  which never links (TOOLING 238), and in the topic's own response.
- DialogueInfo 259416102111428375 (escritor anónimo, TR09_Journalist
  20): its result script said `addtopic "locked door"`, but the topic is
  "puerta cerrada".

Decision: (1) `rename_topic.py "centuriones araña" "centurión araña"`. The
two lines already spell the singular and now link it. The list line
2702611209137626743 ("spider centurions" in the English) now links it
too, as it already linked "centurión esfera", and it is accepted as the
same concept. (2) `rename_topic.py "encontrada muerta" "encontrado
muerto"`, and seven lines reworded so the id appears where the English
says "found dead":
- "Lo han encontrado muerto"
- "¡Han encontrado muerto a Drinar Varyon en su cabaña!"
- "Han encontrado muerto a Fedris Hler."
- "el pobre Vandas fue encontrado muerto"
- "Dicen que Ienas Sarandas fue encontrado muerto en su casa" (in both
  rumor copies)
- Almalexia's "a muchos de sus miembros los han encontrado muertos",
  where "encontrado muertos" links by prefix.

Two Almalexia lines already said "Han encontrado muerto". (3) The
Ordinator greeting becomes "Fe verdadera, ley y justicia. Sigue tu
camino." It mirrors how the English teaches the topic, and it is the
Ordinators' own formula ("Una Fe Verdadera"). An AddTopic would teach
without the English's line. (4) The literal becomes `addtopic "puerta
cerrada"`. It slipped through by this path: the upstream translation
already renamed the topic and left the literal in its initial state
(58e569ca). The live English topic "locked door" kept the grant working
until entry 180's dupes gate (82e11976) wrote a DELETED stub for "locked
door". That stub deleted the English topic the literal still named, and
nothing checked AddTopic literals against deleted ids. `rename_topic.py`
was never involved, and it does rewrite AddTopic literals. `linkmap
learnable` now reports any AddTopic naming no live Spanish topic.

Rejected: reverting "fe verdadera" to "fe" (the 227 prefix hits of entry
206); an AddTopic for faith (the English teaches it through a spoken
line); "encontrado muerto" in Meralyn's own response (a self-echo teaches
nothing); another `*` or per-line keep row for any of the three.

Consequences: `linkmap learnable` reports 2032 ok, 0 lost, 0 dead-addtopic.
`links.tsv` gains 14 link rows and loses the 11 en-drop rows. In
`topic-graph-keep.tsv`, the 11 rows for centurion spider and found dead
are removed as stale. `topic-collisions-ok.tsv` gains one row
(centurión araña, 2702611209137626743). `topic-graph` reads 0/0/0 and
`topics` 0 problems. STATUS L01.
