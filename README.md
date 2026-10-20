# tes3-es

Morrowind English->Spanish translation plugins, kept unpacked as JSON so the
Spanish text can be edited, diffed, and versioned in git, then rebuilt into
.esp files for play in OpenMW.

**OpenMW is required until we recompile our translated scripts.** The translated plugins contain edited script source
without regenerated compiled bytecode. OpenMW compiles that source when it
loads the plugins, but the original Morrowind engine executes only the
embedded `SCDT` bytecode, which still contains the old script strings and cell
names. The plugins are therefore not compatible with the original engine.

Upstream: "Ultimate Pack Traduccion Morrowind" v2.2 (2023-07-28). It was a
bootstrap: `layers/core/plugins/` was unpacked from its plugins once and is now the only
source (DECISIONS 348). The upstream plugins are no longer in the tree; git
history keeps them under `original/` (last in fc08b69d).

## Credits

The original Morrowind translation was created by Josseh and Eiduk, and the
Tribunal and Bloodmoon translations by Clan DLAN. The upstream maintainers
also created Spanish-localized artwork retained by this project, including
maps, menu textures and journal buttons.

## Spanish voice acting

<!-- voice-progress:start -->

![Voice acting progress](layers/core/voice/progress.svg)
<!-- voice-progress:end -->

The Spanish audio overrides live in `layers/core/assets/Sound/Vo/`; the total covers the
voice files shipped with Morrowind, Tribunal, and Bloodmoon. Run `just
voice-progress` after adding audio to regenerate the counts and progress bar.
`just voice-stale` lists generated clips whose record text has changed since
they were voiced (letters only, so respellings and *emphasis* do not count).
`just voice-ui` starts a local browser tool that pairs every English voice
file with its Spanish line, generates candidates through ElevenLabs and
promotes the chosen take into `layers/core/assets/Sound/Vo/`. The voice assigned to each
bank lives in `layers/core/voice/voices.json` and every promoted file records how it was
made in `layers/core/voice/provenance.json`. A bank's voice can be cloned from the bank's
own English lines inside the tool -- tick the lines, build one sample from
them and create the voice -- and any file made with a voice the bank no longer
uses is flagged as a mismatch. A file with no spoken words (a grunt, a
howl, a scream) is marked "no speech" in the tool instead of being voiced: it
gets no Spanish override, the game falls back to the English audio, and the
mark counts as done in the progress bar.

## Layout

    layers/<id>/         one layer of the translation; `core` is the root layer
      layer.toml         the layer's only declaration: parent, version, release
                         name, English masters, plugins (directory and master)
                         in load order; tools/layout.py reads it and owns every
                         path of the tree
      plugins/<plugin>/  unpacked JSON, one directory per plugin (edit these)
        NN_<Type>.json   one array per record type, in original order
        NN_Cell.json     Cell records with their PathGrid records interleaved
        NN_Dialogue/     one file per topic or journal: the Dialogue record
          SSSS_<id>.json followed by its DialogueInfo entries
      assets/            upstream art: Bookart/ (Spanish maps) and Textures/
                         (HD menu and journal buttons), plus Spanish voice audio
                         in Sound/Vo/ and the l10n/ engine UI; used as an
                         OpenMW data dir. Also Morrowind.ini, the translated
                         INI (see OpenMW setup)
      ini/               Morrowind.json: the Morrowind.ini text (class quiz,
                         level-up messages) as `Ini` records; `just build`
                         packs it into the assets' Morrowind.ini
      terms/             collection.json (versioned JSON terminology), its
                         generated index decisions.md, and legacy/ (frozen
                         migration inputs, not editable terminology)
      topics.tsv         the topic registry
      links.tsv          the declared link manifest
      keep/              the keep files and word lists (see Keep files)
      tables/            hand-kept tables the tools read
      voice/             voices.json, provenance.json and progress.svg
      dist/              LEEME.txt, the Spanish install notes `just release`
                         ships
    out/<id>/            a layer's built .esp files and BSA (ignored by git)
    tmp/<id>/            a layer's reports and aligned table (ignored by git)
    release/             `just release` output: the player folder (a data
                         directory) and its zip (ignored by git)
    docs/                the logs (DECISIONS.md, TOOLING.md, DIGEST.md), GUIDELINES.md,
                         ROADMAP.md, links.md, tables.md, the run-log archive,
                         briefs/ (the briefs batch passes run against), plans/
                         and evidence/<entry>/ (the files a log entry or run
                         row relies on, filed by entry number or run id)
    flake.nix            reproducible shell with tes3conv and archive tooling
    tools/               the tools, one Python package per concern (tree, terms,
                         links, checks, edit, build, runs, voice); run one from
                         the repository root as `python3 -m tools.<concern>.<module>`
                         (tools/tree/split.py splits a tes3conv JSON dump into
                         plugins/ and joins it back)
    tests/               the unit tests: python3 -m unittest discover -s tests
    justfile             the workflow

