# tes3-es

A meticulous Spanish translation of Morrowind, Tribunal, Bloodmoon and a growing list of popular plugins.

**OpenMW is required.** The plugins carry edited script source without
recompiled bytecode. OpenMW compiles the source when it loads a plugin; the
original engine runs only the embedded `SCDT` bytecode, which still holds the
old strings and cell names.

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

## Status

Every translation pass is done, and 0.0.6 is a private build for testers.
A public release waits on a licence, listed in STATUS.md. The working
board is
[STATUS.md](STATUS.md); the passes are in [docs/ROADMAP.md](docs/ROADMAP.md).

## OpenMW setup

### Players

`just release core` writes `release/<name>-<version>.zip` (bare `just release`
releases every layer; see [Workflow](#workflow)). Unzip it anywhere. The
folder inside is an OpenMW data directory: the plugins, the assets,
`LEEME.txt` (the install steps in Spanish, with the minimum OpenMW version and
where openmw.cfg lives) and `pegar-en-openmw.cfg`. That file is a block
between two marker comments: a `data=` line with a placeholder path, one
`content=` line per plugin, the `fallback=` lines for the
character-creation questions and level-up messages, and last
`fallback=Fonts_Font_0,TES3ES_Cards`. That line makes the layer's own
TrueType font, in `Fonts/`, the default font: the game's bitmap fonts cannot
draw "¿", "¡", "Ñ" or accented capitals (TOOL-0374). The base-game
corrections plugin, `Correcciones (es).esp`, generated from the rows of
`layers/core/tables/corrections.tsv` (DEC-0431) on records no mod layer
defines (DEC-0530), is built by `just check` and `just play` after the mod
layers, but not shipped yet; `tools/layout.py#CORRECTIONS_SHIPPED` lists it
as the last `content=` line.

The player pastes the block at the end of their own openmw.cfg and puts the
folder's full path in its `data=` line. At the end it comes after the game's
own `data=` and master `content=` lines, so the Spanish plugins load over the
English masters, and a repeated `fallback=` key takes the last value
(`components/fallback/validate.cpp#Fallback::validate`). Removing the block
uninstalls the translation. To upgrade, replace the folder, and the pasted
block too if the new `pegar-en-openmw.cfg` differs.

The release ships no `openmw.cfg` for a `config=` line. OpenMW makes the last
config directory the user one
(`components/files/configurationmanager.cpp#ConfigurationManager::getUserConfigPath`,
references/openmw f4bec414), so the player's settings.cfg, keybindings,
launcher state, Lua storage and logs would land in the release folder and be
lost on upgrade. Nor does the block carry a `user-data=` line, which moves the
player's saves and screenshots, or a `replace=` line, which discards what the
player's earlier config sources set
(`components/files/configurationmanager.cpp#ConfigurationManager::addCommonOptions`).
It is not a whole openmw.cfg to copy over theirs either, which would drop
their other data directories and mods. The `data=` path must be absolute: in
the player's own openmw.cfg, a relative path would resolve against their
config directory, not the release folder.

The release ships loose files, not the BSA. OpenMW registers every BSA before
every data directory, so a loose file overrides the same path in any BSA
(`components/vfs/registerarchives.cpp#VFS::registerArchives`), and a loose
folder needs no `fallback-archive=` line. `just bsa` still builds the archive,
for the custom engine only, which loads Morrowind-style layered archives.

### Mod layers

A mod layer (`layers/expansion-delay/`) translates one English mod. Its
`layer.toml` names the mod's plugin under `[mod]`; `mod/source.toml` pins the
English file by sha256, kept Git-ignored in `references/mods/<layer>/` and
placed by `just mod-fetch`; `plugins/<Type>.json` holds our own Spanish
where core's does not fit (`tools/mods/store.py`); a string with none takes
core's when the English matches, and a format-only change once
`keep/format-reviewed.tsv` lists it, a script literal's too (its partner is core's literal of the same words); a batch item's twins are core's records of the same words (TOOL-0495). `just ctx`, the batches and `just run`
take the layer (TOOL-0482). `just build <layer>` generates a plugin under the
mod's own file name from the mod and core's build (`tools/mods/`), and
`just release <layer>` zips it with its own `pegar-en-openmw.cfg` block,
pasted after tes3-es's (DEC-0479, TOOL-0480). Given the whole download (an
archive or its folder), `just mod-fetch` also places the mod's meshes and
textures there, which `just play` loads (TOOL-0515). A draft layer
(`[mod] draft = true`) builds what it can, lists the rest in
`tmp/<layer>/<plugin>.refused.tsv` and is not released (TOOL-0481). A
mod's new, moved and deleted lines take their place from its English
order mapped onto core's; a layer's `topics.tsv` names the topics the mod
adds and its `links.tsv` adds link rows; `<layer>:linkmap-learnable`
checks that its topics stay learnable (TOOL-0483). A line core splits by
sex stays split: each half takes the mod's logic and core's sex filter, and
`<layer>:player-sex`, `<layer>:speaker-sex` and `<layer>:phrase-forms`
check the halves (TOOL-0484). A mod's cells take core's names: a renamed interior's
record goes onto core's clone, each vanilla reference onto the clone's
RefNum, and `load-order` replays the cells to prove no reference comes
back under an English name (TOOL-0489). A line on one of core's Spanish
clips keeps the clip's text, and the layer's `DEVIATIONS.md` lists those
lines; an entry keeps core's journal flags (TOOL-0490). A layer that must
load after another names it in `[mod] after` (Expansion Delay after PfP);
`load-order` then replays the layers together, and `layer-clash` keep rows
record the records the later layer holds on purpose (TOOL-0491).
`player-sex-scan` and `twins` run on a mod layer's built lines too
(TOOL-0492), and its batches judge their topic links into the layer's
`links.tsv` (TOOL-0493): an item that unprotects a parent `link` row with
a note writes a `drop` row there, and the parent's rows follow a text the
mod moves to another line (TOOL-0496).

