# Pass 6 disputes: decisions

Disputes between the Sonnet writer and the Opus verifier in the prose
batches (ROADMAP pass 6, brief `scratch/20260904-prose-brief.md`), decided
by the session model with the English and `just ctx`. W = writer, V =
verifier, T = a third rendering. Rules that changed because of a dispute
are noted at the end of each run.

## Run 1: Morrowind main quest, units mw-mq-01 to mw-mq-14

Totals: 201 accepted, 175 corrected, 10 disputed. Writer 2, verifier 7,
third 1.

1. 29116247291092121384 "What is your business with me?": T "¿Qué negocio
   te trae conmigo?". One faithful question; keeps the word the topic
   "negocio" links on. W split it into two questions and invented one.
2. 24744151842199510013 "getting old before his time": V "se está haciendo
   viejo". A gradual process is native estar + gerundio; rule 2 targets
   the English present, not duratives.
3. 2064717508185713751 "por libre": V "por su cuenta". "por libre" is
   peninsular; it goes to the lexicon, and the topic "trabajo por libre"
   is renamed with `rename_topic.py` so the cover-identity phrase stays
   one phrase across the quest chain.
4. 6355199152927027935 Morag Tong "ejecutores y asesinos": W. The corpus
   uses "ejecutores" for the Morag Tong throughout; "verdugo" is the Dark
   Brotherhood rank in the glossary. Not a batch's call to split.
5. 2665428651765232348 "rarely visited": V "que pocos visitan", the same
   relative clause the quest journal uses.
6. 5620221702201717473 "the blessed mothers": V "las benditas madres". A
   reverential formula fronts its epithet.
7. 645884282651816915 Dagoth Ur topic: V. "fiery caverns" is "cavernas
   ardientes", not "volcánicas"; "servido por" becomes "donde lo sirven".
8. 25347227832063325204 and three twins, Addhiranirr's refusal: V "no
   hablará de esto contigo". A refusal takes the future.
9. 6007273451569331766 "And you were responsible!": W "¡Y tú fuiste el
   responsable!", matching its twin and two sibling lines; the fronted
   pronoun is the accusation's stress.
10. 54798713897229548 "Nerevar's coming rebirth": V "del renacimiento
    venidero de Nerevar"; W read it as the arrival of the reborn Nerevar.

Rules learned: "por libre" joins `variety-lexicon.tsv`. The workflow's
writer prompt still said "every flagged usage rewritten, nothing else
changed", the pass 5 scope; 175 corrections, most of them "item left
untouched", came from that. The prompt now defers scope to the brief.

## Run 2: Morrowind main quest, units mw-mq-15 to mw-mq-28

Totals: 228 accepted, 122 corrected, 14 disputed. Writer 2, verifier 12
(two of them forced past an incidental topic match).

1-2. 146927886691927287, 20602299861239310587 "You killed ...": W
   "asesinado" (a live Bloodmoon topic id, so protected); the two twins in
   Greeting 5 that said "matado" now say "asesinado" too.
3. 1774027995387524122 "hurry back": V "vuelve pronto"; "aprisa" is
   low-frequency for a Mexican ear. Not a lexicon item.
4. 16064487324622339 and seven siblings: V "la yurta". The noun is
   feminine; the whole corpus (33 hits) was swept to the feminine article.
5. 17200176381474717936 sarcastic "mate": V "amigo"; "camarada" reads
   comradely or peninsular.
6. 24751243121729526233 "the East" as a region of Tamriel: V "del Este".
7. 337551703025419840 "a el Imperio": V "ante el Imperio" here, and the
   root cause fixed for good: the topic "el Imperio" is renamed "Imperio"
   (`rename_topic.py`), so the 48 uncontracted "a el / de el Imperio" the
   link had forced become "al / del Imperio".
8. 15906308612994716580 "He honors blood of the tribe unmourned": W
   "glorifica"; the same verse lives in a book, the books batch settles
   both together.
9. 1002819369216939465 "garrison for Redoran District": V "en el Distrito
   Redoran".
10-11. 838272682464818781, 916426342400422474 "take your chances with me":
   V "arriesgarte conmigo", forced: "oportunidades" was an incidental
   topic match and the calque meant nothing in Spanish.
12. 6037299901675422541 "it's worth a fortune": V "vale", the artifact.
13. 578226051004523418: V "Le pregunté a Eddie" (Mexican dative doubling)
   and "maravilloso" for sarcastic "swell".
14. 22194207702261424617 "recalled to the Imperial City": V "reclamado a
   la Ciudad Imperial".

Rules learned: the batch chunks must be extracted right before a run, not
before the previous run; twins that a previous run already rewrote read
stale otherwise (the verifier caught three). Writer choice: Sonnet's
correction rate was 47% in run 1 (mostly untouched items, a prompt defect)
and 35% in run 2 (false friends, peninsular idioms, meaning drift); run 3
uses Opus as writer for comparison.

## Run 3: Morrowind main quest, units mw-mq-29 to mw-mq-42 (Opus writer)

Totals: 342 accepted, 37 corrected, 11 disputed. Writer 2, verifier 9.

1. 1936324461266331072 Mehra Milo's "I wonder.": V "Tengo mis dudas."
2. 442617686294542473 "rock spires": V "rocas en punta", the quest
   journal's term; the five "dientes del viento" lines follow it.
3. 2113023985170697284 "his modest and loyal wise woman": V fronts the
   adjectives; "mujer sabia" is a title and stays one phrase.
4. 2122864052528721914 library collections: W, colon reading.
5. 22365249941864310790 "El Heirographa": V "es el conjunto de escritos",
   singular article kept as in the corpus.
6. 9192286043218978 "grim armies": V "sombríos ejércitos", as the journal.
7. 3922260952221617242 five identical lines: V, unified on the majority
   wording ("hayan cesado", "asignarte").
8. 2043824236701111823 "You and your prophecies may be our last hope": V
   "Tú y tus profecías pueden ser nuestra última esperanza".
9. 5694209881436330373 "fulfill the prophecies": V "cumplir", carried to
   the seven twins in src by hand.
10. 6083324482612425094 "keep my own counsel": W "seguiré mi propio
    consejo"; in context he relies on his own judgment.
11. 14129208691792814398 female crusader: V "Serví como cruzada sagrada",
    avoiding the "holy crusade" garden path.

Rules learned: Opus writes from now on (DECISIONS 51).

## Run 4: Morrowind main quest, units mw-mq-43 to mw-mq-56

Totals: 322 accepted, 14 corrected, 10 disputed. Writer 4, verifier 5,
one unified across chunks.

1. 1488119611215042111 Sinnammu "Or is there something else you want?": V
   present tense; the wise woman does not use the shop-counter imperfect.
2. 71415390368517676 "It is the Madstone.": V, literal; W invented a
   causal explanation.
3. 267775512220712783 "you're all heretics": W "todos ustedes son unos
   herejes", a real plural, the player among the believers.
4. 2835389051537227090 "here in Tel Aruhn": V "aquí en Tel Aruhn".
5. 1821411532332019224 "esclavo" protected: W keeps the apposition.
6. 139611649037347607 "then I shall name you": V, no emphatic "sí".
7, 9. The six twins "The four tribes have named you Nerevarine": one
   wording across the four chunks, "Has cumplido" and "todos" (the tribes
   as peoples, as the corpus treats them).
8. 23585283422667725 "this fine young woman": W "buena muchacha".
10. 975823041267726206 "Corazón de fuego de Sanit-Kil": W, prose follows
    the name field (DECISIONS 49); the nine prose occurrences that still
    read "Corazón de Fuego" are swept (the table only lists Sanit-Kil). The
    Tribunal cell "Salón de Corazón de Fuego" is a different name and stays.

## Run 5: Morrowind main quest, units mw-mq-57 to mw-mq-70

Totals: 374 accepted, 15 corrected, 8 disputed. Writer 3, verifier 5.

1-2. 16689258602436323803, 13848608238057368 "Congratulations": W
   "Felicidades". "Enhorabuena" is peninsular: it joins the lexicon and
   the remaining occurrences are swept in the same commit.
3. 14480262131930424578 "What do you want this time?": V "¿Qué quieres
   ahora?", no "vez ... vez".
4. 6003260711229824663 Archmagister: W "maestro supremo", the majority
   form and the Faction rank; the topic "maestro mayor" is renamed to it,
   the prose swept, and the glossary gets the row.
5. 654326661407412646 "hope for reconciliation": W "aspirar a".
6. 45315208240519571 "heeding the teachings": V "haciendo caso de".
7. 170116092516092 "we have had many Writs issued": V "hemos expedido",
   the Morag Tong's own voice.
8. 11288457349239882 "what really happened ... what really happened": V
   keeps the second "en realidad"; a repeated emphatic is parallelism,
   not filler.

Rules learned: "Enhorabuena" -> lexicon. Emphatic repetition in the
English is not subject to the filler quota (brief rule 8 clarified).

## Run 6: Morrowind main quest, units mw-mq-71 to 74 and journal 01 to 07

Totals: 31 disputed. Writer 3 (two of them forced by the topic-link
check), verifier 27, third 1.

1-2. 9547279361624317538, 1642660101856927121 "the artifact hammer
   Sunder" / "the artifact blade Keening": V "el martillo Divisor", "la
   espada Lamento". "El artefacto martillo" is English apposition with the
   head last (Spanish would be "martillo artefacto"), and "el artefacto
   espada" clashes in gender; the appositive that follows already says
   they are Kagrenac's enchanted tools, so nothing is lost.
3. 678691301388722624 "bring them to me": V "traerme los dos". The two
   books are the antecedent, and a masculine plural clitic hung on
   "la Agenda de Kagrenac" reads as a slip.
4. 1247825364176095392 "the spirit ... riding your flesh": T "montado en
   tu carne". Keeps the possession image the English chose, in the verb
   Spanish uses for a spirit riding a body; "cabalgando en" is the calque
   and "adueñado de" throws the image away.
5. 273467553811912986 "many fine sons and daughters": V "muchos y
   hermosos hijos e hijas". "Fuertes" adds a value the English does not
   name; the coordinated quantifier is the shape the line already had.
6-25. The twenty "The Devil Dagoth Ur is dead": V, capital "Demonio".
   The English capitalizes the epithet in every one of these, and
   "Demonio Dagoth Ur" is a god epithet of the class DECISIONS 46
   protects (Rey Sombrío, Príncipe Daedra), not a rank or an office.
   The corpus already reads 49 capitalized against 1 lower case.
26. 66302792225052168 "my aspect -- my birthsign -- and my uncertain
   parentage": W, the parenthesis. The English dashes are a parenthetical
   apposition, and the verifier's commas turn a two-item list into a
   three-item one.
27. 243256919665714165 "bring her the justice of his death": V "con esa
   muerte le hago justicia". "Llevarle la justicia de su muerte" is a
   word-for-word calque whose "su muerte" reads as the husband's; the
   protected topic "justicia" survives either way.
28. 129425726576717527 "an old sugar tooth": V "un viejo goloso del
   azúcar". "Diente de azúcar" means nothing in Spanish; "goloso" is the
   sweet-tooth word every dialect knows and carries the moon-sugar joke.
   The nickname's other occurrence is swept with it.
29-30. 43984739995524468, 578523949181644950 "Since I have killed a
   Redoran counselor": W kept, forced. The right rendering is V "Como
   maté", which restores the killed/murdered contrast the twins
   (20243125421355232246, 9625135466674347) carry with "asesiné", but
   "asesinado" is a Bloodmoon topic id that `batch.py` refuses to lose,
   an incidental match in a journal entry, where nothing is hyperlinked.
   Left to the owner: exempt the id and apply "maté", or accept the pair
   reading the same.
31. 261919317286443413 "Sul-Matuul's Warrior's Test": V "la Prueba del
   guerrero". It is the name of a named trial, like the "Prueba de
   sabiduría" the same record quotes three sentences later and the
   "Tercera Prueba del Nerevarine" of the sibling records; sentence case
   keeps the first word capitalized.

Rules learned: a `--` pair that brackets an apposition inside a dialogue
or journal line takes parentheses (or rayas), not commas; the brief's
comma/colon/semicolon table is for a single `--`. A journal entry is not
hyperlinked, so a topic id inside one is always an incidental match; the
protect check has no way to know that today (see 29-30).

Sweeps to run with this run's commit: "artefacto martillo/espada" ->
"el martillo Divisor" / "la espada Lamento" in the 6 remaining
occurrences (4 in `28_Book.json`, 2 in `1162_derrotar_a_Dagoth_Ur.json`);
"Demonio Dagoth Ur" added to `scratch/20260904-proper-nouns.tsv` and the
1 lower-case occurrence (`1479_Vallado_Espiritual.json`) capitalized;
"¿Ese viejo diente de azúcar?" -> "¿Ese viejo goloso del azúcar?" in the
1 remaining record (`2303_Caius_Cosades.json`).

## Run 7: Morrowind side quests, units mw-quest-001 to 014

Totals: 14 disputed. Writer 4 (two of them forced by the topic-link
check), verifier 9, third 1.

1. 213878862155329909 "a bounty contracted worth 500 gold": V "500 de
   oro". The corpus renders the three currencies apart, following the
   English: "de oro" for gold (293), "septims" (129), "draques" (293);
   this quest's own sibling line says "2000 septims". "Monedas de oro"
   would be a fourth form for the same word.
2. 1934719307322713043 "northeast of Gnaar Mok": V "nordeste". Both forms
   are standard; the FG_DebtStoine journal entry repeats this sentence
   with "nordeste", and a variety swap belongs to a corpus sweep, not to
   one line of a pair.