The `NN_` and `SSSS_` prefixes preserve record order. Do not rename files.
Generated filename labels preserve ASCII letters, digits, `._-`, and Spanish
letters `áéíóúüñÁÉÍÓÚÜÑ`. Labels are normalized to NFC, other character runs
become `_`, and labels are capped at 60 characters. This affects filenames
only; record IDs and text inside JSON retain their original spelling.

Any record may carry a `"_note"` key holding a translator's rationale -- why a
term was chosen, or that a misspelling is deliberate. `just build` strips every
key starting with `_` while joining, so a note never reaches the plugin, and it
is free-form text for people, not something the scripts read. Notes live only in
`layers/core/plugins/`.

## Workflow

    nix develop      # shell with all build and checking tools
    just find "text seen in game"
    # edit the JSON "text"/"name" fields in layers/core/plugins/
    just build [layer]    # a layer's plugins + tracked assets -> its out folder (.esp + .bsa)
    just bsa [layer]      # its tracked Bookart/, Sound/, Textures/ -> <release name>.bsa
    just release [layer]  # release/<name>/ and release/<name>-<version>.zip for players
    just check [layer]    # the layer's whole check set, with a receipt

Every recipe that reads a layer takes it as its first argument (or
`--layer <id>` where it passes arguments on to a tool); left out, it is the
root layer, `core`. `python3 -m tools.layout --help` lists the questions the
layout module answers for scripts, such as `python3 -m tools.layout path core links`.

`nix develop` needs flakes enabled: add
`experimental-features = nix-command flakes` to `nix.conf` (or pass
`--extra-experimental-features 'nix-command flakes'`).

The release version is the `version` of the layer's `layer.toml`
(`layers/core/layer.toml` for the core translation). Bump it before
`just release`; the recipe writes it to the folder's `VERSION` file and
stamps it into its `LEEME.txt`, its `pegar-en-openmw.cfg` comment and the
zip name.

With direnv installed, copy `use flake` from `.envrc.example` into the local
ignored `.envrc`, keep any private environment variables there, then run
`direnv allow`. Entering the checkout will activate the same Nix shell.

Set `MW_DATA` to the English game's `Data Files` directory (the one holding
`Morrowind.esm`, `Tribunal.esm`, `Bloodmoon.esm` and `Sound/Vo`). It has no
default: `just align`, every check built on it, `just voice-progress` and
`just voice-ui` stop with a message until it is set. `.envrc.example` has a
commented line to copy into `.envrc`.

