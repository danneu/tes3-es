"""The player-visible string literals of a script.

A Script `text` or a DialogueInfo `script_text` shows the player three kinds
of string: a MessageBox message and its buttons, a Choice button, and a Say
subtitle. Every other string in a script (an id, a cell name, a sound path)
is not text. This module is the one reader of those literals; the spell,
typography and coverage checks and the batch tools all go through it.
"""

from __future__ import annotations

import re
from collections.abc import Callable

# Player-visible string literals in scripts: MessageBox, Choice and Say
# lines, each optionally called on a target ("Player->Say ..."). A line that
# starts with `;` is a comment and never matches.
SCRIPT_LINE_RE = re.compile(
    r'^[ \t]*(?:(?:"[^"\n]*"|\w+)[ \t]*->[ \t]*)?(?:MessageBox|Choice|Say)\b[^\n]*',
    re.I | re.M)
# The head of a Say line, up to and including the call name: `Say` takes
# `"sound file" "subtitle"`, so its FIRST string is a path, not text.
SAY_HEAD_RE = re.compile(
    r'^[ \t]*(?:(?:"[^"\n]*"|\w+)[ \t]*->[ \t]*)?Say\b', re.I)
STRING_RE = re.compile(r'"([^"]*)"')
# The call name of a line SCRIPT_LINE_RE matched, past its optional
# `Target->` prefix.
CALL_RE = re.compile(
    r'^[ \t]*(?:(?:"[^"\n]*"|\w+)[ \t]*->[ \t]*)?(MessageBox|Choice|Say)\b', re.I)


# A bare word a Choice shows: not a number, not a comment's.
BARE_RE = re.compile(r"[^\W\d][\w'.!?-]*")


def quoted_choices(text: str) -> str:
    """The script with the labels of each Choice that has no quotes at all
    (vanilla's `Choice Yes 1 No 2`) quoted, for a reader that pairs its
    literals with another version's. A line that mixes both keeps its
    bare words, since a lone or missing quote makes them unsure."""
    def one_line(match: re.Match[str]) -> str:
        line = match.group(0)
        call = CALL_RE.match(line)
        code, semicolon, comment = line.partition(";")
        if call is None or call.group(1).lower() != "choice" or '"' in code:
            return line
        labels = BARE_RE.sub(lambda word: f'"{word.group(0)}"', code[call.end():])
        return code[:call.end()] + labels + semicolon + comment

    return SCRIPT_LINE_RE.sub(one_line, text)


def line_literals(line: str) -> list[str]:
    """The player-visible string literals of one script line, in order.

    On a Say line the first string is the sound file it plays and only the
    second is the subtitle shown to the player, so the path is dropped. The
    optional `Target->` prefix may itself be a quoted id, so the strings are
    read from after the call name.
    """
    m = SAY_HEAD_RE.match(line)
    if m:
        return STRING_RE.findall(line[m.end():])[1:]
    return STRING_RE.findall(line)


def script_literals(text: str) -> list[str]:
    """The player-visible string literals of a script, in order."""
    out: list[str] = []
    for line in SCRIPT_LINE_RE.findall(text):
        out.extend(line_literals(line))
    return out


def script_shown(text: str) -> list[tuple[str, str]]:
    """Each literal of `script_literals` with the call that shows it
    ("messagebox", "choice" or "say"), in one pass."""
    out: list[tuple[str, str]] = []
    for line in SCRIPT_LINE_RE.findall(text):
        call = CALL_RE.match(line)
        assert call is not None  # SCRIPT_LINE_RE matched one
        name = call.group(1).lower()
        out.extend((literal, name) for literal in line_literals(line))
    return out


def say_sounds(text: str) -> list[str]:
    """The sound file each Say line of a script plays, in order."""
    return [path.group(1) for path, _span in _say_paths(text)]


def sub_say_sound(text: str, n: int, sound: str) -> str:
    """The script with its `n`th Say line (from 1, as `say_sounds` counts
    them) playing `sound`; IndexError when it has fewer."""
    if n < 1:
        raise IndexError(n)
    path, start = _say_paths(text)[n - 1]
    return text[:start + path.start(1)] + sound + text[start + path.end(1):]


def _say_paths(text: str) -> list[tuple[re.Match[str], int]]:
    """Each Say line's sound-file match, with the offset in `text` it is
    relative to."""
    out: list[tuple[re.Match[str], int]] = []
    for line in SCRIPT_LINE_RE.finditer(text):
        head = SAY_HEAD_RE.match(line.group(0))
        if head is None:
            continue
        path = STRING_RE.search(line.group(0), head.end())
        if path is not None:
            out.append((path, line.start()))
    return out


def sub_script_literals(text: str, fn: Callable[[str], str]) -> str:
    """Rewrite every player-visible string literal of a script through `fn`."""
    def one_line(match: re.Match[str]) -> str:
        line = match.group(0)
        m = SAY_HEAD_RE.match(line)
        head, rest = (line[:m.end()], line[m.end():]) if m else ("", line)
        if m:
            path = STRING_RE.search(rest)  # the sound file stays as it is
            if path:
                head, rest = head + rest[:path.end()], rest[path.end():]
        return head + STRING_RE.sub(
            lambda s: '"' + fn(s.group(1)) + '"', rest)

    return SCRIPT_LINE_RE.sub(one_line, text)
