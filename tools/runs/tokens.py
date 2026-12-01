"""What a batch run spent, in tokens by class, from its stored transcripts.

    python3 -m tools.runs.tokens <journal.jsonl> [...] [--out FILE]

Claude Code keeps each workflow of a session in `subagents/workflows/<id>/`:
`journal.jsonl` names each agent's phase and label (`rewrite:3`, the chunk's
place in the workflow's list of chunks), and `agent-<id>.jsonl` holds each
message with its `usage`. `just run finish` writes the run's record to
tmp/runs/<name>.tokens.tsv (tools/runs/run_loop.py#finish).

One row per workflow, phase, chunk and model: the agents (a retry is one
more), the turns, and the tokens of each class, with the price of each class
apart in US dollars (`PRICES`; empty for a model it lacks). A message spans
several transcript lines that repeat its usage, so it counts once, by its id;
a synthetic message, which no model answered, counts nowhere. Only numbers
and names are read out; no text is stored.

A workflow's own `totalTokens` measures something else. Never add it to these
counts or compare the two.
"""
from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import dataclass, field, fields
import json
from pathlib import Path
import sys
from typing import Any

JsonObject = dict[str, Any]


@dataclass(frozen=True)
class Price:
    """US dollars per million tokens, at standard speed."""
    input: float
    cache_write_5m: float
    cache_write_1h: float
    cache_read: float
    output: float


# Anthropic's first-party prices as of 2026-11-03
# (https://platform.claude.com/docs/en/about-claude/pricing). A cache write
# costs 1.25 times the input for the 5-minute life and twice for the hour's.
PRICES: dict[str, Price] = {
    'claude-opus-5-5': Price(4.0, 5.0, 8.0, 0.2, 20.0),
    'claude-sonnet-5-5': Price(2.0, 2.5, 4.0, 0.1, 10.0),
}


@dataclass
class Tokens:
    """The tokens of some messages, by the classes that are priced apart."""
    input: int = 0
    cache_write_5m: int = 0
    cache_write_1h: int = 0
    cache_read: int = 0
    output: int = 0

    def add(self, other: Tokens) -> None:
        for item in fields(Tokens):
            setattr(self, item.name, getattr(self, item.name) + getattr(other, item.name))


def tokens_of(usage: JsonObject) -> Tokens:
    """One message's tokens. A write the usage does not split by life is a
    5-minute one, the default."""
    written = int(usage.get('cache_creation_input_tokens') or 0)
    split = usage.get('cache_creation') or {}
    hour = int(split.get('ephemeral_1h_input_tokens') or 0)
    return Tokens(int(usage.get('input_tokens') or 0), written - hour, hour,
                  int(usage.get('cache_read_input_tokens') or 0),
                  int(usage.get('output_tokens') or 0))


def lines_of(path: Path) -> list[JsonObject]:
    """A JSONL file's objects; a line that is no JSON, as a killed agent's
    last one may be, is left out."""
    out: list[JsonObject] = []
    for line in path.read_text(encoding='utf-8').splitlines():
        try:
            found: Any = json.loads(line)
        except ValueError:
            continue
        if isinstance(found, dict):
            out.append(found)
    return out


def messages_of(transcript: Path) -> list[tuple[str, Tokens]]:
    """(model, tokens) of each message a model answered, once per message
    id: the last line of a message holds its final usage."""
    found: dict[str, tuple[str, Tokens]] = {}
    for line in lines_of(transcript):
        message = line.get('message')
        if line.get('type') != 'assistant' or not isinstance(message, dict):
            continue
        usage, model = message.get('usage'), str(message.get('model') or '')
        if not isinstance(usage, dict) or model.startswith('<'):
            continue
        if (usage.get('speed') or 'standard') != 'standard':
            model += f' ({usage["speed"]})'     # priced otherwise
        found[str(message.get('id'))] = (model, tokens_of(usage))
    return list(found.values())


