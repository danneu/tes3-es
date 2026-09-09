"""Behavioral coverage for the read-only proposed spelling diagnostic."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/pass6'))
import spell_batch as sb


class SpellBatchTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / 'spell-allow.txt').write_text('permitido # reason\n', encoding='utf-8')
        (self.root / 'spell-nofix.txt').write_text('', encoding='utf-8')
        self.batch = self.root / 'batch.json'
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
            report = sb.inspect(self.root, [self.batch, second])
        self.assertEqual((report['unknown_words'], report['occurrences']), (1, 3))
        row = report['unknown'][0]
        self.assertEqual(row['suggestions'], ['errónea'])
        self.assertEqual([entry['target']['topic'] for entry in row['targets']], ['Tema', 'Otra'])
        self.assertEqual([entry['occurrences'] for entry in row['targets']], [2, 1])
        self.assertEqual(report['inputs'][0]['sha256'], hashlib.sha256(self.batch.read_bytes()).hexdigest())
        self.assertEqual(len(report['rules']), 2)
        self.assertTrue(report['advisory'])

    def test_shared_token_rules_and_accent_sensitive_allowance(self) -> None:
        (self.root / 'spell-allow.txt').write_text('ámbito\n', encoding='utf-8')
        book: dict[str, Any] = dict(type='Book', id='book', field='text',
                                   es_new='<FONT FACE="ignored">ÁMBITO Ámbito ambito %PCName IV</FONT> hola\\r\\nmundo')
        self.write([book])
        with patch.object(sb.spell, 'hunspell', return_value={}) as dictionary:
            sb.inspect(self.root, [self.batch])
        dictionary.assert_called_once_with(['ambito', 'hola', 'mundo'], strict=True)

    def test_nofix_and_allowance_id_exclusions(self) -> None:
        (self.root / 'spell-allow.txt').write_text('id:DialogueInfo:1\n', encoding='utf-8')
        (self.root / 'spell-nofix.txt').write_text('DialogueInfo:2 # deliberate\n', encoding='utf-8')
        self.write([self.item(), self.item(identifier='2'), self.item(identifier='3', text='hola')])
        with patch.object(sb.spell, 'hunspell', return_value={}) as dictionary:
            report = sb.inspect(self.root, [self.batch])
        dictionary.assert_called_once_with(['hola'], strict=True)
        self.assertEqual(len(report['skipped']), 2)

    def test_rejects_duplicate_identity_across_files(self) -> None:
        second = self.root / 'second.json'
        self.write([self.item(topic='tema')], second)
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            sb.inspect(self.root, [self.batch, second])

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
                    sb.inspect(self.root, [self.batch])

    def test_missing_inputs_and_rules(self) -> None:
        with self.assertRaises(ValueError):
            sb.inspect(self.root, [])
        with self.assertRaises(OSError):
            sb.inspect(self.root, [self.root / 'missing'])
        (self.root / 'spell-allow.txt').unlink()
        with self.assertRaises(OSError):
            sb.inspect(self.root, [self.batch])

    def test_input_and_rule_drift_refuse_report(self) -> None:
        for filename in ('batch.json', 'spell-allow.txt', 'spell-nofix.txt'):
            with self.subTest(filename=filename):
                path = self.root / filename
                before = path.read_bytes()
                def drift(words: list[str], *, strict: bool = False) -> dict[str, list[str]]:
                    path.write_bytes(before + b'\n')
                    return {}
                with patch.object(sb.spell, 'hunspell', side_effect=drift):
                    with self.assertRaisesRegex(ValueError, 'changed during'):
                        sb.inspect(self.root, [self.batch])
                path.write_bytes(before)

    def test_exit_codes_json_and_no_writes(self) -> None:
        before: dict[str, bytes] = {p.name: p.read_bytes() for p in self.root.iterdir()}
        for bad, expected in [({}, 0), ({'errata': []}, 1)]:
            output = io.StringIO()
            with patch.object(sb.spell, 'hunspell', return_value=bad), redirect_stdout(output):
                code = sb.main(['--root', str(self.root), str(self.batch)])
            self.assertEqual(code, expected)
            self.assertEqual(json.loads(output.getvalue())['unknown_words'], len(bad))
        after: dict[str, bytes] = {p.name: p.read_bytes() for p in self.root.iterdir()}
        self.assertEqual(before, after)

    def test_errors_fail_without_json_output(self) -> None:
        for error in (FileNotFoundError('hunspell'), subprocess.CalledProcessError(1, 'hunspell'),
                      ValueError('dictionary response')):
            output, errors = io.StringIO(), io.StringIO()
            with patch.object(sb.spell, 'hunspell', side_effect=error), redirect_stdout(output), redirect_stderr(errors):
                self.assertEqual(sb.main(['--root', str(self.root), str(self.batch)]), 2)
            self.assertEqual(output.getvalue(), '')
            self.assertIn('spell-batch:', errors.getvalue())
        self.batch.write_text('{bad', encoding='utf-8')
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(sb.main(['--root', str(self.root), str(self.batch)]), 2)

    def test_subprocess_cli_handles_space_paths_without_writes(self) -> None:
        batch = self.root / 'proposed text.json'
        self.batch.rename(batch)
        executable = self.root / 'hunspell'
        executable.write_text("#!/bin/sh\ncat >/dev/null\nprintf '@(#) Hunspell\\n# errata 1\\n\\n'\n", encoding='utf-8')
        executable.chmod(0o700)
        before: dict[str, bytes] = {str(p.relative_to(self.root)): p.read_bytes()
                                  for p in self.root.rglob('*') if p.is_file()}
        environment: dict[str, str] = dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ['PATH'])
        result = subprocess.run([sys.executable, '-B', str(Path(sb.__file__)), '--root',
                                 str(self.root), str(batch)], env=environment,
                                text=True, capture_output=True, check=False)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)['occurrences'], 2)
        after: dict[str, bytes] = {str(p.relative_to(self.root)): p.read_bytes()
                                 for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)

    def test_strict_dictionary_rejects_malformed_success(self) -> None:
        for response in ('', '@(#) Hunspell\n', '@(#) Hunspell\ngarbage\n\n',
                         '@(#) Hunspell\n* garbage\n\n', '@(#) Hunspell\n+\n\n',
                         '@(#) Hunspell\n& malformed\n\n',
                         '@(#) Hunspell\n*\n\n*\n\n'):
            process = subprocess.CompletedProcess(['hunspell'], 0, stdout=response, stderr='')
            with patch.object(sb.spell.subprocess, 'run', return_value=process):
                with self.assertRaises(ValueError):
                    sb.spell.hunspell(['hola'], strict=True)

    def test_strict_dictionary_handles_statuses_and_empty_input(self) -> None:
        cases: list[tuple[list[str], str, dict[str, list[str]]]] = [
            ([], '@(#) Hunspell\n', {}),
            (['hola'], '@(#) Hunspell\n*\n\n', {}),
            (["d'foo"], '@(#) Hunspell\n+ root\n# foo 2\n\n', {"d'foo": []}),
            (['ola'], '@(#) Hunspell\n& ola 1 1: hola\n\n', {'ola': ['hola']})]
        for words, response, expected in cases:
            process = subprocess.CompletedProcess(['hunspell'], 0, stdout=response, stderr='')
            with patch.object(sb.spell.subprocess, 'run', return_value=process):
                self.assertEqual(sb.spell.hunspell(words, strict=True), expected)


if __name__ == '__main__':
    unittest.main()
