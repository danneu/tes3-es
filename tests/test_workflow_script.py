"""The saved translate-batches workflow parses as JavaScript.

The script's prompts are template literals, so a backtick written into one
ends it early and the workflow fails only when launched. `node --check`
runs it as the harness does: the body of an async function, `export` dropped.
"""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / '.claude' / 'workflows' / 'translate-batches.js'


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

    def test_the_workflow_parses(self) -> None:
        result = self.check(SCRIPT.read_text(encoding='utf-8'))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_backtick_inside_a_prompt_is_caught(self) -> None:
        source = SCRIPT.read_text(encoding='utf-8').replace(
            'Never edit the plugins.', 'Never edit `the` plugins.', 1)
        self.assertNotEqual(self.check(source).returncode, 0)


if __name__ == '__main__':
    unittest.main()
