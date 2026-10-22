# Player-sex split run ps-p12: addendum

Read `docs/briefs/20261021-player-sex-brief.md` in full first. It is the
brief of this run; this file adds the editor's notes for its 22 lines.
Where the two differ, this file wins for these lines only.

A targeted reread (DECISIONS 443, Context) found these lines, whose
verdict was `none` but which gender the player under the rules and
DECISIONS 443. Each item's `flags` repeat the verdict; the notes below say what the editor expects. Lines are in
Morrowind (es) unless a note names Tribunal (es) or Bloodmoon (es). No
line is voiced, and no item holds a script; never change a male line.

## Groups that count her (DECISIONS 443)

A plural with "como tú" said to the player counts her in the group, in a
neutral remark or an insult alike, so the group agrees with a female
player (443(1)). A group the line places her in agrees too: "eres de
esos" becomes "de esas", "no eres de los nuestros" becomes "de las
nuestras" (443(2)). Change only the group's words; the rest of the line
stays.

- 932108451282930609F: "quizá los jóvenes como tú deberían probar ideas
  nuevas" -> "las jóvenes como tú". The speaker's own "soy viejo" and "A
  perro viejo" stay.
- 29884170711652327409F (Divayth Fyr): "pero no en los que son tan
  jóvenes como tú" -> "en las que son tan jóvenes como tú".
- 2811822118191877957F: "¿Qué, eres de esos amantes del lagarto
  asqueroso?" -> "de esas amantes". "tu amiguito" is the lizard and
  stays.
- 1381345251844718733F: "Esconderse detrás de simples sirvientes como tú"
  -> "simples sirvientas como tú". The Choice labels are neutral and stay.
- 2640199572654020499F (Greeting): "No eres de esos caciques del pueblo"
  -> "de esas cacicas del pueblo" ("cacica" is the standard feminine).
- 2768358951609618900F (Vedam Dren): "codo con codo con forasteros como
  tú" -> "forasteras como tú". The line links the topic "forastero", and
  "forasteras" no longer starts with it, so mark the word:
  `@forasteras#`. phrase-forms.tsv has a "forastera" row but no
  "forasteras" row; follow the main brief's "Explicit links" to add one.
- 191153171265434993F: "No eres de los nuestros." -> "No eres de las
  nuestras."
- 6534313421794514813F (Bloodmoon (es), a Skaal Greeting): "Como no eres
  de los nuestros" -> "Como no eres de las nuestras".
- 224922331640914658F (Tribunal (es), Geon Auline): "los zoquetes como
  tú" -> "las zoquetes como tú" (owner's example; "zoquete" keeps its
  form).
- 2458884461596521935F (Tribunal (es), Trels Varis, Greeting): "en
  aventureros como tú" -> "en aventureras como tú".
- 2661891033107710170F (Tribunal (es), Ten-Tongues): "Solo para clientes
  distinguidos como tú" -> "Solo para clientas distinguidas como tú".

## Advice with an adjective on "te" (DECISIONS 443(4))

- 2521731792966111939F, 161885324679832454F, 291629891287021266F,
  19239314151101228532F, 2200231351129827390F, 256681892893712889F
  (skooma): "te vuelve rápido y fuerte, pero torpe y estúpido" -> "te
  vuelve rápida y fuerte, pero torpe y estúpida". The six twins read the
  same in this sentence; the three ending "Eso estaría mal." and the
  three ending "no quiero tener nada que ver con eso." keep their own
  endings.
- 204622623729111807F, 19502326473064029723F, 821927189225231220F
  (greef): "te hace sentir fuertísimo" -> "fuertísima"; "torpe" stays.
  The three twins read exactly the same.

## Other lines

- 28134581168723745F (Kaushad): the player has been named Nerevarine, and
  "el Nerevarine no tiene nada que temer" points at her, so it becomes
  "la Nerevarine" (DECISIONS 390(1)). "Nerevarine" still links. "humanos
  como tú y yo" is about the vampires and stays; "estoy seguro" is the
  speaker and stays.
- 292531804432634565F (topic "unirte al Gremio de Luchadores"; the item
  carries `meta.topic`, keep it in the output): two changes. "el
  %NextPCRank" agrees across the rank, which prints the rank record's one
  form (DECISIONS 390(6), 393(4), 413(3)): reword the clause so no
  article or adjective agrees with the rank, for example "Ahora eres
  %PCName, con el rango de %NextPCRank del Gremio de Luchadores." or
  "Ahora eres %PCName, %NextPCRank del Gremio de Luchadores." The reword
  is forced by gender, so the verifier's rule 1 accepts it. And
  "cuando te sientas preparado" -> "preparada". "Gremio de Luchadores",
  "trabajo", "ascenso" and "Órdenes" must still link.
