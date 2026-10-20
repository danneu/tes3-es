# T58 research: splitting player-gendered lines by PC sex

Read-only research for owner decision Q13 (2026-09-23): a Spanish line that
genders the player and plays for both sexes gets a female twin carrying a PC
Sex filter, the existing line stays for males, the pairs are listed, and a
lint keeps the two halves in step. Nothing under `src/` or any tracked file
was touched. Helpers: `scratch/20260923-t58-candidates.py` (inventory),
`scratch/20260923-t58-order.py` (load-order replay), `scratch/20260923-t58-lookup.py`
(English lookups). Outputs: `scratch/20260923-t58-candidates.tsv`,
`scratch/20260923-t58-unsplittable.tsv`, `scratch/20260923-t58-order.txt`.

OpenMW evidence is from `references/openmw` at
f4bec41444214a7903bebd178389ca22ca13f646 (tag openmw-0.51.0, "stable").

## 1. Engine facts

### The PC Sex filter

- Encoding. An INFO condition is an SCVR string plus a value (INTV/FLTV).
  `rule[0]` is the slot digit, `rule[1] == '1'` means "function", `rule[2..3]`
  is the two-digit function number, `rule[4]` the comparison
  (components/esm3/dialoguecondition.cpp:13-52, 118-128). The function enum
  puts `Function_PcGender` at index 38 (components/esm3/dialoguecondition.hpp:20 `Function_FacReactionLowest = 0`
  to :58 `Function_PcGender`), so the raw SCVR is
  `"<slot>1380"` (`'0'` = Comp_Eq, dialoguecondition.hpp:112) with value 1.
- Evaluation. `Function_PcGender` returns `isMale() ? 0 : 1`
  (apps/openmw/mwdialogue/filter.cpp:447-449). So female = value 1,
  "PcSex Equal 1".
- tes3conv JSON (vanilla `join the Temple` 20387168602971829199, Morrowind.esm;
  the Spanish copy in `src/Espanol - Morrowind/31_Dialogue/3149_unirte_al_Templo.json`
  is identical in shape):

      {
        "index": 1,
        "filter_type": "Function",
        "function": "PcSex",
        "comparison": "Equal",
        "id": "",
        "value": { "type": "Integer", "data": 1 }
      }

  `index` is the slot: use the first free one (the max existing index + 1).
- Slot limit. OpenMW reads any number of SCVR subrecords
  (components/esm3/loadinfo.cpp:66-72, no cap) and the slot is one digit
  0-9 (dialoguecondition.cpp:30-36). The Construction Set's limit is 6.
  7 candidates already use all six slots (see 5); a 7th filter (index 6)
  loads in OpenMW, but has not been round-tripped through tes3conv here.
  Rewording those 7 without a gendered word is safer.
- Vanilla already uses this exact pattern: 91 English infos carry PcSex
  (list: `python3 scratch/20260923-t58-lookup.py pcsex v`). 18 of them are a
  female info directly followed by an unfiltered twin with otherwise
  identical conditions, the design proposed here. Example: `join the Temple`
  20387168602971829199 ("Welcome, sister %PCName", PcSex = 1, prev "")
  then 2449526353749510483 ("Welcome, brother", no sex filter, prev =
  the female id).

### Info order and a new info in the middle of a topic

- `Dialogue::readInfo` hands every INFO to `InfoOrder::insertInfo`
  (components/esm3/loaddial.cpp:110-116). The rules
  (components/esm3/infoorder.hpp:20-59):
  - a known id whose stored prev equals the new prev is replaced in place
    (line 27-32);
  - otherwise the insert point is right after `prev` (line 35-39); empty prev
    means the front of the topic (line 34); a prev the topic does not hold
    yet means the back (line 40-41);
  - a new id is inserted there (line 44-52); a known id is overwritten and
    spliced there (line 53-58).
- `mNext` is read and written (components/esm3/loadinfo.cpp:26-27, 103-104)
  and used by nothing else in apps/openmw or components: the runtime order
  comes from prev alone. OpenMW's own tests pin this down:
  apps/openmw_tests/mwworld/teststore.cpp:689
  `shouldIgnoreNextWhenLoadingDialogueInfos`, :704
  `...InsertingNewRecordBasedOnPrev`, :727 `...ToFrontBasedOnEmptyPrev`, :749
  `...ToBackWhenPrevIsNotFound`, :833 `shouldPreservePositionWhenPrevIsTheSame`.
- Deleted infos are dropped once after all files (`Dialogue::setUp`,
  loaddial.cpp:118-122; infoorder.hpp:72-85).
