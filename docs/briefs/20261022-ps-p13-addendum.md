# Player-sex split run ps-p13: addendum

Read `docs/briefs/20261021-player-sex-brief.md` in full first. It is the
brief of this run; this file adds the editor's notes for its 135 items.
Where the two differ, this file wins for these lines only.

The run carries out DECISIONS 444 (a rank about the player follows her
sex). A targeted reread of the player's rank found these lines, whose
verdict was `none`, and a sweep of the existing female twins found 40
that still put a masculine rank on her. Lines are in Morrowind (es)
unless a note names Tribunal (es) or Bloodmoon (es). Never change a male
line.

There are two kinds of item:

- **New twins** (95; `flags` start `player-sex:verdict:`). The twin starts
  as its male line's text; change what the verdict names.
- **Existing twins to fix** (40; `flags` start `player-sex-fix:`). The
  pair was accepted in an earlier run, but its twin still says a
  masculine rank about her. The flag says what to change. Change only
  that; the rest of the twin was accepted and stays.

## The rules (DECISIONS 444)

1. A rank name written out in the line and said of the player takes her
   sex, with its article and adjectives: "Una conjuradora del Gremio de
   Magos", "eres la gran maestra", "te nombraré nueva gran maestra",
   "maestra del Gremio", "archimaga", "ladrona maestra" (the glossary's
   forms), "caballera" (DECISIONS 277(1)), "consejera", "servidora",
   "guardiana", "hermana de la Casa". Do not reword around a rank that has
   a feminine: 444 rejected that.
2. A rank with one form for both sexes changes only its article:
   "Una aprendiz", "Una oficial", "a una cabecilla", "a la archimagíster".
   With no article, nothing changes.
3. A rank with no settled feminine is reworded so nothing agrees with it.
   In this run that is "factor" (four new twins and 1687916831263988386F)
   and "clérigo" (1204330962313544360F).
4. The `%PCRank` and `%NextPCRank` tags print the rank record's one name,
   so the tag keeps its form and the words around it are reworded so no
   article or adjective agrees with it (390(6), 393(4)): "Desde ahora
   eres %PCName, %NextPCRank.", "Tienes el rango de %PCRank de la Casa
   Redoran.", "¿Qué puedo hacer por ti, %PCRank?". This covers "un
   %PCRank" in a remark that means her (444(3)): "No tengo tareas para el
   rango de %PCRank", "alguien con el rango de %PCRank". Never write "una
   %PCRank" or "la %PCRank".
