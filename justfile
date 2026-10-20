# Morrowind English->Spanish translation, kept unpacked as JSON for editing.
#
#   nix develop    enter the shell with tes3conv and dream_archivetool
#   just unpack    original/*.esp -> src/<plugin>/   (run once, or on upstream update)
#   just build     src/<plugin>/  -> out/*.esp (openmw.cfg reads out/ and data/
#                  directly; $OPENMW_DATA optionally copies out/ elsewhere)
#   just check     compare out/*.esp against original/*.esp with tes3cmd diff
#   just release   out/ + data/ + openmw.cfg -> release/tes3-es/ and .zip
#   ini/Morrowind.json holds the Morrowind.ini text (questions, level-up
#                  messages); build packs it into data/Morrowind.ini

set shell := ["bash", "-euo", "pipefail", "-c"]

tes3conv := "tes3conv"
archive_tool := "dream_archivetool"
tes3cmd  := justfile_directory() / "../tes3cmd/tes3cmd"
split    := "python3 " + justfile_directory() / "scripts/split.py"
tmp      := justfile_directory() / "tmp"

# OpenMW data directory to install built plugins into. Leave unset to only
# write out/. Example: OPENMW_DATA="$HOME/Games/Morrowind/Data Files"
export OPENMW_DATA := env_var_or_default("OPENMW_DATA", "")

default:
    @just --list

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

# Pack tracked game assets into a TES3 BSA. Staging prevents untracked files in
# data/ (such as .DS_Store) and OpenMW-only l10n files from entering the archive.
bsa:
    command -v "{{archive_tool}}" >/dev/null || { echo 'missing {{archive_tool}}; enter `nix develop`' >&2; exit 1; }
    rm -rf "{{tmp}}/bsa-data"
    mkdir -p "{{tmp}}/bsa-data" out
    (cd data && git ls-files -z Bookart Sound Textures) \
        | rsync -a --from0 --files-from=- data/ "{{tmp}}/bsa-data/"
    rm -f out/tes3-es.bsa
    "{{archive_tool}}" create out/tes3-es.bsa "{{tmp}}/bsa-data" --format tes3
    chmod 0644 out/tes3-es.bsa
    "{{archive_tool}}" verify out/tes3-es.bsa --read-payloads

# Packs ini/Morrowind.json into data/Morrowind.ini first (see scripts/ini_text.py),
# joins src/<plugin>/ into out/<plugin>.esp, and builds out/tes3-es.bsa.
build: bsa
    mkdir -p "{{tmp}}" out
    python3 scripts/ini_text.py pack ini/Morrowind.json data/Morrowind.ini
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
        cp out/*.esp out/*.bsa "$OPENMW_DATA/"; \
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

# Directory holding the English Morrowind.esm / Tribunal.esm / Bloodmoon.esm.
# No default: each machine sets it, for example in .envrc (see .envrc.example).
export MW_DATA := env_var_or_default("MW_DATA", "")

# Stop with a clear message when MW_DATA is not set
_need-mw-data:
    @if [ -z "$MW_DATA" ]; then \
        echo 'MW_DATA is not set. Point it at the "Data Files" directory that holds the English' >&2; \
        echo 'Morrowind.esm, Tribunal.esm and Bloodmoon.esm, for example in .envrc:' >&2; \
        echo '  export MW_DATA="$HOME/Games/Morrowind/Data Files"' >&2; \
        exit 1; \
    fi

# Regenerate README voice-porting progress from the English and Spanish audio.
voice-progress: _need-mw-data
    python3 scripts/voice_progress.py "$MW_DATA/Sound/Vo" data/Sound/Vo README.md --provenance voice/provenance.json

# List generated clips whose record text no longer matches what was voiced
# (letters-only compare, so synthesis respellings and *emphasis* do not count).
voice-stale *args:
    python3 scripts/voice_stale.py voice/provenance.json src/*/ {{args}}

# Local UI for generating and promoting Spanish voice files (ElevenLabs).
voice-ui:
    python3 scripts/voice_ui/server.py

# Build tmp/aligned.tsv: English vs Spanish text, one row per field
align: _need-mw-data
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
    just _typecheck

_typecheck:
    python3 scripts/typecheck.py "{{tmp}}/aligned.tsv"

# Look up settled terminology by ID or English/Spanish form (supports --layer and --json)
[positional-arguments]
term *args:
    @python3 scripts/term.py "$@"

# Refresh the disposable term-to-decision index; DECISIONS.md remains append-only
term-index:
    @python3 scripts/term.py --index > terms/decisions.md

# Report Spanish text that diverges from its field's term scope; a stale term exception fails it
[positional-arguments]
lint *args: align linkmap topics coverage dupes
    just _lint "$@"

