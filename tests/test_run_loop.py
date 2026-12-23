"""Behavioral coverage for the two halves of the pass 6 run loop."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
import subprocess
import sys
from pathlib import Path
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

from fixture_layers import isolated_git_env
from tools.layout import tree
from tools.mods.names import PRUNED
from tools.runs import run_loop as rl

ROOT_LAYER = tree().layer().id

DRY = 'batch apply: {} items would change, {} no-ops, 0 warnings, links.tsv -0 +0 rows (dry run)\n'
CHECK = ['python3', '-m', 'tools.checks.runner']
EACH = ['python3', '-m', 'tools.edit.batch', 'apply-each']
STRINGS = ['python3', '-m', 'tools.mods.strings']


class FakeRunner:
    """Records commands and answers each by its first matching rule."""

    def __init__(self) -> None:
        self.calls: list[list[str]] = []
        self.root = Path('.')
        self.dry: dict[str, rl.Proc] = {}
        self.apply_code: dict[str, int] = {}
        self.spell = rl.Proc(0, json.dumps(dict(unknown=[])), '')
        self.units = rl.Proc(0, '', '')
        self.plan = rl.Proc(0, 'unit TR_q: 0 planned, 3 done, 0 core, 0 refused\n'
                               'finished: 1 of 1 units\n', '')
        self.review: dict[bool, rl.Proc] = {}
        self.sync = rl.Proc(0, 'player-sex: synced, 0 refused\n', '')
        self.synced: list[str] = []
        self.written: list[str] = []
        # A dry run's process that dies after the files it names here.
        self.dies_after: str | None = None
        # A mod layer's apply writes the files no other touches together, so
        # a failing file need not stop the ones after it (tools/edit/batch.py#apply_all).
        self.keeps_going = False
        # A real apply's output by file, else one summary line.
        self.apply_out: dict[str, str] = {}

    def __call__(self, cmd: list[str]) -> rl.Proc:
        self.calls.append(cmd)
        if cmd[:3] == CHECK:
            return rl.Proc(0, 'checks: all passed\n', '')
        if cmd[:4] == STRINGS + ['plan']:
            return self.plan
        if cmd[0] == 'sh' or cmd[:3] == STRINGS:
            return self.units
        if cmd[0] == 'nix':
            return self.spell
        if cmd[:4] == ['python3', '-m', 'tools.checks.player_sex', 'sync']:
            self.synced = Path(self.root / cmd[cmd.index('--ids-file') + 1]).read_text(
                encoding='utf-8').splitlines()
            return self.sync
        if cmd[:4] == ['python3', '-m', 'tools.checks.player_sex_review', 'run']:
            dry = '--dry-run' in cmd
            return self.review.get(dry, rl.Proc(0, f'player-sex-review: dry={dry}\n', ''))
        assert cmd[:4] == EACH, cmd
        dry = '--dry-run' in cmd
        out, failed = '', False
        for verified in cmd[4:cmd.index('--layer')]:
            if dry:
                one = self.dry.get(verified, rl.Proc(0, DRY.format(1, 0), ''))
            else:
                code = self.apply_code.get(verified, 0)
                one = rl.Proc(code, self.apply_out.get(verified, 'batch apply: 1 records in 1 files\n'),
                              'boom\n' if code else '')
            out += (f'batch apply-each: begin {verified}\n{one.out}{one.err}'
                    f'batch apply-each: end {verified} exit {one.code}\n')
            failed = failed or one.code != 0
            if dry and verified == self.dies_after:
                return rl.Proc(1, out, 'Traceback: killed\n')
            if not dry:
                if one.code:
                    if self.keeps_going:
                        continue
                    break
                self.written.append(verified)
        return rl.Proc(1 if failed else 0, out, '')

    def reviews(self) -> list[list[str]]:
        return [c for c in self.calls if c[:3] == ['python3', '-m', 'tools.checks.player_sex_review']]

    def applied(self) -> list[str]:
        return self.written

    def applies(self, dry: bool) -> list[list[str]]:
        return [c for c in self.calls if c[:4] == EACH and ('--dry-run' in c) == dry]


class RunLoopTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        # `track` and run_loop's own `git ls-files` run git in the temporary
        # root: never through a hook's GIT_DIR or GIT_INDEX_FILE, nor the
        # user's config.
        env = patch.dict(os.environ, isolated_git_env(), clear=True)
        env.start()
        self.addCleanup(env.stop)
        for d in ('tmp/batches', 'tmp/runs', 'journals'):
            (self.root / d).mkdir(parents=True)
        self.runner = FakeRunner()
        self.runner.root = self.root
        self.chunks = ['tmp/batches/mw-mq-04.000.json', 'tmp/batches/mw-mq-05.000.json']
        for chunk in self.chunks:
            self.write(chunk, [dict(type='DialogueInfo', id='7', field='text', es='viejo',
                                    meta=dict(scope='core', topic='Tema'))])
        self.args = 'tmp/runs/mw-mq-4-5.args.json'
        self.write(self.args, dict(chunks=self.chunks, brief='docs/briefs/b.md', what='lines',
                                   writer='opus', run=dict(name='mw-mq-4-5',
                                                           units=['mw-mq-04', 'mw-mq-05'],
                                                           extracted=['mw-mq-04', 'mw-mq-05'])))

    def write(self, rel: str, data: Any) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

    def verified(self, chunk: str) -> str:
        rel = chunk.replace('.json', '.verified.json')
        self.write(rel, [dict(type='DialogueInfo', id='7', field='text', es_new='nuevo', note='')])
        return rel

    def journal(self, name: str, results: list[dict[str, Any]], mtime: int) -> Path:
        path = self.root / 'journals' / name / 'subagents/workflows/wf_1/journal.jsonl'
        path.parent.mkdir(parents=True)
        events = [dict(type='launched')] + [dict(type='result', key='k', result=r) for r in results]
        path.write_text(''.join(json.dumps(e) + '\n' for e in events), encoding='utf-8')
        os.utime(path, (mtime, mtime))
        return path

    def result(self, chunk: str, disputed: int = 0, absolute: bool = True) -> dict[str, Any]:
        rel = chunk.replace('.json', '.verified.json')
        return dict(verified=str(self.root / rel) if absolute else rel, accepted=3,
                    corrected=[dict(id='7', reason='r')],
                    disputed=[dict(id='7', es_writer='a', es_verifier='b', reason='taste')] * disputed,
                    dryrun='passed')

    def finish(self, *extra: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = rl.main(['finish', self.args, '--journals-root', str(self.root / 'journals'),
                            *extra], self.runner, self.root)
        return code, out.getvalue(), err.getvalue()

    def ready(self, disputed: int = 0) -> None:
        for chunk in self.chunks:
            self.verified(chunk)
        self.journal('s1', [self.result(c, disputed) for c in self.chunks], 100)

    # --- prepare ----------------------------------------------------------

    def track(self, rel: str) -> None:
        """Make the temporary root a repository that tracks `rel`."""
        (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.root / rel).write_text('brief\n', encoding='utf-8')
        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True)
        subprocess.run(['git', 'add', '--', rel], cwd=self.root, check=True)

    def test_parse_chunks_last_line_and_book_message(self) -> None:
        out = 'dedupe noise\n"tmp/batches/a.000.json","tmp/batches/b.001.json",\n'
        self.assertEqual(rl.parse_chunks(out), ['tmp/batches/a.000.json', 'tmp/batches/b.001.json'])
        self.assertEqual(rl.parse_chunks('no chunks: every unit in rows 1..3 is keep-listed\n'), [])
        self.assertEqual(rl.parse_chunks(''), [])
        self.assertEqual(rl.unit_of('tmp/batches/book-bk_a.b.000.json'), 'book-bk_a.b')

    def test_prepare_writes_workflow_args_with_run_block(self) -> None:
        (self.root / 'tmp/prose-plan-run.tsv').write_text(
            'unit\tx\nmw-mq-04\t1\nmw-mq-05\t2\nmw-mq-06\t3\n', encoding='utf-8')
        self.runner.units = rl.Proc(0, '"tmp/batches/mw-mq-04.000.json","tmp/batches/mw-mq-04.001.json",'
                                       '"tmp/batches/mw-mq-05.000.json",\n', '')
        self.track('docs/briefs/b.md')
        with redirect_stdout(io.StringIO()):
            code = rl.main(['prepare', 'mw-mq', '4', '6', '--brief', 'docs/briefs/b.md',
                            '--what', 'lines'], self.runner, self.root)
        self.assertEqual(code, 0)
        self.assertEqual(self.runner.calls,
                         [['sh', 'tools/runs/make_units.sh', 'mw-mq', '4', '6', '2', ROOT_LAYER]])
        data = json.loads((self.root / 'tmp/runs/mw-mq-4-6.args.json').read_text(encoding='utf-8'))
        self.assertEqual(data['writer'], 'opus')
        self.assertEqual(len(data['chunks']), 3)
        self.assertEqual(data['run'], dict(name='mw-mq-4-6', units=['mw-mq-04', 'mw-mq-05', 'mw-mq-06'],
                                           extracted=['mw-mq-04', 'mw-mq-05']))

    def plan_run(self, items: list[list[dict[str, Any]]], rows: list[tuple[str, str]],
                 last: str = '2', *options: str) -> tuple[int, str]:
        """Prepare a run by the unit plan whose `strings units` lists `rows`
        (record, English) of a selection of 2 chunks and writes a chunk of
        each part of `items`."""
        chunks = [f'tmp/batches/q.{n:03}.json' for n in range(len(items))]
        for chunk, part in zip(chunks, items):
            self.write(chunk, part)
        (self.root / 'tmp/batches/q.strings.tsv').write_text(
            '# record\tkey\tfield\tenglish\n'
            + ''.join(f'{r}\t{r}\ttext\t{e}\n' for r, e in rows), encoding='utf-8')
        self.runner.units = rl.Proc(0, f'strings: {len(rows)} selected in 2 chunks\n'
                                    + ''.join(f'"{c}",' for c in chunks) + '\n', '')
        self.track('docs/briefs/b.md')
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            code = rl.main(['prepare', 'q', '1', last, '--brief', 'docs/briefs/b.md',
                            '--what', 'lines', '--layer', 'tamriel-rebuilt', *options],
                           self.runner, self.root)
        return code, err.getvalue()

    @staticmethod
    def item(record: str, english: str) -> dict[str, Any]:
        return dict(type='DialogueInfo', id=record, field='text',
                    meta=dict(record=record, key=record, english=english))

    def test_prepare_selects_a_mod_layers_units_of_the_plan(self) -> None:
        code, err = self.plan_run([[self.item('a', 'A.')], [self.item('b', 'B.')]],
                                  [('a', 'A.'), ('b', 'B.')], '2', '--unit', 'TR_q',
                                  '--unit', 'Beds', '--part', 'topics')
        self.assertEqual(code, 0, err)
        self.assertEqual(self.runner.calls, [STRINGS + [
            'units', '--layer', 'tamriel-rebuilt', '--prefix', 'q', '--first', '1', '--last', '2',
            '--unit', 'TR_q', '--unit', 'Beds', '--part', 'topics']])
        data = json.loads((self.root / 'tmp/runs/q-1-2.args.json').read_text(encoding='utf-8'))
        self.assertEqual(data['run']['plan'], dict(units=['TR_q', 'Beds'], parts=['topics'],
                                                   whole=True))

    def test_prepare_lists_the_chunks_the_extract_answered_whole(self) -> None:
        """A chunk whose every item is `prewritten` (tools/mods/batch.py#copy_only)
        goes to no writer; a mixed one, or a plain one, does."""
        copied = dict(self.item('c', 'C.'), prewritten='prewritten: copies its male line')
        code, err = self.plan_run([[self.item('a', 'A.')], [copied, self.item('b', 'B.')],
                                   [copied]], [('a', 'A.'), ('b', 'B.'), ('c', 'C.')], '3')
        self.assertEqual(code, 0, err)
        data = json.loads((self.root / 'tmp/runs/q-1-3.args.json').read_text(encoding='utf-8'))
        self.assertEqual(data['prewritten'], ['tmp/batches/q.002.json'])

    def test_prepare_refuses_chunks_that_do_not_hold_the_selection_once(self) -> None:
        a, b = self.item('a', 'A.'), self.item('b', 'B.')
        for items, last, said in (
                ([[a, b], [b]], '2', "b text 'B.' is also in tmp/batches/q.000.json"),
                ([[a], [self.item('c', 'C.')]], '2', "c text 'C.' is no row of the selection"),
                ([[a]], '2', "b text 'B.': selected but in no chunk")):
            with self.subTest(said=said):
                code, err = self.plan_run(items, [('a', 'A.'), ('b', 'B.')], last,
                                          '--unit', 'TR_q')
                self.assertEqual(code, 1)
                self.assertIn(said, err)
        # A run of the first chunk alone need not hold the second's rows.
        code, err = self.plan_run([[a]], [('a', 'A.'), ('b', 'B.')], '1', '--unit', 'TR_q')
        self.assertEqual(code, 0, err)

    def test_prepare_books_uses_book_script_and_stops_on_failure(self) -> None:
        self.runner.units = rl.Proc(1, '', 'bad\n')
        self.track('b')
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code = rl.main(['prepare', 'book', '1', '24', '--brief', 'b', '--what', 'books'],
                           self.runner, self.root)
        self.assertEqual(code, 1)
        self.assertEqual(self.runner.calls,
                         [['sh', 'tools/runs/make_book_units.sh', '1', '24', ROOT_LAYER]])
        self.assertFalse((self.root / 'tmp/runs/book-1-24.args.json').exists())

    def test_prepare_refuses_an_untracked_brief(self) -> None:
        """plan/261020-0900/I6, PO5: a run's brief is tracked."""
        self.track('docs/briefs/b.md')
        (self.root / 'docs/briefs/new.md').write_text('brief\n', encoding='utf-8')
        for brief in ('docs/briefs/new.md', 'scratch/missing.md'):
            with self.subTest(brief=brief):
                err = io.StringIO()
                with redirect_stdout(io.StringIO()), redirect_stderr(err):
                    code = rl.main(['prepare', 'mw-mq', '4', '6', '--brief', brief,
                                    '--what', 'lines'], self.runner, self.root)
                self.assertEqual(code, 1)
                self.assertIn('not tracked', err.getvalue())
        self.assertEqual(self.runner.calls, [])

    # --- finish -----------------------------------------------------------

    def planned_finish(self, whole: bool, left: bool, *extra: str) -> tuple[int, str, str]:
        """Finish a run by the unit plan whose units are or are not left
        with strings that need Spanish."""
        data = json.loads((self.root / self.args).read_text(encoding='utf-8'))
        data['run']['plan'] = dict(units=['TR_q'], parts=[], whole=whole)
        self.write(self.args, data)
        if left:
            self.runner.plan = rl.Proc(1, 'unit TR_q: 2 planned, 1 done, 0 core, 0 refused\n'
                                          'finished: 0 of 1 units; still to translate: TR_q\n',
                                       '')
        self.ready()
        return self.finish('--apply', *extra)

    def test_finish_proves_the_units_of_a_run_by_the_plan(self) -> None:
        code, out, err = self.planned_finish(True, False)
        self.assertEqual(code, 0, err)
        self.assertIn(STRINGS + ['plan', '--layer', ROOT_LAYER, '--finished', '--unit', 'TR_q'],
                      self.runner.calls)
        # The proof reads the build the check set made.
        self.assertLess(next(i for i, c in enumerate(self.runner.calls) if c[:3] == CHECK),
                        self.runner.calls.index(STRINGS + ['plan', '--layer', ROOT_LAYER,
                                                           '--finished', '--unit', 'TR_q']))
        self.assertIn('finished: 1 of 1 units', out)

    def test_finish_fails_a_whole_run_whose_units_still_need_spanish(self) -> None:
        code, out, err = self.planned_finish(True, True)
        self.assertEqual(code, 1)
        self.assertIn('still to translate: TR_q', out)
        self.assertIn('the extract missed strings', err)

    def test_finish_of_part_of_a_unit_names_what_remains(self) -> None:
        code, out, err = self.planned_finish(False, True, '--no-checks')
        self.assertEqual(code, 0, err)
        self.assertIn('still to translate: TR_q', out)

    def test_later_journal_wins_and_relative_paths_match(self) -> None:
        self.ready()
        self.journal('s2', [self.result(self.chunks[0], disputed=1, absolute=False)], 200)
        self.journal('other', [dict(verified='/elsewhere/x.verified.json', accepted=1,
                                    corrected=[], disputed=[])], 300)
        code, out, _ = self.finish()
        self.assertEqual(code, 0)
        self.assertEqual(out.count('journal: '), 2)
        self.assertLess(out.index('/s1/'), out.index('/s2/'))
        disputes = json.loads((self.root / 'tmp/runs/mw-mq-4-5.disputes.json').read_text(encoding='utf-8'))
        self.assertEqual([d['chunk'] for d in disputes], [self.chunks[0]])
        self.assertEqual(self.runner.applied(), [])

    def test_finish_records_what_the_agents_spent(self) -> None:
        self.ready()
        journal = self.root / 'journals/s1/subagents/workflows/wf_1/journal.jsonl'
        with journal.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(dict(type='started', agentId='a1', phase='Rewrite',
                                         label='rewrite:0')) + '\n')
        (journal.parent / 'agent-a1.jsonl').write_text(json.dumps(dict(
            type='assistant', message=dict(id='m1', model='claude-opus-5-5', usage=dict(
                input_tokens=1, output_tokens=2)))) + '\n', encoding='utf-8')
        _code, out, _err = self.finish()
        record = (self.root / 'tmp/runs/mw-mq-4-5.tokens.tsv').read_text(encoding='utf-8')
        self.assertEqual(len(record.splitlines()), 2)
        self.assertIn('Rewrite: 1 agents, 1 turns', out)

    def test_the_verified_path_is_taken_from_a_wordy_field(self) -> None:
        # Regression, STATUS A367: chunk 003 of ps-p6 was blocked because its
        # verifier wrote a sentence after the path in `verified`.
        rel = self.chunks[0].replace('.json', '.verified.json')
        for wordy, path in ((f'{self.root / rel} (all 40 items checked; spelling clean)',
                             str(self.root / rel)),
                            (f'`{rel}`', rel), (f'Wrote {rel}.', rel),
                            (f'"{self.root / rel}"', str(self.root / rel))):
            with self.subTest(wordy=wordy):
                self.assertEqual(rl.verified_path(wordy), path)
        self.assertIsNone(rl.verified_path('done, see above'))
        for chunk in self.chunks:
            self.verified(chunk)
        results = [self.result(c) for c in self.chunks]
        results[0]['verified'] += ' (all items checked; the dry run is clean)'
        results[1]['verified'] = f'Wrote `{results[1]["verified"]}`.'
        self.journal('s1', results, 100)
        code, out, _ = self.finish('--apply')
        self.assertEqual(code, 0, out)
        self.assertNotIn('BLOCKED', out)

    def test_a_verified_field_with_no_path_blocks_its_chunk_by_name(self) -> None:
        for chunk in self.chunks:
            self.verified(chunk)
        results = [self.result(c) for c in self.chunks]
        results[1]['verified'] = 'done, see above'
        self.journal('s1', results, 100)
        code, out, err = self.finish('--apply', '--journal', str(
            self.root / 'journals/s1/subagents/workflows/wf_1/journal.jsonl'))
        self.assertEqual(code, 1)
        self.assertIn("names no .verified.json file: 'done, see above'", err)
        self.assertIn(f'BLOCKED {self.chunks[1]}: no verify result in any journal', out)
        self.assertEqual(self.runner.applied(), [])

    def test_the_search_reports_only_journals_naming_a_chunk(self) -> None:
        self.ready()
        # Another run of the session, garbled: its name (`mw-mq-04.0001`)
        # extends a chunk's stem, not names it, so it is skipped unparsed.
        self.journal('other', [dict(verified='none: tmp/batches/mw-mq-04.0001 skipped',
                                    accepted=0, corrected=[], disputed=[])], 150)
        # A journal that names a chunk but holds no result for it says why.
        self.journal('retry', [dict(verified='none written for mw-mq-05.000',
                                    accepted=0, corrected=[], disputed=[])], 160)
        _code, out, err = self.finish()
        self.assertNotIn('/other/', out + err)
        self.assertNotIn('/retry/', out)
        self.assertIn("/retry/subagents/workflows/wf_1/journal.jsonl: a verify result names "
                      "no .verified.json file: 'none written for mw-mq-05.000'", err)

    def test_missing_verified_or_result_blocks_apply(self) -> None:
        self.verified(self.chunks[0])
        self.journal('s1', [self.result(self.chunks[0])], 100)
        code, out, err = self.finish('--apply')
        self.assertEqual(code, 1)
        self.assertIn(f'BLOCKED {self.chunks[1]}: no verify result in any journal; no verified file', out)
        self.assertIn('nothing applied', err)
        self.assertEqual(self.runner.applied(), [])

    def test_failed_or_unparsed_dry_run_blocks(self) -> None:
        self.ready()
        first = self.chunks[0].replace('.json', '.verified.json')
        self.runner.dry[first] = rl.Proc(0, 'something else\n', '')
        code, out, _ = self.finish('--apply', '--decided')
        self.assertEqual(code, 1)
        self.assertIn(f'BLOCKED {self.chunks[0]}: dry-run failed', out)
        self.assertEqual(self.runner.applied(), [])

    def test_a_blocked_chunk_shows_every_failure(self) -> None:
        # Regression: only the last three lines of a dry run were shown, so a
        # chunk with nine failures named two.
        self.ready()
        fails = [f'batch: FAIL DialogueInfo:{n} text: lost %pcname' for n in range(9)]
        diff = ['--- DialogueInfo:1 text (current)', '+++ DialogueInfo:1 text (es_new)',
                '@@ -1 +1 @@', '-viejo', '+FAIL nuevo']
        last = 'batch apply: 9 items fail; nothing written'
        self.runner.dry[self.chunks[0].replace('.json', '.verified.json')] = rl.Proc(
            1, '\n'.join(fails + [last] + diff) + '\n', '')
        _, out, _ = self.finish()
        self.assertIn('\n  '.join([f'BLOCKED {self.chunks[0]}: dry-run failed:', *fails, last])
                      + '\n', out)
        self.assertNotIn('nuevo', out)
        # With no failure named, all of it is shown.
        self.runner.dry[self.chunks[0].replace('.json', '.verified.json')] = rl.Proc(
            1, 'Traceback\n  File a\n  File b\nKeyError: 1\n', '')
        _, out, _ = self.finish()
        self.assertIn('dry-run failed:\n  Traceback\n    File a\n    File b\n  KeyError: 1\n', out)

    def test_one_process_dry_runs_every_chunk_and_one_applies_them(self) -> None:
        """Why it exists: a dry run per process loaded the layer chain per
        chunk, twice with --apply (a 40-chunk finish took about an hour)."""
        self.ready()
        verified = [c.replace('.json', '.verified.json') for c in self.chunks]
        code, out, _ = self.finish('--apply', '--no-checks')
        self.assertEqual(code, 0, out)
        self.assertEqual([c[4:6] for c in self.runner.applies(dry=True)], [verified])
        self.assertEqual([c[4:6] for c in self.runner.applies(dry=False)], [verified])
        self.assertEqual(self.runner.applied(), verified)
        self.assertIn(f'{verified[1]}: batch apply: 1 records in 1 files', out)

    def test_a_dry_run_process_that_dies_blocks_the_chunks_it_left(self) -> None:
        self.ready()
        self.runner.dies_after = self.chunks[0].replace('.json', '.verified.json')
        code, out, _ = self.finish('--apply', '--decided')
        self.assertEqual(code, 1)
        self.assertNotIn(f'BLOCKED {self.chunks[0]}', out)
        self.assertIn(f'BLOCKED {self.chunks[1]}: dry-run failed: Traceback: killed', out)
        self.assertEqual(self.runner.applies(dry=False), [])

    def test_force_is_per_file_and_must_belong_to_the_run(self) -> None:
        self.ready()
        first = self.chunks[0].replace('.json', '.verified.json')
        code, _, _ = self.finish('--apply', '--no-checks', '--force', first)
        self.assertEqual(code, 0)
        forced = {c[i + 1] for c in self.runner.calls for i, arg in enumerate(c)
                  if arg == '--force-file'}
        self.assertEqual(forced, {first})
        code, _, err = self.finish('--force', 'tmp/batches/other.verified.json')
        self.assertEqual(code, 2)
        self.assertIn('not a verified file of this run', err)

    def test_disputes_gate_apply_until_decided(self) -> None:
        self.ready(disputed=1)
        code, _, err = self.finish('--apply')
        self.assertEqual(code, 1)
        self.assertIn('pass --decided', err)
        self.assertEqual(self.runner.applied(), [])
        code, out, _ = self.finish('--apply', '--decided')
        self.assertEqual(code, 0)
        self.assertEqual(len(self.runner.applied()), 2)
        self.assertIn('checks: all passed', out)
        receipt = (tree().tmp(ROOT_LAYER) / 'checks' / 'mw-mq-4-5').relative_to(tree().root)
        # The check set reuses unchanged results, as `just precommit` does (TOOL-0440).
        self.assertEqual(self.runner.calls[-1], CHECK + ['--layer', ROOT_LAYER, '--out',
                                                         str(receipt), '--reuse'])

    def test_apply_stops_at_first_failure_and_names_written_files(self) -> None:
        self.ready()
        second = self.chunks[1].replace('.json', '.verified.json')
        self.runner.apply_code[second] = 1
        code, _, err = self.finish('--apply')
        self.assertEqual(code, 1)
        self.assertIn('already written: tmp/batches/mw-mq-04.000.verified.json', err)
        self.assertNotIn(CHECK, [c[:3] for c in self.runner.calls])

    def test_apply_names_each_written_file_wherever_it_stands(self) -> None:
        self.ready()
        first = self.chunks[0].replace('.json', '.verified.json')
        self.runner.apply_code[first] = 1
        self.runner.keeps_going = True
        code, _, err = self.finish('--apply')
        self.assertEqual(code, 1)
        self.assertIn(f'apply failed on {first}; already written: '
                      'tmp/batches/mw-mq-05.000.verified.json', err)

    def test_apply_shows_the_descendants_name_rows_it_deleted(self) -> None:
        self.ready()
        first = self.chunks[0].replace('.json', '.verified.json')
        pruned = (f"{PRUNED}tr/names.tsv:2: Container 'Barrel': td/names.tsv:2 gives "
                  "'Barril' already")
        self.runner.apply_out[first] = f'{pruned}\nbatch apply: 1 records in 1 files\n'
        code, out, _err = self.finish('--apply')
        self.assertEqual(code, 0)
        self.assertIn(f'{pruned}\n{first}: batch apply: 1 records in 1 files\n', out)

    def test_commit_draft_from_journal_and_dry_runs(self) -> None:
        self.ready(disputed=1)
        self.runner.dry[self.chunks[1].replace('.json', '.verified.json')] = rl.Proc(0, DRY.format(0, 1), '')
        _, out, _ = self.finish('--run', 'A53')
        self.assertIn('draft commit subject: feat(run): apply run mw-mq-4-5 (RUN-A53)\n', out)
        self.assertIn('draft commit body: mw-mq-04 .. mw-mq-05 on docs/briefs/b.md; 2 units, '
                      '2 extracted, 2 chunks, 1 changed, 1 already matching; 6 accepted, '
                      '2 corrected, 2 disputed.\n', out)

    def test_the_run_id_defaults_to_the_next_one_in_git_log(self) -> None:
        self.ready()
        # No repository: no run id is known, so the count starts at 1.
        _, out, _ = self.finish()
        self.assertIn('(RUN-A1)\n', out)
        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True)
        for message in ('fix: an old run (A414)', 'feat: a run\n\nSee RUN-A420.',
                        'docs: 9 rows (A9 is no run id)'):
            subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit',
                            '-q', '--allow-empty', '-m', message], cwd=self.root, check=True)
        self.assertEqual(rl.next_run_id(self.root), 'RUN-A421')
        _, out, _ = self.finish()
        self.assertIn('draft commit subject: feat(run): apply run mw-mq-4-5 (RUN-A421)\n', out)
        self.assertEqual(rl.run_token('RUN-A7'), 'RUN-A7')

    def test_unsplit_notes_are_counted_and_listed(self) -> None:
        self.ready()
        self.write(self.chunks[0].replace('.json', '.verified.json'), [
            dict(type='DialogueInfo', id='7F', field='text', es_new='viejo',
                 note='unsplit: a rank name, DECISIONS 390(6)'),
            dict(type='DialogueInfo', id='8F', field='text', es_new='nueva',
                 note='unsplit: not the player', meta=dict(topic='unirte a la Casa Hlaalu'))])
        _, out, _ = self.finish()
        self.assertIn('2 chunks, 2 changed, 0 already matching, 2 unsplit;', out)
        # A reused INFO id names its topic, or `player_sex unsplit` refuses it.
        self.assertEqual((self.root / 'tmp/runs/mw-mq-4-5.unsplit.txt').read_text(),
                         '7F\n8F@unirte a la Casa Hlaalu\n')

    def test_a_line_with_two_unsplit_items_is_listed_once(self) -> None:
        # Regression: a line's text and result-script items each listed it,
        # and `player_sex unsplit` refused the second as named twice.
        self.ready()
        self.write(self.chunks[0].replace('.json', '.verified.json'), [
            dict(type='DialogueInfo', id='7F', field='text', es_new='viejo',
                 note='unsplit: not the player'),
            dict(type='DialogueInfo', id='7F', field='script_text', es_new='viejo',
                 note='unsplit: not the player')])
        _, out, _ = self.finish()
        self.assertIn('unsplit: 1 pairs to undo', out)
        self.assertEqual((self.root / 'tmp/runs/mw-mq-4-5.unsplit.txt').read_text(), '7F\n')

    def test_a_dispute_note_the_verifier_did_not_dispute_is_listed(self) -> None:
        # Regression (RUN-A422): a verifier wrote "clip: G960 recommend ..."
        # and returned the item as accepted, so the owner never saw it.
        self.ready()
        self.write(self.chunks[0].replace('.json', '.verified.json'), [
            dict(type='DialogueInfo', id='7', field='text', es_new='Oh, saludos.',
                 note="said: G960 recommend 'Ah, saludos.'"),
            dict(type='DialogueInfo', id='8', field='text', es_new='Ah, saludos.',
                 note='G960 takes the wording recommended in the dispute on 7.')])
        _, out, _ = self.finish()
        listed = json.loads((self.root / 'tmp/runs/mw-mq-4-5.disputes.json').read_text())
        self.assertEqual([d['id'] for d in listed], ['7'])
        self.assertIn("  7: said: G960 recommend 'Ah, saludos.'", out)

    def test_no_unsplit_note_writes_an_empty_list_and_says_0(self) -> None:
        # Regression (STATUS A375): with no "unsplit:" note `finish` wrote no
        # file and printed nothing, so a list an earlier finish wrote stood.
        self.ready()
        stale = self.root / 'tmp/runs/mw-mq-4-5.unsplit.txt'
        stale.parent.mkdir(parents=True, exist_ok=True)
        stale.write_text('7F\n', encoding='utf-8')
        _, out, _ = self.finish()
        self.assertEqual(stale.read_text(encoding='utf-8'), '')
        self.assertIn('unsplit: 0 pairs to undo', out)
        self.assertIn('finish: 2 of 2 dry-runs passed (2 would change, 0 already matching), '
                      '0 blocked; 0 unknown words; 0 unsplit; 0 of 1 edited lines with a '
                      'player-sex verdict (0 twin)', out)

    def test_the_summary_counts_a_failed_dry_run_and_unchecked_spelling(self) -> None:
        self.ready()
        self.runner.dry[self.chunks[1].replace('.json', '.verified.json')] = rl.Proc(1, '', 'boom')
        self.runner.spell = rl.Proc(2, '', 'spell-batch: cannot run\n')
        _, out, _ = self.finish()
        self.assertIn('finish: 1 of 2 dry-runs passed (1 would change, 0 already matching), '
                      '1 blocked; spelling unchecked; 0 unsplit; 0 of 1 edited lines with a '
                      'player-sex verdict (0 twin)', out)

    def test_spell_gets_meta_from_the_chunk(self) -> None:
        self.ready()
        self.runner.spell = rl.Proc(1, json.dumps(dict(unknown=[dict(
            word='nuevoo', occurrences=1, suggestions=['nuevo'],
            targets=[dict(target=dict(type='DialogueInfo', id='7'))])])), '')
        _, out, _ = self.finish()
        self.assertIn('spell: nuevoo x1 DialogueInfo:7 (suggest nuevo)', out)
        spelled = json.loads((self.root / 'tmp/runs/mw-mq-4-5.spell/mw-mq-04.000.verified.json')
                             .read_text(encoding='utf-8'))
        self.assertEqual(spelled[0]['meta'], dict(scope='core', topic='Tema'))
        self.assertEqual(spelled[0]['es_new'], 'nuevo')

    def test_a_spell_batch_that_cannot_run_fails_finish_loudly(self) -> None:
        # Regression (STATUS A358): spell-batch refused the run's Choice script
        # items with exit 2, and `finish` printed one line and exited 0.
        self.ready()
        for proc in (rl.Proc(2, '', 'spell-batch: batch target must be ...\n'),
                     rl.Proc(0, 'not json', '')):
            with self.subTest(code=proc.code):
                self.runner.spell = proc
                code, _, err = self.finish()
                self.assertEqual(code, 1)
                self.assertIn("the run's spelling is unchecked", err)
                code, _, err = self.finish('--apply', '--no-checks')
                self.assertEqual(code, 1)
                self.assertIn('nothing applied; spell-batch must run', err)
                self.assertEqual(self.runner.applied(), [])

    # --- finish: player-sex verdicts (STATUS A390) --------------------------

    TWIN = dict(verdict='twin', words='forastero', shape='address', why='Said to her.')

    def judged(self) -> None:
        """Chunk 0 edits line 7 of Tema (text and Choice script, with a twin
        verdict) and a Book; chunk 1 edits line 8 with a none verdict and
        line 9 with none."""
        self.ready()
        self.write(self.chunks[0].replace('.json', '.verified.json'), [
            dict(type='DialogueInfo', id='7', field='text', es_new='Hola, forastero.',
                 note='', player_sex=self.TWIN),
            dict(type='DialogueInfo', id='7', field='script_text',
                 es_new='Choice "Sí" 1', note='', meta=dict(topic='Tema'),
                 player_sex=self.TWIN),
            dict(type='Book', id='bk_a', field='text', es_new='Libro', note='')])
        self.write(self.chunks[1].replace('.json', '.verified.json'), [
            dict(type='DialogueInfo', id='8', field='text', es_new='Hola.', note='',
                 meta=dict(topic='Otro'), player_sex=dict(verdict='none')),
            dict(type='DialogueInfo', id='9', field='text', es_new='Adiós.', note='',
                 meta=dict(topic='Otro'))])

    def listed(self) -> list[dict[str, Any]]:
        data: list[dict[str, Any]] = json.loads(
            (self.root / 'tmp/runs/mw-mq-4-5.player-sex.json').read_text(encoding='utf-8'))
        return data

    def test_finish_lists_each_edited_line_once_with_its_verdict(self) -> None:
        self.judged()
        code, out, _ = self.finish()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.listed(), [
            dict(id='7', topic='Tema', player_sex=self.TWIN,
                 edits={'text': 'Hola, forastero.', 'script_text': 'Choice "Sí" 1'}),
            dict(id='8', topic='Otro', player_sex=dict(verdict='none'), edits={'text': 'Hola.'}),
            dict(id='9', topic='Otro', player_sex=None, edits={'text': 'Adiós.'})])
        self.assertIn('0 unsplit; 2 of 3 edited lines with a player-sex verdict (1 twin)', out)
        # Before apply it only asks what would be written.
        self.assertEqual(self.runner.reviews(), [[
            'python3', '-m', 'tools.checks.player_sex_review', 'run', '--file',
            'tmp/runs/mw-mq-4-5.player-sex.json', '--source', 'mw-mq-4-5', '--layer',
            ROOT_LAYER, '--dry-run']])
        self.assertIn('player-sex-review: dry=True', out)

    def test_apply_writes_the_verdicts_after_the_batches_and_before_the_checks(self) -> None:
        self.judged()
        code, out, _ = self.finish('--apply')
        self.assertEqual(code, 0, out)
        kinds = [('review' if c[:3] == ['python3', '-m', 'tools.checks.player_sex_review']
                  else 'check' if c[:3] == CHECK
                  else 'apply' if c[:4] == EACH and '--dry-run' not in c
                  else None) for c in self.runner.calls]
        self.assertEqual([k for k in kinds if k], ['review', 'apply', 'review', 'check'])
        self.assertEqual(len(self.runner.applied()), 2)
        self.assertNotIn('--dry-run', self.runner.reviews()[-1])
        self.assertIn('player-sex-review: dry=False', out)

    def test_apply_syncs_the_run_s_draft_pairs_before_the_checks(self) -> None:
        """Step 8 of the player-sex brief no longer applies by hand: the
        twins the writers changed are accepted before the gate runs."""
        self.judged()
        code, out, _ = self.finish('--apply')
        self.assertEqual(code, 0, out)
        kinds = [c[3] if c[:3] == ['python3', '-m', 'tools.checks.player_sex']
                 else 'check' if c[:3] == CHECK else None
                 for c in self.runner.calls]
        self.assertEqual([k for k in kinds if k], ['sync', 'check'])
        sync = next(c for c in self.runner.calls if c[3:4] == ['sync'])
        self.assertIn('--drafts', sync)
        self.assertEqual(self.runner.synced, ['7@Tema', '8@Otro', '9@Otro'])
        self.assertIn('player-sex: synced, 0 refused', out)

    def test_a_refused_draft_stops_before_the_checks(self) -> None:
        self.judged()
        self.runner.sync = rl.Proc(1, 'player-sex: identical 7\n', '')
        code, _, err = self.finish('--apply')
        self.assertEqual(code, 1)
        self.assertIn('a player-sex pair was refused; fix it, then rerun: python3 -m '
                      'tools.checks.player_sex sync --drafts', err)
        self.assertNotIn(CHECK, [c[:3] for c in self.runner.calls])

    def test_pairs_to_undo_are_not_synced_and_the_checks_wait(self) -> None:
        self.ready()
        self.write(self.chunks[0].replace('.json', '.verified.json'), [
            dict(type='DialogueInfo', id='7', field='text', es_new='viejo', note=''),
            dict(type='DialogueInfo', id='7F', field='text', es_new='vieja',
                 note='unsplit: not the player'),
            dict(type='DialogueInfo', id='8F', field='text', es_new='nueva', note='')])
        code, out, _ = self.finish('--apply')
        self.assertEqual(code, 0, out)
        # The male line 7 and its twin 7F are one pair to undo.
        self.assertEqual(self.runner.synced, ['8F'])
        self.assertIn('1 pairs to undo before the check set: python3 -m '
                      'tools.checks.player_sex unsplit --ids-file tmp/runs/mw-mq-4-5.unsplit.txt',
                      out)
        self.assertNotIn(CHECK, [c[:3] for c in self.runner.calls])

    def test_a_verdict_on_a_decided_dispute_with_another_text_is_set_aside(self) -> None:
        self.judged()
        self.journal('s2', [dict(self.result(self.chunks[1]), disputed=[
            dict(id='8', es_writer='Hola, amigo.', es_verifier='Hola.', reason='taste')])], 200)
        self.finish()
        line = next(e for e in self.listed() if e['id'] == '8')
        self.assertIsNone(line['player_sex'])
        self.assertIn('not the text the verifier judged', line['dropped'])
        # The writer's text kept: the verdict stands.
        self.journal('s3', [dict(self.result(self.chunks[1]), disputed=[
            dict(id='8', es_writer='Hola.', es_verifier='Hola, amigo.', reason='taste')])], 300)
        self.finish()
        line = next(e for e in self.listed() if e['id'] == '8')
        self.assertEqual(line['player_sex'], dict(verdict='none'))

    def test_a_reviewer_verdict_naming_the_decided_text_stands(self) -> None:
        """Why it exists: a dispute reviewer who decided the verifier's text
        had no way to give it a verdict, so the line went unreviewed."""
        self.judged()
        self.journal('s2', [dict(self.result(self.chunks[1]), disputed=[
            dict(id='8', es_writer='Hola, amigo.', es_verifier='Hola.', reason='taste')])], 200)
        path = self.chunks[1].replace('.json', '.verified.json')
        items = json.loads((self.root / path).read_text(encoding='utf-8'))
        items[0]['player_sex'] = dict(verdict='none', judged='Hola.')
        self.write(path, items)
        self.finish()
        line = next(e for e in self.listed() if e['id'] == '8')
        self.assertEqual((line['player_sex'], line.get('dropped')), (dict(verdict='none'), None))
        # A verdict that judged another text than the decided one is set aside.
        items[0]['player_sex'] = dict(verdict='none', judged='Hola, amigo.')
        self.write(path, items)
        self.finish()
        line = next(e for e in self.listed() if e['id'] == '8')
        self.assertIsNone(line['player_sex'])
        self.assertIn('judged another text', line['dropped'])

    # --- finish: which item a dispute is about (TOOL-0705) -------------------

    NONE = dict(verdict='none')
    LABELS = ('Yes.', 'No.')

    def literal_line(self, label: str = 'Sí.') -> list[dict[str, Any]]:
        """Chunk 0 holds a mod layer's line 7 of Tema and two labels of its
        Choice, which share its id; returns the items as verified."""
        meta = dict(topic='Tema', key='DialogueInfo:Tema:7')
        items = [dict(type='DialogueInfo', id='7', field='text', es_new='Hola.', note='',
                      meta=dict(meta, english='Hello.'), player_sex=self.NONE)]
        items += [dict(type='DialogueInfo', id='7', field='script_text:literal', es_new=es,
                       note='', meta=dict(meta, english=en))
                  for en, es in zip(self.LABELS, ('Sí.', 'No.'))]
        self.ready()
        self.write(self.chunks[0], [{k: i[k] for k in ('type', 'id', 'field', 'meta')}
                                    for i in items])
        self.write(self.chunks[0].replace('.json', '.out.json'), items)
        items[1]['es_new'] = label
        self.write(self.chunks[0].replace('.json', '.verified.json'), items)
        return items

    def dispute(self, **named: str) -> None:
        """A second verify result that disputes one item of chunk 0."""
        self.disputes = getattr(self, 'disputes', 1) + 1
        self.journal(f's{self.disputes}', [dict(self.result(self.chunks[0]), disputed=[
            dict(dict(id='7', es_writer='Sí.', es_verifier='Claro.', reason='taste'), **named)])],
            self.disputes * 100)

    def line(self, iid: str, topic: str) -> dict[str, Any]:
        self.finish()
        return next(e for e in self.listed() if (e['id'], e['topic']) == (iid, topic))

    def test_a_disputed_literal_leaves_its_line_s_verdict(self) -> None:
        # Regression: a dispute matched by id alone, so one on a literal, which
        # shares its line's id, set the line's own verdict aside.
        self.literal_line()
        for named in ({}, dict(field='script_text:literal', topic='Tema', english='Yes.')):
            with self.subTest(named=named):
                self.dispute(**named)
                entry = self.line('7', 'Tema')
                self.assertEqual((entry['player_sex'], entry.get('dropped')), (self.NONE, None))

    def test_a_literal_decided_another_way_sets_its_line_s_verdict_aside(self) -> None:
        """The verdict judged the line with its Choice labels, so it stands
        only when the reviewer judged the label he decided."""
        items = self.literal_line(label='Claro.')
        self.dispute()
        entry = self.line('7', 'Tema')
        self.assertIsNone(entry['player_sex'])
        self.assertIn('not the text the verifier judged', entry['dropped'])
        items[1]['player_sex'] = dict(verdict='none', judged='Claro.')
        self.write(self.chunks[0].replace('.json', '.verified.json'), items)
        self.assertEqual(self.line('7', 'Tema')['player_sex'], self.NONE)

    def test_a_verdict_on_a_literal_is_its_line_s(self) -> None:
        # Regression: a literal's verdict was dropped, so a twin verdict on a
        # Choice label was lost under its text's "none".
        items = self.literal_line()
        path = self.chunks[0].replace('.json', '.verified.json')
        label = dict(self.TWIN, shape='choice label')
        text = self.NONE
        for verdicts, expected in (
                ((text, label, None), label), ((text, text, label), label),
                ((None, label, label), label), ((None, text, None), text),
                ((label, text, text), label), ((self.TWIN, label, None), None)):
            with self.subTest(verdicts=verdicts):
                for item, verdict in zip(items, verdicts):
                    item.pop('player_sex', None)
                    if verdict:
                        item['player_sex'] = verdict
                self.write(path, items)
                entry = self.line('7', 'Tema')
                self.assertEqual(entry['player_sex'], expected)
                self.assertEqual(entry.get('dropped'), None if expected else
                                 'its items carry two different verdicts')
        # A run that edits a line through its labels alone edits the line.
        items[1]['player_sex'] = label
        self.write(path, items[1:])
        self.write(self.chunks[1].replace('.json', '.verified.json'), [])
        self.assertEqual(self.line('7', 'Tema'),
                         dict(id='7', topic='Tema', edits={}, player_sex=label))

    def test_a_disputed_text_still_sets_its_line_s_verdict_aside(self) -> None:
        items = self.literal_line()
        items[0]['es_new'] = 'Saludos.'
        self.write(self.chunks[0].replace('.json', '.verified.json'), items)
        # The last names no item, and quotes none: any item of the id may be it.
        for named in (dict(es_writer='Hola.'), dict(es_writer='Hola', field='text'),
                      dict(es_writer='Hola', field='texto')):
            with self.subTest(named=named):
                self.dispute(**named)
                entry = self.line('7', 'Tema')
                self.assertIsNone(entry['player_sex'])
                self.assertIn('not the text the verifier judged', entry['dropped'])

    def test_a_dispute_leaves_the_line_that_reuses_its_id_in_another_topic(self) -> None:
        self.ready()
        items = [dict(type='DialogueInfo', id='7', field='text', es_new=es, note='',
                      meta=dict(topic=topic), player_sex=self.NONE)
                 for topic, es in (('Tema', 'Decidido.'), ('Otro', 'Adiós.'))]
        self.write(self.chunks[0], [{k: i[k] for k in ('type', 'id', 'field', 'meta')}
                                    for i in items])
        self.write(self.chunks[0].replace('.json', '.verified.json'), items)
        self.write(self.chunks[1].replace('.json', '.verified.json'), [])
        self.dispute(field='text', topic='Tema')
        self.assertEqual(self.line('7', 'Otro')['player_sex'], self.NONE)
        self.assertIsNone(self.line('7', 'Tema')['player_sex'])

    def test_a_note_on_a_line_is_listed_though_its_literal_is_disputed(self) -> None:
        # Regression: the disputed literal's id hid the line's own noted dispute.
        items = self.literal_line()
        items[0]['note'] = 'keep: the clip says it'
        items[1]['note'] = 'keep: as the writer has it'
        self.write(self.chunks[0].replace('.json', '.verified.json'), items)
        self.dispute()
        self.finish()
        listed = json.loads((self.root / 'tmp/runs/mw-mq-4-5.disputes.json').read_text())
        self.assertEqual([(d.get('source'), d['reason']) for d in listed],
                         [(None, 'taste'), ('note', 'keep: the clip says it')])

    def test_a_noted_dispute_keeps_its_verdict_while_its_text_is_the_writer_s(self) -> None:
        # Regression: a noted dispute quoted no writer's text, so the verdict
        # on its line was always set aside.
        items = self.literal_line()
        items[0]['note'] = 'keep: the clip says it'
        path = self.chunks[0].replace('.json', '.verified.json')
        self.write(path, items)
        self.assertEqual(self.line('7', 'Tema')['player_sex'], self.NONE)
        # Decided another way, and with no writer's file to tell, it is set aside.
        items[0]['es_new'] = 'Saludos.'
        self.write(path, items)
        self.assertIsNone(self.line('7', 'Tema')['player_sex'])
        items[0]['es_new'] = 'Hola.'
        self.write(path, items)
        (self.root / self.chunks[0].replace('.json', '.out.json')).unlink()
        self.assertIsNone(self.line('7', 'Tema')['player_sex'])

    def test_two_verdicts_on_one_line_are_set_aside(self) -> None:
        self.judged()
        items = json.loads((self.root / self.chunks[0].replace('.json', '.verified.json'))
                           .read_text(encoding='utf-8'))
        items[1]['player_sex'] = dict(verdict='none')
        self.write(self.chunks[0].replace('.json', '.verified.json'), items)
        self.finish()
        line = next(e for e in self.listed() if e['id'] == '7')
        self.assertIsNone(line['player_sex'])
        self.assertEqual(line['dropped'], 'its items carry two different verdicts')

    def test_a_failed_verdict_dry_run_blocks_apply_and_a_failed_write_skips_checks(self) -> None:
        self.judged()
        self.runner.review[True] = rl.Proc(1, '', 'player-sex-review: 7 (Tema): names no line\n')
        code, out, err = self.finish('--apply')
        self.assertEqual(code, 1)
        self.assertIn('names no line', out)
        self.assertIn('nothing applied; the player-sex verdicts must be writable', err)
        self.assertEqual(self.runner.applied(), [])
        self.runner.review[True] = rl.Proc(0, '', '')
        self.runner.review[False] = rl.Proc(1, '', 'boom\n')
        code, _, err = self.finish('--apply')
        self.assertEqual(code, 1)
        self.assertIn('the player-sex verdicts are not written; rerun: python3 -m '
                      'tools.checks.player_sex_review run', err)
        self.assertNotIn(CHECK, [c[:3] for c in self.runner.calls])

    # --- finish from chunk paths (no args file) -----------------------------

    def finish_chunks(self, *extra: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = rl.main(['finish', *extra, '--journals-root', str(self.root / 'journals')],
                           self.runner, self.root)
        return code, out.getvalue(), err.getvalue()

    def test_chunk_paths_stand_in_for_an_args_file(self) -> None:
        self.judged()
        code, out, err = self.finish_chunks(*self.chunks, '--name', 'pass-x', '--apply')
        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(self.runner.applied()), 2)
        self.assertEqual(self.runner.reviews()[-1][self.runner.reviews()[-1].index('--source') + 1],
                         'pass-x')
        self.assertTrue((self.root / 'tmp/runs/pass-x.player-sex.json').is_file())
        self.assertIn('apply run pass-x (RUN-A1)\ndraft commit body: pass-x; 0 units, 2 chunks, '
                      '2 changed, 0 already matching;', out)
        # --run names the commit's run id only, not the run.
        _, out, _ = self.finish_chunks(*self.chunks, '--name', 'pass-x', '--run', 'A9')
        self.assertIn('apply run pass-x (RUN-A9)\ndraft commit body: pass-x; 0 units,', out)

    def test_the_run_name_defaults_to_the_chunks_shared_stem(self) -> None:
        self.ready()
        code, out, _ = self.finish_chunks(self.chunks[0])
        self.assertEqual(code, 0, out)
        self.assertIn('draft commit body: mw-mq-04; 0 units, 1 chunks,', out)
        self.assertTrue((self.root / 'tmp/runs/mw-mq-04.disputes.json').is_file())
        code, _, err = self.finish_chunks(*self.chunks)
        self.assertEqual(code, 2)
        self.assertIn('share no stem (mw-mq-04, mw-mq-05); name the run with --name', err)
        # An unchunked batch file is its own stem, without ".json".
        whole = 'tmp/batches/whole.json'
        self.write(whole, [])
        self.finish_chunks(whole)
        self.assertTrue((self.root / 'tmp/runs/whole.disputes.json').is_file())

    def test_finish_refuses_mixed_or_wrong_sources(self) -> None:
        self.ready()
        verified = self.chunks[0].replace('.json', '.verified.json')
        for sources, says in (([verified], 'name the chunk, not its verified file'),
                              ([self.args, self.chunks[0]], 'neither the one args file nor a chunk'),
                              ([self.args, '--name', 'x'], '--name and --layer go with chunk paths'),
                              (['tmp/batches/none.000.json'], 'tmp/batches/none.000.json:')):
            with self.subTest(sources=sources):
                code, _, err = self.finish_chunks(*sources)
                self.assertEqual(code, 2)
                self.assertIn(says, err)
        self.assertEqual(self.runner.calls, [])

    def test_a_real_apply_tells_batch_apply_that_finish_writes_the_verdicts(self) -> None:
        self.ready()
        self.finish('--apply', '--no-checks')
        applies = [c for c in self.runner.calls if c[:4] == EACH]
        self.assertTrue(applies)
        for cmd in applies:
            self.assertEqual('--from-finish' in cmd, '--dry-run' not in cmd, cmd)


class RunCommandTests(unittest.TestCase):
    def test_progress_lines_pass_through_and_stay_out_of_err(self) -> None:
        """Why it exists: finish captured each child's output until it
        ended, so a 30-minute apply showed nothing (TOOL-0732)."""
        script = ('import sys\n'
                  'print("out")\n'
                  'print("progress: 12:00:00 batch apply-each: judged 1/2", file=sys.stderr)\n'
                  'print("a finding", file=sys.stderr)\n'
                  'sys.exit(3)\n')
        shown = io.StringIO()
        with redirect_stderr(shown):
            proc = rl.run_command([sys.executable, '-c', script])
        self.assertEqual(proc, rl.Proc(3, 'out\n', 'a finding\n'))
        self.assertEqual(shown.getvalue(), 'progress: 12:00:00 batch apply-each: judged 1/2\n')


if __name__ == '__main__':
    unittest.main()
