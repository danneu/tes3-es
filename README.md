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

| Translation                                                               | Author                                    | What it is                                                                                           | Zip                  |
| ------------------------------------------------------------------------- | ----------------------------------------- | ---------------------------------------------------------------------------------------------------- | -------------------- |
| Morrowind, Tribunal, Bloodmoon                                            | Bethesda Softworks                        | The whole game: dialogue, books, journal, menus, maps, voices                                        | `tes3-es`            |
| [Patch for Purists](https://www.nexusmods.com/morrowind/mods/45096) 5.0.7 | The Morrowind community, edited by Half11 | Fixes thousands of bugs in the original game's dialogue, quests, items and scripts                   | `pfp-es`             |
| [Expansion Delay](https://www.nexusmods.com/morrowind/mods/47588) 1.3     | Half11                                    | Delays Tribunal's Dark Brotherhood attacks and gives Bloodmoon's conversation topics to a few people | `expansion-delay-es` |

The mod zips are optional. Each needs `tes3-es` and replaces the English
mod's plugin.

`tes3-es-completo` holds all three in one folder, plus `Fe de erratas
(es)`: our fixes to bugs in the original game that Patch for Purists
leaves alone. Where Patch for Purists fixed a bug its own way, its fix
stays. The errata ships only in this zip, since it is built for exactly
these plugins.

## Install

You need the English game with both expansions, already set up in OpenMW.
Download the zips you want from
[Releases](https://github.com/danneu/tes3-es/releases), then for each:

1. Unzip it anywhere.
2. Paste its `pegar-en-openmw.cfg` at the end of your `openmw.cfg`.
3. In the `data=` line you pasted, put the folder's full path.

Each folder's `LEEME.txt` gives its steps in Spanish. To uninstall, remove
the pasted block and the folder. For `pfp-es` or `tes3-es-completo`, also
put back `content=Patch for Purists.esm` right after
`content=Bloodmoon.esm`.

### With the mods

`pfp-es` holds only the Spanish `Patch for Purists.esm`. Patch for Purists'
meshes, textures and icons still come from the English download, so
install the English mod as usual and keep its `data=` line. Expansion Delay
is a plugin and nothing else, so `expansion-delay-es` replaces it whole:
delete the English `Expansion Delay.ESP`.

With both mods, the data and content lines of your `openmw.cfg` end up in
this order:

```
# The English game, as OpenMW's installer set it up
data="C:\Games\Morrowind\Data Files"
# The English Patch for Purists from nexusmods.com, for its meshes and textures
# (https://www.nexusmods.com/morrowind/mods/45096)
data="C:\Mods\Patch for Purists"
content=Morrowind.esm
content=Tribunal.esm
content=Bloodmoon.esm

# --- tes3-es: inicio ---
data="C:\Mods\tes3-es"
content=Morrowind (es).esp
content=Tribunal (es).esp
content=Bloodmoon (es).esp
fallback=...   (every fallback= line of tes3-es's pegar-en-openmw.cfg)
# --- tes3-es: fin ---

# --- pfp-es: inicio ---
data="C:\Mods\pfp-es"
content=Patch for Purists.esm
# --- pfp-es: fin ---

# --- expansion-delay-es: inicio ---
data="C:\Mods\expansion-delay-es"
content=Expansion Delay.ESP
# --- expansion-delay-es: fin ---
```

- The English Patch for Purists `data=` line comes before tes3-es's, so
  the textures tes3-es translates show in Spanish.
- There is no English `content=Patch for Purists.esm` or
  `content=Expansion Delay.ESP` line: each block adds its own, and OpenMW
  won't start with one twice.
- The blocks go tes3-es, then pfp-es, then expansion-delay-es. Expansion
  Delay goes last because its records already carry Patch for Purists'
  fixes.

### The complete zip

`tes3-es-completo` replaces the three zips above: remove their blocks
and folders first. It still needs the English Patch for Purists for its meshes and
textures, which we may not redistribute. Its one block loads everything,
the errata last:

```
data="C:\Games\Morrowind\Data Files"
data="C:\Mods\Patch for Purists"
content=Morrowind.esm
content=Tribunal.esm
content=Bloodmoon.esm

# --- tes3-es-completo: inicio ---
data="C:\Mods\tes3-es-completo"
content=Morrowind (es).esp
content=Tribunal (es).esp
content=Bloodmoon (es).esp
content=Patch for Purists.esm
content=Expansion Delay.ESP
content=Fe de erratas (es).esp
fallback=...
# --- tes3-es-completo: fin ---
```

As with the mod zips, the English Patch for Purists keeps its `data=`
line, before the bundle's, and loses its `content=` line. Delete the
English `Expansion Delay.ESP` and its `content=` line.

## Status

Every translation pass is done; releases are builds for testers. The
working board is [STATUS.md](STATUS.md).

## Spanish voice acting

<!-- voice-progress:start -->

![Voice acting progress](layers/core/voice/progress.svg)
<!-- voice-progress:end -->

## Credits

- **Game:** Morrowind, Tribunal and Bloodmoon are Bethesda Softworks'.
  This project is not affiliated with or endorsed by Bethesda.
- **Starting translation:** "Ultimate Pack Traducción Morrowind" v2.2.
  Josseh and Eiduk translated Morrowind; Clan DLAN translated Tribunal and
  Bloodmoon. Their Spanish maps, menu textures and journal buttons are
  still in use, but I've replaced just about every line of text.
- **Mods:** see [What's translated](#whats-translated) for each author.
- **Voices:** generated with AI (ElevenLabs).
- **Font:** TES3ES Cards, modified from OpenMW's MysticCards.

## Licence

- Our Spanish text: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
- Code: MIT ([LICENSE](LICENSE))
- Font: SIL Open Font License
- Bethesda's game data in the plugins stays Bethesda's.

## Contributing

Read [AGENTS.md](AGENTS.md) first, then
[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for the layout, setup, tools and
releases.
