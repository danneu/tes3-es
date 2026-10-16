# Full read of the voiced lines (2026-10-16)

Read-only. Nothing in src/ was edited and nothing was committed. This
follows the sample audit (scratch/20261016-voice-sample-audit.md). Every
voiced text that the 300-text sample did not cover has now been read
once. The count below is a count from that read, not an estimate. Each
no-clip text had one reader, so a few errors may still hide there. The
clip texts had two readers.

## Result in one paragraph

Readers covered all 3,489 voiced texts left after the sample: 153 clip
texts and 3,336 no-clip texts. With the sample, that is all 3,789 texts.
They raised 19 meaning errors, and 10 of those held up on checking. Add
the sample's 3 (E1-E3) and the voiced population has 13 known meaning
errors.

- (a) 12 errors have no Spanish clip that depends on the text. Fixing
  them makes nothing stale.
- (b) 1 error has a clip: the sample's E1, Hlo_NM019. The full read
  found no new error in the 153 clip texts. Two independent readers
  read those texts and agreed.

Five of the 10 new errors sit in script Say lines, which carry the long
speeches. The other 5 are barks and greetings:
- a Flee line that drops an accusation;
- a greeting where "business" became «asuntos»;
- three lines where the Spanish gives a female speaker a masculine
  word.

Counted by text, the 13 errors are 0.34 per 100 texts. The sample
estimated 0.9 (range 0.2-3.0), which projected about 33. No error line
is keep-listed. One more line, N00/171, is left to the owner.

## Method

- Data: `just align` on 2026-10-16 (45,045 fields, the same as the
  sample). `vpop.py` was re-run into
  /private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/vfull/pop/
  and gave the same population as the sample: 6,250 lines, 3,789 texts,
  244 lines with a clip.
- Unread texts: every text whose (English, Spanish) pair is not one of
  the 300 sample pairs. Script:
  /private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/vfull/fchunk.py.
  - Clip texts come first.
  - Within each group, texts are sorted by plugin, topic and English, so
    near-twins sit side by side.
  - Items are numbered 1-3489 across all chunks and cited as
    `<chunk>/<item>`. These numbers do not match the sample's items.
  - Chunks C00-C01 hold the clip texts and N00-N32 the no-clip texts,
    about 100 each. They are in `chunks/`, with `index.tsv`.
- Reading:
  - 35 Opus readers, one per chunk, used the sample's brief and voice
    addendum. The task file `reader-task.md` adds a few overrides: full
    read, results in `vfull/results/`, nothing that writes tmp/.
  - A 36th Opus reader (CX) read all 153 clip texts again,
    independently. CX found no meaning error, matching C00 and C01. CX
    also raised the same MINOR items, plus one more.
- Checking: the orchestrator checked every reported MEANING ERROR
  against `just ctx`, or the script text in src/ and tmp/en for Say
  lines.
  - Each span was counted with `rg -c -F` across src/.
  - Each copy's sound path was looked up in voice/provenance.json.
  - Freshness comes from `just voice-stale --out vfull/stale.tsv`, run
    today. It lists 6 stale clips, the same 6 the sample audit listed.
  - Each copy was checked against spell-nofix.txt and variety-keep.txt
    as `Type:id`, case-insensitive.
  - Script: `vfull/check.py` with `vfull/errors.json`.

## Counts

| Group | Texts | Lines | EN words | Read by |
|---|---|---|---|---|
| Clip, read now | 153 | 364 | 847 | C00, C01 and again by CX |
| No clip, read now | 3,336 | 5,351 | 24,501 | N00-N32 |
| Sample, read earlier | 300 | 535 | 2,028 | V0-V2, VC |
| All voiced | 3,789 | 6,250 | 27,376 | |

| Errors | Raised by readers | Confirmed | Rejected or demoted |
|---|---|---|---|
| Full read, clip | 0 | 0 | 0 |
| Full read, no clip | 19 | 10 | 9 (one goes to the owner) |
| Sample (E1-E3) | 3 | 3 | 0 |
| All | 22 | 13 | 9 |

- Readers raised 137 MINOR items in the full read, by their own
  counts. Three of CX's 4 repeat C00 or C01.
- Confirmed meaning errors by text: 13 / 3,789 = 0.34 per 100 texts.
- By voiced line: 14 wrong lines out of 6,250, or 0.22 per 100 lines.
  The 14 lines are E1-E3, 7 single-copy texts and N32/3478's 2 copies,
  plus N11/1273 and N13/1552. Those two count once each, because only
  the female copy is wrong.

