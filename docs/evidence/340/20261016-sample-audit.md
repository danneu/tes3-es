# Sample audit: the meaning-error rate in the regular text (2026-10-16)

Read-only. Nothing in src/ was edited. Purpose: to estimate how many
meaning errors remain in the text that DECISIONS 336-339 did not cover:
dialogue lines that are not keep-listed and not voiced, and books that are
not keep-listed. The estimate decides whether a full reread is worth it.

## Result in one paragraph

Readers checked 400 dialogue lines (11,913 English words) and 40 whole
books (33,353 English words), English against Spanish, sentence by
sentence. They found one meaning error, in a Morrowind-plugin greeting:
"Azura's Fool" became «Engaño de Azura», which is also a topic id. The
pooled dialogue rate is 0.25 errors per 100 lines (95% CI 0.04-1.4) and
0.08 per 1000 English words (95% upper bound 0.47). The books had no
meaning errors. Scaled to the population, that implies about 66 errors in
26,258 dialogue lines (95% range about 10-370), which is about 1 error per
11,000 English words. For the 268 books in scope, the pooled upper bound is
about 15. Band by band it is looser: up to about 75 by record count and
about 97 by word count. Nearly all of that looseness comes from the short
band (10-149 words), which totals only 7,230 words. A full reread of
about 880,000 English words would find roughly 10-370 dialogue errors,
plus a few in books. The point estimate is about 66, or 1 per 13,000
words read.

## Method

- Data: `just align` on 2026-10-16 (45,045 fields). The English comes
  from tmp/aligned.tsv. The Spanish, dialogue type and sound_path come
  straight from src/ JSON.
- Seed: 20261016, using Python `random.Random`. Each stratum's population
  is sorted (topic and id for dialogue, word count and id for books)
  before it is sampled. Scripts: `sample.py`, `chunk.py` and `rates.py` in
  /private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/
  (run `python3 sample.py /Users/dan/Code/tes3-es <outdir> 20261016`).
  The output (meta.json, dialogue.json, books.json, chunk files D0-D3 and
  B0-B7, brief.md, and results-*.md for each reader) is in that folder's
  `sample/` directory.
- The dialogue population has 26,258 lines:
  - DialogueInfo text of type Topic, Greeting, Persuasion or Journal.
  - No sound_path, so no Voice lines and no line with a clip.
  - Not in spell-nofix.txt or variety-keep.txt (ids compared
    case-insensitively).
  - English and Spanish both non-empty.
  - Plugin is the src/ directory that holds the record. The populations
    are Morrowind 19,133, Tribunal 3,569 and Bloodmoon 3,556 lines.
  - The 400 lines were split in proportion to plugin size: 292, 54 and 54.
    In the sample, that is 253 Topic, 74 Greeting, 69 Journal and 4
    Persuasion lines.
  - No id was sampled twice.
- The book population is 268 books:
  - Book text, not keep-listed, both sides non-empty.
  - Excluded: 128 books under 10 English words once HTML tags are
    stripped (labels and placeholders). The book rates cover the
    remaining 268 of 396.
  - The books were split into four bands by English word count, and 10
    were sampled from each band. The bands do not have equal sampling
    fractions, so the overall book figures weight each band.

| Band | Population | Pop. EN words | Sampled | Sample EN words |
|---|---|---|---|---|
| 10-149 words | 132 | 7,230 | 10 | 596 |
| 150-599 words | 56 | 20,312 | 10 | 3,388 |
| 600-1499 words | 54 | 55,204 | 10 | 10,513 |
| 1500+ words | 26 | 55,431 | 10 | 18,856 |

- Reading:
  - Twelve Opus readers worked from one shared brief (sample/brief.md):
    four dialogue chunks of 100 lines and eight book chunks of about
    3,000-5,000 words.
  - The brief's categories were MEANING ERROR, MINOR and OK. It said not
    to count style or register. Readers ran `just ctx` and `just en` when
    the sense or the alignment depended on context.
  - Readers reported no alignment doubts.
  - Every MEANING ERROR a reader raised was checked again by the
    orchestrator against the English and its context. Each span was
    re-checked with `rg -c -F`.
  - The orchestrator also read D2 items 201-244 independently and found
    nothing.
- Recall check:
  - Two chunks got a second, independent reader each: D1 (100 lines) and
    B5 (4 books, about 5,000 words).
  - Both readers of each chunk found 0 meaning errors. So the error
    count gives no capture-recapture estimate.
  - On MINOR items, D1's readers found 3 and 4, and shared 3 of the 4
    distinct items. B5's readers found one item each, and the two did not
    overlap.
  - So recall looks good for plain slips in dialogue. For nuance in books
    it is unmeasured. Treat the counts here as a lower bound.

