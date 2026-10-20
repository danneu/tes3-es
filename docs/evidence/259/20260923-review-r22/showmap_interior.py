"""R22: a Spanish ShowMap that names only an interior (no map target, not a
dead literal for cell_refs) inside a 2-call ShowMap script. Run against the
current and the pre-13537ecd cell_parity."""
from __future__ import annotations
from pathlib import Path
import importlib
import sys
import unittest

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(root / 'scripts'))
if '--old' in sys.argv:
    sys.path.insert(0, str(here / 'old'))
    import cell_parity  # noqa: F401,E402
sys.path.insert(0, str(root / 'tests'))
import test_cell_parity as t  # noqa: E402
print('module:', t.cell_parity.__file__)


class R22(t.CellParityTest):
    def test_two_calls(self) -> None:
        en = t.english() + [t.script('Calls', 'ShowMap "Raven Rock"\nShowMap "Holamayan"')]
        es = t.spanish(t.FIXED, t.OVERRIDE + [t.script('Calls', 'ShowMap "Roca del Cuervo"\nShowMap "Monasterio"')])
        code, out = self.run_gate(en, es)
        print('two calls:', code, out)

    def test_one_call(self) -> None:
        en = t.english() + [t.script('Calls', 'ShowMap "Holamayan"')]
        es = t.spanish(t.FIXED, t.OVERRIDE + [t.script('Calls', 'ShowMap "Monasterio"')])
        code, out = self.run_gate(en, es)
        print('one call:', code, out)


sys.argv = [sys.argv[0]]
suite = unittest.TestSuite([R22('test_two_calls'), R22('test_one_call')])
unittest.TextTestRunner().run(suite)