[positional-arguments]
_lint *args:
    python3 scripts/glossary.py check terms "{{tmp}}/aligned.tsv" "$@"

# Exceptions: link-keep.tsv (id, topic, note). Report dialogue lines where "¿"
# or "¡" hides a topic link (the engine's separators do not include them).
# Summary on stderr; must report 0 lines, 0 stale
links: align
    just _links

_links:
    python3 scripts/link_marks.py src/*/ --aligned "{{tmp}}/aligned.tsv" \
        --out "{{tmp}}/link-marks.tsv"

# Every dialogue cell filter and script cell literal must name a live cell
# (TOOLING 223); exceptions in cell-refs-keep.tsv
cell-refs: align
    python3 scripts/cell_refs.py --en "{{tmp}}/en/Morrowind.json" "{{tmp}}/en/Tribunal.json" "{{tmp}}/en/Bloodmoon.json" \
        --src "src/Espanol - Morrowind" "src/Espanol - Tribunal" "src/Espanol - Bloodmoon"

# Every Spanish cell filter and GetPCCell/ShowMap literal must cover the
# cells its English covers (TOOLING 241); exceptions in cell-parity-keep.tsv
cell-parity: align
    python3 scripts/cell_parity.py --en "{{tmp}}/en/Morrowind.json" "{{tmp}}/en/Tribunal.json" "{{tmp}}/en/Bloodmoon.json" \
        --src "src/Espanol - Morrowind" "src/Espanol - Tribunal" "src/Espanol - Bloodmoon"

# Rewrite the name fields `lint` reports to the glossary form (pass --dry-run first)
[positional-arguments]
lint-fix *args: align
    python3 scripts/glossary.py fix terms "{{tmp}}/aligned.tsv" src/*/ "$@"

# Report dialogue lines that accidentally hyperlink a Spanish topic id
# (every topic id; speaker and cell filters), skipping what
# linkmap/links.tsv declares (TOOLING 322)
topic-collisions: align
    python3 scripts/topic_collisions.py "{{tmp}}/aligned.tsv" src/*/ \
        --en "{{tmp}}/en/Morrowind.json" "{{tmp}}/en/Tribunal.json" \
             "{{tmp}}/en/Bloodmoon.json" \
        --out "{{tmp}}/topic-collisions.tsv"

# Diagnostic (TOOLING 323, 344): report dialogue lines whose links differ from
# the English, raw (nothing excused; the accepted differences are rows of
# linkmap/links.tsv). Not in the check set; linkmap is the link gate.
topic-graph: align
    just _topic-graph

_topic-graph:
    python3 scripts/topic_graph.py "{{tmp}}/aligned.tsv" src/*/ \
        --en "{{tmp}}/en/Morrowind.json" "{{tmp}}/en/Tribunal.json" \
             "{{tmp}}/en/Bloodmoon.json" \
        --out "{{tmp}}/topic-graph.tsv"

# The declared hyperlink manifest (linkmap/links.tsv, TOOLING 301): every link
# of every spoken line declared, every English-learnable topic still learnable.
# Must report 0 problems and 0 lost/unpaired/dead-addtopic
linkmap: align
    just _linkmap

_linkmap:
    python3 linkmap/linkmap.py check
    python3 linkmap/linkmap.py learnable

# The committed English<->Spanish topic pairing (topics.tsv); must report 0 problems
topics: align
    just _topics

_topics:
    python3 scripts/topics.py check

# Exceptions: coverage-keep.tsv. English or Spanish fields with no partner in
# the aligned table; must report 0 en-only, 0 es-only, 0 stale (TOOLING 177, DECISIONS 178)
coverage: align
    just _coverage

_coverage:
    python3 scripts/coverage.py check

# Every non-text value in src/ equals the GOG masters outside DECISIONS
# 348(3)'s exceptions (records, cells, dialogue); other exceptions live in
# esm-drift-keep.tsv. Must report 0 drift, 0 stale. Needs tmp/en.
esm-reverts: align
    just _esm-reverts

[positional-arguments]
_esm-reverts *args:
    python3 scripts/check_esm_reverts.py "$@"

# Every DELETED interior deletes each vanilla reference of its cell, matched
# by RefNum (DECISIONS 203); must report 0 missing, 0 orphan. Needs tmp/en.
cell-stubs: align
    just _cell-stubs

[positional-arguments]
_cell-stubs *args:
    python3 scripts/check_cell_stubs.py "$@"

# Exceptions: dupes-keep.tsv. A Spanish line the English still says beside it,
# and a renamed topic whose English original is still live; replays the load
# order as OpenMW does. Must report 0 line, 0 topic, 0 stale (TOOLING 179)
dupes: align
    just _dupes

_dupes:
    python3 scripts/dupes.py check

clean:
    rm -rf "{{tmp}}" out