## Consistency tools

    just                      # list every recipe

    # core checks
    just align                # tmp/core/aligned.tsv: English vs Spanish, one row per field
    just en [<type>] <id>     # English and Spanish text of one record, field by field
    just ctx [<type>] <id>    # all the context: speaker, topic, filters, journal,
                              # neighbours, twins, phrases to keep verbatim
    just find "text seen in game"   # grep the unpacked JSON for a phrase
    just term Outlander       # settled forms, rationale and decisions (--json, --layer)
    just term-index           # refresh layers/core/terms/decisions.md after a term change
    just lint                 # records that disagree with their field's term scope
                              # (--explain adds the decisions and exception reasons)
    just lint-fix --dry-run   # rewrite those records' name fields to the store's form
    just typecheck            # names whose Spanish names another item kind
    just glossary-candidates  # English names with more than one Spanish rendering
    nix develop -c just spell # hunspell es_ES report -> tmp/core/spell.tsv
    just variety              # peninsular usages report -> tmp/core/variety.tsv
    just topic-collisions     # lines that accidentally hyperlink a topic
    just links                # optional narrow diagnostic for an inverted-mark link
    just topic-graph          # diagnostic: links the Spanish misses or adds against the English -> tmp/core/topic-graph.tsv
    just linkmap              # declared links (layers/core/links.tsv) and topic learnability -> tmp/core/linkmap/
    just topics               # the committed topic registry vs the records -> tmp/core/topics.tsv
    just coverage             # fields of either language with no partner in the aligned table -> tmp/core/coverage.tsv
    just cell-refs            # every dialogue cell filter and script cell literal names a live cell (cell-refs-keep.tsv)
    just cell-parity          # every Spanish cell filter and GetPCCell/ShowMap literal covers its English cells (cell-parity-keep.tsv)
    just l10n                 # layers/core/assets/l10n/*/es.yaml (engine UI) against the pinned English; must report 0 errors
    just esm-reverts          # every non-text value equals the GOG masters outside 348(3)'s exceptions; esm-drift-keep.tsv; must report 0 drift, 0 stale
    just cell-stubs           # every DELETED interior deletes each vanilla reference by RefNum (DECISIONS 349); must report 0 missing, 0 orphan
    just dupes                # Spanish lines or topics the English still says beside them -> tmp/core/dupes.tsv
    just replace fixes.tsv    # apply whole-word replacements from a TSV to layers/core/plugins/
    just batch-extract tmp/core/variety.tsv tmp/batches/b.json --chunk 25
                              # a variety-style report -> JSON batches to translate
    just batch-apply tmp/batches/b.json --dry-run
                              # translated batch -> layers/core/plugins/, after the checks pass
    just fetch-references     # shallow-clone OpenMW stable into references/
    just clean                # remove every layer's tmp and out folders

    # pass 6 batch loop
    just prose-report --plan tmp/prose-plan.tsv --out-dir tmp/prose
                              # prose selected by batch unit -> one report per unit
    just run prepare <prefix> <from> <to> --brief <brief> --what <what>
                              # extract a run's units -> tmp/runs/<name>.args.json
    .claude/workflows/translate-batches.js                        # Sonnet writes, Opus verifies
    just run finish tmp/runs/<name>.args.json [--apply --decided]
                              # disputes, dry-run, spelling, draft row; apply and check
    sh tools/runs/make_units.sh <prefix> <from> <to> [width]   # the extract step alone
    sh tools/runs/apply_run.sh                                 # dry-run, then apply a file list
    nix develop -c just spell-batch tmp/batches/b.verified.json   # spellcheck proposed text
    just check [layer] [out]  # the whole check set, with a receipt (out: its folder)
    just hooks                # install .githooks: the check set runs before a commit
    just ratchet              # lower the layer's ratchet to the last run's values

    python3 -m unittest discover -s tests -v   # the tooling's behavioral fixtures

    python3 -m tools.edit.rename_topic "old topic" "new topic" layers/core/plugins/*/
    python3 -m tools.edit.rename_cell "old cell" "new cell" layers/core/plugins/*/   # or --map <tsv>
    python3 -m tools.edit.sentence_case --demonyms layers/core/plugins/*/   # names: Title Case -> sentence case

`en` reads `tmp/core/aligned.tsv` and runs `just align` first if it is missing; type
and id match case-insensitively, and with the type left out every record with
that id is shown. `ctx` takes the same arguments and is the call to make
before judging a line: besides the English and Spanish it prints the
plugin files holding the record (and their text when the copies disagree),
and for a DialogueInfo the speaker with race, class, faction and cell, the
topic and its type, every filter decoded to a line, the result script, the
journal of any quest a filter names, the neighbouring entries, the entries
whose English is identical (`SAME` where the Spanish matches too),
`links` for a Topic, Greeting or Persuasion line (its declared rows in
`layers/core/links.tsv`, the same object `batch-extract` gives it), and
`protect`: the cell names, plus the topic ids for any other text, which a
rewrite must keep verbatim. `--full` prints long book text whole, `--no-twins` skips the
twin scan (its index is cached in `tmp/`).

`align` needs the English masters, read from `$MW_DATA` (no default; see
"Workflow" above). A DialogueInfo id is unique only inside its
topic -- Bethesda reused a few vanilla INFO ids in two topics -- so such an id
gets one row per topic in a `topic` column, `en` and `ctx` print both copies
headed by their topic, and `batch-apply` addresses a record by its item's
`meta.topic`, refusing a reused id that carries none. The `match` column marks
entries whose id the Spanish plugins regenerated: they match by topic and
filter signature instead (`tools/tree/align.py` documents the fallback), and what
stays unmatched goes to `tmp/core/aligned.candidates.tsv`, which `ctx` offers as
candidates. The table also carries `layer` (the plugin copy's owner), `scope`
(the field's terminology scope) and `en_sources` / `es_sources`, and keeps
conflicting Spanish copies as separate rows. `--layer <id>` aligns a layer
with its ancestry for a mixed corpus (TOOLING 79, 100); every layer, its
parent, its English masters and its plugins (each with the master it
translates) are declared in `layers/<id>/layer.toml`, which only
`tools/layout.py` reads.

`coverage` gates the other side of the table. `aligned.tsv` only ever holds
pairs, so a live English field the Spanish never translates and a live Spanish
field with no English original are both invisible in it; `align` collects them
while the records are in memory and writes them to `tmp/core/aligned.coverage.tsv`,
and `just coverage` reports them as `en-only` and `es-only` against
`coverage-keep.tsv` (side, type, id, field, note, with `*` for every field of a
record), writing `tmp/core/coverage.tsv` with the first 80 characters of each text.
An exception row is for a gap that is not one -- an entry the English master
ships twice, a Spanish-only record, a dead entry -- never for a line nobody has
translated yet; a row that excuses nothing is stale and fails the check like
any other problem. "Live" is what the alignment means by it: the types and
fields in `align.FIELDS`, no DELETED record and no blank field, with Cell names
and Dialogue topic ids left to `just topics` and `rename_cell.py` because they
are a record's identity rather than a field of it (TOOLING 177).

`just dupes` (`tools/checks/dupes.py`) is the duplicate-dialogue gate. It replays
the four Spanish plugins over the three English masters the way OpenMW loads
them -- topics shared by case-folded id, an info overriding a known id and
re-assigning its deleted flag, deleted infos dropped once at the end, a
DELETED Dialogue record erasing the whole topic -- and reports two ways the
translation can add a line instead of replacing one: a live Spanish info that
a surviving English info of the same topic still fires beside (the player
hears it twice, once in English), and a renamed Spanish topic whose English
original nobody deleted (both topic names show up in the same conversation).
A third class, `stale`, is an exception in `dupes-keep.tsv` that excuses
nothing. All three must be 0; `just dupes` is on the `lint` line and in the
check set. `just dupes report` prints the per-plugin table of every Spanish
entry whose id no master carries, sorted into delete-and-add overrides,
duplicates, renamed topics and new content, which is how the classes above
were found. The OpenMW lines it depends on are cited in the module docstring
(TOOLING 179).

Every checker that accepts a reviewed finding keeps its exceptions in a file,
and they all keep one policy (`tools/tree/keeps.py`): `link-keep.tsv` (id, topic,
note), `coverage-keep.tsv` (side, type, id, field, note) and `dupes-keep.tsv`
(kind, topic, id, note), plus the `exceptions` arrays inside
the layer's term collection (`layers/core/terms/collection.json` for core) that `lint` reads and the sense rules beside
them. Hyperlink exceptions are rows of `layers/core/links.tsv`, which `linkmap
check` reads and reports stale on its own terms (docs/links.md). A file
is a TSV whose comment
lines start with `#`, one of which names the columns separated by tabs; every
field is required, the last is the note that says why, and `*` stands for a
whole record or a whole topic where the file allows it. A row names what it
excuses, and a row that excuses nothing is stale: the checker prints it as
`<check>: stale <file>:<line> <key> <note>` and exits 1, so an exception is
removed in the commit that makes it stale rather than surviving as the record of
a decision that no longer describes the tree. `variety-keep.txt` and
`spell-nofix.txt` are the exception: they are `Type:id  # reason` lists that also
serve as the registry of records no script may rewrite, so `just variety` reports
a row with no peninsular usage left but does not fail on it (TOOLING 181).
`ratchet.tsv` is read the same way for a count that is not yet a
gate; `just ratchet` (`checks.py --ratchet`) writes a run's values back into it,
keeping the notes, so lowering a baseline is one command (TOOLING 182).
`topics.tsv` is not an exception file: it is the committed registry of which
English dialogue topic each Spanish one translates. The keep files and word
lists live in a layer's `keep/` folder, `topics.tsv` at the layer's top.

| file                      | columns (or line shape)                                                                                        | a row means                                                                                                                                       | read by                                                                                                         | stale or wrong row                                                                                                                                                                                                                                                                                                           |
| ------------------------- | -------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `coverage-keep.tsv`       | side, type, id, field, note (`*` field)                                                                        | a field `align` reports en-only/es-only that is not a real gap                                                                                    | `tools/checks/coverage.py` via `keeps.py`                                                                            | `just coverage` (in `just lint`): `coverage: stale coverage-keep.tsv:<line> <key> <note>`; must be 0 en-only, 0 es-only, 0 stale                                                                                                                                                                                             |
| `dupes-keep.tsv`          | kind, topic, id, note (`*` id)                                                                                 | a duplicate Spanish line, or a renamed topic's live English twin, the owner accepted                                                              | `tools/checks/dupes.py` via `keeps.py`                                                                               | `just dupes` (in `just lint`): `dupes: stale dupes-keep.tsv:<line> <key> <note>`; must be 0 line, 0 topic, 0 stale                                                                                                                                                                                                           |
| `link-keep.tsv`           | id, topic, note                                                                                                | a dialogue line whose hidden link (an inverted `¿`/`¡`) the owner accepted                                                                        | `tools/links/link_marks.py` via `keeps.py`                                                                          | `just links`, an optional narrow diagnostic now that `linkmap` gates the resulting link behavior: `links: stale link-keep.tsv:<line> <key> <note>`                                                                                                                                                                         |
| `ratchet.tsv`             | check, metric, value, note                                                                                     | the accepted baseline for a count that is not a gate yet (variety-keep rows with no usage left, topics warnings, same-speaker twin groups) | `tools/checks/runner.py` via `keeps.py`                                                                        | `just check`: above the baseline is `ratchet: <check>.<metric> <value> > <baseline>`, below it is `... < <baseline>, lower it`, and a row whose metric the run did not produce is `ratchet: stale ratchet.tsv:<line> <key> <note>`. `just ratchet` rewrites the values                   |
| `spell-allow.txt`         | `word  # reason` (case-insensitive, accent-sensitive) | a Spanish word hunspell es_ES does not know but is correct; inherited by child layers, so a record row (`id:...`) is an error | `tools/checks/spell.py`, and `tools/runs/spell_batch.py` for proposed text | `just spell` (inside `nix develop`): the word reappears in `tmp/core/spell.tsv`, `spell: N unknown words...` nonzero. Not a "never edit" list like spell-nofix.txt |
| `spell-skip.txt`          | `Type:id  # reason` | a record exempt from spellcheck (developer and test records, settings holding engine ids); the layer's own | `tools/checks/spell.py` and `tools/runs/spell_batch.py` (skip it) | the record's words reappear in `tmp/core/spell.tsv` under `just spell`. No script refuses to rewrite a record for being listed here |
| `spell-nofix.txt`         | `Type:id  # reason`                                                                                            | a record with a deliberate misspelling                                                                                                            | `tools/checks/spell.py` (skips its check)                                                                            | listed records are never rewritten by `just replace` (`--exclude`), `tools/terms/glossary.py lint-fix`, `tools/edit/batch.py`, the book scripts, the case scripts or `tools/edit/prose_report.py`; a stale row (a fix already applied but still listed) silently keeps protecting a record that no longer needs it                     |
| `topics.tsv`              | master, kind, topic_en, topic_es, note                                                                         | the registry row pairing one English topic to its Spanish translation (not an exception)                                                          | `tools/tree/align.py` (`pair_topics` stage 0), `tools/links/topics.py check`                                           | `just topics` (in `just lint`): `topics: N problems (rows M) -> ...`, must be 0. Maintained by `python3 -m tools.links.topics seed` and `tools/edit/rename_topic.py`, hand-edited only for rows the pairing cannot settle                                                                                                           |
| `variety-keep.txt`        | `Type:id  # reason`                                                                                            | a record that deliberately keeps vosotros/vos (36 Lessons, Tribunal/Daedric speech, prophecies, quoted ancient books)                             | `tools/checks/variety.py` (skips it; also its own keep file)                                                         | `just variety`: a row with no peninsular usage left is reported but does not fail (`hits` must be 0). Listed records are never rewritten by `tools/terms/glossary.py lint-fix`, `tools/edit/batch.py`, the book scripts, the case scripts or `tools/edit/prose_report.py` (not by `just replace`, which only excludes spell-nofix.txt) |
| `variety-lexicon.tsv`     | pattern, note, replacement (tab separated)                                                                     | one peninsular usage `variety` flags and its neutral Latin American replacement                                                                   | `tools/checks/variety.py`                                                                                            | not read by `keeps.py`, no staleness rule; a wrong pattern shows up as wrong or missing hits in `tmp/core/variety.tsv` under `just variety`                                                                                                                                                                                       |

`.githooks/pre-commit` runs the staged check subset before a commit, and `git
config core.hooksPath .githooks` (or `just hooks`) installs it. The hook only
calls `python3 -m tools.checks.runner --staged`; the runner decides
(plan/261020-0900/I4). It classifies each staged path through the layout
module: code (`tools/`, `tests/`, the `scripts/` alias, `justfile`) runs
`python3 -m unittest discover -s tests` first and then every check; a part of
a layer that a check reads (its plugins, ini, terms, topic registry, links,
keep and table files, or its `layer.toml`) runs every check; a commit that
stages only the decision logs or the digest runs only the digest gate; any
other path (other docs, scratch, assets, voice files) runs nothing. The
selector compares staged Dialogue JSON with `HEAD`: `topics` ignores only
changes to existing `DialogueInfo.text` values, while `dupes` additionally
requires the record to remain speaking. Added or deleted records, changed
ids, filters or deletion flags, blank/nonblank transitions, layer
declarations and checker changes run the structural checks. Run `just check`
for every check unconditionally. `SKIP_CHECKS=1 git commit` bypasses the hook
and says so. Without `nix` on PATH the spell check fails, and that failure is
the hook's.

`layers/core/terms/` is the single authority for current terminology. Each stable concept
ID carries English forms and sense, preferred and accepted Spanish, rationale,
rejections, decision references and an explicit matching policy. Use `just
term` before disputing a settled rendering: it searches IDs and English or
Spanish forms and returns every relevant sense; `--layer` shows the effective
definition and its override ancestry. Edit a concept in
`layers/<layer>/terms/collection.json`, keeping its ID stable when the Spanish
changes, and append the history to `DECISIONS.md` in the same change. A child
collection names one parent and gives an inherited override a full definition,
reason and decision reference (TOOLING 80).

`lint` compares each field with its resolved scope. Reservations run it in
reverse: a listed Spanish form requires one of the reservation's English forms
(forastero is reserved for outlander, outlanders and outland). An exception
belongs to a term and names
a direction, content scope, record type, ID, field and DialogueInfo topic with
a reason and an accepted/deferred status; it cannot exempt a name or rank
field, and unused ones are reported. Matching is whole-word, case- and
accent-folded, and only a term's listed forms are enforced; overlapping
concepts produce explicit non-enforcement rather than a guess. A term may
name the English senses it does not cover: `matching.excluded_english` lists
regexes, case-sensitive unless they say `(?i)`, whose matches are blanked
before the term's forms match, and `matching.names_only` enforces the term in
name fields only. Neither applies to a name field, and a rule that excuses
nothing is reported stale like an exception (TOOLING 328). Prefer a rule to a
run of record exceptions when one English phrase or spelling names the other
sense. `lint-fix` only
touches `name`, lists rather than writes a name that would pass the engine's
31 characters, honours both protected-record lists and refuses stale or
conflicting copies. Run it with `--dry-run` first.

`variety` flags peninsular Spanish for the neutral Latin American pass: the
vosotros rules are in `tools/checks/variety.py`, the word list and the keep file
are in the exceptions table above. It only reports.

`topic-collisions` reports dialogue lines that accidentally hyperlink a topic:
the engine links a topic id wherever it starts a word, case-insensitively and
with no end-of-word check, in a line whose speaker answers that topic. So a
translated id can be an ordinary Spanish word ("Vas", a Dwemer ruin, is also
the verb) or the start of one (`guar` in "guarnición", `Mara` in
"maravilla"). Every topic id is checked, against the speaker filters and the
cell filter as the engine applies them (TOOLING 231), and only in lines whose
English does not already use the English id, so deliberate links stay quiet.
Output: `tmp/core/topic-collisions.tsv`.

`links` and `topic-graph` are diagnostics; neither is in `just lint` or the
check set. `links` reports the opposite failure: a topic that
should link and does not. OpenMW only starts a keyword match at the text
start or after newline, space, tab, apostrophe, straight quote, "(" or "["
(TOOLING 142), so "¿Drulene Falen sigue...?" never links the name and the
player never learns the topic. The check mirrors the engine's walk, ignores
prefix matches and a Topic response that echoes its own topic, and must
report 0 lines. Output: `tmp/core/link-marks.tsv`.

`topic-graph` checks the whole hyperlink graph: for every aligned dialogue
line it runs the engine's keyword walk over the English with the English
topic ids and over the Spanish with the Spanish ids, keeps the links whose
topic the line's speaker can answer, and reports `missing` (the English
links a topic the Spanish does not) and `stray` (the reverse). It is a
diagnostic and excuses nothing (TOOLING 323, 344): the accepted differences
are `en-accident`/`en-drop` and `link`/`accident` rows of
`layers/core/links.tsv`, which `linkmap check` gates. An `en-drop` row with `*`
as the id covers a topic whose English links a common word in every sense,
like "faith" or "duty". The
alignment it reads pairs renamed topics from `topics.tsv`: an empty side
for an English topic with no Spanish record or a Spanish topic with no
English original, and a note saying why. `just topics` reports a record
with no row, a row naming a topic that is gone, a duplicate, or a Spanish
id of another kind the English does not carry. Only what the registry does
not name reaches the four heuristic stages, the last of which pairs by
master, entry count and cell-insensitive filter sequence (TOOLING 175).

`linkmap` (`tools/links/linkmap.py`, TOOLING 301) is the declared form of the
same graph and the link gate of the check set (TOOLING 323;
`topic-graph` is a diagnostic now). For every
spoken line, `layers/core/links.tsv` lists each Spanish link as `link`
(intended, any wording) or `accident` (keyed by the word that makes it),
and each English link the Spanish does not carry as `en-accident` or
`en-drop` with a note. `check` reports unreachable, undeclared,
new-accident, not-carried, unnoted and stale rows. `learnable` reports
any English-learnable topic the Spanish game no longer teaches, and any
AddTopic naming a dead id. `docs/links.md` has the format and the
maintenance rules. It is the one list of link exceptions: the old keep
files `topic-graph-keep.tsv` and `topic-collisions-ok.tsv`, whose every
row it carried, were deleted (TOOLING 344).

`batch-extract` turns a variety-style report into JSON batches: one object per
flagged field, with the English, the current Spanish, the flags, the speaker
or book, `protect` (cell names, and topic ids for texts the hyperlink
manifest does not cover, such as journal entries), `links` for a Topic,
Greeting or Persuasion line (its declared rows in `layers/core/links.tsv`: `link`
topics that must still link in any wording, `accident` words that may vanish,
`en` rows) and `twins` (other entries with identical English and their
Spanish). `batch-apply` writes a translated batch back into every plugin copy
of each record. It refuses the whole batch if an item drops a `%Placeholder`
or a book tag, loses a declared `link`, adds a link that is neither declared
nor in the item's `links_new`, or still reads peninsular. It rewrites the
touched lines' rows in links.tsv in the same run (`tools/edit/batch.py` has the
checks; TOOLING 325).

Each DialogueInfo item also carries `context`, what `just ctx` shows beyond
those fields: the speaker line, the decoded filters, the result script, the
previous and next line of the topic, candidate English lines when the English
is missing, and the names of the journals the filters name. Each named
journal is written once, whole, to `<batch>.journals.json` beside the batch
file and each chunk. Books get no `context`, since their text is already
whole. `--no-context` leaves it out, and `batch-apply` never reads it.

`.claude/workflows/translate-batches.js` is the reviewed-batch loop the prose
passes run on: each chunk goes to a Sonnet writer, which rewrites the flagged
lines against a brief (`docs/briefs/*-brief.md`), reading each item's `context`
and journals file instead of running `just ctx`, and runs the batch dry-run,
then
to an Opus verifier, which corrects clear defects, keeps the writer's version
where two readings are defensible, reports those as disputes and makes the
dry-run pass. The owner decides the disputes, `batch-apply` writes each
verified chunk, `spell` and `build` run, and the batch is committed (the cheap
model writes and the strong one reviews on the pilot's evidence, DECISIONS
40). Nothing in the workflow writes `layers/core/plugins/`. Run it with `args: {chunks: [...],
brief: "docs/briefs/20260904-variety-brief.md", what: "dialogue lines"}`.

In `tools/runs/`, `make_units.sh` re-extracts a range of plan units (plan
frozen in `layers/core/tables/prose-plan.tsv`) and dedupes cross-unit twins,
`apply_run.sh` dry-runs then applies a run's verified chunks, and
`scripts/pass6/checks.sh` stays one release as an alias of the check runner.
`run_loop.py` (`just run`) joins them for
one run, in two halves around the workflow, which only the session can
launch. `prepare` extracts the units and writes the workflow's args to
`tmp/runs/<name>.args.json`. `finish` reads that file and the workflow
journals. It lists the disputes in `tmp/runs/<name>.disputes.json`, dry-runs
every verified file again, spellchecks the proposed text and prints a draft
run-log row. With `--apply` it applies the files and runs the check set. It
refuses while a chunk lacks a verified file or a passing dry-run, and while
disputes are open, unless `--decided` is given. It keeps no state: each call
recomputes from disk (TOOLING 345). `apply_run.sh` takes arbitrary file lists; the
run's coverage is the owner's to track. The two halves of the casing pass
(ROADMAP pass 4) both read
`layers/core/tables/proper-nouns.tsv` (the words that keep their capital), print
a before/after TSV and write only with `--apply`. `fetch-references` moves its
ignored `references/openmw/` checkout to the current upstream `stable` tag,
printing the commit for citations; local edits block the update.

`STATUS.md` is the working board: which units are done, what is queued.
In `docs/`, `GUIDELINES.md` holds the style conventions, `ROADMAP.md` the work
passes in order, `DECISIONS.md` the append-only log of choices, `TOOLING.md`
the same for the scripts. `DIGEST.md` states the live rules of both logs by
topic, read before them; `just digest` fails when it misses an entry or cites
a wrong one. `just doc-paths` fails when a live doc cites a repository path
git does not track; the log entries up to TOOLING 369, the run-log archive,
`docs/evidence/` and a finished plan keep the paths of their day.

## OpenMW setup

### Players

Unzip `tes3-es-<version>.zip` (from `just release`) anywhere. The folder `tes3-es/`
is an OpenMW data directory: the plugins, the assets, `LEEME.txt` (the
install steps in Spanish) and `pegar-en-openmw.cfg`. A player pastes that
file's lines at the end of their own openmw.cfg (on macOS
`~/Library/Preferences/openmw/openmw.cfg`, on Linux
`~/.config/openmw/openmw.cfg`, on Windows
`Documents\My Games\OpenMW\openmw.cfg`) and replaces the placeholder in
its `data=` line with the folder's full path. The block carries that
`data=`, the three `content=` lines and the character-creation questions
and level-up messages as `fallback=` lines, between two marker comments.
At the end of the file it comes after the game's own `data=` and master
`content=` lines, so the Spanish plugins load over the English masters,
and a repeated `fallback=` key takes the last value
(`components/fallback/validate.cpp#Fallback::validate`). Removing the
block uninstalls the translation.

The release does not ship an `openmw.cfg` for a `config=` line. OpenMW
makes the last config directory the user config directory
(`components/files/configurationmanager.cpp#ConfigurationManager::getUserConfigPath`,
references/openmw f4bec414), so a chained release folder would collect the
player's settings.cfg, keybindings, launcher state, Lua storage and logs,
and lose them on the next upgrade. To upgrade, a player replaces the
folder; their settings live elsewhere. If the new `pegar-en-openmw.cfg`
differs, they replace the pasted block too.

The release ships loose files, not `out/core/tes3-es.bsa`. That is the release
format for OpenMW: it registers every BSA first and every data directory
after, so any loose file in a data directory overrides the same path in
any BSA (`components/vfs/registerarchives.cpp#VFS::registerArchives`), and
a loose folder needs no `fallback-archive=` line. `just bsa` still builds
the archive for the custom engine of TOOLING 210.

### Development

openmw.cfg points at this repo directly, after the game's own data directory:

    data="/path/to/tes3-es/layers/core/assets"
    data="/path/to/tes3-es/out/core"
    content=Espanol - Morrowind.esp
    content=Espanol - Tribunal.esp
    content=Espanol - Bloodmoon.esp

These two lines moved with the layer-first layout: a setup from before it
points at `data` and `out` and must change them to the lines above. So
`just build` is all that is needed; restart OpenMW or reload the save to
pick up the new plugins. `OPENMW_DATA` is only for copying `out/core/` somewhere
else instead.

The character-creation questions and level-up messages live in
`layers/core/assets/Morrowind.ini`, not in a plugin. They are edited as `Ini` records in
`layers/core/ini/Morrowind.json`, which spell, variety and the batch tools scan like any
plugin directory; `just build` packs the JSON back into the ini
(`tools/build/ini_text.py`). `tools/build/fallback.py` then turns the text-bearing
ini keys into the `fallback=` lines OpenMW reads, the same way
`openmw-iniimporter` would (`just release` does this). For a development
config, paste its output into openmw.cfg, or run the importer once:

    python3 -m tools.build.fallback layers/core/assets/Morrowind.ini >> ~/Library/Preferences/openmw/openmw.cfg

## Dependencies

- tes3conv (Greatness7/tes3conv), provided by `nix develop` (flake.nix). Does the esp<->JSON
  conversion. Handles the Windows-1252 encoding of the plugins, so JSON is UTF-8.
- tes3cmd (optional), for ad hoc inspection of the built plugins, e.g.
  `../tes3cmd/tes3cmd dump --match "phrase" out/core/Espanol\ -\ Morrowind.esp`.
- python3, just, jq, and hunspell with the es_ES dictionary. `nix develop`
  provides all of them (flake.nix); hunspell is only needed by `just spell`.

## What tes3conv normalizes

tes3conv rewrites plugins in a canonical form, so a plugin it reads and
writes back is not byte-identical to the input, and after one round trip the
output is a fixed point. The changes are cosmetic to the game engine:

- empty subrecords are dropped (e.g. an empty FNAM display name)
- strings gain or lose a trailing NUL
- junk bytes in DELE markers and AIDT padding become zero
- `object_count: 1` (the default) is not written
- the cell reference counter NAM0 is recomputed
- a record carrying a DELE subrecord also gets the Deleted header flag
- already-deleted dialogue entries gain an empty DATA block
- cell references are written in tes3conv's own order, so they may come
  back reordered
- the header's `num_objects` is recomputed from the records written
- `tools/tree/split.py split` of a built plugin need not number its `NN_`
  files as `layers/core/plugins/` does; compare records, not filenames
