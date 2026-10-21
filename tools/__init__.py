"""The repository tools, one package per concern (plan/261020-0900, C3)."""
import gc
import os

# A check that `just check` runs is a short-lived process that builds one
# large heap of records and exits; the cyclic collector only walks that
# heap again and again. The runner sets this variable for its checks
# (tools/checks/runner.py#NO_GC); every other use keeps the collector.
if os.environ.get('TES3ES_NO_GC') == '1':
    gc.disable()
