# Draft: TR's lost topics "beetle shell", "skyrender venom", "horned beetle"

A draft for one batch on `tamriel-rebuilt`, applied after the reach fix
(`tools/mods/batch.py#Loaded.reach_problems`, TOOL-XXXX). It closes the three
`lost` rows of `layers/tamriel-rebuilt/keep/links-baseline.tsv` named in
STATUS.md ("TR lost topics").

## Evidence

An in-process probe read TR's English game (`tools/mods/batch.py#english_game`,
placed as `linkmap check` places it) and asked `topic_graph.Side.reaches` for
each link of each line. Every line here is said by class and needs the Local
`TR_Map`, so only an actor whose script declares it says the line
(references/openmw/apps/openmw/mwdialogue/filter.cpp#matchesStaticFilters
fails a Local filter on a script without the variable).

| Line | Class | Links the English makes for a speaker of the line |
| --- | --- | --- |
| 1003011711770017096 | Apothecary | beetle shell, and the topics already marked |
| 13125282155154521 | Alchemist | beetle shell, dreugh wax, skyrender venom, and the rest |
| 2557327877238696305 | Alchemist Service | beetle shell, and the topics 1003011711770017096 has |
| 2815422624756427905 | Apothecary Service | beetle shell, netch leather, and those of 1003011711770017096 |
| 17399184061978127202, 5329101268846295 | Savant, Savant Service | beetle resin, horned beetle |
| the other four beetle resin copies | Alchemist, Apothecary and their Service classes | beetle resin |

"beetle shell" and "horned beetle" are prefix links ("beetle shells",
"horned beetles"), which `linkmap learnable` counts. "dreugh wax" and
"skyrender venom" reach 13125282155154521 through tr_m7_torvic geondere, an
Alchemist whose script is T_ScNpc_Mw_Map7. "dreugh wax", "scales", "hound
meat", "kwama cuttle", "rat meat", "scrib jelly", "scuttle" and "shalk resin"
are answered only by the vanilla Anarenen (Alchemist Service) and Tendris
Vedran (Apothecary Service). Their scripts lack `TR_Map`, so they never say
these lines. `linkmap check` passes those markers only because rule 1 judges a
`link` row by the field test, which reads no Locals.

## Animal products (shown text unchanged)

Each edit only adds or drops markers, so the shown text and its player-sex
hash stay the same (TOOL-0804). No line needs a new verdict.

- 1003011711770017096: `caparazones de escarabajo` becomes
  `@caparazones de escarabajo#`.
- 13125282155154521: the same, and `veneno de rasgacielos` becomes
  `@veneno de rasgacielos#`. Its `en-accident` row for "skyrender venom"
  goes: its note says no Alchemist who says the list answers the topic, and
  Torvic Geondere does.
- 2557327877238696305: the same as 1003011711770017096. Drop `@cera de dreugh#`,
  `@escamas#`, `@carne de sabueso#`, `@saliva de kwama#`, `@cuero de netch#`,
  `@carne de rata#`, `@jalea de scrib#`, `@scuttle#` and `@resina de shalk#`,
  keeping each word plain.
- 2815422624756427905: the same drops, except `@cuero de netch#`, which the
  English owes here.

The text of 2557327877238696305 becomes:

> Los productos animales de valor comercial en @Morrowind# son los siguientes: piel y @carne de alit#, @caparazones de escarabajo#, @concha de cefalópodo#, @carne de cangrejo#, cera de dreugh, escamas de pez, piel y carne de guar, carne de sabueso, piel y @carne de kagouti#, huevo y saliva de kwama, caparazón y huevo de @cangrejo topo#, cuero de netch, carne y huevo de ornada, carne y concha de parastylus, plumas y carne de riscazor, carne de rata, jalea de scrib, @cecina de scrib#, scuttle, resina de shalk, veneno de rasgacielos, @jabón sload#, ojo de estrella y grasa de troll.

The batch's `links_new` adds the `link` rows for "caparazón de escarabajo"
(all four) and "veneno de rasgacielos" (13125282155154521), and drops the
`link` rows of the dropped markers. A new phrase-forms row:

    caparazones de escarabajo	caparazón de escarabajo	The plural of the topic "caparazón de escarabajo", in the animal products answers, whose English "beetle shells" teaches it (DEC-0300).

## Beetle resin (owner's choice, see below)

Option A, recommended: no reword. On the two Savant copies,
17399184061978127202 and 5329101268846295, `cornudos` becomes `@cornudos#`,
with the phrase-forms row:

    cornudos	escarabajo cornudo	The shown form of the topic "escarabajo cornudo" in the beetle resin answers, whose English "horned beetles" teaches it (DEC-0300).

The shown text is unchanged in all six copies, so they still agree and no
line needs a new verdict.

Option B, a reword of all six copies, so the copies agree:

> Las resinas de escarabajo son sustancias duras y solubles que se extraen de la coraza de los escarabajos azules, pardos y verdes, y de los @escarabajos cornudos#. Al igual que la resina de shalk, se usan como adhesivos y endurecedores para fabricar armaduras de pasta de hueso y de quitina, aunque para ese fin se consideran de segunda categoría.

The marker stays only on the two Savant copies. The other four keep the
words plain, since no speaker of theirs answers the topic (rule 6 would call
the marker dead). It needs the row `escarabajos cornudos	escarabajo cornudo`.
Player-sex verdict for all six: none (impersonal lore; it neither addresses
nor names the player).

Under either option, 1946263841335614549 and 686092312616618198 drop
`@resina de shalk#` and its `link` row. Only Anarenen and Tendris Vedran
answer "shalk resin", and neither says the line.

## After apply

Delete the three `lost` rows from `layers/tamriel-rebuilt/keep/links-baseline.tsv`
and the STATUS.md item. Then run `linkmap check` and `linkmap learnable` on
tamriel-rebuilt and tamriel-rebuilt-factions, `phrase-forms check` on
tamriel-rebuilt and the batch dry run.
