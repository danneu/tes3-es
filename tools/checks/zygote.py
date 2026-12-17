"""The loader process: parse the plugin tree once, fork one child per check.

Usage: python3 -m tools.checks.zygote --root DIR --layer ID --requests FD --replies FD

About fifteen checks each parsed the same 8,600 plugin files (1 to 1.5
CPU-s apiece) and several the English dumps. The check runner starts this
process once per run (`Loader`); it parses the layer's plugin files into
tools/tree/shared.py, then the English dumps once `align` has written them,
and forks one child per check, which shares the parsed values
copy-on-write and runs the check's module as `python3 -m` would
(`run_module`). The cyclic collector stays off in the loader and its
children (`TES3ES_NO_GC`), so the collector does not touch the shared
pages.

A check whose command is `just <recipe>` runs here only when the recipe is
plain (`plan`): no dependency, no shebang, and each line a `mkdir -p` or,
last, a `python3 -m tools.<module>` call, whose `$(python3 -m tools.layout
...)` arguments the child evaluates in-process. The child writes the lines
`just` would echo to its stderr first, so its logs are the ones `just`
writes. Anything else runs as a plain subprocess, as before: running a
recipe through bash in the child would exec and lose the shared pages.

The protocol is one JSON object per line: the runner sends `run` requests
on the requests descriptor; the loader answers `ready` once, then for each
request the child's `pid` and later its `exit` (an exit code, or minus the
signal). When the requests descriptor closes, the loader kills every child
it started and exits.
"""
from __future__ import annotations

import argparse
import contextlib
from dataclasses import dataclass
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import runpy
import select
import shlex
import signal
import subprocess
import sys
import threading
import traceback
from typing import Any, TypeAlias

from tools.checks import trace
from tools.repo import ROOT
from tools.tree import english, shared

JsonObject: TypeAlias = dict[str, Any]

# A `$(...)` a plain recipe line may hold: a layout query, run in-process.
LAYOUT = re.compile(r'\$\((python3 -m tools\.layout [^()$`]*)\)')
# What a plain line may hold besides words, quotes, layout queries and "$@".
SHELL = re.compile(r'[|;&<>`\\]|\$(?!\(python3 -m tools\.layout |@")')
# The recipe attributes a plain recipe may carry; any other (no-cd,
# working-directory, script, confirm, ...) changes how `just` runs it.
ATTRIBUTES = frozenset({'positional-arguments', 'private'})
# The justfile settings that do not change how a plain line runs; every
# other setting must be off, and the shell a POSIX one.
HARMLESS_SETTINGS = frozenset({
    'allow_duplicate_recipes', 'allow_duplicate_variables', 'default_list', 'fallback',
    'ignore_comments', 'no_exit_message', 'unstable', 'windows_powershell', 'windows_shell'})
SHELLS = frozenset({'bash', 'sh'})


@dataclass(frozen=True)
class Plan:
    """How a forked child runs one check: the lines `just` would echo and
    run (`lines`, the last one the Python call), or for a plain `python3
    -m` command, no echo and that call alone. `args` fill a recipe's
    "$@"."""
    lines: tuple[str, ...]
    args: tuple[str, ...]
    echo: bool


def words(line: str, args: tuple[str, ...], layout: Any) -> list[str]:
    """A plain line's words, its layout queries answered by `layout(argv)`."""
    def answer(found: re.Match[str]) -> str:
        value = layout(shlex.split(found.group(1))[3:])
        return re.sub(r'(["\\$`])', r'\\\1', value)
    text = LAYOUT.sub(answer, line)
    text = text.replace('"$@"', shlex.join(args))
    return shlex.split(text)


def plain(lines: list[str], args: tuple[str, ...]) -> bool:
    """Whether every line is one this module runs itself."""
    if not lines:
        return False
    for number, line in enumerate(lines, 1):
        if SHELL.search(line) or line.startswith('@'):
            return False
        try:
            found = words(line, args, lambda _argv: 'x')
        except ValueError:
            return False
        last = number == len(lines)
        if last != (found[:2] == ['python3', '-m'] and len(found) > 2
                    and found[2].startswith('tools.')):
            return False
        if not last and not (found[:2] == ['mkdir', '-p'] and len(found) > 2):
            return False
    return True


