# Sample audit: the meaning-error rate in the voiced lines (2026-10-16)

Read-only. Nothing in src/ was edited. Purpose: to estimate how many
meaning errors remain in the voiced lines that the regular-text audit
(scratch/20261016-sample-audit.md, DECISIONS 340) left out, and how many
of them sit under a generated Spanish clip (voice/provenance.json), where
a fix makes the clip stale.

## Result in one paragraph

Readers checked 300 distinct voiced texts (535 voiced lines, 2,028
English words), English against Spanish. They found three meaning
errors: a Nord bounty greeting that narrows "hang the lot of you" to the
player alone, a Nord greeting that turns the warning "You're on your
honor" into a courtesy («El honor es tuyo»), and Azura's Tribunal ending
speech, where "no mortal was meant to possess" became "no mortal can
possess". One of the three, the bounty greeting, has a current generated
Spanish clip. Weighted by group, the rate is about 0.5 errors per 100
voiced lines (approx. 95% 0.14-1.75), or 0.9 per 100 distinct texts
(approx. 95% 0.2-3.0). That projects to about 33 wrong lines in the
6,250 voiced lines, which is also about 33 of the 3,789 distinct texts
(approx. 95% range 9-112). Every sampled error has one voiced copy,
which is why the two counts agree. About 4 of the 33 (upper bound about
19) would sit under a generated clip. The weighted rate per English word
(about 1.3 per 1000) is higher than in the regular dialogue (0.08 per
1000). It rests on three errors in only 2,028 words.

## Method

- Data: `just align` on 2026-10-16 (45,045 fields). The English for
  DialogueInfo comes from tmp/aligned.tsv by (id, topic). The English for
  script Say lines comes from the same script id in tmp/en/<plugin>.json,
  matched by sound path. The Spanish, dialogue type and sound_path come
  straight from src/ JSON.
- Population (unit = one voiced line):
  - DialogueInfo of dialogue_type Voice, or with a sound_path. All 6,072
    such lines turned out to be type Voice (Hello 4,032, Idle 857, Attack
    486, Hit 433, Flee 132, Thief 100, Intruder 31, Alarm 1).
  - Script Say lines with a sound path, parsed as
    scripts/voice_ui/catalog.py#parse_say_lines does it: 178 lines.
  - Excluded: 3 keep-listed lines and 5 with empty text. No line lacked
    its English.
  - 6,250 lines, 27,376 English words.
- Deduplication: lines with the identical English+Spanish pair were
  merged into one text. That gives 3,789 texts, and each one keeps all
  its copies. The plugin of a text is the plugin of its first copy, in
  the order Morrowind, Tribunal, Bloodmoon.
- Clip: a text is "clip" when some copy's sound path has a Spanish clip
  in voice/provenance.json made with tool elevenlabs (211) or manual (32
  CharGen clips). Clips marked "none" (no speech) do not count. 244
  lines have a clip, in 213 texts. Tribunal has no clip texts.
- Sample: seed 20261016, Python `random.Random`. Each stratum is sorted
  by (English, Spanish) and then sampled.
  - The clip group was oversampled: 60 texts, about 28% of 213, because
    errors there cost a clip.
  - The no-clip group got the other 240 texts, about 7% of 3,576.
  - Within each group the texts were split in proportion to plugin size.
  - So each group pools on its own. The overall rate weights the two
    groups by their population texts. It does not pool all 300.
- Reading:
  - Three Opus readers (V0-V2, 100 texts each) used the earlier audit's
    brief plus an addendum for barks.
  - Each item header listed every copy's id, topic, plugin, file and
    sound path, the voice bank it decodes to (race and sex), and the
    clip flag. That let readers check gender agreement in
    self-referential barks.
  - The addendum's calibration: a bark that does the same job in other
    words is OK. It is an error only when it states a different fact,
    target, person or mood.
- Recall check: a fourth Opus reader (VC) read the 60 clip texts again,
  independently.
  - Both readers found the one clip error (item 68).
  - On MINOR items they did not overlap. VC alone raised item 49, which
    V0 had judged OK.
- The orchestrator re-checked every MEANING ERROR against `just ctx`, or
  the script for the Say line. Each span was confirmed with `rg -c -F`
  across src/.
- Scripts are in
  /private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/vsample/:
  vpop.py (population and sample), vchunk.py (reading chunks) and
  vrates.py (rates).
  - Run: `python3 vpop.py /Users/dan/Code/tes3-es <outdir> 20261016 60`,
    then `python3 vchunk.py <outdir>`, then
    `python3 vrates.py <outdir> '[68, 186, 273]'`.
  - The output folder `out/` holds meta.json, sample.json,
    population.json, ids.txt, the chunks V0-V2 and VC, brief-voice.md,
    and results-*.md for each reader.

## Rates

Errors per 100 texts use a Wilson 95% interval. Errors per 1000 English
words use an exact Poisson 95% upper bound. "Projected wrong lines" is a
ratio estimate: the voiced copies of the wrong sampled texts, divided by
the texts sampled, times the stratum's texts.