Every layer keeps a `DEVIATIONS.md`: one `DEV-<TAG>-N` entry, tagged by
its `layer.toml`, for each place its plugin behaves or reads differently
from its source beyond the translation, with a `Cost:` line when it is a
concession. `just check` checks their shape (`tools/checks/deviations.py`)
and `just cites` resolves every `DEV-` cite. A mod layer changes the mod's
logic only by a row of its `overrides.tsv`: drop a filter slot, write a
Spanish cell value where no one value covers the English cells, keep a
split line whole, or split by player sex a line the parent does not.
Each row names its entry with a brief why and the fingerprint of the
mod's filters, so a new pin that changes them stops the build;
`python3 -m tools.mods.overrides rows` writes rows (TOOL-0485,
TOOL-0490, TOOL-0497).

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

## Spanish voice acting

<!-- voice-progress:start -->

![Voice acting progress](layers/core/voice/progress.svg)
<!-- voice-progress:end -->

The Spanish audio overrides live in `layers/core/assets/Sound/Vo/`; the total
counts the voice files of Morrowind, Tribunal and Bloodmoon. `just
voice-progress` regenerates the bar; its paler tail counts the tools'
no-speech marks nobody has confirmed yet. `just voice-ui` builds and starts a local browser
tool (its Solid front end in `tools/voice/ui/web/` builds with pnpm and Vite,
which the dev shell carries) that pairs each English voice file with its Spanish line, makes
candidates through ElevenLabs and promotes the chosen take. In it, a bank's
voice can be cloned from the bank's own English lines, and a file with no
spoken words (a grunt, a scream) can be marked "no speech": it gets no Spanish
override, the game plays the English audio, and the mark counts as done.
Lines whose Spanish reads as their English are listed as grunt candidates
to hear and mark; `just voice-fill` marks them itself, and review asks you
to keep each mark or voice the line.
`just voice-clone <bank>` clones a bank's voice from its longest neutral lines
and generates one test line per tone to audition in voice-ui;
`--tone aggressive` clones that tone its own voice from its own lines.
`just voice-fill <bank>...` then gives each unvoiced line of the banks a
candidate take, stopping before the month's credits run low; `--tone`,
`--limit` and `--direction` narrow or steer a run. It publishes nothing:
voice-ui's Review steps through the lines with takes to hear, suspects
first, and plays the first new one. Use publishes the take you pick; there
are keys to retake, keep the clip a line has, mark no speech or leave for
later. A retake may respell the spoken text to steer pronunciation; the
translation stays as it is.
`layers/core/voice/voices.json` names each bank's voice and any tone's own
voice, `layers/core/voice/tones.tsv` overrides one line's tone and holds its
direction, and `layers/core/voice/provenance.json` records how each file was
made.

