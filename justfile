# Morrowind English->Spanish translation, kept unpacked as JSON for editing.
#
#   just setup     build tes3conv into tools/ (needs cargo)
#   just unpack    original/*.esp -> src/<plugin>/   (run once, or on upstream update)
#   just build     src/<plugin>/  -> out/*.esp (openmw.cfg reads out/ and data/
#                  directly; $OPENMW_DATA optionally copies out/ elsewhere)
#   just check     compare out/*.esp against original/*.esp with tes3cmd diff

set shell := ["bash", "-euo", "pipefail", "-c"]

tes3conv := justfile_directory() / "tools/bin/tes3conv"
tes3cmd  := justfile_directory() / "../tes3cmd/tes3cmd"
split    := "python3 " + justfile_directory() / "scripts/split.py"
tmp      := justfile_directory() / "tmp"

# OpenMW data directory to install built plugins into. Leave unset to only
# write out/. Example: OPENMW_DATA="$HOME/Games/Morrowind/Data Files"
export OPENMW_DATA := env_var_or_default("OPENMW_DATA", "")

default:
    @just --list

# Build tes3conv from source into tools/
setup:
    cargo install --git https://github.com/Greatness7/tes3conv --root tools

# Fetch or refresh third-party source references (OpenMW stable)
fetch-references:
    bash scripts/fetch_references.sh

# Unpack original/*.esp into src/<plugin>/ (destroys any edits in src/!)
unpack:
    mkdir -p "{{tmp}}" src
    for esp in original/*.esp; do \
        name=$(basename "$esp" .esp); \
        echo "unpack: $name"; \
        "{{tes3conv}}" "$esp" "{{tmp}}/$name.json"; \
        {{split}} split "{{tmp}}/$name.json" "src/$name"; \
    done

# Join src/<plugin>/ back into out/<plugin>.esp and install to $OPENMW_DATA
build:
    mkdir -p "{{tmp}}" out
    # tes3conv keeps a numbered backup (name.000.esp) when it overwrites an
    # existing output; clear out/ so those do not pile up and get picked up
    # by the out/*.esp globs below and in `check`.
    rm -f out/*.esp
    for dir in src/*/; do \
        name=$(basename "$dir"); \
        echo "build: $name"; \
        {{split}} join "$dir" "{{tmp}}/$name.json"; \
        "{{tes3conv}}" "{{tmp}}/$name.json" "out/$name.esp"; \
    done
    if [ -n "$OPENMW_DATA" ]; then \
        echo "install: $OPENMW_DATA"; \
        cp out/*.esp "$OPENMW_DATA/"; \
    fi

# Report record-level differences between original/ and out/ using tes3cmd.
# The original is first normalized through tes3conv (which drops empty
# subrecords and trailing NULs) so that an unedited tree reports no diffs.
# Runs in tmp/ because tes3cmd diff writes *-diff.txt reports next to inputs.
check:
    mkdir -p "{{tmp}}/check"
    for esp in out/*.esp; do \
        name=$(basename "$esp"); \
        echo "== $name"; \
        "{{tes3conv}}" --overwrite "original/$name" "{{tmp}}/check/a.json"; \
        "{{tes3conv}}" --overwrite "{{tmp}}/check/a.json" "{{tmp}}/check/a.esp"; \
        cp "$esp" "{{tmp}}/check/b.esp"; \
        (cd "{{tmp}}/check" && "{{tes3cmd}}" diff --not-equal --1-not-2 --2-not-1 a.esp b.esp 2>&1 | grep -av 'Can.t find "Data Files"') || true; \
    done

# Grep the unpacked text for a phrase seen in game
find phrase:
    grep -rn --include='*.json' -i -- "{{phrase}}" src

# Directory holding the English Morrowind.esm / Tribunal.esm / Bloodmoon.esm
export MW_DATA := env_var_or_default("MW_DATA", "/Users/dan/Documents/ThElderScr3IIMoMorrowindGOTYGOG/Data Files")

# Build tmp/aligned.tsv: English vs Spanish text, one row per field
align:
    mkdir -p "{{tmp}}/en"
    for esm in Morrowind Tribunal Bloodmoon; do \
        "{{tes3conv}}" --overwrite "$MW_DATA/$esm.esm" "{{tmp}}/en/$esm.json"; \
    done
    python3 scripts/align.py "{{tmp}}/aligned.tsv" \
        --terms terms

# Show the English and Spanish text of one record: `just en [<type>] <id>`.
# Builds tmp/aligned.tsv first if it is not there yet.
en a b="":
    @[ -f "{{tmp}}/aligned.tsv" ] || just align
    @if [ -n "{{b}}" ]; then \
        python3 scripts/en.py "{{tmp}}/aligned.tsv" "{{a}}" "{{b}}"; \
    else \
        python3 scripts/en.py "{{tmp}}/aligned.tsv" "{{a}}"; \
    fi

# Everything needed to judge one record: `just ctx [<type>] <id> [--full]`.
# English, Spanish, speaker, topic, filters, journal, neighbours, twins and
# the phrases a rewrite must keep. Builds tmp/aligned.tsv if it is missing.
[positional-arguments]
ctx *args:
    @[ -f "{{tmp}}/aligned.tsv" ] || just align
    @python3 scripts/ctx.py "{{tmp}}/aligned.tsv" "$@"

# List English names with more than one Spanish rendering (glossary candidates)
glossary-candidates: align
    python3 scripts/glossary.py candidates "{{tmp}}/aligned.tsv"

# Report names whose Spanish names a different item kind than the English
typecheck: align
    python3 scripts/typecheck.py "{{tmp}}/aligned.tsv"

# Look up settled terminology by ID or English/Spanish form (supports --layer and --json)
[positional-arguments]
term *args:
    @python3 scripts/term.py "$@"

# Refresh the disposable term-to-decision index; DECISIONS.md remains append-only
term-index:
    @python3 scripts/term.py --index > terms/decisions.md

# Report Spanish text that diverges from its field's term scope
[positional-arguments]
lint *args: align
    python3 scripts/glossary.py check terms "{{tmp}}/aligned.tsv" "$@"

# Rewrite the name fields `lint` reports to the glossary form (pass --dry-run first)
[positional-arguments]
lint-fix *args: align
    python3 scripts/glossary.py fix terms "{{tmp}}/aligned.tsv" src/*/ "$@"