| Stratum | Sample texts | Sample lines | Sample EN words | Errors | per 100 texts (95% CI) | per 1000 words (95% upper) | Pop. texts | Pop. lines | Pop. EN words | Projected wrong texts (upper) | Projected wrong lines |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Morrowind, clip | 52 | 111 | 252 | 1 | 1.9 (0.3-10.1) | 3.97 (<= 22.1) | 186 | 405 | 944 | 4 (<= 19) | 4 |
| Bloodmoon, clip | 8 | 25 | 77 | 0 | 0.0 (0.0-32.4) | 0.00 (<= 47.9) | 27 | 95 | 232 | 0 (<= 9) | 0 |
| Morrowind, no clip | 181 | 305 | 1,167 | 1 | 0.6 (0.1-3.1) | 0.86 (<= 4.8) | 2,697 | 4,241 | 17,993 | 15 (<= 83) | 15 |
| Tribunal, no clip | 31 | 42 | 278 | 1 | 3.2 (0.6-16.2) | 3.60 (<= 20.0) | 459 | 689 | 3,712 | 15 (<= 74) | 15 |
| Bloodmoon, no clip | 28 | 52 | 254 | 0 | 0.0 (0.0-12.1) | 0.00 (<= 14.5) | 420 | 820 | 4,495 | 0 (<= 51) | 0 |
| All clip | 60 | 136 | 329 | 1 | 1.7 (0.3-8.9) | 3.04 (<= 16.9) | 213 | 500 | 1,176 | 4 (<= 19) | 4 |
| All no clip | 240 | 399 | 1,699 | 2 | 0.8 (0.2-3.0) | 1.18 (<= 4.3) | 3,576 | 5,750 | 26,200 | 30 (<= 107) | 30 |
| All, weighted | 300 | 535 | 2,028 | 3 | 0.88 (approx. 0.23-2.95) | about 1.3 | 3,789 | 6,250 | 27,376 | 33 (approx. <= 112) | 33 |

Per 100 voiced lines: wrong lines among the sampled lines, Wilson 95%.

| Stratum | Wrong lines / sampled lines | per 100 lines (95% CI) |
|---|---|---|
| Morrowind, clip | 1 / 111 | 0.90 (0.16-4.93) |
| Bloodmoon, clip | 0 / 25 | 0.00 (0.00-13.3) |
| Morrowind, no clip | 1 / 305 | 0.33 (0.06-1.83) |
| Tribunal, no clip | 1 / 42 | 2.38 (0.42-12.3) |
| Bloodmoon, no clip | 0 / 52 | 0.00 (0.00-6.88) |
| All clip | 1 / 136 | 0.74 (0.13-4.05) |
| All no clip | 2 / 399 | 0.50 (0.14-1.81) |
| All, weighted by group lines | 3 / 535 | 0.52 (approx. 0.14-1.75) |

The line interval is approximate. It treats the sampled texts' copies as
a cluster sample, and it assumes the wrong texts have few copies, like
the three sampled ones. A wrong Attack bark shared by 8 voices would
push the line count up.

- "Pop. lines" for the clip strata counts every copy of a clip text (500).
  Only 244 of those lines have their own clip; the rest share the text
  with a line that does.
- The overall interval combines the two groups' Wilson bounds, weighted
  by group size. It is approximate.
- The plugin rows are too small to compare plugins. Read only the group
  rows and the weighted row.
- The rate per word is loose because the sample has only 2,028 English
  words. Voiced lines are short: about 7 words a text.
- Compared with the regular dialogue: about 0.5 against 0.25 errors per
  100 lines, and about 1.3 against 0.08 per 1000 words (weighted by
  group). The intervals overlap at the line level. This suggests the voice text, which pass
  6 skipped (DECISIONS 311), has a denser error rate per word. It does
  not prove it.

Minor rate: 11 distinct MINOR items in 300 texts, about 3.7 per 100.
The regular dialogue had about 2.75 per 100 lines.

## Meaning errors

### E1. DialogueInfo 295937765471428980 (Morrowind, Hello, Nord male, bounty >= 100). Item 68, found by V0 and VC.

- File: src/Espanol - Morrowind/31_Dialogue/3549_Hello.json
- EN: "They should hang the lot of you."
- Current: «Deberían colgarte.» (rg -c -F «Deberían colgarte» across src/:
  1).
- Proposed: «Deberían colgarlos a todos ustedes.»
- Why: "the lot of you" is the whole group of criminals. The filter is a
  bounty of 100 or more, and the next line reads "You bloody thieves
  are all the same". The Spanish narrows the threat to the player.
- Twin: 64262202887432566, the same English with sound vo\n\m\Hlo_NM092,
  already reads «Deberían colgarlos a todos ustedes.». The fix makes the
  twins agree.
- Copies: 1 voiced copy of this exact pair. No other record has the
  span.
