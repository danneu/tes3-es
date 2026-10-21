# Splitting player-gendered lines by player sex: design

Read-only research, 2026-10-15, for the ROADMAP Deferred item "Split lines
that gender the player by player sex" (DECISIONS 243). It builds on the T58
research (`docs/evidence/243/20260923-t58-gender-research.md`), rechecks its engine facts,
and adds one finding that removes 243's blocker.

All OpenMW evidence is from `references/openmw` at
f4bec41444214a7903bebd178389ca22ca13f646 (tag openmw-0.51.0, the same commit
T58 used). Line numbers refer to that commit.

## 0. Summary

- **The lost-link blocker has an engine answer that nobody has weighed yet.**
  OpenMW supports explicit hyperlinks, written `@word#` in the response text.
  It maps the shown word to a topic through a per-plugin `<plugin>.top` file.
  So a female line can say `@forastera#`, and a row `forastera<TAB>forastero`
  in `Morrowind (es).top` makes it show "forastera", link the topic
  "forastero", and teach it. 243 rejected three options (a silent AddTopic,
  keeping the masculine word, rewording around the id). This fourth one was
  never on the table. Section 2 gives the evidence.
- Size today: **2045** candidate lines (Topic 875, Greeting 603, Voice 562,
  Persuasion 5) in 387 topics. The true total is about 2250-2300 (T58's
  recall estimate). The link problem touches **at most 453 lines**, all of
  them Topic or Greeting. Voice lines never link and never teach.
- No text macro can produce a gendered word. The engine has no sex macro
  and no string globals.
- Recommendation (section 6): split, using explicit links plus a `.top`
  file for the lost-link lines; store F in `layers/core/plugins/`, gated against M; generalize
  the DECISIONS 274 tooling. Owner calls are marked **[OWNER]**.

## 1. The problem

