# Step 0 smoke test: `@forastera#` plus `Espanol - Morrowind.top`

Design: `scratch/20261015-player-sex-split-design.md`, section 6, step 0.
Throwaway. Nothing here touches `src/`, `out/` or the committed build.

## What it tests

One new greeting for Ra'Virr (Khajiit trader, Balmora), shown only to a
female player (`PcSex = 1`):

    [PRUEBA] Bienvenida, @forastera#. ¿Quieres una @pequeña sugerencia#? Esto no debe ser enlace: @forasterx#.

`data/Espanol - Morrowind.top` (Windows-1252, TAB, CRLF) holds two rows:

    forastera<TAB>forastero
    pequeña sugerencia<TAB>pequeño consejo

The three links each check one thing:

| Link | Row | Proves |
|---|---|---|
| `forastera` | ASCII key | OpenMW finds a `.top` named after `Espanol - Morrowind.esp` (spaces, hyphen) and maps the form to the topic `forastero` |
| `pequeña sugerencia` | accented key and value | the row goes through the win1252 encoder intact |
| `forasterx` | no row | control: an unmapped explicit link shows as plain text |

## Files

- `smoke.json`: the test plugin as tes3conv JSON. Its header and the
  `Greeting 0` DIAL follow `src/`. The INFO `tes3es-smoke-forastera` has
  `prev_id` empty, so OpenMW puts it at the head of `Greeting 0`.
- `build.sh`: writes `data/Espanol - Smoke.esp` and
  `data/Espanol - Morrowind.top`. It is already run; both files exist.
- `data/`: the folder OpenMW reads.

## Steps

1. Use `out/` as it is; do not rebuild it for this test. The current
   `out/Espanol - Morrowind.esp` was checked on 2026-10-16. It has the
   `forastero` and `pequeño consejo` topics and the cell
   `Balmora, Ra'Virr: Mercader`. Its `Greeting 0` head info is
   `1224319899288117550`. The working tree has other agents' uncommitted
   `src/` edits, so `just build` now would bake unfinished work into
   `out/`.
2. Optional. Rebuild the test files: `sh scratch/20261016-smoke/build.sh`.
3. Back up the config:
   `cp ~/Library/Preferences/openmw/openmw.cfg ~/Library/Preferences/openmw/openmw.cfg.bak`
4. Append these lines at the end of
   `~/Library/Preferences/openmw/openmw.cfg`, after the existing
   `content=bcsounds.esp`. Keep the order. `Espanol - Smoke.esp` must load
   last.

       data="/Users/dan/Code/tes3-es/data"
       data="/Users/dan/Code/tes3-es/out"
       data="/Users/dan/Code/tes3-es/scratch/20261016-smoke/data"
       content=Espanol - Morrowind.esp
       content=Espanol - Tribunal.esp
       content=Espanol - Bloodmoon.esp
       content=Espanol - Smoke.esp

   Do not add a `config=` line pointing here. OpenMW makes the last config
   folder the user folder, and it would write `settings.cfg` and logs into
   it (`components/files/configurationmanager.cpp#ConfigurationManager::getUserConfigPath`).
   Keep `encoding=win1252`; it is already there.
5. The launcher keeps its own content list. Clicking Play can rewrite the
   `content=` lines. Either start the engine directly
   (usually `/Applications/OpenMW.app/Contents/MacOS/openmw`), or first open the
   launcher's Data Files tab and check that `Espanol - Smoke.esp` is ticked
   and last. Then start OpenMW and choose New Game. On the boat, give a name. In the race
   menu, choose **Female** (any race). OpenMW has no console command to
   change the player's sex, so the character must be created female.
6. As soon as you can move, open the console (the backtick key) and type:

       coc "Balmora, Ra'Virr: Mercader"

   You don't need to finish character creation.
7. Before you talk to anyone, open the journal and its topics list
   (Temas). Write down whether `forastero` and `pequeño consejo` are
   already listed. On a fresh character `forastero` should be missing.
   Only Balmora NPCs, the Camonna Tong and a few ashlanders answer it, and
   OpenMW teaches a topic only from a speaker who answers it. If the
   journal won't open yet during character creation, skip this step. A
   fresh character cannot know `forastero`.
8. Talk to Ra'Virr. He is the only NPC in the shop.
9. Read the greeting, then click `forastera`, then click
   `pequeña sugerencia`.

## Success

- The greeting reads `[PRUEBA] Bienvenida, forastera. ¿Quieres una pequeña
  sugerencia? Esto no debe ser enlace: forasterx.` No `@` or `#` shows.
- `forastera` and `pequeña sugerencia` are coloured as links.
  `forasterx` is plain text.
- Clicking `forastera` opens `forastero`: "Un forastero es cualquiera
  nacido y criado fuera de Morrrowind. Muchos dunmer creen...".
- Clicking `pequeña sugerencia` opens Ra'Virr's answer on
  `pequeño consejo`. A refusal line from him also counts: the link
  resolved.
