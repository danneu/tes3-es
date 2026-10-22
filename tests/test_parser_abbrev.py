"""Parsers whose options share a prefix refuse abbreviations (README.md#workflow).

With abbreviations on, argparse reads an unknown option as any longer option
it begins, so `--ids` given to a parser that has only `--ids-file` names the
file. A parser whose long options share a prefix sets `allow_abbrev=False`.
The test reads every tool's source: it finds each `ArgumentParser(...)` and
`add_parser(...)` call bound to a name, gathers the long options added to
that name, and fails a parser with two options that share a prefix and no
`allow_abbrev=False`.
"""
from __future__ import annotations

import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent


def shared_prefix(options: list[str]) -> tuple[str, str] | None:
    """Two long options where one begins the other, or None."""
    names = sorted(set(options))
    for short in names:
        for long in names:
            if long != short and long.startswith(short):
                return short, long
    return None


def option_strings(call: ast.Call) -> list[str]:
    return [arg.value for arg in call.args
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str)
            and arg.value.startswith('--')]


def abbrev_off(call: ast.Call) -> bool:
    return any(word.arg == 'allow_abbrev' and isinstance(word.value, ast.Constant)
               and word.value.value is False for word in call.keywords)


def is_parser(call: ast.Call) -> bool:
    func = call.func
    name = func.attr if isinstance(func, ast.Attribute) else getattr(func, 'id', '')
    return name in ('ArgumentParser', 'add_parser')


def problems(source: str, label: str) -> list[str]:
    """Each parser in one module's source that leaves abbreviations on
    although two of its options share a prefix."""
    tree = ast.parse(source)
    parsers: dict[str, ast.Call] = {}
    options: dict[str, list[str]] = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                and is_parser(node.value)):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    parsers[target.id] = node.value
                    options.setdefault(target.id, [])
    # A loop over parser names (`for sub in (one, two):`) adds to each.
    aliases: dict[str, list[str]] = {}
    for node in ast.walk(tree):
        if (isinstance(node, ast.For) and isinstance(node.target, ast.Name)
                and isinstance(node.iter, (ast.Tuple, ast.List))):
            names = [item.id for item in node.iter.elts
                     if isinstance(item, ast.Name) and item.id in options]
            if names:
                aliases[node.target.id] = names
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == 'add_argument'
                and isinstance(node.func.value, ast.Name)):
            name = node.func.value.id
            for owner in aliases.get(name, [name] if name in options else []):
                options[owner].extend(option_strings(node))
    found: list[str] = []
    for name, call in parsers.items():
        pair = shared_prefix(options[name])
        if pair and not abbrev_off(call):
            found.append(f'{label}: parser {name} has {pair[0]} and {pair[1]}'
                         ' but leaves abbreviations on')
    return found


class ParserAbbrevTest(unittest.TestCase):
    def test_shared_prefix(self) -> None:
        self.assertEqual(shared_prefix(['--ids', '--ids-file']), ('--ids', '--ids-file'))
        self.assertEqual(shared_prefix(['--journal', '--journals-root']),
                         ('--journal', '--journals-root'))
        self.assertIsNone(shared_prefix(['--name', '--layer']))

    def test_flags_a_parser_left_open(self) -> None:
        source = ("import argparse\n"
                  "p = argparse.ArgumentParser()\n"
                  "p.add_argument('--ids')\n"
                  "p.add_argument('--ids-file')\n")
        self.assertEqual(len(problems(source, 'x.py')), 1)
        closed = source.replace('ArgumentParser()', 'ArgumentParser(allow_abbrev=False)')
        self.assertEqual(problems(closed, 'x.py'), [])

    def test_a_loop_adds_to_each_parser(self) -> None:
        source = ("one = commands.add_parser('one')\n"
                  "two = commands.add_parser('two', allow_abbrev=False)\n"
                  "for sub in (one, two):\n"
                  "    sub.add_argument('--ids')\n"
                  "    sub.add_argument('--ids-file')\n")
        self.assertEqual(problems(source, 'x.py'),
                         ['x.py: parser one has --ids and --ids-file'
                          ' but leaves abbreviations on'])

    def test_every_tool(self) -> None:
        found: list[str] = []
        for path in sorted((ROOT / 'tools').rglob('*.py')):
            found += problems(path.read_text(encoding='utf-8'),
                              path.relative_to(ROOT).as_posix())
        self.assertEqual(found, [])


if __name__ == '__main__':
    unittest.main()