- Consequence for a split. Female F, male M, Q = the info the final load
  order puts directly before M. Write F with `prev_id = Q`, `next_id = M`,
  set M's `prev_id = F`, and write F *before* M in the same file. Loading:
  F goes in right after Q; M's prev changed, so M is spliced right after F
  (its own position). Result `Q, F, M`. If M were written before F, M's prev
  would be unknown at that moment and M would be thrown to the back of the
  topic (infoorder.hpp:40-41): file order matters. Q's `next_id` is cosmetic
  and may be left alone (engine ignores it); updating it keeps the chain
  readable for tes3conv/CS users.
- Q is usually M's own `prev_id`: `scratch/20260923-t58-order.py` replays
  the three masters and the three Spanish plugins with the rules above and
  finds that holds for 2060 of 2067 candidates. The 7 exceptions (listed in
  `scratch/20260923-t58-order.txt`: anillo del brujo, bastón de magnus,
  compensación, cota de malla de ébano, hacer un trato, 2 in Greeting 9)
  have an expansion master inserting another info ahead of M, so F must take
  the replayed predecessor, not M's prev_id. The lint must check adjacency by
  replay, not by reading prev_id.
- No candidate is carried by more than one Spanish plugin (checked), so no
  later plugin re-splices M away from F.

### Is F picked for women and skipped for men?

- Yes. Topic, Greeting and Persuasion responses go through
  `Filter::search`, which takes the first info of the ordered list whose
  actor, player and select-struct tests pass (apps/openmw/mwdialogue/filter.cpp:721-731,
  737-758; callers dialoguemanagerimp.cpp:168-175, 286-292, 352-358, 471-475).
  For a woman F matches first; for a man F's PcSex test fails and the search
  falls through to M, whose conditions are otherwise identical. The disposition
  refusal fallback (filter.cpp:760-776) is unchanged: F and M share the
  disposition field.
- Voice (Hello, Idle, Attack, Thief, Intruder...): `DialogueManager::say`
  also calls `filter.search(*dial, false)` and plays the first match's text
  and `mSound` (dialoguemanagerimp.cpp:624-662). Same rule. F keeps M's
  `sound_path` (see 5 for the 11 lines that already have a Spanish clip).
- Journal: the text for a stage is the first info of the quest topic whose
  `mJournalIndex` equals the index; no filter is evaluated
  (apps/openmw/mwdialogue/journalentry.cpp:87-100). Journal lines cannot be
  split.
- Scripts: the script language has no player-sex function (the only
  `getpc*` functions are getpccell, getpcrunning, getpcsneaking, getpcsleep,
  getpcjumping, getpcinjail, getpctraveling, getpccrimelevel, getpcrank,
  getpcfacrep, getpcvisionbonus: components/compiler/extensions0.cpp). A
  MessageBox cannot branch on sex without a helper global set from
  dialogue or Lua: out of scope, reword neutrally.
- Topic learning. The player learns a topic when an actor's line contains
  its id and that actor has responses on it (`addTopicsFromText`,
  dialoguemanagerimp.cpp:117-126). A female line whose gendered word *is*
  (part of) a topic id loses that link. `AddTopic "<id>"` in F's result
  script restores the learning (it adds unconditionally; the only
  difference is the missing underline and that it does not require the
  actor to know the topic).

## 2. How the repo represents and builds infos

- Build: `just build` joins each `src/<plugin>/` verbatim (`scripts/split.py
  join`) and runs tes3conv. Nothing recomputes prev/next: what is in the JSON
  is what ships. No script except `tests/test_dupes.py` reads `prev_id`.
- Id minting. No tool mints DialogueInfo ids today. `dupes.py report`
  classifies every live Spanish info: a=0, b=0, c=3073 (infos in renamed
  topics, same ids), d=0 new content. DECISIONS 178 and 180 removed the
  invented ids the upstream plugins had. The Cavern Hello override
  (A82, a4657c80) reused the English id and prev/next; `rename_topic.py`
  renames topics and keeps info ids. So F will be the first "new content"
  record. All 36954 vanilla info ids are pure digits (<= 20 chars), so
  **`female_id = male_id + "F"`** cannot collide with any master or future
  vanilla id, is derivable, and makes the pair visible in any grep.