5. A rank held by someone else stays: the speaker's own ("Yo solía ser el
   maestro del Gremio"), a named holder ("el archimaestro Bolvyn Venim",
   "el gran maestro actual" Eno Hlaalu, "Fue el gran maestro" Vedam Dren)
   and a generic one ("al gran maestro de la Morag Tong lo ejecuta ... el
   nuevo gran maestro").

The reword a rule forces is a gender change, so the verifier's rule 1
accepts it.

## Notes on the new twins

The `why` in each flag says what the reread found. Where a flag's `why`
or the reread's suggested wording below differs from the rules above,
the rules win. The reread's wordings for the tag lines and the factor
lines stand; the others are replaced here.

### The tag lines (rule 4)

- Ascenso 471231169661325663F, 1524214181505124325F, 13223869023728562F,
  26171111263194021999F, 709316077159261875F, 819843582566224524F,
  1378729702645021565F, and 259773258536220260F (unirte al Templo),
  2739422849229063414F (Adraria Vandacia): "eres %PCName el
  %NextPCRank" -> "eres %PCName, %NextPCRank".
- 256993512447710148F, 14133143502354820053F, 10814449268322009F,
  2083432752205215749F: "para llegar a ser / convertirte en %PCName el
  %NextPCRank" -> "para ascender a %NextPCRank" (or "para llegar a ser
  %PCName, %NextPCRank").
- 3222514357912418028F, 575629792114811523F, 39813040109528715F,
  647816445164239167F, 9386255432717911047F, 17305274913023624645F:
  "eres un/el %PCRank de ..." -> "tienes el rango de %PCRank de/en ...".
  9386255432717911047F keeps "llegar a ser %NextPCRank".
- 21808289471808413086F "Tu rango es %PCRank, %PCName."; 2024180991865824980F
  "Ahora tu rango es %PCRank, y no debería asignarte tareas."
- 24588284502891012638F (Crassius, Greeting): "Desde ahora tu rango en la
  Casa Hlaalu es %NextPCRank."; "pastel de caramelo" stays.
- 3149413451924438F: "Si deseas ascender a %NextPCRank en la Casa
  Telvanni".
- 3104294602319818203F: "En una semana o dos volverás a ser %PCRank de
  pleno derecho." "cualquier %PCRank" has one form and stays.
- 1668115217884521023F, 2980832791150510933F: "¿Qué puedo hacer por ti,
  %PCRank?"; 2584955311486720318F "¿Y qué te trae por aquí, %PCRank?";
  8645196023238827264F (Ajira) "¿Qué le pides a Ajira, %PCRank?".
- "un %PCRank" that means her (444(3)): 8815193872095518737F,
  2665319200174794018F, 12572144892470120733F, 25623103982660214250F,
  58218803273127145F, 26152322701389323290F, 233647502054425429F,
  96971868859129593F ("ningún %PCRank" -> "nadie con el rango de
  %PCRank"), 2644889831725821001F, 5765101182746824529F, and
  4019180222525518104F (topic Ascenso, a reused id: keep `meta.topic`)
  "las tareas que se esperan del rango de %NextPCRank". Reword with
  "el rango de %PCRank", "alguien con el rango de %PCRank" or an address
  ("para ti, %PCRank"), whichever reads best.

### Ranks written out (rules 1 and 2)

- Tribunal (es) Hello (Voice; see "Voice" below): 30246100381916612533F
  "Una asociada del Gremio de Magos.", 132732248813330432F "Una aprendiz
  ...", 36602184336263277F "Una oficial ...", 144852811838010099F "Una
  evocadora ...", 1860113317476327488F "Una conjuradora ...",
  290429964282319605F "Doy la bienvenida a una hechicera del gremio.",
  4411139742345920021F "El Gremio reconoce a una cabecilla.",
  2419116568897129270F "... a una capitana.", 257318882556016957F "... a
  una bandida." Each keeps "Te doy la bienvenida." as it is.
- gran maestro: 5847148951351630818F "Ahora la gran maestra eres tú,
  %PCName."; 3187325367112827359F "La gran maestra eres tú.";
  24679268162514315733F "Sí, eres la gran maestra."; 888737321202418321F
  "te nombraré nueva gran maestra" (the tradition sentence stays);
  653425998161715931F "Ahora eres la gran maestra de la Casa Hlaalu.";
  14807917288444646F "Te nombraré nueva gran maestra de la Casa Hlaalu.";
  834312189174612450F "nombrarte próxima gran maestra";
  2452743022597673F "Si vas a ser la gran maestra de la Casa Hlaalu";
  22583368082715200F "si quieres ser gran maestra"; 1651986161721322751F
  "Para convertirte en gran maestra de la Morag Tong" ("el gran maestro
  actual, Eno Hlaalu" stays); 2300421021519828569F "ocupes mi lugar como
  gran maestra"; 27082252162155919761F "para llegar a consejera o
  incluso a gran maestra" ("Fue el gran maestro" is Vedam and stays).
- 19521436150109305F "cuando seas maestra excelsa de la Morag Tong";
  593723559356618458F "cuando seas maestra de la Casa Telvanni".
- archimago: 24899101441471519574F "Bueno, ahora la archimaga eres tú.";
  25123148251518918745F "tenga una archimaga que se preocupe por la
  erudición"; 195031247679408781F "nombrarte archimaga";
  11397209781241726043F "para ser archimaga"; 25470175241169431036F
  "¿Qué trae por aquí a la archimagíster?" (one form, rule 2).
- 1108822922702429812F "¿Tú eres la ladrona maestra?"
- 5931126441779123649F "convertirte en caballera de la Guirnalda de la
  Orden de Ebonheart"; 1987232117493827067F "para convertirte en
  caballera del Dragón Imperial".
- maestro del Gremio: 206235087521619388F "Ahora que eres maestra del
  Gremio" ("me siento honrado" is Persius and stays);
  10238289422125820051F "te nombraré maestra del Gremio".
- consejero: 2639124211311913208F "Te respaldaré como consejera de la
  Casa Redoran"; 275525138168019349F and 1147354543189521445F "hacerte
  consejera"; 42726710987518585F "cuando seas consejera";
  1975635751737631429F "Para llegar a consejera".
- servidor: 22177255061131127667F, 299011057147519792F,
  1895417279972315126F "convertirte en servidora Telvanni/Redoran/
  Hlaalu"; 29299247321543331428F "a menos que seas servidora o pariente
  de la Casa Telvanni".
- 1875411721122089040F "cuando seas guardiana en el Gremio de
  Luchadores"; 285766392810625159F "cuando seas hermana de la Casa
  Redoran".
- 12006133752972016106F "cuando seas madre de la Casa". This is the
  editor's provisional form for "House Father"; if it reads wrong to you,
  dispute it rather than reword.
- 1204330962313544360F (rule 3): "Vuelve a hablar conmigo cuando tengas
  el rango de clérigo del Templo."
- The factor lines (Bloodmoon (es), rule 3): 168293117125258500F "Ya tienes
  el rango de factor. No hay puesto más alto."; 8185135575641753F "Desde
  hoy tienes el rango de factor de la división de Roca del Cuervo ...";
  953354262273832504F "¿Qué? Tú mandas aquí. No recibes órdenes mías.";
  3188930835136513167F "Eso te deja a ti al mando, supongo."

### Other

- Tribunal (es) Almalexia 13828214294314048F, 1755810815117657402F,
  1939543631877012189F, 318711678474713472F, 2404318862651819657F,
  7221100682663725929F: "Solo un necio diría esas cosas" -> "Solo una
  necia diría esas cosas" (editor ruling). The six read the same.

## The existing twins to fix

Each flag names the change. In short: "maestra del Gremio" (and
"Felicidades, maestra %PCName") in eight twins; "gran maestra" in five,
two of which (1976331762827310505F, 7188160771830629224F) carry an older
verdict note that kept "gran maestro" under 390(6): DECISIONS 444
overrides it; "archimaga", "archimaestra", "caballera del Dragón
Imperial", "consejera", "capitana", "bruja", "novata", "operativa",
"título de maestra"; the factor reword in 1687916831263988386F; and Ranis
Athrys's 108410125782612181F, which still says "No tengo tareas para un
%PCRank" and is reworded by rule 4.

## Topic links

A feminine rank no longer starts with its topic id, so a twin that must
keep a link marks the word (the main brief's "Explicit links"):
`@gran maestra#` for "gran maestro", `@maestra del Gremio#` for "maestro
del Gremio", `@archimaga#` for "archimago", `@ladrona maestra#` for
"ladrón maestro", `@ascendida a operativa#` for "ascendido a operativo".
Mark only where the item's `links` list the topic and no other word in
the twin still links it. `phrase-forms.tsv` holds only "ascendida a
operativo" of these; append the rows you use. The old "ascendida a
operativo" row goes unused once 22194207702261424617F and
20813494252707603F change; the orchestrator prunes it after apply.

## Voice

The 9 new Tribunal (es) Hello twins and 9 existing ones are Voice lines
with no Spanish clip; each twin falls back to its male line's clip
(DECISIONS 415) and takes no marker. The four "Lancero y legionaria"
twins (2733827307666132740F, 21433278452848329161F, 1407628182211415018F,
6996112071539525271F) become "Lancera y legionaria." and the four
"Campeón y legionaria" twins (2130010009260328435F, 289981310164114895F,
9837232462341613132F, 1618818374766125421F) "Campeona y legionaria.";
each group reads exactly the same. 8993130123272927893F reads "Veo que
eres una bruja del gremio."