def plan(command: list[str], root: Path, recipes: JsonObject | None) -> Plan | None:
    """How to fork `command`, or None to run it as a subprocess."""
    if command[:2] == ['python3', '-m'] and len(command) > 2 and command[2].startswith('tools.'):
        return Plan((shlex.join(command),), (), False)
    if command[:1] != ['just'] or len(command) < 2 or recipes is None:
        return None
    recipe = recipes.get(command[1])
    if (recipe is None or recipe.get('dependencies') or recipe.get('shebang')
            or recipe.get('quiet') or recipe.get('priors')
            or not set(map(str, recipe.get('attributes', []))) <= ATTRIBUTES):
        return None
    # `@` (not echoed) and `-` (failure ignored) prefixes, which the dry
    # run drops.
    for line in recipe.get('body', []):
        if line and str(line[0]).startswith(('@', '-')):
            return None
    positional = 'positional-arguments' in recipe.get('attributes', [])
    dry = subprocess.run(['just', '--dry-run', *command[1:]], cwd=root, text=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if dry.returncode != 0:
        return None
    lines = dry.stderr.splitlines()
    args = tuple(command[2:]) if positional else ()
    if not plain(lines, args) or (not positional and '"$@"' in dry.stderr):
        return None
    return Plan(tuple(lines), args, True)


def settled(settings: JsonObject) -> bool:
    """Whether the justfile's settings leave a plain line as it reads."""
    shell = settings.get('shell')
    if shell is not None and not (
            isinstance(shell, dict) and Path(str(shell.get('command'))).name in SHELLS
            and shell.get('arguments', [])[-1:] == ['-c']):
        return False
    return not any(value for name, value in settings.items()
                   if name not in HARMLESS_SETTINGS and name != 'shell')


def recipes(root: Path) -> tuple[JsonObject | None, dict[str, str]]:
    """The justfile's recipes, and the variables it exports with their
    values, as `just` would set them; (None, {}) when just cannot say or
    its settings change how a line runs (`settled`)."""
    try:
        dump = json.loads(subprocess.run(['just', '--dump', '--dump-format', 'json'], cwd=root,
                                         capture_output=True, check=True).stdout)
        if not settled(dump.get('settings', {})) or dump.get('modules'):
            return None, {}
        exported: dict[str, str] = {}
        for name, assignment in dump.get('assignments', {}).items():
            if assignment.get('export'):
                exported[name] = subprocess.run(['just', '--evaluate', name], cwd=root, text=True,
                                                capture_output=True, check=True).stdout
        return dump['recipes'], exported
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError):
        return None, {}


def end(pid: int, number: int = signal.SIGKILL) -> None:
    """Signal a forked child's process group, and the child itself: just
    after the fork it has not yet called setsid, so it has no group."""
    for send in (os.killpg, os.kill):
        with contextlib.suppress(OSError):
            send(pid, number)


# The child's side.

def layout_answer(argv: list[str]) -> str:
    """What `$(python3 -m tools.layout ARGV)` prints, without the trailing
    newlines a command substitution drops."""
    from tools import layout
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = layout.main(argv)
    if code:
        raise SystemExit(code)
    return output.getvalue().rstrip('\n')


def exit_code(value: Any) -> int:
    """The status Python gives `sys.exit(value)`."""
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    print(value, file=sys.stderr)
    return 1


def run_module(module: str, argv: list[str]) -> int:
    """Run a module as `python3 -m module argv...` would, in this process.
    The module's source counts as read: `runpy` puts the old `__main__`
    back when it ends, so `sys.modules` no longer shows it."""
    sys.argv = [module, *argv]
    try:
        spec = importlib.util.find_spec(module)
        if trace.RECORDER is not None:
            origin = spec.origin if spec is not None else None
            if origin is None or not os.path.isfile(origin):
                trace.RECORDER.problems.append(f'no source for {module}')
            else:
                trace.RECORDER.mark('reads', origin)
        runpy.run_module(module, run_name='__main__', alter_sys=True)
        return 0
    except SystemExit as stop:
        return exit_code(stop.code)
    except BaseException:
        traceback.print_exc()
        return 1


def perform(steps: Plan) -> int:
    """Echo and run a plan's lines; the status of its Python call."""
    for line in steps.lines:
        if steps.echo:
            os.write(2, (line + '\n').encode('utf-8'))
        found = words(line, steps.args, layout_answer)
        if found[0] == 'mkdir':
            for path in found[2:]:
                os.makedirs(path, exist_ok=True)
            continue
        return run_module(found[2], found[3:])
    return 1


