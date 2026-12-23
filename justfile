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

# The head of the set `play` and `playtest-build` take; empty for the game
# of every set that loads with the bundle (tools/build/playtest.py#order).
game := ''

# The OpenMW binary `just play` starts.
export OPENMW_BIN := env_var_or_default("OPENMW_BIN", "/Applications/OpenMW.app/Contents/MacOS/openmw")

# Keep shared settings and every recipe a build calls here (TOOL-0870).
import 'tools/commands.just'
