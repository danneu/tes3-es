#!/bin/sh
# Re-extract the i-th..j-th book units of the plan (1-based, in plan order),
# so twins are fresh. Book units are named book-<record id>, not numbered.
# Usage: sh tools/runs/make_book_units.sh 1 24 [layer]
set -e
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
from=$1; to=$2; layer=${3:-}
plan=$(python3 -m tools.layout path "$layer" prose-plan)
head -1 "$plan" > tmp/prose-plan-run.tsv
grep "^book-" "$plan" | sed -n "${from},${to}p" >> tmp/prose-plan-run.tsv
just prose-report --layer "$layer" --plan tmp/prose-plan-run.tsv --out-dir tmp/prose > tmp/prose-report-run.log 2>&1
units=$(tail -n +2 tmp/prose-plan-run.tsv | cut -f1)
for u in $units; do
  if [ -f "tmp/prose/$u.tsv" ]; then
    rm -f "tmp/batches/$u".*.json "tmp/batches/$u.json"
    python3 -m tools.edit.batch extract "tmp/prose/$u.tsv" "tmp/batches/$u.json" --layer "$layer" --chunk 40 > "tmp/batches/$u.log" 2>&1
  fi
done
# A keep-listed book (variety-keep, spell-nofix) extracts nothing; its failed
# ls must not end the substitution with a non-zero status under set -e.
files=$(for u in $units; do ls tmp/batches/"$u".[0-9][0-9][0-9].json 2>/dev/null || true; done)
# shellcheck disable=SC2086  # one path per word, split on purpose
python3 -m tools.runs.dedupe_units $files
if [ -n "$files" ]; then
  echo "$files" | sed 's/^/"/;s/$/",/' | tr -d '\n'
  echo
else
  echo "no chunks: every unit in rows $from..$to is keep-listed"
fi