3. 2542131431752713556 Big Head's forks: T "Al maestro le encantan sus
   tenedores. ¡Tenedores para todos!". The cutlery sense is "tenedor" in
   his two sibling lines ("Tenedor, tenedor, tenedor", "Cucharas,
   cuchillos y tenedores"); "horcas" would read as pitchforks. The
   writer's exclamation is kept: the speaker is manic.
4. 2244531533295620046 "Our time is almost upon us": V "Nuestro momento
   está por llegar". Sjoring is boasting, and "llegarle a alguien su
   hora" is the death formula in Spanish.
5. 1257214170202691606 "I'm sure I don't know what you're talking
   about": W kept, forced. V "Te aseguro que no sé de qué me hablas" is
   the right sense (feigned ignorance, not inability to know), but it
   drops the protected topic "saber", an incidental match here (the bare
   verb, against the topic's "lore" sense) that `batch.py` refuses to
   lose. Owner call, as in run 6.
6. 12474147772691111755 the cited "En Morrowind, la Provincia Imperial":
   W. The book's `name` is only "En Morrowind", but the subtitle line
   inside its own text reads "la Provincia Imperial" and all 8 prose
   citations agree; a cited title follows the book, so no sweep follows.
   (If the owner wants the subtitle sentence-cased, the book heading and
   the 8 citations move together, 9 edits.)
7. 21438159911183310319 "I'm sure ... I'm sure": V, both sentences kept.
   A repeated emphatic the English repeats on purpose is parallelism, not
   filler (DECISIONS 52, run 5 dispute 8).
8. 2224711222298521084 "aren't subject to the same scrutiny": V "no los
   revisan con el mismo rigor". "Pasar por el escrutinio" is the English
   noun carried over; the active verb is what a Spanish speaker says.
9. 13414303251953815124 "Bolryn": V "Bolrin". The Npc, his cells, his
   dialogue and the rest of the quest journal all say "Bolrin"; "Bolryn"
   is an upstream typo in the English and the player has to find the man.
   The 2 remaining "Bolryn" in the EB_Shipment journal are swept with it.
10. 2492730217118499073 "Double damn....": V "Maldita sea, y mil veces
   maldita...". The doubling is kept, the padding of a second full
   "maldita sea" is not.
11. 306351896729163759 "You might want to check with the Guild
   Stewards": V "Puedes probar con". The English hedges the suggestion;
   the writer's bare imperative drops the hedge, and V avoids the calque
   "Puede que quieras" the upstream had.
12. 1684411597677626113 "save the Fighters Guild from corruption": W
   "salvar el Gremio". Both takes are grammatical; the writer's matches
   the sibling entry 28588310542639430523. (His reason was wrong: "al
   Gremio de Luchadores" would not break the topic link, which matches on
   the string.)
13. 14862105102587224443 "before the Fighters Guild can free itself": V
   "antes de que". The English states a precondition; "para que" turns it
   into a purpose.
14. 2355541851345424085 "the first job is a bust": W kept, forced. V "se
   echó a perder" is the meaning (the client is dead: the filter is one
   kill of Drarayne Thelas); the writer's "regalo envenenado" only exists
   to keep "regalo", a topic id that landed here through the upstream
   mistranslation "el primer trabajo es un regalo" and is incidental.
   Owner call.

Rules learned: the English currency words stay apart in Spanish, "gold"
-> "de oro", "septims" -> "septims", "drakes" -> "draques"; the 107
"N monedas de oro" are the divergence, not the 293 "N de oro". A topic id
that only occurs in a line because the upstream mistranslated the line
(dispute 14) is the strongest case yet for letting a decision drop an
incidental match; two of this run's three forced keeps are of that kind.

Sweeps to run with this run's commit: "Bolryn" -> "Bolrin", the 2
remaining occurrences of the EB_Shipment journal entry (`src/Espanol -
Morrowind/31_Dialogue/0540_EB_Shipment.json` and the Correccion Quests
copy `0478_EB_Shipment.json`). Deferred, owner's call: "nordeste" ->
"noreste" (100 occurrences against 65) and "N monedas de oro" -> "N de
oro" (107 occurrences), both corpus-wide normalizations rather than this
pass's work.

## Run 8: Morrowind side quests, units mw-quest-015 to 028

Totals: 8 disputed. Writer 4, verifier 4, third 0.

1. 2032820648136712722 and 2893930856184510827, Crassius Curio's
   "pudding" / "dumpling" as "bola de carne": W kept in both, as
   instructed. The term is a glossary decision for the owner, not a
   batch's; the counts and the proposal are below.
2. 12738288473276418800 "no more sealed orders for you to deliver": W
   "para que las entregues". The clitic is not a duplication: a Spanish
   purpose relative needs its object ("cartas para que las lleves"), and
   the verifier's version leaves the verb bare. The unaccented "ordenes"
   in both is forced by the topic id "ordenes selladas", not a choice.
3. 230681252619217573 "was disfigured in battle": V "Felsen Sethandus
   quedó desfigurado en combate". The resultative keeps one subject
   across the "y" ("y era conocido por..."), which the impersonal third
   plural silently changes. The feminine twin 135542457879147 was
   brought along in the same file ("Relmerea Saram quedó desfigurada").
4. 2105736252422423303 "Just as long as Tongue-Toad keeps his mouth
   shut.": V "Con tal de que...". The English is a conditional fragment
   and Spanish has the same fragment; the writer turned it into an
   assertion.
5. 2043112900154498985 "help secure Odirniran": W "asegurar". The
   military sense of "asegurar (una posición)" is the English one;
   "proteger" is the vaguer upstream word.
6. 1267665832530216695 "go to the Fighters Guild or the Imperial
   Legion": W "pásate por el Gremio de Luchadores o por la Legión
   Imperial", and for a reason neither agent had. "Ve al Gremio de
   Luchadores" does not link the topic "Gremio de Luchadores": there is
   a longer topic id "al Gremio de Luchadores" (the Spanish rename of
   "join Fighters Guild"), and the engine matches the longest phrase, so
   "al" hijacks the link. The verifier's version fails the check for
   exactly that reason. See the sweep below.
7. 12496151502546800 "You brought justice to his murderer": V "Llevaste
   a su asesino ante la justicia". "Hacer justicia con alguien" reads in
   Spanish as treating him fairly, the opposite move; the protected
   topic "justicia" survives either way.

Crassius Curio's pet names, for the owner. Counts over the corpus, by
English word: "dumpling" -> "bola de carne" 26, "masa de carne" 2,
"dulzura" 1; "pudding" -> "bola de carne" 8, "pastelito" 2, "dulzura" 1
(so 34 records read "bola de carne", 2 "masa de carne"). The other pet
names are already sane and are not in question: sweetie -> dulzura 19 /
cariño 4, darling -> cariño 7, love -> cariño 14 / mi amor 13 / tesoro 9.
Proposal: "dumpling" -> "bomboncito" and "pudding" -> "pastelito", one
Spanish word per English word, swept over the 36 records together;
"pastelito" is already the batch's rendering of "pudding pie" and
"bomboncito" is the food endearment every dialect knows. Rejected: keeping
"bola de carne" as a deliberately grotesque tic of his, because Spanish
reads it as "meatball", an insult, where the English is an ordinary
lecherous endearment, and the two Spanish forms for one English word split
his voice besides. "honey" -> "miel" (11) is the same kind of calque and
should be looked at in the same ruling.

Rules learned: seven "join X" topics are ids that begin with a
preposition and a determiner -- "al Templo", "a la Morag Tong", "al Culto
Imperial", "al Gremio de Magos", "al Consejo", "a la Casa Redoran", "al
Gremio de Luchadores" -- and because the link check and the engine match
the longest phrase, any prose that writes "al Templo" links the join
topic instead of the topic "Templo". It also blocks the natural "ve al
Gremio de Luchadores" (dispute 6). This is the "el Imperio" problem of
run 2, seven times over.

Sweeps to run: none inside src/ for this run's decisions. Owner's call,
and the reason to make it soon: rename the seven join topics with
`rename_topic.py` to a form that starts with a verb ("unirme al Templo",
"unirme a la Morag Tong", ...), which frees the hijacked links in the
lines that mention the organizations -- 93 records contain "al Templo",
50 "a la Morag Tong", 28 "al Culto Imperial", 26 "al Gremio de Magos", 25
"al Consejo", 19 "a la Casa Redoran", 15 "al Gremio de Luchadores".

## Run 9 (mw-quest-029..042): 448 accepted, 18 corrected, 9 disputed

Decided by the orchestrator. Verifier taken in six, writer kept in three.

- 3098265283247113720 "Enviaron a varios soldados": agentless passive stays
  impersonal (brief), not "Enviamos".
- 2073414532732426400 "que me ayude a encontrar": a bare "ayudar a" reads
  truncated in Spanish.
- 1714021159217420843 "Tuveso Beleth": the English "Beloth" is a Bethesda
  erratum in one line; the player has to find the NPC, so the record name wins.
- 23842240963192316566 "rebaños de guars": corpus majority for the plural of
  the animal (31 "guars" against an uncounted mix of invariable uses). The
  invariable plural in 79189961011616681 ("mis guar") is left for a sweep.
- 15762241253205011873 "fue muy amigo de mi padre": same English phrase as its
  sibling line; "amigo cercano" tracks the English shape.
- 281954452458613273 "¡Que Vivec te proteja!": optative "Que + subjuntivo"
  formulas take exclamation marks regardless of the English full stop.
- Writer kept: 85505330202053551 (second "Telvanni" dropped as redundant),
  487814942695519454 ("la de los consejeros", distributive singular),
  143436503739124 ("hazme el favor de", topic "Favor" preserved).

Rules learned: English one-off misspellings of an NPC name follow the NPC
record; optative formulas are exclaimed; agentless passives stay impersonal.

## Run 10 (mw-quest-043..056): 384 accepted, 13 corrected, 8 disputed

Decided by the orchestrator. Verifier taken in six, writer kept in two.

- 7984216862523425252, 16394263252537418400 "las órdenes": the topic id
  "Ordenes" lacked its accent, which forced the misspelling on ~245 lines.
  Topics renamed "Órdenes" and "órdenes selladas"; the noun swept corpus-wide
  (verb forms "me ordenes", "lo ordenes" kept). DECISIONS 54.
- 2010118207227512960 and its stronghold siblings: "etapa", the word the
  HR_Stronghold journal already uses; "fase" swept in the four batch lines.
- 100193709154894506 "guarnecerla": "guarnecer" is the common verb;
  "guarnicionar" (16 forms) swept to it corpus-wide. The noun "guarnición"
  is untouched.
- 1138929022218922964 "Encárgate del joven noble": the usual homicidal
  euphemism; "prescinde de" reads as doing without him.
- 17669191692911415784 "lo estoy buscando": andar+gerundio is too colloquial
  for Dratha; a true progressive keeps estar.
- 16221100422236614099 "Consulta con los demás vocales": "prueba suerte" adds
  chance the English lacks; the "prueba" and "suerte" links were incidental
  (applied with --force). Three sibling "Check with" lines in the recados
  topic fixed the same way.
- Writer kept: 573921062895019982 (the Mouth/mouth pun is lost; "voz" would
  invent one), and the Ordenes pair until the rename, above.

Rules learned: a misspelled topic id is fixed with rename_topic.py, never
propagated; an accidental topic link never outranks fidelity (apply with
--force and note it); quest-internal terms follow the journal entry.

## Run 11 (mw-quest-057..070): 407 accepted, 24 corrected, 14 disputed

Decided by the orchestrator. Verifier taken in six, writer kept in eight.

- 17675110116214571, 2404218597351131633, 15416270653252315894 "Muy bien.
  Continúa.": "Very well. Continue." keeps the wording its six twins already
  have; the brief's "De acuerdo" mapping does not override a settled twin set.
- 758216088266055737 "Ya me estás cansando": avoids gender-marking the player
  where the English does not.
- 30414152393112717643 and twins "Fondo de Viudas y Huérfanos": majority form;
  the one out-of-batch twin swept with it.
- 2837842662727127053, 101802323917633700 "¿Me trajiste...?": "Have you
  brought me" is a completed act; the present reads as a request.
- 247911688660056623 "Prometes con demasiada facilidad": the English has no
  "I don't know you"; the "te conozco" link was incidental (applied --force).
- Writer kept: 1353322716443918798 and twin ("tiendas y clubes": tradehouse
  -> tienda is the corpus term in 101 lines; raised to the owner below),
  8270140562882627227 (denunciar), 5954315952874931859 ("No sé de qué me
  hablas": the 10 twins swept to it), 11333134092041922386 and twin ("Aquí
  te espero": the 3 twins swept to it).
- Cross-unit twins: 24327223743162511959 (units 060 and 061) and
  6155188911816721183 (060 and 062) were rewritten differently by two units.
  Settled by hand on the better wording; the "favor" and "el crimen" links
  they lost were incidental ("el crimen" is one prisoner line).

Owner call: "tradehouse" is "tienda" in 101 lines and the cell names follow.
Morrowind tradehouses are inns with a counter (rooms, drink, publican), so
"tienda" misleads in lines like "pregunta a los cantineros de las tiendas".
Recommendation: glossary row Tradehouse -> "Casa de comercio" is a calque;
"posada" loses the trade side; "taberna" fits the publican lines. Rejected for
now: leaving "tienda", which is what the corpus has.

Rules learned: a twin set outside the batch beats a brief mapping when both
are natural; extraction must dedupe twins across the units of one run, or
the later unit clobbers the earlier one.

## Run 12 (mw-quest-071..084): 442 accepted, 30 corrected, 6 disputed

Decided by the orchestrator. Verifier taken in three, writer kept in three.

- 10059168633212818068 "Arius Rulician": the English "Aurius" is a one-line
  typo; the NPC record wins (run 9 rule).
- 2588723565988925958 "Aquí tienes. Toma esto.": "Ten. Toma esto." stacks two
  synonyms.
- 216352713233929854 "Unos cuantos dwemer creían": the English "a few tones
  of Dwemer" is a Bethesda slip; the three identical siblings already drop it.
- Writer kept: 2056011092066616795 "¡A muerte!" (the idiom for "To the
  death!"; the two remaining "¡A morir!" Attack barks swept to it),
  622117941882424916 "recuperado" (the player recovered the item; the
  verifier itself chose "recuperado" for the Anumidium plans),
  175633062321862411 "regresa a informarme".

## Run 13 (mw-quest-085..098): 439 accepted, 22 corrected, 18 disputed

Decided by the orchestrator. Verifier taken in three, writer kept in fifteen
(nine of them the same "Ya te di" clause).

- 11397245391654831041 "Hmm...": corpus spelling of the thinking hum (50
  against 5 "Mmm").
- 13809216011372125655 "No hay forma de que te pierdas": "No te lo puedes
  perder" reads as an invitation.
- 21449235312183423290 "Todo eso crece": the list is mixed-gender and
  petals do not grow.
- Writer kept: the nine Morag Tong "Ya te di este escrito" lines, and the 24
  remaining "Ya te he dado" lines swept to match (DECISIONS 59); "gustó"
  (tense harmony); "mujer sabia" lower case in predicate ("a good wise
  woman"); "el sin vida" in third person (topic id keeps its article);
  first-person "En la Morag Tong somos asesinos honorables"; "Interesante,
  esa nota".
- 828715951384012138 "Tejedora de Telarañas": the proper-noun table's form
  for Mephala's epithet; the 55 bare "Tejedora" swept to it (DECISIONS 59).

## Run 14 (mw-quest-099..112): 383 accepted, 41 corrected, 6 disputed

Decided by the orchestrator. Verifier taken in two, writer kept in four.

- 6206269942324316438 "¿podrías ayudarme en algo?": Thoronor is a courteous
  pilgrim; "echarme una mano" drops the register.
- 45701188175111396 "Debí imaginármelo; alguien como tú no da para tanto":
  one sentence, closer to "I should have expected as much", topic "tanto"
  kept.
- Writer kept: "una clienta" (accepted form, common in Mexico; the 71
  "cliente" are mostly generic), the "ponche" pun (lands the joke in Din's
  voice), "septims" where the English says septims (the glossary's draque is
  for "drake", both coin words exist in the English), "Si tuvieras la
  amabilidad... te puedo pagar" (colloquial mixed conditional).

Note for the books pass: the verifier caught "Vas a hablar" linking the topic
"Vas" (the island); a future tense avoids it. Watch for that island in prose.

## Run 15 (mw-quest-113..126): 405 accepted, 34 corrected, 15 disputed

Decided by the orchestrator. Verifier taken in seven, writer kept in eight.

- 2670011907176102675 "fórmula de la poción": the quest's topic is "fórmula
  de poción"; the four remaining "receta" lines of the quest swept to match.
- 214594804292603296 "mi vieja familia": "la vieja familia" reads as an
  institution.
- 3686119311093521117 "Ese es el cáliz.": no relative clause in the English.
- 277844851300323792 "muy reservado": "ir a lo suyo" is peninsular-flavored.
- 2437228437217865212 "Entonces Ahnassi te dirá": consecutive "So".
- 2070312325241575312 "Salyn Sarethi": NPC record over the one-line English
  "Saryn" (DECISIONS 58).
- 36152103399286957 "compartir un querer así": the old Spanish "compartir un
  regalo" was a mistranslation of "share such a care" that happened to link
  the unrelated topic "compartir un regalo"; the line's own topic is
  "compartir un querer". False link dropped (applied --force), no invented
  contrast.
- Writer kept: "de una pieza" (corpus idiom, 7 records), "por mí",
  "enredos", "Copa Amarga" capitalized (topic id form, artifact pattern),
  "Oí" for the rumours, "amable" for Ahnassi's "gentle thief", "Estás
  poniendo a prueba mi paciencia" (twins kept identical).

## Run 16 (mw-quest-127..142): 455 accepted, 29 corrected, 11 disputed

Decided by the orchestrator. Verifier taken in four, writer kept in seven.

- 1136135072279312389 "Hay que devolverles los objetos": agentless passive
  softener stays impersonal, not an order.
- 76026875168720375 "Encontraron" (same rule) and "antiimperial" (Spanish
  spelling; any "Imperial" link there was incidental).
- 4789216531527029884 "Pero nuestros": a one-word "Pero." reads as a typo.
- 183721970211230303 "Hola de nuevo": Fathasa is in her cooperative state
  there; "Otra vez tú" adds irritation.
- Writer kept: the Orc appositive, trailing "por favor", "Conque, ¿...?"
  (consistent across seven items), "se lo está tomando bastante mal" (five
  twins), "noche de copas" (Iniel's refined voice), and "Sendus Sathis": the
  NPC record's spelling; the "Sendas" lines swept to it (DECISIONS 58 rule).

## Run 17 (mw-quest-journal-01..41): 1242 accepted, 119 corrected, 34 disputed

Decided by the orchestrator. Verifier taken in twenty, writer kept in fourteen.

- 54921335413322871 "por miedo a otro castigo": "further retribution" is more
  punishment, not worse punishment; the English settles it.
- 16281373250230257 "las ratas que molestaban": the sibling entry
  13360986156246734 already says "molestan" (twin-set rule, run 11).
- 2926655009422767 and the four other HH_RentCollector entries
  (25596157631761612347, 24165308132942929551, 27969239841950123411,
  3025134692697925114) "50 de oro" / "100 de oro": the English says "50 gold"
  and "N de oro" is the corpus convention (289 against 111 "N monedas de
  oro"). The whole quest was put back on it inside the batch file.
- 3141929836483929319, 174781662417075817 "25 de oro" (writer kept): same
  ruling from the other side. "draques" is the word for "drake"; where the
  English says "gold" the Spanish says "de oro" (run 14 rule for septims).
- 25920287541894918808 "Rels Tenim se fue a un escondite": "left for" asserts
  no flight; "huyó" invents the manner.
- 20242326001173628590 "que curara ... y contratara": sequence of tenses after
  "me dijo", and the run's own norm ("me dijo que hablara") in the sibling
  entries.
- 309747949112402924 "a la santa dorada Staada, la más poderosa": Staada is an
  Aureal and GUIDELINES makes gendered names follow the sex (Vampiro/Vampiresa,
  Devoto/Devota). Needs the feminine variant row in glossary.tsv before lint.
- 94001707163521477 "un amuleto Maran": the Clothing record "Maran Amulet" is
  named "Amuleto Maran"; a cited item name follows its record verbatim (run 15
  rule). "Mara" survives inside "Maran", and a journal entry is not
  hyperlinked anyway.
- 16408101053003620964 "Escolté a Ragash fuera de Arvs Drelen": "out of" names
  no destination; "hasta la salida" invents one.
- 635752941745919133 and its two siblings 30576230862277623980,
  3082530699186753688 "los cangrejos de fango": the English is plural in all
  three ("Mudcrabs", "some mudcrabs", "the mudcrabs") and the upstream "los
  cangrejo de fango" was ungrammatical. Journal entries are never
  hyperlinked, so the singular topic id "Cangrejo de Fango" does not force the
  singular; apply with --force.
- 30206249381477025314 "su compañero": "his partner" is deliberately vague and
  nothing in the tomb or in Satyana's dialogue makes him a business partner.
- 25656191483076422948 "Carecalmo se ofendió por el ultimátum y me atacó": the
  upstream was already de-passivized and keeps both events as main clauses;
  promoting the ultimatum demotes the attack.
- 25481185491349019796 "noreste": the Mexican tie-break form. The corpus is
  split 94 nordeste / 76 noreste and wants a sweep (below).
- 2780179541508827126 "el mundo es de lo más extraño": "bien" as an intensifier
  is a marked regionalism; "de lo más" is on the brief's own list.
- 2415827812272362405 "Cruzo el puente ... sigo ... Dejo": journal entries are
  first person; the writer turned Ygfa's directions impersonal.
- 14245230661195313569 "Puede que esto no me acote la búsqueda tanto como
  esperaba": the English hedges with "may not". The verifier's "reducir" was
  not taken; "acotar" is the better verb and was never the dispute.
- 322085542137879022 and its sibling 11419279033082232635 "rechazar a los
  sabuesos": "fight off" is repel, not scare off, and the same entry says he
  put up a brave fight.
- 3228528993233221090 "las sacaron de los rebaños tribales": agentless passive
  becomes the impersonal third plural (run 9 rule); "salieron de" loses the
  taking.
- 22879224732716126152 "Stentus Tullius": the Npc record and the sibling entry
  401831216120293873 spell him Tullius; the English's "Tellius" is a one-line
  slip (DECISIONS 58).
- 3794209071980518960 "sigue adelante con su propósito": "cejar" is bookish and
  peninsular, and "is actively pursuing" is an active course, not a refusal to
  give up.
- 15229159883102313813 "pasar el tiempo y gastar su oro": "gastar el tiempo" is
  a calque of "spend time"; the English zeugma does not survive into Spanish.
- Writer kept: 2705967552699232619 "Elmussa Damori" (Npc record over the
  English's one-line "Elmusa", DECISIONS 58); 5233293982173520214 (the unified
  Iulus Truptor failure formula, with a sweep below); 1519623397228764927
  "consejeros" (quest-internal consistency, owner call below);
  261904701147301907 "el club Las Flores de Oro" (the cell name is "Vivec, Las
  Flores de Oro" and a cited cell name follows its record);
  2952619499170516060 "También me dijo" (the English repeats "Big Helende told
  me" only because two updates are concatenated; it is not parallelism);
  1184311350911824039 "le recupero el cinturón al mercader" (benefactive
  dative, idiomatic); 271471936188039643 "unos centurión araña" (the corpus
  already uses the invariable form; the verifier's "autómatas" is a noun the
  English does not have); 2424420934616717875 "ofrendarlo ante la estatua"
  (better Spanish for an offering; the series rule is for books, and the
  sibling is swept below); 4333269233004025511 "Cuando lo averigüe" (the
  anaphor loses nothing the English carries); 2974818452138025205 "vampira"
  (glossary-sanctioned variant, 15 corpus uses against 4);
  1957031089724829359 "donde se manifiesta" (entries 13 and 14 put the
  haunting in that room; "cuando" would assert a coincidence nothing
  supports); 53567799791415 (Alof, owner call below).

Owner calls:

1. Alof's farm (53567799791415, FG_AlofsFarm). The English of this id is index
   15 ("Alof is dead"), but "Espanol - Morrowind" gives it index 10 and the
   text of 33331678365682641, which exists at index 10 in "Espanol -
   Correccion Quests". Indices 10/30/50/100 are present and 15 is missing.
   Recommendation: leave the batch text as it is and fix the index structure
   in its own commit (restore index 15 with the "Alof ha muerto" text).
   Rejected: translating the English here, which would show the death entry
   while Alof is alive.
2. Councilman of a Great House (1519623397228764927). 04_Faction.json names
   the Redoran and Hlaalu rank "Concejal", but prose has "consejero de la
   Casa" 38 times and the sibling entries of this quest say "consejeros".
   Recommendation: keep "consejero" in prose, add the glossary row and rename
   the rank label to match, so one English name keeps one Spanish name.
   Rejected: sweeping prose to "concejal" in 38 records.

Sweeps to run:

- glossary.tsv: add the feminine variant "Santa dorada" to the Golden Saint
  row (line 107) so 309747949112402924 does not read as a lint divergence.
- The three Iulus Truptor failure twins outside the batch
  (22314307443216719624, 1755870511963413531, 1256918291385616038) take the
  unified formula of 5233293982173520214.
- 228357292870912744 (Primera Esquina): "donar cuatro corazones de daedra" ->
  "ofrendar cuatro corazones de daedra", to match "ofrendarlo ante la estatua"
  in 2424420934616717875.
- "el club Flores de Oro" -> "el club Las Flores de Oro" in the sibling Morag
  Tong entries and the Vivec guide, following the cell name.
- Corpus-wide "nordeste" -> "noreste" (94 records), the Mexican tie-break.

Rules learned: a cited item name follows its Clothing/Misc record's name field
the way a cell or book name does; a journal entry is never hyperlinked, so a
singular topic id does not force ungrammatical number in one; where the English
says "gold" the Spanish says "de oro" and "draques" is reserved for "drake".

## Run 18 (mw-greeting-01..54): 1357 accepted, 98 corrected, 49 disputed

Decided by the orchestrator. Verifier taken in thirty-one, writer kept in
eighteen. Chunks 49 and 52 lost their dispute reports; their notes were
scanned and record no unresolved disagreement. Chunk 53 is reviewed
separately.

- 12153204811192127890 "arriesgarte conmigo": run 2 (disputes 10-11) already
  settled this line's two twins that way; "oportunidades" is an incidental
  link ("chances", not "opportunities"), so apply with --force.
- 2803715265865726842 "Ay, qué lástima.": "Oh, dear" is mock pity, and
  "Vaya, vaya" doubles a word the English does not.
- 24782174232583331520 "No eres interesante.": "Nada interesante" reads as
  "nothing interesting here"; the English aims the verdict at the player, and
  it repeats the clause itself.
- 2526318491142119756, 545325463627930906 "¿Dónde está este lugar?": the ash
  zombie's question is as disoriented in English as in Spanish (deliberate
  flavor); the writer also swapped a comma for an ellipsis with no warrant.
- 53842651108524245 "contraer una enfermedad común de algún tipo": a generic
  disease notice; "agarrar" drops the register and the brief asks for the word
  every dialect knows first.
- 2946213762062124311 "Parece sentir afinidad": brief 5, and Sirilonwe is
  named in the sentence before.
- 234062858210319067 "Déjame salir de aquí.": the collocation for "let me
  outta here".
- 1346231224140344550 "Lo cual ocurre casi siempre.": a sentence-initial "Que"
  with no antecedent is not the Hlaalu steward's register.
- 10575313451653717284 "¡Muévete!": "¡Andando!" leans peninsular and the
  writer used "¡Muévete!" for the twin "Get going!".
- 3129422684258721217 "su hospitalidad siempre está a disposición de los
  viajeros": "hospitalidad abierta" is not a Spanish collocation, and the
  echo of "abierta" reads as a slip, not as the English open-handed pun.
- 28163300022327818228 "Parece que hoy hace algo de frío, ¿verdad?": "Seems"
  is a second hedge the English carries and Spanish keeps naturally.
- 1341589332622117393 "Es un hechicero temible, pero además lleva una espada
  mortífera.": the English "but he also carries" only adds to a danger
  already named, and Llaren Terano is in fact a high-level sorcerer.
- 30469265751936423198 "Lárgate. Ahora mismo.": "Ya te lo dije ... Ya." is a
  reading stumble and the same speaker's other line already says "Ahora
  mismo.".
- 2647830024823227260, 93911819622916161 and the five other twins
  (8849190131515611309, 1337032320136417008, 440925581111718415,
  2638925987740827613, 709011187276459990): the seven records were unified on
  "Hola de nuevo, %PCRank %PCName. ¿Se trata de mi oficio? ¿O vienes por un
  pequeño consejo? ¿O por las tradiciones de Morrowind? ¿O por los últimos
  rumores?". Two chunks had written them differently (run 11 rule); the
  English distinguishes "Is this about" from "are you here for" and repeats
  "Or" on every item of the menu.
- 1329724492313056520 and its six twins "Oh, está bien. Si insistes...": one
  "Oh," in a paragraph is inside the quota, it carries the grudging tone of
  "Oh, all right", and an earlier verified batch made the same call.
- 2990557852009014252 "Si necesitas ayuda, pídela.": the English is a parallel
  conditional and the upstream had no calque to fix.
- 472524071665228597 "Concédeme el favor de tu pregunta, peregrino.": the
  English is courtly and "hazme el favor de" carries exasperation in Mexican
  usage; the topic "favor" survives either way.
- 203662833221211623 "capital mundial de la malaria": a common noun in
  Spanish, and the topic link is case-insensitive, so nothing is lost.
- 93157056201147893 "[La esclava mira al suelo...]": Falura Llervu is a woman
  and a gender slip is a mechanical error GUIDELINES fixes wherever it sits;
  the topic "esclavo" is reachable from dozens of other lines. Apply with
  --force.
- 213551242822833462 "es nuestra patrona": Dratha is female, and the writer's
  own sibling greeting 2430081702165419991 already says "patrona", so the
  "patrón" link is lost in the parallel line anyway. Apply with --force.
- 2029221758321562073 "Si buscas a alguien en particular": "andar tras
  alguien" adds a pursuit the English does not carry, and the other six
  caravaner and shipmaster greetings all use "Si buscas a alguien en
  particular".
- 31677139081450730413 "O, si acabas de llegar a Gnisis": the caravaner is
  listing alternatives and the English opens each with "Or"; "Y" flattens
  the menu.
- 103253162175263760 "tienes que hacerme un favor": the five sibling lines of
  the same template (Gnisis, Balmora, Ald'ruhn) already read that way and read
  well (run 11 rule).
- 20099115652559013257 "estás por zarpar": "outward bound" is rendered
  "zarpar" in the Ebonheart greeting of the same family.
- 291593461020615455 "donde están el Castillo Ebonheart ... y sede del
  gobierno imperial aquí en Vvardenfell": the English separates "home of"
  from "seat of", a castle and a fort are not a "sede", and "here on
  Vvardenfell" was being dropped.
- 840531570213545191 "Bueno, extranjero": brief 8 maps an opening "Well," to
  "Bueno,"; the surprise reading belongs to the content, not to the marker.
- 2101930122317927511 "¿Te ofrecí contarte...?": the English asks a plain
  question; the negative interrogative presupposes the offer was made.
- 20190297191792715473 "quizá pueda decírtelo": the writer invented "dónde
  encontrarlo", which the English does not say.
- 218651465893214764 "¿Tienes alguna pregunta para mí?": the English is
  present and the filter is a first encounter.

Writer kept: 8324199972553515186 and 2143621465335213335 (Bugdul's orc pidgin
is deliberate flavor and survives in shape); 1597649523088514567 and its twin
17177102673117730664 ("¿Te echas un baile conmigo?" keeps the dance/brawl
euphemism the neighbouring Ald Daedroth greeting sets up with "the dance");
18401181952688331057 ("el sin vida" in the third person, run 13 rule);
1733929112492813003 ("sobrecargo", the corpus term in some fifteen records;
owner call below); 16827207742654928769 (writer and verifier agreed on "se ha
alzado"; see the sweep); 6404234940546818 ("saqueador" keeps the raider sense
of "reaver" that "lobo de mar" throws away, and the speaker's other line is
not a twin); 444517209231358950 ("tú mataste a mi padre": the fronted pronoun
is the accusation's stress, run 1 rule); 2446115673121142750 ("consultar tu
ascenso"); 21032743266676044 ("amigo" reads with an edge in context;
"amiguito" is more marked than "mister"); 5192583458296353 ("rico" is the
mining term for ore grade and matches the twins about the richest deposits);
14314110052492824030 and 219413552320024900 (the article in the appositive,
as the other shipmaster greetings of the batch have it); 32016195263103932021
("házmelo saber": "saber" is a topic id, the same call chunk 49 made for
3014915226272654529, and the verifier's paraphrase drifts from "if I can be
of help"); 1783263721252911143, 13791202141587431247, 52608667322866
("forastero"; owner call below).

Owner calls:

1. The vocative "stranger". The run rendered it "forastero" in about a dozen
   greetings (chunks 36, 39, 43, 49 and 52 all did it independently), and
   "forastero" keeps "stranger" apart from the protected topic "extranjero"
   (Outlander), which is the reason it reads better. But the corpus is 98
   vocative "extraño" against 41 "forastero" and glossary.tsv has no row.
   Recommendation: adopt "forastero" for the vocative "stranger", add the
   glossary row and a DECISIONS entry, and sweep the remaining "extraño"
   vocatives in a pass of their own. Rejected: reverting the batch to
   "extraño", which is the calque and collides with "extranjero".
2. "steward" (1733929112492813003 and some fifteen more). The corpus says
   "sobrecargo", which for a Mexican reader is a flight attendant or a ship's
   purser, not a household or faction officer; the corpus already splits
   (Almalexia's Chief Steward is "Administrador") and glossary.tsv has no row.
   Recommendation: glossary row Steward -> "administrador/administradora",
   swept over the fifteen records at once. Rejected: keeping "sobrecargo",
   which is what the corpus has but misreads outside a ship.

Sweeps to run with this run's commit:

- "La Sexta Casa ha emergido" -> "La Sexta Casa se ha alzado" in the 47
  records the batches did not touch (56 of the 58 occurrences are in
  `31_Dialogue/2859_Greeting_1.json`), and "su veredicto es la muerte" ->
  "su sentencia es la muerte" in the 15 remaining occurrences, so the
  Dagoth twin set stays one text.
- 240685064921014667 (the Gnisis caravaner's other greeting): "Y si acabas de
  llegar a Gnisis" -> "O si acabas de llegar a Gnisis" and "Y si quieres dar
  con alguien en particular" -> "O si quieres dar con alguien en particular",
  the same "Or" ruling as 31677139081450730413.
- 2029221758321562073 (Molag Mar caravaner): "Y si acabas de llegar a Molag
  Mar" -> "O si acabas de llegar a Molag Mar", same ruling.
- Two decisions need `--force` on the link check: 12153204811192127890
  ("oportunidades"), 93157056201147893 ("esclavo") and 213551242822833462
  ("patrón").

Rules learned: broken-grammar NPC speech (orc pidgin) is deliberate flavor and
is mirrored in shape, like the Khajiit and Argonian tics; when an English
sentence lists alternatives with a repeated "Or", the disjunction is content
and survives in Spanish; a gender slip beats a topic link, the same way an
accidental link never outranks fidelity.

## Run 19 (mw-topic-001..050): 1394 accepted, 119 corrected, 40 disputed

Decided by the reviewer. Verifier taken in eighteen, a third rendering in two,
writer kept in twenty.

- 84843780778111640 "de sus materiales y su manufactura": "craftsmanship" has
  no glossary row, and GUIDELINES' match-the-majority rule points at
  manufactura (17) / artesania (14); "de factura" is one record and a Mexican
  reader parses "factura" as an invoice.
- 123342378321175833 "La mujer sabia de los Ahemmusa": the English of this line
  is lower-case "the wise woman". The casing follows the English: the
  proper-noun table protects the office title "Mujer Sabia" where the English
  capitalizes it, and the brief's "never uppercase one" governs the rest. The
  batch shipping both casings inside one topic is correct, not a defect.
- 205451407245156174 "heroes y mujeres sabias" (writer kept): the same rule from
  the other side; the English here reads "heroes and wise women".
- 21966260841302814236 and its six twins (1577825105654612778,
  27807290662933425846, 2298635783175832097, 16231177372799010764,
  27389188481818811287, 3407360897226341) "puede dirigir sus golpes": "is able
  to target its blows" states a capability, and in a stat explanation the
  modality is the content. The "efectividad" -> "eficacia" half stands either way.
- 11402119741660918784 "Él debe darte la túnica del adalid.": the English has no
  cleft; a contrastive pronoun is all the disambiguation brief 5 licenses.
- 1005424931737131547 and its twin 209182738170817653 'la raíz "-man" o "-men"':
  the analogy is between in-world roots, and the closing clause ("los humanos son
  hombres") already lands it in Spanish; "-hombre" invents an in-fiction etymology.
- 11705292952047724908 "Me has hecho... es decir, nos has hecho famosos.": the
  English breaks off before the adjective, so the slip lands on the pronoun and
  "famous" is said once; the writer's "famosa..." repeats the verb.
- 2880613212296422873 "ya me entiendes": "you understand" is the idiomatic filler
  the upstream already had. Writer kept on "empleado" for "hireling": it is the
  word every dialect knows and "asalariado" is the technical one (see the sweep).
- 161071963925511592 "Estoy muy decepcionado contigo, %PCName.": "estar
  decepcionado con alguien" is not a calque and eight twins already read it
  (run 11 twin-set rule). The writer's "a alguien con tu reputación" is kept.
- 13529138422436327926 "Estoy decepcionado, pero...": the same formula; "I am
  disappointed" is a state and the subjectless "Me decepciona" dangles.
- 3032025548405327327 "No te involucres con ella.": "get involved with" is
  associate; "meterse con alguien" is read in Mexico as provoking her.
- 65412813424900431 "Estos escritos siguen pendientes.": anaphoric, and it keeps
  the "currently" the English has.
- 27050156118185519 "Ve a expiar tus culpas y quizá podamos volver a hablar." (T):
  "Make amends" is a bare imperative; the writer's "Trata de" hedges it and the
  verifier's "Debes" states an obligation. "Ve a expiar" is the sibling
  161071963925511592's own formula, keeps the topic id "expiar" and the mood.
- 3241023336851719883 "Ve a expiar tus culpas y vuelve a hablar conmigo.": same
  ruling, and here it is the verifier's own wording.
- 4019180222525518104 "Si cambias de parecer, házmelo saber." (T): run 18 already
  settled this for the protected topic id "saber" (32016195263103932021,
  3014915226272654529); both agents were rebuilding a sentence that was already
  right. The writer's "Te iría muy bien en la Casa Hlaalu" is kept.
- 13284187682860815979 "cuando agarres un poco más de cuerpo": "fill out a bit"
  is Crassius being lecherous about the player's build; "engordar" is getting fat
  and reads as a reproach.
- 5531264002817717188 "Y tenían el pelo raro.": "traer el pelo" is regional where
  "tener" is universal, and the Mexican tie-break only applies when no word every
  variety knows exists.
- 235371551978806463 "es la mejor ropera de Ald'ruhn": "the fine clothier" praises
  the clothier, not the clothes, and the profession noun is the one the
  RS_Shirts journal entry uses ("Bivale Teneran, la ropera de Ald'ruhn").
- 1104969302050528718 "el viejo sindicato criminal aquí en Morrowind": run 4
  settled "here in X" as "aquí en X" (2835389051537227090), and "de aquí, de
  Morrowind" stutters against the next sentence's "por aquí".
- 26222170711033919771 "Has honrado mucho al Templo": "hacerle un honor a alguien"
  is granting someone a distinction; the English says the deed raised the
  Temple's honor.

Writer kept: 310313571241262418 ("una recompensa por matarla": bare "por ella" is
ambiguous in Spanish and the killing is what the whole line is about);
644392992292611115 and 1981528871510324346 (both procedural, DECISIONS 54(4):
"contacto" for "a contact" and the dropped idiom "ring of truth" lose the
accidental links "contrato" and "anillo", so both need --force);
30914210303075015464 ("Lady Azura": GUIDELINES lets an English-kept "Lady" hold
its capital, and Dratha's other line 220831367616332370 already reads it);
3020531837167412839 in all five sanguine-armor topics ("La destreza de Mephala te
bendecirá": brief 3 asks for the agent as subject, and the agent the English names
is the skill); the four Imperial-cult rank lines 7489177882980625032,
296626785382327551, 5134101771476218428, 124401521639847837 ("Ya alcanzaste": the
"Ya + present perfect" -> preterite rule, DECISIONS 59); 11325119871413826108
("Yo no puedo ascenderte": the line does contrast the speaker with the councilor,
brief 5); 3276711902536930469 ("dueño y encargado del Muro Sur": the doublet is
characterizing bluster and he does run the place; 29514217721477624569 moves with
it); 24745743588027036 ("¿Y esperas que me crea semejante cuento?": same
rhetorical force, and the more natural Spanish outburst before "¡GUARDIAS!");
2269785181847612796 ("Toma, es tuyo.": run 12 rejected stacking "Ten" on "Toma");
2768312471171738349 ("tiramos derecho": after "no somos muy corteses" it half
carries the bosmer's frank/archer pun that "buena puntería" throws away);
16591120921549028773 ("o al menos de nadar muy bien": the English "but be a very
good swimmer" is the fallback for those who cannot fly or water-walk);
312892593055916967 ("Te expulsaron": run 9's agentless-passive rule, and it does
not gender-mark a female player; the 16 twins are swept below);
1806026616964426083 ("Ay, ... Bueno,": Drarayne Thelas is exactly the fussy
speaker the brief's filler quota exempts, and the English carries both markers);
216213992263422694 ("Ald'ruhn pasa por ciudad Redoran": the English's "even
though ... actually" licenses the appearance reading).

Owner call: the corpus casing of "mujer sabia" (91 lower case against 41
capitalized). Recommendation: adopt the English-case rule this run used --
capitalized only where the English capitalizes the office title, as
scratch/20260904-proper-nouns.tsv intends -- and sweep the divergences in a pass
of their own, since the two disputes above are the same word two ways. Rejected:
capitalizing every occurrence on the strength of the proper-noun table, which
would uppercase the many generic "una mujer sabia" the English lower-cases.

Sweeps to run with this run's commit:

- "Has sido expulsado, pero quizás puedas volver a unirte a la Legión Imperial."
  -> "Te expulsaron, pero quizá puedas volver a unirte a la Legión Imperial." in
  the 16 twins outside the batch (312892593055916967 is the batch copy).
- "Consigue expiar tus culpas" -> "Ve a expiar tus culpas" in the 24 occurrences
  outside the batch (src has 26, two of them this run's own records):
  "conseguir expiar" is not Spanish, and the two batch records now read
  "Ve a expiar".
- Inside the batch files, for consistency with the two rulings above:
  2984416372124716826 (mw-topic-017.000) back to "Estoy decepcionado contigo,
  %PCName." (its eight twins all read it), and 18015720878513639
  (mw-topic-011.000) "asalariado" -> "empleado", so Fyr and Vistha-Kai describe
  the same "hireling" with the same word.
- Two records need `--force` on the link check: 644392992292611115 ("contrato")
  and 1981528871510324346 ("anillo"), both accidental links.

Rules learned: the casing of an office phrase that the proper-noun table protects
follows the English's own case, so the table and the brief's "never uppercase
one" stop contradicting each other; where a rebuilt sentence was already settled
by an earlier run (the "házmelo saber" topic id), the settled wording wins over
both agents.

## Run 20 (mw-topic-051..100): 1519 accepted, 137 corrected, 50 disputed

Decided by the reviewer. Verifier taken in thirty-five, writer kept in fifteen.

- 536523139115938165 (Davina) "Los guardias rojos son excelentes sirvientes": a
  plural article on an unflexed noun is a grammar defect, the corpus majority is
  "los guardias rojos" (21 against 10), and the topic id "Guardia Rojo" survives
  in "las mujeres guardia rojo", where the unflexed form is the right apposition.
- 310192794675484196 "Soy una orca.": Bulfim gra-Shugarz is a woman and a gender
  slip beats a topic link (run 18 rule, "esclava" and "patrona"). The upstream
  "una orco" was a hybrid. The topic "Orco" is lost here; apply with --force.
- 2899616276292195302 "¿Es por mi cuenco de plata perdido?": run 18 settled that
  the English distinguishes "Is this about" from "are you here for"; "¿Vienes
  por...?" adds a movement the English does not assert.
- 51864883781213184 "no puedo tener a alguien con tu reputación en la Bal
  Molagmer": four of the five twins put the object before the locative, and a
  twin set that reads well is matched (run 11).
- 138615532154354579 "Modérate un poco": "Tone down your act" is moderating
  conduct, not calming down. The English settles it against the seven twins,
  which are swept below.
- 214430190641312935 and its three twins (1144928575323056655,
  27964835942223609, 995868782238031149) "los santuarios imperiales de las
  poblaciones": the English says "Imperial shrines", "fe" is invented, and the
  four sibling records the writer left alone already read "santuarios
  imperiales". The bare topic "imperial" is lost to the longer "culto imperial";
  apply with --force.
- 229924319105306354 in all four sanguine topics "Así vuelven a nosotros los
  Hilos de Mephala, uno a uno.": the English inversion "Thus do ... return" is
  solemn, the VS order is native Spanish and not a calque, and the writer's "Así
  es como..." flattens Eno Hlaalu's register. It is also what mw-topic-023
  already wrote for this line.
- 763350323131824126 and its twin 10405300302424723975 "no hay más cura para el
  vampirismo que destruir al vampiro": the English denies that a cure exists;
  the positive "la única cura es" moves the emphasis off the denial.
- 21538143052067225098 and its six twins (6472288652477128840,
  23895263252073118517, 904628996815513762, 512261082634622336,
  29255107962182718759, 28108211933125125330): the eight-spell list, with "rayo
  de chispa", "rayo de esquirla" and "rayo de veneno" on the settled corpus
  pattern (Rayo de hielo, Rayo electrico, Rayo de fuerza). The English names
  eight effects and then explains the "-bolt" naming, which only lands if the
  names are there; the English has the same missing-Spell-record problem and
  says them anyway.
- 293982934125031571 "la belleza de la figura desnuda": "la forma desnuda"
  tracks the English word for word where "figura" is the Spanish phrase.
- 1864929507199005132 "Su dije...": a cited item name follows its record's name
  field (run 15 and 17 rule), and the object the script hands the player is
  "Dije de Delyna". The glossary row is for the Hlervu Locket, a different item.
- 259167841963830948 "en mucho tiempo": the neutral collocation after a negated
  verb; "en un buen tiempo" is regionally marked and the brief asks for the word
  every dialect knows first.
- 2541711780999925546 and its twins 15345307451513614460, 338511016186313421
  "puede inclinar el juicio y las emociones": "sway" is neutral and the sentence
  covers a diplomat as well as a con man; "torcer el juicio" is perverting it.
- 915531942587830122 "%Name la ve muchas veces.": the Khajiit present is a
  deliberate tic and survives in shape (brief, Register).
- 2010214589176655611 "Nunca había oído hablar de un pez carnicero...": "oír de"
  is the anglicism; "oír hablar de" is the Spanish collocation.
- 5346265441967722612 "Tú eres el Profetizado.": the English capitalizes the
  standalone epithet, and casing follows the English's own case (DECISIONS 63).
  The epithet joins the proper-noun table (sweep below).
- 21555197272276730297 and its four twins (63112098949915328,
  1888110103233583886, 5489153242238223035, 2197315804952815701) "No podemos
  curarla.": "We can't cure it" is inability; "No sabemos" reads as lack of
  know-how, and the upstream was neither a calque nor unnatural.
- 1748611858264948105 "Oh, ¿has visto las lámparas gemelas?": one "Oh," in a
  paragraph is inside the quota (run 18, "Oh, está bien"), the English has it,
  and the twin 5028108573169626757 outside the batch keeps it.
- 3104294602319818203 "Valoramos tu membresía": the current Americanism for
  "membership"; bare "pertenencia" needs a complement to mean it.
- 115163031731528582 "Creía que ella odiaba a los Telvanni": the English marks
  the subject switch ("I thought she hated") and without the pronoun the clause
  garden-paths to a first-person reading. Brief 5 licenses a contrastive pronoun.
- 3222036221572711362 "Lo mejor es expiar tus culpas": the five twins outside the
  batch read it and read well (run 11 rule); the warning force of "Better make
  amends" is carried by the "o nadie va a hablar contigo" that follows.
- 463323875590729410 "¿Y cómo va a ser la Nerevarine si está muerta?": the
  referent is Peakstar and the English says "she". GUIDELINES makes a gendered
  name follow the sex; the brief's "el Nerevarine" fixes the article, not the
  gender of a female referent, and the corpus already has two such lines.
- 1627714415913516768 (both topics) "rompiste nuestro acuerdo ... contigo
  ahora.": the English says "agreement" and puts "now" last, and four of the five
  twins read it that way. The one twin already rewritten in this pass moves with
  it (sweep below).
- 831921881612830529 "El mismo. ¿Qué necesitas?": "That is I" answering to one's
  own name is the fixed Spanish formula "El mismo"; "Yo mismo" drags in "I did it
  myself". Fevyn Ralen is a man.
- 1459212808479224743 "Primero ve a expiar tus culpas": the English is the bare
  imperative "First make amends", which DECISIONS 63(2) rules to "Ve a expiar tus
  culpas"; this record kept "consigue expiar" only because that sweep matched the
  capitalized form. The three twins with the same English move with it.

Writer kept: 536523139115938165 (Jadier Mannick: "un Breton" keeps the capital,
because the topic id is the unaccented "Breton" and a bare lower-case "breton"
next to "los bretones" reads as a typo; the real fix is the rename below);
2082310230136691931 ("Si necesitas curarte más que eso" restores the dropped
"than that" with a verb where "más curación que eso" is noun-heavy);
23066325801462131675 ("demoniacas": both accentuations are valid and no glossary
row settles which spelling prose copies from the Weapon records);
6348107772987417634 and its twin 23983626138753395 ("contra toda lógica":
"perversely" is the savant's judgment of unreason, and "por pura terquedad"
attributes a motive the English does not name); 1285313042877624077 ("¿Sí? ¿Qué
pasa?" is the faithful reading of "What is it?"; the twin is swept to it below);
367930613178823695 ("los espectros del Corazón": wight is espectro and the
project prefers its own coinage to a vague "criaturas"; the term needs a
glossary row); 1615697381450326313 and its three twins (17749156981068711093,
118278111503127637, 28374665720854718: "tres niveles: leve, serio y agudo"
agrees with the head noun, and the feminine anaphor that follows is about the
diseases); 177882818415072153 ("galante" is invariable and does not gender-mark
a female player, run 11 and 19 rule); 269463199827123017 and its eight twins ("a
igualdad de peso y de precio" says what "pound for pound and drake for drake"
says; "de moneda" keeps the coin at the cost of the idiom); 1086934712893522055
("los Arvel viven del trabajo esclavo": the "esclavo" link here is topical, not
accidental, and the added economic shade is mild on a plantation);
208273422225957411 ("buena amistad de Ajira": no Npc record for Bribanne Erien,
so the sex is undecidable, and the phrase keeps the Khajiit third-person tic).

Owner calls:

1. The topic id "Breton" (536523139115938165, Jadier Mannick). The id is the
   unaccented English spelling, so prose that names the race either writes a
   Spanish misspelling or loses the link; run 10 already ruled that a misspelled
   topic id is fixed with rename_topic.py and never propagated.
   Recommendation: rename the topic to "bretón" with scripts/rename_topic.py and
   then lower-case the prose to "un bretón", the demonym rule. Rejected: leaving
   "Breton" capitalized in prose forever, which is what this run ships.
2. "Heartwight" (367930613178823695). A fresh coinage with no glossary row; the
   only other corpus occurrence paraphrases it and the upstream "Criaturas
   Sobrenaturales" is a one-off. Recommendation: glossary row Heartwight ->
   "espectro del Corazón", the wight word, applied to both records. Rejected:
   "criatura del Corazón", which loses the undead sense the English coined.

Sweeps to run with this run's commit:

- "Cálmate un poco, salda tus deudas" -> "Modérate un poco, salda tus deudas" in
  the seven twins of 138615532154354579 outside the batch.
- "¿Sí? ¿Qué quieres?" -> "¿Sí? ¿Qué pasa?" in 1506729542428621866, the twin of
  1285313042877624077 with the same English.
- 2928961812277113889 (Habasi, rewritten earlier in this pass) back to "Habasi ha
  oído que rompiste nuestro acuerdo. Habasi no quiere hablar contigo ahora.".
- "tienes que expiar tus culpas" -> "ve a expiar tus culpas" in the three twins
  of 1459212808479224743 whose English is "First make amends", completing the
  DECISIONS 63(2) sweep.
- "el Profetizado" added to scratch/20260904-proper-nouns.tsv.
- Two records need `--force` on the link check: 310192794675484196 ("Orco", a
  gender slip beats the link) and the four "santuarios imperiales" records
  214430190641312935, 1144928575323056655, 27964835942223609, 995868782238031149
  ("imperial").

Rules learned: a demonym that doubles as a topic id is still flexed for number
where Spanish grammar requires it, as long as one unflexed occurrence carries the
link; a topical link (one whose topic is what the sentence is actually about) is
not the "accidental link" the --force rule is for, and it does outweigh a small
shade of added meaning; an in-game list of spell or effect names follows the
English even when some names have no record of their own, because the English has
the same gap.

## Run 21 (mw-topic-101..150): 1489 accepted, 126 corrected, 42 disputed

Decided by the reviewer. Verifier taken in twenty-eight, writer kept in fourteen.

- 28493109841611815937 and its six twins (716252591567632068, 225265492192628541,
  3085217805288172091, 16628133793159823157, 597531339322583556,
  2909812504499725316) "Hay cuatro clases de hechizos de conjuración:": the
  vanilla English says "four different classes of restoration spells" and then
  lists the four conjuration classes, in the conjuration topic; the restoration
  topic has its own four types (curativos, restauradores, fortalecedores, de
  resistencia), so the English is a copy-paste slip. A one-off English slip is
  repaired, like a misspelled NPC name (run 9), and the repair also drops an
  accidental link to "hechizos de restauración". Apply with --force.
- 840729737232129082 and its six twins (2782091362716810383, 815710329405228975,
  3050776952842713146, 9803214401253319157, 3688255662191031689,
  1756623776980030532) "criaturas de otro mundo desde los reinos exteriores", and
  15682663842864130 with its six twins (3216521985792816683,
  23662178662511613319, 5977132241682112894, 1689116672131531659,
  15644975454601995, 13622126102273914180) "la mayoría de las criaturas de otro
  mundo": "otherworldly" is not "etéreo", which the corpus uses for bound and
  spectral things; in the domination line the sentence contrasts these creatures
  with the undead named right after, so the ethereal reading is a meaning error.
  One decision for both topics; "desde los reinos exteriores" keeps the English's
  own redundancy without stacking two "de".
- 20208306532946321830 "Dranas Sarathram": the English misspells the slave
  trader once ("Sarthram"); the topic id, the NPC record and the neighbouring
  line all spell it Sarathram, and run 9 rules that a one-line English
  misspelling of an NPC name follows the NPC record. The link is restored.
- 17249287041776830643 "Nos ha dejado, %PCRank.": the upstream euphemism is
  terse, matches "She's gone" and matches the sibling 58196731251466740; "Ya no
  está entre nosotros" is more solemn than a Thieves Guild aside, and the pass
  does not rewrite a line that already reads well.
- 2435795662798020478 "Soy la administradora aquí en Balmora.": the writer's own
  "aquí en Sadrith Mora" (13288348632198840) and "aquí en Vvardenfell"
  (259631481163321548) in this same batch settle the shape; "de aquí, de Balmora"
  is fussier than "here in Balmora".
- 4680305161975130 "al Gremio de Magos de Balmora, Ald'ruhn, Caldera o Sadrith
  Mora": "tanto" is protected only because it collides with the Akaviri dagger
  topic, which no speaker of this line answers, and holding it forces a
  "tanto ... como" correlative over a four-item "either ... or" list, against six
  twins. An accidental link never outranks fidelity. Apply with --force; the
  topic "tanto" is a DECISIONS 64(3) candidate for a qualified id.
- 82213225131910383 "el vergel de Vvardenfell": "the green garden" is exactly
  what "vergel" means, and "jardín verde" tracks the English word for word
  (upstream's "pulmón verde" was an invention).
- 60848537344015698 "a menos que logres expiar tus culpas": "unless" is "a menos
  que", and five of the seven twins already read it that way (run 11: a twin set
  that reads well is matched); only 166732153140648023 says "hasta que".
- 2411886402186814771 and its twin 22717167192992624705 "su gobierno ilustrado y
  el imperio de la ley": "rule of law" is "imperio de la ley", which
  35532057162868574 in this same batch already writes, and "ilustrado gobierno"
  fronts a descriptive adjective (brief 4).
- 1677911471328724909 and 18921114831866614791 "Ese es... ¡ese es el casco de
  Felsen/Relmerea!": the English stammer repeats the whole "That's... that's",
  deliberate flavor survives verbatim in shape, and the writer kept the full
  repetition in his own "Tú... ¡tú no eres Felsen!".
- 2993731638832213154 and its twin 17981307113088716827 "lo sagrado de la
  propiedad personal": the English says personal property, the goods a person
  owns; "propiedad privada" is the political term and shifts the sentence.
- 24534293452671821209 "lo bendijo la señora daedra Azura": Azura is female and
  glossary.tsv already lists "señora daedra" as the feminine of Daedra Lord. A
  gender slip beats the upstream majority (11 corpus lines say "señor daedra
  Azura"; they are swept below).
- 31637151315424860 "Cuando tengas también el dinero,": "too" at the end of the
  English clause leaves the Spanish adverb dangling before the comma; the
  adverbial attaches to the verb (brief 6).
- 26345902235092278 "la de ladrón de balcones": "second-story man" is English
  slang, and a word-for-word rendering of slang is the calque the brief's first
  rule forbids.
- 36813067158144453 and its twins 82478706235105200 and 2187515789189713839 "que
  un alquimista necesita para": the English is the plain "apparatus alchemists
  need to make potions", and the topic "necesidad" is answered only by Sul-Matuul,
  so an alchemist's line can never link it. Apply with --force.
- 85403155738245122 "que salió de un guar por donde no era": the writer is right
  that "wrong end" is a euphemism, but "por el extremo equivocado" is the English
  phrase in Spanish words; the native euphemism carries the same joke.
- 9319185523192029877 "Es bueno que haya muerto.": Berne approves of the kill
  ("¿La mataste? ¡Asombroso!"), and "Está bien que..." reads as permission rather
  than approval; the twin 25166277721472414893 also approves.
- 1445032539291688358 and its masculine twin 2025920237158899747 "por juramento y
  obra": "by oath and deed" is the fixed pair "de palabra y obra"; "deed" is the
  act, not a document, and the topic "escrito" belongs to the Morag Tong, which a
  Witch-class speaker never answers, so nothing links. Apply with --force.

Writer kept: 3015328287626727848 ("Ya se fue, %PCRank." for the rank-9 filter:
the three "He's gone" twins have different filters, one of them is a kill, and
DECISIONS 65 requires identical Spanish only when the filters also match);
1035922249219314643 and its four twins ("gremio de oficios": the English glosses
"trade guild" as "an organization of craftsmen and professionals", so the book's
"gremio comercial" is the error, see the owner call); 2937717341137369493
("bastante corriente" carries Eraldil's class disdain, and the variety lexicon
already offers "corriente" as a neutral replacement word); 2072215990178131927
("los muelles menos concurridos": "less public" is not "apartados" either, and no
rule separates them); 10349197382984120600 and its four twins ("que el cliente
sienta que su dinero rindió": the paragraph is about the client, so naming him is
as faithful as the brief's generic "uno" and much lighter); 22407198771860720419
("Jugador"/"Jugar": DECISIONS 63(3) makes casing follow the English's own case,
and the English capitalizes both halves of the pun on the topic "Jugador del
Juego"); 6783262172341916499 and its seven twins ("sucio asesinato", the corpus
majority, pending the owner call below); 21431945678929255 and its two twins
(1750676562642721708, 61477696696217308: "y se hizo maestra" is the natural
Spanish resultative, and the alternative stacks two purpose phrases and drops the
plural "las mujeres ashlander"); 1832192225958397 and its four twins
(8203180452206416885, 4550309812183129931, 1087512314133529716, 179027492269222424:
a "--" pair bracketing an apposition takes parentheses, which is the run 6 rule,
not the single-"--" comma/colon table); 36622168230729808 ("zanjaremos" is
standard Spanish and is not in variety-lexicon.tsv); 24160277251405830782 and its
five siblings ("las Oficinas del canónigo" keeps the upstream and matches the
Danso Indules record outside the batch; see the casing note below);
2815024382274277457 ("y aquí eso es ser forastero" glosses the reserved word,
which cannot agree with Uleni, and the alternative breaks the "y prefiero"
coordination); 2200024487283532241 ("Ahí es donde estás." is the deictic reading
of "That's where you are"; a single out-of-batch twin is not a twin set);
31665155052973218297 ("¿J'Dhannar tiene el azúcar?" keeps the English question
mark, which is the Khajiit rising-intonation tic the brief protects).

Owner calls:

1. "Foul Murder" (6783262172341916499 and seven twins). The crime name is
   rendered "sucio asesinato" 23 times and "asesinato vil" 10 times and has no
   glossary row; "sucio" before the noun is the fronted adjective the brief
   warns about. Recommendation: glossary row Foul Murder -> "asesinato vil",
   with a corpus sweep of the 23 records. Rejected: keeping "sucio asesinato" as
   the majority form, which is what this run ships.
2. "trade guild" (1035922249219314643 and four twins). The Thieves Guild lines
   say "gremio de oficios" after this run; the book "El honor entre ladrones"
   (28_Book.json) renders the same English "gremio comercial". Recommendation:
   glossary row trade guild -> "gremio de oficios" and align the book line in the
   same commit, since the English defines it as craftsmen and professionals.
   Rejected: following the book and writing "gremio comercial" in the dialogue,
   which reads the phrase as commerce rather than a craft.

Sweeps to run with this run's commit:

- "el señor daedra Azura" -> "la señora daedra Azura" in the ten corpus records
  outside this batch (glossary row 73 already has the feminine).
- 929230672168016636 ("That's where you are.") "Es donde te encuentras." -> "Ahí
  es donde estás.", matching 2200024487283532241.
- Casing note, no edit: the cell is "Vivec, Oficinas del Canónigo", so the cited
  place name arguably takes both capitals; the batch and the Danso Indules record
  keep "Oficinas del canónigo" until the casing pass settles it.
- Thirteen records need `--force` on the link check: the seven conjuration twins
  ("hechizos de restauración"), 4680305161975130 ("tanto"), 36813067158144453,
  82478706235105200 and 2187515789189713839 ("necesidad"), 1445032539291688358
  and 2025920237158899747 ("escrito").

Rules learned: a vanilla English slip that contradicts the record's own topic is
repaired, not reproduced, the same way a one-line misspelling of an NPC name is;
a protected phrase whose topic no speaker of that line can answer never links at
all, so it is not a reason to keep stiff Spanish -- the accidental-link rule gets
a speaker test; and a single out-of-batch twin is not the "twin set" the matching
rule is about, so a more faithful reading wins and the twin is swept instead.

## Run 22 (mw-topic-151..175): 28 disputed

Decided by the reviewer. Verifier taken in twenty-one, writer kept in four, a
third rendering in three. The writer was the Codex CLI, not Claude.

- 8530279412096829840 "No confío en ti.": the variety target prefers the word
  every dialect knows first; "no me fío de ti" is understood everywhere but is
  the peninsular default, and the upstream was already neutral. The writer's own
  "ni siquiera me caes bien" is kept: it is the real fix in the line.
- 28808202713101558 "de todas las provincias conquistadas de Tamriel es la que
  mejor ha conservado su cultura y sus tradiciones antiguas": a third rendering.
  The writer replaced the English's own "of all the conquered provinces" with
  "las provincias de Tamriel incorporadas al Imperio" and "because of" with
  "gracias a", smoothing away the source's deliberate paradox with "Morrowind
  alone was never conquered"; that is content the English does not have. The
  verifier's fix is right but stacks "es, de todas las provincias..., la que" and
  fronts "su antigua cultura"; the third rendering keeps "conquistadas" and the
  causal "por ... y porque" while putting the adjective after the noun.
- 692832221616331749 "Rolf el Uber": "the Uber" is MMO slang paired with the
  untranslated "Im-Leet", so it is the opaque coinage the guidelines keep as it
  is; "el Súper" reads more Spanish but drops the gag and leaves the pair
  inconsistent. Spell-allow row below.
- 6579323322208010346 "Esta es su tienda.": the English says "her shop" and the
  topic (Nalcarya de Puerto Blanco) supplies the referent in play; naming her
  adds a proper noun the English left as a pronoun.
- 1336715068761718783 "No sé si entiendes quién manda aquí.": "I'm not sure you
  understand" is a menacing hedge, and the Spanish hedge is idiomatic; "Creo que
  no entiendes" turns the understatement into a flat assertion.
- 31276280801395514726 "Entonces vengaste a Nads Tharen...": the recap "So" is
  the whole discourse move of the line, and the upstream "Entonces" already read
  well. Its sibling 12107131721719930511 ("So you found Nads Tharen...") is
  patched the same way in the same file.
- 656107832777416909 "La necromancia sagrada es justa; la filosófica, malvada.":
  Sharn quotes the Dunmer position deadpan, and "Es absurdo" three clauses
  earlier plus "Es superstición primitiva" right after already mark it as
  quoted. The writer's "les parece" states an attribution the English withholds.
- 218221251706511636 "Vincular a nuestros muertos": "binding" here is
  spirit-binding, and "atar" can read as tying the corpses; "vincular" is the
  corpus word (it carries the Bound spells) and is unambiguous. A clean word is
  not churned for a synonym that adds an ambiguity.
- 323618749958311718 "ante mi honor y el tuyo": the English repeats "before"
  three times, and this is Vivec in the sacred register, where the brief keeps
  deliberate parallelism. "Por mi honor" is the idiom, but the idiom breaks the
  liturgical series the line is built on.
- 1661063092740729706 "No sé nada de ese tipo, solo que...": the English and the
  upstream put the denial first, and "the fellow" is dismissive; the writer
  fronts the exception and flattens "ese tipo" to "él", which then trails the
  verb that needs it.
- 2312725998153272213 "No puedo hablar de negocios...": Crassius is bound by
  House rule, the modal is in the English, and the line had no calque. The pass
  does not shave an accurate modal off a clean line.
- 1421115768578218533 "No. Addhiranirr no habla de esto contigo.": brief 2 turns
  an English present progressive into the simple present, the clipped present is
  the Khajiit voice, and one of the two twins already reads that way. Swept
  below so the seven records of the family agree.
- 122777976790826964 "Debe de ser nuevo en la ciudad.": "He must be new in town"
  is an inference about status; "acaba de llegar" states an arrival the speaker
  does not claim to know about, and adds "Al parecer" on top.
- 36103073197229064 "Fuertes, tercos y recios": the protected topic word
  "resistencia" is two words later, so "resistentes" makes an echo the English
  (hardy / resistance) does not have. "Recio" is standard and known everywhere.
  Its twin 10946311421306318991 is patched identically in the same file.
- 30647273571651030033 "¡Entonces enseñémosle juntos a esta bruja el camino a su
  tumba!": a third rendering. "Mandar a la tumba" is idiomatic but drops the
  image the English builds ("show the way to her grave"), which the untouched
  twin keeps; the third rendering restores "this witch" and "her grave", which
  the twin had blurred to "esa" and "la". The twin is swept to match.
- 3918256893150817794 "Sí, soy Ondres Nerano.": "Yeah" from an annoyed Hlaalu
  noble is curt and unbothered; "Así es" is a more formal confirmation, which is
  the opposite register.
- 24280126882969123798 "Quien te habla.": the standard Spanish for the
  telephone-answer "Speaking.", and it matches the twin that reads well
  (2026931390522213661). "El mismo que te habla" blends two formulas.
- 645431634233125478 "vengo pensando": "Since Orvas Dren died, I've been
  thinking" is the genuine durative the brief exempts by name ("andar or seguir
  + gerundio is often the right durative"); with "Desde que murió..." opening the
  sentence, the simple present drops the aspect that carries the meaning.
- 16835272701424723734 "el Gremio de Luchadores sobrevivirá aquí en Vvardenfell":
  a third rendering. The writer dropped "here in Vvardenfell"; the verifier kept
  the upstream's stiff comma nest. Attaching the locative to the verb keeps the
  speaker's deixis and reads straight through.
- 157944771029131806 and its twin 3339139551992030282 "y Pelagiad parece más un
  pueblo del oeste del Imperio": the English coordinates with "and" and repeats
  "Pelagiad"; "por lo que" adds a causal claim the English does not make, and
  the same clause in 185841235121794463, 1996750781399914273 and
  1915425977109825092 of this same batch keeps "y Pelagiad parece", so the
  writer's version leaves the batch disagreeing with itself on one sentence.
- 16124219811729521868 "Así que el buen oficial decidió...": Larrius Varro's
  nursery-tale cadence repeats "the good officer" on purpose, and the writer kept
  the long repetition ("la mala gente que sobornaba al mal magistrado") while
  eliding the short one, which is the half that sets the rhythm. Brief 5 is about
  subject pronouns, not repeated noun phrases.
- 1304524464103348091 "un asunto de los altos Telvanni": the writer's "de alto
  nivel de los Telvanni" chains three "de" in six words, which is a defect on its
  own, and "high Telvanni" reads as the senior Telvanni, the people Estinan
  serves. One decision for the four records that share the clause
  (4709312971804825108, 3179556482263026859, 12476278541650717800), all patched.
- 320962972120326784 "Hay que reconocerlo:": "Granted," is a concessive
  connective, and "ceder" is a live topic id only because the upstream
  mistranslated it as "Ceder,". The topic "ceder" is answered by Bolvyn Venim
  alone, who can never speak a line filtered to cell Tel Branora with
  disposition >= 50, so the link is dead and DECISIONS 67(4)'s speaker test
  applies. Apply with --force.

Writer kept: 3022418122005321064 and its twin 8824317432448917152 (plain "y" is
the normal Spanish for "both ... and"; "a la vez" adds an adverbial the sentence
does not need); 31458209292949325837 ("cuando le trajera": Ernil is dead and
never delivered, so the reward clause is contingent and the subjunctive is right
even though the English is a past indicative); 2038308431655529886 ("frente a la
astucia y el engaño": "risk it to cunning and deceit" is genuinely ambiguous
between exposing his gains to another's trickery and staking them on his own,
and the English does not disambiguate); 2313110342475128931 ("si se perdió,
perdió el interés o se lo comieron": the English "if he got lost interest, or
got eaten" is a botched edit, and run 21 settled that a vanilla slip is repaired,
not reproduced -- "got lost" is also what "a guy never comes back" is about).

Sweeps recommended:

- "Addhiranirr no hablará de esto contigo" -> "Addhiranirr no habla de esto
  contigo", 7 records in 3 files (2871_Nerevarine.json 3, 2855_Contrabando.json 2,
  0996_culto_de_la_Sexta_Casa.json 2), one of which is the batch record already
  patched; the family covers the bare line and its two "porque..." variants.
- In the same family, "porque a Addhiranirr le distrae mucho un molesto
  recaudador de impuestos" -> "la distrae", 1 record
  (0996_culto_de_la_Sexta_Casa.json); the other two already say "la distrae" and
  Addhiranirr is female (leísmo, DECISIONS 47).
- "¡Entonces enseñémosle juntos a esa bruja el camino a la tumba!" ->
  "¡Entonces enseñémosle juntos a esta bruja el camino a su tumba!", 1 record
  (1158_mentiras_sangrientas.json, id 14496281543190528927), the run 21 twin of
  30647273571651030033.

Forced links:

- 320962972120326784 ("pequeño consejo", Mollimo/Therana) drops the protected
  topic "ceder". The id exists only because the upstream read "Granted," as the
  verb; the topic is answered by Bolvyn Venim alone and his line is filtered to
  his own journal state in Ald'ruhn, so no speaker of a Tel Branora line can ever
  link it. Apply mw-topic-175.000 with --force; every other touched file dry-runs
  clean without it.

Glossary / prose-ok / spell-allow rows:

- spell-allow: `Uber	# M'Aiq's MMO joke, "Rolf el Uber", 1x`. It pairs with the
  existing `Leet` row for "Im-Leet" in the same line.
- No glossary row. "recio" and "vincular" are ordinary words, not decided terms.

Owner calls:

1. The topic id "ceder" (DECISIONS 64(3) triage). It is a bare verb, it exists
   only as a mistranslation of an English topic Bolvyn Venim answers, and it
   collides with the ordinary Spanish verb. Recommendation: rename it to a noun
   form with `scripts/rename_topic.py` -- "rendirse" or "rendición" -- and drop
   the accidental protection from every line that merely uses the verb.
   Rejected: leaving it and forcing "ceder" into unrelated prose, which is what
   produced the writer's "En algo tengo que ceder" here.
2. "Rolf the Uber" (692832221616331749). Keeping "Uber" preserves the leet-speak
   gag and matches the untranslated "Im-Leet", but to a 2026 Mexican reader
   "el Uber" reads first as the rideshare app. Recommendation: keep "el Uber"
   with the spell-allow row, on the guidelines' rule that an opaque coinage stays
   as it is. Rejected: "el Súper", which reads as Spanish but strands "Im-Leet"
   as the only English half of a two-part joke.

## Run 23a (mw-topic-176..200): 22 disputed

Decided by the reviewer. Verifier taken in thirteen, writer kept in four, a
third rendering in five. Writer and verifier were both Opus.

- 119802667289912807 "Bien por ellos.": "More power to them" is a wry blessing,
  and the speaker's point is that some people go for the challenge on purpose.
  "Allá ellos" is washing one's hands of them, which reverses the attitude.
- 2725921431877518630 and its twin 1381779252051721597 "si quisiera saber": the
  English is a present hypothesis ("the person I'd talk to if I wanted to know"),
  and the writer's "acudía siempre que quería saber" turns it into a past habit
  the speaker never claims, only to keep the protected topic "quería saber". That
  topic is answered by Boderi Farano alone, filtered to journal
  A1_11_ZainsubaniInformant >= 20, and she is class Publican while both lines are
  filtered to Apothecary and Apothecary Service, so no speaker of either line can
  ever link it: the speaker test of DECISIONS 67(4) and 68(8) applies. Applied
  with --force.
- 1851625773620019475 "En fin.": "Oh, well" is resignation and both readings say
  so, but the target asks for the word every dialect knows first and only
  tie-breaks with Mexico. "Ni modo" is the Mexican form where a neutral one
  exists.
- 3843120242447521497 "la rata de los yermos ... Las ratas de los yermos se
  encuentran por todas partes": a third rendering. "waste rat" is already "rata
  de los yermos" in the four Chancro Herrumbrado records ("It may be contracted
  from the waste rat"), so "rata de los páramos" would break "one English name,
  one Spanish name"; the verifier's word wins on the corpus, not on taste. The
  third rendering also repairs a vanilla slip under the rule of entry 67: "Cave
  rats are found everywhere, often in close proximities to their slightly larger
  relative, the cave rat and the rust rat" lists the cave rat as its own relative,
  and the paragraph introduces the waste rat and then describes it, so the subject
  is the waste rat. "rust rat" has no other occurrence and stays "rata de
  herrumbre". Glossary rows below.
- 1342724055123930659 "elige pareja y ponte a moverte": the same speaker
  (Hlireni Indavel) says "pick a partner, and start swinging" in
  1973114401957732587, where the line is explicitly a dance and the corpus already
  reads "elige pareja y ponte a moverte". One speaker, one phrase, one rendering;
  "ponte a repartir golpes" also spoils the dance-for-violence euphemism the
  character builds.
- 1576720351886129646 "para un arranque de fuerza en plena pelea": "golpe de
  fuerza" is a fixed phrase for a show of force, so it reads past the intended
  "short burst of power"; "arranque" carries the burst and its brevity.
- 1749492502145129794 and 24938220543234722849 "simpatizante": a third rendering
  (the writer's text with the corpus word restored, keeping "sitio", which the
  verifier changed by preference). "retainer" is genuinely a paid servant and
  "simpatizante" is a poor rendering, but Retainer is rank 2 of all three Great
  Houses and 04_Faction.json names it "Simpatizante", so the player reads that
  word on their own sheet and in some two dozen prose records. Fixing it in two
  lines would break the link between the line and the rank. Owner call below.
- 610086641422821251 "Como tengo caridad y compasión, me aflijo.": "I grieve" is
  the verb, and "me duele" leaves it subjectless in Dagoth Ur's elevated register.
  The rest of the writer's rewrite stands.
- 10635168362742624578 "preferiríamos tener la cédula de Caldera": "would much
  rather have" is a present counterfactual preference, and the sentences after it
  comment on the present arrangement; the writer's "habríamos preferido" puts the
  wish in a past that never closed. Two out-of-batch twins are swept to match.
- 3286199062031024269 "Muy famoso.": the English opens and closes on "Very
  famous", and the brief keeps a deliberate repetition as parallelism. The orc's
  broken register also does not reach for "Famosísimo".
- 24480637466627054 "nadie se nos compara": "we stand alone" means to have no
  peer, and "nos alzamos solos" is the word-for-word shape, which in Spanish reads
  as rising alone rather than standing above.
- 22525220452408515427 "Sí, era una de los sirvientes de Ralen Hlaalo.": a third
  rendering. Uryne Nirith is female, so "una" is right, but "las sirvientas"
  asserts an all-female household the English does not have; dropping the
  verifier's "yo" removes a subject pronoun the line does not contrast (brief 5),
  and "una" already marks the speaker.
- 27644243831807731996 "Sí, nos hemos rebelado.": the writer's "nos rebelamos" is
  ambiguous between present and preterite in the first plural of an -ar verb, so
  the line can be read as a single past act; the present perfect states the revolt
  and leaves it standing.
- 3236713812201266595 "que está en posesión de alguien del todo indigno de ella":
  a third rendering, the upstream phrasing with the writer's other gains kept.
  "obrar en poder de" is administrative-legal Spanish, a register Neloth's
  pompous but ordinary English does not have; "en manos de" drops the formality
  the English does keep.
- 156044058427417824 "He oído que yace en Bthuand": the English puns on "lies"
  (the shield rests there, the former owner lies dead there), and the second
  "yace" is in the line either way, so "se encuentra" breaks an echo that costs
  nothing to keep.
- 1438120599186623259 "El maestro herrero Hilbongard de Skyrim forjó en la Primera
  Era un artefacto legendario con ese nombre": the writer's clitic left
  dislocation of an indefinite object ("Un artefacto legendario con ese nombre lo
  forjó...") is marginal in Spanish, which admits the construction for specific,
  usually definite topics. Its twin 31546307791646227693 is patched identically in
  the same file.

Writer kept: 686310959678021230 ("por la pinta y el modo de moverte": "pinta" is
colloquial, not regional, and current in Mexico; the thief's cant register earns
it, and the verifier's "por cómo te ves y cómo te mueves" repeats the
subordinator); 1216548943246229535 ("quiero saber de ello": the brief retires
"házmelo saber", and "saber" is a protected topic, so the verifier's "quiero que
me lo hagas saber" keeps the link by restoring exactly the shape the brief
retired; the writer's keeps the link and reads straight); 824626281811019302
("los miembros del Gremio": the record's own first sentence says "El Gremio" of
the same organization, and the corpus runs 526/132 for the capital when a named
guild is meant; the brief's "never uppercase one" is about carried English
capitals of ordinary common nouns); 11940141231877526804 ("Ahora eres
%NextPCRank %PCName de la Casa Redoran": the corpus uses both orders and the
Telvanni sibling uses this one; the upstream apposition also lands the emphasis
on the name the player already has rather than on the rank being conferred).

Sweeps recommended:

- The "últimos rumores" twins of 10635168362742624578, 2 records
  (src/Espanol - Tribunal/22_Dialogue/0761_ltimos_rumores.json,
  src/Espanol - Morrowind/31_Dialogue/2061_ltimos_rumores.json; rg -c on the old
  string gives 1 each). Old: "La Casa Hlaalu tendría que tener la cédula de
  Caldera, muchas gracias, y dirigir las minas de ébano nosotros mismos. Pero las
  cosas no han ido tan mal. La Compañía Minera de Caldera, imperial, maneja el
  dinero y hace el trabajo, y nosotros nos quedamos lo mejor con sobornos y
  cohechos. No es de extrañar que los Redoran estén furiosos. Y cuando lo están,
  son peligrosos." New: "En la Casa Hlaalu preferiríamos tener la cédula de
  Caldera, muchas gracias, y explotar nosotros mismos esas minas de ébano. Pero
  tampoco nos ha ido tan mal. La Compañía Minera de Caldera, que es imperial, pone
  el dinero y hace el trabajo, y nosotros nos llevamos la mejor tajada en
  comisiones y sobornos. No es de extrañar que los Redoran estén furiosos. Y
  cuando lo están, son peligrosos." ("tendría que tener" is "should have", not
  "would much rather have", and "cohecho" is legalese for "graft".) Neither
  record is an item of any pending mw-topic-2xx unit.
- No sweep for "rata de los yermos": the four Chancro Herrumbrado records already
  carry it and the batch record now agrees with them.

Forced links:

- mw-topic-179.000 (2725921431877518630 and 1381779252051721597) drops the
  protected topic "quería saber". The topic is answered by Boderi Farano alone
  (class Publican, journal-filtered to the Zainsubani quest), and both lines are
  filtered to the apothecary classes, so the link can never fire: speaker test of
  entry 67(4). Apply with --force. Every other touched file dry-runs clean:
  mw-topic-176.000, 182.000, 184.000, 185.000, 187.000, 188.000, 189.000, 190.000,
  192.000, 194.000, 195.000, 200.000.

Glossary / prose-ok / spell-allow rows:

- glossary: `waste rat	rata de los yermos` (5 records: the four Chancro
  Herrumbrado twins and mw-topic-184's predator line).
- glossary: `rust rat	rata de herrumbre` (1 record; the only occurrence in the
  corpus, so the row exists to hold the coinage).
- glossary: `nix-hound	sabueso de la nada` (already the corpus form and a
  protected topic; the row records it).
- No spell-allow row: every word used is in the dictionary.

Owner calls:

1. The Great House rank "Retainer" is "Simpatizante" in 04_Faction.json (all
   three Houses, rank 2) and in about two dozen prose records. A retainer is a
   sworn, paid servant of the House; "simpatizante" is a sympathizer, which is
   the opposite of a sworn member and reads as a fellow traveller.
   Recommendation: rename the rank to "Servidor" with the faction record and the
   prose in one commit, and add a glossary row, so "Telvanni retainer" lines can
   say what the English says. Rejected: keeping "Simpatizante" indefinitely,
   which forces every prose line about retainers to use a word that contradicts
   the English (this run kept it in two lines only to avoid splitting the rank
   from its prose mid-pass).
2. "Guildsman" and the bare "el Gremio". The brief says a carried English capital
   is never introduced, and proper-nouns.tsv gives "Gremio" a capital when a named
   guild is meant; the corpus runs 526/132 for the capital. Recommendation: state
   in DECISIONS that "el Gremio" standing for a named guild (Fighters, Mages,
   Thieves) keeps the capital, and that "los miembros del Gremio" follows it, so
   writers stop re-litigating it per record. Rejected: lowercasing the short form,
   which would leave a record saying "El Gremio busca..." and "los miembros del
   gremio" two sentences apart.

## Run 23b (mw-topic-201..225): 16 disputed

Decided by the reviewer. Verifier taken in nine, writer kept in five, a third
rendering in two. Writer and verifier were both Opus.

- 25977201352954931710 "Los Hilos de la Tejedora de Telarañas vuelven a nosotros
  uno por uno.": DECISIONS 68(2) already settled "return to us one by one" as
  "vuelven a nosotros uno por uno", and 9 records in src/ carry it. Not reopened.
  The lower-case-English sibling 1436670373263130998 ("The threads of the
  Webspinner...", 5 records, 5 entries across mw-topic-201.000 and 201.002) is
  patched to the same shape, keeping the English's own lower-case "hilos"; one
  entry of it in 201.001 already read so, so the run had split against itself.
- 19449303251641231983 [Negativa sanguínea] "¿Ha de volver a las manos negras de
  Mephala?": a third rendering. "Shall it be returned" is deontic and agentless;
  the writer's "¿Volverá...?" and the verifier's "¿Se devolverá...?" are both
  plain futures, which read as a prediction where the English is a proposal the
  player then answers "Sí, aquí está." / "No.". "ha de volver" keeps the modality
  and the agentlessness, and the protected "Movis Darys" and "Manos" survive.
- 3020531837167412839 "Mephala te bendecirá con su destreza.": the corpus is not
  split 2-1 but 17-1 -- every other Threads record already says "con su
  destreza", and only this one record says "habilidad". One English name, one
  Spanish name; the twin count in the item was a partial view. Sweep below for
  the five records of the same id that still carry the old word order.
- 290953272132517159 "todos los Hilos llevan a sus manos negras" (four entries:
  mw-topic-202.000 Saber Transcendente, 202.001 Hoja Veloz and Ligereza, 202.002
  Tajo): "llevar a" is the ordinary Spanish for a path leading somewhere ("todos
  los caminos llevan a Roma"), the upstream was already idiomatic, and the four
  sibling records of this id are exactly the four in the batch, so "conducen a"
  would have been a lateral change applied to all four. Reverted in all four,
  including the two that were not listed as disputes.
- 378148362883618147 "Mephala te bendecirá con parte de sus habilidades.": the
  record's own result script is Player->AddSpell SkillMephala_SP, so "a portion
  of her skills" is literally skills; "dones" adds a word the English does not
  have. The three records of this id now all read the upstream sentence again.
- 2176720742278083671 and its twin 22456229852861814224 "Estas hembras aladas y
  mágicas...": writer kept. Golden Saints are Creature records ("Santo dorado"),
  the line is a bestiary note by a sorcerer about what their hearts are worth,
  and the English "females" is the same clinical noun. "mujeres aladas" asserts
  a humanity the bestiary frame withholds. Both twins keep one wording.
- 1263919471067115275 and its in-batch twin 3089380191631874 "necesitan hechizos
  y pociones diferentes": the stiff "tienen necesidad de" existed only to keep a
  link to the topic "necesidad", which DECISIONS 67(4) already dropped under the
  speaker test -- Sul-Matuul alone answers it and both lines are spoken by any
  Pauper. Both twins take the plain verb, so they stay identical. Forced link
  below.
- 1529690363068611610 "y en Tel Mora, la torre de la maestra Dratha, hay un
  asentamiento mayor, con muchos comerciantes y mercaderes.": a third rendering.
  The writer made the tower be the settlement, which the English does not say;
  the verifier's "tiene alrededor" adds a preposition of its own. The locative
  "en X hay" says what "X has a larger settlement" says without either. The
  writer's restored "¿Y quién no?" for the dropped "Who wouldn't?" stands.
- 25879152062699229239 "entrenarte por su cuenta": writer kept. "on the side"
  here is a plantation hand's aside about trainers doing it apart from their
  duties; "de forma extraoficial" is bureaucratic register in a spoken line, and
  "por su cuenta" carries the same "not part of the job" sense.
- 14070324592755230041 "como si hubiera alguien nuevo en escena": "a new player"
  is a dead metaphor for a new participant, and "jugador" for an actor on a scene
  is a recognizable anglicism even propped up by "en la partida". The Blades
  agent's register is plain, not sporting.
- 221546470299811993 "Llévate tus preguntas a otro sitio, pastor de guars.":
  writer kept. "entrometido" is the corpus rendering of the bare expletive
  "fetcher", but "fetcher" is a swear word, not a term, so the one-name rule does
  not reach the compound "guar fetcher"; "entrometido de guars" is not Spanish,
  and Drinar Varyon is a Hlaalu noble, for whom a guar-herder sneer is in
  character and keeps the guar the English has.
- 1673412749170796935 "Eres tan inútil como patético. Fuera de mi vista.": the
  upstream dismissal is the blunter and more idiomatic one and was already
  calque-free, so the rewrite bought nothing; Dhaunayne Aundae's contempt wants
  the shorter line.
- 65849731318017552 and its three twins "los tres dioses-reyes inmortales":
  writer kept. Pass 6 has already applied "dioses-reyes" to the exact parallel
  lines -- Almalexia's four records (mw-topic-015.000) and the two "política y
  religión" records of run 23a (mw-topic-188.000) -- so taking "reyes-dioses"
  here would split the Tribunal's three god topics three ways mid-pass. Sweep
  below brings Vivec, Templo and the Tribunal plugin into line. The writer's
  lower-case "pilar", "artífices" and "magos" stand (DECISIONS 46).
- 13515282022102628297 "de sus mujeres sabias": DECISIONS 63(3) settled that
  "wise woman" follows the English's own case, and the English here is the
  generic lower-case "their wise women"; the proper-nouns table does not force
  capitals on the generic use. Not reopened. The writer's restored
  "non-Ashlander settlement" clause and the kept topic word "comida" stand.

Sweeps recommended:

- "God-Kings" -> "dioses-reyes", 12 records outside the batch.
  Old "reyes-Dioses" -> new "dioses-reyes": src/Espanol - Morrowind/31_Dialogue/
  3578_Vivec.json (rg -c 4) and src/Espanol - Morrowind/31_Dialogue/
  3515_Templo.json (rg -c 6); the same sweep also lower-cases the stray capital
  D. Old "reyes-dioses" -> new "dioses-reyes": src/Espanol - Morrowind/
  31_Dialogue/3515_Templo.json (1 more occurrence, line 28), src/Espanol -
  Tribunal/22_Dialogue/0827_Almalexia.json (rg -c 1) and src/Espanol - Tribunal/
  22_Dialogue/0837_Sotha_Sil.json (rg -c 1). src/Espanol - Morrowind/28_Book.json
  already reads "dioses-reyes" (rg -c 1). None of the 12 is an item of a pending
  mw-topic unit.
- "La destreza de Mephala te bendecirá." -> "Mephala te bendecirá con su
  destreza.", 5 records. The batch item for 3020531837167412839 rewrites only the
  Salto sanguíneo copy; the same id under five other topics keeps the old word
  order. Old: ". La destreza de Mephala te bendecirá." New: ". Mephala te
  bendecirá con su destreza." in src/Espanol - Morrowind/31_Dialogue/
  0656_Armadura_Equilibrada_sangu_nea.json, 0690_Armadura_Impasible_sangu_nea.json,
  0779_Armadura_Ligera_sangu_nea.json, 0953_Saber_Oculto_sangu_neo.json and
  1041_Saber_Verde_sangu_neo.json (rg -c 1 each). The first clause of each stays
  as it is ("Con esto has devuelto..." / "Con este anillo has devuelto...").
- No sweep for "uno por uno": the nine records of 25977201352954931710 already
  read it, and the five of 1436670373263130998 are all reached by the batch.
- No sweep for "llevan a sus manos negras" or for "parte de sus habilidades": all
  four and all three records of those ids are items of this run.

Forced links:

- mw-topic-208.000 (3089380191631874) drops the protected topic "necesidad".
  DECISIONS 67(4) already dropped that link under the speaker test: the topic is
  answered by Sul-Matuul alone, and both twins of this line are spoken by any
  NPC of class Pauper, so the link can never fire. Apply with --force. Every
  other touched file dry-runs clean: mw-topic-201.000, 201.001, 201.002, 202.000,
  202.001, 202.002, 209.000, 210.000, 212.000, 213.000, 225.000.

Glossary / prose-ok / spell-allow rows:

- glossary: `God-King	dios-rey` (variant "dioses-reyes"; 19 records once the
  sweep above lands, across the Almalexia, Sotha Sil, Vivec, Templo and "política
  y religión" topics and one book). The row exists to stop the compound being
  re-inverted per record.
- glossary: `Mephala's skill	la destreza de Mephala` -- optional; the 23 Threads
  records agree after the sweep, so a row only records the coinage.
- No prose-ok row: nothing in this run's disputes needs one.
- No spell-allow row: every word used is in the dictionary.

Owner calls:

1. "guar fetcher" (221546470299811993, one record). The corpus renders the bare
   Dunmer expletive "fetcher" as "entrometido" in some fifteen lines, and this
   run keeps "pastor de guars" for the compound, so the swear is a class sneer in
   Spanish and the link between the two English words is lost.
   Recommendation: leave it. "fetcher" is an expletive, not a term, the one-name
   rule covers names, "entrometido de guars" is not Spanish, and a Hlaalu noble
   calling the player a guar herder lands the contempt in one word. Rejected:
   forcing "entrometido" into the compound, which would either drop the guar or
   produce a phrase no Spanish speaker would say.

## Run 24 (mw-topic-226..255, generic topics): 15 disputed

Decided by the reviewer. Verifier taken in six, writer kept in six, a third
rendering in three. Writer and verifier were both Opus.

- 29800122882732621844 [tradiciones de Morrowind] "tres tipos de ejecuciones:
  públicas, privadas y las realizadas durante las Guerras entre Casas": writer
  kept. The three twins with the identical English (1389883520805611,
  19232186722628031469, 32230108502425828335) already read exactly this sentence
  in src/, so the twins rule decides it; the verifier's version, which repeats
  "ejecuciones" three times the way the English does, would have to sweep three
  records to buy an English repetition Spanish does not want.
- 14930197503042211957 [tradiciones de Morrowind] "El Templo da salud y
  educación a los devotos": writer kept, and on a rule rather than on taste --
  glossary.tsv:215 is `Worshipper -> Devoto`, so the verifier's "fieles" is a
  divergence, not a variant. "muy serio" agreeing with "un pueblo serio" and
  "el deber familiar" both read well and keep the protected topics "salud" and
  "deber".
- 1216320012276019002 [tradiciones de Morrowind] "La agresión verbal, el
  carterismo y el allanamiento son delitos menores": verifier. "robar bolsillos"
  is an infinitive clause wedged between two noun phrases and reads as a calque
  of "picking pockets"; the corpus already has the word family, with
  "carteristas" in 03_Class.json (los ladrones), 06_Skill.json (ocultación),
  1515_Gremio_de_Ladrones.json and 0824 itself. The run had also split against
  itself three ways -- 227.000 already wrote "el carterismo", 226.000 wrote "el
  robo de carteras" twice -- so a term had to be picked. Multi-record decision
  below; the two 226.000 items were aligned in the same edit.
- 656711346660523715 [tradiciones de Morrowind] "Allí viven Dagoth Ur, los
  vampiro de ceniza y su hueste inmunda.": a third rendering, which is the
  upstream noun phrase restored inside the writer's rewritten sentences. The
  topic id "vampiro de ceniza" is singular and the English is plural, but
  0824_tradiciones_de_Morrowind.json already answers that four times over by
  treating the creature name as invariable and pluralizing the determiner: "sus
  vampiro de ceniza" (twice), "los llamados vampiro de ceniza", "llamados
  vampiro de ceniza". The writer's "todo vampiro de ceniza" invents a fifth
  device for one record and reads oddly in a list of named inhabitants; the
  verifier's "los llamados" adds a "so-called" the English does not have. Owner
  call below on renaming the topic.
- 16744495609827900 [Tumba Redas] "¡Qué decepción, %PCName!": writer kept. The
  brief's punctuation rule is explicit -- every exclamative clause opens its own
  ¡ -- and "qué + sustantivo" is exclamative whatever the English period does.
  The twin 19536233231307613985 (Edwinna Elbert, Chimarvamidium) is the one that
  is wrong; sweep below, so the two twins end identical.
- 1585629843039518751 [unirte al Gremio de Magos] "¿Prestarás el Juramento del
  mago...?": a third rendering, and the record settles it by itself. Its own
  result script reads `Choice "Sí." 1 "¿Qué es el Juramento del mago?" 2`, and
  pass 6 does not touch a script literal from a `text` item, so the writer's
  all-lower-case "juramento del mago" would have made one record contradict its
  own button. DECISIONS 46 lowercases the office noun "mago", which the
  verifier's "Juramento del Mago" re-capitalizes without warrant. Candidate
  proper-nouns row below.
- 2017010289150601758 [unirse a las Grandes Casas] "suele pasar por prestarle
  antes un gran servicio": verifier. The English is "often involves", and "casi
  siempre" is a different quantity; "suele" was right upstream and the writer
  kept everything else worth keeping (the passive "may be adopted" made active,
  the oath-bonded hireling folded into "atado por un juramento de lealtad
  exclusiva"). Applied to all three records of the id -- 2946019955385822744 and
  2513826123100831876 are items of the same unit and carried the same sentence.
- 2809290792622916185 [unirte al Gremio de Ladrones] "Aquí en Ald'ruhn no hay
  Gremio de Ladrones, no ser. Pero quizá quieras ir a la Rata en el Puchero y
  verlo por tu cuenta.": a third rendering that takes one half from each. The
  brief names sentence-initial "Oh," as a filler to move or drop, and the speaker
  already keeps his "no ser", so the writer's deletion stands; but the writer's
  "ir a ver por tu cuenta a la Rata en el Puchero" leaves the "a" reading as a
  personal direct object, and the verifier's clause order removes the ambiguity
  while keeping the protected "Rata en el Puchero" verbatim.
- 292531804432634565 [unirte al Gremio de Luchadores] "Ponle empeño a tu
  trabajo": verifier. "Work hard" is about effort; "Haz bien tu trabajo" is "do
  your job well", a different instruction. Both keep the protected topic word
  "trabajo", which is why the plain "Trabaja duro" is not available here.
- 1487824477264811581 [vecinos imperiales] "Respetamos lo imperial, eso sí.":
  writer kept. The English sentence is itself broken ("we respect Imperial.",
  lower-case, truncated), and the concessive it sets up is spelled out two
  sentences later by "But Imperials lack of honor and refinement". "eso sí" is a
  discourse particle carrying that concession, not invented content, and it keeps
  a corrupted fragment from reading as our own typo.
- 15351327632079127551 [Viejo Aleta Azul] "un pez carnicero que vemos por aquí
  cada par de años": verifier. "a Slaughterfish we see around here" is first
  person plural and the rest of the line leans on that shared history ("Él y yo
  nos conocemos", "mis pescadores"); "que vemos por aquí" is as natural as "que
  aparece por aquí" and loses nothing, so there is no reason to drop the "we".
  The writer's repair of the upstream nonsense "Yo y él hacemos el camino de
  vuelta" for "Me and him go way back" stands.
- 82982004913638366 [Vvardenfell] "El distrito de Vvardenfell es uno de los seis
  distritos administrativos imperiales de Morrowind": writer kept. "District" is
  a generic geographic head with the name in a "de" complement, exactly like "el
  estado de Jalisco", and DECISIONS 46 keeps a capital only for a proper-nouns
  row, which this phrase does not have. GUIDELINES is explicit that a majority in
  src/ settles nothing, and the verifier's claim that the pass's other records
  keep the capital is not so: 1563613919209563316 and 1464514820141361376, both
  in mw-topic-248.000, already read "el distrito de Vvardenfell". The topic id
  "Distrito de Vvardenfell" keeps its capital as a label and still links, because
  topic matching is case-insensitive. Multi-record decision below.
- 8678165813087317041 [últimos acontecimientos] "Rara vez estallan los
  conflictos en guerra abierta. Más bien, las batallas se libran en silencio":
  verifier. The English has an explicit "Instead" and the writer dropped it for
  bare juxtaposition; and a fronted "Rara vez" inverts subject and verb in
  Spanish. Two small fidelity losses against nothing gained.
- 25729225963140232687 [últimos rumores] "Así lo ve Grey.": writer kept. The
  English says "Herd", which is the NPC's editor id; src/Espanol - Morrowind/
  19_Npc.json gives id "herd" the name "Grey", so "Grey" is what the player sees
  over the bandit and what makes the rumor usable. This is an English defect, not
  a name to be faithful to. Sweep for the twin below; multi-record note on the
  id-versus-name collision.
- 2979016893932230425 [últimos rumores] "La mejor armadura de todo Tamriel, lo
  es.": verifier. Chanil-Lee's closing inversion is deliberate flavor and "lo es"
  is both grammatical Spanish and an exact mirror of the English "it is"; the
  writer's "eso es" flattens the tail into an ordinary confirmation. The writer's
  colon for the upstream semicolon stands. Sweep for the twin below.

Sweeps recommended:

- "robar bolsillos" -> "el carterismo", 1 record outside the run's batches.
  DialogueInfo 931645952895514436, src/Espanol - Morrowind/31_Dialogue/
  1621_unirte_al_Culto_Imperial.json. Old: "tanto un robo flagrante como robar
  bolsillos encubiertamente". New: "tanto el robo flagrante como el carterismo
  encubierto". (The other three records that carried the phrase --
  31535186231337132410 and 11743269982325728353 in mw-topic-226.000,
  23332298272906524814 in mw-topic-227.000 -- are items of this run and are
  already aligned in the verified files.)
- "Qué decepción" gets its exclamation marks, 1 record outside the batch.
  DialogueInfo 19536233231307613985, src/Espanol - Morrowind/31_Dialogue/
  2093_Chimarvamidium.json. Old: "Qué decepción, %PCName." New: "¡Qué decepción,
  %PCName!" This is the twin of 16744495609827900; without it the pair splits.
- The Herd/Grey rumor, 1 record outside the batch. DialogueInfo
  2508482492892032087, src/Espanol - Tribunal/22_Dialogue/
  0761_ltimos_rumores.json. Old: "Esta es la manera en que Grey actúa. Tiene su
  escondite de bandido justo entre Ald Sotha y Bal Fell, dos de los agujeros más
  repugnantes de Vvardenfell, pero cerca en barco tanto de Ebonheart como de
  Vivec. Los espantosos vecinos controlan el tráfico, pero siempre y cuando deje
  tranquilos a los cultistas daedra, se sentirá suficientemente seguro." New:
  "Así lo ve Grey. Tiene su escondite de bandido justo entre Ald Sotha y Bal
  Fell, dos de los agujeros más asquerosos de Vvardenfell, pero a un paso en
  barco tanto de Ebonheart como de Vivec. Con unos vecinos tan espantosos casi no
  pasa nadie por ahí, y mientras no se meta con los cultistas daedra, se siente
  bastante seguro."
- The Lord's Mail rumor, 1 record outside the batch. DialogueInfo
  20427174392187411969, src/Espanol - Tribunal/22_Dialogue/
  0761_ltimos_rumores.json. Old: "Una oye murmullos en Ebonheart sobre la cota de
  malla del señor; que ha desaparecido. La mejor armadura de todo Tamriel, lo
  es." New: "Una oye murmullos en Ebonheart sobre la cota de malla del señor: que
  ha desaparecido. La mejor armadura de todo Tamriel, lo es."
- No sweep for the Morag Tong execution sentence: the three twins already read
  the decided wording.
- No sweep for "suele pasar por": all three records of the id are items of
  mw-topic-236.000.

Multi-record decisions (candidate DECISIONS material):

1. "pickpocketing" is `el carterismo`, "pickpocket" (the person) is
   `carterista`. Five records carried the calque "robar bolsillos"; four are in
   this run and one is swept above. `carterista` was already the corpus word in
   the Thief class description, the Sneak skill description and two Thieves Guild
   lines, so the noun of the act follows the agent noun. Glossary row:
   `Pickpocket	carterista` (variants "carteristas", "carterismo"). No spell-allow
   row needed; both words are dictionary Spanish.
2. An administrative district is `el distrito de X`, lower case. The head noun is
   generic and the name sits in the "de" complement, so DECISIONS 46 applies and
   no proper-nouns row is wanted. The corpus is 71 capitalized against 16 lower
   case, so this is a scripted sweep of "Distrito de Vvardenfell" -> "distrito de
   Vvardenfell" in prose, sentence-initial occurrences excepted; the topic id
   itself is a label and keeps its capital, and the link survives because topic
   matching is case-insensitive.
3. When an English dialogue line names an NPC by editor id and the Npc record
   gives that id a different `name`, the Spanish uses the name the player sees.
   "Herd"/"Grey" is the case here; the rule stops a rumor from naming someone
   who appears nowhere in the game.
4. A creature name that is also a singular topic id is treated as invariable and
   pluralized on the determiner ("los vampiro de ceniza"), not respelled and not
   padded with "los llamados". This is what 0824_tradiciones_de_Morrowind.json
   already does in four records; the run only had to stop inventing new devices.

Glossary / prose-ok / spell-allow rows:

- glossary: `Pickpocket	carterista` (variants "carteristas", "carterismo"), per
  multi-record decision 1.
- proper-nouns.tsv: no row for "Distrito de Vvardenfell" (decision 2 keeps the
  phrase lower case in prose) and no row for "Juramento del mago" -- the capital
  there is the rite's own name and "mago" stays lower case by DECISIONS 46; a row
  is only worth adding if the owner wants the phrase mechanically protected.
- No prose-ok row and no spell-allow row: every word used is dictionary Spanish.

Owner calls:

1. The topic id "vampiro de ceniza" is singular and the English is always plural
   ("the ash vampires", "his ash vampires"), so six records in
   0824_tradiciones_de_Morrowind.json write an invariable "los/sus vampiro de
   ceniza" that a Spanish reader will read as an agreement error.
   Recommendation: rename the topic to "vampiros de ceniza" with
   scripts/rename_topic.py, then let the six records say "los vampiros de
   ceniza", "sus vampiros de ceniza" -- the same move DECISIONS 64 made for
   "Vas". Rejected: leaving the singular id and keeping the invariable
   determiner-only plural, which is what this run does as a holding position and
   what the file has done since upstream; it links correctly but reads broken.
2. "The Mage's Oath" (1585629843039518751, one record plus its own Choice
   button). The English capitalizes it as a named rite, DECISIONS 46 lowercases
   "mago" as an office noun, and nothing in the tables covers a rite name.
   Recommendation: "el Juramento del mago", as decided above -- the rite keeps
   its capital, the office noun does not, and the record's script button already
   reads exactly that, so nothing inside the record contradicts anything else.
   Rejected: "el juramento del mago", which is the most consistent reading of
   DECISIONS 46 but makes the spoken line and the button the player clicks
   disagree, and would need a script_text edit in a later pass to be fixed.

## Run 26 (tr-quest-01..24, Tribunal quest dialogue): 19 disputed

Decided by the reviewer. Writer kept in eight, verifier taken in seven, a third
rendering in four. Writer and verifier were both Opus.

- 9010111481769017459 [reorganizar el Templo] "los tres buenos daedra": verifier,
  and on a rule rather than on taste. "buenos daedra" is a live topic id
  (2462_buenos_daedra.json), and only the verifier's order contains it, so only
  the verifier's order links. The corpus agrees: every pass-6 record says "los
  Buenos Daedra" / "los buenos daedra" (2462, 2652, 0970, 2988, 3483, 0824), and
  "los daedra buenos" survives in exactly one untouched Tribunal record, swept
  below. Lower case, because proper-nouns.tsv has no row for the pair and
  DECISIONS 30/46 lowercase "daedra" in prose. The writer's gender and number fix
  ("las tres daedras buenas" -> daedra invariable, masculine) stands either way.
- 866320564325337987 [últimos rumores] "Espero que no acabe con otro atronach de
  fuego en la biblioteca del gremio, como la última vez.": writer kept. The twin
  180192908213401659 is outside this run's batches and already reads exactly this
  sentence in src/, so the twins rule decides it; the verifier's "no aparezca"
  would buy a small gain in clarity by splitting a pair and dropping "like last
  time". The "acabar con" = destroy reading is closed by the subject (a bet
  cannot kill an atronach) and by "en la biblioteca del gremio".
- 1905829874436222353 and its in-batch twin 300634558165114885 [Hello]
  "¡FUERA! ¡Ahora!": writer kept. The English shouts the word "OUT", and the
  capital belongs on the Spanish word that means out; "¡Fuera!" is also the
  ordinary Spanish shout of expulsion, where "¡VETE! ¡Ahora!" says "leave" twice.
  Four records share this English and they now split three ways, so the two
  outside the batch are swept below and all four end identical (DECISIONS 74(1)
  is the precedent: one English bark reads one way).
- 30196606222514925 and its in-batch twin 9015228642467718703 [visto a mi marido]
  "¡Ese infiel chupascribs!": writer kept. Spanish forms this compound solid --
  chupasangre, chupatintas, chupamedias, chupacabras -- so the upstream's "chupa
  scribs" and the writer's own hyphenated "chupa-scribs" in tr-quest-16 are the
  odd forms; both tr-quest-16 records were aligned to the solid form in the same
  edit. spell-allow row added.
- 1620830192986913792 [armadura de adamantio] "Tú pones el mineral de adamantio y
  pagas por mi trabajo, y yo te hago una armadura de adamantio a medida. Ya
  tienes mi lista de requisitos y precios de las armaduras. ¿Qué pieza de
  armadura te interesaba?": a third rendering. The verifier is right that "of
  armor" should not be dropped -- the item was at an es/en ratio of 0.86, the low
  end the brief warns about, and "de armadura" costs nothing -- and right that
  the record has to read like its ebony counterpart 163711821365414554, which the
  writer wrote differently in every clause. "pagas por mi trabajo" is kept over
  the verifier's dative because it matches both counterparts, including the
  out-of-batch 2602421211997615125, and "pagar por algo" is ordinary Spanish.
  Multi-record decision below on "requisitos" against "materiales".
- 163711821365414554 [armadura de ébano] "Tú pones el mineral de ébano...": a
  third rendering, and the batch checker settles it. "ebony ore" is not "el
  ébano", but the verifier's "el ébano en bruto" fails the topic check: "ébano en
  bruto" is itself a topic id, the longer id swallows the occurrence, and the
  link to "ébano" is dropped (checker: "topic links dropped: ébano"). "el mineral
  de ébano" translates "ore", keeps the "ébano" link, and parallels the
  adamantium line's protected "mineral de adamantio". No forced apply needed.
- 19414157371925126727 [Greeting 1] "No te voy a vender más bestias entrenadas.":
  verifier, on a rule the dispute missed. "amaestrado" is the better word for a
  trained animal, but "entrenadas" is locked by a topic id the player reads:
  0639_scribs_y_ratas_entrenadas.json. A quest whose own topic says "entrenadas"
  cannot have its greetings say "amaestradas"; the journal (MS_BadPets 10 and
  150) and the seller's own pitch 274602822567571992 say it too.
- 54772246425414088 and its in-batch twin 1037716254844014641 [Greeting 1]
  "¡Dilborn de vuelta! ¡Dilborn de vuelta!": a third rendering. "Dilborn back!"
  is verbless barbarian speech, and both the writer's "volvió" and the verifier's
  "está de vuelta" tidy it into a finite verb. The brief protects deliberate
  broken speech, and the copula drop is already Thrud's device in Spanish in the
  neighbouring 25742643625771880 ("Thrud triste"). The writer's broken present
  "nunca más va a cloacas" is kept for the same reason.
- 228505262170518900 [últimos rumores] "¿Acabaste con la Pandilla del dardo
  negro?": verifier. "matar a una pandilla" is the English verb carried over word
  for word onto a collective patient; "acabar con" is the Spanish idiom for
  wiping out a group and means killing here. GUIDELINES lists one-word-per-word
  verbs as calques.
- 19814279753196710524 [Plaga Carmesí] "Espero que no tengas que usarlo a
  menudo.": verifier. GUIDELINES orders the two rules the dispute called a tie:
  "prefer the word every dialect knows; when none exists, the Mexican one". The
  Mexican tie-break applies when the varieties disagree, and they do not disagree
  about "a menudo" (146 corpus hits against 2 for "muy seguido").
- 1959828542182303448 [epidemia] "Pero eso no quiere decir que no me lo tome en
  serio.": verifier. The interpolated "sin embargo" sits exactly where the
  English "however" sits, which is brief rule 6 (English word order), and this is
  speech, not written prose. Nerile's measured register survives the "Pero".
- 196763507810317063 [conocías a mi marido] "Él ya no está": writer kept. Brief
  rule 5 licenses the pronoun when it disambiguates, and this is the case it
  names: the subject switches from "eso" in the previous sentence to the dead
  husband, and without "Él" the reader carries "eso" forward.
- 6405280792267125136 [Greeting 1] "Mientes, y seguramente también robas.":
  writer kept. The nominal epithet would gender the player for no gain;
  DECISIONS 74 already ruled that a line whose addressee's or speaker's sex is
  not fixed takes no gendered adjective, and the verbal paraphrase is idiomatic
  and just as cutting. Multi-record note below.
- 22994285112239929504 [Ilnori Faustus] "No es gran pérdida, dirás": verifier.
  "Ninguna gran pérdida" is a bare nominal ellipsis copied from the English
  fragment's shape; Spanish needs the verb ("No es ninguna gran pérdida" or "No
  es gran pérdida"). Same edit aligned "chupa-scribs" to "chupascribs" here and
  in 600439262278919734.
- 32902883713427491 [conocer a alguien nuevo] "Ojalá hayas acertado con él":
  writer kept. "acertar con alguien" is the idiom for picking the right person,
  which is exactly what a matchmaker's client hopes, and the verifier's "tener
  razón con él" is not a Spanish collocation ("tener razón sobre él" would be).
- 273599333127946504 [conocer a alguien nuevo] "tengo que salirme del trabajo un
  rato": a third rendering. "faltar al trabajo" is missing a shift, which is not
  what "leave work for a bit" says, so the writer's version is wrong; but
  "ausentarme del trabajo" is bureaucratic for a nervous bazaar clerk. "salirme
  del trabajo un rato" is plain, universal and exact, and keeps the protected
  topic "trabajo". The writer's forced "¿Tienes la seguridad de que quieres hacer
  esto?" (protecting the topic "seguridad") stands and was not in dispute.
- 2767252842602931016 [Greeting 1] "¡Ay, no! ¿Qué está pasando?": writer kept.
  "¡Ay, no!" is a Mexican dismay interjection, not a negation, and it is what a
  woman says when an assassin has just attacked someone in front of her; the
  verifier's bare "¡Ay!" reads as a cry of pain. The brief's rule-12 example is
  this very line and only settles the opening "¿".
- 1224445531737619852 [Diez-Lenguas Weerhat] "Ese gusano de lagarto": verifier.
  Spanish abuse takes the qualitative binominal -- "el tonto de Juan", "el pobre
  del niño" -- so "ese gusano de lagarto" is the insult construction, while the
  writer's bare juxtaposition "el gusano lagarto" reads as a species name (pez
  espada, hombre lobo). The writer's "Ahina" -> "Ahnia" typo fix and the
  third-person Khajiit voice stand.
- 207638360710022475 [asuntos] "para ayudar a mi... eh, a nuestra causa": a third
  rendering. The verifier's "asistirme en mi... eh, en nuestra causa" breaks the
  joke: the "me" contradicts the "nuestra" Dovor Oren corrects himself into. The
  writer's "asistir a mi causa" preserves the slip but invites the "attend"
  reading of "asistir a". "ayudar a una causa" says the same thing with neither
  defect; "asistir" is not a protected phrase here (ctx protects only
  "discutir", which survives).

Sweeps recommended:

- The "Good Daedra" order, 1 record outside the batch. DialogueInfo
  8083235452193029753, src/Espanol - Tribunal/22_Dialogue/
  0645_descontento_en_el_Templo.json. Old: "para volver a la antigua práctica de
  adorar a los ancestros -- y los daedra buenos en particular." New: "para volver
  a la antigua práctica de adorar a los ancestros -- y los buenos daedra en
  particular." (Word order only; the rest of the record is untouched upstream and
  belongs to a later run.)
- "Get OUT! Now!", 2 records outside the batch, both in src/Espanol - Tribunal/
  22_Dialogue/0876_Hello.json. DialogueInfo 18932149931286027315, old: "¡Vete de
  aquí! ¡Ahora!" New: "¡FUERA! ¡Ahora!" DialogueInfo 30707148891832716593, old:
  "¡VETE! ¡Ahora!" New: "¡FUERA! ¡Ahora!" Without both, the four records that
  share this English read three different ways.
- No sweep for "chupascribs": all four records that carry the insult
  (30196606222514925, 9015228642467718703, 22994285112239929504,
  600439262278919734) are items of this run and were aligned in the verified
  files.
- No sweep for the armor lines: the two "Here. I've had a list..." siblings
  (305104200249264462 adamantium, 2602421211997615125 ebony) are outside this
  run's batches and are still untouched upstream, so they belong to whichever run
  extracts them, not to this one.

Multi-record decisions (candidate DECISIONS material):

1. "the three Good Daedra" is "los tres buenos daedra", lower case and adjective
   first. The order is forced by the topic id "buenos daedra" -- only that order
   links -- and lower case follows DECISIONS 30/46, since proper-nouns.tsv has no
   row for the pair. One record swept.
2. "armor requirements and prices" is "requisitos y precios de las armaduras".
   The same English sentence was split across two units of this run: the ebony
   family (tr-quest-07, 16 records) wrote "requisitos y precios de las armaduras"
   and the adamantium family (tr-quest-05, 16 records) wrote "materiales y
   precios". "requisitos" is the brief's own repair for the false friend
   "requerimientos" and it links the topic id "Requisitos"; the adamantium family
   was aligned to it in the verified file. Still split in the same two families
   and left alone: "No puedo forjar una armadura sin el material necesario"
   against "No puedo hacer una armadura sin los materiales necesarios" for one
   English sentence -- worth a later pass.
3. A "scrib-sucking" insult is "chupascribs", one solid word, on the chupasangre
   / chupatintas pattern (GUIDELINES, "Coined names follow Spanish word
   formation"). Four records; spell-allow row `chupascribs`.
4. Where a topic id fixes a term, the term wins over the better dictionary word:
   the MS_BadPets quest keeps "entrenadas" for "trained" because the topic the
   player reads is "scribs y ratas entrenadas", even though "amaestradas" is the
   better Spanish for a trained animal. Same shape as DECISIONS 64 and 68(8),
   read the other way round.
5. An insult or epithet aimed at the player is not gendered when a
   gender-neutral rendering is free: "You are a liar, and most likely a thief as
   well" is "Mientes, y seguramente también robas", not "Eres un mentiroso...".
   This extends DECISIONS 74's ruling about lines whose speaker's sex is not
   fixed to lines whose addressee's sex is not fixed.
6. A topic id that is a prefix of a longer topic id can be dropped by the longer
   one: writing "ébano en bruto" loses the link to "ébano", because the checker
   (and the engine) takes the longest match. When both ids exist, the sentence
   has to choose, and the batch checker's FAIL is the signal.

Glossary / prose-ok / spell-allow rows:

- spell-allow: `chupascribs` (added in this commit).
- glossary: no new row. "Raw Ebony -> ébano en bruto" is unchanged; this run only
  decided that "ebony ore" is "mineral de ébano", which parallels the existing
  topic id "mineral de adamantio" and is not a glossary term.
- proper-nouns.tsv: no row for "Buenos Daedra" -- multi-record decision 1 keeps
  the phrase lower case in prose.

Owner calls:

1. The topic ids "ébano" and "ébano en bruto" both exist, and the longer one
   swallows the shorter, so no sentence can link both. This run wrote "el mineral
   de ébano" in the one disputed record to keep the "ébano" link.
   Recommendation: leave both ids and let each sentence say what its English
   says, accepting that a sentence naming the raw material links to "ébano en
   bruto" and one naming the metal links to "ébano". Rejected: renaming or
   retiring "ébano en bruto" through scripts/rename_topic.py to make the shorter
   id always win, which would cost the player a topic that exists in the English
   too.
2. "trained" in MS_BadPets (multi-record decision 4). Recommendation: keep
   "entrenadas" throughout, because the topic id "scribs y ratas entrenadas" is
   what the player clicks and the term has to match it. Rejected: "amaestradas"
   in the prose, which is the better Spanish for animals but would need
   scripts/rename_topic.py on the topic and a sweep of the journal and the
   seller's pitch to avoid splitting one English word two ways inside one quest.

## Run 27 (tr-quest-25..48, Tribunal quest dialogue): 15 disputed

Decided by the reviewer. Writer kept in five, verifier taken in eight, a third
rendering in two. Writer and verifier were both Opus.

- 438411389109127338 [unirte a la Guardia Real] "No es correcto hablar mal de los
  muertos.": verifier. Drusus Gratus speaks in full formal syntax ("Es un honor
  para mí servir al rey Helseth y a la reina Barenziah"), and "improper" is a
  register-marked word; "no está bien" flattens it. The verifier's order also
  postposes the infinitive subject, which is the ordinary Spanish shape, where
  the writer fronted it.
- 14295250272229523203 [Hello] "Sí, he visto mundo, te lo aseguro.": verifier.
  GUIDELINES orders the two rules: prefer the word every dialect knows. "correr
  mundo" is correct but literary; "ver mundo" is the plain phrase a blabbering
  guard would use, and the record's own script comment calls Ivulen Irano a
  "talkative, blabbering fool".
- 1876083332230213425 [La Lengua Común] "Las falsedades vagas de ese panfleto":
  a third rendering, decided by the quest family. The record has no English in
  aligned.tsv, but three siblings of the same quest do ("just vague falsehoods",
  19205145231938514262, 2272642230521385, 2502712855142395184) and this run
  wrote them "solo falsedades vagas". So "vague" is the adjective the writer of
  the pamphlet lines uses, which is what upstream's "ambiguas" was reaching for;
  the writer's "solapadas" (underhanded) is a sense shift with nothing behind
  it, and the verifier's "ambiguas" is not what the family says.
- 30813302251143312302 [Forven Berano] "lo bien que lo has servido": verifier,
  on DECISIONS 47 rather than on taste. The English "how well you have served
  him" shows a direct object, and the rule is to convert by default and keep
  "le" only where the English shows an indirect object. The corpus already leans
  the same way (5 "lo servido" to 3 "le servido").
- 147937304258615426 [materia oficial] "la señora Barenziah": writer kept,
  owner call below. DECISIONS 46 lists Lord and Lady among the English loans that
  keep their capital, so "Lady Barenziah" is licensed; but the corpus is split
  7 to 6 in favour of "señora Barenziah", the journal of the same quest chain
  says "la señora Almalexia" for "the Lady Almalexia", and the direction of
  DECISIONS 72 is that no English word survives where Spanish has one. A
  glossary ruling, not a line-level call.
- 2624911578221222447 [investigar la alteración] "¿Los autómatas dwemer peleaban
  contra estos... fabricados?": writer kept, and the term is settled below for
  the whole quest. "construcciones" reads as buildings and "constructo" is
  roleplaying jargon that means a theoretical construct in ordinary Spanish;
  "autómata" is transparent, exact for clockwork creatures, and free (the word
  appears nowhere in src/ and "automaton" nowhere in the English).
- 258185517676232069 [hablar con un dwemer] "¿No has hecho eso ya?": verifier.
  GUIDELINES Variety: "Do not rewrite the present perfect globally... Change a
  line only when it sounds off." The upstream reading is the verifier's, it does
  not sound off, and the preterite with a trailing "ya" buys nothing. The item
  is now a no-op in the batch.
- 22417115291194317728 [Daga de Symmachus] "10000 de oro": writer kept on the
  number, owner call below; brief rule 12 converts an English comma that reached
  the Spanish, and there is none here, while every other price in this family
  and in the Tribunal journals is bare digits. The same edit changed "Si quieres
  deshacerte de ella" to "Si quieres desprenderte de ella" under the ruling on
  the next item; twin swept below.
- 2805721993376511287 [Marca Dorada] "¿quieres desprenderte de ella?": verifier.
  "part with it" is "desprenderse de algo"; "deshacerse de algo" is to get rid of
  something one no longer wants, which contradicts Torasa Aram admiring the
  weapon. Eleven other items of the museum family already say "desprenderte"
  (686785033247018204, 1397718221718915710, 228030719869723819 and the rest),
  so this is one term in one family, not a variant. The writer's repair of the
  price (upstream 3000 against the English 30000) stands.
- 2849697491236419497 [Myn Dhrur] "Mal lugar, ese.": writer kept. "Nasty place,
  that." is a right dislocation off a bare nominal, and Spanish forms it the
  same way without an article ("Buen tipo, ese", which this run also wrote for
  Karrod in 160967262575420246). The verifier's "Un lugar desagradable, ese" is
  correct but longer and flatter than a gruff dwarven ghost's line.
- 116432384303092810 [averiguar más sobre los ataques] "autómatas de Sotha Sil":
  verifier, under the same term ruling as 2624911578221222447. The writer had
  split one English word two ways inside one quest, "autómatas dwemer" in
  tr-quest-35 against "constructos" here and in 26868235901425923363; the second
  record was aligned in the same edit and reads "autómatas de los dwemer",
  because "los dwemer" is a topic id and "autómatas dwemer" dropped its link.
- 810993852835025018 [Karrod] "disfrutando de un brandy cyrodílico": verifier,
  and the batch checker's FAIL is expected here (see the note below). The drink
  is "Brandy cyrodílico" in 29_Alchemy.json and "brandy cyrodílico" in some 50 other
  occurrences across src/, so "brandy de Cyrodiil" splits an item name; and the link the
  checker reports as lost never fired, because the topic "brandy" is answered by
  Ra'Tesh alone (0860_brandy.json) and Barenziah is not Ra'Tesh -- the speaker
  test of DECISIONS 67(4). The topic "brandy cyrodílico" is answered only by
  Trader and Publican classes, so it does not fire for her either: both links
  are dead in this record and only the name is real.
- 1973305802614219175 [Greeting 1] "Hay en ti profundidades, %PCName, que
  llegaré a sondear con el tiempo.": verifier. "honduras" is a fine word and the
  honduras/sondear metaphor is coherent, but lower case in mid-sentence it reads
  first as the country to a Mexican eye; "profundidades" collocates with
  "sondear" just as well and costs nothing.
- 940827295174779848 [Hello] "¿Crees que mataste a su líder? Yo no contaría con
  eso.": writer kept, and on brief rule 5 rather than in spite of it. The rule
  keeps the pronoun where the line contrasts subjects, and the English contrasts
  them in successive clauses: "You think you killed their leader? I wouldn't
  count on it."
- 138498982703915596 [goblins] "Me encantaría ponerles las manos encima a esos
  cuellos flacuchos.": a third rendering. "get my hands on" has to keep the
  protected topic word "Manos" in the plural, which rules out the fixed
  "echarle mano a"; the writer's "echarles las manos a" is not a Spanish form,
  and the verifier's "apretar con mis propias manos" invents the squeezing.
  "ponerle las manos encima a alguien" is the standard idiom, keeps the plural,
  and says what the English says. "cuellitos" was rejected for "cuellos
  flacuchos" only to avoid a new spell-allow row; "flacuchos" already carries
  the "scrawny little".

Sweeps recommended:

- The "construct" term, 1 record outside the batch. DialogueInfo
  222126649249644522, src/Espanol - Tribunal/22_Dialogue/0616_TR_Bamz.json
  (journal TR_Bamz index 50). Old: "He visto las construcciones dwemer y estas
  misteriosas nuevas criaturas fabricados batallando en las ruinas de
  Bamz-Amschend." New: "He visto los autómatas dwemer y estas misteriosas
  nuevas criaturas fabricados batallando en las ruinas de Bamz-Amschend."
  (Word only. The rest of the record is untouched upstream -- the second
  "constructs" of the English is still lost inside "de los invasores" -- and
  belongs to whichever run extracts it.)
- The Symmachus dagger twin, 1 record outside the batch. DialogueInfo
  1888354693224126282, src/Espanol - Tribunal/22_Dialogue/
  0718_Daga_de_Symmachus.json. Old: "¿La daga ceremonial del general Symmachus?
  ¿Cómo es que la tienes? ¡Qué gran tesoro local! Si quieres venderla, puedo
  ofrecerte 10000 monedas de oro." New: "¿La daga ceremonial del general
  Symmachus? ¿Cómo llegó a tus manos? ¡Todo un tesoro para esta tierra! Si
  quieres desprenderte de ella, puedo ofrecerte 10000 de oro." (Identical
  English to the batch item 22417115291194317728; without the sweep the pair
  splits.)
- No sweep for "brandy cyrodílico": every other record in src/ already says it.
- No sweep for "señora Barenziah": the split is left standing until the owner
  rules (below).

Multi-record decisions (candidate DECISIONS material):

1. "construct" (Dwemer constructs, the constructs of Sotha Sil) is "autómata".
   "construcción" reads as a building, "constructo" is roleplaying jargon whose
   ordinary Spanish sense is a theoretical construct, and "autómata" is exact for
   a clockwork creature and collides with nothing: neither "autómata" in src/ nor
   "automaton" in the English appears anywhere else. Three dialogue records in
   this run plus one journal record swept; glossary row candidate.
2. "to part with" an object is "desprenderse de", never "deshacerse de", in
   Torasa Aram's museum family and wherever the English weighs the object as
   valuable: "deshacerse de" says the owner wanted rid of it. Two records corrected here; the run's
   museum family now says "desprenderte" in thirteen items.
3. A topic id that no possible speaker of the line can answer is not worth
   bending a term for. Barenziah's Karrod line loses the "brandy" link either
   way, because Ra'Tesh alone answers that topic; so the drink takes the name
   the alchemy record gives it. This is the speaker test of DECISIONS 67(4)
   applied to a *dropped* link rather than an accidental one, and it is the
   first time it forces a batch-checker override on a name.
4. "vague falsehoods" in the Common Tongue quest is "falsedades vagas" in all
   four records that carry it, the one with no English in aligned.tsv included.

Owner calls:

1. "Lady Barenziah" against "la señora Barenziah". Recommendation: "la señora
   Barenziah", with a sweep of the six "Lady Barenziah" records, because the
   corpus already leans that way 7 to 6, the same quest chain writes "la señora
   Almalexia" for "the Lady Almalexia", and DECISIONS 72's direction is that an
   English word does not survive where Spanish has one. Rejected: "Lady
   Barenziah" throughout, which DECISIONS 46 does license (Lord, Lady and
   Armiger keep their capital as English loans) and which would need the other
   seven records swept instead. The writer's "la señora Barenziah" stands in the
   file either way. A glossary row settles it.
2. Prices of five digits and more: "10000" against "10.000". Recommendation:
   leave every price as bare digits, because that is what all of src/ does
   (journals included) and brief rule 12 only converts an English comma that
   reached the Spanish, which none of these have. Rejected: applying the
   thousands separator to prices, which would be correct typography but needs a
   scripted pass over the whole corpus to avoid splitting it, and RAE prefers a
   thin space rather than a period for five-digit figures anyway.
3. tr-quest-40.000 now needs a forced apply, like tr-quest-45.000. The
   "brandy cyrodílico" decision drops a link that never fired (multi-record
   decision 3). Recommendation: force it. Rejected: reverting the line to
   "brandy de Cyrodiil" to keep the dry run green, which buys a clean check by
   splitting an item name that some 50 other occurrences agree on.

## Run 28 (tr-topic-01..24, Tribunal generic topics): 24 disputed

Decided by the reviewer. Writer kept in ten, verifier taken in four, a third
rendering in ten. Writer and verifier were both Opus. Three of the disputes are
one line each of three families that this run split across many units; each
family was settled once at run level and the whole family aligned in the
verified files, which is where most of the "third" rulings come from.

- 1629530673227419863 [Almalexia] "Almalexia es uno de los dioses que los dunmer
  adoran en el Templo del Tribunal.": verifier. The two twins with identical
  English (175649058167116682, 2066941002246624310) already read exactly this in
  src/, so the twins rule decides it; the longer same-topic record
  7665268241406314697 the writer copied is a different English sentence and
  settles nothing. No sweep: the twins are already right.
- 1598018667249886184 and 29443528122252649 [Anillo de Phynaster, Anillo del
  brujo], plus 34841499984489845, 19141159862663719874, 30764295461654025021,
  6623300232556127658, 11188308281782522820, 730823675258822381,
  244882320109814575, 14102123132260618035, 28925121441937929265,
  2567158851654214840, 1968023780967625722 [Torasa Aram catches the thief]:
  a third rendering for the two disputed items, the writer's wording for the
  rest. One English line ("What? How is it that you have this? This was part of
  the museum's collection! GUARDS!") reaches twenty records, thirteen of them in
  this run's units, and the run had produced four wordings. All twenty now read
  "¿Qué? ¿Cómo es que tienes esto? ¡Eso formaba parte de la colección del museo!
  ¡GUARDIAS!" -- "¿Cómo es que tienes esto?" is the idiomatic Spanish question,
  not a calque of the English shape, so the writer's "¿Cómo llegó esto a tus
  manos?" buys nothing against thirteen twins; "formar parte de" is the
  collocation "colección" takes, over the upstream "era parte"; and "eso" is the
  right deixis for the object now in the addressee's hands. Seven records outside
  the run are swept below. The three near-twins whose English differs keep their
  own wording (3620136882189759 and 100932709869082253 are plural, "these ...
  They were"; 472811413275762790 is present tense and exclamative, "It's part
  of").
- 25506602952810386 [Arco de las Sombras] "¡Pertenece al museo!": writer kept.
  Spanish does capitalize the elliptical short form of a named institution, but
  no row in scratch/20260904-proper-nouns.tsv covers "Museo de los Artefactos",
  the corpus short form is lower case by a wide margin (del museo 30, al museo 20
  against al Museo 9), and every sibling line of this same family says "la
  colección del museo". Same shape as run 26's "buenos daedra": with no
  proper-noun row, DECISIONS 30/46 lowercase it. Whether the elliptical "el
  Museo" earns a capital corpus-wide is a separate question, listed below.
- 1546062261673527098 [armadura de adamantio] "Aquí tienes tu casco de adamantio
  a medida, hecho a mano por este servidor. Seguro que quedará a tu gusto, y
  vuelve si quieres hacer otro encargo.": a third rendering, and the whole
  delivery family with it. "un servidor" is the right idiom for "yours truly" but
  the Mexican form of that idiom is "este servidor"; the verifier's "por estas
  manos" collides with "hecho a mano" two words earlier. The verifier is right
  that the present tense is wrong for an object just handed over, and right that
  the fourteen delivery lines have to read alike: tr-topic-07 (adamantium and
  glass) and tr-topic-08 (ebony) had written two different second halves for one
  English sentence, exactly the split run 26 found in Bols Indalen's other
  family. The ebony half's "quedará a tu gusto" is the better reading of
  "satisfactory" and takes no gendered adjective for the player, and "vuelve si
  quieres hacer otro encargo" says what "come back if there's anything else
  you'd like made" says while keeping the "encargo" occurrence the derived
  protect list asks for, so no unit needs a forced apply for it.
- 854213701994613312 [armadura de adamantio] "Tu hombrera izquierda de adamantio
  a medida todavía no está lista. Ten paciencia.": a third rendering. The
  verifier is right that the writer's "tu encargo:" apposition exists only to
  save a link, and the link is dead: the topic "Encargo"
  (src/Espanol - Morrowind/31_Dialogue/3422_Encargo.json) is answered by sharn
  gra-muzgob alone, and Bols Indalen is not sharn gra-muzgob -- the speaker test
  of DECISIONS 67(4) and 76(5). The thirteen "isn't ready yet" lines of the two
  units were also split ("Todavía no está listo tu X" against "Tu X todavía no
  está listo") and all now read subject first, which is the ordinary Spanish
  order for a definite subject the player just asked about. tr-topic-07 needs a
  forced apply for this one record.
- 2095015613265423454, 28050149841869913253, 2007213018926919992 and
  19584123791749612604 [artesanos, and three more topics] "Sí, sí, claro. Ya te
  oí la p-p-primera vez.": writer for the first three, a third rendering for the
  fourth. Denegor's bark ("Oh yeah, sure. Heard ya the f-f-first time.") is
  twenty-four records, fifteen of them in this run's units, and the run had
  produced five wordings. The filler rule wins over the twins rule here because
  the twins are all still the untouched upstream and the twins rule is about
  matching a twin that *reads well*: a sentence-initial "Oh," tracking the
  English "Oh" is exactly what brief rule 8 deletes, and "Sí, sí, claro" is the
  Spanish dismissive doubling. "Ya te oí" carries the "Heard ya ... the first
  time" exasperation the way a Mexican says it, and the stutter stays on the
  same word. tr-topic-23's "Ya te oí a la p-p-primera" is the same reading with
  a shorter tail and was aligned. Ten records outside the run are swept below.
- 19100281371165725951 and 17079155955039806 [Bastón de Hasedoki, Bastón de
  Magnus] "Sí, gracias por permitirnos agregarlo a nuestra colección.": a third
  rendering, and the family with it. "permitirnos" is right for Torasa Aram's
  measured register and "agregar" is the Mexican verb, so the writer's direction
  is right and the twenty upstream twins are not authority; but the run had
  written the same English three ways ("permitirnos agregarlo", "permitirnos
  sumarlo/sumarla", "dejarnos agregarlo"), and "sumar a una colección" is
  thinner than "agregar". Sixteen records in the run now read "permitirnos
  agregar" with the clitic agreeing with the artifact's own Spanish name
  (agregarla for the Cota de malla de ébano, the Coraza de la piel del salvador,
  la Cota de malla del señor, Chrysamere and la Espada de hielo del monarca).
  Seven records outside the run are swept below.
- 4582155261811215742 [Bedal Alen] "¿Qué?": writer kept, a no-op. "Wha?" elides a
  consonant English can spell and Spanish cannot without writing a different
  word; "¿Eh?" is a different interjection, not a mumbled "¿Qué?". Twenty-five
  records carry the line and all read "¿Qué?"; respelling them would need a
  spell-nofix row for no gain.
- 2041828613109525817 and its twin 1350110003178052996 [Bendiciones de Almalexia]
  "¿Ni siquiera tienes cinco monedas de oro a tu nombre? Pobre de ti. Entonces
  recibe mi bendición, criatura, y que tu fortuna mejore.": a third rendering.
  The verifier is right that "Pobre de ti" is the plainer form and right that the
  writer's neutrality argument collapses on "hijo mío" in the same sentence --
  but the answer is to fix the vocative, not to keep it. DECISIONS 74 and 75(6)
  say a line whose addressee's sex is not fixed takes no gendered word when a
  neutral one is free, and "criatura" is free, is what a priestess says, and
  keeps both of the English's tender addresses. "a tu nombre" is restored: "to
  your name" is "a tu nombre" in Spanish too and the writer had dropped it.
- 9517257952310121711 [Botas del apóstol] "las \"alas de penumbra\" ... La
  penumbra alada es una criatura daédrica": writer kept, and the verifier's
  diagnosis is right. The gloss has to quote the prophecy in the words the topic
  id uses ("penumbra alada", src/Espanol - Morrowind/31_Dialogue/
  2215_penumbra_alada.json), and the already-applied Morrowind twin does. What is
  wrong is the prophecy itself, which still says "bajo las alas del crepúsculo";
  that record is swept below.
- 730823675258822381 [Chrysamere] and 244882320109814575: writer kept, as the
  museum-GUARDS ruling above.
- 47522309084448926 [Chrysamere] "Vaya, vaya. La espada del paladín. Un hallazgo
  magnífico, sin duda. ¿Quieres desprenderte de ella? Puedo ofrecerte 30000 de
  oro.": a third rendering. DECISIONS 76(2) already settled that "to part with"
  in this museum family is "desprenderse de", so the writer's verb stands and the
  twin 9450231651037932278, applied in run 27 with "¿Deseas venderla?", is the
  one that has to move (swept below). The price form follows the twin's bare
  "30000 de oro" (DECISIONS 76(4)); the trailing "por ella" is dropped because
  "desprenderte de ella ... por ella" repeats the pronoun for nothing and the
  English's "for it" is recoverable. The writer's repair of the upstream 3000 to
  30000 stands.
- 173351213153963339 [Cota de Malla de Ébano] "Como desees.": verifier. Both are
  neutral Spanish, so the twins rule decides: the two records with identical
  English (Rabinna, Constans Atrius) both read "Como desees.", and the formula
  also fits a courteous curator better than the flatter "Como quieras". No sweep.
- 478610814206447492 and its twin 2867330323207527168 [Espada de Hielo del
  Monarca] "Yo no creo en los rumores de que la espada elija a quien la empuña, y
  me parece que aquí, en nuestra vitrina, estará bien segura. Gracias, %PCName.":
  a third rendering, and the mood the dispute was about is the least of it.
  "elija" is kept: the subjunctive under a negated verb of belief is standard and
  carries Torasa Aram's scepticism, and the twin already had it. But the writer
  had also rewritten "la espada" into "el sable" to match the twin, and a sable
  is a curved cavalry sword, not a claymore: the item is the glossary's "Espada
  de hielo del monarca" (DECISIONS 76(7)), and the "sable" link the twin's
  protect list carries is dead anyway, because the only record answering that
  topic belongs to garothmuk gro-muzgub (src/Espanol - Morrowind/31_Dialogue/
  3606_sable.json). Agreement follows to "estará bien segura". tr-topic-19 needs
  a forced apply for the twin.
- 9667147082712717734 [Favor] "Con una espada corta de ébano me conformo. ¿Tienes
  una por ahí que me puedas dar?": verifier, and its two siblings 184559762346714804
  and 1821522740927813172 with it. The verifier framed this as a rule collision
  it could not resolve; the speaker test resolves it. Gaenor is a Mournhold
  beggar and cannot answer "sable" either, so the protected phrase is a dead
  link, and with the link gone there is nothing left to weigh against the item's
  own name, "Espada corta de ébano" in 14_Weapon.json. tr-topic-20 needs a forced
  apply for the three.
- 28050149841869913253, 2007213018926919992, 19584123791749612604: see the
  denegor bark above.
- 260426929143839406 [Fons Beren] "Ese soy yo.": verifier. "El mismo" is the
  fixed formula and reads noticeably peninsular; "Ese soy yo" is the plain
  Mexican answer to one's own name, and it sets up the next line's boast ("The
  one and only!" / "¡El único!") instead of pre-empting it.
- 1329533641873422492 [forjar la espada] "... Pero ahora el Mecánico se ha vuelto
  inestable.": writer kept, with a 2-record sweep. "el Constructor" cannot serve
  for "the Tinkerer" because the Temple shrine poem needs it for the Builder
  ("El Templo seguro por la gracia del Constructor", four MessageBox literals in
  08_Script.json). "el Mecánico" is exact for a god of clockwork, and it does not
  collide with "Rey Mecánico": that is Sotha Sil's own 36-Lessons epithet
  (scratch/20260904-proper-nouns.tsv line 940), so the short form and the full
  one name the same god. The writer's other two calls stand and were not in
  dispute ("the Magician" is "el Mago", "herramientas de Kagrenac" is the corpus
  term).

Workflow corrections with cross-record consequences:

- 1888354693224126282 [Daga de Symmachus] was written "10.000" and "Si estás
  dispuesto a desprenderte de ella", regressing two rulings at once: prices are
  bare digits (DECISIONS 76(4)) and a line whose addressee's sex is not fixed
  takes no gendered adjective (DECISIONS 74). Its twin 22417115291194317728 was
  applied in run 27 and is already in src/; the record now reads exactly what the
  twin reads: "¿La daga ceremonial del general Symmachus? ¿Cómo llegó a tus
  manos? ¡Todo un tesoro para esta tierra! Si quieres desprenderte de ella,
  puedo ofrecerte 10000 de oro."
- The museum thank-you rewording is kept, in the "permitirnos agregarlo" form
  (see 19100281371165725951 above). Seven src/ twins still say "dejar que lo
  agreguemos" and are swept below.
- 17718692774919325 [armadura de adamantio] reads "brazal derecho" although its
  English says "Left Bracer": the filter is adamantiumRightBracer == 1, so the
  English is the record with the bug and the Spanish follows the filter. Same
  shape as 854213701994613312, whose filter is adamantiumLeftPauldron. Both
  stand as the writer wrote them.

Sweeps recommended:

1. The museum-GUARDS line, 7 records outside the run, all in
   src/Espanol - Tribunal/22_Dialogue/. Old (spacing varies): "¿Qué?  ¿Cómo es
   que tienes esto?  ¡Esto era parte de la colección del museo!  ¡GUARDIAS!"
   New: "¿Qué? ¿Cómo es que tienes esto? ¡Eso formaba parte de la colección del
   museo! ¡GUARDIAS!" DialogueInfo 13813191112050213029
   (0637_Lanza_de_la_Piedad_Amarga.json), 23711238492898712307
   (0723_Maza_de_Molag_Bal.json), 1198798293234727404
   (0725_Protecci_n_de_Eleidon.json), 2757548503075611873
   (0742_Juicio_de_Veloth.json), 14278153283070221063 (0763_Rompecr_neos.json),
   10759292952041024403 (0787_Rompehechizos.json), 2162820130855810994
   (0798_Marca_Dorada.json).
2. Denegor's bark, 10 records outside the run, all in
   src/Espanol - Tribunal/22_Dialogue/. Old: "Oh, sí, claro. Te oí la
   p-p-primera vez." New: "Sí, sí, claro. Ya te oí la p-p-primera vez."
   DialogueInfo 16440122661785522715 (0664_muerte_del_rey_Llethan.json),
   864323029117094930 (0671_Hloggar_el_Sangriento.json), 839824082904619962
   (0740_Hermandad_Oscura.json), 31585513874484596 (0757_peque_o_consejo.json),
   985139613166923472 (0758_peque_o_secreto.json), 172677592208865434
   (0761__ltimos_rumores.json), 1242915931485020324 (0801_Talen_Vandas.json),
   172346824200022327 (0815_Trels_Varis.json), 2408513183138574886
   (0825_Nerevarine.json), 25732251861713321213 (0836_Servicios.json; no row in
   tmp/aligned.tsv, matched by its Spanish, same speaker and same bark).
3. The museum thank-you, 7 records outside the run, all in
   src/Espanol - Tribunal/22_Dialogue/. Old: "Sí, gracias por dejar que
   lo/la agreguemos a nuestra colección." New: "Sí, gracias por permitirnos
   agregarlo/la a nuestra colección.", the clitic agreeing with the artifact's
   Spanish name. DialogueInfo 2530430639123873526
   (0637_Lanza_de_la_Piedad_Amarga.json, agregarla), 2674215475105315007
   (0725_Protecci_n_de_Eleidon.json, agregarla), 65654712937522774
   (0747_T_nica_del_Liche.json, agregarla), 2492728387733712981
   (0675_Maza_de_la_Difamaci_n.json, agregarla), 230221293125730591
   (0723_Maza_de_Molag_Bal.json, agregarla), 11582231001813332355
   (0763_Rompecr_neos.json, agregarlo), 27210299513451163
   (0742_Juicio_de_Veloth.json, agregarlo). Six of the seven carry an upstream
   gender slip ("lo" for a feminine artifact) that the sweep repairs.
4. The Chrysamere twin, 1 record outside the run. DialogueInfo
   9450231651037932278, src/Espanol - Tribunal/22_Dialogue/0818_Chrysamere.json.
   Old: "Vaya, vaya. La espada del paladín. Un hallazgo magnífico, sin duda.
   ¿Deseas venderla? Puedo ofrecerte 30000 de oro por ella." New: "Vaya, vaya. La
   espada del paladín. Un hallazgo magnífico, sin duda. ¿Quieres desprenderte de
   ella? Puedo ofrecerte 30000 de oro." (DECISIONS 76(2); without it the pair
   splits.)
5. "the Tinkerer", 2 records outside the run, both in
   src/Espanol - Tribunal/22_Dialogue/0837_Sotha_Sil.json. DialogueInfo
   672016509845110433, old: "Me has contado tu historia. El Constructor ya no
   existe." New: "... El Mecánico ya no existe." DialogueInfo 720826542329712224,
   old: "Uno del Tribunal. Nadie ha visto al Constructor en siglos, por lo que
   tengo entendido. ..." New: "... Nadie ha visto al Mecánico en siglos, ..."
   (Word only; the rest of both records is untouched upstream and belongs to
   whichever run extracts them.)
6. The twilight-wings prophecy, 1 record outside the run. DialogueInfo
   1146100011578214580, src/Espanol - Morrowind/31_Dialogue/2863_Greeting_5.json.
   Old: "... bajo las alas del crepúsculo, el polvo duerme en los zapatos que
   calzó Talos." New: "... bajo las alas de penumbra, el polvo duerme en los
   zapatos que calzó Talos." (Quoted phrase only. Without it the sage's gloss
   quotes a phrase the oracle never said.) Deferred, not swept: the Bloodmoon
   copy of the sage's gloss (src/Espanol - Bloodmoon/24_Dialogue/
   0708_Botas_del_ap_stol.json) is still untouched upstream and says both "alas
   del crepúsculo" and "crepúsculos alados"; it belongs to whichever run extracts
   it.
7. No sweep for "Como desees.", for the Almalexia worship line or for the topic
   "Encargo": the twins in the first two are already right, and the third is a
   dead link nobody links to.

Forced applies needed:

- tr-topic-07.000: 1 record (854213701994613312), the dead "Encargo" link on a
  line whose twelve siblings never had it.
- tr-topic-19.000: 1 record (2867330323207527168), the dead "sable" link on the
  Ice Blade of the Monarch.
- tr-topic-20.000: 3 records (9667147082712717734, 184559762346714804,
  1821522740927813172), the dead "sable" link on the ebony shortsword.

Every other unit of the run dry-runs clean.

Multi-record decisions (candidate DECISIONS material):

1. Torasa Aram catches the thief: one English line, twenty records, one Spanish.
   "¿Qué? ¿Cómo es que tienes esto? ¡Eso formaba parte de la colección del museo!
   ¡GUARDIAS!" "¿Cómo es que tienes esto?" is Spanish, not a calque of the
   English shape; "formar parte de" is the collocation a collection takes; "eso"
   points at the object in the addressee's hands. Thirteen records in the run,
   seven swept.
2. The museum donation thanks is "Sí, gracias por permitirnos agregarlo a nuestra
   colección.", with the clitic agreeing with the artifact's Spanish name. Sixteen
   records in the run, seven swept, six of the seven carrying an upstream gender
   slip.
3. Denegor's bark is "Sí, sí, claro. Ya te oí la p-p-primera vez." in all
   twenty-four records: brief rule 8 deletes the sentence-initial "Oh," even when
   the twins outside the batch still carry it, because the twins rule is about
   matching a twin that reads well and this one is untouched upstream. Fifteen in
   the run, ten swept. This is the first time in the pass that the filler rule was
   ruled to beat the twins rule outright; it beat it because the twins had not
   been through the pass.
4. Bols Indalen's made-to-order armor: one delivery sentence and one
   "isn't ready yet" sentence for all twenty-seven records of the adamantium,
   glass and ebony families. "hand-crafted by yours truly" is "hecho a mano por
   este servidor" (the Mexican form of the idiom); "I'm sure you'll find it
   satisfactory" is "Seguro que quedará a tu gusto", the item as subject, so no
   adjective genders the player; "come back if there's anything else you'd like
   made" is "y vuelve si quieres hacer otro encargo", which keeps the "encargo"
   occurrence the protect list wants; "Your Custom X isn't ready yet" is "Tu X
   todavía no está listo/lista", subject first. Same shape as DECISIONS 75(4).
5. "to part with" stays "desprenderse de" against a run-27 record that says
   "venderla" (DECISIONS 76(2), one sweep), and the museum prices stay bare digits
   (DECISIONS 76(4), one regression repaired).
6. "the Tinkerer" is "el Mecánico": "el Constructor" is needed for the Builder of
   the Temple shrine poem, and "Rey Mecánico" is Sotha Sil's own epithet, so the
   short form names the same god. Three records (one in the run, two swept);
   glossary row and a proper-nouns row for "el Mecánico".
7. The speaker test (DECISIONS 67(4), 76(5)) settled three separate disputes in
   this run and is now the routine tool for them: "Encargo" is answered only by
   sharn gra-muzgob and "sable" only by garothmuk gro-muzgub, both Vvardenfell
   NPCs, so neither link can fire for Bols Indalen, Torasa Aram or Gaenor, and
   both words lose to the item's own name and to the sentence that reads better.
   Five records forced.
8. A vocative that genders the player is replaced when a neutral one is free:
   "my child" from a priestess is "criatura", not "hijo mío". Extends DECISIONS
   74 and 75(6) from adjectives and epithets to vocatives. Two records.

Glossary / prose-ok / spell-allow rows:

- glossary: "Tinkerer -> el Mecánico" (decision 6). No row for "museum": the
  short form stays the common noun.
- proper-nouns.tsv: "Mecánico" as the epithet, alongside the existing "Rey
  Mecánico". No row for "Museo de los Artefactos" beyond what is already there.
- spell-allow: no new rows. Nothing this run introduced is outside the ordinary
  lexicon ("criatura", "empuña", "conformo", "servidor", "agregarla").

Owner calls:

1. "el Mecánico" for "the Tinkerer" (multi-record decision 6). Recommendation:
   take it, with the 2-record sweep and a glossary row. Rejected: reverting to
   "el Constructor", which is correct Spanish but is already the Builder's word
   in four shrine MessageBox literals and would put one Spanish name on two
   English ones.
2. The elliptical "el Museo" for the Museum of Artifacts. Recommendation: leave
   it lower case for now, as this run wrote it, because no proper-noun row covers
   it and the corpus short form is lower case roughly 5 to 1. Rejected:
   capitalizing the short form wherever it stands for the institution, which is
   the better orthography but needs a scripted pass over some sixty occurrences
   and a proper-nouns row, and would sit oddly beside "la colección del museo",
   where the English is lower case too.

## Run 29 (tr-topic-25..48, Tribunal generic topics): 23 disputed

Decided by the reviewer. Writer kept in three, verifier taken in seventeen, a
third rendering in three. Writer and verifier were both Opus. Five of the
disputes are the same question -- a topic id that only entered the Spanish
through an upstream mistranslation, or a topic whose Dialogue record is
DELETED -- and they are settled once, below, by the speaker test of
DECISIONS 67(4), 76(5) and 77(6) extended one step.

- 8796260511779828169 [Hermandad Oscura] "Su brazo llega lejos y sus métodos son
  de lo más depurados.": verifier. Both readings fix the upstream's wrong
  "sutiles", but "método depurado" is the collocation Spanish gives a method
  ("técnica depurada"), where "afinar" belongs to instruments; Barenziah's
  register carries the intensifier without strain.
- 15323271032745521561 [Helseth] "busca transformar ... muchos dunmer prefieren
  el viejo sistema": verifier, twice on fidelity. "is trying to transform" is an
  attempt, which "busca" keeps and "quiere" turns into a wish; and "many Dunmer
  prefer" is a plain present, where the writer's "siguen prefiriendo" adds a
  durative and a "still" the English does not say (brief, Fidelity).
- 2008260602080810844 and its twin 407016172065431206 [juego de conchas] "Uy,
  qué lástima, %PCRace. No es esa. Lo siento, más suerte para la próxima.
  Avísame si quieres echar otra partida al juego de conchas.": a third rendering.
  The protected "eres el Elegido" is in the Spanish only because upstream read
  "That's not the one" (the shell the player picked) as "Tú no eres el elegido",
  and the speaker test kills the link anyway: the topic is answered by almalexia
  alone (src/Espanol - Tribunal/22_Dialogue/0751_eres_el_Elegido.json), and Galms
  Seles is a street hustler. With the link gone there is nothing to pay for the
  writer's invented "el elegido de la suerte", which the brief forbids outright
  ("Do not invent content"). The tail follows the "saber" ruling below.
- 10270813736784515 [Hloggar el Sangriento] "Como tantos patanes nórdicos":
  verifier. "nords" is an anglicism, GUIDELINES lowercase and Spanish-ize race
  demonyms, and the batch itself says "nórdico" in 16707243391960429068. The
  protected topic "Nords" is marked DELETED in
  src/Espanol - Morrowind/31_Dialogue/3585_Nords.json, so there is no link to
  lose: a deleted topic is the limit case of the speaker test, since no speaker
  at all answers it.
- 32218323421982720748 [juego de conchas] "... Si quieres probar suerte en otro
  juego de conchas, avísame.": verifier, and the whole shell-game family with it.
  The topic "saber" is DELETED too
  (src/Espanol - Morrowind/31_Dialogue/3565_saber.json), so brief rule 9
  ("hazme/déjame saber" -> "avísame") applies with nothing on the other side. Six
  records of Galms Seles now read one way: the three "you got lucky" twins
  (32218323421982720748, 14892142301498921342, 8086198031651720636), the two "too
  bad" twins above, and 4032322352203425689, whose tail becomes "solo tienes que
  avisarme".
- 282024324343912643 [Marena Gilnith] "¿A las mujeres les gusta este tipo de
  cosas?": verifier. Same shape as the shell game: the protected "trabajos" is in
  the Spanish only because upstream turned "And... this works, you say?" into
  "¿de qué trabajos, hablas?". Here the speaker test does not kill the link (the
  topic has a generic unfiltered info, so Fons Beren does answer it), but the
  link is still spurious -- it points a Mournhold matchmaking line at the
  Vvardenfell Thieves Guild job board -- and keeping it costs invented content
  ("que uno se tome esos trabajos"). A protected phrase born of a mistranslation
  does not outrank the English.
- 14267272072359516930 [Maza de la Difamación] "¿Qué? ¿Cómo es que tienes esto?
  ¡Eso forma parte de la colección del museo! ¡GUARDIAS!": writer, a no-op
  against DECISIONS 77(1). That entry fixed "tienes esto" for the first deictic
  and "Eso" for the second, and this is the present-tense sibling 77 set aside,
  so it takes the same shape with "forma".
- 20977231672435519695 [mensaje] "Su escondite está en Viejo Mournhold,
  Alcantarillado del Templo Oeste.": writer. Variner is giving directions, and the
  English gives the cell name as the player will read it on the banner ("Old
  Mournhold, Temple Sewers West"); the comma is the English's own, not a
  mispunctuated colon. The journal's naturalized "al oeste de las alcantarillas
  del Templo" is prose about the place, which is a different job.
- 1942810023178430634 [Mournhold] "Almalexia, uno de los tres dioses vivientes de
  Morrowind": verifier. Run 28 settled the parallel line 1629530673227419863 as
  "Almalexia es uno de los dioses que los dunmer adoran"; one Almalexia, one
  agreement. The partitive takes the gender of the group noun here because the
  group noun is what the sentence is counting.
- 87468655999529636 and its twin 28972463572782604 [muerte del rey Llethan] "No
  sé si dirían lo mismo en la Mansión Llethan.": verifier. "I'm not sure that's
  what they'd say" is a hedge in the conditional and the whole point of the line
  is that the speaker will not say it out loud; "Dudo que digan" makes the
  accusation the English refuses to make. Both records are in the run and were
  aligned.
- 9448276451597316088 [mujeres] "Creo que ya demostré que tenía razón.":
  verifier. "I think I've proved I'm right" has a first-person agent claiming the
  credit, and Sunel Hlas has just been told to rethink his opinions; the writer's
  impersonal "quedó demostrado" deletes the agent, which is the brief's rule 3
  read backwards.
- 1745721982054324559 [nos estamos preparando] "una multitud de daedra andará
  libre por este mundo": verifier. No English exists for this record in
  aligned.tsv or tmp/en, so fidelity is owed to the Spanish that is there, and
  "hordas" adds a violence the source may not have. The writer's other change,
  invariable masculine "los daedra", is verified in the corpus and stands.
- 28565200813134318309 [pequeño secreto] "la Pandilla del dardo negro": writer.
  Same shape as run 24's "distrito de Vvardenfell": no row in
  scratch/20260904-proper-nouns.tsv covers the gang, the corpus writes it lower
  case in 31 of 32 occurrences, the dart it is named after is the common noun
  "dardo negro" in 09_Weapon.json, and the topic label keeps its capitals because
  linking is case-insensitive. DECISIONS 30/46 lowercase it until a proper-noun
  row says otherwise.
- 27939291683171218575 [poción de curar enfermedad] "... Solo avísame cuando la
  hayas entregado.": a third rendering. The verifier is right that "quiero saber
  cuando" is left without an object, but the repair is not a clitic: "saber" is a
  DELETED topic, so brief rule 9 applies and "Just let me know when you've
  delivered it" is "Solo avísame cuando la hayas entregado". The protected "tarea"
  survives. The twin 28679164531935031508 is already in src with the old wording
  and is swept below.
- 2143116411106828903 [reina madre] "Una mujer admirable, nuestra madre.":
  verifier, and the English settles it. aligned.tsv has no row, but
  tmp/en/Tribunal.json INFO 1341234317010034 (topic "Queen Mother", King Hlaalu
  Helseth) reads "An amazing woman, our mother." -- Helseth's majestic plural,
  the same one that closes the line with "a valuable asset to us".
- 14278153283070221063 and 10759292952041024403 [Rompecráneos, Rompehechizos]
  "¿Qué? ¿Cómo es que tienes esto? ¡Eso formaba parte de la colección del museo!
  ¡GUARDIAS!": verifier, both. DECISIONS 77(1) fixed this line for all twenty
  records with "tienes esto"; a marginal deictic improvement in two of them would
  split a family that was settled one run ago.
- 220725735686512751 [transporte a Mournhold] "Eso es de lo más irregular. ...
  Les preocupa un poco la plaga. ¿Qué motivo tienes para ir a la ciudad?":
  verifier. The sibling 3257112214972510846 is the same English plus one sentence,
  is already in src from an earlier run, and reads exactly this; one speaker, one
  scene, one wording.
- 17132252272294027848 [vuelves por otra ronda] "Ah... eso sí que sssssienta
  bien..... *hipo*": a third rendering, and it costs nothing. The dispute was
  whether Holmar's drawl or the sense of "that hits the ssssspot" survives;
  "sentar bien" is the Spanish idiom for it and puts the drawn-out s on the same
  consonant the English draws out, so both survive. One spell-allow row.
- 44150071766112894 [Trels Varis] "Ese soy yo.": verifier. Run 28 already ruled
  this exact English for 260426929143839406 (Fons Beren): "Ese soy yo." is the
  plain Mexican answer when someone has just said your name. Two of the eight
  twins already read it, and the family is swept below.
- 3845237052044931338 [plaga] "uno que otro santuario": verifier. The varieties
  disagree and GUIDELINES make Mexican usage the tie-breaker; "algún que otro" is
  peninsular, and its 12 corpus occurrences are all inherited text, which
  GUIDELINES say settle nothing.
- 1678179142409630915 [últimos rumores] "Estos forasteros llegan aquí": verifier,
  and it improves the linking rather than damaging it. The English (candidate
  362626263324774509) says "These outlanders come in here", so DECISIONS 65 gives
  "forasteros"; the protected "extranjeros" is the topic for English "foreigners"
  and is a link the upstream created by using the wrong term. "forasteros"
  contains the live topic id "forastero"
  (src/Espanol - Morrowind/31_Dialogue/3021_forastero.json), so the line trades a
  wrong link for the right one.
- 40712078102226411 [últimos rumores] "Suena como si alguien estuviera moviendo
  muebles.": verifier. The twin 2066032727891817393 has already been through the
  pass and reads this; "suena como si" is ordinary Spanish, not a calque worth
  splitting an identical-English rumor pair over. (Contrast run 28's Denegor
  ruling, where the twins were untouched upstream.)

Workflow corrections with cross-record consequences:

- 14464590144121358 [Rompehechizos] was corrected back to "vendido al Museo",
  which reverses DECISIONS 77(10): the elliptical "el Museo" stays lower case for
  now, and run 28 ruled the same way on 25506602952810386. The record now reads
  "Sí, y te agradecemos mucho que lo hayas vendido al museo." Two more records of
  this run carried the capital and were harmonized: 6202160021480926108
  (tr-topic-35, "que al museo le pueda interesar"; the sentence-initial "El
  Museo" keeps its capital as the first word) and 272955106252622729
  (tr-topic-42, "robarle al museo"; "Museo de los Artefactos" keeps its capitals,
  it is the full name and a cell name).
- 149038239734821271 [Túnica del Liche] was corrected from "lich" to the
  project's "liche". Its twin 69985521534928261 was applied in run 27 and still
  says "un lich" twice; swept below.
- 926025994817011098 [Marena Gilnith] "Soy yo." was a no-op in tr-topic-30 and is
  a twin of the "That's me." family settled above; it is female, so the record now
  reads "Esa soy yo."
- 40071989683323455 [Dwemer table set] was corrected to "la vajilla de los
  dwemer", matching 26345184372301521199. Self-contained, but it fixes a term;
  a glossary row is listed below.

Sweeps recommended:

1. The "let me know when you've delivered it" twin, 1 record outside the run.
   DialogueInfo 28679164531935031508,
   src/Espanol - Tribunal/22_Dialogue/0631_poci_n_de_curar_enfermedad.json. Old
   tail: "Solo quiero saber cuando la hayas entregado." New tail: "Solo avísame
   cuando la hayas entregado." (Rest of the record is already identical to the
   ruled text.)
2. "That's me.", 5 records outside the run, all applied in earlier mw-topic runs.
   Old: "Soy yo." New: "Ese soy yo." for DialogueInfo 12747321832750413845
   (src/Espanol - Morrowind/31_Dialogue/1779_Cassius_Olcinius.json),
   1938012754189574957 (3219_Reeh-Jah.json), 454720291152571840
   (2515_Ralen_Tilvur.json), 8468424990031315 (1903_Rufinus_Alleius.json); "Esa
   soy yo." for 141361074765764245 (1645_Helende_la_Grande.json, female). The
   Bloodmoon pair 214809897483119958 and 25361599782926936 already read the ruled
   text.
3. "liche", 1 record outside the run. DialogueInfo 69985521534928261,
   src/Espanol - Tribunal/22_Dialogue/0747_T_nica_del_Liche.json: "se la
   arrancaron a un lich al derrotarlo" -> "a un liche", "el poder de un lich" ->
   "de un liche". (The other record in that file is untouched upstream and belongs
   to whichever run extracts it.)
4. No sweep for the elliptical "museo": DECISIONS 77(10) holds it lower case and
   the corpus already is, roughly five to one. No sweep for "Pandilla del dardo
   negro": the corpus is already lower case in 31 of 32 occurrences. No sweep for
   "algún que otro": a variety-lexicon row (below) will surface its 12 occurrences
   in `just variety` when their own runs reach them.

Forced applies needed (every FAIL below is a deliberate dead-link drop):

- tr-topic-26.000: 7 records. "saber" is DELETED (32218323421982720748,
  14892142301498921342, 8086198031651720636, 2008260602080810844,
  407016172065431206, 4032322352203425689); "eres el Elegido" fails the speaker
  test and "saber" is deleted (2008260602080810844, 407016172065431206); "Nords"
  is DELETED (10270813736784515).
- tr-topic-30.000: 1 record (282024324343912643), the "trabajos" link the upstream
  mistranslation created.
- tr-topic-37.000: 1 record (27939291683171218575), the DELETED "saber".
- tr-topic-45.000: 1 record (1678179142409630915), "extranjeros" traded for the
  correct "forastero" link.

Every other unit of the run dry-runs clean.

Multi-record decisions (candidate DECISIONS material):

1. A topic whose Dialogue record is marked DELETED carries no link, and the
   protect check's failure on it is noise. "saber"
   (src/Espanol - Morrowind/31_Dialogue/3565_saber.json) and "Nords"
   (3585_Nords.json) are both DELETED, so brief rule 9's "avísame" and the
   demonym "nórdicos" apply with nothing on the other side. This is the limit
   case of the speaker test of DECISIONS 67(4), 76(5) and 77(6): no speaker
   answers a topic that does not exist. Eight records in the run, one swept.
2. A protected phrase that entered the Spanish only through an upstream
   mistranslation does not outrank the English, even when the topic is live and
   the speaker can answer it. Keeping such a phrase costs invented content, which
   the brief forbids. Three cases, four records: "eres el Elegido" in Galms Seles'
   shell game (also dead by the speaker test), "trabajos" in Fons Beren's line,
   "extranjeros" for "outlanders" in the Balmora rumor -- the last one trading a
   wrong link for the right one, since "forasteros" contains the topic id
   "forastero".
3. Galms Seles' shell game is one family: "Let me know if you want to..." is
   "Avísame si quieres..." / "..., avísame" in all six records.
4. "That's me." is "Ese soy yo." / "Esa soy yo.", gender from the speaker, in all
   nine records. Extends run 28's ruling on 260426929143839406 to the family; five
   swept.
5. The elliptical "el Museo" stays lower case (DECISIONS 77(10)); three records of
   this run were harmonized, one of them against a correction that had restored
   the capital. "Museo de los Artefactos" keeps its capitals: it is the full name
   and a cell name.
6. "algún que otro" is peninsular; the Mexican and neutral form is "uno que otro"
   (GUIDELINES tie-break). One record here, a variety-lexicon row for the other
   twelve.
7. The museum-GUARDS line keeps the deictics DECISIONS 77(1) fixed ("¿Cómo es que
   tienes esto? ... ¡Eso formaba parte...") in the past-tense family and in the
   present-tense sibling ("¡Eso forma parte..."). Three records here.
8. "Pandilla del dardo negro" stays lower case: no proper-nouns row, the weapon it
   is named after is a common noun, and the topic label keeps its own capitals
   because linking is case-insensitive (run 24's "distrito de Vvardenfell" shape).

Glossary / prose-ok / spell-allow rows:

- spell-allow: "sssssienta" (Holmar's drunk drawl, 17132252272294027848).
- variety-lexicon.tsv: "algún que otro" -> "uno que otro" (12 occurrences left in
  src, all inherited).
- glossary: "Dwemer table set -> vajilla de los dwemer" (from the run's own
  correction to 40071989683323455; the corpus already says "vajilla dwemer" in
  26345184372301521199). No other new terms: "forastero", "liche" and "el museo"
  are all already decided.
- prose-ok: no rows.

Owner calls:

1. Should scripts/protect.py skip topics whose Dialogue record is DELETED?
   Recommendation: yes. Nine of this run's eleven forced records are only forced
   because "saber" and "Nords" are dead topics the checker still guards, and every
   future run that meets "hazme saber" will pay the same toll. Rejected:
   leaving protect.py alone and forcing each unit by hand, which works but hides
   the real dead-link drops (the speaker-test ones) among the noise.
2. The elliptical "el Museo" for the Museum of Artifacts, re-raised from
   DECISIONS 77(10) because this run's own agents split three ways on it.
   Recommendation: keep it lower case, as ruled, and close the question with a
   line in DECISIONS so it stops coming back. Rejected: capitalizing the short
   form corpus-wide, which is the better orthography but needs a scripted pass
   over some sixty occurrences and a proper-nouns row, and reads oddly beside "la
   colección del museo", where the English is lower case too.


## Run 30 (tr-greeting-01..07, tr-journal-01..13): 16 disputed

Completed and applied after Codex directly finished the last three verifiers
of the interrupted Claude workflow. All 16 disputes are resolved; the owner
approved "El afortunado" and "Llama Verdadera" after full-context review.
See [the final adjudication](20260908-run30-adjudication.md) for every ruling,
source evidence, seven reviewed link overrides and validation details.

The 20 chunks contain 582 entries: 519 accepted, 47 corrected, 16 disputed
before adjudication. A further 14 terminology records were swept. Added two
terms and one exact glossary exception; normalized one accent to NFC; no
spell allowlist additions. DECISIONS 82-84 explain the cross-record changes.
Lint, typecheck, spell and variety are clean, all four plugins build, and
89 tests pass. Tribunal dialogue and journals are complete; Bloodmoon is next.

## Run 31 (bm-quest-01): 0 disputed

Small direct-Codex trial: 25 accepted, 0 corrected, 0 disputed. Independent
verification checked all six recovered English sources and full quest context.
Applied 21 changed fields; four greetings remain unchanged. DECISIONS 86
records Louis's characterization and two source-supported application
exceptions: restore an omitted %PCName by direct edit, and drop only the
accidental Avance link in Caius's corrected book citation. All checks pass.
See [review and workflow inventory](20260908-run31-review.md) for evidence,
application receipts and the next infrastructure stopping point.

## Run 48 (bm-quest-18..41, Bloodmoon quests): 22 disputed

Decided by the reviewer. Writer kept in fourteen, verifier taken in five, a
third rendering in three. Thirteen of the twenty-two are one question --
bm-quest-28's dead topic links, where writer and verifier had written the same
text and only the link drop was in dispute -- and they are settled once, below,
by the speaker test of DECISIONS 67(4), 76(5), 77(6) and 78(1-2). Two more
("Imperial Cult Shrine", "chieftain") are run-level terminology that the run had
already settled everywhere except in the disputed records.

- 10757180762847917646 [Greeting 1, Jeleen] "Si necesitas los servicios del
  santuario, solo pídelos, pero rápido...": writer. "Templo" is a live topic id
  (src/Espanol - Morrowind/31_Dialogue/3515_Templo.json) and it is the Tribunal
  Temple, the Imperial Cult's rival faith, so the verifier's word would open a
  wrong link inside a line that is not about a place at all. "servicios del
  santuario" is the corpus's own phrase for exactly these Imperial Cult shrine
  services (3173_Servicios, "Los servicios del santuario del culto imperial
  incluyen sacerdote, sanador, monje..."). The protected "Servicios" and
  "importante asunto de Culto" both survive; nothing is lost.
- 5785324155371234 [Greeting 1, Fort Frostmoth guard] "¿Qué quieres? Ve a ver al
  capitán Carius. Está en sus aposentos, en el fuerte. ... Está en el Templo del
  Culto Imperial.": a third rendering, and the twins rule decides it. The twin
  14424134471853613220 has byte-identical English, is in this run's bm-quest-23
  and has already been reviewed there; its wording is taken verbatim, which also
  settles the place name. See the next entry for the name itself.
- 149479153259528429 [Greeting 1, the boat captain] "... Búscalo en el Templo del
  Culto Imperial.": verifier, and with it the whole "Imperial Cult Shrine"
  family. Decisive English: the capitalized "Imperial Cult Shrine" is the Cell
  "Fort Frostmoth, Imperial Cult Shrine", whose Spanish name is "Fuerte
  Frostmoth, Templo del Culto Imperial" (src/Espanol - Bloodmoon/23_Cell/0150).
  Directions name the label the player reads on the door without renaming the
  cell -- that is DECISIONS 108's ruling for "Salón del Banquete", the same
  shape. "Altar del Culto Imperial" is not an alternative name for the room: it
  is the Activator Furn_imp_altar_cure_01, English "Imperial cult altar"
  (src/Espanol - Morrowind/23_Activator.json), and the corpus already spends that
  phrase on the healing altar twenty-four times in 2862_Greeting_4.json. Keeping
  it here would name the object instead of the room. The run had also already
  decided this everywhere else: thirteen records in bm-quest-18, -19, -21 and -23
  say "Templo del Culto Imperial", two of them as this run's own corrections; only
  these two said "Altar". Nine records outside the run are swept below.
- 21227179221687319207 [Greeting 1, any Skaal] "Los hombres lobo están derrotados
  y Ojo-de-Viento ha regresado.": verifier. "The werewolves have been defeated"
  is an agentless passive and the player did the killing, so the writer's "Ya
  acabamos con los hombres lobo" supplies a first-person-plural agent the English
  withholds, which the brief forbids ("Do not invent content"). Brief rule 3
  allows the resultant-state estar + participio precisely here, and the state
  after the siege is what the line reports.
- 1200770842332031278, 53474358823514750, 170841579251113684, 26640193681108026745,
  28246109382546832099, 3239716874248323902 [armas de contrabando, Falx Carius and
  Saenus Lusius]: writer, all six, and the dropped "anillo" link goes with them.
  Writer and verifier had written the same text; only the link was in dispute.
  The English is "smuggling ring", a network, and the Spanish "anillo de
  contrabando" is an upstream mistranslation that linked Fargoth's engraved
  healing ring by accident. The speaker test kills it outright: every one of the
  five infos under the topic "anillo"
  (src/Espanol - Morrowind/31_Dialogue/3535_anillo.json) has speaker_id
  "fargoth", so no Fort Frostmoth speaker answers it. This is DECISIONS 78(2),
  a mistranslation-born link, with the speaker test on top of it. The protected
  "Contrabando" survives in every record.
- 20787187962280019074, 22699314181541018544, 418139723164210166,
  1979674162303717812, 14184102932148614970 [armas de contrabando]: writer, and
  the "trabajo", "trabajos", "esta materia" and "asistir" links drop. Verified
  the same way: 3435_trabajo.json has 79 infos and every one carries a
  speaker_id (angaredhel, daynes redothril, tiras sadus, bevene releth, llether
  vari, bivale teneran, elam andas, larrius varro, turedus talanian -- all
  Vvardenfell); 3291_trabajos.json is Thieves Guild faction or stacey/habasi/
  aengoth/big helende; 0793_esta_materia.json is King Hlaalu Helseth alone;
  0847_asistir.json is Dovor Oren alone. None can be answered at Fort Frostmoth.
  On the English side the drops are also corrections: "you're working with
  Lusius" and "if we work together" are not an assignment, and "esta materia" is
  the brief's own false friend (rule 9).
- 209366974953024142 and 28312320492676028621 [armas de contrabando]: writer, and
  the "otros problemas" and "ocupado" links drop. 0756_otros_problemas.json has
  one info, speaker barenziah, about Mournhold politics; 0857_ocupado.json has
  two, speaker Marena Gilnith. "other matters" is "asuntos", not "problemas", and
  "All taken care of." has no agent to restore.
- 166618177168766844 [mucho que compensar, Tharsten Corazón-Colmillo] "Quizá tú
  puedas ayudarlos a compensarlo.": verifier. "atone" takes the verb of the live
  topic id the player just clicked: this record answers the topic "mucho que
  compensar", and the same speaker's two greetings in this same run
  (1929830229122142844 and 12109247951228018206, both bm-quest-31) read
  "tienes mucho que compensar". DECISIONS 75(5) -- a topic id fixes the term over
  the better dictionary word -- settles it, and "expiar" would have left one
  English verb with two Spanish verbs inside one quest. The BM_Stones journal
  twin is swept below.
- 22161214682595730752 [la bestia debe morir, Svenja Canción-de-Nieve] "...fue el
  último líder de Thirsk... Thirsk no tiene líder.": verifier, and the whole
  Thirsk "chieftain" family with it. Both agents are right that "cabecilla" must
  go: it means ringleader and is pejorative, and the corpus spends it on bandit
  and gang bosses (FG_VerethiGang, HR_Shurinbaal, Pandilla del dardo negro). The
  replacement is "líder", for three reasons the corpus majority does not supply:
  the records already reviewed and applied by runs 45 and 46 read "líder",
  including 17202201501848429139, which DECISIONS 126 names, and the vocatives
  15452262863272822623, 20915275291313010050, 2274431484114577910 and
  11010316351626518049 ("mi líder", "gran líder", "Como líder de Thirsk");
  this run had already unified on it in bm-quest-34's 125496956243006655
  ("nuevo líder de Thirsk ... dignos de un líder"); and the vocatives are where
  "jefe" fails outright, since "mi jefe" is what you call the man who pays you
  and "gran jefe" is a Western-film cliché. bm-quest-35's 6787158202142225603
  was aligned in the verified file ("digna de un líder"). Sixteen untouched
  upstream records are listed below.
- 1803920886702419691 [Hello, Engar Melena-Helada] "Tú, que vas a ser mi juez,
  ¿qué quieres de mí?": a third rendering. Both agents fix the upstream's
  reversal ("¿quién eres para juzgarme?"), which is the important part. On the
  remaining question the English is genuinely two-way: "what would you ask of me"
  is idiomatically a request, but BM_Trial 20 makes the player the investigator
  who questions Engar. "¿qué quieres de mí?" is neutral between the readings,
  which is what a translation of an ambiguous line owes, and it matches Engar's
  other two Hellos in the same batch ("No tengo nada que decir. Ha llegado mi
  hora.", "Ya conoces mi crimen. Sigue con tu trabajo.") -- curt and resigned.
  The twin 30556102651615731232 is untouched upstream (run 35's application
  snapshots show it byte-identical before and after) and misses the accent on
  "qué", so DECISIONS 77(3) applies: the twins rule is about matching a twin that
  has been through the pass. It is swept to this text.
- 3331732220498998 [abrirnos paso, Tharsten Corazón-Colmillo] "¡Esta cacería se
  hizo para Corazón-Colmillo y solo para Corazón-Colmillo!": a third rendering,
  and it costs nothing. The verifier is right about the verb: this record's
  English is "This Hunt WAS MADE for Heart-Fang", where the two greetings
  1233013037240165527 and 12211297551019628342 say "This Hunt IS FOR Heart-Fang",
  and those two are not this record's twins (the rest of the speech differs
  entirely), so there is no twins rule to flatten it under; the se-passive is the
  brief's own rule 3 remedy and keeps the fashioned-for-him sense that the
  record's own "This Hunt is Heart-Fang's destiny!" leans on. The writer is right
  about the tail: "and Heart-Fang alone" is the English repeating the name on
  purpose in an incantatory speech, so the verifier's "y para nadie más" loses
  it. Both halves survive.
- 1220329963337525991 [Greeting 1, Falco Galenus] "Dirigiré el sitio desde aquí y
  solo le rendiré cuentas a Carnius.": verifier. "I'll be managing the site from
  here, and answering only to Carnius" carries both verbs on the same subject and
  no contrastive marker -- no "I myself", no clause with a different subject -- so
  brief rule 5 drops the pronoun by default. The scene establishing who is boss is
  an inference about the situation, not something the English sentence marks.

Forced applies needed (every FAIL below is a deliberate dead-link drop):

- bm-quest-28.000: 13 records. "anillo", Fargoth's topic, for the mistranslated
  "smuggling ring" (1200770842332031278, 53474358823514750, 170841579251113684,
  26640193681108026745, 28246109382546832099, 3239716874248323902); "trabajo",
  answered only by nine named Vvardenfell speakers (418139723164210166,
  1979674162303717812, 14184102932148614970, and inside 22699314181541018544);
  "trabajos", Thieves Guild only (20787187962280019074); "esta materia", Helseth
  only (20787187962280019074, 22699314181541018544); "asistir", Dovor Oren only
  (22699314181541018544); "otros problemas", Barenziah only (209366974953024142);
  "ocupado", Marena Gilnith only (28312320492676028621).
- bm-quest-30.000: 2 records (267842343004024640, 26099952346724900), the same
  "anillo" link, dropped by the same "smuggling ring" correction. Both were
  checked in full: Gaea Artoria's offer of help and Saenus Lusius' "let us ferret
  out that ring" are about the network, not a piece of jewellery, and no Fort
  Frostmoth speaker answers Fargoth's topic.

Every other unit of the run dry-runs clean, before and after the reviewer's
edits (bm-quest-25, -27, -31, -32, -35, -38 and -41 were re-run and report no
FAIL).

Sweeps recommended:

1. "Imperial Cult Shrine" as the room, 9 records outside the run. Old "altar del
   Culto Imperial" / "Altar del Culto Imperial" -> "Templo del Culto Imperial":
   DialogueInfo 333883791233716664, 15318142402528229235, 13211448822979885 and
   2193022658217121382 (src/Espanol - Bloodmoon/24_Dialogue/0374_BM_Missionary.json,
   journal; queued in bm-journal-08 per DECISIONS 127), 6305191315298950
   (0450_BM_MoonSugar.json), 221727903209618856 (0573_BM_Rumors.json),
   32327291001612046 (0574_BM_Morale.json), and 341223662226951209 and
   19233114416421259 (0660_alguien_en_particular.json, dialogue: "Si tienes una
   enfermedad, dirígete al Altar del Culto Imperial." -> "...al Templo del Culto
   Imperial."). The English of all nine is the capitalized cell name.
2. "atone", 1 journal record outside the run. DialogueInfo 2537699911400731238,
   src/Espanol - Bloodmoon/24_Dialogue/0577_BM_Stones.json, stage 30. Old:
   "Corazón-Colmillo dice que tendré que pagar por las culpas de los imperiales."
   New: "Corazón-Colmillo dice que tendré que compensar los errores de los
   imperiales." (English "I will need to atone for the mistakes of the
   Imperials.")
3. Engar's judge line, 1 record outside the run. DialogueInfo
   30556102651615731232,
   src/Espanol - Bloodmoon/24_Dialogue/0779_Greeting_1.json. Old: "Tú, que vas a
   ser mi juez, ¿que podrías necesitar de mí?" New: "Tú, que vas a ser mi juez,
   ¿qué quieres de mí?"
4. "chieftain" -> "líder". Two of these are urgent, because the run's own
   applied text would otherwise contradict them inside one record and one file:
   - DialogueInfo 22161214682595730752, field script_text,
     src/Espanol - Bloodmoon/24_Dialogue/0672_la_bestia_debe_morir.json. The
     Choice button is player-visible and still reads
     `Choice "Sí, mataré el Udyrfrykte y reclamaré el puesto de cabecilla de
     Thirsk." 1 ...` -> "...el puesto de líder de Thirsk." (only the quoted
     literal changes).
   - DialogueInfo 13268112681566924138, same file, text: "Tráeme ese trofeo y te
     nombraré cabecilla de Thirsk." -> "...y te nombraré líder de Thirsk."
   The remaining fourteen are untouched upstream and all sit in queued Thirsk
   units, so the terms row below is enough to surface them for `just lint`:
   1256984149712316, 193547054475829552, 157609341293655531 (twice),
   1387564322687427266, 14351134701680925257, 206783326936721890,
   2213950292322026833, 2337610402436211198, 2389612666516621037,
   2702516852078819276 (which says "líder" and "jefe" in the same record),
   30434158302448722872, 310941559979747883, 5936917927707931, 881312111785426982.
   The Book bk_snowprince's "escriba del jefe Ingjaldr Ojo-Blanco" is a Nord
   war-chief, not Thirsk, and belongs to its own book unit.
5. No sweep for "servicios del santuario": the phrase is already the corpus's for
   Imperial Cult shrine services and the two other renderings ("servicios del
   culto", "servicios del Templo") answer different English.

Workflow corrections with cross-record consequences: only one. bm-quest-18's
29025124961365432441 and 12929163652040127428 were corrected to "Templo del
Culto Imperial", which is the family settled above and pulls sweep 1 with it.
Everything else in tmp/run48-corrected.txt is self-contained: the "poisoner has
been brought to justice" family is three records and all three are in bm-quest-20;
"Padre de Todos" occurs once in src and it is the corrected record itself
(130751982963781455); "pero igual te hablo" never reached src; and the twins
the corrections restored (15741292702017321430, 1638111468175893831,
256771030330877297, 165751315957781722) were already right in src.

Multi-record decisions (candidate DECISIONS material):

1. The Fort Frostmoth "Imperial Cult Shrine" is the cell, and dialogue names the
   cell label: "Templo del Culto Imperial", not "Altar del Culto Imperial",
   which is the Activator "Imperial cult altar". This is DECISIONS 108's rule
   (match the current Cell suffix without renaming the cell) applied to a second
   Bloodmoon cell. Fifteen records in the run, nine swept. Whether the cell
   itself should keep the word "Templo" for English "Shrine" is a separate owner
   call, below.
2. A "smuggling ring" is "una red de contrabando", and the upstream "anillo de
   contrabando" is a mistranslation whose only merit was an accidental link to
   Fargoth's ring. DECISIONS 78(2) plus the speaker test; fifteen records forced
   across bm-quest-28 and -30.
3. The Thirsk "chieftain" is "el líder": "cabecilla" is pejorative and belongs to
   bandit chiefs, and the vocatives ("mi líder", "gran líder") are where "jefe"
   fails. Extends the wording runs 45 and 46 applied. Two records aligned in the
   verified files, sixteen listed for sweep.
4. "atone" in the Skaal loyalty quest is "compensar", the verb of the live topic
   id "mucho que compensar" (DECISIONS 75(5)). Three records in the run, one
   journal swept.
5. "Templo" is a live topic id naming the Tribunal Temple, so it must not be
   introduced into Imperial Cult prose that is not naming the Fort Frostmoth
   cell; "servicios del santuario" is the corpus's phrase for shrine services.
6. A topic whose every info carries a speaker_id, a faction or a cell that the
   record's own speaker cannot satisfy carries no link for that speaker. Seven
   distinct topics were cleared this way in this run ("anillo", "trabajo",
   "trabajos", "esta materia", "asistir", "ocupado", "otros problemas"), all of
   them Vvardenfell or Mournhold topics reached from Solstheim only by accident.

Terms / spell-allow rows:

- terms: "chieftain" (head of Thirsk / a Nord mead-hall or clan) -> "líder".
  Provenance: this entry; runs 45 and 46 (DECISIONS 125, 126) already applied it.
  Qualification: "cabecilla" is reserved for a bandit or gang ringleader and is
  never this word; the Book bk_snowprince's "chieftain Ingjaldr White-Eye" is a
  Nord war-chief outside this scope and waits for its own unit.
- terms: "Imperial Cult Shrine" (the Fort Frostmoth cell) -> "Templo del Culto
  Imperial"; "Imperial cult altar" (the Activator) -> "altar del culto
  imperial". Two English names, two Spanish names; the note should say the pair
  is what keeps them apart.
- terms: "atone" (Skaal loyalty quest) -> "compensar", pinned by the topic id
  "mucho que compensar".
- spell-allow: none. The reviewer introduced no unusual word: "líder",
  "compensar", "derrotados", "se hizo", "quieres" are all ordinary.
- prose-ok: no rows. variety-lexicon: no rows.

Owner calls:

1. Should the cell "Fuerte Frostmoth, Templo del Culto Imperial" keep the word
   "Templo"? Recommendation: yes for now, and close the question. "Templo"
   mistranslates "Shrine" and, being a live topic id for the Tribunal Temple,
   opens a wrong link in every line that names the room -- but that link is
   already in src today, the rename would need scripts/rename_cell.py plus a
   sweep of some twenty-five records, and nothing in the game reads worse for it.
   Rejected: renaming the cell to "Fuerte Frostmoth, Santuario del Culto
   Imperial" and sweeping the dialogue and journals to match, which is the better
   word (3173_Servicios already says "los servicios del santuario del culto
   imperial") and would retire the spurious "Templo" link, but is a cell rename
   and a corpus-wide sweep for a gain no player will notice.

## Run 49 (bm-quest-42..65)

Reviewed by the session model; DECISIONS 132.

- 1231376172747526934 (bm-quest-47.000.verified.json): writer kept: taste call, the contrastive él is the exception brief rule 5 allows.
- 29541212373262332385 (bm-quest-49.000.verified.json): writer kept and forced: the topic id is renamed "matanza" (DECISIONS 132(1)); the line keeps "la matanza" and links.
- 66833522737066 (bm-quest-49.000.verified.json): rewritten to "y perpetrara una matanza de todos los colonos" so the renamed topic links; forced apply.
- 21829110341260524535 (bm-quest-52.000.verified.json): reverted to "Muy bien. Aquí tienes.": the 17-twin family keeps that form (DECISIONS 132(2)).
- 727118860574125688 (bm-quest-61.000.verified.json): writer kept (Muy bien), family form.
- 24632317092672421625 (bm-quest-62.000.verified.json): verifier taken: "No es nadie importante. Concéntrate en el Stalhrim." (DECISIONS 132(4)).
- 3262329890116029295 (bm-quest-63.000.verified.json): writer kept (Muy bien), family form.
- 195917517164658328 (bm-quest-64.000.verified.json): writer kept (Muy bien), family form.
- Not disputed but forced: the "bloqueo de hielo" typo link in 1402023692966014298 and 3149821282532121977 (DECISIONS 132(3)).

## Run 50 (bm-journal-01..34)

Reviewed by the session model. Standing rule applied throughout: a `quest_state`
"Name" record is a quest title and OpenMW never hyperlinks it
(`JournalViewModelImpl::visitQuestNames` hands `quest.getName()` to the visitor
verbatim; `KeywordSearch::parseHyperText` runs only in `BaseEntry::ensureLoaded`,
i.e. over journal entry bodies). A protect failure on a Name record is therefore
a tool artifact and never a reason to keep a worse title. Journal entry bodies
*are* hyperlinked, so a drop there needs the entry-54/67(4)/78(1-2)/132(3)
justification.

Rulings (44 disputes: 16 writer, 25 verifier, 3 third wording).

- 7438123173912264 (bm-journal-01): verifier taken. "Report to X" is "presentarse ante X" (DECISIONS 83(4)); entry 11 separates reporting from handing over the package. Name record, so the "informe" drop is inert.
- 1262821476179031604, 3204748232344922058 (bm-journal-02): verifier taken, "Nerevarine Zainab". It is the live topic id, the form of all the prose ("te he nombrado Nerevarine Zainab") and of the three sibling tribe titles; "nerevarine"/"zainab" are subsumed by the longer live topic.
- 3127928103243487359 (bm-journal-03): writer kept, "Nerevarine Erabenimsun" -- the same family rule, now consistent in all four tribes.
- 933647572259610424 + twins 716918590135366458, 159981863618934408, 137852899188681346 (bm-journal-04): verifier taken, "Adalid y Nerevarine". The topic "Hortator" is DELETED, "adalid y Nerevarine" is live, DECISIONS 46 settled the office word, and the seven bm-journal-03 copies already read this way; the four twins now match.
- 2740423590741913193 (bm-journal-05): writer kept, "Tengo compañía." The litotes survives and a neutral rendering is free, so the player is not gendered (DECISIONS 74, 75(6)).
- 10176234811172432621 (bm-journal-06): verifier taken, "Cueva de la Música Escondida". Prose naming a cell follows the cell label (DECISIONS 108, 128(3), 129). 1033027831982432628 moved with it; the `stoneEarthScript` literal is a sweep.
- 1993326604289994235 (bm-journal-08): verifier taken, "La misionera perdida". Mirisa is FEMALE; the title is the English title; the "perdido" drop is inert on a Name record.
- 3745298603129423299 (bm-journal-09): verifier taken, "La compensación de una esposa". "Retribution" is the wergild, already glossed "la compensación tradicional de mi pueblo" in 144958241151111345. Body 2798126725583812494 moved with it (mistranslation-born "castigo", DECISIONS 78(2)).
- 1654427269284534685 (bm-journal-09): verifier taken, "brandy cyrodílico". DECISIONS 76(5) settled this exact conflict in favour of the Alchemy name, with a forced apply.
- 1655920093103808159 (bm-journal-09): verifier taken, "una cuchilla de plata de rayos". The reward script gives Weapon "silver sparkblade" = "Cuchilla de plata de rayos"; a journal saying "sable" names an item the player never sees (DECISIONS 76(7)).
- 3119675902988925043 (bm-journal-11): verifier taken, "Piedra del sol". The Activator is "Piedra del sol", stages 40 and 100 of this journal say Piedra, and every sibling stage-10 says Stone: the English "Sun Shrine" is a vanilla copy-paste slip, repaired as in DECISIONS 67(4), not a discrepancy DECISIONS 97 protects.
- 12503177702101228792 (bm-journal-12): writer kept. Journal log events take the preterite in this run, as runs 30 and 49 already render them; present perfect stays where it reads as a current state.
- 18283141041521222250, 125291381549234935 (bm-journal-13): verifier taken, "engaño". hircine2Script labels the button "Engaño" and its Say line says "el engaño", and the creature is "Aspecto del engaño de Hircine"; the writer's title cited a creature name that does not exist.
- 1574229131805620243 + 2801230796371322364, 53312936108712758, 474612695954728279 (bm-journal-14): third wording, "Rito del dador del lobo". The rite hands the player's lycanthropy to a captive and is paired with the "Wolf Ender" scroll, so "benefactor de los lobos" is a confirmed mistranslation. Ten occurrences outside the batch are listed as a sweep.
- 101261773181824880, 9161317421946423379 (bm-journal-14), 1176578141210311313, 1927960982214711271 (bm-journal-15), 165672964634458268 (bm-journal-17): verifier taken, "Compañía del Imperio del Este". That is the Faction record, the three Ebonheart cells and the topic id, 120 to 16 in src; the standalone "imperio" is subsumed by the longer live topic. Nine untouched siblings in bm-journal-16, -17 and -19 moved with them.
- 1827510985191291775 (bm-journal-18): verifier taken, "Maté a Seler Favelnim." The writer had converted this one line toward the present perfect against the rest of the batch.
- 23034305981811017319, 1167619866239024602 (bm-journal-19): verifier taken, "presentarme ante él para recibir cada nueva asignación". "report to him for assignments" invents no document; "informe" entered only through the upstream mistranslation (DECISIONS 78(2), 83(4)).
- 2426919290113067214 (bm-journal-19): verifier taken, "Me encargaron la tarea de". "ocupado" is an unrelated Tribunal topic that rode in on the upstream's "He ocupado mi tiempo".
- 3013718702256772531 (bm-journal-20): writer kept, "Anillo de Juicedaw". Juicedaw is an opaque coinage (a bird; cf. the spell "Ulms's Juicedaw's Feather"); "extracto de plumas" is a mistranslation and is listed for a term entry plus a rename sweep rather than propagated into a title.
- 31813244592924313368 (bm-journal-21): verifier taken, "Casa Hlaalu: Órdenes selladas". The quest body, the pass-6 twin and the live topic id all say "órdenes selladas" (DECISIONS 54(1)).
- 1716619178239847580 (bm-journal-23): writer kept, "Viejo aleta azul" -- the Creature record's own name field, which the brief tells the writer to copy. The three prose mentions that write "Viejo Aleta Azul" are listed as a sweep.
- 23481756870716288 (bm-journal-23): writer kept, "El Lord Loco de Leche". GUIDELINES gives a kept English word (Lord, Lady, Armiger) its capital, and all eight corpus occurrences including this quest's own body capitalize "Lord Loco"; the epithet wants a proper-nouns row and one twin sweep.
- 7891530923761633, 2195331325174726805 (bm-journal-26): writer kept, "Culto Imperial: Recoger pantanera". A bare gerund heading is an anglicism (GUIDELINES "No calques") and every other quest title in this run is an infinitive; the thirteen "Gathering X" siblings in bm-journal-27 were moved to the same shape instead of the reverse.
- 16416178748054522 (bm-journal-27) and its five Skyrim twins: verifier taken on the capital, "Misión de Skyrim". It is the live topic id, the cell "Ebonheart, Misión de Skyrim", and the form of the Morrowind prose ("La Misión de Skyrim es la embajada diplomática de Skyrim"); prose naming a cell follows the cell label (DECISIONS 108). Needs a proper-nouns row.
- 815879151430029848 (bm-journal-27) and its two twins: verifier taken, "Misión argoniana" -- same rule, demonym lower case, matching the topic id.
- 2839229721161495417, 17606254521846523128 (bm-journal-28): third wording, "Escoltar a Tenyeminwe" / "Escoltar a Itermerel". The twins 391754301811126415 and 10795266102166610691 already read this way and the batch titles infinitives; the "escolta" link is inert on a Name record, so the writer's "impossible" was too strong.
- 17080157391021516430 (bm-journal-28): verifier taken, "Conspiración del Culto de Talos". "Culto de Talos" is the Faction name, a proper-nouns row and the twin's form.
- 1258023099597219601 (bm-journal-29): writer kept, "Vampiros de Vvardenfell, vol. II". The English journal title already deviates from the book's own name field, and the Spanish deviates the same way rather than stacking two colons.
- 1950521169921429488 (bm-journal-31): verifier taken, "Maestro en seguridad" -- the twin tg_balmoradefenses already says it and says the same thing.
- 1431296623012018678 (bm-journal-32): writer kept, "El brandy añejo". "Vintage" brandy is "añejo"; "clásico" is the mistranslation, and the item name, the topic id and three quest bodies are listed as a sweep instead of the title being aligned downward.
- 1588527564207864389, 7441272272290222117, 16936304271444429156, 7442131402220231153, 195341539540673185 (bm-journal-32): writer kept, "e Ienas Sarandus". RAE leaves both readings open for a foreign "Ie-", and the five existing twins in src already say "e"; the twin rule settles it.
- 1633422631778917017 (bm-journal-33): writer kept, "Asesinatos misteriosos en Vivec" -- brief rule 4's default postposition, and the headline reads naturally.

Forced applies (`--force`), with the justification for every dropped link:

- bm-journal-01: 7438123173912264 drops "informe" -- Name record, never hyperlinked; the word was mistranslation-born.
- bm-journal-02: 1262821476179031604, 3204748232344922058 drop "nerevarine" and "zainab" -- both subsumed by the longer live topic "Nerevarine Zainab"; Name records.
- bm-journal-03: 278059483292225412, 14890321152666612806, 842617421345914450, 3525313401580925556, 4097245082420415776, 237826868295701192, 591023410137704664 drop "nerevarine" -- subsumed by the longer live topic "adalid y Nerevarine"; Name records.
- bm-journal-04: 933647572259610424, 716918590135366458, 159981863618934408, 137852899188681346 -- same "nerevarine" case.
- bm-journal-08: 1993326604289994235 drops "perdido" -- Name record; the topic is Moroni Uvelas' unrelated Vvardenfell one.
- bm-journal-09: 3745298603129423299 drops "castigo" (Name record); 2798126725583812494 drops "castigo" (body, mistranslation-born, DECISIONS 78(2)); 1654427269284534685 drops "cyrodiil" (item-name rule, DECISIONS 76(5)); 1655920093103808159 drops "sable" (item-name rule, DECISIONS 76(7)).
- bm-journal-11: eight BM_Smugglers entries (19042221730563145, 321316029250097350, 210137019841113107, 32306209071224110298, 1570177423049220108, 88952773453132201, 27418180012111311070, 444514459171601278) drop "anillo" -- the "anillo de contrabando" mistranslation, already settled by DECISIONS 128(1).
- bm-journal-14: 1574229131805620243, 2801230796371322364, 53312936108712758, 474612695954728279 drop "lobos" -- an accidental common-word link (DECISIONS 54(4)) that cannot outrank a corrected rite name; 9161317421946423379, 101261773181824880 drop "imperio" -- subsumed by the longer live topic "Compañía del Imperio del Este".
- bm-journal-15: 1176578141210311313, 1927960982214711271 -- same "imperio" case.
- bm-journal-16: 349764961638819303, 195322458175579177, 17106107891729331026, 8302265732158031513 -- same "imperio" case.
- bm-journal-17: 165672964634458268, 1702576771230132204 -- same "imperio" case.
- bm-journal-18: 7845270392860312822, 7163261072862515563, 42791964023437092, 1637724958120414276 drop "imperio" (same case); 31580583735058306 drops "asuntos" and 3004013543270618279 drops "trabajo" (both mistranslation-born, DECISIONS 78(2)); 746210034480621063 drops "bloqueo" (the "block of ice" typo link, DECISIONS 132(3)).
- bm-journal-19: 21555126021798115612 drops "imperio" (same case); 23034305981811017319 and 1167619866239024602 drop "informe" and 2426919290113067214 drops "ocupado" -- all three mistranslation-born.
- bm-journal-21: 31813244592924313368 drops "órdenes" -- subsumed by the longer live topic "órdenes selladas"; Name record.
- bm-journal-24: 248493095769026523 ("esclavos"), 16610107822997720184 ("mensaje"), 21434238772025615652, 6729144310981569, 3047510646238846391 ("fe"), 2017954023036629952 ("anillo") -- every one subsumed by a longer live topic ("rebelión de esclavos", "mensaje codificado", "La Pasión y la Fe", "Anillo de Equidad").
- bm-journal-26: 19274129591209832383, 19062117927811766 drop "plata" -- the divergent Correccion copy said "Báculo de Plata de la Vergüenza"; harmonizing on the settled item name makes the longer live topic "Bastón de Plata de la Deshonra" match instead.
- bm-journal-27: six IC8/IC_8 alms titles drop "skyrim" (subsumed by the longer live topic "Misión de Skyrim"); 21843311061057316841 and 1904209741575318205 drop "sable" (glossary form "Espada de hielo del monarca", DECISIONS 76(7)); 68125218163189360, 12070143023023629842, 2909010572690319806 drop "scrib" (subsumed by "jalea de scrib", the ingredient name). All are Name records.
- bm-journal-28: 2839229721161495417, 17606254521846523128 drop "escolta" and 17080157391021516430 drops "talos" (subsumed by "Culto de Talos") -- Name records.
- bm-journal-33: 23504557238297089 drops "bastón" (the relic is Weapon crosierstllothis, "Báculo de San Llothis"; the generic staff topic is Garothmuk gro-Muzgub's, speaker test); 121103144889272957 drops "san felms" (subsumed by the longer live topic "Hacha de San Felms").
- bm-journal-34: 8127151461945432600 drops "vampiros" (subsumed by "cazavampiros"); 149022019173226331 drops "dratha" (subsumed by "maestra Dratha").

## Run 51 (bm-topic-01..23, bm-greeting-01..05, bm-persuasion-01)

Reviewed by the session model; DECISIONS 136.

- 2625812234612818919 (bm-greeting-02.000.verified.json): verifier: "el Aquelarre" capitalized as the organization (DECISIONS 136(1)); witch's note swept.
- 25638323432841031220 (bm-greeting-03.000.verified.json): verifier: "¡Rieklings, por favor!" (136(4)).
- 114270181938618692 (bm-greeting-04.000.verified.json): verifier: "aquel pleito a puño limpio"; hierro link fails the speaker test, forced apply (136(3)).
- 2035323488741631089 (bm-topic-10.000.verified.json): verifier: "Salón", the cell label; four Pabellón records swept (136(2)).
- 11522133422461418207 (bm-topic-11.000.verified.json): writer: slur kept, spell-allow Eshtá (136(5)).
- 12050246942638125986 (bm-topic-14.000.verified.json): writer: "feroces" (136(7)).
- 2581126821780519499 (bm-topic-15.000.verified.json): writer: "la ley de los skaal" (136(6)).
- Forced applies: bm-greeting-04 (hierro, 114270181938618692).

## Run 52 (cq-journal-01..44)

Reviewed by the session model (23 disputes; 13 writer kept, 10 verifier taken,
0 third wordings).

- 1348774192702827403 (cq-journal-05): writer kept, "el Azote Zainab". "Thong of Zainab" is the leather cord of an amulet (Clothing `thong`, clothing_type Amulet, mesh c\Amulet_ThongofZainab.NIF) and "Azote" is an upstream mistranslation, but the inventory name is the same string: the journal cannot be fixed alone. Term entry plus a coordinated rename (Clothing + 3 dialogue records) recommended below, the shape DECISIONS 133(6) used for Juicedaw.
- 36402284113064052 (cq-journal-06): writer kept, "la Cuarta Prueba de las Siete Visiones de las Siete Pruebas del Encarnado". The brief forbids uppercasing a carried English capital and forbids nothing about leaving one; the ~50-record casing call across B5/B6/B7/B8 belongs to the casing pass, and the topic ids match case-insensitively either way.
- 302215913902632544 (cq-journal-07): writer kept, "único miembro superviviente del consejo". "consejero" genders the player male in the player's own journal and a neutral rendering is free (DECISIONS 74, 75(6), 77(7)); the protected word "superviviente" survives either way.
- 73703633635615582, 2075727576716114796 (cq-journal-10): verifier taken, "Gremio de Luchadores: Deuda de Desele" / "Deuda de Lirielle". Every live Name record of the "Deuda de X" family is article-less (HH_BuriedTreasure 1224175482413024237, IL_WidowLand); the record the writer cited for the article is the stale quest_state-null duplicate.
- 1389816403228121303 (cq-journal-11): verifier taken, "maestro del Gremio de Luchadores". OpenMW resolves overlapping keywords by the globally longest match (mwdialogue/keywordsearch.cpp), so "Gremio de Luchadores" beats "maestro del Gremio" and the link survives in game; the FAIL is a limitation of scripts/protect.py's leftmost-longest alternation (TOOLING item). "del" is also the form of the other eight corpus records.
- 28995265022499929779 (cq-journal-15): verifier taken, "Casa Redoran: Pruebas de corrupción". The quest body already says "evidencias de corrupción", and the plural stops the title reading as a Redoran trial. Twin 31730381675699159 swept.
- 31277232741542631241 (cq-journal-16): writer kept, "me agradeció que matara a Gordol". Both forms are idiomatic; standardizing would sweep ~369 records and nothing in the brief ranks them.
- 10826420121078347 (cq-journal-19): writer kept, "Casa Telvanni: Amuleto completo de carne". The English title is "Flesh Made Whole" and the Spanish misreads it, but the item (amuletfleshmadewhole_uniq, "Amulet of Flesh Made Whole") and the live topic id "Completo de Carne" carry the same error, and the entry body 2046516502345314438 needs the topic verbatim. Fixing the title alone would name one object two ways inside one quest; the coordinated rename is recommended below.
- 148837738556911082, 14810304353073024475 (cq-journal-21): verifier taken, "para el Final de la Cosecha". The bodies of this same batch (1256918291385616038, 6237173102092324411) capitalize the festival, so title and body have to agree; a festivity name takes capitals and wants a proper-nouns.tsv row. Six title copies outside the batch swept.
- 18321129741688411851 (cq-journal-22): verifier taken, "sargento de santuario". "lay sergeant" occurs exactly once in the whole English; the post is "shrine sergeant" everywhere else and is the name the player must ask Kaye about (GUIDELINES "Names": one office, one name).
- 7054136251999330180 (cq-journal-26): verifier taken, "Legión Imperial: Mina de Huevos de Gnisis". The cell is "Gnisis, Mina de Huevos" and both bodies of this quest in the batch capitalize it; prose naming a cell follows the cell label (DECISIONS 108, and 133(1) for the parallel "Misión de Skyrim"). Needs a proper-nouns.tsv row; twin 3213720072819231600 swept.
- 15682223891703717152 (cq-journal-27): writer kept, "que Jocien Ancois está muerto". This entry alone reads "is dead" in English; journals match the English, and Spanish allows the non-backshifted present.
- 3139587441170010072 (cq-journal-29): writer kept, "a Edwinna". MG_Potion index 100 says Neminda, but the only script that sets it is Edwinna's (58218803273127145) and Neminda has no branch: a vanilla copy-paste slip repaired as in DECISIONS 67(4) and 133 (the "Piedra del sol" case), not reproduced.
- 10024252935929079 (cq-journal-30): writer kept, "Gremio de Magos: Reunirse con una Mujer Sabia". DECISIONS 133(1) makes a gerund/imperative title an infinitive, and the quest is about arranging the meeting ("concertar una reunión" in three entries). The run-50 twin 19163232272024511109 predates the convention and is swept.
- 1413427786573417612 (cq-journal-32): writer kept, "Morag Tong: Escrito contra Mathyn Bemis". MT_WritBemis is a Morag Tong writ; the vanilla "Mages Guild" prefix is a Bethesda slip, repaired here on the same ground as 3139587441170010072. The twin 144202246544019733 is swept so both plugins agree.
- 4476166691642317054 (cq-journal-36): verifier taken, "Los eruditos y los kagoutis en celo". The already-applied bodies of this very quest use the -s plural, so the title cannot name it another way. Term entry and twin sweep below.
- 1926731420284731967, 839525763121044846 (cq-journal-36): writer kept. The "esclavo" link existed only through the inherited gender slip about Rabinna, who is female; no accurate wording keeps the masculine singular. Forced.
- 268755071147624722 (cq-journal-37): verifier taken, "los centuriones araña de los dwemer". The English is plural and "las máquinas centurión araña" is a periphrasis invented to satisfy the checker. Dropping the singular topic link is the exact case DECISIONS 131 closed for "vampiro de ceniza" by pluralizing the id; the rename is recommended below. Forced.
- 2953543901491630221, 11191145311082725542, 7323177532032227252 (cq-journal-40): writer kept, "camisa bordada". "Brocade Shirt" is brocado, not bordado, but Clothing sarandas_shirt_2 is named "Camisa bordada" and ten prose records follow it; the journal must name the item the inventory shows. Item rename recommended below.
- 19130316072607628578 and its four sibling Name records (cq-journal-40): writer kept, "e Ienas Sarandus". RAE leaves the foreign "Ie-" open and the corpus is unanimous (59 "e Ienas", 0 "y Ienas"), as run 50 already ruled for the same name.
- 2790531088292243434 (cq-journal-40): verifier taken, "El fantasma del Portal". "Gateway" is the inn's short name: the cell is "Sadrith Mora, Posada del Portal", the live topic id is "Portal" and this batch's own body says "el negocio del Portal". The seven title copies outside the batch are swept.

Forced applies (`--force`), with the justification for every dropped link
(the plain dry run fails on sixteen files, not the seven the writers reported):

- cq-journal-04: 14767102902382724745 drops "asesinado" -- "I have slain" is matar, and the topic is Carnius Magius' Bloodmoon murder plot, a common-word accident (DECISIONS 67(4), 133(9)).
- cq-journal-06: 2423923105321431491, 2704318773113520394 drop "asesinado" (same case); 2103812431324811004 drops "necesidad" -- Sul-Matuul's prophecy topic, the drop DECISIONS 67(4) already sanctioned, and the Spanish sentence it sat in was ungrammatical.
- cq-journal-08: 43851903161131700, 10596205001943414360 drop "asesinado" (same case); 117631496314525700 drops "sanador" -- a checker artifact only: Danso Indules is female, and OpenMW requires a word separator before a match but not after (keywordsearch.cpp), so "sanadora" still links.
- cq-journal-11: 1389816403228121303 drops "gremio de luchadores" -- protect.py artifact; the engine picks the longest match and the link survives (see the ruling above).
- cq-journal-12: 155481611395326231 drops "informe" -- the noun read of "I reported" left the sentence without a verb; the link was mistranslation-born (DECISIONS 78(2)) and points at a Bloodmoon courier topic.
- cq-journal-15: 28995265022499929779 drops "prueba" -- Name record, never hyperlinked (DECISIONS 133(1)).
- cq-journal-18: 132345406104079509, 2144923139238494416, 2129414349273436284 drop "fe" -- subsumed by the longer live topic "La Pasión y la Fe", which the corrected book name now matches.
- cq-journal-20: 167393087872412841, 1853203541266128180 drop "preparado" -- Gidar Verothan's Bloodmoon colony topic, a common-word accident, and "cuando esté preparado" also gendered the player; 1755870511963413531 drops "brandy cyrodílico" and "Fuerte Moonmoth" -- the inherited Spanish told a different quest's story than its own English.
- cq-journal-21: ten IC10 entries (30462178462968218217, 173619166171632561, 25991172642683432348, 20933234811664528515, 27857225731355111024, 2135526089988912541, 1741631566197669479, 202624572400510651, 230772784619988860, 27795269221534523560) drop "fondo" -- the English quest is "Buckmoth Alms", so "Fondo Buckmoth" was a mistranslated title and the topic is a Tribunal Almalexia one hit by a common word; 1256918291385616038 drops "brandy cyrodílico" and "Fuerte Moonmoth" (same wrong-quest text as in cq-journal-20); 8526111421483114877 drops "símbolos" ("tokens" here are objects handed over, "unas muestras"; the topic is Manirai's, speaker test); 8381325792294223899 drops "entrega" (the calque "recibir una entrega" for "took delivery of"; the topic is Dagoth Vemyn's "surrender").
- cq-journal-26: 93372003553043812 drops "anteproyectos" -- Name record (DECISIONS 133(1)); "Blueprints" is "Planos", the form of the twin 294251847439696744.
- cq-journal-31: 3179713423880315036 drops "escondrijo de fargoth" -- Name record; the live topic id is untouched and the quest body already says "escondite".
- cq-journal-32: 2712227238868122862 drops "asesinado" -- same Bloodmoon common-word accident, and "asesinar" miscalls a Morag Tong writ killing.
- cq-journal-36: 4476166691642317054 drops "kagouti" -- Name record (DECISIONS 133(1)); 1926731420284731967 and 839525763121044846 drop "esclavo" -- the link rode on the inherited gender slip about Rabinna.
- cq-journal-37: 268755071147624722 drops "centurión araña" -- the plural the English asks for cannot contain the singular id; DECISIONS 131 case, rename recommended.
- cq-journal-38: 1221223585737991 drops "gran maestro" and "retorta" -- Name record, and both are subsumed by the Apparatus name "Retorta de gran maestro".
- cq-journal-40: 7323177532032227252 drops "prueba" -- "no tenía pruebas" is the natural plural and the already-rewritten twin 2308413293762224 says it; the topic is the Imperial Legion Gnisis-plot one, unrelated to this Ald'ruhn debt.

## Books run 01 (book-bk_bm_stockcert .. book-sc_frosselnote, 24 Bloodmoon books)

Opus writes and verifies against `scratch/20260909-books-brief.md`: 14 accepted, 9 corrected, 2 disputed; one dry-run failure (the restored section of `bk_ThirskHistory_revised_m` adds the placeholders and tags the truncated Spanish had lost; forced). The two revised Thirsk histories came back from two writers with dozens of unrelated differences; an agent unified them from the m text (with the f verifier's two fixes) and derived the f text by gender alone.

1. bk_fur_armor "You call yourself a hunter, now prove it" / "the proud owner of" / "Could you be the first?": W "Te haces llamar cazador ... el orgulloso dueño de ... el primero"; V ungendered "Dices que sabes cazar; ahora demuéstralo ... podrías llevar con orgullo ... ¿Serás tú quien lo consiga?". Decision: verifier. The flyer addresses the player and the player is never gendered (DECISIONS 74, 75(6), 77(7), 135(3), 139(2)); the rule binds the sibling flyers bk_custom_armor and sc_fur_armor when they reach a batch.
2. bk_snowprince title line: W "Caída del Príncipe de las Nieves"; V the name field's "Caída del Prínc. de las Nieves". Decision: writer. The name is abbreviated only because the NAME field holds 31 characters; the dialogue cites the full title (0576_BM_Falmer.json, Athellor's greeting). Brief amended: a name truncated by the field limit is expanded in the title line.

## Books run 02 (book-sc_fur_armor .. book-bookskill_armorer1, plan units 25-48)

Opus writes and verifies against the books brief: 8 accepted, 15 corrected, 4 disputed; all dry runs clean.

1. sc_lycanthropycure "DREADED WOLF, BEGONE!": W "¡LOBO TEMIDO, FUERA!"; V "¡TEMIDO LOBO, FUERA!". Decision: verifier; an incantatory vocative fronts its epithet (prose brief 4, evaluative reading).
2. BookSkill_Alteration5 "Adamantine Tower" / "Cloven Duality": W "Torre Adamantine", "Dualidad Escindida"; V "Torre Adamantina", "Dualidad Sesgada" (the Block5 form). Decision: "Torre Adamantina" and "Dualidad Hendida" (DECISIONS 144); bk_mysteriousakavir swept; Block5 waits for the 36 Lessons raise.
3. BookSkill_Alchemy1 "honeyed gorapples": W "Gorapples con miel" (English left in); V a Spanish coinage. Decision: "Gormanzanas con miel" (DECISIONS 144).
4. BookSkill_Alteration4 "the mercy seat": W "el asiento de la misericordia" (inherited); V "la silla de la misericordia" (the Athletics5 form). Decision: writer; Athletics5 is in variety-keep and aligns with the 36 Lessons raise.

## Books run 03 (book-bookskill_armorer2 .. book-bookskill_long-blade1, plan units 49-72)

Opus writes and verifies against `scratch/20260924-books-brief-combined.md` (the books brief with the 2026-09-24 addendum): 24 units, 19 extracted (Armorer3-5, Athletics3 and Blunt Weapon5 are 36 Lessons in variety-keep), 4 accepted, 15 corrected, 3 disputed; all dry runs clean.

1. BookSkill_Conjuration1 "the Great Sage": W "el gran vidente" (the inherited series form); V "el gran sabio". Decision: verifier. The English says Sage in all four Great Sage books (Enchant1, Conjuration1, Conjuration2, bookskill_enchant5), and he is a teacher who never prophesies; Conjuration1 now agrees with the verified Enchant1 and Conjuration2 (draft DECISIONS 283). bookskill_enchant5 changes when its unit comes up.
2. BookSkill_Conjuration4 "Old Barbyn's Farm": W "la granja del viejo Barbyn"; V "la Vieja Granja de Barbyn" (the old Conjuration3 form). Decision: writer. Old modifies Barbyn in the English pattern, the farm is no cell or door, a place in prose keeps natural word order (DECISIONS 236(4)), and the reviewed Conjuration3 already says it this way, so both volumes agree.
3. BookSkill_Heavy Armor2 "the Potentate" and "the Heartland": W "el Potentado", "el Área Central"; V "el potentado", "las Tierras Centrales". Decision: (a) verifier, "el potentado" lower case, an office (GUIDELINES Names: civil titles are lower case even before a personal name), as the reviewed Conjuration3 writes it; the other 2920 volumes and the books that name him follow as their units come up. (b) "el Área Central" stays for now: a new region term with no settled rendering (the corpus has "corazón del país", "Valle Central", "bosque Continental"), put to the owner.

Also settled across the run: BookSkill_Destruction5 and _open (identical English) carry one text, the Destruction5 file with five clauses of the _open one ("Es delicado meterse en los asuntos", "entre tú y tu blanco", "hay momentos para la diplomacia", "Empecemos por todo", "sí me interesan"); Conjuration1 "la plaga carmesí" lower case (the Tribunal spell "Plaga carmesí" and its dialogue); the 2920 datelines "10 de Caída de la Escarcha, 2920" (books brief, Calendar) in Conjuration4 and Heavy Armor2 as in Conjuration3, and the series line "2920, El último año de la Primera Era" back in Conjuration3; Armorer2 "¿Por qué iba a sospechar...?" (the "haber de + infinitive" variety row).

## Books run 04 (book-bookskill_long-blade2 .. book-bk_affairsofwizards, plan units 73-96)

Opus writes and verifies against `scratch/20260924-books-brief-combined.md`: 24 units, 22 extracted (Mysticism3 and Mysticism4 are 36 Lessons in variety-keep), 10 accepted, 12 corrected, 0 disputed; all dry runs clean.

No dispute was logged; the series review after the workflow settled (draft DECISIONS 288 in scratch/20260924-b04-drafts.md):

1. bk_AedraAndDaedra and bk_Aedra_Tarer_Unique (identical English) were written in parallel with different wording: both now carry the bk_AedraAndDaedra text ("resultan siempre confusos", "Azura es una daedra", "a los Aedra se les puede matar", the impersonal "se les") with the English's final \r\n.
2. "Prince of Plots": Restoration4's verifier made "príncipe de las intrigas" into "príncipe de las conspiraciones", the wording of four other books; lower case kept, since the council list is descriptive apposition (DECISIONS 244(1)). bk_ChangedOnes ("Intrigas") and bk_darkestdarkness ("Padre de las Intrigas") follow as their units come up.
3. Series names the English spells two ways, one form: Castillo Giovese (Long Blade2), Paso Dorsza (Speechcraft3), Welleg (Restoration4), Rijja (Mercantile3), Gorkith and "pasta de hueso" (Medium Armor2 and 3, verified in parallel, agree). Short Blade3 quotes Long Blade2's verified line verbatim. "tsaesci" lower case as a people (Spear2, Short Blade3).
4. Checks: three variety hits fixed in the verified files and src (Mysticism2 "uno que otro ataque convulsivo"; Restoration5 "Eso debe de arder un poquito"; Short Blade2 "¿Por qué iba a suponer...?"); terms/core exceptions for the Sixth House "¡Dragón!" (drake), Marksman2 "Al timón" (helm) and Mercantile3 "su copa de vino" (glass), two stale removed (hide Security3, large chest Speechcraft3); 24 words to spell-allow.

## Books run 05 (book-bk_ajira1 .. book-bk_bookofdaedra, plan units 97-120)

Opus writes and verifies against `scratch/20260924-books-brief-combined.md`: 24 units, 24 extracted, 18 accepted, 6 corrected (bk_Ajira2 heading, bk_AlchemistsFormulary "hielo elemental", bk_Anticipations stray break, bk_ArcturianHeresy "robarle el poder" and "preocupémonos solo por", bk_BiographyBarenziah2 "Poco después de llegar", bk_BookOfDaedra "lo arrojara a"), 0 disputed; all dry runs clean (bk_BeramJournal5 a no-op).

No dispute was logged. The series review after the workflow settled these (draft DECISIONS 289 in scratch/20260924-b05-drafts.md):

1. Stormcrown: the corpus had three renderings. The English glosses the name ("the Nords called Hjalti Talos, or Stormcrown"; the storm "followed just above his head"), so it is "Corona de Tormenta" in bk_ArcturianHeresy and in the Botas del apóstol dialogue: Morrowind 152371261350415987 ("Trueno-de-Tormenta") and Tribunal 28629211662400720427 and 9380184811501515249 (untranslated "Stormcrown").
2. Straw and Darkmoor: the writers and the bk_BiographyBarenziah2 verifier kept "Popote" and "Páramo Oscuro" to match vol. I and left the choice to the orchestrator. The bk_RealBarenziah books keep Straw and Darkmoor about 60 times, and GUIDELINES Names keeps names of people and places in English. The English forms now stand in vol. I and II. "Popote" is a drinking straw in Mexico.
3. Series: bk_BiographyBarenziah1's title line "Biografía de la reina Barenziah" is now its name, "Biografía de Barenziah vol. I", as vol. II and III already were. The bk_Ajira2 verifier gave both Ajira headings "Informe de Ajira para ascender a oficial". The Beram journals agree on "retumbos", "sabandijas" and "capataz". bk_AnnotatedAnuad now has "los tsaesci de Akavir" (DECISIONS 288).
4. Checks: one variety hit fixed in the verified file and src (bk_BookOfDaedra "habría de encontrar" -> "tendría que encontrar"). One stale terms/core exception removed (trama shrub in bk_alchemistsformulary, which now says "arbusto de trama"). Six words added to spell-allow and the unused "Popote" dropped.

Seen, not changed: bk_AncestorsAndTheDunmer writes "la Plaga" (the topic id's capital), and bk_BlightPotionNotice writes "la plaga" (the corpus majority, 136 to 10). No term covers the Blight.

## Books run 06 (book-bk_bookoflifeandservice .. book-bk_consolationsofprayer, plan units 121-144)

Opus writes and verifies against `scratch/20260924-books-brief-combined.md`: 24 units, 24 extracted, 12 accepted, 12 corrected (bk_BookOfRestAndEndings "pasado de esclavos", bk_BriefHistoryEmpire1 "han insinuado", bk_BriefHistoryEmpire1_oh title line, "Isla Summerset" and "tomo II", bk_BriefHistoryEmpire2_oh three calques, bk_BriefHistoryEmpire3 a passive and the 268 3E date, bk_BriefHistoryEmpire4 and _oh calques and "de una fiebre", bk_BriefHistoryofWood_01 final break, bk_ChangedOnes "hizo sus necesidades", bk_ChildrenOfTheSky "les arrancan la lengua", bk_ChroniclesNchuleft the Council Meet sentence, bk_Confessions three fixes), 1 disputed; all dry runs clean.

1. Dispute, bk_BriefHistoryEmpire1: the writer kept "la Familia Septim" and "la Dinastía Septim" (the corpus majority in books, 14 to 4); the verifier wanted lower case (the dialogue's 11 "dinastía Septim") and passed it up as a project-wide call. The orchestrator ruled lower case: Spanish orthography writes the common noun small before a dynastic name ("la dinastía Tudor"), the reasoning of DECISIONS 288(2). Applied to the eight Brief History volumes and swept through src: bk_madnessofpelagius (2), bk_varietiesoffaithintheempire ("la dinastía Anaquinine" 2, "Su dinastía"), bookskill_enchant5 ("la dinastía cyrodílica de Reman", "la dinastía Septim"), bookskill_mercantile2, bookskill_speechcraft2, bookskill_mystery5 "la familia real" (4). bk_BrothersOfDarkness's writer already had "la dinastía coloviana". Draft DECISIONS 290.
2. Brief History series (draft DECISIONS 291): each volume and its _oh copy were written in parallel and differed. One text per pair: vol. 1 and 3 from the plain copy's verified text, vol. 2 and 4 from _oh's (its verifier fixed "tatara, tatara...", "Para sorpresa de nadie", "adoptado en la familia real", "medio hermana", "sin extralimitarse"). The English differs only in curly against straight quotes and final breaks. Title line "Breve historia del Imperio" in all eight (five had "Una breve"); "tomo" throughout (vol. 2 had "volumen", vol. 4 "libro"); "el sabio" for the Sage in vol. 2-4; "Edad Dorada" in vol. 4.
3. Siblings: bk_BookOfLifeAndService made Wrathmen "hombres de ira" while bk_BookOfRestAndEndings, in parallel, kept "LOS FURIAS" citing the old sibling; its heading is now "EL RITUAL PARA PONER FIN A LOS HOMBRES DE IRA". bk_BriefHistoryofWood and _01 now one text. bk_CalderaRecordBook2 takes Record Book 1's first sentence. bk_ChildrensAnuad takes bk_AnnotatedAnuad's committed text; the bk_ChangedOnes writer and verifier asked that one form of "the Changed Ones" win: "los Transmutados" (the book name, DECISIONS 157) in both Anuad books, replacing "los Transformados".
4. Checks: two variety hits fixed in src (bk_BriefHistoryEmpire4 and _oh "habrán de reunificar" -> "volverían a unir", which also clears a spell hit; bk_Confessions "menos apetecible" -> "menos grato"); "extática" to spell-allow. terms/core: stormcrown.epithet, straw.npc (with an accepted exception for the material straw in bookskill_acrobatics3) and darkmoor.place, citing DECISIONS 289.

Seen, not changed: bk_varietiesoffaithintheempire says "el Propósito Psijiic" for the "Psijic Endeavor" that bk_ChangedOnes now calls "el Empeño Psijic" (queued for its unit, row 338). bk_BriefHistoryEmpire1 keeps "como lo había sido su padre" and vol. 4 "tío bisabuelo", following English genealogy slips.

## Books run 07 (book-bk_dagoth_urs_plans .. book-bk_pigchildren, plan units 145-168)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 24 extracted (bk_DivineMetaphysics and bk_EggOfTime are no-ops, markup only), 18 accepted, 6 corrected, 1 disputed. The corrections: bk_Dagoth_Urs_Plans "severo y amoroso" for "hard-loving"; bk_HouseOfTroubles_c "se le / se les" restored (DECISIONS 47); bk_MysteriousAkavir "qué significaba Yokuda"; bk_NerevarineNotice the three authorities listed, "es agente a sueldo" with no gendered article, "han comprobado"; bk_OnMorrowind "Isla Summerset", "en materia de fe y de autogobierno", "acogieron el acuerdo con agrado"; bk_PigChildren a raya pair for the size aside, and "y cuando la destrucción de Orsinium dispersó". All dry runs were clean.

1. Dispute, bk_OnMorrowind subtitle: the writer and the verifier both chose lower case, "la provincia imperial". The verifier passed it up because 6 of the 8 dialogue citations capitalized it. The orchestrator ruled lower case: the subtitle is a descriptive apposition (Morrowind as a province of the Empire), and "Provincia Imperial" is Cyrodiil's byname. The 6 lines in 1071_historia_de_Morrowind.json now read "Sobre Morrowind, la provincia imperial", and no other record cites the title. Draft DECISIONS 292.
2. The twins bk_HouseOfTroubles_c and _o have identical English (checked). Both take the _c verifier's text, plus "el dios-rey de los orcos" from the _o writer (DECISIONS 70). The name field and title line of both become "La Casa de los Problemas" (the proper-nouns row; DECISIONS 157(6)). No dialogue cites the book by title. Draft DECISIONS 293.
3. Series: bk_ILHermit_Page cites "Breve historia del Imperio" (DECISIONS 291(2)). The writer had copied "Una breve" from the old title lines. bk_NerevarMoonandStar matches bk_A1_7_HuleeyaInformant's quoted legend word for word. bk_Mysticism writes the schools in lower case (10 uses) and uses the corpus forms "los Psijics" and "Orden Psijic". bk_LivesOfTheSaints writes "el Capitán" and "el Peregrino", with every patronage list in lower case and with articles. bk_InvocationOfAzura writes "Fuego del Hogar". bk_MysteriousAkavir names no potentado, so the B03 note has nothing to change there.
4. Checks: lint found 2 stale god-king.legacy exceptions (the pair now says "dios-rey"), and both were removed. It also found an associate.legacy divergence: bk_OverviewOfGodsAndWorship "escriba adjunto" became "escriba asociado". "autogobierno" and "antiimperiales" were added to spell-allow.

Seen, not changed: bk_Dagoth_Urs_Plans keeps "desde el 282 2E" from the English ("since 2E 282"). Every other date in the book is 882, so it is probably an upstream slip, but the English is followed. Dialogue 1653_venido_a_rendirte says "el Monte de Dagoth Ur" without the hyphen.

## Books run 08 (book-bk_pilgrimspath .. book-bk_a1_2_introtocadiusus, plan units 169-192)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 24 extracted (bk_a1_1_caiuspackage is a no-op, the cipher text), 15 accepted, 9 corrected, 0 disputed. The corrections: bk_PilgrimsPath "regresó sigilosamente", a restrictive relative, "rumbo a Pelagiad" (variety), "ni a su aldea", "intervención de ALMSIVI"; bk_RealBarenziah5 eleven clauses (calques of "mine to have", "quedó vacante en favor de", the Justin sentence, "un retrato de usted"); bk_ShortHistoryMorrowind the Black Marsh comparison and "las regiones de Balmora y de las Islas Ascadian"; bk_TalMarogKersResearches heading "Rituales de la Caza"; bk_VagariesOfMagica "volver a consagrar" (spell); bk_WaroftheFirstCouncil "superaron tácticamente"; bk_Yagrum's_Book "encontró la muerte", "una vez cada varios cientos de ciclos", "protección contra la magicka"; bk_a1_1_packagedecoded "parece reunir", "a la mayor brevedad"; bk_a1_11_zainsubaninotes "que heredaron de sus mayores", "en cambio". All dry runs were clean.

1. Real Barenziah title lines: vol. V's writer made its title line repeat the name ("La auténtica Barenziah vol. V"; the brief's title rule, DECISIONS 157(3)) and left vols. 1-4 at "La auténtica Barenziah, parte N". The English line "The Real Barenziah, Part N" is the same title as the name "The Real Barenziah v N", the case of the Biography volumes (DECISIONS 289(3)), so the four title lines were changed by hand now (vol. 1 and 4 are in variety-keep; only the title line changed). Milady/Milord, Straw and Darkmoor agree with vols. 1-4. Draft DECISIONS 294.
2. Nerevar: bk_SaintNerevar's verifier kept "Anillo de los Antepasados" (the English "Ring of the Ancestors", as bk_A1_7_HuleeyaInformant and bk_NerevarMoonandStar) and noted that the Nerevar topic lines 166029005404325427 and 13394287323155030344, with the English of the book's first paragraph, wrote it lower case; they now take the capitals. 1346229569436726904, the legend the two books quote, said "Pueblo de la Casa" for "House People" (the B04 note) and differed in three phrases; it now reads as the books word for word. bk_RealNerevar "servidor Telvanni" (DECISIONS 71) closes its retainer.legacy exception; bk_a1_2_antabolistocosades cites "EL AUTÉNTICO NEREVAR", the book's name.
3. The Hunt: bk_TalMarogKersResearches "Cazas Salvajes" and "Rituales de la Caza" agree with bk_PostingOfTheHunt's "la Caza", "la Caza Salvaje" and the book name "La proclamación de la Caza"; both say "Lanza de la amarga piedad".
4. bk_Yagrum's_Book keeps the title line "Artefactos tamriélicos": its English heading "Tamrielic Artifacts" is a different title from the name "Tamrielic Lore" ("Sabiduría tamriélica"), and bk_Artifacts_Tamriel carries the same heading. bk_a1_1_elone_to_Balmora keeps its heading "De Seyda Neen a Balmora por el camino" on the same ground. bk_Artifacts_Tamriel (558, B24) stays queued: it copies this text from "Cota de malla del señor" on.
5. Checks: lint found one resist-magicka.spell divergence, bk_Yagrum's_Book "resistir la magicka" -> "resistir magicka" (bk_Artifacts_Tamriel already says so). Spell: Soberanísima, nobilísima, mohín, mantita, salita, conmoverla and the stutter fragment "agra" to spell-allow. terms/core: house-of-troubles.lore (DECISIONS 293).

Seen, not changed: bk_ShortHistoryMorrowind keeps the name "Una breve historia de Morrowind"; DECISIONS 291(2) dropped the article from the Brief History of the Empire, but two dialogue lines (1071_historia_de_Morrowind, 0483_book_history) cite this title with it. bk_a1_1_elone_to_Balmora keeps "el Foyada Mamaea" (the corpus's masculine).

## Books run 09 (book-bk_a1_4_sharnsnotes .. book-bk_eggorders, plan units 193-216)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 24 extracted, 15 accepted, 9 corrected, 1 disputed. The corrections: bk_a1_4_sharnsnotes "prestan mucha atención a los sueños y las visiones", "Nerevar juró honrar"; bk_a1_v_vivecinformants "hasta dar con Mehra"; bk_arrilles_tradehouse article 4 (no drinking during the hours of prayer or lesson on those days, not on the days themselves); bk_bartendersguide_01 "revolviendo"; bk_charterFG "los coliseos" restored for the arenas; bk_corpsepreperation1_c "la cantidad de esclavos"; bk_corpsepreperation1_o "con solo un pequeño montón de piedras encima"; bk_corpsepreperation2_c "ante la duda, más vale apretar de más las ataduras", "puede fortalecerse"; bk_darkestdarkness "lo que devuelve de golpe su esencia sobrenatural a Oblivion", "usarlos como sirvientes", "mitad humanoide". All dry runs were clean.

1. Dispute (bk_corpsepreperation1_o, "Arte/Artes" of necromancy): the orchestrator ruled lower case per DECISIONS 290 (no English capital copied onto a common noun): "las artes de la necromancia", "nuestro arte", "nuestras artes", and "el estudio de nuestro arte" where "del arte" alone could read as art studies. Applied to vols. I (_c and _o), II and III (vol. III's "nuestro Arte" lowered by hand). Draft DECISIONS 295 in scratch/20260924-b09-drafts.md.
2. Corpse Preparation: bk_corpsepreperation1_c and _o have identical English (checked) and carry one text, the _c verifier's plus the _o cairn fix; the _o copy gains the English's final line break. Vol. III "Tomo 3" -> "Tomo tres"; "nigromantes" lower case in all three volumes. Draft DECISIONS 296(1).
3. Bartender's Guide: identical English; the two copies carry one text, the _01 verifier's (item lines with the record names verbatim, prose in lower case) with the plain copy's recipe paragraph ("Para una bebida caliente", clearer than "Para tomarla"), "matraz" -> "frasco" (flask.legacy lint). ingred_bittergreen_petals_01 renamed "Pétalos de verdeamarga" (DECISIONS 50) and the Bloodmoon greeting 2326845792330332319 lower-cased to "pétalos de verdeamarga". Draft 296(2).
4. "El extraño": bk_a2_1_thestranger's writer rendered the verses afresh ("se ahoguen en negrura", "nacido desnudo y de padre incierto", "Muchas piedras de toque prueban al extraño"); bk_a1_4_sharnsnotes quoted Nibani Maesa's reviewed lines. Both books now carry the dialogue's verses word for word, and the opening takes the subjunctive in the books and in 28402318451627019758 ("se quiebre", "se vuelvan", "sirvan"). The line "El extraño enfrenta muchas piedras de toque" stays: it carries the "el Extraño" topic link the English line has. Draft 296(3).
5. Charters: bk_charterMG's "Estatuto de Gremios" -> "Ley de Gremios" as bk_charterFG; both title lines "Estatutos imperiales del Gremio de X"; "Normas y procedimientos"; the Applications sentence and the Attachment A sentences made identical ("provincia de Morrowind" lower case). Draft 296(4).
6. bk_a2_1_sevenvisions: the name field "Las siete visiones" -> "Las Siete Visiones" (topic "las Siete Visiones", journal A2_1_MeetSulMatuul, proper-nouns row); lint name rows stay 0. Draft 296(6).
7. Queued fix: bk_ShortHistoryMorrowind "Una breve historia de Morrowind" -> "Breve historia de Morrowind" (name, title line, dialogue 1549121151198319317 and 2432486371929512484, journal 236713753295718220); terms/core short-history-of-morrowind.book added (refs DECISIONS 291). Draft 296(7).
8. Checks: align and topics refused a term citing the unwritten DECISIONS 295 (the term cites 291 instead); spell: "ineficiencia" to spell-allow, bk_auranefrernis3 "Buscar algo que mezclarle" -> "Buscar algo que se pueda mezclar con esto"; lint: flask.legacy (above).

Seen, not changed: bk_a1_v_vivecinformants keeps the name "Misión en Vivec -- de Caius" (the English name has the "--"). bk_wherewereyoudragonbroke (341, B15) and bk_ArkayTheEnemy (variety-keep) still capitalize "Nigromantes".

## Books run 10 (book-bk_enamor .. book-bk_guylainesarchitecture, plan units 217-240)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 24 extracted (bk_gnisiseggmineledger a no-op), 13 accepted, 10 corrected, 2 disputed. The corrections: bk_galur_rithari's_papers "de adentro hacia afuera"; bk_gnisiseggminepass signature "Cacique Abelmawia" (the NPC's name; topic "cacique Abelmawia"), "Caballero protector Darius"; bk_fellowshiptemple "la familia, los maestros y todo lo que es bueno" (the fourfold duties as the reviewed dialogue); bk_frontierconquestaccommodat "protocyrodílicos", "protonórdicos" (the prefix joins in lower case); bk_formygodsandemperor "Las Búsquedas del oráculo" (the topic), "Hay altares de curación en los siguientes lugares:"; bk_guylainesarchitecture "Prueba de los Patrones" (dialogue 5468315092918730254), "sin un orden específico"; bk_guide_to_sadrithmora "alberga el Consejo Telvanni"; bk_great_houses "las Legiones y la burocracia imperiales", "desafiando la ley imperial"; bk_guide_to_balmora the strider list "Ald'ruhn, Suran, Vivec y Seyda Neen" (the English repeats Ald'ruhn; the caravaner's destinations and dialogue settle the fourth), "Figuras notables"; bk_guide_to_vivec "servidores" for retainers x2 (retainer.legacy). All dry runs were clean.

1. Dispute (bk_galur_rithari's_papers, title line): the orchestrator ruled the title line keeps the English text's own heading, "Escritos privados de Galur Rithari, Boyante Armiger", against the shorter name "Escritos de Galur Rithari" (DECISIONS 294(4): an English title line that is a different heading keeps its words). The writer's line was already in the file.
2. Dispute (bk_guide_to_vvardenfell, "Great Scathes"): the English defines a scathe as an ashmire (bk_poisonsong6: "The ashmire appeared quite suddenly... It was a huge unnamed scathe", "Do you know a way around the scathe?"). No term exists; the project's only ashmire rendering is bk_poisonsong6's "cenagal de cenizas" (5x). "las Grandes Brasas" -> "los Grandes Cenagales"; bk_poisonsong6 (299, B13) now calls the scathe "cenagal" too ("Era un enorme cenagal sin nombre", "¿Saben de algún camino para rodear el cenagal?"; was "ciénaga"), a two-word term fix. Draft DECISIONS 297 in scratch/20260924-b10-drafts.md.
3. The guides as a series (draft 298): the headings "Servicios", "Figuras notables" (Balmora's writer had "Personajes destacados"); "sede de distrito" for "district seat" in all five (Balmora and Sadrith Mora said "sede del distrito"); "puerto de zancador de ciénagas" (Balmora said "del"); "por un módico precio" for "for a modest fee" (Sadrith Mora said "precio módico"); "Puerta Sur", "Puerta Oeste". Where the English repeats a city guide's sentence, the Vvardenfell guide repeats its Spanish: Vivec ("la población más grande", "todo un pueblo", "el Palacio de Vivec", "Los forasteros suelen limitarse al Cuartel Extranjero"; the English's "Foreign Canton" in both books is a slip for the Foreign Quarter), Sadrith Mora ("alberga el Consejo Telvanni, aunque en realidad solo uno de los consejeros Telvanni vive en la ciudad", "una población isleña", "los servidores Telvanni"; "hogar del" was the calque the Sadrith verifier removed) and Balmora ("la población más grande de Vvardenfell después de la Ciudad de Vivec"). "Lord-hechicero" mid-sentence -> "lord-hechicero" x2 (DECISIONS 46, rank words after a hyphen), and in the dialogue lines the guide repeats (Tel Fyr 5 lines, Tel Aruhn 5 lines). The Vvardenfell writer had followed the dialogue twins of these paragraphs (topics Vivec, Sadrith Mora, Balmora); the books now follow the city guides instead, because the dialogue wording is bound by its hyperlinks: "Cuartel Extranjero" and "Palacio de Vivec" are topics the English sentence does not offer (DECISIONS 163), so the dialogue keeps "Cantón Extranjero" and "el palacio de Vivec". A book has no links and names the place.
4. Dialogue 16878356283055619 (Complejo Redoran): "parientes y vasallos Redoran" -> "parientes y servidores Redoran" (the Vivec guide's line; retainer.legacy, DECISIONS 71).
5. BookSkill_Athletics1 (variety-keep, edited by hand): "la Universidad de Gwylim Press" -> "la Editorial de la Universidad de Gwylim", the form of bk_frontierconquestaccommodat; the University itself stays "Universidad de Gwylim" (bookskill_illusion).
6. Queued fixes (addendum, B10): bk_formygodsandemperor schools lower case and "glorificar" kept; bk_great_houses "tabernas y gremios de artesanos"; bk_frontierconquestaccommodat "suponer". All in the verified text.
7. Checks: lint found 5 stale term exceptions the rewrites no longer need (hide.legacy bk_firmament, magister.legacy bk_galerionthemystic, manor.legacy bk_graspingfortune, bk_great_houses, bk_guide_to_balmora), removed from terms/core; spell: nédicos, protocyrodílicos, protonórdicos, atisbos to spell-allow.

Seen, not changed: bk_widowdeed (342, B15) signs "Firma de Hetman Abelmawia" (the NPC is "Cacique Abelmawia"). The Sadrith Mora topic lines (2562_Sadrith_Mora.json) keep "hogar del Consejo Telvanni" and "asentamiento insular", and the Balmora topic lines "sede del distrito"; reviewed dialogue, not a guide.

## Books run 11 (book-bk_honorthieves .. book-bk_nemindasorders, plan units 241-264)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 24 extracted (bk_messagefrommasteraryon and bk_nemindasorders no-ops: the Daedric-font cipher and the Atbash cipher), 19 accepted, 5 corrected, 0 disputed. The corrections: bk_leaflet_false "Devolví buen almuerzo" for "Lost good lunch" (the writer's "Perdí" carried the English idiom over); bk_honorthieves "No puedes ir sin más a la sede local del gremio: el Gremio de Ladrones no tiene sedes"; bk_hospitality_papers "dejare ... cesará" for the mixed tense sequence (superseded below); bk_letterfromllaalam2 takes its twin's verified text ("Artefactos d."); bk_madnessofpelagius "la conducta desquiciada de Pelagius", "coincide la mayoría de los historiadores", "por estar presa allí la emperatriz", "Pelagius llamó la atención, como mínimo, por", "me apretó la mano". All dry runs were clean.

1. The deeds (draft DECISIONS 299 in scratch/20260924-b11-drafts.md). The three writers each wrote the formula differently: bk_landdeed_hhrd "Por la Gracia de los ALMSIVI, Señores y Soberanos de Todo", "por la presente"; bk_landdeedfake_hhrd lower case and "por el presente documento"; bk_indreledeed lower case, "por la presente", "muthsera" lower case. One formula now: "Por la gracia de los ALMSIVI, señores y soberanos de todo" ("gracia" is a common noun, as "por la gracia de Dios"; "Lords and Rulers of All" is a descriptive apposition, DECISIONS 244, as a king's style "rey de Castilla"), "Sepan todos los dunmer por la presente que", "Sello del comprador/vendedor" (English "Seal"; was "Firma"). "muthsera" lower case in all three ("el muthsera Rovone Arvel"): the honorific is the Dunmeri "sera" with a prefix, and the corpus writes "sera" lower case (, sera: over 100 lines, none capitalized); the standing rule does not copy an English capital onto a title word. The two Arvel deeds share the English "the land south of Arvel Manor and east of Pelagiad to Orvas Dren", so bk_landdeedfake_hhrd drops "situadas" to match ("las tierras al sur del Feudo Arvel y al este de Pelagiad").
2. bk_indreledeed: the English "Velando" in the body is a one-off slip for Velanda (the signature, the Npc and the TG_SS_Generosity2 journal); both parties are women ("la dunmer Indrele Rathryon", "Sello de la vendedora", "Sello de la compradora"). Date "3 de Estrella Vespertina de 426 3E" (brief Calendar).
3. bk_letterfromllaalam and _2: identical English, identical Spanish (checked in src after the apply). The category lines are price categories, not item records, so sentence case ("Bienes duraderos", "Minerales en bruto", "Productos de papel"); "Artefactos d." leaves the English's "D." unexpanded, lower case as a demonym would be. Closes the A10 skip and the brief's item-line entry.
4. The Kagrenac books: bk_kagrenac'sjournal_excl and bk_kagrenac'splans_excl have the same English bracket sentence except the title and "Aldmeris"/"Ald Aldmeris"; the plans writer wrote it differently ("caracteres extraños", "repletos de anotaciones con cifras y símbolos raros", "lleva escrito con toda claridad"), so the plans copy now takes the journal's sentence word for word and keeps "Ald Aldmeris" (the English's own form, one use). No other copy of either text exists; the dialogue names them only (topics "Diarios de Kagrenac", "Libro de planos de Kagrenac"). bk_kagrenac'stools has no twin; its facts agree with dialogue 5492146632351213630 (A2_4_MiloGone).
5. bk_hospitality_papers repeats bk_arrilles_tradehouse's legal English (reviewed in B09) in four sentences and now repeats its Spanish: "por la gracia de todos los dioses rey de Morrowind, duque de Mournhold; defensor del pueblo y de la ley; leal servidor del emperador y del Imperio" (the writer had "Dioses", "Defensor del Pueblo y de la Ley", "Leal sirviente"), "ha otorgado fianza con sus fiadores", "cuyos nombres se escriben más abajo", "Por tanto, nosotros, dichos magistrados de Su Majestad, por la presente autorizamos y permitimos a", "durante tres años completos contados desde hoy, o hasta la fecha que fijemos nosotros o alguno de nuestros colegas magistrados designados para ello", "con la condición de que, si %PCName, %PCClass, %PCRace, no observa fiel y cabalmente en todo momento de ese plazo los Estatutos Colectivos del Consejo de la Gran Casa Telvanni, esta licencia cesará de inmediato y quedará del todo nula". The verifier's "dejare" (future subjunctive) goes with the old sentence. "el muthsera maestro Angaredhel" lower case (item 1); the signature line keeps its initial capital.
6. bk_madnessofpelagius keeps "la dinastía Septim" x2 and "la familia real" (DECISIONS 290). bk_lustyargonianmaid is the only Lusty Argonian Maid volume in the game; "mi bomboncito" for "my dumpling" is Crassius Curio's own word throughout his dialogue (14 topics), and the title stays "La lujuriosa criada argoniana" as dialogue 3020_nueva_obra and 0618_EB_Actor cite it.
7. Queued fixes (addendum): bk_letterfromllaalam/_2 (257-258) item lines and twin alignment; bk_madnessofpelagius (260) calques ("Incluso asumiendo" -> "Aun descontando"); bk_indreledeed "Velando" (brief). All in the verified text.
8. Checks: lint trade-guild.legacy, bk_honorthieves "gremio de oficio" -> "gremio de oficios"; spell: daedrones, mojigatería, planar, reconfigura to spell-allow.

9. Dialogue (topic Hello, 3549_Hello.json): the two mid-sentence vocatives 746352221329031174 "¿Qué ordenas, Muthsera?" and 190026394271627615 "Ah, sí. ¿Qué pasa, Muthsera?" -> "muthsera", as their twin 17081210943170810143 "¿Qué mandas, muthsera?" (the English itself writes both cases); the four "¿Muthsera?" open a sentence and keep the capital. No topic contains the word, so no hyperlink changes (DECISIONS 163).

Seen, not changed: bk_thelostprophecy and bk_thesevencurses (328-329, B14) write "Abad de Holamayan" in the same bracket bk_kagrenac'stools now writes lower case; queued.

## Books run 12 (book-bk_note .. book-bk_oldways, plan units 265-288)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 24 extracted, 20 accepted, 4 corrected, 0 disputed. All but bk_note (an anonymous prose poem) and bk_oldways (a Psijic treatise) are short notes and letters. The corrections: bk_notefromnelos "bribón" -> "pícaro" for "rogue" (DECISIONS 224(1); Nelos says "un pícaro como yo" in his own dialogue 2330831989973316120, topic guante de Maurrie, and the bards say "la dama y el pícaro"); bk_notetomenus salutation "Menus," -> "Menus:" (brief, Letters); bk_note "Aunque ella todavía se tambaleaba" -> "Aunque la vida todavía se tambaleaba" (a subject pronoun for an inanimate "it" reads as a person); bk_oldways "sin foco ni origen" -> "sin centro ni origen" as the Monomyth (bk_manyfacesmissinggod) quotes Taheritae's same English, "Celebrar ... es esencial para" (infinitive subject, singular verb), "no se deja aconsejar de otro modo" for "will otherwise not be counselled". All dry runs were clean.

1. Irgola's two letters (draft DECISIONS 302 in scratch/20260928-b12-drafts.md). bk_notefromirgola and bk_notetovalvius close with the same English, "Sincerely, / Irgola the Pawnbroker"; they were written in parallel and came back as "Un cordial saludo," and "Atentamente,". The valvius writer asked for "Atentamente," in the sibling; the irgola verifier did not see it. One signer, one formula: both now "Atentamente, / Irgola el prestamista" (the brief allows either; "Atentamente" is the plain equivalent of "Sincerely", and the English does not warm it for the friend). The signature keeps the class lower case, as the dialogue names him ("Irgola el prestamista", 0683_contratos_mineros_de_Caldera).
2. Letters: every salutation of the run takes the colon ("Maurrie:", "Malsa:", "Telvon:", "Tsiya:", "Inorra:", "Mi querida amiga Bashuk:", "Al estimado archimago Trebonius Artorius, maestro del Gremio de Vvardenfell:"); "Dear Sir," is "Estimado señor:" in both bk_notefromberwen and bk_notetovalvius. Register by relation: usted from a merchant to a customer (Berwen, Irgola to Valvius, the sold-out notice), from Ocato to Trebonius (DECISIONS 42; "Vos puede" gone) and in the Caldera company notices; tú to friends and downward (Ienasa, Ernil, Nelos, Venim to Malsa, the overseer to the slave Inorra, which the upstream "usted" missed).
3. Bashuk and Bugrol (bk_notefrombashuk, bk_notefrombugrol), written in parallel: both "jefes de ciudad" for "townbosses"; Bashuk's "Will look for you there" singular ("Te busco allá"), as her dialogue "Lo encontraré junto a un árbol y una roca y otra roca" (2224_nota_de_Bugrol), which Bugrol's "junto al árbol cerca de una roca y otra roca" now echoes; Bugrol male ("Atrapado"), the coinage "pegaespadazos" for "swordsmacking" in his broken voice; "P.D.:" as the corpus's notes. Irgola writes to Bashuk as a woman ("Mi querida amiga"; Npc bashuk gra-bat is female).
4. Item lines (DECISIONS 296): bk_notefrombildren and bk_notefromferele share "Green Lichen / Muck" and both write the ingredient names verbatim, "Liquen verde" and "Cieno" (was "Liquen Verde", "Fango"); ferele's "Disease Curing Potions" is not a record, so "¿Pociones para curar enfermedades?" in sentence case.
5. Names and titles: bk_notebyaryon cites the book by its name "¡N'Gasta! ¡Kvata! ¡Kvakis!" in straight quotes (the English drops the apostrophe); bk_notes-kagouti mating habits' title line "Notas - hábitos de apareamiento kagouti" is the label plus the name, so its kagouti-mating-habits.book exception ("del kagouti") went stale and is removed from terms/core; "reclamos" as Edras Oril's kagouti dialogue (3330_kagouti.json). bk_notetocalderaguard keeps "Corazón-Dorado" (no other record). bk_notetotelvon "hechizo de Marca" as the spell and the dialogue. bk_oldways: "el sabio Taheritae", "Celarus el Sabio" (bk_fragmentonartaeum "el sabio Celarus"), "el 2 de Fuego del Hogar", "el 1 de Segunda Semilla" (brief Calendar), "111 Prodigalidades", the bracket glosses [Iluminado], [mal cambio] without inner quotes.
6. Unmarked narrators where the book gives no sex (brief, addendum Part 1): bk_note ("con asombro", "me entristece", "me desgarra"; "coital" kept against upstream's invented "en posición fetal"; "laguna" keeps the lake feminine for "She swallowed me"), bk_notefromradras ("Ya me cansé"), bk_notetotelvon.
7. Queued fixes (addendum): bk_notefrombildren (269) and bk_notefromferele (272) item lines; bk_notefromberwen (268) "Asumiendo que" -> "Si las bandas de saqueadores no dan con ella". All in the verified text.
8. Checks: lint, the stale kagouti-mating-habits.book exception (item 5); spell: coital, lisiarlos, pegaespadazos, rielantes to spell-allow. No dialogue edited; linkmap check and learnable clean (2032 ok, 0 lost, 0 unpaired, 0 dead-addtopic).

## Books run 13 (book-bk_onoblivion .. book-bk_responsefromdivaythfyr, plan units 289-312)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 23 extracted (bk_realbarenziah4 is keep-listed), 12 accepted, 11 corrected, 2 disputed. bk_ordersforbivaleteneran and bk_responsefromdivaythfyr are cipher text and bk_propertyofjolda a sign that already read well: three no-ops. The corrections: bk_onoblivion "Puerto-Helado" back from "Puerto Helado" (BookSkill_Restoration4's dateline names Coldharbour so) and "Sombra de la Luna" for Moonshadow (every other record); bk_poisonsong1 "se levantaba y se acercaba a la ventana", the swelling Song note, "trenzado", two spell unknowns reworded; bk_poisonsong3 "¡Qué alto y fuerte estás!", "camino al Templo", "acogieron a todos los huérfanos"; bk_poisonsong4 "el portador del legado" (Edebah's word in vol. III), "iniciado veterano", "anillo de sello", "he oído", "yo nunca quise hacerle oídos sordos"; bk_poisonsong5 "una de las criadas" (camarera reads as waitress); bk_poisonsong6 "la señal de Retorno" as vol. V, "hacer ruido", "dejara que nos guiara", "podría haberse tragado", "intentar avanzar", "acabara"; bk_poisonsong7 sentence spacing; bk_progressoftruth a subject-predicate comma; bk_redbook426 "por la gracia de Almsivi" lower case (DECISIONS 299) and "después de que causara"; bk_reflectionsoncultworship... "los nativos de las Tierras Centrales" (DECISIONS 287(3), not the writer's "habitantes"); bk_realbarenziah2 "Nos mantiene a los dos haciendo recados". All dry runs were clean.

1. The Poison Song title line (disputes bk_poisonsong3 and bk_poisonsong5; draft DECISIONS 303 in scratch/20260928-b13-drafts.md). The English heading is "The Poison Song<BR>Book N", the name "Poison Song N"; the Spanish names are "Canción venenosa I" .. "VII". The writers of vols. II-VII kept "La canción venenosa / Libro N" under DECISIONS 294(4); the vol. I verifier and the vol. III and V verifiers dropped the article under 294(1) and 289(3). Orchestrator ruling: the heading is the same title as the name in another shape (the article and the volume word), not a different heading, so the name's words win, split over the heading's two lines: "Canción venenosa<BR>Libro N" in all seven. Vols. II-VII changed in the verified files before the apply. No other record cites the title.
2. Poison Song series (the seven volumes were written in parallel chunks): kinship words lower case ("la tía Ulliah", "el tío Triffith", a sentence-initial "Tía Ulliah" vocative keeps its capital); "la Canción" capitalized throughout as the motif, "la Canción Venenosa de Morrowind" as its full name in vol. VII's last line; "Serjo" before a name and "serjo" as a vocative, as the 18 "Serjo X" outside the series (no record writes "serjo X"); the vocative "Kena" (vol. II "Disculpe, Kena", "Ese no, Kena") is lower case as DECISIONS 299(2) does for "muthsera" ("Disculpe, kena"), as the Tribunal books write the title noun ("un kena") and keep the capital before a name ("Kena Gafrisi"). "legado" for the ring Edebah calls Tay's "inheritance": vol. III ("Este es tu legado"), IV ("el portador del legado") and now V ("porque la Canción me dijo que me había robado mi legado", was "herencia"), since Vaster stole the globe that held that ring; the vol. IV verifier had kept V apart, but the English names one object across the three books. "iniciado veterano" (III, IV); "la señal de Retorno" (V, VI; Spell recall is "Retorno"); "cenagal", "cenagal de cenizas" (VI, DECISIONS 297); "blasón" for crest (I, II); "esfera de vidrio" for the glass globe (III, DECISIONS 50) beside "orbe/esfera de cristal" where the English says crystal (I, II); "Kena Gafrisi" (V's English "Grafisi" once); the English slip "Baynara" is Baynarah. Accepted variance: "vivienda" (IV) and "edificio de viviendas" (III, "crumbling tenement"). The orchestrator's spell ruling: "ulmaria" (meadowsweet) and the drawled "úl" of "úl-ti-ma-men-te" (vol. I, "late-ly") go to spell-allow.
3. Twins with dialogue: bk_provinces_of_tamriel's paragraphs have the English of the province topic lines, which are uniform across their copies, and take their Spanish; only the parts where the book's English differs are its own. bk_ordolegionis's first sentence has the English of 1620192062361913125 (topic Legión Imperial) and now takes it word for word ("La Legión Imperial, el ejército más disciplinado y eficaz de la historia, se encarga de preservar la paz y de hacer respetar la ley en el Imperio."; was "Las Legiones imperiales, la fuerza militar más disciplinada ..."). Seen, not changed: the Hammerfell topic lines (5 copies) say "El amor de los guardia rojo", an agreement slip that carries the topic link "guardia rojo" (2674_Guardia_Rojo); the book says "los guardias rojos".
4. bk_redbook426 and bk_BrownBook426 share the English "It also chronicles significant events and council actions for the year": both now "También da cuenta de los acontecimientos importantes del año y de las resoluciones que tomó el consejo." (Red had "medidas"). "por la gracia de Almsivi" lower case; bk_yellowbook426 (346, B15) has the same formula and is queued in the addendum's "Later runs".
5. Daedra names: bk_onoblivion writes "Nocturna" (brief, B07); bk_BookOfDaedra (B05, before that rule) and bk_Yagrum's_Book still wrote "Nocturnal" and are changed by hand ("Nocturna, cuyo dominio es la noche", "la daedra Nocturna"); bk_Artifacts_Tamriel (558, B24, Tribunal) queued. "el Padre de los Hombres Bestia" as bk_BookOfDaedra.
6. Berry: bk_realbarenziah2 keeps Barenziah's alias "Berry" wherever the English says it (upstream had "Barenziah" and once "Churri"); bk_RealBarenziah1 (variety-keep, by hand) had "Churri" 4 times for Straw's "Berry" and "dijo Barenziah" for "Berry said": now "Berry" in all five places. "Churri" is peninsular slang and not a name; Berry stays in English as Straw and Darkmoor (DECISIONS 289(2)).
7. Queued fixes (addendum): bk_pillowinvoice (293) item line; bk_realbarenziah2 (305) "les encontró" -> "los encontraba"; bk_poisonsong6 (299) "cenagal"; the calq rows 289, 295, 296, 298, 303, 306. All in the verified text.
8. Checks: lint, bk_redorancookingsecrets "en un tazón grande" -> "en un cuenco grande" (bowl.legacy); variety, bk_poisonsong4 "¡Venga, por favor!" -> "¡Por favor, venga!" (the interjection row catches a sentence-initial usted imperative); spell, bk_poisonsong2 "el torque" -> "la torques" (the necklace, "torc"), bk_realbarenziah2's stutter "n-no... no" -> "no... no", and 16 words to spell-allow (Berry, daimones, ulmaria, úl, ensombrecérseles, gruñiditos, hirvientes, juntándote, llamársele, llenársele, permítamelo, pincharlo, quemársele, tarritos, teosóficas, toquecito). No dialogue edited; linkmap check and learnable clean (2032 ok, 0 lost, 0 unpaired, 0 dead-addtopic).

Also queued, not in this run: bk_truenatureoforcs (333, B14) quotes Malacath's line; the B05 note's parenthetical ("el voto del juramento, y la maldición de la sangre") is truenatureoforcs's own old text, and bk_BookOfDaedra's reviewed wording is "el amparo de los despreciados y los marginados; guardián del Juramento Solemne y de la Maldición Sangrienta". The addendum's B13 "Later runs" item says so.

## Books run 14 (book-bk_saryoni_note .. book-bk_vampiresofvvardenfell1, plan units 313-336)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 24 extracted, 15 accepted, 9 corrected, 1 disputed. bk_sottildescodebook and bk_treasuryreport are cipher text: two no-ops. The corrections: bk_seydaneentaxrecord "Teruise Girvayne" (the NPC record's name; the English "Terurise Grivayne"); bk_spiritofnirn "lo aprecien necesariamente", "en su origen vinieron de otra parte" (two dropped adverbs); bk_stronghold_c_hlaalu "con un máximo de cincuenta personas y una extensión de no más de 400 pies" (the limit had hung off the people); bk_shalitjournal_deal "nos vimos metidos en un nido" and "Muvrulea" (NPC muvrulea daryon, female; the English "Mulvrulea" once); bk_specialfloraoftamriel the calq passive made active ("los khajiitas que se dedican al robo tienen en gran estima"); bk_truenatureoforcs "este se transformó dentro de las entrañas" and "el Viejo Noqueador" (as bk_fivesongsofkingwulfharth and bk_varietiesoffaithintheempire); bk_uleni's_papers "inspectora de posadas" (hostelería is Spain's trade word); bk_vampiresofvvardenfell1 "solo regresan para alimentarse", "sobreviven cuando un vampiro las ataca"; bk_tamrielicreligions five targeted fixes ("no eran más que una pequeña muestra", "por supuesto" restored, "la mayor parte de" twice, "representado en el momento de salir", "el más famoso de ellos, el que encontró la expedición de Ransom"). All dry runs were clean (bk_sharnslegionsofthedead's expected \r\n 14->13 warning: a stray break the sibling lacks).

1. "la Sociedad Imperial" (dispute bk_tamrielicreligions; draft DECISIONS 304 in scratch/20260928-b14-drafts.md). The English says "the Fellows of the Imperial Society" and twice "the Society": a named learned body. The writer kept "Sociedad imperial" because, without a table row, the demonym rule lowercases "imperial"; the verifier asked for the row. Orchestrator ruling: capitals, and a `tables/proper-nouns.tsv` phrase row "Sociedad Imperial" (faction). The dialogue's "sociedad imperial" (1805_cultura_imperial, 3167_mi_oficio) is the common noun, Imperial society at large, and stays. The two bare "la Sociedad" were already capitalized.
2. bk_truenatureoforcs's Malacath quote. The English is "whose sphere is the patronage of the spurned and ostracized, the sworn oath, and the bloody curse", bk_BookOfDaedra's line without "the keeper of" and in lower case. The writer and verifier followed bk_BookOfDaedra's wording but lowercased the two spheres after this English. Orchestrator ruling: the quote follows bk_BookOfDaedra's committed wording, capitals included (the addendum's B13 "Later runs" item named them), so "cuyo dominio es el amparo de los despreciados y los marginados, el Juramento Solemne y la Maldición Sangrienta"; only "guardián de" goes, as the English drops "keeper of".
3. bk_truenatureoforcs's title line. The writer put the name "La verdadera naturaleza orca" ("no dialogue cites the book, so the 31-char exception does not apply"); lint then reported the term exception the-true-nature-of-orcs.book stale. DECISIONS 214 kept the full form in three in-book title lines their 31-character names had shortened and rejected rewriting them to the names, so the title line is back to "La verdadera naturaleza de los orcos" in src after the apply, and the exception holds.
4. Twins and copies: bk_sharnslegionsofthedead is bk_legionsofthedead's B11 text word for word plus "[Copia personal de Sharn gra-Muzgob.]" (checked by diff). bk_thelostprophecy's verse is its dialogue quote 1900326399200225427 word for word ("contrarresta siete maldiciones", "Sino un nacido de Dragón y marcado por la estrella lejana"). bk_thelostprophecy and bk_thesevencurses share the bracket "[del Apographa de los Sacerdotes Disidentes, comentado por Gilvas Barelo, abad de Holamayan]".
5. Deeds: bk_stronghold_c_hlaalu and bk_stronghold_ld_hlaalu take the DECISIONS 299 formula and share "Su Excelencia, el duque de Vvardenfell". The buyer of the Rethan deed is the player: "Sello de la parte compradora" leaves the player unmarked (DECISIONS 265(1)); the grant's "Sello del vasallo" keeps the masculine generic (243), since no unmarked form reads naturally. "En fe de lo cual firmo al pie" for "Witness my hand below".
6. Other series and coinages seen: bk_uleni's_papers takes bk_hospitality_papers's legal frame (Uleni's parody, per her lines in 1065_aparición_del_Portal); "Pasamuros" for the lost spell Passwall (bk_seniliasreport, no record); "Su Reverendísima" for "his Reverend Honor" and "gran archiordenanza supremo" (bk_saryoni_note); Senilius uses usted to Edwinna Elbert. Seen, not changed: dialogue and the topic "Las Siete Maldiciones" cite the book with capitals (a topic id); the book's name is "Las siete maldiciones".
7. Queued fixes (addendum): bk_shalitjournal_deal (317) "entrometidos"; the stronghold deeds (324, 325); the Apographa brackets (328, 329); bk_sharnslegionsofthedead (318); bk_truenatureoforcs (333); the calq rows 321 and 333. All in the verified text.
8. Checks: lint, the stale title-line exception (item 3); spell, bk_seniliasreport's heading "n.º 11" (the tokenizer splits "n") -> "Informe 11 de la excavación de Nchuleftingth", and 8 words to spell-allow (Reverendísima, Pasamuros, boojums, snarks, redivivos, carcomernos, dañarlos, valiosísimo). No dialogue edited; linkmap check and learnable clean (2032 ok, 0 lost, 0 unpaired, 0 dead-addtopic).

Also queued, not in this run: bk_vampiresofvvardenfell2 (337, B15) takes vol. I's forms; bk_widowdeed (342, B15) the stronghold deeds' forms where its English matches.

## Books run 15 (book-bk_vampiresofvvardenfell2 .. book-bookskill_enchant4, plan units 337-360)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 23 extracted, 8 accepted, 12 corrected, 3 disputed. bookskill_enchant4 is a 36 Lessons sermon (variety-keep) and extracts nothing. The corrections: bk_vampiresofvvardenfell2 "se cura sin excepción" ("sin falta" is for a promised act); bk_vivecandmephala "monta guardia ante la Montaña Roja" and "la madre y señora de Almsivi" lower case; bk_wherewereyoudragonbroke "que, para empezar, fue quien provocó el Receso" and "era la Melena la que observaba"; bookskill_axe2 "otro tanto", "como él era tímido"; bookskill_conjuration5 "quitarle la camisa de escamas para ponérsela"; bookskill_block2 "un combate sangriento", "en qué habría sido distinta mi vida"; bookskill_blunt weapon3 "lo desangró uno de esos Selenu" (Sentinel's vampire clan); bk_wordsclanmother "Madre Fadomai", "Lorkhaj crea un lugar", Azurah "el anochecer y el amanecer"; bk_varietiesoffaithintheempire four clauses (Akatosh "el mayor culto religioso", Alduin "si bien una fuente sombría", Lorkhan's cataphoric "lo hicieran", Stuhn "les mostró las ventajas"); bookskill_enchant3 four fixes; bookskill_destruction3 "homunculosos" restored, "nadie la necesita más que yo", "¡pelea por el cofre!"; bookskill_destruction1 six small fixes (leísmo, peninsular forms, "en propia mano"). All dry runs were clean.

1. bk_widowdeed seal line (dispute; draft DECISIONS 306(5)). W "Sello del cacique Abelmawia"; V "Sello del Cacique Abelmawia" (the brief's "a signature capital included"). Orchestrator ruling: the writer's lower case. A rank before a name is lower case (GUIDELINES Names); the signature capital covers only a bare signature line, as bk_gnisiseggminepass's "Cacique Abelmawia". The rest of the deed takes the DECISIONS 299(1) and 304 formula ("Por la gracia de los ALMSIVI, señores y soberanos de todo", "Con el refrendo de", "otorga", "Lord de Gnisis").
2. bk_words_of_the_wind (dispute; 306(6)). W "Ruego por el sabio", V "Ruego por la sabia" (the bracket's Ashlander wise women). Orchestrator ruling: the English "the wise one" marks no gender, so "Ruego por el alma sabia / Que busca bajo la colina"; the next line needs no change.
3. bookskill_destruction2 (dispute; 306(7)). W "la nube vampírica", V "la Nube vampírica". Orchestrator ruling: the verifier's; the English capital and article make "the Vampiric Cloud" a named spell with no record, so sentence case. "levitación" (the effect) and "rayo eléctrico" (no Shock Bolt record) stay lower case.
4. "the Mane" (owner ruling, 2026-09-28; draft DECISIONS 305). bk_varietiesoffaithintheempire had "el Melenas", bk_wherewereyoudragonbroke's writer "la Melena". Owner: "la Melena", feminine agreement ("la mismísima Melena"). Applied in both books; terms/core `mane.title` (provenance partial: term_store refuses the unappended 305) with accepted exceptions for BookSkill_Athletics2 ("la cólera de Mane", spell-nofix) and bookskill_hand to hand5 ("El mismo Mane", B16), which B16 removes when it applies the form.
5. The catalogue of gods (bk_varietiesoffaithintheempire; 306(1), (3), (10)). Queued fixes all in: epithets by DECISIONS 244, "dioses-reyes" (its god-king.legacy exception went stale and is removed), "el Empeño Psijic", "Talos, el Nacido de Dragón", "Heredero del Trono de los Reyes Cercenados" as the Tiber Septim dialogue (the proper-nouns row "Reyes Divididos" removed: no record uses it). Orchestrator: "Riddle'Thar (Danza de las Dos Lunas)". Finisher: "la anticipación de Sotha Sil/Almalexia/Vivec" lower case, as bk_anticipations and bk_vivecandmephala in the same run (the verified text had capitals); "el Conflicto akaviriano" for the writer's "Conflicto Akaviri" (a capital demonym; spell flagged it). The verifier's reading of "Pre-ri'Datta Dynasty Anaquinine deity" ("Deidad anaquinine anterior a la dinastía ri'Datta") leaves DECISIONS 290(2)'s example "la dinastía Anaquinine" pointing at nothing: 306(10) corrects it. "Papá Alto" for Tall Papa (unaccented "papa" reads as pope or potato). New proper-nouns rows: Dios Ausente, Madre Morrowind, Devorador del Mundo, Papá Alto, Matadioses, Nacido de Dragón, Pueblo Transmutado, Empeño Psijic, Lejanas Costas, Danza de las Dos Lunas, Amuleto de los Reyes, Melena, Cuentos y Velas.
6. "the Amulet of Kings" (306(2)): the catalogue's verifier kept "Amuleto de los reyes", bk_wherewereyoudragonbroke's "Amuleto de los Reyes"; the corpus had "Amuleto de reyes" twice (the old wherewereyou) and "de los reyes" once. Finisher: capitals in both, a named artifact with no record, as "Anillo de los Antepasados" (DECISIONS 294(2)).
7. bk_yellowbook426 (306(8)). The Llethan line has bk_redbook426's English word for word; the verifier wrote "consejero supremo y señor de Morrowind" and "señora de la plantación Omani" (DECISIONS 233(3), 9). Finisher: redbook's twin line "El rey Hlaalu Athyn Llethan, alto consejero y Lord de Morrowind", and Velanda's "Lord of Omani Plantation" as redbook's loan title for a landed lordship, "Lady de la plantación Omani" (as "Lady de Maar Gan"); the rest is redbook's layout ("por la gracia de Almsivi").
8. bookskill_enchant3 (306(4)): "Tales and Tallows" is "Cuentos y Velas" (orchestrator; was "Sebos"); bookskill_illusion4 (B16) has it twice.
9. Seen, not changed: "Doom Drum" (Lorkhan) is "Tantán de la Perdición" in both catalogues, "Tantán de la condena" in bk_fivesongsofkingwulfharth's heading, "Tantán Maldito" in BookSkill_Athletics5 and "Tambor de la Perdición" in dialogue 3093529840607520818; bookskill_conjuration5's pass-7 name "La carga del guerrero" (the writer's flag: "charge" is the Warrior's wards, "protegidos" in the verse); bookskill_destruction1 keeps the English's Kena/Kema Warvim split and corrects "ANANA" to Anara; bk_ynglingletter keeps its English "House Hlaalu Temple" against bk_ynglingledger's Redoran Compound temple.
10. Checks: lint, the stale god-king.legacy exception (item 5); spell, "Conflicto akaviriano" (item 5) and 23 words to spell-allow (Eldengrove, Eldenwood, oricalco, Matadioses, Raspahuesos, blandirla, bolsita, cogobernantes, cyronórdicos, furúnculos, geas, glifos, golpecito, maullona, pogromos, reptiliana, revelarle, rodearlo, sobrealma, sobrevalorada, statu, susurrándolo, transfórmalo). No dialogue edited; linkmap check and learnable clean (2032 ok, 0 lost, 0 unpaired, 0 dead-addtopic).

Also queued, not in this run: bookskill_hand to hand5 (366, B16) "la mismísima Melena" and "Danza de las Dos Lunas"; bookskill_illusion4 (373, B16) "Cuentos y Velas"; BookSkill_Athletics2 (by hand) "la Melena"; bk_manyfacesmissinggod (variety-keep, by hand) copies the catalogue and writes "Papá Alto".

## Books run 16 (book-bookskill_enchant5 .. book-bookskill_mercantile2, plan units 361-384)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 21 extracted, 7 accepted, 12 corrected, 2 disputed (counted from the writer's and the verifier's batch files). bookskill_heavy-armor5, bookskill_long-blade3 and bookskill_medium-armor5 extract nothing. The dispute review patched the verified batches of bookskill_hand to hand3, bookskill_hand to hand4 (note only) and bookskill_illusion1.

1. "caretaker" in the Charwich-Koniinge letters (dispute). The bookskill_hand to hand4 verifier wrote "cuidador" and asked for all four volumes to match. This run's bookskill_hand to hand3 verifier kept "vigilante licántropo", as src. Dispute review: "cuidador" in all four. The English is a cemetery's keeper, not a guard ("the cemetery caretaker", "the shuffling, elderly man who was the caretaker"), and the Tribunal class Caretaker is "Cuidador" (`src/Espanol - Tribunal/01_Class.json`). "vigilante" is a watchman. bookskill_hand to hand3 patched: "del vigilante licántropo" -> "del cuidador licántropo", and its note's series line. BookSkill_Mysticism5 (spell-nofix) edited by hand in src: "la imaginación del vigilante yo no" -> "la imaginación del cuidador yo no", "donde conocí al vigilante" -> "donde conocí al cuidador". bookskill_unarmored2 is not lost: it is plan unit 404, in B17 (385-408); a 2026-09-28 workflow run verified B17 ahead of its turn (the batches of plan units 387-404 carry that date). Its verified batch already says "cuidador" at all 8 sites, so B17's apply lands it; `git log -S` shows src's "vigilante del cementerio" untouched since the initial commit.
2. bookskill_illusion1, "unhatch whatever other plots you have to keep me from the throne" (dispute). The writer's "urde" (a dare), the upstream "aborta", the verifier's alternative "desbarata"; the verified file held "urde". Dispute review: the call-off reading. "un-" reverses "hatch", and the line is one of Antiochus's terms after he turns Potema's forgery against her ("Give me your forgery and go take a walk in the rain. ... I will be Emperor, Wolf Queen. Now go."). "urde" reverses the sense. New text: "Y luego, antes de que acabe el día, deshaz cualquier otra conspiración que hayas urdido para apartarme del trono." "deshaz ... que hayas urdido" keeps the English's reversal and "later today"; "desbarata" is said of foiling someone else's schemes; "aborta" was the plainer upstream.
3. Checked, no change: bookskill_hand to hand5 has "La mismísima Melena" and no "Mane" (DECISIONS draft 305), and "Danza de las Dos Lunas" 4 times; bookskill_illusion4 has "Cuentos y Velas" twice and no "Sebos". When B16 applies, terms/core `mane.title`'s accepted exception for bookskill_hand to hand5 goes stale and must be removed (B15 item 4).

Also queued, not in this run: bookskill_unarmored2 (404, B17) "cuidador" at 8 sites; if B17 re-extracts instead of applying its 2026-09-28 batch, the writer must not keep src's "vigilante". bookskill_illusion1's verified text has "clarísimo" (the verifier's word), which `spell` does not know: add it to spell-allow at apply.

## Books run 17 (book-bookskill_mercantile4 .. book-sc_indie, plan units 385-408)

Opus wrote and verified against `scratch/20260924-books-brief-combined.md`: 24 units, 23 extracted, 22 verified, 7 accepted, 15 corrected, 1 disputed (counted from the writer's and the verifier's batch files of 2026-10-15). bookskill_sneak5 is a 36 Lessons sermon (variety-keep) and extracts nothing. bookskill_restoration1 has no verified file: a safety classifier stopped both its writer and its verifier, so the orchestrator defers it (the 2026-09-28 copy in `tmp/batches-b17-20260928/` is not used). The dispute review patched the verified batches of sc_Indie, bookskill_mercantile4 and bookskill_mercantile5.

1. sc_Indie, "my trusty leather, my steel and, most importantly, my token hat" (dispute). W "mi fiel cuero", V "mi fiel chamarra de cuero"; the file held the writer's. Dispute review: "mi fiel armadura de cuero". The list is the adventurer's kit: armor, weapon, hat. In Tamriel leather is an armor class ("clad in leather mail", BookSkill_Block3; "belying the leather's weight", bookskill_light armor3), and Morrowind has no jacket. Bare "cuero" names a material, and in Mexico it also means an attractive person ("mi fiel cuero"). "chamarra" is a Mexican regionalism for a garment the game does not have; "chaqueta" is vulgar in Mexico. contain_corpse_Indie holds no leather item, so no record contradicts the reading.
2. "Building Commission" in A Dance in Fire (orchestrator note from both verifiers). The bookskill_mercantile4 and bookskill_mercantile5 verifiers lowered every form ("la comisión de construcción de Lord Atrius/Vanech"), citing DECISIONS 290, and asked for one series ruling. Dispute review: case follows the referent, not the English capitals. The named company takes capitals, in full or as the definite short form ("la Comisión de Lord Vanech"); an indefinite, generic or plural use stays lower case, and so may a bare "su comisión". Ch. 1's English (BookSkill_Acrobatics2) makes it a named company: "the Atrius Building Commission, the company of clerks and estate agents", "No one could imagine a world without the Commission", and the gilt letters "ATRIUS BUILDING COMMISSION BY APPOINTMENT OF HIS IMPERIAL MAJESTY". GUIDELINES Names keeps organization names capitalized ("Compañía del Imperio del Este", proper-nouns row "named company"); DECISIONS 290 covers a common noun before a dynastic name and itself keeps proper names capitalized. The series form is ch. 1 and ch. 2's "Comisión de la Construcción de Atrius". Patched: bookskill_mercantile4 "de la Comisión de la Construcción de Lord Atrius" (Lord Atrius's Building Commission), "de la Comisión de la Construcción de Lord Vanech" twice, "sus contratos de la Comisión de Lord Vanech" (Lord Vanech's Commission); bookskill_mercantile5 "Lord Atrius y su Comisión de la Construcción", "Lord Vanech y su Comisión de la Construcción", "hacia la Comisión de la Construcción de Lord Vanech" (the building). Lower case kept: "comisiones imperiales de construcción", "Las comisiones de construcción son privadas" (the English plural "The Building Commissions"), "otras comisiones de construcción menores", "su comisión". Out of run: BookSkill_Block3 (ch. 2, the record the verifier meant) needs no change; BookSkill_Acrobatics2 (ch. 1) needs none; BookSkill_Athletics2 (ch. 3, spell-nofix, by hand) "la Comisión de Construcción de Atrius" -> "la Comisión de la Construcción de Atrius". BookSkill_Marksman2 (ch. 5) "contratos en blanco de la comisión de construcción de Lord Vanech" -> "contratos en blanco de la Comisión de la Construcción de Lord Vanech": the same company and the same phrase as ch. 6, though the English writes it in lower case there. BookSkill_Acrobatics3 (ch. 4, "an Imperial building commission") stays lower case.
3. "la Voz del Pueblo" (orchestrator note). The Silvenar's byname, capitalized in all three English uses ("the Voice of the People"); no other record has it. New proper-nouns rows (orchestrator): "Voz del Pueblo" (person), and "Comisión de la Construcción" (faction, named company) for item 2.
4. Ch. 7 against ch. 6 (orchestrator note). bookskill_mercantile5 is ch. 7, in this run. Every series form the ch. 6 verifier listed already matches: funcionario, salvoconducto, Salón Prithala, khajiitas, altmer, bosmer, la Isla Summerset, "el ministro de Comercio", Provincia Imperial, tú between Scotti and Jurus, Basth and the Silvenar, usted from the courier. The only difference was the commission's case (item 2). Ch. 1's "capítulo I" follows its English "Chapter I"; ch. 3's lower-case "jagga" is in a spell-nofix record and is left.
5. bookskill_unarmored2, the Charwich-Koniinge series (checked, no change). "cuidador" at all 8 "caretaker" sites and no "vigilante" (DECISIONS 307); dateline "6 de Apogeo del Sol, 411 3E", "Mi querido Koniinge:", "Tu amigo," as the other volumes.
6. Queued items (checked, all in): bookskill_mysticism1 magic schools lower case; bookskill_sneak1 "los árboles del invierno, deshojados y fantasmales"; bookskill_speechcraft2 Potema's speech as Speechcraft1's reviewed text ("Es creencia popular que") and "con un llamado a la acción" for "a call to action"; the calq rows 385 mercantile4, 387 mystery5, 393 security2, 394 security4, 403 unarmored1 (none of src's agent passives is left; security2's "ordenados por año" is a sort key) and 407 note_peke_utchoo ("Logré llegar hasta aquí").
7. Checks: the three patched files dry-run clean (1 item would change each, 0 warnings). `spell_batch.py` over the 22 verified files finds 30 words to spell-allow at apply: Undrape (kept in English, mercantile5), Ís (sí reversed, security5), arnesiano, deslumbrarlo, disputándola, espumeantes, nubecilla, rugientes, drenador, interfértiles, arborícolas, semiacuática, troglófila, lánzame, reptilianas, montoncito, abollarte, coserle, tristón, añejarnos, catarnos, cuchicheos, contrapernos, cuchillito, recaderitos, forúnculos, niñitos, ocultarles, serrarle, pasearla.

Also queued, not in this run: bookskill_restoration1 (389), deferred; item 2's out-of-run strings, BookSkill_Athletics2 (spell-nofix, by hand) and BookSkill_Marksman2. "forúnculos" (security2) is a second spelling of "furúnculos", which run 15 put in spell-allow: unify rather than allow both.

## Books run 24 (book units 553-576; dispute review: bk_custom_armor, bk_commontongue and bk_commontongue_irano, bk_diary_sailor)

The dispute review patched the verified batches of bk_custom_armor (note only), bk_commontongue and bk_commontongue_irano. All three dry-run clean (1 item would change each, 0 warnings). `spell_batch.py` over these three and bk_diary_sailor finds 0 unknown words.

1. bk_custom_armor, the material after the colon (dispute). W lower-case running text ("30 unidades de ébano en bruto", "30 unidades de vidrio en bruto", "10 unidades de mineral de adamantio"); V the ingredient record names verbatim ("30 unidades de Ébano", "Vidrio en bruto", "Mineral de adamantio"); the file held the writer's. Dispute review: the writer's, a recommendation the owner can overrule. The English writes the materials as lower-case prose with their own words ("30 raw ebony", "21 raw glass", "10 adamantium ore"), not as item names. DECISIONS 296(2)'s item-line rule was set for bk_bartendersguide, whose English capitalizes each ingredient ("1 Part Heart of Daedra", "5 Parts Flin"). The record name would also lose a word: ingred_raw_ebony_01 is just "Ébano" (`src/Espanol - Morrowind/27_Ingredient.json`), while the English says "raw" and terms/core raw-ebony.legacy prefers "Ébano en bruto". The sibling flyer bk_fur_armor (reviewed) writes "5 pieles de oso de las nieves", and Bols Indalen's dialogue says "el ébano en bruto", "el vidrio en bruto", "el mineral de adamantio" (`src/Espanol - Tribunal/22_Dialogue/0716_armadura_de_ébano.json`, `0695_armadura_de_vidrio.json`, `0669_armadura_de_adamantio.json`). Rejected: the record names with capitals ("30 unidades de Ébano"). Armor names, checked: every item line matches its Armor record in src verbatim, izq./der. included ("Hombrera de ébano izq.", "Brazal de vidrio izq.", "Hombrera izq. de vidrio", "Brazal izq. de adamantio", "Casco integral de ébano" for ebony_closed_helm). The abbreviation is the corpus form for left/right items. Three records spell it out: glass_pauldron_right "Hombrera derecha de vidrio", and the adamantium pauldrons "Hombrera izquierda/derecha de adamantio" (`src/Espanol - Tribunal/15_Armor.json`). The book follows them as they stand. Whether to abbreviate those three (consistency) or to spell out every short one (DECISIONS 25 undoes an abbreviation where the name fits 31) is for the orchestrator; if the records change, the book's lines change in the same commit.
2. bk_commontongue and bk_commontongue_irano (dispute; one text). The English of the two is identical except the Irano paragraph ("This copy was found under the pillow on Ivulen Irano's bed..."), and the drafts differed in nearly every paragraph. Dispute review: both take bk_commontongue's verified text, bracket included; bk_commontongue_irano keeps only its own Irano paragraph and layout. "import remits" is "exenciones a la importación" in both, a recommendation the owner can overrule. The English names the issuing body: "obtaining ebony import remits from the Imperial Board of Census and Excise". An excise board collects duties, and what it can grant a merchant is a duty remitted; upstream's "descuentos" read it as duty relief too. "obtaining ... from the Board" would also fit a permit, but nothing in the text says the ebony trade needs one. "intelligence officer" is "oficial de inteligencia" in both, the irano verifier's fix and the standard term (bk_commontongue had "agente"). Rejected: "permisos de importación" (the irano writer's); and each copy keeping its own wording ("hoja suelta", "en uno u otro momento", "enumera a varias personas", "su muerte fue natural") where the English matches word for word.
3. bk_diary_sailor, "Ebonheart" (verifier's fix, confirmed). The verifier replaced upstream "Ciudad de Ébano" with "Ebonheart". It holds: "Ebonheart" is the topic id (`src/Espanol - Morrowind/31_Dialogue/3091_Ebonheart.json`) and the cell prefix ("Ebonheart, Cámaras del Gran Consejo", DECISIONS 239), with 475 uses in src. No term and no proper-nouns row name the city on its own; "Ciudad de Ébano" appears nowhere else as a decided form. Queued, not edited (strays): DialogueInfo 937525612307228695 (`src/Espanol - Tribunal/22_Dialogue/0521_TR_DBAttack.json`), 1427848482992332617 (`0654_transporte_a_Vvardenfell.json`, "Puedo enviarte directamente a la Ciudad de Ébano"), 1392327964637821771 (`0789_Asciene_Rane.json`), 654353502652722783 (`src/Espanol - Bloodmoon/24_Dialogue/0689_asuntos_del_Fuerte.json`, "las mazmorras de Ciudad de Ébano"). The fifth hit is bk_diary_sailor itself, which this batch fixes.
4. Seen, not changed: the two armor flyers price in gold differently. bk_fur_armor's verified text says "y 6000 monedas de oro"; bk_custom_armor says "y 24 500 de oro". The English for both is "N gold". The orchestrator may want one form.
