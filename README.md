![Jiub: "Levántate. Eso es. Estabas soñando. ¿Cómo te llamas?"](layers/core/nexus/header.png)

# tes3-es

A meticulous Spanish translation of Morrowind, Tribunal, Bloodmoon and a growing list of popular plugins.

**OpenMW 0.51 or later is required (for now).** We translate the text
inside scripts but don't recompile them. OpenMW compiles scripts from
their text, so it sees the Spanish; the original engine runs the old
compiled English
([DEV-CORE-2](layers/core/DEVIATIONS.md#dev-core-2-scripts-carry-edited-source-over-the-masters-bytecode-2026-10-24)).

## Goal

A Spanish-speaker should have a full, immersive, unbroken experience that
remains entirely in Spanish without the usual bugs and incompleteness of human
translations.

## Features

- Neutral Latin American Spanish (Mexican norms as a tie-breaker)
- Gendered language: player gender determines their faction titles, honorifics,
  adjectives, and more in NPC dialogue.
- Voices and videos dubbed in Spanish
- Regular rounds of AI verification to catch new mistakes and corrections.

## What's translated

| Translation                                                               | Author                                    | What it is                                                                                           | Zip                    |
| ------------------------------------------------------------------------- | ----------------------------------------- | ---------------------------------------------------------------------------------------------------- | ---------------------- |
| Morrowind, Tribunal, Bloodmoon                                            | Bethesda Softworks                        | The whole game: dialogue, books, journal, menus, maps, voices                                        | `tes3-es`              |
| [Patch for Purists](https://www.nexusmods.com/morrowind/mods/45096) 5.0.7 | The Morrowind community, edited by Half11 | Fixes thousands of bugs in the original game's dialogue, quests, items and scripts                   | `patch-for-purists-es` |
| [Expansion Delay](https://www.nexusmods.com/morrowind/mods/47588) 1.3     | Half11                                    | Delays Tribunal's Dark Brotherhood attacks and gives Bloodmoon's conversation topics to a few people | `expansion-delay-es`   |

The mod zips are optional. Each needs `tes3-es` and the English mod, which
stays installed: its Spanish plugin (`Patch for Purists (es).esp`,
`Expansion Delay (es).esp`) loads on top of it.

Each mod zip is built for the exact English version in the table, the one
the layer pins. OpenMW finds a plugin's master by file name only, so a
newer English version loads under ours with no warning: what its author
changed or added can show in English, and an object its author moved can
show twice. Each `LEEME.txt` names the version it is built for.

Each zip also ships its "correcciones extra": our fixes to bugs in the
original game, in a plugin of their own that loads right after the zip's
other plugins (`Morrowind - correcciones extra (es).esp`,
`Patch for Purists - correcciones extra (es).esp`). A mod's one keeps the
mod's own fix wherever the mod fixed a bug its own way; a mod zip with
nothing to add ships none. Many of these fixes are also in
[Patch for Purists](https://www.nexusmods.com/morrowind/mods/45096),
which fixes far more. To play without them, delete every
`correcciones extra` line, `tes3-es`'s and each mod's, or untick
`tes3-es`'s in the launcher: a mod's one cannot load without it.

`tes3-es-completo` holds every zip's content in one folder.

`tes3-es` goes on its Nexus Mods page, with each mod zip as an optional
file. A mod zip may later move to a Nexus Mods page of its own. The
complete zip ships only with the GitHub releases.

## Install

You need the English game with both expansions, already set up in OpenMW.
For each mod you want in Spanish, install the English mod as its author
says and leave it enabled. Then for each zip:

1. Unzip it anywhere.
2. Paste its `pegar-en-openmw.cfg` at the end of your `openmw.cfg`.
3. In the `data=` line you pasted, put the folder's full path.

Each folder's `LEEME.txt` gives its steps in Spanish. To uninstall, remove
the pasted block and the folder. The English mods stay as they were.

### With the mods

Each mod zip holds only its Spanish plugins. Patch for Purists' meshes,
textures and icons still come from the English download, and the English
plugins stay in the load order: ours restate every record they write.

With both mods, the data and content lines of your `openmw.cfg` end up in
this order:

```
# The English game, as OpenMW's installer set it up
data="C:\Games\Morrowind\Data Files"
# The English mods from nexusmods.com, installed as their authors say
# (https://www.nexusmods.com/morrowind/mods/45096,
#  https://www.nexusmods.com/morrowind/mods/47588)
data="C:\Mods\Patch for Purists"
data="C:\Mods\Expansion Delay"
content=Morrowind.esm
content=Tribunal.esm
content=Bloodmoon.esm
content=Patch for Purists.esm
content=Expansion Delay.ESP

# --- tes3-es: inicio ---
data="C:\Mods\tes3-es"
content=Morrowind (es).esp
content=Tribunal (es).esp
content=Bloodmoon (es).esp
content=Morrowind - correcciones extra (es).esp
fallback=...   (every fallback= line of tes3-es's pegar-en-openmw.cfg)
# --- tes3-es: fin ---

# --- patch-for-purists-es: inicio ---
data="C:\Mods\patch-for-purists-es"
content=Patch for Purists (es).esp
content=Patch for Purists - correcciones extra (es).esp
# --- patch-for-purists-es: fin ---

# --- expansion-delay-es: inicio ---
data="C:\Mods\expansion-delay-es"
content=Expansion Delay (es).esp
# --- expansion-delay-es: fin ---
```

- The English Patch for Purists `data=` line comes before tes3-es's, so
  the textures tes3-es translates show in Spanish.
- Each Spanish plugin masters its English mod, so OpenMW refuses to start
  when the English mod is missing or loads after it. The English mod may
  load before or after tes3-es's plugins.
- The blocks go tes3-es, then patch-for-purists-es, then
  expansion-delay-es. Expansion Delay goes last because its records
  already carry Patch for Purists' fixes.

### The complete zip

`tes3-es-completo` replaces the three zips above: remove their blocks
and folders first. It still needs both English mods, installed as above:
Patch for Purists for its meshes and textures, which we may not
redistribute, and both for the plugins ours load on. Its one block loads
everything in the same order:

```
data="C:\Games\Morrowind\Data Files"
data="C:\Mods\Patch for Purists"
data="C:\Mods\Expansion Delay"
content=Morrowind.esm
content=Tribunal.esm
content=Bloodmoon.esm
content=Patch for Purists.esm
content=Expansion Delay.ESP

# --- tes3-es-completo: inicio ---
data="C:\Mods\tes3-es-completo"
content=Morrowind (es).esp
content=Tribunal (es).esp
content=Bloodmoon (es).esp
content=Morrowind - correcciones extra (es).esp
content=Patch for Purists (es).esp
content=Patch for Purists - correcciones extra (es).esp
content=Expansion Delay (es).esp
fallback=...
# --- tes3-es-completo: fin ---
```

As with the mod zips, the English Patch for Purists `data=` line comes
before the bundle's.

## Status

Every translation pass is done. Releases up to 0.0.6 were builds for
testers; 0.0.7 is the first public one, on
[Nexus Mods](https://www.nexusmods.com/morrowind/mods/60800). The working
board is [STATUS.md](STATUS.md).

## Spanish voice acting

<!-- voice-progress:start -->

![Voice acting progress](layers/core/voice/progress.svg)
<!-- voice-progress:end -->

## Credits

- **Game:** Morrowind, Tribunal and Bloodmoon are Bethesda Softworks'.
  This project is not affiliated with or endorsed by Bethesda.
- **Mods:** see [What's translated](#whats-translated) for each author.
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