## Meaning errors

### (a) No clip depends on the text

#### E2 (sample item 186). DialogueInfo 15335240891496512603 (Morrowind, Hello, Nord male)

- File: src/Espanol - Morrowind/31_Dialogue/3549_Hello.json
- EN: "You're on your honor. Don't press your luck."
- Span: «El honor es tuyo» (rg -c -F across src/: 1)
- Proposed: «Confío en tu honor». Keep «suerte»; it is a protected topic.
- Why: the line is a warning that trusts the player to behave. The
  Spanish makes it a courtesy.
- Copies: 1. Sound vo\n\m\Hlo_NM060.mp3, no clip. Not keep-listed.

#### E3 (sample item 273). Script TribEnd (Tribunal, Azura's ending speech)

- File: src/Espanol - Tribunal/04_Script.json
- EN: "These gods lived with the burden of a power no mortal was meant to
  possess."
- Span: «un poder que ningún mortal puede poseer» (rg -c: 1)
- Proposed: «un poder que ningún mortal estaba destinado a poseer»
- Why: "was meant to" says what should be. "Puede" says what is
  possible, but the three gods were mortals who did hold the power.
- Copies: 1. Sound Vo\Misc\tr_azuraend2.mp3, no clip. Not keep-listed.

#### N00/177. Script DaedraMolagBal (Morrowind, Molag Bal's quest speech)

- File: src/Espanol - Morrowind/08_Script.json
- EN: "He was spawned a creature of terror!"
- Span: «Ha creado una criatura espantosa» (rg -c: 1)
- Proposed: «Fue engendrado para ser una criatura del terror»
- Why: the English says Menta Na himself was spawned as a creature of
  terror. The Spanish says he made one. Both the subject and the action
  are wrong, and the next sentence, "His role is to sow fear", is about
  Menta Na.
- Copies: 1. Sound Vo\Misc\DA_MolagBalIntro2.wav, no clip. Not
  keep-listed.

#### N00/186. Script DaedraSheogorath (Morrowind, Sheogorath's quest speech)

- File: src/Espanol - Morrowind/08_Script.json
- EN: "Use the Fork wisely, mortal. Few have wielded it who have not come
  away changed. Use the Fork to strike a deathblow ..."
- Spans:
  - «Usa la Horca sabiamente, mortal. Pocos la han» (rg -c: 1) becomes
    «Usa el Tenedor sabiamente, mortal. Pocos lo han».
  - «Usa la Horca para» (rg -c: 1) becomes «Usa el Tenedor para».
- Why: DECISIONS 156 settles the item as «Tenedor de la horripilación»
  and says a horca is a pitchfork or gallows. The same line later calls
  the item «Tenedor», so «Horca» names a different object. It is a
  leftover from before the rename.
- Fix in the same edit: «devuélveme la Tenedor» in this line, and «la
  Tenedor» in items 156 and 195 (three copies of the wrong article in
  08_Script.json; listed as MINOR).
- Copies: 1. Sound Vo\Misc\DA_SheogorathIntro2.wav, no clip. Not
  keep-listed.

#### N02/400. DialogueInfo 6323218861113626602 (Morrowind, Flee, Nord male)

- File: src/Espanol - Morrowind/31_Dialogue/3626_Flee.json
- EN: "You fight unfair, this bout is over."
- Span: «Esto no está igualado» (rg -c: 1)
- Proposed: «Peleas sucio». The full line becomes «Peleas sucio, la
  contienda ha terminado.»
- Why: the English accuses the player of cheating. The Spanish only
  says the fight is uneven, which reads as an admission of being
  outmatched. The female twin, 112987271317715653, already says «Peleas
  sucio; este combate se acabó.»
- Copies: 1. Sound vo\n\m\Fle_NM003.mp3, no clip. Not keep-listed.

#### N11/1273. DialogueInfo 80341682443658297 (Morrowind, Hello, Khajiit female)

- File: src/Espanol - Morrowind/31_Dialogue/3549_Hello.json
- EN: "Khajiit is not a healer."
- Span: «Khajiita no es un sanador». rg -c gives 2: the male copy
  1044618151954712900 has the same text and is correct.
- Proposed: «Khajiita no es una sanadora», on the female record only.
- Why: the speaker means herself, and the voice bank and filter are
  female. This is wrong gender for the speaker, which the addendum
  counts as an error.
- Note: `just ctx` lists «sanador» as a protected topic. «sanadora»
  still contains it. Run `just lint` and `just links` after the fix.
