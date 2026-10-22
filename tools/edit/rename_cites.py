"""Rewrite entry headings and cites to the tokens of plan/261022-1259/D3.

<!-- history-note -->
One pass over the live files tools/checks/cites.py#live_files lists, minus
the generated term index (`just term-index` rewrites it):
- a log heading `## 417. Title` becomes `## DEC-0417. Title` in
  docs/DECISIONS.md and `## TOOL-0325. Title` in docs/TOOLING.md;
- `DECISIONS 417`, `DECISIONS 399(3)`, `TOOLING 325` and their lists
  (`DECISIONS 215, 333`, `25, 157 and 225`) and ranges (`152-159`, which
  expand to the entries the log has) become one token per number;
- `STATUS A385` and a bare run id `A385` (two or three digits, not inside a
  path) become `RUN-A385`;
- in the digest, `D417` and `T325` become `DEC-0417` and `TOOL-0325`;
- in docs and data, a bare number after an entry verb (amends, extends,
  supersedes, superseded by, corrects, replaces, entry) and a bare sub-item
  `390(6)` become the token of the one log that heads that number;
- a term row's `decision_refs` and `historical_decision_refs` numbers become
  `DEC-` tokens; its `legacy_notes` quote the frozen legacy ledger and are
  left as they are.
A bare number is rewritten only when exactly one log heads it; a cite whose
number no log of its spelling heads is left as it is and reported, and so is
a list that stops before a number. Text inside the history-note markers is
left alone, so a second run changes nothing.
<!-- /history-note -->

`--dry-run` prints the counts per file and spelling and the cites left as
they are, and writes nothing.
"""
from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import sys
from typing import Any

# The bare spellings come from the gate, so it fails exactly what this
# rewrites.
from tools.checks.cites import BARE_RUN, MARKED, SUB_ITEM, Kind, live_files
from tools.checks.doc_paths import tracked
from tools.layout import Tree, tree

OLD_HEADING = re.compile(r'^## (\d+)\. ', re.MULTILINE)
NEW_HEADING = re.compile(r'^## (DEC|TOOL)-(\d{4})\. ', re.MULTILINE)
# A gap between words: spaces, or a line break with the comment marker of
# the next line.
G1 = r'(?:[ \t]+|[ \t]*\n[ \t]*(?:(?:#|//|\*)[ \t]*)?)'
G0 = r'(?:' + G1 + r')?'
NUM = r'\d{1,3}(?!\d)'
ITEM = rf'{NUM}(?:\s*[-–]\s*{NUM}|\(\d{{1,2}}\))?'
# What may follow a list item that is not the list's last word.
END = r'(?=[ \t]*(?:$|[),;.:\]\t\'"`*]|and\b|\(|\n))'
# A number followed by what it counts is a count, not an entry
# ("25 and 32 characters", "corrects 25 records").
# Words that are also verbs after a cite ("379 record it", "153 names")
# are left out.
COUNTED = (r'characters?|chars?|records|lines?|words?|entries|rows?|units?|items?|'
           r'pairs?|files?|times|chunks?|percent|ids?|copies|twins?|hits?|batches|'
           r'tests?|topics?|books?|cells?|infos?|fields?|errors?|problems?|candidates?|'
           r'clips?|speakers?|letters?|syllables?|commits?|sentences?|cases?|more|of|out|'
           r'in all|per|new|old|other')
NOT_COUNT = rf'(?![ \t]*%)(?![ \t]+(?:{COUNTED})\b)'
# After " and " a number is the list's unless it counts something; after a
# comma only where no word follows it ("25, 32 characters" is a count).
CONT = rf'(?:,{G0}(?:and{G1})?{ITEM}{END}|{G1}and{G1}{ITEM}{NOT_COUNT})'
LIST = rf'{ITEM}(?:{CONT})*'
# After an entry verb even the first number may be a count.
VERB_LIST = rf'{ITEM}{NOT_COUNT}(?:{CONT})*'
ONE = re.compile(rf'({NUM})(?:\s*[-–]\s*({NUM})|(\(\d{{1,2}}\)))?')
# The closing marks and space after a cite, which move up with it when the
# retired word ended a line.
TAIL = r'(?P<tail>[)\]]*[.,;:]?[ \t]*)'
EXPLICIT = re.compile(rf'(?P<pre>[ \t]*)\b(?P<log>DECISIONS|TOOLING)(?P<gap>{G1})(?P<list>{LIST}){TAIL}',
                      re.MULTILINE)
