# Development

How to work in this repository: where things are, setup, the commands, and
the steps of a batch run and a release. It is for people and agents alike.
The rules live elsewhere: `docs/DIGEST.md` sums up the live ones by topic,
each tool's docstring is its manual, and `docs/checks.md` says what to do
when a check fails. AGENTS.md adds how agents work.

## Where things live

    layers/<id>/        one layer; `core` is the root, the mod layers sit on it
      layer.toml        parent, version (root only), release name, masters, plugins
      plugins/<plugin>/ the JSON to edit: NN_<Type>.json, NN_Dialogue/SSSS_<id>.json
      assets/           art, Spanish voice audio, l10n/, Fonts/, Morrowind.ini, scripts/ (Lua)
      ini/              the Morrowind.ini text as `Ini` records
      terms/            the term store
      topics.tsv        the topic registry
      links.tsv         the declared topic links (docs/links.md)
      keep/             exception files and word lists
      tables/           hand-kept tables the tools read (docs/tables.md)
        cell-names.tsv  the name shown for each cell, by its English name (TOOL-0630,
                        TOOL-0635)
      voice/            voice assignments, provenance, progress bar, unscripted clips' text
      video/            core's spoken videos: their lines and promoted clips (TOOL-0599)
      dist/             LEEME.txt
      nexus/            the Nexus Mods page: page.toml (title, summary), description.bbcode,
                        the header (make_header.py), thumbnail (make_thumbnail.py),
                        screenshots (scenes.toml, shoot.py)
                        and video (reel.toml, reel.py)
      DEVIATIONS.md     where the plugin departs from its source (DEV- entries)
    out/<id>/, tmp/<id>/  builds and reports (ignored by git)
    tmp/shared/         the main checkout's cache every worktree reads: the made
                        videos, their stems and Demucs (TOOL-0729)
    release/            zips (ignored by git)
    docs/               logs, digest, guidelines, roadmap, briefs/, plans/, evidence/
    tools/              Python, run as `python3 -m tools.<concern>.<module>`
    tests/              `python3 -m unittest discover -s tests`

`tools/layout.py` owns every path. Do not rename the `NN_` and `SSSS_`
files: the prefixes keep record order. A record key starting with `_` is
editor-only; `"_note"` says why a record reads as it does (DEC-0006).

## Setup

- `nix develop` gives every tool (it needs flakes enabled). With direnv,
  copy `.envrc.example` to `.envrc`; the real one stays untracked. The
  shell builds on Apple silicon macOS and Linux only. It fetches the private
  danmw repo over SSH for `danmw-inspect`, so it needs a GitHub key with
  access to that repo (TOOL-0583).
- Run `nix develop --profile tmp/dev-profile` once, and again after a
  flake change: the profile is a GC root, so garbage collection keeps the
  shell's tools. Without it, a collection deletes `tes3conv` and the
  dictionaries, and every check that needs them fails (TOOL-0565).
- Set `MW_DATA` to the English game's `Data Files`. Alignment, most checks
  and the voice tools stop without it.
- The masters are GOG's Morrowind GOTY 1.6.0.1820. Check them with `md5`:

      Morrowind.esm  8bb62fbd41ce4563fa7961f03a5f43ee
      Tribunal.esm   a4af4712efd0a184c2a91305f5fde672
      Bloodmoon.esm  13f1de00f34c4df2fce9253b0356f5c5

  On macOS or Linux, `nix run nixpkgs#innoextract -- -d <dir> <setup .exe>`
  unpacks the installer.
- `just fetch-references` checks out OpenMW's `stable` tag into
  `references/openmw/` (ignored by git). Cite its commit and source paths
  when you use it as evidence of engine behaviour.

## Commands

