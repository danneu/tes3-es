"""File and program identities shared by build records and check results.

A build records every module it imports. Keep check-only code out of
this module so changes to check reuse leave built layers current.

A Python module a process only imported is held by its code
(`code_digest`), not its bytes: a comment, a docstring or a blank line is
no input, so editing one leaves built layers and check results current.
A file a process read as data, a module included, keeps its bytes
(tools/checks/trace.py#import_read tells the two reads apart).
"""
import ast
import hashlib
import os
from pathlib import Path
import time
from typing import Any

from tools.build.in_place import RACY_NS

STORE = '/nix/store/'
# What begins a `code_digest` that hashes code, not bytes.
CODE = 'code:'
# Each code digest taken in this process, by the file's path and stat.
_CODE_MEMO: dict[tuple[str, int, int, int, int], str] = {}


# The kinds of node that may hold a docstring, and the fields that hold
# statements: walking only those finds every one far faster than `ast.walk`.
_DOCUMENTED = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
_BODIES = ('body', 'orelse', 'finalbody', 'handlers', 'cases')


def _without_docstrings(tree: ast.AST) -> ast.AST:
    """`tree` with the docstring of each module, class and function taken
    out: the leading string constant of its body."""
    stack: list[Any] = [tree]
    while stack:
        node = stack.pop()
        if isinstance(node, _DOCUMENTED):
            body: list[Any] = node.body
            if (body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)):
                del body[0]
        for field in _BODIES:
            found = getattr(node, field, None)
            if found:
                stack.extend(found)
    return tree


def read_source(path: str) -> bytes:
    """A module's bytes, read for a result that depends on its code alone
    (a cache key of the code that runs): the trace counts this read as the
    import system's (tools/checks/trace.py#import_read)."""
    with open(path, 'rb') as handle:
        return handle.read()


def code_text_digest(data: bytes) -> str:
    """The digest of a Python source's code: `CODE` and the sha256 of its
    syntax tree without docstrings, comments or positions. A source that
    does not parse keeps the plain sha256 of its bytes, which no code
    digest equals."""
    try:
        tree = ast.parse(data)
    except (SyntaxError, ValueError):
        return hashlib.sha256(data).hexdigest()
    shape = ast.dump(_without_docstrings(tree), include_attributes=False)
    return CODE + hashlib.sha256(shape.encode('utf-8', 'surrogatepass')).hexdigest()


def data_stat(path: str) -> os.stat_result:
    """Check a cached byte digest. The trace counts a read even on a hit."""
    return os.stat(path)


def code_stat(path: str) -> os.stat_result:
    """Check a cached code digest. The trace counts an import on a hit."""
    return os.stat(path)


def code_digest(path: str) -> str | None:
    """`code_text_digest` of a file, kept per stat in this process; None
    when it cannot be read. A stat within `RACY_NS` of now is not kept: an
    edit in the same clock tick may leave it whole (record.py#steady)."""
    try:
        st = code_stat(path)
        key = (path, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        found = _CODE_MEMO.get(key)
        if found is not None:
            return found
        data = read_source(path)
        after = code_stat(path)
    except OSError:
        return None
    found = code_text_digest(data)
    if ((after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns) == key[1:]
            and max(after.st_mtime_ns, after.st_ctime_ns) < time.time_ns() - RACY_NS):
        _CODE_MEMO[key] = found
    return found


def is_code(found: object) -> bool:
    """Whether a held digest is a code digest, so its file is measured so again."""
    return isinstance(found, str) and found.startswith(CODE)


def code_paths(records: list[dict[str, Any]]) -> set[str]:
    """The paths a job's process records (tools/checks/trace.py) show only
    imported: in some record's 'code' reads or 'modules', and read as data
    by none."""
    code: set[str] = set()
    data: set[str] = set()
    for rec in records:
        imported = rec.get('code', {})
        code.update(imported)
        code.update(rec.get('modules', []))
        data.update(p for p in rec.get('reads', {}) if p not in imported)
    return code - data


# Programs covered by a mod build record. Checks add their own programs
# in tools/checks/cache.py#PROGRAMS.
CHAIN_PROGRAMS: tuple[str, ...] = (
    'bash', 'sh', 'python3', 'just', 'tes3conv', 'mkdir', 'dirname', 'paste',
    'cp', 'mv', 'basename', 'tail', 'head',
)
# The asset folders the `bsa` recipe lists (justfile#bsa).
PACKED: tuple[str, ...] = ('Bookart', 'Sound', 'Textures')


def relative(root: Path | str, path: str) -> str:
    """Keep the root itself as '.' so a listing follows the active snapshot.
    Keep its children relative and outside paths absolute.
    Both are normalized absolute paths (the traces' and the runner's), so a
    prefix test answers; `Path.relative_to` cost seconds per run."""
    base = str(root).rstrip(os.sep)
    prefix = base + os.sep
    if path.startswith(prefix):
        return path[len(prefix):] or '.'
    return '.' if path == base else path


def program(where: str | None) -> str | None:
    """A program file as a key holds it: its store path, or the content
    digest of a file outside the store; None when there is none."""
    if where is None:
        return None
    real = os.path.realpath(where)
    if real.startswith(STORE):
        return real
    try:
        with open(real, 'rb') as handle:
            return f'{real} sha256:' + hashlib.file_digest(handle, 'sha256').hexdigest()
    except OSError:
        return f'{real} unreadable'


def interpreters(root: Path) -> list[list[str]]:
    """The interpreter of each shebang recipe in the root's justfile: its
    path and the program `env` looks up, if it names one."""
    found: list[list[str]] = []
    try:
        lines = (root / 'justfile').read_text().splitlines()
    except OSError:
        return found
    for line in lines:
        words = line.strip()[2:].split() if line.strip().startswith('#!') else []
        if words and words not in found:
            found.append(words)
    return found


def programs(path: str | None, root: Path, names: tuple[str, ...]) -> dict[str, str | None]:
    """Each program in `names` as the job's PATH finds it, and each
    interpreter a shebang recipe names (`interpreters`): `/usr/bin/env`
    by its path, and `env bash` as the PATH finds bash."""
    # Here, not at the top: the tracer imports this module before it wraps
    # `os.stat`, and shutil imported before that removes trees by
    # descriptor, which no trace can place (tests/record_fixture.py).
    import shutil
    found: dict[str, str | None] = {name: program(shutil.which(name, path=path))
                                    for name in names}
    for words in interpreters(root):
        found[words[0]] = program(words[0] if os.path.isabs(words[0])
                                  else shutil.which(words[0], path=path))
        if os.path.basename(words[0]) == 'env' and len(words) > 1:
            found[f'env {words[1]}'] = program(shutil.which(words[1], path=path))
    return found
