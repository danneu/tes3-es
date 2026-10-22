"""The saved workflows parse as JavaScript and share one player-sex rule set.

The scripts' prompts are template literals, so a backtick written into one
ends it early and the workflow fails only when launched. `node --check`
runs each as the harness does: the body of an async function, `export`
dropped. Both workflows judge player sex by one tracked rules file (STATUS
A390), named in each as VERDICT_RULES.
"""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / '.claude' / 'workflows' / 'translate-batches.js'
SWEEP = ROOT / '.claude' / 'workflows' / 'sweep-player-sex.js'
RULES = re.compile(r"^const VERDICT_RULES = '([^']+)'$", re.M)


@unittest.skipIf(shutil.which('node') is None, 'node is not installed')
class WorkflowSyntaxTest(unittest.TestCase):
    def check(self, source: str) -> subprocess.CompletedProcess[str]:
        body = source.replace('export const meta', 'const meta', 1)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'workflow.js'
            path.write_text('async function workflow(args, agent, pipeline, log) {\n'
                            + body + '\n}\n', encoding='utf-8')
            return subprocess.run(['node', '--check', str(path)], text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def test_the_workflows_parse(self) -> None:
        for script in (SCRIPT, SWEEP):
            with self.subTest(script=script.name):
                result = self.check(script.read_text(encoding='utf-8'))
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_backtick_inside_a_prompt_is_caught(self) -> None:
        source = SCRIPT.read_text(encoding='utf-8').replace(
            'Never edit the plugins.', 'Never edit `the` plugins.', 1)
        self.assertNotEqual(self.check(source).returncode, 0)


class SharedRulesTest(unittest.TestCase):
    def test_both_workflows_cite_one_rules_file_that_exists(self) -> None:
        found = {script.name: RULES.findall(script.read_text(encoding='utf-8'))
                 for script in (SCRIPT, SWEEP)}
        self.assertEqual([len(f) for f in found.values()], [1, 1], found)
        self.assertEqual(found[SCRIPT.name], found[SWEEP.name])
        self.assertTrue((ROOT / found[SCRIPT.name][0]).is_file())
        for script in (SCRIPT, SWEEP):
            with self.subTest(script=script.name):
                self.assertIn('${VERDICT_RULES}', script.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