# Spellcheck Spanish text with hunspell es_ES (run inside `nix develop`)
spell:
    mkdir -p "{{tmp}}"
    python3 scripts/spell.py "{{tmp}}/spell.tsv" spell-allow.txt src/*/ ini --skip spell-nofix.txt

# Exceptions: variety-keep.txt, which is also read as the report's own keep
# file: a listed record with no peninsular usage left is reported as stale.
# Not a gate -- the file is the tree's never-edited registry (TOOLING 181).
# Report peninsular Spanish (vosotros, coger, vale...) -> tmp/variety.tsv
variety *args:
    mkdir -p "{{tmp}}"
    python3 scripts/variety.py "{{tmp}}/variety.tsv" src/*/ ini {{args}}

# Check data/l10n/*/es.yaml (the OpenMW engine UI) against the pinned English:
# key parity and order, ICU placeholders, and whether a value that a
# GameSetting already covers still agrees with it. Must report 0 errors.
l10n *args:
    python3 scripts/l10n_check.py {{args}}

# Select prose by batch unit -> a variety-style report batch-extract can read.
# `just prose-report --write-plan tmp/prose-plan.tsv` writes the whole pass-6
# partition; `just prose-report --plan tmp/prose-plan.tsv --out-dir tmp/prose`
# writes one report per unit; a bare selector writes one report to tmp/prose.tsv:
# `just prose-report --plugin Morrowind --quest A1_1_FindSpymaster`
prose-report *args:
    mkdir -p "{{tmp}}/prose"
    python3 scripts/prose_report.py "{{tmp}}/prose.tsv" src/*/ {{args}}

# Check proposed text before it is applied to src/ (requires nix develop).
[positional-arguments]
spell-batch +args:
    python3 scripts/pass6/spell_batch.py "$@"

# Retain sequential check logs and validate required thresholds against a source basis.
[positional-arguments]
run-checks *args:
    python3 scripts/pass6/checks.py "$@"

# One pass 6 run around the translate-batches workflow (TOOLING 345):
# `just run prepare mw-mq 29 42 --brief scratch/b.md --what "dialogue lines"`,
# then `just run finish tmp/runs/mw-mq-29-42.args.json [--apply --decided]`.
[positional-arguments]
run *args:
    python3 scripts/pass6/run_loop.py "$@"

# Install the repository's git hooks (.githooks/pre-commit runs the check set)
hooks:
    git config core.hooksPath .githooks

# Rewrite ratchet.tsv from a check receipt (default: the last run), keeping the notes
[positional-arguments]
ratchet *args:
    @python3 scripts/pass6/checks.py --ratchet "$@"

# Pull the records a variety report flags into a JSON batch for translation;
# each DialogueInfo item carries ctx's context and its journals sit in
# <out>.journals.json (TOOLING 327)
batch-extract report out *args:
    mkdir -p "$(dirname "{{out}}")"
    python3 scripts/batch.py extract "{{report}}" "{{out}}" src/*/ ini {{args}}

# Write a translated batch back into src/ and its rows into linkmap/links.tsv
# (TOOLING 325; pass --dry-run first)
batch-apply batch *args:
    python3 scripts/batch.py apply "{{batch}}" src/*/ ini {{args}}

# Apply whole-word replacements from a TSV (from<TAB>to) to the Spanish text
replace fixes *args:
    python3 scripts/replace.py "{{fixes}}" src/*/ --exclude spell-nofix.txt {{args}}

# release/tes3-es/ holds the built plugins, the tracked data/ assets and an
# openmw.cfg with data=, content= and the Morrowind.ini text as fallback= lines;
# a player adds one line, config="/path/to/tes3-es", to their own openmw.cfg.
# Assemble a self-contained OpenMW config directory for players and zip it
release: build
    rm -rf release/tes3-es release/tes3-es.zip
    mkdir -p release/tes3-es
    cp out/*.esp release/tes3-es/
    (cd data && git ls-files -z Bookart Sound Textures l10n) \
        | rsync -a --from0 --files-from=- data/ release/tes3-es/
    { \
        echo '# tes3-es: Morrowind en español para OpenMW.'; \
        echo '# Agrega esta línea al final de tu openmw.cfg y reinicia OpenMW:'; \
        echo '#   config="/ruta/a/tes3-es"'; \
        echo 'data="."'; \
        echo 'content=Espanol - Morrowind.esp'; \
        echo 'content=Espanol - Tribunal.esp'; \
        echo 'content=Espanol - Bloodmoon.esp'; \
        python3 scripts/fallback.py data/Morrowind.ini; \
    } > release/tes3-es/openmw.cfg
    (cd release && rm -f tes3-es.zip && zip -qr tes3-es.zip tes3-es)
    ls -la release/tes3-es.zip
