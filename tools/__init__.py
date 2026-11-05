"""The repository tools, one package per concern (plan/261020-0900, C3)."""
import gc
import os

# A check that `just check` runs is a short-lived process that builds one
# large heap of records and exits; the cyclic collector only walks that
# heap again and again. The runner sets this variable for its checks
# (tools/checks/runner.py#NO_GC); every other use keeps the collector,
# since the voice UI and the unit tests are long-lived processes.
if os.environ.get('TES3ES_NO_GC') == '1':
    gc.disable()

# The runner records what each check process reads, so it can reuse a
# check's result while all of it is unchanged (tools/checks/trace.py).
if os.environ.get('TES3ES_TRACE'):
    from tools.checks import trace as _trace
    _trace.install(os.environ['TES3ES_TRACE'])
# A mod layer's build chain records what it reads the same way, so the
# voice tools know whether its records are current (tools/build/record.py).
if os.environ.get('TES3ES_BUILD_TRACE'):
    from tools.checks import trace as _build_trace
    _build_trace.install_build(os.environ['TES3ES_BUILD_TRACE'])
