"""A literal prefilter for a regex: substrings one of which every match holds.

A rule's regex then runs only on a text that holds one of its literals,
found with plain substring tests, which cost far less than trying the regex
at every position. The literals are read off the pattern's own parse tree,
so a pattern edit cannot leave them stale, and a text they reject cannot
match: a pattern with no usable literal gets None and always runs.

The tree comes from `re._parser`, the parser `re.compile` itself uses, so
the two cannot disagree on what a pattern means. It is private: the Python
pin is flake.nix, and an opcode this module does not know raises
ValueError at import of the rules rather than guessing
(tests/test_literals.py also pins the derivation by behavior).
"""

import re
import re._casefix
import re._constants as c
import re._parser
from typing import Any

# Python's re matches a character under IGNORECASE when its simple lowercase
# equals the pattern character's, or is one of `_casefix._EXTRA_CASES` of it
# (re/_compiler.py). `fold` maps both sides to one member of that class:
# str.lower is the simple lowercase but for U+0130, whose full lowercase has
# two characters; the extra cases go to the least of their class.
# tests/test_literals.py checks this against the engine on every code point.
_EXTRA = {lo: chr(min(lo, *others)) for lo, others in re._casefix._EXTRA_CASES.items()}
_EXTRA_TABLE = {lo: to for lo, to in _EXTRA.items() if chr(lo) != to}
_EXTRA_RX = re.compile("[" + "".join(map(chr, _EXTRA_TABLE)) + "]")


def fold(text: str) -> str:
    """`text` as the prefilter compares it: two characters IGNORECASE treats
    as equal fold to the same one, and the length stays the same."""
    if "İ" in text:
        text = text.replace("İ", "i")
    text = text.lower()
    if _EXTRA_RX.search(text):
        text = text.translate(_EXTRA_TABLE)
    return text


# A set of exact strings larger than this is not worth carrying.
MAX_EXACT = 64
# A class with more members than this is not expanded into literals.
MAX_CLASS = 8

Tree = Any  # an re._parser.SubPattern, or the list of one branch

ZERO_WIDTH = {c.AT, c.ASSERT, c.ASSERT_NOT}
REPEATS = {c.MAX_REPEAT, c.MIN_REPEAT, c.POSSESSIVE_REPEAT}
OPAQUE = {c.ANY, c.NOT_LITERAL, c.CATEGORY, c.GROUPREF, c.GROUPREF_EXISTS}


def _product(a: list[str] | None, b: list[str] | None) -> list[str] | None:
    if a is None or b is None or len(a) * len(b) > MAX_EXACT:
        return None
    return [x + y for x in a for y in b]


def _char(code: int, icase: bool) -> str:
    return fold(chr(code)) if icase else chr(code)


def _class(items: list[tuple[Any, Any]], icase: bool) -> list[str] | None:
    """The members of a class, when it is small and has no negation or
    category."""
    out: list[str] = []
    for op, av in items:
        if op is c.LITERAL:
            codes = [av]
        elif op is c.RANGE and av[1] - av[0] < MAX_CLASS:
            codes = list(range(av[0], av[1] + 1))
        elif op in (c.NEGATE, c.CATEGORY, c.RANGE):
            return None
        else:
            raise ValueError(f"unknown class item {op}")
        out.extend(s for s in (_char(code, icase) for code in codes) if s not in out)
    return out if len(out) <= MAX_CLASS else None


def _exact_item(op: Any, av: Any, icase: bool) -> list[str] | None:
    """Every string one parse item can match, when there are few."""
    if op is c.LITERAL:
        return [_char(av, icase)]
    if op is c.IN:
        return _class(av, icase)
    if op in ZERO_WIDTH:
        return [""]
    if op is c.SUBPATTERN:
        return _exact(av[3], _flags(av, icase))
    if op is c.ATOMIC_GROUP:
        return _exact(av, icase)
    if op is c.BRANCH:
        out: list[str] = []
        for branch in av[1]:
            e = _exact(branch, icase)
            if e is None:
                return None
            out.extend(e)
        return out if len(out) <= MAX_EXACT else None
    if op in REPEATS:
        low, high, sub = av
        if high > 3:
            return None
        e = _exact(sub, icase)
        out, cur = [], [""]
        for k in range(high + 1):
            if k >= low:
                out.extend(cur)
            cur = _product(cur, e)
            if cur is None:
                return None
        return out if len(out) <= MAX_EXACT else None
    if op in OPAQUE:
        return None
    raise ValueError(f"unknown regex opcode {op}")


def _exact(tree: Tree, icase: bool) -> list[str] | None:
    out: list[str] | None = [""]
    for op, av in tree:
        out = _product(out, _exact_item(op, av, icase))
        if out is None:
            return None
    return out


