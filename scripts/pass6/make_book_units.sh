#!/bin/sh
# Re-extract the i-th..j-th book units of the plan (1-based, in plan order),
# so twins are fresh. Book units are named book-<record id>, not numbered.
# Usage: sh scripts/pass6/make_book_units.sh 1 24
set -e
cd /Users/dan/Code/tes3-es
from=$1; to=$2
head -1 scratch/20260904-prose-plan.tsv > tmp/prose-plan-run.tsv
grep "^book-" scratch/20260904-prose-plan.tsv | sed -n "${from},${to}p" >> tmp/prose-plan-run.tsv
just prose-report --plan tmp/prose-plan-run.tsv --out-dir tmp/prose > tmp/prose-report-run.log 2>&1
units=$(tail -n +2 tmp/prose-plan-run.tsv | cut -f1)
for u in $units; do
  if [ -f "tmp/prose/$u.tsv" ]; then
    rm -f "tmp/batches/$u".*.json "tmp/batches/$u.json"
    python3 scripts/batch.py extract "tmp/prose/$u.tsv" "tmp/batches/$u.json" src/*/ --chunk 40 > "tmp/batches/$u.log" 2>&1
  fi
done
files=$(for u in $units; do ls tmp/batches/"$u".[0-9][0-9][0-9].json 2>/dev/null; done)
python3 scripts/pass6/dedupe_units.py $files
echo "$files" | sed 's/^/"/;s/$/",/' | tr -d '\n'
echo
