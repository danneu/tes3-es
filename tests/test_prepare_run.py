"""Behavioral guarantees for isolated pass 6 preparation."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/pass6"))
import prepare_run


class PreparationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        source = self.root / "src/core"
        source.mkdir(parents=True)
        self.source = source / "dialogue.json"
        self.records = [
            {"type": "Dialogue", "id": "First", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "reused", "text": "Primero."},
            {"type": "DialogueInfo", "id": "other", "text": "Otro."},
            {"type": "DialogueInfo", "id": "protected", "text": "Protegido."},
            {"type": "DialogueInfo", "id": "archaic", "text": "Vos."},
            {"type": "Dialogue", "id": "Second", "dialogue_type": "Topic"},
            {"type": "DialogueInfo", "id": "reused", "text": "Segundo."},
        ]
        self.save_source()
        self.plan = self.root / "plan.tsv"
        self.plan.write_text('unit\tselector\tlines\na-01\t--topic First\t4\n'
                             'b-01\t--topic Second\t1\nb-02\t--topic Empty\t0\n'
                             'book-bk_reflections...\t--books bk_reflections\t1\n')
        self.brief = self.root / "brief.md"
        self.brief.write_text("Rewrite prose.")
        self.aligned = self.root / "aligned.tsv"
        self.aligned.write_text("type\tid\tfield\ten\tes\tmatch\ttopic\n"
                                "DialogueInfo\treused\ttext\tSame English\tPrimero.\tid\tFirst\n"
                                "DialogueInfo\tother\ttext\tSame English\tOtro.\tid\tFirst\n"
                                "DialogueInfo\treused\ttext\tSecond\tSegundo.\tid\tSecond\n")
        (self.root / "spell-nofix.txt").write_text("DialogueInfo:protected\n")
        (self.root / "variety-keep.txt").write_text("DialogueInfo:archaic\n")
        (self.root / "variety-lexicon.tsv").write_text("pattern\tnote\treplacement\n")
        (self.root / "STATUS.md").write_text("Untouched board\n")

    def save_source(self):
        self.source.write_text(json.dumps(self.records))

    def prepare(self, name="trial", ranges=None):
        return prepare_run.prepare(self.root, name, ranges or ["a:01:01", "b:01:02"],
                                   self.plan, self.brief, self.aligned)

    def items(self, run):
        args = json.loads((run / "workflow-args.json").read_text())
        return [item for chunk in args["chunks"]
                for item in json.loads((self.root / chunk).read_text())]

    def test_whole_run_identity_counts_exclusions_and_workflow_arguments(self):
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        unrelated = self.root / "tmp/batches/stale.000.json"
        unrelated.parent.mkdir(parents=True)
        unrelated.write_text('[{"unrelated": true}]')
        run = self.prepare()
        items = self.items(run)
        self.assertEqual({prepare_run.identity(i) for i in items}, {
            ('DialogueInfo', 'reused', 'text', 'first'),
            ('DialogueInfo', 'other', 'text', 'first'),
            ('DialogueInfo', 'reused', 'text', 'second')})
        self.assertEqual(len(items), 3)
        inventory = json.loads((run / "inventory.json").read_text())
        self.assertEqual([r['selected'] for r in inventory], [2, 1, 0])
        self.assertEqual([r['items'] for r in inventory], [3, 0, 0])
        self.assertEqual(sum(r['duplicates'] for r in inventory), 2)
        args = json.loads((run / 'workflow-args.json').read_text())
        self.assertEqual(args['writer'], 'opus')
        self.assertEqual(args['brief'], 'brief.md')
        self.assertEqual(len(args['chunks']), 1)
        for path, data in before.items():
            self.assertEqual(path.read_bytes(), data)
        self.assertEqual(unrelated.read_text(), '[{"unrelated": true}]')

    def test_invalid_selection_and_existing_run_preserve_artifacts(self):
        for ranges in (["a:01:02"], ["a:02:01"], ["a:1:01"], ["a:01:01", "a:01:01"]):
            with self.subTest(ranges=ranges), self.assertRaises(ValueError):
                self.prepare(ranges=ranges)
        run = self.prepare()
        before = {p: p.read_bytes() for p in run.rglob('*') if p.is_file()}
        with self.assertRaises(FileExistsError):
            self.prepare()
        self.assertEqual(before, {p: p.read_bytes() for p in run.rglob('*') if p.is_file()})

    def test_multiple_chunks_and_empty_selection_are_accounted_for(self):
        self.records[1:1] = [{'type': 'DialogueInfo', 'id': f'extra-{i}', 'text': 'Texto.'}
                             for i in range(45)]
        self.save_source()
        run = self.prepare()
        args = json.loads((run / 'workflow-args.json').read_text())
        sizes = [len(json.loads((self.root / p).read_text())) for p in args['chunks']]
        self.assertEqual(sizes, [40, 8])
        self.assertEqual(len(self.items(run)), 48)
        empty = self.prepare('empty', ['b:02:02'])
        self.assertEqual(self.items(empty), [])
        inventory = json.loads((empty / 'inventory.json').read_text())
        self.assertEqual(inventory[0]['selected'], 0)
        self.assertEqual(inventory[0]['chunks'], [])

    def test_new_preparation_reads_changed_source_and_records_fingerprint(self):
        first = self.prepare()
        self.records[1]['text'] = 'Texto nuevo.'
        self.save_source()
        second = self.prepare('second')
        self.assertIn('Texto nuevo.', [i['es'] for i in self.items(second)])
        self.assertNotIn('Texto nuevo.', [i['es'] for i in self.items(first)])
        a = json.loads((first / 'inputs.json').read_text())
        b = json.loads((second / 'inputs.json').read_text())
        self.assertNotEqual(a['src/core/dialogue.json'], b['src/core/dialogue.json'])

    def test_failure_and_mid_run_source_change_never_publish_arguments(self):
        with patch.object(prepare_run.batch, 'main', side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):
                self.prepare('failed')
        self.assertFalse((self.root / 'tmp/runs/failed/workflow-args.json').exists())
        original = prepare_run.batch.main
        def change_source(args):
            result = original(args)
            self.source.write_text(self.source.read_text() + '\n')
            return result
        with patch.object(prepare_run.batch, 'main', side_effect=change_source):
            with self.assertRaisesRegex(ValueError, 'inputs changed'):
                self.prepare('changed')
        self.assertFalse((self.root / 'tmp/runs/changed/workflow-args.json').exists())


if __name__ == '__main__':
    unittest.main()