## Contributing

Read [AGENTS.md](AGENTS.md) first: it gives the reading order of the docs and
the rules for agents and commits.

### Where things live

    layers/<id>/        one layer; `core` is the root layer
      layer.toml        its only declaration: parent, version (root only), release name,
                        English masters, plugins in load order
      plugins/<plugin>/ the unpacked JSON (edit these): NN_<Type>.json per
                        record type, NN_Dialogue/SSSS_<id>.json per topic
      assets/           art, Spanish voice audio, l10n/ engine UI, Fonts/
                        (the default font, `just font`) and the translated
                        Morrowind.ini; an OpenMW data directory
      ini/              the Morrowind.ini text as `Ini` records
      terms/            the term store (collection.json) and the legacy ledger;
                        `just term-index` writes its index under tmp/
      topics.tsv        the topic registry
      links.tsv         the declared link manifest (docs/links.md)
      keep/             the exception files and word lists
      tables/           hand-kept tables the tools read (docs/tables.md),
                        `corrections.tsv` among them (the base-game fixes)
                        and core's `releases.tsv` (each clean release)
      voice/            voice assignments, provenance, progress bar
      dist/             LEEME.txt, shipped by `just release`
    out/<id>/, tmp/<id>/  a layer's build and its reports (ignored by git)
    release/            `just release` zips (ignored by git)
    docs/               the logs, the digest, guidelines, roadmap, briefs/,
                        plans/ and evidence/<entry>/
    tools/              Python packages by concern, run as
                        `python3 -m tools.<concern>.<module>`
    tests/              `python3 -m unittest discover -s tests`

`tools/layout.py` owns every path; `python3 -m tools.layout --help` lists
what it answers. The `NN_` and `SSSS_` prefixes keep record order: do not
rename the files. A record key starting with `_` is editor-only and
`just build` strips it. `"_note"` says why a record reads as it does where
the English and the rules do not show it; `"_note_pin"` beside it pins the
note to the text of the lines that show it, and `just notes` fails a stale
one (DEC-0006). Re-read a stale note, then `just note pin` or `drop` it.

### Setup

`nix develop` gives a shell with every tool. It needs flakes:
`experimental-features = nix-command flakes` in `nix.conf`, or
`--extra-experimental-features 'nix-command flakes'`. With direnv, copy
`.envrc.example` to `.envrc` and run `direnv allow`. `flake.nix` pins
`tes3conv` and `dream_archivetool` by source revision and hash, their
Cargo dependencies included. There is no install recipe: a fresh checkout
needs only the shell. The real `.envrc` stays untracked, since it may hold
secrets.

Set `MW_DATA` to the English game's `Data Files` directory (the masters and
`Sound/Vo`). It has no default: `just align`, every check built on it and the
voice recipes stop until it is set.

The masters are those of GOG's offline installer for Morrowind GOTY,
version 1.6.0.1820 GOG 0.1 (build 77582), the final official patch. Check
yours with `md5`:

    Morrowind.esm  8bb62fbd41ce4563fa7961f03a5f43ee
    Tribunal.esm   a4af4712efd0a184c2a91305f5fde672
    Bloodmoon.esm  13f1de00f34c4df2fce9253b0356f5c5

On macOS or Linux, unpack the installer without running it:
`nix run nixpkgs#innoextract -- -d <dir> <setup .exe>`, with its `.bin`
beside it.

For development, point openmw.cfg at the repository after the game's own
data directory: `data="/path/to/tes3-es/layers/core/assets"`,
`data="/path/to/tes3-es/out/core"`, then one `content=` line per name that
`python3 -m tools.layout content core` prints. After that, `just build` is
all a change needs; restart OpenMW or reload the save. For the ini text
and the font, paste the output of `python3 -m tools.build.fallback
layers/core/assets/Morrowind.ini --font
layers/core/assets/Fonts/TES3ES_Cards.omwfont` into openmw.cfg.