Spanish marks gender where English does not. A line that addresses or
describes the player ("Bienvenido, forastero", "estás herido", "eres el
Elegido") must pick one gender, and the line plays for both sexes. DECISIONS
243(1) set the masculine as the generic. 243(2) deferred the split until the
lost-link problem is solved. 243(3) already ruled on "sir" and "brother": the
female version says "señora" and "hermana". DECISIONS 265(1) allows unmarked
wording when a line is rewritten for another reason. GUIDELINES.md does not
state the 243 rule; its only rule about addressing the player is tú (line 88).

The lost link: the engine paints a topic link where the text contains the
topic id at the start of a word (`apps/openmw/mwdialogue/keywordsearch.cpp:36-63`,
`highlightKeywords`). There is no end-of-word test, so a masculine id that is
a prefix of the feminine still links ("sanador" in "sanadora"). The others
break: "forastera" does not contain "forastero", and the same goes for
"mi amiga", "eres la Elegida" and "ser curada".

## 2. Engine facts

### 2.1 PcSex filter and choosing an info

- An INFO condition is an SCVR string. `rule[1]=='1'` means a function and
  `rule[2..3]` is its number. `Function_PcGender` is index 38
  (`components/esm3/dialoguecondition.hpp:20-58`), and it evaluates to
  `isMale() ? 0 : 1` (`apps/openmw/mwdialogue/filter.cpp:447-449`). Female
  is therefore `PcSex Equal 1`. In tes3conv JSON:
  `{"index": N, "filter_type": "Function", "function": "PcSex", "comparison": "Equal", "id": "", "value": {"type": "Integer", "data": 1}}`.
- Topic, Greeting and Persuasion take the **first** info in the ordered list
  whose filters all pass (`Filter::search` -> `Filter::list`,
  `filter.cpp:721-758`). The info-refusal fallback (`filter.cpp:760`) depends
  only on disposition, and both halves share that.
- Voice (`DialogueManager::say`, `apps/openmw/mwdialogue/dialoguemanagerimp.cpp:625-662`)
  also uses `filter.search`, so the first match wins there too. It shows
  `info->mResponse` **raw** as the subtitle (`messageBox`, about line 655):
  no `fixDefinesDialog`, no hyperlink parse, no `addTopicsFromText`. **Voice
  lines never link or teach a topic**, so a Voice split has no link problem.
  Markers must also never appear in a Voice line, because the subtitle
  would show `@` and `#`.
- A journal stage's text is the first info with that index. No filter is
  evaluated (`apps/openmw/mwdialogue/journalentry.cpp:87-100`), so a journal
  cannot be split.
- The script language has no player-sex function (`components/compiler/extensions0.cpp`
  has no sex or gender instruction). A MessageBox cannot branch on sex unless
  something sets a global first. OpenMW Lua can do that: it can read
  `types.NPC.record(player).isMale` (`apps/openmw/mwlua/types/npc.cpp:231`)
  and write mwscript globals (`apps/openmw/mwlua/mwscriptbindings.cpp:276`).
  Lua can **not** rewrite dialogue text: `DialInfo.text` is read-only
  (`apps/openmw/mwlua/dialoguebindings.cpp:152`).

### 2.2 Info order and inserting a new INFO

- `InfoOrder::insertInfo` (`components/esm3/infoorder.hpp:20-59`) has these
  cases:
  - A known id with an unchanged `prev` is replaced in place.
  - An empty `prev` puts the info at the front.
  - A `prev` the topic already holds puts it right after that prev.
  - A `prev` the topic does not hold yet puts it at the **back**.
  - A known id with a changed `prev` is spliced to the new place.
- `next_id` is read but nothing uses it (`components/esm3/loadinfo.cpp`). The
  OpenMW tests pin this down (`apps/openmw_tests/mwworld/teststore.cpp:689`
  `shouldIgnoreNextWhenLoadingDialogueInfos`). Only `prev_id` and file order
  matter. The build does not recompute either: `tools/tree/split.py join` ships
  what `layers/core/plugins/` holds.
- There are two placement patterns:
  - **(P1) vanilla:** female F with PcSex=1 placed *before* an unfiltered
    male M. 18 vanilla pairs do this (e.g. `join the Temple`
    20387168602971829199 "Welcome, sister" then 2449526353749510483).
    - F.prev must be Q, M's predecessor after replay. M.prev becomes F, and F
      must come before M in the file, or M is thrown to the back.
    - In 7 of T58's candidates an expansion master inserts an info ahead of
      M, so Q is not M's stored prev, and a check must replay the load order.
    - It degrades safely: a missing F gives women the masculine line.
  - **(P2) house pattern of DECISIONS 274:** M filtered PcSex=0, F filtered
    PcSex=1 placed *after* M with F.prev = M.
    - M's prev is unchanged, and F's prev is already known when F loads, so
      file order and expansion inserts don't matter. No replay is needed.
    - It degrades badly: if F is lost, women fall through to whatever comes
      after M.
    - It mirrors how `tools/tree/align.py#sex_copy_of` already recognizes the
      speaker-sex copies (copy right after its sibling, opposite sex filters,
      everything else identical).
- Filter slots: OpenMW reads any number of SCVRs (`components/esm3/loadinfo.cpp:66-72`),
  but the slot is one digit and the Construction Set limit is 6. **7**
  candidates already use 6 filters. Under P1, F needs a 7th slot. Under P2,
  M and F both do. Either way, reword those 7 neutrally.

### 2.3 Hyperlinks and the `.top` / `.mrk` files (the new finding)

- `KeywordSearch::parseHyperText` (`apps/openmw/mwdialogue/keywordsearch.cpp:140-183`)
  first cuts out explicit links `@...#`. The shown word is the text between
  the markers (`getDisplayName`, :185-190). The topic id is
  `lowerCase(storage.topicStandardForm(word))` (:168). Plain keyword
  matching runs only on the text between explicit links.
- `topicStandardForm` looks the word up in `mPhraseForms`
  (`components/translation/translation.cpp:78-86`). If the word has no row,
  the topic is the word itself, so `@forastera#` with no row would aim at a
  nonexistent topic "forastera" and show as plain text with no link
  (`apps/openmw/mwgui/dialogue.cpp:236-255`: a token only becomes a link if
  `topicLinks` holds its id).
- `mPhraseForms` is loaded from `<content file stem>.top` for **every**
  content file (`apps/openmw/engine.cpp:857-859`; `translation.cpp:14-21`).
  So `Morrowind (es).top` belongs to our plugin.
  - The file is found by extension in the `data=` directories, not inside a
    BSA (`components/files/multidircollection.cpp:11-41`, `collections.cpp:50-65`).
  - Each line is `phrase<TAB>topic`. It is read through the game's encoder
    (`translation.cpp:42-66`; the encoder is set first, `engine.cpp:857`), so
    it is written in Windows-1252 like the ESPs.
  - Keys are case-sensitive (`std::map<std::string, std::string, std::less<>>`,
    `translation.hpp:30`), so "Forastera" at the start of a sentence needs its
    own row.
- Learning works the same way. `addTopicsFromText` runs `parseHyperText` too
  (`dialoguemanagerimp.cpp:104-126`), so an explicit link teaches its topic
  under the same "the actor has responses on it" rule as a plain one. Journal
  text goes through the same parser (`apps/openmw/mwgui/journalviewmodel.cpp:108`).
- OpenMW tests cover exactly this use, from the Russian release
  (`apps/openmw_tests/mwdialogue/testkeywordsearch.cpp:279-371`:
  `addPhraseForm("Балмору", "Балмора")`, `"Поезжайте в @Балмору#."`, link to
  "Балмора"; `parse_hypertext_preserve_untranslated_links`). It is the
  original engine's mechanism for inflected languages, not an OpenMW
  extension.
- `.mrk` (`mKeywords`, `topicKeyword`) maps **one** keyword per topic for
  plain matching (`dialoguemanagerimp.cpp:97`, `dialogue.cpp:634`). It cannot
  hold two forms. Setting a stem such as "foraster" would underline only part
  of the word (the match length is the keyword length,
  `keywordsearch.cpp:62`). It is not useful here.
- Side finding: the Bloodmoon topic id `Imperial @ley#` (topics.tsv row for
  "Imperial law"; since STATUS A280 renamed to "ley imperial",
  `layers/core/plugins/Bloodmoon (es)/24_Dialogue/0746_ley_imperial.json`)
  contains the markers itself. No text can link it: any `@ley#` in a line is
  cut out as an explicit link to "ley". The id appears in nothing in `layers/core/plugins/`
  except its own record. This deserves a separate look; it does not block
  this design.

### 2.4 Text macros

`components/interpreter/defines.cpp:28-63` lists every `%`/`^` macro:

- The action-binding names (`%actionuse` ...).
- `%pccrimelevel`.
- `%nextpcrank`/`%pcnextrank`, `%faction`, `%pcclass`, `%pcname`, `%pcrace`,
  `%pcrank`, `%class`, `%cell`, `%race`, `%rank`, `%name`.
- Any global variable. Globals print as numbers only (short, long or float,
  :125-145); there are no string globals.

None depends on sex, and none can produce a word chosen by sex. A
macro-based solution does not exist without an engine change.

## 3. Size

The T58 candidate script (`docs/evidence/243/20260923-t58-candidates.py`), rerun
read-only today on the current tree. Its outputs are kept as
the candidate lines and the lines that cannot be split, two working
lists deleted as uncited in run A257:

| | count |
|---|---|
| candidate infos | **2045** (Topic 875, Greeting 603, Voice 562, Persuasion 5) |
| by plugin | Morrowind 1756, Tribunal 134, Bloodmoon 155 |
| distinct Spanish texts | 1644 |
| topics touched | 387 |
| hit kinds | vocative 1265, copula 953, "tú mismo" 56, Choice label 45 |
| with a result script | 1382 (Journal 330, Choice 145, AddTopic 11) |
| already 6 filters | 7 |
| T58 precision / recall | about 99% precise; true total about 2250-2300 |

T58 measured 2067 on 2026-09-23. The prose passes since then removed or
reworded about 20.

**The lines with a link problem** are those where a gendered word *is* a topic
id. Counts are hits of the id in a candidate line; this is an upper bound,
since some hits are plurals or third-person uses that stay masculine:

| topic id | Topic | Greeting | Voice (no link problem) |
|---|---|---|---|
| forastero | 154 | 182 | 148 |
| mi amigo | 42 | 30 | 8 |
| eres el Elegido | 15 | 1 | |
| ser curado | 2 | 9 | |
| amigo del clan | 7 | 1 | |
| ocupado | 4 | 4 | |
| archimago, asustado, infectado, listo para partir, mensajero | 6 | 7 | 1 |
| **total Topic + Greeting** | **453** | | |

Not splittable by filter (`unsplittable.tsv` of the rerun):

| kind | count |
|---|---|
| Journal | 15 (T58 expects 30-60) |
| GameSetting | 11 |
| Script MessageBox/Say | 28 |
| Book hits | 70 (almost all generic readers) |

## 4. Options

### A. Split, and carry lost links with `@word#` plus a `.top` file (new)

F says `@forastera#`. A generated `<master> (es).top` holds
`forastera<TAB>forastero` (and `Forastera`, `mi amiga<TAB>mi amigo`,
`eres la Elegida<TAB>eres el elegido`, ...).

- Gains:
  - The link is painted, underlined and clickable, and it teaches the topic
    exactly as the masculine line does. Nothing is silent, no topic is
    renamed, and the wording is natural.
  - The `.top` file holds roughly 20-30 rows: the gendered forms of about a
    dozen topics times their case variants.
- Costs and risks:
  - Every text tool reads raw text, so each one must strip or understand the
    markers:
    - `protect.trie_matches` with `topic_graph.py` and `tools/links/linkmap.py`
      (an explicit link is a link, to the `.top` target);
    - spell, variety, glossary/lint, `ctx`, `en`, `batch`, `twin_drift`;
    - the translate-batches brief, since writers and verifiers must keep the
      markers.
  - The gate: every `@x#` sits in a Topic, Greeting or Persuasion line (never
    Voice, journal, script or book); x has a `.top` row in that plugin's
    file; the row's target is a live topic; and no `.top` row goes unused.
  - Build and release: generate `out/<plugin>.top` from a tracked table (for
    example a new `phrase-forms.tsv` in the layer's tables folder) in Windows-1252, and copy it in
    `just release` (today the recipe copies `out/*.esp` only; justfile
    `release`).
  - A player who installs the ESPs without the `.top` gets 243's original
    lost link. `@forastera#` then resolves to a nonexistent topic
    "forastera", so the word shows as plain text, and `addTopicsFromText`
    finds no topic, so the line teaches nothing. The line still reads
    correctly. This is worse than option B, which still teaches the topic,
    though silently.
  - Proven and unproven. The OpenMW unit tests prove the parse and the
    phrase-form lookup. Nothing yet proves the file name with a space and
    parentheses ("Morrowind (es).top"), or an accented Windows-1252 key
    going through the encoder. Step 0 of the recommendation is a throwaway
    in-game smoke test of exactly that.
  - The mechanism only works where the engine parses hypertext. That covers
    dialogue windows and the journal, which is all that matters here.

### B. Split, with a silent `AddTopic` in F (T58's pick, rejected in 243)

- Gain: no new file format.
- Costs:
  - The word in F is not clickable, so a female player sees a link-less
    "forastera" where a male player sees a link.
  - AddTopic adds the topic even when the actor has no responses on it,
    which differs from text learning (`dialoguemanagerimp.cpp:117-126`).
  - The linkmap gate would need an "AddTopic credits a link" rule.
- 243 rejected it. Option A gives the same result with the link kept.

### C. Split, keeping the masculine topic word in F (rejected in 243)

"Bienvenida, forastero" is a gender clash in the very word the split exists
to fix. Rejected.

### D. Rename the gendered topic ids, or add feminine twin topics

- A neutral id that both forms contain does not exist for "forastero" (the
  only shared stem is "foraster").
- A second topic "forastera" duplicating the responses would show two
  entries in a woman's topic list, double the topic's infos, and create a
  new drift surface. Rejected.

### E. Neutral rewording ("Eres de fuera", "Te damos la bienvenida")

- Gains: no new records, works in journals, scripts and GMSTs.
- Costs: it cannot cover every line, some lines come out stiff, and 243
  rejected it as a pass. It remains the answer for what cannot be split
  (journals, scripts, GMSTs, the 7 full-filter lines) under 265(1).

### F. Leave masculine (status quo, 243(1))

No cost. A female player is addressed as a man in about 2300 lines.

### G. A sex global set by Lua, then branching in scripts

This reaches only script MessageBoxes (28 scripts). Dialogue already has
PcSex, and journals have no branch point. It adds a Lua script to a plugin
that has none. Neutral rewording of those 28 scripts is simpler. Not
recommended.

## 5. Design details for the split (A, with B as a fallback)

### Placement: P1 or P2

- **(P2) recommended:** M gets `PcSex Equal 0`, and F (`PcSex Equal 1`)
  follows M with `F.prev_id = M.id`.
  - No load-order replay; file order and expansion inserts are irrelevant.
  - `align.sex_copy_of` generalizes in one place: "opposite sex filters"
    becomes speaker_sex *or* the PcSex function.
- **(P1) alternative (vanilla):** it degrades safely if F is lost, but it
  needs a replay check (T58 section 4, check 4) and the
  write-F-before-M-in-file rule.
- The gate removes P2's one risk: a pair whose F is missing fails the gate.
  **[orchestrator/TOOLING]**
- P2 against today's gates. P2 adds a filter to about 2000 records that keep
  their English ids. I checked whether any gate compares a Spanish info's
  filter list with its English sibling's:
  - `tools/checks/dupes.py` compares a Spanish info only with *surviving* English
    infos, the ones no Spanish record overrode (`classify`, `check`). M
    overrides its English id, so M is never compared. F's signature includes
    PcSex 1, which no English info has.
  - `align.py` matches M by id before any signature fallback.
  - `cell_parity.py` and `cell_refs.py` read only cell filters.
  - `rg` finds no other filter comparison in `scripts/` or `linkmap/`.

  So P2 creates no new finding class.
- The four-way case. A few "mi oficio" lines are already DECISIONS 274
  speaker-sex pairs whose words also gender the player. In the current
  candidates these are the Commoner pair ("Soy plebeyo/plebeya")
  15382100702495829733 / 4177538260429124847 and the Knight pair
  22218271942514215093 / 5750208291801544620. DECISIONS 277 kept "TÚ eres
  forastero" in such copies, so the scan may find a few more.
  - Under P2 each of these becomes a chain of four infos:
    - Mm: speaker Male, PcSex 0;
    - Mf: speaker Male, PcSex 1;
    - Fm: speaker Female, PcSex 0;
    - Ff: speaker Female, PcSex 1.
  - Today's `sex_copy_of` rule would reject Fm, because its prev Mf differs
    from it in both speaker sex and PcSex.
  - Rule: a PcSex copy's sibling is the info right before it. A speaker-sex
    copy's sibling is the nearest earlier info in the chain that is not a
    PcSex copy.
  - Alternative: reword these few lines neutrally and skip the rule.

### Pair identity and drift

- **Ids:** `female_id = male_id + "F"`, as T58 proposed. Every vanilla INFO
  id is all digits, so this cannot collide, and it makes the pair visible
  in any grep. DECISIONS 274 minted ad-hoc numeric ids
  (commit 7b4ee591), which works but hides the pair. A search of `scripts/`
  and `linkmap/` (`rg "isdigit\(|\\d+|int\(.*id"`) found no code that
  parses an INFO id as a number. The only `isdigit` is in `voice_ui/store.py`,
  on clip file names. tes3conv and the engine treat INFO ids as strings
  (`ESM::RefId`). Before the first batch, still run one suffixed id through
  `just build` and `just ctx`.
- **Stored F with a gate (T58 section 4):**
  - Table: a new `gender-split.tsv` in the layer's tables folder, with columns plugin, topic, male_id,
    subst (`masc => fem` phrase rules), note.
  - The `check` gate:
    - F's text equals M's text with the subst rules applied;
    - F's filters equal M's apart from PcSex;
    - F's script equals M's apart from its Choice labels;
    - every rule matches at least once;
    - no row is stale.
  - `sync` regenerates F after M is edited on purpose. All `layers/core/plugins/` tools see
    F's words.
- **Build-time generation**, the more by-construction choice:
  - `layers/core/plugins/` holds only M and the table, and `just build` makes F, so F cannot
    drift at all.
  - What's wrong with it: F's feminine text never exists in `layers/core/plugins/`. spell,
    variety, glossary, linkmap, topic-graph and `ctx` would each need to run
    on a generated tree, or they would miss F's words. A misspelled
    "bienvenda" would ship unchecked.
- **[OWNER]** Pick stored-plus-gate (recommended) or build-time generation.

### Result scripts and Choice

- F carries M's result script verbatim, since only one of the two fires.
  This covers 330 lines with Journal calls, AddTopic, ModDisposition and
  Goodbye.
- Choice (145 lines): the follow-up infos are selected by the Choice value
  and stay shared. Only F's own Choice labels change, in the 45
  first-person rows ("Sí, soy digno" -> "Sí, soy digna"). A follow-up line
  that genders the player is a candidate in its own right and gets its own
  pair.
- The subst rules apply to the string literals of `script_text`. The gate
  compares scripts with the labels substituted.

### Journals, scripts, GMSTs, books

These cannot be split. Use neutral rewording under 265(1) and T58 section 3
("Ahora soy Maestro del Gremio", "No tienes ninguna enfermedad común", "Te
expulsaron de"). Dagoth Ur's "Bienvenido, Luna-y-Estrella" addresses Nerevar
and stays masculine by design.

### Tooling to change

These generalize the DECISIONS 274 machinery:

- **align / coverage:** `sex_copy_of` recognizes a PcSex pair, and F takes
  M's English with match `sex-copy`.
- **topic_graph / linkmap:** a PcSex copy shares its sibling's rows
  (TOOLING 276 rule). The keyword walk models explicit `@x#` links through
  the `.top` table. `learnable` counts explicit links.
- **twin_drift:** halves are compared through the subst table
  (`twins-sex-words.tsv`, TOOLING 281, extended to the player's words).
- **dupes:** F's signature includes PcSex, so no `line` finding arises; F
  counts as new content (d).
- **voice_stale:** 11 Voice candidates have a Spanish clip. F needs its own
  clip and path, or voice_stale must learn the pair table.
- **New gates:** `gender-split check`, and a `phrase-forms` check (markers
  only in eligible lines, every marker mapped to a live topic, no unused
  row). A `gender-split.unpaired` ratchet row comes from the scan (T58
  section 4).
- **Build:** emit `out/*.top` (Windows-1252), and copy it in `release`.

## 6. Recommendation

Make the split, as the owner first chose on 2026-09-23 (Q13). Use option A
for the lost links. The ideal is a female line that reads naturally and
links exactly what the male line links, and only A reaches that. B is the
fallback if the owner rejects a second shipped file. Concretely:

0. A throwaway smoke test before any ruling is acted on: one F line with
   `@forastera#`, and a one-row `out/core/Morrowind (es).top` in
   Windows-1252, checked in game. It should show the link, open the topic,
   and teach it on a fresh character.
1. P2 placement: M gets PcSex 0, and F follows with id `<M>F`.
2. Stored F, with the `gender-split` gate and `sync`.
3. Explicit `@word#` links, with a generated `.top`, only where the feminine
   form loses a topic id (at most 453 lines, about a dozen topics).
4. Neutral rewording for journals, scripts, GMSTs and the 7 full-filter
   lines.
5. Do the tooling first, as one TOOLING entry; then split topic by topic
   through translate-batches, with a brief that names the markers and the
   pairs.

Owner calls, one at a time, each with this recommendation:

1. **[OWNER] Lost links:** explicit `@word#` + `.top` (recommended) vs
   silent AddTopic (B). A reverses part of 243's framing; record it as a new
   DECISIONS entry that supersedes 243(2).
2. **[OWNER] Scope:** split all of Topic, Greeting, Voice and Persuasion
   (recommended; Voice has no link problem and simply shares M's sound file)
   vs leaving Voice masculine (562 lines, mostly barks such as "¡Ladrón!",
   "Forastero").
3. **[OWNER] Prophecy titles:** "el Encarnado/la Encarnada", "el
   Elegido/la Elegida" for a female player (recommended) vs a fixed
   masculine title.
4. **[OWNER] Stored F with a gate (recommended) vs build-time generation.**
5. Already ruled: "señora"/"hermana" for "sir"/"brother" (243(3)).

These are the orchestrator's calls, not the owner's: P1 vs P2 placement, the
id scheme, and the table formats.