## Rates

Errors per 100 records use a Wilson 95% interval. Errors per 1000 English
words use an exact Poisson 95% upper bound. Implied totals are the sample
rate times the population, with the upper bound of the interval.

| Stratum | n | EN words | Errors | per 100 rec (95% CI) | per 1000 words (95% upper) | Pop. n | Pop. words | Implied errors (upper) |
|---|---|---|---|---|---|---|---|---|
| Dialogue Morrowind | 292 | 9,073 | 1 | 0.3 (0.1-1.9) | 0.11 (<= 0.61) | 19,133 | 566,072 | 66 (<= 366 rec; <= 348 words) |
| Dialogue Tribunal | 54 | 1,332 | 0 | 0.0 (0.0-6.6) | 0.00 (<= 2.77) | 3,569 | 89,435 | 0 (<= 237 rec; <= 248 words) |
| Dialogue Bloodmoon | 54 | 1,508 | 0 | 0.0 (0.0-6.6) | 0.00 (<= 2.45) | 3,556 | 87,381 | 0 (<= 236 rec; <= 214 words) |
| Dialogue, all | 400 | 11,913 | 1 | 0.25 (0.04-1.4) | 0.08 (<= 0.47) | 26,258 | 742,888 | 66 (<= 368 rec; <= 347 words) |
| Books 10-149 words | 10 | 596 | 0 | 0 (0-27.8) | 0 (<= 6.19) | 132 | 7,230 | 0 (<= 37) |
| Books 150-599 words | 10 | 3,388 | 0 | 0 (0-27.8) | 0 (<= 1.09) | 56 | 20,312 | 0 (<= 16) |
| Books 600-1499 words | 10 | 10,513 | 0 | 0 (0-27.8) | 0 (<= 0.35) | 54 | 55,204 | 0 (<= 15) |
| Books 1500+ words | 10 | 18,856 | 0 | 0 (0-27.8) | 0 (<= 0.20) | 26 | 55,431 | 0 (<= 7) |
| Books, weighted | 40 | 33,353 | 0 | 0.0 | 0.00 (pooled upper <= 0.11) | 268 | 138,177 | 0 (<= ~15) |

The dialogue sample is proportional, so pooling it needs no weights. The
plugin intervals are wide because each plugin has only 54 lines; the
pooled row is the one to use. For books, a band's records interval is
wide (10 per band), but the word-based bound is tight: 0 errors in 33,353
words gives at most 0.11 per 1000 words. That pooled bound holds for the
long books, which carry most of the words and most of the sample. The
sample read about 34% of the 1500+ band's words but only about 8% of the
10-149 band's (596 of 7,230). The honest book bound is therefore the sum
of the band bounds: up to about 75 errors by records, or about 97 by
words. Of that, 37-45 comes from the short band.

For comparison, the minor rate is about 2.75 per 100 dialogue lines
(11 distinct items in 400 lines). The books had 6 MINOR items, counting the
downgraded Kherakah item and the item only B5's second reader found. That
is about 0.18 per 1000 words.

## Meaning errors

### E1. DialogueInfo 2113134302501210239 (Morrowind plugin, Greeting 1, Dagoth Ulen; English from Bloodmoon.esm)

- File: src/Espanol - Morrowind/31_Dialogue/2859_Greeting_1.json
- EN: "Look! It's Azura's Fool! Look at you. Not a real thing at all. Just a
  pathetic puppet of prophecy."
- Current span: «Es el Engaño de Azura» (rg -c -F: 1 in the file).
- Proposed: «Es el Necio de Azura». It names a person, Azura's dupe, as
  the next sentences ("puppet of prophecy") require. The topic file's own
  line («te sorbió el seso con sus bonitas profecías») confirms the
  sense.
- Rejected: «Bufón de Azura». A bufón is a jester, someone who entertains
  on purpose. The English means someone who was taken in.
- "Necio de Azura" occurs nowhere in src/ (rg -c -i: 0), so the rename
  would not collide with another phrase.
- Why: "Fool" is the player, Azura's dupe. «Engaño» means "deception" or
  "trick", so the epithet names an act, not a person.
- Caveat: «Engaño de Azura» is a topic id
  (src/Espanol - Morrowind/31_Dialogue/2036_Engaño_de_Azura.json). It
  occurs only in this line and its topic file. The fix is a rename
  through scripts/rename_topic.py, not a text edit. linkmap/links.tsv
  has the row `link	2113134302501210239		Engaño de Azura`, which must
  follow the rename (if rename_topic.py does not update it). There is no terms/
  entry and no DECISIONS entry. The rendering dates from the initial
  commit (58e569ca), so no ruling chose it.

