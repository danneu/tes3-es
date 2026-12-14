# Morrowind English->Spanish translation, kept unpacked as JSON for editing.
#
# Every recipe that reads a layer takes it as its first argument, or as
# `--layer <id>` among the arguments it passes on; left out, it is the root
# layer. Where a layer's parts live is answered by tools/layout.py (`layout`
# below), never spelled here (plan/261020-0900/I1).
#
#   nix develop    enter the shell with tes3conv and dream_archivetool
#   just build     a layer's plugins -> its out folder, with the assets packed
#                  into a BSA; openmw.cfg reads that folder and the assets
#                  directly ($OPENMW_DATA optionally copies the plugins elsewhere)
#   just release   every layer (or one) checked, assembled and zipped as
#                  release/<name>-<version>.zip, each clean release recorded
#   just publish   the recorded zips as a GitHub draft release with given notes
#   just check     the check set of a layer, with a receipt

set shell := ["bash", "-euo", "pipefail", "-c"]

tes3conv := env_var_or_default("TES3CONV", "tes3conv")
# The tools that convert plugins read it (tools/mods/source.py#tes3conv).
export TES3CONV := tes3conv
archive_tool := "dream_archivetool"
layout   := "python3 -m tools.layout"

# OpenMW data directory to install built plugins into. Leave unset to only
# write the layer's out folder. Example: OPENMW_DATA="$HOME/Games/Morrowind/Data Files"
export OPENMW_DATA := env_var_or_default("OPENMW_DATA", "")

default:
    @just --list

# Fetch or refresh third-party source references (OpenMW stable)
fetch-references:
    bash tools/build/fetch_references.sh

# The archive is for the custom engine, which loads Morrowind-style
# layered archives; the OpenMW release ships loose files instead
# (docs/DEVELOPMENT.md#the-release-folder). Packing only what git tracks
# keeps untracked files (such as .DS_Store) and OpenMW-only l10n files
# out of the archive. An archive whose note still holds is kept, and a
# failed pack keeps the old one (tools/build/bsa.py).
# Pack a layer's tracked game assets into a TES3 BSA for the custom engine
bsa layer="":
    #!/usr/bin/env bash
    set -euo pipefail
    # A mod layer's records never read the archive, which packs every
    # clip's bytes: a mod build's record leaves this step out, as `build`
    # runs it first (tools/build/record.py, plan/261104-1800/D1).
    unset TES3ES_BUILD_TRACE
    # It writes the out folder, so it holds the build lock
    # (tools/build/lock.py), unrecorded as the rest of it.
    [ -n "${TES3ES_BUILD_STEP:-}" ] || exec python3 -m tools.build.lock "{{just_executable()}}" bsa "{{layer}}"
    L=$({{layout}} layer "{{layer}}")
    [ -z "$({{layout}} mod "$L")" ] || exit 0   # a mod layer ships no assets
    command -v "{{archive_tool}}" >/dev/null || { echo 'missing {{archive_tool}}; enter `nix develop`' >&2; exit 1; }
    art=$({{layout}} path "$L" assets)
    out=$({{layout}} out "$L")
    tmp=$({{layout}} tmp "$L")
    archive="${out:?}/$({{layout}} release "$L").bsa"
    # The fixed stage an older build left (TOOL-0792).
    rm -rf "${tmp:?}/bsa-data"
    # git runs from the shell: a build's Python may start no git
    # (tools/checks/cache.py#SPAWNS). The empty name after a whole listing
    # tells the module git succeeded; it picks the packed folders.
    (cd "$art" && git ls-files -z && printf '\0') \
        | python3 -m tools.build.bsa "{{archive_tool}}" "$art" "$archive" "$tmp"

