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
