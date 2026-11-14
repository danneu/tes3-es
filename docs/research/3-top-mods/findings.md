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