- Checks that react to a new F (from `scripts/pass6/checks.py` COMMANDS):
  - `align` / `coverage`: F has no English id and no English signature match
    (its filter list has PcSex), so align leaves it unpaired and `coverage`
    fails with one `es-only` per F. Fix in align: read the pair table and
    give F the English row of M (a `match` value `gender-split`). Then
    `ctx`, `en`, `batch` and `topic-graph` all see F with M's English.
  - `topic-graph`: once F is aligned, every link M has that F lost to the
    feminine form is `missing` (e.g. "forastero", see 5). Credit a
    `AddTopic "<id>"` in the same info's result script as a link (or read
    the pair table and accept exactly those ids); no keep rows.
  - `twins` (twin_drift.py): F and M have the same speaker and English. Its
    gender-agreement rule already ignores o/a and article-only variants,
    but lexical pairs (señor/señora, héroe/heroína, hombre/mujer) would
    count. Skip registered pairs explicitly.
  - `dupes`: F's signature includes PcSex, so no surviving English info
    shares it: no `line` finding. `report` will count F under d. No change
    needed; optional note in its docstring.
  - `esm-reverts`: skips Dialogue. `cell-refs`/`cell-parity`: F copies M's
    cell filter verbatim; value-level check, unaffected. `topics`: the
    staged-structure selector (`checks.py affects_structure`) treats added
    records as structural, so the pre-commit hook runs topics/dupes; they
    should pass. `typecheck` (names only), `spell`, `variety`, `lint`
    (glossary, text-level): F is checked like any line.
  - Voice tools: `voice_stale.py` keys clips by sound path and reports a
    clip stale if *any* record with that path differs from the clip text.
    A female twin sharing a path that has a Spanish clip (11 candidates)
    will show stale: give F its own path and clip, or teach voice_stale the
    pair table.
  - `batch` / `translate-batches`: F shows up as a twin of M with different
    Spanish; a verifier could "unify" it. The lint below catches any drift,
    and the brief should say that registered pairs are not twins to unify.

## 3. Candidate inventory

`python3 scratch/20260923-t58-candidates.py` (needs `tmp/en/*.json` and
`tmp/aligned.tsv`; reads `src/`). Heuristic categories are in its
docstring: 2nd-person copula/perception/infinitive + masculine -o/-os word
(`eres un forastero`, `estás herido`, `procura ser curado`), masculine
vocatives set off by punctuation (`, amigo.`, `Bienvenido`, `¡Ladrón!`),
`tú mismo`, and 1st person in Choice labels (the player speaks:
`"Sí, soy digno."`). Excluded: 18 hits already carrying PcSex and 25 hits
whose English is the unfiltered half of a vanilla sex pair.

Result, `scratch/20260923-t58-candidates.tsv` (id, topic, type, speaker,
voiced, plugin, english, spanish, choices, gendered):

| | count |
|---|---|
| candidate infos | **2067** (Topic 886, Greeting 613, Voice 563, Persuasion 5) |
| by plugin | Morrowind 1766, Tribunal 141, Bloodmoon 160 |
| distinct Spanish texts | 1670 (many Voice/Greeting families repeat) |
| topics touched | 402 |
| hit words | vocative 1270, copula 974, tú mismo 56, Choice label 45 (on 42 infos) |
| top words | forastero 392 voc + 60 cop, amigo 268 + mi amigo 78, bienvenido 263 + 36, preparado 154, viajero 98, nuevo 60, ladrón 46, listo 35, herido 34, dispuesto 32, seguro 32 |