def chunk_names(journal: Path) -> list[str]:
    """The chunks of a journal's workflow, in the order its labels count
    them; nothing when the session kept no record of the workflow."""
    folder = journal.parent
    try:
        record: Any = json.loads((folder.parents[2] / 'workflows' / f'{folder.name}.json')
                                 .read_text(encoding='utf-8'))
        args: Any = record.get('args')
        args = json.loads(args) if isinstance(args, str) else args
        return [str(chunk) for chunk in args.get('chunks') or []]
    except (OSError, ValueError, AttributeError):
        return []


@dataclass
class Row:
    """What one model spent on one chunk in one phase of one workflow."""
    workflow: str
    phase: str
    chunk: str
    model: str
    agents: int = 0
    turns: int = 0
    tokens: Tokens = field(default_factory=Tokens)

    def cells(self) -> list[str]:
        t, price = self.tokens, PRICES.get(self.model)
        counts = [self.agents, self.turns, t.input, t.cache_write_5m + t.cache_write_1h,
                  t.cache_read, t.output]
        usd = [] if price is None else [
            t.input * price.input,
            t.cache_write_5m * price.cache_write_5m + t.cache_write_1h * price.cache_write_1h,
            t.cache_read * price.cache_read, t.output * price.output]
        return ([self.workflow, self.phase, self.chunk, self.model]
                + [str(n) for n in counts]
                + ([f'{n / 1e6:.4f}' for n in usd] or [''] * 4))


COLUMNS: tuple[str, ...] = (
    'workflow', 'phase', 'chunk', 'model', 'agents', 'turns', 'input', 'cache_write',
    'cache_read', 'output', 'usd_input', 'usd_cache_write', 'usd_cache_read', 'usd_output')


def rows_of(journal: Path) -> list[Row]:
    """One workflow's rows, in the order its agents started. An agent whose
    transcript is gone counts as an agent with no turn."""
    chunks = chunk_names(journal)
    found: dict[tuple[str, str, str], Row] = {}
    for event in lines_of(journal):
        if event.get('type') != 'started' or not event.get('agentId'):
            continue
        label = str(event.get('label') or '')
        number = label.rpartition(':')[2]
        chunk = (Path(chunks[int(number)]).name if number.isdecimal() and int(number) < len(chunks)
                 else label)
        phase = str(event.get('phase') or label.partition(':')[0])
        path = journal.parent / f'agent-{event["agentId"]}.jsonl'
        spent = messages_of(path) if path.is_file() else []
        for model in dict.fromkeys(name for name, _t in spent) or ['']:
            row = found.setdefault((phase, chunk, model),
                                   Row(journal.parent.name, phase, chunk, model))
            row.agents += 1
            for name, tokens in spent:
                if name == model:
                    row.turns += 1
                    row.tokens.add(tokens)
    return list(found.values())


def tsv(rows: Sequence[Row]) -> str:
    return '\n'.join(['\t'.join(COLUMNS)] + ['\t'.join(row.cells()) for row in rows]) + '\n'


def totals(rows: Sequence[Row]) -> list[str]:
    """One line per phase, the classes apart: there is no sum of them."""
    phases: dict[str, Row] = {}
    for row in rows:
        total = phases.setdefault(row.phase, Row('', row.phase, '', ''))
        total.agents += row.agents
        total.turns += row.turns
        total.tokens.add(row.tokens)
    return [f'{name}: {r.agents} agents, {r.turns} turns, input {r.tokens.input}, cache write '
            f'{r.tokens.cache_write_5m + r.tokens.cache_write_1h}, cache read '
            f'{r.tokens.cache_read}, output {r.tokens.output}' for name, r in phases.items()]


def write(journals: Sequence[Path], out: Path) -> list[str]:
    """The TSV of the journals' workflows, and its `totals`."""
    rows = [row for journal in journals for row in rows_of(journal)]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(tsv(rows), encoding='utf-8')
    return totals(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('journals', nargs='+', type=Path, help="workflows' journal.jsonl")
    parser.add_argument('--out', type=Path, help='the TSV to write (default: stdout)')
    args = parser.parse_args(argv)
    if args.out:
        print('\n'.join(write(args.journals, args.out)))
    else:
        sys.stdout.write(tsv([row for journal in args.journals for row in rows_of(journal)]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