def child(request: JsonObject, snapshot: JsonObject | None) -> None:
    """The forked child: its own session and logs, the request's
    environment and trace, then the check; never returns."""
    code = 1
    try:
        os.setsid()
        for number in (signal.SIGINT, signal.SIGTERM, signal.SIGPIPE):
            signal.signal(number, signal.SIG_DFL)
        for slot, path in ((1, request['stdout']), (2, request['stderr'])):
            handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
            os.dup2(handle, slot)
            os.close(handle)
        os.environ.clear()
        os.environ.update(request['env'])
        folder = request['env'].get(trace.ENV)
        if folder:
            # The loader's record first: what this child inherited.
            if snapshot is not None:
                trace.start(folder, snapshot['pid'])
                trace.save(folder, snapshot)
            if trace.RECORDER is None:
                trace.install(folder)
            else:
                trace.RECORDER.rebind(folder)
        code = perform(Plan(tuple(request['lines']), tuple(request['args']), request['echo']))
    except BaseException:
        with contextlib.suppress(BaseException):
            traceback.print_exc()
    finally:
        with contextlib.suppress(BaseException):
            sys.stdout.flush()
        with contextlib.suppress(BaseException):
            sys.stderr.flush()
        if trace.RECORDER is not None and trace.RECORDER.pid == os.getpid():
            with contextlib.suppress(BaseException):
                trace.RECORDER.write()
        os._exit(code & 0xFF)


# The loader's side.

class Lines:
    """Whole lines from a descriptor, without Python's read-ahead buffer
    (which `select` cannot see)."""

    def __init__(self, fd: int) -> None:
        self.fd, self.buffer, self.closed = fd, b'', False

    def read(self) -> list[str]:
        chunk = os.read(self.fd, 65536)
        if not chunk:
            self.closed = True
        self.buffer += chunk
        *lines, self.buffer = self.buffer.split(b'\n')
        return [line.decode('utf-8') for line in lines]


def serve(root: Path, layer: str, requests: int, replies: int) -> int:
    """Load the stores, then fork a child per request until EOF."""
    from tools import layout as layouts
    out = os.fdopen(replies, 'w', buffering=1, encoding='utf-8')

    def reply(**value: Any) -> None:
        out.write(json.dumps(value) + '\n')
        out.flush()

    # A tree of its own: `layout.tree()` would cache the checkout's for
    # every child, and a child must read the layer files itself.
    tree = layouts.Tree(root)
    shared.preload_plugins([str(path) for directory in tree.plugin_dirs(layer)
                            for path in sorted(directory.rglob('*.json'))])
    # Between preloads the parent only handles requests. Each child
    # inherits the same reads and records its own from the fork on.
    snapshot = None
    english_loaded = False
    if trace.RECORDER is not None:
        trace.RECORDER.forking = True
    reply(ready=True, pid=os.getpid())
    source = Lines(requests)
    children: dict[int, str] = {}
    try:
        while not source.closed:
            readable, _, _ = select.select([requests], [], [], 0.02)
            for line in source.read() if readable else []:
                request = json.loads(line)
                if request.get('english') and not english_loaded:
                    shared.preload_english([str(tree.english(m)) for m in tree.masters(layer)],
                                           english.parse)
                    english_loaded = True
                    snapshot = None
                if snapshot is None and trace.RECORDER is not None:
                    snapshot = trace.RECORDER.snapshot(set(shared.stored()))
                sys.stdout.flush()
                sys.stderr.flush()
                pid = os.fork()
                if pid == 0:
                    os.close(requests)
                    os.close(replies)
                    child(request, snapshot)
                children[pid] = request['id']
                print(f"zygote: {request['id']} pid {pid}", file=sys.stderr, flush=True)
                reply(id=request['id'], pid=pid)
            while children:
                pid, status, usage = os.wait4(-1, os.WNOHANG)
                if pid == 0:
                    break
                name = children.pop(pid)
                cpu = usage.ru_utime + usage.ru_stime
                print(f"finished: {name} pid {pid} cpu={cpu:.6f}s major_faults={usage.ru_majflt}",
                      file=sys.stderr, flush=True)
                reply(id=name, exit=os.waitstatus_to_exitcode(status))
    finally:
        for pid in children:
            end(pid)
        for pid in list(children):
            with contextlib.suppress(OSError):
                os.waitpid(pid, 0)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--layer', required=True)
    parser.add_argument('--requests', type=int, required=True)
    parser.add_argument('--replies', type=int, required=True)
    args = parser.parse_args(argv)
    code = serve(args.root, args.layer, args.requests, args.replies)
    # Tearing down the stores' millions of objects (and the collection
    # Python runs at exit) took seconds; nothing is left to flush but the
    # loader's own trace record.
    sys.stdout.flush()
    sys.stderr.flush()
    if trace.RECORDER is not None:
        trace.RECORDER.write()
    os._exit(code)


