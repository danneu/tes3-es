"""rename_topic.py: the DELETED-stub gap of DECISIONS 180 and its reverse trap."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any
import unittest
from unittest.mock import patch

from fixture_layers import isolated_git_env
from tools import layout
from tools.checks import audience
from tools.edit import rename_topic  # noqa: E402
from tools.links import linkmap  # noqa: E402  (rename_topic puts linkmap/ on the path)
from tools.mods import store as mod_store  # noqa: E402

Record = dict[str, Any]
# The real registry update, before RenameTopicTest patches it out.
UPDATE_REGISTRY = rename_topic.update_registry


def dial(topic: str, deleted: bool = False, kind: str = 'Topic') -> Record:
    return {'type': 'Dialogue', 'flags': 'DELETED' if deleted else '',
            'id': topic, 'dialogue_type': kind}


def info(iid: str) -> Record:
    return {'type': 'DialogueInfo', 'flags': '', 'id': iid, 'prev_id': '', 'next_id': '',
            'data': {'dialogue_type': 'Topic', 'speaker_sex': 'Any'},
            'text': '', 'filters': [], 'script_text': ''}


class Repo:
    """A throwaway repository: one layer with an English master and one
    Spanish plugin translating it."""

    def __init__(self, root: Path) -> None:
        self.root = root
        layout.write_layer(root, 'core', None, ['Morrowind'],
                           [('Morrowind (es)', 'Morrowind')])
        self.layout = layout.Tree(root)
        self.dialogue_dir = self.layout.plugin_dirs('core')[0] / '31_Dialogue'
        self.dialogue_dir.mkdir(parents=True, exist_ok=True)
        self.registry = root / 'topics.tsv'
        self.registry.write_text('master\tkind\ttopic_en\ttopic_es\tnote\n',
                                 encoding='utf-8')

    def en_master(self, master: str, records: list[Record]) -> None:
        path = self.layout.english(master)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(records), encoding='utf-8')

    def es_file(self, name: str, records: list[Record]) -> Path:
        path = self.dialogue_dir / name
        path.write_text(json.dumps(records), encoding='utf-8')
        return path

    def stub_files(self) -> list[str]:
        return sorted(p.name for p in self.dialogue_dir.iterdir())


class RenameTopicTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tree = Repo(Path(temporary.name))
        rename_topic._en_master_records_cache.clear()
        self.addCleanup(rename_topic._en_master_records_cache.clear)
        fixture = layout.override(self.tree.layout)
        fixture.__enter__()
        self.addCleanup(fixture.__exit__, None, None, None)
        # Never touch the real project topics.tsv from a test.
        registry_patch = patch('tools.edit.rename_topic.update_registry',
                               lambda *a, **k: 0)
        registry_patch.start()
        self.addCleanup(registry_patch.stop)
        # No registry file: the master check has nothing to check against.
        path_patch = patch('tools.edit.rename_topic.REGISTRY',
                           str(self.tree.root / 'no-registry.tsv'))
        path_patch.start()
        self.addCleanup(path_patch.stop)
        # Never touch the real links.tsv either: no manifest here.
        self.manifest = self.tree.root / 'links.tsv'
        map_patch = patch('tools.edit.rename_topic.LINKMAP', str(self.manifest))
        map_patch.start()
        self.addCleanup(map_patch.stop)

    def run_main(self, *args: str) -> tuple[int | None, str]:
        argv = ['rename_topic.py', *args]
        with patch('sys.stdout', new=io.StringIO()) as out:
            try:
                rename_topic.main(argv)
                code = None
            except SystemExit as exit:
                code = exit.code
        return code, out.getvalue()


class StubEmissionTests(RenameTopicTest):
    def test_writes_a_deleted_stub_when_the_old_id_stays_live_in_english(
            self) -> None:
        self.tree.en_master('Morrowind', [dial('plan')])
        self.tree.es_file('0002_plan.json', [dial('plan')])
        code, out = self.run_main('plan', 'mi plan',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code)

        names = self.tree.stub_files()
        # The renamed file kept its number; the stub is numbered after it.
        self.assertIn('0003_plan.json', names)
        stub = json.loads((self.tree.dialogue_dir
                           / '0003_plan.json').read_text(encoding='utf-8'))
        self.assertEqual(stub, [{'type': 'Dialogue', 'flags': 'DELETED',
                                 'id': 'plan', 'dialogue_type': 'Topic'}])
        self.assertIn('wrote DELETED stub', out)

    def test_no_stub_when_the_old_id_has_no_live_english_topic(self) -> None:
        self.tree.en_master('Morrowind', [dial('plan', deleted=True)])
        self.tree.es_file('0002_plan.json', [dial('plan')])
        before = set(self.tree.stub_files())
        code, out = self.run_main('plan', 'mi plan',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code)
        after = set(self.tree.stub_files())
        # Only the rename itself may have touched the filename, no new file.
        self.assertEqual(len(after), len(before))
        self.assertNotIn('wrote DELETED stub', out)


class PhraseFormsTests(RenameTopicTest):
    def test_a_phrase_form_follows_its_topic(self) -> None:
        forms = self.tree.root / 'phrase-forms.tsv'
        forms.write_text('# phrase\ttopic\tnote\nmi plana\tplan\tn\notra\totro\tn\n',
                         encoding='utf-8')
        self.tree.en_master('Morrowind', [dial('plan', deleted=True)])
        self.tree.es_file('0002_plan.json', [dial('plan')])
        with patch('tools.edit.rename_topic.PHRASE_FORMS', str(forms)):
            code, out = self.run_main('plan', 'mi plan', str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code)
        self.assertIn('phrase-forms.tsv rows updated: 1', out)
        self.assertEqual(forms.read_text(encoding='utf-8'),
                         '# phrase\ttopic\tnote\nmi plana\tmi plan\tn\notra\totro\tn\n')


class PlayerSexTablesTests(RenameTopicTest):
    def test_the_verdicts_and_pairs_follow_their_topic(self) -> None:
        """Regression (1f627ff9): renaming "maestro se ha ido" left the
        verdict of 211949291302148744 under the old id, moved by hand."""
        head = ('# plugin\tid\ttopic\ttype\thash\tverdict\tsource\twords\tshape\tnote\n')
        reviewed = self.tree.layout.place('core', 'player-sex-reviewed')
        reviewed.parent.mkdir(parents=True, exist_ok=True)
        reviewed.write_text(
            head
            + 'Morrowind (es)\t211949291302148744\tmaestro se ha ido\tTopic\t0d9427213fcc'
              '\tnone\tsweep-1\t\t\t\n'
            + 'Morrowind (es)\t1\totro\tTopic\t0d9427213fcc\tnone\tsweep-1\t\t\t\n'
            + 'Bloodmoon (es)\t2\tmaestro se ha ido\tTopic\t0d9427213fcc\tnone\tsweep-1\t\t\t\n',
            encoding='utf-8')
        pairs = self.tree.layout.place('core', 'player-sex-pairs')
        pairs.write_text('# plugin\tmale_id\tdialogue\tmale\tfemale\tstate\tnote\n'
                         'Morrowind (es)\t3\tmaestro se ha ido\ta\tb\taccepted\tn\n'
                         'Morrowind (es)\t4\t\ta\tb\taccepted\tn\n', encoding='utf-8')
        self.tree.en_master('Morrowind', [dial('master is gone', deleted=True)])
        self.tree.es_file('0699_maestro_se_ha_ido.json', [dial('maestro se ha ido')])
        code, out = self.run_main('maestro se ha ido', 'amo se ha ido',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        self.assertIn('player-sex-reviewed.tsv rows updated: 1', out)
        self.assertIn('player-sex-pairs.tsv rows updated: 1', out)
        rows = [line.split('\t')[:3] for line in
                reviewed.read_text(encoding='utf-8').splitlines()[1:]]
        # Only the renamed plugin's rows move.
        self.assertEqual(rows, [['Morrowind (es)', '211949291302148744', 'amo se ha ido'],
                                ['Morrowind (es)', '1', 'otro'],
                                ['Bloodmoon (es)', '2', 'maestro se ha ido']])
        self.assertIn('Morrowind (es)\t3\tamo se ha ido\t', pairs.read_text(encoding='utf-8'))


    def test_a_pair_in_sync_stays_in_sync(self) -> None:
        """Regression (release audit): renaming "sigue tu camino" left the
        pair of 106411591944909590 failing, its male hash holding the old
        topic. A pair that had already moved keeps failing."""
        from tools.checks import player_sex as ps
        male = dict(info('5'), text='Hola, amigo.', next_id='5F')
        twin = dict(info('5F'), text='Hola, amiga.', prev_id='5')
        drifted = dict(info('6'), text='Otro.', prev_id='5F', next_id='6F')
        twin6 = dict(info('6F'), text='Otra.', prev_id='6')
        self.tree.en_master('Morrowind', [dial('master is gone', deleted=True)])
        self.tree.es_file('0699_maestro_se_ha_ido.json',
                          [dial('maestro se ha ido'), male, twin, drifted, twin6])
        pairs = self.tree.layout.place('core', 'player-sex-pairs')
        pairs.parent.mkdir(parents=True, exist_ok=True)
        pairs.write_text(
            '# plugin\tmale_id\tdialogue\tmale\tfemale\tstate\tnote\n'
            f'Morrowind (es)\t5\t\t{ps.male_hash(male, "maestro se ha ido")}'
            f'\t{ps.female_hash(twin)}\taccepted\tn\n'
            f'Morrowind (es)\t6\t\tstale\t{ps.female_hash(twin6)}\taccepted\tn\n',
            encoding='utf-8')
        code, out = self.run_main('maestro se ha ido', 'amo se ha ido',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        self.assertIn('player-sex-pairs.tsv male hashes updated: 1', out)
        text = pairs.read_text(encoding='utf-8')
        self.assertIn(f'\t5\t\t{ps.male_hash(male, "amo se ha ido")}\t', text)
        self.assertIn('\t6\t\tstale\t', text)


class StubNoopTests(RenameTopicTest):
    def test_no_new_stub_when_one_already_exists(self) -> None:
        self.tree.en_master('Morrowind', [dial('plan')])
        self.tree.es_file('0001_plan_delete.json', [dial('plan', deleted=True)])
        self.tree.es_file('0002_plan.json', [dial('plan')])
        code, out = self.run_main('plan', 'mi plan',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code)
        # Both existing files are renamed in place (the DELETED stub's own
        # id is a Dialogue Topic id too); no third, new stub is added.
        self.assertEqual(self.tree.stub_files(),
                         ['0001_mi_plan.json', '0002_mi_plan.json'])
        self.assertNotIn('wrote DELETED stub', out)


class ReverseTrapTests(RenameTopicTest):
    def test_refuses_a_new_id_that_is_a_live_english_topic(self) -> None:
        self.tree.en_master('Morrowind', [dial('duty')])
        self.tree.es_file('0002_asunto.json', [dial('asunto')])
        code, out = self.run_main('asunto', 'duty',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNotNone(code)
        self.assertNotEqual(code, 0)
        # Nothing was renamed: the refusal happens before any dir is touched.
        self.assertEqual(self.tree.stub_files(), ['0002_asunto.json'])

    def test_force_overrides_the_refusal(self) -> None:
        self.tree.en_master('Morrowind', [dial('duty')])
        self.tree.es_file('0002_asunto.json', [dial('asunto')])
        code, out = self.run_main('--force', 'asunto', 'duty',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code)
        self.assertIn('0002_duty.json', self.tree.stub_files())


def row(kind: str, iid: str, topic: str, count: str = '', dialogue: str = '',
        note: str = '') -> linkmap.Row:
    return linkmap.Row(kind, iid, dialogue, topic, count, note)


class LinkmapTests(RenameTopicTest):
    """The manifest follows the rename (TOOLING 320): the Spanish topic of
    `link` rows and the line topic of every row; the English topic of
    `en-*` rows stays."""

    def rename(self, *args: str) -> tuple[int | None, str]:
        self.tree.en_master('Morrowind', [])
        self.tree.es_file('0002_plan.json', [dial('plan')])
        return self.run_main(*args, str(self.tree.dialogue_dir.parent))

    def rows(self) -> list[tuple[str, str, str, str, str]]:
        return [(r.kind, r.id, r.dialogue, r.topic, r.count)
                for r in linkmap.read_map(str(self.manifest))]

    def test_spanish_rows_and_line_topics_follow_the_rename(self) -> None:
        linkmap.write_map(str(self.manifest), [
            row('link', '1', 'plan', count='2'),
            row('link', '2', 'Plan'),
            row('link', '2', 'otro'),
            row('link', '3', 'planicie'),
            row('link', '4', 'otro', dialogue='plan'),
            row('en-drop', '5', 'plan', dialogue='plan', note='n'),
            row('en-accident', '6', 'plan', note='n'),
            row('en-drop', '*', 'plan', note='n'),
        ])
        code, out = self.rename('plan', 'mi plan')
        self.assertIsNone(code)
        self.assertIn('links.tsv rows updated: 4', out)
        self.assertEqual(self.rows(), [
            ('link', '1', '', 'mi plan', '2'),
            ('link', '2', '', 'mi plan', ''),
            ('link', '2', '', 'otro', ''),
            ('link', '4', 'mi plan', 'otro', ''),
            ('link', '3', '', 'planicie', ''),
            ('en-accident', '6', '', 'plan', ''),
            ('en-drop', '*', '', 'plan', ''),
            ('en-drop', '5', 'mi plan', 'plan', ''),
        ])
        # The file stays in the order write_map gives it.
        text = self.manifest.read_text(encoding='utf-8')
        linkmap.write_map(str(self.manifest), linkmap.read_map(str(self.manifest)))
        self.assertEqual(self.manifest.read_text(encoding='utf-8'), text)

    def test_dry_run_and_no_dialogue_record_write_nothing(self) -> None:
        linkmap.write_map(str(self.manifest), [row('link', '1', 'plan')])
        text = self.manifest.read_text(encoding='utf-8')
        code, out = self.rename('--dry-run', 'plan', 'mi plan')
        self.assertIsNone(code)
        self.assertIn('links.tsv rows to update: 1', out)
        self.assertEqual(self.manifest.read_text(encoding='utf-8'), text)
        # A rename that finds no Dialogue record leaves the manifest alone.
        code, out = self.run_main('nada', 'algo',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code)
        self.assertEqual(self.manifest.read_text(encoding='utf-8'), text)

    def test_a_key_collision_stops_before_any_write(self) -> None:
        linkmap.write_map(str(self.manifest), [row('link', '1', 'plan'),
                                               row('link', '1', 'mi plan')])
        text = self.manifest.read_text(encoding='utf-8')
        code, _ = self.rename('plan', 'mi plan')
        self.assertIsInstance(code, str)
        self.assertIn('one key', str(code))
        self.assertEqual(self.manifest.read_text(encoding='utf-8'), text)
        self.assertEqual(self.tree.stub_files(), ['0002_plan.json'])

    def test_the_committed_manifest_is_in_write_map_order(self) -> None:
        # rename_topic rewrites the whole file through write_map, so a file
        # out of that order would make every rename reorder unrelated rows.
        real = layout.checkout().path(None, 'links')
        out = self.tree.root / 'roundtrip.tsv'
        linkmap.write_map(str(out), linkmap.read_map(str(real)))
        self.assertEqual(out.read_bytes(), real.read_bytes())


class EnglishSelectorTests(RenameTopicTest):
    """`--english` renames one of two Spanish topics that share an id
    ("Empire" and "the Empire" were both "Imperio"), and only its rows."""

    def setUp(self) -> None:
        super().setUp()
        empire = dict(info('1'), script_text='AddTopic "Empire"')
        self.tree.en_master('Morrowind', [
            dial('Empire'), empire, info('2'),
            dial('the Empire'), dict(info('3'), script_text='AddTopic "the Empire"'),
        ])
        self.tree.es_file('0005_Imperio.json', [
            dial('Imperio'), dict(info('1'), script_text='AddTopic "Imperio"'), info('2')])
        self.tree.es_file('0003_Imperio.json', [
            dial('Imperio'), dict(info('3'), script_text='AddTopic "Imperio"')])
        self.registry = self.tree.root / 'topics.tsv'
        self.registry.write_text('Morrowind\tTopic\tEmpire\tImperio\t\n'
                                 'Morrowind\tTopic\tthe Empire\tImperio\t\n', encoding='utf-8')
        # This registry is the test's own, so the real update runs on it.
        for target, value in (('tools.edit.rename_topic.REGISTRY', str(self.registry)),
                              ('tools.edit.rename_topic.update_registry', UPDATE_REGISTRY)):
            patcher = patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def records(self, name: str) -> list[Record]:
        return json.loads((self.tree.dialogue_dir / name).read_text(encoding='utf-8'))

    def test_renames_only_the_record_and_rows_of_that_english_topic(self) -> None:
        reviewed = self.tree.layout.place('core', 'player-sex-reviewed')
        reviewed.parent.mkdir(parents=True, exist_ok=True)
        reviewed.write_text('# plugin\tid\ttopic\ttype\thash\tverdict\tsource\twords\tshape\tnote\n'
                            'Morrowind (es)\t1\tImperio\tTopic\th\tnone\ta\t\t\t\n'
                            'Morrowind (es)\t3\tImperio\tTopic\th\tnone\ta\t\t\t\n',
                            encoding='utf-8')
        linkmap.write_map(str(self.manifest), [
            row('link', '9', 'Imperio'),
            row('link', '2', 'otro', dialogue='Imperio'),
            row('link', '3', 'otro', dialogue='Imperio')])
        code, out = self.run_main('--english', 'Empire', 'Imperio', 'Imperio tamriélico',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        self.assertEqual(self.tree.stub_files(),
                         ['0003_Imperio.json', '0005_Imperio_tamriélico.json'])
        mine = self.records('0005_Imperio_tamriélico.json')
        self.assertEqual(mine[0]['id'], 'Imperio tamriélico')
        self.assertEqual(mine[1]['script_text'], 'AddTopic "Imperio tamriélico"')
        other = self.records('0003_Imperio.json')
        self.assertEqual(other[0]['id'], 'Imperio')
        # Its English adds "the Empire", not "Empire": the AddTopic stays.
        self.assertEqual(other[1]['script_text'], 'AddTopic "Imperio"')
        self.assertIn('note: left 1 AddTopic', out)
        self.assertEqual(self.registry.read_text(encoding='utf-8').splitlines()[-2:],
                         ['Morrowind\tTopic\tEmpire\tImperio tamriélico\t',
                          'Morrowind\tTopic\tthe Empire\tImperio\t'])
        # The line topic of the chosen infos moves; a link to the shared id stays.
        self.assertEqual(sorted((r.id, r.dialogue, r.topic)
                                for r in linkmap.read_map(str(self.manifest))),
                         [('2', 'Imperio tamriélico', 'otro'), ('3', 'Imperio', 'otro'),
                          ('9', '', 'Imperio')])
        self.assertIn('1 links.tsv rows', out)
        rows = [line.split('\t')[:3] for line in
                reviewed.read_text(encoding='utf-8').splitlines()[1:]]
        self.assertEqual(rows, [['Morrowind (es)', '1', 'Imperio tamriélico'],
                                ['Morrowind (es)', '3', 'Imperio']])

    def test_no_record_holding_its_infos_stops_before_any_write(self) -> None:
        before = {p.name: p.read_bytes() for p in self.tree.dialogue_dir.iterdir()}
        code, _ = self.run_main('--english', 'Advancement', 'Imperio', 'Ascenso',
                                str(self.tree.dialogue_dir.parent))
        self.assertIsInstance(code, str)
        self.assertIn("English topic 'Advancement'", str(code))
        self.assertEqual({p.name: p.read_bytes() for p in self.tree.dialogue_dir.iterdir()},
                         before)

    def test_a_tied_vote_is_no_choice(self) -> None:
        self.tree.es_file('0005_Imperio.json', [dial('Imperio'), info('1'), info('3')])
        self.tree.es_file('0003_Imperio.json', [dial('Imperio')])
        code, _ = self.run_main('--english', 'Empire', 'Imperio', 'Imperio tamriélico',
                                str(self.tree.dialogue_dir.parent))
        self.assertIsInstance(code, str)


def git(root: Path, *args: str) -> str:
    return subprocess.run(['git', *args], cwd=root, env=isolated_git_env(), check=True,
                          capture_output=True, text=True).stdout


class CaseOnlyTests(RenameTopicTest):
    """A rename that changes only the case of the id (DECISIONS 185(1))."""

    def setUp(self) -> None:
        super().setUp()
        # Run inside a git hook, git exports GIT_INDEX_FILE (and
        # sometimes GIT_DIR) to its children: the temporary repository, and
        # rename_topic's own git calls, would then write the outer index.
        env = patch.dict(os.environ, isolated_git_env(), clear=True)
        env.start()
        self.addCleanup(env.stop)
        # The old id is also the live English id: the case-only rename must
        # neither be refused as the reverse trap nor write the stub.
        self.tree.en_master('Morrowind', [dial('plan')])
        self.tree.es_file('0002_plan.json', [dial('plan')])
        self.script = self.tree.dialogue_dir.parent / '08_Script.json'
        self.script.write_text(json.dumps([
            {'type': 'Script', 'id': 's', 'text': 'AddTopic "plan"\nAddTopic plan\n'},
        ]), encoding='utf-8')
        linkmap.write_map(str(self.manifest), [row('link', '1', 'plan')])

    def rename(self) -> tuple[int | None, str]:
        return self.run_main('plan', 'Plan', str(self.tree.dialogue_dir.parent))

    def renamed_record(self) -> list[Record]:
        return json.loads((self.tree.dialogue_dir / '0002_Plan.json')
                          .read_text(encoding='utf-8'))

    def test_renames_the_record_file_addtopic_and_manifest_without_a_stub(
            self) -> None:
        code, out = self.rename()
        self.assertIsNone(code)
        self.assertEqual(self.tree.stub_files(), ['0002_Plan.json'])
        self.assertEqual(self.renamed_record(), [dial('Plan')])
        script = json.loads(self.script.read_text(encoding='utf-8'))
        self.assertEqual(script[0]['text'], 'AddTopic "Plan"\nAddTopic Plan\n')
        self.assertEqual([r.topic for r in linkmap.read_map(str(self.manifest))],
                         ['Plan'])
        self.assertNotIn('stub', out)

    def test_git_records_the_new_spelling(self) -> None:
        git(self.tree.root, 'init', '-q')
        # The macOS default, and the setting that hid the rename.
        git(self.tree.root, 'config', 'core.ignorecase', 'true')
        git(self.tree.root, 'add', '-A')
        git(self.tree.root, 'commit', '-q', '-m', 'init')
        code, _ = self.rename()
        self.assertIsNone(code)
        where = self.tree.dialogue_dir.relative_to(self.tree.root)
        files = git(self.tree.root, 'ls-files', '--', str(where)).splitlines()
        self.assertIn(str(where / '0002_Plan.json'), files)
        self.assertNotIn(str(where / '0002_plan.json'), files)
        self.assertEqual(self.renamed_record(), [dial('Plan')])
        status = git(self.tree.root, 'status', '--short', '--', str(where))
        self.assertIn('R', status.split('0002_plan.json')[0])


class EngineFoldTests(RenameTopicTest):
    """The engine folds only A to Z (tools/tree/fold.py#engine_fold), so
    a capital outside A to Z makes another id."""

    def records(self) -> list[Record]:
        return [rec for name in self.tree.stub_files()
                for rec in json.loads((self.tree.dialogue_dir / name).read_text(encoding='utf-8'))]

    def test_only_the_id_the_engine_folds_alike_is_renamed(self) -> None:
        self.tree.en_master('Morrowind', [])
        self.tree.es_file('0002_Órdenes.json', [dial('Órdenes')])
        self.tree.es_file('0003_órdenes.json', [dial('órdenes')])
        linkmap.write_map(str(self.manifest), [row('link', '1', 'Órdenes'),
                                               row('link', '2', 'órdenes'),
                                               row('link', '3', 'ÓRDENES')])
        forms = self.tree.root / 'phrase-forms.tsv'
        forms.write_text('# phrase\ttopic\tnote\nmandos\tÓrdenes\tn\nórden\tórdenes\tn\n',
                         encoding='utf-8')
        with patch('tools.edit.rename_topic.PHRASE_FORMS', str(forms)):
            code, out = self.run_main('Órdenes', 'Mandatos', str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        self.assertEqual(forms.read_text(encoding='utf-8'),
                         '# phrase\ttopic\tnote\nmandos\tMandatos\tn\nórden\tórdenes\tn\n')
        self.assertEqual(sorted(rec['id'] for rec in self.records()), ['Mandatos', 'órdenes'])
        # "ÓRDENES" differs from "Órdenes" only in A to Z, so it is the same id.
        self.assertEqual(sorted((r.id, r.topic) for r in linkmap.read_map(str(self.manifest))),
                         [('1', 'Mandatos'), ('2', 'órdenes'), ('3', 'Mandatos')])

    def test_a_case_change_outside_a_to_z_is_a_real_rename(self) -> None:
        # Unlike "plan" -> "Plan", the old id stays another id to the engine,
        # so a live English topic of that id needs its stub.
        self.tree.en_master('Morrowind', [dial('Órdenes')])
        self.tree.es_file('0002_Órdenes.json', [dial('Órdenes')])
        code, out = self.run_main('Órdenes', 'órdenes', str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        self.assertEqual(sorted((rec['id'], rec['flags']) for rec in self.records()),
                         [('Órdenes', 'DELETED'), ('órdenes', '')])


AUDIENCE_HEADER = '# id\ttopic\tspanish\tnote\n'


class KeepRowsTests(RenameTopicTest):
    """The keep rows that name a Spanish topic follow it, or they go stale
    and fail their check."""

    KEEPS = {
        'twins-keep': 'topic\tplan\tHello.\tHola. || Buenas.\tn\nspeaker\tplan\tHello.\tHola. || Buenas.\tn\n',
        'link-keep': '1\tplan\tn\n',
        'speaker-sex-keep': '7\tplan\tHola.\tn\n8\tplan\tHola.\tn\n',
        # The audience check reads its keep only under its header line.
        'audience-keep': AUDIENCE_HEADER + '7\tplan\tHola.\tn\n8\tplan\tHola.\tn\n',
        # A log row with no topic names its line by id alone.
        'errata': 'DialogueInfo\t7\tplan\tfilters[0]\tnull\t{}\tw\te\t\t\n'
                  'DialogueInfo\t8\tplan\tfilters[0]\tnull\t{}\tw\te\t\n'
                  'DialogueInfo\t9\t\tfilters[0]\tnull\t{}\tw\te\t\n',
        'errata-keep': 'DialogueInfo\t7\tplan\tn\nDialogueInfo\t8\tplan\tn\n',
        'dupes-keep': 'line\tplan\t8\tn\ntopic\tscheme\tplan\tn\ntopic\tplan\tplan\tn\n',
        # A mod layer's destination of an English topic split per master.
        'split-topics': 'scheme\t*\tplan\tn\nbusiness\tScript:s\tplan\tn\n',
    }

    def setUp(self) -> None:
        super().setUp()
        for part, rows in self.KEEPS.items():
            path = self.tree.layout.place('core', part)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('# a comment naming plan\n' + rows, encoding='utf-8')

    def keep(self, part: str) -> str:
        text = self.tree.layout.place('core', part).read_text(encoding='utf-8')
        return text.removeprefix('# a comment naming plan\n')

    def test_every_row_naming_the_topic_follows_it(self) -> None:
        self.tree.en_master('Morrowind', [dial('plan', deleted=True)])
        self.tree.es_file('0002_plan.json', [dial('plan'), info('7'), info('8')])
        code, out = self.run_main('plan', 'mi plan', str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        # A speaker row's `who` is an NPC, never a topic.
        self.assertEqual(self.keep('twins-keep'),
                         'topic\tmi plan\tHello.\tHola. || Buenas.\tn\n'
                         'speaker\tplan\tHello.\tHola. || Buenas.\tn\n')
        self.assertEqual(self.keep('link-keep'), '1\tmi plan\tn\n')
        self.assertEqual(self.keep('speaker-sex-keep'), '7\tmi plan\tHola.\tn\n8\tmi plan\tHola.\tn\n')
        self.assertEqual(self.keep('audience-keep'), AUDIENCE_HEADER + '7\tmi plan\tHola.\tn\n8\tmi plan\tHola.\tn\n')
        # A topic row's second column is the English topic.
        self.assertEqual(self.keep('dupes-keep'), 'line\tmi plan\t8\tn\n'
                         'topic\tscheme\tmi plan\tn\ntopic\tplan\tmi plan\tn\n')
        self.assertEqual(self.keep('errata'), self.KEEPS['errata'].replace('\tplan\t', '\tmi plan\t'))
        self.assertEqual(self.keep('errata-keep'),
                         'DialogueInfo\t7\tmi plan\tn\nDialogueInfo\t8\tmi plan\tn\n')
        self.assertEqual(self.keep('split-topics'),
                         'scheme\t*\tmi plan\tn\nbusiness\tScript:s\tmi plan\tn\n')
        self.assertIn('keep rows updated: 15', out)

    def test_the_audience_check_still_matches_its_moved_row(self) -> None:
        """Regression: audience-keep was missing from KEEP_TOPICS, so a
        rename left its rows on the old topic, stale to the audience check."""
        self.tree.en_master('Morrowind', [dial('plan', deleted=True)])
        self.tree.es_file('0002_plan.json', [dial('plan'), info('7'), info('8')])
        code, out = self.run_main('plan', 'mi plan', str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        kept = audience.read_keep(str(self.tree.layout.place('core', 'audience-keep')))
        self.assertIsNotNone(kept.match(kept.key('7', 'mi plan', 'Hola.')))
        self.assertIsNone(kept.match(kept.key('7', 'plan', 'Hola.')))

    def test_with_english_only_the_rows_of_its_lines_move(self) -> None:
        self.tree.en_master('Morrowind', [dial('plan'), info('7'), dial('scheme'), info('8')])
        self.tree.es_file('0002_plan.json', [dial('plan'), info('7')])
        self.tree.es_file('0003_plan.json', [dial('plan'), info('8')])
        code, out = self.run_main('--english', 'scheme', 'plan', 'mi plan',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        # Rows naming only the shared id cannot say which topic they mean.
        self.assertEqual(self.keep('twins-keep'), self.KEEPS['twins-keep'])
        self.assertEqual(self.keep('link-keep'), self.KEEPS['link-keep'])
        self.assertEqual(self.keep('speaker-sex-keep'), '7\tplan\tHola.\tn\n8\tmi plan\tHola.\tn\n')
        self.assertEqual(self.keep('audience-keep'), AUDIENCE_HEADER + '7\tplan\tHola.\tn\n8\tmi plan\tHola.\tn\n')
        self.assertEqual(self.keep('dupes-keep'), 'line\tmi plan\t8\tn\n'
                         'topic\tscheme\tmi plan\tn\ntopic\tplan\tplan\tn\n')
        self.assertEqual(self.keep('errata-keep'),
                         'DialogueInfo\t7\tplan\tn\nDialogueInfo\t8\tmi plan\tn\n')
        # A destination moves with the English topic it is for.
        self.assertEqual(self.keep('split-topics'),
                         'scheme\t*\tmi plan\tn\nbusiness\tScript:s\tplan\tn\n')


def store_topic(topic: str) -> Record:
    return {'type': 'Dialogue', 'id': topic, 'dialogue_type': 'Topic'}


def store_info(iid: str, text: str) -> Record:
    return {'type': 'DialogueInfo', 'id': iid, 'text': text,
            '_english': {'text': '0123456789abcdef'}}


class ModLayerTests(RenameTopicTest):
    """A mod layer's store and tables name core's topics by their Spanish
    id, so a core rename carries into them; the store folder itself takes a
    rename of a topic the mod layer owns. Regression (618ceff6): renaming
    "Mina Vassir Didanat" left PfP's copies under the old id, edited by
    hand. Regression (f59308f5): renaming Firemoth's "Protección de
    Akavir" swapped its topics.tsv header for core's, so the rename keeps
    the registry's header and order. The store is written in canonical
    order, which `mod-coverage` holds every store to, so only the renamed
    topic moves (a rename that kept a file's order left TR's store out of
    it, which the next canonical write churned)."""

    MOD = 'Patch for Purists.esm'

    def setUp(self) -> None:
        super().setUp()
        root = self.tree.root
        layout.write_layer(root, 'pfp', 'core', [], [], mod=self.MOD, deviations='PFP')
        self.layout = layout.Tree(root)
        fixture = layout.override(self.layout)
        fixture.__enter__()
        self.addCleanup(fixture.__exit__, None, None, None)
        self.store = self.layout.place('pfp', 'plugins') / 'Dialogue.json'
        self.store.parent.mkdir(parents=True)
        self.store.write_text(json.dumps([
            store_topic('otro'), store_info('9', 'b'),
            store_topic('plan'), store_info('7', 'a'), store_info('8', 'c'),
        ]), encoding='utf-8')
        self.links = self.layout.place('pfp', 'links')
        linkmap.write_map(str(self.links), [row('link', '7', 'plan'), row('link', '9', 'otro'),
                                            row('drop', '9', 'plan', note='n')],
                          layered=True)
        self.reviewed = self.layout.place('pfp', 'player-sex-reviewed')
        self.reviewed.parent.mkdir(parents=True)
        self.reviewed.write_text(
            '# plugin\tid\ttopic\ttype\thash\tverdict\tsource\twords\tshape\tnote\n'
            f'{self.MOD}\t7\tplan\tTopic\t0d9427213fcc\tnone\tsweep-1\t\t\t\n'
            f'{self.MOD}\t9\totro\tTopic\t0d9427213fcc\tnone\tsweep-1\t\t\t\n',
            encoding='utf-8')
        self.format = self.layout.place('pfp', 'format-reviewed')
        self.format.parent.mkdir(parents=True)
        self.format.write_text('# record\tfield\tenglish\tnote\n'
                               'DialogueInfo:plan:8\ttext\tabc\tspacing\n'
                               'DialogueInfo:otro:9\ttext\tabc\tspacing\n', encoding='utf-8')
        self.tree.en_master('Morrowind', [dial('plan', deleted=True)])
        self.tree.es_file('0002_plan.json', [dial('plan'), info('7'), info('8')])

    def stored(self) -> list[tuple[str, str]]:
        records = json.loads(self.store.read_text(encoding='utf-8'))
        return [(r['type'], r['id']) for r in records]

    def assert_followed(self, out: str) -> None:
        # The renamed topic moves to its place in the store's order.
        self.assertEqual(self.stored(), [('Dialogue', 'mi plan'), ('DialogueInfo', '7'),
                                         ('DialogueInfo', '8'),
                                         ('Dialogue', 'otro'), ('DialogueInfo', '9')])
        self.assertEqual(mod_store.unordered(mod_store.read(self.layout, 'pfp'), 'pfp'), [])
        self.assertEqual([(r.kind, r.id, r.topic)
                          for r in linkmap.read_map(str(self.links), layered=True)],
                         [('link', '7', 'mi plan'), ('link', '9', 'otro'),
                          ('drop', '9', 'mi plan')])
        self.assertIn(f'{self.MOD}\t7\tmi plan\t', self.reviewed.read_text(encoding='utf-8'))
        self.assertIn(f'{self.MOD}\t9\totro\t', self.reviewed.read_text(encoding='utf-8'))
        self.assertEqual(self.format.read_text(encoding='utf-8'),
                         '# record\tfield\tenglish\tnote\n'
                         'DialogueInfo:mi plan:8\ttext\tabc\tspacing\n'
                         'DialogueInfo:otro:9\ttext\tabc\tspacing\n')
        self.assertIn('pfp: store lines updated: 2', out)

    def test_a_core_rename_carries_into_the_mod_layer(self) -> None:
        code, out = self.run_main('plan', 'mi plan', str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        self.assert_followed(out)

    def test_a_dry_run_writes_nothing_in_the_mod_layer(self) -> None:
        before = self.store.read_text(encoding='utf-8')
        code, out = self.run_main('--dry-run', 'plan', 'mi plan',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        self.assertEqual(self.store.read_text(encoding='utf-8'), before)
        self.assertIn('pfp: store lines to update: 2', out)

    def test_with_english_only_the_chosen_lines_move(self) -> None:
        self.tree.en_master('Morrowind', [dial('plan'), info('7'),
                                          dial('scheme'), info('8')])
        self.tree.es_file('0002_plan.json', [dial('plan'), info('7')])
        self.tree.es_file('0003_plan.json', [dial('plan'), info('8')])
        code, out = self.run_main('--english', 'scheme', 'plan', 'mi plan',
                                  str(self.tree.dialogue_dir.parent))
        self.assertIsNone(code, out)
        # The moved line takes a topic record of its own, in the store's order.
        self.assertEqual(self.stored(), [('Dialogue', 'mi plan'), ('DialogueInfo', '8'),
                                         ('Dialogue', 'otro'), ('DialogueInfo', '9'),
                                         ('Dialogue', 'plan'), ('DialogueInfo', '7')])
        self.assertIn('DialogueInfo:mi plan:8', self.format.read_text(encoding='utf-8'))
        self.assertIn(f'{self.MOD}\t7\tplan\t', self.reviewed.read_text(encoding='utf-8'))

    def test_the_store_takes_a_rename_of_a_topic_the_mod_owns(self) -> None:
        own = self.layout.place('pfp', 'topics')
        own.write_text('# The layer\'s own header.\n# master\tkind\ttopic_en\ttopic_es\tnote\n'
                       'Patch for Purists\tTopic\tZeta\tzeta\tn\n'
                       'Patch for Purists\tTopic\tPlan\tplan\tn\n', encoding='utf-8')
        with patch('tools.edit.rename_topic.update_registry', UPDATE_REGISTRY), \
                patch('tools.edit.rename_topic.REGISTRY', None):
            code, out = self.run_main('plan', 'mi plan', str(self.store.parent))
        self.assertIsNone(code, out)
        self.assert_followed(out)
        # Only the row's Spanish id changes: header and row order stay.
        self.assertEqual(own.read_text(encoding='utf-8'),
                         '# The layer\'s own header.\n# master\tkind\ttopic_en\ttopic_es\tnote\n'
                         'Patch for Purists\tTopic\tZeta\tzeta\tn\n'
                         'Patch for Purists\tTopic\tPlan\tmi plan\tn\n')
        # Core is not the layer renamed: its record keeps the old id.
        core = json.loads((self.tree.dialogue_dir / '0002_plan.json').read_text(encoding='utf-8'))
        self.assertEqual(core[0]['id'], 'plan')

    def test_the_store_refuses_a_topic_core_names(self) -> None:
        before = self.store.read_text(encoding='utf-8')
        code, _ = self.run_main('plan', 'mi plan', str(self.store.parent))
        self.assertIsInstance(code, str)
        self.assertIn('rename it in core', str(code))
        self.assertEqual(self.store.read_text(encoding='utf-8'), before)


class RegistryMasterTests(unittest.TestCase):
    """The master is the one the layer declares for the plugin directory,
    whatever the directory is called, and an unregistered one stops the
    rename (plan/261020-0900/I3)."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        layout.write_layer(self.root, 'core', None, ['Tribunal', 'Copia'],
                           [('copia de tribunal', 'Tribunal'),
                            ('Tribunal (es)', 'Tribunal'),
                            ('Copia (es)', 'Copia')])
        self.layout = layout.Tree(self.root)
        english = self.layout.english('Tribunal')
        english.parent.mkdir(parents=True)
        english.write_text(json.dumps([dial('plan', deleted=True)]), encoding='utf-8')
        self.registry = self.root / 'topics.tsv'
        self.registry.write_text('Tribunal\tTopic\tplan\tplan\t\n',
                                 encoding='utf-8')
        rename_topic._en_master_records_cache.clear()
        self.addCleanup(rename_topic._en_master_records_cache.clear)
        for target, value in (('tools.edit.rename_topic.REGISTRY', str(self.registry)),
                              ('tools.edit.rename_topic.LINKMAP',
                               str(self.root / 'links.tsv'))):
            patcher = patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        fixture = layout.override(self.layout)
        fixture.__enter__()
        self.addCleanup(fixture.__exit__, None, None, None)

    def plugin(self, name: str) -> Path:
        plugin = next(p for p in self.layout.plugin_dirs('core') if p.name == name)
        dialogue = plugin / '22_Dialogue'
        dialogue.mkdir(parents=True)
        (dialogue / '0001_plan.json').write_text(
            json.dumps([dial('plan')]), encoding='utf-8')
        return plugin

    def run_main(self, plugin: Path, new: str = 'mi plan') -> int | str | None:
        with patch('sys.stdout', new=io.StringIO()):
            try:
                rename_topic.main(['rename_topic.py', 'plan', new,
                                   str(plugin)])
            except SystemExit as exit:
                return exit.code
        return None

    def test_a_plugin_dir_of_any_name_updates_its_declared_masters_row(self) -> None:
        # align.master_of read the master from the path, so this directory
        # name gave the wrong master (TOOLING 254).
        plugin = self.plugin('copia de tribunal')
        self.assertIsNone(self.run_main(plugin))
        self.assertIn('Tribunal\tTopic\tplan\tmi plan\t',
                      self.registry.read_text(encoding='utf-8'))

    def test_a_case_only_rename_updates_its_row(self) -> None:
        plugin = self.plugin('Tribunal (es)')
        self.assertIsNone(self.run_main(plugin, 'Plan'))
        self.assertIn('Tribunal\tTopic\tplan\tPlan\t',
                      self.registry.read_text(encoding='utf-8'))

    def test_unregistered_master_stops_before_any_write(self) -> None:
        plugin = self.plugin('Copia (es)')
        code = self.run_main(plugin)
        self.assertIsInstance(code, str)
        self.assertIn("'Copia'", str(code))
        self.assertEqual(
            sorted(p.name for p in (plugin / '22_Dialogue').iterdir()),
            ['0001_plan.json'])
        # The file keeps its name and its content: the id is still "plan".
        records = json.loads((plugin / '22_Dialogue' / '0001_plan.json')
                             .read_text(encoding='utf-8'))
        self.assertEqual([r['id'] for r in records], ['plan'])
        self.assertIn('Tribunal\tTopic\tplan\tplan\t',
                      self.registry.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
