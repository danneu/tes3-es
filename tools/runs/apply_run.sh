#!/bin/sh
# Apply the verified chunks of one pass 6 run: dry-run all, then apply all.
# Usage: sh tools/runs/apply_run.sh 'tmp/batches/mw-mq-0[1-9].000.verified.json tmp/batches/mw-mq-1[0-4].000.verified.json'
set -e
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
for f in $1; do
  python3 -m tools.edit.batch apply "$f" src/*/ --dry-run > /dev/null 2>&1 || { echo "DRY-RUN FAILED: $f"; exit 1; }
done
echo "dry-run ok"
for f in $1; do
  python3 -m tools.edit.batch apply "$f" src/*/ | tail -1
done