# A list that went on past where the rewrite stopped.
MORE = re.compile(rf'(?:,{G0}|{G1}and{G1})\d')
RUN_ITEM = r'A\d+(?:[-–]A\d+)?'
STATUS = re.compile(rf'(?P<pre>[ \t]*)\bSTATUS(?P<gap>{G1})'
                    rf'(?P<list>{RUN_ITEM}(?:(?:,{G0}|{G1}and{G1}){RUN_ITEM})*)(?![\w/]){TAIL}')
DIGEST = re.compile(r'(?<![\w/-])([DT])(\d{1,3})(?![\w-])')
VERBS = (r'amends|amended by|amending|extends|extended by|supersedes|superseded by|'
         r'superseding|corrects|corrected by|replaces|replaced by|reverses|entry|entries')
KEYWORD = re.compile(rf'(?P<kw>\b(?i:{VERBS}))(?P<gap>{G1})(?P<list>{VERB_LIST})')
# The run token's prefix; a run id follows it.
RUN = 'RUN-'
REF_KEYS: frozenset[str] = frozenset({'decision_refs', 'historical_decision_refs'})
# Term row keys that quote the frozen legacy ledger verbatim
# (tests/test_legacy_ledger.py), and so keep their old spellings.
QUOTE_KEYS: frozenset[str] = frozenset({'legacy_notes'})

# The spellings a mode rewrites, by mode.
MODES: dict[str, tuple[str, ...]] = {
    'log': ('heading', 'explicit', 'status', 'keyword', 'sub-item', 'bare run'),
    'digest': ('explicit', 'status', 'digest', 'keyword', 'sub-item', 'bare run'),
    'doc': ('explicit', 'status', 'keyword', 'sub-item', 'bare run'),
    'plan': ('explicit', 'status', 'bare run'),
    'data': ('explicit', 'status', 'keyword', 'sub-item', 'bare run'),
    'code': ('explicit', 'status', 'bare run'),
}


@dataclass(frozen=True)
class Logs:
    """Which log heads each entry number; the two logs share one sequence,
    but a few numbers head an entry in both."""
    owners: dict[int, frozenset[Kind]]

    @classmethod
    def parse(cls, decisions: str, tooling: str) -> Logs:
        owners: dict[int, set[Kind]] = {}
        for kind, text in (('DEC', decisions), ('TOOL', tooling)):
            numbers = [int(n) for n in OLD_HEADING.findall(text)]
            numbers += [int(n) for _, n in NEW_HEADING.findall(text)]
            for n in numbers:
                owners.setdefault(n, set()).add(kind)  # type: ignore[arg-type]
        return cls({n: frozenset(kinds) for n, kinds in owners.items()})

    def has(self, kind: Kind, n: int) -> bool:
        return kind in self.owners.get(n, frozenset())

    def unique(self, n: int) -> Kind | None:
        kinds = self.owners.get(n, frozenset())
        return next(iter(kinds)) if len(kinds) == 1 else None


def token(kind: Kind, n: int, sub: str = '') -> str:
    return f'{kind}-{n:04d}{sub}'


@dataclass
class Report:
    """What one pass rewrote, per file and spelling, and what it left."""
    counts: Counter[tuple[str, str]] = field(default_factory=Counter)
    left: list[str] = field(default_factory=list)
    moved: list[str] = field(default_factory=list)


def items(text: str, resolve: Callable[[int], Kind | None]) -> str | None:
    """`text` (a list of numbers, sub-items and ranges) with each number a
    token, or None when a number resolves to no log. A range expands to
    the numbers in it that resolve; both its ends must."""
    failed = False

    def one(m: re.Match[str]) -> str:
        nonlocal failed
        start = int(m.group(1))
        stop = int(m.group(2)) if m.group(2) else start
        ends = (resolve(start), resolve(stop))
        if None in ends or stop < start:
            failed = True
            return m.group(0)
        found = [(kind, n) for n in range(start, stop + 1) if (kind := resolve(n))]
        return ', '.join(token(kind, n, m.group(3) or '') for kind, n in found)

    out = ONE.sub(one, text)
    return None if failed else out