`just` lists every recipe. A recipe that reads a layer takes it first, or
as `--layer <id>`; the default is `core`.

    just find "text seen in game"   # find the record
    just en <type> <id>             # its English and Spanish
    just ctx <type> <id> [...]      # all its context and every reason recorded on it;
                                    # ask for several records in one call (TOOL-0700)
    just term <form>                # settled terminology
    just changed [ref]              # every visible text changed since HEAD (or ref)
    just build [layer]              # plugins and assets -> out/<layer>/, and core's
                                    # fully voiced videos -> out/core/Video/ (TOOL-0601),
                                    # copied when any checkout made them (TOOL-0729)
    just play [-- openmw args]      # every layer's fresh build in its own OpenMW profile
    just game=rebirth play          # the same for a set that cannot load with the rest
    just nexus-shots [scene ...]    # the Nexus screenshots, staged in OpenMW (macOS)
    just nexus-clip <shot> [...]    # a Nexus video shot, recorded in OpenMW (macOS)
    just nexus-reel                 # the Nexus video, joined from every shot's clip
    just mod-fetch <layer> <file>   # place a mod layer's pinned English mod
    just mod-pin <layer> <file>     # pin its new version, against the outgoing one (TOOL-0657)
    just check [layer]              # the full check set: a release, a ratchet change
    just check-quick [layer]        # defer integration checks on text edits and reuse unchanged results
    just precommit                  # check-quick, then just changed: run before a commit
    nix develop -c just spell       # 0 unknown words
    just batch-extract / batch-apply    # the reviewed-batch round trip
    just run prepare|finish ...     # a batch run (TOOL-0345)
    just release [layer] [--dirty]  # checked, recorded zips (TOOL-0532)
    just publish --notes-file <notes>   # the zips as a GitHub draft (TOOL-0533)
    just voice-ui                   # every layer's voice lines in a local browser tool
    just voice-progress             # redraw the README progress bar

Rename topic ids only with `tools/edit/rename_topic.py`. Rename a cell by
editing its row in its layer's `layers/<layer>/tables/cell-names.tsv`
(core's for the masters' cells), never a record (DEC-0634). No script edits a record in
`spell-nofix.txt` or `variety-keep.txt`.