## Downgraded on review (not counted)

- Book bk_nchunaksfireandfaith (B7 reader's error):
  - Span: «vida venidera, allí donde ni la división planar» (rg -c: 1).
  - The reader read the "where neither planar division ..." clause as
    describing Kherakah. The English "giving consideration to their
    place in the life to come, and where neither ..." is itself
    ambiguous, and the Spanish keeps that ambiguity.
  - MINOR at most. The reader's option was «vida venidera, en una ciudad
    donde ni la división planar».
- DialogueInfo 898042363129026796 (MV_SlaveMule journal):
  - «no era el esclavo». Rabinna is female, and the next clause says «la
    había obligado».
  - This is MINOR, not an error. The generic masculine is a fair
    reading, and the referent is unchanged.
  - The same span appears in the sibling entry at line 100 of
    0447_MV_SlaveMule.json (rg -c: 2). A fix would read «no era la
    esclava» in both.

## MINOR items

Dialogue:
- 68333529153802365: «la copa Amarga». The settled term is "Copa
  Amarga". The span appears twice (a twin line).
- 245311060310745346: «¡Lord, Madre y mago!». The book copy has "Mago".
- 898042363129026796 and its twin: «no era el esclavo» (see above).
- 1225229167227159949: «El n'wah debe morir y su carne». The English is
  plural; the Spanish singular is generic.
- 1626524535912927357: «mercancías comerciales queridas por los Zainab».
  A calque; «qué mercancías quieren los Zainab». Both D1 readers found it.
- 158791326429969956: «quiero saber dónde está» for "let me know".
  «avísame». Both D1 readers found it.
- 271739161154546336: «no faltan las jaulas gigantes» for "often
  include". Too strong. Both D1 readers found it.
- 5594065291889243: «esto es justo lo que busca Caius Cosades» for "the
  sort of thing". Found by D1's second reader only.
- 235732575419158408: «Se contrae de las bestias corprus» drops "may"
  (rg -c: 5, a repeated line in the topic).
- 2651780731598015298 (Bloodmoon, CO_7): «para que viva en paz con su
  familia» for "in comfort".
- 1675676051538012168 (Bloodmoon, BM_WildHunt): «Propone que hagamos el
  trabajo juntos». A near-calque; «trabajemos juntos».

Books:
- bk_nchunaksfireandfaith: the Kherakah clause (see above).
- bookskill_conjuration5: «La carga del guerrero» for "The Warrior's
  Charge" (rg -c: 2, the name and the title). The pun on wards is lost;
  the body says «protegidos».
- bk_great_houses: «debido cuidado y esmero» for "due care and
  earnestness". It loses "seriousness".
- bk_a1_11_zainsubaninotes: «jóvenes y pequeños» copies "young and small"
  literally; «grandes y pequeños».
- bk_wordsclanmother (first B5 reader): the title «Palabras de la madre
  del clan Ahnissi» reads Ahnissi as the clan; «la madre de clan
  Ahnissi».
- bookskill_unarmored1 (second B5 reader): «Hace demasiado tiempo que no
  frecuentas» adds a reproach; «Hace mucho tiempo».

## What this says about a full reread

- The meaning-error density left in the regular text is low. The
  estimate is about 0.1 per 1000 English words in dialogue, with a 95%
  upper bound near 0.5, and below about 0.1 in books.
- Earlier passes found far denser errors in the 36 Lessons (about 300 in
  36 sermons, DECISIONS 337). The difference fits those texts being
  obscure, archaic and never read for sense, while the regular prose had
  several review passes.
- The one error found is a topic-id epithet from upstream. One finding is
  too few to say where the rest of the errors sit.
- A cheaper target than a full reread is the short-book band. All 132
  books add up to only 7,230 English words, and they hold most of the
  book uncertainty. Reading the whole band would close that gap for
  under 1% of the effort of a full reread.
- The readers' recall is only a lower bound. Even if they found only
  half the errors, the pooled dialogue figure would stay below about 1
  per 1000 words.

## Sample ids

Dialogue (seed 20261016):
- Morrowind: 292 ids.
- Tribunal: 54 ids.
- Bloodmoon: 54 ids.
- All are listed in
  /private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/sample/ids.txt
  and reproduced below.

Morrowind dialogue:

    23266132272304619985  Greeting  Greeting 5
    1815625659876515747  Topic  unirte al Templo
    25345712215749113  Topic  protegerte contra los bandidos
    495020993237137091  Topic  el Extraño
    68333529153802365  Topic  trabajos
    32543167861531928609  Topic  Santuario Sagrado
    13125145792237029688  Topic  hechizos de armadura vinculada
    2463271141283621259  Greeting  Greeting 9
    2113134302501210239  Greeting  Greeting 1
    245311060310745346  Topic  robaron todas mis mercancías
    1922598322211921586  Topic  Lord Irarak
    22696235272170916089  Topic  santuarios
    151241739912283531  Topic  Negativa sanguínea
    9005325072360828695  Topic  Chimarvamidium
    14116221382001722810  Greeting  Greeting 9
    206802147221039148  Topic  Custodia sanguínea
    16981214271045313693  Journal  A2_1_MeetSulMatuul
    28174217073020031061  Topic  mi oficio
    16451183322963522262  Topic  antepasados
    1047323760231364115  Topic  viajar juntos
    7995124232821531426  Topic  duelo
    15361222941753127625  Topic  apelación a la ecuanimidad
    916136663079111094  Topic  cuenco de plata perdido
    1331410032266527236  Topic  mensaje codificado
    14745209621699217101  Greeting  Greeting 5
    252811350929112745  Topic  flor de kanet dorada
    7104163042119422624  Topic  escritos de Galur Rithari
    12364290582000725432  Topic  adalid Redoran
    1366544201128732001  Topic  Cuotas del Gremio
    2267420164175987365  Topic  pequeño secreto
    197430540143086142  Journal  MG_Advancement
    14767102902382724745  Journal  B1_UrshilakuKill
    8980213482990882253  Topic  mi oficio
    65137721909513968  Topic  Islas Ascadian
    2781848742004324997  Topic  unirse a nosotros
    2232578973982204  Topic  precio a tu cabeza
    932480133037325228  Topic  Sotha Sil
    4156177692815531667  Greeting  Greeting 5
    2618730816270503334  Greeting  Greeting 5
    1381345251844718733  Topic  Maleficio Negro
    5793162902726325709  Topic  recados
    3584130857737979  Topic  tareas
    5220782387786382  Greeting  Greeting 5
    1225229167227159949  Greeting  Greeting 1
    1902598261730910628  Topic  deuda monetaria
    3123917090226584833  Topic  hechizos fortalecedores
    63852583145327472  Topic  mi oficio
    3098231183155554214  Topic  Empalamiento sanguíneo
    890437393252331801  Topic  Puerta Espiritual
    256787921602023795  Greeting  Greeting 5
    1562257522495818343  Greeting  Greeting 5
    14007870565525408  Greeting  Greeting 7
    745815156108126115  Persuasion  Service Refusal
    320114617757622224  Topic  Zapatos de Santa Rilms
    12560149042482210158  Greeting  Greeting 4
    15234304271913320283  Topic  malahierba
    25257133392311413131  Topic  adalid Hlaalu
    15738326681536917819  Topic  Coliseo
    701879142185118698  Topic  Dahrk Mezalf
    270059039198191411  Persuasion  Taunt Success
    2493620117244669532  Topic  Grazelands
    3261999681289029667  Topic  adalid Redoran
    308434402258354687  Journal  DA_Sheogorath
    18411192701745523741  Topic  tradiciones de Morrowind
    6978317421541322049  Topic  Dagoth Ur
    1996065662610329587  Topic  compasión
    27623229023092931167  Topic  Dagoth Ur
    19657206192968328008  Greeting  Greeting 5
    30414152393112717643  Topic  donar 500 draques
    1675325247803219704  Topic  pociones de misticismo
    1147354543189521445  Greeting  Greeting 5
    1739928260122525961  Topic  Gremio de Luchadores
    493528812644925391  Topic  Sexta Casa
    898042363129026796  Journal  MV_SlaveMule
    875184162999524879  Journal  TG_RedoranCookbook
    11822143701769616883  Topic  Tel Fyr
    5038160252747222583  Topic  guar
    75387871729862  Topic  Daedra
    179409836325685722  Greeting  Greeting 5
    79189961011616681  Topic  problema con bandidos
    11041169502595721140  Topic  guía del gremio
    7323177532032227252  Journal  Town_Ald_Bivale
    2493795452649029236  Journal  IC10_estoril
    5022877933912689  Topic  mi oficio
    284764474298931906  Topic  Ashlanders
    1356145981950525701  Topic  informes robados
    10476277361196912742  Topic  ordenanzas
    136252411430029224  Topic  Dagoth Ur
    305056023160002464  Topic  cuenco de plata perdido
    2923771951554016538  Topic  fondos malversados
    266517651402330557  Topic  Boyantes Armiger
    46022140150889270  Topic  Sexta Casa
    1122020813597119807  Topic  escapa
    99511775063211044  Journal  FG_TongueToad
    127375835222129100  Topic  mujer de Hrundi
    1134621824134899520  Topic  deuda por pagar
    2166660891700115726  Topic  deudas de reparación de armadura
    1487117122712126324  Topic  sujamma
    2741732098168786965  Topic  sales de hielo
    9994018184987189  Topic  Skyrim
    21336241973127526375  Journal  HR_MudcrabNest
    3215724939241965499  Journal  MV_DeadTaxman
    1620824210803519460  Topic  Hlaren Ramoran
    750076162178125525  Topic  baya
    1795163191477621951  Topic  adalid Telvanni
    148792839765926703  Journal  A1_6_AddhiranirrInformant
    264492841261269880  Topic  Ascenso
    17483127032878823127  Topic  donar brandy cyrodílico
    216403991592623552  Journal  DA_Boethiah
    278501773929576858  Journal  IC9_Argonian_alms
    7884231793255218654  Topic  rubí
    18782319792185729046  Journal  MT_WritGuril
    596087961075116800  Topic  últimos rumores
    32385785175393228  Topic  Bragor Zapatos-Nuevos
    262260712493312752  Topic  Último enano vivo
    211861512974930461  Topic  Lengua-de-Sapo
    4260299941594727660  Topic  tradiciones de Morrowind
    22801224281918912297  Topic  Gremio de Ladrones
    2890920405205744078  Topic  fortaleza
    26135324193087718394  Persuasion  Service Refusal
    21297315101350225327  Journal  HT_FireAndFaith
    656107832777416909  Topic  necromancia
    2853824025185293717  Journal  FG_DissaplaMine
    21517185743027323784  Journal  HR_MadMilk
    31514197133829476  Greeting  Greeting 1
    198875951187315187  Topic  Anillo de Brallion
    3108017399551917627  Topic  Mina Vassir Didanat
    9295286583225417680  Greeting  Greeting 9
    4899167102529916037  Topic  unirse a nosotros
    1509231550499427378  Topic  renta y tributos
    12870121092178015334  Topic  hachas
    12988184232230918156  Topic  Dahrk Mezalf
    9446249562547513551  Topic  Ascenso
    27145262732100515713  Greeting  Greeting 5
    316928859187854758  Journal  VA_VampAmulet
    22373205602026027035  Topic  burocracia
    19257837106626955  Journal  IC10_edwinna
    1626524535912927357  Topic  trabajo
    3067862222658526395  Greeting  Greeting 1
    34521107320161656  Topic  esposo desaparecido
    29136249142840622041  Topic  tradiciones de Morrowind
    230959613553813218  Journal  HR_DagothTanis
    29102882426187076  Topic  culto imperial
    14831200351236920210  Greeting  Greeting 2
    8070195822217011416  Greeting  Greeting 7
    1606822183162028376  Topic  Casa Dres
    16751211661696030340  Journal  A2_1_MeetSulMatuul
    257234559237286931  Greeting  Greeting 5
    2792423678156007998  Greeting  Greeting 9
    2304131803256723287  Greeting  Greeting 9
    1446748261077814141  Topic  Morag Tong
    338511016186313421  Topic  dialogar
    1419312496317607602  Topic  atributos fundamentales
    2498952861388531122  Topic  unirte al Gremio de Ladrones
    600369532483928811  Topic  calumnia
    6620313491186629988  Topic  hacer un trato
    2773691233123032421  Topic  vocal
    8556272091103422420  Topic  Trebonius
    1347041952164610802  Topic  trabajo
    1972626665178199941  Journal  MV_ParalyzedBarbarian
    530791015206434  Topic  Seyda Neen
    154611115987654903  Topic  mi oficio
    2015026164306208821  Topic  sabuesos nix salvajes
    854610607761931976  Topic  Madura Seran
    1419286822419213889  Topic  contratos mineros de Caldera
    2055410287109413890  Greeting  Greeting 5
    335020285802520647  Topic  enfermedad de plaga
    32680576050924277  Greeting  Greeting 5
    24744151842199510013  Topic  últimos rumores
    2563717988255054321  Topic  Ascenso
    587689581868813667  Topic  concertar una reunión
    136114523145832580  Topic  tareas especiales
    2537347112881121228  Topic  adalid Hlaalu
    1488635072214910475  Topic  pequeño consejo
    2973520059636313520  Topic  Misión argoniana
    29426176672253926672  Topic  limosnas para los pobres
    262221618540476941  Greeting  Greeting 1
    91152797148330269  Topic  asesinato y el crimen
    278517941397723926  Topic  pociones curativas
    25957198471077212354  Topic  pequeño consejo
    271739161154546336  Topic  estilo urbano de torre Telvanni
    13593312383032325874  Greeting  Greeting 5
    1721214471250220723  Persuasion  Service Refusal
    1266284481779822971  Topic  pago atrasado
    1758917131741731483  Greeting  Greeting 1
    1271227115311616258  Topic  Beden Giladren
    2530227721720520  Greeting  Greeting 7
    1275730384197348258  Topic  contratos mineros de Caldera
    1232025441586514082  Greeting  Greeting 2
    5594065291889243  Journal  A1_6_AddhiranirrInformant
    1436280762784821358  Topic  Banden Indarys
    2159810269257649  Journal  EB_Deed
    2097815011362721296  Journal  B4_ErabenimsunKill
    2449331694804319684  Greeting  Greeting 9
    127752360555217824  Topic  Ralen Hlaalo
    158791326429969956  Topic  anillo
    19547298742003924255  Topic  profecías Nerevarine
    1499628033784910528  Topic  mi amigo
    175326978173219929  Greeting  Greeting 5
    31272184055332464  Topic  Lugrub gro-Ogdum
    24835183512938719766  Greeting  Greeting 1
    718620172143564504  Topic  el baile
    1838321353104505174  Topic  Mathis Dalobar
    212014581175726572  Journal  HH_BankFraud
    2394692293780509  Topic  adalid Redoran
    14934293243148924082  Journal  TT_MaarGan
    23349133371819718119  Topic  antepasados
    16557223191830611020  Topic  corrupción
    9943195281391319622  Topic  daño a atributos
    22369270831671919906  Topic  Addhiranirr
    290382292946215260  Topic  Nerevarine
    1053123401240582096  Topic  asuntos delicados
    196287825728868  Greeting  Greeting 0
    2678712498160908849  Topic  sueños perturbadores
    157921037894023261  Topic  últimos rumores
    2157123529294972881  Topic  deudas de reparación de armadura
    1144928575323056655  Topic  culto imperial
    2909616194698711780  Topic  Bragor Zapatos-Nuevos
    2528519293960621012  Greeting  Greeting 1
    2741439121360216603  Topic  cuenco de plata perdido
    260122322925243696  Topic  Casa Telvanni
    181518787389124731  Topic  estoy enfermo
    143922153952227323  Topic  pago atrasado
    338828347303259616  Journal  HT_Monopoly
    28461657215992978  Topic  vulnerabilidad
    235732575419158408  Topic  Chancro de ceniza
    15039161481941710809  Topic  compartir un querer
    3136811167184502515  Topic  Ashlanders
    178152368319721367  Topic  fibra de kresh
    1502998911577228069  Topic  arco corto
    1752844581751319551  Journal  DA_Sheogorath
    28768140802897712352  Topic  enfermedad de corprus
    12402135751536128563  Topic  esclavitud
    14624315131174620048  Greeting  Greeting 7
    12581268941145729234  Topic  Nórdico
    10767131922673432549  Topic  n'wah debe morir
    768822771318226322  Greeting  Greeting 5
    2195163121578613215  Topic  Sheogorad
    27822114902518215225  Greeting  Greeting 5
    9828261292346324867  Topic  Odirniran
    3268218621158529590  Topic  Dagoth Ur
    25696167542081723982  Greeting  Greeting 9
    13300271141681525597  Topic  cargamento de ébano
    105762705172818140  Topic  escultor
    31955135431556021582  Topic  Morrowind
    6526210061533224512  Topic  Muro Sur
    8978318732960015027  Greeting  Greeting 9
    127285728656021157  Journal  IC2_Muck
    2294222138684220487  Topic  pulpa
    2262090252431214076  Topic  Yngling Medio-Troll
    2496610693542231715  Topic  santuario Ilunibi
    12221252512500912603  Topic  rebelión de esclavos
    31725309361540014739  Greeting  Greeting 5
    28553310901496231627  Topic  ritual impío
    13516202222784812605  Topic  vecinos argonianos
    23625226092203132423  Journal  MV_MonsterDisease
    2511233862310428839  Topic  desintegración
    16141513967716215  Topic  Articulación pétrea
    870214545525920274  Topic  Dagoth Ur
    286554379116514881  Greeting  Greeting 9
    64082811816570276  Topic  cieno
    692718076337411945  Topic  campamento Zainab
    20560205602327720443  Greeting  Greeting 6
    1953226065573929510  Topic  renta y tributos
    3199124815949424497  Topic  Rufinus Alleius
    32294599181092411  Topic  tres culturas principales
    17992260512256100  Topic  necesitan esposas
    1565842222465521052  Topic  adalid Telvanni
    830160843218527715  Topic  Sjoring Corazón-de-Piedra
    295717353035323890  Topic  contratar guardias
    2293026742673046  Topic  Vodunius Nuccius
    23042042403711932  Greeting  Greeting 5
    402698392727712135  Journal  EB_Pest
    98311051906912443  Topic  arma contundente
    24702137811180913386  Greeting  Greeting 7
    22462173461938525337  Topic  Caryarel
    13188310301546525646  Topic  Shurinbaal
    11761285221415415102  Topic  Templo
    626924454268633953  Topic  agente del Censo e Impuestos
    50942449568778191  Journal  FG_AlofsFarm
    2961864531945232277  Topic  fijando los precios
    28025251212784320756  Topic  lo que diga Manirai
    590390582980813436  Greeting  Greeting 5
    9486284662602111834  Topic  Costa Amarga
    1516171072954725739  Topic  ropas nuevas
    16061223121741414966  Topic  trabajo
    62042552390731785  Topic  Guril Retheran
    9620254502119415234  Topic  Comida
    25377313742696812970  Journal  B2_AhemmusaSafe
    25995252272311723701  Topic  fortuna
    24615213901071824081  Greeting  Greeting 5
    137022634963992878  Greeting  Greeting 5

Tribunal dialogue:

    3050822097445427463  Topic  muerte del rey Llethan
    251503220361628131  Topic  muerte del rey Llethan
    20983281601960730060  Journal  MS_Adulterer
    18643190142627330170  Topic  Nerevarine
    25769127661071629949  Topic  Dilborn
    30990172302627631518  Topic  Almalexia
    5378100243758524  Greeting  Greeting 1
    1937125857173148908  Topic  muerte del rey Llethan
    2907861252212316385  Topic  complot
    2338313372265959102  Journal  HR_CultElimination
    268742666565526806  Journal  TR09_Granny
    59809181197121642  Topic  Goval Ralen
    25224297942942128040  Topic  asustado
    22830889126625415  Topic  piezas de la espada
    1471615591391915114  Journal  HH_EscortMerchant
    5151192022486220489  Greeting  Greeting 1
    1325274161107022739  Greeting  Greeting 1
    20563277641573612233  Greeting  Greeting 1
    283015760361724763  Journal  IC26_AmaNin_free
    28792104583252322149  Greeting  Greeting 1
    17531312191488331465  Topic  Ofertas Especiales
    6021267971569632552  Topic  Juicio de Veloth
    278793925100327360  Topic  Marena Gilnith
    27351209512701919961  Greeting  Greeting 1
    1504425839234668384  Journal  A1_Sleepers_Daynasa
    82681959087332391  Journal  MT_WritVendu
    31768376308175259  Journal  MS_MatchMaker
    349877621101730320  Topic  Almalexia
    3429126373847169  Journal  MS_HolyElf
    12915203701319926014  Topic  Espada bipolar
    20864178043087331960  Journal  TR_DBAttack
    23638889645511073  Journal  TR08_Hlaalu
    243001923878523820  Topic  escritor anónimo
    21843311061057316841  Journal  IC27_Oracle_A
    209661416210988332  Topic  Protección de Eleidon
    119908176102382733  Topic  deslealtad entre los guardias
    11210183761801730419  Topic  evidencia de conspiración
    32072137762325725940  Journal  MS_Warlords
    3115430843128878809  Topic  Guardia Real
    45681620690808771  Topic  Golena Sadri
    1392327964637821771  Topic  Asciene Rane
    4231167541680530002  Journal  MS_JobHunt
    1944308643252616338  Journal  HR_Shurinbaal
    1821359032060022632  Journal  MT_WritYasalmibaal
    2038858512663100  Greeting  Greeting 9
    19137490125553988  Greeting  Greeting 1
    1055222522112385500  Topic  armadura de vidrio
    27110279162244231934  Greeting  Greeting 1
    2233987852408728955  Journal  MS_BarbarianBook_B
    2720923242218723111  Greeting  Greeting 1
    19024155832162832304  Greeting  Greeting 1
    27729292201631324256  Topic  armadura de adamantio
    2961311794199375738  Greeting  Greeting 1
    907110961059216987  Greeting  Greeting 1

Bloodmoon dialogue:

    6106229951715127507  Topic  Mirisa nunca volvió
    358025630153776651  Topic  explicación
    26490191241434610216  Topic  moral por los suelos
    19431288741906912213  Topic  desvelo eterno
    3272861561086113544  Journal  CO_9
    313774185293056124  Topic  Aesliip
    13987101732953711215  Journal  HR_KoalCave
    2768328386122845506  Topic  Korst Ojo-de-Viento
    1789859162117631166  Topic  capitán Carius
    14640243481696032392  Greeting  Greeting 1
    8343229521532419556  Topic  Tótem de la Garra y el Colmillo
    2398417763206421432  Greeting  Greeting 1
    14184102932148614970  Topic  armas de contrabando
    9444271743031520109  Journal  BM_Earth
    2687720941200519352  Journal  BM_CursedCaptain
    2651780731598015298  Journal  CO_7
    21227179221687319207  Greeting  Greeting 1
    24230310401350118095  Topic  asuntos del Salón del Aguamiel
    26434127311762610283  Topic  moral por los suelos
    1317231097764923730  Journal  HT_AurielBow
    185683669264577191  Greeting  Greeting 1
    1382723294641421474  Journal  BM_BearHunt1
    13019245842716420349  Journal  FG_KillHardHeart
    1229315102091324728  Topic  Korst Ojo-de-Viento
    22811235611974719250  Topic  Roca del Cuervo
    22213220833157921282  Topic  armadura de Stalhrim
    19163232272024511109  Journal  MG_WiseWoman
    23371258162021527718  Topic  algo de investigación
    1638111468175893831  Greeting  Greeting 1
    12282811949407850  Topic  armadura de oso de las nieves
    8248418278123837  Topic  listo para partir
    48272379267125847  Topic  revuelta
    1151425812429914221  Greeting  Greeting 1
    66963342383619252  Journal  HR_Archmaster
    244120674126719838  Journal  CO_1
    679470891973427166  Greeting  Greeting 1
    9024608130432561  Topic  investigar un crimen
    2986585651136017810  Topic  armadura de Stalhrim
    25177217011050521742  Topic  Mirisa nunca volvió
    21361145392432823191  Journal  BM_Trial
    14285612267612895  Topic  informe
    23144266931440016258  Topic  armadura de lobo de las nieves
    364625860607322551  Greeting  Greeting 1
    128028663279539098  Greeting  Greeting 1
    19810142141839813509  Journal  BM_Falmer
    1091322887126638188  Greeting  Greeting 1
    22149270561687231907  Journal  TG_SS_Generosity1
    30576257311735923054  Topic  armadura de lobo de las nieves
    1553571023099023471  Journal  BM_WomanScorned
    5078217341570120313  Journal  BM_Stones
    15634282612659120813  Greeting  Greeting 1
    1675676051538012168  Journal  BM_WildHunt
    31630511262982112  Topic  asignación
    187183601305522903  Topic  armadura de oso de las nieves

Books:

    10-149 words  bk_notefromirgola
    10-149 words  bk_ynglingletter
    10-149 words  bk_6thhouseravings
    10-149 words  bk_a1_2_introtocadiusus
    10-149 words  writ_navil
    10-149 words  sc_jeleen
    10-149 words  bk_landdeed_hhrd
    10-149 words  bk_pillowinvoice
    10-149 words  bk_treasuryreport
    10-149 words  note to hrisskar
    150-599 words  bk_a1_11_zainsubaninotes
    150-599 words  bk_seniliasreport
    150-599 words  bk_saryoni_note
    150-599 words  bk_reflectionsoncultworship...
    150-599 words  bookskill_conjuration5
    150-599 words  bk_lustyargonianmaid
    150-599 words  bk_vampiresofvvardenfell1
    150-599 words  bk_easternprovincesimpartial
    150-599 words  bk_nchunaksfireandfaith
    150-599 words  bk_thelostprophecy
    600-1499 words  bookskill_speechcraft4
    600-1499 words  bk_great_houses
    600-1499 words  bk_a1_4_sharnsnotes
    600-1499 words  bookskill_sneak4
    600-1499 words  bookskill_security1
    600-1499 words  bookskill_destruction4
    600-1499 words  bookskill_unarmored1
    600-1499 words  bk_wordsclanmother
    600-1499 words  bk_corpsepreperation1_c
    600-1499 words  bookskill_hand to hand3
    1500+ words  bk_tamrielicreligions
    1500+ words  bookskill_marksman3
    1500+ words  bookskill_destruction1
    1500+ words  bookskill_mysticism1
    1500+ words  bookskill_short blade1
    1500+ words  bookskill_destruction3
    1500+ words  bookskill_restoration3
    1500+ words  bookskill_illusion1
    1500+ words  bookskill_mystery5
    1500+ words  bookskill_illusion5