def joined(m: re.Match[str], body: str) -> str:
    """The rewritten cite in place of the match. When the retired word ended
    a line, the cite and its closing marks take the word's place there, and
    the rest of the next line keeps its comment marker."""
    gap, tail = m.group('gap'), m.group('tail')
    rest = m.string[m.end():m.end() + 1]
    if '\n' not in gap:
        return m.group('pre') + body + tail
    if rest in ('', '\n'):
        return m.group('pre') + body + tail.rstrip(' \t')
    return m.group('pre') + body + tail.rstrip(' \t') + gap[gap.index('\n'):]


def rewrite(text: str, logs: Logs, mode: str, log: Kind | None = None,
            where: str = '', report: Report | None = None) -> str:
    """`text` with every cite of `mode`'s spellings rewritten; history-note
    blocks are left as they are."""
    report = report if report is not None else Report()
    spellings = MODES[mode]
    out: list[str] = []
    last = 0
    for m in MARKED.finditer(text):
        out.append(_segment(text[last:m.start()], logs, spellings, log, where, report))
        out.append(m.group(0))
        last = m.end()
    out.append(_segment(text[last:], logs, spellings, log, where, report))
    return ''.join(out)


def _segment(text: str, logs: Logs, spellings: tuple[str, ...], log: Kind | None,
             where: str, report: Report) -> str:
    def count(spelling: str) -> None:
        report.counts[(where, spelling)] += 1

    def leave(m: re.Match[str], why: str) -> str:
        line = text.count('\n', 0, m.start()) + 1
        report.left.append(f'{where}:{line}: {why}: {" ".join(m.group(0).split())!r}')
        return m.group(0)

    def stopped(m: re.Match[str]) -> None:
        end = m.end('list')
        if MORE.match(text, end):
            line = text.count('\n', 0, m.start()) + 1
            tail = text[end:end + 24].split('\n')[0]
            report.left.append(f'{where}:{line}: list stops: '
                               f'{" ".join(m.group(0).split())!r} then {tail!r}')

    if 'heading' in spellings and log is not None:
        def heading(m: re.Match[str]) -> str:
            count('heading')
            return f'## {token(log, int(m.group(1)))}. '
        text = OLD_HEADING.sub(heading, text)

    if 'explicit' in spellings:
        def explicit(m: re.Match[str]) -> str:
            kind: Kind = 'DEC' if m.group('log') == 'DECISIONS' else 'TOOL'
            moved: list[int] = []

            def resolve(n: int) -> Kind | None:
                # An entry the other log heads alone moved there after
                # the cite was written (TOOLING took DECISIONS' tool entries).
                if logs.has(kind, n):
                    return kind
                other = logs.unique(n)
                if other is not None:
                    moved.append(n)
                return other

            body = items(m.group('list'), resolve)
            if body is None:
                return leave(m, 'no entry')
            if moved:
                line = text.count('\n', 0, m.start()) + 1
                report.moved.append(f'{where}:{line}: {" ".join(m.group(0).split())!r} '
                                    f'-> {" ".join(body.split())!r}')
            stopped(m)
            count(m.group('log'))
            return joined(m, body)
        text = EXPLICIT.sub(explicit, text)

    if 'status' in spellings:
        def status(m: re.Match[str]) -> str:
            count('STATUS A')
            body = re.sub(r'A(\d+)(?:[-–]A(\d+))?', runs, m.group('list'))
            return joined(m, body)
        text = STATUS.sub(status, text)

    if 'digest' in spellings:
        def digest(m: re.Match[str]) -> str:
            kind: Kind = 'DEC' if m.group(1) == 'D' else 'TOOL'
            n = int(m.group(2))
            if not logs.has(kind, n):
                return leave(m, f'no {kind} entry')
            count('D/T')
            return token(kind, n)
        text = DIGEST.sub(digest, text)

    if 'keyword' in spellings:
        def keyword(m: re.Match[str]) -> str:
            body = items(m.group('list'), logs.unique)
            if body is None:
                return leave(m, 'no single log heads it')
            stopped(m)
            count('keyword')
            return m.group('kw') + m.group('gap') + body
        text = KEYWORD.sub(keyword, text)

    if 'sub-item' in spellings:
        def sub_item(m: re.Match[str]) -> str:
            kind = logs.unique(int(m.group(1)))
            if kind is None:
                return leave(m, 'no single log heads it')
            count('sub-item')
            return token(kind, int(m.group(1)), m.group(2))
        text = SUB_ITEM.sub(sub_item, text)

    if 'bare run' in spellings:
        def bare(m: re.Match[str]) -> str:
            count('bare run')
            return runs(m)
        text = BARE_RUN.sub(bare, text)
    return text


