#!/bin/sh
# The pre-commit check set (AGENTS.md), sequential so align is never run twice at once.
cd /Users/dan/Code/tes3-es || exit 1
echo "== lint rows (name+text):"; just lint 2>/dev/null | rg -c '\t' || echo 0
echo "== typecheck"; just typecheck 2>&1 | rg 'typecheck:'
echo "== build"; just build 2>&1 | rg -i 'error|built|esp' | tail -2
echo "== spell"; nix develop -c just spell 2>&1 | rg 'spell:'
echo "== variety"; just variety 2>&1 | rg 'variety:'
