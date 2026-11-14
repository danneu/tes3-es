# Findings

### F1 -- other translations that use OpenMW's sidecar files

- Status: recorded; three gaps open (see Uncertainty).
- Date and investigator: 2026-11-13, the session model.
- Commit and worktree state: `764fbbef`, clean.
- Commands, inputs, or reproduction: web searches for `.cel`, `.top` and
  `.mrk` with Morrowind and OpenMW; `gh api repos/<owner>/<repo>/readme`
  and `gh api repos/<owner>/<repo>/contents/<path>` for the files named
  below; `gh pr view 59 --repo munument1/Morrowind-OpenMW-KR`.
- Observation, Korean (https://github.com/munument1/Morrowind-OpenMW-KR):
  - Its README and `translations/openmw-kr/README.md` say cells, door
    targets and region references keep their English ids, and a
    `<stem>.cel` beside each plugin maps the English name to the Korean
    one. It covers the base game, the official plugins, Tamriel Data,
    Project Cyrodiil and Skyrim: Home of the Nords.
  - `translations/openmw-kr/cyr-main/26.09a/Cyr_Main.cel` holds one
    `English<TAB>Korean` row per line, regions included.
  - The sidecar files are UTF-8 with a BOM, read through its engine patch
    0002. It adds a fourth file, `.jrn`, for journal topic links.
  - A mod's translation replaces the mod's ESM with a file of the same
    name (pull request 59). No separate plugin is added.
  - The mod notes count translated fields: Tamriel Data 25,788, Project
    Cyrodiil 15,035, Skyrim: Home of the Nords 8,202; and `.cel` rows: 2,
    552 and 431. They say 985 mod cell names were built from a table of
    repeated name parts, and that 157 topic forms are translated but not
    linked, held in a `sidecar_holds.json` per mod with the reason (too
    short, or a clash with a base-game link).
  - Its README names Tamriel Rebuilt 26.11.2 as its base on 2026-11-11;
    the mod data in pull request 59, merged 2026-11-02, is for 26.08 and
    26.09a.
- Observation, Ukrainian
  (https://github.com/pyvkules/morrowind-ukrainian-translation-public):
  - Its README says an installer finds OpenMW, takes the player's copy of
    the game and translates it, and that opening the OpenMW launcher
    resets the lines the installer wrote to `openmw.cfg`.
  - `PROGRESS.md` says it builds `Morrowind.top` from `@form#` marks,
    counts place names as 0 of 1,647 done because the cell name is the id
    scripts and doors use, and notes that the engine loads `.cel`.
- Observation, Russian: OpenMW issue 7297
  (https://gitlab.com/OpenMW/openmw/-/issues/7297) describes `.top` and
  `.mrk` as files of the Russian release. The Nexus page of Cel Data
  Module (https://www.nexusmods.com/morrowind/mods/56430) describes an
  MWSE helper that merges every active plugin's `.cel` for Lua mods.
  OpenMW issue 8725 (https://gitlab.com/OpenMW/openmw/-/issues/8725) asks
  for a localized cell name in Lua.
- Observation, others:
  - The Runtime Localization Fork
    (https://github.com/homoklikus/OpenMW-Runtime-Localization-Fork) is a
    fork of OpenMW 0.51.0 that, by its README and Nexus page, replaces
    shown text at run time from YAML sidecar files and changes no record.
  - The Nexus page of a Polish translation of Dynamic Actors
    (https://www.nexusmods.com/morrowind/mods/60101) says it uses OpenMW's
    own Lua localization and needs no fork.
  - Nexus pages of recent OpenMW Lua mods credit contributed translations
    (Survival Mode, Russian; Bullseye, Chinese).
  - The Polish route renames the cell records with yampt
    (https://github.com/raffll/yampt).
- Inference: of the projects found, only the Korean one shows cell names
  through `.cel` rows over English ids. Its other choices (UTF-8 sidecars,
  `.jrn`, same-name ESM) depend on its own engine build or on replacing
  the mod's file.
- Uncertainty:
  - Tamriel Rebuilt RU: its archive was not opened. A Tamriel Rebuilt
    forum thread about a `TR_Mainland.cel` load error on the Russian game
    suggests it ships `.cel` files; that is not confirmed.
  - The Korean check tool `translations/openmw_kr_replacement.py` was not
    read; only its README's description of the checks was.
  - The fork's sidecar format and matching rule are not in its README;
    its wiki was not read.
- Next action: T5.

### F2 -- what our tree already does for a mod layer

- Status: recorded.
- Date and investigator: 2026-11-13, the session model.
- Commit and worktree state: `764fbbef`, clean.
- Commands, inputs, or reproduction: read `docs/checks.md#cell-names`,
  `docs/DEVELOPMENT.md#the-release-folder` and `STATUS.md`; `ls layers`;
  `rg -n -i "new version|re-?pin" tools/mods`;
  `rg -n -i "suffix|after the comma|prefix|component" tools/tree/cell_names.py tools/tree/cell_table.py`.
- Observation:
  - `docs/checks.md#cell-names` says a mod layer's `cell-names.tsv` key
    may not be a name a master spells nor one another layer's table keys,
    and its value may not be a name already shown.
  - `tools/mods/store.py`'s module text says a field whose English moved
    on a re-pin is stale.
  - `docs/DEVELOPMENT.md#the-release-folder` says a mod layer's plugin
    loads on top of the English mod, which the player keeps, and that an
    `in_parent` layer's `content=` line ships commented out for the player
    to uncomment.
  - `ls layers` lists core and ten mod layers. None is a Lua mod.
  - The `rg` for logic that compares parts of cell names returned nothing
    in the two files.
- Inference: the clash checks and the version carry-over that the Korean
  project built are in place here. A layer for a Lua mod, a check on
  shared name parts, and anything that edits the player's load order are
  not.
- Uncertainty: the `rg` covered two files. A check elsewhere under
  `tools/checks/` could compare name parts under other words; T3 looks
  before it counts.
- Next action: T1 to T4.

### F3 -- candidate mods from Nexus Mods and the MOMW lists (T1, part)

- Status: partial. The Reddit pass, the per-mod text counts and the
  permissions lines are open.
- Date and investigator: 2026-11-13, the session model.
- Commit and worktree state: `764fbbef` plus this doc, uncommitted.
- Commands, inputs, or reproduction:
  - Nexus Mods: a POST to `https://api.nexusmods.com/v2/graphql`, no
    login, with the query `mods(filter:{gameDomainName:{value:"morrowind",
    op:EQUALS}}, sort:{endorsements:{direction:DESC}}, count:80,
    offset:N)`, read for ranks 1 to 160; the same with
    `categoryName` "Quests and Adventures" for 30 rows; the same with
    `name` "Rebirth" (`op:WILDCARD`).
  - MOMW: a subagent read `https://modding-openmw.com/lists/expanded-vanilla/`,
    `/lists/i-heart-vanilla/` and `/lists/i-heart-vanilla-directors-cut/`.
- Observation, Nexus Mods (rank by endorsements of 16,581 mods;
  endorsements; downloads):
  - Most of the first 160 have no text: tools, textures, meshes, bodies.
  - Those with text, or that restate records with text: Tamriel Rebuilt
    (6; 22,674; 1,112,677), Tamriel_Data (10; 15,760; 937,690), Patch for
    Purists (11), Morrowind Comes Alive (13; 13,385; last file 2015),
    Morrowind Rebirth (14; 12,931; 432,119; version 7.2, updated
    2026-10-23), Graphic Herbalism - MWSE and OpenMW Edition (23; 7,377;
    692,472), Expansion Delay (32), OAAB_Data (35; 5,533; 557,800),
    Unofficial Morrowind Official Plugins Patched (36; 5,443; 320,541),
    Skyrim Home Of The Nords (38; 5,188; 325,095), Project Cyrodiil (48;
    4,364; 269,790), Official Plugins (50), Welcome to the Arena (76),
    Rise of House Telvanni (82; 2,853; 221,299), Beautiful Cities of
    Morrowind (91; 2,704; 525,528), Yet Another Guard Diversity (96), The
    Publicans (105), Solstheim - Tomb of the Snow Prince (109; 2,281;
    370,686), Mines and Caverns (110), Half11's Misc Mods (115), Djangos
    Dialogue (147), Bloodmoon Rebalance (153), Tribunal Rebalance (160).
  - Top of "Quests and Adventures": Rise of House Telvanni (2,853), The
    Doors of Oblivion (1,259), Cutting Room Floor (981; 289,123
    downloads), Tamriel Rebuilt Introduction Quest (883), AFFresh (875),
    Imperial Legion Expansion (833).
  - A Spanish Rebirth already exists: `Morrowind_Rebirth_ES` (mod 50537,
    uploader ZWolol, version 7.2, updated 2026-11-08, 44 endorsements,
    3,047 downloads). The same uploader has RU and DE ones.
- Observation, MOMW: Expanded Vanilla states 459 mods, I Heart Vanilla 24,
  its Director's Cut 38; all need OpenMW 0.51. Morrowind Rebirth is in
  none of the three.
  - I Heart Vanilla's entries with text: Patch for Purists, Expansion
    Delay, Unofficial Morrowind Official Plugins Patched, Jammings Off,
    Graphic Herbalism, Friendly Autosave. The Director's Cut adds
    Tamriel_Data, Tamriel Rebuilt, Project Cyrodiil, Skyrim Home Of The
    Nords, AFFresh, the Tamriel Rebuilt Introduction Quest and Wilhelm of
    the Aedra.
  - Expanded Vanilla's Gameplay, Balance, Combat and User Interface groups
    are mostly mods named "(OpenMW)", that is Lua mods; it lists 33 quest
    mods and 13 faction mods.
- Inference:
  - All-time endorsements mostly rank mods with nothing to translate, so
    the count of mods with text in the top 160 is small. This supports the
    competing reading of H1, not H1 itself.
  - The players split into two groups. MOMW lists build on Patch for
    Purists and Tamriel Rebuilt. Rebirth is outside them and tells its
    players to use neither (F7).
- Uncertainty:
  - Reddit, the owner's preferred source, was not read: `curl` got a 403,
    the search tool refuses the domain, and the Chrome extension was not
    connected.
  - The API gave no way to rank by recent downloads; a `createdAt` filter
    returned zero rows.
  - The subagent read part of Expanded Vanilla (player homes,
    randomizers, mod patches, user interface) from a summary, not the page
    text.
  - Which mods are Lua mods with l10n files is inferred from names.
- Next action: the Reddit pass once Chrome is connected (T6); then text
  counts for the mods D1 ranks first.

### F7 -- Morrowind Rebirth 7.2, from its files

- Status: recorded.
- Date and investigator: 2026-11-13, the session model.
- Commands, inputs, or reproduction: the owner's copy at
  `~/Games/morrowind/mods/morrowind-rebirth-7.2`, from
  https://www.moddb.com/mods/morrowind-rebirth/downloads/release-morrowind-rebirth-72
  (`Morrowind Rebirth [Main].ESP` sha256 `e1d2bc68...`, the same as the
  copy in the owner's Downloads folder). `tes3conv` on the main plugin,
  then a count by record type; `Documents/Morrowind Rebirth - Readme.odt`
  and the two `Readme.txt` files read.
- Observation:
  - Plugins: `Morrowind Rebirth [Main].ESP` (57 MB, masters the three
    English masters), six small `[Addon]` plugins, and an alternate main
    plugin that replaces the first.
  - The main plugin holds 20,615 records: 3,426 NPCs, 2,382 cells (1,319
    interiors), 765 books (1,944,989 characters), 1,174 dialogue lines
    (174,337 characters) under 212 topics, 152 scripts, and about 6,900
    named items, spells, creatures, containers and doors.
  - Readme section 8: "You are free to create add-ons, patches, translate
    the mod in part or translate it as a whole."
  - Readme 5.7.3 lists Patch for Purists as incompatible and says to use
    the bundled `Morrowind Patch Project v1.6.6 [For Rebirth].esm`.
    Section 5.4 does not recommend Tamriel Rebuilt. Section 5.3 says it
    works with OpenMW.
  - `Compability Patches/` holds whole replacement plugins "[For
    Rebirth]" for Siege at Firemoth, Project Cyrodiil, Skyrim Home of the
    Nords, Uvirith's Legacy and Julan; its readme says to use each instead
    of the mod's own plugin.
- Inference:
  - The mod's own terms allow a translation.
  - Most of the 20,615 records are likely the masters' records restated
    with changes, so a lean layer (TOOL-0636) would carry far fewer. That
    is not measured.
  - A Rebirth player cannot use our Patch for Purists layer, and our
    Firemoth layer is built for a different Firemoth plugin than the one
    Rebirth ships.
- Uncertainty: how many records and how much text are new rather than
  restated; whether our errata still apply over Rebirth's patch plugin;
  how `Morrowind_Rebirth_ES` (F3) was made and on which Spanish base game.
- Next action: T7.

### F9 -- Rebirth 7.2 against the English masters (T7, part)

- Status: recorded; the errata question of T7 is open.
- Date and investigator: 2026-11-13, the session model.
- Commands, inputs, or reproduction: `tes3conv` on the three English
  masters in `$MW_DATA` and on `Morrowind Rebirth [Main].ESP` (F7). Each
  Rebirth record is keyed by `tools/mods/source.py#keyed` and looked up in
  the masters, last master winning. "Text" is a record's name and its
  text field; for a script, its source.
- Measurements (records; characters of text):
  - New, in no master: 6,715 records, 3,747 of them named. Among them 960
    NPCs, 499 dialogue lines (50,550), 164 books (100,767), 186 cells, 137
    scripts (196,100 of source), 27 topics, and about 2,400 named items,
    spells, creatures, containers, doors and activators.
  - A master's record with other text: 2,374 records. Among them 529
    dialogue lines (109,960), 141 books (402,388), 467 misc items, 227
    potions, 220 spells, 183 armor pieces, 154 containers, 123 clothes, 15
    scripts.
  - A master's record with the same text: 11,526 records.
- Observation: more than half of the main plugin restates a master's
  record without touching its name or text.
- Inference: a lean Rebirth layer is a fraction of the base game: on the
  order of 3,700 new names, 2,400 records to re-read against core's
  Spanish, 500 new lines and 164 new books. For the 2,374 changed records
  the characters counted are the whole text, not the changed part, so the
  work is smaller than the 572,099 characters suggest.
- Competing interpretations: an interior that Rebirth renames is keyed by
  its new name and so counts as new, not changed; some of the 186 new
  cells may be renames.
- Uncertainty: the six `[Addon]` plugins, the alternate main plugin and
  the bundled patch plugin are not counted. Script source is counted
  whole; only its message strings are shown text.
- Next action: the rest of T7 (the errata over Rebirth's patch plugin,
  and how many of the new cells are renames).

### F10 -- what each extra Rebirth file is for (T8)

- Status: recorded.
- Date and investigator: 2026-11-13, the session model.
- Commit and worktree state: `15458cd4`.
- Commands, inputs, or reproduction: `tes3conv` on each plugin of the
  owner's Rebirth 7.2 copy (F7), on the three English masters, and on
  `Patch for Purists.esm` from `~/Games/morrowind/mods/patch-for-purists`.
  Records are keyed by `tools/mods/source.py#keyed`. A record is "new"
  when its key is in no earlier file, has "other text" when its name or
  text differs, and "other values" when only something else differs.
- Observation, the add-ons (each compared with the masters plus the main
  plugin):
  - Game Settings: 75 game settings, values only. Skills: 19 skills,
    values only. Neither adds or changes a string.
  - Birthsigns: 9 birthsigns re-pointed, 9 new spells with names. Races:
    10 races re-pointed, 31 new spells with names.
  - Tools: 36 tool names reworded so they sort by kind
    ("Apprentice's Alembic" becomes "Alembic: Apprentice's").
  - Mercenaries: 10 new NPCs, 250 new dialogue lines under 14 new topics,
    19 scripts, 4 spells; it also edits 11 cells.
- Observation, the alternate main plugin: against the main plugin it has
  no new record and no record with other text. 50 records differ in
  values only: 23 land records, 21 NPCs, 4 magic effects, 2 creatures.
- Observation, `Morrowind Patch Project v1.6.6 [For Rebirth].esm`:
  - An ESM of 12,761 records whose header still reads "Morrowind Patch
    v1.6.6 20140803". Its masters are the three English masters.
  - It shares 6,019 record keys with Patch for Purists 5.0.7 (10,201).
  - Its records that carry text, by where that text already exists:
    5,905 equal a master; 1,901 equal Patch for Purists word for word;
    696 are overridden by Rebirth's main plugin, which loads later; 533
    differ from both the master and Patch for Purists; 696 change a
    master's text where Patch for Purists leaves it alone (549 lines, 145
    doors); 1,009 are dialogue lines in neither.
- Observation, `Siege at Firemoth [For Rebirth].esp`: its header says
  "[UMOPP Patched]". Against the official plugin it has 2 new records (an
  NPC and a line), 1 script with other text and 35 records with other
  values; 106 are identical.
- Observation, the other "[For Rebirth]" files replace Project Cyrodiil,
  Skyrim Home of the Nords, Uvirith's Legacy and Julan. They were not
  dumped.
- Inference:
  - One Spanish layer can serve the main plugin and its alternate only if
    it restates none of the 50 records that differ, or the alternate's
    player loses that plugin's point (enchanting limits, merchant gold).
  - The patch plugin is not a small add-on. About 2,240 of its texts (533,
    696 and 1,009) exist nowhere in our tree and need translating or a
    ruling; 1,901 can take our Patch for Purists layer's Spanish, and
    5,905 take core's.
  - The patch plugin is the 2014 Morrowind Patch Project, edited. Core's
    errata and our Patch for Purists layer were judged against Patch for
    Purists (DEC-0477), not against it, so neither carries over unread.
  - Our Firemoth layer nearly fits Rebirth's Firemoth plugin; it differs
    by a handful of records.
  - A player can switch each add-on on or off, so each needs its own
    Spanish plugin or the Spanish must not depend on it.
- Uncertainty: a record whose "other values" include a text field that is
  neither name nor text (a description) would be counted under values. A
  second pass over every string field of the add-ons found only the name
  and text changes above, but the patch plugin was not given that pass.
  What the 1,009 lines in neither source are (new fixes, or lines the
  patch splits) was not read.
- Next action: roadmap A1, the plan.

### F11 -- measurements made while drafting the Rebirth plan

- Status: recorded from the planner's report; its scripts were not rerun.
- Date and investigator: 2026-11-13, a planning subagent.
- Commands, inputs, or reproduction: the plan's evidence section,
  `docs/plans/wip/261113-1846-rebirth-layers.md`.
- Observation:
  - Of the 50 records in which the two main plugins differ (F10), the 21
    NPCs differ only in a mesh value OpenMW reads alike. Six differ in
    values and also carry Spanish text core writes: 4 magic effects
    (enchanting flags, with descriptions) and 2 creatures (gold, with
    names).
  - None of Rebirth's 186 new interiors is a renamed master interior. Two
    unnamed master exteriors gain names, and two regions are new.
  - Counted by string, not by record, the patch plugin has 2,363 strings
    found nowhere in our tree, 2,376 equal to Patch for Purists, and 220
    that the main plugin always overrides.
  - Every Rebirth plugin, add-ons included, masters only the English
    masters.
- Inference: D7 cannot hold as worded for the six records: our plugin
  must restate them, so its values win for both variants. This supersedes
  F10's count of about 2,240 and its open question on renamed cells.
- Next action: the owner's call on the six records, in the plan.

### F12 -- how the Korean project handles topics, and what stock OpenMW allows

- Status: recorded.
- Date and investigator: 2026-11-13, the session model.
- Commands, inputs, or reproduction: read
  `translations/openmw_kr_replacement.py` of
  https://github.com/munument1/Morrowind-OpenMW-KR whole; read
  `apps/openmw/mwgui/dialogue.cpp` and
  `apps/openmw/mwdialogue/dialoguemanagerimp.cpp` of OpenMW's master
  branch for every use of `topicKeyword`.
- Observation, the Korean mod data:
  - Its build refuses a row for a `DIAL`, `CELL` or `SCPT` record: topic
    ids, cell ids and scripts stay English. Only names, dialogue text and
    book text change.
  - Spanish-style inflected or translated forms reach the English topic
    through sidecar rows: `.top` and `.jrn` map a shown form to the English
    topic id, `.mrk` maps the English topic id to one Korean search word.
  - Its checks on those rows: no key twice, case folded; every target is
    a real topic of the plugin; every `.mrk` pair has its `.top` and
    `.jrn` pair. The clash with base-game links that its README mentions
    is not in this tool; the clashing and too-short forms were left out of
    the files by hand and listed in `sidecar_holds.json`.
  - Its own README says the `.mrk` word does not change the title in the
    topic list.
- Observation, stock OpenMW: `DialogueWindow` adds each topic to the list
  under the topic's own name and uses `topicKeyword` only to seed the
  text search. `DialogueManager` does the same for learning topics.
- Inference:
  - The Korean project has no collision system. What protects it is that
    it never renames a topic, so a mod's line, filter or `AddTopic` always
    finds its topic. That is the rule DEC-0634 gave our cells.
  - The price in stock OpenMW is an English title in the topic list for
    every topic. The engine has no row that shows another name for a
    topic, as a `.cel` row does for a cell.
  - Our tree renames topics (DEC-0004). A mod we have no layer for still
    writes under the English topic id, so its lines do not join the
    Spanish topic. This is not measured; H6 states it.
- Next action: T9.

### F13 -- core with an English mod and no layer: the mod's topic lines are lost (T9)

- Status: recorded from a replay of the merge; not seen in the game.
- Date and investigator: 2026-11-13, the session model.
- Commands, inputs, or reproduction: `tools/mods/merge.py#load` over
  tes3conv dumps of the three English masters, the three core plugins of
  the installed 0.0.9 release (`~/Games/morrowind/mods/tes3-es`) and
  `Morrowind Rebirth [Main].ESP` (F7), in two orders: the mod after
  core's plugins, and before them.
- Measurements:
  - Core removes the English id of 1,662 of the masters' 2,098 topics and
    keeps 436 as they are.
  - Rebirth's main plugin writes 773 topic lines: 634 under 144 master
    topics core renames, 49 under master topics core keeps, 90 under 27
    topics of its own. Three of its `AddTopic` calls name a renamed topic.
  - Mod after core: 143 English topics stand again beside their Spanish
    ones, holding only the mod's 634 lines.
  - Mod before core: core's DELETED topic records erase all 144 with the
    mod's lines; no English topic stands.
  - In both orders the mod's 27 own topics are live and the merge reports
    no problem.
- Inference: H6 holds. Whatever the order, the 634 lines never join the
  Spanish topic, so the player hears the unmodded Spanish line and any
  result script on the mod's line never runs. After core, 143 stray
  English topics exist too, reachable through the mod's own English text
  and its three `AddTopic` calls. Nothing warns the player.
- Competing interpretations: the replay is a model of the engine; the
  `merge-order` check holds it equal to the engine's order for our own
  builds, not for this content list.
- Uncertainty: how many of the 634 lines carry a result script or differ
  from the master's line in more than wording was not counted. No other
  mod of D1 was replayed.
- Next action: D10.

### F14 -- the size of an engine row that sets a topic's shown title (D10)

- Status: recorded from source and from upstream's tracker; no patch was
  written or built.
- Date and investigator: 2026-11-13, the session model and one subagent.
- Commands, inputs, or reproduction: `rg` for `mStringId`, `topicKeyword`
  and `translateCellName` over `references/openmw` at tag
  `openmw-0.51.0` (commit f4bec41); `cmp` of
  `components/translation/translation.cpp` and its header between that tag
  and `master`; the GitLab API of OpenMW/openmw for issues and merge
  requests; the commits of two forks on GitHub.
- Observation, stock OpenMW:
  - A topic's shown name is its id in four places:
    `apps/openmw/mwgui/dialogue.cpp#DialogueWindow::updateTopicsPane` (the
    list, fed by
    `apps/openmw/mwdialogue/dialoguemanagerimp.cpp#DialogueManager::getAvailableTopics`),
    `dialoguemanagerimp.cpp#DialogueManager::executeTopic` (the title above
    a reply), `apps/openmw/mwdialogue/topic.cpp` (one name field feeds the
    journal's topic list, index and headers) and
    `apps/openmw/mwlua/dialoguebindings.cpp` (Lua's `name`).
  - `components/widgets/list.hpp#MWList` keeps one string per item as both
    label and key.
  - Saves hold topics by id.
  - `master` has the same translation files as the tag, byte for byte.
  - A `.mrk` row maps a topic id to one search word, and a `.top` row maps
    the text of an `@...#` link to a topic id
    (`apps/openmw/mwdialogue/keywordsearch.cpp#KeywordSearch::parseHyperText`).
- Observation, forks:
  - The Runtime Localization Fork
    (https://github.com/homoklikus/OpenMW-Runtime-Localization-Fork, commit
    8acb1f6d of 2026-08-27) shows a translated topic title and sends the
    original id. That part is some 70 to 80 lines: the list, the journal
    view model, `MWList` with a label apart from its key, one line for the
    reply title, and a lookup in the translation storage.
  - The Korean engine fork does not do this. Its base game uses Korean
    topic ids; only its mod data keeps English ids (F12).
- Observation, upstream:
  - No issue or merge request asks for a topic title apart from its id.
  - Maintainers describe `.cel`, `.top` and `.mrk` as support for the
    Russian release and copy its `Text.dll`
    (https://gitlab.com/OpenMW/openmw/-/issues/7297, closed 2026-02-25 by
    merge request 5146, which added `.mrk`). That release has no title row.
  - Record localisation in general was put off:
    https://gitlab.com/OpenMW/openmw/-/issues/6320 (open since 2021) and
    merge request 1804 (closed 2022-07-09), with maintainers pointing at a
    later data format or at Lua.
- Inference:
  - The engine change is small and breaks no save by itself. The fork is
    proof it works.
  - Whether upstream takes it is uncertain. It would be the first row type
    the Russian release does not have, and a reviewer may point at issue
    6320 instead. An issue asked before any code is the cheap test.
  - With English topic ids our links are a remap in the build, not record
    edits: today's Spanish id becomes the topic's `.mrk` word, and each
    `.top` row targets the English id.
  - A fork of ours as an optional download does not solve H6: data that
    still works on stock OpenMW must keep Spanish ids, and then the fork
    changes nothing.
- Uncertainty: forum.openmw.org could not be opened (a bot check). The
  line counts are the fork's, not a patch of ours against 0.51.0. Whether a
  `.mrk` word that is a whole Spanish phrase matches as our Spanish id does
  now was not tested.
- Next action: D10; the owner decides whether to ask upstream.

### F15 -- upstream's threads: no rejection of a title row, and `.mrk` cannot carry it (D10)

- Status: recorded from the full threads of two issues; merge request
  1804 is known only from the summary in F14.
- Date and investigator: 2026-11-13, the session model.
- Commands, inputs, or reproduction: GitLab's public GraphQL API for every
  comment of https://gitlab.com/OpenMW/openmw/-/issues/6320 and
  https://gitlab.com/OpenMW/openmw/-/issues/7297, read whole.
- Observation, issue 6320:
  - It proposed a shown name for Dialogue and interior Cell records in a
    new `FNAM` subrecord. Nobody objected to that part by itself.
  - The objections (akortunov, psi29a, 2021-11-03) were to the system as
    a whole: the localised releases' ESM files differ from the English
    ones, so it would split their mods from the rest; a modder who also
    supports Morrowind.exe would not use it; so it belongs in a later
    data format for new games.
  - psi29a, same day: it could work for a new translation that starts
    from the English game, and named Dutch as the example. That is our
    case.
  - akortunov, 2021-11-09: the Russian release keeps original cell names
    and stores the shown ones in `.cel`.
- Observation, issue 7297:
  - The Russian release's topic ids are Russian. Its `.mrk` rows map a
    Russian topic id to an English keyword, so that an English mod's text
    links to the Russian topic. Its `.top` rows map the English id back.
- Inference:
  - A title row was never proposed alone, so never rejected alone.
  - Showing a topic's `.mrk` value as its title would turn the Russian
    release's topic list English. The title needs a file of its own.
  - The objection most likely to come back is "an OpenMW-only feature
    that Morrowind.exe mods cannot use".
- Uncertainty: comments on merge requests 620, 1245 and 1804 were not
  read here.
- Next action: D10.