def runs(m: re.Match[str]) -> str:
    """A run id as its token; a range of run ids as each run it spans."""
    start = int(m.group(1))
    stop = int(m.group(2)) if m.group(2) else start
    return ', '.join(f'{RUN}A{n}' for n in range(start, max(start, stop) + 1))


def rewrite_terms(text: str, logs: Logs, where: str, report: Report) -> str:
    """A term collection with its strings rewritten as data and its decision
    numbers as `DEC-` tokens, dumped the way the store writes it."""
    def walk(value: Any, key: str = '') -> Any:
        if isinstance(value, dict):
            return {k: v if k in QUOTE_KEYS else walk(v, k) for k, v in value.items()}
        if isinstance(value, list):
            if key in REF_KEYS:
                refs: list[str] = []
                for ref in value:
                    if isinstance(ref, int):
                        report.counts[(where, 'term ref')] += 1
                        refs.append(token('DEC', ref))
                    else:
                        refs.append(ref)
                return refs
            return [walk(v) for v in value]
        if isinstance(value, str):
            return rewrite(value, logs, 'data', where=where, report=report)
        return value

    data = walk(json.loads(text))
    return json.dumps(data, ensure_ascii=False, indent=2) + '\n'


def mode_of(layout: Tree, path: str, how: str) -> tuple[str, Kind | None]:
    """The rewrite mode of a live file, and the log it is, if one."""
    root = layout.root

    def rel(name: str) -> str:
        return str(layout.doc(name).relative_to(root))

    if path == rel('decisions'):
        return 'log', 'DEC'
    if path == rel('tooling'):
        return 'log', 'TOOL'
    if path == rel('digest'):
        return 'digest', None
    if how == 'doc':
        return ('plan' if path.startswith(rel('plans') + '/') else 'doc'), None
    if how in ('data', 'notes'):
        return 'data', None
    return 'code', None


def run(layout: Tree, files: list[str], write: bool,
        read: Callable[[Path], bytes] = Path.read_bytes) -> Report:
    """Rewrite (or, without `write`, only count) every live file, each as
    `read` gives it."""
    root = layout.root
    logs = Logs.parse(layout.doc('decisions').read_text(encoding='utf-8'),
                      layout.doc('tooling').read_text(encoding='utf-8'))
    report = Report()
    index = {str(layout.place(layer.id, 'term-index').relative_to(root))
             for layer in layout.ordered()}
    terms = {str(layout.place(layer.id, 'terms').relative_to(root))
             for layer in layout.ordered()}
    for path, how in live_files(layout, files).items():
        if path in index:
            continue
        full = root / path
        raw = read(full)
        if how == 'notes' and b'"_' not in raw:
            continue
        text = raw.decode('utf-8')
        mode, log = mode_of(layout, path, how)
        if path in terms:
            new = rewrite_terms(text, logs, path, report)
        elif how == 'notes':
            new = '\n'.join(rewrite(line, logs, mode, where=path, report=report)
                            if line.lstrip().startswith('"_') else line
                            for line in text.split('\n'))
        else:
            new = rewrite(text, logs, mode, log, path, report)
        if write and new != text:
            full.write_text(new, encoding='utf-8')
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--dry-run', action='store_true', help='count, write nothing')
    args = parser.parse_args(argv)
    layout = tree()
    report = run(layout, tracked(str(layout.root)), write=not args.dry_run)
    for (path, spelling), n in sorted(report.counts.items()):
        print(f'{path}\t{spelling}\t{n}')
    for moved in report.moved:
        print(f'moved: {moved}')
    for left in report.left:
        print(f'left: {left}')
    total = sum(report.counts.values())
    print(f'rename-cites: {total} rewritten, {len(report.left)} left'
          + (' (dry run)' if args.dry_run else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