### Workflow

`just` lists every recipe. A recipe that reads a layer takes it as its first
argument, or `--layer <id>` where it passes arguments on; the default is
`core`.

    just find "text seen in game"   # find the record
    just en <type> <id>             # its English and Spanish
    just ctx <type> <id>            # all its context, note and term reasons included
    just term <form>                # settled terminology
    just build [layer]              # plugins and assets -> out/<layer>/
    just release [layer] [--dirty]  # every layer's (or one's) checked, recorded zip
    just changelog [--since <rev>]  # the player notes from the commits' Changelog: trailers
    just publish [--since <rev>] [--notes-file <path>]  # the recorded zips as a GitHub draft release
    just play [-- openmw args]      # every layer's fresh build in its own OpenMW profile, in Seyda Neen
    python3 -m tools.build.buttons  # redraw the UI buttons from layers/core/tables/buttons.tsv
    nix develop -c python3 -m tools.build.bookart  # redraw the scroll maps from layers/core/tables/bookart.tsv (needs MW_DATA)
    just check [layer]              # the whole check set, with a receipt
    just check-quick [layer]        # reuses unchanged checks; never verifies
    just run prepare|finish ...     # a pass-6 run (tools/runs/run_loop.py)
    just batch-extract / batch-apply   # the reviewed-batch round trip

The release version is the `version` in core's `layer.toml`, shared by
every layer: a mod layer's plugin carries core's text, so the zips of one
version go together. Bump it before `just release`, which stamps it into the folder, `LEEME.txt`,
`pegar-en-openmw.cfg` and the zip name. The folder's name carries no
version, so the `data=` path a tester pasted survives an upgrade. A version
kept only in a git tag was rejected: the folder would not say which build it
is, and a build from a dirty tree would carry the last tag.

`just release` with no layer releases every layer; `just release <layer>`
releases one. It runs the check set once, assembles each folder under
`tmp/<layer>/release/`, and compares the folder's content hash with
`layers/core/tables/releases.tsv`, one row per clean release. A version
with no row is released from a clean tree as `<name>-<version>.zip` and
gets its row; commit that row. A version whose row matches prints
`unchanged`. A version released with other content is refused until the
version is bumped, and so is a new version on a dirty tree; `--dirty` then
writes `<name>-<version>-dirty.zip` and no row. One refused layer writes no
zip and no row for any layer (TOOL-0532).

A commit that changes what a player sees ends its message with one trailer
per layer it touches, in the last paragraph: `Changelog: <layer id>: <texto
para el jugador en español>`. A wrapped line starts with a space, or git
drops or cuts the trailer. `just changelog` prints the notes for the
commits since the last `v*` tag (or `--since`): a section per layer, `Sin
cambios.` for one with none. It is no check, since a pushed commit cannot
be fixed. After the release rows are committed and pushed, `just publish`
creates a GitHub draft release `v<version>` on the commit the rows name,
with every clean zip and those notes; it refuses when a row, a zip's
content, `origin/master`, a tag, an existing release or a trailer error
disagrees. `--notes-file` gives the notes instead, for commits with no
trailers. The owner publishes the draft by hand (TOOL-0533).

Each tool's docstring is its manual: usage, inputs, outputs and the engine
behaviour it models. A parser whose options share a prefix sets
`allow_abbrev=False`, so `--ids` is never read as `--ids-file`
(tests/test_parser_abbrev.py). `align` writes `tmp/<layer>/aligned.tsv`, which `en`,
`ctx` and most checks read. A DialogueInfo id is unique only inside its
topic, so the table's `topic` column tells apart the few ids Bethesda reused
(`tools/tree/align.py`).

### The batch loop