- Copies: the text has 2 copies, and only the female one is wrong.
  Sounds vo\k\f\Hlo_KF048.mp3 and vo\k\m\Hlo_KM048.mp3, neither has a
  clip. Not keep-listed.

#### N13/1552. DialogueInfo 1236628697264093373 (Morrowind, Hello, Argonian female)

- File: src/Espanol - Morrowind/31_Dialogue/3549_Hello.json
- EN: "Summoned by another, questions again."
- Span: «Llamado por otro, preguntas otra vez». rg -c gives 2: the male
  copy 165493577107513260 has the same text and is correct.
- Proposed: «Llamada por otro, preguntas otra vez.», on the female
  record only. The reader proposed «Me llama otro, preguntas otra
  vez.» for both copies, which also works. Keep «preguntas»; it is a
  protected topic.
- Why: the speaker describes herself with a masculine participle.
- Copies: the text has 2 copies, and only the female one is wrong.
  Sounds vo\a\f\Hlo_AF058.mp3 and vo\a\m\Hlo_AM058.mp3, no clips. Not
  keep-listed.

#### N24/2678. Script playScript (Tribunal, the performers' play, Anara's line)

- File: src/Espanol - Tribunal/04_Script.json
- EN: "More than a fortnight ago."
- Span: «Hace más de cuatro noches» (rg -c across src/: 1)
- Proposed: «Hace más de dos semanas»
- Why: a fortnight is two weeks, not four nights. It is a wrong
  quantity. The play's book text is a separate record that does not
  have this span.
- Copies: 1. Sound vo\misc\ms_performers5.mp3, no clip. Not
  keep-listed.

#### N28/3014. DialogueInfo 30238241231299129790 (Tribunal, Hello, Imperial female, Mournhold)

- File: src/Espanol - Tribunal/22_Dialogue/0876_Hello.json
- EN: "What's good for the Empire is good for business, citizen."
- Span: «bueno para los asuntos» (rg -c across src/: 1)
- Proposed: «bueno para los negocios»
- Why: "good for business" means good for trade. «asuntos» means
  affairs or matters, so the commercial sense is lost. The twin
  10735295381060221387 (Catia Sosia) already says «negocios».
- About the topic: «asuntos» is Tribunal's topic id for "business"
  (src/Espanol - Tribunal/22_Dialogue/0848_asuntos.json), so `just ctx`
  lists it as protected. The reader first dropped the error for that
  reason. But the flag only means the word is present: the twin has no
  such flag. Voiced Hello lines show only as subtitles, so the link
  does nothing here.
- Copies: 1. Sound vo\i\f\tHlo_IF092.mp3, no clip. Not keep-listed.

#### N29/3098. Script WolfDoorScript (Bloodmoon)

- File: src/Espanol - Bloodmoon/05_Script.json
- EN: "A booming voice calls out."
- Span: «Una voz en auge» (rg -c: 1)
- Proposed: «Una voz atronadora». The full line becomes «Una voz
  atronadora resuena.»
- Why: "en auge" means thriving, as in a booming economy. It is the
  wrong sense of "booming", which here means loud.
- Copies: 1. Sound vo\misc\wolfdoor.mp3, no clip. Not keep-listed.

#### N29/3099. Script hircine1Script (Bloodmoon, Hircine's welcome)

- File: src/Espanol - Bloodmoon/05_Script.json
- EN: "You have proven yourself a worthy hunter, and so you have been
  given this honor."
- Span: «de valía en la casa» (rg -c: 1), in «Has probado ser de valía
  en la casa y por eso».
- Proposed: «Has demostrado ser un cazador digno y por eso», so «de
  valía en la casa» is replaced as part of that phrase.
- Why: «casa» is a typo for «caza», so the line praises the player's
  worth "in the house". "Hunter" is lost.
- Copies: 1. Sound Vo\Misc\bm_wildhunt1.wav, no clip. Not keep-listed.
- Also in this line (MINOR): "and you are the last" is dropped.

#### N32/3478. DialogueInfo 28101294053248424393 and 22291988676145012 (Bloodmoon, Idle, Imperial female, Thirsk)

- File: src/Espanol - Bloodmoon/24_Dialogue/0839_Idle.json
- EN: "Who IS that guy? Better look busy....."
- Span: «Más vale parecer ocupado» (rg -c: 2, one per copy; both copies
  are female)
- Proposed: «Más vale parecer ocupada»
- Why: the speaker means herself, and the filter says sex Female. The
  twins 11053179201883929148, 12825154113244621166 and
  299701925425058534 already say «ocupada».
