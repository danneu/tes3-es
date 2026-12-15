"""The alignment's computation, kept by the bytes of its inputs and code
(plan/261105-1316, TOOL-0594).

`tools/tree/align.py#main` reads every input itself on every run, traced
as before, and writes its products through the normal path. Only the
computation between them, from the inputs' bytes to the products' bytes,
is reused: an entry in `folder`, named by the sha256 of its key, holds the
whole key, the products' bytes, the counts the run reports, and one
digest of both (`entry_digest`).

The key (`key_text`) holds this format, the Python install, the code
(`code_key`) and the inputs that `align.py#input_key` lists: each input's
role, identity and digest in the order the computation takes them, and
the layers' declarations, with the load order of every master the tree
declares. Equal keys mean equal products, because:

- the code is the bytes on disk of every module of the tools package the
  process loaded, and each one must still have the stat it had when
  Python imported it (`tools/__init__.py#LOADED`). Code that changed after
  its import is not the code that runs, so the cache is off (`Off`) for
  that process: no lookup, no entry. So is a file loaded twice with two
  stats, or loaded before the package could note its stat
  (`tools/__init__.py#LOADS`), and a module from outside the repository
  and outside the nix store, whose content its path does not fix.
- the computation, from parsing the bytes to rendering the products,
  runs inside `guard`, which notes every file it opens, lists or stats,
  every environment variable it reads and every module it imports,
  whatever recorder the process also runs. Python's own modules, from the
  nix store install the key names, are let through. So are the parse
  caches, whose reads and writes `align.py#compute` keeps outside the
  guard: an entry there is named by the sha256 of the bytes it parses. A
  computation that did any of the rest stores no entry: something outside
  the key could have shaped its products.

No record or check key holds the folder or an entry in it (`is_cache`,
tools/checks/trace.py#ignored): an entry adds no input to the inputs the
process read and recorded itself. So a lookup, a miss or another
process's fill never stales a mod, and an entry published during a chain
is as good as an older one. An entry is written whole, by rename, and
never changed; pruning keeps the newest `KEEP`. A missing, broken or
foreign entry is a miss, and so is one that is not whole (`lookup`). The
tracer imports this module before its hook goes in, so the module imports
only the light `tools.repo` and `tools.build.inputs` of this repository at
its top. It reads each module through `inputs.read_source`, so a build
record still holds the module by its code (TOOL-XXXX).
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
import hashlib
import json
import marshal
import os
from pathlib import Path
import re
import sys
from typing import Any, NamedTuple

import tools
from tools.build import inputs
from tools.repo import ROOT

FOLDER = 'align-cache'
# A tree's tmp folder, by its name in the tree root (tools/layout.py#TMP).
TMP = 'tmp'
# The names of the cache's files: an entry (`entry_path`) and its
# temporary (`store`).
ENTRY = re.compile(r'\.?[0-9a-f]{64}\.entry(?:\.\d+\.tmp)?')
# The newest entries pruning keeps; each holds about 31 MB of products.
KEEP = 4
# The form of a key and an entry; a new form is a new name.
FORMAT = 2
STORE = '/nix/store/'
# The events the guard counts as reaching outside the computation.
REACHING: frozenset[str] = frozenset({
    'open', 'os.listdir', 'os.scandir', 'os.mkdir', 'os.rename', 'os.remove', 'os.rmdir',
    'shutil.rmtree', 'subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.exec',
    'os.fork', 'socket.connect', 'os.chdir'})


class Off(Exception):
    """Why this process may not use the cache."""


class Entry(NamedTuple):
    """The products' bytes by name, and the counts the run reports."""
    products: list[tuple[str, bytes]]
    summary: tuple[int, ...]


def folder(root: Path) -> Path:
    return root / TMP / FOLDER


def is_cache(path: str) -> bool:
    """Whether `path`, absolute and normalized (a trailing separator
    allowed), is a tree's cache folder (`folder`) or a file of the cache in
    one (`ENTRY`). A tree may sit anywhere (a test's does), so any root's
    counts; any other name there (a checkout's own, say) is no cache."""
    if FOLDER not in path:
        return False
    parent, name = os.path.split(path.rstrip(os.sep))
    if name == FOLDER:
        return os.path.basename(parent) == TMP
    parent, folder_name = os.path.split(parent)
    return (folder_name == FOLDER and os.path.basename(parent) == TMP
            and ENTRY.fullmatch(name) is not None)