Pin a mod layer's new English version with `just mod-pin` while the
outgoing file is still in place, then place it with `just mod-fetch`
(docs/checks.md#mod-source). The pin also hashes each file its `[files]`
lists, such as a Lua catalog, from the new plugin's folder; `--with
l10n/<Context>/en.yaml` adds one. A catalog whose keys changed then fails
the build until its `es.yaml` follows (TOOL-0774). At each pin of Tamriel_Data, Mainland or
Factions, also re-read TD's news scripts (`T_ScNews_*`) and every script
and line that sets their `number`, most of them Mainland's: the build
holds each pinned news script's code, but not another script that starts
to reach a dead branch (TOOL-0663).

## Checks

`just check` runs the whole set (`tools/checks/runner.py#commands_for`).
`just check-quick` compares the snapshot to its parent. For text edits
it defers some integration checks until a full run. The console names
them and the receipt lists each skipped job. See
`tools/checks/runner.py#deferred_checks` for the selection rule. It reuses
other results while their inputs hold (`tools/checks/cache.py`). `just precommit` runs
`just check-quick` for each set outside the bundle unless the tree changes
only prose docs, then for core, then `just changed`, and must pass before
every commit (TOOL-0526, TOOL-0887). The full `just check` is for a release, which runs it itself,
and a ratchet change, which `--ratchet` refuses from a partial or reused receipt
(TOOL-0440). Both rebuild a stale mod layer,
so no hand `just build <mod>` comes first (TOOL-0582). A mod layer has two
products, its records and its plugin file, each with its own record; the
voice tools rebuild only the records, and `just build <mod>` or a check
run packs the plugin file (TOOL-0588). A reviewed finding is accepted by a row in the
layer's `keep/`; a row that excuses nothing fails its check.

Core's linkmap reads the Tamriel set's game. `just precommit` rebuilds it
when it checks that set, and on a docs-only tree refreshes its stale
records alone (TOOL-0887). Before a bare `just check-quick`, run
`just build-records tamriel-data`. This refreshes stale records in parent
order without packing plugins or running the set's checks.

## A batch run

A pass that edits many records against a written spec runs on
`.claude/workflows/translate-batches.js`:

1. Write the pass's brief in `docs/briefs/` and commit it. Model it on
   `docs/briefs/20260904-variety-brief.md`, with the "Topic links" section
   of `docs/briefs/20261016-links-brief-paragraph.md`.
2. `just run prepare` extracts the batches. On a mod layer a chunk also
   stops at a size budget, and an item larger than it is a chunk of its
   own (TOOL-0660); `--words N` cuts it at N English words instead, never
   inside an item, for long texts such as books (TOOL-0755), and
   `--ids FILE` keeps only the records it lists (TOOL-0759). A mod
   layer's books of one English text are one item, which apply writes to
   each of them (TOOL-0757), and a book item shows its title (TOOL-0756).
   A wave of a
   mod layer's names first lists its strings
   (`python3 -m tools.mods.strings list --kinds name ...`) and runs `just
   families` on that list; the reviewed families become terms before the
   extract, and `just families-check` on the chunks shows each item of an
   approved family got its term (TOOL-0667). `batch-extract ... --together
   <tsv>` of (group, English) rows keeps each group, such as a book
   series, in one chunk (TOOL-0668). A mod layer's quest lines are
   chosen by `--journal` and `--topic` (English ids, repeatable; `just
   batch-extract "" <out> --layer <layer> --journal <id>`), and each chunk
   has a `<chunk>.context.json` with the journals, speakers and neighbour
   lines its items name (TOOL-0703, TOOL-0704), and each script its
   literals belong to, once (TOOL-0754). A mod layer's dialogue
   pass runs by its unit plan instead: `--unit <id>` (a quest group by its
   first journal, or a topic) and `--part quests|topics` select whole
   units, each line once (TOOL-0714). `python3 -m tools.mods.strings plan
   --layer <layer>` shows which units are ready: a unit waits until each
   of its topics has a Spanish id, and prepare refuses it until then
   (TOOL-0715). A mod layer's cell names are a wave
   of their own (`--kinds cell`, which lists alone and runs no
   generator): one `cells` item per cell its English mod adds, each site
   in one chunk, whose answer becomes a row of the layer's `cell-names`
   table, or none when it keeps the English. `python3 -m tools.mods.cells
   prewrite --layer <layer> <chunks>` drafts their `.out.json` from the
   chain's rows for a `prewritten: true` run (TOOL-0686). A mod layer's new
   topic ids are a wave of their own (`--topics-unnamed`, with
   `--topic-order <tsv>` to choose and order them): one `topics` item per
   topic its English mod adds with no Spanish id, with its answers, its
   linking lines and what the chain already calls it, whose answer
   becomes a row of the layer's `topics.tsv` (TOOL-0717). A selection by
   `--journal` or `--topic` whose records need such a topic is refused
   (TOOL-0719).
3. The workflow sends each chunk to a writer, then to an Opus verifier,
   which fixes clear defects and reports disputes. Both run the batch dry
   run, which on a mod layer also fails a name wider than its list
   (TOOL-0666), holds a cell batch's rows to the `cell-names` gate on
   the cells it answers (TOOL-0686), holds a topic batch's ids to the
   house form and to each other (TOOL-0717) and tells a dialogue line's
   English link to a topic with no Spanish id yet (TOOL-0718). It also
   fails a marker whose topic neither the line's speaker nor its quest
   offers, and a copy of an English line its file or the layer words
   another way (TOOL-0733), a book's text among them (TOOL-0758). Where a script already
   wrote each chunk's `.out.json` (a mod layer's own Spanish, say), pass
   `prewritten: true` and only the verifiers run. A workflow edited in
   this session runs from its file (`scriptPath`): a launch by name runs
   the copy read when the session started, and that copy drops an
   argument it does not know.