- Note: `just ctx` lists «ocupado» as a protected topic. The female
  twins that already read «ocupada» show the form is accepted, but check
  `just lint` after the fix.
- Copies: 2, both with sound vo\i\f\bIdl_IF009.mp3. No clip. Not
  keep-listed.

### (b) A clip depends on the text

#### E1 (sample item 68). DialogueInfo 295937765471428980 (Morrowind, Hello, Nord male, bounty >= 100)

- File: src/Espanol - Morrowind/31_Dialogue/3549_Hello.json
- EN: "They should hang the lot of you."
- Span: «Deberían colgarte» (rg -c: 1)
- Proposed: «Deberían colgarlos a todos ustedes». The twin
  64262202887432566 already reads that way.
- Why: "the lot of you" is the whole group of criminals. The Spanish
  narrows the threat to the player.
- Clip: n/m/Hlo_NM019.mp3, tool elevenlabs. It is fresh today: not in
  `just voice-stale`. The fix makes it stale.
- Not keep-listed.

The full read found no new meaning error in the 153 clip texts. Two
readers read each of them (C00 or C01, and CX).

## For the owner (not counted)

### N00/171. Script CavernIncarnateDoor (Morrowind)

- File: src/Espanol - Morrowind/08_Script.json
- EN: "In the dawn hour under Azura's Star, the door is opened."
- Span: «En las horas del crepúsculo» (rg -c: 1)
- The script has two branches, 6-8 AM and 6-8 PM. Both play the same
  sound, vo\misc\A2-6_cave_open.mp3, and in English both say "dawn".
  The Spanish says dawn («aurora») in the morning branch and dusk
  («crepúsculo») in the evening branch.
- That fixes the developer's slip for the time of day, but the subtitle
  no longer matches the English audio.
- No clip yet. Not keep-listed.
- The limit: provenance is keyed by sound path, so this one path can
  hold only one Spanish clip with one text. While the two branches show
  different Spanish, any clip made for the path will mismatch one of
  them.
- Choice, given that limit:
  - «aurora» in both branches, as the English and the recording say.
    This is the rejected option.
  - One wording that fits both times. Azura is the goddess of dawn and
    dusk; for example «En la hora del alba o del ocaso, bajo la Estrella
    de Azura, la puerta se abre.» This is the recommendation: it keeps
    the evening branch true, and one clip can serve both.
- Leaving «crepúsculo» in only the evening branch is fine while there is
  no clip. It stops working once a clip is made.

## Rejected or demoted reader errors

- N00/186 «cerca de la ermita» for "near the hermit": demoted to MINOR.
  A hermitage is the hermit's dwelling, so it points to the same place.
  «cerca del ermitaño» is closer.
- N12/1435 40931191443612796 and its twin: «Nuestro parentesco ha
  terminado» for "Our kinship is over" (expelled faction member).
  Demoted to MINOR. «parentesco» can be figurative, as "kinship" is. The
  reader was not sure either. «hermandad» would read better.
- N13/1476 26946232393233012688 and its twin: «Cuenta tus palabras» for
  "Say your words". Demoted to MINOR. It is a clumsy calque, but it
  still invites the player to speak; the next line has «Cuenta tus
  asuntos».
- N24/2674 Sotha_Alma: «Por ahora, estás frente al único dios
  verdadero» for "For now, you face the one true god". Demoted to MINOR.
  The English comma allows "for the time being", so the Spanish is a
  fair reading. «Porque ahora» would make the boast sharper. The text
  occurs in two Say branches.
- N24/2677 almaScript: «noble servidor» for "my loyal servant". Demoted
  to MINOR. It is a courtesy form of address, and «mi leal servidor» is
  closer.
- N25/2758 225341775161843812: «Los dioses te conceden justicia» for the
  blessing "Gods grant you justice". Demoted to MINOR. It has the same
  benevolent greeting job, and N27/2964 «Los Nueve te conceden
  sabiduría» has the same pattern. «Que los dioses te concedan» is
  better for both. Twin N25/2759 already uses it.
- N31/3364 13529119862776729388 and N31/3366 224433173150597081 (with
  2647285141976826536 and 3731325992043321718): «frótalos / untarlos»
  (plural) for "rub a little bear grease on it". Demoted to MINOR. The
  referent of "it" is not stated, and the Spanish read it as the teeth
  in the neighbouring line. «Parecerán nuevos» for "good as new" is
  slightly off. The twin 292333176853963320 has «frótalo ... Quedará
  como nuevo».

