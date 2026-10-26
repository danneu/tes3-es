# tes3-es

A meticulous Spanish translation of Morrowind, Tribunal, Bloodmoon and a growing list of popular plugins.

**OpenMW is required.** The plugins run only on OpenMW, not on the
original engine (DEV-CORE-2).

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

A mod's translation, such as `expansion-delay-es`, installs the same way
over the English mod, with its block pasted after tes3-es's.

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

Read [AGENTS.md](AGENTS.md) first, then
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for the layout, setup, tools and
releases.
