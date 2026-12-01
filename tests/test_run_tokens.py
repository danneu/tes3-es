"""tools/runs/tokens.py: what a run's agents spent, from the stored transcripts."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
from typing import Any
import unittest

from tools.runs import tokens


def message(mid: str, output: int = 5, model: str = 'claude-opus-5-5',
            **usage: Any) -> dict[str, Any]:
    return {'type': 'assistant', 'message': {
        'id': mid, 'model': model, 'content': [{'type': 'text', 'text': 'secret words'}],
        'usage': {'input_tokens': 2, 'cache_creation_input_tokens': 100,
                  'cache_read_input_tokens': 1000, 'output_tokens': output, **usage}}}


class TokensTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.session = Path(temporary.name)
        self.folder = self.session / 'subagents' / 'workflows' / 'wf_1'
        self.folder.mkdir(parents=True)
        self.journal = self.folder / 'journal.jsonl'

    def start(self, *agents: tuple[str, str, str]) -> None:
        """The journal: (agent id, phase, label) of each agent started."""
        events: list[dict[str, Any]] = [{'type': 'launched'}] + [
            {'type': 'started', 'agentId': agent, 'phase': phase, 'label': label}
            for agent, phase, label in agents]
        events.append({'type': 'result', 'agentId': 'a1', 'result': {}})
        self.journal.write_text(''.join(json.dumps(e) + '\n' for e in events), encoding='utf-8')

    def transcript(self, agent: str, *lines: dict[str, Any]) -> None:
        (self.folder / f'agent-{agent}.jsonl').write_text(
            ''.join(json.dumps(line) + '\n' for line in lines), encoding='utf-8')

    def record(self, chunks: list[str]) -> None:
        path = self.session / 'workflows' / 'wf_1.json'
        path.parent.mkdir()
        path.write_text(json.dumps({'args': {'chunks': chunks}, 'totalTokens': 99}),
                        encoding='utf-8')

    def test_a_message_counts_once_and_a_synthetic_one_nowhere(self) -> None:
        self.start(('a1', 'Rewrite', 'rewrite:0'))
        self.transcript('a1', {'type': 'user', 'message': {'content': 'words'}},
                        message('m1', 1), message('m1', 7), message('m2', 3),
                        message('m3', 9, '<synthetic>'))
        [row] = tokens.rows_of(self.journal)
        self.assertEqual((row.agents, row.turns), (1, 2))
        self.assertEqual(row.tokens, tokens.Tokens(4, 200, 0, 2000, 10))

    def test_a_row_per_phase_and_chunk_a_retry_one_more_agent(self) -> None:
        self.record(['tmp/batches/x.000.json', 'tmp/batches/x.001.json'])
        self.start(('a1', 'Rewrite', 'rewrite:0'), ('a2', 'Rewrite', 'rewrite:1'),
                   ('a3', 'Verify', 'verify:1'), ('a4', 'Verify', 'verify:1'))
        for number in (1, 2, 3, 4):
            self.transcript(f'a{number}', message(f'm{number}'))
        rows = tokens.rows_of(self.journal)
        self.assertEqual([(r.phase, r.chunk, r.agents, r.turns) for r in rows],
                         [('Rewrite', 'x.000.json', 1, 1), ('Rewrite', 'x.001.json', 1, 1),
                          ('Verify', 'x.001.json', 2, 2)])
        self.assertEqual(tokens.totals(rows)[1],
                         'Verify: 2 agents, 2 turns, input 4, cache write 200, '
                         'cache read 2000, output 10')

    def test_a_workflow_with_no_record_keeps_the_label(self) -> None:
        self.start(('a1', 'Rewrite', 'rewrite:0'))
        self.transcript('a1', message('m1'))
        self.assertEqual([r.chunk for r in tokens.rows_of(self.journal)], ['rewrite:0'])

    def test_an_agent_with_no_transcript_is_an_agent_with_no_turn(self) -> None:
        self.start(('a1', 'Verify', 'verify:0'))
        [row] = tokens.rows_of(self.journal)
        self.assertEqual((row.agents, row.turns, row.model), (1, 0, ''))

    def test_a_cut_last_line_is_left_out(self) -> None:
        self.start(('a1', 'Verify', 'verify:0'))
        self.transcript('a1', message('m1'))
        with (self.folder / 'agent-a1.jsonl').open('a', encoding='utf-8') as stream:
            stream.write('{"type": "assis')
        self.assertEqual(tokens.rows_of(self.journal)[0].turns, 1)

    def test_each_class_is_priced_apart(self) -> None:
        self.start(('a1', 'Rewrite', 'rewrite:0'))
        self.transcript('a1', message('m1', 1_000_000, cache_creation_input_tokens=2_000_000,
                                      cache_creation={'ephemeral_1h_input_tokens': 1_000_000,
                                                      'ephemeral_5m_input_tokens': 1_000_000},
                                      cache_read_input_tokens=1_000_000,
                                      input_tokens=1_000_000))
        [row] = tokens.rows_of(self.journal)
        price = tokens.PRICES['claude-opus-5-5']
        cells = dict(zip(tokens.COLUMNS, row.cells()))
        self.assertEqual(cells['cache_write'], '2000000')
        self.assertEqual([float(cells[c]) for c in tokens.COLUMNS if c.startswith('usd_')],
                         [price.input, price.cache_write_5m + price.cache_write_1h,
                          price.cache_read, price.output])

    def test_a_model_or_a_speed_with_no_price_has_empty_prices(self) -> None:
        self.start(('a1', 'Rewrite', 'rewrite:0'), ('a2', 'Rewrite', 'rewrite:1'))
        self.transcript('a1', message('m1', model='claude-next'))
        self.transcript('a2', message('m2', speed='fast'))
        for row in tokens.rows_of(self.journal):
            cells = dict(zip(tokens.COLUMNS, row.cells()))
            self.assertEqual((cells['turns'], cells['usd_output']), ('1', ''))

    def test_the_file_holds_no_text(self) -> None:
        self.start(('a1', 'Rewrite', 'rewrite:0'))
        self.transcript('a1', message('m1'))
        out = self.session / 'x.tokens.tsv'
        tokens.write([self.journal], out)
        lines = out.read_text(encoding='utf-8').splitlines()
        self.assertEqual(lines[0].split('\t'), list(tokens.COLUMNS))
        self.assertTrue(all(len(line.split('\t')) == len(tokens.COLUMNS) for line in lines))
        self.assertNotIn('secret', '\n'.join(lines))


if __name__ == '__main__':
    unittest.main()