## MINOR (brief, not counted)

Small slips, most worth a sweep. Ids are the first copy.

- Gender and number:
  - N04/619 1253415356490618395: «¿Necesitas un sirviente?», said by a
    female slave. The text is shared with a male twin.
  - N05/665 970815823134058024: «a otra a la que molestar» (the male
    twin has «a otro al que»).
  - N21/2359: «comparado» should be «comparadas».
  - N03/510 2545016494536627392: «¡Descansen!.» is said to one player.
    Make it «¡Descansa!».
- Register: N21/2342, 2344, 2346 and 2348 use usted to the player; the
  twin 2343 uses tú. N25/2682 has «ofreceros».
- Item name: «la Tenedor de la horripilación» appears 3 times in
  08_Script.json (N00/156, 186, 195). N00/199 «del Navaja» should be
  «de la Navaja».
- Capitals and accents:
  - «, Estoy ocupado» has a capital after a comma in several Hello
    lines (N11/1361, 1364, 1366; N12/1369, 1373, 1376, 1378; sample item
    106).
  - N15/1733 «Agh. realmente» needs a capital R.
  - Missing accents: N10/1181, N10/1185, N13/1495, N13/1503,
    N16/1871 «¿Que ocurrió?», N26/2792 «estas», N32/3471 «Que vida».
  - Wrong accents: N00/168, 193 and 204 (cual, Como, el); N04/576 «dí
    algo» should be «di algo».
- Wrong word:
  - N15/1699-1713: 8 High Elf female copies say «¿A qué debo el honor?»
    for "the pleasure"; the male twins say «el placer».
  - N07/943 «para mí» should be «por mí».
  - N08/969-970 «decir» for "I can already tell" should be «Ya veo
    que».
  - N09/1083 «sería mejor si te vas» should be «sería mejor que te
    fueras».
  - N18/2030 «¿Dónde te gustaría ir?» should be «¿Adónde ...?».
  - N18/2037-2038 need the subjunctive «te haya dado».
  - N19/2149 «deberías de probar» should be «podrías intentar» (the
    twin has it).
  - N21/2301 «debería de querer».
  - N00/201 «con ansiedad» should be «con ansias».
- Calques:
  - N13/1474 «Cuenta tus asuntos».
  - N13/1554 «Al sol y caliente».
  - N16/1796 «Compartimos la misma compañía».
  - N20/2197 «bailar junto al fuego» for "play with fire".
  - N26/2838 «Bien por mí».
  - N26/2832 «En fe, escucho».
  - N08/1058 «libremente».
  - N07/957 «Estoy bendecido por estar a tu servicio».
  - N01/270 «Juego con ventaja».
- Sounds and tone:
  - C00/62 «[¡Jaaggghh!]» for "[Hisss!]".
  - C01/98 and C01/100, and N11/1337: «alimaña» for "pest".
  - C01/151 «Mi señoría» should be «Mi señor». It is in a clip text,
    and the speaker's Greeting has it too.
  - N02/406 «aullido» for "yelp".
  - N06/813 «Grrrrr.» for "Groan."
  - N06/844 «Sin rodeos.» for "Head on.".
- Dropped or added details:
  - N03/462 has the wrong tense.
  - N07/892 adds «, rápido».
  - N22/2476 drops "too".
  - N23/2541 adds "far".
  - N23/2553 «Eso mismo le dije.» changes the sense of "So I said".
  - N28/3050 «nada sobre él» should be "nothing from him".
  - N30/3264-3265 «la patada» for "the kicking".
  - N30/3268 drops the «y».
  - N29/3099 drops "you are the last".
  - N00/173, 177, 184 and 206 have small losses in the Daedra
    speeches.
- Earlier sample MINORs (sample audit) still stand.

Per-chunk detail, with spans and rg counts, is in
/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/vfull/results/
(C00, C01, CX, N00-N32).

## Side notes

- `just voice-stale` still lists the same 6 stale clips as the sample
  audit. None of them is an error text.
- None of the 32 manual CharGen clips sits on an error. They carry no
  `text` in provenance, so `just voice-stale` could not flag them.
- None of the error lines is keep-listed. The population already
  excludes keep-listed DialogueInfo. Each error copy, Say lines
  included, was also checked against both files by `Type:id`.
- Readers checked that the self-describing words in the barks match the
  voice bank's sex. Three do not, and they are counted above (N11/1273,
  N13/1552, N32/3478). One borderline case is under MINOR: N04/619 «un
  sirviente», a female slave offering service, which may be generic.
