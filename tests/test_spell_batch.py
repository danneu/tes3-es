"""Behavioral coverage for the read-only proposed spelling diagnostic."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

from tools.repo import ROOT
from tools.runs import spell_batch as sb


class SpellBatchTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / 'spell-allow.txt').write_text('permitido # reason\n', encoding='utf-8')
        (self.root / 'spell-nofix.txt').write_text('', encoding='utf-8')
        self.batch = self.root / 'batch.json'
        self.allow = [self.root / 'spell-allow.txt']
        self.skip = [self.root / 'spell-nofix.txt']
        self.write([self.item()])

    def item(self, identifier: str = '1', topic: str = 'Tema',
             text: str = 'errata errata') -> dict[str, Any]:
        return dict(type='DialogueInfo', id=identifier, field='text',
                    meta=dict(scope='core', topic=topic), es_new=text)

    def write(self, items: Any, path: Path | None = None) -> None:
        (path or self.batch).write_text(json.dumps(items), encoding='utf-8')

    def test_unknown_occurrences_exact_topics_and_bindings(self) -> None:
        second = self.root / 'second.json'
        self.write([self.item(topic='Otra', text='errata')], second)
        with patch.object(sb.spell, 'hunspell', return_value={'errata': ['errónea']}):
            report = sb.inspect(self.allow, self.skip, [self.batch, second])
        self.assertEqual((report['unknown_words'], report['occurrences']), (1, 3))
        row = report['unknown'][0]
        self.assertEqual(row['suggestions'], ['errónea'])
        self.assertEqual([entry['target']['topic'] for entry in row['targets']], ['Tema', 'Otra'])
        self.assertEqual([entry['occurrences'] for entry in row['targets']], [2, 1])
        self.assertEqual(report['inputs'][0]['sha256'], hashlib.sha256(self.batch.read_bytes()).hexdigest())
        self.assertEqual(len(report['rules']), 2)
        self.assertTrue(report['advisory'])

    def test_a_mod_layers_kept_names_pass_as_in_spell(self) -> None:
        """TOOL-0779: a name the mod's English holds and en_US rejects."""
        self.write([self.item(text='Remyn Mats errata')])
        rejects = {'es_ES': {'Remyn', 'Mats', 'errata'}, 'en_US': {'Remyn', 'errata'}}

        def ask(words: list[str], dictionary: str = 'es_ES') -> set[str]:
            return {w for w in words if w in rejects[dictionary]}

        with patch.object(sb.spell, 'ask', side_effect=ask):
            plain = sb.inspect(self.allow, self.skip, [self.batch])
            mod = sb.inspect(self.allow, self.skip, [self.batch], lambda: {'remyn', 'mats'})
        self.assertEqual(sorted(row['word'] for row in plain['unknown']),
                         ['Mats', 'Remyn', 'errata'])
        self.assertEqual(sorted(row['word'] for row in mod['unknown']), ['Mats', 'errata'])

    def test_shared_token_rules_and_accent_sensitive_allowance(self) -> None:
        (self.root / 'spell-allow.txt').write_text('ámbito\n', encoding='utf-8')
        book: dict[str, Any] = dict(type='Book', id='book', field='text',
                                   es_new='<FONT FACE="ignored">ÁMBITO Ámbito ambito %PCName IV</FONT> hola\\r\\nmundo')
        self.write([book])
        with patch.object(sb.spell, 'hunspell', return_value={}) as dictionary:
            sb.inspect(self.allow, self.skip, [self.batch])
        dictionary.assert_called_once_with(['ambito', 'hola', 'mundo'])

    def test_every_record_list_excludes_its_records(self) -> None:
        skips = self.root / 'spell-skip.txt'
        skips.write_text('DialogueInfo:1 # test record\n', encoding='utf-8')
        (self.root / 'spell-nofix.txt').write_text('DialogueInfo:2 # deliberate\n', encoding='utf-8')
        self.write([self.item(), self.item(identifier='2'), self.item(identifier='3', text='hola')])
        with patch.object(sb.spell, 'hunspell', return_value={}) as dictionary:
            report = sb.inspect(self.allow, [*self.skip, skips], [self.batch])
        dictionary.assert_called_once_with(['hola'])
        self.assertEqual(len(report['skipped']), 2)

    def test_a_script_item_is_checked_by_its_shown_strings(self) -> None:
        # Regression (STATUS A358): a batch holding the Choice items of the
        # player-sex pass was refused whole, so the run's spelling went
        # unchecked. A script's commands and ids are not words.
        script = dict(self.item(text='hola'), field='script_text',
                      es_new='Journal "MV_FakeSlave" 25\r\nChoice "No estoy segurra." 2')
        self.write([self.item(text='hola'), script])
        with patch.object(sb.spell, 'hunspell', return_value={'segurra': ['segura']}) as dictionary:
            report = sb.inspect(self.allow, self.skip, [self.batch])
        dictionary.assert_called_once_with(['No', 'estoy', 'hola', 'segurra'])
        self.assertEqual(report['items'], 2)
        target, = report['unknown'][0]['targets']
        self.assertEqual(target['target']['field'], 'script_text')

    def test_a_mixed_batch_checks_scripts_and_other_records(self) -> None:
        # Regression (release audit run): a batch holding Script, GameSetting
        # and name items was refused whole, so `run finish` applied nothing.
        script = dict(type='Script', id='aScript', field='text',
                      es_new='MessageBox "Hola mundoo" "Aceptar"')
        setting = dict(type='GameSetting', id='sAttack', field='value', es_new='Ataquee')
        self.write([self.item(text='hola'), script, setting])
        with patch.object(sb.spell, 'hunspell', return_value={}) as dictionary:
            report = sb.inspect(self.allow, self.skip, [self.batch])
        dictionary.assert_called_once_with(['Aceptar', 'Ataquee', 'Hola', 'hola', 'mundoo'])
        self.assertEqual(report['items'], 3)

    def test_a_record_row_in_a_word_list_is_refused(self) -> None:
        (self.root / 'spell-allow.txt').write_text('id:DialogueInfo:1\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'record row in a word list'):
            sb.inspect(self.allow, self.skip, [self.batch])

    def test_rejects_duplicate_identity_across_files(self) -> None:
        second = self.root / 'second.json'
        self.write([self.item(topic='tema')], second)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            sb.inspect(self.allow, self.skip, [self.batch, second])

    def test_names_that_differ_only_in_case_are_two_targets(self) -> None:
        def name(english: str) -> dict[str, Any]:
            return dict(type='names', id=f'Armor:{english}', field='name',
                        es_new='errata', meta=dict(english=english))
        self.write([name('Iron Boots'), name('Iron boots')])
        sb.inspect(self.allow, self.skip, [self.batch])
        self.write([name('Iron Boots'), name('Iron Boots')])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            sb.inspect(self.allow, self.skip, [self.batch])

    def test_malformed_and_unsupported_items(self) -> None:
        cases: list[Any] = [[], {}, [None], [dict(self.item(), es_new=None)],
                            [dict(self.item(), field='name')], [dict(self.item(), scope='other')],
                            [dict(self.item(), meta={'scope': 'other', 'topic': 'Tema'})],
                            [dict(self.item(), meta={})], [dict(self.item(), id=1)],
                            [dict(self.item(), topic='Conflicting')], [dict(self.item(), meta=None)]]
        for value in cases:
            with self.subTest(value=value):
                self.write(value)
                with self.assertRaises(ValueError):
                    sb.inspect(self.allow, self.skip, [self.batch])

    def test_missing_inputs_and_rules(self) -> None:
        with self.assertRaises(ValueError):
            sb.inspect(self.allow, self.skip, [])
        with self.assertRaises(OSError):
            sb.inspect(self.allow, self.skip, [self.root / 'missing'])
        (self.root / 'spell-allow.txt').unlink()
        with self.assertRaises(OSError):
            sb.inspect(self.allow, self.skip, [self.batch])

    def test_input_and_rule_drift_refuse_report(self) -> None:
        for filename in ('batch.json', 'spell-allow.txt', 'spell-nofix.txt'):
            with self.subTest(filename=filename):
                path = self.root / filename
                before = path.read_bytes()
                def drift(words: list[str]) -> dict[str, list[str]]:
                    path.write_bytes(before + b'\n')
                    return {}
                with patch.object(sb.spell, 'hunspell', side_effect=drift):
                    with self.assertRaisesRegex(ValueError, 'changed during'):
                        sb.inspect(self.allow, self.skip, [self.batch])
                path.write_bytes(before)

    def test_exit_codes_json_and_no_writes(self) -> None:
        before: dict[str, bytes] = {p.name: p.read_bytes() for p in self.root.iterdir()}
        for bad, expected in [({}, 0), ({'errata': []}, 1)]:
            output = io.StringIO()
            with patch.object(sb.spell, 'hunspell', return_value=bad), redirect_stdout(output):
                code = sb.main(['--allow', str(self.allow[0]), '--skip', str(self.skip[0]), str(self.batch)])
            self.assertEqual(code, expected)
            self.assertEqual(json.loads(output.getvalue())['unknown_words'], len(bad))
        after: dict[str, bytes] = {p.name: p.read_bytes() for p in self.root.iterdir()}
        self.assertEqual(before, after)

    def test_errors_fail_without_json_output(self) -> None:
        for error in (FileNotFoundError('hunspell'), subprocess.CalledProcessError(1, 'hunspell'),
                      ValueError('dictionary response')):
            output, errors = io.StringIO(), io.StringIO()
            with patch.object(sb.spell, 'hunspell', side_effect=error), redirect_stdout(output), redirect_stderr(errors):
                self.assertEqual(sb.main(['--allow', str(self.allow[0]), '--skip', str(self.skip[0]), str(self.batch)]), 2)
            self.assertEqual(output.getvalue(), '')
            self.assertIn('spell-batch:', errors.getvalue())
        self.batch.write_text('{bad', encoding='utf-8')
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(sb.main(['--allow', str(self.allow[0]), '--skip', str(self.skip[0]), str(self.batch)]), 2)

    def test_subprocess_cli_handles_space_paths_without_writes(self) -> None:
        batch = self.root / 'proposed text.json'
        self.batch.rename(batch)
        executable = self.root / 'hunspell'
        # `hunspell -l` prints the words it rejects: this one knows only "hola",
        # which is also the canary spell.ask sends to prove the dictionary loaded.
        executable.write_text("#!/bin/sh\ngrep -v -x hola || true\n", encoding='utf-8')
        executable.chmod(0o700)
        before: dict[str, bytes] = {str(p.relative_to(self.root)): p.read_bytes()
                                  for p in self.root.rglob('*') if p.is_file()}
        environment: dict[str, str] = dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ['PATH'])
        result = subprocess.run([sys.executable, '-B', '-m', 'tools.runs.spell_batch',
                                 '--allow', str(self.allow[0]), '--skip', str(self.skip[0]),
                                 str(batch)], env=environment, cwd=ROOT,
                                text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)['occurrences'], 2)
        after: dict[str, bytes] = {str(p.relative_to(self.root)): p.read_bytes()
                                 for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)

    def test_dictionary_verdicts_and_accent_reconstruction(self) -> None:
        known = {'hola', 'corazón', 'años', 'pequeño'}

        def fake(args: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            # Stand in for `hunspell -l`, which tokenizes its own input and
            # splits a word on an apostrophe before judging the parts.
            words = [part for line in str(kwargs['input']).split('\n') if line
                     for part in re.split(r"['’]", line)]
            out = ''.join(w + '\n' for w in words if w not in known)
            return subprocess.CompletedProcess(args, 0, stdout=out, stderr='')

        cases: list[tuple[list[str], dict[str, list[str]]]] = [
            ([], {}),
            (['hola'], {}),                                  # known: not reported
            (['corazon'], {'corazon': ['corazón']}),         # a dropped accent
            (['anos'], {'anos': ['años']}),                  # a dropped tilde
            (['xyzzyx'], {'xyzzyx': []}),                    # unknown, not an accent slip
            (["d'foo"], {"d'foo": []}),                      # judged by its parts
        ]
        for words, expected in cases:
            with patch.object(sb.spell.subprocess, 'run', side_effect=fake):
                self.assertEqual(sb.spell.hunspell(words), expected)
                self.assertEqual({w: sb.spell.kind(w, s) for w, s in expected.items()},
                                 {w: ('accent' if s else '') for w, s in expected.items()})

    def test_a_dictionary_that_keeps_apostrophe_words_whole(self) -> None:
        """en_US declares the apostrophe a word character; es_ES does not.

        A dictionary that judges "aren\'t" whole stays silent when it accepts
        it, and the fragment "aren" may be in the reply because some other
        word put it there. Reading that as a rejection marked contractions
        the dictionary knows as unknown words.
        """
        known = {'hello', "aren't"}

        def whole(args: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            words = [w for w in str(kwargs['input']).split('\n') if w]
            out = ''.join(w + '\n' for w in words if w not in known)
            return subprocess.CompletedProcess(args, 0, stdout=out, stderr='')

        with patch.object(sb.spell.subprocess, 'run', side_effect=whole):
            # "aren" alone is unknown here, and must not condemn "aren't".
            self.assertEqual(
                sb.spell.ask(["aren't", 'aren', 'hello'], 'en_US'),
                {'aren'})


if __name__ == '__main__':
    unittest.main()
