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