# Advisory missing topic links; reads existing alignment, never refreshes it
[positional-arguments]
missing-topic-links *args:
    python3 scripts/missing_topic_links.py "$@"

# Report dialogue lines that accidentally hyperlink a Spanish topic id
# (run inside `nix develop`; needs hunspell es_ES)
topic-collisions: align
    python3 scripts/topic_collisions.py "{{tmp}}/aligned.tsv" src/*/ \
        --en "{{tmp}}/en/Morrowind.json" "{{tmp}}/en/Tribunal.json" \
             "{{tmp}}/en/Bloodmoon.json" \
        --out "{{tmp}}/topic-collisions.tsv"

clean:
    rm -rf "{{tmp}}" out

# Spellcheck Spanish text with hunspell es_ES (run inside `nix develop`)
spell:
    mkdir -p "{{tmp}}"
    python3 scripts/spell.py "{{tmp}}/spell.tsv" spell-allow.txt src/*/ --skip spell-nofix.txt

# Report peninsular Spanish (vosotros, coger, vale...) -> tmp/variety.tsv
variety *args:
    mkdir -p "{{tmp}}"
    python3 scripts/variety.py "{{tmp}}/variety.tsv" src/*/ {{args}}

# Select prose by batch unit -> a variety-style report batch-extract can read.
# `just prose-report --write-plan tmp/prose-plan.tsv` writes the whole pass-6
# partition; `just prose-report --plan tmp/prose-plan.tsv --out-dir tmp/prose`
# writes one report per unit; a bare selector writes one report to tmp/prose.tsv:
# `just prose-report --plugin Morrowind --quest A1_1_FindSpymaster`
prose-report *args:
    mkdir -p "{{tmp}}/prose"
    python3 scripts/prose_report.py "{{tmp}}/prose.tsv" src/*/ {{args}}

# Prepare isolated pass 6 chunks and workflow arguments; stop before translation.
[positional-arguments]
prepare-run +args:
    python3 scripts/pass6/prepare_run.py "$@"

# Register and inspect shared review evidence without applying translations.
[positional-arguments]
run-state +args:
    python3 scripts/pass6/run_state.py "$@"

# Check proposed text before registration/preflight (requires nix develop).
[positional-arguments]
spell-batch +args:
    python3 scripts/pass6/spell_batch.py "$@"

# Retain sequential check logs and validate required thresholds against a source basis.
[positional-arguments]
run-checks *args:
    python3 scripts/pass6/checks.py "$@"

# Preflight approved prose, then explicitly apply/resume its source-bound plan.
[positional-arguments]
apply-reviewed *args:
    python3 scripts/pass6/apply_reviewed.py "$@"

# Join current review, application and validation evidence into a read-only draft.
[positional-arguments]
complete-run *args:
    python3 scripts/pass6/complete_run.py "$@"

# Save validated completion history or inspect unique frozen-unit credit.
[positional-arguments]
completion-ledger *args:
    python3 scripts/pass6/completion_ledger.py "$@"

# Project historical and ledger credit; --write updates only the marked STATUS section.
[positional-arguments]
progress-report *args:
    python3 scripts/pass6/progress_report.py "$@"

# Snapshot saved verifier results, including missing chunks and disputes.
collect-run +args:
    python3 scripts/pass6/collect_run.py {{args}}

# Pull the records a variety report flags into a JSON batch for translation
batch-extract report out *args:
    mkdir -p "$(dirname "{{out}}")"
    python3 scripts/batch.py extract "{{report}}" "{{out}}" src/*/ {{args}}

# Write a translated batch back into src/ (pass --dry-run first)
batch-apply batch *args:
    python3 scripts/batch.py apply "{{batch}}" src/*/ {{args}}

# Apply whole-word replacements from a TSV (from<TAB>to) to the Spanish text
replace fixes *args:
    python3 scripts/replace.py "{{fixes}}" src/*/ --exclude spell-nofix.txt {{args}}
