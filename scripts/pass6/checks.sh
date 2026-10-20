#!/bin/sh
# Compatibility alias for the check runner, which moved to tools/
# (plan/261020-0900/D5); removed one release after the layout migration
# (plan/261020-0900/FU1).
set -eu
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
exec python3 -m tools.checks.runner "$@"