Prose passes run on `.claude/workflows/translate-batches.js`. Each chunk goes
to a writer, which rewrites the flagged lines against a brief in
`docs/briefs/` using each item's `context` and journals file. An Opus verifier
then fixes clear defects, keeps the writer's choice where two readings are
defensible and reports those as disputes. The verifier also judges whether
each spoken line it checks genders the player
(`docs/briefs/player-sex-verdict.md`) and stores the verdict in the line's
verified entry. The owner decides the disputes, then
`just run finish <args> --apply` writes each verified chunk and the
verifiers' player-sex verdicts into `player-sex-reviewed.tsv`, accepts the
run's draft player-sex pairs, then runs the checks, and the batch is
committed. `finish` drafts the commit subject,
which ends in the run's `RUN-A###` token (the next number after every run
id in git log, or `--run`), so `git log --grep RUN-A###` finds the run;
STATUS keeps no run log. A twin verdict makes its line a
candidate of a later player-sex run, and `finish` names any edited line left
without a verdict, with the command that judges it. A batch set not made by
`just run prepare` goes to `finish` by its chunk paths:
`just run finish tmp/batches/x.000.json ... [--name <run>] --apply`.
`just batch-apply` refuses a verified file whose items carry verdicts and
names that command, so no apply drops them. Nothing in the workflow writes `layers/core/plugins/`.

### Checks and exception files

`just check` runs every check of the set (`tools/checks/runner.py#commands_for`).
`just check-quick` reuses a check's stored result when its inputs are
unchanged (`tools/checks/cache.py`, TOOL-0440): fast feedback while
editing, not verification: run a full `just check` before a commit
(TOOL-0526). `--ratchet` refuses a receipt with any reused row. Without
`nix` on PATH the spell check fails. `docs/checks.md` says, per check,
where its log lands, which tool fixes a finding and which keep file
accepts one.

Every checker that accepts a reviewed finding keeps it in a file under the
layer's `keep/`. Each file's header gives its columns and rule, and
`tools/tree/keeps.py` holds the shared policy: a row that excuses nothing is
stale and fails its check, so it goes in the commit that makes it stale.
Prefer a rule to a run of record exceptions when one English phrase or
spelling names the other sense.
`ratchet.tsv` pins counts that are not gates yet; `just ratchet` writes a
run's values back. Link exceptions are rows of `links.tsv`. Two lists are
different: `spell-nofix.txt` and `variety-keep.txt` name records no script
may rewrite, and their stale rows do not fail. `just replace` skips only
`spell-nofix.txt`.

### Docs

`STATUS.md` is the working board. In `docs/`: `GUIDELINES.md` the style
rules, `ROADMAP.md` the passes, `DECISIONS.md` and `TOOLING.md` the
logs, `DIGEST.md` their live rules by topic, and `checks.md` what to do
when each check fails. `just digest`
fails when the digest misses an entry. `just doc-paths` fails when a live doc
cites a path git does not track. `just cites` fails a cite that is not one
live token (`DEC-0447`, `TOOL-0325`, `RUN-A392`). `just sizes` fails
when STATUS, DIGEST or a log entry is over its fixed size cap (TOOL-0448), and
`just orphans` fails a file in `docs/evidence/`, `docs/briefs/` or
`docs/plans/` that no live file cites and no open plan owns. Git keeps
everything these docs delete (DEC-0447).

## Dependencies

- tes3conv (Greatness7/tes3conv) does the esp<->JSON conversion and the
  Windows-1252 encoding, so the JSON is UTF-8.
- python3, just, jq, and hunspell with es_ES (only `just spell` needs it).
- tes3cmd, optional, for inspecting built plugins.
- fontTools, only for `just font`, which rebuilds the default font.

`nix develop` provides all but tes3cmd (flake.nix).

## What tes3conv normalizes

tes3conv writes plugins in a canonical form, so a plugin it reads and writes
back is not byte-identical, and after one round trip the output is a fixed
point. The changes do not matter to the engine:

- empty subrecords are dropped (e.g. an empty FNAM display name)
- strings gain or lose a trailing NUL
- junk bytes in DELE markers and AIDT padding become zero
- `object_count: 1` (the default) is not written
- the cell reference counter NAM0 is recomputed
- a record carrying a DELE subrecord also gets the Deleted header flag
- already-deleted dialogue entries gain an empty DATA block
- cell references come back in tes3conv's own order
- the header's `num_objects` is recomputed
- `tools/tree/split.py split` of a built plugin need not number its `NN_`
  files as `layers/core/plugins/` does; compare records, not filenames
