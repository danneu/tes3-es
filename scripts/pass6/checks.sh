#!/bin/sh
# Compatibility entry point; the Python runner owns logs, thresholds and exit status.
set -eu
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
exec python3 scripts/pass6/checks.py "$@"
