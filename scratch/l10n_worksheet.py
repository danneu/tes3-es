#!/usr/bin/env python3
"""Print a per-key worksheet for one l10n context: the English, and the
Spanish of the GameSetting the engine maps the key to (if any)."""

import os
import sys
from typing import Optional

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))

import l10n_check as L


def main() -> int:
    context: str = sys.argv[1]
    en, err = L.load_yaml(os.path.join(L.DEF_REFERENCE, context, "en.yaml"))
    if en is None:
        print(err)
        return 1
    gm, _ = L.load_yaml(os.path.join(L.DEF_GMST, context, "gmst.yaml"))
    gm = gm or {}
    settings = L.gamesettings(L.DEF_SRC)
    for key in L.key_order(os.path.join(L.DEF_REFERENCE, context, "en.yaml")):
        value = en[key]
        expected: Optional[str] = None
        if key in gm:
            expected = L.gmst_expected(gm[key], settings)
        tag = "GMST" if key in gm else "ours"
        print(f"--- {key} [{tag}]")
        print(f"en: {value!r}")
        if key in gm:
            print(f"es: {expected!r}   <- copy this ({gm[key]!r})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