def signature(st: os.stat_result) -> tuple[int, int, int, int]:
    return (st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def code_key() -> list[Any]:
    """The Python install and the tools package's code as this process
    runs it (module doc); raises Off when that cannot be shown."""
    prefix = os.path.realpath(sys.prefix)
    if not prefix.startswith(STORE):
        raise Off(f'Python at {sys.prefix} is no nix store install')
    package = str(ROOT / 'tools') + os.sep
    # By path: a module run as `__main__` may be loaded under its name too.
    modules: dict[str, str] = {}
    # Distinct objects: a spawned child holds its main module as both
    # `__main__` and `__mp_main__`.
    objects: dict[str, set[int]] = {}
    for module in list(sys.modules.values()):
        name = getattr(module, '__file__', None)
        if not isinstance(name, str):
            continue
        path = os.path.abspath(name)
        if path.startswith(package):
            shown = os.path.relpath(path, ROOT)
            objects.setdefault(path, set()).add(id(module))
            if len(objects[path]) > tools.LOADS.get(path, 0):
                raise Off(f'{shown} was loaded before its stat could be noted')
            if shown not in modules:
                modules[shown] = module_digest(path)
        elif not path.startswith(str(ROOT) + os.sep) and not path.startswith(STORE) \
                and not os.path.realpath(path).startswith(STORE):
            raise Off(f'the module {path} lies outside the repository and the nix store')
    return [sys.version, prefix, sorted(modules.items())]


def module_digest(path: str) -> str:
    """The sha256 of a tools module's source, if it is the source Python
    imported: unchanged in stat before and after the read (module doc)."""
    shown = os.path.relpath(path, ROOT)
    if path not in tools.LOADED:
        raise Off(f'{shown} was not imported from its source')
    held = tools.LOADED[path]
    if held is None:
        raise Off(f'{shown} was loaded twice, changed in between')
    try:
        before = tools._stat(path)
        data = inputs.read_source(path)
        after = tools._stat(path)
    except OSError as error:
        raise Off(f'{shown} cannot be read: {error}') from error
    if signature(before) != held or signature(after) != held:
        raise Off(f'{shown} changed after this process imported it')
    return hashlib.sha256(data).hexdigest()


def key_text(code: list[Any], inputs: list[Any]) -> bytes:
    return json.dumps(['align', FORMAT, code, inputs], ensure_ascii=False,
                      separators=(',', ':')).encode('utf-8')


def entry_path(root: Path, key: bytes) -> Path:
    return folder(root) / f'{hashlib.sha256(key).hexdigest()}.entry'


def entry_digest(entry: Entry) -> str:
    """The sha256 of everything an entry gives: its products and counts."""
    found = hashlib.sha256()
    parts = [part for name, data in entry.products for part in (name.encode('utf-8'), data)]
    for part in parts + [repr(entry.summary).encode('utf-8')]:
        found.update(len(part).to_bytes(8, 'big'))
        found.update(part)
    return found.hexdigest()


def lookup(root: Path, key: bytes, names: tuple[str, ...], counts: int) -> Entry | None:
    """The entry whose key is `key`, or None: missing, broken, another key's,
    or not whole: each of `names` once, in that order, and `counts` counts."""
    try:
        held = marshal.loads(entry_path(root, key).read_bytes())
    except (OSError, EOFError, ValueError, TypeError):
        return None
    if not isinstance(held, dict) or held.get('format') != FORMAT or held.get('key') != key:
        return None
    products = held.get('products')
    summary = held.get('summary')
    if not isinstance(products, list) or not all(
            isinstance(p, tuple) and len(p) == 2 and isinstance(p[0], str)
            and isinstance(p[1], bytes) for p in products):
        return None
    if tuple(name for name, _data in products) != names:
        return None
    if not isinstance(summary, tuple) or len(summary) != counts or not all(
            type(n) is int and n >= 0 for n in summary):
        return None
    entry = Entry(products, summary)
    return entry if held.get('digest') == entry_digest(entry) else None


def store(root: Path, key: bytes, entry: Entry) -> None:
    """Write `entry` whole under `key`, then prune; a failure leaves the
    cache as it was, since it only saves time."""
    target = entry_path(root, key)
    part = target.with_name(f'.{target.name}.{os.getpid()}.tmp')
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        part.write_bytes(marshal.dumps({
            'format': FORMAT, 'key': key, 'products': entry.products,
            'summary': entry.summary, 'digest': entry_digest(entry)}))
        os.replace(part, target)
    except OSError:
        part.unlink(missing_ok=True)
        return
    prune(root)


def prune(root: Path) -> None:
    """Drop all but the newest `KEEP` entries."""
    try:
        found = sorted(folder(root).glob('*.entry'), key=lambda p: p.stat().st_mtime_ns,
                       reverse=True)
    except OSError:
        return
    for old in found[KEEP:]:
        old.unlink(missing_ok=True)


# --- the guard ---------------------------------------------------------------------

# The open guards' notes, innermost last; the audit hook goes in once.
_WATCHING: list[list[str]] = []
_HOOKED: list[bool] = []


def stored(path: Any) -> bool:
    """Whether `path` lies in the nix store, whose content its path fixes:
    the Python install the key names loads its own modules from there. A
    byte code folder's copy of the store (a check run's,
    tools/checks/cache.py#private_byte_code) counts too: it holds only
    store modules' byte code, which their sources and the keyed
    interpreter fix, and `guard` writes none there."""
    try:
        name = os.fsdecode(os.fspath(path))
    except TypeError:
        return False
    prefix = sys.pycache_prefix
    return name.startswith(STORE) or (
        bool(prefix) and name.startswith(os.path.normpath(prefix) + STORE))


def _hook(event: str, args: tuple[Any, ...]) -> None:
    if _WATCHING and event in REACHING and not (args and stored(args[0])):
        _WATCHING[-1].append(f'{event} {args[0]!r}' if args else event)


def unkeyed_imports(before: set[str]) -> list[str]:
    """The modules loaded since `before` whose code no key names: any but
    Python's own, built in or from the nix store (module doc)."""
    out: list[str] = []
    for name in sorted(set(sys.modules) - before):
        found = getattr(sys.modules.get(name), '__file__', None)
        if isinstance(found, str) and not stored(found):
            out.append(f'imported {name}')
    return out


@contextmanager
def guard() -> Iterator[list[str]]:
    """Note what the block reaches outside its arguments (module doc), in
    the list it yields: files opened, listed or statted, environment
    variables read and modules imported. A module first imported in the
    block compiles without writing its byte code: Python writes through a
    descriptor no note can place."""
    if not _HOOKED:
        sys.addaudithook(_hook)
        _HOOKED.append(True)
    notes: list[str] = []
    before = set(sys.modules)
    saved = os.stat, os.lstat
    environ = os.environ.__class__
    writes = sys.dont_write_bytecode

    def watched(function: Any, label: str) -> Any:
        def call(path: Any, *args: Any, **kwargs: Any) -> Any:
            if not stored(path):
                notes.append(f'{label} {path!r}')
            return function(path, *args, **kwargs)
        return call

    class Watched(environ):  # type: ignore[valid-type, misc]
        def __getitem__(self, key: str) -> str:
            notes.append(f'environment {key}')
            return environ.__getitem__(self, key)

        def __iter__(self) -> Iterator[str]:
            notes.append('environment listed')
            return environ.__iter__(self)

        def __len__(self) -> int:
            notes.append('environment counted')
            return environ.__len__(self)

    os.stat = watched(saved[0], 'stat')  # type: ignore[assignment]
    os.lstat = watched(saved[1], 'lstat')  # type: ignore[assignment]
    os.environ.__class__ = Watched
    sys.dont_write_bytecode = True
    _WATCHING.append(notes)
    try:
        yield notes
    finally:
        _WATCHING.pop()
        sys.dont_write_bytecode = writes
        os.stat, os.lstat = saved
        os.environ.__class__ = environ
        notes += unkeyed_imports(before)