Precision. 120 rows hand-checked in three random samples (seeds 58, 1958,
2323; 40 each): 120 true (every one genders the player). A targeted pass
over the riskiest categories (tú solo, vienes solo, extraño, hijo, querido,
señor, ladrón) found about 20 false hits, which the final rules remove;
still known wrong in the list: "Querido, querido Thrud" (addresses Thrud),
"¿Eres tú, hijo?" (Tymvaul's mother, mistaking the player; keep masculine),
"¿Loco? ¿Loco me dices?" (echo). Estimated false-positive rate about 1%
(20-30 rows).

Recall. A 60-row sample of lines with a gendered keyword that the list
does *not* contain found about 6 misses in 60, all third-person references
to the player: Ashlander "el Forastero reclama ser nombrado Nerevarine",
rumours "el forastero era un %PCRace", Ahnassi's "su amigo MUY especial",
and verbless "¿Listo?"/"¿Preparado?" (18 such lines). Extrapolated over
the 3097 keyword lines outside the list, 200-300 more. **Estimated true
total: about 2250-2350 lines**; the writer should expect the list to grow
while working topic by topic (every gendered word in a line is changed, not
only the flagged one).

Not splittable (`scratch/20260923-t58-unsplittable.tsv`):

- Journal, player's first person: 15 detected with unambiguous verbs ("Soy
  el nuevo Maestro del Gremio" x5, "soy digno", "soy el caballero", "soy
  el archimaestro", "estoy preparado", "estoy listo", "parezco digno", "soy
  bienvenido", "soy justo"...). "estaba X" is ambiguous with 3rd person and
  was left out; expect 30-60 true lines. Fallback: neutral rewording under
  the existing rule (DECISIONS 74, 77(7), 139(2), 143(3)): "Ahora soy
  Maestro del Gremio" (drop the article), "me consideran digno de" ->
  "tengo el mérito de", "estoy listo" -> "ya puedo".
- Script MessageBox/Say: 28 scripts. 19 shrine scripts share "No estás
  aquejado de ninguna enfermedad..." / "envenenado" (reword: "No tienes
  ninguna enfermedad común"); BILL_* notes ("Gracias, Forastero"),
  DagothTaunt_4/6 ("Bienvenido, Luna-y-Estrella" -- Dagoth addresses
  Nerevar; arguably masculine by design), bittercup, SheogorathBlessing,
  Sleepers and vampdreamScript dream texts, DaedraMehrunes, almaScript.
- GameSettings: 11 ("Has sido expulsado", "Has sido liberado tras %d días",
  "Has sido descubierto como hombre lobo", "¿Estás seguro de...?" x3, "ti
  mismo" in sRangeDes; sKnight/sThief are rank/label nouns, not
  addresses). Reword neutrally ("Te expulsaron de", "Quedas en libertad",
  "¿Seguro que quieres...?").
- Books: 106 hits, almost all generic readers ("si eres valiente"), not the
  player; only notes/flyers addressed to the player matter, and DECISIONS
  143(3) already covers them. Not inventoried further.

## 4. Design: pair list and lint

### `tables/gender-split.tsv`

keeps.py-style TSV (comment header required, all fields required):

    # plugin<TAB>topic<TAB>male_id<TAB>female_id<TAB>subst<TAB>add_topics<TAB>note

- `topic`: the Spanish topic id, as in the Dialogue record (ids are unique
  only inside a topic).
- `female_id` must equal `male_id + "F"` for new pairs; the 18 vanilla
  pairs (English already split, e.g. join the Temple) are listed too with
  their vanilla ids and `note` starting `vanilla`, so their drift is caught
  as well (20387168602971829199 says "diversos... puedes ir... no se
  descarta", its male twin "varios... puedes acudir... no está descartado":
  exactly the drift the lint exists to catch).
- `subst`: ordered ` ; `-separated `masc => fem` rules, whole words, case
  sensitive, phrases allowed (`un forastero => una forastera ; Bienvenido
  => Bienvenida`). They apply to `text` and to the string literals of
  `script_text` (Choice labels). Rewording that is not a word swap is still
  a phrase rule, kept as small as possible.
- `add_topics`: topic ids F must `AddTopic` because the feminine form no
  longer contains them (`forastero`), or `-`.

### `scripts/gender_split.py` (typed Python, wired into checks.py)

Subcommands:

- `check` (gate, in COMMANDS as `gender-split`). For every row:
  1. both infos exist in that plugin/topic, not DELETED, F unique;
  2. F carries exactly one PcSex filter `Equal 1` and M none; F's other
     filters equal M's (slots renumbered), and speaker_id/race/class/
     faction/cell/rank/sex, player_faction/rank, disposition,
     dialogue_type and sound_path are identical (sound_path may differ only
     if the row's note says `own clip`);
  3. `F.text == apply(M.text, subst)` and `F.script_text ==
     apply(M.script_text, subst) + the AddTopic lines`, each rule matching
     at least once. This is the "cannot change one without the other" rule:
     edit M and F no longer equals the substitution, edit F and it no
     longer equals it either;
  4. order: replay the three masters and three plugins with InfoOrder
     semantics (a ~25-line Python port of infoorder.hpp:20-59, like
     `scratch/20260923-t58-order.py`) and require F immediately before M in
     every topic; this also catches F written after M in the file;
  5. no stale rows (keeps.py policy).
- `scan`: the candidate heuristic from `scratch/20260923-t58-candidates.py`,
  minus registered males/females and rows of `gender-keep.tsv`
  (`topic, id, note`, `*` not allowed): false hits and lines that stay
  masculine on purpose (Tymvaul's "hijo", Dagoth's "Nerevar"). Its count
  goes into `ratchet.tsv` as `gender-split.unpaired`: adding a new gendered
  line raises it and fails; each split lowers it (`just ratchet`). When it
  reaches 0 it can become a gate.
- `add <plugin> <topic> <male_id> "<subst>" [--add-topic id]`: writes F
  (copy of M + PcSex filter in the next slot + substituted text + F id),
  sets prevs from the replayed predecessor, inserts it before M in the file
  (rename_cell.dump format), appends the table row. `sync` regenerates
  every F from its M after M changed on purpose (the legitimate way to edit
  a pair: edit M, run `sync`, then `check`).

Tests (tests/test_gender_split.py, behavioural, synthetic topics):
unchanged pair passes; M text edited only -> fails; F text edited only ->
fails; a rule that no longer matches -> fails; F after M in the file ->
fails; F with an extra/missing filter or different sound -> fails; an
expansion info inserted between prev and M -> `add` places F after it and
`check` passes; stale row -> fails; `scan` counts an unregistered
"Bienvenido, forastero." and ignores it once registered or kept. Plus the
align, topic-graph (AddTopic credit) and twin_drift (pair skip) cases in
their own test files.

## 5. Risks and costs

- Size: about 2070 new infos now (up to ~2300), +6-7% on 32292 Spanish
  infos; about +2 MB of src JSON and ~0.6 MB on the ESPs (37 MB Morrowind).
  1766 of them in the Morrowind plugin.
- Twins: F repeats M's English; batch reviewers see a "twin" that
  legitimately differs. twin_drift must skip pairs (lexical pairs such as
  señor/señora are not o/a variants).
- Agreement spreads beyond the word: 139 lines have the gendered noun with
  an article or determiner (`un forastero` -> `una forastera`, `el
  elegido` -> `la elegida`, `uno de los nuestros` -> `una de las
  nuestras`); 85 have lexical pairs (señor/señora, héroe/heroína,
  hermano/hermana, hombre/mujer, caballero/dama). Phrase rules cover them.
- Topic links. Gendered Spanish topic ids appear in the lines: forastero
  (459 lines; the English topic `outlander`), mi amigo (77), eres el
  Elegido (16, Tribunal "you are the one"), ser curado (9-11, "get cured",
  also the T57(A) lines), amigo del clan (4), sido infectado (4, Bloodmoon
  "been infected"), listo para partir (2, "ready to go"), ocupado,
  asustado, huérfano de Arnesia, archimago, mensajero. A masculine id that
  is a prefix of the feminine (sanador/sanadora, señor/señora) still links
  (keywordsearch; topic_graph credits it). The others need `AddTopic` in F
  or a neutral topic id. `forastero` also stays learnable from 220 other
  lines (plurals, third person).
- Voiced lines: all 563 Voice candidates have a sound file; 552 play the
  English audio, so F shares the path. 11 have a Spanish clip in
  voice/provenance.json; F needs its own clip and path.
- 7 candidates already use all 6 filter slots: reword them neutrally (or
  test a 7th SCVR through tes3conv first).
- Policy clash: DECISIONS 74, 75(6), 77(7), 135(3), 139(2), 143(3) say
  "neutral wording when free". The new rule must say where each applies,
  in a DECISIONS entry (orchestrator's job).

## Owner questions (one at a time, each with a recommendation)

1. Scope. Split every line that genders the player (about 2100-2300 new
   records), or reword neutrally first and split only where neutral
   Spanish reads stiffly? Recommend: split them all as you decided;
   neutral rewording stays only for text that cannot be split (journal,
   scripts, game settings, books, the 7 full-filter lines), and lines
   already made neutral are not undone. Rejected: neutral-first, which
   keeps stiff phrasings like "I give you welcome" for "Welcome" and
   leaves the policy line blurry.
2. Prophecy titles. "You are the Incarnate", "the chosen one": in Spanish
   the title itself is masculine or feminine ("el Encarnado" / "la
   Encarnada"). Recommend: feminine for a female player; the English title
   is sex-neutral. Rejected: keep the masculine title as a fixed name.
3. English that is itself male: about 42 lines say "sir", "brother", "lad"
   to the player with no female version in the English. Recommend: the
   female Spanish line says "madam/sister/girl" too (vanilla slip, same
   rule as the rest). Rejected: follow the English and keep them male.
4. Lost links: when the feminine word no longer contains a topic name
   ("forastera" does not contain "forastero", outlander; also "you are the
   one", "get cured", "been infected", "ready to go", "clanfriend"), the
   female line would stop teaching that topic. Recommend: the female line
   uses the feminine word and silently adds the topic by script (same
   effect, no underline). Rejected: keep the masculine word in the female
   line, or rename those topics.