- Clip: yes. n/m/Hlo_NM019.mp3 (elevenlabs, voice "Nord, male (aggro)",
  promoted 2026-09-11). The provenance text «Deberían colgarte.» matches
  the current record under normalize_voice_text, so the clip is current
  now. The fix makes it stale, and `just voice-stale` will list it. No
  other record uses that sound path (rg -i across src/ also matches
  Bloodmoon's bHlo_NM019, which is a different clip). The twin's clip, Hlo_NM092, has no
  provenance entry and no Spanish clip.

### E2. DialogueInfo 15335240891496512603 (Morrowind, Hello, Nord male, disposition >= 40). Item 186, found by V1.

- File: src/Espanol - Morrowind/31_Dialogue/3549_Hello.json
- EN: "You're on your honor. Don't press your luck."
- Current span: «El honor es tuyo. No pongas» (rg -c -F «El honor es
  tuyo» across src/: 1).
- Proposed: «Confío en tu honor. No pongas».
- Why: "on your honor" means the speaker trusts the player to behave,
  and it is a warning. «El honor es tuyo» means "the honor is yours", a
  courtesy.
- Keep «suerte» in the rest of the line: `just ctx` lists it as a
  protected topic.
- Copies: 1 voiced copy. Sound vo\n\m\Hlo_NM060.mp3. There is no Spanish
  clip, so the fix makes nothing stale.

### E3. Script TribEnd, Say line (Tribunal, Azura's ending speech). Item 273, found by V2.

- File: src/Espanol - Tribunal/04_Script.json
- EN: "These gods lived with the burden of a power no mortal was meant to
  possess."
- Current span: «un poder que ningún mortal puede poseer» (rg -c -F
  across src/: 1).
- Proposed: «un poder que ningún mortal estaba destinado a poseer». The
  reader proposed «... debía poseer», which is shorter but can also read
  "had to".
- Why: "was meant to" says what should be, not what is possible. The
  Spanish says no mortal can hold the power, but the three gods were
  mortals who held it.
- Copies: 1. Sound Vo\Misc\tr_azuraend2.mp3. There is no Spanish clip, so
  the fix makes nothing stale.
- This is a Script record. The fix edits the Say string inside the
  script text, and the same line has a MINOR item (below).

## MINOR items (not counted)

- 24, 2890483071515014748 and 2 copies: «¿Quieres notar mi músculo?».
  The verb is an odd calque of "feel"; «tocar» would be better.
- 32, 1256984149712316: «y acabó con su banquete» drops "evil".
- 49, 30675246332261031515 and 2 copies, clip: «Ahora muere» turns the
  statement "Now you die" into a command. «Ahora morirás» is closer.
  Only VC raised this; V0 judged it OK.
- 106, 2766225344273134841: «nórdico, Estoy ocupado» has a capital
  letter after a comma.
- 128, 36620582848330648: «No quiero hacer nada contigo» means "I don't
  want to do anything with you". «No quiero tener nada que ver contigo»
  is closer. The span occurs 8 times in the file (voice twins).
- 168, 3054886221930321959: «Es un gran honor» turns "rare" into
  "great".
- 180, 18618131371173812684: «feliz por conocerte» should be «de
  conocerte».
- 255, 154271092233383129: «Continúa, forastero.» "Go ahead" invites
  the player to speak; «Adelante» fits better.
- 271, Script Sotha_Alma: «¡Serías mi gran mártir!» loses "greatest";
  «mi mayor mártir».
- 273, Script TribEnd: «su muerte no fue un pequeño alivio» copies "no
  small relief" word for word and can read as "no relief"; «fue un gran
  alivio».
- 289, 548912703529910651: «Ya debería estar aquí...» has no subject,
  so it could mean "I"; «Él ya debería estar aquí...».

## Side observation

`just voice-stale` reports 6 clips already stale (bIdl_AM005,
Hlo_AM017, Hlo_AM022, Hlo_AM019, Hlo_NM022, Hlo_AF017): their record
text changed after generation. One of them, bIdl_AM005, is sample item
5, and its current text read as OK. The 32 manual CharGen clips have no
`text` in provenance, so `just voice-stale` can never flag them after a
text fix. No sampled error landed on one.

## What this says about a full read

- The whole voiced population is only 27,376 English words in 3,789
  distinct texts. That is less than the 33,353 words of the 40 books
  that the regular-text audit read.
- A full read is about 13 times the words read here. The 3,489 unread
  texts would make about 35 chunks of 100 texts, or fewer with larger
  chunks, since each chunk here took a reader only about a minute.
- It would replace an estimate of about 33 errors (range 9-112) with a
  count, and fix them.
- The 213 clip texts (1,176 words) could be read first, so every
  clip-costing fix is known before any clip is regenerated.
- Two of the three errors are Hello greetings and one is a script
  speech. One of the 15 sampled Say texts was wrong, and Say lines are
  long. Three errors are too few to say more about where the rest sit.

## Sample ids

The full list (item, stratum, kind, first id, copies) is in
/private/tmp/claude-503/-Users-dan-Code-tes3-es/e0928a1c-a783-4551-87cc-5f5ee689d29a/scratchpad/vsample/out/ids.txt;
sample.json in the same folder has every copy.