def _flags(av: Any, icase: bool) -> bool:
    """IGNORECASE inside a group with its own (?i) or (?-i)."""
    add, delete = av[1], av[2]
    return bool(add & c.SRE_FLAG_IGNORECASE) or (icase and not delete & c.SRE_FLAG_IGNORECASE)


def _score(lits: list[str] | None) -> int:
    """The length of the shortest literal: how much a hit of the set says."""
    return min(map(len, lits)) if lits else 0


def _better(a: list[str] | None, b: list[str] | None) -> list[str] | None:
    sa, sb = _score(a), _score(b)
    return b if sb > sa or (sb == sa and sb > 0 and len(b or ()) < len(a or ())) else a


def _required_item(op: Any, av: Any, icase: bool) -> list[str] | None:
    if op is c.SUBPATTERN:
        return _required(av[3], _flags(av, icase))
    if op is c.ATOMIC_GROUP:
        return _required(av, icase)
    if op in REPEATS:
        return _required(av[2], icase) if av[0] >= 1 else None
    if op is c.BRANCH:
        out: list[str] = []
        for branch in av[1]:
            r = _required(branch, icase)
            if not _score(r):
                return None
            out.extend(r or ())
        return out
    _exact_item(op, av, icase)  # raises on an unknown opcode
    return None


def _required(tree: Tree, icase: bool) -> list[str] | None:
    """Literals one of which every match of `tree` holds, or None."""
    exact = _exact(tree, icase)
    if _score(exact):
        return exact
    best: list[str] | None = None
    run: list[str] = [""]
    for op, av in tree:
        e = _exact_item(op, av, icase)
        joined = _product(run, e)
        if joined is not None:
            run = joined
            continue
        best = _better(_better(best, run), _required_item(op, av, icase))
        run = e if e is not None else [""]
    return _better(best, run)


KNOWN = ZERO_WIDTH | REPEATS | OPAQUE | {c.LITERAL, c.IN, c.SUBPATTERN, c.ATOMIC_GROUP,
                                          c.BRANCH}


def _validate(tree: Tree) -> None:
    """Raise ValueError on any opcode this module does not know, anywhere in
    the tree, so a change to `re._parser` fails loudly."""
    for op, av in tree:
        if op not in KNOWN:
            raise ValueError(f"unknown regex opcode {op}")
        if op is c.SUBPATTERN:
            _validate(av[3])
        elif op is c.ATOMIC_GROUP:
            _validate(av)
        elif op in REPEATS:
            _validate(av[2])
        elif op in (c.ASSERT, c.ASSERT_NOT):
            _validate(av[1])
        elif op is c.BRANCH:
            for branch in av[1]:
                _validate(branch)
        elif op is c.GROUPREF_EXISTS:
            _validate(av[1])
            if av[2] is not None:
                _validate(av[2])


def required(pattern: str, flags: int = 0) -> tuple[str, ...] | None:
    """Folded literals one of which every match of `pattern` holds, or None
    when the pattern has none (the rule must then always run). Under
    IGNORECASE they compare against `fold(text)`, else against the text."""
    tree = re._parser.parse(pattern, flags)
    icase = bool(tree.state.flags & re.IGNORECASE)
    _validate(tree)
    if tree.state.flags & re.LOCALE:
        return None
    lits = _required(tree, icase)
    if not _score(lits):
        return None
    # A literal that holds another adds nothing: the shorter one passes first.
    keep = [lit for i, lit in enumerate(lits or ())
            if not any(o in lit and (len(o) < len(lit) or j < i)
                       for j, o in enumerate(lits or ()) if j != i)]
    return tuple(keep)


class Rule:
    """A compiled regex behind its prefilter: `may_match` is False only for a
    text the regex cannot match."""

    __slots__ = ("rx", "lits", "icase", "_one", "_any")

    def __init__(self, rx: re.Pattern[str]) -> None:
        self.rx = rx
        self.lits = required(rx.pattern, rx.flags)
        self.icase = bool(rx.flags & re.IGNORECASE)
        # One literal is a plain substring test; several are one search for
        # their alternation, which is a C loop rather than a Python one.
        self._one = self.lits[0] if self.lits and len(self.lits) == 1 else None
        self._any = (re.compile("|".join(map(re.escape, self.lits)))
                     if self.lits and len(self.lits) > 1 else None)

    def may_match(self, text: str, folded: str) -> bool:
        """`folded` is `fold(text)`, computed once per text by the caller."""
        haystack = folded if self.icase else text
        if self._one is not None:
            return self._one in haystack
        if self._any is not None:
            return self._any.search(haystack) is not None
        return True
