# Writer 19 drafts (T8, twin drift)

## NNN. Twin drift swept; two kept groups (2026-09-23)

Context: TOOLING 229 ratcheted `twins groups` at 121 (122 after TOOLING 234,
back to 121 in A121) with the plan to gate at 0 once swept. Writer 19 swept all
121 groups of scratch/20260923-writer19-twins0.tsv in STATUS A123-A126
(232 records rewritten; choices in scratch/20260923-writer19-targets.py).

Decision: (1) Every copy of a drifting line takes one Spanish, chosen against
the English, the terms and the topic ids each copy must keep, not by majority.
(2) Two groups differ on purpose and stay apart, because each copy must say
something the other must not:

- Eno Hlaalu, English "With this Belt, you have returned all the Threads of
  the Webspinner..." (info 327162818482521907). Bethesda reused one INFO id
  in five Sanguine topics and wrote the item word by hand in each; "Belt" is
  right for Tiro firme sanguíneo (Belt of Sanguine Sure Flight) and wrong for
  Acecho sanguíneo (Shoes of Sanguine Stalking; filter item
  sanguineshoesstalking). The Spanish says "cinto" and "zapatos". "Con esto"
  for both was tried and fails lint: belt.legacy wants "cinto" wherever the
  English says belt. The sibling "With this ring" group was unified on "Con
  esto has devuelto..." (A124), the wording of the eleven "With this, ..."
  lines, since there the English "ring" also covered a belt (Impacto
  sanguíneo, Belt of Sanguine Smiting) and no term enforces "anillo".
- Vedam Dren, "Once our business is concluded, I will consider your
  advancement." The Morrowind copy 26003290602717310479 (topic Ascenso)
  says "consideraré tu ascenso", which links Ascenso, the Morrowind plugin's
  Advancement topic; the Tribunal copy 26392230222764727173 (topic Avance)
  cannot: there "ascenso" is a topic-graph stray (Tribunal's Advancement is
  "Avance"), so it says "consideraré subirte de rango". Both share "Cuando
  concluyan nuestros asuntos" ("asuntos" is Tribunal's business topic).

Rejected: a keep list for twin_drift.py (the task forbade inventing a
mechanism); renaming the Tribunal topic "Avance" to "Ascenso" to merge the two
(a topic-registry question beyond the sweep, possibly worth an owner look).

Consequences: `twins groups 2` in ratchet.tsv, the note naming both. Gating
twins at 0 needs either an exemption file for twin_drift.py (in the shape of
topic-graph-keep.tsv: speaker, English or id, reason) or the owner accepting 2
as the floor. Two topic-graph-keep.tsv rows added for Bols Indalen's "come
talk to me" twins (27729292201631324256, 9584147022979210220), the English
accident already kept for 2266616290512232662 (A123).

## Notes, not decisions

- On-Wan (Npc on_wan) is female. A125 fixed her Trasfondo lines ("Fui
  esclava... Estoy escondida"); "Soy un esclavo fugitivo" (0811
  limosnas_para_los_pobres, 168792232029707820) keeps the masculine because
  "esclavo fugitivo" is the topic id. A feminine rewording that still links
  would need the topic renamed; left alone.
- "Quinta/Cuarta/Tercera Prueba" casing is split across the corpus (e.g.
  18 "Cuarta Prueba" vs 7 "Cuarta prueba", 15 "tercera prueba" vs 7
  "Tercera Prueba"); no rule settles it. A125 kept "Quinta Prueba de las
  Siete Visiones", the majority of its group.
- Eno Hlaalu's Ligereza sanguínea copy of 30630224821256923463 has its own
  English ("So. You do not truly care...") and reads "Entonces... En el
  fondo, ..."; not a twin, left as it is.