4. The owner decides the disputes.
5. `just run finish <args> --apply` writes the chunks and the player-sex
   verdicts and runs the check set, reusing each stored result whose
   inputs are unchanged, as `just precommit` does (TOOL-0440). It
   dry-runs every chunk in one process and applies them in one more
   (`batch apply-each`), so the layer chain loads once, not per chunk.
   On a mod layer that dry run holds each chunk's copies of an English
   line against every other chunk's, so a run's copies agree before any
   review (TOOL-0733).
   On a mod layer that apply judges every chunk first and writes none
   if one fails; it writes the chunks that share no record, string or
   table key at once, then the rest one by one (TOOL-0690). Its cell
   chunks, in the dry run as before the real writes, are each judged
   against the rows the ones before would leave, so a split across
   chunks fails the dry run (TOOL-0694). Its `names` rows delete each
   descendant layer's row that now repeats one; finish prints a
   `names: pruned` line per row, for the commit body to cite (TOOL-0746).
   A run by the unit plan then says which of its units are finished,
   and fails if it took all their chunks and one still needs Spanish
   (TOOL-0716).
   The commit's `just precommit` can then reuse finish's results. Commit
   with the subject it drafts, which ends in the run's `RUN-A###` token.

## Releasing

Only when the owner asks. Every layer shares core's version.

1. Bump `version` in `layers/core/layer.toml`; the full `just check`,
   not `just precommit`; commit.
2. `just release`, which runs the full set again and reuses nothing:
   every layer and the `tes3-es-completo` bundle must
   come out `clean`. A draft mod layer, and one on a draft, is
   `skipped` and named instead (TOOL-0648). It stops if the Nexus description's example load
   order is not the install of every set (TOOL-0616). Commit the `releases.tsv` rows it writes, and push.
3. Write the notes from `git log v<previous>..`: what a player would
   notice, a section per layer, Spanish first and the English under a
   `---`. Name in-game things as the game does (`just term`). A mod
   layer with no change of its own says it was rebuilt on core.
4. `just publish --notes-file <notes>` makes a GitHub draft. The owner
   reads and publishes it; that creates the `v<version>` tag.
5. The owner uploads the `tes3-es` zip to its Nexus Mods page as the main
   file, with the Spanish notes as the changelog, and updates the page
   from `layers/core/nexus/` when that changed. Before that, add the
   version's line at the top of the description's "Cambios principales"
   list: one short sentence of what a player notices most. The Nexus Mods changelog
   is plain text and shows Markdown as typed: hand the owner one line
   per entry, each starting with its layer's name ("tes3-es: ..."), with
   no heading, bullet or bold marks. Each mod zip goes up as
   an optional file. Its title is its plugin's name ("Patch for Purists
   (es)", "Expansion Delay (es)"), as the page description and core's
   `LEEME.txt` call it; Nexus Mods takes no "ñ" in a name. The bundle
   stays on the GitHub release (plan/261111-1152/D9). Then set each
   optional file's file-to-file requirements on Nexus Mods: the English
   mod at the version we translate, and our own files it loads on at the
   new version.

## The release folder

Each zip holds one folder, an OpenMW data directory: the plugins, the
`.top`, `.cel` and `.mrk` files the engine reads beside each plugin
(`tools/build/companions.py#SUFFIXES`), the assets, core's built videos under `Video/` (TOOL-0601), `LEEME.txt` and
`pegar-en-openmw.cfg`. The player pastes that block
at the end of their openmw.cfg and sets its `data=` path. It loads the
plugins after the English masters, and its last `fallback=` line makes our
font the default (TOOL-0374). Core's folder also holds
`pegar-textos-y-fuente.cfg`, the block's `fallback=` lines alone, for a
player who sets the folder and ticks the plugins in the OpenMW launcher
(TOOL-0638). What the folder leaves out, and why:

- No version in the folder name, so the pasted `data=` path survives an
  upgrade.
- No `openmw.cfg` for a `config=` line: OpenMW makes the last config
  directory the user one, so settings and logs would land in the folder and
  be lost on upgrade
  (`components/files/configurationmanager.cpp#ConfigurationManager::getUserConfigPath`).
- No `user-data=` or `replace=` line: one moves the player's saves, the
  other drops their earlier config
  (`components/files/configurationmanager.cpp#ConfigurationManager::addCommonOptions`).
- No BSA: a loose file overrides any BSA
  (`components/vfs/registerarchives.cpp#VFS::registerArchives`). `just bsa`
  builds one for the custom engine only.

A mod layer's folder holds its plugin, `<mod> (es).esp`, with its
`<mod> (es).cel` beside it when its `cell-names` table has rows
(TOOL-0635), and its own voice clips, on paths only its lines play, so
none overrides one of core's (TOOL-0569). The plugin loads on top of the English mod, which the
player installs and keeps (DEC-0612); no folder holds a file named as the
English mod's plugin (`tools/build/release.py#no_english_mod`).

A mod layer whose `layer.toml` says `[mod] in_parent = true` has no
folder of its own: its plugin with its `.cel`, and its errata when it has
one, ship in its parent's folder and in the bundle, and each one's `content=` line is
written commented out, after every live one, for the player who has the
English plugin to uncomment (TOOL-0620). One that its set loads before the
head has its line above the head's (`tools/mods/release.py#assemble`).
A draft one ships nothing, and neither does one whose plugin would do
nothing: no record, no `.cel` rows and no errata (TOOL-0637). Its parent
is core, or a mod layer with a folder of its own outside the bundle's set:
Factions rides in Mainland's folder, and Mainland's notes list it where
they say `@OPTIONAL@` (TOOL-0776).

A plugin of a mod layer is built for the one English version its pin
records, so every `LEEME.txt` that names a mod layer writes its version as
`@MOD_VERSION:<layer>@`, filled from the pin, and a mod layer's paste
block names it too (`tools/mods/release.py#fill`, TOOL-0615).

Every zip ships its layer's errata, which loads right after the layer's
own plugins (`tools/layout.py#Tree.shipped`, DEC-0534). The bundle,
`tes3-es-completo`, is every zip's content in one folder, with its own
`LEEME.txt` (`layers/core/dist/LEEME-completo.txt`) and one paste block
that loads them in the same order. It ships no English mod's files:
the player keeps each English download, its `data=` line before the
bundle's and its `content=` line (DEC-0612). A mod layer whose
`layer.toml` says `[mod] bundle = false` heads a set of its own with the
layers below it: they get their zips but no place in the bundle, and
`just check <head>` checks them, not core's run (TOOL-0647), and builds
and judges their erratas (TOOL-0776). Its
`[mod] before` names the bundle's layers that load after the set, as
Expansion Delay loads after the Tamriel Rebuilt set (TOOL-0655). The
bundle lists those layers last, after its riders, so every install keeps
the bundle's order and only adds its set (TOOL-0658). `before` may also
name `in_parent` layers, as Rebirth's head names the official add-ons:
the set's paste block then says to move their lines below it, and its
`LEEME.txt` needs a line `@LATE@` for that bullet (TOOL-0915). Such a
head whose `assets/scripts/` holds the warning's Lua also ships its set's
in-game warning: the scripts, the pins they read, written from the pinned
files when the folder is, and a `.omwscripts` file its block loads after
its plugin (`tools/mods/guard.py`, TOOL-0775). `just play` loads it too.

## tes3conv round trips

tes3conv writes a canonical form, so a plugin read and written back is not
byte-identical. After one round trip the output is fixed. The changes do
not matter to the engine: empty subrecords dropped, trailing NULs, zeroed
padding, recomputed counters, the Deleted flag on DELE records, and cell
references in tes3conv's own order. Compare records, not files.
