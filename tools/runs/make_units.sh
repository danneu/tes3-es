#!/bin/sh
# Re-extract a range of plan units right before a run, so twins are fresh.
# Usage: sh tools/runs/make_units.sh mw-mq 29 42 [width, default 2; mw-quest uses 3] [layer]
set -e
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
prefix=$1; from=$2; to=$3; width=${4:-2}; layer=${5:-}
plan=$(python3 -m tools.layout path "$layer" prose-plan)
head -1 "$plan" > tmp/prose-plan-run.tsv
i=$from
while [ "$i" -le "$to" ]; do
  u=$(printf "%s-%0${width}d" "$prefix" "$i")
  grep "^$u	" "$plan" >> tmp/prose-plan-run.tsv || true
  i=$((i+1))
done
just prose-report --layer "$layer" --plan tmp/prose-plan-run.tsv --out-dir tmp/prose > tmp/prose-report-run.log 2>&1
i=$from
while [ "$i" -le "$to" ]; do
  u=$(printf "%s-%0${width}d" "$prefix" "$i")
  if [ -f "tmp/prose/$u.tsv" ]; then
    rm -f "tmp/batches/$u".*.json "tmp/batches/$u.json"
    python3 -m tools.edit.batch extract "tmp/prose/$u.tsv" "tmp/batches/$u.json" --layer "$layer" --chunk 40 > "tmp/batches/$u.log" 2>&1
  fi
  i=$((i+1))
done
python3 -m tools.runs.dedupe_units $(find tmp/batches -name "$prefix-*.[0-9][0-9][0-9].json" | sort | awk -v f="$from" -v t="$to" -v p="$prefix" '{ n=$0; sub(".*" p "-", "", n); sub("\\..*", "", n); if (n+0>=f+0 && n+0<=t+0) print }')
find tmp/batches -name "$prefix-*.[0-9][0-9][0-9].json" | sort | awk -v f="$from" -v t="$to" -v p="$prefix" '{ n=$0; sub(".*" p "-", "", n); sub("\\..*", "", n); if (n+0>=f+0 && n+0<=t+0) print }' | sed 's/^/"/;s/$/",/' | tr -d '\n'
echo
