# tes3-es

A meticulous Spanish translation of Morrowind, Tribunal, Bloodmoon and a growing list of popular plugins.

**OpenMW is required (for now).** We translate the text inside scripts
but don't recompile them. OpenMW compiles scripts from their text, so it
sees the Spanish; the original engine runs the old compiled English
(DEV-CORE-2).

## Goal

A Spanish-speaker should have a full, immersive, unbroken experience that
remains entirely in Spanish without the usual bugs and incompleteness of human
translations.

## Features

- Neutral Latin American Spanish (Mexican norms as a tie-breaker)
- Gendered language: player gender determines their faction titles, honorifics,
  adjectives, and more in NPC dialogue.
- Voices redubbed into Spanish
- Regular rounds of AI verification to catch new mistakes and corrections.

## What's translated

| Translation | Author | What it is | Zip |
|---|---|---|---|
| Morrowind, Tribunal, Bloodmoon | Bethesda Softworks | The whole game: dialogue, books, journal, menus, maps, voices | `tes3-es` |
| [Patch for Purists](https://www.nexusmods.com/morrowind/mods/45096) 5.0.7 | The Morrowind community, edited by Half11 | Fixes thousands of bugs in the original game's dialogue, quests, items and scripts | `pfp-es` |
| [Expansion Delay](https://www.nexusmods.com/morrowind/mods/47588) 1.3 | Half11 | Delays Tribunal's Dark Brotherhood attacks and gives Bloodmoon's conversation topics to a few people | `expansion-delay-es` |

Each mod translation needs `tes3-es` and replaces the English plugin; see
[Mod translations](#mod-translations).

## Install

You need the English game with both expansions, already set up in OpenMW.

1. Download `tes3-es-<version>.zip` from
   [Releases](https://github.com/danneu/tes3-es/releases) and unzip it
   anywhere.
2. Paste the contents of `pegar-en-openmw.cfg`, inside the folder, at the
   end of your `openmw.cfg`.
3. In the `data=` line you pasted, put the folder's full path.

`LEEME.txt` in the folder gives the same steps in Spanish, with where
`openmw.cfg` lives. To uninstall, remove the pasted block.

### Mod translations

Each mod translation (`pfp-es`, `expansion-delay-es`) is its own zip. It
ships a Spanish plugin under the English mod's file name, so it replaces
that plugin and mods that depend on it still load. Its `LEEME.txt` has the
steps; the order is what matters:

1. Remove the English mod's `content=` line from your `openmw.cfg`. The
   pasted block adds it back in the right place, and OpenMW refuses to
   start with it twice. For Expansion Delay, delete the English
   `Expansion Delay.ESP` too, or its English text can come back.
2. Paste the blocks at the end of `openmw.cfg` in this order: tes3-es,
   then pfp-es, then expansion-delay-es. A mod block before tes3-es's
   stops OpenMW from starting. Expansion Delay goes last because its
   records already carry Patch for Purists' fixes.
3. Patch for Purists only: keep the English mod's `data=` line, for its
   meshes and textures, and keep it before tes3-es's `data=` line, so the
   textures tes3-es translates show in Spanish. Expansion Delay needs
   nothing from the English download.

## Status

Every translation pass is done; releases are builds for testers. The
working board is [STATUS.md](STATUS.md).

## Spanish voice acting

<!-- voice-progress:start -->

![Voice acting progress](layers/core/voice/progress.svg)
<!-- voice-progress:end -->

## Credits

Upstream is "Ultimate Pack Traduccion Morrowind" v2.2 (2023-07-28). The
Morrowind translation was made by Josseh and Eiduk, and the Tribunal and
Bloodmoon translations by Clan DLAN. The upstream maintainers also made the
Spanish artwork this project keeps: maps, menu textures and journal buttons.
Their plugins were a starting point only: `layers/core/plugins/` was unpacked
from them once and is now the only source (DEC-0348). Git history keeps
the upstream plugins under `original/` (last in fc08b69d).

## Licence

The Spanish text this project wrote is under CC BY-NC-SA 4.0
(https://creativecommons.org/licenses/by-nc-sa/4.0/); the code is under MIT
(`LICENSE`). Bethesda's game data in the plugins stays Bethesda's, and the
font ships under the SIL Open Font License. The player notice is the
"CRÉDITOS Y LICENCIA" section of `layers/core/dist/LEEME.txt` (DEC-0469).

## Contributing

AI agents:

Read [AGENTS.md](AGENTS.md) first, then
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for the layout, setup, tools and
releases.
