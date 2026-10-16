#!/bin/sh
# Build the step 0 smoke test into scratch/20261016-smoke/data/:
#   Espanol - Smoke.esp       one female-only Ra'Virr greeting with @...# links
#   Espanol - Morrowind.top   the phrase-form rows, Windows-1252, TAB-separated
# Touches nothing outside this directory.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
rm -f "$here/data/"*.esp
tes3conv "$here/smoke.json" "$here/data/Espanol - Smoke.esp"
python3 - "$here/data/Espanol - Morrowind.top" <<'EOF'
import sys
rows: list[tuple[str, str]] = [
    ("forastera", "forastero"),                    # ASCII key: file name test
    ("pequeña sugerencia", "pequeño consejo"),     # accented key and value: encoder test
]
data = "".join(f"{k}\t{v}\r\n" for k, v in rows).encode("cp1252")
open(sys.argv[1], "wb").write(data)
EOF
ls -la "$here/data"
