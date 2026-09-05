#!/bin/sh
# Opt-in writer stage on Codex (OpenAI) instead of a Claude agent, to save
# Claude tokens. Produces the same tmp/batches/<chunk>.out.json the workflow
# writer produces; then run the workflow verify-codex-batches so only the
# Opus verify stage runs on Claude.
# Usage: sh scripts/pass6/codex_write.sh <brief> "<what>" tmp/batches/a.000.json [more chunks...]
# Env: CODEX_JOBS (parallel writers, default 4), CODEX_MODEL (default: ~/.codex/config.toml)
# Sandbox: the Codex working root is tmp/batches, so only that directory is
# writable; src/ is read-only to the writer by construction. A src/ status
# check runs anyway and fails loudly if anything under src/ changed.
set -e
ROOT=/Users/dan/Code/tes3-es
cd "$ROOT"
brief=$1; what=$2; shift 2
[ $# -gt 0 ] || { echo "no chunks given" >&2; exit 2; }
[ -f tmp/aligned.tsv ] || just align > /dev/null
jobs=${CODEX_JOBS:-4}
model_flag=""
[ -n "$CODEX_MODEL" ] && model_flag="-m $CODEX_MODEL"
cat > tmp/batches/codex-write-schema.json <<'JSON'
{"type":"object","properties":{"out":{"type":"string"},"count":{"type":"integer"},"notes":{"type":"array","items":{"type":"string"}}},"required":["out","count","notes"],"additionalProperties":false}
JSON
before=$(git status --porcelain -- src/)

write_one() {
  chunk=$1
  out=${chunk%.json}.out.json
  report=${chunk%.json}.codex.json
  log=${chunk%.json}.codex.log
  rm -f "$out" "$report"
  prompt="You are rewriting Morrowind Spanish $what. Project root: $ROOT. Your shell starts in $ROOT/tmp/batches, the only writable directory; run every project command as: cd $ROOT && <command>.

1. Read $ROOT/GUIDELINES.md (the standing rules of the translation: no calques, variety, names, text) and then $ROOT/$brief in full (the specification for this pass). Follow both; the brief says what to change, the guidelines say what every line must respect. The \"No calques\" rule is top level: a fix may restructure the clause, the sentence or the whole question it sits in. The brief defines the scope of this pass: when it flags usages, change those; when it says every sentence of the item is yours, an item returned unchanged is an item not done.
2. Read $ROOT/$chunk: a JSON list of items with type, id, field, en, es, flags, protect, twins, meta. \"protect\" is the computed list of Dialogue topic ids and Cell names that occur in es and must survive verbatim; \"twins\" holds other entries whose English is identical, with their current Spanish.
3. For every item, produce es_new: the full field text rewritten to the brief. Change what the brief puts in scope (every flagged usage in a flag-driven pass; every sentence in a prose pass), and nothing the brief puts out of scope. Read the English (en) when present. When en is empty, when a pronoun's referent is unclear, or when a word could mean two things, run: cd $ROOT && just ctx DialogueInfo <id>   It prints the speaker, topic, filters, the journal of any quest the filters name, the neighbouring lines and candidate English lines. Work from the Spanish alone only when that still leaves the meaning open. Keep placeholders (%PCName etc.), every phrase in protect, markup and deliberate flavor exactly as they are, and stay consistent with twins unless you say why in the note. Add a short note only when the choice was non-obvious or something deliberately stays (then start the note with \"keeps\").
4. Write $ROOT/$out as a JSON list of {\"type\",\"id\",\"field\",\"es_new\",\"note\"} with one entry per input item, same order, valid UTF-8 JSON with non-ASCII characters unescaped (write it with python3, json.dump(..., ensure_ascii=False, indent=2), rather than a heredoc).
5. Run: cd $ROOT && python3 scripts/batch.py apply $out src/*/ --dry-run   It only checks and prints diffs; it does not write. If it reports failures, fix your output and rerun, up to 3 times. Never run apply without --dry-run. Never edit anything under $ROOT/src.

Final answer: JSON with out (the file path relative to $ROOT), count (items written), notes (each non-empty note as \"id: note\")."
  if codex exec --skip-git-repo-check -C "$ROOT/tmp/batches" -s workspace-write --ephemeral --color never --json $model_flag \
      --output-schema "$ROOT/tmp/batches/codex-write-schema.json" -o "$ROOT/$report" "$prompt" < /dev/null > "$log" 2>&1 \
     && [ -s "$out" ]; then
    n=$(python3 -c "import json,sys;print(len(json.load(open(sys.argv[1]))))" "$out")
    echo "ok   $chunk ($n items)"
  else
    echo "FAIL $chunk (see $log)"
    return 1
  fi
}

status=0
pids=""
for c in "$@"; do
  write_one "$c" &
  pids="$pids $!"
  while [ "$(jobs -p | wc -l)" -ge "$jobs" ]; do sleep 5; done
done
for p in $pids; do wait "$p" || status=1; done

after=$(git status --porcelain -- src/)
if [ "$before" != "$after" ]; then
  echo "ERROR: src/ changed during the Codex run; inspect with: git status -- src/" >&2
  status=1
fi
exit $status
