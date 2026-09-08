#!/bin/sh
# Compatibility entry point; the Python runner owns logs, thresholds and exit status.
set -eu
cd "$(dirname "$0")/../.."
exec python3 scripts/pass6/checks.py "$@"