# The runner's side.

class Child:
    """One forked check, as the runner waits on it."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.pid: int | None = None
        self.code: int | None = None
        self.started = threading.Event()
        self.ended = threading.Event()

    def wait(self) -> int | None:
        """The child's exit code, or None when the loader died first."""
        self.ended.wait()
        return self.code


class Loader:
    """The runner's handle on the loader process, started on first use."""

    def __init__(self, root: Path, layer: str, env: dict[str, str], log: Path,
                 lease: tuple[int, ...] = ()) -> None:
        self.lease = lease
        self.root, self.layer, self.env, self.log = root, layer, env, log
        self.lock = threading.Lock()
        self.process: subprocess.Popen[bytes] | None = None
        self.requests: int | None = None
        self.ready = threading.Event()
        self.children: dict[str, Child] = {}
        self.failed: str | None = None

    def start(self) -> None:
        read_requests, self.requests = os.pipe()
        read_replies, write_replies = os.pipe()
        with self.log.open('wb') as log:
            self.process = subprocess.Popen(
                ['python3', '-m', 'tools.checks.zygote', '--root', str(self.root),
                 '--layer', self.layer,
                 '--requests', str(read_requests), '--replies', str(write_replies)],
                cwd=self.root, env=self.env, stdout=log, stderr=log,
                pass_fds=(read_requests, write_replies, *self.lease), start_new_session=True)
        os.close(read_requests)
        os.close(write_replies)
        threading.Thread(target=self.listen, args=(read_replies,), daemon=True).start()

    def listen(self, fd: int) -> None:
        source = Lines(fd)
        while not source.closed:
            for line in source.read():
                message = json.loads(line)
                if message.get('ready'):
                    self.ready.set()
                    continue
                with self.lock:
                    found = self.children.get(message.get('id', ''))
                if found is None:
                    continue
                if 'pid' in message:
                    found.pid = message['pid']
                    found.started.set()
                if 'exit' in message:
                    found.code = message['exit']
                    found.ended.set()
        os.close(fd)
        with self.lock:
            self.failed = self.failed or 'the loader process ended'
            for found in self.children.values():
                found.started.set()
                found.ended.set()
        self.ready.set()

    def run(self, name: str, steps: Plan, stdout: Path, stderr: Path,
            env: dict[str, str], english_needed: bool) -> Child:
        """Fork one check; returns once the child has started."""
        with self.lock:
            if self.process is None:
                self.start()
            found = self.children[name] = Child(name)
        self.ready.wait()
        request = {'id': name, 'lines': list(steps.lines), 'args': list(steps.args),
                   'echo': steps.echo, 'stdout': str(stdout), 'stderr': str(stderr),
                   'env': env, 'english': english_needed}
        with self.lock:
            if self.failed is not None or self.requests is None:
                raise OSError(self.failed or 'the loader process is not running')
            os.write(self.requests, (json.dumps(request) + '\n').encode('utf-8'))
        found.started.wait()
        if found.pid is None:
            raise OSError(self.failed or 'the loader process did not start the check')
        return found

    def stop(self) -> None:
        """End the loader and every child it started."""
        with self.lock:
            requests, self.requests = self.requests, None
            self.failed = self.failed or 'the loader process was stopped'
        if requests is not None:
            with contextlib.suppress(OSError):
                os.close(requests)
        if self.process is None:
            return
        try:
            clean = self.process.wait(timeout=10) == 0
        except subprocess.TimeoutExpired:
            with contextlib.suppress(OSError):
                os.killpg(self.process.pid, signal.SIGKILL)
            self.process.wait()
            clean = False
        if clean:
            return  # it ended and reaped every child it started (`serve`)
        # Each child has its own session, so it outlives a loader that
        # died or was killed before it could end them.
        with self.lock:
            pids = [found.pid for found in self.children.values()
                    if found.pid is not None and found.code is None]
        for pid in pids:
            end(pid)


if __name__ == '__main__':
    sys.exit(main())