# Packs the layer's ini source into its built ini text first (see
# tools/build/ini_text.py), joins each plugin directory into <name>.esp in the
# layer's out folder, and builds the layer's BSA.
build layer="":
    #!/usr/bin/env bash
    set -euo pipefail
    [ -n "${TES3ES_BUILD_STEP:-}" ] || exec python3 -m tools.build.lock "{{just_executable()}}" build "{{layer}}"
    # The archive first, under the same hold of the build lock as the
    # plugins, so no other holder runs between them.
    just bsa "{{layer}}"
    # The layer's id and what else this recipe asks of the layout, from one
    # process (tools/layout.py#build_facts); `declare` sets each value as
    # written, running nothing in it.
    facts=$({{layout}} build "{{layer}}")
    while IFS='=' read -r key value; do declare "$key=$value"; done <<< "$facts"
    # A mod layer's records are generated onto its parent's alignment
    # (tools/mods/generate.py), then packed onto its parent's build into
    # its plugin file (tools/mods/pack.py). Each chain runs only when its
    # record does not hold: the records', then the plugin file's, which
    # also needs current records. Every Python step of a chain records
    # what it reads, from one start (a caller's own start wins), and its
    # record is sealed from them last (tools/build/record.py).
    if [ -n "$mod" ]; then
        # `aligned` is the translation layer whose alignment the records
        # read: the parent, or a mod parent's own
        # (tools/layout.py#Tree.translation).
        unset TES3ES_BUILD_TRACE
        # A mod parent's records and plugin first, each its own chain and
        # outside this layer's: the records read the parent's records, the
        # pack its plugin's size, and both stay stale while the parent's
        # are (tools/build/record.py#check, plan/261126-1044/D2).
        if [ -n "$parent_mod" ]; then
            just build "$parent"
        fi
        export BUILD_STARTED_NS=$(python3 -m tools.build.outputs started --layer "$L")
        trace=$(python3 -m tools.build.record begin --layer "$L")
        if ! python3 -m tools.build.record check --layer "$L"; then
            mkdir -p "$trace/records"
            export TES3ES_BUILD_TRACE="$trace/records"
            just align "$aligned"
            python3 -m tools.checks.mod_source --layer "$L"
            python3 -m tools.mods.generate build --layer "$L"
            TES3ES_BUILD_TRACE= python3 -m tools.build.record seal --layer "$L" \
                --trace "$trace/records"
            unset TES3ES_BUILD_TRACE
        fi
        if ! python3 -m tools.build.record check --layer "$L" --kind plugin; then
            mkdir -p "$trace/plugin"
            export TES3ES_BUILD_TRACE="$trace/plugin"
            # A translation parent's build, traced into this chain; a mod
            # parent was built above, outside it.
            if [ -z "$parent_mod" ]; then
                just build "$parent"
            fi
            python3 -m tools.mods.pack --layer "$L"
            TES3ES_BUILD_TRACE= python3 -m tools.build.record seal --layer "$L" --kind plugin \
                --trace "$trace/plugin"
        fi
        exit 0
    fi
    mkdir -p "$tmp" "$out"
    python3 -m tools.build.ini_text pack "$ini_source" "$ini_built"
    # Every plugin is converted before any replaces the out folder's
    # (tools/build/outputs.py).
    python3 -m tools.build.outputs plugins --layer "$L"
    # One <plugin>.top per plugin from the phrase-forms table, for the
    # explicit @word# links of DEC-0388 (none when the table is empty).
    python3 -m tools.links.phrase_forms build --layer "$L"
    # The markup step reads the English masters' dumps, which `just align`
    # writes and keeps current. A fresh tree's first build has none, so it
    # makes each missing one; one already there is align's to refresh.
    paste <({{layout}} masters "$L") <({{layout}} english "$L") \
        | while IFS=$'\t' read -r master dump; do
            if [ ! -f "$dump" ]; then
                just _need-mw-data
                mkdir -p "$(dirname "$dump")"
                python3 -m tools.build.outputs convert "$MW_DATA/$master.esm" "$dump"
            fi
        done
    # One <plugin>.mrk per plugin once the layer's topics link only by
    # markup; none while tools/links/markup.py#TRANSLATION is off.
    python3 -m tools.links.markup build --layer "$L"
    # One <plugin>.cel per plugin from the cell-name table (TOOL-0630).
    # Traced like the .top step, so a mod chain knows who wrote the files.
    python3 -m tools.tree.cel_files build --layer "$L"
    # The Spanish videos, each only once every line has a clip and only
    # when an input changed (tools/video/build.py, TOOL-0601). A mod
    # layer's records never read them, so a mod chain's trace leaves this
    # step out, as it does the archive. A layer with no video table has none.
    TES3ES_BUILD_TRACE= python3 -m tools.video.build --layer "$L"
    # This recipe does not build the erratas: they read the mod layers'
    # plugins, so they are built after them (tools/build/errata.py,
    # DEC-0534). It installs only its own plugins, never the errata that
    # the errata build leaves in the out folder.
    if [ -n "$OPENMW_DATA" ]; then
        echo "install: $OPENMW_DATA"
        while IFS= read -r dir; do
            cp "$out/$(basename "$dir").esp" "$OPENMW_DATA/"
        done < <({{layout}} plugins "$L")
        cp "$out"/*.bsa "$OPENMW_DATA/"
        shopt -s nullglob; beside=("$out"/*.top "$out"/*.cel "$out"/*.mrk); shopt -u nullglob
        [ ${#beside[@]} -eq 0 ] || cp "${beside[@]}" "$OPENMW_DATA/"
        # A plugin's own .mrk its build no longer writes is removed, so an
        # old keyword map never outlives the build (plan C7).
        while IFS= read -r dir; do
            stem="$(basename "$dir")"
            [ -e "$out/$stem.mrk" ] || rm -f "$OPENMW_DATA/$stem.mrk"
        done < <({{layout}} plugins "$L")
    fi

# Grep a layer's unpacked text for a phrase seen in game
find phrase layer="":
    grep -rn --include='*.json' -i -- "{{phrase}}" "$({{layout}} path "{{layer}}" plugins)"

# Directory holding the English masters (Morrowind.esm and the expansions).
# No default: each machine sets it, for example in .envrc (see .envrc.example).
export MW_DATA := env_var_or_default("MW_DATA", "")

# Stop with a clear message when MW_DATA is not set
_need-mw-data:
    @if [ -z "$MW_DATA" ]; then \
        echo 'MW_DATA is not set. Point it at the "Data Files" directory that holds the English' >&2; \
        echo 'masters (Morrowind.esm and the expansions), for example in .envrc:' >&2; \
        echo '  export MW_DATA="$HOME/Games/Morrowind/Data Files"' >&2; \
        exit 1; \
    fi

# Regenerate README voice-porting progress from the English and Spanish audio.
voice-progress layer="": _need-mw-data
    python3 -m tools.voice.voice_progress "$MW_DATA/Sound/Vo" --layer "{{layer}}" \
        --provenance "$({{layout}} path "{{layer}}" voice-provenance)"

# List generated clips whose record text no longer matches what was voiced
# (letters-only compare, so synthesis respellings and *emphasis* do not count).
# `just voice-stale [layer] [--out <tsv>]`
voice-stale layer="" *args:
    python3 -m tools.voice.voice_stale --layer "{{layer}}" {{args}}

# Delete Spanish clips with their provenance entries, by line id or clip
# path: the fix for a voice-text mismatch (DEC-0399).
# `just voice-drop [layer] [--dry-run] <info-id|clip>...`
voice-drop layer="" *targets:
    python3 -m tools.voice.clips drop --layer "{{layer}}" {{targets}}

# Publish an actor's recording as a line's Spanish clip, which no take
# replaces until it is dropped (TOOL-0618); with no arguments, count the
# clips by kind and list the recordings.
# `just voice-actor install <clip, as voice-ui shows it> <recording>`
voice-actor *args: _need-mw-data
    python3 -m tools.voice.actor {{args}}

# Delete the takes waiting in review that say a line's old words (TOOL-0543).
# `just voice-prune [layer] [--dry-run]`
voice-prune layer="" *flags:
    python3 -m tools.voice.clips prune --layer "{{layer}}" {{flags}}

# A voice run's chunks: a bank's lines and every line that must read the
# same, each such set whole in one chunk (TOOL-0545).
# `just voice-unit b/f voice-bf [--layer <id>] [--chunk 40]`
voice-unit bank name *flags:
    python3 -m tools.runs.voice_unit "{{bank}}" "{{name}}" {{flags}}

# Write down an English clip no record plays with ElevenLabs speech-to-text,
# into its row of the layer's unscripted-clip table (TOOL-0598).
# `just transcribe <vo path> [--layer ID]`, the path as voice-ui shows it.
transcribe path *args: _need-mw-data
    python3 -m tools.voice.transcribe "{{path}}" {{args}}

# Local UI for generating and promoting Spanish voice files (ElevenLabs),
# every layer's lines at once (plan/261103-1304/D8). Builds the Solid UI
# first; `pnpm --dir tools/voice/ui/web watch` rebuilds it on every edit
# while the server runs.
voice-ui:
    pnpm --dir tools/voice/ui/web install --frozen-lockfile --loglevel error
    pnpm --dir tools/voice/ui/web build --logLevel warn
    python3 -m tools.voice.ui.server

# Clone a character's voice from its longest neutral lines, save its tones and
# generate one test line per tone to audition in voice-ui. A group key names its
# default character, made after the group when it has none.
# `just voice-clone <character id|group> [--tone TONE] [--dry-run]`; characters
# are core's, so no layer.
voice-clone bank *args: _need-mw-data
    python3 -m tools.voice.baseline clone "{{bank}}" {{args}}

# Give every line of the targets, in order, one candidate to review in
# voice-ui (nothing is published until the owner uses one), and stop before
# the month's credits fall below the floor; rerun to go on. A character id
# names the lines that speak as it, a group key the group's lines. Every
# layer's lines are filled unless --layer names one.
# `just voice-fill <character id|group>... [--layer ID] [--floor PCT] [--rate N] [--tone TONE]
#   [--limit N] [--direction TEXT]... [--dry-run]`; quote a direction with spaces.
# Each --direction makes its own take of a line; `--direction ""` one with none.
[positional-arguments]
voice-fill +args: _need-mw-data
    python3 -m tools.voice.baseline fill "$@"

# Remake a character's takes through the `effect` it has now, from their raw
# files (no credits), and publish its promoted ones again.
# `just voice-effect <character id|group>`, e.g. `just voice-effect Misc/a2-6_azura`.
voice-effect group: _need-mw-data
    python3 -m tools.voice.effect "{{group}}"

# Build the layer's aligned table: English vs Spanish text, one row per field.
# Dumps each English master the layer sees with tes3conv first.
align layer="": _need-mw-data
    #!/usr/bin/env bash
    set -euo pipefail
    [ -n "${TES3ES_BUILD_STEP:-}" ] || exec python3 -m tools.build.lock "{{just_executable()}}" --no-deps align "{{layer}}"
    L=$({{layout}} layer "{{layer}}")
    paste <({{layout}} masters "$L") <({{layout}} english "$L") \
        | while IFS=$'\t' read -r master dump; do
            mkdir -p "$(dirname "$dump")"
            # Replaced whole, for a reader such as voice-ui (tools/build/outputs.py).
            python3 -m tools.build.outputs convert "$MW_DATA/$master.esm" "$dump"
        done
    mkdir -p "$({{layout}} tmp "$L")"
    python3 -m tools.tree.align "$({{layout}} aligned "$L")" --layer "$L"

# Show the English and Spanish text of one record: `just en [<type>] <id> [layer]`.
# Builds the layer's aligned table first if it is not there yet.
en a b="" layer="":
    @[ -f "$({{layout}} aligned "{{layer}}")" ] || just align "{{layer}}"
    @if [ -n "{{b}}" ]; then \
        python3 -m tools.edit.en "$({{layout}} aligned "{{layer}}")" "{{a}}" "{{b}}"; \
    else \
        python3 -m tools.edit.en "$({{layout}} aligned "{{layer}}")" "{{a}}"; \
    fi

# Every player-visible text the working tree changes against a git ref
# (default HEAD), in every layer's plugins, mod stores and name tables:
# record, old, new.
# Run it before a commit to see side edits (tools/edit/changed.py).
changed ref="HEAD":
    @python3 -m tools.edit.changed "{{ref}}"

# The check set, reusing each stored result whose inputs are unchanged
# (tools/checks/cache.py), then every visible text the working tree (staged
# and unstaged) changes against HEAD, for the committer to hold against the
# owner's request. The list prints even when a check fails, and the recipe
# exits with check-quick's status, else the list's (TOOL-0549). Run before
# every commit. A release and a ratchet change need the full `just check`.
precommit:
    #!/usr/bin/env bash
    set -uo pipefail
    just check-quick
    checks=$?
    python3 -m tools.edit.changed HEAD
    listed=$?
    if [ "$listed" -eq 0 ]; then
        echo "precommit: confirm each record listed above is in the owner's request."
    else
        echo "precommit: no list of changed records (exit $listed); fix what it names." >&2
    fi
    if [ "$checks" -ne 0 ]; then
        echo "precommit: check-quick failed (exit $checks)." >&2
        exit "$checks"
    fi
    exit "$listed"

# Everything needed to judge a record: `just ctx [<type>] <id> [--full] [--layer <id>]`,
# or several `<type> <id>` pairs in one call, which read the layer once.
# English, Spanish, the record's note and its terms' reasons, speaker, topic,
# filters, audience, journal, neighbours, twins and the phrases a rewrite must keep. Builds the root layer's aligned table if it
# is missing.
[positional-arguments]
ctx *args:
    @[ -f "$({{layout}} aligned)" ] || just align
    @python3 -m tools.edit.ctx "$@"

# List English names with more than one Spanish rendering (glossary candidates)
glossary-candidates layer="": (align layer)
    python3 -m tools.terms.glossary candidates "$({{layout}} aligned "{{layer}}")"

# Report names whose Spanish names a different item kind than the English
typecheck layer="": (align layer)
    just _typecheck "{{layer}}"

_typecheck layer="":
    python3 -m tools.terms.typecheck "$({{layout}} aligned "{{layer}}")"

# Look up settled terminology by ID or English/Spanish form (supports --layer and --json)
[positional-arguments]
term *args:
    @python3 -m tools.terms.term "$@"

# Write the untracked term-to-decision index under tmp/ (TOOL-0080)
term-index:
    @python3 -m tools.terms.term --write-index

# Report Spanish text that diverges from its field's term scope; a stale term
# exception fails it. `just lint [layer] [--explain] [--json]`
lint layer="" *args: (align layer) (linkmap layer) (topics layer) (coverage layer) (dupes layer)
    just _lint "{{layer}}" {{args}}

_lint layer="" *args:
    python3 -m tools.terms.glossary check "$({{layout}} aligned "{{layer}}")" {{args}}

# Exceptions: the layer's link-keep file (id, topic, note). Report dialogue
# lines where "¿" or "¡" hides a topic link (the engine's separators do not
# include them). Summary on stderr; an optional diagnostic; exits 1 only on a stale row
links layer="": (align layer)
    just _links "{{layer}}"

_links layer="":
    python3 -m tools.links.link_marks --layer "{{layer}}" \
        --aligned "$({{layout}} aligned "{{layer}}")"

# Rewrite the name fields `lint` reports to the glossary form, over every
# layer's plugins (pass --dry-run first): `just lint-fix [layer] [--dry-run]`
lint-fix layer="" *args: (align layer)
    python3 -m tools.terms.glossary fix "$({{layout}} aligned "{{layer}}")" {{args}}

# Report dialogue lines that accidentally hyperlink a Spanish topic id
# (every topic id; speaker and cell filters), skipping what the layer's
# links.tsv declares
topic-collisions layer="": (align layer)
    python3 -m tools.links.topic_collisions --layer "{{layer}}"

# Diagnostic (TOOL-0301): report dialogue lines whose links differ from
# the English, raw (nothing excused; the accepted differences are rows of the
# layer's links.tsv). Not in the check set; linkmap is the link gate.
topic-graph layer="": (align layer)
    just _topic-graph "{{layer}}"

_topic-graph layer="":
    python3 -m tools.links.topic_graph --layer "{{layer}}"

# The declared hyperlink manifest (the layer's links.tsv, TOOL-0301): every
# link of every spoken line declared, every English-learnable topic still
# learnable. Must report 0 problems and 0 lost/unpaired/dead-addtopic
linkmap layer="": (align layer)
    just _linkmap "{{layer}}"

_linkmap layer="":
    python3 -m tools.links.linkmap check --layer "{{layer}}"
    python3 -m tools.links.linkmap learnable --layer "{{layer}}"

# The committed English<->Spanish topic pairing (the layer's topics.tsv);
# must report 0 problems
topics layer="": (align layer)
    just _topics "{{layer}}"

_topics layer="":
    python3 -m tools.links.topics check --layer "{{layer}}"

# Exceptions: the layer's coverage-keep file. English or Spanish fields with
# no partner in the aligned table; must report 0 en-only, 0 es-only, 0 stale
# (tools/checks/coverage.py, DEC-0178)
coverage layer="": (align layer)
    just _coverage "{{layer}}"

_coverage layer="":
    python3 -m tools.checks.coverage check --layer "{{layer}}"

# Every non-text value of the plugins equals the GOG masters outside
# DEC-0348(3)'s exceptions (records, cells, dialogue); other exceptions
# live in the layer's esm-drift-keep file. Must report 0 drift, 0 stale.
# Needs the English dumps.
esm-reverts layer="": (align layer)
    just _esm-reverts "{{layer}}"

_esm-reverts layer="" *args:
    python3 -m tools.checks.check_esm_reverts --layer "{{layer}}" {{args}}

# Exceptions: the layer's dupes-keep file. A Spanish line the English still
# says beside it, and a renamed topic whose English original is still live;
# replays the load order as OpenMW does. Must report 0 line, 0 topic, 0 stale
# (tools/checks/dupes.py)
dupes layer="": (align layer)
    just _dupes "{{layer}}"

_dupes layer="":
    python3 -m tools.checks.dupes check --layer "{{layer}}"

# Every DECISIONS.md and TOOLING.md entry is cited in DIGEST.md by its token
# (DEC-NNNN, TOOL-NNNN), and every cite names a real entry. Must report
# 0 missing, 0 unknown, 0 empty.
digest:
    just _digest

[positional-arguments]
_digest *args:
    python3 -m tools.checks.digest_check "$@"

# No live doc cites a repository path git does not track (plan I5):
# `doc-paths: <file>:<line> <path>` per problem; must report 0
doc-paths:
    just _doc-paths

_doc-paths:
    python3 -m tools.checks.doc_paths

# Every DEC-/TOOL-/RUN- token in a live file is well formed and names a live
# entry, and no retired cite spelling is left (tools/checks/cites.py):
# `cites: <file>:<line> <kind> <token>` per problem; must report 0
cites:
    just _cites

_cites:
    python3 -m tools.checks.cites

# The size budgets of STATUS.md, DIGEST.md and the log entries
# (tools/checks/sizes.py, plan/261022-1259/D12); warns over a cap
sizes:
    just _sizes

_sizes:
    python3 -m tools.checks.sizes

# Every tracked evidence file, brief and plan is cited or belongs to an open
# plan (tools/checks/orphans.py, plan/261022-1259/I5); must report 0
orphans:
    just _orphans

_orphans:
    python3 -m tools.checks.orphans

# Every record note is pinned to the text of the lines that show it, sits on
# its chain's original line, and stays short and off the keep reasons
# (tools/checks/notes.py, plan/261022-1259/I2, I3); must report 0
notes layer="":
    @[ -f "$({{layout}} aligned "{{layer}}")" ] || just align "{{layer}}"
    python3 -m tools.checks.notes --layer "$({{layout}} layer "{{layer}}")"

# Write, re-pin or drop a record's note: `just note pin|set|drop <type> <id>
# [text] [--topic T]` (tools/edit/notes.py). Re-read the note against the text
# before `pin`: the pin certifies that it still holds.
[positional-arguments]
note *args:
    @[ -f "$({{layout}} aligned)" ] || just align
    @python3 -m tools.edit.notes "$@"

# The errata log's `pfp` column against Patch for Purists' own fixes, judged
# as the errata build judges them (tools/build/errata.py#against_pfp,
# TOOL-0556); it reads the mod layers' shipped overlays, so build them first.
# List or rewrite the column: `just errata-pfp [--write] [--layer <id>]`
[positional-arguments]
errata-pfp *args:
    python3 -m tools.build.errata pfp "$@"

# Rewrite the layer's default font, its licence and its coverage table from
# the pinned MysticCards in references/openmw (tools/build/font.py, TOOL-0374)
font layer="":
    nix develop -c python3 -m tools.build.font --layer "{{layer}}"

# Every character the default font draws is in the shipped font; must report
# 0 problems (tools/checks/glyphs.py)
glyphs layer="":
    python3 -m tools.checks.glyphs --layer "{{layer}}"

# Inverted marks, spaces, invisible characters, quotes, "--", capitals the
# logs lower, numbers, gold, months, "Lord", placeholders and book tags
# against the English; must report 0 problems, 0 stale
# (tools/checks/typography.py, exceptions in the layer's typography-keep file)
typography layer="": (align layer)
    python3 -m tools.checks.typography --layer "{{layer}}"

# Remove every layer's scratch outputs and built plugins. It waits for the
# build lock, as a build does, so it never pulls files from under a running
# build or check run (tools/build/lock.py); the lock file stays.
clean:
    #!/usr/bin/env bash
    set -euo pipefail
    [ -n "${TES3ES_BUILD_STEP:-}" ] || exec python3 -m tools.build.lock "{{just_executable()}}" --no-deps clean
    for L in $({{layout}} layers); do
        tmp=$({{layout}} tmp "$L")
        out=$({{layout}} out "$L")
        rm -rf "${tmp:?}" "${out:?}"
    done

# Spellcheck a layer's Spanish text with hunspell es_ES (run inside `nix develop`)
spell layer="":
    mkdir -p "$({{layout}} tmp "{{layer}}")"
    python3 -m tools.checks.spell "$({{layout}} tmp "{{layer}}")/spell.tsv" --layer "{{layer}}"

# Exceptions: the layer's variety-keep list, which is also read as the
# report's own keep file: a listed record with no peninsular usage left is
# reported as stale. Not a gate -- the list is the tree's never-edited
# registry (TOOL-0181). Report peninsular Spanish (vosotros, coger, vale...)
# -> variety.tsv in the layer's tmp folder: `just variety [layer] [--category ...]`
variety layer="" *args:
    mkdir -p "$({{layout}} tmp "{{layer}}")"
    python3 -m tools.checks.variety "$({{layout}} tmp "{{layer}}")/variety.tsv" --layer "{{layer}}" {{args}}

# Check the layer's OpenMW engine UI text (<context>/es.yaml) against the
# pinned English: key parity and order, ICU placeholders, and whether a value
# that a GameSetting already covers still agrees with it. Must report 0
# errors. Takes --layer.
l10n *args:
    python3 -m tools.checks.l10n_check {{args}}

# Select prose by batch unit -> a variety-style report batch-extract can read.
# `just prose-report --write-plan tmp/prose-plan.tsv` writes the whole pass-6
# partition; `just prose-report --plan tmp/prose-plan.tsv --out-dir tmp/prose`
# writes one report per unit; a bare selector writes one report to tmp/prose.tsv:
# `just prose-report --plugin Morrowind --quest A1_1_FindSpymaster`. Takes --layer.
prose-report *args:
    mkdir -p tmp/prose
    python3 -m tools.edit.prose_report tmp/prose.tsv {{args}}

# Check proposed text before it is applied (requires nix develop).
[positional-arguments]
spell-batch +args:
    python3 -m tools.runs.spell_batch "$@"

# The check set of a layer, with a receipt under its tmp folder; `out` names
# the receipt folder (default: a new timestamped one).
check layer="" out="":
    python3 -m tools.checks.runner --layer "{{layer}}" {{ if out == "" { "" } else { "--out " + quote(out) } }}

# Defer integration checks on text edits and reuse unchanged results
# (tools/checks/cache.py): what `just precommit` runs. Only the full
# `just check` verifies a release or a ratchet change.
check-quick layer="":
    python3 -m tools.checks.runner --layer "{{layer}}" --reuse

# One pass 6 run around the translate-batches workflow (TOOL-0345):
# `just run prepare mw-mq 29 42 --brief docs/briefs/b.md --what "dialogue lines"`,
# then `just run finish tmp/runs/mw-mq-29-42.args.json [--apply --decided]`.
# `prepare` takes --layer.
[positional-arguments]
run *args:
    python3 -m tools.runs.run_loop "$@"

# Rewrite a layer's ratchet from a check receipt (default: its last run),
# keeping the notes: `just ratchet [--layer <id>] [receipt]`
[positional-arguments]
ratchet *args:
    @python3 -m tools.checks.runner --ratchet "$@"

# Pull the records a variety report flags into a JSON batch for translation;
# each DialogueInfo item carries ctx's context and its journals sit in
# <out>.journals.json (TOOL-0327). Takes --layer.
batch-extract report out *args:
    mkdir -p "$(dirname "{{out}}")"
    python3 -m tools.edit.batch extract "{{report}}" "{{out}}" {{args}}

# Write a translated batch back into the layer's plugins and its rows into the
# layer's links.tsv (TOOL-0325; pass --dry-run first). Takes --layer.
batch-apply batch *args:
    python3 -m tools.edit.batch apply "{{batch}}" {{args}}

# The workflow's dry-run of one batch file against a layer: checks only.
batch-apply-dry layer batch:
    python3 -m tools.edit.batch apply "{{batch}}" --layer "{{layer}}" --dry-run

# A mod layer's coming wave of names: its recurring family words for review,
# before the wave is extracted (TOOL-0667). `strings` is the wave's
# `strings list` TSV; `just families-check` checks the reviewed list.
families layer strings out *args:
    python3 -m tools.mods.families scan --layer "{{layer}}" --strings "{{strings}}" --out "{{out}}" {{args}}

# Fail each item of an approved family (a `term` in the reviewed list) that
# lacks its term: chunk files as extracted, or the wave's strings TSV.
families-check layer families +files:
    python3 -m tools.mods.families check --layer "{{layer}}" --families "{{families}}" {{files}}

# Apply whole-word replacements from a TSV (from<TAB>to) to a layer's Spanish
# text; the layer's spell-nofix list is never edited. Takes --layer.
replace fixes *args:
    python3 -m tools.edit.replace "{{fixes}}" {{args}}

# A release folder is a plain OpenMW data directory: the layer's built
# plugins, core's tracked assets, LEEME.txt (from its player notes) and
# pegar-en-openmw.cfg, the lines a player pastes at the end of their own
# openmw.cfg (data= with a placeholder path, content= in load order, and for
# core the Morrowind.ini text as fallback= lines and last the default font).
# It is not chained with config=: OpenMW makes the last config directory the
# user one, so settings, keybindings and logs would land in it.
# tools/build/release.py runs the check set once (it builds what ships),
# assembles every named layer, compares each folder's hash with the
# root layer's `releases` table, and only then writes: a clean release's zip and
# row, or with --dirty a <name>-<version>-dirty.zip and no row. One refused
# layer writes nothing (TOOL-0532). The bare form also releases the
# tes3-es-completo bundle: every zip's content in one folder (DEC-0534).
# Release every layer, or one: `just release [layer] [--dirty]`
[positional-arguments]
release *args:
    python3 -m tools.build.release "$@"

# Create the GitHub draft release of the current version from its recorded
# zips and the given notes, refusing unless every row, zip, commit and tag
# agrees (tools/build/publish.py, TOOL-0533); the owner publishes the draft.
# `just publish --notes-file <path>`
[positional-arguments]
publish *args:
    python3 -m tools.build.publish "$@"

# The OpenMW binary `just play` starts.
export OPENMW_BIN := env_var_or_default("OPENMW_BIN", "/Applications/OpenMW.app/Contents/MacOS/openmw")

# Builds core once, then each mod layer's records and plugin onto it (what
# `just build <mod>` does, less rebuilding core per mod and sealing no
# record), then each layer's errata, which the profile loads right after
# that layer's plugins, as its zip does.
# Build every layer for a playtest profile
playtest-build:
    #!/usr/bin/env bash
    set -euo pipefail
    # Its steps read records they seal no record for, so they run as steps
    # of a build under the build lock, which a reader takes as a build step
    # (tools/build/record.py#building).
    [ -n "${TES3ES_BUILD_STEP:-}" ] || exec python3 -m tools.build.lock "{{just_executable()}}" playtest-build
    just align
    just build
    for L in $({{layout}} layers); do
        [ -n "$({{layout}} mod "$L")" ] || continue
        python3 -m tools.checks.mod_source --layer "$L"
        python3 -m tools.mods.generate build --layer "$L"
        python3 -m tools.mods.pack --layer "$L"
    done
    # After the mod builds, whose overlays it reads (DEC-0534).
    python3 -m tools.build.errata build

# Writes the profile (tools/build/playtest.py) and starts OpenMW on it;
# the player's own openmw.cfg is read, never written. Arguments go to
# OpenMW; with none,
# it starts in Seyda Neen with character creation skipped (`--skip-menu`
# without `--new-game` bypasses it), and `just play --` opens the menu.
# Play every layer's fresh build together in OpenMW, in a separate profile
[positional-arguments]
play *args: playtest-build
    #!/usr/bin/env bash
    set -euo pipefail
    dir=$(python3 -m tools.build.playtest)
    echo "play: $dir/openmw.cfg"
    if [ $# -eq 0 ]; then
        set -- --skip-menu --start "Seyda Neen"
    elif [ "$1" = "--" ]; then
        shift
    fi
    "$OPENMW_BIN" --replace=config --config "$dir" "$@"

# Stages each scene of scenes.toml in the core layer's nexus part in
# OpenMW and writes the part's screenshots/<scene>.png (macOS; hands off
# the mouse while it runs). Names pick scenes; with none, it takes them all.
# It shoots the last build: run `just playtest-build` first when records or
# assets changed since.
# Take the Nexus screenshots
[positional-arguments]
nexus-shots *names:
    python3 "$({{layout}} path core nexus)/shoot.py" "$@"

# Records the named shots of reel.toml in the core layer's nexus part in
# OpenMW, with their sound, and writes tmp/nexus-reel/<shot>.mp4 for each
# (macOS; hands off the mouse while it runs). It records the last build:
# run `just playtest-build` first when records or assets changed since.
# Record Nexus video clips
[positional-arguments]
nexus-clip +names:
    python3 "$({{layout}} path core nexus)/reel.py" "$@"

# Joins every shot's clip, in reel.toml's order, into
# tmp/nexus-reel/reel.mp4; fails if a shot has no clip yet.
# Join the Nexus video
nexus-reel:
    python3 "$({{layout}} path core nexus)/reel.py" --join

# Place a mod layer's English source (and its readme) where its pin expects it
mod-fetch layer file readme="":
    python3 -m tools.mods.source fetch --layer {{layer}} "{{file}}" {{ if readme == "" { "" } else { quote(readme) } }}

# Pin a mod's new version: its hash, size and record fingerprints, after
# comparing its strings with the outgoing file still in place (TOOL-0657)
mod-pin layer file *args:
    python3 -m tools.mods.source pin --layer {{layer}} "{{file}}" {{args}}
