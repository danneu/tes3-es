"""Every entry and run cite in a live file is one well-formed, live token.

The cite gate of plan/261022-1259 (I1, D3, D14). An entry of
docs/DECISIONS.md is cited as `DEC-NNNN`, one of docs/TOOLING.md as
`TOOL-NNNN` (four digits; a sub-item is `DEC-0399(3)`), and a run as
`RUN-A###` (an A and the run's number), and an entry of a layer's
DEVIATIONS.md as `DEV-<TAG>-N` (tools/checks/deviations.py). A problem is:
- malformed: a `DEC-`, `TOOL-`, `RUN-` or `DEV-` token not of that shape;
- dead: a well-formed `DEC-`/`TOOL-`/`DEV-` token that heads no live entry,
  or whose sub-item names an item its entry's Rule does not define: a
  missing item, a range with a gap, or a range written high to low
  (`Entries.parse` reads the definitions);
- old: a spelling the rename of tools/edit/rename_cites.py retired (the
  log's name or "STATUS" before a number or run, an untokened log heading,
  and in the digest a one-letter cite);
- empty: a log with no entry heading at all, so a heading pattern that
  matches nothing cannot pass.
`DEC-NNNN`, `TOOL-NNNN`, `RUN-A###` and `DEV-TAG-N` are placeholders and pass, and so
does a bare prefix such as `DEC-`, which names the kind of token.

Live files: the docs tools/checks/doc_paths.py#live_docs reads, the tracked
code and recipes (tools/, .claude/, the justfile), each
layer's term rows (but their `legacy_notes`, quotes of the frozen legacy
ledger), keep and table files, and the `_`-keyed lines of its plugins
(record notes). Of the tests only the prose is read, their comments and
docstrings (`prose`), and only for dead and malformed tokens, so a
placeholder such as four X fails there as in the docs (TOOL-0857): their
code and string literals are fixtures that name old, dead and placeholder
spellings on purpose, and their comments still hold old spellings the
rename never read. Text between the markers `<!-- history-note -->` and
`<!-- /history-note -->` is exempt (markers, not line numbers, which move):
the header note of plan/261022-1259/D2 names the old spellings on purpose.

Prints `cites: <file>:<line> <kind> <token>` per problem, then
`cites: N problems`; exits 1 when N > 0.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field, replace
import io
from pathlib import Path
import re
import sys
import tokenize
from typing import Literal

from tools.checks import deviations
from tools.checks.doc_paths import live_docs, tracked
from tools.layout import Tree, tree

Kind = Literal['DEC', 'TOOL']
# Each log's token prefix, by its doc name in tools/layout.py.
LOGS: dict[Kind, str] = {'DEC': 'decisions', 'TOOL': 'tooling'}
HEADING = re.compile(r'^## (DEC|TOOL)-(\d{4})\. ', re.MULTILINE)
# An entry's Rule: from `Rule:` up to the next `Why:` or `Rejected:` line.
RULE = re.compile(r'^Rule:(.*?)(?=^(?:Why|Rejected):|\Z)', re.MULTILINE | re.DOTALL)
# A Rule item's definition: an `(n)` that opens the Rule, a line, a list
# item or a sentence. An `(n)` inside a sentence ("see (2)") defines
# nothing, and a parenthesis that is not a bare number ("(DEC-0265)") is
# no item.
ITEM = re.compile(r'(?:^(?:- )?|(?<=[.:;!?]\s)|(?<=[.:;!?]["\')]\s))\((\d{1,2})\)',
                  re.MULTILINE)
OLD_HEADING = re.compile(r'^## \d+\. ', re.MULTILINE)
HISTORY_OPEN = '<!-- history-note -->'
MARKED = re.compile(re.escape(HISTORY_OPEN) + r'.*?<!-- /history-note -->', re.DOTALL)
# What follows a token's prefix, up to the first space or prose mark, with
# an optional parenthesized sub-item; checked whole, so a doubled hyphen or
# a sub-item that is not a number (or a range of them) is malformed.
ENTRY_TOKEN = re.compile(r'\b(DEC|TOOL)-([\w#-]*(?:\([^)\s]*\))?)')
RUN_TOKEN = re.compile(r'\bRUN-([\w#-]*)')
DEV_TOKEN = re.compile(r'\bDEV-([\w#-]*)')
DEV_SHAPE = re.compile(r'[A-Z][A-Z0-9]*-[1-9]\d*')
ENTRY_SHAPE = re.compile(r'(\d{4}|NNNN)(?:\((\d{1,2})(?:[-–](\d{1,2}))?\))?')
# These stand for any token, and a bare prefix (`DEC-` alone) names the kind.
PLACEHOLDERS: frozenset[str] = frozenset({'NNNN', 'A###', 'TAG-N'})
# Bare spellings the rename turned into tokens: a run id (two or three
# digits, not inside a path or word) and an entry's sub-item. They are old
# only where the rename read them: a run id everywhere, a sub-item outside
# code and plans, and only when one log alone heads its number.
# The literal comes first so the scan can skip ahead to each "A".
BARE_RUN = re.compile(r'A(?<![\w/.\-]A)(\d{2,3})(?:[-–]A(\d{2,3}))?(?![\w/])')
SUB_ITEM = re.compile(r'(?<![\w./#\-])(\d{2,3})(\(\d{1,2}\))(?![\w])')
# Where a sub-item may close a number: a scan for this is far faster than
# one for SUB_ITEM, which `sub_items` then matches at each hit.
SUB_OPEN = re.compile(r'\((?<=\d\()\d{1,2}\)')
# A line break inside a comment or docstring may sit between the log's
# name and its number.
GAP = r'(?:\s|#|//|\*)+'
OLD_CITE = re.compile(r'\b(?:DECISIONS|TOOLING)' + GAP + r'\d+|\bSTATUS' + GAP + r'A\d+')
OLD_DIGEST = re.compile(r'(?<![\w/-])[DT]\d+\b')
# The code and recipe roots whose tracked files are live.
CODE: tuple[str, ...] = ('tools/', '.claude/')
CODE_FILES: frozenset[str] = frozenset({'justfile'})
CODE_SUFFIXES: tuple[str, ...] = ('.py', '.sh', '.just', '.js', '.html', '.md', '')
# A term row's `legacy_notes`: quotes of the frozen legacy ledger, which keep
# its old spellings (tests/test_legacy_ledger.py).
LEGACY_NOTES = re.compile(r'"legacy_notes": \[(?:\s*"(?:[^"\\]|\\.)*",?)*\s*\]')
# A layer's data files outside its plugins whose notes may cite.
DATA_SUFFIXES: tuple[str, ...] = ('.tsv', '.txt', '.toml')
# The tests, whose prose alone is live, and the problems it is held to.
TESTS = 'tests/'
TEST_KINDS: frozenset[str] = frozenset({'dead', 'malformed'})
# The tokens that end a statement, and those no statement's text holds.
STATEMENT_END = frozenset({tokenize.NEWLINE, tokenize.ENDMARKER})
SKIPPED = frozenset({tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT})


@dataclass(frozen=True)
class Entries:
    """The entry numbers each log heads, the item numbers each entry's
    Rule defines (`ITEM`), and the live DEV ids without their prefix
    (`PFP-1`)."""
    numbers: dict[Kind, frozenset[int]]
    devs: frozenset[str] = frozenset()
    items: dict[tuple[Kind, int], frozenset[int]] = field(default_factory=dict)

    @classmethod
    def parse(cls, logs: dict[Kind, str]) -> Entries:
        numbers: dict[Kind, frozenset[int]] = {}
        items: dict[tuple[Kind, int], frozenset[int]] = {}
        for kind, text in logs.items():
            heads = [m for m in HEADING.finditer(text) if m.group(1) == kind]
            numbers[kind] = frozenset(int(m.group(2)) for m in heads)
            for m, after in zip(heads, heads[1:] + [None]):
                body = text[m.end():after.start() if after else len(text)]
                rule = RULE.search(body)
                items[(kind, int(m.group(2)))] = frozenset(
                    int(n) for n in ITEM.findall(rule.group(1).strip())) if rule else frozenset()
        return cls(numbers, items=items)

    def has(self, kind: Kind, number: int) -> bool:
        return number in self.numbers.get(kind, frozenset())

    def has_items(self, kind: Kind, number: int, first: int, last: int) -> bool:
        """Whether the Rule of entry `number` defines every item from
        `first` to `last`, written low to high."""
        defined = self.items.get((kind, number), frozenset())
        return first <= last and all(n in defined for n in range(first, last + 1))

    def unique(self, number: int) -> bool:
        """Whether exactly one log heads `number`."""
        return sum(number in found for found in self.numbers.values()) == 1


def exempt(text: str) -> str:
    """`text` with each marked history note blanked, its line breaks kept."""
    return MARKED.sub(lambda m: '\n' * m.group(0).count('\n'), text)


def sub_items(text: str) -> list[re.Match[str]]:
    """The SUB_ITEM matches of `text`, found from each SUB_OPEN hit."""
    found: list[re.Match[str]] = []
    for hit in SUB_OPEN.finditer(text):
        start = hit.start()
        while start > 0 and text[start - 1].isdigit() and hit.start() - start < 4:
            start -= 1
        m = SUB_ITEM.match(text, start)
        if m is not None and m.end() == hit.end():
            found.append(m)
    return found


def problems_in(text: str, entries: Entries, *, digest: bool = False,
                log: Kind | None = None, bare_items: bool = True
                ) -> list[tuple[int, str, str]]:
    """(line, kind, token) for each problem of one file's text. `digest`
    adds the digest's retired one-letter cites; `log` names the log the text
    is, whose headings must carry its own prefix; `bare_items` checks bare
    sub-items, which code and plans may hold as other numbering."""
    text = exempt(text)
    found: list[tuple[int, str, str]] = []
    # Line numbers counted on from the last match, since each pattern's
    # matches come in order; counting from the start each time made a large
    # table quadratic.
    last = [0, 1]

    def line(at: int) -> int:
        if at < last[0]:
            last[:] = [0, 1]
        last[1] += text.count('\n', last[0], at)
        last[0] = at
        return last[1]

    # A substring test is far cheaper than a scan, and most files hold
    # neither kind of token.
    entry_scan = 'DEC-' in text or 'TOOL-' in text
    old_scan = 'DECISIONS' in text or 'TOOLING' in text or 'STATUS' in text
    for m in ENTRY_TOKEN.finditer(text) if entry_scan else ():
        kind, rest = m.group(1), m.group(2)
        shape = ENTRY_SHAPE.fullmatch(rest)
        if rest in PLACEHOLDERS or (not rest and not text[m.end():m.end() + 1].isalnum()):
            continue
        if shape is None:
            found.append((line(m.start()), 'malformed', m.group(0)))
        elif shape.group(1) != 'NNNN' and not (
                entries.has(kind, int(shape.group(1)))  # type: ignore[arg-type]
                and (shape.group(2) is None or entries.has_items(
                    kind, int(shape.group(1)), int(shape.group(2)),  # type: ignore[arg-type]
                    int(shape.group(3) or shape.group(2))))):
            found.append((line(m.start()), 'dead', m.group(0)))
    for m in DEV_TOKEN.finditer(text) if 'DEV-' in text else ():
        rest = m.group(1)
        if rest in PLACEHOLDERS or (not rest and not text[m.end():m.end() + 1].isalnum()):
            continue
        if not DEV_SHAPE.fullmatch(rest):
            found.append((line(m.start()), 'malformed', m.group(0)))
        elif rest not in entries.devs:
            found.append((line(m.start()), 'dead', m.group(0)))
    for m in RUN_TOKEN.finditer(text) if 'RUN-' in text else ():
        rest = m.group(1)
        if rest in PLACEHOLDERS or (not rest and not text[m.end():m.end() + 1].isalnum()):
            continue
        if not re.fullmatch(r'A\d+', rest):
            found.append((line(m.start()), 'malformed', m.group(0)))
    if bare_items:
        for m in sub_items(text):
            if entries.unique(int(m.group(1))):
                found.append((line(m.start()), 'old', m.group(0)))
    retired: list[tuple[int, int]] = []
    for m in OLD_CITE.finditer(text) if old_scan else ():
        retired.append(m.span())
        found.append((line(m.start()), 'old', ' '.join(m.group(0).split())))
    for m in BARE_RUN.finditer(text) if 'A' in text else ():
        # A run id inside a retired STATUS cite is reported once, as that cite.
        if not any(start <= m.start() < end for start, end in retired):
            found.append((line(m.start()), 'old', m.group(0)))
    if digest:
        for m in OLD_DIGEST.finditer(text):
            found.append((line(m.start()), 'old', m.group(0)))
    if log is not None:
        for m in OLD_HEADING.finditer(text):
            found.append((line(m.start()), 'old', m.group(0).strip()))
        for m in HEADING.finditer(text):
            if m.group(1) != log:
                found.append((line(m.start()), 'misfiled', f'{m.group(1)}-{m.group(2)}'))
    return sorted(found)


def prose(source: str) -> str:
    """The comments and docstrings of `source`, a Python file, with each
    line break between them kept, so a problem keeps its line number. A
    docstring is read as any string that is a statement of its own, maybe
    grouped in parentheses or joined to the next, which is the same test
    with no parse. A file that does not tokenize is read
    whole, so nothing in it is skipped."""
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (SyntaxError, tokenize.TokenError):
        return source
    # A statement whose tokens are all strings and parentheses is a string
    # of its own, grouped or implicitly joined.
    kept: set[int] = set()
    statement: list[tokenize.TokenInfo] = []
    for token in tokens:
        if token.type in STATEMENT_END:
            if statement and all(t.type == tokenize.STRING or t.string in '()'
                                 for t in statement):
                kept.update(id(t) for t in statement if t.type == tokenize.STRING)
            statement = []
        elif token.type not in SKIPPED:
            statement.append(token)
    parts: list[str] = []
    row = 1
    for token in tokens:
        if token.type == tokenize.COMMENT or id(token) in kept:
            parts.append('\n' * (token.start[0] - row) + ' ' + token.string)
            row = token.end[0]
    return ''.join(parts)


NOTE_LINE = re.compile(r'^[ \t]*"_.*$', re.MULTILINE)


def notes(text: str) -> list[tuple[int, str]]:
    """(line number, line) for each `_`-keyed line of a plugin file. Lines
    are counted on from the last match: counting from the start each time
    made a large plugin file quadratic."""
    found: list[tuple[int, str]] = []
    at, number = 0, 1
    for m in NOTE_LINE.finditer(text):
        number += text.count('\n', at, m.start())
        at = m.start()
        found.append((number, m.group(0)))
    return found


def live_files(layout: Tree, files: list[str]) -> dict[str, str]:
    """Each live file, repository-relative, with how it is read: 'doc',
    'code', 'data', 'notes' (a plugin file, of which only the record
    notes count) or 'tests' (a test, of which only the prose counts)."""
    root = layout.root
    found: dict[str, str] = {doc: 'doc' for doc in live_docs(layout, files)}
    for f in files:
        if (f in CODE_FILES or f.startswith(CODE)) and Path(f).suffix in CODE_SUFFIXES:
            found.setdefault(f, 'code')
        elif f.startswith(TESTS) and f.endswith('.py'):
            found.setdefault(f, 'tests')
    for layer in layout.ordered():
        home = str(layer.home.relative_to(root)) + '/'
        plugins = str(layout.place(layer.id, 'plugins').relative_to(root)) + '/'
        skipped = tuple(str(layout.place(layer.id, part).relative_to(root)) + '/'
                        for part in ('assets', 'ini', 'term-ledger'))
        terms = str(layout.place(layer.id, 'terms').relative_to(root))
        for f in files:
            if not f.startswith(home) or f.startswith(skipped):
                continue
            if f.startswith(plugins):
                if f.endswith('.json'):
                    found[f] = 'notes'
            elif f == terms or f.endswith(DATA_SUFFIXES):
                found.setdefault(f, 'data')
    return dict(sorted(found.items()))


def load_entries(layout: Tree) -> tuple[Entries, dict[Kind, str]]:
    """The logs' entries with every layer's live DEV ids, and each log's
    repository-relative path."""
    texts = {kind: layout.doc(name).read_text(encoding='utf-8') for kind, name in LOGS.items()}
    paths = {kind: str(layout.doc(name).relative_to(layout.root)) for kind, name in LOGS.items()}
    devs = frozenset(dev.removeprefix('DEV-') for dev in deviations.live_ids(layout))
    return replace(Entries.parse(texts), devs=devs), paths


def check(layout: Tree, files: list[str]) -> list[str]:
    """The problem lines of the checkout's live files."""
    root = layout.root
    entries, logs = load_entries(layout)
    problems = [f'cites: {logs[kind]}:0 empty no entry heading'
                for kind in LOGS if not entries.numbers[kind]]
    log_of = {path: kind for kind, path in logs.items()}
    digest = str(layout.doc('digest').relative_to(root))
    terms = {str(layout.place(layer.id, 'terms').relative_to(root)) for layer in layout.ordered()}
    plans = str(layout.doc('plans').relative_to(root)) + '/'
    for f, how in live_files(layout, files).items():
        raw = (root / f).read_bytes()
        if how == 'notes' and b'"_' not in raw:
            continue
        text = raw.decode('utf-8')
        if f in terms:
            text = LEGACY_NOTES.sub(lambda m: '\n' * m.group(0).count('\n'), text)
        if how == 'tests':
            # Parsing a test for its prose costs more than the rest of the
            # check, so only a test whose whole text, with no note exempt,
            # holds a problem token is parsed: its prose can hold no other.
            if any(kind in TEST_KINDS for _, kind, _ in problems_in(
                    text.replace(HISTORY_OPEN, ''), entries, bare_items=False)):
                for number, kind, token in problems_in(prose(text), entries, bare_items=False):
                    if kind in TEST_KINDS:
                        problems.append(f'cites: {f}:{number} {kind} {token}')
            continue
        if how == 'notes':
            for at, line in notes(text):
                for _, kind, token in problems_in(line, entries):
                    problems.append(f'cites: {f}:{at} {kind} {token}')
            continue
        bare_items = how != 'code' and not f.startswith(plans)
        for number, kind, token in problems_in(text, entries, digest=f == digest,
                                               log=log_of.get(f), bare_items=bare_items):
            problems.append(f'cites: {f}:{number} {kind} {token}')
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    layout = tree()
    problems = check(layout, tracked(str(layout.root)))
    for problem in problems:
        print(problem)
    print(f'cites: {len(problems)} problems')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
