#!/bin/sh
# Apply the verified chunks of one pass 6 run: dry-run all, then apply all,
# over the layer's own plugins and ini text (default: the root layer).
# Usage: sh tools/runs/apply_run.sh 'tmp/batches/mw-mq-0[1-9].000.verified.json tmp/batches/mw-mq-1[0-4].000.verified.json' [layer]
set -e
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
layer=${2:-}
for f in $1; do
  python3 -m tools.edit.batch apply "$f" --layer "$layer" --dry-run > /dev/null 2>&1 || { echo "DRY-RUN FAILED: $f"; exit 1; }
done
echo "dry-run ok"
for f in $1; do
  python3 -m tools.edit.batch apply "$f" --layer "$layer" | tail -1
done