- `forastero` (and `pequeño consejo`, if it was missing in step 7) now
  appear in Ra'Virr's topic list and in the journal's Temas. This is the
  "teaches the topic" check.

## Failure, and what each pattern means

| What you see | Likely cause |
|---|---|
| Ra'Virr gives his normal greeting | the character is male, `Espanol - Smoke.esp` did not load, it loads before the Spanish plugin, or the launcher rewrote the load order (check the `content=` lines after quitting) |
| `@forastera#` shows with the markers | the greeting came from somewhere else; report the exact text |
| No word is a link; all three are plain text | OpenMW did not find `Espanol - Morrowind.top`. That would point at the file name with spaces |
| `forastera` links, `pequeña sugerencia` is plain | the file loads but the accented row does not match; an encoding problem |
| `forasterx` is a link | something unexpected; report it |
| Links show, but `forastero` is not learned | the learning half fails; report the topic list before and after |

Don't look for a log line. OpenMW logs nothing when a `.top` is missing.
It throws only if the file exists but cannot be opened
(`components/translation/translation.cpp#Storage::loadData`).

## Report back

1. Male or female character, and race.
2. Was `forastero` in Temas before step 8? Was `pequeño consejo`?
3. The greeting text as shown, and which of the three words were links.
4. What each click opened.
5. Was `forastero` in the topic list and Temas afterwards?
6. A screenshot of the greeting, if convenient.

## Clean up

Restore the config: `mv ~/Library/Preferences/openmw/openmw.cfg.bak
~/Library/Preferences/openmw/openmw.cfg`. Or delete the 7 appended
lines. Discard the test save. The files under `scratch/20261016-smoke/` are
ignored by git.

## Source evidence

OpenMW `stable` tag `openmw-0.51.0`, commit
`f4bec41444214a7903bebd178389ca22ca13f646`, under `references/openmw/`.

- File name: `apps/openmw/engine.cpp` (Load translation data) calls
  `loadTranslationData` once per `content=` file. `Misc::stemFile`
  (`components/misc/pathhelpers.hpp`) strips only the last extension, so
  `Espanol - Morrowind.esp` gives `Espanol - Morrowind.top`. All rows go
  into one shared `mPhraseForms` map
  (`components/translation/translation.cpp#Storage::loadTranslationData`).
  So the test line may live in another plugin.
- Lookup: `Files::Collections::getCollection("top")` scans the top level of
  each `data=` folder (not BSAs). It keys files case-insensitively
  (`components/files/multidircollection.cpp`, `multidircollection.hpp`
  `CiComp`). So the `.top` need not sit beside the `.esp`.
- Encoding: each line has a trailing `\r` stripped, then goes through
  `mEncoder->getUtf8`, then is split at the first TAB
  (`translation.cpp#Storage::loadDataFromStream`). The encoder is set
  before loading (`engine.cpp`).
- Matching: `KeywordSearch::parseHyperText`
  (`apps/openmw/mwdialogue/keywordsearch.cpp`) cuts out `@...#` and maps
  the inner text through `topicStandardForm`. It does an exact,
  case-sensitive `std::map` find (`translation.cpp`), then lowercases the
  result. An unmapped word maps to itself.
- Painting: `apps/openmw/mwgui/dialogue.cpp` links a token only if its id
  is in `mTopicLinks`, which holds the actor's known topics.
- Learning: `DialogueManager::addTopicsFromText`
  (`apps/openmw/mwdialogue/dialoguemanagerimp.cpp`) runs the same parser.
  It learns a topic only if the actor has a response on it
  (`mActorKnownTopics`). The greeting calls it right after the response.
- Speaker: Ra'Virr (`ra'virr`, Khajiit, no script,
  `src/Espanol - Morrowind/19_Npc.json`) stands in
  `Balmora, Ra'Virr: Mercader`
  (`src/Espanol - Morrowind/30_Cell/2191_Balmora_Ra_Virr_Mercader.json`).
  He passes the `forastero` info that filters on `speaker_cell = Balmora`
  plus `NotLocal NoLore = 0`
  (`src/Espanol - Morrowind/31_Dialogue/3021_forastero.json`). The cell
  check is a case-insensitive prefix match
  (`apps/openmw/mwdialogue/filter.cpp#Filter::testActor`). A missing
  script makes `NotLocal` pass (`filter.cpp#Filter::testFunctionLocal`).
  `pequeño consejo` has an info with no speaker restriction that he also
  passes.
- Order: `ESM::InfoOrder::insertInfo`
  (`components/esm3/infoorder.hpp`) puts an info with empty `prev_id` at
  the head. The dialogue store iterates greetings in sorted id order
  (`apps/openmw/mwworld/store.hpp`, `Store<ESM::Dialogue>`). So `Greeting 0`
  is tried first, and this info first within it.

Only the game can verify this. The source supports every step above.
Nobody has yet watched the file load, the link render, the click open the
topic, or the topic get learned. The OpenMW unit tests cover only the
parse and phrase lookup
(`apps/openmw_tests/mwdialogue/testkeywordsearch.cpp`).
